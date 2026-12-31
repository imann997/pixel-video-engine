# Pixel Video Engine

Videos made entirely from code: the pictures, the movement, the music and the sound effects. No stock footage, no samples and no video editor.

I started in November 2026. Since then I've used it to make short pixel-art explainers, a 3D film where a jet upgrades from 8-bit to neon over 20 versions, and the two loops below. A selection of them is in this repo.

I directed the project step by step and built it with [Claude Code](https://claude.com/claude-code), which wrote the code from my instructions. See [my role](#my-role).

<p align="center">
<img src="docs/night-train.webp" width="100%" alt="A steam train crosses a mirror sea while a whole day passes: sunset, a night with aurora and a whale made of starlight, dawn, and a blue morning">
<img src="docs/jet.webp" width="29.2%" alt="A jet that gets better version by version, from 8-bit to a neon city in 3D">
<img src="docs/passenger.webp" width="69.2%" alt="An old sailor in a cold train at night sees a glowing whale. It is mirrored in his eye, he laughs and cries, and his breath hangs in the air">
</p>

**▶ Watch with sound: [Night Train](docs/night-train.mp4) · [Jet](docs/jet.mp4) · [The Passenger](docs/the-passenger.mp4)**

**Jet in full quality:** [4K, 284 MB](https://github.com/imann997/pixel-video-engine/releases/download/jet/jet_4k.mp4) · [1080p, 112 MB](https://github.com/imann997/pixel-video-engine/releases/download/jet/jet_1080.mp4)

*Top: Night Train, a whole day in one loop. Left: a jet in 20 versions, rendered in 3D. Right: The Passenger, a face with feelings.*

![Two moments each from the mosquito and popcorn videos](docs/explainers.jpg)

*The explainers: why mosquito bites itch, and why popcorn pops.*

## What it can do

- Draw shaded pixel art with a camera that glides at 60 fps
- Light a whole scene live from a moving sun or moon, with reflections in water
- Build its own soundtrack, on the same beat as the pictures
- Animate characters that show feelings, cry and hold objects
- Render only the parts that changed since the last time
- Check a finished video for jumps, flicker, things that vanish in a single frame, text that is too short to read, and text hidden behind app buttons
- Prepare a video for two separate AI judges, one for quality and one for the idea and the story
- Help cast, record and pick an AI narrator
- Render a 3D film on the graphics card (WebGPU)

## My role

I directed this like a producer: I decided what to make, gave instructions step by step, reviewed every version, and sent it back until it was right.

- **Direction:** I chose the topics and the style, gave the references, and dropped what didn't work, including the whole first engine.
- **Review:** I caught the problems that made the videos look wrong, such as glitchy motion, a label pointing at the wrong thing, captions that were gone too fast, bad hands, and sleeves that weren't attached to the arms.
- **Sound:** I asked for music that builds up to a payoff. Every video since has been built around that.
- **Workflow:** I had the idea of a separate AI critic that takes no part in making the video, because Claude kept missing its own mistakes. Later I split the job in two: one judge for quality, and one who only asks whether anybody would want to watch it.
- **3D:** I rendered the jet film on my own PC.
- **Showcase:** I asked for two loops made purely to look good, not to explain anything. Details like the sailor's visible breath came from me: he wears a beanie, so it has to be cold.

Claude Code's part was turning those instructions into Python and shader code, running it, and fixing what I or the critic found.

## Install and run

You need Python 3.10 or newer.

```bash
git clone https://github.com/imann997/pixel-video-engine.git
cd pixel-video-engine
python -m pip install -r requirements.txt
python setup_check.py
```

Make the popcorn video, the simplest one:

```bash
python make_video.py popcorn
```

It ends up in `output/popcorn.mp4` after a minute or two. The others are `mosquito`, `train` and `passenger`. They take longer: The Passenger needs about 15 minutes on 4 processor cores. For a quick look without rendering everything:

```bash
python make_video.py mosquito preview
```

The jet film also needs Chrome or Edge and a real graphics card:

```bash
cd videos/jet
python make.py draft jet.mp4
```

The narration tools in `voice/` are optional, need `requirements-voice.txt`, and download several GB of voice models.

## How it works

Every video is a script with a function that gets a moment in time and returns one finished picture. The engine takes care of the camera, light, text, sound and rendering.

```
engine/    drawing, camera, captions, 3D shapes, sound
videos/    train, passenger, jet, mosquito, popcorn
voice/     casting, recording, choosing and mixing a narrator
checks/    automatic checks and the job descriptions of the two judges
docs/      more detail and pictures
history/   the first engine and how the project developed
```

More in [docs/how-it-works.md](docs/how-it-works.md), including how Night Train and The Passenger are made.

## What I learned

**An AI is not good at finding its own mistakes.** Claude would finish a video, believe it was fine, and miss errors that were obvious to me. So I had the idea of a separate critic that takes no part in making the video and isn't told what was changed. It rejected its first video three times before passing it.

**The idea matters more than the look.** One explainer passed the quality check and still wasn't worth posting. So a second judge now scores the ideas before anything is drawn, and later checks the hook, the flow and the ending. Neither judge is told what the other one said.

**Claude is weak at anatomy.** Hands, elbows and sleeves were wrong many times, even after I had pointed out similar problems. A jointed 3D hand model helped the most.

The job descriptions of both judges are in [checks/video-critic.md](checks/video-critic.md) and [checks/shorts-specialist.md](checks/shorts-specialist.md). I still judge the sound myself, because Claude can't hear it, and I have the last word on every video.

My goal is an engine that needs little input from me for each new video.

**[How the project developed, with pictures and dates](history/HISTORY.md)**

## Limits

- It is a personal project, not a polished tool. The scripts are dense, and there are no unit tests.
- Both judges look at still frames. They can't watch a video in real time or hear it.
- The jet film was not re-rendered after I reorganized the files for GitHub, because it needs my PC's graphics card. I only checked that its code loads and its soundtrack builds.

## What's next

- Compare what the second judge predicted with what real viewers do, now that the first videos are online
- Find a narrator whose licence allows commercial use
- Re-render the jet film on my PC

## Licence

The code is under the [MIT licence](LICENSE). The font and the hand model come from other people, see [THIRD_PARTY.md](THIRD_PARTY.md).
