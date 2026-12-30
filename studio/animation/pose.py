"""Pose dials and the solver that turns them into bone rotations.

A pose is a vector of named dials (see DIALS). The first group is shared with the original Beep Beep dance library, so
those moves still work; the second group adds what the new rig can do (fingers, elbows, lids, brows, visemes).
Distances for hands are in arm lengths from the shoulder, everything else in metres and radians.
"""
import numpy as np
from ..core.mathx import Rx, Ry, Rz, align, rot_axis, smoothstep, unit

LEGACY = ("z spin lean pitch sq hx hy hz hrz cx cy cz nx ny nz lx ly lz lt rx ry rz rt cl flx fly flz flp frx fry frz frp "
          "mo mw ms mr bl hp gx gz br ba fist wide").split()
EXTRA = ("rootx rooty lelb relb lcurl rcurl lthumb rthumb lspread rspread lpoint rpoint lpalm rpalm lwrist rwrist shrugl shrugr "
         "open smile frown wideM pucker funnel upper lower press tuck cheek sneer puff tongue blinkL blinkR squint browUp browDown browSad browAngry cover stretch").split()
DIALS = LEGACY + EXTRA; IX = {k: i for i, k in enumerate(DIALS)}
REST = np.zeros(len(DIALS))
for k_, v_ in dict(lx=.42, ly=.12, lz=-.84, rx=.42, ry=.12, rz=-.84, lcurl=.22, rcurl=.22, smile=.35).items():
    REST[IX[k_]] = v_


def pose(base=None, **k):
    v = (REST if base is None else base).copy()
    for n, x in k.items():
        v[IX[n]] = x
    return v


def from_legacy(v, blink=True):
    """Convert a 44-dial vector from the original dance library, translating its mouth and eye dials."""
    out = REST.copy(); out[:len(LEGACY)] = v; g = lambda n: out[IX[n]]
    out[IX["open"]] = np.clip(g("mo"), 0, 1) * .85; out[IX["smile"]] = np.clip(g("ms") * .8, -.2, 1); out[IX["wideM"]] = np.clip(g("mw") - .3, 0, 1) * .8; out[IX["funnel"]] = np.clip(g("mr"), 0, 1)
    out[IX["blinkL"]] = out[IX["blinkR"]] = max(np.clip(g("bl"), 0, 1), np.clip(g("hp"), 0, 1)); out[IX["cheek"]] = np.clip(g("hp"), 0, 1); out[IX["browUp"]] = np.clip(g("br"), 0, 1); out[IX["browAngry"]] = np.clip(-g("ba"), 0, 1); out[IX["browSad"]] = np.clip(g("ba"), 0, 1)
    out[IX["lcurl"]] = out[IX["rcurl"]] = np.clip(g("fist"), 0, 1) * .9 + .1; return out


def two_bone(a, b, l1, l2, pole):
    """Middle joint of a two-segment limb from a to b, bending towards pole. Returns (joint, reachable end)."""
    d = b - a; L = max(np.linalg.norm(d), 1e-6); n = d / L; M = (l1 + l2) * .998; m = abs(l1 - l2) + .01
    if L > M:
        L = M; b = a + n * M
    if L < m:
        L = m; b = a + n * m
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = np.sqrt(max(l1 * l1 - x * x, 0)); p = pole - n * (pole @ n); return a + n * x + unit(p) * h, b


def basis(z, x):
    z = unit(z); x = unit(x - z * (x @ z)); return np.stack([x, np.cross(z, x), z], 1)


