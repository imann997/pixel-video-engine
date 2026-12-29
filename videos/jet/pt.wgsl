// Path tracer: triangles + BVH, many lights, fog, spray/flame volumes.
struct U {
  cam: vec4f, right: vec4f, up: vec4f, fwd: vec4f,   // right.w = tan(hfov/2), up.w = lens radius, fwd.w = focus dist
  size: vec4u,                                        // w, h, frame, bounces
  tile: vec4u,                                        // y0, nLights, mode (0 city, 1 studio), 0
  j0: vec4f, j1: vec4f, j2: vec4f,                    // world -> jet rows
  k0: vec4f, k1: vec4f, k2: vec4f,                    // jet -> world rows
  fog: vec4f,                                         // sigma, ambient scale, spray, vapour
  misc: vec4f,                                        // time, flame, wet, exposure
};
struct Mat { base: vec4f, prm: vec4f, emi: vec4f, ext: vec4f };  // base.w type; prm rough, metal, coat, coatRough; emi.w = light flag
struct Light { p: vec4f, e1: vec4f, e2: vec4f, c: vec4f };        // p.w kind, e1.w prob, e2.w alias, c.w pdf
struct Node { a: vec4f, b: vec4f, c: vec4f, d: vec4f };

@group(0) @binding(0) var<uniform> u: U;
@group(0) @binding(1) var<storage, read> nodes: array<Node>;
@group(0) @binding(2) var<storage, read> tris: array<vec4f>;
@group(0) @binding(3) var<storage, read> attrs: array<u32>;
@group(0) @binding(4) var<storage, read> mats: array<Mat>;
@group(0) @binding(5) var<storage, read> lights: array<Light>;
@group(0) @binding(6) var<storage, read_write> accum: array<vec4f>;
@group(0) @binding(7) var<storage, read_write> aux: array<vec4f>;
@group(0) @binding(8) var atlas: texture_2d<f32>;
@group(0) @binding(9) var skin: texture_2d_array<f32>;
@group(0) @binding(10) var smp: sampler;

const PI = 3.14159265;
var<private> seed: u32;
fn rnd() -> f32 {
  seed = seed * 747796405u + 2891336453u;
  let w = ((seed >> ((seed >> 28u) + 4u)) ^ seed) * 277803737u;
  return f32(((w >> 22u) ^ w) >> 8u) / 16777216.0;
}
fn hashu(x: u32) -> u32 { var h = x * 747796405u + 2891336453u; h = ((h >> ((h >> 28u) + 4u)) ^ h) * 277803737u; return (h >> 22u) ^ h; }
fn h1(x: u32) -> f32 { return f32(hashu(x) >> 8u) / 16777216.0; }
fn h2i(p: vec2i) -> f32 { return h1((u32(p.x) * 73856093u) ^ hashu(u32(p.y))); }
fn h3i(p: vec3i) -> f32 { return h1((u32(p.x) * 73856093u) ^ hashu(u32(p.y) ^ hashu(u32(p.z)))); }
fn noise3(p: vec3f) -> f32 {
  let i = vec3i(floor(p)); let f = fract(p); let w = f * f * (3.0 - 2.0 * f);
  let a = mix(mix(h3i(i), h3i(i + vec3i(1,0,0)), w.x), mix(h3i(i + vec3i(0,1,0)), h3i(i + vec3i(1,1,0)), w.x), w.y);
  let b = mix(mix(h3i(i + vec3i(0,0,1)), h3i(i + vec3i(1,0,1)), w.x), mix(h3i(i + vec3i(0,1,1)), h3i(i + vec3i(1,1,1)), w.x), w.y);
  return mix(a, b, w.z);
}
fn noise2(p: vec2f) -> f32 {
  let i = vec2i(floor(p)); let f = fract(p); let w = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  return mix(mix(h2i(i), h2i(i + vec2i(1,0)), w.x), mix(h2i(i + vec2i(0,1)), h2i(i + vec2i(1,1)), w.x), w.y);
}
fn fbm3(p0: vec3f) -> f32 {
  var p = p0; var a = 0.5; var s = 0.0;
  for (var i = 0; i < 5; i++) { s += a * noise3(p); p = p.yzx * 2.03 + vec3f(17.3, 9.1, 4.7); a *= 0.5; }
  return s;
}
fn lum(c: vec3f) -> f32 { return dot(c, vec3f(0.2126, 0.7152, 0.0722)); }
fn toJet(p: vec3f) -> vec3f { let q = vec4f(p, 1.0); return vec3f(dot(u.j0, q), dot(u.j1, q), dot(u.j2, q)); }
fn toJetD(p: vec3f) -> vec3f { return vec3f(dot(u.j0.xyz, p), dot(u.j1.xyz, p), dot(u.j2.xyz, p)); }
fn toWorldD(p: vec3f) -> vec3f { return vec3f(dot(u.k0.xyz, p), dot(u.k1.xyz, p), dot(u.k2.xyz, p)); }

