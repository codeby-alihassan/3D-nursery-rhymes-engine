"""Turns a song into an editable show file: analysis, lyric map, creative direction, hook, storyboard, cameras, movements, places, effects and schedule."""
import re
import numpy as np
from ..animation.clips import CLIPS
from ..core.config import load
from .hooks import make as make_hook
from .brief import at as scene_at, places_in_time
from .staging import acts, direct
from .story import Tale, tell
from .treatment import ANIMAL_STARS, CHILDREN, PLACES, ROLES, THEMES, treat

# words that call for a movement. First match wins; everything else follows the music's energy.
WORDS = {w: c for c, v in dict(
    clap="clap hands", wave="wave hello hi bye goodbye", stomp="stomp feet boots", jump="jump jumping", hop="hop hopping bunny frog", spin="spin around turn twirl", bird="fly wings flap bird", run="run running fast", walk="walk walking", march="march",
    sleep="sleep sleepy night goodnight", stretch="yawn stretch tired", arms_up="wake sun sky high reach up", drive="drive bus car wheels", honk="beep honk horn", cow="cow moo", duck="duck quack", bee="bee buzz", horse="horse neigh", eat="eat yummy food",
    brush="brush teeth", wash="wash soap scrub", stir="stir mix cook bake", swim="swim swimming sea ocean fish", splash="splash puddle puddles", skip="skip skipping", airplane="airplane plane", lullaby="lullaby hush baby", twinkle="twinkle star stars", boo="peekaboo boo peek hide",
    wiggle="wiggle shake", twist="twist", roll="roll", hug="love hug", kiss="kiss", search="look where find", point="you", freeze="stop freeze", cry="cry", laugh="laugh happy").items() for w in v.split()}
GUESTS = dict(cow="cow cows moo", sheep="sheep lamb lambs baa ba fluffy wool woolly", pig="pig pigs piggy oink", horse="horse horses pony neigh", dog="dog dogs doggy puppy woof", cat="cat cats kitty kitten meow", duck="duck ducks ducky duckling quack waddle", chick="chick chicks chicken chickens cluck peep hen")
SOUNDS = set("moo baa oink neigh woof meow quack cluck peep".split()); SMALL = ("duck", "chick", "cat", "dog"); ANIMAL_MOVE = dict(jump="jump", hop="jump", freeze="look", search="look", sleep="sleep", eat="eat", bird="flap")
OUTSIDE = ("farm", "garden", "park", "playground", "street", "beach", "bus"); DAY = ("morning", "noon", "golden"); EVENING = ("golden", "sunset", "night"); NIGHT_WORDS = set("sleep sleepy night goodnight lullaby dream dreams moon star stars bed".split())
DANCES = [(.0, ["groove", "side_reach"]), (.45, ["groove", "twist", "roll", "wiggle", "side_reach"]), (.75, ["disco", "pump", "rock", "arms_up", "hop", "stomp", "twist"])]
YAWS = [0, 16, -14, 8, -20, 22]; BOTH = ("teddy", "book", "mixing_bowl"); FREE_HAND = ("groove", "side_reach", "rock", "twist", "walk", "skip", "lullaby", "nod", "hop")      # movements that leave the hands free to hold something
HOLD = dict(umbrella=1., balloon=1., wand=1., toothbrush=1., lantern=1.)


def letters(words): return [re.sub("[^a-z]", "", w.lower()) for w in words]


def place_for(text, default="farm"):
    w = re.findall(r"[a-z]+", text.lower()); s = {k: sum(w.count(x) for x in v.split()) for k, v in PLACES.items()}; b = max(s, key=s.get); return b if s[b] else default


def guests_for(words, cast=()):
    """Animals the words name, in the order they are sung, at most two at a time."""
    L = letters(words); f = {g: min(L.index(x) for x in v.split() if x in L) for g, v in GUESTS.items() if set(v.split()) & set(L) and g not in cast}; return sorted(f, key=f.get)[:2]


