"""Building blocks for sets: ground, plants, buildings, furniture, toys. Everything is generated; nothing is downloaded."""
import bpy
import numpy as np
from ..core.geo import box_geo, cyl_geo, grid_faces, link, merge, mesh, merged, set_matrix, sphere_geo, tube_geo
from ..core.materials import material
from ..core.mathx import Rx, Ry, Rz, S, T, apply, bezier, hex_rgb, mix, pi, smoothstep, unit

LEAF = np.array([(0, 0), (-.5, .38), (.5, .38), (-.36, .74), (.36, .74), (0, 1.)]); LEAF_F = [np.array([[0, 2, 1], [3, 4, 5]]), np.array([[1, 2, 4, 3]])]


def blend(a, b, k):
    """Mix two colour codes and give back a colour code (materials need text)."""
    f = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float); return "#%02x%02x%02x" % tuple(int(round(v)) for v in f(a) * (1 - k) + f(b) * k)


def normals(obj, N):
    """Soft, designed shading: light the leaves as if they were one round shape."""
    obj.data.normals_split_custom_set_from_vertices(np.asarray(N, float).tolist()); return obj


def blob_geo(spheres, k=.06, res=.03, noise=0., seed=0, squash=None):
    """Smoothly joined spheres [(centre, radius or (rx, ry, rz))]. The basis of clouds, stones, animals and soft toys."""
    from skimage.measure import marching_cubes
    C = np.array([s[0] for s in spheres], float); R = np.array([np.ones(3) * s[1] for s in spheres], float); lo, hi = (C - R).min(0) - 2 * res - k * .5, (C + R).max(0) + 2 * res + k * .5; ax = [np.arange(a, b + res, res) for a, b in zip(lo, hi)]; X = np.stack(np.meshgrid(*ax, indexing="ij"), -1); d = None
    for c, r in zip(C, R):
        q = np.linalg.norm((X - c) / r, axis=-1); e = (q - 1) * r.min() if np.ptp(r) < 1e-9 else q * (q - 1) / np.maximum(np.linalg.norm((X - c) / r ** 2, axis=-1), 1e-6); d = e if d is None else (lambda h: d * (1 - h) + e * h - k * h * (1 - h))(np.clip(.5 + .5 * (d - e) / k, 0, 1))
    if noise:
        g = np.random.RandomState(seed).rand(3, 4) * 6; s = sum(np.sin(X @ (g[i, :3] + 2) * (1.5 + i) / 1.2 + g[i, 3]) for i in range(3)); d = d + noise * s
    V, F, _, _ = marching_cubes(d.astype(np.float32), 0, spacing=(res,) * 3); return V + lo, F[:, ::-1]


