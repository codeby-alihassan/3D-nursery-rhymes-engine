"""Vehicles that children ride in. The vehicle stands still around (0, 0), so every movement, camera and light works as usual; the landscape rolls past instead."""
import bpy
import numpy as np
from . import kit as K
from .sets import GREENS, LAWN, Set, clouds, hills, register, woods
from ..core.geo import box_geo, cyl_geo, merged, set_matrix, sphere_geo, tube_geo
from ..core.materials import material
from ..core.mathx import Rx, Ry, Rz, T, apply, hex_rgb, mix, pi, smoothstep, S

FLOOR, SILL, ROOF, CAB = .36, .86, 2.20, .20   # heights of the bus in metres: floor, lower edge of the open side, ceiling, lower floor of the driver
WHEEL = np.array([1.985, 0, 1.352])            # middle of the steering wheel as long as nobody drives; `hands_on` moves it between the hands of the driver
HALF = 2.55                                    # half the length of the passenger room


def _slab(c, d, r, col, seg=4): return (*box_geo(c, d, r, seg), col)


def _band(x0, x1, y, f, lo, col, n=120, t=.012):
    """Painted wave on a flat side: everything between height lo and the curve f(x)."""
    x = np.linspace(x0, x1, n); V = np.concatenate([np.stack([x, np.full(n, y), np.full(n, lo)], 1), np.stack([x, np.full(n, y), f(x)], 1)]); F = np.stack([np.arange(n - 1), np.arange(1, n), n + np.arange(1, n), n + np.arange(n - 1)], 1); return V, F, col


def _towards(yaw): return Rz(yaw)


def _wheel(r=.37, w=.24, petals=("#ff6b5e", "#ffc53d", "#66c454", "#4fb7f0", "#b07ff0")):
    """Big soft tyre with a flower cap, so that everybody sees it turning. The axle points along Y."""
    P = [(*cyl_geo((0, -w / 2, 0), (0, w / 2, 0), r, m=48, bevel=.055), "#343942"), (*cyl_geo((0, -w / 2 - .012, 0), (0, w / 2, 0), r * .66, m=40, bevel=.02), "#fff6e6")]
    for i, c in enumerate(petals):
        a = 2 * pi * i / len(petals); q = sphere_geo(18); P.append((q[0] * (.078, .022, .078) + (np.cos(a) * .115, -w / 2 - .016, np.sin(a) * .115), q[1], c))
    q = sphere_geo(18); o = merged("wheel", P + [(q[0] * (.058, .034, .058) + (0, -w / 2 - .022, 0), q[1], "#ffe066")], material("gloss")); o["wheel"] = r; return o


