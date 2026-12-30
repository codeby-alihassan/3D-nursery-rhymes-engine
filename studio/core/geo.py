"""Mesh building blocks. Every object made here carries a 'Col' colour attribute used by the studio materials."""
import bpy
import numpy as np
from mathutils import Matrix
from .mathx import hex_rgb, unit, mix, apply, pi


def link(obj, parent=None, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def set_matrix(obj, M):
    obj.matrix_basis = Matrix(np.asarray(M).tolist())


def grid_faces(n, m, wrap=True, off=0):
    """Quads of an n x m vertex grid; wrap closes the second direction."""
    i = np.arange(n - 1)[:, None]; mm = m if wrap else m - 1; j = np.arange(mm)[None, :]
    return np.stack([i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j], -1).reshape(-1, 4) + off


def mesh(name, V, F, col="#ffffff", mat=None, parent=None, smooth=True, coll=None, attrs=None):
    """Create a mesh object. F is one (n,k) array or a list of them. col: one colour or one per vertex.
    attrs: extra per-vertex data {name: (n,), (n,2) or (n,3) array} for the shaders."""
    V = np.asarray(V, np.float32); F = [np.asarray(f) for f in (F if isinstance(F, list) else [F]) if len(f)]
    me = bpy.data.meshes.new(name); total = np.concatenate([np.full(len(f), f.shape[1]) for f in F]).astype(np.int32)
    loops = np.concatenate([f.ravel() for f in F]).astype(np.int32)
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(len(loops)); me.loops.foreach_set("vertex_index", loops)
    me.polygons.add(len(total)); me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(total)[:-1]].astype(np.int32)); me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.full(len(total), smooth)); c = hex_rgb(col)
    if c.ndim == 1:
        c = np.tile(c, (len(V), 1))
    a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
    for k, d in (attrs or {}).items():
        d = np.asarray(d, np.float32); t = "FLOAT" if d.ndim == 1 else "FLOAT_VECTOR"
        if d.ndim == 2 and d.shape[1] == 2:
            d = np.concatenate([d, np.zeros((len(d), 1), np.float32)], 1)
        me.attributes.new(k, t, "POINT").data.foreach_set("value" if d.ndim == 1 else "vector", d.ravel())
    if mat is not None:
        me.materials.append(mat)
    me.validate(); return link(bpy.data.objects.new(name, me), parent, coll)


def merge(parts):
    """[(V, F, col)] -> one (V, [F...], per-vertex colours)."""
    Vs, Cs, Fs, o = [], [], {}, 0
    for V, F, c in parts:
        V = np.asarray(V, float); c = hex_rgb(c); Vs.append(V); Cs.append(np.tile(c, (len(V), 1)) if c.ndim == 1 else c)
        for f in (F if isinstance(F, list) else [F]):
            f = np.asarray(f); Fs.setdefault(f.shape[1], []).append(f + o)
        o += len(V)
    return np.concatenate(Vs), [np.concatenate(f) for f in Fs.values()], np.concatenate(Cs)


def merged(name, parts, mat=None, parent=None, **k):
    V, F, c = merge(parts); return mesh(name, V, F, c, mat, parent, **k)


def sphere_geo(n=24, r=1., c=(0, 0, 0), M=None):
    th = np.linspace(0, pi, n // 2 + 1); ph = np.arange(n) * 2 * pi / n
    V = np.stack([np.sin(th)[:, None] * np.cos(ph), np.sin(th)[:, None] * np.sin(ph), np.cos(th)[:, None] * np.ones(n)], -1).reshape(-1, 3) * r + np.asarray(c, float)
    return (V if M is None else apply(M, V)), grid_faces(n // 2 + 1, n)[:, ::-1]


def rings_along(P, R, m=14, up=(1, 0, 0), flat=1.):
    """Tube rings along a path without twisting. R: radius per point, or (n,2) for two radii."""
    P = np.asarray(P, float); n = len(P); R = np.asarray(R, float); R = np.stack([R, R * flat], 1) if R.ndim == 1 else R
    t = unit(np.gradient(P, axis=0)); N = np.zeros((n, 3)); u = np.asarray(up, float); u = u - t[0] * (u @ t[0])
    if np.linalg.norm(u) < 1e-3:
        u = np.cross(t[0], (0, 1, .3))
    N[0] = unit(u)
    for i in range(1, n):
        N[i] = unit(N[i - 1] - t[i] * (N[i - 1] @ t[i]))
    B = np.cross(t, N); a = np.arange(m) * 2 * pi / m
    return (P[:, None] + R[:, 0, None, None] * np.cos(a)[None, :, None] * N[:, None] + R[:, 1, None, None] * np.sin(a)[None, :, None] * B[:, None]).reshape(-1, 3), N, B


def tube_geo(P, R, m=12, up=(1, 0, 0), flat=1.):
    P = np.asarray(P, float); n = len(P); V = np.concatenate([rings_along(P, R, m, up, flat)[0], P[:1], P[-1:]]); j = np.arange(m)
    return V, [grid_faces(n, m), np.concatenate([np.stack([(j + 1) % m, j, np.full(m, n * m)], 1), np.stack([(n - 1) * m + j, (n - 1) * m + (j + 1) % m, np.full(m, n * m + 1)], 1)])]


def cyl_geo(p0, p1, r0, r1=None, m=18, bevel=.02):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); r1 = r0 if r1 is None else r1; L = np.linalg.norm(p1 - p0); d = (p1 - p0) / L
    b = min(bevel, L / 3, r0 / 2, max(r1 / 2, 1e-3))
    return tube_geo([p0, p0 + d * b * .3, p0 + d * b, p1 - d * b, p1 - d * b * .3, p1], np.array([r0 - b, r0 - b * .3, r0, r1, r1 - b * .3, r1 - b]), m, up=(1, .01, .02))


def box_geo(c, size, r=.03, seg=3, M=None):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=tuple(size), verts=bm.verts)
    if r > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=min(r, min(size) * .49), segments=seg, profile=.5, affect="EDGES")
    V = np.array([v.co[:] for v in bm.verts]); bm.verts.index_update(); F = {}
    for f in bm.faces:
        q = [v.index for v in f.verts]
        if len(q) in (3, 4):
            F.setdefault(len(q), []).append(q)
        else:
            F.setdefault(3, []).extend([[q[0], q[i], q[i + 1]] for i in range(1, len(q) - 1)])
    bm.free(); V = V if M is None else apply(M, V)
    return V + np.asarray(c, float), [np.array(f) for f in F.values()]


def subdiv(obj, levels=1):
    m = obj.modifiers.new("Smooth", "SUBSURF"); m.levels = 0; m.render_levels = levels; return obj
