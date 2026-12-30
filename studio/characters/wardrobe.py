"""Clothing: fitted shells grown from the body, plus lofted garments (sleeves, skirts, boots, collars, straps).

Everything inherits the body's skin weights, so clothes move with the character. The torso under clothing is never part
of the visible skin: characters are always dressed.
"""
import numpy as np
from ..core.geo import grid_faces, merged, mesh, rings_along, sphere_geo, subdiv, tube_geo
from ..core.materials import material
from ..core.mathx import Rz, T, apply, frame, hex_rgb, mix, smoothstep, spline, unit
from . import rig as Rg

TORSO = ["hips", "spine", "chest", "clavicle.L", "clavicle.R"]


def _w(ch, names):
    return ch.W[:, [Rg.BONES.index(n) for n in names]].sum(1)


def cover(ch, sleeve=0., leg=0., foot=True, neck=.055, boot=0.):
    """Mark skin that clothing hides. sleeve/leg: how far down the upper arm / leg the clothes reach (0..1)."""
    H, J = ch.H, ch.J; v = H.rest; n = len(v); body = np.zeros(n, bool); body[H.B.group_verts("body")] = 1; top = J["neck"][0][2] - neck
    c = (_w(ch, TORSO) > .5) & (v[:, 2] < top + .9 * np.maximum(.10 - np.hypot(v[:, 0], v[:, 1]), 0))
    for s in "LR":
        a, b = J[f"upperarm.{s}"][0], J[f"forearm.{s}"][0]; t = (v - a) @ unit(b - a) / np.linalg.norm(b - a); c |= (_w(ch, [f"upperarm.{s}", f"upperarm_tw.{s}", f"clavicle.{s}"]) > .5) & (t < sleeve)
        z0, z1 = J[f"thigh.{s}"][0][2], J[f"foot.{s}"][0][2]; c |= (_w(ch, [f"thigh.{s}", f"shin.{s}", f"foot.{s}", f"toe.{s}"]) > .5) & ((v[:, 2] > mix(z0, z1, leg)) | (v[:, 2] < boot)); c |= foot & (_w(ch, [f"foot.{s}", f"toe.{s}"]) > .35)
    ch.covered |= c & body
    if boot and leg < .8:                                       # bare legs in boots: the rim sits at the knee, so give the hollow of the knee room to bend
        leg_ = [Rg.BONES.index(f"{b}.{s}") for b in ("thigh", "shin") for s in "LR"]
        for k, s in enumerate("LR"):
            i = np.flatnonzero((ch.W[:, leg_[k]] + ch.W[:, leg_[2 + k]] > .5) & body); a, b, c_ = (J[f"{q}.{s}"][0] for q in ("thigh", "shin", "foot")); z = v[i, 2]; ax = np.stack([np.interp(z, [c_[2], b[2], a[2]], [c_[j], b[j], a[j]]) for j in (0, 1)], 1); r = v[i, :2] - ax; near = np.where(z < boot + .075, 1., np.exp(-((z - boot - .075) / .035) ** 2)); f = 1 - .42 * near * smoothstep(-.015, .035, r[:, 1]); H.rest[i, :2] = ax + r * f[:, None]


o_weights = {}                                      # bone weights of the garments built last, for trims that must follow them exactly


