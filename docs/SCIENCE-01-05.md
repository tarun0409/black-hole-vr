# SCIENCE-01 / 05 — Does a raised emitting surface change the visible film enough to model?

**Status:** delivered for independent review (2026-12-18). Branch `science-01-iteration-05` from `38810f1`: the completed SCIENCE-01/04 (`31ffbd7`) plus the commit recording its review. The tree was clean apart from the four untracked local files (PROJECT_CONTEXT.md and three review archives). Commits: the resume checkpoint `c7dea5d`, then the study tools `68cc29d`; every reported number was regenerated at `68cc29d` (section 9). **I8 stays closed and I9 open.** Defaults, presets, shaders and masters are unchanged. The only engine change is the resume checkpoint. The production renderer has no raised surface; every raised image here comes from the float64 reference.

## Summary

- **Yes, the raised surface changes the visible film. The change is geometric, and its size depends on a height nobody knows well.**
  - **Brightness.** The 4H case is the disk model's own scattering photosphere, 3.5–4.1 H above the midplane. Against the thin plane it brightens the visible disk by +4.2% at 14 r_g and +9.9% at 5 r_g. At the horizon and the last frame the gain is +16.6% and +21.5%.
  - **Display.** Over the film it changes **4.6% of the sphere by more than 10 display codes**, against 2.0% for the whole outer disk in /04. At 8–14 r_g the figure reaches 11–12%.
  - **What exposure cannot absorb.** A uniform brightness scale with the same disk-light change accounts for only 0.35% of the sphere over 10 codes. A geometric remainder of **3.8%** survives on screen: the disk's silhouette against the sky moves, the inner images shift, and new rays are covered.
- **The effect scales with the height.**

  | Surface | Visible disk light over the film | Sphere over 10 codes |
  | --- | ---: | ---: |
  | 1H | +1.4% | 0.40% |
  | 4H | +5.8% | 4.6% |
  | 7H | +10.7% | 8.2% |

  The same one-zone model puts the thermalisation surface lower than the photosphere, at 1.6–3.0 H. Nothing measured here picks k within that 1–4 H range, and the one-zone disk is itself thermally unstable.
- **Recommendation (section 8): resolve that uncertainty first.** Model the emergent surface of a scattering-dominated atmosphere in the reference, then decide on an opt-in production surface.
  - Until then, keep the plane with its error disclosed. For a 4H photosphere the plane under-reports the disk's visible light by about 6% over the film and by 18% at the end.
  - It also leaves the near-hole silhouette about half a degree low.
- **The reference reproduces the review's independent table.** The 4H column agrees to 0.01–0.02 points at 30, 14, 3, 2 and 1.25 r_g, and to 0.2 points at 5 r_g; it extends to the last frame. The plane's g and μ match the shader's to 10⁻¹⁵. The steady GPU disk equals the reference times one constant, to at most 0.55% of the disk light at any state (section 6).
- **Corrections to /04 (section 1)** are made in this report; the /04 report and raw results are unchanged:
  - **Height cover.** It had no bisection, despite its docstring and the report.
  - **Film averages.** They now come both ways: −9.92% vs −2.80% sky for O563.
  - **Direct O563 → S563.** 0.18% of the sphere over 10 codes.
  - **Native statistics.** Recomputed from the 16-bit crops (32.6/24.3/0.53% confirmed). The window mapping is 3.75, not 4.
  - **Interior.** The explanation is corrected: E is a Killing energy, and some positive-E directions are dark too.
- **Resume checkpoint (section 2).** The review's remaining edge cases are fixed with tests: renderer validation on both paths, malformed records, empty outputs, and exception-safe encoders.

| C200, 4H against the plane (2048 × 1024, film presentation) | 300 r_g | 60 | 30 | 14 | 8 | 5 | 3 | Horizon | Last | Film |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Sphere over 10 codes | 0.10% | 0.11% | 1.35% | **10.9%** | **11.5%** | 8.98% | 5.98% | 4.38% | 3.63% | **4.59%** |
| Sphere over 3 codes | 0.73% | 8.36% | 25.2% | 26.5% | 23.4% | 15.8% | 11.5% | 8.63% | 4.51% | 13.1% |
| Geometric remainder over 10 codes | 0.09% | 0.11% | 0.79% | 8.06% | 8.59% | 6.53% | 6.13% | 6.24% | 3.88% | 3.82% |
| Visible disk light | −1.22% | +1.22% | +2.46% | +4.21% | +5.97% | +9.91% | +14.5% | +16.6% | +21.5% | +5.8% |

*Codes are max-channel RGB16/257. The geometric remainder is the candidate against the base disk scaled uniformly to the same disk light. The film column weights the 27,000 stored frames equally, interpolating in ln r.*

## 1. Corrections to the SCIENCE-01/04 analysis

