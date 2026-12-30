"""Voice processing chain: clean, shape, correct and level a recording. Every step is a plain function on samples."""
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter1d, uniform_filter1d
from scipy.signal import butter, istft, lfilter, sosfilt, stft
from .io import SR


def denoise(x, sr=SR, strength=1., noise=None, floor_db=-22):
    """Spectral gate. Learns the noise from a quiet passage (or from `noise`, a sample of the room)."""
    f, t, Z = stft(x, sr, nperseg=2048, noverlap=1536); M = np.abs(Z)
    if noise is not None:
        N = np.abs(stft(noise, sr, nperseg=2048, noverlap=1536)[2]).mean(1)
    else:
        e = M.sum(0); q = e <= np.percentile(e, 12); N = M[:, q].mean(1)
    G = np.clip(1 - strength * 1.8 * N[:, None] / (gaussian_filter(M, (1, 1)) + 1e-9), 10 ** (floor_db / 20), 1); G = gaussian_filter(G, (1.5, 1.5)); y = istft(Z * G, sr, nperseg=2048, noverlap=1536)[1]; return np.resize(y, len(x)).astype(np.float32) if len(y) < len(x) else y[:len(x)].astype(np.float32)


def highpass(x, hz=90, sr=SR): return sosfilt(butter(4, hz, "high", fs=sr, output="sos"), x, axis=0).astype(np.float32)
def lowpass(x, hz=16000, sr=SR): return sosfilt(butter(4, hz, "low", fs=sr, output="sos"), x, axis=0).astype(np.float32)


def eq(x, bands, sr=SR):
    """bands: [(kind, hz, gain_db, q)] with kind bell, low or high."""
    for kind, hz, g, q in bands:
        A = 10 ** (g / 40); w = 2 * np.pi * hz / sr; c, s = np.cos(w), np.sin(w); al = s / (2 * q)
        if kind == "bell":
            b, a = [1 + al * A, -2 * c, 1 - al * A], [1 + al / A, -2 * c, 1 - al / A]
        else:
            k = 2 * np.sqrt(A) * al; m = 1 if kind == "low" else -1; b = [A * ((A + 1) - m * (A - 1) * c + k), m * 2 * A * ((A - 1) - m * (A + 1) * c), A * ((A + 1) - m * (A - 1) * c - k)]; a = [(A + 1) + m * (A - 1) * c + k, -m * 2 * ((A - 1) + m * (A + 1) * c), (A + 1) + m * (A - 1) * c - k]
        x = lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0)
    return x.astype(np.float32)


def _env(x, sr, attack, release):
    from numpy import exp
    e = np.abs(x) if x.ndim == 1 else np.abs(x).max(1); h = 32; n = len(e) // h + 1; p = np.pad(e, (0, n * h - len(e))).reshape(n, h).max(1); a, r = exp(-h / (sr * attack)), exp(-h / (sr * release)); out = np.empty(n); q = 0.
    for i, v in enumerate(p):
        k = a if v > q else r; q = k * q + (1 - k) * v; out[i] = q
    return np.interp(np.arange(len(e)), np.arange(n) * h + h / 2, out)


def compress(x, threshold=-20, ratio=3., attack=.008, release=.14, knee=6., makeup=None, sr=SR):
    L = 20 * np.log10(_env(x, sr, attack, release) + 1e-7); o = L - threshold; g = np.where(o < -knee / 2, 0, np.where(o > knee / 2, o * (1 / ratio - 1), (1 / ratio - 1) * (o + knee / 2) ** 2 / (2 * knee))); mk = -threshold * (1 - 1 / ratio) * .35 if makeup is None else makeup; k = 10 ** ((g + mk) / 20); return (x * (k if x.ndim == 1 else k[:, None])).astype(np.float32)


def deess(x, hz=5500, threshold=-30, amount=.6, sr=SR):
    s = sosfilt(butter(2, hz, "high", fs=sr, output="sos"), x, axis=0); L = 20 * np.log10(_env(s, sr, .002, .05) + 1e-7); k = 1 - amount * np.clip((L - threshold) / 12, 0, 1); return (x - s * (1 - (k if x.ndim == 1 else k[:, None]))).astype(np.float32)


def loudness(x, sr=SR):
    import pyloudnorm
    return float(pyloudnorm.Meter(sr).integrated_loudness(x.astype(np.float64)))


def true_peak(x):
    from scipy.signal import resample_poly
    return float(20 * np.log10(np.abs(resample_poly(x, 4, 1, axis=0)).max() + 1e-9))


