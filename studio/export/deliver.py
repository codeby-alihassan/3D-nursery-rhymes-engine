"""Turns finished frames and the sound mix into delivery files, and checks every file that leaves the studio."""
import json
import re
import shutil
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from ..core.config import load

BT709 = "-color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv"
FORMATS = {
    "youtube_1080p": dict(size=(1920, 1080), ext="mp4", v="-c:v libx264 -profile:v high -preset slow -crf 16 -maxrate 24M -bufsize 48M -bf 2 -pix_fmt yuv420p", a="-c:a aac -b:a 384k -ar 48000", gop=.5),
    "youtube_4k": dict(size=(3840, 2160), ext="mp4", v="-c:v libx264 -profile:v high -preset medium -crf 17 -maxrate 68M -bufsize 136M -bf 2 -pix_fmt yuv420p", a="-c:a aac -b:a 384k -ar 48000", gop=.5),
    "hevc_1080p": dict(size=(1920, 1080), ext="mp4", v="-c:v libx265 -preset medium -crf 19 -tag:v hvc1 -x265-params log-level=error -pix_fmt yuv420p10le", a="-c:a aac -b:a 320k -ar 48000", gop=2),
    "web_720p": dict(size=(1280, 720), ext="mp4", v="-c:v libx264 -preset slow -crf 21 -pix_fmt yuv420p", a="-c:a aac -b:a 192k -ar 48000", gop=2),
    "vertical_1080p": dict(size=(1080, 1920), ext="mp4", crop=True, v="-c:v libx264 -profile:v high -preset slow -crf 17 -pix_fmt yuv420p", a="-c:a aac -b:a 256k -ar 48000", gop=.5),
    "master": dict(size=None, ext="mov", v="-c:v prores_ks -profile:v 3 -vendor apl0 -pix_fmt yuv422p10le", a="-c:a pcm_s24le -ar 48000", gop=0)}
AUDIO = dict(wav="-c:a pcm_s24le", mp3="-c:a libmp3lame -b:a 320k", m4a="-c:a aac -b:a 320k", flac="-c:a flac")


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{Path(str(cmd[0])).name} failed: {r.stderr.strip()[-900:]}")
    return r


def film(job):
    """All frame files of a finished job in film order. Refuses to continue if any is missing."""
    out, miss = [], []
    for s in job.show.shots:
        a, n = job.show.frames(s); d = job.folder(s["id"]) if s["id"] in job.keys else None
        if d is None:
            raise RuntimeError("export needs every shot; this job covers only some")
        k = set(job.missing(s["id"])); miss += [(s["id"], i) for i in sorted(k)]; out += [d / f"f_{i:05d}.png" for i in range(n)]
    if miss:
        raise RuntimeError(f"{len(miss)} frames are not rendered yet, first: shot {miss[0][0]} frame {miss[0][1]}")
    return out


def encode(frames, audio, path, fmt="youtube_1080p", fps=30, size=None, finish=None, out_fps=None, title=None, log=None):
    """Stream frames (files) through the finisher into the encoder. The sound is trimmed or padded to the picture."""
    f = FORMATS[fmt]; path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); W, H = size or Image.open(frames[0]).size; vf = []
    if f.get("crop"):
        vf.append(f"crop=trunc(ih*{f['size'][0]}/{f['size'][1]}/2)*2:ih")
    if f["size"] and (W, H) != f["size"]:
        vf.append(f"scale={f['size'][0]}:{f['size'][1]}:flags=lanczos")
    if out_fps and out_fps != fps:
        vf.append(f"fps={out_fps}")
    r = out_fps or fps; vf += ["scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int", "format=" + re.search(r"-pix_fmt (\S+)", f["v"])[1], "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"]; tmp = path.with_name(path.stem + ".part" + path.suffix); secs = len(frames) / fps
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"] + (["-i", str(audio)] if audio else []) + ["-vf", ",".join(vf)] + f["v"].split() + BT709.split() + (["-g", str(int(r * f["gop"]) or 15)] if f["gop"] else []) + (f["a"].split() + ["-af", f"apad,atrim=0:{secs:.6f}", "-map", "0:v", "-map", "1:a"] if audio else ["-an"]) + ["-r", str(r), "-t", f"{secs:.6f}"] + (["-movflags", "+faststart+write_colr"] if path.suffix in (".mp4", ".mov") else []) + (["-metadata", f"title={title}"] if title else []) + [str(tmp)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i, q in enumerate(frames):
            im = Image.open(q); im = finish(im, i) if finish else im.convert("RGB"); p.stdin.write(im.tobytes())
            if log and i % 300 == 299:
                log(f"{i + 1}/{len(frames)} frames encoded")
        p.stdin.close()
    except BrokenPipeError:
        pass
    e = p.stderr.read().decode(); p.wait()
    if p.returncode:
        raise RuntimeError(f"encoder failed: {e[-900:]}")
    tmp.replace(path); return path


