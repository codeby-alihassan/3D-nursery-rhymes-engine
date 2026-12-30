"""Pack the public-domain (CC0) MakeHuman base mesh, skeleton, weights and shapes into one library file.

Usage: python tools/build_base_human.py <folder with the downloaded source files>
Only needed to regenerate library/base_human/base_human.npz, which is already in the repository.

Coordinates are converted to the studio convention: metres, Z up, characters face -Y, character's left is +X.
"""
import glob, hashlib, json, os, sys
import numpy as np

SRC = "https://github.com/makehumancommunity/makehuman (makehuman/data, CC0 1.0)"
KEEP = ("body", "helper-l-eye", "helper-r-eye", "helper-upper-teeth", "helper-lower-teeth", "helper-tongue",
        "helper-l-eyelashes-1", "helper-l-eyelashes-2", "helper-r-eyelashes-1", "helper-r-eyelashes-2",
        "helper-tights", "helper-skirt", "helper-hair")


def conv(v):
    v = np.asarray(v, float)
    return np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1) * 0.1


def read_target(path, n):
    d = np.zeros((n, 3))
    for line in open(path):
        p = line.split()
        if len(p) >= 4 and line[0] != "#":
            d[int(p[0])] = [float(x) for x in p[1:4]]
    return conv(d)


def main(src):
    V, UV, faces, fuv, fgroup, groups, g = [], [], [], [], [], [], 0
    for line in open(f"{src}/base2.obj"):
        p = line.split()
        if not p:
            continue
        if p[0] == "v":
            V.append([float(x) for x in p[1:4]])
        elif p[0] == "vt":
            UV.append([float(x) for x in p[1:3]])
        elif p[0] == "g":
            if p[1] not in groups:
                groups.append(p[1])
            g = groups.index(p[1])
        elif p[0] == "f":
            q = [x.split("/") for x in p[1:]]
            faces.append([int(x[0]) - 1 for x in q]); fuv.append([int(x[1]) - 1 for x in q]); fgroup.append(g)
    n = len(V)
    out = dict(verts=conv(V).astype(np.float32), uv=np.array(UV, np.float32), faces=np.array(faces, np.int32),
               face_uv=np.array(fuv, np.int32), face_group=np.array(fgroup, np.int16))
    meta = dict(source=SRC, licence="CC0-1.0", groups=groups, files={})
    sk = json.load(open(f"{src}/d.mhskel")); w = json.load(open(f"{src}/w.mhw"))["weights"]
    meta["bones"] = {b: dict(head=d["head"], tail=d["tail"], parent=d["parent"]) for b, d in sk["bones"].items()}
    meta["joints"] = sk["joints"]
    names = sorted(w); meta["weight_bones"] = names
    out["w_bone"] = np.concatenate([np.full(len(w[b]), i, np.int16) for i, b in enumerate(names)])
    out["w_vert"] = np.concatenate([np.array([x[0] for x in w[b]], np.int32) for b in names])
    out["w_val"] = np.concatenate([np.array([x[1] for x in w[b]], np.float32) for b in names])
    shapes = []
    for f in sorted(glob.glob(f"{src}/x/*.target") + glob.glob(f"{src}/t/*.target")):
        d = read_target(f, n); idx = np.nonzero(np.abs(d).max(1) > 1e-6)[0]
        name = os.path.basename(f)[:-7].replace("expression_units_caucasian_", "expr/").replace("caucasian-", "body/")
        if len(idx) == 0:
            continue
        k = len(shapes); shapes.append(name)
        out[f"s{k}_i"] = idx.astype(np.int32); out[f"s{k}_d"] = d[idx].astype(np.float32)
        meta["files"][name] = hashlib.sha256(open(f, "rb").read()).hexdigest()[:16]
    meta["shapes"] = shapes
    dst = os.path.join(os.path.dirname(__file__), "..", "library", "base_human")
    np.savez_compressed(f"{dst}/base_human.npz", **out)
    json.dump(meta, open(f"{dst}/base_human.json", "w"), separators=(",", ":"))
    print(n, "vertices", len(faces), "faces", len(shapes), "shapes", os.path.getsize(f"{dst}/base_human.npz") // 1024, "KiB")


if __name__ == "__main__":
    main(sys.argv[1])
