# SCIENCE-01 / 04 — How much sky and disk does a finite emitting surface hide?

**Status:** delivered for independent review (2026-12-18). Branch `science-01-iteration-04` from `0ea47db` (the completed SCIENCE-01/03); review recorded at `9cf262e`, checkpoint 1 at `ced51c8`. **I9 stays open.** Defaults, presets, shaders and masters are unchanged. No new setting was added; the engine changes are the three review fixes of checkpoint 1.

## Summary

- **The 200 r_g truncation matters only early in the fall.** Against the uncropped C200 control, the full O563 disk changes 8.0% of the sphere by more than 10 display codes at the opening (300 r_g), 4.9% at 150 r_g, 1.7% at 60 r_g and 0.4% at 14 r_g. Weighted by frame duration over the whole film the figure is **2.0%**. Of that, 1.6 points already come from extending to 400 r_g.
- **What the truncation changes is sky, not disk.** The extra outer disk covers 31% of the sphere at the opening. That cover hides 28.7% of the sky's light there, while the new outer emission is faint. Total light falls by 9.8% at the opening and by 1.5% over the film. No later image of the inner disk is hidden by the outer disk at any state. Inside the region both disks share, the picture changes by at most 6.4 × 10⁻⁴ (relative rms).
- **Cropping D3 has no effect.** The cropped and uncropped C200 controls differ by less than 3 display codes at every pixel of every state.
- **Finite height does matter, and near the hole.** I treated the disk's emitting surface as a slab z = ±kH(ρ), using scenario B's α-disk thickness. Even at 7 H, the extra sphere it covers is small: at most 1.7 points, at 3 r_g. But the radius first seen moves. At 7 H, more than 20% of that radius shifts over 10.7% of the sphere at 14 r_g. A steady Page–Thorne source then gives more light: +1.7%, +7.2% and +13.1% at 14 r_g for 1, 4 and 7 H, and +4.9%, +19.9% and +35.5% at 3 r_g. Height and extent hardly interact (at most 0.6 points).
- **The independent geometry agrees with the reviewer's table** to about 2 × 10⁻⁵ of the sphere. It agrees with the shader masks on 99.66–99.97% of the solid angle. The historical JOURNEY cover figures were rendered "disk light > 0" pixels; they are explained in section 3.
- **The black interior region is correct.** It is light from the other side of the eternal solution, and inside the horizon such rays have negative photon energy, so no physical source can supply them (section 3).
- **Recommendation (section 6):**
  - **Retain C200, disclosed.** The truncation is a creative choice for the opening, and its effect fades by 60 r_g.
  - **Keep the crop.**
  - **Pursue height next, as photometry.** Near the hole the zero-height approximation is the larger uncertainty, and the next experiment should test the surface's photometry, not its visibility.
  - **Not attributable to extent:** the emission-time setting changes the picture far more near the hole (20% of the sphere over the film).
- **Checkpoint 1 fixed the review's three defects** (resume identity, all-or-nothing refinement setup, preflight scope) and froze the combined control before any engine change was relied on.

| Comparison (2048 × 1024) | Opening, 300 r_g | 150 r_g | 60 r_g | 14 r_g | Horizon | Film, by frame time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Crop (C200 cropped → uncropped) | 0 | 0 | 0 | 0 | 0 | 0 |
| Extent to 400 (C200u → C400) | 6.33% | 3.96% | 1.33% | 0.34% | 0.13% | 1.63% |
| Extent to 563 (C200u → O563) | **7.96%** | **4.88%** | **1.68%** | **0.42%** | **0.15%** | **2.01%** |
| Emission time (C200, delay off → the working combination) | 2.98% | 17.5% | 29.2% | 32.9% | 5.45% | 20.2% |

*Share of the sphere (by solid angle) changed by more than 10 eight-bit display codes, final RGB16 output at fixed presentation.*

## 1. Checkpoint 1: the control and the review's findings

