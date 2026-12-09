"""Small PIL line charts for the RING-01/02 diagnostics (no plotting library in the project venv).

Categorical colours follow the validated reference palette of the data-visualisation guidance (fixed order),
thin 2 px lines, recessive grid and axes, a legend for two or more series, text in text colours only.
"""
from PIL import Image, ImageDraw, ImageFont
import numpy as np

SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2"]
TEXT, MUTED, GRID, SURFACE = "#191919", "#666666", "#e5e5e5", "#ffffff"


def font(size=14):
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


class Chart:
    def __init__(self, width, height, title, xlabel, ylabel, xlim, ylim, xlog=False, ylog=False, right=20):
        self.img = Image.new("RGB", (width, height), SURFACE)
        self.d = ImageDraw.Draw(self.img)
        self.box = (78, 46, width - right, height - 58)
        self.xlim, self.ylim, self.xlog, self.ylog = xlim, ylim, xlog, ylog
        self.f, self.fs = font(15), font(12)
        self.d.text((self.box[0], 12), title, fill=TEXT, font=self.f)
        self.d.text(((self.box[0] + self.box[2]) // 2, height - 24), xlabel, fill=MUTED, font=self.fs, anchor="mm")
        self.d.text((14, (self.box[1] + self.box[3]) // 2), ylabel, fill=MUTED, font=self.fs, anchor="lm")
        self.legend_items = []

    def _t(self, v, lim, log):
        v = np.asarray(v, float)
        if log:
            return (np.log10(np.maximum(v, 1e-300)) - np.log10(lim[0])) / (np.log10(lim[1]) - np.log10(lim[0]))
        return (v - lim[0]) / (lim[1] - lim[0])

    def xy(self, x, y):
        x0, y0, x1, y1 = self.box
        tx, ty = self._t(x, self.xlim, self.xlog), self._t(y, self.ylim, self.ylog)
        return x0 + tx * (x1 - x0), y1 - ty * (y1 - y0)

    def axes(self, xticks, yticks, xfmt="{:g}", yfmt="{:g}"):
        x0, y0, x1, y1 = self.box
        for v in yticks:
            _, py = self.xy(self.xlim[0], v)
            self.d.line([(x0, py), (x1, py)], fill=GRID, width=1)
            self.d.text((x0 - 6, py), yfmt.format(v), fill=MUTED, font=self.fs, anchor="rm")
        for v in xticks:
            px, _ = self.xy(v, self.ylim[0])
            self.d.line([(px, y0), (px, y1)], fill=GRID, width=1)
            self.d.text((px, y1 + 6), xfmt.format(v), fill=MUTED, font=self.fs, anchor="mt")
        self.d.rectangle(self.box, outline="#bdbdbd", width=1)

    def line(self, x, y, colour, label=None, width=2, dash=False):
        x, y = np.asarray(x, float), np.asarray(y, float)
        ok = np.isfinite(x) & np.isfinite(y)
        if self.ylog:
            ok &= y > 0
        pts = [self.xy(a, b) for a, b in zip(x[ok], y[ok])]
        pts = [(float(np.clip(px, self.box[0], self.box[2])), float(np.clip(py, self.box[1], self.box[3]))) for px, py in pts]
        if len(pts) > 1:
            if dash:
                for a, b in zip(pts[::2], pts[1::2]):
                    self.d.line([a, b], fill=colour, width=width)
            else:
                self.d.line(pts, fill=colour, width=width, joint="curve")
        for p in pts if len(pts) < 40 else []:
            self.d.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], fill=colour, outline=SURFACE, width=2)
        if label:
            self.legend_items.append((label, colour))

    def hband(self, lo, hi, colour="#d9d9d9"):
        x0, _, x1, _ = self.box
        _, a = self.xy(self.xlim[0], hi)
        _, b = self.xy(self.xlim[0], lo)
        self.d.rectangle([x0 + 1, max(a, self.box[1]), x1 - 1, min(b, self.box[3])], fill=colour)

    def vline(self, x, colour=MUTED, label=None):
        px, _ = self.xy(x, self.ylim[0])
        if self.box[0] <= px <= self.box[2]:
            self.d.line([(px, self.box[1]), (px, self.box[3])], fill=colour, width=1)
            if label:
                self.d.text((px + 3, self.box[1] + 3), label, fill=MUTED, font=self.fs)

    def legend(self, x=None, y=None):
        x = self.box[0] + 10 if x is None else x
        y = self.box[1] + 8 if y is None else y
        for i, (label, colour) in enumerate(self.legend_items):
            yy = y + 18 * i
            self.d.line([(x, yy + 7), (x + 18, yy + 7)], fill=colour, width=3)
            self.d.text((x + 24, yy), label, fill=TEXT, font=self.fs)

    def save(self, path):
        self.img.save(path)
