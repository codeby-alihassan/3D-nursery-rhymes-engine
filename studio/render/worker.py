"""One render process. Start as many as you like, on any computer that sees the output folder:
    python -m studio.render.worker <show.json> --folder <show folder> --preset final --out <output/show/final>"""
import argparse
import json
import sys


def main(a=None):
    p = argparse.ArgumentParser(); p.add_argument("show"); p.add_argument("--folder"); p.add_argument("--preset", default="final"); p.add_argument("--out"); p.add_argument("--threads", type=int, default=0); p.add_argument("--device", default="auto"); p.add_argument("--shots"); p.add_argument("--frames"); p.add_argument("--stop-after", type=float); p.add_argument("--over", default="{}"); q = p.parse_args(a)
    import warnings
    warnings.simplefilter("ignore")
    from pathlib import Path
    from ..planning.show import Show
    from .engine import Job, work
    s = Show.load(q.show); s.folder = Path(q.folder) if q.folder else s.folder; n = work(Job(s, q.preset, q.out, q.shots.split(",") if q.shots else None, q.frames, **json.loads(q.over)), q.threads, q.device, q.stop_after); print(f"worker finished {n} frames", flush=True); return 0


if __name__ == "__main__":
    sys.exit(main())
