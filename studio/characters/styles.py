"""Hairstyles and head accessories that any human character can wear, chosen by name in the character sheet.

A sheet says  hair={"style": "bob", "color": "#2e1610", "tip": "#7a4229"}  plus the options of that style, and
wear=[{"item": "glasses", "color": "#e2342c"}]  for accessories. New styles: write a function, add it to STYLES."""
import numpy as np
from mathutils import Matrix
from ..core.geo import grid_faces, merged, mesh, rings_along, sphere_geo, subdiv, tube_geo
from ..core.materials import material
from ..core.mathx import T, apply, frame, mix, smoothstep, unit
from . import hair as Hr
from .toon import direction

LINES = dict(                                   # lower edge of the hair: azimuth -> elevation (radians)
    soft=([0, .6, 1.05, 1.35, 1.6, 1.9, 2.4, 3.15], [.66, .60, .40, .20, .16, -.12, -.42, -.52]),
    short=([0, .5, .9, 1.25, 1.45, 1.62, 1.95, 2.5, 3.15], [.62, .60, .46, .20, .02, .16, -.02, -.40, -.50]),
    high=([0, .5, .9, 1.25, 1.5, 1.8, 2.4, 3.15], [.74, .70, .56, .30, .20, .06, -.26, -.40]))


class Kit:
    """What every style needs: points on the head, the hairline, a groom in the character's hair colours."""

    def __init__(self, ch, line, color="#3a2114", tip=None, cap=None, seed=4):
        self.ch, self.H, self.O, self.color = ch, ch.H, ch.H.head_origin, color; self.tip = tip or color; self.capcol = cap or color; self.seed = seed; self.line = lambda a: np.interp(np.abs(a), *LINES[line]); self.r = float(np.linalg.norm(self.at(np.pi / 2, 0, 0) - self.O))

    def at(self, a, e, off=0.): return self.H.surface(np.array([a]), np.array([e]), off)[0] + self.O

    def groom(self, name, seed=0, **kw): return Hr.Groom(f"{self.ch.name}_{name}", self.color, self.tip, seed=self.seed + seed, **kw)

    def arc(self, a, b, off, n=7):
        """Points over the head from direction a to b (azimuth, elevation) with the offsets off."""
        da, db = direction(*a), direction(*b); t = np.linspace(0, 1, n)[:, None]; d = unit(da * (1 - t) + db * t); return self.H.surface(np.arctan2(d[:, 0], -d[:, 1]), np.arcsin(d[:, 2]), np.interp(t[:, 0], np.linspace(0, 1, len(off)), off)) + self.O

    def cap(self, off=.006):
        c = Hr.cap(self.H, self.ch.name + "_cap", self.capcol, self.line, off); c.data.transform(Matrix.Translation(self.O.tolist())); return c

    def hide_ears(self):
        for s in "LR":
            self.ch.objects["ear" + s].hide_render = self.ch.objects["ear" + s].hide_viewport = True


def _ball(n):
    """n evenly spread directions."""
    i = np.arange(n) + .5; z = 1 - 2 * i / n; a = i * np.pi * (1 + 5 ** .5); r = np.sqrt(1 - z * z); return np.stack([r * np.cos(a), r * np.sin(a), z], 1)


def _curl(g, p, nrm, r, turns=1.35, rise=.030, thick=.019, phase=0., sg=1):
    """One soft ringlet standing on the head: a small spiral around the direction nrm."""
    M = frame((0, 0, 0), nrm)[:3, :3]; t = np.linspace(0, 1, 9); a = phase + sg * t * turns * 2 * np.pi; q = np.stack([np.cos(a) * r * (1 - .55 * t), np.sin(a) * r * (1 - .55 * t), rise * (.2 + .8 * t)], 1)
    g.clump(p + q @ M.T, thick, flat=.92, up=tuple(nrm), root=.85, mid=.45, tip=.45, frizz=.0014, stray=.10)


