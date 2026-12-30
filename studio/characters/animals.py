"""Friendly animals from one generator: cow, sheep, pig, horse, dog, cat, duck, chick. Own skeleton, blinking eyes, singing mouths, dance clips."""
import math
import bpy
import numpy as np
from ..core.geo import link, merged, mesh, sphere_geo, subdiv, tube_geo
from ..core.materials import material
from ..core.mathx import Rx, Ry, Rz, S, T, apply, bezier, eyelid, hex_rgb, mix, pi, smoothstep, spline, unit

L_ = lambda *q: q
SPECIES = dict(
    cow=dict(h=1.18, col="#fffaf2", spots="#5a3a2c", belly=None, muzzle="#ffb3a7", ear=("#5a3a2c", (.15, .028, .075), 12), horns="#f2dcae", hoof="#4a352c", iris=("#4a2c1a", "#a0662c"), tail="tuft", leg=.078, bell=True, nose="big"),
    sheep=dict(h=1.05, col="#fff8ec", wool=True, face="#f3c9a6", muzzle="#ffdfc4", ear=("#f3c9a6", (.13, .026, .06), 28), hoof="#7a5a48", iris=("#5a3412", "#c98a3a"), tail="puff", leg=.055, legcol="#f3c9a6", nose="small"),
    pig=dict(h=1.0, col="#ffa9b5", muzzle="#ff8fa0", ear=("#ff96a6", (.075, .028, .095), -48), hoof="#c9606f", iris=("#3a2a5a", "#7a6ad0"), tail="curl", leg=.07, nose="snout", fat=1.12),
    horse=dict(h=1.35, col="#c98a4e", muzzle="#f3d9b8", ear=("#c98a4e", (.050, .032, .105), -78), point=True, mane="#6b3a1e", hoof="#4a352c", iris=("#4a2c1a", "#a0662c"), tail="hair", leg=.066, long=1.12, neck=.16, nose="big", blaze="#fffaf0"),
    dog=dict(h=.86, col="#e8b26a", belly="#fff4e0", muzzle="#fff4e0", ear=("#a8683a", (.105, .032, .300), 75), patch="#bd7a42", hoof="#fff4e0", iris=("#4a2c1a", "#a0662c"), tail="wag", leg=.062, nose="button", scale=.72, collar="#e8403a"),
    cat=dict(h=.80, col="#ff9f4a", belly="#fff4e0", muzzle="#fff4e0", ear=("#ff9f4a", (.092, .036, .122), -62), point=True, stripes="#d9702a", hoof="#fff4e0", iris=("#3f8a2c", "#b6e05a"), tail="long", leg=.050, nose="tiny", scale=.64, whiskers=True),
    duck=dict(h=.62, bird=True, col="#fffdf5", beak="#ff9a1f", iris=("#23324a", "#4a7ab0"), scale=.78, neck=.065, tuft=True),
    chick=dict(h=.46, bird=True, col="#ffd93b", beak="#ff8f1f", iris=("#3a2416", "#7a4a20"), scale=.60, neck=0., tuft=True))
BONES = ["root", "body", "head", "earL", "earR", "tail", "legFL", "legFR", "legBL", "legBR", "lidL", "lidR", "mouth", "wingL", "wingR", "collar", "rimL", "rimR", "glintL", "glintR"]
DIALS = "x y z yaw pitch roll squash hx hy hz ear tail fl fr bl br blink open wing up la ra lo ro".split(); IX = {k: i for i, k in enumerate(DIALS)}      # up: stands on the hind legs; la, ra: front leg as an arm, 0 hangs, 1.6 forward, 2.9 up; lo, ro: how far out to the side
SHUT = 1.86          # how far an eyelid turns to close the eye
LEAN = 1.13          # radians the body turns when a four-legged animal stands up
TALLER = .30         # how much taller it is then


def on(c, r, az, el): return np.asarray(c) + np.asarray(r) * np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])


def rot(x, y, z, p):
    """Turns points p (n, 3) by Euler angles about x, then y, then z."""
    a, b = np.cos(x), np.sin(x); p = np.stack([p[:, 0], a * p[:, 1] - b * p[:, 2], b * p[:, 1] + a * p[:, 2]], 1); a, b = np.cos(y), np.sin(y); p = np.stack([a * p[:, 0] + b * p[:, 2], p[:, 1], a * p[:, 2] - b * p[:, 0]], 1); a, b = np.cos(z), np.sin(z); return np.stack([a * p[:, 0] - b * p[:, 1], b * p[:, 0] + a * p[:, 1], p[:, 2]], 1)


def level(lean, x, y, z):
    """Head angles that keep the head upright on a body that has turned by `lean`."""
    n = len(x); E = np.eye(3); C = np.stack([rot(lean, 0 * x, 0 * x, rot(x, y, z, np.tile(e, (n, 1)))) for e in E], 2); return np.arctan2(C[:, 2, 1], C[:, 2, 2]), -np.arcsin(np.clip(C[:, 2, 0], -1, 1)), np.arctan2(C[:, 1, 0], C[:, 0, 0])


