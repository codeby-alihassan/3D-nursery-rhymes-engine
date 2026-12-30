"""The reusable motion library.

A clip is a function of the beat that returns a pose (vector of dials, see pose.py). Because clips are written on the
beat they fit any song: the performance converts time to beats. Register a new one with @clip(...).
    beats   natural length (loops repeat after it)      travel  metres moved forward per beat (root motion)
    energy  0 calm .. 1 wild, used by automatic casting    tags    words the automatic casting looks for
"""
import math
import numpy as np
from .pose import DIALS, IX, REST, pose

pi = math.pi; CLIPS = {}


class Clip:
    def __init__(self, name, fn, beats, loop, energy, travel, tags, kind):
        self.name, self.fn, self.beats, self.loop, self.energy, self.travel, self.tags, self.kind = name, fn, beats, loop, energy, travel, tuple(tags.split()), kind; self.doc = (fn.__doc__ or "").strip()

    def __call__(self, b, **k):
        return self.fn(b, **k)


def clip(name, beats=2, loop=True, energy=.5, travel=0., tags="", kind="dance"):
    def deco(fn):
        CLIPS[name] = Clip(name, fn, beats, loop, energy, travel, tags, kind); return fn
    return deco


# ---- helpers on poses
def add(v, **k):
    v = v.copy()
    for n, x in k.items():
        v[IX[n]] += x
    return v


def put(v, **k):
    v = v.copy()
    for n, x in k.items():
        v[IX[n]] = x
    return v


def blend(v, w, **k):
    v = v.copy()
    for n, x in k.items():
        v[IX[n]] += (x - v[IX[n]]) * w
    return v


_pairs = [("l" + q, "r" + q) for q in "x y z t elb curl thumb spread point palm wrist".split()] + [("fl" + q, "fr" + q) for q in "x y z p".split()] + [("shrugl", "shrugr"), ("blinkL", "blinkR")]
_A = [IX[a] for a, _ in _pairs]; _B = [IX[b] for _, b in _pairs]; _N = [IX[k] for k in "spin lean hx hrz cy cz ny nz gx rootx".split()]


def mirror(v):
    q = v.copy(); q[_A] = v[_B]; q[_B] = v[_A]; q[_N] *= -1; return q


def ss(a, b, x):
    u = min(max((x - a) / (b - a), 0.), 1.); return u * u * (3 - 2 * u)


def even(a, b, x, soft=1 / 6):
    """From 0 to 1 at almost constant speed, with a short soft start and end: peak speed 1.2 times the average (`ss`: 1.5)."""
    u = min(max((x - a) / (b - a), 0.), 1.); v = 1 / (1 - soft); return v * u * u / (2 * soft) if u < soft else 1 - v * (1 - u) ** 2 / (2 * soft) if u > 1 - soft else v * (u - soft / 2)


def hit(x, tr=.42, ov=.15):
    """Arrival curve: anticipate, arrive exactly at x=0, overshoot a little, settle."""
    if x <= -tr:
        return 0.
    if x < 0:
        u = (x + tr) / tr; return u * u * (2.2 - 1.2 * u)
    return 1 + ov * math.sin(pi * min(x / .36, 3)) * math.exp(-x * 4.2)


def keyposes(K, b, step=1., loop=True, tr=.42):
    """Key poses that land exactly on the beat."""
    x = b / step; i = math.floor(x); n = len(K); g = (lambda j: K[j % n]) if loop else (lambda j: K[max(0, min(n - 1, j))]); a, c = hit((x - i) * step, tr), hit((x - i - 1) * step, tr); return g(i - 1) + (g(i) - g(i - 1)) * a + (g(i + 1) - g(i)) * c


def side(b, p=.6):
    s = math.cos(pi * b); return math.copysign(abs(s) ** p, s)


def bob(v, b, a=1.):
    c = (.5 + .5 * math.cos(2 * pi * b)) ** 1.3; return add(v, hz=-.060 * a * c, nx=.08 * a * c, sq=-.025 * a * c + .012 * a, cx=.03 * a * c)


def sway(v, b, a=1.):
    s = side(b); return add(v, hx=.060 * a * s, hrz=.13 * a * s, cy=-.10 * a * s, ny=.13 * a * s, cz=-.10 * a * s, frp=.55 * a * max(s, 0), frz=.012 * a * max(s, 0), flp=.55 * a * max(-s, 0), flz=.012 * a * max(-s, 0), lean=.03 * a * s)


def breathe(v, b, a=1.):
    q = math.sin(b * pi / 2); return add(v, cx=-.012 * a * q, hz=.004 * a * q, nx=.010 * a * q, lz=.012 * a * q, rz=.012 * a * q, shrugl=.05 * a * q, shrugr=.05 * a * q)


HAPPY = dict(smile=.8, cheek=.25, browUp=.25); OPEN = dict(lspread=.8, rspread=.8, lcurl=.05, rcurl=.05); HB = pose(**HAPPY)


# ---- everyday
@clip("idle", 4, energy=.05, tags="wait listen stand calm", kind="base")
def idle(b, a=1.):
    """Standing, breathing, weight shifting gently from foot to foot."""
    s = math.sin(b * pi / 4); return breathe(add(pose(smile=.85, cheek=.15, browUp=.15), hx=.018 * a * s, cy=-.02 * a * s, ny=.035 * a * math.sin(b * pi / 4 + .6), nz=.05 * a * math.sin(b * pi / 6)), b, a)


@clip("listen", 4, energy=.1, tags="hear ear sound", kind="base")
def listen(b):
    """Hand behind the ear, leaning towards the sound."""
    q = .5 + .5 * math.sin(b * pi / 2); return breathe(pose(smile=.4, browUp=.7, wide=.25, lx=.62, ly=.18, lz=.72, lpalm=.2, lcurl=.18, lelb=.5, rx=.30, ry=.25, rz=-.62, lean=.05 + .02 * q, ny=.18 + .05 * q, nz=.15, gx=.25), b)