def _fringe(k, g, w=.95, end=.40, rows=2, part=0., r=.040, sweep=0., top=(1.30, .030)):
    """Fringe that hugs the forehead. part: where the hair starts (azimuth); sweep: how far the tips move sideways."""
    for row in range(rows):
        n = 13 - 2 * row
        for i, q in enumerate(np.linspace(-1, 1, n)):
            q = q + (.05 if row else 0); az = q * w * (1 - .14 * row); e1 = end + .17 * abs(q) ** 2.4 - .030 * (i % 2) + .02 * row; li = .004 + .007 * row
            g.clump([k.at(part + (az - part) * .18, top[0] - .06 * row, top[1]), k.at(part + (az - part) * .55, 1.02, .034 + li), k.at(az * .92 + sweep * .4, .74, .028 + li), k.at(az + sweep * .8, e1 + .10, .019 + li * .7), k.at(az + sweep, e1, .007 + li * .4)], r, flat=.34, up=(1, 0, 0), root=.55, mid=.45, tip=.07, frizz=.0010)


def _crown(k, g, off=.034, n=15, e=.92, r=.050):
    """Locks fanning out from the whorl on top of the head, so the crown is round and closed."""
    for i in range(n):
        a = (i + .5) * 2 * np.pi / n - np.pi; b = a + np.pi * .8; g.clump(k.arc((b, 1.50), (a, e), [off - .040, off - .024, off - .010, off - .012]), r, flat=.26, up=(0, 0, 1), root=.60, mid=.6, tip=.30, frizz=.0012)


def _curtain(k, g, part=.3, n=8, r=.042):
    """Front hair falling to both sides of a parting, leaving the forehead free."""
    for sg in (1, -1):
        for i, q in enumerate(np.linspace(0, 1, n)):
            a = (part, .80 + .46 * q); b = (sg * (1.02 + .10 * q), .26 - .10 * q); g.clump(k.arc(a, b, [.008, .034 + .012 * q, .042, .036]), r, flat=.42, up=(0, 0, 1), root=.55, mid=.5, tip=.40, frizz=.0012)


def bob(ch, strands, length=-.56, fringe=True, wave=0., part=.0, back=.0, line="soft", **col):
    """Chin-length hair falling round the face, tips curling inwards. back: extra length behind (metres)."""
    k = Kit(ch, line, **col); g = k.groom("hair"); k.hide_ears(); q = Hr.Groom(ch.name + "_ends", k.color, k.tip, seed=9)
    for sg in (1, -1):
        for layer in (0, 1):
            for i, a in enumerate(np.linspace(1.00 if fringe else .74, 3.10, 15 - layer)):
                a = a + .07 * layer; tuck = smoothstep(1.9, 1.1, a); e = length + .05 * (i % 2) + .10 * layer; lift = .030 + .012 * layer; low = k.at(sg * a, -.28, lift + .030); dz = k.at(sg * a, e, 0)[2] - low[2] - back * (1 - tuck); inn = unit(np.array([k.O[0] - low[0], k.O[1] - low[1], 0]))
                w = wave * np.sin(i * 1.7 + layer); P = [k.at(part + (sg * a - part) * .45 if a < 1.6 else sg * (a - .10), 1.36, .030), k.at(sg * a * (.92 if a < 1.8 else 1), .84, lift + .006), k.at(sg * a, .22, lift + .016), k.at(sg * a, -.08, lift + .026), low + [w, 0, 0], low + [w * -.6, 0, dz * .72] + inn * .012, low + [0, 0, dz] + inn * (.060 + .02 * layer)]
                g.clump(P, .046, flat=.42, up=(0, -1, 0) if a < 2.3 else (1, 0, 0), root=.62, mid=.5, tip=.12, frizz=.0014, steps=18)
    _crown(k, g)
    if fringe:
        _fringe(k, g, part=part)
    else:
        _curtain(k, g, part)
    return [("head", [k.cap()] + g.build(strands=strands, coll=ch.coll))]


def curls(ch, strands, volume=1., count=190, size=1.16, line="short", **col):
    """Round head of soft ringlets."""
    k = Kit(ch, line, **col); g = k.groom("hair", density=.8); D = _ball(int(count * 1.75)); az, el = np.arctan2(D[:, 0], -D[:, 1]), np.arcsin(D[:, 2]); rg = np.random.RandomState(8)
    for i in np.flatnonzero(el > k.line(az) - .05):
        e = max(el[i], k.line(az[i]) + .03); top = smoothstep(-.2, .9, el[i]); p = k.at(az[i], e, .004 + .030 * volume * top + .012 * rg.rand()); _curl(g, p, D[i], .030 * size * (.9 + .25 * rg.rand()), phase=rg.rand() * 6.3, sg=1 if rg.rand() > .5 else -1, thick=.0205 * size, rise=.026 + .022 * volume)
    return [("head", [k.cap(.024)] + g.build(strands=strands, coll=ch.coll))]


