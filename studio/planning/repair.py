"""Corrects planned shots by itself. The scene check builds every shot without rendering it and says what is wrong; here every
kind of fault has a remedy. A shot is changed, built and checked again, first gently, then firmly, and in the end it gets a
plain staging that has the best chance to work. The best version that was seen is kept, never a worse one.

    notes = mend(show, folder)          # changes show.d in place, remembers results in folder/checks.json"""
import copy
import json
import math
import re
from pathlib import Path

ROUNDS = 3                                   # gentle, firm, plain
QUIET = ("groove", "side_reach", "rock", "nod", "clap", "wave", "lullaby", "listen", "idle", "sit", "drive", "honk")      # movements with both feet on the ground
WIDER = ("extreme_close", "close", "medium_close", "medium", "cowboy", "full", "wide")
REMEDIES = {}


def remedy(name):
    """A function of (shot, names concerned, firm) for one check of the scene report. It returns what it did in a few words, or None."""
    def deco(fn):
        REMEDIES[name] = fn; return fn
    return deco


def _bus(s): return s.get("set") == "bus"
def _who(s, names): return [c for c in s.get("cast", []) if not names or c["name"] in names]


def _scale(v, k, top=1.7): return [round(min(x * k, top), 3) for x in v] if isinstance(v, (list, tuple)) else round(min((v or 1.) * k, top), 3)


def _back(s, k): m = s.setdefault("camera", {}); m["dolly"] = _scale(m.get("dolly", 1.), k)


def _wider(s):
    m = s.setdefault("camera", {}); z = m.get("size", "full"); z in WIDER[:-1] and m.update(size=WIDER[WIDER.index(z) + 1])


def _still(s, c, clip=None):
    """The character stays in place. clip: what it does there; left out, its own movement if that one is quiet."""
    for k in ("travel", "path"):
        c.pop(k, None)
    old = next((q["clip"] for q in c.get("play", []) if q["clip"] != "groove"), "groove"); s.pop("faces_from", None) if not any(q.get("travel") or q.get("path") for q in s["cast"]) else None
    c["play"] = [dict(clip=clip or (old if old in QUIET else "groove"), start=float(math.floor(s["start"])) - 4)]


def _spread(s, k):
    """Moves everybody away from the middle of the group, sideways more than in depth."""
    L = [c for c in s["cast"] if c.get("at")]
    if len(L) < 2:
        return
    mx, my = (sum(c["at"][i] for c in L) / len(L) for i in (0, 1))
    for c in L:
        x, y = c["at"][:2]; nx, ny = mx + (x - mx) * k, my + (y - my) * (1 + (k - 1) * .5); dx, dy = nx - x, ny - y; c["at"] = [round(nx, 2), round(ny, 2), *c["at"][2:]]
        for q in c.get("travel", []):
            q["src"], q["dst"] = ([round(p[0] + dx, 2), round(p[1] + dy, 2)] for p in (q["src"], q["dst"]))
        for q in c.get("path", []):
            q[1], q[2] = round(q[1] + dx, 2), round(q[2] + dy, 2)


@remedy("faces in frame")
def _frame(s, names, firm):
    m = s.setdefault("camera", {}); _back(s, 1.12 if not firm else 1.2); m.update(offset=[0, 0]) if m.get("offset") else None
    if firm:
        m["yaw"] = round(m.get("yaw", 0) * .6, 1); m.update(move="static") if m.get("move") in ("reveal", "whip_in", "crane_up", "crane_down", "truck_left", "truck_right", "pan_left", "pan_right") else None
        if m.get("target") is None and m.get("size", "full") not in ("full", "wide"):
            _wider(s); m["dolly"] = 1.05
    return "camera further back"


@remedy("faces visible")
def _seen(s, names, firm):
    m = s.setdefault("camera", {})
    if _bus(s):
        m["yaw"] = 8. if abs(m.get("yaw", 0)) < 40 else m["yaw"]; return "view straighter"
    m["yaw"] = round(m.get("yaw", 0) * (.4 if not firm else 0), 1); _spread(s, 1.15 if not firm else 1.3); [s["cast"][k].update(at=[c["at"][0], round(c["at"][1] + .35, 2)]) for k, c in enumerate(s["cast"]) if firm and c["name"] not in names and c.get("at") and not c.get("travel")]; return "people further apart, view straighter"


