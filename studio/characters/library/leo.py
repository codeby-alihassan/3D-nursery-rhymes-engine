"""Leo, studio version. Identity kept from the approved design: fair freckled skin, tall orange swoosh, big green eyes,
blue dungarees over a red-and-white striped tee, yellow boots, playful and a little clumsy."""
import numpy as np
from ...core.materials import material
from ...core.mathx import mix, smoothstep
from .. import hair as Hr, wardrobe as Wd

SKIN, HAIR, HAIR2, BLUE, RED, YELLOW = "#ffc8a1", "#c23c0a", "#ff9a3a", "#1f86e8", "#e2342c", "#ffc21f"


def hairline(a):
    return np.interp(a, [0, .5, .9, 1.25, 1.45, 1.62, 1.95, 2.5, 3.15], [.62, .60, .46, .20, .02, .16, -.02, -.40, -.50])


def quiff_bone(H, J):
    p = H.surface(np.array([0.]), np.array([.95]), .0)[0] + H.head_origin; return {"quiff": ("head", p, p + np.array([.02, -.03, .15]))}


def leo_hair(ch, strands):
    H = ch.H; O = H.head_origin; g = Hr.Groom(ch.name + "_hair", HAIR, HAIR2, seed=11); q = Hr.Groom(ch.name + "_quiff", HAIR, HAIR2, seed=5); at = lambda a, e, o: H.surface(np.array([a]), np.array([e]), o)[0] + O; up = (0, 0, 1)
    for sg in (1, -1):                                                     # sides and back: soft overlapping locks from the crown to a tidy edge
        for layer, (top, off, r) in enumerate(((1.12, .010, .040), (.92, .020, .040))):
            for i, a in enumerate(np.linspace(1.06, 3.10, 17) + layer * .06):
                e1 = hairline(min(a, np.pi)) - .035 - .030 * (i % 2) + .10 * layer; g.clump([at(sg * (a - .16 * (a < 2)), top, off), at(sg * (a - .04), mix(top, e1, .42), off + .024), at(sg * a, mix(top, e1, .76), off + .018), at(sg * (a + .05), e1, .005 + off * .3)], r, flat=.40, up=(0, -1, 0) if a < 2.3 else (1, 0, 0), root=.75, mid=.45, tip=.05, frizz=.0014)
    for a in np.linspace(-.9, .9, 9):                                      # top, combed back
        g.clump([at(a, 1.0, .010), at(a * 1.5, 1.32, .050), at(np.pi - a * 1.1 if a >= 0 else -np.pi - a * 1.1, 1.30, .050), at(np.pi - a if a >= 0 else -np.pi - a, .90, .018)], .046, flat=.5, up=(1, 0, 0), root=.8, tip=.25)
    rows = ((9, .84, .60, .185, .045), (7, .62, 1.28, .135, .050), (8, .74, .82, .200, .047), (7, .60, 1.05, .170, .046))
    for r, (n, w, e, h, rad) in enumerate(rows):                           # the swoosh: up from the brow, over and curling to his left
        for i, k in enumerate(np.linspace(-1, 1, n)):
            a = k * w; hh = h * (1 - .30 * abs(k) ** 2.2) * (1 + .05 * np.sin(i * 2.3 + r)); p = at(a, max(e, hairline(abs(a)) + .02), .002); s = .060 + .070 * (k + 1) / 2
            q.clump([p, p + [-.012 + .010 * k, -.036, hh * .34], p + [s * .22, -.022, hh * .78], p + [s * .80, .006, hh * 1.06], p + [s * 1.55, .020, hh * 1.02 + .012 * np.sin(i * 1.9)], p + [s * 2.05, .010, hh * 1.12]], rad, flat=.62, up=(0, -1, 0), root=.62, mid=.38, tip=.07, frizz=.0030)
    cap = Hr.cap(H, ch.name + "_cap", "#a83208", hairline); from mathutils import Matrix; cap.data.transform(Matrix.Translation(O.tolist()))
    return [("head", [cap] + g.build(strands=strands, coll=ch.coll)), ("quiff", q.build(strands=strands, coll=ch.coll))]