# ---- instancing
def scatter(name, protos, pts, yaw=None, scale=None, pick=None, tilt=None, wind=0., coll=None):
    """Thousands of copies at almost no memory cost. protos: objects (hidden). wind: sway in radians, animated with the timeline."""
    pts = np.asarray(pts, float); n = len(pts); rot = np.zeros((n, 3)); rot[:, 2] = 0 if yaw is None else yaw
    if tilt is not None:
        rot[:, :2] = tilt
    c = bpy.data.collections.new("P_" + name)
    for i, o in enumerate(protos):
        for q in list(o.users_collection):
            q.objects.unlink(o)
        o.name = f"{name}_{i:02d}"; c.objects.link(o)
    me = bpy.data.meshes.new(name); me.from_pydata(pts.tolist(), [], []); a = me.attributes
    a.new("rot", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", rot.astype(np.float32).ravel()); a.new("scl", "FLOAT", "POINT").data.foreach_set("value", np.broadcast_to(np.asarray(1. if scale is None else scale, np.float32), n).copy()); a.new("pick", "INT", "POINT").data.foreach_set("value", (np.zeros(n) if pick is None else np.asarray(pick)).astype(np.int32))
    o = link(bpy.data.objects.new(name, me), None, coll); g = bpy.data.node_groups.new("scatter", "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); N = lambda k: g.nodes.new(k); L = g.links.new
    gi, go, inst, info = N("NodeGroupInput"), N("NodeGroupOutput"), N("GeometryNodeInstanceOnPoints"), N("GeometryNodeCollectionInfo"); info.inputs[0].default_value = c; info.inputs["Separate Children"].default_value = True; info.inputs["Reset Children"].default_value = True

    def named(k, t):
        q = N("GeometryNodeInputNamedAttribute"); q.data_type = t; q.inputs["Name"].default_value = k; return next(s for s in q.outputs if s.enabled and s.name == "Attribute")
    r = named("rot", "FLOAT_VECTOR")
    if wind:
        t, p, sx, ph, cb, ad = N("GeometryNodeInputSceneTime"), N("GeometryNodeInputPosition"), N("ShaderNodeVectorMath"), N("ShaderNodeVectorMath"), N("ShaderNodeCombineXYZ"), N("ShaderNodeVectorMath"); sx.operation = "DOT_PRODUCT"; sx.inputs[1].default_value = (.9, .55, 0); L(p.outputs[0], sx.inputs[0]); outs = []
        for w, off, amp in ((1.9, 0., wind), (1.4, 1.7, wind * .6)):
            m1, m2, s1, m3 = (N("ShaderNodeMath") for _ in range(4)); m1.operation = "MULTIPLY"; m1.inputs[1].default_value = w; L(t.outputs["Seconds"], m1.inputs[0]); m2.operation = "ADD"; L(m1.outputs[0], m2.inputs[0]); m4 = N("ShaderNodeMath"); m4.operation = "ADD"; m4.inputs[1].default_value = off; L(sx.outputs["Value"], m4.inputs[0]); L(m4.outputs[0], m2.inputs[1]); s1.operation = "SINE"; L(m2.outputs[0], s1.inputs[0]); m3.operation = "MULTIPLY"; m3.inputs[1].default_value = amp; L(s1.outputs[0], m3.inputs[0]); outs.append(m3.outputs[0])
        L(outs[0], cb.inputs[0]); L(outs[1], cb.inputs[1]); ad.operation = "ADD"; L(r, ad.inputs[0]); L(cb.outputs[0], ad.inputs[1]); r = ad.outputs[0]
    e = N("FunctionNodeEulerToRotation"); L(r, e.inputs[0]); L(gi.outputs[0], inst.inputs["Points"]); L(info.outputs[0], inst.inputs["Instance"]); inst.inputs["Pick Instance"].default_value = True; L(named("pick", "INT"), inst.inputs["Instance Index"]); L(e.outputs[0], inst.inputs["Rotation"]); L(named("scl", "FLOAT"), inst.inputs["Scale"]); L(inst.outputs[0], go.inputs[0])
    md = o.modifiers.new("Scatter", "NODES"); md.node_group = g; return o


def spread(rg, n, box, keep=None, gap=0.):
    """Random places in box=(x0, x1, y0, y1); keep(x, y) -> bool array; gap: smallest distance between places."""
    P = np.stack([rg.uniform(box[0], box[1], n), rg.uniform(box[2], box[3], n)], 1); P = P[keep(P[:, 0], P[:, 1])] if keep else P
    if gap:
        from scipy.spatial import cKDTree
        ok = np.ones(len(P), bool)
        for i, j in sorted(cKDTree(P).query_pairs(gap)):
            if ok[i] and ok[j]:
                ok[j] = False
        P = P[ok]
    return P


# ---- plants
def tuft(seed=0, h=.16, blades=11, cols=("#3f8f22", "#8fd23c"), width=.011, spread_=.05):
    rg = np.random.RandomState(seed); V, F, C, N = [], [], [], []; a, b = hex_rgb(cols[0]), hex_rgb(cols[1])
    for k in range(blades):
        an, L, bend = rg.rand() * 2 * pi, h * rg.uniform(.6, 1.15), rg.uniform(.15, .75); d = np.array([np.cos(an), np.sin(an), 0]); s = np.array([-d[1], d[0], 0]); o = np.r_[rg.normal(0, spread_, 2), 0]; o0 = len(V) * 7; t = np.array([0, .4, .75, 1.]); P = o + d * (bend * L * t ** 2)[:, None] + np.array([0, 0, 1.]) * (L * (t - .18 * bend * t ** 2))[:, None]; w = width * np.array([1, .85, .5]); q = np.concatenate([np.stack([P[i] - s * w[i], P[i] + s * w[i]]) for i in range(3)] + [P[3:]]); V.append(q); F.append((np.array([[0, 1, 3, 2], [2, 3, 5, 4]]) + o0, np.array([[4, 5, 6]]) + o0)); C.append(mix(a, b, np.r_[0, 0, .45, .45, .8, .8, 1][:, None])); N.append(unit(np.tile([0, -.25, 1.], (7, 1)) + .15 * d))
    o = mesh("tuft", np.concatenate(V), [np.concatenate([f[0] for f in F]), np.concatenate([f[1] for f in F])], np.concatenate(C), material("grass")); return normals(o, np.concatenate(N))


def leaves_on(spheres, n, size, cols, rg, droop=.3):
    """Leaf cards covering a cluster of spheres, shaded as one soft mass."""
    C = np.array([s[0] for s in spheres], float); R = np.array([s[1] for s in spheres], float); w = R ** 2 / (R ** 2).sum(); k = rg.choice(len(R), n * 2, p=w); d = unit(rg.normal(size=(n * 2, 3))); p = C[k] + d * R[k][:, None] * rg.uniform(.9, 1.06, (n * 2, 1)); ins = (np.linalg.norm(p[:, None] - C[None], axis=2) < R[None] * .93).sum(1) - 0; ok = np.flatnonzero(ins == 0)[:n]; p, d = p[ok], d[ok]; n = len(p); mid = C.mean(0); nn = unit(d + .8 * unit(p - mid)); u = unit(np.cross(nn, unit(rg.normal(size=(n, 3)))) + np.array([0, 0, -droop])); s = unit(np.cross(u, nn)); L = size * rg.uniform(.7, 1.25, n)
    lift = np.array([0, .10, .10, .05, .05, -.12]); V = p[:, None] + (s[:, None] * LEAF[None, :, :1] * .8 + u[:, None] * (LEAF[None, :, 1:] - .5)) * L[:, None, None] + nn[:, None] * lift[None, :, None] * L[:, None, None]; o = np.arange(n)[:, None, None] * 6; F = [(LEAF_F[0][None] + o).reshape(-1, 3), (LEAF_F[1][None] + o).reshape(-1, 4)]; hgt = np.clip((p[:, 2] - p[:, 2].min()) / (np.ptp(p[:, 2]) + 1e-6), 0, 1); c = mix(hex_rgb(cols[0]), hex_rgb(cols[1]), np.clip(.15 + .75 * hgt + rg.normal(0, .14, n), 0, 1)[:, None]); return V.reshape(-1, 3), F, np.repeat(c, 6, 0), np.repeat(nn, 6, 0)


def foliage(name, spheres, trunk=(), n=1100, size=.17, cols=("#2f7d24", "#8ccf3c"), seed=0, extra=()):
    rg = np.random.RandomState(seed); V, F, C, N = leaves_on(spheres, n, size, cols, rg); core = [(*sphere_geo(14, r * .93, c), mix(hex_rgb(cols[0]), 0, .35)) for c, r in spheres]; o = mesh(name, V, F, C, material("leaf")); normals(o, N)
    k = merged(name + "_core", core, material("leaf")); objs = [o, k]
    if len(trunk):
        objs.append(merged(name + "_wood", trunk, material("wood")))
    if len(extra):
        objs.append(merged(name + "_fruit", extra, material("plastic")))
    bpy.ops.object.select_all(action="DESELECT")
    for q in objs:
        q.select_set(True)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); return o


def tree(seed=0, h=3.2, kind="round", cols=("#2f7d24", "#8ccf3c"), fruit=None, detail=1.):
    rg = np.random.RandomState(seed); w = "#8a5a35"; P = bezier((0, 0, 0), (rg.normal(0, .1), rg.normal(0, .1), h * .3), (rg.normal(0, .08), 0, h * .62), n=8); trunk = [(*tube_geo(P, np.linspace(.17, .09, 8) * h / 3.2 * np.r_[1.45, 1.1, np.ones(6)], 10), w)]
    if kind == "round":
        s = [((0, 0, h * .72), h * .25)] + [((np.cos(a) * h * .17, np.sin(a) * h * .17, h * (.62 + .05 * rg.rand())), h * .185 * rg.uniform(.85, 1.1)) for a in np.arange(5) * 2 * pi / 5 + rg.rand()] + [((h * .05, 0, h * .88), h * .165)]
    elif kind == "tall":
        s = [((0, 0, h * (.36 + .16 * i)), h * r) for i, r in enumerate((.145, .165, .135, .095))]
    else:                                             # cloud-shaped crown
        s = [((x * h, 0, z * h), r * h) for x, z, r in ((-.2, .66, .16), (.18, .64, .17), (0, .78, .2), (-.08, .6, .15), (.1, .86, .13))]
    ex = []
    if fruit:
        for _ in range(16):
            c, r = s[rg.randint(len(s))]; d = unit(rg.normal(size=3) - np.array([0, .7, 0])); ex.append((*sphere_geo(10, .055, np.array(c) + d * r * 1.03), fruit))
    return foliage("tree", s, trunk, int(1300 * detail), .062 * h * (1.15 if detail < 1 else 1.), cols, seed, ex)


def bush(seed=0, r=.42, cols=("#2f7d24", "#7cc437"), berries=None):
    rg = np.random.RandomState(seed); s = [((x * r, y * r, .62 * r * q), r * q) for x, y, q in ((0, 0, .85), (-.75, .1, .62), (.72, -.05, .66), (.2, .4, .6))]; ex = [(*sphere_geo(8, .028, np.array(s[k % 4][0]) + unit(rg.normal(size=3) + (0, -.5, .5)) * s[k % 4][1] * 1.03), berries) for k in range(14)] if berries else []; return foliage("bush", s, (), 620, .13 * r / .42, cols, seed, ex)


def flower(kind="daisy", col="#ffffff", h=.24, seed=0):
    rg = np.random.RandomState(seed); P = bezier((0, 0, 0), (rg.normal(0, .02), 0, h * .5), (rg.normal(0, .03), rg.normal(0, .02), h), n=6); parts = [(*tube_geo(P, .006 + 0 * P[:, 0], 6), "#4f9a2c")]; top = P[-1]
    for s in (-1, 1):
        V = np.concatenate([np.stack([LEAF[:, 0] * .035, LEAF[:, 1] * .10, .03 * np.sin(LEAF[:, 1] * 3)], 1)]); parts.append((apply(T(*P[2]) @ Rz(s * 1.3 + rg.rand()) @ Rx(.7), V), LEAF_F, "#58a832"))
    if kind == "tulip":
        for k in range(6):
            g = sphere_geo(10); V = g[0] * (.026, .012, .045) + (0, .018, .04); parts.append((apply(T(*top) @ Rz(k * pi / 3) @ Rx(-.12), V), g[1], col))
    else:
        n = 9 if kind == "daisy" else 14; L = .052 if kind == "daisy" else .085
        for k in range(n):
            g = sphere_geo(8); parts.append((apply(T(*top) @ Rx(.35) @ Rz(k * 2 * pi / n) @ Rx(.18), g[0] * (.016 * (1.2 if kind != "daisy" else 1), L * .55, .006) + (0, L * .62, 0)), g[1], col))
        g = sphere_geo(12); parts.append((apply(T(*top) @ Rx(.35), g[0] * ((.022, .022, .014) if kind == "daisy" else (.045, .045, .02))), g[1], "#ffc21f" if kind == "daisy" else "#6b3b18"))
    return merged("flower", parts, material("leaf"))


def rock(seed=0, r=.2, col="#a9a49b"):
    rg = np.random.RandomState(seed); V, F = blob_geo([((0, 0, .3 * r), (r, r * .8, r * .62)), ((r * .5, r * .2, .2 * r), r * .5)], .1 * r / .2, r / 9, noise=.02 * r / .2, seed=seed); return mesh("rock", V, F, col, material("matte"))


def cloud(seed=0, w=3.):
    rg = np.random.RandomState(seed); n = 6; s = [((w * (i / (n - 1) - .5) * .8, rg.normal(0, .08) * w, w * .10 * np.sin(pi * i / (n - 1)) + rg.normal(0, .02) * w), w * (.12 + .10 * np.sin(pi * i / (n - 1)) * rg.uniform(.8, 1.2))) for i in range(n)]; V, F = blob_geo(s, w * .07, w / 42); V[:, 2] = np.maximum(V[:, 2], -w * .09 + .25 * (V[:, 2] + w * .09)); return mesh("cloud", V, F, "#ffffff", material("cloud"))


# ---- ground
def terrain(height, box, step=.5, col="#79bf3a", far="#a5d66a", mat=None, paint=None):
    """height(x, y) -> z. paint(x, y, colours) may recolour vertices (paths, sand)."""
    x, y = np.arange(box[0], box[1] + step, step), np.arange(box[2], box[3] + step, step); X, Y = np.meshgrid(x, y); X, Y = X.ravel(), Y.ravel(); Z = height(X, Y); C = mix(hex_rgb(col), hex_rgb(far), smoothstep(8, 55, Y)[:, None]); C = paint(X, Y, C) if paint else C; return mesh("Ground", np.stack([X, Y, Z], 1), grid_faces(len(y), len(x), wrap=False)[:, ::-1], C, mat or material("ground"))


def ribbon(P, w, col, height=None, z=.012, mat=None, edge=0., seed=0):
    """A path or road laid on the ground along points P."""
    P = np.asarray(P, float); d = unit(np.gradient(P, axis=0)); s = np.stack([-d[:, 1], d[:, 0]], 1); rg = np.random.RandomState(seed); m = 9; u = np.linspace(-1, 1, m); jit = np.convolve(rg.normal(0, 1, len(P) + 8), np.hanning(9) / 4, "valid") * edge; Q = P[:, None] + s[:, None] * (u[None, :, None] * (w / 2 + jit[:, None, None])); X, Y = Q[..., 0].ravel(), Q[..., 1].ravel(); Z = (height(X, Y) if height else 0 * X) + z - .02 * (np.tile(np.abs(u), len(P)) > .99); return mesh("Path", np.stack([X, Y, Z], 1), grid_faces(len(P), m, wrap=False)[:, ::-1], col, mat or material("ground", dark="#b8935c", amount=.5, scale=2.))


# ---- buildings and props. Each returns one or more objects under an empty that can be placed with place().
def group(name, objs, at=(0, 0, 0), yaw=0., scale=1.):
    e = link(bpy.data.objects.new(name, None))
    for o in objs:
        o.parent = e
    set_matrix(e, T(*at) @ Rz(np.radians(yaw)) @ S(scale)); return e


place = lambda o, at, yaw=0., scale=1., tilt=0.: (set_matrix(o, T(*at) @ Rz(np.radians(yaw)) @ Rx(np.radians(tilt)) @ S(scale)), o)[1]


def fence(P, h=.78, col="#ffffff", gap=.30, height=None):
    P = np.asarray(P, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.arange(0, L[-1], gap); q = np.stack([np.interp(t, L, P[:, i]) for i in (0, 1)], 1); z = height(q[:, 0], q[:, 1]) if height else 0 * t; parts = []; rg = np.random.RandomState(1)
    for i in range(len(t)):
        d = unit(q[min(i + 1, len(t) - 1)] - q[max(i - 1, 0)]); a = np.arctan2(d[1], d[0]); M = T(*q[i], z[i]) @ Rz(a) @ Ry(rg.normal(0, .012)); hh = h * rg.uniform(.97, 1.03); V, F = box_geo((0, 0, hh / 2), (.10, .026, hh), .012, 2); V[:, 2] += np.where(V[:, 2] > hh * .8, .065 * (1 - np.abs(V[:, 0]) / .05), 0); parts.append((apply(M, V), F, col))
        if i:
            for k in (.32, .68):
                p0, p1 = np.r_[q[i - 1], z[i - 1] + h * k], np.r_[q[i], z[i] + h * k]; n = np.r_[-d[1], d[0], 0] * .03; V, F = tube_geo([p0 + n, p1 + n], [.030, .030], 6); parts.append((V, F, col))
    return merged("fence", parts, material("paint"))


def barn(w=5.2, d=5.5, h=3., col="#d8322a", trim="#fff8ee", roof="#6d7d8f"):
    """Classic hip-roof barn, front towards -Y."""
    prof = np.array([(-w / 2, h), (-w * .37, h + w * .235), (0, h + w * .40), (w * .37, h + w * .235), (w / 2, h)]); V = np.array([(-w / 2, 0, 0), (w / 2, 0, 0)] + [(x, 0, z) for x, z in prof[::-1]]); n = len(V); B = V + (0, d, 0); body = mesh("wall", np.concatenate([V, B]), [np.array([[0, 1, 2, 6], [n, n + 6, n + 2, n + 1]]), np.array([[2, 3, 6], [3, 5, 6], [3, 4, 5], [n + 2, n + 6, n + 3], [n + 3, n + 6, n + 5], [n + 3, n + 5, n + 4]]), np.array([[0, 6, n + 6, n], [1, n + 1, n + 2, 2]])], col, material("planks", width=.21), smooth=False); parts = []; rf = []
    for a, b in zip(prof[:-1], prof[1:]):
        dd = unit(b - a); nn = np.array([-dd[1], dd[0]]); a2, b2 = a - dd * (.22 if a[1] == h else .02), b + dd * (.22 if b[1] == h else .02); V = np.array([(q[0] + nn[0] * k, y, q[1] + nn[1] * k) for k in (.02, .14) for y in (-.35, d + .35) for q in (a2, b2)]); rf.append((V, np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]), roof))
        L = np.linalg.norm(b2 - a2); an = np.arctan2(dd[1], dd[0]); c = (a2 + b2) / 2 + nn * .08; bv, bf = box_geo((0, 0, 0), (L, .07, .20), .02, 2); parts.append((apply(T(c[0], -.36, c[1]) @ Ry(-an), bv), bf, trim))
    bx = lambda c, s, r=.015, M=None: parts.append((*box_geo(c, s, r, 2, M), trim)); dw, dh = w * .40, h * .82
    for x in (-w / 2, w / 2):
        bx((x, -.03, h / 2), (.16, .10, h))
    bx((0, -.05, dh + .09), (dw + .34, .09, .17))
    for s in (-1, 1):
        cx = s * dw / 4; bx((s * (dw / 2 + .08), -.05, dh / 2), (.16, .09, dh)); L = np.hypot(dw / 2 - .1, dh - .2); an = np.arctan2(dh - .2, dw / 2 - .1)
        for z in (.08, dh - .08):
            bx((cx, -.075, z), (dw / 2 - .04, .05, .13))
        for x in (cx - dw / 4 + .08, cx + dw / 4 - .08):
            bx((x, -.075, dh / 2), (.12, .05, dh - .04))
        for q in (-1, 1):
            V, F = box_geo((0, 0, 0), (L, .035, .10), .01, 2); parts.append((apply(T(cx, -.07, dh / 2) @ Ry(q * an), V), F, trim))
    z0 = h + w * .13; hy = w * .10; hole = mesh("loft", *box_geo((0, -.02, z0), (hy * 2, .05, hy * 2), .01, 1), "#3a2015", material("matte"))
    for s in (-1, 1):
        bx((s * hy, -.05, z0), (.11, .08, hy * 2 + .11)); bx((0, -.05, z0 + s * hy), (hy * 2 + .11, .08, .11))
    bx((0, -.055, z0), (.06, .06, hy * 2)); bx((0, -.055, z0), (hy * 2, .06, .06)); door = mesh("doors", *box_geo((0, -.03, dh / 2), (dw, .05, dh), .01, 1), mix(hex_rgb(col), 0, .14), material("planks", width=.17)); return group("Barn", [body, merged("trim", parts, material("paint")), merged("roof", rf, material("planks", width=.32, axis=1), smooth=False), hole, door])