def probe(path):
    d = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]).stdout); v = next((s for s in d["streams"] if s["codec_type"] == "video"), None); a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None); return d["format"], v, a


def validate(path, seconds=None, fps=None, size=None, sound=True, lufs=None, peak=None, max_mb=None, fmt=None):
    """Checks a delivery file by really decoding it. Returns [(ok, check, detail)]."""
    w = load()["export"]; lufs = w["lufs"] if lufs is None else lufs; peak = w["true_peak"] if peak is None else peak; path = Path(path); out = []; add = lambda ok, n, d: out.append((bool(ok), n, str(d))); add(path.exists() and path.stat().st_size > 10000, "file exists", f"{path.stat().st_size / 1e6:.1f} MB" if path.exists() else "missing")
    if not out[-1][0]:
        return out
    try:
        f, v, a = probe(path)
    except RuntimeError as e:
        add(False, "file can be read", e); return out
    want = FORMATS.get(fmt, {}).get("size") or size
    if v is None:
        add(False, "has a picture", "no video stream"); return out
    dur = float(v.get("duration") or f["duration"]); n, d = map(int, v["avg_frame_rate"].split("/")); rate = n / max(d, 1); add(not want or (v["width"], v["height"]) == tuple(want), "picture size", f"{v['width']}x{v['height']}"); add(not fps or abs(rate - fps) < .01, "frame rate", f"{rate:.3f}"); add(not seconds or abs(dur - seconds) < 1.5 / rate, "length", f"{dur:.3f} s" + (f", expected {seconds:.3f}" if seconds else "")); add(v.get("color_space") == "bt709" and v.get("color_range", "tv") == "tv", "colour labels", f"{v.get('color_space')}, {v.get('color_range')}"); add(v["codec_name"] != "h264" or v["pix_fmt"] == "yuv420p", "plays everywhere", f"{v['codec_name']} {v['pix_fmt']}")
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v", "-f", "null", "-", "-progress", "pipe:1"], capture_output=True, text=True); k = [int(x) for x in re.findall(r"frame=(\d+)", r.stdout)]; full = round(dur * rate); add(not r.stderr.strip() and k and abs(k[-1] - full) <= 1, "every frame decodes", f"{k[-1] if k else 0} of {full}" + (f"; {r.stderr.strip()[:160]}" if r.stderr.strip() else ""))
    if sound:
        add(a is not None, "has sound", a["codec_name"] + f" {a['sample_rate']} Hz, {a['channels']} channels" if a else "no audio stream")
        if a:
            add(a["sample_rate"] == "48000" and a["channels"] == 2, "sound format", f"{a['sample_rate']} Hz, {a['channels']} ch"); ad = float(a.get("duration") or f["duration"]); add(abs(ad - dur) < .06, "sound as long as picture", f"{ad:.3f} s against {dur:.3f} s"); add(abs(float(a.get("start_time", 0)) - float(v.get("start_time", 0))) < .025, "sound starts with picture", f"{float(a.get('start_time', 0)) - float(v.get('start_time', 0)):+.3f} s"); I, tp = loudness(path); add(abs(I - lufs) <= 1.2, "loudness", f"{I:.1f} LUFS, target {lufs:.0f}"); add(tp <= peak + .3, "no overload", f"true peak {tp:.1f} dB")
    if path.suffix in (".mp4", ".mov"):
        add(fast_start(path), "starts playing while loading", "index at the front" if fast_start(path) else "index at the end")
    if max_mb:
        mb = path.stat().st_size / 1e6; add(mb <= max_mb, "file size", f"{mb:.1f} MB, limit {max_mb}")
    return out


def loudness(path):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-map", "0:a", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; e = e[e.rfind("Summary"):]; g = lambda p: float(re.search(p, e)[1]) if re.search(p, e) else -99.; return g(r"I:\s+(-?[\d.]+)"), g(r"Peak:\s+(-?[\d.]+)")


def fast_start(path):
    """True if the index (moov) comes before the media data (mdat)."""
    with open(path, "rb") as f:
        while True:
            h = f.read(8)
            if len(h) < 8:
                return False
            n, k = int.from_bytes(h[:4], "big"), h[4:]
            if k == b"moov":
                return True
            if k == b"mdat":
                return False
            f.seek((int.from_bytes(f.read(8), "big") - 16) if n == 1 else n - 8, 1)


