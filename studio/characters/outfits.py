"""Outfits that any human character can wear, chosen by name in the character sheet.

A sheet says  outfit={"style": "hoodie", "top": "#ff8f2b", "bottom": "#2f63b8"}.  Every measure is taken from the
character's own body, so one outfit fits a toddler, a child or an adult. New outfits: write a function, add it to OUTFITS."""
import numpy as np
from ..core.geo import grid_faces, merged, rings_along, sphere_geo, tube_geo
from ..core.materials import material
from ..core.mathx import Rz, T, apply, hex_rgb, mix, smoothstep, spline, unit
from . import rig as Rg, wardrobe as Wd


class Fit:
    """Heights and scale of the body that is being dressed."""

    def __init__(self, ch):
        J = ch.J; self.ch = ch; self.neck = J["neck"][0][2]; self.hip = J["hips"][0][2]; self.k = (self.neck - self.hip) / .345; self.waist = self.hip + .110 * self.k; self.knee = J["shin.L"][0][2]; self.ankle = J["foot.L"][0][2]; self.top = self.neck - .072 * self.k

    def skin_radius(self, side, bones, path, t):
        """Largest distance of the body skin from a limb path at each t (0..1)."""
        ch = self.ch; v = ch.H.rest[:13380]; v = v[Wd._w(ch, [f"{b}.{side}" for b in bones])[:13380] > .6]; P = np.stack([np.interp(np.linspace(0, 1, 60), np.linspace(0, 1, len(path)), path[:, k]) for k in range(3)], 1)
        d = np.linalg.norm(v[:, None] - P[None], axis=2); i = d.argmin(1); r = d.min(1); q = np.array([np.percentile(r[np.abs(i / 59 - x) < .07], 96) if (np.abs(i / 59 - x) < .07).sum() > 3 else np.nan for x in t]); ok = ~np.isnan(q); return np.interp(t, np.asarray(t)[ok], q[ok])


def pattern_mat(kind, second="#ffffff", size=.05):
    """Cloth with printed dots, stars, stripes or checks (kind None: plain)."""
    return material("cloth") if not kind else material("pattern", motif=kind, second=second, size=size)


def _uv(ch):
    """Printed cloth: pattern coordinates in metres, wrapped round the body."""
    c = ch.J["chest"][0]; return lambda P: dict(uv=np.stack([np.arctan2(P[:, 0], -(P[:, 1] - c[1])) * .14, P[:, 2]], 1))


def long_sleeves(ch, name, col, loose=.012, end=.96, mat=None, cuff=None, n=22, m=28):
    """Sleeves from the shoulder to the wrist, soft at the elbow, with a knitted cuff."""
    fit = Fit(ch)
    for s in "LR":
        a, e, w = (ch.J[f"{b}.{s}"][0] for b in ("upperarm", "forearm", "hand")); full = spline([a - (e - a) * .16, mix(a, e, .5), e, mix(e, w, .5), w], 60); t = np.linspace(0, end, n); P = np.stack([np.interp(t, np.linspace(0, 1, 60), full[:, k]) for k in range(3)], 1)
        R = fit.skin_radius(s, ("upperarm", "upperarm_tw", "forearm", "forearm_tw", "clavicle"), full, np.clip(t, .22, 1)); R = np.convolve(np.pad(R, 2, mode="edge"), [.1, .2, .4, .2, .1], "valid"); R = np.minimum(R, np.interp(t, [0, .3, 1], [.075, .070, .060]) * fit.k ** .6) + loose * (1 + .5 * np.sin(np.pi * np.clip(t / end, 0, 1)) ** 2)
        V = rings_along(np.concatenate([P, P[-1:], P[-3:-1][::-1]]), np.r_[R, R[-1] * .93, R[-3:-1][::-1] * .86], m, up=(0, 1, 0))[0] if False else np.concatenate([rings_along(P, R, m, up=(0, 1, 0))[0], rings_along(P[-3:], R[-3:] * .84, m, up=(0, 1, 0))[0].reshape(3, m, 3)[::-1].reshape(-1, 3)])
        uv = np.stack([np.tile(np.arange(m) / m * .26, n + 3), np.repeat(np.r_[t, t[-3:][::-1]] * .34, m)], 1); bones = [f"{b}.{s}" for b in ("clavicle", "upperarm", "upperarm_tw", "forearm", "forearm_tw")]; Wd.skinned(ch, f"{name}{s}", V, grid_faces(n + 3, m), col, mat or material("cloth"), bones, attrs=dict(uv=uv), k=14)
        if cuff:
            d = unit(P[-1] - P[-3]); C = P[-1] + d * np.linspace(-.022, .010, 6)[:, None] * fit.k; V = np.concatenate([rings_along(C, R[-1] * np.array([1.0, 1.08, 1.10, 1.10, 1.06, .96]), m, up=(0, 1, 0))[0], rings_along(C[-2:], R[-1] * np.array([.86, .84]), m, up=(0, 1, 0))[0].reshape(2, m, 3)[::-1].reshape(-1, 3)]); Wd.skinned(ch, f"{name}cuff{s}", V, grid_faces(8, m), cuff, material("cloth"), bones[3:], k=10)


