"""Settings, catalogue, command line, and characters and movements that are plain JSON files."""
import json
import re
import numpy as np
import pytest
from studio import cli
from studio.core import config


def test_settings_order(tmp_path, monkeypatch):
    f = tmp_path / "studio.toml"; f.write_text('[render]\nwidth = 640\n[paths]\noutput = "from_file"\n'); monkeypatch.setenv("STUDIO_CONFIG", str(f)); monkeypatch.chdir(tmp_path); c = config.load(); assert c["render"]["width"] == 640 and c["render"]["height"] == 1080 and config.DEFAULTS["render"]["width"] == 1920
    monkeypatch.delenv("STUDIO_OUTPUT", raising=False); assert config.output_dir("x").resolve() == (tmp_path / "from_file" / "x").resolve(); monkeypatch.setenv("STUDIO_OUTPUT", str(tmp_path / "env")); assert config.output_dir("x") == tmp_path / "env" / "x"


def test_catalogue_is_complete():
    from studio.core.catalog import build, markdown
    d = build(); assert {"mimi", "leo", "joe", "ravi"} <= set(d["characters"]) and len(d["animals"]) == 8 and len(d["clips"]) > 50 and "star_reach" in d["clips"]; t = markdown(d); assert all(k in t for k in ("walk", "farm", "night", "CC0", "Apache")); assert json.dumps(d)


def test_no_machine_paths_or_secrets_in_the_code():
    """The studio runs from any folder: no absolute paths, no keys, no e-mail addresses."""
    bad = re.compile(r"/home/|/root/|/tmp/|[A-Za-z]:\\\\|sk-[A-Za-z0-9]{16}|AKIA[0-9A-Z]{12}|gh[pos]_[A-Za-z0-9]{20}|[\w.]+@(gmail|outlook|yahoo)\.")
    for d in ("studio", "shows", "tests", "docs", "library"):
        for p in (config.ROOT / d).rglob("*"):
            if p.suffix in (".py", ".md", ".json", ".toml") and p.name != "test_core.py":
                m = bad.search(p.read_text()); assert not m, f"{p.relative_to(config.ROOT)}: {m[0]}"


def test_command_line(capsys, tmp_path):
    assert cli.main([]) == 0; out = capsys.readouterr().out; assert all(c in out for c in ("doctor", "render", "export", "qc")); assert cli.main(["list", "clips"]) == 0 and "walk" in capsys.readouterr().out; assert cli.main(["list", "--json"]) == 0; json.loads(capsys.readouterr().out)
    assert cli.main(["check", "wake_up_farm"]) == 0; assert "No mistakes" in capsys.readouterr().out; assert cli.main(["validate", str(tmp_path / "nothing.mp4")]) == 1


def test_mistakes_are_explained():
    from studio.characters.library import get
    from studio.render.scene import Scene
    with pytest.raises(KeyError, match="unknown character 'mimmi'"): get("mimmi")
    with pytest.raises(KeyError, match="Known"): Scene("moonbase")


def test_character_from_a_file():
    from studio.characters.library import get
    r, l = get("ravi"), get("leo"); assert r["name"] == "Ravi" and r["skin"] != l["skin"] and l["name"] == "Leo" and r["body"]["height"] < l["body"]["height"] and "about" not in r


def movement(tmp_path, **k):
    from studio.animation import clips
    f = tmp_path / "test_move.json"; f.write_text(json.dumps({**dict(beats=4, keys=[dict(beat=0, lz=-.8), dict(beat=2, lz=.6, curve="back")]), **k})); n = clips.from_file(f); return clips.CLIPS.pop(n)


def test_movement_from_a_file(tmp_path):
    from studio.animation.clips import CLIPS
    from studio.animation.pose import IX
    c = movement(tmp_path); z = lambda b: c(b)[IX["lz"]]; assert abs(z(0) + .8) < 1e-6 and abs(z(2) - .6) < 1e-6 and abs(z(3.999) - z(0)) < .01 and abs(z(6) - .6) < 1e-6; b = np.linspace(0, 8, 400); assert np.abs(np.diff([z(q) for q in b])).max() < .09; assert "star_reach" in CLIPS
    a = movement(tmp_path, mode="add", based_on="idle", keys=[dict(beat=0, smile=0.), dict(beat=2, smile=.3)]); assert abs(a(2)[IX["smile"]] - CLIPS["idle"](2)[IX["smile"]] - .3) < 1e-6
    with pytest.raises(KeyError, match="unknown wing"): movement(tmp_path, keys=[dict(beat=0, wing=1)])


def test_only_shots_that_use_a_file_change(tmp_path, monkeypatch):
    from studio.core import library
    (tmp_path / "characters").mkdir(); f = tmp_path / "characters" / "nina.json"; f.write_text('{"based_on": "mimi"}'); monkeypatch.setenv("STUDIO_LIBRARY", str(tmp_path)); a = library.stamp('{"name": "nina"}'); assert a and not library.stamp('{"name": "leo"}'); f.write_text('{"based_on": "mimi", "skin": "#ffffff"}'); assert library.stamp('{"name": "nina"}') != a


def test_a_folder_is_as_good_as_a_file_name(tmp_path):
    from studio.cli import file_in
    assert file_in(tmp_path, "show.json") == tmp_path / "show.json" and file_in(tmp_path / "new" / "film", "show.json") == tmp_path / "new" / "film" / "show.json" and (tmp_path / "new" / "film").is_dir() and file_in(tmp_path / "x.json", "show.json") == tmp_path / "x.json"


def test_backup_from_inside_the_folder_has_clean_names(tmp_path, monkeypatch):
    import zipfile
    from studio.export.deliver import backup
    (tmp_path / "film" / "output").mkdir(parents=True); (tmp_path / "film" / "a.txt").write_text("a"); (tmp_path / "film" / "output" / "b.txt").write_text("b"); monkeypatch.chdir(tmp_path / "film"); p, n, _ = backup(".", tmp_path / "x.zip"); assert n == 1 and sorted(zipfile.ZipFile(p).namelist()) == ["film/CHECKSUMS.sha256", "film/a.txt"]
