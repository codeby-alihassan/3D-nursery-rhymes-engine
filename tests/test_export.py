"""Encoding, checking and packing. Bad files are made on purpose and must be refused."""
import json
import subprocess
import zipfile
import numpy as np
import pytest
from PIL import Image
from conftest import SR, tune_with_beat
from studio.audio import io
from studio.export import deliver as D

SECS = 40 / 30


@pytest.fixture(scope="module")
def sound(tmp_path_factory):
    from studio.audio.voice import normalise
    x = tune_with_beat(3., 120.); p = tmp_path_factory.mktemp("s") / "mix.wav"; io.save(p, normalise(np.stack([x, x], 1), -14., -1.5)); return p


@pytest.fixture(scope="module")
def good(film, sound, tmp_path_factory):
    d = tmp_path_factory.mktemp("good"); p = D.encode(film, sound, d / "good.mp4", "web_720p"); return p


def failed(L): return {n for ok, n, _ in L if not ok}


def test_good_file_passes(good): L = D.validate(good, SECS, 30, fmt="web_720p", lufs=D.loudness(good)[0]); assert not failed(L), L


def test_wrong_length_rate_and_size(good):
    assert "length" in failed(D.validate(good, 5.)) and "frame rate" in failed(D.validate(good, fps=24)) and "picture size" in failed(D.validate(good, fmt="youtube_1080p")) and "file size" in failed(D.validate(good, max_mb=.001))


def test_damaged_file(good, tmp_path):
    b = bytearray(good.read_bytes()); (tmp_path / "cut.mp4").write_bytes(b[: len(b) * 2 // 3]); assert failed(D.validate(tmp_path / "cut.mp4", SECS, 30)); r = np.random.RandomState(0); m = b.find(b"mdat") + 4000
    for i in r.randint(m, len(b) - 100, 400):
        b[i] ^= 255
    (tmp_path / "bits.mp4").write_bytes(b); assert "every frame decodes" in failed(D.validate(tmp_path / "bits.mp4", SECS, 30)); assert "file exists" in failed(D.validate(tmp_path / "none.mp4"))


def test_missing_or_quiet_sound(film, sound, tmp_path):
    p = D.encode(film, None, tmp_path / "mute.mp4", "web_720p"); assert "has sound" in failed(D.validate(p, SECS)); x = io.load(sound, mono=False); io.save(tmp_path / "q.wav", x * .1); assert "loudness" in failed(D.validate(D.encode(film, tmp_path / "q.wav", tmp_path / "q.mp4", "web_720p"), SECS))


def test_index_at_the_end(good, tmp_path):
    p = tmp_path / "slow.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(good), "-c", "copy", str(p)], check=True); assert "starts playing while loading" in failed(D.validate(p, SECS)) and D.fast_start(good)


@pytest.mark.parametrize("fmt", list(D.FORMATS))
def test_every_format(film, sound, tmp_path, fmt):
    f = D.FORMATS[fmt]; p = D.encode(film[:12], sound, tmp_path / f"a.{f['ext']}", fmt); L = D.validate(p, 12 / 30, 30, fmt=fmt); bad = failed(L) - {"loudness", "peaks", "peak level"}; assert not bad, L


def test_60_frames_per_second(film, sound, tmp_path): assert "frame rate" not in failed(D.validate(D.encode(film, sound, tmp_path / "a.mp4", "web_720p", out_fps=60), SECS, 60))


def test_colours_survive(tmp_path):
    """Pure patches must come back within a few levels: catches range and matrix mistakes."""
    cols = [(230, 40, 50), (40, 170, 70), (40, 90, 220), (255, 210, 50), (240, 240, 240), (20, 20, 20)]; im = Image.new("RGB", (1280, 720))
    for i, c in enumerate(cols):
        im.paste(c, (i * 213, 0, i * 213 + 213, 720))
    im.save(tmp_path / "c.png"); p = D.encode([tmp_path / "c.png"] * 10, None, tmp_path / "c.mp4", "web_720p"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(p), "-frames:v", "1", str(tmp_path / "o.png")], check=True); o = np.asarray(Image.open(tmp_path / "o.png").convert("RGB"), int)
    for i, c in enumerate(cols):
        assert np.abs(o[360, i * 213 + 100] - c).max() <= 6, (c, o[360, i * 213 + 100])


def test_thumbnail(film, tmp_path):
    p = D.thumbnail(film[10], tmp_path / "t.jpg", "Hello Farm!"); im = Image.open(p); assert im.size == (1280, 720) and p.stat().st_size < 2e6; q = D.thumbnail(film[10], tmp_path / "u.jpg"); assert np.abs(np.asarray(im, int) - np.asarray(Image.open(q), int))[:260].mean() > 5


def test_finishing_touches(film):
    from studio.planning.show import Show
    from studio.render.composite import Finisher
    s = Show(dict(title="t", clock=dict(bpm=120), size=[640, 360], post=dict(glow=.3, fade_out=.3, titles=[dict(text="Hello", start=0, end=1.5)]), shots=[dict(id="1", start=0, end=80 / 30)])); f = Finisher(s); a = np.asarray(Image.open(film[10]).convert("RGB"), int); g = lambda i: np.asarray(f(Image.open(film[10]), i), int)
    assert np.abs(g(12)[:110, 180:460] - a[:110, 180:460]).mean() > 8, "title is missing"; assert np.abs(g(30)[200:] - a[200:]).mean() < 12, "the picture itself must stay"; assert g(39)[200:].mean() < .35 * a[200:].mean(), "no fade at the end"


def test_backup_is_verified(tmp_path):
    d = tmp_path / "proj"; (d / "sub").mkdir(parents=True); (d / "a.txt").write_text("one"); (d / "sub" / "b.bin").write_bytes(bytes(range(256)) * 50); (d / "output").mkdir(); (d / "output" / "x.png").write_text("no"); p, n, mb = D.backup(d, tmp_path / "b.zip"); z = zipfile.ZipFile(p); assert n == 2 and z.testzip() is None and "proj/CHECKSUMS.sha256" in z.namelist() and not any("output" in q for q in z.namelist())


def test_export_refuses_unfinished_film(tmp_path):
    from studio.planning.show import Show
    from studio.render.engine import Job
    s = Show(dict(title="t", clock=dict(bpm=120), shots=[dict(id="1", start=0, end=1, set="stage", cast=[])])); j = Job(s, "preview", tmp_path)
    with pytest.raises(RuntimeError, match="not rendered"):
        D.film(j)
