"""From a song to a finished film: python -m studio produce <song>. One command for all departments of the studio.

    song        copy, trim, change the length, set the loudness                        audio/edit.py
    analysis    tempo, bars, sections, energy, where somebody sings                    audio/analysis.py
    words       what is sung and when, mouth movement for it                           audio/lyrics.py, lipsync.py
    characters  new, original characters for this song                                 characters/invent.py
    plan        creative direction, story, places, shots, staging, cameras             planning/
    check       builds every shot without rendering and corrects its faults            planning/repair.py, qc/stage.py
    sound       loudness, clipping, length                                             qc/sound.py
    pictures    one small picture per shot, to look at before the long render
    render      all frames; stops and continues at any time                            render/engine.py, reels.py
    inspect     looks at every finished frame, renders damaged ones again              qc/images.py
    export      delivery files, cover picture, text for the upload                     export/deliver.py
    report      what was done and what is still open                                   PRODUCTION.md

Everything is remembered in shows/<name>/production.json. The same command again goes on where it stopped; a stage is repeated
only when something it depends on has changed. What the machine decides can be overruled with a brief (planning/brief.py) or by
editing show.json: edited shots are checked and rendered again, all others are kept."""
import hashlib
import json
import re
import shutil
import time
import traceback
from pathlib import Path
from .core.config import ROOT, output_dir

STAGES = ("song", "analysis", "words", "characters", "plan", "check", "sound", "pictures", "render", "inspect", "export", "report")
OPTIONS = dict(title=None, seconds=None, language=None, lyrics=None, words=None, cast=None, place=None, hook=None, seed=0, brief=None, new_characters=None, edit=True, repair=None, pictures=True, preset="final", formats="youtube_1080p", fade=False)
PHANTOM = re.compile(r"thank(s| you) for watching|next (video|time)|subscribe|subtitles? by")      # what recognisers hear in music without words
SLICE = 2700                                  # with a safe place given, finished shots are stored there at least this often (seconds)


def sha(*x): return hashlib.sha1(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:12]
def sha_file(p): return hashlib.sha1(Path(p).read_bytes()).hexdigest()[:12]
def plain(o): return o.tolist() if hasattr(o, "tolist") else str(o)


def read(p, default=None):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return default


def write(p, d):
    p = Path(p); t = p.with_suffix(p.suffix + ".tmp"); t.write_text(json.dumps(d, indent=1, default=plain) + "\n"); t.replace(p)


def nice(stem):
    """A title from a file name: 'my_new-song (final) v2' becomes 'My New Song'."""
    s = re.sub(r"\([^)]*\)|\[[^]]*\]", " ", stem); s = re.sub(r"[_\-.]+", " ", s); s = re.sub(r"\b(final|master|mix|mp3|wav|version|audio|v\d+|\d{3,})\b", " ", s, flags=re.I); return " ".join(w[:1].upper() + w[1:] for w in s.split()) or "New Song"


def folder_for(what, title=None):
    """The production folder of a song file, or of a film that exists already (its name or folder). Returns (folder, song or None)."""
    p = Path(what)
    for q in (p, p.parent if p.name == "show.json" else p, ROOT / "shows" / str(what)):
        if q.is_dir() and ((q / "production.json").exists() or (q / "show.json").exists()):
            return q.resolve(), None
    if not p.is_file():
        raise FileNotFoundError(f"no song and no film called {what}")
    slug = "_".join(re.findall(r"[a-z0-9]+", (title or nice(p.stem)).lower())) or "film"; h = sha_file(p); k = 1
    while True:
        d = ROOT / "shows" / (slug if k == 1 else f"{slug}_{k}")
        if not d.exists() or (read(d / "production.json") or {}).get("song") == h:
            return d, p.resolve()
        k += 1                                # another film has this name: never touch it


class Stop(Exception):
    """The production pauses here on purpose. code 0: as asked; 2: there is more to do."""

    def __init__(self, text, code=0):
        super().__init__(text); self.code = code


