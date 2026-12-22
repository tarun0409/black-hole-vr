# SCIENCE-01/15 · Can Compton scattering balance the disk atmosphere?

Analysis only. Production, presets, shaders, defaults, the C200 plane P, combination `65a8995d90f64873`, master and Phase 6 are unchanged. The prescribed source stays labelled as such, and E stays the geometric film reference. Nothing is pushed or published. Branch `science-01-iteration-15` from the completed /14 tip `911b463`. Brief: verbatim in requirements.md. /14 review clarifications: [SCIENCE-01-14-clarifications.md](SCIENCE-01-14-clarifications.md).

## Decision

**Yes. With Compton exchange, the original uniform heating gives a finite, converged atmosphere on every column and radius solved. The heating profile still matters for skin70, but only where it changes the layers that emit the light.**

| Question | Answer | Evidence |
| --- | --- | --- |
| Does uniform heating converge? | Yes, for all five structures at 14.149 r_g, and at 39 radii for the three film structures. Emergent flux within 7.1e−6 of F0 and local balance within 2.1e−8 F0 where T_eff ≥ 10⁴ K. Without exchange it fails, as in /14. | §3, §4 |
| Is the state unique? | The same state is reached from the /12 temperature, an isothermal start, a 5 × 10⁵ K start and continuation from the ramp control (within 6e−9 for uniform heating). | §3 |
| Where is the approximation valid? | Supported domain: 6.124–72.68 r_g (T_eff ≥ 10⁴ K). There θ_e ≤ 6.1e−4. The nonrelativistic limit fails only inside 6.003 r_g under uniform heating (θ_e up to 0.64), in gas already excluded as too cool. | §4 |
| Is it in force balance? | Not at the top. At τ_es < 0.01 uniform heating leaves up to 2.4 times local gravity unbalanced in the skin columns. In the layers that emit (τ_es > 0.1) the residual is ≤ 3% of gravity. | §4 |
| Does Compton exchange close the /14 gap between heating controls? | **No.** skin70 at g = 7: ρ/ramp was 1.77 and is now 1.74. My /14 expectation was wrong. | §5 |
| Does heating still matter for the film? | skinmu and none-C1: little (≤ 9% in light, ≤ 0.08 points in E/P). skin70: uniform and ρ agree within 3% in light; the ramp is 30% dimmer at the last frame. | §5, §6 |
| What does Compton exchange change in the picture? | Little: ≤ 3 colour codes against /14 for the same heating law. Its importance is that uniform heating no longer needs an arbitrary control. | §8 |
| E against V | Two errors in my V integration are repaired. Uniform heating, last frame: V/E − 1 = +0.83% (skin70), +7.91% (skinmu), +0.21% (none-C1), against +1.06%, +9.00% and +0.13% for the prescribed source. | §7 |
| Uncalibrated | The true heating profile, bound-free and line opacity, non-LTE, density consistent with the new temperature, and the cool annuli. | §12 |

**Recommendation.** Keep the prescribed source in the film, labelled. If a physical comparison source is wanted, use the uniform-heating Compton source: it is the first one here that closes the energy budget without an arbitrary choice. Do not treat it as calibrated. **Next I9 decision:** add bound-free opacity to the same solver, or close the physical-source question (§9).

**Checks.** On `fe45bd1`: CPU 387 passed, 84 skipped; process-isolated GL 471 passed in 55 files, no native crashes; all eleven freezes exact. Conventional one-process GL not run (13.3 GiB of commit headroom against about 16.7 needed). Review bundle: `renders/refinements/SCIENCE-01/15/independent-review.zip`.

## 1. The /14 review and the repaired V comparison

Full text in [SCIENCE-01-14-clarifications.md](SCIENCE-01-14-clarifications.md). Every audit figure in the review reproduces (0.000647 F0; 82 of 312 entries, 10 with T_eff ≥ 10⁴ K; 0.008246 F0 at 6.05 r_g; 0.524%).

**The V discrepancy had two causes, both in my code:**
- **Path step.** 16,384 equal steps per crossing were too coarse in dense columns. The prescribed re-integration came out up to 65% too bright on single rays and 1.6% in the none-C1 total. The cached tracer was right.
- **Table reading.** V interpolated the solved source between radii at equal column fraction, which read it 0.36–0.88% too dim. E does not suffer from this.
- **After both repairs**, the prescribed source passed through the whole chain returns its exact answer within 0.010% in total and 0.033% on the worst ray.
- **The published /14 V/E values were too low by 0.4–0.8 points.** Last frame, ρ control: none-C1 −0.18% → +0.32%, skin70 +0.46% → +0.89%, skinmu +7.56% → +8.07%.

