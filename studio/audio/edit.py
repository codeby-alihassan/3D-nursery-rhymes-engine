"""Edits a finished song before it becomes a film: silence at the ends, length, loudness, a clean ending.

A song is only shortened or lengthened where the music before and after the join is alike, on a bar line and between two
sung words, so that the cut is not heard. The original file is never changed."""
import numpy as np
from .io import SR, load, resample, save
from .voice import limit, loudness, true_peak


def trim(x, sr=SR, db=-48., lead=.12, tail=.7):
    """Cuts silence before the first and after the last sound. Returns (samples, seconds removed at the start)."""
    n = sr // 100; m = np.abs(x).max(1) if x.ndim == 2 else np.abs(x); k = len(m) // n
    if not k:
        return x, 0.
    r = m[:k * n].reshape(k, n).max(1); on = np.flatnonzero(r > np.percentile(r, 99) * 10 ** (db / 20))
    if not len(on):
        raise RuntimeError("this recording is silent")
    a, b = max(on[0] * n - int(lead * sr), 0), min((on[-1] + 1) * n + int(tail * sr), len(x)); return x[a:b], a / sr


def prints(x, beats, sr=SR):
    """What every beat sounds like (tone colour and harmony), one column of length 1 per beat."""
    from .analysis import HOP, SR as AR, chroma, mel_bank, spectrum
    S = spectrum(resample(x.mean(1) if x.ndim == 2 else x, sr, AR)); fr = np.clip((np.asarray(beats) * AR / HOP).astype(int), 0, S.shape[1] - 1); F = np.concatenate([np.log1p(30 * mel_bank(24) @ S), 2 * chroma(S)]); X = np.stack([F[:, i:max(j, i + 1)].mean(1) for i, j in zip(fr, np.r_[fr[1:], S.shape[1]])], 1)
    X = (X - X.mean(1, keepdims=True)) / (X.std(1, keepdims=True) + 1e-6); return X / (np.linalg.norm(X, axis=0) + 1e-6)


def joins(X, song, shortest, longest, keep=8):
    """Places i < j (beats on bar lines) where the music can go from i straight to j, or back from j to i. Returns [(quality, i, j)], best first.
    keep: so many beats at the start and the end are never touched."""
    n = X.shape[1]; B = np.asarray(song["beats"]); bars = [i for i in range(song.get("downbeat", 0), n, 4) if keep <= i <= n - keep]; V = song.get("vocals", []); per = 60 / song["bpm"]; W = np.arange(-4, 4); out = []
    sung = {i: any(a + .06 < B[i] < b - .06 for a, b in V) for i in bars}
    for i in bars:
        for j in bars:
            if shortest <= (j - i) * per <= longest and j + 4 <= n:
                out.append((float((X[:, i + W] * X[:, j + W]).sum(0).mean()) - .25 * sung[i] - .25 * sung[j] + .06 * ((j - i) % 16 == 0), i, j))      # whole phrases first
    return sorted(out, reverse=True)


def pieces(x, song, seconds, sr=SR, least=.35):
    """Which parts of the song to play, in order, so that it lasts about `seconds`: [(start, end)] in seconds. Raises an error if no good join exists."""
    B, per, have = np.asarray(song["beats"]), 60 / song["bpm"], song["duration"]; L = [(0., have)]
    if abs(have - seconds) < 4 * per:
        return L
    X = prints(x, B, sr); bar = 4 * per
    if seconds < have:
        need = have - seconds; one = joins(X, song, need - 2 * bar, need + 2 * bar)
        if one and one[0][0] >= .55:                                    # one cut is enough
            _, i, j = max(one[:12], key=lambda q: q[0] - .04 * abs((q[2] - q[1]) * per - need) / bar); return [(0., B[i]), (B[j], have)]
        two = [q for q in joins(X, song, 2 * bar, need) if q[0] >= least][:160]; best = max(((p[0] + q[0]) / 2 - .05 * abs((p[2] - p[1] + q[2] - q[1]) * per - need) / bar, *p[1:], *q[1:]) for p in two for q in two if q[1] >= p[2] + 8) if any(q[1] >= p[2] + 8 for p in two for q in two) else None
        if best and abs((best[2] - best[1] + best[4] - best[3]) * per - need) < 6 * bar:
            _, i, j, k, l = best; return [(0., B[i]), (B[j], B[k]), (B[l], have)]
        if one and one[0][0] >= least:
            return [(0., B[one[0][1]]), (B[one[0][2]], have)]
        raise RuntimeError(f"no clean cut brings this song to {seconds:.0f} s; it stays at {have:.0f} s")
    more = seconds - have; R = [q for q in joins(X, song, 4 * bar, max(more + 2 * bar, 5 * bar)) if q[0] >= max(least, .5)]
    if not R:
        raise RuntimeError(f"no passage of this song can be repeated cleanly; it stays at {have:.0f} s")
    _, i, j = max(R[:20], key=lambda q: q[0] - .03 * abs((q[2] - q[1]) * per - more) / bar); again = max(int(round(more / ((j - i) * per))), 1); return [(0., B[j])] + [(B[i], B[j])] * (again - 1) + [(B[i], have)]


