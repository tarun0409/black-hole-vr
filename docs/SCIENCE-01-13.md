# SCIENCE-01/13 · Does the prescribed source predict the light that escapes?

Analysis only. Production, presets, shaders, defaults, the thin C200 plane P, combination `65a8995d90f64873`, master and Phase 6 are unchanged. Nothing is pushed or published. Branch `science-01-iteration-13` from the completed /12 tip `74e505e`. Brief: `renders/refinements/SCIENCE-01/13/brief/SCIENCE-01-13-Codex.md` (verbatim in requirements.md). /12 review clarifications: [SCIENCE-01-12-clarifications.md](SCIENCE-01-12-clarifications.md).

## Decision

| Question | Answer | Evidence |
| --- | --- | --- |
| Do the depths support the prescribed source? | Only partly. Optical free-free light thermalises near τ_es ≈ 1–3 (30–36 kK), close to E. The grey and bolometric thermalisation lies deep, at τ_es 12–90 (49–72 kK), or is never reached (C = 0.04). The /12 one-zone τ\* tracked only the uniform profile and underestimated the unsupported and skin profiles by 1.3–1.8×. | §2 |
| Energy closure | Fails in every case at the fixed /12 temperature. Free-free C = 1 emits 36–40% too much, because ultraviolet escapes from hot deep layers. The reduced columns emit 0.47–1.06 × F0 (free-free) or 0.12–0.73 × F0 (grey). The solver conserves to ≤ 6e−4 (top flux, formal integral against moment). The defect is the temperature structure, not the numerics. | §3 |
| Spectrum and angle | Not a diluted blackbody: free-free fits miss by 8–21% rms (f_c 0.66–0.89). Limb darkening is weaker than the film's 2.06 law (b ≈ 1.5–1.75 at 550 nm) and falls with wavelength. | §3 |
| Total light (absolute) | Conditional. Solved E_new/E0 is 0.31–1.03 across the film, with frame means 26–54% below the frozen P0, from a source whose energy budget fails. This is a source-brightness change, not an approximation error. | §4 |
| Relative accuracy of E (E/P) | Robust in sign, moderate in size. E/P − 1 falls in every case: film mean by 0.08–0.32 points, strict interior by 0.5–2.2 points, last frame by 0.8–3.5 points (skin70: +16.53% → +13.06%). The raw, flux-normalised and cool-masked variants agree within 0.35 points. The cause is the non-Planck spectral shape sampled at E's larger Doppler factors. | §4 |
| E against V | On identical selected rays the solved source changes V and E alike (V_new/V0 = E_new/E0 within 0.01–0.02). V/E is preserved to about a point for skin70 and the control, and skinmu stays V-dominated. V's no-hit light dims to 0.34–0.43 of its prescribed value, so the V − E residual should shrink. A film-wide V is not measured. | §5 |
| Display (RTX 3050) | The spectral change is a disk-wide dimming and reddening. Over 10 codes it covers 2.9–9.5% of the sphere, 10–30× the change between support laws with the prescribed source. Coverage is unchanged; controls equal /12 to 0 codes. | §6 |
| Film reference | E stays the film reference for geometry and the relative E/P light, now with a stated ±3.5-point interior spectral uncertainty. Neither the prescribed blackbody nor these solved spectra predict the absolute brightness or colour of the escaping light. | §7 |

**Revision within /13.**
- **The defect.** The first pass clamped the Doppler factor at g = 4, while the film reaches 8.63: 63–67% of last-frame E light lies beyond g = 4.
- **The fix.** The grids were widened and everything downstream rebuilt. The superseded outputs are kept as `*-g4/`, and a test guards the range.
- **What changed.** The skin70 last-frame E/P moved from +14.08% to +13.06%. A spurious selected-ray V/E shift (+6.6%) disappeared.

**Next I9 decision (not started).** Whether to replace the fixed grey temperature by an energy-conserving (radiative-equilibrium) LTE temperature at the emitting radii before any spectral source enters the film (§8).

**Checks.** CPU 368 passed, 84 skipped; process-isolated GL 452 passed in 53 files, no native crashes; all eleven freezes exact (temporal02 after a standalone rerun following an in-run MemoryError); sources unchanged at `f98bd75`. The RTX 3050 controls equal /12 to 0 codes. Review bundle: `renders/refinements/SCIENCE-01/13/independent-review.zip`.

## 1. /12 independent review: clarifications

Recorded separately in [SCIENCE-01-12-clarifications.md](SCIENCE-01-12-clarifications.md), with the reviewer's checks kept apart from the local regression. Recomputed by `tools/science13_clarifications.py` (`clarifications/clarifications12.json`):

- **C = 1 controls.** f70-C1 against /11 at the last frame: E identical (0 raw units), V at most 32 raw units (0.125 code).
- **Mixed face/no-face intervals.** On the f70 table exactly one is mixed: 6.000129–6.000166 r_g (τ0 0.793 → 1.131). There the interpolated face is positive while the one-sided τ0 is below one, and τ_es on that face is about 0.904.
  - This is a truncated, occulting edge, not a missing surface. V keeps its real column.
  - E or V light from hits in 6–6.0003 r_g is ≤ 6.6e−8 % in every /12 case and key state, and ≤ 0.0046% from 6–6.01 r_g.
  - The prior convention is kept as the control, and no /13 change is attributed to it. The /13 source tables also mask the region: T_eff < 10⁴ K there.
- **skin70-t10 against skin70-mu at C = 0.1, last frame.** E/P −9.2389 points, V/P −0.8315 points, V/E − 1 = +8.98155%.
  - E images differ over 10 codes on 1.33406% of the sphere, V images on 0.05837%. At 1.25 r_g the figures are 1.69289% and 0.03074%.
  - The residual is a loss of accuracy of E.
- **skinmu-C0.1 refinement** (`tools/science13/skinmu-refine.sh`).
  - N = 1536, orbit 2048 per π and the finer transfer step change last-frame and 1.25 r_g V/E − 1 by ≤ 0.015 points (0.028 at 14 r_g) and E/P by ≤ 0.004.
  - 41 states agree with 21 within 0.004 points (V/E frame mean) and 0.015 (strict interior).
  - **Converged values:** the last-frame +8.98% V/E to about 0.02 points, the film +2.17% to about 0.004.
  - The C = 0.04 +10.03% remains an N = 384 screening value.
