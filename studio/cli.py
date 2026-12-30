"""The one command line of the studio: python -m studio <command>. Run without a command for the list."""
import argparse
import json
import sys
import time
import warnings
from pathlib import Path
from .core.config import load

warnings.filterwarnings("ignore")


def find_show(p):
    """Accepts a show file, a show folder, or a name inside shows/."""
    from .core.config import ROOT
    p = Path(p)
    for q in (p, p / "show.json", ROOT / "shows" / str(p) / "show.json"):
        if q.is_file():
            return q
    raise SystemExit(f"No show file at {p}. Create one with: python -m studio plan <song> or python -m studio make <folder>")


def job(a, **k):
    from .render.engine import Job
    return Job(find_show(a.show), a.preset, shots=a.shots.split(",") if getattr(a, "shots", None) else None, frames=getattr(a, "frames", None), **over(a), **k)


def over(a): return json.loads(a.set) if getattr(a, "set", None) else {}


# ---- commands
def doctor(a):
    """Check this computer: programs, packages, voices, graphics card."""
    import importlib
    import os
    import shutil
    ok = True
    for n, need in (("bpy", 1), ("numpy", 1), ("scipy", 1), ("PIL", 1), ("skimage", 1), ("soundfile", 1), ("pyloudnorm", 1), ("pyworld", 0), ("onnxruntime", 0), ("phonemizer", 0), ("espeakng_loader", 0), ("faster_whisper", 0)):
        try:
            m = importlib.import_module(n); print(f"  ok       {n} {getattr(m, '__version__', '') if n != 'bpy' else m.app.version_string}")
        except Exception as e:
            ok &= not need; print(f"  {'MISSING ' if need else 'optional'} {n}: {type(e).__name__}: {e}")
    for n in ("ffmpeg", "ffprobe"):
        ok &= bool(shutil.which(n)); print(f"  {'ok      ' if shutil.which(n) else 'MISSING '} {n} {shutil.which(n) or ''}")
    from .audio import speech
    print(f"  {'ok      ' if speech.ready() else 'optional'} singing voices" + ("" if speech.ready() else " (get them with: python -m studio voices)"))
    from .render.settings import devices
    d = devices(); print("  graphics cards: " + ("; ".join(f"{k}: {', '.join(v)}" for k, v in d) if d else "none, frames render on the processor") + f"  ({os.cpu_count()} processor cores)"); print("Ready." if ok else "Something required is missing, see docs/INSTALLATION.md."); return 0 if ok else 1


def voices(a):
    """Download the free singing and speaking voices (about 330 MB)."""
    from .audio import speech
    print(speech.download()); return 0


def catalog(a):
    """List everything the studio can use: characters, clips, places, lights, cameras, hooks, props."""
    from .core.catalog import build, markdown
    d = build()
    if a.save:
        Path(a.save).write_text("# Everything the studio can use\n\nWritten by `python -m studio list --save docs/ASSETS.md`. Do not edit by hand.\n\n" + markdown(d)); print(f"saved {a.save}"); return 0
    print(json.dumps(d, indent=1) if a.json else markdown(d, a.what)); return 0


def produce(a):
    """THE WHOLE FILM: song in, checked video files out. Run it again to continue after any stop."""
    from .produce import Production
    k = {n: getattr(a, n) for n in ("title", "seconds", "language", "place", "hook", "seed", "brief", "new_characters", "preset", "formats")}; k.update(cast=a.cast.split(",") if a.cast else None, lyrics=Path(a.lyrics).read_text() if a.lyrics else None, words=json.loads(Path(a.words).read_text()) if a.words else None, edit=False if a.keep_song else None, repair=a.repair or None, pictures=False if a.no_pictures else None, fade=a.fade or None)
    if isinstance(k["words"], dict):
        k["words"] = k["words"]["words"]
    p = Production(a.song, lambda t: print(t, flush=True), **k); [p.again(s) for s in (a.again.split(",") if a.again else [])]; return p.run(a.until, tuple(int(x) for x in a.part.split("/")) if a.part else None, a.keep, a.workers, a.threads, a.device, a.time_limit)


