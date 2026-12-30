import numpy as np
from . import kit as K
from ..core.geo import merged, mesh, set_matrix, sphere_geo
from ..core.materials import material
from ..animation.ease import back
from ..core.mathx import Rx, Ry, Rz, S, T, hex_rgb, mix, pi, smoothstep

SETS = {}
GREENS = dict(summer=("#3c9430", "#a4e04a"), spring=("#52a63c", "#c2ea66"), autumn=("#c4571c", "#ffc23c"), blossom=("#e87aa8", "#ffd3e4"), winter=("#86b5a8", "#ffffff"), candy=("#3bbfa3", "#a8f0c8"))
LAWN = dict(summer=("#76bd38", "#a9d96c"), spring=("#86cc45", "#bfe57c"), autumn=("#a9b13c", "#d8c867"), blossom=("#86cc45", "#cbe58c"), winter=("#eef5fa", "#dfeaf5"), candy=("#7fe0b0", "#ffd0ec"))
SEASONS = tuple(LAWN)


class Set:
    """A place: objects, where people can stand, and what moves by itself. ticks run in every frame; fits run once when everybody is there, to adapt something to the people."""

    def __init__(self, name, indoor=False, light="morning"):
        self.name, self.indoor, self.light = name, indoor, light; self.ticks, self.fits, self.marks, self.parts, self.lamps = [], [], {"center": (0, 0)}, {}, []; self.ground = lambda x, y: 0 * np.asarray(x, float); self.wind = 1.

    def tick(self, t, beat=0.):
        for f in self.ticks:
            f(t, beat)

    def z(self, x, y): return float(np.asarray(self.ground(np.array([float(x)]), np.array([float(y)])))[0])

    def add(self, key, obj):
        self.parts[key] = obj; return obj


def register(name, **info):
    def deco(fn):
        SETS[name] = dict(fn=fn, doc=(fn.__doc__ or "").strip(), **info); return fn
    return deco


def build(name, seed=0, season="summer", detail=1., **kw):
    if name not in SETS:
        raise KeyError(f"unknown set '{name}'. Known: {', '.join(SETS)}")
    return SETS[name]["fn"](seed=seed, season=season, detail=detail, **kw)


def spin(obj, base, axis, speed):
    def f(t, b): set_matrix(obj, base @ axis(t * speed))
    return f


def turn_parts(s, grp):
    """Animate what a prop says about itself: fans spin, swings swing."""
    for i, o in enumerate(grp.children_recursive):
        base = np.array(o.matrix_basis)
        if o.get("spin"):
            s.ticks.append(spin(o, base, Ry, 1.1))
        if o.get("swing"):
            s.ticks.append(lambda t, b, o=o, base=base, k=i: set_matrix(o, base @ Rx(.32 * np.sin(t * 2.1 + k * 1.3))))


def lawn(s, height, box, seed, season, detail, keep=None, flowers=True, near=(-7, 7, -7, 9), paint=None, mat=None):
    """Ground with thick grass near the camera, flowers and clover."""
    rg = np.random.RandomState(seed + 100); g, far = LAWN[season]; s.ground = height; s.add("ground", K.terrain(height, box, .5, g, far, mat, paint)); ok = keep or (lambda x, y: np.ones(len(x), bool)); c = [mix(hex_rgb(g), hex_rgb("#eaff9a"), .06), mix(hex_rgb(g), hex_rgb("#eaff9a"), .46)]
    if season != "winter":
        x0, x1, y0, y1 = near; P = K.spread(rg, int(15000 * detail * (x1 - x0) * (y1 - y0) / 182), near, ok); Q = K.spread(rg, int(9000 * detail), (x0 * 2.2, x1 * 2.2, y1, y1 + 16), ok); P = np.concatenate([P, Q]); far_ = smoothstep(y1 - 2, y1 + 8, P[:, 1]); protos = [K.tuft(i, .070, 13, c, .0125) for i in range(4)]; K.scatter("grass", protos, np.c_[P, height(P[:, 0], P[:, 1]) - .004], rg.rand(len(P)) * 6.28, rg.uniform(.65, 1.25, len(P)) * (1 + .9 * far_), rg.randint(0, 4, len(P)), wind=.10 * s.wind)
    if flowers and season not in ("winter",):
        rg = np.random.RandomState(seed + 200)            # own dice: the same flowers at every quality, so a check on the preview holds for the final
        cols = [("daisy", "#ffffff"), ("daisy", "#ffd1e6"), ("tulip", "#ff5a6e"), ("tulip", "#ffc53d"), ("daisy", "#c9a6ff")]; protos = [K.flower(k, q, .20 + .03 * i, i) for i, (k, q) in enumerate(cols)]; C = K.spread(rg, 60, (near[0] * 1.3, near[1] * 1.3, .9, near[3] + 5), ok, 1.); P = np.concatenate([q + rg.normal(0, .30, (rg.randint(3, 8), 2)) for q in C]); P = P[ok(P[:, 0], P[:, 1])]; front = K.spread(rg, 40, (near[0], near[1], near[2] + .3, -1.8), ok); P = np.concatenate([P, front]); K.scatter("flowers", protos, np.c_[P, height(P[:, 0], P[:, 1])], rg.rand(len(P)) * 6.28, rg.uniform(.75, 1.2, len(P)), rg.randint(0, len(cols), len(P)), wind=.07 * s.wind)


