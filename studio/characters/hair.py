"""Groomed hair: guide curves become clumps of strands over solid cores, so styles read well far away and up close."""
import bpy
import numpy as np
from ..core.geo import link, merged, rings_along, tube_geo
from ..core.materials import material
from ..core.mathx import hex_rgb, mix, smoothstep, spline


class Groom:
    """Collects clumps, then builds one strand object and one solid core object."""

    def __init__(self, name, color, tip, seed=1, strand=.00105, density=1., core=.80):
        self.name, self.color, self.tip, self.rg = name, color, tip, np.random.RandomState(seed)
        self.strand, self.density, self.core = strand, density, core; self.paths, self.cores = [], []

    def clump(self, pts, r, flat=.6, up=(1, 0, 0), root=.75, mid=.35, tip=.10, n=None, steps=14, frizz=.0022, wave=0., stray=.04):
        """One lock of hair. pts: guide points; r: thickest radius; root/tip: relative radius at both ends."""
        P = spline(pts, steps) if len(pts) > 2 else np.linspace(pts[0], pts[1], steps); t = np.linspace(0, 1, steps)
        prof = np.where(t < mid, mix(root, 1., smoothstep(0, mid, t)), mix(1., tip, smoothstep(mid, 1, t) ** 1.25)); R = r * prof
        _, N, B = rings_along(P, R, 4, up); L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); rg = self.rg
        n = int(n or 5200 * r * (r * flat) ** .5 * 30 * self.density) ; n = max(n, 12); a = rg.rand(n) * 2 * np.pi; q = np.sqrt(rg.rand(n)) * (1 + (rg.rand(n) < stray) * rg.rand(n) * .14)
        q = np.maximum(q, .55 + .45 * rg.rand(n)); u, v = np.cos(a) * q, np.sin(a) * q * flat; ph = rg.rand((n) * 3).reshape(n, 3) * 6.28; cut = 1 - rg.rand(n) ** 3 * .22
        tt = t[None] * cut[:, None]; S = np.empty((n, steps, 3))
        for k in range(3):
            S[..., k] = np.interp(tt, t, P[:, k]) + np.interp(tt, t, R * N[:, k]) * u[:, None] + np.interp(tt, t, R * B[:, k]) * v[:, None]
            S[..., k] += frizz * np.sin(tt * (5 + k) + ph[:, k, None]) * tt + (wave * np.sin(tt * 9 + ph[:, :1] * .15) * tt if wave else 0)
        self.paths.append(S)
        V, F = tube_geo(P, np.stack([R, R * flat], 1) * self.core, 10, up); self.cores.append((V, F, np.r_[np.repeat(t, 10), 0, 1], np.r_[np.tile(np.arange(10) / 10, steps), 0, 0]))
        return self

    def build(self, parent=None, strands=True, coll=None):
        out = []
        c0, c1 = hex_rgb(self.color), hex_rgb(self.tip); parts = [(V, F, mix(c0 * .72, mix(c0, c1, .5), t[:, None])) for V, F, t, _ in self.cores]
        core = merged(self.name + "_core", parts, material("hairmesh"), parent, coll=coll)
        uv = np.concatenate([np.stack([a, t, 0 * t], 1) for _, _, t, a in self.cores]).astype(np.float32); core.data.attributes.new("uv", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", uv.ravel()); out.append(core)
        if strands:
            S = np.concatenate([p.reshape(-1, 3) for p in self.paths]); sizes = np.concatenate([np.full(len(p), p.shape[1]) for p in self.paths]); t = np.concatenate([np.tile(np.linspace(0, 1, p.shape[1]), len(p)) for p in self.paths])
            cu = bpy.data.hair_curves.new(self.name); cu.add_curves(sizes.tolist()); cu.attributes["position"].data.foreach_set("vector", S.astype(np.float32).ravel())
            rad = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT"); rad.data.foreach_set("value", (self.strand * (1 - .72 * t ** 2)).astype(np.float32))
            a = cu.attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.tile(np.r_[c0, 1.], (len(S), 1)).astype(np.float32).ravel())
            cu.materials.append(material("hair", tip=self.tip)); o = link(bpy.data.objects.new(self.name, cu), parent, coll); out.append(o)
        self.count = sum(len(p) for p in self.paths); return out


def cap(H, name, color, hairline, off=.006, parent=None):
    """Thin scalp cap under the strands so no skin shows through. hairline(az) gives its lower edge in radians."""
    from ..core.geo import grid_faces, mesh
    az = np.linspace(-np.pi, np.pi, 145)[:-1]; t = np.r_[np.linspace(0, 1, 26), 1.]; n = len(t); lo = hairline(np.abs(az)); el = np.pi / 2 + (lo[None] - np.pi / 2) * t[:, None]; A = np.repeat(az[None], n, 0)
    d = off * (1 - .35 * t ** 10); d[-1] = -.008   # the last ring dives straight under the skin: a clean edge instead of a ragged one
    V = H.surface(A.ravel(), el.ravel(), np.repeat(d, 144)); return mesh(name, V, grid_faces(n, 144), color, material("hairmesh"), parent, attrs=dict(uv=np.stack([A.ravel() * .8, el.ravel()], 1)))