def silo(h=5., r=.85, col="#e9edf0", top="#d8322a"):
    p = [(*tube_geo([(0, 0, 0), (0, 0, h)], [r, r], 36), col)] + [(*tube_geo([(0, 0, z), (0, 0, z + .06)], [r * 1.025] * 2, 36), "#b9c3ca") for z in np.arange(.5, h, .75)]; V, F = sphere_geo(36, r * 1.05); p.append((np.maximum(V, (-9, -9, 0)) + (0, 0, h), F, top)); return group("Silo", [merged("silo", p, material("paint"))])


def windmill(h=4.4):
    p = [(*tube_geo([(x * .55, y * .55, 0), (x * .12, y * .12, h)], [.05, .04], 8), "#c9b48f") for x in (-1, 1) for y in (-1, 1)]
    for z in np.linspace(.8, h - .6, 4):
        r = .55 - .43 * z / h; p += [(*tube_geo([(a[0] * r, a[1] * r, z), (b[0] * r, b[1] * r, z)], [.025] * 2, 6), "#c9b48f") for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)))]
    tower = merged("tower", p, material("wood")); q = [(*sphere_geo(16, .13), "#d8322a")]
    for k in range(10):
        V, F = box_geo((0, 0, .62), (.22, .02, .85), .01, 2); V = apply(Rz(0), V); q.append((apply(Ry(k * pi / 5), apply(Rz(.35), V)), F, "#ffffff" if k % 2 else "#ff5a4e"))
    fan = merged("fan", q, material("paint")); fan.location = (0, -.28, h + .05); g = group("Windmill", [tower, fan]); fan["spin"] = 1.; return g