class Animal:
    def __init__(self, kind, name=None, **over):
        from ..environments.kit import blob_geo
        sp = self.sp = {**SPECIES[kind], **over}; self.kind, self.name = kind, name or kind; self.scale = sp.get("scale", 1.); self.objects, self.keyed = {}, []; bird = sp.get("bird"); fat, lg, nk = sp.get("fat", 1.), sp.get("long", 1.), sp.get("neck", 0.); col = hex_rgb(sp["col"])
        if bird:
            B = [((0, .04, .30), (.215, .25, .215), "body"), ((0, .24, .36), (.10, .12, .08), "tail")]; hc, hr = np.array([0, -.10, .61 + nk]), np.array([.228, .208, .212]); B += [((0, -.05, .46 + nk * .5), (.12, .12, .13), "head"), (hc, hr, "head")]; hip = {}
        else:
            hc, hr = np.array([0, -.44 * lg, .925 + nk]), np.array([.292, .262, .268]); B = [((0, .12 * lg, .50), (.27 * fat, .36 * lg, .26 * fat), "body"), ((0, -.18, .52), (.24 * fat, .22, .245 * fat), "body"), ((0, -.31 * lg, .70 + nk * .5), (.15, .17, .19 + nk * .4), "head"), (hc, hr, "head"), (hc + (0, -.175 - .05 * (lg - 1), -.095), (.180, .125, .112), "head")]; hip = {k: np.array([sx * .150 * fat, y * lg, .40]) for k, sx, y in (("legFL", 1, -.20), ("legFR", -1, -.20), ("legBL", 1, .30), ("legBR", -1, .30))}
        piv = dict(root=(0, 0, 0), body=(0, .1, .3 if not bird else .1), head=(0, -.22 * lg, .62) if not bird else (0, -.03, .42), tail=(0, .46 * lg, .60) if not bird else (0, .20, .34), mouth=hc, collar=(0, -.265 * lg, .665 + nk * .4), wingL=(.19, .0, .38), wingR=(-.19, .0, .38), **({k: tuple(v) for k, v in hip.items()} or dict(legFL=(.09, 0, .16), legFR=(-.09, 0, .16)))); eye = {}; er = np.array([.088, .046, .108]) * (1. if not bird else .74)
        for s, k in (("L", 1), ("R", -1)):
            eye[s] = on(hc, hr * .965, k * (.50 if not bird else .56), .20); piv["lid" + s] = piv["rim" + s] = piv["glint" + s] = tuple(eye[s]); piv["ear" + s] = tuple(on(hc, hr * .93, k * (1.15 if abs(sp.get("ear", (0, 0, 0))[2]) < 60 else 1.22 if sp.get("ear", (0, 0, 0))[2] > 60 else .62), .55 if sp.get("ear", (0, 0, 0))[2] > 60 else .62)) if not bird else tuple(hc)
        for k in BONES:
            piv.setdefault(k, piv["body"])
        self.head_centre, self.head_radii, self.piv = hc, hr, piv; self._arm(piv)
        V, F = blob_geo([(c, r) for c, r, _ in B], .09, .014); D = np.stack([(np.linalg.norm((V - c) / np.asarray(r), axis=1) - 1) * min(r) for c, r, _ in B], 1); w = np.exp(-(D - D.min(1, keepdims=True)) / .035); w /= w.sum(1, keepdims=True); W = np.zeros((len(V), len(BONES)))
        for j, (_, _, b) in enumerate(B):
            W[:, BONES.index(b)] += w[:, j]
        C = np.tile(col, (len(V), 1)); on_head = W[:, BONES.index("head")]; rg = np.random.RandomState(5)
        if sp.get("belly"):
            C = mix(C, hex_rgb(sp["belly"]), (smoothstep(.40, .30, V[:, 2]) * (1 - on_head))[:, None])
        if sp.get("spots"):
            P = np.array([(.24, -.02, .62), (-.26, .20, .55), (.18, .38, .60), (-.12, -.20, .70), (.02, .30, .74), (-.24, .42, .44)]); R = np.array([.15, .17, .13, .10, .13, .10]); q = (np.linalg.norm(V[:, None] - P[None], axis=2) + .022 * np.sin(V @ np.array([31., 17, 23]))[:, None] - R).min(1); C = mix(C, hex_rgb(sp["spots"]), smoothstep(.010, -.010, q)[:, None]); e = V - eye["L"]; C = mix(C, hex_rgb(sp["spots"]), (smoothstep(.190, .172, np.linalg.norm(e * (1, .6, .85), axis=1)))[:, None])
        if sp.get("patch"):                               # one eye wears a patch
            C = mix(C, hex_rgb(sp["patch"]), (smoothstep(.172, .158, np.linalg.norm((V - eye["L"] - (.012, 0, .012)) * (1, .6, .88), axis=1)))[:, None])
        if sp.get("stripes"):
            C = mix(C, hex_rgb(sp["stripes"]), (smoothstep(.55, .75, np.sin(V[:, 1] * 38 + 3 * np.abs(V[:, 0]))) * smoothstep(.46, .56, V[:, 2]) * (1 - on_head * .0) * (V[:, 1] > -.38))[:, None])
        if sp.get("face"):
            C = mix(C, hex_rgb(sp["face"]), smoothstep(.45, .75, on_head)[:, None])
        if sp.get("blaze"):
            C = mix(C, hex_rgb(sp["blaze"]), (smoothstep(.055, .040, np.abs(V[:, 0])) * smoothstep(hc[1] - .10, hc[1] - .16, V[:, 1]))[:, None])
        if not bird:
            m = hc + (0, -.175, -.095); C = mix(C, hex_rgb(sp["muzzle"]), smoothstep(1.12, 1.02, np.linalg.norm((V - m) / (.190, .14, .122), axis=1))[:, None])
        for s, k in (("L", 1), ("R", -1)):                 # rosy cheeks
            q = on(hc, hr, k * .84, -.24); C = mix(C, hex_rgb("#ff8a8a"), (.50 * np.exp(-(np.linalg.norm(V - q, axis=1) / .062) ** 2))[:, None])
        self._surface = (V, F); self._keep("skin", mesh(self.name + "_skin", V, F, C, material("fur")), W)
        if sp.get("wool"):
            n = 150; a = np.arange(n) * pi * (3 - 5 ** .5); z = 1 - 2 * (np.arange(n) + .5) / n; d = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1); pts = [(np.array([0, .06, .54]) + d[i] * (.29, .42, .275), .085 * rg.uniform(.85, 1.15)) for i in range(n) if not (d[i, 1] < -.62 and d[i, 2] > -.1)]; Vw, Fw = blob_geo(pts + [((0, .06, .54), (.27, .40, .255))], .035, .021); Ww = np.zeros((len(Vw), len(BONES))); Ww[:, 1] = 1; self._keep("wool", mesh(self.name + "_wool", Vw, Fw, sp["col"], material("fur")), Ww); cap = [(on(hc, hr * (1.02, 1.0, 1.0), x, .95 + .25 * math.cos(x * 2)), .075) for x in np.linspace(-2.4, 2.4, 11)] + [(hc + (0, .03, .22), .11)]; Vw, Fw = blob_geo(cap, .035, .02); self._keep("cap", mesh(self.name + "_cap", Vw, Fw, sp["col"], material("fur")), "head")
        self._eyes(eye, er, sp); self._mouth(hc, hr, bird, sp); self._limbs(hip, sp, bird)
        self._ears(sp, piv, hc, hr) if not bird else None; self._extras(sp, hc, hr, lg, bird); self.wear(sp.get("wear"))

    def _hinge(self, bone, at):
        """Move a bone that was made before its place was known."""
        self.piv[bone] = tuple(at); bpy.context.view_layer.objects.active = self.arm; bpy.ops.object.mode_set(mode="EDIT"); b = self.arm.data.edit_bones[bone]; b.head = tuple(at); b.tail = (at[0], at[1] + .08, at[2]); b.roll = 0; bpy.ops.object.mode_set(mode="OBJECT")

    def _arm(self, piv):
        a = bpy.data.armatures.new(self.name); o = self.arm = link(bpy.data.objects.new(self.name, a)); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode="EDIT")
        for k in BONES:
            b = a.edit_bones.new(k); b.head = tuple(piv[k]); b.tail = (piv[k][0], piv[k][1] + .08, piv[k][2]); b.roll = 0
        for k in BONES[1:]:
            a.edit_bones[k].parent = a.edit_bones["root" if k == "body" or k.startswith("leg") else "head" if k[:3] in ("ear", "rim", "gli", "mou", "col") else "rim" + k[3] if k[:3] == "lid" else "body"]
        bpy.ops.object.mode_set(mode="OBJECT"); o.hide_render = True
        for b in o.pose.bones:
            b.rotation_mode = "XYZ"

    def _keep(self, key, o, W):
        """W: weights (n, bones) or one bone name."""
        n = len(o.data.vertices)
        for j, b in enumerate(BONES):
            if isinstance(W, str):
                if b == W:
                    o.vertex_groups.new(name=b).add(list(range(n)), 1., "REPLACE")
            elif W[:, j].max() > .01:
                g = o.vertex_groups.new(name=b); q = np.round(W[:, j], 2)
                for v in np.unique(q[q > .01]):
                    g.add(np.flatnonzero(q == v).tolist(), float(v), "REPLACE")
        m = o.modifiers.new("Rig", "ARMATURE"); m.object = self.arm; o.parent = self.arm; self.objects[key] = o; return o

    def _eyes(self, eye, er, sp):
        for s, k in (("L", 1), ("R", -1)):
            M = T(*eye[s]) @ Rz(k * .34) @ Rx(-.10); o = mesh("eye" + s, *sphere_geo(32), "#ffffff", material("eye", iris=sp["iris"][0], iris2=sp["iris"][1], size=.80, pupil=.40)); from mathutils import Matrix; o.parent = self.arm; o.parent_type = "BONE"; o.parent_bone = "head"; self.objects["eye" + s] = o; bone = self.arm.data.bones["head"]; off = Matrix.Translation((0, -bone.length, 0)) @ bone.matrix_local.inverted(); o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = off @ Matrix((M @ np.diag([*er, 1.])).tolist())
            hl = [(*sphere_geo(10, .0145 * er[2] / .082, eye[s] + (-.020 * er[0] / .062, -er[1] * 1.04, .034 * er[2] / .082)), "#ffffff"), (*sphere_geo(8, .007 * er[2] / .082, eye[s] + (.018 * er[0] / .062, -er[1] * 1.0, -.030 * er[2] / .082)), "#ffffff")]; self._keep("shine" + s, merged("shine", hl, material("glow", power=1.)), "glint" + s)
            # The lid is a bowl round the eye. It turns while it is still a true ball and is flattened afterwards (rim), so it hugs the eye at every angle and shuts it completely.
            th = np.linspace(0, pi / 2 * 1.06, 12); ph = np.arange(32) * 2 * pi / 32; V = np.stack([np.sin(th)[:, None] * np.cos(ph), np.sin(th)[:, None] * np.sin(ph), np.cos(th)[:, None] * np.ones(32)], -1).reshape(-1, 3); from ..core.geo import grid_faces; c = sp.get("face") or sp["col"]; c = sp["spots"] if sp.get("spots") and s == "L" else c; self._keep("lid" + s, mesh("lid" + s, apply(Rx(-1.02), V) * er + eye[s], grid_faces(12, 32)[:, ::-1], mix(hex_rgb(c), 0, .06), material("fur")), "lid" + s); u = np.linspace(0, 1, 27); a = k * (-.62 + 1.98 * u); e = pi / 2 * 1.06; L = tube_geo(np.stack([np.sin(e) * np.sin(a), -np.sin(e) * np.cos(a), np.full(27, np.cos(e))], 1) * 1.02, .068 * np.sin(pi * np.clip(u, 0, 1) ** 1.5) ** .7 + .005, 10, up=(0, 0, 1)); self._keep("lash" + s, merged("lash", [(apply(Rx(-1.02), L[0]) * er + eye[s], L[1], sp.get("lash", "#4a2a20"))], material("cloth")), "lid" + s); self._brow(s, k, eye[s], er, sp); rim, ball = self.arm.pose.bones["rim" + s], self.arm.pose.bones["lid" + s]; rim.rotation_euler = (-.10, 0, k * .34); rim.scale = er * 1.09; ball.scale = 1 / er; ball.rotation_euler = (0, k * .13, 0)          # the outer corner a little lower: friendly

    def _brow(self, s, k, c, er, sp):
        """A small raised brow, a cheerful arch: one that falls to the outside looks worried. Where ears, horns or wool would cover it there is none."""
        if not sp.get("brows", self.kind in ("pig", "dog", "duck", "chick")):
            return
        u = np.linspace(0, 1, 13); V = self._surface[0]; P = c + np.stack([k * er[0] * (-.52 + .95 * u), 0 * u, er[2] * (1.48 + .19 * np.sin(pi * u) - .07 * u)], 1); q = V[V[:, 1] < self.head_centre[1]]
        P[:, 1] = [q[np.argmin((q[:, 0] - x) ** 2 + (q[:, 2] - z) ** 2 + .02 * (q[:, 1] - q[:, 1].min()) ** 2), 1] - .001 for x, z in P[:, [0, 2]]]; P[:, 1] = np.polyval(np.polyfit(u, P[:, 1], 2), u)
        self._keep("brow" + s, merged("brow", [(*tube_geo(P, (.0095 * np.sin(pi * (.08 + .84 * u)) ** .5) * er[2] / .108, 10, up=(0, 0, 1)), sp.get("brow", sp.get("lash", "#6a4030")))], material("cloth")), "head")

    def _mouth(self, hc, hr, bird, sp):
        if bird:
            c = hc + (0, -hr[1] * .93, -.035); wide = self.kind == "duck"; r = (.092, .115, .030) if wide else (.050, .080, .034); up, F = sphere_geo(28); curl = lambda x: (.030 if wide else .012) * smoothstep(.35, 1.05, np.abs(x) / r[0]); q = up * r;      # the corners of the beak curl up: it smiles
            q[:, 2] = np.maximum(q[:, 2], -.004) + (.018 * smoothstep(-.03, -.11, q[:, 1]) if wide else 0) + curl(q[:, 0]); self._keep("beak", mesh("beak", q + c + (0, -.035, .006), F, sp["beak"], material("plastic")), "head")
            # The lower beak hinges on the front of the head itself. With the hinge inside the head an open beak came out lower down, like a second mouth.
            V = self._surface[0]; near = (np.abs(V[:, 0]) < .03) & (np.abs(V[:, 2] - c[2]) < .025); y = V[near, 1].min(); L = (y - (c[1] - .035 - r[1])) * .92; hinge = np.array([0, y + .006, c[2] + .002]); q = up * (r[0] * .88, 1, r[2] * .8); q[:, 1] *= np.where(q[:, 1] < 0, L, .012); q[:, 2] = np.minimum(q[:, 2], .003)
            d = np.hypot(q[:, 0] / (r[0] * .88), q[:, 1] / L); inside = smoothstep(.0005, .0025, q[:, 2]) * smoothstep(.84, .78, d); tongue = smoothstep(1., .85, np.hypot(q[:, 0] / (r[0] * .52), (q[:, 1] + L * .42) / (L * .34))); q[:, 2] += curl(q[:, 0]); red = mix(mix(hex_rgb("#5a1420"), hex_rgb("#a83244"), smoothstep(0, -L * .6, q[:, 1])[:, None]), hex_rgb("#ff8792"), tongue[:, None])
            self._hinge("mouth", hinge); self._keep("jaw", mesh("jaw", q + hinge, F, mix(mix(hex_rgb(sp["beak"]), hex_rgb("#d9502a"), .18), red, inside[:, None]), material("plastic")), "mouth"); self._keep("throat", mesh("throat", up * (r[0] * .56, .016, .012) + hinge + (0, -.006, -.002), F, "#5a1420", material("matte")), "head"); return
        # The mouth lies on the coat itself: rays from inside the muzzle find the surface. Three stages (shut, half, open) keep it there while it opens, and the chin drops with it.
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        from ..core.geo import grid_faces
        m, R = hc + (0, -.175 - .05 * (sp.get("long", 1.) - 1), -.095), np.array([.180, .125, .112]); V, F = self._surface; el = np.arctan2(V[:, 2] - m[2], np.maximum(-(V[:, 1] - m[1]), .02)); chin = smoothstep(-.34, -.62, el) * smoothstep(1.35, 1.10, np.linalg.norm((V - m) / R, axis=1)) * smoothstep(.17, .09, np.abs(V[:, 0])) * smoothstep(m[1] + .10, m[1] + .02, V[:, 1]); drop = chin[:, None] * np.array([0, .004, -.034]); quads = np.asarray(F).tolist()

        def ground(k):                                 # the coat with the chin dropped by k: gives surface points for azimuth, elevation and a small lift
            tree = BVHTree.FromPolygons((V + drop * k).tolist(), quads); c = m

            def f(a, e, lift=0.):
                d = on((0, 0, 0), R, a, e); h = tree.ray_cast(Vector(c.tolist()), Vector(d.tolist()))[0]; q = np.array(h) if h is not None else c + d; return q + unit((q - c) / R ** 2) * lift
            return f
        a = np.linspace(-.80, .80, 25); f0 = ground(0.); P = np.array([f0(x, -.30 + .34 * (x / .8) ** 2, .001) for x in a]); lip = "#7a3a34"; self._keep("smile", mesh("smile", *tube_geo(P, .0075 * np.sqrt(np.clip(1.08 - (a / .8) ** 2, .05, 1)) + .002, 8), lip, material("matte")), "head")
        u = np.linspace(-1, 1, 25); v = np.linspace(0, 1, 11); X, Y = np.meshgrid(u, v); w = .70; stages = {}
        for name, k in (("open", 1.), ("half", .5), ("shut", 0.)):
            g = ground(k); top = -.30 + .34 * (X * w / .8) ** 2; low = top - k * .80 * np.clip(1 - np.abs(X) ** 2.6, 0, 1) ** .62; E = top * (1 - Y) + low * Y; G = np.array([g(x * w, e, .004) for x, e in zip(X.ravel(), E.ravel())]); rim = np.array([g(x * w, e, .002) for x, e in zip(u, low[0])]); stages[name] = (G, tube_geo(rim, (.0072 * np.sqrt(np.clip(1.04 - u ** 2, 0, 1)) + .001) * (.35 + .65 * min(1, 2 * k)), 8)[0])
        Q = tube_geo(np.zeros((25, 3)) + np.c_[u, 0 * u, 0 * u], np.full(25, .01), 8)[1]; tg = np.exp(-((X / .56) ** 2 + ((Y - .90) / .40) ** 2)).ravel(); C = mix(mix(hex_rgb("#4d1019"), hex_rgb("#8c2531"), smoothstep(.05, .7, Y.ravel())[:, None]), hex_rgb("#ff8792"), smoothstep(.40, .54, tg)[:, None]); self.shut = []
        for name, i, faces, c, mat in (("mouth", 0, grid_faces(11, 25, wrap=False), C, "gloss"), ("lip", 1, Q, lip, "matte")):
            o = mesh(name, stages["open"][i], faces, c, material(mat)); self._keep(name, o, "head"); self._stages(o, {k: stages[k][i] for k in ("half", "shut")}); o.data.shape_keys.key_blocks["shut"].value = 1.
        self._stages(self.objects["skin"], dict(jaw=V + drop))
        n = sp.get("nose"); q = []; f = lambda a, e: on(m, R * 1.012, a, e)
        if n in ("big", "snout"):
            if n == "snout":
                V, F = sphere_geo(28); q.append((V * (.092, .035, .070) + f(0, .30) + (0, -.01, 0), F, mix(hex_rgb(sp["muzzle"]), hex_rgb("#ff6f88"), .3)))
            q += [(sphere_geo(14)[0] * (.016, .012, .024) + f(s * (.30 if n == "big" else .17), .42 if n == "big" else .30) + (0, -.045 if n == "snout" else 0, 0), sphere_geo(14)[1], "#7a3a34") for s in (-1, 1)]
        else:
            r = dict(button=(.056, .034, .040), small=(.036, .016, .024), tiny=(.036, .020, .025))[n]; q.append((sphere_geo(18)[0] * r + f0(0, .72, .004), sphere_geo(18)[1], "#3a2624" if n == "button" else "#ff7f8a" if n == "tiny" else "#d9826e"))
        self._keep("nose", merged("nose", q, material("gloss")), "head")

    def _stages(self, o, forms):
        """Other forms of the same mesh, blended by the singing."""
        o.shape_key_add(name="Basis")
        for k, P in forms.items():
            o.shape_key_add(name=k).points.foreach_set("co", np.asarray(P, np.float32).ravel())
        self.shut.append(o)

    def _limbs(self, hip, sp, bird):
        if bird:
            for s, k in (("L", 1), ("R", -1)):
                V, F = sphere_geo(24); V = V * (.036, .165, .112) + (0, .06, 0); V[:, 2] += -.25 * np.maximum(V[:, 1], 0) ** 1.2 + .016 * np.sin(np.clip(V[:, 1], 0, .3) * 62) * smoothstep(.0, -.05, V[:, 2]) * smoothstep(.02, .10, V[:, 1]); V = apply(T(k * .205, -.02, .37) @ Rz(-k * .16) @ Ry(k * .22), V); self._keep("wing" + s, mesh("wing", V, F, mix(hex_rgb(sp["col"]), hex_rgb("#e8a93a"), .12), material("fur")), "wing" + s); q = [(*tube_geo([(k * .085, 0, .14), (k * .09, 0, .02)], [.017, .015], 10), sp["beak"])] + [(*tube_geo([(k * .09, .02, .016), (k * .09 + math.sin(a) * .085, -math.cos(a) * .085, .012)], [.016, .012], 8, flat=.6), sp["beak"]) for a in (-.45, 0, .45)]; b = "legFL" if k > 0 else "legFR"; self._keep("foot" + s, merged("foot", q, material("plastic")), b)
            return
        for b, p in hip.items():
            r = sp["leg"]; V, F = tube_geo([(*p[:2], .47), (*p[:2], .36), (*p[:2], .20), (*p[:2], .09), (*p[:2], .075)], [r * .9, r * 1.18, r * .95, r * 1.0, r * .9], 18); q = [(V, F, sp.get("legcol") or sp["col"])]; V, F = tube_geo([(*p[:2], .10), (*p[:2], .09), (*p[:2] - np.array([0, .008]), .02), (*p[:2] - np.array([0, .008]), .0)], [r * .95, r * 1.10, r * 1.24, r * 1.12], 18); q.append((V, F, sp["hoof"])); self._keep(b, merged(b, q, material("fur")), b)

    def _ears(self, sp, piv, hc, hr):
        c, r, tilt = sp["ear"]
        for s, k in (("L", 1), ("R", -1)):
            if tilt > 60:                                  # floppy: grows from the top of the head and hangs beside the cheek
                p = np.array(piv["ear" + s]); u = np.linspace(0, 1, 22); P = bezier(p + (-k * .03, 0, .012), p + (k * .085, -.03, .060), p + (k * .115, -.055, -r[2] * .35), p + (k * .070, -.060, -r[2]), n=22); w = r[0] * (.34 + .66 * smoothstep(0, .72, u)) * np.sqrt(np.clip(1 - np.clip((u - .72) / .28, 0, 1) ** 2, 0, 1)) + .002
                self._keep("ear" + s, merged("ear", [(*tube_geo(P, np.stack([w, np.minimum(w, r[1] * .62)], 1), 20, up=(k * .88, .48, 0)), c)], material("fur")), "ear" + s); continue
            V, F = sphere_geo(24); long_ = r[0] >= r[2] and not sp.get("point"); V = V.copy(); V[:, :2] *= (1 - .74 * smoothstep(-.35, 1., V[:, 2]))[:, None] if sp.get("point") else 1.; q = V * r; q = q + ((r[0] * .85, 0, 0) if long_ else (0, 0, (-1 if tilt > 60 else 1) * r[2] * .8)); a = np.radians(tilt if long_ else (-16 if tilt > 60 else 90 + tilt)); q[:, 0] *= k; M = T(*piv["ear" + s]) @ Ry(k * a) @ Rz(-k * .25); inner = V * np.array(r) * ((.62, .5, .62) if sp.get("point") else (.72, .5, .70)); inner = (inner + ((r[0] * .85, -r[1] * .62, 0) if long_ else (0, -r[1] * .62, (-1 if tilt > 60 else 1) * r[2] * .8))) * (k, 1, 1); self._keep("ear" + s, merged("ear", [(apply(M, q), F if k > 0 else F[:, ::-1], c), (apply(M, inner), F if k > 0 else F[:, ::-1], mix(hex_rgb(c), hex_rgb("#ffb0a8"), .55))], material("fur")), "ear" + s)

    def _extras(self, sp, hc, hr, lg, bird):
        q = []
        if sp.get("horns"):
            for k in (-1, 1):
                p = on(hc, hr * .95, k * .55, 1.0); q.append((*tube_geo(bezier(p, p + (k * .055, 0, .045), p + (k * .060, -.01, .125), n=8), np.linspace(.030, .009, 8), 12), sp["horns"]))
        if sp.get("mane"):
            rg = np.random.RandomState(4); a = np.linspace(.10, 1.9, 7); ridge = spline([hc + (0, hr[1] * math.sin(x), hr[2] * math.cos(x)) for x in a] + [np.array([0, -.10, .84]), np.array([0, .02, .76])], 60); lock = lambda P, r0: q.append((*tube_geo(P, r0 * np.sin(np.linspace(.75, pi * .985, len(P))) ** .8 + .003, 10, flat=.62), mix(hex_rgb(sp["mane"]), hex_rgb("#c08050"), rg.uniform(0, .22))))
            for i, c in enumerate(ridge[np.linspace(0, len(ridge) - 1, 26).astype(int)]):          # the mane falls to both sides of the neck
                k = 1 if i % 2 else -1; n = rg.uniform(.85, 1.15); lock(bezier(c + (-k * .02, 0, -.015), c + (k * .055, .02, .045), c + (k * .125 * n, .045, -.03), c + (k * .135 * n, .055, -.155 * n), n=12), .044)
            for x in (-.085, .075, -.045, .040, 0):                                                 # forelock between the ears
                p = hc + (x * .35, .02, hr[2] * .97); lock(bezier(p, p + (x * .5, -.11, .055), hc + (x * 1.1, -hr[1] * .93, hr[2] * .72), hc + (x * 1.25 + .02, -hr[1] * 1.05, hr[2] * (.34 + 2.2 * abs(x))), n=14), .040)
        if sp.get("tuft"):
            q += [(*tube_geo(bezier(hc + (0, .02, hr[2] * .92), hc + (x * .4, .02, hr[2] + .05), hc + (x, .05, hr[2] + .085), n=6), np.linspace(.020, .006, 6), 8), sp["col"]) for x in (-.045, 0, .05)]
        if sp.get("collar"):
            pass
        if q:
            self._keep("extras", merged("extras", q, material("fur")), "head")
        if (sp.get("bell") or sp.get("collar")) and not any((w if isinstance(w, str) else w["item"]) in ("scarf", "bowtie") for w in sp.get("wear", ())):
            R = self.neck()
            f = min(R, key=lambda p: p[1]); b = [(*tube_geo(np.array(R), np.full(41, .019), 10), sp.get("collar") or "#3f8fe8"), (*tube_geo([f + (0, -.012, .012), f + (0, -.018, -.004), f + (0, -.024, -.062), f + (0, -.025, -.072)], [.013, .030, .040, .046], 20), "#ffc53d"), (*sphere_geo(12, .013, f + (0, -.026, -.080)), "#d99a1f")]; self._keep("bell", merged("bell", b, material("gloss")), "collar")
        if sp.get("whiskers"):
            m = hc + (0, -.27, -.09); self._keep("whiskers", merged("whiskers", [(*tube_geo([m + (k * .09, 0, z * .02), m + (k * .24, .03, z * .05)], [.0022, .0008], 5), "#ffffff") for k in (-1, 1) for z in (-1, 0, 1)], material("plastic")), "head")
        t = sp.get("tail"); p = np.array([0, .46 * lg, .60])
        if t:
            c = sp["col"]; g = []
            if t in ("tuft", "hair", "long", "wag"):
                P = dict(tuft=[(0, 0, 0), (0, .14, .02), (0, .19, -.30)], hair=[(0, -.02, .02), (0, .22, .10), (0, .24, -.38)], long=[(0, -.03, 0), (0, .13, -.03), (0, .25, .06), (0, .26, .22), (0, .19, .36), (0, .22, .50), (0, .31, .53)], wag=[(0, -.02, 0), (0, .10, .03), (0, .17, .14), (0, .15, .27)])[t]; soft = t in ("long", "wag"); n = 40 if soft else 14; P = [p + np.array(x) for x in P]; B = spline(P, n) if soft else bezier(*P, n=n); u = np.linspace(0, 1, len(B)); r = .05 * np.sin(np.linspace(.35, pi * .98, n)) + .012 if t == "hair" else np.linspace(.030, .022, n) if t == "tuft" else (.040 - .006 * u) * np.sqrt(np.clip(1 - np.clip((u - .90) / .10, 0, 1) ** 2, 0, 1)) + .001; g.append((*tube_geo(B, r, 14), sp.get("mane") or (mix(np.tile(hex_rgb(c), (14 * len(B) + 2, 1)), hex_rgb(sp["belly"]), np.r_[np.repeat(smoothstep(.74, .80, u), 14), 0, 1][:, None]) if soft else c)))
                if t == "tuft":
                    g.append((sphere_geo(18)[0] * (.045, .045, .075) + B[-1], sphere_geo(18)[1], sp["spots"]))
            elif t == "curl":
                a = np.linspace(0, 3.4 * pi, 40); g.append((*tube_geo(p + np.stack([.045 * np.sin(a), .02 + .014 * a / 1.4, .045 * np.cos(a) - .02], 1), np.linspace(.020, .010, 40), 8), c))
            else:
                g.append((*sphere_geo(18, .095, p + (0, .02, -.02)), c))
            self._keep("tail", merged("tail", g, material("fur")), "tail")

    def neck(self, pad=.006):
        """Points round the neck where a collar, a scarf or a bow tie lies."""
        from mathutils.bvhtree import BVHTree
        sp = self.sp; tree = BVHTree.FromPolygons([tuple(x) for x in self._surface[0]], [tuple(int(j) for j in f) for f in self._surface[1]]); bird = sp.get("bird"); nk = sp.get("neck", 0.); c = np.array([0, -.265 * sp.get("long", 1.), .665 + nk * .4]) if not bird else np.array([0, -.055, .455 + nk * .55]); n = unit(np.array([0, -.50, .86] if not bird else [0, -.12, .99])); u = np.array([1., 0, 0]); w = np.cross(n, u); R = []
        for a in np.linspace(0, 2 * pi, 41):
            d = u * math.cos(a) + w * math.sin(a); hit = tree.ray_cast(tuple(c), tuple(d)); R.append(c + d * ((hit[3] or .19) + pad))
        return R

    def wear(self, items):
        """Accessories from WEAR: names, or dictionaries with "item" and colours."""
        for w in items or ():
            w = dict(item=w) if isinstance(w, str) else dict(w); k = w.pop("item"); bone, parts = WEAR[k](self, **w); self._keep(k, merged(k, parts, material("cloth")), bone)

    # ---- animation
    def perform(self, V, fps=30, start=1, world=None, facing=None, scale=1., name="take"):
        from ..animation.bake import curves, spring
        n = len(V); g = lambda k: V[:, IX[k]]; W = np.zeros((n, 3)) if world is None else np.asarray(world, float); f = np.zeros(n) if facing is None else np.asarray(facing, float); k = scale * self.scale; tr = {}
        self.arm.rotation_mode = "XYZ"; self.arm.scale = (k,) * 3; put = lambda path, i, y: tr.__setitem__((path, i), np.asarray(y, float)); put("location", 0, W[:, 0] + g("x")); put("location", 1, W[:, 1] + g("y")); put("location", 2, W[:, 2] + g("z") * k); put("rotation_euler", 2, f + g("yaw")); P = lambda b, p, i, y: put(f'pose.bones["{b}"].{p}', i, y); q = 1 + g("squash"); thin = 1 / np.sqrt(np.maximum(q, .3)); bird = self.sp.get("bird"); up = np.zeros(n) if bird else np.clip(g("up"), 0, 1); lean = LEAN * up; pit, rol = g("pitch") - lean, g("roll")
        P("body", "rotation_euler", 0, pit); P("body", "rotation_euler", 1, rol); size = np.stack([thin, thin + (q - thin) * up, q + (thin - q) * up], 1)          # upright, the length of the body is its height
        for i in (0, 1, 2):
            P("body", "scale", i, size[:, i])
        turn = lambda e: rot(pit, rol, 0 * pit, e * size); p0 = np.array(self.piv["body"]); h = np.array([0, self.piv["legBL"][1], .40]) - p0; at = up[:, None] * (h - turn(np.tile(h, (n, 1))))          # the hips stay where they are
        for i in (0, 1, 2):
            P("body", "location", i, at[:, i])
        lag = spring(np.stack([g("hx"), g("hz"), g("z"), g("pitch")], 1), fps); H = level(lean, g("hx"), g("hy"), g("hz"))
        for i in (0, 1, 2):
            P("head", "rotation_euler", i, H[i])
        flop = (lag[:, 2] - g("z")) * 2.5
        for s, d in (("L", 1), ("R", -1)):
            P("ear" + s, "rotation_euler", 1, d * (g("ear") + np.clip(flop, -.5, .5))); P("lid" + s, "rotation_euler", 0, SHUT * np.clip(g("blink"), 0, 1)); P("glint" + s, "location", 1, .05 * np.clip(g("blink") * 5 - .3, 0, 1)); P("wing" + s, "rotation_euler", 1, -d * (g("wing") + (.55 * g("la" if s == "L" else "ra") if bird else 0)))
        P("tail", "rotation_euler", 2, g("tail")); P("tail", "rotation_euler", 0, np.clip(flop, -.6, .6) + (1.05 if self.sp.get("tail") in ("tuft", "hair") else .42) * lean)
        for i, (move, wide) in enumerate(((0, .16), (-.085, .20), (.085, .06))):          # upright, the chest is where the collar was
            P("collar", "location", i, up * move); P("collar", "scale", i, 1 + wide * up)
        for b, d in (("legFL", "fl"), ("legFR", "fr"), ("legBL", "bl"), ("legBR", "br")):
            lift = (.10 + .10 * up) * np.maximum(np.abs(g(d)) - .15, 0)
            if b[3] == "B" or bird:
                P(b, "rotation_euler", 0, g(d)); P(b, "location", 2, lift); continue
            sd, k_ = (1, "l") if b[4] == "L" else (-1, "r"); pv = np.array(self.piv[b]); s_at = p0 + at + turn(np.tile(pv - p0, (n, 1))) + [sd * .055, 0, 0] - pv; P(b, "rotation_euler", 0, (1 - up) * g(d) - up * g(k_ + "a")); P(b, "rotation_euler", 1, .7 * up * rol); P(b, "rotation_euler", 2, up * sd * g(k_ + "o"))          # a front leg becomes an arm at the shoulder
            for i in (0, 1, 2):
                P(b, "location", i, up * s_at[:, i] + (lift * (1 - up) if i == 2 else 0))
        P("mouth", "rotation_euler", 0, .66 * np.clip(g("open"), 0, 1)); curves(self.arm, name, tr, start)
        o = np.clip(g("open"), 0, 1); W = dict(shut=np.clip(1 - 2 * o, 0, 1), half=1 - np.abs(2 * o - 1), jaw=o)
        for k in getattr(self, "shut", ()):
            sk = k.data.shape_keys; curves(sk, f"{name}_{k.name}", {(f'key_blocks["{b.name}"].value', 0): W[b.name] for b in sk.key_blocks[1:]}, start)


