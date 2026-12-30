"""A small built-in band. Every sound is computed here, so the music carries no sample or library licences."""
import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt
from .io import SR
from .singing import midi

rg = np.random.RandomState(3); hz = lambda n: 440 * 2 ** ((midi(n) - 69) / 12); tl = lambda s: np.arange(int(s * SR)) / SR
def _f(x, lo=None, hi=None, o=2):
    if lo:
        x = sosfilt(butter(o, lo, "high", fs=SR, output="sos"), x)
    return sosfilt(butter(o, hi, "low", fs=SR, output="sos"), x) if hi else x


def kick(): t = tl(.32); return np.sin(2 * np.pi * (48 * t + 9.5 * (1 - np.exp(-t * 38)) / 3.8)) * np.exp(-t * 10) * .95 + _f(rg.randn(len(t)), 2000) * np.exp(-t * 400) * .15
def snare(): t = tl(.22); return _f(rg.randn(len(t)), 1200, 9000) * np.exp(-t * 22) * .5 + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 28) * .35
def hat(o=0): t = tl(.05 + .2 * o); return _f(rg.randn(len(t)), 7500) * np.exp(-t * (90 - 70 * o)) * .28
def shaker(): t = tl(.09); return _f(rg.randn(len(t)), 5000, 12000) * np.sin(np.pi * np.clip(t / .09, 0, 1)) ** 2 * .22
def tom(n="C3"): t = tl(.35); f = hz(n); return np.sin(2 * np.pi * (f * t + f * .02 * (1 - np.exp(-t * 30)))) * np.exp(-t * 9) * .7
def crash(): t = tl(1.6); return _f(rg.randn(len(t)), 4000) * np.exp(-t * 3) * .22
def tamb(): t = tl(.14); return (_f(rg.randn(len(t)), 6500) * np.exp(-t * 35) + sum(np.sin(2 * np.pi * f * t) for f in (6200, 7450, 8800)) * .12 * np.exp(-t * 45)) * .25


def clap():
    t = tl(.24); e = sum(np.where(t >= d, np.exp(-(t - d) * (260 if d < .025 else 30)), 0) for d in (0, .011, .021, .030)); return _f(rg.randn(len(t)), 900, 5200) * e * .55


def pluck(n, s=1.2, bright=.5, damp=.996):
    """Plucked nylon string (Karplus-Strong)."""
    f = hz(n); p = int(SR / f - .5); m = int(s * SR); x = np.zeros(m); b = rg.uniform(-1, 1, p); b = np.convolve(b, np.ones(3) / 3 if bright < .6 else [1.], "same"); x[:p] = b; y = lfilter([1.], np.r_[1, np.zeros(p - 1), -damp / 2, -damp / 2], x); return y * np.exp(-tl(s) * 1.6)[:m] * np.minimum(1, (m - np.arange(m)) / 800) * .42


def marimba(n, s=.6): t = tl(s); f = hz(n); return (np.sin(2 * np.pi * f * t) * np.exp(-t * 7) + .32 * np.sin(2 * np.pi * 3.98 * f * t) * np.exp(-t * 22) + .1 * np.sin(2 * np.pi * 9.6 * f * t) * np.exp(-t * 45)) * .5
def glock(n, s=1.1): t = tl(s); f = hz(n); return (np.sin(2 * np.pi * f * t) * np.exp(-t * 4) + .4 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t * 9) + .2 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t * 18)) * .26
def bass(n, s=.4): t = tl(s); f = hz(n); return np.tanh(1.6 * (np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) * np.exp(-t * 9))) * np.minimum(1, t / .006) * np.exp(-t * 2.2) * np.minimum(1, (s - t) / .03) * .52


def accordion(notes, s):
    t = tl(s); y = 0
    for n in notes:
        for d in (-.05, .06):
            p = hz(midi(n) + d) * t; y = y + (2 * (p % 1) - 1) * .5 + np.sign(np.sin(2 * np.pi * p)) * .18
    return _f(y, 200, 3200) * np.minimum(1, t / .05) * np.minimum(1, (s - t) / .08) * (1 + .06 * np.sin(2 * np.pi * 5 * t)) * .11


