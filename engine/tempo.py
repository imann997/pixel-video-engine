"""Length and speed of the song. Call tempo.set(...) BEFORE importing sound:

    import tempo; tempo.set(beats=48, bpm=120)
    import sound as Z
"""
SPB, BEATS = 0.5, 60          # seconds per beat, beats in the whole video


def set(beats, bpm=120):
    global SPB, BEATS
    SPB, BEATS = 60 / bpm, beats
