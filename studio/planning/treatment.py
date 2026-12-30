"""The creative direction of a film: what kind of song is this, who plays in it, where, in which clothes, light, weather, dance and camera style, and why.

    d = treat("Splash in the puddles ...", "Rainy Day", bpm=112)

Every choice can be overruled: change the returned dictionary, or the `direction` entry of a show file. Films made earlier are looked at (`recent_shows`), so that a
new one gets other faces and places than the last ones."""
import json
import re
import numpy as np

CHILDREN = ["mimi", "leo", "zuri", "kai", "ravi", "poppy", "sana", "lila", "bo"]      # children invented for a film join this list, see meet_new()
SOUND_OF = dict(cow="moo", sheep="lamb baa", pig="piggy oink", horse="pony neigh", dog="doggy puppy woof", cat="kitty kitten meow", duck="ducky quack", chick="chicken cluck peep")
ANIMAL_STARS = ("cow", "sheep", "pig", "horse", "dog", "cat", "duck", "chick")
ROLES = dict(rosa="mum mummy mom mommy mama mother", sam="dad daddy papa father", nana="nana grandma granny grandmother nan", otto="grandpa grandad granddad grandfather opa", amara="teacher", joe="farmer", bo="baby toddler")
KEEP = 4                                     # so many earlier films are remembered


def meet_new(name, sheet):
    """A character from a file becomes one of those the direction can choose."""
    if sheet.get("age", "child") in ("child", "toddler") and name not in CHILDREN:
        CHILDREN.append(name)


def _meet_all():
    from ..core.library import files, read
    for n, p in files("characters").items():
        try:
            d = read(p)
        except (OSError, ValueError):
            continue
        if d.get("age"):
            meet_new(n, d)


_meet_all()

