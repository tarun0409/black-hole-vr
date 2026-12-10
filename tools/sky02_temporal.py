"""SKY-01/02 section 19: controlled temporal tests of the sky02 catalogue, hybrid and galaxy paths.

  pan        one star 30 degrees from the hole, 60-degree perspective at 1280 px, the camera yawed in 0.1-pixel steps over
             two pixels: explicit hybrid star ("star") and kernel-path star ("kstar", bright_n = 0). A correct point
             spread keeps the flux constant and the centroid linear in the pan; the peak varies with the sub-pixel phase
             by design (the kernel is about 0.62 px)
  critical   the 4,096 equal bright synthetic stars (sky02_occult "bright"), the photon-sphere "inner" field (disk edge,
             higher-order images, critical curve), 16 consecutive frames at 30 FPS of the film clock: production (425 px)
             against the 8x reference, both through the disk (ring view "sky"); covers stars crossing pixel boundaries,
             explicit/fallback transitions near the hole, occultation and images moving across disk boundaries
  galaxy     the south-side galaxy at its partial-occultation radius (sky02_occult), 16 frames at 30 FPS: deformation and
             occultation of a structured extended source
Temporal error (critical, galaxy): per frame field flux ratio production / reference; frame-to-frame flux change
error |dP/P - dR/R|; per-pixel flicker error RMS((P_k+1 - P_k) - (R_k+1 - R_k)) / mean(R) (the part of the frame-to-frame
change that the reference does not have).
Run from the project venv after tools/sky02_occult.py: python tools/sky02_temporal.py
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import sky02_occult as O  # noqa: E402

OUT = ROOT / "renders/refinements/SKY-01/02/temporal"
LUMA = O.LUMA
FRAMES, DT, K = 16, 1.0 / 30.0, 8


def run(*args):
    subprocess.run([sys.executable, O.__file__, "--render", *map(str, args)], check=True)


def pan():
    from lens02_frames import states
    t = states()["cut-14rg"]
    a = np.radians(30.0)
    d = np.array([np.sin(a) * np.cos(0.3), np.sin(a) * np.sin(0.3), -np.cos(a)])    # 30 degrees from the hole
    yaw0, pitch0 = float(np.degrees(np.arctan2(d[0], -d[2]))), float(np.degrees(np.arcsin(d[1])))
    px = 60.0 / 1280
    out = {}
    for kind in ("star", "kstar"):
        rows = []
        for k in range(21):
            p = OUT / f"pan-{kind}-{k:02d}.npy"
            if not p.exists():
                run(f"t{t}", "economical", "sky", yaw0 + 0.1 * k * px, pitch0, 1280, f"{kind}:{d[0]},{d[1]},{d[2]},1e-5", p, "perspective", 60.0)
            img = np.load(p) @ LUMA
            y, x = np.unravel_index(img.argmax(), img.shape)
            win = img[y - 6:y + 7, x - 6:x + 7]
            yy, xx = np.mgrid[y - 6:y + 7, x - 6:x + 7]
            rows.append((float(win.sum()), float(win.max()), float((win * xx).sum() / win.sum())))
        f, pk, cx = map(np.array, zip(*rows))
        fit = np.polyfit(np.arange(21), cx, 1)
        out[kind] = dict(flux_cv=float(f.std() / f.mean()), flux_range=[float(f.min() / f.mean()), float(f.max() / f.mean())],
                         peak_range=[float(pk.min() / pk.mean()), float(pk.max() / pk.mean())],
                         centroid_slope_px_per_step=float(fit[0]),
                         centroid_residual_px_max=float(np.abs(cx - np.polyval(fit, np.arange(21))).max()))
        print("pan", kind, json.dumps(out[kind]), flush=True)
    return out


def sequence(name, t0, yaw, pitch, case):
    n = O.N
    P, R = [], []
    for k in range(FRAMES):
        t = t0 + (k - FRAMES // 2) * DT
        for tag, size in (("prod", n), ("ref", n * K)):
            p = OUT / f"{name}-{tag}-{k:02d}.npy"
            if not p.exists():
                run(f"t{t}", "economical", "sky", yaw, pitch, size, case, p)
        P.append(np.load(OUT / f"{name}-prod-{k:02d}.npy") @ LUMA)
        R.append((np.load(OUT / f"{name}-ref-{k:02d}.npy") @ LUMA).reshape(n, K, n, K).mean((1, 3)))
    P, R = np.array(P), np.array(R)
    fp, fr = P.sum((1, 2)), R.sum((1, 2))
    ratio = fp / fr
    dp, dr = np.diff(fp) / fp[:-1], np.diff(fr) / fr[:-1]
    flick = np.sqrt((((P[1:] - P[:-1]) - (R[1:] - R[:-1])) ** 2).mean((1, 2))) / R.mean()
    flick_ref = np.sqrt(((R[1:] - R[:-1]) ** 2).mean((1, 2))) / R.mean()
    e = dict(flux_ratio_mean=float(ratio.mean()), flux_ratio_range=[float(ratio.min()), float(ratio.max())],
             flux_ratio_std=float(ratio.std()),
             frame_change_error_max=float(np.abs(dp - dr).max()), reference_frame_change_max=float(np.abs(dr).max()),
             pixel_flicker_error_mean=float(flick.mean()), reference_pixel_change_mean=float(flick_ref.mean()))
    print(name, json.dumps(e), flush=True)
    np.savez_compressed(OUT / f"{name}-series.npz", prod=P.astype(np.float32), ref=R.astype(np.float32))
    return e


def main():
    from lens02_frames import states
    OUT.mkdir(parents=True, exist_ok=True)
    result = dict(pan=pan())
    yaw, pitch = O.star_fields("photon-sphere")["inner"]
    result["critical"] = sequence("critical", states()["photon-sphere"], yaw, pitch, "bright")
    rad, _, (gy, gp) = O.galaxy_field()
    result["galaxy"] = dict(radius=rad, **sequence("galaxy", O.film_time(f"r{rad:g}"), gy, gp, "galaxy"))
    (OUT / "temporal.json").write_text(json.dumps(result, indent=1))
    strips()


def strips():
    """Contact strip of the critical and galaxy sequences: production over reference, every other frame."""
    from PIL import Image, ImageDraw
    rows = []
    for name in ("critical", "galaxy"):
        z = np.load(OUT / f"{name}-series.npz")
        s = max(np.percentile(z["ref"], 99.7), 1e-30)
        enc = lambda a: Image.fromarray((np.clip(a / s, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).resize((160, 160), Image.LANCZOS)
        row = Image.new("L", (8 * 162, 2 * 162 + 14), 20)
        for j, k in enumerate(range(0, FRAMES, 2)):
            row.paste(enc(z["prod"][k]), (j * 162, 14)); row.paste(enc(z["ref"][k]), (j * 162, 176))
        ImageDraw.Draw(row).text((3, 1), f"{name}: production (top) / reference (bottom), every other frame at 30 FPS", fill=230)
        rows.append(row)
    s = Image.new("L", (rows[0].width, sum(r.height for r in rows) + 4), 0)
    y = 0
    for r in rows:
        s.paste(r, (0, y)); y += r.height + 4
    s.save(OUT / "temporal-strips.png")


if __name__ == "__main__":
    main()
