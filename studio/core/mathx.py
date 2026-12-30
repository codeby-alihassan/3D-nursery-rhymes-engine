"""Small matrix and interpolation helpers used everywhere. Column vectors, 4x4 matrices, metres, Z up."""
from contextlib import contextmanager
import math
import numpy as np

pi = math.pi


SWAP = {}


@contextmanager
def recolour(table):
    """While active, every colour written as text is looked up in table first: {"#ff4f93": "#12b5a6"}."""
    old = dict(SWAP); SWAP.update({k.lower().lstrip("#"): v for k, v in (table or {}).items()})
    try:
        yield
    finally:
        SWAP.clear(); SWAP.update(old)


def hex_rgb(h):
    """'#rrggbb' (sRGB) or an RGB sequence (already linear) to a linear RGB array."""
    if not isinstance(h, str):
        return np.asarray(h, float)
    h = h.lstrip("#"); h = SWAP.get(h.lower(), h).lstrip("#")
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def T(x, y=None, z=None):
    if y is None:
        x, y, z = x
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


def S(x, y=None, z=None):
    if y is None:
        y = z = x
    return np.diag([x, y, z, 1.])


def Rx(a):
    c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1.]])


def Ry(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1.]])


def Rz(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.]])


def rot_axis(axis, a):
    x, y, z = unit(axis); c, s = math.cos(a), math.sin(a); C = 1 - c
    m = np.eye(4)
    m[:3, :3] = [[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                 [z * x * C - y * s, z * y * C + x * s, c + z * z * C]]
    return m


def apply(M, p):
    p = np.asarray(p, float); return p @ M[:3, :3].T + M[:3, 3]


def frame(origin, z, x=(1, 0, 0)):
    """Matrix whose local Z runs along z, with local X as close to x as possible."""
    z = unit(z); x = np.asarray(x, float); y = np.cross(z, x)
    if np.linalg.norm(y) < 1e-4:
        y = np.cross(z, (0, 1, 0.))
    y = unit(y); x = np.cross(y, z); m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, origin
    return m


def align(a, b):
    """Shortest rotation (3x3) taking direction a to direction b."""
    a, b = unit(a), unit(b); v = np.cross(a, b); c = float(a @ b)
    if c < -0.99999:
        ax = unit(np.cross(a, (1, 0, 0) if abs(a[0]) < .9 else (0, 1, 0))); return 2 * np.outer(ax, ax) - np.eye(3)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def bezier(*pts, n=12):
    t = np.linspace(0, 1, n)[:, None]; p = [np.asarray(q, float) for q in pts]
    if len(p) == 2:
        return (1 - t) * p[0] + t * p[1]
    if len(p) == 3:
        return (1 - t) ** 2 * p[0] + 2 * t * (1 - t) * p[1] + t * t * p[2]
    return (1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t * t * (1 - t) * p[2] + t ** 3 * p[3]


def spline(pts, n=24):
    """Smooth curve through any number of points."""
    from scipy.interpolate import CubicSpline
    p = np.asarray(pts, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    return CubicSpline(d / d[-1], p)(np.linspace(0, 1, n))


def eyelid(x):
    """How far a blinking eye is shut, x seconds from the middle of the blink: shuts in a frame or two, rests briefly, opens softly. A lid that lingers halfway looks bored."""
    x = np.asarray(x, float); return np.where(x < -.035, np.clip((x + .085) / .05, 0, 1), (1 - np.clip((x - .035) / .115, 0, 1)) ** 2)