def legs(sections, longest=48, part=32):
    """Sections for travelling: a long one is cut into parts, so that a film never stays in one place for a minute."""
    out = []
    for q in sections:
        n = max(int(round((q["end_beat"] - q["start_beat"]) / part)), 1) if q["end_beat"] - q["start_beat"] > longest else 1; e = [q["start_beat"] + round((q["end_beat"] - q["start_beat"]) * k / n / 4) * 4 for k in range(n)] + [q["end_beat"]]; out += [{**q, "start_beat": a, "end_beat": b} for a, b in zip(e, e[1:])]
    return out


def tour(sections, words, home, away=None, light=None, inside=(None,) * 3):
    """Place and time of day for every section. A section stays in one place; every third one, in long songs two out of three, or one whose words name another place clearly, leaves home; the first and last are at home. The light follows the day; the evening light belongs to the last fifth."""
    names = set(letters([w for w, *_ in words])); day = light or (EVENING if len(names & NIGHT_WORDS) >= 3 else DAY); away = [p for p in ("park", "garden", "playground", "farm", "street") if p != home] if away is None else away; n = len(sections); end = max(sections[-1]["end_beat"], 1); out = []; trips = 0
    for j, q in enumerate(sections):
        L = set(letters([w for w, x, y in words if q["start_beat"] <= x < q["end_beat"]])); hits = {k: len(L & set(v.split())) for k, v in PLACES.items() if k != home}; best = max(hits, key=hits.get); where = home; k = int(np.searchsorted((.36, .8), q["start_beat"] / end, "right"))
        if 0 < j < n - 1 and hits[best] >= 2:
            where = best
        elif len(L & {*PLACES.get(home, "").split()}) >= 1 and (not out or out[-1][0] != home):      # home is sung about: be there
            pass
        elif 0 < j < n - 1 and (j % 3 == 2 or n > 6 and j % 3 == 1) and away:
            where = away[trips % len(away)]; trips += 1
        out.append((where, day[k] if where in OUTSIDE else inside[k] if where not in ("fantasy", "stage", "barn") else None))
    return out


def move_for(words, energy, used, rg, dances=DANCES):
    """Movement for a phrase: the action it names, else a dance that fits the energy and was not just used."""
    for w in letters(words):
        if WORDS.get(w) in CLIPS:
            return WORDS[w], True
    pool = [d for lo, d in dances if energy >= lo][-1]; new = [c for c in pool if c not in used[-3:]] or pool; return new[rg.randint(len(new))], False


def cuts_for(song, first, per, bars, rg, slow=False):
    """Where shots begin and end, in beats: on phrases, never across a section border, a little faster in loud passages."""
    down = song.get("downbeat", 0); end = (song["duration"] - first) / per; cuts = [-first / per]; step = 4 * bars; g = down
    while g < 2 - cuts[0]:
        g += 4
    for s in song["sections"]:
        k = max(s["start_beat"], g); k = down + 4 * int(np.ceil((k - down) / 4))
        while k < s["end_beat"] - 3:
            if k - cuts[-1] >= min(step, 4):
                cuts.append(float(k))
            k += max(step - 4, 4) if not slow and s["energy"] >= .75 and bars > 1 and rg.rand() < .35 else step
    return [c for c in cuts if c < end - 2.5] + [end]


def star(c): return c in CHILDREN or c in ANIMAL_STARS


def dress(shots, cast):
    """Animals of the cast are performers: they stand on two legs and sing. Visiting animals stand up too when they join them."""
    if not any(c in ANIMAL_STARS for c in cast):
        return shots
    for s in shots:
        for c in s.get("cast", []):
            if c["name"] in ANIMAL_STARS:
                c["stand"] = True; c["sing"] = c["name"] in cast; [c.pop(k, None) for k in ("look", "feel", "dials")]
    return shots