def woods(s, height, pts, season, seed, h=(2.6, 4.2), fruit=None, kinds=("round", "cloud", "tall"), detail=1.):
    rg = np.random.RandomState(seed + 7); protos = [K.tree(seed * 10 + i, 3.2, kinds[i % len(kinds)], GREENS[season], fruit if i == 0 else None, detail) for i in range(min(4, max(2, len(kinds) + 1)))]; pts = np.asarray(pts, float); n = len(pts); K.scatter("trees", protos, np.c_[pts, height(pts[:, 0], pts[:, 1]) - .03], rg.rand(n) * 6.28, rg.uniform(*h, n) / 3.2, rg.randint(0, len(protos), n), wind=.012 * s.wind)


def bushes(s, height, pts, season, seed, scale=(.8, 1.4)):
    rg = np.random.RandomState(seed + 9); protos = [K.bush(seed + i, .42, GREENS[season], ("#ff5a6e", None, "#ffffff")[i]) for i in range(3)]; pts = np.asarray(pts, float); n = len(pts); K.scatter("bushes", protos, np.c_[pts, height(pts[:, 0], pts[:, 1]) - .02], rg.rand(n) * 6.28, rg.uniform(*scale, n), rg.randint(0, 3, n), wind=.02 * s.wind)


def clouds(s, seed, n=7, y=60., drift=.25):
    rg = np.random.RandomState(seed + 3); objs = [K.cloud(seed + i, rg.uniform(6, 11)) for i in range(4)]; P = np.stack([np.linspace(-52, 52, n) + rg.normal(0, 4, n), rg.uniform(y, y + 18, n), rg.uniform(13, 27, n)], 1); o = K.scatter("clouds", objs, P, rg.normal(0, .15, n), rg.uniform(.7, 1.3, n), rg.randint(0, 4, n)); s.add("clouds", o); s.ticks.append(lambda t, b: setattr(o, "location", (t * drift, 0, 0)))


def hills(x, y, seed=0, flat=9., h=3.2): return smoothstep(flat, flat + 34, y) * (h * (.65 + .35 * np.sin(x * .085 + seed) * np.cos(x * .037 + 1.3 * seed)) + 1.5 * np.sin(x * .19 + y * .06 + seed)) + smoothstep(11, 30, np.abs(x)) * 1.1 + .035 * np.sin(x * .9 + seed) * np.sin(y * .7)


