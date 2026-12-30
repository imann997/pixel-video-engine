# Pixel Video Engine

Videos made entirely from code: the pictures, the movement, the music and the sound effects. No stock footage, no samples and no video editor.

I started in November 2026. Since then I've used it to make short pixel-art explainers, a 3D film where a jet upgrades from 8-bit to neon over 20 versions, and the two loops below. A selection of them is in this repo.

I directed the project step by step and built it with [Claude Code](https://claude.com/claude-code), which wrote the code from my instructions. See [my role](#my-role).

<p align="center">
<img src="docs/night-train.webp" width="100%" alt="A steam train crosses a mirror sea while a whole day passes: sunset, a night with aurora and a whale made of starlight, dawn, and a blue morning">
<img src="docs/jet.webp" width="29.2%" alt="A jet that gets better version by version, from 8-bit to a neon city in 3D">
<img src="docs/passenger.webp" width="69.2%" alt="An old sailor in a cold train at night sees a glowing whale. It is mirrored in his eye, he laughs and cries, and his breath hangs in the air">
</p>

*Top: Night Train, a whole day in one loop. Left: a jet in 20 versions, rendered in 3D. Right: The Passenger, a face with feelings. Everything you see is drawn by code.*

## What it can do

- Draw shaded pixel art with a camera that glides at 60 fps
- Light a whole scene live from a moving sun or moon, with reflections in water
- Build its own soundtrack, on the same beat as the pictures
- Animate characters with moods, tears, and hands that hold things
- Render only the parts that changed since the last time
- Check a finished video for jumps, flicker, things that vanish in a single frame, text that is too short to read, and text hidden behind app buttons
- Prepare a video for two separate AI judges, one for quality and one for the idea and the story
- Help cast, record and pick an AI narrator
- Render a 3D film on the graphics card (WebGPU)

### How Night Train works

Nothing in it is painted already lit. Each object only stores its colours and which way every pixel faces.

- **Light:** the sun and the moon move, and clouds, train, steam and water are lit from wherever they are at that moment.
- **Water:** the reflections are taken from the finished picture, then bent by waves. The glitter follows the sun and the moon.
- **Loop:** wheels, waves, clouds, telegraph poles and lanterns are timed so the last frame leads into the first.

The code is in [videos/train](videos/train).

### How The Passenger works

His face is one relief: every pixel knows how far it stands out. Lamps and the glow outside light it live, so a raised eyebrow or a smile changes the shadows by itself. An expression is just a few numbers, like how far the eyelids are open. The close-up of his eye is the same face, drawn again from much nearer.

It is cold in the train, so you can see his breath when he gasps, laughs and sighs. It is made of a few hundred soft balls of mist that slow down, grow, rise and dissolve. The mist is a little warmer near the lamp, and it blurs the beard behind it.

The code is in [videos/passenger](videos/passenger).

## My role

I directed this like a producer: I decided what to make, gave instructions step by step, reviewed every version, and sent it back until it was right.

- **Direction:** I chose the topics and the style, gave the references, and dropped what didn't work, including the whole first engine.
- **Review:** I caught the problems that made the videos look wrong, such as glitchy motion, a label pointing at the wrong thing, captions that were gone too fast, bad hands, and sleeves that weren't attached to the arms.
- **Sound:** I asked for music that builds up to a payoff. Every video since has been built around that.
- **Character:** I turned down several designs until one fit the story.
- **Workflow:** I had the idea of a separate AI critic that takes no part in making the video, because Claude kept missing its own mistakes. Later I split the job in two: one judge for quality, and one who only asks whether anybody would want to watch it.
- **3D:** I rendered the jet film on my own PC.
- **Showcase:** I asked for videos that only have to look stunning, because my other ones were made to explain something. For The Passenger, details like the visible breath came from me: he wears a beanie, so it has to be cold.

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

It ends up in `output/popcorn.mp4`. The others are `train`, `passenger`, `onion` and `mosquito`. For a quick look without rendering everything:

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
videos/    train, passenger, jet, onion, mosquito, popcorn
voice/     casting, recording, choosing and mixing a narrator
checks/    automatic checks and the job descriptions of the two judges
docs/      more detail and pictures
history/   the first engine and how the project developed
```

More in [docs/how-it-works.md](docs/how-it-works.md).

## What went into it

I have spent roughly 25 to 30 hours on this so far, estimated from the chat logs: prompting, watching, tweaking and doing the 3D rendering.

![Eight of the videos in the order they were made](history/images/progress.jpg)

- **27–29 November:** eight videos with the first engine: a lock, keyboard switches, Plato's cave and five PC parts. Several were remade two to four times.
- **26–27 December:** I came back, saw that the old videos looked glitchy and plain, and dropped that engine. The mosquito, jet and popcorn videos were made with new ones, including a 3D engine for the jet.
- **27–30 December:** my PC went in for repair, so I continued from a Chromebook with Claude Code in the cloud. The onion video, Night Train and The Passenger come from there, and so do the two judges. I also made three more explainers that are not in this repo.

**[Read the full history, with pictures and dates](history/HISTORY.md).** The work was done before it was put on GitHub, so the commit dates are later.

These are the main things that got better along the way:

| Problem | What changed | Result |
|---|---|---|
| Early videos looked "a bit glitchy" | Objects move in steps of one screen pixel, and the camera can sit between pixels | Pixels that jump back and forth went from 10–28 % to about 5–6 % in the explainers. The jet is at 14 %, with its rain and rushing lights |
| Every small fix meant a full render | Unchanged parts are reused | On a 4-core cloud machine, a full render of an explainer takes about 5–6 minutes, and small fixes about 1–3 |
| Hands looked wrong again and again | Switched from hand-made shapes to a jointed 3D hand model | Hands that hold a knife believably |
| Obvious mistakes kept reaching me | A separate critic reviews the video first | It failed the first video it saw three times, across two versions, before it passed |
| Well-made videos with a weak idea | A second judge scores the ideas before anything is drawn | For the newest video it turned down all six ideas and suggested a better one, which got made |
| AI voices screeched on exciting words | Calmer directions, plus a check that measures pitch jumps | In the voice I tested most, jumps of about 12 semitones or more became mostly 5 or less |

The goal was to set the engine up once, so I can make good videos with little input from me. On 30 December I put that to the test: I asked for a new video, went to sleep, and in the morning it was finished, after five versions and nine reviews by the two judges. Each video still needs its own scenes, and I still have the last word.

## What I learned

**3D is much heavier on the graphics card than I expected.** The jet film made that very clear.

**Claude is weak at anatomy.** Hands, elbows and sleeves were wrong many times, even after I had pointed out similar problems.

**The idea matters more than the look.** A doorbell video worked technically, but it had nothing to discover, so it was boring. A later explainer even passed the quality check and still wasn't worth posting. Good topics have something hidden inside.

**An AI is not good at finding its own mistakes.** Claude would finish a video, believe it was fine, and miss errors that were obvious to me. When I pointed one out, it often fixed only that one and introduced another.

So I had the idea of using a **separate agent as a critic**. It takes no part in making the video and gets no explanation of what was changed. It goes through sheets of frames from start to finish, then looks at risky moments frame by frame, and checks anatomy, sizes, continuity and glitches. It finds things that I would otherwise have to find myself, like hands that turned dark brown in the shade.

**One judge is not enough.** At first the critic also had to say whether the video was interesting. Those are two different jobs, so I split them. The second judge knows short videos: it says where people would swipe away, whether every line leads to the next one, and whether anybody would send it to a friend. Neither of them is told what the other one said.

**It has to be judged again after every change.** Once I got a new ending that nobody had checked, and it felt abrupt right away.

The workflow is now:

1. Claude collects ideas, and the second judge scores them. "None of these" is an allowed answer.
2. Claude checks the facts and makes a rough version.
3. The second judge looks at the hook, the flow and the ending of the rough version.
4. The critic looks for mistakes. Claude fixes them, and a new critic checks the new file.
5. I watch and listen to it, decide what still has to change, and approve the final version.

The job descriptions of both are in [checks/video-critic.md](checks/video-critic.md) and [checks/shorts-specialist.md](checks/shorts-specialist.md).

I still judge the sound myself, because Claude can't hear it. A review isn't free, but it saves me from finding mistakes one at a time and asking for a new version after each one.

## Limits

- It is a personal project, not a polished tool. The scripts are dense, and there are no unit tests.
- Both judges look at still frames. They can't watch a video in real time or hear it.
- The jet film was not re-rendered after I reorganized the files for GitHub, because it needs my PC's graphics card. I only checked that its code loads and its soundtrack builds.

## What's next

- Compare what the second judge predicted with what real viewers do, now that the videos are going online
- Find a narrator whose licence allows commercial use
- Re-render the jet film on my PC

## Licence

The code is under the [MIT licence](LICENSE). The font and the hand model come from other people, see [THIRD_PARTY.md](THIRD_PARTY.md).