- **The /12 τ\*** was one scaled one-zone estimate shared by every law. §2 recomputes the depths from each profile.

## 2. Depths from the local gas

`tools/science13_transfer.py depths` (16 combinations × 10 annuli; `depths/depths.json`, `depths.csv`).
- **Structures.** The /12 relaxation solutions are rebuilt from `science11_structure.solve_case` with the /12 column multiplier (3,000 vertical points). This is scenario B with the /12 F0 per face, the one-zone H and κ_es = 0.034 m²/kg.
- **Grey absorption:** κ_a = 6.4 × 10¹⁸ ρ T^−7/2 m²/kg.
- **Free-free:** X = 0.70, Y = 0.30, Gaunt factor 1, n_e = 0.85ρ/m_p and ΣZ²n = ρ/m_p (cgs); the coefficient is converted to opacity per mass.
- **Unit checks (tests):** the SI Kramers coefficient equals the cgs 6.4 × 10²² ρ T^−3.5 cm²/g times 0.1. The free-free value matches a hand evaluation, and its low-frequency slope is ν^−2.000.
- **Two effective depths:** local ∫√[3κ_a(κ_a + κ_es)] dm and integrated √[3τ_a(τ_a + τ_es)].

Midplane grey effective depth (local; integrated within 1–8% of it) against the /12 one-zone τ\*:

| C | Law | 8 r_g | 14.149 r_g | /12 τ\* at 8 / 14.149 |
| --- | --- | ---: | ---: | ---: |
| 1 | none | 143.5 | 40.64 | 81.5 / 22.2 |
| 1 | f = 0.7 | 81.66 | 22.76 | 81.5 / 22.2 |
| 1 | skin70-t10 (= skin70-mu at C = 1) | 139.5 | 38.42 | 81.5 / 22.2 |
| 0.1 | none | 12.57 | 3.505 | 7.05 / 1.92 |
| 0.1 | f = 0.7 | 7.095 | 1.952 | 7.05 / 1.92 |
| 0.1 | skin70-t10 | 11.07 | 2.874 | 7.05 / 1.92 |
| 0.1 | skin70-mu | 12.22 | 3.320 | 7.05 / 1.92 |
| 0.04 | none | 4.729 | 1.305 | 2.66 / 0.723 |
| 0.04 | f = 0.7 | 2.660 | 0.725 | 2.66 / 0.723 |
| 0.04 | skin70-t10 | 3.846 | 0.970 | 2.66 / 0.723 |
| 0.04 | skin70-mu | 4.605 | 1.241 | 2.66 / 0.723 |

**Findings.**
- **What the /12 estimate tracks.** It follows the uniform f = 0.7 profile within 2% but underestimates the unsupported and skin profiles by 1.3–1.8×. The skin and column-fraction profiles keep more mass at high density.
- **The grey thermalisation depth** (local effective depth reaching 1 from the top) lies deep in the atmosphere: τ_es 12–90 and T = 49–72 kK. It is not reached at all at 14.149 r_g for f70-C0.04 and skin70-C0.04, which are effectively thin in the grey mean.
- **Free-free at 550 nm** thermalises far higher, near τ_es ≈ 1–3 at 30–36 kK (none-C1, 8 r_g: τ_es = 1.11 at 30.0 kK). The optical light forms near the E surface; the bolometric light forms much deeper.
- **Outside this continuum model:** cool annuli (T_eff < 10⁴ K inside about 6.05 r_g and beyond about 70 r_g), partial ionisation, bound-free edges, lines, metals and energy exchange. §3 masks the first and bounds its share.

## 3. The finite atmosphere and its energy budget

`tools/science13_atmos.py`, `tools/science13_transfer.py bench | spectra`.
- **The problem.** A static plane-parallel half slab with dτ_ν = (κ_aν + κ_es) dm, ε_ν = κ_aν/(κ_aν + κ_es) and S_ν = (1 − ε_ν)J_ν + ε_ν B_ν[T(m)]. There is no incident light at the top and reflection symmetry at the midplane, with no black lower boundary. T and ρ are the fixed /12 profiles in LTE.
- **Solution.** A second-order Feautrier system, u = (I⁺ + I⁻)/2 on Gauss angles, solved by block Thomas elimination for all frequencies at once. Emergent intensities at arbitrary u come from the exact formal integral of the converged source through both halves.
- **What it is not.** It solves the radiation field for a given LTE emissivity. It is not a non-LTE solution and does not impose radiative equilibrium.

**Benchmarks** (`transfer/bench.json`):

| Test | Result |
| --- | --- |
| Pure isothermal absorption through both halves, τ = 0.1, 1, 10 | B(1 − e^{−2τ/u}) to ≤ 2.2e−16 |
| Constant source | exact to 1.1e−16 |
| Linear source S = a + bτ, b = 1.5 and the film's 2.06 | a + bu to ≤ 3.4e−15 |
| Conservative isotropic Milne, deep flux | against /07: max 3.4e−6 relative; flux 1.0000000 |
| Pure scattering, flux moment against depth | constant to 2e−3 (test) |

**Reviewer table** at 14.14945094 r_g. Values are the spread over depth points D = 450–3,600 and 4–24 angles; 550 nm is F_ν/[πB_ν(T_eff)]:

| Case | τ_eff local | Grey F_bol/F0 | Grey 550 nm | Free-free 550 nm |
| --- | ---: | --- | --- | --- |
| f70-C1 | 22.7621 (22.7620) | 0.98068–0.98197 (0.981322) | 0.108758–0.108939 (0.108824) | 0.534463–0.534714 (0.534599) |
| skin70-C0.1 | 2.8740 (2.8740) | 0.672741–0.673389 (0.673104) | 0.053275–0.053326 (0.053304) | 0.266747–0.266989 (0.266895) |
| skinmu-C0.1 | 3.3203 (3.3203) | 0.724083–0.724404 (0.724117) | 0.074639–0.074671 (0.074642) | 0.360703–0.361082 (0.360897) |
| f70-C0.04 | 0.7250 (0.7250) | 0.118595–0.118695 (0.118656) | 0.018124–0.018139 (0.018133) | 0.394227–0.394673 (0.394471) |

Every reviewer value (in brackets) lies inside the measured convergence spread.

