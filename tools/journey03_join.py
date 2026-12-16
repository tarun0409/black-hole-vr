"""JOURNEY-01/03 section 6: are the outer material's known defects visible on the journey? (CPU, stored C200 layers.)

Every pixel of a panorama gets the radius of its disk crossing (float64 ray trace of the falling observer), and the disk's rest-frame
structure is measured as it arrives in the image: in rings of ln r, the relative spread (sd / mean) of scene luminance after dividing
by a smooth fit in direction and radius (Doppler, temperature). Compared across the D1/D2 (about 51 r_g) and D2/D3 (about 153 r_g)
transitions with their neighbours, from observers the journey passes.
Output: renders/refinements/JOURNEY-01/03/join/join.json. Run: python tools/journey03_join.py"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import journey03_layers  # noqa: E402,F401
import journey02_layers as J2  # noqa: E402
from journey02_retarded import trace  # noqa: E402

OUT = J2.ROOT / "renders/refinements/JOURNEY-01/03/join"
EDGES = np.exp(np.linspace(np.log(10), np.log(200), 31))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    out = {}
    H, W = 1024, 2048
    lat = (0.5 - (np.arange(H) + 0.5) / H) * np.pi
    lon = ((np.arange(W) + 0.5) / W - 0.5) * 2 * np.pi
    for s in ("300rg", "150rg", "60rg"):
        disk, _ = J2.load("C200", s)
        y = (disk @ J2.L).reshape(H, 2, W, 2).mean((1, 3))
        on = np.argwhere(y > 0)
        la, lo = lat[on[:, 0]], lon[on[:, 1]]
        # scene axes of the panorama to the tracer's frame: view z (forward, infall) = -outward radial, checked below by the hit rate
        d = np.stack([np.cos(la) * np.sin(lo), np.sin(la), -np.cos(la) * np.cos(lo)], -1)
        rho = np.full((H, W), np.nan)
        r, *_ = trace(J2.STATES[s], d, r_out=200.0, kmax=1, step=0.05)
        rho[on[:, 0], on[:, 1]] = r[:, 0]
        agree = float(np.isfinite(r[:, 0]).mean())
        m = np.isfinite(rho)
        rows = []
        for a, b in zip(EDGES, EDGES[1:]):
            q = m & (rho >= a) & (rho < b)
            if q.sum() < 400:
                rows.append(None)
                continue
            yy, xx = np.nonzero(q)
            az = np.arctan2(np.cos(lat[yy]) * np.sin(lon[xx]), np.sin(lat[yy]))        # direction around the sphere
            v = y[yy, xx]
            # remove the smooth variation with azimuth and radius (Doppler, temperature): a quadratic-Fourier fit of ln brightness
            lr = np.log(rho[yy, xx] / a)
            X = np.stack([np.ones_like(az), np.cos(az), np.sin(az), np.cos(2 * az), np.sin(2 * az), lr, lr * np.cos(az), lr * np.sin(az)], 1)
            fit = np.exp(X @ np.linalg.lstsq(X, np.log(np.maximum(v, v[v > 0].min())), rcond=None)[0])
            ratio = v / fit
            rows.append({"r": float(np.sqrt(a * b)), "pixels": int(q.sum()), "contrast": float(ratio.std() / ratio.mean()), "log_spread": float(np.log(np.maximum(ratio, 1e-3)).std())})
        out[s] = {"disk_pixels_traced_to_the_disk": agree, "rings": rows}
        print(s, f"{agree:.4f}", " ".join(f"{x['r']:.0f}:{x['contrast']:.2f}" for x in rows if x), flush=True)
    (OUT / "join.json").write_bytes(json.dumps(out, indent=1).encode())


if __name__ == "__main__":
    main()
