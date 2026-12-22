"""SCIENCE-01/16 band integrals in observer wavelength at the actual Doppler factor and angle of film hits, with the continuum edges where the shift puts them.
  rays OUT CASE LAW-MODEL STATE K N     rays K, K+N, ... of 12 drawn with probability w E_new: the atmosphere solved at the ray's own radius, I_nu on observed steps of 0.05 nm
                                        (no interpolation in wavelength) times the colour response, against (a) the 5 nm + edge-pair rule of the solver's diagnostics
                                        and (b) the table lookup the film uses (radius, angle and Doppler interpolation included)
Reported for every ray: the series edges that fall inside its observed 360-830 nm band and the jump of the emergent intensity across each."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_source as SO  # noqa: E402
import science16_film as F  # noqa: E402
import science16_solve as S  # noqa: E402


def rays(out, case, tag, state, k, n):
    law, model = tag.split("-")
    L, T = F.FI.light(), F.tables(case, [tag])[tag]
    _, _, raw = F.F14.load_raw(F.S14 / "cpu/rays" / case / f"{state}.npz")
    h = F.hits(raw, L)[1]["E"]
    p = h["w"] * h["old"] * T.lookup(T.ratio, h["r"], h["u"], h["g"])
    lam_c, cmf, _ = SO.cmf()
    lam = np.arange(360.025, 830.0, 0.05)
    y = np.interp(lam, lam_c, cmf[:, 1]) / lam ** 2
    for i in np.random.default_rng(161).choice(p.size, 12, p=p / p.sum())[k::n]:
        r, u, g = float(h["r"][i]), max(float(h["u"][i]), 1e-4), float(h["g"][i])
        c = S.state(case, r, model, law, save=False)
        I = S.emergent(c, lam * g, [u])[:, 0]
        B = S.A.planck_nu(S.C_L / (lam * g * 1e-9), c.Teff) * (1 + SO.B_LIMB * u) / (1 + 2 * SO.B_LIMB / 3)
        fine = float((I * y).sum() / (B * y).sum())
        rule = float(S.band_ratio(c, g, [u])[0])
        tab = float(T.lookup(T.ratio, np.array([r]), np.array([u]), np.array([g]))[0])
        ed = {}
        for m in range(1, 17):
            e = m * m * S.LAMN
            if 360 < e / g < 830:
                a = S.emergent(c, np.array([e * (1 - 1e-6), e * (1 + 1e-6)]), [u])[:, 0]
                ed[str(m)] = {"observed_nm": e / g, "red_over_blue": float(a[1] / a[0])}
        d = {"case": case, "source": tag, "state": state, "ray": int(i), "r": r, "u": u, "g": g, "Teff": c.Teff, "converged": c.converged, "emergent_formal/F0-1": S.formal_flux(c), "fine": fine, "rule": rule, "table": tab, "rule/fine-1": rule / fine - 1, "table/fine-1": tab / fine - 1, "edges_in_band": ed}
        S.write(Path(out) / f"observer-{case}-{tag}-{state}-{i}.json", d)
        print("OBS %-11s %s %-6s r %-8.4g u %.3f g %.3f conv %s fine %.5f rule %+.1e table %+.1e edges %s" % (case, tag, state, r, u, g, c.converged, fine, rule / fine - 1, tab / fine - 1, {m: round(v["red_over_blue"], 3) for m, v in ed.items()}), flush=True)


if __name__ == "__main__":
    a = sys.argv
    rays(a[2], a[3], a[4], a[5], int(a[6]), int(a[7]))
