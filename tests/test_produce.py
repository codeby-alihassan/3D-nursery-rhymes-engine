"""From song to film: story arcs, brief, new characters, song editing, corrections, shares, and the production that ties them together.
Nothing here renders. The production test replaces the slow departments by quick stand-ins; the reel test (marked slow) needs ffmpeg."""
import copy
import json
import numpy as np
import pytest
from conftest import picture, tune_with_beat
from studio import produce
from studio.planning import brief, repair, story, treatment
from studio.planning.director import plan
from studio.planning.show import Show

SR = 48000
TEXTS = dict(gather="cow says moo and duck says quack all the farm friends come along together", whole_day="good morning sun wake up stretch and yawn a brand new day", lost_and_found="where is my teddy where did it go i look and look", first_time="count with me one two three teacher shows me how to read and write", rain_or_shine="rain on my umbrella splash in the puddles the rain is falling", gift="mummy i love you grandma i love you hug me my family", journey="drive the bus the wheels go round far away on the road")


def song(n=240, bpm=116):
    per = 60 / bpm; B = [.4 + k * per for k in range(n)]; L = n // 6 // 4 * 4; E = dict(A=.5, B=.9, C=.6); S = [dict(start_beat=k * L, end_beat=(k + 1) * L if k < 5 else n, label=c, energy=E[c]) for k, c in enumerate("ABABCB")]
    return dict(duration=n * per + 1, bpm=bpm, steady=True, first_beat=.4, beats=B, downbeat=0, energy=[E[q["label"]] for q in S for _ in range(q["end_beat"] - q["start_beat"])], sections=S, vocals=[])


def words(text, n=180, per=.52): w = text.split(); return [(w[i % len(w)], 1 + i * per, 1.3 + i * per) for i in range(n)]
def errors(d): return [p for p in Show(d, ".").problems() if "audio" not in p]


@pytest.fixture
def library(tmp_path, monkeypatch):
    """New characters land in a temporary folder and are forgotten afterwards."""
    from studio.characters.library import CAST
    (tmp_path / "lib" / "characters").mkdir(parents=True); (tmp_path / "lib" / "clips").mkdir(); monkeypatch.setenv("STUDIO_LIBRARY", str(tmp_path / "lib")); monkeypatch.setattr("studio.characters.invent.ROOT", tmp_path); (tmp_path / "lib").rename(tmp_path / "library"); monkeypatch.setenv("STUDIO_LIBRARY", str(tmp_path / "library")); a, b = dict(CAST), list(treatment.CHILDREN); yield tmp_path / "library" / "characters"
    CAST.clear(); CAST.update(a); treatment.CHILDREN[:] = b


@pytest.mark.parametrize("arc", TEXTS)
def test_every_story_can_be_told(arc):
    d = plan(song(), words(TEXTS[arc]), title="A Song", recent=[], brief=dict(story=arc)); S = d["direction"]["story"]; assert S["name"] == arc and S["about"] and "{" not in S["about"] and errors(d) == [] and any(s.get("story") for s in d["shots"]); assert not any("_named" in s for s in d["shots"])


def test_the_words_choose_the_story_and_the_last_films_are_avoided():
    c = lambda t, **k: story.choose(TEXTS[t], None, ["a", "b", "c"], ["m"], 4, **k); assert c("lost_and_found") == "lost_and_found" and c("rain_or_shine") == "rain_or_shine" and c("journey") == "journey"
    assert story.choose("la la la", "play", ["a", "b", "c"], [], 4) != story.choose("la la la", "play", ["a", "b", "c"], [], 4, recent=[story.choose("la la la", "play", ["a", "b", "c"], [], 4)])


def test_friends_join_one_after_the_other():
    d = plan(song(), words(TEXTS["gather"]), ["mimi", "leo", "kai"], title="Friends", recent=[], brief=dict(story="gather")); who = [sum(c["name"] in ("mimi", "leo", "kai") for c in s["cast"]) for s in d["shots"]]; assert max(who[:3]) == 1 and max(who[-4:]) == 3
    d = plan(song(), words("the bus goes round come along on the bus all the friends join"), ["mimi", "leo", "kai", "amara"], title="Bus", recent=[], brief=dict(story="gather")); assert any(s["set"] == "bus" for s in d["shots"]) and not any("Amara joins" in s.get("story", "") for s in d["shots"]), "the driver was there all the time"


