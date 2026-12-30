"""The brief: what a person, or the chat they talk to, wants a film to be. Every entry is optional; what is left out, the studio decides.

    {"title": "The Brave Little Boat", "theme": "ocean", "place": "beach", "away": ["street"], "cast": ["poppy", "Taro"],
     "characters": [{"name": "Taro", "who": "boy", "about": "a small sailor", "outfit": {"style": "tee", "top": "#ffffff"}}],
     "story": {"name": "journey", "hero": "Taro"}, "season": "summer", "hook": "pop_up",
     "scenes": [{"from": 0, "to": 14.5, "place": "beach", "cast": ["Taro"], "feel": "curious", "notes": "alone at the sea"},
                {"when": "all my friends", "move": "arms_up", "light": "golden", "props": ["balloon"]}]}

`scenes` give single passages a wish: by seconds (from, to) or by words that are sung (when). problems() names every mistake in plain words."""
import json
import re
from pathlib import Path

KEYS = dict(title=str, theme=str, place=str, away=list, cast=list, characters=list, story=(str, dict), season=str, hook=str, weather=(str, type(None)), light=list, wardrobe=dict, props=list, burst=str, mood=str, scenes=list, seconds=(int, float), language=str, lyrics=str, about=str, seed=int, bars_per_shot=(int, float), new_characters=int)
SCENE = dict({"from": (int, float), "to": (int, float)}, when=str, place=str, light=str, cast=list, move=str, feel=str, props=list, weather=(str, type(None)), staging=str, notes=str, camera=dict)
_w = lambda t: re.findall(r"\w+", (t or "").lower())


def read(source):
    """A dictionary, or a file with one."""
    if source is None or isinstance(source, dict):
        return dict(source or {})
    try:
        d = json.loads(Path(source).read_text())
    except json.JSONDecodeError as e:
        raise ValueError(f"{source} is not valid JSON: line {e.lineno}: {e.msg}") from None
    if not isinstance(d, dict):
        raise ValueError(f"{source}: a brief is one JSON object, {{...}}")
    return d


def problems(b, known=()):
    """Every mistake in a brief. known: names of characters that will exist (the new ones of the brief are added)."""
    from ..animation.clips import CLIPS, EMOTIONS
    from ..characters.library import CAST
    from ..environments.fx import BURSTS, WEATHER
    from ..environments.sets import SEASONS, SETS
    from ..lighting import PRESETS
    from .hooks import HOOKS
    from .staging import STAGINGS
    from .story import ARCS, TOYS
    from .treatment import THEMES
    out = []; people = {*CAST, *(k.lower() for k in known), *(str(c.get("name", "")).lower() for c in b.get("characters", []) if isinstance(c, dict))}
    one = lambda where, v, L: out.append(f"{where}: unknown '{v}'. Known: {', '.join(sorted(L))}") if v is not None and v not in L else None
    for k, v in b.items():
        out.append(f"unknown entry '{k}'. Known: {', '.join(KEYS)}") if k not in KEYS else out.append(f"'{k}' has the wrong form") if not isinstance(v, KEYS[k]) or isinstance(v, bool) else None
    if out:
        return out
    one("theme", b.get("theme"), THEMES); one("place", b.get("place"), SETS); one("season", b.get("season"), SEASONS); one("hook", b.get("hook"), HOOKS); one("weather", b.get("weather"), WEATHER); one("burst", b.get("burst"), BURSTS)
    [one("away", p, SETS) for p in b.get("away", [])]; [one("light", p, PRESETS) for p in b.get("light", [])]; [one("cast", str(c).lower(), people) for c in b.get("cast", [])]; [one("props", p, TOYS) for p in b.get("props", [])]
    from ..characters.invent import NAMES
    from ..characters.outfits import OUTFITS
    from ..characters.styles import STYLES
    for i, c in enumerate(b.get("characters", [])):
        if not isinstance(c, dict):
            out.append(f"character {i + 1} is not an object"); continue
        w = f"character {c.get('name') or i + 1}"; one(f"{w}, who", c.get("who"), NAMES); one(f"{w}, age", c.get("age"), ("child", "toddler")); one(f"{w}, hair style", (c.get("hair") or {}).get("style") if isinstance(c.get("hair"), dict) else None, STYLES); one(f"{w}, outfit style", (c.get("outfit") or {}).get("style") if isinstance(c.get("outfit"), dict) else None, OUTFITS); out += [f"{w}: a name may only hold letters and digits"] if c.get("name") and not str(c["name"]).isalnum() else []
    s = b.get("story"); s = {"name": s} if isinstance(s, str) else s or {}; one("story", s.get("name"), ARCS); [one(f"story, {k}", str(s[k]).lower(), people) for k in ("hero", "friend") if s.get(k)]; one("story, toy", s.get("toy"), TOYS)
    for i, q in enumerate(b.get("scenes", [])):
        w = f"scene {i + 1}"
        if not isinstance(q, dict):
            out.append(f"{w} is not an object"); continue
        bad = [k for k, v in q.items() if k not in SCENE or not isinstance(v, SCENE[k])]; out += [f"{w}: '{k}' is unknown or has the wrong form. Known: {', '.join(SCENE)}" for k in bad]
        if bad:
            continue
        if "when" not in q and "from" not in q:
            out.append(f"{w}: say when it plays, with \"from\" and \"to\" in seconds or \"when\" and some sung words")
        one(f"{w}, place", q.get("place"), SETS); one(f"{w}, light", q.get("light"), PRESETS); one(f"{w}, move", q.get("move"), CLIPS); one(f"{w}, feel", q.get("feel"), EMOTIONS); one(f"{w}, weather", q.get("weather"), WEATHER); one(f"{w}, staging", q.get("staging"), STAGINGS); [one(f"{w}, cast", str(c).lower(), people) for c in q.get("cast", [])]; [one(f"{w}, props", p, TOYS) for p in q.get("props", [])]
    return out


def places_in_time(b, words):
    """The scenes with their time in seconds: [(start, end, scene)]. words: [(word, start, end)]. A scene whose words are not sung is reported by missing()."""
    out, L = [], [("".join(_w(w)), a, e) for w, a, e, *_ in words]
    for q in b.get("scenes", []):
        if "from" in q:
            out.append((float(q["from"]), float(q.get("to", q["from"] + 6)), q)); continue
        k = _w(q["when"]); hit = [i for i in range(len(L) - len(k) + 1) if k and [x[0] for x in L[i:i + len(k)]] == k]
        out += [(L[i][1], L[i + len(k) - 1][2], q) for i in hit]                      # every time it is sung
    return sorted(out, key=lambda s: s[0])


def missing(b, words): t = [q for *_, q in places_in_time(b, words)]; return [q["when"] for q in b.get("scenes", []) if "from" not in q and not any(q is x for x in t)]


def at(scenes, a, b):
    """The wishes for a shot from second a to b: those that overlap it by at least a third of the shorter of the two, later ones winning."""
    out = {}
    for x, y, q in scenes:
        if min(b, y) - max(a, x) > .33 * max(min(b - a, y - x), .1):
            out.update({k: v for k, v in q.items() if k not in ("from", "to", "when")})
    return out