struct Hit { t: f32, tri: u32, u: f32, v: f32 };
fn boxT(mn: vec3f, mx: vec3f, ro: vec3f, inv: vec3f, tm: f32) -> f32 {
  let a = (mn - ro) * inv; let b = (mx - ro) * inv;
  let lo = min(a, b); let hi = max(a, b);
  let t0 = max(max(lo.x, lo.y), max(lo.z, 0.0)); let t1 = min(min(hi.x, hi.y), min(hi.z, tm));
  return select(1e30, t0, t0 <= t1);
}
fn trace(ro: vec3f, rd0: vec3f, tmax: f32, anyHit: bool) -> Hit {
  var h = Hit(tmax, 0xffffffffu, 0.0, 0.0);
  let rd = select(rd0, vec3f(1e-9), abs(rd0) < vec3f(1e-9));
  let inv = 1.0 / rd;
  var stack: array<u32, 40>; var sp = 0; var cur = 0u; var cnt = 0u;
  for (var guard = 0; guard < 4000; guard++) {
    if (cnt > 0u) {
      for (var i = cur; i < cur + cnt; i++) {
        let v0 = tris[i * 3u]; let e1 = tris[i * 3u + 1u].xyz; let e2 = tris[i * 3u + 2u].xyz;
        let p = cross(rd, e2); let det = dot(e1, p);
        if (abs(det) < 1e-12) { continue; }
        let id = 1.0 / det; let s = ro - v0.xyz; let uu = dot(s, p) * id;
        if (uu < 0.0 || uu > 1.0) { continue; }
        let q = cross(s, e1); let vv = dot(rd, q) * id;
        if (vv < 0.0 || uu + vv > 1.0) { continue; }
        let t = dot(e2, q) * id;
        if (t > 0.0 && t < h.t) {
          if (anyHit) { let ty = mats[bitcast<u32>(v0.w)].base.w; if (ty == 3.0) { continue; } }
          h = Hit(t, i, uu, vv);
          if (anyHit) { return h; }
        }
      }
      if (sp == 0) { break; }
      sp--; let s = stack[sp]; cur = s & 0x7ffffffu; cnt = s >> 27u;
      continue;
    }
    let n = nodes[cur];
    let ta = boxT(n.a.xyz, n.b.xyz, ro, inv, h.t); let tb = boxT(n.c.xyz, n.d.xyz, ro, inv, h.t);
    let ra = bitcast<u32>(n.a.w); let rb = bitcast<u32>(n.c.w);
    var nr = ra; var fr = rb; var tn = ta; var tf = tb;
    if (tb < ta) { nr = rb; fr = ra; tn = tb; tf = ta; }
    if (tn > 1e29) {
      if (sp == 0) { break; }
      sp--; let s = stack[sp]; cur = s & 0x7ffffffu; cnt = s >> 27u;
      continue;
    }
    if (tf < 1e29 && sp < 39) { stack[sp] = fr; sp++; }
    cur = nr & 0x7ffffffu; cnt = nr >> 27u;
  }
  return h;
}

fn oct(p: u32) -> vec3f {
  let f = unpack2x16snorm(p); var n = vec3f(f, 1.0 - abs(f.x) - abs(f.y));
  let t = max(-n.z, 0.0);
  n.x += select(t, -t, n.x >= 0.0); n.y += select(t, -t, n.y >= 0.0);
  return normalize(n);
}
fn basis(n: vec3f) -> mat3x3f {
  let s = select(-1.0, 1.0, n.z >= 0.0); let a = -1.0 / (s + n.z); let b = n.x * n.y * a;
  return mat3x3f(vec3f(1.0 + s * n.x * n.x * a, s * b, -s * n.x), vec3f(b, s + n.y * n.y * a, -n.y), n);
}
fn cosDir(n: vec3f) -> vec3f {
  let a = 2.0 * PI * rnd(); let r2 = rnd(); let r = sqrt(r2);
  return normalize(basis(n) * vec3f(cos(a) * r, sin(a) * r, sqrt(max(0.0, 1.0 - r2))));
}
// visible-normal GGX sample; returns half vector
fn ggxH(v: vec3f, n: vec3f, a: f32) -> vec3f {
  let B = basis(n); let ve = v * B;
  let vh = normalize(vec3f(a * ve.x, a * ve.y, max(ve.z, 1e-4)));
  let l2 = vh.x * vh.x + vh.y * vh.y;
  var t1 = vec3f(1.0, 0.0, 0.0); if (l2 > 1e-8) { t1 = vec3f(-vh.y, vh.x, 0.0) / sqrt(l2); }
  let t2 = cross(vh, t1);
  let r = sqrt(rnd()); let ph = 2.0 * PI * rnd(); let p1 = r * cos(ph); var p2 = r * sin(ph);
  let s = 0.5 * (1.0 + vh.z); p2 = (1.0 - s) * sqrt(max(0.0, 1.0 - p1 * p1)) + s * p2;
  let nh = p1 * t1 + p2 * t2 + sqrt(max(0.0, 1.0 - p1 * p1 - p2 * p2)) * vh;
  return normalize(B * vec3f(a * nh.x, a * nh.y, max(0.0, nh.z)));
}
fn g1(c: f32, a: f32) -> f32 { let t2 = (1.0 - c * c) / max(c * c, 1e-6); return 2.0 / (1.0 + sqrt(1.0 + a * a * t2)); }

fn sky(rd: vec3f) -> vec3f {
  if (u.tile.z == 1u) {   // studio
    var c = mix(vec3f(0.05, 0.055, 0.065), vec3f(0.18, 0.2, 0.24), clamp(rd.y * 0.5 + 0.5, 0.0, 1.0));
    c += vec3f(5.0) * smoothstep(0.80, 0.83, rd.y) * step(abs(rd.x), 0.6);
    c += vec3f(0.6, 1.3, 2.4) * smoothstep(0.75, 0.9, -rd.x) * step(rd.y, 0.5) * step(0.0, rd.y);
    c += vec3f(2.4, 1.0, 0.4) * smoothstep(0.75, 0.9, rd.x) * step(rd.y, 0.4) * step(0.0, rd.y);
    return c;
  }
  let y = max(rd.y, 0.0);
  let p = rd.xz / (y + 0.12);
  let cl = fbm3(vec3f(p * 0.9, 3.0));
  let glow = exp(-y * 3.2);
  var c = mix(vec3f(0.010, 0.012, 0.024), vec3f(0.105, 0.055, 0.10), glow);
  c *= 0.40 + 3.4 * smoothstep(0.36, 0.74, cl);
  return c;
}
fn fogAmb(rd: vec3f) -> vec3f { return mix(vec3f(0.050, 0.030, 0.066), vec3f(0.022, 0.024, 0.045), clamp(rd.y * 2.0, 0.0, 1.0)) * u.fog.y; }