def test_the_lost_thing_is_gone_in_the_middle():
    d = plan(song(), words(TEXTS["lost_and_found"]), ["kai", "poppy"], title="Teddy", recent=[]); assert d["direction"]["story"]["toy"] == "teddy"; end = d["shots"][-1]["end"]; has = [(s["start"] / end, any(p["prop"] == "teddy" and p.get("hold") for p in s.get("props", []))) for s in d["shots"]]; assert any(h for u, h in has if u < .24) and not any(h for u, h in has if .24 <= u < .8) and any(h for u, h in has if u >= .8)


def test_a_story_never_changes_a_movement_the_words_name():
    t = story.Tale("shy_star", ["mimi", "leo"], ["mimi", "leo"], 100, hero="leo"); s = lambda i, a: dict(id=i, start=a, end=a + 6, set="farm", camera={}, cast=[dict(name=n, at=[0, 0], play=[dict(clip="clap", start=0)]) for n in ("mimi", "leo")]); S = [s("010", 0), s("020", 8), s("030", 14)]; story.tell(t, S, ["020"]); clip = lambda k: S[k]["cast"][1]["play"][0]["clip"]; assert clip(1) == "clap" and clip(2) == "listen"


def test_brief_mistakes_are_named_and_wishes_are_kept():
    assert "unknown entry" in brief.problems(dict(foo=1))[0]; P = " ".join(brief.problems(dict(theme="x", cast=["nobody"], scenes=[dict(place="moon")], characters=[dict(name="Zed", who="robot")]))); assert all(k in P for k in ("theme", "nobody", "moon", "robot", "say when"))
    b = dict(cast=["poppy", "kai"], place="beach", scenes=[{"from": 20, "to": 27, "place": "park", "cast": ["kai"], "feel": "sad", "notes": "kai alone"}, {"when": "the waves", "move": "swim"}]); assert brief.problems(b) == []; d = plan(song(), words("we go to see the waves in the sun"), title="Sea", recent=[], brief=b); q = [s for s in d["shots"] if s.get("story") == "kai alone"]; assert errors(d) == [] and q and all(s["set"] == "park" and [c["name"] for c in s["cast"]] == ["kai"] and s["cast"][0]["feel"][-1]["emotion"] == "sad" for s in q)
    assert any(e["clip"] == "swim" for s in d["shots"] for c in s["cast"] for e in c["play"]) and brief.missing(dict(scenes=[dict(when="never sung")]), words("la la")) == ["never sung"]


def test_new_characters_are_new_dressed_and_repeatable(library):
    from studio.characters import invent as I
    from studio.characters.library import sheet
    a, b = I.invent(5, "ocean"), I.invent(5, "ocean"); assert a == b and I.problems(a) == [] and a["outfit"]["style"]; old = I.everybody(); assert max(I.likeness(a, q) for q in old.values()) < .9; n = I.enroll(a); assert (library / f"{n}.json").exists()
    assert n in treatment.CHILDREN and sheet(n)
    with pytest.raises(ValueError):
        I.enroll(a)
    old, same, other = (dict(style="tee", top="#111111", shoe="#222222"), dict(style="tee", top="#ffffff"), dict(style="raincoat")); assert I._mix("outfit", old, same) == dict(style="tee", top="#ffffff", shoe="#222222") and I._mix("outfit", old, other) == dict(style="raincoat", top="#111111")
    c = I.invent(1, who="boy", hair=dict(style="curls")); assert c["hair"]["color"] and c["hair"]["style"] == "curls" and I.problems(c) == []


def test_song_is_shortened_and_lengthened_on_the_beat():
    from studio.audio import edit
    from studio.audio.analysis import analyse
    x = np.stack([tune_with_beat(64, 120)] * 2, 1); A = analyse(x)
    for want in (44, 90):
        y = edit.splice(x, edit.pieces(x, A, want)); B = analyse(y); assert abs(len(y) / SR - want) < 9 and B["steady"] and abs(B["bpm"] - 120) < .5
    q = np.concatenate([np.zeros((SR * 2, 2), np.float32), x[:SR * 6], np.zeros((SR * 3, 2), np.float32)]); t, a = edit.trim(q); assert 1.7 < a < 2 and len(t) < len(q) - SR * 3 and np.array_equal(edit.trim(x)[0][:SR], x[:SR])


