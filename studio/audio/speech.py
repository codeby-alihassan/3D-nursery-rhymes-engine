"""Speech with exact sound-by-sound timing, from an open-licence voice model running locally (Kokoro-82M, Apache 2.0).

The model files are not part of the repository (326 MB). `python -m studio voices` downloads them once; without them the
studio still works with recorded voices. Only synthetic voices published for free use are listed here."""
import json
import os
import re
from pathlib import Path
import numpy as np

URL = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX-timestamped/resolve/main/"; RATE = 24000; UNIT = 600 / RATE
VOICES = dict(heart="af_heart", bella="af_bella", emma="bf_emma", puck="am_puck")
VOWELS = set("AIOQWYaeiouæɑɐɒɔəɛɜɪʊʌᵊᵻɨɚ"); MARKS = set("ˈˌː ,.!?;:—…\"“”()")
_MAP = [("aɪ", "I"), ("aʊ", "W"), ("eɪ", "A"), ("oʊ", "O"), ("əʊ", "Q"), ("ɔɪ", "Y"), ("dʒ", "ʤ"), ("tʃ", "ʧ"), ("ɜː", "ɜɹ"), ("ɚ", "əɹ"), ("r", "ɹ"), ("ɾ", "T"), ("ː", ""), ("g", "ɡ"), ("ʔ", "t"), ("n̩", "ən"), ("l̩", "əl")]


def home():
    from ..core.config import cache_dir
    return Path(os.environ.get("STUDIO_VOICES", cache_dir() / "voices"))


def ready(): return (home() / "model.onnx").exists()


def download(log=print):
    import urllib.request
    d = home(); d.mkdir(parents=True, exist_ok=True)
    for f in ["tokenizer.json", "onnx/model.onnx"] + [f"voices/{v}.bin" for v in VOICES.values()]:
        o = d / Path(f).name
        if not o.exists():
            log(f"downloading {f}"); tmp = o.with_suffix(".part"); urllib.request.urlretrieve(URL + f, tmp); tmp.rename(o)
    return d


_S = {}


def phonemes(text, language="en-us"):
    """Text to the sound symbols the voice model uses. language: a code espeak knows (en-us, es, hi, ur, de ...); other languages are for mouth shapes only."""
    k = "g2p" + language
    if k not in _S:
        import espeakng_loader
        from phonemizer.backend import EspeakBackend
        from phonemizer.backend.espeak.wrapper import EspeakWrapper
        EspeakWrapper.set_library(espeakng_loader.get_library_path()); EspeakWrapper.set_data_path(espeakng_loader.get_data_path()); _S[k] = EspeakBackend(language, preserve_punctuation=True, with_stress=True)
    p = _S[k].phonemize([text])[0].strip()
    for a, b in _MAP:
        p = p.replace(a, b)
    return re.sub(r"\s+", " ", p)


LAG = .060      # the model reports sounds this much later than they are heard (measured on hisses and vowels, 3 voices, 2 speeds)


def say(text, voice="heart", speed=1., phon=None):
    """Returns (samples at 24 kHz, [(symbol, start, end)]). phon: ready-made symbols instead of text."""
    if not ready():
        raise RuntimeError("voice model missing: run `python -m studio voices` once (326 MB, free, Apache 2.0)")
    if "net" not in _S:
        import onnxruntime as ort
        ort.disable_telemetry_events()                # nothing about a production leaves this computer
        o = ort.SessionOptions(); o.intra_op_num_threads = min(4, os.cpu_count() or 1); _S["net"] = ort.InferenceSession(str(home() / "model.onnx"), o, providers=["CPUExecutionProvider"]); _S["vocab"] = json.load(open(home() / "tokenizer.json"))["model"]["vocab"]
    p = [c for c in (phon or phonemes(text)) if c in _S["vocab"]]; ids = [0] + [_S["vocab"][c] for c in p] + [0]; st = np.fromfile(home() / f"{VOICES.get(voice, voice)}.bin", np.float32).reshape(-1, 1, 256)[min(len(p), 509)]
    y, d = _S["net"].run(None, dict(input_ids=np.array([ids], np.int64), style=st, speed=np.array([speed], np.float32))); y, d = y.ravel(), d.ravel(); e = np.cumsum(d) * UNIT * (len(y) / RATE) / (d.sum() * UNIT); s = np.r_[0, e[:-1]]; n = RATE // 100; r = np.sqrt((y[: len(y) // n * n].reshape(-1, n) ** 2).mean(1)); L = (np.flatnonzero(r > .03 * r.max())[-1] + 1) / 100        # the last sound ends when it can no longer be heard
    return y.astype(np.float32), [(c, min(max(float(a) - LAG, 0.), L - .01), min(max(float(b) - LAG, .01), L)) for c, a, b in zip(p, s[1:-1], e[1:-1])]
