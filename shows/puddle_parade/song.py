"""Words, melody and arrangement. Written for this studio; no outside music is used."""
import numpy as np
from studio.animation.performance import Clock
from studio.audio import band, singing, speech
from studio.audio.io import SR, resample
from studio.audio.mix import mixdown
from studio.audio.voice import compress, eq, highpass

BPM = 112.; BARS = 6; TITLE = "Puddle Parade"
CHORDS = ["C", "C", "G", "C,F", "F,G", "F,G"]
LINES = [   # (words, [(note, beat, length)])
    ("Rain, rain, drip, drop, drip!", [("E4", 4, .95), ("G4", 5, .95), ("A4", 6, .48), ("G4", 6.5, .48), ("E4", 7, .9)]),
    ("Put my boots on, zip, zip, zip!", [("D4", 8, .48), ("D4", 8.5, .48), ("E4", 9, .48), ("F4", 9.5, .48), ("G4", 10, .48), ("A4", 10.5, .48), ("B4", 11, .9)]),
    ("Splash, splash, jump with me!", [("C5", 12, .95), ("G4", 13, .95), ("A4", 14, .48), ("A4", 14.5, .48), ("C5", 15, .9)]),
    ("Puddles, puddles, one, two, three!", [("A4", 16, .48), ("F4", 16.5, .48), ("A4", 17, .48), ("F4", 17.5, .48), ("D4", 18, .48), ("E4", 18.5, .48), ("G4", 19, .9)]),
    ("Look up high, a rainbow sky!", [("F4", 20, .48), ("G4", 20.5, .48), ("A4", 21, .48), ("A4", 21.5, .48), ("B4", 22, .48), ("G4", 22.5, .48), ("C5", 23, 2.5)])]
SPLASHES = [12, 13, 15, 20]; LYRICS = " ".join(t for t, _ in LINES)
LEAD = dict(voice="heart", formant=1.17, speed=.7, gain=1.); FRIEND = dict(voice="puck", formant=1.42, speed=.7, gain=.24, pan=.35); CHOIR = dict(voice="emma", formant=1.12, speed=.7, gain=.20, pan=-.35, detune=.05)


def clock(): return Clock(bpm=BPM)


def shout(text, voice="heart", up=1.22, formant=1.20):
    """A spoken line in a brighter, younger voice."""
    import pyworld as pw
    from studio.audio.voice import warp_formants
    y, ph = speech.say(text, voice, .95); x = y.astype(np.float64); f0, t = pw.harvest(x, speech.RATE, frame_period=5.); sp = pw.cheaptrick(x, f0, t, speech.RATE); ap = pw.d4c(x, f0, t, speech.RATE); return resample(pw.synthesize(f0 * up, warp_formants(sp, formant), ap, speech.RATE, 5.).astype(np.float32), speech.RATE, SR), ph


def build():
    """Returns (final mix, stems, info) where info holds the timed sounds that drive the mouths."""
    c = clock(); L = float(c.time(BARS * 4 + 2)) + .4; mx = band.Mixer(c, L); band.backing(mx, CHORDS, BARS, 0, "puddle", intro=1, fills=(2, 4), melody=[q for t, n in LINES for q in n])
    mx.add("fx", band.rain(float(c.time(20.5))), 0, .34); [mx.add("fx", band.drip(n), b, .55, p) for n, b, p in (("G5", .25, -.4), ("E5", 1., .4), ("A5", 1.75, -.2), ("C6", 2.25, .3), ("G5", 6, -.3), ("E5", 6.5, .3), ("G5", 7, 0))]
    for b in SPLASHES:
        mx.add("fx", band.splash(), b, .40, -.2 if b % 2 else .2)
    for b in (10, 10.5, 11):
        mx.add("fx", band.whoosh(.16), b, .45, .25)
    mx.add("fx", band.sparkle(), 20.6, .75, .2); mx.add("fx", band.boing(), 14.4, .5)
    for i, n in enumerate(("C5", "E5", "G5", "C6")):
        mx.add("bells", band.marimba(n, .8), 24 + i * .125, .55, -.3 + .2 * i)
    for n in band.chord("C", 3) + band.chord("C", 4):
        mx.add("ukulele", band.pluck(n, 2., .8), 24, .36)
    mx.add("drums", band.kick(), 24, .9); mx.add("drums", band.crash(), 24, .5); mx.add("bass", band.bass("C2", 1.1), 24, .9)
    hi, ph = shout("Drip, drop!", "heart"); t0 = float(c.time(1.5)); lead, sung = singing.choir(LINES, c, L, [LEAD]); k = int(t0 * SR); lead[k:k + len(hi)] += hi[:, None] * 1.1; others, _ = singing.choir(LINES[2:], c, L, [FRIEND, CHOIR]); tone = [("bell", 320, -2.5, 1.), ("bell", 3000, 3., .9), ("high", 8000, 3.5, .7)]
    lead = compress(eq(highpass(lead, 130), tone), -24, 3.); others = compress(eq(highpass(others, 160), tone), -24, 3.); stems = {**{k: v.astype(np.float32) for k, v in mx.stems.items()}, "voice": lead, "choir": others}; out, rep = mixdown(stems, duck=5.5, focus=7.)
    return out, stems, dict(title=TITLE, bpm=BPM, bars=BARS, seconds=L, mix=rep, spoken=[(s, a + t0, b + t0) for s, a, b in ph if s not in speech.MARKS], sung=sung, splashes=SPLASHES)