The sampler itself is unbiased (≤ 0.0009% on populations with known totals), and the rays it could not draw hold ≤ 4 × 10⁻⁶ of the light.

## 2. The exchange on the old field, and the surface screen

**Exchange on the coherent /14 field, ρ control, 14.149 r_g** (`oldfield/`; positive C cools the gas):

| Structure | ∫C dm / F0 (review) | ∫\|C\| dm / F0 (review) | Gross cooling / F0 | **After coupling: ∫C, ∫\|C\|** |
| --- | --- | --- | ---: | --- |
| none-C1 | −0.06741 (−0.06740) | 1.33638 (1.33633) | 528.2 | −0.005, 0.228 |
| f70-C1 | +0.27865 (+0.27869) | 3.62302 (3.62296) | 527.7 | +0.030, 0.333 |
| skin70-C0.1 | +0.20746 (+0.20746) | 0.25098 (0.25098) | 3.11 | +0.065, 0.107 |
| skinmu-C0.1 | +0.20638 (+0.20638) | 0.25204 (0.25204) | 3.11 | +0.064, 0.108 |
| f70-C0.04 | +0.21132 (+0.21132) | 0.21159 (0.21159) | 0.55 | +0.124, 0.125 |

- **The old-field values overstated the effect.** Once the field responds, the exchange falls 1.7–11 times.
- Gross cooling and heating nearly cancel in the C = 1 columns, so neither alone predicts a luminosity change.

**Tenuous limit at the inner edge**, k(T − T_C)/m_e c² for Compton cooling alone (skin70, ρ field; the ramp field agrees within 0.3%): 1.075, 0.299, 0.114, 0.024 and 0.0045 at 6.0002, 6.0005, 6.001, 6.003 and 6.01 r_g, matching the review. The coupled solutions reach θ_e = 0.64, 0.26, 0.11 and 0.024 at the first four. The field responds, but the warning stands: the innermost 0.003 r_g is outside this theory.

## 3. The coupled problem

**Equations** (`tools/science15_compton.py`; y = hν/kT_eff, θ_* = kT_eff/m_e c², t = T/T_eff, n = c²J/2hν³):
- **Exchange per scattering:** K[n] = y⁻² ∂_y{ y⁴ [θ_* t ∂_y n + θ_* n(1 + n)] }: diffusion, recoil and stimulated scattering.
- **Transfer:** μ dI/dm = (κ_a + κ_es)I − κ_a B − κ_es J − λκ_es(2hν³/c²)K, with m downward. The angular scattering term appears once.
- **Gas:** q = 4π∫κ_a(B − J)dν + C, C = +λ4π∫κ_es(2hν³/c²)K dν. The same discrete sum cools the gas and heats the radiation.
- Everything else is as in /14: F0, density, height, composition, free-free opacity, vacuum surface, symmetric midplane.

**Discretisation.**
- One logarithmic frequency grid per annulus (step 0.08), at every depth.
- The flux between frequency cells is P = θ_* y⁴[n₊(1 + n) + b(n₊ − n)] with b = 1/(e^{Δy/t} − 1). It vanishes identically for any Planck or Bose–Einstein spectrum at the gas temperature. Photon number telescopes, and energy balances to rounding.
- Finite volumes in mass, with Feautrier transfer on 8 angles, so the surface flux equals the total heating at convergence.

**Solution.** Newton's method on J at every depth and frequency and T at every depth, together, with Eddington factors refreshed from the angle-resolved field. Limits on step size act far from the solution only. A state is accepted only after full, unlimited steps with no negative photon number. There is no temperature cap, spectral rescaling or cooling-only patch.

**Closed-box and operator tests** (`tests/test_science15.py`):

| Test | Result |
| --- | --- |
| Photon number, arbitrary spectrum | conserved to < 1e−12 of the gross exchange; ≤ 2e−16 in the atmospheres |
| Planck and Bose–Einstein equilibrium | exchange < 1e−10, also on a grid five times coarser |
| Dilute narrow lines at hν below and above 4kT | drift 4θ_e − hν/m_e c² per scattering within 0.2%, right sign on both sides |
| Relaxation in a closed box over 10⁸ scatterings | photons conserved to 1e−9, positive, ends in a Bose–Einstein state |
| Energy against the analytic moment | second order in the frequency step; ≤ 0.0045 F0 in the benchmark atmospheres, out of up to 531 F0 gross |

