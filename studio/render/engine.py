"""Render engine. Work is shared out through the output folder itself, so any number of processes, or several computers
that see the same folder, can render one show together, stop at any time and carry on later.

    output/<show>/<preset>/<shot>_<key>/f_00000.png    one file per finished frame (written elsewhere, checked, then moved in)
                                        lock_00000     somebody is rendering this frame right now
                                        try_00000      how often this frame has been attempted
                                        times.jsonl    seconds per frame, for reports and forecasts

The key changes when anything that affects the picture changes, so an edited shot renders again and all others are kept.
Nothing is ever deleted here: replaced frames move to a folder called 'replaced'."""
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from ..core.config import ROOT, load, output_dir

HOST = socket.gethostname(); STALE = 3600; TRIES = 3


def good_png(p, size=None):
    """Complete PNG file of the expected size (header and end marker are checked, which catches cut-off files)."""
    try:
        with open(p, "rb") as f:
            h = f.read(33); f.seek(-12, 2); e = f.read()
    except (OSError, ValueError):
        return False
    return h[:8] == b"\x89PNG\r\n\x1a\n" and e[4:8] == b"IEND" and (size is None or (int.from_bytes(h[16:20], "big"), int.from_bytes(h[20:24], "big")) == tuple(size))


def pick(spec, n):
    """Frames of a shot of n frames: None (all), 'mid', 'first', 'last', 'every:10', '5:20', '3,7,9' or a list."""
    if spec is None or spec == "all":
        return list(range(n))
    if not isinstance(spec, str):
        return [i for i in spec if 0 <= i < n]
    if spec in ("mid", "first", "last"):
        return [dict(mid=n // 2, first=0, last=n - 1)[spec]]
    if spec.startswith("every:"):
        return list(range(0, n, int(spec[6:])))
    out = []
    for q in spec.split(","):
        a = [int(x) if x else None for x in q.split(":")]; out += [a[0]] if len(a) == 1 else list(range(n))[slice(*a)]
    return [i for i in dict.fromkeys(out) if 0 <= i < n]


def share(show, k, n):
    """Shots of part k of n (1 to n), with about the same number of frames in every part. For computers that do not see the same folder: each renders its own part."""
    if not 1 <= k <= n:
        raise ValueError(f"part {k}/{n}: the first number goes from 1 to {n}")
    load_, mine = [0] * n, [[] for _ in range(n)]
    for s in sorted(show.shots, key=lambda s: (-show.frames(s)[1], s["id"])):
        j = load_.index(min(load_)); load_[j] += show.frames(s)[1]; mine[j].append(s["id"])
    return [s["id"] for s in show.shots if s["id"] in mine[k - 1]]


class Job:
    """One show at one quality."""

    def __init__(self, show, preset="final", out=None, shots=None, frames=None, **over):
        from ..planning.show import Show
        from .settings import PRESETS
        self.show = show if isinstance(show, Show) else Show.load(show); self.preset, self.over, self.frames = preset, {k: v for k, v in over.items() if v is not None}, frames; q = {**PRESETS[preset], **self.over}; self.size = tuple(int(round(x * q["scale"] / 2) * 2) for x in self.show.size); self.dir = Path(out) if out else output_dir(self.show.slug) / preset; self.dir.mkdir(parents=True, exist_ok=True); self.ids = [s["id"] for s in self.show.shots if not shots or s["id"] in shots]; miss = set(shots or ()) - {s["id"] for s in self.show.shots}
        if miss:
            raise KeyError(f"no such shot: {', '.join(sorted(miss))}")
        self.keys = {i: self.show.key(self.show.shot(i), [preset, q]) for i in self.ids}

    def folder(self, id): p = self.dir / f"{id}_{self.keys[id]}"; p.mkdir(exist_ok=True); return p
    def path(self, id, i): return self.folder(id) / f"f_{i:05d}.png"
    def wanted(self, id): return pick(self.frames, self.show.frames(self.show.shot(id))[1])
    def done(self, id): d = self.folder(id); return [i for i in self.wanted(id) if good_png(d / f"f_{i:05d}.png", self.size)]
    def missing(self, id): k = set(self.done(id)); return [i for i in self.wanted(id) if i not in k]
    def failed(self, id): d = self.folder(id); return [i for i in self.missing(id) if tries(d, i) >= TRIES]

    def times(self, id):
        p = self.folder(id) / "times.jsonl"; return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []

    def status(self):
        """Counts, average seconds per frame and what is left, per shot and in total."""
        L = []
        for i in self.ids:
            w, m, t = self.wanted(i), self.missing(i), self.times(i); s = [q["s"] for q in t]; L.append(dict(shot=i, key=self.keys[i], frames=len(w), done=len(w) - len(m), failed=self.failed(i), **({"error": (self.folder(i) / "error.txt").read_text().strip().splitlines()[-1]} if (self.folder(i) / "error.txt").exists() and m else {}), seconds=round(sum(s) / len(s), 2) if s else None))
        n, d = sum(q["frames"] for q in L), sum(q["done"] for q in L); return dict(show=self.show.d.get("title"), preset=self.preset, size=self.size, fps=self.show.fps, frames=n, done=d, complete=n == d, shots=L)

    def manifest(self, **extra):
        p = self.dir / "manifest.json"
        try:
            old = {"last_run": json.loads(p.read_text())["last_run"]}          # the last measured speed stays known
        except (OSError, ValueError, KeyError):
            old = {}
        s = {**old, **self.status(), **extra}; t = p.with_suffix(".tmp"); t.write_text(json.dumps(s, indent=1, default=str)); os.replace(t, p); return s

    def redo(self, id, frames=None):
        """Put frames aside so they render again (for defects found by quality control)."""
        d = self.folder(id); q = d / "replaced"; q.mkdir(exist_ok=True); L = pick(frames, self.show.frames(self.show.shot(id))[1])
        for i in L:
            p = d / f"f_{i:05d}.png"
            if p.exists():
                shutil.move(str(p), str(q / f"f_{i:05d}_{int(time.time())}.png"))
            (d / f"try_{i:05d}").unlink(missing_ok=True)
        return len(L)

    def old(self):
        """Folders of earlier versions of shots, with their size in MB. They are kept until you remove them."""
        now = {f"{i}_{self.show.key(self.show.shot(i), [self.preset, {}])}" for i in self.ids} | {self.folder(i).name for i in self.ids}; return [(p, round(sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) / 1e6, 1)) for p in sorted(self.dir.iterdir()) if p.is_dir() and p.name not in now and "_" in p.name]


def tries(d, i):
    try:
        return int((d / f"try_{i:05d}").read_text() or 0)
    except (OSError, ValueError):
        return 0


def alive(pid):
    """Is this process still working? One that was killed but not yet collected by the system (a zombie) counts as dead."""
    try:
        os.kill(pid, 0); q = Path(f"/proc/{pid}/stat"); return not (q.exists() and q.read_text().rsplit(")", 1)[-1].split()[0] in "ZX")
    except (FileNotFoundError, IndexError):
        return False
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def claim(d, i):
    """Reserve a frame. Reservations of dead processes, or very old ones, are taken over."""
    p = d / f"lock_{i:05d}"
    for _ in range(2):
        try:
            f = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(f, f"{HOST} {os.getpid()}".encode()); os.close(f); return True
        except FileExistsError:
            try:
                h, pid = p.read_text().split(); old = time.time() - p.stat().st_mtime
            except (OSError, ValueError):
                h, pid, old = "", "0", (time.time() - p.stat().st_mtime) if p.exists() else 0
                if old < 5:
                    return False
            if (h == HOST and not alive(int(pid))) or old > STALE or not h:
                p.unlink(missing_ok=True); continue
            return False
    return False


def work(job, threads=0, device="auto", stop_after=None, log=print):
    """Worker loop: take the shot with the most unclaimed frames per helper, build it once, render frames until none are left."""
    from ..planning.show import assemble
    from .scene import Scene
    import bpy
    end = time.time() + stop_after if stop_after else None; made = 0; skip = set(); boss = int(os.environ.get("STUDIO_RENDER_BOSS", 0)); over = lambda: (end and time.time() > end) or (boss and not alive(boss))          # a worker never outlives the render that started it
    while True:
        best = None
        for id in job.ids:
            if id in skip:
                continue
            d = job.folder(id); free = [i for i in job.missing(id) if tries(d, i) < TRIES and not (d / f"lock_{i:05d}").exists() or ((d / f"lock_{i:05d}").exists() and stale(d, i))]
            if free:
                w = helpers(d); k = len(free) / (1 + 3 * w); best = max(best or (0, ""), (k, id))
        if not best or over():
            return made
        id = best[1]; d = job.folder(id); mark = d / f"worker_{HOST}_{os.getpid()}"; mark.touch()
        try:
            t = time.time(); sc, info = assemble(job.show, id, job.preset, device, threads, **job.over); log(f"[{os.getpid()}] shot {id} ready in {time.time() - t:.1f} s on {info['device']}", flush=True); n = 0
            for i in job.wanted(id):
                if over():
                    return made
                p = d / f"f_{i:05d}.png"
                if good_png(p, job.size) or tries(d, i) >= TRIES or not claim(d, i):
                    continue
                lock, tmp = d / f"lock_{i:05d}", d / f"tmp_{os.getpid()}.png"
                try:
                    if good_png(p, job.size):
                        continue
                    (d / f"try_{i:05d}").write_text(str(tries(d, i) + 1)); s = sc.render(i, tmp)
                    if not good_png(tmp, job.size):
                        log(f"shot {id} frame {i}: file incomplete, will be tried again", flush=True); tmp.unlink(missing_ok=True); continue
                    os.replace(tmp, p); (d / f"try_{i:05d}").unlink(missing_ok=True); made += 1; n += 1
                    with open(d / "times.jsonl", "a") as f:
                        f.write(json.dumps(dict(i=i, s=round(s, 2), host=HOST, pid=os.getpid(), threads=threads, device=info["device"])) + "\n")
                finally:
                    lock.unlink(missing_ok=True)
            if not n:
                skip.add(id)
        except Exception as e:
            import traceback
            log(f"shot {id} stopped: {type(e).__name__}: {e}", flush=True); (d / "error.txt").write_text(traceback.format_exc()); skip.add(id)
        finally:
            mark.unlink(missing_ok=True)


def helpers(d):
    """How many live workers are on this shot. Marks left by processes that were killed are removed."""
    n = 0
    for p in d.glob("worker_*"):
        h, _, pid = p.name[7:].rpartition("_")
        if (h == HOST and not alive(int(pid))) or (p.exists() and time.time() - p.stat().st_mtime > 24 * STALE):
            p.unlink(missing_ok=True)
        else:
            n += 1
    return n


def stale(d, i):
    p = d / f"lock_{i:05d}"
    try:
        h, pid = p.read_text().split(); return (h == HOST and not alive(int(pid))) or time.time() - p.stat().st_mtime > STALE
    except (OSError, ValueError):
        return False


def tidy(job):
    """Remove what killed processes left behind, also on shots that are already finished."""
    for id in job.ids:
        d = job.folder(id); helpers(d)
        for p in d.glob("lock_*"):
            if stale(d, int(p.name[5:])):
                p.unlink(missing_ok=True)
        for p in d.glob("tmp_*.png"):
            if p.exists() and time.time() - p.stat().st_mtime > STALE:
                p.unlink(missing_ok=True)


@contextmanager
def stoppable():
    """An ordinary 'kill' ends a program without a word, and its workers would go on for hours. In here it becomes an exception, so they are told to stop."""
    if threading.current_thread() is not threading.main_thread():
        yield; return
    old = signal.signal(signal.SIGTERM, lambda *a: sys.exit(143))
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, old)


