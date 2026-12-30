"""Final mix: balance, room for the voice, glue, loudness."""
import numpy as np
from .band import reverb
from .io import SR, stereo
from ..core.config import load
from .voice import _env, compress, eq, highpass, limit, loudness, lowpass, true_peak

STEM = dict(drums=dict(gain=.80, wet=.05), bass=dict(gain=.80, wet=0.), ukulele=dict(gain=.95, wet=.12, high=140), keys=dict(gain=.55, wet=.16, high=180), bells=dict(gain=.62, wet=.22, high=300), voice=dict(gain=1., wet=.10), choir=dict(gain=.40, wet=.24), claps=dict(gain=.85, wet=.10), fx=dict(gain=.70, wet=.18))


def _band(x): return lowpass(highpass(stereo(x), 300), 5000).mean(1)


def mixdown(stems, lufs=None, ceiling=None, duck=4., focus=5., carve=6., settings=None):
    """stems: {name: audio}. While a voice sings the music dips by up to `duck` dB, and by a further `carve` dB around 1-4 kHz where words live.
    focus: how many dB the voice sits above everything else in the range of speech (300-5000 Hz). Returns (stereo mix, report)."""
    w = load()["export"]; lufs = w["lufs"] if lufs is None else lufs; ceiling = w["true_peak"] - .2 if ceiling is None else ceiling; n = max(len(x) for x in stems.values()); pad = lambda x: np.pad(stereo(x), ((0, n - len(x)), (0, 0))).astype(np.float64); has = "voice" in stems and np.any(stems["voice"]); e = _env(pad(stems["voice"]), SR, .02, .25) if has else np.zeros(n); e = np.clip(e / (np.percentile(e, 95) + 1e-9) * 1.6, 0, 1) if has else e; music = np.zeros((n, 2)); voice = np.zeros((n, 2))
    for k, x in stems.items():
        s = {**STEM.get(k, {}), **((settings or {}).get(k, {}))}; x = pad(x); x = highpass(x, s["high"]) if s.get("high") else x; x = reverb(x, wet=s.get("wet", .1)) if s.get("wet", .1) else x; g = s.get("gain", .8)
        if k == "voice":
            voice += x * g
        else:
            music += x * g * (10 ** (-duck * e / 20))[:, None] if k in ("ukulele", "keys", "bells", "choir", "fx") else x * g
    rep = {}
    if has:
        m2 = eq(music, [("bell", 2100, -carve, .55)]); music = music * (1 - e[:, None]) + m2 * e[:, None]; on = e > .5; r = lambda x: np.sqrt((_band(x)[on] ** 2).mean()) + 1e-9; g = 10 ** (focus / 20) * r(music) / r(voice); voice = voice * g; rep["voice_gain"] = round(float(20 * np.log10(g)), 1)
    out = eq(music + voice, [("low", 70, .8, .7), ("bell", 320, -1.2, .8), ("high", 9500, 1.4, .7)]); out = compress(out, -16, 1.8, .02, .2, makeup=0.); y = out
    for _ in range(5):
        L = loudness(y)
        if abs(L - lufs) < .1:
            break
        out = out * 10 ** ((lufs - L) / 20); y = limit(out, ceiling)
    return y.astype(np.float32), dict(lufs=round(loudness(y), 2), true_peak=round(true_peak(y), 2), seconds=round(n / SR, 3), clipped=int((np.abs(y) >= .9999).sum()), **rep)
