# SCIENCE-01/07 — Is the single scattering surface robust when the atmospheric source changes?

Improvement SCIENCE-01, iteration 07. Branch `science-01-iteration-07`, from the completed /06 tip `d74a7ab`.

- **Brief:** `SCIENCE-01-07-Codex.md`, logged verbatim in [requirements.md](../requirements.md).
- **Comparison baseline:** the accepted thin C200 plane and working combination `65a8995d90f64873`, unchanged.
- **Scope kept:** no preset, shader, default, master, Phase 6 or production-render change; nothing pushed. I8 closed, I9 open.
- **/06 corrections:** in [SCIENCE-01-06-corrections.md](SCIENCE-01-06-corrections.md).

Notation:
- **Models:** P is the thin plane, E the vertical-electron-depth-one scattering surface, V the distributed emission through the
  Gaussian atmosphere.
- **Source family:** prescribed, linear in vertical depth: S_b ∝ (1 + b τ_v)/(1 + 2b/3). The faces use the matching law
  (1 + b μ)/(1 + 2b/3). b = 2.06 is the /06 case, 1.5 the Eddington case, 0 a stress case.
- **Percentages:** all differences are in signed percentage points ("points"). Every figure names its estimator.

## Summary

- **Answer.** Yes. Keeping one scattering surface for the film is robust to the source. Changing the limb slope from 2.06 to 1.5 moves
  the film-average volume-vs-surface gain by −0.014 points, and going to slope 0 moves it by −0.064 points. That is on a gain of +1.005%,
  so the distributed atmosphere adds the same ~1% at every slope tested.
  - **Near and inside the horizon** the gain is larger, +2.9% to +6.8% depending on state and slope, and its source dependence is a few
    tenths of a point.
  - **What remains model-sensitive is the final interior.** There, 61% of the volume-vs-surface difference comes from rays that pass
    through the upper atmosphere without ever reaching the depth-one surface.
- **Linear light over the film.** Main survey: 21 states, N 768, ds 0.0125, midpoint nodes. Frame means of direct ratios over the
  27,000 frames.

  | Slope | V/P − 1 | E/P − 1 | V/E − 1 | V/E − 1, ratio of integrated light |
  | ---: | ---: | ---: | ---: | ---: |
  | 2.06 | +6.3045% | +5.1790% | +1.0047% | +0.8842% |
  | 1.5 | +6.0565% | +4.9536% | +0.9908% | +0.8954% |
  | 0 (stress) | +5.1360% | +4.1141% | +0.9407% | +0.9553% |

  - **Paired slope shifts of V/E − 1,** same rays and frames: 1.5 vs 2.06 −0.0139 points; 0 vs 2.06 −0.0640 points. The dense 41-state
    grid at the same settings gives the same shifts to 0.0001.
  - **Numerical uncertainty:** every numerical setting (angular resolution, line-of-sight step, orbit step, node offsets, stratified
    jitter, 21 vs 41 states) moves the film V/E − 1 by at most 0.0016 points and the slope shifts by at most 0.0008 points. That is ten to
    a hundred times below the shifts.
- **By state**, V/E − 1 at slope 2.06 → 1.5 → 0:

  | State | 2.06 | 1.5 | 0 |
  | --- | ---: | ---: | ---: |
  | 14 r_g | +0.45% | +0.46% | +0.53% |
  | 5 r_g | +1.51% | +1.45% | +1.19% |
  | Horizon | +3.23% | +3.17% | +2.91% |
  | Last frame | +6.24% | +6.35% | +6.77% |

  - **Converged at the last frame** to ±0.03 points: N to 3072, offsets, four jitter seeds.
  - **The slope moves the interior gap the other way from outside.** Outside the hole the gap shrinks as the slope falls; inside, it grows.
- **The review's 120-ray discrepancy is angular sampling.**
  - At the last frame, 75% of the volume light lies within 5% of the escape-cone edge, which is 6% of the cone's solid angle.
  - A uniform 120-ray sample has an effective size of 2.2 there, and its brightest two rays carry 76.2% of the light. Its −1.23% (slope 2.06)
    and its −0.36-point slope shift are sample noise; the converged values are +6.24% and +0.11 points.
- **Two-basis reconstruction is exact.**
  - (A + bB)/(1 + 2b/3) equals the tracer's direct evaluation to 1.6e-15, at 2.06 equals the /06 tracer to 1.4e-15, and equals the
    independent NumPy reference evaluated directly at 0, 0.8 (held out), 1.5 and 2.06 to ≤ 2e-4 per state.
  - The constant plane-parallel limit and unit flux hold.