def invent_cmd(a):
    """Invent a new original character and add it to library/characters."""
    from .characters.invent import enroll, invent
    s = invent(a.seed, a.theme, a.who, a.age, a.name); print(json.dumps(s, indent=1))
    if a.save:
        n = enroll(s); print(f"saved library/characters/{n}.json. Look at it: python -m studio preview {n} --out {n}.png")
    return 0


def reels(a):
    """Store the finished frames of every shot as one small file each, or bring them back with --restore."""
    from .render.reels import pack, unpack
    j = job(a); n = unpack(j, a.keep) if a.restore else len(pack(j, a.keep, a.lossless)); print(f"{n} frame(s) restored" if a.restore else f"{n} reel(s) written"); return 0


def make(a):
    """Build a production that has its own make.py (song, sounds and shot list)."""
    import importlib
    from .core.config import ROOT
    p = Path(a.folder).resolve(); p = p if p.exists() else ROOT / "shows" / a.folder; sys.path.insert(0, str(p.parent.parent)); importlib.import_module(f"{p.parent.name}.{p.name}.make").main(); return 0


def new(a):
    """Start a new production folder."""
    from .planning.scaffold import new_show
    print(new_show(a.name, a.song)); return 0


def analyse(a):
    """Tempo, beats, bars, sections, energy and (optional) sung words of a song."""
    from .audio.analysis import analyse as go
    r = go(a.song); out = file_in(a.out or Path(a.song).with_suffix(".analysis.json"), "analysis.json"); W = None
    if a.words or a.lyrics:
        from .audio import lyrics
        heard = lyrics.hear(a.song); W = lyrics.align(Path(a.lyrics).read_text(), heard) if a.lyrics else heard; r["words"] = W
    out.write_text(json.dumps(r, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))); print(f"{r['duration']:.1f} s, {r['bpm']:.2f} beats per minute ({'steady' if r['steady'] else 'drifting'}), first beat {r['first_beat']:.3f} s, {len(r['sections'])} sections" + (f", {len(W)} words" if W else "") + f"\nsaved {out}"); return 0


def file_in(path, name):
    """A file to write: the path itself, or `name` in it if a folder was given. The folder is made if it is missing."""
    p = Path(path); p = p / name if p.is_dir() or not p.suffix else p; p.parent.mkdir(parents=True, exist_ok=True); return p


def beside(song, folder):
    """How a show names its song: relative to its folder when both move together (same folder or same project), so that the film still finds it on another computer."""
    import os
    from .core.config import ROOT
    p, d = Path(song).resolve(), Path(folder).resolve(); return Path(os.path.relpath(p, d)).as_posix() if d in p.parents or ROOT.resolve() in p.parents and ROOT.resolve() in d.parents else str(p)


def plan(a):
    """Write a complete, editable shot list for a song."""
    from .audio.analysis import analyse as go
    from .audio.lipsync import from_words
    from .planning.director import plan as direct
    from .planning.show import Show
    song = json.loads(Path(a.analysis).read_text()) if a.analysis else go(a.song); W = song.get("words")
    if not W and (a.lyrics or a.words):
        from .audio import lyrics
        heard = lyrics.hear(a.song); W = lyrics.align(Path(a.lyrics).read_text(), heard) if a.lyrics else heard
    W = [tuple(w[:3]) if not isinstance(w, dict) else (w["word"], w["start"], w["end"]) for w in W or []]; out = file_in(a.out or Path(a.song).with_name("show.json"), "show.json"); d = direct(song, W, a.cast.split(",") if a.cast else None, a.title or Path(a.song).stem, a.place, a.seed, a.hook, audio=beside(a.song, out.parent), sounds={"*": from_words(W)} if W else {}); Show(d, out.parent).save(out); s = Show.load(out); print(f"{len(s.shots)} shots, {s.total / s.fps:.1f} s -> {out}"); return check_show(argparse.Namespace(show=str(out)))


def check_show(a):
    """Check a show file for mistakes and review its hook and pace."""
    from .planning.hooks import review
    from .planning.show import Show
    s = Show.load(find_show(a.show)); P = s.problems(); print("\n".join("  PROBLEM  " + p for p in P) or "  No mistakes in the show file.")
    for ok, r, d in review(s):
        print(f"  {'ok      ' if ok else 'improve '} {r}: {d}")
    return 1 if P else 0