# words: what the song talks about. home, away: places to begin and end, and to visit. light: morning-to-evening path outdoors; inside: the same for rooms.
# kids: who fits best, first is best. dance: movements for quiet, middle and loud passages. hooks: openings that fit. size, move: framing and camera style. bars: bars per shot.
THEMES = dict(
    bedtime=dict(words="sleep sleepy sleeping night goodnight lullaby dream dreams dreaming moon star stars bed pillow hush yawn tired twinkle blanket teddy", mood="calm and tender", home=("bedroom", "nursery"), away=("garden", "fantasy"), light=("golden", "sunset", "night"), inside=("indoor_day", "indoor_night", "indoor_night"), kids=("lila", "bo", "sana", "kai", "mimi"), adults=("nana", "rosa"), cast=2,
                 dance=(("lullaby", "rock", "twinkle", "stretch"), ("lullaby", "twinkle", "rock", "groove"), ("twinkle", "groove", "arms_up")), hooks=("big_face", "peekaboo"), size=("medium", "full", "cowboy", "medium_close", "wide"), move=("push", "crane_down", "orbit_left", "pull"), bars=2, wear="pyjamas", night_weather="fireflies", props=("teddy", "lantern")),
    morning=dict(words="wake morning sunrise sunshine sun sunny rise hello breakfast bright awake", mood="fresh and cheerful", home=("bedroom", "garden", "farm", "kitchen"), away=("kitchen", "garden", "park", "street"), light=("golden", "morning", "noon"), inside=("indoor_day",) * 3, kids=("mimi", "leo", "ravi", "zuri", "kai"), adults=("rosa", "sam"), cast=2,
                 dance=(("stretch", "groove", "wave"), ("skip", "groove", "side_reach", "arms_up"), ("arms_up", "jump", "pump", "skip")), hooks=("sun_rise", "pop_up"), size=("full", "medium", "wide", "cowboy"), move=("crane_up", "push", "truck_right", "orbit_right"), bars=2),
    animals=dict(words="farm farmer cow cows moo pig oink sheep baa horse neigh duck ducks quack chick chicken hen cluck dog puppy woof cat kitten meow barn animal animals macdonald tractor", mood="playful and curious", home=("farm", "barn"), away=("garden", "park"), light=("morning", "noon", "golden"), inside=("indoor_day",) * 3, kids=("leo", "mimi", "poppy", "ravi", "bo"), adults=("joe",), cast=2,
                 dance=(("groove", "side_reach", "rock"), ("bird", "stomp", "groove", "hop"), ("stomp", "hop", "jump", "disco")), hooks=("pop_up", "big_face"), size=("full", "medium", "wide", "full"), move=("truck_right", "push", "crane_down", "pull"), bars=2),
    rain=dict(words="rain rainy raining puddle puddles splash umbrella drip drop drops cloud clouds wet boots rainbow storm thunder", mood="splashy and funny", home=("park", "street", "garden"), away=("playground", "street", "garden"), light=("overcast", "overcast", "golden"), inside=("indoor_day",) * 3, kids=("poppy", "ravi", "kai", "zuri", "leo"), adults=("sam", "rosa"), cast=2,
              dance=(("groove", "side_reach", "tiptoe"), ("splash", "skip", "twist", "groove"), ("splash", "stomp", "jump", "spin")), hooks=("pop_up", "countdown"), size=("full", "cowboy", "wide", "medium"), move=("truck_left", "push", "orbit_right", "crane_up"), bars=2, wear="raincoat", weather="rain", clears=True, props=("umbrella",)),
    ocean=dict(words="sea ocean beach fish fishes swim swimming wave waves sand shell shells boat sail shark whale crab island mermaid octopus", mood="sunny and free", home=("beach",), away=("beach",), light=("morning", "noon", "golden"), inside=("indoor_day",) * 3, kids=("zuri", "ravi", "poppy", "kai", "leo"), adults=("sam",), cast=3,
               dance=(("rock", "groove", "swim"), ("swim", "groove", "side_reach", "twist"), ("swim", "splash", "jump", "disco")), hooks=("pop_up", "big_face"), size=("wide", "full", "medium", "cowboy"), move=("truck_right", "crane_down", "push", "orbit_left"), bars=2, wear="summer", props=("ball", "bucket")),
    food=dict(words="eat eating yummy yum food apple apples banana bananas cake bake baking cook cooking soup kitchen pizza fruit vegetables carrot carrots cookie cookies honey bread spoon lunch dinner hungry pancake pancakes", mood="warm and busy", home=("kitchen",), away=("garden", "kitchen"), light=("morning", "noon", "golden"), inside=("indoor_day",) * 3, kids=("sana", "ravi", "bo", "mimi", "kai"), adults=("nana", "rosa", "sam"), cast=2,
              dance=(("stir", "groove", "nod"), ("stir", "roll", "groove", "eat"), ("roll", "pump", "clap", "wiggle")), hooks=("big_face", "pop_up"), size=("medium", "cowboy", "full", "medium_close"), move=("push", "truck_left", "orbit_right", "pull"), bars=2, props=("mixing_bowl",)),
    bath=dict(words="bath bathtub wash washing hands soap bubble bubbles brush teeth tooth toothbrush clean towel scrub shampoo", mood="bubbly and proud", home=("bathroom",), away=("bedroom", "bathroom"), light=("morning", "noon", "golden"), inside=("indoor_day",) * 3, kids=("bo", "lila", "leo", "zuri", "ravi"), adults=("rosa", "sam"), cast=2,
              dance=(("wash", "groove", "rock"), ("wash", "brush", "twist", "groove"), ("wiggle", "splash", "wash", "clap")), hooks=("peekaboo", "pop_up"), size=("medium", "full", "cowboy", "medium_close"), move=("push", "orbit_left", "truck_right", "pull"), bars=2, wear="pyjamas", burst="bubbles", props=("toothbrush",)),
    school=dict(words="school class teacher learn learning letter letters alphabet abc number numbers count counting one two three four five read book books colour colours color colors shape shapes red blue yellow green", mood="bright and clever", home=("classroom",), away=("playground", "nursery"), light=("morning", "noon", "golden"), inside=("indoor_day",) * 3, kids=("sana", "kai", "zuri", "leo", "mimi"), adults=("amara",), cast=3,
                dance=(("nod", "groove", "point"), ("point", "clap", "groove", "side_reach"), ("clap", "arms_up", "jump", "pump")), hooks=("countdown", "call_response"), size=("full", "medium", "cowboy", "wide"), move=("push", "truck_right", "static", "crane_down"), bars=2, props=("book",)),
    travel=dict(words="bus car cars truck train drive driving wheel wheels road street horn beep honk plane airplane fly bicycle bike ride go stop traffic fire engine police rocket", mood="on the move", home=("bus",), away=("street", "park", "farm", "beach"), light=("morning", "noon", "golden"), inside=("indoor_day",) * 3, kids=("kai", "ravi", "leo", "poppy", "zuri"), adults=("sam", "joe"), cast=3, grown_up=True,
                dance=(("drive", "groove", "rock"), ("drive", "roll", "honk", "airplane"), ("airplane", "roll", "run", "jump")), hooks=("pop_up", "countdown"), size=("full", "cowboy", "wide", "medium"), move=("truck_left", "truck_right", "push", "whip_in"), bars=2),
    magic=dict(words="magic magical fairy dragon unicorn wizard spell castle princess prince candy wonder wish wand sparkle space planet", mood="dreamy and wide-eyed", home=("fantasy",), away=("garden", "fantasy"), light=("dream", "dream", "dream"), inside=("indoor_day",) * 3, kids=("zuri", "sana", "mimi", "lila", "poppy"), adults=("nana",), cast=2,
               dance=(("twinkle", "rock", "groove"), ("twinkle", "spin", "side_reach", "bird"), ("spin", "arms_up", "jump", "twinkle")), hooks=("big_face", "peekaboo"), size=("wide", "full", "medium", "medium_close"), move=("crane_up", "orbit_left", "push", "reveal"), bars=2, burst="stars", props=("wand",), season="candy"),
    winter=dict(words="snow snowy snowman snowflake winter cold ice christmas jingle sleigh santa mittens freeze freezing", mood="crisp and cosy", home=("park", "garden", "street"), away=("kitchen", "park", "playground"), light=("morning", "noon", "golden"), inside=("indoor_day",) * 3, kids=("kai", "poppy", "bo", "leo", "sana"), adults=("otto", "nana"), cast=2,
                dance=(("rock", "groove", "tiptoe"), ("skip", "twist", "clap", "groove"), ("jump", "spin", "stomp", "arms_up")), hooks=("pop_up", "countdown"), size=("full", "medium", "wide", "cowboy"), move=("crane_down", "push", "truck_left", "orbit_right"), bars=2, wear="winter", weather="snow", season="winter"),
    family=dict(words="love hug hugs kiss family mum mummy mommy mama dad daddy papa grandma granny grandpa brother sister home heart together friend friends share sharing thank", mood="close and loving", home=("garden", "kitchen", "park", "bedroom"), away=("park", "playground", "kitchen", "garden"), light=("morning", "golden", "sunset"), inside=("indoor_day",) * 3, kids=("sana", "kai", "mimi", "leo", "lila"), adults=("rosa", "sam", "nana", "otto"), cast=2, grown_up=True,
                dance=(("hug", "rock", "groove"), ("groove", "hug", "side_reach", "wave"), ("clap", "arms_up", "spin", "groove")), hooks=("big_face", "peekaboo"), size=("medium", "full", "medium_close", "cowboy"), move=("push", "orbit_left", "pull", "orbit_right"), bars=2, burst="hearts"),
    party=dict(words="dance dancing party music shake wiggle disco jump jumping clap stomp move groove boogie birthday hooray beat spin twist", mood="loud and proud", home=("park", "playground", "garden", "barn", "stage"), away=("playground", "street", "beach", "park"), light=("noon", "golden", "sunset"), inside=("studio",) * 3, kids=("zuri", "ravi", "leo", "mimi", "poppy"), adults=("amara", "sam"), cast=3,
               dance=(("groove", "side_reach", "twist"), ("twist", "roll", "wiggle", "disco"), ("disco", "pump", "jump", "stomp", "hop")), hooks=("freeze", "countdown"), size=("full", "wide", "cowboy", "full"), move=("bounce", "truck_left", "orbit_right", "whip_in"), bars=2, burst="confetti"),
    play=dict(words="play playing game games slide swing ball seesaw toys toy hide seek run running hop hopping fun outside tag kite park walk butterfly flower flowers garden bee tree leaf leaves", mood="outdoors and adventurous", home=("playground", "park", "garden"), away=("park", "garden", "playground", "beach"), light=("morning", "noon", "golden"), inside=("indoor_day",) * 3, kids=("poppy", "kai", "zuri", "leo", "mimi", "ravi"), adults=("sam", "otto"), cast=2,
              dance=(("groove", "wave", "rock"), ("skip", "hop", "groove", "twist"), ("jump", "run", "hop", "arms_up")), hooks=("peekaboo", "pop_up"), size=("full", "wide", "medium", "cowboy"), move=("truck_right", "crane_up", "push", "orbit_left"), bars=2, props=("ball", "balloon")))
