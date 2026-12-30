"""Automatic quality control. Each check returns findings; tests/test_qc.py proves every check on a good and a bad example."""
from dataclasses import asdict, dataclass, field

CHECKS = {}      # name -> (group, what it catches)


@dataclass
class Finding:
    check: str
    ok: bool
    detail: str = ""
    shot: str = ""
    frames: list = field(default_factory=list)      # frame numbers inside the shot
    level: str = "error"                            # error: must be fixed; review: a person should look

    def dict(self): return asdict(self)


def check(name, group, what):
    def deco(fn):
        CHECKS[name] = (group, what); fn.check = name; return fn
    return deco


def found(name, bad, detail="", shot="", frames=(), level="error"):
    return Finding(name, not bad, detail, shot, [int(f) for f in frames][:200], level)