**Full continuum and energy** (`transfer/spectra.json`, `energy.csv`, `angular_spectra.csv`).
- **Grid:** 120 frequencies, with the tails bounded (below the grid ≤ 5e−8, above ≤ 3e−4 of the total).
- **Solver conservation:** in pure scattering the flux moment is constant to 2e−3 (test). With absorption, the top flux from the formal integral agrees with the moment flux within 6e−4 in every case (`solver_conservation`). The column integral of the heating, ∫4π∫κ_aν(B_ν − J_ν)dν dm, equals the emergent F_bol within 5e−4 in every case. The heating medians below are over the solver's depth grid (1e−6 < μ < 0.999); `energy.csv` is a subsample.

| Case | Opacity | F_bol/F0 | F/F0 at τ_es = 1 | max \|F/F0 − (1 − μ)\| | heating / (F0/m0), median [min, max] |
| --- | --- | ---: | ---: | ---: | --- |
| none-C1 | free-free | 1.364 | 1.345 | 0.364 | 0.995 [0.744, 68.2] |
| none-C1 | grey | 0.988 | 0.989 | 0.011 | 0.998 [−0.093, 0.999] |
| f70-C1 | free-free | 1.396 | 1.385 | 0.396 | 0.993 [0.401, 47.0] |
| f70-C1 | grey | 0.982 | 0.982 | 0.018 | 0.989 [−0.002, 0.994] |
| skin70-C0.1 | free-free | 0.947 | 0.943 | 0.110 | 0.815 [0.004, 1.61] |
| skin70-C0.1 | grey | 0.674 | 0.674 | 0.326 | 0.385 [7e−5, 0.795] |
| skinmu-C0.1 | free-free | 1.061 | 1.060 | 0.118 | 0.817 [0.003, 3.29] |
| skinmu-C0.1 | grey | 0.725 | 0.725 | 0.275 | 0.678 [5e−5, 0.785] |
| f70-C0.04 | free-free | 0.473 | 0.467 | 0.527 | 0.418 [7e−4, 0.858] |
| f70-C0.04 | grey | 0.119 | 0.118 | 0.881 | 0.108 [3e−5, 0.128] |

**Where the energy goes.**
- **Grey C = 1.** The prescribed heating closes (median 0.99–1.00) and the flux follows 1 − μ to 0.011–0.018.
- **Grey reduced column.** The slab is thin in the grey mean and cannot radiate F0 at the prescribed temperature: 33–88% of the flux is missing. Radiative equilibrium would raise T.
- **Free-free C = 1.** The emergent flux is 36–40% too large. The excess comes from deep, hot layers where free-free absorption is weak at high frequency, so ultraviolet escapes from 50–70 kK gas: the heating maximum reaches 47–68 × F0/m0 near the thermalisation layer.
- **Free-free reduced column** lies between these, at 0.47–1.06.
- **Defects exceed numerical error.** No case conserves energy with the prescribed temperature, beyond numerical error (≤ 6e−4). Every solved spectrum is conditional on the fixed /12 temperature. The film therefore carries a raw variant and, labelled separately, a flux-normalised shape variant (§4). Nothing is silently rescaled.

**Angular dependence and diluted blackbodies** (free-free, 14.149 r_g).

| Case | Limb I(0.1)/I(1) at 365 / 550 / 800 / 2,000 nm | Fitted linear b at 550 nm |
| --- | --- | ---: |
| none-C1 | 0.451 / 0.473 / 0.505 / 0.633 | 1.47 |
| f70-C1 | 0.443 / 0.459 / 0.481 / 0.582 | 1.56 |
| skin70-C0.1 | 0.437 / 0.449 / 0.468 / 0.543 | 1.62 |
| skinmu-C0.1 | 0.430 / 0.432 / 0.436 / 0.459 | 1.74 |
| f70-C0.04 | 0.439 / 0.450 / 0.466 / 0.542 | 1.61 |

- **The film law** (1 + 2.06u)/3.06 gives 0.394 at u = 0.1. The solved atmospheres darken less toward the limb, and their darkening falls with wavelength. In the grey runs b = 1.74–1.76 at every wavelength.
- **Diluted blackbody fits** w B_ν(f_c T_eff)(1 + bu)/(1 + 2b/3) over 200–2,000 nm and all angles:

  | Case | Opacity | f_c | b | w | rms / max \|ln residual\| |
  | --- | --- | ---: | ---: | ---: | --- |
  | none-C1 | free-free | 0.79 | 1.50 | 0.95 | 0.092 / 0.26 |
  | f70-C1 | free-free | 0.76 | 1.60 | 0.93 | 0.098 / 0.25 |
  | skin70-C0.1 | free-free | 0.70 | 1.60 | 0.61 | 0.205 / 0.47 |
  | skinmu-C0.1 | free-free | 0.89 | 1.75 | 0.47 | 0.075 / 0.17 |
  | f70-C0.04 | free-free | 0.66 | 1.65 | 0.93 | 0.131 / 0.30 |
  | none-C1 | grey | 1.84 | 1.80 | 0.063 | 0.014 / 0.027 |
  | f70-C1 | grey | 2.02 | 1.80 | 0.041 | 0.013 / 0.027 |
  | skin70-C0.1 | grey | 2.49 | 1.80 | 0.015 | 0.012 / 0.025 |
  | skinmu-C0.1 | grey | 2.19 | 1.80 | 0.025 | 0.012 / 0.026 |
  | f70-C0.04 | grey | 1.87 | 1.80 | 0.008 | 0.015 / 0.027 |

  - **Free-free:** f_c is 0.66–0.89, below one, because the optical light forms in gas cooler than the deep layers. The fits miss by 8–21% rms and up to 47%: a diluted blackbody does not represent the free-free continuum and its angle dependence across the bands.
  - **Grey:** the fits are good (1–1.5% rms) but unphysical. They are hot (f_c 1.8–2.5) and heavily diluted, at the edge of the b grid, and they are an artefact of a frequency-independent opacity.
  - No imported colour factor is used.

## 4. The film consequence

`tools/science13_source.py`, `tools/science13_film.py`, `tools/science13_analysis.py`, `tools/science13_attrib.py`.

