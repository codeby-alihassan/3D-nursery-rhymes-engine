"""Puts a shot together: set + light + cast with their performances + camera + effects."""
import bpy
import numpy as np
from ..animation.performance import Clock, Performance


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    from ..core import materials
    materials.CACHE.clear()


class Scene:
    """Everything of one shot, ready to render. frame(i) prepares frame i (0-based)."""

    def __init__(self, set="stage", light=None, seconds=1., t0=0., fps=30, clock=None, set_opts=None, detail=1., light_opts=None):
        from ..environments import build
        clear(); self.fps, self.t0, self.n, self.clock = fps, t0, max(int(round(seconds * fps)), 1), clock or Clock(); self.set = build(set, detail=detail, **(set_opts or {})); self.light = light or self.set.light; self.light_opts = light_opts or {}; self.people, self.chars, self.after, self.held = {}, {}, [], {}; self.camera = None; bpy.context.scene.frame_end = self.n

    def cast(self, name, perf=None, at=None, facing=None, who=None, scale=1., **kw):
        """Bring in a library character. perf: Performance (or None to stand and breathe). who: model name if several copies share the stage."""
        from ..characters.library import make
        ch = make(who or name, **kw); perf = perf or Performance(name, self.clock, self.fps, seed=len(self.chars) + 1).play("idle", -99)
        s = perf.sample(self.t0, self.n)
        if at is not None and not perf.path:
            s["world"][:] = (*at[:2], at[2] if len(at) > 2 else 0.)
        if facing is not None and not perf.path:
            s["facing"][:] = np.radians(facing)
        s["world"][:, 2] += self.set.ground(s["world"][:, 0], s["world"][:, 1]); from ..animation.bake import perform
        perform(ch, s["V"], self.fps, 1, s["world"], s["facing"], scale, name, look=s["look"], reach=s["reach"]); top = float(ch.rig.head_centre[2] + ch.rig.head_radii[2]) if hasattr(ch.rig, "head_centre") else 1.4; self.chars[name] = ch; from ..animation.pose import IX; fl = float(np.min(self.set.ground(s["world"][:, 0], s["world"][:, 1]))); self.people[name] = dict(floor=fl, rise=max(float(s["V"][:, IX["z"]].max()), 0.) * scale, world=s["world"], height=self.height(ch) * scale, V=s["V"], facing=s["facing"]); return ch

    def animal(self, name, who, q, seed=0):
        """An animal: q holds at, facing, scale, play, path and whether it sings."""
        from ..animation.ease import Track
        from ..characters import animals as A
        from ..characters.library import make
        ch = make(who, **(q.get("opts") or {})); ts = self.t0 + np.arange(self.n) / self.fps; bs = np.asarray(self.clock.beat(ts), float); V = A.timeline(q.get("play"), bs, seed, self.fps, bool(q.get("stand"))); W = np.tile([*q.get("at", (0, 0))[:2], 0.], (self.n, 1)).astype(float); F = np.full(self.n, np.radians(q.get("facing", 0)))
        if q.get("path"):
            f = 0.; K = []
            for k in sorted(q["path"], key=lambda k: k[0]):
                f = f if len(k) < 4 or k[3] is None else k[3]; K.append((k[0], (k[1], k[2], k[4] if len(k) > 4 else 0., np.radians(f)), k[5] if len(k) > 5 else "smooth"))       # the same order as for people: beat, x, y, facing, z, curve
            tr = Track(K); m = np.stack([tr(b) for b in bs]); W, F = m[:, :3].copy(), m[:, 3]
        if q.get("sounds"):
            o, use = A.quack([tuple(x) for x in q["sounds"]], int(round(self.t0 * self.fps)) + self.n + 1, self.fps); i = int(round(self.t0 * self.fps)); o, use = o[i:i + self.n], use[i:i + self.n]; j = A.IX["open"]; V[:, j] = V[:, j] * (1 - use) + o * use
        W[:, 2] += self.set.ground(W[:, 0], W[:, 1]); s = q.get("scale", 1.); ch.perform(V, self.fps, 1, W, F, s, name); self.chars[name] = ch; self.people[name] = dict(floor=float(np.min(self.set.ground(W[:, 0], W[:, 1]))), world=W, height=self.crown(ch, W), radius=(.40 if ch.sp.get("bird") else .56) * ch.scale * s, rise=max(float(V[:, A.IX["z"]].max()), 0.) * ch.scale * s, V=V, facing=F); return ch

    def prop(self, prop, at=(0, 0, 0), facing=0., scale=None, hold=None, side="L", offset=(0, 0, 0), start=None, end=None, bounce=0., carry=True, **opts):
        """Place a prop from the kit, or put it into someone's hand with hold='mimi'. start, end: beats between which it is there."""
        from mathutils import Matrix
        from ..core.mathx import Rz, S, T
        from ..environments import kit
        there = lambda b: (start is None or b >= start) and (end is None or b < end)
        if hold:
            o, k, grip, _ = self.held.pop((hold, side, prop), None) or self.grip(prop, scale, side == "both", **opts); ch = self.chars[hold]
            if callable(k):
                B = ch.rig.obj.data.bones; p = [np.array(B[q].head_local) for q in ("upperarm.L", "forearm.L", "hand.L")]; k = k(2 * (p[0][0] + .16 * (np.linalg.norm(p[1] - p[0]) + np.linalg.norm(p[2] - p[1]))) - .04)
            self.after.append(lambda i, t, b: self._hold(o, ch, side, offset, facing, k if there(b) else 1e-5, grip)); return o
        o = getattr(kit, prop)(**opts); z = self.set.z(*at[:2]) + (at[2] if len(at) > 2 else 0.); base = T(at[0], at[1], z) @ Rz(np.radians(facing)) @ S(scale or 1.); o.matrix_basis = Matrix(base.tolist())
        if bounce or start is not None or end is not None:
            self.after.append(lambda i, t, b: setattr(o, "matrix_basis", Matrix((T(0, 0, bounce * abs(np.sin(b * np.pi))) @ base @ S(1. if there(b) else 1e-5)).tolist())))
        return o

    def grip(self, prop, scale=None, both=False, **opts):
        """Build a prop to be carried. Returns (object, scale, where the hand takes it, how the arm is held). Stems go into the fist, anything else stands on the open hand; with both hands it is held between the palms."""
        from ..environments import kit
        o = getattr(kit, prop)(**opts); bpy.context.view_layer.update(); L = [q for q in (o, *o.children_recursive) if q.type == "MESH"]; W = np.linalg.inv(np.array(o.matrix_world)); V = []
        for q in L:
            v = np.empty(len(q.data.vertices) * 3, np.float32); q.data.vertices.foreach_get("co", v); V.append((W @ np.array(q.matrix_world) @ np.c_[v.reshape(-1, 3), np.ones(len(v) // 3)].T)[:3].T)
        V = np.concatenate(V); lo, hi = V.min(0), V.max(0)
        if both:
            n0 = np.cumsum([0] + [len(q.data.vertices) for q in L]); A, Z = (V[np.concatenate([np.array([e.vertices[j] for e in q.data.edges], int).reshape(-1) + n for q, n in zip(L, n0)])] for j in (0, 1)); lv = np.linspace(lo[2], hi[2], 26)[1:-1]; ends = []
            for z in lv:                                   # outline at every height, so that a spoon or a stem sticking out on top does not lift the hands off the body
                c = (np.minimum(A[:, 2], Z[:, 2]) <= z) & (np.maximum(A[:, 2], Z[:, 2]) >= z); h = np.clip((z - A[c, 2]) / np.where(np.abs(Z[c, 2] - A[c, 2]) < 1e-9, 1., Z[c, 2] - A[c, 2]), 0, 1); x = A[c, 0] + h * (Z[c, 0] - A[c, 0]); ends.append((x.min(), x.max()) if len(x) else (0., 0.))
            ends = np.array(ends); wide = np.ptp(ends, axis=1); body = lv[wide > .75 * wide.max()]; z = (body.min() + body.max()) / 2; x0, x1 = ends[np.abs(lv - z).argmin()]
            return o, scale or (lambda room: room / (x1 - x0)), np.array([(x0 + x1) / 2, (lo[1] + hi[1]) / 2, z]), dict(x=.16, y=.74, z=-.34, palm=0., curl=.10)
        k = scale or min(1., .30 / (hi - lo).max()); z = lo[2] + .22 * (hi[2] - lo[2]); low = V[V[:, 2] < z]; stem = np.ptp(low[:, :2], 0).max() < .035 / k
        c = low[:, :2].mean(0) if stem else (lo[:2] + hi[:2]) / 2
        return o, k, np.array([*c, z]) if stem else np.array([*c, lo[2] - .030 / k]), dict(x=.52, y=.58, z=-.22, palm=0., curl=.95) if stem else dict(x=.40, y=.66, z=-.22, palm=1., curl=.12)

    def _hold(self, o, ch, side, offset, facing, scale, grip):
        """Follow the palm, upright and turned like the character."""
        from mathutils import Matrix, Vector
        arm = ch.rig.obj; bpy.context.view_layer.update(); P = arm.pose.bones; W = arm.matrix_world; palm = sum((W @ ((P[f"hand.{q}"].head + P[f"middle1.{q}"].head) / 2) for q in (("L", "R") if side == "both" else (side,))), Vector()) / (2 if side == "both" else 1); x = W.to_3x3() @ Vector((1, 0, 0)); yaw = float(np.arctan2(x[1], x[0])) + np.radians(facing)
        o.matrix_world = Matrix.Translation(palm) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Translation(Vector(offset)) @ Matrix.Scale(scale, 4) @ Matrix.Translation(-Vector(grip))

    @staticmethod
    def height(ch):
        H = getattr(ch, "H", None); return float(H.rest[:, 2].max() + .05) if H is not None else 1.4

    def shoot(self, **spec):
        from ..camera import Shot
        [f(self) for f in self.set.fits]; r = bpy.context.scene.render; self.shot = Shot(spec, self.people, r.resolution_x / r.resolution_y); self.camera = self.shot.bake(self.n, self.fps, self.t0, self.clock); self.clear_view(); return self.camera

    def crown(self, ch, W, samples=5):
        """How tall an animal really stands in this shot: feet to the top of the head, measured in the posed model."""
        z = []
        for i in np.unique(np.linspace(0, self.n - 1, samples).round().astype(int)):
            bpy.context.scene.frame_set(int(i) + 1); z.append(float(self.face(ch)[2][2] - W[i, 2]))
        return max(float(np.median(z)), .1)

    @staticmethod
    def face(ch, scatter=False):
        """World positions of head centre, face front, crown and chin as posed now. scatter: nine points spread over the face instead."""
        if hasattr(ch, "rig"):
            A = ch.rig.obj; M = np.array(A.pose.bones["head"].matrix) @ np.linalg.inv(ch.rig.rest["head"]); c, r, k = ch.J["head"][0] + ch.rig.head_centre, ch.rig.head_radii, 1.
        else:
            A = ch.arm; M = np.array(A.pose.bones["head"].matrix) @ np.linalg.inv(np.array(A.data.bones["head"].matrix_local)); c, r, k = ch.head_centre, ch.head_radii, 1.2
        q = [(0, 0, 0), (0, -r[1] * k, 0), (0, 0, r[2]), (0, 0, -r[2])] if not scatter else [(u * r[0], -r[1] * k * np.sqrt(1 - u * u - w * w), w * r[2]) for w in (.4, 0, -.4) for u in (-.5, 0, .5)]
        return (np.array(A.matrix_world) @ M @ np.c_[c + np.array(q), np.ones(len(q))].T)[:3].T

    def sight(self):
        """Lines from the camera to every face as posed now: (camera, middle of the face, radius)."""
        cam = getattr(self, "camera", None)
        if cam is None:
            return []
        C = np.array(cam.matrix_world.translation); out = []
        for ch in self.chars.values():
            F = self.face(ch, True); m = F.mean(0); out.append((C, m, float(np.linalg.norm(F - m, axis=1).max()) * 1.15))
        return out

    def clear_view(self, samples=7):
        """Remove foreground flowers that would stand between the camera and a face at any time of the shot."""
        beds = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.split(".")[0] == "flowers" and "scl" in o.data.attributes]
        if not beds or not self.chars:
            return 0
        rays = []; gone = 0
        for i in sorted({int(round(x)) for x in np.linspace(0, self.n - 1, samples)}):
            self.frame(i); bpy.context.view_layer.update(); C = np.array(self.camera.matrix_world.translation)
            for ch in self.chars.values():
                F = self.face(ch, True); m = F.mean(0); rays.append((C, m, np.linalg.norm(F - m, axis=1).max() * 1.25))
        for o in beds:
            n = len(o.data.vertices); P = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", P); P = P.reshape(-1, 3).astype(float); k = np.empty(n, np.float32); a = o.data.attributes["scl"].data; a.foreach_get("value", k); hit = np.zeros(n, bool)
            for C, m, r in rays:
                d = m - C
                for h in (.08, .16, .24, .32, .38):
                    q = P + np.c_[np.zeros((n, 2)), h * k] - C; u = q @ d / (d @ d); hit |= (u > .02) & (u < .97) & (np.linalg.norm(q - u[:, None] * d, axis=1) < u * r + .07)
            k[hit] = 0; a.foreach_set("value", k); o.data.update(); gone += int(hit.sum())
        self.frame(0); return gone

    def lit(self):
        from ..lighting import Rig
        objs = [o for c in self.chars.values() for o in (c.objects.values() if isinstance(c.objects, dict) else c.objects)]; f = self.focus(0); d = np.array(self.camera.matrix_world.translation) if self.camera is None else self.shot.path[0][0] - f; self.rig = Rig(self.light, self.set, objs, f, np.degrees(np.arctan2(d[0], -d[1])), **self.light_opts); return self

    def focus(self, i):
        if not self.people:
            return np.array([0, 0, .9])
        P = [np.r_[q["world"][min(i, self.n - 1)][:2], q["world"][min(i, self.n - 1)][2] + q["height"] * .68] for q in self.people.values()]; return np.mean(P, 0)

    def frame(self, i):
        sc = bpy.context.scene; sc.frame_set(i + 1); t = self.t0 + i / self.fps; b = float(self.clock.beat(t)); self.set.veil = self.sight(); self.set.tick(t, b)
        if hasattr(self, "rig"):
            W = np.array([q["world"][min(i, self.n - 1)][0] for q in self.people.values()]) if self.people else np.zeros(1); self.rig.follow(self.focus(i), 1 + np.ptp(W))
        for f in self.after:
            f(i, t, b)

    def render(self, i, path):
        import time
        self.frame(i); bpy.context.scene.render.filepath = str(path); t = time.time(); bpy.ops.render.render(write_still=True); return time.time() - t