def render(show, preset="final", workers=0, threads=0, device="auto", shots=None, frames=None, out=None, log=print, restarts=4, time_limit=None, **over):
    """Render everything that is missing, with several worker processes. Returns the status. Safe to interrupt and run again."""
    job = Job(show, preset, out, shots, frames, **over); cores = os.cpu_count() or 4; workers = workers or load()["render"]["workers"] or max(1, cores // 2); threads = threads or load()["render"]["threads"] or max(1, cores // workers); src = job.dir / "show.json"; job.show.save(src); tidy(job); t0 = time.time(); s0 = job.status()
    if s0["complete"]:
        log("Nothing to do: every frame is finished."); return job.manifest()
    todo = s0["frames"] - s0["done"]; workers = min(workers, todo); log(f"{todo} frames to render at {job.size[0]}x{job.size[1]} with {workers} worker(s) of {threads} thread(s)", flush=True); args = [sys.executable, "-m", "studio.render.worker", str(src.resolve()), "--folder", str(job.show.folder.resolve()), "--preset", preset, "--out", str(job.dir.resolve()), "--threads", str(threads), "--device", device, "--over", json.dumps(job.over)] + (["--shots", ",".join(job.ids)] if shots else []) + (["--frames", frames if isinstance(frames, str) else ",".join(map(str, frames))] if frames is not None else []) + (["--stop-after", str(time_limit)] if time_limit else []); env = {**os.environ, "STUDIO_RENDER_BOSS": str(os.getpid()), "PYTHONPATH": str(ROOT) + os.pathsep + os.environ.get("PYTHONPATH", "")}
    logs = job.dir / "logs"; logs.mkdir(exist_ok=True); start = lambda k: subprocess.Popen(args, env=env, stdout=open(logs / f"worker{k}.log", "a"), stderr=subprocess.STDOUT); P = [start(k) for k in range(workers)]; last = time.time(); left = restarts
    try:
        with stoppable():
            while any(p.poll() is None for p in P):
                time.sleep(.5)
                for k, p in enumerate(P):
                    if p.poll() not in (None, 0) and left > 0 and not job.status()["complete"]:
                        left -= 1; log(f"worker {k} stopped unexpectedly (code {p.returncode}); starting a new one", flush=True); P[k] = start(k)
                if time.time() - last > 20:
                    last = time.time(); s = job.manifest(); d = s["done"] - s0["done"]; e = last - t0; log(f"{s['done']}/{s['frames']} frames, {e / 60:.1f} min" + (f", about {(s['frames'] - s['done']) * e / d / 60:.0f} min left" if d else ""), flush=True)
    except BaseException:
        for p in P:
            p.terminate()
        raise
    el = time.time() - t0; s = job.status(); d = s["done"] - s0["done"]; s = job.manifest(last_run=dict(new_frames=d, minutes=round(el / 60, 2), wall_seconds_per_frame=round(el / max(d, 1), 2), workers=workers, threads=threads, device=device, host=HOST)); bad = [q["shot"] for q in s["shots"] if q["failed"]]; log(f"{s['done']}/{s['frames']} frames finished, {d} new in {el / 60:.1f} min" + (f". Shots with failed frames: {', '.join(bad)}" if bad else ""), flush=True); return s


MEASURED = 19.5      # seconds per 1080p frame at "final", measured on a cloud computer with 4 cores and no graphics card


def forecast(job):
    """Hours until the job is finished, and how that is known: from this film, from another film on this computer, or from the reference measurement."""
    s = job.status(); left = s["frames"] - s["done"]; near = lambda m: m.get("preset") == job.preset and list(m.get("size", [])) == list(job.size) and (m.get("last_run") or {}).get("new_frames", 0) >= 5 and m["last_run"].get("host") == HOST; L = []
    for p in [job.dir / "manifest.json", *sorted(job.dir.parent.parent.glob("*/*/manifest.json"), key=lambda q: -q.stat().st_mtime)]:
        try:
            m = json.loads(p.read_text())
        except (OSError, ValueError):
            continue
        if near(m):
            L.append((m["last_run"]["wall_seconds_per_frame"], "measured on this computer")); break
    from .settings import PRESETS
    a, b = PRESETS[job.preset], PRESETS["final"]; rough = MEASURED * (job.size[0] * job.size[1] / (1920 * 1080)) * max(a["spp"] / b["spp"], .25) * min(4 / (os.cpu_count() or 4), 4); sec, how = L[0] if L else (rough, "estimated from a measurement on a computer with 4 cores"); return dict(frames_left=left, seconds_per_frame=round(sec, 2), hours=round(left * sec / 3600, 2), how=how)


def benchmark(show, shot, presets=("draft", "final", "premium"), threads=0, device="auto", frame="mid", out=None, warm=1, **over):
    """Measured seconds per frame for one shot at several qualities (scene building listed separately)."""
    from ..planning.show import Show, assemble
    show = show if isinstance(show, Show) else Show.load(show); rows = []; d = Path(out or output_dir(show.slug) / "bench"); d.mkdir(parents=True, exist_ok=True)
    for p in presets:
        t = time.time(); sc, info = assemble(show, shot, p, device, threads, **over); b = time.time() - t; i = pick(frame, sc.n)[0]; T = [sc.render(min(i + k, sc.n - 1), d / f"{p}.png") for k in range(warm + 1)]; rows.append(dict(preset=p, **{k: info[k] for k in ("device", "width", "height", "spp")}, build=round(b, 1), first=round(T[0], 2), next=round(T[-1], 2), image=str(d / f"{p}.png")))
    return rows
