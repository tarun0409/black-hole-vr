# SCIENCE-01/11 · How much extra support would change the image?

Analysis only. Production, presets, shaders, the thin C200 plane, combination `65a8995d90f64873`, master and Phase 6 are unchanged. Nothing is pushed or published. Branch `science-01-iteration-11` from the completed /10 tip `b2f5b2e`. Brief: `renders/refinements/SCIENCE-01/11/brief/SCIENCE-01-11-Codex.md` (verbatim in requirements.md).

## Summary

**Question.** What additional vertical force would reproduce the old extended atmospheres, and when does distributed transfer V differ materially from the electron depth-one surface E?

**Findings.**
- **The old Gaussian's required force.** It needs an extra upward force of 72–73% of gravity at τ_es = 1 (a_req/x = 0.7171–0.7324 over 8–40 r_g, 0.7306 at 8 r_g, as the review stated). Integrated to the midplane, that is the /10 deficit, 37% of the weight, most of it carried deep in the column.
- **What reproduces its photosphere.** Forward solutions with a bounded extra force f(μ) Qz show that the old Gaussian's photosphere height (3.53–3.72 H) needs either:
  - a uniform fraction f ≈ 0.71 of gravity everywhere (70% of the weight), or
  - an f_skin ≈ 0.72 confined above τ ≈ 10, which carries only 0.9–1.7% of the weight and leaves the interior a 0.6 H slab.
- **E/P follows the photosphere height; V/E follows the structure above it.**
  - At one matched height, three structures give the same E to 0.007 points (last-frame E/P − 1 +17.61%). Their last-frame V/E − 1 is +0.34% (uniform support), +1.01% (skin support) and +5.95% (the Gaussian tail).
  - Across uniform support from f = 0 to 0.8, the last-frame E/P − 1 runs from +5.04% to +29.69%, while V/E − 1 stays ≤ 0.56%.
- **The vertical equations are exponentially ill-conditioned in the radiation-dominated annuli.** The /10 shooting method reaches its limit there, so /11 solves them by relaxation, verified by mesh, top-boundary, equivalence and manufactured checks. The photosphere height depends exponentially on the force beneath it.
- **The /10 tracer's row interpolation** misplaced the thin E surface between rows (τ_es up to 8 near the inner edge, 57–70 in radial transitions). An aligned blending option fixes it. At zero force it changes V/E by ≤ 0.009 points.

**Decision.**
- **E stays the film reference**, with its height from a stated support assumption: V/E − 1 ≤ 0.17% over the film and ≤ 0.56% at the last frame for any uniform support up to f = 0.8. P stays frozen; no production switch.
- **Selective V** is warranted for interior frames whenever the support is concentrated near the photosphere or the atmosphere keeps an extended tail. The same E height can hide V − E changes from +0.28 to +6.88 points of P at the last frame.
- **The support level is not constrained.** Available evidence does not select it, so E/P remains a measured sensitivity: film frame mean +1.49% (no extra support) to +4.93% (f = 0.7) and +7.55% (f = 0.8).

**Next I9 question** (not started): the τ_es = 1 height and density gradient at 8–40 r_g in a magnetically supported scenario-B disk, with its column, calibrated against radiation MHD at comparable parameters.

**Checks and packaging.**
- CPU suite: 352 passed, 84 skipped.
- Process-isolated GL: 436 passed in 51 files, no native crashes. All eleven freezes exact; sources unchanged during the run.
- The RTX 3050 controls equal /10 to 0 codes.
- Review bundle: `renders/refinements/SCIENCE-01/11/independent-review.zip`.

## 1. /10 independent review: recorded clarifications

The review accepted the /09 corrections and the /10 results, conditional on the grey static model with its prescribed visible source. The reviewer's own checks are recorded separately from the local test results in [SCIENCE-01-10-clarifications.md](SCIENCE-01-10-clarifications.md):

- all 193 archive CRCs, both report copies, the brief and the 23 code hashes;
- the 27,000 playback radii, the survey averages and both RGB16 checkpoints;
- an independent collocation solve that recovered all 21 tested depth-one heights to 8e−9 H.

Every clarified number is recomputed from the archived /10 outputs by `tools/science11_clarifications.py`, which writes `clarifications/clarifications10.json`:

- **Deficit.** 37.03–37.27% of the weight. Equivalently, the weight exceeds the available support by 58.8–59.4%.
- **V/E − 1 with gas and radiation only.**
  - Film frame mean: +0.02725%. Strict interior: +0.09252%. Last frame: +0.10855%.
  - With relativistic vertical gravity the last frame is +0.11293%.
  - The /10 last-frame change from 18.625% to 5.040% was in E/P − 1.
- **Last-frame no-hit light.**
  - It supplies 0.00973% of V and 8.97% of the net V − E. The sum of |V − E| over rays is 0.30159% of E.
  - By emission radius it comes from ≥ 100 r_g (98.09%) and ≥ 180 r_g (76.71%). The N = 1536 recheck gives 98.29% and 78.46%. Nine numerical settings span 98.08–98.57% and 76.64–78.46%, and none of the light comes from 8–40 r_g.
  - For comparison, the /09 Gaussian took 92.39% of its no-hit light from 8–40 r_g. /11 reports both regions for every case.
- **Solved V against E on the display.** Over 10 codes on 0.00466% of the last-frame sphere, with a maximum of 142.5 codes. Small area and local peaks are reported separately. Five stills make no perceptual or temporal claim.
- **Skin tail at r = 8.** τ_es(1.2 H) = 4.52e−3.
- **Inversion is not instability.** A static density inversion is a warning, not a computed growth rate.

## 2. Inverting the old profiles

**Quantities.** The variables and inputs are those of /10. With x = z/H, μ = m/m0 counted from the top, Γ = κF0/(cQH), ε = k_BT/(μ_mol m_p Q H²) and p_g = P_g/(m0QH), the extra acceleration a prescribed profile needs for exact balance, in units of QH per unit column, is

  a_req(μ) = x − Γ(1 − μ) − dp_g/dμ,  with dp_g/dμ = ε p x^(p−1)/a_H^p + k dε/dμ (analytic),

and the extra pressure that would exert it, relative to the top, is p_x(μ) = ∫₀^μ a_req dμ'. For the Gaussian (p = 2) these reduce to h = √(2/π)e^(−x²/2), μ = erfc(x/√2), p_g = hε and dp_g/dμ = xε + h dε/dμ, with dε/dμ = ετ0(1 − μ)/(4(τ0(μ − μ²/2) + 2/3)). The code is `tools/science11_support.py` (`inversion`) and `tools/science11_structure.py invert`. The outputs are `structure/inversion.json` and the compact `structure/force_budget.csv`.

**Results.** All at the rows nearest each radius:

| r (r_g) | τ0 | Γ | a_req/x (Gaussian) at τ = 10 / 1 / 0.1 / 0.01 | midplane a_req/x | p_x(1)/weight | p = 1.5 at τ = 1 | p = 3 at τ = 1 |
| ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 8.00 | 4436 | 0.9856 | 0.6741 / 0.7306 / 0.7658 / 0.7900 | 0.1977 | 0.3703 | 0.7755 | 0.6660 |
| 9.94 | 2749 | 0.9950 | 0.6575 / 0.7201 / 0.7584 / 0.7845 | 0.2006 | 0.3723 | 0.7643 | 0.6576 |
| 14.15 | 2397 | 0.9966 | 0.6525 / 0.7171 / 0.7563 / 0.7830 | 0.2011 | 0.3726 | 0.7611 | 0.6551 |
| 16.21 | 2488 | 0.9966 | 0.6539 / 0.7179 / 0.7569 / 0.7834 | 0.2011 | 0.3726 | 0.7619 | 0.6557 |
| 20.14 | 2790 | 0.9960 | 0.6580 / 0.7203 / 0.7585 / 0.7846 | 0.2009 | 0.3725 | 0.7645 | 0.6578 |
| 30.26 | 3862 | 0.9934 | 0.6692 / 0.7271 / 0.7631 / 0.7879 | 0.2001 | 0.3720 | 0.7716 | 0.6636 |
| 39.71 | 5030 | 0.9899 | 0.6778 / 0.7324 / 0.7668 / 0.7907 | 0.1991 | 0.3713 | 0.7773 | 0.6681 |
| 99.96 | 13536 | 0.9441 | 0.7089 / 0.7551 / 0.7844 / 0.8047 | 0.1855 | 0.3620 | 0.8010 | 0.6859 |
| 150.22 | 20058 | 0.8834 | 0.7245 / 0.7695 / 0.7972 / 0.8155 | 0.1677 | 0.3497 | 0.8157 | 0.6963 |
| 191.80 | 24326 | 0.8270 | 0.7352 / 0.7804 / 0.8072 / 0.8243 | 0.1513 | 0.3385 | 0.8266 | 0.7041 |

