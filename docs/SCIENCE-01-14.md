# SCIENCE-01/14 · Can the atmosphere radiate the power supplied to it?

Analysis only. Production, presets, shaders, defaults, the C200 plane P, combination `65a8995d90f64873`, master and Phase 6 are unchanged. Nothing is pushed or published. Branch `science-01-iteration-14` from the completed /13 tip `5e2d38c`. Brief: verbatim in requirements.md. /13 review clarifications: [SCIENCE-01-13-clarifications.md](SCIENCE-01-13-clarifications.md).

## Decision

**Not under uniform heating. Yes, once up to 0.5% of the power moves out of the tenuous layers; but that balance omits Compton exchange, which is not small.**

| Question | Answer | Evidence |
| --- | --- | --- |
| Uniform heating q0 | Inadmissible. Free-free gas needs T ≥ (q0/Aρ)², which diverges as ρ → 0 at every radius in every structure. The layers needing more than 10⁶ K hold 1.1e−7 (none-C1) to 2.7e−3 (skinmu-C0.1) of the mass at the worst radius. The global flux still closes to 3e−4, so a flux check alone hides the failure. | §2, §3 |
| Energy balance with moved heating | Closes. Both controls reach \|F_surface/F0 − 1\| ≤ 6.5e−4 and depth errors ≤ 6.7e−4 F0 at all 39 radii of four structures (six radii for f70-C0.04). The /13 defects (−53% to +39%) are gone. | §3 |
| Does the spectrum depend on how heat moves? | Visible: little (550 nm, ≤ 4%). Infrared: yes for skin70-C0.1 (2 µm, 0.67 against 0.53 of a blackbody). The film sees that infrared through Doppler shifts up to 8.6. | §5 |
| Force balance at fixed density | Residual ≤ 7% of gravity at τ_es > 0.01 under both controls. Above that, the ρ control leaves 40–70% unbalanced in the skin columns; the ramp leaves ≤ 1.1%. | §4 |
| Omitted physics | **Compton exchange is comparable to the budget:** ∫\|C\|dm = 0.21–0.25 F0 (reduced columns) and 1.3–3.7 F0 (C = 1). It would cool the ρ control's hot layers and warm the ramp's cold ones. | §4 |
| Film, absolute | The balanced source is much dimmer in the film band: E_new/E0 is 0.25–0.64. At fixed exposure this is a source change, not an error of E. | §6 |
| Film, E/P − 1 | skin70 last frame: +16.53% prescribed → +12.92% (ρ) or +14.24% (ramp). skinmu: +7.29% → +6.50% / +6.59%. Film means move by ≤ 0.29 points. | §6 |
| E against V | At the two states sampled, V/E − 1 falls slightly and agrees between controls. Last frame: skin70 +1.06% → +0.46 / +0.41%; skinmu +8.98% → +7.56 / +7.80%. | §7 |
| Uncalibrated | The heating profile, Compton exchange, bound-free and line opacity, non-LTE, the cool annuli, and a density consistent with the new temperature. | §12 |

**Conclusions that survive both controls**
- Energy balance removes the /13 flux defects and makes the disk 1.6 to 4 times dimmer in the film band than the prescribed source.
- E's excess over P falls inside the horizon in all three structures.
- E tracks V to about 0.5% for skin70 at the two states sampled. For skinmu V still exceeds E by 6.7–7.8%.

**Conclusions that do not survive**
- Any single brightness, colour or E/P value for skin70 inside the horizon. The controls differ by 41% in E_new/E0 and 1.3 points in E/P at the last frame.

**Recommendation.** Keep E as the geometric film reference with the prescribed source labelled as such. Do not adopt any spectrum from /13 or /14. **Next I9 decision:** add Compton exchange to the transfer and energy equations before considering a physical source again (§9).

**Checks.** CPU 378 passed, 84 skipped; process-isolated GL 462 passed in 54 files, no native crashes; all eleven freezes exact on the first attempt; sources unchanged at `a35641f`. Review bundle: `renders/refinements/SCIENCE-01/14/independent-review.zip`.

## 1. /13 clarifications