// ---- lights -------------------------------------------------------------
struct LS { l: vec3f, d: f32, c: vec3f };
fn lightPoint(i: u32, x: vec3f) -> LS {
  let L = lights[i]; var r: LS;
  if (L.p.w == 1.0) {     // soft point, not visible
    let z = 2.0 * rnd() - 1.0; let a = 2.0 * PI * rnd(); let s = sqrt(max(0.0, 1.0 - z * z));
    let q = L.p.xyz + vec3f(cos(a) * s, sin(a) * s, z) * L.e1.x;
    let w = q - x; let d2 = max(dot(w, w), 0.02); r.d = sqrt(d2); r.l = w / r.d; r.c = L.c.xyz / d2; return r;
  }
  let q = L.p.xyz + L.e1.xyz * (2.0 * rnd() - 1.0) + L.e2.xyz * (2.0 * rnd() - 1.0);
  let w = q - x; let d2 = max(dot(w, w), 1e-4); r.d = sqrt(d2); r.l = w / r.d;
  let cr = cross(L.e1.xyz, L.e2.xyz);          // area/4 * normal
  let cs = -dot(cr, r.l) * 4.0;
  r.c = L.c.xyz * max(select(cs, abs(cs), L.p.w == 2.0), 0.0) / d2;
  return r;
}
// Returns irradiance-weighted colour for normal n (or isotropic when vol), with one shadow ray.
var<private> lastL: vec3f; var<private> lastD: f32;
fn direct(x: vec3f, n: vec3f, vol: bool, rd: vec3f, g: f32, M: i32) -> vec3f {
  let N = u.tile.y; if (N == 0u) { return vec3f(0.0); }
  var ws = 0.0; var best: LS; var bestT = 0.0; var bf = 0.0;
  for (var k = 0; k < M; k++) {
    let r = rnd() * f32(N); var i = min(u32(r), N - 1u);
    if (rnd() > lights[i].e1.w) { i = u32(lights[i].e2.w); }
    let s = lightPoint(i, x);
    var f = max(dot(n, s.l), 0.0) / PI;
    if (vol) { let c = dot(rd, s.l); f = (1.0 - g * g) / (4.0 * PI * pow(1.0 + g * g - 2.0 * g * c, 1.5)); }
    let t = lum(s.c) * f; let w = t / max(lights[i].c.w, 1e-9);
    ws += w;
    if (w > 0.0 && rnd() * ws < w) { best = s; bestT = t; bf = f; }
  }
  if (bestT <= 0.0) { return vec3f(0.0); }
  lastL = best.l; lastD = best.d;
  let h = trace(x + n * select(2e-3, 0.0, vol), best.l, best.d - 0.02, true);
  if (h.tri != 0xffffffffu) { return vec3f(0.0); }
  var o = best.c * bf * (ws / f32(M)) / bestT * exp(-u.fog.x * best.d);
  if (vol) { let q = max(o.x, max(o.y, o.z)); if (q > 3.0) { o *= 3.0 / q; } }
  return o;
}

