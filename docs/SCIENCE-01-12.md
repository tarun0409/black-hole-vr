# SCIENCE-01/12 · Can the disk column and support be constrained together?

Analysis only. Production, presets, shaders, the thin C200 plane P, combination `65a8995d90f64873`, master and Phase 6 are unchanged. Nothing is pushed or published. Branch `science-01-iteration-12` from the completed /11 tip `95f0571`. Brief: `renders/refinements/SCIENCE-01/12/brief/SCIENCE-01-12-Codex.md` (verbatim in requirements.md).

## Decision

| Question | Answer | Evidence |
| --- | --- | --- |
| Numerical correction | The /11 row blending lost or double-counted column (g(0) down to 0.921 at the inner edge, 0.967 in the radial transition). The new anchored blending conserves it exactly. The error was optically hidden: photosphere heights within 0.007 H, film ≤ 1e−5 points, stills ≤ 0.1 code. /11 results stand. | §2 |
| Column (C = 1 → 0.1 → 0.04), support in absolute optical depth | Small: z1 −0.02 to −0.20 H. Last-frame E/P −0.09 to −0.59 points and V/E +0.09 to +0.30 points; film means ≤ 0.16 (E/P) and ≤ 0.05 (V/E) points. Inner-only reduction smaller still. | §4–5 |
| Support distribution | Decisive. At C = 1, uniform against skin gives last-frame V/E +0.34% against +1.01%. Attaching the same skin law to the column fraction at C = 0.1 drops the photosphere to 1.5 H, E/P by 9.3 points, and raises V/E to +8.98% (film +2.17%). | §4–5 |
| Film reference | E is adequate conditionally: support acting in optical depth, a stated photosphere height, any C in 0.04–1. Then V/E ≤ 0.26% (film) and ≤ 1.11% (last frame). | §7 |
| Interior | Selective V is needed for shelf-like atmospheres: skin support +0.8–0.9% (strict interior), column-fraction support +7.7%, old Gaussian tail +4.2%. | §5, §7 |
| Display, last frame | V vs E over 10 codes: 0.15–0.19% (uniform), 0.28–0.29% (skin), 1.49% (column-fraction), 1.66% (old Gaussian). Large local peaks are mostly coverage changes. | §6 |
| Calibration | Not available. Jiang et al. 2019 is free in full text but publishes no inner profiles. Its optical depth is a Rosseland polar path, steady only inside ~15 r_g, with the photosphere at ~6° (≈ 14 H here). | §3 |

**Conclusions.**
- **Unconstrained, so a conditional range.** The support level and its distribution remain unconstrained. Keep the conditional range: E/P from +1.4% to +7.6% as a film mean over the tested heights; V/E ≤ 0.26% (film) for optical-depth support, up to +2.2% for column-fraction support.
- **The missing measurement.** The vertical profile of the net non-thermal force through τ_es ≈ 0.1–100 at 8–40 r_g, with the column it acts on, for scenario-B parameters.
- **Stop the force-law sweeps.** Further sweeps add no constraint.
- **Next I9 question** (not started): the validity of the prescribed thermal source in the atmosphere where E forms (§8).

**Checks.** CPU 359 passed, 84 skipped; process-isolated GL 443 passed in 52 files, no native crashes; all eleven freezes exact; sources unchanged during the run. The RTX 3050 controls equal /11 to 0 codes. Review bundle: `renders/refinements/SCIENCE-01/12/independent-review.zip`.

## 1. /11 independent review: recorded clarifications

The review accepted the /10 clarifications and /11 as a conditional study. The reviewer's independent checks are recorded separately from the local regression in [SCIENCE-01-11-clarifications.md](SCIENCE-01-11-clarifications.md):
- 248 archive entries, the report, clarifications and brief, and the 26 final manifest hashes;
- the 27,000 playback radii, the survey reductions and both RGB16 checkpoints;
- a higher-order collocation solve that recovered 42 depth-one heights within 3e−6 H.

The local recomputation (`tools/science12_clarifications.py`, `clarifications/clarifications11.json`) reproduces every value:
- **f70 against hg70.** Their E pixels are identical. Their V images differ by more than 10 codes on 1.51874% of the final sphere and 1.01277% at 1.25 r_g.
- **Last-frame 100(V/E − 1).** +0.34327% (f70), +1.00822% (skm70) and +5.95240% (hg70). hg70 stays a diagnostic; skm70 leaves seven inner rows unmatched.
- **skm70 density slope.** d ln ρ/d(z/H) is positive near τ_es = 1 on all 60 rows in 8–40 r_g. It spans 0.61–0.65 H in height and τ_es 0.49–3.1, at most 4.0 per H, and holds ≤ 0.11% of the half column. This is a warning, not a growth rate.
- **Correction.** One-way shooting amplification does not imply exponential physical sensitivity, and the /11 inference is withdrawn. At 14.14945 r_g and f = 0.70, d(z1/H)/df = 11.1922 for a uniform perturbation and 2.0383 per unit amplitude of δf[1 − exp(−(τ_es/50)²)] at depth. Both are converged in step (±1e−4, ±5e−5, ±2.5e−5) and are local derivatives.

## 2. The column inconsistency in the /11 blending, and its correction

**The defect.**
- **How the clamp loses or double-counts column.** /11's aligned blending (`vblend=1`) shifts each bracketing row to align its depth-one height and clamps negative s at zero. A row shifted upward then starts above its own midplane. Its g stays below 1 at s = 0, so column is lost. Below a clamp, g is held at its midplane value while k stays positive, so column is double-counted.
- **The reviewer's values reproduce on the actual .vprof tables**, including the finite tail (`tools/science12_interp.py`, `interp/probes.json`):

  | Case | r (r_g) | g(0) | ∫ k ds | τ_es on E |
  | --- | ---: | ---: | ---: | ---: |
  | f70-in40w20 | 46.107128 | 0.966910 | 1.005661 | 1.0000 |
  | f70 | 8.110104 | 0.997912 | 0.999570 | 1.0000 |
  | skm70 | 8.110104 | 0.993077 | 0.998573 | 1.0000 |

- **Over all intervals in 6–200 r_g.** The aligned g(0) ranges 0.9214–1 and ∫ k ds 0.979–1.006. The worst case is the first rows past the inner edge (6.0002 r_g, where τ0 crosses 1 and the face height vanishes).
- **What feeds the transfer.** g sets the vertical depth, and with it the attenuation and the source S ∝ (1 + b τ_v). k sets the extinction per step and the skin split, and the face sets E.

**The correction.** `vblend=2` in `tools/science12/atmosphere12.cpp` (`atm12`), mirrored in `tools/science12_interp.py` and the independent reference `tools/science12_reference.py`.
- **The map.** Each row's coordinate is mapped monotonically with both the midplane and the depth-one height anchored: s_j = s + (f_j − F)(3u² − 2u³) with u = s/F below the face (C1, derivative 1 at both anchors), or s_j = s f_j/F where that would not be monotone (f_j < F/3). Above the face it is a pure shift.
- **Exact properties.** The mapping derivative multiplies k, and τ0 g and τ0 k are blended with τ0 weights. So g(0) = 1, k = −dg/ds and τ_es(E) = 1 exactly.
- **Rows without a face** (τ0 ≤ 1) keep s_j = s. The column is preserved there and the E surface is marked missing by the tracer's unchanged face test. The boundary treatment is unchanged and tracked separately.
- **Verification.**
  - g(0) = 1 and ∫ k ds = 1 to 1e−6 on every interval and table.
  - Without `vblend=2`, `atm12` reproduces `atm11` bit for bit (test).
  - It agrees with the independent reference on lit rays within about 2e−4. The exceptions are a dim grazing ray at production step (−6%, which converges to the reference at the finer step) and two 1e−287 underflows.
  - On a synthetic table with a skin moving between rows, column and τ(E) hold while the /11 map loses 2–3% (test).

