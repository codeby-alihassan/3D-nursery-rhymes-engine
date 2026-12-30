"""Characters and movements that are plain JSON files: library/characters/*.json and library/clips/*.json.

They need no programming and work everywhere a built-in name works. STUDIO_LIBRARY can name one more folder with the
same two sub-folders, for assets shared between several projects. docs/CHARACTERS.md and docs/ANIMATION.md show the format.
"""
import hashlib
import json
import os
from pathlib import Path
from .config import ROOT


def folders(): return [ROOT / "library"] + ([Path(os.environ["STUDIO_LIBRARY"])] if os.environ.get("STUDIO_LIBRARY") else [])


def files(sort):
    """{name: path} of all files of one sort ('characters' or 'clips')."""
    return {p.stem.lower(): p for f in folders() for p in sorted((f / sort).glob("*.json"))}


def read(path):
    try:
        return json.loads(Path(path).read_text())
    except json.JSONDecodeError as e:
        raise ValueError(f"{path} is not valid JSON: line {e.lineno}: {e.msg}") from None


def stamp(text):
    """Fingerprint of those files whose names occur in a shot, so editing one renders exactly the shots that use it again."""
    return {f"{s}/{n}": hashlib.sha1(p.read_bytes()).hexdigest()[:10] for s in ("characters", "clips") for n, p in files(s).items() if f'"{n}"' in text}