def test_mouth_follows_a_voice_without_words():
    from studio.audio import lipsync
    v = np.zeros(SR * 4, np.float32); t = np.arange(int(.35 * SR)) / SR; s = sum(np.sin(2 * np.pi * 220 * k * t) * (np.exp(-((220 * k - 750) / 120) ** 2) + .6 * np.exp(-((220 * k - 1200) / 160) ** 2) + .02) for k in range(1, 18)) * np.hanning(len(t)) ** .4; at = [.4, 1.2, 2., 2.8]
    for a in at:
        v[int(a * SR):int(a * SR) + len(s)] += s.astype(np.float32) * .3
    L = [q for q in lipsync.from_voice(v) if q[0] != "m"]; assert len(L) == 4 and all(abs(q[1] - a) < .1 for q, a in zip(L, at)) and lipsync.curves(L, 120, 30) is not None


def film():
    return plan(song(120), words("dance and play in the park with me"), ["mimi", "leo"], title="Mend", recent=[])


def test_faults_are_corrected_and_never_made_worse(tmp_path):
    d = film(); ids = [s["id"] for s in d["shots"]]; sh = Show(d, tmp_path); before = copy.deepcopy(d["shots"]); n = []

    def check(show, i):
        n.append(i); s = show.shot(i[0]); k = s["camera"].get("dolly", 1.); k = min(k) if isinstance(k, list) else k; who = s["cast"][0]["name"]; f = lambda c, t: dict(check=c, ok=False, detail=f"{who}: {t}", shot=s["id"], frames=[1], level="error")
        return ([f("faces in frame", "head leaves the picture")] if s["id"] == ids[1] and k < 1.1 * (before[1]["camera"].get("dolly", 1.) if np.isscalar(before[1]["camera"].get("dolly", 1.)) else 1) else []) + ([f("no jerks", "head jumps")] if s["id"] == ids[2] and s.get("staging") != "plain" else []) + ([f("clothes fit", "x")] if s["id"] == ids[3] else [])
    r = repair.mend(sh, check=check, log=lambda t: None); assert {q["shot"] for q in r["repaired"]} == {ids[1], ids[2]} and [q["shot"] for q in r["open"]] == [ids[3]]; assert sh.shots[0] == before[0] and sh.shots[3] == before[3] and errors(d) == []; k = len(n); repair.mend(sh, check=check, log=lambda t: None); assert len(n) == k, "a second run builds nothing twice"


def test_every_remedy_leaves_a_valid_film():
    d = film()
    for s in d["shots"]:
        for k, fn in {**repair.REMEDIES, "plain": lambda q, *a: repair.plain(q)}.items():
            for firm in (False, True):
                q = copy.deepcopy(s); fn(q, [q["cast"][0]["name"]], firm); assert errors({**d, "shots": [q]}) == [], (k, s["id"])


def test_correction_first_keeps_the_sung_movement():
    s = dict(id="010", start=0, end=8, set="park", camera={}, cast=[dict(name="kai", at=[0, 0], play=[dict(clip="groove", start=-4), dict(clip="spin", start=3., end=6.6, blend=.6, dur=3.)]), dict(name="leo", at=[1, 0], play=[dict(clip="clap", start=-4)], travel=[dict(start=0, end=3, src=[3, 0], dst=[1, 0], clip="run", end_facing=0.)])]); f = lambda n: [dict(check="no sliding feet", ok=False, detail=f"{n}: planted foot moves", shot="010", frames=[1], level="error")]
    q = copy.deepcopy(s); repair.cure(q, f("kai"), 0); assert q["cast"][0]["play"][1]["clip"] == "spin" and q["cast"][0]["play"][1]["dur"] > 3 and q["cast"][1] == s["cast"][1]; repair.cure(q, f("kai"), 1); assert [e["clip"] for e in q["cast"][0]["play"]] == ["groove"]
    q = copy.deepcopy(s); repair.cure(q, f("leo"), 0); assert q["cast"][1]["travel"][0]["src"] == [2.6, 0.]; repair.cure(q, f("leo"), 1); assert "travel" not in q["cast"][1]