// ---- volumes: spray, vapour, flame ---------------------------------------
struct Vol { d: f32, e: vec3f };
fn volume(p: vec3f) -> Vol {
  var o: Vol; let j = toJet(p); let T = u.misc.x;
  // flames: two nozzles at x = +-0.92, z from 17.75 aft
  let fz = j.z - 17.7;
  if (fz > 0.0 && fz < 13.0 && u.misc.y > 0.0) {
    let q = vec2f(abs(j.x) - 0.92, j.y + 0.02);
    let wob = (noise3(vec3f(j.xy * 2.2, j.z * 1.1 - T * 9.0)) - 0.5) * 0.34 * smoothstep(0.5, 6.0, fz);
    let r = length(q) + wob;
    let R = 0.50 * (1.0 - fz / 15.0) ;
    let core = exp(-pow(r / (R * 0.55), 2.0) * 1.7);
    let shell = exp(-pow(r / (R * 1.05), 2.0) * 2.2);
    let fade = exp(-fz * 0.23) * smoothstep(13.0, 6.0, fz);
    let dia = pow(0.5 + 0.5 * cos(fz * 2.0 * PI / 1.25 - 0.6), 6.0) * exp(-fz * 0.20);
    o.e += u.misc.y * (vec3f(13.0, 2.6, 0.26) * shell * fade + vec3f(24.0, 11.0, 4.2) * core * fade * (0.30 + 2.6 * dia) + vec3f(0.5, 0.7, 2.6) * shell * exp(-fz * 1.5));
  }
  // condensation pouring off the upper wing roots, streaming aft
  if (u.fog.w > 0.0 && j.z > 7.0 && j.z < 26.0) {
    let ax = abs(j.x); let s = j.z - 7.6;
    let sheetY = j.y - 0.42 - 0.05 * s;
    let sp = exp(-pow((ax - 2.75 - 0.12 * s) / (0.75 + 0.07 * s), 2.0));
    let th = 0.16 + 0.075 * max(s, 0.0);
    let n = fbm3(vec3f(j.x * 1.5, j.y * 2.4, j.z * 0.42 - T * 5.0) + 7.0);
    let dd = sp * exp(-pow(sheetY / th, 2.0)) * smoothstep(0.36, 0.72, n) * smoothstep(0.0, 1.6, s) * smoothstep(17.0, 5.0, s);
    o.d += dd * 1.15 * u.fog.w;
    // tip vortex ropes
    let tz = j.z - 12.7;
    if (tz > 0.0) {
      let c = vec2f(ax - 6.68 + 0.02 * tz, j.y - 0.14 - 0.10 * sin(tz * 1.3) * smoothstep(0.0, 4.0, tz));
      let rr = 0.045 + 0.022 * tz;
      o.d += 2.6 * u.fog.w * exp(-dot(c, c) / (rr * rr)) * exp(-tz * 0.16) * (0.5 + noise3(vec3f(j.xy * 5.0, j.z * 2.0)));
    }
  }
  // spray torn off the river under the low wing: two curling sheets with ragged tops
  if (u.fog.z > 0.0 && p.y < 9.0) {
    let tip = vec3f(u.k0.w, 0.0, u.k2.w) + toWorldD(vec3f(0.0, 0.0, 11.0));
    let back = normalize(vec3f(u.k0.z, 0.0, u.k2.z)); let side = vec3f(back.z, 0.0, -back.x);
    let rel = p - vec3f(tip.x, 0.0, tip.z) + vec3f(u.k0.y, 0.0, u.k2.y) * 1.2; let s = dot(rel, back) + 0.6; let c = dot(rel, side);
    if (s > 0.0 && s < 40.0) {
      let H = 5.2 * (1.0 - exp(-s * 0.30)) + 0.5; let hh = p.y / H;
      let w = 0.16 + 0.115 * s; let lean = w * (0.45 + 1.25 * hh * hh);
      let q = vec3f(c * 1.1, p.y * 0.95 - s * 0.32, s * 0.62);
      let warp = vec3f(noise3(q * 1.7), noise3(q * 1.7 + 9.0), noise3(q * 1.7 + 21.0)) - 0.5;
      let n = fbm3(q * 1.9 + warp * 1.5); let fine = noise3(q * vec3f(15.0, 9.0, 13.0)) * 0.6 + noise3(q * 31.0) * 0.4;
      let th = 0.10 + 0.055 * s;
      let sheet = exp(-pow((abs(c) - lean) / th, 2.0)) + 0.45 * exp(-pow(c / (w * 0.9), 2.0)) * smoothstep(0.75, 0.1, hh);
      let top = smoothstep(0.55 + 0.75 * n, 0.12 + 0.35 * n, hh);
      let dn = sheet * top * smoothstep(0.42, 0.60, n * 0.75 + fine * 0.26) * smoothstep(0.0, 1.2, s) * exp(-s * 0.055);
      o.d += u.fog.z * 2.7 * dn;
    }
  }
  return o;
}
fn volBox(ro: vec3f, rd: vec3f) -> vec2f {   // union box in world space around jet wake
  let c = vec3f(u.k0.w, 0.0, u.k2.w) + toWorldD(vec3f(0.0, 0.0, 22.0));
  let mn = vec3f(c.x - 26.0, 0.0, c.z - 26.0); let mx = vec3f(c.x + 26.0, 24.0, c.z + 26.0);
  let a = (mn - ro) / rd; let b = (mx - ro) / rd; let lo = min(a, b); let hi = max(a, b);
  return vec2f(max(max(lo.x, lo.y), max(lo.z, 0.0)), min(hi.x, min(hi.y, hi.z)));
}
struct Med { L: vec3f, T: f32 };
fn march(ro: vec3f, rd: vec3f, tmax: f32, steps: i32) -> Med {
  var m = Med(vec3f(0.0), 1.0);
  if (u.tile.z == 1u) { return m; }
  let bt = volBox(ro, rd); let t0 = bt.x; let t1 = min(bt.y, tmax);
  if (t1 <= t0) { return m; }
  let dt = (t1 - t0) / f32(steps); var wsum = 0.0; var ps = vec3f(0.0);
  for (var i = 0; i < steps; i++) {
    let p = ro + rd * (t0 + (f32(i) + rnd()) * dt);
    let v = volume(p);
    m.L += m.T * v.e * dt;
    if (v.d > 0.0) {
      let a = 1.0 - exp(-v.d * dt); let w = m.T * a; m.T *= 1.0 - a;
      wsum += w; if (rnd() * wsum < w) { ps = p; }
    }
  }
  if (wsum > 1e-4) {
    var li = direct(ps, vec3f(0.0), true, rd, 0.45, 12);
    if (lum(li) > 0.0) {      // the mist shades itself
      let far = min(lastD, 5.0); var od = 0.0;
      for (var i = 0; i < 6; i++) { let a = (f32(i) + rnd()) / 6.0; od += volume(ps + lastL * far * a * a).d * 2.0 * a * far / 6.0; }
      li *= 0.80 * exp(-od) + 0.20 * exp(-od * 0.25);
    }
    m.L += wsum * 0.92 * (li * 1.9 + fogAmb(vec3f(0.0, 0.3, 0.0)) * 2.0);
  }
  return m;
}

