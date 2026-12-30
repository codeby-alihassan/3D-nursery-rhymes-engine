"""Soft folds in clothes: every garment knows how far each point is from the elbow, the knee or the waist, and the cloth materials draw wrinkles there.

The attribute `fold` of a garment holds (distance along the limb in metres, unused, depth 0..1). A material without that attribute stays smooth, so blankets and curtains do
not change. `"folds": 0` in a character sheet turns them off, 1.5 makes baggy clothes."""
import numpy as np

PARTS = dict(arm=("arm", "sleeve"), leg=("trousers", "legs", "shorts", "tights", "pants"), trunk=("body", "tee", "yoke", "bodice", "shirt", "waist", "apron"))
bell = lambda x, w: np.exp(-(x / w) ** 2)


def along(P, pts):
    """Distance of every point along a chain of joints, with 0 at the middle joint."""
    a, b, c = pts; u, v = b - a, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); s1 = (P - a) @ u / lu - lu; s2 = (P - b) @ v / lv; return np.where(s1 + s2 < 0, s1, s2), lu, lv


def depth(ch, part, side, P):
    """(distance along the limb, depth of the folds) for the points P of one garment."""
    J = ch.J; k = float(np.linalg.norm(J["shin.L"][0] - J["foot.L"][0]) / .24) ** .8; at = lambda b: J[f"{b}.{side}"][0]
    if part == "arm":
        s, up, lo = along(P, (at("upperarm"), at("forearm"), at("hand"))); d = P - at("forearm"); inner = np.clip(.72 - d[:, 1] / (.10 * k), .45, 1.)
        return s, np.clip(bell(s, .036 * k) * inner + .70 * bell(s - lo * .84, .026 * k) + .45 * bell(s + up * .88, .034 * k) + .06, 0, 1)
    if part == "leg":
        s, up, lo = along(P, (at("thigh"), at("shin"), at("foot"))); d = P - at("shin"); inner = np.clip(.72 + d[:, 1] / (.12 * k), .45, 1.)
        return s, np.clip(bell(s, .042 * k) * inner + .85 * bell(s - lo * .74, .034 * k) + .55 * bell(s + up * .88, .042 * k) + .06, 0, 1) * .82
    lo = P[:, 2].min(); arm = np.min([np.linalg.norm(P - J[f"upperarm.{q}"][0] - (0, 0, -.045 * k), axis=1) for q in "LR"], 0); side_ = np.clip(np.abs(P[:, 0]) / (.085 * k), .30, 1.)
    return P[:, 2] - lo + P[:, 0] * .25, np.clip(.80 * bell(P[:, 2] - lo - .030 * k, .040 * k) * side_ + .70 * bell(arm, .060 * k) + .05, 0, 1)


def add(ch):
    """Give all garments of a dressed character their folds."""
    amount = ch.sheet.get("folds", 1.); J = ch.J
    if not amount:
        return 0
    n = 0
    for key, o in ch.objects.items():
        name = key.rstrip("LR"); part = next((p for p, names in PARTS.items() if name in names), None)
        if part is None or getattr(o, "type", "") != "MESH":
            continue
        v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); P = v.reshape(-1, 3).astype(float); out = np.zeros((len(P), 3), np.float32)
        if part == "trunk":
            z = J["hips"][0][2]; s, d = depth(ch, part, "L", P) if name != "yoke" else (P[:, 2] - z + P[:, 0] * .25, .70 * bell(np.min([np.linalg.norm(P - J[f"upperarm.{q}"][0] - (0, 0, -.045), axis=1) for q in "LR"], 0), .060)); s = P[:, 2] - z + P[:, 0] * .25; out[:, 0], out[:, 2] = s, d
        else:
            for side, sg in (("L", 1), ("R", -1)):
                m = P[:, 0] * sg >= 0; s, d = depth(ch, part, side, P[m]); out[m, 0], out[m, 2] = s, d
        out[:, 2] *= amount; a = o.data.attributes.get("fold") or o.data.attributes.new("fold", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", out.ravel()); n += 1
    return n
