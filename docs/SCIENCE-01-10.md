# SCIENCE-01/10 — Can the disk support the atmosphere we render?

Improvement SCIENCE-01, iteration 10. Branch `science-01-iteration-10`, from the completed /09 tip `8eb29f0`.
- **Brief:** `SCIENCE-01-10-Codex.md`, logged verbatim in [requirements.md](../requirements.md).
- **Production:** the thin C200 plane and working combination `65a8995d90f64873`, unchanged.
- **Scope kept:** analysis only. No default, preset, production shader, master, Phase 6, publishing or push. I8 closed, I9 open. The /08 and /09
  evidence is untouched.

Notation:
- **Models:** P is the frozen thin plane, E the electron depth-one surface, V the distributed transfer.
- **Profiles:**
  - the /09 Gaussian (RMS height H, the one-zone H);
  - the /08 tails p = 1.5 and p = 3 (same column and RMS height);
  - "solved": the grey hydrostatic structure of this iteration (§2);
  - "quad" and "rel": the solved structure with the quadratic heating law or the relativistic vertical gravity, one change at a time;
  - "rmsg": the Gaussian with each row's RMS height set to the solved one, a shape-against-height control.
- **Units:** "points" are percentage points. "% of P" is a change in a sphere sum divided by the Gaussian's plane sum at the same state.
  x = z/H.

## Summary

- **/09 review corrections** are reproduced from the existing /09 outputs and recorded in
  [SCIENCE-01-09-corrections.md](SCIENCE-01-09-corrections.md). Key ones:
  - 768² rays per state, not 768 × 1024;
  - combined-taper maxima of +0.06016 (Gaussian, R = 1), +0.10081 (p = 1.5, R = 1.25) and +0.03532 (p = 3, last frame) points of
    100 (V − E)/P, so the blanket 0.03 ceiling fails;
  - the separation of the four kinds of intervention;
  - the 8–40 r_g radial shares.
- **The force check reproduces.** Under the brief's closure the Gaussian half column of RMS height H carries 37.03–37.27% more weight
  than gas pressure and radiation force support, at the rows nearest 8, 10, 14, 16, 20, 30 and 40 r_g. Analytic and numerical integration
  agree to 1e-6.
  - **Why:** the disk is radiation-pressure dominated (P_g0/W = 0.3–1.2%). The one-zone code sets H = κF0/(cQ) × (1 + P_g/P_rad)
    through a weight m0 Q H, which assumes a mean height H. A Gaussian of RMS height H has mean height √(2/π) H and weight 0.798 m0 Q H,
    while the radiation force supplies only half of the one-zone weight.
  - **What it is:** a pressure-budget statement about the closure, not a brightness error.
- **A grey hydrostatic disk is a slab with a thin skin, not a Gaussian.**
  - **Method:** constant heating per mass, the grey Eddington closure, gas plus radiation, Newtonian vertical gravity, the one-zone column
    held fixed.
  - **Shape:** radiation support makes the density nearly uniform up to x ≈ Γ ≈ 0.99, above which a gas-pressure skin falls off as a
    Gaussian of width √ε ≈ 0.02–0.03 H.
  - **Heights:** τ_es = 1 lies at 1.06–1.15 H, against 3.53–3.69 H for the Gaussian, and τ = 0.01 at 1.09–1.19 H, against 4.60–4.75 H.
    The RMS height is 0.58 H.
  - **Validity:** every row of the table has a supported static solution with no inverted layer.
  - **Checks:** a second method (shooting from the midplane in height) agrees to 1e-7 in the depth-one height. The isothermal gas-only
    limit recovers the analytic Gaussian to 6e-11. The force balance holds to 2e-7.
  - **Quadratic heating** F = F0(1 − μ²) gives a similar photosphere (1.09–1.20 H), but 80–87% of its column has density increasing
    upward: statically balanced, Rayleigh–Taylor unstable.
  - **Relativistic gravity** (comoving vertical tidal acceleration Q r/(r − 3)) compresses it to 0.76–1.05 H.
