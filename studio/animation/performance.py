"""Builds one character's performance on a timeline: clips with cross-fades, overlays, path, gaze, lip-sync and blinks."""
import json
import math
import numpy as np
from . import clips as C
from .ease import Track, window
from ..core.mathx import eyelid
from .pose import DIALS, IX

GROUPS = dict(
    arms=[k for k in DIALS if k[0] in "lr" and k not in ("lean", "lower")] + ["shrugl", "shrugr", "cl"], legs=[k for k in DIALS if k[:2] in ("fl", "fr") and k != "frown"] + ["z", "hx", "hy", "hz", "hrz"], head=["nx", "ny", "nz", "gx", "gz"],
    face="open smile frown wideM pucker funnel upper lower press tuck cheek sneer puff tongue blinkL blinkR squint browUp browDown browSad browAngry wide".split(), mouth="open wideM pucker funnel upper lower press tuck tongue".split())
GROUPS["left_arm"] = [k for k in GROUPS["arms"] if k[0] == "l" or k.endswith("shrugl")]; GROUPS["right_arm"] = [k for k in GROUPS["arms"] if k[0] == "r" or k.endswith("shrugr")]; GROUPS["upper"] = GROUPS["arms"] + ["cx", "cy", "cz"]


class Clock:
    """Converts seconds to beats. beats: optional measured beat times (seconds) for songs with a drifting tempo."""

    def __init__(self, bpm=120., first=0., beats=None):
        self.bpm, self.first, self.times = bpm, first, None if beats is None else np.asarray(beats, float)

    def beat(self, t):
        if self.times is None:
            return (np.asarray(t, float) - self.first) * self.bpm / 60
        q = self.times; n = len(q); a, b = q[1] - q[0], q[-1] - q[-2]; t = np.asarray(t, float); r = np.interp(t, q, np.arange(n)); return np.where(t < q[0], (t - q[0]) / a, np.where(t > q[-1], n - 1 + (t - q[-1]) / b, r))

    def time(self, b):
        if self.times is None:
            return self.first + np.asarray(b, float) * 60 / self.bpm
        q = self.times; n = len(q); b = np.asarray(b, float); return np.where(b < 0, q[0] + b * (q[1] - q[0]), np.where(b > n - 1, q[-1] + (b - n + 1) * (q[-1] - q[-2]), np.interp(b, np.arange(n), q)))


def mid_step(clip, k=96):
    """The moment of a walking clip when one foot stands under the body and the other swings past it: the natural place to start."""
    c = C.CLIPS[clip]; B = np.linspace(0, c.beats, k, endpoint=False); V = np.stack([c(b) for b in B]); g = lambda n: V[:, IX[n]]; return float(B[np.argmin(np.abs(g("fry")) + 4 * np.maximum(g("frz"), 0) - .5 * g("flz"))])