class Poser:
    """Solves poses for one character. solve() returns rotations relative to the parent plus root placement."""

    def __init__(self, rig):
        self.rig = rig; J = self.J = rig.J; self.at = {b: np.asarray(J[b][0]) for b in rig.order}; self.arm, self.leg = {}, {}
        for s in "LR":
            a, e, w = self.at["upperarm." + s], self.at["forearm." + s], self.at["hand." + s]; self.arm[s] = (np.linalg.norm(e - a), np.linalg.norm(w - e)); self.leg[s] = tuple(np.linalg.norm(self.at[q] - self.at[p]) for p, q in ((f"thigh.{s}", f"shin.{s}"), (f"shin.{s}", f"foot.{s}")))
            wr = unit(J["middle1." + s][0] - w); side = unit(J["index1." + s][0] - J["pinky1." + s][0]); nr = unit(np.cross(wr, side)) * (1 if s == "L" else -1); setattr(self, "hand_rest_" + s, basis(wr, nr))   # z: fingers, x: palm normal
        self.head_radii = np.asarray(getattr(rig, "head_radii", (.31, .29, .33))); self.head_centre = np.asarray(getattr(rig, "head_centre", (0, 0, .25))); self.palm = getattr(rig, "palm", .020); self.head_pad = getattr(rig, "head_pad", 0.); self.eye = getattr(rig, "eye_at", (.40, .0)); self.hand_len = float(np.linalg.norm(self.at["middle1.L"] - self.at["hand.L"])) * 2.; self.stretch = dict(L=1., R=1.)
        self.skirt = sorted({b[:-1] for b in rig.order if b.startswith("skirt")}, key=lambda q: int(q[5:])); self.hair = [b for b in rig.order if b.startswith("pigtail")]
        self.extra = [b for b in rig.order if b.startswith(("quiff", "bun", "bangs"))]

    def solve(self, v, lag=None, reach=None):
        """v: dial vector. lag: (side, forward, up, yaw) offsets of soft parts from the spring simulation."""
        g = lambda k: float(v[IX[k]]); D, pos = {}, {}; at = self.at; par = self.rig.parent; q = np.zeros(4) if lag is None else lag
        sq = 1 + np.clip(g("sq"), -.4, .4); root = Rz(g("spin")) @ Ry(g("lean")) @ Rx(g("pitch")); hipd = np.array([g("hx"), -g("hy"), g("hz")])
        D["hips"] = Rz(g("hrz"))[:3, :3] @ Ry(-g("hx") * .7)[:3, :3]; pos["hips"] = at["hips"] + hipd
        Rc = (Rz(g("cz")) @ Rx(g("cx")) @ Ry(g("cy")))[:3, :3]
        def place(b):
            p = par[b]; pos[b] = pos[p] + D[p] @ (at[b] - at[p])
        def part(R, k):                                            # fraction k of rotation R
            a = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))
            if a < 1e-6:
                return np.eye(3)
            ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * np.sin(a)); return rot_axis(ax, a * k)[:3, :3]
        place("spine"); D["spine"] = part(D["hips"], .5) @ part(Rc, .5); place("chest"); D["chest"] = Rc; place("neck")
        Rn = (Rz(g("nz")) @ Rx(g("nx") + .10 * np.clip(q[2] * 6, -1, 1)) @ Ry(g("ny")))[:3, :3]; Rb = (Rz(g("cz") * .5) @ Rx(g("cx") * .4) @ Ry(g("cy") * .4))[:3, :3]
        D["neck"] = Rc @ part(Rc.T @ Rb @ Rn, .45); place("head"); D["head"] = Rb @ Rn
        for s, sg, k in (("L", 1, "l"), ("R", -1, "r")):
            la, lb = self.arm[s]; L = la + lb; sh = f"clavicle.{s}"; place(sh); t = np.array([sg * g(k + "x"), -g(k + "y"), g(k + "z")]); up = max(t[2], 0); fwd = max(t[1] * -1, 0)
            D[sh] = Rc @ (Ry(-sg * (.42 * smoothstep(-.1, 1., t[2]) + .5 * g("shrug" + k))) @ Rz(-sg * .22 * fwd))[:3, :3]; b = f"upperarm.{s}"; place(b); a = pos[b]
            goal = self._clear(pos["chest"] + Rc @ (at[b] - at["chest"]) + Rc @ (t * L), pos, D, s, sg, g("cl"))
            if reach and s in reach and reach[s][1] > 0:               # hand drawn to a point (body space)
                goal = goal + (reach[s][0] - goal) * reach[s][1]
            cov = float(np.clip(g("cover"), 0, 1)); Hd = D["head"]
            if cov > .01:                                              # both hands over the eyes, fingers up, palms to the face
                az, el = sg * self.eye[0] * .92, self.eye[1]; n_ = np.array([np.sin(az) * np.cos(el), -np.cos(az) * np.cos(el), np.sin(el)]); fing = unit(np.array([-sg * .28, -.10, 1.])); goal = goal + (pos["head"] + Hd @ (self.head_centre + n_ * (self.head_radii + .030) - fing * self.hand_len * .52) - goal) * cov
            far = np.linalg.norm(goal - a) / (L * .985); st = self.stretch[s] = float(np.clip(far, 1., 1 + .75 * np.clip(max(cov, g("stretch"), .5 * (self.head_pad > 0)), 0, 1))); la, lb = la * st, lb * st      # cartoon arms may grow a little to reach, and always to get round a thick hood
            pole = Rc @ np.array([sg * (.75 + .9 * g(k + "elb")), .45, -.60 + .70 * smoothstep(.35, .75, t[2])]); e, w = two_bone(a, goal, la, lb, pole)
            r1, r2 = unit(at[f"forearm.{s}"] - at[b]), unit(at[f"hand.{s}"] - at[f"forearm.{s}"]); d1, d2 = unit(e - a), unit(w - e)
            rn = unit(np.cross(r1, r2) + 1e-6 * np.array([0, 0, 1.])); hinge = np.cross(d1, d2); hinge = unit(hinge) if np.linalg.norm(hinge) > .04 else unit(np.cross(d1, -pole))
            if np.dot(np.cross(r1, r2), np.cross(r1, r2)) < 1e-6:
                rn = unit(np.cross(r1, [0, 1, 0]))
            A = lambda z, x: basis(z, x); D[b] = A(d1, hinge) @ A(r1, rn).T; f = f"forearm.{s}"; D[f] = A(d2, hinge) @ A(r2, rn).T
            ft = f"forearm_tw.{s}"; h = f"hand.{s}"; pos[f], pos[h] = e, w; fl = g(k + "wrist"); palm = g(k + "palm"); twist = g(k + "t")
            # neutral hand follows the forearm, palm turned towards the body when low and forward when raised
            want = unit(Rc @ np.array([-sg * (1 - .9 * smoothstep(-.2, .6, t[2])), -.35 - .9 * smoothstep(-.2, .6, t[2]), 0])); want = unit(want * (1 - abs(palm)) + (Rc @ np.array([0, 0, 1.])) * palm); X = basis(d2, want)
            X = X @ Rz(0)[:3, :3]; M = X @ Ry(fl)[:3, :3] @ Rx(sg * -.0)[:3, :3]; M = rot_axis(d2, sg * twist)[:3, :3] @ M
            if g("cl") > .01:
                C = basis(Rc @ np.array([-sg * .16, -.62, .77]), Rc @ np.array([-sg * 1., 0, 0])); U = M * (1 - g("cl")) + C * g("cl"); M = basis(U[:, 2], U[:, 0])
            if cov > .01:
                C = basis(Hd @ fing, Hd @ np.array([0, 1., 0])); U = M * (1 - cov) + C * cov; M = basis(U[:, 2], U[:, 0])
            D[h] = M @ getattr(self, "hand_rest_" + s).T; rel = D[f].T @ D[h]; tw = 2 * np.arctan2((np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]]) @ r2) / 2, 1 + np.trace(rel) * .5 + 1e-6) * .9
            tw = np.clip(tw, -2.4, 2.4); D[ft] = D[f] @ rot_axis(r2, tw * .55)[:3, :3]; D[f] = D[f] @ rot_axis(r2, tw * .22)[:3, :3]; D[f"upperarm_tw.{s}"] = D[b]
            # fingers
            ax = getattr(self, "hand_rest_" + s); curl_ax = np.cross(ax[:, 2], ax[:, 0]); cu, sp, pt, th = g(k + "curl"), g(k + "spread"), g(k + "point"), g(k + "thumb")
            for n, fi in enumerate(("index", "middle", "ring", "pinky")):
                c = cu + (0 if n == 0 else .9 * pt) * (1 - cu); c = min(c, 1) if not (n == 0 and pt > 0) else c * (1 - pt); fan = sg * (n - 1.4) * (.10 * sp + .02) * (1 - c)
                for j, amt in enumerate((1.15, 1.45, 1.0), 1):
                    nm = f"{fi}{j}.{s}"; prev = D[h] if j == 1 else D[f"{fi}{j - 1}.{s}"]; D[nm] = prev @ rot_axis(curl_ax, c * amt)[:3, :3] @ (rot_axis(ax[:, 0], fan)[:3, :3] if j == 1 else np.eye(3))
            for j in (1, 2, 3):
                nm = f"thumb{j}.{s}"; prev = D[h] if j == 1 else D[f"thumb{j - 1}.{s}"]; c = np.clip(cu * .75 + th, -.3, 1); D[nm] = prev @ rot_axis(ax[:, 2], sg * -.35 * c * (j == 1))[:3, :3] @ rot_axis(curl_ax, c * (.35 if j == 1 else .55))[:3, :3]
            # leg: ankle target on the ground plus offsets
            l1, l2 = self.leg[s]; th_ = f"thigh.{s}"; place(th_); fx, fy, fz, fp = (g("fl" + c_) if s == "L" else g("fr" + c_) for c_ in "xyzp"); an = at[f"foot.{s}"]; foot = np.array([an[0] + sg * fx, an[1] - fy, 0])
            pit = fp + g("pitch"); fz = max(fz, .145 * np.sin(pit) if pit > 0 else -.075 * np.sin(pit)); Rf = (Rz(g("hrz") * .3) @ Rx(fp))[:3, :3]; ankle = foot + np.array([0, 0, fz]) + Rf @ np.array([0, 0, an[2]])
            kn, end = two_bone(pos[th_], ankle, l1, l2, Rz(g("hrz") * .5)[:3, :3] @ np.array([sg * .30, -1., 0])); r1, r2 = unit(at[f"shin.{s}"] - at[th_]), unit(an - at[f"shin.{s}"]); d1, d2 = unit(kn - pos[th_]), unit(end - kn)
            hx = Rz(g("hrz") * .5)[:3, :3] @ np.array([1., 0, 0]); D[th_] = basis(d1, hx) @ basis(r1, np.array([1., 0, 0])).T; D[f"shin.{s}"] = basis(d2, hx) @ basis(r2, np.array([1., 0, 0])).T; D[f"foot.{s}"] = Rf; D[f"toe.{s}"] = Rf @ Rx(-np.clip(fp, 0, .6) * .6)[:3, :3]; setattr(self, "knee" + s, (pos[th_], kn, end))
        self._cloth(D, pos, v, q); self.pos, self.D = pos, D; return root, D, hipd, sq

    def _clear(self, goal, pos, D, s, sg, clap):
        """Hand target corrected so hands meet in a clap and stay outside the (large) cartoon head."""
        if clap > .01:                                          # palms meet on the body's centre line
            q = D["chest"].T @ (goal - pos["chest"]); q[0] += (sg * self.palm - q[0]) * min(clap, 1); goal = pos["chest"] + D["chest"] @ q
        r = self.head_radii + self.head_pad + self.arm[s][1] * .22; c = pos["head"] + D["head"] @ self.head_centre; q = D["head"].T @ (goal - c); k = np.linalg.norm(q / r)
        if k < 1:                                               # slide out sideways and forwards, keeping the height
            u = q / r; z = np.clip(u[2], -.98, .98); need = np.sqrt(1 - z * z); u = np.array([u[0] + sg * .55 * (1 - k), u[1] - .90 * (1 - k)]); goal = c + D["head"] @ np.array([*(u / max(np.linalg.norm(u), .05) * need * r[:2]), q[2]])
        return goal

    def _cloth(self, D, pos, v, q):
        """Skirt panels swing with the motion and are pushed out by the thighs; pigtails trail behind the head."""
        g = lambda k: float(v[IX[k]]); R0 = D["hips"]; n = len(self.skirt)
        for i, k in enumerate(self.skirt):
            a, b = k + "a", k + "b"; h, m = self.J[a]; t = self.J[b][1]; d = unit(np.array([t[0] - h[0], t[1] - h[1], 0])); rest = unit(t - h); L = np.linalg.norm(t - h); p0 = pos["hips"] + R0 @ (h - self.at["hips"])
            out = .55 * abs(q[3]) + .35 * np.clip(-q[2] * 2.2, -.35, .8) - (d @ np.array([q[0], q[1], 0])) * -1.5; axis = np.cross(rest, d)
            need = 0.
            for s in "LR":                                              # keep each panel in front of the nearest thigh and knee
                hip, kn, an = getattr(self, "knee" + s)
                for q_ in np.linspace(.25, 1., 5):
                    c = hip + (kn - hip) * q_ if q_ <= 1 else kn; rel = R0.T @ (c - p0); along = -rel[2]
                    if 0.02 < along < L * 1.05:
                        lat = rel - d * (rel @ d); lat[2] = 0; w = np.linalg.norm(lat); reach = rel @ d + .092 * (1 - (w / .21) ** 2) + .040 if w < .21 else -9; base_out = (t - h) @ d * along / L; need = max(need, np.arctan2(reach, along) - np.arctan2((t - h) @ d, -(t - h)[2]) if reach > base_out else 0)
            ang = np.clip(out, -.18, .9); ang = max(ang, need * 1.22); D[a] = R0 @ rot_axis(unit(axis), ang)[:3, :3]; D[b] = R0 @ rot_axis(unit(axis), ang * 1.0 + np.clip(out * .5, -.1, .4))[:3, :3]
        for b in self.hair:
            sg = 1 if b.endswith("L") else -1; D[b] = D["head"] @ (Rz(np.clip(q[3] * 1.2, -.8, .8)) @ Ry(np.clip(-q[0] * 4. - sg * q[2] * 4.5, -1., 1.)) @ Rx(np.clip(q[1] * 3, -.6, .6)))[:3, :3]
        for b in self.extra:
            D[b] = D["head"] @ (Ry(np.clip(-q[0] * 2.2, -.35, .35)) @ Rx(np.clip(q[1] * 2.2 - q[2] * 2.0, -.35, .35)))[:3, :3]