def whistle(n, s): t = tl(s); f = hz(n); return (np.sin(2 * np.pi * f * t + .18 * np.sin(2 * np.pi * 5.5 * t) * np.clip(t / .2, 0, 1)) + .04 * _f(rg.randn(len(t)), 2000, 7000)) * np.minimum(1, t / .03) * np.minimum(1, (s - t) / .05) * .24
def boing(): t = tl(.55); return np.sin(2 * np.pi * (160 * t + 26 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 5))) * np.exp(-t * 6) * .4
def pop(): t = tl(.09); return np.sin(2 * np.pi * (300 * t + 3200 * t * t)) * np.exp(-t * 38) * .7
def whoosh(s=.5): t = tl(s); n = rg.randn(len(t)); e = np.sin(np.pi * t / s) ** 2; return (_f(n, 400, 2500) * (1 - t / s) + _f(n, 1800, 8000) * t / s) * e * .3
def sparkle(): return sum(np.pad(glock(88 + k, .7), (i * 2160, (6 - i) * 2160)) for i, k in enumerate((0, 4, 7, 12, 16, 19, 24))) * .5


CHORDS = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "sus": (0, 5, 7)}


def drip(n="E5"): t = tl(.16); f = hz(n); return np.sin(2 * np.pi * (f * t + f * 1.1 * t * t / .16)) * np.exp(-t * 26) * np.minimum(1, t / .002) * .55


def splash(s=.55): t = tl(s); n = rg.randn(len(t)); return (_f(n, 500, 5200) * np.exp(-t * 9) * np.minimum(1, t / .006) * .5 + _f(n, 180, 700) * np.exp(-t * 16) * .55 + sum(np.pad(drip(76 + 5 * (k % 3)), (int(SR * (.10 + .07 * k)), len(t)))[:len(t)] * .30 for k in range(4)))


def horn(s=.20, notes=("F4", "A4")):
    """Round toy horn of a friendly bus."""
    t = tl(s); e = np.minimum(1, t / .012) * np.minimum(1, (s - t) / .035); return sum(np.tanh(2.2 * (np.sin(2 * np.pi * f * t) + .45 * np.sin(4 * np.pi * f * t) + .25 * np.sin(6 * np.pi * f * t))) for f in map(hz, notes)) * e * .24


def motor(s, bpm=120.):
    """Soft purring engine that breathes with the beat."""
    t = tl(s); w = 2 * np.pi * 46 * t + .9 * np.sin(2 * np.pi * 2.1 * t); x = np.tanh(1.8 * np.sin(w)) * (.55 + .45 * np.sin(2 * np.pi * 23 * t)) + .5 * _f(rg.randn(len(t)), 90, 420) * (.6 + .4 * np.sin(w)); return _f(x, None, 520) * (.8 + .2 * np.cos(2 * np.pi * bpm / 60 * t)) * np.minimum(np.minimum(1, t / .3), np.maximum((s - t) / .8, 0).clip(0, 1)) * .30


def rain(s):
    """Soft steady rain with single drops; loops without a seam because it only fades at the ends."""
    t = tl(s); n = rg.randn(len(t)); x = _f(n, 900, 9000) * .040 + _f(n, 2500, 6000) * .030 * (1 + .4 * np.sin(2 * np.pi * .23 * t))
    for k in range(int(s * 9)):
        d = drip(72 + rg.randint(0, 20)) * rg.uniform(.02, .09); i = rg.randint(0, max(len(x) - len(d), 1)); x[i:i + len(d)] += d
    return x * np.clip(np.minimum(t / .25, (s - t) / 1.2), 0, 1)


def chord(name, octave=4):
    r = name[0] + (name[1] if len(name) > 1 and name[1] in "#b" else ""); q = name[len(r):]; b = midi(r + str(octave)); return [b + i for i in CHORDS[q]]


class Mixer:
    """Named stems on a beat grid."""

    def __init__(self, clock, length):
        self.clock, self.n = clock, int(length * SR); self.stems = {}

    def add(self, stem, sound, beat=None, gain=1., pan=0., time=None):
        x = self.stems.setdefault(stem, np.zeros((self.n, 2))); t = float(self.clock.time(beat)) if time is None else time; i = int(round(t * SR)); s = np.asarray(sound); s = s[max(-i, 0):]; i = max(i, 0); s = s[:self.n - i]
        if len(s):
            x[i:i + len(s)] += s[:, None] * gain * np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * 1.414 if s.ndim == 1 else s * gain
        return self


