"""The manuals stay true: every command, option, link and example in them is checked against the program."""
import argparse
import json
import re
import shlex
import pytest
from studio.cli import parser
from studio.core.config import ROOT

DOCS = [ROOT / "README.md", ROOT / "CLAUDE.md", ROOT / "CHANGELOG.md", *sorted((ROOT / "docs").glob("*.md"))]; ids = [p.name for p in DOCS]
blocks = lambda t, lang: re.findall(r"```" + lang + r"\n(.*?)```", t, re.S)


@pytest.mark.parametrize("p", DOCS, ids=ids)
def test_links(p):
    for link in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", p.read_text()):
        assert link.startswith("http") or (p.parent / link).exists(), f"dead link {link}"


@pytest.mark.parametrize("p", DOCS, ids=ids)
def test_commands_exist(p):
    P = parser(); t = p.read_text(); L = [l for b in blocks(t, "bash") for l in b.splitlines()] + re.findall(r"`(python -m studio [^`]+)`", t)
    for l in L:
        if "python -m studio " not in l:
            continue
        a = [q for q in shlex.split(l.split("python -m studio ", 1)[1], comments=True) if q != "..."]
        try:
            P.parse_args(a)
        except SystemExit as e:
            P2 = next(x for x in P._actions if isinstance(x, argparse._SubParsersAction)).choices; assert a[0] in P2 and "..." in l or len(a) == 1 and a[0] in P2 and e.code == 2, f"{p.name}: {l}"


@pytest.mark.parametrize("p", DOCS, ids=ids)
def test_examples_in_json(p, tmp_path):
    from studio.animation import clips
    from studio.characters.library import get
    from studio.planning.show import Show
    from studio.camera import MOVES, SIZES
    for b in blocks(p.read_text(), "json"):
        d = json.loads(b)
        if isinstance(d, list):
            d = dict(title="x", clock=dict(bpm=120), shots=[dict(id="1", start=0, end=4, set="farm", props=d, cast=[dict(name="leo", play=[dict(clip="idle", start=0)])])])
        if "shots" in d:
            assert Show(d).problems() == [], Show(d).problems()
        elif "scenes" in d:
            from studio.planning.brief import problems
            assert problems(d) == []
        elif "keys" in d:
            f = tmp_path / "doc_example.json"; f.write_text(b); clips.CLIPS.pop(clips.from_file(f))
        elif "based_on" in d:
            assert set(d) - {"name", "based_on"} <= set(get(d["based_on"])) | {"recolour", "freckles", "about"}
        elif "wardrobe" in d:
            assert Show(dict(title="x", clock=dict(bpm=120), wardrobe=d["wardrobe"], shots=[dict(id="1", start=0, end=4, set="farm", cast=[dict(name=n, play=[dict(clip="idle", start=0)]) for n in d["wardrobe"]])])).problems() == []
        elif "outfit" in d:
            from studio.characters import outfits, styles
            outfits.resolve(styles.resolve({**get("leo"), **d}))
        else:
            assert d["size"] in SIZES and d["move"] in MOVES


@pytest.mark.parametrize("p", DOCS, ids=ids)
def test_python_examples_run(p):
    for b in blocks(p.read_text(), "python"):
        if "io.load" in b:                             # needs the reader's own recording
            compile(b, p.name, "exec"); continue
        from studio.animation import clips
        env = {k: getattr(clips, k) for k in ("clip", "blend", "idle", "math")}; before = set(clips.CLIPS); exec(b, env); new = set(clips.CLIPS) - before
        for n in new:
            assert clips.CLIPS.pop(n)(1.).shape == clips.REST.shape


def test_numbers_in_the_readme():
    from studio.core.catalog import build
    from studio.environments.sets import SEASONS
    import studio.qc.images, studio.qc.sound, studio.qc.stage                 # noqa: registers all checks
    from studio.qc import CHECKS
    t = (ROOT / "README.md").read_text(); d = build(); assert f"{len(d['clips'])} movements" in t and f"{len(CHECKS)} automatic checks" in t and "Fifteen people" in t and len(d["characters"]) >= 15 and "Fifteen sets" in t and len(d["places"]) == 15 and len(d["lights"]) == 11 and len(SEASONS) == 6 and len(d["weather"]) == 5 and len(d["camera_sizes"]) == 8 and len(d["camera_moves"]) == 14