def limit(x, ceiling=-1.2, look=.004, release=.08, sr=SR):
    """Look-ahead limiter working on the four-times oversampled peak."""
    from scipy.signal import resample_poly
    c = 10 ** (ceiling / 20); u = np.abs(resample_poly(x, 4, 1, axis=0)); u = (u if u.ndim == 1 else u.max(1))[:len(x) * 4].reshape(-1, 4).max(1); n = int(look * sr); need = np.minimum(1, c / (maximum_filter1d(u, 2 * n + 1) + 1e-9)); d = np.exp(-1 / (release * sr)); g = np.empty_like(need); q = 1.
    step = 16; m = need[:len(need) // step * step].reshape(-1, step).min(1); dd = d ** step; out = np.empty(len(m))
    for i, v in enumerate(m):
        q = min(v, 1 - (1 - q) * dd); out[i] = q
    g = np.interp(np.arange(len(x)), np.arange(len(m)) * step + step / 2, out); g = np.minimum(uniform_filter1d(g, n), g if False else 1); g = np.minimum(g, need); return (x * (g if x.ndim == 1 else g[:, None])).astype(np.float32)


def normalise(x, lufs=-16., ceiling=-1.2, sr=SR):
    for _ in range(3):
        L = loudness(x, sr)
        if not np.isfinite(L) or abs(L - lufs) < .15:
            break
        x = limit(x * 10 ** ((lufs - L) / 20), ceiling, sr=sr)
    return x.astype(np.float32)


def tune(x, sr=SR, scale=(0, 2, 4, 5, 7, 9, 11), key=0, strength=.8, notes=None, formant=1., speed=.04):
    """Pitch correction. Pulls the sung pitch to the nearest note of a key (0 = C) or to notes=[(start, end, midi)]."""
    import pyworld as pw
    y = x.astype(np.float64); f0, t = pw.harvest(y, sr, f0_floor=70, f0_ceil=1000, frame_period=5.); sp = pw.cheaptrick(y, f0, t, sr); ap = pw.d4c(y, f0, t, sr); v = f0 > 0; m = np.zeros_like(f0); m[v] = 69 + 12 * np.log2(f0[v] / 440); goal = m.copy()
    if notes:
        for a, b, n in notes:
            goal[(t >= a) & (t < b) & v] = n
    else:
        al = np.array([k + key + 12 * o for o in range(11) for k in scale]); s = uniform_filter1d(np.where(v, m, np.nan_to_num(m)), 9); goal[v] = al[np.abs(al[None] - m[v][:, None]).argmin(1)]
    sh = np.where(v, (goal - m) * strength, 0); sh = uniform_filter1d(sh, max(int(speed / .005), 1)); f = np.where(v, 440 * 2 ** ((m + sh - 69) / 12), 0); return pw.synthesize(f, warp_formants(sp, formant), ap, sr, 5.)[:len(x)].astype(np.float32)


def warp_formants(sp, k):
    """k > 1 makes the vocal tract smaller (younger voice)."""
    if abs(k - 1) < 1e-3:
        return sp
    n = sp.shape[1]; i = np.clip(np.arange(n) / k, 0, n - 1); a = np.floor(i).astype(int); b = np.minimum(a + 1, n - 1); w = i - a; return np.ascontiguousarray(np.exp(np.log(sp[:, a]) * (1 - w) + np.log(sp[:, b]) * w))


def retime(x, anchors, sr=SR):
    """Timing correction without changing pitch. anchors: [(time now, time wanted)], in seconds."""
    import pyworld as pw
    y = x.astype(np.float64); f0, t = pw.harvest(y, sr, frame_period=5.); sp = pw.cheaptrick(y, f0, t, sr); ap = pw.d4c(y, f0, t, sr); a = np.array(sorted(anchors)); T = np.arange(0, a[-1, 1] + (len(x) / sr - a[-1, 0]), .005); src = np.interp(T, np.r_[0, a[:, 1], T[-1]], np.r_[0, a[:, 0], len(x) / sr]); i = np.clip((src / .005).astype(int), 0, len(f0) - 1); return pw.synthesize(np.ascontiguousarray(f0[i]), np.ascontiguousarray(sp[i]), np.ascontiguousarray(ap[i]), sr, 5.).astype(np.float32)


def separate(xs, sr=SR):
    """Splits a finished stereo mix into (voice, music). Uses position (voice is centred) and harmonic structure.
    A studio-grade split needs a neural model; see docs/AUDIO.md for the optional demucs hook."""
    from scipy.ndimage import median_filter
    L, R = (stft(xs[:, k], sr, nperseg=4096, noverlap=3072)[2] for k in (0, 1)); M, D = (L + R) / 2, (L - R) / 2; m, d = np.abs(M), np.abs(D); f = np.linspace(0, sr / 2, len(m)); centre = np.clip((m ** 2 - 1.5 * d ** 2) / (m ** 2 + 1e-12), 0, 1); H = median_filter(m, (1, 13)); P = median_filter(m, (17, 1)); tonal = H ** 2 / (H ** 2 + P ** 2 + 1e-12); band = np.clip((f - 120) / 80, 0, 1) * np.clip((11000 - f) / 3000, 0, 1); G = gaussian_filter(centre * (.35 + .65 * tonal), (1, 1)) * band[:, None]
    v = istft(M * G, sr, nperseg=4096, noverlap=3072)[1][:len(xs)]; v = np.pad(v, (0, len(xs) - len(v))); return v.astype(np.float32), (xs - v[:, None]).astype(np.float32)


CHAINS = dict(
    sung=dict(high=110, bands=[("bell", 300, -2.5, 1.), ("bell", 3200, 2.5, .9), ("high", 9000, 3., .7)], comp=(-22, 3.2), lufs=-17),
    spoken=dict(high=85, bands=[("bell", 250, -2., 1.), ("bell", 3800, 2., .8)], comp=(-24, 3.5), lufs=-18),
    natural=dict(high=70, bands=[], comp=(-18, 2.), lufs=-18))


def process(x, preset="sung", sr=SR, noise=True, tuning=None):
    """The whole chain in the usual order: clean, filter, tune, tone, dynamics, sibilance, level."""
    c = CHAINS[preset]; x = denoise(x, sr) if noise else x; x = highpass(x, c["high"], sr); x = tune(x, sr, **tuning) if tuning else x; x = eq(x, c["bands"], sr); x = compress(x, *c["comp"], sr=sr); return normalise(deess(x, sr=sr), c["lufs"], sr=sr)
