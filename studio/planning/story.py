"""Story arcs: something is missing, somebody is shy, friends join one after the other. A film is more than places and dances when the first
minute asks a question that the last one answers.

An arc has four acts: beginning, middle, turn and ending. It decides who is there yet (`present`), and what they feel, hold and look at (`tell`).
It works on the shots the director has planned and never touches a movement that the words name. Add one with @arc: a function of a Tale."""
import re
import numpy as np

ARCS = {}
ACTS = ((0., .24, "beginning"), (.24, .60, "middle"), (.60, .80, "turn"), (.80, 1.01, "ending"))
FREE = ("groove", "side_reach", "rock", "twist", "walk", "skip", "lullaby", "nod", "hop", "listen", "idle")      # movements that leave the hands free
TOYS = dict(teddy="both", ball="both", balloon="L", book="both", lantern="L", wand="L", umbrella="L", toothbrush="L", bucket="L")


def arc(name, words="", themes=(), kids=(1, 9), grown=0, places=1, w=1., calm=True, about=""):
    """words and themes: what the song sings about when this story fits. kids: how many children it needs. grown: grown-ups needed. places: how many places the film visits at least. calm: fits a lullaby. about: one sentence with {hero}, {friend}, {toy}, {grown}, {all}, {goal}."""
    def deco(fn):
        ARCS[name] = dict(fn=fn, words=set(words.split()), themes=themes, kids=kids, grown=grown, places=places, w=w, calm=calm, about=about, doc=(fn.__doc__ or "").strip()); return fn
    return deco


def choose(text, theme, stars, grown, places, calm=False, recent=(), seed=0):
    """Name of the arc that fits the song best. recent: arcs of the last films, newest first."""
    W = set(re.findall(r"[a-z]+", (text or "").lower())); rg = np.random.RandomState(seed * 101 + 13); S = {}
    for k, v in ARCS.items():
        if v["kids"][0] <= len(stars) <= v["kids"][1] and len(grown) >= v["grown"] and places >= v["places"] and (v["calm"] or not calm):
            S[k] = v["w"] * (.4 + min(len(W & v["words"]), 4) * .45 + 1.1 * (theme in v["themes"])) * (1 - (.75, .5, .3, .15)[min(recent.index(k), 3)] if k in recent else 1.) + .25 * rg.rand()
    return max(S, key=S.get) if S else "together"


