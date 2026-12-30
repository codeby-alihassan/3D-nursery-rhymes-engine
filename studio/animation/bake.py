"""Stores performances as real Blender animation: every bone, face shape and eye gets keyframes in an action."""
import bpy
import numpy as np
from mathutils import Matrix
from ..characters.face import key_values
from ..core.mathx import Rx, Ry, Rz, S, T
from .pose import IX, Poser

FACE_DIALS = {"open": "open", "smile": "smile", "frown": "frown", "wideM": "wide", "pucker": "pucker", "funnel": "funnel", "upper": "upper", "lower": "lower", "press": "press", "tuck": "tuck", "cheek": "cheek", "sneer": "sneer",
              "puff": "puff", "tongue": "tongue", "blinkL": "blinkL", "blinkR": "blinkR", "squint": "squint", "browUp": "browUp", "browDown": "browDown", "browSad": "browSad", "browAngry": "browAngry", "wide": "wideEye"}


def face_controls(v):
    c = {FACE_DIALS[k]: float(v[IX[k]]) for k in FACE_DIALS}; w = c.pop("wideEye"); c["wideL"] = c["wideR"] = w; sm = c["smile"]
    if sm < 0:
        c["frown"] = max(c["frown"], -sm); c["smile"] = 0.
    c["smile"] *= 1 - .50 * float(np.clip(c["open"] * 1.6, 0, 1))          # an open mouth laughs with its lower edge; corners pulled up as well would make horns
    c["squintL"] = c["squintR"] = c.pop("squint"); return c


def spring(track, fps, k=150., c=11.):
    """Lagging offset of a soft part hung from a moving point. track: (frames, n)."""
    q, v = np.zeros(track.shape[1]), np.zeros(track.shape[1]); out = np.zeros_like(track); dt = 1 / fps
    acc = np.zeros_like(track); acc[1:-1] = (track[2:] - 2 * track[1:-1] + track[:-2]) / dt / dt
    for i in range(len(track)):
        for _ in range(4):
            v = v + (-k * q - c * v - acc[i]) * dt / 4; q = q + v * dt / 4
        out[i] = q
    return out


def quats(R):
    """Rotation matrices (n,3,3) to sign-continuous quaternions."""
    q = np.array([Matrix(m.tolist()).to_quaternion()[:] for m in R])
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0:
            q[i] = -q[i]
    return q


