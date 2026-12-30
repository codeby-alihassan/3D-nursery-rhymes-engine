"""Words, melody and arrangement. Written for this studio; no outside music is used."""
from studio.animation.performance import Clock
from studio.audio import band, singing
from studio.audio.mix import mixdown
from studio.audio.voice import compress, eq, highpass

BPM = 126.; BARS = 7; TITLE = "Barnyard Boogie"
CHORDS = ["G", "G", "G,D", "G,C", "C,G", "C,D", "G"]
LINES = [   # (words, [(note, beat, length)])
    ("Do the barnyard boogie!", [("D4", 4, .48), ("D4", 4.5, .48), ("G4", 5, .72), ("G4", 5.75, .24), ("B4", 6, .72), ("A4", 6.75, .8)]),
    ("Stomp with the cow, moo, moo!", [("B4", 8, .48), ("B4", 8.5, .48), ("A4", 9, .48), ("G4", 9.5, .48), ("D4", 10, .95), ("D4", 11, .8)]),
    ("Flap with the duck, quack, quack!", [("B4", 12, .48), ("B4", 12.5, .48), ("C5", 13, .48), ("B4", 13.5, .48), ("G4", 14, .6), ("G4", 15, .6)]),
    ("Spin with the pig, oink, oink!", [("C5", 16, .48), ("C5", 16.5, .48), ("B4", 17, .48), ("A4", 17.5, .48), ("G4", 18, .7), ("G4", 19, .7)]),
    ("Everyone boogie, hey, hey, hey!", [("C5", 20, .32), ("C5", 20.33, .32), ("B4", 20.67, .32), ("A4", 21, .48), ("G4", 21.5, .48), ("B4", 22, .8), ("C5", 23, .8), ("D5", 24, 2.2)])]
LYRICS = " ".join(t for t, _ in LINES); STOMPS = [8., 9., 10., 11.]
LEAD = dict(voice="heart", formant=1.12, speed=.75, gain=1.); LOW = dict(voice="puck", formant=1.02, speed=.75, gain=.34, pan=-.3); HIGH = dict(voice="bella", formant=1.45, speed=.75, gain=.26, pan=.35, detune=.05)


def clock(): return Clock(bpm=BPM)


def build():
    """Returns (final mix, stems, info) where info holds the timed sounds that drive the mouths."""
    c = clock(); L = float(c.time(BARS * 4)) + .5; mx = band.Mixer(c, L); band.backing(mx, CHORDS, BARS - 1, 0, "farm", intro=1, fills=(1, 3), melody=[q for t, n in LINES for q in n], energy=1.1)
    for b in STOMPS:
        mx.add("fx", band.tom("G2"), b, .8)
    for b in (4, 5.75, 12, 13, 20, 22, 23):
        mx.add("drums", band.clap(), b + 1, .55, .15)
    mx.add("fx", band.pop(), .9, .8); mx.add("fx", band.sparkle(), 1., .6, .2); mx.add("fx", band.whoosh(.45), 16., .55, -.3); mx.add("fx", band.whoosh(.45), 18., .55, .3)
    for i, n in enumerate(("G4", "B4", "D5", "G5")):
        mx.add("bells", band.marimba(n, .8), 24 + i * .125, .55, -.3 + .2 * i)
    for n in band.chord("G", 3) + band.chord("G", 4):
        mx.add("ukulele", band.pluck(n, 2., .8), 24, .36)
    mx.add("drums", band.kick(), 24, .9); mx.add("drums", band.crash(), 24, .5); mx.add("bass", band.bass("G2", 1.1), 24, .9)
    lead, sung = singing.choir(LINES, c, L, [LEAD]); others, _ = singing.choir(LINES[1:], c, L, [LOW, HIGH]); tone = [("bell", 320, -2.5, 1.), ("bell", 3000, 3., .9), ("high", 8000, 3.5, .7)]
    lead = compress(eq(highpass(lead, 110), tone), -24, 3.); others = compress(eq(highpass(others, 160), tone), -24, 3.); stems = {**{k: v.astype("float32") for k, v in mx.stems.items()}, "voice": lead, "choir": others}; out, rep = mixdown(stems, duck=5.5, focus=7.)
    return out, stems, dict(title=TITLE, bpm=BPM, bars=BARS, seconds=L, mix=rep, sung=sung)
