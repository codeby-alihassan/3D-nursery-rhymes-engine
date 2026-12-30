"""Assembles a complete human character in Blender from a character sheet (a plain dictionary)."""
import bpy
import numpy as np
from ..core.geo import link, merge, mesh, sphere_geo, subdiv, set_matrix
from ..core.materials import material
from ..core.mathx import S, T, hex_rgb, mix, recolour
from . import face as F, folds, hair as Hr, rig as Rg
from .toon import ToonHuman


class Human:
    def __init__(self, sheet, strands=True, head_only=False):
        self.sheet = sheet; self.name = n = sheet["name"]; self.coll = bpy.data.collections.new(n); bpy.context.scene.collection.children.link(self.coll)
        H = self.H = ToonHuman(sheet["body_mix"], sheet.get("face", {})).build(sheet.get("body")); H._prepare_shapes(); B = H.B
        self.J = Rg.joints(H); extra = {}
        for hook in sheet.get("bones", []):
            extra.update(hook(H, self.J))
        self.rig = Rg.Rig(n, self.J, extra, self.coll); self.W = Rg.body_weights(B); self.W[H.hw > .55] = 0; self.W[H.hw > .55, Rg.BONES.index("head")] = 1
        soft = (H.hw > .02) & (H.hw <= .55); w = (H.hw[soft] / .55)[:, None]; hd = np.zeros(len(Rg.BONES)); hd[Rg.BONES.index("head")] = 1; self.W[soft] = self.W[soft] * (1 - w) + hd * w
        q = H.rest[(H.hw > .55) & (np.arange(len(H.rest)) < 13380)]; c = (q.max(0) + q.min(0)) / 2; self.rig.head_radii = np.ptp(q, 0) / 2; self.rig.head_radii[0] *= .93; self.rig.head_centre = c - self.J["head"][0]; self.rig.eye_at = (H.face["eye_az"], H.face["eye_el"])
        self.objects, self.keyed = {}, []
        with recolour(sheet.get("recolour")):                     # variants wear the same clothes and hair in other colours
            self._skin(); self._eyes(); self._features(); self._hair(strands)
            if not head_only:
                for fn in sheet.get("outfit", []):
                    fn(self)
                folds.add(self)
            self._hide_covered()

    # ---- parts
    def _skin(self):
        H, B, sh = self.H, self.H.B, self.sheet; faces = B.faces[B.group_faces("body")]
        sock = np.concatenate([H.eye[s]["socket"] for s in "LR"]); self.faces = faces[~np.isin(faces, sock).any(1)]
        self.used = np.unique(self.faces); self.remap = r = np.full(len(H.rest), -1); r[self.used] = np.arange(len(self.used)); self.covered = np.zeros(len(H.rest), bool)
        self.colors = F.skin_colors(H, sh)
        for hook in sh.get("skin_paint", []):
            hook(self)

    def _finish_skin(self, keep):
        H, r, u = self.H, self.remap, self.used; u = np.unique(keep); r = np.full(len(H.rest), -1); r[u] = np.arange(len(u)); rest = H.rest[u]
        at = dict(rest=rest); at.update({k: v[u] for k, v in getattr(self, "skin_attrs", {}).items()})
        o = mesh(self.name + "_skin", rest, r[keep], self.colors[u], material("skin", **self._skin_opts()), None, coll=self.coll, attrs=at)
        F.add_shapes(o, rest, lambda n: rest + H.shape_delta(**F.SHAPES[n])[u], F.SHAPES); self.rig.skin(o, self.W[u]); subdiv(o, self.sheet.get("subdiv", 1)); self._keep("skin", o)

    def _skin_opts(self):
        """Skin options from the sheet; freckles are given as directions and placed on the finished face."""
        o = dict(self.sheet.get("skin_opts", {})); fr = self.sheet.get("freckles")
        if fr:
            H = self.H; q = np.array(fr, float); o["spots"] = tuple(tuple(np.round(x, 5)) for x in H.surface(q[:, 0], q[:, 1], 0.) + H.head_origin)
        return o

    def _keep(self, key, o):
        self.objects[key] = o
        if o.type == "MESH" and o.data.shape_keys:
            self.keyed.append(o)
        return o

    def _eyes(self):
        H, sh = self.H, self.sheet; self.eyes = {}
        for s in "LR":
            E = H.eyeball[s]; V, f = sphere_geo(48); V = V @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0.]]).T
            c = E["c"] + H.head_origin; pivot = link(bpy.data.objects.new(f"{self.name}_eyepivot{s}", None), coll=self.coll); self.rig.attach(pivot, "head", T(c) @ S(*E["r"])); pivot.empty_display_size = .01
            o = mesh(f"{self.name}_eye{s}", V, f, "#ffffff", material("eye", pivot=pivot, **sh["eye"]), coll=self.coll); o.parent = pivot; o.rotation_mode = "XYZ"; self.eyes[s] = o; self.objects["eye" + s] = o

    def _features(self):
        H, sh, n = self.H, self.sheet, self.name; O = H.head_origin
        shaped = {k: H.rest + H.shape_delta(**c) for k, c in F.SHAPES.items() if k[:5] in ("blink", "squin", "wideL", "wideR")}
        for s in "LR":
            V, f = F.lash_geo(H, s, H.rest, sh["lash"]); o = mesh(f"{n}_lash{s}", V, f, sh["lash"]["color"], material("matte"), coll=self.coll)
            F.add_shapes(o, V, lambda k: F.lash_geo(H, s, shaped[k], sh["lash"])[0] if k in shaped and k.rstrip("50")[-1] == s else None, F.SHAPES); self.rig.attach(o, "head"); self._keep("lash" + s, o)
            V, f = F.brow_geo(H, s, sh["brow"]); o = mesh(f"{n}_brow{s}", V, f, sh["brow"]["color"], material("hairmesh"), coll=self.coll, attrs=dict(uv=np.stack([np.r_[np.tile(np.arange(10) / 10., 15), 0, 0], np.r_[np.repeat(np.arange(15) / 15., 10), 0, 1]], 1)))
            F.add_shapes(o, V, lambda k: F.brow_geo(H, s, sh["brow"], *F.BROW[k])[0], F.BROW); self.rig.attach(o, "head"); self._keep("brow" + s, o)
            V, f, c = F.ear_geo(H, s, sh["skin"], sh.get("blush", "#f0685f")); o = mesh(f"{n}_ear{s}", V, f, c, material("skin", **{k: v for k, v in self._skin_opts().items() if k != "spots"}), coll=self.coll, attrs=dict(rest=V)); subdiv(o, 1); self.rig.attach(o, "head"); self.objects["ear" + s] = o
        for part, geo, mat in F.mouth_parts(H, sh):
            V, f, c = merge(geo); V = V + O; o = mesh(f"{n}_{part}", V, f, c, material(mat), coll=self.coll, attrs=dict(rest=V))
            F.add_shapes(o, V, lambda k: None if (d := F.mouth_offset(k, part, H)) is None else V + np.asarray(d), list(F.SHAPES) + ["tongue"]); self.rig.attach(o, "head"); self._keep(part, o)

    def _hair(self, strands):
        for item in self.sheet.get("hair", []):
            for bone, objs in item(self, strands):
                for o in objs:
                    self.rig.attach(o, bone); self.objects[o.name] = o

    def _hide_covered(self):
        torso = (self.W[:, :3].sum(1) > .6) & (self.H.rest[:, 2] < self.J["neck"][0][2] - .05); self.covered |= torso      # characters are never undressed
        keep = self.faces[~self.covered[self.faces].any(1)]; self._finish_skin(keep)

    def face(self, **controls):
        """Set the face now (for tests and stills). Controls as in ToonHuman.shape plus brow*, gazeX, gazeZ (radians)."""
        gx, gz = controls.pop("gazeX", 0.), controls.pop("gazeZ", 0.); val = F.key_values(controls)
        for o in self.keyed:
            for k in o.data.shape_keys.key_blocks[1:]:
                k.value = float(val.get(k.name, 0.))
        for e in self.eyes.values():
            e.rotation_euler = (-gz, 0, gx)