**Direct off-grid check.** Vertical solves at 15 interval midpoints per case, independent of the interpolator, use the one-zone H and τ0 interpolated as the tracer does. They cover the inner edge, the τ0 = 1 crossing, smooth rows, the radial transition and the outer edge.
- **Height errors.** At τ_es = 0.01, 0.1, 1 and 10, the anchored and aligned maps agree with the direct solves within ≤ 0.007 H everywhere except the first two intervals past the inner edge (≤ 0.019 H, from linear face interpolation where H grows 30% per row). The anchored and aligned heights are identical there, because their difference is confined to the deep column.
- **The /10 fixed blending** (kept as a control) errs by up to 0.165 H in the radial transition (τ_es on E up to 47).
- **One exception is not an interpolation error.** At 6.000148 r_g, skm70's direct solve differs by 0.53 H at τ = 0.01 in every mode, because the per-row f_skin is itself interpolated between unmatched rows.

**Effect on the image at C = 1** (common rays, N = 768, 21 states; paired against the /11 per-ray files):
| Case | against (/11) | V/E−1 fm | interior | last | E/P−1 fm | last |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| none-C1 | 11-f0b | -0.000001 | -0.000001 | -0.000001 | +0.000000 | +0.000000 |
| f70-C1 | 11-f70 | -0.000000 | -0.000001 | -0.000001 | +0.000000 | +0.000000 |
| skin70-C1 | 11-skin70-t10 | +0.000006 | +0.000006 | +0.000005 | +0.000000 | +0.000000 |
| skm70-C1 | 11-skm70 | -0.000002 | -0.000003 | -0.000003 | +0.000000 | +0.000000 |
| f70in-C1 | 11-f70-in40w20 | +0.000001 | -0.000001 | -0.000001 | +0.000000 | +0.000000 |

Paired per-ray changes of V at every state are ≈ 1e−8 of P (survey logs). The /12 E and V stills for f = 0.7 at C = 1 equal /11's to ≤ 0.1 code at the last frame and 1.25 r_g.

The column error was real but optically hidden. It sits at τ_es ≫ 10, below every E hit and behind any line of sight that matters. No /11 result changes. Anchored blending is used for all /12 cases; /11 blending remains a named control.

## 3. Are the published observables comparable?

**Search bounds.** Full-text checks covered:
- Jiang, Blaes, Stone & Davis 2019 (ApJ 885, 144; arXiv:1904.01674 v1, the only version). The published HTML is free on the journal page and was read in full: Sections 2, 3.1–3.6, 4 and 5, and the captions of Figs. 1–12. The arXiv HTML was truncated and its PDF did not yield text.
- Jiang, Blaes, Kaul & Zhang 2025 (arXiv:2505.09671), already read in /11, which resolves 50–500 r_g only.

The supplied leads were the brief's figure and section pointers. No inner-radius profiles, tables or machine-readable data were found; the only supplementary file is Table 1 (initial-torus averages). The paper has no data-availability statement. Values below are as stated in the text, not read off plots.

| Quantity | Jiang et al. 2019 (AGN0.07) | Scenario B (/10–/12) |
| --- | --- | --- |
| Mass | 5e8 M_sun | 1e9 M_sun |
| Gravity | Paczyński–Wiita potential −GM/(r − 2r_g) | Schwarzschild orbits; Newtonian vertical Q (relativistic tested) |
| Ṁ convention | Ṁ_Edd = 10 L_Edd/c² (efficiency 0.1); runs at 0.07 (measured 7%) and 0.2 (measured 22%, also quoted 26%) | L = 0.03 L_Edd with η = 1 − E(6) = 0.0572, so Ṁ = 0.0525 · 10 L_Edd/c² (verified: 0.05246) |
| Radiative efficiency | about 1.4% inside 10 r_g (AGN0.07) | 5.72% (Novikov–Thorne) |
| Steady region | Ṁ constant inside about 15 r_g (AGN0.07) and 13 r_g (AGN0.2) | 6–200 r_g by construction |
| Averaging | time and azimuth (2-D maps, Figs. 3 and 10), time and shell (radial profiles) | static |
| Height definitions | photosphere where the polar Rosseland depth to the axis is 1 (Fig. 3); α-disk H = κ_s Ṁ/(4πc) \|d ln Ω/d ln r\| (H/r_g ≈ 1.1 at 7%) | one-zone H (mean height of the half column); τ_es = 1 surface E; RMS height |
| Optical depth | κ_R Σ/2 midplane-to-axis along polar angle (Fig. 6), Rosseland = absorption + scattering (OPAL, solar), plus √(κ_s κ_a) Σ/2 | vertical electron depth at fixed cylindrical radius, one-sided τ0 = κ_es Σ/2 |
| Column | Σ (two-sided by the Σ/2 convention); about 10× below the α-disk value at the same Ṁ (their comparator) | one-zone α-disk column, one-sided m0 |
| Pressure regime | P_g < 0.1% of P_r and P_B; P_r ≳ P_B but the support is the (mostly turbulent) magnetic pressure gradient; radiation flux ≲ 5% of critical | radiation dominated, Γ ≈ 0.99 at 8–40 r_g; support by added force fraction only |
| Photosphere | about 6° from the midplane at 10 r_g (Fig. 9: θ = 1.47 at 10 r_g, 1.67 at 13 r_g in one snapshot); ρ ≈ 1e−13 g cm⁻³ there | 0.5° (no extra support) to 2.0° (f = 0.7) at 10–14 r_g (path diagnostic below) |

**Path diagnostic** (`tools/science12_path.py`, `path/`). The electron depth integrated midplane-to-axis along polar angle at fixed spherical radius r, through the /12 tables (R = r sin θ, z = r cos θ, path element r dθ), is labelled a geometry diagnostic only.
- **Our thin disk.** It equals the vertical τ0 to three digits: 2,730 at 10 r_g and 2,390 at 14 r_g at C = 1, scaling with C. The τ = 1 polar angle is 0.5–0.7° with no support and 1.5–2.1° at f = 0.7 between 10 and 40 r_g.
- **The ratio.** AGN0.07's Rosseland depth of about 100 at 14 r_g, which includes absorption, is 0.042 of our 2,390. Its about 2 at 6 r_g has no counterpart here, since the model has no gas inside the ISCO and τ0 → 0 at 6 r_g.
- **Why the ratio is not a column multiplier.** Mass, accretion rate, efficiency, opacity and the simulations' own column all differ, and the simulated disk is geometrically different. Its photosphere at about 6° (z ≈ 0.105 r, about 14 H here at 10 r_g) lies far above any fixed-column force law tested (f = 0.8 gives 5.1 H). It is the result of a magnetically puffed disk with a redistributed column, not of a scaled one-zone column. The authors' factor of about ten uses their own α-disk comparator.
- **What can be used.** Only the order of magnitude: published inner-disk columns can lie 10–25× below the one-zone value. So C = 0.1 and 0.04 are tested as stress cases, not as a calibration. No force fraction is inferred from pressure ratios, plotted scale heights or α.

**Conclusion.** The published observables cannot select E or the density gradient around it for scenario B. The access is complete (free full text), but the quantities differ in definition (Rosseland polar path against vertical electron depth), in domain (steady only inside about 15 r_g) and in physics (column, magnetic geometry).

## 4. Column and support, isolated

**Model** (`tools/science12_column.py`; `column/column_check.json`, `column_profiles.csv`).
- **What changes.** The one-sided column m0 and τ0 are multiplied by C. F0, Q, the one-zone H, κ_es, the heating F/F0 = 1 − μ and the source b = 2.06 are held, so Γ is unchanged. The grey temperature, ε, the hydrostatic solution, density, extinction and depth-one heights all follow from Cτ0, solved by relaxation.
- **Laws.** None; uniform f = 0.70; skin70-t10, f = 0.70/[1 + (τ_es/10)²] in absolute depth; and the control skin70-mu, the same C = 1 law held at fixed fractional column μ.
- **Limits.** Steady accretion at the reduced column, the heating law and thermalisation are not re-derived. Brightness is not tuned.

**Independent check at 14.14945 r_g (τ0 = 2397.24).** z1/H reproduces the review to six decimals:

| Support | C = 1 | C = 0.3 | C = 0.1 | C = 0.04 |
| --- | ---: | ---: | ---: | ---: |
| none | 1.062269 | 1.042096 | 1.022860 | 1.004043 |
| uniform 0.70 | 3.423589 | 3.386392 | 3.348383 | 3.307102 |
| skin70-t10 | 3.240399 | 3.237381 | 3.228746 | 3.209233 |
| skin70-mu (control) | 3.240399 | 2.690257 | 1.529152 | 1.100785 |

