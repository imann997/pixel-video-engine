# The old engine (November 2026): history only

**Do not copy this for new videos.** It is kept to show where the project started. It was replaced on 26 December 2026 because the motion looked glitchy: 30 frames a second, whole-pixel movement, small 360x640 pictures enlarged three times. See [HISTORY.md](../HISTORY.md) for the full story.

This is the copy from 26 December, tidied so it runs on other computers. It makes the last version of each video, not the earlier ones. `doorbell.py` calls itself "the starter video"; that was true then and is not any more.

| Files | Video | Made |
|---|---|---|
| `older/lock/` | How does a key open a lock? | 27 Nov |
| `older/keys/` | Why do keyboards sound different? | 27 Nov |
| `older/cave/` | Plato's cave | 27 Nov |
| `ram.py`, `gpu.py`, `cpu.py` | RAM, graphics card, processor | 28 to 29 Nov |
| `mouse.py`, `monitor.py` | Gaming mouse, monitor | 29 Nov |
| `doorbell.py` | Doorbell | 26 Dec |
| `core.py`, `sound.py`, `pixfont.py`, `portable.py` | Shared drawing, sound, letters, and finding fonts and ffmpeg | |
| `check.py`, `audiocheck.py`, `setup_check.py` | Checks | |

To see one run:

```
python -m pip install -r requirements.txt
python doorbell.py --audio doorbell.wav
python doorbell.py --video doorbell.mp4 --audio doorbell.wav
```

The three in `older/` use `python audio.py audio.wav`, then `python render.py --video out.mp4 --audio audio.wav`.