**Coupling strength λ** (`lambda/`):
- **λ = 0** reproduces both /14 controls: T within 1.0% over τ_es 0.01–300 and F_ν within 0.34%. Uniform heating fails: it needs 1.6 × 10²¹ K at the top of skin70 and never converges.
- **λ > 0:** uniform heating converges at 0.01, 0.03, 0.1, 0.3 and 1. The top temperature follows 1/λ (λT = 3.55–3.61 × 10⁶ K). That is how the free-free divergence arises.
- **Continuation** from the ramp to uniform heating in five steps ends on the directly solved state (|Δln T| ≤ 6e−9).

**Accuracy at the benchmark, all 15 states** (targets in brackets):

| Quantity | Worst value |
| --- | ---: |
| Emergent flux by independent formal integral, against F0 (1e−3) | 3.4e−6 |
| Flux error at any depth (3e−3 F0) | 2.9e−6 |
| ∫\|q − cooling\| dm (1e−3 F0) | 2.1e−12 |
| Largest layer residual relative to its own q, including q → 0 layers | 3.4e−6 |
| J from the independent /13 solver with the same emissivity | 4.8e−6 |
| Failed mass; negative photon numbers | 0; 0 |

**Refinement** (`refine/`; eight state-and-law pairs):

| Change | Band ratio at g = 1, 4.4, 7 | T over τ_es 0.01–300 |
| --- | ---: | ---: |
| Depth × 2 | ≤ 0.02% | ≤ 2.4e−4 |
| Frequency × 2 | ≤ 0.12% | ≤ 7.6e−3 |
| 16 angles | ≤ 0.01% | ≤ 7.3e−4 |
| Low tail ÷ 10, high tail × 3, top cut at τ_es = 1e−8 | ≤ 0.01% | ≤ 3.9e−4 |
| Isothermal or 5 × 10⁵ K start | ≤ 0.01% | ≤ 4.6e−8 |

- The hot surface and the cool interior converge separately. In the thinnest layers (τ_es < 0.01), which emit almost none of the light, the largest change is 2.2% (ramp, frequency × 2).
- In q → 0 layers the last Newton step stalls at a rounding floor of 1e−8 to 3e−7. I set the acceptance limit at 1e−6 for that reason.

**Reference methods.** Hubeny et al. (2001) use the same angle-averaged, Kompaneets-type source with stimulated scattering, for kT ≪ m_e c². They also reduce the scattering opacity by 1 − 2hν/m_e c², which I omit, and solve hydrostatic equilibrium, which I do not. Acharya et al. (2021) find the Kompaneets form inaccurate for relativistic electrons, for photons far above kT and for very narrow lines. I read the abstracts and the method sections; not every later section.

## 4. Where the solution can be used

**Temperatures, skin70-C0.1 at 14.149 r_g** (T_C is the Compton temperature; C/q the share of the supplied heat removed by Compton cooling, negative when it heats):

| τ_es | T_C | Uniform: T, C/q | ρ: T, C/q | ramp: T, C/q |
| ---: | ---: | --- | --- | --- |
| 1e−4 | 5.9e4 | 3.5e6, +97% | 9.7e4, +69% | 4.8e4, −73× |
| 0.01 | 5.9e4 | 6.9e5, +18% | 2.2e5, +9% | 1.0e4, −3.1× |
| 0.1 | 5.9e4 | 4.0e4, −1% | 3.3e4, −1% | 1.1e4, −37% |
| 1 | 5.9e4 | 3.4e4, −2% | 3.2e4, −2% | 2.3e4, −7% |
| 3 | 5.9e4 | 6.4e4, +1% | 5.6e4, −1% | 6.4e4, +1% |
| 10 | 6.1e4 | 4.9e4, −6% | 4.8e4, −7% | 4.9e4, −6% |
| 30 | 6.4e4 | 5.6e4, −11% | 5.6e4, −11% | 5.6e4, −11% |
| 100 | 7.4e4 | 7.5e4, +5% | 7.5e4, +5% | 7.5e4, +5% |

- **In skin70, Compton exchange controls the thin top and little else.** At τ_es ≥ 0.1 it carries at most 11% of the heat under uniform or ρ heating. Under the ramp it is the main heater of the top, where the supplied heat is almost nil.
- **skinmu's detached layer is different.** Under uniform heating it stays hot down to τ_es ≈ 1: 6.2e5 K at 0.1, 1.0e6 K at 0.3 and 2.3e5 K at 1, with 20%, 45% and 14% of the heat removed by Compton cooling. At τ_es = 3 all three laws give 2.9e4 K.
- **Inversions.** Uniform heating makes a hot skin over a cool photosphere. In the skin columns a second warm layer follows where the density is lower. The five benchmark columns have one to three inversions.

