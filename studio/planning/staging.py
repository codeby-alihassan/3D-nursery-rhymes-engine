"""How a shot is staged: who stands where, who enters, what the camera is interested in. The director picks a different one from shot to shot, so that a film is more than people standing in the middle of the picture.

A staging changes a finished shot in place. Add one with @staging: a function of a Take."""
import math
import numpy as np
from ..animation.clips import CLIPS

STAGINGS = {}
AGAIN = dict(jump=4, spin=8, stretch=8)      # movements that play once: how many beats until they come again
OPEN = ("farm", "garden", "park", "playground", "street", "beach", "barn", "stage", "fantasy")      # room to walk across
SIDE = {"cow": 1.15, "horse": 1.25, "sheep": 1.1, "pig": 1.05, "dog": .85, "cat": .8, "duck": .7, "chick": .6}
BIG = ("jump", "spin", "stretch")            # these need room above the head: not for a close picture
HANDS_FREE_OF_STEPS = ("clap", "wave", "roll", "twist", "groove", "side_reach", "disco", "pump", "point", "honk", "nod", "rock", "drive", "arms_up", "cow", "duck", "bee", "wiggle", "eat", "wash", "stir", "brush", "twinkle", "bird")
STEPS = ("stomp", "jump", "splash", "hop", "march", "skip", "run", "walk", "tiptoe")


def acts(clip, a, b, cue=None, mirror=False, since=None, rate=2.):
    """The play list of one performer from beat a to b. A dance simply runs. A movement that plays once (a jump, a spin) happens on the sung word and again after a few beats, with a dance in between; a freeze stops the dance on the word and lets go again."""
    m = dict(mirror=True) if mirror and clip not in ("walk", "run", "skip", "march") else {}; base = dict(clip="groove", start=float(math.floor(a)) - 4, **m); lo = max(a, a if since is None else since)
    if clip in AGAIN:
        m.update(dur=round(min(max(1.65 * rate, 2.), 4.4), 2)) if clip == "spin" else None          # a turn takes at least 1.65 seconds, or the feet rub
        t = lo + .7 if cue is None or cue < lo + .5 else cue; out = [base]; n = max(CLIPS[clip].beats, m.get("dur", 0) + .7); t = max(min(t, b - m["dur"] - .1), lo + .3) if clip == "spin" else t      # and it is not cut off half way
        while t < b - .8:
            out.append(dict(clip=clip, start=round(float(t), 2), end=round(float(t + n - .4), 2), blend=.6, **m)); t += AGAIN[clip]
        return out
    if clip == "freeze":
        t = float(cue if cue is not None and cue > lo + .5 else lo + (b - lo) * .45); return [{**base, "clip": "disco"}, dict(clip="freeze", start=round(t, 2), end=round(t + 2.4, 2), blend=.3)]
    return [{**base, "clip": clip}]


def staging(name, kids=(1, 9), guests=(0, 0), beats=0, w=1., boost=None, calm=True, open=False, props=False, clips=None):
    """kids, guests: how many of each it is made for. beats: shortest shot. w: how readily it is chosen. boost(take): more of it when it fits. calm: fits a lullaby. open: needs room. props: works with something in the hands. clips: the only named movements it can show."""
    def deco(fn):
        STAGINGS[name] = dict(fn=fn, kids=kids, guests=guests, beats=beats, w=w, boost=boost, calm=calm, open=open, props=props, clips=clips, doc=(fn.__doc__ or "").strip()); return fn
    return deco