PLACES = dict(farm="farm farmyard cow tractor sheep pig horse chicken field", barn="barn barnyard hay loft boogie hoedown lantern", garden="garden flower bee butterfly plant vegetable", park="park tree walk duck pond leaf", playground="slide swing play playground ball seesaw friends", bus="bus driver wheels ride drive trip journey ticket beep honk", street="car town street truck traffic road city", bedroom="sleep bed night dream pillow goodnight", bathroom="bath wash soap bubbles brush teeth toothbrush", kitchen="kitchen cake bake cook soup breakfast yummy apple banana", beach="beach sea ocean sand shell swim fish boat", classroom="abc letter number count school learn read teacher", nursery="baby toy cuddle lullaby teddy", fantasy="magic rainbow star fairy dragon unicorn candy dream")
NEAR = dict(farm="barn garden bus park street", barn="farm garden bus park", garden="park street kitchen playground farm", park="playground garden street bus", playground="park street garden classroom", bus="street park farm beach", street="park playground garden bus kitchen", beach="bus park street", kitchen="garden bedroom street park", bedroom="bathroom garden nursery kitchen", bathroom="bedroom garden kitchen", nursery="bedroom garden playground", classroom="playground park street", fantasy="garden bedroom park", stage="park street garden")      # what lies next door: a film travels, but it does not jump from the farmyard to the sea
OUTDOORS = ("farm", "barn", "garden", "park", "playground", "street", "beach", "bus")
ANYWHERE = ("party", "play", "family", "morning", "animals")      # themes that can happen in many places: there the words decide
SEASON_WORDS = dict(spring="spring blossom tulip bunny easter butterfly", autumn="autumn fall leaves pumpkin acorn harvest", winter="snow winter christmas snowman ice", summer="summer beach sun sunshine")