**Radial coverage.** 39 radii for skin70, skinmu and none-C1, and six (8, 10, 14.149, 20, 30, 40 r_g) for f70-C1 and f70-C0.04, three heating laws each: all 387 states are accepted. Worst emergent-flux error 1.1e−4, at 6.0002 r_g; 7.1e−6 where T_eff ≥ 10⁴ K.

**Validity.**

| Condition | Result |
| --- | --- |
| θ_e ≪ 1 | ≤ 6.1e−4 in the supported domain. Above 0.01 only at r ≤ 6.003 r_g (≤ 6.0005 for none-C1), uniform heating |
| Ionised gas | T_eff ≥ 10⁴ K for 6.124–72.68 r_g. Under the ramp, gas above τ_es 0.06 (none-C1) and 0.09 (f70-C1) still falls below 10⁴ K at the benchmark; the skin columns stay just above it |
| Converged for all three laws | every table radius |

**Force residual** at fixed density, relative to local gravity (maximum in range):

| τ_es | skin70: uniform / ρ / ramp | skinmu | none-C1 | f70-C0.04 |
| --- | --- | --- | --- | --- |
| 1e−6–1e−4 | 2.44 / 0.06 / 0.03 | 2.19 / 0.04 / 0.02 | 1.97 / 0.50 / 0.18 | 6.23 / 0.06 / 0.02 |
| 1e−4–1e−3 | 1.80 / 0.14 / 0.008 | 1.50 / 0.09 / 0.008 | 1.05 / 0.50 / 0.07 | 4.76 / 0.19 / 0.005 |
| 0.001–0.01 | 0.94 / 0.14 / 0.006 | 0.78 / 0.10 / 0.004 | 0.18 / 0.10 / 0.06 | 2.98 / 0.21 / 0.004 |
| 0.01–0.1 | 0.09 / 0.01 / 0.004 | 0.03 / 0.02 / 0.002 | 0.05 / 0.05 / 0.05 | 0.22 / 0.09 / 0.003 |
| 0.1–1 | 0.004 / 0.002 / 0.002 | 0.004 / 0.002 / 0.002 | 0.03 / 0.03 / 0.03 | 0.02 / 0.007 / 0.004 |
| 1–10 | 0.001 / 0.003 / 0.003 | 0.004 / 0.006 / 0.008 | 0.009 / 0.009 / 0.013 | 0.001 / 0.001 / 0.002 |

Under uniform heating the skin above τ_es ≈ 0.01 would expand. A finite uniform solution therefore shows that this heating law is *admissible*, not that it is the true one.

## 5. Emitted light at the benchmark

**Observer-band ratio to the prescribed source at u = ½.** g is the Doppler factor; g = 4.4 and 7 bring 1.6–3.7 µm and 2.5–5.8 µm into view.

| Structure | g | /14: ρ, ramp | /15: uniform, ρ, ramp | ρ/ramp: /14 → /15 |
| --- | ---: | --- | --- | --- |
| skin70-C0.1 | 1 | 0.297, 0.285 | 0.307, 0.301, 0.289 | 1.04 → 1.04 |
| | 4.4 | 0.786, 0.559 | 0.840, 0.796, 0.573 | 1.41 → 1.39 |
| | 7 | 0.911, 0.514 | **0.986, 0.924, 0.531** | **1.77 → 1.74** |
| skinmu-C0.1 | 1 | 0.306, 0.306 | 0.310, 0.311, 0.311 | 1.00 → 1.00 |
| | 4.4 | 0.485, 0.490 | 0.489, 0.494, 0.497 | 0.99 → 0.99 |
| | 7 | 0.611, 0.609 | 0.614, 0.625, 0.621 | 1.00 → 1.01 |

**Why the ramp stands apart for skin70.**
- The ramp withholds heat down to μ = 0.01, which is τ_es ≈ 2.4 in this column. That is the photosphere itself: the central 80% of the 2 µm light comes from τ_es 0.2–2.9.
- The ρ control withholds it mainly above τ_es ≈ 0.1. Uniform and ρ therefore agree within 7% at g = 7.
- Compton exchange carries at most 16% of the heat between τ_es 0.3 and 3 (ramp) and 2% under the other two laws, so it does not erase the difference.
- skinmu is insensitive: below its hot detached layer, the emitting gas is nearly the same under all three laws.