def _pulled(k, g, tie, rows=22, line_n=15, r=.034):
    """Hair combed from the parting and the hairline to one tie point on each side."""
    for sg in (1, -1):
        t = (sg * tie[0], tie[1])
        for e in np.linspace(.70, 3.50, rows):
            a = (sg * .03, e) if e < np.pi / 2 else (sg * (np.pi - .03), np.pi - e); g.clump(k.arc(a, t, [.010, .026, .034, .024]), r, flat=.40, up=(0, 0, 1), root=.9, mid=.3, tip=.42, frizz=.0014)
        for a in np.linspace(.12, 3.08, line_n):
            g.clump(k.arc((sg * a, k.line(a) - .012), t, [-.012, .016, .024, .024]), r * .88, flat=.40, up=(0, 0, 1), root=.34, mid=.4, tip=.45, frizz=.0014)


def _ring(name, ch, p, axis, r, th, col, kind="cloth"):
    """Hair tie: a soft ring round the point p."""
    a = np.linspace(0, 2 * np.pi, 41); q = np.stack([np.cos(a) * r, np.sin(a) * r, 0 * a], 1)
    V = rings_along(apply(frame(p, axis), q), th * (1 + .10 * np.cos(a * 8)), 10)[0]; return merged(f"{ch.name}_{name}", [(V, grid_faces(41, 10), col)], material(kind), coll=ch.coll)


def puffs(ch, strands, tie=(1.36, .74), size=.112, ties="#ffcf2e", line="high", **col):
    """Two round curly puffs, high on the head."""
    k = Kit(ch, line, **col); g = k.groom("hair"); _pulled(k, g, tie); out = [("head", [k.cap()] + g.build(strands=strands, coll=ch.coll))]; rg = np.random.RandomState(3)
    for s, sg in (("L", 1), ("R", -1)):
        p, n = k.at(sg * tie[0], tie[1], .02), direction(sg * tie[0], tie[1]); c = p + n * size * 1.02; q = k.groom("puff" + s, 7 + sg, density=.8); D = _ball(74)
        for d in D:
            if d @ -n < .86:
                _curl(q, c + d * size * .80, d, .029, phase=rg.rand() * 6.3, sg=1 if rg.rand() > .5 else -1, thick=.020, rise=.034)
        v, f = sphere_geo(24); core = merged(f"{ch.name}_puffcore{s}", [(c + v * size * .86, f, k.capcol)], material("hairmesh"), coll=ch.coll); out.append((f"pigtail.{s}", [core, _ring("tie" + s, ch, p + n * .016, n, .052, .017, ties)] + q.build(strands=strands, coll=ch.coll)))
    return out


def _tie_bones(tie, down=.10):
    def hook(H, J):
        out = {}
        for s, sg in (("L", 1), ("R", -1)):
            p = H.surface(np.array([sg * tie[0]]), np.array([tie[1]]), .03)[0] + H.head_origin; out[f"pigtail.{s}"] = ("head", p, p + np.array([sg * .06, 0, -down]))
        return out
    return hook


def _bun_bone(az, el):
    def hook(H, J):
        p = H.surface(np.array([az]), np.array([el]), .0)[0] + H.head_origin; return {"bun": ("head", p, p + direction(az, el) * .12)}
    return hook


