"""RING-01/02 sections 7-11 and 14: candidates against the boundary-aware reference, with complementary metrics.

For each patch (tools/ring02_patchref.py reference, tools/ring02_candidates.py images) and source:
  masks       from the reference with source A (geometry only): pixels whose disk light is mostly crossing 1, 2,
              3, or >= 4, and every pixel with disk light
  relative    |candidate - reference| / patch-mean reference (the RING-01/01 metric), p95 / p99 / max
  absolute    |candidate - reference| in scene-linear luminance (exposure 1), p95 / p99 / max
  pixel       |candidate - reference| / reference over pixels above 1% of the patch maximum, p95 / max
  flux bias   sum(candidate - reference) / sum(reference), whole patch and per mask; per crossing for the
              methods rendered per crossing
  codes       production display (exposure -0.5 EV, wide-shoulder curve; ring01_pixels.display) of the disk light
              alone, candidate against reference, p99 / max and pixels > 4 codes
  reference   the same metrics between the standard and fine references where the fine one exists
Adaptive rules are emulated per pixel from the uniformly rendered budgets and the S1 probe (kappa_alpha,
kappa_psi, the first contributing crossing, the inner-edge straddle):
  final-exact       flagged pixels (kappa > 0.03 or straddle > 0.02) at 4 x 4 per S1 sample
  kappa-16          flagged pixels whose first crossing is >= 3 at 16 x 16 per S1 sample, other flagged at 4 x 4
                    (the iteration-01 proposal)
  iso-adaptive      flagged pixels at K x K per S1 sample, K = 2^ceil(log2(kappa / 0.05)) within [4, 32]
  aniso-adaptive    flagged pixels at n_alpha x n_psi per pixel, n_alpha = 2^ceil(log2(2 kappa_alpha / 0.05))
                    within [16, 512], n_psi from the available budgets
  near-*            pixels overlapping the third-order band (from the critical point to the tabulated reach on the
                    escaping side, plus half a pixel), from geometry alone, at the named budget; elsewhere final-exact
Rays per pixel are reported for each rule (the cost of an adaptive pass in rays, not GPU time).
Run from the project venv: python tools/ring02_compare.py [state-patch ...]
"""
import json
import sys

import numpy as np

from ring01_pixels import display
from ring02_candidates import ANISO, GRADED, ISO, OUT as CANDS
from ring02_patchref import OUT as REFS

LUMA = np.array([0.2126, 0.7152, 0.0722])
EXPOSURE = 2 ** -0.5
OUT = REFS.parent / "compare"


def load_reference(stem, quality="standard"):
    path = REFS / f"{stem}-{quality}.npz"
    if not path.exists():
        return None
    z = np.load(path)
    meta = json.loads(str(z["meta"]))
    return {k: z[k] for k in z.files if k != "meta"}, meta


def reference_image(ref, source, freq):
    """Disk-only reference (P, P, 3) and per crossing (P, P, K, 3) for a tools/lens03_disk source letter."""
    tag = "freq" if freq else "nofreq"
    if source == "H":
        per = ref[f"disk_F_{tag}"].astype(np.float64) + ref[f"disk_G_{tag}"]
    else:
        per = ref[f"disk_{source}_{tag}"].astype(np.float64)
    return per.sum(2), per


def candidate(c, method, source, freq, order=None):
    tag = "freq" if freq else "nofreq"
    suffix = f"|order-{order}" if order else ""
    if source == "H":
        return c[f"{method}|F-{tag}{suffix}"].astype(np.float64) + c[f"{method}|G-{tag}{suffix}"]
    return c[f"{method}|{source}-{tag}{suffix}"].astype(np.float64)


def masks(ref):
    per = reference_image(ref, "A", False)[1] @ LUMA            # (P, P, K)
    total = per.sum(-1)
    dominant = np.argmax(per, -1) + 1
    lit = total > 1e-9 * max(total.max(), 1e-30)
    return {"order-1": lit & (dominant == 1), "order-2": lit & (dominant == 2), "order-3": lit & (dominant == 3),
            "order-4+": lit & (dominant >= 4), "lit": lit}