**Absolute and shape-only comparison**, uniform against ramp, skin70: level +5.5% in the visible (shape residual 1.5% rms), +42% at 1.6–3.7 µm (11%), +78% at 2.5–5.8 µm (12%). For skinmu the level is within 1% in all three bands.

**Depths in τ_es** (uniform heating):

| Structure | Thermalisation 550 nm / 2 µm | Last scattering 550 nm / 2 µm | Central 80% of the light at u = 1, 550 nm / 2 µm | Limb I(0.1)/I(1), 550 nm / 2 µm |
| --- | --- | --- | --- | --- |
| none-C1 | 1.40 / 0.31 | 0.89 / 0.38 | 0.24–2.65 / 0.11–0.79 | 0.441 / 0.604 |
| f70-C1 | 1.88 / 0.44 | 0.94 / 0.50 | 0.24–2.94 / 0.14–1.11 | 0.437 / 0.570 |
| skin70-C0.1 | 10.5 / 2.09 | 0.99 / 0.90 | 0.24–3.29 / 0.20–2.82 | 0.450 / 0.517 |
| skinmu-C0.1 | 5.12 / 2.88 | 1.00 / 1.00 | 0.25–3.32 / 0.24–2.85 | 0.432 / 0.449 |
| f70-C0.04 | 4.62 / 1.27 | 0.99 / 0.87 | 0.24–3.19 / 0.20–2.26 | 0.451 / 0.540 |

## 6. The film

**Method.** The /14 traced rays at 21 states, re-weighted with the new tables. Camera, exposure, colour response, sky and motion are unchanged. Estimates cover the 27,000 playback radii.

**E/P − 1 (percent):**

| Structure | Source | Frame mean | Integrated | Strict interior | Horizon | Last |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| skin70-C0.1 | prescribed | +4.628 | +4.752 | +14.780 | +13.325 | +16.531 |
| | **uniform** | +4.349 | +5.030 | +12.428 | +11.912 | **+12.953** |
| | ρ | +4.350 | +5.015 | +12.446 | +11.924 | +12.977 |
| | ramp | +4.446 | +4.943 | +13.219 | +12.348 | +14.254 |
| skinmu-C0.1 | prescribed | +2.125 | +2.206 | +6.645 | +6.056 | +7.292 |
| | **uniform** | +2.073 | +2.210 | +6.204 | +5.814 | **+6.555** |
| | ρ | +2.070 | +2.210 | +6.179 | +5.801 | +6.512 |
| | ramp | +2.074 | +2.201 | +6.219 | +5.816 | +6.593 |
| none-C1 | prescribed | +1.489 | +1.565 | +4.579 | +4.152 | +5.040 |
| | **uniform**, ρ | +1.440 | +1.538 | +4.155 | +3.890 | **+4.409** |
| | ramp | +1.444 | +1.537 | +4.188 | +3.909 | +4.463 |

**Absolute light, E/E0 (P/P0):**

| Structure | Law | Frame mean | Integrated | Interior | Horizon | Last | Range over states (E) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| skin70-C0.1 | uniform | 0.364 (0.366) | 0.341 (0.340) | 0.573 (0.585) | 0.491 (0.497) | 0.669 (0.690) | 0.273–0.669 |
| | ρ | 0.360 (0.362) | 0.336 (0.336) | 0.560 (0.572) | 0.482 (0.488) | 0.651 (0.672) | 0.271–0.651 |
| | ramp | 0.333 (0.334) | 0.312 (0.312) | 0.440 (0.446) | 0.408 (0.412) | 0.466 (0.476) | 0.260–0.466 |
| skinmu-C0.1 | uniform | 0.381 (0.381) | 0.343 (0.343) | 0.453 (0.455) | 0.407 (0.408) | 0.520 (0.523) | 0.315–0.520 |
| | ρ | 0.381 (0.381) | 0.343 (0.343) | 0.456 (0.458) | 0.409 (0.410) | 0.525 (0.529) | 0.315–0.525 |
| | ramp | 0.373 (0.373) | 0.337 (0.337) | 0.429 (0.430) | 0.392 (0.393) | 0.480 (0.483) | 0.310–0.480 |
| none-C1 | uniform, ρ | 0.434 (0.435) | 0.397 (0.397) | 0.472 (0.474) | 0.452 (0.453) | 0.497 (0.500) | 0.371–0.529 |
| | ramp | 0.431 (0.431) | 0.393 (0.393) | 0.461 (0.463) | 0.444 (0.445) | 0.482 (0.484) | 0.367–0.528 |

