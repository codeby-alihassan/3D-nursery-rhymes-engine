"""The show file: one editable JSON document that describes a whole production, shot by shot, in beats."""
import copy
import hashlib
import json
from pathlib import Path
import numpy as np
from ..animation.performance import Clock, Performance
from ..core.library import stamp

VERSION = 1
SHOT_KEYS = {"id", "start", "end", "set", "set_opts", "light", "light_opts", "camera", "cast", "fx", "weather", "props", "notes", "lyric", "hook", "blur", "transition", "staging", "faces_from", "story"}
TRANSITIONS = ("iris", "flash", "dip")
CAST_KEYS = {"name", "who", "at", "facing", "scale", "seed", "play", "overlay", "feel", "dials", "look", "reach", "travel", "path", "sing", "opts", "stand"}


class Show:
    def __init__(self, data, folder="."):
        self.d, self.folder = data, Path(folder); c = data.get("clock", {}); self.clock = Clock(c.get("bpm", 120.), c.get("first", 0.), c.get("beats")); self.fps = data.get("fps", 30); self.size = tuple(data.get("size", (1920, 1080))); self.shots = data["shots"]; self.slug = data.get("slug") or "".join(k if k.isalnum() else "-" for k in data.get("title", "show").lower()).strip("-")

    @classmethod
    def load(cls, path):
        path = Path(path); return cls(json.loads(path.read_text()), path.parent)

    def save(self, path):
        Path(path).write_text(json.dumps(self.d, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))); return path

    def shot(self, id):
        for s in self.shots:
            if s["id"] == id:
                return s
        raise KeyError(f"no shot '{id}'. Shots: {', '.join(s['id'] for s in self.shots)}")

    def worn(self, who):
        """Clothes and accessories that a character wears in this film only: {"outfit": {...}, "wear": [...]}."""
        return (self.d.get("wardrobe") or {}).get(who, {})

    def frames(self, s):
        """First frame (0-based, in the finished film) and number of frames. Neighbouring shots always meet exactly."""
        a, b = (int(round(float(self.clock.time(x)) * self.fps)) for x in (s["start"], s["end"])); return a, b - a

    @property
    def total(self): return max(sum(self.frames(s)) for s in self.shots)

    def audio(self, key="mix"):
        p = self.d.get("audio", {}).get(key); return None if not p else (Path(p) if Path(p).is_absolute() else self.folder / p)

    def key(self, s, extra=""):
        """Changes whenever anything that affects the picture of this shot changes: the shot, the timing, the engine."""
        d = dict(shot={k: v for k, v in s.items() if k not in ("notes", "lyric", "hook", "transition", "staging", "faces_from", "story")}, files=stamp(json.dumps(s, default=str)), clock=self.d.get("clock"), fps=self.fps, size=self.size, sung=self.sounds_for(s), engine=engine_key(), extra=extra); worn = {c["name"]: self.worn(c["name"]) for c in s.get("cast", []) if self.worn(c["name"])}; d.update(dict(worn=worn) if worn else {}); return hashlib.sha1(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()[:10]

    def sounds_for(self, s):
        a, n = self.frames(s); t0, t1 = a / self.fps - .5, (a + n) / self.fps + .5; return {w: [q for q in L if q[2] > t0 and q[1] < t1] for w, L in self.sounds().items()}

    def sounds(self):
        """{singer: [(sound, start, end)]}: the timed sounds that move the mouths."""
        L = self.d.get("audio", {}).get("sounds", {}); return L if isinstance(L, dict) else {"*": L}

    # ---- checking
    def problems(self):
        """Everything that would stop or spoil a render, in plain words."""
        from ..animation.clips import CLIPS, EMOTIONS
        from ..camera import MOVES, SIZES, Shot
        from ..characters.library import CAST, kind
        from ..environments import kit
        from ..environments.fx import BURSTS, WEATHER
        from ..environments.sets import SEASONS, SETS
        from ..lighting import PRESETS
        from ..characters.outfits import OUTFITS
        from ..characters.animals import WEAR as ANIMAL_WEAR
        from ..characters.styles import WEAR
        out, ids, last = [], set(), None
        for k, v in (self.d.get("wardrobe") or {}).items():
            as_ = next((c.get("who") or c["name"] for s in self.shots for c in s.get("cast", []) if c.get("name") == k), k); beast = kind(as_) == "animal"; have = ANIMAL_WEAR if beast else WEAR
            o = v.get("outfit"); o = o.get("style") if isinstance(o, dict) else o; out += [f"wardrobe of {k}: animals wear accessories, not outfits"] if o and beast else []; out += [f"wardrobe of {k}: unknown entry '{q}'" for q in sorted(set(v) - {"outfit", "wear"})] + ([f"wardrobe of {k}: unknown outfit '{o}'"] if o and o not in OUTFITS else []) + [f"wardrobe of {k}: unknown accessory '{w}'" for w in (q if isinstance(q, str) else q.get("item") for q in v.get("wear", [])) if w not in have] + ([f"wardrobe: unknown character '{k}'"] if k not in CAST and not any(c["name"] == k for s in self.shots for c in s.get("cast", [])) else [])
        for s in self.shots:
            w = f"shot {s.get('id')}: "; bad = set(s) - SHOT_KEYS; out += [w + f"unknown entry '{k}'" for k in sorted(bad)]
            if s["id"] in ids:
                out.append(w + "number used twice")
            ids.add(s["id"])
            if s["end"] <= s["start"]:
                out.append(w + "ends before it starts")
            if last is not None and abs(s["start"] - last) > 1e-6:
                out.append(w + f"starts at beat {s['start']} but the previous shot ends at {last}")
            last = s["end"]
            if s.get("set", "stage") not in SETS:
                out.append(w + f"unknown set '{s['set']}'")
            if s.get("light") and s["light"] not in PRESETS:
                out.append(w + f"unknown light '{s['light']}'")
            c = s.get("camera", {}); out += [w + f"unknown camera size '{c['size']}'"] if c.get("size", "full") not in SIZES else []; out += [w + f"unknown camera move '{c['move']}'"] if c.get("move", "static") not in MOVES else []; names = {q["name"] for q in s.get("cast", [])}; out += [w + f"camera looks at '{n}', who is not in the shot" for n in (c.get("on") or []) if n not in names]
            out += [w + f"unknown transition '{s['transition']}'"] if s.get("transition") and s["transition"] not in TRANSITIONS else []; sk = (s.get("set_opts") or {}).get("season"); out += [w + f"unknown season '{sk}'"] if sk and sk not in SEASONS else []; x = s.get("weather"); x = x.get("kind", "rain") if isinstance(x, dict) else x; out += [w + f"unknown weather '{x}'"] if x and x not in WEATHER else []
            out += [w + f"unknown effect '{e.get('kind')}'" for e in s.get("fx", []) if e.get("kind") not in BURSTS] + [w + f"effect '{e.get('kind')}' needs a beat" for e in s.get("fx", []) if "beat" not in e] + [w + f"unknown prop '{e.get('prop')}'" for e in s.get("props", []) if not callable(getattr(kit, str(e.get("prop")), None))]
            people = {q["name"] for q in s.get("cast", []) if kind(q.get("who") or q["name"]) == "person"}; out += [w + f"'{e.get('prop')}' is held by '{e['hold']}', who is not a person in the shot" for e in s.get("props", []) if e.get("hold") and e["hold"] not in people]
            for q in s.get("cast", []):
                out += [w + f"{q['name']}: unknown entry '{k}'" for k in sorted(set(q) - CAST_KEYS)]
                if (q.get("who") or q["name"]) not in CAST:
                    out.append(w + f"unknown character '{q.get('who') or q['name']}'")
                else:
                    known = CLIPS if kind(q.get("who") or q["name"]) != "animal" else animal_clips()
                    out += [w + f"{q['name']}: unknown clip '{e['clip']}'" for e in q.get("play", []) + q.get("overlay", []) if e["clip"] not in known]
                out += [w + f"{q['name']}: unknown emotion '{e['emotion']}'" for e in q.get("feel", []) if e["emotion"] not in EMOTIONS]
        a = self.audio(); out += [f"audio file is missing: {a}"] if a and not a.exists() else []; return out


def animal_clips():
    from ..characters.animals import CLIPS, INSTEAD
    return {**CLIPS, **INSTEAD}


_KEY = {}


def engine_key():
    """Fingerprint of the code that makes pictures, so an engine change re-renders and a documentation change does not."""
    if "k" not in _KEY:
        r = Path(__file__).resolve().parents[1]; h = hashlib.sha1()
        for d in ("core", "characters", "animation", "environments", "camera", "lighting"):
            for f in sorted((r / d).rglob("*.py")):
                h.update(f.read_bytes())
        h.update((r / "render" / "scene.py").read_bytes()); h.update((r / "render" / "settings.py").read_bytes()); _KEY["k"] = h.hexdigest()[:10]
    return _KEY["k"]


def performance(q, show, seed=0):
    """Turn one cast entry of a shot into a Performance."""
    p = Performance(q["name"], show.clock, show.fps, q.get("seed", seed)); t = lambda e: {k: v for k, v in e.items()}
    for e in q.get("play") or [dict(clip="idle", start=-99)]:
        p.play(**t(e))
    for e in q.get("travel", []):
        p.travel(**t(e))
    for e in q.get("path", []):
        p.at(*e)
    for e in q.get("overlay", []):
        p.overlay(**t(e))
    for e in q.get("feel", []):
        p.feel(**t(e))
    for e in q.get("dials", []):
        p.dials(**t(e))
    return p


PLACING = ("prop", "at", "facing", "scale", "hold", "side", "offset", "start", "end", "bounce", "carry")     # settings of a prop that say where it goes, not how it is built


def assemble(show, id, preset="final", device="auto", threads=0, **over):
    """Build the scene for one shot. Returns (scene, settings)."""
    import bpy
    from ..audio.lipsync import curves
    from ..characters.library import kind
    from ..environments import fx, kit
    from ..render.scene import Scene
    from ..render.settings import PRESETS, setup
    s = show.shot(id); a, n = show.frames(s); sc = Scene(s.get("set", "stage"), s.get("light"), n / show.fps, a / show.fps, show.fps, show.clock, s.get("set_opts"), {**PRESETS[preset], **over}["detail"], s.get("light_opts"))
    if s.get("blur") is False:
        over = {**over, "blur": False}
    info = setup(preset, *show.size, show.fps, threads, device, **over); snd = show.sounds(); where = {}
    for i, q in enumerate(s.get("cast", [])):
        w = q.get("who") or q["name"]
        if kind(w) == "animal":
            q = {**q, "opts": {**show.worn(q["name"]), **(q.get("opts") or {})}}; sc.animal(q["name"], w, {**q, "sounds": snd.get(q["name"], snd.get("*"))} if q.get("sing") else q, seed=i + 1); continue
        p = performance(q, show, i + 1); voice = snd.get(q["name"], snd.get("*")) if q.get("sing", True) else None
        if voice:
            p.lipsync(curves([tuple(k[:3]) for k in voice], a + n + 1, show.fps))
        for e in s.get("props", []):
            if e.get("hold") == q["name"]:                  # the arm takes a carrying position unless carry is false
                side = e.get("side", "L"); g = sc.held[q["name"], side, e["prop"]] = sc.grip(e["prop"], e.get("scale"), side == "both", **{k: v for k, v in e.items() if k not in PLACING})
                if e.get("carry", True):
                    p.dials(e.get("start", -99), e.get("end", 1e9), **{c + k: v for c in ("lr" if side == "both" else side.lower()) for k, v in g[3].items()})
        for e in q.get("look", []):
            p.look(e["start"], e["end"], target(e["at"], sc, s, show), e.get("weight", 1.))
        for e in q.get("reach", []):
            p.reach(e["side"], e["start"], e["end"], target(e["at"], sc, s, show), weight=e.get("weight", 1.))
        sc.cast(q["name"], p, q.get("at", (0, 0)), q.get("facing", 0), w, q.get("scale", 1.), **{**show.worn(q["name"]), **(q.get("opts") or {})})
    for e in s.get("props", []):
        sc.prop(**e)
    for i, e in enumerate(s.get("fx", [])):
        e = dict(e); fx.burst(sc.set, e.pop("kind"), e.pop("beat"), e.pop("at", (0, 0, 1.4)), show.clock, seed=i, **e)
    if s.get("weather"):
        w = s["weather"]; fx.weather(sc.set, **(dict(kind=w) if isinstance(w, str) else w))
    sc.shoot(**s.get("camera", {})); sc.lit(); return sc, info


def target(at, sc, s, show):
    """A gaze or reach target: a point, 'camera', or the name of someone in the shot (their face)."""
    if not isinstance(at, str):
        return at
    if at == "camera":
        def f(b):
            i = int(np.clip(round((float(show.clock.time(b)) - sc.t0) * show.fps), 0, sc.n - 1)); from ..camera import Shot; people = {c["name"]: dict(world=np.array([[*c.get("at", (0, 0))[:2], 0.]], float), height=1.4 * c.get("scale", 1.)) for c in s.get("cast", [])}; return Shot(s.get("camera", {}), people, show.size[0] / show.size[1]).at(i, sc.n)[0]
        return f
    q = next((c for c in s.get("cast", []) if c["name"] == at), None)
    if q is None:
        raise KeyError(f"shot {s['id']}: nobody called '{at}' to look at")
    x = q.get("at", (0, 0)); return np.array([x[0], x[1], .92 * q.get("scale", 1.)])