- **Effect on the film.** The sharp support, wall convention, source law, b = 2.06, kinematics, schedule, calibration and exposure are as in
  /09; only density and scattering depth change. Values are frame means over 27,000 frames (strict interior in brackets):

  | Profile | V/E − 1 | E/P − 1 | V/P − 1 | Last frame V/E − 1 | Last frame E/P − 1 |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | Gaussian (/09) | +1.005% (+4.250%) | +5.179% (+16.454%) | +6.305% (+21.414%) | +6.240% | +18.625% |
  | p = 1.5 (/08) | +1.592% (+7.011%) | +6.224% (+19.948%) | | +9.956% | +23.200% |
  | p = 3 (/08) | +0.557% (+2.255%) | +4.188% (+13.212%) | | +3.125% | +14.658% |
  | RMS-matched Gaussian | +0.545% (+2.168%) | +2.934% (+9.133%) | | +2.639% | +10.076% |
  | **Solved** | **+0.027% (+0.093%)** | **+1.489% (+4.579%)** | +1.517% (+4.676%) | **+0.109%** | **+5.040%** |
  | Solved, quadratic heating | +0.024% (+0.080%) | +1.534% (+4.714%) | | +0.094% | +5.189% |
  | Solved, relativistic gravity | +0.026% (+0.094%) | +1.362% (+4.238%) | | +0.113% | +4.681% |

  - **The V − E distinction collapses.** At the last frame V − E falls from 7.40% to 0.114% of P. The no-hit share of V falls from 3.91% to
    0.010%. A supported structure has no extended grazing atmosphere to emit.
  - **E itself moves more than any previously tested variant.** The surface sits a third as high, so E/P − 1 falls from +5.18% to +1.49%
    over the film and from +18.6% to +5.0% at the last frame. That is far outside the /08 family (p = 3: +4.19% film, +14.7% last).
  - **Shape against height.** At the last frame the RMS-matched Gaussian removes 61% of the V − E residual (7.40 → 2.90% of P) and 63%
    of the E change (−8.55 of −13.58 points of P). The slab-and-skin shape removes the rest. Lowering the height accounts for most of both;
    the shape takes the remaining V − E residual almost to zero.
  - **Sampling bound:** 41 states move the solved film values by ≤ 0.004 points.
  - **Numerical spread** at the key states: ≤ 0.04 points in the E and V changes and ±0.005 points in (V − E)/P.
- **RTX display** (fraction of the sphere over 10 codes, matched I6 presentation; the Gaussian controls equal /09 to 0 codes):

  | State | E solved vs E | V solved vs V | V vs E, Gaussian | V vs E, solved | Change of the signed V − E residual |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | 300 r_g (exterior control) | 0.062% | 0.063% | 0.000% | 0.000% | 0.000% |
  | 14 r_g | 2.80% | 6.05% | 0.036% | 0.001% | 0.037% |
  | horizon | 3.26% | 4.07% | 1.24% | 0.006% | 1.20% |
  | 1.25 r_g | 2.38% | 3.17% | 1.11% | 0.006% | 1.10% |
  | last frame | 1.91% | 3.37% | 1.66% | 0.005% | 1.66% |

  Under the supported structure E and V are indistinguishable on the display (≤ 0.006% of the sphere). Both differ from the Gaussian
  versions on 2–6% of the sphere.
- **Decision.**
  - **E for film comparisons:** keep it. Under any supported structure tested, V and E agree to 0.03% over the film and 0.11% at the last
    frame. The surface is adequate, but only once its height comes from a supported structure.
  - **Full V:** matters only where the atmosphere is extended above what gas and radiation support. In this model that requires extra
    (magnetic or turbulent) support that is not constrained here. V stays the reference for such interior claims.
  - **The tested profile range needs revising.** The /08 family (p = 1.5–3, all with RMS H and a photosphere at 2.9–4.2 H) does not contain
    the supported solution: depth one at 1.1 H, RMS 0.58 H. The range should run from the solved structure (no extra support) to an
    extended atmosphere whose support is stated explicitly.
- **Remaining physical uncertainty:**
  - magnetic or turbulent support (Blaes et al. find magnetically supported upper layers in radiation-dominated disks), which would raise
    the photosphere and restore an upper atmosphere;
  - the grey LTE closure with gas and radiation temperatures identified;
  - the heating profile (the quadratic law is unstable);
  - the one-zone column and H;
  - the disk beyond 200 r_g;
  - the prescribed visible source, which is kept fixed here to isolate geometry.
- **Next material I9 question (not started):** how much non-thermal (magnetic or turbulent) vertical support the scenario-B annuli at
  8–40 r_g carry, and so where the photosphere actually lies between 1.1 H and about 3.5 H. That sets E/P by up to about 3.7 points over the
  film and about 13.6 at the last frame, and decides whether full V is ever needed.

## 1. Starting point, review and the force check

- **Checkout.** `science-01-iteration-09` at `8eb29f0`, clean apart from the owner's untracked archives. The /10 branch was cut there.
  /09 is recorded as accepted with corrections.