@clip("sit", 4, energy=.1, tags="sit chair bench rest", kind="base")
def sit(b, seat=.30, hip=.47, swing=.0):
    """Sitting on something seat metres high; swing lets the feet dangle and kick."""
    k = seat - hip + .035; s = math.sin(b * pi); return breathe(pose(smile=.55, hz=k, hy=-.02, fly=.20 + swing * .05 * s, fry=.20 - swing * .05 * s, flz=max(seat - .30, 0) + swing * .06 * max(s, 0), frz=max(seat - .30, 0) + swing * .06 * max(-s, 0), flp=-.10 * swing * s, frp=.10 * swing * s, flx=.02, frx=.02, lx=.16, ly=.50, lz=-.58, rx=.16, ry=.50, rz=-.58, lcurl=.25, rcurl=.25, lpalm=-.6, rpalm=-.6), b)


def _transition(v0, v1, u, dip=0., fwd=0.):
    w = ss(0, 1, u); return add(v0 + (v1 - v0) * w, cx=fwd * math.sin(pi * min(max(u, 0), 1)), hz=-dip * math.sin(pi * min(max(u, 0), 1)))


@clip("sit_down", 2, loop=False, energy=.2, tags="sit", kind="base")
def sit_down(b, **k): return _transition(idle(b), sit(b, **k), b / 1.8, fwd=.35)


@clip("stand_up", 2, loop=False, energy=.25, tags="stand up", kind="base")
def stand_up(b, **k): return _transition(sit(b, **k), idle(b), b / 1.8, fwd=.38)


def gait(ph, stride, stance, lift, toe):
    """One foot: planted and moving back at travel speed during stance, swinging forward otherwise."""
    ph %= 1
    if ph < stance:
        u = ph / stance; return stride * (.5 - u), 0., -.28 * toe * (1 - ss(0, .18, u)) + .75 * toe * ss(.72, 1., u), 1.
    u = (ph - stance) / (1 - stance); return stride * (-.5 + ss(0, 1, u)), lift * math.sin(pi * u) ** .9, .75 * toe * (1 - ss(0, .45, u)) - .28 * toe * ss(.6, 1, u), 0.


WALK_STRIDE, WALK_STANCE, RUN_STRIDE, RUN_STANCE = .21, .62, .24, .38


@clip("walk", 2, energy=.3, travel=WALK_STRIDE / (WALK_STANCE * 2), tags="walk go travel road", kind="travel")
def walk(b, a=1., bounce=1.):
    """Cheerful walk: one step per beat. Feet stay planted when the root moves `travel` metres per beat."""
    p = b / 2; l = gait(p, WALK_STRIDE * a, WALK_STANCE, .055, 1.); r = gait(p + .5, WALK_STRIDE * a, WALK_STANCE, .055, 1.); s = math.sin(2 * pi * p); c = math.cos(4 * pi * p)
    return pose(HB, fly=l[0], flz=l[1], flp=l[2], fry=r[0], frz=r[1], frp=r[2], hz=-.022 + .014 * bounce * c * -1, hx=.024 * math.sin(2 * pi * p + .5), hrz=-.14 * math.cos(2 * pi * p), cz=.16 * math.cos(2 * pi * p), cx=.05, ny=.05 * s, nz=-.05 * math.cos(2 * pi * p), nx=.03 * c, lx=.34, ly=.10 - .42 * math.cos(2 * pi * p), lz=-.74, rx=.34, ry=.10 + .42 * math.cos(2 * pi * p), rz=-.74, lcurl=.35, rcurl=.35)


@clip("run", 1, energy=.85, travel=RUN_STRIDE / RUN_STANCE, tags="run fast race chase hurry", kind="travel")
def run(b, a=1.):
    """Bouncy run, two steps per beat, both feet off the ground between steps."""
    p = b; l = gait(p, RUN_STRIDE * a, RUN_STANCE, .13, 1.2); r = gait(p + .5, RUN_STRIDE * a, RUN_STANCE, .13, 1.2); c = math.cos(4 * pi * p - .9)
    return pose(HB, z=max(0, -.045 * c), hz=-.045 - .02 * c, fly=l[0], flz=l[1], flp=l[2], fry=r[0], frz=r[1], frp=r[2], pitch=.05, cx=.16, hrz=-.18 * math.cos(2 * pi * p), cz=.22 * math.cos(2 * pi * p), nx=-.10, lx=.34, ly=.24 - .40 * math.cos(2 * pi * p), lz=-.36 - .08 * math.cos(2 * pi * p), rx=.34, ry=.24 + .40 * math.cos(2 * pi * p), rz=-.36 + .08 * math.cos(2 * pi * p), lcurl=.7, rcurl=.7, open=.35, smile=.9)


@clip("tiptoe", 2, energy=.25, travel=.10, tags="quiet sneak secret night shh", kind="travel")
def tiptoe(b):
    """Exaggerated sneaking on the toes."""
    v = walk(b, .6); p = b / 2; return add(put(v, lx=.42, ly=.55, lz=.10 + .08 * math.sin(2 * pi * p), rx=.42, ry=.55, rz=.10 - .08 * math.sin(2 * pi * p), lpalm=-.5, rpalm=-.5, lcurl=.5, rcurl=.5, smile=.3, press=.4, wide=.5, browUp=.5), flz=.05, frz=.05, flp=.45, frp=.45, hz=.02, cx=.18, shrugl=.5, shrugr=.5)


# ---- gestures (overlays on any base)
@clip("wave", 2, energy=.4, tags="hello hi bye goodbye wave", kind="gesture")
def wave(b, s="l"):
    q = math.sin(2 * pi * b); v = blend(bob(sway(HB, b / 2, .4), b, .4), 1., lx=.86 + .20 * q, ly=.32, lz=.60 - .05 * abs(q), lt=.45 * q, lcurl=0., lspread=1., lpalm=.0, ny=.08, smile=.95, open=.25); return v if s == "l" else mirror(v)