def top_shell(ch, name, col, z0, z1, off=.012, mat=None, arms=True, smooth=10):
    """Upper-body garment without sleeves; joins a sleeve at the shoulder."""
    Wd.shell(ch, name, ["hips", "spine", "chest", "clavicle.L", "clavicle.R", "neck"] + (["upperarm.L", "upperarm.R"] if arms else []), col, mat or material("cloth"), off, smooth, zmin=z0, zmax=z1, attrs=_uv(ch))


def shoes(ch, name, main="#ffffff", sole="#ffffff", trim="#ff5a3c", scale=1., laces=True, high=0.):
    """Soft trainers: thick sole, toe cap, padded ankle, two bows' worth of laces."""
    for s, sg in (("L", 1), ("R", -1)):
        an = ch.J[f"foot.{s}"][0]; c = an[:2] + [0, .004]; m = 44; a = np.arange(m) * 2 * np.pi / m; ca, sa = np.cos(a), np.sin(a); q = scale; h = high
        prof = [(.000, .052, .122, .060, 0), (.002, .064, .138, .074, 0), (.012, .068, .145, .079, 0), (.028, .068, .145, .079, 0), (.032, .063, .138, .073, 1), (.046, .064, .137, .073, 1), (.062, .062, .124, .070, 1), (.076, .058, .098, .067, 1), (.088 + h * .3, .055, .072, .064, 1), (.100 + h * .7, .056, .062, .063, 2), (.110 + h, .059, .062, .066, 2), (.117 + h, .055, .058, .062, 2), (.112 + h, .048, .050, .054, 2), (.080 + h * .5, .044, .046, .050, 1)]
        rows, cols = [], []; cc = [hex_rgb(sole), hex_rgb(main), hex_rgb(trim)]
        for z, w, fr, bk, k in prof:
            ln = np.where(sa < 0, fr, bk); e = 2.4 if z < .07 else 2.05; r = (np.abs(ca) ** e + np.abs(sa) ** e) ** (-1 / e); wd = w * (1 + .10 * np.clip(-sa, 0, 1) * (z < .07)); rows.append(np.stack([wd * ca * r, ln * sa * r, np.full(m, z)], 1) * q); cap = (-sa > .80) & (k == 1) & (z < .064); cols.append(np.where(cap[:, None], cc[0], cc[k]))
        M = T(c[0], c[1], 0) @ Rz(sg * .16); V = apply(M, np.concatenate(rows + [np.array([[0, -.03, 0.]])])); n = len(prof); cap = np.stack([np.arange(m), (np.arange(m) + 1) % m, np.full(m, n * m)], 1)[:, [1, 0, 2]]
        W = np.zeros((len(V), len(Rg.BONES))); hi = smoothstep(.085 * q, .15 * q, V[:, 2]) * .8; W[:, Rg.BONES.index(f"foot.{s}")] = 1 - hi; W[:, Rg.BONES.index(f"shin.{s}")] = hi; Wd.skinned(ch, f"{name}{s}", V, [grid_faces(n, m)[:, ::-1], cap[:, ::-1]], np.concatenate(cols + [cc[0][None]]), material("leather"), W=W, sub=1)
        if laces:
            parts = []
            for y, z in ((-.100, .078), (-.080, .091)):
                x = np.linspace(-1, 1, 9); P = np.stack([x * .036, y + .012 * x ** 2, z - .016 * x ** 2], 1) * q; v, f = tube_geo(P, np.full(9, .0052 * q), 8); parts.append((apply(M, v), f, sole if main.lower() != sole.lower() else trim))
            o = merged(f"{ch.name}_laces{s}", parts, material("cloth"), coll=ch.coll); ch.rig.attach(o, f"foot.{s}"); ch.objects[o.name] = o