@register("farm", tags="outdoor farm barn fields animals", indoor=False)
def farm(seed=0, season="summer", detail=1., fruit="#ff4a3d", sun=False, sunrise=None, sun_at=(-6.5, 34, 8.5)):
    """Barn, silo, windmill, orchard, white fence and a winding path between flower-filled lawns."""
    s = Set("farm", light="morning"); H = lambda x, y: hills(np.asarray(x, float), np.asarray(y, float), seed); t = np.linspace(-8, 14, 60); path = np.stack([1.5 * np.sin(t * .28 + .8) + 1.1 + .24 * np.maximum(t - 3, 0) - 1.6 * smoothstep(3, 13, t), t], 1); on = lambda x, y, m=.75: np.abs(x - np.interp(y, path[:, 1], path[:, 0])) > np.where(y > 13.5, -1, m); by, bx = 14.5, 1.0; keep = lambda x, y: on(x, y) & ~((np.abs(x - bx - 1.) < 5.2) & (np.abs(y - by - 2.7) < 3.4))
    lawn(s, H, (-70, 70, -9, 90), seed, season, detail, keep); s.add("path", K.ribbon(path, 1.35, "#e9c48c", H, edge=.05, seed=seed)); barn = K.barn(); K.place(barn, (bx, by, H(bx, by) - .05), -6); s.add("barn", barn); K.place(K.silo(), (bx + 4.2, by + 2.2, H(bx + 4, by + 2) - .1)); wm = K.windmill(); K.place(wm, (-7.8, 15.5, H(-7.8, 15.5) - .05), 12); turn_parts(s, wm)
    f = np.array([(-15., 8.2), (-1.3, 8.2)]); g = np.array([(3.3, 8.2), (16., 8.2)]); s.add("fence", K.fence(f, height=H)); K.fence(g, height=H); rg = np.random.RandomState(seed); woods(s, H, [(-5.6, 11.5), (-10.5, 12.), (8.6, 12.2), (11.8, 11.), (14.5, 16)] + [tuple(p) for p in K.spread(rg, 90, (-48, 48, 22, 62), None, 4.)], season, seed, fruit=fruit, detail=detail); bushes(s, H, [(-3.4, 8.9), (-6.6, 9.), (5.4, 9.1), (9.4, 9.0), (-9.6, 8.9), (-2.2, 13.6), (6.4, 13.2)], season, seed)
    for i, (x, y, a) in enumerate(((-4.6, 6.6, 25), (-5.7, 7.1, -20), (6.2, 6.9, 70))):
        K.place(K.hay("round"), (x, y, H(x, y)), a, .95)
    K.place(K.hay("square"), (-3.6, 6.3, H(-3.6, 6.3)), 12); pk = K.pumpkin(); q = np.array([(4.6, 6.4), (5.1, 6.1), (4.9, 6.9), (-3.1, 5.9)]); K.scatter("pumpkins", [pk], np.c_[q, H(q[:, 0], q[:, 1])], [0, 1, 2, 3], [1.1, .8, .9, .75]); clouds(s, seed); s.marks.update(left=(-1.1, 0), right=(1.1, 0), back_left=(-2.2, 1.6), back_right=(2.2, 1.6), barn_door=(1.1, 12.6), path=(1.4, 5.))
    if sun:
        o, p = K.sun_face(2.6); s.add("sun", o); s.parts["sun_rays"] = p["rays"]; s.parts["sun_face"] = p["face"]; K.place(o, sun_at); home = np.array(o.matrix_basis)
        if sunrise:                                   # comes up from behind the hills between two beats
            s.ticks.append(lambda t, b: set_matrix(o, T(0, 0, -9. * (1 - back(np.clip((b - sunrise[0]) / (sunrise[1] - sunrise[0]), 0, 1)))) @ home))
        base = np.array(p["rays"].matrix_basis); s.ticks.append(lambda t, b: set_matrix(p["rays"], base @ Ry(.35 * t) @ S(1 + .05 * np.sin(b * 2 * pi))))
    return s


@register("garden", tags="outdoor flowers vegetables", indoor=False)
def garden(seed=0, season="spring", detail=1.):
    """Cottage garden: flower borders, vegetable beds, a picket fence and a little house."""
    s = Set("garden", light="morning"); H = lambda x, y: hills(np.asarray(x, float), np.asarray(y, float), seed + 2, 12., 2.4) * .8; beds = [(-3.6, 4.2), (-1.2, 4.6), (1.4, 4.6), (3.9, 4.2)]; keep = lambda x, y: ~np.any([(np.abs(x - a) < .95) & (np.abs(y - b) < .75) for a, b in beds], 0) & ~((np.abs(x - 6.5) < 2.2) & (np.abs(y - 11.5) < 2.4)); lawn(s, H, (-60, 60, -9, 80), seed, season, detail, keep); rg = np.random.RandomState(seed); from ..core.geo import box_geo
    for i, (x, y) in enumerate(beds):
        merged("bed", [(*box_geo((x, y, .10), (1.8, 1.3, .22), .03, 2), "#b5793f"), (*box_geo((x, y, .19), (1.62, 1.12, .10), .03, 2), "#6b4226")], material("wood")); k = i % 3; q = np.stack(np.meshgrid(np.linspace(-.6, .6, 5), np.linspace(-.36, .36, 3)), -1).reshape(-1, 2) + (x, y) + rg.normal(0, .02, (15, 2)); pr = [K.flower("tulip", ("#ff5a6e", "#ffc53d", "#b07ff0", "#ff8f3a")[i], .3, i)] if k != 1 else [K.bush(i, .16, ("#3a8f2a", "#9fdc4a"))]; K.scatter(f"plants{i}", pr, np.c_[q, np.full(15, .23)], rg.rand(15) * 6, rg.uniform(.85, 1.15, 15), wind=.06)
    K.place(K.house(seed + 5), (6.5, 10.4, H(6.5, 10.4) - .03), -14); s.add("fence", K.fence([(-14, 8.), (4.2, 8.)], .62, height=H)); sf = K.flower("sunflower", "#ffc21f", 1.25, 3); q = np.stack([np.linspace(-7, -3.6, 8) + rg.normal(0, .08, 8), np.full(8, 7.4)], 1); K.scatter("sunflowers", [sf], np.c_[q, H(q[:, 0], q[:, 1])], rg.normal(0, .3, 8), rg.uniform(.85, 1.15, 8), wind=.04); woods(s, H, [(-6.8, 11), (-11, 12.5), (-1, 12), (11.5, 13)] + [tuple(p) for p in K.spread(rg, 60, (-45, 45, 24, 55), None, 4.5)], "blossom" if season == "spring" else season, seed, detail=detail); bushes(s, H, [(3.2, 9), (-2., 9.2), (-4.8, 9.2), (9.6, 9)], season, seed); clouds(s, seed + 5); K.place(K.bucket("#c8ced4"), (-2.4, 2.9, H(-2.4, 2.9)), 20, 1.2); s.marks.update(left=(-1.1, 0), right=(1.1, 0), beds=(0, 3.4)); return s