@clip("point", 2, energy=.35, tags="look there see point you one", kind="gesture")
def point(b, s="l", up=.30):
    v = put(bob(HB, b, .4), lx=.45, ly=.92, lz=up, lpoint=1., lthumb=.4, rx=.32, ry=.15, rz=-.58, rcurl=.7, cz=.12, ny=.05, browUp=.6, open=.2); return v if s == "l" else mirror(v)


@clip("clap", 2, energy=.5, tags="clap hands together", kind="gesture")
def clap(b, per_beat=1., hi=0.):
    """Palms meet exactly on every beat."""
    x = b * per_beat; d = abs(x - round(x)) / per_beat; s = 1 - math.exp(-(d / .16) ** 2); return put(bob(sway(HB, b, .5), b, .9), lx=.02 + .42 * s, ly=.74 - .05 * s, lz=-.05 + hi + .05 * s, rx=.02 + .42 * s, ry=.74 - .05 * s, rz=-.05 + hi + .05 * s, cl=1. - .55 * s, lcurl=.05, rcurl=.05, smile=.95, open=.25)


@clip("beckon", 2, energy=.4, tags="come here join follow", kind="gesture")
def beckon(b):
    q = .5 + .5 * math.cos(2 * pi * b); return bob(sway(pose(HB, lx=.35, ly=.82 - .30 * q, lz=.05 + .30 * q, rx=.35, ry=.82 - .30 * q, rz=.05 + .30 * q, lpalm=.8, rpalm=.8, lcurl=.15 + .5 * q, rcurl=.15 + .5 * q, cx=.10 - .12 * q), b, .7), b)


@clip("search", 4, energy=.35, tags="where look find search hide seek", kind="gesture")
def search(b):
    """Hand shading the eyes, looking left and right."""
    s = math.sin(pi * b * .5 + .6); return bob(pose(HB, lx=.55, ly=.62, lz=.72, lpalm=-.7, lcurl=.1, rx=.26, ry=.05, rz=-.55, rcurl=.5, cx=.10, cz=.30 * s, nz=.30 * s, ny=.08 * s, hx=.04 * s, wide=.45, browUp=.8, funnel=.35, open=.15, smile=.1, gx=.3 * s), b, .5)


@clip("hug", 4, energy=.2, tags="hug love friend cuddle", kind="gesture")
def hug(b):
    s = math.sin(pi * b / 2); return pose(smile=.9, cheek=.7, blinkL=1., blinkR=1., lx=-.30, ly=.42, lz=-.05, rx=-.30, ry=.46, rz=-.16, lelb=.7, relb=.7, lpalm=-.2, rpalm=-.2, lean=.06 * s, ny=.14 * s, hx=.03 * s, shrugl=.5, shrugr=.5)


@clip("shrug", 2, energy=.3, tags="don't know maybe why what", kind="gesture")
def shrug(b):
    q = math.sin(pi * min(max(b % 2, 0), 1.6) / 1.6) ** .6; return blend(HB, q, lx=.80, ly=.45, lz=-.10, rx=.80, ry=.45, rz=-.10, lpalm=1., rpalm=1., shrugl=1., shrugr=1., ny=.18, browUp=.9, frown=.35, smile=.1, lcurl=0., rcurl=0.)


@clip("nod", 2, energy=.2, tags="yes ok nod", kind="gesture")
def nod(b): return add(HB, nx=.16 * max(0, math.sin(2 * pi * b)) - .03)


@clip("shake_head", 2, energy=.2, tags="no not never", kind="gesture")
def shake_head(b): return add(put(HB, browUp=.2, smile=.2, press=.3), nz=.26 * math.sin(2 * pi * b))


@clip("kiss", 2, energy=.2, tags="kiss mwah love", kind="gesture")
def kiss(b):
    u = b % 2; w = ss(0, .5, u) * (1 - ss(1., 1.7, u)); f = ss(.7, 1.3, u) * (1 - ss(1.4, 1.9, u)); return blend(HB, max(w, f), lx=.02 + .5 * f, ly=.52 + .4 * f, lz=.42 - .1 * f, lpalm=.7, lcurl=.1, pucker=1. - f, smile=.2 + .8 * f, blinkL=w * (1 - f), blinkR=w * (1 - f))


# ---- speech and song (body language; the mouth comes from the lip-sync track)
@clip("speak", 4, energy=.25, tags="say tell talk speak story", kind="talk")
def speak(b, a=1.):
    q = math.sin(pi * b * .9) * a; r = math.sin(pi * b * .63 + 1.1) * a; return breathe(pose(HB, lx=.40 + .12 * q, ly=.52 + .12 * r, lz=-.28 + .16 * q, lpalm=.6, lcurl=.15, rx=.36, ry=.30 + .10 * q, rz=-.52 + .12 * r, rcurl=.25, ny=.05 * r, nz=.07 * q, nx=.03 * math.sin(pi * b * 1.7), cz=.06 * q, browUp=.25 + .2 * r), b)


@clip("sing", 4, energy=.4, tags="sing song la music", kind="talk")
def sing(b, a=1.):
    q = .5 - .5 * math.cos(pi * b / 2); return bob(sway(pose(HB, lx=.45 + .35 * q, ly=.55 - .10 * q, lz=-.25 + .35 * q, rx=.45 + .35 * q, ry=.55 - .10 * q, rz=-.25 + .35 * q, lpalm=.9, rpalm=.9, lcurl=.05, rcurl=.05, nx=-.06 * q, browUp=.35 + .3 * q), b / 2, .8 * a), b, .6 * a)


@clip("laugh", 2, energy=.6, tags="laugh haha funny giggle", kind="emotion")
def laugh(b):
    q = abs(math.sin(2 * pi * b * 1.5)); return pose(open=.55 + .35 * q, smile=1., cheek=1., blinkL=.85, blinkR=.85, browUp=.5, lx=.05, ly=.42, lz=-.42, rx=.05, ry=.42, rz=-.50, lpalm=-.2, rpalm=-.2, cx=-.08 + .12 * q, nx=-.16 + .08 * q, hz=-.03 * q, sq=.02 * q, shrugl=.5 * q, shrugr=.5 * q, ny=.08 * math.sin(pi * b))