def socks(ch, col="#ffffff", t0=.70, bands=None):
    """Short socks that hug the leg, with a soft turned top."""
    f = Fit(ch); q = np.linspace(0, 1, 14); r = f.skin_radius("L", ("thigh", "shin", "foot"), np.array([ch.J["thigh.L"][0], ch.J["shin.L"][0], ch.J["foot.L"][0]]), q); Wd.leg_tube(ch, "sock", t0, .97, lambda t: np.minimum(np.interp(t0 + (.97 - t0) * t, q, r), .060 * f.k ** .5) + .003 + .006 * np.exp(-((t - .06) / .07) ** 2) - .022 * np.exp(-(t / .035) ** 2), col, bands=bands, n=16)


def tights(ch, col, t0=.10, boot=None):
    """Close-fitting leggings from the thigh to the ankle. boot: height of the boot rim they slip into, so that they never bulge over it."""
    f = Fit(ch); hip, knee, foot = (ch.J[f"{b}.L"][0] for b in ("thigh", "shin", "foot")); q = np.linspace(0, 1, 14); r = f.skin_radius("L", ("thigh", "shin"), np.array([hip, knee, foot]), q); s = np.interp(np.linspace(0, 1, 60), [0, .5, 1], [hip[2], knee[2], foot[2]])

    t1 = .94 if boot is None else float(np.interp(-(boot - .045 * f.k ** .5), -s, np.linspace(0, 1, 60)))          # the foot of the leggings ends inside the boot

    def radius(t):
        u = t0 + (t1 - t0) * t; w = np.minimum(np.interp(u, q, r) + .002, np.interp(u, [0, .45, .72, 1], [.095, .070, .056, .046]) * f.k ** .5)
        return w if boot is None else np.minimum(w, mix(.049, .072, smoothstep(boot - .012, boot + .050 * f.k ** .5, np.interp(u, np.linspace(0, 1, 60), s))) * f.k ** .5)
    Wd.leg_tube(ch, "tights", t0, t1, radius, col, n=20)


def print_on(ch, kind, z, size, col, second="#ffffff", off=.036):
    """Raised picture on the chest: star, heart, sun, flower or moon."""
    y = Wd.surface_point(ch, 0., z)[1]; s = Wd.torso_section(ch, [z])[0]; M = T(0, min(y, s[2] - s[1]) - off, z); parts = []
    if kind == "star":
        parts = Wd.star_geo(M, size, col, depth=.008)
    elif kind == "heart":
        t = np.linspace(0, 2 * np.pi, 49)[:-1]; p = np.stack([np.sin(t) ** 3, 0 * t, (13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)) / 16 + .12], 1) * size; V = np.concatenate([p, p * .80 - [0, .008, 0], [[0, -.011, 0]]]); j = np.arange(48); k = (j + 1) % 48; parts = [(apply(M, V), [np.stack([j, k, k + 48, j + 48], 1), np.stack([j + 48, k + 48, np.full(48, 96)], 1)], col)]
    elif kind in ("sun", "flower"):
        n = 9 if kind == "sun" else 6
        for i in range(n):
            a = i * 2 * np.pi / n + np.pi / 2; v, f = sphere_geo(14); r = size * (.24 if kind == "sun" else .36); parts.append((apply(M, v * [r, .006, r] + np.array([np.cos(a), 0, np.sin(a)]) * size * .72), f, col))
        v, f = sphere_geo(18); parts.append((apply(M, v * [size * .56, .009, size * .56] + [0, -.002, 0]), f, second))
    elif kind == "moon":
        t = np.linspace(-2.2, 2.2, 25); P = np.stack([-np.cos(t), 0 * t, np.sin(t)], 1) * size * .66 + [size * .2, 0, 0]; v, f = tube_geo(P, np.stack([size * .34 * np.cos(t / 2.2 * np.pi / 2) ** .7 + .001, np.full(25, .007)], 1), 12, up=(1, 0, 0)); parts = [(apply(M, v), f, col)]
    o = merged(ch.name + "_print", parts, material("plastic"), coll=ch.coll); ch.rig.attach(o, "chest"); ch.objects[o.name] = o