def curves(owner, name, tracks, start=1, slot_name=None):
    """Write {(data_path, index): values} as keyframes on owner, one key per frame."""
    owner.animation_data_create(); act = bpy.data.actions.new(name); kind = owner.id_type; slot = act.slots.new(id_type=kind, name=slot_name or owner.name)
    strip = act.layers.new("Layer").strips.new(type="KEYFRAME"); bag = strip.channelbag(slot, ensure=True)
    for (path, i), y in tracks.items():
        fc = bag.fcurves.new(path, index=i); y = np.asarray(y, np.float32); co = np.empty(len(y) * 2, np.float32); co[0::2] = np.arange(len(y)) + start; co[1::2] = y
        if np.ptp(y) < 1e-6:
            co = co[:2]
        fc.keyframe_points.add(len(co) // 2); fc.keyframe_points.foreach_set("co", co); fc.keyframe_points.foreach_set("interpolation", np.full(len(co) // 2, 1, np.int32)); fc.update()
    owner.animation_data.action = act; owner.animation_data.action_slot = slot; return act


def perform(ch, V, fps=30, start=1, world=None, facing=None, scale=1., name="take", look=None, reach=None):
    """Bake a performance. V: (frames, dials). world: (frames,3) or one position; facing: yaw per frame."""
    n = len(V); P = ch.poser = getattr(ch, "poser", None) or Poser(ch.rig); w = np.zeros((n, 3)) if world is None else np.broadcast_to(np.asarray(world, float), (n, 3)).copy(); f = np.zeros(n) if facing is None else np.broadcast_to(np.asarray(facing, float), (n,)).copy()
    g = lambda k: V[:, IX[k]]; drv = np.stack([g("hx") + .30 * np.sin(g("cy") + g("lean")) + .22 * np.sin(g("ny")) + w[:, 0] * np.cos(f), -g("hy") - .30 * np.sin(g("cx")) + w[:, 1] * np.cos(f), g("z") + g("hz") + w[:, 2], g("spin") + f + .6 * g("nz") + .5 * g("hrz")], 1)
    lag = spring(drv, fps); lag[:, 3] *= .6; order = ch.rig.order; rest = {b: ch.rig.rest[b][:3, :3] for b in order}; B = {b: np.empty((n, 3, 3)) for b in order}; loc = np.empty((n, 3)); obj = []
    V = V.copy(); roots = []; long_ = {s: np.ones(n) for s in "LR"}
    for i in range(n):
        v = V[i]; roots.append(T(*w[i]) @ Rz(f[i]) @ T(v[IX["rootx"]], -v[IX["rooty"]], v[IX["z"]]) @ Rz(v[IX["spin"]]) @ Ry(v[IX["lean"]]) @ Rx(v[IX["pitch"]]) @ S(scale))
    if look is not None and look[1].max() > 0:
        head = P.at["head"] + P.head_centre * .8
        for i in np.nonzero(look[1] > 0)[0]:
            d = np.linalg.inv(roots[i]) @ np.r_[look[0][i], 1.]; d = d[:3] - head; yaw = np.clip(np.arctan2(d[0], -d[1]), -1.5, 1.5); up = np.clip(np.arctan2(d[2], np.hypot(d[0], d[1])), -.7, .8); k = look[1][i]; cz = V[i, IX["cz"]]
            for dial, x in (("nz", np.clip((yaw - cz * .5) * .62, -.95, .95)), ("gx", np.clip(yaw * .38, -.42, .42)), ("nx", -up * .55), ("gz", np.clip(up * .45, -.3, .3))):
                V[i, IX[dial]] += (x - V[i, IX[dial]]) * k
    for i in range(n):
        near = {} if not reach else {s: ((np.linalg.inv(roots[i]) @ np.r_[q[0][i], 1.])[:3], q[1][i]) for s, q in reach.items() if q[1][i] > 0}
        root, D, hip, sq = P.solve(V[i], lag[i], near)
        for s in "LR":
            long_[s][i] = P.stretch[s]
        for b in order:
            p = ch.rig.parent[b]; d = D[b] if p is None else D[p].T @ D[b]; B[b][i] = rest[b].T @ d @ rest[b]
        loc[i] = rest["hips"].T @ hip; M = T(*w[i]) @ Rz(f[i]) @ T(V[i][IX["rootx"]], -V[i][IX["rooty"]], V[i][IX["z"]]) @ root; obj.append((M, sq))
    tr = {}
    for b in order:
        q = quats(B[b])
        for k in range(4):
            tr[(f'pose.bones["{b}"].rotation_quaternion', k)] = q[:, k]
    for k in range(3):
        tr[('pose.bones["hips"].location', k)] = loc[:, k]
    for s in "LR":                                    # arms that reach further than they are long
        for b in (f"upperarm.{s}", f"upperarm_tw.{s}", f"forearm.{s}", f"forearm_tw.{s}"):
            for k in range(3):
                tr[(f'pose.bones["{b}"].scale', k)] = long_[s] if k == 1 else np.ones(n)
    ob = ch.rig.obj; ob.rotation_mode = "QUATERNION"; q = quats(np.array([m[:3, :3] for m, _ in obj])); sq = np.array([s for _, s in obj])
    for k in range(3):
        tr[("location", k)] = [m[k, 3] for m, _ in obj]; tr[("scale", k)] = scale * (sq if k == 2 else 1 / np.sqrt(sq))
    for k in range(4):
        tr[("rotation_quaternion", k)] = q[:, k]
    acts = [curves(ob, f"{ch.name}_{name}_body", tr, start)]
    vals = [key_values(face_controls(v)) for v in V]
    for o in ch.keyed:
        keys = o.data.shape_keys; t = {(f'key_blocks["{k.name}"].value', 0): [x.get(k.name, 0.) for x in vals] for k in keys.key_blocks[1:]}
        if t:
            acts.append(curves(keys, f"{o.name}_{name}_face", t, start))
    for e in ch.eyes.values():
        acts.append(curves(e, f"{e.name}_{name}", {("rotation_euler", 0): -g("gz"), ("rotation_euler", 2): g("gx")}, start))
    ch.actions = acts; return acts


def still(ch, v, **k):
    """Hold one pose (for tests and stills)."""
    return perform(ch, np.repeat(np.asarray(v)[None], 3, 0), name="still", **k)