- **Milne benchmark.** A conservative Thomson-scattering Milne solution, computed here, reproduces the classical 11.71% limb polarisation
  and I(1)/I(0) = 3.063.
  - The 2.06 linear law lies within −1.6% to +3.4% of it at every cosine; the best linear fit is b = 1.87.
  - Using the Milne law on the plane and the surface raises both by +0.4% at 14 r_g and +2.6% inside the horizon, and leaves E/P − 1 within
    0.02 points of the linear law over the film.
  - That angular-law uncertainty in absolute light is the same size as the +1% volume-vs-surface gap.
- **RTX display, matched sampling, 2K, I6.** The share of the sphere where the maximum-channel RGB16/257 difference exceeds 10 codes:

  | Comparison | 14 r_g | 8 r_g | 5 r_g | Horizon | Last |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | V vs E, slope 2.06 | 0.036% | 0.125% | 1.151% | 1.238% | 1.663% |
  | V vs E, slope 1.5 | 0.033% | 0.226% | 1.274% | 1.294% | 1.718% |
  | Paired residual change (V − E at 1.5 minus V − E at 2.06), over 10 codes | 0 | 0 | 0 | 0 | 0.038% |
  | Paired residual change, maximum | 3.0 | 3.9 | 5.0 | 9.8 | 12.3 codes |

  At the last frame the change lies down (47%), left (31%) and right (20%); none of it is in the forward 100° window.
- **Recommendation.**
  - **Film average:** keep the depth-one scattering surface as the reference.
  - **Final interior, about R ≤ 2:** use distributed transfer selectively as a check or correction there. The surface misses 3–7% of the
    light, mostly on grazing rays through the upper atmosphere, whatever the slope.
  - **Stronger reference:** a self-consistent scattering solution is not needed to settle the slope question. The next consequential I9
    issue is the vertical structure and kinematics of the upper atmosphere that those rays sample (§9).

## 1. Starting point and the /06 review

- **Checkout.** `science-01-iteration-06` at `d74a7ab`, clean apart from the owner's untracked archives. The /07 branch was cut from that
  tip.
- **Review recorded** in snapshots.md. The review's reintegration reproduces exactly from the stored /06 survey and from the /07 tracer:
  +6.30453%, +5.17905%, +1.00468% (21 states) and +1.00275% (41 states, N 512, ds 0.02).
- **Requested corrections:** free-free coupling, surface fallback, I6 luminance categories, the 0.05-point claim, and estimator naming.
  All are in [SCIENCE-01-06-corrections.md](SCIENCE-01-06-corrections.md). The /06 report and evidence are unchanged.

## 2. Method: two basis integrals on one quadrature

- **The tracer.** `tools/science07/atmosphere07.cpp` is the /06 tracer with additions marked "07:". It keeps the geometry, orbit,
  extinction, rotation, disk flux, spectrum, support, sharp rim, cutoffs and camera. It accumulates in float64, on every ray:

  | Model | A | B |
  | --- | --- | --- |
  | Plane and surface | the shifted intensity Y(gT) at the emission point | A × the emission cosine μ |
  | Volume | Σ Y(gT) w, the attenuated shifted spectrum with the /06 exponential linear-source weights w | Σ Y(gT) w τ_v, on the same weights |

  - For slope b, I_b = (A + b B)/(1 + 2b/3).
  - These are not the /06 height or τ moments: those were moments of already limb-weighted light.
- **Other additions.**
  - A direct evaluation at any slope (`slopeD`), on the same quadrature.
  - A free-free switch with both couplings (`ffmode`).
  - Angular node offsets and stratified jitter.
  - A per-ray record of the emission cosine and radius of each model, plus a flag for the surface's unlit cylinder wall.
- **Surveys** (`tools/science07_survey.py`):
  - **Grids:** /06 spherical quadrature, uniform in α outside the photon sphere. For R ≤ 3, critical-angle focusing α = α_c(1 − t³) with
    weight 3α_c t².
  - **Reduction per state:** the basis sums; the absolute spatial differences per slope; the paired change of the signed residual; the
    Milne-law plane and surface; where V − E lies; and the effective sample counts.
- **Film estimators** (`tools/science07_film.py`):
  - **Frame mean:** the 27,000 playback frames of B-7.5min with RadialInfall(300), the direct ratio X_b/Y_b interpolated linearly in ln R.
  - **Integral ratio:** the ratio of frame-mean light.
  - **Slope shifts:** taken on the same rays and frames.
  - **Frames:** frame 24,975 is R = 2 and frame 26,999 is R = 0.750363429512, the last survey state and the camera of the last display state.

## 3. Validation of the reconstruction