def metrics(img, ref, mask_sets):
    li, lr = img @ LUMA, ref @ LUMA
    mean = max(lr.mean(), 1e-30)
    err = np.abs(li - lr)
    out = {"flux_bias": float(li.sum() / max(lr.sum(), 1e-30) - 1)}
    ci, cr = display(li * EXPOSURE), display(lr * EXPOSURE)
    dc = np.abs(ci - cr)
    big = lr > 0.01 * lr.max()
    for name, m in mask_sets.items():
        if m.sum() < 1:
            continue
        e = err[m]
        rel = e / mean
        sel = m & big
        pix = (err[sel] / lr[sel]) if sel.any() else np.zeros(1)
        out[name] = dict(pixels=int(m.sum()), rel_p95=float(np.percentile(rel, 95)), rel_p99=float(np.percentile(rel, 99)),
                         rel_max=float(rel.max()), abs_p95=float(np.percentile(e, 95)), abs_max=float(e.max()),
                         pixel_p95=float(np.percentile(pix, 95)), pixel_max=float(pix.max()),
                         flux_bias=float(li[m].sum() / max(lr[m].sum(), 1e-30) - 1),
                         codes_p99=float(np.percentile(dc[m], 99)), codes_max=float(dc[m].max()),
                         codes_over_4=int((dc[m] > 4).sum()))
    return out


def near_mask(meta, escaping=None, captured=0.5):
    """Pixels overlapping the band from the critical point to the third-order reach on the escaping side (x < x_c),
    plus half a pixel (`captured` on the captured side): the geometric flag of graded sub-sampling, as
    shaders/lens_disk.glsl lens_graded_near with cosmic_engine.lens.graded_reach (no radiance needed)."""
    import ring02_reference as rr
    from lens03_disk import PITCH
    sys.path.insert(0, str(REFS.parents[4]))
    from cosmic_engine.lens import graded_reach
    if escaping is None:
        escaping = graded_reach(meta["observer_radius"]) / PITCH + 0.5
    ref = rr.Reference(meta["observer_radius"], rr.Patch(meta["alpha"], meta["psi"]))
    mask = np.zeros((32, 32), bool)
    for j in range(32):
        ys = j - 16 + np.array([0.0, 0.5, 1.0])
        xc = ref.critical_x(ys)
        for x in xc[np.isfinite(xc)]:
            for i in range(32):
                lo, hi = i - 16, i - 15
                if lo <= x + captured and hi >= x - escaping:
                    mask[j, i] = True
    return mask


def adaptive(c, source, freq, probe, near=None):
    """Per-pixel emulations of the adaptive rules and their rays per pixel."""
    ka, kp, order, edge = probe[..., 0], probe[..., 1], probe[..., 2], probe[..., 3]
    kappa = np.maximum(ka, kp)
    flag = (kappa > 0.03) | (edge > 0.02)
    s1 = candidate(c, "economical-exact", source, freq)
    have = lambda m: f"{m}|A-nofreq" in c.files
    img = {k: candidate(c, f"iso-{k}", source, freq) for k in ISO if have(f"iso-{k}")}
    an = {(a, b): candidate(c, f"aniso-{a}x{b}", source, freq) for a, b in ANISO}
    rules = {}
    rules["final-exact"] = (np.where(flag[..., None], img[4], s1), np.where(flag, 64, 4))
    k16 = flag & (order >= 3)
    rules["kappa-16"] = (np.where(k16[..., None], img[16], np.where(flag[..., None], img[4], s1)),
                         np.where(k16, 1024, np.where(flag, 64, 4)))
    K = np.clip(2 ** np.ceil(np.log2(np.maximum(kappa, 1e-9) / 0.05)), 4, 32)
    iso = s1.copy()
    rays = np.full(kappa.shape, 4.0)
    for k in img:
        sel = flag & (K == k)
        iso[sel] = img[k][sel]
        rays[sel] = 4 * k * k
    rules["iso-adaptive"] = (iso, rays)
    na = np.clip(2 ** np.ceil(np.log2(np.maximum(2 * ka, 1e-9) / 0.05)), 16, 512)
    ani = s1.copy()
    rays = np.full(kappa.shape, 4.0)
    for a, b in ANISO:
        sel = flag & (na == a)
        ani[sel] = an[(a, b)][sel]
        rays[sel] = a * b
    rules["aniso-adaptive"] = (ani, rays)
    if near is not None:
        # Geometric flag (near the critical curve) for the higher-order budget, the probe flag elsewhere.
        base, base_rays = rules["final-exact"]
        for label, img_n, rays_n in ([(f"near-iso-{k}", img[k], 4 * k * k) for k in (8, 16, 32)]
                                     + [(f"near-aniso-{a}x{b}", an[(a, b)], a * b) for a, b in ANISO if a >= 128]
                                     + [(f"near-graded-{a}x{b}", candidate(c, f"graded-{a}x{b}", source, freq), a * b)
                                        for a, b in GRADED if have(f"graded-{a}x{b}")]):
            rules[label] = (np.where(near[..., None], img_n, base), np.where(near, rays_n, base_rays))
    for name, (_, r) in rules.items():
        rules[name] = (rules[name][0], float(r.mean()), float(r.max()), float(flag.mean()))
    return rules