**States: E/P − 1 (percent), E/E0:**

| Structure, law | Opening | 14 r_g | 5 r_g | 2 r_g | 1.25 r_g | 1 r_g | Last |
| --- | --- | --- | --- | --- | --- | --- | --- |
| skin70, uniform | −0.80, 0.369 | +3.56, 0.328 | +7.72, 0.363 | +11.91, 0.491 | +12.46, 0.575 | +12.66, 0.616 | +12.95, 0.669 |
| skin70, ramp | −0.79, 0.362 | +3.55, 0.305 | +7.75, 0.332 | +12.35, 0.408 | +13.23, 0.444 | +13.64, 0.456 | +14.25, 0.466 |
| skinmu, uniform | −0.41, 0.451 | +1.54, 0.322 | +3.54, 0.363 | +5.81, 0.407 | +6.25, 0.449 | +6.39, 0.476 | +6.56, 0.520 |
| none-C1, uniform | −0.43, 0.506 | +1.13, 0.371 | +2.35, 0.421 | +3.89, 0.452 | +4.18, 0.473 | +4.28, 0.483 | +4.41, 0.497 |

**Outside the supported domain** (T_eff < 10⁴ K), share of the prescribed light, P / E, skin70 (`tables/domain15.json`):

| | Opening | 14 r_g | 2 r_g | 1.25 r_g | Last |
| --- | ---: | ---: | ---: | ---: | ---: |
| Light outside | 50.9 / 50.9% | 0.30 / 0.24% | 1.2 / 0.7% | 1.4 / 0.8% | 1.6 / 0.9% |
| Share of E's lit solid angle outside | 90% | 5.2% | 3.7% | 3.3% | 3.1% |

- **The opening is not a prediction.** Half of its light comes from gas outside the model.
- **Restricted to supported hits** in P and E alike: skin70 last frame +17.39% → +13.42% (uniform) or +14.92% (ramp).
- **Labelled composite** (prescribed source outside the domain): +12.28 / +13.22%. It mixes sources of different brightness and is not a better estimate.

**Numerical errors against these differences:**

| Check | Result |
| --- | --- |
| 41 states instead of 21 | ≤ 0.008 points of E/P, ≤ 0.0004 of E/E0 |
| 48 film hits drawn by light, solved directly at their own radius | table within 1.7%, mean −0.15% |
| New solutions at 6.16 and 6.2 r_g, just inside the domain | table within 3.6% (≤ 1.5% at 6.45–7.25 and 65 r_g) |
| 39 radii instead of 33, last frame | E 0.01–0.08%, V/E ≤ 0.035 points |
| Light on hits outside the table's radial range | ≤ 0.03% |

## 7. V with the coupled source

**Method.** 8 repeats of 240 rays per state (four strata), the same rays and path for all three laws. Direct Hansen–Hurwitz totals with a mixture of draw probabilities, divided by the exact E total. Extinction is κ_ff + κ_es at the local T; the source includes the exchange term. Flat-slab limit within 4.8e−4.

**V/E − 1 (percent):**

| Structure | State | Prescribed | Uniform | ρ | ramp | Paired: uniform − ramp |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| skin70-C0.1 | 1.25 r_g | +0.808 | +0.757 ± 0.018 | +0.754 ± 0.017 | +0.765 ± 0.019 | −0.008 ± 0.005 |
| | last | +1.063 | **+0.830 ± 0.032** | +0.829 ± 0.031 | +0.896 ± 0.027 | −0.066 ± 0.009 |
| skinmu-C0.1 | 1.25 r_g | +7.722 | +7.294 ± 0.062 | +7.276 ± 0.063 | +7.388 ± 0.087 | −0.095 ± 0.038 |
| | last | +9.002 | **+7.910 ± 0.050** | +7.866 ± 0.049 | +8.068 ± 0.109 | −0.158 ± 0.073 |
| none-C1 | 1.25 r_g | +0.109 | +0.200 ± 0.003 | +0.200 ± 0.003 | +0.205 ± 0.003 | −0.005 ± 0.000 |
| | last | +0.126 | **+0.208 ± 0.005** | +0.208 ± 0.005 | +0.216 ± 0.005 | −0.008 ± 0.000 |

- **E's accuracy hardly depends on the heating law.** The paired differences are ≤ 0.16 points, although the light itself differs by up to 44%.
- **skinmu still needs V.** E misses 7–8% of its light under any source tested.
- **Systematic error** is about 0.05 points: radial tables ≤ 0.035, and the 15 nm band steps −0.03%.
- **Scope.** Two states per structure, V0 > 0. These are state estimates, not film averages. Independent plane-parallel slabs remain an approximation along curved rays.