**Method.**
- **Source tables.** For each transfer structure, emergent free-free + electron-scattering intensities I_ν(r, λ_em, u) are solved at 33 radii spanning 6.0002–199.9 r_g. Eleven of them lie in 6.0002–7.5, where the inner edge changes fast. Six more radii are held back for checking: 6.05, 9, 14.149, 30, 70 and 150 r_g.
  - 110 emitted wavelengths cover 10–12,000 nm, and 16 angles.
  - Band tables give the observer-frame CIE XYZ of g³I_ν,em(ν/g) on 301 values of ln g from ln 0.02 to ln 12, using the existing spectral response (the Light convention). The same tables are built for the prescribed source B_ν(T_eff)(1 + 2.06u)/(1 + 2.06 · 2/3).
- **Re-weighting.** The tracer (`atm12`, `vblend=2`, unchanged settings) records each P and E hit's prescribed Y(gT_film) with and without the limb factor, and its radius. These give g = T_obs/T_film(r) and u. The new value is the frozen value times ρ(r, u, g) = Y_solved/Y_prescribed, interpolated trilinearly in (ln r, u, ln g) on log ρ.
  - Geometry, kinematics, sky, exposure, flux scale, subpixels and timing are those of the frozen P0 and E0.
- **Variants:**
  - **raw** is the solved spectra as they are;
  - **shape** divides by the solved F_bol/F0 at the hit radius (flux-normalised);
  - **masked** substitutes the prescribed source where T_eff < 10⁴ K, outside the fully ionised continuum model.
- **Validation.**
  - *Shifted-Planck control:* the absolute interpolation of the prescribed control against the tracer's own value agrees in sum within 0.45–1.2% at every screen state. Single rays deviate up to 0.8–0.9, at steep edges.
  - *Withheld radii:* interpolated ratios agree with direct solves within 0.17–1.5% at 9–150 r_g. At 6.05 r_g they disagree by 68–71%, where T_eff = 6,641 K, so that radius is masked.
  - *Frequency coverage:* covers g ≤ 12 and λ_em ≤ 12 µm (test). The film reaches g = 8.63, so 830 nm × 8.63 = 7.2 µm.

**Revision within /13 (first pass superseded).**
- **The defect.** The first pass tabulated ln g only to ln 4 and λ_em only to 5,000 nm. Yet 20% of E light at 1.25 r_g and 63–67% at the last frame arrives at g > 4. Those rays used ratios clamped at g = 4, and the absolute control failed there (−17% in sum at the last frame, −25% for g > 4).
- **The fix.** The grids were widened, and the source tables, film, V rays and maps were rebuilt. The control now closes to within 1.2% everywhere.
- **Effect on the clamped results.** Exterior states are unchanged. The skin70-C0.1 last frame moves from +14.08% to +13.06%, and E_new/E0 from 0.742 to 0.797. The direction of every conclusion is unchanged.
- **Records.** The superseded outputs are preserved as `source-g4/`, `cpu/film-g4/`, `cpu/screen-g4/`, `tables-g4/`, `vrays-g4/`, `maps-g4/`, `display-g4/` and `analysis-g4/`. A test now guards the range.

### Screen (N = 384): E/P − 1 (percent), prescribed → solved, and E_new/E0

| Case | Opening 300 r_g | 14 r_g | 5 r_g | 2 r_g | 1.25 r_g | 1 r_g | Last |
| --- | --- | --- | --- | --- | --- | --- | --- |
| none-C1 | −0.44 → −0.42 (0.743) | +1.16 → +1.15 (0.641) | +2.50 → +2.29 (0.744) | +4.15 → +3.76 (0.870) | +4.60 → +4.01 (0.944) | +4.80 → +4.11 (0.981) | +5.04 → +4.21 (1.029) |
| f70-C1 | −1.21 → −1.16 (0.698) | +3.68 → +3.57 (0.581) | +8.40 → +7.81 (0.677) | +14.03 → +12.76 (0.793) | +15.60 → +13.62 (0.865) | +16.40 → +14.01 (0.901) | +17.60 → +14.57 (0.946) |
| skin70-C0.1 | −0.90 → −0.81 (0.480) | +3.36 → +2.89 (0.320) | +8.06 → +7.72 (0.442) | +13.31 → +12.07 (0.574) | +14.80 → +12.59 (0.677) | +15.48 → +12.78 (0.730) | +16.48 → +13.04 (0.797) |
| skinmu-C0.1 | −0.46 → −0.43 (0.592) | +1.59 → +1.42 (0.393) | +3.70 → +3.52 (0.474) | +6.05 → +5.77 (0.515) | +6.67 → +6.19 (0.558) | +6.93 → +6.32 (0.585) | +7.29 → +6.48 (0.625) |

### Film (21 states over the 27,000 playback radii, N = 768): E/P − 1 (percent)

| Case | Variant | Frame mean | Integrated | Strict interior (24,976–26,999) | Horizon (24,975) | Last |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| skin70-C0.1 | prescribed | +4.628 | +4.752 | +14.780 | +13.325 | +16.531 |
| | solved, raw | +4.313 | +4.921 | +12.563 | +12.081 | +13.063 |
| | solved, shape | +4.322 | +5.002 | +12.500 | +11.995 | +13.024 |
| | solved, masked | +4.179 | +4.661 | +12.257 | +11.730 | +12.829 |
| skinmu-C0.1 | prescribed | +2.125 | +2.206 | +6.645 | +6.056 | +7.292 |
| | solved, raw | +2.048 | +2.164 | +6.149 | +5.777 | +6.483 |
| | solved, shape | +2.050 | +2.193 | +6.137 | +5.755 | +6.481 |
| | solved, masked | +1.995 | +2.085 | +5.955 | +5.609 | +6.300 |
| none-C1 | prescribed | +1.489 | +1.565 | +4.579 | +4.152 | +5.040 |
| | solved, raw | +1.401 | +1.563 | +3.993 | +3.766 | +4.211 |
| | solved, shape | +1.401 | +1.556 | +3.995 | +3.770 | +4.212 |
| | solved, masked | +1.393 | +1.545 | +3.980 | +3.747 | +4.206 |