**Combined control frozen first.** I recorded the freeze from a clean worktree of `9cf262e`, the untouched /03 engine, using `tools/science04_freeze.py` → `tools/data/science04_freeze/combined.json`.
- **Coverage:** 16 frames at 2048 × 1024 (4, 8 and 16 samples) and 3 at 7680 × 3840 (frames 19,812, 19,813 and 24,975).
- **Against /03:** compared with /03's freeze of the separate path, all 19 frames are equal. The 8K digest is `65a8995d90f64873`.
- **On the fixed engine:** the freeze verifies exact.
- **Order of work:** I edited the engine before recording the freeze. That is why the record comes from the clean worktree, and the snapshot says so.

**Defects fixed** (`cosmic_engine/offline.py`, tests in `tests/test_science04.py`):

| Finding | Fix | Tests |
| --- | --- | --- |
| A PNG frame was skipped on a same-digest sidecar after a yaw change, or with an empty PNG; a stream segment was skipped with an empty MP4 and an old shot | Each output carries an identity: shot, exact frame or range with step, method, precision, engine source and shader hash, resolved settings, renderer. A file is reused only if the identity, the renderer and the recorded bytes and SHA-256 all match. Sidecars and records are written atomically, and only after the output. | Warm reuse; changes of yaw, settings, renderer and engine hash; empty, swapped and truncated outputs; cut sidecars; a subset of a sequence; a fresh-process resume; stream cases through a fake encoder |
| A failure in the first refinement setup left it marked ready | `_refine_setup` builds everything or nothing. On failure it releases each object it made, then re-raises. `close()` releases them too. | GL: failures injected on a fresh renderer at the depth texture, at the shared framebuffer and at the first program. Each leaves nothing behind, and a retry matches a fresh control's hashes. |
| Preflight accepted an unknown journey, 2/32 sampling and uncropped O563 | The fused/shared preflight accepts only the tested I8-DEV settings: a known journey, and nothing outside name, size, delay, schedule and buffers. Texture sizes may differ only for `fixture=True` test renderers. | 13 single refusals, plus fixtures and digests |

**Corrections to /03** (the /03 report is left intact):

| /03 said | Correct statement |
| --- | --- |
| A radius error of 5.73e−8 | That error is **relative**. |
| Timed 8K frames were hashed | /03 timed four consecutive frames per pose and hashed the last. That gives **ten distinct timed 8K matches**, plus three pre-edit freeze matches. |
| The memory ledger, without a qualifier | A **frame-zero** figure. When the compact map activates, its mip levels add about 10.67 MiB beyond its 32 MiB base. /04 quotes no ledger figure, so I did not repeat that measurement live. |
| An age bound, without a qualifier | A **local estimate**. |
| The primary group, loosely defined | Four first crossings with mean radius in [6, 17), with a light cut. |
| O563 was refused for its lens | It was refused for its **`disk_outer_smooth`** setting, which conflicts with the cropped D3 domain. O563 does not need a two-pass lens (section 2). |

## 2. The controls, resolved from code

All controls use the I8-DEV journey: Scenario B, E = 1 radial fall, 68° inclination and 8° roll, 300 → 0.75 r_g, 450 s at 60 fps, 180° shutter, 2 × 2 offsets, 4/8/16 main times and 32 boundary times. Seeds, materials, spectra, exposure B and sky gain 0.5 are also the same throughout. Only the fields listed below differ (`tools/science04_extent.py`; each digest at 2048 × 1024 is in `extent/<control>.json`).

| Control | Changes to I8-DEV | Digest (2K) | Two-pass lens | Purpose |
| --- | --- | --- | --- | --- |
| C200c | none (delay off, D3 cropped) | `457b63f5913b1104` | no | the production geometry |
| C200u | `disk_domain_crop=""` | `56cd37f7fc4a1ed2` | no | isolates the crop |
| C400 | + `disk_extent=400` | `5289ae7cd3605d84` | no | coverage to 400 only |
| O563 | + `disk_extent=563`, `disk_outer_smooth="400,486"`, `disk_outer_ramp=100` | `a1907881f2a65c08` | no | the self-gravity extent |
| S563 | as O563 with `disk_outer_smooth="200,260"` | `0bc2fb088a169571` | no | material transition moved, coverage unchanged |
| WORKING | `disk_delay="later"`, `boundary_schedule="fused"`, `boundary_buffers="shared"` | `a07becf9468908a2` | no | bridge to the working combination |

