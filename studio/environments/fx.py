"""Weather and celebration effects. Everything is a pure function of time, so any frame can be rendered on its own."""
import numpy as np
from . import kit as K
from ..core.geo import box_geo, mesh, merged, sphere_geo, tube_geo
from ..core.materials import material
from ..core.mathx import pi, smoothstep

COL = ["#ff5a6e", "#ffc53d", "#4fb7f0", "#66c454", "#b07ff0", "#ff8f3a"]


class Points:
    """Instances whose place, turn and size are recomputed every frame."""

    def __init__(self, name, protos, n, seed=0):
        rg = self.rg = np.random.RandomState(seed); self.n = n; self.o = K.scatter(name, protos, np.zeros((n, 3)), pick=rg.randint(0, len(protos), n), scale=0.)

    def put(self, P, rot=None, scale=1.):
        a = self.o.data; a.vertices.foreach_set("co", np.asarray(P, np.float32).ravel()); a.attributes["scl"].data.foreach_set("value", np.broadcast_to(np.asarray(scale, np.float32), self.n).copy())
        if rot is not None:
            a.attributes["rot"].data.foreach_set("vector", np.asarray(rot, np.float32).ravel())
        a.update()


def free(P, rays):
    """How much of each point may be seen, 0 to 1: nothing may drift between the camera and a face. rays: (camera, middle of the face, radius). Points fade as they come close, so nothing pops."""
    k = np.ones(len(P))
    for C, m, r in rays:
        d = m - C; q = P - C; u = q @ d / (d @ d); k *= np.where((u > .01) & (u < 1.), smoothstep(0., .16, np.linalg.norm(q - u[:, None] * d, axis=1) - u * r - .02), 1.)
    return k


WEATHER = ("rain", "snow", "leaves", "petals", "fireflies"); BURSTS = ("confetti", "stars", "hearts", "notes", "bubbles", "splash")


def weather(s, kind="rain", amount=1., box=(-7, 7, -4, 14), top=6.5, seed=0):
    """rain, snow, petals, leaves or fireflies over a set."""
    rg = np.random.RandomState(seed); n = int(dict(rain=1500, snow=1100, petals=170, leaves=130, fireflies=80)[kind] * amount); ell = lambda r, c, m="matte": mesh("p", sphere_geo(10)[0] * r, sphere_geo(10)[1], c, material(m)); v = dict(rain=7.5, snow=.75, petals=.55, leaves=.8, fireflies=0.)[kind]
    if kind == "rain":
        P = [merged("p", [(*tube_geo([(0, 0, 0), (0, 0, .20)], [.0035, .001], 5), "#dff1ff")], material("glow", power=.35))]
    elif kind == "snow":
        P = [ell((.022, .022, .022), "#ffffff", "cloud"), ell((.014, .014, .014), "#ffffff", "cloud")]
    elif kind == "fireflies":
        P = [ell((.022, .022, .022), "#fff2a0", "glow")]
    else:
        P = [ell((.042, .031, .004), c, "paper") for c in (("#ffc3da", "#ffe3ee") if kind == "petals" else ("#ff9f43", "#e8632a", "#ffd257"))]
    pt = Points(kind, P, n, seed); x0 = np.stack([rg.uniform(box[0], box[1], n), rg.uniform(box[2], box[3], n), rg.uniform(0, top, n)], 1); ph = rg.rand(n) * 6.28; sp = rg.uniform(.8, 1.2, n); sz = rg.uniform(.7, 1.3, n)

    def tick(t, b):
        p = x0.copy(); p[:, 2] = (x0[:, 2] - v * sp * t) % top; w = dict(rain=0., snow=.16, petals=.35, leaves=.40, fireflies=.5)[kind]; p[:, 0] += w * np.sin(t * 1.1 * sp + ph); p[:, 1] += w * .6 * np.cos(t * .9 * sp + ph)
        if kind == "fireflies":
            p[:, 2] = .3 + .35 * x0[:, 2] + .25 * np.sin(t * .8 * sp + ph)
        p[:, 2] += s.ground(p[:, 0], p[:, 1]); r = np.stack([ph + t * 2.2 * sp, ph * 2 + t * 1.5, ph], 1) if kind in ("petals", "leaves") else np.zeros((n, 3)); pt.put(p, r, sz * free(p, getattr(s, "veil", ())) * (np.clip(.55 + .6 * np.sin(t * 3 * sp + ph), .05, 1) if kind == "fireflies" else 1.))
    s.ticks.append(tick); return pt


