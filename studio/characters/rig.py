"""Skeleton: a clean 60-bone production rig derived from the base human, with skin weights for body and clothes."""
import bpy
import numpy as np
from scipy.spatial import cKDTree
from ..core.geo import link
from ..core.mathx import unit

# rig bone -> (parent, base-human bones it absorbs)
def _skeleton():
    d = {"hips": (None, ["root", "spine05", "pelvis.L", "pelvis.R"]), "spine": ("hips", ["spine04", "spine03"]), "chest": ("spine", ["spine02", "spine01", "breast.L", "breast.R"]),
         "neck": ("chest", ["neck01", "neck02", "neck03"]), "head": ("neck", ["head"])}
    for s in "LR":
        d.update({f"clavicle.{s}": ("chest", [f"clavicle.{s}", f"shoulder01.{s}"]), f"upperarm.{s}": (f"clavicle.{s}", [f"upperarm01.{s}"]), f"upperarm_tw.{s}": (f"upperarm.{s}", [f"upperarm02.{s}"]),
                  f"forearm.{s}": (f"upperarm.{s}", [f"lowerarm01.{s}"]), f"forearm_tw.{s}": (f"forearm.{s}", [f"lowerarm02.{s}"]), f"hand.{s}": (f"forearm.{s}", [f"wrist.{s}"] + [f"metacarpal{k}.{s}" for k in (1, 2, 3, 4)]),
                  f"thigh.{s}": ("hips", [f"upperleg01.{s}", f"upperleg02.{s}"]), f"shin.{s}": (f"thigh.{s}", [f"lowerleg01.{s}", f"lowerleg02.{s}"]), f"foot.{s}": (f"shin.{s}", [f"foot.{s}"]),
                  f"toe.{s}": (f"foot.{s}", [f"toe{a}-{b}.{s}" for a in range(1, 6) for b in range(1, 4)])})
        for f, n in enumerate(("thumb", "index", "middle", "ring", "pinky"), 1):
            for k in (1, 2, 3):
                d[f"{n}{k}.{s}"] = (f"{n}{k - 1}.{s}" if k > 1 else f"hand.{s}", [f"finger{f}-{k}.{s}"])
    return d


SKELETON = _skeleton(); BONES = list(SKELETON); FINGERS = ("thumb", "index", "middle", "ring", "pinky")


def body_weights(B):
    """Base-human weights collapsed onto the rig bones; facial bones follow the head."""
    owner = {b: r for r, (_, bs) in SKELETON.items() for b in bs}; W = np.zeros((len(B.verts), len(BONES)), np.float32)
    for k, b in enumerate(B.weight_bones):
        W[:, BONES.index(owner.get(b, "head"))] += B.weights[:, k]
    return W / np.maximum(W.sum(1, keepdims=True), 1e-6)


def joints(H):
    """Rest head/tail of every rig bone, from the fitted character."""
    J, out = H.bone_joint, {}
    for r, (par, bs) in SKELETON.items():
        have = [b for b in bs if b in J]; h, t = J[have[0]][0], J[have[-1] if not r.startswith(("hips", "hand", "chest")) else have[0]][1]
        out[r] = [np.array(h), np.array(t)]
    out["hips"][1] = out["spine"][0].copy(); out["spine"][1] = out["chest"][0].copy(); out["chest"][1] = out["neck"][0].copy()
    for s in "LR":
        out[f"upperarm.{s}"][1] = out[f"upperarm_tw.{s}"][0].copy(); out[f"forearm.{s}"][1] = out[f"forearm_tw.{s}"][0].copy(); out[f"hand.{s}"][1] = (out[f"middle1.{s}"][0] + out[f"hand.{s}"][0]) / 2
        out[f"toe.{s}"] = [out[f"foot.{s}"][1].copy(), out[f"foot.{s}"][1] + np.array([0, -.05, 0])]
    c = np.array([0, out["neck"][0][1], 0]); skull = H.head_origin
    out["neck"][1] = np.array([0, out["neck"][0][1], skull[2] - .22]); out["head"] = [out["neck"][1].copy(), skull + np.array([0, 0, .25])]
    return {k: (np.asarray(a, float), np.asarray(b, float) if np.linalg.norm(np.asarray(b) - a) > 1e-3 else np.asarray(a, float) + np.array([0, 0, .02])) for k, (a, b) in out.items()}


class Rig:
    """Armature object plus the rest matrices needed to turn numpy poses into stored bone keyframes."""

    def __init__(self, name, J, extra=None, coll=None):
        self.J = dict(J); self.parent = {b: SKELETON[b][0] for b in BONES}; self.order = list(BONES)
        for b, (par, h, t) in (extra or {}).items():
            self.J[b] = (np.asarray(h, float), np.asarray(t, float)); self.parent[b] = par; self.order.append(b)
        arm = bpy.data.armatures.new(name + "_rig"); self.obj = link(bpy.data.objects.new(name + "_rig", arm), coll=coll); bpy.context.view_layer.objects.active = self.obj
        bpy.ops.object.mode_set(mode="EDIT")
        for b in self.order:
            e = arm.edit_bones.new(b); e.head, e.tail = self.J[b][0].tolist(), self.J[b][1].tolist(); e.roll = 0
            if self.parent[b]:
                e.parent = arm.edit_bones[self.parent[b]]
        bpy.ops.object.mode_set(mode="OBJECT"); self.obj.hide_render = True
        self.rest = {b: np.array(arm.bones[b].matrix_local) for b in self.order}; self.head_at = {b: self.J[b][0] for b in self.order}
        for pb in self.obj.pose.bones:
            pb.rotation_mode = "QUATERNION"
        for b in self.order:                              # arms can stretch without fattening or shearing the hand
            if b.split(".")[0] in ("upperarm_tw", "forearm", "forearm_tw", "hand"):
                arm.bones[b].inherit_scale = "NONE"

    def skin(self, obj, W, names=BONES):
        """Attach a mesh with weights W (vertices x names)."""
        for k, n in enumerate(names):
            i = np.nonzero(W[:, k] > .004)[0]
            if len(i) == 0:
                continue
            g = obj.vertex_groups.new(name=n); w = np.round(W[i, k], 3)
            for v in np.unique(w):
                g.add(i[w == v].tolist(), float(v), "REPLACE")
        m = obj.modifiers.new("Rig", "ARMATURE"); m.object = self.obj; obj.parent = self.obj; return obj

    def attach(self, obj, bone, M=None):
        """Rigidly parent an object to a bone; its coordinates stay in character space."""
        from mathutils import Matrix
        obj.parent = self.obj; obj.parent_type = "BONE"; obj.parent_bone = bone
        L = np.linalg.norm(self.J[bone][1] - self.J[bone][0]); off = np.eye(4); off[1, 3] = L; inv = np.linalg.inv(self.rest[bone] @ off)
        obj.matrix_parent_inverse = Matrix.Identity(4); obj.matrix_basis = Matrix((inv @ (np.eye(4) if M is None else M)).tolist()); return obj


def transfer(points, src, W, k=6):
    """Weights for clothing: distance-weighted average of the nearest body points."""
    d, i = cKDTree(src).query(points, k=k); w = 1 / np.maximum(d, 1e-4) ** 2; w /= w.sum(1, keepdims=True); return (W[i] * w[..., None]).sum(1)