class Performance:
    """All times are in beats. Later clips fade in over earlier ones."""

    def __init__(self, name="", clock=None, fps=30, seed=0):
        self.name, self.clock, self.fps, self.seed = name, clock or Clock(), fps, seed; self.base, self.over, self.path, self.eyes, self.mouth = [], [], [], [], None; self.reaches = {"L": [], "R": []}; self.talk = 1.; self.turns = []

    def play(self, clip, start, end=1e9, blend=.5, mirror=False, speed=1., offset=0., amount=1., emotion=None, **params):
        """Base layer. speed: clip beats per song beat. offset: clip beat at start."""
        if clip not in C.CLIPS:
            raise KeyError(f"unknown clip '{clip}'. Known: {', '.join(C.CLIPS)}")
        self.base.append(dict(clip=clip, a=start, b=end, blend=blend, mirror=mirror, speed=speed, offset=offset, amount=amount, emotion=emotion, params=params)); return self

    def overlay(self, clip, start, end, mask="arms", weight=1., fade=.35, mirror=False, speed=1., offset=0., **params):
        """Part of another clip on top of the base: mask is a group name (arms, legs, head, face, left_arm...) or dial list."""
        self.over.append(dict(clip=clip, a=start, b=end, mask=GROUPS[mask] if isinstance(mask, str) else list(mask), weight=weight, fade=fade, mirror=mirror, speed=speed, offset=offset, params=params)); return self

    def feel(self, emotion, start, end, amount=1., fade=.4):
        self.over.append(dict(emotion=emotion, a=start, b=end, weight=amount, fade=fade)); return self

    def dials(self, start, end, fade=.35, weight=1., **k):
        self.over.append(dict(set=k, a=start, b=end, weight=weight, fade=fade)); return self

    def at(self, beat, x, y, facing=None, z=0., curve="smooth"):
        """Key a place on the floor. Facing (degrees, 0 = towards the audience) follows the walking direction if left out."""
        self.path.append((beat, x, y, z, facing, curve)); return self

    def travel(self, start, end, src, dst, clip="walk", blend=.35, turn=1., end_facing=0.):
        """Walk or run between two places without sliding feet: the step rate follows the distance."""
        src, dst = np.asarray(src, float), np.asarray(dst, float); d = np.linalg.norm(dst - src); per = C.CLIPS[clip].travel; n = d / per; face = math.degrees(math.atan2(dst[0] - src[0], -(dst[1] - src[1])))
        late = lambda s: float(self.clock.beat(float(self.clock.time(end)) + s) - end); stop = max(turn, late(.62))      # turning round after the arrival takes its time, also in a quick song
        self.path += [(start - turn, *src, 0., None, "hold"), (start - .2 * turn, *src, 0., face, "smooth"), (start, *src, 0., face, "smooth"), (end, *dst, 0., face, "linear"), (end + .8 * stop, *dst, 0., end_facing, "smooth")]; self.turns += [(start - turn, start), (end, end + stop)]; sp = n / (end - start); self.play(clip, start - blend / 2, end, blend, speed=sp, offset=mid_step(clip) - sp * blend / 2); self.base[-1]["out"] = late(.36); return self

    def look(self, start, end, point, weight=1., fade=.35):
        """Head and eyes turn to a world point (or a function of the beat returning one)."""
        self.eyes.append((start, end, point, weight, fade)); return self

    def reach(self, side, start, end, point, fade=.5, weight=1.):
        self.reaches[side].append((start, end, point, weight, fade)); return self

    def lipsync(self, visemes, amount=1.):
        """visemes: array (frames, mouth dials in GROUPS['mouth'] order) aligned with frame 0 of the show, or a callable of seconds."""
        self.mouth = visemes; self.talk = amount; return self

    # ---- evaluation
    def _clip(self, e, b):
        c = C.CLIPS[e["clip"]]; x = (b - e["a"]) * e["speed"] + e["offset"]
        v = c(x, **e["params"]); v = C.mirror(v) if e["mirror"] else v
        if e.get("amount", 1.) != 1.:
            r = C.HB; v = r + (v - r) * e["amount"]
        return C.emote(v, e["emotion"]) if e.get("emotion") else v

    QUICK = .2                                          # seconds: nobody changes from one movement to another faster than this, however quick the song

    def pose(self, b):
        v = None; least = float(self.clock.beat(float(self.clock.time(b)) + self.QUICK) - b); last, turned = None, 0.
        for e in sorted(self.base, key=lambda e: e["a"]):
            soft = max(e["blend"], least)
            if b < e["a"] - soft / 2:
                continue
            w = 1. if v is None else C.ss(e["a"] - soft / 2, e["a"] + soft / 2, b); own = turned + (self._turns(last, e["a"] + soft / 2) if last else 0.); back = 0.
            if v is not None and b > e["b"]:                      # a clip with an end hands back to what played before it
                w *= 1 - C.ss(e["b"], e["b"] + max(soft, e.get("out", 0)), b); back = own - turned + self._turns(e, e["b"]); v = np.array(v); v[IX["spin"]] += back; turned += back
            else:
                last, turned = e, own
            if w <= 0:
                continue
            p = np.array(self._clip(e, b)); p[IX["spin"]] += own; v = p if v is None else self._step(v, p, w)
        v = C.idle(b) if v is None else v
        for o in self.over:
            w = window(b, o["a"], o["b"], o["fade"], o["fade"]) * o["weight"]
            if w <= 0:
                continue
            if "emotion" in o:
                v = C.emote(v, o["emotion"], w)
            elif "set" in o:
                v = C.blend(v, w, **o["set"])
            else:
                p = self._clip(o, b); i = [IX[k] for k in o["mask"]]; v = v.copy(); v[i] += (p[i] - v[i]) * w
        return v

    @staticmethod
    def _step(v, p, w):
        """From one movement into another. Where the new one stands differently, the feet make a quick little hop there instead of sliding over the floor."""
        out = v + (p - v) * w
        if 0 < w < 1:
            up = math.sin(math.pi * w) ** .7
            for s in "lr":
                x, y, z = (IX[f"f{s}{a}"] for a in "xyz"); far = math.hypot(p[x] - v[x], p[y] - v[y]); out[z] += min(.55 * max(far - .02, 0), .05) * up
        return out

    def _turns(self, e, b):
        """Whole turns a movement has finished at beat b, in radians: they are kept, so that nobody unwinds afterwards."""
        k = (id(e), round(b, 3)); T = self.__dict__.setdefault("_done", {})
        if k not in T:
            T[k] = 2 * math.pi * round(float(self._clip(e, b)[IX["spin"]]) / (2 * math.pi))
        return T[k]

    def _blink(self, t):
        k = math.floor(t / 2.6 + self.seed * .37); r = np.random.RandomState((self.seed * 131 + k * 17) % 99991).rand(2); t0 = (k - self.seed * .37 + .15 + .6 * r[0]) * 2.6; x = t - t0; return max(float(eyelid(x)), float(eyelid(x - .30)) if r[1] > .8 else 0.)

    def _targets(self, L, bs, n):
        P, W = np.zeros((n, 3)), np.zeros(n)
        for a, e, p, w, f in L:
            for i, b in enumerate(bs):
                q = window(b, a, e, f, f) * w
                if q > 0:
                    x = np.asarray(p(b) if callable(p) else p, float); k = q / max(q + W[i], 1e-9); P[i] = P[i] + (x - P[i]) * k; W[i] = max(W[i], q)
        return P, W

    def _step_round(self, V, tr, bs, a, e, half=.088, lift=.05):
        """Turning on the spot takes three small steps: one foot stands still on the floor while the other moves. A foot that is still swinging from the walk before runs out instead of stopping dead."""
        rot = lambda f: np.array([[math.cos(f), -math.sin(f)], [math.sin(f), math.cos(f)]]); D = {"L": (1, "fl"), "R": (-1, "fr")}; v0 = self.pose(a); q0 = tr(a); now = {}
        spot = lambda q, v, sg, k: q[:2] + rot(q[3]) @ np.array([sg * (half + v[IX[k + "x"]]), -v[IX[k + "y"]]]); eps = .02; v1, q1 = self.pose(a - eps), tr(a - eps); swing, high, tilt, rest = {}, {}, {}, .25
        for s, (sg, k) in D.items():
            now[s] = spot(q0, v0, sg, k); swing[s] = (now[s] - spot(q1, v1, sg, k)) / eps * (e - a); high[s], tilt[s] = v0[IX[k + "z"]], v0[IX[k + "p"]]      # speed per whole turn
        first = "L" if v0[IX["flz"]] >= v0[IX["frz"]] else "R"; other = "R" if first == "L" else "L"; steps = [(0., .34, first), (.34, .68, other), (.68, 1., first)]; plan = []; now[other] = now[other] + swing[other] * rest / 3
        for u0, u1, s in steps:
            q = tr(a + u1 * (e - a)); goal = q[:2] + rot(q[3]) @ np.array([D[s][0] * half, 0.]); plan.append((u0, u1, s, now[s], goal)); now[s] = goal
        place = {s: [p for p in plan if p[2] == s] for s in "LR"}
        for i, b in enumerate(bs):
            u = (b - a) / (e - a)
            if not 0 <= u <= 1.35:
                continue
            q = tr(b); w = 1. if u <= 1 else 1 - (u - 1) / .35
            for s, (sg, k) in D.items():
                P = place[s]; r = min(u / rest, 1.); at, z = P[0][3] - (0. if s == first else swing[s] * rest * (1 - r) ** 3 / 3), 0.; down = 1 - r * r * (3 - 2 * r)
                for u0, u1, _, p0, p1 in P:
                    y = min(max((u - u0) / (u1 - u0), 0), 1); x = y * y * (3 - 2 * y)
                    if u >= u0:
                        run = swing[s] * (u1 - u0) if u0 == 0 else np.zeros(2); far = 4 * np.linalg.norm(p1 - p0) + .05; run = run * min(1., far / max(np.linalg.norm(run), 1e-9)); at = p0 + (p1 - p0) * x + run * y * (1 - y) ** 2; z = lift * math.sin(math.pi * x) if u < u1 else 0.
                d = rot(-q[3]) @ (at - q[:2]); new = dict(x=sg * d[0] - half, y=-d[1], z=max(z, high[s] * down), p=.25 * z / lift + tilt[s] * down)
                for n, x in new.items():
                    j = IX[k + n]; V[i, j] += (x - V[i, j]) * w

    def sample(self, t0, frames):
        """Everything needed to bake: poses, world positions, facing, gaze and hand targets for frames from second t0."""
        ts = t0 + np.arange(frames) / self.fps; bs = np.asarray(self.clock.beat(ts), float); V = np.stack([self.pose(b) for b in bs])
        for i, t in enumerate(ts):
            k = self._blink(t)
            V[i, IX["browUp"]] = max(V[i, IX["browUp"]], .45 * k); V[i, IX["browAngry"]] *= 1 - k      # brows lift a little, or a half-closed eye looks sly
            for q in ("blinkL", "blinkR"):
                V[i, IX[q]] = max(V[i, IX[q]], k)
        if self.mouth is not None:
            m = np.stack([self.mouth(t) for t in ts]) if callable(self.mouth) else np.asarray(self.mouth)[np.clip(np.round(ts * self.fps).astype(int), 0, len(self.mouth) - 1)]; act = np.clip(m[:, -1], 0, 1) * self.talk if m.shape[1] > len(GROUPS["mouth"]) else np.clip(m.sum(1) * 4, 0, 1) * self.talk
            for j, k in enumerate(GROUPS["mouth"]):
                V[:, IX[k]] = V[:, IX[k]] * (1 - act) + m[:, j] * act
            V[:, IX["smile"]] *= 1 - .45 * act; V[:, IX["browUp"]] = np.maximum(V[:, IX["browUp"]], .35 * m[:, 0] * act)
        W, F = np.zeros((frames, 3)), np.zeros(frames)
        if self.path:
            P = sorted(self.path, key=lambda q: q[0]); f = 0.; K = []
            for q in P:
                f = f if q[4] is None else q[4]; K.append((q[0], (q[1], q[2], q[3], math.radians(f)), q[5]))
            tr = Track(K); q = np.stack([tr(b) for b in bs]); W, F = q[:, :3], q[:, 3]
            for a, e in self.turns:
                self._step_round(V, tr, bs, a, e)
        return dict(V=V, world=W, facing=F, look=self._targets(self.eyes, bs, frames), reach={s: self._targets(L, bs, frames) for s, L in self.reaches.items() if L}, times=ts, beats=bs)

    def bake(self, ch, t0, frames, start=1, scale=1., name="take"):
        from .bake import perform
        s = self.sample(t0, frames); return perform(ch, s["V"], self.fps, start, s["world"], s["facing"], scale, name, look=s["look"], reach=s["reach"])

    # ---- editable specification
    def to_dict(self):
        ok = lambda e: all(not callable(x) for x in e); return dict(name=self.name, seed=self.seed, play=self.base, over=self.over, path=self.path, turns=self.turns, look=[e for e in self.eyes if ok(e)], reach={s: [e for e in L if ok(e)] for s, L in self.reaches.items()})

    @classmethod
    def from_dict(cls, d, clock=None, fps=30):
        p = cls(d.get("name", ""), clock, fps, d.get("seed", 0)); p.base = [dict(e) for e in d.get("play", [])]; p.over = [dict(e) for e in d.get("over", [])]; p.path = [tuple(q) for q in d.get("path", [])]; p.turns = [tuple(q) for q in d.get("turns", [])]; p.eyes = [tuple(q) for q in d.get("look", [])]; p.reaches = {s: [tuple(e) for e in d.get("reach", {}).get(s, [])] for s in "LR"}; return p

    def save(self, path):
        json.dump(self.to_dict(), open(path, "w"), indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))


def record(path, V, fps, beats, **info):
    """Store any performance as a reusable clip file."""
    np.savez_compressed(path, V=np.asarray(V, np.float32), fps=fps, beats=beats, dials=np.array(DIALS), info=json.dumps(info))


def load_clip(path, name=None, **meta):
    """Register a recorded clip file so it plays like any built-in clip."""
    d = np.load(path, allow_pickle=False); old = [str(k) for k in d["dials"]]; V = np.tile(C.HB, (len(d["V"]), 1)); V[:, [IX[k] for k in old if k in IX]] = d["V"][:, [i for i, k in enumerate(old) if k in IX]]; beats = float(d["beats"]); info = json.loads(str(d["info"])); name = name or info.get("name", str(path).split("/")[-1][:-4])
    def fn(b):
        x = (b % beats) / beats * (len(V) - 1); i = int(x); u = x - i; return V[i] * (1 - u) + V[min(i + 1, len(V) - 1)] * u
    C.CLIPS[name] = C.Clip(name, fn, beats, True, info.get("energy", .5), info.get("travel", 0.), info.get("tags", ""), "recorded"); return name