class Take:
    """One shot, seen by a staging: its people, its time and the movement the words ask for."""

    def __init__(self, shot, stars, move, named, energy, arrival, side, rg, calm=False, cue=None, rate=2.):
        self.s, self.move, self.named, self.energy, self.arrival, self.side, self.rg, self.calm, self.cue, self.rate = shot, move, named, energy, arrival, side, rg, calm, cue, rate; self.a, self.b = max(shot["start"], 0.) if shot["start"] < 0 else shot["start"], shot["end"]; self.n = self.b - self.a; self.cam = shot["camera"]
        self.kids = [c for c in shot["cast"] if c["name"] in stars]; self.guests = [c for c in shot["cast"] if c["name"] in SIDE and c["name"] not in stars]; self.grown = [c for c in shot["cast"] if c not in self.kids and c not in self.guests]; self.animals = any(c["name"] in SIDE for c in self.kids)

    def at(self, f): return self.a + f * self.n

    def settle(self, least):
        """Beats after an arrival until the feet stand (0.62 seconds, see Performance.travel) and something new may begin."""
        return max(least, .75 * self.rate - .5)

    def camera(self, **k):
        """A new camera; only what is named here."""
        self.cam.clear(); self.cam.update(k)

    def dance(self, *pool):
        """The movement of the shot: what the words name, else one of the pool, else what the director chose."""
        return self.move if self.named or not pool else pool[self.rg.randint(len(pool))]

    def play(self, c, clip, late=0., mirror=False, since=None):
        """late: beats behind the others. since: not before this beat (they are still running)."""
        c["play"] = acts(clip, self.a, self.b, self.cue, mirror, since, self.rate)
        for e in c["play"]:
            e.update(start=e["start"] + late, **({"end": e["end"] + late} if "end" in e else {}))

    def beats(self, seconds, least=0.):
        """So many seconds, in beats, but not fewer than `least`."""
        return max(seconds * self.rate, least)

    def look(self, c, *at): c["look"] = [dict(start=u, end=v, at=w, weight=.9 if w == "camera" else 1.) for u, v, w in at]

    def go(self, c, clip, start, end, src, dst, facing=0.):
        """Walks or runs from one place to another and dances on from there."""
        c["travel"] = [dict(start=start, end=end, src=[round(float(x), 2) for x in src], dst=[round(float(x), 2) for x in dst], clip=clip, end_facing=facing)]; c["at"] = [round(float(x), 2) for x in dst]

    def row(self, gap=1.12, y=0., who=None):
        """Places side by side."""
        L = who or self.kids; return [((k - (len(L) - 1) / 2) * gap, y) for k in range(len(L))]


def lone(q): return len(q.kids) + len(q.grown) + len(q.guests)


@staging("front", w=.55, guests=(0, 9), props=True)
def front(q):
    """Side by side towards the camera, everybody at once."""


@staging("run_in", (1, 4), (0, 1), beats=6, w=1.1, boost=lambda q: 2.2 if q.arrival else 1., calm=False, open=True)
def run_in(q):
    """They run into the empty picture from the side, stop on the beat and dance."""
    t = q.a + min(q.beats(1.5), .55 * q.n); d = 2.5; side = q.side if not q.guests else -np.sign(q.guests[0]["at"][0]) or 1      # not through the animal
    for c in q.kids + q.grown:
        x, y = c["at"]; q.play(c, q.dance("jump", "arms_up", "pump", "clap"), since=t + q.settle(.3)); q.go(c, "run", q.a - .4, t, (x + side * d, y + .12), (x, y)); q.look(c, (t, q.b + 1, "camera"))
    q.camera(size="full", target=[0, 0, .82], dolly=(1.22 if q.move == "jump" or not q.named else 1.10) + .12 * max(lone(q) - 2, 0), yaw=-q.side * 7, move="push", amount=.35, fstop=6.); q.s["faces_from"] = float(t)


@staging("walk_up", (1, 3), beats=7, w=.9, boost=lambda q: 1.8 if q.arrival else .8, open=True)
def walk_up(q):
    """Seen from behind they walk towards the place, then turn round to us, surprised and happy."""
    t = q.at(.42); n = (t - q.a + 1.) * CLIPS["walk"].travel
    for c, (x, y) in zip(q.kids, q.row(1.12)):
        q.play(c, q.dance("wave", "arms_up", "groove"), since=t + q.settle(1.)); q.go(c, "walk", q.a - 1., t, (x, y - .45), (x, y - .45 + n)); q.look(c, (t + .6, q.b + 1, "camera")); c["feel"] = [dict(emotion="surprised", start=t + .2, end=t + 1.4)]
    q.camera(size="wide", yaw=q.side * 6, move="push", amount=.9, height="eye", dolly=.92); q.s["faces_from"] = float(t + 1.3)


@staging("skip_along", (1, 3), beats=6, w=1., open=True, clips=("skip", "run", "walk", "march", "horse"))
def skip_along(q):
    """They skip through the place, half towards us, and the camera goes with them."""
    clip = q.move if q.named and q.move in ("run", "walk", "march", "horse") else "skip"; sp = dict(skip=1.15, walk=1.25, march=1.2, run=.62, horse=1.3)[clip]; sp = min(sp, 1.9 / q.rate); L = min(sp * CLIPS[clip].travel * (q.n + 2), 3.6); f = math.radians(64); d = np.array([math.sin(f) * q.side, -math.cos(f)]); yaw = 34 * q.side; r = np.array([math.cos(math.radians(yaw)), math.sin(math.radians(yaw))])
    for c, (x, _) in zip(q.kids, q.row(1.08)):
        m = r * x + (0, .15); q.play(c, "groove"); q.go(c, clip, q.a - 1., q.b + 1., m - d * L / 2, m + d * L / 2); q.look(c, (q.at(.15), q.at(.85), "camera"))
    q.camera(size="full", yaw=yaw, move="static", dolly=1.06)
    q.cam["follow"] = 1.