def hay(kind="round", s=1.):
    if kind == "round":
        P = [(*tube_geo([(-.45, 0, .5), (-.43, 0, .5), (.43, 0, .5), (.45, 0, .5)], [.46, .5, .5, .46], 40, up=(0, 0, 1)), "#e8bd4c")] + [(*tube_geo([(sx * .455 + 0 * a, np.cos(a) * a * .022, .5 + np.sin(a) * a * .022) for a in np.linspace(1, 19, 90)], np.full(90, .014), 5), "#c9962f") for sx in (-1, 1)] if False else [(*tube_geo([(-.45, 0, .5), (-.43, 0, .5), (.43, 0, .5), (.45, 0, .5)], [.46, .5, .5, .46], 40, up=(0, 0, 1)), "#e8bd4c")]
        for sx in (-1, 1):
            a = np.linspace(1, 20, 110); P.append((*tube_geo(np.stack([sx * .455 + 0 * a, np.cos(a) * a * .022, .5 + np.sin(a) * a * .022], 1), np.full(110, .014), 5), "#c08a28"))
    else:
        P = [(*box_geo((0, 0, .21), (.9, .46, .42), .05, 3), "#e8bd4c")] + [(*box_geo((x, 0, .21), (.03, .475, .435), .012, 2), "#c65b3a") for x in (-.24, .24)]
    rg = np.random.RandomState(4)
    for _ in range(90):
        a = rg.uniform(0, 2 * pi); p = np.array([rg.uniform(-.44, .44), .49 * np.cos(a), .5 + .49 * np.sin(a)]) if kind == "round" else np.array([rg.uniform(-.44, .44), rg.choice([-.23, .23]), rg.uniform(.04, .42)]); d = unit(rg.normal(size=3)) * rg.uniform(.04, .10); P.append((*tube_geo([p - d * .3, p + d], [.004, .002], 4), rg.choice(["#f7dc7f", "#d9a63a"])))
    o = merged("hay", P, material("matte")); o.scale = (s,) * 3; return o


def pumpkin(r=.22):
    n = 40; th = np.linspace(.02, pi - .02, 18); ph = np.arange(n) * 2 * pi / n; k = 1 - .10 * np.abs(np.cos(ph * 5)) ** .6; V = np.stack([np.sin(th)[:, None] * np.cos(ph) * k, np.sin(th)[:, None] * np.sin(ph) * k, .74 * np.cos(th)[:, None] * (1 - .25 * np.exp(-(np.sin(th)[:, None] / .3) ** 2)) * np.ones(n)], -1).reshape(-1, 3) * r; return merged("pumpkin", [(V + (0, 0, r * .7), grid_faces(18, n)[:, ::-1], "#ff8a1f"), (*tube_geo(bezier((0, 0, r * 1.2), (0, 0, r * 1.6), (r * .3, 0, r * 1.75), n=6), np.linspace(.035, .02, 6) * r / .22, 8), "#5c8a2c")], material("plastic"))


def sun_face(r=1.5):
    """A smiling sun with rotating rays. Returns (group, parts) so shots can animate rays, eyes and mouth."""
    ball = mesh("SunBall", *sphere_geo(48, r), "#ffc928", material("glow", power=.55)); q = []
    for k in range(16):
        a = k * pi / 8; V, F = blob_geo([((0, 0, r * 1.20), (r * .13, r * .07, r * (.20 if k % 2 else .30)))], .02 * r, r * .035); q.append((apply(Ry(a), V), F, "#ffae1c" if k % 2 else "#ffd84a"))
    rays = merged("SunRays", q, material("glow", power=.7)); f = []
    for s in (-1, 1):
        f.append((sphere_geo(24)[0] * (r * .11, r * .05, r * .17) + (s * r * .30, -r * .93, r * .16), sphere_geo(24)[1], "#3a1c10")); f.append((*sphere_geo(12, r * .045, (s * r * .30 - r * .035, -r * .985, r * .235)), "#ffffff")); f.append((sphere_geo(20)[0] * (r * .17, r * .03, r * .10) + (s * r * .56, -r * .80, -r * .12), sphere_geo(20)[1], "#ff8a5c"))
    face = merged("SunFace", f, material("plastic")); a = np.linspace(-1, 1, 21); P = np.stack([a * r * .30, -r * (.955 - .06 * a ** 2), -r * .22 + r * .14 * a ** 2], 1); mouth = mesh("SunMouth", *tube_geo(P, r * .032 * np.sqrt(np.clip(1.05 - a ** 2, .02, 1)) + r * .012, 10), "#8c2f1c", material("plastic")); return group("Sun", [ball, rays, face, mouth]), dict(ball=ball, rays=rays, face=face, mouth=mouth)