def bus(col="#19b5b0", second="#fff3d9", trim="#ff7a59", roof="#ffc93c", seats=("#ff8fa3", "#ffc53d", "#8fd3ff", "#a5dd7e", "#c9a6ff")):
    """Open-sided singing bus with a friendly face, a scalloped roof and flower wheels; it drives towards +X. Children stand on its floor (FLOOR), visible from the hips up."""
    y = 1.0; L = HALF + .12; body, soft = [], []; wave = lambda x: .60 + .055 * np.sin(x * 2 * pi / 1.9)
    for s in (-1, 1):                                                 # two low sides with a painted wave
        body += [_slab((0, s * y, .575), (2 * L, .10, .60), .048, second), _band(-L + .05, L - .05, s * (y + .0505), wave, .285, col), _band(-L + .05, L - .05, s * (y + .0525), lambda x: wave(x) + .036, .0, trim)]
        v, f, c = body[-1]; n = len(v) // 2; v[:n, 2] = wave(v[:n, 0]) - .004; body[-1] = (v, f if s < 0 else f[:, ::-1], c); body[-2] = (body[-2][0], body[-2][1] if s < 0 else body[-2][1][:, ::-1], col)
        body.append((*tube_geo([(-L + .03, s * y, SILL + .012), (L - .03, s * y, SILL + .012)], [.040] * 2, 14), trim))
        for x in (-L + .02, L - .02):
            body.append((*tube_geo([(x, s * y, .80), (x, s * y, ROOF + .04)], [.036] * 2, 14), second))
        for wx in (-1.72, 1.72):                                      # mudguards
            a = np.linspace(-.06, pi + .06, 26); body.append((*tube_geo(np.stack([wx + .45 * np.cos(a), np.full(26, s * (y + .075)), .37 + .45 * np.sin(a)], 1), [.050] * 26, 12, up=(0, 1, 0)), trim)); body.append((*cyl_geo((wx, s * (y + .056), .37), (wx, s * (y + .062), .37), .42, m=40, bevel=.001), "#2c3a44"))
    for x in (-1.35, 0, 1.35):                                        # thin poles only on the far side: nothing stands in front of a face
        body.append((*tube_geo([(x, y, .85), (x, y, ROOF + .04)], [.030] * 2, 12), second))
    body += [_slab((0, 0, FLOOR - .035), (2 * L - .06, 2 * y - .06, .07), .02, "#e8b878"), _slab((-L, 0, .60), (.11, 2 * y + .08, .66), .05, second), _slab((L, 0, .62), (.11, 2 * y + .08, .70), .05, second)]
    body += [_slab((L + .42, 0, .62), (.98, 1.66, .72), .26, col, 9), _slab((L + .40, 0, .30), (1.02, 1.74, .12), .055, second)]; nx = L + .91     # nose
    a = np.linspace(-1.05, 1.05, 30); body.append((*tube_geo(np.stack([nx + .012 - .10 * np.abs(np.sin(a)) ** 3, .42 * np.sin(a), .60 - .18 * np.cos(a)], 1), .021 + .010 * np.cos(a), 10), "#6d3328")); q, g = sphere_geo(32)     # smile
    for s in (-1, 1):                                                 # headlights as big round eyes that look ahead and a little towards the audience
        c = np.array([nx - .085, s * .40, .885]); ball = lambda r, off, d: (q * r) @ _towards(off)[:3, :3].T + c + d * np.array(_towards(off)[:3, 0]); look = -.30
        body += [(q * (.215, .225, .235) + c, g, "#ffffff"), (ball((.030, .138, .152), look, .196), g, "#7a4a2b"), (ball((.030, .092, .104), look, .210), g, "#24140d"), (q * (.022, .036, .040) + c + (.206, -.105 + .02 * s, .078), g, "#ffffff"), (q * (.016, .018, .020) + c + (.222, -.020, -.052), g, "#ffffff")]
        body += [(q * (.060, .098, .080) + (nx - .045, s * .575, .60), g, "#ff9d92"), (*tube_geo(np.stack([np.full(12, c[0] + .10), c[1] + s * .02 + .115 * np.linspace(-1, 1, 12), c[2] + .262 + .040 * (1 - np.linspace(-1, 1, 12) ** 2)], 1), .010 + .011 * (1 - np.linspace(-1, 1, 12) ** 2), 10), "#0f7f7c")]
    for i, x in enumerate(np.arange(-2.05, 1.3, .82)):                 # row of seat backs along the far side
        soft.append(_slab((x, .66, .74), (.66, .16, .72), .075, seats[i % len(seats)], 5)); soft.append(_slab((x, .50, .62), (.66, .42, .14), .06, seats[i % len(seats)], 4))
    a = np.linspace(0, 2 * pi, 41); q = sphere_geo(18)
    helm = merged("steering", [(*tube_geo(np.stack([.212 * np.cos(a), .212 * np.sin(a), 0 * a], 1), [.019] * 41, 12), "#7a4a2b"), (q[0] * (.052, .052, .026), q[1], trim), (*tube_geo([(0, 0, -.01), (0, 0, -.70)], [.019] * 2, 10), "#8a949c")] + [(*tube_geo([(0, 0, -.004), (.205 * np.cos(u), .205 * np.sin(u), 0)], [.013] * 2, 8), "#a9682f") for u in (0, 2 * pi / 3, 4 * pi / 3)], material("gloss")); helm["steer"] = 1; set_matrix(helm, T(*WHEEL) @ Rz(np.radians(-12)) @ Ry(-.95))
    top = [_slab((.02, 0, ROOF + .10), (2 * L + .30, 2 * y + .30, .17), .080, roof, 6)]; w = .3265; n = int((2 * L + .22) / w)     # roof with coloured scallops
    for s in (-1, 1):
        for i in range(n):
            x = -L - .10 + w * (i + .5); b = np.linspace(pi, 2 * pi, 15); V = np.concatenate([[(x, s * (y + .135), ROOF + .055)], np.stack([x + w / 2 * np.cos(b), np.full(15, s * (y + .135)), ROOF + .055 + .150 * np.sin(b)], 1)]); F = np.stack([np.zeros(14, int), np.arange(1, 15), np.arange(2, 16)], 1); top.append((V, F, (trim, second)[i % 2]))
    z = ROOF + .185
    for s in (-1, 1):
        top.append((*tube_geo([(-1.7, s * .62, z + .10), (1.2, s * .62, z + .10)], [.018] * 2, 10), "#c98a45"))
        top += [(*tube_geo([(x, s * .62, z - .02), (x, s * .62, z + .10)], [.016] * 2, 8), "#c98a45") for x in (-1.7, -.7, .3, 1.2)]
    top += [_slab((-1.10, 0, z + .20), (.78, .50, .40), .06, "#ff8f7a", 4), _slab((-1.10, -.253, z + .20), (.10, .02, .40), .008, "#fff3d9", 2), _slab((-.22, .05, z + .15), (.66, .46, .30), .06, "#6f8ff0", 4), _slab((-.22, -.185, z + .15), (.08, .02, .30), .008, "#ffe066", 2), (sphere_geo(26)[0] * .24 + (.52, -.05, z + .22), sphere_geo(26)[1], "#66c454"), (*tube_geo([(-1.10 - .10, 0, z + .41), (-1.10 - .06, 0, z + .47), (-1.10 + .06, 0, z + .47), (-1.10 + .10, 0, z + .41)], [.014] * 4, 8), "#7a4a2b")]
    shell = merged("busbody", body, material("gloss")); seat = merged("busseats", soft, material("cloth")); lid = merged("busroof", top, material("paint")); wheels = []
    for x in (-1.72, 1.72):
        for s in (-1, 1):
            o = _wheel(); o.location = (x, s * (y + .06), .37); o.rotation_euler = (0, 0, 0 if s < 0 else pi); wheels.append(o)
    lid.visible_shadow = False                                        # the roof keeps the sky out of the picture, not the sun off the faces
    bpy.context.view_layer.update(); return K.group("Bus", [K.group("BusBody", [shell, seat, lid, helm]), *wheels])