- **Inputs confirmed** (`structure/force_check.json`):
  - **Scenario B:** M = 1e9 M_sun (1.988e39 kg), L = 0.03 L_Edd = 3.771e38 W (L_Edd 1.257e40 W), η = 0.05719, Ṁ = 7.337e22 kg/s,
    r_g = 1.4766e12 m.
  - **Flux:** F0 is the Page–Thorne flux per face in the gas frame, e.g. 3.46e10 W/m² at 8 r_g (T_eff 27,953 K) and 1.41e10 W/m² at
    20 r_g.
  - **Columns:** Σ is the two-sided surface density and τ0 = κ_es Σ/2 the one-sided scattering depth (κ_es = 0.034 m²/kg, μ = 0.62).
  - **Model table:** the one-zone recomputation (`tools/light02_scenario.vertical`) reproduces H and τ0 of the /09 table exactly (test).
- **Meaning of H.**
  - **One-zone:** H solves (1/2) Σ Ω² H = P_g + P_rad at the midplane, a weight with mean height H.
  - **/06–/09 transfer:** reused it as the RMS height of a Gaussian.
  - **Here:** H is kept as the comparison scale x = z/H only.
- **Support deficit** (constant heating per mass, grey Eddington closure, T0⁴ = 3F0(τ0/2 + 2/3)/(4σ)):

  | r (r_g) | τ0 | Γ = κF0/(cQH) | P_g0/W | ΔP_rad/W | Deficit (analytic) | Deficit (numerical) |
  | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
  | 8.00 | 4,436 | 0.9856 | 0.0121 | 0.6176 | 0.37034 | 0.37034 |
  | 9.94 | 2,749 | 0.9950 | 0.0042 | 0.6235 | 0.37230 | 0.37230 |
  | 14.15 | 2,397 | 0.9966 | 0.0028 | 0.6246 | 0.37265 | 0.37265 |
  | 16.21 | 2,488 | 0.9966 | 0.0029 | 0.6245 | 0.37263 | 0.37263 |
  | 20.14 | 2,790 | 0.9960 | 0.0033 | 0.6242 | 0.37252 | 0.37252 |
  | 30.26 | 3,862 | 0.9934 | 0.0055 | 0.6225 | 0.37199 | 0.37199 |
  | 39.71 | 5,030 | 0.9899 | 0.0084 | 0.6203 | 0.37126 | 0.37126 |

  - **Numerical method:** quadrature in height for the weight, in column for the radiation force, and the closure integral for T0.
  - **The value of 0.37** is 1 − (Γ/2)/√(2/π) less the small gas term.
- **Force residuals** (`structure/residuals.csv`; required gas pressure ∫(Qz − κF/c) dm minus the gas pressure the profile provides,
  against column and height):
  - **Integrated residual at the midplane (the deficit):** p = 1.5 0.330–0.334; Gaussian 0.370–0.373; p = 3 0.409–0.410. Lighter tails
    are worse supported at the same RMS height, because their mass sits higher on average.
  - **In the scattering layers** the integrated residual is small (≤ 1.9e-3 of W at τ = 1). The missing support is in the body of the
    column, not in the layers that form E.
  - **Local residual** (per unit column, Qz − κF/c − dP_g/dm): positive almost everywhere (under-supported). It is negative (locally
    over-supported) on 0.2% of the Gaussian column and 0.6–5.6% of the p = 1.5 column.
- **Missing support or freedom.** The deficit says the analytic profiles are not equilibria under this closure. A static equilibrium needs
  different density (as solved below), different heating, different gravity, or extra support (magnetic, turbulent). §2 changes the density
  with everything else held, then tests one heating and one gravity alternative. Extra support is left as an explicit, unconstrained
  uncertainty.

## 2. The minimal vertical model

- **Equations** (`tools/science10_vertical.py`). Dimensionless ζ = z/H, μ = m/m0 (0 at the top, 1 at the midplane), P = P_gas/(m0 Q H):
  - dP/dμ = ζ − Γ f(μ), where f = F/F0 = 1 − μ for constant heating per mass;
  - dζ/dμ = −ε(μ)/P, where ε = k_B T/(μ_mol m_p Q H²);
  - closure σT⁴ = (3/4) F0 (τ0 ∫0^μ f + 2/3).
  - **Radiation pressure** enters once, through the force (equivalent to d(P_g + P_rad)/dm = Qz).
  - **Boundaries:** ζ(1) = 0 and f(1) = 0 give reflection symmetry with zero pressure gradient at the midplane. The top boundary is the
    exact isothermal hydrostatic tail at τ = 1e-10, a Gaussian in ζ − Γf of variance ε.
  - **No height is prescribed** and no pressure is clipped. A shot whose pressure reaches zero counts as too low.
  - **Solution method:** RK4 in ln μ, bisection on the top height, vectorised over all rows.
  - **Second method:** shooting from the midplane in height on the central pressure.