@clip("cry", 2, energy=.3, tags="cry sad boo hurt", kind="emotion")
def cry(b):
    q = math.sin(2 * pi * b); return pose(open=.35 + .2 * abs(q), frown=.9, smile=0., browSad=1., blinkL=.8, blinkR=.8, squint=.5, lx=-.02, ly=.48, lz=.38 + .02 * q, rx=-.02, ry=.48, rz=.38 - .02 * q, lcurl=.8, rcurl=.8, lpalm=-1., rpalm=-1., cx=.16 + .03 * q, nx=.16, shrugl=.6 + .2 * q, shrugr=.6 - .2 * q, hz=-.03)


# ---- dances (from the original Beep Beep choreography, extended for the new hands and faces)
@clip("groove", 2, energy=.45, tags="dance music beat")
def groove(b, a=1.):
    s = side(b); return bob(sway(pose(HB, lx=.48, ly=.50, lz=-.18 + .30 * s, rx=.48, ry=.50, rz=-.18 - .30 * s, lcurl=.55, rcurl=.55), b, a), b, a)


@clip("arms_up", 2, energy=.65, tags="up high hands air")
def arms_up(b, a=1.):
    s = side(b); return bob(sway(pose(HB, lx=.92 + .10 * s, ly=.22, lz=.62 + .12 * s, rx=.92 - .10 * s, ry=.22, rz=.62 - .12 * s, lt=.4 * s, rt=-.4 * s, open=.35, **OPEN), b, a), b, a)


@clip("disco", 2, energy=.7, tags="disco party")
def disco(b): return bob(sway(keyposes([pose(HB, rx=1., ry=.25, rz=.72, rpoint=1., lx=.18, ly=.12, lz=-.52, lcurl=.6, nz=-.35, cz=-.2, open=.3), pose(HB, rx=-.25, ry=.75, rz=-.62, rpoint=1., lx=.18, ly=.12, lz=-.52, lcurl=.6, nz=.25, cz=.25)], b), b), b)


@clip("twist", 1, energy=.6, tags="twist turn shake")
def twist(b):
    q = math.sin(4 * pi * b); return bob(sway(pose(HB, lx=.80, ly=.35, lz=-.05 + .10 * q, rx=.80, ry=.35, rz=-.05 - .10 * q, cz=.16 * q, lcurl=.5, rcurl=.5), b), b)


@clip("side_reach", 2, energy=.55, tags="side left right reach")
def side_reach(b): return bob(sway(keyposes([pose(HB, lx=.95, ly=.2, lz=.45, rx=.2, ry=.75, rz=.05, cz=.3, **OPEN), pose(HB, lx=.2, ly=.75, lz=.05, rx=.95, ry=.2, rz=.45, cz=-.3, **OPEN)], b), b), b)


@clip("pump", 2, energy=.7, tags="up down pump lift")
def pump(b): return bob(sway(keyposes([pose(HB, lx=.75, ly=.35, lz=.75, rx=.75, ry=.35, rz=.75, lcurl=.9, rcurl=.9, open=.4), pose(HB, lx=.5, ly=.55, lz=-.3, rx=.5, ry=.55, rz=-.3, lcurl=.9, rcurl=.9)], b), b), b)


@clip("roll", 1, energy=.5, tags="roll wheels round and round spin wool")
def roll(b, d=1.):
    p = 2 * pi * b * d; return add(bob(sway(pose(HB, lx=-.12, ly=.70 + .17 * math.cos(p), lz=-.02 + .22 * math.sin(p), rx=-.12, ry=.70 - .17 * math.cos(p), rz=-.02 - .22 * math.sin(p), lcurl=.8, rcurl=.8, lpalm=-.6, rpalm=-.6), b / 2, .9), b), cx=.06, pitch=.03)


@clip("wiggle", 1, energy=.75, tags="wiggle shake silly bottom")
def wiggle(b, a=1.):
    q = math.sin(2 * pi * b); q = math.copysign(abs(q) ** .8, q); s = side(b / 2); v = pose(HB, lx=.92, ly=.20, lz=.55 + .18 * q, rx=.92, ry=.20, rz=.55 - .18 * q, lt=.4 * q, rt=-.4 * q, open=.3, **OPEN); return bob(add(v, hx=.085 * a * q, hrz=.26 * a * q, cy=-.13 * a * q, cz=-.12 * a * q, ny=.10 * a * q, lean=.05 * s, spin=.10 * s, hz=-.045), b * 2, .45 * a)


@clip("rock", 2, energy=.4, tags="forward back rock row boat")
def rock(b, a=1.):
    c = side(b, .8); v = pose(HB, lx=.38, ly=.42 * c + .24, lz=-.50 + .16 * abs(c), rx=.38, ry=.42 * c + .24, rz=-.50 + .16 * abs(c)); return bob(add(v, pitch=.17 * a * c, hy=.07 * c * a, cx=.18 * a * c, nx=-.12 * c, flp=.45 * max(c, 0) * a, frp=.45 * max(c, 0) * a), b, .8 * a)


@clip("stomp", 2, energy=.8, tags="stomp stamp feet march boots")
def stomp(b, h=.18):
    """Alternating stomps that land on the beat."""
    v = HB.copy()
    for i, L in ((0, "l"), (1, "r")):
        for k in (0, 2):
            x = (b % 2) - i - k + (0 if (b % 2) - i - k < 1 else 0); up = math.sin(pi * min(max((x + .62) / .62, 0), 1)) ** .8 if -.62 < x < 0 else 0.; imp = ss(-.12, .03, x) * math.exp(-max(x, 0) * 5) if -.12 < x < 1.4 else 0.; sg = -1 if i == 0 else 1
            v = add(v, **{f"f{L}z": h * up, f"f{L}y": .06 * up, f"f{L}p": .30 * up}, lean=sg * .09 * up, hx=sg * .05 * up, ny=-sg * .10 * up, hz=-.060 * imp, sq=-.04 * imp, nx=.10 * imp); w = max(up, imp * .8); v = blend(v, .9 * w, lx=.62, ly=.35, lz=.05 - .45 * imp + .2 * up, rx=.62, ry=.35, rz=.05 - .45 * imp + .2 * up, lcurl=.9, rcurl=.9, open=.35)
    return v