def splice(x, parts, sr=SR, fade=.040, seek=.012):
    """Plays parts of a song one after the other. Every join is moved by up to 12 ms to where the two waves fit best, then blended."""
    x = x if x.ndim == 2 else np.stack([x, x], 1); h = int(fade * sr / 2); m = np.pad(x.mean(1), h); cut = lambda i: m[i:i + 2 * h]; out, end = [], None
    for a, b in parts:
        i, j = int(round(a * sr)), min(int(round(b * sr)), len(x))
        if end is not None and i > h:
            D = np.arange(-int(seek * sr), int(seek * sr) + 1, 4); ref = cut(end); D = [d for d in D if h <= i + d <= len(x) - h] or [0]; c = [float(ref @ cut(i + d)) / (np.linalg.norm(ref) * np.linalg.norm(cut(i + d)) + 1e-9) for d in D]; i += int(D[int(np.argmax(c))]); r = max(max(c), 0.); u = np.linspace(0, 1, 2 * h)[:, None]
            P = np.pad(x, ((h, h), (0, 0))); left, right = P[end:end + 2 * h], P[i:i + 2 * h]; g = 1 / np.sqrt(u ** 2 + (1 - u) ** 2 + 2 * r * u * (1 - u)); out[-1] = out[-1][:-h]; out += [(left * (1 - u) + right * u) * g, x[i + h:j]]      # as loud in the middle of the blend as on both sides
        else:
            out.append(x[i:j])
        end = j
    return np.concatenate(out).astype(np.float32)


def ending(x, sr=SR, seconds=2.5, force=False):
    """Fades the end out if the recording stops abruptly (or always, with force)."""
    n = int(.25 * sr); last, body = np.sqrt((x[-n:] ** 2).mean()), np.sqrt((x ** 2).mean()) + 1e-9
    if not force and last < .12 * body:
        return x, False
    k = min(int(seconds * sr), len(x)); y = x.copy(); y[-k:] *= (np.cos(np.linspace(0, np.pi, k)) * .5 + .5)[:, None] ** 1.3; return y, True


def level(x, lufs=None, ceiling=None, tol=.8):
    """Loudness of a finished film. A song that is already within `tol` keeps its level; peaks are held below the ceiling. Returns (samples, change in dB)."""
    from ..core.config import load as settings
    w = settings()["export"]; lufs = w["lufs"] if lufs is None else lufs; ceiling = w["true_peak"] - .2 if ceiling is None else ceiling; L = loudness(x); g = 0. if abs(L - lufs) <= tol else lufs - L; go = lambda k: limit(x * 10 ** (k / 20), ceiling); y = go(g) if g or true_peak(x) > ceiling + .2 else x
    for _ in range(2):                        # holding the peaks costs loudness: give back up to 3 dB of it
        if g > 0 and lufs - loudness(y) > tol:
            g += min(lufs - loudness(y), 1.5); y = go(g)
    return y.astype(np.float32), round(float(g), 2)


def prepare(song, out, seconds=None, trims=True, levels=True, fade=False, analysis=None, log=print):
    """Writes the edited song as a 24-bit file and returns what was done. analysis: of the original, if there is one already (only needed to change the length)."""
    from .analysis import analyse
    x = load(song, mono=False); had = len(x) / SR; rep = dict(source=str(song), seconds_before=round(had, 2), done=[]); note = lambda t: (rep["done"].append(t), log(f"  {t}"))
    if trims:
        y, a = trim(x)
        if (len(x) - len(y)) / SR > .4:
            note(f"cut {a:.1f} s of silence at the start and {(len(x) - len(y)) / SR - a:.1f} s at the end"); x, analysis = y, None
    if seconds:
        A = analysis or analyse(x)
        try:
            P = pieces(x, A, seconds)
            if len(P) > 1:
                n = len(x) / SR; x = splice(x, P); rep["parts"] = [[round(float(a), 2), round(float(b), 2)] for a, b in P]; note(f"{'shortened' if seconds < n else 'lengthened'} from {n:.0f} to {len(x) / SR:.0f} s with {len(P) - 1} join(s) on bar lines")
        except RuntimeError as e:
            note(str(e))
    x, faded = ending(x, force=fade); note("faded the ending out") if faded else None
    if levels:
        x, g = level(x); note(f"loudness changed by {g:+.1f} dB") if g else None
    save(out, x); rep.update(file=str(out), seconds=round(len(x) / SR, 2)); rep["done"] or note("the song needed no editing"); return rep