def _bottom(ch, fit, kind, col, cuff=None, mat=None, off=.020):
    """Shorts or long trousers with soft straight legs. Returns how much of the leg they cover."""
    k = fit.k; r = fit.skin_radius("L", ("thigh", "shin"), np.array([ch.J["thigh.L"][0], ch.J["shin.L"][0], ch.J["foot.L"][0]]), [.25, .45, .75])
    if kind == "shorts":
        an = fit.knee + .010 * k; Wd.trousers(ch, "shorts", fit.waist, an, col, off=off, legs=(r[1] + .018, r[1] + .022), cuff=cuff or col, mat=mat, follow="thigh"); return .42
    an = fit.ankle + .012 * k; hem = max(r[2] + .009, .054 * k ** .5); Wd.trousers(ch, "trousers", fit.waist, an, col, off=off, legs=(r[1] + .014, hem), cuff=cuff or col, mat=mat); return .97


# ---- outfits
def tee(ch, top="#ff5a3c", bottom="#2f63b8", trim="#ffffff", bottoms="shorts", shoe="#ffffff", shoe_trim="#ff5a3c", motif="star", motif_col="#ffd54a", stripes=None, socks_col="#ffffff", denim=True):
    """Short-sleeved T-shirt with a picture or stripes, shorts or trousers, trainers."""
    f = Fit(ch); z0 = f.hip + .040 * f.k; cov = _bottom(ch, f, bottoms, bottom, mat=material("denim") if denim else None); Wd.cover(ch, sleeve=.34, leg=cov * .9)
    b = None if not stripes else [(i / 9, (top, stripes)[i % 2]) for i in range(9)]; Wd.bodice(ch, "tee", z0, f.neck - .030 * f.k, top, off=.030, bands=b, n=16, bones=("hips", "spine", "chest", "clavicle.L", "clavicle.R")); Wd.shell(ch, "yoke", ["chest", "clavicle.L", "clavicle.R", "upperarm.L", "upperarm.R", "neck"], top, material("cloth"), .014, 10, zmin=f.neck - .110 * f.k, zmax=f.neck + .030)
    Wd.sleeve(ch, "sleeve", .52, lambda t: (.046 + .012 * np.sin(np.clip(t * 1.1, 0, 1) * np.pi) ** .8 + .006 * t) * f.k ** .5, top, bands=[(0, top), (.84, trim)]); Wd.collar(ch, "collar", trim, r=.0120, z=.022, grow=.008)
    if motif:
        print_on(ch, motif, mix(z0, f.neck, .56), .046 * f.k, motif_col)
    if bottoms == "shorts":
        socks(ch, socks_col)
    shoes(ch, "shoe", shoe, "#ffffff", shoe_trim, scale=f.k ** .6)