def backing(mx, chords, bars, start_bar=0, groove="farm", intro=0, fills=(), melody=None, energy=1.):
    """Plays a style over chords: one chord name (or two, comma separated) per bar."""
    if groove == "puddle":
        return puddle_band(mx, chords, bars, start_bar, intro, fills, melody, energy)
    if groove == "ride":
        return ride_band(mx, chords, bars, start_bar, intro, fills, melody, energy)
    if groove == "lullaby":
        return music_box(mx, chords, bars, start_bar, melody)
    ks, sn, hh, sh, tb, cp = kick(), snare(), hat(), shaker(), tamb(), clap()
    for b in range(bars):
        c = [q.strip() for q in chords[b % len(chords)].split(",")]; B = (start_bar + b) * 4; full = b >= intro
        for h in range(2):
            ch = c[min(h, len(c) - 1)]; tri = chord(ch, 4); root = chord(ch, 2)[0]; beat = B + 2 * h
            for off, up in ((0, 0), (1, 0), (1.5, 1)):                         # ukulele strum: down, down-up
                for i, n in enumerate(tri[::-1] if up else tri):
                    mx.add("ukulele", pluck(n + (12 if i == 0 else 0), .8, .8), beat + off + i * .012 * 2, .34 if off else .42, -.25)
            if full:
                mx.add("bass", bass(root, .42), beat, .85); mx.add("bass", bass(root + 7, .30), beat + 1, .7); mx.add("bass", bass(root + 12, .16), beat + 1.5, .45)
                mx.add("keys", accordion([n - 0 for n in tri], .32), beat + .5, .55, .25); mx.add("keys", accordion([n - 0 for n in tri], .32), beat + 1.5, .55, .25)
        for q in range(4):
            if full:
                mx.add("drums", ks, B + q, .85 if q % 2 == 0 else .5 * energy); mx.add("drums", sn if q % 2 else tb, B + q, .5 if q % 2 else .3, .05)
            for e in (0, .5):
                mx.add("drums", sh, B + q + e, .55 if e else .35, .35)
        if b in fills:
            for i, n in enumerate(("G3", "G3", "E3", "C3")):
                mx.add("drums", tom(n), B + 3 + i * .25, .6, -.4 + .25 * i)
            mx.add("drums", crash(), B + 4, .5, .2)
    for n, b, d in melody or []:
        mx.add("bells", glock(midi(n) + 12, .9), b, .42, .3); mx.add("bells", marimba(midi(n), .5), b, .35, -.1)
    return mx


def puddle_band(mx, chords, bars, start_bar=0, intro=0, fills=(), melody=None, energy=1.):
    """Bouncy marimba with an off-beat strum, finger clicks and a strolling bass. For rain, walking and funny songs."""
    ks, sh, cl = kick(), shaker(), clap()
    for b in range(bars):
        c = [q.strip() for q in chords[b % len(chords)].split(",")]; B = (start_bar + b) * 4; full = b >= intro
        for h in range(2):
            ch = c[min(h, len(c) - 1)]; tri = chord(ch, 4); root = chord(ch, 2)[0]; beat = B + 2 * h; run = (tri[0], tri[2], tri[1] + 12, tri[2])
            for i in range(4):
                mx.add("bells", marimba(run[i], .45), beat + i * .5, .40 if i % 2 else .50, -.3 + .2 * i)
            if full:
                for off in (.5, 1.5):
                    for i, n in enumerate(tri):
                        mx.add("ukulele", pluck(n, .22, .9), beat + off + i * .008, .34, .3)
                for off, n, d in ((0, root, .40), (1., root + 7, .34), (1.5, root + 9 if h else root + 4, .16)):
                    mx.add("bass", bass(n, d), beat + off, .85)
        for q in range(4):
            if full:
                mx.add("drums", ks, B + q, .8 if q % 2 == 0 else .35 * energy); q % 2 and mx.add("drums", cl, B + q, .22, .25)
            for e in (0, .5):
                mx.add("drums", sh, B + q + e, .6 if e else .3, -.35)
        if b in fills:
            for i, n in enumerate(("C4", "G3", "E3", "C3")):
                mx.add("drums", tom(n), B + 3 + i * .25, .5, -.4 + .25 * i)
            mx.add("drums", crash(), B + 4, .4, .2)
    for n, b, d in melody or []:
        mx.add("bells", marimba(midi(n) + 12, .5), b, .42, .15)
    return mx