@clip("march", 2, energy=.5, travel=.13, tags="march parade left right soldier", kind="travel")
def march(b):
    s = math.sin(pi * b); l, r = max(s, 0), max(-s, 0); return add(pose(HB, lx=.35, ly=.45 * r - .15 * l, lz=-.50 + .35 * r, rx=.35, ry=.45 * l - .15 * r, rz=-.50 + .35 * l, lcurl=.8, rcurl=.8), flz=.14 * l, fly=.07 * l, flp=.25 * l, frz=.14 * r, fry=.07 * r, frp=.25 * r, hz=-.015, cz=.10 * s, z=0.)


def _jump(v, b, dur, h, star, arms):
    x = b / dur
    if x < -.6 or b - dur > 1.2:
        return v
    if x < 0:
        a = ss(-.55, -.12, x) * (1 - ss(-.12, 0, x) * .6); return blend(add(v, hz=-.13 * a, sq=-.09 * a, cx=.22 * a, nx=-.15 * a), a * arms, lx=.45, ly=-.35, lz=-.65, rx=.45, ry=-.35, rz=-.65)
    if x <= 1:
        w = math.sin(pi * x) ** .6; e = ss(0, .40, x); v = add(v, z=4 * x * (1 - x) * h, sq=.10 * math.cos(pi * x) * (.6 if x < .5 else -.2), flx=.13 * w * star, frx=.13 * w * star, flz=.07 * w, frz=.07 * w, flp=.5 * w, frp=.5 * w, nx=-.10 * w, browUp=.4 * w)
        v = blend(v, e * arms, lx=.95, ly=.20, lz=.72, rx=.95, ry=.20, rz=.72, lspread=1., rspread=1., lcurl=0., rcurl=0.); return put(v, open=max(v[IX["open"]], .9 * w), wide=.4 * w)
    y = b - dur; i = 1.45 * ss(0, .24, y) * math.exp(-y * 3.6) * math.cos(y * 3.4); k = ss(0, .45, y); return blend(add(v, hz=-.11 * i, sq=-.07 * i, nx=.10 * i, flz=0., frz=0.), (1 - ss(.1, .95, y)) * arms, lx=.95 - .03 * k, ly=.20 + .05 * k, lz=.72 - .50 * k, rx=.95 - .03 * k, ry=.20 + .05 * k, rz=.72 - .50 * k, lspread=1. - k, rspread=1. - k)


@clip("jump", 3, loop=False, energy=.95, tags="jump hooray yay up surprise", kind="accent")
def jump(b, dur=1.2, h=.42, star=1., arms=1.):
    """Crouch, leave the ground at beat 0, star shape in the air, land at beat dur. Start it 0.7 beats early."""
    return _jump(HB.copy(), b, dur, h, star, arms)


@clip("hop", 1, energy=.6, tags="hop bunny frog bounce")
def hop(b, h=.14):
    u = b - math.floor(b); a = math.sin(pi * u); i = 1.5 * (1 - math.exp(-u * 22)) * math.exp(-u * 7); v = pose(HB, lx=.80, ly=.25, lz=-.05 + .35 * a, rx=.80, ry=.25, rz=-.05 + .35 * a); return add(v, z=4 * u * (1 - u) * h, sq=-.08 * i + .05 * a, hz=-.05 * i, flp=.4 * a, frp=.4 * a, ny=.10 * side(b / 2 + .25), spin=.12 * side(b / 2 + .25))


@clip("spin", 4, loop=False, energy=.7, tags="spin turn around twirl", kind="accent")
def spin(b, turns=1, dur=2.):
    """Turns on the spot between beat 0 and dur."""
    w = even(0, dur, b); m = math.sin(pi * min(max(b / dur, 0), 1)) ** .5; st = b * pi * 2; v = add(HB, spin=2 * pi * turns * w, flz=.05 * m * max(math.sin(st), 0), frz=.05 * m * max(-math.sin(st), 0), hz=-.02 * m); return blend(v, m, lx=.98, ly=.1, lz=.12, rx=.98, ry=.1, rz=.12, open=.4, **OPEN)


# ---- pretend play (animals and vehicles)
@clip("drive", 2, energy=.4, tags="drive bus car wheel road beep", kind="mime")
def drive(b):
    s = math.sin(pi * b); return bob(pose(HB, lx=.13, ly=.66, lz=-.04 + .11 * s, rx=.13, ry=.66, rz=-.04 - .11 * s, lcurl=.85, rcurl=.85, cy=.07 * s, ny=.10 * s), b, .8)


@clip("honk", 1, energy=.6, tags="beep honk horn", kind="mime")
def honk(b):
    """Presses the horn on every beat."""
    u = b - math.floor(b); w = max(0., (u - .70) / .30); p = max(max(0., 1 - u / .55) ** 1.6, w * w * (3 - 2 * w)); return add(drive(b), rx=-.10 * p, ry=.24 * p, rz=.12 * p, rcurl=-.7 * p, cx=.14 * p, nx=-.10 * p, browUp=.4 * p, wide=.4 * p, open=.4 * p)


@clip("cow", 2, energy=.45, tags="cow moo horns milk", kind="mime")
def cow(b):
    s = side(b); return bob(sway(pose(HB, lx=.42, ly=.35, lz=.80, rx=.42, ry=.35, rz=.80, lpoint=1., rpoint=1., lt=-.4, rt=.4), b, .9), b)


