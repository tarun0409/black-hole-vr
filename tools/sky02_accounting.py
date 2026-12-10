"""SKY-01/02 sections 10-11: resolved/unresolved accounting and magnitude-threshold invariance.

sky02 (accounting v2): one candidate realisation (every star to V_cand = 12.5, exact magnitudes) and its faint map; the
operating limit V = 10, 11, 12 only moves candidates between the resolved catalogue and the unresolved map (identities
shared). Against the analytic expectation (all stars, no cut; the deepest reference):
  whole-sky realised/expected; resolved and unresolved fractions
  angular distribution: realised/expected over 4.2-degree blocks (p5, p50, p95), separately for the resolved part
  latitude-dependent flux (galactic latitude bands) and colour (mean B/R of the total light) per band
  memory (GPU records) and costs
The SKY-01/01 control (accounting v1): its realised total against the same model's expectation (v2's expected map;
the models are identical, the realisations differ): the light its voxel/line-of-sight mismatch drops, by latitude.
Monte Carlo variance: per-block realised/expected spread at matched resolution, compared with the threshold effect.
Run from the project venv: python tools/sky02_accounting.py
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import sky_catalogue as SC  # noqa: E402
from cosmic_engine import sky_model as SM  # noqa: E402

OUT = ROOT / "renders/refinements/SKY-01/02/accounting"
L = SC.LUMA


def blocks(img, k=12):
    h, w = img.shape[:2]
    return img[: h // k * k, : w // k * k].reshape(h // k, k, w // k, k, *img.shape[2:]).sum((1, 3))


def star_map(direction, rgb, shape):
    """Flux per fine-grid pixel of stars (galactic directions)."""
    h, w = shape
    b = np.arcsin(np.clip(direction[:, 2], -1, 1)); l = np.arctan2(direction[:, 1], direction[:, 0]) % (2 * np.pi)
    r = np.clip(((0.5 - b / np.pi) * h).astype(int), 0, h - 1); c = np.clip((l / (2 * np.pi) * w).astype(int), 0, w - 1)
    out = np.zeros((h, w, 3))
    for ch in range(3):
        np.add.at(out[:, :, ch], (r, c), rgb[:, ch])
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    s2 = SC.preset("sky02")
    cand_npz = dict(np.load(SC.CACHE / f"candidates-{s2.key()}.npz"))
    cand = SM.Candidates(*(cand_npz[k] for k in ("direction", "v", "mv", "distance", "teff", "av", "kind", "rgb", "pixel")))
    faint, expected, omega = cand_npz["faint"], cand_npz["expected"], cand_npz["omega"]
    shape = faint.shape[:2]
    om = omega[:, None]
    exp_flux = expected * om[..., None]                          # flux per pixel (expected)
    lat = np.degrees((0.5 - (np.arange(shape[0]) + 0.5) / shape[0]) * np.pi)
    bands = [(0, 5), (5, 10), (10, 20), (20, 40), (40, 90)]
    report = {"candidates": int(cand.v.size), "v_cand": float(cand_npz.get("v_cand", 12.5)) if "v_cand" in cand_npz else 12.5}
    exp_total = float((exp_flux @ L).sum())
    for v_lim in (10.0, 11.0, 12.0):
        began = time.perf_counter()
        keep, unresolved = SM.split(cand, faint, omega, v_lim)
        split_s = time.perf_counter() - began
        res_flux = star_map(cand.direction[keep], cand.rgb[keep], shape)
        un_flux = unresolved * om[..., None]
        tot = res_flux + un_flux
        rb, eb = blocks(tot @ L), blocks(exp_flux @ L)
        ratio = rb / eb
        e = dict(resolved_stars=int(keep.sum()), gpu_record_bytes=int(keep.sum() * 32), split_s=split_s,
                 realised_over_expected=float((tot @ L).sum() / exp_total),
                 resolved_fraction=float((res_flux @ L).sum() / (tot @ L).sum()),
                 unresolved_fraction=float((un_flux @ L).sum() / (tot @ L).sum()),
                 block_ratio_p5_p50_p95=[float(x) for x in np.percentile(ratio, [5, 50, 95])], by_latitude={})
        for lo, hi in bands:
            m = (np.abs(lat) >= lo) & (np.abs(lat) < hi)
            t = tot[m].sum((0, 1)); x = exp_flux[m].sum((0, 1))
            e["by_latitude"][f"{lo}-{hi}"] = dict(realised_over_expected=float((t @ L) / (x @ L)), colour_b_over_r=float(t[2] / t[0]),
                                                   expected_b_over_r=float(x[2] / x[0]))
        report[f"V<={v_lim:g}"] = e
        print(v_lim, json.dumps({k: v for k, v in e.items() if k != "by_latitude"}), flush=True)
    # Threshold invariance across limits: the same realisation, so per-block totals must agree exactly.
    totals = []
    for v_lim in (10.0, 11.0, 12.0):
        keep, unresolved = SM.split(cand, faint, omega, v_lim)
        totals.append(blocks((star_map(cand.direction[keep], cand.rgb[keep], shape) + unresolved * om[..., None]) @ L))
    report["threshold_invariance_max_block_rel_diff"] = float(max(np.abs(totals[1] / totals[0] - 1).max(), np.abs(totals[2] / totals[0] - 1).max()))
    # The control (v1): its realised total against the model's expectation.
    s1 = SC.preset("sky01")
    m1 = SC.model_catalogue(s1)
    d1 = m1["diffuse"]                                                     # radiance on the same (512, 1024) galactic grid
    t1 = star_map(m1["direction"], m1["rgb"], shape) + d1 * om[..., None]
    report["control_v1"] = dict(realised_over_expected=float((t1 @ L).sum() / exp_total), by_latitude={})
    for lo, hi in bands:
        m = (np.abs(lat) >= lo) & (np.abs(lat) < hi)
        report["control_v1"]["by_latitude"][f"{lo}-{hi}"] = float((t1[m].sum((0, 1)) @ L) / (exp_flux[m].sum((0, 1)) @ L))
    # Where v1 loses light: stars whose own line of sight pushes them beyond the limit (dropped), estimated as the
    # difference of v1's realised total and the expectation, compared with v2's realisation (Monte Carlo reference).
    report["v2_realisation_over_expected"] = report["V<=11"]["realised_over_expected"]
    print("control v1", json.dumps(report["control_v1"]), flush=True)
    print("threshold invariance (max block rel. diff)", report["threshold_invariance_max_block_rel_diff"])
    (OUT / "accounting.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
