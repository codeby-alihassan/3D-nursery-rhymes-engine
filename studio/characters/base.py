"""Loads the public-domain base human: mesh, UVs, groups, skeleton, skin weights and shapes."""
import json, os
from functools import lru_cache
import numpy as np

HERE = os.path.join(os.path.dirname(__file__), "..", "..", "library", "base_human")


class BaseHuman:
    def __init__(self):
        z = np.load(f"{HERE}/base_human.npz"); m = json.load(open(f"{HERE}/base_human.json"))
        self.verts = z["verts"].astype(float); self.uv = z["uv"]; self.faces = z["faces"]; self.face_uv = z["face_uv"]
        self.groups = m["groups"]; self.face_group = z["face_group"]; self.bones = m["bones"]; self.joints = m["joints"]
        self.weight_bones = m["weight_bones"]
        self.weights = np.zeros((len(self.verts), len(self.weight_bones)), np.float32)
        self.weights[z["w_vert"], z["w_bone"]] = z["w_val"]
        self.shapes = {n: (z[f"s{k}_i"], z[f"s{k}_d"].astype(float)) for k, n in enumerate(m["shapes"])}

    def group_faces(self, *names):
        return np.nonzero(np.isin(self.face_group, [self.groups.index(n) for n in names]))[0]

    def group_verts(self, *names):
        return np.unique(self.faces[self.group_faces(*names)])

    def morph(self, **amounts):
        """Vertices with shapes applied, e.g. morph(**{'body/female-child': 1.0})."""
        v = self.verts.copy()
        for n, a in amounts.items():
            i, d = self.shapes[n]; v[i] += d * a
        return v

    def delta(self, name):
        i, d = self.shapes[name]; o = np.zeros_like(self.verts); o[i] = d; return o

    def joint(self, verts, name):
        return verts[self.joints[name]].mean(0)


@lru_cache(1)
def base():
    return BaseHuman()