def storyboard(a):
    """One picture per shot plus a readable shot table and schedule."""
    from .planning.director import storyboard as board
    from .planning.show import Show
    from .qc.images import contact_sheet
    from .render.engine import Job, render
    p = find_show(a.show); s = Show.load(p); d = Path(a.out or p.parent / "storyboard"); d.mkdir(parents=True, exist_ok=True); sheet = None
    if not a.no_pictures:
        render(p, "preview", a.workers, frames="mid", threads=a.threads); j = Job(p, "preview", frames="mid"); sheet = contact_sheet([(f"{q['id']} {q.get('lyric', '')[:34]}", j.folder(q["id"]) / f"f_{j.wanted(q['id'])[0]:05d}.png") for q in s.shots if j.done(q["id"])], d / "storyboard.png", 3, 480)
    (d / "STORYBOARD.md").write_text(board(s, sheet.name if sheet else None, a.seconds_per_frame)); print(f"saved {d / 'STORYBOARD.md'}"); return 0


def render_cmd(a):
    """Render everything that is missing. Stop with Ctrl+C any time; run again to continue."""
    from .render.engine import render
    L = a.shots.split(",") if a.shots else None
    if a.part:
        from .planning.show import Show
        from .render.engine import share
        L = [i for i in share(Show.load(find_show(a.show)), *(int(x) for x in a.part.split("/"))) if not L or i in L]
    s = render(find_show(a.show), a.preset, a.workers, a.threads, a.device, L, a.frames, time_limit=a.time_limit, **over(a)); return 0 if s["complete"] else 2


def status(a):
    """What is finished, how long frames take and what is left."""
    from .render.engine import forecast
    j = job(a); s = j.manifest(); f = forecast(j); print(f"{s['show']}: {s['done']}/{s['frames']} frames at {s['size'][0]}x{s['size'][1]} ({s['preset']})")
    for q in s["shots"]:
        print(f"  {q['shot']}  {q['done']:4d}/{q['frames']:<4d}" + (f"  {q['seconds']} s per frame" if q["seconds"] else "") + (f"  FAILED {q['failed']}" if q["failed"] else "") + (f"  {q['error']}" if q.get("error") else ""))
    print(f"about {f['hours']} h left at {f['seconds_per_frame']} s per frame ({f['how']})" if f["frames_left"] else "all frames are finished"); return 0


def qc(a):
    """Quality control: --scene before rendering, --frames after, --sound for the mix. Default: everything that exists."""
    from .qc import report
    j = job(a); every = not (a.scene or a.frames_only or a.sound); F, sheet = [], None
    if a.sound or every:
        F += report.sound_report(j.show)
    if a.scene or every:
        F += report.scene_report(j.show, a.shots.split(",") if a.shots else None, a.step)
    if a.frames_only or every:
        L, sheet = report.frame_report(j); F += L
    r = report.write(F, j.dir, j.show.d.get("title", ""), sheet); print(f"{r['passed']} passed, {r['failed']} failed, {r['review']} to look at -> {j.dir / 'qc.md'}")
    for f in F:
        if not f.ok:
            print(f"  {f.level:6s} shot {f.shot or 'all'}: {f.check}: {f.detail}")
    if a.redo and r["redo"]:
        for s, L in r["redo"].items():
            print(f"  shot {s}: {j.redo(s, L)} frame(s) put aside for a new render")
    return 0 if not r["failed"] else 1


def redo(a):
    """Put frames of one shot aside so they render again."""
    j = job(argparse.Namespace(**{**vars(a), "frames": None})); print(f"{j.redo(a.shot, a.frames)} frame(s) of shot {a.shot} will render again"); return 0


def export(a):
    """Make delivery files and check them."""
    from .export.deliver import deliver
    r = deliver(job(a), a.formats.split(","), a.out, a.fps, a.thumb, a.thumb_text, a.audio.split(",") if a.audio else ()); return 0 if r["ok"] else 1


def validate(a):
    """Check any finished video file."""
    from .export.deliver import validate as go
    L = go(a.file, a.seconds, a.fps); [print(f"  {'ok      ' if o else 'PROBLEM '} {n}: {d}") for o, n, d in L]; return 0 if all(x[0] for x in L) else 1


