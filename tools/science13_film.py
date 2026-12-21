"""SCIENCE-01/13 film consequence for P and E with the solved angular spectra (analysis only; production frozen).

For a structure and a state R the /12 tracer (atm12, vsplit=1 vblend=2, the structure's own profile table) is run in rays mode; per ray the
frozen P0, E0 and V0 are kept. At the plane and the E hit the tracer records the radius (rhop, rhoe), the blackbody band value without the limb
factor (pA, eA = Y(g T_film(r))) and its angle moment (pB, eB = pA mu, eA mu). The redshift follows exactly from g = T_obs/T_film(r) with
T_obs = Y^-1(A) (the same table as tools/science06_reference.Light), the angle from B/A. The new values are the tracer's own prescribed
values times the ratio Y[g^3 I_nu,em(nu/g; r, u)] / Y[prescribed source](r, u, g) from tools/science13_source bands (both tabulated on the same
grid; the ratio is interpolated trilinearly in log r, u, ln g on its logarithm). Interpolating the ratio, not the absolute band values,
removes the steep temperature dependence near the inner edge (absolute interpolation of the prescribed control misses by up to 88% there);
the remaining error is the ratio's radial interpolation, measured at withheld radii (tools/science13_analysis held). Variants:
  raw      the solved spectra as they are (no renormalisation; F_bol/F0 != 1 is kept)
  shape    each radius divided by its F_bol/F0 (flux-normalised shape; labelled separately)
  masked   raw, with the prescribed source substituted where T_eff(r) < 10,000 K (outside the fully ionised continuum model)
Usage: python tools/science13_film.py OUT_DIR CASE RADII.txt N [--save-rays]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science06_reference as SR  # noqa: E402
import science09_survey as S9  # noqa: E402
import science12_survey as SV  # noqa: E402

S12 = ROOT / "renders/refinements/SCIENCE-01/12/cpu/models"
S11 = ROOT / "renders/refinements/SCIENCE-01/11/cpu/models"
S10 = ROOT / "renders/refinements/SCIENCE-01/10/cpu/models"
SRC = ROOT / "renders/refinements/SCIENCE-01/13/source"
TABLE = {"none-C1": S10 / "solved", "f70-C1": S11 / "f70", "skin70-C0.1": S12 / "skin70-C0.1", "skinmu-C0.1": S12 / "skinmu-C0.1", "f70-C0.04": S12 / "f70-C0.04"}
EDGES = S9.EDGES
COOL = 1.0e4
LABELS = {300.0: "300rg", 14.0: "14rg", 5.0: "5rg", 3.0: "3rg", 2.0: "horizon", 1.6: "1.6rg", 1.25: "1.25rg", 1.0: "1rg", 0.750363429512: "last"}


class Tables:
    def __init__(self, case):
        z = np.load(SRC / f"{case}-bands.npz")
        self.r, self.u, self.lng = z["main_r"], z["u"], z["lng"]
        self.Teff = z["main_Teff"]
        self.Fbol = z["main_Fbol"]
        self.xyz = z["main_xyz"][..., 1]                                  # Y only (R, U, G)
        self.ctrl = z["main_xyz_control"][..., 1]
        self.ratio = self.xyz / np.maximum(self.ctrl, 1e-300)
        self.ratio_xyz = z["main_xyz"] / np.maximum(z["main_xyz_control"], 1e-300)         # (R, U, G, 3)
        self.held = (z["held_r"], z["held_xyz"][..., 1], z["held_xyz_control"][..., 1])

    def lookup(self, tab, r, u, g):
        r = np.clip(r, self.r[0], self.r[-1])
        u = np.clip(u, 0.0, 1.0)
        lg = np.clip(np.log(np.maximum(g, 1e-30)), self.lng[0], self.lng[-1])
        ir = np.clip(np.searchsorted(self.r, r) - 1, 0, len(self.r) - 2)
        iu = np.clip(np.searchsorted(self.u, u) - 1, 0, len(self.u) - 2)
        ig = np.clip(np.searchsorted(self.lng, lg) - 1, 0, len(self.lng) - 2)
        fr = (np.log(r) - np.log(self.r[ir])) / (np.log(self.r[ir + 1]) - np.log(self.r[ir]))
        fu = (u - self.u[iu]) / (self.u[iu + 1] - self.u[iu])
        fg = (lg - self.lng[ig]) / (self.lng[ig + 1] - self.lng[ig])
        L = np.log(np.maximum(tab, 1e-300))
        out = 0.0
        for dr, wr in ((0, 1 - fr), (1, fr)):
            for du, wu in ((0, 1 - fu), (1, fu)):
                for dg, wg in ((0, 1 - fg), (1, fg)):
                    out = out + wr * wu * wg * L[ir + dr, iu + du, ig + dg]
        return np.exp(out)


def light():
    L = SR.Light()

    def T_film(rho):
        return SR.T_PEAK * np.maximum(L.flux(np.maximum(rho, SR.INNER + 1e-12)) / L.fmax, 0.0) ** 0.25

    def Tobs(Y):
        return np.exp(np.interp(np.log(np.maximum(Y, 1e-300)), L.logy, L.logt))
    return L, T_film, Tobs


def run_state(case, R, N, B=1024, ds=0.0125):
    tab = TABLE[case]
    v = {"model": str(Path(str(tab) + ".dat").resolve()), "p": 2.0, "matched": 0, "eps": 1e-12, "rin": 6.0, "rout": 200.0, "pad": 1.0, "srcin": 0.0, "srcout": 0.0}
    SV.EXTRA[:] = ["vprof=" + str(Path(str(tab) + ".vprof").resolve()), "vsplit=1", "vblend=2"]
    raw, bins, log = SV.run_rays(R, N, B, ds, v)
    return raw


def evaluate(case, raw, T, L, T_film, Tobs):
    col = lambda n: raw[:, S9.FIELDS.index(n)]
    w = col("w")
    out = {"sum_P0": float((w * col("plane")).sum()), "sum_E0": float((w * col("es")).sum()), "sum_V0": float((w * col("volume")).sum())}
    hits = {}
    for tag, A_, B_, rr, val in (("P", "pA", "pB", "rhop", "plane"), ("E", "eA", "eB", "rhoe", "es")):
        A, Bm, rho = col(A_), col(B_), col(rr)
        lit = A > 0
        g = np.zeros_like(A)
        u = np.zeros_like(A)
        g[lit] = Tobs(A[lit]) / T_film(rho[lit])
        u[lit] = Bm[lit] / A[lit]
        new = np.zeros_like(A)
        ctrl = np.zeros_like(A)
        shape = np.zeros_like(A)
        old = col(val)
        new[lit] = old[lit] * T.lookup(T.ratio, rho[lit], u[lit], g[lit])
        ctrl[lit] = T.lookup(T.ctrl, rho[lit], u[lit], g[lit])          # absolute interpolation of the prescribed control (diagnostic)
        fb = np.interp(np.log(np.maximum(rho[lit], 6.0)), np.log(T.r), T.Fbol)
        shape[lit] = new[lit] / fb
        teff = np.interp(np.log(np.maximum(rho, 6.0)), np.log(T.r), T.Teff)
        cool = lit & (teff < COOL)
        masked = np.where(cool, old, new)
        rel = np.abs(ctrl[lit] / np.where(old[lit] > 0, old[lit], 1) - 1)
        bright = old[lit] > 1e-9 * old[lit].max() if lit.any() else lit[lit]
        out[f"sum_{tag}_new"] = float((w * new).sum())
        out[f"sum_{tag}_shape"] = float((w * shape).sum())
        out[f"sum_{tag}_masked"] = float((w * masked).sum())
        out[f"sum_{tag}_ctrl"] = float((w * ctrl).sum())
        out[f"{tag}_ctrl_max_rel"] = float(rel[bright].max()) if bright.any() else 0.0
        out[f"{tag}_ctrl_sum_rel"] = float((w * ctrl).sum() / max((w * old).sum(), 1e-300) - 1)
        out[f"{tag}_cool_share_new"] = float((w * new * cool).sum() / max((w * new).sum(), 1e-300))
        out[f"{tag}_cool_share_old"] = float((w * old * cool).sum() / max((w * old).sum(), 1e-300))
        b = np.clip(np.searchsorted(EDGES, rho, side="right") - 1, 0, len(EDGES) - 2)
        out[f"{tag}_radial_old"] = np.bincount(b[lit], weights=(w * old)[lit], minlength=len(EDGES) - 1).tolist()
        out[f"{tag}_radial_new"] = np.bincount(b[lit], weights=(w * new)[lit], minlength=len(EDGES) - 1).tolist()
        out[f"{tag}_g_range"] = [float(g[lit].min()), float(g[lit].max())] if lit.any() else None
        hits[tag] = dict(g=g, u=u, rho=rho, old=old, new=new, ctrl=ctrl)
    return out, hits


def main(out, case, radii, N, save=False):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    T = Tables(case)
    L, T_film, Tobs = light()
    rs = [float(x) for x in Path(radii).read_text().split()]
    states = []
    for R in rs:
        raw = run_state(case, R, N)
        st, hits = evaluate(case, raw, T, L, T_film, Tobs)
        lab = next((v for k, v in LABELS.items() if abs(k - R) < 1e-6), None)
        st.update(R=R, label=lab, N=N)
        st.update(sum_P=st["sum_P0"], sum_E=st["sum_E0"], sum_V=st["sum_V0"])
        states.append(st)
        print(case, "R=%.6g E_new/E0 %.4f P_new/P0 %.4f E0/P0-1 %+.3f%% Enew/Pnew-1 %+.3f%% ctrl max %.1e sum %.1e cool share E %.3f" % (
            R, st["sum_E_new"] / st["sum_E0"], st["sum_P_new"] / st["sum_P0"], 100 * (st["sum_E0"] / st["sum_P0"] - 1),
            100 * (st["sum_E_new"] / st["sum_P_new"] - 1), st["E_ctrl_max_rel"], st["E_ctrl_sum_rel"], st["E_cool_share_new"]), flush=True)
        if save and lab:
            col = lambda n: raw[:, S9.FIELDS.index(n)]
            np.savez_compressed(out / f"rays-{case}-{lab}.npz", w=col("w"), alpha=col("alpha"), psi=col("psi"), P0=col("plane"), E0=col("es"), V0=col("volume"),
                                ce=col("ce"), **{f"{t}_{k}": v for t, h in hits.items() for k, v in h.items()})
    (out / f"{case}.json").write_text(json.dumps({"case": case, "N": N, "states": states}, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), "--save-rays" in sys.argv)