def outfit(ch):
    """Striped tee, blue dungarees with a pocket and gold buttons, red cuffs, yellow boots."""
    J = ch.J; neck = J["neck"][0][2]; w = .630; top = neck - .070; Y = material("denim"); ST = [(0, "#ffffff")] + [(k / 9, (RED, "#ffffff")[k % 2]) for k in range(9)]; st = [(0, "#ffffff")] + [(k / 7 + .0, (RED, "#ffffff")[k % 2]) for k in range(1, 7)]
    Wd.cover(ch, sleeve=.36, leg=.95, boot=.17); Wd.bodice(ch, "tee", .575, neck - .022, "#ffffff", off=.011, bands=ST, n=16, bones=("hips", "spine", "chest", "clavicle.L", "clavicle.R"))
    Wd.shell(ch, "yoke", ["chest", "clavicle.L", "clavicle.R", "upperarm.L", "upperarm.R", "neck"], "#ffffff", material("cloth", bands=ST), .010, 8, zmin=neck - .075, zmax=neck + .030, attrs=lambda P: dict(uv=np.stack([P[:, 0] * 2, (P[:, 2] - .52) / (neck - .542)], 1)))
    Wd.sleeve(ch, "sleeve", .46, lambda t: .040 + .012 * np.sin(np.clip(t * 1.1, 0, 1) * np.pi) ** .8 + .006 * t, "#ffffff", bands=st + [(6 / 7, RED)]); Wd.collar(ch, "collar", RED, r=.0120, z=.022, grow=.006)
    Wd.trousers(ch, "pants", w, .165, BLUE, off=.022, legs=(.086, .074), cuff="#ff5a3c", cuff_z=.205, cuff_r=.074); Wd.bodice(ch, "waist", .478, w + .012, BLUE, off=.024, mat=Y, n=7); Wd.panel(ch, "bib", w - .01, top, .092, BLUE, off=.024, taper=.80); Wd.panel(ch, "backbib", w - .01, top - .03, .070, BLUE, off=.022, taper=.75, back=True)
    z = mix(w, top, .56); Wd.panel(ch, "pocket", z - .032, z + .034, .040, "#3b9af2", off=.032, taper=1.06, n=8, m=12)
    for q, sg in (("L", 1), ("R", -1)):
        P = Wd.over_shoulder(ch, sg * .058, top - .020, off=.017); Wd.strap(ch, "strap" + q, P, .0130, BLUE, Y, n=26); Wd.button(ch, "button" + q, np.add(P[0], [0, -.007, .004]), .0125, YELLOW)
    Wd.boots(ch, "boot", YELLOW, "#ffffff", "#ffb000", top=.205)


def freckles():
    """Directions (azimuth, elevation) on both cheeks."""
    return [(sg * a, e) for sg in (1, -1) for a, e in ((.46, -.385), (.56, -.360), (.66, -.375), (.51, -.440), (.62, -.445), (.73, -.430))]


SHEET = dict(
    name="Leo", skin=SKIN, blush="#ff7a62", blush_amount=.36, body_mix={"body/male-child": .60, "body/female-baby": .40}, body=dict(height=1.50, arm=(.90, 1.80), hand=(1.24, 1.74), leg=(.82, 1.48), foot=(1.05, 1.15), torso=(.86, 1.18), neck=(.9, .95)),
    face=dict(nose_button=.090, ear_size=(.050, .065)), eye=dict(iris="#0d6b3c", iris2="#5fd98a", size=.76, pupil=.36), freckles=freckles(),
    lash=dict(color="#4a1c0a", len=.012, thick=.0016, wing=.15), brow=dict(color="#b5410f", el=.350, w=.135, th=.0105, arch=.040, drop=.025), lips="#d9776a", lip_amount=.45,
    bones=[quiff_bone], hair=[leo_hair], outfit=[outfit])