def hoodie(ch, top="#ffb52e", bottom="#3a5fa8", lining="#fff1d6", bottoms="trousers", shoe="#ff5a3c", shoe_trim="#ffffff", motif=None, motif_col="#ffffff", denim=True):
    """Thick hooded jumper with a pouch pocket and cords, trousers or shorts, trainers."""
    f = Fit(ch); k = f.k; z0 = f.hip + .030 * k; cov = _bottom(ch, f, bottoms, bottom, mat=material("denim") if denim else None); Wd.cover(ch, sleeve=1.2, leg=cov * .97); cover_arms(ch); Wd.bodice(ch, "body", z0, f.neck - .040 * k, top, off=.034, n=16, bones=("hips", "spine", "chest", "clavicle.L", "clavicle.R")); Wd.shell(ch, "yoke", ["chest", "clavicle.L", "clavicle.R", "upperarm.L", "upperarm.R", "neck"], top, material("cloth"), .020, 12, zmin=f.neck - .120 * k, zmax=f.neck + .020)
    long_sleeves(ch, "arm", top, loose=.013, cuff=lining); Wd.bodice(ch, "hem", z0 - .010, z0 + .032 * k, lining, off=.037, n=5); Wd.panel(ch, "pouch", z0 + .045 * k, z0 + .135 * k, .078 * k, top, off=.040, taper=.72, n=10, m=16, mat=material("cloth"))
    c = ch.J["neck"][0]; a = np.linspace(0, 2 * np.pi, 49); s = Wd.torso_section(ch, [f.neck - .03 * k])[0]; bk = np.clip(np.sin(a), 0, 1)          # hood lying on the shoulders
    P = np.stack([(.092 * k + .020 * bk) * np.cos(a), c[1] + (.082 * k + .046 * bk) * np.sin(a), c[2] + .012 + .010 * bk], 1); R = np.stack([.020 + .014 * bk, .020 + .024 * bk], 1) * k ** .5; Wd.skinned(ch, "hood", rings_along(P, R, 14, up=(0, 0, 1))[0], grid_faces(49, 14), top, material("cloth"), ["chest", "neck", "spine", "clavicle.L", "clavicle.R"], sub=1)
    for sg in (1, -1):
        x = sg * .030 * k; y = lambda z: Wd.surface_point(ch, x, z)[1] - .040; zs = np.linspace(f.neck - .030 * k, f.neck - .115 * k, 7); V, F = tube_geo(np.array([[x, y(z), z] for z in zs]), np.full(7, .0052), 8); Wd.skinned(ch, f"cord{'L' if sg > 0 else 'R'}", V, F, lining, material("cloth"), ["chest"], sub=1)
    if motif:
        print_on(ch, motif, mix(z0, f.neck, .66), .040 * k, motif_col, off=.042)
    if bottoms == "shorts":
        socks(ch)
    shoes(ch, "shoe", shoe, "#ffffff", shoe_trim, scale=k ** .6)


def cover_arms(ch, to=.92):
    """Hide arm skin under long sleeves."""
    v = ch.H.rest; body = np.zeros(len(v), bool); body[ch.H.B.group_verts("body")] = 1
    for s in "LR":
        e, w = ch.J[f"forearm.{s}"][0], ch.J[f"hand.{s}"][0]; t = (v - e) @ unit(w - e) / np.linalg.norm(w - e); ch.covered |= body & (Wd._w(ch, [f"upperarm.{s}", f"upperarm_tw.{s}", f"forearm.{s}", f"forearm_tw.{s}"]) > .5) & (t < to)