// ---- surfaces -------------------------------------------------------------
struct Surf { base: vec3f, rough: f32, metal: f32, coat: f32, crough: f32, emis: vec3f, n: vec3f, cn: vec3f, thru: vec3f, kind: i32 };
fn grooveGrad(uv: vec2f, l: i32) -> vec2f {
  let e = vec2f(1.0 / 4096.0, 1.0 / 3072.0) * 0.8;
  let a = textureSampleLevel(skin, smp, uv + vec2f(e.x, 0.0), l, 0.0).r - textureSampleLevel(skin, smp, uv - vec2f(e.x, 0.0), l, 0.0).r;
  let b = textureSampleLevel(skin, smp, uv + vec2f(0.0, e.y), l, 0.0).r - textureSampleLevel(skin, smp, uv - vec2f(0.0, e.y), l, 0.0).r;
  return vec2f(a, b);
}
fn beads(p: vec2f, dens: f32) -> vec3f {  // water drops: xy = slope, z = mask
  var o = vec3f(0.0);
  for (var k = 0; k < 2; k++) {
    let sc = select(24.0, 52.0, k == 1); let q = p * sc + f32(k) * 19.7; let c = floor(q);
    let hh = (u32(i32(c.x) + 40000) * 7919u) ^ (u32(i32(c.y) + 40000) * 104729u) ^ u32(k);
    if (h1(hh) > dens) { continue; }
    let ce = vec2f(h1(hh + 11u), h1(hh + 23u)) * 0.5 + 0.25; let r = 0.10 + 0.17 * h1(hh + 5u);
    let d = (q - c - ce) * vec2f(1.0, 0.75); let l = length(d) / r;
    if (l < 1.0) { o = vec3f(d / r * 0.9, 1.0); }
  }
  return o;
}
fn waterN(p: vec3f, dist: f32) -> vec3f {
  var g = vec2f(0.0); let T = u.misc.x;
  var a = 0.040; var f = 0.20; var q = p.xz;
  for (var i = 0; i < 8; i++) {
    let e = 0.06 / f; let o = f32(i) * 13.1; let d = q * f + vec2f(o, o * 0.7 + T * 0.3);
    let c = noise2(d);
    let sl = vec2f(noise2(d + vec2f(0.05, 0.0)) - c, noise2(d + vec2f(0.0, 0.05)) - c) * 20.0;
    g += sl * a * 0.5; f *= 1.97; a *= 0.90; q = vec2f(q.x * 0.8 - q.y * 0.6, q.x * 0.6 + q.y * 0.8);
  }
  // rain rings
  for (var k = 0; k < 3; k++) {
    let sc = 1.15 + 0.6 * f32(k); let qq = p.xz * sc + f32(k) * 31.0; let c = floor(qq);
    let hh = (u32(i32(c.x) + 40000) * 7919u) ^ (u32(i32(c.y) + 40000) * 104729u) ^ u32(k + 5);
    let ce = vec2f(h1(hh + 1u), h1(hh + 2u)) * 0.4 + 0.3; let ph = fract(h1(hh + 3u) + T * 0.8);
    let d = qq - c - ce; let l = length(d) + 1e-5; let R = ph * 0.42; let w = 0.035;
    let ring = (l - R) / w; if (abs(ring) < 3.0) { g += d / l * ring * exp(-ring * ring) * (1.0 - ph) * 0.42 * step(l, 0.45); }
  }
  let k = 1.0 / (1.0 + dist * 0.004);
  return normalize(vec3f(-g.x * k, 1.0, -g.y * k));
}
fn roomLight(s: u32, uv: vec2f, rdL: vec3f, dim: vec3f) -> vec3f {
  // interior mapping: rdL in window space (x right, y up, z into the room)
  let p = vec3f(uv.x * dim.x, uv.y * dim.y, 0.0); let r = select(rdL, vec3f(1e-4), abs(rdL) < vec3f(1e-4));
  let tx = select(-p.x / r.x, (dim.x - p.x) / r.x, r.x > 0.0);
  let ty = select(-p.y / r.y, (dim.y - p.y) / r.y, r.y > 0.0);
  let tz = dim.z / max(r.z, 1e-3); let t = min(tx, min(ty, tz)); let q = p + r * t;
  let hue = h1(s + 9u);
  var lc = mix(vec3f(1.0, 0.62, 0.30), vec3f(1.0, 0.83, 0.62), h1(s + 3u));
  if (hue > 0.86) { lc = vec3f(0.62, 0.85, 1.0); } else if (hue > 0.80) { lc = vec3f(0.95, 0.45, 0.75); }
  let wall = mix(vec3f(0.75, 0.70, 0.62), vec3f(0.45, 0.52, 0.60), h1(s + 4u));
  let lp = vec3f(dim.x * (0.3 + 0.4 * h1(s + 6u)), dim.y * 0.93, dim.z * 0.45);
  let dl = q - lp; var c = wall * (0.45 + 1.5 / (0.6 + dot(dl, dl)));
  if (ty <= tx && ty <= tz) {
    if (r.y > 0.0) { c = vec3f(0.8) * 0.8 + vec3f(7.0) * step(abs(q.x - lp.x), 0.45) * step(abs(fract(q.z * 0.6) - 0.5), 0.18); }
    else { c *= vec3f(0.5, 0.36, 0.26); }
  } else if (tz < tx) {
    let f = vec2f(q.x / dim.x, q.y / dim.y);           // back wall: shelves, picture, door
    let sh = step(fract(f.y * 5.0), 0.12) * step(f.y, 0.75) * step(h1(s + 13u), 0.5);
    c *= 1.0 - 0.5 * sh;
    let bx = floor(f.x * 14.0); if (h1(s + 13u) < 0.5 && f.y < 0.75) { c *= 0.35 + 0.9 * vec3f(h1(s + u32(bx) + u32(floor(f.y * 5.0)) * 17u), h1(s + u32(bx) * 3u + 5u), h1(s + u32(bx) * 7u + 8u)); }
    else if (abs(f.x - 0.6) < 0.16 && abs(f.y - 0.6) < 0.16) { c *= vec3f(0.3, 0.4, 0.6); }
  }
  // furniture card at mid depth
  let tm = dim.z * (0.25 + 0.4 * h1(s + 21u)) / max(r.z, 1e-3);
  if (tm < t) { let m = p + r * tm; let fx = m.x / dim.x; let hh = dim.y * (0.16 + 0.26 * h1(s + 31u + u32(floor(fx * 4.0)))); if (m.y < hh && m.y > 0.0) { c = c * 0.12; } }
  // blinds / curtains
  let cu = h1(s + 41u);
  if (cu < 0.28) { let e = 0.18 + 0.25 * h1(s + 42u); if (uv.x < e || uv.x > 1.0 - e) { c = lc * 0.55 * (0.75 + 0.25 * sin(uv.x * 90.0)); return c * 0.9; } }
  else if (cu < 0.46) { let e = 0.25 + 0.6 * h1(s + 43u); if (uv.y > 1.0 - e) { c = lc * 0.42 * (0.8 + 0.2 * step(0.3, fract(uv.y * 26.0))); return c; } }
  return c * lc;
}
fn surface(tri: u32, bu: f32, bv: f32, rd: vec3f, x: vec3f, dist: f32, prim: bool) -> Surf {
  var s: Surf; let a = tri * 10u; let mi = bitcast<u32>(tris[tri * 3u].w); let m = mats[mi];
  let w0 = 1.0 - bu - bv;
  let ng = normalize(cross(tris[tri * 3u + 1u].xyz, tris[tri * 3u + 2u].xyz));
  var n = normalize(oct(attrs[a]) * w0 + oct(attrs[a + 3u]) * bu + oct(attrs[a + 6u]) * bv);
  let uv = vec2f(bitcast<f32>(attrs[a + 1u]), bitcast<f32>(attrs[a + 2u])) * w0 + vec2f(bitcast<f32>(attrs[a + 4u]), bitcast<f32>(attrs[a + 5u])) * bu + vec2f(bitcast<f32>(attrs[a + 7u]), bitcast<f32>(attrs[a + 8u])) * bv;
  let sd = attrs[a + 9u];
  let front = dot(n, rd) < 0.0;
  if (!front) { n = -n; }
  s.n = n; s.cn = n; s.base = m.base.xyz; s.rough = m.prm.x; s.metal = m.prm.y; s.coat = m.prm.z; s.crough = m.prm.w; s.emis = m.emi.xyz; s.kind = 0; s.thru = vec3f(1.0);
  let ty = i32(m.base.w);
  switch ty {
    case 1: {       // jet skin
      let p = toJet(x); let nj = toJetD(select(-n, n, front));
      var l = 0; var q = vec2f(p.z / 19.5, 0.5 + p.x / 14.625); var du = vec3f(0.0, 0.0, 1.0); var dv = vec3f(1.0, 0.0, 0.0);
      if (abs(nj.y) < 0.50) { l = 2; q = vec2f(p.z / 19.5, 0.5 - p.y / 14.625); dv = vec3f(0.0, -1.0, 0.0); if (p.x < 0.0) { q.y = q.y; } }
      else if (nj.y < 0.0) { l = 1; }
      var t = textureSampleLevel(skin, smp, q, l, 0.0);
      if (l == 2 && nj.x > 0.0) { t.a = textureSampleLevel(skin, smp, vec2f(2.0 * 15.264 / 19.5 - q.x, q.y), l, 0.0).a; }
      let gg = grooveGrad(q, l);
      let bn = normalize(nj + (du * gg.x + dv * gg.y) * 0.55 * 1.0);
      var nw = toWorldD(bn); if (dot(nw, rd) > 0.0) { nw = n; }
      s.n = nw; s.cn = nw;
      let tone = 0.45 + 1.1 * t.b;
      s.base = mix(m.base.xyz * tone, m.ext.xyz, t.g);
      s.metal = mix(m.prm.y, 0.25, t.g);
      s.base = mix(s.base, vec3f(0.75), t.a * 0.85);
      s.base *= 1.0 - 0.90 * t.r;
      s.rough = clamp(m.prm.x * (0.55 + 0.9 * t.b) + 0.5 * t.r, 0.08, 1.0);
      s.coat = m.prm.z * (1.0 - 0.6 * t.r);
      if (u.misc.z > 0.0) {
        var bp = p.zx; if (l == 2) { bp = p.zy; }
        let b = beads(bp, 0.30 * u.misc.z);
        if (b.z > 0.0) { let d = du * b.x + select(vec3f(1.0, 0.0, 0.0), vec3f(0.0, 1.0, 0.0), l == 2) * b.y; let c = toWorldD(normalize(nj + d * 0.8)); if (dot(c, rd) < 0.0) { s.cn = c; s.coat = 1.0; s.crough = 0.02; } }
      }
    }
    case 2: {       // window with a room behind it
      let c = cross(vec3f(0.0, 1.0, 0.0), ng); let tx = normalize(c);
      let inn = select(-ng, ng, dot(ng, rd) > 0.0);
      let rl = vec3f(dot(rd, tx), rd.y, dot(rd, inn));
      let lit = h1(sd + 77u) < m.ext.w;
      s.base = vec3f(0.01); s.rough = 0.05; s.metal = 0.0; s.coat = 1.0; s.crough = 0.015 + 0.02 * h1(sd);
      let wob = (vec2f(h1(sd + 1u), h1(sd + 2u)) - 0.5) * 0.012; s.cn = normalize(n + tx * wob.x + vec3f(0.0, wob.y, 0.0));
      var uu = uv; if (dot(tx, vec3f(1.0)) < -10.0) { uu.x = 1.0 - uu.x; }
      if (lit) { s.emis = roomLight(sd, uu, rl, m.ext.xyz) * m.emi.xyz * (0.10 + 1.25 * h1(sd + 55u) * h1(sd + 56u)); }
      else { s.emis = roomLight(sd, uu, rl, m.ext.xyz) * m.emi.xyz * 0.012; }
    }
    case 3: { s.kind = 3; }
    case 4: {       // river
      s.kind = 4; s.n = waterN(x, dist); s.cn = s.n; s.base = vec3f(0.006, 0.012, 0.016); s.rough = 0.045; s.metal = 0.0; s.coat = 0.0;
      if (dot(s.n, rd) > -0.02) { s.n = normalize(s.n - rd * (dot(s.n, rd) + 0.03)); s.cn = s.n; }
      if (u.fog.z > 0.0) {
        let back = normalize(vec3f(u.k0.z, 0.0, u.k2.z)); let side = vec3f(back.z, 0.0, -back.x);
        let tip = vec3f(u.k0.w, 0.0, u.k2.w) + toWorldD(vec3f(0.0, 0.0, 12.0));
        let rel = x - vec3f(tip.x, 0.0, tip.z); let ss = dot(rel, back) + 1.5; let c = dot(rel, side);
        if (ss > 0.0) { let w = 0.5 + 0.17 * ss; let fo = exp(-pow(c / w, 2.0)) * exp(-ss * 0.05) * smoothstep(0.42, 0.62, fbm3(vec3f(x.x * 1.6, 1.0, x.z * 1.6)) + 0.10); s.base = mix(s.base, vec3f(0.75), fo * 0.8); s.rough = mix(s.rough, 0.6, fo); }
      }
    }
    case 5: {       // glowing sign from the atlas
      let t = textureSampleLevel(atlas, smp, uv, 0.0);
      s.emis = t.rgb * t.rgb * m.emi.xyz; s.base = vec3f(0.02); s.coat = 0.6; s.crough = 0.08;
    }
    case 6: {       // wall: m.ext.x = 0 concrete, 1 brick, 2 metal panel
      var c = cross(vec3f(0.0, 1.0, 0.0), ng); if (dot(c, c) < 0.01) { c = vec3f(1.0, 0.0, 0.0); } let tx = normalize(c);
      let p2 = vec2f(dot(x, tx), x.y); let k = m.ext.x;
      let gr = fbm3(x * 0.55); let streak = noise2(vec2f(p2.x * 2.2, p2.y * 0.08));
      var h = 0.0;
      if (k == 1.0) {
        let r = floor(p2.y / 0.085); let q = vec2f(p2.x / 0.25 + 0.5 * (r - 2.0 * floor(r * 0.5)), p2.y / 0.085); let f = fract(q);
        let mo = step(f.x, 0.05) + step(f.y, 0.13); h = min(mo, 1.0);
        s.base *= 0.65 + 0.7 * h2i(vec2i(floor(q))); s.base = mix(s.base, vec3f(0.16, 0.15, 0.14), h);
      } else if (k == 2.0) {
        let f = fract(p2 / vec2f(1.5, 0.95)); let mo = max(step(f.x, 0.012), step(f.y, 0.018)); s.base *= 1.0 - 0.7 * mo; s.base *= 0.85 + 0.3 * h2i(vec2i(floor(p2 / vec2f(1.5, 0.95))));
      }
      s.base *= (0.55 + 0.75 * gr) * (0.62 + 0.55 * streak);
      s.rough = clamp(s.rough * (0.7 + 0.5 * gr), 0.08, 1.0);
    }
    case 7: {       // nozzle metal: heat colours along the petals
      let p = toJet(x); let k = clamp((p.z - 16.3) / 1.6, 0.0, 1.0);
      let r = length(vec2f(abs(p.x) - 0.92, p.y + 0.02));
      s.base = mix(vec3f(0.16, 0.155, 0.15), mix(vec3f(0.30, 0.20, 0.13), vec3f(0.17, 0.16, 0.24), noise2(vec2f(p.z * 6.0, atan2(p.y, abs(p.x) - 0.92) * 3.0))), k);
      if (r < 0.60 && m.ext.x > 0.5) { let dz = clamp((17.75 - p.z) / 2.0, 0.0, 1.0); s.emis = mix(vec3f(2.2, 0.42, 0.06), vec3f(13.0, 4.6, 1.2), dz * dz) * u.misc.y * m.ext.y; }
    }
    case 9: {       // wet pavement
      let w = smoothstep(0.42, 0.60, fbm3(vec3f(x.x * 0.35, 0.0, x.z * 0.35)));
      s.base *= mix(1.0, 0.45, w) * (0.7 + 0.6 * noise2(x.xz * 9.0)); s.rough = mix(0.42, 0.05, w); s.coat = w; s.crough = 0.03;
      let f = fract(x.xz / 0.9); if (min(f.x, f.y) < 0.02) { s.base *= 0.4; }
    }
    default: {}
  }
  return s;
}

