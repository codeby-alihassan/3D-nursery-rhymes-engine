"""Mimi, studio version. Identity kept from the approved design: warm brown skin, dark-brown fringe and pigtails with
yellow ties, tall brown eyes, pink flower dress over a yellow tee, purple boots, cheerful and confident."""
import numpy as np
from ...core.geo import merged, sphere_geo
from ...core.materials import material
from ...core.mathx import Ry, Rz, S, T, apply, frame, mix, smoothstep
from .. import hair as Hr
from ..toon import direction
from .. import wardrobe as Wd

SKIN, HAIR, HAIR2, PINK, YELLOW = "#eca77a", "#2e1610", "#7a4229", "#ff4f93", "#ffcf2e"
TIE = (1.90, .56)      # where the pigtails are tied: azimuth, elevation


def hairline(a):
    return np.interp(a, [0, .6, 1.05, 1.35, 1.6, 1.9, 2.4, 3.15], [.66, .60, .40, .20, .16, -.12, -.42, -.52])


def pig_bones(H, J):
    out = {}
    for s, sg in (("L", 1), ("R", -1)):
        p = H.surface(np.array([sg * TIE[0]]), np.array([TIE[1]]), .03)[0] + H.head_origin; out[f"pigtail.{s}"] = ("head", p, p + np.array([sg * .06, 0, -.10]))
    return out


def arc(H, a, b, off, n=7, lift=.0):
    """Points along the head from direction a to b (az, el)."""
    da, db = direction(*a), direction(*b); t = np.linspace(0, 1, n)[:, None]; d = da * (1 - t) + db * t; d /= np.linalg.norm(d, axis=1, keepdims=True)
    az, el = np.arctan2(d[:, 0], -d[:, 1]), np.arcsin(d[:, 2]); return H.surface(az, el, np.interp(t[:, 0], np.linspace(0, 1, len(off)), off) + lift * np.sin(np.pi * t[:, 0]))