@staging("low_hero", guests=(0, 1), w=.9, boost=lambda q: 1.7 if q.move in ("jump", "hop", "arms_up", "pump", "stomp") else .8, calm=False, props=True)
def low_hero(q):
    """From close to the ground: small children become giants against the sky."""
    for c in q.kids:
        q.play(c, q.dance("jump", "pump", "arms_up", "disco"), mirror=c["play"][0].get("mirror", False)) if not q.s.get("props") else None; q.look(c, (q.a, q.b + 1, "camera"))
    q.camera(size="full", yaw=q.side * 17, height=-10, move="push", amount=.8, dolly=.80)


@staging("from_above", guests=(0, 1), w=.8, props=True, boost=lambda q: 1.4 if q.arrival or q.move in ("spin", "twinkle", "bird", "airplane") else 1.)
def from_above(q):
    """The camera looks down, they look up and reach for it."""
    for c in q.kids:
        q.play(c, q.dance("arms_up", "wave", "spin")) if not q.s.get("props") else None; q.look(c, (q.a, q.b + 1, "camera"))
    q.camera(size="full", yaw=-q.side * 12, height=27, move=("orbit_left", "orbit_right")[q.side > 0], amount=.9, dolly=.88)


@staging("near_far", (2, 3), beats=4, w=1.1, props=True, boost=lambda q: 0. if q.move in BIG else 1.)
def near_far(q):
    """One child close to us at the side of the picture, the others dance further back."""
    k = q.rg.randint(len(q.kids)) if not q.s.get("props") else next((i for i, c in enumerate(q.kids) if c["name"] == q.s["props"][0].get("hold")), 0); lead, rest = q.kids[k], [c for i, c in enumerate(q.kids) if i != k] + q.grown; s = q.side; lead.update(at=[-s * .42, -1.1], facing=-s * -8); q.look(lead, (q.a, q.b + 1, "camera")); q.cam_on = lead["name"]
    if not q.s.get("props"):
        q.play(lead, q.dance("groove", "clap", "wave", "rock"))
    for j, c in enumerate(rest):
        c["at"] = [round(s * (.46 + 1.05 * j), 2), 1.15 + .15 * j]
    q.camera(size="medium", on=[lead["name"]], offset=[-s * .20, .0], move=("truck_left", "truck_right")[s > 0], amount=.35, fstop=8.)


@staging("face_to_face", (2, 2), beats=4, w=1., boost=lambda q: 1.8 if q.move in ("clap", "roll", "stomp", "twist") else 1., clips=HANDS_FREE_OF_STEPS + ("stomp",))
def face_to_face(q):
    """Two friends turn to each other and share the movement, then both laugh into the camera."""
    m = q.dance("clap", "roll", "twist"); t = q.at(.55)
    for c, k in zip(q.kids, (-1, 1)):
        other = q.kids[0 if k > 0 else 1]["name"]; c.update(at=[k * .66, 0.], facing=-k * 46); q.play(c, m, mirror=k > 0 and m not in ("walk", "run", "skip", "march")); q.look(c, (q.a, t, other), (t, q.b + 1, "camera")); c["feel"] = [dict(emotion="joy", start=t, end=q.b + 1)]
    for c in q.grown:
        c["at"] = [q.side * 1.9, .8]
    q.camera(size="cowboy", yaw=q.side * 5, move="push", amount=.6)


@staging("boots_up", (1, 3), beats=5, w=.0, boost=lambda q: 1., calm=False, clips=STEPS)
def boots_up(q):
    """Starts on the dancing feet, then the camera rises to the laughing faces."""
    for c, (x, y) in zip(q.kids, q.row(.98)):
        c["at"] = [round(x, 2), y]; q.look(c, (q.a, q.b + 1, "camera"))
    k = max(len(q.kids) - 1, 0); q.camera(size="full", target=[0, -.05, .20], to=[0, 0, .84], dolly=[.50 + .22 * k, 1.05 + .10 * k], yaw=q.side * 10, fstop=6.); q.s["faces_from"] = float(q.at(.74))