fn fres(f0: vec3f, c: f32) -> vec3f { let k = pow(clamp(1.0 - c, 0.0, 1.0), 5.0); return f0 + (1.0 - f0) * k; }

fn path(ro0: vec3f, rd0: vec3f, pix: u32) -> vec3f {
  var ro = ro0; var rd = rd0; var T = vec3f(1.0); var L = vec3f(0.0); var spec = true; var specDepth = 0; var pass3 = 0;
  let sig = u.fog.x; let city = u.tile.z == 0u;
  for (var b = 0; b < i32(u.size.w); b++) {
    let h = trace(ro, rd, 1500.0, false); let miss = h.tri == 0xffffffffu;
    if (city) {
      if (b == 0 || (spec && b == 1)) { let m = march(ro, rd, h.t, select(24, 84, b == 0)); L += T * m.L; T *= m.T; }
      let len = min(h.t, 700.0);
      if (b == 0) {     // single scattering from every light into the camera ray
        let tm = min(len, 220.0); let a = rnd(); let t = tm * a * a; let pdf = 1.0 / (2.0 * max(a, 1e-3) * tm);
        L += T * direct(ro + rd * t, vec3f(0.0), true, rd, 0.55, 10) * sig * exp(-sig * t) / pdf;
      }
      let tr = exp(-sig * len); L += T * fogAmb(rd) * (1.0 - tr); T *= tr;
    }
    if (miss) { L += T * sky(rd); if (b == 0 && u.size.z == 0u) { aux[pix * 2u] = vec4f(0.0, 0.0, 0.0, 1500.0); aux[pix * 2u + 1u] = vec4f(0.5); } break; }
    let x = ro + rd * h.t; let mi = bitcast<u32>(tris[h.tri * 3u].w);
    var s = surface(h.tri, h.u, h.v, rd, x, h.t, b == 0);
    if (b == 0 && u.size.z < 16u) {
      if (u.size.z == 0u) { aux[pix * 2u] = vec4f(0.0); aux[pix * 2u + 1u] = vec4f(0.0); }
      aux[pix * 2u] += vec4f(s.n, h.t) / 16.0; aux[pix * 2u + 1u] += vec4f(s.base, f32(mi)) / 16.0;
    }
    // lights already sampled directly are skipped after a diffuse bounce
    if (mats[mi].emi.w == 0.0 || spec) { var e = s.emis; if (b > 0) { e = min(e, vec3f(16.0)); } L += T * e; }
    if (s.kind == 3) {      // canopy glass: thin, gold tinted
      let c = abs(dot(rd, s.n)); let F = fres(vec3f(0.62, 0.40, 0.13), c);
      let p = clamp(lum(F) + 0.15, 0.1, 0.9);
      if (rnd() < p) { rd = reflect(rd, s.n); ro = x + s.n * 1e-3; T *= F / p; spec = true; }
      else { T *= (1.0 - F) * vec3f(0.95, 0.80, 0.55) / (1.0 - p); ro = x + rd * 2e-3; }
      pass3++; if (pass3 > 4) { break; }
      continue;
    }
    let v = -rd; var done = false;
    if (s.coat > 0.0) {
      let F = (0.055 + 0.945 * pow(1.0 - clamp(dot(v, s.cn), 0.0, 1.0), 5.0)) * s.coat; let p = clamp(F * 2.0 + 0.08, 0.05, 0.85);
      if (rnd() < p) {
        let a = max(s.crough * s.crough, 2e-4); let hh = ggxH(v, s.cn, a); rd = reflect(-v, hh);
        if (dot(rd, s.cn) <= 0.0) { break; }
        T *= F * g1(max(dot(rd, s.cn), 1e-3), a) / p; spec = true; done = true;
      } else { T *= (1.0 - F) / (1.0 - p); }
    }
    if (!done) {
      let f0 = mix(vec3f(select(0.04, 0.02, s.kind == 4)), s.base, s.metal);
      let c = clamp(dot(v, s.n), 0.0, 1.0); let Fm = fres(f0, c); let df = s.base * (1.0 - s.metal);
      let ps = clamp(lum(Fm) / (lum(Fm) + lum(df) * 0.9 + 1e-4), 0.08, 1.0);
      if (rnd() < ps) {
        let a = max(s.rough * s.rough, 2e-4); let hh = ggxH(v, s.n, a); rd = reflect(-v, hh);
        if (dot(rd, s.n) <= 0.0) { if (s.kind == 4) { rd.y = abs(rd.y) + 0.01; rd = normalize(rd); } else { break; } }
        T *= fres(f0, clamp(dot(v, hh), 0.0, 1.0)) * g1(max(dot(rd, s.n), 1e-3), a) / ps; spec = true;
      } else {
        T *= df * (1.0 - lum(Fm)) / (1.0 - ps);
        L += T * direct(x, s.n, false, rd, 0.0, 12);
        rd = cosDir(s.n); spec = false;
      }
    }
    ro = x + s.n * 2e-3;
    let q = max(T.x, max(T.y, T.z)); if (b > 1) { let k = clamp(q, 0.05, 0.95); if (rnd() > k) { break; } T /= k; }
  }
  return L;
}

