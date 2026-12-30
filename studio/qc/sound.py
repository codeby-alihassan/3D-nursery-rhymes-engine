"""Checks on the sound and on how picture and sound fit together."""
import numpy as np
from ..audio.io import SR, stereo
from ..core.config import load
from . import check, found


@check("loudness", "sound", "too quiet or too loud for YouTube")
def loud(x, target=None, tol=1.):
    target = load()["export"]["lufs"] if target is None else target
    from ..audio.voice import loudness
    v = loudness(x); return found("loudness", abs(v - target) > tol, f"{v:.1f} LUFS, target {target:.0f}")


@check("no overload", "sound", "peaks above full level and squared-off waves")
def overload(x, ceiling=-.9):
    from ..audio.voice import true_peak
    s = stereo(x); p = true_peak(s); m = np.abs(s).max(1); top = m >= max(m.max() * .9995, .5); run = np.flatnonzero(np.convolve(top, np.ones(4), "valid") >= 4); t = sorted({round(float(i) / SR, 1) for i in run}); return found("no overload", p > ceiling or len(t) > 0, f"true peak {p:.1f} dB" + (f", flattened peaks near {t[:6]} s" if t else ""))


@check("no gaps", "sound", "unexpected silence in the middle")
def gaps(x, longest=1.2, db=-52):
    s = stereo(x).mean(1); n = SR // 50; e = 20 * np.log10(np.sqrt((s[: len(s) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-9); q = e < db; a = np.flatnonzero(~q); q[: a[0]] = q[a[-1] + 1:] = False if len(a) else True; best = k = at = 0
    for i, z in enumerate(q):
        k = k + 1 if z else 0
        if k > best:
            best, at = k, i - k + 1
    return found("no gaps", best / 50 > longest or not len(a), f"{best / 50:.1f} s of silence at {at / 50:.1f} s" if best else "")


@check("no clicks", "sound", "clicks and dropouts from bad cuts")
def clicks(x, ratio=26.):
    s = stereo(x).mean(1).astype(np.float64); d = np.abs(np.diff(s, 2)); n = 480; m = len(d) // n; D = d[: m * n].reshape(m, n); pk = D.max(1); med = np.median(D, 1); around = np.maximum.reduce([np.roll(med, k) for k in (-2, -1, 0, 1, 2)]); bad = np.flatnonzero((pk > ratio * (around + 2e-4)) & (pk > .06) & ((D > pk[:, None] * .4).sum(1) <= 5)); t = [round(float(i) * n / SR, 2) for i in bad]; return found("no clicks", len(t) > 0, f"clicks near {t[:8]} s" if t else "", level="error")


@check("balanced", "sound", "one side louder, or a constant offset")
def balance(x):
    s = stereo(x); r = np.sqrt((s ** 2).mean(0)) + 1e-9; d = 20 * np.log10(r[0] / r[1]); o = float(np.abs(s.mean(0)).max()); return found("balanced", abs(d) > 2.5 or o > .01, f"left/right {d:+.1f} dB, offset {o:.4f}")


@check("sound fits picture", "sync", "sound and picture have different lengths")
def length(x, seconds, tol=.75):
    s = len(x) / SR; return found("sound fits picture", s < seconds - tol or s > seconds + tol, f"sound {s:.2f} s, picture {seconds:.2f} s")


@check("tempo matches", "sync", "the show clock does not follow the music")
def tempo(x, clock, tol=.045):
    """Compares the clock's beats with the attacks heard in the music."""
    from ..audio.analysis import onset_strength, spectrum
    s = stereo(x).mean(1); S = spectrum(s); o = onset_strength(S[0] if isinstance(S, tuple) else S); fps = len(o) / (len(s) / SR); T = np.arange(0, 100000); t = np.array([float(clock.time(b)) for b in range(int(max(clock.beat(len(s) / SR), 1)))]); t = t[(t > .2) & (t < len(s) / SR - .3)]; best = max(((o[np.clip(np.round((t + d) * fps).astype(int), 0, len(o) - 1)]).mean(), d) for d in np.arange(-.24, .241, .01)); off = best[1]; here = max(o[np.clip(np.round((t + d) * fps).astype(int), 0, len(o) - 1)].mean() for d in (-.02, 0, .02, .04)); drift = here / (o.mean() + 1e-9); return found("tempo matches", drift < 1.35 or abs(off - .02) > tol + .02, f"beats land {off * 1000:+.0f} ms from the attacks, strength x{drift:.1f}")


@check("mouth in sync", "sync", "lips move early, late or not at all")
def lips(opening, voice, fps=30, tol=2, margin=.06, least=.15):
    """opening: mouth opening per frame, or a list with one piece per shot. voice: the singing alone, likewise. Finds the shift that fits best, in frames.
    Each shot is judged against its own average, and a smile that is simply held while nobody sings does not count as singing."""
    from ..audio.lipsync import heard
    pieces = list(zip(opening, voice)) if isinstance(opening, (list, tuple)) else [(opening, voice)]; T = {k: [0., 0] for k in range(-15, 16)}; idle, silent = 0, 0
    for m, x in pieces:
        m = np.asarray(m, float); e = heard(x, len(m), fps); sung = np.convolve(e > .30 * max(e.max(), 1e-6), np.ones(9), "same") > 0; still = np.convolve(np.abs(np.gradient(m)) > .012, np.ones(5), "same") == 0; use = sung | ~still; silent += int((~sung).sum()); idle += int((~sung & (np.abs(np.gradient(m)) > .06)).sum())
        if use.sum() < 10:
            continue
        p, q = np.where(use, (m - m[use].mean()) / (m[use].std() + 1e-9), 0.), np.where(use, (e - e[use].mean()) / (e[use].std() + 1e-9), 0.); n = len(m)
        for k in T:
            u, w = (p[k:], q[:n - k]) if k >= 0 else (p[:k], q[-k:]); T[k][0] += float((u * w).sum()); T[k][1] += len(u)
    R = {k: s / n if n > 10 else -1. for k, (s, n) in T.items()}; k = max(R, key=R.get); here = max(R[i] for i in range(-tol, tol + 1)); chatter = silent > 15 and idle > .30 * silent; bad = here < least or chatter or (abs(k) > tol and R[k] - here > margin); return found("mouth in sync", bad, (f"lips move in {idle} of {silent} silent frames, " if chatter else "") + f"best fit at {k:+d} frames ({k / fps * 1000:+.0f} ms), agreement {R[k]:.2f}, in place {here:.2f}")


def all_checks(x, seconds=None, clock=None, target=None):
    return [loud(x, target), overload(x), gaps(x), clicks(x), balance(x)] + ([length(x, seconds)] if seconds else []) + ([tempo(x, clock)] if clock else [])
