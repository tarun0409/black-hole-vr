# Project status

## SCIENCE-01 / 16 · 2026-12-22 (delivered; independent review pending)

**I9 open.** Branch `science-01-iteration-16` from `82b1528`. [Report](SCIENCE-01-16.md); bundle `renders/refinements/SCIENCE-01/16/independent-review.zip`. /15 recorded as accepted (conditional Compton-exchange experiment); clarifications in [SCIENCE-01-15-clarifications.md](SCIENCE-01-15-clarifications.md).
- **Question:** does recombination change the light seen during the fall?
- **Findings:** LTE recombination alone changes the film's light by at most 3.1% where all controls pass. Hydrogen bound-free opacity raises it by 26-114% at the last frame (E/E0 0.888 skin70, 0.654 skinmu, 1.065 none-C1) and by 53-91% at the opening on the credible domain: the photosphere absorbs the disk's own ultraviolet light, cool layers warm (68 r_g 7,700 -> 10,900 K) and Compton exchange falls from 0.105 to 0.024 F0 at 14 r_g. The heating law stops mattering for skin70 (ramp against uniform at the last frame -30.4% -> -0.4%; within 6% in the band even with a tenth of the hydrogen opacity). E/P - 1 at the last frame stays +13.9% / +6.8% / +4.7%. V/E - 1 at the last frame under C: +0.90 +- 0.02% (skin70), +8.21 +- 0.10% (skinmu), +0.38 +- 0.09% (none-C1), against +0.88, +7.89 and +0.24% under A. Credible domain 6.1-100 / 6.1-108 / 6.1-93 r_g; 45-52% of the solved light at the opening and 0.5-0.8% at the last frame lies outside it. LTE is doubtful at 7-43 r_g in skin70 (n = 2 and 3 populations 2-3.4x), and metals could move the 14 r_g band by up to 12-24%. 987 of 1,097 states accepted (77 of them balanced but outside /15's strict stopping rule); failures at 6.03-6.15 r_g and beyond 108-147 r_g recorded.
- **Recommended:** Keep the prescribed source in the film, labelled, and E as the geometric reference. For physical comparisons use the source with bound-free opacity (model C or D) instead of /15's. Next I9 decision (not started): let the density respond to the solved temperature and opacity, or close the physical-source question.
- **Regression:** On the final sources `5e24c69`: CPU 405 passed / 84 skipped; process-isolated GL 489 passed in 56 files, none skipped, no native crashes; all eleven freezes exact on the RTX 3050. The conventional one-process GL run was skipped (12.7 GiB of commit free, about 16.7 needed).
- **Next:** independent review. Stop before /17, deployment or production changes.

## SCIENCE-01 / 15 · 2026-12-22 (delivered; accepted by independent review as a conditional Compton-exchange experiment; force table and depth label corrected in /16)

**I9 open.** Branch `science-01-iteration-15` from `911b463`. [Report](SCIENCE-01-15.md); bundle `renders/refinements/SCIENCE-01/15/independent-review.zip`. /14 recorded as accepted (conditional free-free energy experiment); clarifications in [SCIENCE-01-14-clarifications.md](SCIENCE-01-14-clarifications.md).
- **Question:** can Compton scattering balance the disk atmosphere?
- **Findings:** With Compton exchange the original uniform heating gives a finite, converged atmosphere on every fixed column and radius solved (387 states over five structures; emergent flux within 7.1e-6 F0 and local balance within 2.1e-8 F0 where T_eff >= 1e4 K); at zero coupling it fails as in /14, and T_top scales as 1/lambda. Supported domain 6.124-72.68 r_g (theta_e <= 6.1e-4); only the innermost 0.003 r_g is relativistic, in gas already excluded as too cool. Uniform heating leaves the skin above tau_es 0.01 out of force balance (up to 2.4 g). The /14 gap between heating controls does not close for skin70 (rho/ramp at g = 7: 1.77 -> 1.74): the ramp withholds heat from the photosphere itself (tau_es < 2.4), while uniform and rho agree within 7%. Film, last frame, uniform heating: skin70 E/E0 0.669 and E/P - 1 +12.95% (ramp 0.466, +14.25%), skinmu 0.520 and +6.56%, none-C1 0.497 and +4.41%. Compton exchange changes the stills by <= 3 codes against /14 for the same heating law. V integration repaired (path step; table source read at equal column fraction): the published /14 V/E values were 0.4-0.8 points too low; now V/E - 1 at the last frame is +0.83% (skin70), +7.91% (skinmu), +0.21% (none-C1) under uniform heating, and hardly depends on the heating law (<= 0.16 points).
- **Recommended:** Keep the prescribed source in the film, labelled, and E as the geometric reference. The uniform-heating Compton source is the first that closes the energy budget without an arbitrary control; use it only as a labelled comparison source. Next I9 decision (not started): add bound-free opacity to the same solver (hydrogen alone is 1.0-1.8 x free-free at 550 nm in the photosphere), or close the physical-source question.
- **Regression:** On `fe45bd1`: CPU 387 passed, 84 skipped; process-isolated GL 471 passed in 55 files, no native crashes; all eleven freezes exact. Conventional one-process GL not run (13.3 GiB of commit headroom against about 16.7 needed).
- **Next:** independent review. Stop before /16, deployment or production changes.

## SCIENCE-01 / 14 · 2026-12-22 (delivered; accepted by independent review as a conditional free-free energy experiment; V/E values corrected in /15)

**I9 open.** Branch `science-01-iteration-14` from `5e2d38c`. [Report](SCIENCE-01-14.md); bundle `renders/refinements/SCIENCE-01/14/independent-review.zip`. /13 recorded as accepted (fixed-temperature transfer experiment); clarifications in [SCIENCE-01-13-clarifications.md](SCIENCE-01-13-clarifications.md).
- **Question:** can the atmosphere radiate the power supplied to it?
- **Findings:** Uniform heating is inadmissible for the free-free continuum: T >= (q0/(A rho))^2 diverges in tenuous gas at every radius and structure (mass above 1e6 K 1.1e-7 to 2.7e-3), although the global flux still closes. Two controls that move <= 0.5% of the power close the budget at all radii solved (surface 6.5e-4, depth 6.7e-4 F0, worst layer 8.1e-3), removing the /13 flux defects. The balanced optical flux is 28-50% of a T_eff blackbody (550 nm, 14.149 r_g); visible light agrees between controls within 4%, but the infrared that Doppler shifts bring into the film does not for skin70 (2 um 0.67 against 0.53). Film: E_new/E0 0.25-0.64; skin70 last-frame E/P - 1 +16.53% -> +12.92% (rho) / +14.24% (ramp), skinmu +7.29% -> +6.50 / +6.59%, none-C1 +5.04% -> +4.40 / +4.46%. V/E - 1 at the last frame falls slightly and agrees between controls (skin70 +1.06% -> +0.46 / +0.41%; skinmu +8.98% -> +7.56 / +7.80%). Omitted Compton exchange amounts to 0.21-0.25 F0 (reduced columns) and 1.3-3.7 F0 (C = 1), would cool the rho control's hot layers and warm the ramp's cold ones, and removes the divergence.
- **Recommended:** Keep E as the geometric film reference with the prescribed source labelled as such; adopt no spectrum from /13 or /14. Next I9 decision (not started): include Compton exchange in the coupled transfer and energy equations, uniform heating first, or stop pursuing a physical source for the film.
- **Regression:** CPU 378 passed, 84 skipped; process-isolated GL 462 passed in 54 files, every file exit 0, no native crashes; conventional one-process GL not run (14.9 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact on the first attempt; sources unchanged at `a35641f`.
- **Next:** independent review. Stop before /15, deployment or production changes.

## SCIENCE-01 / 13 · 2026-12-21 (delivered; accepted by independent review as a fixed-temperature transfer experiment, clarifications recorded in /14)

**I9 open.** Branch `science-01-iteration-13` from `74e505e`. [Report](SCIENCE-01-13.md); bundle `renders/refinements/SCIENCE-01/13/independent-review.zip`. /12 recorded as accepted (conditional sensitivity study); clarifications in [SCIENCE-01-12-clarifications.md](SCIENCE-01-12-clarifications.md).
- **Question:** does the prescribed source predict the light that escapes?
- **Findings:** The solved spectra (free-free + electron scattering, Feautrier, fixed /12 temperature) fail energy closure in every case (free-free C = 1 +36-40% from hot deep layers; reduced columns 0.47-1.06 x F0, grey 0.12-0.99); they are not diluted blackbodies (free-free fits 8-21% rms) and darken less toward the limb (b ~ 1.5-1.75 at 550 nm against 2.06). Optical free-free light thermalises near tau_es 1-3, the bolometric light at tau_es 12-90; the /12 one-zone tau* tracked only the uniform profile. In the film the solved spectra lower E/P - 1 in every case: film mean by 0.08-0.32 points, strict interior by 0.5-2.2, last frame by 0.8-3.5 (skin70-C0.1 +16.53% -> +13.06%); raw, flux-normalised and cool-masked variants agree within 0.35 points; the cause is the non-Planck spectral shape sampled at E's larger Doppler factors. Absolute brightness (E_new/E0 0.31-1.03) and colour are conditional on the failed energy budget. On identical selected rays V and E change alike (V_new/V0 = E_new/E0 within 0.01-0.02); no-hit V light dims to 0.34-0.43. RTX display: the spectral change covers 2.9-9.5% of the sphere over 10 codes, 10-30x the change between support laws; coverage unchanged; controls equal /12 to 0 codes. A first pass clamped g at 4 (the film reaches 8.63) and was superseded (kept as *-g4).
- **Recommended:** E stays the film reference for geometry and relative light with a stated spectral uncertainty (E/P interior +-3.5 points, film mean +-0.3); the prescribed blackbody stays a labelled artistic source, neither confirmed nor replaced; no colour factor. Next I9 decision (not started): whether to solve an energy-conserving (radiative-equilibrium) LTE temperature before any spectral source enters the film.
- **Regression:** CPU 368 passed, 84 skipped; process-isolated GL 452 passed in 53 files, every file exit 0, no native crashes; conventional one-process GL not run (10.65 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact (temporal02 verified in a standalone rerun after an in-run MemoryError at 2.9 GiB free); sources unchanged at `f98bd75`.
- **Next:** independent review. Stop before /14, deployment or production changes.

## SCIENCE-01 / 12 · 2026-12-21 (delivered; accepted by independent review as a conditional sensitivity study, clarifications recorded in /13)

**I9 open.** Branch `science-01-iteration-12` from `95f0571`. [Report](SCIENCE-01-12.md); bundle `renders/refinements/SCIENCE-01/12/independent-review.zip`. /11 recorded as accepted (conditional study); clarifications in [SCIENCE-01-11-clarifications.md](SCIENCE-01-11-clarifications.md).
- **Question:** can the disk column and support be constrained together?
- **Findings:** The /11 row blending lost or double-counted column (g(0) down to 0.921 at the inner edge, 0.967 in the radial transition); a column-preserving anchored blending (atm12 vblend=2) fixes it, and the error was optically hidden (photosphere heights within 0.007 H, film <= 1e-5 points, stills <= 0.1 code). At fixed support in absolute optical depth, reducing the one-sided column to 0.1 or 0.04 changes the photosphere by -0.02 to -0.20 H and the last-frame E/P by -0.09 to -0.59 points and V/E by +0.09 to +0.30 points. Attaching the same skin support to the column fraction instead drops the photosphere to 1.5 H at C = 0.1, E/P by 9.3 points and raises V/E to +8.98% at the last frame (+2.17% film). Jiang et al. 2019 (free full text) publishes no inner profiles; its Rosseland polar-path depths and ~6 deg photosphere are not comparable observables. RTX last frame, V vs E over 10 codes: 0.15-0.19% (uniform), 0.28-0.29% (skin), 1.49% (column-fraction).
- **Recommended:** E stays a conditional film reference (support acting in optical depth, a stated photosphere height, any column 0.04-1 x: V/E <= 0.26% film, <= 1.11% last); selective V for shelf-like atmospheres (skin, column-fraction, extended tails); support level and distribution unconstrained, so keep the conditional range; stop force-law sweeps. Next I9 question (not started): validity of the prescribed thermal source where E forms (scattering-dominated, non-LTE, colour correction).
- **Regression:** CPU 359 passed, 84 skipped; process-isolated GL 443 passed in 52 files, every file exit 0, no native crashes; conventional one-process GL not run (12.49 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `b655606`.
- **Next:** independent review. Stop before /13, deployment or production changes.

## SCIENCE-01 / 11 · 2026-12-21 (delivered; accepted by independent review as a conditional study, clarifications recorded in /12)

**I9 open.** Branch `science-01-iteration-11` from `b2f5b2e`. [Report](SCIENCE-01-11.md); bundle `renders/refinements/SCIENCE-01/11/independent-review.zip`. /10 recorded as accepted (conditional); clarifications in [SCIENCE-01-10-clarifications.md](SCIENCE-01-10-clarifications.md).
- **Question:** how much extra support would change the image?
- **Findings:** The old Gaussian's photosphere height (3.53–3.72 H) needs an extra upward force of 72–73% of gravity at τ_es = 1, equivalent to uniform support f ≈ 0.71 of gravity (70% of the weight) or to f_skin ≈ 0.72 above τ ≈ 10 (0.9–1.7% of the weight, interior a 0.6 H slab). E/P follows the photosphere height (last frame +5.04% at f = 0, +17.61% at f = 0.7, +29.69% at f = 0.8; film +1.49 / +4.93 / +7.55%); V/E follows the structure above it: at identical E the last-frame V/E − 1 is +0.34% (uniform), +1.01% (skin), +5.95% (Gaussian tail). Uniform support to f = 0.8 keeps V/E − 1 ≤ 0.17% over the film. The radiation-dominated vertical equations are exponentially ill-conditioned (relaxation replaces shooting); the /10 row interpolation misplaced the thin E surface (fixed by aligned blending, ≤ 0.009 points at zero force). RTX display at the last frame, V vs E over 10 codes: 0.15% (uniform), 0.35% (skin), 1.60% (Gaussian tail); E at f = 0.7 vs f = 0, 1.8%.
- **Recommended:** keep E as the film reference with its height from a stated support assumption; selective V for interior frames when support is concentrated near the photosphere or the tail is extended (the same E height hides V − E changes of +0.28 to +6.88 points of P at the last frame); the support level is not constrained, so carry E/P as a height-parameterised sensitivity. P frozen; no production switch. Next I9 question (not started): the photosphere height and gradient at 8–40 r_g in a magnetically supported scenario-B disk with its column, calibrated against radiation MHD.
- **Regression:** CPU 352 passed, 84 skipped; process-isolated GL 436 passed in 51 files, every file exit 0, no native crashes; conventional one-process GL not run (14.82 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `00fefa4`.
- **Next:** independent review. Stop before /12, deployment or production changes.

## SCIENCE-01 / 10 · 2026-12-20 (delivered; accepted by independent review conditional on the grey static model, clarifications recorded in /11)

**I9 open.** Branch `science-01-iteration-10` from `8eb29f0`. [Report](SCIENCE-01-10.md); bundle `renders/refinements/SCIENCE-01/10/independent-review.zip`. /09 recorded as accepted; corrections in [SCIENCE-01-09-corrections.md](SCIENCE-01-09-corrections.md).
- **Question:** can the disk support the atmosphere we render?
- **Findings:** Under the brief's closure (constant heating per mass, grey Eddington, gas plus radiation) the Gaussian half column of RMS height H lacks 37.03-37.27% of its weight in support at 8-40 r_g (analytic and numerical agree; the disk is radiation dominated and the one-zone H assumes a mean height H). The grey hydrostatic solution with the one-zone column is a near-uniform slab up to about Gamma H with a gas skin of width 0.02-0.03 H: tau_es = 1 at 1.06-1.15 H against 3.53-3.69 H for the Gaussian, RMS height 0.58 H; all 199 rows supported, none inverted; a second method, the isothermal analytic limit and mesh and top-boundary refinement agree to 1e-7. Quadratic heating gives a similar photosphere but an 80-87% inverted (unstable) column; relativistic vertical gravity compresses it to 0.76-1.05 H. In the film transfer (all else as /09) V and E nearly coincide: V/E - 1 +0.027% over the film, +0.093% in the strict interior, +0.109% at the last frame (Gaussian +1.005 / +4.250 / +6.240%), no-hit share of V 0.010%; but E itself falls: E/P - 1 +1.489% over the film, +4.579% interior, +5.040% last (Gaussian +5.179 / +16.454 / +18.625%), outside the /08 family (p = 3 +4.188% film). An RMS-matched Gaussian takes 61% of the last-frame V - E residual and 63% of the E change; the shape takes the rest. Numerical spread <= 0.04 points (E, V changes), +-0.005 points ((V - E)/P); 41 states within 0.004 points. RTX display (sphere over 10 codes): E solved vs E 1.9-3.3% inside the horizon and 2.8% at 14 r_g, V solved vs V 3.2-6.0%, V vs E under the solved structure <= 0.006% (Gaussian 1.24-1.66%). MIXED outer fallback (old Gaussian beyond 150 r_g) restores up to 1.27% of P of V - E at the last frame, depending on the transition width.
- **Recommended:** keep E for film comparisons, with its height from a supported structure (V and E agree to 0.03% over the film once supported); keep full V as the selective interior reference only for atmospheres extended beyond gas and radiation support, reported as a bracket from the solved structure to the Gaussian or p = 1.5 family; revise the tested profile range (parameterise by support or photosphere height, not tail shape at fixed RMS H). Next I9 question (not started): the non-thermal (magnetic or turbulent) vertical support of the 8-40 r_g annuli, which places the photosphere between 1.1 H and about 3.5 H. Production plane, crop and working combination `65a8995d90f64873` unchanged.
- **Regression:** CPU 342 passed, 84 skipped; process-isolated GL 426 passed in 50 files, every file exit 0, no native crashes; conventional one-process GL not run (13.76 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `08c5f0a`.
- **Next:** independent review. Stop before /11, deployment or production changes.

## SCIENCE-01 / 09 · 2026-12-20 (delivered; accepted by independent review, corrections recorded in /10)

**I9 open.** Branch `science-01-iteration-09` from `cdd021b`. [Report](SCIENCE-01-09.md); bundle `renders/refinements/SCIENCE-01/09/independent-review.zip`. /08 recorded as accepted; corrections in [SCIENCE-01-08-corrections.md](SCIENCE-01-08-corrections.md).
- **Question:** which disk boundary actually changes the interior view?
- **Findings:** No disk boundary measurably changes the interior view. C2 tapers of the column at the inner edge (0.05, 0.25, 1 r_g) and the outer rim (1, 5, 20 r_g), alone and together, with H and T held and E recomputed (no face where τ0 ≤ 1), change D = V − E at the interior states by at most 0.03% of P (last-frame baseline 7.40%; profile spread ±4–5 points), additively (interaction ≤ 1e-5 points), for p = 2, 1.5 and 3; the strict-interior film V/E − 1 by ≤ 0.04 points; on the RTX display the signed V − E residual by ≤ 0.042% of the sphere over 10 codes at the last frame (V vs E 1.66%). Numerical spread of those changes 0.01–0.02 points. The no-hit light is emitted at 8–40 r_g (median 15–17 r_g at the last frame, 0.003% below 7 r_g); the /08 'inner edge 54%' was a geometric label. The inner column is self-tapered: 6–7 r_g supplies 3.6% of the last-frame residual. The outer rim matters only at the opening: a taper replaces the black-wall convention by a lit lateral face, V/E − 1 at 300 r_g +0.35% (20 r_g taper) to +35.6% (0.05 r_g), with no convergent zero-width limit; film frame mean +0.03 to +0.27 points, integrated ≤ 0.007, strict interior ≤ 0.006; display ≤ 0.16% of the sphere over 10 codes at the opening. A sharp inner displacement exposes a hot lateral face (D ×76 of P) unless the black-wall rule is mirrored at the inner edge (then +0.37% of P).
- **Recommended:** decision unchanged: the depth-one surface for the film; full distributed transfer as the selective interior reference bracketed over the vertical tail; the hybrid a diagnostic only. Next I9 question (not started): the vertical structure of the upper atmosphere at 8–40 r_g; the outer-rim treatment second, only if the opening frames carry a scientific claim; plunging-region gas untested. Production plane, crop and working combination `65a8995d90f64873` unchanged.
- **Regression:** CPU 331 passed, 84 skipped; process-isolated GL 415 passed in 49 files, every file exit 0, no native crashes; conventional one-process GL not run (13.74 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `55140dd`.
- **Next:** independent review. Stop before /10, deployment or production changes.

## SCIENCE-01 / 08 · 2026-12-20 (delivered; accepted by independent review, corrections recorded in /09)

**I9 open.** Branch `science-01-iteration-08` from `0b6dade`. [Report](SCIENCE-01-08.md); bundle `renders/refinements/SCIENCE-01/08/independent-review.zip`. /06 and /07 recorded as reviewed.
- **Question:** does the upper atmosphere require a separate interior reference?
- **Findings:** At b = 2.06 the interior excess of distributed emission over the depth-one surface is genuine grazing emission from the upper atmosphere: no missed roots, deep columns or missing depth-one solutions; no-hit rays stay ≥ 3.5 H high at τ_v < 0.5 but are optically thick along the line of sight (89% of their light beyond τ = 1). At the last frame no-hit rays carry 66.6% of the net (3.91% of V), almost all on rays crossing the support's edge cylinders inside the window: the inner ISCO edge 54%, the outer rim 12%. V/E − 1 film / interior frames / last frame: Gaussian +1.005 / +4.25 / +6.24%; p = 3 +0.557 / +2.26 / +3.12%; p = 1.5 +1.592 / +7.01 / +9.96%; matched depth one p = 3 / 1.5 +0.705 / +1.303% film, +4.28 / +8.22% last; proper height and rotation aloft ≤ 0.003 points; ±5% shear −0.11 / +0.09 film, −0.38 / +0.32 last; combinations +0.51 to +1.77% film, +2.97 to +10.55% last (interaction ≤ 0.3 points). Interior frames (7.5% of the film) hold 14–16% of the film's integrated excess; 1 − E/V at the last frame 2.9–9.6%. Numerical spread ≤ 0.04 points. RTX display (5 r_g, horizon, 1.25 r_g, last), V vs E over 10 codes: Gaussian 1.15 / 1.24 / 1.11 / 1.66%, p = 1.5 up to 2.66%, p = 3 down to 0.11%; change of the signed V − E residual (p = 1.5) up to 2.63%. The hybrid (E on E rays, V elsewhere) recovers 66% of the last-frame gap but 2% at 5 r_g and seams at the hit boundary (0.9% of boundary pairs over 10 codes beyond both models).
- **Recommended:** keep the depth-one surface for the film; use full distributed transfer selectively for the final interior, bracketed over the vertical tail; the hybrid is a diagnostic, not a reference; next consequential I9 issue the inner-edge convention (not started). Production plane, crop and working combination `65a8995d90f64873` unchanged.
- **Regression:** CPU 314 passed, 84 skipped; process-isolated GL 398 passed in 48 files, every file exit 0, no native crashes; conventional one-process GL not run (14.18 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `3b4b6d5`.
- **Next:** independent review. Stop before /09, deployment or production changes.

## SCIENCE-01 / 07 · 2026-12-19 (delivered; independent review pending)

**I9 open.** Branch `science-01-iteration-07` from `d74a7ab`. [Report](SCIENCE-01-07.md); bundle `renders/refinements/SCIENCE-01/07/independent-review.zip`. /06 review recorded; corrections in [SCIENCE-01-06-corrections.md](SCIENCE-01-06-corrections.md).
- **Question:** is the single scattering surface robust when the atmospheric source changes, especially near and inside the horizon?
- **Findings:** Over the film (frame means, 21 states, N 768, ds 0.0125) distributed emission adds +1.005% / +0.991% / +0.941% visible light over the depth-one surface at limb slopes 2.06 / 1.5 / 0; paired shifts −0.014 and −0.064 points, numerical spread ≤ 0.002 points. Per state V/E − 1 at 2.06 → 1.5 → 0: 5 r_g +1.51 / +1.45 / +1.19%, horizon +3.23 / +3.17 / +2.91%, last +6.24 / +6.35 / +6.77% (±0.03). Inside the horizon 61% of |V − E| (last frame) is on grazing rays through the upper atmosphere that never reach τ_v = 1. RTX display, V vs E over 10 codes at 2.06 / 1.5: 1.15 / 1.27% (5 r_g), 1.24 / 1.29% (horizon), 1.66 / 1.72% (last); the paired residual change exceeds 10 codes only on 0.038% of the sphere at the last frame (max 12.3 codes), none forward. The 120-ray discrepancy was angular sampling (effective sample count 2.2 at the last frame). Two-basis reconstruction exact (1.6e-15 vs direct; reference ≤ 2e-4 at slopes 0, 0.8, 1.5, 2.06). Milne (Thomson, computed): the 2.06 law within −1.6…+3.4%; it moves plane and surface light by +0.4…+2.6% and E/P by −0.02 points over the film.
- **Recommended:** keep the depth-one surface for the film; use distributed transfer selectively for the final interior; next consequential I9 issue the vertical structure and kinematics of the upper atmosphere (not started). Plane, crop and working combination `65a8995d90f64873` unchanged.
- **Regression:** CPU 303 passed, 84 skipped; process-isolated GL 387 passed in 47 files, every file exit 0, no native crashes; conventional one-process GL not run (13.69 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `076d463`.
- **Next:** independent review. Stop before /08, deployment or production changes.

## SCIENCE-01 / 06 · 2026-12-19 (delivered; independent review pending)

**I9 open.** Branch `science-01-iteration-06` from `ab9d18e`. [Report](SCIENCE-01-06.md); bundle `renders/refinements/SCIENCE-01/06/independent-review.zip`.
- **/05 review patch** applied separately (`a355c2d`), checked against an independent RK4; /05 measurements unchanged.
- **Tracer validated:** reproduced on Windows; independent reference agrees per ray to ~1e-5; maps rebuild; RTX output lossless.
- **Distributed emission vs the surface.** Over the film, distributed emission adds +1.00% visible light to the surface's +5.18% (+6.29% against the plane; 21 and 41 states, finer step and resolution within 0.05 points); per state +0.4% at 14 r_g rising to +6.2% at the last frame. RTX display, sphere over 10 codes, distributed vs surface: 0.04% / 0.13% / 1.15% / 1.24% / 1.66% at 14 r_g / 8 r_g / 5 r_g / horizon / last (against the plane 11.20 / 11.64 / 9.23 / 4.90 / 4.76%; surface vs plane 9.55 / 10.44 / 8.37 / 4.19 / 3.33%, reproducing the /05 replay within 0.07 points). At the last frame none of the over-10 change is in the forward view (down 46%, left 30%, right 21%). The limb slope of the prescribed source moves the gain by up to 1.5 points, comparable to the whole gap.
- **Recommended:** keep the scattering surface as the reference candidate; distributed emission is a checked upper bound, not a replacement. Plane, crop and working combination unchanged.
- **Regression:** CPU 294 passed, 84 skipped; process-isolated GL 378 passed in 46 files, every file exit 0, no native crashes; conventional one-process GL not run (13.27 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `009edcb`.
- **Next:** independent review. Stop before /07, deployment or production changes.

## SCIENCE-01 / 05 · 2026-12-18 (reviewed 2026-12-19: height matters, plane kept; scattering-depth surface next; review patch and RTX replay pending)

**I9 open.** Branch `science-01-iteration-05` from `38810f1`. [Report](SCIENCE-01-05.md); bundle `renders/refinements/SCIENCE-01/05/independent-review.zip`.
- **/04 corrected:**
  - height cover had no bisection;
  - film averages given both ways (O563 sky −9.92% vs −2.80%);
  - direct O563 → S563 0.18%;
  - native statistics from 16 bits, ×3.75 mapping;
  - interior explanation (Killing energy).
- **Resume checkpoint (`c7dea5d`):** renderer checked on both paths; malformed records are misses; no empty outputs; exception-safe encoders.
- **Raised surface:** a float64 reference reproduces the review's independent table and the steady GPU disk. At 4H the visible disk is +5.8% over the film (+21.5% at the end), and 4.6% of the sphere changes by more than 10 codes (3.8% geometric). 1H: 0.4%; 7H: 8.2%.
- **Recommended:** keep the plane, disclosed. Resolve the surface height and emission law of the scattering atmosphere in the reference before any production surface.
- **Regression:** CPU 278 passed, 84 skipped; isolated GL 362 passed, every file exit 0, no native crashes; conventional GL not run (14.96 GiB headroom, needs about 16.7); 11 freezes exact; sources unchanged at `68cc29d`.
- **Replay done (2026-12-19):** scattering-depth surface 9.55% / 8.38% / 4.19% / 3.26% of the sphere over 10 codes at 14 r_g / 5 r_g / horizon / last (4H 10.87 / 8.98 / 4.37 / 3.61%; thermalisation 1.31 / 4.77 / 3.00 / 2.05%).
- **Replay reviewed (2026-12-19):** scattering depth is the candidate for physical study, 4H the comparison. Next diagnostic suggested: matched sub-pixel coverage, side views at the last frame, luminance before glare.
- **Next:** waiting for the owner's brief; the review patch is unapplied. No preset, default or production change.

## SCIENCE-01 / 04 · 2026-12-18 (reviewed: C200 kept, extent and fixes accepted in tested scope; surface and interior open; corrections in 05)

**I9 open.** Branch `science-01-iteration-04` from `0ea47db`. [Report](SCIENCE-01-04.md); bundle `renders/refinements/SCIENCE-01/04/independent-review.zip`.
- **Fixed (checkpoint 1):** resume reuses an output only when its whole identity and bytes match; refinement setup is all-or-nothing; the fused/shared preflight accepts only the tested I8-DEV settings. Combined control frozen (`tools/science04_freeze.py`).
- **Extent:** O563 against uncropped C200 changes 2.0% of the sphere by more than 10 codes over the film (8.0% at the opening, 0.4% at 14 r_g), almost all hidden sky. The D3 crop changes nothing.
- **Height:** a slab of 1–7 H barely changes cover (≤ 1.7 points) but moves the visible surface; a steady source brightens by +2% to +35% within 30 r_g.
- **Recommended:** keep C200 (disclosed truncation) and the crop; next, a photometric test of finite height in the reference.
- **Regression:** CPU 265 passed; isolated GL 349 passed, all exit 0; conventional GL not run (14.4 GiB free, needs about 16.7); 11 freezes exact; sources unchanged.
- **Next:** SCIENCE-01/05 (received, not started): visible-band thin vs raised-surface comparison. No preset, default or production change.

## SCIENCE-01 / 03 · 2026-12-18 (technical pass for fresh renders of the tested C200 configuration; corrections in 04)

**I9 open.** Branch `science-01-iteration-03` from `d145a22`. [Report](SCIENCE-01-03.md); bundle `renders/refinements/SCIENCE-01/03/independent-review.zip`.
- **Verified:** making each disk field once and using one accumulation buffer give `later`'s exact pixels; 133.5 h of rendering against 161.2, 3,099 MiB against 3,903.
- **Provisional:** `boundary_schedule = "fused"` and `boundary_buffers = "shared"` (opt-in, no preset), recommended for `later` work.
- **Benchmark:** `later`, digest `a9f550a50c76558c` (`tools/science03_freeze.py`). `pivot` and I8 unchanged.
- **Open in I9:** thickness and occultation with the O563 comparison (next); the first image's age error; thermal and spectral assumptions; morphology; absolute brightness and sky gain; interior interpretation.
- **Regression:** CPU 258 passed; process-isolated GL 340 passed, all exit 0; conventional one-process GL not run (commit headroom 13.4 GiB, it needs about 16.7); all 10 freezes exact; sources unchanged.
- **Next:** independent review. Stop before another I9 iteration, a new preset or production.

## SCIENCE-01 / 02 · 2026-12-17 (accepted; `later` is the I9 benchmark)

**I9 open.** Branch `science-01-iteration-02` from `1912740`. [Report](SCIENCE-01-02.md); bundle `renders/refinements/SCIENCE-01/02/independent-review.zip`.
- **Verified:** the corrected /01 analysis; the new shader path against float64 rays; the gain against a reference at half spacing, with production sampling and in motion.
- **Provisional:** `disk_delay = "later"` (opt-in, no preset), recommended as the working benchmark in place of `pivot`.
- **Frozen:** `pivot`, digest `c8be4a441dda27e5` (`tools/science02_freeze.py`); I8 unchanged.
- **Open in I9:** occultation and the O563 comparison; thickness; thermal and spectral assumptions; morphology; absolute brightness and sky gain; interior interpretation; the first image's remaining age error.
- **Regression:** CPU 254 passed, 76 skipped; conventional GL 330 passed; isolated GL 330 passed, no native crashes; all 9 freezes exact.
- **Next:** independent review. Stop before another I9 iteration, a new preset or production.

## SCIENCE-01 / 01 · 2026-12-17 (accepted with analysis corrections, made in 02)

**I8 closed; I9 open.** Branch `science-01-iteration-01` from `5204ca7`. [Report](SCIENCE-01-01.md); bundle `renders/refinements/SCIENCE-01/01/independent-review.zip`.
- **Verified:** /04's evidence reproduced exactly with repaired tools; I8 frozen (`tools/science01_freeze.py`, production digest `4a4cbab99b62a68f`).
- **Verified:** lookback by three independent paths and the reviewer's fixture; mapping with analytic material; reference by direct evaluation.
- **Provisional:** `disk_delay = "pivot"` (opt-in, no preset); emulated second slice for later images.
- **Open in I9:** second images; occultation and the O563 comparison; thickness; thermal and spectral assumptions; morphology; absolute brightness and sky gain; interior interpretation.
- **Regression:** CPU 239 passed; conventional GL 313 passed; isolated GL 313 passed (no crashes); all eight freezes exact.
- **Next:** independent review. Stop before another I9 iteration, a new preset or production.

## JOURNEY-01 / 04 · 2026-12-16 (accepted; I8 closed 2026-12-17 after SCIENCE-01/01 section 1)

Branch `journey-01-iteration-04` from `0b2c368`. [Report](JOURNEY-01-04.md); bundle `renders/refinements/JOURNEY-01/04/independent-review.zip`.
- **Configuration:** opt-in preset `I8-DEV`: C200 with cropped 4096² D3, Keplerian clock, schedule B from 300 r_g in 7.5 minutes, sky × 0.5, exposure B, end at 0.75 r_g.
- **Clock:** /03 studies on the wrong clock identified; presentation and join repeated and confirmed.
- **Outer texture:** rows of dots follow the texture grid; 4096² weakens them clearly, at no cost when cropped.
- **Ending:** restated by view shape; 90° × 90° dark for 6.1 s, 100° × 100° never.
- **Temporal:** no step where the sample count changes near 5 r_g; one narrow-ring pixel off by 15 codes (I10).
- **Cost:** about 207 h and 774 GB of full masters.
- **Open:** weaker dots in D2/D3, dip near 52 r_g (I10); physics limits (I9); headset (I11).
- **Regression:** CPU 219 passed; conventional GL 290 passed on a full repeat (first run 288, two encoder tests stopped by the memory guard); isolated GL 290 passed; all seven freezes exact.
- **Next:** independent review. Stop before closing I8 or starting I9.

## JOURNEY-01 / 03 · 2026-12-16 (accepted 2026-12-16 for development findings; I8 open)

I8 open. Branch `journey-01-iteration-03` from `e6878fd`. [Report](JOURNEY-01-03.md); bundle `renders/refinements/JOURNEY-01/03/independent-review.zip`.
- **Working configuration** (`WORKING` in `tools/journey03_layers.py`; not selected, not a preset): C200, sky × 0.5 with an exposure path, schedule B (7.5 minutes), 300 r_g start, stable orientation, end at 0.75 r_g.
- **Ending:** dark only straight ahead; a 45° glance finds light over about 40% of the view. No camera turn.
- **Disk extent:** 200 r_g kept as a stated truncation; opaque cover to 563 r_g exists as an option at no cost.
- **Thermal bases** checked to 400,000 K (1.4% worst).
- **Temporal:** at most 0.032 codes RMS against dense references at eight radii; boundary 32 samples sufficient.
- **Source snapshot:** re-rendered frames bit-identical on this machine.
- **Open:** rows of dots in D2/D3 (D3 at 4096² recommended); retarded time (I9); strong-field stars and rings (I10); headset (I11).
- **Regression:** CPU 214 passed; conventional GL 282 passed; isolated GL 282 passed (37 files, no crashes); all six freezes exact.
- **Next:** independent review. Stop before selecting the I8 configuration, closing I8 or starting I9.

## JOURNEY-01 / 02 · 2026-12-15 (accepted 2026-12-15; I8 open)

I8 open. Branch `journey-01-iteration-02` from `381c03d`. [Report](JOURNEY-01-02.md); bundle `renders/refinements/JOURNEY-01/02/independent-review.zip`.
- **Beading removed:** cause found (sub-texel filaments point-sampled at generation); analytic prefilter with D1 at 4096².
- **Spectra to about 1,500 K** through per-domain nodes, no extra memory; visible-band photometry corrected (92.5% inside 200 r_g).
- **Working candidate C200** (not selected, not a preset): 200 r_g, hybrid feature scale, X = 10, sky × 0.25 with authored exposure, Keplerian clock, 300 r_g start, 7.5 minutes.
- **Retarded time:** significant for the inner disk, minor beyond 60 r_g; float64 reference exists; nothing implemented (I9).
- **Temporal:** the accepted samples suffice for the disk (RMS at most 0.04 codes against 32/64 samples); no pulses; near-hole flicker of the ring and stars is the same with the compact disk.
- **Performance:** 8K 9.1–51.8 s per frame against 7.9–43.7 s for the compact control; peak VRAM 3,763 of 4,096 MiB.
- **Source snapshots** now written for every production run.
- **Open:** dark rear hemisphere; the last 24 s entirely dark in a 100° forward view; D2/D3 softness; contrast dip at 150 r_g.
- **Regression:** CPU 209 passed; conventional GL 274 passed; isolated GL 274 passed (36 files, no crashes); all five freezes exact.
- **Next:** independent review. Stop before finalizing the extended disk or starting JOURNEY-01/03.

## JOURNEY-01 / 01 · 2026-12-15 (accepted 2026-12-15; I8 open)

I8 open (I7 complete). Branch `journey-01-iteration-01` from `114118c`. [Report](JOURNEY-01-01.md); bundle `renders/refinements/JOURNEY-01/01/independent-review.zip`.
- **I7 frozen:** presets, trajectory, schedule and 12 matched renders; verifies exact after every change.
- **Scenario B audit:** 28.5% of the luminosity at infinity inside 18 r_g, but about 10% of the visible light; self-gravity radius 563 r_g; spectral basis valid to about 3,000 K.
- **Geometry:** no 18 r_g dependence in the ray integration; production crossings match float64 to ≤ 4e-4 to 600 r_g; no occultation of inner-disk images from the film's path.
- **Extended-disk candidate (opt-in `disk_extent`):** three nested outer material domains continuing the accepted generator; inner material byte-identical, inner-disk pixels bit-identical, digests unchanged.
- **Findings:** the disk becomes a landscape; near the hole the outer disk occults the artistic sky (5–12% darker: a presentation conflict); beaded filaments in the first outer domain at native 8K; the material pattern is 5.14× Keplerian; trajectory terminology corrected (marginally bound, from rest at infinity, shown from 60 r_g).
- **Performance:** 8K frame time unchanged; +330 MiB VRAM (3,460 of 4,096 MiB).
- **Regression:** CPU 199 passed; isolated GL 262 passed; conventional GL 255 passed; all freezes exact.
- **Proposed, not selected:** a 200 r_g disk; a start near 300–600 r_g; JOURNEY-01/02 on the join defect, outer feature scale, presentation and material clock.
- **Next:** independent review. Stop before selecting the definitive disk, starting JOURNEY-01/02 or closing I8.

## TEMPORAL-01 / 03 · 2026-12-14 (accepted 2026-12-15; I7 complete)

I7 open. Branch `temporal-01-iteration-03` from `90954ad`. [Report](TEMPORAL-01-03.md); bundle `renders/refinements/TEMPORAL-01/03/independent-review.zip`.
- **`I7-DEV` preset:** the accepted TEMPORAL-01/02 configuration (digest `b07f80e5d2531d55`; `9b36b2ea94a628da` under the name I6-REF). Earlier presets and the interactive default unchanged.
- **GL crash resolved:** leaked pyglet windows (moderngl_window's `destroy()` is a no-op); pyglet's finalisers deleted GL names in the sky diagnostic's standalone context. Tests close windows; conventional full GL suite 255 passed (three clean runs).
- **Boundary:** keep k = 2 and 32 samples; wider bands only touch small residuals just outside the band.
- **Encoder:** standard x265 needs 14.1–14.3 GiB at 8K (fixed cost); `frame-threads=1:pools=8` gives identical pictures at 12.2 GiB (production default). Keyframe pulse is error accumulation reset at key frames; not removed by ipratio, pbratio or GOP length; CRF 10 recommended for trials.
- **Production trial:** native 8K I7-DEV passages through the whole workflow; every recovery test passed, bounded-retention re-render bit-identical. Content checks and decoded-frame hashes for deliveries; file-hash re-verification.
- **Corrections:** film proper time 218.8 M (12.5 days); bounded retention deletes the lossless source.
- **Regression:** CPU 193 passed; GL 255 passed (conventional and isolated); all freezes exact.
- **Next:** independent review. Stop before closing I7 or starting I8.

## TEMPORAL-01 / 02 · 2026-12-13 (accepted 2026-12-14; I7 open)

I7 open. Branch `temporal-01-iteration-02` from `1d6b626`. [Report](TEMPORAL-01-02.md); bundle `renders/refinements/TEMPORAL-01/02/independent-review.zip`.
- **Shadow boundary:** the error is narrow higher-order disk images moving across pixels within the exposure (83–93% of it at 8–60 r_g), not coverage or classification; visibility events are rare. Localized reference (1,025 + 997 instants) uncertain to 0.06–0.30%.
- **Geometric boundary refinement:** flag the critical curve's band over the exposure (± 2 px, about 0.03% of a panorama) analytically and integrate only those pixels with more samples. The boundary equals a 32-sample frame; no blur, ring and shadow untouched. Opt-in (`boundary_total`, `boundary_refine`, `boundary_flag`); digests unchanged.
- **Preferred configuration:** production sample counts, exact field, 32 boundary samples (`9b36b2ea94a628da`). Better than the frozen production schedule in every window and 8K panorama (photon sphere: pixels over 4 codes 184 → 107; 14 r_g: 197 → 15); about 1.4–1.6× its frame cost (~87 h estimated for the film against 61).
- **R3 replaced by the exact field:** R3 is the largest non-boundary error at 5–42 r_g (2–8×); the exact field costs 5–8% per frame.
- **Remaining:** the photon-ring line keeps 7–8-code single-pixel maxima with 32 boundary samples (3–5 with 64, about 17% more render time; measured against an independent 256-instant ring reference, since the 64-sample full-frame reference shares a 64-sample candidate's instants and is itself 3–5 codes off on the ring); far from the hole the boundary is spatially unresolved by the 2 × 2 footprint (4 × 4 changes it 110–430%): temporal refinement cannot fix that.
- **Encoding:** delivery error is at least 50× the rendering error on the same frames and regions; standard 10-bit CRF 12 ≈ 2.8 codes RMS (CRF 8 1.9; 240 Mbit/s 1.4–2.6). Keyframes pulse (frame-to-frame residual ×2.3–6.9 at a closed GOP or batch boundary). x265 memory grows with sequence length (14.2 GiB at 180 frames).
- **Defects fixed:** delivery chroma sampled at the centre while signalled left; a first-frame display defect when textures were created mid-frame (they bind to unit 31); 768 MiB of unused 8K buffers; an unbanded masked 8K draw caused a watchdog reset.
- **Production workflow:** `cosmic_engine/production.py` (hashed frame logs, atomic manifests, deep verification, closed-GOP batches, assembly with spherical metadata); eight recovery tests identical to the uninterrupted run; default retention keeps every master.
- **Clocks:** geometric units (G = c = M = 1); 1 M ≈ 4,925 s for scenario B; the fall is 77.2 M (4.4 days). Retarded time not implemented (I9).
- **Regression:** CPU 182 passed; GL crashes with an access violation in `test_sky01` (catalogue-sky diagnostic context) in every full run of this checkout (7 of 7); every subset passes (233–239), and the accepted baseline passes in full; diagnosed as layout-sensitive, not resolved (report §16); TEMPORAL-01/01 and I6 temporal freezes exact.
- **Next:** independent review. Stop before closing I7 or TEMPORAL-01/03.

## TEMPORAL-01 / 01 · 2026-12-12 (accepted 2026-12-12)

I7 opened. Branch `temporal-01-iteration-01` from `1614f2b`. [Report](TEMPORAL-01-01.md); bundle `renders/refinements/TEMPORAL-01/01/independent-review.zip`.
- **Temporal methodology:** definitions of a frame (exposure-integrated scene-linear light), a 129-sample dyadic reference per frame carrying every midpoint rule to 64, trapezoid and Simpson, a native-8K crop sampler equal to the production renderer to 2 × 10⁻⁷; reusable (`cosmic_engine/temporal.py`, `tools/temporal01*.py`).
- **Production is converged at p99:** 0.03–0.15% scene-linear, 0.05–0.30 ten-bit codes after the look, in 11 windows from 60 r_g to the film's end; its frame-to-frame change is 100–400× below the scene's.
- **Weak spots:** shadow edges (1–8.5% p99), R3 field reuse (as large as the quadrature at 14–30 r_g).
- **Schedule:** a film-time heuristic; 4 samples would suffice in every measured window. 16 samples inside 5 r_g cost about two-thirds of the film's 61 h. Not changed yet.
- **Spatial dominates:** star images depend on the sample count (no convergence); disk and diffuse sky converge. An I10 problem.
- **Stars:** single stars keep 99.1–99.99% of their flux frame after frame, except one preserved failure (67–92%, jumps to 21%) at the photon sphere and horizon.
- **Journey:** continuous; no horizon flash; the film clock's acceleration steps at 240 s by design. Shutter barely matters on this trajectory (motion is sub-pixel per frame); none selected.
- **Fixed:** a 331 MiB-per-renderer VRAM leak (pyglet shadow window; also the teardown exceptions); 10-bit per-frame output and truncated-sidecar resume.
- **Encoding and workflow:** compression dominates the delivered error (3–7 codes RMS, about 10× the render's temporal error); 4:2:0 halves star saturation. On real 8K frames the standard x265 settings (`hevc-master10`) beat `hevc-light10` on error and memory (8.3 against 9.6 GiB), reversing CINEMA-01/03. Recommended workflow: short lossless FFV1 segments, then one delivery encode. Joined segments need re-tagging and pulse at key frames.
- **Frozen:** the I6 temporal baseline (`tools/data/temporal01_freeze/`), exact after all changes. Failing cases: `tools/data/temporal01_failing/`.
- **Next:** independent review. Stop before TEMPORAL-01/02 or closing I7.

## CINEMA-01 / 03 · 2026-12-11 (accepted 2026-12-12; I6 complete)

Branch `cinema-01-iteration-03` from `f9d46e0`. [Report](CINEMA-01-03.md); [playback guide](PLAYBACK-TEST.md); bundle `renders/refinements/CINEMA-01/03/independent-review.zip`.
- **`I6-REF`:** the I6 development reference. R1 unchanged, plus invalid light removed before the glare, a 10-bit master and a separately chosen delivery.
- **Tone curve verified:** continuous, rising in luminance, GPU equals its definition. After rounding, very bright light does reach white (none of the disk in the frames tested).
- **SDR delivery defined:** the code inverts the assumed display (sRGB, 2.2, or BT.1886); no camera curve. Current sRGB code kept provisionally; 1/2.2 has the smallest worst case.
- **LCD headsets:** by Meta's guidance, 73–80% of the sky's area lies below the level they can separate (1–28% of its light). Stars survive; the glow may not.
- **10 bits against 8:** 8-bit rounding caused the extra disk variation at the film start and horizon; 10 bits remove about 90% of it. Compression then adds more than rounding did.
- **Glare buffer:** the film uses at most 1.5% of the limit. Headroom 64 still clips the five-million stress case in 4K (corrects CINEMA-01/02).
- **8K 10-bit encoding** needs 10.7 GiB; a light setting (`hevc-light10`) needs 6.8.
- **Playback files ready:** calibration, line test and YouTube test, with a guide. Nothing viewed in a headset, nothing uploaded.
- **Next:** review; headset feedback when available. Stop before I7.

## CINEMA-01 / 02 · 2026-12-11 (accepted)

Branch `cinema-01-iteration-02` from `32ca9a7`. [Report](CINEMA-01-02.md); bundle `renders/refinements/CINEMA-01/02/independent-review.zip`; headset files in `quest/`.
- **Why the disk looked like a textured surface:** its hottest gas reached only 48% of the display's brightness and highlight contrast was squeezed 2.5-fold.
- **Refined look R1** (preset `I6-R1`): a curve that approaches white without clipping, a dark-surround contrast of 1.15, 40% white balance, 4.5% glare, −0.9 EV. Same radiance; hottest gas at 78%, local contrast 0.145 → 0.20.
- **Green cast explained:** blueshifted M-giant light is greener than a blackbody; white balance amplifies it. R1 nearly halves it.
- **Sphere validated:** turning the sky changes the picture no more with glare than without; light within 0.14% everywhere.
- **Delivery:** 10-bit video was 0.4% too bright (FFmpeg's 16-bit white level), fixed. The faint sky depends on how the player decodes our code; a 2.2 code is available for the headset test.
- **Star colour in video:** lost to 4:2:0 and compression about equally, not to bit depth.
- **Physical radiance** and all frozen references unchanged.
- **Next:** review and headset feedback. Stop before closing I6 or CINEMA-01/03.

## CINEMA-01 / 01 · 2026-12-11 (accepted)

Branch `cinema-01-iteration-01` from `adaa967`. [Report](CINEMA-01-01.md); bundle `renders/refinements/CINEMA-01/01/independent-review.zip`; headset comparison in `quest/`.
- **Bloom defect fixed:** the old bloom skips columns (barred halos), wanders, changes size with resolution and gives a star at a pole 5× its light. The new glare is defined in degrees on the sphere and moves 6% of the light instead of adding any.
- **Old display was not neutral:** it hides a split tone and a 0.82 gain. Kept unchanged as the legacy control.
- **New opt-in display** (`display=cinema`): glare, exposure, white balance, constant-luminance gamut handling, a balanced tone curve, dither, 8 or 10 bits. +0.08 s per 8K frame.
- **Provisional look:** C1, a half-way white balance (blue-white disk, warm sky), −0.5 EV. Preset `I6-DEV`. C3 is a labelled artistic warm grade.
- **Disk-edge leak** traced to float rounding in the edge ramp; opt-in fix `disk_edge_exact`.
- **Physical radiance** and all frozen references unchanged.
- **Next:** review and headset feedback. Stop before CINEMA-01/02 or closing I6.

## LIGHT-01 / 03 · 2026-12-11 (accepted; I5 complete)

Branch `light-01-iteration-03` from `b2763f7`. [Report](LIGHT-01-03.md); bundle `renders/refinements/LIGHT-01/03/independent-review.zip`.
- **Defect found in LIGHT-01/02's D5:** 0.6% of the area carried 38% of the energy (up to 163,000 K), and its flux was not conserved per ring as claimed (film luminosity 0.82–1.53 of target).
- **Fixed:** local flux bounded at about 10× the ring mean (where a one-zone disk reaches H/r = 0.1) and a fixed radial profile. Now 0.85–1.12 and at most 51,000 K. The disk is 21–26% brighter with about a fifth less local contrast.
- **Filter:** one radiance filter for D1–D3; colour from the mixture's spectral slope (Δu'v' ≤ 0.004), no extra memory.
- **Warm sky explained:** the true infrared-bright spectra of M giants. Physical; kept.
- **Stars:** implausible combinations carry at most about 4% of strongly blueshifted light; no correction.
- **Presets:** `I5-B` (reference), `I5-C` (alternative). All frozen references exact; interactive default unchanged.
- **Mandatory I8 items:** the outer disk (8× the light at the film's start) and the disk clock. I6, I7 and I10 handovers are in the report, sections 14–16.
- **Next:** review; owner approval of the reference. Stop before closing I5 or starting I6.

## LIGHT-01 / 02 · 2026-12-11 (accepted)

Branch `light-01-iteration-02` from `d1006fc`. [Report](LIGHT-01-02.md); bundle `renders/refinements/LIGHT-01/02/independent-review.zip`.
- **Scenario corrected:** 10⁹ M☉ at 3% of Eddington is 3.77 × 10³⁸ W; the data were right, the prose wrong. The 6–18 r_g annulus gives 28.5% of a full disk's light, about 10% of its visible light.
- **Sources refined (`sky02a`, `sky02ga`):** stellar atmospheres by luminosity class, temperature floors, measured infrared extinction, composite galaxy populations. Fixes a defect in 01: implausibly cool supergiants, up to 10× too bright at g = 8.
- **Diffuse light:** linear coefficient maps replace the direction table, which was not converged in the Galactic plane and filtered wrongly.
- **Material:** D5 recommended (flux ∝ m², energy conserved, limb law, filtered as radiance). Contrast 0.33 against D2's 0.16 and D0's 0.49.
- **Scenario:** B recommended, C an alternative, A dropped.
- **Production and all frozen references:** unchanged, bit-exact.
- **Next:** review; owner decisions on scenario and material. Stop before closing I5 or starting I6.

## LIGHT-01 / 01 · 2026-12-10 (accepted)

Branch `light-01-iteration-01` from `a358706`. [Report](LIGHT-01-01.md); bundle `renders/refinements/LIGHT-01/01/independent-review.zip`.
- **I4 closed:** SKY-01/03 accepted (I4 complete within scope). The mandatory stellar convergence work is assigned to I10.
- **Frequency shifts:** the renderer's g is correct: an independent covariant trace agrees to about 1e-10 at every image order from 60 r_g to the film end.
- **RGB approximation:** inadequate (factors of 0.03–10⁴ against shifted spectra). The cap at g = 4 binds inside the horizon for 99% of lensed star images and the disk's higher orders (film maximum 8.2).
- **HDR:** no clipping at any state. Production headroom is at least 2.9×; the spectral path's is at least 4.9×. A float32 scene path (+225 MiB at 8K) and an explicit clip flag were added.
- **Spectral path (experimental):** `sky02s` / `sky02gs` and the thermal disks D1–D3.
  - Source table, 6.5 MiB, at most 1.2% in Y.
  - Per-direction population tables, because compact temperature bins fail on line-of-sight extinction.
  - In-renderer point-source check: 0.09%.
- **Scenario (proposed):** a thin disk around about 10⁹ M☉ at 3% Eddington, T_max ≈ 29,000 K, model D2. Every thin disk is blue-white; the golden palette is artistic.
- **Production and frozen references:** unchanged and bit-exact.
- **Next:** review, and owner decisions on the scenario and disk model. Stop before LIGHT-01/02 or closing I5.

## SKY-01 / 03 · 2026-12-10 (accepted; I4 complete)

Branch `sky-01-iteration-03` from `b620635`. [Report](SKY-01-03.md); bundle `renders/refinements/SKY-01/03/independent-review.zip`. SKY-01/02 is accepted: sky02 is the radiometric reference, sky02g the cinematic development configuration and the exact hybrid the quality reference.
- **Freeze:** sky02 and sky02g are frozen (`tools/data/sky02_freeze/`) and regenerate from scratch bit-exactly.
- **Cutoff:** no star is lost from the resolved range at V ≤ 11; at v_lim 12, 2 in 2.7 million. The generator is retained.
- **Orientation:** the original regression (sky01 31 / 27 / 246) becomes max 4 codes, 0 pixels above 4 and 5 above 1 with sky02.
- **Capacity:** in strong-field fallback zones, stars beyond the explicit set remain individually visible. 4,096 against 16,384 differs by up to 82–131 codes over 1–4% of a 60° view, with flux exact. Convergence is slow, and the result holds across seeds.
- **Mean map:** sufficient for faint sources (flux 0.1%, mip bias at most 2% at edges and corners, invisible seams).
- **P1 significance criterion:** implemented but no gain, and its bound is not strictly conservative. Not adopted.
- **P2 forward mapping:** feasible (0.11 px, 0.2% flux, occultation exact, about 1 s CPU per radius). Integration is assigned to I10.
- **Performance:** the exact 4,096 hybrid is retained. Its cost is the walk's length and per-thread array, which gives concrete I10 foundations.
- **HDR:** headroom before the half-float target falls to 2.9× inside the horizon, a risk for I5.
- **Headset:** six 8K segments and a 21 s tour (HEVC CRF 16, spherical tags). Not viewed in a headset.
- **Handovers:** the I5 handover (film g range 0.38–8.2) and the I6 bloom correction are recorded.
- **Regression:** CPU 135 passed, GL 171 passed.
- **Next:** review, and the decision whether to close I4. Stop before I5.

## SKY-01 / 02 · 2026-12-10 (accepted)

Branch `sky-01-iteration-02` from `6dafdee`. [Report](SKY-01-02.md); bundle `renders/refinements/SKY-01/02/independent-review.zip`.
- **Control:** SKY-01/01 frozen and reproduced bit-exactly.
- **Accounting v2:** one grid and one threshold; every star counted once; threshold-invariant to 5.6e-16.
- **Validation:** independent, against Tycho-2 latitude counts, the naked-eye count and the O/B fractions; not fitted.
- **4.16% excess:** explained as neighbouring stars plus mean-map seam reconstruction of lone spikes.
- **31-code orientation difference:** explained as sub-sample kernel widths; fixed by the parent PSF (×50–65 smaller).
- **Bright stars near the critical curve:** exact with the 4,096-star hybrid; the control smeared them (peaks 3–61%).
- **Galaxy:** a structured spiral (arms, dust lanes, knots, Freeman disk, inclination-correct), moved to 35° north of the hole (b = 24°, contrast 17× against 3.9×). Recognisable at normal presentation and visible along the whole trajectory.
- **Presentation:** a sky-only ratio ×2.83 (`sky02g`) recommended for development; grading is I6's.
- **Occultation:** no significant defect, so no correction.
- **Temporal:** stable (flux within 0.07–0.15%).
- **Encoding:** the HEVC master keeps 87–100% of point sources; streaming rates lose faint stars (encoder limit). A Quest 3 sample was produced.
- **Spectral readiness:** five temperature bins per diffuse texel recommended for I5.
- **Cost:** the exact hybrid costs 2.4–4.2× per 8K frame in the strong field (the open decision).
- **Finding:** the presentation bloom under-samples point sources (pre-existing; separate improvement).
- **Regression:** CPU 131 passed, GL 166 passed.
- **Next:** review. Stop before closing I4 or starting I5.

Iteration 02 covered:
- the sky's visual identity (exposure and PSF experiments, star hierarchy, galactic band);
- a recognisable neighbour galaxy;
- resolved/unresolved accounting and threshold invariance;
- the isolated-star flux and orientation discrepancies;
- significant stars near the critical curve;
- bright-source occultation;
- encoding. [Brief](../requirements.md)

## SKY-01 / 01 · 2026-12-10 (accepted)

RING-01/03 is accepted and I3 is complete within the current scope; its residual limitations are recorded in DECISIONS. I4 begins with the background universe. [Brief](../requirements.md)

**Delivered.**
- **Audit of S0:** an artistic sky with lattice bullseye artefacts, a narrow brightness range and near-field dust.
- **SKY-01:** a population-model sky of a fictional disk galaxy (`cosmic_engine/sky_model.py`, `sky_catalogue.py`, `sky_catalogue.glsl`; `sky_model=sky01`).
  - Calibrated counts, colours and structure, and dust lanes.
  - Unresolved light from the same model.
  - An extended neighbour galaxy.
  - Point-star flux and lensed magnification validated.
  - Sky/disk compositing measured.
  - No added frame cost.
- **Default unchanged:** S0 stays the default, and all regression checks pass.
- **Next:** review. Stop before I5 or Phase 6. [Report](SKY-01-01.md)

## RING-01 / 03 · 2026-12-10 (accepted; I3 complete)

RING-01/02 is accepted. `point-strip` + `line-emission-xg-exact` is the preferred higher-order candidate, with `xg-fine` kept as a control. I3 stays open. Iteration 03 replaces the float32 geodesic in the graded band with a float64 orbit table. [Brief](../requirements.md)

**Delivered.**
- **Orbit table:** `cosmic_engine/orbit_table.py`; crossings 1–7 within 0.11 texel.
- **Table modes (H3):** `line-emission-xgt-exact` (32 × 2 per S1 sample), `-xgt-fine-exact`, `-xgt-q-exact` and `-xgt-qq-exact` (64 × 16).
- **Harness results:** `xgt-qq` meets ≤ 2 codes and p99 ≤ 1 at all seven states.
- **8K graded band:** 2.2–5.0 codes with `xgt-qq`, against `xg`'s 3.8–26.
- **Temporal error** (full D09): ≤ 3.9 codes with the table, 0.6–1.5 with `xgt-qq`.
- **Fixed:** a texture-unit clash.
- **Next:** review. Stop before I4 or Phase 6. [Report](RING-01-03.md)

## RING-01 / 02 · 2026-12-09 (accepted)

Independent review accepted RING-01/01 as a scientific and numerical audit. The exact-edge modes are now the preferred developmental configurations, subject to combined regression validation:
- economical: `point-strip` + `line-emission-exact`;
- quality reference: `point-strip` + `line-emission-x-exact`.

I3 stays open. Iteration 02 must build higher-order references whose uncertainty is demonstrably below the measured errors, and find an accurate integration method for third and higher orders. [Brief](../requirements.md)

**Delivered.**
- **References.** Float64 boundary-aware references (≤ 0.4% uncertainty) for every third-order patch and state.
- **Detection.** Production misses third-order lines (radiance-based flags); geometric detection fixes it.
- **Graded mode.** Experimental modes `line-emission-xg-exact` / `-xg-fine-exact` cut the worst patch error from 66–213 to 4–12 codes. They also remove most critical-curve flicker.
- **Remaining floor:** float32 geodesics for crossing 4+ and inside the horizon. The specified remedy is a float64 orbit table.
- **Next:** review. Stop before I4 or Phase 6. [Report](RING-01-02.md)

## RING-01 / 01 · 2026-12-09

Independent review accepted LENS-01/03; I2 is complete. The maintained configurations on D09-S1-R3 are:
- previous: `point`, disk off;
- economical: `point-strip` + `line-emission`;
- final-quality: `point-strip` + `line-emission-x`.

I3 iteration 01 is delivered and awaits review on `ring-01-iteration-01`.

- **What the renderer shows around the shadow.** No artificial ring. From outside in:
  - the direct disk image;
  - the resolved second-order image (a third of all light from the strong field inward);
  - a sub-pixel third-order line (0.13–0.43 px wide at 8K, up to 2% of the light);
  - hair-thin orders ≥ 4;
  - the compressed lensed sky.

  Bloom sets the ring's apparent width near and inside the horizon. The critical curve lies at the observer's critical angle, not at the photon sphere's coordinate radius.
- **Geometry.**
  - Shadow: no ray misclassified out of about 2 million per observer, for 13 observers.
  - Successive images: float64 quadrature shows their separations and widths shrinking by e^-pi per order from order 3 on, for the falling observer and inside the horizon.
- **The third-order limitation.**
  - The old 64 x 64 references were off by 7–45%; new anisotropic and balanced references quantify the uncertainty.
  - The remaining error is under-resolved spatial integration of extremely nonlinear footprints. Lens-aware sampling converges monotonically with density; point sampling converges far slower.
  - The non-monotonic step at 1 r_g is pre-asymptotic, not reference noise.
- **Tools and checks.**
  - Diagnostic views `ring_view` (per-order disk light, sky, stars, diffuse, fate, critical curve, order map); the parts sum to the image.
  - Exact straight-edge coverage (experimental): inner-edge coverage nearly exact.
  - Point-strip configurations validated at native 8K.
  - Construction-frame non-finite path fixed.
- **Next.** Independent review. Stop before I4 or Phase 6. [Report](RING-01-01.md)

## LENS-01 / 03 · 2026-12-09

Independent review accepted LENS-01/02 and, later, iteration 03 (completing I2). Iteration 03 was delivered on `lens-01-iteration-03`. All new modes are experimental and off by default. With `lens_disk` off, the renderer is pixel-identical to the accepted lens-point configuration and to production.

- **Disk footprint.** The thin-disk crossing angle depends only on the orbital plane, so the crossing point's Jacobian follows from the LENS-01/02 sensitivity w, the crossing's orbit slope and the plane's rotation. A second variation measures the footprint's linearity (kappa).
  - Against float64 quadrature the analytic Jacobian is accurate to 3e-5 (first order) and 1e-3 (third order).
  - Float32 neighbouring rays are 10-1000 times worse.
- **Disk filtering.** The emission is evaluated along the footprint's major axis (`line-emission`). The edges are box-averaged over the footprint. Nonlinear and inner-edge samples are rendered again as 4 x 4 sub-samples (`line-emission-x`, the candidate).
  - Against converged references (sources A-H, seven states), second-order p95 errors fall from 74-640% (production) to 2-49%, and third order from 480-3900% to 28-320%.
  - Filtering raw channels before the exponential mapping biases means by up to -19%; per-tap emission by about -1%.
- **Compositing.** Corrected coverage fixes disk edges against the sky (uniform-sky p99 47% -> 1.6%). Stars near occluding edges keep pixel-scale leakage (production does the same; flux is conserved).
- **Capture tool.** The white band in tiled controls is fixed. Tiled windows are now pixel-identical to full frames.
- **Stars.** The point-star remainder is 10-59% low where lensing widens kernels in both directions. `point-strip` corrects it, with a +1% to +4% residual. Star seeds 0-63 are calibrated; other seeds are refused.
- **Cost (8K, per pass).** `line-emission` adds 1-6% to lens-point; `line-emission-x` costs 1.9-5.3x lens-point, mostly from second-pass divergence. Two driver resets occurred with the two-pass mode before per-band syncs and the flag-binding fix.
- **Next.** Independent review. I3 and Phase 6 await approval. [Report](LENS-01-03.md)

## LENS-01 / 02 · 2026-12-08

Independent review accepted LENS-01/01. The production RK4 geodesic solver is retained unchanged, and the centred-variable solver is rejected. Iteration 02 was delivered on `lens-01-iteration-02` and accepted on 2026-12-08: lens-aware pixel footprints and finite-beam sampling for the sky, stars and, where justified, the disk. Experimental modes stay non-default.

- **Mode.** Experimental `lens_footprint`, off by default. With it off the shader, config digests and images are unchanged.
- **Method.**
  - The pixel footprint is mapped through the symmetric Schwarzschild Jacobian diag(dPhi/dalpha, sin Phi / sin alpha), with the radial factor from a sensitivity integrated beside the accepted RK4.
  - The diffuse sky is box-integrated over the mapped footprint, and along a log-linear map near the critical curve.
  - Stars are point sources through the mapped observer PSF: images keep their size and carry magnified flux.
- **Candidate.** `lens_footprint=point` on D09-S1-R3.
- **Results against converged references.**
  - Critical-row diffuse error: p95 0.09–0.40%, against 17–70% for production S1 and up to 99% (max) for production 32x32.
  - Uniform sky exact.
  - Star flux within a few percent of mu F, with under 1% sub-pixel phase spread at caustics, against 82–378% in production.
  - 8K critical-curve sampling error 2–5x lower.
  - Cost: 1.6–2.2x production per 8K scene pass.
- **Defects found and fixed during the iteration.**
  - GPU acos imprecision.
  - Non-converging linear strata.
  - The branch inlined in the orbit loop (up to 29x the cost; one driver reset).
  - Non-finite samples on the critical direction (the flicker tail).
- **Next.** Review. The proposed LENS-01/03 is the lens-aware disk footprint (production's disk estimate is 7–200x too small near the photon sphere and for second-order images). [Report](LENS-01-02.md)

## LENS-01 / 01 · 2026-12-08

I1 is accepted and complete. The production comparison configuration is explicit offline preset `D09-S1-R3`. The exact D09, S1, legacy and prior experimental configurations remain available at checkpoint `9d819d2`. I2 is active for the Schwarzschild audit. Headset release validation is pending. [Iteration report](LENS-01-01.md)

- **Source control.** Work is on `lens-01-iteration-01`, from `9d819d2`. `cosmic_engine/` and its shaders are unchanged; all instrumentation is in `tools/lens01_*.py`.
- **Delivered (awaiting review).** The audit report with the independent float64 reference, near-critical study, static and falling validation, interior audit, disk-intersection checks, classification maps, optical-effect isolation, motion samples and performance. Review bundle: `renders/refinements/LENS-01/01/independent-review.zip`.
- **Findings.**
  - The accepted RK4 solver meets the proposed accuracy requirements everywhere except within about 10⁻³ rad of the critical curve, where float32 rounding is amplified by the logarithmic divergence of the deflection.
  - Near the shadow, pixel-footprint sampling error is about 100× the geodesic error.
  - The blue glow is the physical g³ factor, coloured by the RGB hue approximation.
  - The centred-variable trial is rejected.
- **Tests.** 95 pass with OpenGL; legacy and accepted D09 frames are pixel-identical.
- **Recommended next.** LENS-01/02: a lensed pixel footprint for sky and star filtering. I3 and Phase 6 await approval.

## DISK-01 / 10 · production integration, sampling correctness and final acceptance, 2026-12-08

- **Source control.** Work is on `disk-01-iteration-10`, from the iteration 09 tip (c37f402). `main` and `phase5-baseline` are unchanged.
- **Review decision on 09.** Accepted; D09 approved as the release candidate, not the default.
- **Production renderer.** `cosmic_engine/offline.py` adds named presets (`legacy`, `D09`, `D09-S1`, `D09-S3`, `D09-S1-R3`), the production shutter (4 → 8 → 16 samples), shot-bounded exposures, S1 supersampling, R3 field reuse, resumable PNG frames, and streamed, spherically tagged video. It reproduces the accepted D09 stills pixel for pixel.
- **Decisions:**
  - S1 (2×2) adopted; S3 rejected; S4 not justified.
  - R3 adaptive field reuse adopted; R2 rejected; exact regeneration kept as the reference.
- **Recommended:** preset `D09-S1-R3`.
- **Evidence:**
  - film-clock segments of nine passages at 1080p and six at 8K equirectangular, point-sampled against corrected;
  - tagged 8K HEVC and 4K H.264 360° reels (FFprobe-validated, not headset-tested);
  - per-phase and end-to-end performance;
  - estimates: 11.8 h for the five-minute film at 8K, 2.3 h at 1080p.
- **Tests.** 86 pass with OpenGL; legacy pixel-identical at nine presets; replay and resume identical.
- **Next.** Independent review. D09 is not the production default; promotion, I2 and Phase 6 await approval. [Report](DISK-01-10.md)

## DISK-01 / 09 · material selection, temporal convergence and candidate D09, 2026-12-08

- **Source control.** Work is on `disk-01-iteration-09`, from the accepted iteration 08 tip. `main` and `phase5-baseline` are unchanged.
- **Review decision.** Iteration 08 was accepted. O-fast is the evaluator of O, O-B the developmental morphology, E artistic emission, BE40-T4 the experimental reference.
- **Recommended D09:** `O-BE-wide` at 4096², E with f = 0.30 and T ∝ F^1/4, `amber35`, T2, −0.5 EV, and a 60 FPS 180° shutter (4 samples; 16 inside 5 r_g).
- **Validated:**
  - wide search, error below 0.00005;
  - radial flux residual 1.6–3.0%;
  - five-minute stationarity and Keplerian motion in both channels;
  - 8K equirectangular sufficiency of 4096²;
  - shutter convergence on the film clock.
- **Blockers:** the shutter is not yet in the renderer; distant glitter needs spatial supersampling or anisotropic filtering; strong-field sampling costs about 3 s per 8K frame.
- **Tests.** 59 pass with OpenGL. Legacy renders are pixel-identical at nine presets.
- **Review.** Accepted 2026-12-08; D09 approved as the release candidate. [Report](DISK-01-09.md)

## DISK-01 / 08 · efficient filaments, local morphology and radiative material, 2026-12-08

- **Source control.** Work is on `disk-01-iteration-08`, from the accepted iteration 07 tip. `main` and `phase5-baseline` are unchanged.
- **Review decision.** Iteration 07 was accepted. Candidate O at 4096² with the V7 display is the experimental morphology reference; it is not production.
- **Track A, efficiency.** `--disk-flow O-fast` reproduces O bit for bit (35 full frames, three seeds, t = 0–299.5 s, 2048² and 4096²). It is 8.3–9.1 times faster: 31 ms at 2048² and 117 ms at 4096², against 274 and 1040 ms. It uses per-timestamp filament records and a conservative candidate index. Rasterization was rejected. Banded reference generation bounds GPU submissions.
- **Track B, morphology.** The combed look comes mainly from long, sheared meso strands. O-B lowers fine-band coherence from 0.80 to 0.71 with fine detail and orbital direction kept.
- **Track C, radiative.** Sharp emission ribbons are not established physics for an optically thick thermal photosphere. The energy-conserving split E is explicitly artistic. With T ∝ F^{1/4} and the artistic ember palette, the close-up reads incandescent for the first time.
- **Temporal.** At 4K the close views move 6–10 px per 60 FPS frame across the finest streaks. A 180° shutter is advisable at 30 FPS and for the sharper split.
- **Tests.** 56 pass with OpenGL. Legacy renders are pixel-identical at all nine presets.
- **Review.** Accepted 2026-12-08. [Report](DISK-01-08.md)

## DISK-01 / 07 · intrinsic filament morphology, 2026-12-08

- **Source control.** Work is on `disk-01-iteration-07`. `main` and `phase5-baseline` are unchanged.
- **Research.** MRI shearing-box studies (Guan et al. 2009, Ross & Latter 2018, Zhdankin et al. 2017) give thin, trailing (7–17°), finite, intermittent ribbons at and below the disk thickness H. That is 0.02–0.4 r_g for a thin disk.
- **Root cause.** F2 has under 0.5% of its variance below 0.2 r_g, and its fine scales are near-isotropic grains. Texture resolution was not the limit.
- **Experiments.**
  - Coherent-noise changes (K) were all rejected.
  - Explicit sheared filaments (L), hierarchy (M) and disruption (N) led to candidate O (`--disk-flow O`).
- **Candidate O.** It has 2.6–2.9 times V7's displayed detail in the finest bands of native 4K close-ups, at unchanged brightness and with no clipping. It keeps F2's five-minute stationarity, Keplerian motion and comoving times, with lower band modulation. Its motion is smooth.
- **Trade-offs.**
  - O is more aligned than F2 (coherence 0.84–0.86 against 0.68–0.77).
  - About 1–2.5% of texels are softly saturated.
  - Field generation takes 1.04 s per frame at 4096².
- **GRMHD data.** No public dataset resolves a thin disk at these scales; our own shearing-box runs are the credible data path.
- **Tests.** 46 pass with OpenGL. Legacy renders are pixel-identical at all nine presets.
- **Review.** Accepted 2026-12-08 as the experimental morphology reference (not production). [Report](DISK-01-07.md)

## DISK-01 / 06 · F2 validation and highlight detail, 2026-12-07

- **Source control.** Work is on `disk-01-iteration-06`. `main` and `phase5-baseline` are unchanged.
- **F2 validated.** Five minutes on three seeds, plus 4096². Structure stays diverse (coherence 0.68–0.77, against F's 0.94–0.97) with a Keplerian pattern speed and no inner-disk temporal aliasing. Ablations show the multiple scales and scale-dependent lifetimes carry the benefit.
- **Foam diagnosed.** The legacy palette turns small temperature changes into brown-to-white hue jumps. The Phase 5 shoulder leaves only about 13 code values for the brightest quarter of a close-up. Bloom and highlight desaturation are negligible.
- **New options, all non-default:**
  - luminance-preserving palettes, including a validated blackbody (P4);
  - wide-shoulder (T2) and photographic (T3) tone curves;
  - F2 ablation switches.
- **Candidate V7.** F2 · Cr · amber · T2 · −0.5 EV. It keeps V6's scene brightness, gives 3.5 times its highlight detail with every star retained, and shows steady motion.
- **Remaining limits.**
  - Native 4K crops stay soft; intrinsic fine-scale morphology is the proposed next step.
  - Face-on highlights are darker than V6's.
  - The distant disk is paler than legacy.
- **Tests.** 41 pass with OpenGL. Legacy renders are pixel-identical at all nine accepted presets.
- **Next.** Independent review. Production replacement, I2 and Phase 6 remain unauthorized. [Report](DISK-01-06.md)

## DISK-01 / 05 · experimental renderer integration, 2026-12-07

- **Source control.** Imported the bundle history into the main repository. `main` holds iteration 04 and the accepted baseline is tagged `phase5-baseline`. Iteration 05 is on `disk-01-iteration-05`.
- **Integration.** F is integrated as a non-default disk field (`--disk-flow`), with emission mappings A–D, stage probes and an experimental display curve. The default renders stay pixel-identical to the accepted baseline.
- **Detail survival.** The field survives sampling, accumulation and the frequency shift. The cinematic tone curve is the dominant loss.
- **Candidate.** F with mapping Cr at −1 EV (V5) is the recommended integrated candidate. It gives 1.4–1.8 times the legacy disk's final detail at the accepted exposure, as irregular structure instead of concentric bands.
- **Legacy at real cut times.** The legacy texture fades into rings at the disk times the film actually reaches.
- **F2.** A multi-scale experiment with the best structure. It needs iteration 04-style validation next.
- **Motion.** MP4 samples are at 30 FPS. Motion acceptance is pending.
- **Tests.** 36 tests pass with OpenGL.
- **Next.** The independent review. Production replacement, I2 and Phase 6 remain unauthorized. [Report](DISK-01-05.md)

## DISK-01 / 04 · sustained multi-scale flow, 2026-12-07

- Completed and ran the standalone five-minute study on the RTX 3050 from this session: 23 captures, eleven cases, three seeds, 2048² and 4096². Every capture verified the renderer and replayed deterministically. A separate run compares R16F and R32F state.
- Recommended F, finite-lived structure with a 0.64-local-period lifetime, for independent review. It is statistically stationary for five minutes, moves at the Keplerian pattern speed and is converged at 2K. Review points are crossing-streak ghosts during renewal and a modest band-locked sharpness modulation. B's winding into aliased grooves is confirmed. G, grid advection with curl, and H, MacCormack with a relaxation source, are rejected. The bounded MacCormack update loses tracer with R16F state.
- Added 7 synthetic diagnostic tests. The production renderer is unchanged and the legacy disk remains the default. Next: the independent review decision. Integration, I2 and Phase 6 are not authorized. [Completion report](DISK-01-04.md)

## DISK-01 / 03 · standalone accretion flow experiment

The owner accepted the iteration 02 diagnosis and retained the legacy disk as production baseline. The desktop RTX capture and iteration 03 evaluation are complete. B is recommended for independent review of its radius-dependent shear. C and D show oversized vortices, and D smooths their finer filaments. No hybrid was warranted. The outstanding decision is the owner's assessment of the native crops and short clips. [Experiment report](DISK-01-03.md) · [Comparison sheet](../renders/refinements/DISK-01/03/contact-sheet.png)

## DISK-01 / 02 diagnostic candidate

- Iteration 01 was rejected. The original Phase 5 disk remains the accepted visual baseline. Added the five isolated experiments and a separate gold color test alongside the unchanged default.
- The RTX desktop run is complete. All four 720p legacy controls reproduce the accepted baseline. In the cinematic close-up, the tone curve compresses relative contrast from 0.345 to 0.027 after volume integration has already smoothed emissivity detail. Variant C improves the outer taper at a 54% GPU cost increase in the 4K close-up. E still exhibits washout. Keep legacy for independent review. The next action is the owner's assessment of the matched stills. Phase 6 and I2 are paused. [Report, measurements and comparison sheets](DISK-01-02.md)

## DISK-01 / 01 candidate, 2026-12-07

- Added opt-in conservative and cinematic plasma disks with finite vertical extent, separate density and thermal fields, gray transfer and orbiting multiscale structure. The accepted Phase 5 disk remains the default.
- The owner captured all nine matched views plus close-up motion and 4K detail on the RTX 3050. The candidate preserves lensing but loses close-up texture and adds blunt edge-on ends. It also costs roughly 4–5× the legacy GPU time in the 4K close-up. See the [DISK-01 review](DISK-01.md) for metrics, artifacts and limitations. Await independent review and owner direction. The legacy disk remains the default, and Phase 6 remains paused.

## Visual refinement baseline, 2026-12-07

- Snapshotted the accepted Phase 5 workspace at `78c0657958ab16d755118ae90efb5cda6edcc154` in the local Git bundle under `renders/refinements/BASELINE/01`. The main Git index remained untouched because the sandbox denied its write lock.
- Added fixed-pose capture and comparison tooling, nine camera presets and equivalent Intel Iris Xe measurements at 1280 × 720. The reference and repeat runs matched pixel for pixel. All 18 tests passed with OpenGL enabled.
- The owner ran the same nine presets on the RTX 3050. Verified the renderer, configuration, source hashes and PNG hashes. The RTX artifacts are in `renders/refinements/BASELINE/01/rtx3050`. Read [VISUAL_BASELINE.md](VISUAL_BASELINE.md) for the pipeline inventory, both devices' measurements, limitations, and comparison commands.

The baseline awaits independent review and owner acceptance. Phase 6 remains paused. Start no visual improvement until the owner supplies its scope.

## Phase 5 checkpoint, 2026-12-07

- The owner set the finished runtime to five minutes with the horizon at 80%. The cinematic timeline crosses at 4:00 and ends after one minute inside. The timeline maintains a positive, continuous proper-time rate through the crossing. A separate preview-speed multiplier enables quick review.
- Verified the preview timing and interior visibility. The five-minute cut at 30× crosses at 8 seconds and ends at 10 seconds. All 12 tests passed with OpenGL on Intel Iris Xe. GPU tests checked the exterior sky angle and axial redshift against Cunningham's Schwarzschild optics at 2, 1 and 0.75 r_g.
- Added a cinematic HDR intermediate, exposure, restrained bloom, tone mapping and grading. The timed cut starts at 60 r_g for a wider sense of scale. The original stationary black hole render remains the baseline. A matched baseline capture was unchanged pixel for pixel.
- Added an optional procedural ambient score with a camera-relative cue. Verified XAudio2 startup, playback progress, pause, direction changes and stop at the cut endpoint. Listening evaluation and the final audio mix remain open.
- The owner approved the visuals and reported no audible score. Added stronger upper harmonics, raised preview gain, shortened the fade-in and added `--audio-volume`. PCM tests verify audible-band content and the seamless loop boundary. Owner listening confirmation remains open.
- Added Vesper’s opening designation and Rao’s five Waypoint Station calls. The first three sound live, and the two after crossing are onboard recordings. Validated cue timing, radio filtering, caption fallback, score ducking, pause and local WAV playback with test signals. All 16 tests passed with OpenGL enabled. Installed Windows voices could be enumerated, but Windows speech synthesis failed in the Codex session. The scratch spoken performance needs verification in desktop PowerShell or recorded WAV takes.
- Prepared a single-take human audition with a clipped opening line, steadier radio compression and short transmission static. Verified that one WAV plays at 0:25 and missing takes use their timed captions. The human take and listening review remain pending.
- The owner chose the generated voice over the human audition. Strengthened the transmission static and added short, partial signal fades while keeping the same voice and cues. Use `--narration` without any recordings. Desktop listening review remains open.
- All 14 tests passed with OpenGL enabled on Intel Iris Xe. Verified bloom filtering, resizing to odd dimensions, the 4:00 crossing and the five-minute cut endpoint. BENCHMARKS.md records the short baseline and cinematic runs. The renderer still presents SDR. RTX 3050 measurement and real-time desktop visual and audio review remain open.

The owner approved the cinematic visuals and revised narration at the Phase 5 review boundary. Phase 6 begins with genuine spherical ray generation and equirectangular rendering. Next, compare one matched perspective and 360-degree frame, check the longitude seam and poles, and benchmark the panoramic resolutions before committing to an output resolution.

## Phase 4 checkpoint, 2026-12-07

- Added `--scene infall` with radial free fall, an observer proper-time clock, aberration, gravitational and Doppler frequency shifts, and beaming. The trajectory crosses the horizon and ends at 0.75 r_g. Space pauses, B turns the view around, and R restarts.
- The trajectory is in `cosmic_engine/infall.py`. The shader initializes rays from the Painlevé–Gullstrand infall frame and uses the existing Schwarzschild orbit integrator and disk emission.
- All ten tests passed with OpenGL enabled on Intel Iris Xe. Verified the free-fall velocity numerically, finite proper crossing time, visible rear-facing sky through the horizon and at 1 r_g, and a stable paused image. Captures from the stationary straight-ray and Schwarzschild modes matched their earlier baselines pixel for pixel.
- BENCHMARKS.md records an early-trajectory Intel preview sample. Desktop visual review and RTX 3050 measurements remain open. Color shifts and the interior lighting boundary are documented approximations.

The owner approved moving into Phase 5 pacing and rear-view validation. See the Phase 5 pacing checkpoint above.

## Phase 3 checkpoint, 2026-12-07

- Added fast midpoint and higher-accuracy RK4 Schwarzschild ray tracing to the black hole scene. The view shows a lensed far side of the disk and an additional narrow image near the shadow. The original disk emission is used in both modes.
- The integrator is in `cosmic_engine/shaders/schwarzschild.glsl` and the disk and sky intersections are in `black_hole.frag`. `--lensing off` matched the original Phase 2 capture pixel for pixel.
- The opt-in OpenGL test passed on Intel Iris Xe. It checks capture versus escape around the critical impact parameter, the circular orbit at 3 r_g, bending against independent quadrature and conservation of the orbit first integral in the higher-accuracy mode. All seven tests passed with OpenGL enabled.
- Compared all three modes at 1280 × 720 on Intel. Desktop review and RTX 3050 timing are pending. Unresolved higher-order structure and warped star filtering can alias near the critical curve. See BENCHMARKS.md and PHYSICS.md.

The owner confirmed the viewing controls work in the desktop preview. Phase 3 is at the review boundary. A controlled comparison of the three lensing modes on the RTX 3050 remains open. After approval, Phase 4 begins with radial free fall, an observer proper-time clock and the infalling camera's local frame.

## Phase 2 checkpoint, 2026-12-07

- Added `--scene black-hole` with straight-ray shadow occlusion, an inclined accretion disk, differential rotation, procedural plasma detail and temperature-dependent artistic colors. Exposure, disk luminosity, outer radius and inclination are configurable.
- The shader is in `cosmic_engine/shaders/black_hole.frag`. Both camera scenes reuse the environment in `cosmic_engine/shaders/universe.glsl`. The underlying physics and omissions are documented in PHYSICS.md.
- Six tests passed. All three scenes compiled and rendered on Intel Iris Xe. Black hole readbacks verified deterministic fixed-time frames, a dark central pixel, visible animation and changes from all four scene controls. Inspected a captured default frame and adjusted the starting distance to fit the disk. BENCHMARKS.md records the short preview timing.
- The shadow proxy cannot depict close approaches or the interior. Phase 2 timing on the RTX 3050 remains unmeasured.
- Refined disk detail after the owner saw softness at 1080p. Intel Iris Xe readbacks at 720p and 1080p verified deterministic fixed-time output, continued texture motion at 60 seconds and a smooth transition across a texture crossfade. Inspected a 1080p frame at 60 seconds. Desktop visual confirmation of the revised texture remains pending.
- After the owner reported that softness persisted, added finer high-contrast filaments with pixel-footprint filtering. A matched 1080p Intel readback showed stronger local contrast in a disk crop and verified repeatability and crossfade continuity. Desktop review of this pass remains open.
- Replaced the filament darkening with a continuous emissive base plus additive bright bands and strands after feedback about patchy black gaps. In a matched 1080p disk crop, the fifth-percentile luma rose from 75 to 138 on an 8-bit scale. GPU checks confirmed animation, fixed-time repeatability and a dark central shadow. Desktop review of the new emission remains open.
- Restored an even glow around each radius after the remaining dim patches were reported. Continuous bright bands provide contrast, with the rotating noise bending the bands while the base follows the smooth radial emission profile. Verified animation, repeatability and crossfade continuity at 720p and 1080p on Intel and inspected a 1080p capture.
- The owner preferred the first delivered Phase 2 rendition. Restored its original shader, including the original texture, banding and filtering. The intervening visual experiments above are historical.

The owner confirmed that the restored original rendition works on the desktop. Phase 2 is at its review boundary. Once approved, start Phase 3 with an inexpensive lensing approximation that can be compared against the straight-ray preview. Validate photon trajectories in Schwarzschild spacetime as a later step in that phase.

## Phase 1 checkpoint, 2026-12-07

- Implemented the procedural universe in `cosmic_engine/shaders/universe.frag` and camera movement in `cosmic_engine/camera.py`. The default preview uses world-space stars, spiral galaxies and dust clouds. The original shader remains available with `--scene waves`.
- The preview accepts a star seed and vertical field of view. Perspective ray generation is independent of the sky sampler, which can later accept equirectangular rays.
- Six tests passed. An Intel Iris Xe OpenGL run verified shader compilation, identical framebuffer bytes for identical inputs, changed output for camera motion and a different seed, and restoration of the original output when restoring the pose. Simulated key state exercised forward movement, rotation and reset. The window title updated during a frame loop.
- Collected a short Intel preview timing. The owner's desktop log also confirms the universe preview ran on the RTX 3050 for 21.84 seconds at a reported 1092.74 FPS. Offline throughput and sustained resource measurements remain open.
- Added mouse-drag look, yaw and pitch in the title, and optional automatic yaw with `--pan` after the owner reported an apparently stationary preview. An Intel OpenGL run verified that a simulated Pyglet drag event and automatic panning each changed the rendered framebuffer and updated the title.

The owner confirmed that the camera now pans in the desktop preview. Manual translation and dust parallax have no separate desktop visual confirmation. Phase 1 is at its review boundary. After approval, Phase 2 begins with the black hole shadow and procedural accretion disk.

## Phase 0 checkpoint, 2026-12-07

- Initialized Git in an empty project directory and created .venv using Python 3.12.1. Git 2.52.0.windows.1, Node 24.16.0 and npm 11.13.0 were available. FFmpeg was absent from PATH.
- The handover records Windows 11 on an ASUS Vivobook K3605VC with an Intel Core i5-13500H and 16 GB RAM. Local `nvidia-smi` confirmed the RTX 3050 Laptop GPU is present. See BENCHMARKS.md for the device snapshot.
- The preview entry point, GLSL shaders, package metadata and tests are in place. The shader is an animated full-screen wave pattern. The app requests OpenGL 3.3 and reports the active context and interactive timing.
- Three non-graphics tests passed with both unittest and pytest, and CLI help ran successfully. Desktop installation resolved the initial sandbox package-index blocker.
- The owner's desktop log confirms a 10.51-second shader preview run on Intel Iris Xe with OpenGL 3.3. See BENCHMARKS.md for startup and timing details.

- The owner's follow-up desktop log confirms the preview ran for 5.13 seconds on the NVIDIA GeForce RTX 3050 4GB Laptop GPU with OpenGL 3.3 and driver 576.28. Both GPU selections are recorded in BENCHMARKS.md.

Phase 0 implementation and GPU verification are complete and ready for owner review. The logs do not capture visual confirmation of the animation, title updates or resize behavior. Sustained performance and offline throughput remain open questions. After owner approval, the next concrete action is to start Phase 1 with deterministic, direction-based stars.