@compute @workgroup_size(8, 8)
fn main(@builtin(global_invocation_id) g: vec3u) {
  let px = vec2u(g.x, g.y + u.tile.x); if (px.x >= u.size.x || px.y >= u.size.y) { return; }
  let i = px.y * u.size.x + px.x; seed = hashu(i ^ hashu(u.size.z * 9781u + 17u));
  let j = vec2f(rnd() + rnd(), rnd() + rnd()) * 0.75 - 0.75 + 0.5;    // soft pixel filter
  let sc = (vec2f(px) + j) / vec2f(u.size.xy) * 2.0 - 1.0; let asp = f32(u.size.y) / f32(u.size.x);
  let d = u.fwd.xyz + u.right.xyz * sc.x * u.right.w - u.up.xyz * sc.y * u.right.w * asp;
  let foc = u.cam.xyz + d * u.fwd.w; let la = 2.0 * PI * rnd(); let lr = sqrt(rnd()) * u.up.w;
  let ro = u.cam.xyz + u.right.xyz * cos(la) * lr + u.up.xyz * sin(la) * lr;
  var c = path(ro, normalize(foc - ro), i);
  if (any(c != c)) { c = vec3f(0.0); }
  let m = max(c.x, max(c.y, c.z)); let cap = u.misc.w; if (m > cap) { c *= cap / m; }
  if (u.size.z == 0u) { accum[i] = vec4f(0.0); }
  accum[i] += vec4f(c, 1.0);
}