def thumbnail(frame, path, text=None, size=(1280, 720), max_mb=2., at=(.5, .17), px=.17, punch=1.12):
    """Clear, bright cover picture with optional big lettering, below YouTube's 2 MB limit."""
    from PIL import ImageEnhance
    from ..render.composite import text_layer
    im = Image.open(frame).convert("RGB").resize(size, Image.LANCZOS); im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(punch)).enhance(1.05)
    if text:
        L = text_layer(size, text, px * size[1]); k = min(1, .94 * size[0] / L.width); L = L.resize((int(L.width * k), int(L.height * k)), Image.LANCZOS); im = im.convert("RGBA"); im.alpha_composite(L, (int(at[0] * size[0] - L.width / 2), int(at[1] * size[1] - L.height / 2))); im = im.convert("RGB")
    for q in range(94, 40, -6):
        im.save(path, quality=q, subsampling=0, optimize=True)
        if Path(path).stat().st_size < max_mb * 1e6:
            break
    return path


def audio_only(src, folder, name, kinds=("wav", "mp3")):
    out = []
    for k in kinds:
        p = Path(folder) / f"{name}.{k}"; run(["ffmpeg", "-v", "error", "-y", "-i", src, *AUDIO[k].split(), p]); out.append(p)
    return out


def deliver(job, formats=("youtube_1080p",), folder=None, out_fps=None, thumb=None, thumb_text=None, audio_kinds=(), log=print):
    """Make and check delivery files for a finished job. Writes delivery.json next to them. Returns the report."""
    from ..render.composite import Finisher
    show = job.show; frames = film(job); d = Path(folder or job.dir.parent / "delivery"); d.mkdir(parents=True, exist_ok=True); fin = Finisher(show); a = show.audio(); rep = dict(title=show.d.get("title"), preset=job.preset, frames=len(frames), files=[]); secs = len(frames) / show.fps
    for f in formats:
        p = d / f"{show.slug}_{f}{f'_{out_fps}fps' if out_fps else ''}.{FORMATS[f]['ext']}"; log(f"making {p.name}"); encode(frames, a, p, f, show.fps, show.size, fin, out_fps, show.d.get("title"), log); c = validate(p, secs, out_fps or show.fps, None if FORMATS[f]["size"] else show.size, bool(a), fmt=f); rep["files"].append(dict(file=p.name, format=f, mb=round(p.stat().st_size / 1e6, 1), ok=all(x[0] for x in c), checks=[dict(ok=x[0], check=x[1], detail=x[2]) for x in c])); log(f"{p.name}: " + ("all checks passed" if rep["files"][-1]["ok"] else "PROBLEM: " + "; ".join(f"{x[1]} ({x[2]})" for x in c if not x[0])))
    if thumb is not None:
        im = d / "thumb_frame.png"; fin2 = Finisher(show); fin2.titles = []; fin2(Image.open(frames[thumb]), min(thumb, len(frames) - 40)).save(im); t = thumbnail(im, d / f"{show.slug}_thumbnail.jpg", thumb_text); im.unlink(); rep["thumbnail"] = dict(file=t.name, kb=round(t.stat().st_size / 1e3))
    if audio_kinds and a:
        rep["audio"] = [p.name for p in audio_only(a, d, show.slug, audio_kinds)]
    rep["ok"] = all(f["ok"] for f in rep["files"]); (d / "delivery.json").write_text(json.dumps(rep, indent=1)); return rep


def backup(folder, path, skip=("output", "reels", "__pycache__", ".git", "cache", ".venv", ".pytest_cache"), max_mb=None):
    """Zip of a project folder that is read back and compared file by file. Returns (path, files, MB)."""
    import hashlib
    import zipfile
    folder, path = Path(folder).resolve(), Path(path); F = [f for f in sorted(folder.rglob("*")) if f.is_file() and not set(f.relative_to(folder).parts) & set(skip) and f.resolve() != path.resolve()]; path.parent.mkdir(parents=True, exist_ok=True); h = lambda b: hashlib.sha256(b).hexdigest(); sums = {}
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in F:
            b = f.read_bytes(); n = str(Path(folder.name) / f.relative_to(folder)); sums[n] = h(b); z.writestr(n, b)
        z.writestr(f"{folder.name}/CHECKSUMS.sha256", "".join(f"{v}  {k}\n" for k, v in sums.items()))
    with zipfile.ZipFile(path) as z:
        bad = [n for n, v in sums.items() if h(z.read(n)) != v]
    if bad:
        raise RuntimeError(f"backup damaged: {bad[:5]}")
    mb = path.stat().st_size / 1e6
    if max_mb and mb > max_mb:
        raise RuntimeError(f"backup is {mb:.0f} MB, over the limit of {max_mb}")
    return path, len(F), round(mb, 1)
