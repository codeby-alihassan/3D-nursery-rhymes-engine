"""Finds tempo, beats, bars, phrases, sections, energy and vocal entries in a finished song."""
import numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.signal import stft
from .io import load, resample

SR, HOP, WIN = 22050, 256, 2048


def spectrum(x, sr=SR):
    _, _, Z = stft(x, sr, nperseg=WIN, noverlap=WIN - HOP, boundary="zeros", padded=False); return np.abs(Z).astype(np.float32)


def mel_bank(n=64, sr=SR, lo=30, hi=10000):
    m = lambda f: 2595 * np.log10(1 + f / 700); inv = lambda q: 700 * (10 ** (q / 2595) - 1); e = inv(np.linspace(m(lo), m(hi), n + 2)); f = np.linspace(0, sr / 2, WIN // 2 + 1)
    return np.maximum(0, np.minimum((f[None] - e[:-2, None]) / (e[1:-1] - e[:-2])[:, None], (e[2:, None] - f[None]) / (e[2:] - e[1:-1])[:, None]))


def onset_strength(S):
    M = np.log1p(60 * (mel_bank() @ S)); d = np.maximum(M[:, 2:] - M[:, :-2], 0).mean(0); o = np.r_[0, d, 0]; o = np.maximum(o - gaussian_filter1d(o, 40), 0); return o / (o.std() + 1e-9)


def tempo(o, fps, lo=60, hi=200, prefer=120):
    """Beats per minute from the autocorrelation of the onset curve, with a mild preference for danceable tempi."""
    n = len(o); f = np.fft.rfft(o - o.mean(), 2 * n); ac = np.fft.irfft(np.abs(f) ** 2)[:n] / np.arange(n, 0, -1); bpm = np.arange(lo, hi, .1); lag = 60 * fps / bpm
    at = lambda k: np.interp(lag * k, np.arange(n), ac); s = at(1) + .5 * at(2) + .25 * at(4) + .15 * at(8); w = np.exp(-.5 * (np.log2(bpm / prefer) / .9) ** 2); b0 = bpm[np.argmax(s * w)]
    # fine tune with a long comb so that a two-minute song does not drift
    best, arg = -1, b0; t = np.arange(n) / fps
    for b in np.arange(b0 * .97, b0 * 1.03, .02):
        z = abs(np.sum(o * np.exp(-2j * np.pi * t * b / 60)))
        if z > best:
            best, arg = z, b
    return float(arg)


def beats(o, fps, bpm, tight=120.):
    """Dynamic-programming beat tracker: strong onsets, evenly spaced."""
    per = 60 * fps / bpm; n = len(o); C = gaussian_filter1d(o, per / 32); D = C.copy(); back = np.full(n, -1); rng = np.arange(-int(round(2 * per)), -int(round(per / 2)) + 1); pen = -tight * np.log(-rng / per) ** 2
    for i in range(int(2 * per) + 1, n):
        c = D[i + rng] + pen; k = int(np.argmax(c)); D[i] = C[i] + c[k]; back[i] = i + rng[k]
    e = n - int(per) + int(np.argmax(D[n - int(per):])); out = [e]
    while back[out[-1]] >= 0:
        out.append(back[out[-1]])
    q = np.array(out[::-1]); ref = []
    for i in q:                                     # sub-frame position from the local peak
        a, b = max(i - 3, 1), min(i + 4, n - 1); j = a + int(np.argmax(o[a:b])); d = o[j - 1] - 2 * o[j] + o[j + 1]; ref.append(j + (.5 * (o[j - 1] - o[j + 1]) / d if d < 0 else 0) if o[j] > .3 else i)
    return np.array(ref) / fps


def straight_grid(b):
    """Constant-tempo line through tracked beats. Returns (bpm, first beat, worst deviation in seconds)."""
    i = np.arange(len(b)); m, c = np.polyfit(i, b, 1); keep = np.abs(b - (m * i + c)) < .06
    for _ in range(3):
        if keep.sum() > 8:
            m, c = np.polyfit(i[keep], b[keep], 1); keep = np.abs(b - (m * i + c)) < .05
    r = b - (m * i + c); return 60 / m, c, float(np.percentile(np.abs(r), 90))


def chroma(S):
    f = np.linspace(0, SR / 2, S.shape[0]); C = np.zeros((12, S.shape[1])); ok = (f > 80) & (f < 2500); p = np.round(12 * np.log2(f[ok] / 440.)).astype(int) % 12
    np.add.at(C, p, S[ok] ** 1.0); return C / (np.linalg.norm(C, axis=0) + 1e-6)


def harmonic(S, k=17):
    H = median_filter(S, (1, k)); P = median_filter(S, (k, 1)); return S * H ** 2 / (H ** 2 + P ** 2 + 1e-9), S * P ** 2 / (H ** 2 + P ** 2 + 1e-9)


def vocal_curve(xs, fps):
    """How strongly a centred voice is present, from a stereo recording (mono works, less precisely)."""
    if xs.ndim == 2 and np.abs(xs[:, 0] - xs[:, 1]).max() > 1e-3:
        M, D = spectrum(xs.mean(1)), spectrum((xs[:, 0] - xs[:, 1]) / 2); V = np.maximum(M - 1.2 * D, 0)
    else:
        V = spectrum(xs if xs.ndim == 1 else xs[:, 0])
    H, _ = harmonic(V[:400]); f = np.linspace(0, SR / 2, S_ := V.shape[0])[:400]; band = (f > 250) & (f < 3800); v = np.sqrt((H[band] ** 2).mean(0)); v = gaussian_filter1d(v, .05 * fps); return v / (np.percentile(v, 95) + 1e-9)


def sections(F, bt, min_len=8, k=.6):
    """Boundaries (in beats) where the character of the music changes, found on a beat-by-beat similarity matrix."""
    X = (F - F.mean(1, keepdims=True)) / (F.std(1, keepdims=True) + 1e-6); X = X / (np.linalg.norm(X, axis=0) + 1e-6); R = X.T @ X; n = len(R); L = 8; g = np.arange(-L, L) + .5; G = np.exp(-(g / (L * .55)) ** 2); K = np.sign(g)[:, None] * np.sign(g)[None] * G[:, None] * G[None]
    P = np.pad(R, L, mode="reflect"); nov = np.array([(P[i:i + 2 * L, i:i + 2 * L] * K).sum() for i in range(n)]); nov = np.maximum(nov, 0) / (nov.max() + 1e-9); cut = [0]
    for i in np.argsort(-nov):
        if nov[i] < k * nov.mean() + .18:
            break
        if all(abs(i - c) >= min_len for c in cut) and n - i >= min_len / 2:
            cut.append(int(i))
    return sorted(cut), nov, R


def analyse(path_or_audio, bpm=None, sr=48000):
    """Full analysis as a plain dictionary (times in seconds, positions in beats). Takes a file or samples (sr is their rate)."""
    xs = resample(path_or_audio, sr, SR) if isinstance(path_or_audio, np.ndarray) else load(path_or_audio, SR, mono=False); x = xs.mean(1) if xs.ndim == 2 else xs; fps = SR / HOP; S = spectrum(x); o = onset_strength(S); b0 = tempo(o, fps) if bpm is None else bpm; b = beats(o, fps, b0); g_bpm, first, dev = straight_grid(b); steady = dev < .035
    if steady:                                       # studio music: trust the straight grid over single hits
        first -= np.floor(first / (60 / g_bpm)) * 60 / g_bpm; b = np.arange(first, len(x) / SR, 60 / g_bpm)
    fr = np.clip((b * fps).astype(int), 0, S.shape[1] - 1); at = lambda row: np.array([row[i:max(j, i + 1)].mean() for i, j in zip(fr, np.r_[fr[1:], S.shape[1]])]); mel = np.log1p(30 * mel_bank(24) @ S); Fm = np.stack([at(r) for r in mel]); Fc = np.stack([at(r) for r in chroma(S)])
    low = mel_bank(24)[:4] @ S; lowon = np.maximum(np.diff(np.log1p(40 * low), axis=1, prepend=0), 0).sum(0); acc = np.array([lowon[max(i - 3, 0):i + 5].max() for i in fr]); unit_ = Fc / (np.linalg.norm(Fc, axis=0) + 1e-6); pure = [np.mean([np.linalg.norm(unit_[:, i:i + 4].mean(1)) for i in range(k, len(b) - 3, 4)]) if len(b) > 8 else 0 for k in range(4)]; harm = np.r_[0, 1 - (Fc[:, 1:] * Fc[:, :-1]).sum(0) / (np.linalg.norm(Fc[:, 1:], axis=0) * np.linalg.norm(Fc[:, :-1], axis=0) + 1e-6)]
    z = lambda q: (q - q.mean()) / (q.std() + 1e-9); down = int(np.argmax(z(np.array([(.6 * z(acc) + z(harm))[k::4].mean() for k in range(4)])) + 1.3 * z(np.array(pure)))); rms = np.sqrt(np.array([np.mean(x[int(a * SR):int(c * SR) + 1] ** 2) for a, c in zip(b, np.r_[b[1:], min(b[-1] + .5, len(x) / SR)])])); en = rms / (np.percentile(rms, 95) + 1e-9)
    cut, nov, R = sections(np.concatenate([Fm, 2 * Fc]), b); snap = sorted({0} | {int(round((c - down) / 4) * 4 + down) for c in cut if c > 2}); snap = [c for c in snap if c < len(b)]; blocks = list(zip(snap, snap[1:] + [len(b)])); labels, protos = [], []
    for a, c in blocks:                              # sections that sound alike share a letter
        v = np.concatenate([Fm, 2 * Fc])[:, a:c].mean(1); v = v - np.concatenate([Fm, 2 * Fc]).mean(1); v /= np.linalg.norm(v) + 1e-9; sim = [float(v @ p) for p in protos]
        if sim and max(sim) > .72:
            labels.append(int(np.argmax(sim)))
        else:
            protos.append(v); labels.append(len(protos) - 1)
    v = vocal_curve(xs, fps); on = v > .30; on = median_filter(on.astype(float), int(.12 * fps) | 1) > .5; ed = np.flatnonzero(np.diff(np.r_[0, on, 0])); voc = [(round(float(a / fps), 3), round(float(c / fps), 3)) for a, c in ed.reshape(-1, 2) if c - a > .12 * fps]
    off = .034; pk = [i for i in range(2, len(o) - 2) if o[i] > 1.2 and o[i] == o[i - 2:i + 3].max()]
    b = b + off                                     # the measuring window hears a hit slightly before it sounds
    return dict(duration=len(x) / SR, bpm=round(float(g_bpm if steady else b0), 3), steady=bool(steady), first_beat=round(float(b[0]), 4), beats=[round(float(q), 4) for q in b], downbeat=down, bars=[round(float(q), 4) for q in b[down::4]], phrases=[round(float(q), 4) for q in b[down::16]], energy=[round(float(q), 3) for q in en],
                sections=[dict(start_beat=int(a), end_beat=int(c), start=round(float(b[a]), 3), end=round(float(b[c]) if c < len(b) else len(x) / SR, 3), label=chr(65 + l), energy=round(float(en[a:c].mean()), 3)) for (a, c), l in zip(blocks, labels)], vocals=voc, onsets=[round(i / fps + off, 3) for i in pk])
