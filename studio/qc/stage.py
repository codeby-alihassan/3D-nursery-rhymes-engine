"""Checks on the 3D scene before anything is rendered: framing, contact, collisions, movement. A few seconds per shot."""
import numpy as np
from . import check, found


def poke(ch, dg):
    """How far (in metres) the legs stick out through a skirt right now. The skin under other clothes does not exist, so only skirts can fail."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from ..characters.rig import BONES
    o = ch.objects["skirt"]; A = ch.rig.obj; H = ch.H.rest
    if not hasattr(ch, "_legs"):
        b = [BONES.index(q) for q in BONES if q[:5] in ("thigh", "shin.")]; i = ch.used[~ch.covered[ch.used]]; i = i[ch.W[i][:, b].sum(1) > .5]; i = i[::max(len(i) // 900, 1)]; ch._legs = (np.c_[H[i], np.ones(len(i))], ch.W[i] / ch.W[i].sum(1, keepdims=True))
    P, w = ch._legs; M = np.stack([np.array(A.pose.bones[b].matrix) @ np.linalg.inv(ch.rig.rest[b]) for b in BONES]); v = np.einsum("ik,kab,ib->ia", w, M, P)[:, :3]; e = o.evaluated_get(dg); m = e.to_mesh(); co = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", co); T = np.linalg.inv(np.array(A.matrix_world)) @ np.array(o.matrix_world); co = co.reshape(-1, 3) @ T[:3, :3].T + T[:3, 3]; tree = BVHTree.FromPolygons([Vector(q) for q in co], [tuple(q.vertices) for q in m.polygons]); e.to_mesh_clear(); c = co.mean(0); bad = 0.; m, n = o["rings"]; hem = co[(n - 1) * m:n * m]; run = hem - co[(n - 4) * m:(n - 3) * m]; run /= np.linalg.norm(run, axis=1, keepdims=True) + 1e-9
    for x in v[v[:, 2] < co[:, 2].max()]:
        q = tree.find_nearest(Vector(x), .10)
        if q[0] is None:
            continue
        d = x - np.array(q[0]); r = np.array([*(np.array(q[0]) - c)[:2], 0.]); r /= np.linalg.norm(r) + 1e-9
        k = int(np.argmin(np.linalg.norm(hem - np.array(q[0]), axis=1)))
        if (x - hem[k]) @ run[k] < -.002:                        # beside the cloth, not beyond its hem
            o = Vector(x + r * .002)                              # truly outside only if no cloth lies further out
            if d @ r > bad and tree.ray_cast(o, Vector(r), .4)[0] is None and tree.ray_cast(o, Vector(r + [0, 0, 1.]).normalized(), .4)[0] is None:
                bad = float(d @ r)
    return bad


def track(sc, step=1):
    """Follow bones, soles, camera and faces through the shot. Returns {name: arrays} for the checks below."""
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view as wcv
    n = sc.n; F = list(range(0, n, step)); P = {}; cam = sc.camera; bs = bpy.context.scene
    for name, ch in sc.chars.items():
        person = hasattr(ch, "rig"); arm = ch.rig.obj if person else ch.arm; keep = [b for b in (("hips", "chest", "head", "hand.L", "hand.R", "foot.L", "foot.R", "forearm.L", "forearm.R", "shin.L", "shin.R") if person else ("body", "head", "legFL", "legFR", "legBL", "legBR"))]; P[name] = dict(person=person, arm=arm, keep=keep, pos=np.zeros((len(F), len(keep), 3)), face=np.zeros((len(F), 4, 3)), sole=np.zeros((len(F), 2, 3)), handin=np.zeros(len(F)), ch=ch, hidden=np.zeros(len(F)))
        if person:
            rest = ch.rig.rest; pts = []
            for s in "LR":
                q = []
                for k, o in ch.objects.items():
                    g = o.vertex_groups.get(f"foot.{s}") if o.type == "MESH" else None
                    if g is not None:
                        co = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3); low = co[co[:, 2] < co[:, 2].min() + .012]; low = low[(low[:, 0] > 0) == (s == "L")]; q += [low[:: max(len(low) // 40, 1)]]
                q = np.concatenate(q) if q else np.zeros((1, 3)); q = q[q[:, 2] < q[:, 2].min() + .015]; pts.append((f"foot.{s}", np.linalg.inv(rest[f"foot.{s}"]) @ np.c_[q, np.ones(len(q))].T))
            P[name]["pts"] = pts
    C = np.zeros((len(F), 3)); near = np.full(len(F), 99.); G = sc.set.ground
    for j, i in enumerate(F):
        sc.frame(i); bpy.context.view_layer.update(); C[j] = cam.matrix_world.translation; dg = bpy.context.evaluated_depsgraph_get()
        for name, p in P.items():
            A = p["arm"]; W = np.array(A.matrix_world); B = A.pose.bones; p["pos"][j] = [np.array(A.matrix_world @ B[b].head) for b in p["keep"]]; ch = p["ch"]
            if p["person"]:
                M = np.array(B["head"].matrix); c, r = ch.rig.head_centre, ch.rig.head_radii; p["face"][j] = sc.face(ch)
                for k, (b, q) in enumerate(p["pts"]):
                    v = (W @ np.array(B[b].matrix) @ q)[:3].T; d = v[:, 2] - G(v[:, 0], v[:, 1]); m = d.argmin(); p["sole"][j, k] = [*v.mean(0)[:2], d[m]]
                inv = np.linalg.inv(W @ M @ np.linalg.inv(ch.rig.rest["head"])); deep = 9.
                for s in "LR":
                    x = (inv @ np.r_[np.array(A.matrix_world @ B[f"middle1.{s}"].head), 1.])[:3] - (ch.J["head"][0] + c); deep = min(deep, float(np.linalg.norm(x / (r * np.array([1., 1., 1.])))))
                p["handin"][j] = deep
            else:
                p["face"][j] = sc.face(ch)
            if j % max(1, 6 // step) == 0:
                if p["person"] and "skirt" in ch.objects:
                    p.setdefault("poke", np.zeros(len(F)))[j] = poke(ch, dg)
                own = {q.name for q in (ch.objects.values() if isinstance(ch.objects, dict) else ch.objects)}; o = Vector(C[j]); no = 0
                for t in map(Vector, sc.face(ch, True)):             # nine rays spread over the face
                    d = t - o; hit, loc, _, _, ob, _ = bs.ray_cast(dg, o, d.normalized(), distance=d.length * .97); no += bool(hit and ob.name not in own and (ob.original.name if ob.original else "") not in own and (loc - t).length > .12)
                p["hidden"][j] = no / 9
        f = cam.data.view_frame(scene=bs); R = cam.matrix_world.to_3x3(); near[j] = 50.
        for u in (.08, .5, .92):                                        # nine rays across the picture
            for v in (.1, .5, .9):
                d = (R @ (f[2] + (f[1] - f[2]) * u + (f[3] - f[2]) * v)).normalized(); hit, loc, *_ = bs.ray_cast(dg, Vector(C[j]), d, distance=50.); near[j] = min(near[j], (loc - Vector(C[j])).length) if hit else near[j]
    uv = {}
    for name, p in P.items():
        U = np.zeros((len(F), 4, 3))
        for j, i in enumerate(F):
            bs.frame_set(i + 1); U[j] = [list(wcv(bs, cam, Vector(x))) for x in p["face"][j]]
        uv[name] = U
    return dict(frames=F, people=P, uv=uv, camera=C, near=near, ground=G, step=step, spec=sc.shot.s, clearance=C[:, 2] - G(C[:, 0], C[:, 1]))


def _runs(mask, F): return [F[i] for i in np.flatnonzero(mask)]


def _on(D): return [n for n in D["people"] if not D["spec"].get("on") or n in D["spec"]["on"]]


@check("faces in frame", "stage", "heads cut off or outside the picture")
def in_frame(D, shot="", hidden_until=0):
    out = []; tight = D["spec"].get("size") in ("extreme_close", "close")
    for n in _on(D):
        U = D["uv"][n]; z = U[:, 0, 2]; top, c, chin = U[:, 2, 1], U[:, 0], U[:, 3, 1]; bad = (z < 0) | (c[:, 0] < .02) | (c[:, 0] > .98) | (chin < -.02) | (top > (1.25 if tight else 1.035)); bad &= D["frames"] >= np.asarray(hidden_until); k = _runs(bad, D["frames"]); out.append(found("faces in frame", len(k) > 1, f"{n}: head leaves the picture (top at {top.max():.2f}, side {c[:, 0].min():.2f} to {c[:, 0].max():.2f})" if k else f"{n} inside", shot, k))
    return out


@check("faces visible", "stage", "something stands between the camera and a face")
def visible(D, shot=""):
    out = []
    for n in _on(D):
        k = _runs(D["people"][n]["hidden"] > .15, D["frames"]); m = max(1, len(D["frames"]) // max(1, 6 // D["step"])); out.append(found("faces visible", len(k) > .25 * m, f"{n}: face covered in {len(k)} of {m} samples" if k else f"{n} visible", shot, k, "review"))
    return out


@check("feet on the ground", "stage", "characters float or sink")
def grounded(D, shot="", allow=False):
    out = []
    for n, p in D["people"].items():
        if p["person"] and not allow:
            low = p["sole"][:, :, 2].min(1); sink = low < -.05; k = _runs(sink, D["frames"]); fl = low > .06; run = np.convolve(fl, np.ones(max(2, int(24 / D["step"]))), "valid") >= max(2, int(24 / D["step"])); k2 = _runs(run, D["frames"]); out.append(found("feet on the ground", len(k) > 1 or len(k2) > 0, f"{n}: " + (f"feet {-low.min() * 100:.0f} cm under the ground" if len(k) > 1 else "floats for most of a second" if k2 else f"lowest sole {low.min() * 100:+.1f} cm"), shot, k or k2))
    return out


@check("no sliding feet", "stage", "a foot carrying weight glides over the floor")
def sliding(D, shot="", speed=.55, fps=30):
    out = []
    for n, p in D["people"].items():
        if p["person"] and len(D["frames"]) > 3:
            s = p["sole"]; dt = D["step"] / fps; v = np.linalg.norm(np.diff(s[:, :, :2], axis=0), axis=2) / dt; down = (s[:-1, :, 2] < .012) & (s[1:, :, 2] < .012); both = np.where(down, v, 0); w = np.where(down.all(1), both.min(1), both.max(1)); bad = w > speed; k = _runs(np.convolve(bad, np.ones(3), "same") >= 3, D["frames"]); out.append(found("no sliding feet", len(k) > 0, f"{n}: planted foot moves at {w.max() * 100:.0f} cm/s" if k else f"{n}: at most {np.percentile(w, 95) * 100:.0f} cm/s", shot, k))
    return out


@check("no collisions", "stage", "two characters stand inside each other")
def collisions(D, shot=""):
    out, N = [], list(D["people"]); r = lambda p: (.17 if p["person"] else .24 * p["ch"].scale) * 1.; hr = lambda p: float(p["ch"].rig.head_radii[0] if p["person"] else p["ch"].head_radii[0] * p["ch"].scale)
    for a in range(len(N)):
        for b in range(a + 1, len(N)):
            p, q = D["people"][N[a]], D["people"][N[b]]; d = np.linalg.norm(p["face"][:, 0] - q["face"][:, 0], axis=1) - .86 * (hr(p) + hr(q)); e = np.linalg.norm(p["pos"][:, 0] - q["pos"][:, 0], axis=1) - (r(p) + r(q)); m = np.minimum(d, e); k = _runs(m < 0, D["frames"])
            if k:
                out.append(found("no collisions", True, f"{N[a]} and {N[b]} overlap by {-m.min() * 100:.0f} cm", shot, k))
    return out or [found("no collisions", False, f"{len(N)} characters apart", shot)]


@check("clothes fit", "stage", "legs poke through a skirt")
def clothes(D, shot="", limit=.012):
    out = []
    for n, p in D["people"].items():
        if "poke" in p:
            k = _runs(p["poke"] > limit, D["frames"]); m = p["poke"].max(); out.append(found("clothes fit", bool(k), f"{n}: leg {m * 100:.1f} cm through the skirt" if k else f"{n}: legs stay inside", shot, k))
    return out


@check("hands outside head", "stage", "hands or arms go through the face")
def hands(D, shot=""):
    out = []
    for n, p in D["people"].items():
        if p["person"]:
            k = _runs(p["handin"] < .88, D["frames"]); out.append(found("hands outside head", len(k) > 1, f"{n}: hand {(1 - p['handin'].min()) * 100:.0f}% inside the head" if len(k) > 1 else f"{n} clear", shot, k))
    return out


@check("no jerks", "animation", "a body part jumps between two frames")
def pops(D, shot="", limit=.16):
    out = []; q = D["step"]
    for n, p in D["people"].items():
        if len(D["frames"]) > 4 and q == 1:
            x = p["pos"]; a = np.linalg.norm(x[2:] - 2 * x[1:-1] + x[:-2], axis=2); b = np.maximum(np.roll(a, 2, 0), np.roll(a, -2, 0)); w = a.max(1); k = [D["frames"][i + 1] for i in np.flatnonzero(w > limit)]; j = np.unravel_index(a.argmax(), a.shape); out.append(found("no jerks", len(k) > 0, f"{n}: {p['keep'][j[1]]} jumps {a.max() * 100:.0f} cm" if k else f"{n}: largest jolt {a.max() * 100:.0f} cm", shot, k))
    return out


@check("keeps moving", "animation", "a character stands like a statue")
def alive(D, shot="", least=.012):
    out = []
    for n, p in D["people"].items():
        x = p["pos"]; r = np.ptp(x, axis=0).max(); out.append(found("keeps moving", r < least and len(x) > 8, f"{n}: moves {r * 100:.1f} cm in the whole shot", shot, []))
    return out


@check("camera placement", "stage", "camera in the ground, inside an object, or jerky")
def camera(D, shot=""):
    c = D["camera"]; low = D["clearance"].min(); near = D["near"].min(); a = np.linalg.norm(np.diff(c, 2, axis=0), axis=1).max() if len(c) > 4 and D["step"] == 1 else 0.; w = [t for t, b in ((f"only {low * 100:.0f} cm above the ground", low < .10), (f"an object is {near * 100:.0f} cm in front of the lens", near < .35), (f"camera jolts by {a * 100:.0f} cm", a > .25)) if b]; k = _runs(D["near"] < .35, D["frames"]); return [found("camera placement", w, "; ".join(w) or f"nearest object {near:.1f} m away", shot, k)]


def all_checks(D, shot="", fps=30, rises=False, faces_from=0):
    """rises: somebody comes up from below the picture. faces_from: first frame in which the faces must be in the picture (they run in, or the shot starts on their boots)."""
    return in_frame(D, shot, max(22 if rises else 0, faces_from)) + visible(D, shot) + grounded(D, shot, rises) + sliding(D, shot, fps=fps) + collisions(D, shot) + clothes(D, shot) + hands(D, shot) + pops(D, shot) + alive(D, shot) + camera(D, shot)
