"""More places children's songs need: a kitchen, a bathroom and a beach. Same rules as sets.py: people stand around (0, 0)."""
import numpy as np
from . import kit as K
from .kit import blend
from .sets import Set, clouds, register, woods
from ..core.geo import box_geo, cyl_geo, grid_faces, merged, mesh, set_matrix, sphere_geo, tube_geo
from ..core.materials import material
from ..core.mathx import Rx, Ry, Rz, S, T, apply, bezier, hex_rgb, mix, pi, smoothstep


# ---- helpers for rooms
def tiles(w, y0, y1, a, b, size=.5):
    """Chequered floor just above the boards."""
    X, Y = np.meshgrid(np.arange(int(np.ceil(w / size))), np.arange(int(np.ceil((y1 - y0) / size)))); X, Y = X.ravel(), Y.ravel(); x, y = -w / 2 + X * size, y0 + Y * size; e = size - .008
    V = np.stack([np.stack([x, y], 1), np.stack([x + e, y], 1), np.stack([x + e, y + e], 1), np.stack([x, y + e], 1)], 1).reshape(-1, 2); V = np.c_[V, np.full(len(V), .004)]
    C = np.where(((X + Y) % 2)[:, None], hex_rgb(a), hex_rgb(b)); return mesh("Tiles", V, np.arange(len(V)).reshape(-1, 4), np.repeat(C, 4, 0), material("paint"), smooth=False)


def outside(s, season, seed):
    """Garden behind the window."""
    H = lambda x, y: 0 * np.asarray(x, float) - .6; K.terrain(H, (-30, 30, 9, 50), 2.); woods(s, H, [(-3.4, 14), (1.8, 16), (5, 13), (-1., 22)], season, seed, detail=.6)


def cupboards(x0, x1, y, col, z0=.08, h=.72, d=.55, door=.62, knob="#ffd257"):
    """A run of cupboards with rounded doors; returns parts for merged()."""
    n = max(int(round((x1 - x0) / door)), 1); w = (x1 - x0) / n; out = [(*box_geo(((x0 + x1) / 2, y, z0 + h / 2), (x1 - x0, d, h), .02, 2), mix(hex_rgb(col), 0, .06))]
    for i in range(n):
        c = x0 + (i + .5) * w; out += [(*box_geo((c, y - d / 2 - .012, z0 + h / 2), (w - .035, .035, h - .05), .016, 3), col), (*box_geo((c, y - d / 2 - .032, z0 + h / 2), (w - .20, .012, h - .22), .006, 2), mix(hex_rgb(col), 1., .28)), (*sphere_geo(12, .022, (c + (w * .34 if i % 2 == 0 else -w * .34), y - d / 2 - .055, z0 + h * .80)), knob)]
    return out


def tap(x, y, z, col="#dfe6ea", s=1.):
    a = np.linspace(0, pi, 14); arc = np.stack([0 * a + x, y - (.09 - .09 * np.cos(a)) * s, z + (.16 + .09 * np.sin(a)) * s], 1); P = np.concatenate([[(x, y, z)], arc, [(x, y - .18 * s, z + .12 * s)]])
    return [(*tube_geo(P, np.full(len(P), .016 * s), 12), col), (*cyl_geo((x, y, z), (x, y, z + .03), .034 * s, m=18, bevel=.008), col), (*sphere_geo(12, .024 * s, (x - .09 * s, y, z + .045)), "#ff6b5e"), (*sphere_geo(12, .024 * s, (x + .09 * s, y, z + .045)), "#4fb7f0")]


def lamp_shade(s, x, y, z, col, ceiling=3.05):
    """Hanging lamp; also a real light in the evening."""
    s.lamps.append((x, y, z - .12)); return [(*tube_geo([(x, y, ceiling), (x, y, z + .14)], [.008] * 2, 8), "#5b6470"), (*tube_geo([(x, y, z + .15), (x, y, z + .13), (x, y, z + .04), (x, y, z - .06), (x, y, z - .05)], [.02, .05, .13, .19, .17], 28), col), (*sphere_geo(16, .062, (x, y, z - .045)), "#fff3c4")]


def fruit_bowl(x, y, z, s=1.):
    """Bowl with apples, bananas and an orange."""
    q = [(*tube_geo([(x, y, z), (x, y, z + .012), (x, y, z + .035 * s), (x, y, z + .11 * s), (x, y, z + .108 * s), (x, y, z + .05 * s)], np.array([.05, .07, .11, .17, .155, .10]) * s, 28), "#ffffff")]
    for a, r, c, h in ((.2, .075, "#e8403a", .13), (2.2, .08, "#ff9a2e", .13), (4.1, .07, "#7cc437", .125), (5.4, .02, "#e8403a", .175)):
        q.append((sphere_geo(18)[0] * (.062 * s) * (1, 1, .94) + (x + np.cos(a) * r * s, y + np.sin(a) * r * s, z + h * s), sphere_geo(18)[1], c))
    for k in range(3):
        b = bezier((x - .11 * s, y - .02 + k * .035 * s, z + .15 * s), (x + .01, y - .05 + k * .035 * s, z + .21 * s), (x + .13 * s, y - .02 + k * .035 * s, z + .15 * s), n=10); q.append((*tube_geo(b, .024 * s * np.sin(np.linspace(.35, pi - .35, 10)) ** .5, 10), "#ffd83d"))
    return q