## 8. Display (RTX 3050)

**Run.** `replay08.py` (unchanged), `display/science08-20261222-130322`: four states, 15 kinds, nothing else running. GL_RENDERER `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, driver 576.28; median presentation 153–216 ms, peak process memory 1.48 GiB.

**Controls.** The original, P, E and V frames equal /14's to 0 codes at all four states. Display E/P agrees with the CPU film within 0.02 points. E's coverage is unchanged (0.0).

**Sphere over 1 / 3 / 10 codes (percent):**

| Pair | Opening | Horizon | 1.25 r_g | Last (mean, peak codes) |
| --- | --- | --- | --- | --- |
| E skin70: uniform vs prescribed | 5.42 / 5.40 / 3.63 | 11.43 / 10.53 / 10.07 | 7.89 / 6.94 / 6.45 | 5.60 / 4.57 / 4.11 (1.47, 65) |
| **E skin70: uniform vs ramp** | 0.23 / 0.04 / 0.00 | 5.64 / 3.40 / 1.77 | 3.78 / 2.37 / 1.46 | 2.87 / 1.59 / 1.06 (0.32, 45) |
| E skin70: uniform vs ρ | 0.01 / 0.00 / 0.00 | 1.49 / 0.06 / 0.00 | 1.12 / 0.13 / 0.00 | 0.71 / 0.05 / 0.00 (0.02, 4) |
| **E skin70: ρ, with vs without Compton exchange** | 0.09 / 0.00 / 0.00 | 2.21 / 0.00 / 0.00 | 1.40 / 0.00 / 0.00 | 0.74 / 0.00 / 0.00 (0.03, 2) |
| E skinmu: uniform vs prescribed | 5.42 / 5.38 / 2.62 | 11.10 / 10.22 / 9.56 | 7.51 / 6.60 / 6.01 | 5.25 / 4.18 / 3.66 (1.34, 71) |
| E skinmu: uniform vs ramp | 0.06 / 0.00 / 0.00 | 2.37 / 1.02 / 0.07 | 1.83 / 0.89 / 0.19 | 1.28 / 0.71 / 0.22 (0.08, 28) |
| P: skin70 uniform vs prescribed | 5.43 / 5.40 / 3.65 | 10.63 / 9.83 / 9.26 | 6.90 / 6.05 / 5.53 | 4.35 / 3.47 / 2.99 (1.08, 64) |

**Location, skin70 uniform vs prescribed, over 10 codes within each region (percent):**

| State | Front | Back | Right | Left | Up | Down | Forward 100° | Peak (longitude, latitude) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Opening | 21.8 | 0 | 0 | 0 | 0 | 0 | 18.2 | 93 codes (0°, 1°) |
| Horizon | 7.9 | 3.2 | 13.6 | 16.7 | 3.1 | 15.8 | 10.8 | 70 (−64°, 4°) |
| 1.25 r_g | 0.6 | 0.6 | 9.6 | 11.6 | 3.6 | 12.6 | 3.1 | 66 (−68°, 4°) |
| Last | 0.0 | 0.0 | 5.9 | 7.4 | 1.6 | 9.8 | 0.0 | 65 (−71°, 4°) |

- **Uniform against ramp** differs most in the thin bright arcs near the hole's edge, where Doppler factors are highest.
- **Mean chromaticity (x, y) of E, last frame:** prescribed (0.244, 0.240); skin70 uniform (0.251, 0.249), ρ (0.250, 0.249), ramp (0.245, 0.242); skinmu uniform (0.251, 0.250).
- The change is a dimming and slight reddening of the disk band. These are stills: no motion or headset judgment.

## 9. Next consequential I9 decision (not started)

**Add bound-free opacity to this solver, or close the physical-source question.**

- **Why bound-free.** It is the largest known omission in the layers that emit visible light. For hydrogen alone in LTE (hydrogenic, Gaunt factor 1) it is 1.0–1.8 times the free-free opacity at 550 nm for 34–23 kK, and 0.25–0.39 times at 2 µm (`checks/boundfree-estimate.json`). Free-free opacity is therefore well under the true absorption in the visible.
- **What it could change.** The disk's visible brightness and colour, now 29–50% of the prescribed source at 14.149 r_g and g = 1, and its Balmer edge. The photosphere would need ionisation balance, which would also address the cool annuli.
- **The test is well defined.** Same columns, uniform heating, same convergence and film checks.
- **What it cannot settle.** The heating profile within τ_es ≈ 0.1–3. No transfer calculation supplies it. It needs a vertically resolved magnetohydrodynamic simulation at these parameters, or it stays a stated sensitivity (skin70: 0.47–0.67 in E/E0 at the last frame).
- **Hydrostatic readjustment** matters above τ_es ≈ 0.01 and can follow.
- **If the owner prefers to stop,** the film loses nothing. The prescribed source remains a labelled choice, and this report gives the size of the difference.

Stopped before /16.

## 10. Regression

On the committed sources `fe45bd1` (HEAD and sources unchanged during the run; only documents were edited), `regression/`, 76 min in total:
- **CPU suite:** 387 passed, 84 skipped, in four parallel shards of whole test files (4 min). This is /14's 378 plus the 9 tests in `tests/test_science15.py`. The skips are tests that need the GPU context or an environment switch; the isolated suite below runs them.
- **Process-isolated GL suite:** 471 passed in 55 files, every file exit 0, no native crashes (33 min).
- **Conventional one-process GL:** not run. 13.3 GiB of commit headroom against about 16.7 needed; every test ran isolated.
- **Freezes:** all eleven exact (science01–04, journey01–04, temporal01–03), one at a time with 12.9–14.4 GiB free. No retry was needed. GL_RENDERER in the freeze logs: RTX 3050.
- **Shared machine time.** A trial bundle build and light table checks ran on the CPU during the CPU shards and the first minutes of the GL suite. No timing in this report comes from that period.

## 11. Performance, failures, files and rollback

| Job | Time |
| --- | --- |
| One coupled state (about 415 depths × 200–350 frequencies), one thread | 7–40 s; up to 90 s at the inner edge |
| Refinement grid, 64 states | 10 min, seven at a time |
| Radial sweep: 127 annulus jobs (381 states) with structures and tables | 26 min, nine at a time |
| Film, checks and first V pass (69 jobs) | about 10 min |
| Corrected V, 72 jobs | 3 min 38 s |
| Map bake, 2 structures × 4 states × 5 table sets | 7 min |
| RTX replay | about 3 min |

States are cached under a hash of the solver sources, inputs and options, and resume after interruption.

**Failures and revisions kept:**
- The first Newton version diverged from a cold start. Limiting steps per layer and re-solving the radiation with a positive operator fixed it; the equations did not change.
- Seven ramp and none-C1 runs inside 6.001 r_g failed or stalled because 10 nm photon numbers from 800 K gas underflow double precision. The frequency grid now stops where the field is representable; the runs were repeated (`logs/sweep.log`, `logs/redo.log`).
- The first V pass used the old table reading. It is kept as `cpu/vsample-lnS/` and `v14/redo-lnS-*` and must not be cited.
- A first film chain stopped on a syntax error of mine and was relaunched.

**Not measured.** GPU execution time alone and interactive frame intervals (no change to the renderer).

**Files.** `tools/science15_*.py`, `tools/science15/`, `tools/data/science15/`, `tests/test_science15.py`, this report and the clarifications. No existing source is modified. Commands: [tools/science15/README.md](../tools/science15/README.md).

**Bundle check** (`tools/science15_bundle.py`): CRC of every entry, no duplicate or unsafe names, both documents identical to `docs/`, no local paths, the patch applied to a clean export of `911b463`, sources equal to those hashed for the regression, both RGB16 checkpoints exact, and `reconstruct.py` run after a clean extraction (`reconstruct-check.txt`).

**Rollback.** `git checkout 911b463` restores the accepted /14 state.

## 12. Assumptions and limitations

- **Fixed density.** /12 columns, heights and F0. No hydrostatic readjustment: the hot skin under uniform heating is out of balance above τ_es ≈ 0.01.
- **Compton operator.** Diffusion limit, angle-averaged, isotropic correction, no Klein–Nishina reduction. Valid here for θ_e ≤ 6e−4; not for the innermost 0.003 r_g.
- **Opacity.** Free-free only, Gaunt factor 1, fully ionised H/He, LTE. No bound-free, lines or metals.
- **Heating.** Three laws. Their spread is a sensitivity, not an uncertainty bound, and a converged uniform solution does not select the true law.
- **Geometry.** Independent slabs: no radial transport, irradiation or multidimensional scattering. P is a comparison geometry.
- **Coverage.** f70-C1 and f70-C0.04 were solved at 8–40 r_g only and not carried through the film. V covers two states per structure.