The /04 report and its raw results are unchanged. The corrections below come from the stored /04 records. Every input was checked against /04's local-files inventory (SHA-256). Tool: `tools/science05_corrections.py` → `corrections/corrections.json`.

**Height cover (`science04_height.cover`).**
- **The defect.** The function takes the first sample inside the slab (`argmax(inside)`) and judges a rim from the previous sample. The docstring and the /04 report both claim a bisection that is absent.
- **Effect on the grid check.** Between the 512/129 and 1024/257 files, absolute sharp cover differs by up to 5.7 × 10⁻⁴ (5 r_g, C200, 4H). Added cover differs by up to 2.2 × 10⁻⁴ (3 r_g, 7H). /04 reported 1.2 × 10⁻⁴.
- **The replacement.** The solver of section 4 brackets every surface entry and bisects it. It also recovers steps that jump across a thin slab and probes near-grazing steps.
- **Comparison.** At 30 r_g it gives an added 4H cover of 0.605–0.618 points across grids and steps, against /04's 0.617. Cover alone was never the issue; what /04 lacked was the light.
- **The interaction depends on the observable.** At 30 r_g and 7H, the share whose first radius moves by more than 20% is 4.81% for C200 and 6.83% for O563 (the review: 4.73/6.76). Visible light adds identically for both (+2.45% at 4H). Section 7 gives the table.

**Film averages.** /04 interpolated each state's fraction in ln(observer radius) over the stored frames. That is a mean of fractions. A ratio of time integrals answers a different question:

| Pair (baseline) | Sphere over 10 codes | Sky light: mean of fractions | Sky light: ratio of integrals | Total light: mean of fractions | Total light: ratio of integrals |
| --- | ---: | ---: | ---: | ---: | ---: |
| C200c → C200u (C200c) | 0 | 0 | 0 | 0 | 0 |
| C200u → C400 | 1.634% | −8.08% | −2.29% | −0.99% | −0.25% |
| C200u → O563 | 2.010% (nearest state 2.008%) | **−9.92%** | **−2.80%** | **−1.55%** | **−0.33%** |
| C200u → S563 | 1.774% | −9.92% | −2.80% | −1.53% | −0.33% |