def _front(a):
    R = a.neck(.012); return R, min(R, key=lambda p: p[1])


def bowtie(a, color="#e2342c"):
    """Bow tie at the throat."""
    from .styles import bow_geo
    R, f = _front(a); return "collar", bow_geo(f + (0, -.026, 0), unit(np.array([0, -1., .12])), color, 1.55 if not a.sp.get("bird") else 1.)


def scarf(a, color="#3f8fe8", stripe="#ffffff"):
    """Thick striped scarf with two ends."""
    b = .7 if a.sp.get("bird") else 1.; R, f = _front(a); R = np.array(R) + [0, 0, .012]; out = [(*tube_geo(R[4 * i:4 * i + 5], np.tile([.034 * b, .046 * b], (5, 1)), 14, up=(0, 0, 1)), color if i % 2 else stripe) for i in range(10)]
    for sx, L in ((1, .25), (-1, .19)):
        P = bezier(f + (sx * .02, -.018, .01), f + (sx * .055, -.075, -.05), f + (sx * .075, -.050, -L * b), n=13); out += [(*tube_geo(P[3 * i:3 * i + 4], np.tile([.046 * b, .013], (4, 1)), 12, up=(1, 0, 0)), color if i % 2 else stripe) for i in range(4)]
    return "collar", out