| Check | Result |
| --- | --- |
| /07 direct at 2.06 vs the /06 tracer, 800 probes, steps 0.02 and 0.005 | ≤ 4.5e-16 relative; coverages identical |
| Basis reconstruction vs /07 direct, slopes 0, 0.8, 1.5, 2.06 | ≤ 1.6e-15 |
| 21-state survey, basis at 2.06 vs the /06 survey CSV | ≤ 1.4e-15 per state |
| Basis vs the independent reference (`tools/science06_reference.py`, extended to evaluate each slope directly from its own samples), slopes 0, 0.8, 1.5, 2.06 | Per state and subset (120 uniform, 40 targeted): plane and surface sums ≤ 7.6e-7; volume ≤ 2.0e-4 at the map step and ≤ 4.2e-5 at step 0.005. No coverage mismatches. Per-ray maxima skip rays below 1e-9 of the state's brightest, which the tracer's s > 9 truncation darkens. |
| 120-ray subsets regenerated from the original inputs (`make_probes.py`, seed 606) | identical to `p800.txt` |
| Constant plane-parallel limit and flux | Deep-column formal integral of S_b gives (1 + bμ)/(1 + 2b/3), and the law carries unit flux: `tests/test_science06.py`, unchanged, with the basis identity making it hold for every b |
| Free-free, last state, 160 probes | Tracer vs reference 3.5e-5 in either coupling. Effect on the volume: coupled −2.4e-9, extinction only −2.6e-7. Film effects in [corrections §1](SCIENCE-01-06-corrections.md). |
| Reconstructed 2.06 display maps vs the /06 prepared maps | Binary16 words identical except 1-ulp rounding on 12–159 pixels per model and state, and 1–3 surface-edge pixels per state where one of four sub-rays differs (as the /06 rebuild found) |

## 4. Convergence on matched grids (film, V/E − 1, points relative to main)

The base grid is N 768, B 1024, ds 0.0125, midpoint nodes, 21 states. Each row changes one setting.

| Change | Slope 2.06 | Slope 1.5 | Slope 0 | Shift 1.5 − 2.06 | Shift 0 − 2.06 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 41 states (dense) | −0.0016 | −0.0016 | −0.0017 | −0.0000 | −0.0001 |
| N 512 / 1024 / 1536 | −0.0006 / +0.0001 / −0.0001 | −0.0006 / +0.0001 / −0.0002 | −0.0007 / −0.0000 / −0.0004 | ≤ 0.0000 | ≤ 0.0002 |
| ds 0.025 / 0.00625 | +0.0013 / −0.0003 | +0.0013 / −0.0003 | +0.0015 / −0.0004 | ≤ 0.0000 | ≤ 0.0002 |
| Orbit step π/2048 | −0.0000 | −0.0000 | −0.0000 | 0 | 0 |
| Node offset 0.25 / 0.75 | −0.0005 / +0.0001 | −0.0005 / +0.0001 | −0.0008 / +0.0001 | ≤ 0.0001 | ≤ 0.0003 |
| Stratified jitter, 4 seeds (range) | −0.0016 … +0.0006 | −0.0017 … +0.0006 | −0.0024 … +0.0006 | ≤ 0.0001 | ≤ 0.0008 |

- **E/P and V/P converge to ≤ 0.015 points.**
- **At the key states,** per-state V/E − 1 at 2.06 with locally refined grids:

  | State | Main (N 768) | N 2048, ds 0.00625 | N 3072 | N 3072, offset 0.25 | Jitter, 4 seeds |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | 5 r_g | +1.508% | +1.512% | +1.513% | +1.513% | +1.513 ± 0.002% |
  | Horizon | +3.235% | +3.231% | +3.233% | +3.233% | +3.234 ± 0.006% |
  | Last | +6.240% | +6.228% | +6.232% | +6.230% | +6.221 ± 0.026% |

- **The slope shifts there are converged to ≤ 0.002 points:** last +0.110 ± 0.002 (1.5) and +0.525 ± 0.008 (0); horizon −0.066 and −0.324;
  5 r_g −0.058 and −0.320.
- **The effective sample counts** of the main grid are 46,500 (last), 66,400 (horizon) and 91,100 (5 r_g). No ray carries more than
  7.5e-5 of a state's volume light. Offset and jitter grids expose no missed narrow feature: the last state's spread, ±0.03 points, is
  the largest.
- **Resolution: uncertainty against effect.**
  - **Film:** the numerical spread (≤ 0.0016 points) is below the source shift at 1.5 (−0.014) by a factor of nine, and at 0 by forty.
  - **Final interior:** the last state's ±0.03 points overlaps nothing that matters. Its 1.5 shift, +0.11 points, stands clear of its
    ±0.002-point uncertainty.
  - **No residual was tuned.**