def mimi_hair(ch, strands):
    H = ch.H; O = H.head_origin; g = Hr.Groom(ch.name + "_hair", HAIR, HAIR2, seed=4); up = (0, 0, 1)
    for sg in (1, -1):
        tie = (sg * TIE[0], TIE[1])
        for k, e in enumerate(np.linspace(.86, 3.52, 23)):                 # from the parting, over the crown, down the back
            a = (sg * .03, e) if e < np.pi / 2 else (sg * (np.pi - .03), np.pi - e); g.clump(arc(H, a, tie, [.012, .034, .040, .026]) + O, .036, flat=.42, up=up, root=.9, mid=.3, tip=.42, frizz=.0016)
        for a in np.linspace(.60, 3.08, 16):                                # from the hairline up to the tie
            g.clump(arc(H, (sg * a, hairline(a) + .015), tie, [.004, .024, .026]) + O, .030, flat=.42, up=up, root=.62, mid=.4, tip=.45, frizz=.0016)
    for row, (n, w, e0, e1, r, lift) in enumerate(((13, 1.00, 1.18, .400, .042, .004), (11, .84, 1.08, .425, .038, .011))):   # fringe in two soft layers that hug the forehead
        for i, q in enumerate(np.linspace(-1, 1, n)):
            q = q + (.05 if row else 0); az1 = q * w; end = e1 + .17 * abs(q) ** 2.4 - .030 * (i % 2)
            P = [H.surface(np.array([az]), np.array([el]), off)[0] + O for az, el, off in ((q * .10, e0, .014), (q * w * .50, .98, .028 + lift), (az1 * .88, .76, .028 + lift), (az1 * 1.0, end + .10, .019 + lift * .7), (az1 * .97, end, .007 + lift * .4))]
            g.clump(P, r, flat=.34, up=(1, 0, 0), root=.55, mid=.45, tip=.07, frizz=.0010)
    for sg in (1, -1):                                                     # two soft locks in front of each ear
        for e0, a1, e1, r in ((1.00, 1.06, .10, .040), (.90, 1.20, -.10, .038)):
            P = [H.surface(np.array([sg * a]), np.array([e]), o_)[0] + O for a, e, o_ in ((.18, e0, .018), (mix(.2, a1, .55), mix(e0, e1, .36), .032), (a1 * 1.02, mix(e0, e1, .70), .024), (a1, mix(e0, e1, .90), .013), (a1 - .05, e1, .008))]; g.clump(P, r, flat=.36, up=(0, 1, 0), root=.6, mid=.45, tip=.05, frizz=.0010)
    out = [("head", [Hr.cap(H, ch.name + "_cap", "#2a150f", hairline)] + g.build(strands=strands, coll=ch.coll))]; out[0][1][0].location = O.tolist()
    from mathutils import Matrix
    out[0][1][0].data.transform(Matrix.Translation(O.tolist())); out[0][1][0].location = (0, 0, 0)
    for s, sg in (("L", 1), ("R", -1)):
        p = ch.rig.J[f"pigtail.{s}"][0]; g = Hr.Groom(f"{ch.name}_pigtail{s}", HAIR, HAIR2, seed=7 + sg)
        for k in range(11):
            a = k * 2 * np.pi / 10; rr = 0 if k == 10 else 1; dx, dy = np.cos(a) * .045 * rr, np.sin(a) * .050 * rr; curl = .050 + .02 * np.sin(k * 2.4); L = .285 + .035 * np.cos(k * 1.7)
            back = .030; P = [p, p + [sg * (.056 + dx * .5), dy * .5 + back * .3, .024 + .02 * rr * np.cos(a) * sg], p + [sg * .104 + dx, dy + back, -.045], p + [sg * .106 + dx * 1.2, dy * 1.25 + back, -.150], p + [sg * (.084 + curl * .2) + dx * .95, dy + back, -L * .80], p + [sg * (.080 + curl * 1.5) + dx * .4, dy * .5 + back, -L]]
            g.clump(P, .045, flat=.85, up=(0, 1, 0), root=.34, mid=.45, tip=.04, frizz=.0022)
        objs = g.build(strands=strands, coll=ch.coll); parts = []; F = frame(p + np.array([sg * .020, -.062, .012]), (sg * .30, -.93, .20), (sg * .50, .10, .86))
        for q in (1, -1):                                                   # ribbon bow: two puffed loops, knot and tails
            v, f = sphere_geo(28); k = np.clip(np.abs(v[:, 0] * .5 + .5 * q * v[:, 0] / np.maximum(np.abs(v[:, 0]), 1e-6) * 0 + .5 * v[:, 0] * q), 0, 1); x = (v[:, 0] * q + 1) / 2; w = np.stack([x * .092, v[:, 1] * .050 * (.30 + .85 * x ** .8), v[:, 2] * .020 * (.7 + .5 * x)], 1)
            w[:, 2] -= .016 * np.exp(-(w[:, 1] / .016) ** 2) * (v[:, 2] > 0) * smoothstep(.15, .6, x); w[:, 0] *= q; c = np.cos(q * .16); parts.append((apply(F, w + np.array([q * .010, .004, .008])), f, YELLOW))
            tl = np.linspace(0, 1, 8)[:, None]; from ...core.geo import tube_geo; parts.append((apply(F, tube_geo(np.array([q * .006, 0, .004]) + tl * np.array([q * .044, -.070, .002]), np.stack([.010 + .010 * tl[:, 0], np.full(8, .0035)], 1), 10, up=(0, 0, 1) if False else (1, 0, 0))[0]), tube_geo(np.zeros((8, 3)) + tl * [0, 0, 1], np.full(8, .01), 10)[1], "#f7b916"))
        v, f = sphere_geo(18); parts.append((apply(F, v * np.array([.019, .022, .019]) + np.array([0, 0, .014])), f, "#ffb21c"))
        bow = merged(f"{ch.name}_bow{s}", parts, material("cloth"), coll=ch.coll, attrs=None); objs.append(bow); out.append((f"pigtail.{s}", objs))
    return out