def shell(ch, name, bones, col, mat, offset=.010, smooth=8, zmin=-9, zmax=9, extra=None, attrs=None, sub=1, post=0, weights=None):
    """Garment grown from the body surface around the given bones, with anatomy smoothed away."""
    H = ch.H; v = H.rest; pick = _w(ch, bones) > .42; pick &= (v[:, 2] > zmin) & (v[:, 2] < zmax)
    if extra is not None:
        pick &= extra(v)
    F = ch.faces[pick[ch.faces].all(1)]; u = np.unique(F); r = np.full(len(v), -1); r[u] = np.arange(len(u)); F = r[F]; P = v[u].copy()
    e = np.concatenate([F[:, [i, (i + 1) % 4]] for i in range(4)]); e = np.concatenate([e, e[:, ::-1]]); deg = np.maximum(np.bincount(e[:, 0], minlength=len(P)), 1)
    lap = lambda q: np.stack([np.bincount(e[:, 0], q[e[:, 1], k], len(P)) for k in range(3)], 1) / deg[:, None]
    base_ = P.copy()
    for _ in range(smooth):
        P = P + .5 * (lap(P) - P)
    N = np.zeros_like(P); fn = np.cross(P[F[:, 2]] - P[F[:, 0]], P[F[:, 3]] - P[F[:, 1]])
    for k in range(4):
        np.add.at(N, F[:, k], fn)
    N = unit(N); lift = np.maximum(((base_ - P) * N).sum(1), 0); P = P + N * (offset + lift)[:, None]
    for _ in range(post):                                       # iron out the anatomy again after lifting
        P = P + .5 * (lap(P) - P) * (deg > 2 * 3)[:, None]
    o = mesh(f"{ch.name}_{name}", P, F, col if isinstance(col, str) else col(P), mat, coll=ch.coll, attrs=dict(rest=P, **({} if attrs is None else attrs(P)))); W = ch.W[u] if weights is None else weights(P, ch.W[u].copy()); ch.rig.skin(o, W); o_weights[o.name] = W; subdiv(o, sub); ch._keep(name, o); return o


def skinned(ch, name, V, F, col, mat, bones=None, sub=1, attrs=None, W=None, k=8):
    """Free-form garment piece: weights copied from the nearest body skin (optionally only from some bones)."""
    H = ch.H
    if W is None:
        src = np.arange(13380) if bones is None else np.nonzero((_w(ch, bones) > .5) & (np.arange(len(H.rest)) < 13380))[0]; W = Rg.transfer(V, H.rest[src], ch.W[src], k)
    o = mesh(f"{ch.name}_{name}", V, F, col, mat, coll=ch.coll, attrs={"rest": V, **(attrs or {})}); ch.rig.skin(o, W)
    if sub:
        subdiv(o, sub)
    ch._keep(name, o); return o


def sleeve(ch, name, reach, radius, col, bands=None, mat=None, start=-.10, n=16, m=28, cuff=None):
    """Tube around the upper arm. radius(t) in metres from the shoulder (t=0) to the end of the sleeve (t=1)."""
    for s in "LR":
        a, b = ch.J[f"upperarm.{s}"][0], ch.J[f"forearm.{s}"][0]; t = np.linspace(0, 1, n); P = a + (b - a) * (start + (reach - start) * t)[:, None]; R = radius(t); d = unit(b - a)
        P = np.concatenate([P, P[-1:] + d * .001, P[-4:-1][::-1]]); R = np.concatenate([R, R[-1:] * .94, radius(t[-4:-1][::-1]) * .88]); tt = np.concatenate([t, [1], t[-4:-1][::-1]])
        V = rings_along(P[:n], R[:n], m, up=(0, 1, 0))[0]; V2 = rings_along(P[n - 4:n], np.r_[radius(t[-4:]) * .90], m, up=(0, 1, 0))[0].reshape(4, m, 3)[::-1].reshape(-1, 3)
        V = np.concatenate([V, V2]); tt = np.concatenate([t, t[-4:][::-1]]); F = grid_faces(n + 4, m); uv = np.stack([np.tile(np.arange(m) / m, n + 4), np.repeat(tt, m)], 1)
        skinned(ch, f"{name}{s}", V, F, col, mat or material("cloth", bands=bands), [f"upperarm.{s}", f"upperarm_tw.{s}", f"clavicle.{s}"], attrs=dict(uv=uv))


def torso_section(ch, z):
    """Half width and depth of the clothed torso at height z, as (rx, ry, y centre)."""
    H = ch.H; v = H.rest[:13380]; t = _w(ch, ["hips", "spine", "chest"])[:13380] > .55; out = []
    for q in np.atleast_1d(z):
        s = v[t & (np.abs(v[:, 2] - q) < .022)]; out.append((np.abs(s[:, 0]).max(), np.ptp(s[:, 1]) / 2, (s[:, 1].max() + s[:, 1].min()) / 2) if len(s) > 5 else (.08, .06, 0))
    return np.array(out)