def _crown(a, tilt=0., lift=0.):
    hr = a.head_radii; return T(*(a.head_centre + (0, .02, hr[2] * .93 + lift))) @ Ry(tilt) @ Rx(-.10) @ S(.78 if a.sp.get("bird") else 1.)


def straw_hat(a, color="#f2cc72", band="#e2342c"):
    """Farmer's straw hat with a ribbon."""
    M = _crown(a, .10); v, f = sphere_geo(40); ang = np.arctan2(v[:, 1], v[:, 0]); r = np.hypot(v[:, 0], v[:, 1]); brim = v * (.235, .225, .016); brim[:, 2] += .020 * r ** 2 * np.cos(2 * ang) + .004 * np.sin(r * 34) * r; q = v * (.128, .128, .120); q[:, 2] = np.where(q[:, 2] > 0, q[:, 2] ** 1. + .015, 0); q[:, 2] -= .016 * np.exp(-(r / .5) ** 2) * (v[:, 2] > 0); o = np.linspace(0, 2 * pi, 41); return "head", [(apply(M, brim), f, color), (apply(M, q), f, color), (apply(M, tube_geo(np.stack([.130 * np.cos(o), .130 * np.sin(o), 0 * o + .030], 1), np.tile([.007, .020], (41, 1)), 10, up=(1, 0, 0))[0]), tube_geo(np.stack([.130 * np.cos(o), .130 * np.sin(o), 0 * o + .030], 1), np.tile([.007, .020], (41, 1)), 10, up=(1, 0, 0))[1], band)]