@register("park", tags="outdoor trees path bench", indoor=False)
def park(seed=0, season="summer", detail=1.):
    """City park with a curving path, benches, lamp posts and a pond."""
    s = Set("park", light="noon"); pond = (-5.4, 7.6); H = lambda x, y: hills(np.asarray(x, float), np.asarray(y, float), seed + 4, 13., 2.) * .8 - .30 * np.exp(-(((np.asarray(x, float) - pond[0]) / 2.4) ** 2 + ((np.asarray(y, float) - pond[1]) / 1.5) ** 2) ** 2); t = np.linspace(-1, 1, 70); path = np.stack([t * 17, 3.4 + 2.2 * np.sin(t * 2.2) ** 2 * np.sign(t + .001) * .9 + .6 * t], 1); keep = lambda x, y: (np.abs(y - np.interp(x, path[:, 0], path[:, 1])) > .95) & ((((x - pond[0]) / 2.3) ** 2 + ((y - pond[1]) / 1.4) ** 2) > 1); lawn(s, H, (-60, 60, -9, 80), seed, season, detail, keep); s.add("path", K.ribbon(path, 1.7, "#eed3a4", H, edge=.03)); a = np.arange(48) * 2 * pi / 48; mesh("pond", np.concatenate([np.stack([pond[0] + 2.35 * np.cos(a), pond[1] + 1.45 * np.sin(a), 0 * a - .06], 1), [(*pond, -.06)]]), np.stack([np.arange(48), (np.arange(48) + 1) % 48, np.full(48, 48)], 1), "#57b7dc", material("water")); rg = np.random.RandomState(seed); q = np.stack([pond[0] + 2.45 * np.cos(a[::3]), pond[1] + 1.52 * np.sin(a[::3])], 1) + rg.normal(0, .07, (16, 2)); K.scatter("stones", [K.rock(i) for i in range(3)], np.c_[q, H(q[:, 0], q[:, 1]) - .02], rg.rand(16) * 6, rg.uniform(.6, 1.2, 16), rg.randint(0, 3, 16))
    for x, y, yaw in ((-1.9, 6.1, 0), (4.6, 7.4, -8)):
        K.place(K.bench(), (x, y, H(x, y)), yaw)
    for x, y in ((1.2, 6.6), (8.2, 7.6), (-9.2, 4.6)):
        s.lamps.append((x, y, H(x, y) + 2.9)); K.place(K.lamp_post(), (x, y, H(x, y)))
    woods(s, H, [(-8.8, 11), (-3.2, 10.5), (2.9, 11.5), (7., 11), (12, 10), (-13, 9)] + [tuple(p) for p in K.spread(rg, 90, (-45, 45, 18, 55), None, 3.6)], season, seed, detail=detail); bushes(s, H, [(3, 8.4), (-.2, 8.8), (6.4, 9.2), (-11, 7.4)], season, seed); clouds(s, seed + 2); s.marks.update(left=(-1.1, 0), right=(1.1, 0), bench=(-1.9, 5.7), path=(0, 3.4)); return s