def bodice(ch, name, z0, z1, col, off=.016, mat=None, n=10, m=64, dip=0., power=2.3, bones=("hips", "spine", "chest"), bands=None):
    """Smooth lofted tunic between two heights, with an inner fold at the top edge."""
    from scipy.ndimage import gaussian_filter1d
    zz = np.linspace(z0, z1, n); s = torso_section(ch, zz); s = gaussian_filter1d(s, 1.0, axis=0, mode="nearest"); a = np.arange(m) * 2 * np.pi / m; ca, sa = np.cos(a), np.sin(a); rows = []
    k = (np.abs(ca) ** power + np.abs(sa) ** power) ** (-1 / power)
    def ring(i, o):
        z = zz[i] - dip * (sa ** 2) * (i / (n - 1)) ** 3; return np.stack([(s[i, 0] + o) * ca * k, s[i, 2] + (s[i, 1] + o) * sa * k, np.broadcast_to(z, m)], 1)
    for i in range(n):
        rows.append(ring(i, off))
    rows += [ring(n - 1, off * .72) + [0, 0, .003], ring(n - 1, off * .35), ring(n - 2, off * .3)]
    V = np.concatenate(rows); tt = np.r_[np.linspace(0, 1, n), 1, 1, .9]; skinned(ch, name, V, grid_faces(n + 3, m), col, mat or material("cloth", bands=bands), list(bones), attrs=dict(uv=np.stack([np.tile(a / 2 / np.pi, n + 3), np.repeat(tt, m)], 1)))


def strap(ch, name, pts, width, col, mat, thick=.0045, n=18, bones=("chest", "clavicle.L", "clavicle.R")):
    P = spline(pts, n); V, F = tube_geo(P, np.stack([np.full(n, width), np.full(n, thick)], 1), 12, up=(1, 0, 0)); skinned(ch, name, V, F, col, mat, list(bones), sub=1)


def over_shoulder(ch, x, z0, off=.016, n=13):
    """Path of a strap from the chest over the shoulder to the back, hugging the clothed body at sideways position x."""
    v = ch.H.rest[:13380]; q = v[(_w(ch, TORSO)[:13380] > .55) & (np.abs(v[:, 0] - x) < .022) & (v[:, 2] > z0 - .03)][:, 1:]; c = np.array([(q[:, 0].min() + q[:, 0].max()) / 2, z0]); a = np.linspace(0, np.pi, n); d = np.stack([-np.cos(a), np.sin(a)], 1)
    r = ((q - c) @ d.T).max(0) + off; k = np.array([.25, .5, .25]); r[1:-1] = np.convolve(r, k, "valid"); p = c + d * r[:, None]; return [(x * (1 + .10 * np.sin(t)), y, z) for t, (y, z) in zip(a, p)]


def collar(ch, name, col, r=.012, z=.0, grow=.014, mat=None):
    c = ch.J["neck"][0]; H = ch.H; v = H.rest[:13380]; zc = c[2] + z; q = v[(np.abs(v[:, 2] - zc) < .018) & (np.hypot(v[:, 0], v[:, 1] - c[1]) < .13) & (H.hw[:13380] < .9)]; rx, ry, y0 = np.abs(q[:, 0]).max(), np.ptp(q[:, 1]) / 2, (q[:, 1].max() + q[:, 1].min()) / 2
    a = np.linspace(0, 2 * np.pi, 49); P = np.stack([(rx + grow) * np.cos(a), y0 + (ry + grow) * np.sin(a), zc + .012 * np.sin(a)], 1); V, _, _ = rings_along(P, np.full(49, r), 12); skinned(ch, name, V[:48 * 12], np.concatenate([grid_faces(48, 12), np.stack([47 * 12 + np.arange(12), 47 * 12 + (np.arange(12) + 1) % 12, (np.arange(12) + 1) % 12, np.arange(12)], 1)]), col, mat or material("cloth"), ["chest", "neck", "spine"], sub=1)


CHAINS = 10


def skirt_bones(z0, z1, flare, rx, ry):
    """Bones that let a skirt swing: CHAINS chains of two bones around the hips. Returns a hook for the character sheet."""
    def hook(H, J):
        out = {}; c = J["hips"][0]
        for k in range(CHAINS):
            a = k * 2 * np.pi / CHAINS - np.pi / 2; d = np.array([np.cos(a), np.sin(a), 0]); p0 = np.array([rx * d[0], ry * d[1] + c[1] * .3, z0]); p2 = p0 + d * flare + [0, 0, z1 - z0]; p1 = p0 * .5 + p2 * .5
            out[f"skirt{k}a"] = ("hips", p0, p1); out[f"skirt{k}b"] = (f"skirt{k}a", p1, p2)
        return out
    return hook