def pyjamas(ch, top="#8fb8ff", trim="#ffffff", motif="stars", second="#fff3b0", size=.062, slippers="#ffffff"):
    """Loose button-up pyjamas with a printed pattern and soft slippers."""
    f = Fit(ch); k = f.k; M = pattern_mat(motif, second, size); z0 = f.hip + .010 * k; Wd.cover(ch, sleeve=1.2, leg=.97); cover_arms(ch); r = fit_legs(ch, f); an = f.ankle + .020 * k
    Wd.trousers(ch, "trousers", f.waist, an, top, off=.020, legs=(r[1] + .018, max(r[2] + .016, .060 * k ** .5)), cuff=trim, mat=M); _pattern_uv(ch, "trousers"); s = Wd.torso_section(ch, np.linspace(z0, f.neck - .035 * k, 16)); Wd.bodice(ch, "body", z0, f.neck - .035 * k, top, off=.034, n=16, mat=M, bones=("hips", "spine", "chest", "clavicle.L", "clavicle.R")); _pattern_uv(ch, "body"); Wd.shell(ch, "yoke", ["chest", "clavicle.L", "clavicle.R", "upperarm.L", "upperarm.R", "neck"], top, M, .018, 12, zmin=f.neck - .110 * k, zmax=f.neck + .026, attrs=_uv(ch)); long_sleeves(ch, "arm", top, loose=.013, mat=M, cuff=trim); Wd.collar(ch, "collar", trim, r=.015, z=.020, grow=.010)
    for i, t in enumerate((.18, .42, .66, .88)):
        z = mix(z0, f.neck, t); q = Wd.torso_section(ch, [z])[0]; Wd.button(ch, f"button{i}", (0, q[2] - q[1] - .036, z), .0105, trim, bone="chest" if t > .4 else "spine")
    shoes(ch, "slipper", slippers, slippers, trim, scale=k ** .6, laces=False)


def fit_legs(ch, f): return f.skin_radius("L", ("thigh", "shin"), np.array([ch.J["thigh.L"][0], ch.J["shin.L"][0], ch.J["foot.L"][0]]), [.25, .45, .75])


def _pattern_uv(ch, key):
    """Give a finished garment pattern coordinates in metres."""
    o = ch.objects[key]; n = len(o.data.vertices); v = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", v); q = _uv(ch)(v.reshape(-1, 3))["uv"]; a = o.data.attributes.get("uv"); kind = a.data_type if a else None
    if a and kind != "FLOAT_VECTOR":
        o.data.attributes.remove(a); a = None
    a = a or o.data.attributes.new("uv", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.concatenate([q, np.zeros((n, 1))], 1).astype(np.float32).ravel())


def sleepsuit(ch, top="#b9824f", trim="#f6d9b0", tail=True):
    """One-piece animal sleepsuit with a light tummy; goes with the accessory animal_hood."""
    f = Fit(ch); k = f.k; Wd.cover(ch, sleeve=1.2, leg=.97); cover_arms(ch); r = fit_legs(ch, f); an = f.ankle + .008 * k; Wd.trousers(ch, "legs", f.waist + .02, an, top, off=.022, legs=(r[1] + .022, max(r[2] + .020, .064 * k ** .5)), mat=material("cloth")); Wd.bodice(ch, "body", f.hip + .000 * k, f.neck - .030 * k, top, off=.034, n=16, bones=("hips", "spine", "chest", "clavicle.L", "clavicle.R")); Wd.shell(ch, "yoke", ["chest", "clavicle.L", "clavicle.R", "upperarm.L", "upperarm.R", "neck"], top, material("cloth"), .020, 12, zmin=f.neck - .110 * k, zmax=f.neck + .030); long_sleeves(ch, "arm", top, loose=.015, cuff=trim); Wd.panel(ch, "tummy", f.hip + .050 * k, f.neck - .060 * k, .082 * k, trim, off=.036, taper=.86, mat=material("cloth"), round_=1.6); shoes(ch, "foot", top, trim, top, scale=k ** .6, laces=False)
    if tail:
        s = Wd.torso_section(ch, [f.hip + .03])[0]; v, g = sphere_geo(24); o = merged(ch.name + "_tail", [(v * .045 * k + [0, s[2] + s[1] + .050, f.hip + .045], g, trim)], material("cloth"), coll=ch.coll); ch.rig.attach(o, "hips"); ch.objects[o.name] = o