def test_shares_cover_the_film_once():
    from studio.render.engine import share
    s = Show(film(), "."); L = [share(s, k, 3) for k in (1, 2, 3)]; assert sorted(sum(L, [])) == sorted(q["id"] for q in s.shots); n = [sum(s.frames(s.shot(i))[1] for i in q) for q in L]; assert max(n) < 1.6 * min(n)
    with pytest.raises(ValueError):
        share(s, 4, 3)


def test_production_goes_on_where_it_stopped(tmp_path, monkeypatch):
    """All departments are replaced by stand-ins: order, memory, new input, pauses and failures are what is tested."""
    monkeypatch.setattr(produce, "ROOT", tmp_path); (tmp_path / "shows").mkdir(); f = tmp_path / "my_tune-final.mp3"; f.write_bytes(b"song"); did = []; fail = [True]

    def fake(name, *files):
        def go(self, *a, **k):
            did.append(name); [(self.dir / q).parent.mkdir(exist_ok=True) or (self.dir / q).write_text('{"shots": [], "audio": {}}') for q in files]
            if name == "render" and fail[0]:
                fail[0] = False; raise produce.Stop("time is up", 2)
            return dict(n=name)
        return go
    for n, q in dict(song=["audio/song.flac"], analysis=["analysis.json"], words=["words.json", "audio/guide.flac"], characters=[], plan=["show.json"], check=[], sound=[], pictures=[], render=[], inspect=[], export=[], report=[]).items():
        monkeypatch.setattr(produce.Production, n, fake(n, *q))
    monkeypatch.setattr(produce.Production, "_there", lambda self: True); say = lambda t: None; P = produce.Production(str(f), say); assert P.dir.name == "my_tune" and P.o["title"] == "My Tune" and P.run("plan") == 0 and did == ["song", "analysis", "words", "characters", "plan", "report"]; did.clear()
    assert produce.Production(str(f), say).run() == 2 and did == ["check", "sound", "pictures", "render"]; did.clear(); assert produce.Production("my_tune", say).run() == 0 and did == ["render", "inspect", "export", "report"]; did.clear()
    assert produce.Production("my_tune", say, seed=3).run("plan") == 0 and did == ["plan", "report"]; did.clear(); g = tmp_path / "x" / "my_tune.mp3"; g.parent.mkdir(); g.write_bytes(b"another song"); assert produce.Production(str(g), say).dir.name == "my_tune_2", "another song never touches an existing film"
    P = produce.Production("my_tune", say); monkeypatch.setattr(produce.Production, "plan", lambda self: 1 / 0); P.again("plan")
    with pytest.raises(ZeroDivisionError):
        P.run()
    assert json.loads((P.dir / "production.json").read_text())["stages"]["plan"]["state"] == "failed"


def test_titles_cover_and_upload_text():
    assert produce.nice("my_new-song (final) v2") == "My New Song" and produce.nice("123456") == "New Song"; s = Show(film(), "."); assert 0 <= produce.cover(s) < s.total; t = produce.upload_text(s, dict(words=[("hello", 0, 1)])); assert "made for kids" in t and "hello" in t


@pytest.mark.slow
def test_reels_bring_frames_back(tmp_path):
    from studio.render.engine import Job
    from studio.render.reels import pack, unpack
    from PIL import Image
    d = film(); d["shots"] = d["shots"][:1]; d["size"] = [640, 360]; j = Job(Show(d, tmp_path), "final", tmp_path / "o" / "final", frames="0:6"); i = j.ids[0]
    for k in range(6):
        picture(k).save(j.path(i, k))
    keep = tmp_path / "safe"; assert pack(j, keep, log=lambda t: None)[0][1] == 6 and pack(j, keep, log=lambda t: None) == []; good = np.array(Image.open(j.path(i, 2)).convert("RGB"), float)
    for k in (1, 2):
        j.path(i, k).unlink()
    assert unpack(j, keep, log=lambda t: None) == 2 and j.missing(i) == [] and np.abs(np.array(Image.open(j.path(i, 2)), float) - good).mean() < 1.5 and pack(j, keep, log=lambda t: None) == []