@register("playground", tags="outdoor slide swing seesaw sandbox", indoor=False)
def playground(seed=0, season="summer", detail=1.):
    """Bright playground with slide, swings, seesaw and sandbox on soft ground."""
    s = Set("playground", light="noon"); H = lambda x, y: hills(np.asarray(x, float), np.asarray(y, float), seed + 6, 13., 2.) * .8; e = lambda x, y: ((x - .2) / 6.6) ** 2 + ((y - 4.6) / 3.4) ** 2; keep = lambda x, y: e(x, y) > 1.03; soft = lambda X, Y, C: np.where((e(X, Y) < 1.)[:, None], hex_rgb("#f7b267"), C); lawn(s, H, (-60, 60, -9, 80), seed, season, detail, keep); a = np.arange(96) * 2 * pi / 96; q = np.linspace(0, 1, 16)[:, None]; X, Y = (.2 + 6.6 * q * np.cos(a)).ravel(), (4.6 + 3.4 * q * np.sin(a)).ravel(); mesh("softground", np.stack([X, Y, H(X, Y) + .055 - .05 * (np.repeat(q[:, 0], 96) > .995)], 1), K.grid_faces(16, 96), "#ff9f6b", material("rug")); K.place(K.slide(), (-3.6, 6.0, .02), 32); sw = K.swing(); K.place(sw, (2.9, 6.6, .02), -12); turn_parts(s, sw); K.place(K.seesaw(), (-.4, 6.9, .02), 10); K.place(K.sandbox(), (4.6, 3.5, .02), 8, .9); K.place(K.bucket("#4fb7f0"), (3.6, 2.6, .02)); K.place(K.ball(.2), (-1.9, 2.7, .22), 30); rg = np.random.RandomState(seed); s.add("fence", K.fence([(-15, 9.4), (15, 9.4)], .66, "#ffffff", height=H)); woods(s, H, [(-7.4, 11), (-2.6, 11.4), (3.4, 11.2), (8.4, 11.6), (-12, 11.5), (13, 12)] + [tuple(p) for p in K.spread(rg, 70, (-45, 45, 20, 55), None, 4.)], season, seed, detail=detail); bushes(s, H, [(-5, 10), (.4, 10.2), (5.8, 10), (10, 10)], season, seed); clouds(s, seed + 1); s.marks.update(left=(-1.1, 0), right=(1.1, 0), slide=(-2.4, 3.9), swing=(2.9, 5.2), sandbox=(4.6, 2.2)); return s


