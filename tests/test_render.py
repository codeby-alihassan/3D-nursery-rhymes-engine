"""The render engine: sharing work, stopping, resuming, damaged files, redoing frames, and only re-rendering what changed."""
import copy
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
import pytest
from studio.planning.show import Show
from studio.render import engine as E

ROOT = Path(__file__).resolve().parents[1]; TINY = dict(scale=.1, spp=1)


def tiny(tmp, shots=2, beats=.8):
    L = [dict(id=f"{(k + 1) * 10:03d}", start=k * beats, end=(k + 1) * beats, set="stage", camera=dict(size="wide"), cast=[dict(name="duck", at=[0, 0], play=[dict(clip="bounce", start=0)])]) for k in range(shots)]; s = Show(dict(version=1, title="Tiny", fps=30, size=[1920, 1080], clock=dict(bpm=120), audio={}, shots=L), tmp); s.save(Path(tmp) / "show.json"); return s


def quiet(*a, **k): pass


def test_frame_selection():
    assert E.pick(None, 4) == [0, 1, 2, 3] and E.pick("mid", 9) == [4] and E.pick("every:4", 10) == [0, 4, 8] and E.pick("2:5", 10) == [2, 3, 4] and E.pick("3,1,99", 10) == [3, 1] and E.pick("last", 5) == [4]


def test_reservation_is_exclusive_and_taken_over_when_the_owner_died(tmp_path):
    assert E.claim(tmp_path, 1) and not E.claim(tmp_path, 1); p = subprocess.Popen(["true"]); p.wait(); (tmp_path / "lock_00002").write_text(f"{E.HOST} {p.pid}"); assert E.claim(tmp_path, 2); (tmp_path / "lock_00003").write_text("another-computer 1"); assert not E.claim(tmp_path, 3)


def test_key_changes_with_the_picture_only(tmp_path):
    a = tiny(tmp_path); b = Show(copy.deepcopy(a.d), tmp_path); b.shots[0]["notes"] = "hello"; assert a.key(a.shots[0]) == b.key(b.shots[0]); b.shots[0]["camera"]["yaw"] = 5; assert a.key(a.shots[0]) != b.key(b.shots[0]) and a.key(a.shots[1]) == b.key(b.shots[1])


@pytest.mark.slow
def test_render_interrupt_resume_repair_redo(tmp_path):
    """One life of a small film: two workers, killed half way, resumed, a damaged frame repaired, one frame redone, one shot edited."""
    show = tiny(tmp_path); src = tmp_path / "show.json"; out = tmp_path / "out"; job = lambda s=src: E.Job(s, "preview", out, **TINY); total = show.total; assert total == 24
    code = f"import sys; sys.path.insert(0, {str(ROOT)!r}); from studio.render.engine import render; render({str(src)!r}, 'preview', 2, 1, out={str(out)!r}, scale=.1, spp=1)"; p = subprocess.Popen([sys.executable, "-W", "ignore", "-c", code], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True); t = time.time()
    while time.time() - t < 150 and job().status()["done"] < 4:
        time.sleep(.1)
    os.killpg(p.pid, signal.SIGKILL); p.wait(); half = job().status()["done"]; assert 4 <= half < total, f"{half} of {total} before the kill"
    first = {f: f.stat().st_mtime for f in out.rglob("f_*.png")}; s = E.render(src, "preview", 2, 1, out=out, log=quiet, **TINY); assert s["complete"] and s["last_run"]["new_frames"] == total - half; assert all(f.stat().st_mtime == m for f, m in first.items()), "finished frames were rendered twice"; assert not list(out.rglob("lock_*")) and not list(out.glob("*/worker_*"))
    j = job(); q = j.path("010", 3); q.write_bytes(q.read_bytes()[:500]); assert j.missing("010") == [3]; j.redo("020", "5"); assert j.missing("020") == [5] and list((j.folder("020") / "replaced").iterdir()); s = E.render(src, "preview", 1, 2, out=out, log=quiet, **TINY); assert s["complete"] and s["last_run"]["new_frames"] == 2
    d = copy.deepcopy(show.d); d["shots"][1]["camera"]["yaw"] = 25; Show(d, tmp_path).save(src); k = job(); assert not k.missing("010") and len(k.missing("020")) == 12 and [p.name for p, _ in k.old()] == [job(show).folder("020").name]


