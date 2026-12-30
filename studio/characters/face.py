"""Everything that makes a face alive: skin colours, eyes, lashes, brows, teeth, tongue and the list of face shapes."""
import bpy
import numpy as np
from ..core.geo import grid_faces, link, mesh, merge, set_matrix, sphere_geo, tube_geo
from ..core.materials import material
from ..core.mathx import S, T, hex_rgb, mix, smoothstep, unit
from .toon import angles, direction, skull_radius

# name -> controls of ToonHuman.shape(). '50' shapes are the half-way positions that keep closing lids on the eyeball.
SHAPES = {k: {k: 1.} for k in ("open", "wide", "smile", "frown", "pucker", "funnel", "upper", "lower", "press", "tuck", "cheek", "sneer", "puff", "browUp", "browDown")}
for s_ in "LR":
    SHAPES.update({f"blink{s_}50": {f"blink{s_}": .5}, f"blink{s_}": {f"blink{s_}": 1.}, f"squint{s_}": {f"squint{s_}": 1.}, f"wide{s_}": {f"wide{s_}": 1.}})
BROW = {"browUp": (.075, .075, 0), "browDown": (-.055, -.04, .01), "browSad": (.070, -.030, .012), "browAngry": (-.062, .020, .028)}   # inner lift, outer lift, inward


def key_values(face):
    """Turn face controls (0..1) into shape key values, including the in-between lid shapes."""
    out = {k: v for k, v in face.items() if not k.startswith("blink")}
    for s in "LR":
        b = float(np.clip(face.get("blink" + s, 0), 0, 1)); out[f"blink{s}50"] = 1 - abs(2 * b - 1); out[f"blink{s}"] = max(0., 2 * b - 1)
        for k in ("squint", "wide"):                                   # a closing lid overrides squint and wide eyes
            out[k + s] = face.get(k + s, face.get(k, 0)) * (1 - b)
    return out


def add_shapes(obj, rest, fn, names):
    """Store shape keys. fn(name) returns vertex positions (or None when the shape does not touch this object)."""
    obj.shape_key_add(name="Basis", from_mix=False)
    for n in names:
        V = fn(n)
        if V is None or np.abs(V - rest).max() < 1e-6:
            continue
        k = obj.shape_key_add(name=n, from_mix=False); k.points.foreach_set("co", np.asarray(V, np.float32).ravel()); k.slider_min = -1.; k.slider_max = 2.


def skin_colors(H, spec):
    """Vertex colours of the whole skin: blush, warm nose and ears, lips, inside of the mouth."""
    sk = hex_rgb(spec["skin"]); n = len(H.rest); C = np.tile(sk, (n, 1)); i = H.head_idx; az, el, rel = H._az, H._el, H._rel; f = H.face; w = H.hw[i]
    c = C[i]; bl = hex_rgb(spec.get("blush", "#f0685f")); g = lambda a, e, ra, re: np.exp(-((np.abs(az) - a) / ra) ** 2 - ((el - e) / re) ** 2)
    def tint(col, k):
        nonlocal c
        c = mix(c, hex_rgb(col), np.clip(k, 0, 1)[:, None])
    tint(bl, spec.get("blush_amount", .42) * g(.56, f["mouth_el"] + .17, .19, .13)); tint(bl, .16 * g(0, f["nose_el"], f["nose_size"], f["nose_size"])); tint(bl, spec.get("blush_amount", .42) * .42 * g(.12, f["mouth_el"] + .13, .24, .075));
    tint(spec.get("lid", "#c86a6a"), .16 * g(f["eye_az"], f["eye_el"] + f["eye_h"] + .035, .17, .05)); tint(sk * .80, .35 * smoothstep(-.95, -1.35, el))
    x = az / H.mouth_half; y = el - f["mouth_el"] - f["mouth_curve"] * np.minimum(np.abs(x), 1.3) ** 2; ln = np.sqrt(np.clip(1.06 - x ** 2, 0, 1)); up = H._side > 0
    lip = np.where(up, smoothstep(.040 * ln + .006, .020 * ln, y), smoothstep(-.050 * ln - .006, -.028 * ln, y)) * (np.abs(x) < 1.05) * (ln > .05); tint(spec.get("lips", "#d9675f"), spec.get("lip_amount", .78) * lip)
    inner = (np.abs(az) < H.mouth_half * 1.12) & (np.abs(el - f["mouth_el"]) < .11); d = smoothstep(.972, .945, rel) * inner; tint("#a83244", d); tint("#4a0d18", smoothstep(.93, .80, rel) * inner)
    C[i] = mix(C[i], c, w[:, None]); return C


def bspline(p, t):
    """Smooth curve through a row of control points: the same curve the smoothed skin follows."""
    from scipy.interpolate import BSpline
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); n = len(p); return BSpline(np.arange(-3, n + 3), q, 3)(np.clip(t, 0, 1) * (n - 1))


