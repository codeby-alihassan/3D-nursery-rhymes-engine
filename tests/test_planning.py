"""Song analysis, lyrics, hooks, the automatic director, the show checker and new productions."""
import json
import numpy as np
import pytest
from conftest import tune_with_beat
from studio import cli
from studio.audio import analysis, lyrics
from studio.planning import director, hooks, treatment
from studio.planning.show import Show, assemble


@pytest.fixture(scope="module")
def song(tmp_path_factory):
    from studio.audio import io
    from studio.audio.voice import lowpass
    x = tune_with_beat(48., 118., .21); n = len(x); q = x.copy(); q[n // 3:2 * n // 3] = lowpass(x, 700)[n // 3:2 * n // 3] * .5; p = tmp_path_factory.mktemp("song") / "song.wav"; io.save(p, np.stack([q, q], 1)); return p, analysis.analyse(p)


@pytest.mark.parametrize("bpm,first", [(92., .1), (120., .33), (141., .0)])
def test_tempo_and_beats(bpm, first):
    r = analysis.analyse(tune_with_beat(24., bpm, first)); assert abs(r["bpm"] - bpm) < .25 and r["steady"]; per = 60 / bpm; e = (np.array(r["beats"]) - first + per / 2) % per - per / 2; assert np.abs(np.median(e)) < .02, f"beats are {np.median(e) * 1000:.0f} ms off"


def test_sections_and_energy(song):
    r = song[1]; assert len(r["sections"]) >= 3 and r["sections"][0]["start_beat"] == 0; mid = [s for s in r["sections"] if s["start"] < 24 < s["end"]][0]; assert mid["energy"] < .75 * max(s["energy"] for s in r["sections"]) and abs(mid["start"] - 16) < 2.2 and abs(mid["end"] - 32) < 2.2


def test_lyrics_alignment():
    heard = [("Good", .5, .7, 1.), ("mourning", .7, 1.1, .6), ("farm", 1.2, 1.6, .9), ("clap", 2.0, 2.3, .9), ("hands", 2.6, 3., .9)]; L = lyrics.align("Good morning, farm! Clap your hands", heard); assert [q[0] for q in L] == ["Good", "morning,", "farm!", "Clap", "your", "hands"] and L[1][1] == .7 and not L[4][3] and 2.3 <= L[4][1] <= L[4][2] <= 2.6; assert lyrics.score("good morning farm", heard) == pytest.approx(2 / 3)


WORDS = [("clap", 9., 9.4), ("your", 9.4, 9.6), ("hands", 9.6, 10.), ("jump", 26., 26.4), ("up", 26.4, 26.8), ("with", 27, 27.2), ("the", 27.2, 27.3), ("cow", 27.3, 27.9)]


def test_director_makes_a_complete_valid_plan(song):
    p, r = song; d = director.plan(r, WORDS, ("mimi", "leo"), "Farm Song", audio=str(p)); s = Show(d, p.parent); assert s.problems() == []; assert abs(s.total / 30 - r["duration"]) < .1; cam = [(q["set"], q["camera"].get("size"), q["camera"].get("yaw", 0)) for q in s.shots]; assert all(a != b for a, b in zip(cam, cam[1:])), "two neighbours look the same"; assert len({c for c in cam}) >= .6 * len(cam)
    at = lambda t: next(q for q in s.shots if s.clock.time(q["start"]) <= t < s.clock.time(q["end"])); assert any(e["clip"] == "clap" for c in at(9.6)["cast"] for e in c["play"]), "clap is sung but nobody claps"; L = [float(s.clock.time(q["end"]) - s.clock.time(q["start"])) for q in s.shots]; assert 1.2 < min(L) and max(L) < 10.; bars = [(q["start"] - r["downbeat"]) % 4 for q in s.shots[1:]]; assert all(b == 0 for b in bars), "a cut is not on a bar line"


def test_animals_in_the_words_join(song):
    """The cow of the last line walks in with the words, and is there at the end; without the word no animal appears."""
    p, r = song; kindof = lambda q: [c["name"] for c in q["cast"] if c["name"] in director.GUESTS]; d = director.plan(r, WORDS, title="Song"); s = Show(d); assert s.problems() == []; hit = [q for q in s.shots if kindof(q)]; assert hit and all(kindof(q) == ["cow"] for q in hit); assert any(s.clock.time(q["start"]) <= 27.6 <= s.clock.time(q["end"]) for q in hit) and kindof(s.shots[-1]) == ["cow"]
    assert not any(kindof(q) for q in director.plan(r, WORDS[:-1], title="Song")["shots"]); assert director.guests_for("Quack, quack! Moo! Baa!".split()) == ["duck", "cow"] and director.guests_for(["Moo!"], ("cow",)) == []


def test_places_and_light_tell_one_day():
    """A section stays in one place, first and last are at home, the light only moves forward; a lullaby goes into the night."""
    sec = [dict(start_beat=32 * k, end_beat=32 * k + 32, label="AB"[k % 2]) for k in range(9)]; day = director.tour(sec, [], "farm"); assert day[0][0] == day[-1][0] == "farm" and len({p for p, _ in day}) >= 3; o = [director.DAY.index(l) for _, l in day]; assert o == sorted(o) and set(o) == {0, 1, 2}
    night = director.tour(sec, [(w, 1., 2.) for w in ("sleep", "little", "star", "goodnight")], "garden"); assert night[-1] == ("garden", "night"); bus = director.tour(sec, [(w, 40., 41.) for w in ("the", "wheels", "of", "the", "bus")], "farm"); assert bus[1][0] == "bus"


def test_director_is_repeatable_and_seed_varies(song):
    r = song[1]; a, b, c = (json.dumps(director.plan(r, WORDS, seed=k), default=float) for k in (0, 0, 1)); assert a == b and a != c


@pytest.mark.parametrize("name", sorted(hooks.HOOKS))
def test_every_hook_is_valid(name):
    s = hooks.make(name, 0, ["mimi", "leo"], "farm", "010"); q = Show(dict(title="h", clock=dict(bpm=120), shots=[s])); assert q.problems() == [] and s["cast"] and 2 <= s["end"] - s["start"] <= 16


def test_hook_review_catches_a_dull_opening():
    dull = Show(dict(title="d", clock=dict(bpm=120), shots=[dict(id="1", start=0, end=30, set="stage", camera=dict(size="wide"), cast=[dict(name="mimi", at=[0, 0], play=[dict(clip="idle", start=0)])])])); assert any(not ok for ok, *_ in hooks.review(dull))


def test_checker_finds_mistakes():
    bad = Show(dict(title="b", clock=dict(bpm=120), audio=dict(mix="none.wav"), shots=[dict(id="1", start=0, end=4, set="moon", light="blue", weather="frogs", set_opts=dict(season="monsoon"), fx=[dict(kind="sparks", beat=1)], props=[dict(prop="spaceship")], camera=dict(size="huge", move="wobble", on=["bob"]), cast=[dict(name="mimi", play=[dict(clip="fly_away", start=0)], feel=[dict(emotion="hmm")], hat=1), dict(name="bob")]), dict(id="1", start=5, end=5)])); P = "\n".join(bad.problems())
    for w in ("spaceship", "frogs", "monsoon", "sparks", "moon", "blue", "huge", "wobble", "bob", "fly_away", "hmm", "hat", "used twice", "ends before", "previous shot ends", "audio file is missing"):
        assert w in P, w


def test_storyboard_and_schedule(song):
    p, r = song; s = Show(director.plan(r, WORDS), p.parent); t = director.storyboard(s, "sheet.png", 20.); assert all(f"| {q['id']} |" in t for q in s.shots) and "Schedule" in t and f"{s.total * 20 / 3600:.1f} h" in t


def test_new_production_and_command_line(song, tmp_path, monkeypatch, capsys):
    from studio.planning import scaffold
    monkeypatch.setattr(scaffold, "ROOT", tmp_path); (tmp_path / "shows").mkdir(); scaffold.new_show("My First Song", song[0]); d = tmp_path / "shows" / "my_first_song"; assert (d / "audio" / "song.wav").exists(); assert cli.main(["plan", str(d / "audio" / "song.wav"), "--title", "My First Song", "--out", str(d / "show.json")]) == 0 and Show.load(d / "show.json").problems() == []
    with pytest.raises(RuntimeError):
        scaffold.new_show("My First Song")
    scaffold.new_show("Silent One"); assert Show.load(tmp_path / "shows" / "silent_one" / "show.json").problems() == []; capsys.readouterr()
    with pytest.raises(SystemExit, match="No show file"):
        cli.main(["check", "no_such_show"])


def test_transitions_are_allowed_and_render_nothing_again():
    import copy
    from studio.planning.show import Show
    d = dict(title="t", clock=dict(bpm=120), shots=[dict(id="1", start=0, end=4, set="stage", cast=[]), dict(id="2", start=4, end=8, set="stage", cast=[])]); e = copy.deepcopy(d); e["shots"][1]["transition"] = "iris"; a, b = Show(d), Show(e); assert b.problems() == a.problems() and a.key(a.shot("2")) == b.key(b.shot("2")); e["shots"][1]["transition"] = "explode"; assert any("explode" in p for p in Show(e).problems())


@pytest.mark.parametrize("fps", [24, 25, 30, 60])
def test_any_frame_rate_keeps_the_beat(fps):
    """The same moment of the song shows the same pose, whatever the frame rate; the number of pictures follows it."""
    import bpy
    s = Show(dict(title="r", fps=fps, clock=dict(bpm=120), shots=[dict(id="1", start=0, end=4, set="stage", cast=[dict(name="leo", at=[0, 0], play=[dict(clip="jump", start=0)])])])); assert s.problems() == [] and s.frames(s.shots[0])[1] == 2 * fps and s.total == 2 * fps
    sc, _ = assemble(s, "1", "preview"); arm = sc.chars["leo"].rig.obj; got = []
    for t in (0., .5, 1., 1.5):
        sc.frame(round(t * fps)); bpy.context.view_layer.update(); got.append([np.array(arm.pose.bones[b].head) for b in ("head", "hand.L", "foot.R")])
    REF.setdefault("jump", np.array(got)); assert np.abs(np.array(got) - REF["jump"]).max() < .02, np.abs(np.array(got) - REF["jump"]).max()


REF = {}


# ---- creative direction
SONGS = dict(bedtime="Hush now the moon is rising, sleep my little star, goodnight", rain="Splash in the puddles under my umbrella, drip drop rain", food="Stir the bowl and bake a cake, grandma cooks pancakes", travel="The wheels on my big red bus go beep beep down the road", ocean="Swim in the sea with the fish, shells on the beach", school="The teacher counts the letters, one two three, abc", bath="Brush your teeth and wash your hands with soap and bubbles", animals="The cow says moo and the sheep says baa on the farm", magic="A dragon and a fairy wave a magic wand", winter="Snow is falling, build a snowman, winter is cold", family="Mummy and daddy, I love you, big hug for my brother", party="Dance and shake and wiggle to the music, clap and jump", morning="Wake up, sunshine, good morning, breakfast time", play="Down the slide and up the swing, hide and seek with my ball")


@pytest.mark.parametrize("theme", sorted(SONGS))
def test_every_theme_is_recognised_and_can_be_filmed(theme):
    from studio.animation.clips import CLIPS
    from studio.camera import MOVES, SIZES
    from studio.characters.library import CAST, kind
    from studio.environments import kit
    from studio.environments.fx import BURSTS, WEATHER
    from studio.environments.sets import SEASONS, SETS
    from studio.lighting import PRESETS
    d = treatment.treat(SONGS[theme], recent=[]); assert d["theme"] == theme and set(SONGS) == set(treatment.THEMES); t = treatment.THEMES[theme]
    assert all(kind(c) == "person" and c in CAST for c in d["cast"]) and 2 <= len(d["cast"]) <= 5 and set(t["kids"]) <= set(treatment.CHILDREN) and set(t["adults"]) <= set(treatment.ROLES) and set(t["home"]) | set(t["away"]) <= set(SETS) and set(t["light"]) | set(t["inside"]) <= set(PRESETS)
    assert all(c in CLIPS for L in t["dance"] for c in L) and set(t["hooks"]) <= set(hooks.HOOKS) and set(t["size"]) <= set(SIZES) and set(t["move"]) <= set(MOVES) and d["season"] in SEASONS and {t.get("weather"), t.get("night_weather")} - {None} <= set(WEATHER) and t.get("burst") in (None, *BURSTS) and all(callable(getattr(kit, p)) for p in t.get("props", ())) and len(d["why"]) >= 4


def test_named_family_members_come():
    c = lambda s: treatment.treat(s, recent=[])["cast"]; assert "nana" in c("Bake a cake with grandma") and "sam" in c("Daddy sings in the rain") and "rosa" in c("Mummy loves me") and "amara" in c("Teacher, teacher, count to three") and not {"nana", "sam", "rosa", "amara", "otto", "joe"} & set(c("Splash splash")) - set(treatment.THEMES["rain"]["adults"])


def test_ten_films_in_a_row_do_not_look_the_same():
    """The same words again and again: faces and places change because earlier films are remembered. Mimi and Leo are not in every film."""
    recent, casts, homes = [], [], []
    for k in range(10):
        d = treatment.treat("la la la we play all day", f"Song {k}", bpm=110, recent=recent[:treatment.KEEP]); casts.append(frozenset(d["cast"])); homes.append(d["home"]); recent.insert(0, dict(name=str(k), theme=d["theme"], cast=d["cast"], places=[d["home"], *d["away"]], home=d["home"]))
    assert all(a != b for a, b in zip(casts, casts[1:])) and len(set(casts)) >= 7 and len(set(homes)) >= 2 and len(set().union(*casts)) >= 7; assert sum({"mimi", "leo"} <= c for c in casts) <= 4, casts


def test_direction_is_repeatable_and_can_be_overruled():
    a, b = (treatment.treat(SONGS["rain"], "Rain", 110, .5, recent=[]) for _ in "ab"); assert a == b; c = treatment.treat(SONGS["rain"], "Rain", cast=["mimi", "leo"], place="farm", season="autumn", recent=[]); assert c["cast"] == ["mimi", "leo"] and c["home"] == "farm" and c["season"] == "autumn" and set(c["wardrobe"]) == {"mimi", "leo"}; assert treatment.theme_for("la la la", bpm=70)[0] == "bedtime" and treatment.theme_for("la la la", bpm=130)[0] == "party"


def test_earlier_films_are_found(tmp_path):
    for k, who in enumerate(("mimi", "zuri")):
        (tmp_path / f"s{k}").mkdir(); (tmp_path / f"s{k}" / "show.json").write_text(json.dumps(dict(direction=dict(theme="play"), shots=[dict(id="1", set="park", cast=[dict(name=who), dict(name="cow")])]))); import os; os.utime(tmp_path / f"s{k}" / "show.json", (k + 1, k + 1))
    (tmp_path / "broken").mkdir(); (tmp_path / "broken" / "show.json").write_text("{"); r = treatment.recent_shows(tmp_path); assert [q["cast"] for q in r] == [["zuri"], ["mimi"]] and r[0]["places"] == ["park"] and r[0]["theme"] == "play"


@pytest.mark.parametrize("theme", ["bedtime", "rain", "food"])
def test_a_directed_film_is_complete(song, theme):
    """The whole cast is seen, verses are shared out, clothes and weather follow the direction, grown-ups and children do not stand on each other."""
    p, r = song; T = SONGS[theme].split() * 6; n = r["duration"] / len(T); W = [(w, i * n, i * n + .8 * n) for i, w in enumerate(T)]; d = director.plan(r, W, title="T", audio=str(p), recent=[], cast=["poppy", "ravi", "kai", "nana"]); s = Show(d); assert s.problems() == []; people = [[c["name"] for c in q["cast"] if c["name"] in d["direction"]["cast"]] for q in s.shots]; assert set(people[-1]) == {"poppy", "ravi", "kai", "nana"} and min(map(len, people)) < 4
    for q in s.shots:
        P = np.array([c["at"][:2] for c in q["cast"] if "at" in c], float); assert all(np.linalg.norm(a - b) > .75 for i, a in enumerate(P) for b in P[:i]), q["id"]
    if theme == "rain":
        assert s.shots[1]["weather"]["kind"] == "rain" and not s.shots[-1].get("weather") and set(d["wardrobe"]) == {"ravi", "kai"}
    if theme == "bedtime":
        assert s.shots[-1]["light"] in ("indoor_night", "night") and all(c["play"][0]["clip"] not in ("jump", "stomp") for q in s.shots[1:] for c in q["cast"] if c.get("play")); assert "Creative direction" in director.storyboard(s)


def test_rain_is_directed_with_puddles_and_a_rainbow():
    """Every jump into a puddle has its splash on the landing; no rain in front of faces; the last street shot shows the rainbow."""
    from studio.planning.director import wet
    S = wet([dict(id="1", start=0, end=8, set="street", weather="rain", cast=[dict(name="mimi", at=[-.6, 0], play=[dict(clip="splash", start=-4.)]), dict(name="leo", at=[.6, 0], play=[dict(clip="splash", start=-4.)]), dict(name="sam", at=[1.8, .4], play=[dict(clip="groove", start=-4.)])]), dict(id="2", start=8, end=12, set="street", cast=[]), dict(id="3", start=12, end=16, set="bathroom", cast=[dict(name="mimi", at=[0, 0], play=[dict(clip="splash", start=8.)])])], True); a, b, c = S
    assert a["set_opts"]["wet"] and "rainbow" not in a["set_opts"] and b["set_opts"]["rainbow"] and a["weather"]["box"][2] > 1 and "fx" not in c and "props" not in c
    for q in a["cast"][:2]:
        at = [f["beat"] for f in a["fx"] if f["at"][:2] == q["at"]]; assert len(at) >= 3 and all(x == round(x) and abs((x - q["play"][0]["start"]) % 2 - 1.25) < 1e-6 for x in at)
    assert len(a["props"]) == 2 and Show(dict(title="r", clock=dict(bpm=120), shots=S)).problems() == []
    assert "rainbow" not in wet([dict(id="1", start=0, end=4, set="street", cast=[])], False)[0].get("set_opts", {}), "only songs about rain"


def test_a_bus_song_gets_a_bus_with_a_driver():
    """Someone always drives, the children have room, nobody walks away, the colour is the sung one, and the ride is the setting of a song about a bus."""
    from studio.planning.director import BUSES, board, place_for
    from studio.planning.treatment import CHILDREN, treat
    J = lambda c, clip: dict(name=c, at=[0, 0], play=[dict(clip=clip, start=-4.)]); mk = lambda: [dict(id=f"{i}", start=i * 8, end=i * 8 + 8, set="bus", camera=dict(size="full", yaw=22), lyric=l, cast=[J("mimi", "walk"), J("leo", "clap")]) for i, l in enumerate(("we ride along", "beep beep says the horn", "home again"))]
    S = board(mk(), ["mimi", "leo", "kai", "joe"], 0, "my big red bus is on the way"); assert treat("the wheels on the bus go beep on the road", "Ride")["home"] == "bus" and place_for("the wheels on the bus") == "bus"
    for s in S:
        kids = [c for c in s["cast"] if c["name"] in CHILDREN]; x = [c["at"][0] for c in kids]; (d,) = [c for c in s["cast"] if c["name"] not in CHILDREN]
        assert d["name"] == "joe" and d["at"][0] - max(x) > .9 and min(np.diff(x)) >= .5 and abs(np.array(x)).max() < 2.3 and s["set_opts"]["col"] == BUSES["red"]["col"] and all(c["play"][0]["clip"] != "walk" for c in kids)
    v = S[0]["camera"]["yaw"] * np.pi / 180; side = [np.cos(v) * c["at"][0] + np.sin(v) * c["at"][1] for c in S[0]["cast"]]; assert v > .8 and min(np.diff(side)) > .45, "from the front nobody may hide behind another"; assert min(np.diff([np.cos(v) * x - np.sin(v) * .34 for x in (-1.5, -.5, .5)])) < .6
    assert [s["cast"][-1]["play"][0]["clip"] for s in S] == ["drive", "honk", "drive"] and len(S[0]["cast"]) == 4 and len(S[1]["cast"]) == 3 and [s["camera"]["size"] for s in S] == ["wide", "cowboy", "wide"]
    assert board(mk(), ["mimi"], 0, "")[0]["cast"][-1]["name"] not in CHILDREN, "a child must never drive"
    other = [dict(id="1", start=0, end=4, set="park", camera={}, cast=[J("mimi", "walk")])]; assert board([dict(q) for q in other], ["mimi"]) == other, "other places are left alone"; assert Show(dict(title="b", clock=dict(bpm=120), shots=S)).problems() == []


def test_the_title_and_the_words_choose_the_place():
    """A song that names its place is set there; a long song travels and never stays anywhere for a minute; animals are visited, not squeezed into the bus."""
    from studio.planning.treatment import places_in, treat
    w = "dance dance jump clap your hands shake wiggle a dancing bus comes to the farm hold your horn move move moo"; d = treat(w, "Beep Beep Farm Dance", 120, .7, recent=[]); assert d["theme"] == "party" and d["home"] == "farm" and d["away"][0] == "bus" and "title says so" in " ".join(d["why"])
    assert treat("drive the bus beep beep horn wheels go", "Beep Beep Farm Dance", 120, .7, recent=[])["home"] == "farm", "the title decides, whatever the theme"
    assert treat("dance and jump and clap", "Dance Dance", 120, .7, recent=[])["home"] != "stage" and treat(w, "Beep Beep Farm Dance", 120, .7, place="beach", recent=[])["home"] == "beach" and places_in("nothing to see") == {}
    sec = [dict(label="F", start_beat=0, end_beat=16), dict(label="G", start_beat=16, end_beat=176), dict(label="F", start_beat=176, end_beat=240)]; L = director.legs(sec); assert L[0]["start_beat"] == 0 and L[-1]["end_beat"] == 240 and all(a["end_beat"] == b["start_beat"] for a, b in zip(L, L[1:])) and max(q["end_beat"] - q["start_beat"] for q in L) <= 48
    where = [p for p, _ in director.tour(L, [], "farm", ["bus", "park", "beach"], ("noon",) * 3)]; assert where[0] == where[-1] == "farm" and len(set(where)) == 4 and all(len(set(where[k:k + 3])) > 1 for k in range(len(where) - 2)); assert len(set(p for p, _ in director.tour(sec, [], "farm", ["bus", "park", "beach"], ("noon",) * 3))) == 1, "known bad: without the cut the whole song stays on the farm"


def test_a_film_travels_next_door():
    """The farm film visits the barn, the garden or the bus stop, not the sea, unless the words name it; when the words sing about home, the film is there."""
    from studio.planning.treatment import NEAR, PLACES, treat
    assert set(NEAR) >= set(PLACES) and all(set(v.split()) <= set(PLACES) for v in NEAR.values())
    w = "dance dance jump clap your hands shake wiggle to the farm moo moo"; far = lambda d: [p for p in d["away"] if p not in NEAR[d["home"]].split()]; D = [treat(w, "Beep Beep Farm Dance", 120, .7, seed=k, recent=[]) for k in range(8)]; assert all(d["home"] == "farm" and not far(d) and len(d["away"]) >= 3 for d in D)
    assert far(dict(home="farm", away=["bus", "beach"])) == ["beach"], "known bad: the first plan of this song danced the farmyard party on a beach"
    assert "beach" in treat(w + " sand sea shell swim beach", "Beep Beep Farm Dance", 120, .7, recent=[])["away"], "sung about: then it is right"
    sec = [dict(start_beat=32 * k, end_beat=32 * k + 32) for k in range(9)]; there = director.tour(sec, [("cow", 70., 71.)], "farm", ["bus", "park", "barn"], ("noon",) * 3); empty = director.tour(sec, [], "farm", ["bus", "park", "barn"], ("noon",) * 3); assert there[2][0] == "farm" != empty[2][0]


def test_a_planned_film_finds_its_song_on_another_computer(tmp_path, monkeypatch):
    """Songs inside the project or the show folder are stored with a relative path; the file is found again after the project moved. A song elsewhere keeps its full path."""
    import shutil
    from studio.cli import beside
    from studio.core import config
    old, new = tmp_path / "a", tmp_path / "b" / "studio"; (old / "shows" / "x").mkdir(parents=True); (old / "songs").mkdir(); (old / "songs" / "my song.wav").write_bytes(b"0"); monkeypatch.setattr(config, "ROOT", old)
    rel = beside(old / "songs" / "my song.wav", old / "shows" / "x"); assert rel == "../../songs/my song.wav"; shutil.copytree(old, new); shutil.rmtree(old); assert (new / "shows" / "x" / rel).exists()
    far = tmp_path / "music.wav"; far.write_bytes(b"0"); assert beside(far, new / "shows" / "x") == str(far.resolve())
