"""Finishing touches applied to rendered frames before encoding: glow, sharpening, vignette, fades, transitions and titles.
Works on finished PNG files, so changing a title never means rendering again."""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from ..core.config import ROOT

FONT = ROOT / "library" / "fonts" / "baloo-2-latin-800-normal.ttf"
COLOURS = ["#ff5a6e", "#ff9f2e", "#ffd12e", "#5ccc54", "#3fa9f5", "#b07ff0"]


def _font(px, path=None):
    return ImageFont.truetype(str(path or FONT), max(int(px), 6))


def text_layer(size, text, px, colours=None, stroke="#ffffff", rim=.10, shadow=.35, font=None):
    """Chunky multi-coloured lettering with a rim and a soft shadow. Returns an RGBA picture cropped to the text."""
    f = _font(px, font); e = max(int(px * rim), 1); L = [f.getlength(c) for c in text]; W, H = int(sum(L) + 4 * e + px * .3), int(px * 1.7 + 4 * e); im = Image.new("RGBA", (W, H)); sh = Image.new("L", (W, H)); d, ds = ImageDraw.Draw(im), ImageDraw.Draw(sh); x = 2 * e + px * .1; k = 0; cols = colours or COLOURS; place = []
    for c, w in zip(text, L):
        place.append((x, c, cols[k % len(cols)])); k += c != " "; x += w
    for x, c, _ in place:
        ds.text((x, 2 * e + px * .06), c, 255, font=f, stroke_width=e, stroke_fill=255)
    base = Image.new("RGBA", (W, H), (20, 24, 60, 0)); base.putalpha(sh.filter(ImageFilter.GaussianBlur(px * .05)).point(lambda v: int(v * shadow)))
    for x, c, _ in place:
        d.text((x, 2 * e), c, stroke, font=f, stroke_width=e, stroke_fill=stroke)
    for x, c, q in place:
        d.text((x, 2 * e), c, q, font=f)
    base.alpha_composite(im); return base.crop(base.getbbox())


class Finisher:
    """post: dict from the show file. glow 0..1, sharpen 0..1, vignette 0..1, fade_in/fade_out seconds, titles, transitions."""

    def __init__(self, show, size=None):
        self.show, self.p = show, show.d.get("post", {}); self.size = tuple(size or show.size); self.total = show.total; self.cache = {}; c = show.clock; W, H = self.size
        self.titles = [dict(t, t0=float(c.time(t["start"])), t1=float(c.time(t["end"]))) for t in self.p.get("titles", [])]; self.wipes = [(show.frames(s)[0], s.get("transition")) for s in show.shots if s.get("transition")]
        if self.p.get("vignette"):
            y, x = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]; self.vig = (1 - self.p["vignette"] * np.clip((x * x * .55 + y * y * .45), 0, 1) ** 1.5)[..., None].astype(np.float32)

    def __call__(self, im, i):
        """im: PIL picture, i: frame number in the film."""
        W, H = self.size; p = self.p; im = im.convert("RGB")
        if im.size != self.size:
            im = im.resize(self.size, Image.LANCZOS)
        if p.get("sharpen"):
            im = im.filter(ImageFilter.UnsharpMask(1.2 * H / 1080, int(100 * p["sharpen"]), 2))
        if p.get("glow"):                                  # bright areas bleed softly, like a real lens
            s = im.resize((W // 6, H // 6), Image.BILINEAR); a = np.asarray(s, np.float32) / 255; k = np.clip((a.max(2) - .80) / .20, 0, 1)[..., None]; b = Image.fromarray((a * k * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(H / 6 * .022)); b2 = b.filter(ImageFilter.GaussianBlur(H / 6 * .06)); g = (np.asarray(b, np.float32) * .6 + np.asarray(b2, np.float32) * .4) * p["glow"]; g = np.asarray(Image.fromarray(g.clip(0, 255).astype(np.uint8)).resize(self.size, Image.BICUBIC), np.uint16); a = np.asarray(im, np.uint16); im = Image.fromarray((255 - (255 - a) * (255 - g) // 255).astype(np.uint8))
        if p.get("vignette"):
            im = Image.fromarray((np.asarray(im, np.float32) * self.vig).astype(np.uint8))
        t = i / self.show.fps
        for q in self.titles:
            if q["t0"] <= t < q["t1"]:
                im = self._title(im, q, t)
        for f, kind in self.wipes:
            im = self._wipe(im, kind, (i - f) / (self.show.fps * .28)) if abs(i - f + .5) < self.show.fps * .28 else im
        k = 1.
        if p.get("fade_in"):
            k = min(k, (i + 1) / max(p["fade_in"] * self.show.fps, 1))
        if p.get("fade_out"):
            k = min(k, (self.total - i) / max(p["fade_out"] * self.show.fps, 1))
        return im if k >= 1 else Image.fromarray((np.asarray(im, np.float32) * k).astype(np.uint8))

    def _title(self, im, q, t):
        W, H = self.size; key = (q["text"], q.get("size", .1)); 
        if key not in self.cache:
            self.cache[key] = text_layer(self.size, q["text"], q.get("size", .1) * H, q.get("colours"), q.get("stroke", "#ffffff"), font=q.get("font"))
        L = self.cache[key]; u = np.clip((t - q["t0"]) / .45, 0, 1); s = 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2 if q.get("pop", True) else 1.; s *= 1 + .018 * math.sin(2 * math.pi * 1.0 * (t - q["t0"])); o = np.clip((q["t1"] - t) / .25, 0, 1); w, h = int(L.width * max(s, .01)), int(L.height * max(s, .01))
        if w < 2 or h < 2:
            return im
        X = L.resize((w, h), Image.LANCZOS); X.putalpha(X.getchannel("A").point(lambda v: int(v * o))) if o < 1 else None; x, y = q.get("at", (.5, .15)); im = im.convert("RGBA"); im.alpha_composite(X, (max(int(x * W - w / 2), 0), max(int(y * H - h / 2), 0))) if w <= W and h <= H else None; return im.convert("RGB")

    def _wipe(self, im, kind, u):
        """u from -1 (start closing) through 0 (cut) to 1 (open)."""
        W, H = self.size; k = min(abs(u), 1.)
        if kind == "iris":
            m = Image.new("L", self.size, 0); r = (k ** .8) * math.hypot(W, H) / 2; ImageDraw.Draw(m).ellipse((W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r), fill=255); return Image.composite(im, Image.new("RGB", self.size, "#ffd12e"), m)
        if kind == "flash":
            return Image.blend(im, Image.new("RGB", self.size, "white"), .75 * (1 - k) ** 2)
        if kind == "dip":
            return Image.blend(Image.new("RGB", self.size, "black"), im, k)
        raise KeyError(f"unknown transition '{kind}': iris, flash, dip")