def hands_on(scene, helm, at):
    """Put the steering wheel between the hands of whoever stands at the driver's place, tall or small. Returns its resting matrix, or None without a driver."""
    who = [c for n, c in scene.chars.items() if hasattr(c, "rig") and hasattr(c.rig, "obj") and n in scene.people and np.hypot(*(np.asarray(scene.people[n]["world"][0][:2]) - at)) < .45]
    if not who:
        return None
    arm = who[0].rig.obj; P = []
    for i in np.unique(np.linspace(0, scene.n - 1, 7).astype(int)):
        bpy.context.scene.frame_set(int(i) + 1); bpy.context.view_layer.update(); P.append([np.array(arm.matrix_world @ ((arm.pose.bones[f"hand.{q}"].head + arm.pose.bones[f"middle1.{q}"].head) / 2)) for q in "LR"])
    L, R = np.median(np.array(P), 0); a = np.arctan2(L[1] - R[1], L[0] - R[0]) - pi / 2; return T(*((L + R) / 2 + (.02 * np.cos(a), .02 * np.sin(a), .012))) @ Rz(a) @ Ry(-.95) @ S(float(np.clip(np.linalg.norm(L - R) / .424, .7, 1.15)))


def belt(s, name, protos, pts, tile, speed, scale=(.8, 1.2), seed=0, wind=0., copies=5):
    """Plants or stones that roll past for ever: the same tile again and again, moved back by one tile whenever it has passed."""
    rg = np.random.RandomState(seed); pts = np.asarray(pts, float); n = len(pts); k = np.arange(copies) - copies // 2; P = np.concatenate([pts + (i * tile, 0, 0) for i in k]); rep = lambda q: np.tile(q, copies)
    o = K.scatter(name, protos, P, rep(rg.rand(n) * 6.28), rep(rg.uniform(*scale, n)), rep(rg.randint(0, len(protos), n)), wind=wind); s.ticks.append(lambda t, b: setattr(o, "location", (-((speed * t) % tile), 0, 0))); return o