## 5. Source sensitivity and where the effect lies

**By state, main survey** (direct ratios; shifts on the same rays):

| State | V/P − 1, 2.06 / 1.5 / 0 | E/P − 1, 2.06 / 1.5 / 0 | V/E − 1, 2.06 / 1.5 / 0 | Shift of V/E, 1.5 − 2.06 / 0 − 2.06 |
| --- | --- | --- | --- | --- |
| 14 r_g | +4.33 / +4.38 / +4.65% | +3.87 / +3.90 / +4.10% | +0.447 / +0.459 / +0.531% | +0.012 / +0.084 |
| 8 r_g | +6.12 / +5.91 / +4.73% | +5.33 / +5.13 / +4.04% | +0.756 / +0.743 / +0.671% | −0.013 / −0.085 |
| 5 r_g | +10.42 / +9.70 / +6.57% | +8.78 / +8.14 / +5.32% | +1.508 / +1.450 / +1.188% | −0.058 / −0.320 |
| Horizon | +18.47 / +17.48 / +13.79% | +14.76 / +13.87 / +10.57% | +3.235 / +3.168 / +2.911% | −0.066 / −0.323 |
| Last frame | +26.03 / +25.35 / +22.87% | +18.62 / +17.86 / +15.08% | +6.240 / +6.350 / +6.768% | +0.111 / +0.528 |

- **The source moves the plane, the surface and the volume together.** At the horizon, V/P falls by 0.99 points from 2.06 to 1.5, and E/P
  by 0.88. Their ratio moves only by the difference. Most source sensitivity is common to both raised models, so it does not argue for or
  against the surface.
- **Integrated absolute and redistributed light**, as a share of P:

  | Measure | Slope | Film mean | Last frame |
  | --- | ---: | ---: | ---: |
  | Σ\|V − E\| | 2.06 | 1.24% | 8.05% |
  | | 1.5 | 1.24% | 8.28% |
  | | 0 | 1.36% | 9.52% |
  | Redistributed light, (Σ\|V − E\| − \|Σ(V − E)\|)/2 | 2.06 | 0.06% | 0.32% |
  | | 1.5 | 0.07% | 0.40% |
  | | 0 | 0.17% | 0.87% |

  So V − E is mostly added light, not light moved between directions.
- **The paired change of the signed residual,** Σ|(V − E)_1.5 − (V − E)_2.06| / P_2.06: film mean 0.17%; per state 0.04% (14 r_g),
  0.21% (5 r_g), 0.58% (horizon), 1.32% (last). Against slope 0 it is 9.7% at the last frame.
