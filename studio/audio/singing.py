"""Sings a melody with a synthetic voice: speaks the words, then re-times every sound and re-draws the pitch.

A line is written as syllables and notes:  sing_line("Wake up lit-tle farm", [(note, start_beat, beats), ...])
Vowels land exactly on their note; the consonants in front of them come just before the beat, as singers do."""
import numpy as np
from . import speech
from .io import SR, resample
from .voice import warp_formants

NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}; FP = .005


def midi(n):
    """'C4', 'F#3', 'Bb4' or a number."""
    if not isinstance(n, str):
        return float(n)
    a = 1 if "#" in n else -1 if "b" in n[1:] else 0; return NOTE[n[0]] + a + 12 * (int(n[-1]) + 1)


GLIDES = set("AIOWYQ")
CONSONANT, DECAY = 9., 8.                  # consonants this many dB stronger than spoken; held vowels fall by this many dB so the next word stays clear
ONSET, CODA, ROOM = .17, .16, .28          # longest consonant before and after a vowel, and the most time a cluster may take


def syllables(ph):
    """Group timed sounds into syllables: (onset sounds, vowel, coda sounds)."""
    out, pend = [], []; words, cur = [], []
    for q in ph:
        if q[0] in " ,.!?;:—…":
            if cur:
                words.append(cur); cur = []
        elif q[0] not in speech.MARKS:
            cur.append(q)
    if cur:
        words.append(cur)
    for w in words:
        nuc = [i for i, q in enumerate(w) if q[0] in speech.VOWELS and not (i and w[i - 1][0] in speech.VOWELS and q[0] in "ɪʊə" and False)]
        if not nuc:
            pend += w; continue
        for k, i in enumerate(nuc):
            lo = 0 if k == 0 else split; nxt = nuc[k + 1] if k + 1 < len(nuc) else None
            if nxt is None:
                split = len(w)
            else:
                gap = nxt - i - 1; two = gap >= 2 and w[nxt - 1][0] in "lɹwj" and w[nxt - 2][0] in "pbtdkɡfθs"; split = nxt - (2 if two else 1 if gap else 0)
            out.append(((pend + w[lo:i]) if k == 0 else w[lo:i], w[i], w[i + 1:split])); pend = [] if k == 0 else pend
    if pend and out:
        out[-1] = (out[-1][0], out[-1][1], out[-1][2] + pend)
    return out