# clothes for a theme, one per child so that no two look the same. Who already owns such an outfit keeps their own.
P = lambda top, trim="#ffffff", motif="stars", second="#fff3b0": dict(style="pyjamas", top=top, trim=trim, motif=motif, second=second)
R = lambda top, trim, boot, under="#3a6fd0": dict(style="raincoat", top=top, trim=trim, boot=boot, under=under)
T = lambda top, bottom, stripes=None, motif=None: dict(style="tee", top=top, bottom=bottom, stripes=stripes, motif=motif, denim=False)
H = lambda top, bottom, lining: dict(style="hoodie", top=top, bottom=bottom, lining=lining)
WARDROBE = dict(
    pyjamas=[P("#ffb3c9", motif="dots", second="#ffffff"), P("#9ad9c0"), P("#ffd98a", motif="dots", second="#ff9a6a"), P("#c3b0f5"), P("#8fb8ff", motif="stripes", second="#ffffff"), P("#ff9f8a", motif="dots", second="#fff3b0")],
    raincoat=[R("#ff6b5e", "#ffc2b8", "#2f8fe0"), R("#4fb7f0", "#c8ecff", "#ffc21f"), R("#66c454", "#d4f2c4", "#e2342c"), R("#b07ff0", "#e6d5ff", "#ffc21f"), R("#ff8fb8", "#ffd9e6", "#2ea48f")],
    summer=[T("#ffd23f", "#2f8fe0"), T("#ffffff", "#ff6b5e", "#4fb7f0"), T("#ff8fb8", "#ffffff"), T("#ffffff", "#2ea48f", "#ff9a2e"), T("#7fd8d0", "#ff8f3a")],
    winter=[H("#e2342c", "#33507a", "#ffffff"), H("#2ea48f", "#5a4636", "#fff1d6"), H("#4f7fe0", "#3a3f55", "#ffffff"), H("#ff9ecb", "#5a4a86", "#ffffff"), H("#ffb52e", "#2f5a4a", "#fff1d6")])