def party_hat(a, color="#ff5a8a", stripe="#ffe066", pompom="#ffffff"):
    """Pointed paper hat with stripes and a pompom."""
    M = _crown(a, -.16, -.012); z = np.linspace(0, .25, 7); r = .094 * (1 - z / .262); out = []
    for i in range(6):
        V, F = tube_geo([(0, 0, z[i]), (0, 0, z[i + 1])], [r[i], r[i + 1]], 28, up=(1, .01, .02)); out.append((apply(M, V), F, stripe if i % 2 else color))
    v, f = sphere_geo(24); w = v * (.036 + .005 * np.sin(v[:, :1] * 34) * np.cos(v[:, 2:] * 34)) + [0, 0, .258]; return "head", out + [(apply(M, w), f, pompom)]


def flower(a, color="#ff7fa6", heart="#ffc93c", side=1):
    """A big blossom next to the ear."""
    b = 1.25 if a.sp.get("bird") else 1.9; p = on(a.head_centre, a.head_radii * 1.03, side * .62, .88); n = unit((p - a.head_centre) / a.head_radii ** 2); up = unit(np.array([0, 0, 1.]) - n * n[2]); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = np.cross(up, n), up, n, p; v, f = sphere_geo(20); q = [(apply(M, (v * [.021, .021, .009] + [math.cos(k) * .025, math.sin(k) * .025, 0]) * b), f, color) for k in np.arange(5) * 2 * pi / 5 + pi / 2]; return "head", q + [(apply(M, (v * [.015, .015, .012] + [0, 0, .006]) * b), f, heart)]