@clip("duck", 2, energy=.55, travel=.09, tags="duck quack waddle penguin", kind="mime")
def duck(b, a=1.):
    s = side(b, .8); u = abs(math.sin(pi * b)); return pose(HB, lx=.70, ly=.02, lz=-.52 + .12 * u, rx=.70, ry=.02, rz=-.52 + .12 * u, lpalm=-.7, rpalm=-.7, lwrist=-.6, rwrist=-.6, lean=.17 * a * s, ny=-.10 * a * s, hx=.03 * s, flz=.10 * max(-s, 0) * a, frz=.10 * max(s, 0) * a, flp=.35 * max(-s, 0), frp=.35 * max(s, 0), hz=-.05, funnel=.4, cx=.10, hy=-.03)


@clip("bird", 1, energy=.55, tags="bird fly wings chicken flap cluck butterfly", kind="mime")
def bird(b, a=1.):
    q = math.sin(2 * pi * b); s = side(b); return bob(add(pose(HB, lx=.85, ly=.02, lz=.05 + .42 * q, rx=.85, ry=.02, rz=.05 + .42 * q, lwrist=-.3 * q, rwrist=-.3 * q, lcurl=0., rcurl=0.), hx=.05 * s * a, hrz=.15 * s * a, nx=.10 * math.cos(2 * pi * b), cx=.10), b, a)


@clip("bee", 1, energy=.7, tags="bee buzz busy", kind="mime")
def bee(b):
    q = math.sin(b * 2 * pi * 4); r = math.cos(b * 2 * pi * 4); s = side(b); return bob(sway(pose(HB, lx=.66 + .06 * q, ly=.30, lz=.20 + .10 * r + .1 * s, rx=.66 + .06 * r, ry=.30, rz=.20 + .10 * q - .1 * s, lt=.5 * q, rt=.5 * r, wideM=.6), b, .8), b, .8)


@clip("horse", 1, energy=.7, travel=.16, tags="horse neigh gallop clip clop pony", kind="mime")
def horse(b):
    s = math.sin(2 * pi * b); return pose(HB, lx=.12, ly=.62, lz=-.10 + .08 * s, rx=.12, ry=.62, rz=-.22 + .08 * s, lcurl=.9, rcurl=.9, z=.06 * max(s, 0), hz=-.03 - .03 * max(-s, 0), flz=.09 * max(s, 0), fly=.07 * s, frz=.06 * max(math.sin(2 * pi * b - .7), 0), fry=-.06 * math.sin(2 * pi * b - .7), cx=.08 - .06 * s, nx=-.06 * s, open=.25)


@clip("sleep", 4, energy=.02, tags="sleep night bed tired goodnight dream", kind="mime")
def sleep(b):
    s = math.sin(pi * b / 2); return pose(smile=.35, blinkL=1., blinkR=1., lx=-.14, ly=.42, lz=.42, rx=-.44, ry=.42, rz=.40, cl=.6, ny=.32 + .02 * s, cx=.04 + .02 * s, hz=-.01 + .006 * s, open=.05 + .05 * max(s, 0))


@clip("eat", 2, energy=.25, tags="eat yum food apple banana hungry", kind="mime")
def eat(b):
    u = b % 2; w = ss(0, .6, u) * (1 - ss(1.3, 1.9, u)); chew = abs(math.sin(4 * pi * b)) * (1 - w); return pose(HB, lx=.25 - .27 * w, ly=.55 - .05 * w, lz=-.20 + .62 * w, lcurl=.6, lpalm=-.3, rx=.28, ry=.30, rz=-.60, open=.55 * ss(.35, .6, u) * (1 - ss(.75, .95, u)) + .12 * chew, press=.4 * (1 - w), nx=.06 * w)


@clip("brush", 1, energy=.35, tags="brush teeth wash clean bath morning", kind="mime")
def brush(b):
    q = math.sin(4 * pi * b); return bob(pose(lx=.12 + .10 * q, ly=.50, lz=.42, lcurl=.85, lpalm=-.5, lelb=.6, rx=.30, ry=.15, rz=-.58, wideM=.9, upper=.7, lower=.5, open=.10, ny=.05 * q, smile=.4, browUp=.3), b, .5)


@clip("lullaby", 4, energy=.12, tags="lullaby hush baby cuddle calm softly", kind="gesture")
def lullaby(b):
    """Slow sway with the arms rocking an imaginary baby, eyes half closed."""
    s = math.sin(pi * b / 2); return add(pose(smile=.75, cheek=.4, blinkL=.42, blinkR=.42, browUp=.3, lx=-.10, ly=.52, lz=-.28, rx=-.16, ry=.50, rz=-.38, lelb=.5, relb=.5, lpalm=.7, rpalm=.7, lcurl=.35, rcurl=.35, nx=.12), hx=.035 * s, lean=.05 * s, ny=.13 * s, cy=-.05 * s, frp=.22 * max(s, 0), flp=.22 * max(-s, 0), lz=.05 * s, rz=.05 * s)


@clip("stretch", 4, loop=False, energy=.2, tags="yawn stretch tired awake morning", kind="gesture")
def stretch(b):
    """A big yawn that grows into a stretch up to the sky, then the arms float down."""
    u = min(max(b, 0.), 4.); a = ss(.3, 1.9, u) * (1 - ss(2.7, 3.9, u)); y = ss(.2, .9, u) * (1 - ss(1.9, 2.6, u)); return blend(pose(smile=.6 + .3 * ss(2.4, 3.2, u)), a, lx=.42, ly=.05, lz=.94, rx=.42, ry=.05, rz=.94, lcurl=.7, rcurl=.7, hz=.030, cx=-.12, nx=-.14, lean=.04 * math.sin(u * 2.2), flp=.25, frp=.25, open=.75 * y, funnel=.45 * y, blinkL=y, blinkR=y, browUp=.6)


