"""Mouth movement from timed sounds. Works for generated voices and for real recordings with known word times."""
import re
import numpy as np
from ..animation.performance import GROUPS

DIAL = GROUPS["mouth"]; _z = dict.fromkeys(DIAL, 0.)
V = lambda **k: np.array([{**_z, **k}[d] for d in DIAL])
VISEMES = dict(
    A=V(open=.88, wideM=.12, lower=.15), AE=V(open=.70, wideM=.45, upper=.2), E=V(open=.42, wideM=.42, lower=.15), I=V(open=.22, wideM=.75, upper=.30, lower=.20), O=V(open=.58, funnel=.72), U=V(open=.26, pucker=.45, funnel=.62), UH=V(open=.46, funnel=.10),
    R=V(open=.20, funnel=.45, pucker=.12), M=V(press=.55), F=V(tuck=.85, open=.10, upper=.25), TH=V(open=.16, tongue=.60, upper=.15), L=V(open=.32, tongue=.22, wideM=.12), S=V(open=.10, wideM=.45, upper=.35, lower=.35), SH=V(open=.14, funnel=.62, upper=.2, lower=.2), W=V(open=.14, pucker=.75, funnel=.35), K=V(open=.26, wideM=.15), H=V(open=.34), REST=V())
SOUND = {**dict.fromkeys("aɑɐʌ", "A"), "ʌ": "UH", "ɐ": "UH", "æ": "AE", "W": "A", "I": "A", **dict.fromkeys("ɛeA", "E"), **dict.fromkeys("iɪjᵻɨ", "I"), **dict.fromkeys("oɔOQYɒ", "O"), **dict.fromkeys("uʊ", "U"), **dict.fromkeys("əᵊ", "UH"), "ɜ": "R", "ɚ": "R", "ɹ": "R", **dict.fromkeys("mbp", "M"), **dict.fromkeys("fv", "F"), **dict.fromkeys("θð", "TH"), **dict.fromkeys("ltdnT", "L"), **dict.fromkeys("sz", "S"), **dict.fromkeys("ʃʒʧʤ", "SH"), "w": "W", **dict.fromkeys("kɡŋ", "K"), "h": "H"}
GLIDE = dict(I="I", A="I", O="U", W="U", Y="I", Q="U")               # second half of a double vowel
CLOSED = {"M", "F", "TH"}