def compare(stem):
    loaded = load_reference(stem)
    cpath = CANDS / f"{stem}.npz"
    if loaded is None or not cpath.exists():
        return None
    ref, meta = loaded
    fine = load_reference(stem, "fine")
    c = np.load(cpath)
    cm = json.loads(str(c["meta"]))
    m = masks(ref)
    probe = c["probe"]
    near = near_mask(meta)
    result = {"meta": meta, "candidate_meta": cm, "mask_pixels": {k: int(v.sum()) for k, v in m.items()},
              "near_critical_pixels": int(near.sum()), "sources": {}}
    methods = sorted({k.split("|")[0] for k in c.files if "|" in k})
    for source, freq in [(s, False) for s in "ACDEBFGH"] + [("F", True), ("G", True), ("H", True)]:
        r_img, r_per = reference_image(ref, source, freq)
        entry = {"reference_patch_mean": float((r_img @ LUMA).mean())}
        for method in methods:
            entry[method] = metrics(candidate(c, method, source, freq), r_img, m)
            if f"{method}|A-nofreq|order-1" in c.files and (source == "A" or freq):
                bias = {}
                for k in range(1, 6):
                    ck = candidate(c, method, source, freq, k) @ LUMA
                    rk = (r_per[:, :, k - 1] if k < 5 else r_per[:, :, 4:].sum(2)) @ LUMA
                    bias[f"order-{k}" if k < 5 else "order-5+"] = float(ck.sum() / max(rk.sum(), 1e-30) - 1) if rk.sum() > 0 else None
                entry[method]["order_flux_bias"] = bias
        for name, (img, rays_mean, rays_max, flagged) in adaptive(c, source, freq, probe, near).items():
            entry["rule " + name] = dict(metrics(img, r_img, m), rays_mean=rays_mean, rays_max=rays_max, flagged=flagged)
        if fine is not None:
            f_img, _ = reference_image(fine[0], source, freq)
            entry["reference standard vs fine"] = metrics(r_img, f_img, m)
        result["sources"][f"{source}-{'freq' if freq else 'nofreq'}"] = entry
    return result


def main(stems):
    OUT.mkdir(parents=True, exist_ok=True)
    if not stems:
        stems = sorted(p.stem for p in CANDS.glob("*.npz"))
    for stem in stems:
        res = compare(stem)
        if res is None:
            print(stem, "missing reference or candidates")
            continue
        (OUT / f"{stem}.json").write_text(json.dumps(res, indent=1))
        for src in ("A-nofreq", "E-nofreq", "H-nofreq", "H-freq"):
            e = res["sources"][src]
            row = []
            for method in ("production", "economical-exact", "rule final-exact", "rule kappa-16", "iso-16", "iso-32",
                           "aniso-512x8", "rule aniso-adaptive", "point-2048x8", "reference standard vs fine"):
                if method in e and "order-3" in e[method]:
                    row.append(f"{method}: {e[method]['order-3']['rel_p95']:.3f}/{e[method]['order-3']['codes_max']:.0f}c")
            print(stem, src, " | ".join(row), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