**Absolute light.**
- **Lowest value.** The solved E_new/E0 has its film minimum at 20 r_g for the skin cases (skin70 0.307, skinmu 0.392) and at 30 r_g for none-C1 (0.632). P follows within 0.001.
- **At the last frame** it is 0.797 (skin70), 0.625 (skinmu) and 1.029 (none-C1).
- **Against the frozen P0**, the solved E's frame mean is −54% (skin70), −50% (skinmu) and −26% (none-C1). This is a source-brightness change, conditional on the failed energy budget (§3), not an E/P geometry change.

**Radial shares of E light** (percent, prescribed → solved):

| Case, state | 6–8 r_g | 8–15 | 15–40 | 40–100 | ≥ 100 |
| --- | --- | --- | --- | --- | --- |
| skin70-C0.1, opening | 0.7 → 0.8 | 5.6 → 3.6 | 20.7 → 13.0 | 36.6 → 30.7 | 36.4 → 51.9 |
| skin70-C0.1, last | 26.9 → 29.9 | 53.4 → 51.1 | 17.7 → 17.0 | 1.8 → 1.8 | 0.2 → 0.2 |
| skinmu-C0.1, last | 26.0 → 32.4 | 50.9 → 46.8 | 20.2 → 17.9 | 2.6 → 2.5 | 0.4 → 0.4 |
| none-C1, last | 25.6 → 25.8 | 49.9 → 49.5 | 21.1 → 21.3 | 3.0 → 3.0 | 0.4 → 0.4 |

**Weakly modelled light.**
- **Cool region** (T_eff < 10⁴ K, inside about 6.05 r_g and beyond about 70 r_g). Its share of E light is 56–66% at the opening, falling to 0.3–1.6% from 14 r_g to the last frame. The masked variant brackets its effect: ≤ 0.23 points on the film E/P, ≤ 0.31 points on the strict interior.
- **What this means for the opening.** The opening is dominated by gas outside the continuum model in both variants, so its solved brightness is not a prediction.

### Why E/P falls: attribution at the key states (per-ray, identical geometry)

The band ratio is re-evaluated with one dependence removed for P and E alike (`tables/attrib13.json`). E/P − 1 in percent:

| Case, state | Prescribed | Solved | Angle removed (u = ½) | Doppler removed (g → mean g per 1 r_g) | Radius removed (r → 14.149) |
| --- | ---: | ---: | ---: | ---: | ---: |
| skin70-C0.1, 14 r_g | +3.369 | +2.892 | +2.772 | +2.969 | +3.319 |
| skin70-C0.1, horizon | +13.325 | +12.081 | +12.901 | +14.332 | +10.515 |
| skin70-C0.1, 1.25 r_g | +14.799 | +12.595 | +13.591 | +15.860 | +10.872 |
| skin70-C0.1, last | +16.531 | +13.063 | +14.350 | +17.294 | +11.325 |
| skinmu-C0.1, last | +7.292 | +6.483 | +6.877 | +7.613 | +6.190 |
| none-C1, last | +5.040 | +4.211 | +4.745 | +5.085 | +3.996 |

**The cause is spectral shape under Doppler boosting.**
- **Doppler.** Removing the Doppler dependence restores, and slightly exceeds, the prescribed E/P. E's extra light (over P) comes from hits with larger g, whose observed band samples longer emitted wavelengths. There the free-free spectrum falls below a blackbody at T_eff.
- **Angle.** The weaker limb darkening (b ≈ 1.5–1.75) is a secondary term: 0.3–1.3 points at the last frame.
- **Radius.** The radial dependence partly offsets the drop.

## 5. V on selected rays

`tools/science13_vray.py`, `tools/science13_vrays.py` (`vrays/vrays13.json`). These are selected rays, not a film-wide estimate.

**Method.**
- **The ray.** Each ray is re-integrated along the tracer's own path, fluid-frame path element and electron depth.
- **Two sources:**
  - the prescribed source with the tracer's own extinction (V_old, a validation of the integrator);
  - the solved local source S_ν(r, μ), with extinction (κ_ff,ν + κ_es)ρ at the local emitted frequency ν_obs/g and g³ weighting, integrated over 362.5–827.5 nm in 15 nm steps (V_new).
- **Approximation.** The source is that of independent plane-parallel local slabs, an approximation to multidimensional scattering.
- **Flat-slab check.** A straight path through one slab reproduces that slab's emergent table within 5–6e−4 (five cases).
- **Ray sets** at the horizon, 1.25 r_g and the last frame (N = 768), 56 rays per state, 168 per case:
  - the 12 brightest E rays (by w E_new);
  - the 12 brightest rays with no E hit;
  - the 8 rays whose E changes most;
  - 24 uniformly drawn lit rays (seed 1313), with a 500-sample bootstrap.
- **Validation.** V_old against the tracer's V0 agrees in set sums within 3e−5 to 2e−2. Single dim rays differ by up to 9% (skin cases) and 36% (none-C1).

V/E − 1 (percent) on identical rays, prescribed (V0/E0) → solved (V_new/E_new), with V_new/V0 and E_new/E0:

| Case | State | Brightest E | Largest change | Uniform (16–84% bootstrap) | No-hit rays: V_new/V0 |
| --- | --- | --- | --- | --- | ---: |
| skin70-C0.1 | horizon | +0.13 → +0.35 (0.781 / 0.779) | +0.48 → +1.02 | +0.64 → +0.01 (−0.70, +0.78) | 0.341 |
| skin70-C0.1 | 1.25 r_g | +0.15 → −0.23 (0.842 / 0.845) | +0.58 → +1.42 | +1.50 → +1.07 (+0.13, +2.11) | 0.338 |
| skin70-C0.1 | last | +0.19 → −0.07 (0.906 / 0.909) | +0.73 → +1.82 | +0.62 → +0.13 (−0.34, +0.54) | 0.384 |
| skinmu-C0.1 | horizon | +1.20 → +2.33 (0.641 / 0.634) | +4.52 → +7.02 | +5.85 → +6.69 (+5.25, +8.79) | 0.420 |
| skinmu-C0.1 | 1.25 r_g | +1.28 → +1.69 (0.696 / 0.694) | +5.36 → +8.75 | +14.77 → +12.17 (+8.95, +16.56) | 0.406 |
| skinmu-C0.1 | last | +1.25 → +1.32 (0.764 / 0.763) | +2.90 → +3.58 | +9.42 → +6.14 (+4.01, +8.76) | 0.427 |
| none-C1 | horizon | +0.02 → +0.05 (0.991 / 0.991) | +0.08 → +0.18 | +0.17 → +0.13 (−0.18, +0.47) | 0.789 |
| none-C1 | 1.25 r_g | +0.02 → −0.15 (1.054 / 1.055) | +0.12 → +0.06 | +0.01 → +0.06 (−0.30, +0.37) | 0.803 |
| none-C1 | last | +0.02 → −0.06 (1.109 / 1.110) | +0.20 → +0.30 | +0.04 → +0.16 (−0.10, +0.37) | 0.851 |

