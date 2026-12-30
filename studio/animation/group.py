"""Group choreography: formations and ways of sharing one routine between several performers."""
import math
import numpy as np
from .performance import Performance


def formation(kind, n, spacing=1.05, centre=(0., 0.), depth=.55):
    """Places for n performers: line, vee, arc, circle, pairs, stagger."""
    i = np.arange(n) - (n - 1) / 2
    if kind == "line":
        p = [(q * spacing, 0) for q in i]
    elif kind == "vee":
        p = [(q * spacing, abs(q) * depth) for q in i]
    elif kind == "arc":
        r = spacing * n / 2.2 + .6; a = i * spacing / r; p = [(r * math.sin(q), r * (1 - math.cos(q))) for q in a]
    elif kind == "circle":
        r = max(spacing * n / (2 * math.pi), .75); p = [(r * math.sin(k * 2 * math.pi / n), -r * math.cos(k * 2 * math.pi / n)) for k in range(n)]
    elif kind == "stagger":
        p = [(q * spacing * .8, (k % 2) * depth * 1.3) for k, q in enumerate(i)]
    elif kind == "pairs":
        p = [((k // 2 - (n // 2 - 1) / 2) * spacing * 2.1 + (-.32 if k % 2 == 0 else .32) * spacing, 0) for k in range(n)]
    else:
        raise ValueError(kind)
    return [(x + centre[0], y + centre[1]) for x, y in p]


def choreograph(names, routine, clock, form="line", style="unison", fps=30, spacing=1.05, centre=(0., 0.), delay=1., seed=0):
    """One routine for a group. routine: [(clip, start, end, params)]. style: unison, mirror (neighbours mirrored),
    canon (each starts delay beats later), call (first performer leads, the others answer in the gaps)."""
    out = {}
    for k, (n, (x, y)) in enumerate(zip(names, formation(form, len(names), spacing, centre))):
        p = Performance(n, clock, fps, seed + k); p.at(-1e3, x, y, 0.)
        for j, (clip, a, b, prm) in enumerate(routine):
            prm = dict(prm)
            if style == "call" and (j % 2 == 0) != (k == 0):
                p.play("listen" if j % 2 == 0 else "clap", a, b); continue
            d = delay * k if style == "canon" else 0.; p.play(clip, a + d, b + d, mirror=(k % 2 == 1) if style == "mirror" else prm.pop("mirror", False), **prm)
        out[n] = p
    return out