def skirt(ch, name, z0, z1, flare, col, bands=None, pleats=12, ripple=.055, mat=None, n=18, m=144, off=.024):
    rx, ry, yc = torso_section(ch, z0)[0]; rx, ry = rx + off, ry + off; a = np.arange(m) * 2 * np.pi / m - np.pi / 2; t = np.linspace(0, 1, n); c = ch.J["hips"][0]; prof = t ** .92; rows = []; yy = yc * (1 - t) + c[1] * .3 * t
    def ring(i, o):
        rp = 1 + ripple * t[i] ** 1.4 * np.cos(a * pleats); f = flare * prof[i]; return np.stack([((rx + f) * rp - o) * np.cos(a), yy[i] + ((ry + f) * rp - o) * np.sin(a), np.full(m, z0 + (z1 - z0) * t[i]) + .010 * t[i] * np.cos(a * pleats)], 1)
    for i in range(n):
        rows.append(ring(i, 0.))
    rows += [ring(n - 1, .004) - [0, 0, .003]] + [ring(i, .009) for i in range(n - 1, n - 6, -1)]; V = np.concatenate(rows); tt = np.r_[t, 1, t[n - 5:][::-1]]
    ph = ((a + np.pi / 2) / (2 * np.pi) * CHAINS) % CHAINS; k0 = np.floor(ph).astype(int) % CHAINS; f = ph - np.floor(ph); names = ["hips"] + [f"skirt{k}{q}" for k in range(CHAINS) for q in "ab"]; W = np.zeros((len(V), len(names)))
    for i, q in enumerate(tt):
        lo = smoothstep(.04, .30, q); b = smoothstep(.35, .75, q); r = i * m + np.arange(m); W[r, 0] = 1 - lo
        for kk, w in ((k0, 1 - f), ((k0 + 1) % CHAINS, f)):
            np.add.at(W, (r, 1 + kk * 2), lo * w * (1 - b)); np.add.at(W, (r, 2 + kk * 2), lo * w * b)
    o = mesh(f"{ch.name}_{name}", V, grid_faces(len(tt), m), col, mat or material("cloth", bands=bands), coll=ch.coll, attrs=dict(rest=V, uv=np.stack([np.tile(np.arange(m) / m, len(tt)), np.repeat(tt, m)], 1))); o["rings"] = (m, n); ch.rig.skin(o, W, names); subdiv(o, 1); ch._keep(name, o); return o


