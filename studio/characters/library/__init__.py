"""The cast. make(name) builds a character; get(name) returns its sheet; variant() derives new children from an existing sheet."""
import copy
import importlib
from ...core.library import files, read

CAST = {"mimi": "mimi", "leo": "leo", "joe": "farmer"}
ANIMALS = ("cow", "sheep", "pig", "horse", "dog", "cat", "duck", "chick")
CAST.update({k: "animal" for k in ANIMALS})
CAST.update({k: "file" for k in files("characters") if k not in CAST})      # characters written as JSON files


def kind(name): return "animal" if CAST.get(name) == "animal" else "person"


def get(name, **changes):
    """The character's sheet, with hairstyle, accessory and outfit names turned into building functions. changes: other clothes or accessories, e.g. outfit={"style": "raincoat"}, wear=["beanie"]."""
    s = {**sheet(name), **changes}
    if kind(name.lower()) == "animal":
        return s
    from .. import outfits, styles
    return outfits.resolve(styles.resolve(s))


def sheet(name):
    """The character's sheet as written."""
    n = name.lower()
    if n not in CAST:
        raise KeyError(f"unknown character '{name}'. Known: {', '.join(CAST)}")
    if kind(n) == "animal":
        from .. import animals
        return animals.SPECIES[n]
    if CAST[n] == "file":
        d = read(files("characters")[n]); base = d.pop("based_on", "leo"); [d.pop(k, None) for k in ("about", "age", "invented")]; return variant(base, d.pop("name", n.capitalize()), **d)
    m = importlib.import_module(f"{__name__}.{CAST[n]}"); return m.SHEETS[n] if hasattr(m, "SHEETS") else m.SHEET


def variant(base, name, **changes):
    """New character from a template sheet: deep-merges dictionaries, replaces everything else."""
    def merge(a, b):
        for k, v in b.items():
            a[k] = merge(dict(a.get(k) or {}), v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
        return a
    return merge(copy.copy(sheet(base) if isinstance(base, str) else base), dict(changes, name=name))


def make(name, **kw):
    if kind(name) == "animal":
        from ..animals import Animal
        return Animal(name, **kw)
    from ..human import Human
    return Human(get(name, **{k: kw.pop(k) for k in ("outfit", "wear", "hair") if k in kw}), **kw)