**At 8–40 r_g** (all ten annuli in the json; residuals ≤ 2e−12; mesh n = 3,000/6,000/12,000 and top τ = 1e−8/1e−12 change z1 by ≤ 1.4e−6 H at C = 1 and 0.04):

| Case | τ0 | z1/H | RMS (H) | d ln ρ/d(z/H) at τ = 1 | τ_es above 2 H | inverted column | τ* midplane |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C = 1, none | 2397–5030 | 1.062–1.155 | 0.58–0.59 | −102.7 to −71.4 | 0 | 0.0000 | 22–90 |
| C = 1, f70 | 2397–5030 | 3.424–3.557 | 1.91–1.92 | -47.8–-34.3 | 955–1.99e+03 | 0.0000 | 22–90 |
| C = 1, skin70-t10 | 2397–5030 | 3.207–3.240 | 0.59–0.60 | 1.3–4.1 | 6.19–6.27 | 0.0011 | 22–90 |
| C = 0.3, none | 719–1509 | 1.042–1.114 | 0.58–0.58 | -72.3–-54.1 | 0–0 | 0.0000 | 6.2–25 |
| C = 0.3, f70 | 719–1509 | 3.386–3.485 | 1.91–1.92 | -31.9–-25.2 | 286–596 | 0.0000 | 6.2–25 |
| C = 0.3, skin70-t10 | 719–1509 | 3.206–3.237 | 0.62–0.65 | 1.3–4.0 | 6.16–6.21 | 0.0037 | 6.2–25 |
| C = 0.3, skin70-mu | 719–1509 | 2.663–2.690 | 0.59–0.60 | -0.1–-0.1 | 1.85–1.88 | 0.0011 | 6.2–25 |
| C = 0.1, none | 240–503 | 1.023–1.079 | 0.58–0.58 | -48.0–-39.5 | 0–0 | 0.0000 | 1.9–7.8 |
| C = 0.1, f70 | 240–503 | 3.348–3.420 | 1.91–1.92 | -20.6–-17.5 | 95.5–198 | 0.0000 | 1.9–7.8 |
| C = 0.1, skin70-t10 | 240–503 | 3.201–3.229 | 0.67–0.76 | 1.3–3.7 | 6.02–6.11 | 0.0109 | 1.9–7.8 |
| C = 0.1, skin70-mu | 240–503 | 1.522–1.529 | 0.59–0.60 | -2.7–-2.5 | 0.617–0.627 | 0.0011 | 1.9–7.8 |
| C = 0.04, none | 96–201 | 1.004–1.049 | 0.58–0.58 | -32.9–-25.5 | 0–0 | 0.0000 | 0.72–2.9 |
| C = 0.04, f70 | 96–201 | 3.307–3.361 | 1.90–1.92 | -13.3–-7.9 | 38.2–79.3 | 0.0046 | 0.72–2.9 |
| C = 0.04, skin70-t10 | 96–201 | 3.190–3.212 | 0.78–0.94 | 1.3–3.2 | 5.65–5.92 | 0.0266 | 0.72–2.9 |
| C = 0.04, skin70-mu | 96–201 | 1.101–1.128 | 0.59–0.60 | -19.2–-14.6 | 0.247–0.251 | 0.0011 | 0.72–2.9 |

**Reading the table.**
- **At fixed support, the column barely moves E's height.**
  - From C = 1 to 0.04, z1 changes by −0.06 to −0.11 H for no support (−5.5 to −9.2%), −0.12 to −0.20 H for uniform support (−3.4 to −5.5%) and −0.015 to −0.031 H for the skin law (−0.5 to −1.0%). That is ≤ 0.053 r_g at 8–40 r_g.
  - The difference between those changes across support laws (uniform minus skin) is −0.09 to −0.18 H.
- **What C does change is the thickness above E.**
  - Uniform support: τ_es above 2 H falls from 955–1987 to 38–79, and the density gradient at τ = 1 flattens from −34…−48 to −8…−13 per H.
  - Skin support: the τ = 1 layer stays the same low-density shelf (τ above 2 H about 6), while the RMS height grows 0.60 → 0.79–0.94 H and the inverted column grows to 2.7% (uniform support at C = 0.04: 0.46%).
  - No case loses its E surface in 8–40 r_g down to C = 0.04 (τ0 ≥ 96). The τ0 = 1 crossing stays at the inner edge.
- **The control decides.** If the support is attached to a fraction of the column rather than to an optical depth, the photosphere collapses to 1.5 H at C = 0.1 and 1.1 H at C = 0.04, nearly the unsupported value. Which description applies is a physical question that the available evidence does not answer.
- **Thermalisation is unverified at low column.** The effective depth τ* = √(3τ_ff(τ_ff + τ_es)) at the midplane, with Kramers free-free scaled from the model table, falls from 22–90 at C = 1 to 1.9–7.8 at C = 0.1 and 0.7–2.9 at C = 0.04. Below τ* ≈ 1 the grey thermal closure, and the prescribed visible source with it, is not valid. C = 0.04 is therefore marked unverified at 8–40 r_g, and C = 0.1 marginal at the inner annuli.

## 5. Film: column and support through the transfer

**Setup.** b = 2.06, the prescribed visible source, kinematics, schedule, calibration, sky and exposure are fixed, and P is frozen. Every case uses atm12 with anchored blending (`vblend=2`) and the skin split. The settings are N = 768, 21 states and ds 0.0125.
- **C = 1 cases** are paired with the /11 per-ray files (the /11 blending), so the numerical change is measured on identical rays.
- **Reduced-column cases** are paired with their C = 1 partner.
- **The screen** (`cpu/screen/`) ran at the opening, R ≈ 14, 5, 2, 1.25, 1 r_g and the last frame (N = 384). It covered the C = 1 controls with both blendings, and C = 0.3, 0.1, 0.04 for every law, including the fractional-column control.
- **Screen result** (N = 384, last frame).
  - **Optical-depth support:** V/E − 1 stays at +0.14–0.22% (no support), +0.43–0.64% (uniform) and +1.05–1.14% (skin) for C = 0.3, 0.1 and 0.04, rising steadily as the column falls.
  - **Fractional-column control:** +3.64%, +8.97% and +10.03% (E/P − 1 +13.40%, +7.29%, +5.23%).
  - **Inner-only reduction:** +0.39%.
