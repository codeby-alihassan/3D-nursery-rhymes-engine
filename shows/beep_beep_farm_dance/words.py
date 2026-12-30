"""The sung words of "Beep Beep Farm Dance" with their times in seconds, from the beat map measured for the first film."""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent; OLD = HERE.parents[1] / "legacy" / "beep-beep-farm-dance"; SONG = OLD / "audio" / "Beep Beep Farmbeat.mp3"


def words():
    """[(word, start, end)]: a phrase of several words shares its time; nothing is held longer than a beat and a half."""
    s = importlib.util.spec_from_file_location("timing", OLD / "scripts" / "bb" / "timing.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); L = [q for q in m.LYRICS]; out = []
    for (b, t), (e, _) in zip(L, L[1:] + [(L[-1][0] + 1.5, "")]):
        w = [x for x in t.split() if x != "*"]; e = min(e, b + 1.5)
        out += [(x, round(m.b2t(b + (e - b) * k / len(w)), 3), round(m.b2t(b + (e - b) * (k + .92) / len(w)), 3)) for k, x in enumerate(w)]
    return out


def main():
    from studio.audio.analysis import analyse
    r = analyse(str(SONG)); r["words"] = words(); p = HERE / "analysis.json"; p.write_text(json.dumps(r, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))); print(f"saved {p}: {len(r['words'])} words")


if __name__ == "__main__":
    main()