def boots(ch, name, main, sole, rim, top=.25, scale=1.0, badge=None):
    """Rubber boots lofted from horizontal outlines: sole, rounded toe, shaft that leans with the leg, soft rim."""
    for s, sg in (("L", 1), ("R", -1)):
        an, kn = ch.J[f"foot.{s}"][0], ch.J[f"shin.{s}"][0]; q = np.clip((top * .72 - an[2]) / (kn[2] - an[2]), 0, 1); c = (an + (kn - an) * q)[:2] + [0, .004]; m = 40; a = np.arange(m) * 2 * np.pi / m; ca, sa = np.cos(a), np.sin(a); q = scale
        #        z     half width  front   back   colour
        prof = [(.000, .050, .118, .058, 0), (.002, .062, .134, .072, 0), (.010, .066, .140, .076, 0), (.022, .066, .140, .076, 0), (.026, .062, .134, .072, 1), (.040, .062, .134, .070, 1), (.060, .061, .126, .068, 1), (.080, .058, .108, .066, 1), (.098, .055, .084, .064, 1),
                (.118, .054, .066, .063, 1), (.140, .054, .060, .062, 1), (.180, .057, .060, .063, 1), (top - .024, .060, .062, .065, 1), (top - .018, .066, .068, .070, 2), (top - .008, .069, .071, .073, 2), (top, .066, .068, .070, 2), (top - .002, .058, .060, .062, 2), (top - .05, .050, .052, .054, 1)]
        rows, cols = [], []; cc = [hex_rgb(sole), hex_rgb(main), hex_rgb(rim)]
        for z, w, fr, bk, k in prof:
            ln = np.where(sa < 0, fr, bk); e = 2.35 if z < .1 else 2.05; r = (np.abs(ca) ** e + np.abs(sa) ** e) ** (-1 / e); wd = w * (1 + .10 * np.clip(-sa, 0, 1) * (z < .09)); rows.append(np.stack([wd * ca * r, ln * sa * r, np.full(m, z)], 1) * q); cols.append(np.tile(cc[k], (m, 1)))
        V = np.concatenate(rows + [np.array([[0, -.03, 0.]])]); V = apply(T(c[0], c[1], 0) @ Rz(sg * .16), V); up = np.clip((V[:, 2] - an[2]) / (kn[2] - an[2]), 0, 1); V[:, :2] += ((an + (kn - an) * up[:, None])[:, :2] + [0, .004] - c) * smoothstep(.09 * q, .15 * q, V[:, 2])[:, None]; n = len(prof); cap = np.stack([np.arange(m), (np.arange(m) + 1) % m, np.full(m, n * m)], 1)[:, [1, 0, 2]]
        W = np.zeros((len(V), len(Rg.BONES))); hi = smoothstep(.085 * q, .15 * q, V[:, 2]); W[:, Rg.BONES.index(f"foot.{s}")] = 1 - hi; W[:, Rg.BONES.index(f"shin.{s}")] = hi
        skinned(ch, f"{name}{s}", V, [grid_faces(n, m)[:, ::-1] * 1, cap[:, ::-1]], np.concatenate(cols + [cc[0][None]]), material("rubber"), W=W, sub=1)
        if badge:
            M = T(c[0], c[1], 0) @ Rz(sg * .16) @ T(0, -.064 * q, .165 * q); star = badge(M); o = merged(f"{ch.name}_badge{s}", star, material("plastic"), coll=ch.coll); ch.rig.attach(o, f"shin.{s}"); ch.objects[o.name] = o


def leg_tube(ch, name, t0, t1, radius, col, bands=None, n=12, m=28, mat=None):
    """Sock or trouser leg along thigh+shin. t runs from the hip (0) to the ankle (1)."""
    for s in "LR":
        a, k, b = ch.J[f"thigh.{s}"][0], ch.J[f"shin.{s}"][0], ch.J[f"foot.{s}"][0]; path = spline([a, (a + k) / 2, k, (k + b) / 2, b], 80); i = np.linspace(t0, t1, n) * 79; P = np.stack([np.interp(i, np.arange(80), path[:, q]) for q in range(3)], 1); t = np.linspace(0, 1, n)
        V = rings_along(P, radius(t), m, up=(1, 0, 0))[0]; skinned(ch, f"{name}{s}", V, grid_faces(n, m), col, mat or material("cloth", bands=bands), [f"thigh.{s}", f"shin.{s}", f"foot.{s}"], attrs=dict(uv=np.stack([np.tile(np.arange(m) / m, n), np.repeat(t, m)], 1)))


def star_geo(M, r, col, depth=.006):
    a = np.arange(10) * np.pi / 5 + np.pi / 2; q = np.where(np.arange(10) % 2, r * .48, r); p = np.stack([q * np.cos(a), 0 * a, q * np.sin(a)], 1); V = np.concatenate([p, p * .86 - [0, depth, 0], [[0, -depth * 1.25, 0]]]); j = np.arange(10); k = (j + 1) % 10
    return [(apply(M, V), [np.stack([j, k, k + 10, j + 10], 1), np.stack([j + 10, k + 10, np.full(10, 20)], 1)], col)]


def surface_point(ch, x, z, off=0.):
    """Point on the front of the dressed torso (for buttons, pockets and badges)."""
    v = ch.H.rest[:13380]; t = _w(ch, ["hips", "spine", "chest"])[:13380] > .5; q = v[t & (np.abs(v[:, 0] - x) < .02) & (np.abs(v[:, 2] - z) < .02)]; return np.array([x, q[:, 1].min() - off, z])