@clip("skip", 2, energy=.6, travel=.20, tags="skip along merry road path", kind="travel")
def skip(b, h=.10):
    """Step and hop, step and hop: the way happy children cross a meadow."""
    q = b % 1; i = int(math.floor(b)) % 2; u = ss(.25, 1., q); a = math.sin(pi * min(max((q - .25) / .75, 0), 1)); L, R = ("l", "r") if i == 0 else ("r", "l"); ground = .20 * (.5 - q); v = pose(HB, smile=.9, open=.3, z=h * a, sq=-.05 * math.exp(-((q - .12) / .10) ** 2), hz=-.05 * math.exp(-((q - .12) / .10) ** 2), cx=.05, nx=-.05, cz=.16 * math.sin(pi * b), ny=.07 * math.sin(pi * b))
    return put(v, **{f"f{R}z": .17 * a, f"f{R}y": .11 * a - .10 + .20 * u, f"f{R}p": .35 * a, f"f{L}y": ground, f"f{L}p": .55 * a, f"{R}x": .46, f"{R}y": .12 - .47 * a, f"{R}z": -.52, f"{L}x": .46, f"{L}y": .12 + .48 * a, f"{L}z": -.52 + .57 * a, "lcurl": .4, "rcurl": .4})


@clip("swim", 2, energy=.5, tags="swim sea water fish ocean beach wave splash", kind="mime")
def swim(b):
    """Front crawl standing up: one big arm circle after the other."""
    p = pi * b; f = lambda q: dict(y=.62 * math.cos(q) + .12, z=.62 * math.sin(q) + .05); l, r = f(-p), f(-p + pi); s = math.sin(p); return bob(pose(HB, lx=.34, ly=l["y"], lz=l["z"], rx=.34, ry=r["y"], rz=r["z"], lcurl=.08, rcurl=.08, cx=.16, nx=-.12, cz=.26 * math.cos(p), ny=.16 * s, hx=.03 * s, puff=.5 * max(-s, 0), open=.35 * max(s, 0)), b, .6)


@clip("stir", 2, energy=.35, tags="stir mix cook bake cake soup kitchen bowl", kind="mime")
def stir(b):
    """Holds a bowl and stirs round and round, tasting with the eyes."""
    a = pi * b; return bob(pose(HB, lx=-.02, ly=.55, lz=-.42, lpalm=1., lcurl=.45, lelb=.4, rx=-.02 + .16 * math.cos(a), ry=.62 + .12 * math.sin(a), rz=-.12, rcurl=.9, relb=.9, ny=.08 * math.sin(a), nx=.10, gz=-.25, cz=.05 * math.cos(a)), b, .5)


@clip("wash", 1, energy=.3, tags="wash hands soap bubbles clean water", kind="mime")
def wash(b):
    """Rubbing soapy hands together in front of the tummy."""
    s = math.sin(2 * pi * b); return bob(pose(HB, lx=-.10, ly=.56 + .05 * s, lz=-.24 + .03 * s, rx=-.10, ry=.56 - .05 * s, rz=-.24 - .03 * s, lpalm=-.4, rpalm=-.4, lcurl=.3, rcurl=.3, lelb=.5, relb=.5, nx=.10, gz=-.2, ny=.06 * math.sin(pi * b)), b, .5)


@clip("splash", 2, energy=.8, tags="splash puddle rain boots wet")
def splash(b, h=.17):
    """A two-footed jump into a puddle: crouch, fly with the arms wide, land with a splash; the arms float down after the landing."""
    u = b % 2; c = math.exp(-((u - .30) / .20) ** 2); a = math.sin(pi * min(max((u - .5) / .75, 0), 1)); l = 1.35 * ss(1.16, 1.36, u) * math.exp(-max(u - 1.36, 0) * 4.); w = ss(.42, .98, u) * (1 - ss(1.08, 1.86, u)); return add(pose(HB, smile=.95, open=.2 + .55 * a, lx=.62 + .26 * w, ly=.22, lz=-.45 + .78 * w, rx=.62 + .26 * w, ry=.22, rz=-.45 + .78 * w, lspread=.8 * w, rspread=.8 * w), z=h * a, sq=-.07 * (c + l) + .04 * a, hz=-.055 * (c + l), nx=.08 * (c + l) - .08 * a, flx=.05 * a, frx=.05 * a, flp=.35 * a, frp=.35 * a)


@clip("airplane", 4, energy=.5, tags="airplane plane zoom fly sky", kind="mime")
def airplane(b):
    """Arms out like wings, leaning into wide curves."""
    s = math.sin(pi * b / 2); return bob(pose(HB, open=.25, lx=.98, ly=.05, lz=.10 - .42 * s, rx=.98, ry=.05, rz=.10 + .42 * s, lcurl=.02, rcurl=.02, lspread=.3, rspread=.3, lpalm=-.9, rpalm=-.9, lean=.13 * s, hx=.045 * s, ny=.12 * s, cx=.08, nx=-.10, frp=.4 * max(s, 0), flp=.4 * max(-s, 0)), b, .6)


@clip("twinkle", 1, energy=.3, tags="twinkle star stars shine sparkle glitter", kind="gesture")
def twinkle(b):
    """Hands high, fingers opening and closing like little stars."""
    q = .5 + .5 * math.cos(2 * pi * b); return sway(pose(HB, lx=.56, ly=.22, lz=.66 + .04 * q, rx=.56, ry=.22, rz=.66 + .04 * (1 - q), lcurl=.75 * (1 - q), rcurl=.75 * (1 - q), lspread=.9 * q, rspread=.9 * q, nx=-.10, gz=.25, browUp=.6), b, .5)


@clip("boo", 4, energy=.45, tags="peek boo hide peekaboo hiding", kind="gesture")
def boo(b):
    """Hands over the eyes, a tiny peek, then wide open with a laugh."""
    u = b % 4; w = ss(0, .45, u) * (1 - ss(2.15, 2.60, u)); o = ss(2.15, 2.72, u) * (1 - ss(3.6, 4., u)); v = pose(HB, blinkL=w, blinkR=w, cover=w, lspread=.35 * w, rspread=.35 * w, lcurl=.22 - .14 * w, rcurl=.22 - .14 * w); return blend(v, o, lx=.86, ly=.25, lz=.55, rx=.86, ry=.25, rz=.55, open=.8, smile=1., browUp=.9, wide=.3, cx=-.06, **OPEN)


