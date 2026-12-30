"""Finds when each word is sung, by listening to a recording with an open speech model (faster-whisper, MIT) on this computer."""
import re
import numpy as np
from .io import load

_M = {}


def model(size="base.en"):
    if size not in _M:
        import urllib.request
        from faster_whisper import WhisperModel
        from ..core.config import cache_dir
        d = cache_dir() / "whisper" / size; d.mkdir(parents=True, exist_ok=True)
        for f in ("config.json", "tokenizer.json", "vocabulary.txt", "model.bin"):
            if not (d / f).exists():
                t = d / (f + ".part"); urllib.request.urlretrieve(f"https://huggingface.co/Systran/faster-whisper-{size}/resolve/main/{f}", t); t.rename(d / f)
        _M[size] = WhisperModel(str(d), device="cpu", compute_type="int8", cpu_threads=4)
    return _M[size]


def hear(audio, size=None, hint=None, exact=True, language="en", english=False):
    """[(word, start, end, confidence)] from a file or 48 kHz samples. exact: move every word to the measured start of its sound.
    language: two-letter code, e.g. hi, ur, es, de, or None to find out. english: give the meaning in English instead of the sung words (for the creative direction)."""
    size = size or ("base.en" if language == "en" else "small")
    from .io import resample
    x = resample(audio if audio.ndim == 1 else audio.mean(1), 48000, 16000) if isinstance(audio, np.ndarray) else load(audio, 16000); seg, _ = model(size).transcribe(x, word_timestamps=True, initial_prompt=hint, language=language, task="translate" if english else "transcribe", condition_on_previous_text=False, beam_size=5, temperature=0., no_repeat_ngram_size=4, no_speech_threshold=None, compression_ratio_threshold=None, log_prob_threshold=None)     # no random retries: the same song always gives the same words, and repeated sounds cannot run away
    W = [(w.word.strip(), float(w.start), float(w.end), float(w.probability)) for s in seg for w in s.words]
    return snap(W, audio if isinstance(audio, np.ndarray) else load(audio, 48000, mono=False)) if exact and W else W


clean = lambda w: re.sub(r"[\W_]", "", w.lower())           # letters of every alphabet


def align(text, heard):
    """Matches known lyrics to what was heard. Every lyric word gets a time; unheard words are placed between their neighbours.
    Returns [(word, start, end, matched)]."""
    L = [w for w in text.split() if clean(w)]; A, B = [clean(w) for w in L], [clean(h[0]) for h in heard]; n, m = len(A), len(B); from difflib import SequenceMatcher
    sim = lambda a, b: 1. if a == b else SequenceMatcher(None, a, b).ratio(); D = np.zeros((n + 1, m + 1)); D[:, 0] = -.6 * np.arange(n + 1); D[0] = -.6 * np.arange(m + 1); W = np.zeros((n + 1, m + 1), int)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            o = (D[i - 1, j - 1] + 2 * sim(A[i - 1], B[j - 1]) - 1, D[i - 1, j] - .6, D[i, j - 1] - .6); W[i, j] = int(np.argmax(o)); D[i, j] = max(o)
    t = [None] * n; i, j = n, m
    while i and j:
        k = W[i, j]
        if k == 0:
            if sim(A[i - 1], B[j - 1]) > .45:
                t[i - 1] = heard[j - 1][1:3]
            i -= 1; j -= 1
        elif k == 1:
            i -= 1
        else:
            j -= 1
    ok = [q is not None for q in t]; known = [k for k in range(n) if ok[k]]
    if not known:
        return [(w, 0., 0., False) for w in L]
    for k in range(n):
        if t[k] is None:
            a = max([q for q in known if q < k], default=None); b = min([q for q in known if q > k], default=None); lo = t[a][1] if a is not None else max(t[b][0] - .35 * (b - k), 0); hi = t[b][0] if b is not None else lo + .35 * (k - a + 1); A0 = a if a is not None else k - 1; B0 = b if b is not None else k + 1; s = (hi - lo) / max(B0 - A0 - 1, 1); t[k] = (lo + s * (k - A0 - 1), lo + s * (k - A0))
    return [(w, float(q[0]), float(q[1]), o) for w, q, o in zip(L, t, ok)]


def listen(audio, lyrics=None, language="en", log=print):
    """Everything the studio needs from the voice: dict(words: as sung, meaning: in English for the direction, language, sure: average confidence).
    A first, quick listener does it for most songs; if it is unsure, a better one listens again. lyrics: the real words, if they are known."""
    H = hear(audio, language=language); sure = float(np.mean([h[3] for h in H])) if H else 0.
    if language == "en" and sure < .55:
        log("  the words are hard to hear; a better listener tries again"); K = hear(audio, "small.en"); k = float(np.mean([h[3] for h in K])) if K else 0.; H, sure = (K, k) if k > sure else (H, sure)
    W = align(lyrics, H) if lyrics and H else H; M = W if language == "en" or not H else hear(audio, language=language, english=True, exact=False)
    if lyrics and not H:
        log("  nobody was heard singing; the lyrics cannot be placed in time")
    return dict(words=[(str(w[0]), float(w[1]), float(w[2])) for w in W], meaning=[(str(w[0]), float(w[1]), float(w[2])) for w in M], language=language, sure=round(sure, 2), placed=round(float(np.mean([w[3] for w in W])), 2) if lyrics and H else None)


def score(text, heard):
    """Share of lyric words that a listener model recognises exactly (0..1)."""
    from difflib import SequenceMatcher
    A = [clean(w) for w in text.split() if clean(w)]; B = [clean(h[0]) for h in heard]; return sum(b.size for b in SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks()) / max(len(A), 1)


def snap(words, audio, sr=48000, late=.15, spread=.20):
    """Moves every word to the moment its sound really starts. Recognition puts sung words a little early; the rise of energy in the voice band shows the true start.
    words: [(word, start, end, ...)] in seconds, audio: samples (stereo is better, the voice is then separated first)."""
    from scipy.ndimage import gaussian_filter1d
    from scipy.signal import stft
    from .voice import separate
    x = separate(audio, sr)[0] if audio.ndim == 2 and audio.shape[1] == 2 else audio.reshape(len(audio), -1).mean(1); hop = sr // 100; f, _, Z = stft(x, sr, nperseg=2048, noverlap=2048 - hop); P = np.log1p(200 * np.abs(Z[(f > 180) & (f < 5000)])); o = gaussian_filter1d(np.maximum(np.diff(P, axis=1, prepend=P[:, :1]), 0).mean(0), 1.2); out = []; last = -1.
    for w, a, b, *rest in words:
        T = np.arange(max(int(max(a - .15, last + .06) * 100), 1), min(int((a + .75) * 100), len(o) - 1)); k = T[(o[T] >= o[T - 1]) & (o[T] >= o[T + 1])] if len(T) else T
        if len(k) and o[k].max() > .15 * np.percentile(o, 98):                 # nothing to hear: the time stays
            t = float(k[np.argmax(o[k] * np.exp(-.5 * ((k / 100 - a - late) / spread) ** 2))] / 100)
        else:
            t = float(max(a, last + .06))
        last = t; out.append((w, t, float(max(b, t + .08)), *rest))
    return [(w, a, min(b, max(n[1], a + .05)) if n else b, *r) for (w, a, b, *r), n in zip(out, out[1:] + [None])]
