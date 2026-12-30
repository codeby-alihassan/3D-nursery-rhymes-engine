"""Openings and engagement moments for young children, as reusable shot templates, plus a checker for pace and overstimulation."""
from itertools import groupby
from ..animation.clips import CLIPS

HOOKS = {}


def hook(name, beats, age="1-5"):
    def deco(fn):
        HOOKS[name] = dict(fn=fn, beats=beats, age=age, doc=(fn.__doc__ or "").strip()); return fn
    return deco


def _c(name, at=(0, 0), play=(), **k): return dict(name=name, at=list(at), play=[dict(clip=c, start=a, **q) for c, a, q in play], **k)


@hook("pop_up", 4)
def pop_up(b, who, set, **k):
    """From the first frame two eyes peek over the lower edge, duck, then the star springs up, big and smiling. Curiosity, surprise and a face."""
    from ..characters.library import sheet
    w = who[0]; q = sheet(w); tall = q["body"]["height"] if "body" in q else q["h"] * q.get("scale", 1.) * (1. if q.get("bird") else 1.30); k = .27 + .20 * (tall - 1.46) if "body" in q else .34; up, low = -k * tall, -(k + .08) * tall;      # a small child has the bigger head
    return dict(set=set, camera=dict(size="medium_close" if "body" in q else "cowboy", move="reveal", amount=.35, on=[w]), cast=[_c(w, play=[("wave", -8, {}), ], path=[[b - 1, 0, 0, 0, up, "hold"], [b, 0, 0, 0, up, "hold"], [b + .45, 0, 0, 0, low, "smooth"], [b + 1.25, 0, 0, 0, 0., "pop"], [b + 4, 0, 0, 0, 0., "smooth"]], look=[dict(start=b, end=b + 8, at="camera")])], fx=[dict(kind="stars", beat=b + .7, at=[0, .3, .9], n=60)], hook="pop_up")


@hook("peekaboo", 4)
def peekaboo(b, who, set, **k):
    """Hands hide the eyes, a pause, then open wide with a laugh. The oldest game there is; babies anticipate it."""
    w = who[0]; hide = dict(cover=1., blinkL=1, blinkR=1, lspread=.35, rspread=.35, lcurl=.08, rcurl=.08); return dict(set=set, camera=dict(size="close", move="push", amount=.4, on=[w]), cast=[_c(w, play=[("idle", -9, {}), ("arms_up", b + 2, dict(blend=.3))], dials=[dict(start=b - 2, end=b + 2, fade=.25, **hide)], feel=[dict(emotion="surprised", start=b + 1.9, end=b + 3.2)], look=[dict(start=b + 2, end=b + 8, at="camera")])], fx=[dict(kind="hearts", beat=b + 2, at=[0, .2, 1.1], n=40)], hook="peekaboo")


@hook("big_face", 4)
def big_face(b, who, set, **k):
    """Starts on a huge friendly face singing the title line, then the camera flies back to show the world."""
    w = who[0]; return dict(set=set, camera=dict(size="full", move="reveal", amount=1.25, on=[w]), cast=[_c(w, play=[("groove", -8, {})], look=[dict(start=b, end=b + 8, at="camera")])], hook="big_face")


@hook("sun_rise", 4)
def sun_rise(b, who, set, **k):
    """Characters sleep, then stretch awake as the light and music arrive. Fits wake-up and good-morning songs."""
    return dict(set=set, light="golden", camera=dict(size="full", move="push", amount=.8), cast=[_c(w, ((i - (len(who) - 1) / 2) * 1.15, 0), play=[("sleep", -8, {}), ("arms_up", b + 2, dict(blend=.8))], feel=[dict(emotion="joy", start=b + 2, end=b + 8)]) for i, w in enumerate(who[:3])], hook="sun_rise")


@hook("countdown", 4)
def countdown(b, who, set, **k):
    """Four beats, four fingers' worth of bounce, then everybody jumps. Children join in counting."""
    return dict(set=set, camera=dict(size="full", move="bounce", amount=1.4), cast=[_c(w, ((i - (len(who) - 1) / 2) * 1.15, 0), play=[("groove", -8, {}), ("jump", b + 3, dict(blend=.25))], look=[dict(start=b, end=b + 8, at="camera")]) for i, w in enumerate(who[:3])], fx=[dict(kind="confetti", beat=b + 3.6, at=[0, .6, 1.4])], hook="countdown")


@hook("call_response", 8)
def call_response(b, who, set, **k):
    """The leader does a move for four beats, then everyone (and the child at home) copies it for four."""
    lead, rest = who[0], who[1:] or who[:1]; m = k.get("move", "clap"); return dict(set=set, camera=dict(size="full", move="truck_right", amount=.6), cast=[_c(lead, (-.7, 0), play=[(m, b - 4, {}), ("beckon", b + 4, dict(blend=.4)), (m, b + 5.5, dict(blend=.4))], look=[dict(start=b, end=b + 8, at="camera")])] + [_c(w, (.6 + 1.05 * i, .1), play=[("listen", b - 4, {}), (m, b + 4, dict(blend=.4))], look=[dict(start=b, end=b + 3.6, at=lead), dict(start=b + 4, end=b + 8, at="camera")]) for i, w in enumerate(rest) if w != lead], hook="call_response")