def test_the_report_does_not_call_unfinished_work_finished(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "ROOT", tmp_path); (tmp_path / "shows" / "x").mkdir(parents=True); f = tmp_path / "x.mp3"; f.write_bytes(b"x"); P = produce.Production(str(f), lambda t: None); d = film(); (P.dir / "show.json").write_text(json.dumps(d))
    P.s["stages"] = dict(plan=dict(state="done", info=dict(shots=3, theme="play", cast=["mimi"]))); P.report(); t = (P.dir / "PRODUCTION.md").read_text(); assert "not done yet: song" in t and "render" in t.split("Still open")[1] and "Nothing that the automatic" not in t


def test_a_shot_that_cannot_be_built_stops_the_production(tmp_path, monkeypatch):
    monkeypatch.setattr(produce, "ROOT", tmp_path); (tmp_path / "shows").mkdir(); f = tmp_path / "y.mp3"; f.write_bytes(b"y"); P = produce.Production(str(f), lambda t: None); P.dir.mkdir(exist_ok=True); (P.dir / "show.json").write_text(json.dumps(film()))
    monkeypatch.setattr(repair, "mend", lambda *a, **k: dict(checked=1, clean=0, repaired=[], open=[dict(shot="010", check="can be built", detail="KeyError: x", level="error")]))
    with pytest.raises(RuntimeError, match="cannot be built"):
        P.check()


def test_render_inspection_and_export_fit_together(tmp_path, monkeypatch):
    """The real stages with drawn pictures instead of Blender and without the video encoder: a slice of the render, a pause, a damaged frame that is made again, delivery."""
    import inspect
    from PIL import Image
    from studio.export import deliver as D
    from studio.render import engine as E
    monkeypatch.setattr(produce, "ROOT", tmp_path); (tmp_path / "shows").mkdir(); f = tmp_path / "z.mp3"; f.write_bytes(b"z"); P = produce.Production(str(f), lambda t: None, formats="youtube_1080p,vertical_1080p"); d = film(); d["shots"] = d["shots"][:2]; d["size"] = [640, 360]
    for i, s in enumerate(d["shots"]):
        s.update(start=2 * i, end=2 * i + 2, fx=[])
    P.dir.mkdir(exist_ok=True); (P.dir / "show.json").write_text(json.dumps(d)); real, sent, calls = {k: inspect.signature(q) for k, q in (("render", E.render), ("deliver", D.deliver))}, {}, []

    def render(*a, **k):
        q = real["render"].bind(*a, **k).arguments; calls.append(q); j = E.Job(q["show"], q["preset"], shots=q.get("shots")); first = len(calls) == 1; at = {s["id"]: j.show.frames(s)[0] for s in j.show.shots}
        for i in j.ids:
            for n in j.missing(i)[:9 if first else None]:
                (Image.new("RGB", (640, 360)) if n == 12 and i == j.ids[0] and len(calls) == 2 else picture(at[i] + n)).save(j.path(i, n))
        return j.manifest(last_run=dict(wall_seconds_per_frame=1.))

    def deliver(*a, **k):
        q = real["deliver"].bind(*a, **k).arguments; sent.update(q); (q["job"].dir.parent / "delivery").mkdir(); return dict(files=[dict(file=f"z_{n}.mp4", ok=True, checks=[]) for n in q["formats"]], thumbnail=dict(file="z.jpg"))
    monkeypatch.setattr(E, "render", render); monkeypatch.setattr(D, "deliver", deliver); r = P.render(); assert len(calls) == 2 and r["frames"] == sum(P.show().frames(s)[1] for s in d["shots"]); r = P.inspect(); assert len(calls) == 3 and not any(q["check"] in ("not blank", "frames complete") for q in r["open"]) and len(P.s["redone"]) >= 1
    r = P.export(); assert sent["formats"] == ["youtube_1080p", "vertical_1080p"] and 0 <= sent["thumb"] < P.show().total and len(r["files"]) == 2 and (P.job().dir.parent / "delivery" / "youtube.txt").exists()
    with pytest.raises(produce.Stop):
        [p.unlink() for p in P.job().dir.rglob("f_*.png")]; P.render(time_limit=1e-9)