**Reading.**
- **Rays that hit E.** The solved source changes V and E almost identically: V_new/V0 equals E_new/E0 within 0.01–0.02. So the relative accuracy of E against V is preserved to about a point or better in the skin70 and control sets.
  - The skinmu sets stay V-dominated, with V/E residuals of +1 to +12% before and after.
  - The rays whose E changes most shift by +0.5 to +3.4 points.
- **Rays with no E hit.** Their solved V keeps only 0.34–0.43 of the prescribed value in the skin cases and 0.79–0.85 in the control. The low-density gas above and beside the photosphere emits far less than a blackbody at T_eff.
  - This light is part of V's excess over E. The solved source should therefore shrink, not enlarge, the film-wide V − E residual.
  - Measuring that needs a film-wide spectral V, which was not done here.
- **The clamped first pass** reported skin70 V/E at the last frame as +6.6% (uniform). That came from the clamped g range and the 5,000 nm table limit, which zeroed the source beyond it. It is superseded.

## 6. Display (RTX 3050)

**Run.** `tools/science08/replay08.py` (unchanged) on the /13 maps, `display/science08-20261221-170845`, 3 min 06 s for four states and 13 kinds.
- **Device:** GL_RENDERER `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, driver 3.3.0 NVIDIA 576.28; I6 look, sRGB/BT.709, the per-R exposure path. Peak process memory 1,276 MiB. Two single-threaded CPU ray jobs ran during the replay, so its wall time is not a clean benchmark.
- **Maps** (`tools/science13_maps.py`, tracer `atm13` with `mapx=1`). Each P and E subpixel carries its own prescribed band values and hit radius. The solved channels are the tracer's channel values times the per-channel XYZ band ratio at (r, u, g), averaged 2 × 2.
  - Coverage is identical by construction: the E coverage change is 0.0 for every structure and state.
  - The maps' absolute control agrees within 0.45–0.82% in sum.
- **Kinds:** P; the base E and V; E with the prescribed and solved source for f = 0.7 C = 1, skin70 C = 0.1 and skinmu C = 0.1; and P with each solved source.
- **States:** the opening (300 r_g), the horizon, 1.25 r_g and the last frame.

**Controls.**
- The original, plane, E and V frames equal the /12 run's to 0 codes at the horizon, 1.25 r_g and the last frame. /12 had no opening state.
- The display's E/P agrees with the CPU film within 0.02 points: skin70 at the last frame is +16.55 → +13.07 against the CPU's +16.53 → +13.06.

**Linear light (maps):** E/P − 1 (percent), prescribed → solved, and E_new/E_old.

| State | f = 0.7, C = 1 | skin70, C = 0.1 | skinmu, C = 0.1 |
| --- | --- | --- | --- |
| opening | −1.18 → −1.12 (0.698) | −0.89 → −0.80 (0.481) | −0.46 → −0.43 (0.592) |
| horizon | +14.03 → +12.76 (0.793) | +13.32 → +12.08 (0.574) | +6.05 → +5.77 (0.515) |
| 1.25 r_g | +15.62 → +13.63 (0.865) | +14.80 → +12.59 (0.677) | +6.67 → +6.18 (0.558) |
| last | +17.62 → +14.58 (0.946) | +16.55 → +13.07 (0.797) | +7.29 → +6.48 (0.625) |

**Chromaticity.** The light-weighted mean (x, y) of E is redder with the solved spectra: at the last frame skin70 moves from (0.2442, 0.2403) to (0.2508, 0.2494), f = 0.7 to (0.2478, 0.2452) and skinmu to (0.2494, 0.2470). P moves with E within 0.0003, so the colour change is a source effect, not E/P geometry.

**Matched pairs.** Fraction of the sphere over 1 / 3 / 10 RGB16/257 maximum-channel codes (percent), with mean and max (codes):

| Pair | Opening | Horizon | 1.25 r_g | Last |
| --- | --- | --- | --- | --- |
| E f = 0.7: solved vs prescribed | 5.42 / 5.22 / 0.98 | 10.73 / 10.17 / 8.25 | 7.05 / 6.33 / 4.55 | 4.67 / 4.04 / 2.94 (0.65, 32) |
| E skin70: solved vs prescribed | 5.42 / 5.39 / 2.16 | 11.11 / 10.27 / 9.52 | 7.47 / 6.68 / 5.87 | 4.93 / 4.18 / 3.55 (1.18, 68) |
| E skinmu: solved vs prescribed | 5.43 / 5.39 / 1.40 | 10.80 / 9.96 / 8.97 | 7.21 / 6.33 / 5.59 | 4.91 / 3.88 / 3.27 (1.02, 61) |
| P with the skin70 spectra vs P | 5.43 / 5.40 / 2.18 | 10.36 / 9.55 / 8.69 | 6.48 / 5.81 / 4.95 | 3.68 / 3.07 / 2.51 (0.84, 67) |
| E solved: skin70 vs f = 0.7 | 5.48 / 3.40 / 0.76 | 10.74 / 9.81 / 8.45 | 7.15 / 6.40 / 5.02 | 4.76 / 4.21 / 2.80 (0.67, 122) |
| E prescribed: skin70 vs f = 0.7 | 0.13 / 0.10 / 0.03 | 4.54 / 1.33 / 0.32 | 3.19 / 1.19 / 0.25 | 2.43 / 1.04 / 0.31 (0.18, 114) |
| E solved: skinmu vs skin70 | 5.46 / 2.47 / 0.41 | 9.96 / 8.84 / 3.19 | 6.93 / 5.86 / 2.54 | 5.20 / 4.05 / 1.92 (0.64, 227) |
| E prescribed: skinmu vs skin70 | 0.83 / 0.13 / 0.03 | 8.01 / 4.30 / 2.35 | 5.81 / 3.66 / 1.69 | 4.05 / 2.98 / 1.33 (0.67, 197) |

**Location.**
- At the last frame the skin70 spectral change lies entirely in the disk band below and beside the hole. Within each face, over 10 codes: down 8.75%, left 6.53%, right 5.17%, up 0.82%. Front, back and the forward 100° window are 0.00%.
- At the horizon the forward window has 10.07%.

**Spectral against structural.**
- **The spectra matter more than the structure.** Switching to the solved spectra changes 3–10% of the sphere by more than 10 codes. That is 10–30 times the change between the uniform and skin prescribed E images (0.25–0.32%).
- **Structural differences are larger once the source follows the structure:** skin70 against f = 0.7 E reaches 2.8–8.4%.
- **What drives the change.** The 3-code and 10-code areas are dominated by a fairly uniform dimming and reddening of the disk (mean 0.6–3.8 codes), not by local peaks.
- **Scope.** These are still-image results. No motion or headset judgment is made.

Sheets: `analysis/views-*.png` (down, left, right, front 100°, front 40°, with heat maps). Compact lossless RGB16 for the last frame and 1.25 r_g: `analysis/compact-rgb16-*.npz`, round trip exact.

## 7. What is robust, what fails, and E against V

**Robust (within the tested structures):**
- **The sign and approximate size of E's error against P.** The solved spectra lower E/P − 1 in every case and state inside 14 r_g. The three variants (raw, flux-normalised and cool-masked) agree within 0.35 points, and the absolute control closes within 1.2%. The prescribed-source E/P conclusions survive with a relative uncertainty of roughly 10–20% inside the horizon: skin70 strict interior +14.78% against +12.26% to +12.56%.
- **The film means move by at most 0.32 points.** The /12 conditional E/P range (+1.4 to +7.6% film mean) stands to that precision.
- **E against V on matched rays.** When E is hit, the source change is common to V and E. The relative accuracy of E against V is preserved to about a point for optical-depth support and the control.
- **Display location.** The spectral change is confined to the disk band and does not alter coverage.

**Fails energy closure (conditional on the fixed /12 temperature):**
- Every solved spectrum: the free-free C = 1 excess (+36–40%), the reduced-column deficits, and the heating mismatch (median 0.39–1.00 of F0/m0, with maxima of 47–68 near the thermalisation layer).
- Hence every absolute brightness (E_new/E0 0.31–1.03), every colour shift (Δx up to +0.009), and the masked opening, where 56–66% of the light comes from T_eff < 10⁴ K.

**What can be trusted about E against V:**
- **Trusted:** the matched-ray statement above, and the /12 V/E film values for optical-depth support (≤ 0.26% film, ≤ 1.1% last frame), since the source change is common.
- **Not trusted:** a film-wide V/E under the solved source. Selected rays show V's no-hit light falling to 0.34–0.43, which would reduce V's excess, but sparse rays are not extrapolated to a film bound.
- **The column-fraction case** (skinmu) remains V-dominated: E is inaccurate there under either source.

**What the physics allows as a film reference.**
- **Use E as the reference for geometry and relative light, with a stated spectral uncertainty:** E/P interior ±3.5 points, film mean ±0.3 points.
- **Keep the prescribed blackbody as a labelled artistic source.** It is neither confirmed nor replaced: the solved spectra are not energy-consistent, and a diluted blackbody does not represent them.
- **Do not adopt a colour factor**, imported or fitted.

## 8. Next consequential I9 decision (not started)

**Decision needed:** whether to solve an energy-conserving temperature structure before using any spectral source in the film.

- **The case for it.** Every solved spectrum here fails the energy budget by 6–88% because T(m) is the /12 grey diffusion profile.
  - With free-free absorption, radiative equilibrium would cool the deep layers that over-emit ultraviolet at C = 1, and heat the reduced columns that cannot radiate F0.
  - Both change the optical colour and the Doppler-sampled band ratio that moves E/P.
- **The natural next step** is an LTE radiative-equilibrium iteration (Unsöld–Lucy or accelerated lambda iteration) with the same free-free + electron-scattering opacity on the existing density columns. That would answer:
  - whether F_bol → F0 at the emitting radii;
  - how the band ratio and limb law change;
  - whether the E/P drop of 0.8–3.5 points inside the horizon persists.
- **Out of scope until then:** bound-free edges, Comptonisation and the cool annuli, each flagged here.
- **The alternative** is to accept the prescribed source as an artistic choice and close I9 on geometry alone. That forgoes any claim about colour or absolute brightness.

Not started; /13 stops here.

## 9. Regression

On the committed sources `f98bd75`, run alone apart from the temporal02 rerun noted below (`regression/`):
- **CPU suite:** 368 passed, 84 skipped, 7 warnings (9 min 50 s). This is /12's 359 plus the 9 new tests in `tests/test_science13.py`: opacity units and the low-frequency limit; analytic, linear-source, Milne and flux-constancy transfer checks; the Doppler-range coverage guard; the reviewer f70-C1 row; `atm13` equal to `atm12` bit for bit without `mapx`; and the /12 clarification values.
- **Process-isolated GL suite:** 452 passed in 53 files, every file exit 0, no native crashes (31 min).
- **Conventional one-process GL:** not run. Commit headroom was 10.65 GiB and the suite needs about 16.7; all its tests ran isolated.
- **Freezes:** all eleven exact (science01–04, journey01–04, temporal01–03).
  - temporal02's in-run attempt failed with a `MemoryError` in the ffmpeg reader thread, with about 2.9 GiB of virtual memory free. That is a resource failure, not a mismatch.
  - The hung process (the freeze and its ffmpeg) was stopped. Rerun alone with 11.46 GiB free, it verified exact.
  - Both logs are kept: `freeze-temporal02-memoryerror.log` and `freeze-temporal02.log`.
- **Sources:** unchanged during the run (HEAD `f98bd75` before and after, no uncommitted sources).
- **After the regression:** only the packaging files `tools/science13_bundle.py` (superseded images kept local) and `tools/science13/reconstruct.py` (energy check on the full depth grid) changed. Neither is imported by the tests. `tests/test_science13.py` was rerun on them: 9 passed. The bundle check lists them as changed since the regression.

## 10. Performance and resources

CPU: the laptop's 14 logical threads; GPU: RTX 3050 4 GB Laptop (GL_RENDERER above). These are offline throughputs, not frame intervals.

| Job | Time | Notes |
| --- | --- | --- |
| One /12 structure (3,000 points, single-threaded BLAS) | about 30 s | the first attempt with oversubscribed BLAS took 15 min per radius and was stopped |
| Depth survey (16 combinations × 10 annuli, grey and 4 free-free wavelengths) | several hours, not timed separately | single-threaded, sharing the CPU with the other jobs |
| Reviewer table (4 cases × 7 resolutions) and spectra (5 cases, 120 frequencies) | not timed separately | single-threaded, alongside other jobs |
| Source tables (39 radii × 110 wavelengths × 16 angles) | 13–17 min per structure | 4 in parallel, one thread each |
| Band tables (301 ln g × 16 u, plus the control) | under 10 s per structure | |
| Screen, 4 cases × 7 states, N = 384 | 3 min | |
| Film, 3 cases × 21 states, N = 768, with ray files | 19 min | concurrent with the map bake |
| Spectral V | about 3 s per ray (16,384 samples × 32 wavelengths); 168 rays per case in 10–15 min | |
| Map bake (3 variants × 4 states, 2,048 × 1,024 × 4 subpixels) | 477 s tracing in all (9–60 s per state) | |
| RTX replay, 4 states × 13 kinds | 3 min 06 s; peak process memory 1,276 MiB | two single-threaded CPU jobs ran alongside, so not a clean timing |
| skinmu refinement (N = 1536, orbit, transfer, 41 states) | not timed separately | per-state times in `cpu/refine.log` |

No GPU timing was taken for the production path, which is unchanged. Disk: 44 GB free on C: after the runs (above the 40 GiB cleanup threshold). The /13 render folder holds about 0.9 GB, including the preserved first pass.

## 11. Reproducibility, files and rollback

**New sources** (nothing existing is modified except requirements.md and the records):
- *Tracer:* `tools/science13/atmosphere13.cpp`, `atmosphere13_win.cpp`, `build.bat`, `.gitignore` (the `atm13` tracer, which is `atm12` plus `mapx=1`).
- *Atmosphere and transfer:* `tools/science13_atmos.py`, `science13_transfer.py`, `science13_source.py`.
- *Film and rays:* `science13_film.py`, `science13_attrib.py`, `science13_vray.py`, `science13_vrays.py`, `science13_analysis.py`.
- *Display:* `science13_maps.py`, `science13_display.py`.
- *Clarifications and bundle:* `science13_clarifications.py`, `science13_bundle.py`.
- *Scripts and documentation:* `tools/science13/film.sh`, `skinmu-refine.sh`, `README.md`, `reconstruct.py`, `tools/data/science13/BUNDLE-README.txt`.
- *Tests and docs:* `tests/test_science13.py`, `docs/SCIENCE-01-13.md`, `docs/SCIENCE-01-12-clarifications.md`.

**Commands.** See [tools/science13/README.md](../tools/science13/README.md). The RTX run:

```sh
python -I tools/science08/replay08.py --repo . --data renders/refinements/SCIENCE-01/13/maps/data --out renders/refinements/SCIENCE-01/13/display
python tools/science13_display.py renders/refinements/SCIENCE-01/13/display/science08-20261221-170845 renders/refinements/SCIENCE-01/12/display/science08-20261221-114947 renders/refinements/SCIENCE-01/13/maps renders/refinements/SCIENCE-01/13/analysis
```

**Artifacts.** In `renders/refinements/SCIENCE-01/13/`:

| Folder | Contents |
| --- | --- |
| `clarifications/` | /12 review values |
| `depths/` | depth survey |
| `transfer/` | benchmarks, spectra, energy |
| `source/` | tables (local) |
| `cpu/screen/`, `cpu/film/`, `cpu/refine/` | screen, film and skinmu refinement |
| `tables/` | film13.json, held13.json, attrib13.json |
| `vrays/` | selected-ray V |
| `maps/`, `display/`, `analysis/` | display maps, RTX run and analysis |
| `*-g4/` | the superseded first pass |

**Bundle check** (`tools/science13_bundle.py`): 51.1 MiB, 194 entries; CRC OK; no duplicates; the report and the /12 clarifications identical to `docs/`; no local paths; the patch applies to a clean export of `74e505e`; sources equal those hashed for the regression except the two packaging files noted in §9; both compact RGB16 checkpoints decode exactly; `reconstruct.py` runs after clean extraction (exit 0, `reconstruct-check.txt`). 583 large or superseded files stay local, listed with SHA-256 in `local-files.json`.

**Rollback.** /13 adds analysis tools only. `git checkout 74e505e` (or deleting the new files) restores the accepted /12 state. No production file, preset, shader or default changed, and the eleven freezes are unchanged.

## 12. Assumptions and limitations

- **Physics.** Fixed /12 grey temperature and density with LTE thermal emission: no radiative equilibrium and no non-LTE. Fully ionised H/He free-free with Gaunt factor 1, coherent isotropic electron scattering, no Comptonisation, bound-free edges, lines or metals. κ_es and the molecular weight are kept from /12.
- **Cool annuli** (T_eff < 10⁴ K) lie outside the continuum model. They are masked and bounded, and dominate the opening.
- **Interpolation.** The band ratio is interpolated in (ln r, u, ln g) from 33 solved radii. Withheld radii agree within 0.17–1.5%, except 6.05 r_g (cool, 68–71%). Single-ray absolute control deviations reach 0.8–0.9 at steep edges, while sums close within 1.2%.
- **Local slabs.** Independent plane-parallel slabs per radius: no radial transport, irradiation or multidimensional scattering. V uses the local slab source along curved rays.
- **V coverage.** 56 selected rays per state at three states per case. These are representative ray sets with bootstrap errors on the uniform set, not a film-wide estimate.
- **Scope of the structures.** Only the tested structures (none-C1, f70-C1, skin70-C0.1, skinmu-C0.1; f70-C0.04 at 14.149 r_g only) are covered.
- **Display.** Still images only: no motion, temporal or headset judgment.
- **Superseded results.** The first-pass clamped g range: its outputs are kept as `*-g4/` and must not be cited.