@register("street", tags="outdoor road cars houses town", indoor=False)
def street(seed=0, season="summer", detail=1., cars=True, wet=False, rainbow=False):
    """Friendly town street: road, pavement, colourful houses and passing cars. wet: shining after rain with puddles; rainbow: over the roofs."""
    s = Set("street", light="morning"); from ..core.geo import box_geo; H = lambda x, y: 0 * np.asarray(x, float) + smoothstep(16, 40, np.asarray(y, float)) * 3.; keep = lambda x, y: ((y > 7.4) & (y < 9.2)) | (y > 12.5); lawn(s, H, (-70, 70, -14, 70), seed, season, detail, keep, flowers=False, near=(-9, 9, 7, 9.2)); stone = np.random.RandomState(seed + 9); slab = [(*box_geo((x + .62 * (j % 2), y, .066), (1.215, 1.215, .036), .014, 2), K.blend("#e6ddcf", "#cfc3b4", stone.rand())) for j, y in enumerate(np.arange(1.62, -11, -1.24)) for x in np.arange(-13.6, 13.7, 1.24)]; road = [(*box_geo((0, 4.4, -.02), (140, 3.8, .06), .01, 1), "#69707c"), (*box_geo((0, -4.9, -.01), (140, 14.6, .15), .03, 2), "#b9ad9f"), (*box_geo((0, 6.95, .0), (140, 1.2, .16), .03, 2), "#e3dccf")] + [(*box_geo((x, 4.4, .012), (1.2, .12, .01), .002, 1), "#ffffff") for x in np.arange(-40, 40, 2.4)]; merged("road", road + slab, material("wet" if wet else "matte")); s.ground = lambda x, y: np.where((np.asarray(y, float) > -12.) & (np.asarray(y, float) < 2.4), .084, H(x, y))
    for i, x in enumerate(np.arange(-13.5, 14, 4.5)):
        K.place(K.house(seed + i), (x, 9.6, 0), 0, 1 + .06 * ((i * 7 + seed) % 3 - 1))
    rg = np.random.RandomState(seed); woods(s, H, [(x + 2.25, 8.4) for x in np.arange(-13.5, 12, 9.)] + [tuple(p) for p in K.spread(rg, 60, (-45, 45, 20, 50), None, 4.)], season, seed, h=(2., 2.7), detail=detail); clouds(s, seed + 4)
    for x in (-6.8, 2.2, 11):
        s.lamps.append((x, 6.6, 2.9)); K.place(K.lamp_post(), (x, 6.6, .08))
    if wet:
        for i, (x, y, r) in enumerate(((-1.12, -.50, .50), (.98, -.70, .56), (.15, 1.2, .42), (-3.3, .7, .60), (3.4, .6, .55), (-.35, -3.3, .60), (2.9, -2.6, .50), (-2.6, 3.4, .7), (4.9, 4.9, .8))):
            K.place(K.puddle(r, seed + i), (x, y, .085 if y < 2.4 else .014))
        s.marks.update(puddle_left=(-1.12, -.50), puddle_right=(.98, -.70))
    if rainbow:
        K.place(K.rainbow(17., .8), (2.5, 34, -2.))
    if cars:
        for k, (col, y, v, x0) in enumerate((("#ff5a4e", 3.5, 2.6, -14.), ("#3f8fe8", 5.3, -3.0, 13.))):
            c = K.car(col); s.add(f"car{k}", c); wh = [(o, np.array(o.matrix_basis)) for o in c.children if o.get("wheel")]

            def go(t, b, c=c, y=y, v=v, x0=x0, wh=wh):
                x = (x0 + v * t + 22) % 44 - 22; set_matrix(c, T(x, y, .02 + .012 * abs(np.sin(t * 9))) @ Rz(pi / 2 * (1 if v > 0 else -1)))
                for o, m in wh:
                    set_matrix(o, m @ Rx(abs(v) * t / o["wheel"]))
            s.ticks.append(go)
    s.marks.update(left=(-1.1, 0), right=(1.1, 0), crossing=(0, 2.2)); return s