- **The opening is not only hidden sky.** O563's new disk light offsets 49.8% of the sky light it hides, and adds 30.0% to C200's disk light. Total light falls 9.75%.
- **C400** has its own taper and emission, so 81% of O563's threshold area is a ratio of areas, not of shared pixels.
- **Direct O563 → S563** (only the outer cover's shading differs; seven stored states):
  - **Over 10 codes:** 0.175% of the sphere over the film, and 1.57% at the opening.
  - **Over 3 codes:** 1.45% over the film.
  - **Where:** no pixel over 10 codes from 60 r_g inward.
- **The crop pair** uses C200c as its baseline.

**Native crops.** /04's preview PNGs stored only the high byte. Recomputed from the stored RGB16 crops, the original windows give the following shares over 10 codes for C200u → O563:

| State | Full 16-bit values | High byte only |
| --- | ---: | ---: |
| Opening | 32.62% | 30.80% |
| 150 r_g | 24.30% | 21.62% |
| Horizon | 0.53% | 0.52% |

- **Crop pair.** Its largest difference in these windows is 0, 0.03 and 0.12 codes (0, 922 and 309 differing pixels). The 8K full-frame hashes still all differ.
- **Window mapping.** The 2K → 8K scale is 3.75 on both axes, not 4. The old windows were placed at 4 × the 2K corner (for example 5016, 2140) and stay as examples. The corrected map of the 2K window of largest change is 600 × 450 at (4702.5, 2006.25), longitude 40.4–68.6°, latitude −4.0 to −25.1°. The others are in `corrections.json` with normalised and angular bounds.
- **Lossless copies.** The stored crops are in `corrections/native16/` as 16-bit PNG, with array hashes. No rerender was made.

**Interior.** The /04 wording ("negative photon energy, so no physical source can supply them") was wrong.
- **What E is.** E = 1 + √(2/R) cos α is the photon's conserved Killing energy, normalised to unit frequency at the observer. Inside the horizon the static Killing vector is spacelike, so E can be negative while every observer measures a positive frequency (−p·u > 0).
- **What follows.** A backward ray with E ≤ 0 cannot reach our disk or sky, both exterior sources on this side. Some positive-E rays cannot either. At R = 0.75 the zero-E boundary is **127.761°** from outward (an inward cap of 19.381%); the renderer's critical angle is **122.538°** (23.107%). At the last stored radius these are 127.772° and 122.545°. `sphere/interior.json` reproduces all six numbers.
- **Test rays** at R = 0.75:

  | Ray | E | What happens |
  | --- | ---: | --- |
  | 122° | positive | escapes |
  | 123° | 0.111 | turns at r = 2.46 and returns to the horizon |
  | 125° | 0.063 | turns at r = 2.10 and returns to the horizon |
  | 127° | 0.017 | turns at r = 2.007 and returns to the horizon |
  | 128° | negative | never reaches the exterior |

- **The dark region stays, for this source model.** It omits any emitter inside the horizon, the surface of a collapsing star, and anything in the eternal solution's other regions. No general statement about collapse geometries follows (Riazuelo 2015; Hamilton 2016; Grib & Pavlov 2022).
- **PHYSICS.md** is corrected accordingly.

## 2. Resume checkpoint (`c7dea5d`)

`cosmic_engine/offline.py`; tests in `tests/test_science05.py`. Stand-in renderers and encoders run in temporary folders. Seven new tests failed on the /04 engine; all pass now.

| Review case | Now | Test |
| --- | --- | --- |
| A supplied renderer with another configuration skipped 3 warm stream frames | `check_renderer` runs before any reuse or work on both paths. It compares the whole configuration (fields and digest) and refuses a mismatch, warm or cold. | `test_a_supplied_renderer_with_another_configuration_is_refused_warm_and_cold` |
| Supplied device A accepted with `require_renderer="device B"` | Refused on both paths, warm and cold. | `test_a_required_renderer_is_enforced_on_a_supplied_one` |
| No live renderer (warm stream check) | Reuse needs a recorded, non-empty renderer string that contains the requirement. Otherwise the run goes cold, where OfflineRenderer checks the device again. | `test_warm_policy_without_a_live_renderer` |
| `[]` sidecar, `"files": 123`, malformed per-output records | Treated as misses, never errors. | `test_malformed_records_are_misses` |
| An empty output whose recorded hash describes empty bytes | A record must have bytes > 0. Empty PNGs, stills and videos raise before their sidecar or segment record exists. | `test_a_record_of_empty_bytes_is_never_reused`, `test_empty_outputs_fail_before_their_metadata` |
| Whole-file `read_bytes()` for hashing | Hashing now reads 8 MiB blocks. | `test_hashing_is_incremental_and_exact` |
| A failure constructing encoder 2 left encoder 1 open | Construction now runs inside the guard: earlier encoders are aborted and an owned renderer is closed. A failing abort never replaces the primary exception. | `test_a_failed_second_encoder_aborts_the_first_and_closes_the_renderer`, `test_a_failing_abort_never_hides_the_primary_error` |
| A failed second close | The error is kept and encoder 2's partial output removed. A rerun recovers the same bytes. | `test_a_failed_second_close_keeps_its_error_and_a_rerun_recovers` |

- **Rollback is per file, not per generation.** The old segment record is deleted before new outputs are written. Each output is renamed into place when its own encoder closes.
- **What a mid-run failure can leave.** It can leave new outputs beside older ones. No record names that mix, so nothing is reused from it, but the earlier generation is not restored.
- **Protecting good outputs.** Studies keep one folder per identity so that a good generation is never in the way.
- **Unchanged.** Valid warm reuse and the /04 fresh-setup and recovery tests still pass.

## 3. The emitting surface

**Thickness.** `tools/science05_height_model.py` recomputes H(ρ) from `light02_scenario.vertical`. Scenario B is a one-zone α = 0.1 disk at 10⁹ M☉ and 0.03 L_Edd, with Page–Thorne flux per face, zero torque at 6 r_g, and the same root branch as /04. The result equals /04's table exactly (maximum difference 0). Quantities and coordinates:
- **ρ:** cylindrical, r sin θ.
- **z:** r cos θ.
- **Proper vertical distance:** r dθ = dz near the plane, to first order (g_θθ = r²), so H in r_g is both.
- **H:** the Gaussian pressure scale height, not a photosphere. It is 0.08 r_g at 10, 0.28 at 30 and 0.61 at 200. H/r ≤ 0.011.

**Where the model's own depths put a surface.** Assumed: an isothermal Gaussian atmosphere at the midplane temperature, constant electron scattering, and free-free absorption depth scaling as density squared.
- **Depth above height z:** τ_es(z) = τ_es0 erfc(z/√2H), and τ_ff(z) = τ_ff0 erfc(z/H).
- **Scattering photosphere (τ_es = 1):** **3.5–4.1 H** over 6–200 r_g (3.53 at 14, 3.65 at 30, 4.11 at 200). The Gaussian examples give 3.29 and 3.89 H for τ₀ = 10³ and 10⁴.
- **Thermalisation surface:** where √(3τ_ff(τ_ff + τ_es)) = 1 (Rybicki & Lightman §1.7). It lies at **1.6–3.0 H** (1.64 at 14, 1.93 at 30, 2.89 at 200).
- **Reading.** Photons are made thermal at about 2–3 H and last scatter at about 4 H.
- **The cases.** 4H is the plausible geometric surface of this model. 7H is the stress case: the Hirose, Krolik & Stone (2006) photosphere of a local gas-pressure-dominated patch, not this disk. Neither is a measurement.
- **Model caveat.** The one-zone model is radiation-pressure dominated (P_rad/P_gas up to 300 at 10–20 r_g) and formally thermally unstable.

**Family compared.**
- **Shape:** z = ±kH(ρ), 6 ≤ ρ ≤ 200 (C200; O563 at seven radii), k = 0, 1, 4, 7, with the /04 piecewise-linear table.
- **First stage, sharp support:** the first opaque contact counts. A ray entering through the outer rim is absorbed and emits nothing. H(6) = 0, so there is no inner wall.
- **Second stage, the accepted point-ray taper:** opacity smoothstep((outer − ρ)/1.8) at each entry radius, composited over up to three entries. A rim entry has opacity 0, so it is never a lamp, and partially transmitted rays continue to their next entry or the sky.
- **Taper effect.** It changes the film's visible light by less than 0.01 points (`taper_visY` in `film.json`).

## 4. The reference solver

`tools/science05_surface.py`, float64, CPU, independent of the shader.

- **Rays.** A backward ray leaves the falling observer (E_obs = 1) along d. It lies in the plane of the outward radial and d, with u'' = 3u² − u, u(0) = 1/R and u'(0) = −(cos α + √(2/R))/(R sin α).
  - **Conserved quantities:** E = 1 + √(2/R) cos α, and b = L/E from u'(0).
  - **Height above the plane:** z/r = cos φ n·e₁ + sin φ n·e₂, with the renderer's disk normal.
  - **Integration:** RK4 in φ (step π/512).
- **Events.**
  - **Slab entries:** a continuous signed function s = max(|z| − kH(ρ), 6 − ρ, ρ − outer) crossing from + to −. Each bracket is bisected 48 times with RK4 sub-steps from the bracket's start, never by interpolation.
  - **Jumps:** a step that crosses the plane with both ends outside the slab is caught at its plane crossing (the slab always contains that point when 6 ≤ ρ ≤ outer).
  - **Grazes:** steps that come within 1.2 h r of a surface are probed at three interior points.
  - **Plane:** hit where z changes sign at 6 ≤ ρ ≤ outer.
  - **Records:** up to three entries per surface, with the side and kind (face, outer rim, inner rim), and an image label: the plane crossing the entry belongs to, counted from 1.
  - **Termination:** escape; the horizon reached moving inward (also for interior observers, whose rays leave outward first); E ≤ 0; or 12π (never reached at any sampled ray).
- **At a hit.** The forward photon has p^r = L u′, and p_θ, p_φ from the covariant tangential momentum −L t(φ). Emitter, normal and the derived quantities:
  - **Emitter:** u = u^t(1, 0, 0, Ω) with Ω = ρ^(−3/2) and u^t = (1 − 2/r − ρ²Ω²)^(−1/2).
  - **Normal:** the outward unit normal is the metric-normalised gradient of ±z − kH(ρ). It is already orthogonal to u (no t or φ parts).
  - **Frequency and emission angle:** g = 1/(u^t(E − ΩL_z)), and μ = (p·n)/(−p·u) = g(p·n).
  - **Delay:** the emitter-to-observer Painlevé–Gullstrand delay is integrated along the ray as dT/dφ = (E² + 2u L² u²)/((E − √(2u) L u′) L u²). This is regular at the horizon, as in JOURNEY-01/02.
- **Checks.**
  - **Observer frequency:** −p·u_obs = 1 to 2 × 10⁻¹⁶ outside the horizon and 10⁻⁹ inside.
  - **Plane against the shader:** g and μ equal the shader's to 8 × 10⁻¹⁶ (relative).
  - **Raised faces:** μ lies in (0, 1] on every face hit at every radius, so the normal always faces the photon. No sample was invalid or clamped.
  - **Emitter:** 1 − 2/r − ρ²Ω² ≥ 0.50, so every emitter is timelike.
- **Independent checks** (`tools/science05_checks.py` → `checks.json`), against JOURNEY-01/02's tracer (`journey02_retarded.trace`, a different parameterisation: affine parameter, its own step rule, Newton-refined crossings) on 6,000 random rays per radius:
  - **Radii:** agree to 2 × 10⁻¹¹–1.5 × 10⁻⁹ (relative) at 150–3 r_g, and to 10⁻⁶ at 1.25 r_g.
  - **Delays:** agree to 4 × 10⁻⁶ (relative) outside the horizon.
  - **Inside the horizon (1.25 r_g):** the delay at the production step is off by up to 0.32 M (0.2%). At a quarter of the step it agrees with the other tracer to 0.006 M. Same-ray raised-minus-thin differences largely cancel this. Absolute delays inside the horizon are quoted to ±0.3 M.
  - **The analytic plane:** crossings fall at φ_k = atan2(n·e₁, −n·e₂) + (k − 1)π to 9 × 10⁻¹⁶.
- **Convergence** (`sphere/converge.json`, five radii) varies the grid (384, 512, 1024), the step (π/256, π/512, π/1024) and the quadrature. For the 4H relative change, against the survey (512, π/512):

  | Radius | Limb-law light | Visible light | Added cover |
  | --- | --- | --- | --- |
  | 30 r_g | within 0.014 points | within 0.003 | within 0.012 points |
  | 5 r_g (uniform grid) | within 0.37 points | within 0.06 | within 0.01 |
  | 3, 2 and last frame (escape-cone grid) | within 0.004 points | within 0.06 | within 0.03 |

  - **What a coarse step misses.** At π/256 the added cover moves by up to 0.07 points as grazes are missed; the light barely moves.
  - **Uniform grids near the end.** At the last frame they swing: the 4H limb result is +20.4% at 768 and +15.1% at 1536, against +16.46% on the focused grid. This is the review's 4.2-point sensitivity, reproduced. Uniform polar sampling misses light concentrated against the escape boundary.
  - **Numerical error against sensitivity.** Numerical error is about 0.4 points at most (5 r_g, limb). The height sensitivity (1 → 7 H) is 25–40 points.

## 5. Transfer, built up in stages

`tools/science05_sphere.py survey 512` covers 22 radii from 300 r_g to the last stored frame (0.7503634 r_g; 0.75 is a diagnostic). The grid is 512 × 512: uniform in α for R > 3, and α = α_c(1 − x³) inside the escape cone for R ≤ 3 (a captured ray never comes back out to r ≥ 6 there). The whole sphere is the denominator. The stages:
- **Proxy:** F(ρ), the unshifted ring-mean Page–Thorne flux, as /04's steady light.
- **Isotropic bolometric:** g⁴F.
- **Limb:** g⁴F(1 + 2.06μ)/2.373.
- **Visible band:** I_ν,obs = g³I_ν,em(ν/g), so a blackbody at T is seen as one at gT. Here T = 29,225 K (F/F_max)^(1/4), the scenario B profile. It is integrated against the CIE 1931 2° table (`cosmic_engine.spectral`) and multiplied by the limb law. CIE Y is the visible measure, and linear sRGB/D65 follows from XYZ.

**C200, raised against the plane (sphere means, relative change):**

| r_g | Added cover (4H, points) | Moved > 20% (4H) | Proxy 4H | Isotropic 4H | Limb 4H | **Visible 4H** | Visible 1H | Visible 7H |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 300 | 0.13 | 0 | −1.22% | −1.09% | −1.05% | **−1.29%** | −0.36% | −2.20% |
| 150 | 0.61 | 0.001% | −0.76% | −0.70% | −0.90% | **0.00%** | −0.02% | +0.02% |
| 60 | 0.63 | 0.002% | +0.34% | +0.16% | −0.61% | **+1.22%** | +0.30% | +2.15% |
| 30 | 0.61 | 0.008% | +2.87% | +2.12% | +0.94% | **+2.45%** | +0.60% | +4.35% |
| 14 | 0.59 | 4.50% | +7.20% | +5.27% | +4.53% | **+4.21%** | +1.04% | +7.48% |
| 8 | 0.61 | 6.89% | +8.49% | +5.61% | +7.22% | **+5.97%** | +1.47% | +10.6% |
| 5 | 0.61 | 6.92% | +10.85% | +8.14% | +12.57% | **+9.87%** | +2.40% | +17.7% |
| 3 | 0.65 | 5.60% | +19.82% | +10.17% | +14.88% | **+14.49%** | +3.46% | +26.5% |
| 2 (horizon) | 0.82 | 4.33% | +30.46% | +10.67% | +15.36% | **+16.57%** | +3.92% | +30.8% |
| 1.25 | 1.09 | 3.02% | +48.26% | +11.10% | +15.91% | **+18.50%** | +4.28% | +36.4% |
| Last stored | 1.63 | 1.93% | +92.25% | +11.54% | +16.46% | **+21.52%** | +4.65% | +45.5% |

- **Against the review's table.** The proxy, isotropic and limb columns reproduce it: 0.01 points at 30, 14, 3 and 2 r_g; 0.2 at 5 r_g, where the review noted a 0.28-point spread of its own grids. The visible band is the new column.
- **The visible band behaves differently from both.** A hot surface sits in the Rayleigh–Jeans part of the visible band, so its visible light grows roughly like g^1.1 rather than g⁴ (LIGHT-01/01). Two things follow:
  - from 150 to 30 r_g the visible gain exceeds the limb-weighted bolometric gain;
  - from the horizon inward it exceeds it again and keeps growing to the end, while the bolometric gain flattens near +16%.
- **Film means**, from `film.json`. "Held below 3" is /04's method, which holds the 3 r_g value for the last 3,976 frames:

  | Stage | Mean of fractions 1H / 4H / 7H | Ratio of integrals 1H / 4H / 7H | Held below 3, 4H |
  | --- | --- | --- | ---: |
  | Proxy | 2.31 / **9.69** / 18.6% | 2.54 / 10.5 / 19.2% | 6.95% |
  | Limb (bolometric) | 1.34 / **5.53** / 9.92% | 2.61 / 10.7 / 19.2% | 5.44% |
  | Visible Y | 1.37 / **5.76** / 10.7% | 1.44 / **5.92** / 10.7% | 5.39% |

  - **Ratios of integrals** weight the bright late frames, so bolometric light doubles under that estimator; visible light hardly changes.
  - **Agreement with the review.** The proxy and limb means match its 23-state +9.68% and +5.52%.
- **The surface's area.** Fixed flux per local area (the reference) against annular power preserved (flux × 1/√(1 + (kH′)²) per face): −0.20 points of the 4H film mean (limb). Projected area is never counted twice: the solid-angle quadrature carries it.
- **The rotation off the plane.** Ω = r^(−3/2) instead of ρ^(−3/2) changes the 4H result by at most 0.0003 (limb) and 0.0002 (visible) at any radius (`velocity-384.json`). The surface lies within about 1° of the plane, so this assumption does not matter here.
- **Delay.** The raised surface is nearer the observer. The light-weighted delay change is −0.65 to −2.7 M (−1.6 M at 30 r_g, −0.9 M at 14, −2.2 M at the last frame), against /02's thin-disk delays of 32–36 M at 6–18 r_g.
  - **What the steady images cannot show.** In the textured film this would turn the material by about ΩΔT ≈ 0.06 rad at 6 r_g. The steady source is invariant to it, so these images cannot show it.
  - **Not tested.** No raised production delay model exists, so the plane-trained compact delay fit is untested on a raised surface.

## 6. What survives on screen

**Like-for-like base.** `tools/science05_layers.py STEADY` is the I8-DEV preset with `disk_flux_power = 0`: each ring emits its Page–Thorne flux untextured, through the full production path.
- **Everything else kept:** cropped D3, 2 × 2 offsets, 4/8/16 + 32 times, exposure B, sky gain 0.5, the I6 display with srgb-bt709, 10-bit output.
- **Steady:** a stationary, axisymmetric source, so the emission-time question does not arise.
- **States:** 24 at 2048 × 1024 on the RTX 3050 (GL_RENDERER checked): the timeline's states plus frames 19,812/19,813 and 19,872/19,873 around the 4 → 8 → 16 sample switches.
- **Agreement with the reference thin disk.** On fully covered pixels away from edges, the GPU disk equals the point-ray reference times one constant K = 3.066 × 10⁻⁹ at every state (`present/calibration-by-region.json`).
  - **Light-weighted disagreement:** at most 0.55% of the disk light at any state (5 r_g); 0.02% or less from 300 to 14 r_g.
  - **Beyond 6.5 r_g:** the per-pixel ratio's 1st–99th percentiles are within ±0.04% from 300 to 30 r_g, and within −1.4% to +0.7% from 8 r_g to the end.
  - **The inner edge (6–6.5 r_g):** the GPU is a median 2–5% darker there. Its edge coverage ramp and its tabulated profile meet a flux that falls to zero, which the point reference evaluates exactly. This band holds at most 5.4% of the disk light (5 r_g).
  - **Effect on the comparison:** none. The candidate inherits the base unchanged and adds only reference differences.
  - **Chromaticity:** within 4 × 10⁻⁴.
- **Presentation path.** The base's own GPU frame and its copy through `cinema.PostProcessor` (look I6, exposure B at the frame's radius) differ by at most 0.12 codes.