@register("kitchen", tags="indoor food cook bake eat breakfast cake soup family", indoor=True)
def kitchen(seed=0, season="summer", detail=1.):
    """Bright family kitchen: cupboards, stove with a pot, fridge with magnets, sink under the window, table with a cake."""
    pal = (("#8fdcc8", "#fff1d6", "#ff8f7a"), ("#ffd98a", "#ffffff", "#5fb7e8"), ("#ffb8c6", "#fff6ea", "#7cc9a8"))[seed % 3]; col, wall, acc = pal; s = Set("kitchen", True, "indoor_day"); d = 4.6
    K.room(7.6, d, 3.1, wall, "#ffffff", "#e0b07a", "dots", True, blend(wall, col, .35)); tiles(7.6, -3.6, d, "#ffffff", mix(hex_rgb(col), 1., .35)); K.place(K.curtains(2.5, 2.68, .62, d, acc), (0, 0, 0))
    y = d - .32; q = cupboards(-3.7, -1.86, y, col) + cupboards(-1.10, 1.95, y, col); top = [(*box_geo((-2.78, y - .02, .84), (1.90, .64, .07), .02, 3), "#e8b87a"), (*box_geo((.425, y - .02, .84), (3.10, .64, .07), .02, 3), "#e8b87a")]
    s.add("cupboards", merged("cupboards", q, material("paint"))); merged("worktop", top, material("wood"))
    # wall tiles behind the worktop, wall shelves
    X, Z = np.meshgrid(np.arange(-3.6, 1.95, .205), np.array([.98])); merged("splash", [(*box_geo((a, d - .03, b), (.19, .03, .17), .012, 2), "#ffffff" if (i % 2) else mix(hex_rgb(col), 1., .45)) for i, (a, b) in enumerate(zip(X.ravel(), Z.ravel()))], material("gloss"))
    sh = []
    for x0, z in ((-2.6, 1.62), (-2.6, 2.08), (2.02, 1.98)):
        sh.append((*box_geo((x0, d - .16, z), (1.5, .28, .045), .014, 3), "#e8b87a"))
    merged("shelves", sh, material("wood")); jars = []; rg = np.random.RandomState(seed + 3); C = ["#ff6b5e", "#ffc53d", "#4fb7f0", "#66c454", "#b07ff0", "#ff9ecb"]
    for x0, z in ((-2.6, 1.645), (-2.6, 2.105), (2.02, 2.005)):
        for i, dx in enumerate(np.linspace(-.60, .60, 5)):
            c = C[rg.randint(6)]; k = (i + int(z * 10)) % 3; p = np.array([x0 + dx, d - .17, z])
            if k == 0:                                 # jar with a lid
                jars += [(*cyl_geo(p, p + (0, 0, .17), .066, m=24, bevel=.018), mix(hex_rgb(c), 1., .35)), (*cyl_geo(p + (0, 0, .165), p + (0, 0, .205), .056, m=24, bevel=.010), c)]
            elif k == 1:                               # plate leaning on the wall
                v, f = tube_geo([(0, 0, 0), (0, 0, .008), (0, 0, .014), (0, 0, .010)], [.05, .10, .125, .02], 30); jars.append((apply(T(*(p + (0, .07, .128))) @ Rx(pi / 2 - .16), v), f, "#ffffff")); v, f = tube_geo([(0, 0, .016), (0, 0, .020)], [.070, .066], 30); jars.append((apply(T(*(p + (0, .066, .128))) @ Rx(pi / 2 - .16), v), f, c))
            else:                                      # mug
                a = np.linspace(-1.35, 1.35, 12); jars += [(*tube_geo([p, p + (0, 0, .01), p + (0, 0, .12), p + (0, 0, .118), p + (0, 0, .03)], [.046, .054, .058, .049, .044], 24), c), (*tube_geo(np.stack([p[0] + .05 + .036 * np.cos(a), 0 * a + p[1], p[2] + .062 + .036 * np.sin(a)], 1), np.full(12, .009), 8), c)]
    merged("crockery", jars, material("gloss"))
    # sink under the window
    w = [(*box_geo((0, y - .03, .868), (.74, .46, .03), .012, 3), "#f4f7f8"), (*box_geo((0, y - .03, .878), (.60, .34, .016), .006, 2), "#9fb4bd")] + tap(0, y + .15, .88); merged("sink", w, material("gloss"))
    # stove: oven door with a window, four knobs, pot and kettle
    sx = -1.48; st = [(*box_geo((sx, y, .44), (.70, .56, .80), .03, 3), "#ffffff"), (*box_geo((sx, y - .29, .36), (.58, .03, .46), .02, 3), acc), (*box_geo((sx, y - .308, .36), (.40, .012, .28), .03, 3), "#3c4650"), (*tube_geo([(sx - .22, y - .34, .62), (sx + .22, y - .34, .62)], [.014] * 2, 10), "#e6ebee"), (*box_geo((sx, y, .862), (.70, .58, .025), .010, 2), "#49535e")]
    st += [(*cyl_geo((sx - .22 + i * .147, y - .28, .735), (sx - .22 + i * .147, y - .325, .735), .028, m=16, bevel=.006), "#ffd257") for i in range(4)] + [(*tube_geo(np.stack([bx + .09 * np.cos(a), by + .09 * np.sin(a), 0 * a + .878], 1), np.full(25, .007), 6), "#7d8894") for bx in (sx - .17, sx + .17) for by in (y - .12, y + .13) for a in [np.linspace(0, 2 * pi, 25)]]
    merged("stove", st, material("paint")); p = np.array([sx + .17, y - .10, .885]); pot = [(*tube_geo([p, p + (0, 0, .01), p + (0, 0, .15), p + (0, 0, .155), p + (0, 0, .148), p + (0, 0, .10)], [.10, .118, .122, .128, .112, .02], 30), "#ff6b5e"), (*tube_geo([p + (0, 0, .150), p + (0, 0, .165), p + (0, 0, .200)], [.128, .118, .02], 30), "#ff8f7a"), (*sphere_geo(14, .024, p + (0, 0, .222)), "#ffd257")]
    pot += [(*tube_geo([p + (g * .115, 0, .11), p + (g * .165, 0, .12), p + (g * .165, 0, .10), p + (g * .115, 0, .085)], [.011] * 4, 8), "#ffd257") for g in (-1, 1)]; s.add("pot", merged("pot", pot, material("gloss")))
    puff = [mesh("steam", *sphere_geo(14, .05), "#ffffff", material("cloud")) for _ in range(3)]
    def steam(t, b):                                   # little clouds rise from the pot and vanish
        for i, o in enumerate(puff):
            u = (t * .33 + i / 3) % 1; set_matrix(o, T(p[0] + .03 * np.sin(t * 2 + i * 2), p[1], p[2] + .24 + .42 * u) @ S(max(np.sin(pi * u) * 1.0, .001)))
    s.ticks.append(steam)
    # fridge with a child's drawing and magnets
    fx = 2.75; fr = [(*box_geo((fx, y - .02, .92), (.92, .68, 1.76), .11, 6), acc), (*box_geo((fx, y - .365, 1.30), (.84, .035, .92), .05, 4), mix(hex_rgb(acc), 1., .22)), (*box_geo((fx, y - .365, .46), (.84, .035, .68), .05, 4), mix(hex_rgb(acc), 1., .22)), (*tube_geo([(fx - .33, y - .40, 1.02), (fx - .33, y - .43, 1.05), (fx - .33, y - .43, 1.28), (fx - .33, y - .40, 1.31)], [.015] * 4, 10), "#ffffff"), (*tube_geo([(fx - .33, y - .40, .55), (fx - .33, y - .43, .58), (fx - .33, y - .43, .70), (fx - .33, y - .40, .73)], [.015] * 4, 10), "#ffffff")]
    s.add("fridge", merged("fridge", fr, material("gloss"))); card = [(*box_geo((fx + .08, y - .388, 1.42), (.34, .008, .26), .003, 1), "#ffffff"), (*box_geo((fx + .08, y - .394, 1.33), (.30, .004, .05), .001, 1), "#8fd06a"), (sphere_geo(14)[0] * (.036, .004, .036) + (fx + .17, y - .395, 1.48), sphere_geo(14)[1], "#ffc53d"), (*box_geo((fx + .04, y - .396, 1.385), (.09, .004, .08), .001, 1), "#ff6b5e")]
    card += [(sphere_geo(12)[0] * (.03, .012, .03) + (fx + a, y - .392, z), sphere_geo(12)[1], c) for a, z, c in ((.08, 1.555, "#ff6b5e"), (-.12, 1.62, "#ffc53d"), (.28, 1.20, "#66c454"), (-.10, 1.16, "#b07ff0"), (.26, 1.66, "#4fb7f0"))]; merged("magnets", card, material("paint"))
    # table with a birthday cake and fruit
    tx, ty = 2.35, 1.75; K.place(K.table(1.35, .85, .58, "#ffffff"), (tx, ty, 0), -8); K.place(K.chair(acc), (tx - .30, ty + .70, 0)); K.place(K.chair(col), (tx + .42, ty + .66, 0)); z = .612; cake = [(*tube_geo([(tx + .30, ty, z), (tx + .30, ty, z + .012), (tx + .30, ty, z + .014)], [.17, .175, .12], 36), "#ffffff")]
    c = np.array([tx + .30, ty, z + .012]); a = np.linspace(0, 2 * pi, 73); drip = .030 + .016 * np.sin(a * 9); cake += [(*cyl_geo(c, c + (0, 0, .13), .135, m=40, bevel=.016), "#ffe3b3"), (*cyl_geo(c + (0, 0, .055), c + (0, 0, .075), .138, m=40, bevel=.004), "#ff8fb0"), (*cyl_geo(c + (0, 0, .115), c + (0, 0, .150), .142, m=40, bevel=.016), "#ff9ecb")] + [(sphere_geo(10)[0] * (.018, .018, .020 + .014 * (i % 2)) + c + (np.cos(q_) * .138, np.sin(q_) * .138, .112), sphere_geo(10)[1], "#ff9ecb") for i, q_ in enumerate(np.linspace(0, 2 * pi, 22, endpoint=False))]
    cake += [(*sphere_geo(12, .022, c + (np.cos(q_) * .095, np.sin(q_) * .095, .165)), "#e8403a") for q_ in np.linspace(0, 2 * pi, 8, endpoint=False)] + [(*cyl_geo(c + (dx, 0, .15), c + (dx, 0, .235), .009, m=10, bevel=.002), "#4fb7f0") for dx in (-.04, 0, .04)]; merged("cake", cake, material("gloss"))
    merged("flames", [(sphere_geo(10)[0] * (.008, .008, .018) + c + (dx, 0, .254), sphere_geo(10)[1], "#ffd257") for dx in (-.04, 0, .04)], material("glow")); merged("fruit", fruit_bowl(tx - .28, ty - .02, z, .92), material("gloss"))
    merged("lamps", lamp_shade(s, -1.9, 2.2, 2.35, acc) + lamp_shade(s, 1.9, 2.2, 2.35, acc), material("gloss")); K.place(K.rug(1.25, (acc, "#ffffff", col, "#ffffff")), (-.2, 1.0, .004)); K.place(K.ball(.15), (-2.6, 2.0, .15), 30); outside(s, season, seed)
    s.marks.update(left=(-.9, .4), right=(.9, .4), table=(1.5, 1.6), stove=(-1.5, 3.4)); return s


