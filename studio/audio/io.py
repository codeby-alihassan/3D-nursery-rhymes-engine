"""Reading and writing sound. Everything inside the studio is float32 at 48 kHz unless a function says otherwise."""
import shutil
import subprocess
import numpy as np

SR = 48000


def ffmpeg():
    p = shutil.which("ffmpeg")
    if not p:
        raise RuntimeError("ffmpeg is not installed (see docs/INSTALLATION.md)")
    return p


def load(path, sr=SR, mono=True):
    """Any audio or video file to float32. Mono: (n,), stereo: (n, 2)."""
    c = 1 if mono else 2; r = subprocess.run([ffmpeg(), "-v", "error", "-i", str(path), "-f", "f32le", "-ac", str(c), "-ar", str(sr), "-"], capture_output=True)
    if r.returncode or not r.stdout:
        raise RuntimeError(f"cannot read {path}: {r.stderr.decode()[:300]}")
    x = np.frombuffer(r.stdout, np.float32).copy(); return x if mono else x.reshape(-1, 2)


def save(path, x, sr=SR, bits=24):
    import soundfile as sf
    sf.write(str(path), np.clip(x, -1, 1), sr, subtype=f"PCM_{bits}"); return path


def resample(x, a, b):
    if a == b:
        return x
    from math import gcd
    from scipy.signal import resample_poly
    g = gcd(int(a), int(b)); return resample_poly(x, int(b) // g, int(a) // g, axis=0).astype(np.float32)


def stereo(x):
    return x if x.ndim == 2 else np.stack([x, x], 1)