ANIMAL_WEAR = dict(          # what animals of the cast put on, by theme; "" is every other theme
    party=["party_hat", dict(item="party_hat", color="#2fa8d8", stripe="#ffffff"), dict(item="bowtie", color="#ffb52e"), dict(item="party_hat", color="#ffcf2e", stripe="#ff5a8a"), dict(item="bow", color="#7d6be0")],
    winter=["scarf", dict(item="scarf", color="#e2342c"), dict(item="scarf", color="#2ea48f", stripe="#ffe066"), dict(item="scarf", color="#7d6be0")],
    animals=["straw_hat", dict(item="scarf", color="#e2342c"), dict(item="bowtie", color="#3f8fe8"), "bow", "flower", dict(item="bowtie", color="#ffb52e")],
    **{"": [dict(item="bowtie", color="#3f8fe8"), "flower", dict(item="bowtie", color="#e2342c"), dict(item="bow", color="#ffb52e"), dict(item="scarf", color="#2ea48f", stripe="#ffe066")]})
OWN = dict(pyjamas=("lila", "bo"), raincoat=("poppy",), summer=("ravi",), winter=("kai", "bo"))


def words_of(text): return re.findall(r"[a-z]+", (text or "").lower())


def recent_shows(folder=None, skip=None):
    """Cast, places and theme of the films made last, newest first."""
    from ..core.config import ROOT
    from ..characters.library import kind
    L = []
    for p in (folder or ROOT / "shows").glob("*/show.json"):
        if skip and p.parent.name == skip:
            continue
        try:
            d = json.loads(p.read_text()); L.append((p.stat().st_mtime, dict(name=p.parent.name, theme=(d.get("direction") or {}).get("theme"), cast=sorted({c.get("who") or c["name"] for s in d["shots"] for c in s.get("cast", []) if kind(c.get("who") or c["name"]) == "person"}), places=sorted({s.get("set", "stage") for s in d["shots"]}), home=d["shots"][0].get("set", "stage"), story=((d.get("direction") or {}).get("story") or {}).get("name"))))
        except (ValueError, KeyError, OSError):
            continue
    return [q for _, q in sorted(L, key=lambda t: -t[0])][:KEEP]


def theme_for(text, title="", bpm=None, energy=None):
    """(theme, second theme or None, matched words). Title words count three times. Without any match the tempo decides."""
    W, N = words_of(text), words_of(title); s = {}
    for k, t in THEMES.items():
        v = set(t["words"].split()); hit = [w for w in W if w in v]; s[k] = sum(1 / np.sqrt(1 + hit[:i].count(w)) for i, w in enumerate(hit)) + 3 * sum(w in v for w in N)      # a refrain repeated ten times is not ten subjects
    order = sorted(s, key=s.get, reverse=True); top = order[0]
    if s[top] <= 0:
        slow = bpm is not None and bpm < 84 or energy is not None and energy < .25; fast = bpm is not None and bpm > 118; return ("bedtime" if slow else "party" if fast else "play"), None, []
    v = set(THEMES[top]["words"].split()); return top, (order[1] if s[order[1]] >= max(.45 * s[top], 1) else None), sorted({w for w in W + N if w in v})


def places_in(text, title=""):
    """Places the song names or hints at, strongest first: {place: score}. A repeated word counts less each time, words of the title three times, the name of the place itself double."""
    W, N = words_of(text), words_of(title); s = {}
    for p, v in PLACES.items():
        v = {*v.split(), p}; hit = [w for w in W if w in v]; s[p] = sum((2 if w == p else 1) / np.sqrt(1 + hit[:i].count(w)) for i, w in enumerate(hit)) + 3 * sum(2 if w == p else 1 for w in set(N) if w in v)
    return {p: round(float(q), 2) for p, q in sorted(s.items(), key=lambda t: -t[1]) if q}


def pick(pool, rank, used, rg, n=1):
    """n names from a pool: earlier in `rank` is better, used recently is worse, a little chance decides close calls."""
    score = {c: (.7 * (1 - rank.index(c) / (len(rank) + 1)) if c in rank else .10) - sum((.75, .50, .35, .20)[min(k, 3)] for k, u in enumerate(used) if c in u) + .42 * rg.rand() for c in pool}; return sorted(score, key=score.get, reverse=True)[:n]


