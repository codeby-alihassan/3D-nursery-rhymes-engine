"""Voice processing, singing, mixing and lip movement, each measured on material with a known answer."""
import numpy as np
import pytest
from conftest import SR, tune_with_beat
from studio.audio import lipsync, mix, voice

R = np.random.RandomState(0)
hum = lambda f, s=1.5, n=12: sum(np.sin(2 * np.pi * f * k * np.arange(int(s * SR)) / SR) / k for k in range(1, n + 1)) * .12
rms = lambda x: 20 * np.log10(np.sqrt(np.mean(np.square(x))) + 1e-9)
def band(x, a, b): X = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2; f = np.fft.rfftfreq(len(x), 1 / SR); return 10 * np.log10(X[(f >= a) & (f < b)].sum() + 1e-12)


def pitch(x):
    import pyworld as pw
    f, _ = pw.harvest(x.astype(np.float64), SR, frame_period=5.); return float(np.median(f[f > 0]))


def test_noise_reduction():
    s = np.r_[np.zeros(SR // 2), hum(220), np.zeros(SR // 2)]; n = R.normal(0, .012, len(s)); y = voice.denoise((s + n).astype(np.float32)); a, b = slice(4000, 20000), slice(SR, SR + 40000); assert rms(y[a]) < rms((s + n)[a]) - 14 and abs(rms(y[b]) - rms(s[b])) < 1.2 and len(y) == len(s)


def test_filters_and_equaliser():
    w = R.normal(0, .1, SR).astype(np.float32); assert band(voice.highpass(w, 200), 20, 90) < band(w, 20, 90) - 20 and abs(band(voice.highpass(w, 200), 1000, 3000) - band(w, 1000, 3000)) < .5; e = voice.eq(w, [("bell", 1000, 6., 1.), ("low", 150, -8., .7), ("high", 9000, 5., .7)]); assert abs(band(e, 950, 1050) - band(w, 950, 1050) - 6) < .6 and band(e, 20, 60) - band(w, 20, 60) < -6.5 and band(e, 14000, 20000) - band(w, 14000, 20000) > 4


def test_compressor_evens_out_levels():
    x = np.r_[hum(200) * .15, hum(200) * 1.5].astype(np.float32); y = voice.compress(x); a, b = slice(20000, 60000), slice(92000, 130000); peak = 20 * np.log10(np.abs(x[b]).max()); want = (peak + 20) * (1 - 1 / 3); got = (rms(x[b]) - rms(x[a])) - (rms(y[b]) - rms(y[a])); assert abs(got - want) < 1.5, f"{got:.1f} dB instead of {want:.1f} dB"


def test_sibilance():
    from studio.audio.voice import highpass
    s = highpass(R.normal(0, .25, SR), 5500); v = hum(200, 1.); y = voice.deess(np.r_[v, s].astype(np.float32)); assert rms(y[SR + 5000:]) < rms(s[5000:]) - 4 and abs(rms(y[5000:SR - 5000]) - rms(v[5000:-5000])) < .5


def test_level_and_limiter():
    x = tune_with_beat(6.) * .2; y = voice.normalise(np.stack([x, x], 1), -14, -1.2); assert abs(voice.loudness(y) + 14) < .6 and voice.true_peak(y) <= -1.0


def test_pitch_correction():
    flat = hum(220 * 2 ** (-40 / 1200)); y = voice.tune(flat, strength=1.); assert abs(1200 * np.log2(pitch(y) / 220)) < 8 and abs(1200 * np.log2(pitch(voice.tune(flat, notes=[(0, 2, 60)], strength=1.)) / 261.63)) < 10


def test_timing_correction():
    x = np.zeros(3 * SR, np.float32); x[SR:SR + 24000] = hum(220, .5); y = voice.retime(x, [(0., 0.), (1., 1.3), (1.5, 1.8), (2.7, 2.8)]); e = np.flatnonzero(np.abs(y) > .1) / SR; assert abs(e[0] - 1.3) < .03 and abs(e[-1] - 1.8) < .04 and abs(pitch(y) - 220) < 3


def test_separation_favours_the_voice():
    v = np.r_[np.zeros(SR // 2), hum(262, 3.)][:3 * SR]; g = tune_with_beat(3.); m = np.stack([g * .3 + v, np.roll(g, 900) * -.3 + v], 1).astype(np.float32); a, b = voice.separate(m); q = slice(SR, 5 * SR // 2); c = lambda x, y: abs(np.corrcoef(x[q], y[q])[0, 1]); assert c(a, v) > .9 and c(a, v) > c(m[:, 0], v) + .02 and c(b[:, 0] - b[:, 1], v) < .1


@pytest.mark.parametrize("preset", list(voice.CHAINS))
def test_whole_chain(preset):
    x = (np.r_[np.zeros(SR // 2), hum(220, 3.)] + R.normal(0, .004, SR // 2 + 3 * SR)).astype(np.float32); y = voice.process(x, preset); assert abs(voice.loudness(y) - voice.CHAINS[preset]["lufs"]) < 1. and np.isfinite(y).all() and np.abs(y).max() < 1


def test_mix_keeps_the_voice_on_top():
    n = 6 * SR; g = tune_with_beat(6.); v = np.zeros(n); v[SR:5 * SR] = hum(262, 4.)
    y, r = mix.mixdown(dict(voice=v.astype(np.float32), drums=g, keys=g)); assert abs(voice.loudness(y) + 14) < .8 and voice.true_peak(y) < -.9 and "voice_gain" in r and r["clipped"] == 0
    q = slice(2 * SR, 4 * SR); w = lambda **k: mix.mixdown(dict(voice=v.astype(np.float32), drums=g, keys=g), **k)[0][q].mean(1); part = lambda x: abs(np.corrcoef(x, v[q])[0, 1]); assert part(w(focus=9)) > part(w(focus=0)) + .05, "focus does not lift the voice"


# ---- lips
D = {k: i for i, k in enumerate(lipsync.DIAL)}


def test_lips_close_on_m_and_open_on_ah():
    c = lipsync.curves([("m", .5, .6), ("a", .6, 1.1), ("m", 1.1, 1.2)], 60); o = c[:, D["open"]]; assert o[24] > .6 and o[16] < .15 and o[34] < .15 and c[16, D["press"]] > .3 and c[50, -1] < .05 and np.abs(np.diff(c, axis=0)).max() < .55


def test_every_sound_has_a_mouth():
    from studio.audio import speech
    s = set(speech.VOWELS) | set("pbtdkɡfvszʃʒθðmnŋlɹwjh"); assert not {c for c in s if c not in lipsync.SOUND}, {c for c in s if c not in lipsync.SOUND}


def test_words_become_sounds():
    L = lipsync.from_words([("moo", 1., 1.6), ("cow", 2., 2.5)]); assert L[0][1] == 1. and max(b for *_, b in L) <= 2.55 and all(b > a for _, a, b in L) and len(L) >= 4; assert lipsync.spell("sheep") == "ʃip"


# ---- the free voice
@pytest.mark.voice
def test_singing_hits_the_notes_and_the_beat():
    import pyworld as pw
    from studio.animation.performance import Clock
    from studio.audio import singing
    c = Clock(bpm=100, first=.5); N = [("C4", 0, 1), ("E4", 1, 1), ("G4", 2, 1), ("F4", 3, 1), ("C4", 4, 2)]; x, t0, S = singing.sing_line("come and sing with me", N, c, vibrato=0.); f, t = pw.harvest(np.asarray(x, np.float64), SR, frame_period=5.); t = t + t0; from studio.audio import speech
    V = [q for q in S if q[0] in speech.VOWELS]; assert len(V) == 5
    for (n, b, d), (_, a, e) in zip(N, V):
        assert abs(a - c.time(b)) < .03, "a vowel is not on its beat"; q = (t > a + .12) & (t < e - .06) & (f > 0); assert abs(100 * (69 + 12 * np.log2(np.median(f[q]) / 440) - singing.midi(n))) < 25, "a note is out of tune"
    with pytest.raises(ValueError, match="syllables"):
        singing.sing_line("come and sing", N, c)


@pytest.mark.voice
def test_speech_timing_matches_the_sound():
    from studio.audio import speech
    y, ph = speech.say("sun, sun, sun"); from scipy.signal import resample_poly
    n = speech.RATE // 100; e = np.array([np.abs(np.diff(y[i:i + n])).mean() / (np.abs(y[i:i + n]).mean() + 1e-3) for i in range(0, len(y) - n, n)]); hiss = [(a + b) / 2 for c, a, b in ph if c == "s"]; rest = [(a + b) / 2 for c, a, b in ph if c in speech.VOWELS]; assert np.mean([e[int(q * 100)] for q in hiss]) > 2 * np.mean([e[int(q * 100)] for q in rest])


def test_words_move_to_the_start_of_their_sound():
    """Good example: words given .2 s too early land on their sound. Bad example: without any sound nothing is invented."""
    from studio.audio import lyrics
    T = [.8, 1.5, 2.1, 3.0, 3.6]; sr = 48000; x = np.random.RandomState(0).normal(0, .001, 5 * sr)
    for t in T:
        k = np.arange(int(.35 * sr)); x[int(t * sr):int(t * sr) + len(k)] += .3 * np.sin(2 * np.pi * 330 * k / sr) * np.exp(-k / sr * 6) + .15 * np.sin(2 * np.pi * 990 * k / sr) * np.exp(-k / sr * 9)
    W = [(f"w{i}", t - .2, t + .2, .9) for i, t in enumerate(T)]; g = lyrics.snap(W, x); assert max(abs(q[1] - t) for q, t in zip(g, T)) < .04, g; assert all(q[2] > q[1] for q in g) and [q[0] for q in g] == [q[0] for q in W] and g[0][3] == .9
    q = lyrics.snap([("a", 1., 1.3, .5)], np.zeros(3 * sr)); assert q == [("a", 1., 1.3, .5)]


@pytest.mark.slow
def test_a_song_is_understood_and_always_the_same_way():
    """The example song: true word times are known. Two runs agree, the words are right and at the right time."""
    import sys
    from pathlib import Path
    from studio.audio import lyrics
    root = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(root)); from shows.wake_up_farm import song as G; f = str(root / "shows/wake_up_farm/audio/mix.wav"); c = G.clock()
    try:
        a = lyrics.hear(f)
    except Exception as e:
        pytest.skip(f"the recognition model could not be loaded: {type(e).__name__}")
    assert a == lyrics.hear(f); assert lyrics.score(G.LYRICS, a) > .55; E = []
    for text, notes in G.LINES:
        w = text.split()
        if len(w) == len(notes):
            E += [abs(q[1] - float(c.time(n[1]))) for q, n in zip(lyrics.align(G.LYRICS, a)[len(" ".join(t for t, _ in G.LINES).split(text)[0].split()):], notes) if q[3]]
    assert len(E) >= 6 and np.mean(np.array(E) < .15) > .7, np.round(E, 2)


@pytest.mark.parametrize("groove", ["farm", "puddle", "lullaby", "ride"])
def test_grooves(groove):
    """Every style fills the whole length, stays on the beat and does not overload."""
    from studio.animation.performance import Clock
    from studio.audio import band as B
    c = Clock(bpm=112.); n = float(c.time(16)) + 1; mx = B.Mixer(c, n); B.backing(mx, ["C", "G", "Am", "F,G"], 4, 0, groove, fills=(2,), melody=[("E4", 0, 1.), ("G4", 4, 1.)]); x = sum(mx.stems.values()); y = x.mean(1); bar = int(float(c.time(4)) * SR); assert np.isfinite(x).all() and all(rms(y[i * bar:(i + 1) * bar]) > -45 for i in range(4)) and ("drums" in mx.stems) == (groove != "lullaby")
    e = np.abs(y); on = [e[int(float(c.time(b)) * SR):][:1200].max() for b in range(1, 15)]; off = [e[int(float(c.time(b + .25)) * SR):][:1200].max() for b in range(1, 15)]; assert np.mean(on) > np.mean(off)


def test_rain_and_drops():
    from studio.audio import band as B
    r = B.rain(3.); assert abs(r[0]) < 1e-3 and abs(r[-1]) < 1e-3 and -50 < rms(r) < -20; s = B.splash(); assert np.abs(s[:4000]).max() > 3 * np.abs(s[-2000:]).max() and np.abs(B.drip()).max() < 1