def sing_line(text, notes, clock, voice="heart", formant=1.08, vibrato=.22, glide=.055, speed=.82, lead=.075, seed=0, transpose=0, detune=0., phon=None):
    """notes: [(pitch, start_beat, beats)], one per syllable. Returns (audio at 48 kHz, start second, timed sounds in song time)."""
    import pyworld as pw
    y, ph = speech.say(text, voice, speed, phon); syl = syllables(ph)
    if len(syl) != len(notes):
        raise ValueError(f"'{text}' has {len(syl)} syllables {[''.join(q[0] for q in a) + b[0] + ''.join(q[0] for q in c) for a, b, c in syl]} but {len(notes)} notes")
    x = y.astype(np.float64); f0, t = pw.harvest(x, speech.RATE, f0_floor=70, f0_ceil=700, frame_period=FP * 1000); sp = pw.cheaptrick(x, f0, t, speech.RATE); ap = pw.d4c(x, f0, t, speech.RATE); power = sp.sum(1) * (f0 > 0) + 1e-12; rg = np.random.RandomState(seed); T = lambda b: float(clock.time(b)); seg, timed, vow = [], [], []      # seg: (target start, target end, source start, source end)
    for k, ((on, vo, co), (n, b, d)) in enumerate(zip(syl, notes)):
        t0 = T(b) + rg.normal(0, .006) * (seed > 0); t1 = T(b + d); nxt = T(notes[k + 1][1]) if k + 1 < len(notes) else 1e9; ol = min(sum(min(q[2] - q[1], ONSET) for q in on), ROOM); s = t0 - ol
        if seg and s < seg[-1][1] - .02:              # not enough room: shorten the previous vowel's tail
            s = max(s, seg[-1][0] + .04)
        tot = sum(q[2] - q[1] for q in on) or 1
        for q in on:
            e = s + (t0 - s) * (q[2] - q[1]) / tot if q is not on[-1] else t0; seg.append((s, e, q[1], q[2])); timed.append((q[0], s, e)); s = e
        non = syl[k + 1][0] if k + 1 < len(syl) else []; room = min(t1, nxt - min(sum(min(q[2] - q[1], ONSET) for q in non), ROOM)); cl = min(sum(min(q[2] - q[1], CODA) for q in co), .45 * (room - t0)); ve = max(room - cl, t0 + .05); a, z = vo[1], vo[2]; D = ve - t0; two = vo[0] in GLIDES; fr = np.arange(int((a + (z - a) * .15) / FP), max(int((a + (z - a) * (.50 if two else .80)) / FP), int((a + (z - a) * .15) / FP) + 1)); h = fr[np.argmax(power[np.clip(fr, 0, len(power) - 1)])] * FP; k1 = min(h - a, .30 * D); ok = np.arange(int(h / FP), min(int(z / FP) + 1, len(power))); ok = ok[power[ok] > power[min(int(h / FP), len(power) - 1)] * .05]; z = max(h + .015, ok[-1] * FP if len(ok) else h); k2 = min(z - h, (.38 if two else .25) * D)
        seg += [(t0, t0 + k1, a, h), (t0 + k1, ve - k2, h, h + .01), (ve - k2, ve, h + .01, z)]; timed.append((vo[0], t0, ve)); vow.append(((t0, ve), a, z)); s = ve; tot = sum(q[2] - q[1] for q in co) or 1
        for q in co:
            e = s + cl * (q[2] - q[1]) / tot; seg.append((s, e, q[1], q[2])); timed.append((q[0], s, e)); s = e
    start = seg[0][0] - .05; N = int((seg[-1][1] + .12 - start) / FP); tt = start + np.arange(N) * FP; src = np.full(N, -1.)
    for a, b, c, d in seg:
        q = (tt >= a) & (tt < b); src[q] = c + (tt[q] - a) / max(b - a, 1e-6) * (d - c)
    gap = src < 0; idx = np.clip(np.round(src / FP).astype(int), 0, len(f0) - 1); mel = np.zeros(N); times = [T(b) for _, b, _ in notes]; pit = [midi(n) + transpose + detune for n, _, _ in notes]; mel[:] = pit[0]
    for k in range(len(notes)):
        mel[tt >= times[k] - glide * .6] = pit[k]
    w = int(glide / FP) | 1; h = np.hanning(w + 2)[1:-1]; mel = np.convolve(np.pad(mel, w // 2, mode="edge"), h / h.sum(), "valid")
    for k, (n, b, d) in enumerate(notes):            # vibrato grows into long notes; a small scoop at the start keeps it human
        L = T(b + d) - times[k]; q = (tt >= times[k]) & (tt < times[k] + L); u = tt[q] - times[k]; mel[q] += vibrato * np.clip((u - .28) / .35, 0, 1) * np.sin(2 * np.pi * 5.6 * u) - .55 * np.exp(-u / .035) * (k % 3 == 0)
    mel += np.convolve(rg.randn(N), np.hanning(41) / 20.5, "same") * .06; voiced = np.flatnonzero(f0 > 0)
    for ts, a, b in vow:                             # vowels are always sung: borrow the nearest voiced moment if the speaker went breathy
        q = np.flatnonzero((tt >= ts[0]) & (tt < ts[1]) & (f0[idx] <= 0)); ok = voiced[(voiced * FP >= a - .01) & (voiced * FP <= b + .01)]; ok = ok if len(ok) else voiced
        if len(q) and len(ok):
            idx[q] = ok[np.abs(ok[None] - idx[q][:, None]).argmin(1)]
    v = f0[idx] > 0; F = np.where(v & ~gap, 440 * 2 ** ((mel - 69) / 12), 0.); SP = warp_formants(sp[idx], formant).copy(); AP = ap[idx].copy(); inv = np.zeros(N); lev = []
    for ts, a, b in vow:                             # clean tone and even loudness on the vowels
        q = (tt >= ts[0]) & (tt < ts[1]); inv[q] = 1; lev.append((np.mean(ts), np.log(SP[q].sum(1).mean() + 1e-12) if q.any() else np.nan))
    hz = np.linspace(0, speech.RATE / 2, SP.shape[1]); AP = np.where(inv[:, None] > 0, np.minimum(AP, .002 + .55 * np.clip(hz / 11000, 0, 1) ** 1.6), AP); lt, lv = np.array([q for q in lev if np.isfinite(q[1])]).T; SP *= np.exp(np.interp(tt, lt, (np.median(lv) - lv) * .85))[:, None]
    db = np.where(inv > 0, 0., CONSONANT)
    for ts, a, b in vow:
        q = (tt >= ts[0]) & (tt < ts[1]); u = tt[q] - ts[0]; db[q] = -DECAY * np.clip((u - .12) / .55, 0, 1) - 5. * np.clip((u - (ts[1] - ts[0]) + .06) / .06, 0, 1)
    db = np.convolve(np.pad(db, 2, mode="edge"), np.ones(5) / 5, "valid"); SP *= 10 ** (db / 10)[:, None]; SP[gap] *= 1e-6; AP[gap] = 1.
    out = pw.synthesize(F, np.ascontiguousarray(SP), np.ascontiguousarray(AP), speech.RATE, FP * 1000); R = speech.RATE; lv = []
    for ts, a, b in vow:                             # second pass on the real sound, because loudness also depends on the note sung
        x = out[int((ts[0] - start) * R):int((ts[0] + .7 * (ts[1] - ts[0]) - start) * R)]; lv.append(np.sqrt((x ** 2).mean()) if len(x) else np.nan)
    lv = np.array(lv); m = np.nanmedian(lv); g = np.clip(np.nan_to_num(m / np.maximum(lv, 1e-6), nan=1.), .3, 4.) ** .9; edge = np.array([ts[0] - .05 for ts, _, _ in vow]); k = np.clip(np.searchsorted(edge, start + np.arange(len(out)) / R, "right") - 1, 0, len(g) - 1); w = int(.03 * R) | 1; h = np.hanning(w + 2)[1:-1]; out = out * np.convolve(np.pad(g[k], w // 2, mode="edge"), h / h.sum(), "valid"); return resample(out.astype(np.float32), speech.RATE, SR), start, timed


def choir(lines, clock, length, parts):
    """lines: [(text, notes)]. parts: [dict(voice, formant, transpose, gain, pan...)]. Returns (stereo audio, timed sounds of part 0)."""
    mix = np.zeros((int(length * SR), 2), np.float32); timed = []
    for i, p in enumerate(parts):
        p = dict(p); g, pan, only = p.pop("gain", 1.), p.pop("pan", 0.), p.pop("lines", None)
        for j, (text, notes) in enumerate(lines):
            if only is not None and j not in only:
                continue
            a, s, ph = sing_line(text, notes, clock, seed=i * 17 + (j if i else 0), **p); k = int(s * SR); a = a[max(-k, 0):]; k = max(k, 0); a = a[:len(mix) - k]; mix[k:k + len(a), 0] += a * g * np.cos((pan + 1) * np.pi / 4) * 1.414; mix[k:k + len(a), 1] += a * g * np.sin((pan + 1) * np.pi / 4) * 1.414
            if i == 0 or p.get("report"):
                timed += [(c, x, z, j) for c, x, z in ph]
    return mix, sorted(timed, key=lambda q: q[1])
