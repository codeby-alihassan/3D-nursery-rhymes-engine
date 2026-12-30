"""Farmer Joe: the adult template. Straw hat, moustache, checked-green shirt, denim dungarees, brown boots."""
import numpy as np
from ...core.geo import grid_faces, merged, rings_along
from ...core.materials import material
from ...core.mathx import Rx, T, apply, mix
from .. import hair as Hr, wardrobe as Wd

SKIN, HAIR, HAIR2, SHIRT, JEAN = "#d98f62", "#5a3a22", "#a87a4c", "#3fae5a", "#2f63b8"


def hairline(a):
    return np.interp(a, [0, .9, 1.3, 1.5, 1.7, 2.4, 3.15], [.72, .52, .06, -.06, .06, -.30, -.40])


def hat(ch, strands):
    H = ch.H; O = H.head_origin; at = lambda a, e, o: H.surface(np.array([a]), np.array([e]), o)[0] + O; g = Hr.Groom(ch.name + "_hair", HAIR, HAIR2, seed=3)
    for sg in (1, -1):
        for a in np.linspace(1.16, 3.05, 13):
            g.clump([at(sg * a, .52, .010), at(sg * a, mix(.52, hairline(a), .55), .028), at(sg * (a + .02), hairline(a) - .05, .006)], .038, flat=.5, up=(0, -1, 0) if a < 2.3 else (1, 0, 0), root=.8, tip=.10)
        for d in (0., .030):                                            # full moustache in two layers, high enough to leave the smile free
            g.clump([H.surface(np.array([sg * q]), np.array([e - d]), o)[0] + O for q, e, o in ((.012, -.375, .024), (.10, -.395, .036), (.21, -.435, .030), (.31, -.425, .022))], .027, flat=.66, up=(0, 0, 1), root=.70, mid=.40, tip=.12, frizz=.0014)
    top = at(0., np.pi / 2, 0.); R = np.abs(H.surface(np.array([np.pi / 2]), np.array([.42]), .0)[0][0]); z0 = at(np.pi / 2, .42, 0.)[2] - top[2]; cy = O[1] + .030; prof = [(1.72, -.030), (1.76, -.016), (1.70, .000), (1.30, .012), (1.10, .020), (1.07, .040), (1.04, .10), (.98, .165), (.86, .205), (.62, .225), (.30, .232), (.02, .232)]
    m = 72; a = np.arange(m) * 2 * np.pi / m; V = np.concatenate([np.stack([R * r * np.cos(a), R * r * 1.03 * np.sin(a), np.full(m, z) + .020 * (r > 1.2) * np.cos(2 * a)], 1) for r, z in prof] + [np.stack([R * 1.0 * np.cos(a), R * 1.03 * np.sin(a), np.full(m, .012)], 1)[::1]]); M = T(0, cy, top[2] + z0 + .020) @ Rx(-.10)
    brim = np.stack([np.arange(m), (np.arange(m) + 1) % m, len(prof) * m + (np.arange(m) + 1) % m, len(prof) * m + np.arange(m)], 1); uv = np.concatenate([np.stack([a * 4, np.full(m, k * .5)], 1) for k in range(len(prof) + 1)])
    from ...core.geo import mesh, subdiv
    h = mesh(ch.name + "_hat", apply(M, V), [grid_faces(len(prof), m), brim[:, ::-1]], "#f0c566", material("cloth"), coll=ch.coll, attrs=dict(uv=uv, rest=V)); subdiv(h, 1)
    ring = np.linspace(0, 2 * np.pi, 65); B = rings_along(np.stack([R * 1.085 * np.cos(ring), R * 1.118 * np.sin(ring), np.full(65, .044)], 1), np.full(65, .013), 10)[0]; band = merged(ch.name + "_hatband", [(apply(M, B), grid_faces(65, 10), "#d8352b")], material("cloth"), coll=ch.coll)
    cap = Hr.cap(H, ch.name + "_cap", "#4a2f1b", hairline); from mathutils import Matrix; cap.data.transform(Matrix.Translation(O.tolist())); return [("head", [cap, h, band] + g.build(strands=strands, coll=ch.coll))]


def outfit(ch):
    J = ch.J; neck = J["neck"][0][2]; hip = J["hips"][0][2]; w = hip + .16; top = neck - .10; Y = material("denim")
    Wd.cover(ch, sleeve=.80, leg=.97, boot=.24); Wd.shell(ch, "shirt", ["spine", "chest", "clavicle.L", "clavicle.R", "upperarm.L", "upperarm.R", "neck"], SHIRT, material("cloth"), .013, 8, zmin=w - .05, zmax=neck + .020); Wd.sleeve(ch, "sleeve", .86, lambda t: .062 - .006 * t + .010 * np.sin(np.pi * t), SHIRT, bands=[(0, SHIRT), (.86, "#7fd593")]); Wd.collar(ch, "collar", "#7fd593", r=.016, z=-.004, grow=.012)
    Wd.trousers(ch, "pants", w, .200, JEAN, off=.020, legs=(.115, .104)); Wd.bodice(ch, "waist", hip + .02, w + .014, JEAN, off=.028, mat=Y, n=6); Wd.panel(ch, "bib", w - .01, top, .125, JEAN, off=.024, taper=.80); Wd.panel(ch, "backbib", w - .01, top - .04, .095, JEAN, off=.022, taper=.75, back=True); z = mix(w, top, .55); Wd.panel(ch, "pocket", z - .045, z + .045, .055, "#4a80d4", off=.034, n=8, m=12)
    for q, sg in (("L", 1), ("R", -1)):
        P = Wd.over_shoulder(ch, sg * .080, top - .022, off=.024); Wd.strap(ch, "strap" + q, P, .0175, JEAN, Y, n=26); Wd.button(ch, "button" + q, np.add(P[0], [0, -.008, .004]), .015, "#ffd54a")
    Wd.boots(ch, "boot", "#8a5230", "#4b2c1a", "#a9683f", top=.250, scale=1.22)


SHEET = dict(
    name="Joe", skin=SKIN, blush_amount=.32, body_mix={"body/male-young": .70, "body/male-child": .30}, body=dict(height=1.92, arm=(.94, 1.20), hand=(1.12, 1.18), leg=(.86, 1.18), foot=(1.0, 1.05), torso=(.94, 1.10), neck=(.9, 1.10)),
    face=dict(size=1., eye_az=.400, eye_el=.010, eye_w=.186, eye_h=.224, eye_radii=(.0765, .050, .0925), eye_depth=.0365, nose_button=.104, nose_size=.066, nose_el=-.250, mouth_w=.205, mouth_el=-.545, skull=[((0, .032, .055), (.280, .278, .275), .10), ((0, -.036, -.085), (.302, .246, .218), .15), ((0, -.058, -.172), (.232, .215, .155), .12)]), eye=dict(iris="#1e4f8a", iris2="#6db3e8", size=.78, pupil=.37),
    lash=dict(color="#3a2414", len=.011, thick=.0018), brow=dict(color=HAIR, el=.330, w=.150, th=.0135, arch=.050, drop=.012), lips="#c4705a", lip_amount=.35, bones=[], hair=[hat], outfit=[outfit])
