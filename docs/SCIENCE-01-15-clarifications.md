# SCIENCE-01/15 · Clarifications from the independent review

Recorded in SCIENCE-01/16 (2026-12-22). The review accepted the /14 clarifications, and accepted /15 as a **coupled energy and transfer experiment on fixed columns**. The /15 report and its evidence are unchanged.

**In short.** The /15 energy result stands. Four statements need tighter wording:
- **the force residual** quoted as "≤ 3% of gravity" holds at 14.149 r_g only. At 6.3 r_g it reaches 15.6%, and that survives grid refinement (§2);
- **the "last scattering" depth** was a total-extinction depth, not a scattering distribution (§3);
- **the T_eff ≥ 10,000 K domain** selects radii, not gas. About half of the selected uniform columns contain cooler gas (§4);
- **the V/E values** cover two states and the rays with prescribed light (§1).

Every figure below was recomputed from the saved /15 records by `tools/science16_clarifications.py` (output `renders/refinements/SCIENCE-01/16/clarifications/`), except where marked as a reviewer check.

## 1. What the reviewer checked, and what stands

**Reviewer checks (not local tests):**
- 667 archive entries by CRC and uniqueness, both reports, the brief and 16 final hashes.
- 387 state diagnostics, 261 film quantities from 27,000 playback radii, and four 41-state comparisons.
- 9,600 /14 ray-law records through both repairs, all 11,520 paired /15 draws, and 20 RGB16 pairs at each of two checkpoints.
- For all 15 benchmark fields the reviewer rebuilt the Bose frequency flux, formed the energy moment from the face fluxes, and integrated the reflected slab with exponential integrals:

| Reviewer check | Value |
| --- | --- |
| Worst emergent flux error | < 2.92e−6 F0 |
| Integrated absolute energy residual | ≤ 1.41e−12 F0 |
| Relative scattering photon imbalance | < 1.3e−16 |
| Signed / absolute exchange, uniform skin70 | +0.06477 / 0.10547 F0 |

**Local /15 logs (separate):** 387 CPU passes, 84 skips, 471 isolated GL passes in 55 files, eleven exact freezes.

**V/E − 1 at the last frame (percent, from the saved draws):**

| Quantity | none-C1 | skin70-C0.1 | skinmu-C0.1 |
| --- | ---: | ---: | ---: |
| /15 uniform heating | +0.208 ± 0.005 | +0.830 ± 0.032 | +7.910 ± 0.050 |
| /14 ρ control: direct, original path → path repaired → both repairs | +1.336 → −0.151 → +0.315 | | |

- These are **two-state** results (1.25 r_g and last). They are not film-wide values.
- They cover rays with **V₀ > 0** only. The /15 dark-ray tests used the prescribed light, so they do not bound what a new source could add there. /16 repeats them with the new sources.

## 2. The force residual depends on radius

The "≤ 3% of gravity at τ_es > 0.1" in /15 is a statement about 14.149 r_g. The largest residual at τ_es = 0.1–10, uniform heating, fixed density:

| Structure | 6.3 r_g | 6.6 | 7 | 8 | 9.3 | 14.15 | 30 | 50.3 | 70 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| none-C1 | **15.0%** | 14.0% | 10.4% | 5.9% | 4.1% | 3.0% | 3.9% | 5.4% | 6.6% |
| skinmu-C0.1 | **9.1%** | 5.2% | 2.6% | 0.8% | 0.5% | 0.4% | 0.5% | 1.3% | 2.2% |
| skin70-C0.1 | 3.6% | 1.5% | 0.8% | 0.4% | 0.3% | 0.4% | 0.2% | 0.3% | 0.4% |

**Is it a gradient error?** No. At 6.3 r_g the state was solved again with twice the depth points, and with four times. The gradient was also taken on cell faces instead of with the stored estimator:

| 6.3 r_g, uniform | Stored | Faces, /15 grid | Depth × 2 | Depth × 4 | Pressure / radiation part |
| --- | ---: | ---: | ---: | ---: | --- |
| none-C1, τ_es 0.1–1 | 15.0% | 15.5% | 15.6% | 15.7% * | −18.5% / +2.9% |
| none-C1, τ_es 1–10 | 11.7% | 11.7% | 11.7% | 11.6% * | +5.4% / +6.3% |
| skinmu, τ_es 0.1–1 | 2.4% | 2.5% | 2.5% | 2.5% | −3.1% / +0.6% |
| skinmu, τ_es 1–10 | 9.1% | 9.1% | 9.1% | 9.1% | +3.3% / +5.8% |

\* The four-times grid (1,745 nodes) did not meet the solver's stopping test for none-C1. Its values agree with the converged ones, but it is not an accepted state.

- **The residual is physical.** The solved temperature differs from the /12 temperature that set the density. A consistent column would have to move.
- **Consequence.** Within about 8 r_g, none-C1 and skinmu are fixed-density experiments with a 5–16% force error in the emitting layers. Only skin70 stays within 4%.

**Electron temperature.** The quoted maximum θ_e = 6.11e−4 applies to the three film structures where T_eff ≥ 10,000 K. With the extra warm columns the maximum is 1.51e−3 (f70-C0.04 at 14.149 r_g). Both are far below 1.

## 3. The depth called "last scattering"

The stored `last_scattering` value is **the old electron depth at which the total vertical extinction depth reaches 1**. /16 calls it `tau_old_where_total_1`. It differs from:

| Quantity | Meaning |
| --- | --- |
| Distribution of final scatterings | where photons actually last scatter; never computed in /15 |
| Thermalisation depth | effective depth ∫√(3κ_a(κ_a + κ_es)) dm = 1 |
| Contribution function | S e^(−τ/μ) dτ, the layers that supply the escaping intensity |

**A missing crossing was not flagged.** Where the total depth stays below 1, the stored value is simply the midplane depth. This happens once per law for skin70 and skinmu: 6.0002 r_g at 550 nm, total depth 0.15. These entries should read "none". The /15 table of depths (14.149 r_g) is unaffected. /16 stores a null.

## 4. T_eff ≥ 10,000 K selects radii, not gas

| Law | Selected film columns | Containing gas below 10,000 K | skin70 / skinmu / none-C1 |
| --- | ---: | ---: | --- |
| Uniform | 69 | **32** | 10 / 6 / 16 |
| Ramp | 69 | **59** | |

**Light on the excluded annuli, skin70** (share of that source's own E light; the "integrated" column divides by the light of all 27,000 frames):

| Source | Opening | Integrated | Last frame |
| --- | ---: | ---: | ---: |
| Prescribed E | 50.90% | 2.62% | 0.90% |
| Uniform E | 63.09% | 3.02% | 0.58% |

- Half of the opening's light was outside the /15 domain. The ending was almost entirely inside.
- /16 judges coverage on the gas that supplies the escaping light, and keeps this radial mask as a control.