- **The Gaussian check reproduces exactly.** At τ = 1, a_req/x is 0.7171–0.7324 over the seven /10 annuli, and 0.7306 at 8 r_g. The analytic and numerical derivatives agree to ≤ 9e−11. The independent standalone recomputation in the bundle (`reconstruct.py`) agrees to all printed digits.
- **The integral at the midplane is the /10 deficit.** p_x(1)/weight is 0.3703–0.3727 at 8–40 r_g. Most of that pressure is built up deep in the column: half of p_x(1) is reached only at τ ≈ 380–790 at 8–40 r_g. The force near the photosphere is a large fraction of local gravity (73% at τ = 1), but it is carried by very little column.
- **The midplane.** There x → 0, so the ratio is reported as a limit, about 0.20 for the Gaussian. That is Γ√(2/π) ≈ 0.79 of gravity balanced by radiation, plus the gas term.
  - **p = 3:** the ratio stays finite.
  - **p = 1.5:** the required force changes sign near the midplane, because dp_g/dμ ∝ x^0.5. A downward extra force is then needed over 0.4–5.4% of the column at 8–40 r_g, and 21–41% at 100–190 r_g. That lies outside any bounded upward support law. This p = 1.5 inversion is accurate only to 2e−3–6e−2: the profile's derivative is singular at the midplane, so the analytic and numerical forms differ there.
- **Scope.** This is the force a prescribed profile needs under one closure. It is not a measured magnetic force.

**Manufactured check and conditioning.** The structure here is a nearly force-free slab (Γ ≈ 1, ε ~ 1e−3). Its vertical equations have a growing and a decaying mode, with an amplification of order exp(Γ/√((1 − f)ε)): about e^18 at f = 0 and e^33 at f = 0.7.
- **Shooting fails at 8–40 r_g.** Shooting from the top (the /10 method) with the Gaussian's own required f(μ) does not reach the midplane there, because the root lies on a knife edge. The /10 zero-force solutions were only just within double precision.
- **Integrating from the middle of the profile.**
  - Starting from the exact Gaussian state at τ = 10, the photosphere is recovered to 3e−5 H at 10 r_g and 7e−9 H at 100 r_g. A relative pressure perturbation of 1e−8 at τ = 10 moves the τ = 1 height by about 1e−4 H.
  - Started from mid-column, the same perturbation moves it by about 0.3 H.
- **Relaxation.** It solves the two-point problem as a whole (§3), as the /10 reviewer's collocation did. It recovers the Gaussian's τ = 1 height and profile at every annulus (below).
- **Full manufactured check** (`inversion.json` → `manufactured`; the Gaussian and p = 3 at all ten annuli, each forward-solved with its own required f(μ)): relaxation (residual ≤ 5e−12) recovers the τ = 1 height to ≤ 8e−8 H and the whole profile above τ = 1e−3 to ≤ 1.0e−6 H; shooting misses by up to 2.0 H at 8–40 r_g. Local integrations from τ = 10 recover τ = 1 to 3e−10–4e−4 H with amplifications of 2–1.4e5 H per unit ln p_g; from the deep column (τ0/2 and τ0/10) it is 1e6–5e7 at 8–40 r_g, where the integration often fails outright, and 3e4–4e6 at 100–190 r_g.
- **Consequence.** In the radiation-dominated annuli the photosphere height depends exponentially on the force distribution beneath it. Any assumed support law has to be specified with care, and no single force law follows from a target height.

**Literature (context only; none calibrates this disk).** These are read from the arXiv abstract and HTML pages. Parts of the 2019 and 2025 full texts were truncated in retrieval, so the points below are the ones stated there.

- **Blaes et al. 2006** (ApJ 645, 1402; Figs. 3–4).
  - **What it is.** A local stratified shearing-box radiation-MHD annulus at 300 GM/c² around a 6.6 M_sun hole, at L ≈ 0.095 L_Edd for 10% efficiency. The column is m0 = 4.9e4 g cm⁻², the annulus is gas-pressure dominated and α ≈ 0.016.
  - **What the figures show.** Averaged accelerations from the magnetic pressure gradient, the gas pressure gradient and the radiation force against column. Magnetic pressure dominates the support of the upper layers, below about 0.03 of the midplane density, and the atmosphere becomes more extended.
  - **Limits.** Tension is ignored. The paper gives no photosphere height relative to a non-magnetic model, and it warns that a local box may exaggerate magnetic support.
- **Jiang et al. 2019** (arXiv:1904.01674).
  - **What it is.** Global radiation MHD of a 5e8 M_sun disk, pseudo-Newtonian, at 7% and 20% of Ṁ_Edd ≡ 10 L_Edd/c².
  - **What it finds.** The disk is supported by a mostly turbulent magnetic pressure gradient. Its surface density and optical depth are about ten times lower than an α-disk's. Photosphere heights exceed α-disk values beyond about 10 r_g.
- **Jiang et al. 2025** (arXiv:2505.09671).
  - **What it is.** Global radiation MHD of a 1e8 M_sun disk at 0.03–4 Ṁ_Edd (same convention), resolved at 50–500 r_g.
  - **What it finds.** Mostly magnetic-pressure (toroidal) support. The inner 50 r_g are excluded.
