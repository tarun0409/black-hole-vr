# SCIENCE-01/14 · Clarifications from the independent review

Recorded in SCIENCE-01/15 (2026-12-22). The review accepted the /13 clarifications, and accepted /14 as a **conditional free-free energy experiment**. The original /14 report and evidence are unchanged.

**In short.** The review found that the /14 V/E values depend on the estimator. Tracing that exposed two errors in my V integration, both now fixed:
- **a path step too coarse in dense gas**, which made the review's direct estimate come out too high;
- **a table reading that made every solved V 0.36–0.88% too dim**, which made the published /14 values too low.

The corrected /14 values are higher by 0.4–0.8 points and replace the published ones (§3). One /14 expectation was also wrong: Compton exchange does not pull the two heating controls together (SCIENCE-01-15 §4).

## What the reviewer checked (reviewer checks, not local tests)

- 347 archive entries by CRC and uniqueness, the two reports and the brief, and 15 final source hashes.
- 60 nonuniform profiles, five stalled uniform runs and 312 radial diagnostics.
- 600 film metrics reduced from state sums and 27,000 radii, and four 41-state comparisons.
- 14,400 ray draws, and 17 pairs at each of the two RGB16 checkpoints.

The local /14 logs are separate: 378 CPU passes, 84 skips, 462 isolated GL passes, eleven exact freezes.

## 1. Energy balance in the /14 tables

Recomputed from the saved diagnostics (`clarifications/clarifications14.json`); every figure matches the review.

| Quantity | Value |
| --- | --- |
| Largest surface-flux error, both controls | 0.000647 F0 |
| Entries with integrated absolute local imbalance above 0.001 F0 | 82 of 312 |
| Of these, with T_eff ≥ 10,000 K | 10 |
| Worst imbalance | 0.008246 F0 (none-C1, ρ control, 6.05 r_g) |
| Largest share of the power either control moves | 0.524% |

/14 stated the missed target, but only as a range of radii. The count above is the clearer statement. The /15 solver removes these residuals (≤ 1e−8 F0 in every accepted state).

## 2. Two film measures that must stay separate

skin70-C0.1, last frame:

| Control | E_new/E0 (absolute light) | E/P − 1 (geometry comparison) |
| --- | ---: | ---: |
| ρ | 0.64037 | +12.916% |
| ramp | 0.45271 | +14.236% |

The first says how bright the source is; the second compares two surfaces lit by the same source. A gap in one is not a gap in the other.

## 3. The V comparison

**What /14 estimated.** Rays were drawn with probability p = w V0 / V0,h, where V0 is the cached tracer value. /14 then averaged V_new/V_old, with V_old my own re-integration of the prescribed ray. That estimates a tracer-weighted *change*, Σ w V0 V_new/V_old, not the re-integrated total. The direct total averages V_new/V0 instead. This section uses the direct total.

### Error 1: the path step

- `science13_vray.ray` used 16,384 equal steps in orbit phase per crossing. In the dense none-C1 column one step spans many electron depths.
- The prescribed source rises linearly with depth, so each coarse step sampled it too deep. V_old exceeded the cached tracer by up to 65% on single rays and by 1.6% in the none-C1 total.
- The error falls 16-fold for each 4-fold refinement. At 262,144 steps the re-integration agrees with the cached tracer to 1e−4. **The cached tracer was right.**
- **Repair** (`tools/science15_vray.py`): each path is refined until every step that can contribute has optical depth ≤ 0.1 at each observed wavelength. It agrees with a 2²⁰-step uniform integration to 4e−5.

### Error 2: reading the source tables

- V read ln S from the tables, interpolating between radii at equal column *fraction*. The source is steep in radius and wavelength, and depends on optical depth, so this reads too dim.
- E does not suffer from it: the film multiplies exact prescribed light by a table ratio, in which the error cancels.
- **Test with a known answer:** the prescribed source, tabulated and read back the old way, came out 0.32–0.70% too dim.
- **Repair:** the source is interpolated relative to the local Planck function, at the ray's own optical depth. The same test now returns the exact ray integral within 0.010% in total and 0.033% on the worst ray.
- The scatter between repeats also falls, up to tenfold: much of it was table error, not sampling noise.

### V/E − 1 (percent) from the same /14 draws

Standard errors over four repeats.

| Structure, state | Prescribed: cached / converged | Law | Published in /14 | Direct, /14 path (review) | Path repaired only | **Both repaired** |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| none-C1, last | +0.117 / +0.126 | ρ | −0.183 | +1.336 | −0.151 | **+0.315 ± 0.003** |
| | | ramp | −0.165 | +1.383 | −0.161 | **+0.329 ± 0.004** |
| skin70-C0.1, last | +1.055 / +1.064 | ρ | +0.456 | +0.481 | +0.454 | **+0.893 ± 0.024** |
| | | ramp | +0.409 | +0.439 | +0.402 | **+0.978 ± 0.026** |
| skinmu-C0.1, last | +8.982 / +8.999 | ρ | +7.562 | +7.613 | +7.602 | **+8.069 ± 0.060** |
| | | ramp | +7.799 | +7.853 | +7.842 | **+8.285 ± 0.209** |
| none-C1, 1.25 r_g | +0.100 / +0.109 | ρ | −0.299 | +0.944 | −0.236 | **+0.296 ± 0.003** |
| | | ramp | −0.294 | +0.964 | −0.247 | **+0.302 ± 0.004** |
| skin70-C0.1, 1.25 r_g | +0.797 / +0.807 | ρ | +0.380 | +0.406 | +0.377 | **+0.814 ± 0.017** |
| | | ramp | +0.292 | +0.322 | +0.285 | **+0.822 ± 0.017** |
| skinmu-C0.1, 1.25 r_g | +7.709 / +7.722 | ρ | +6.700 | +6.762 | +6.741 | **+7.314 ± 0.101** |
| | | ramp | +6.879 | +6.943 | +6.920 | **+7.485 ± 0.141** |

- The "direct, /14 path" column reproduces the review's table, including the 1.309-point other-E contribution for none-C1.
- **What changes in /14.** "V/E falls slightly under both controls" holds only for the skin structures, and by less than published. For none-C1 it rises slightly. The negative none-C1 values were an artefact.
- The /13 selected-ray V/E values carry both errors and should not be cited.

### The sampler and its support

- **Unbiased.** In a population of 600 rays per structure with known totals, 4,000 synthetic experiments give a bias ≤ 0.0013%. The nominal 68% and 95% intervals cover the truth 68–69% and 94–96% of the time.
- **Rays it could not draw** (w V0 = 0): none has a cached P or E hit. Dark rays next to lit ones, and random dark rays, carry no light in 300 trials per state.
- **The exception is the photon-ring edge**, where neighbours 1e−5 degrees apart hit or miss chaotically. Its 14,000 dark rays hold (0–4) × 10⁻⁶ of V0, from 300 weighted draws per state.
- The /15 draws use a mixture with positive probability on every lit ray.

**Status.** These are converged estimates for two states per structure, for the /14 sources. They are not film-wide values.
