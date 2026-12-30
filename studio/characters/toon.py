"""Landmark-driven stylisation: turns the realistic base human into an appealing cartoon character.

The head is expressed in directions around its centre. Each point keeps its relief (how far it stands out from a
smooth base head) while the smooth head is swapped for a designed cartoon head, and landmarks (eyelids, lips, nose,
ears, chin) are moved to where the character sheet wants them. The same mapping is applied to the sculpted
expression shapes, so every character gets matching expressions without sculpting them again.
"""
import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree
from ..core.mathx import mix, smoothstep, unit
from .base import base

FACE_DEFAULTS = dict(
    head_mix={"body/female-child": .55, "body/female-baby": .45},          # base head all faces are designed on
    # designed skull: (centre, radii, blend) ellipsoids in metres around the head centre
    skull=[((0, .030, .052), (.300, .288, .266), .10), ((0, -.030, -.082), (.334, .264, .206), .15), ((0, -.052, -.150), (.235, .222, .142), .12)], size=1.0,
    eye_az=.420, eye_el=-.030, eye_w=.222, eye_h=.268, eye_tilt=.035, eye_top=.02,      # opening half sizes, radians
    eye_radii=(.0890, .0525, .1090), eye_depth=.0365, lid=.0045, blink_line=-.35,
    nose_el=-.275, nose_scale=.50, nose_relief=.04,
    nose_button=.086, nose_size=.052,
    mouth_el=-.485, mouth_w=.215, mouth_curve=.030, lip_full=1.,  chin_el=-.86,
    ear_az=1.50, ear_el=-.16, ear_scale=.86, ear_size=(.047, .062), ear_out=.62, relief=.06,
)
# (length, thickness) factors of the body parts relative to the base human
BODY_DEFAULTS = dict(height=1.52, torso=(1., 1.), arm=(1., 1.), hand=(1., 1.), leg=(1., 1.), foot=(1., 1.), neck=(1., 1.), shoulder=(1., 1.))


def rings(nb, pole, n):
    """Walk outwards from a pole vertex, one edge loop at a time."""
    seen, cur, out = set(pole), set(pole), [sorted(pole)]
    for _ in range(n):
        nxt = set().union(*[nb[q] for q in cur]) - seen; seen |= nxt; cur = nxt; out.append(sorted(nxt))
    return out


def skull_radius(d, lobes):
    """Distance from the head centre to the smooth union of ellipsoids along unit directions d."""
    def f(t):
        p = d * t[:, None]; res = None
        for c, r, k in lobes:
            q = p - np.asarray(c); r = np.asarray(r, float)
            k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / r ** 2, axis=1); e = k0 * (k0 - 1) / np.maximum(k1, 1e-9)
            if res is None:
                res = e
            else:
                h = np.maximum(k - np.abs(res - e), 0) / k; res = np.minimum(res, e) - h * h * k * .25
        return res
    lo, hi = np.full(len(d), .02), np.full(len(d), 1.2)
    for _ in range(34):
        m = (lo + hi) / 2; ins = f(m) < 0; lo = np.where(ins, m, lo); hi = np.where(ins, hi, m)
    return (lo + hi) / 2


def angles(d):
    return np.arctan2(d[:, 0], -d[:, 1]), np.arcsin(np.clip(d[:, 2], -1, 1))


def direction(az, el):
    az, el = np.broadcast_arrays(np.asarray(az, float), np.asarray(el, float))
    return np.stack([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)], -1)


