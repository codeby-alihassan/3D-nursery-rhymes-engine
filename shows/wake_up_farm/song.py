"""Words, melody and arrangement. Written for this studio; no outside music is used."""
import numpy as np
from studio.animation.performance import Clock
from studio.audio import band, singing, speech
from studio.audio.io import SR, resample
from studio.audio.mix import mixdown
from studio.audio.voice import compress, eq, highpass

BPM = 124.; BARS = 11; TITLE = "Good Morning, Farm!"
CHORDS = ["G", "G", "C,G", "C", "D", "G", "C", "G", "D,G", "C,D", "G"]
LINES = [   # (words, [(note, beat, length)])
    ("Wake up, wake up, sleepy sun!", [("D4", 4, .95), ("B3", 5, .95), ("D4", 6, .95), ("B3", 7, .95), ("E4", 8, .95), ("D4", 9, .95), ("G4", 10, 1.6)]),
    ("Clap your hands with everyone!", [("G4", 12, .95), ("E4", 13, .95), ("G4", 14, .95), ("E4", 15, .95), ("D4", 16, .95), ("E4", 17, .95), ("F#4", 18, 1.6)]),
    ("Flap your wings and start to fly!", [("D4", 20, .95), ("B3", 21, .95), ("D4", 22, .95), ("B3", 23, .95), ("E4", 24, .95), ("E4", 25, .95), ("G4", 26, 1.6)]),
    ("Jump so high, reach the sky!", [("G4", 28, .95), ("E4", 29, .95), ("G4", 30, 1.6), ("F#4", 32, .95), ("F#4", 33, .95), ("G4", 34, 1.6)]),
    ("Good morning, farm!", [("E4", 36, .95), ("E4", 37, .95), ("F#4", 38, 1.4), ("G4", 40, 2.6)])]
CLAPS = [14, 14.5, 15, 18, 18.5, 19]; FLAPS = [20, 21, 22, 23]; LYRICS = " ".join(t for t, _ in LINES)
LEAD = dict(voice="bella", formant=1.10, speed=.7, gain=1.); FRIEND = dict(voice="puck", formant=1.40, speed=.7, gain=.40, pan=.35); CHOIR = dict(voice="heart", formant=1.15, speed=.7, gain=.34, pan=-.35, detune=.05)


def clock(): return Clock(bpm=BPM)


def shout(text, voice="heart", up=1.25, formant=1.16):
    """A spoken line in a brighter, younger voice."""
    import pyworld as pw
    from studio.audio.voice import warp_formants
    y, ph = speech.say(text, voice, .95); x = y.astype(np.float64); f0, t = pw.harvest(x, speech.RATE, frame_period=5.); sp = pw.cheaptrick(x, f0, t, speech.RATE); ap = pw.d4c(x, f0, t, speech.RATE); return resample(pw.synthesize(f0 * up, warp_formants(sp, formant), ap, speech.RATE, 5.).astype(np.float32), speech.RATE, SR), ph


def build():
    """Returns (final mix, stems, info) where info holds the timed sounds that drive the mouths."""
    c = clock(); L = float(c.time(BARS * 4)) + .5; mx = band.Mixer(c, L); band.backing(mx, CHORDS, BARS - 1, 0, intro=0, fills=(3, 7), melody=[q for t, n in LINES for q in n])
    for b in CLAPS:
        for k in range(3):
            mx.add("claps", band.clap(), b + .008 * k, .42, (-.5, 0, .5)[k])
    for b in FLAPS:
        mx.add("fx", band.whoosh(.22), b, .35, .2 if b % 2 else -.2)
    for i, n in enumerate(("G4", "B4", "D5", "G5")):
        mx.add("bells", band.glock(n), 40 + i * .25, .5, -.3 + .2 * i)
    for n in band.chord("G", 2) + band.chord("G", 3):
        mx.add("ukulele", band.pluck(n, 2.2, .8), 40, .4)
    mx.add("drums", band.kick(), 40, 1.); mx.add("drums", band.crash(), 40, .6); mx.add("bass", band.bass("G1", 1.2), 40, .9)
    mx.add("fx", band.pop(), 0, .8); mx.add("fx", band.sparkle(), .5, .7, .3); mx.add("fx", band.whoosh(.45), 24, .8); mx.add("fx", band.boing(), 28, .7); mx.add("fx", band.whoosh(.4), 27.4, .6)
    hi, ph = shout("Good morning!", "bella"); t0 = float(c.time(.5)); lead, sung = singing.choir(LINES, c, L, [LEAD]); k = int(t0 * SR); lead[k:k + len(hi)] += hi[:, None] * 1.1; others, _ = singing.choir(LINES, c, L, [FRIEND, CHOIR]); tone = [("bell", 320, -2.5, 1.), ("bell", 3000, 3., .9), ("high", 8000, 3.5, .7)]
    lead = compress(eq(highpass(lead, 130), tone), -24, 3.); others = compress(eq(highpass(others, 160), tone), -24, 3.); stems = {**{k: v.astype(np.float32) for k, v in mx.stems.items()}, "voice": lead, "choir": others}; out, rep = mixdown(stems)
    return out, stems, dict(title=TITLE, bpm=BPM, bars=BARS, seconds=L, mix=rep, spoken=[(s, a + t0, b + t0) for s, a, b in ph if s not in speech.MARKS], sung=sung, claps=CLAPS, flaps=FLAPS)