def test_leftovers_of_killed_processes_are_removed(tmp_path):
    """Marks of dead processes go away, also on finished shots; marks of living processes stay."""
    show = tiny(tmp_path); j = E.Job(tmp_path / "show.json", "preview", tmp_path / "out", **TINY); d = j.folder("010"); p = subprocess.Popen(["true"]); p.wait(); dead, me = p.pid, os.getpid()
    for pid, i in ((dead, 1), (me, 2)):
        (d / f"worker_{E.HOST}_{pid}").touch(); (d / f"lock_{i:05d}").write_text(f"{E.HOST} {pid}")
    old = d / "tmp_1.png"; old.touch(); os.utime(old, (1, 1)); (d / "tmp_2.png").touch(); E.tidy(j)
    assert sorted(q.name for q in d.iterdir() if q.name.startswith(("worker_", "lock_", "tmp_"))) == sorted([f"worker_{E.HOST}_{me}", "lock_00002", "tmp_2.png"])


@pytest.mark.skipif(not Path("/proc/self/stat").exists(), reason="needs the process list of Linux")
def test_a_killed_process_nobody_collected_counts_as_dead():
    p = subprocess.Popen(["sleep", "60"]); assert E.alive(p.pid) and E.alive(os.getpid()); p.kill(); t = time.time()
    while E.alive(p.pid) and time.time() - t < 5:
        time.sleep(.02)
    os.kill(p.pid, 0); assert not E.alive(p.pid), "still listed by the system, but dead"; p.wait(); assert not E.alive(p.pid)


@pytest.mark.slow
@pytest.mark.parametrize("how", [signal.SIGTERM, signal.SIGKILL])
def test_workers_end_with_their_render(tmp_path, how):
    """Workers of a stopped render once went on for three hours, unseen, and took the memory of the next one."""
    show = tiny(tmp_path, 1, 60.); src = tmp_path / "show.json"; out = tmp_path / "out"; code = f"import sys; sys.path.insert(0, {str(ROOT)!r}); from studio.render.engine import render; render({str(src)!r}, 'preview', 1, 1, out={str(out)!r}, scale=.1, spp=1)"
    p = subprocess.Popen([sys.executable, "-W", "ignore", "-c", code], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); t = time.time(); W = []
    while time.time() - t < 200 and not (W and list(out.rglob("f_*.png"))):
        time.sleep(.2); W = [int(q.name.rpartition("_")[2]) for q in out.rglob("worker_*") if q.is_file() and q.suffix != ".log"]
    assert W and all(E.alive(w) for w in W); p.send_signal(how); p.wait(20); t = time.time()
    while any(E.alive(w) for w in W) and time.time() - t < 30:
        time.sleep(.2)
    left = [w for w in W if E.alive(w)]; [os.kill(w, signal.SIGKILL) for w in left]; assert not left, "a worker is still running"


@pytest.mark.slow
def test_a_broken_shot_does_not_stop_the_others(tmp_path):
    s = tiny(tmp_path); s.shots[0]["cast"][0]["play"][0]["clip"] = "no_such_clip"; s.save(tmp_path / "show.json"); r = E.render(tmp_path / "show.json", "preview", 1, 2, frames="mid", out=tmp_path / "o", log=quiet, **TINY); a, b = r["shots"]; assert a["done"] == 0 and "no_such_clip" in a["error"] and b["done"] == 1 and not r["complete"]


@pytest.mark.slow
def test_bench_measures_real_frames(tmp_path, capsys):
    from studio import cli
    tiny(tmp_path, shots=1); assert not cli.main(["bench", str(tmp_path), "--presets", "preview", "--threads", "2"]); out = capsys.readouterr().out; assert "preview" in out and "s per frame" in out and "CPU" in out


@pytest.mark.slow
def test_make_builds_the_example_again(tmp_path):
    """The example production rebuilt from its source is the same film, sound included."""
    import shutil
    from studio import cli
    from studio.audio import speech
    if not speech.ready():
        pytest.skip("the free voices are not installed (python -m studio voices)")
    src = ROOT / "shows/wake_up_farm"; dst = tmp_path / "wake_up_farm"; shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__")); (dst / "show.json").unlink(); assert not cli.main(["make", str(dst)]); assert (dst / "show.json").read_text() == (src / "show.json").read_text() and (dst / "audio/mix.wav").stat().st_size == (src / "audio/mix.wav").stat().st_size