def raincoat(ch, top="#ffc21f", trim="#ffe07a", boot="#e2342c", boot_rim="#ffffff", under="#3a6fd0"):
    """Shiny swinging raincoat with toggles and rubber boots."""
    f = Fit(ch); k = f.k; Wd.cover(ch, sleeve=1.2, leg=.97); cover_arms(ch); R = material("rubber"); Wd.bodice(ch, "body", f.waist - .02 * k, f.neck - .035 * k, top, off=.034, n=14, mat=R, bones=("spine", "chest", "clavicle.L", "clavicle.R")); Wd.shell(ch, "yoke", ["chest", "clavicle.L", "clavicle.R", "upperarm.L", "upperarm.R", "neck"], top, R, .020, 12, zmin=f.neck - .110 * k, zmax=f.neck + .026); long_sleeves(ch, "arm", top, loose=.018, mat=R, cuff=trim); Wd.collar(ch, "collar", trim, r=.017, z=.020, grow=.012)
    Wd.skirt(ch, "skirt", f.waist + .008, f.waist - .235 * k, .075 * k, top, pleats=8, ripple=.030, off=.034, bands=None, mat=R)
    for i, t in enumerate((.16, .50, .84)):
        z = mix(f.waist, f.neck - .03, t); q = Wd.torso_section(ch, [z])[0]; v, g = tube_geo(np.array([[-.026, 0, 0], [0, -.004, 0], [.026, 0, 0]]) * k, np.array([.006, .0085, .006]) * k ** .5, 10); o = merged(f"{ch.name}_toggle{i}", [(v + [0, q[2] - q[1] - .040, z], g, "#8a5a34")], material("wood"), coll=ch.coll); ch.rig.attach(o, "chest" if t > .4 else "spine"); ch.objects[o.name] = o
    tights(ch, under, boot=.215 * k); Wd.boots(ch, "boot", boot, "#ffffff", boot_rim, top=.215 * k ** .5, scale=k ** .5)


def dress(ch, top="#8e6bff", trim="#ffffff", motif="dots", second="#ffffff", size=.055, sash=None, shoe="#ffffff", shoe_trim="#ff6f91", tights_col=None, length=.225, flare=.115):
    """Party dress with puffed sleeves, printed swinging skirt and a sash."""
    f = Fit(ch); k = f.k; M = pattern_mat(motif, second, size); Wd.cover(ch, sleeve=.30, leg=.97 if tights_col else .12); Wd.bodice(ch, "body", f.waist - .012, f.neck - .030 * k, top, off=.024, n=14, mat=M, bones=("spine", "chest", "clavicle.L", "clavicle.R")); _pattern_uv(ch, "body"); Wd.shell(ch, "yoke", ["chest", "clavicle.L", "clavicle.R", "upperarm.L", "upperarm.R", "neck"], top, M, .012, 10, zmin=f.neck - .110 * k, zmax=f.neck + .028, attrs=_uv(ch))
    Wd.sleeve(ch, "sleeve", .42, lambda t: (.036 + .036 * np.sin(np.clip(t * 1.02, 0, 1) * np.pi) ** .75) * k ** .5, top, bands=[(0, top), (.86, trim)]); Wd.collar(ch, "collar", trim, r=.0125, z=.022, grow=.007); Wd.skirt(ch, "skirt", f.waist + .010, f.waist - length * k, flare * k, top, off=.026, mat=M); o = ch.objects["skirt"]; m, n = o["rings"]
    uv = o.data.attributes["uv"]; q = np.empty(len(uv.data) * (3 if uv.data_type == "FLOAT_VECTOR" else 2), np.float32); field = "vector"; uv.data.foreach_get(field, q); q = q.reshape(len(uv.data), -1); q[:, 0] *= round(1.05 * k / size) * size; q[:, 1] *= length * k; uv.data.foreach_set(field, q.ravel()); Wd.bodice(ch, "sash", f.waist - .016 * k, f.waist + .020 * k, sash or trim, off=.031, n=5, bones=("spine", "chest", "hips"))
    if tights_col:
        tights(ch, tights_col)
    else:
        socks(ch, bands=[(0, trim), (.30, "#ffffff")])
    shoes(ch, "shoe", shoe, "#ffffff", shoe_trim, scale=k ** .6, laces=False)