def bow(a, color="#ff5a8a", side=0):
    """A ribbon bow on top of the head."""
    from .styles import bow_geo
    p = on(a.head_centre, a.head_radii * (1.24 if a.sp.get("wool") else 1.02), side * .5 + .01, .98 if a.sp.get("wool") else 1.12); return "head", bow_geo(p, unit((p - a.head_centre) / a.head_radii ** 2), color, 1.5 if not a.sp.get("bird") else 1.1)


WEAR = dict(bowtie=bowtie, scarf=scarf, straw_hat=straw_hat, party_hat=party_hat, flower=flower, bow=bow)
CLIPS = {}


def clip(name, travel=0.):
    def deco(fn):
        CLIPS[name] = fn; fn.travel = travel; return fn
    return deco


def v(**k):
    a = np.zeros(len(DIALS))
    for q, x in k.items():
        a[IX[q]] = x
    return a


s_, c_, TAU = math.sin, math.cos, 2 * pi; hit = lambda b, k=5.: math.exp(-k * (b % 1.))
@clip("idle")
def idle(b): return v(squash=.012 * s_(b * pi / 2), hx=.03 * s_(b * pi / 4), hz=.10 * s_(b * pi / 8), tail=.35 * s_(b * pi / 2), ear=.06 * s_(b * pi / 3))
@clip("bounce")
def bounce(b): p = abs(s_(b * pi)); return v(z=.09 * p, squash=.10 * (p - .55), hx=-.12 * p + .05, hy=.14 * s_(b * pi), tail=.6 * s_(b * TAU), fl=.18 * s_(b * TAU), fr=-.18 * s_(b * TAU), bl=-.18 * s_(b * TAU), br=.18 * s_(b * TAU), wing=.8 * p, open=.25 + .3 * p)
@clip("sway")
def sway(b): x = s_(b * pi); return v(roll=.13 * x, x=.04 * x, hy=-.16 * x, hx=-.05, tail=.5 * x, squash=.03 * c_(b * TAU), wing=.25 + .2 * x, fl=.1 * x, fr=.1 * x, bl=.1 * x, br=.1 * x)
@clip("nod")
def nod(b): p = ((1 + c_(b * TAU)) / 2) ** 1.6; return v(hx=.26 * p - .08, squash=-.05 * p, tail=.5 * s_(b * TAU), ear=.2 * p)
@clip("walk", .62)
def walk(b): x = s_(b * pi); return v(fl=.42 * x, fr=-.42 * x, bl=-.42 * x, br=.42 * x, z=.022 * abs(x), roll=.035 * x, hx=.05 * c_(b * TAU), tail=.35 * x, wing=.12 * abs(x))
@clip("jump")
def jump(b): u = b % 2; a = max(0., s_((u - .5) * pi / 1.)) if .5 < u < 1.5 else 0.; q = -.16 * math.exp(-((u - .32) / .16) ** 2) - .13 * math.exp(-((u - 1.62) / .13) ** 2); return v(z=.25 * a, squash=q + .035 * a, pitch=-.08 * s_((u - .5) * TAU) * (a > 0), hx=.04 * a, fl=-.42 * a, fr=-.42 * a, bl=.42 * a, br=.42 * a, wing=1.5 * a, open=.8 * a, ear=.4 * a, tail=.6 * s_(b * TAU))
@clip("call")
def call(b): u = b % 2; a = float(smoothstep(0, .25, u) * smoothstep(1.5, 1.1, u)); return v(open=a, hx=-.34 * a, squash=.05 * a, ear=.25 * a, tail=.4 * s_(b * pi), wing=.6 * a * abs(s_(b * TAU)))
@clip("eat")
def eat(b): return v(hx=.75 + .05 * s_(b * TAU), hy=.05 * s_(b * pi), open=.30 + .30 * s_(b * TAU), tail=.5 * s_(b * pi), pitch=.06)
@clip("look")
def look(b): return v(hz=.55 * s_(b * pi / 4), hy=.10 * s_(b * pi / 4), ear=.12, squash=.01 * s_(b * pi / 2), tail=.3 * s_(b * pi / 2))
@clip("sleep")
def sleep(b): return v(blink=1, hx=.42 + .03 * s_(b * pi / 4), squash=-.05 + .025 * s_(b * pi / 4), ear=-.15)
@clip("flap")
def flap(b): return v(wing=.75 + .75 * s_(b * TAU * 2), z=.05 * abs(s_(b * TAU)), squash=.05 * s_(b * TAU), hx=-.12, open=.5 * abs(s_(b * pi)), tail=.4 * s_(b * TAU), fl=.15 * s_(b * TAU), fr=-.15 * s_(b * TAU), hy=.10 * s_(b * pi))