Full text in [SCIENCE-01-13-clarifications.md](SCIENCE-01-13-clarifications.md), with the reviewer's checks kept apart from local tests. In short:
- The /13 summary "τ_es ≈ 1–3" for optical thermalisation was wrong. At 14.149 r_g the values are 1.69 (none-C1), 2.29 (f70-C1), 9.08 (skin70), 5.14 (skinmu) and 4.11 (f70-C0.04), matching the review table.
- A wider, finer grid reproduces the reviewer's fixed-T fluxes within 7e−5 F0. The /13 values were high by ≤ 0.0014 F0.
- The /13 tail bound used the wrong denominator. The correct bound is uninformative (up to 56 F0), so the direct wide-grid comparison is the evidence.
- The ±3.5-point "uncertainty" reading is withdrawn.

## 2. Feasibility before iteration

**The bound.** With the /13 free-free opacity, thermal emission per mass is A ρ √T with A = 4.3401708e13 (SI). Numerical integration agrees to 1e−7. Since J ≥ 0, local balance requires T ≥ (q/Aρ)².

**Benchmark radius, uniform q0 = 3.9505e6 W/kg at C = 0.1:**

| Quantity | skin70-C0.1 (review) | skinmu-C0.1 (review) |
| --- | --- | --- |
| T_min > 10⁶ K, first interval | τ_es < 0.01013 (0.01016) | τ_es < 0.0227 (0.02292) |
| Detached interval | none | 0.1039–0.7217 (0.10338–0.72541) |
| Fraction of mass and heating | 4.245e−5 (4.24e−5) | 0.002689 (0.00269) |
| T_min at τ_es = 0.3 | 9.2e3 K | 3.44e6 K (3.44e6) |
| Power moved by the ρ control | 0.00520 (0.00520) | 0.00333 (0.00333) |

The small interval differences come from the 3,000-point mesh.

**All radii** (39 radii, 6.0002–199.9 r_g; `tables/feasibility14.json`):

| Structure | Largest mass fraction above 10⁶ K | Luminosity-weighted heating above 10⁶ K | Largest mass fraction above m_e c² |
| --- | ---: | ---: | ---: |
| none-C1 | 1.1e−7 | 4.0e−8 | 1.3e−9 |
| f70-C1 | 2.2e−7 | 7.9e−8 | 2.5e−9 |
| skin70-C0.1 | 4.4e−5 | 1.5e−5 | 3.6e−7 |
| skinmu-C0.1 | 2.7e−3 (detached at 6 radii) | 7.1e−4 | 4.4e−7 |
| f70-C0.04 | 2.8e−4 | 9.4e−5 | 2.3e−6 |

- The worst radius is 12.67 r_g in every structure. The relativistic layers stay above τ_es = 2.2e−4.
- The bound's extremes (up to 1e22 K) are a failure of the assumed gas, not temperatures.

**Controls** (total heating fixed; sensitivity tests, not heating prescriptions):
- **ρ:** w = ρ/(ρ + ρ_t), ρ_t = q0/(A√10⁶ K). T_min ≤ 1.12e6 K at every radius.
- **ramp:** w = min(1, μ/0.01), moving 0.50% of the power. T_min ≤ 1.1e5 K at every radius, including the detached layer.

## 3. Thermal balance on fixed density columns

**Method** (`tools/science14_rt.py`).
- Frequency-dependent Feautrier transfer with κ_ff, total depth, ε, B and J updated with T. Vacuum top, symmetric midplane.
- Correction: Newton on local emission minus absorption in thin layers, plus an Unsöld–Lucy flux correction at depth.
- No temperature cap, absorption floor or rescaling. T changes by at most 25% in ln T per iteration.
- 201 frequencies over 0.001–500 kT_eff (Simpson in ln ν), 600 depth points, 8 angles.

**Corrected during the work.** The first inner-edge run diverged under the ρ control (T = 1e35 K in a layer of 1e−9 of the mass). The frequency grid was tied to T_eff = 425 K and missed the hot layers' emission. The upper limit now follows the column's own T_min bound (≥ 30 kT). Affected tables were rebuilt and a test guards it.

**Benchmark radius, 14.14945 r_g:**