- **Lens.** `two_pass_lens` is false for every control, and a live trace confirms the flag pass is unused. Extent changes only the coverage and outer material. It does not change `lens_disk`.
- **Crop.** The cropped D3 domain conflicts with `disk_outer_smooth`, which is why /02 refused O563. Every extent comparison is therefore made against the **uncropped** C200u at the same parent texture resolution (D3 at 4096). The crop itself is tested separately.
- **Transition and taper are independent.** S563 moves the 400–486 material transition to 200–260 but keeps the 463–563 coverage taper. Its hidden sky is identical to O563's (31.10% of the sphere at the opening, the same at every state), and its totals differ only in the outer emission.
- **Delay.** Every extent comparison has the delay **off on both sides**, on the same separate path. The working combination enters only through the C200c → WORKING bridge, which isolates emission time and does not compare a delayed C200 with a global-time O563.

## 3. Independent geometry

`tools/science04_geometry.py` integrates backward null rays in float64 from the E = 1 infalling observer.
- **Orbit equation:** u = 1/r, u″ = 3u² − u, with u(0) = 1/R and u′(0) = −(cos α + √(2/R))/(R sin α), where α is the local launch angle from the outward radial.
- **Integration:** RK4 with step π/512 and Hermite interpolation between steps.
- **Disk crossings:** at atan2(cos i, −sin i cos ψ) + kπ.
- **Quadrature:** midpoints in (α, ψ), weighted by solid angle.

**Against the reviewer's 8192² table**, at 4096² here:

| Observer | Smooth C200 | Smooth O563 | Sharp C200 | Sharp O563 |
| ---: | ---: | ---: | ---: | ---: |
| 300 | 0.053389 (0.053388) | 0.347388 (0.347387) | 0.054053 (0.054053) | 0.365058 (0.365058) |
| 150 | 0.274496 (0.274498) | 0.423799 (0.423801) | 0.276010 (0.276011) | 0.429804 (0.429807) |
| 60 | 0.413253 (0.413249) | 0.453603 (0.453599) | 0.413579 (0.413573) | 0.455760 (0.455756) |
| 14 | 0.436667 (0.436681) | 0.445851 (0.445864) | 0.436737 (0.436750) | 0.446374 (0.446387) |

*The reviewer's value is in parentheses.*

- **Convergence:** I ran 512², 1024², 2048² and 4096² (`geometry/cover-*.json`). Every entry settles to within 2 × 10⁻⁵ of the sphere. At 14 r_g, the 512² value is about 10⁻⁴ off. No ray is left unresolved when the integration ends at φ = 12π.
- **Smooth vs sharp:** with the assumed tapers the added cover at 300 r_g is 29.40 points; with sharp edges it is 31.10. As the brief notes, neither is the sky light lost. That is measured in section 5.

**Against the shader masks.** `tools/science04_pixels.py` maps each 2K pixel to (α, ψ) exactly as the renderer does and finds its first crossing radius. The reference's sharp mask and the rendered "disk light > 0" mask then agree as follows:

| Where | Agreement | Covered: render / reference |
| --- | --- | --- |
| Outside the horizon | 99.66–99.97% of the solid angle | C200u at 150 r_g: 27.69% / 27.60%. O563 at the opening: 36.49% / 36.51%. |
| Inside the horizon | 99.75% | Last frame: 3.84% / 3.61% |

The rendered mask is slightly larger because the pixel footprint spreads light past the sharp edge.

**The historical JOURNEY figures.** JOURNEY-01/03 quoted 5.4% cover for C200 and 36.5% for O563 at the opening. Both are "disk light > 0" pixel counts from 4096 × 2048 renders, so they measure sharp edges plus pixel footprint. They match the sharp geometry here: 5.405% and 36.51%. The "23–31%" range quoted for the extension is the sharp-edge difference between those masks at the outer states. None of these figures measures sky luminance.