def who_plays(cast, i, everyone, words, rg):
    """People of a shot. The whole cast sings the choruses and the ending; verses belong to one or two of them in turn; whoever is named in the words is there."""
    kids = [c for c in cast if star(c)] or list(cast); L = set(letters(words)); called = [c for c in cast if L & {c, *ROLES.get(c, "").split()}]
    if everyone or len(cast) <= 2 and i % 4 != 2:
        return list(cast)[:5]
    n = 1 if i % 4 == 2 else 2; k = (i // 4 if n == 1 else i) % len(kids); some = [kids[(k + j) % len(kids)] for j in range(min(n, len(kids)))]
    for c in called:
        if c not in some:
            some = some[:2] + [c] if len(some) < 2 or not star(c) else [c] + some[:1]
    return some


def spots(people, form):
    """Standing places. Grown-ups stand outside and a little behind, so that every face stays free."""
    from ..animation.group import formation
    kids = [c for c in people if star(c)]; grown = [c for c in people if not star(c)]; row = kids or grown; F = formation(form, len(row), 1.35 if any(c in ANIMAL_STARS and c not in SMALL for c in row) else 1.15) if len(row) > 1 else [(0, 0)]; at = {c: [round(float(q), 2) for q in F[k][:2]] for k, c in enumerate(row)}
    if kids:
        for k, c in enumerate(grown):
            s = 1 if k % 2 == 0 else -1; at[c] = [round(s * (max(abs(v[0]) for v in at.values()) + 1.05), 2), .55]
        x = [v[0] for v in at.values()]; mid = round((max(x) + min(x)) / 2, 2); at = {c: [round(v[0] - mid, 2), v[1]] for c, v in at.items()}
    return at


def wet(shots, rainy):
    """Water where it belongs: jumps into puddles land on whole beats, each with a puddle and a splash; rain falls behind the faces; wet streets shine and end under a rainbow."""
    for s in shots:
        if s.get("weather") == "rain":
            s["weather"] = dict(kind="rain", box=[-8, 8, 1.3, 14])
        if rainy and s.get("set") == "street":
            s["set_opts"] = {**s.get("set_opts", {}), "wet": True, "cars": False, **({} if s.get("weather") else {"rainbow": True})}
        if s.get("set") not in OUTSIDE:
            continue
        n = 0
        for c in s.get("cast", []):
            for q in c.get("play", []):
                if q["clip"] == "splash" and n < 3:                       # feet touch the ground 1.25 beats into the movement
                    q["start"] = q["start"] - .25 + n % 2; x, y = c["at"][:2]; s.setdefault("props", []).append(dict(prop="puddle", at=[x, y], r=.46, seed=n)); land = np.arange(q["start"] + 1.25, s["end"] - .3, 2); s.setdefault("fx", []).extend(dict(kind="splash", beat=float(b), at=[x, y, .1], n=60, size=.9) for b in land if b >= max(s["start"], s.get("faces_from", s["start"]))); n += 1
    return shots


BUSES = dict(teal=dict(), red=dict(col="#f0483e", second="#fff3d9", trim="#2fa8d8", roof="#ffc93c"), yellow=dict(col="#ffc02e", second="#fffaf0", trim="#e8503a", roof="#4f9be8"), purple=dict(col="#7d6be0", second="#fff0e6", trim="#ffb52e", roof="#ff8fa3"), blue=dict(col="#3f8fe8", second="#fffaf0", trim="#ffb52e", roof="#ff7a59"), green=dict(col="#58b947", second="#fff3d9", trim="#ff7a59", roof="#ffd23f"), pink=dict(col="#ff7fa6", second="#fffaf0", trim="#7d6be0", roof="#ffd257"))
STAY = ("walk", "run", "skip", "march", "splash", "swim", "horse")      # movements that would leave their place in the bus


def diagonal(n):
    """Places in the bus for a view from the front (about 56 degrees): one behind the other, but every face free."""
    return [(round(-.10 - .57 * m, 2), round(.20 - .26 * m, 2)) for m in range(n - 1, -1, -1)]


def board(shots, cast, seed=0, text="", present=None):
    """Everybody on the bus: children in a row at the open side, a grown-up at the wheel, and the whole bus with its face in view when it first appears and at the end. text: title and words; a colour sung right before "bus" is the colour of the bus. present(beat, people): who has joined the story by then."""
    on = [s for s in shots if s.get("set") == "bus"]; driver = next((c for c in cast if not star(c)), THEMES["travel"]["adults"][seed % 2]); full = [s for s in on if not s.get("hook")]; full = full[:1] + full[1:][-1:]; L = letters(text.split()); sung = [w for i, w in enumerate(L) if w in BUSES and "bus" in L[i + 1:i + 3]]; paint = BUSES[sung[0] if sung else list(BUSES)[seed % len(BUSES)]]
    for s in on:
        W = set(letters(s.get("lyric", "").split())); s["set_opts"] = {**s.get("set_opts", {}), **paint, "view": "town" if W & {"town", "street", "city", "shop", "stop", "traffic"} else "country"}; kids = [c for c in s["cast"] if star(c["name"]) and (c["name"] in cast or c["name"] in CHILDREN)]; here = [c["name"] for c in kids]; kids += [dict(name=c, play=[dict(q) for q in kids[0]["play"]], look=[dict(q) for q in kids[0].get("look", [])]) for c in (present(max(s["start"], 0.), cast) if present else cast) if star(c) and c not in here] if kids and any(s is q for q in full) else []; kids = kids[:5]; n = len(kids); gap = min(1., 3.1 / max(n - 1, 1)); m = s["camera"]
        if any(s is q for q in full):
            last = s is full[-1] and len(full) > 1; m.update(size="wide", yaw=26 if last else 56, height=5, target=[.55, -.2, 1.12] if last else [1.5, -.1, 1.12], dolly=1.62 if last else 1.42); m.pop("on", None); m["move"] = m.get("move") if m.get("move") in ("push", "truck_left", "truck_right", "orbit_left", "orbit_right", "static") else "push"; m["amount"] = min(m.get("amount", .6), .6)          # not 40 degrees: there the front post hides the driver
        else:
            m["yaw"] = float(np.clip(m.get("yaw", 0), -8, 26)); m["size"] = "cowboy" if m.get("size", "full") in ("wide", "full") else m["size"]; m.setdefault("on", [c["name"] for c in kids])
        for k, c in enumerate(kids):
            x, y = diagonal(n)[k] if m.get("yaw", 0) > 40 else (round(-.55 + (k - (n - 1) / 2) * gap, 2), -.34); c.update(at=[x, y], facing=round(m.get("yaw", 0) * (.75 if m.get("yaw", 0) > 40 else .45), 1))
            for q in c.get("path", []):
                q[1], q[2] = x, y
            for q in c.get("play", []):
                q["clip"] = "groove" if q["clip"] in STAY else q["clip"]
        if n == 2 and not s.get("hook") and int(round(s["start"] / 4)) % 3 == 1 and s["end"] - s["start"] >= 4:          # sometimes the friends look at each other first
            t = (s["start"] + s["end"]) / 2; [c.update(look=[dict(start=s["start"], end=t, at=o["name"], weight=.8), dict(start=t, end=s["end"] + 1, at="camera", weight=.8)]) for c, o in (kids, kids[::-1]) if c["name"] not in ANIMAL_STARS]
        a = float(np.floor(s["start"])); s["cast"] = kids + [dict(name=driver, at=[1.66, .068], facing=78, play=[dict(clip="honk" if W & {"beep", "honk", "horn"} else "drive", start=a - a % 2 - 4)])]; s["notes"] = re.sub(r"; [a-z ]+ joins?", "", s.get("notes", "")) + f"; {driver} drives"
    return shots


def plan(song, lyrics=None, cast=None, title="New song", set_=None, seed=0, hook=None, bars_per_shot=None, season=None, size=None, fps=None, audio=None, sounds=None, direction=None, recent=None, brief=None, newcomers=()):
    """song: result of audio.analysis.analyse. lyrics: [(word, start, end)] in seconds. Without a cast, a place or a season the creative direction chooses them. brief: wishes for the film and for single scenes (see brief.py). newcomers: characters made for this film. Returns a show dictionary to edit or render."""
    r = load()["render"]; size, fps = size or (r["width"], r["height"]), fps or r["fps"]; rg = np.random.RandomState(seed); B = np.array(song["beats"]); per = 60 / song["bpm"]; steady = song.get("steady", True); first = B[0]; nb = len(B); down = song.get("downbeat", 0); clock = dict(bpm=song["bpm"], first=float(first)) if steady else dict(beats=B.tolist()); text = " ".join(w[0] for w in lyrics or [])
    en = np.array(song["energy"]); en = en / max(en.max(), 1e-6); bt = lambda t: (t - first) / per if steady else float(np.interp(t, B, np.arange(nb))); words = [(w, bt(a), bt(b)) for w, a, b, *_ in lyrics or []]
    D = direction or treat(text, title, song["bpm"], float(en.mean()), cast, set_, season, seed, recent, brief, newcomers); cast, home = list(D["cast"]), D["home"]; dances = list(zip((.0, .45, .75), D["dances"])); cuts = cuts_for(song, first, per, bars_per_shot or D["bars_per_shot"], rg, D["theme"] == "bedtime"); end = cuts[-1]
    sec = song["sections"]; at_ = lambda b: next((j for j, q in enumerate(sec) if q["start_beat"] <= b < q["end_beat"]), 0 if b < sec[0]["start_beat"] else len(sec) - 1); parts = legs(sec); route = tour(parts, words, home, D["away"], D["light"], D["inside"]); leg = lambda b: next((j for j, q in enumerate(parts) if q["start_beat"] <= b < q["end_beat"]), 0 if b < parts[0]["start_beat"] else len(parts) - 1); loud = max(q["energy"] for q in sec); labels = [q["label"] for q in sec]; seen, shots, used, met, moves = {}, [], [], [], {}; last = len(cuts) - 2; toys = list(D["props"]); burst = D.get("burst")
    sec_ = lambda q: float(first + q * per) if steady else float(np.interp(q, np.arange(nb), B)); scenes = places_in_time(brief or {}, lyrics or []); wishes = {}; Q = D.get("story") or {}; tale = Tale(Q.get("name", "together"), cast, [c for c in cast if c in CHILDREN], end, home, "", toys, Q.get("hero"), Q.get("toy"), Q.get("friend"), np.random.RandomState(seed + 5))
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        W = [w for w, x, y in words if x < b and y > a]; e = float(en[int(np.clip(a, 0, nb - 1)):int(np.clip(b, 1, nb))].mean()) if b > 0 else .4; j = at_(max(a, 0) + .01); lab = sec[j]["label"]; where, light = route[leg(max(a, 0) + .01)]; animals = guests_for(W, cast); met += [g for g in animals if g not in met]; said = [p for p in PLACES if p in letters(W)]; where, light = (said[0], light if said[0] in OUTSIDE and where in OUTSIDE else None) if said and where not in said and 0 < i < len(cuts) - 2 else (where, light); where = "farm" if where == "bus" and animals else where; rep = seen.get(lab, 0); seen[lab] = rep + 1;      # animals do not ride along, the children visit them
        move, named = move_for(W, e, used, rg, dances); id_ = f"{(i + 1) * 10:03d}"; wish = wishes[id_] = scene_at(scenes, sec_(a), sec_(b)); where, light = wish.get("place", where), wish.get("light", light if wish.get("place", where) == where else None); move, named = (wish["move"], True) if wish.get("move") else (move, named); used.append(move); cue = next((x for w, x, y in words if x < b and y > a and named and WORDS.get(letters([w])[0]) == move), None); moves[id_] = (move, named, e, cue); opts = dict(season=D["season"])
        sky = D["weather"] if where in OUTSIDE and not (D["clears"] and a >= end * .72) else D.get("night_weather") if where in OUTSIDE and light in ("sunset", "night") else None; sky = wish.get("weather", sky)
        if i == 0:
            lead = [c.lower() for c in wish.get("cast", [])] or tale.present(0, [c for c in cast if star(c)] or cast); s = make_hook(hook or D["hook"], a, lead, wish.get("place", home), id_); s.update(end=b, lyric=" ".join(W), set_opts=opts); s.get("light") or s.update(light=route[0][1]); sky and s.update(weather=sky); shots.append(s); continue
        everyone = i == last or labels.count(lab) > 1 and sec[j]["energy"] >= .9 * loud; people = tale.present(max(a, 0.), who_plays(cast, i, everyone, W, rg)); people = [c.lower() for c in wish.get("cast", people)]; guests = [c for c in people if c in GUESTS and c not in cast]; animals = (guests + [g for g in animals if g not in people])[:2] if guests else [g for g in animals if g not in people]; people = [c for c in people if c not in guests] or people; form = ["line", "vee", "arc"][(rep + i) % 3]; F = spots(people, form); C, props, fx = [], [], []; animals = (animals + [g for g in met if g not in animals])[:3] if i == last else animals[:1] if len(people) > 3 else animals     # everyone who was met joins the ending
        F = {w: [round(1.6 * x, 2), y] for w, (x, y) in F.items()} if len(animals) == 3 and len(people) == 2 else F           # room for the one in the middle
        for k, w in enumerate(people):
            m2 = move if named or rg.rand() < .7 else move_for([], e, used, rg, dances)[0]; m2 = m2 if star(w) or m2 not in ("splash", "wiggle", "hop", "airplane") else "groove"; C.append(dict(name=w, at=F[w], play=acts(m2, a, b, cue, bool(k % 2), rate=1 / per), look=[dict(start=a, end=b, at="camera", weight=.7)]))
        if toys and (i % 3 == 1 and not named or i % 4 == 1 and move in FREE_HAND + ("splash", "stomp") and toys[0] == "umbrella"):      # something in the hands, when the movement leaves them free
            t = toys[(i // 3) % len(toys)]; w = C[(i // 3) % len(C)]
            if (t != "umbrella" or sky == "rain") and w["name"] in CHILDREN:
                w["play"][0].update(clip=w["play"][0]["clip"] if w["play"][0]["clip"] in FREE_HAND or named else "groove"); props.append(dict(prop=t, hold=w["name"], side="both" if t in BOTH else "L", **({"scale": HOLD[t]} if t in HOLD else {})))
        for k, g in enumerate(animals):               # guests stand outside, small ones in front, large ones a little behind
            side = -1 if k % 2 else 1; edge = max([abs(v[0]) for v in F.values()] + [0.]); C.append(dict(name=g, at=[0, 1.05] if k == 2 else [round(side * (edge + (.80 if g in SMALL else 1.15)), 2), -.35 if g in SMALL else .45], play=[dict(clip="call" if SOUNDS & set(letters(W)) & set(GUESTS[g].split()) else ANIMAL_MOVE.get(move, "bounce"), start=float(np.floor(a)) - 4)], look=[dict(start=a, end=b, at="camera", weight=.6)]))
        solo = len(people) == 1 and not animals; cam = dict(size="full" if animals or len(people) > 3 else "medium" if solo else D["sizes"][(i + rep) % len(D["sizes"])], yaw=YAWS[(i * 2 + rep) % len(YAWS)], move=D["moves"][(i + 2 * rep) % len(D["moves"])], amount=round(.5 + .5 * e, 2))
        if e > .85 and i % 3 == 0 or i == last:
            fx = [dict(kind=burst if burst and i % 2 == 0 or burst and i == last else ["confetti", "stars", "notes", "hearts"][(rep + i) % 4], beat=float(np.ceil(a)) + 1, at=[0, .5, 1.3])] if D["theme"] != "bedtime" else [dict(kind="stars", beat=float(np.ceil(a)) + 1, at=[0, .8, 1.5], n=30)] if i == last else []
        s = dict(id=id_, start=a, end=b, set=where, light=light, set_opts=opts, camera=cam, cast=C, fx=fx, lyric=" ".join(W), notes=f"section {lab}, time {rep + 1}, energy {e:.2f}; " + (f"'{move}' because the words name it" if named else f"'{move}' fits the energy") + (f"; {' and '.join(animals)} join" + ("s" if len(animals) == 1 else "") if animals else "") + (f"; {props[0]['hold']} holds the {props[0]['prop'].replace('_', ' ')}" if props else "")); sky and s.update(weather=sky); props and s.update(props=props); shots.append(s)
    direct(shots, [c for c in cast if star(c)], moves, D["theme"] == "bedtime", seed + len(text), 1 / per, {k: v["staging"] for k, v in wishes.items() if v.get("staging")})
    told = tell(tale, shots, [k for k, v in moves.items() if v[1]]); D["story"] = {**Q, "name": tale.name, "hero": tale.hero, "friend": tale.friend, "toy": tale.toy, "about": Q.get("about") or told}
    for s in shots:                                   # what the brief asks for has the last word
        v = wishes.get(s["id"]) or {}; v.get("camera") and s["camera"].update(v["camera"]); v.get("notes") and s.update(story=v["notes"])
        for k, c in enumerate(q for q in s["cast"] if q["name"] in cast or star(q["name"])):
            v.get("feel") and tale.feel(c, v["feel"], s["start"], s["end"] + 1); k < len(v.get("props", [])) and tale.hold(s, c, v["props"][k])
    for p, q in zip(shots, shots[1:]):                # no two neighbours with the same view
        if (p["set"], p["camera"].get("size"), p["camera"].get("yaw", 0)) == (q["set"], q["camera"].get("size"), q["camera"].get("yaw", 0)):
            q["camera"]["yaw"] = q["camera"].get("yaw", 0) + 18
    dress(shots, cast); wet(shots, D["theme"] == "rain"); board(shots, cast, seed + len(title), f"{title} {text}", tale.present)
    wear = {k: v for k, v in (D.get("wardrobe") or {}).items() if any(c["name"] == k for s in shots for c in s["cast"])}
    return dict(version=1, title=title, fps=fps, size=list(size), clock=clock, audio=dict(mix=audio, sounds=sounds or {}), direction={k: v for k, v in D.items() if k != "wardrobe"}, **({"wardrobe": wear} if wear else {}), shots=shots)


def storyboard(show, sheet=None, seconds_per_frame=None):
    """Readable plan of a show as Markdown, with its creative direction and, if a measured render speed is given, a production schedule."""
    c = show.clock; L = [f"# {show.d.get('title', show.slug)}: storyboard", "", f"{len(show.shots)} shots, {show.total / show.fps:.1f} s, {show.size[0]}x{show.size[1]} at {show.fps} frames per second.", ""]; why = (show.d.get("direction") or {}).get("why"); L += ["## Creative direction", ""] + [f"- {w}" for w in why] + ["", "## Shots", ""] if why else []; L += [f"![storyboard]({sheet})", ""] if sheet else []; L += ["| Shot | Time | Place and light | Camera | Who does what | Story | Words | Why |", "|---|---|---|---|---|---|---|---|"]
    for s in show.shots:
        t0, t1 = float(c.time(s["start"])), float(c.time(s["end"])); m = s.get("camera", {}); L.append(f"| {s['id']} | {t0:.1f}-{t1:.1f} s | {s.get('set', 'stage')}, {s.get('light') or 'set default'} | {m.get('size', 'full')}, {m.get('move', 'static')}, {m.get('yaw', 0)}° | " + "; ".join(f"{q['name']}: " + " then ".join(e["clip"] for e in q.get("play", [])) for q in s.get("cast", [])) + f" | {s.get('story', '')} | {s.get('lyric', '')} | {s.get('notes', '')} |")
    if seconds_per_frame:
        L += ["", "## Schedule", "", f"At the measured {seconds_per_frame:.1f} s per frame on this computer:", "", "| Shot | Frames | Render time |", "|---|---|---|"]; L += [f"| {s['id']} | {show.frames(s)[1]} | {show.frames(s)[1] * seconds_per_frame / 60:.0f} min |" for s in show.shots]; L += [f"| all | {show.total} | {show.total * seconds_per_frame / 3600:.1f} h |"]
    return "\n".join(L) + "\n"