| Structure | Fixed-T start | ρ: F_surface/F0, worst layer | ramp: F_surface/F0, worst layer | Uniform: F_surface/F0, mass out of balance |
| --- | ---: | --- | --- | --- |
| none-C1 | 1.3626 | 1.00036, 2e−4 | 1.00047, 2e−4 | 1.00026, 7e−8 |
| f70-C1 | 1.3949 | 1.00031, 2e−4 | 1.00044, 2e−4 | 1.00029, 1e−7 |
| skin70-C0.1 | 0.9460 | 1.00005, 4e−3 | 1.00025, 1e−4 | 1.00003, 2e−5 |
| skinmu-C0.1 | 1.0596 | 1.00032, 4e−3 | 1.00034, 2e−4 | 1.00013, 5e−4 |
| f70-C0.04 | 0.4723 | 0.99999, 9e−3 | 1.00011, 5e−4 | 0.99989, 2e−4 |

- "Worst layer" is \|cooling − absorption − q\| / (cooling + absorption + q).
- **The uniform rows are not solutions.** The top layer receives q0 but can emit only about 1e−7 of it. The run stops when that residual stalls, near 3.3e6 K and still rising.

**Cancellation.** Gross emission and absorption far exceed the net flux: 12,334 F0 in none-C1, 3,747 in f70-C1, 84 in skin70, 93 in skinmu and 4.8 in f70-C0.04.
- The integrated absolute imbalance is ≤ 9.8e−4 F0 at the benchmark.
- Relative to the small local q, single deep layers are out by up to 36% (ρ) and 249% (ramp, none-C1 at τ_es = 3.6, where q is reduced sixfold).

**Convergence at the benchmark:**

| Test | Change |
| --- | --- |
| 1,200 depths, 16 angles, 401 frequencies to 2,000 kT_eff, top at τ_es = 1e−8 | F_surface/F0 within 5e−4 of 1 in every run |
| Isothermal starting guess | T within 0.11% over τ_es 0.01–100 |
| Refined depth | T within 0.73% (skin70 ramp), otherwise ≤ 0.23% |
| Formal-integral flux against the angular moment | ≤ 1e−4 F0 |

**Other radii.**
- 8, 10, 20, 30 and 40 r_g, five structures, both controls: F_surface/F0 within 5.8e−4.
- The 39-radius tables: ≤ 6.5e−4 (surface), ≤ 6.7e−4 F0 (depth), ≤ 8.1e−3 (worst layer).
- Exception: my own target of 1e−3 for the integrated absolute imbalance is missed after 300 iterations at most radii inside 6.3–6.6 r_g (up to 8.2e−3 at 6.05 r_g), and in the C = 1 columns and one skinmu table beyond 108 r_g (up to 2.8e−3). The surface, depth and layer criteria are met there.

## 4. What the balance leaves out

**Forces.** Residual of vertical balance with the new gas pressure and ∫κ_ext F dν/c, relative to local gravity, at the benchmark:

| τ_es | none-C1, both controls | skin70, ρ / ramp | skinmu, ρ / ramp | f70-C0.04, ρ / ramp |
| --- | ---: | ---: | ---: | ---: |
| 1e−4–1e−3 | not evaluated | 0.50 / 0.007 | 0.41 / 0.006 | not evaluated |
| 1e−3–0.01 | not evaluated | 0.25 / 0.006 | 0.20 / 0.004 | not evaluated |
| 0.01–0.1 | 0.05 | 0.015 / 0.004 | 0.010 / 0.002 | 0.067 / 0.003 |
| 0.1–1 | 0.03 | 0.002 / 0.002 | 0.001 / 0.002 | 0.008 / 0.004 |
| 1–10 | ≤ 0.012 | 0.003 / 0.003 | 0.006 / 0.008 | 0.001 / 0.002 |

- Values are maxima in each range. Free-free absorption raises the radiative acceleration by ≤ 1.3% (median).
- The layers that form the light stay close to balance. The ρ control's hot top does not, and would expand.

**Compton exchange (a diagnostic on the converged J, not in the solution).** C = κ_es/(m_e c²) ∫4πJ_ν[4kT − hν(1 + J_ν c²/2hν³)]dν. It vanishes for J = B(T) to 1e−5 (test).