class Tale:
    """One film while its story is being told."""

    def __init__(self, name, cast, stars, end, home="", goal="", toys=(), hero=None, toy=None, friend=None, rg=None):
        self.name = name if name in ARCS else "together"; self.cast, self.stars, self.end = list(cast), list(stars), max(end, 1.); self.grown = [c for c in cast if c not in stars]; self.rg = rg or np.random.RandomState(0); L = self.stars or self.cast
        self.hero = hero if hero in self.cast else L[-1] if self.name in ("shy_star", "first_time") else L[0]; self.friend = friend if friend in self.cast else next((c for c in L if c != self.hero), self.hero); self.toy = toy if toy in TOYS else next((t for t in toys if t in TOYS), "teddy"); self.home, self.goal = home, goal or home
        n = lambda c: c.replace("_", " ").capitalize(); self.about = ARCS[self.name]["about"].format(hero=n(self.hero), friend=n(self.friend), toy=self.toy.replace("_", " "), grown=n(self.grown[0]) if self.grown else n(self.friend), all=(", ".join(map(n, self.cast[:-1])) + " and " if len(self.cast) > 1 else "") + n(self.cast[-1]), goal=self.goal)

    def u(self, beat): return float(np.clip(beat / self.end, 0, 1))
    def act(self, beat): return next(n for a, b, n in ACTS if a <= self.u(beat) < b)

    def present(self, beat, people):
        """Who can be in a shot that starts at this beat. Only stories in which friends arrive one by one hold anybody back."""
        if self.name != "gather" or len(self.stars) < 2:
            return people
        order = [self.hero] + [c for c in self.cast if c != self.hero]; n = 1 + int(self.u(beat) / .72 * len(order)); here = order[:n]; return [c for c in people if c in here] or here[-2:]

    # ---- tools for the arcs
    def shots(self, S, *acts):
        """Shots of these acts, without the opening."""
        return [s for i, s in enumerate(S) if i and self.act(max(s["start"], 0.)) in acts]

    @staticmethod
    def who(s, name): return next((c for c in s.get("cast", []) if c["name"] == name), None)

    @staticmethod
    def feel(c, emotion, a, b, amount=1.):
        """A feeling for part of the shot. It replaces what was felt at the same time."""
        c["feel"] = [q for q in c.get("feel", []) if q["end"] <= a + .01 or q["start"] >= b - .01] + [dict(emotion=emotion, start=round(float(a), 2), end=round(float(b), 2), amount=amount)]

    def free(self, s, c):
        """May the story change what this one does here? Not if the words name the movement, or they are on their way."""
        return not s.get("_named") and not c.get("travel") and not c.get("path") and s.get("set") != "bus" and c["name"] not in ANIMALS()

    def play(self, s, c, clip, late=0.):
        if self.free(s, c):
            c["play"] = [dict(clip=clip, start=float(np.floor(s["start"])) - 4 + late)]; return True
        return False

    def hold(self, s, c, prop, sure=False):
        """Puts something into the hands, if they are free. sure: the story needs it here, so this one stops the named movement; the others go on with it."""
        if c["name"] in ANIMALS() or c.get("travel") or c.get("path") or c.get("reach") or any(p.get("hold") == c["name"] for p in s.get("props", [])):
            return False
        if any(q["clip"] not in FREE for q in c.get("play", [])) and not self.play(s, c, "groove"):
            if not sure or s.get("set") == "bus":
                return False
            c["play"] = [dict(clip="groove", start=float(np.floor(s["start"])) - 4)]
        s.setdefault("props", []).append(dict(prop=prop, hold=c["name"], side=TOYS.get(prop, "L"))); return True

    def drop(self, s, prop): s["props"] = [p for p in s.get("props", []) if p.get("prop") != prop or not p.get("hold")]; s["props"] or s.pop("props")

    def note(self, s, text):
        for c in self.cast:
            text = re.sub(rf"\b{re.escape(c)}\b", c.capitalize(), text)
        s["story"] = (s["story"] + " " if s.get("story") else "") + text

    @staticmethod
    def look(c, at, a, b): c["look"] = [dict(start=float(a), end=float(b), at=at, weight=1.)] + [q for q in c.get("look", []) if q["start"] >= b - .01 or at == "camera"]


def ANIMALS():
    from .treatment import ANIMAL_STARS
    return ANIMAL_STARS


@arc("together", w=.5, about="{all} sing and dance; the joy grows from small to big and ends with everybody.")
def together(t, S):
    """No conflict: the feeling simply grows from quiet to overflowing."""
    for act, f in (("beginning", "curious"), ("turn", "joy"), ("ending", "joy")):
        for s in t.shots(S, act)[:2]:
            for c in s["cast"]:
                c["name"] in t.cast and not c.get("feel") and t.feel(c, f, s["start"], s["end"] + 1, .7)