**Candidate.** `tools/science05_present.py` builds the candidate on the same pixels, with the same filter, shutter and display:

  candidate = base + K(D_k − D₀) − sky·(C_k − C₀)

- **D:** the reference's visible disk light.
- **C:** its tapered cover.
- **sky:** the base's own sky layer.

| C200, raised vs thin, on screen | 1H film | 4H film | 7H film |
| --- | ---: | ---: | ---: |
| Sphere over 3 codes | 3.50% | 13.1% | 18.5% |
| Sphere over 10 codes | 0.40% | **4.59%** | 8.25% |
| Mean dL* | 0.14 | 0.57 | 1.03 |
| Mean dE76 | 0.15 | 0.61 | 1.10 |
| Uniform scale alone, over 10 codes | 0 | 0.35% | 3.23% |
| Geometric remainder, over 10 codes | 0.31% | **3.82%** | 8.02% |
| Disk light, visible (screen) | +1.38% | +5.80% | +10.7% |

- **Per state** (`present/present.json`). Over 10 codes, 4H peaks at 10.9% at 14 r_g and 11.5% at 8 r_g. By face:
  - **14 r_g:** left 25.6%, forward 11.7%, rear 11.3%, right 11.8%.
  - **Last frame:** nadir 9.9%, left 6.5%.