def passing(s, objs, loop, speed):
    """Single things such as houses that pass by. objs: [(object, x, y, z, yaw, scale)]."""
    for o, x, y, z, yaw, k in objs:
        def go(t, b, o=o, x=x, y=y, z=z, yaw=yaw, k=k): K.place(o, ((x - speed * t + loop / 2) % loop - loop / 2, y, z), yaw, k)
        s.ticks.append(go); go(0., 0.)


@register("bus", tags="outdoor bus ride road travel drive wheels journey trip school vehicle", indoor=False)
def bus_ride(seed=0, season="summer", detail=1., view="country", speed=2.6, bumps=(), col="#19b5b0", second="#fff3d9", trim="#ff7a59", roof="#ffc93c"):
    """Children on an open singing bus while the landscape rolls past. view: country or town. speed in metres per second, 0 = waiting at the stop. bumps: beats on which the bus hops over a bump. The driver's place is the mark `driver`."""
    s = Set("bus", light="morning"); rg = np.random.RandomState(seed + 5); g, far = LAWN[season]; H = lambda x, y: hills(x, y, seed, 16., 3.4) * smoothstep(4.5, 9., np.asarray(y, float))
    s.add("ground", K.terrain(H, (-70, 70, -14, 70), 1., g, far)); road = [_slab((0, -.1, -.03), (150, 6.0, .075), .01, "#707987", 1), _slab((0, 3.05, .0), (150, .30, .16), .03, "#e9e4d8", 2), _slab((0, -3.25, .0), (150, .30, .16), .03, "#e9e4d8", 2)]; merged("road", road, material("matte"))
    dash = merged("dashes", [_slab((x, -1.95, .012), (1.0, .12, .010), .004, "#fff3d9", 1) for x in np.arange(-31.2, 31.3, 2.4)], material("paint")); s.ticks.append(lambda t, b: setattr(dash, "location", (-((speed * t) % 2.4), 0, 0)))
    c = [mix(hex_rgb(g), hex_rgb("#eaff9a"), .06), mix(hex_rgb(g), hex_rgb("#eaff9a"), .46)]; tile = 6.
    if season != "winter":
        for name, y0, y1, k, copies in (("verge", -7.2, -3.45, 2300, 3), ("meadow", 3.25, 9.5, 2600, 5)):
            belt(s, name, [K.tuft(i, .070, 13, c, .0125) for i in range(4)], np.c_[K.spread(rg, int(k * detail), (0, tile, y0, y1)), np.zeros(int(k * detail))][:, :3], tile, speed, (.7, 1.3), seed + 20 + int(y1), .10 * s.wind, copies)
        P = K.spread(rg, 26, (0, tile, 3.5, 8.5), None, .25); Q = K.spread(rg, 9, (0, tile, -6.2, -3.7), None, .25); P = np.concatenate([P, Q]); belt(s, "blossoms", [K.flower(k, q, .17 + .02 * i, i) for i, (k, q) in enumerate((("daisy", "#ffffff"), ("tulip", "#ff5a6e"), ("daisy", "#ffd1e6"), ("tulip", "#ffc53d"), ("daisy", "#c9a6ff")))], np.c_[P, 0 * P[:, 0]], tile, speed, (.8, 1.2), seed + 2, .07 * s.wind, 5)
    fen = K.fence([(-33, 5.2), (33, 5.2)], .62); s.ticks.append(lambda t, b: setattr(fen, "location", (-((speed * t) % .30), 0, 0)))
    trees = [K.tree(seed * 10 + i, 3.2, k, GREENS[season], "#ff4a3d" if i == 0 else None, detail) for i, k in enumerate(("round", "tall", "cloud"))]; T_ = 16.; belt(s, "waytrees", trees, [(1.2, 8.4, 0), (5.8, 11.5, .0), (9.4, 8.0, 0), (13.6, 10.4, 0), (15.2, 14.5, 0)], T_, speed, (.72, 1.05), seed + 3, .012 * s.wind, 5)
    belt(s, "waybushes", [K.bush(seed + i, .42, GREENS[season], ("#ff5a6e", None, "#ffffff")[i]) for i in range(3)], [(.4, 6.3, 0), (3.6, 6.6, 0), (7.4, 6.2, 0), (11.2, 6.7, 0), (14.1, 6.3, 0)], T_, speed, (.8, 1.3), seed + 4, .02 * s.wind, 5)
    L = 56.
    if view == "town":
        passing(s, [(K.house(seed + i), -24.5 + 7. * i, 12.2, 0, 0, 1.15) for i in range(8)], L, speed)
    else:
        passing(s, [(K.barn(), -21, 17, .2, 12, 1.0), (K.silo(), -16.4, 18, .2, 0, 1.0), (K.house(seed), -4, 14.5, 0, 0, 1.15), (K.windmill(), 6.5, 15.5, 0, 0, 1.15), (K.hay("round"), 11, 9.6, 0, 20, 1.), (K.hay("round"), 12.6, 10.2, 0, -30, 1.), (K.house(seed + 3), 20, 14.5, 0, 0, 1.15)], L, speed)
    far_pts = K.spread(rg, 46, (-45, 45, 24, 52), None, 4.); woods(s, H, far_pts, season, seed, h=(2.2, 3.2), detail=.6); clouds(s, seed + 4, drift=-.45)
    v = s.add("bus", bus(col, second, trim, roof)); body = next(o for o in v.children if o.name.startswith("BusBody")); W = [(o, np.array(o.matrix_basis)) for o in v.children if o.get("wheel")]; helm = next(o for o in body.children if o.get("steer")); rest = [np.array(helm.matrix_basis)]

    def fit(scene):
        m = hands_on(scene, helm, s.marks["driver"]); rest[0] = rest[0] if m is None else m
    s.fits.append(fit)

    def drive(t, b):
        set_matrix(body, T(0, 0, (.010 * abs(np.sin(b * pi)) + .003 * np.sin(t * 19.)) * (speed > 0) + .075 * sum(np.sin(np.clip((b - q) / .55, 0, 1) * pi) for q in bumps)))
        set_matrix(helm, rest[0] @ Rz(.18 * np.sin(b * pi)))          # turns with the hands of the movement `drive`
        for o, m in W:
            set_matrix(o, m @ Ry((1 if m[0, 0] > 0 else -1) * speed * t / o["wheel"]))
    s.ticks.append(drive); drive(0., 0.)
    s.ground = lambda x, y: np.where((np.abs(np.asarray(x, float)) < HALF + .05) & (np.abs(np.asarray(y, float)) < .98), np.where(np.asarray(x, float) > 1.30, CAB, FLOOR), H(np.asarray(x, float), np.asarray(y, float))); s.marks.update(driver=(1.66, .068), back=(-2.0, 0), middle=(0, 0)); return s