def cardigan(ch, top="#ff8f7a", under="#ffffff", bottom="#3b5b7a", trim="#fff1d6", bottoms="trousers", shoe="#8a5230", apron=None, motif=None):
    """Grown-up knitwear: soft cardigan with buttons over a light top, trousers, everyday shoes, optional apron."""
    f = Fit(ch); k = f.k; z0 = f.hip + .035 * k; cov = _bottom(ch, f, bottoms, bottom, mat=material("denim")); Wd.cover(ch, sleeve=1.2, leg=cov * .97); cover_arms(ch); Wd.bodice(ch, "body", z0, f.neck - .040 * k, top, off=.030, n=16, mat=pattern_mat(motif, trim, .06), bones=("hips", "spine", "chest", "clavicle.L", "clavicle.R")); _pattern_uv(ch, "body"); Wd.shell(ch, "yoke", ["chest", "clavicle.L", "clavicle.R", "upperarm.L", "upperarm.R", "neck"], top, material("cloth"), .017, 12, zmin=f.neck - .120 * k, zmax=f.neck + .012); long_sleeves(ch, "arm", top, loose=.012, cuff=trim); Wd.collar(ch, "collar", under, r=.017, z=.016, grow=.008)
    Wd.panel(ch, "front", z0 + .004, f.neck - .045 * k, .020 * k, trim, off=.033, mat=material("cloth"), round_=0.)
    for i, t in enumerate((.12, .34, .56, .78)):
        z = mix(z0, f.neck - .03, t); q = Wd.torso_section(ch, [z])[0]; Wd.button(ch, f"button{i}", (0, q[2] - q[1] - .045, z), .0115 * k ** .5, bottom, bone="chest" if t > .4 else "spine")
    if apron:
        M = material("cloth"); w = f.waist + .012 * k; Wd.panel(ch, "apron", f.hip - .055 * k, w, .128 * k, apron, off=.053, taper=.90, mat=M, round_=.9); Wd.panel(ch, "apronbib", w - .010, f.neck - .095 * k, .074 * k, apron, off=.052, taper=.80, mat=M, round_=.5)
        Wd.panel(ch, "apronband", w - .013 * k, w + .011 * k, .120 * k, bottom, off=.058, taper=1., mat=M, round_=0.); Wd.panel(ch, "apronpocket", f.hip - .015 * k, f.hip + .050 * k, .046 * k, bottom, off=.059, taper=1., mat=M, round_=.6)
        for sg in (1, -1):
            Wd.strap(ch, "apronstrap" + ("L" if sg > 0 else "R"), Wd.over_shoulder(ch, sg * .052 * k, f.neck - .105 * k, off=.036), .010 * k, apron, M)
    shoes(ch, "shoe", shoe, "#4b2c1a", shoe, scale=k ** .55, laces=False)


OUTFITS = dict(tee=tee, hoodie=hoodie, pyjamas=pyjamas, sleepsuit=sleepsuit, raincoat=raincoat, dress=dress, cardigan=cardigan)


def _skirt_hook(name, o):
    """Swinging bones for outfits with a skirt, measured on the body that wears it."""
    def hook(H, J):
        class C:                                                      # just enough of a character for Fit
            pass
        c = C(); c.J = J; k = (J["neck"][0][2] - J["hips"][0][2]) / .345; w = J["hips"][0][2] + .110 * k; L, fl = (.235, .075) if name == "raincoat" else (o.get("length", .225), o.get("flare", .115)); return Wd.skirt_bones(w, w - L * k, fl * k, .118 * k, .096 * k)(H, J)
    return hook


def resolve(sheet):
    """Turn an outfit name in a sheet into the function the builder calls."""
    s = dict(sheet); d = s.get("outfit")
    if isinstance(d, (str, dict)):
        o = dict(style=d) if isinstance(d, str) else dict(d); name = o.pop("style")
        if name not in OUTFITS:
            raise KeyError(f"unknown outfit '{name}'. Known: {', '.join(OUTFITS)}")
        s["outfit"] = [lambda ch, fn=OUTFITS[name], o=o: fn(ch, **o)]; s["bones"] = [b for b in s.get("bones", []) if "skirt_bones" not in getattr(b, "__qualname__", "")] + ([_skirt_hook(name, o)] if name in ("raincoat", "dress") else [])
    return s