@remedy("no collisions")
def _apart(s, names, firm):
    if _bus(s):
        k = [c for c in s["cast"] if c.get("at") and c["at"][0] < 1.4]; [c.update(at=[round(c["at"][0] * 1.08, 2), c["at"][1]]) for c in k]; return "seats further apart"
    _spread(s, 1.22 if not firm else 1.45); _back(s, 1.05 if not firm else 1.12); [_still(s, c) for c in _who(s, names) if firm and c.get("travel")]; return "people further apart"


@remedy("camera placement")
def _camera(s, names, firm):
    m = s.setdefault("camera", {}); m["move"] = "static"
    if firm:
        m["yaw"] = 0. if not _bus(s) else m.get("yaw", 0); m["height"] = 4
    elif isinstance(m.get("height"), (int, float)) and m["height"] < -4:
        m["height"] = -4
    m["dolly"] = _scale(m.get("dolly", 1.), .92); return "camera holds still, a little nearer"


def _calmer(s, names, firm, done):
    """Gently: the same movement with more time and a shorter way, because it may be the one the words ask for. Firmly: the movement goes."""
    soft = False
    for c in _who(s, names):
        P, T = c.get("play", []), c.get("travel", [])
        if firm or c.get("path") or not T and len(P) < 2:
            _still(s, c, "groove" if firm else None); continue
        soft = True
        for q in P[1:]:
            q["blend"] = round(min(1.6 * q.get("blend", .5), 1.2), 2)
            if "dur" in q:
                q["dur"] = round(1.25 * q["dur"], 2); q["start"] = round(max(q["start"] - .15 * q["dur"], s["start"] + .2), 2)
                if "end" in q:
                    q["end"] = round(max(q["end"], q["start"] + q["dur"] + .6), 2)
        for q in T:
            q["src"] = [round(b + .8 * (a - b), 2) for a, b in zip(q["src"], q["dst"])]
    return "the same movement, gentler" if soft else done


@remedy("no sliding feet")
def _slide(s, names, firm): return _calmer(s, names, firm, "steadier steps")


@remedy("no jerks")
def _jerk(s, names, firm):
    [c.pop("look", None) for c in _who(s, names) if firm]; return _calmer(s, names, firm, "smoother movement")


@remedy("keeps moving")
def _statue(s, names, firm): return _calmer(s, names, True, "a livelier movement")


@remedy("clothes fit")
def _skirt(s, names, firm): return _calmer(s, names, firm, "smaller steps")


@remedy("feet on the ground")
def _ground(s, names, firm): return _calmer(s, names, firm, "feet stay down")


@remedy("hands outside head")
def _hands(s, names, firm):
    for c in _who(s, names):
        c.pop("reach", None); c.pop("overlay", None)
    if firm:
        s["props"] = [p for p in s.get("props", []) if p.get("hold") not in names]; s["props"] or s.pop("props")
    return _calmer(s, names, firm, "hands away from the face")


def plain(s):
    """The staging that is hardest to get wrong: side by side with room, facing us, quiet feet, a camera that holds still. People, place, light, props, feelings and words stay."""
    L = [c for c in s.get("cast", [])]; s["camera"] = dict(size="medium" if len(L) == 1 else "full", move="static", dolly=1.12)
    from .staging import SIDE
    if _bus(s):
        s["camera"].update(size="cowboy", yaw=6., dolly=1.2); [_still(s, c) for c in L if c.get("at") and c["at"][0] < 1.4]; s["staging"] = "plain"; return "plain staging on the bus"
    w = [SIDE.get(c.get("who") or c["name"], .62) for c in L]; x, X = 0., []
    for i, k in enumerate(w):
        x += (w[i - 1] + k) if i else 0.; X.append(x)
    for c, p in zip(L, X):
        c["at"] = [round(p - (X[0] + X[-1]) / 2, 2), 0.]; c["facing"] = 0; a = c.get("who") or c["name"]; [c.pop(k, None) for k in ("travel", "path", "reach", "overlay")]
        if a not in SIDE:
            _still(s, c); c["look"] = [dict(start=s["start"], end=s["end"] + 1, at="camera", weight=.8)]
    s.pop("faces_from", None); s.pop("hook", None) if s.get("hook") else None; s["staging"] = "plain"; return "plain staging"


