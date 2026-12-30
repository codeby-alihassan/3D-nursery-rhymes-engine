"""Camera work: shot sizes that frame the cast automatically, moves timed in beats, focus and shake."""
import bpy
import math
import numpy as np
from mathutils import Matrix
from scipy.ndimage import gaussian_filter1d
from ..core.geo import link
from ..core.mathx import frame, smoothstep

# share of a character's height shown top to bottom, and where the frame centre sits on the body (0 = feet, 1 = top of head)
SIZES = dict(extreme_close=(.34, .73), close=(.56, .70), medium_close=(.72, .64), medium=(.90, .58), cowboy=(1.08, .54), full=(1.30, .50), wide=(1.95, .55), establishing=(4.6, .95))
HEIGHTS = dict(worm=-14, low=-6, eye=3, high=13, very_high=28, top=62); LENS = dict(extreme_close=75, close=65, medium_close=58, medium=52, cowboy=48, full=45, wide=38, establishing=30)
MOVES = ("static", "push", "pull", "truck_left", "truck_right", "pan_left", "pan_right", "orbit_left", "orbit_right", "crane_up", "crane_down", "reveal", "whip_in", "bounce")
SENSOR = 36.


class Shot:
    """spec: size, on (names), yaw, height (name or degrees), move, amount, lens, fstop, handheld, offset=(right, up) as a share of the frame, ease.
    target: a fixed point instead of the people; to: where the target has moved to near the end of the shot. dolly: nearer (<1) or further away (>1); two numbers change it along the way."""

    def __init__(self, spec, people, aspect=16 / 9, ground=0.):
        self.s = s = dict(size="full", yaw=0., height="eye", move="static", amount=1., handheld=0., offset=(0, 0), fstop=None, on=None, follow=.6, ease="smooth", dolly=1.); bad = set(spec) - set(s) - {"lens", "to", "target"}
        if bad:
            raise KeyError(f"unknown camera option(s) {sorted(bad)}")
        s.update(spec); self.people, self.aspect = people, aspect
        if s["size"] not in SIZES or s["move"] not in MOVES:
            raise KeyError(f"unknown size or move: {s['size']}, {s['move']}. Sizes: {', '.join(SIZES)}. Moves: {', '.join(MOVES)}")

    def frame_people(self, i):
        """Positions, heights and half widths of the people in this shot at frame i."""
        P = [q for n, q in self.people.items() if self.s["on"] is None or n in self.s["on"]]; w = np.array([q["world"][min(i, len(q["world"]) - 1)] for q in P]); h = np.array([q["height"] for q in P]); size = SIZES[self.s["size"]][0]; r = np.array([q.get("radius") or q["height"] * (.31 if size < 1 else .42) for q in P]); return w, h, r

    def at(self, i, n, t=0., beat=0.):
        """Camera position, target, lens, focus distance and roll for frame i of n."""
        s = self.s; u = i / max(n - 1, 1); e = u if s["ease"] == "linear" else u * u * (3 - 2 * u); a = s["amount"]; size, body = SIZES[s["size"]]; lens = s.get("lens", LENS[s["size"]]); yaw = s["yaw"]; pit = HEIGHTS.get(s["height"], s["height"]) if isinstance(s["height"], str) else s["height"]
        if self.people and s.get("target") is None:
            w0, h, r = self.frame_people(0); w1, _, _ = self.frame_people(i); k = s["follow"]; w = w0 * (1 - k) + w1 * k; fl = np.array([q.get("floor", -9.) for n, q in self.people.items() if s["on"] is None or n in s["on"]]); w[:, 2] = np.maximum(w[:, 2], fl); H = h.max(); yr = math.radians(s["yaw"]); rt, fw = np.array([math.cos(yr), math.sin(yr)]), np.array([math.sin(yr), -math.cos(yr)]); pa, pb = w[:, :2] @ rt, w[:, :2] @ fw; am, bm = ((pa - r).min() + (pa + r).max()) / 2, pb.mean(); rise = max([float(q.get("rise", 0.)) for n, q in self.people.items() if s["on"] is None or n in s["on"]] + [0.]) if size >= 1 else 0.; xy = rt * am + fw * bm; c = np.array([*xy, w[:, 2].min() + H * body + rise * .45]); span = H * size + rise * .9; near = (pb - bm).max() if size >= .9 else 0.; wide = [(pb - bm, np.abs(pa - am) + r)]
        else:
            c = np.asarray(s.get("target") or (0, 0, .8), float); c = c + (np.asarray(s["to"], float) - c) * smoothstep(.22, .72, u) if s.get("to") is not None else c; span, wide, H, near = 1.4 * size, [(np.zeros(1), np.full(1, .5))], 1.4, 0.
        tanv = SENSOR / self.aspect / 2 / lens; tanh = SENSOR / 2 / lens; d = max(span / 2 / tanv + near, float((wide[0][0] + wide[0][1] * 1.06 / tanh).max())) * (s["dolly"] if np.isscalar(s["dolly"]) else s["dolly"][0] + (s["dolly"][1] - s["dolly"][0]) * smoothstep(.22, .72, u)); m = s["move"]; side = up = 0.; ty = 0.
        if m == "push":
            d *= 1 + .22 * a * (1 - e)
        elif m == "pull":
            d *= 1 + .30 * a * e
        elif m in ("truck_left", "truck_right"):
            side = (1 if m[-1] == "t" and m.endswith("right") else -1) * a * .16 * d * (e - .5)
        elif m in ("pan_left", "pan_right"):
            ty = (1 if m.endswith("right") else -1) * a * .14 * d * (e - .5)
        elif m in ("orbit_left", "orbit_right"):
            yaw += (1 if m.endswith("right") else -1) * a * 26 * (e - .5)
        elif m in ("crane_up", "crane_down"):
            q = e if m == "crane_up" else 1 - e; pit += a * 20 * q - 3; d *= 1 + .18 * a * q
        elif m == "reveal":                          # starts tight, opens fast on the surprise
            q = 1 - (1 - min(u * 1.9, 1)) ** 3; d *= 1 - .52 * a * (1 - q)
        elif m == "whip_in":
            q = 1 - (1 - min(u * 5, 1)) ** 3; yaw += -38 * a * (1 - q)
        elif m == "bounce":
            x = beat % 1.; d *= 1 - .035 * a * (math.exp(-4. * x) * smoothstep(0, .22, x) * 1.6 + math.exp(-4. * (x + 1)))
        y, p = math.radians(yaw), math.radians(pit); D = np.array([math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)]); R = np.array([math.cos(y), math.sin(y), 0]); off = s["offset"]; tgt = c - R * off[0] * d * SENSOR / lens - np.array([0, 0, off[1] * d * 2 * tanv]) + R * ty; pos = c + D * d + R * side - R * off[0] * d * SENSOR / lens - np.array([0, 0, off[1] * d * 2 * tanv]); tgt = tgt + R * side * .55
        if s["handheld"]:
            k = s["handheld"] * d * .006; z = lambda q: math.sin(t * 1.9 + q) + .6 * math.sin(t * 3.3 + q * 2.1) + .3 * math.sin(t * 5.7 + q * 1.3); pos = pos + R * z(0) * k + np.array([0, 0, z(2.) * k]); tgt = tgt + R * z(4.) * k * .6 + np.array([0, 0, z(6.) * k * .6])
        pos[2] = max(pos[2], .14 + (min(max(q["world"][0][2], q.get("floor", -9.)) for q in self.people.values()) if self.people else 0)); return pos, tgt, lens, float(np.linalg.norm(c - pos)), 0.

    def faces(self, i, pos, axis):
        """Distances from the camera, along its axis, to the front of every face in the shot at frame i."""
        if not self.people or self.s.get("target") is not None:
            return None
        w, h, _ = self.frame_people(i); P = w + np.stack([0 * h, 0 * h, h * .78], 1); return (P - pos) @ axis - h * .19

    @staticmethod
    def blur(d, s, lens, n, width=1920):
        """Blur of a point at distance d (m) when the lens is focused at s: diameter in pixels of a picture this wide."""
        f = lens / 1000; return f * f / n * np.abs(d - s) / (d * (s - f)) * 1000 / SENSOR * width

    def focus_pull(self, A, PP, GG):
        """Focus distance for each frame and one f-stop for the shot: the eyes stay crisp, everything behind may melt away."""
        F, need = [], 0.
        for i, (_, _, lens, f, _) in enumerate(A):
            ax = GG[i] - PP[i]; ax = ax / np.linalg.norm(ax); z = self.faces(i, PP[i], ax)
            if z is None or z.min() < .2:
                F.append(f); continue
            a, b = z.min() - .02, z.max() + .14; s = 2 * a * b / (a + b); F.append(s); need = max(need, float(max(self.blur(a, s, lens, 1.), self.blur(b, s, lens, 1.))) / 1.6)
        return np.array(F), need

    def bake(self, frames, fps=30, t0=0., clock=None, start=1):
        """Create the camera with one key per frame, so motion blur is correct."""
        from ..animation.bake import curves
        A = [self.at(i, frames, t0 + i / fps, float(clock.beat(t0 + i / fps)) if clock else 0.) for i in range(frames)]; soft = lambda k: gaussian_filter1d(np.array([a[k] for a in A], float), 1.6, axis=0, mode="nearest"); PP, GG = soft(0), soft(1); sc = bpy.context.scene; cd = bpy.data.cameras.new("Cam"); co = link(bpy.data.objects.new("Cam", cd)); sc.camera = co; cd.sensor_width = SENSOR; cd.clip_start, cd.clip_end = .05, 400; co.rotation_mode = "QUATERNION"; L, Q, Z = [], [], []; F, need = self.focus_pull(A, PP, GG)
        for i in range(frames):
            p, g, (_, _, l, f, r) = PP[i], GG[i], A[i]; M = Matrix(frame(p, p - g, np.cross((0, 0, 1.), p - g)).tolist()); q = M.to_quaternion(); Q.append(q if not Q or Q[-1].dot(q) >= 0 else -q); L.append(p); Z.append(l)
        curves(co, "Cam", {("location", k): np.array(L)[:, k] for k in range(3)} | {("rotation_quaternion", k): np.array(Q)[:, k] for k in range(4)}, start); curves(cd, "Lens", {("lens", 0): np.array(Z), ("dof.focus_distance", 0): np.array(F)}, start); size = SIZES[self.s["size"]][0]; self.fstop = fs = self.s["fstop"] or (float(np.clip(need, 1.2, 9.)) if size < 2 else 0); cd.dof.use_dof = bool(fs); cd.dof.aperture_fstop = fs or 8; co["path"] = 1; self.path = (np.array(L), np.array(Z), np.array(F)); return co