def bun(ch, strands, at=(np.pi, 1.22), size=.095, fringe=True, tie="#ff6f91", line="soft", **col):
    """Hair combed up into one round bun."""
    k = Kit(ch, line, **col); g = k.groom("hair"); n = direction(*at); p = k.at(*at, .02)
    for sg in (1, -1):
        for a in np.linspace(.10, 3.10, 26):
            g.clump(k.arc((sg * a, k.line(a) - .012), at, [-.012, .018, .034, .030]), .040, flat=.40, up=(0, 0, 1), root=.34, mid=.4, tip=.42, frizz=.0014)
    if fringe:
        _fringe(k, g, w=.90, end=.42)
    c = p + n * size * .80; q = k.groom("bun", 5); B = frame(c, n)[:3, :3]; u, w = B[:, 0], B[:, 1]
    for j in range(16):                                                # strands wound round the ball
        a = j * 2 * np.pi / 16; t = np.linspace(-1.05, 1.15, 9); R = np.sqrt(np.clip(1 - (t * .80) ** 2, .05, 1)); ph = a + t * 1.25; q.clump([c + (u * np.cos(h) + w * np.sin(h)) * size * r + n * size * z * .72 for h, r, z in zip(ph, R, t)], .030, flat=.60, up=tuple(n), root=.7, mid=.5, tip=.5, frizz=.0016)
    v, f = sphere_geo(24); core = merged(f"{ch.name}_buncore", [(c + v * size * .92, f, k.capcol)], material("hairmesh"), coll=ch.coll); return [("head", [k.cap()] + g.build(strands=strands, coll=ch.coll)), ("bun", [core, _ring("tie", ch, p + n * .012, n, size * .66, .016, tie)] + q.build(strands=strands, coll=ch.coll))]


def braids(ch, strands, tie=(1.86, -.16), length=.34, ties="#ff5a3c", fringe=False, line="soft", **col):
    """Centre parting and two plaits over the shoulders."""
    k = Kit(ch, line, **col); g = k.groom("hair"); _pulled(k, g, tie, rows=26, line_n=16, r=.037)
    if fringe:
        _fringe(k, g, w=.85)
    out = [("head", [k.cap()] + g.build(strands=strands, coll=ch.coll))]
    for s, sg in (("L", 1), ("R", -1)):
        p = k.at(sg * tie[0], tie[1], .026); q = k.groom("braid" + s, 7 + sg); t = np.linspace(0, 1, 34); path = p + np.stack([sg * (.030 * np.sin(t * np.pi * .6) - .020 * t), -.070 * t, -length * t], 1); wv = length / .105
        for j in range(3):
            ph = 2 * np.pi * (t * wv + j / 3); amp = .024 * (1 - .30 * t); q.clump(path + np.stack([amp * np.sin(ph), -.55 * amp * np.sin(2 * ph), 0 * t], 1), .0225, flat=.85, up=(0, 1, 0), root=.95, mid=.3, tip=.70, steps=44, frizz=.0009, stray=.03)
        e = path[-1]
        for j in range(6):
            a = j * np.pi / 3; q.clump([e + [0, 0, .010], e + [np.cos(a) * .014, np.sin(a) * .014, -.030], e + [np.cos(a) * .010, np.sin(a) * .010, -.082]], .018, flat=.9, up=(0, 1, 0), root=.6, mid=.45, tip=.10)
        out.append((f"pigtail.{s}", [_ring("tie" + s, ch, e + [0, 0, -.004], (0, 0, 1), .021, .0085, ties)] + q.build(strands=strands, coll=ch.coll)))
    return out


