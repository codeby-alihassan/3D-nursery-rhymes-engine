"""Words, melody and arrangement. Written for this studio; no outside music is used."""
import numpy as np
from studio.animation.performance import Clock
from studio.audio import band, singing, speech
from studio.audio.io import SR, resample
from studio.audio.mix import mixdown
from studio.audio.voice import compress, eq, highpass

BPM = 118.; BARS = 6; TITLE = "Big Red Bus"
CHORDS = ["F", "F", "F,C", "F,Bb", "Bb,C", "Bb,C"]
LINES = [   # (words, [(note, beat, length)])
    ("Hop on the big red bus!", [("F4", 4, .95), ("F4", 5, .48), ("G4", 5.5, .48), ("A4", 6, .48), ("A4", 6.5, .48), ("C5", 7, .9)]),
    ("Beep, beep, sing with us!", [("A4", 8, .8), ("F4", 9, .8), ("G4", 10, .48), ("A4", 10.5, .48), ("G4", 11, .9)]),
    ("Wave to the cow, moo, moo!", [("A4", 12, .48), ("A4", 12.5, .48), ("G4", 13, .48), ("F4", 13.5, .48), ("D4", 14, .95), ("D4", 15, .9)]),
    ("Bumpety bump, woo hoo!", [("F4", 16, .48), ("G4", 16.5, .48), ("A4", 17, .48), ("Bb4", 17.5, .48), ("A4", 18, .95), ("C5", 19, .9)]),
    ("Everyone rides with us!", [("A4", 20, .48), ("A4", 20.5, .48), ("Bb4", 21, .48), ("A4", 21.5, .48), ("G4", 22, .95), ("C5", 23, 2.5)])]
HORNS = [.5, 1., 8., 9., 24.]; BUMPS = [16., 17., 18., 19.]; LYRICS = " ".join(t for t, _ in LINES)
LEAD = dict(voice="heart", formant=1.17, speed=.7, gain=1.); FRIEND = dict(voice="bella", formant=1.32, speed=.7, gain=.26, pan=.35, detune=.04); CHOIR = dict(voice="puck", formant=1.40, speed=.7, gain=.22, pan=-.35)


def clock(): return Clock(bpm=BPM)


def grandpa(text):
    """A spoken line in a warm, older voice."""
    import pyworld as pw
    from studio.audio.voice import warp_formants
    y, ph = speech.say(text, "puck", .85); x = y.astype(np.float64); f0, t = pw.harvest(x, speech.RATE, frame_period=5.); sp = pw.cheaptrick(x, f0, t, speech.RATE); ap = pw.d4c(x, f0, t, speech.RATE); return resample(pw.synthesize(f0 * .92, warp_formants(sp, .95), ap, speech.RATE, 5.).astype(np.float32), speech.RATE, SR), ph


def build():
    """Returns (final mix, stems, info) where info holds the timed sounds that drive the mouths."""
    c = clock(); L = float(c.time(BARS * 4 + 2)) + .4; mx = band.Mixer(c, L); band.backing(mx, CHORDS, BARS, 0, "ride", intro=1, fills=(2, 4), melody=[q for t, n in LINES for q in n])
    mx.add("fx", band.motor(L, BPM), 0, .38)
    for b in HORNS:
        mx.add("fx", band.horn(.34 if b == 24 else .22), b, .62, .15)
    for b in BUMPS:
        mx.add("fx", band.boing(), b, .30, -.2 if b % 2 else .2)
    mx.add("fx", band.whoosh(.4), 3.5, .5, -.2); mx.add("fx", band.sparkle(), 20.6, .6, .2)
    for i, n in enumerate(("F4", "A4", "C5", "F5")):
        mx.add("bells", band.marimba(n, .8), 24 + i * .125, .55, -.3 + .2 * i)
    for n in band.chord("F", 3) + band.chord("F", 4):
        mx.add("ukulele", band.pluck(n, 2., .8), 24, .36)
    mx.add("drums", band.kick(), 24, .9); mx.add("drums", band.crash(), 24, .5); mx.add("bass", band.bass("F2", 1.1), 24, .9)
    hi, ph = grandpa("All aboard!"); t0 = float(c.time(1.9)); lead, sung = singing.choir(LINES, c, L, [LEAD]); k = int(t0 * SR); lead[k:k + len(hi)] += hi[:, None] * 1.15; others, _ = singing.choir(LINES[1:], c, L, [FRIEND, CHOIR]); tone = [("bell", 320, -2.5, 1.), ("bell", 3000, 3., .9), ("high", 8000, 3.5, .7)]
    lead = compress(eq(highpass(lead, 110), tone), -24, 3.); others = compress(eq(highpass(others, 160), tone), -24, 3.); stems = {**{k: v.astype(np.float32) for k, v in mx.stems.items()}, "voice": lead, "choir": others}; out, rep = mixdown(stems, duck=5.5, focus=7.)
    return out, stems, dict(title=TITLE, bpm=BPM, bars=BARS, seconds=L, mix=rep, spoken=[(s, a + t0, b + t0) for s, a, b in ph if s not in speech.MARKS], sung=sung, horns=HORNS)