def shapes(kind):
    if kind == "confetti":
        return [mesh("c", *box_geo((0, 0, 0), (.084, .054, .003), .001, 1), c, material("paper")) for c in COL]
    if kind == "stars":
        return [K.star(.055, c, .8) for c in ("#ffe066", "#fff3b0", "#ffc53d")]
    if kind == "hearts":
        a = np.linspace(0, 2 * pi, 28, endpoint=False); x, z = np.sin(a) ** 3, (13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)) / 16; V = np.concatenate([np.stack([x, 0 * x, z], 1) * .055, [(0, -.022, .006), (0, .022, .006)]]); i = np.arange(28); F = np.concatenate([np.stack([i, (i + 1) % 28, 0 * i + 28], 1)[:, ::-1], np.stack([i, (i + 1) % 28, 0 * i + 29], 1)]); return [mesh("h", V, F, c, material("gloss")) for c in ("#ff5a7e", "#ff8fb0")]
    if kind == "notes":
        return [merged("n", [(sphere_geo(14)[0] * (.030, .012, .022) + (0, 0, 0), sphere_geo(14)[1], c), (*tube_geo([(.026, 0, .006), (.026, 0, .13)], [.0055] * 2, 8), c), (*tube_geo([(.026, 0, .13), (.055, 0, .10), (.052, 0, .07)], [.007, .008, .003], 8), c)], material("gloss")) for c in COL[:4]]
    if kind == "bubbles":
        return [mesh("b", *sphere_geo(20, .07), c, material("bubble")) for c in ("#bfe9ff", "#ffd0ee", "#fff2b8")]
    if kind == "splash":
        return [mesh("d", sphere_geo(12)[0] * r, sphere_geo(12)[1], c, material("drop")) for r, c in (((.016, .016, .026), "#d3efff"), ((.010, .010, .014), "#f4fbff"), ((.022, .022, .032), "#b4e2fb"))]
    raise KeyError(kind)


def burst(s, kind, beat, at, clock, n=90, speed=3.2, life=2.4, spread=1., up=1., size=1., seed=0):
    """A one-off celebration at a beat: confetti, stars, hearts, notes or bubbles flying out from a point; splash throws up a crown of water where a foot lands."""
    if kind == "splash":
        return splash(s, beat, at, clock, int(n * 1.6), speed * .82, size, seed)
    rg = np.random.RandomState(seed + int(beat * 10)); pt = Points(f"{kind}{beat}", shapes(kind), n, seed); a = rg.rand(n) * 2 * pi; e = rg.uniform(.35, 1.35, n); v = np.stack([np.cos(a) * np.cos(e) * spread, np.sin(a) * np.cos(e) * spread * .6, np.sin(e) * up], 1) * (speed * rg.uniform(.55, 1.1, n))[:, None]; w = rg.normal(0, 5, (n, 3)); t0 = float(clock.time(beat)); g, drag = (1.3, 1.5) if kind in ("confetti", "stars") else (-.25, 1.8); at = np.asarray(at, float)

    def tick(t, b):
        q = t - t0
        if q < 0 or q > life:
            pt.put(np.tile(at, (n, 1)), None, 0.); return
        p = at + v * ((1 - np.exp(-drag * q)) / drag) - np.array([0, 0, g]) * (q - (1 - np.exp(-drag * q)) / drag); p[:, 2] = np.maximum(p[:, 2], s.ground(p[:, 0], p[:, 1]) + .01); pt.put(p, w * q * (1 if kind in ("confetti",) else .12), size * smoothstep(0, .12, q) * smoothstep(life, life * .7, q) * free(p, getattr(s, "veil", ())))
    s.ticks.append(tick); return pt


def splash(s, beat, at, clock, n=150, speed=2.6, size=1., seed=0, life=1.25):
    """A crown of drops that rises, falls under gravity, and two rings running outwards on the water."""
    rg = np.random.RandomState(seed + int(beat * 10)); pt = Points(f"splash{beat}", shapes("splash"), n, seed); a = rg.rand(n) * 2 * pi; e = np.where(rg.rand(n) < .75, rg.uniform(.75, 1.15, n), rg.uniform(1.2, 1.5, n)); v = np.stack([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)], 1) * (speed * rg.uniform(.45, 1.1, n))[:, None]; r0 = np.stack([np.cos(a), np.sin(a), 0 * a], 1) * rg.uniform(.06, .16, n)[:, None]; big = rg.uniform(.5, 1.35, n) * size; t0 = float(clock.time(beat)); at = np.asarray(at, float); z0 = float(np.asarray(s.ground(np.array([at[0]]), np.array([at[1]])))[0]) + .012
    u = np.linspace(0, 2 * pi, 49); rings = [mesh("ripple", *tube_geo(np.stack([np.cos(u), np.sin(u) * .8, 0 * u], 1), np.tile([.030, .006], (49, 1)), 8, up=(0, 0, 1)), "#dff3ff", material("drop")) for _ in range(2)]; from ..core.geo import set_matrix; from ..core.mathx import S, T

    def tick(t, b):
        q = t - t0; on = 0 <= q <= life
        for k, o in enumerate(rings):
            w = q - .12 * k; set_matrix(o, T(at[0], at[1], z0) @ (S(.10 + .75 * (1 - np.exp(-2.2 * w)), .10 + .75 * (1 - np.exp(-2.2 * w)), max(1 - w / life, .02)) if on and w > 0 else S(1e-5)))
        if not on:
            pt.put(np.tile(at, (n, 1)), None, 0.); return
        p = at + r0 + v * q - np.array([0, 0, 4.4]) * q * q; low = p[:, 2] < z0; p[:, 2] = np.maximum(p[:, 2], z0); pt.put(p, None, big * smoothstep(-.01, .05, q) * np.where(low, 0., 1.))
    s.ticks.append(tick); return pt