def side_part(ch, strands, part=.42, volume=1., line="short", **col):
    """Neat short hair combed over from a side parting."""
    k = Kit(ch, line, **col); g = k.groom("hair")
    for sg in (1, -1):
        for layer, (top, off, r) in enumerate(((1.10, .010, .038), (.86, .018, .038))):
            for i, a in enumerate(np.linspace(1.02, 3.10, 17) + layer * .06):
                e1 = k.line(min(a, np.pi)) - .020 - .026 * (i % 2) + .10 * layer; g.clump([k.at(sg * (a - .16 * (a < 2)), top, off), k.at(sg * (a - .04), mix(top, e1, .42), off + .020), k.at(sg * a, mix(top, e1, .76), off + .015), k.at(sg * (a + .05), e1, .005 + off * .3)], r, flat=.40, up=(0, -1, 0) if a < 2.3 else (1, 0, 0), root=.75, mid=.45, tip=.05, frizz=.0012)
    for row, e in enumerate(np.linspace(.70, 2.35, 10)):                # combed over the top, front to back
        el, az = (e, part) if e < np.pi / 2 else (np.pi - e, np.pi - part); h = .050 * volume * smoothstep(2.4, .9, e); start = (az, el); end = (-1.12 - .06 * row, .60 - .035 * row); g.clump(k.arc(start, end, [.012, .034 + h, .040 + h, .030, .010], n=8), .050, flat=.46, up=(0, -1, .3), root=.62, mid=.45, tip=.10, frizz=.0014)
    for i, a in enumerate(np.linspace(-.02, 1., 8)):                    # the sweep over the brow
        g.clump([k.at(part - .05 * i / 7, .78 + .05 * a, .010), k.at(part - .30 - .20 * a, .84 + .06 * a, .046 * volume + .012), k.at(-.30 - .36 * a, .70 + .10 * a, .044 * volume + .010), k.at(-.72 - .30 * a, .50 + .10 * a, .016)], .044, flat=.44, up=(0, -1, 0), root=.6, mid=.45, tip=.07, frizz=.0012)
    for row, e in enumerate(np.linspace(.86, 2.42, 11)):                # from the parting down the short side, so the crown is never bare
        el, az = (e, part) if e < np.pi / 2 else (np.pi - e, np.pi - part); g.clump(k.arc((az - .05, el), (np.interp(e, [.86, 2.42], [.86, 2.40]), .92 - .03 * (row % 2)), [.004, .012, .015, .010, -.006], n=7), .046, flat=.34, up=(0, -1, .3), root=.62, mid=.45, tip=.12, frizz=.0012)
    for i, a in enumerate(np.linspace(.45, 1.10, 5)):                   # the short side of the parting
        g.clump([k.at(part + .02, .82 + .08 * i, .010), k.at(mix(part, a, .6), .72, .026), k.at(a, k.line(a) + .06, .010)], .036, flat=.42, up=(0, -1, 0), root=.7, mid=.4, tip=.08)
    return [("head", [k.cap()] + g.build(strands=strands, coll=ch.coll))]


def bowl(ch, strands, end=.36, **col):
    """Straight hair falling evenly all round, with a soft full fringe."""
    k = Kit(ch, "short", **col); g = k.groom("hair")
    for sg in (1, -1):
        for layer in (0, 1):
            for i, a in enumerate(np.linspace(1.02, 3.10, 18) + .06 * layer):
                e1 = np.interp(a, [.9, 1.25, 1.5, 1.8, 2.4, 3.15], [end + .05, .16, .10, .06, -.20, -.30]) - .024 * (i % 2) + .09 * layer; g.clump([k.at(sg * (a - .10), 1.38, .030), k.at(sg * a, .92, .036 + .010 * layer), k.at(sg * a, mix(.84, e1, .55), .038 + .010 * layer), k.at(sg * a, e1, .020 + .006 * layer)], .043, flat=.40, up=(0, -1, 0) if a < 2.3 else (1, 0, 0), root=.6, mid=.55, tip=.10, frizz=.0010)
    _crown(k, g); _fringe(k, g, end=end); return [("head", [k.cap()] + g.build(strands=strands, coll=ch.coll))]


def fringe_only(ch, strands, end=.44, **col):
    """Just the front hair, for characters wearing a hood or a hat."""
    k = Kit(ch, "short", **col); g = k.groom("hair")
    for i, q in enumerate(np.linspace(-1, 1, 9)):
        g.clump([k.at(q * .30, .74, -.030), k.at(q * .42, .63, -.022), k.at(q * .52 + .05, end + .07, .006), k.at(q * .56 + .10, end - .02 * (i % 2) + .10 * q * q, .005)], .030, flat=.36, up=(1, 0, 0), root=.6, mid=.45, tip=.08, frizz=.0010)
    return [("head", g.build(strands=strands, coll=ch.coll))]


def thinning(ch, strands, **col):
    """Grandfather hair: a soft wreath at the sides and back."""
    k = Kit(ch, "short", **col); g = k.groom("hair")
    for sg in (1, -1):
        for layer in (0, 1):
            for i, a in enumerate(np.linspace(1.22, 3.10, 15) + .06 * layer):
                e1 = k.line(min(a, np.pi)) - .03 * (i % 2) + .09 * layer; top = np.interp(a, [1.2, 1.7, 3.1], [.34, .50, .56]) + .08 * layer; g.clump([k.at(sg * a, top, -.004), k.at(sg * a, mix(top, e1, .45), .018 + .010 * layer), k.at(sg * (a + .03), mix(top, e1, .75), .020 + .008 * layer), k.at(sg * (a + .08), e1, .008)], .036, flat=.50, up=(0, -1, 0) if a < 2.3 else (1, 0, 0), root=.40, mid=.5, tip=.12, frizz=.0030)
    return [("head", g.build(strands=strands, coll=ch.coll))]