class ToonHuman:
    """Geometry of one stylised character: rest shape plus face shapes, all on the shared topology."""

    def __init__(self, body, face, scale=1.0, body_fn=None):
        B = self.B = base(); self.face = f = {**FACE_DEFAULTS, **face}; self.body_fn = body_fn
        self.v0 = B.morph(**f["head_mix"]); self.vb = B.morph(**body); self.scale = scale;       # every face grows from the same smooth young head, whatever the body
        k = f["size"]
        if k != 1:                                                  # overall head size
            f.update(skull=[(tuple(np.multiply(c, k)), tuple(np.multiply(r, k)), b * k) for c, r, b in f["skull"]], eye_radii=tuple(np.multiply(f["eye_radii"], k)), eye_depth=f["eye_depth"] * k)
        faces = B.faces[B.group_faces("body")]; self.nb = nb = {}
        for q in faces:
            for i in range(4):
                nb.setdefault(q[i], set()).add(q[(i + 1) % 4]); nb.setdefault(q[(i + 1) % 4], set()).add(q[i])
        self._landmarks(); self._fit_head()

    def _loops(self, c, reach, count, size=None):
        """The real edge loops around a point of the base mesh, neighbour by neighbour, from the inside outwards. Point j of every loop lies
        on the same spoke. size: only loops whose first test passes start the walk."""
        B, v = self.B, self.v0; F = B.faces[B.group_faces("body")]; near = np.nonzero(np.linalg.norm(v[:13380] - c, axis=1) < reach)[0]; vf = {int(i): set() for i in near}
        for k, q in enumerate(F):
            for i in q:
                if int(i) in vf:
                    vf[int(i)].add(k)
        def on(a, b):                                               # straight on through b, coming from a
            if b not in vf or len(self.nb[b]) != 4:
                return None
            x = [int(k) for k in self.nb[b] if k != a and (int(k) in vf) and not (vf[int(k)] & vf[b] & vf.get(a, set()))]; return x[0] if len(x) == 1 else None
        found = {}
        for a in vf:
            for q in self.nb[a]:
                L = [a, int(q)]
                while len(L) <= count:
                    k = on(L[-2], L[-1])
                    if k is None or k == a:
                        break
                    L.append(k)
                if k == a and len(L) == count and abs(v[L][:, 0].mean() - c[0]) < .006:
                    found[frozenset(L)] = L
        first = size(list(found.values())); left = [set(L) for L in found.values() if set(L) != set(first)]; both = []
        for _ in range(2):                                          # step from loop to loop, once in each direction
            out = [np.array(first)]
            while True:
                nx = next((n for L in left if None not in (n := [next((int(q) for q in self.nb[i] if int(q) in L), None) for i in out[-1]])), None)
                if nx is None:
                    break
                left.remove(set(nx)); out.append(np.array(nx))
            both.append(out)
        A, C = both; return C[:0:-1] + A if v[A[min(2, len(A) - 1)]][:, 1].mean() < v[C[min(2, len(C) - 1)]][:, 1].mean() else A[:0:-1] + C

    def _eye_loops(self, c, s):
        v = self.v0; L = self._loops(c, .034, 28, lambda f: max(f, key=lambda L: np.ptp(v[L][:, 0]))); return L if np.ptp(v[L[-1]][:, 0]) > np.ptp(v[L[0]][:, 0]) else L[::-1]

    def _mouth_loops(self):
        """Loops from inside the mouth over the lips to the cheeks. self.mouth: rings, index of the contact line, angle of every spoke (0 = left corner)."""
        v = self.v0; c = (v[self.lip_up] + v[self.lip_dn]) / 2; flat = lambda f: min(f, key=lambda L: np.ptp(v[L][:, 2])); L = self._loops(c, .075, 38, flat); m = int(np.argmin([np.ptp(v[x][:, 2]) for x in L])); P = v[L[m]]
        o, i = int(np.argmax(P[:, 0])), int(np.argmin(P[:, 0])); n = len(P); L = [np.roll(x, -o) for x in L]; i = (i - o) % n; w = L[min(m + 4, len(L) - 1)]
        if v[w[i // 2], 2] < v[w[(i + n) // 2], 2]:
            L = [np.r_[x[:1], x[:0:-1]] for x in L]; i = n - i
        th = np.r_[np.linspace(0, np.pi, i + 1)[:-1], np.linspace(np.pi, 2 * np.pi, n - i + 1)[:-1]]; self.mouth = dict(rings=L, line=m, angle=th); inside, front = set(L[m - 1].tolist()) | set(L[m].tolist()), [int(q) for q in L[m - 2]]
        while front:                                                 # everything behind the lips
            inside.update(front); front = list({int(k) for q in front for k in self.nb[q]} - inside)
        self.mouth_in = np.array(sorted(inside - set(L[m].tolist()) - set(L[m - 1].tolist()) - set(L[m - 2].tolist())))

    #        contact      lips              edge   fade into the face
    LIP_W = (1.000, 1.004, 1.018, 1.045, 1.085, 1.135, 1.205, 1.300, 1.420)      # half width of each loop, times the mouth
    LIP_UP = (.0008, .013, .026, .037, .047, .056, .066, .077, .090)            # distance above and below the line, radians
    LIP_DN = (.0008, .015, .032, .049, .063, .079, .098, .122, .152)
    LIP_RISE = (-.0050, .0012, .0038, .0030, .0012, .0003, 0, 0, 0)             # relief in metres, times lip_full

    def lip_loop(self, k):
        """Directions and relief of the k-th loop outside the lip line (negative: turning into the mouth)."""
        f = self.face; th = self.mouth["angle"]; x, y = np.cos(th), np.sin(th); q = max(k, 0); full = f["lip_full"]; up = y > 0; a = np.abs(y) ** .85
        X = f["mouth_w"] * x * self.LIP_W[q]; h = np.where(up, self.LIP_UP[q] * (1 - .16 * np.exp(-(x / .22) ** 2) * (1 <= q <= 4)), self.LIP_DN[q]) * (full if q < 5 else 1); Y = f["mouth_curve"] * np.minimum(np.abs(x) * self.LIP_W[q], 1.3) ** 2 + np.sign(y) * a * h
        rise = self.LIP_RISE[q] * full * a ** .6 * np.where(up, .85, 1.) if k > 0 else np.full(len(th), self.LIP_RISE[0]) if k == 0 else np.full(len(th), -.012 * -k - .004); return direction(X, f["mouth_el"] + Y), rise * f["size"]

    def _set_lips(self, n, lift, idx, fixed):
        at = np.full(len(self.v0), -1); at[idx] = np.arange(len(idx)); M = self.mouth
        for k in range(-2, len(self.LIP_W)):
            if 0 <= M["line"] + k < len(M["rings"]):
                w = at[M["rings"][M["line"] + k]]; d, r = self.lip_loop(k); n[w] = d; lift[w] = r / skull_radius(d, self.face["skull"]); fixed[w] = k <= 5
        w = at[self.mouth_in]; w = w[w >= 0]; lift[w] = np.minimum(lift[w], -.12); fixed[w] = True; return n, lift, fixed

    LID_GAP = (0, .010, .024, .042, .062, .083, .108, .134, .160, .186)      # distance of each loop from the opening, radians
    LID_RISE = (.0026, .0040, .0040, .0032, .0018, .0004, 0, 0, 0, 0)       # how far it stands out from the face, metres
    LID_KEEP = 5                                                            # loops up to this one stay put, the others may drift

    def lid_loop(self, s, k):
        """Directions of the k-th loop outside the lid edge (negative: the rim turning in towards the eyeball)."""
        f = self.face; th = self.eye[s]["angle"]; sg = 1 if s == "L" else -1; g = self.LID_GAP[k] if k >= 0 else (-.004, .022)[-k - 1]; x, y = np.cos(th), np.sin(th)
        X = f["eye_w"] * x + g * x * np.where(x < 0, .55, 1.); Y = f["eye_h"] * y * (1 + f["eye_top"] * (y > 0)) + f["eye_tilt"] * x + g * y * np.where(y < 0, .46, 1.); return direction(sg * (f["eye_az"] + X / np.cos(f["eye_el"])), f["eye_el"] + Y)

    def _set_lids(self, n, lift, idx):
        """Puts the lids exactly where the character sheet wants them: a soft rolled rim that rests on the eyeball and fades into the face."""
        at = np.full(len(self.v0), -1); at[idx] = np.arange(len(idx)); fixed = np.zeros(len(idx), bool)
        for s in "LR":
            E = self.eye[s]; m = E["margin"]
            for k in range(-2, min(len(self.LID_GAP), len(E["rings"]) - m)):
                w = at[E["rings"][m + k]]; d = self.lid_loop(s, k); R = skull_radius(d, self.face["skull"]); hit, far = self._on_eye(s, d, 0.); ball = np.where(hit, far, 0)
                if k >= 0:
                    x = R - ball; r = np.maximum(R, ball) + np.maximum(.006 - np.abs(x), 0) ** 2 / .024 + self.LID_RISE[k] * self.face["size"]
                else:
                    r = np.where(hit, ball, R - .006) + (.0004, -.0030)[-k - 1]
                n[w] = d; lift[w] = r / R - 1; fixed[w] = k <= self.LID_KEEP
        return n, lift, fixed

    def _on_eye(self, s, n, t):
        """Where rays from the head centre leave the eyeball grown by t."""
        ball = self.eyeball[s]; rr = ball["r"] + np.reshape(t, (-1, 1)); a = ((n / rr) ** 2).sum(1); b = (n * ball["c"] / rr ** 2).sum(1); d = b * b - a * (((ball["c"] / rr) ** 2).sum(1) - 1); return (d > 0) & (b > 0), (b + np.sqrt(np.maximum(d, 0))) / a

    # ---- landmarks on the base mesh
    def _landmarks(self):
        B, v = self.B, self.v0; b = B.group_verts("body"); self.eye = {}
        for s, g in (("L", "helper-l-eye"), ("R", "helper-r-eye")):
            c = v[B.group_verts(g)].mean(0); r = np.ptp(v[B.group_verts(g)], axis=0).mean() / 2
            L = self._eye_loops(c, s); h = [np.ptp(v[x][:, 2]) for x in L]; m = int(np.argmin(h))      # tightest loop: the lid edge
            P = v[L[m]]; sg = 1 if s == "L" else -1; o, i = int(np.argmax(P[:, 0] * sg)), int(np.argmin(P[:, 0] * sg)); n = P.shape[0]; L = [np.roll(x, -o) for x in L]; i = (i - o) % n; P = v[L[m]]
            if P[i // 2, 2] < P[(i + n) // 2, 2]:                        # walk over the upper lid first
                L = [np.r_[x[:1], x[:0:-1]] for x in L]; i = n - i
            th = np.r_[np.linspace(0, np.pi, i + 1)[:-1], np.linspace(np.pi, 2 * np.pi, n - i + 1)[:-1]]; self.eye[s] = dict(c=c, r=r, rings=L, margin=m, angle=th, theta=dict(zip(L[m].tolist(), np.where(th > np.pi, th - 2 * np.pi, th))))
            inside = set(L[m - 3].tolist()); front = [int(q) for q in L[m - 4]]; stop = set(L[m - 2].tolist())
            while front:
                inside.update(front); front = list({int(k) for q in front for k in self.nb[q]} - inside - stop)
            self.eye[s]["socket"] = np.array(sorted(inside))
        allv = v; bi = b
        def near(p):
            return bi[np.argmin(np.linalg.norm(allv[bi] - np.asarray(p), axis=1))]
        face = bi[(np.abs(v[bi][:, 0]) < 2e-3) & (v[bi][:, 2] > self.eye["L"]["c"][2] - .14) & (v[bi][:, 1] < self.eye["L"]["c"][1])]
        fz = v[face]; self.nose_tip = int(face[np.argmin(fz[:, 1])])
        # lips: the two midline points that separate most in the 'mouth-open' shape
        mo = B.delta("expr/mouth-open"); low = face[fz[:, 2] < v[self.nose_tip][2] - .008]
        order = low[np.argsort(v[low][:, 2])]; self.lip_up = self.lip_dn = None
        front = [i for i in order if v[i][1] < v[low][:, 1].min() + .012]
        dz = mo[front][:, 2]; k = int(np.argmax(np.diff(dz))); self.lip_dn, self.lip_up = int(front[k]), int(front[k + 1])
        self.chin = int(low[np.argmin(v[low][:, 2] * .6 + v[low][:, 1])]); self._mouth_loops()
        M = self.mouth; line = M["rings"][M["line"]]; self.contact = line; self.corner = {"L": int(line[0]), "R": int(line[np.argmin(np.abs(M["angle"] - np.pi))])}

    # ---- head fit
    def _fit_head(self):
        B, v, f = self.B, self.v0, self.face; b = B.group_verts("body"); W = B.weights; wb = B.weight_bones
        ec = (self.eye["L"]["c"] + self.eye["R"]["c"]) / 2
        self.hc = hc = np.array([0, ec[1] + .062, ec[2] + .012])
        head = [i for i, n in enumerate(wb) if not any(n.startswith(k) for k in (
            "spine", "clav", "shoulder", "upperarm", "lowerarm", "wrist", "finger", "metacarpal", "pelvis", "upperleg", "lowerleg",
            "foot", "toe", "root", "breast", "neck01", "neck02"))]
        hw = W[:, head].sum(1); hw = np.where(np.arange(len(v)) >= 13380, (v[:, 2] > ec[2] - .12) * 1., hw)
        self.head_w = hw = np.clip(hw, 0, 1)
        d = v - hc; r = np.linalg.norm(d, axis=1); u = d / np.maximum(r, 1e-9)[:, None]
        # smooth base radius: broad average of the outer surface, ignoring sockets, ears and the inside of the mouth
        out = b[hw[b] > .9]; az, el = angles(u[out]); ear = (np.abs(np.abs(az) - 1.72) < .38) & (np.abs(el + .12) < .42); q = out[~ear]
        key = np.round(np.stack(angles(u[q]), 1) / .10).astype(int); mx = {}
        for i, k in zip(q, map(tuple, key)):
            if k not in mx or r[i] > r[mx[k]]:
                mx[k] = i
        shell = np.array(list(mx.values())); self._sd, self._sr = u[shell], r[shell]
        # landmark pairs: base direction -> designed direction
        src, dst = [], []
        def pair(i, D):
            src.append(u[i]); dst.append(D)
        for s, sg in (("L", 1), ("R", -1)):
            E = self.eye[s]
            for k, step in ((0, 1), (3, 2), (self.LID_KEEP, 1), (8, 2)):
                for i, D in list(zip(E["rings"][E["margin"] + k], self.lid_loop(s, k)))[::step]:
                    pair(int(i), D)
        A, E_ = angles(u); no = self.nose_tip; ne = E_[no]
        tip = np.array([i for i in b if abs(A[i]) < .24 and abs(E_[i] - ne) < .15 and r[i] > np.interp(.0, [0, 1], [0, 1]) + self._base_r(u[i:i + 1])[0] * 1.03])
        self.nose_set = tip
        for i in tip[::4]:
            pair(i, direction(A[i] * f["nose_scale"], f["nose_el"] + (E_[i] - ne) * f["nose_scale"]))
        me = (E_[self.lip_up] + E_[self.lip_dn]) / 2; mw = (abs(A[self.corner["L"]]) + abs(A[self.corner["R"]])) / 2; self._mw_base = mw
        mo = B.delta("expr/mouth-protusion"); lips = b[np.linalg.norm(mo[b], axis=1) > .0100]
        lips = lips[(np.abs(E_[lips] - me) < .12) & (np.abs(A[lips]) < mw * 1.2) & (r[lips] > self._base_r(u[lips]) * .97)]; self.lips = lips
        for k in (0, 4, 8):
            for i, D in list(zip(self.mouth["rings"][min(self.mouth["line"] + k, len(self.mouth["rings"]) - 1)], self.lip_loop(k)[0]))[::2]:
                pair(int(i), D)
        pair(self.chin, direction(0, f["chin_el"]))
        for sg in (1, -1):
            ei = b[(hw[b] > .9) & (np.abs(A[b] * sg - 1.72) < .34) & (np.abs(E_[b] + .10) < .40) & (r[b] > self._base_r(u[b]) * 1.06)]
            ca, ce = A[ei].mean(), E_[ei].mean()
            for i in ei[::6]:
                pair(i, direction(sg * f["ear_az"] + (A[i] - ca) * f["ear_scale"], f["ear_el"] + (E_[i] - ce) * f["ear_scale"]))
            self.__dict__.setdefault("ears", []).append(ei)
            for a_, e_, ta, te in ((.40, .62, .40, .74), (.9, .55, .9, .62), (1.0, -.35, 1.0, -.40), (.62, -.62, .66, -.66)):
                src.append(direction(sg * a_, e_)); dst.append(direction(sg * ta, te))
            for a_, e_ in ((2.5, 0), (2.5, .6), (2.3, -.5), (1.5, .9), (3.0, -.2)):
                src.append(direction(sg * a_, e_)); dst.append(direction(sg * a_, e_))
        for e_, te in ((.55, .60), (1.0, 1.05)):
            src.append(direction(0, e_)); dst.append(direction(0, te))
        src.append(direction(0, pi_2)); dst.append(direction(0, pi_2))
        src, dst = np.array(src), np.array(dst); _, ui = np.unique(np.round(src, 5), axis=0, return_index=True); src, dst = src[ui], dst[ui]
        self._warp = RBFInterpolator(src, dst - src, kernel="thin_plate_spline", smoothing=2e-5, degree=1)
        # relief gain per region
        g = np.full(len(v), f["relief"]); near = lambda idx, rad: np.exp(-(cKDTree(u[idx]).query(u)[0] / rad) ** 2)
        bridge = np.exp(-(A / .36) ** 4) * smoothstep(ne - .20, ne - .06, E_) * smoothstep(ne + .80, ne + .55, E_); g = mix(g, .03, bridge)      # no adult nose bridge or creases
        g = mix(g, f["nose_relief"], near(tip, .10));
        g = np.where(np.arange(len(v)) >= 13380, 1., g); inside = (r < self._base_r(u) * .93) & (np.abs(A) < 1.0); self._gain = np.where(inside, 1.0, g)
        self._src, self._dst = src, dst; self.eyeball = {}
        for s, sg in (("L", 1), ("R", -1)):
            dirn = direction(sg * f["eye_az"], f["eye_el"]); R0 = skull_radius(dirn[None], f["skull"])[0]
            self.eyeball[s] = dict(c=dirn * (R0 - f["eye_depth"]), r=np.array(f["eye_radii"]), dir=dirn)

    def _base_r(self, u):
        out = np.empty(len(u))
        for k in range(0, len(u), 4000):
            c = u[k:k + 4000] @ self._sd.T; w = np.exp((c - 1) / .022) + 1e-12; out[k:k + 4000] = (w @ self._sr) / w.sum(1)
        return out

    def head_map(self, p, idx):
        """Map points given in base space (vertex ids idx, for the relief gain) to the stylised head space."""
        d = p - self.hc; r = np.linalg.norm(d, axis=1); u = d / np.maximum(r, 1e-9)[:, None]
        n = unit(u + self._warp(u)); rel = r / self._base_r(u); g = self._gain[idx]; n, lift, fixed = self._set_lids(n, g * (rel - 1), idx); n, lift, fixed = self._set_lips(n, lift, idx, fixed); n, lift, mid = self._relax_midface(n, lift, idx, fixed); n, lift = self._relax_ears(n, lift, idx); n, lift = self._even_out(n, lift, idx, fixed); n, lift = self._unfold(n, lift, idx, fixed); n = self._round_jaw(n)
        a, e = angles(n); f = self.face; q = (a / f["nose_size"]) ** 2 + ((e - f["nose_el"]) / (f["nose_size"] * .88)) ** 2
        button = f["nose_button"] * np.exp(-np.maximum(q, 0) ** 1.35 * .62) * ((rel > .93) | mid)
        out = n * (skull_radius(n, f["skull"]) * (1 + lift + button))[:, None]
        return self._wrap_lids(out, idx)

    @staticmethod
    def _round_jaw(n, start=-.44):
        """The skin of the base head stops at the jaw bone. Below it the neck begins, which would pull a cartoon head into a cone.
        This stretches the head skin around the underside, so the cheeks stay full and the head closes like a ball above the neck."""
        a, e = angles(n); ax = np.abs(a); jaw = np.interp(ax, [0, .31, .62, .93, 1.24, 1.55, 1.86, 2.17, 2.48, np.pi], [-1.24, -1.23, -1.16, -1.06, -.93, -.75, -.62, -.60, -.66, -.62])
        goal = np.interp(ax, [0, .6, 1.2, 1.9, 2.6, np.pi], [-1.25, -1.24, -1.22, -1.17, -1.10, -1.08]); t = (start - e) / (start - jaw); low = e < start
        e2 = np.where(t < 1, start + (goal - start) * (t + .0 * t), goal + (e - jaw) * (-pi_2 - goal) / (-pi_2 - jaw)); return np.where(low[:, None], direction(a, np.maximum(e2, -pi_2)), n)

    def _edge_weights(self):
        """Mean-value weight of every edge, both directions, from the shape of the base head. Always positive, so a stretched sheet cannot fold."""
        if not hasattr(self, "_mvw"):
            B, v = self.B, self.v0; q = B.faces[B.group_faces("body")]; I, J, W = [], [], []
            for k in range(4):
                i, a, b = q[:, k], q[:, (k + 1) % 4], q[:, (k + 3) % 4]; ea, eb = v[a] - v[i], v[b] - v[i]; la, lb = np.linalg.norm(ea, axis=1) + 1e-9, np.linalg.norm(eb, axis=1) + 1e-9
                c = np.clip((ea * eb).sum(1) / la / lb, -.995, .995); tn = np.sqrt((1 - c) / (1 + c)); I += [i, i]; J += [a, b]; W += [tn / la, tn / lb]
            self._mvw = np.concatenate(I), np.concatenate(J), np.concatenate(W)
        return self._mvw

    def _membrane(self, n, lift, idx, reg):
        """Directions and relief inside a region, solved as a sheet stretched between its edges."""
        from scipy.sparse import coo_matrix
        from scipy.sparse.linalg import splu
        at = np.full(len(self.v0), -1); at[idx] = np.arange(len(idx)); loc = np.full(len(idx), -1); w = np.nonzero(reg)[0]; loc[w] = np.arange(len(w)); I, J, V = self._edge_weights(); i, j = at[I], at[J]; ok = (i >= 0) & (j >= 0); i, j, V = i[ok], j[ok], V[ok]
        ok = loc[i] >= 0; i, j, V = loc[i[ok]], j[ok], V[ok]; X = np.concatenate([n, lift[:, None]], 1); deg = np.bincount(i, V, len(w)); ins = loc[j] >= 0
        A = coo_matrix((np.r_[deg, -V[ins]], (np.r_[np.arange(len(w)), i[ins]], np.r_[np.arange(len(w)), loc[j[ins]]])), shape=(len(w),) * 2).tocsc()
        b = np.stack([np.bincount(i[~ins], V[~ins] * X[j[~ins], k], len(w)) for k in range(4)], 1); X[w] = splu(A).solve(b); return unit(X[:, :3]), X[:, 3]

    def _even_out(self, n, lift, idx, fixed, rounds=8, slide=.5):
        """Spaces the skin evenly between the designed loops. Long thin patches keep their shape: neighbours that are close count more."""
        at = np.full(len(self.v0), -1); at[idx] = np.arange(len(idx)); I, J, _ = self._edge_weights(); i, j = at[I], at[J]; ok = (i >= 0) & (j >= 0); i, j = i[ok], j[ok]; free = (~fixed & (idx < 13380) & (self._gain[idx] < .9))[:, None]; X = np.concatenate([n, lift[:, None]], 1)
        V = 1 / (((n[i] - n[j]) ** 2).sum(1) + 4e-5); deg = np.bincount(i, V, len(idx)) + 1e-12
        for _ in range(rounds):
            M = np.stack([np.bincount(i, V * X[j, k], len(idx)) for k in range(4)], 1) / deg[:, None]; X = np.where(free, X + slide * (M - X), X); X[:, :3] = unit(X[:, :3])
        return X[:, :3], X[:, 3]

    def _unfold(self, n, lift, idx, fixed, tries=60):
        """Finds patches of skin that lie upside down and spreads them, with their neighbours, until they lie flat."""
        B = self.B; at = np.full(len(self.v0), -1); at[idx] = np.arange(len(idx)); q = at[B.faces[B.group_faces("body")]]; q = q[(q >= 0).all(1)]; hidden = np.isin(idx, np.concatenate([E["socket"] for E in self.eye.values()] + [self.mouth_in])); q = q[(~hidden[q]).all(1) & (idx[q] < 13380).all(1)]; e = angles(n)[1]; q = q[(e[q] > -1.05).all(1)]
        I = np.concatenate([q[:, k] for k in range(4)] * 2); J = np.concatenate([q[:, (k + 1) % 4] for k in range(4)] + [q[:, (k + 3) % 4] for k in range(4)]); deg = np.bincount(I, minlength=len(idx)) + 1e-12; X = np.concatenate([n, lift[:, None]], 1)
        for _ in range(tries):
            P = X[:, :3][q]; m = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); up = (m * P.mean(1)).sum(1); side = np.minimum.reduce([(np.cross(P[:, (k + 1) % 4] - P[:, k], P[:, (k + 3) % 4] - P[:, k]) * P[:, k]).sum(1) for k in range(4)]); bad = (up <= 0) | (side < 0)
            if not bad.any():
                break
            on = np.zeros(len(idx), bool); on[q[bad]] = True
            for _ in range(2):
                on[I[on[J]]] = True
            on &= ~fixed; M = np.stack([np.bincount(I, X[J, k], len(idx)) for k in range(4)], 1) / deg[:, None]; X[on] += .5 * (M[on] - X[on]); X[:, :3] = unit(X[:, :3])
        self.folds = int(bad.sum()); return X[:, :3], X[:, 3]

    def _relax_ears(self, n, lift, idx):
        """Smooths the sculpted ears away: cartoon ears are separate, designed parts (see face.ear_geo)."""
        s = set(np.concatenate(self.ears).tolist())
        for _ in range(3):
            s |= {t for q in s for t in self.nb.get(q, ())}
        return self._membrane(n, lift, idx, np.isin(idx, list(s)) & (idx < 13380))

    def _relax_midface(self, n, lift, idx, fixed):
        """Replace the sculpted adult nose, nostrils and tear troughs with a smooth, evenly spaced surface.

        Directions and relief inside the region are solved as a membrane stretched between the eyelids, cheeks and lip."""
        f = self.face; a, e = angles(n); top, side = f["eye_el"] + .10, max(f["eye_az"] - f["eye_w"] - .02, .16); reg = (idx < 13380) & (np.abs(a) < side + .20 * smoothstep(top, f["nose_el"] - .02, e)) & (e > f["mouth_el"] - .02) & (e < top)
        near = fixed.copy(); at = np.full(len(self.v0), -1); at[idx] = np.arange(len(idx)); near[at[np.concatenate([r for E in self.eye.values() for r in E["rings"][E["margin"]:E["margin"] + 9]])]] = True; reg &= ~near; self._mid = set(idx[reg].tolist()); return *self._membrane(n, lift, idx, reg), reg

    def _wrap_lids(self, out, idx, shut=(0., 0.)):
        """Keep eyelid skin outside the eyeball, however far the lid is closed."""
        pos = getattr(self, "_pos", None)
        if pos is None or len(self._pos_idx) != len(idx):
            self._pos_idx = idx; pos = self._pos = {int(i): k for k, i in enumerate(idx)}
        if not hasattr(self, "_lid_sets"):                          # which vertices are lid edge, socket or open skin, once per head
            self._lid_sets = {}
            for s in "LR":
                E = self.eye[s]; m = E["margin"]; k_of = np.full(len(idx), 99)
                for k, ring in enumerate(E["rings"]):
                    for i in ring:
                        if int(i) in pos:
                            k_of[pos[int(i)]] = min(k_of[pos[int(i)]], k)
                self._lid_sets[s] = k_of - m
        t_ = self.face["lid"]
        for s, b in zip("LR", shut):
            k = self._lid_sets[s]; far = np.linalg.norm(out, axis=1); n = out / far[:, None]; hit, s_ = self._on_eye(s, n, t_ * np.where(k < -1, -.6, np.where(k < 0, .09, .60 + 1.1 * b * np.clip(k, 0, 2) / 2)))
            want = np.where(k >= 0, np.maximum(far, s_), s_); use = hit & (k >= -3); out = np.where(use[:, None], n * want[:, None], out)   # along the line from the head centre
        return out

    # ---- body proportions
    PARTS = dict(torso=("spine", "root", "pelvis", "breast"), arm=("upperarm", "lowerarm"), hand=("wrist", "finger", "metacarpal"),
                 leg=("upperleg", "lowerleg"), foot=("foot", "toe"), neck=("neck",), shoulder=("clavicle", "shoulder"))

    def build(self, body=None):
        """Assemble head and body into one skin. Fills self.rest (vertices) and self.joint (bone -> (head, tail))."""
        B, v = self.B, self.vb; spec = {**BODY_DEFAULTS, **(body or {})}; bones = B.bones; mp = {}
        def pt(j):
            return v[B.joints[j]].mean(0)
        def part(b):
            return next((spec[k] for k, pre in self.PARTS.items() if b.startswith(pre)), (1., 1.))
        def fit(b):
            if b in mp:
                return mp[b]
            d = bones[b]; h, t = pt(d["head"]), pt(d["tail"]); a, r = part(b); ax = unit(t - h)
            L = r * np.eye(3) + (a - r) * np.outer(ax, ax); par = d["parent"]
            h2 = h if not par else fit(par)[1] + (h - fit(par)[0]) @ fit(par)[2].T
            mp[b] = (h, h2, L); return mp[b]
        for b in bones:
            fit(b)
        W = B.weights; tot = np.zeros((len(v), 3))
        for k, b in enumerate(B.weight_bones):
            w = W[:, k]; i = np.nonzero(w)[0]; h, h2, L = mp[b]; tot[i] += w[i, None] * (h2 + (v[i] - h) @ L.T)
        ws = W.sum(1); miss = ws < 1e-4; tot = np.where(miss[:, None], v, tot / np.maximum(ws, 1e-4)[:, None])
        body_v = tot; b = B.group_verts("body"); floor = body_v[b][:, 2].min(); nk = mp["head"]
        # scale so that feet stand on the floor and the skull sits on the neck
        top = skull_radius(np.array([[0, 0, 1.]]), self.face["skull"])[0]; low = skull_radius(unit(np.array([[0, .25, -1.]])), self.face["skull"])[0]
        head_z = spec["height"] - top; neck_top = head_z - low * .82; k = neck_top / (nk[1][2] - floor); self.body_scale = k
        def place(p):
            q = (np.asarray(p, float) - np.array([0, nk[1][1], floor])) * k; q[..., 1] += .015; return q
        body_v = place(body_v); self.head_origin = np.array([0, 0, head_z])
        # head weight: skull and face bones only, softened over the throat
        face_b = [i for i, n in enumerate(B.weight_bones) if n == "head" or n == "jaw" or n.split("0")[0].split(".")[0] in (
            "levator", "oculi", "orbicularis", "oris", "risorius", "special", "temporalis", "tongue", "eye")]
        hw = np.clip(W[:, face_b].sum(1), 0, 1); hw[13380:] = (self.v0[13380:, 2] > self.hc[2] - .12)
        nbl = [np.fromiter(self.nb[i], int) for i in b]; own = np.repeat(np.arange(len(b)), [len(x) for x in nbl]); oth = np.concatenate(nbl); deg = np.bincount(own)
        for _ in range(14):
            hw[b] = .5 * hw[b] + .5 * np.bincount(own, hw[oth]) / deg
        hw = smoothstep(.06, .94, hw); self.hw = hw; i = np.nonzero(hw > 0)[0]; self.head_idx = i
        self.body_v = body_v; self.head_rest = self._full_cheeks(self.head_map(self.v0[i], i), i); self.rest = body_v.copy()
        self.rest[i] = mix(body_v[i], self.head_rest + self.head_origin, hw[i, None])
        self.bone_joint = {n: (place(mp[n][1]), place(mp[n][1] + (pt(bones[n]["tail"]) - mp[n][0]) @ mp[n][2].T)) for n in bones}
        return self

    def _full_cheeks(self, p, idx, to=.996):
        """Fills the adult hollow beside the nose. Left in, the upper lip stands out as a ledge that catches the light like a moustache."""
        r = np.linalg.norm(p, axis=1); n = p / r[:, None]; az, el = angles(n); R = skull_radius(n, self.face["skull"]); rel = r / R; me = self.face["mouth_el"]; a = np.abs(az)
        w = smoothstep(.075, .17, a) * smoothstep(.72, .50, a) * smoothstep(-.13, -.25, el) * smoothstep(me - .02, me + .06, el) * (idx < 13380) * (rel > .90); return n * (R * (rel + w * np.maximum(to - rel, 0)))[:, None]

    def surface(self, az, el, off=0.):
        """Points on the designed head (head space), pushed out by off metres. Used to place hair, brows and ears."""
        n = direction(az, el); return n * (skull_radius(n.reshape(-1, 3), self.face["skull"]).reshape(n.shape[:-1]) + off)[..., None]

    # ---- face shapes, made directly on the cartoon face
    def _prepare_shapes(self):
        i = self.head_idx; p = self.head_rest; r = np.linalg.norm(p, axis=1); n = p / r[:, None]; f = self.face
        self._n, self._rel = n, r / skull_radius(n, f["skull"]); az, el = angles(n); self._az, self._el = az, el
        inv = {int(q): k for k, q in enumerate(i)}; me = f["mouth_el"]
        mw = self.mouth_half = (abs(az[inv[self.corner["L"]]]) + abs(az[inv[self.corner["R"]]])) / 2
        # upper (+1) or lower (-1) side of the mouth: walk over the mesh from each lip without crossing the corners' line
        side = np.where(el > me, 1., -1.); inner = self._rel < .93; cu, cd = [self.lip_up], [self.lip_dn]; owner = {self.lip_up: 1., self.lip_dn: -1.}
        block = set(self.corner.values()); front = [self.lip_up, self.lip_dn]
        while front:
            nx = []
            for q in front:
                for t in self.nb[q]:
                    k = inv.get(int(t))
                    if k is not None and t not in owner and t not in block and abs(az[k]) < mw * 1.7 and abs(el[k] - me) < .16:
                        owner[t] = owner[q]; nx.append(t)
            front = nx
        for q, s in owner.items():
            side[inv[int(q)]] = s
        M = self.mouth
        for k in range(-3, 9):
            if 0 <= M["line"] + k < len(M["rings"]):
                for q, a_ in zip(M["rings"][M["line"] + k], M["angle"]):
                    side[inv[int(q)]] = 1. if 0 < a_ < np.pi - 1e-6 else -1.
        self._side = side; self._inv = inv; self._deep = np.clip((1 - self._rel) / .30, 0, 1)

    def _soften(self, daz, dele, drel, rounds=14):
        """Skin around the lips follows them elastically: the movement is evened out there, so singing leaves no hard folds. Lips stay exact."""
        if not hasattr(self, "_soft"):
            i = self.head_idx; x = np.abs(self._az) / self.mouth_half; y = self._el - self.face["mouth_el"] - self.face["mouth_curve"] * np.minimum(x, 1.3) ** 2; far = np.maximum(np.abs(y), .10 * np.maximum(x - 1.02, 0))
            w = smoothstep(.030, .085, far) * smoothstep(2.9, 1.7, x) * smoothstep(.42, .26, np.abs(y)) * (i < 13380) * (self._rel > .93); k = np.flatnonzero(w > 0); nb = [[self._inv[int(t)] for t in self.nb[i[q]] if int(t) in self._inv] for q in k]
            self._soft = k, w[k, None], np.concatenate([np.asarray(n) for n in nb]), np.repeat(np.arange(len(k)), [len(n) for n in nb]), np.array([len(n) for n in nb], float)[:, None]
        k, w, oth, own, deg = self._soft; d = np.stack([daz, dele, drel], 1)
        for _ in range(rounds):
            m = np.stack([np.bincount(own, d[oth, a], len(k)) for a in range(3)], 1) / deg; d[k] += .6 * w * (m - d[k])
        return self._az + d[:, 0], self._el + d[:, 1], self._rel + d[:, 2]

    def shape(self, **c):
        """Head vertices for a combination of face controls. All zero gives the rest face.

        open, wide, smile, frown, pucker, press, upper, funnel, chew: mouth. blinkL/R, squintL/R, wideL/R: lids.
        cheek: raised cheeks. sneer: nose wrinkle. puff: air in the cheeks.
        """
        if not hasattr(self, "_n"):
            self._prepare_shapes()
        g = lambda k: c.get(k, 0.); f = self.face; az, el = self._az.copy(), self._el.copy(); rel = self._rel.copy(); mw, me = self.mouth_half, f["mouth_el"]
        x = az / mw; y = el - me - f["mouth_curve"] * np.minimum(np.abs(x), 1.3) ** 2; up = self._side > 0; ax = np.abs(x); deep = self._deep
        corner = np.exp(-((ax - 1) / .55) ** 2 - (y / .15) ** 2) * np.sign(x); lipz = np.exp(-(y / .16) ** 2) * np.exp(-(np.maximum(ax - 1, 0) / .6) ** 2)
        arch = np.sqrt(np.clip(1 - np.minimum(ax, 1) ** 2, 0, 1)); fall_dn = np.exp(-(np.maximum(-y, 0) / .34) ** 2) * np.exp(-(np.maximum(ax - .9, 0) / .7) ** 2); fall_up = np.exp(-(np.maximum(y, 0) / .13) ** 2) * np.exp(-(np.maximum(ax - .9, 0) / .5) ** 2)
        daz, dele = np.zeros_like(az), np.zeros_like(el); drel = np.zeros_like(rel)
        o = g("open"); rnd = np.clip(g("funnel") + g("pucker"), 0, 1); bow = (1 - np.minimum(ax, 1) ** (3. - .9 * rnd)) ** (.52 + .06 * rnd)
        dele += np.where(up, (.055 + .075 * rnd) * o * arch * fall_up, -(.345 - .10 * rnd) * o * bow * fall_dn)
        daz += -.16 * mw * o * x * lipz * (1 - np.clip(g("wide") + g("smile"), 0, 1)) + g("wide") * .34 * mw * corner * 1.35
        sm = g("smile") - g("frown"); wing = np.clip(ax, 0, 1.9); room = f["eye_el"] - f["eye_h"] - me - .012; curve = np.where(y > 0, np.clip(1 - y / room, 0, 1), np.exp(-(y / .20) ** 2)) * np.exp(-(np.maximum(ax - 1.15, 0) / .40) ** 2)
        glad, sad = np.maximum(sm, 0), np.maximum(-sm, 0); dele += (glad * .082 * (np.minimum(ax, 1.12) ** 2 - .30) - sad * .125 * (np.minimum(ax, 1.12) ** 2 - .18)) * curve; daz += glad * .17 * mw * corner * 1.35          # a child's smile is round and small: corners pulled up high and wide look like a grin
        pk = g("pucker"); daz += -.48 * mw * pk * x * lipz; drel += pk * .085 * np.exp(-(ax / .9) ** 2 - (y / .09) ** 2) * (deep < .2)
        fn = g("funnel"); daz += -.36 * mw * fn * x * lipz; dele += fn * np.where(up, .055 * arch * fall_up, -.120 * arch * fall_dn); drel += fn * .055 * np.exp(-(ax / 1.) ** 2 - (y / .12) ** 2) * (deep < .2)
        dele += g("upper") * np.where(up, .060 * arch * fall_up, 0) - g("lower") * np.where(up, 0, .085 * arch * fall_dn)
        dele += g("press") * np.where(up, -.016, .016) * arch * np.exp(-(y / .06) ** 2); drel -= g("press") * .030 * np.exp(-(ax / 1.1) ** 2 - (y / .035) ** 2)
        dele += -.030 * g("tuck") * np.where(up, 0, -1.) * arch * np.exp(-(y / .07) ** 2)
        ck = np.exp(-((np.abs(az) - .50) / .23) ** 2 - ((el + .42) / .17) ** 2); drel += ck * (.060 * g("cheek") + .034 * np.maximum(sm, 0) + .090 * g("puff")); dele += ck * .045 * (g("cheek") + .5 * np.maximum(sm, 0))
        nz = np.exp(-(az / .16) ** 2 - ((el - f["nose_el"]) / .12) ** 2); dele += nz * .040 * g("sneer")
        br = np.exp(-((np.abs(az) - .40) / .30) ** 2 - ((el - .42) / .16) ** 2); dele += br * (.05 * g("browUp") - .045 * g("browDown")); drel += br * .015 * g("browDown")
        keep = 1 - .35 * deep; el2 = el + dele * keep; round_ = np.exp(-(np.maximum(ax - 1, 0) / .5) ** 2) * (np.abs(y) < .6); az2 = (az + daz * keep) * (1 + (np.cos(el) / np.maximum(np.cos(el2), .2) - 1) * 1.35 * round_); rel2 = rel + drel
        chin = np.exp(-(np.maximum(el2 + 1.05, 0) / .30) ** 2) * o * .030
        az2, el2, rel2 = self._soften(az2 - az, el2 - el, rel2 + chin - rel); n2 = direction(az2, el2); out = n2 * (skull_radius(n2, f["skull"]) * rel2)[:, None]
        # eyelids travel over the eyeball along their own loops
        for s, sg in (("L", 1), ("R", -1)):
            b, q, wd = g("blink" + s), g("squint" + s), g("wide" + s)
            if not (b or q or wd):
                continue
            E = self.eye[s]; m = E["margin"]
            for k in range(m - 3, m + 7):
                ks = [self._inv[int(t)] for t in E["rings"][k]]; a0 = (np.abs(az[ks]) - f["eye_az"]) * np.cos(f["eye_el"]); e0 = el[ks] - f["eye_el"]
                xn = np.clip(a0 / f["eye_w"], -1, 1); tilt = f["eye_tilt"] * xn; line = tilt + f["eye_h"] * f["blink_line"] * np.sqrt(np.clip(1 - xn ** 2, 0, 1)) ** 1.0
                w = np.clip(1 - max(k - m, 0) / 7, 0, 1) ** 1.15; upper = e0 >= tilt; thick = .012 * (1 if k >= m else .3)
                goal = np.where(upper, line + np.where(k > m, thick, -.018), line - thick * (k > m)); amt = np.where(upper, b + .30 * q, b + .55 * q)
                e1 = e0 + (goal - e0) * np.clip(amt, 0, 1) * w + np.where(upper, .035, -.012) * wd * w * np.sqrt(np.clip(1 - xn ** 2, 0, 1))
                e1 = e1 - np.where(upper, .66 * b * 4 * b * max(1 - b, 0) * f["eye_h"] * xn * (1 - xn ** 2), 0) * w      # half-closed lids fall outwards: tired or tender, never sly
                n3 = direction(az[ks], f["eye_el"] + e1); out[ks] = n3 * (skull_radius(n3, f["skull"]) * rel2[ks])[:, None]
        return self._wrap_lids(out, self.head_idx, (g("blinkL"), g("blinkR")))

    def shape_delta(self, **c):
        """Offsets of every skin vertex for one face shape (what a Blender shape key stores)."""
        d = np.zeros_like(self.rest); i = self.head_idx
        if not hasattr(self, "_rest_shape"):
            self._rest_shape = self.shape()
        d[i] = (self.shape(**c) - self._rest_shape) * self.hw[i, None]; return d


pi_2 = np.pi / 2