def curves(timed, frames, fps=30, attack=.055, release=.09, strength=1.):
    """timed: [(sound, start, end)] in seconds. Returns (frames, dials + 1): mouth dials and how much the mouth is in use."""
    up = 4; n = frames * up; t = np.arange(n) / (fps * up); X = np.zeros((n, len(DIAL))); act = np.zeros(n); shut = np.zeros((n, len(DIAL))); sw = np.zeros(n); P = [(SOUND.get(c, "K"), c, a, b) for c, a, b, *_ in timed]
    for i, (vis, c, a, b) in enumerate(P):
        q = (t >= a - .02) & (t < b); tgt = VISEMES[vis]; u = np.clip((t[q] - a) / max(b - a, 1e-3), 0, 1)
        if c in GLIDE:
            k = np.clip((u - .55) / .4, 0, 1)[:, None]; X[q] = tgt * (1 - k) + VISEMES[GLIDE[c]] * k
        else:
            X[q] = tgt
        act[(t >= a - attack) & (t < b + release)] = 1.
        if vis in CLOSED:                                   # lips must really close, however short the sound is
            m, h = (a + b) / 2, max((b - a) / 2, .035); w = np.clip(1.6 - np.abs(t - m) / h, 0, 1); k = w > sw; shut[k] = tgt; sw = np.maximum(sw, w)
    g = lambda s: np.hanning(int(s * fps * up) | 1)[None] if False else np.hanning((int(s * fps * up) | 1) + 2)[1:-1]; k = g(.085); k /= k.sum(); S = np.stack([np.convolve(X[:, j], k, "same") for j in range(X.shape[1])], 1); S = S * (1 - sw[:, None]) + shut * sw[:, None]; k2 = g(.10); k2 /= k2.sum(); act = np.convolve(act, k2, "same"); M = np.c_[S * strength, act]; return M.reshape(frames, up, -1)[:, up // 2 - 1:up // 2 + 1].mean(1)


_LET = [("sh", "ʃ"), ("ch", "ʧ"), ("th", "θ"), ("ph", "f"), ("wh", "w"), ("ng", "ŋ"), ("ck", "k"), ("qu", "kw"), ("ee", "i"), ("ea", "i"), ("oo", "u"), ("ou", "W"), ("ow", "O"), ("oa", "O"), ("ay", "A"), ("ai", "A"), ("oi", "Y"), ("oy", "Y"), ("igh", "I"), ("a", "æ"), ("e", "ɛ"), ("i", "ɪ"), ("o", "ɑ"), ("u", "ʌ"), ("y", "i"), ("c", "k"), ("g", "ɡ"), ("j", "ʤ"), ("r", "ɹ"), ("x", "ks"), ("q", "k")]


def spell(word):
    """Rough sounds from spelling, used only if the pronunciation library is not installed."""
    w = re.sub("[^a-z]", "", word.lower()); w = w[:-1] if len(w) > 3 and w.endswith("e") and w[-2] not in "aeiou" else w; out, i = "", 0
    while i < len(w):
        for a, b in sorted(_LET, key=lambda q: -len(q[0])):
            if w.startswith(a, i):
                out += b; i += len(a); break
        else:
            out += w[i]; i += 1
    return out


def from_words(words, language="en"):
    """words: [(word, start, end)] from a lyric sheet or transcription. Vowels get most of the time."""
    from . import speech
    out = []
    for w, a, b in words:
        try:
            p = [c for c in speech.phonemes(w, "en-us" if language == "en" else language) if c not in speech.MARKS]
        except Exception:
            p = list(spell(w))
        if not p:
            continue
        k = np.array([3.2 if c in speech.VOWELS else 1. for c in p]); e = np.cumsum(k) / k.sum(); d = min(b - a, .16 * len(p) + .55); s = np.r_[0, e[:-1]]; out += [(c, a + d * x, a + d * y) for c, x, y in zip(p, s, e)]
    return out


def from_voice(audio, sr=48000):
    """Mouth movement straight from the sound, for any language and for songs whose words nobody could recognise: every syllable opens the mouth, bright vowels wide, dark ones round.
    audio: a song (stereo is better: the voice is separated first) or a voice alone. Returns [(sound, start, end)]."""
    from scipy.ndimage import gaussian_filter1d
    from scipy.signal import find_peaks, stft
    from .voice import separate
    x = np.asarray(audio, np.float32); x = separate(x, sr)[0] if x.ndim == 2 and np.abs(x[:, 0] - x[:, 1]).max() > 1e-3 else x if x.ndim == 1 else x.mean(1); f, t, Z = stft(x, sr, nperseg=2048, noverlap=2048 - sr // 100); A = np.abs(Z); q = (f > 180) & (f < 3400); e = gaussian_filter1d(np.log1p(60 * A[q].sum(0) / (np.percentile(A[q].sum(0), 97) + 1e-9)), 2.2)
    e = e / (np.percentile(e, 97) + 1e-9); first, second = (gaussian_filter1d((A[k] * f[k, None]).sum(0) / (A[k].sum(0) + 1e-9), 2) for k in ((f > 220) & (f < 1050), (f > 1050) & (f < 3200))); share = gaussian_filter1d(A[(f > 1050) & (f < 3200)].sum(0) / (A[q].sum(0) + 1e-9), 2); top, _ = find_peaks(e, height=.42, prominence=.05, distance=9); out = []
    if not len(top):
        return out
    lo_, hi_ = np.percentile(first[top], [30, 70]); s1, s2 = np.percentile(share[top], [35, 70])
    for i, k in enumerate(top):
        a = (top[i - 1] + int(np.argmin(e[top[i - 1]:k]))) if i else max(k - 14, 0); b = (k + int(np.argmin(e[k:top[i + 1]]))) if i + 1 < len(top) else min(k + 30, len(e) - 1); on = np.flatnonzero(e[a:b] > .30); a, b = (a + on[0], a + on[-1] + 1) if len(on) else (a, b); v = ("i" if first[k] < hi_ else "ɛ") if share[k] > s2 else ("u" if first[k] < lo_ else "o") if share[k] < s1 else ("ɑ" if first[k] > lo_ else "ə")
        if b - a < 5:
            continue
        shut = i and a - top[i - 1] > 3 and e[a] < .55 * e[k]; out += ([("m", float(t[a]), float(t[a]) + .05)] if shut else []) + [(v, float(t[a]) + (.05 if shut else 0.), min(float(t[b]), float(t[a]) + 1.6))]
    return out


def heard(voice, frames, fps=30, sr=48000):
    """Loudness of the voice band (180-4000 Hz) per frame on a logarithmic scale, close to what the ear follows."""
    from scipy.signal import stft
    x = np.asarray(voice, np.float32); x = x if x.ndim == 1 else x.mean(1); n = int(sr / fps); x = np.pad(x, (0, max(0, (frames + 2) * n - len(x)))); f, _, Z = stft(x, sr, nperseg=2048, noverlap=2048 - n); q = np.abs(Z)[(f >= 180) & (f < 4000)].sum(0)[:frames]; return np.log1p(200 * q / (np.percentile(q, 97) + 1e-9) * .3)


def envelope(voice, frames, fps=30, sr=48000):
    """Loudness per frame (0..1), to scale mouth opening or to check sync against the picture."""
    n = int(sr / fps); x = voice if voice.ndim == 1 else voice.mean(1); x = np.pad(x, (0, max(0, frames * n - len(x))))[:frames * n].reshape(frames, n); r = np.sqrt((x ** 2).mean(1)); return np.clip(r / (np.percentile(r, 97) + 1e-9), 0, 1)
