"""RING-01/03 section 15: score the native 8K disk-light crops against the exact reference crops.

Metrics (RING-01/02 section 14's): relative luminance error p95 over pixels above 1% of the crop reference's maximum;
largest display-code error; crop flux bias. Both crops (left and right equator crossings) are pooled. The display
error is also split into the graded band (pixel centres within BAND px of the critical curve: the higher-order
images, the pixels RING-01/03 changes) and the rest (ordinary edge pixels of the primary and secondary images). Also collects
the normal-view frame times and table statistics. With --check, scores RING-01/02's own frames to confirm the
metrics reproduce that report's table.
Run from the project venv: python tools/ring03_frames_score.py [--check]
"""
import json
import sys

import numpy as np

from ring01_pixels import display
from ring02_compare import EXPOSURE, LUMA
import ring02_frames as F02
import ring03_frames as F03


BAND = 4.0


def band_mask(r_obs, key):
    """Pixel centres of a crop within BAND 8K pixels of the critical curve (rows bottom-up, as saved)."""
    import ring02_orbit as orb
    c0, r0 = F02.crops(r_obs)[key]
    x = np.arange(F02.P) + c0 + 0.5
    y = np.arange(F02.P) + r0 + 0.5
    lon = (x / F02.W - 0.5) * 2 * np.pi
    lat = (y / F02.H - 0.5) * np.pi
    lo, la = np.meshgrid(lon, lat)
    alpha = np.arccos(np.clip(-np.cos(lo) * np.cos(la), -1, 1))
    return np.abs(alpha - orb.critical_alpha(r_obs)) / (2 * np.pi / F02.W) <= BAND


def score(directory, name, config):
    ref = np.load(directory / f"{name}-reference.npz")
    img = np.load(directory / f"{name}-{config}-disk.npz")
    r_obs = float(ref["observer_radius"])
    errs, codes, band, flux_i, flux_r = [], [], [], 0.0, 0.0
    for key in ("left", "right"):
        rl = ref[key] @ LUMA
        il = img[key] @ LUMA
        mask = rl > 0.01 * rl.max()
        errs.append(np.abs(il[mask] - rl[mask]) / rl[mask])
        codes.append(np.abs(display(il * EXPOSURE) - display(rl * EXPOSURE)).ravel())
        band.append(band_mask(r_obs, key).ravel())
        flux_i += il.sum()
        flux_r += rl.sum()
    meta = json.loads((directory / f"{name}-{config}-display.json").read_text())
    return dict(pixel_error_p95=float(np.percentile(np.concatenate(errs), 95)), codes_max=float(np.concatenate(codes).max()),
                codes_p99=float(np.percentile(np.concatenate(codes), 99)), flux_bias=float(flux_i / flux_r - 1),
                band_codes_max=float(np.concatenate(codes)[np.concatenate(band)].max()),
                band_codes_p99=float(np.percentile(np.concatenate(codes)[np.concatenate(band)], 99)),
                outside_codes_max=float(np.concatenate(codes)[~np.concatenate(band)].max()),
                band_pixels=int(np.concatenate(band).sum()),
                frame_s=meta["wall_s"], cold_s=meta.get("cold_wall_s", float("nan")), samples=meta["temporal_samples"],
                table_stats_cold=meta.get("table_stats_cold"))


def main(check):
    if check:
        for name in F02.STATES:
            for config in F02.CONFIGS:
                if (F02.OUT / f"{name}-{config}-disk.npz").exists():
                    s = score(F02.OUT, name, config)
                    print("RING-01/02", name, config, f"{100 * s['pixel_error_p95']:.1f}% {s['codes_max']:.0f}c {100 * s['flux_bias']:+.1f}%")
        return
    result = {}
    for name in F03.STATES:
        for config in F03.CONFIGS:
            s = score(F03.OUT, name, config)
            result[f"{name} {config}"] = s
            print(name.ljust(13), config.ljust(12), f"p95 {100 * s['pixel_error_p95']:5.1f}%  max {s['codes_max']:5.1f}c  p99 {s['codes_p99']:4.1f}c "
                  f"flux {100 * s['flux_bias']:+5.1f}%  band max {s['band_codes_max']:4.1f}c p99 {s['band_codes_p99']:4.1f}c  outside max {s['outside_codes_max']:5.1f}c  frame {s['frame_s']:6.1f}s ({s['samples']} samples) cold {s['cold_s']:6.1f}s")
    (F03.OUT / "scores.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main("--check" in sys.argv)