| Structure | ∫\|C\|dm / F0 | Compton temperature near the surface | Uniform q0 balanced by Compton cooling alone at |
| --- | ---: | ---: | ---: |
| none-C1 | 1.34–1.35 | 6.4e4 K | 4.2e5 K |
| f70-C1 | 3.62–3.66 | 7.4e4 K | 4.3e5 K |
| skin70-C0.1 | 0.25 | 6.0e4 K | 3.6e6 K |
| skinmu-C0.1 | 0.25 | 5.9e4 K | 3.6e6 K |
| f70-C0.04 | 0.21 | 4.4e4 K | 9.0e6 K |

- **The divergence is an artefact of the free-free-only gas.** Compton cooling per mass does not fall with density, so it holds the top at a finite temperature.
- **ρ control, skin70:** Compton cooling exceeds the supplied heating 17× at τ_es = 1e−4 and 1.8× at 1e−3. These layers would cool.
- **ramp control, skin70:** Compton heating exceeds the supplied heating 340× at τ_es = 1e−4 and 3.5× at 0.01. These layers would warm.
- **Expectation, not tested:** including it would pull the two controls together.
- **C = 1 columns:** the exchange lies in deep layers, where ultraviolet photons from hotter gas are not thermalised. It would change the interior, not only the skin.

**Other omissions.** Under the ramp the surface is 7.5–9 kK at the benchmark and cooler outside, where hydrogen is not fully ionised. Bound-free opacity at 2–6e4 K, lines, metals and non-LTE populations are not included.

## 5. Emitted spectra at the benchmark radius

F_ν/πB_ν(T_eff); the prescribed source is 1 at every wavelength.

| Structure | Source | F_bol/F0 | 550 nm | 800 nm | 2 µm | Limb I(0.1)/I(1), 550 nm / 2 µm |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| none-C1 | /13 fixed T | 1.363 | 0.599 | 0.656 | 0.762 | 0.473 / 0.634 |
| | ρ / ramp | 1.000 | 0.346 / 0.342 | 0.365 / 0.359 | 0.378 / 0.366 | 0.440 / 0.603, 0.438 / 0.585 |
| f70-C1 | /13 fixed T | 1.395 | 0.534 | 0.598 | 0.733 | 0.459 / 0.583 |
| | ρ / ramp | 1.000 | 0.300 / 0.294 | 0.326 / 0.318 | 0.359 / 0.342 | 0.437 / 0.570, 0.434 / 0.547 |
| skin70-C0.1 | /13 fixed T | 0.946 | 0.267 | 0.323 | 0.575 | 0.449 / 0.543 |
| | ρ / ramp | 1.000 | 0.287 / 0.277 | 0.358 / 0.337 | **0.668 / 0.532** | 0.450 / 0.522, 0.435 / 0.451 |
| skinmu-C0.1 | /13 fixed T | 1.060 | 0.361 | 0.384 | 0.470 | 0.432 / 0.459 |
| | ρ / ramp | 1.000 | 0.299 / 0.300 | 0.325 / 0.326 | 0.432 / 0.435 | 0.433 / 0.455, 0.432 / 0.458 |
| f70-C0.04 | /13 fixed T | 0.472 | 0.394 | 0.474 | 0.674 | 0.451 / 0.542 |
| | ρ / ramp | 1.000 | 0.495 / 0.486 | 0.576 / 0.560 | 0.823 / 0.732 | 0.451 / 0.543, 0.442 / 0.496 |

- **Where the light goes.** The bolometric flux is F0, but electron scattering lets hotter gas radiate it in the ultraviolet. The optical continuum is left at 28–50% of a T_eff blackbody.
- **The film's limb law** gives 0.394 at u = 0.1 for every wavelength. The balanced atmospheres are less limb-darkened.

**Depths in τ_es** (ρ / ramp):