- **Results at the seven radii** (`structure/solutions.json`, `structure/annulus_profiles.csv`). Each cell gives the τ = 1 height /
  RMS height (both in H) / inverted-column fraction:

  | r (r_g) | Solved | Quadratic heating | Relativistic gravity | τ = 1 height, p = 1.5 | Gaussian | p = 3 |
  | ---: | --- | --- | --- | ---: | ---: | ---: |
  | 8.00 | 1.155 / 0.587 / 0 | 1.197 / 0.734 / 0.80 | 0.756 / 0.373 / 0 | 4.414 | 3.689 | 2.993 |
  | 9.94 | 1.081 / 0.581 / 0 | 1.112 / 0.732 / 0.85 | 0.769 / 0.407 / 0 | 4.229 | 3.565 | 2.920 |
  | 14.15 | 1.062 / 0.580 / 0 | 1.089 / 0.731 / 0.87 | 0.845 / 0.458 / 0 | 4.176 | 3.529 | 2.899 |
  | 16.21 | 1.063 / 0.580 / 0 | 1.091 / 0.731 / 0.86 | 0.874 / 0.473 / 0 | 4.190 | 3.539 | 2.904 |
  | 20.14 | 1.070 / 0.580 / 0 | 1.099 / 0.731 / 0.86 | 0.917 / 0.494 / 0 | 4.235 | 3.569 | 2.922 |
  | 30.26 | 1.097 / 0.582 / 0 | 1.130 / 0.732 / 0.84 | 0.995 / 0.525 / 0 | 4.361 | 3.653 | 2.972 |
  | 39.71 | 1.127 / 0.584 / 0 | 1.165 / 0.733 / 0.82 | 1.048 / 0.541 / 0 | 4.462 | 3.721 | 3.011 |

  Heights at τ = 10 / 1 / 0.1 / 0.01 (in H), with the r_g scale, the density gradient and the high-altitude columns:

  | r (r_g) | Solved | Gaussian | Solved τ = 1 height (r_g) | d ln ρ/dx at τ = 1, solved | Column above 1 H, solved | Column above 3 H, Gaussian |
  | ---: | --- | --- | ---: | ---: | ---: | ---: |
  | 8.00 | 1.120 / 1.155 / 1.176 / 1.194 | 3.055 / 3.689 / 4.238 / 4.729 | 0.039 | −71 | 0.044 | 0.0027 |
  | 14.15 | 1.038 / 1.062 / 1.076 / 1.088 | 2.865 / 3.529 / 4.098 / 4.603 | 0.157 | −102 | 0.021 | 0.0027 |
  | 20.14 | 1.045 / 1.070 / 1.085 / 1.096 | 2.913 / 3.569 / 4.133 / 4.634 | 0.230 | −101 | 0.023 | 0.0027 |
  | 39.71 | 1.098 / 1.127 / 1.145 / 1.160 | 3.092 / 3.721 / 4.266 / 4.755 | 0.370 | −85 | 0.037 | 0.0027 |

  - **Gaussian density gradient at its depth one:** d ln ρ/dx = −x = −3.5. The solved skin is 25–30 times steeper.
  - **Columns** are fractions of the half column. The solved structure has no column above 1.2 H, while 0.27% of the Gaussian lies above
    3 H.
  - **The quadratic heating** puts little heat near the top, so the radiation-supported layer becomes denser upward: a density inversion over
    most of the column. It is static in the grey model but convectively and Rayleigh–Taylor unstable, so a static grey model is not a
    complete description there.
  - **The relativistic correction** raises Q by r/(r − 3) (1.6 at 8 r_g, 1.08 at 40 r_g) and compresses the slab accordingly.
- **Validation** (`structure/validation.json`, tests):
  - **Mesh and top boundary** (3,000–12,000 steps; τ_top 1e-8–1e-12): the τ = 1 height is unchanged to 1e-7, the RMS height to 6e-6.
  - **Second method:** identical depth-one heights (7 digits) and RMS heights (3e-7).
  - **Isothermal gas-only test** (radiation off): the analytic erfc profile to ≤ 6e-11.
  - **Force balance** on the returned arrays: ≤ 1.7e-7 of QH. Column, midplane symmetry and zero midplane gradient hold.
  - **Luminosity:** F(0) = F0 by construction, and the closure's radiative flux is F(m).
- **The full disk** (`cpu/models/solved.json`):
  - **Coverage:** all 199 rows (6.0001–600 r_g) solve, with none failed, unsupported or inverted.
  - **Near 6 r_g** F0 → 0, the rows become gas-supported (Γ → 0) and τ0 < 1 at the first rows.
  - **Beyond 100 r_g** Γ falls (0.94 at 100, 0.83 at 192), so the gas skin thickens and depth one rises to 1.34–1.62 H.
  - **Profile tables:** written on x = 0–10 in steps of 5e-4. g(x) and k(x) agree with ∫k = g to 2e-4 (median) and 1.8e-3 at worst, at
    g ≈ 1e-9.
  - **Radial resolution** was checked with a table solved on the /09 refined radii, at the geometric midpoints (§5).