STYLES = dict(bob=(bob, None), curls=(curls, None), puffs=(puffs, lambda o: _tie_bones(o.get("tie", (1.36, .74)))), bun=(bun, lambda o: _bun_bone(*o.get("at", (np.pi, 1.22)))), braids=(braids, lambda o: _tie_bones(o.get("tie", (1.86, -.16)), .2)), side_part=(side_part, None), bowl=(bowl, None), thinning=(thinning, None), fringe=(fringe_only, None))


# ---- things worn on the head
def glasses(ch, color="#3a4a63", size=1., th=.0085, **_):
    """Round glasses in front of the eyes."""
    H = ch.H; O = H.head_origin; parts = []; a = np.linspace(0, 2 * np.pi, 49); C = []
    for s, sg in (("L", 1), ("R", -1)):
        E = H.eyeball[s]; c = E["c"] + O; rx, rz = E["r"][0] * 1.16 * size, E["r"][2] * 1.02 * size; n = unit(np.array([sg * .22, -1, .0])); u = np.array([-n[1], n[0], 0]); f = c + n * (E["r"][1] + .030); C.append((f, u, rx)); P = f + np.cos(a)[:, None] * u * rx + np.sin(a)[:, None] * np.array([0, 0, 1.]) * rz; parts.append((rings_along(P, np.full(49, th), 10)[0], grid_faces(49, 10), color))
        e = f + u * rx * sg; ear = H.surface(np.array([sg * 1.42]), np.array([.10]), .012)[0] + O; mid = H.surface(np.array([sg * 1.02]), np.array([.05]), .022)[0] + O; V, F = tube_geo(np.array([e, (e + mid) / 2 + [sg * .012, 0, 0], mid, ear]), np.full(4, th * .8), 8); parts.append((V, F, color))
    a_, b_ = C[0][0] - C[0][1] * C[0][2], C[1][0] + C[1][1] * C[1][2]; m = (a_ + b_) / 2 + [0, -.010, .016]; V, F = tube_geo(np.array([a_, m, b_]), np.full(3, th * .9), 10); parts.append((V, F, color)); return [("head", [merged(ch.name + "_glasses", parts, material("plastic"), coll=ch.coll)])]


def headband(ch, color="#ff6f91", el=1.02, width=.020, bow=None, off=.052, **_):
    """Band over the head from ear to ear, with an optional bow colour."""
    H = ch.H; O = H.head_origin; t = np.linspace(0, np.pi, 41); y = np.cos(el) * .9; d = unit(np.stack([np.cos(t), np.full(41, -y * .30) * np.sin(t), np.sin(t) * 1.], 1)); P = H.surface(np.arctan2(d[:, 0], -d[:, 1]), np.arcsin(np.clip(d[:, 2], -1, 1)), off) + O; V, F = tube_geo(P, np.stack([np.full(41, width), np.full(41, .007)], 1), 12, up=(0, 1, 0)); parts = [(V, F, color)]
    if bow:
        p = H.surface(np.array([.62]), np.array([.98]), off + .010)[0] + O; parts += bow_geo(p, unit(p - O), bow)
    return [("head", [merged(ch.name + "_headband", parts, material("cloth"), coll=ch.coll)])]


def bow_geo(p, n, color, size=1.):
    """Ribbon bow lying on a surface with normal n."""
    out = []; up = unit(np.array([0, 0, 1.]) - n * n[2]); side = np.cross(up, n); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = side, up, n, p
    for q in (1, -1):
        v, f = sphere_geo(24); x = (v[:, 0] * q + 1) / 2; w = np.stack([q * (x * .085 + .008), v[:, 1] * .046 * (.30 + .85 * x ** .8), v[:, 2] * .020 * (.7 + .5 * x) + .008], 1); out.append((apply(M, w * size), f, color))
    v, f = sphere_geo(16); out.append((apply(M, (v * [.019, .021, .019] + [0, 0, .014]) * size), f, color)); return out


