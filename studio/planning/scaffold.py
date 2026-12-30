"""Creates the folder of a new production."""
import shutil
from pathlib import Path
from ..core.config import ROOT, load


def new_show(name, song=None):
    d = ROOT / "shows" / "".join(c if c.isalnum() else "_" for c in name.lower()).strip("_")
    if d.exists():
        raise RuntimeError(f"{d} already exists")
    (d / "audio").mkdir(parents=True); (d / "__init__.py").write_text(f'"""{name}"""\n'); a = None
    if song:
        a = d / "audio" / Path(song).name; shutil.copy2(song, a)
    else:
        from .hooks import make
        from .show import Show
        s = [make("pop_up", 0, ["mimi"], "farm", "010"), make("call_response", 4, ["mimi", "leo"], "farm", "020")]; r = load()["render"]; Show(dict(version=1, title=name, fps=r["fps"], size=[r["width"], r["height"]], clock=dict(bpm=120), audio={}, shots=s), d).save(d / "show.json")
    (d / "NOTES.md").write_text(f"# {name}\n\nSource of the song and who owns it:\n\nIdea:\n"); return f"created {d}" + (f"\nnext: python -m studio plan {a} --title \"{name}\" --out {d / 'show.json'}" if a else f"\nnext: edit {d / 'show.json'}, then python -m studio storyboard {d.name}")