def names_in(s, detail): return [c["name"] for c in s.get("cast", []) if re.search(rf"\b{re.escape(c['name'])}\b", detail or "")]


def weigh(findings): return sum(0 if f["ok"] else 1. if f["level"] == "error" else .3 for f in findings)


def cure(s, findings, turn):
    """One round of remedies on a shot. turn 0 gentle, 1 firm, 2 and later the plain staging. Returns what was done."""
    bad = [f for f in findings if not f["ok"]]
    if turn >= ROUNDS - 1:
        return [plain(s)]
    done = []
    for k in dict.fromkeys(f["check"] for f in bad):
        if k in REMEDIES:
            t = REMEDIES[k](s, sorted({n for f in bad if f["check"] == k for n in names_in(s, f["detail"])}), turn > 0); t and t not in done and done.append(t)
    return done


def finger(show, s, step): return show.key(s, ["scene check", step])


def mend(show, folder=None, shots=None, step=1, rounds=ROUNDS, log=print, check=None, save=None, change=True):
    """Checks all shots and corrects the ones with faults. check(show, ids): list of findings as dictionaries (left out: the real scene check).
    save(show): called after every shot, so that an interrupted run goes on where it stopped. change: False only checks.
    Returns dict(checked, clean, repaired, open): repaired and open list what was done and what is still wrong."""
    from .show import Show
    p = Path(folder or show.folder) / "checks.json"; seen = json.loads(p.read_text()) if p.exists() else {}; rep = dict(checked=0, clean=0, repaired=[], open=[])
    if check is None:
        from ..qc.report import scene_report
        check = lambda sh, ids: [f.dict() for f in scene_report(sh, ids, step, log=lambda *a, **k: None) if f.shot]

    def look(s):
        k = finger(show, s, step)
        if k not in seen:
            one = Show({**show.d, "shots": [s]}, show.folder)              # only this shot: the rest of the film does not matter here
            try:
                seen[k] = [f for f in check(one, [s["id"]]) if not f["ok"]]
            except Exception as e:                   # a shot that cannot even be built is a fault like any other
                seen[k] = [dict(check="can be built", ok=False, detail=f"{type(e).__name__}: {e}", shot=s["id"], frames=[], level="error")]
            t = p.with_suffix(".tmp"); t.write_text(json.dumps(seen, indent=0)); t.replace(p)
        return seen[k]

    for i, s in enumerate(show.shots):
        if shots and s["id"] not in shots:
            continue
        F = look(s); rep["checked"] += 1; best, score, did = copy.deepcopy(s), weigh(F), []; first = list(F); cur, G = s, F
        for turn in range(rounds if change and score >= 1 else 0):
            cur = copy.deepcopy(best); done = cure(cur, G, turn)
            if not done:
                continue
            H = look(cur); log(f"shot {s['id']}: {', '.join(sorted({f['check'] for f in G if not f['ok']}))} -> {', '.join(done)}: " + ("clean" if not weigh(H) else f"{len(H)} finding(s) left"))
            if weigh(H) < score:
                best, score, G, did = cur, weigh(H), H, did + done
            if score < 1:
                break
        if did:
            best["notes"] = best.get("notes", "") + "; corrected: " + ", ".join(dict.fromkeys(did)); show.shots[i] = best; rep["repaired"].append(dict(shot=s["id"], found=sorted({f["check"] for f in first}), done=list(dict.fromkeys(did)))); save and save(show)
        left = [f for f in (G if did else first) if not f["ok"]]; rep["clean"] += not left; rep["open"] += [dict(shot=s["id"], check=f["check"], detail=f["detail"], level=f["level"]) for f in left]
        if not did:
            log(f"shot {s['id']}: " + ("clean" if not left else f"{len(left)} finding(s) stay: " + "; ".join(f["detail"] for f in left[:3])))
    return rep