@register("bathroom", tags="indoor bath wash brush teeth bubbles soap clean duck", indoor=True)
def bathroom(seed=0, season="summer", detail=1.):
    """Sunny bathroom: tub full of foam with a rubber duck, basin and mirror, towels and floating bubbles."""
    col, acc = (("#7fd0e8", "#ffd257"), ("#a8dcc0", "#ff9e8a"), ("#c3b5f2", "#ffd98a"))[seed % 3]; s = Set("bathroom", True, "indoor_day"); d = 4.4; pale = mix(hex_rgb(col), 1., .62)
    K.room(7.2, d, 3., blend(col, "#ffffff", .72), "#ffffff", "#d9e6ea", "dots", True, "#ffffff"); tiles(7.2, -3.6, d, mix(hex_rgb(col), 1., .15), "#ffffff", .4); K.place(K.curtains(2.5, 2.62, .62, d, acc), (0, 0, 0))
    X, Z = np.meshgrid(np.arange(-3.49, 3.6, .232), np.arange(.30, 1.0, .232)); merged("walltiles", [(*box_geo((a, d - .02, b), (.222, .035, .222), .012, 2), pale if (i + i // X.shape[1]) % 2 else "#ffffff") for i, (a, b) in enumerate(zip(X.ravel(), Z.ravel()))] + [(*box_geo((0, d - .02, 1.03), (7.2, .06, .05), .015, 2), col)], material("gloss"))
    # bath tub: an oval bowl with a rolled rim on golden feet
    bx, by = 1.95, 3.15; m = 56; a = np.arange(m) * 2 * pi / m; e = 2.7; r = (np.abs(np.cos(a)) ** e + np.abs(np.sin(a)) ** e) ** (-1 / e); prof = [(.12, .62, .26), (.13, .74, .33), (.20, .84, .38), (.40, .92, .42), (.60, .96, .45), (.655, 1.02, .50), (.675, 1.02, .50), (.685, .985, .47), (.66, .93, .43), (.50, .88, .39)]
    V = np.concatenate([np.stack([bx + u * np.cos(a) * r, by + v * np.sin(a) * r, np.full(m, z)], 1) for z, u, v in prof] + [[(bx, by, .12)]]); F = [grid_faces(len(prof), m)[:, ::-1], np.stack([np.arange(m), (np.arange(m) + 1) % m, np.full(m, len(prof) * m)], 1)]; tub = [(V, F, "#ffffff")] + [(sphere_geo(16)[0] * (.07, .07, .075) + (bx + u * .66, by + v * .27, .065), sphere_geo(16)[1], "#ffc53d") for u in (-1, 1) for v in (-1, 1)] + tap(bx + .62, by + .30, .68, "#ffc53d", 1.1)
    s.add("tub", merged("tub", tub, material("gloss"))); rg = np.random.RandomState(seed + 1); n = 46; u = np.sqrt(rg.rand(n)); t = rg.rand(n) * 2 * pi; foam = [((bx + u[i] * np.cos(t[i]) * .84, by + u[i] * np.sin(t[i]) * .36, .665 + .10 * (1 - u[i]) + rg.rand() * .03), .085 + .055 * rg.rand()) for i in range(n)]; V, F = K.blob_geo(foam, .05, .03); s.add("foam", mesh("foam", V, F, "#ffffff", material("cloud")))
    # rubber duck rocking on the foam
    q = [(sphere_geo(24)[0] * (.085, .115, .075), sphere_geo(24)[1], "#ffd83d"), (*sphere_geo(22, .066, (0, -.055, .105)), "#ffd83d"), (sphere_geo(14)[0] * (.030, .036, .013) + (0, -.125, .098), sphere_geo(14)[1], "#ff8f1f"), (sphere_geo(14)[0] * (.040, .055, .038) + (0, .11, .045), sphere_geo(14)[1], "#ffd83d")] + [(sphere_geo(12)[0] * (.011, .008, .015) + (g * .030, -.112, .125), sphere_geo(12)[1], "#2a2320") for g in (-1, 1)]
    duck = s.add("duck", merged("duck", q, material("plastic"))); s.ticks.append(lambda t, b: set_matrix(duck, T(bx - .42, by - .16, .84 + .012 * np.sin(t * 2.2)) @ Rz(-.5 + .15 * np.sin(t * .9)) @ Ry(.12 * np.sin(t * 2.2)) @ S(1.25)))
    # basin, mirror, cup with toothbrushes
    wx, wy = -1.95, d - .30; w = [(*tube_geo([(wx, wy, .0), (wx, wy, .03), (wx, wy, .08), (wx, wy, .55)], [.16, .165, .11, .095], 28), "#ffffff")]; e2 = [(.52, .10, .10), (.58, .24, .19), (.70, .31, .245), (.725, .32, .255), (.72, .285, .222), (.62, .20, .15)]; V = np.concatenate([np.stack([wx + u_ * np.cos(a), wy - .02 + v_ * np.sin(a), np.full(m, z)], 1) for z, u_, v_ in e2] + [[(wx, wy - .02, .61)]]); L = len(e2)
    w += [(V, [grid_faces(L, m)[:, ::-1], np.stack([(L - 1) * m + np.arange(m), (L - 1) * m + (np.arange(m) + 1) % m, np.full(m, L * m)], 1)], "#ffffff")] + tap(wx, wy + .17, .73, "#ffc53d"); c = np.array([wx + .24, wy + .10, .725]); w += [(*tube_geo([c, c + (0, 0, .01), c + (0, 0, .10), c + (0, 0, .098), c + (0, 0, .02)], [.032, .038, .042, .036, .032], 20), acc)] + [(*tube_geo([c + (0, 0, .02), c + (g * .035, 0, .20)], [.007] * 2, 8), k) for g, k in ((-1, "#ff6b5e"), (1, "#4fb7f0"))] + [(*box_geo(c + (g * .036, -.008, .205), (.018, .026, .045), .006, 2), "#ffffff") for g in (-1, 1)]
    s.add("basin", merged("basin", w, material("gloss"))); merged("mirror", [(sphere_geo(40)[0] * (.36, .012, .42) + (wx, d - .055, 1.62), sphere_geo(40)[1], "#dff1f7")], material("metal")); aa = np.linspace(0, 2 * pi, 61); merged("mirror_rim", [(*tube_geo(np.stack([wx + .37 * np.cos(aa), 0 * aa + d - .06, 1.62 + .43 * np.sin(aa)], 1), np.full(61, .032), 12), acc)], material("gloss"))
    # towels on a rail, mat, stool, plant
    tw = [(*tube_geo([(-3.35, d - .12, 1.42), (-2.62, d - .12, 1.42)], [.013] * 2, 10), "#ffc53d")]; cl = []
    for i, k in enumerate((acc, col)):
        u = np.linspace(-.5, .5, 14); v = np.linspace(0, 1, 9); U, W = np.meshgrid(u, v); cx = -3.17 + i * .36; V = np.stack([cx + U * .30, d - .145 - .012 * np.sin(U * 14 + i) * W, 1.435 - W * .55], -1).reshape(-1, 3); cl += [(V, grid_faces(9, 14, wrap=False), k), (V + (0, .035, 0), grid_faces(9, 14, wrap=False)[:, ::-1], k)]
    merged("rail", tw, material("gloss")); merged("towels", cl, material("rug")); K.place(K.rug(1.15, (col, "#ffffff", acc, "#ffffff")), (-.1, 1.0, .004)); merged("stool", [(*cyl_geo((3.05, 1.7, .30), (3.05, 1.7, .36), .19, m=30, bevel=.02), acc)] + [(*tube_geo([(3.05 + .11 * np.cos(k), 1.7 + .11 * np.sin(k), .31), (3.05 + .16 * np.cos(k), 1.7 + .16 * np.sin(k), 0)], [.02, .016], 10), "#ffffff") for k in (.5, 2.6, 4.7)] + [(*box_geo((3.05, 1.7, .385), (.26, .20, .05), .02, 3), "#ffffff"), (*box_geo((3.04, 1.70, .43), (.25, .19, .045), .02, 3), col)], material("cloth"))
    pl = [(*tube_geo([(-3.1, 2.4, 0), (-3.1, 2.4, .02), (-3.1, 2.4, .26), (-3.1, 2.4, .25)], [.12, .13, .17, .15], 26), acc)]; merged("pot", pl, material("gloss")); lv = []
    for i in range(11):
        k = i * 2.4; h = .42 + .22 * (i % 3) / 2; b = bezier((-3.1, 2.4, .24), (-3.1 + np.cos(k) * .06, 2.4 + np.sin(k) * .06, .24 + h * .8), (-3.1 + np.cos(k) * .30, 2.4 + np.sin(k) * .30, .24 + h * .75), n=10); lv.append((*tube_geo(b, np.stack([.058 * np.sin(np.linspace(.12, pi - .05, 10)) ** .8, np.full(10, .004)], 1), 8), mix(hex_rgb("#3f9f3a"), hex_rgb("#8fd65a"), (i % 4) / 3)))
    merged("plant", lv, material("leaf"))
    N = 26; B = [mesh("bubble", *sphere_geo(18, 1.), k, material("bubble")) for k in ("#bfe9ff", "#ffd0ee", "#fff2b8", "#d5ffe4")]; P0 = np.stack([rg.uniform(-2.6, 2.9, N), rg.uniform(1.2, 3.6, N), rg.uniform(0, 1, N)], 1); size = rg.uniform(.028, .085, N); sp = rg.uniform(.05, .10, N); C0 = K.scatter("bubbles", B, P0, scale=size, pick=np.arange(N) % 4); me = C0.data
    def rise(t, b):                                    # bubbles rise slowly, sway, and start again
        u = (P0[:, 2] + sp * t) % 1; p = np.stack([P0[:, 0] + .10 * np.sin(t * .9 + P0[:, 1] * 5), P0[:, 1] + .06 * np.cos(t * .7 + P0[:, 0] * 4), .55 + 2.1 * u], 1); me.vertices.foreach_set("co", p.astype(np.float32).ravel()); me.attributes["scl"].data.foreach_set("value", (size * np.clip(np.minimum(u, 1 - u) * 9, .02, 1)).astype(np.float32)); me.update()
    s.ticks.append(rise); s.lamps.append((0, 2., 2.8)); outside(s, season, seed); s.marks.update(left=(-.9, .4), right=(.9, .4), tub=(1.2, 2.2), basin=(-1.9, 3.3)); return s


# ---- beach
def palm(seed=0, h=3.4, lean=.8):
    """Coconut palm with a curved trunk and drooping feathered leaves."""
    rg = np.random.RandomState(seed); B = bezier((0, 0, -.1), (lean * .15, 0, h * .55), (lean, 0, h), n=26); r = np.linspace(.17, .085, 26) * (1 + .10 * (np.arange(26) % 2)); wood = [(*tube_geo(B, r, 16), blend("#a9713f", "#d9a86a", .35))]; top = B[-1]; lv = []; wood += [(*sphere_geo(16, .105, top + (np.cos(k) * .13, np.sin(k) * .13, -.10)), "#8a5a34") for k in (.4, 2.4, 4.6)]
    for i in range(10):
        a = i * 2 * pi / 10 + rg.normal(0, .12); L = rg.uniform(1.25, 1.6); up = rg.uniform(.30, .62); t = np.linspace(0, 1, 15); d = np.array([np.cos(a), np.sin(a), 0]); sd = np.array([-d[1], d[0], 0]); spine = top + d * (L * t)[:, None] + np.array([0, 0, 1.]) * (up * np.sin(t * 2.2) * .9 - .95 * t ** 2.4 * L * .55)[:, None]; w = .23 * np.sin(np.clip(t * .94 + .06, 0, 1) * pi) ** .7 * (1 - .28 * (np.arange(15) % 2)); g = np.array([0, 0, -.42])
        V = np.concatenate([spine + (sd * -1 + g) * w[:, None], spine + (0, 0, .015), spine + (sd + g) * w[:, None]]); j = np.arange(14); F = np.concatenate([np.stack([j, j + 1, j + 16, j + 15], 1), np.stack([j + 15, j + 16, j + 31, j + 30], 1)]); lv.append((V, F, mix(hex_rgb("#2f9444"), hex_rgb("#9be05a"), np.tile(.15 + .6 * t, 3)[:, None] + .15 * (i % 2))))
    return K.group("Palm", [merged("palm_wood", wood, material("wood")), merged("palm_leaves", lv, material("leaf"))])


def parasol(cols=("#ff5a6e", "#ffffff"), h=2.1, r=1.15):
    """Striped beach umbrella."""
    n = 64; a = np.arange(n) * 2 * pi / n; t = np.linspace(0, 1, 9); V = np.concatenate([np.stack([np.cos(a) * r * np.sin(q * 1.15) / np.sin(1.15), np.sin(a) * r * np.sin(q * 1.15) / np.sin(1.15), np.full(n, h + .48 * (np.cos(q * 1.15) - np.cos(1.15)) / (1 - np.cos(1.15))) - .025 * (np.cos(a * 8) + 1) * q ** 3], 1) for q in t]); C = np.where(((np.arange(n) * 8 // n) % 2)[:, None], hex_rgb(cols[0]), hex_rgb(cols[1])); F = grid_faces(9, n)
    return K.group("Parasol", [mesh("canopy", V, F, np.tile(C, (9, 1)), material("cloth")), merged("pole", [(*tube_geo([(0, 0, -.2), (0, 0, h + .46)], [.022] * 2, 12), "#ffffff"), (*sphere_geo(14, .045, (0, 0, h + .50)), cols[0])], material("gloss"))])


def sandcastle(col="#eecb8c"):
    """Castle with four towers, battlements, a door and flags."""
    q = [(*box_geo((0, 0, .15), (.62, .62, .32), .03, 3), col)]; fl = []
    for i, (x, y) in enumerate(((-.31, -.31), (.31, -.31), (.31, .31), (-.31, .31), (0, 0))):
        h = .46 if i < 4 else .66; r = .125 if i < 4 else .15; q += [(*cyl_geo((x, y, 0), (x, y, h), r * 1.06, r, m=26, bevel=.012), col), (*tube_geo([(x, y, h - .01), (x, y, h + .20)], [r * 1.12, .004], 26), mix(hex_rgb(col), hex_rgb("#d9a45c"), .35))]
        fl += [(*tube_geo([(x, y, h + .16), (x, y, h + .34)], [.005] * 2, 6), "#ffffff"), (np.array([(x, y, h + .34), (x + .11, y, h + .305), (x, y, h + .27)]), np.array([[0, 1, 2]]), ("#ff5a4e", "#ffc53d", "#4fb7f0", "#66c454", "#ff6fa8")[i])]
    q += [(*box_geo((x, -.31, .335), (.07, .07, .06), .012, 2), col) for x in (-.13, 0, .13)] + [(sphere_geo(18)[0] * (.075, .02, .12) + (0, -.312, .10), sphere_geo(18)[1], "#a9753f")]
    return K.group("Sandcastle", [merged("castle", q, material("matte")), merged("flags", fl, material("paper"))])


def sailboat(col="#ff5a4e"):
    t = np.linspace(-1, 1, 21); V = np.concatenate([np.stack([t * 1.1, k * .38 * np.sqrt(np.clip(1 - np.abs(t) ** 2.6, 0, 1)) * f, z + .16 * t ** 2], 1) for k, f, z in ((-1, 1., .34), (-1, .72, .08), (0, 0, -.06), (1, .72, .08), (1, 1., .34))]); deck = np.concatenate([V[:21] - (0, 0, .03), V[84:] - (0, 0, .03)]); j = np.arange(20)
    hull = [(V, grid_faces(5, 21, wrap=False), col), (deck, np.stack([j, j + 1, j + 22, j + 21], 1), "#ffe6c0"), (*tube_geo([(0, 0, .2), (0, 0, 2.3)], [.03, .02], 10), "#e8b06a")]; sail = [(np.array([(.06, 0, .55), (.95, .10, .60), (.06, 0, 2.2)]), np.array([[0, 1, 2]]), "#ffffff"), (np.array([(-.06, 0, .60), (-.70, .08, .62), (-.06, 0, 1.95)]), np.array([[0, 1, 2]]), "#ffd257")]
    return K.group("Boat", [merged("hull", hull, material("gloss")), merged("sail", sail, material("paper"))])


@register("beach", tags="outdoor sea sand water ocean waves swim fish island holiday sun", indoor=False)
def beach(seed=0, season="summer", detail=1.):
    """Golden beach: gentle surf, palms, striped parasol, sandcastle, shells and a sailing boat."""
    s = Set("beach", light="noon"); shore = 7.4; line = lambda x: shore + .5 * np.sin(np.asarray(x, float) * .32 + seed) + .25 * np.sin(np.asarray(x, float) * .8)
    H = lambda x, y: .03 * np.sin(np.asarray(x, float) * 1.1 + seed) * np.sin(np.asarray(y, float) * .9) * smoothstep(.8, 2.4, np.hypot(x, y)) + smoothstep(6.5, 16, np.abs(x)) * .9 * (1 - smoothstep(6, 13, y)) - smoothstep(-2.4, 5.5, np.asarray(y, float) - line(x)) * 1.6; s.ground = H
    wet = lambda X, Y, C: mix(hex_rgb("#f6dba0"), hex_rgb("#d9b577"), (smoothstep(-1.5, .3, Y - line(X)))[:, None]); s.add("ground", K.terrain(H, (-60, 60, -9, 22), .4, "#f6dba0", "#f6dba0", material("ground", dark="#e6c184", amount=.22, scale=1.1), wet))
    x = np.linspace(-90, 90, 91); y = np.r_[np.linspace(4, 20, 33), np.linspace(24, 140, 20)]; X, Y = np.meshgrid(x, y); far = smoothstep(8, 40, Y.ravel())[:, None]; C = mix(mix(hex_rgb("#a8f0e6"), hex_rgb("#37bfe0"), smoothstep(shore - .5, shore + 6, Y.ravel())[:, None]), hex_rgb("#2a86d9"), far); sea = s.add("sea", mesh("Sea", np.stack([X.ravel(), Y.ravel(), 0 * X.ravel() - .28], 1), grid_faces(len(y), len(x), wrap=False)[:, ::-1], C, material("water"))); s.ticks.append(lambda t, b: set_matrix(sea, T(.25 * np.sin(t * .5), 0, .05 * np.sin(t * 1.1))))
    u = np.linspace(-26, 26, 260)
    for k in range(3):                                 # lines of foam that run up the sand and slide back
        w = .10 + .05 * np.abs(np.sin(u * 2.1 + k) * np.sin(u * .77 + 2 * k)); P = np.stack([u, line(u) + .15 * np.sin(u * 1.7 + 2 * k)], 1); V = np.concatenate([np.c_[P[:, 0], P[:, 1] - w, 0 * u], np.c_[P[:, 0], P[:, 1], 0 * u + .035], np.c_[P[:, 0], P[:, 1] + w * 1.6, 0 * u]]); o = mesh("foam", V, grid_faces(3, 260, wrap=False)[:, ::-1], "#ffffff", material("cloud"))
        def surf(t, b, o=o, k=k):
            q = (t * .16 + k / 3) % 1; dy = 3.0 * (1 - q) ** 1.5 - .5; set_matrix(o, T(0, dy, -.235 + .10 * (1 - np.clip(dy + .4, 0, 1))) @ S(1, 1, max(np.sin(pi * min(q * 1.04, 1)) ** .5, .02)))
        s.ticks.append(surf)
    for i, (a, b, h, l, yaw) in enumerate(((-4.9, 4.7, 3.0, .7, 15), (-7.4, 3.6, 3.4, -.8, -20), (6.6, 5.2, 3.3, -.8, 10), (9.6, 6.0, 3.2, .7, 60))):
        K.place(palm(seed + i, h, l), (a, b, H(a, b)), yaw)
    K.place(parasol(), (3.7, 3.7, H(3.7, 3.7)), 0); tv = np.linspace(-.5, .5, 9); U, W = np.meshgrid(tv, np.linspace(-1, 1, 13)); V = np.stack([U.ravel() * .85, W.ravel() * .85, .022 + .010 * np.sin(W.ravel() * 9)], 1); K.place(mesh("towel", V, grid_faces(13, 9, wrap=False), np.where((np.arange(13).repeat(9) % 4 < 2)[:, None], hex_rgb("#4fb7f0"), hex_rgb("#ffffff")), material("rug")), (3.5, 3.3, H(3.5, 3.3)), 24)
    s.add("castle", K.place(sandcastle(), (-2.75, 3.1, H(-2.75, 3.1) - .02), 18, 1.15)); K.place(K.bucket("#ff5a4e"), (-1.85, 2.75, H(-1.85, 2.75)), 20); K.place(K.ball(.24), (2.15, 2.5, .24), 30)
    rg = np.random.RandomState(seed + 9); star = [(np.concatenate([np.stack([np.cos(a_) * r_, np.sin(a_) * r_, 0 * a_ + .012], 1), [(0, 0, .035)]]), np.stack([np.arange(10), (np.arange(10) + 1) % 10, np.full(10, 10)], 1), "#ff8f5a") for a_ in [np.arange(10) * pi / 5] for r_ in [np.where(np.arange(10) % 2, .045, .11)]]; sh = sphere_geo(16)[0]; shell = [(sh * (.05, .045, .026) * (1 + .06 * np.cos(np.arctan2(sh[:, 1], sh[:, 0]) * 12))[:, None], sphere_geo(16)[1], c) for c in ("#ffd9e2",)]; peb = [(sphere_geo(12)[0] * (.05, .04, .025), sphere_geo(12)[1], "#d9cdbb")]
    n = int(46 * max(detail, .4)); P = np.stack([rg.uniform(-7, 7, n), rg.uniform(-2.8, 6.2, n)], 1); P = P[np.hypot(P[:, 0], P[:, 1]) > 1.9]; K.scatter("shells", [merged("p", star, material("matte")), merged("p", shell, material("gloss")), merged("p", peb, material("matte"))], np.c_[P, H(P[:, 0], P[:, 1]) + .004], rg.rand(len(P)) * 6.3, rg.uniform(.7, 1.3, len(P)), rg.randint(0, 3, len(P)))
    boat = s.add("boat", sailboat()); s.ticks.append(lambda t, b: set_matrix(boat, T(-7 + .35 * t, 30, -.15 + .06 * np.sin(t * 1.3)) @ Ry(.05 * np.sin(t * 1.1)) @ S(1.7))); isle = [((x_, 95 + 3 * i, -1.5), r_) for i, (x_, r_) in enumerate(((22, 7), (30, 9), (40, 6), (-46, 8), (-38, 5)))]; V, F = K.blob_geo(isle, 1.2, .9); mesh("isles", V * (1, 1, .55), F, "#6fbf6a", material("matte")); clouds(s, seed + 1)
    s.marks.update(left=(-1.1, 0), right=(1.1, 0), castle=(-2.2, 1.8), water=(0, 5.6)); return s


# ---- the barn from the inside
def light_string(P, sag=.30, n=9, cols=("#ffd27a",), size=.045, power=7., wire="#5a4636"):
    """Bulbs on a hanging wire between two points. Returns (objects, places of the bulbs)."""
    a, b = np.asarray(P[0], float), np.asarray(P[1], float); u = np.linspace(0, 1, 40); C = a + (b - a) * u[:, None] - np.array([0, 0, 1.]) * (sag * 4 * u * (1 - u))[:, None]; q = np.linspace(.5 / n, 1 - .5 / n, n); B = a + (b - a) * q[:, None] - np.array([0, 0, 1.]) * (sag * 4 * q * (1 - q))[:, None]; out = [merged("Wire", [(*tube_geo(C, np.full(40, .008), 6), wire)] + [(*cyl_geo(p - (0, 0, .055), p + (0, 0, .005), .020, m=10, bevel=.004), wire) for p in B], material("matte"))]
    for i, c in enumerate(cols):
        g = [(*sphere_geo(14, size, p - (0, 0, .055 + size * .85)), c) for p in B[i::len(cols)]]
        out.append(merged("Bulbs", g, material("glow", power=power)))
    return out, B - (0, 0, .1)


def bunting(P, sag=.22, n=12, cols=("#ff6b5e", "#ffc53d", "#4fb7f0", "#66c454", "#b07ff0"), size=.20):
    """Little flags on a string."""
    a, b = np.asarray(P[0], float), np.asarray(P[1], float); u = np.linspace(0, 1, 40); f = lambda t: a + (b - a) * np.asarray(t)[..., None] - np.array([0, 0, 1.]) * (sag * 4 * np.asarray(t) * (1 - np.asarray(t)))[..., None]; g = [(*tube_geo(f(u), np.full(40, .007), 6), "#ffffff")]; w = .5 / n * .84
    for i, t in enumerate(np.linspace(.5 / n, 1 - .5 / n, n)):
        l, r = f(t - w), f(t + w); g.append((np.array([l, r, (l + r) / 2 - (0, .02, size)]), np.array([[0, 1, 2]]), cols[i % len(cols)]))
    return merged("Bunting", g, material("cloth"))


@register("barn", tags="indoor farm barn dance hay lights party", indoor=True)
def barn(seed=0, season="summer", detail=1., wall="#b98052", floor="#dcb483", party=True):
    """Inside the barn: warm boards, posts and beams, bales of hay, a loft, strings of lights and an open gate to the evening fields."""
    s = Set("barn", True, "lantern"); w, d, h = 8.6, 5.4, 3.5; gw, gh = 1.55, 2.45; rg = np.random.RandomState(seed); beam, trim = "#8a4f2a", "#f3e2c4"
    mesh("Floor", *box_geo((0, d / 2 - 2.2, -.05), (w + .4, d + 6, .1), .001, 1), floor, material("planks", width=.30, axis=0)); hole = [(-gw, gw, -.02, gh)]
    for V_, M in ((K.wall_geo(w, h, hole), T(0, d - .001, 0)), (K.wall_geo(d + 4, h), T(-w / 2, d / 2 - 2, 0) @ Rz(pi / 2)), (K.wall_geo(d + 4, h), T(w / 2, d / 2 - 2, 0) @ Rz(-pi / 2))):
        mesh("Wall", apply(M, V_[0]), V_[1], wall, material("planks", width=.26, axis=0 if M[0, 0] > .5 else 1), smooth=False)
    b = lambda c, q, col=beam, r=.02, M=None: (*box_geo(c, q, r, 2, M), col); P = [b((x, d - .10, h / 2), (.20, .18, h)) for x in (-w / 2 + .12, -gw - .16, gw + .16, w / 2 - .12)] + [b((0, d - .10, gh + .10), (2 * gw + .62, .20, .20)), b((0, d - .12, h - .10), (w, .20, .20))]
    for sx in (-1, 1):                                   # posts with braces along the sides, a long beam above them
        x = sx * (w / 2 - .14); P += [b((x, y, h / 2), (.20, .20, h)) for y in (-.4, 2.4)] + [b((x, 1.6, h - .12), (.20, d + 4, .20))]
        for y in (-.4, 2.4):
            P.append((*tube_geo([(x - sx * .02, y, h - .95), (x - sx * .62, y, h - .22)], [.075, .075], 4, up=(0, 1, 0)), beam))
    for y in (.6, 3.0):
        P.append(b((0, y, h - .10), (w, .22, .22)))
    s.add("beams", merged("Beams", P, material("wood")))
    for sx in (-1, 1):                                   # the two wings of the gate stand open against the wall
        cx = sx * (gw + .22 + .74); q = [b((cx, d - .26, gh / 2 + .02), (1.40, .06, gh - .06), "#d8443a", .01)]; L = np.hypot(1.2, gh - .45); an = np.arctan2(gh - .45, 1.2)
        q += [b((cx, d - .31, z), (1.40, .05, .14), trim) for z in (.12, gh / 2, gh - .10)] + [b((cx + k * .63, d - .322, gh / 2 + .02), (.14, .05, gh - .06), trim) for k in (-1, 1)]
        for z0, sg in ((gh * .27, 1), (gh * .75, -1)):
            l = np.hypot(1.1, gh / 2 - .2); V, F = box_geo((0, 0, 0), (l, .035, .10), .01, 2); q.append((apply(T(cx, d - .298, z0) @ Ry(-sg * sx * np.arctan2(gh / 2 - .2, 1.1)), V), F, trim))
        merged("Gate", q, material("paint"))
    # the loft with hay above the gate wings, a ladder, and bales on the floor
    top = [mesh("Ceiling", *box_geo((0, d / 2 - 2, h + .05), (w + .2, d + 4, .1), .001, 1), mix(hex_rgb(wall), 0, .25), material("planks", width=.3, axis=0), smooth=False)]
    for o in top:
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
    bales = [(-3.45, 4.55, 0, 8, 1.15), (-2.75, 4.35, 0, -12, 1.), (-3.2, 4.5, .46, 20, 1.), (3.35, 4.5, 0, -6, 1.15), (3.5, 3.6, 0, 80, 1.05), (3.42, 4.42, .50, 14, 1.), (-3.65, 2.9, 0, 78, 1.05)]
    for x, y, z, a, k in bales:
        K.place(K.hay("square"), (x, y, z), a, k)
    K.place(K.hay("round"), (2.45, 4.75, 0), 0, .72); K.place(K.pumpkin(), (-2.35, 3.75, 0), 0, 1.15); K.place(K.pumpkin(), (-2.72, 3.55, 0), 40, .8); K.place(K.bucket("#4fb7f0"), (2.55, 3.85, 0), 0, 1.25); K.place(K.drum(.24, .30), (2.95, 3.0, 0), 0)
    n = int(700 * detail); x, y = rg.uniform(-w / 2 + .1, w / 2 - .1, n), rg.uniform(-1.6, d - .2, n); a = rg.uniform(0, 2 * pi, n); L = rg.uniform(.05, .13, n); e = np.stack([np.cos(a), np.sin(a), 0 * a], 1) * L[:, None]; f = np.stack([-np.sin(a), np.cos(a), 0 * a], 1) * .005; c = np.stack([x, y, rg.uniform(.006, .016, n)], 1); V = np.stack([c - e - f, c + e - f, c + e + f + (0, 0, .004), c - e + f], 1).reshape(-1, 3); mesh("Straw", V, np.arange(4 * n).reshape(-1, 4), np.repeat(mix(hex_rgb("#f2c84f"), hex_rgb("#d99a2e"), rg.rand(n)[:, None]), 4, 0), material("matte"), smooth=False)
    warm = ("#ffd27a",); gay = ("#ff7a5e", "#ffd24a", "#5ac8f5", "#7ed957", "#c79bff"); at = []
    for i, (p, q, sag, k) in enumerate((((-w / 2 + .1, 4.9, 3.1), (w / 2 - .1, 4.9, 3.1), .42, 17), ((-w / 2 + .1, 2.9, 3.25), (w / 2 - .1, 3.1, 3.25), .55, 17), ((-w / 2 + .1, .9, 3.3), (w / 2 - .1, .7, 3.3), .45, 15))):
        o, B = light_string((p, q), sag, k, gay if party and i == 1 else warm); s.parts[f"lights{i}"] = o[1]; at += [B[len(B) // 4], B[3 * len(B) // 4]]; blink = o[1:]
        if party and i == 1:                              # the coloured bulbs take turns on the beat
            for j, m in enumerate(blink):
                s.ticks.append(lambda t, b, m=m, j=j: pulse(m, 1. if int(np.floor(b * 2)) % 5 == j else .45))
    if party:
        s.add("bunting", bunting(((-w / 2 + .15, 5.12, 3.02), (w / 2 - .15, 5.12, 3.02)), .30, 18))
    s.lamps += [tuple(p) for p in at]; H = lambda x, y: .0 * np.asarray(x, float) - .04 + 2.2 * smoothstep(12, 34, np.asarray(y, float)) + .5 * np.sin(np.asarray(x, float) * .16) * smoothstep(8, 20, np.asarray(y, float)); K.terrain(H, (-34, 34, d + .02, 62), 1.); woods(s, H, [(-2.6, 15), (3.4, 17), (-6., 20), (6.5, 22), (.4, 27), (-1.8, 30), (9, 26)], season, seed, detail=.6); K.fence(np.array([(-9., 11.), (9., 11.)]), height=H); clouds(s, seed); s.marks.update(left=(-1.1, 0), right=(1.1, 0), gate=(0, 4.6), back_left=(-2., 1.8), back_right=(2., 1.8)); return s


def pulse(o, k):
    """Brightness of glowing things, 0 to 1."""
    for m in o.data.materials:
        n = next((n for n in m.node_tree.nodes if n.type in ("EMISSION", "BSDF_PRINCIPLED")), None)
        if n:
            q = n.inputs["Strength" if n.type == "EMISSION" else "Emission Strength"]; m["full"] = m.get("full", q.default_value); q.default_value = m["full"] * k
