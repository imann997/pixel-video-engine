// Film renderer: shadows, live reflections on the jet and river, neon light, effects.
struct P {
  vp: mat4x4f, jet: mat4x4f, svp: mat4x4f,
  eye: vec4f, right: vec4f, up: vec4f, fwd: vec4f,   // w: level, tan(h/2), time, height/width
  s: vec4f,                                           // flame, flash on the jet, lightning, rain time
  sun: vec4f,                                         // direction, shadow on
  ring: vec4f,                                        // centre xy (0..1), radius, side (0 all, 1 inside, -1 outside)
  m: vec4f,                                           // weight, speed blur, seconds since upgrade, jet kind
  noz: vec4f, fcol: vec4f,                            // nozzle position, flame colour
};
struct Mat { base: vec4f, prm: vec4f, emi: vec4f, ext: vec4f };
@group(0) @binding(0) var<uniform> p: P;
@group(0) @binding(1) var<storage, read> boxes: array<vec4f>;
@group(0) @binding(2) var<storage, read> sprites: array<vec4f>;
@group(0) @binding(3) var<storage, read> mats: array<Mat>;
@group(0) @binding(4) var<storage, read> offs: array<vec4f>;
@group(0) @binding(5) var skin: texture_2d_array<f32>;
@group(0) @binding(6) var atlas: texture_2d<f32>;
@group(0) @binding(7) var smp: sampler;
@group(0) @binding(8) var<storage, read> glows: array<vec4f>;
@group(1) @binding(0) var shadow: texture_depth_2d;
@group(1) @binding(1) var cmp: sampler_comparison;
@group(1) @binding(2) var env: texture_cube<f32>;
@group(1) @binding(3) var refl: texture_2d<f32>;
@group(2) @binding(0) var scene: texture_2d<f32>;
override FLIP: f32 = 1.0;

fn L() -> f32 { return p.eye.w; }
fn hu(x: u32) -> u32 { var h = x * 747796405u + 2891336453u; h = ((h >> ((h >> 28u) + 4u)) ^ h) * 277803737u; return (h >> 22u) ^ h; }
fn h1(x: u32) -> f32 { return f32(hu(x) >> 8u) / 16777216.0; }
fn h2i(q: vec2i) -> f32 { return h1((u32(q.x) * 73856093u) ^ hu(u32(q.y))); }
fn n2(q: vec2f) -> f32 { let i = vec2i(floor(q)); let f = fract(q); let w = f * f * (3.0 - 2.0 * f); return mix(mix(h2i(i), h2i(i + vec2i(1, 0)), w.x), mix(h2i(i + vec2i(0, 1)), h2i(i + vec2i(1, 1)), w.x), w.y); }
fn fbm(q0: vec2f) -> f32 { var q = q0; var a = 0.5; var s = 0.0; for (var i = 0; i < 4; i++) { s += a * n2(q); q = vec2f(q.x * 1.6 - q.y * 1.2, q.x * 1.2 + q.y * 1.6) + 7.3; a *= 0.5; } return s; }
fn lum(c: vec3f) -> f32 { return dot(c, vec3f(0.2126, 0.7152, 0.0722)); }

fn sunc() -> vec3f { let l = L(); if (l > 14.5) { return vec3f(0.0); } if (l > 12.5) { return vec3f(4.6, 2.3, 0.95); } return vec3f(1.75, 1.62, 1.40); }
fn sky(d: vec3f) -> vec3f {
  let y = max(d.y, 0.0); let l = L();
  if (l < 12.5) {
    var c = mix(vec3f(0.66, 0.80, 0.90), vec3f(0.12, 0.34, 0.72), pow(y, 0.55));
    if (l > 7.5) { let q = d.xz / (y + 0.10); let k = smoothstep(0.52, 0.78, fbm(q * 1.1 + vec2f(3.0, p.eye.z * 0.002))); c = mix(c, vec3f(0.98), k * smoothstep(0.02, 0.22, y) * 0.9); }
    return c + vec3f(1.0, 0.9, 0.7) * pow(max(dot(d, p.sun.xyz), 0.0), 300.0) * 6.0;
  }
  if (l < 14.5) {
    let s = max(dot(d, p.sun.xyz), 0.0); var c = mix(vec3f(1.30, 0.66, 0.26), vec3f(0.17, 0.17, 0.40), pow(y, 0.50));
    let q = d.xz / (y + 0.14); let k = smoothstep(0.42, 0.74, fbm(q * vec2f(0.9, 0.5) + 11.0)); c = mix(c, vec3f(1.45, 0.58, 0.36), k * 0.75 * smoothstep(0.0, 0.2, y));
    return c + vec3f(1.2, 0.62, 0.22) * pow(s, 8.0) + vec3f(9.0, 5.0, 2.0) * pow(s, 700.0);
  }
  let q = d.xz / (y + 0.16); let k = fbm(q * 0.8 + vec2f(p.up.w * 0.02, 0.0)); var c = mix(vec3f(0.10, 0.045, 0.115), vec3f(0.008, 0.010, 0.026), pow(y, 0.42)) * (0.5 + 1.3 * k);
  return c + vec3f(0.55, 0.62, 1.0) * p.s.z * (0.15 + 1.2 * k * k);
}
fn fog(c: vec3f, w: vec3f) -> vec3f {
  let l = L(); let v = w - p.eye.xyz; let d = length(v); let n = v / d; if (l < 5.5) { return c; }
  let k = select(select(0.0011, 0.0013, l > 12.5), 0.0024, l > 14.5); var f = sky(normalize(vec3f(n.x, 0.03, n.z)));
  if (l > 12.5 && l < 14.5) { f *= 0.8; } if (l > 15.5) { f += vec3f(0.060, 0.026, 0.052); } if (l > 19.5) { f += vec3f(0.030, 0.014, 0.010); }
  return mix(f, c, exp(-d * k));
}
fn shade(w: vec3f, n: vec3f) -> f32 {
  if (p.sun.w < 0.5) { return 1.0; } let q = p.svp * vec4f(w + n * 0.12, 1.0); let u = vec2f(q.x * 0.5 + 0.5, 0.5 - q.y * 0.5); if (any(u < vec2f(0.0)) || any(u > vec2f(1.0)) || q.z > 1.0) { return 1.0; }
  var s = 0.0; for (var i = 0; i < 9; i++) { s += textureSampleCompareLevel(shadow, cmp, u + (vec2f(f32(i % 3), f32(i / 3)) - 1.0) * 0.00042, q.z - 0.0006); } return s / 9.0;
}
fn envl(d: vec3f, m: f32) -> vec3f { return textureSampleLevel(env, smp, d, m).rgb; }
fn flameLight(w: vec3f, n: vec3f) -> vec3f { let v = p.noz.xyz - w; let d2 = dot(v, v) + 1.5; return p.fcol.xyz * p.s.x * max(dot(n, v) / sqrt(d2) * 0.7 + 0.3, 0.0) * 9.0 / d2; }