@register("bedroom", tags="indoor night sleep bed", indoor=True)
def bedroom(seed=0, season="summer", detail=1., wall="#a9cdf2", floor="#d9a066"):
    """Cosy bedroom with a bed, window, bookshelf, rug and toys."""
    s = Set("bedroom", True, "indoor_day"); K.room(7.4, 4.6, 3.1, wall, "#ffffff", floor, "stars", True, "#dcebff"); K.place(K.curtains(2.5, 2.68, 1.8, 4.6, "#ffd257"), (0, 0, 0)); s.add("bed", K.place(K.bed("#ff8fa3" if seed % 2 else "#5aa9ee"), (2.35, 3.15, 0), 0)); K.place(K.shelf(1.5, 1.5, seed), (-2.5, 4.36, 0)); K.place(K.rug(1.35), (-.2, 1.1, .0)); K.place(K.blocks(seed), (-1.9, 2.6, 0), 15); K.place(K.ball(.17), (1.15, 2.2, .17), 40); K.place(K.table(.55, .45, .5, "#ffffff"), (1.35, 4.15, 0)); lamp = K.place(K.lamp_post(.32), (1.35, 4.15, .53), 0, .62); s.lamps.append((1.35, 4.05, 1.05)); s.add("lamp", lamp); from ..core.geo import tube_geo; x = np.linspace(-3.4, 3.4, 40); z = 2.86 - .22 * np.abs(np.sin(x * 1.4)); parts = [(*tube_geo(np.stack([x, 0 * x + 4.52, z], 1), np.full(40, .008), 6), "#ffffff")]
    for i in range(1, 39, 2):
        c = ("#ff6b5e", "#ffc53d", "#4fb7f0", "#66c454", "#b07ff0")[i // 2 % 5]; parts.append((np.array([(x[i] - .08, 4.5, z[i]), (x[i] + .08, 4.5, z[i]), (x[i], 4.5, z[i] - .17)]), np.array([[0, 1, 2]]), c))
    merged("bunting", parts, material("cloth")); H = lambda x, y: 0 * np.asarray(x, float) - .6; K.terrain(H, (-30, 30, 9, 50), 2.); woods(s, H, [(-3, 14), (2, 16), (5, 13)], season, seed, detail=.6); s.marks.update(left=(-.9, .4), right=(.9, .4), bed=(1.5, 2.2), window=(0, 3.6)); return s


@register("nursery", tags="indoor baby toys", indoor=True)
def nursery(seed=0, season="summer", detail=1.):
    """Soft pastel playroom for toddlers with a cot, toys and a hanging mobile."""
    s = Set("nursery", True, "indoor_day"); from ..core.geo import box_geo, tube_geo; K.room(7.2, 4.4, 3., "#ffe3ea", "#ffffff", "#e8c39a", "dots", True, "#ffffff"); K.place(K.curtains(2.5, 2.68, 1.8, 4.4, "#b9e4d0"), (0, 0, 0)); p = [(*box_geo((0, y, .34), (1.3, .04, .06), .02, 2), "#ffffff") for y in (-.36, .36)] + [(*box_geo((0, y, .86), (1.34, .05, .06), .02, 2), "#ffffff") for y in (-.36, .36)] + [(*tube_geo([(x, y, .34), (x, y, .86)], [.014] * 2, 8), "#ffffff") for y in (-.36, .36) for x in np.linspace(-.58, .58, 9)] + [(*box_geo((x, 0, .50), (.05, .78, .95), .03, 3), "#ffffff") for x in (-.66, .66)] + [(*box_geo((0, 0, .42), (1.24, .68, .14), .05, 4), "#bfe3f5")]; K.place(merged("cot", p, material("paint")), (2.3, 3.5, 0), -8); K.place(K.shelf(1.4, 1.1, seed + 3), (-2.6, 4.15, 0)); K.place(K.rug(1.45, ("#b9e4d0", "#ffffff", "#ffd9e2", "#fff3c9")), (-.1, 1.1, 0)); K.place(K.blocks(seed + 1, 8, .18), (-2.1, 2.5, 0), -10); K.place(K.ball(.2, ("#ffb3c4", "#ffffff", "#a9d8f2", "#ffffff", "#ffe08a", "#ffffff")), (1.2, 2.4, .2), 10); mob = [(*tube_geo([(0, 0, 0), (0, 0, -.35)], [.008] * 2, 6), "#ffffff"), (*tube_geo([(-.3, 0, -.35), (.3, 0, -.35)], [.012] * 2, 6), "#e8b06a"), (*tube_geo([(0, -.3, -.35), (0, .3, -.35)], [.012] * 2, 6), "#e8b06a")]
    for k, (x, y) in enumerate(((-.3, 0), (.3, 0), (0, -.3), (0, .3))):
        mob += [(*tube_geo([(x, y, -.35), (x, y, -.62)], [.004] * 2, 5), "#ffffff"), (*sphere_geo(18, .075, (x, y, -.68)), ("#ffe08a", "#a9d8f2", "#ffb3c4", "#b9e4d0")[k])]
    m = merged("mobile", mob, material("plastic")); s.ticks.append(spin(m, T(2.3, 3.4, 2.6), Rz, .5)); s.marks.update(left=(-.9, .4), right=(.9, .4), cot=(1.6, 2.6)); return s


@register("classroom", tags="indoor school learn letters", indoor=True)
def classroom(seed=0, season="summer", detail=1.):
    """Sunny classroom with a blackboard, small tables and an alphabet wall."""
    s = Set("classroom", True, "indoor_day"); from ..core.geo import box_geo; K.room(8.6, 5.4, 3.2, "#fff0c9", "#ffffff", "#cf9a63", "stripes", False, "#ffe7ad"); merged("board", [(*box_geo((0, 5.33, 1.72), (3.5, .06, 1.5), .02, 2), "#c98a45"), (*box_geo((0, 5.29, 1.72), (3.26, .05, 1.28), .01, 1), "#2f7a5c"), (*box_geo((0, 5.22, .98), (3.3, .14, .05), .015, 2), "#c98a45")], material("matte"))
    from .text import letters
    for i, ch in enumerate("ABC123"):
        o = letters(ch, .42, .02, "#fffdf3"); K.place(o, (-1.25 + i * .5, 5.24, 1.62 + .05 * (-1) ** i), 0)
    C = ["#ff6b5e", "#ffc53d", "#4fb7f0", "#66c454", "#b07ff0", "#ff9ecb", "#ff8f3a"]
    for i in range(7):
        merged("card", [(*box_geo((-3.6 + i * 1.2, 5.36, 2.86), (.52, .02, .40), .03, 2), C[i])], material("paint")); K.place(letters("ABCDEFG"[i], .26, .012, "#ffffff"), (-3.6 + i * 1.2, 5.33, 2.77), 0)
    for i, (x, y) in enumerate(((-2.9, 3.1), (2.9, 3.1), (-3.0, 1.0), (3.0, 1.0))):
        K.place(K.table(1.2, .7, .5, "#ffffff"), (x, y, 0)); K.place(K.chair(C[i]), (x - .28, y + .62, 0)); K.place(K.chair(C[i + 2]), (x + .3, y + .62, 0)); K.place(K.blocks(seed + i, 3, .10), (x - .2, y, .53), 20 * i)
    K.place(K.shelf(1.5, 1.2, seed), (-3.3, 5.1, 0)); K.place(K.shelf(1.5, 1.2, seed + 4), (3.3, 5.1, 0)); K.place(K.rug(1.3), (0, 1.5, 0)); s.marks.update(left=(-.9, .6), right=(.9, .6), board=(-1.6, 4.4)); return s


@register("fantasy", tags="outdoor magic candy night stars rainbow", indoor=False)
def fantasy(seed=0, season="candy", detail=1.):
    """Dreamland of giant mushrooms, a rainbow, glowing stars and candy-coloured hills."""
    s = Set("fantasy", light="dream"); H = lambda x, y: hills(np.asarray(x, float), np.asarray(y, float), seed + 1, 8., 4.6) * 1.1; rg = np.random.RandomState(seed); lawn(s, H, (-60, 60, -9, 80), seed, "candy", detail); q = np.array([(-3.6, 4.6), (3.9, 5.4), (-6.4, 7.6), (6.8, 8.4), (-2.4, 8.4), (2.2, 9.4), (-9, 10), (9.6, 11)]); K.scatter("mushrooms", [K.mushroom(i, 1., c) for i, c in enumerate(("#ff5a6e", "#b07ff0", "#4fc3f0", "#ff9f43"))], np.c_[q, H(q[:, 0], q[:, 1]) - .03], rg.rand(8) * 6, np.array([1.5, 1.9, 2.6, 2.2, 1.0, 1.3, 3.1, 2.8]), np.arange(8) % 4); p = K.spread(rg, 40, (-9, 9, .9, 9), None, .8); K.scatter("minis", [K.mushroom(i, .22, c) for i, c in enumerate(("#ff8fb8", "#ffd257", "#7fd8ff"))], np.c_[p, H(p[:, 0], p[:, 1])], rg.rand(len(p)) * 6, rg.uniform(.6, 1.2, len(p)), rg.randint(0, 3, len(p))); K.place(K.rainbow(17, .8), (0, 42, 1.)); woods(s, H, [tuple(k) for k in K.spread(rg, 60, (-45, 45, 14, 50), None, 5.)], "blossom", seed, kinds=("round", "cloud"), detail=detail); stars = K.star(.16); n = 46; P = np.stack([rg.uniform(-14, 14, n), rg.uniform(7, 24, n), rg.uniform(2.6, 9, n)], 1); o = K.scatter("stars", [stars], P, rg.rand(n), rg.uniform(.5, 1.6, n)); s.ticks.append(lambda t, b: setattr(o, "location", (0, 0, .12 * np.sin(t * 1.3)))); clouds(s, seed); s.marks.update(left=(-1.1, 0), right=(1.1, 0)); return s


@register("stage", tags="indoor show dance lights simple", indoor=True)
def stage(seed=0, season="summer", detail=1., col="#8fd0f5", floor="#ffd98a"):
    """Plain rounded backdrop for dance tests, thumbnails and character sheets."""
    s = Set("stage", True, "studio"); u = np.linspace(-9, 9, 40); t = np.r_[np.linspace(-6, 3.4, 12), 3.4 + 1.6 * np.sin(np.linspace(.1, pi / 2, 12)), np.full(8, 5.)]; z = np.r_[np.zeros(12), 1.6 - 1.6 * np.cos(np.linspace(.1, pi / 2, 12)), np.linspace(2., 9., 8)]; V = np.stack([np.tile(u, len(t)), np.repeat(t, 40), np.repeat(z, 40)], 1); c = mix(hex_rgb(floor), hex_rgb(col), smoothstep(.0, 1.5, V[:, 2])[:, None]); s.add("cove", mesh("cove", V, K.grid_faces(len(t), 40, wrap=False)[:, ::-1], c, material("matte"))); s.marks.update(left=(-1.1, 0), right=(1.1, 0)); return s


from . import places, rides  # noqa: E402,F401  registers kitchen, bathroom, beach and the bus
