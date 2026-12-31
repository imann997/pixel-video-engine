# How it works

A video is a Python script with one important function: `frame(b)` gets a moment in time (in beats of the music) and returns a finished 1080x1920 picture. Everything else is built around that.

## The 2D engine

**Drawing** (`engine/px.py`). Numpy paints shapes on a small grid of "art pixels". Each shape gets a height, the height gives light and shadow, and the light picks a colour from a short palette. That is what makes it look like shaded pixel art.

**Camera** (`engine/stage.py`). Every object is painted once, enlarged three times with hard edges, and placed in steps of one screen pixel. The camera then reads that picture through a window that may sit between pixels. So a slow zoom glides, and the art keeps its hard edges.

**Characters** (`engine/sdf.py`, `engine/hand.py`, `videos/onion/boy.py`). A body is described as a mathematical shape: "how far is this point from the surface?" (a signed distance function). The code marches rays into that shape and draws the result in the pixel palette. The hands in the onion video are a jointed 3D mesh that is posed finger by finger.

**Text** (`engine/captions.py`). Captions rise in word by word and shrink to fit.

## Night Train

Nothing in it is painted already lit. Each object only stores its colours and which way every pixel faces.

- **Light:** the sun and the moon move, and clouds, train, steam and water are lit from wherever they are at that moment.
- **Water:** the reflections are taken from the finished picture, then bent by waves. The glitter follows the sun and the moon.
- **Loop:** wheels, waves, clouds, telegraph poles and lanterns are timed so the last frame leads into the first.

The code is in [videos/train](../videos/train).

## The Passenger

His face is one relief: every pixel knows how far it stands out. Lamps and the glow outside light it live, so a raised eyebrow or a smile changes the shadows by itself. An expression is just a few numbers, like how far the eyelids are open. The close-up of his eye is the same face, drawn again from much nearer.

It is cold in the train, so you can see his breath when he gasps, laughs and sighs. It is made of a few hundred soft balls of mist that slow down, grow, rise and dissolve. The mist is a little warmer near the lamp, and it blurs the beard behind it. The noise that curls it scrolls exactly once per loop, so the film has no seam.

The code is in [videos/passenger](../videos/passenger).

## Sound

`engine/sound.py` builds every sound from sine waves and noise. Pictures and music use the same beat numbers, so a knife chop is also a note in the tune. When the onion video was shortened, one list (`CUT` in `onion.py`) cut both the picture and the music.

## Rendering

Frames are drawn by several processes at once, in parts of 90 frames. Each part stores a fingerprint of ten of its frames. On the next render a part whose fingerprint has not changed is reused. A very small change that touches none of those ten frames would be missed, so the final render uses `FRESH=1`, which redraws everything.

## The 3D film

`videos/jet` is different: Python describes the scene, a hidden Chrome window draws it on the graphics card with WebGPU shaders (`film.wgsl`), and Python adds the text and writes the video. It has shadows, reflections, motion blur and glow. It needs a real graphics card.

![The last version of the jet](jet-final.jpg)

## Narration

`voice/` has four steps: describe characters and let them audition (`cast.py`), let the chosen voice read the script (`clone.py`), pick the best take of each line by measuring pitch and length (`choose.py`), and mix it with the music (`mix.py`).

## Checks

| Check | What it finds |
|---|---|
| `checks/check_video.py` | sudden jumps, frozen frames, jitter, flashes, darkness, loudness |
| `checks/words_check.py` | words that are shown too briefly or sit under an app's buttons |
| `checks/find_pops.py` | things that appear or vanish in a single frame, even small ones |
| `checks/review_pack.py` | makes the picture sheets the critic looks at |
| `checks/watch_pack.py` | makes a timeline for the second judge: pictures, spoken words, loudness and movement together |
| `checks/video-critic.md` | the job description of the critic, who only looks at quality |
| `checks/shorts-specialist.md` | the job description of the second judge, who only looks at the idea, the story and the viewer |