def panel(ch, name, z0, z1, half, col, off=.020, thick=.006, taper=1., n=14, m=22, mat=None, x0=0., back=False, attrs=None, round_=.25):
    """Curved cloth panel lying on the front (or back) of the torso: bibs, pockets, aprons."""
    zz = np.linspace(z0, z1, n); s = torso_section(ch, zz); s = np.array([np.convolve(np.pad(s[:, k], 1, mode="edge"), [.25, .5, .25], "valid") for k in range(3)]).T; sg = 1 if back else -1; out = []
    for lift, shrink in ((off, 0.), (off + thick * .8, .0), (off + thick, .10)):
        for i, z in enumerate(zz):
            t = i / (n - 1); u = np.linspace(-1, 1, m); e = 1 - round_ * max(abs(2 * t - 1) - .7, 0) / .3 * .35; h = half * mix(1., taper, t) * e * (1 - shrink * .12); x = x0 + u * h; zq = mix(z, (z0 + z1) / 2, shrink * .10)
            y = s[i, 2] + sg * (s[i, 1] + lift) * np.clip(1 - np.abs(x / (s[i, 0] + lift)) ** 2.3, .02, 1) ** (1 / 2.3); out.append(np.stack([x, y, np.full(m, zq)], 1))
    V = np.concatenate(out); g = lambda k, i, j: (k * n + i) * m + j; F = []
    for i in range(n - 1):
        for j in range(m - 1):
            F.append((g(2, i, j), g(2, i, j + 1), g(2, i + 1, j + 1), g(2, i + 1, j))); F.append((g(0, i, j), g(0, i + 1, j), g(0, i + 1, j + 1), g(0, i, j + 1)))
    edge = [(0, j) for j in range(m)] + [(i, m - 1) for i in range(1, n)] + [(n - 1, j) for j in range(m - 2, -1, -1)] + [(i, 0) for i in range(n - 2, 0, -1)]
    for a, b in zip(edge, edge[1:] + edge[:1]):
        for k in (0, 1):
            F.append((g(k, *a), g(k, *b), g(k + 1, *b), g(k + 1, *a)))
    F = np.array(F) if not back else np.array(F)[:, ::-1]; uv = np.stack([np.tile(np.linspace(0, 1, m), 3 * n), np.tile(np.repeat(np.linspace(0, 1, n), m), 3)], 1); skinned(ch, name, V, F, col, mat or material("denim"), ["hips", "spine", "chest"], attrs=dict(uv=uv))


def smooth_shape(o):
    """Vertices of an object at rest as the renderer will see it, with its subdivision applied."""
    import bpy
    L = [(m, m.levels if m.type == "SUBSURF" else m.show_viewport) for m in o.modifiers]
    for m, _ in L:
        if m.type == "SUBSURF":
            m.levels = m.render_levels
        else:
            m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = o.evaluated_get(dg); me = e.to_mesh(); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); e.to_mesh_clear()
    for m, q in L:
        if m.type == "SUBSURF":
            m.levels = q
        else:
            m.show_viewport = q
    return V.reshape(-1, 3)