def lash_geo(H, s, V, style):
    """Lash ribbon grown from the current upper lid edge. V: skin vertices of this shape."""
    E = H.eye[s]; sg = 1 if s == "L" else -1; m = E["margin"]; th = E["theta"]; ids = sorted((i for i in E["rings"][m] if np.sin(th[i]) > -.12), key=lambda i: th[i], reverse=True)
    p = V[ids]; c = H.eyeball[s]["c"] + H.head_origin; n = len(ids); t = np.linspace(0, 1, n * 6); p = bspline(p, t)
    q = (p - c) / H.eyeball[s]["r"]; out = unit(q / H.eyeball[s]["r"]); lift = unit(np.stack([q[:, 0] * .9 + sg * .35 * t, 0 * t, q[:, 2] + .05], 1))
    ln = style["len"] * (.17 + .27 * smoothstep(0, .8, t) + style.get("wing", .75) * smoothstep(.70, .95, t) ** 1.6) * smoothstep(0, .08, t) * smoothstep(1.005, .955, t)
    for at, size in style.get("flicks", ()):                           # a few single lashes: broad at the root, soft at the tip
        ln = ln + style["len"] * size * np.exp(-((t - at) / .017) ** 2)
    tip = p + out * (ln * .72)[:, None] + lift * (ln * .62)[:, None] + out * .001; mid = p + out * (ln * .42)[:, None] + lift * (ln * .16)[:, None]; th_ = style.get("thick", .0042)
    ln = np.maximum(ln, .0008); rows = [p - out * .001, p + lift * th_ + out * .0005, mid + lift * th_ * .45, tip, mid - lift * th_ * .25, p + out * .0010 - lift * th_ * .2]
    return np.concatenate(rows), grid_faces(6, len(t), wrap=False)


def brow_geo(H, s, st, inner=0., outer=0., inward=0.):
    sg = 1 if s == "L" else -1; f = H.face; t = np.linspace(0, 1, 15); az = f["eye_az"] - st["w"] + 2 * st["w"] * t - inward * (1 - t)
    el = st["el"] + st.get("arch", .05) * np.sin(np.pi * t ** .8) - st.get("drop", .03) * t ** 2 + mix(inner, outer, t); P = H.surface(sg * az, el, .0035) + H.head_origin
    r = st["th"] * (.55 + .45 * np.sin(np.pi * np.clip(t * .85 + .15, 0, 1))) * smoothstep(1.03, .72, t) + .0006; return tube_geo(P, np.stack([r, r * .42], 1), 10, up=(0, 0, 1))


def ear_geo(H, s, skin, blush):
    """A round cartoon ear: a soft cup with a rolled rim, turned slightly to the front. Returns vertices, faces and colours."""
    f = H.face; sg = 1 if s == "L" else -1; w, h = np.multiply(f["ear_size"], f["size"]); c = H.surface(np.array([sg * f["ear_az"]]), np.array([f["ear_el"]]), -.004)[0] + H.head_origin; q = f["ear_out"]; U = np.array([sg * np.sin(q), np.cos(q), 0]); N = np.array([sg * np.cos(q), -np.sin(q), 0]); Z = np.array([sg * .10, .06, 1.]); Z /= np.linalg.norm(Z)
    m = 40; th = np.arange(m) * 2 * np.pi / m; prof = [(0., .15), (.22, .15), (.42, .18), (.56, .27), (.68, .42), (.79, .53), (.90, .56), (.98, .48), (1.0, .34), (.97, .18), (.88, .02), (.74, -.16), (.60, -.34)]; rows, tint = [], []
    for r, z in prof:
        x = np.cos(th) * r; y = np.sin(th) * r; x2 = x * w * (1 + .12 * y) + w * .55; y2 = y * h * (1 - .10 * (y < 0) * np.abs(y)); low = np.exp(-((y + .75) / .3) ** 2) * (r > .3) * (r < .85); k = z + low * .16
        rows.append(c + x2[:, None] * U + y2[:, None] * Z + (k * w * .80)[:, None] * N); tint.append(np.full(m, .55 * np.exp(-(r / .55) ** 2) * (z > .1) + .16))
    C = mix(hex_rgb(skin), hex_rgb(blush), np.concatenate(tint)[:, None]); return np.concatenate(rows), grid_faces(len(prof), m) if sg > 0 else grid_faces(len(prof), m)[:, ::-1], C


def mouth_parts(H, spec):
    """Upper teeth, lower teeth and tongue, sized from the character's own mouth."""
    f = H.face; me, mw = f["mouth_el"], H.mouth_half; out = []
    def arc(el0, w, h, rel, thick, col):
        a = np.linspace(-w, w, 33); k = np.sqrt(np.clip(1 - (a / w) ** 2, 0, 1)); hh = h * (.35 + .65 * k ** .5); prof = [(-.0, 1.), (.0, .25), (.35, 0), (.8, 0), (1., .25), (1., 1.)]
        rows = [direction(a, el0 - hh * u) * (skull_radius(direction(a, el0 - hh * u), f["skull"]) * (rel - .035 * (np.abs(a) / w) ** 2) - thick * v)[:, None] for u, v in prof]
        V = np.concatenate(rows); return V, grid_faces(6, 33, wrap=False), col
    out.append(("Teeth", [arc(me + .055, mw * 1.10, .150, .935, .020, "#fffaf2")], "teeth")); out.append(("TeethLow", [arc(me - .060, mw * .74, .040, .880, .014, "#fff6ec")], "teeth"))
    v, g = sphere_geo(24); c = direction(0, me - .075); R = skull_radius(c[None], f["skull"])[0]; w = R * mw
    q = v * np.array([w * .74, .046, .020]); q[:, 2] += -.010 * np.exp(-(q[:, 0] / .012) ** 2) * (v[:, 2] > 0) + .010 * v[:, 1]; out.append(("Tongue", [(q + c * R * .76, g, "#e8606c")], "mouth")); return out


def mouth_offset(name, part, H):
    """How teeth and tongue travel with the mouth shapes (metres, head space)."""
    R = .27
    return {"TeethLow": {"open": (0, .012, -.215 * R), "funnel": (0, .004, -.07 * R), "lower": (0, 0, -.05 * R)}, "Tongue": {"open": (0, .006, -.200 * R), "funnel": (0, .012, -.07 * R), "lower": (0, 0, -.04 * R), "tongue": (0, -.018, .038)},
            "Teeth": {"open": (0, 0, .035 * R), "upper": (0, 0, .030 * R), "funnel": (0, .006, .075 * R), "pucker": (0, .006, .05 * R)}}.get(part, {}).get(name)