**The interior.** Inside the horizon some rays have photon energy E = 1 + cos α √(2/R) < 0. Traced backward, such a ray comes from the other exterior of the eternal solution, and no source in a collapse spacetime can supply it. It must be dark. At R = 0.75 that is every ray with α > 127.7°, which is exactly the renderer's black region. The first version of the reference integrated those rays and disagreed with the render (4.79% vs 3.84% at the last frame). It now ends them, and for R < 2 it stops a ray at the horizon only while du > 0. With those two fixes it agrees on 99.75% of the solid angle. The sharp C200 cover at 0.75 r_g is 0.0360 (1024²).

## 4. Finite height

**Scenario B's disk.** Scenario B is M = 10⁹ M☉, L/L_Edd = 0.03, α = 0.1. Its one-zone α-disk gives the pressure scale height H(ρ) ([Shakura & Sunyaev 1973](https://ui.adsabs.harvard.edu/abs/1973A%26A....24..337S/abstract)), using `tools/light02_scenario.vertical` with the Page–Thorne flux of JOURNEY-01/01:

| ρ (r_g) | 6.5 | 10 | 18 | 30 | 60 | 100 | 200 | 400 | 563 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H (r_g) | 0.005 | 0.077 | 0.19 | 0.28 | 0.39 | 0.46 | 0.61 | 0.94 | 1.22 |

H/ρ never exceeds 0.011. H goes to zero at 6 r_g (zero torque), so there is no inner wall. These are steady model estimates, not observations. The old 0.03 feature scale, the local flux bound and the self-gravity estimate of 563 r_g remain distinct quantities.