struct V { @builtin(position) pos: vec4f, @location(0) w: vec3f, @location(1) n: vec3f, @location(2) @interpolate(flat) k: vec4f, @location(3) o: vec3f };
fn out(w: vec3f, n: vec3f, k: vec4f, o: vec3f) -> V { var v: V; v.pos = p.vp * vec4f(w.x, w.y * FLIP, w.z, 1.0); v.w = w; v.n = n; v.k = k; v.o = o; return v; }

// ---- plain block city (versions 5-10) ------------------------------------------------
@vertex fn vbox(@builtin(vertex_index) i: u32, @builtin(instance_index) j: u32) -> V {
  let a = boxes[j * 2u]; let b = boxes[j * 2u + 1u]; let f = i / 6u; let uv = array<vec2f, 6>(vec2f(0.0, 0.0), vec2f(1.0, 0.0), vec2f(0.0, 1.0), vec2f(0.0, 1.0), vec2f(1.0, 0.0), vec2f(1.0, 1.0))[i % 6u]; let ax = f / 2u; let s = f32(f % 2u); var q = vec3f(0.0); var n = vec3f(0.0);
  if (ax == 0u) { q = vec3f(s, uv.x, uv.y); n.x = s * 2.0 - 1.0; } else if (ax == 1u) { q = vec3f(uv.x, s, uv.y); n.y = s * 2.0 - 1.0; } else { q = vec3f(uv.x, uv.y, s); n.z = s * 2.0 - 1.0; }
  return out(mix(a.xyz, b.xyz, q), n, vec4f(a.w, b.w, b.xy - a.xy), q);
}
@fragment fn fbox(v: V) -> @location(0) vec4f {
  let l = L(); let mt = v.k.x; let sd = v.k.y; if ((mt == 6.0 || mt > 7.5) && l > 5.5) { discard; }
  if (l < 5.5 && (mt == 1.0 || mt == 2.0 || mt == 7.0)) { discard; }
  let pal = array<vec3f, 6>(vec3f(0.86, 0.42, 0.30), vec3f(0.30, 0.56, 0.66), vec3f(0.90, 0.70, 0.36), vec3f(0.56, 0.42, 0.62), vec3f(0.80, 0.78, 0.72), vec3f(0.36, 0.62, 0.48)); var c = pal[u32(sd * 991.0) % 6u];
  if (mt == 2.0 || mt == 8.0) { c = vec3f(0.55, 0.57, 0.58); if (l < 5.5) { c = vec3f(0.42, 0.43, 0.47); let r = abs(abs(v.w.x) - 13.0); if (r < 0.10 && fract(v.w.z / 6.0) < 0.5) { c = vec3f(0.95, 0.85, 0.4); } } }
  if (mt == 10.0) { c = array<vec3f, 4>(vec3f(0.95, 0.2, 0.2), vec3f(0.95), vec3f(1.0, 0.8, 0.1), vec3f(0.2, 0.4, 0.9))[u32(sd * 991.0) % 4u]; }
  if (mt == 7.0 || mt == 9.0) { c = vec3f(0.24, 0.55, 0.26); }
  if (abs(v.n.y) > 0.5 && (mt == 1.0 || mt == 6.0)) { let e = min(min(v.o.x, 1.0 - v.o.x), min(v.o.z, 1.0 - v.o.z)); c = mix(c, vec3f(0.9), 0.25); if (e < 0.07) { c *= 0.62; } }
  if (mt == 1.0 && abs(v.n.y) < 0.5 && l > 5.5) { if (fract(v.w.y / 6.0) < 0.10) { c *= 0.80; } }
  var o: vec3f; let nl = max(dot(v.n, p.sun.xyz), 0.0);
  if (l < 6.5 && l > 5.5) { o = c * (0.55 + 0.45 * max(v.n.y, 0.0) + 0.22 * abs(v.n.x)); }
  else { let ao = 0.55 + 0.45 * clamp(v.w.y / 26.0, 0.0, 1.0); o = c * (vec3f(0.36, 0.46, 0.60) * (0.75 + 0.35 * v.n.y) * ao + sunc() * 0.62 * nl * shade(v.w, v.n)); }
  return vec4f(fog(o, v.w), 1.0);
}
// ---- detailed city (11-20) -----------------------------------------------------------
struct VC { @builtin(position) pos: vec4f, @location(0) w: vec3f, @location(1) n: vec3f, @location(2) uv: vec2f, @location(3) @interpolate(flat) id: vec2u, @location(4) b1: vec3f, @location(5) b2: vec3f };
@vertex fn vcity(@location(0) a: vec3f, @location(1) n: vec4f, @location(2) uv: vec2f, @location(3) id: vec2u, @location(4) b1: vec4f, @location(5) b2: vec4f, @builtin(instance_index) j: u32) -> VC {
  let o = offs[j]; var v: VC; let w = vec3f(a.x * o.w + o.x, a.y + o.y, a.z + o.z); v.pos = p.vp * vec4f(w.x, w.y * FLIP, w.z, 1.0); v.w = w; v.n = vec3f(n.x * o.w, n.yz); v.uv = uv; v.id = id; v.b1 = b1.xyz * b1.xyz * 4.0; v.b2 = b2.xyz * b2.xyz * 4.0; return v;
}
fn room(s: u32, uv: vec2f, rdL: vec3f, dim: vec3f) -> vec3f {
  let q0 = vec3f(uv.x * dim.x, uv.y * dim.y, 0.0); let r = select(rdL, vec3f(1e-4), abs(rdL) < vec3f(1e-4)); let tx = select(-q0.x / r.x, (dim.x - q0.x) / r.x, r.x > 0.0); let ty = select(-q0.y / r.y, (dim.y - q0.y) / r.y, r.y > 0.0); let tz = dim.z / max(r.z, 1e-3); let t = min(tx, min(ty, tz)); let q = q0 + r * t;
  var lc = mix(vec3f(1.0, 0.58, 0.26), vec3f(1.0, 0.80, 0.58), h1(s + 3u)); let hue = h1(s + 9u); if (hue > 0.86) { lc = vec3f(0.60, 0.84, 1.0); } else if (hue > 0.80) { lc = vec3f(0.95, 0.42, 0.75); }
  let lp = vec3f(dim.x * 0.5, dim.y * 0.93, dim.z * 0.45); let dl = q - lp; var c = vec3f(0.7, 0.66, 0.6) * (0.4 + 1.4 / (0.6 + dot(dl, dl)));
  if (ty <= tx && ty <= tz) { if (r.y > 0.0) { c = vec3f(0.7) + 5.0 * step(abs(q.x - lp.x), 0.45) * step(abs(fract(q.z * 0.6) - 0.5), 0.18); } else { c *= vec3f(0.5, 0.36, 0.26); } }
  let cu = h1(s + 41u); if (cu < 0.28) { let e = 0.18 + 0.25 * h1(s + 42u); if (uv.x < e || uv.x > 1.0 - e) { return lc * 0.5; } } else if (cu < 0.46) { if (uv.y > 0.75 - 0.6 * h1(s + 43u)) { return lc * 0.38; } }
  return c * lc;
}
@fragment fn fcity(v: VC) -> @location(0) vec4f {
  let l = L(); if (FLIP < 0.0 && v.w.y < 0.0) { discard; }
  if (abs(v.w.x) < 33.0 && v.w.y > 29.0 && v.w.y < 42.0 && smoothstep(13.0, 30.0, distance(v.w, p.eye.xyz)) <= h2i(vec2i(v.pos.xy))) { discard; }   // bulb strings melt away near the lens
  let m = mats[v.id.x]; let ty = i32(m.base.w); let V_ = normalize(v.w - p.eye.xyz); var n = normalize(v.n); if (dot(n, V_) > 0.0) { n = -n; }
  let night = l > 14.5; let neon = l > 15.5; var base = m.base.xyz; var em = m.emi.xyz; var gl = m.prm.z * 0.5; var gr = 2.0; let dist = length(v.w - p.eye.xyz);
  if (ty == 2) {
    let tx = normalize(cross(vec3f(0.0, 1.0, 0.0), n)); let lit = h1(v.id.y + 77u) < select(0.10, m.ext.w * 0.92, night); base = vec3f(0.015, 0.02, 0.03); gl = select(1.0, 0.55, night); gr = 0.6;
    em = vec3f(0.0); if (lit) { em = room(v.id.y, v.uv, vec3f(dot(V_, tx), V_.y, -dot(V_, n)), m.ext.xyz) * m.emi.xyz * (0.12 + 1.2 * h1(v.id.y + 55u) * h1(v.id.y + 56u)) * select(0.5, 1.0, night); }
    n = normalize(n + tx * (h1(v.id.y + 1u) - 0.5) * 0.012);
  } else if (ty == 5) { let t = textureSampleLevel(atlas, smp, v.uv, clamp(log2(dist / 70.0), 0.0, 3.0)).rgb; em = t * t * m.emi.xyz * select(select(0.05, 0.02, night), 0.62, neon); base = t * 0.5; if (night && !neon) { em = t * t * 0.10; } }
  else if (ty == 6) {
    let tx = normalize(cross(vec3f(0.0, 1.0, 0.0), n + vec3f(1e-4, 0.0, 0.0))); let q2 = vec2f(dot(v.w, tx), v.w.y); let fade = exp(-dist * 0.012);
    if (m.ext.x == 1.0) { let r = floor(q2.y / 0.085); let q = vec2f(q2.x / 0.25 + 0.5 * (r - 2.0 * floor(r * 0.5)), q2.y / 0.085); let f = fract(q); let mo = max(step(f.x, 0.05), step(f.y, 0.13)); base *= mix(1.0, (0.65 + 0.7 * h2i(vec2i(floor(q)))) * (1.0 - 0.4 * mo), fade); }
    else if (m.ext.x == 2.0) { let f = fract(q2 / vec2f(1.5, 0.95)); base *= 1.0 - 0.6 * max(step(f.x, 0.015), step(f.y, 0.02)) * fade; }
    base *= 0.6 + 0.8 * n2(q2 * vec2f(1.6, 0.10)); if (!night) { base = base * 1.9 + 0.02; }
  } else if (ty == 9) { gl = select(0.15, 0.8, l > 16.5); gr = 1.5; base *= 0.7 + 0.6 * n2(v.w.xz * 5.0); if (!night) { base *= 2.2; } }
  else if (ty == 8 || ty == 0) { let lamp = m.emi.x > m.emi.z * 1.6 && m.emi.w >= 0.0; if (!night) { em *= 0.03; base = max(base, vec3f(0.12)); } else if (!neon && !lamp) { em *= 0.0; } em = min(em, vec3f(5.0)); if (!night) { base *= 1.7; } }
  var o = base; let nl = max(dot(n, p.sun.xyz), 0.0);
  if (night) { o = base * (vec3f(0.030, 0.028, 0.055) + p.s.z * vec3f(0.9, 1.0, 1.5) * max(n.y * 0.5 + 0.5, 0.2) + v.b1 + select(vec3f(0.0), v.b2, neon)); o += base * flameLight(v.w, n) * 2.0; }
  else { let amb = select(vec3f(0.34, 0.44, 0.60), vec3f(0.95, 0.56, 0.62), l > 12.5); o = base * 1.5 * (amb * (0.45 + 0.55 * clamp(v.w.y / 40.0, 0.0, 1.0)) * (0.8 + 0.3 * n.y) + sunc() * nl * shade(v.w, n)); }
  if (gl > 0.0) { let F = 0.05 + 0.95 * pow(1.0 - max(dot(-V_, n), 0.0), 5.0); let rd = reflect(V_, n); o += sky(normalize(vec3f(rd.x, abs(rd.y) + 0.02, rd.z))) * F * gl * select(1.0, 0.8, night); if (ty == 9 && night) { o += envl(rd, 2.0) * F * gl * 2.0; } }
  return vec4f(fog(o + em, v.w), 1.0);
}
// ---- the jet --------------------------------------------------------------------------
fn rocket(c: vec3f) -> bool { return c.x > 0.78 && c.x < 0.87 && c.z > 0.11; }
@vertex fn vjet(@location(0) a0: vec3f, @location(1) n: vec3f, @location(2) c: vec3f) -> V { var a = a0; if (rocket(c)) { a.z -= p.noz.w; } return out((p.jet * vec4f(a, 1.0)).xyz, (p.jet * vec4f(n, 0.0)).xyz, vec4f(c, 0.0), a); }
// tall light columns along both banks: they slide over the paint as the jet passes
fn bars(w: vec3f, d: vec3f, soft: f32) -> vec3f {
  if (abs(d.x) < 0.03) { return vec3f(0.0); } let s = sign(d.x); let t = (s * 34.0 - w.x) / d.x; let h = w + d * t; let u = h.z / 12.0; let id = i32(floor(u)); let f = abs(fract(u) - 0.5) * 12.0; let wd = 0.42 + soft * 4.5;
  let k = exp(-f * f / (wd * wd)) / (1.0 + soft * 2.6) * smoothstep(1.0 - soft * 10.0, 7.0 + soft * 8.0, h.y) * smoothstep(48.0 + soft * 30.0, 24.0, h.y) * exp(-t * 0.007);
  let c = array<vec3f, 5>(vec3f(1.0, 0.86, 0.66), vec3f(0.30, 0.78, 1.0), vec3f(1.0, 0.80, 0.58), vec3f(1.0, 0.30, 0.66), vec3f(1.0, 0.56, 0.20))[u32(id + 100000 + i32(s)) % 5u]; let warm = vec3f(1.0, 0.72, 0.42); return select(c, mix(c, warm, 0.62), L() > 16.5) * k;
}
fn hot(h: f32) -> vec3f { return vec3f(1.0, 0.16, 0.02) * h * 1.6 + vec3f(1.0, 0.55, 0.16) * h * h * 2.4 + vec3f(1.0, 0.95, 0.9) * h * h * h * h * 3.0; }
@fragment fn fjet(v: V) -> @location(0) vec4f {
  let gx = dpdx(v.o); let gy = dpdy(v.o); let l = L(); if (FLIP < 0.0 && v.w.y < 0.0) { discard; }
  var c = v.k.xyz; if (rocket(c) && l < 4.5) { discard; } let ao = clamp(length(v.n) * 1.06 - 0.06, 0.06, 1.0); let n0 = normalize(v.n); let e = normalize(v.w - p.eye.xyz); var n = select(n0, -n0, dot(n0, e) > 0.0); let paint = c.x > 0.75 && c.z < 0.1; let glass = c.x > 0.4 && c.x < 0.7 && c.z < 0.2; var gr = 0.0; var stripe = 0.0; var mark = 0.0; var tone = 0.5; let side = step(0.0, v.o.x);
  if (c.x < 0.01 && c.y > 0.9) {       // light tubes on the edges
    if (l < 15.5) { discard; }
    let run = 0.75 + 0.9 * pow(0.5 + 0.5 * sin(v.o.z * 0.9 - p.up.w * 26.0), 6.0); let g = mix(vec3f(0.05, 0.80, 1.2), vec3f(1.3, 0.06, 0.62), side) * 2.6;
    return vec4f(fog(g * run, v.w), 1.0);
  }
  if (paint && l > 4.5 && l < 9.5) {      // the markings from version 3, still flat
    let ax = abs(v.o.x); if (ax > 5.25 || v.o.z < 1.9 || (v.o.y > 0.95 && v.o.z > 12.4)) { c = vec3f(0.045, 0.042, 0.065); } else if ((ax > 4.7 && v.o.z < 14.6) || (ax < 1.95 && v.o.z > 7.45 && v.o.z < 8.0)) { c = vec3f(0.90, 0.86, 0.80); }
  }
  if (paint && l > 9.5) {
    let nj = vec3f(dot(p.jet[0].xyz, n0), dot(p.jet[1].xyz, n0), dot(p.jet[2].xyz, n0)); var q = vec2f(v.o.z / 19.5, 0.5 + v.o.x / 14.625); var dx = vec2f(gx.z / 19.5, gx.x / 14.625); var dy = vec2f(gy.z / 19.5, gy.x / 14.625); var k = 0; if (abs(nj.y) < 0.5) { k = 2; q.y = 0.5 - v.o.y / 14.625; dx.y = -gx.y / 14.625; dy.y = -gy.y / 14.625; } else if (nj.y < 0.0) { k = 1; }
    let t = textureSampleGrad(skin, smp, q, k, dx * 0.7, dy * 0.7); let t2 = textureSampleGrad(skin, smp, q + vec2f(0.0007, 0.0009), k, dx * 0.7, dy * 0.7); gr = t.r; stripe = t.g; mark = select(0.0, t.a, k != 1); tone = t.b;
    let ud = (t2.r - t.r) * 0.35; n = normalize(n + (p.jet[0].xyz * 0.7 + p.jet[2].xyz * 0.7) * ud);
    { c = mix(c * (0.72 + 0.56 * tone), vec3f(0.030, 0.031, 0.038), stripe); c = mix(c, vec3f(0.9), mark); c *= 1.0 - 0.75 * gr; }
  }
  if (l < 4.5) { let s = clamp(0.5 + 0.62 * dot(n, normalize(vec3f(-0.62, 0.62, -0.35))), 0.0, 1.0); return vec4f(c * (0.42 + 0.85 * s), 1.0); }
  if (l > 16.5 && paint) { let q = v.o * vec3f(1.5, 1.5, 1.1); let tt = p.up.w * 7.0; n = normalize(n + select(0.006, 0.030, l < 17.5) * (p.jet[0].xyz * sin(q.z * 1.7 + q.x * 1.3 + tt) + p.jet[2].xyz * sin(q.x * 2.3 - q.z * 0.9 + tt * 1.3))); }
  var o: vec3f; let sh = shade(v.w, n) * select(1.0, 0.36, l > 12.5); let nl = max(dot(n, p.sun.xyz), 0.0); let rd = reflect(e, n); let co = max(dot(-e, n), 0.0); let F = 0.045 + 0.955 * pow(1.0 - co, 5.0);
  if (l < 6.5) { o = c * (0.52 + 0.55 * max(dot(n, normalize(vec3f(0.4, 0.8, 0.3))), 0.0)); }
  else if (l < 7.5) { o = c * (vec3f(0.42, 0.50, 0.62) * (0.8 + 0.3 * n.y) + sunc() * 0.75 * nl * sh); }
  else {
    let night = l > 14.5; let hero = l > 19.5; let up2 = max(n.y, 0.0) * max(-e.y, 0.0); var em = vec3f(0.0); var chrome = 0.0; var coat = 1.0; let z = v.o.z; let ax = abs(v.o.x); let kb = select(select(0.0, 1.5, night), 2.6, hero);
    var rf = envl(rd, 0.7); var rb = envl(rd, 4.2); var ir = envl(n, 7.0); if (l < 11.5) { rf = sky(normalize(vec3f(rd.x, abs(rd.y), rd.z))); }
    let sb = bars(v.w, rd, 0.02); let wb = bars(v.w, rd, 0.45); let gk = select(select(1.0, 0.72, l > 12.5), select(2.3, 2.7, hero), night);
    if (paint && night) {
      // every upgrade is added on top of the ones before it; nothing is taken off again
      c = c * vec3f(1.0, 1.0 + 0.40 * (1.0 - stripe) * (1.0 - mark), 1.0); em = c * 0.10;
      let g = mix(vec3f(0.05, 0.75, 1.2), vec3f(1.3, 0.08, 0.65), side); let run = pow(0.5 + 0.5 * sin(z * 0.8 - p.up.w * 26.0 + ax), 4.0);
      if (l > 15.5) { let hold = select(select(0.34, 0.24, hero), 1.0, l < 16.5); c *= select(1.0, 0.62, l < 16.5); em = c * 0.06 + g * (gr * (0.9 + 2.8 * run) * hold + 0.10 * pow(1.0 - co, 3.0)); coat = 1.5; }      // 16 neon in the seams
      if (l > 16.5) { chrome = 1.0; }                                                                                          // 17 the paint turns to mirror
      if (l > 18.5) {                                                                                                         // 19 the front edges burn
        let le = select(select(7.62 + (ax - 2.4) * 0.933, 5.05 + (ax - 1.1) * 1.97, ax < 2.4), -0.3, ax < 1.12); let dn = max(z - le, 0.0); let fl = n2(vec2f(z * 1.6 - p.up.w * 9.0, v.o.x * 2.0)); let w = exp(-dn * select(0.75, 0.80, ax < 1.12)); let k = select(0.95, 0.36, hero);
        em += hot(clamp(w * (0.62 + 0.42 * fl), 0.0, 1.2) * k) + hot(0.62 + 0.4 * fl) * gr * exp(-dn * 0.35) * k;
      }
    }
    if (chrome > 0.5) {
      let ti = mix(mix(vec3f(1.0, 0.43, 0.050) * (0.85 + 0.3 * tone), vec3f(0.10, 0.10, 0.13), stripe), vec3f(0.95), mark); let m = rf * 1.35 * gk; let me = mix(m, vec3f(lum(m)), 0.45); let ao2 = mix(0.30, 1.0, ao);
      o = ao2 * (ti * (me * (0.40 + 1.2 * smoothstep(0.02, 0.6, lum(m))) + sb * 3.6 + wb * 1.3) + mix(c, vec3f(0.9, 0.34, 0.012), 0.6 * (1.0 - stripe) * (1.0 - mark)) * (ir * 0.42 + rb * 0.62) * gk * select(1.0, 0.74, hero) * select(1.0, 0.5, stripe > 0.5)) * (1.0 - 0.7 * gr); o += ao2 * (rf * gk * 1.2 + sb * 1.6) * (F + 0.03);
    }
    else { o = ao * c * (ir * 0.55 + rb * 1.15) * gk * select(1.0, 0.45, stripe > 0.5) + ao * c * wb * kb * 1.5 + ao * (rf * gk * 1.5 + sb * kb * 1.3) * (F * 1.1 + 0.035 * coat) * coat * (1.0 - 0.6 * gr); }
    let hv = normalize(p.sun.xyz - e); o += sunc() * sh * (c * nl * 0.66 * (0.4 + 0.6 * ao) + (0.05 + 0.35 * c) * pow(max(dot(n, hv), 0.0), 90.0) * 7.0 * step(0.01, nl));
    if (glass) { o = (rf * gk + sb * kb) * (vec3f(0.66, 0.42, 0.13) + 0.6 * F) * 1.5 + vec3f(0.02, 0.016, 0.008) + sunc() * sh * pow(max(dot(n, hv), 0.0), 300.0) * 8.0; }
    if (hero) { o += (c * 0.30 + F * vec3f(0.10, 0.12, 0.18)) * up2 * ao + vec3f(0.55, 0.60, 0.75) * 0.8 * pow(max(dot(rd, normalize(vec3f(-0.35, 0.85, 0.40))), 0.0), 24.0) * max(-e.y, 0.0) * (0.3 + c); }
    if (night) { o += c * ao * p.s.z * vec3f(0.8, 0.9, 1.3) * max(n.y + 0.4, 0.0) + ao * c * vec3f(0.045, 0.05, 0.085) * (0.6 + 0.6 * n.y); }
    o += c * ao * flameLight(v.w, n) * select(1.6, 0.45, hero) + flameLight(v.w, n) * F * 0.8 + em;
  }
  if (c.x > 0.85 && c.y > 0.3 && !paint && !glass) { o = p.fcol.xyz * 1.5 + 0.6; }          // inside the engines
  o += p.s.y * (vec3f(1.0, 0.75, 0.5) * (0.35 + 2.0 * pow(1.0 - co, 2.0)));
  if (l < 5.5) { return vec4f(o, 1.0); } return vec4f(fog(o, v.w), 1.0);
}
@vertex fn vsky(@builtin(vertex_index) i: u32) -> V { let q = vec2f(f32((i << 1u) & 2u), f32(i & 2u)) * 2.0 - 1.0; var v: V; v.pos = vec4f(q, 0.999999, 1.0); v.w = p.fwd.xyz + p.right.xyz * q.x * p.right.w + p.up.xyz * q.y * p.right.w * p.fwd.w; v.w.y *= FLIP; return v; }
@fragment fn fsky(v: V) -> @location(0) vec4f { if (L() < 4.5) { return vec4f(0.0, 1.0, 0.0, 1.0); } return vec4f(sky(normalize(v.w)), 1.0); }