# ---- standing on two legs. Birds use the same clips: arms become wings
def two(b, arms=.9, out=.6, **k): p = abs(s_(b * pi)); return {**dict(up=1, la=arms, ra=arms, lo=out, ro=out, squash=.06 * (p - .55), ear=.18 * (p - .5), tail=.5 * s_(b * TAU)), **k}
@clip("stand")
def stand(b): return v(**two(b, .45, .35, squash=.012 * s_(b * pi / 2), hz=.12 * s_(b * pi / 8), hy=.05 * s_(b * pi / 4), ear=.05 * s_(b * pi / 3), tail=.35 * s_(b * pi / 2)))
@clip("groove")
def groove(b): x, p = s_(b * pi), abs(s_(b * pi)); return v(**two(b, z=.045 * p, x=.05 * x, roll=.09 * x, hy=-.15 * x, hx=-.05, la=.95 + .55 * x, ra=.95 - .55 * x, bl=-.42 * max(x, 0) ** 1.5, br=-.42 * max(-x, 0) ** 1.5, fl=.25 * x, fr=-.25 * x, open=.15))
@clip("twist")
def twist(b): x = s_(b * pi); return v(**two(b, 1.25, .75, yaw=.42 * x, hz=-.30 * x, z=-.012, la=1.25 + .30 * x, ra=1.25 - .30 * x, roll=.05 * c_(b * pi), bl=.16 * x, br=-.16 * x, fl=.2 * x, fr=-.2 * x, open=.2))
@clip("arms_up")
def arms_up(b): x, p = s_(b * pi), abs(s_(b * pi)); return v(**two(b, 2.55 + .15 * s_(b * TAU), .65, lo=.65 + .30 * x, ro=.65 - .30 * x, z=.05 * p, hx=-.20, hy=.10 * x, open=.45, wing=.35 * p))
@clip("clap")
def clap(b): a = (.5 + .5 * c_(b * TAU)) ** 1.3; return v(**two(b, 1.42, 0., lo=.72 - 1.05 * a, ro=.72 - 1.05 * a, squash=.05 - .08 * a, hx=.06 * a - .06, hy=.09 * s_(b * pi), wing=.7 * a, open=.2))
@clip("wave")
def wave(b): return v(**two(b, .55, .5, la=2.45, lo=.62 + .34 * s_(b * TAU), hy=-.12, hx=-.06, roll=-.04, open=.3))
@clip("stomp")
def stomp(b): x = s_(b * pi); return v(**two(b, z=.025 * abs(x), roll=.10 * x, hy=-.10 * x, bl=-.75 * max(x, 0) ** 1.3, br=-.75 * max(-x, 0) ** 1.3, fl=-.55 * max(x, 0) ** 1.3, fr=-.55 * max(-x, 0) ** 1.3, la=1.1 - .5 * x, ra=1.1 + .5 * x, open=.2))
@clip("march")
def march(b): x = s_(b * pi); return v(**two(b, z=.035 * abs(x), hy=-.06 * x, hx=-.08, bl=-.65 * max(x, 0) ** 1.3, br=-.65 * max(-x, 0) ** 1.3, fl=-.5 * max(x, 0) ** 1.3, fr=-.5 * max(-x, 0) ** 1.3, la=.85 - .85 * x, ra=.85 + .85 * x, lo=.25, ro=.25))
@clip("hop")
def hop(b): p = abs(s_(b * pi)); return v(**two(b, z=.17 * p ** .9, squash=.13 * (p - .6), la=.7 + 1.3 * p, ra=.7 + 1.3 * p, hx=-.10 * p, bl=.22 * p, br=.22 * p, fl=.22 * p, fr=.22 * p, open=.45 * p, wing=.3 * p))
@clip("spin")
def spin(b): u = b % 4; e = float(smoothstep(0, 2, u)); p = s_(pi * min(u / 2, 1.)); return v(**two(b, .8 + .9 * p, .7 + .6 * p, yaw=TAU * (b // 4 + e), z=.05 * p, open=.3 * p, wing=.6 * p))
@clip("roll")
def roll(b): x = s_(b * TAU); return v(**two(b, 1.35, 0., la=1.35 + .38 * x, ra=1.35 - .38 * x, lo=.02 + .20 * c_(b * TAU), ro=.02 - .20 * c_(b * TAU), roll=.06 * s_(b * pi), hy=-.10 * s_(b * pi), wing=.3, open=.15))
@clip("wiggle")
def wiggle(b): x = s_(b * TAU); return v(**two(b, .8, 1.0, x=.03 * x, roll=.13 * x, hy=-.12 * x, tail=1.0 * x, lo=1.0 + .2 * x, ro=1.0 - .2 * x, wing=.25, open=.25))
@clip("disco")
def disco(b): k = float(smoothstep(-.55, .55, s_(b * pi))); return v(**two(b, la=.5 + 2.1 * k, ra=2.6 - 2.1 * k, lo=.75, ro=.75, hz=.28 * (2 * k - 1), hy=-.10 * (2 * k - 1), roll=.09 * (2 * k - 1), x=.05 * (2 * k - 1), hx=-.08, open=.3))
@clip("pump")
def pump(b): a = .5 + .5 * c_(b * TAU); return v(**two(b, 1.7 + .9 * a, .45, z=.05 * a, squash=.09 * (a - .5), hx=-.10 * a, open=.35 * a))
@clip("side_reach")
def side_reach(b): x = s_(b * pi / 2); a, c = max(x, 0), max(-x, 0); return v(**two(b, la=.6 + 1.5 * a, ra=.6 + 1.5 * c, lo=.4 + .75 * a, ro=.4 + .75 * c, x=.09 * x, roll=.13 * x, hy=.05 * x, hz=.30 * x, open=.2))
@clip("freeze")
def freeze(b): return v(**two(b, squash=0., ear=.1, tail=.2, la=2.5, ra=1.4, lo=.6, ro=1.2, hy=.18, hx=-.12, br=-.5, fr=-.4, wing=.5, open=.35))


# movements that only people have, and what an animal does instead: every clip name works for everybody
INSTEAD = dict(rock="sway", skip="march", run="walk", tiptoe="walk", point="wave", beckon="wave", twinkle="wave", hug="sway", lullaby="sway", kiss="nod", shrug="nod", speak="call", sing="call", cow="call", laugh="bounce", cry="nod", listen="look", search="look", shake_head="look", drive="roll", stir="roll", wash="roll", swim="roll", brush="nod", honk="nod", duck="flap", bird="flap", airplane="flap", bee="wiggle", horse="hop", splash="stomp", stretch="arms_up", star_reach="arms_up", boo="arms_up", sit="idle", sit_down="idle", stand_up="idle", feel_happy="bounce", feel_joy="hop", feel_sad="nod", feel_angry="stomp", feel_surprised="arms_up", feel_scared="look", feel_shy="sway", feel_proud="march", feel_curious="look", feel_sleepy="sleep", feel_silly="wiggle", feel_love="sway")


def upright(p):
    """The same movement on two legs: the front legs swing as arms."""
    p = p.copy()
    if p[IX["up"]] < .5:
        p[IX["la"]], p[IX["ra"]] = .55 - 1.3 * p[IX["fl"]] + .9 * p[IX["wing"]] + 1.2 * p[IX["open"]], .55 - 1.3 * p[IX["fr"]] + .9 * p[IX["wing"]] + 1.2 * p[IX["open"]]; p[IX["lo"]] = p[IX["ro"]] = .45 + .3 * p[IX["wing"]]; p[IX["up"]] = 1.
    return p


def mirrored(p):
    p = p.copy()
    for a, b in (("la", "ra"), ("lo", "ro"), ("fl", "fr"), ("bl", "br")):
        p[[IX[a], IX[b]]] = p[[IX[b], IX[a]]]
    for k in ("x", "yaw", "roll", "hy", "hz", "tail"):
        p[IX[k]] *= -1
    return p


def timeline(plays, beats, seed=0, fps=30, stand=False):
    """Cross-faded clips plus natural blinking -> dial array. stand: everything happens on two legs."""
    out = []; plays = sorted(plays or [dict(clip="idle", start=-99)], key=lambda e: e["start"]); rg = np.random.RandomState(seed * 7 + 1)
    for e in plays:
        if e["clip"] not in CLIPS and e["clip"] not in INSTEAD:
            raise KeyError(f"unknown animal clip '{e['clip']}'. Known: {', '.join(CLIPS)}")
    for b in beats:
        a = None
        for e in plays:
            bl = e.get("blend", .5); w = 1. if a is None else float(smoothstep(e["start"] - bl / 2, e["start"] + bl / 2, b))
            if b < e["start"] - bl / 2 and a is not None:
                continue
            p = CLIPS[INSTEAD.get(e["clip"], e["clip"])]((b - e["start"]) * e.get("speed", 1.) + e.get("offset", 0.) + (0 if e["start"] > -50 else e["start"] % 8)) * 1.; p = upright(p) if stand else p; p = mirrored(p) if e.get("mirror") else p
            if a is not None:
                a[IX["yaw"]] -= TAU * round((a[IX["yaw"]] - p[IX["yaw"]]) / TAU)          # a finished turn does not unwind
            a = p if a is None else a + (p - a) * w
        out.append(a)
    V = np.array(out); t = rg.uniform(.4, 2.)
    while t * fps < len(V):
        x = np.arange(len(V)) / fps - t; V[:, IX["blink"]] = np.maximum(V[:, IX["blink"]], eyelid(x)); t += rg.uniform(1.8, 3.6)
    return V


def quack(timed, frames, fps):
    """Mouth opening for a singing animal from timed sounds."""
    from ..audio.lipsync import curves
    m = curves(timed, frames, fps); return np.clip(m[:, 0] * 1.15, 0, 1), m[:, -1]