- **Fallbacks** (labelled MIXED, sensitivity only):
  - **Outer:** the old Gaussian beyond 150 r_g with a 10 or 40 r_g smootherstep;
  - **Inner:** the Gaussian where τ0 < 10, a factor-10 transition.
  - No equilibrium fails, so no fallback is required; these quantify the poorly constrained rows (§4).

## 3. The tracer and its checks

- **Tracer.** `tools/science10/atmosphere10.cpp` is the /09 tracer plus `vprof=` (tabulated g and k per row, blended linearly between rows at
  fixed x, so k stays the derivative of g) and `vsplit=` (recursive midpoint splitting where ln k changes by more than 0.5, or where
  |Δx|√κ > 0.25).
  - **Depth-one faces** come from the model table written with the profile. The face normal comes from the face's radial slope, as in /09.
  - **Without `vprof`** the output is the /09 tracer's bit for bit (test).
  - **The tabulated Gaussian** reproduces /09 to ≤ 1e-6 per ray and to every printed digit of the survey (e.g. last frame +6.2398%, film
    +1.00468%).
- **The skin needs splitting.** Without it the coarse nodes overestimate the skin's emission: the last-frame (V − E)/P is 0.132% unsplit
  against 0.114% split, and 0.111% at the finest setting.
- **Independent reference** (`tools/science10_reference.py`, the /09 reference with tabulated shapes; `cpu/probes/`). 256 rays (bright
  misses, the most changed hits, hit flips, critical directions, uniform samples at four states) × 5 profiles, with the tracer at steps 0.02
  and 0.005:
  - **P and E:** ≤ 3e-6 summed per set; no hit mismatches. One near-critical ray at 1.25 r_g differs by 9e-4 identically in every
    profile, so it is orbit sensitivity, not profile.
  - **V, solved:** ≤ 1.2e-3 summed per set and ≤ 5.8e-3 per ray, except one hit-flip ray (2.5%) and line-of-sight depths of bright misses
    (≤ 4%).
  - **Finer runs (step 0.00125, 262,144 reference samples)** show the tracer stable to 1e-5 while the reference moves toward it. The
    disagreement is the reference's uniform under-sampling of the 0.02 H skin (`cpu/probes/fine-check.txt`).
  - **The mixed outer-fallback table** shows the same pattern, with larger reference errors (up to 48% at 65,536 samples; ray 206 agrees to
    1e-4 at 262,144).
  - **Gaussian:** ≤ 1.3e-4 summed.
- **The inherited approximations** were checked for tabulated profiles:
  - **The chord correction** uses the table's own curvature κ = −d²ln k/dx².
  - **Window and cutoff** follow the table's cutoff (x = 3.55 for the solved profile, where τ0 g = 1e-12; 9 for the Gaussian, keeping the
    /09 window exactly).
  - **Padding** the window by 1.5 changes nothing (§5).

## 4. Film and state results

Paired against the /09 Gaussian on identical rays (`tables/analysis10.json`). The table gives percent of P; each cell is
E/P − 1 / V/P − 1 / V/E − 1, followed by the change d(V − E)/P against the Gaussian:

| State | Gaussian | Solved | d(V − E)/P | RMS-matched Gaussian | p = 1.5 | p = 3 |
| --- | --- | --- | ---: | --- | --- | --- |
| 300 r_g | −1.203 / −1.181 / +0.022 | −0.433 / −0.429 / +0.003 | −0.019 | −0.767 / −0.753 / +0.014 | −1.472 / −1.446 / +0.026 | −0.957 / −0.946 / +0.012 |
| 14 r_g | +3.869 / +4.333 / +0.447 | +1.163 / +1.185 / +0.021 | −0.443 | +2.246 / +2.490 / +0.238 | +4.642 / +5.363 / +0.689 | +3.131 / +3.397 / +0.258 |
| 5 r_g | +8.778 / +10.418 / +1.508 | +2.482 / +2.521 / +0.039 | −1.601 | +4.947 / +5.837 / +0.848 | +10.471 / +13.051 / +2.335 | +7.147 / +8.070 / +0.861 |
| horizon | +14.759 / +18.471 / +3.235 | +4.152 / +4.232 / +0.077 | −3.631 | +8.280 / +10.210 / +1.783 | +17.742 / +23.693 / +5.054 | +11.938 / +13.945 / +1.793 |
| 1.25 r_g | +16.447 / +21.042 / +3.946 | +4.602 / +4.702 / +0.096 | −4.494 | +9.166 / +11.532 / +2.168 | +19.855 / +27.810 / +6.637 | +13.245 / +15.738 / +2.201 |
| 1 r_g | +17.234 / +22.810 / +4.756 | +4.790 / +4.895 / +0.100 | −5.471 | +9.554 / +12.146 / +2.365 | +20.836 / +31.094 / +8.489 | +13.850 / +16.568 / +2.387 |
| last | +18.625 / +26.027 / +6.240 | +5.040 / +5.154 / +0.109 | −7.288 | +10.076 / +12.981 / +2.639 | +23.200 / +35.466 / +9.956 | +14.658 / +18.241 / +3.125 |