// ---- the river ---------------------------------------------------------------------------
@vertex fn vwater(@builtin(vertex_index) i: u32) -> V { let q = vec2f(f32(i & 1u), f32(i >> 1u)) * 2.0 - 1.0; return out(vec3f(q.x * 45.0, 0.0, p.eye.z + q.y * 1800.0), vec3f(0.0, 1.0, 0.0), vec4f(0.0), vec3f(0.0)); }
fn waveN(x: vec2f, d: f32) -> vec3f {
  var g = vec2f(0.0); var f = 0.16; var a = 0.055; var q = x; let t = p.up.w; let far = 1.0 / (1.0 + d * 0.010);
  for (var i = 0; i < 7; i++) { let u = q * f + vec2f(t * 0.6, t * 0.4) * (1.0 + f32(i) * 0.4) + f32(i) * 9.0; let k = a * exp(-d * f * 0.004); let c = n2(u); g += vec2f(n2(u + vec2f(0.08, 0.0)) - c, n2(u + vec2f(0.0, 0.08)) - c) * 12.0 * k; f *= 2.05; a *= 0.93; q = vec2f(q.x * 0.8 - q.y * 0.6, q.x * 0.6 + q.y * 0.8); }
  if (L() > 16.5 && d < 70.0) { for (var j = 0; j < 2; j++) { let r = x * (0.8 + 0.5 * f32(j)) + f32(j) * 3.7; let c = floor(r); let h = h2i(vec2i(c)); let ph = fract(t * 1.7 + h * 7.0); let o = r - c - 0.3 - 0.4 * vec2f(h, h2i(vec2i(c) + 91)); let e = length(o) - ph * 0.45; g += o / max(length(o), 0.02) * sin(e * 60.0) * exp(-e * e * 260.0) * (1.0 - ph) * 0.40 * exp(-d * 0.03); } }
  return normalize(vec3f(-g.x * far, 1.0, -g.y * far));
}
@fragment fn fwater(v: V) -> @location(0) vec4f {
  let l = L(); let vv = v.w - p.eye.xyz; let d = length(vv); let e = vv / d; let sh = shade(v.w, vec3f(0.0, 1.0, 0.0));
  if (l < 11.5) {
    var c = mix(vec3f(0.08, 0.34, 0.62), vec3f(0.10, 0.46, 0.70), n2(v.w.xz * 0.05)); let g = n2(v.w.xz * vec2f(0.22, 0.5) + p.up.w * 0.4) + 0.35 * n2(v.w.xz * vec2f(0.7, 1.6)); c += vec3f(0.20, 0.26, 0.26) * smoothstep(0.92, 0.97, g) * exp(-d * 0.008); c *= 0.62 + 0.42 * sh; if (l > 7.5) { let n = waveN(v.w.xz, d); let r = reflect(e, n); c = mix(c, sky(normalize(vec3f(r.x, abs(r.y), r.z))), 0.30); } return vec4f(fog(c, v.w), 1.0);
  }
  let n = waveN(v.w.xz, d); let F = 0.03 + 0.97 * pow(1.0 - max(dot(-e, n), 0.0), 4.0); let dim = vec2f(textureDimensions(refl)); let uv = v.pos.xy / (dim * 2.0) + vec2f(n.x * 0.07, -abs(n.z) * 0.05 + n.z * 0.13); var r = vec3f(0.0); var ws = 0.0; for (var i = 0; i < 6; i++) { let k = f32(i) / 5.0; let w = 1.0 - 0.7 * k; r += w * textureSampleLevel(refl, smp, clamp(uv + vec2f(n.x * 0.02 * k, (k - 0.25) * 0.032), vec2f(0.002), vec2f(0.998)), 0.0).rgb; ws += w; } r /= ws; if (l > 14.5) { r *= 1.35; }
  var c = vec3f(0.02, 0.13, 0.20); if (l > 12.5) { c = vec3f(0.20, 0.11, 0.13); } if (l > 14.5) { c = vec3f(0.006, 0.010, 0.018); }
  if (l < 14.5) { c *= 0.6 + 0.4 * sh; let hv = normalize(p.sun.xyz - e); r += sunc() * pow(max(dot(n, hv), 0.0), 260.0) * 5.0 * sh; }
  var o = mix(c, r, clamp(F * 1.25 + select(0.10, 0.30, l > 12.5), 0.0, 0.92)); o += flameLight(v.w, n) * 0.35;
  return vec4f(fog(o, v.w), 1.0);
}
// ---- effects: round puffs, streaks, flames, ribbons ------------------------------------------
struct S { @builtin(position) pos: vec4f, @location(0) q: vec2f, @location(1) c: vec4f, @location(2) @interpolate(flat) k: vec2f, @location(3) w: vec3f };
// 3 x vec4: a.xyz size | b.xyz kind(0 puff,1 streak,2 flame,3 ring) | colour, alpha (<0 = adds light)
@vertex fn vspr(@builtin(vertex_index) i: u32, @builtin(instance_index) j: u32) -> S {
  let a = sprites[j * 3u]; let b = sprites[j * 3u + 1u]; let q = vec2f(f32(i & 1u), f32(i >> 1u)) * 2.0 - 1.0; var s: S; var w: vec3f;
  if (b.w == 0.0) { w = a.xyz + (p.right.xyz * q.x + p.up.xyz * q.y) * a.w; }
  else if (b.w == 3.0) { let n = normalize(b.xyz); let t = normalize(cross(n, select(vec3f(0.0, 1.0, 0.0), vec3f(1.0, 0.0, 0.0), abs(n.y) > 0.9))); w = a.xyz + (t * q.x + cross(n, t) * q.y) * a.w; }
  else { let m = mix(a.xyz, b.xyz, q.x * 0.5 + 0.5); let d = b.xyz - a.xyz; let sd = normalize(cross(d, m - p.eye.xyz) + vec3f(1e-6)); w = m + sd * q.y * a.w; }
  s.pos = p.vp * vec4f(w.x, w.y * FLIP, w.z, 1.0); s.q = q; s.c = sprites[j * 3u + 2u]; s.k = vec2f(b.w, length(b.xyz - a.xyz)); s.w = w; return s;
}
@fragment fn fspr(s: S) -> @location(0) vec4f {
  if (FLIP < 0.0 && s.w.y < 0.0) { discard; } var a = 0.0; var c = s.c.xyz;
  if (s.k.x == 0.0) { a = max(0.0, exp(-dot(s.q, s.q) * 3.2) - 0.0408); }
  else if (s.k.x == 1.0) { a = exp(-s.q.y * s.q.y * 5.0) * smoothstep(1.0, 0.55, abs(s.q.x)); }
  else if (s.k.x == 3.0) { let r = length(s.q); a = exp(-pow((r - 0.82) / 0.09, 2.0)) + 0.18 * smoothstep(0.84, 0.3, r) * step(r, 0.84); }
  else { let u = clamp(s.q.x * 0.5 + 0.5, 0.0, 1.0); let y = s.q.y / (1.0 - 0.72 * u); let wob = (n2(vec2f(u * 9.0 - p.up.w * 26.0, y * 2.0)) - 0.5) * 0.5 * u; let r = abs(y + wob); let core = exp(-r * r * 22.0); let sh = exp(-r * r * 5.0); let dia = pow(0.5 + 0.5 * cos(u * s.k.y * 3.9 - 0.7), 5.0) * exp(-u * 2.2); let f = pow(1.0 - u, 1.4) * smoothstep(0.0, 0.02, u); a = f * (sh * 0.55 + core * 0.5); c = mix(c, vec3f(1.0, 0.95, 0.9) * max(c.x, max(c.y, c.z)), core * (0.45 + 0.6 * dia) * (1.0 - u)) * (1.0 + 2.6 * dia * core); }
  let k = abs(s.c.w) * a; return vec4f(c * k, select(k, 0.0, s.c.w < 0.0));
}
struct G { @builtin(position) pos: vec4f, @location(0) q: vec2f, @location(1) c: vec3f };
@vertex fn vglow(@builtin(vertex_index) i: u32, @builtin(instance_index) j: u32) -> G {   // halo around every lamp and sign
  let ng = arrayLength(&glows) / 2u; let a = glows[(j % ng) * 2u]; let b = glows[(j % ng) * 2u + 1u]; let o = offs[j / ng]; let q = vec2f(f32(i & 1u), f32(i >> 1u)) * 2.0 - 1.0; let c = vec3f(a.x * o.w + o.x, a.y + o.y, a.z + o.z); let d = length(c - p.eye.xyz); let w = c - normalize(c - p.eye.xyz) * min(1.5, d * 0.5) + (p.right.xyz * q.x + p.up.xyz * q.y) * a.w; var g: G; g.pos = p.vp * vec4f(w.x, w.y * FLIP, w.z, 1.0); g.q = q; g.c = b.xyz * select(0.0, 1.0, L() > 15.5 || b.w > 0.5) * smoothstep(3.0, 14.0, d); if (o.w == 0.0) { g.pos = vec4f(2.0, 2.0, 2.0, 1.0); } return g;
}
@fragment fn fglow(g: G) -> @location(0) vec4f { let r = dot(g.q, g.q); return vec4f(g.c * max(0.0, 0.12 / (r * 5.0 + 0.12) - 0.0235) * 0.50, 0.0); }