@arc("shy_star", "dance dancing sing singing together friend friends play learn try brave shy move clap", ("party", "play", "school", "animals"), kids=(2, 9), w=1.1, about="{hero} is too shy to join in. {friend} shows how it goes, and in the end {hero} leads the dance.")
def shy_star(t, S):
    """One stands aside and watches, tries it half a beat late, is encouraged, and leads the ending."""
    h, f = t.hero, t.friend
    for s in t.shots(S, "beginning"):
        if (c := t.who(s, h)):
            t.feel(c, "shy", s["start"] - 1, s["end"] + 1, .9); t.play(s, c, "listen"); t.look(c, f, s["start"], s["end"] + 1) if t.who(s, f) else None; t.note(s, f"{h} only watches.")
    M = t.shots(S, "middle")
    for i, s in enumerate(M):
        if (c := t.who(s, h)):
            t.feel(c, "curious", s["start"] - 1, s["end"] + 1, .8); t.note(s, f"{h} tries it, a little late."); m = next((q["play"][0]["clip"] for q in s["cast"] if q["name"] != h and len(q.get("play", [])) == 1), "groove"); t.play(s, c, m if i > len(M) // 3 and m not in ("walk", "run", "skip", "march") else "nod", late=.5)
    done = False
    for s in t.shots(S, "turn"):
        if (c := t.who(s, h)):
            t.feel(c, "proud" if not done else "happy", s["start"], s["end"] + 1); done = True; t.note(s, f"Now {h} can do it.")
            for q in s["cast"]:
                if q["name"] in t.cast and q["name"] != h and q["name"] not in ANIMALS():
                    t.look(q, h, s["start"], (s["start"] + s["end"]) / 2)
    for s in t.shots(S, "ending"):
        if (c := t.who(s, h)):
            t.feel(c, "joy", s["start"] - 1, s["end"] + 1); t.note(s, f"{h} leads.")


@arc("gather", "friends friend join come along together everybody all more farm animals bus ride hello", ("animals", "travel", "party", "play", "family"), kids=(3, 9), places=2, w=1.2, about="{hero} starts alone. At every place somebody joins in, until {all} celebrate together.")
def gather(t, S):
    """Begins alone; a friend joins at every stop; everybody is there at the end."""
    seen = {t.hero} | set([c for c in t.cast if c not in t.stars][:1] if any(s.get("set") == "bus" for s in S) else [])      # the one at the wheel was there all the time
    for s in S[1:]:
        new = [c for c in s["cast"] if c["name"] in t.cast and c["name"] not in seen]
        for c in new:
            t.feel(c, "happy", s["start"], s["end"] + 1); t.play(s, c, "wave"); t.note(s, f"{c['name']} joins.")
        for c in s["cast"]:
            if new and c["name"] in seen and c["name"] in t.cast:
                t.feel(c, "surprised", s["start"] + .5, s["start"] + 2.5, .7)
                if c["name"] not in ANIMALS():
                    t.look(c, new[0]["name"], s["start"], (s["start"] + s["end"]) / 2)
        seen |= {c["name"] for c in new}


@arc("lost_and_found", "where find lost look looking search hide seek gone teddy toy ball missing", ("play", "bedtime", "family", "morning"), places=2, w=1.1, about="{hero} loves the {toy}, but suddenly it is gone. Everybody looks for it, and at the end it is back in {hero}'s arms.")
def lost_and_found(t, S):
    """A favourite thing, its loss, the search, the reunion."""
    h, toy = t.hero, t.toy
    for s in S[1:]:
        t.drop(s, toy)
    have = lambda *acts: [s for sure in (False, True) for s in t.shots(S, *acts) if (c := t.who(s, h)) and t.hold(s, c, toy, sure)][:3]      # rather where the hands are free
    had, back = have("beginning"), have("ending")
    for s in had:
        t.feel(t.who(s, h), "love", s["start"], s["end"] + 1, .8); t.note(s, f"{h} has the {toy}.")
    lost = t.shots(S, "middle", "turn")
    for i, s in enumerate(lost):
        c = t.who(s, h)
        if c and i % 2 == 0:
            t.feel(c, "surprised" if i == 0 else "curious", s["start"], s["start"] + 3, .9); t.play(s, c, "search"); t.note(s, f"Where is the {toy}?")
        elif i % 2 and len(s["cast"]) > 1:
            q = s["cast"][-1]; q["name"] in t.cast and t.play(s, q, "search")
    for s in back:
        t.feel(t.who(s, h), "joy", s["start"], s["end"] + 1); t.note(s, f"The {toy} is back!")
    if not had or not back:                                   # half a story is worse than none
        for s in S:
            t.drop(s, toy); s.pop("story", None)
        together(t, S)


@arc("whole_day", "morning night day sun moon wake sleep good goodnight bed evening", ("morning", "bedtime"), w=1.2, about="One day with {all}: from the first yawn to a sleepy, happy evening.")
def whole_day(t, S):
    """Wakes up slowly, is wide awake in the middle, grows tired at the end."""
    calm = bool(ARCS) and t.home in ("bedroom", "nursery")
    for i, s in enumerate(t.shots(S, "beginning")[:2]):
        for c in s["cast"]:
            if c["name"] in t.cast:
                t.feel(c, "sleepy", s["start"] - 1, s["end"] + 1, .8 - .4 * i); i or t.play(s, c, "stretch" if s["end"] - s["start"] > 5 and not calm else "rock"); t.note(s, "Still sleepy.") if c is s["cast"][0] else None
    L = t.shots(S, "ending")
    for i, s in enumerate(L):
        for c in s["cast"]:
            if c["name"] in t.cast and calm:
                t.feel(c, "sleepy", s["start"], s["end"] + 1, .4 + .6 * (i + 1) / len(L)); t.play(s, c, "lullaby" if i == len(L) - 1 else "rock")
        calm and t.note(s, "Everybody grows tired.")


@arc("rain_or_shine", "rain rainy puddle puddles umbrella wet storm snow cold wind cloud clouds rainbow", ("rain", "winter"), w=1.6, about="Bad weather, long faces. Then {hero} finds out how much fun it is, and in the end nobody wants to go inside.")
def rain_or_shine(t, S):
    """Disappointed by the weather, then delighted by it."""
    for s in t.shots(S, "beginning")[:2]:
        for c in s["cast"]:
            c["name"] in t.cast and t.feel(c, "sad", s["start"] - 1, s["start"] + (s["end"] - s["start"]) * .55, .65)
        t.note(s, "What weather!"); (c := t.who(s, t.hero)) and t.feel(c, "surprised", s["start"] + (s["end"] - s["start"]) * .6, s["end"] + 1, .8)
    for s in t.shots(S, "middle"):
        for c in s["cast"]:
            if c["name"] in t.cast:
                t.feel(c, "silly" if c["name"] == t.hero else "surprised", s["start"], s["start"] + 2.5, .6)
        t.who(s, t.hero) and t.note(s, f"{t.hero} finds out how much fun this is.")
    for k, s in enumerate(t.shots(S, "turn", "ending")):
        for c in s["cast"]:
            c["name"] in t.cast and t.feel(c, "joy", s["start"], s["end"] + 1, .8)
        k or t.note(s, "Now everybody loves it.")


@arc("big_show", "dance music show sing stage disco party boogie band clap shake", ("party",), kids=(2, 9), w=1.1, calm=False, about="{all} practise for the big show. One goes wrong and everybody laughs, then it works, and the ending is the show itself.")
def big_show(t, S):
    """Practice, a funny mistake, the show."""
    for s in t.shots(S, "beginning", "middle"):
        s["fx"] = [e for e in s.get("fx", []) if e.get("kind") not in ("confetti", "stars", "hearts")]           # kept for the show
    for s in t.shots(S, "beginning"):
        for c in s["cast"]:
            c["name"] in t.cast and t.feel(c, "curious", s["start"], s["end"], .5)
    for s in t.shots(S, "middle")[-2:-1]:
        for k, c in enumerate(s["cast"]):
            if c["name"] in t.cast:
                m = (s["start"] + s["end"]) / 2; t.feel(c, "silly" if c["name"] == t.hero else "surprised", m - 1, m + 1); t.feel(c, "joy", m + 1, s["end"] + 1)
        t.note(s, f"{t.hero} gets it wrong, everybody laughs.")
    for s in t.shots(S, "ending"):
        t.note(s, "The big show."); [t.feel(c, "proud" if k % 2 else "joy", s["start"], s["end"] + 1, .8) for k, c in enumerate(s["cast"]) if c["name"] in t.cast]


@arc("journey", "go going road bus car train drive ride travel fly boat far away trip wheels home", ("travel", "ocean", "magic"), places=2, w=1.2, about="{all} set off. Every stop is a surprise, and the goal, {goal}, is the best of all.")
def journey(t, S):
    """Setting off, a surprise at every stop, arriving."""
    for p, s in zip(S, S[1:]):
        if s.get("set") != p.get("set"):
            for c in s["cast"]:
                c["name"] in t.cast and t.feel(c, "surprised", s["start"], s["start"] + 2.2, .8)
            t.note(s, f"They arrive: {s.get('set')}.")
    for s in t.shots(S, "beginning")[:1]:
        (c := t.who(s, t.hero)) and t.play(s, c, "beckon"); t.note(s, f"{t.hero} calls us along.")
    for s in t.shots(S, "ending"):
        [t.feel(c, "joy", s["start"], s["end"] + 1, .8) for c in s["cast"] if c["name"] in t.cast]


@arc("gift", "love mum mummy mommy mama dad daddy papa grandma grandpa thank birthday gift present heart family", ("family", "food"), grown=1, w=1.3, about="{hero} has a surprise for {grown}: the {toy}. It is hidden, carried along and given away at the end with a hug.")
def gift(t, S):
    """Something is carried through the film for somebody, who gets it in the end."""
    h, g, toy = t.hero, t.grown[0], t.toy
    for s in S[1:]:
        t.drop(s, toy)
    n = 0
    for s in t.shots(S, "beginning", "middle", "turn"):
        c = t.who(s, h)
        if c and not t.who(s, g) and n < 3 and t.hold(s, c, toy):
            n += 1; t.feel(c, "proud" if n > 1 else "curious", s["start"], s["end"] + 1, .7); t.note(s, f"{h} carries the {toy} for {g}.")
    for k, s in enumerate(t.shots(S, "ending")):
        c, q = t.who(s, h), t.who(s, g)
        if q:
            t.feel(q, "surprised" if not k else "love", s["start"], s["end"] + 1, .8); t.hold(s, q, toy) and t.note(s, f"{g} has got the {toy}.")
        c and t.feel(c, "love", s["start"], s["end"] + 1)


@arc("first_time", "learn learning count counting abc alphabet number numbers colour color brush wash clean teeth hands bath how teach step", ("school", "bath", "food"), kids=(2, 9), w=1.3, about="{hero} has never done this before. {friend} shows it step by step, and at the end {hero} teaches us.")
def first_time(t, S):
    """One knows how, one learns, and at the end the learner shows it to the child at home."""
    h, f = t.hero, t.friend
    for s in t.shots(S, "beginning", "middle"):
        a, b = t.who(s, f), t.who(s, h)
        if b:
            t.feel(b, "curious", s["start"] - 1, s["end"] + 1, .8); a and b["name"] not in ANIMALS() and t.look(b, f, s["start"], (s["start"] + s["end"]) / 2)
            if a and len(b.get("play", [])) == 1 and not b.get("travel") and not b.get("path"):
                b["play"][0]["start"] += .5; t.note(s, f"{h} copies {f}.")
    for s in t.shots(S, "turn"):
        (c := t.who(s, h)) and t.feel(c, "proud", s["start"], s["end"] + 1, .9); t.note(s, f"{h} can do it alone.")
    for s in t.shots(S, "ending"):
        c = t.who(s, h); c and (t.feel(c, "joy", s["start"], s["end"] + 1), t.look(c, "camera", s["start"], s["end"] + 1), t.note(s, f"{h} shows it to us."))


def tell(tale, shots, named=()):
    """Tells the story on planned shots. named: ids of shots whose movement the words name; there only feelings and looks change."""
    for s in shots:
        if s["id"] in named:
            s["_named"] = True
    ARCS[tale.name]["fn"](tale, shots)
    for s in shots:
        s.pop("_named", None)
        for c in s.get("cast", []):
            if not c.get("look", True):
                c.pop("look")
    return tale.about