| Structure | Thermalisation, 550 nm | Thermalisation, 2 µm | Last scattering, 550 nm / 2 µm (ρ) | Central 80% of the 550 nm light at u = 1 |
| --- | --- | --- | --- | --- |
| none-C1 | 1.38 / 1.38 | 0.30 / 0.29 | 0.89 / 0.37 | 0.24–2.7 |
| f70-C1 | 1.84 / 1.83 | 0.41 / 0.40 | 0.94 / 0.48 | 0.24–3.0 |
| skin70-C0.1 | 10.1 / 9.9 | 1.77 / 1.02 | 0.99 / 0.88 | 0.24–3.3 |
| skinmu-C0.1 | 5.05 / 4.99 | 2.79 / 2.66 | 1.00 / 1.00 | 0.25–3.3 |
| f70-C0.04 | 4.60 / 4.42 | 1.22 / 0.98 | 0.99 / 0.86 | 0.24–3.2 |

Thermalisation sets the spectrum; last scattering sets the geometry. The E surface (τ_es = 1) is close to last scattering in the visible, even where thermalisation is ten times deeper.

**Transition scale** (skin70, band ratio to the prescribed source at u = ½):

| Law | Power moved | g = 1 | g = 4.4 | g = 7 |
| --- | ---: | ---: | ---: | ---: |
| ρ, T_s = 3e6 K | 0.31% | 0.299 | 0.805 | 0.936 |
| ρ, 1e6 K | 0.52% | 0.297 | 0.786 | 0.911 |
| ρ, 3e5 K | 0.88% | 0.292 | 0.754 | 0.867 |
| ramp 0.003 | 0.15% | 0.297 | 0.721 | 0.720 |
| ramp 0.01 | 0.50% | 0.285 | 0.559 | 0.514 |
| ramp 0.03 | 1.48% | 0.264 | 0.435 | 0.414 |

Moving 0.15–1.5% of the power changes the visible source by 13% and the Doppler-shifted infrared source by a factor of 2.3. For skinmu the ranges are 7% and 1.33×.

## 6. The film

**Method.** Each of the 21 states is traced once per structure (N = 768), and each P and E hit's radius, angle and Doppler factor selects the band ratio from the table set. Camera, weights, geometry, exposure, sky and colour response are unchanged; no brightness tuning.

**E/P − 1 (percent), over the 27,000 playback radii:**

| Structure | Source | Frame mean | Integrated | Strict interior | Horizon | Last |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| skin70-C0.1 | prescribed | +4.628 | +4.752 | +14.780 | +13.325 | +16.531 |
| | /13 fixed T | +4.313 | +4.921 | +12.563 | +12.081 | +13.063 |
| | balanced, ρ | +4.337 | +5.003 | +12.390 | +11.874 | +12.916 |
| | balanced, ramp | +4.436 | +4.927 | +13.189 | +12.311 | +14.236 |
| skinmu-C0.1 | prescribed | +2.125 | +2.206 | +6.645 | +6.056 | +7.292 |
| | /13 fixed T | +2.048 | +2.164 | +6.149 | +5.777 | +6.483 |
| | balanced, ρ | +2.066 | +2.205 | +6.167 | +5.790 | +6.499 |
| | balanced, ramp | +2.071 | +2.195 | +6.209 | +5.805 | +6.588 |
| none-C1 | prescribed | +1.489 | +1.565 | +4.579 | +4.152 | +5.040 |
| | /13 fixed T | +1.401 | +1.563 | +3.993 | +3.766 | +4.211 |
| | balanced, ρ | +1.438 | +1.534 | +4.148 | +3.884 | +4.401 |
| | balanced, ramp | +1.442 | +1.532 | +4.182 | +3.904 | +4.457 |

At 14 r_g the skin70 change has the opposite sign: +3.37% → +3.56%.

**E_new/E0 and P_new/P0 (ρ / ramp):**

| Structure | Quantity | Frame mean | Integrated | Interior | Last | Range over states |
| --- | --- | --- | --- | --- | --- | --- |
| skin70-C0.1 | E | 0.354 / 0.327 | 0.330 / 0.305 | 0.550 / 0.428 | 0.640 / 0.453 | 0.265–0.640 / 0.254–0.453 |
| | P | 0.356 / 0.328 | 0.329 / 0.305 | 0.562 / 0.434 | 0.661 / 0.462 | |
| skinmu-C0.1 | E | 0.377 / 0.369 | 0.339 / 0.332 | 0.449 / 0.420 | 0.517 / 0.469 | 0.310–0.517 / 0.306–0.470 |
| | P | 0.377 / 0.369 | 0.339 / 0.332 | 0.451 / 0.422 | 0.521 / 0.472 | |
| none-C1 | E | 0.430 / 0.427 | 0.392 / 0.388 | 0.467 / 0.456 | 0.491 / 0.475 | 0.365–0.528 / 0.361–0.527 |
| | P | 0.431 / 0.427 | 0.392 / 0.388 | 0.469 / 0.457 | 0.494 / 0.478 | |