def clip(ch, color="#ffcf2e", az=-.74, el=.62, off=.040, shape="flower", size=1., **_):
    """Small hair clip: flower, star or bow."""
    H = ch.H; O = H.head_origin; p = H.surface(np.array([az]), np.array([el]), off)[0] + O; n = unit(p - O); up = unit(np.array([0, 0, 1.]) - n * n[2]); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = np.cross(up, n), up, n, p; parts = []
    if shape == "bow":
        parts = bow_geo(p, n, color, size * .8)
    else:
        for i in range(5):
            a = i * 2 * np.pi / 5 + np.pi / 2; v, f = sphere_geo(16); parts.append((apply(M, (v * [.019, .019, .009] + [np.cos(a) * .024, np.sin(a) * .024, 0]) * size), f, color))
        v, f = sphere_geo(16); parts.append((apply(M, (v * [.015, .015, .012] + [0, 0, .006]) * size), f, "#ffffff" if color.lower() != "#ffffff" else "#ffb300"))
    return [("head", [merged(f"{ch.name}_clip{len(ch.objects)}", parts, material("plastic"), coll=ch.coll)])]


def _hood(ch, name, color, edge, off, face_el=.62, side=1.04, mat="cloth", low=-.80):
    """Hood round the head with an opening for the face."""
    H = ch.H; O = H.head_origin; ch.rig.head_pad = off + .030            # raised hands keep clear of it
    for s in "LR":                                                    # ears are under the hood
        ch.objects["ear" + s].hide_render = ch.objects["ear" + s].hide_viewport = True
    m, n = 96, 26; ph = np.linspace(0, 2 * np.pi, m, endpoint=False); up = np.sin(ph); lim = np.where(up > 0, face_el, -low * .98); q = (np.abs(np.cos(ph)) / side) ** 2.4 + (np.abs(up) / lim) ** 2.4; r0 = q ** (-1 / 2.4); rows, uv = [], []      # r0: angle from straight ahead to the rim
    for i, t in enumerate(np.linspace(0, 1, n)):
        th = r0 + (np.pi - .02 - r0) * t; d = np.stack([np.sin(th) * np.cos(ph), -np.cos(th), np.sin(th) * np.sin(ph)], 1); el = np.arcsin(np.clip(d[:, 2], -1, 1)); el_ = np.maximum(el, -1.22); rows.append(H.surface(np.arctan2(d[:, 0], -d[:, 1]), el_, .010 + (off - .010) * smoothstep(0, .22, t)) + O); uv.append(np.stack([ph * .4, np.full(m, t)], 1))
    V = np.concatenate(rows); o = mesh(f"{ch.name}_{name}", V, grid_faces(n, m), color, material(mat), coll=ch.coll, attrs=dict(rest=V, uv=np.concatenate(uv))); subdiv(o, 1); rim = np.concatenate([rows[0], rows[0][:1]]); R = merged(f"{ch.name}_{name}rim", [(rings_along(rim, np.full(m + 1, off * .42), 10)[0], grid_faces(m + 1, 10), edge)], material(mat), coll=ch.coll); return o, R


def animal_hood(ch, color="#b9824f", inner="#f6d9b0", animal="bear", off=.040, **_):
    """Soft hood of a sleepsuit with animal ears (bear, bunny or cat)."""
    o, r = _hood(ch, "hood", color, inner, off); H = ch.H; O = H.head_origin; parts = []
    for sg in (1, -1):
        for az, el, sz, col, dy in ((.86, .92, 1., color, 0.), (.86, .92, .62, inner, -.020)):
            v, f = sphere_geo(24); p = H.surface(np.array([sg * az]), np.array([el]), off + .035)[0] + O
            if animal == "bunny":
                w = v * [.040 * sz, .022, .150 * sz] + [sg * .02, dy, .11]
            elif animal == "cat":
                k = 1 - np.clip(v[:, 2] * .5 + .5, 0, 1) * .85; w = np.stack([v[:, 0] * .070 * sz * k, v[:, 1] * .024 + dy, v[:, 2] * .075 * sz + .02], 1)
            else:
                w = v * [.066 * sz, .030, .064 * sz] + [0, dy, .012]
            parts.append((p + w, f, col))
    return [("head", [o, r, merged(ch.name + "_hoodears", parts, material("cloth"), coll=ch.coll)])]


