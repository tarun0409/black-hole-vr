"""TEMPORAL-01/02 section 14: rendering and delivery residuals in one domain.

The full-sphere frames of temporal02_fullsphere.py (actual I6-REF display, 7680 x 3840) give, for the same frames:
  rendering residual  candidate display frame - 64-sample exact-field reference display frame
  delivery residual   decode(encode(candidate)) - candidate, with the production delivery settings (x265 10-bit 4:2:0,
                      CRF 12, left chroma siting, BT.709 limited range), the candidate frames encoded as one sequence
Both are measured as 10-bit R'G'B' codes (the master's domain: round(v * 1023 / 65535)), on BT.709 luma of those codes and
on the largest channel difference, over the same regions (all; disk; star peaks; near-black, from the reference frame as in
TEMPORAL-01/01's encoder masks), with the same statistics (RMS, p95, p99, p99.9, max, pixels above 1 and 4 codes). The
frames are 10885 and 10886 (consecutive, 14 r_g); 13682 and 14400 follow as separate scenes in the same sequence, so their
inter prediction is from an unrelated frame (an intra-like worst case, noted in the output). Scene-linear and display-linear
residuals are not formed here: the encoder acts only on the encoded R'G'B' codes.
Run from the project venv after the full-sphere renders: python tools/temporal02_metrics.py [candidate ...]"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import temporal01_encode as E1  # noqa: E402
from cosmic_engine import production as P  # noqa: E402

FS = ROOT / "renders/refinements/TEMPORAL-01/02/fullsphere"
OUT = ROOT / "renders/refinements/TEMPORAL-01/02/metrics"
FRAMES = (10885, 10886, 13682, 14400)
W, H = 7680, 3840
VF = "scale=out_color_matrix=bt709:out_range=tv:out_chroma_loc=left,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
X265 = ["-c:v", "libx265", "-preset", "medium", "-crf", "12", "-profile:v", "main10", "-tag:v", "hvc1",
        "-x265-params", "log-level=error:keyint=120:min-keyint=120:no-open-gop=1:scenecut=0:chromaloc=0", "-pix_fmt", "yuv420p10le"]


def codes(rgb16):
    return np.round(rgb16.astype(np.float32) * (1023.0 / 65535.0))


def stats(diff_luma, diff_max, mask):
    a, m = np.abs(diff_luma[mask]), diff_max[mask]
    if not a.size:
        return None
    return {"pixels": int(a.size), "luma_rms": float(np.sqrt((a ** 2).mean())), "luma_p95": float(np.percentile(a, 95)),
            "luma_p99": float(np.percentile(a, 99)), "luma_p999": float(np.percentile(a, 99.9)), "luma_max": float(a.max()),
            "max_channel_p99": float(np.percentile(m, 99)), "max_channel_max": float(m.max()),
            "pixels_over_1": int((m > 1.0).sum()), "pixels_over_4": int((m > 4.0).sum())}


def encode(candidate):
    """Encode the candidate's frames as one sequence through a lossless FFV1 intermediate; return the decoded frames."""
    OUT.mkdir(parents=True, exist_ok=True)
    master = OUT / f"{candidate}-master.mkv"
    p = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gbrp10le", "-s", f"{W}x{H}",
                          "-r", "60", "-i", "-", "-c:v", "ffv1", "-level", "3", str(master)], stdin=subprocess.PIPE)
    for f in FRAMES:
        p.stdin.write(P.planes(np.load(FS / f"{candidate}-{f}.npy")).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError("FFV1 intermediate failed")
    out = OUT / f"{candidate}-crf12.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(master), "-vf", VF, *X265, "-r", "60", str(out)], check=True)
    master.unlink()
    return out


def main(candidates):
    res = {}
    for cand in candidates:
        mp4 = encode(cand)
        decoded = E1.frames_of(mp4, "scale=in_color_matrix=bt709:in_range=tv:in_chroma_loc=left")
        res[cand] = {"encoded_bytes": mp4.stat().st_size, "frames": {}}
        for f, dec in zip(FRAMES, decoded):
            ref = codes(np.load(FS / f"reference-{f}.npy"))
            cnd = codes(np.load(FS / f"{cand}-{f}.npy"))
            dec = dec.astype(np.float32)
            masks = E1.masks_of(ref)
            row = {}
            for name, d in (("rendering", cnd - ref), ("delivery", dec - cnd), ("both", dec - ref)):
                dl, dm = d @ E1.WEIGHTS, np.abs(d).max(-1)
                row[name] = {g: stats(dl, dm, mk) for g, mk in masks.items()}
            res[cand]["frames"][str(f)] = row
            print(cand, f, {k: {g: round(v["luma_p99"], 3) for g, v in r.items() if v} for k, r in row.items()}, flush=True)
            del ref, cnd, dec, masks
    res["note"] = ("10885/10886 are consecutive; 13682 and 14400 are separate scenes in the same sequence, so their inter "
                   "prediction is from an unrelated frame. Masks come from the reference frame (TEMPORAL-01/01 encoder masks).")
    (OUT / "metrics.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:] or ["production", "sched-refine"])