- **Carried through the full film:** the matched C = 1 / C = 0.1 / C = 0.04 sets for no support, uniform f = 0.70 and skin70-t10; the inner-only reduction (C = 0.1 inside 15 r_g, back to 1 by 25 r_g, the simulations' steady region); and the fractional-column control at C = 0.1, which changes the decision.

### Film

Percent. fm = frame mean over the 27,000 frames, int = ratio of integrated light, interior = the 2,024 strict-interior frames, last = frame 26,999.

| Case | Description | V/E−1 fm | int | interior | last | E/P−1 fm | int | interior | last |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10-g10 | old Gaussian (/09) | +1.0047 | +0.8842 | +4.2499 | +6.2398 | +5.179 | +5.346 | +16.454 | +18.625 |
| 11-f0b | no support, C = 1, /11 blending | +0.0296 | +0.0284 | +0.0990 | +0.1172 | +1.489 | +1.565 | +4.579 | +5.040 |
| none-C1 | no support, C = 1 | +0.0296 | +0.0284 | +0.0990 | +0.1172 | +1.489 | +1.565 | +4.579 | +5.040 |
| 11-f70 | f = 0.70, C = 1, /11 blending | +0.0964 | +0.1096 | +0.2660 | +0.3433 | +4.933 | +5.098 | +15.617 | +17.607 |
| f70-C1 | f = 0.70, C = 1 | +0.0964 | +0.1096 | +0.2660 | +0.3433 | +4.933 | +5.098 | +15.617 | +17.607 |
| 11-skin70-t10 | skin, C = 1, /11 blending | +0.2382 | +0.2276 | +0.7887 | +1.0144 | +4.631 | +4.758 | +14.786 | +16.548 |
| skin70-C1 | skin, C = 1 | +0.2382 | +0.2276 | +0.7887 | +1.0144 | +4.631 | +4.758 | +14.786 | +16.548 |
| 11-skm70 | skin matched, /11 blending | +0.2521 | +0.2438 | +0.7830 | +1.0082 | +4.934 | +5.099 | +15.622 | +17.614 |
| skm70-C1 | skin matched, C = 1 | +0.2521 | +0.2438 | +0.7830 | +1.0082 | +4.934 | +5.099 | +15.622 | +17.614 |
| 11-f70-in40w20 | f = 0.70 inside 40 r_g, /11 blending | +0.0965 | +0.1082 | +0.2571 | +0.3310 | +4.458 | +4.551 | +14.691 | +16.618 |
| f70in-C1 | f = 0.70 inside 40 r_g, C = 1 | +0.0965 | +0.1082 | +0.2571 | +0.3310 | +4.458 | +4.551 | +14.691 | +16.618 |
| none-C0.1 | no support, C = 0.1 | +0.0430 | +0.0396 | +0.1486 | +0.1730 | +1.432 | +1.499 | +4.428 | +4.871 |
| f70-C0.1 | f = 0.70, C = 0.1 | +0.1264 | +0.1355 | +0.3867 | +0.5045 | +4.826 | +4.974 | +15.331 | +17.252 |
| skin70-C0.1 | skin, C = 0.1 | +0.2449 | +0.2341 | +0.8131 | +1.0548 | +4.628 | +4.752 | +14.780 | +16.531 |
| none-C0.04 | no support, C = 0.04 | +0.0522 | +0.0478 | +0.1827 | +0.2137 | +1.407 | +1.470 | +4.357 | +4.789 |
| f70-C0.04 | f = 0.70, C = 0.04 | +0.1499 | +0.1558 | +0.4784 | +0.6464 | +4.770 | +4.912 | +15.165 | +17.020 |
| skin70-C0.04 | skin, C = 0.04 | +0.2579 | +0.2460 | +0.8606 | +1.1093 | +4.608 | +4.731 | +14.713 | +16.454 |
| f70-Cin0.1 | f = 0.70, C = 0.1 inside 15 r_g only | +0.1008 | +0.1125 | +0.2821 | +0.3675 | +4.957 | +5.107 | +15.736 | +17.718 |
| skinmu-C0.1 | skin at fixed fractional column, C = 0.1 | +2.1749 | +2.0017 | +7.7344 | +8.9816 | +2.125 | +2.206 | +6.645 | +7.292 |

### Film changes against the reference case (points)

| Case | against | V/E−1 fm | interior | last | E/P−1 fm | interior | last |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| none-C1 | 11-f0b | -0.00000 | -0.00000 | -0.00000 | +0.0000 | +0.0000 | +0.0000 |
| f70-C1 | 11-f70 | -0.00000 | -0.00000 | -0.00000 | +0.0000 | +0.0000 | +0.0000 |
| skin70-C1 | 11-skin70-t10 | +0.00001 | +0.00001 | +0.00001 | +0.0000 | +0.0000 | +0.0000 |
| skm70-C1 | 11-skm70 | -0.00000 | -0.00000 | -0.00000 | +0.0000 | +0.0000 | +0.0000 |
| f70in-C1 | 11-f70-in40w20 | +0.00000 | -0.00000 | -0.00000 | +0.0000 | +0.0000 | +0.0000 |
| none-C0.1 | none-C1 | +0.01339 | +0.04963 | +0.05577 | -0.0570 | -0.1505 | -0.1695 |
| f70-C0.1 | f70-C1 | +0.02997 | +0.12067 | +0.16128 | -0.1065 | -0.2858 | -0.3547 |
| skin70-C0.1 | skin70-C1 | +0.00676 | +0.02439 | +0.04038 | -0.0034 | -0.0061 | -0.0170 |
| none-C0.04 | none-C1 | +0.02253 | +0.08365 | +0.09648 | -0.0825 | -0.2216 | -0.2514 |
| f70-C0.04 | f70-C1 | +0.05344 | +0.21241 | +0.30310 | -0.1630 | -0.4520 | -0.5866 |
| skin70-C0.04 | skin70-C1 | +0.01972 | +0.07188 | +0.09487 | -0.0233 | -0.0731 | -0.0934 |
| f70-Cin0.1 | f70-C1 | +0.00436 | +0.01605 | +0.02421 | +0.0240 | +0.1196 | +0.1107 |
| skinmu-C0.1 | skin70-C1 | +1.93671 | +6.94572 | +7.96714 | -2.5061 | -8.1416 | -9.2558 |

### States

E/P − 1 / V/E − 1 (percent).

| Case | 300rg | 14rg | 5rg | 2rg | horizon | 1.25rg | 1rg | last |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10-g10 | -1.20 / +0.022 | +3.87 / +0.447 | +8.78 / +1.508 | – | +14.76 / +3.235 | +16.45 / +3.946 | +17.23 / +4.756 | +18.62 / +6.240 |
| 11-f0b | -0.43 / +0.004 | +1.16 / +0.020 | +2.48 / +0.043 | – | +4.15 / +0.082 | +4.60 / +0.100 | +4.79 / +0.108 | +5.04 / +0.117 |
| none-C1 | -0.43 / +0.004 | +1.16 / +0.020 | +2.48 / +0.043 | – | +4.15 / +0.082 | +4.60 / +0.100 | +4.79 / +0.108 | +5.04 / +0.117 |
| 11-f70 | -1.17 / +0.018 | +3.68 / +0.095 | +8.36 / +0.146 | – | +14.03 / +0.221 | +15.62 / +0.261 | +16.36 / +0.278 | +17.61 / +0.343 |
| f70-C1 | -1.17 / +0.018 | +3.68 / +0.095 | +8.36 / +0.146 | – | +14.03 / +0.221 | +15.62 / +0.261 | +16.36 / +0.278 | +17.61 / +0.343 |
| 11-skin70-t10 | -0.89 / +0.031 | +3.38 / +0.135 | +8.02 / +0.381 | – | +13.33 / +0.667 | +14.80 / +0.775 | +15.50 / +0.819 | +16.55 / +1.014 |
| skin70-C1 | -0.89 / +0.031 | +3.38 / +0.135 | +8.02 / +0.381 | – | +13.33 / +0.667 | +14.80 / +0.775 | +15.50 / +0.819 | +16.55 / +1.014 |
| 11-skm70 | -1.17 / +0.061 | +3.68 / +0.153 | +8.37 / +0.396 | – | +14.04 / +0.661 | +15.63 / +0.772 | +16.36 / +0.812 | +17.61 / +1.008 |
| skm70-C1 | -1.17 / +0.061 | +3.68 / +0.153 | +8.37 / +0.396 | – | +14.04 / +0.661 | +15.63 / +0.772 | +16.36 / +0.812 | +17.61 / +1.008 |
| 11-f70-in40w20 | -0.43 / +0.019 | +3.37 / +0.093 | +7.83 / +0.144 | – | +13.14 / +0.217 | +14.70 / +0.252 | +15.41 / +0.266 | +16.62 / +0.331 |
| f70in-C1 | -0.43 / +0.019 | +3.37 / +0.093 | +7.83 / +0.144 | – | +13.14 / +0.217 | +14.70 / +0.252 | +15.41 / +0.266 | +16.62 / +0.331 |
| none-C0.1 | -0.38 / +0.005 | +1.10 / +0.025 | +2.42 / +0.065 | – | +4.02 / +0.126 | +4.45 / +0.150 | +4.63 / +0.161 | +4.87 / +0.173 |
| f70-C0.1 | -1.07 / +0.015 | +3.57 / +0.106 | +8.25 / +0.194 | – | +13.79 / +0.320 | +15.34 / +0.385 | +16.06 / +0.403 | +17.25 / +0.505 |
| skin70-C0.1 | -0.89 / +0.031 | +3.37 / +0.138 | +8.02 / +0.394 | – | +13.33 / +0.687 | +14.80 / +0.797 | +15.49 / +0.844 | +16.53 / +1.055 |
| none-C0.04 | -0.36 / +0.004 | +1.07 / +0.029 | +2.39 / +0.080 | – | +3.96 / +0.156 | +4.38 / +0.183 | +4.55 / +0.196 | +4.79 / +0.214 |
| f70-C0.04 | -1.04 / +0.014 | +3.51 / +0.114 | +8.18 / +0.234 | – | +13.65 / +0.396 | +15.18 / +0.466 | +15.89 / +0.498 | +17.02 / +0.646 |
| skin70-C0.04 | -0.89 / +0.032 | +3.36 / +0.144 | +7.99 / +0.417 | – | +13.27 / +0.728 | +14.73 / +0.845 | +15.42 / +0.896 | +16.45 / +1.109 |
| f70-Cin0.1 | -1.17 / +0.018 | +3.69 / +0.090 | +8.41 / +0.159 | – | +14.14 / +0.235 | +15.75 / +0.275 | +16.49 / +0.293 | +17.72 / +0.367 |
| skinmu-C0.1 | -0.45 / -0.040 | +1.59 / +1.084 | +3.68 / +3.741 | – | +6.06 / +6.815 | +6.67 / +7.709 | +6.93 / +8.155 | +7.29 / +8.982 |

### Last frame: paired changes and the origin of the light

Changes in percent of P against the reference case (paired rays where the surveys were paired). No-hit = rays without an E hit. Shares of the attenuated no-hit light and of the net V − E by emission radius.

| Case | dE/P | dV/P | d(V−E)/P | no-hit V/P | no-hit / net | no-hit 6–8 | 8–15 | 15–40 | ≥ 100 | net 6–8 | 8–15 | 15–40 | ≥ 100 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10-g10 | – | – | – | 4.9303 | 66.61 | 2.79 | 44.83 | 47.55 | 1.96 | 18.37 | 70.55 | 12.90 | -0.35 |
| 11-f0b | – | – | – | 0.0101 | 8.19 | 0.01 | 0.00 | 0.00 | 98.15 | 29.27 | 44.37 | 18.27 | -2.19 |
| none-C1 | +0.0000 | -0.0000 | -0.0000 | 0.0101 | 8.19 | 0.01 | 0.00 | 0.00 | 98.15 | 29.27 | 44.37 | 18.27 | -2.20 |
| 11-f70 | – | – | – | 0.2143 | 53.07 | 0.01 | 38.77 | 49.34 | 6.64 | 18.11 | 53.40 | 26.05 | -0.82 |
| f70-C1 | +0.0000 | -0.0000 | -0.0000 | 0.2143 | 53.07 | 0.01 | 38.77 | 49.34 | 6.64 | 18.11 | 53.40 | 26.05 | -0.82 |
| 11-skin70-t10 | – | – | – | 0.6315 | 53.41 | 0.00 | 27.11 | 57.88 | 8.32 | 22.62 | 59.02 | 13.56 | -0.34 |
| skin70-C1 | +0.0000 | +0.0000 | +0.0000 | 0.6315 | 53.41 | 0.00 | 27.11 | 57.88 | 8.32 | 22.63 | 59.02 | 13.56 | -0.34 |
| 11-skm70 | – | – | – | 0.7421 | 62.58 | 0.13 | 32.57 | 50.39 | 11.27 | 17.17 | 58.56 | 20.18 | 1.28 |
| skm70-C1 | +0.0000 | -0.0000 | -0.0000 | 0.7421 | 62.58 | 0.13 | 32.57 | 50.39 | 11.27 | 17.17 | 58.56 | 20.18 | 1.28 |
| 11-f70-in40w20 | – | – | – | 0.2129 | 55.15 | 0.01 | 39.02 | 55.11 | 2.25 | 18.94 | 55.85 | 27.25 | -0.73 |
| f70in-C1 | +0.0000 | -0.0000 | -0.0000 | 0.2129 | 55.15 | 0.01 | 39.02 | 55.11 | 2.25 | 18.94 | 55.85 | 27.25 | -0.73 |
| none-C0.1 | -0.1695 | -0.1112 | +0.0583 | 0.0146 | 8.05 | 0.01 | 0.00 | 0.00 | 82.74 | 32.41 | 54.24 | 13.96 | -0.08 |
| f70-C0.1 | -0.3547 | -0.1669 | +0.1879 | 0.3150 | 53.25 | 0.01 | 30.37 | 56.01 | 7.19 | 21.75 | 64.15 | 11.53 | 0.40 |
| skin70-C0.1 | -0.0170 | +0.0299 | +0.0469 | 0.6567 | 53.42 | 0.00 | 27.57 | 57.82 | 7.99 | 23.02 | 60.93 | 11.72 | -0.35 |
| none-C0.04 | -0.2514 | -0.1506 | +0.1008 | 0.0205 | 9.15 | 0.02 | 0.00 | 0.00 | 80.59 | 27.55 | 61.21 | 8.68 | -2.91 |
| f70-C0.04 | -0.5866 | -0.2339 | +0.3527 | 0.4073 | 53.85 | 0.00 | 32.66 | 52.73 | 6.95 | 19.79 | 71.29 | 5.24 | 0.95 |
| skin70-C0.04 | -0.0934 | +0.0161 | +0.1095 | 0.6746 | 52.22 | 0.00 | 28.05 | 57.69 | 7.81 | 22.30 | 63.73 | 10.64 | -0.43 |
| f70-Cin0.1 | +0.1107 | +0.1396 | +0.0289 | 0.2266 | 52.38 | 0.01 | 42.22 | 46.54 | 6.28 | 29.75 | 87.74 | -19.77 | -0.77 |
| skinmu-C0.1 | -9.2558 | -0.8016 | +8.4542 | 3.9217 | 40.70 | 0.00 | 45.39 | 48.29 | 3.24 | 29.37 | 82.40 | -3.68 | -1.51 |

### Sampling: 21 against 41 states (21 − 41, points)

- dense-f70-C0.1: V/E−1 fm +0.00066, interior +0.00737; E/P−1 fm +0.01119, interior +0.01134.
- dense-skin70-C0.1: V/E−1 fm +0.00108, interior +0.00911; E/P−1 fm +0.00909, interior +0.00677.

**Reading the film.**
- **Numerical correction.** It changes nothing visible: ≤ 1e−5 points in every film quantity, and paired per-ray V changes of about 1e−8 of P.
- **Column at fixed support, in absolute optical depth.** From C = 1 to C = 0.04, last-frame E/P − 1 falls by 0.25 points (no support), 0.59 (uniform) and 0.09 (skin). V/E − 1 rises by 0.10, 0.30 and 0.09 points to +0.21%, +0.65% and +1.11%. The film frame means move by ≤ 0.16 points (E/P) and ≤ 0.05 points (V/E).
  - **Mechanism.** E's height barely moves (§4). The thinner atmosphere above it lets slightly more light through, raising V relative to E, while E sees a slightly cooler, lower surface.
  - **Light origin.** In the supported cases the no-hit light keeps coming from the emitting annuli (8–40 r_g: 85–88%), with 7–8% from ≥ 100 r_g. Without support it stays at ≥ 100 r_g (81–83%).
- **Column reduced only in the inner steady region.** C = 0.1 inside 15 r_g moves E/P − 1 at the last frame by +0.11 points and V/E − 1 by +0.02 points, against −0.35 and +0.16 for a global reduction. The interior view is set by 8–40 r_g, not by the inner 15 r_g alone.
- **Support attached to fractional column instead of optical depth.** At C = 0.1 the photosphere falls from 3.2 H to 1.5 H and sits inside the support's transition: a low-density layer with τ_es ≈ 0.6 above 2 H.
  - **E/P − 1** falls by 9.3 points at the last frame (to +7.29%).
  - **V/E − 1** rises to +8.98% at the last frame, +7.73% over the strict interior and +2.17% as a film mean. That is the largest V − E residual found in /06–/12, exceeding the old Gaussian's +6.24%.
  - **Light origin.** The no-hit light carries 41% of the net, and 94% of it comes from 8–40 r_g.
- **Extrema.** Every extremum over the 21 states is at the last frame.
- **Sampling.** The 41-state estimates agree with 21 states within 0.0011 points (V/E frame mean), 0.009 (V/E interior) and 0.011 (E/P frame mean).
- **Refinement at the extrema** (`cpu/conv/`; C = 0.1 pair; their C = 1 partners are the /11 refinements, unchanged by the blending):
  - **N = 1536:** moves last-frame V/E − 1 by +0.012 (uniform) and −0.005 points (skin), and E/P − 1 by ≤ 0.012 points.
  - **Orbit step 2,048 per π:** changes nothing at the printed precision.
  - **Finer step and split:** ≤ 0.002 points, except +0.019 for skin at 14 r_g.

### Numerics at the key states (setting − main survey, points)

| Case@setting | 14 r_g dV/E | 3 r_g | horizon | last dV/E | last dE/P |
| --- | ---: | ---: | ---: | ---: | ---: |
| f70-C0.1@n1536 | -0.0001 | -0.0000 | -0.0006 | +0.0116 | -0.0120 |
| f70-C0.1@orb | -0.0000 | -0.0000 | -0.0000 | -0.0000 | +0.0000 |
| f70-C0.1@split | +0.0002 | +0.0007 | +0.0006 | -0.0002 | +0.0013 |
| skin70-C0.1@n1536 | -0.0001 | -0.0004 | +0.0018 | -0.0045 | +0.0105 |
| skin70-C0.1@orb | -0.0000 | -0.0000 | -0.0000 | -0.0000 | +0.0000 |
| skin70-C0.1@split | +0.0187 | +0.0020 | +0.0019 | +0.0018 | +0.0000 |

## 6. Display (RTX 3050)

**Run.** `tools/science08/replay08.py` (unchanged) on the /12 maps, `display/science08-20261221-114947`, 3 min 34 s for four states and 13 kinds.
- **Device:** GL_RENDERER `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, driver 576.28; I6 look, sRGB/BT.709, the per-R exposure path. No other GPU or CPU job ran.
- **States:** 14 r_g (exterior), the horizon, 1.25 r_g (intermediate) and the last frame. The last frame is the largest interior discrepancy, since departures grow monotonically toward it.
- **Kinds:** P; E and V for the old Gaussian; E and V for f = 0.7 and skin70-t10 at C = 1 and at C = 0.1; and the fractional-column skin at C = 0.1.
- **Why C = 0.1.** The reduced column for the stills is C = 0.1 rather than 0.04, because the thermalisation estimate leaves C = 0.04 outside the grey closure's validity.
- **Superseded run.** An earlier run without the fractional-column kinds (`display-11kinds/`) is kept locally and is superseded by this one.

**Controls.**
- The Gaussian original, plane, E and V frames equal the /11 run's to 0 codes at all four states.
- The /12 E and V images for f = 0.7 at C = 1 equal /11's to ≤ 0.1 code (the numerical correction).

NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2, driver 3.3.0 NVIDIA 576.28. Fraction of the sphere over 1 / 3 / 10 RGB16/257 maximum-channel codes (percent), mean and max (codes), within the forward 100° window over 10 (percent of the window), and the share of the over-10 area where sky coverage changes.

**14rg**

| Pair | over 1 / 3 / 10 | mean | max | forward 100°, over 10 | coverage share |
| --- | --- | ---: | ---: | ---: | ---: |
| V vs E, f = 0.7, C = 1 | 0.0451 / 0.0159 / 0.0022 | 0.050 | 37.7 | 0.01091 | 90% |
| V vs E, f = 0.7, C low | 0.0652 / 0.0235 / 0.0023 | 0.061 | 23.0 | 0.01017 | 100% |
| V vs E, skin, C = 1 | 2.0212 / 0.0652 / 0.0140 | 0.110 | 67.6 | 0.05406 | 98% |
| V vs E, skin, C low | 2.0606 / 0.0653 / 0.0138 | 0.111 | 67.6 | 0.05328 | 100% |
| E across C, f = 0.7 | 1.1235 / 0.0615 / 0.0132 | 0.100 | 48.8 | 0.05222 | 100% |
| V across C, f = 0.7 | 0.7147 / 0.0535 / 0.0108 | 0.088 | 34.4 | 0.04436 | 98% |
| E across C, skin | 0.0014 / 0.0004 / 0.0001 | 0.010 | 14.4 | 0.00066 | 100% |
| V across C, skin | 0.0004 / 0.0002 / 0.0002 | 0.007 | 32.9 | 0.00112 | 0% |
| E: skin vs f = 0.7, C = 1 | 7.0429 / 0.9139 / 0.0505 | 0.254 | 76.9 | 0.17677 | – |
| E: skin vs f = 0.7, C low | 3.8768 / 0.2022 / 0.0325 | 0.167 | 67.5 | 0.11626 | – |
| V vs E, skin at fixed column fraction, C low | 19.9702 / 10.7223 / 0.0773 | 0.823 | 131.0 | 0.30513 | 72% |
| E: column-fraction skin vs skin, C = 1 | 28.5584 / 16.1404 / 0.0700 | 1.140 | 87.9 | 0.28485 | 67% |
| V vs E, old Gaussian (/09) | 10.5745 / 1.6413 / 0.0355 | 0.326 | 48.9 | 0.14238 | – |
| change of signed V − E with C, f70 | 0.0732 / 0.0301 / 0.0043 | – | 35.0 | – | – |
| change of signed V − E with C, skin | 0.0018 / 0.0006 / 0.0004 | – | 33.1 | – | – |
| change of signed V − E with C, skinmu | 19.4726 / 9.7247 / 0.0624 | – | 88.0 | – | – |

Linear light with the column (fraction of P): f70: dE -0.0012, dV -0.0010, d(V − E) +0.0001; skin: dE -0.0001, dV -0.0000, d(V − E) +0.0001; skinmu: dE -0.0179, dV -0.0084, d(V − E) +0.0094.

**horizon**

| Pair | over 1 / 3 / 10 | mean | max | forward 100°, over 10 | coverage share |
| --- | --- | ---: | ---: | ---: | ---: |
| V vs E, f = 0.7, C = 1 | 0.5383 / 0.1905 / 0.0763 | 0.040 | 92.8 | 0.03178 | 99% |
| V vs E, f = 0.7, C low | 0.8418 / 0.2784 / 0.1142 | 0.058 | 97.9 | 0.05126 | 99% |
| V vs E, skin, C = 1 | 1.7574 / 0.6550 / 0.2174 | 0.120 | 203.1 | 0.10964 | 88% |
| V vs E, skin, C low | 1.8250 / 0.6777 / 0.2201 | 0.124 | 203.2 | 0.11044 | 87% |
| E across C, f = 0.7 | 1.7831 / 0.3347 / 0.1293 | 0.086 | 96.8 | 0.10371 | 97% |
| V across C, f = 0.7 | 1.4224 / 0.2390 / 0.0780 | 0.068 | 92.6 | 0.08389 | 100% |
| E across C, skin | 0.0800 / 0.0072 / 0.0016 | 0.011 | 42.1 | 0.00183 | 100% |
| V across C, skin | 0.0448 / 0.0022 / 0.0006 | 0.007 | 27.9 | 0.00136 | 100% |
| E: skin vs f = 0.7, C = 1 | 4.3891 / 1.0545 / 0.3133 | 0.207 | 202.1 | 0.28131 | – |
| E: skin vs f = 0.7, C low | 2.9444 / 0.5771 / 0.2042 | 0.133 | 204.2 | 0.17680 | – |
| V vs E, skin at fixed column fraction, C low | 7.6412 / 4.2729 / 2.4353 | 0.860 | 218.7 | 1.47622 | 20% |
| E: column-fraction skin vs skin, C = 1 | 8.6319 / 4.3177 / 2.3643 | 0.823 | 171.6 | 1.50557 | 17% |
| V vs E, old Gaussian (/09) | 4.7063 / 2.8699 / 1.2376 | 0.527 | 121.0 | 0.41550 | – |
| change of signed V − E with C, f70 | 0.3929 / 0.1928 / 0.0762 | – | 99.1 | – | – |
| change of signed V − E with C, skin | 0.0131 / 0.0085 / 0.0021 | – | 41.2 | – | – |
| change of signed V − E with C, skinmu | 7.0583 / 4.1776 / 2.2338 | – | 173.4 | – | – |

Linear light with the column (fraction of P): f70: dE -0.0024, dV -0.0013, d(V − E) +0.0011; skin: dE -0.0000, dV +0.0002, d(V − E) +0.0002; skinmu: dE -0.0727, dV -0.0082, d(V − E) +0.0645.

**1.25rg**

| Pair | over 1 / 3 / 10 | mean | max | forward 100°, over 10 | coverage share |
| --- | --- | ---: | ---: | ---: | ---: |
| V vs E, f = 0.7, C = 1 | 0.3878 / 0.1531 / 0.0980 | 0.037 | 94.3 | 0.01021 | 100% |
| V vs E, f = 0.7, C low | 0.6074 / 0.2243 / 0.1252 | 0.054 | 103.4 | 0.01716 | 100% |
| V vs E, skin, C = 1 | 1.2219 / 0.4777 / 0.2038 | 0.108 | 112.9 | 0.03447 | 97% |
| V vs E, skin, C low | 1.3542 / 0.4963 / 0.2074 | 0.112 | 112.9 | 0.03516 | 97% |
| E across C, f = 0.7 | 1.3598 / 0.2614 / 0.1193 | 0.070 | 104.7 | 0.03129 | 99% |
| V across C, f = 0.7 | 1.0708 / 0.1884 / 0.0758 | 0.052 | 94.1 | 0.02569 | 100% |
| E across C, skin | 0.1155 / 0.0127 / 0.0036 | 0.009 | 103.0 | 0.00126 | 100% |
| V across C, skin | 0.0688 / 0.0025 / 0.0009 | 0.005 | 35.1 | 0.00090 | 100% |
| E: skin vs f = 0.7, C = 1 | 3.0829 / 1.0961 / 0.2476 | 0.166 | 149.3 | 0.08229 | – |
| E: skin vs f = 0.7, C low | 2.1133 / 0.4160 / 0.1773 | 0.108 | 135.2 | 0.04993 | – |
| V vs E, skin at fixed column fraction, C low | 5.8054 / 3.6044 / 1.7955 | 0.772 | 204.2 | 0.36068 | 40% |
| E: column-fraction skin vs skin, C = 1 | 5.9306 / 3.6941 / 1.7003 | 0.721 | 205.3 | 0.35947 | 37% |
| V vs E, old Gaussian (/09) | 4.2281 / 2.2383 / 1.1122 | 0.519 | 121.5 | 0.11030 | – |
| change of signed V − E with C, f70 | 0.3213 / 0.1849 / 0.1209 | – | 103.1 | – | – |
| change of signed V − E with C, skin | 0.0180 / 0.0147 / 0.0044 | – | 102.2 | – | – |
| change of signed V − E with C, skinmu | 5.3329 / 2.9038 / 1.6638 | – | 205.8 | – | – |

Linear light with the column (fraction of P): f70: dE -0.0028, dV -0.0015, d(V − E) +0.0013; skin: dE -0.0001, dV +0.0002, d(V − E) +0.0003; skinmu: dE -0.0814, dV -0.0082, d(V − E) +0.0732.

**last**

| Pair | over 1 / 3 / 10 | mean | max | forward 100°, over 10 | coverage share |
| --- | --- | ---: | ---: | ---: | ---: |
| V vs E, f = 0.7, C = 1 | 0.3913 / 0.2054 / 0.1544 | 0.051 | 91.9 | 0.00030 | 95% |
| V vs E, f = 0.7, C low | 0.6066 / 0.2683 / 0.1908 | 0.073 | 85.7 | 0.00000 | 94% |
| V vs E, skin, C = 1 | 1.3613 / 0.4641 / 0.2808 | 0.132 | 85.4 | 0.00000 | 96% |
| V vs E, skin, C low | 1.4325 / 0.4843 / 0.2873 | 0.138 | 85.5 | 0.00000 | 96% |
| E across C, f = 0.7 | 1.1344 / 0.3047 / 0.1650 | 0.073 | 88.5 | 0.00031 | 91% |
| V across C, f = 0.7 | 0.9345 / 0.2511 / 0.1061 | 0.052 | 91.7 | 0.00060 | 88% |
| E across C, skin | 0.1330 / 0.0350 / 0.0185 | 0.011 | 54.8 | 0.00000 | 74% |
| V across C, skin | 0.0917 / 0.0134 / 0.0036 | 0.005 | 50.3 | 0.00000 | 23% |
| E: skin vs f = 0.7, C = 1 | 2.3577 / 0.9854 / 0.2953 | 0.167 | 113.7 | 0.00031 | – |
| E: skin vs f = 0.7, C low | 1.6771 / 0.4982 / 0.2102 | 0.107 | 86.2 | 0.00000 | – |
| V vs E, skin at fixed column fraction, C low | 4.2079 / 3.1382 / 1.4925 | 0.762 | 196.1 | 0.00120 | 66% |
| E: column-fraction skin vs skin, C = 1 | 4.1087 / 3.0962 / 1.3413 | 0.679 | 196.4 | 0.00120 | 62% |
| V vs E, old Gaussian (/09) | 4.7744 / 2.5808 / 1.6630 | 0.837 | 125.2 | 0.00030 | – |
| change of signed V − E with C, f70 | 0.3756 / 0.2716 / 0.1967 | – | 92.8 | – | – |
| change of signed V − E with C, skin | 0.0621 / 0.0466 / 0.0215 | – | 53.8 | – | – |
| change of signed V − E with C, skinmu | 3.9380 / 2.8621 / 1.3618 | – | 196.6 | – | – |

Linear light with the column (fraction of P): f70: dE -0.0036, dV -0.0018, d(V − E) +0.0018; skin: dE -0.0001, dV +0.0003, d(V − E) +0.0004; skinmu: dE -0.0927, dV -0.0082, d(V − E) +0.0844.

**Reading the display.**
- **Within E and V across the column** (optical-depth support):
  - **Uniform support:** E changes by more than 10 codes on 0.01–0.17% of the sphere and V on 0.01–0.11%, through a slight dimming of the inner disk (linear dE −0.1 to −0.4% of P).
  - **Skin support:** both change on ≤ 0.02%.
- **V against E across the column:** 0.15 → 0.19% (uniform) and 0.28 → 0.29% (skin) at the last frame.
- **The fractional-column skin** changes E on 0.07–2.4% of the sphere and V − E on 0.08–2.4% (the horizon is largest). Its linear V − E residual is +8.4% of P at the last frame.
- **Coverage.**
  - Large isolated differences between V and E are mostly coverage changes at the atmosphere's edge against the sky: 87–100% of the over-10-code area under optical-depth support, 20–72% for the fractional-column case.
  - With unchanged coverage, the largest V − E difference is about 40 codes at the last frame.
- **Sky coverage across C** changes by ≤ 0.073% of the sphere for uniform support and ≤ 0.008% for skin support. Coverage shrinks with the column.
- **Stills only.** Four stills establish no temporal or perceptual equivalence.

## 7. Decision in detail

**E as the film reference.** E remains adequate as a **conditional** film reference, under two conditions:
- the vertical support acts in absolute optical depth (the declining-density or skin cases), for any one-sided column from 0.04 to 1 times the one-zone value;
- the photosphere height is stated as an assumption.

Under those conditions V/E − 1 stays ≤ 0.26% as a film mean and ≤ 1.11% at the last frame. The stated height still decides E/P, which ranges from +1.4% to +7.6% as a film mean over the tested laws.

**Where V is needed.** For interior frames, whenever the atmosphere has a low-density layer at τ_es ≈ 1:
- skin support (+0.8–0.9% over the strict interior);
- support attached to the column fraction at a reduced column (+7.7% interior, +9.0% at the last frame);
- the old Gaussian tail (+4.2% interior).

The E height alone cannot certify these cases. The column-fraction case shows that a modest reinterpretation of the same force law can move the residual by 8 points.

**Do further force-law sweeps have value?** No. /11 and /12 together show:
- the film is controlled by two unmeasured properties: the height of τ_es = 1, and whether the density there declines or forms a shelf;
- at fixed optical-depth support the column barely matters;
- whether support follows optical depth or mass changes the result by an order of magnitude.

A further parametric sweep would map that ignorance more finely without reducing it. Stop sweeping.

**What is constrained.**
- The numerical model is: the interpolation is corrected and verified, and the relaxation solutions are converged.
- The published simulations are not comparable observables for scenario B (§3).
- The support level, its depth distribution and the column multiplier stay unconstrained. The conditional range below is retained.

| Item | Result | Status |
| --- | --- | --- |
| Numerical correction (column-preserving blending) | g(0) 0.921–1 → 1; photosphere heights unchanged within 0.007 H (0.019 H at the inner edge); film ≤ 1e−5 points, stills unchanged (≤ 0.1 code) | Corrected; /11 results stand |
| Column, C = 1 → 0.04, support in absolute depth | z1 −0.02 to −0.20 H; last-frame E/P −0.09 to −0.59 points, V/E +0.09 to +0.30 points; film means ≤ 0.16 / 0.05 points | Small; thermalisation unverified at C = 0.04 |
| Support distribution | uniform vs skin at C = 1: V/E last +0.34 vs +1.01%; column-fraction skin at C = 0.1: +8.98% (E/P −9.3 points) | Decisive and unconstrained |
| Film reference | E with a stated height: V/E ≤ 0.26% film, ≤ 1.11% last for optical-depth support; selective V for shelf-like atmospheres | Conditional |
| Interior | strict-interior V/E +0.10–0.86% (optical-depth support), +7.73% (column-fraction), +4.25% (old Gaussian) | V needed for shelves and tails |
| Display, last frame (V vs E over 10 codes) | 0.15% (f = 0.7, C = 1), 0.19% (C = 0.1), 0.28–0.29% (skin), 1.49% (column-fraction), 1.66% (old Gaussian) | Small area; large local peaks are coverage changes |
| Calibration | Jiang et al. 2019: free full text, no inner-radius profiles; Rosseland polar path, steady only inside ~15 r_g; photosphere ~6° (≈ 14 H here) | Not comparable; context only |

**The missing measurement.** The vertical profile of the net non-thermal force (magnetic pressure gradient and tension) through τ_es ≈ 0.1–100 at 8–40 r_g, for a disk of scenario-B mass, accretion rate and column, together with that disk's column. Equivalently: whether the support follows optical depth or mass. No accessible publication provides it.

## 8. Next consequential I9 question (not started)

**Leave the force-law thread.** Close it with the conditional range above: E with a stated height, selective V for shelf-like atmospheres, and the support level recorded as an unmeasured input. Reopen it only if a radiation-MHD vertical structure at scenario-B parameters becomes available.

**The next question: is the prescribed thermal source valid where the photosphere actually forms?** Ask it at 8–40 r_g, where the effective absorption depth is modest at the one-zone column (τ* ≈ 22–90 at the midplane) and falls to order unity at the reduced columns. The question covers:
- a scattering-dominated atmosphere with a colour-corrected, non-LTE source;
- how the visible emission and limb darkening of E (and of V) change.

It can be tested with the existing transfer machinery. It affects E/P directly, which the force-law work showed to be the decisive film quantity. /13 is not started.

## 9. Regression

Regression ran on the final sources, `renders/refinements/SCIENCE-01/12/regression/run.log`, from `b655606` with nothing uncommitted in `cosmic_engine`, `tools` or `tests`.

| Check | Result |
| --- | --- |
| CPU suite | 359 passed, 84 skipped, exit 0 (540 s). Includes `tests/test_science12.py` (7) and the /06–/11 tests unchanged. |
| Process-isolated GL | 443 passed in 52 files, every file exit 0, no native crashes. Counted from the progress lines (`regression/isolated-counts.txt`); /11's 436 plus the 7 new tests. |
| Conventional one-process GL | Not run: 12.49 GiB of commit headroom, and the suite added 16.7 GiB in SCIENCE-01/02. Every one of its tests ran in the isolated suite. |
| Freezes | All eleven exact: science04, science03, science02, science01, journey04, journey03, journey02, journey01, temporal03, temporal02, temporal01 |
| Sources | Unchanged during the run (HEAD `b655606` before and after) |
| GPU device | RTX 3050 confirmed from GL_RENDERER for the display run; no other GPU job ran alongside it or the GL suite |

Added after the regression began: the report and the records (no code).

## 10. Performance and resources

These are offline throughput figures, not interactive frame intervals.

- **Display** (RTX 3050, GL_RENDERER confirmed, driver 576.28, run alone). 4 states × 14 presentations (13 kinds and the original) in 3 min 34 s. Presentation of one 2048 × 1024 frame including readback has a median of 173–207 ms and a first call of 167–463 ms. Process peak 1.32 GiB, commit 1.79 GiB; 3.93 of 4.00 GiB video memory available.
- **Surveys** (atm12, 14 OpenMP threads, N = 768).
  - 21 states: 331–639 s including the reduction (trace 10–22 s per state; the C = 0.04 cases slowest), partly alongside single-threaded solves.
  - 41 states: 702–723 s. N = 1536 run alone: 38–65 s per state.
- **Maps** (4096 × 2048 rays): 32–274 s per state, slowest at 14 r_g.
- **Structure** (NumPy, one thread):
  - each 199-row reduced-column table takes about 3–6 min with continuation;
  - the column check over ten annuli × 16 cases takes about 2 h, including mesh and top variants (run alongside other jobs);
  - the interpolation probes with direct solves take about 2.5 h.
- **Not measured:** isolated GPU execution time and interactive frame intervals (no change to the interactive renderer).
- **Disk.** The /12 working files take 3.4 GiB; C: had 49–54 GiB free.

## 11. Reproducibility, files and rollback

**Code** (branch `science-01-iteration-12` from `95f0571`).
- **New tools:**
  - `tools/science12/` (atmosphere12.cpp with `vblend=2`, build, table, screen, grid and convergence scripts, reconstruct.py, README with every command).
  - `tools/science12_interp.py` (blending modes and probes), `tools/science12_reference.py` (independent reference).
  - `tools/science12_column.py` (column multiplier: check and tables), `tools/science12_path.py` (path diagnostic), `tools/science12_clarifications.py`.
  - `tools/science12_survey.py`, `tools/science12_analysis.py`, `tools/science12_tables.py`.
  - `tools/science12_maps.py`, `tools/science12_display.py`, `tools/science12_coverage.py`, `tools/science12_bundle.py`.
  - `tests/test_science12.py`.
- **Unchanged:** all /06–/11 tools, production code, shaders, presets, defaults, master and Phase 6.

**Records.** This report, [SCIENCE-01-11-clarifications.md](SCIENCE-01-11-clarifications.md), PHYSICS, BENCHMARKS, DECISIONS, PROJECT_STATUS, snapshots and requirements.

**Artifacts** in `renders/refinements/SCIENCE-01/12/`:
- `brief/`, `clarifications/`, `interp/`, `column/`, `path/`;
- `cpu/` (models, screen, surveys, conv, pairs);
- `tables/`, `maps/`, `display/`, `analysis/`, `regression/`;
- `independent-review.zip`.

Large arrays stay local with hashes (`local-files.json` in the bundle).

**Bundle check** (`tools/science12_bundle.py`, after the regression):
- 48.6 MiB and 225 entries; CRC OK, no duplicate names, no local paths.
- The report and the /11 clarifications are byte-identical to `docs/`.
- The patch applies to a clean export of `95f0571`.
- The 25 changed code files equal the regression sources, and nothing was added since.
- Both compact RGB16 checkpoints decode exactly.
- `reconstruct.py` runs on the clean extraction with exit 0.
- 554 large working files stay local with hashes.

**Rollback.** Nothing in production changed. To discard /12, check out `95f0571` (the completed /11 state).

## 12. Assumptions and limitations

- **Controlled sensitivity, not a disk model.** The column multiplier keeps the one-zone flux, gravity, H and heating. Steady accretion, the dissipation profile and thermalisation at the reduced column are not re-derived. The grey thermal closure is unverified where τ* ≲ 1 (C = 0.04 at 8–40 r_g).
- **Illustrative force laws.** The support laws are illustrative (no magnetic geometry, tension, buoyancy or time dependence), as in /11. Optical-depth versus column-fraction attachment is tested as two labelled cases, not derived.
- **The literature comparison is a geometry diagnostic only.** Opacity, domain and the simulations' own column differ (§3).
- **Unmatched rows.** skm70's seven unmatched inner rows and the per-row f_skin interpolation between them (§2) are unchanged from /11.
- **Stills only.** Four stills establish no temporal or perceptual equivalence.
