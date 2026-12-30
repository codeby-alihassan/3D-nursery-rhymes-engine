"""Timing curves and keyed tracks."""
import math
import numpy as np


def smooth(u): return u * u * (3 - 2 * u)
def ease_in(u): return u * u * u
def ease_out(u): return 1 - (1 - u) ** 3
def back(u, k=1.7): return 1 + (k + 1) * (u - 1) ** 3 + k * (u - 1) ** 2
def pop(u):
    """Soft start, quick rise, small overshoot, settle: a spring out of hiding."""
    x = u * u * (3 - 2 * u); return 1 - math.exp(-5.2 * x) * math.cos(5.0 * x) * (1 - x ** 3)


def bounce(u): return 1 - abs(math.cos(u * math.pi * 2.5)) * (1 - u) ** 2 if u < 1 else 1.
def spring_(u): return 1 - math.exp(-6 * u) * math.cos(9 * u) * (1 - u ** 4)


CURVES = dict(linear=lambda u: u, smooth=smooth, ease_in=ease_in, ease_out=ease_out, back=back, pop=pop, bounce=bounce, spring=spring_, hold=lambda u: 0. if u < 1 else 1.)


class Track:
    """Values keyed over time: Track([(t, value, curve), ...]). The curve shapes the move towards that key."""

    def __init__(self, keys):
        k = sorted([(float(q[0]), np.asarray(q[1], float), q[2] if len(q) > 2 else "smooth") for q in keys], key=lambda q: q[0]); self.t = [q[0] for q in k]; self.v = [q[1] for q in k]; self.c = [q[2] for q in k]

    def __call__(self, t):
        if t <= self.t[0]:
            return self.v[0].copy()
        for i in range(1, len(self.t)):
            if t < self.t[i]:
                u = (t - self.t[i - 1]) / (self.t[i] - self.t[i - 1]); return self.v[i - 1] + (self.v[i] - self.v[i - 1]) * CURVES[self.c[i]](u)
        return self.v[-1].copy()


def window(t, a, b, fade_in=.25, fade_out=.25):
    """1 between a and b with smooth edges that lie inside the interval."""
    return smooth(min(max((t - a) / max(fade_in, 1e-6), 0), 1)) * smooth(min(max((b - t) / max(fade_out, 1e-6), 0), 1)) if a <= t <= b else 0.
