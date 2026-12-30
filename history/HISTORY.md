# How this engine got here

One month, 12 finished videos and 27 versions on my own PC, and then a second part made in the cloud.

![Eight videos in the order they were made](images/progress.jpg)

The current engine made the bottom row, from the mosquito onwards, and everything after it. Everything before that is **history, not reference**: it shows where I started and what I learned, but please don't copy the old look.

I chose the ideas, gave the references, directed each step and decided what was good enough. Claude Code wrote the drawing, animation and sound code from those instructions. Most of the progress came from looking at a finished version, saying what felt wrong, and making it again.

## Timeline

Times are local, and mark when each version was finished. What came after this table is in chapters [4](#chapter-4-the-onion-video-in-the-cloud-27-to-29-december) to [7](#chapter-7-two-judges-and-a-night-off-29-to-30-december).

| Date | Time | What happened |
|---|---|---|
| **27 Nov 2026** | 17:37 | Started by studying 13 short science reels: how they hook, explain, and use sound |
| | 18:43 | **Lock and key** v1, the first video |
| | 18:45 | Lock v2 |
| | 19:00 | Lock v3: metal texture, warm light, exploded view |
| | 19:11 | Lock v4: the music now builds to a climax |
| | 19:42 | **Keyboard switches** v1: the switches are the drum kit |
| | 19:44 | Keyboard v2: the drop moved onto the right beat |
| | 21:16 | **Plato's cave** v1, a first try at a story |
| | 21:33 | Cave v2: new ending, closer to the book |
| | 21:57 | Cave v3: new characters, less dithering |
| **28 Nov** | 23:17 | Came back for a series about PC parts |
| | 23:38 | **RAM** v1 and **graphics card** v1 |
| | 23:39 | **Processor** v1 |
| **29 Nov** | 00:03 | **Gaming mouse** v1 |
| | 00:05 | **Monitor** v1 |
| | 14:42 | Came back and remade all five PC videos as v2 |
| | 16:43 | Last message before a break |
| | | *27 days without touching it* |
| **26 Dec** | 16:35 | Came back to write everything down so others could use it |
| | 16:52 | First shareable package, with a new **doorbell** video as the starter |
| | 16:58 | Rejected the doorbell, and the old engine with it |
| | 17:21 | **Mosquito bite** v1, on a completely new engine |
| | 17:38 | Mosquito v2: the hand redone |
| | 22:58 | Picked a much harder style: one object that upgrades from 8-bit to realistic |
| | 23:42 | First still of the **fighter jet** at its final level |
| **27 Dec** | 00:00 | Jet, rough cut |
| | 00:28 | Jet, second cut |
| | 00:53 | Jet in 4K |
| | 13:35 | Jet final: every upgrade now stays |
| | 14:05 | **Popcorn**, the new starter video, and the package rebuilt on the new engines |
| | 15:44 | Rejected a 3D remake of Plato's cave before it was finished |
| | 16:00 | Plato's cave again, as detailed pixel art: a 16-second test |
| | 18:43 | The engine this repo grew from: explainers and evolution films |

---

## Chapter 1: the first engine (27 to 29 November)

Every video was 30 seconds of the same recipe: a question, "too fast to see", five numbered answers, then everything at real speed. It drew small 360x640 pictures and enlarged them three times, at 30 frames a second.

Its code is in [old-engine](old-engine/), kept only as history.

### Lock and key · 27 Nov, 18:43 to 19:11

![Lock, version 1 and version 4](images/01-lock.jpg)

Four versions in under half an hour. The big change was the sound. My note after v3 was that many people only watch these videos for the audio, so it "should ramp up to a conclusion so the viewer feels satisfied". Every video since has been built around that.

**Learned:** the music needs a build and a payoff, not one level from start to finish.

### Keyboard switches · 27 Nov, 19:42 to 19:44

![Keyboard switches](images/02-keyboard.jpg)

Creamy, tactile, clicky, thocky and clacky switches, each playing its own drum. The final drop "felt a bit awkward" in v1. The cause was half a bar of miscounting, fixed two minutes later.

**Learned:** the subject's own sound can *be* the song.

### Plato's cave · 27 Nov, 21:16 to 21:57

![Plato's cave, three versions](images/03-cave.jpg)

An experiment with a slower, philosophical video. The characters got faces, hair and their own features by v3, but it was still a story squeezed into the explainer recipe, and I later dropped it.

**Learned:** a good idea in the wrong format is still a bad video.

### PC parts · 28 Nov, 23:17 to 29 Nov, 14:42

![RAM, graphics card, processor, mouse and monitor, version 2](images/04-pc-parts.jpg)

Five videos in one night, then I came back the next afternoon and remade all of them. The climax was over the top, with flashes and a black-and-white pulse, so v2 is calmer. The model names came off the labels too: people who recognise the part can find it themselves, and everyone else just learns how it works.

The first graphics card was drawn from memory. The second was drawn from a photo I sent:

![Graphics card before and after](images/05-gpu-before-after.jpg)

**Learned:** calm beats loud, and real products need a real reference.

---

## The break (29 November to 26 December)

The project sat untouched for 27 days.

---

## Chapter 2: coming back and starting over (26 December)

### Doorbell · 26 Dec, 16:52

![Doorbell](images/06-doorbell.jpg)

I came back to package the old engine so other people could use it, and had a doorbell video made as the example. Watching it with fresh eyes, it was simple, boring, and "a bit glitchy". It is the last video in the old style.

Measuring showed why it looked glitchy: in the old videos 10 to 28 % of the moving pixels jumped forward and straight back again. Everything moved in whole pixels while the camera drifted.

**Learned:** the idea has to have something hidden to discover, and smoothness can be measured.

### Mosquito bite · 26 Dec, 17:21 to 17:38

![Mosquito bite](images/07-mosquito.jpg)

New engine: 60 frames a second, movement finer than one pixel, light on everything, and one living world instead of cards and meters. Jitter fell to about 6 %.

The first version ended with a hand that looked "very off". Seventeen minutes later it was a real one:

![The scratching hand before and after](images/08-hand-before-after.jpg)

**Learned:** hands are modelled properly or not shown at all.

---

## Chapter 3: from 8-bit to realistic (26 to 27 December)

### Fighter jet · 26 Dec, 23:42 to 27 Dec, 13:35

![Four versions of the jet film](images/09-jet.jpg)

One jet, 20 upgrades, one unbroken flight. This needed a second engine that draws in 3D on the graphics card. A rocket launch and a marble run were considered first and turned down: a launch has to start over each time, and nobody dreams of owning a marble.

- **Rough cut:** version 1 looked like an arrow, and the ending jumped to a new view and lost its punch.
- **Second cut:** a jet you recognise from the first frame, and one camera move all the way through.
- **4K version:** the jet itself now changes in versions 16 to 20. But neon and chrome appeared and then vanished again.
- **Final:** every upgrade stays. Whatever you saw being added is still there in version 20.

**Learned:** upgrades have to stack, or they feel random.

### Popcorn · 27 Dec, 14:05

![Popcorn](images/10-popcorn.jpg)

The new example that comes with the engine, replacing the doorbell. It does the same job, 21 hours later.

---

## Chapter 4: the onion video, in the cloud (27 to 29 December)

My PC went in for repair, so I packed the engine into one file and carried on from a Chromebook, with Claude Code running on a cloud machine without a graphics card. Times in this chapter are UTC, taken from the chat log, and mark when I asked for each change.

![The onion video](images/13-onion.jpg)

| Date (UTC) | Time | What happened |
|---|---|---|
| **28 Dec 2026** | 00:02 | Asked for three ideas and picked "Why do onions make you cry?" |
| | 00:51 | First round of fixes: an arrow pointed at the wrong thing |
| | 02:29 | Chose a new font for the captions |
| | 02:59 | Tried AI narration for the first time |
| | 21:08 | Happy enough to post it, but wanted a character for the channel |
| | 21:31 | Realised nothing in the video made people want to keep watching |
| | 21:59 | Rejected the first version with a mascot: it was in the way and had no reason to be there |
| | 22:36 | Approved a boy, and asked for his hair to leave him bald when it turns into a "?" |
| | 23:51 | Found his sleeves were not connected to his hands |
| **29 Dec** | 00:01 | Asked for a separate critic that takes no part in making the video |
| | 00:53 | Brought feedback from another AI; the video was recut from 50 to 41.5 seconds |
| | 01:17 to 02:32 | Compared more AI voices |
| | 03:54 | Asked to put the project on GitHub |

### Finding the character

![Four stages of the character](images/12-onion-character.jpg)

The first idea was a creature whose head opens. In the video it felt forced. A person cutting the onion worked better, because the story happens to them. The hands were upside down at first, and the onion was once bigger than his head.

**Learned:** a character needs a reason to be in the scene, and it should be approved as a picture before it goes into a video.

### The critic

I kept finding obvious mistakes in videos that were supposed to be finished, and fixing one often created another. So I asked for a second agent whose only job is to criticize. It gets the finished video and no explanation.

It failed the onion video three times across two versions. It noticed that the progress bar was full 15 seconds before the end, and that the boy was already using a sharp knife while crying, although the advice is to use a sharp knife.

**Learned:** the one who made something is bad at judging it. That is true for an AI too.

### The voice

The first voice I liked came from a free plan that does not allow commercial use. I found that out by doing my own research, after a lot of work had gone into it. I then tried 16 voices from tools that do allow it. Many screeched on the same words, because the directions asked for excitement exactly there.

**Learned:** check the licence before using anything. The video went online with the free voice in the end, so I don't earn money with it. A voice for commercial use is still open.

---

## Chapter 5: Night Train (29 December)

![Four moments of Night Train](../docs/night-train.jpg)

The onion video was made for YouTube, so I wanted something else at the top of this repo: a short loop that only has to look stunning.

The first version already had the sunset, the aurora and the whale. The separate critic still sent it back three times. The whale dived into the sea without a splash, a cloud had a ruler-straight edge right next to the sun, and later the new splash vanished in a single frame.

**Learned:** the automatic checks looked at the whole picture, so they missed something that vanished in one corner. There is now a check for exactly that: `checks/find_pops.py`.

---

## Chapter 6: The Passenger (29 December)

I also wanted something with a character and real expressions. Not a cartoon, but a face with the detail of the big eye in the onion video. It became an old sailor who sees the whale from Night Train pass his window.

The separate critic sent him back twice. The first time the tear looked like an emoji and the folds of his smile looked like extra nostrils. The second time the tear showed up on his closed eyelid for a moment.

**Learned:** people look hardest at a face, so it needed one good still picture first, and only then movement.

A day later I noticed that something was missing. He wears a beanie, so it has to be cold, but you couldn't see his breath. Now you can: when he gasps, when he laughs, and in one long sigh at the end. The first try looked like a small flame on his lip. A later one looked fine at first, but the critic failed it: in front of the beard the mist split into a brown and a blue patch, like a stain. Now it is one pale cloud that blurs the hair behind it.

---

## Chapter 7: two judges and a night off (29 to 30 December)

The critic had two jobs: finding mistakes, and saying whether the video was interesting. A video can pass one and fail the other. One explainer was made cleanly, passed the inspection, and still wasn't worth posting, because the idea itself didn't work.

So I split the job. The critic only looks at quality now. A second judge only cares about the viewer: is the idea good, where would people swipe away, does every line lead to the next one, and would anybody send it to a friend?

I also learned that both have to look again after every change. One video got a new ending after its last review. Nobody had checked how it flowed, and I noticed right away that it was abrupt.

In the night before 30 December I tried the whole thing without me. I asked for a new video and went to sleep. The second judge turned down all six ideas and suggested a better one. After five versions and nine reviews the video was finished in the morning.

**Learned:** the idea needs a judge before the first picture is drawn, not after the last one.

---

## Still in progress: stories

![Plato's cave as detailed pixel art](images/11-cave-pixel-test.jpg)

On 27 December I went back to Plato's cave. A 3D-rendered remake went the wrong way and was stopped. This is the next attempt, in detailed pixel art. So far it is a silent 16-second test, and it is not part of this repo.

---

## Then and now

| | First engine (Nov) | Now (Dec) |
|---|---|---|
| Frame rate | 30 | 60 |
| Largest size | 1080x1920, enlarged from 360x640 | 1080x1920 explainers, 2160x3840 jet |
| Jitter (moving pixels that jump back) | 10 to 28 % | popcorn 5 %, mosquito 6 %, onion 6 %, jet 14 %, with rain and rushing lights |
| Format | Question cards, meters, five steps | One continuous world, or one unbroken flight |
| Idea | One mechanism | A chain of hidden events with a twist |
| Climax | Silence, flash, boom | Build, short breath, the tune in full, a warm ending |

## About these dates

They come from the saved chat log and the original video files, and the pictures are frames from the real versions. Quotes are my own words with the spelling tidied. Most of this page was written on 28 December 2026. Chapters 4 to 6 were added on 29 December, chapter 7 on 30 December. The code was added to GitHub after the work was done, so commit dates are later than the dates above.