- **Common movement against difference** (last frame): dE = −13.58 and dV = −20.87 points of P. The common part is −17.23 and the
  difference −7.29. The paired absolute changes (|dE| 15.47, |dV| 23.10) exceed the signed ones by 14% and 11%: mostly dimming, with some
  redistribution between rays.
  - **Hit changes:** no ray gains an E hit. 4,836 rays that hit in the Gaussian miss in the solved profile, because they pass over the lower
    surface: dE −4.89 and dV −5.62 points. The 69,491 kept hits dim by dE −8.69 and dV −10.32. Rays without a hit lose dV −4.93.
- **No-hit share and radial origin.** The no-hit share of V falls from 3.91% to 0.010% at the last frame (horizon 0.84% → 0.003%). The
  remaining V − E has no grazing component to locate, and ray labels are not used to infer a boundary effect.
- **One change at a time.** Quadratic heating and relativistic gravity move the film V/E − 1 by ≤ 0.003 points and the film E/P − 1 by
  +0.045 and −0.127 points from the solved baseline (interior +0.135 and −0.341 points). Small next to the 3.7-point step from the Gaussian.
- **Fallbacks.**
  - **The low-column inner rows** (τ0 < 10, Gaussian) change nothing (≤ 1e-4 points).
  - **The outer rows,** replaced by the old Gaussian beyond 150 r_g, put grazing light back: film V/E − 1 +0.291% (10 r_g transition) or
    +0.110% (40 r_g), strict interior +0.885% or +0.394%, and at the last frame V − E 1.27% or 0.56% of P.
  - The result depends on the transition width, so the outer rows matter only through an atmosphere that the solved structure does not
    have. The mixed tables are sensitivities, not solved disks.
- **Film** (21 states; frame 24,975 is the horizon; 2,024 strict interior frames). The changes from the Gaussian in V/E − 1 are −0.977
  (frame mean), −0.858 (integrated) and −4.157 (strict interior) points. For E/P − 1 they are −3.690, −3.781 and −11.875 points.
  - **The interior's share** of the integrated excess drops from 15.3% (Gaussian) to 10.4% (solved).
  - **41 states:** solved film V/E − 1 changes by ≤ 0.0003 points and E/P − 1 by ≤ 0.004; for the Gaussian by ≤ 0.0016 and 0.019.

## 5. Convergence

Each setting traced the solved profile and was compared with the /09 Gaussian at the same setting (`cpu/conv/`; /09
`cpu/conv/base@SETTING`). The settings were angular grid N 1536, path step 0.00625, orbit step B 2048, nodes offset a quarter step,
jittered nodes, search padding 1.5, finest splitting (step 0.003125, vdl 0.1, vdx 0.05) and the refined radial table:

| State | (V − E)/P, solved: main [range] | dE/P: main [range] | dV/P: main [range] |
| --- | --- | --- | --- |
| 14 r_g | 0.0211 [0.0205, 0.0213] | −2.705 [−2.705, −2.704] | −3.148 [−3.149, −3.146] |
| 5 r_g | 0.0394 [0.0343, 0.0427] | −6.296 [−6.321, −6.296] | −7.897 [−7.925, −7.896] |
| horizon | 0.0806 [0.0775, 0.0822] | −10.607 [−10.611, −10.601] | −14.238 [−14.245, −14.237] |
| 1 r_g | 0.1046 [0.0991, 0.1091] | −12.444 [−12.449, −12.438] | −17.914 [−17.919, −17.913] |
| last | 0.1140 [0.1109, 0.1191] | −13.585 [−13.605, −13.579] | −20.873 [−20.910, −20.873] |

- Padding and the orbit step change nothing.
- Unsplit tracing (excluded from the ranges) raises (V − E)/P by up to 0.12 points at 14 r_g. That is a resolution artefact the splitting
  removes.

## 6. Display (RTX 3050)

