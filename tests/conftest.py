"""Shared test material. Everything is generated here, so the tests need no big files."""
import os
import sys
import warnings
from pathlib import Path
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); warnings.simplefilter("ignore")
SR = 48000


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: renders pictures or runs a whole production (minutes)")
    config.addinivalue_line("markers", "voice: needs the free voice model (python -m studio voices)")


def pytest_collection_modifyitems(config, items):
    from studio.audio import speech
    if not speech.ready():
        for i in items:
            if "voice" in i.keywords:
                i.add_marker(pytest.mark.skip(reason="voice model not downloaded: python -m studio voices"))


@pytest.fixture(autouse=True)
def own_output(tmp_path, monkeypatch):
    """Tests never write into the real output folder."""
    monkeypatch.setenv("STUDIO_OUTPUT", str(tmp_path / "output"))


def picture(i, w=640, h=360, seed=3):
    """Frame i of a small synthetic film: a textured scene drifting past the camera and a moving ball."""
    from PIL import Image, ImageDraw, ImageFilter
    r = np.random.RandomState(seed); im = Image.new("RGB", (w + 200, h), "#8ecbf5"); d = ImageDraw.Draw(im); d.rectangle((0, h * .6, w + 200, h), fill="#5cb342")
    for _ in range(90):
        x, y, s = r.randint(0, w + 200), r.randint(0, h), r.randint(8, 40); d.ellipse((x, y, x + s, y + s), fill=tuple(int(v) for v in r.randint(60, 245, 3)))
    im = im.filter(ImageFilter.GaussianBlur(.7)).crop((i * 2, 0, i * 2 + w, h)); d = ImageDraw.Draw(im); x = 60 + i * 5; d.ellipse((x, 150, x + 70, 220), fill="#ff5a6e", outline="#ffffff", width=3); return im


@pytest.fixture(scope="session")
def film(tmp_path_factory):
    """40 good frames on disk."""
    d = tmp_path_factory.mktemp("film")
    for i in range(40):
        picture(i).save(d / f"f_{i:05d}.png")
    return sorted(d.glob("f_*.png"))


def tune_with_beat(seconds=20., bpm=120., first=0., seed=1):
    """A simple song with drums, bass and chords at a known tempo."""
    from studio.audio import band
    r = np.random.RandomState(seed); n = int(seconds * SR); x = np.zeros(n + SR * 3, np.float32); per = 60 / bpm; k = 0; roots = ["C2", "A1", "F1", "G1"]; chords = [["C4", "E4", "G4"], ["A3", "C4", "E4"], ["F3", "A3", "C4"], ["G3", "B3", "D4"]]
    while first + k * per < seconds:
        t = first + k * per
        for a, g in [(band.kick(), .9 if k % 4 in (0, 2) else 0), (band.snare(), .8 if k % 4 in (1, 3) else 0), (band.hat(), .5), (band.bass(roots[k // 4 % 4], per * .8), .7 if k % 2 == 0 else 0)] + ([(band.pluck(q, 1.2), .35) for q in chords[k // 4 % 4]] if k % 2 == 0 else []):
            i = int(t * SR); x[i:i + len(a)] += a.astype(np.float32) * g
        k += 1
    return (x[:n] / np.abs(x[:n]).max() * .8).astype(np.float32)
