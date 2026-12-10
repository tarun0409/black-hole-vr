"""SKY-01/02 finding: the presentation bloom's horizontal pass under-samples its full-resolution source. CPU emulation.

cosmic_engine/postprocess.py renders the horizontal bloom pass into a half-resolution target while sampling the
full-resolution scene; bloom.frag's offsets (0, +-1.384615, +-3.230769) are in target (half-resolution) texels, i.e.
+-2.77 and +-6.46 full-resolution pixels, so the bilinear fetches skip columns and a point source blooms into bars.
The 9-tap "linear sampling" Gaussian it implements is exact only when source and target share a resolution.
This emulates both passes exactly (bilinear fetches at the shader's coordinates; the prefilter is taken as passing the
star's core, i.e. a bright star) for a point star (Gaussian sigma 0.62 px, the catalogue kernel) at sub-pixel positions
across two full-resolution pixels, and reports, per position: the bloom's total energy, its peak, and the halo profile
along the row; and the same for a corrected chain that first downsamples 2 x 2 into the half-resolution grid (one extra
pass) and then blurs there with the same taps, so every column contributes with Gaussian weights.
Run from the project venv: python tools/sky02_bloom.py
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "renders/refinements/SKY-01/02/bloom"
W = 64                                     # full-resolution columns (1-D: the vertical pass is at half resolution, exact)
TAPS = ((0.0, 0.227027), (1.384615, 0.316216), (-1.384615, 0.316216), (3.230769, 0.070270), (-3.230769, 0.070270))


def star_row(x0, sigma=0.62):
    x = np.arange(W) + 0.5
    edges = np.arange(W + 1)
    from math import erf, sqrt
    cdf = np.array([0.5 * (1 + erf((e - x0) / (sqrt(2) * sigma))) for e in edges])
    return np.diff(cdf)                    # pixel-integrated, unit flux


def bilinear(row, xf):
    """Texture fetch of a 1-D row at full-resolution texel coordinate xf (texel centres at i + 0.5), clamp."""
    t = xf - 0.5
    i = np.floor(t).astype(int)
    f = t - i
    a = row[np.clip(i, 0, W - 1)]
    b = row[np.clip(i + 1, 0, W - 1)]
    return (1 - f) * a + f * b


def horizontal(row, corrected=False):
    half = W // 2
    j = np.arange(half)
    out = np.zeros(half)
    for k, w in TAPS:
        xf = 2 * (j + 0.5) + 2 * k         # target texel centre and offset, in full-resolution texels
        if corrected:
            # Downsample first (2 x 2 box into the half-resolution grid), then blur there: offsets in its own texels.
            down = 0.5 * (row[0::2] + row[1::2])
            t = (j + 0.5) + k - 0.5
            i = np.floor(t).astype(int); f = t - i
            out += w * ((1 - f) * down[np.clip(i, 0, half - 1)] + f * down[np.clip(i + 1, 0, half - 1)])
        else:
            out += w * bilinear(row, xf)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    phases = np.linspace(W / 2, W / 2 + 2, 33)
    res = {}
    for corrected in (False, True):
        energy, peak, profiles = [], [], []
        for x0 in phases:
            h = horizontal(star_row(x0), corrected)
            energy.append(h.sum() * 2)     # half-resolution texels are two columns wide
            peak.append(h.max())
            profiles.append(h)
        energy, peak = np.array(energy), np.array(peak)
        key = "downsample then blur" if corrected else "production"
        res[key] = dict(energy_min_max=[float(energy.min()), float(energy.max())], energy_mean=float(energy.mean()),
                        peak_min_max=[float(peak.min() / peak.mean()), float(peak.max() / peak.mean())],
                        profile_at_phase_0=[round(float(x), 4) for x in profiles[0][W // 2 // 2 - 5: W // 2 // 2 + 6]],
                        profile_at_phase_half=[round(float(x), 4) for x in profiles[8][W // 2 // 2 - 5: W // 2 // 2 + 6]])
        print(key, json.dumps(res[key]), flush=True)
    (OUT / "bloom.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