def preview(a):
    """Picture of one character with any expression or pose, e.g. preview mimi --dials smile=1,open=.5 --size close"""
    from .animation import clips
    from .animation.performance import Clock, Performance
    from .animation.pose import DIALS
    from .characters.library import kind
    from .render.scene import Scene
    from .render.settings import setup
    s = Scene(a.place, a.light, 1 / 30, t0=0., clock=Clock()); setup(a.preset, 1280, 1280 if a.square else 720, scale=1., threads=a.threads); D = {k: float(v) for k, v in (q.split("=") for q in a.dials.split(","))} if a.dials else {}; bad = set(D) - set(DIALS)
    if bad:
        raise SystemExit(f"unknown dial(s) {', '.join(sorted(bad))}. Known: {', '.join(DIALS)}")
    if kind(a.who) == "animal":
        s.animal(a.who, a.who, dict(play=[dict(clip=a.clip or "idle", start=-a.beat - 100 * 0)], facing=a.turn))
    else:
        p = Performance(a.who, s.clock, 30, 3).play(a.clip or "idle", -a.beat); p._blink = lambda t: 0.
        p.dials(-99, 99, **D) if D else None; p.feel(a.emotion, -99, 99) if a.emotion else None; s.cast(a.who, p, (0, 0), a.turn)
    s.shoot(size=a.size, yaw=a.yaw); s.lit(); t = s.render(0, Path(a.out).resolve()); print(f"saved {a.out} ({t:.0f} s)"); return 0


def bench(a):
    """Measure seconds per frame at several qualities on this computer."""
    from .render.engine import benchmark
    from .planning.show import Show
    s = Show.load(find_show(a.show)); R = benchmark(s, a.shot or s.shots[0]["id"], a.presets.split(","), a.threads, a.device)
    for r in R:
        print(f"  {r['preset']:8s} {r['width']}x{r['height']} {r['spp']:3d} samples on {r['device']}: {r['next']:.1f} s per frame ({r['build']:.0f} s to build the shot); whole show {r['next'] * s.total / 3600:.1f} h")
    return 0


def backup(a):
    """Verified zip of a project folder (rendered output is left out)."""
    from .core.config import ROOT
    from .export.deliver import backup as go
    p, n, mb = go(a.folder or ROOT, a.to or Path(a.folder or ROOT).resolve().parent / f"{Path(a.folder or ROOT).resolve().name}-{time.strftime('%Y%m%d-%H%M')}.zip"); print(f"{n} files, {mb} MB, every file read back and compared -> {p}"); return 0


def clean(a):
    """List rendered folders of older shot versions; --delete removes exactly those listed."""
    import shutil
    L = job(a).old()
    for p, mb in L:
        print(f"  {mb:8.1f} MB  {p.name}" + ("  deleted" if a.delete else "")); shutil.rmtree(p) if a.delete else None
    print(f"{sum(m for _, m in L):.0f} MB in {len(L)} old folder(s)" + ("" if a.delete or not L else ". Run again with --delete to remove them.")); return 0