def outfit(ch):
    """Yellow puff-sleeve tee, pink pinafore with flower and buttons, white socks, purple boots with a gold star."""
    J = ch.J; neck = J["neck"][0][2]; hip = J["hips"][0][2]; Y = material("cloth"); ch.waist = w = .600; top = neck - .075
    Wd.cover(ch, sleeve=.30, leg=.12, boot=.17); Wd.shell(ch, "tee", ["hips", "spine", "chest", "clavicle.L", "clavicle.R", "upperarm.L", "upperarm.R", "neck"], YELLOW, Y, .009, 10, zmin=w - .012, zmax=neck + .030)
    Wd.sleeve(ch, "sleeve", .40, lambda t: .034 + .030 * np.sin(np.clip(t * 1.02, 0, 1) * np.pi) ** .75, YELLOW, bands=[(0, YELLOW), (.86, "#ffffff")]); Wd.collar(ch, "collar", "#ffffff", r=.0120, z=.022, grow=.006)
    Wd.bodice(ch, "bodice", w - .012, top, PINK, off=.021, dip=.0, bands=[(0, PINK)]); Wd.skirt(ch, "skirt", w + .012, .375, .125, PINK, bands=[(0, PINK), (.80, "#ffffff"), (.915, YELLOW)])
    s = Wd.torso_section(ch, [top, neck - .01])
    for q, sg in (("L", 1), ("R", -1)):
        x = .056; Wd.strap(ch, "strap" + q, Wd.over_shoulder(ch, sg * x, top - .014), .0125, PINK, Y, n=26)
        M = T(sg * x, s[0][2] - s[0][1] - .024, top - .016); v, f = sphere_geo(16); o = merged(ch.name + "_button" + q, [(apply(M, v * [.0115, .006, .0115]), f, YELLOW)], material("plastic"), coll=ch.coll); ch.rig.attach(o, "chest"); ch.objects[o.name] = o
    z = mix(w, top, .52); q = Wd.torso_section(ch, [z])[0]; parts = []; M = T(0, q[2] - q[1] - .024, z)
    for i in range(5):
        a = i * 2 * np.pi / 5 + np.pi / 2; v, f = sphere_geo(16); parts.append((apply(M, v * [.0175, .0070, .0175] + [np.cos(a) * .0205, 0, np.sin(a) * .0205]), f, "#ffffff"))
    v, f = sphere_geo(16); parts.append((apply(M, v * [.0140, .0095, .0140] + [0, -.004, 0]), f, "#ffb300")); o = merged(ch.name + "_flower", parts, material("plastic"), coll=ch.coll); ch.rig.attach(o, "chest"); ch.objects[o.name] = o
    Wd.leg_tube(ch, "sock", .62, .86, lambda t: .047 + .005 * smoothstep(.16, .02, t), "#ffffff"); Wd.boots(ch, "boot", "#8e4dff", "#ffffff", "#ffffff", top=.215, badge=lambda M: Wd.star_geo(M, .022, "#ffe14d"))


SHEET = dict(
    name="Mimi", skin=SKIN, body_mix={"body/female-child": .55, "body/female-baby": .45}, body=dict(height=1.46, arm=(.88, 1.78), hand=(1.22, 1.72), leg=(.80, 1.72), foot=(1.05, 1.15), torso=(.86, 1.16), neck=(.9, .95)),
    face=dict(), eye=dict(iris="#5a2a10", iris2="#c9803a", size=.76, pupil=.36), lids="#c86a6a",
    lash=dict(color="#1c0b07", len=.020, thick=.0018, wing=.42), brow=dict(color=HAIR, el=.345, w=.140, th=.0082, arch=.045, drop=.030),
    bones=[pig_bones, Wd.skirt_bones(.600, .385, .125, .118, .096)], hair=[mimi_hair], outfit=[outfit])