- **Run.** `tools/science08/replay08.py` (unchanged) on the /10 maps, `display/science08-20261220-181255`.
  - **Device:** GL_RENDERER `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, driver 576.28; I6 look, sRGB/BT.709, the per-R exposure
    path.
  - **States:** the 300 r_g opening (exterior control), 14 r_g, the horizon, 1.25 r_g (peak intermediate checkpoint) and the last frame.
  - **The largest interior departure** is at the last frame; the departures grow monotonically toward it. R = 1 has no /05 presentation
    calibration, and it is not distinct (dE −12.44 against −13.58 points of P at the last frame), so 1.25 r_g stands in for it.
  - **Kinds:** seven per state (P; E and V for the Gaussian, solved and RMS-matched profiles). No other GPU job ran.
- **Controls.** The Gaussian frames equal the /09 run's to 0 codes at the four shared states. The copied /09 map bases equal a fresh atm10
  trace exactly (`maps/validate-vs-09.json`).
- **Matched changes.** Each cell gives the fraction of the sphere over 1 / 3 / 10 codes, then the mean and max (codes); the last column is
  the within-window fraction over 10 codes in the forward 100° window:

  | State | Change | Fraction over 1 / 3 / 10, mean, max | Forward 100°, over 10 |
  | --- | --- | --- | ---: |
  | 300 r_g | E solved vs E | 1.59 / 0.38 / 0.062%, 0.06, 94 | 0.31% |
  | 300 r_g | V solved vs V | 1.71 / 0.44 / 0.063%, 0.07, 94 | 0.32% |
  | 14 r_g | E solved vs E | 32.2 / 21.6 / 2.80%, 1.74, 137 | 4.43% |
  | 14 r_g | V solved vs V | 33.0 / 22.7 / 6.05%, 2.04, 136 | 7.30% |
  | horizon | E solved vs E | 9.65 / 6.70 / 3.26%, 1.25, 213 | 2.47% |
  | horizon | V solved vs V | 10.6 / 8.17 / 4.07%, 1.75, 202 | 3.02% |
  | horizon | change of the signed V − E residual | 4.59 / 2.74 / 1.20%, 0.52, 121 | 0.40% |
  | 1.25 r_g | E solved vs E | 6.56 / 5.24 / 2.38%, 1.08, 202 | 0.65% |
  | 1.25 r_g | V solved vs V | 7.62 / 6.28 / 3.17%, 1.57, 198 | 0.76% |
  | last | E solved vs E | 4.66 / 3.86 / 1.91%, 1.03, 195 | 0.002% |
  | last | V solved vs V | 6.38 / 5.50 / 3.37%, 1.81, 194 | 0.003% |
  | last | change of the signed V − E residual | 4.80 / 2.59 / 1.66%, 0.84, 149 | 0 |
  | last | V solved vs E solved | 0.32 / 0.10 / 0.005%, 0.02, 143 | 0 |

  - **Where:** at the last frame the E change sits down 42%, left 31%, right 22% (shares of the over-10 area). At 14 r_g it sits left 55%,
    front 25%, right 20%.
  - **RMS-matched Gaussian against solved E:** 0.88% (last) to 1.60% (horizon) of the sphere over 10 codes, the shape effect at fixed RMS
    height.
  - **Linear light** (maps, before the display transform) matches the surveys: last-frame dE −13.6% and dV −20.9% of P.
  - **Coverage:** the sky covered by E falls by 1.0% of the sphere at the last frame (V 2.1%), as the lower surface hides less.
- **Evidence:** lossless RGB16 with the standalone decoder for the last frame and 1.25 r_g (`analysis/compact-rgb16-*.npz`, all seven
  kinds, round trip exact), and view sheets for every state.
- **Scope:** stills only. No film-wide display or temporal claim is made from them.

## 7. Timing and memory

- **CPU tracer**, MSVC `/O2 /openmp /fp:precise`, 14 threads:
  - `rays` survey per state: 3.5–7.9 s for the tabulated Gaussian and 6.4–15.2 s for the solved profile with splitting (21 states:
    245 s against 354 s including the reduction);
  - map trace, 4096 × 2048 rays: 3–13 s (Gaussian and RMS-matched) and 9–138 s (solved; 14 r_g the slowest);
  - vertical solve for 199 rows: about 40 s (NumPy, 6,000 steps, 70 bisections).
- **RTX display.** Presentation timing as in /08 and /09 (upload, glare and present, float readback between `ctx.finish()` calls):
  - median repeat 154–175 ms, first call 155–438 ms;
  - process peak 0.88 GiB working set, 1.1 GiB commit;
  - GL_NVX 3.93 of 4.00 GiB available;
  - GPU 58–60 °C.
  - GPU execution time alone is not measured.

## 8. Decision, uncertainty and the next question

- **E for film comparisons.** Adequate, conditional on a supported height. With a structure that gas and radiation support, V/E − 1 is
  +0.027% over the film, +0.093% in the strict interior and ≤ +0.11% at the last frame, with numerical spread ±0.005 points. E with the
  Gaussian height is not adequate as a geometry: it overstates the disk's gain over the plane by 3.7 film points and 13.6 points at the last
  frame.
- **Where full V still matters.** Only if the atmosphere is extended beyond what gas and radiation support. This iteration cannot constrain
  that; Blaes et al. show magnetically supported layers in radiation-dominated disks. Keep V as the selective interior reference for any
  extended-atmosphere case, and report the bracket from the solved structure (no extra support) to the Gaussian or p = 1.5 family (extended
  support).
- **The tested profile range needs revising.** The supported solution lies outside the /08 family in every height measure. Future profile
  families should be parameterised by their support (or photosphere height), not by tail shape at a fixed RMS H.
- **Assumptions:**
  - one-zone column and H;
  - constant κ_es;
  - grey LTE Eddington closure with gas and radiation temperatures identified;
  - constant heating per mass (one alternative tested);
  - plane-parallel, static, Newtonian vertical gravity (relativistic correction tested);
  - no magnetic or turbulent support;
  - the visible source still prescribed by T_eff, so only geometry changes.
- **Not claimed:** a unique physical atmosphere or a universal bound.
- **Next material I9 question (not started):** constrain the non-thermal vertical support of the 8–40 r_g annuli, which places the
  photosphere between 1.1 H and about 3.5 H. Options: from the literature on magnetically supported radiation-dominated disks, or with a
  parameterised support term in this solver. That is the remaining freedom that decides E's height (up to about 3.7 film points) and
  whether V matters at all. /11 is not started.

## 9. Regression

Regression ran on the final sources, `renders/refinements/SCIENCE-01/10/regression/run.log`, from `08c5f0a` with nothing uncommitted in
`cosmic_engine`, `tools` or `tests`.

| Check | Result |
| --- | --- |
| CPU suite | 342 passed, 84 skipped, exit 0 (164 s). Includes `tests/test_science10.py` (11), and the /06–/09 tests unchanged. |
| Process-isolated GL | 426 passed in 50 files, every file exit 0, no native crashes. Counted from the progress lines (`regression/isolated-counts.txt`); /09's 415 plus the 11 new tests. |
| Conventional one-process GL | Not run: 13.76 GiB of commit headroom, and the suite added 16.7 GiB in SCIENCE-01/02. Every one of its tests ran in the isolated suite. |
| Freezes | All eleven exact: science04, science03, science02, science01, journey04, journey03, journey02, journey01, temporal03, temporal02, temporal01 |
| Sources | Unchanged during the run (HEAD `08c5f0a` before and after) |
| GPU device | RTX 3050 confirmed from GL_RENDERER for the display run; no other GPU job ran alongside it or the GL suite |

Added after the regression began: the report, the records, and a packaging fix in `tools/science10_bundle.py` (the compact RGB16 evidence was excluded by a size cap meant for the model tables; CPU only, not exercised by the suites).

## 10. Files and artifacts

- **Code (tracked, commit `08c5f0a`):**
  - `tools/science10/`: tracer, Windows wrapper, build, `grid.sh`, `grid-conv.sh`, `reconstruct.py`, README with commands.
  - `tools/science10_{corrections,vertical,structure,survey,reference,analysis,probes,maps,display,bundle}.py`.
  - `tests/test_science10.py`: 11 cases.
- **Data (tracked):** `tools/data/science10/`: bundle README, `analysis10.json`, `force_check.json`, `validation.json`.
- **Records:** this report; [SCIENCE-01-09-corrections.md](SCIENCE-01-09-corrections.md).
- **Local, under `renders/refinements/SCIENCE-01/10/`:**
  - `brief/`, `corrections/`, `structure/`;
  - `cpu/`: profile tables (`.vprof`, 95 MB each, hashed in the bundle), surveys, conv, probes, per-ray pairs, logs. The watcher log of a
    failed hand-off is kept as `conv-watcher-failed.log`: the convergence script was then started by hand.
  - `tables/`, `maps/`, `display/`, `analysis/`, `regression/`, `independent-review.zip`.

## 11. Limits, and how to restore the baseline

- **Limits:**
  - **Static grey model:** no non-LTE, no Compton temperature, no radiation MHD, no convection or instability.
  - **Support:** magnetic and turbulent support are not included.
  - **Display:** five stills.
  - **Recorded HEAD:** the display run recorded `8eb29f0`; the /10 code was committed afterwards as `08c5f0a`. Every map source the runner
    hashes was unchanged.
- **Rollback:**
  - The /10 code is commit `08c5f0a` plus the records commit. Revert them to return to the /09 tree.
  - No default, preset, shader or master was touched. Production remains the thin C200 plane with working combination
    `65a8995d90f64873`.