def treat(text, title="", bpm=None, energy=None, cast=None, place=None, season=None, seed=0, recent=None, brief=None, newcomers=()):
    """The creative direction as a plain dictionary. cast, place and season overrule the choice; recent: list from recent_shows(); brief: wishes, see brief.py; newcomers: characters made for this film, who get a part."""
    brief = brief or {}; cast = cast or [c.lower() for c in brief.get("cast", [])] or None; place = place or brief.get("place"); season = season or brief.get("season")
    W = set(words_of(text) + words_of(title)); theme, second, hits = theme_for(text, title, bpm, energy); theme, second, hits = (brief["theme"], second if second != brief["theme"] else None, hits) if brief.get("theme") else (theme, second, hits); t = THEMES[theme]; recent = recent_shows() if recent is None else recent; rg = np.random.RandomState((sum(ord(c) * (i + 7) for i, c in enumerate(title + text)) + 7919 * seed) % 2 ** 31); why = [f"Theme '{theme}' ({t['mood']}): " + ("chosen in the brief." if brief.get("theme") else f"the song sings about {', '.join(hits[:8])}." if hits else "no theme in the words, so the tempo decided.")]
    used, seen, homes = [q["cast"] for q in recent], [q["places"] for q in recent], [[q["home"]] if q.get("home") else q["places"] for q in recent]; named = [c for c, v in ROLES.items() if W & set(v.split())] + [c for c in CHILDREN if c in W and c != "bo"]
    if cast:
        cast = list(cast); why.append(f"Cast chosen by you: {', '.join(cast)}.")
    else:
        sung_of = [a for a in ANIMAL_STARS if W & {a, a + "s", *SOUND_OF[a].split()}]
        kids = [c for c in named if c in CHILDREN] + [c for c in newcomers if c in CHILDREN and c not in named]; n = t["cast"] + (energy is not None and energy > .7 and t["cast"] < 3); kids += pick([c for c in CHILDREN if c not in kids], t["kids"], used, rg, max(n - len(kids), 0)); grown = [c for c in [*named, *newcomers] if c not in CHILDREN][:2]
        kids = kids if not newcomers or len(kids) < 2 or kids[0] not in newcomers else [next(c for c in kids if c not in newcomers), *newcomers, *[c for c in kids if c not in newcomers][1:]] if any(c not in newcomers for c in kids) else kids         # somebody known opens the film
        if not grown and (t.get("grown_up") or rg.rand() < .30):
            grown = pick(t["adults"], t["adults"], used, rg)
        if theme == "animals" and len(sung_of) >= 3 and not named and not newcomers and rg.rand() < .6:      # nobody but animals in the words: they can carry the film alone
            cast = sorted(sung_of, key=lambda a: -rg.rand())[:4]; why.append(f"Cast: {', '.join(cast)}. The words name only animals, so they are the stars, on two legs and singing.")
        else:
            cast = kids + grown; why.append(f"Cast: {', '.join(cast)}" + (f" ({', '.join(named)} because the words name them)" if named else "") + (f"; not again the same faces as in {recent[0]['name']}." if recent else "."))
    sung = places_in(text, title); titled = [p for p in sung if p in words_of(title)]; heard = titled or [p for p, q in sung.items() if q >= 2 and theme in ANYWHERE and not (second and p not in THEMES[second]["home"] + t["home"] + t["away"])]
    home = place or (heard[0] if heard else pick(t["home"], t["home"], homes, rg)[0]); away = [p for p, q in sung.items() if q >= 2 and p != home][:3] + [p for p in pick(t["away"], t["away"], seen, rg, 4) if p != home and p in NEAR.get(home, p).split()] + [p for p in NEAR.get(home, "").split() if p in OUTDOORS or theme not in ANYWHERE][:2] + [p for p in (THEMES[second]["home"] if second else ()) if p != home]; away = list(dict.fromkeys(away)); why.append(f"Places: starts and ends in '{home}'" + (f" because {'the title says' if titled else 'the words say'} so" if heard and not place else "") + (f", visits {', '.join(away)}" if away else "") + (f" ('{second}' is the second theme)." if second else "."))
    if not season:
        s = {k: len(h) if (h := W & set(v.split())) - {"fall", "leaves"} or len(h) > 1 else 0 for k, v in SEASON_WORDS.items()}; b = max(s, key=s.get);      # "fall" alone is mostly the verb
        season = b if s[b] else t.get("season") or ("summer", "spring", "summer", "autumn")[rg.randint(4)]
    wear = {}
    if t.get("wear"):
        L = [WARDROBE[t["wear"]][i] for i in rg.permutation(len(WARDROBE[t["wear"]]))]
        for c in cast:
            if c in CHILDREN and c not in OWN[t["wear"]]:
                wear[c] = dict(outfit=L[len(wear) % len(L)])
        why.append(f"Clothes: {t['wear']} for {', '.join(wear) or 'nobody'}" + (f"; {', '.join(c for c in cast if c in OWN[t['wear']])} wear their own." if any(c in OWN[t["wear"]] for c in cast) else "."))
    if (Z := [c for c in cast if c in ANIMAL_STARS]):          # small signs of who they are, never two the same
        L = ANIMAL_WEAR.get("winter" if season == "winter" else theme, ANIMAL_WEAR[""]); k = rg.permutation(len(L)); [wear.update({c: dict(wear=[dict(item="bow", color="#3f8fe8") if (c, L[k[i % len(L)]]) == ("pig", "bow") else L[k[i % len(L)]]])}) for i, c in enumerate(Z)]; why.append("Accessories: " + ", ".join(f"{(v if isinstance(v, str) else v['item']).replace('_', ' ')} for {c}" for c in Z for v in wear[c]["wear"]) + ".")
    weather = t.get("weather") or ("leaves" if season == "autumn" else "petals" if season == "blossom" else None); r = lambda L: [L[i] for i in rg.permutation(len(L))]
    why.append(f"Light {' to '.join(dict.fromkeys(t['light']))}, {season}" + (f", {weather}" + (" that clears up for the ending" if t.get("clears") else "") if weather else "") + "."); hook = t["hooks"][rg.randint(len(t["hooks"]))]
    hook = hook if hook in ("pop_up", "big_face", "countdown") or not any(c in ANIMAL_STARS for c in cast) else "pop_up"          # hands before the eyes are for people
    from . import story
    stars = [c for c in cast if c in CHILDREN]; grown = [c for c in cast if c not in CHILDREN and c not in ANIMAL_STARS]; q = brief.get("story"); q = {"name": q} if isinstance(q, str) else dict(q or {}); away = list(brief.get("away", away)); toys = list(brief.get("props", t.get("props", ()))); sung = next((k for k in story.TOYS if k in W or k + "s" in W), None); q.setdefault("toy", sung) if sung else None      # the thing the song sings about
    name = q.get("name") or (story.choose(f"{title} {text}", theme, stars, grown, 1 + len(away), theme == "bedtime", [u.get("story") for u in recent], seed) if stars else ("journey" if theme in ("travel", "ocean") else "gather" if len(cast) > 2 else "together")); tale = story.Tale(name, cast, stars, 1., home, away[-1] if away and theme == "travel" else home, toys, *(q.get(k) and q[k].lower() for k in ("hero", "toy", "friend"))); why.append(f"Story '{tale.name}': {tale.about}")
    D = dict(theme=theme, second=second, mood=t["mood"], cast=cast, home=home, away=away, light=list(t["light"]), inside=list(t["inside"]), season=season, weather=weather, clears=bool(t.get("clears")), night_weather=t.get("night_weather"), wardrobe=wear, hook=hook, story=dict(name=tale.name, hero=tale.hero, friend=tale.friend, toy=tale.toy, about=q.get("about") or tale.about), dances=[r(q) for q in t["dance"]], sizes=list(t["size"]), moves=r(t["move"]), burst=t.get("burst"), props=toys, bars_per_shot=t["bars"], why=why)
    if (L := brief.get("light")):                                    # one light, or morning, middle and evening
        D["light"] = [L[0], L[len(L) // 2], L[-1]]
    D["wardrobe"].update({k.lower(): v for k, v in brief.get("wardrobe", {}).items()}); D.update({k: brief[k] for k in ("hook", "weather", "burst", "mood", "bars_per_shot") if k in brief}); return D