**The bracket.** I keep the scale height, the emitting surface and the optical depth separate. The emitting surface is Z = kH, with:
- **k = 0:** the thin control.
- **k = 1:** the pressure scale height.
- **k = 4:** roughly where electron-scattering depth 1 lies above a Gaussian atmosphere. For a midplane depth τ_es of 10³–10⁴, that depth falls at 3.3–3.9 H; this is my estimate.
- **k = 7:** the photosphere in radiation-MHD shearing boxes ([Hirose, Krolik & Stone 2006](https://arxiv.org/abs/astro-ph/0510741), already cited in PHYSICS).

None of these is a measurement for this disk.

**Method** (`tools/science04_height.py`):
- **Coordinates:** cylindrical about the disk normal, ρ = √(r² − z²) with z = x·n. The surfaces are z = ±Z(ρ) for 6 ≤ ρ ≤ outer.
- **Sampling:** a ray can be inside the slab only near a plane crossing. Each crossing's window, asin(k·aspect/amplitude), is sampled with an odd number of points that includes the crossing itself. The first sample inside the slab is refined by bisection.
- **Rims:** a ray entering through the outer rim counts as covered and is reported separately (`rim`). It is never treated as emission, so no vertical wall emits.
- **Order of encounters:** encounters keep their crossing order. Capture and the near-critical rays come from the same orbits as section 3.
- **Metrics recorded:**
  - cover;
  - whether an earlier slab now hides a later thin image;
  - how far the first-seen radius moves (5% and 20% thresholds);
  - a **steady-source proxy:** the ring-mean Page–Thorne flux at the radius first seen, per solid angle. The proxy has no texture, shifts, limb law, delay or later images, so it shows how far height moves the visible emission and nothing more.

**Convergence.** The 512²/129 and 1024²/257 surveys agree as follows:

| Quantity | Largest difference |
| --- | --- |
| Cover | 1.2 × 10⁻⁴ of the sphere |
| "Moved more than 20%" | 1.2 × 10⁻³ |
| Steady-light change | 0.13 percentage points |

All three are well below the effects reported. The thin limit (k = 0) reproduces the section 3 geometry.

**Results, C200 at 1024²/257** (all shares are of the whole sphere; `height/height-1024-257.json`):

| Observer (r_g) | Added cover, 1 / 4 / 7 H (points) | First-seen radius moved > 20%, 4 / 7 H | Steady light, 1 / 4 / 7 H |
| ---: | --- | --- | --- |
| 300 | 0.03 / 0.13 / 0.23 | 0.00% / 0.003% | −0.3% / −1.2% / −2.0% |
| 150 | 0.15 / 0.62 / 1.10 | 0.001% / 0.003% | −0.2% / −0.7% / −1.3% |
| 60 | 0.16 / 0.64 / 1.12 | 0.003% / 0.003% | +0.1% / +0.3% / +0.6% |
| 30 | 0.15 / 0.62 / 1.08 | 0.009% / 4.7% | +0.7% / +2.9% / +5.2% |
| 14 | 0.15 / 0.60 / 1.06 | 4.4% / 10.7% | +1.7% / +7.2% / +13.1% |
| 8 | 0.15 / 0.62 / 1.08 | 6.9% / 11.4% | +2.1% / +8.4% / +15.2% |
| 5 | 0.16 / 0.62 / 1.18 | 6.9% / 9.8% | +2.7% / +10.9% / +19.4% |
| 3 | 0.16 / 0.65 / 1.69 | 5.6% / 7.0% | +4.9% / +19.9% / +35.5% |

- **Hidden images:** no later image is hidden by an earlier slab at any radius or k (`earlier_image` = 0).
- **Rims:** rim cover appears only for C200 at 300 r_g, up to 0.27%.
- **Extent vs height:**
  - The extent effect (O563 − C200) at k = 0 is 31.1 points at 300 r_g and 0.96 at 14 r_g.
  - At 7 H the interaction term, (O563 − C200 at 7 H) − (O563 − C200 at 0 H), lies between −0.38 and +0.60 points.
  - Height and extent are therefore separable. Extent dominates far out; height dominates within about 30 r_g.

**Film-weighted** (`summary.json`; each state's value is held over the frames nearest it):

| Height | Added cover | Steady light | Radius moved > 20% |
| --- | --- | --- | --- |
| 1 H | +0.14 points | +1.7% | 0.3% of the sphere |
| 4 H | +0.56 | +7.0% | 3.1% |
| 7 H | +1.12 | +12.6% | 5.4% |

*C200; O563 within 0.2 points of each.*

**What this does and does not show.** Height adds little to visibility, but it moves the surface the viewer sees inward and upward near the hole. With a steady flux law that brightens the disk image by a few to tens of percent within 30 r_g. A geometry-only model cannot give the actual photometry, which also depends on the normals, the limb law, Doppler and gravitational shifts, and emission time. I did not make diagnostic photometric images (section 6).

## 5. What reaches the viewer

**Method** (`tools/science04_extent.py`, `science04_compare.py`):
- **States:** 12 rendered at 2048 × 1024 from the renderer's own timeline, at frames 0, 3,312, 4,509, 8,332, 11,144, 14,453, 17,307, 19,932, 23,023, 24,975, 26,041 and 26,999. These are the opening, 200, 150, 60, 30, 14, 8, 5 and 3 r_g, the horizon, the interior at 1.25 r_g, and the last stored frame.
- **Layers:** each state is rendered with full sky and again with sky gain 0, which separates the disk and sky layers.
- **Measures:**
  - classes by solid angle: shared disk; later image hidden; sky hidden;
  - sky light lost;
  - disk light added;
  - total light;
  - relative change in the shared region;
  - display codes and CIE L\*;
  - six cube faces.
- **Frame weighting:** each frame of `timeline.csv` (27,000 rows) is assigned to its nearest state, then weighted by its duration.

The film's time is concentrated near the hole: 12.3% of frames lie outside 200 r_g, 16.7% outside 150, 30.9% outside 60, 53.5% outside 14 and 92.5% outside 2 r_g.

**C200u → O563 by state:**

| State | Sky hidden (sphere) | Sky light lost | Total light | > 10 codes | > 3 codes | Mean dL\* |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Opening, 300 | 31.1% | 28.7% | −9.75% | 7.96% | 19.3% | 0.63 |
| 200 | 24.6% | 27.8% | −4.32% | 7.59% | 16.7% | 0.58 |
| 150 | 15.4% | 23.0% | −3.29% | 4.88% | 10.8% | 0.36 |
| 60 | 4.22% | 12.5% | −0.50% | 1.68% | 3.15% | 0.12 |
| 30 | 2.02% | 7.9% | −0.15% | 0.82% | 1.50% | 0.07 |
| 14 | 0.96% | 5.0% | −0.06% | 0.42% | 0.71% | 0.05 |
| 8 | 0.58% | 3.2% | −0.08% | 0.28% | 0.45% | 0.04 |
| 5 | 0.39% | 1.6% | −0.23% | 0.23% | 0.34% | 0.04 |
| 3 | 0.25% | 1.2% | −0.47% | 0.18% | 0.25% | 0.03 |
| Horizon | 0.17% | 1.0% | −0.58% | 0.15% | 0.20% | 0.03 |
| Interior, 1.25 | 0.11% | 0.8% | −0.57% | 0.11% | 0.16% | 0.02 |
| Last | 0.07% | 0.6% | −0.50% | 0.07% | 0.11% | 0.01 |
| **Film** | 6.46% | 9.9% | −1.55% | **2.01%** | 4.36% | 0.16 |

*Sky light lost is a share of the C200u sky's light.*

- **Hidden later images:** none at any state. Total light behind the new cover is sky.
- **Shared region:** relative rms change at most 6.4 × 10⁻⁴. The extent-dependent profile table, normalization and D3 filtering leave the shared disk practically unchanged.
- **Negative sky values:** the sky = full − disk subtraction leaves 50 pixels slightly negative, from rounding. They are counted as they come out.

**Where it shows** (O563, cube faces; added cover / share over 10 codes):

| State | Forward | Rear | Left | Right | Zenith | Nadir |
| --- | --- | --- | --- | --- | --- | --- |
| Opening | 32.1 / 16.9 | 0 / 0 | 36.7 / 9.3 | 20.7 / 8.8 | 0 / 0 | **96.6 / 12.7** |
| 150 | 7.0 / 6.5 | 11.6 / 0.9 | 24.8 / 7.8 | 18.1 / 8.7 | 0 / 0 | 30.4 / 5.4 |
| 60 | 3.8 / 3.6 | 8.1 / 0.4 | 6.7 / 2.7 | 6.3 / 3.4 | 0 / 0 | 0 / 0 |
| 14 | 1.2 / 1.2 | 1.5 / 0.0 | 1.5 / 0.7 | 1.4 / 0.6 | 0 / 0 | 0 / 0 |
| Horizon | 0.1 / 0.3 | 0.2 / 0.0 | 0.3 / 0.2 | 0.3 / 0.2 | 0.1 / 0.2 | 0.1 / 0.1 |

At the opening the extended disk fills almost the whole nadir face and a third of the forward view. The forward face is where a viewer looks.

**Intermediate controls:**
- **C400** reproduces 81% of O563's film-weighted change (1.63% vs 2.01%).
- **S563** differs from O563 only in the outer emission: 1.77% over 10 codes, with identical hidden sky.
- **So the visible effect is the lost sky and the cover itself.** How the outer material is shaded matters little.

**Emission-time bridge** (C200c, delay off → the working combination). It hides no sky but changes 29–33% of the sphere by more than 10 codes between 60 and 8 r_g (mean dL\* 4.0–4.7). Over the film that is 20.2%, ten times the extent effect. This is the /01–/03 emission-time result, not part of the extent question. Comparing delayed C200 with global-time O563 would have attributed it to extent.

**Native 8K** (`tools/science04_native.py`; 7680 × 3840, frames 0, 4,509 and 24,975; C200c, C200u, O563, each in its own process):
- **Hashes:** C200c's digest is `4a4cbab99b62a68f`, the I8-DEV control. C200u is `8c4232dc17aa1b57` and O563 `9788aa1780beae04`. Linear RGBA32F and final hashes are in `native/<control>.json`.
- **Crops:** 16-bit crops (`native/*.png`) sit at the windows of largest change. Over 10 codes between C200u and O563: 32.6% of the opening crop, 24.3% at 150 r_g and 0.5% at the horizon.
- **What changes, viewed:** at the opening and 150 r_g, O563 replaces stars and sky with a dark, streaky outer surface. At the horizon only thin edge lines differ.

**Memory at 8K** (NVML card sampling; driver counters read before the context closes):

| Control | Card peak | Driver evictions during the run | Driver available, start → end | Max system commit |
| --- | ---: | ---: | --- | ---: |
| C200c | 3,900 MiB | 14 | 1,462 → 231 MiB | 22.8 GiB |
| C200u | 3,928 MiB | 126 | 1,270 → 197 MiB | 23.0 GiB |
| O563 | 3,899 MiB | 124 | 1,270 → 213 MiB | 23.2 GiB |

- **Headroom:** uncropped D3 costs card headroom. The driver evicted about nine times as often as in the cropped run, and less than 200–230 MiB remained available.
- **No timings:** the 1024² height survey was running on the CPU at the same time, so frame times (8.4–53 s) are not benchmarks, and none are quoted.
- **First attempt kept:** an earlier attempt read the driver counters after the context had closed. It is kept in `native-attempt1/`, and its frame hashes are identical.

**Short sequences** (2K, frames 3,297–3,326, around the 200 r_g crossing; `sequence/sequence.json`):

| Measure | C200u | O563 |
| --- | ---: | ---: |
| Mean frame-to-frame change | 0.24 codes | 0.37 codes |
| Largest share of a frame over 10 codes between consecutive frames | 0.004% | 0.004% |
| Max / median frame-to-frame step | 1.01 | 1.01 |

- **Between controls:** O563 differs from C200u by 7.55–7.63% of the sphere over 10 codes in every frame, steadily.
- **Temporal artefacts:** no popping or shimmer is introduced.

**Masks and differences** (`tools/science04_images.py` → `compare/images/`): for the opening, 150 r_g, 14 r_g and the horizon, a 2K mask of where each control has disk light (grey both, orange O563 only, blue C200u only: none anywhere) and |O563 − C200u| in display codes × 10.

**Seam and poles** (`tools/science04_seam.py` → `compare/seam.json`):
- **Seam:** the step across the equirectangular seam is 0.05–0.93 of the mean step between neighbouring columns in every state and every sequence frame, so no seam is visible.
- **The difference image:** O563 − C200u has a larger step at the seam (0.66 vs 0.40 codes at 150 r_g). The seam meridian looks to the rear, where the extension adds cover at that state; this is not a seam artefact.
- **Poles:** the spread along the bottom pole row reaches about 8 codes at 30 r_g, 3 r_g and the last frame. It is identical in both controls, so it is unrelated to extent. I note it for I10.

## 6. Recommendation

1. **Retain C200 with its cropped D3, disclosed as a truncation.**
   - **Where it matters:** the effect is the hidden sky. It matters only before about 60 r_g, the first 31% of frames, chiefly at the opening, where O563 would hide 29% of the sky's light and fill the lower view.
   - **What it is:** a creative and staging choice, not a physical requirement. A real disk would extend at least to its self-gravity radius, and possibly well beyond as a cooler, thicker flow. 563 r_g is an estimate, not an observed edge.
   - **What to disclose:** the opening shows a disk truncated at 200 r_g, which shows more sky than a full disk would.
   - **If a fuller disk is wanted:** C400 gives 81% of the visual effect. Uncropped D3 costs about 30 MiB of card headroom at 8K and many more driver evictions, so it needs a memory review first.
2. **Keep the crop.** It is pixel-equivalent everywhere.
3. **Pursue finite height next, as photometry.**
   - **The finding:** near the hole the zero-height plane is the larger approximation. For the bracket 1–7 H, the visible surface moves enough to change a steady source by +2% to +35% within 30 r_g, while visibility barely changes.
   - **Why the size is open:** the bracket is wide because the emitting height is uncertain (1 H to 7 H). Shifts, limb darkening and surface normals could raise or lower the effect, so its sign and size in the film are still open.
   - **The experiment that resolves it:** a diagnostic slab surface in the reference (not the production shader). It needs normals, a limb law (Thomson atmosphere), Doppler and gravitational shifts, and emission time, compared with the thin disk at 30, 14, 8, 5 and 3 r_g, at one or two heights. If the difference stays above the display threshold over a meaningful solid angle, a production surface model is warranted.
4. **Keep the emission-time question separate.** Near the hole it changes the picture far more than extent does, and it is already handled by the opt-in working combination.

**Physically supported:** the geometry and the steady proxies above. **Creative preference:** how much outer disk the opening should show. The scientific case does not settle it.

## 7. Tests and regression

**Final regression** (`renders/refinements/SCIENCE-01/04/regression/run.log`, every exit code 0):

| Part | Result |
| --- | --- |
| CPU suite | 265 passed, 84 skipped |
| Isolated GL, one process per test file | 349 passed (340 earlier + 9 in `test_science04`); no native crashes |
| Conventional monolithic GL suite | Skipped: commit 17.12 of 31.54 GiB leaves 14.4 GiB free, and the suite added 16.7 GiB in /02 (`conventional-gl.log`) |
| Freezes | Exact for science04 (new), science03, science02, science01, journey04 to journey01, and temporal03 to temporal01 |
| Sources (`sources.txt`) | Hashed before the run and again after it: unchanged |

**Not covered by the regression run:** `tools/science04_timeline.py`, `science04_summary.py`, `science04_seam.py`, `science04_images.py` and `science04_bundle.py` were written after the regression began hashing. They are CPU-only tools that read stored results and do not touch the engine. Every other changed source either matches the regression's commit (`ced51c8`) or its recorded hash, and the bundle tool checks this.

**Checkpoint 1:** CPU 265 passed; `test_science04` GL 9 and `test_science03` GL 10 passed (`checkpoint1/`). All GPU work ran on the NVIDIA GeForce RTX 3050 4GB Laptop GPU, confirmed by GL_RENDERER.

## 8. Limits

- **Pixel scale:** the 2K survey resolves about 0.18° per pixel. Native 8K confirms three states for three controls only.
- **Thickness model:**
  - **Inputs:** a one-zone model with assumed α, mass and accretion rate.
  - **Outer edge:** it cuts off sharply at the outer edge. The outer disk could flare or warp, and is not modelled.
  - **The atmosphere's form:** k = 4 assumes a Gaussian atmosphere, and k = 7 transfers the shearing-box result to this disk.
- **Steady proxy:** the steady light is a proxy, not photometry (section 4).
- **Film weighting:** frames take the value of the nearest surveyed state, so between states the figures are interpolated, not measured.
- **Interior:** the interior result holds for the eternal-solution geometry the renderer uses. A collapse spacetime would differ inside the horizon only in detail; the dark region is already the physical choice.
- **8K timings:** no 8K frame times are quoted, because those runs overlapped a CPU job.

## 9. How to restore

Nothing in the defaults, presets, shaders or masters changed, so the accepted baseline is still current.

- **The /03 engine:** `git checkout 0ea47db -- cosmic_engine/offline.py`.
- **The rest of /04:** the analysis tools and tests are new files and can be removed by path.
- **Checking the controls:** the freezes verify any restored state (`python tools/science04_freeze.py verify`).

## 10. Still open

- First-image age.
- Thermodynamics and spectra.
- Morphology.
- Absolute brightness.
- Sky gain.
- Interpretation of the interior.
- The bottom-pole row spread noted in section 5.
- I10 remains convergence; I11 remains headset and delivery.
- Nothing was viewed in a headset, published or uploaded.
