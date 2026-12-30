"""Settings and folders. Order of precedence: environment variables, studio.toml in the working folder, defaults."""
import os
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULTS = dict(
    render=dict(width=1920, height=1080, fps=30, preset="final", threads=0, workers=0), paths=dict(output="output", cache=""),
    export=dict(lufs=-14.0, true_peak=-1.0))


def load(path=None):
    c = {k: dict(v) for k, v in DEFAULTS.items()}; p = Path(path or os.environ.get("STUDIO_CONFIG", "studio.toml"))
    if p.exists():
        for k, v in tomllib.loads(p.read_text()).items():
            c.setdefault(k, {}).update(v)
    return c


def cache_dir():
    p = os.environ.get("STUDIO_CACHE") or load()["paths"]["cache"] or Path.home() / ".cache" / "animation-studio"; p = Path(p); p.mkdir(parents=True, exist_ok=True); return p


def output_dir(show=None):
    p = Path(os.environ.get("STUDIO_OUTPUT") or load()["paths"]["output"]); p = p / show if show else p; p.mkdir(parents=True, exist_ok=True); return p
