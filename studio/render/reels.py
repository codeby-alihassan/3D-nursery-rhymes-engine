"""Keeps finished pictures safe and brings them back. A cloud computer can disappear after hours of rendering; a reel is one small
file per shot that holds its finished frames, so that they can be stored elsewhere and the work goes on where it stopped.

    pack(job, folder)      writes <shot>_<key>.mkv and .json for every shot with new frames
    unpack(job, folder)    puts the frames of all fitting reels back into the output folder; frames that exist are kept

Reels are compressed as RGB at a quality where differences are not visible (or without any loss: lossless=True). The key in the
name is that of the job: a reel of an older version of a shot is never used."""
import json
import os
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from .engine import good_png

CODECS = {False: "-c:v libx264rgb -preset medium -crf 6 -g 30", True: "-c:v ffv1 -level 3 -g 1 -slices 4 -slicecrc 1"}


def reel_dir(job, folder=None): p = Path(folder) if folder else job.dir.parent / "reels"; p = p / job.show.slug / job.preset if folder else p / job.preset; p.mkdir(parents=True, exist_ok=True); return p


def _sizes(job, id): d = job.folder(id); return {str(i): (d / f"f_{i:05d}.png").stat().st_size for i in job.done(id)}


def _load(p):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return {}


def pack(job, folder=None, lossless=False, log=print):
    """Writes or refreshes the reel of every shot that has frames which are not in it yet. Returns [(file, frames, MB)] of the new ones."""
    out, D = [], reel_dir(job, folder); W, H = job.size
    for id in job.ids:
        now = _sizes(job, id); f = D / f"{id}_{job.keys[id]}.mkv"; old = _load(f.with_suffix(".json")) if f.exists() else {}; back = _load(job.folder(id) / "restored.json")
        if not now or old.get("frames") and all(now[i] in (old["frames"].get(i), back.get(i)) for i in now) and set(now) <= set(old["frames"]):
            continue
        t = f.with_name(f.stem + ".part.mkv"); p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(job.show.fps), "-i", "-", *CODECS[lossless].split(), str(t)], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            for i in sorted(now, key=int):
                p.stdin.write(Image.open(job.folder(id) / f"f_{int(i):05d}.png").convert("RGB").tobytes())
            p.stdin.close()
        except BrokenPipeError:
            pass
        e = p.stderr.read().decode(); p.wait()
        if p.returncode:
            t.unlink(missing_ok=True); raise RuntimeError(f"reel of shot {id} failed: {e[-600:]}")
        os.replace(t, f); f.with_suffix(".json").write_text(json.dumps(dict(shot=id, key=job.keys[id], preset=job.preset, size=[W, H], lossless=lossless, frames=now))); mb = f.stat().st_size / 1e6; out.append((f, len(now), round(mb, 1))); log(f"kept shot {id}: {len(now)} frames, {mb:.1f} MB")
    return out


def unpack(job, folder=None, log=print):
    """Restores frames that are missing in the output folder. Returns their number."""
    D = reel_dir(job, folder); W, H = job.size; n = 0
    for id in job.ids:
        f = D / f"{id}_{job.keys[id]}.mkv"; m = _load(f.with_suffix(".json")); need = set(job.missing(id)) & {int(i) for i in m.get("frames", {})}
        if not f.exists() or not need or m.get("size") != [W, H]:
            continue
        d = job.folder(id); back = _load(d / "restored.json"); p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(f), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE); k = 0
        for i in sorted(map(int, m["frames"])):
            b = p.stdout.read(W * H * 3)
            if len(b) < W * H * 3:
                break
            if i in need:
                t, q = d / f"tmp_restore_{os.getpid()}.png", d / f"f_{i:05d}.png"; Image.fromarray(np.frombuffer(b, np.uint8).reshape(H, W, 3)).save(t, compress_level=3)
                if good_png(t, job.size) and not q.exists():
                    os.replace(t, q); back[str(i)] = q.stat().st_size; k += 1
                t.unlink(missing_ok=True)
        p.stdout.close(); p.stderr.close(); p.wait(); (d / "restored.json").write_text(json.dumps(back)); n += k; log(f"restored shot {id}: {k} frames" + ("" if k == len(need) else f", {len(need) - k} could not be read and will be rendered again"))
    other = [p.name for p in sorted(D.glob("*.mkv")) if p.stem.split("_")[0] in job.ids and p.stem not in {f"{i}_{job.keys[i]}" for i in job.ids} and ".part" not in p.name]
    if other:
        log(f"{len(other)} reel(s) belong to other versions of these shots and were not used, e.g. {other[0]}")
    return n
