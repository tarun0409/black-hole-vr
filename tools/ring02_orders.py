"""RING-01/02 section 10: crossings 4 and higher, from the reference patches.

Per patch, for crossings 3, 4 and 5+ (complete D09 field with frequency factors, disk light alone):
  flux share       of the patch's disk light
  pixel share      the largest share of any pixel's disk light
  removal codes    the display change of a pixel if the crossing's light were removed (production display,
                   exposure -0.5 EV): maximum, and pixels changed by more than 4 codes
  width            the x-length (pixels) of the crossing's emitting interval on each line through the critical
                   point's neighbourhood, from the reference geometry (median over the patch's lines)
  uncertainty      standard against fine reference, flux of the crossing
  candidates       per-crossing flux bias of the candidates rendered per crossing (tools/ring02_compare.py)
Run from the project venv: python tools/ring02_orders.py
"""
import json

import numpy as np

import ring02_reference as rr
from ring02_compare import EXPOSURE, OUT as COMPARE, load_reference, reference_image
from ring02_patchref import OUT as REFS, patch_definition
from ring01_pixels import display

OUT = REFS.parent / "orders"
LUMA = rr.LUMA


def widths(name, label, observer_radius):
    defn = patch_definition(name, label)
    ref = rr.Reference(observer_radius, rr.Patch(defn["alpha"], defn["psi"]))
    out = {k: [] for k in (2, 3, 4, 5, 6)}
    for j in range(0, 32, 4):
        y = j - 16 + 0.5
        xc = float(ref.critical_x(np.array([y]))[0])
        if not np.isfinite(xc):
            continue
        x0 = np.floor(xc) - 12
        bps, xs = ref.breakpoints(x0, y, xc, 80)
        # widen the search over 14 pixels on the escaping side, pixel by pixel
        lengths = {k: 0.0 for k in out}
        for px in range(14):
            b, g = ref.breakpoints(x0 + px, y, xc, 80)
            mids = 0.5 * (b[:-1] + b[1:])
            a, p = ref.patch.angles(mids, np.full_like(mids, y))
            r = ref.geometry(a, p)[2]
            for k in out:
                on = (r[:, k - 1] >= rr.R_IN) & (r[:, k - 1] < rr.R_OUT)
                lengths[k] += float(np.diff(b)[on].sum())
        for k in out:
            out[k].append(lengths[k])
    return {k: float(np.median(v)) for k, v in out.items() if v}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    result = {}
    for path in sorted(REFS.glob("*-standard.npz")):
        stem = path.name[:-len("-standard.npz")]
        ref, meta = load_reference(stem)
        fine = load_reference(stem, "fine")
        img, per = reference_image(ref, "H", True)
        lum_per = per @ LUMA                     # (P, P, K)
        total = lum_per.sum(-1)
        codes = display(total * EXPOSURE)
        entry = {"observer_radius": meta["observer_radius"], "patch_flux": float(total.sum())}
        groups = {"3": [2], "4": [3], "5+": list(range(4, rr.KMAX))}
        for name, idx in groups.items():
            part = lum_per[..., idx].sum(-1)
            share = np.where(total > 0, part / np.maximum(total, 1e-30), 0.0)
            removed = np.abs(codes - display((total - part) * EXPOSURE))
            e = dict(flux_share=float(part.sum() / max(total.sum(), 1e-30)), pixel_share_max=float(share.max()),
                     removal_codes_max=float(removed.max()), removal_pixels_over_4=int((removed > 4).sum()),
                     removal_pixels_over_1=int((removed > 1).sum()))
            if fine is not None:
                fper = reference_image(fine[0], "H", True)[1] @ LUMA
                fpart = fper[..., idx].sum(-1)
                e["standard_vs_fine_flux"] = float(part.sum() / max(fpart.sum(), 1e-30) - 1) if fpart.sum() > 0 else None
            entry[f"crossing {name}"] = e
        cmp_path = COMPARE / f"{stem}.json"
        if cmp_path.exists():
            c = json.loads(cmp_path.read_text())["sources"]["H-freq"]
            entry["candidate_order_flux_bias"] = {m: v["order_flux_bias"] for m, v in c.items() if isinstance(v, dict) and "order_flux_bias" in v}
        try:
            name, label = stem.split("-k")[0], "k" + stem.split("-k")[1]
            entry["emitting_width_px_median"] = widths(name, label, meta["observer_radius"])
        except Exception as err:  # noqa: BLE001
            entry["emitting_width_px_median"] = str(err)
        result[stem] = entry
        print(stem, json.dumps({k: v for k, v in entry.items() if k.startswith("crossing") or k.startswith("emitting")})[:600], flush=True)
    (OUT / "orders.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
