# SCIENCE-01/06 — Does distributed emission through a stratified atmosphere change the result enough to replace the scattering surface?

Improvement SCIENCE-01, iteration 06. Branch `science-01-iteration-06`, from `science-01-iteration-05` at `ab9d18e`. Brief: `LOCAL-CODEX.md` in
`SCIENCE-01-06-Local-Codex.zip`, logged verbatim in [requirements.md](../requirements.md). Comparison baseline: the accepted thin C200 plane
and working combination `65a8995d90f64873` (unchanged). No default, preset, shader, master or production-film change; nothing pushed.

## Summary

- **Answer.** Integrating emission through the stratified atmosphere changes the picture much less than raising the surface did, and the
  extra change is about the size of the uncertainty in the prescribed source. On this evidence it does not justify replacing the
  vertical-electron-depth-one surface in the reference. The surface stays the candidate. Distributed emission becomes a checked upper
  bound on what a finite-thickness emitting layer adds.
- **Linear light over the film**, as playback-frame means, interpolated in ln r between 21 survey states. The 41-state grid, finer step
  and resolution agree to within 0.05 percentage points.

  | Comparison | Change |
  | --- | ---: |
  | Distributed emission vs plane | +6.29% |
  | Surface vs plane | +5.18% |
  | Distributed vs surface | +1.00% |

  - **By state, distributed vs surface:** +0.4% at 14 r_g, +1.5% at 5 r_g, +3.2% at the horizon and +6.2% at the last frame.
  - **Sensitivity to the source:** the limb slope of the prescribed source (2.06 → Eddington's 1.5) moves the distributed-vs-plane gain
    by up to 1.5 points on a paired ray sample. That is comparable to the whole distributed-vs-surface gap (1.0 point over the film, about 3 points at the horizon).
- **RTX display, matched sampling.** Five states on the RTX 3050; percentages are the solid-angle share of the sphere over 10 codes.

  | Comparison | 14 r_g | 8 r_g | 5 r_g | Horizon | Last |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | Distributed vs plane | 11.20% | 11.64% | 9.23% | 4.90% | 4.76% |
  | Surface vs plane | 9.55% | 10.44% | 8.37% | 4.19% | 3.33% |
  | Distributed vs surface | 0.04% | 0.13% | 1.15% | 1.24% | 1.66% |

  At the last frame none of the change falls in the forward view: it lies below (46%), left (30%), right (21%) and above (3%).
- **The provisional work holds up:**
  - The tracer reproduces on Windows to 4e-9.
  - An independent NumPy reference matches it to ~1e-5 per ray on an unbiased 800-ray sample; rays carrying light have a 99th
    percentile of 0.26% at the map step.
  - The prepared maps rebuild bit-identically, apart from up to 9 surface-edge pixels per state.
  - The RTX output is lossless and its metrics recompute exactly.
- **The /05 review patch** is applied as its own reversible commit (`a355c2d`), after an independent check. The /05 measurements are left
  as they were.
- **Regression:** CPU 294 passed, 84 skipped; isolated GL 378 passed, every file exit 0; all 11 freezes exact; conventional GL not run (headroom). See section 8.

## 1. Starting point and drift

- **Drift check.** The brief's snapshot was `science-01-iteration-05` at `0f94712`. The checkout was at `ab9d18e`, which differs from
  it only in records: the /05 review, the RTX replay and its review. There was no source drift.
- **Previous evidence kept as recorded:** the /05 RTX check of scattering surface vs plane, over ten codes.

  | State | Over 10 codes |
  | --- | ---: |
  | 14 r_g | 9.551% |
  | 5 r_g | 8.379% |
  | Horizon | 4.187% |
  | Last frame | 3.264% |

  - The direct scattering vs 4H area was at most 0.387%.
  - The last forward crop missed most of the change.
  - The C++ surface here reproduces those figures independently: 9.552%, 8.369%, 4.187% and 3.332%. That is within 0.07 points with a
    different solver and sampling.
- **Unchanged:** I8 is closed and I9 open. The thin C200 crop and working combination `65a8995d90f64873` are as they were.

## 2. The /05 review patch (`a355c2d`)

- **How it was applied.** There were no equivalent fixes in the tree.
  - `science05-review.patch` (LF) fails `git apply --check` on the CRLF working files. `science05-review-crlf.patch` passes, and only it
    was applied.
  - It changes `tools/science05_surface.py` and `tools/science05_film.py`, and adds `tests/test_science05_review.py` (5 cases).
- **What it fixes:**
  - classification of the surface face at the converged event, not at the bracket start;
  - a plane hit inside the final step before u = 0;
  - the PG delay on rapidly outward steps, where the large radial term is now integrated analytically;
  - duplicate bridge states among the film anchors.
- **Independent check** (`renders/refinements/SCIENCE-01/06/patch/`), against a separate plain RK4 at π/32768:

  | Ray | Reference | Patched | Original |
  | --- | --- | --- | --- |
  | Rapid outward, delay | 64.72031 | 64.72031 at π/512 | 64.97111 at π/512, 64.74199 at π/1024 |
  | Terminal ray | plane hit at r = 189.7106 | found at π/512 and π/1024 | missed at both |

- **Not re-measured.** The /05 figures came from the unpatched solver and are kept as they were. The /06 conclusions use the independent
  C++ tracer, so the patch does not enter them. The close agreement above bounds its effect on the /05 display figures.

## 3. The model, and what it is not

- **Geometry and gas.**
  - Stationary Schwarzschild; the C200 observer, rotation and screen conventions.
  - Gas on circular orbits with Ω = ρ^(−3/2) about the disk normal at every height. The redshift is
    g = (1 − 2/r − 1/ρ)^(1/2)/(E − Ω L_z), evaluated at the actual off-plane radius.
- **Atmosphere.**
  - Vertical electron-scattering column τ_es0 and pressure scale height H from the /04 thickness table, unchanged and verified.
  - Gaussian scattering coefficient α′ = τ_es0 √(2/π) e^(−s²/2)/H, with s = |z|/H and z = r|cos θ| taken as the vertical distance.
  - Proper fluid-frame path ds′ = r² dφ/(g L). Opacity is grey, so τ is invariant.
- **Source: prescribed, not solved.** S = Y(gT) (1 + 2.06 τ_vertical)/(1 + 2.06·2/3), with T = 29225 K (F/F_max)^(1/4) the local
  effective temperature from the Page–Thorne flux.
  - Its plane-parallel formal integral through a deep column gives exactly the limb law (1 + 2.06μ)/norm used by the plane and the
    surface, with unit flux (tested).
  - It is therefore the same emitter as the surfaces, spread over depth. The spectrum is the shifted blackbody of the effective
    temperature at every depth, and only the grey depth weighting varies.
- **What a self-consistent scattering solution would add.** It would solve S = (1 − ε)J + εB with ε ≪ 1 (Thomson-dominated, ε from
  free-free absorption) and the radiative-equilibrium temperature structure. The emergent spectrum would then be a modified, colour-
  corrected blackbody formed near the thermalisation depth, and the limb darkening would follow from the solution rather than be imposed.
  None of that is modelled. The comparison here measures geometry: where along a ray a prescribed emitter is seen, and how much sky it
  hides. It says nothing about spectral formation.
- **Free-free sensitivity.** A separate run adds free-free opacity (τ_ff0 profile, ∝ e^(−s²)) to the extinction only. It changes the
  film result by about 1e-6, because free-free is negligible at s ≈ 3.5–4. That bounds the extinction effect, not thermalisation.
- **Cutoffs and boundaries.**
  - The volume integral is truncated at s > 9, and a ray stops at line-of-sight depth 22; both are below 1e-9 of the light.
  - The annulus is 6 ≤ ρ ≤ 200, with no gas inside the ISCO.
  - The surface exists only where τ_es0 ≥ 1. That excludes just the two innermost rows, ρ ≤ 6.00013, where τ_es0 = 0.56–0.79.
  - A ray entering through the outer rim where τ_vertical ≥ 1 is an unlit opaque wall. That happens only from outside the disk (the
    300 r_g opening state, 0.16% of the sphere), so it does not touch the five display states and only negligibly the film mean.

## 4. Validation of the provisional tracer

| Check | Result |
| --- | --- |
| Inputs | `height-model.json` is numerically identical to the /05 output. `model.dat` regenerates from the repository (`tools/science06/inputs.py`) to within 2.8e-14 relative. |
| The photosphere | Sits at τ_es = 1 to 1e-9. |
| Prepared maps' sources | The manifest's source hashes (cinema, journey, delivery, spectral, every shader) match the checkout, and so do the five STEADY layer hashes. |
| Windows build | MSVC 19.44 (`/O2 /openmp /fp:precise`) with a binary-stdout wrapper; the tracer source is unchanged. |
| Reproduction | Every supplied CSV reproduces: the quick surveys to 4e-12 relative, the 21- and 41-state surveys to 4e-9. |
| Independent reference (`tools/science06_reference.py`) | Built separately: its own Hermite orbit, the photon momentum, gas velocity and surface normal as 3-D vectors, the colour straight from `cosmic_engine.spectral`, and the transfer by uniform midpoint sampling. |
| 60 supplied probes | Plane and surface agree to 2e-6 and 8e-6; distributed emission to 5e-4 at the fine step. |
| 800 unbiased rays | 120 uniform in solid angle plus 40 near the cone or rim, at each of the five states. Per state, the summed plane, surface and distributed light agree to ≤ 3.5e-5. For rays carrying light, the per-ray distributed error at the map step (0.02) has a median of 1.4e-5, a 99th percentile of 0.26% and a maximum of 0.84% (a dim, optically thin ray); at step 0.005, a 99th percentile of 0.19%. There are no coverage mismatches. |
| 157 targeted rays | Inner edge ρ < 6.05, outer rim ρ > 185, and grazing μ < 0.03. Plane and surface agree to ≤ 2e-5, except up to 8e-4 on dim inner-edge rays at the last state. Grazing and rim rays agree to ≤ 6e-5 at step 0.005. At the inner edge, a 0.2–0.9% gap was the reference's own sampling: at 16× its samples it converges onto the tracer to 1e-5. One dim inner-edge ray at the last state stays unconverged at about ±1% in both codes; this unresolved near-edge structure is negligible in light. |
| Signs and normalisation | The tracer's closed-form g and μ, including the sign of L_z, agree with the reference's 3-D vector construction to 1e-5. The limb law integrates to unit flux, and the deep-column formal integral recovers it to 2e-3 (tests). |
| Step | Between steps 0.04 and 0.005 the film quantities move by ≤ 4.2e-5. |
| Orbit step | π/1024 vs π/2048: 2.6e-10. |
| Resolution | N 512 → 768 → 1024: ≤ 0.05 points on the film mean; ≤ 0.06 points per state. |
| State grid | 21 → 41 states: −0.02 points. |

No material defect was found in the tracer, so no survey was rerun for a fix. The added `fine` survey, N 1024 at step 0.01, is
for convergence only.

## 5. Linear light (CPU surveys, whole sphere, dΩ/4π)

| Estimate (film, 27,000 frames) | Distributed vs plane | Surface vs plane | Distributed vs surface |
| --- | ---: | ---: | ---: |
| Mean of frame ratios, 21 states, N 768 | +6.305% | +5.179% | +1.005% |
| Same, 41 states | +6.285% | +5.162% | +1.003% |
| Same, N 1024, step 0.01 | +6.309% | +5.183% | +1.005% |
| Ratio of integrals | +6.28% | +5.35% | — |

| State | Distributed vs plane | Surface vs plane | Distributed vs surface |
| --- | ---: | ---: | ---: |
| 14 r_g | +4.33% | +3.87% | +0.44% |
| 8 r_g | +6.13% | +5.33% | +0.76% |
| 5 r_g | +10.48% | +8.83% | +1.52% |
| Horizon | +18.47% | +14.76% | +3.23% |
| Last frame | +26.03% | +18.64% | +6.23% |

- **Light-weighted emission height:** 3.83 H. That is close to the surface's 3.5–4.1 H, so the emission comes from just around the
  photosphere.
- **Sky hidden beyond the plane:** distributed emission hides 0.80% more of the sky than the plane as a film mean. Per state it is 0.8%
  at 14 r_g, rising to 2.4% at the last frame. It never hides less than the plane, to within 5e-6.
- **Source sensitivity.** Light ratios on the uniform 120-ray samples per state, from the reference with the limb coefficient changed
  in both the plane and the volume. The sample is paired but small, so read these as indicative.

  | Limb coefficient | Distributed vs plane, by state |
  | --- | --- |
  | 2.06 (as used) | +5.0 / +6.7 / +8.1 / +22.9 / +10.2% |
  | 1.5 (Eddington) | +5.0 / +6.4 / +7.2 / +21.5 / +9.3% |
  | 0 (isotropic) | +4.8 / +5.1 / +3.8 / +16.1 / +5.7% |

  The distributed-vs-surface gap moves by similar amounts. The prescription matters at the same order as the effect being measured.

## 6. Display (RTX 3050)

- **Device:** `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, `3.3.0 NVIDIA 576.28`.
- **Method.** The supplied runner, `tools/science06/replay06.py`, run unchanged after `--check-maps`.
  - Each state's stored /05 STEADY base frame is replayed for control. The disk is then replaced by the matched CPU maps (plane, surface,
    distributed), each the 2 × 2 average of a 4096 × 2048 ray grid, calibrated with the /05 constant K.
  - Sky is kept with transmission t1/t0. The newly exposed sky that cannot be reconstructed is at most 3.3e-6 of the sphere.
  - Presented through `cinema.PostProcessor`: look I6, srgb-bt709, exposure_path(R), 10-bit.
- **Comparison metric:** the solid-angle share with a maximum-channel RGB16 difference over k × 257.

| State | Control vs stored | CPU plane vs GPU plane, over 10 / max | Comparison | over 1 | over 3 | over 10 | mean | max (codes) |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 14 r_g | ≤ 0.125 code | 0.10% / 98 | distributed–plane | 35.56% | 26.25% | 11.20% | 2.79 | 136 |
| | | | surface–plane | 35.04% | 25.53% | 9.55% | 2.49 | 137 |
| | | | distributed–surface | 10.58% | 1.64% | 0.04% | 0.33 | 49 |
| 8 r_g | ≤ 0.125 | 0.41% / 94 | distributed–plane | 31.10% | 23.25% | 11.64% | 3.22 | 191 |
| | | | surface–plane | 29.97% | 22.19% | 10.44% | 2.77 | 179 |
| | | | distributed–surface | 11.14% | 4.64% | 0.13% | 0.47 | 147 |
| 5 r_g | ≤ 0.125 | 1.00% / 96 | distributed–plane | 24.10% | 15.74% | 9.23% | 3.00 | 205 |
| | | | surface–plane | 23.26% | 14.83% | 8.37% | 2.51 | 221 |
| | | | distributed–surface | 9.29% | 4.57% | 1.15% | 0.52 | 151 |
| Horizon | ≤ 0.125 | 0.19% / 88 | distributed–plane | 11.08% | 9.42% | 4.90% | 2.31 | 202 |
| | | | surface–plane | 10.27% | 8.56% | 4.19% | 1.81 | 213 |
| | | | distributed–surface | 4.71% | 2.87% | 1.24% | 0.53 | 121 |
| Last frame | ≤ 0.125 | 0.06% / 98 | distributed–plane | 6.57% | 5.81% | 4.76% | 2.19 | 194 |
| | | | surface–plane | 4.91% | 4.23% | 3.33% | 1.41 | 195 |
| | | | distributed–surface | 4.77% | 2.58% | 1.66% | 0.84 | 125 |

- **The CPU-vs-GPU plane floor.** The matched CPU plane differs from the GPU plane by more than 10 codes on 0.06–1.0% of the sphere,
  with isolated pixels up to ~98 codes. That comes from different sampling of the same thin disk at sharp edges and photon rings, and it
  is the floor every matched comparison sits on. The raised-vs-plane differences are 5–100× above it. Distributed vs surface is above it
  from 5 r_g on, but comparable to it at 14 r_g and 8 r_g.
- **Sensitivities, distributed vs surface over 10 codes:**

  | State | Matched | Sky-free | Additive |
  | --- | ---: | ---: | ---: |
  | 14 r_g | 0.04% | 0.04% | 0.04% |
  | 8 r_g | 0.13% | 0.17% | 0.13% |
  | 5 r_g | 1.15% | 1.21% | 1.15% |
  | Horizon | 1.24% | 1.28% | 1.24% |
  | Last frame | 1.66% | 1.74% | 1.66% |

  - **Sky-free:** the disk alone.
  - **Additive:** the stored scene plus the matched disk difference.
  - The conclusions do not depend on the sky treatment.
- **Negative luminance vs negative channels.**
  - Negative-Y pixels are 0, 1, 3, 36 and 2 per state. They are identical in every model, so they come from the stored base, not the
    disks. Their magnitude is below 1.3e-8 of mean Y.
  - Negative channels with positive Y (out of gamut) number 73–1,422 per state, and fewer for the raised models than the plane.
  - The display clips both. Neither affects the comparisons.
- **Where the change is**, from `analysis/regions.csv` (solid-angle shares of the over-10 area). In linear light, with calibrated |ΔY|
  before sky, glare and display, the forward 100° square holds 27–37% of the change from 14 r_g to the horizon, but 0.3–0.7% at the
  last frame.

  | State | Comparison | Forward 100° | Left | Right | Down | Up | Back |
  | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
  | 14 r_g | distributed–plane | 20% | 38% | 19% | 8% | 0% | 18% |
  | 5 r_g | distributed–plane | 19% | 35% | 20% | 12% | 0% | 17% |
  | Horizon | distributed–plane | 16% | 32% | 24% | 14% | 5% | 16% |
  | Last frame | distributed–plane | 0.02% | 30% | 21% | 46% | 3% | 0% |
  | Last frame | distributed–surface | 0% | 31% | 21% | 46% | 1% | 0% |

- **Views.** `analysis/views-{14rg,5rg,horizon,last}.png` set GPU original, plane, surface and distributed emission side by side in six
  views (front, left, right, back, up, down; 100°), with log-scale difference heat maps. At the last frame:
  - the raised models thicken the lateral and lower arcs and the secondary image;
  - a raised-atmosphere band appears at the bottom of the back view;
  - distributed emission differs from the surface mainly in the arcs' outer flanks.
- **Integrity.**
  - The RGB16 files unpack losslessly (re-packing reproduces the bytes).
  - The recomputed metrics equal the runner's to 1e-15.
  - The ZIP has 67 entries, CRCs are valid and it matches its folder; SHA-256 `6e8ac8de…1521`.
- **Five display checkpoints cannot establish a film-average screen percentage.** None is claimed. Film figures are linear light only.

## 7. Timing and memory

- **Display, RTX 3050, 2048 × 1024.** The runner's timed call covers the upload of the linear frame, the I6 glare and present pass, and
  the float readback, between `ctx.finish()` calls.
  - The median repeat is 160–194 ms, the same for all models. The first call is 180–453 ms, which includes allocation.
  - The disk model adds no display cost, because it arrives as a prepared image.
- **CPU tracer**, MSVC build, 14 OpenMP threads on 16 logical cores.

  | Work | Time |
  | --- | ---: |
  | One state's map, 4096 × 2048 rays, all three models at once | 8.2–13.2 s |
  | 21-state survey, N 768, step 0.0125 | 30 s |
  | N 512 survey | 11 s |
  | 41-state survey | 19 s |
  | N 1024, step 0.01 | 64 s |

  The first four surveys shared the CPU with reference probes, so their times are upper bounds. The supplied Linux times were 31–51 s
  per map on 7 threads.
- **Memory.** The process working set peaked at 596 MiB, with 1.16 GiB of commit. GL_NVX reported 3.93 of 4.00 GiB of VRAM available
  during the run. The eviction counter was unchanged at 14,354, a system total from before the run. No other GPU process ran.
- **Not measured:** GPU execution time alone (no timer queries in the runner), and a GPU implementation of the volume integral.

## 8. Regression

Regression on the final sources (`regression/run.log`; started at `009edcb` with nothing uncommitted in `cosmic_engine`, `tools` or `tests`):

| Check | Result |
| --- | --- |
| CPU suite | 294 passed, 84 skipped, exit 0. Includes `tests/test_science06.py` (11) and `tests/test_science05_review.py` (5). |
| Process-isolated GL | 378 passed in 46 files, every file exit 0, no native crashes (counted from progress lines, `regression/isolated-counts.txt`; the same count gives /05's 362) |
| Conventional one-process GL | Not run: 13.27 GiB of commit headroom; the suite added 16.7 GiB in SCIENCE-01/02. Every one of its tests ran in the isolated suite. |
| Freezes | All eleven exact: science04, science03, science02, science01, journey04, journey03, journey02, journey01, temporal03, temporal02, temporal01 |
| Sources | Unchanged during the run (HEAD `009edcb` before and after) |
| GPU device | RTX 3050 confirmed from GL_RENDERER for the display run; no other GPU job ran alongside it |

Added after the regression began: `tools/science06_bundle.py` and `tools/data/science06/BUNDLE-README.txt` (packaging only, CPU) and records.

## 9. Files and artifacts

- **Code (tracked):**
  - `tools/science06/`: the supplied tracer and scripts, unchanged, plus the Windows wrapper, the build script and the sample and
    sensitivity scripts; README with exact commands.
  - `tools/science06_reference.py`, `tools/science06_maps.py`, `tools/science06_analysis.py`.
  - `tests/test_science06.py`: 11 cases.
  - `tools/data/science06/`: the model table, ray lists, supplied and Windows survey CSVs, probe comparisons and the limb sensitivity.
  - From the review patch: `tools/science05_surface.py`, `tools/science05_film.py` and `tests/test_science05_review.py`.
- **Local, under `renders/refinements/SCIENCE-01/06/`:**
  - `brief/` (the handoff ZIP);
  - `patch/`;
  - `maps/`: the five prepared maps and manifest, as validated;
  - `maps-rebuilt/rebuild.json`;
  - `display/science06-20261219-171256{,.zip}`: the RTX output, 145 MiB;
  - `analysis/`: `analysis.json`, `regions.csv`, views;
  - `regression/`;
  - `independent-review.zip`.

## 10. Limits, known issues and open questions

- **Prescribed source.** No scattering solution, thermalisation or colour correction, and the spectrum does not depend on depth. Changing
  the limb slope shifts the result as much as the distributed-vs-surface gap.
- **Kinematics and geometry.**
  - Gas rotates with ρ^(−3/2) at every height. There is no vertical velocity and no inflow inside the ISCO.
  - z is the coordinate height, not proper height.
  - The atmosphere is stationary and untextured.
- **Edges.**
  - The outer rim at 200 r_g is an unlit wall when seen from outside; only the 300 r_g state sees it.
  - Unresolved structure at the inner edge reaches about 1% on rare dim rays.
- **Display floor.** CPU-vs-GPU plane sampling differences of 0.06–1.0% over 10 codes underlie every matched comparison.
- **Not run:**
  - The supplied SciPy probes: SciPy is not installed, and the NumPy reference replaces them.
  - The conventional one-process GL suite: skipped by the headroom rule (13.27 GiB free); its tests ran isolated.
- **Open questions, kept from /05:**
  - first-image age;
  - broader thermal and spectral assumptions;
  - morphology;
  - absolute brightness;
  - sky gain;
  - interior interpretation;
  - I9.

## 11. Rollback

- **Code:** the /06 code is one commit (`009edcb`) plus the records; revert them to return to the /05 tree. The review patch is
  separately revertible: `git revert a355c2d`.
- **Unchanged:** no default, preset, shader or master was touched. The accepted baseline is the thin C200 plane with working combination
  `65a8995d90f64873`, as before.