class Production:
    def __init__(self, what, log=print, **options):
        b = read_brief(options.get("brief")); title = options.get("title") or (b or {}).get("title"); self.dir, song = folder_for(what, title); self.dir.mkdir(parents=True, exist_ok=True); self.log = log; self.file = self.dir / "production.json"; self.s = read(self.file) or dict(version=1, song=None, own=song is not None, options={}, stages={})
        if song:
            a = self.dir / "audio"; a.mkdir(exist_ok=True); o = a / f"original{song.suffix.lower()}"
            if not o.exists():
                shutil.copy2(song, o)
            self.s["song"], self.s["original"] = sha_file(song), f"audio/{o.name}"
        given = {k: v for k, v in options.items() if v is not None and k in OPTIONS and k != "brief"}
        if b is not None:
            given["brief"] = b
        if song and not self.s["options"].get("title"):
            given.setdefault("title", title or nice(song.stem))
        self.s["options"].update(given); self.o = {**OPTIONS, **self.s["options"]}; self.brief = dict(self.o["brief"] or {}); self.save()

    def save(self): write(self.file, self.s)

    # ---- running stages
    def stage(self, name, key, fn, files=()):
        """Runs a stage unless it is done with the same input. key: a value, or a function that is asked again afterwards (for stages that correct their own input)."""
        k = key() if callable(key) else key; q = self.s["stages"].get(name) or {}
        if q.get("state") == "done" and q.get("key") == k and all((self.dir / f).exists() for f in files):
            self.log(f"[{name}] done earlier"); return q.get("info") or {}
        self.log(f"[{name}] ..."); t = time.time(); old = q.get("info"); self.s["stages"][name] = dict(state="running", since=time.strftime("%Y-%m-%d %H:%M"), info=old); self.save()
        try:
            info = fn() or {}
        except BaseException as e:
            stop = isinstance(e, (Stop, KeyboardInterrupt, SystemExit)); self.s["stages"][name] = dict(state="paused" if stop else "failed", info=old, **({} if stop else dict(error=f"{type(e).__name__}: {e}", trace=traceback.format_exc()[-3000:]))); self.save(); raise
        self.s["stages"][name] = dict(state="done", key=key() if callable(key) else k, seconds=round(time.time() - t, 1), info=info); self.save(); return info

    def info(self, name): return (self.s["stages"].get(name) or {}).get("info") or {}

    def again(self, name):
        """Forgets that a stage was done, so that it runs once more."""
        if name not in STAGES:
            raise KeyError(f"no stage '{name}'. Stages: {', '.join(STAGES)}")
        q = self.s["stages"].get(name)
        if q:
            q["state"] = "asked again"; self.save()

    # ---- the departments
    @property
    def mix(self): return "audio/song.flac" if self.o["edit"] else self.s["original"]

    def song(self):
        if not self.o["edit"]:
            return dict(file=self.mix, done=["the song is used exactly as it is"])
        from .audio.edit import prepare
        r = prepare(self.dir / self.s["original"], self.dir / self.mix, self.o["seconds"] or self.brief.get("seconds"), fade=self.o["fade"], log=self.log); r["source"], r["file"] = self.s["original"], self.mix; return r

    def analysis(self):
        from .audio.analysis import analyse
        r = analyse(self.dir / self.mix); write(self.dir / "analysis.json", r); self.log(f"  {r['duration']:.1f} s, {r['bpm']:.1f} beats per minute, {len(r['sections'])} sections"); return dict(seconds=round(r["duration"], 2), bpm=r["bpm"], steady=r["steady"], sections=len(r["sections"]))

    def words(self):
        import numpy as np
        from .audio import lipsync, lyrics, voice
        from .audio.io import load, save
        A = read(self.dir / "analysis.json"); lang = self.o["language"] or self.brief.get("language") or "en"; text = self.o["lyrics"] or self.brief.get("lyrics"); given = self.o["words"]; mix = self.dir / self.mix; guide = self.dir / "audio" / "guide.flac"; x = load(mix, mono=False); v = voice.separate(x)[0]; save(guide, v)
        if given:
            L = [(w[0], float(w[1]), float(w[2])) if not isinstance(w, dict) else (w["word"], float(w["start"]), float(w["end"])) for w in given]; H = dict(words=L, meaning=L, language=lang, sure=1., placed=1.); how = "given"
        else:
            try:
                H = lyrics.listen(str(mix), text, lang, self.log); how = "lyrics placed on the voice" if text else "recognised"
            except Exception as e:           # no recogniser, or its model cannot be loaded: the film is still possible
                self.log(f"  words could not be recognised ({type(e).__name__}: {str(e)[:160]}); mouths follow the voice itself"); H = dict(words=[], meaning=[], language=lang, sure=0.); how = "none"
            if not text and H["sure"] < .25 and H["words"]:
                self.log("  what was heard is too uncertain to be used"); H.update(words=[], meaning=[]); how = "none"
        W = H["words"]; voc = [q for q in A.get("vocals", [])]; total = sum(b - a for a, b in voc) or 1.; hit = lambda a, b: any(p < b + .35 and q > a - .35 for _, p, q in W); share = sum(b - a for a, b in voc if hit(a, b)) / total; sounds = []
        if W and not text and not given and (share < .2 or PHANTOM.search(" ".join(w[0] for w in W[:40]).lower()) and len(W) < 40):       # a recogniser invents sentences when nobody sings words
            self.log(f"  the {len(W)} words that were heard do not fit to the voice and are not used"); H.update(words=[], meaning=[], sure=0.); W, how = [], "none"
        if W:
            try:
                sounds = [tuple(q[:3]) for q in lipsync.from_words(W, lang)]
            except Exception as e:
                self.log(f"  no pronunciation for language '{lang}' ({type(e).__name__}); mouths follow the voice itself")
        from_mix = not sounds or share < .35
        if from_mix or (H["sure"] < .6 and not text):          # passages nobody understood: open the mouth where somebody sings
            free = [q for q in lipsync.from_voice(v) if any(a - .1 <= q[1] <= b for a, b in voc) and (from_mix or not hit(q[1], q[2]))]; sounds = sorted(free if from_mix else sounds + free, key=lambda q: q[1])
        write(self.dir / "words.json", dict(how=how, language=lang, sure=H["sure"], words=W, meaning=H["meaning"], sounds=sounds, text=text)); self.log(f"  {len(W)} words ({how}), {len(sounds)} mouth sounds"); return dict(words=len(W), how=how, sure=H["sure"], placed=H.get("placed"), covered=round(float(np.clip(share, 0, 1)), 2), mouth="from the voice" if from_mix else "from the words", sounds=len(sounds))

    def _text(self): return " ".join(w[0] for w in (read(self.dir / "words.json") or {}).get("meaning", []))

    def characters(self):
        from .characters.invent import enroll, invent
        from .characters.library import CAST
        from .planning.treatment import theme_for
        A = read(self.dir / "analysis.json"); en = A["energy"]; theme = self.brief.get("theme") or theme_for(self._text(), self.o["title"], A["bpm"], sum(en) / len(en) / max(max(en), 1e-6))[0]; made, new = [], []; base = self.o["seed"] + int(sha(self.o["title"]), 16) % 9973
        for i, c in enumerate(self.brief.get("characters", [])):
            c = dict(c); n = c.get("name")
            if n and n.lower() in CAST:
                made.append(n.lower()); continue
            s = invent(base + i, theme, c.pop("who", None), c.pop("age", "child"), c.pop("name", None), c.pop("about", None), **c); made.append(enroll(s)); new.append(made[-1])
        n = self.o["new_characters"] if self.o["new_characters"] is not None else self.brief.get("new_characters"); n = n if n is not None else 0 if self.o["cast"] or self.brief.get("cast") or made else 1; mine = [c for c in self.info("characters").get("invented", []) if c in CAST][:n]
        while len(mine) < n:                  # nobody asked for: one new child per film keeps the films different
            s = invent(base + 50 + len(mine), theme); mine.append(enroll(s)); new.append(mine[-1]); self.log(f"  new character: {s['name']}. {s['about']}")
        return dict(theme=theme, invented=mine, newcomers=made + mine, new=new)

    def plan(self):
        from .planning.brief import missing, problems
        from .planning.director import plan, storyboard
        from .planning.hooks import review
        from .planning.show import Show
        from .planning.treatment import recent_shows
        A, W = read(self.dir / "analysis.json"), read(self.dir / "words.json"); b = {k: v for k, v in self.brief.items() if k not in ("characters", "lyrics", "seconds", "language", "new_characters")}; bad = problems(b)
        if bad:
            raise ValueError("the brief has mistakes: " + "; ".join(bad[:8]))
        words = [tuple(w) for w in (W["meaning"] if W["language"] != "en" and W["meaning"] else W["words"])]; lost = missing(b, words); lost and self.log(f"  never sung, so these scenes of the brief have no place: {'; '.join(lost)}"); cast = [c.lower() for c in (self.o["cast"] or b.get("cast") or [])] or None; seed = b.get("seed", self.o["seed"]); recent = recent_shows(skip=self.dir.name); best = None
        for k in range(4):                    # a few drafts; the one that keeps most rules of a good film wins
            d = plan(A, words, cast, self.o["title"], self.o["place"], seed + 11 * k, self.o["hook"], b.get("bars_per_shot"), audio=self.mix, sounds={"*": W["sounds"]} if W["sounds"] else {}, recent=recent, brief=b, newcomers=self.info("characters").get("newcomers", [])); s = Show(d, self.dir); P = s.problems(); R = [r for r in review(s) if not r[0]]; n = 5 * len(P) + len(R)
            if best is None or n < best[0]:
                best = (n, d, P, R)
            if not n:
                break
        _, d, P, R = best
        if P:
            raise RuntimeError("the plan has mistakes: " + "; ".join(P[:6]))
        d["audio"]["guide"] = "audio/guide.flac"; f = self.dir / "show.json"
        if f.exists():                        # never lose a version somebody may have edited
            old = self.dir / "earlier"; old.mkdir(exist_ok=True); shutil.copy2(f, old / f"show-{time.strftime('%Y%m%d-%H%M%S')}.json")
        s = Show(d, self.dir); s.save(f); (self.dir / "STORYBOARD.md").write_text(storyboard(s)); D = d["direction"]; self.log(f"  {len(s.shots)} shots; {D['theme']}; {', '.join(D['cast'])}; {D['home']}" + (f" and {', '.join(D['away'])}" if D["away"] else "")); self.log(f"  story: {D['story']['about']}")
        return dict(shots=len(s.shots), theme=D["theme"], cast=D["cast"], places=[D["home"], *D["away"]], story=D["story"]["about"], rules_missed=[f"{r}: {t}" for _, r, t in R])

    def show(self):
        from .planning.show import Show
        return Show.load(self.dir / "show.json")

    def check(self):
        from .planning.repair import mend
        s = self.show(); P = s.problems()
        if P:
            raise RuntimeError("show.json has mistakes: " + "; ".join(P[:8]))
        fix = self.o["repair"] if self.o["repair"] is not None else self.s["own"]; f = self.dir / "show.json"; self.log("  building every shot without rendering; this takes some seconds per shot" + ("" if fix else ". Only checking: this film was made by hand (--repair corrects it)")); r = mend(s, self.dir, log=lambda t: self.log("  " + t), save=lambda q: q.save(f), change=fix); bad = [q for q in r["open"] if q["check"] == "can be built"]
        if bad:
            raise RuntimeError(f"{len(bad)} shot(s) cannot be built, so rendering would fail: " + "; ".join(f"{q['shot']}: {q['detail']}" for q in bad[:3]))
        self.log(f"  {r['clean']} of {r['checked']} shots clean, {len(r['repaired'])} corrected, {len(r['open'])} finding(s) open"); return r

    def sound(self):
        from .qc.report import sound_report
        F = [f.dict() for f in sound_report(self.show()) if not f.ok]; [self.log(f"  {f['check']}: {f['detail']}") for f in F]; return dict(open=F)

    def pictures(self, workers=0, threads=0):
        import argparse
        from .cli import storyboard
        d = output_dir(self.show().slug) / "storyboard"; storyboard(argparse.Namespace(show=str(self.dir / "show.json"), out=str(d), no_pictures=not self.o["pictures"], workers=workers, threads=threads, seconds_per_frame=None)); return dict(folder=str(d.resolve()))

    def job(self, part=None):
        from .render.engine import Job, share
        s = self.show(); return Job(s, self.o["preset"], shots=share(s, *part) if part else None)

    def render(self, part=None, keep=None, workers=0, threads=0, device="auto", time_limit=None):
        from .render.engine import forecast, render
        from .render.reels import pack, unpack
        j = self.job(part); keep and unpack(j, keep, self.log); f = forecast(j); end = time.time() + time_limit if time_limit else None; idle = 0; self.log(f"  {f['frames_left']} frames to do, {f['seconds_per_frame']} s per frame ({f['how']}): about {f['hours']:.1f} hours" + (f", part {part[0]} of {part[1]}" if part else ""))
        while True:
            left = end - time.time() if end else None
            if left is not None and left <= 0:
                raise Stop("the time limit is reached", 2)
            had = j.status()["done"]; S = render(self.dir / "show.json", self.o["preset"], workers, threads, device, j.ids if part else None, time_limit=min(x for x in (left, SLICE if keep else None) if x) if left or keep else None, log=lambda t, **k: self.log("  " + str(t))); keep and pack(j, keep, log=lambda t: self.log("  " + t))
            if S["complete"]:
                break
            idle = idle + 1 if S["done"] == had else 0
            if idle >= 2 or any(q["failed"] for q in S["shots"]) and S["done"] == had:
                E = [f"shot {q['shot']}: {q.get('error') or 'frames ' + str(q['failed'][:5])}" for q in S["shots"] if q["done"] < q["frames"]]; raise RuntimeError("some frames cannot be rendered. " + "; ".join(E[:5]) + f". Details: {j.dir / 'logs'}")
        whole = self.job(); w = whole.status()
        if not w["complete"]:                 # other computers do the rest
            raise Stop(f"this part is finished. The whole film has {w['done']} of {w['frames']} frames here; collect the reels of the other parts in one folder and run again with --keep <folder>", 2)
        return dict(frames=w["frames"], seconds_per_frame=(S.get("last_run") or {}).get("wall_seconds_per_frame"), folder=str(whole.dir.resolve()))

    def inspect(self, **how):
        """Looks at every frame. Damaged ones are rendered once more; what stays is for a person."""
        from .qc import report
        from .render.engine import render
        tried = self.s.setdefault("redone", {}); j = self.job()
        for _ in range(3):
            F, sheet = report.frame_report(j, log=lambda *a, **k: None); r = report.write(F, j.dir, self.o["title"] or j.show.d.get("title", ""), sheet, "frames"); todo = {s: [i for i in L if f"{s}_{j.keys[s]}:{i}" not in tried] for s, L in r["redo"].items()}; todo = {s: L for s, L in todo.items() if L}; self.log(f"  {r['passed']} checks passed, {r['failed']} failed, {r['review']} to look at")
            if not todo:
                break
            for s, L in todo.items():
                j.redo(s, L); tried.update({f"{s}_{j.keys[s]}:{i}": time.strftime("%Y-%m-%d %H:%M") for i in L})
            self.save(); self.log(f"  rendering {sum(map(len, todo.values()))} frame(s) again"); render(self.dir / "show.json", self.o["preset"], how.get("workers", 0), how.get("threads", 0), how.get("device", "auto"), log=lambda *a, **k: None)
        return dict(passed=r["passed"], open=[dict(shot=f.shot, check=f.check, detail=f.detail, level=f.level) for f in F if not f.ok], sheet=str(sheet) if sheet else None)

    def export(self, keep=None):
        from .export.deliver import deliver
        s = self.show(); j = self.job(); fm = self.o["formats"]; r = deliver(j, fm.split(",") if isinstance(fm, str) else fm, thumb=cover(s), thumb_text=self.o["title"] or s.d.get("title"), log=lambda t: self.log("  " + str(t))); d = (j.dir.parent / "delivery").resolve(); (d / "youtube.txt").write_text(upload_text(s, read(self.dir / "words.json"))); bad = [f"{f['file']}: " + "; ".join(f"{c['check']} ({c['detail']})" for c in f["checks"] if not c["ok"]) for f in r["files"] if not f["ok"]]
        if bad:
            raise RuntimeError("a delivery file did not pass its checks: " + " | ".join(bad))
        return dict(folder=str(d), files=[str(d / f["file"]) for f in r["files"]], thumbnail=(r.get("thumbnail") or {}).get("file"))

    def open(self):
        """Everything that is not perfect yet, in plain words."""
        L = [f"rule missed: {t}" for t in self.info("plan").get("rules_missed", [])]; L += [f"shot {q['shot']}: {q['check']}: {q['detail']}" + (" (please look)" if q["level"] == "review" else "") for q in self.info("check").get("open", [])]; L += [f"sound: {q['check']}: {q['detail']}" for q in self.info("sound").get("open", [])]; return L + [f"frames, shot {q['shot'] or 'all'}: {q['check']}: {q['detail']}" + (" (please look)" if q["level"] == "review" else "") for q in self.info("inspect").get("open", [])]

    def report(self):
        s = self.show(); i = self.info; L = [f"# {self.o['title'] or s.d.get('title')}: production report", "", f"{len(s.shots)} shots, {s.total / s.fps:.1f} s.", ""]; st = (s.d.get("direction") or {}).get("story") or {}; L += [f"**Story.** {st['about']}", ""] if st.get("about") else []; L += ["| Stage | State | Time | Result |", "|---|---|---|---|"]
        said = dict(song=lambda q: "; ".join(q.get("done", [])), analysis=lambda q: f"{q.get('bpm')} beats per minute, {q.get('sections')} sections", words=lambda q: f"{q.get('words')} words ({q.get('how')}, certainty {q.get('sure')}), mouths {q.get('mouth')}", characters=lambda q: "new: " + (", ".join(q.get("newcomers", [])) or "nobody"), plan=lambda q: f"{q.get('shots')} shots, {q.get('theme')}, {', '.join(q.get('cast', []))}", check=lambda q: f"{q.get('clean')} of {q.get('checked')} clean, {len(q.get('repaired', []))} corrected, {len(q.get('open', []))} open", sound=lambda q: f"{len(q.get('open', []))} finding(s)", pictures=lambda q: q.get("folder"), render=lambda q: f"{q.get('frames')} frames", inspect=lambda q: f"{q.get('passed')} checks passed, {len(q.get('open', []))} open", export=lambda q: ", ".join(Path(f).name for f in q.get("files", [])))
        for n in STAGES[:-1]:
            q = self.s["stages"].get(n)
            if q:
                L.append(f"| {n} | {q['state']} | {q.get('seconds', 0) / 60:.1f} min | " + (str(said[n](q.get("info") or {})) if q["state"] == "done" else q.get("error", "")).replace("|", "/") + " |")
        P = self.open(); todo = [n for n in STAGES[:-1] if self.s["stages"].get(n, {}).get("state") != "done"]; P += [f"not done yet: {', '.join(todo)}"] if todo else []; L += ["", "## Still open", ""] + ([f"- {p}" for p in P] or ["Nothing that the automatic checks can see. They do not judge beauty: watch the film."]) + [""]; R = i("check").get("repaired", []); L += ["## Corrected before rendering", ""] + [f"- shot {q['shot']}: {', '.join(q['found'])}: {', '.join(q['done'])}" for q in R] + [""] if R else []; (self.dir / "PRODUCTION.md").write_text("\n".join(L)); return dict(open=len(P))

    # ---- all together
    def run(self, until=None, part=None, keep=None, workers=0, threads=0, device="auto", time_limit=None):
        """Runs what is missing, up to the stage `until`. Returns 0 (finished or stopped as asked) or 2 (more to do)."""
        if until and until not in STAGES:
            raise KeyError(f"no stage '{until}'. Stages: {', '.join(STAGES)}")
        o = self.o; how = dict(workers=workers, threads=threads, device=device); shots = lambda: sha(read(self.dir / "show.json")); eng = lambda: _engine(); steps = []
        if self.s["own"]:
            b = self.brief; steps = [("song", sha(self.s["song"], o["edit"], o["seconds"] or b.get("seconds"), o["fade"]), self.song, (self.mix,)), ("analysis", lambda: sha(self.info("song")), self.analysis, ("analysis.json",)), ("words", lambda: sha(self.info("song"), o["language"] or b.get("language"), o["lyrics"] or b.get("lyrics"), o["words"]), self.words, ("words.json", "audio/guide.flac")),
                     ("characters", lambda: sha(b.get("characters"), o["new_characters"], b.get("new_characters"), o["cast"], b.get("cast")), self.characters, ()), ("plan", lambda: sha(self.info("analysis"), self.info("words"), self.info("characters").get("newcomers"), {k: v for k, v in b.items()}, o["title"], o["seed"], o["cast"], o["place"], o["hook"]), self.plan, ("show.json",))]
        steps += [("check", lambda: sha(shots(), eng(), o["repair"]), self.check, ()), ("sound", lambda: sha(self.info("song"), (read(self.dir / "show.json") or {}).get("audio", {}).get("mix")), self.sound, ()), ("pictures", lambda: sha(shots(), eng(), o["pictures"]), lambda: self.pictures(workers, threads), ()), ("render", lambda: sha(shots(), eng(), o["preset"], self._there()), lambda: self.render(part, keep, workers, threads, device, time_limit), ()), ("inspect", lambda: sha(shots(), eng(), o["preset"]), lambda: self.inspect(**how), ()),
                  ("export", lambda: sha(shots(), eng(), o["preset"], o["formats"], o["title"], self.info("inspect")), self.export, ()), ("report", lambda: time.time(), self.report, ())]
        try:
            for name, key, fn, files in steps:
                self.stage(name, key, fn, files)
                if name == until:
                    if name != "report":
                        self.report()
                    raise Stop(f"stopped after '{name}', as asked")
        except Stop as e:
            self.log(f"{e}. Continue with: python -m studio produce {self.dir.name}"); return e.code
        self.log(f"Finished: {', '.join(self.info('export').get('files', []))}"); P = self.open(); self.log(f"{len(P)} open point(s), see {self.dir / 'PRODUCTION.md'}" if P else f"No open points. Report: {self.dir / 'PRODUCTION.md'}"); return 0

    def _there(self):
        """Are all frames in the output folder? A done render whose pictures are gone has to run again."""
        try:
            s = self.job().status(); return s["complete"]
        except Exception:
            return False