def parser():
    P = argparse.ArgumentParser(prog="python -m studio", description=__doc__); S = P.add_subparsers(dest="cmd", metavar="<command>")
    def c(name, fn, *args, show=False):
        p = S.add_parser(name, help=(fn.__doc__ or "").strip().splitlines()[0], description=fn.__doc__); p.set_defaults(fn=fn)
        if show:
            p.add_argument("show", help="show file, folder, or name in shows/"); p.add_argument("--preset", default=load()["render"]["preset"], help="preview, draft, final, premium"); p.add_argument("--shots", help="e.g. 010,030"); p.add_argument("--set", help='change render settings, e.g. \'{"spp": 16}\'')
        for q in args:
            p.add_argument(*q[0], **q[1])
        return p
    A = lambda *n, **k: (n, k); T = A("--threads", type=int, default=0); W = A("--workers", type=int, default=0); D = A("--device", default="auto", help="auto, cpu, optix, cuda, hip, metal, oneapi"); F = A("--frames", help="all, mid, every:10, 5:20, 3,7")
    c("produce", produce, A("song", help="a song file, or the name of a production to continue"), A("--title"), A("--brief", help="JSON file with wishes for cast, places, story and single scenes, see docs/PRODUCTION_GUIDE.md"), A("--lyrics", help="text file with the real words"), A("--words", help="JSON file with the words and their times: [[word, start, end], ...]"), A("--language", help="language of the singing, e.g. en, es, hi, ur, de"), A("--cast", help="names with commas; left out, the creative direction chooses"), A("--new-characters", type=int, help="how many new children to invent (one, if nobody is named)"), A("--place"), A("--hook"), A("--seconds", type=float, help="shorten or lengthen the song to about this length"), A("--keep-song", action="store_true", help="do not touch the song at all"), A("--fade", action="store_true", help="fade the ending out"), A("--seed", type=int), A("--preset", help="draft, final, premium"), A("--formats", help="e.g. youtube_1080p,vertical_1080p"),
      A("--until", help="stop after this stage: song, analysis, words, characters, plan, check, sound, pictures, render, inspect, export"), A("--again", help="repeat these stages although they are done"), A("--repair", action="store_true", help="correct faults also in a film that was planned by hand"), A("--no-pictures", action="store_true", help="skip the small pictures before the render"), A("--part", help="render only part k of n, e.g. 2/4, for several computers"), A("--keep", help="folder in which finished shots are stored safely, and from which they are restored"), A("--time-limit", type=float, help="pause the render after this many seconds"), W, T, D)
    c("invent", invent_cmd, A("--who", help="girl, boy, woman, man"), A("--age", default="child", help="child or toddler"), A("--name"), A("--theme"), A("--seed", type=int, default=0), A("--save", action="store_true")); c("reels", reels, A("--keep", help="folder for the reels"), A("--restore", action="store_true"), A("--lossless", action="store_true"), F, show=True)
    c("doctor", doctor); c("voices", voices); c("list", catalog, A("what", nargs="?", default="all"), A("--json", action="store_true"), A("--save", help="write the whole list to a file")); c("new", new, A("name"), A("--song")); c("make", make, A("folder")); c("analyse", analyse, A("song"), A("--words", action="store_true", help="recognise the sung words"), A("--lyrics", help="text file with the real words"), A("--out"))
    c("plan", plan, A("song"), A("--title"), A("--cast", help="names with commas; left out, the creative direction chooses"), A("--place"), A("--hook"), A("--lyrics"), A("--words", action="store_true"), A("--analysis"), A("--seed", type=int, default=0), A("--out")); c("check", check_show, A("show")); c("storyboard", storyboard, A("show"), A("--no-pictures", action="store_true"), A("--seconds-per-frame", type=float), A("--out"), W, T); c("render", render_cmd, W, T, D, F, A("--time-limit", type=float, help="stop starting new frames after this many seconds"), A("--part", help="only part k of n, e.g. 2/4"), show=True); c("status", status, F, show=True)
    c("qc", qc, A("--scene", action="store_true"), A("--frames-only", action="store_true"), A("--sound", action="store_true"), A("--step", type=int, default=1), A("--redo", action="store_true", help="put defective frames aside for a new render"), F, show=True); c("redo", redo, A("shot"), F, show=True); c("export", export, A("--formats", default="youtube_1080p"), A("--out"), A("--fps", type=float), A("--thumb", type=int, help="film frame for the cover picture"), A("--thumb-text"), A("--audio", help="wav,mp3,m4a,flac"), show=True); c("validate", validate, A("file"), A("--seconds", type=float), A("--fps", type=float))
    c("preview", preview, A("who"), A("--out", default="preview.png"), A("--clip"), A("--beat", type=float, default=.35), A("--dials"), A("--emotion"), A("--size", default="full"), A("--yaw", type=float, default=0.), A("--turn", type=float, default=0.), A("--place", default="stage"), A("--light"), A("--preset", default="draft"), A("--square", action="store_true"), T); c("bench", bench, A("show"), A("--shot"), A("--presets", default="draft,final"), T, D); c("backup", backup, A("folder", nargs="?"), A("--to")); c("clean", clean, A("--delete", action="store_true"), F, show=True); return P


def main(argv=None):
    P = parser(); a = P.parse_args(argv)
    if not a.cmd:
        P.print_help(); return 0
    try:
        return a.fn(a) or 0
    except (KeyError, ValueError, FileNotFoundError, RuntimeError) as e:
        print(f"{type(e).__name__}: {e.args[0] if isinstance(e, KeyError) and e.args else e}", file=sys.stderr); return 1