def rain_hood(ch, color="#ffc21f", inner="#ffe07a", off=.046, **_):
    """Raincoat hood, worn up."""
    return [("head", list(_hood(ch, "hood", color, inner, off, face_el=.66, side=1.18, mat="rubber")))]


def beanie(ch, color="#e2342c", band="#ffffff", pompom="#ffffff", off=.050, el=.46, **_):
    """Knitted hat with a turned-up edge and a pompom."""
    H = ch.H; O = H.head_origin; m, n = 96, 22; a = np.linspace(-np.pi, np.pi, m, endpoint=False); rib = .0035 * np.cos(a * 32); lo = el - .30 * smoothstep(1.2, 2.6, np.abs(a)); rows = []
    for t in np.linspace(0, 1, n):
        e = lo + (np.pi / 2 - .01 - lo) * t; rows.append(H.surface(a, e, off + rib * (1 - t) + .035 * smoothstep(.5, 1., t)) + O)
    V = np.concatenate(rows); o = mesh(f"{ch.name}_beanie", V, grid_faces(n, m), color, material("cloth"), coll=ch.coll, attrs=dict(rest=V)); rim = H.surface(a, lo + .06, off + .004) + O; rim = np.concatenate([rim, rim[:1]]); R = rings_along(rim, np.full(m + 1, .030), 12)[0]; parts = [(R, grid_faces(m + 1, 12), band)]
    top = H.surface(np.array([0.]), np.array([np.pi / 2 - .01]), off + .05)[0] + O; v, f = sphere_geo(28); parts.append((top + [0, 0, .030] + v * (.058 + .006 * np.sin(v[:, :1] * 40) * np.cos(v[:, 2:] * 40)), f, pompom)); return [("head", [o, merged(ch.name + "_beanieband", parts, material("cloth"), coll=ch.coll)])]


def moustache(ch, color="#ffffff", tip=None, size=1., el=-.395, **_):
    """Full soft moustache under the nose."""
    H = ch.H; O = H.head_origin; g = Hr.Groom(ch.name + "_tache", color, tip or color, seed=3)
    for sg in (1, -1):
        for d in (0., .030):
            g.clump([H.surface(np.array([sg * a * size]), np.array([el + e - d]), o)[0] + O for a, e, o in ((.012, .020, .024), (.10, .000, .036), (.21, -.040, .030), (.31, -.030, .022))], .027 * size, flat=.66, up=(0, 0, 1), root=.70, mid=.40, tip=.12, frizz=.0014)
    return [("head", g.build(strands=True, coll=ch.coll))]


WEAR = dict(glasses=glasses, headband=headband, clip=clip, animal_hood=animal_hood, rain_hood=rain_hood, beanie=beanie, moustache=moustache)


def resolve(sheet):
    """Turn hairstyle and accessory names in a sheet into the functions the builder calls."""
    s = dict(sheet); h = s.get("hair")
    if isinstance(h, (str, dict)):
        o = dict(style=h) if isinstance(h, str) else dict(h); name = o.pop("style")
        if name not in STYLES:
            raise KeyError(f"unknown hairstyle '{name}'. Known: {', '.join(STYLES)}")
        fn, bone = STYLES[name]; o = {k: tuple(v) if isinstance(v, list) else v for k, v in o.items()}; s["hair"] = [lambda ch, st, fn=fn, o=o: fn(ch, st, **o)]; s["bones"] = [b for b in s.get("bones", []) if getattr(b, "__name__", "") not in ("pig_bones", "quiff_bone")] + ([bone(o)] if bone else [])
    for w in s.pop("wear", []):
        o = dict(item=w) if isinstance(w, str) else dict(w); name = o.pop("item")
        if name not in WEAR:
            raise KeyError(f"unknown accessory '{name}'. Known: {', '.join(WEAR)}")
        s["hair"] = list(s.get("hair", [])) + [lambda ch, st, fn=WEAR[name], o=o: fn(ch, **o)]
    return s