// ---- putting the picture together: versions meet along a shockwave that starts at the jet ----------
struct C { @builtin(position) pos: vec4f, @location(0) uv: vec2f };
@vertex fn vfull(@builtin(vertex_index) i: u32) -> C { let q = vec2f(f32((i << 1u) & 2u), f32(i & 2u)); var c: C; c.uv = q; c.pos = vec4f(q.x * 2.0 - 1.0, 1.0 - q.y * 2.0, 0.0, 1.0); return c; }
@fragment fn fcomp(c: C) -> @location(0) vec4f {
  var uv = c.uv; let as_ = vec2f(1.0, p.fwd.w); let v = (uv - p.ring.xy) * as_; let r = length(v) + 1e-5; let R = p.ring.z; let l = L(); var edge = 0.0;
  if (p.ring.w != 0.0) { if ((r - R) * p.ring.w > 0.0) { discard; } edge = exp(-pow((r - R) / 0.028, 2.0)); let wide = exp(-pow((r - R) / 0.075, 2.0)); uv -= v / r / as_ * wide * 0.035; }
  var o = textureSampleLevel(scene, smp, uv, 0.0).rgb;
  let sb = p.m.y; if (sb > 0.0) { var a = vec3f(0.0); let ce = p.ring.xy; let k = smoothstep(0.18, 0.75, length((uv - ce) * as_)) * sb; for (var i = 0; i < 10; i++) { a += textureSampleLevel(scene, smp, uv + (ce - uv) * k * f32(i) / 10.0, 0.0).rgb; } o = a / 10.0; }
  if (l > 16.5) { for (var k = 0; k < 4; k++) { let fk = f32(k); let sc = vec2f(58.0 + fk * 38.0, 2.6 + fk * 1.7); var q = vec2f(uv.x + uv.y * 0.05, uv.y) * sc; let col = floor(q.x); q.y -= p.s.w * (3.6 + fk) + h2i(vec2i(i32(col), k)) * 17.0; let f = fract(q); if (h2i(vec2i(i32(col), i32(floor(q.y)) + k * 77)) < 0.34) { o += (vec3f(0.26, 0.28, 0.36) + 0.7 * o) * 0.27 * smoothstep(0.5, 0.0, abs(f.x - 0.5) * 3.0) * smoothstep(0.0, 0.25, f.y) * smoothstep(0.42, 0.25, f.y); } } }
  let rc = mix(vec3f(1.0, 0.55, 0.2), p.fcol.xyz, 0.5); o += (rc * 2.2 + 0.8) * edge * (1.0 - smoothstep(0.7, 1.35, R));
  return vec4f(o, p.m.x);
}