@staging("pop_ups", (1, 3), beats=4, w=.7, calm=False, boost=lambda q: 0. if q.move in BIG else 1.)
def pop_ups(q):
    """One face after another springs up from the lower edge, very close."""
    P = [(0, 0)] if len(q.kids) == 1 else [(-.46, 0.), (.46, .10), (0., .76)]
    for i, (c, (x, y)) in enumerate(zip(q.kids, P)):
        t = q.a + .1 + q.beats(.38, .8) * i; z = -.98; up = q.beats(.5, .8); q.play(c, q.dance("wave", "groove", "clap")); c.update(at=[x, y], path=[[q.a - 2, x, y, 0, z, "hold"], [t, x, y, 0, z, "hold"], [t + up, x, y, 0, 0., "pop"], [q.b + 2, x, y, 0, 0., "smooth"]]); q.look(c, (q.a, q.b + 1, "camera")); c["feel"] = [dict(emotion="joy", start=t + .3, end=q.b + 1)]
    q.camera(size="medium", target=[0, .1, 1.12], dolly=.98, move="static", fstop=6.); q.s["faces_from"] = float(t + up)


@staging("canon", (2, 5), beats=6, w=.9, props=True)
def canon(q):
    """In a slanting row, one behind the other; the movement runs through them like a wave."""
    n = len(q.kids); m = q.dance("side_reach", "arms_up", "wave", "clap")
    for k, c in enumerate(q.kids):
        c.update(at=[round((k - (n - 1) / 2) * .86 * q.side, 2), round((k - (n - 1) / 2) * .62, 2)]); q.look(c, (q.a, q.b + 1, "camera"))
        if not q.s.get("props"):
            q.play(c, m, late=.5 * k)
    for c in q.grown:
        c["at"] = [round(-q.side * (.86 * n / 2 + .9), 2), .9]
    q.camera(size="cowboy", yaw=q.side * 8, move=("orbit_right", "orbit_left")[q.side > 0], amount=.4, dolly=1.04)