def _engine():
    from .planning.show import engine_key
    return engine_key()


def read_brief(b):
    from .planning.brief import problems, read as go
    if b is None:
        return None
    d = go(b); bad = problems(d)
    if bad:
        raise ValueError("the brief has mistakes:\n  " + "\n  ".join(bad))
    return d


def cover(show):
    """Film frame for the cover picture: two or three happy faces, not too far away, in the liveliest part."""
    best = (-9, 0)
    for i, s in enumerate(show.shots):
        a, n = show.frames(s); L = s.get("cast", []); z = s.get("camera", {}).get("size", "full"); joy = any(q["emotion"] in ("joy", "happy", "love", "proud") for c in L for q in c.get("feel", [])); late = "faces_from" in s; p = dict(medium_close=2.2, medium=2.6, cowboy=2.4, full=1.6).get(z, 0) + (0, 1., 2., 1.8, 1.2)[min(len(L), 4)] + .7 * joy + .6 * bool(s.get("fx")) + .5 * (.3 < i / max(len(show.shots), 1) < .95) - 2 * late - 1.5 * (s.get("light") in ("night", "dream")); best = max(best, (p, a + int(n * .55)))
    return best[1]


def upload_text(show, words=None):
    """Title, description with chapters and lyrics, and the settings to choose, ready to paste at the upload."""
    t = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"; D = show.d.get("direction") or {}; T = show.d.get("title", show.slug); L = [f"TITLE\n{T}", "", "DESCRIPTION", (D.get("story") or {}).get("about") or f"{T}: a song to sing and dance to.", ""]; marks, last, place = [], -99., None
    for s in show.shots:
        x = float(show.clock.time(s["start"]))
        if s.get("set") != place and x - last >= 10:
            marks.append((0. if not marks else max(x, 0.), str(s.get("set", "stage")).replace("_", " ").capitalize())); last, place = max(x, 0.), s.get("set")
    L += ["CHAPTERS"] + [f"{t(a)} {n}" for a, n in marks] + [""] if len(marks) >= 3 else []; W = (words or {}).get("text") or " ".join(w[0] for w in (words or {}).get("words", [])); L += ["LYRICS (check them before publishing)", W.strip(), ""] if W else []
    return "\n".join(L + ["SETTINGS", "Audience: yes, it is made for kids.", "Altered or synthetic content: answer YouTube's question for this film yourself; it is a cartoon made with 3D animation.", "Before publishing: make sure that you own the song or have a licence for it."]) + "\n"