- **What the effect is.** Changes in light on the same image dominate: the first radius, g and μ shift together. At 5 r_g they are +9.7% of the disk light against +0.17% from newly covered rays. The newly covered rays grow near the end (+8.5% of disk light at the last frame for 4H, +26% for 7H). Hidden sky is small: at most 1.0% of total light (4H, last frame).
  - **No pixel changes image or face** when it hits a face both thin and raised. A rim entry replacing a face hit, absorbed and dark, occurs on 0.10–0.16% of the sphere (the survey's `image_or_face_changed`, which counts rims).
  - **The images move.** The direct (top) image's light-weighted direction shifts by 0.56° at 30 r_g.
  - **In short:** a displacement with new illumination, plus a silhouette change against the sky. It is not mainly occultation or a spectral change.
- **Exposure cannot absorb it.** Scaling the base disk uniformly to the same light puts no pixel over 10 codes until 3 r_g. Against the candidate, that uniform scale leaves the geometric remainder in the tables.
- **Images** (`present/views/`, lossless PNG, 768 px rectilinear at recorded yaw, pitch and fov). For each state there are matched base, 1H, 4H and 7H panels and |difference| × 10, plus 4H maps of radius ratio, g ratio, μ, delay change and linear difference.
  - **At 14 r_g, forward:** the 4H and 7H disks rise against the stars, the near disk brightens, and the inner image beside the shadow widens. The difference image shows the moved silhouette as a line over a broad, smooth brightening.
  - **In the bundle:** six states × three directions.
- **Sampling bridge.** Over-10-code shares for 4H:

  | State | 2K point rays | 1K point rays | 1K 2×2 sub-pixel |
  | --- | ---: | ---: | ---: |
  | 14 r_g | 10.87% | 10.86% | 10.84% |
  | Last frame | 3.63% | 3.63% | 3.75% |

  The geometric remainder moves by ≤ 0.1 points. Point sampling of the surfaces does not drive the result.
- **Seams, poles and time.**
  - **Seam:** the seam ratio of the difference is ≤ 1 at every state; the base's own seam ratios (0.04–1.29) are unchanged by height.
  - **Poles:** the bottom-row spread of about 8 codes at 3 r_g and the last frame is in the base and identical in the candidate (noted for I10 in /04).
  - **Around the sample-count switches:** the 4H − thin difference changes from frame to frame by 0.018 codes on average, with 0.02% of the sphere over 3 codes. Single edge pixels reach up to 146 codes; these are point-sampled edges moving one pixel. The over-10 share is the same on both sides of each switch: 9.11/9.11% and 9.05/9.05%.

## 7. Height and extent together

O563 was surveyed at seven radii with the same surfaces:

| r_g | Added 4H cover, C200 / O563 (points) | Visible 4H change, C200 / O563 | Moved > 20%, 4H, C200 / O563 | Moved > 20%, 7H, C200 / O563 |
| ---: | --- | --- | --- | --- |
| 300 | 0.13 / 0.45 | −1.29% / −0.71% | 0 / 0 | 0 / 0 |
| 60 | 0.63 / 0.42 | +1.22% / +1.22% | 0.002% / 0.003% | 0 / 1.64% |
| 30 | 0.61 / 0.42 | +2.45% / +2.45% | 0.008% / 1.31% | 4.81% / 6.83% |
| 14 | 0.59 / 0.41 | +4.21% / +4.21% | 4.50% / 5.46% | 10.8% / 11.7% |
| 3 | 0.65 / 0.48 | +14.49% / +14.47% | 5.60% / 5.83% | 7.05% / 7.28% |
| Last | 1.63 / 1.60 | +21.52% / +21.42% | 1.93% / 1.97% | 2.16% / 2.20% |

- **Light separates.** The visible-light change from height is the same for either extent within 0.1 points from 150 r_g inward.
- **Geometry does not.** O563 already covers what C200's slab would add, and its slab moves the first radius over more of the sphere at 30 r_g. The two choices can be made separately for brightness, but not for the silhouette.

## 8. Decision and recommendation

- **The plane does not hold within a stated error at the level of the image.** The raised surface's on-screen change is larger than the outer disk's (4.6% against 2.0% of the sphere over 10 codes for a 4H photosphere). It is concentrated where the film spends its middle and end. Most of it is geometry that exposure cannot absorb.
- **But the size is set by k, and k is the dominant uncertainty.**
  - **The film's numbers scale almost linearly with k:** 0.4%, 4.6% and 8.2% over 10 codes for 1, 4 and 7 H.
  - **This model alone can only bracket k.** It places the thermalisation surface at 1.6–3.0 H and the last scattering at 3.5–4.1 H. Its assumptions (isothermal Gaussian atmosphere, one-zone, radiation-pressure dominated) are weakest exactly where it matters.
  - **Numerical error is small by comparison:** ≤ 0.4 points.
  - **So are the other model choices:** rotation off the plane below 0.03 points; local against annular flux 0.2 points; taper below 0.01 points.
- **Recommended next (I9): resolve the emitting surface first.** In the float64 reference, model a scattering-dominated atmosphere on this disk's own vertical structure:
  - where photons last scatter (the apparent surface);
  - the emergent angular law (Chandrasekhar's scattering atmosphere rather than the fixed 1 + 2.06μ);
  - its colour correction;
  - the result to be a k(ρ) and an emission law, compared against these brackets.
- **After that.**
  - **If k ≳ 2,** pursue an opt-in production surface (a slab intersection in the shader, with the delay fit revalidated on the raised surface).
  - **If k ≲ 1,** keep the plane.
- **Until then: keep the plane, and disclose.** For a 4H photosphere the plane under-reports the visible disk light by about 6% over the film, and by 15–18% from the horizon to the end (1/1.17 to 1/1.215). It places the near-hole silhouette about 0.5° low. These are point-ray, steady-source estimates.
- **No preset or production change.** C200 with the crop stays the working composition. The working combination (`65a8995d90f64873` at 8K) is unchanged.

## 9. Tests and regression

Every reported number was regenerated at `68cc29d` by `studies-final.log` (the studies run on committed sources, in order):
- corrections, height model, checks, samples and interior;
- the 20 2K reference states and the sampling bridge;
- survey, convergence and velocity;
- presentation, seams and film.

The steady GPU layers come from `tools/science05_layers.py`, unchanged since they were made. A first pass made before the image-label fix and the decomposition is kept in `superseded-before-68cc29d/`.
- **The image-label fix.** Slab entries had carried "crossings completed" instead of the crossing they belong to, so "same image" never matched. Light and cover were unaffected.

Regression on the final sources (`regression/run.log`, started at `68cc29d` with nothing uncommitted):

| Check | Result |
| --- | --- |
| CPU suite | 278 passed, 84 skipped, exit 0. Includes `tests/test_science05.py`: 10 resume cases, and 3 reference cases (conventions on a few rays, interior boundaries, the thickness table). |
| Process-isolated GL | 362 passed, every file exit 0, no native crashes |
| Conventional one-process GL | Not run: 14.96 GiB of commit headroom, and the suite added 16.7 GiB in SCIENCE-01/02. Every one of its tests ran in the isolated suite. |
| Freezes | All eleven exact: science04, science03, science02, science01, journey04, journey03, journey02, journey01, temporal03, temporal02, temporal01 |
| Sources | Unchanged during the run (HEAD `68cc29d` before and after) |

- **The isolated count.** It comes from each file's pytest progress line (`regression/isolated-counts.txt`): the run passed `-q` a second time, which hides pytest's summary line.
- **Added after the regression began:** `tools/science05_calibration.py`. It is CPU-only and reads stored layers. It replaced an inline calculation of `present/calibration-by-region.json`, and gives the same values to that calculation's rounding.

## 10. Limits

- **Steady and untextured.** Texture and motion were deliberately kept out. The candidate keeps the base's texture-free rings, so the textured film's shimmer and its emission-time shifts on a raised surface are untested.
- **Point rays for the surfaces.** The surfaces are point rays (bridged to 2 × 2 above), instantaneous per state. The base keeps the renderer's shutter, and the difference is added without it.
- **What the sampling cannot resolve.** Sub-pixel orders ≥ 3, grazing rims at 2K, and the glare spill of a raised surface beyond what the display pass gives both sides.
- **Linear-light figures** exclude glare; display figures include it, identically on both sides.
- **Delay accuracy.** Delays inside the horizon are ±0.3 M absolute (section 4).
- **The 1 + 2.06μ limb law** is the project's electron-scattering approximation, applied at the raised face's μ.
- **The thickness model** is the one-zone scenario B disk. Real radiation-dominated disks in simulations are puffier and time-variable.
- **Not done:** no headset viewing and no native 8K renders this iteration.
- **The reference's scope:** CPU and float64, and independent of the shader except in sharing its conventions (normal, roll, display).

## 11. Restore and still open

- **Restore.** Nothing to restore in production: no default, preset, shader or master changed.
- **Reverting the resume checkpoint.** `git revert c7dea5d` restores the /04 resume code. The /05 study tools (`68cc29d`) are additive.
- **Still open (I9):**
  - the emitting surface (section 8);
  - the first image's age;
  - broader thermal and spectral assumptions;
  - morphology;
  - absolute brightness;
  - sky gain;
  - interior interpretation beyond this source model.
- **Later:** I10 (convergence) and I11 (headset and delivery).