# ---- interiors, playground, street
def wall_geo(w, h, holes=()):
    """Flat wall in the XZ plane with rectangular openings [(x0, x1, z0, z1)]."""
    xs = sorted({-w / 2, w / 2, *[q for a in holes for q in a[:2]]}); zs = sorted({0, h, *[q for a in holes for q in a[2:]]}); V, F = [], []
    for x0, x1 in zip(xs, xs[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            c = ((x0 + x1) / 2, (z0 + z1) / 2)
            if any(a[0] < c[0] < a[1] and a[2] < c[1] < a[3] for a in holes):
                continue
            o = len(V); V += [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)]; F.append([o, o + 1, o + 2, o + 3])
    return np.array(V, float), np.array(F)


def room(w=7., d=5.5, h=3.2, wall="#bfe3f5", accent="#ffffff", floor="#d9a066", motif="stars", window=True, second=None):
    """Floor, back wall and side walls (open towards the camera)."""
    hole = [(-w * .17, w * .17, 1.05, 2.45)] if window else []; objs = [mesh("Floor", *box_geo((0, d / 2 - 2.2, -.05), (w + .4, d + 6, .1), .001, 1), floor, material("planks", width=.22, axis=0))]
    for V_, M, W in ((wall_geo(w, h, hole), T(0, d - .001, 0), w), (wall_geo(d + 4, h), T(-w / 2, d / 2 - 2, 0) @ Rz(pi / 2), d + 4), (wall_geo(d + 4, h), T(w / 2, d / 2 - 2, 0) @ Rz(-pi / 2), d + 4)):
        objs.append(mesh("Wall", apply(M, V_[0]), V_[1], wall, material("pattern", motif=motif, second=second or accent, size=.62, dot=.10), smooth=False, attrs=dict(uv=V_[0][:, [0, 2]])))
    p = [(*box_geo((0, d - .02, .09), (w, .05, .18), .012, 2), accent)] + [(*box_geo((s * (w / 2 - .02), d / 2 - 2, .09), (.05, d + 4, .18), .012, 2), accent) for s in (-1, 1)]
    if window:
        x0, x1, z0, z1 = hole[0]; cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        for c, s in (((x0, d - .02, cz), (.12, .16, z1 - z0 + .12)), ((x1, d - .02, cz), (.12, .16, z1 - z0 + .12)), ((cx, d - .02, z0), (x1 - x0 + .3, .26, .10)), ((cx, d - .02, z1), (x1 - x0 + .12, .16, .12)), ((cx, d + .02, cz), (.05, .05, z1 - z0)), ((cx, d + .02, cz), (x1 - x0, .05, .05))):
            p.append((*box_geo(c, s, .015, 2), accent))
    objs.append(merged("Trim", p, material("paint"))); top = mesh("Ceiling", *box_geo((0, d / 2 - 2, h + .05), (w + .2, d + 4, .1), .001, 1), "#ffffff", material("matte"), smooth=False); molding = merged("Molding", [(*box_geo((0, d - .06, h - .06), (w, .12, .12), .03, 3), accent)] + [(*box_geo((s * (w / 2 - .06), d / 2 - 2, h - .06), (.12, d + 4, .12), .03, 3), accent) for s in (-1, 1)], material("paint"))
    for o in (top, molding):                               # seen by the camera only, so daylight still fills the open set
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
    return [*objs, top, molding]


def curtains(w=2.4, z=2.62, h=1.75, y=0., col="#ffd257"):
    p = [(*tube_geo([(-w * .72, y - .20, z), (w * .72, y - .20, z)], [.025] * 2, 10), "#c98a45")]
    for s in (-1, 1):
        u = np.linspace(0, 1, 60); t = np.linspace(0, 1, 14); W = w * .30; X = s * (w * .40 + u[None] * W * (1 - .45 * np.exp(-((t[:, None] - .62) / .2) ** 2))); Y = y - .20 - .04 * np.sin(u * 2 * pi * 6)[None] * (1 - .3 * t[:, None]); Z = z - t[:, None] * h + 0 * X; V = np.stack([X, Y, Z], -1).reshape(-1, 3); p.append((V, grid_faces(14, 60, wrap=False), col))
    return merged("curtains", p, material("cloth"))


def bed(col="#5aa9ee", wood="#e8b06a", w=1.25, L=2.1):
    p = [(*box_geo((0, 0, .26), (w, L, .16), .04, 3), wood)] + [(*box_geo((0, y, h / 2), (w + .1, .08, h), .05, 4), wood) for y, h in ((L / 2, 1.05), (-L / 2, .62))] + [(*box_geo((x * w * .46, y * L * .47, .10), (.09, .09, .2), .02, 2), wood) for x in (-1, 1) for y in (-1, 1)]; V, F = box_geo((0, -.02, .43), (w * .97, L * .96, .24), .09, 5); s, g = box_geo((0, L * .33, .60), (w * .7, .40, .18), .085, 5); q, k = box_geo((0, -.22, .50), (w * 1.03, L * .72, .24), .10, 6); q[:, 2] += .012 * np.sin(q[:, 0] * 14) * np.sin(q[:, 1] * 9); return group("Bed", [merged("frame", p, material("wood")), merged("soft", [(V, F, "#ffffff"), (s, g, "#fff3c9"), (q, k, col)], material("cloth"))])


def table(w=1.3, d=.8, h=.55, col="#ffffff", leg="#e8b06a"): return merged("table", [(*box_geo((0, 0, h), (w, d, .06), .03, 4), col)] + [(*tube_geo([(x * (w / 2 - .1), y * (d / 2 - .1), 0), (x * (w / 2 - .14), y * (d / 2 - .14), h)], [.03, .04], 12), leg) for x in (-1, 1) for y in (-1, 1)], material("paint"))
def chair(col="#ff7a59", h=.34): return merged("chair", [(*box_geo((0, 0, h), (.40, .38, .05), .025, 3), col), (*box_geo((0, .18, h + .30), (.38, .04, .26), .02, 3), col)] + [(*tube_geo([(x * .16, y * .15, 0), (x * .15, y * .14, h + (.34 if y > 0 else 0))], [.020, .020], 10), "#d9dee3") for x in (-1, 1) for y in (-1, 1)], material("paint"))
def rug(r=1.4, cols=("#ff8fa3", "#ffffff", "#ffd257", "#6cc6f0")): return merged("rug", [(np.stack([np.r_[np.cos(a) * q, 0], np.r_[np.sin(a) * q, 0], np.full(65, .008 + .004 * i)], 1), np.stack([np.arange(64), (np.arange(64) + 1) % 64, np.full(64, 64)], 1), cols[i % len(cols)]) for i, q in enumerate(np.linspace(r, r * .22, 5)) for a in [np.arange(64) * 2 * pi / 64]], material("rug"))


def shelf(w=1.6, h=1.5, seed=0, col="#ffffff"):
    rg = np.random.RandomState(seed); p = [(*box_geo((s * w / 2, 0, h / 2), (.05, .32, h), .012, 2), col) for s in (-1, 1)] + [(*box_geo((0, 0, z), (w, .32, .045), .012, 2), col) for z in (.05, h * .36, h * .68, h - .02)]; C = ["#ff6b5e", "#ffc53d", "#4fb7f0", "#66c454", "#b07ff0", "#ff9ecb"]
    for z in (.075, h * .36 + .025, h * .68 + .025):
        x = -w / 2 + .08
        while x < w / 2 - .14:
            if rg.rand() < .72:
                t, hh = rg.uniform(.035, .07), rg.uniform(.22, .33); p.append((*box_geo((x + t / 2, 0, z + hh / 2), (t, .20, hh), .006, 1), C[rg.randint(6)])); x += t + .006
            else:
                r = rg.uniform(.07, .10); p.append((*sphere_geo(16, r, (x + r, -.02, z + r)), C[rg.randint(6)])); x += 2 * r + .03
    return merged("shelf", p, material("paint"))


def blocks(seed=0, n=7, s=.16):
    rg = np.random.RandomState(seed); C = ["#ff6b5e", "#ffc53d", "#4fb7f0", "#66c454", "#b07ff0"]; p = []; pos = [(0, 0, 0), (1.05, .1, 0), (2.1, 0, 0), (.5, .05, 1), (1.6, .05, 1), (1.05, .02, 2), (-1.4, -.6, 0), (3.4, -.5, 0)][:n]
    for i, (x, y, z) in enumerate(pos):
        p.append((*box_geo((0, 0, 0), (s, s, s), .018, 3, T(x * s * 1.02, y * s, (z + .5) * s) @ Rz(rg.normal(0, .12) if z else rg.normal(0, .3))), C[i % 5]))
    return merged("blocks", p, material("plastic"))


def ball(r=.16, cols=("#ff5a4e", "#ffffff", "#3f8fe8", "#ffffff", "#ffc53d", "#ffffff")):
    V, F = sphere_geo(48, r); a = (np.arctan2(V[:, 1], V[:, 0]) % (2 * pi)) / (2 * pi) * len(cols); C = np.array([hex_rgb(c) for c in cols])[a.astype(int) % len(cols)]; C[np.abs(V[:, 2]) > r * .955] = hex_rgb(cols[0]); return mesh("ball", V, F, C, material("gloss"))


def drum(r=.2, h=.24): return merged("drum", [(*cyl_geo((0, 0, 0), (0, 0, h), r, m=36, bevel=.008), "#e8403a"), (*cyl_geo((0, 0, h - .03), (0, 0, h + .012), r * 1.05, m=36, bevel=.008), "#ffd257"), (*cyl_geo((0, 0, -.005), (0, 0, .035), r * 1.05, m=36, bevel=.008), "#ffd257"), (*cyl_geo((0, 0, h + .005), (0, 0, h + .02), r * .96, m=36, bevel=.004), "#fffaf0")] + [(*tube_geo([(np.cos(a) * r * 1.02, np.sin(a) * r * 1.02, .035), (np.cos(a + pi / 10) * r * 1.02, np.sin(a + pi / 10) * r * 1.02, h - .03)], [.006] * 2, 6), "#ffffff") for a in np.arange(0, 2 * pi, pi / 5)], material("gloss"))
def bucket(col="#4fb7f0", r=.13, h=.22): t = np.linspace(0, pi, 18); return merged("bucket", [(*tube_geo([(0, 0, 0), (0, 0, .01), (0, 0, h), (0, 0, h), (0, 0, .02)], [r * .72, r * .76, r, r * .93, r * .70], 32), col), (*tube_geo(np.stack([np.cos(t) * r * 1.02, 0 * t, h - .01 + np.sin(t) * r * .9], 1), np.full(18, .007), 8), "#e6e9ec")], material("metal" if col == "#c8ced4" else "plastic"))


def swing(col="#ff6b5e"):
    p = [(*tube_geo([(sx * 1.5, sy * .75, 0), (sx * 1.2, 0, 2.3)], [.05, .05], 14), col) for sx in (-1, 1) for sy in (-1, 1)] + [(*tube_geo([(-1.35, 0, 2.3), (1.35, 0, 2.3)], [.055] * 2, 14), "#ffd257")]; fr = merged("swingframe", p, material("gloss")); seats = []
    for x in (-.55, .55):
        s = merged("seat", [(*box_geo((0, 0, -1.72), (.44, .2, .04), .015, 3), "#3f8fe8")] + [(*tube_geo([(q * .19, 0, 0), (q * .19, 0, -1.72)], [.010] * 2, 6), "#c8ced4") for q in (-1, 1)], material("plastic")); s.location = (x, 0, 2.26); s["swing"] = 1.; seats.append(s)
    return group("Swing", [fr, *seats])


def slide():
    t = np.linspace(0, 1, 26); P = np.stack([0 * t, -2.1 * t, 1.55 * (1 - t) ** 1.25 + .16], 1); u = np.linspace(-1, 1, 11); V = np.concatenate([np.stack([u * .30, np.full(11, p[1]), p[2] + .16 * np.abs(u) ** 5], 1) for p in P]); W = V - (0, 0, .035); p = [(np.concatenate([V, W]), [grid_faces(26, 11, wrap=False)[:, ::-1], grid_faces(26, 11, wrap=False, off=len(V))], "#ffc53d")]
    p += [(*tube_geo([(s * .32, .55, 0), (s * .32, .06, 1.7), (s * .32, .06, 2.15)], [.035] * 3, 10), "#3f8fe8") for s in (-1, 1)] + [(*tube_geo([(s * .32, .62, 0), (s * .32, .62, 2.15)], [.035] * 2, 10), "#3f8fe8") for s in (-1, 1)] + [(*tube_geo([(-.32, .62, z), (.32, .62, z)], [.025] * 2, 8), "#ff6b5e") for z in np.arange(.3, 1.7, .28)] + [(*box_geo((0, .34, 1.70), (.7, .62, .05), .02, 2), "#ff6b5e")]; return group("Slide", [merged("slide", p, material("gloss"))])


def seesaw(): return group("Seesaw", [merged("base", [(*tube_geo([(-.18, 0, 0), (0, 0, .42), (.18, 0, 0)], [.05] * 3, 10), "#3f8fe8"), (*tube_geo([(0, -.2, .42), (0, .2, .42)], [.04] * 2, 10), "#3f8fe8")], material("gloss")), merged("plank", [(*box_geo((0, 0, .46), (2.6, .24, .06), .025, 3), "#ff6b5e")] + [(*tube_geo([(s * .95, -.12, .48), (s * .95, -.12, .72), (s * .95, .12, .72), (s * .95, .12, .48)], [.018] * 4, 8), "#ffd257") for s in (-1, 1)], material("gloss"))])
def sandbox(r=1.1): return group("Sandbox", [merged("rim", [(*box_geo((x, y, .10), (w, d, .20), .04, 3), "#ffc53d") for x, y, w, d in ((0, r, 2 * r + .2, .18), (0, -r, 2 * r + .2, .18), (r, 0, .18, 2 * r), (-r, 0, .18, 2 * r))], material("paint")), terrain(lambda x, y: .10 + .06 * np.exp(-((x - .3) ** 2 + y ** 2) / .12) + .02 * np.sin(5 * x) * np.sin(6 * y), (-r, r, -r, r), .08, "#f2d291", "#f2d291", material("ground", dark="#d9b06a"))])
def bench(col="#c98a45"): return merged("bench", [(*box_geo((0, y, .42), (1.4, .10, .04), .012, 2), col) for y in (-.14, -.02, .10)] + [(*box_geo((0, .19 + .03 * i, .60 + .14 * i), (1.4, .035, .10), .012, 2), col) for i in range(2)] + [(*tube_geo([(s * .55, -.14, 0), (s * .55, -.14, .40), (s * .55, .15, .40), (s * .55, .26, .86)], [.022] * 4, 8), "#3b4a57") for s in (-1, 1)] + [(*tube_geo([(s * .55, .18, 0), (s * .55, .15, .40)], [.022] * 2, 8), "#3b4a57") for s in (-1, 1)], material("paint"))


def lamp_post(h=2.7):
    return group("Lamp", [merged("post", [(*tube_geo([(0, 0, 0), (0, 0, .25), (0, 0, .3), (0, 0, h)], [.09, .08, .045, .035], 16), "#2f4858"), (*cyl_geo((0, 0, h), (0, 0, h + .05), .10, m=20), "#2f4858"), (*tube_geo([(0, 0, h + .36), (0, 0, h + .46)], [.17, .02], 20), "#2f4858")], material("paint")), mesh("bulb", *sphere_geo(24, .155, (0, 0, h + .2)), "#fff1c4", material("glow", power=1.2))])


def house(seed=0, w=3., d=3., h=2.5):
    """Storybook house: boarded walls, scalloped roof, arched door with awning and steps, shutters, curtains and flower boxes. Every seed looks different."""
    rg = np.random.RandomState(seed + 40); W, R, D = ("#ffd98a", "#ff9e8a", "#9fd8f2", "#b9e4a0", "#e6b8f0", "#fff0d6")[seed % 6], ("#d8574a", "#5d7fa8", "#8a5a9c", "#4d8f6b")[seed % 4], ("#3f86c9", "#e2604f", "#7a56ad", "#e8923a", "#3a9a78")[(seed * 3 + 1) % 5]; white, stone = "#ffffff", "#d3c9bc"
    rise = w * .36; half = lambda z: w / 2 * min(1., (h + rise - z) / rise); an = np.arctan2(rise, w / 2); L = np.hypot(w / 2, rise) + .30; top = h + rise + .05; wall, trim, roof, glass, glow = [], [], [], [], []
    b = lambda out, c, s, col, k=.02, n=2: out.append((*box_geo(c, s, k, n), col)); ball = lambda out, c, r, col, n=10: out.append((sphere_geo(n)[0] * r + c, sphere_geo(n)[1], col)); tone = lambda c, k=.06: blend(c, ("#ffffff", "#7a6a60")[int(rg.rand() < .5)], rg.uniform(0, k))
    V = np.array([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (0, 0, h + rise), (-w / 2, 0, h)]); body = mesh("house", np.concatenate([V, V + (0, d, 0)]), [np.array([[0, 1, 2, 4], [0, 4, 9, 5], [1, 6, 7, 2]]), np.array([[2, 3, 4]])], blend(W, "#7a6a60", .12), material("paint"), smooth=False)
    e = .165
    for z in np.arange(.20, h + rise - e, e):                       # boards overlap like scales: the lower edge stands out and casts a fine shadow
        q, f = box_geo((0, -.010, z + e / 2), (2 * half(z + e), .03, e + .012), .008, 1); q[:, 1] -= .022 * (1 - (q[:, 2] - z) / e); wall.append((q, f, tone(W, .05)))
        if z + e < h:
            for s in (-1, 1):
                q, f = box_geo((s * (w / 2 + .010), d / 2, z + e / 2), (.03, d, e + .012), .008, 1); q[:, 0] += s * .022 * (1 - (q[:, 2] - z) / e); wall.append((q, f, tone(W, .05)))
    for s in (-1, 1):
        b(trim, (s * w / 2, 0, h / 2 + .05), (.13, .13, h - .1), white, .02)
        for x in np.arange(6):                                      # foundation of round stones
            b(trim, (s * (.62 + .19 * x), -.05, .10), (.185, .14, rg.uniform(.19, .23)), tone(stone, .22), .045, 3)
        q, f = box_geo((0, d / 2, -.03), (L, d + .5, .09), .03, 2); M = T(s * np.cos(an) * L / 2, 0, top - np.sin(an) * L / 2) @ Ry(s * an); roof.append((apply(M, q), f, blend(R, "#40302c", .25)))
        scale, face = sphere_geo(8); rows = np.arange(.16, L + .05, .19)
        for i, u in enumerate(rows):
            for y in np.arange(-.12 + .12 * (i % 2), d + .27, .24):
                P = scale * (.165, .135, .030) @ Ry(.10)[:3, :3].T + (u, y, .030); roof.append((apply(T(0, 0, top) @ Ry(s * an) @ (np.diag([s, 1, 1, 1]).astype(float)), P), face if s > 0 else face[:, ::-1] if isinstance(face, np.ndarray) else [np.asarray(g)[:, ::-1] for g in face], tone(R, .20)))
        q, f = box_geo((0, -.29, -.045), (L + .02, .07, .17), .02, 2); trim.append((apply(M, q), f, white))
        for u in np.arange(.14, L - .04, .155):                     # gingerbread edge
            ball(trim, np.array([s * np.cos(an) * u, -.29, top - .165 - np.sin(an) * u]), (.066, .030, .066), white, 10)
    roof.append((*tube_geo([(0, -.30, top + .035), (0, d / 2, top + .035), (0, d + .27, top + .035)], [.055] * 3, 12), blend(R, "#40302c", .15))); ball(trim, (0, -.29, top + .12), (.075, .075, .075), white, 12); q, f = box_geo((0, 0, 0), (.26, .10, .26), .02, 2); trim.append((apply(T(0, -.295, top - .075) @ Ry(pi / 4), q), f, white))

    def window(x, z, a, c, curtain):
        b(trim, (x, -.035, z), (a + .12, .10, c + .12), white); b(glass, (x, -.055, z), (a, .07, c), "#8fd4f5", .01); b(trim, (x, -.092, z), (.03, .02, c), white, .005, 1); b(trim, (x, -.092, z + c * .10), (a, .02, .03), white, .005, 1); b(trim, (x, -.075, z + c / 2 + .085), (a + .22, .15, .055), white)
        for s in (-1, 1):
            q = sphere_geo(14)[0] * (a * .30, .006, c * .60) + (x + s * a * .46, -.092, z + c * .26); q[:, 0] = np.clip(q[:, 0], x - a / 2 + .004, x + a / 2 - .004); q[:, 2] = np.clip(q[:, 2], z - c / 2 + .004, z + c / 2 - .004); trim.append((q, sphere_geo(14)[1], curtain)); o = x + s * (a / 2 + .150); b(trim, (o, -.045, z), (.150, .05, c + .10), D)
            for k in np.arange(6):
                b(trim, (o, -.073, z - c * .42 + k * c * .168), (.105, .025, .055), blend(D, "#ffffff", .22), .010, 1)
        b(trim, (x, -.145, z - c / 2 - .115), (a + .14, .19, .15), "#c98a4e", .025); cols = ("#ff5a6e", "#ffc53d", "#ffffff", "#ff8fc0", "#b07ff0")
        for k, u in enumerate(np.linspace(-a / 2, a / 2, 7)):
            ball(trim, (x + u, -.15 + rg.uniform(-.03, .03), z - c / 2 - .035), (.062, .060, .050), blend("#4fa032", "#8ccf3c", rg.rand()), 8); ball(trim, (x + u + rg.uniform(-.02, .02), -.19 + rg.uniform(-.03, .02), z - c / 2 + rg.uniform(-.01, .035)), (.040, .040, .036), cols[(k + seed) % 5], 8)
    pale = ("#fff3c4", "#ffd3dc", "#ffffff", "#d9ecff")[(seed * 5 + 2) % 4]
    for s in (-1, 1):
        window(s * w * .325, 1.42, .50, .78, pale)
    z = h + .34; ring = lambda r0, col, y0, y1, out: out.append((*cyl_geo((0, y1, z), (0, y0, z), r0, m=36, bevel=.015), col)); ring(.31, white, -.02, -.085, trim); ring(.235, "#8fd4f5", -.03, -.095, glass); b(trim, (0, -.10, z), (.03, .02, .46), white, .005, 1); b(trim, (0, -.10, z), (.46, .02, .03), white, .005, 1)      # round attic window
    for r, y, col in ((.42, -.05, white), (.33, -.085, D)):         # arched door
        b(trim, (0, y + .02, .20 + .60), (2 * r, .07, 1.20), col); trim.append((*cyl_geo((0, y + .050, 1.40), (0, y - .011, 1.40), r - .002, m=40, bevel=.015), col))
    for x in (-.15, .15):
        b(trim, (x, -.108, .60), (.20, .025, .52), blend(D, "#ffffff", .20), .012)
    trim.append((*cyl_geo((0, -.09, 1.38), (0, -.115, 1.38), .165, m=30, bevel=.01), white)); glass.append((*cyl_geo((0, -.10, 1.38), (0, -.122, 1.38), .125, m=30, bevel=.008), "#ffe9a8")); ball(trim, (.24, -.14, .98), .036, "#ffd257", 12)
    b(trim, (0, -.34, .055), (1.15, .56, .13), stone, .035, 3); b(trim, (0, -.22, .155), (.95, .34, .11), blend(stone, "#ffffff", .3), .035, 3)
    q, f = box_geo((0, -.32, 0), (1.22, .66, .06), .02, 2); A = T(0, 0, 2.02) @ Rx(.26); roof.append((apply(A, q), f, R))           # awning
    for x in np.linspace(-.53, .53, 8):
        roof.append((*(lambda g: (apply(A, g[0] * (.078, .022, .075) + (x, -.645, -.035)), g[1]))(sphere_geo(10)), (R, "#ffffff")[int(round((x + .53) / .1514)) % 2]))
    for s in (-1, 1):
        trim.append((*tube_geo([(s * .52, -.05, 1.62), (s * .52, -.20, 1.72), (s * .52, -.50, 1.86)], [.026] * 3, 10), white)); trim.append((*cyl_geo((s * .70, -.40, .02), (s * .70, -.40, .24), .095, .125, m=22, bevel=.02), "#d9764a")); trim.append((*tube_geo([(s * .70, -.40, .2), (s * .70, -.40, .48)], [.018] * 2, 8), "#8a5a34"))
        for p, r in (((0, 0, .60), .165),):
            for _ in range(26):
                a = rg.normal(size=3); ball(trim, np.array([s * .70, -.40, 0]) + p + a / np.linalg.norm(a) * r * .72, r * rg.uniform(.38, .50), blend("#3f8f2c", "#8ccf3c", rg.rand()), 8)
    ball(glow, (0, -.40, 1.80), (.052, .052, .060), "#ffe3a0", 12); trim.append((*tube_geo([(0, -.40, 1.85), (0, -.40, 1.94)], [.010] * 2, 6), "#5a4a44"))
    x, y, z = w * .28, d * .45, h + rise * .30
    for i in range(6):                                              # chimney of brick courses
        for a in (-.095, .095):
            b(roof, (x + a + (.02 if i % 2 else -.02), y, z + .13 * i), (.185, .36, .122), tone("#c9694f", .25), .016, 1)
    b(roof, (x, y, z + .80), (.50, .50, .09), "#efe2d2", .025); roof.append((*cyl_geo((x, y, z + .82), (x, y, z + 1.0), .11, .095, m=20, bevel=.015), "#b5543c"))
    return group("House", [body, merged("walls", wall, material("paint")), merged("roof", roof, material("paint")), merged("details", trim, material("gloss")), merged("windows", glass, material("window")), merged("porchlight", glow, material("glow", power=2.))])


def mushroom(seed=0, h=.7, col="#ff5a5a"):
    rg = np.random.RandomState(seed); th = np.linspace(0, pi * .62, 14); n = 32; ph = np.arange(n) * 2 * pi / n; r = h * .52; V = np.stack([np.sin(th)[:, None] * np.cos(ph) * r, np.sin(th)[:, None] * np.sin(ph) * r, np.cos(th)[:, None] * r * .78 * np.ones(n)], -1).reshape(-1, 3) + (0, 0, h * .62); p = [(V, grid_faces(14, n)[:, ::-1], col), (*tube_geo([(0, 0, 0), (0, 0, h * .3), (0, 0, h * .66)], [h * .17, h * .12, h * .15], 18), "#fff3df"), (*cyl_geo((0, 0, h * .56), (0, 0, h * .60), r * .90, m=32, bevel=.01), "#ffe6d0")]
    for _ in range(9):
        a, t = rg.rand() * 2 * pi, rg.uniform(.15, 1.45); d = np.array([np.sin(t) * np.cos(a), np.sin(t) * np.sin(a), np.cos(t) * .78]); p.append((sphere_geo(12)[0] * h * rg.uniform(.05, .085) * (1, 1, .55) + d * r + (0, 0, h * .62), sphere_geo(12)[1], "#ffffff"))
    return merged("mushroom", p, material("gloss"))


def rainbow(R=14., w=.55, n=72):
    a = np.linspace(0, pi, n); return merged("rainbow", [(np.concatenate([np.stack([np.cos(a) * r, 0 * a, np.sin(a) * r], 1) for r in (R - i * w, R - (i + 1) * w)]), np.stack([np.arange(n - 1), np.arange(1, n), n + np.arange(1, n), n + np.arange(n - 1)], 1), c) for i, c in enumerate(("#ff5a5a", "#ff9f43", "#ffe066", "#63d471", "#54a0ff", "#a06cf0"))], material("cloud"))


def star(r=.3, col="#ffe066", power=1.):
    a = np.arange(10) * pi / 5; q = np.where(np.arange(10) % 2, .5, 1.) * r; V = np.concatenate([np.stack([np.sin(a) * q, 0 * a, np.cos(a) * q], 1), [(0, -r * .28, 0), (0, r * .28, 0)]]); F = np.concatenate([np.stack([np.arange(10), (np.arange(10) + 1) % 10, np.full(10, 10)], 1)[:, ::-1], np.stack([np.arange(10), (np.arange(10) + 1) % 10, np.full(10, 11)], 1)]); return mesh("star", V, F, col, material("glow", power=power), smooth=False)


def car(col="#ff5a4e"):
    """Friendly rounded car, front towards -Y. Wheels are separate so they can turn."""
    V, F = box_geo((0, 0, .42), (1.05, 2.0, .46), .17, 6); W, G = box_geo((0, .12, .82), (.90, 1.05, .52), .20, 6); W[:, :2] *= (1 - .22 * np.clip((W[:, 2] - .7) / .4, 0, 1))[:, None]; q, g = box_geo((0, .12, .84), (.92, .78, .30), .06, 3); u, k = box_geo((0, .12, .84), (.62, 1.07, .28), .06, 3); body = merged("carbody", [(V, F, col), (W, G, col)] + [(sphere_geo(18)[0] * (.13, .06, .13) + (s * .33, -.98, .46), sphere_geo(18)[1], "#fff6cf") for s in (-1, 1)] + [(*tube_geo([(s * .30, -1.02, .27) for s in (-1, 1)], [.05] * 2, 12), "#e6e9ec")], material("gloss")); glass = merged("glass", [(q, g, "#a9dcf2"), (u, k, "#a9dcf2")], material("gloss")); wheels = []
    for x in (-.5, .5):
        for y in (-.62, .62):
            w = merged("wheel", [(*cyl_geo((-.09, 0, 0), (.09, 0, 0), .24, m=30, bevel=.04), "#2b2f36"), (*cyl_geo((-.10, 0, 0), (.10, 0, 0), .13, m=20, bevel=.02), "#e6e9ec")] + [(*box_geo((0, .06, 0), (.205, .05, .05), .01, 1), "#ffc53d")], material("rubber")); w.location = (x, y, .24); w["wheel"] = .24; wheels.append(w)
    return group("Car", [body, glass, *wheels])


# ---- things to hold. A thin lower end goes into the fist; with side="both" the prop sits between the palms.
def teddy(col="#c98d55", light="#f3d6ac", bow="#ff5a6e"):
    """Teddy bear with a bow, best held with both hands."""
    q = lambda c, r, k: (sphere_geo(22)[0] * r + np.array(c, float), sphere_geo(22)[1], k)
    p = [q((0, 0, .13), (.085, .070, .095), col), q((0, -.048, .125), (.052, .030, .062), light), q((0, -.004, .285), (.090, .078, .080), col), q((0, -.074, .262), (.040, .026, .030), light), q((0, -.100, .275), (.015, .010, .011), "#3a2416")]
    for s in (-1, 1):
        p += [q((s * .066, .004, .352), (.034, .020, .034), col), q((s * .066, -.013, .352), (.020, .010, .020), light), q((s * .034, -.075, .305), (.0105, .008, .0125), "#2a1a10"), q((s * .100, -.012, .165), (.034, .034, .062), col), q((s * .062, -.052, .045), (.040, .060, .042), col), q((s * .062, -.106, .047), (.026, .010, .028), light), q((s * .030, -.070, .205), (.028, .012, .018), bow)]
    return merged("teddy", p + [q((0, -.074, .205), (.011, .012, .012), bow)], material("rug"))


def umbrella(cols=("#ff5a6e", "#ffd23f"), h=1.32, r=.60):
    """Striped umbrella with a scalloped rim and a hooked handle. Hold it with scale 1."""
    n = 64; a = np.arange(n) * 2 * pi / n; t = np.linspace(0, 1, 9); f = lambda q: np.sin(q * 1.25) / np.sin(1.25); up = lambda q: (np.cos(q * 1.25) - np.cos(1.25)) / (1 - np.cos(1.25)); V = np.concatenate([np.stack([np.cos(a) * r * f(q), np.sin(a) * r * f(q), np.full(n, h - .26 + .26 * up(q)) + .022 * np.cos(a * 8) * q ** 4], 1) for q in t]); C = np.where(((np.arange(n) * 8 // n) % 2)[:, None], hex_rgb(cols[0]), hex_rgb(cols[1])); u = np.linspace(pi, 2 * pi, 12); hook = np.stack([.0 * u, -.028 - .028 * np.cos(u - pi) * -1, .03 + .028 * np.sin(u)], 1)
    return group("Umbrella", [mesh("canopy", V, grid_faces(9, n), np.tile(C, (9, 1)), material("gloss")), merged("shaft", [(*tube_geo([(0, 0, .02), (0, 0, h + .03)], [.0085] * 2, 10), "#f3f3f3"), (*tube_geo([(0, 0, .0), (0, 0, .13)], [.0145] * 2, 12), "#c98a45"), (*sphere_geo(12, .017, (0, 0, h + .035)), cols[0])], material("gloss"))])


def balloon(col="#ff5a4e", h=1.25):
    """Balloon on a string."""
    V, F = sphere_geo(30); V = V * (.17, .17, .205); V[:, 2] = np.where(V[:, 2] < 0, V[:, 2] * 1.16, V[:, 2]); return merged("balloon", [(V + (0, 0, h), F, col), (*tube_geo([(0, 0, h - .262), (0, 0, h - .235)], [.018, .007], 12), col), (*tube_geo(bezier((0, 0, 0), (.03, .01, h * .4), (0, 0, h - .25), n=14), .0032 + np.zeros(14), 6), "#ffffff")], material("gloss"))


def book(col="#4f7fe0", page="#fff9ea"):
    """Open picture book, held with both hands and tipped towards the reader."""
    u = np.linspace(-1, 1, 31); x = u * .20; z = .030 * np.sin(np.abs(u) * pi) ** .8 + .012; V = np.concatenate([np.stack([x, np.full(31, y), z], 1) for y in (-.125, .125)]); P = [(V, grid_faces(2, 31, wrap=False), page), (*box_geo((-.105, 0, 0), (.21, .27, .012), .004, 2), col), (*box_geo((.105, 0, 0), (.21, .27, .012), .004, 2), col), (*box_geo((0, 0, .006), (.392, .245, .014), .004, 2), page)]
    for k, (a, b, c) in enumerate(((-.10, .03, "#ff8f7a"), (-.10, -.05, "#66c454"), (.10, .03, "#ffc53d"), (.10, -.05, "#4fb7f0"))):
        g = sphere_geo(14); P.append((g[0] * (.055, .028, .004) + (a, b, .047), g[1], c))
    return merged("book", P, material("paper"))


def mixing_bowl(col="#4fb7f0", dough="#ffe3a8"):
    """Bowl of batter with a wooden spoon, held with both hands."""
    return merged("mixing_bowl", [(*tube_geo([(0, 0, 0), (0, 0, .008), (0, 0, .05), (0, 0, .13), (0, 0, .138), (0, 0, .128), (0, 0, .06)], [.055, .075, .130, .165, .172, .158, .12], 36), col), (*tube_geo([(0, 0, .085), (0, 0, .100), (0, 0, .108)], [.145, .148, .02], 32), dough), (*tube_geo([(.03, .02, .10), (.12, .05, .29)], [.010, .011], 10), "#d9a066"), (*sphere_geo(14, .03, (.012, .012, .103)), dough)] + [(*sphere_geo(10, .016, (np.cos(k) * .08, np.sin(k) * .08, .112)), c) for k, c in ((1., "#e8403a"), (2.8, "#7a4ae0"), (4.6, "#e8403a"))], material("gloss"))


def toothbrush(col="#ff6b8f"):
    """Chunky child's toothbrush with a stripe of toothpaste."""
    return merged("toothbrush", [(*tube_geo([(0, 0, 0), (0, 0, .01), (0, 0, .10), (0, 0, .15), (0, 0, .25)], [.010, .014, .013, .008, .010], 14), col), (*box_geo((0, -.017, .235), (.022, .024, .055), .006, 2), "#ffffff"), (*tube_geo([(0, -.031, .212), (0, -.034, .235), (0, -.031, .258)], [.007, .009, .004], 10), "#7fe0d0")], material("gloss"))


def wand(col="#ffe066", stick="#b07ff0"):
    """Magic wand with a glowing star."""
    s = star(.085, col, 1.4); s.location = (0, 0, .36); return group("Wand", [merged("stick", [(*tube_geo([(0, 0, 0), (0, 0, .30)], [.010, .008], 12), stick), (*sphere_geo(12, .014, (0, 0, 0)), "#ffffff")], material("gloss")), s])


def puddle(r=.55, seed=0, col="#9fc7dc"):
    """Rain puddle with an irregular edge, lying flat on the ground."""
    rg = np.random.RandomState(seed); m = 72; a = np.arange(m) * 2 * pi / m; q = 1 + sum(rg.uniform(.05, .13) * np.sin(k * a + rg.rand() * 6.28) for k in (2, 3, 5)); P = np.stack([np.cos(a) * q * r, np.sin(a) * q * r * .62], 1); V = np.concatenate([np.c_[P * s, np.full(m, z)] for s, z in ((1., .001), (.985, .009), (.94, .0105))] + [[(0, 0, .0105)]]); F = [grid_faces(3, m), np.stack([2 * m + np.arange(m), 2 * m + (np.arange(m) + 1) % m, np.full(m, 3 * m)], 1)]; F = [f if np.cross(V[f[0, 1]] - V[f[0, 0]], V[f[0, 2]] - V[f[0, 0]])[2] > 0 else f[:, ::-1] for f in F]; return mesh("puddle", V, F, col, material("water"))


def lantern(col="#ff8f3a"):
    """Little night lantern with a warm glow."""
    p = [(*cyl_geo((0, 0, 0), (0, 0, .025), .062, m=26, bevel=.008), col), (*cyl_geo((0, 0, .165), (0, 0, .185), .062, m=26, bevel=.008), col), (*tube_geo([(0, 0, .185), (0, 0, .215)], [.050, .012], 24), col)] + [(*tube_geo([(np.cos(a) * .052, np.sin(a) * .052, .02), (np.cos(a) * .052, np.sin(a) * .052, .17)], [.005] * 2, 6), col) for a in np.arange(4) * pi / 2 + .4]; u = np.linspace(0, pi, 14)
    return group("Lantern", [merged("frame", p + [(*tube_geo(np.stack([np.cos(u) * .045, 0 * u, .205 + np.sin(u) * .055], 1), np.full(14, .005), 8), col)], material("gloss")), merged("flame", [(*tube_geo([(0, 0, .025), (0, 0, .165)], [.044, .044], 22), "#ffd98a")], material("glow", power=2.2))])