@staging("spotlight", (2, 5), beats=4, w=1., props=True)
def spotlight(q):
    """One is the star in front, the others clap and watch."""
    if q.s.get("props"):
        lead = next((c for c in q.kids if c["name"] == q.s["props"][0].get("hold")), q.kids[0])
    else:
        lead = q.kids[q.rg.randint(len(q.kids))]; q.play(lead, q.dance("spin", "disco", "twist", "arms_up"))
    rest = [c for c in q.kids if c is not lead] + q.grown; lead["at"] = [-.42 * q.side if len(rest) == 1 else 0., -.42]; q.look(lead, (q.a, q.b + 1, "camera"))
    for j, c in enumerate(rest):
        s = q.side if j % 2 == 0 else -q.side; x = s * (.78 if len(rest) == 1 else 1.12 + .92 * (j // 2)); c.update(at=[round(x, 2), round(.42 + .25 * (j // 2), 2)], facing=-s * 26); q.play(c, "clap", mirror=j % 2 == 1); q.look(c, (q.a, q.at(.7), lead["name"]), (q.at(.7), q.b + 1, "camera"))
    q.camera(size="full", yaw=-q.side * 8, move="push", amount=.8)


@staging("big_face", (1, 9), beats=0, w=.75, clips=("nod", "groove", "rock", "wave", "clap", "honk", "eat", "twinkle", "freeze", "cow", "duck", "bee"))
def big_face(q):
    """Only one face, big and warm: the moment the child at home is sung to."""
    c = q.kids[q.rg.randint(len(q.kids))]; q.s["cast"] = [c]; c.update(at=[0, 0], facing=q.side * 6); q.play(c, q.dance("nod", "groove", "rock")); q.look(c, (q.a, q.b + 1, "camera")); c["feel"] = [dict(emotion="happy", start=q.a - 1, end=q.b + 1)]; q.camera(size="medium_close", yaw=q.side * 9, move="push", amount=.7)


@staging("animal_star", (0, 9), (1, 2), w=1.5, clips=("cow", "duck", "bee", "horse", "bird"))
def animal_star(q):
    """The animal alone, close and funny, singing its own sound."""
    g = q.guests[0]; q.s["cast"] = [g]; g.update(at=[0, 0], facing=-q.side * 16); q.look(g, (q.a, q.b + 1, "camera")); q.camera(size="cowboy", yaw=-q.side * 4, move="push", amount=.7, height=0, dolly=1.14)


@staging("meet", (1, 2), (1, 2), beats=4, w=1.4, clips=("cow", "duck", "bee", "horse", "bird", "wave", "point", "clap", "nod", "hug"))
def meet(q):
    """The children turn to the animal, it turns to them; then all of them look at us."""
    s, t = q.side, q.at(.6); g = q.guests[0]; w = SIDE[g["name"]]; q.s["cast"] = [c for c in q.s["cast"] if c not in q.guests[1:]]; g.update(at=[round(s * w * .78, 2), .10], facing=-s * 34)
    for j, c in enumerate(q.kids):
        c.update(at=[round(-s * (.42 + .98 * j), 2), round(.0 + .25 * j, 2)], facing=s * (44 - 8 * j)); q.play(c, q.dance("point", "wave", "clap")); q.look(c, (q.a, t, g["name"]), (t, q.b + 1, "camera")); c["feel"] = [dict(emotion="love", start=q.a - 1, end=q.b + 1)]
    q.camera(size="full", yaw=-s * 5, move="push", amount=.7, dolly=.97)


@staging("sandwich", (2, 2), (1, 1), beats=4, w=1.1, calm=False)
def sandwich(q):
    """The animal in the middle, a child on each side."""
    g = q.guests[0]; w = max(SIDE[g["name"]], .95); g.update(at=[0, .25 if w > 1 else -.1], facing=0)
    for c, k in zip(q.kids, (-1, 1)):
        c.update(at=[round(k * w * 1.06, 2), 0.], facing=-k * 14); q.look(c, (q.a, q.at(.4), g["name"]), (q.at(.4), q.b + 1, "camera"))
    q.camera(size="full", yaw=q.side * 7, move=("orbit_left", "orbit_right")[q.side > 0], amount=.6, dolly=.98)


def choose(q, used, count, back=4):
    """The staging that fits best and was not seen in the last few shots. When that leaves only the plain row, and the plain row was there just now, something seen a little earlier is the lesser evil."""
    held = bool(q.s.get("props")); G, K = len(q.guests), len(q.kids); W = {}
    for k, v in STAGINGS.items():
        if not v["kids"][0] <= K <= v["kids"][1] or not v["guests"][0] <= G <= v["guests"][1] or q.n < v["beats"] - 1e-6 or q.calm and not v["calm"] or held and not v["props"] or v["open"] and (q.s.get("set") not in OPEN or q.animals) or q.grown and k in ("face_to_face", "canon", "walk_up", "skip_along", "boots_up", "pop_ups", "near_far"):
            continue
        if q.named and v["clips"] is not None and q.move not in v["clips"] or k in used[-back:]:
            continue
        w = (1. if v["clips"] and q.named and k == "boots_up" else v["w"]) * (v["boost"](q) if v["boost"] else 1.) / (1 + 1.1 * count.get(k, 0))
        if w > 0:
            W[k] = w
    if not W:
        return choose(q, used, count, back // 2) if back > 1 and used[-1:] == ["front"] else "front"
    n = list(W); p = np.array([W[k] for k in n]) ** 1.5; return n[int(q.rg.choice(len(n), p=p / p.sum()))]


def direct(shots, stars, moves, calm=False, seed=0, rate=2., wants=None):
    """Stages every shot between the opening and the ending. moves: per shot (clip, named by the words, energy, beat of that word). rate: beats per second. wants: {shot: staging} from the brief, used where the number of people fits. Returns the names used, in order."""
    rg = np.random.RandomState(seed * 31 + 5); used, count, side = [], {}, 1
    for i, s in enumerate(shots):
        if i == 0 or i == len(shots) - 1 or s.get("hook") or s.get("set") == "bus" or not s.get("cast"):
            continue
        m, named, e, cue = moves[s["id"]]; side = -side; q = Take(s, stars, m, named, e, s.get("set") != shots[i - 1].get("set"), side, rg, calm, cue, rate); k = choose(q, used, count); w = (wants or {}).get(s["id"]); k = w if w and STAGINGS[w]["kids"][0] <= len(q.kids) <= STAGINGS[w]["kids"][1] and STAGINGS[w]["guests"][0] <= len(q.guests) <= STAGINGS[w]["guests"][1] else k; STAGINGS[k]["fn"](q); used.append(k); count[k] = count.get(k, 0) + 1; s["staging"] = k
        if k != "front":
            s["notes"] = s.get("notes", "") + f"; {k.replace('_', ' ')}: {STAGINGS[k]['doc'][0].lower()}{STAGINGS[k]['doc'][1:].rstrip('.')}"
        alive = {c["name"] for c in s["cast"]}; s["props"] = [p for p in s.get("props", []) if p.get("hold") in (None, *alive)] if s.get("props") else s.get("props")
        if not s.get("props"):
            s.pop("props", None)
    return used
