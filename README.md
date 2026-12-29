# Pixel Video Engine

Short vertical videos made entirely from Python code: the pictures, the movement, the music and the sound effects. No stock footage, no samples and no video editor.

I used it to make pixel-art explainers like "Why do onions make you cry?" and a 3D film where a jet upgrades from 8-bit to neon over 20 versions.

**Built with [Claude Code](https://claude.com/claude-code).** Claude wrote the code. I came up with the ideas, directed it, watched every version, found what was wrong, decided what to change, and designed the review workflow described below.

![Demo: the first seconds of the onion video](docs/demo.gif)

<!-- To change the demo, replace docs/demo.gif with another GIF under about 5 MB. -->

## What it can do

- Draw shaded pixel art with a camera that glides at 60 fps
- Build its own soundtrack, on the same beat as the pictures
- Animate characters with moods, tears, and hands that hold things
- Render only the parts that changed since the last time
- Check a finished video for jumps, flicker, text that is too short to read, and text hidden behind app buttons
- Prepare a video for review by a separate AI critic
- Help cast, record and pick an AI narrator
- Render a 3D film on the graphics card (WebGPU)

| | |
|---|---|
| **Onion** (41.5 s) ![Onion](docs/onion.jpg) | **Mosquito bite** (36 s) ![Mosquito](docs/mosquito.jpg) |
| **Popcorn** (20 s, the simplest one) ![Popcorn](docs/popcorn.jpg) | **Jet in 20 versions** (28 s, 3D) ![Jet](docs/jet-20-versions.jpg) |

## Install and run

You need Python 3.10 or newer.

```bash
git clone https://github.com/imann997/pixel-video-engine.git
cd pixel-video-engine
python -m pip install -r requirements.txt
python setup_check.py
```

Make the popcorn video:

```bash
python make_video.py popcorn
```

It ends up in `output/popcorn.mp4`. The other explainers are `mosquito` and `onion`. For a quick look without rendering everything:

```bash
python make_video.py onion preview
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
videos/    popcorn, mosquito, onion, jet
voice/     casting, recording, choosing and mixing a narrator
checks/    automatic checks and the critic's job description
docs/      more detail and pictures
```

More in [docs/how-it-works.md](docs/how-it-works.md).

## What went into it

I have spent well over 10 hours on this so far: prompting, watching, tweaking and doing the 3D rendering. The first version of the engine and the popcorn, mosquito and jet videos were made on my own PC. The onion video and the review workflow were made later in a cloud session, while my PC was being repaired. The git history starts when I put the project on GitHub, so it doesn't show that earlier work.

These are the main things that got better along the way:

| Problem | What changed | Result |
|---|---|---|
| Early videos looked "a bit glitchy" | Objects move in steps of one screen pixel, and the camera can sit between pixels | Pixels that jump back and forth went from 10–28 % to about 5–6 % |
| Every small fix meant a full render | Unchanged parts are reused | On a 4-core cloud machine, a full render of the onion video took about 5–6 minutes, and small fixes about 1–2.5 |
| Hands looked wrong again and again | Switched from hand-made shapes to a jointed 3D hand model | Hands that hold a knife believably |
| Obvious mistakes kept reaching me | A separate critic reviews the video first | It failed the onion video three times, across two versions, before it passed the shorter cut |
| The onion video was too slow | Stronger opening, and the pay-off comes earlier | 50 s became 41.5 s |
| AI voices screeched on exciting words | Calmer directions, plus a check that measures pitch jumps | In the voice I tested most, jumps of about 12 semitones or more became mostly 5 or less |

The goal was to set the engine up once, so I can make videos I like without starting from zero each time. New videos can now reuse the camera, captions, sound tools and checks, but each one still needs its own scenes and a lot of watching.

## What I learned

**3D is much heavier on the graphics card than I expected.** The jet film made that very clear.

**Claude is weak at anatomy.** Hands, elbows and sleeves were wrong many times, even after I had pointed out similar problems.

**An AI is not good at finding its own mistakes.** Claude would finish a video, believe it was fine, and miss errors that were obvious to me. When I pointed one out, it often fixed only that one and introduced another.

So I had the idea of using a **separate agent as a critic**. It takes no part in making the video and gets no explanation of what was changed. It goes through sheets of frames from start to finish, then looks at risky moments frame by frame, and checks anatomy, sizes, continuity and pacing. It noticed things I had missed. For example, the character was already using a clean, sharp knife while crying, in a video whose advice is to use a sharp knife.

The workflow is now:

1. Claude makes a rough version, without the voiceover.
2. The critic reviews it and lists what is wrong.
3. Claude fixes the list in one go, and the critic can check again.
4. Then I watch it and decide.

I still judge the sound myself, because Claude can't hear it. A review isn't free, but it saves me from finding mistakes one at a time and asking for a new version after each one.

## Limits

- It is a personal project, not a polished tool. The scripts are dense, and there are no unit tests.
- The critic looks at still frames. It can't watch a video in real time or hear it.
- The jet film was not re-rendered after I reorganized the files for GitHub, because it needs my PC's graphics card. I only checked that its code loads and its soundtrack builds.

## What's next

- Choose a final narrator for the onion video
- Re-render the jet film on my PC
- Make more videos and see from real viewer data what keeps people watching
- Add more of the early history, once I have my PC back

## Licence

The code is under the [MIT licence](LICENSE). The font and the hand model come from other people, see [THIRD_PARTY.md](THIRD_PARTY.md).
