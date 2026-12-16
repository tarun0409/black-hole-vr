"""JOURNEY-01/04 section 4 (CPU): is the residual grid fixed in the disk while the filaments move through it?

Uses the native 60 fps clips of journey04_d3.py. Per frame: the complex fold of h^2 at the texel period. If the grid is fixed in disk coordinates the
phase does not change, and the fold of the whole clip equals the mean of the per-frame amplitudes (coherence 1). The filaments' motion is measured
independently: the same fine structure h, resampled to polar disk coordinates, is cross-correlated between frames 42 apart (0.7 s).
Output: renders/refinements/JOURNEY-01/04/d3/grid-motion.json. Run: python tools/journey04_grid_motion.py"""
import math

import numpy as np

from journey04_d3 import PATH, TEXEL, TEXEL2, box, domain_weights, fine_part, mapping
from journey04_state import save_json

GAP = 42


def run(place, variant):
    d = np.load(PATH / f"motion-{place}-{variant}.npz")
    rows, crops, x0, y0 = d["rows"], d["crops"], int(d["x0"]), int(d["y0"])
    texel = (TEXEL if place == "190" else TEXEL2)[variant]
    z, rms, shifts = [], [], []
    for k in range(0, len(rows) - GAP, 6):
        rho, dx, dy = mapping(rows[k][1], x0, y0, n=51)
        h, m = fine_part(crops[k])
        w3 = domain_weights(rho)
        use = (m > 3) & ((w3 > 0.99) if place == "190" else (w3 < 0.01) & (rho > 55))
        e = (h[use] ** 2).astype(float)
        z.append([(e * np.exp(-2j * math.pi * c[use] / texel)).sum() / e.sum() for c in (dx, dy)])
        rms.append(float(np.sqrt(((h * m)[use] ** 2).mean())))
        # rotation: correlate this frame with frame k+GAP looked up at the disk points turned by a trial angle (nearest pixel through phi/rho bins)
        rho2, dx2, dy2 = mapping(rows[k + GAP][1], x0, y0, n=51)
        h2 = fine_part(crops[k + GAP])[0]
        lr = math.log(np.median(rho[use]))
        want = np.median(rho[use]) ** -1.5 * (rows[k + GAP][2] - rows[k][2])
        sel = use & (np.abs(np.log(rho) - lr) < 0.03)
        step = want / 16
        centre = np.arctan2(np.sin(np.arctan2(dy[sel], dx[sel])).mean(), np.cos(np.arctan2(dy[sel], dx[sel])).mean())
        turn = lambda a, b: np.angle(np.exp(1j * (np.arctan2(b, a) - centre)))
        nb = 60
        grid = lambda val, r, p, s: (np.bincount(s[0], val, s[1]), np.bincount(s[0], minlength=s[1]))
        best = []
        lo, hi = turn(dx[sel], dy[sel]).min(), turn(dx[sel], dy[sel]).max()
        na = max(int((hi - lo) / step), 40)
        def polar(h_, r_, a_, b_):
            q = np.abs(np.log(r_) - lr) < 0.03
            i = ((np.log(r_[q]) - lr + 0.03) / 0.06 * nb).astype(int).clip(0, nb - 1)
            j = ((turn(a_[q], b_[q]) - lo) / step).astype(int)
            ok = (j >= 0) & (j < na)
            s = np.bincount(i[ok] * na + j[ok], h_[q][ok], nb * na)
            c = np.bincount(i[ok] * na + j[ok], minlength=nb * na)
            return (s / np.maximum(c, 1)).reshape(nb, na), (c > 0).reshape(nb, na)
        a, ca = polar(h, rho, dx, dy)
        b, cb = polar(h2, rho2, dx2, dy2)
        for s in range(-32, 33):
            A, B = (a[:, :na - s], b[:, s:]) if s >= 0 else (a[:, -s:], b[:, :s])
            C = (ca[:, :na - s] & cb[:, s:]) if s >= 0 else (ca[:, -s:] & cb[:, :s])
            best.append((float((A * B)[C].sum() / math.sqrt((A[C] ** 2).sum() * (B[C] ** 2).sum())), s / 16))
        shifts.append(max(best))
    z = np.array(z)
    amp = np.abs(z).mean(0)
    i = int(np.argmax(amp))
    out = {"per_frame_fold_xy": amp.tolist(), "whole_clip_fold_xy": np.abs(z.mean(0)).tolist(), "coherence_stronger_axis": float(abs(z.mean(0)[i]) / amp[i]),
           "phase_spread_deg": float(np.degrees(np.abs(np.angle(z[:, i] / z[:, i].mean())).max())), "fine_rms_codes": float(np.mean(rms)),
           "filament_shift_over_kepler_median": float(np.median([s for _, s in shifts])), "correlation": float(np.median([c for c, _ in shifts]))}
    print(place, variant, out, flush=True)
    return out


if __name__ == "__main__":
    save_json(PATH / "grid-motion.json", {f"{p} {v}": run(p, v) for p, v in (("190", "control"), ("190", "crop"), ("190", "ultra"), ("60", "crop"), ("60", "fine23"))})