def ride_band(mx, chords, bars, start_bar=0, intro=0, fills=(), melody=None, energy=1.):
    """Rolling train beat: brushes on every quarter of a beat, rolling plucked strings and a bass that walks from root to fifth. For buses, trains, bicycles and journeys."""
    ks, sn, sh, tb = kick(), snare(), shaker(), tamb()
    for b in range(bars):
        c = [q.strip() for q in chords[b % len(chords)].split(",")]; B = (start_bar + b) * 4; full = b >= intro
        for h in range(2):
            ch = c[min(h, len(c) - 1)]; tri = chord(ch, 4); root = chord(ch, 2)[0]; beat = B + 2 * h; roll = (tri[0], tri[1], tri[2], tri[0] + 12, tri[2], tri[1], tri[0] + 12, tri[2])
            for i, n in enumerate(roll):                                  # one plucked string after the other, a little louder on the beat
                mx.add("ukulele", pluck(n, .42, .95), beat + i * .25, .40 if i % 4 == 0 else .24, -.35 + .1 * (i % 4))
            if full:
                mx.add("bass", bass(root, .40), beat, .9); mx.add("bass", bass(root + 7 if root < 43 else root - 5, .34), beat + 1, .8); h and mx.add("bass", bass(root + 4, .16), beat + 1.5, .5)
                for off in (.5, 1.5):
                    mx.add("keys", accordion(list(tri), .20), beat + off, .42, .35)
        for q in range(16):
            if full:
                mx.add("drums", sn if q % 4 == 2 else sh, B + q * .25, .34 * energy if q % 4 == 2 else (.60 if q % 4 == 0 else .34), .1)
            elif q % 2 == 0:
                mx.add("drums", sh, B + q * .25, .35, .1)
        if full:
            for q in range(4):
                mx.add("drums", ks, B + q, .80 if q % 2 == 0 else .45 * energy); q % 2 and mx.add("drums", tb, B + q, .30, .3)
        if b in fills:
            for i, n in enumerate(("G3", "E3", "G3", "C3")):
                mx.add("drums", tom(n), B + 3 + i * .25, .5, -.4 + .25 * i)
            mx.add("drums", crash(), B + 4, .4, .2)
    for n, b, d in melody or []:
        mx.add("bells", whistle(n, max(min(d * .45, .6), .16)), b, .30, .2); mx.add("bells", marimba(n, .5), b, .30, -.1)
    return mx


def music_box(mx, chords, bars, start_bar=0, melody=None):
    """Music box over a soft pad, no drums. For lullabies."""
    for b in range(bars):
        c = [q.strip() for q in chords[b % len(chords)].split(",")]; B = (start_bar + b) * 4
        for h in range(2):
            ch = c[min(h, len(c) - 1)]; tri = chord(ch, 5); beat = B + 2 * h
            for i, n in enumerate((tri[0], tri[1], tri[2], tri[1])):
                mx.add("bells", glock(n, 1.4), beat + i * .5, .26 if i else .34, -.25 + .17 * i)
            mx.add("bass", bass(chord(ch, 2)[0], 1.0), beat, .40); mx.add("keys", accordion(chord(ch, 4), float(mx.clock.time(beat + 2) - mx.clock.time(beat))), beat, .16)
    for n, b, d in melody or []:
        mx.add("bells", glock(midi(n) + 12, 1.6), b, .30, .2)
    return mx


def reverb(x, seconds=1.1, wet=.14, pre=.012):
    t = tl(seconds); r = np.random.RandomState(9); ir = np.stack([_f(r.randn(len(t)), 300, 6500) * np.exp(-t * 6.2 / seconds) for _ in (0, 1)], 1); ir = np.r_[np.zeros((int(pre * SR), 2)), ir]; ir /= np.sqrt((ir ** 2).sum(0)); w = np.stack([fftconvolve(x[:, k], ir[:, k])[:len(x)] for k in (0, 1)], 1); return x + w * wet