**Screen: E/P − 1 (percent), prescribed → ρ / ramp:**

| Structure | Opening | 14 r_g | 5 r_g | 2 r_g | 1.25 r_g | 1 r_g | Last |
| --- | --- | --- | --- | --- | --- | --- | --- |
| skin70 | −0.89 → −0.80 / −0.79 | +3.37 → +3.56 / +3.57 | +8.02 → +7.68 / +7.72 | +13.32 → +11.87 / +12.31 | +14.80 → +12.43 / +13.20 | +15.49 → +12.63 / +13.61 | +16.53 → +12.92 / +14.24 |
| skinmu | −0.45 → −0.42 / −0.41 | +1.59 → +1.54 / +1.57 | +3.68 → +3.53 / +3.52 | +6.06 → +5.79 / +5.80 | +6.67 → +6.21 / +6.25 | +6.93 → +6.35 / +6.40 | +7.29 → +6.50 / +6.59 |
| none-C1 | −0.43 → −0.43 / −0.43 | +1.16 → +1.12 / +1.11 | +2.48 → +2.35 / +2.35 | +4.15 → +3.88 / +3.90 | +4.60 → +4.17 / +4.21 | +4.79 → +4.27 / +4.32 | +5.04 → +4.40 / +4.46 |

**Outside the model.**
- **Cool gas** (T_eff < 10⁴ K) supplies 61–64% of the balanced E light at the opening and 0.3–1.4% at the key states from 14 r_g inward.
- **Common substitution** (prescribed source in cool gas, for P and E alike): skin70 last frame +12.21 / +13.17%, film mean +4.11 / +4.17%. Mixing two sources of different brightness lowers E/P by up to 1.1 points, so this is not a better estimate.
- **Restricted domain** (warm hits only): skin70 last frame +17.39% → +13.40 / +14.92%. The fall and the gap between controls persist.
- **Range events:** no hit exceeds the Doppler (g ≤ 8.63 of 12) or wavelength grid. Up to 56 hits per state fall outside the radial table, carrying ≤ 0.03% of the light.

**Numerical spread against the film differences:**

| Check | Largest change |
| --- | --- |
| 39 radii instead of 33 | 0.007 points of E/P, 0.05 points of E_new/E0 |
| 41 states instead of 21 | 0.009 points (frame mean, skin70 ramp) |
| Direct solve at 24 rays drawn by light (skin70; last frame, 1.25 r_g) | band ratio within 1.3% |
| Withheld radii 9–150 r_g | band ratio within 1.6%; 46–48% at 6.05 r_g, inside the cool region |

The gap between the controls for skin70 (1.32 points at the last frame) is about 150 times the numerical spread. For skinmu and none-C1 it is 0.09 and 0.06 points.

## 7. V with the balanced source

**Sampling** (`tools/science14_film.py vsample`).
- Four strata: bright E, grazing E (u < 0.2), other E, V-only. 50 rays per stratum and repeat, 4 independent repeats, the same rays for every source.
- Rays are drawn with replacement with probability proportional to w V0. The exactly known E_new/E0 of each ray, clipped at 1.5, is a control variate.
- Estimates divide by the exact E_new total. The error is the standard error of the four repeats.

**V/E − 1 (percent):**

| Structure | State | Prescribed (all rays) | /13 fixed T | Balanced, ρ | Balanced, ramp |
| --- | --- | ---: | ---: | ---: | ---: |
| skin70-C0.1 | 1.25 r_g | +0.80 | +0.05 ± 0.06 | +0.38 ± 0.05 | +0.29 ± 0.06 |
| | last | +1.06 | +0.17 ± 0.10 | +0.46 ± 0.09 | +0.41 ± 0.10 |
| skinmu-C0.1 | 1.25 r_g | +7.71 | +6.22 ± 0.17 | +6.70 ± 0.08 | +6.88 ± 0.08 |
| | last | +8.98 | +7.27 ± 0.09 | +7.56 ± 0.05 | +7.80 ± 0.19 |
| none-C1 | 1.25 r_g | +0.10 | −0.97 ± 0.25 | −0.30 ± 0.21 | −0.29 ± 0.22 |
| | last | +0.12 | −1.11 ± 0.06 | −0.18 ± 0.08 | −0.17 ± 0.08 |