- **Where V − E lies.** Share of Σ|V − E| at slope 2.06, main survey:

  | Measure | 14 r_g | 5 r_g | Horizon | Last |
  | --- | ---: | ---: | ---: | ---: |
  | Rays with no surface hit (they cross the atmosphere above τ_v = 1) | 0.6% | 1.6% | 25.5% | 61.3% |
  | Surface cosine μ < 0.1 | 13% | 40% | 48% | 27% |
  | Surface emission radius 6–6.5 r_g (inner edge) | 0.1% | 0.3% | 0.6% | 0.5% |
  | Surface emission radius 50–200 r_g (outer) | 15% | 14% | 8% | 4% |
  | First quarter of the angular grid (t < 1/4; for R ≤ 3, the escape-cone edge) | 3% | 6% | 5% | 11% |

  - **Inside the horizon the gap is an upper-atmosphere effect.** Grazing rays skim the optically thin layers above the photosphere and
    collect emission that a single surface has no place for. The inner edge contributes almost nothing.
  - **Power concentration at the last frame.** The volume light is concentrated at the escape boundary: 24% within 1% of α_c (1.2% of the
    cone's solid angle) and 75% within 5% (6%). The V − E gap there is only +1.6% to +2.1%, though. The remaining 94% of the cone carries
    a quarter of the light but most of the gap.
- **The 120-ray subsets** (uniform in solid angle, `ref800.csv`; independent reference evaluated directly at each slope; `cpu/probes/probes07.json`):

  | State | Nonzero V (of 120) | Effective sample count | Brightest 1 / 2 share | V/E − 1 at 2.06 / 1.5 / 0 | Converged V/E − 1 |
  | --- | ---: | ---: | --- | --- | ---: |
  | 14 r_g | 64 | 39.2 | 5.0 / 9.0% | +0.454 / +0.462 / +0.509% | +0.447% |
  | 8 r_g | 53 | 29.8 | 5.5 / 10.8% | +0.760 / +0.741 / +0.631% | +0.756% |
  | 5 r_g | 49 | 22.5 | 9.3 / 17.9% | +1.676 / +1.652 / +1.546% | +1.508% |
  | Horizon | 41 | 8.2 | 22.9 / 43.0% | +2.475 / +2.254 / +1.434% | +3.235% |
  | Last | 27 | 2.2 | 65.7 / 76.2% | −1.227 / −1.589 / −3.040% | +6.240% |

  - At the last frame the brightest ray is at 0.978 α_c, with V/E = 1.003.
  - With an effective sample count of 2, the subset measures those two rays, not the sphere.
  - Solver agreement on these rays validates the rays, not the angular integral. The 40 targeted rays per state agree just as well but are
    not a solid-angle sample, and are kept separate in `probes07.json`.

## 6. Milne benchmark (plane and surface only)

- **The solver.** `tools/science07_milne.py` solves the conservative, semi-infinite, azimuth-averaged Milne problem by the Feautrier
  method. It does this for isotropic scattering and for Thomson scattering with polarisation (the Rayleigh phase matrix). It reads no
  tables.
- **Checks against classical values:**

  | Quantity | Here | Classical |
  | --- | ---: | ---: |
  | Isotropic I(1)/I(0) = H(1) | 2.90779 | 2.9078 |
  | Isotropic Hopf constant | 0.71040 | 0.7104 |
  | Thomson limb polarisation | 11.712% | 11.71% |
  | Thomson I(1)/I(0) | 3.0631 | — |
  | Flux | 1.0000001 | 1 |

  Changing the angle nodes from 16 to 32, or the depths from 300 to 1,200, moves the law by ≤ 2.2e-4.
- **The linear law against the flux-normalised Thomson law.** Ratio of the 2.06 law to the Thomson law:

  | μ | 0 | 0.05 | 0.1 | 0.25 | 0.5 | 1 |
  | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
  | Ratio − 1 | −1.6% | +2.2% | +3.1% | +3.0% | +1.3% | −1.5% |

  The least-squares linear slope is 1.87, between the two slopes tested. The Eddington law (1.5) differs from it by up to 17%.
- **On the survey rays**, the Thomson law applied to the plane and the surface, against the 2.06 law:

  | Quantity | 14 r_g | 5 r_g | Horizon | Last | Film mean |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | P changes by | +0.40% | +2.28% | +2.66% | +2.61% | +1.23% |
  | E changes by | +0.41% | +2.10% | +2.64% | +2.63% | +1.22% |
  | E/P − 1 with the Milne law | +3.89% | +8.59% | +14.73% | +18.65% | +5.158% (−0.021 points vs linear) |

  - **Surface vs plane is insensitive to the angular law.** Absolute light is not: grazing emission is 2–3% brighter under the Milne law.
  - **Against a Milne-law surface,** the linear-source volume is −0.21% over the film and +3.5% at the last frame.
- **What this does not establish.** An emergent law fixes no volume source, and no volume scattering solution is claimed. The comparison
  shows only that the angular-law uncertainty in absolute visible light is about the size of the volume-vs-surface gap over the film.

## 7. Display (RTX 3050)

- **Device and driver:** `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, `3.3.0 NVIDIA 576.28`, read from GL_RENDERER by the runner.
  Nothing else was on the GPU (nvidia-smi: no compute processes, 0 MiB used); temperature 58–63 °C.
- **Method.** The /06 runner `replay06.py` ran unchanged, once per slope, each after `--check-maps`. It used:
  - the original /05 STEADY frames, hash-checked;
  - 2 × 2 matched sampling;
  - calibrated linear light (the /05 K);
  - look I6, srgb-bt709, exposure_path(R), 10-bit;
  - the existing 2048 × 1024 presentation.
- **Maps.** Both slopes come from one two-basis trace per state (`tools/science07_maps.py`, 4096 × 2048 rays). The basis fields are
  averaged before reconstruction, which is exact because averaging is linear. The 2.06 maps were validated against /06 before use (§3).
- **Control.** The /07 2.06 run reproduces the /06 GPU frames:
  - **Pixels:** max 0.125 code everywhere, except 3 surface-edge pixels at 8 r_g (max 29 codes on 7e-7 of the sphere), the map edge pixels above.
  - **Stored frames:** the control replay matches them to ≤ 0.125 code in both runs.
  - **The CPU-vs-GPU plane floor** at 2.06 is 0.10 / 0.41 / 1.00 / 0.19 / 0.06% over 10 codes, as in /06. At 1.5 the matched plane differs
    from the 2.06 GPU original by design, so the floor is the 2.06 one.

**Matched comparisons**, share of the sphere over 1 / 3 / 10 codes, mean, max (codes):

| State | Slope | V vs E | V vs P | E vs P |
| --- | ---: | --- | --- | --- |
| 14 r_g | 2.06 | 10.57 / 1.64 / 0.036%, 0.33, 49 | 35.56 / 26.25 / 11.200%, 2.79, 136 | 35.04 / 25.53 / 9.552%, 2.49, 137 |
| | 1.5 | 10.72 / 2.07 / 0.033%, 0.34, 50 | 34.91 / 25.69 / 11.130%, 2.80, 136 | 34.38 / 24.96 / 9.609%, 2.49, 137 |
| 8 r_g | 2.06 | 11.14 / 4.64 / 0.125%, 0.47, 147 | 31.10 / 23.25 / 11.636%, 3.22, 191 | 29.97 / 22.19 / 10.445%, 2.77, 179 |
| | 1.5 | 10.85 / 4.79 / 0.226%, 0.48, 145 | 30.07 / 22.06 / 11.225%, 3.20, 189 | 29.01 / 21.08 / 10.105%, 2.74, 176 |
| 5 r_g | 2.06 | 9.29 / 4.57 / 1.151%, 0.52, 151 | 24.10 / 15.74 / 9.231%, 3.00, 205 | 23.26 / 14.83 / 8.369%, 2.51, 221 |
| | 1.5 | 8.79 / 4.58 / 1.274%, 0.53, 148 | 24.09 / 14.58 / 8.827%, 3.01, 203 | 23.35 / 13.79 / 8.044%, 2.52, 220 |
| Horizon | 2.06 | 4.71 / 2.87 / 1.238%, 0.53, 121 | 11.08 / 9.42 / 4.904%, 2.31, 202 | 10.27 / 8.56 / 4.187%, 1.81, 213 |
| | 1.5 | 4.49 / 2.81 / 1.294%, 0.56, 114 | 11.00 / 9.46 / 4.778%, 2.43, 198 | 10.19 / 8.61 / 4.066%, 1.89, 209 |
| Last | 2.06 | 4.77 / 2.58 / 1.663%, 0.84, 125 | 6.57 / 5.81 / 4.760%, 2.19, 194 | 4.91 / 4.23 / 3.332%, 1.41, 195 |
| | 1.5 | 4.99 / 2.57 / 1.718%, 0.91, 136 | 6.54 / 5.81 / 4.839%, 2.35, 189 | 4.89 / 4.22 / 3.401%, 1.50, 190 |

**Change of source within each model** (1.5 vs 2.06), over 1 / 3 / 10 codes, max:

| State | Plane | Surface | Volume |
| --- | --- | --- | --- |
| 14 r_g | 32.7 / 13.3 / 0%, 9 | 33.0 / 14.0 / 0%, 9 | 33.2 / 14.3 / 0%, 9 |
| 8 r_g | 32.2 / 17.7 / 0%, 10 | 32.1 / 17.2 / 0.001%, 10 | 32.3 / 17.3 / 0.003%, 10 |
| 5 r_g | 25.4 / 18.3 / 0.011%, 10 | 25.0 / 17.2 / 0.017%, 11 | 25.1 / 17.2 / 0.021%, 11 |
| Horizon | 9.6 / 8.1 / 0.250%, 11 | 10.4 / 9.0 / 0.242%, 12 | 11.0 / 9.4 / 0.275%, 12 |
| Last | 3.5 / 2.7 / 0.426%, 12 | 4.8 / 3.9 / 0.265%, 12 | 6.2 / 4.9 / 0.275%, 13 |

**Paired change of the signed volume-minus-surface residual**, dD = (V − E)_1.5 − (V − E)_2.06 per channel in RGB16:

| State | Over 1 / 3 / 10 codes | Mean | Max | Where the over-1 area is | Linear light Σ\|dD_Y\| / P_Y | Linear light Σ dD_Y / P_Y |
| --- | --- | ---: | ---: | --- | ---: | ---: |
| 14 r_g | 0.06 / 0.0001 / 0% | 0.05 | 3.0 | front 42%, left and right 29% each | 0.05% | +0.02% |
| 8 r_g | 0.23 / 0.0003 / 0% | 0.06 | 3.9 | left 43%, right 39%, front 17% | 0.09% | −0.00% |
| 5 r_g | 0.81 / 0.009 / 0% | 0.06 | 5.0 | left 35%, right 31%, back 27%, front 7% | 0.21% | +0.02% |
| Horizon | 0.97 / 0.49 / 0% | 0.06 | 9.8 | back 34%, left 30%, right 25%, down 7% | 0.58% | +0.24% |
| Last | 1.71 / 1.14 / 0.038% | 0.09 | 12.3 | down 48%, left 31%, right 20%, up 1%, front 0% | 1.30% | +0.83% |

- **Reading the residual table.**
  - The residual change never exceeds 10 codes except on 0.038% of the sphere at the last frame.
  - Its over-1 area (0.06–1.7%) is below the volume-vs-surface over-1 area at each state (4.7–11%). It is comparable to the CPU-vs-GPU
    plane floor over 1 code (0.28–2.4%) at 14 r_g to 5 r_g, and smaller than the matched plane-vs-surface areas everywhere.
  - These are paired per-pixel measures; no thresholded areas are subtracted.
- **Where the effect lies.** Over-10 shares of V vs E, as six disjoint faces plus the overlapping 100° forward window, reported separately:

  | State | Slope | Front | Left | Right | Back | Up | Down | Forward 100° |
  | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
  | 5 r_g | 2.06 | 6.4% | 36.9% | 30.2% | 26.5% | 0 | 0 | 8.9% |
  | | 1.5 | 6.3% | 36.5% | 30.3% | 26.9% | 0 | 0 | 8.8% |
  | Last | 2.06 | 0 | 31.3% | 21.3% | 0 | 1.4% | 46.1% | 0.0036% |
  | | 1.5 | 0 | 31.1% | 20.8% | 0 | 1.3% | 46.8% | 0.0034% |

  The faces reconstruct every sphere fraction to 1e-17.
- **Views** (`analysis/views-slopes-{14rg,8rg,5rg,horizon,last}.png`):
  - Rows: E and V at 2.06 and 1.5, their V − E heat maps, and dD. Columns: six 100° directions and a 40° forward crop. The crop shows the
    near-hole arc at 5 r_g and is black at the last frame, which looks into the hole.
  - **At the last frame** the lower and side arcs and the back-view band change: V − E is brightest in the arcs' outer flanks. dD is a thin
    band along the same flanks, a few codes deep.
  - **At 5 r_g** dD is a faint rim on the near-hole arc and the side arcs.
- **Sky and glare.**
  - The sky is kept with transmission t1/t0. Newly exposed sky that cannot be reconstructed is ≤ 6.6e-7 of the sphere.
  - Glare is the same I6 pass on both sides of every comparison.
  - The /06 sky-free and additive sensitivities showed the conclusions do not depend on the sky treatment. The slope does not change the
    occlusion, so they carry over.
- **Negative luminance.** Nonpositive luminance is 0 / 1 / 3 / 36 / 2 pixels in every model at both slopes; it comes from the base scene.
  Positive-luminance pixels with a negative channel number 73–1,418, fewer for the raised models. Neither enters the decision.
- **Five display states do not determine a film-average screen area,** and none is claimed.

## 8. Timing and memory

- **Display runs.** Each RTX run took 57 s for five states.
  - The timed presentation covers upload, the I6 glare and present pass, and the float readback, between `ctx.finish()` calls. The median
    repeat was 154–171 ms; the first call 154–429 ms, which includes allocation.
  - The process peaked at 596 MiB working set and 1.16 GiB commit.
  - GL_NVX reported 3.93 of 4.00 GiB available throughout. The eviction counter stayed at 14,801, a system total from before the runs.
  - No GPU timer queries were used, so GPU execution time alone is not measured.
- **CPU tracer**, MSVC 19.44 `/O2 /openmp /fp:precise`, 14 OpenMP threads on 16 logical cores:

  | Work | Time |
  | --- | ---: |
  | `rays` survey, N 768, per state | 0.8–3.3 s; 57 s for 21 states, including the Python reduction |
  | N 3072, per key state | 19–45 s |
  | Map trace, 4096 × 2048 rays, all three models, both bases | 8.7–12.6 s per state; 92 s for five states, including the float64 averaging |

  - The 120-ray reference probes and the Milne solver (single-threaded) ran during the grid, so grid times are indicative.
  - The basis adds no measurable trace cost over /06 (8–13 s per map then).

## 9. Recommendation

- **Film average: keep the depth-one scattering surface as the reference.** Across slopes 2.06, 1.5 and 0, distributed emission adds
  +1.005%, +0.991% and +0.941% of visible light over the film (frame means, main grid). That is converged to ±0.002 points. It is also
  smaller than the 1.2% by which the angular law alone moves the absolute light of either surface model.
- **Final interior, from about the horizon in: use distributed transfer selectively.** The surface is short by 2.9–3.2% at the horizon and
  6.2–6.8% at the last frame, whatever the slope. That is 1.2–1.7% of the sphere over 10 codes on screen, below and to the sides, never
  forward.
  - Most of it, 61% at the last frame, is light from grazing rays through the upper atmosphere that never reach τ_v = 1. That is a
    geometric property of a single surface, which no limb law can supply.
  - Where interior images are used for science, compute them with the volume, or disclose the shortfall.
- **A stronger atmosphere reference is not needed to answer the slope question.** It may be needed for the interior: the light that
  matters there comes from τ_v < 1. A prescribed linear source is least defensible exactly there, and so are the Gaussian profile, the
  coordinate height and corotation at height.
- **Next consequential I9 issue (not started):** the vertical structure and kinematics of the upper atmosphere, for the final interior.
  It covers the Gaussian tail, proper vs coordinate height and the velocity field above the photosphere, which together carry most of the
  last-frame difference. Other open questions are unchanged: first-image age, broader thermal and spectral assumptions, morphology,
  absolute brightness, sky gain, interior interpretation.

## 10. Regression

Regression ran on the final sources, `renders/refinements/SCIENCE-01/07/regression/run.log`. It started at `076d463`, with nothing uncommitted
in `cosmic_engine`, `tools` or `tests`.

| Check | Result |
| --- | --- |
| CPU suite | 303 passed, 84 skipped, exit 0 (96 s). Includes `tests/test_science07.py` (9) and `tests/test_science06.py` (11, unchanged, against the extended reference). |
| Process-isolated GL | 387 passed in 47 files, every file exit 0, no native crashes. Counted from the progress lines (`regression/isolated-counts.txt`); the same count gives /06's 378. |
| Conventional one-process GL | Not run: 13.69 GiB of commit headroom, and the suite added 16.7 GiB in SCIENCE-01/02. Every one of its tests ran in the isolated suite. |
| Freezes | All eleven exact: science04, science03, science02, science01, journey04, journey03, journey02, journey01, temporal03, temporal02, temporal01 |
| Sources | Unchanged during the run (HEAD `076d463` before and after) |
| GPU device | RTX 3050 confirmed from GL_RENDERER for both display runs; no other GPU job ran alongside them or the GL suite |

Added after the regression began: `tools/science07_bundle.py` and `tools/data/science07/BUNDLE-README.txt` (packaging only, CPU), the
report and the records.

## 11. Files and artifacts

- **Code (tracked):**
  - `tools/science07/`: tracer, Windows wrapper, build, grid, identity check, README with commands.
  - `tools/science07_{survey,film,converge,summary,probes,milne,maps,display,bundle}.py`.
  - `tools/science06_reference.py`: an additive `slopes` and `ffmode` option; the defaults reproduce /06.
  - `tests/test_science07.py`: 9 cases.
- **Data (tracked):** `tools/data/science07/`: the Milne law table, key radii, the 800-ray /07 probes and the reference at four slopes,
  and the main and dense survey summaries.
- **Local, under `renders/refinements/SCIENCE-01/07/`:**
  - `brief/`;
  - `cpu/`: surveys (JSON per grid, per-ray NPZ for the five display states), probes, Milne, `converge.json`, `summary07.json`;
  - `maps/`: float64 basis fields, slope maps, `validate-2.06.json`;
  - `display/slope-{1.5,2.06}/`: runner folders and ZIPs;
  - `analysis/`: `display07.json`, `regions07.csv`, views, compact lossless RGB16;
  - `regression/`;
  - `independent-review.zip`.
- **Records:** [SCIENCE-01-06-corrections.md](SCIENCE-01-06-corrections.md), PHYSICS, BENCHMARKS, DECISIONS, PROJECT_STATUS, snapshots.

## 12. Limits, and how to restore the baseline

- **Limits:**
  - The source is prescribed, linear in vertical depth, grey, with the effective-temperature spectrum at every depth. There is no
    scattering solution, thermalisation or colour correction.
  - The Milne check covers the faces only.
  - Slope 0 is a stress case. The slope range is a controlled sensitivity, not a physical bound.
  - Kinematics and geometry are as in /06: corotation at height, coordinate height, no vertical or inflow velocity, a stationary atmosphere.
  - Five display states.
  - GPU execution time is not measured.
  - The display runs recorded `d74a7ab` as the checkout's HEAD; the /07 code was not yet committed, but every display source the runner
    hashes was unchanged.
- **Rollback:**
  - The /07 code is commit `076d463` plus records. Revert them to return to the /06 tree.
  - The reference change is additive.
  - No default, preset, shader or master was touched. The accepted baseline remains the thin C200 plane with working combination
    `65a8995d90f64873`.