# ---- emotions as whole-body attitudes: apply(name, amount) mixes them over any clip
EMOTIONS = dict(
    happy=dict(smile=1., cheek=.5, browUp=.4, open=.15), joy=dict(smile=1., open=.75, cheek=.7, browUp=.7, cx=-.08, nx=-.08), sad=dict(frown=.8, smile=0., browSad=1., blinkL=.25, blinkR=.25, nx=.20, cx=.12, shrugl=-.2, shrugr=-.2, gz=-.25),
    angry=dict(frown=.6, smile=0., browAngry=1., browDown=.5, press=.5, squint=.35, cx=.08, lcurl=1., rcurl=1.), surprised=dict(open=.65, funnel=.7, smile=0., browUp=1., wide=1., cx=-.10, nx=-.06), scared=dict(open=.25, wideM=.6, smile=0., browSad=1., browUp=.4, wide=.9, shrugl=.9, shrugr=.9, cx=-.06),
    shy=dict(smile=.5, press=.3, nx=.16, ny=.14, gx=-.35, gz=-.1, browSad=.4, cheek=.5, shrugl=.4, shrugr=.4), proud=dict(smile=.8, blinkL=.45, blinkR=.45, browUp=.5, cx=-.12, nx=-.10), curious=dict(browUp=.8, smile=.3, wide=.4, ny=.20, funnel=.15), sleepy=dict(blinkL=.60, blinkR=.60, smile=.25, open=.10, funnel=.2, nx=.10, browUp=.3, browSad=.6),
    silly=dict(tongue=1., open=.35, smile=.9, blinkL=1., browUp=.5, ny=.2), love=dict(smile=.9, cheek=.8, blinkL=.35, blinkR=.35, ny=.12, browSad=.3))


def emote(v, name, w=1.):
    return blend(v, w, **EMOTIONS[name])


for n_ in EMOTIONS:
    CLIPS["feel_" + n_] = Clip("feel_" + n_, (lambda b, n=n_: emote(idle(b), n)), 4, True, .15, 0., n_, "emotion")


def mixer(a, b, w):
    """Blend between two poses."""
    return a + (b - a) * w


FREEZES = dict(disco=pose(lx=1., ly=.25, lz=.72, lpoint=1., rx=.18, ry=.12, rz=-.52, rcurl=.7, hx=-.06, hrz=-.2, cy=.12, nz=.35, ny=.10, open=.45, smile=1., browUp=.7, wide=.3), star=pose(lx=.98, ly=.15, lz=.62, rx=.98, ry=.15, rz=.62, flx=.12, frx=.12, open=.7, smile=1., wide=.4, browUp=.7, **OPEN), flamingo=pose(lx=.95, ly=.1, lz=.42, rx=.95, ry=.1, rz=.42, frz=.18, fry=-.02, frx=-.03, frp=.7, hx=.07, lean=.04, ny=-.12, funnel=.6, browUp=.9, wide=.6),
               muscle=pose(lx=.72, ly=.15, lz=.42, rx=.72, ry=.15, rz=.42, lcurl=1., rcurl=1., cz=.2, ny=.12, smile=1., browUp=.4), robot=pose(lx=.55, ly=.45, lz=.55, rx=.55, ry=.45, rz=-.55, ny=.16, nz=-.2, funnel=.7, open=.2, wide=.7), tilt=pose(lx=1., ly=.1, lz=.15, rx=1., ry=.1, rz=.15, lean=.17, ny=-.2, frz=.11, frx=.12, frp=.3, open=.5, smile=.8, browUp=.9, hx=.03, **OPEN))


@clip("freeze", 8, energy=.4, tags="freeze stop statue", kind="accent")
def freeze(b, name="star"):
    """Holds a funny statue (disco, star, flamingo, muscle, robot, tilt) with only a tiny tremble."""
    return add(FREEZES[name], ny=.006 * math.sin(b * 9))


def names(kind=None): return [k for k, c in CLIPS.items() if kind in (None, c.kind)]


# ---- movements written as JSON files in library/clips
def from_file(path):
    """Reads one movement: key poses at beats, laid over an existing clip. See docs/ANIMATION.md."""
    from .ease import CURVES, Track
    from ..core.library import read
    d = read(path); name = path.stem.lower(); beats = float(d.get("beats", 4)); loop = bool(d.get("loop", True)); base = CLIPS[d.get("based_on", "idle")]; add_ = d.get("mode", "set") == "add"; T = {}
    for k in d["keys"]:
        c = k.get("curve", "smooth"); bad = [q for q in k if q not in IX and q not in ("beat", "curve")] + ([f"curve {c}"] if c not in CURVES else [])
        if bad:
            raise KeyError(f"{path.name}: unknown {', '.join(bad)}. Dials: {', '.join(DIALS)}. Curves: {', '.join(CURVES)}")
        for q, x in k.items():
            if q in IX:
                T.setdefault(q, []).append((float(k["beat"]), float(x), c))
    if loop:                                          # come back to the first pose so the repeat has no jump
        for L in T.values():
            L.sort(); L.append((L[0][0] + beats, L[0][1], L[0][2])); L.insert(0, (L[-2][0] - beats, L[-2][1], L[-2][2]))
    T = {q: Track(L) for q, L in T.items()}

    def fn(b, **k):
        v = base(b); x = b % beats if loop else b
        for q, t in T.items():
            v[IX[q]] = t(x) + (v[IX[q]] if add_ else 0.)
        return v
    fn.__doc__ = d.get("about", ""); CLIPS[name] = Clip(name, fn, beats, loop, float(d.get("energy", .5)), float(d.get("travel", base.travel)), d.get("tags", ""), "file"); return name


def load_files():
    from ..core.library import files
    return [from_file(p) for n, p in files("clips").items() if n not in CLIPS or CLIPS[n].kind == "file"]


load_files()