- **Reading.** V and E dim together. The V-only light stays small: 0.6% of V0 for skin70 and 3.4% for skinmu at the last frame.
- **Systematic error** is a few tenths of a point: the flat-slab limit holds to 1.5e−3, and band ratios interpolate to 1.3%. The small negative none-C1 values are within that. Differences below about 0.3 points should not be interpreted.
- **Scope.** Two states per structure. These are state estimates, not film averages or bounds. The ten brightest V-only rays are kept separately in the files.
- **Approximation.** The source is that of independent plane-parallel slabs.

## 8. Display (RTX 3050)

**Run.** `replay08.py` (unchanged), `display/science08-20261222-100729`, four states, 15 kinds, 3 min 15 s with nothing else running. GL_RENDERER `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, driver 576.28; peak process memory 1.48 GiB.

**Controls.** The original, P, E and V frames equal /13's to 0 codes at all four states. Display E/P agrees with the CPU film within 0.02 points. Sky coverage of E is unchanged by the source (0.0).

**Sphere over 1 / 3 / 10 codes (percent):**

| Pair | Opening | Horizon | 1.25 r_g | Last (mean, max codes) |
| --- | --- | --- | --- | --- |
| E skin70: ρ vs prescribed | 5.42 / 5.40 / 3.64 | 11.46 / 10.55 / 10.08 | 7.94 / 6.99 / 6.52 | 5.70 / 4.60 / 4.16 (1.51, 67) |
| E skin70: ramp vs prescribed | 5.42 / 5.40 / 3.65 | 11.59 / 10.64 / 10.09 | 8.18 / 7.19 / 6.64 | 6.21 / 5.10 / 4.52 (1.79, 76) |
| **E skin70: ρ vs ramp** | 0.22 / 0.03 / 0.00 | 5.15 / 3.27 / 1.71 | 3.53 / 2.31 / 1.43 | 2.71 / 1.55 / 1.05 (0.31, 42) |
| E skinmu: ρ vs prescribed | 5.42 / 5.38 / 2.62 | 11.10 / 10.23 / 9.56 | 7.52 / 6.60 / 6.01 | 5.26 / 4.18 / 3.66 (1.36, 71) |
| **E skinmu: ρ vs ramp** | 0.06 / 0.00 / 0.00 | 2.46 / 1.15 / 0.10 | 1.75 / 1.01 / 0.22 | 1.24 / 0.81 / 0.27 (0.09, 29) |
| P: skin70 ρ vs prescribed | 5.43 / 5.40 / 3.66 | 10.66 / 9.84 / 9.27 | 6.95 / 6.10 / 5.59 | 4.46 / 3.49 / 3.04 (1.12, 65) |

- **Location, ρ vs prescribed (skin70), over 10 codes within each region:**

  | State | Front | Back | Right | Left | Up | Down | Forward 100° |
  | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
  | Opening | 21.8% | 0 | 0 | 0 | 0 | 0 | 18.2% |
  | Horizon | 8.0% | 3.2% | 13.6% | 16.7% | 3.1% | 15.8% | 10.9% |
  | 1.25 r_g | 0.7% | 0.6% | 9.7% | 11.7% | 3.7% | 12.7% | 3.3% |
  | Last | 0.0% | 0.0% | 5.9% | 7.5% | 1.7% | 9.8% | 0.1% |

- **Peaks** (longitude, latitude; 0, 0 forward): last frame ρ vs prescribed at (−74°, 1°), ρ vs ramp at (−29°, −52°). All in `analysis/peaks14.json`.
- **Mean chromaticity (x, y) of E, last frame:** prescribed (0.244, 0.240); skin70 ρ (0.250, 0.249), ramp (0.245, 0.242); skinmu ρ (0.252, 0.250), ramp (0.249, 0.247). The shift is slightly toward red.
- The change is a dimming of the disk band, not a local artefact. These are stills: no motion or headset judgment.

## 9. Next consequential I9 decision (not started)

**Include Compton exchange in the coupled transfer and energy equations, or stop pursuing a physical source for the film.**
- It is the largest omitted term identified here (0.21–3.7 F0), it acts in opposite directions on the two controls, and it removes the free-free divergence that made uniform heating inadmissible.
- The test is well defined: a Kompaneets-type exchange on the same fixed columns, uniform heating first. If uniform heating becomes admissible, the arbitrary controls are no longer needed. The measure of success is the spread in the skin70 source at g = 4–8.
- Density consistent with the new temperature, and bound-free opacity, come after that.
- If the owner prefers to stop, the defensible position is the current one: the prescribed source as a labelled choice, E as the geometric reference.

## 10. Regression

On the committed sources `a35641f` (HEAD and sources unchanged during the run), `regression/`:
- **CPU suite:** 378 passed, 84 skipped, in four parallel shards of whole test files (3 min). This is /13's 368 plus the 10 tests in `tests/test_science14.py`: emissivity constant, frequency quadrature, cooling derivative, feasibility for both skin columns, frequency grid reaching the bound, Compton null, ray cache, thermal balance under both controls, and the /13 depth table.
- **Process-isolated GL suite:** 462 passed in 54 files, every file exit 0, no native crashes (32 min, alone on the GPU).
- **Conventional one-process GL:** not run. 14.9 GiB of commit headroom against about 16.7 needed; every test ran isolated.
- **Freezes:** all eleven exact (science01–04, journey01–04, temporal01–03), one at a time with 14.2–14.7 GiB free. temporal02 ran first and needed no retry.

## 11. Performance, files and rollback

| Job | Time |
| --- | --- |
| Balance solve at one radius | 5–17 s (one thread); 90–280 s inside about 6.05 r_g, with up to 14 jobs sharing the CPU |
| Eight table sets (39 radii each) | about 2 h, eight in parallel |
| Trace, 21 states × 3 structures, N = 768 | about 30 min beside the table jobs |
| Re-weighting 21 states × 3 structures | under 1 min |
| V sample, 800 rays | 1–2 min; about 0.15 s per ray after caching the per-ray set-up (1.5 s before; identical results, tested) |
| Map bake, 2 structures × 4 states × 3 table sets | about 9 min, two in parallel |
| RTX replay | 3 min 15 s; median presentation 155–179 ms |

- **Failures kept.** `display-failed-pairs/`: a first replay stopped because the manifest lacked the volume-vs-plane pair the runner prints.
- **Not measured.** GPU execution time alone and interactive frame intervals (no change to the renderer).
- **Files.** `tools/science14_*.py`, `tools/science14/`, `tools/data/science14/`, `tests/test_science14.py`, this report and the clarifications. No existing source is modified. Commands: [tools/science14/README.md](../tools/science14/README.md).
- **Bundle check** (`tools/science14_bundle.py`): CRC of every entry, no duplicate names, report and clarifications identical to `docs/`, no local paths, the patch applied to a clean export of `5e2d38c`, sources equal to those hashed for the regression, both RGB16 checkpoints exact, and `reconstruct.py` run after a clean extraction (`reconstruct-check.txt`).
- **Rollback.** `git checkout 5e2d38c` restores the accepted /13 state.
- **Large arrays** (tables, traced rays, map bases) stay local with hashes in the bundle's `local-files.json`.

## 12. Assumptions and limitations

- Fixed /12 density, vertical coordinate and F0; LTE; coherent isotropic scattering; no Compton exchange in the solution; Gaunt factor 1; fully ionised H/He; no bound-free, lines or metals.
- The heating controls are arbitrary. Their spread is a sensitivity over the laws tested, not an uncertainty bound.
- Independent slabs: no radial transport, irradiation or multidimensional scattering.
- P is a comparison geometry. E/P does not measure E's accuracy; V/E does, at the states sampled.
- Only skin70-C0.1, skinmu-C0.1 and none-C1 were carried through the film. f70-C0.04 was solved at 8–40 r_g only.