def trousers(ch, name, waist, ankle, col, off=.018, mat=None, smooth=10, puff=0., legs=None, cuff=None, cuff_z=None, cuff_r=.074, follow=None):
    """Trousers grown from hips and legs; puff widens the thighs, legs=(top, hem) gives soft straight legs of these radii, cuff adds a turned-up hem, follow='thigh' keeps shorts in one piece when the knee bends."""
    from .rig import BONES
    def stiff(P, W):
        for s, sg in (("L", 1), ("R", -1)):
            w = (smoothstep(.10, .45, (ch.J[f"thigh.{s}"][0][2] - P[:, 2]) / (ch.J[f"thigh.{s}"][0][2] - ankle)) * (P[:, 0] * sg > 0))[:, None]; one = np.zeros(W.shape[1]); one[BONES.index(f"{follow}.{s}")] = 1; W = W * (1 - w) + one * w
        return W
    o = shell(ch, name, ["hips", "spine", "thigh.L", "thigh.R", "shin.L", "shin.R"], col, mat or material("denim"), off, smooth, zmin=ankle, zmax=waist, post=14, weights=stiff if follow else None)
    if puff or legs:
        n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
        for s in "LR":
            a, k = ch.J[f"thigh.{s}"][0], ch.J[f"shin.{s}"][0]; t = np.clip((a[2] - v[:, 2]) / (a[2] - ankle), 0, 1); side = v[:, 0] * (1 if s == "L" else -1) > 0; c = np.stack([np.interp(t, [0, 1], [a[0], k[0]]), np.interp(t, [0, 1], [a[1], k[1]])], 1); g = puff * np.sin(np.pi * t) ** .8 * side
            d = v[:, :2] - c; inner = np.clip(1 + d[:, 0] * (1 if s == "L" else -1) / .05, .15, 1); v[:, :2] += d * (g * inner)[:, None]
            if legs:                                                  # straight, slightly tapered legs instead of the thigh and calf underneath
                d = v[:, :2] - c; r = np.linalg.norm(d, axis=1) + 1e-6; want = mix(legs[0], legs[1], t); k2 = .92 * smoothstep(.02, .34, t) * side; v[:, :2] = c + d * (1 + k2 * (want / r - 1))[:, None]; sg = 1 if s == "L" else -1; x = v[:, 0] * sg; v[:, 0] = np.where(side & (t > .05), np.maximum(x, .004 + .012 * smoothstep(.05, .4, t)) * sg, v[:, 0])
        o.data.vertices.foreach_set("co", v.astype(np.float32).ravel()); o.data.update()
    if cuff:
        n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3); m, h = 48, .042; fine = smooth_shape(o)
        for s, sg in (("L", 1), ("R", -1)):                            # a turned-up band around the lower end of the leg, following its measured outline
            if cuff_z is None:
                leg = np.flatnonzero(v[:, 0] * sg > .001); lo = v[leg, 2].min(); near = leg[v[leg, 2] < lo + 1.6 * h]; e = fine[(fine[:, 0] * sg > .001) & (fine[:, 2] < lo + 1.3 * h)][:, :2]; c = (np.percentile(e, 4, axis=0) + np.percentile(e, 96, axis=0)) / 2; d = e - c; a = np.arctan2(d[:, 1], d[:, 0]); r = np.linalg.norm(d, axis=1); ok = r > .55 * np.median(r); a, r = a[ok], r[ok]
                ang = np.arange(m) * 2 * np.pi / m; w = np.exp(-((np.angle(np.exp(1j * (ang[:, None] - a[None]))) / .20) ** 2)) + 1e-9; R = (w * r).sum(1) / w.sum(1); R = np.maximum(R, np.array([np.percentile(r[k], 70) if (k := np.abs(np.angle(np.exp(1j * (q - a)))) < .22).any() else 0. for q in ang])); R = np.fft.irfft(np.fft.rfft(R)[:5], m); z0 = lo - .006
            else:
                a, b = ch.J[f"shin.{s}"][0], ch.J[f"foot.{s}"][0]; c = (a + (b - a) * (a[2] - cuff_z) / (a[2] - b[2]))[:2]; ang = np.arange(m) * 2 * np.pi / m; R = np.full(m, cuff_r - .010); z0 = cuff_z - h / 2; leg = np.flatnonzero(v[:, 0] * sg > .001); near = leg[np.abs(v[leg, 2] - cuff_z) < h]
            prof = ((.010, -.006), (.001, -.002), (-.002, .005), (.004, .0125), (.014, .0150), (h - .014, .0140), (h - .004, .0110), (h, .004), (h - .004, -.006)); V = np.concatenate([np.stack([c[0] + (R + dr) * np.cos(ang), c[1] + (R + dr) * np.sin(ang), np.full(m, z0 + dz)], 1) for dz, dr in prof]); mid = np.stack([c[0] + R * np.cos(ang), c[1] + R * np.sin(ang), np.full(m, z0 + h / 2)], 1)
            W = np.tile(Rg.transfer(mid, v[near], o_weights[o.name][near], 4), (len(prof), 1)); skinned(ch, f"{name}_cuff{s}", V, grid_faces(len(prof), m), cuff, material("cloth"), W=W)
    return o


def button(ch, name, p, r, col, bone="chest", kind="plastic"):
    v, f = sphere_geo(16); o = merged(f"{ch.name}_{name}", [(v * [r, r * .5, r] + np.asarray(p), f, col)], material(kind), coll=ch.coll); ch.rig.attach(o, bone); ch.objects[o.name] = o
