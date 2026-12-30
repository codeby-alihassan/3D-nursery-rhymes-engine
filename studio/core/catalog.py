"""Asset catalogue: everything the studio can put in a film, read from the code itself so it is never out of date."""
import inspect
from .config import ROOT

LICENCES = [("Base human mesh, skeleton, weights, shapes", "library/base_human", "MakeHuman, CC0 1.0"), ("Lettering fonts Baloo 2 and Fredoka", "library/fonts", "SIL Open Font Licence 1.1"), ("Singing and speaking voices (downloaded on request)", "cache", "Kokoro-82M, Apache 2.0"), ("Word recognition (downloaded on request)", "cache", "Whisper base.en, MIT"), ("Example songs Good Morning, Farm! and Puddle Parade", "shows", "written and synthesised by this studio"), ("Beep Beep Farm Dance production", "legacy/beep-beep-farm-dance", "earlier project; song supplied by the owner, rights to be confirmed by the owner")]


def build():
    from ..animation.clips import CLIPS, EMOTIONS
    from ..audio import speech
    from ..camera import MOVES, SIZES
    from ..characters import animals
    from ..characters.library import CAST, kind
    from ..characters.outfits import OUTFITS
    from ..characters.styles import STYLES, WEAR
    from ..environments import fx, kit
    from ..environments.sets import SETS
    from ..export.deliver import FORMATS
    from ..lighting import PRESETS as L
    from ..planning.hooks import HOOKS
    from ..planning.staging import STAGINGS
    from ..planning.story import ARCS
    from ..planning.treatment import THEMES
    from ..render.settings import PRESETS as R
    doc = lambda f: (inspect.getdoc(f) or "").split("\n")[0]; props = [n for n, f in vars(kit).items() if inspect.isfunction(f) and f.__module__ == kit.__name__ and n not in "normals blend blob_geo scatter spread leaves_on group place wall_geo terrain ribbon".split()]
    return dict(characters=[n for n in CAST if kind(n) == "person"], animals=[n for n in CAST if kind(n) == "animal"], outfits={n: doc(f) for n, f in OUTFITS.items()}, hairstyles={n: doc(f[0]) for n, f in STYLES.items()}, accessories={n: doc(f) for n, f in WEAR.items()}, stories={n: v["doc"].split("\n")[0] for n, v in ARCS.items()}, stagings={n: v["doc"].split("\n")[0] for n, v in STAGINGS.items()}, themes={n: "called by " + " ".join(t["words"].split()[:12]) for n, t in THEMES.items()}, clips={n: dict(beats=c.beats, energy=c.energy, words=c.tags, about=doc(c.fn)) for n, c in CLIPS.items()}, animal_clips=list(animals.CLIPS), emotions=list(EMOTIONS), places=list(SETS), lights=list(L), camera_sizes=list(SIZES), camera_moves=list(MOVES), hooks={n: h["doc"] for n, h in HOOKS.items()}, props=props, weather=list(fx.WEATHER), bursts=list(fx.BURSTS), transitions=["iris", "flash", "dip"], voices=list(speech.VOICES), qualities=list(R), formats=list(FORMATS), licences=[dict(asset=a, where=b, licence=c) for a, b, c in LICENCES])


def markdown(d, what="all"):
    L = []
    for k, v in d.items():
        if what not in ("all", k):
            continue
        L.append(f"## {k.replace('_', ' ')} ({len(v)})")
        if k == "clips":
            L += ["", "| Clip | Beats | Energy | Words that call it | |", "|---|---|---|---|---|"] + [f"| {n} | {c['beats']} | {c['energy']} | {c['words']} | {c['about']} |" for n, c in v.items()]
        elif k == "licences":
            L += ["", "| Asset | Where | Licence |", "|---|---|---|"] + [f"| {q['asset']} | {q['where']} | {q['licence']} |" for q in v]
        elif isinstance(v, dict):
            L += [""] + [f"- **{n}**: {t}" for n, t in v.items()]
        else:
            L.append(", ".join(v))
        L.append("")
    return "\n".join(L)