- **Comparison with scenario B.** Scenario B is M = 1e9 M_sun, L = 0.03 L_Edd with η = 0.0572, i.e. Ṁ = 0.052 in the 10 L_Edd/c² convention. It assumes the one-zone α-disk column, a Page–Thorne flux and an annulus that is radiation dominated at 8–40 r_g.
  - **Mismatches.** Mass, radius range, column (about ten times larger than the global simulations'), pressure regime and the definition of height all differ from the papers.
  - **What can be taken from them.** Only two qualitative facts: magnetic support can dominate either the upper layers or the whole column, and in global runs it also changes the column. /11 therefore varies the force law as a labelled sensitivity at fixed one-zone column, and assigns no magnetic fraction from α or from these sources.

## 3. Forward solutions with added support

**Model.**
- **Added force.** An additional vertical acceleration a_extra = f(μ) Qz with 0 ≤ f < 1, applied once alongside the radiation force:

  dp_g/dμ = [1 − f(μ)] x − Γ(1 − μ),  dx/dμ = −ε/p_g.

  Flux, column, closure and midplane symmetry are those of /10.
- **Top boundary.** Above μ_t = 10⁻¹⁰/τ0 the tail is isothermal and hydrostatic at constant f_t: a Gaussian in x centred on Γ(1 − μ_t)/(1 − f_t), with variance ε_t/(1 − f_t). This replaces /10's unmodified Gaussian tail.
- **Extra pressure.** p_x = ∫ f x dμ is integrated independently. Total balance d(p_g + p_x)/dμ = x − Γ(1 − μ) and the integral identity over [μ_t, 1] hold to ≤ 1e−6 of the weight.
- **Support laws.**
  - Constant f: a control, not a magnetic model.
  - Skin laws: f = f_body + (f_skin − f_body)/(1 + (μ/μ_t)^q) with μ_t = τ_t/τ0, so that the force is concentrated above τ_t (3, 10 or 100) and q sets the width. The magnetically dominated upper layers in Blaes et al. motivate the shape, not the values.
  - A body-only law (support at depth, none in the skin).
  - Radial weights with smootherstep transitions, which select the inner disk or the exterior.

**Solver.** The method is relaxation (`solve_bvp`):
- trapezoid discretisation on 6,000 uniform intervals in ln μ, with ln p_g as the variable so pressure stays positive;
- the tail condition at the top and x(1) = 0;
- Newton with a Henyey elimination sweep, damped on the residual;
- continuation in the support amplitude from the /10 solution.

Shooting (the /10 method) is kept as the second method.

**Validation** (`structure/validation11.json`, `structure/forward.json`):
- **Residuals and failures.** Converged residuals are ≤ 6e−12 in all 18 annulus cases and all 13 tracer tables. No row failed. The f = 0 solution equals the /10 shooting solution to 6e−7 H.
- **Equivalence.** Constant f equals the /10 equations with Q replaced by (1 − f)Q, to 1e−15 in x and 4e−14 in p_g/(1 − f). It holds in the vertical equations only.
- **Mesh and top boundary.** The τ = 1 height changes by ≤ 6.9e−7 H (n = 6,000 against 12,000) and ≤ 1e−6 H (top at τ = 1e−8 or 1e−12). The RMS height changes by ≤ 5.5e−6 H.
- **Shooting.** It gives the same τ = 1 height (≤ 6e−7 H) at every annulus and case. Its midplane residual reaches 0.5–2 H at 10–40 r_g for f ≥ 0.5 and for every skin law, so its deep structure is wrong there. Relaxation is decisive.
- **Validity.**
  - No traced table has a row with z(τ = 1)/r > 0.1, a nonpositive pressure or an unconverged row; the excluded weight is 0.
  - The skin laws invert ≤ 0.1% of the column (τ_t = 100: ≤ 1.1%).
  - The body-only law inverts 40–99% of the column at 8–40 r_g and is excluded from recommendations.

**Structure at 8–40 r_g** (all rows in 8–40 r_g of each traced table; extra share = p_x(1) over the weight):

| Case | Force law | τ = 1 height (H) | RMS (H) | Extra share of weight | f at τ = 1 | 40–200 r_g τ = 1 height |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| f0r | f = 0 (/10 structure, relaxation) | 1.06–1.15 | 0.58–0.59 | 0.000 | 0.00 | 1.13–1.63 |
| f25 | f = 0.25 | 1.40–1.50 | 0.77–0.78 | 0.250 | 0.25 | 1.48–2.01 |
| f50 | f = 0.50 | 2.08–2.19 | 1.16 | 0.500 | 0.50 | 2.16–2.73 |
| f70 | f = 0.70 | 3.42–3.56 | 1.91–1.92 | 0.700 | 0.70 | 3.52–4.08 |
| f80 | f = 0.80 | 5.10–5.24 | 2.86–2.88 | 0.800 | 0.80 | 5.21–5.70 |
| skin70-t3 | skin: f_skin 0.70 above τ ≈ 3 | 2.66–2.69 | 0.59 | 0.002 | 0.63 | 2.26–2.67 |
| skin70-t10 | skin: f_skin 0.70 above τ ≈ 10 | 3.21–3.24 | 0.59–0.60 | 0.008–0.016 | 0.69 | 2.77–3.22 |
| skin70-t100 | skin: f_skin 0.70 above τ ≈ 100 | 3.37–3.41 | 0.68–0.76 | 0.071–0.135 | 0.70 | 3.21–3.41 |
| skm70 | skin above τ ≈ 10, matched to f = 0.70 heights | 3.42–3.56 | 0.60 | 0.009–0.017 | 0.71–0.72 | 3.52–4.08 |
| f70-in40w20 | f = 0.70 inside 40 r_g (to 0 by 60) | 3.42–3.56 | 1.91–1.92 | 0.700 | 0.70 | 1.20–3.52 |
| f70-out40w20 | f = 0.70 outside 40-60 r_g | 1.06–1.15 | 0.58–0.59 | 0.000 | 0.00 | 1.13–4.08 |
| f70-rel | f = 0.70, relativistic vertical gravity | 2.28–3.26 | 1.20–1.77 | 0.700 | 0.70 | 3.28–4.03 |

- **Constant support.** It lifts the whole column self-similarly. The τ = 1 height grows as roughly Γ/(1 − f) and the RMS height as 1/(1 − f), the density gradient at τ = 1 stays steep and declining (−34 to −47 per H at f = 0.7), and the extra share of the weight equals f.
- **Where the old Gaussian sits.** Its τ = 1 height lies between f = 0.70 (3.42–3.56 H) and f = 0.72 (3.66–3.80 H) at every annulus. That is 3.53–3.72 H, which is f ≈ 0.71 in photosphere height, but with the wrong interior: RMS 1.0 H against about 2.0 H.
- **Skin support.** Concentrated above τ_t = 10, it raises τ = 1 almost as far (3.2 H with f_skin = 0.7) while the RMS height stays 0.60 H and only 0.8–1.6% of the weight is supported. τ = 1 then lies in a low-density, nearly uniform layer between the slab top (about 1.1 H) and the skin. The density gradient at τ = 1 is about 0 (|d ln ρ/dx| ≤ 4, against 70–100 for f = 0), and the column above 2 H is (1.2–2.7)e−3 of the half column.
- **Matched pair.**
  - **skm70.** The skin law (τ_t = 10, q = 2), with f_skin solved row by row (24 bisections, each a warm relaxation), so that τ = 1 sits at the f = 0.7 height on every row. The match is 7.8e−7 H on all rows in 6.13–200 r_g, with f_skin = 0.709–0.723 at 8–40 r_g and up to 0.80 at 190 r_g.
  - **Unmatched rows.** The seven rows at 6.027–6.122 r_g reach the cap f_skin = 0.95 and stay 0.03–0.31 H short. They carry 1.8e−5 of the thin-disk emission weight.
  - **hg70.** The Gaussian whose RMS height is scaled per row (0.94–1.12) so that its τ = 1 height equals f = 0.7's. Its implied support is of the Gaussian kind: §2 gives a_req/x ≈ 0.72–0.78 at τ = 1 and 34–37% of the weight for the unscaled Gaussian.
  - **What the pair holds fixed.** The three profiles share the E surface: same heights, same radial slope, so the same normals.
- **Radial selection.**
  - f70-in40w20: f = 0.7 inside 40 r_g, removed by 60 r_g.
  - f70-out40w20: support only beyond 40–60 r_g.
  - Both keep the /09 sharp disk boundaries. The transition width is tested where it matters (§4).
- **Relativistic vertical gravity at f = 0.7** compresses the τ = 1 height to 2.28–3.26 H at 8–40 r_g.
- **Fixed one-zone column.** Every case keeps the one-zone column and flux. A disk with real magnetic support would also redistribute its column (Jiang et al. report columns about ten times smaller), so these are sensitivities of the image to the vertical force law, not a model of the scenario-B disk.

## 4. Tracing and the film

**What is fixed.** As in /09–/10: b = 2.06, the prescribed visible source, kinematics, the schedule, calibration, sky and exposure. The thin plane P is frozen. Each case recomputes E (from its own depth-one heights, hence its own normals), the extinction and the vertical depth from its own table.

**Tracer.** `tools/science11/atmosphere11.cpp` (`atm11`) is the /10 tracer plus one option, `vblend=1`. Between model rows it blends τ0 g and τ0 k of the two rows at a fixed offset from each row's own depth-one height, so τ_es = 1 exactly on the interpolated E face. Without the option it reproduces atm10 bit for bit (test).
- **Why the option was needed.** Evaluated on the E surface the tracer actually uses (`checks/esurface.json`, 40,000 radii), the /10 fixed-z/H blending puts that surface at the wrong depth:
  - τ_es up to 8.2 in 6–8 r_g and up to 1.26 in 8–40 r_g for the /10 table, with 2.6–6.4 near the inner edge for the supported tables;
  - τ_es 57–70 at 40–100 r_g in the radial transitions of the inside-only and outside-only cases.
- **With aligned blending** it is 1 to 1e−14 on every table.
- **Effect at zero force.** Aligned against fixed blending on the /10 table changes V/E − 1 by +0.0024 (frame mean), +0.0065 (interior) and +0.0086 points (last frame), and leaves E unchanged. All /11 cases, including the zero-force control f0b (the /10 table retraced), use `vblend=1` and the skin split `vsplit=1`.

**Key rays** (`cpu/probes/`). There are 292 rays: 132 selected bright misses, the largest E changes, hit flips, grazing (tangency) rays and the critical angle at the horizon, 1.25 r_g and the last frame, plus 160 uniform in solid angle. Each is traced with atm11 at steps 0.02 and 0.005 and compared with an independent NumPy reference using aligned blending (`tools/science11_reference.py`), for f70, skm70, skin70-t3 (the thinnest skin) and f80 (the longest tail).
- **Overall.** No hit mismatches, and E agrees within 2.5e−3.
- **V over each ray set.** Within 1.3e−3, and 6.7e−3 for the thinnest skin's hit-flip set.
- **Every larger single-ray difference is explained** (`fine-check.json`):
  - *Grazing rays:* the 65,536-sample reference under-samples the skin by up to 2.7%. At 1,048,576 samples the tracer agrees within 1e−3, and within 4e−5 at the finer step.
  - *Thinnest skin:* the tracer's step costs up to 0.6% per ray, 4e−4 at ds 0.00125.
  - *Photon ring:* one ray lies 1e−7 inside the critical angle and needs a finer orbit. At 1,024 steps per π it is 27% high on skin70-t3 and 0.2% elsewhere; at 4,096 steps it agrees within 3e−4.

  Segments whose endpoints carry little or no opacity are covered by the tangency set and the split refinement.

**Screen.** All 16 candidate tables and controls were traced at the key states at N = 384 (`cpu/screen/`) before the full surveys. The trends were already those below.

### Film

Percent. fm = frame mean over the 27,000 frames, int = ratio of integrated light, interior = the 2,024 strict-interior frames, last = frame 26,999.

| Case | Force law | τ = 1 at 8–40 r_g (H) | V/E−1 fm | int | interior | last | E/P−1 fm | int | interior | last |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10-g10 | old Gaussian (/09, RMS H) | 3.53–3.72 | +1.0047 | +0.8842 | +4.2499 | +6.2398 | +5.179 | +5.346 | +16.454 | +18.625 |
| f0b | f = 0 (/10 structure) | 1.06–1.15 | +0.0296 | +0.0284 | +0.0990 | +0.1172 | +1.489 | +1.565 | +4.579 | +5.040 |
| f25 | f = 0.25 | 1.40–1.50 | +0.0371 | +0.0366 | +0.1198 | +0.1460 | +1.971 | +2.065 | +6.089 | +6.700 |
| f50 | f = 0.50 | 2.08–2.19 | +0.0541 | +0.0564 | +0.1659 | +0.2037 | +2.942 | +3.068 | +9.156 | +10.097 |
| f70 | f = 0.70 | 3.42–3.56 | +0.0964 | +0.1096 | +0.2660 | +0.3433 | +4.933 | +5.098 | +15.617 | +17.607 |
| f80 | f = 0.80 | 5.10–5.24 | +0.1673 | +0.2039 | +0.4150 | +0.5616 | +7.552 | +7.708 | +24.763 | +29.687 |
| skin70-t3 | skin, f_skin 0.70 above τ ≈ 3 | 2.66–2.69 | +0.8726 | +0.8103 | +3.0259 | +3.6293 | +3.813 | +3.929 | +12.086 | +13.391 |
| skin70-t10 | skin, f_skin 0.70 above τ ≈ 10 | 3.21–3.24 | +0.2382 | +0.2276 | +0.7887 | +1.0144 | +4.631 | +4.758 | +14.786 | +16.548 |
| skm70 | skin above τ ≈ 10, heights matched to f = 0.70 | 3.42–3.56 | +0.2521 | +0.2438 | +0.7830 | +1.0082 | +4.934 | +5.099 | +15.622 | +17.614 |
| hg70 | Gaussian, heights matched to f = 0.70 | 3.42–3.56 | +0.9576 | +0.8407 | +4.0418 | +5.9524 | +4.933 | +5.098 | +15.617 | +17.607 |
| f70-in40w20 | f = 0.70 inside 40 r_g | 3.42–3.56 | +0.0965 | +0.1082 | +0.2571 | +0.3310 | +4.458 | +4.551 | +14.691 | +16.618 |
| f70-out40w20 | f = 0.70 outside 40-60 r_g | 1.06–1.15 | +0.0501 | +0.0421 | +0.1422 | +0.1704 | +2.126 | +2.177 | +6.578 | +7.482 |
| f70-rel | f = 0.70, relativistic gravity | 2.28–3.26 | +0.0800 | +0.0872 | +0.2292 | +0.2723 | +4.429 | +4.576 | +14.052 | +15.616 |

### States

E/P − 1 / V/E − 1 (percent) at the key states.

| Case | 300rg | 14rg | 3rg | horizon | 1.25rg | 1rg | last |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10-g10 | -1.20 / +0.022 | +3.87 / +0.447 | +12.90 / +2.568 | +14.76 / +3.235 | +16.45 / +3.946 | +17.23 / +4.756 | +18.62 / +6.240 |
| f0b | -0.43 / +0.004 | +1.16 / +0.020 | +3.63 / +0.068 | +4.15 / +0.082 | +4.60 / +0.100 | +4.79 / +0.108 | +5.04 / +0.117 |
| f25 | -0.54 / +0.005 | +1.52 / +0.027 | +4.84 / +0.083 | +5.52 / +0.101 | +6.12 / +0.119 | +6.37 / +0.128 | +6.70 / +0.146 |
| f50 | -0.77 / +0.008 | +2.24 / +0.044 | +7.27 / +0.115 | +8.30 / +0.139 | +9.19 / +0.163 | +9.58 / +0.182 | +10.10 / +0.204 |
| f70 | -1.17 / +0.018 | +3.68 / +0.095 | +12.28 / +0.186 | +14.03 / +0.221 | +15.62 / +0.261 | +16.36 / +0.278 | +17.61 / +0.343 |
| f80 | -1.67 / +0.027 | +5.49 / +0.188 | +18.79 / +0.306 | +21.62 / +0.350 | +24.30 / +0.382 | +26.36 / +0.453 | +29.69 / +0.562 |
| skin70-t3 | -0.72 / +0.032 | +2.80 / +0.429 | +9.64 / +2.273 | +10.95 / +2.639 | +12.11 / +3.002 | +12.65 / +3.179 | +13.39 / +3.629 |
| skin70-t10 | -0.89 / +0.031 | +3.38 / +0.135 | +11.70 / +0.561 | +13.33 / +0.667 | +14.80 / +0.775 | +15.50 / +0.819 | +16.55 / +1.014 |
| skm70 | -1.17 / +0.061 | +3.68 / +0.153 | +12.28 / +0.554 | +14.04 / +0.661 | +15.63 / +0.772 | +16.36 / +0.812 | +17.61 / +1.008 |
| hg70 | -1.17 / +0.026 | +3.68 / +0.423 | +12.28 / +2.448 | +14.03 / +3.085 | +15.62 / +3.778 | +16.36 / +4.459 | +17.61 / +5.952 |
| f70-in40w20 | -0.43 / +0.019 | +3.37 / +0.093 | +11.43 / +0.186 | +13.14 / +0.217 | +14.70 / +0.252 | +15.41 / +0.266 | +16.62 / +0.331 |
| f70-out40w20 | -1.09 / +0.022 | +1.48 / +0.025 | +4.89 / +0.092 | +5.77 / +0.117 | +6.61 / +0.142 | +6.99 / +0.154 | +7.48 / +0.170 |
| f70-rel | -1.14 / +0.014 | +3.38 / +0.080 | +11.01 / +0.160 | +12.65 / +0.193 | +14.10 / +0.230 | +14.75 / +0.249 | +15.62 / +0.272 |

### Last frame: changes against f0b (paired rays) and origin of the light

Percent of P for the changes. no-hit = rays without an E hit; shares by emission radius of the attenuated no-hit light and of the net V − E. Σ abs(V − E)/E: per-ray absolute differences summed, over total E.

| Case | dE/P | dV/P | d(V−E)/P | no-hit / V | no-hit / net | no-hit 8–40 | no-hit ≥ 100 | no-hit ≥ 180 | net 8–40 | Σ abs(V − E)/E |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10-g10 | +13.585 | +20.864 | +7.279 | 3.9121 | 66.61 | 92.39 | 1.96 | 0.32 | 83.46 | 6.7834 |
| f0b | +0.000 | +0.000 | +0.000 | 0.0096 | 8.19 | 0.00 | 98.15 | 76.92 | 62.64 | 0.1662 |
| f25 | +1.660 | +1.692 | +0.033 | 0.0250 | 17.15 | 4.69 | 46.92 | 35.41 | 77.06 | 0.2005 |
| f50 | +5.057 | +5.158 | +0.101 | 0.0675 | 33.18 | 57.91 | 17.85 | 13.90 | 74.87 | 0.2657 |
| f70 | +12.567 | +12.847 | +0.281 | 0.1816 | 53.07 | 88.10 | 6.64 | 5.70 | 79.45 | 0.4439 |
| f80 | +24.647 | +25.252 | +0.605 | 0.3397 | 60.83 | 91.78 | 4.41 | 2.13 | 76.27 | 0.6872 |
| skin70-t3 | +8.351 | +12.344 | +3.992 | 1.4958 | 42.71 | 91.85 | 4.79 | 1.00 | 78.32 | 4.0753 |
| skin70-t10 | +11.508 | +12.567 | +1.059 | 0.5364 | 53.41 | 84.98 | 8.32 | 2.58 | 72.58 | 1.2720 |
| skm70 | +12.574 | +13.636 | +1.063 | 0.6247 | 62.58 | 82.96 | 11.27 | 3.17 | 78.74 | 1.5741 |
| hg70 | +12.567 | +19.444 | +6.877 | 3.6941 | 65.76 | 92.50 | 2.20 | 0.39 | 84.19 | 6.4803 |
| f70-in40w20 | +11.578 | +11.841 | +0.263 | 0.1819 | 55.15 | 94.13 | 2.25 | 2.25 | 83.10 | 0.4326 |
| f70-out40w20 | +2.442 | +2.502 | +0.060 | 0.0593 | 34.89 | 0.00 | 22.26 | 19.11 | 42.18 | 0.2280 |
| f70-rel | +10.576 | +10.767 | +0.192 | 0.1034 | 38.08 | 68.24 | 11.55 | 9.24 | 72.19 | 0.3273 |

### Sampling: 21 against 41 states (21 − 41, points)

- dense-f70: V/E−1 fm +0.00031, int +0.00014, interior +0.00144; E/P−1 fm +0.01281, int +0.00354, interior +0.01749.
- dense-skm70: V/E−1 fm +0.00082, int +0.00043, interior +0.00646; E/P−1 fm +0.01283, int +0.00356, interior +0.01754.

### Numerics at the key states (setting − main survey, points)

| Case@setting | 14 r_g dV/E | 3 r_g | horizon | last dV/E | last dE/P |
| --- | ---: | ---: | ---: | ---: | ---: |
| f70@blend0 | -0.0004 | -0.0118 | -0.0130 | -0.0124 | +0.0000 |
| f70@ds | -0.0000 | -0.0000 | -0.0000 | -0.0001 | +0.0003 |
| f70@n1536 | -0.0002 | +0.0008 | +0.0011 | +0.0080 | +0.0030 |
| f70@off25 | -0.0002 | +0.0011 | -0.0001 | +0.0063 | +0.0006 |
| f70@orb | -0.0000 | -0.0000 | -0.0000 | -0.0000 | +0.0000 |
| f70@pad15 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| f70@split | -0.0003 | +0.0011 | +0.0010 | +0.0011 | +0.0003 |
| f80@pad15 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| f80@split | -0.0006 | +0.0011 | +0.0011 | -0.0014 | +0.0044 |
| f80@table | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| skin70-t3@pad15 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| skin70-t3@split | +0.0298 | +0.0102 | +0.0097 | +0.0089 | +0.0000 |
| skin70-t3@table | +0.0002 | -0.0000 | +0.0000 | +0.0000 | +0.0000 |
| skm70@blend0 | -0.0006 | -0.0090 | -0.0103 | -0.0130 | +0.0000 |
| skm70@ds | +0.0175 | +0.0015 | +0.0014 | +0.0010 | +0.0003 |
| skm70@n1536 | -0.0003 | +0.0011 | -0.0011 | -0.0215 | +0.0025 |
| skm70@off25 | -0.0004 | +0.0020 | -0.0023 | -0.0141 | +0.0003 |
| skm70@orb | -0.0000 | -0.0000 | +0.0000 | -0.0000 | +0.0000 |
| skm70@pad15 | +0.0000 | +0.0000 | +0.0000 | +0.0000 | +0.0000 |
| skm70@split | +0.0224 | +0.0049 | +0.0047 | +0.0044 | +0.0003 |

**Reading the film table.**
- **E/P is set by the photosphere height.**
  - The three matched structures (uniform f = 0.7, the skin law and the Gaussian at the same heights) give the same E/P − 1 to 0.007 points: frame mean +4.93%, interior +15.62%, last frame +17.61%.
  - Across the constant family, E/P − 1 at the last frame runs +5.04% (f = 0), +6.70% (0.25), +10.10% (0.5), +17.61% (0.7) and +29.69% (0.8).
  - The old Gaussian, +18.62%, sits at the f ≈ 0.71 photosphere height.
- **V/E is set by the structure above the photosphere, not its height.** At identical E the last-frame V/E − 1 is:
  - +0.343% with uniform support;
  - +1.008% with skin support, where τ = 1 sits in a low-density layer;
  - +5.952% for the matched Gaussian, which has the old Gaussian's extended tail.

  Film frame means are +0.096%, +0.252% and +0.958%. The same E height therefore hides V − E residuals that differ by a factor of 17.
- **Scaling with support.**
  - V/E − 1 grows modestly with uniform support: +0.117% (f = 0) to +0.562% (f = 0.8) at the last frame, and ≤ 0.17% as a film mean.
  - It grows strongly when the support sits close to the photosphere: +3.63% at the last frame for τ_t = 3.
- **Radial selection.** Support only inside 40–60 r_g reproduces 92% of the uniform case's last-frame E change (+11.58 against +12.57 points of P) and the same V/E. Support only outside gives +2.44 points and V/E +0.17%. The inner annuli decide the interior film.
- **Relativistic vertical gravity** at f = 0.7 lowers the last-frame E/P − 1 from +17.61% to +15.62% and V/E − 1 from +0.343% to +0.272%.
- **Where the light comes from.** Under supported heights the no-hit light returns to the emitting annuli: 83–94% from 8–40 r_g for f ≥ 0.7 and the skin laws (58% at f = 0.5). At zero force 98% of it comes from beyond 100 r_g (§1).
- **Extrema.** Every extremum over the 21 states is at the last frame, and the departures grow monotonically toward it.
- **Numerical spread at the extrema.**
  - Across the settings below, the last-frame V/E − 1 moves by ≤ 0.022 points and E/P − 1 by ≤ 0.0044.
  - The largest spread, +0.030 points of V/E at 14 r_g, is the finer split on the thinnest skin.
  - Window padding (1.5×), the orbit step (2,048 per π) and the solver mesh of the table (n = 12,000) change nothing at the printed precision. The /10 blending changes the last-frame V/E by −0.012 to −0.013 points.
  - 41 states agree with 21 within 0.0065 points (V/E) and 0.018 points (E/P).
- N = 1536 (four times the rays) moves the last-frame V/E − 1 by +0.008 points (f70) and −0.022 points (skm70), and E/P − 1 by ≤ 0.003. That is the largest numerical spread at the extrema.

## 5. Display (RTX 3050)

**Run.** `tools/science08/replay08.py` (unchanged) on the /11 maps, `display/science08-20261221-002725`, 2 min 32 s for four states and 11 kinds.
- **Device:** GL_RENDERER `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, driver 576.28; the I6 look, sRGB/BT.709, the per-R exposure path. No other GPU or CPU job ran alongside it.
- **States:** 14 r_g (the informative exterior), the horizon, 1.25 r_g (the intermediate checkpoint) and the last frame. The last frame is the largest interior departure, since all departures grow monotonically toward it, and R = 1 has no /05 presentation calibration.
- **Kinds:** P; E and V for the old Gaussian; and E and V for the zero-force structure (f0b), f = 0.7 (f70), the matched skin law (skm70) and the matched Gaussian (hg70).
- **Maps:** the map bases are atm11 traces (4096 × 2048 rays, step 0.02, matched subpixel coverage). The Gaussian bases are the /10 bases by hash.

**Controls.**
- The Gaussian original, plane, E and V frames equal the /10 run's to 0 codes at all four states.
- The volume against the plane matches /10 exactly: 0.11200 / 0.04904 / 0.04697 / 0.04760 of the sphere over 10 codes.
- E for hg70 equals E for f70 exactly (0 codes), because E depends only on the shared heights.
- E for skm70 against E for f70 exceeds 10 codes on 0.0007% of the last-frame sphere, with a maximum of 36.5 codes. That comes from the seven unmatched rows at 6.03–6.12 r_g, where coverage is unchanged.

NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2, driver 3.3.0 NVIDIA 576.28. Fraction of the sphere over 1 / 3 / 10 RGB16/257 maximum-channel codes (percent), mean and max (codes), within the forward 100° window over 10 (percent of the window), and the share of the over-10 area where sky coverage changes.

**14rg**

| Pair | over 1 / 3 / 10 | mean | max | forward 100°, over 10 | coverage share |
| --- | --- | ---: | ---: | ---: | ---: |
| V vs E, f = 0 | 0.0203 / 0.0085 / 0.0012 | 0.019 | 25.0 | 0.00546 | 94% |
| V vs E, f = 0.7 | 0.0451 / 0.0159 / 0.0022 | 0.050 | 37.7 | 0.01091 | 90% |
| V vs E, skin matched | 3.0389 / 0.0877 / 0.0238 | 0.130 | 42.1 | 0.09164 | 99% |
| V vs E, Gaussian matched | 10.2050 / 1.2659 / 0.0338 | 0.309 | 48.3 | 0.13501 | 84% |
| E: f = 0.7 vs f = 0 | 31.7910 / 20.8189 / 1.9367 | 1.622 | 137.2 | 3.34407 | 4% |
| E: f = 0.7 vs old Gaussian | 0.5447 / 0.0033 / 0.0003 | 0.128 | 15.8 | 0.00135 | – |
| E: skin matched vs f = 0.7 | 0.0000 / 0.0000 / 0.0000 | 0.000 | 0.5 | 0.00000 | – |
| V: skin matched vs f = 0.7 | 1.7755 / 0.0738 / 0.0180 | 0.108 | 40.1 | 0.07153 | 100% |
| V: Gaussian matched vs f = 0.7 | 9.6009 / 0.7646 / 0.0275 | 0.277 | 46.5 | 0.10962 | – |
| V vs E, old Gaussian (/09) | 10.5745 / 1.6413 / 0.0355 | 0.326 | 48.9 | 0.14238 | – |
| change of signed V − E, f70 vs f = 0 | 0.0687 / 0.0250 / 0.0033 | – | 37.5 | – | – |
| change of signed V − E, skm70 vs f = 0 | 2.5401 / 0.1058 / 0.0254 | – | 42.1 | – | – |
| change of signed V − E, hg70 vs f = 0 | 9.9316 / 1.0695 / 0.0349 | – | 48.1 | – | – |

Linear light (fraction of P): f70: dE +0.0252, dV +0.0260, d(V − E) +0.0008; skm70: dE +0.0252, dV +0.0263, d(V − E) +0.0011; hg70: dE +0.0252, dV +0.0293, d(V − E) +0.0042.

**horizon**

| Pair | over 1 / 3 / 10 | mean | max | forward 100°, over 10 | coverage share |
| --- | --- | ---: | ---: | ---: | ---: |
| V vs E, f = 0 | 0.2258 / 0.0120 / 0.0060 | 0.019 | 108.2 | 0.01737 | 100% |
| V vs E, f = 0.7 | 0.5383 / 0.1905 / 0.0763 | 0.040 | 92.8 | 0.03178 | 99% |
| V vs E, skin matched | 2.8074 / 0.7770 / 0.2617 | 0.151 | 100.4 | 0.16126 | 82% |
| V vs E, Gaussian matched | 4.6344 / 2.7864 / 1.1874 | 0.503 | 119.3 | 0.38190 | 52% |
| E: f = 0.7 vs f = 0 | 9.5640 / 6.9987 / 3.1388 | 1.181 | 216.3 | 2.32565 | 18% |
| E: f = 0.7 vs old Gaussian | 1.5772 / 0.4926 / 0.1308 | 0.085 | 67.6 | 0.00306 | – |
| E: skin matched vs f = 0.7 | 0.0000 / 0.0000 / 0.0000 | 0.001 | 1.0 | 0.00000 | – |
| V: skin matched vs f = 0.7 | 2.2441 / 0.5601 / 0.1890 | 0.114 | 98.2 | 0.13499 | 91% |
| V: Gaussian matched vs f = 0.7 | 4.4433 / 2.6848 / 1.1138 | 0.466 | 119.2 | 0.31596 | – |
| V vs E, old Gaussian (/09) | 4.7063 / 2.8699 / 1.2376 | 0.527 | 121.0 | 0.41550 | – |
| change of signed V − E, f70 vs f = 0 | 0.4657 / 0.2031 / 0.0824 | – | 109.0 | – | – |
| change of signed V − E, skm70 vs f = 0 | 2.1220 / 0.6914 / 0.2684 | – | 111.0 | – | – |
| change of signed V − E, hg70 vs f = 0 | 4.4679 / 2.6634 / 1.1418 | – | 119.3 | – | – |

Linear light (fraction of P): f70: dE +0.0988, dV +0.1005, d(V − E) +0.0017; skm70: dE +0.0989, dV +0.1055, d(V − E) +0.0066; hg70: dE +0.0988, dV +0.1332, d(V − E) +0.0343.

**1.25rg**

| Pair | over 1 / 3 / 10 | mean | max | forward 100°, over 10 | coverage share |
| --- | --- | ---: | ---: | ---: | ---: |
| V vs E, f = 0 | 0.3558 / 0.0217 / 0.0061 | 0.017 | 103.8 | 0.00598 | 100% |
| V vs E, f = 0.7 | 0.3878 / 0.1531 / 0.0980 | 0.037 | 94.3 | 0.01021 | 100% |
| V vs E, skin matched | 2.1568 / 0.6852 / 0.2319 | 0.136 | 110.4 | 0.04925 | 95% |
| V vs E, Gaussian matched | 4.2850 / 2.1434 / 1.0718 | 0.500 | 119.4 | 0.10553 | 71% |
| E: f = 0.7 vs f = 0 | 6.4652 / 5.1620 / 2.2736 | 1.018 | 203.3 | 0.61181 | 33% |
| E: f = 0.7 vs old Gaussian | 1.0237 / 0.3365 / 0.1381 | 0.074 | 59.8 | 0.00057 | – |
| E: skin matched vs f = 0.7 | 0.0001 / 0.0000 / 0.0000 | 0.001 | 1.1 | 0.00000 | – |
| V: skin matched vs f = 0.7 | 1.7614 / 0.4690 / 0.1791 | 0.100 | 93.9 | 0.04065 | 98% |
| V: Gaussian matched vs f = 0.7 | 3.4657 / 2.0682 / 1.0128 | 0.465 | 118.8 | 0.08763 | – |
| V vs E, old Gaussian (/09) | 4.2281 / 2.2383 / 1.1122 | 0.519 | 121.5 | 0.11030 | – |
| change of signed V − E, f70 vs f = 0 | 0.6055 / 0.1647 / 0.1041 | – | 105.0 | – | – |
| change of signed V − E, skm70 vs f = 0 | 1.9053 / 0.6353 / 0.2387 | – | 110.3 | – | – |
| change of signed V − E, hg70 vs f = 0 | 3.6196 / 1.9634 / 1.0578 | – | 119.4 | – | – |

Linear light (fraction of P): f70: dE +0.1102, dV +0.1122, d(V − E) +0.0020; skm70: dE +0.1103, dV +0.1181, d(V − E) +0.0078; hg70: dE +0.1102, dV +0.1529, d(V − E) +0.0426.

**last**

| Pair | over 1 / 3 / 10 | mean | max | forward 100°, over 10 | coverage share |
| --- | --- | ---: | ---: | ---: | ---: |
| V vs E, f = 0 | 0.3093 / 0.1008 / 0.0045 | 0.016 | 142.6 | 0.00000 | 100% |
| V vs E, f = 0.7 | 0.3913 / 0.2054 / 0.1544 | 0.051 | 91.9 | 0.00030 | 95% |
| V vs E, skin matched | 1.9347 / 0.7684 / 0.3513 | 0.171 | 107.2 | 0.00030 | 86% |
| V vs E, Gaussian matched | 4.6450 / 2.4565 / 1.5997 | 0.802 | 121.8 | 0.00030 | 87% |
| E: f = 0.7 vs f = 0 | 4.5361 / 3.7470 / 1.7944 | 0.956 | 195.8 | 0.00211 | 59% |
| E: f = 0.7 vs old Gaussian | 0.8724 / 0.3132 / 0.1943 | 0.085 | 86.8 | 0.00000 | – |
| E: skin matched vs f = 0.7 | 0.0014 / 0.0013 / 0.0007 | 0.001 | 36.5 | 0.00000 | 0% |
| V: skin matched vs f = 0.7 | 1.5668 / 0.5787 / 0.2780 | 0.122 | 94.0 | 0.00000 | 84% |
| V: Gaussian matched vs f = 0.7 | 4.4333 / 2.4042 / 1.5187 | 0.756 | 121.9 | 0.00000 | – |
| V vs E, old Gaussian (/09) | 4.7744 / 2.5808 / 1.6630 | 0.837 | 125.2 | 0.00030 | – |
| change of signed V − E, f70 vs f = 0 | 0.6622 / 0.2984 / 0.1591 | – | 143.2 | – | – |
| change of signed V − E, skm70 vs f = 0 | 1.9783 / 0.8061 / 0.3559 | – | 144.4 | – | – |
| change of signed V − E, hg70 vs f = 0 | 4.7231 / 2.4570 / 1.5967 | – | 149.7 | – | – |

Linear light (fraction of P): f70: dE +0.1258, dV +0.1287, d(V − E) +0.0029; skm70: dE +0.1258, dV +0.1363, d(V − E) +0.0104; hg70: dE +0.1258, dV +0.1946, d(V − E) +0.0688.

**Reading the display.**
- **The support level changes the E image.** E at f = 0.7 against f = 0 exceeds 10 codes on 1.8–3.1% of the sphere (forward window up to 3.3%), mostly as changes of radiance, not coverage.
- **E at the f = 0.7 height is close to the old Gaussian's E:** 0.0003–0.19% over 10 codes.
- **V against E within each structure follows the film result.** At the last frame it exceeds 10 codes on:
  - 0.0045% (zero force);
  - 0.154% (f = 0.7);
  - 0.351% (matched skin);
  - 1.600% (matched Gaussian), against 1.663% for the old Gaussian.
- **Large isolated differences come from coverage, not numerics.** 52–100% of the over-10-code V − E area lies where the atmosphere's sky coverage differs from the surface's: it occults the sky beyond the E face. With unchanged coverage, the largest V − E difference at the last frame is 6.8 codes (zero force) and 40–42 codes with support.
- **Small area and local peaks are reported separately.** Peaks reach 92–122 codes on areas of 0.15–1.6% of the sphere.
- **No temporal claim.** Four stills establish neither perceptual nor temporal equivalence.

## 6. Decision

**Reference for the film.**
- **The decision.** Keep the electron depth-one surface E as the film reference, with its height taken from a stated support assumption. Keep P frozen. No production switch.
- **Why E is adequate for most of the range.** Under any support that leaves a normally declining density at τ = 1, distributed transfer adds little: V/E − 1 is ≤ 0.17% as a film mean, ≤ 0.42% over the strict interior and ≤ 0.56% at the last frame, for uniform fractions up to f = 0.8. The radially selected and relativistic variants fall inside that range.
- **Where it breaks down.** E is not adequate when the support is concentrated close to the photosphere:
  - above τ ≈ 10: film +0.25%, last frame +1.0%;
  - above τ ≈ 3: film +0.87%, last frame +3.6%;
  - with the old Gaussian's tail at the same height: film +0.96%, last frame +5.95%.
- **The same E height can hide very different V.** With the E surface held identical, the last-frame change of V − E against the zero-force structure spans +0.28 to +6.88 points of P. E alone therefore cannot certify the interior frames.
- **Selective V is warranted** for the strict-interior frames, and from the horizon on, whenever the assumed support has a low-density layer at τ = 1 or an extended tail above it. That covers the skin laws, the Gaussian family and τ_t ≲ 10 in general. Report it as a range over the support law at the chosen height, not as a single value.

**What the evidence constrains.**
- **Gas and radiation alone** fix the zero-force photosphere at 1.06–1.15 H (E/P − 1: film +1.49%, last frame +5.04%).
- **The fraction is not constrained.** Nothing available selects a support fraction or its depth distribution for scenario B. The literature shows magnetic support dominating either the upper layers or the whole column, but in disks of other mass, column and radius, and without a calibration usable here (§2).
- **What follows.** The photosphere height, and with it E/P, remains a measured sensitivity over the open range, as tabulated below. Both 1.1 H and about 3.5 H are illustrative states of one family, not bounds.

| Force assumption | τ = 1 at 8–40 r_g (H) | E/P − 1 film / last (%) | V/E − 1 film / last (%) | Display, last frame (V vs E; E vs f = 0), over 10 codes |
| --- | ---: | --- | --- | --- |
| none (gas + radiation) | 1.06–1.15 | +1.49 / +5.04 | +0.030 / +0.117 | 0.005%; 0.00% |
| uniform f = 0.25 | 1.40–1.50 | +1.97 / +6.70 | +0.037 / +0.146 | – |
| uniform f = 0.50 | 2.08–2.19 | +2.94 / +10.10 | +0.054 / +0.204 | – |
| uniform f = 0.70 | 3.42–3.56 | +4.93 / +17.61 | +0.096 / +0.343 | 0.154%; 1.79% |
| uniform f = 0.80 | 5.10–5.24 | +7.55 / +29.69 | +0.167 / +0.562 | – |
| skin, 0.70 above τ ≈ 3 | 2.66–2.69 | +3.81 / +13.39 | +0.873 / +3.629 | – |
| skin, 0.70 above τ ≈ 10 | 3.21–3.24 | +4.63 / +16.55 | +0.238 / +1.014 | – |
| skin, matched to the f = 0.70 heights | 3.42–3.56 | +4.93 / +17.61 | +0.252 / +1.008 | 0.351%; 1.79% |
| Gaussian at the f = 0.70 heights (old-tail control) | 3.42–3.56 | +4.93 / +17.61 | +0.958 / +5.952 | 1.600%; 1.79% |
| f = 0.70 inside 40 r_g only | 3.42–3.56 | +4.46 / +16.62 | +0.097 / +0.331 | – |
| f = 0.70 outside 40-60 r_g only | 1.06–1.15 | +2.13 / +7.48 | +0.050 / +0.170 | – |
| f = 0.70, relativistic gravity | 2.28–3.26 | +4.43 / +15.62 | +0.080 / +0.272 | – |
| old Gaussian, RMS H (/06-/10) | 3.53–3.72 | +5.18 / +18.62 | +1.005 / +6.240 | 1.663%; – |

**Measurements that would change the decision.**
- **The photosphere height at 8–40 r_g.** Equivalently, the net vertical force (magnetic pressure gradient and tension) carried by the top ~10 electron optical depths, together with the column it acts on. This sets E/P, with a range of 25 points at the last frame across the tested cases.
- **The vertical distribution of that force.** Whether the density at τ = 1 declines, as under body support, or sits in a low-density skin, as under surface support. This decides whether E suffices or selective V is needed.
- **The column.** Global simulations report it about ten times below the one-zone value. A lower column moves τ = 1 independently of the force law.

## 7. Next consequential I9 question (not started)

How high is the τ_es = 1 surface at 8–40 r_g in a scenario-B disk whose vertical structure includes magnetic support? This needs the photosphere height and the density gradient across it, calibrated against a radiation-MHD vertical structure at comparable mass, accretion rate (Ṁ ≈ 0.05 Ṁ_Edd in the 0.1-efficiency convention), radius and column, including the column change. Until then, film comparisons should carry E/P as a height-parameterised band, with selective V for skin-supported cases. /12 is not started.

## 8. Regression

Regression ran on the final sources, `renders/refinements/SCIENCE-01/11/regression/run.log`, from `00fefa4` with nothing uncommitted in `cosmic_engine`, `tools` or `tests`.

| Check | Result |
| --- | --- |
| CPU suite | 352 passed, 84 skipped, exit 0 (233 s). Includes `tests/test_science11.py` (10) and the /06–/10 tests unchanged. |
| Process-isolated GL | 436 passed in 51 files, every file exit 0, no native crashes. Counted from the progress lines (`regression/isolated-counts.txt`); /10's 426 plus the 10 new tests. |
| Conventional one-process GL | Not run: 14.82 GiB of commit headroom, and the suite added 16.7 GiB in SCIENCE-01/02. Every one of its tests ran in the isolated suite. |
| Freezes | All eleven exact: science04, science03, science02, science01, journey04, journey03, journey02, journey01, temporal03, temporal02, temporal01 |
| Sources | Unchanged during the run (HEAD `00fefa4` before and after) |
| GPU device | RTX 3050 confirmed from GL_RENDERER for the display run; no other GPU job ran alongside it or the GL suite |

Added after the regression began: the report, the records, and a table-formatting fix in `tools/science11_tables.py` (a markdown header containing pipes; CPU only, not exercised by the suites).

## 9. Performance and resources

These are offline throughput figures, not interactive frame intervals. GPU work ran alone. Most CPU surveys ran alongside other CPU jobs (map bakes, convergence runs, the single-threaded inversion), so their wall times are upper bounds.

- **Structure (Python, single thread).**
  - Relaxation of all 199 rows at n = 6,000: about 1–2 min per support law, including the continuation. 24 warm bisections give the row-matched table in about 20 min.
  - Shooting is about as fast but unreliable at 8–40 r_g.
  - The inversion and manufactured checks took 1 h 55 min of wall time, CPU-starved; most of it was the pure-Python local integrations.
- **Surveys** (atm11, 14 OpenMP threads, N = 768, 21 states).
  - Trace time 9–24 s per state. Total 354–712 s per case, including reduction. f0b took 382 s and f70 359 s while running with less contention.
  - 41 states: 774–943 s. N = 1536, run alone: 35–53 s of trace per state.
  - The skin split costs up to about 2× on the thin-skin tables.
- **Maps** (4096 × 2048 rays per state).
  - Tabulated profiles: 27–273 s per state, slowest at 14 r_g.
  - Analytic Gaussian (hg70): 11–22 s.
- **Display** (RTX 3050, GL_RENDERER confirmed, driver 576.28).
  - 2 min 32 s for 4 states × 12 presentations.
  - Presentation of one 2048 × 1024 equirectangular frame including readback: median 155–173 ms; first presentation 152–441 ms.
  - Process peak 1.20 GiB, commit 1.65 GiB, available video memory 3.93 GiB of 4 GiB.
- **Not measured:** interactive frame intervals and isolated GPU execution time. Nothing in /11 changes the interactive renderer.
- **Disk.** The /11 working files take 3.1 GiB, mostly profile tables of 95–134 MB each and per-ray pair files. C: had 45–48 GiB free.

## 10. Reproducibility, files and rollback

**Code** (commit `00fefa4`, branch `science-01-iteration-11` from `b2f5b2e`).
- **New tools:**
  - `tools/science11_support.py`: inversion, support laws, shooting and relaxation solvers.
  - `tools/science11_structure.py`: invert, forward, validate, table, match and hgauss.
  - `tools/science11_checks.py` (E surface) and `tools/science11_clarifications.py`.
  - `tools/science11_survey.py`, `tools/science11_analysis.py`, `tools/science11_tables.py`.
  - `tools/science11_reference.py`, `tools/science11_probes.py`, `tools/science11_finecheck.py`.
  - `tools/science11_maps.py`, `tools/science11_display.py`, `tools/science11_coverage.py`, `tools/science11_bundle.py`.
  - `tools/science11/` (atmosphere11.cpp, build, survey scripts, reconstruct.py, README with every command).
  - `tests/test_science11.py`.
- **Unchanged:** every /06–/10 tool, production code, shaders, presets, defaults, master and Phase 6.

**Records.** This report, [SCIENCE-01-10-clarifications.md](SCIENCE-01-10-clarifications.md), PHYSICS, BENCHMARKS, DECISIONS, PROJECT_STATUS, snapshots and requirements.

**Artifacts** in `renders/refinements/SCIENCE-01/11/`:
- `brief/`, `clarifications/`, `structure/`, `checks/`;
- `cpu/` (models, screen, surveys, conv, pairs, probes);
- `tables/`, `maps/`, `display/`, `analysis/`, `regression/`;
- `independent-review.zip`.

Large arrays stay local, listed with hashes in the bundle's `local-files.json`.

**Bundle check** (`tools/science11_bundle.py`, after the regression):
- 45.4 MiB and 248 entries. CRC OK, no duplicate paths, no local paths.
- The report and the clarifications are byte-identical to `docs/`.
- The patch applies to a clean export of `b2f5b2e`.
- All 25 changed code files equal the regression sources except `tools/science11_tables.py`, which was committed after the regression (§8).
- The compact RGB16 evidence decodes exactly.
- The standalone `reconstruct.py` runs on the extracted bundle (exit 0) and reproduces the inversion, state, film and display numbers.
- 280 large working files stay local with hashes.

**Rollback.** Nothing in production changed. To discard /11, check out `b2f5b2e` (the completed /10 state) or delete the branch; the files outside the repository are working outputs only.

## 11. Assumptions, approximations and limitations

- **What stays fixed.** The analysis keeps the one-zone column, flux, grey closure, linear heating per mass, Newtonian vertical gravity (relativistic tested once), the prescribed visible source with b = 2.06, and the /09 sharp disk boundaries at 6 and 200 r_g. Each case changes only the vertical force law.
- **The added force is an illustrative fraction of gravity.** It is not a magnetic model: no field geometry, no tension and pressure decomposition, no buoyancy or time dependence, and no consistent change of column or heating. A real magnetically supported disk would also redistribute its column.
- **No stability analysis.** Static inversions (the body-only law, ≤ 1.1% of the column for τ_t = 100) are flagged, not analysed.
- **Shooting fails** for 8–40 r_g in the supported cases (§3). Relaxation is decisive there, and the /10 zero-force heights are confirmed by both methods.
- **Unmatched rows.** The matched skin law leaves seven rows at 6.03–6.12 r_g unmatched, with weight 1.8e−5. Their display trace is the 36.5-code peak on 0.0007% of the last-frame sphere.
- **Stills only.** Four stills; no temporal or perceptual equivalence is claimed.
- **Probes.** Single-ray probes resolve every outlier (§4), but a ray within 1e−7 of the critical angle needs 4,096 orbit steps per π. Survey sums move by 0 at 2,048 steps.
- **Literature.** Used for context only; the Jiang et al. full texts were partially retrieved.