@hook("freeze", 4)
def freeze(b, who, set, **k):
    """Dance, sudden freeze on the last beat with a silly face. A laugh and a reset of attention before a new verse."""
    return dict(set=set, camera=dict(size="full"), cast=[_c(w, ((i - (len(who) - 1) / 2) * 1.15, 0), play=[("disco" if i % 2 else "twist", -8, {}), ("freeze", b + 2.5, dict(blend=.15))]) for i, w in enumerate(who[:3])], hook="freeze")


def make(name, beat, who, set="farm", id="000", **k):
    """A complete shot from a hook template."""
    if name not in HOOKS:
        raise KeyError(f"unknown hook '{name}'. Known: {', '.join(HOOKS)}")
    h = HOOKS[name]; s = h["fn"](beat, list(who), set, **k); return dict(id=id, start=beat, end=beat + k.get("beats", h["beats"]), notes=h["doc"], **s)


def suggest(theme="", energy=.6):
    """Hook names that suit a theme, best first."""
    t = theme.lower(); r = []
    for words, n in (("wake morning sun good day hello", "sun_rise"), ("hide seek boo where find peek", "peekaboo"), ("count number one two three jump", "countdown"), ("copy follow clap stomp repeat say", "call_response"), ("stop freeze dance party", "freeze")):
        k = sum(w in t for w in words.split())
        if k:
            r.append((k, n))
    return [n for _, n in sorted(r, reverse=True)] + [n for n in (("pop_up", "big_face") if energy > .4 else ("big_face", "peekaboo")) if n not in {x[1] for x in r}]


LIMITS = dict(first_face=1.5, first_change=3.0, shortest=1.2, average=(2.0, 6.5), cuts_10s=5, bursts_10s=3)


def review(show):
    """Checks a show against simple engagement and calmness rules. Returns [(ok, rule, detail)]."""
    c = show.clock; S = show.shots; T = [(float(c.time(s["start"])), float(c.time(s["end"]))) for s in S]; out = []; add = lambda ok, r, d: out.append((bool(ok), r, d)); f = S[0]; size = f.get("camera", {}).get("size", "full"); add(f.get("cast") and size not in ("wide", "establishing") or f.get("hook"), "a face within 1.5 s", f"first shot is '{size}'" + (f" with hook '{f['hook']}'" if f.get("hook") else "")); ch = [T[1][0]] if len(S) > 1 else []
    ch += [float(c.time(e["beat"])) for e in f.get("fx", [])] + [float(c.time(e["start"])) for q in f.get("cast", []) for e in q.get("play", []) if e["start"] > f["start"]] + ([.3] if f.get("camera", {}).get("move") in ("reveal", "whip_in", "bounce") else []) + ([.8] if f.get("hook") in ("pop_up", "peekaboo") else []); add(ch and min(ch) <= 3, "something changes within 3 s", f"first change at {min(ch):.1f} s" if ch else "nothing changes"); L = [b - a for a, b in T]; add(min(L) >= LIMITS["shortest"], "no shot shorter than 1.2 s", f"shortest is {min(L):.1f} s"); m = sum(L) / len(L); add(LIMITS["average"][0] <= m <= LIMITS["average"][1], "calm but lively pace (2.0-6.5 s per shot)", f"average {m:.1f} s")
    cut = [a for a, _ in T[1:]]; k = max([sum(a <= q < a + 10 for q in cut) for a in [0, *cut]]); add(k <= LIMITS["cuts_10s"], "at most 5 cuts in any 10 s", f"busiest 10 s has {k}"); fx = sorted(float(c.time(e["beat"])) for s in S for e in s.get("fx", []) if e["kind"] != "splash"); k = max([sum(a <= q < a + 10 for q in fx) for a in fx] or [0]); add(k <= LIMITS["bursts_10s"], "at most 3 effect bursts in any 10 s", f"busiest 10 s has {k}"); same = [S[i]["id"] for i in range(1, len(S)) if (S[i].get("set"), S[i].get("camera", {}).get("size"), S[i].get("camera", {}).get("yaw", 0)) == (S[i - 1].get("set"), S[i - 1].get("camera", {}).get("size"), S[i - 1].get("camera", {}).get("yaw", 0))]; add(not same, "every cut changes size, angle or place", f"no visible change into shot {', '.join(same)}" if same else "all cuts change the view"); clips = {e["clip"] for s in S for q in s.get("cast", []) for e in q.get("play", [])}; add(len(clips) >= min(4, len(S)), "enough different movements", f"{len(clips)} different clips"); g = [s["staging"] for s in S if s.get("staging")]
    if len(g) >= 8:                                   # films from before the staging library have none
        k = max(set(g), key=g.count); row = max(len(list(q)) for _, q in groupby(g)); add(g.count(k) <= .34 * len(g) and row <= 2, "varied staging", f"'{k}' in {g.count(k)} of {len(g)} shots" + (f", {row} times in a row" if row > 2 else ""))
    return out
