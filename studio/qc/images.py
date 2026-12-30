"""Checks on rendered frames. They look at pixels only, so they also work on footage from elsewhere."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from scipy.ndimage import median_filter
from . import check, found


def measure(path):
    """Small numeric description of one frame."""
    try:
        im = Image.open(path); im.load(); im = im.convert("RGB")
    except (OSError, SyntaxError, ValueError):
        return None
    full = np.asarray(im, np.float32); s = np.asarray(im.resize((192, 108), Image.BOX), np.float32); g = s @ np.array([.2126, .7152, .0722], np.float32); h = im.height // 2; w = im.width // 2; L = full @ np.array([.2126, .7152, .0722], np.float32); lap = np.abs(4 * L[1:-1, 1:-1] - L[:-2, 1:-1] - L[2:, 1:-1] - L[1:-1, :-2] - L[1:-1, 2:]); m = L[::1, ::1]; med = median_filter(m[: m.shape[0] // 2 * 2, : m.shape[1] // 2 * 2], 5) if im.width <= 700 else median_filter(np.asarray(im.convert("L"), np.float32)[::1, ::1], 5); spots = int(((m[: med.shape[0], : med.shape[1]] - med) > 90).sum())
    return dict(size=im.size, small=s, grey=g, mean=float(g.mean()), std=float(g.std()), white=float((full.min(2) >= 254).mean()), dark=float((g < 8).mean()), sharp=float(np.percentile(lap, 97)), grain=float(np.median(lap)), spots=spots / (L.size / 1e6), colour=float((s.max(2) - s.min(2)).mean()))


def measure_all(paths, threads=4):
    with ThreadPoolExecutor(threads) as ex:
        return list(ex.map(measure, paths))


@check("frames complete", "render", "missing, damaged or wrongly sized frame files")
def complete(M, shot="", size=None):
    bad = [i for i, m in enumerate(M) if m is None or (size and tuple(m["size"]) != tuple(size))]; return found("frames complete", bad, f"{len(bad)} damaged or wrong size" if bad else f"{len(M)} frames", shot, bad)


@check("not blank", "render", "black, white or empty frames")
def blank(M, shot="", allow=()):
    bad = [i for i, m in enumerate(M) if m and i not in allow and (m["mean"] < 7 or m["mean"] > 248 or m["std"] < 4)]; return found("not blank", bad, f"{len(bad)} blank frames" if bad else "", shot, bad)


@check("not frozen", "render", "the picture stands still")
def frozen(M, shot="", run=5, tol=.10):
    d = np.array([np.abs(a["small"] - b["small"]).mean() if a and b else 9. for a, b in zip(M, M[1:])]); bad, k = [], 0
    for i, x in enumerate(d):
        k = k + 1 if x < tol else 0
        if k >= run:
            bad += [i + 1] if k > run else list(range(i + 2 - run, i + 2))
    return found("not frozen", bad, f"no movement for {len(bad) + 1} frames" if bad else f"smallest change {d.min():.2f}" if len(d) else "", shot, bad)


@check("no flicker", "render", "single frames that jump out: flashes, lost objects, light glitches")
def flicker(M, shot="", ratio=2.6, least=1.6):
    D = lambda a, b: float(np.abs(a["small"] - b["small"]).mean()); bad = []; worst = 0.
    for i in range(1, len(M) - 1):
        if M[i - 1] and M[i] and M[i + 1]:
            a, b, c = D(M[i - 1], M[i]), D(M[i], M[i + 1]), D(M[i - 1], M[i + 1]); q = min(a, b) / (c + .35); worst = max(worst, q)
            if min(a, b) > least and q > ratio:
                bad.append(i)
    return found("no flicker", bad, f"frame stands out from both neighbours (x{worst:.1f})" if bad else f"worst x{worst:.1f}", shot, bad)


@check("steady light", "render", "brightness jumps inside a shot")
def light_jump(M, shot="", step=7., allow=()):
    m = np.array([x["mean"] if x else np.nan for x in M]); d = np.abs(np.diff(m)); bad = [i + 1 for i, x in enumerate(d) if x > step and i + 1 not in allow]; return found("steady light", bad, f"brightness jumps by {np.nanmax(d):.0f}" if bad else "", shot, bad)


@check("well exposed", "render", "too dark, too bright, burnt-out or colourless pictures")
def exposure(M, shot="", night=False):
    bad, why = [], set()
    for i, m in enumerate(M):
        if m:
            w = [n for n, c in (("too dark", m["mean"] < (14 if night else 48) or m["dark"] > (.55 if night else .22)), ("too bright", m["mean"] > 222), ("burnt-out areas", m["white"] > .10), ("no colour", m["colour"] < 9)) if c]
            if w:
                bad.append(i); why |= set(w)
    return found("well exposed", bad, ", ".join(sorted(why)) or f"average brightness {np.mean([m['mean'] for m in M if m]):.0f} of 255", shot, bad)


@check("clean picture", "render", "render noise and stray bright dots")
def noise(M, shot="", grain=6.5, spots=260):
    bad = [i for i, m in enumerate(M) if m and (m["grain"] > grain or m["spots"] > spots)]; g = max([m["grain"] for m in M if m] or [0]); s = max([m["spots"] for m in M if m] or [0]); return found("clean picture", bad, f"grain {g:.1f} (limit {grain}), bright dots {s:.0f} per megapixel (limit {spots})", shot, bad)


@check("sharp picture", "render", "the whole picture is out of focus")
def sharp(M, shot="", least=7.):
    bad = [i for i, m in enumerate(M) if m and m["sharp"] < least]; return found("sharp picture", bad, f"edge strength {min([m['sharp'] for m in M if m] or [0]):.0f} (at least {least:.0f})", shot, bad)


def all_checks(paths, shot="", size=None, night=False, sparse=False, allow=()):
    """Every image check on one shot. sparse: the frames are samples, not neighbours."""
    M = measure_all(paths); out = [complete(M, shot, size), blank(M, shot, allow), exposure(M, shot, night), noise(M, shot), sharp(M, shot)]; return out + ([] if sparse or len(M) < 4 else [frozen(M, shot), flicker(M, shot), light_jump(M, shot, allow=allow)]), M


def contact_sheet(items, path, cols=6, w=320, marks=()):
    """items: [(label, image path)]. marks: labels to frame in red."""
    from PIL import ImageDraw
    from ..render.composite import _font
    if not items:
        return None
    a = Image.open(items[0][1]); h = int(w * a.height / a.width); rows = -(-len(items) // cols); S = Image.new("RGB", (cols * (w + 8) + 8, rows * (h + 30) + 8), "#20242c"); d = ImageDraw.Draw(S); f = _font(15)
    for k, (t, p) in enumerate(items):
        x, y = 8 + (k % cols) * (w + 8), 8 + (k // cols) * (h + 30)
        try:
            S.paste(Image.open(p).convert("RGB").resize((w, h), Image.LANCZOS), (x, y))
        except OSError:
            d.rectangle((x, y, x + w, y + h), fill="#5a1f1f")
        bad = t in marks; d.rectangle((x - 2, y - 2, x + w + 1, y + h + 1), outline="#ff4a4a", width=3) if bad else None; d.text((x + 2, y + h + 1), t + ("  CHECK" if bad else ""), "#ff8a8a" if bad else "#e8ecf2", font=f)
    S.save(path); return path
