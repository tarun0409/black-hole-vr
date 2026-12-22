# Cosmic Engine — project handoff

## Where to resume · 2026-12-08

During iteration 10 review the owner requested a verbatim log of incoming detailed prompts. Read [requirements.md](requirements.md) alongside this handoff on every catch-up.

**Current status · SCIENCE-01/16 delivered (2026-12-22). I9 open; independent review pending.**
- **Branch:** `science-01-iteration-16` from `82b1528` (the completed /15 tip): code `5e24c69`, records. [Report](docs/SCIENCE-01-16.md); /15 clarifications [SCIENCE-01-15-clarifications.md](docs/SCIENCE-01-15-clarifications.md); bundle `renders/refinements/SCIENCE-01/16/independent-review.zip`.
- **Question:** does recombination change the light seen during the fall?
- **Findings:** LTE recombination alone changes the film's light by at most 3.1% where all controls pass. Hydrogen bound-free opacity raises it by 26-114% at the last frame (E/E0 0.888 skin70, 0.654 skinmu, 1.065 none-C1) and by 53-91% at the opening on the credible domain: the photosphere absorbs the disk's own ultraviolet light, cool layers warm (68 r_g 7,700 -> 10,900 K) and Compton exchange falls from 0.105 to 0.024 F0 at 14 r_g. The heating law stops mattering for skin70 (ramp against uniform at the last frame -30.4% -> -0.4%; within 6% in the band even with a tenth of the hydrogen opacity). E/P - 1 at the last frame stays +13.9% / +6.8% / +4.7%. V/E - 1 at the last frame under C: +0.90 +- 0.02% (skin70), +8.21 +- 0.10% (skinmu), +0.38 +- 0.09% (none-C1), against +0.88, +7.89 and +0.24% under A. Credible domain 6.1-100 / 6.1-108 / 6.1-93 r_g; 45-52% of the solved light at the opening and 0.5-0.8% at the last frame lies outside it. LTE is doubtful at 7-43 r_g in skin70 (n = 2 and 3 populations 2-3.4x), and metals could move the 14 r_g band by up to 12-24%. 987 of 1,097 states accepted (77 of them balanced but outside /15's strict stopping rule); failures at 6.03-6.15 r_g and beyond 108-147 r_g recorded.
- **Recommended:** Keep the prescribed source in the film, labelled, and E as the geometric reference. For physical comparisons use the source with bound-free opacity (model C or D) instead of /15's. Next I9 decision (not started): let the density respond to the solved temperature and opacity, or close the physical-source question.
- **Regression:** On the final sources `5e24c69`: CPU 405 passed / 84 skipped; process-isolated GL 489 passed in 56 files, none skipped, no native crashes; all eleven freezes exact on the RTX 3050. The conventional one-process GL run was skipped (12.7 GiB of commit free, about 16.7 needed).
- **Next action:** independent review. Stop before /17, deployment or production. /16 was delivered without a push, as its brief required; the owner then approved it, and the branch was pushed on 2026-12-22.

**Earlier status · SCIENCE-01/15 delivered (2026-12-22), since reviewed (accepted by independent review as a conditional Compton-exchange experiment; force table and depth label corrected in /16).**
- **Branch:** `science-01-iteration-15` from `911b463` (the completed /14 tip): code `fe45bd1`, records. [Report](docs/SCIENCE-01-15.md); /14 clarifications [SCIENCE-01-14-clarifications.md](docs/SCIENCE-01-14-clarifications.md); bundle `renders/refinements/SCIENCE-01/15/independent-review.zip`.
- **Question:** can Compton scattering balance the disk atmosphere?
- **Findings:** With Compton exchange the original uniform heating gives a finite, converged atmosphere on every fixed column and radius solved (387 states over five structures; emergent flux within 7.1e-6 F0 and local balance within 2.1e-8 F0 where T_eff >= 1e4 K); at zero coupling it fails as in /14, and T_top scales as 1/lambda. Supported domain 6.124-72.68 r_g (theta_e <= 6.1e-4); only the innermost 0.003 r_g is relativistic, in gas already excluded as too cool. Uniform heating leaves the skin above tau_es 0.01 out of force balance (up to 2.4 g). The /14 gap between heating controls does not close for skin70 (rho/ramp at g = 7: 1.77 -> 1.74): the ramp withholds heat from the photosphere itself (tau_es < 2.4), while uniform and rho agree within 7%. Film, last frame, uniform heating: skin70 E/E0 0.669 and E/P - 1 +12.95% (ramp 0.466, +14.25%), skinmu 0.520 and +6.56%, none-C1 0.497 and +4.41%. Compton exchange changes the stills by <= 3 codes against /14 for the same heating law. V integration repaired (path step; table source read at equal column fraction): the published /14 V/E values were 0.4-0.8 points too low; now V/E - 1 at the last frame is +0.83% (skin70), +7.91% (skinmu), +0.21% (none-C1) under uniform heating, and hardly depends on the heating law (<= 0.16 points).
- **Recommended:** Keep the prescribed source in the film, labelled, and E as the geometric reference. The uniform-heating Compton source is the first that closes the energy budget without an arbitrary control; use it only as a labelled comparison source. Next I9 decision (not started): add bound-free opacity to the same solver (hydrogen alone is 1.0-1.8 x free-free at 550 nm in the photosphere), or close the physical-source question.
- **Regression:** On `fe45bd1`: CPU 387 passed, 84 skipped; process-isolated GL 471 passed in 55 files, no native crashes; all eleven freezes exact. Conventional one-process GL not run (13.3 GiB of commit headroom against about 16.7 needed).
- **Next action:** independent review. Stop before /16, deployment or production. Keep the remote up to date (owner, 2026-12-22): scan, then push all branches after each completed iteration, without force.

**Earlier status · SCIENCE-01/14 delivered (2026-12-22), since reviewed (accepted as a conditional free-free energy experiment; its V/E values are corrected in docs/SCIENCE-01-14-clarifications.md).**
- **Branch:** `science-01-iteration-14` from `5e2d38c` (the completed /13 tip): code `a35641f`, records. [Report](docs/SCIENCE-01-14.md); /13 clarifications [SCIENCE-01-13-clarifications.md](docs/SCIENCE-01-13-clarifications.md); bundle `renders/refinements/SCIENCE-01/14/independent-review.zip`.
- **Question:** can the atmosphere radiate the power supplied to it?
- **Findings:** Uniform heating is inadmissible for the free-free continuum: T >= (q0/(A rho))^2 diverges in tenuous gas at every radius and structure (mass above 1e6 K 1.1e-7 to 2.7e-3), although the global flux still closes. Two controls that move <= 0.5% of the power close the budget at all radii solved (surface 6.5e-4, depth 6.7e-4 F0, worst layer 8.1e-3), removing the /13 flux defects. The balanced optical flux is 28-50% of a T_eff blackbody (550 nm, 14.149 r_g); visible light agrees between controls within 4%, but the infrared that Doppler shifts bring into the film does not for skin70 (2 um 0.67 against 0.53). Film: E_new/E0 0.25-0.64; skin70 last-frame E/P - 1 +16.53% -> +12.92% (rho) / +14.24% (ramp), skinmu +7.29% -> +6.50 / +6.59%, none-C1 +5.04% -> +4.40 / +4.46%. V/E - 1 at the last frame falls slightly and agrees between controls (skin70 +1.06% -> +0.46 / +0.41%; skinmu +8.98% -> +7.56 / +7.80%). Omitted Compton exchange amounts to 0.21-0.25 F0 (reduced columns) and 1.3-3.7 F0 (C = 1), would cool the rho control's hot layers and warm the ramp's cold ones, and removes the divergence.
- **Recommended:** Keep E as the geometric film reference with the prescribed source labelled as such; adopt no spectrum from /13 or /14. Next I9 decision (not started): include Compton exchange in the coupled transfer and energy equations, uniform heating first, or stop pursuing a physical source for the film.
- **Regression:** CPU 378 passed, 84 skipped; process-isolated GL 462 passed in 54 files, every file exit 0, no native crashes; conventional one-process GL not run (14.9 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact on the first attempt; sources unchanged at `a35641f`.
- **Next action:** independent review. Stop before /15, deployment or production. Push only on request.

**Earlier status · SCIENCE-01/13 delivered (2026-12-21), since reviewed (accepted as a fixed-temperature transfer experiment; clarifications recorded in docs/SCIENCE-01-13-clarifications.md).**
- **Branch:** `science-01-iteration-13` from `74e505e` (the completed /12 tip): code `f98bd75`, records. [Report](docs/SCIENCE-01-13.md); /12 clarifications [SCIENCE-01-12-clarifications.md](docs/SCIENCE-01-12-clarifications.md); bundle `renders/refinements/SCIENCE-01/13/independent-review.zip`.
- **Question:** does the prescribed source predict the light that escapes?
- **Findings:** The solved spectra (free-free + electron scattering, Feautrier, fixed /12 temperature) fail energy closure in every case (free-free C = 1 +36-40% from hot deep layers; reduced columns 0.47-1.06 x F0, grey 0.12-0.99); they are not diluted blackbodies (free-free fits 8-21% rms) and darken less toward the limb (b ~ 1.5-1.75 at 550 nm against 2.06). Optical free-free light thermalises near tau_es 1-3, the bolometric light at tau_es 12-90; the /12 one-zone tau* tracked only the uniform profile. In the film the solved spectra lower E/P - 1 in every case: film mean by 0.08-0.32 points, strict interior by 0.5-2.2, last frame by 0.8-3.5 (skin70-C0.1 +16.53% -> +13.06%); raw, flux-normalised and cool-masked variants agree within 0.35 points; the cause is the non-Planck spectral shape sampled at E's larger Doppler factors. Absolute brightness (E_new/E0 0.31-1.03) and colour are conditional on the failed energy budget. On identical selected rays V and E change alike (V_new/V0 = E_new/E0 within 0.01-0.02); no-hit V light dims to 0.34-0.43. RTX display: the spectral change covers 2.9-9.5% of the sphere over 10 codes, 10-30x the change between support laws; coverage unchanged; controls equal /12 to 0 codes. A first pass clamped g at 4 (the film reaches 8.63) and was superseded (kept as *-g4).
- **Recommended:** E stays the film reference for geometry and relative light with a stated spectral uncertainty (E/P interior +-3.5 points, film mean +-0.3); the prescribed blackbody stays a labelled artistic source, neither confirmed nor replaced; no colour factor. Next I9 decision (not started): whether to solve an energy-conserving (radiative-equilibrium) LTE temperature before any spectral source enters the film.
- **Regression:** CPU 368 passed, 84 skipped; process-isolated GL 452 passed in 53 files, every file exit 0, no native crashes; conventional one-process GL not run (10.65 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact (temporal02 verified in a standalone rerun after an in-run MemoryError at 2.9 GiB free); sources unchanged at `f98bd75`.
- **Next action:** independent review. Stop before /14, deployment or production. Push only on request.

**Earlier status · SCIENCE-01/12 delivered (2026-12-21), since reviewed (accepted as a conditional sensitivity study; clarifications recorded in docs/SCIENCE-01-12-clarifications.md).**
- **Branch:** `science-01-iteration-12` from `95f0571` (the completed /11 tip): code `b655606`, records. [Report](docs/SCIENCE-01-12.md); /11 clarifications [SCIENCE-01-11-clarifications.md](docs/SCIENCE-01-11-clarifications.md); bundle `renders/refinements/SCIENCE-01/12/independent-review.zip`.
- **Question:** can the disk column and support be constrained together?
- **Findings:** The /11 row blending lost or double-counted column (g(0) down to 0.921 at the inner edge, 0.967 in the radial transition); a column-preserving anchored blending (atm12 vblend=2) fixes it, and the error was optically hidden (photosphere heights within 0.007 H, film <= 1e-5 points, stills <= 0.1 code). At fixed support in absolute optical depth, reducing the one-sided column to 0.1 or 0.04 changes the photosphere by -0.02 to -0.20 H and the last-frame E/P by -0.09 to -0.59 points and V/E by +0.09 to +0.30 points. Attaching the same skin support to the column fraction instead drops the photosphere to 1.5 H at C = 0.1, E/P by 9.3 points and raises V/E to +8.98% at the last frame (+2.17% film). Jiang et al. 2019 (free full text) publishes no inner profiles; its Rosseland polar-path depths and ~6 deg photosphere are not comparable observables. RTX last frame, V vs E over 10 codes: 0.15-0.19% (uniform), 0.28-0.29% (skin), 1.49% (column-fraction).
- **Recommended:** E stays a conditional film reference (support acting in optical depth, a stated photosphere height, any column 0.04-1 x: V/E <= 0.26% film, <= 1.11% last); selective V for shelf-like atmospheres (skin, column-fraction, extended tails); support level and distribution unconstrained, so keep the conditional range; stop force-law sweeps. Next I9 question (not started): validity of the prescribed thermal source where E forms (scattering-dominated, non-LTE, colour correction).
- **Regression:** CPU 359 passed, 84 skipped; process-isolated GL 443 passed in 52 files, every file exit 0, no native crashes; conventional one-process GL not run (12.49 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `b655606`.
- **Next action:** independent review. Stop before /13, deployment or production. Push only on request.

**Earlier status · SCIENCE-01/11 delivered (2026-12-21), since reviewed (accepted as a conditional study; clarifications recorded in docs/SCIENCE-01-11-clarifications.md).**
- **Branch:** `science-01-iteration-11` from `b2f5b2e` (the completed /10 tip): code `00fefa4`, records. [Report](docs/SCIENCE-01-11.md); /10 clarifications [SCIENCE-01-10-clarifications.md](docs/SCIENCE-01-10-clarifications.md); bundle `renders/refinements/SCIENCE-01/11/independent-review.zip`.
- **Question:** how much extra support would change the image?
- **Findings:** The old Gaussian's photosphere height (3.53–3.72 H) needs an extra upward force of 72–73% of gravity at τ_es = 1, equivalent to uniform support f ≈ 0.71 of gravity (70% of the weight) or to f_skin ≈ 0.72 above τ ≈ 10 (0.9–1.7% of the weight, interior a 0.6 H slab). E/P follows the photosphere height (last frame +5.04% at f = 0, +17.61% at f = 0.7, +29.69% at f = 0.8; film +1.49 / +4.93 / +7.55%); V/E follows the structure above it: at identical E the last-frame V/E − 1 is +0.34% (uniform), +1.01% (skin), +5.95% (Gaussian tail). Uniform support to f = 0.8 keeps V/E − 1 ≤ 0.17% over the film. The radiation-dominated vertical equations are exponentially ill-conditioned (relaxation replaces shooting); the /10 row interpolation misplaced the thin E surface (fixed by aligned blending, ≤ 0.009 points at zero force). RTX display at the last frame, V vs E over 10 codes: 0.15% (uniform), 0.35% (skin), 1.60% (Gaussian tail); E at f = 0.7 vs f = 0, 1.8%.
- **Recommended:** keep E as the film reference with its height from a stated support assumption; selective V for interior frames when support is concentrated near the photosphere or the tail is extended (the same E height hides V − E changes of +0.28 to +6.88 points of P at the last frame); the support level is not constrained, so carry E/P as a height-parameterised sensitivity. P frozen; no production switch. Next I9 question (not started): the photosphere height and gradient at 8–40 r_g in a magnetically supported scenario-B disk with its column, calibrated against radiation MHD.
- **Regression:** CPU 352 passed, 84 skipped; process-isolated GL 436 passed in 51 files, every file exit 0, no native crashes; conventional one-process GL not run (14.82 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `00fefa4`.
- **Next action:** independent review. Stop before /12, deployment or production. Push only on request.

**Earlier status · SCIENCE-01/10 delivered (2026-12-20), since reviewed (accepted conditional on the grey static model with its prescribed visible source; clarifications recorded in docs/SCIENCE-01-10-clarifications.md).**
- **Branch:** `science-01-iteration-10` from `8eb29f0` (the completed /09 tip): code `08c5f0a`, records. [Report](docs/SCIENCE-01-10.md); /09 corrections [SCIENCE-01-09-corrections.md](docs/SCIENCE-01-09-corrections.md); bundle `renders/refinements/SCIENCE-01/10/independent-review.zip`.
- **Question:** can the disk support the atmosphere we render?
- **Findings:** Under the brief's closure (constant heating per mass, grey Eddington, gas plus radiation) the Gaussian half column of RMS height H lacks 37.03-37.27% of its weight in support at 8-40 r_g (analytic and numerical agree; the disk is radiation dominated and the one-zone H assumes a mean height H). The grey hydrostatic solution with the one-zone column is a near-uniform slab up to about Gamma H with a gas skin of width 0.02-0.03 H: tau_es = 1 at 1.06-1.15 H against 3.53-3.69 H for the Gaussian, RMS height 0.58 H; all 199 rows supported, none inverted; a second method, the isothermal analytic limit and mesh and top-boundary refinement agree to 1e-7. Quadratic heating gives a similar photosphere but an 80-87% inverted (unstable) column; relativistic vertical gravity compresses it to 0.76-1.05 H. In the film transfer (all else as /09) V and E nearly coincide: V/E - 1 +0.027% over the film, +0.093% in the strict interior, +0.109% at the last frame (Gaussian +1.005 / +4.250 / +6.240%), no-hit share of V 0.010%; but E itself falls: E/P - 1 +1.489% over the film, +4.579% interior, +5.040% last (Gaussian +5.179 / +16.454 / +18.625%), outside the /08 family (p = 3 +4.188% film). An RMS-matched Gaussian takes 61% of the last-frame V - E residual and 63% of the E change; the shape takes the rest. Numerical spread <= 0.04 points (E, V changes), +-0.005 points ((V - E)/P); 41 states within 0.004 points. RTX display (sphere over 10 codes): E solved vs E 1.9-3.3% inside the horizon and 2.8% at 14 r_g, V solved vs V 3.2-6.0%, V vs E under the solved structure <= 0.006% (Gaussian 1.24-1.66%). MIXED outer fallback (old Gaussian beyond 150 r_g) restores up to 1.27% of P of V - E at the last frame, depending on the transition width.
- **Recommended:** keep E for film comparisons, with its height from a supported structure (V and E agree to 0.03% over the film once supported); keep full V as the selective interior reference only for atmospheres extended beyond gas and radiation support, reported as a bracket from the solved structure to the Gaussian or p = 1.5 family; revise the tested profile range (parameterise by support or photosphere height, not tail shape at fixed RMS H). Next I9 question (not started): the non-thermal (magnetic or turbulent) vertical support of the 8-40 r_g annuli, which places the photosphere between 1.1 H and about 3.5 H. Production unchanged (thin C200 plane, `65a8995d90f64873`).
- **Regression:** CPU 342 passed, 84 skipped; process-isolated GL 426 passed in 50 files, every file exit 0, no native crashes; conventional one-process GL not run (13.76 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `08c5f0a`.
- **Next action:** independent review. Stop before /11, deployment or production. Push only on request.

**Earlier status · SCIENCE-01/09 delivered (2026-12-20), since reviewed (accepted: smooth boundary changes small against the vertical profile; corrections recorded in docs/SCIENCE-01-09-corrections.md).**
- **Branch:** `science-01-iteration-09` from `cdd021b` (the accepted /08 tip): code `55140dd`, records. [Report](docs/SCIENCE-01-09.md); /08 corrections [SCIENCE-01-08-corrections.md](docs/SCIENCE-01-08-corrections.md); bundle `renders/refinements/SCIENCE-01/09/independent-review.zip`.
- **Question:** which disk boundary actually changes the interior view?
- **Findings:** No disk boundary measurably changes the interior view. C2 tapers of the column at the inner edge (0.05, 0.25, 1 r_g) and the outer rim (1, 5, 20 r_g), alone and together, with H and T held and E recomputed (no face where τ0 ≤ 1), change D = V − E at the interior states by at most 0.03% of P (last-frame baseline 7.40%; profile spread ±4–5 points), additively (interaction ≤ 1e-5 points), for p = 2, 1.5 and 3; the strict-interior film V/E − 1 by ≤ 0.04 points; on the RTX display the signed V − E residual by ≤ 0.042% of the sphere over 10 codes at the last frame (V vs E 1.66%). Numerical spread of those changes 0.01–0.02 points. The no-hit light is emitted at 8–40 r_g (median 15–17 r_g at the last frame, 0.003% below 7 r_g); the /08 'inner edge 54%' was a geometric label. The inner column is self-tapered: 6–7 r_g supplies 3.6% of the last-frame residual. The outer rim matters only at the opening: a taper replaces the black-wall convention by a lit lateral face, V/E − 1 at 300 r_g +0.35% (20 r_g taper) to +35.6% (0.05 r_g), with no convergent zero-width limit; film frame mean +0.03 to +0.27 points, integrated ≤ 0.007, strict interior ≤ 0.006; display ≤ 0.16% of the sphere over 10 codes at the opening. A sharp inner displacement exposes a hot lateral face (D ×76 of P) unless the black-wall rule is mirrored at the inner edge (then +0.37% of P).
- **Recommended:** decision unchanged: the depth-one surface for the film; full distributed transfer as the selective interior reference bracketed over the vertical tail; the hybrid a diagnostic only. Next I9 question (not started): the vertical structure of the upper atmosphere at 8–40 r_g; the outer-rim treatment second, only if the opening frames carry a scientific claim; plunging-region gas untested. Production unchanged (thin C200 plane, `65a8995d90f64873`).
- **Regression:** CPU 331 passed, 84 skipped; process-isolated GL 415 passed in 49 files, every file exit 0, no native crashes; conventional one-process GL not run (13.74 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `55140dd`.
- **Next action:** independent review. Stop before /10, deployment or production. Push only on request.

**Earlier status · SCIENCE-01/08 delivered (2026-12-20), since reviewed (accepted for the tested family and the reference decision; boundary attribution left open; corrections recorded in docs/SCIENCE-01-08-corrections.md).**
- **Branch:** `science-01-iteration-08` from `0b6dade` (the completed /07 tip): code `3b4b6d5`, records. [Report](docs/SCIENCE-01-08.md); bundle `renders/refinements/SCIENCE-01/08/independent-review.zip`.
- **Question:** does the upper atmosphere require a separate interior reference?
- **Findings:** At b = 2.06 the interior excess of distributed emission over the depth-one surface is genuine grazing emission from the upper atmosphere: no missed roots, deep columns or missing depth-one solutions; no-hit rays stay ≥ 3.5 H high at τ_v < 0.5 but are optically thick along the line of sight (89% of their light beyond τ = 1). At the last frame no-hit rays carry 66.6% of the net (3.91% of V), almost all on rays crossing the support's edge cylinders inside the window: the inner ISCO edge 54%, the outer rim 12%. V/E − 1 film / interior frames / last frame: Gaussian +1.005 / +4.25 / +6.24%; p = 3 +0.557 / +2.26 / +3.12%; p = 1.5 +1.592 / +7.01 / +9.96%; matched depth one p = 3 / 1.5 +0.705 / +1.303% film, +4.28 / +8.22% last; proper height and rotation aloft ≤ 0.003 points; ±5% shear −0.11 / +0.09 film, −0.38 / +0.32 last; combinations +0.51 to +1.77% film, +2.97 to +10.55% last (interaction ≤ 0.3 points). Interior frames (7.5% of the film) hold 14–16% of the film's integrated excess; 1 − E/V at the last frame 2.9–9.6%. Numerical spread ≤ 0.04 points. RTX display (5 r_g, horizon, 1.25 r_g, last), V vs E over 10 codes: Gaussian 1.15 / 1.24 / 1.11 / 1.66%, p = 1.5 up to 2.66%, p = 3 down to 0.11%; change of the signed V − E residual (p = 1.5) up to 2.63%. The hybrid (E on E rays, V elsewhere) recovers 66% of the last-frame gap but 2% at 5 r_g and seams at the hit boundary (0.9% of boundary pairs over 10 codes beyond both models).
- **Recommended:** keep the depth-one surface for the film; full distributed transfer as a selective, bracketed interior reference; hybrid a diagnostic only; next consequential I9 issue the inner-edge convention (not started). Production unchanged (thin C200 plane, `65a8995d90f64873`).
- **Regression:** CPU 314 passed, 84 skipped; process-isolated GL 398 passed in 48 files, every file exit 0, no native crashes; conventional one-process GL not run (14.18 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `3b4b6d5`.
- **Next action:** independent review. Stop before /09, deployment or production. Push only on request.

**Earlier status · SCIENCE-01/07 delivered (2026-12-19), since reviewed (accepted within the tested source family; interpretation corrections applied in /08).**
- **Branch:** `science-01-iteration-07` from `d74a7ab` (the completed /06 tip): code `076d463`, records. [Report](docs/SCIENCE-01-07.md); /06 corrections [SCIENCE-01-06-corrections.md](docs/SCIENCE-01-06-corrections.md); bundle `renders/refinements/SCIENCE-01/07/independent-review.zip`.
- **Question:** is keeping a single scattering surface robust when the atmospheric source changes, especially near and inside the horizon?
- **Findings:** Over the film (frame means, 21 states, N 768, ds 0.0125) distributed emission adds +1.005% / +0.991% / +0.941% visible light over the depth-one surface at limb slopes 2.06 / 1.5 / 0; paired shifts −0.014 and −0.064 points, numerical spread ≤ 0.002 points. Per state V/E − 1 at 2.06 → 1.5 → 0: 5 r_g +1.51 / +1.45 / +1.19%, horizon +3.23 / +3.17 / +2.91%, last +6.24 / +6.35 / +6.77% (±0.03). Inside the horizon 61% of |V − E| (last frame) is on grazing rays through the upper atmosphere that never reach τ_v = 1. RTX display, V vs E over 10 codes at 2.06 / 1.5: 1.15 / 1.27% (5 r_g), 1.24 / 1.29% (horizon), 1.66 / 1.72% (last); the paired residual change exceeds 10 codes only on 0.038% of the sphere at the last frame (max 12.3 codes), none forward. The 120-ray discrepancy was angular sampling (effective sample count 2.2 at the last frame). Two-basis reconstruction exact (1.6e-15 vs direct; reference ≤ 2e-4 at slopes 0, 0.8, 1.5, 2.06). Milne (Thomson, computed): the 2.06 law within −1.6…+3.4%; it moves plane and surface light by +0.4…+2.6% and E/P by −0.02 points over the film.
- **Recommended:** keep the depth-one surface for the film; distributed transfer selectively for the final interior; next consequential I9 issue the upper atmosphere's vertical structure and kinematics (not started). Plane, C200 crop and working combination `65a8995d90f64873` unchanged.
- **Regression:** CPU 303 passed, 84 skipped; process-isolated GL 387 passed in 47 files, every file exit 0, no native crashes; conventional one-process GL not run (13.69 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `076d463`.
- **Next action:** independent review. Stop before /08, deployment or production. Push only on request.

**Earlier status · SCIENCE-01/06 delivered (2026-12-19), since reviewed (accepted for the prescribed source; surface the candidate; distributed emission a sensitivity case; corrections made in /07).**
- **Branch:** `science-01-iteration-06` from `ab9d18e`: the /05 review patch (`a355c2d`, checked against an independent RK4; /05 measurements unchanged), the tracer, reference, analysis and tests (`009edcb`), records. [Report](docs/SCIENCE-01-06.md); bundle `renders/refinements/SCIENCE-01/06/independent-review.zip`.
- **Question:** does distributed emission through the stratified atmosphere justify replacing the τ_es = 1 surface in the reference?
- **Findings:** distributed emission adds +1.00% visible light over the surface over the film (+6.29% vs plane, +5.18% surface vs plane), +6.2% at the last frame. RTX display, sphere over 10 codes, distributed vs surface 0.04 / 0.13 / 1.15 / 1.24 / 1.66% at 14 / 8 / 5 r_g / horizon / last; at the last frame nothing forward. The prescribed source's limb slope moves the gain by up to 1.5 points.
- **Validated:** tracer reproduced on Windows (4e-9), independent reference per ray ~1e-5, maps rebuilt bit-identically (≤ 9 surface-edge pixels), RTX output lossless, surface vs plane reproduces the /05 replay within 0.07 points.
- **Recommended:** keep the scattering surface as the reference candidate; distributed emission is a checked upper bound under a prescribed source. Plane, C200 crop and working combination `65a8995d90f64873` unchanged.
- **Regression:** CPU 294 passed, 84 skipped; process-isolated GL 378 passed in 46 files, every file exit 0, no native crashes; conventional one-process GL not run (13.27 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `009edcb`.
- **Next action:** independent review. Stop before /07, deployment or production. Push only on request.

**Earlier status · SCIENCE-01/05 reviewed (2026-12-19), since followed by /06.**
- **Review:** height matters; keep the plane and the crop; working combination unchanged. Next display check: the variable scattering-depth surface against the thermalisation proxy and 4H, sharp edges. Review kept locally in `renders/refinements/SCIENCE-01/05/review-of-05/`.
- **Offered, not done:** a patch (classification at the root, final outward step, delay on fast outward steps, film anchors; one test file) and an RTX replay of four display comparisons from the stored STEADY layers. Its hashes, the layers and 36 display sources all match locally; the patch dry-run applies.
- **Replay done:** RTX replay run 2026-12-19 (RTX 3050, GL_RENDERER checked; driver 576.28): replayed plane within 0.125 codes of the stored frames. Sphere over 10 codes against the plane, sharp edges: 14 r_g 4H 10.87% / scattering depth 9.55% / thermalisation 1.31%; 5 r_g 8.98 / 8.38 / 4.77%; horizon 4.37 / 4.19 / 3.00%; last 3.61 / 3.26 / 2.05%. Scattering depth against 4H: 0.01-0.39%. `replay-20261219-083756.zip` (18 files) kept in `renders/refinements/SCIENCE-01/05/review-of-05/replay/`, for the reviewer.
- **Replay reviewed (2026-12-19):** accepted as a four-state check; scattering depth the candidate for physical study, 4H the comparison; scattering vs 4H differ by more than 10 codes on 0.005–0.39% of the sphere. Suggested next diagnostic: matched sub-pixel coverage, side views at the last frame, luminance before glare. Kept in `renders/refinements/SCIENCE-01/05/review-of-05/rtx-review/`.
- **Next action (then):** wait for the owner's brief; the review patch was later applied in /06 (`a355c2d`).

**Earlier status · SCIENCE-01/05 delivered (2026-12-18), since reviewed.**
- **Branch:** `science-01-iteration-05` from `38810f1`; checkpoint `c7dea5d` (resume), tools `68cc29d`. [Report](docs/SCIENCE-01-05.md); bundle `renders/refinements/SCIENCE-01/05/independent-review.zip`.
- **Controls unchanged:** working combination `65a8995d90f64873`; I8-DEV `4a4cbab99b62a68f`, `pivot` `c8be4a441dda27e5`, compact separate `a9f550a50c76558c`.
- **Findings:** a 4H surface (the model's scattering photosphere) changes 4.6% of the sphere by more than 10 codes over the film, mostly geometry (3.8%). Visible disk light +5.8% over the film, +21.5% at the end. The effect scales with k (1H 0.4%, 7H 8.2%), and k is the dominant uncertainty.
- **Recommended:** keep the plane, disclosed. Next, the emergent surface and angular law of a scattering atmosphere in the reference.
- **Next action:** independent review. Stop before another I9 iteration, a new preset or production. Push only on request.

**Earlier status · SCIENCE-01/04 reviewed (2026-12-18); SCIENCE-01/05 then received.**
- **Start from:** `science-01-iteration-04` at the commit recording this review; new branch `science-01-iteration-05`. Brief in [requirements.md](requirements.md); review kept locally in `renders/refinements/SCIENCE-01/05/review-of-04/`.
- **Decision:** cropped C200 stays, truncation disclosed; working combination `65a8995d90f64873` unchanged; surface and interior open.
- **First, separately:** the /04 corrections (no bisection in height cover, summary estimators, native 3.75 scale and 16-bit crops, interior wording) and a small resume checkpoint (renderer validation on both paths, schema checks, empty outputs, exception-safe encoders).
- **Main experiment:** float64 surface solver and staged transfer (proxy → bolometric → limb → visible band), then paired thin vs raised images through the last stored frame.
- **Next action:** SCIENCE-01/05 when the owner says to start. Push only on request.

**Earlier status · SCIENCE-01/04 delivered (2026-12-18), since reviewed.**
- **Branch:** `science-01-iteration-04` from `0ea47db`. [Report](docs/SCIENCE-01-04.md); bundle `renders/refinements/SCIENCE-01/04/independent-review.zip`.
- **Controls:** working combination I8-DEV + `later` + `fused` + `shared`, `65a8995d90f64873` (`tools/science04_freeze.py`); I8-DEV `4a4cbab99b62a68f`, `pivot` `c8be4a441dda27e5`, compact separate `a9f550a50c76558c` unchanged.
- **Findings:** the 200 r_g truncation hides sky only early (2.0% of the sphere over 10 codes, film-weighted); the D3 crop changes nothing; finite height (1–7 H) moves the visible surface near the hole (steady source +2% to +35% within 30 r_g) while barely changing cover.
- **Recommended:** keep C200 with the crop, disclosed; next, a photometric slab surface in the float64 reference.
- **Next action:** independent review. Stop before another I9 iteration, a new preset or production. Push only on request.

**Earlier status · SCIENCE-01/04 checkpoint 1 (2026-12-18):** resume identity, transactional refinement setup and preflight scope fixed; combined control frozen.

**Earlier status · SCIENCE-01/03 delivered (2026-12-18), since passed review for fresh renders of the tested configuration.**
- **Branch:** `science-01-iteration-03` from `d145a22`. [Report](docs/SCIENCE-01-03.md); bundle `renders/refinements/SCIENCE-01/03/independent-review.zip`.
- **Controls:** `I8-DEV` `4a4cbab99b62a68f`; `pivot` `c8be4a441dda27e5`; the I9 benchmark `later` `a9f550a50c76558c`; `tools/science01_freeze.py`, `science02_freeze.py` and `science03_freeze.py verify` exact.
- **New, opt-in:** `boundary_schedule = "fused"` and `boundary_buffers = "shared"`: the same pixels as `later`, 27.7 h less rendering, 804 MiB less on the card.
- **Next action:** independent review. Then, if authorised, thickness and occultation with a fair C200/O563 comparison. Stop before another I9 iteration, a new preset or production. Push only on request.

**Earlier status · SCIENCE-01/02 delivered (2026-12-17), since accepted; `later` is the opt-in I9 benchmark.**
- **Branch:** `science-01-iteration-02` from `1912740`. [Report](docs/SCIENCE-01-02.md); bundle `renders/refinements/SCIENCE-01/02/independent-review.zip`.
- **Controls:** `I8-DEV` `4a4cbab99b62a68f`; frozen `pivot` `c8be4a441dda27e5`; `tools/science01_freeze.py` and `tools/science02_freeze.py verify` exact.
- **New, opt-in:** `disk_delay = "later"`, a separate emission time for the inner disk's later images. Recommended as the working benchmark; `pivot` is the fallback if 13 h of rendering matter more.
- **Next action:** independent review. Stop before another I9 iteration, a new preset or production. Push only on request.

**Earlier status · SCIENCE-01/01 delivered (2026-12-17), since accepted with analysis corrections.**
- **Branch:** `science-01-iteration-01` from `5204ca7`. [Report](docs/SCIENCE-01-01.md); bundle `renders/refinements/SCIENCE-01/01/independent-review.zip`.
- **Control:** `I8-DEV`, digest `4a4cbab99b62a68f`; `tools/science01_freeze.py verify` exact.
- **New, opt-in:** `disk_delay = "pivot"` (emission times). Not in any preset.
- **Recommended next:** SCIENCE-01/02, a second inner slice for later images, within 366 MiB of spare video memory.
- **Next action:** independent review. Stop before another I9 iteration, a new preset or production. Push only on request.

**Earlier status · JOURNEY-01/04 delivered (2026-12-16), since accepted; I8 closed on 2026-12-17.**
- **Branch:** `journey-01-iteration-04` from `0b2c368`. [Report](docs/JOURNEY-01-04.md); bundle `renders/refinements/JOURNEY-01/04/independent-review.zip`.
- **Configuration:** opt-in preset `I8-DEV`. Older presets and digests unchanged; `tools/journey04_freeze.py verify` exact.
- **Study rule:** obtain every film frame through `tools/journey04_state.py`, never from a separate fall.
- **Next action:** independent review. Stop before closing I8 or starting I9. Push only on request.
- **Resources:** full GPU suite needs commit headroom: the encoder guard stops at 90% of the limit (close Chrome first).

**Earlier status · JOURNEY-01/03 delivered (2026-12-16), since accepted for development findings. I8 open.**
- **Branch:** `journey-01-iteration-03` from `e6878fd`. [Report](docs/JOURNEY-01-03.md); bundle `renders/refinements/JOURNEY-01/03/independent-review.zip`.
- **Controls:** presets and digests unchanged; `tools/journey03_freeze.py verify` exact.
- **Working configuration, not selected:** `WORKING` in `tools/journey03_layers.py` (C200, sky × 0.5 with `exposure_path`, schedule B-7.5min, 300 r_g, stable orientation, end at 0.75 r_g).
- **Open for review:** D3 at 4096² against the rows of dots (recommended); that configuration; closing I8 after it.
- **Next action:** independent review. Stop before selecting the I8 configuration, closing I8 or starting I9. Push only on request.
- **Resources:** C: about 109 GB free. C200 at 8K peaks at 3,738 of 4,096 MiB VRAM. Scene-linear layers take about 3.4 GB in `renders/refinements/JOURNEY-01/03/layers/`.

**Earlier status · JOURNEY-01/02 delivered (2026-12-15), since accepted. I8 open.**
- **Branch:** `journey-01-iteration-02` from `381c03d`. [Report](docs/JOURNEY-01-02.md); bundle `renders/refinements/JOURNEY-01/02/independent-review.zip`.
- **Controls:** presets and digests unchanged; `tools/journey02_freeze.py verify` exact (I7-DEV, I6-REF, and the 18 / 200 / 400 r_g JOURNEY-01/01 controls).
- **Working candidate, not selected:** C200 (`tools/journey02_layers.py` CANDIDATES), sky × 0.25 with `journey.authored_exposure`, Keplerian clock, 300 r_g, 7.5 minutes.
- **Open for review:** that candidate; 200 against 400 r_g; the dark rear hemisphere and ending (last 24 s dark in a 100° forward view); retarded time (I9); D2/D3 softness.
- **Next action:** independent review. Stop before finalizing the extended disk or starting JOURNEY-01/03. Push only on request.
- **Resources:** C: about 117 GB free. C200 at 8K peaks at 3,763 of 4,096 MiB VRAM. Scene-linear layers take 4.9 GB in `renders/refinements/JOURNEY-01/02/layers/`.

**Earlier status · JOURNEY-01/01 delivered (2026-12-15), since accepted. I8 open (I7 complete).**
- **Branch:** `journey-01-iteration-01` from `114118c`. [Report](docs/JOURNEY-01-01.md); bundle `renders/refinements/JOURNEY-01/01/independent-review.zip`.
- **Controls:** `I7-DEV` (`b07f80e5d2531d55`), `I6-REF`, the compact 6–18 r_g disk, trajectory and schedule frozen (`tools/journey01_freeze.py verify`: exact).
- **Candidate (opt-in):** `disk_extent` (nested outer material domains), `disk_outer_edge`, `disk_domain_size`, `material_clock_scale`; defaults leave every digest unchanged.
- **Open for review:** the disk extent (200 r_g proposed); the beaded join defect; sky gain and exposure for an extended disk; journey start (300–600 r_g proposed); material clock (5.14× Keplerian); cooler spectral nodes if 400 r_g; source retention for dirty-tree production.
- **Next action:** independent review. Stop before selecting the definitive disk, starting JOURNEY-01/02 or closing I8. Push only on request.
- **Resources:** C: about 124 GB free (cleanup standby list unused: delete only below 40 GiB). 8K I7-DEV with the extended disk peaks at 3,460 of 4,096 MiB VRAM.

**Earlier status · TEMPORAL-01/03 delivered (2026-12-14), since accepted (2026-12-15). I7 complete.**
- **Branch:** `temporal-01-iteration-03` from `90954ad`. [Report](docs/TEMPORAL-01-03.md); bundle `renders/refinements/TEMPORAL-01/03/independent-review.zip`.
- **Preset:** `I7-DEV` = the accepted TEMPORAL-01/02 configuration (`b07f80e5d2531d55`; `9b36b2ea94a628da` as I6-REF). `I6-REF` and the interactive default unchanged.
- **Resolved:** the GL full-suite crash (leaked pyglet windows; pyglet deleted GL names in another context). Conventional full GL 255 passed.
- **Open for review:** CRF 10 as delivery candidate; keyframe pulse (characterised, not removed; headset visibility I11); content-check cost (22–24 h for the film); storage for 525 GB of masters; ring line 32 vs 64 after I10.
- **Next action:** independent review. Stop before closing I7 or starting I8. Push only on request.
- **Resources:** C: about 134 GB free. 8K x265 needs 12.2 GiB committed with `frame-threads=1:pools=8` (14.2 with defaults): close Chrome and other memory-heavy applications before encoding (baseline 15.4 GiB with them, 11.0 without). Never run 8K decodes, encodes, analyses or GL suites beside each other. Standby deletion list `renders/cleanup-plan.json` (~41 GiB of old intermediates), used only if free space falls below 40 GiB.

**Earlier status · TEMPORAL-01/02 delivered (2026-12-13/14), since accepted (2026-12-14). I7 open.**
- **Branch:** `temporal-01-iteration-02` from `1d6b626`. [Report](docs/TEMPORAL-01-02.md); bundle `renders/refinements/TEMPORAL-01/02/independent-review.zip`.
- **Preferred configuration (opt-in, not a preset):** `I6-REF` + `field_reuse=exact boundary_total=32` (digest `9b36b2ea94a628da`); quality option `boundary_total=64`. `I6-REF` (`f1c79254b16d4052`) and the interactive default unchanged; all freezes exact.
- **Open:** GL full-suite crash in `test_sky01` (layout-sensitive, diagnosed not resolved); keyframe pulse; 600-frame encode memory; ring-line 32 vs 64; band width near the hole; spatial resolution of the boundary far out.
- **Next action:** independent review. Stop before closing I7 or TEMPORAL-01/03. Push only on request.
- **Resources:** C: about 168 GB free. x265 8K standard commits 14.2 GiB at 180 frames. Run every 8K analysis, encode or GL suite alone. The laptop sleeps if idle: keep it awake for long queues.

**Earlier status · TEMPORAL-01/02 in progress (2026-12-12).** TEMPORAL-01/01 accepted; the production schedule frozen as a control.

**Earlier status · TEMPORAL-01/01 delivered (2026-12-12), since accepted.**
- **Branch:** `temporal-01-iteration-01` from `1614f2b`. [Report](docs/TEMPORAL-01-01.md); bundle `renders/refinements/TEMPORAL-01/01/independent-review.zip`.
- **Review outcome before it:** CINEMA-01/03 accepted; I6 complete. `I6-REF` (digest `f1c79254b16d4052`) unchanged; the frozen I6 temporal baseline replays exactly.
- **Next action:** independent review. Stop before TEMPORAL-01/02 or closing I7. Push only on request.
- **Resources:** after the owner's restart C: has about 208 GB free and the page file is back to 11.3 GB. Never run 8K decodes, analyses or encodes beside each other (16 GB). The 8K masters were regenerated (identical results). `hevc-light10` peaks at 9.6 GiB committed on real 8K frames and grew the page file to within 2.5 GB of a full disk; never run an 8K analysis, decode or GL suite beside another memory-heavy job (16 GB).

**Earlier status · CINEMA-01/03 delivered (2026-12-11), since accepted.**
- **Branch:** `cinema-01-iteration-03` from `f9d46e0`. [Report](docs/CINEMA-01-03.md); [playback guide](docs/PLAYBACK-TEST.md); bundle `renders/refinements/CINEMA-01/03/independent-review.zip`.
- **Reference preset:** `I6-REF`. All earlier presets and the interactive default are unchanged.
- **Wanted from the owner, not blocking:** the headset test; later an unlisted YouTube upload.
- **Next action:** independent review. Stop before I7. Push only on request.
- **Resources:** 8K 10-bit encoding can fill memory and disk (page file). Use `hevc-light10`; one encoder at a time; check free space.

**Earlier status · CINEMA-01/02 delivered (2026-12-11), since accepted.** [Report](docs/CINEMA-01-02.md); branch `cinema-01-iteration-02` from `32ca9a7`.

**Earlier status · CINEMA-01/01 delivered (2026-12-11), since accepted.** [Report](docs/CINEMA-01-01.md); branch `cinema-01-iteration-01` from `adaa967`.

**Earlier status · LIGHT-01/03 delivered (2026-12-11), since accepted.** [Report](docs/LIGHT-01-03.md); branch `light-01-iteration-03` from `b2763f7`.

**Earlier status · LIGHT-01/02 delivered (2026-12-11), since accepted.** [Report](docs/LIGHT-01-02.md); branch `light-01-iteration-02` from `d1006fc`.

**Earlier status · LIGHT-01/01 delivered (2026-12-10), since accepted.** [Report](docs/LIGHT-01-01.md); branch `light-01-iteration-01` from `a358706`.

**Earlier status · SKY-01/03 delivered (2026-12-10), since accepted.** [Report](docs/SKY-01-03.md); bundle `renders/refinements/SKY-01/03/independent-review.zip`; branch `sky-01-iteration-03` from `b620635`.

**Earlier status · SKY-01/02 delivered (2026-12-10), since accepted.**
- **Context:** SKY-01/01 is accepted as the developmental background. I4 stays open.
- **Branch:** `sky-01-iteration-02` from `6dafdee`. Brief in requirements.md.
- **Done (commits to `d46938c`, plus uncommitted tools):** control frozen and reproduced; accounting v2 (threshold-invariant); structured galaxies; hybrid bright stars; parent PSF (orientation fix); sky-only gain preset `sky02g`; independent validation; galaxy along the trajectory.
- **Galaxy placement finding:** the north 18° placement sat at b = 7°, behind A_V 1.2 on a sky 8× brighter than the median; moved to a 35° offset (b = 24°, local contrast 17 against 3.9), visible along the whole trajectory and recognisable at normal presentation. A pitch-sign error in the galaxy-path view directions was fixed (views only).
- **Delivered:** [Report](docs/SKY-01-02.md); bundle `renders/refinements/SKY-01/02/independent-review.zip`.
- **Next action:** independent review. Open decision: the hybrid's 2.4–4.2× strong-field frame cost. Stop before closing I4 or starting I5. Push only on request.

**Earlier status · SKY-01/01 delivered (2026-12-10), since accepted.**
- **Branch:** `sky-01-iteration-01` from `d0bc072`. [Report](docs/SKY-01-01.md)
- **Bundle:** `renders/refinements/SKY-01/01/independent-review.zip`.
- **S0 audited:** lattice bullseyes at the six axes, a 7-magnitude brightness range, near-field dust.
- **SKY-01:** a population model of a fictional disk galaxy seen from inside its disk (`sky_model=sky01`).
  - Counts match the anchors: 5,202 at V < 6 and 404,000 at V < 10.
  - Colours, plane concentration and dust lanes.
  - Unresolved light from the same model.
  - A neighbour galaxy.
- **Measured:**
  - flux conserved to 0.03%;
  - lensed magnification within 0.15% of the closed form;
  - compositing invisible (≤ 2.3 codes);
  - no added frame cost; 121 MB of textures.
- **Regression:** all checks pass; CPU 124 passed, GL 157 passed.
- **I10 failing case** preserved in `tools/data/i10_cross5/`.
- **Next:** review. Stop before I5 or Phase 6. Push only on request.

**Earlier status · RING-01/03 delivered (2026-12-10), since accepted.**
- **Branch:** `ring-01-iteration-03` from `6987a6b`. [Report](docs/RING-01-03.md)
- **Bundle:** `renders/refinements/RING-01/03/independent-review.zip`.
- **Orbit table:** float64, crossings within 0.11 texel, H3.
- **Recommended:**
  - final quality: `line-emission-xgt-qq-exact`;
  - development: `line-emission-xgt-exact`;
  - controls: `xg` and `xg-fine`.
- **Evidence:**
  - harness ≤ 2 codes and p99 ≤ 1;
  - 8K band 2.2–5 codes;
  - crossings 3 and 4 meet the flux and pixel targets at 8K;
  - temporal error ≤ 1.5 codes;
  - regression all pass;
  - CPU tests 116 passed, GL 146 passed.
- **Open:**
  - crossing 5+ at 8K: slow convergence and a +20% excess of a 0.009% component at the film end, cause not established;
  - the 60 r_g tangential deficit;
  - the curvature channel at crossings 1, 6 and 7;
  - ordinary-sampler edge pixels.
- **Next action:** independent review. Stop before I4 or Phase 6. Push only on request.

**Earlier status · RING-01/02 delivered (2026-12-09), since accepted.**
- **Branch:** `ring-01-iteration-02` from `7dcd236`. [Report](docs/RING-01-02.md)
- **Reference:** float64 boundary-aware references (≤ 0.4% per pixel), confirmed by an independent adaptive integration (2e-5 on the uniform disk).
- **Detection failure:** production misses third-order lines because its flags are radiance-based. Geometric detection (reach table) fixes it.
- **Graded mode:** experimental `line-emission-xg-exact` (32 × 2 per S1 sample in the band) and `-xg-fine-exact` (64 × 4).
  - **8K accuracy:** the worst disk-light error in critical-curve crops falls from 126–226 to 8–25 codes.
  - **Cost:** 2.2–3.5× final-exact's frame time.
  - **Flicker:** most critical-curve flicker removed.
- **Floor:** float32 RK4 geodesics, at crossing 4 (2.5–10 texels outside the horizon, 80–190 inside) and crossing 5+. Smaller steps and compensated summation do not help.
- **Recommended:** adopt `xg` as final-quality; build a per-frame float64 orbit table for crossings ≥ 4 and the interior; bounded scheduling of the graded band (I10).
- **Checks:** production and the previous reference stay pixel-identical. The exact-edge configs pass replay, seam, poles and finite checks. Tests: CPU 109 passed (30 skipped), GL 139 passed.
- **Next action:** send `renders/refinements/RING-01/02/independent-review.zip` for review. Stop before I4 or Phase 6.
- **Remote:** `origin` (public GitHub). Push only when the owner asks.

**Earlier status · RING-01/02 opened (2026-12-09).** RING-01/01 accepted as an audit; exact-edge configurations preferred.

**Earlier status · RING-01/01 delivered (2026-12-09), since accepted as an audit.**
- **Branch:** `ring-01-iteration-01` from `0fac5dd`.
- **Findings:**
  - there is no artificial ring;
  - outside in: the direct image, the resolved second-order image, a sub-pixel third-order line, hair-thin orders 4+, and the compressed lensed sky;
  - bloom sets the apparent ring width near the horizon;
  - shadow geometry is exact for every ray tested;
  - e^-pi image scaling is verified for the falling observer;
  - the third-order error is under-resolved integration of extremely nonlinear footprints. It converges with dense lens-aware sampling; the 1 r_g non-monotonic step is pre-asymptotic.
- **Recommendations (new):**
  - promote the point-strip configurations;
  - adopt exact inner-edge coverage;
  - κ-adaptive subdivision for orders 3+ in I10;
  - bloom to I6, spectra to I5.
- **Next action:** send `renders/refinements/RING-01/01/independent-review.zip` for review. Stop before I4 or Phase 6. Disk space on C: is about 6 GB. [Report](docs/RING-01-01.md)
- **Remote:** `origin` = https://github.com/tarun0409/black-hole-vr.git (public). It holds all 17 branches and the tag `phase5-baseline`, pushed at the owner's request on 2026-12-09. `main` there is still DISK-01/04 (`ea2fac5`), the GitHub default branch. `renders/` and the review ZIPs stay local. Push only when the owner asks.

**Earlier status · RING-01/01 opened (2026-12-09).** I2 accepted. Configurations: previous (`point`, disk off), economical (`point-strip` + `line-emission`), final (`point-strip` + `line-emission-x`).

**Earlier status · LENS-01/03 delivered (2026-12-09), since accepted.**
- **Branch:** `lens-01-iteration-03` from `f842962`.
- **Recommended for review (new, not decided):** D09-S1-R3 + `lens_footprint="point"` + `lens_disk="line-emission-x"`. One-pass alternative: `line-emission`. Star fix: `point-strip`. All off by default; mode off and lens-point are pixel-identical to their archives.
- **Results:**
  - analytic disk Jacobian within 3e-5 to 1e-3 of float64 quadrature;
  - second-order disk errors 74–640% → 2–49% p95, third order 480–3900% → 28–320%;
  - 8K curve and disk windows 1–10 codes p99, against 5–13 for lens-point;
  - disk flicker p99.9 26–82 → 3.6–36 codes;
  - capture artefact fixed;
  - point-star remainder bias found and fixed in `point-strip`;
  - seeds 0–63 calibrated.
- **Cost:** line-emission +1–6% per 8K pass; two-pass 1.9–5.3× lens-point (divergence; supersampled second pass proposed for I10).
- **Stability:** three driver resets during long single-process 8K runs (VRAM near 4 GB); mitigated by per-band waits, the flags fix and one process per render. Disk space is also low: 7 GB free on C:, and the page file grows to 9 GB under 8K runs.
- **Next action:** send `renders/refinements/LENS-01/03/independent-review.zip` for review. The report recommends final I2 acceptance.
- **Constraints:** do not promote the modes, start I3 or resume Phase 6 without approval. [Report](docs/LENS-01-03.md)

**Earlier status · LENS-01/02 delivered (2026-12-08), since accepted.**
- **Branch:** `lens-01-iteration-02`.
- **Candidate:** experimental `lens_footprint=point` on D09-S1-R3; off by default, and production is unchanged with it off.
- **Results:**
  - the diffuse sky next to the shadow is integrated correctly (critical rows p95 at most 0.4%, against 17–70% for production);
  - point stars keep their size and carry magnified flux, with under 1% phase spread at caustics;
  - 8K critical-curve sampling error is 2–5x lower;
  - flicker is 1.5–3.7x lower in every statistic;
  - cost is 1.6–2.2x per 8K pass.
- **Next action:** send `renders/refinements/LENS-01/02/independent-review.zip` for review.
- **Proposed next:** LENS-01/03, the lens-aware disk footprint.
- **Constraints:** do not promote the mode, start I3 or resume Phase 6 without approval. [Report](docs/LENS-01-02.md)

**Earlier status · LENS-01/02 in progress (2026-12-08).**
- **Review decision:** independent review accepted LENS-01/01.
- **Solver:** retain the production RK4 solver unchanged: 0.025 rad maximum step, the adaptive step restriction, a 1,152-step budget, the PG observer frame, disk crossings and classifications. The centred-variable solver is rejected, and no further general solver redesign is planned.
- **Current work:** lens-aware pixel footprints and finite-beam sampling, on branch `lens-01-iteration-02` from `263d7e2`. The brief is in requirements.md. Experimental modes stay non-default.
- **Constraints:** stop for review before promoting the new sampling mode, I3 or Phase 6.

**Previous status · LENS-01/01 delivered (2026-12-08), since accepted.**
- **Branch:** `lens-01-iteration-01`, from `9d819d2`. No production code changed.
- **Finding:** the accepted RK4 geodesic solver meets the proposed accuracy requirements everywhere except a band about 10⁻³ rad wide (one 8K pixel) along the critical curve. There, pixel-footprint sampling dominates geodesic error.
- **Recommendation:** accept the solver. The next focused experiment is a lensed pixel footprint (LENS-01/02).
- **Next action:** send `renders/refinements/LENS-01/01/independent-review.zip` to the reviewer and wait.
- **Constraints:** do not start LENS-01/02, I3 or Phase 6, or change the interactive default, without approval.

[Report](docs/LENS-01-01.md)

Before LENS-01, the owner accepted DISK-01/10 and closed I1. Use explicit offline preset `D09-S1-R3` for production comparisons. The following iteration 10 dispatch records the state before that decision.
- **Delivered:** the offline production renderer (`cosmic_engine/offline.py`) with D09 as a preset; the production shutter; S1 spatial supersampling; R3 adaptive field reuse; production-path segments at 1080p and 8K; tagged 360° reels; performance, reproducibility and regression evidence.
- **Recommendation:** final I1 acceptance of D09 in its production form, preset `D09-S1-R3`. VR release sign-off should wait for a person to view the reels in a headset.
- **Next action:** send the reviewer `renders/refinements/DISK-01/10/independent-review.zip` (and `headset-8k.zip` for the 8K reels), then wait for the decision. Do not make D09 the production default, start I2 or resume Phase 6 without approval.

[Iteration 10 report](docs/DISK-01-10.md) · [Iteration 09 report](docs/DISK-01-09.md)

The interactive default remains legacy. Final headset release validation is pending.

**Iteration 10 checkpoints (2026-12-08):**
- **Production renderer.** `cosmic_engine/offline.py` adds presets D09, D09-S1 and D09-S3, the production shutter and schedule, sub-pixel supersampling, field reuse modes, shot-bounded exposures and resumable frames. A D09 frame matches the iteration 09 review shutter pixel for pixel. Legacy stays pixel-identical. NVENC is unusable with this FFmpeg build (needs driver 610 or later; installed 576.28); libx265 and libx264 encode 7680×3840.
- **Spatial convergence** against an 8×8 reference (`renders/refinements/DISK-01/10/spatial/`). At 8K equirectangular, S0 shows p99 5.3–11.4 codes and loses 0.9% radiance in the distant view; S1 (2×2) shows p99 1.0–4.1 with radiance within 0.2%; 4×4 shows p99 0.2–1.1. The seam is clean. S3 (anisotropic) barely helps, because errors sit on stars, thin lensed arcs and edges, so it is rejected. Adaptive S4 is not justified. S1 adopted.
- **Field reuse** (`renders/refinements/DISK-01/10/reuse/`). Per sample, the intermittent channel's worst texel deviates from exact regeneration by 9.5–164 times its annulus mean under R1 (one midpoint field) and 1.4–103 times under R2 (endpoint interpolation), at seeds 42/137/917 on both clocks. R2 cannot follow renewal, which is not linear in time. In final 4K frames R2 is no better than R1, so R2 is rejected. R3 (adaptive) regenerates ceil(d / 1 texel) fields per exposure, where d is the inner disk edge's predicted displacement. On the film clock it uses 1–3 fields; its worst pixel errs by 3 codes at 14 r_g (R1: 7.6), 2 codes near 80 s (R1: 6.4) and 9.1 codes at one close-disk pixel (≤ 0.01% of pixels above 2 codes, p99 0.72). On the diagnostic clock it falls back to exact. 4K frame time drops from 0.65–0.69 s to 0.25–0.55 s (photon sphere, 16 samples: 2.53 → 0.45 s). R3 is adopted in preset `D09-S1-R3`; exact regeneration stays the reference mode.
- **Segments and checks** (`renders/refinements/DISK-01/10/segments/`, `checks/`). Film-clock production segments rendered, D09 (S0, exact) against `D09-S1-R3`: nine 1080p perspective passages (2 s; the schedule ramp 4 s) and six 8K equirectangular passages (2 s), streamed to a tagged 8K HEVC master and a 4K H.264 preview with no intermediate images (`offline.py --encode`). At 8K, `D09-S1-R3` takes 1.5 s per frame with 4 samples and 3.9–4.2 s with 16, including both encoders; board memory peaked at 1287 MiB. The production renderer reproduces the accepted iteration 09 stills pixel for pixel. Replays, single frames and resumed segments are identical, and legacy is pixel-identical at nine presets. With OpenGL, 86 tests pass. Host constraint: the 8K encoders need about 2.5 GB of RAM; with other applications open, the pagefile grew and free disk space fell to 4.2 GB.

**Previous status (iteration 09).** Iteration 09 was completed on branch `disk-01-iteration-09` and accepted on 2026-12-08. Its D09 configuration is recorded in the iteration 09 results entry at the end of this file.

**Iteration 09 task checkpoints, earlier in the day:**

Session resumed 2026-12-08 on branch `disk-01-iteration-09` (checkpoint 6dcb706 holds the earlier 09 work). Spherical direction study completed, one view per process (host memory had stopped the earlier run). At native 8K equirectangular resolution, 2048² and 4096² fields differ by at most 0.93 codes mean and 8 codes p99 on disk probes, so 4096² is sufficient. Perspective and panorama rays agree except in the strongly lensed photon-sphere centre (4.5 codes mean). Several probes fell on sky. The film is below 5 r_g from 218 s to 300 s (4950 frames at 60 FPS); proposed shutter schedule: 4 samples above 5 r_g, 16 below, ramped. [Direction records](renders/refinements/DISK-01/09/spatial/direction.json)

Flux and shutter checkpoints completed. A fixed annular correction trained on two seeds worsened the third seed in two of three folds. Retain static calibration. Four midpoint samples at 60 FPS/180° work well near 14 r_g on the film clock. At 3.1 r_g four leave visible integration risk, with p99 error up to 17.1% of mean crop radiance in a sampled frame. Inspect 16-sample strong-field motion before production acceptance. [Task report](docs/DISK-01-09.md)

Palette task completed on the matched 4096² field. P35 (35% ember tint before luminance matching) keeps golden cores and a warm body at f=0.30. P45 and especially P5 make the dark side more copper-coloured. Carry P35 into motion review. [Native comparison](renders/refinements/DISK-01/09/warm-cut-14rg-native.jpg)

Iteration 09 intermittent-share sweep captured. At the actual 14 r_g pose, f=0 washes out the thin cores, f=0.20 reveals the strongest filaments, and f=0.30 preserves multiple scales with a gentler transition than f=0.40. Carry 0.30 to independent palette and shutter comparisons. [Matched crops](renders/refinements/DISK-01/09/shares.jpg)

Iteration 09 coverage checkpoint. Compared narrow, ±5 rows/±9 cells and ±10/±15 at 2048², across O-fast, O-B and both O-BE channels, seeds 42/137/917 and seven times. Worst split-channel error fell from 0.437 to 0.000049. Material experiments use ±5/±9 explicitly. [Evidence](renders/refinements/DISK-01/09/coverage/)

**Iteration 09 supersedes the checkpoints below.** Independent review accepted iteration 08. O-fast is the preferred O evaluator, O-B the developmental morphology, and BE40-T4 the experimental radiative reference. E is an artistic split. P5 remains an alternative grading. Wider search is authorized for validation. Production acceptance awaits independent review. [Iteration 09 working report](docs/DISK-01-09.md)

**The accepted reference is the Phase 5 perspective renderer with the original thin, golden-white disk.** The owner approved the cinematic visuals and revised radio voice. Independent review rejected DISK-01 iteration 01 and accepted the diagnostic work from iteration 02. All experimental disk variants remain opt-in. The production default is `--disk-preset legacy --disk-experiment off`.

**Previous status (iteration 08).** DISK-01 iteration 08 was completed on branch `disk-01-iteration-08` and accepted on 2026-12-08.
- **Track A.** `--disk-flow O-fast` is candidate O bit for bit, 8.3–9.1 times faster: 117 ms at 4096², 31 ms at 2048².
- **Track B.** `--disk-flow O-B` gives more local diversity: coherence 0.80 to 0.71, with detail kept.
- **Track C.** The energy-conserving split `--disk-flow O-BE --disk-flow-mapping E` is explicitly artistic, since sharp emission ribbons are not established physics for this disk. With T ∝ F^1/4 and the ember palette, the close-up reads incandescent.
- **Combined candidate:** BE40-T4, with BE40-T4-P5 as the grading option.
- **Next action:** wait for the review decision. Send the reviewer `renders/refinements/DISK-01/08/independent-review.zip`.

[Iteration 08 report](docs/DISK-01-08.md)

Production remains the legacy disk. No replacement, I2 or Phase 6 without approval.

**Previous status (iteration 07).** Iteration 07 completed on branch `disk-01-iteration-07` and was accepted on 2026-12-08.
- **Candidate O** (`--disk-flow O --disk-flow-size 4096` with the V7 display flags) keeps F2's large scales and adds nested, sheared, finite-length filaments with parent coupling, cavities and weak disruption, giving 2.6–2.9 times V7's finest displayed detail in native 4K close-ups at unchanged brightness.
- **Cost.** 1.04 s per frame at 4096².

[Iteration 07 report](docs/DISK-01-07.md)

Production remains the legacy disk. No replacement, I2 or Phase 6 without approval.

**Previous status (iteration 06).** DISK-01 iteration 06 was completed on branch `disk-01-iteration-06`.
- **Findings.** F2 is validated over five minutes. The foam came from the legacy palette's temperature-to-hue response and the Phase 5 shoulder, not from F2.
- **Candidate, V7:** F2 · Cr · amber palette · wide-shoulder curve (T2) · −0.5 EV. It keeps V6's scene brightness with 3.5 times its highlight detail.
- [Iteration 06 report](docs/DISK-01-06.md)

**Previous status (iteration 05).** DISK-01 iteration 05 is complete and awaits independent review. F is integrated into the relativistic renderer as a non-default disk field. Its structure survives every stage except the cinematic tone curve.
- **Recommended candidate, V5:** F with mapping Cr (log-normal density sets dissipation and, weakly, effective temperature) at −1 EV display exposure. It shows clearly more, and irregular, structure than the legacy disk.
- **Next direction, F2:** a multi-scale experiment that is the most plasma-like field so far but still needs five-minute validation.
- **Legacy at cut times:** the legacy disk degrades into concentric rings at the film's real disk times.
- **Next action:** wait for the review decision on V5, the −1 EV display change and F2. Motion acceptance is pending the MP4 review.

Production remains the legacy disk. No replacement, I2 or Phase 6 without approval. Git now works in this folder: work is on `disk-01-iteration-05`, and `main` = iteration 04. [Iteration 05 report](docs/DISK-01-05.md)

**Previous status.** DISK-01 iteration 04 is complete and awaits independent review. The RTX study ran 23 five-minute captures over eleven cases, three seeds and 2K/4K, with a precision ablation. It recommends **F**, finite-lived structure with a 0.64-local-period lifetime, as a standalone intrinsic field. F stays statistically stationary for five minutes with Keplerian pattern motion and no winding. Its review points are crossing-streak ghosts during renewal and a modest band-locked sharpness modulation. B's winding into aliasing grooves is confirmed. Grid-advected G and source-driven H are rejected. Production remains the legacy disk. Next concrete action: wait for the independent review decision on F. Do not integrate F, resume I2 or start Phase 6 without explicit authorization. This Claude Code environment can render on the RTX 3050 directly. [Iteration 04 completion report](docs/DISK-01-04.md)

## What we are building

Cosmic Engine is a reusable, deterministic, GPU-driven engine for immersive astronomical videos on YouTube VR. In the first experience, *Falling Into a Black Hole*, the viewer discovers the object from interstellar space, sees its disk and increasingly strong lensing during approach, crosses the horizon and can look back at the exterior sky from inside. The desired feeling is isolation, beauty and dread. The disk should read as luminous flowing plasma, the starfield should be subtle, and camera movement should be comfortable in VR.

The owner is an experienced software engineer learning graphics. Explain unfamiliar rendering concepts as they arise. Generate primary visuals procedurally in code. Generative images, generated video and manually authored 3D assets are outside this production approach. Keep the camera, rendering, physics and environment reusable for interstellar travel, Saturn's rings, Jupiter, nebulae, supernovae and relativistic travel. Build independently testable milestones. Add infrastructure when concrete needs or measured costs justify it. [Vision](docs/PROJECT_VISION.md) · [Engineering decisions](docs/DECISIONS.md)

The chosen cut is **5 minutes**, with 4 minutes approaching and 1 minute inside. The first delivery target is monoscopic 360° equirectangular video. The 4K minimum target, 8K preference, initial 30 FPS and preferred 60 FPS depend on local benchmarks. Stereoscopy is a later consideration. At 30 FPS the cut requires 9,000 frames. The handover's 18,000-frame, 400-ms/frame example described a hypothetical ten-minute render in two hours. End-to-end production throughput is still open. [Roadmap](docs/ROADMAP.md) · [Benchmarks](docs/BENCHMARKS.md)

## Decisions and progress in order

### Foundation and Phase 0 · GPU pipeline proved

- Considered Blender, Unity, Unreal and a custom renderer. Mathematical scenes and constrained laptop resources favored a shader-first Python application with ModernGL, GLSL 3.30 and moderngl-window/Pyglet. Revisit the choice if benchmarks justify it. Keep Python logic separate from shader code. NumPy is available through the stack. Explicit SciPy integration and YAML configuration were deferred, and the review harness later adopted TOML. FFmpeg was absent from PATH at setup and installation was deferred to production. No CUDA toolkit or full game engine is required.
- Local setup was Windows 11 on an ASUS Vivobook K3605VC with i5-13500H, 16 GB RAM and a 4 GB RTX 3050 Laptop GPU. Handover power limit was 55 W, while one idle device snapshot reported a 47 W cap. Record actual operating conditions for sustained comparisons. Python 3.12.1, Git 2.52.0.windows.1, Node 24.16.0, npm 11.13.0, NVIDIA driver 576.28 and reported CUDA compatibility 12.9 were verified at setup. Node is incidental to this Python renderer.
- Initialized Git and a local virtual environment. A full-screen triangle and an animated fragment shader proved the pipeline. Window dimensions are configurable. The title shows actual framebuffer resolution, wall-clock FPS and frame interval. Three non-graphics tests passed. The first desktop log identified Intel Iris Xe. A subsequent desktop run identified the RTX 3050, OpenGL 3.3 and ModernGL 5.12.0, reporting 1495.59 interactive FPS over 5.13 seconds for the trivial shader. The OpenGL renderer string establishes which GPU actually drew the scene. [Setup and commands](README.md) · [Historical measurements](docs/BENCHMARKS.md)

### Phase 1 · Procedural universe and camera

- Seeded directional stars have variations in brightness and colour. Distant spiral galaxies share the world-space sky, and nearer procedural dust responds to translation. A pixel generates a perspective ray independently of the environment sampler, allowing other projections to reuse it. The artistic sky has no star catalogue, calibrated photometry or volumetric scattering.
- The starting camera was still and the owner saw no pan. Added mouse-drag look, visible yaw/pitch and optional automatic yaw at 12°/s via `--pan`. The owner confirmed the pan works. Tests checked fixed-seed repeatability, changed output with a changed seed or pose, and restoration on reset. The RTX desktop preview reported 1092.74 FPS over 21.84 seconds. [Camera controls](README.md#universe-controls) · [Phase checkpoints](docs/PROJECT_STATUS.md)

### Phase 2 · The disk look the owner chose

- Added an inclined emitting plane and a straight-ray shadow proxy. Distances use gravitational radii, r_g = GM/c². The horizon lies at 2 r_g, the proxy shadow radius is 3√3 r_g, and the disk starts at the nonrotating innermost stable circular orbit of 6 r_g. The radial flux uses a Newtonian zero-torque thin-disk profile. Differential rotation scales with radius as r⁻³ᐟ². The animation time scale, outer taper, texture and warm palette are artistic. Exposure, luminosity, outer radius and inclination are configurable.
- The owner first saw pixelation, then blur. Successive passes revised filtering and texture motion, strengthened fine filaments and increased local contrast. The darker strands created conspicuous black gaps. An additive emissive base reduced those gaps, then a more even radial glow reduced dim patches. The owner compared the results and explicitly requested the **first rendition** back. Restoring the original sheared texture, banding and filtering established the visual preference inherited by Phase 5. Stronger objective contrast in intermediate passes had failed to capture that preference. [Phase 2 review history](docs/PROJECT_STATUS.md) · [Disk model](docs/PHYSICS.md)

### Phase 3 · Schwarzschild lensing

- Kept three stationary modes. `off` reproduces the Phase 2 straight-ray image. `fast` traces Schwarzschild rays by midpoint integration. `schwarzschild` uses smaller fourth-order Runge–Kutta steps and interpolates disk crossings. Lensing reveals the far side of the disk and narrow higher-order images. The owner confirmed the viewing controls worked. Kerr spin is deferred.
- GPU validation checked capture versus escape at the critical impact parameter, the photon orbit at 3 r_g, ray deflection against independent quadrature and conservation of the orbit first integral. Finite precision, the step budget and approximate pixel footprints can lose narrow arcs or alias distorted stars near the critical curve. The stationary observer mode has a limited domain outside the horizon. [Ray solver](cosmic_engine/shaders/schwarzschild.glsl) · [Validation and approximations](docs/PHYSICS.md)

### Phase 4 · Infall, looking back and pacing

- Added analytic radial free fall from rest at infinity in Schwarzschild spacetime. Python advances observer proper time. GLSL initializes past-directed rays in the falling observer's local Painlevé–Gullstrand frame. This gives aberration and frequency ratios through the horizon. The simulation traces exterior sky and disk light and stops at 0.75 r_g. The RGB shift and capped intensity gain approximate spectral transfer. Interior matter, tidal deformation, retarded emission time and a second exterior region are omitted.
- The owner asked what looking back should show and why stars could appear to approach while redshifted. Stars are sampled at effectively infinite distance. Their apparent angles change as the falling frame and ray paths change. Redshift concerns the frequency of their light. The exterior stays visible after crossing. At radii 2, 1 and 0.75 r_g, tests checked exterior sky half-angles of 137.90°, 126.73° and 122.54° and outward-axis frequency ratios of 0.5000, 0.4142 and 0.3798. These checks establish the sky boundary and axial shift. Detailed stellar images and colours retain the sky model's limitations. [Rear-view validation and sources](docs/PHYSICS.md#exterior-sky-seen-from-inside)
- The initial handover allowed 5–10 minutes. The owner considered 8–10 minutes and then chose five, retaining the 80/20 exterior/interior split. A cubic approach clock joins a linear interior clock with continuous positive proper-time rate at the horizon. Playback pacing is editorial. At normal speed crossing occurs at 4:00. At 30× it occurs at eight seconds of a ten-second preview. The standalone physics preview also supports constant proper-time playback. [Trajectory](cosmic_engine/infall.py) · [Playback decisions](docs/DECISIONS.md)

### Phase 5 · Cinematic display, score and radio

- The timed cut starts at 60 r_g for a clearer change in apparent scale during approach. The renderer accumulates linear HDR light, filters highlights at half resolution for bloom, grades shadows and highlights, tone maps and encodes SDR with sRGB. The previous display mode remains selectable for matched comparisons. Phase 5 cinematic visuals received owner approval.
- The first optional ambient score was hard to hear. Raised preview gain, added upper harmonics, shortened the fade-in and exposed volume. The deterministic drone and quieter camera-relative cue are a score. Pause, fade, loop and playback behavior were tested.
- The owner wanted a sparse, distant astronaut on comms describing specific observations. The fictional Chandra-style designation is **CXOU J184732.9−312845**, mission call sign **Vesper**. Rao at Waypoint Station calls at 0:25, 1:40 and 3:40. The two interior cues at 4:08 and 4:45 are onboard recordings. The crossing itself is silent. Speech ducks the score. A human-recording audition was explored. The owner chose locally synthesized speech, a monotone radio delivery, stronger static and brief partial signal fades, then approved the revised narration. Timed captions cover accelerated playback or speech failure. The final offline audio mix and spatial delivery are pending. [Cue script](cosmic_engine/narration.py) · [Audio and playback commands](README.md#waypoint-station-narration)

### Phase 6 start and review pause

After Phase 5 the owner initially authorized proceeding, then asked to refine Phases 4 and 5 first. The tree already contains partial equirectangular ray generation, a projection switch and panorama-aware bloom. Its presence predates the frozen reference. The accepted review images are perspective. Phase 6 still needs an approved restart, matched perspective/panoramic checks, seam and pole inspection, temporal and VR comfort evaluation, and RTX benchmarks at 1920×960, 3840×1920, 5760×2880 and 7680×3840. Phase 7 covers resumable offline frames, FFmpeg encoding, audio integration, spherical metadata and YouTube VR playback tests. [Projection implementation](cosmic_engine/shaders/universe.glsl) · [Roadmap](docs/ROADMAP.md)

### BASELINE / 01 · Evidence and rollback

The owner required one independently reviewable improvement at a time. Freeze the accepted source, preserve user changes, compare identical cameras, timestamps, seed, framebuffer, exposure and display settings, save UI-free originals and paired images, and add angles and motion evidence as appropriate. Keep a separate directory per improvement and iteration. Report objective, approach, files, scientific assumptions, validation, performance, limitations, regressions, artifacts and rollback. Wait for explicit acceptance or further refinement instructions. RTX 3050 is the sole review device. The early Intel results are historical. [Persistent instructions](AGENTS.md)

The baseline harness locks nine poses: distant, intermediate, close disk, edge-on, face-on, near photon sphere, near horizon, interior limb and interior aft. Defaults include seed 42, exposure 0 and 1280×720. Pose proper time and disk animation time are recorded separately. GPU queries measure scene and display execution. CPU submission, batch offscreen FPS and WDDM process allocation are separate measurements. The batch includes GPU completion and excludes presentation, readback and PNG writing. The RTX baseline used five warm-up frames and 48 measured frames per pose. GPU medians ranged from 1.370 to 3.783 ms. WDDM reported about 31.4 MiB dedicated allocation at capture time. Offline video throughput, sustained thermals and peak memory remain open. [Fixed presets](configs/phase5-baseline.toml) · [Accepted RTX manifest](renders/refinements/BASELINE/01/rtx3050/manifest.json) · [Measurement and restoration procedure](docs/VISUAL_BASELINE.md)

### DISK-01 / 01 · Rejected by independent review

The brief was coherent, differentially shearing plasma with large density variations, medium filaments and fine emission detail. Two opt-in presets tested finite thickness, Gaussian vertical density, separate heating and temperature, gray absorption/emission and three sampled thermal colour bands. Advected procedural fields crossfade at turnover. The motivated scale heights and density profiles approximate a disk. The turbulence is procedural and no MHD equations are solved.

Nine RTX viewpoints, native 4K detail and a 30-frame motion test showed irregular face-on structure and no full-frame jump at the sampled turnover. Close-up highlights washed into blue-white patches, golden variation disappeared, outer ends looked blunt and smoky, regular bands persisted and the fine shear was hard to see. Within this run the 4K close-up GPU medians were 20.339 ms legacy, 80.402 ms conservative and 103.504 ms cinematic. The reviewer rejected both as replacements. Preserve both presets and their evidence. [Report, motion samples and rollback](docs/DISK-01.md)

### DISK-01 / 02 · Diagnosis complete, owner decision pending

The owner requested controlled experiments from legacy and iteration 01 before any changes were combined. Four views (intermediate, close, edge-on and face-on) were captured at 720p and 3840×2160 on the RTX 3050, with full-size pairs, labelled contact sheets and native-resolution crops. All four legacy 720p images reproduced the accepted RTX hashes. Additional runs measured material fields, optical depth, radiance, linear HDR and display output and swept exposure from −2 to +2 EV.

| Experiment | Decision-relevant outcome | 4K close-up GPU median |
| --- | --- | ---: |
| Legacy control | Accepted golden-white plane with some regular bands | 16.285 ms |
| Iteration 01 conservative / cinematic controls | Both lose close-up detail | 80.206 / 104.244 ms |
| A · legacy density warp | Redistributed bands, smooth close-up | 16.776 ms |
| B · legacy emissivity mapping | Little visible gain in filament detail | 16.507 ms |
| C · legacy radial outer taper | More gradual edge, some background stars show through, interior banding persists | 25.117 ms |
| D · legacy bounded shear age | Softer stills, motion benefit unvalidated | 17.080 ms |
| E · iteration 01 revised thermal shift, neutral / gold | Warm balance changes hue, both retain the broad bright patch | 105.074 / 102.208 ms |

The cinematic crop's relative luminance contrast went from 0.345 in linear HDR to 0.345 after grading, 0.027 after tone mapping and 0.027 in the rendered display. The highlight shoulder explains the largest loss. Volume averaging and optical depth had already suppressed fine local variation before display. At −2 EV some structure returned, while the slab persisted. Reducing H/R from 0.070 to 0.020 narrowed the edge-on slab and exposed more arc. Tapering dimmed the ends. Finer integration alone left the outline largely intact.

The recommendation was to retain legacy. C merits isolated edge review and costs 54% more in the 4K close-up. None of the tested stills met the combined visual criteria, so iteration 02 stopped at static review. A successful washout correction and clear validation of visible differential shear remain open. No combination was promoted. Latest default test run recorded 18 passes and four optional graphics tests skipped. The owner subsequently asked how to view the result. A preview request carries no acceptance decision. [Full diagnostic report and stage measurements](docs/DISK-01-02.md) · [RTX evidence directory](renders/refinements/DISK-01/02/)

### DISK-01 / 02 review decision and / 03 implementation · 2026-12-07

The owner accepted the washout and edge diagnoses from iteration 02 and declined to promote any disk variant. They authorized testing intrinsic structure independently of lighting, lensing, volume accumulation and post-processing. The structural reference is the equatorial density structure in astrophysical accretion simulations.

The standalone GL 3.3 experiment compares the original texture proxy to A (intrinsically anisotropic warped filaments), B (orbital shear of an irregular tracer), C (orbital velocity plus a seeded curl perturbation with numerical backtracing) and D (the same tracer and velocity with semi-Lagrangian R16F ping-pong). The field can be inspected as density, emissivity, false-colour density or warm emission. A common display, matched camera and fixed integer simulation clock isolate the structural differences. E is contingent on evidence for a hybrid. GPU timer queries separate initial generation, updates, display and an estimate of one texture fetch. The renderer guard identified Intel in the agent session. Desktop RTX review and candidate selection are outstanding. [Standalone implementation](tools/flow03.py) · [Technical report](docs/DISK-01-03.md)

### DISK-01 / 03 RTX evaluation · 2026-12-07

Verified the completed RTX 3050 run, including five repeatable 2048² still sets and 23-frame motion clips. B gives the clearest transition from irregular outer patches to stretched inner streaks. Its short clip follows the Keplerian radial law, with 3.04 grayscale levels of next-frame prediction error versus 10.54 for rigid rotation at the middle radius. B costs 0.955 ms per field update and 1.105 ms for cached display in this run. A is too smooth. C and D have strong large vortices, while D retains only 45% of C's horizontal neighbour contrast in the inspected crop. The standalone recommendation is B, pending independent review. The evidence comes from one seed and a 1.47-second motion interval. Long-term winding and the response to the production display remain open. [Evidence and timings](docs/DISK-01-03.md) · [Review artifacts](renders/refinements/DISK-01/03/)

### DISK-01 / 04 authorized; preliminary diagnostic · 2026-12-07

The independent reviewer accepted iteration 03 as an architecture study, retained the production baseline and authorized a new standalone study of finite-lived structures, weak turbulent perturbations and sustained advection. They identified B's most promising feature as differential shear and its main flaw as progressively regular parallel streaks. A smooths into brushed ribbons, C has vortices that dominate, and D diffuses detail. They require literature-grounded structure, a parameter sweep, ablations, multiple seeds, several orbital periods, five-minute statistical validation and 2K/4K checks. No production integration is authorized.

Read the primary source [Beckwith, Armitage & Simon on global MRI turbulence in thin disks](https://arxiv.org/pdf/1105.1789) and inspected the [EHT simulations gallery](https://eventhorizontelescope.org/simulations-gallery). The study distinguishes localized magnetic and kinetic-energy correlations from the longer-lived, larger density correlations associated by the authors with spiral density waves. MRI requires magnetized fluid equations. The planned procedural perturbation cannot claim to reproduce it.

A preliminary 3-seed assessment of the exact B tracer sampled circular annuli at 7.5, 12 and 16.5 r_g. At 7.5 r_g the first radial 1/e correlation length goes from 0.555 r_g at zero time to 0.009 r_g at 60 s. At 12 r_g it goes from 0.929 to 0.021 r_g. At 16.5 r_g it goes from 0.828 to 0.029 r_g. The corresponding azimuthal lengths are nearly time-invariant. Radial distance is sampled uniformly in this diagnostic. The strong radial loss and stable angular structure match the exact mapping in B, which rotates each location by its local angular speed while retaining its angular tracer pattern. This identifies accumulated winding as the main cause of B's groove-like pattern. A measured dependence on noise, texture footprint and radial resolution still needs the GPU captures.

The work state at this checkpoint has the 60-second Python B-field measurements, an experimental lifetime/curl/transport shader, a multi-case RTX runner and syntax and shader-link checks. The GPU run has not occurred. [Iteration 04 implementation and validation status](docs/DISK-01-04.md) · [Preliminary measurements](renders/refinements/DISK-01/04/B-continuum.json) · [Analysis tools](tools/flow04.py)

### DISK-01 / 04 RTX evaluation and recommendation · 2026-12-07

**Environment.** The Claude Code session's standalone OpenGL context selects the RTX 3050 (`GL_RENDERER` NVIDIA GeForce RTX 3050 4GB Laptop GPU, driver 576.28). The earlier Intel-only blocker does not apply in this environment, so the agent ran the RTX captures directly. All 22 existing tests passed with OpenGL on the RTX. The main `.git` directory belongs to the former sandbox account, so `git status` needs a `safe.directory` exception. The global configuration was left unchanged.

**Runner completion.** The rough runner was reviewed and extended before any capture:
- All cases run for five simulated minutes on the 30 Hz clock: 9,000 ticks for the grid cases.
- Statistics come from the raw R16F field.
- New measurements, all unit-tested on synthetic data:
  - pattern speed against Ω(r) at eight radii,
  - comoving structure memory,
  - a band-ring fold with a null-period noise floor,
  - local and global contrast pulsing,
  - one-frame motion prediction on matched 23-frame clips at 3, 60 and 296 s.
- An F-long lifetime of 1.28 local periods was added.
- Timings now follow a one-second sustained warm-up, because the first B smoke test showed laptop clock ramp-up inflating display time from about 0.1 to 3.2 ms.

The review ran 23 captures: eleven cases with seed 42 at 2048², the four main cases with seeds 137 and 917, and the main cases at 4096². Every capture verified the RTX renderer and replayed deterministically to 12 s.

**Findings.**
- **B winds without limit.** At 12 r_g its radial length reaches 0.015 r_g at 2K and 0.0097 r_g at 4K by 300 s, each about one texel. By 296 s its frame-to-frame motion is unpredictable aliasing shimmer, 17.4 grayscale levels under every motion model.
- **F (0.64 local-period lifetime) is the recommended candidate.**
  - Statistically stationary across three seeds: contrast about 0.19, detail about 2.1 per r_g, and radial length 0.3–0.37 r_g at 12 r_g.
  - Pattern speed of 1.000 × Keplerian at every radius.
  - Structure memory of 3.5 s at 12 r_g.
  - Whole-disk contrast varies by 2%, so there is no global pulsing.
  - The 4K statistics reproduce 2K.
  - Two review points: crossing-streak ghosts while renewals overlap, and a band-locked radial sharpness modulation of about ±11%, at 1.22–1.29 times the null maximum.
  - F's update costs 2.98 ms at 2K, four times B's, with direct random access in time.
- **G fails because grid transport smooths the field.** Contrast falls to about 25% within a minute whatever the curl amplitude, which measured 1–5% of orbital speed.
- **H fails because its source rotates nearly rigidly.** Pattern speed is 0.45–1.28 × Keplerian, contrast stays low, and repeated hook features ring the corotation radius.
- **Bounded MacCormack loses tracer with R16F state.** Its mean falls from 0.516 to 0.234 over five minutes. Probes show the loss persists without the clamp and on a rigidly rotating field, and disappears with R32F state. In the five-minute precision ablation, R32F conserves the mean and retains about twice semi-Lagrangian contrast. It still decays to 0.034 contrast, against F's 0.19. Any future grid transport needs R32F state.

**Alternatives considered.** F-short is mottled and F-long more streaky with stronger ghosting. Analytic curl deflection inside F's epochs remains untested; it would cost about as much as iteration 03 C.

**Source.** At the owner's request the iteration's source was committed as `ea2fac5` on branch `disk-01-iteration-04` in a separate clone of the iteration 03 bundle (`renders/refinements/DISK-01/flow04-source`). It was exported as [disk-01-iteration-04.bundle](renders/refinements/DISK-01/disk-01-iteration-04.bundle). The commit also carries workspace edits made after 03's commit: 03's RTX evaluation records, AGENTS.md and two analysis tools. The main working tree still has no commits.

**Status.** Nothing in the production renderer changed. Iteration 04 is ready for independent review. No integration, I2 or Phase 6 work is authorized. [Completion report](docs/DISK-01-04.md) · [Evolution sheet](renders/refinements/DISK-01/04/evolution.png) · [Detail and gold views](renders/refinements/DISK-01/04/late-detail.png) · [Tables](renders/refinements/DISK-01/04/summary.md)

### DISK-01 / 04 review decision and / 05 authorization · 2026-12-07

**Decision.** The independent reviewer accepted iteration 04 as a significant technical, structural and diagnostic success. F, with a 0.64-local-period lifetime, is the leading candidate. It is approved for experimental integration into the renderer, not as a production replacement. The visual evidence supports rejecting B, G and H as production candidates in their current forms. The legacy Phase 5 disk remains the accepted production implementation. Motion acceptance is pending, because the reviewer received only single frames of the GIFs.

**Open concerns.**
- Crossing streaks during overlapping renewals
- The ±11% band-locked sharpness modulation
- No validated weak turbulence
- Possible detail loss in radiance accumulation and tone mapping
- Limited intrinsic structural complexity: in places F resembles smoothly flowing hair, and 4K mostly samples the same smooth structures more densely

**Iteration 05 authorization.**
1. Establish source-control checkpoints, with user approval where necessary.
2. Perceptually review the F family.
3. Add a non-default experimental renderer mode sampling F-short, F and F-long, with intermediate lifetimes such as 0.40 and 0.48 if warranted.
4. Separate the tracer from emissivity (variants A–D).
5. Run a stage-by-stage structural detail survival analysis, the central requirement.
6. Compare variants V0–V5 against the legacy disk and the rejected iteration 01.
7. Investigate regeneration artefacts and weak analytic perturbations only once integration shows that structure survives the pipeline.
8. Investigate resolution against genuine structure.
9. Optionally test multi-scale lifetime hierarchies.
10. Provide matched 720p/4K comparisons, native crops and labelled contact sheets.
11. Provide MP4 motion at 30 or 60 FPS, with frame sheets as a fallback.
12. Measure performance and check scientific regressions.
13. Write `docs/DISK-01-05.md` and a compact review bundle that names its five most useful artifacts.

There is no iteration limit, and quality takes precedence. Production replacement, I2 and Phase 6 remain unauthorized.

### DISK-01 / 05 integration, survival analysis and candidates · 2026-12-07

**Checkpoint and tooling.** With the owner's approval, git now trusts this folder (a global `safe.directory` entry). The bundle chain was imported as history: `main` = ea2fac5, with tag `phase5-baseline`. Work continues on branch `disk-01-iteration-05`. Commits f1f8ccc, 1956de9 and b46b3fb are local only and nothing was pushed. FFmpeg 9.1 was installed with winget (`Gyan.FFmpeg`), at the owner's choice, for MP4 motion samples.

**Perceptual review of the F family before integration.**
- Crossing streaks occur occasionally, most in F-long.
- Rings and pulsing are not visible despite the iteration 04 diagnostics.
- The dominant issue is smooth, hair-like, uniform structure.

**Integration.**
- F is generated per frame into a mip-mapped disk-plane texture. It is sampled at every lensed thin-disk crossing behind `--disk-flow` (non-default), with emission mappings A, B, C, Cr and D, stage probes and an optional display curve.
- The production generator reproduces iteration 04: B bit-identical, F identical in 99.96% of annulus texels.
- All nine accepted presets stay pixel-identical with the defaults.

**Survival analysis.**
- **Field kept.** Sampling (0.97–0.998 correlation with the area average), accumulation on the thin surface and the frequency shift all keep the structure.
- **Tone curve dominant.** At 0 EV, 62–94% of disk pixels sit in its shoulder, with median log-contrast transfer of 0.23–0.71.
- **Mapping A too weak.** The linear mapping gives too little log contrast to survive.
- **Resolution adds nothing.** F's spectrum is identical at 2K, 4K and 8K. Its limit is intrinsic: finest octave at 4.8 cycles/r_g, coherence 0.96, low regional diversity.

**Variants.**
- **C and Cr.** C (density and temperature) recovers 1.5–1.9 times the final detail. Cr, with half the temperature exponent, recovers 1.3–1.6 times with more natural colour.
- **Exposure.** −1 EV restores linear transfer except in the close-up.
- **Log-linear curve rejected.** It performed worse.
- **V5 = F + Cr + −1 EV** gives 1.4–1.9 times minimal F and 1.4–1.8 times legacy at the accepted exposure, as irregular structure.
- **Lifetimes.** F-long has more streak detail but is more combed. The intermediate lifetimes offer no distinct gain.

**Legacy finding.** The legacy texture fades into concentric rings at the disk times the film actually reaches (about 48 s at 14 r_g); the review presets use 0–9 s.

**F2.** The multi-scale experiment (scale-dependent ℓ^2/3 lifetimes, intermittency, offset bands) cuts directional coherence from 0.96 to 0.76, raises diversity about 4 times and shows visible fine fragments at native 4K. Its generation cost is 13.2 ms against 3.5 ms for F. It has not been validated over five minutes.

**Motion and verification.**
- 30 FPS side-by-side MP4s against legacy at 960×540 per side (stationary, close-up, the real cut at true pace, late face-on) show visible differential rotation and fixed-camera brightness within ±3.5%. Legacy barely changes between frames.
- Weak analytic perturbation was deferred.
- 36 tests pass with OpenGL, including new integration tests.

**Status.** Iteration 05 is complete and awaits independent review. Recommendation: accept V5 for refinement (the −1 EV display change is the owner's call) and give F2 the iteration 04 validation next. [Report](docs/DISK-01-05.md) · [Review bundle](renders/refinements/DISK-01/05/review-bundle/)

### DISK-01 / 05 review decision and / 06 authorization · 2026-12-07

**Decision.** The independent reviewer accepted iteration 05 as a significant technical and architectural success.
- V5 (F, Cr, −1 EV) is the integrated experimental reference for later comparisons.
- V6 (F2, Cr, −1 EV) is the preferred developmental candidate.
- Neither is approved as the production replacement. The legacy Phase 5 renderer and all iteration 05 implementations must be preserved.

**What the reviewer saw.** After the full-frame comparisons, native crops, film-time comparisons, pipeline diagnostics, spectra and decoded MP4 frames, the reviewer found that F2 improves on both legacy and F. Remaining problems:
- broad blue-white regions without internal detail;
- foam, whitewater or cloud-like regions;
- exaggerated brown-to-white transitions;
- some smooth native crops.

The grayscale pipeline stages look more convincing than the final colour, so the colour and display pipeline comes first. The reviewer's independent decoded-frame measurements roughly match ours, for example close-up F2 about 6.48 and late face-on legacy about 0.001.

**Iteration 06 authorization.** The order of work is:
1. Global tone-curve improvement.
2. Emissivity and colour-response refinement, including the foam diagnosis, separating luminance from chromaticity, an emission-parameter sweep and palettes P0–P4.
3. Five-minute F2 statistical and motion validation, with multiple seeds, component ablations and inner-disk renewal checks.
4. Added intrinsic complexity, only where steps 1–3 justify it.

Also required:
- the display-curve audit and operators T0–T4, evaluated on the full scene;
- local tone mapping analysed only as a separate proposal;
- detail survival measurements;
- the real film timeline;
- 30/60 FPS motion with local temporal measures;
- controlled integration with ablations;
- performance;
- `docs/DISK-01-06.md` and a compact review bundle.

Production replacement, I2 and Phase 6 remain unauthorized.

**Execution note.** A previous session ran most of the experiments, using `tools/flow06_*.py` and uncommitted renderer options:
- a palette option at fixed emitted Y,
- tone curves `wide-shoulder` (T2) and `photographic` (T3),
- F2 ablation switches and `F2-fine`,
- a separable `present_scene`.

Its outputs are under `renders/refinements/DISK-01/06`. It left no handoff entry, report or commit. This session reconstructed that state. All nine accepted presets are still pixel-identical and 36 tests pass. The work is checkpointed on branch `disk-01-iteration-06` before the remaining work.

### DISK-01 / 06 results and candidate V7 · 2026-12-07

**F2 validation.** 300 disk seconds at 2048² on seeds 42, 137 and 917, plus 4096² on seed 42:
- **Diversity and motion.** Coherence stays at 0.68–0.77 (F: 0.94–0.97). Pattern speed is Keplerian within 0.5%. Mean and variance are stationary, and random-access replay is bit-identical.
- **Inner disk.** Interpolation error between 60 Hz frames is 0.0016 at p95, half of F's: no temporal aliasing.
- **Ablations.** Multiple scales and ℓ^{2/3} lifetimes are essential. Band offsets show no benefit; intermittency and soft saturation are minor.
- **F2-fine.** Finest weight 0.60: more fine variance, yet native crops are still soft. The smooth value-noise construction is the limit.
- **Conditional turbulence.** Not triggered: F2 is not over-aligned, and the reviewer deferred complexity until after the display work.

**Display audit.**
- **Equations.** The GPU display matches its equations to 2×10⁻⁶. A CPU replay reproduces the finals within 0.05 code values on average.
- **Phase 5 shoulder.** It compresses relative contrast to 0.10 at four times the knee, and the close-up spans about 4.5 stops above the knee.
- **T2, wide shoulder.** Evens out compression and raises highlight detail about 3 times.
- **T3, photographic.** Best transfer, but clips channels (7.7% of the close-up disk).
- **T4, radius-keyed exposure.** Best whole-disk detail, but 16% of stars drop out at the close-up. It is in the tooling only.
- **Local tone mapping.** Documented as a proposal only (halos, pumping, seams, poles, VR independence). Not implemented.

**Foam diagnosis.**
- **Ruled out.** Bloom and highlight desaturation are negligible.
- **Blotches.** The legacy palette turns Cr's small temperature modulation into brown-to-white hue jumps; a temperature exponent of 0 removes them.
- **Flat white patches.** The shoulder causes them.

Palettes now change chromaticity at fixed emitted luminance (GPU-tested to 0.1%): neutral, warm, amber and P4.

**P4 blackbody.**
- **Model.** Planck's law × CIE 1931 fit, converted to sRGB and checked against the Planckian locus, with an assumed absolute peak temperature.
- **Result.** For any disk hotter than about 10⁵ K, as in X-ray binaries near 10⁷ K, it is one blue-white hue. Golden palettes are therefore artistic.

**Candidate V7 = F2 + Cr + amber + T2 + −0.5 EV.**
- **Close-up.** Scene mean 99.5 (V6: 101.1). Highlight span 38 code values (V6: 13). Highlight detail 1.0/1.1/1.8 (V6: 0.3/0.3/0.5). Every star kept, no clipping.
- **Fidelity.** Correlation with the tracer is 0.92 (V6: 0.85).
- **Motion.** Steady at 30 and 60 FPS: tile maxima within 1.1 times the median, 25–30% calmer than V6.
- **Cost.** 15.1 ms at 720p and 28.7 ms at 4K, the same as V6.
- **Trade-offs.** Darker face-on highlight midtones (171 against 194), a paler distant disk, soft native crops.
- **Controlled integration.** The display and colour change, not the field change, removes the foam. F2-fine adds a further 40% of highlight detail on top of V7's display.

**Clock limitations recorded.** Disk time is proper time / 4, with no light-travel delay and an unconverted pattern speed.

**Verification.**
- Legacy renders are pixel-identical at nine presets.
- 41 tests pass with OpenGL; the new `tests/test_flow06.py` covers blackbody colour, curves, palette luminance and ablations.
- Every MP4 was decoded back.

**Artifacts.**
- [Report](docs/DISK-01-06.md)
- [Review bundle](renders/refinements/DISK-01/06/review-bundle/): README names the five most useful artifacts
- `renders/refinements/DISK-01/06/independent-review.zip`, 38 files, about 20 MiB

**Open questions for review.** Colour intent; the face-on and distant brightness trade-off; streaks or ghosting in motion; whether to proceed to intrinsic fine-scale morphology (step D).

**Next authorized action:** none. Await the independent review decision.

### DISK-01 / 06 review decision and / 07 authorization · 2026-12-07

**Decision.** The independent reviewer accepted iteration 06.
- V7 (F2 · Cr · P3 amber · T2 · −0.5 EV) is the new experimental reference.
- It is not the production default.
- V6, V7, F2-fine, every earlier experiment and the legacy production renderer must be preserved.

**What the reviewer saw.** Iteration 06 removed most of V6's brown-to-white blotches and foam. F2's sustained diversity and differential rotation are validated. Remaining problems:
- native 4K crops are too smooth;
- the close-up lacks intricate fine filament morphology;
- some regions resemble lit dust or sand rather than luminous plasma;
- the face-on and distant views are muted;
- F2-fine adds measured detail without a different structural appearance;
- texture resolution alone does not fix the intrinsic limit.

**Iteration 07 authorization: intrinsic morphology, not another display redesign.**
- **Research first.** A scientific reference investigation of GRMHD density fields, magnetic turbulence and filaments, intermittency, correlation lengths, shear anisotropy, scale height, thin against thick disks, and synthetic images. Record the sources actually inspected, and do not claim the field simulates MHD.
- **Root cause.** Find the cause of F2's softness at 0.03–0.2 r_g, separating intrinsic bandwidth from texture sampling and image resolution, with exact samples against 2K, 4K and 8K textures.
- **Experiments**, each against unchanged F2 at matched mean and variance:
  - K: coherent noise (gradient noise, ridged, domain warp, variable anisotropy and width, sharper interpolation);
  - L: explicit finite-length filament primitives;
  - M: hierarchical intermittent morphology;
  - N: weak analytic disruption, with zero and multiple strength controls;
  - O: a hybrid of only the demonstrated improvements, with ablations.
- **F2 ablations.** Test removing the offset bands and the intermittency trade-off as independent ablations.
- **Validation staging:** static morphology first, then short temporal checks, then full validation (multi-seed, 300 s, 2K/4K, 60 Hz inner disk) for promising candidates only. Keep a record of rejected experiments.
- **Comparisons.** Integrated with the V7 display held fixed: matched views including the film's 14 r_g pose at about 48 disk seconds, native 4K crops, intrinsic-to-final stages, and 30/60 FPS motion.
- **Presentation.** A limited final comparison of P3, P2, P4 and optionally a restrained warm palette.
- **GRMHD datasets.** A feasibility study of public datasets, with no large downloads without approval and no production integration.
- **Deliverables:** performance, tests, `docs/DISK-01-07.md`, and a review ZIP with a README.

Legacy must stay pixel-identical. Quality takes precedence over iteration count and real-time speed (the deliverable is pre-rendered VR video). Stop for independent review before any production replacement, I2 or Phase 6.

**Execution.** Work continues on branch `disk-01-iteration-07`, created from the iteration 06 tip (0788eba).

**Progress note (in-flight, 2026-12-07).**
- **Research.** Reference research is recorded in `docs/DISK-01-07.md` §1, the GRMHD feasibility study in §12.
- **Root cause.** F2 has under 0.5% of its variance below 0.2 r_g and nearly isotropic fine scales (grain). Texture resolution is not yet limiting; the native 4K close-up footprint is about 0.011 r_g.
- **Rejected.** K-ridge (cellular foam), K-warp (no change), K-grad (contrast without new morphology) and K-gabor (scratch pairs).
- **Leading candidate O** (`--disk-flow O`):
  - F2's two largest scales;
  - nested ribbon filaments (meso and fine) in co-rotating polar cells, sheared exactly;
  - parent coupling (M), cavities, and N curl displacement at 0.08 r_g.
- **Status.** Committed at 4d8782f and f7a2c0c. Final ablations, five-minute validation, stills, stages, motion and timing are running or pending. Tools: `tools/flow07_{morph,render,validate,motion}.py`.

## How another agent can use this workspace

Start at the project root in Windows PowerShell. The existing virtual environment can be used without activation. These commands open the accepted stationary look, preview variant C from the same starting view, play the five-minute fall with audio, and run the default test suite respectively.

```powershell
.\.venv\Scripts\python.exe -m cosmic_engine --scene black-hole --lensing schwarzschild --look cinematic
.\.venv\Scripts\python.exe -m cosmic_engine --scene black-hole --lensing schwarzschild --look cinematic --disk-experiment outer-edge
.\.venv\Scripts\python.exe -m cosmic_engine --scene infall --video-minutes 5 --audio --narration
.\.venv\Scripts\python.exe -m pytest -q
```

Use drag or arrows to look, **B** to turn back in infall, **Space** to pause and **R** to reset. The interactive camera and the locked review presets serve different purposes. Use the saved comparison sheets for exact pose matching. For a new evidence run, use a fresh output directory and the RTX guard in the review tools. If the sandbox cannot select NVIDIA, the owner can run the same command in desktop PowerShell and a later session can inspect the local manifests. [Review runner](tools/review_disk02.py) · [Capture and comparison CLI](tools/refinement.py) · [Display-stage analysis](tools/analyze_disk02.py)

**Source recovery.** Since iteration 05 the main repository has real history, imported from the bundles: `main` = iteration 04 (ea2fac5), with tag `phase5-baseline` (78c0657), and later work on iteration branches. The bundles remain as portable copies. Before iteration 05 the main working tree had no commits, because the earlier sandbox could not write its Git index, so the frozen revisions lived only in local Git bundles under the ignored `renders/` directory. A new thread in this workspace can read them. When transferring to another machine, carry the workspace, bundles and review evidence together. Inspect or clone a bundle into a fresh directory to preserve working files. [Accepted renderer, tag `phase5-baseline`, 78c0657](renders/refinements/BASELINE/01/phase5-baseline.bundle) · [Baseline framework](renders/refinements/BASELINE/01/refinement-framework.bundle) · [Iteration 01, 70a9d57](renders/refinements/DISK-01/01/disk-01-iteration-01.bundle) · [Iteration 02, 3bc88ba](renders/refinements/DISK-01/disk-01-iteration-02.bundle) · [Iteration 03, d19b1a4](renders/refinements/DISK-01/disk-01-iteration-03.bundle) · [Iteration 04, ea2fac5](renders/refinements/DISK-01/disk-01-iteration-04.bundle) (branch `disk-01-iteration-04` on top of 03, also as a [plain copy with SHA-256 list](renders/refinements/DISK-01/04/source/))

## Maintaining the handoff

After **each iteration**, append a dated entry to the history and refresh **Where to resume**. Do the same when the owner issues a review decision or changes scope, pacing, scientific assumptions or production constraints between iterations. Preserve superseded decisions and identify which later decision replaced them. Record the objective, alternatives and rationale, implementation or rollback, owner feedback, validation and device, evidence paths, known issues, open questions and next authorized action. If a run finishes before its independent review, record those as separate events. Keep long numerical tables and raw artifacts in the linked reports. Update the relevant project status, physics and benchmark records alongside this handoff.

### DISK-01 / 07 results and candidate O · 2026-12-08

**Research.** The shearing-box sources inspected (Guan et al. 2009, Ross & Latter 2018 including its J² figure, Zhdankin et al. 2017) give dissipation in thin, finite, trailing ribbons:
- about 0.7H long and 0.1H wide;
- tilted 7–17°;
- with half the dissipation in 7.5–10% of the volume;
- living under one orbit.

For a thin disk (H/R ≈ 0.03) that is 0.1–0.4 r_g by 0.02–0.05 r_g. EHT thick-torus GRMHD shows r_g-scale curls, the wrong reference for this disk.

**Root cause.** On exact patches, F2 has 99.6% of its variance above 0.2 r_g, with value-noise grains that are nearly isotropic (radial to azimuthal fine-band power 1.6–2.3). The native 4K close-up footprint is about 0.011 r_g; a 2K texture would have limited finer structure, but F2 had none.

**Experiments:**
- **K, coherent noise: all rejected.**
  - K-ridge: foam-like cells.
  - K-warp: no change.
  - K-grad: contrast without new morphology.
  - K-gabor: scratch pairs.
- **L, explicit filaments** in co-rotating polar cells, born tilted, advected and sheared exactly, each fading in and out on its own schedule. The sequence ran L (rain), L2 (spindles), L3 (first clear gain) and L4/O.
- **M and N.** Hierarchy: parent coupling, nesting and cavities. Disruption: an 0.08 r_g renewed curl displacement (0.15 r_g gave curly marbling).
- **Ablations.** Every retained component matters.
- **Rejected:** gradient noise, an irregular variant (small effect) and stronger disruption.

**Defect found and fixed.** A ±1-row filament search cut long tilted filaments: 0.13% of texels showed hard edges, and one arc was visible. Per-level search (meso 1 row × 4 cells, fine 3 × 5) is exact to 0.0026; a test enforces it. Earlier outputs are archived in `superseded-row-search-1/`.

**Validation.**
- **Five minutes, three seeds plus 4096².**
  - Kept: stationary mean and variance, Keplerian pattern speed, comoving times like F2's, and band modulation 0.08–0.11 (F2: 0.11–0.21).
  - Regressed: coherence 0.84–0.86 against F2's 0.68–0.77 (shear-aligned); 0.8–2.5% of texels softly saturated.
- **Lagrangian 60 Hz.** Changes are smooth, with no spikes. Larger intrinsic change comes from the displacement moving sharp filaments.
- **Motion.** Local frame differences in all clips are lower than V7's, and brightness is stable.

**Integrated.**
- **Stage survival.** New detail survives every stage (correlation with the tracer 0.82–0.96).
- **Close-ups.** Finest display bands carry 2.6–2.9 times V7's detail, with no clipping and the same median brightness.
- **Presentation.** P2 and P4 preserve the morphology.

**Performance.** O generation takes 277–280 ms at 2048² and 1040 ms at 4096² (F2: 13 and 53 ms). End to end, offline throughput is 0.9 FPS. The fine level costs 62% and N 17%.

The iteration 06 GPU timing routine queued 1 s draws and triggered a GPU watchdog reset, so it was replaced by synchronized sampling.

**GRMHD feasibility.**
- **The Well post-merger:** CC-BY-4.0, 110 GB, axisymmetrized, so it contains no azimuthal structure.
- **Dhruv et al. library:** a subset is public, but at 288 × 128 × 128 it is about 0.5 r_g per cell at 10 r_g, too coarse.
- **High-resolution runs:** available on request only.
- **Credible path:** our own shearing-box runs (Athena++), if procedural morphology is judged limiting.

**Verification.**
- Legacy renders are pixel-identical at nine presets.
- V7's shader output matches the iteration 06 shader exactly; one archived 720p pixel differs by one code value as a capture-level effect.
- 46 tests pass with OpenGL.

**Artifacts.**
- [Report](docs/DISK-01-07.md)
- [Review bundle](renders/refinements/DISK-01/07/review-bundle/): README names five artifacts.
- `renders/refinements/DISK-01/07/independent-review.zip`: 43 files, 31 MiB.

**Open questions for review:**
- whether O's alignment reads as plasma or hair;
- whether the close-up wisps are too sparse or pale under T2;
- motion artefacts;
- whether to optimize filament evaluation or refine morphology further next.

**Next authorized action:** none. Await the independent review decision.

### DISK-01 / 07 review decision and / 08 authorization · 2026-12-08

**Decision.** The independent reviewer accepted iteration 07.
- Candidate O at 4096², with the unchanged V7 display, is the new experimental morphology reference.
- It is not the production default.
- O must be preserved exactly, along with V7, F2-fine, V6 and the legacy production renderer.

**What the reviewer saw.**
- O delivers genuine fine-scale structure: native 4K crops show luminous wisps and streams absent in V7, and V7's dusty, granular look is substantially reduced.
- Dominant orbital coherence is desirable. Some regions still resemble combed fibres, though much less than earlier experiments.
- The brightest close-up regions look like pale cream silk rather than incandescent material.
- More random turbulence is not necessarily the answer. The emission model may be conflating physical quantities that should be represented separately.
- All 14 MP4s were decoded. Whole-frame temporal change is generally lower in O than V7, but local temporal aliasing and shimmer are not conclusively ruled out.

**Iteration 08 authorization: three independent tracks.**
- **A, computational efficiency.** Profile the 1040 ms O generation by measurement (search, parameter generation, hashing, transcendentals, shear, ribbon shape, levels, nesting, N, memory, occupancy). Experiments: A1 precomputed per-timestamp filament parameters; A2 spatial indexing with no search truncation; A3 filament rasterization as an independent alternative; A4 a hybrid of demonstrated gains. Aim below 100 ms at 4096² if feasible without reducing resolution, population, scale, coverage, complexity or temporal quality. Keep the original evaluator as the reference; prefer bit-identical output, otherwise justified tolerances with worst-case inspection. Bound GPU work so the watchdog is not triggered; do not change Windows watchdog settings.
- **B, local morphology.** Find the actual cause of the remaining combed look with matched intrinsic and rendered crops. B1: a broader fine-lifetime distribution (a shorter-lived subset). B2: spatially correlated orientation and deformation diversity, with a new hypothesis rather than a repeat of the tilt sweep. B3 (only if justified): a small short-lived, less-sheared population in active regions. Preserve dominant orbital motion; avoid vortices and marbling; do not optimize for a lower global coherence number.
- **C, radiative material.** Research density against dissipation and emission (MRI dissipation, vertical transport, thermalization, optically thick disks, coronal heating, photospheric smoothing), recording sources. C1: expose O's components separately and interpret them. C2: an experimental broad thermal plus fine dissipation emission model, energy-conserving, with no temperature assigned for colour's sake. C3: a more incandescent, self-luminous presentation within the V7 display. Compare P2, P3 and P4 for promising candidates without locking the palette.
- **Temporal sampling.** Projected filament displacement per frame, higher-rate references, temporal supersampling and shutter integration where justified, compatible with 360° rendering and separate from the approximate clock model.
- **Evidence.** Required cases: original O, optimized O, morphology-refined O, O with the radiative model, and the best justified combination. Matched views (close-up, 14 r_g film pose, intermediate, face-on, edge-on, distant, strong-field), native 4K crops, radiative stage diagnostics, a higher-resolution or spherical test for 8K VR, MP4s, performance at 2048² and 4096², `docs/DISK-01-08.md` and a compact review ZIP.

Legacy stays unchanged. Stop for independent review before I2, a production replacement or Phase 6.

**Execution.** Work continues on branch `disk-01-iteration-08`, created from the iteration 07 tip (bc259d2).

**Progress note (in-flight, 2026-12-08), track A.**
- **Profile (4096², t = 48 s, 1019 ms).** Measured with stage cut-offs and candidate counts (`tools/flow08_profile.py`):
  - The fine level costs about 614 ms: hashing 16%, renewal and spawn 32%, birth, shear and early rejection 28%, length test 18%, ribbon shape 6%. Each texel searches 308 fine and 81 meso candidates; 15 and 6 contribute anything.
  - The unused intermittency envelope costs 44 ms. Compiling the calibration-only raw path into the generator inflates F2's noise about four times through register pressure. The displacement's four inlined evaluations cost 157 ms in isolation, against 41 ms as a loop.
- **A1 (records) and A2 (index), exact.** Per-timestamp filament records plus a conservative per-bin candidate index give O-fast: 34 ms at 2048², 112–123 ms at 4096², bit-identical to O in float32 and R16F on 35 full-frame cases (three seeds, t = 0–299.5 s), with identical calibration. The reference shaders are unchanged (same output and NVIDIA assembly as iteration 07).
- **Bugs found on the way:** fused multiply-adds made stored products differ in the last bits (fixed by storing raw draws), and a float division mapped cell 220 to 220 instead of 0 in the index (fixed with integer wrapping).
- **Rejected:** A3 rasterization (3–13 times slower per level, not bit-identical, needs conservative curved bounds), a staged two-pass split (no gain), finer index bins (no gain).
- **Finding.** O's own search window still truncates a few filaments: 35–99 texels per 2048² frame differ by more than 0.02 (max 0.11) from an untruncated field. The indexed evaluator removes this for about 25% more cost; it is offered as an option, separate from the exact O-fast.
- **Stability.** Banded reference generation bounds each submission (16 bands: at most 82 ms); O-fast runs in one 112 ms submission.

**Progress note (in-flight, 2026-12-08), tracks B and C, temporal.**
- **C research.** Inspected: Hirose, Krolik & Stone 2006; Blaes et al. 2011; Davis et al. 2009; Haardt, Maraschi & Ghisellini 1994; Schnittman, Krolik & Noble 2013. Thermal photospheric emission is smoothed below about H. Coronal dissipation emits X-rays. Sharp emission ribbons are therefore not established physics for this disk: any separate fine emission layer is an explicitly artistic, energy-conserving choice (docs/PHYSICS.md).
- **C1.** O's fine filaments carry 48% of the tracer variance; half their summed value lies in 5.7% of the area, so they behave like dissipation, not density. 2.5% of texels are softly saturated, exactly the bright cores.
- **C2/C3.** The split field O-E with mapping E shares the local flux between a broad thermal part and an intermittent part (share f), both mean one. The decomposition is exact. The pale silk comes from the close-up sitting entirely on T2's shoulder (display codes 157–239) and from P3's pale hot end. Lower exposure alone turns it grey. E with the thermalized T ∝ F^1/4 and an artistic deeper-amber palette (P5 ember) gives the first incandescent read (hot pale cores on an orange body).
- **B.** The combed look comes mainly from long, sheared meso strands (median 1.9 r_g at r = 10). Shorter, younger meso plus B1 (a short-lived fine share) and B2 (orientation domains) give O-B: coherence 0.80 to 0.715, window orientation spread 4.6° to 7.1°, disrupted windows 4.7% to 16%. Weaker parent coupling has no effect, and B3 adds little.
- **Temporal.** At native 4K the close-up and 14 r_g poses move about 20 px per 60 FPS frame along the streaks and 8–9 px across them, against fine widths of 1–2 px. Point sampling is heavily undersampled there. A 480 Hz shutter reference is running.

### DISK-01 / 08 results: O-fast, O-B and the radiative split · 2026-12-08

**Track A, efficiency (accept-ready).** O-fast (`--disk-flow O-fast`) reproduces candidate O bit for bit at 8.3–9.1 times the speed.
- **How:**
  - per-timestamp filament records (raw draws; the texel forms renewal, age, shear and envelope with the reference expressions);
  - a conservative candidate index (parallelogram-against-support separating-axis test, exact-zero support of 14 widths);
  - the unused envelope skipped;
  - the displacement in a loop;
  - the calibration path in a separate program.
- **Cost.** 31 ms at 2048² and 117 ms at 4096² (O: 274 and 1040 ms).
- **Exactness.** Verified on 35 full frames (float32 and R16F) and against a widest-search reference. Renewal mismatches: none. Replay and integrated renders are identical. The reference shaders are unchanged (same output and NVIDIA assembly as iteration 07).
- **Profile.**
  - The fine level cost 614 ms, of which hashing and renewal were half.
  - About 95% of visited candidates contributed zero.
  - The calibration path inflated F2's noise four times through register pressure.
  - The inlined displacement cost 157 ms against 41 ms as a loop.
- **Rejected:** rasterization (A3: 3–13 times slower per level, inexact), a staged split, finer bins, smaller support cut-offs.
- **The 100 ms target was not reached exactly.** The exact F2 side alone costs about 65 ms.
- **Bugs fixed on the way:** fused multiply-add rounding in stored products; float modulo at the cell wrap.
- **Finding.** O's own search window still truncates rare filaments (35–99 texels per 2048² frame above 0.02, max 0.11). An untruncated window is offered as an option.
- **Stability.** Banded reference generation (at most 82 ms per submission).

**Track B, local morphology.** The remaining combed look comes mainly from long, sheared meso strands (median 1.9 r_g at r = 10).
- **O-B:**
  - 40% of fine slots live 0.35 times as long;
  - orientation domains from an advected field;
  - shorter, younger meso;
  - fine weight 5.0, to keep detail.
- **Result.** Coherence 0.80 to 0.71, window orientation spread 4.6° to 7.0°, disrupted windows 4.7% to 17%, with fine bands and orbital direction kept.
- **Not retained.** B3 (extra active-domain slots) adds little; weaker coupling has no effect.
- **Five minutes (three seeds plus 4096²):** stationary, Keplerian, comoving times like O's.

**Track C, radiative.**
- **Sources inspected:** Hirose, Krolik & Stone 2006; Blaes et al. 2011; Davis et al. 2009; Haardt, Maraschi & Ghisellini 1994; Schnittman, Krolik & Noble 2013.
- **What follows.** Thermal photospheric emission is smoothed below H, and coronae radiate X-rays. Sharp emission ribbons are therefore not established physics here.
- **C1.** O's fine filaments behave like dissipation (48% of the variance; half in 5.7% of the area).
- **C2.** The split O-E/O-BE with mapping E shares the flux between broad thermal and intermittent parts, both mean one (energy-conserving, one temperature law), as an explicitly artistic choice.
- **C3.** The pale silk comes from the close-up sitting on T2's shoulder plus P3's pale hot end. E with T ∝ F^{1/4} and the artistic ember palette (P5) reads incandescent; P2, P3 and P4 were also compared.
- **Risks:** glitter in the face-on and distant views; about twice the temporal sensitivity.

**Temporal.** Close views move 6–10 px per 60 FPS frame across the finest streaks at native 4K. In a 480 Hz reference:
- a 180° shutter changes O by 0.65 codes on average at 60 FPS (1.1 at 30 FPS);
- the split doubles this.

A shutter is a camera model compatible with 360°. It is recommended at 30 FPS and for sharp material.

**8K VR.** An equirectangular pixel is 1.5 times coarser than the 4K close-up pixel; 4096² suffices; 46.6 ms per 8K frame with a cached field.

**Combined candidate.** BE40-T4 (O-B, E with f = 0.40, T ∝ F^{1/4}, V7 display), plus BE40-T4-P5 with the ember grading.

**Verification.** 56 tests pass with OpenGL. Legacy is pixel-identical at nine presets. Five-minute and short temporal validation as above. All on the RTX 3050.

**Artifacts.**
- [Report](docs/DISK-01-08.md)
- `renders/refinements/DISK-01/08/review-bundle/README.md`
- `renders/refinements/DISK-01/08/independent-review.zip`: 99 files, 47.7 MiB

**Open questions for review:**
- adopting O-fast, and removing O's truncation;
- whether O-B reads as less combed;
- E as an artistic presentation and its share f;
- P5 grading;
- shutter policy.

**Next authorized action:** none. Await the independent review decision.


### DISK-01 / 09 results: material, temporal convergence and candidate D09 · 2026-12-08

**Review decision recorded.** Iteration 08 was accepted:
- O-fast is the evaluator of O, and O-B the developmental morphology;
- wider search was approved;
- E is accepted as artistic emission, with BE40-T4 the experimental reference;
- P5 is an alternative grading;
- production is pending.

**Execution.** The iteration began in an earlier session, with work uncommitted on the 08 branch. It was resumed and checkpointed on `disk-01-iteration-09` (6dcb706). This session completed the spherical direction study, which had run out of host memory and now runs one view per process. It also completed strong-field 8- and 16-sample motion and 8K output, five-minute validation of `O-BE-wide`, 8K timing, the final shutter stills and controls sheets, legacy regression, tests, the report and the bundle.

**Results.**
- **Coverage.** The ±5/±9 window drops the worst error, against ±10/±15, from 0.437 to 0.000049 (3 seeds × 7 times, both channels). It costs 14.6 ms more field time per 4096² frame. Adopted.
- **Share.** f = 0.30: the intermittent part carries 32% of radiance and 63–68% of the brightest 1% (close and face-on). 0.40 lets crossings dominate.
- **Flux.** Annular residual is 1.6–3.0% rms. A held-out radial correction made two of three seeds worse, so the static calibration is kept.
- **Glitter.** Spatial, not temporal. 2×2 supersampling changes the distant disk by p99 22 codes at f = 0.30, against 15 at f = 0; point and shutter distant clips are identical.
- **Palette.** P35 is chosen: golden cores, a warm body, no copper.
- **Temporal.** On the film clock, 4 samples converge (0.17% p99 at 14 r_g). The strong-field pose needs 16 (17% → 1.4%). Clip-level flicker barely differs. Schedule: below 5 r_g from 218 s.
- **8K.** 4096² is sufficient (2048²/4096² differ by at most 0.93 codes mean). Perspective and panorama agree. A tagged 360° headset clip is included.
- **Long-term.** Stationary; Ω 0.994–1.003 in both channels; intermittent mean 6% rms; replay identical.
- **Performance.** 8K equirectangular GPU frame 183 ms; with a 4-sample shutter, about 1.05 s per frame end to end (excluding H.264). Estimated about 8 h for the five-minute 60 FPS film with the schedule.

**Verification.** 59 tests pass with OpenGL. Legacy is pixel-identical at nine presets.

**Artifacts.**
- [Report](docs/DISK-01-09.md)
- `renders/refinements/DISK-01/09/review-bundle/README.md`
- `renders/refinements/DISK-01/09/independent-review.zip`: 166 files, 72.4 MiB

**Open questions for review:**
- whether D09 is accepted for I1;
- f and P35;
- 16-sample strong-field sampling;
- the glitter fix.

**Next authorized action:** none. Await the independent review decision.


### DISK-01 / 09 review decision and / 10 authorization · 2026-12-08

**Decision.** The independent reviewer accepted iteration 09 and approved D09 as the accretion-disk release candidate:
- `O-BE-wide` at 4096²;
- mapping E with f = 0.30 and temperature exponent 0.25;
- `amber35`, the T2 wide shoulder, −0.5 EV;
- 60 FPS with a 180° shutter, 4 temporal samples in ordinary passages and 16 in the strongly lensed passage, with the gradual transition.

The reviewer agrees with the morphology, emission-share and palette decisions and saw the full frames, native crops, sweeps, palette and supersampling comparisons and selected motion. **D09 is not yet the production default.**

**Iteration 10 authorization: production integration, sampling correctness, final acceptance.**
1. **Production renderer.** Integrate D09 into an offline rendering pipeline as a named, overridable preset covering field, emission, palette, display, spatial and temporal sampling, shutter and frame rate. No duplicated logic, no silent default change.
2. **Production shutter.** Deterministic centred stratified sub-frames with camera and disk time evaluated per sub-frame. Scene-linear float accumulation with display applied once. Configurable angle, count and adaptive schedule, for perspective and equirectangular. Explicit handling of film boundaries and cuts. Equivalence with the review tool. Trajectory and clock unchanged.
3. **Spatial sampling.**
   - S0: point-sampled control.
   - S1: 2×2 stratified supersampling with the field reused across sub-pixels, no 16K buffer, correct wrapping.
   - S2: a higher-sample reference.
   - S3: anisotropic footprint filtering as an alternative, rejected if complex or erroneous.
   - S4: adaptive sampling only if justified.
   - Acceptance: less glitter, coherent filaments kept, no global blur or radiance loss, stable under motion, correct wrapping, no visible transitions, acceptable memory, with stars, thin lensed structure and the disk all evaluated.
4. **Field reuse.** R0 exact control, R1 midpoint reuse, R2 endpoint interpolation, R3 adaptive if warranted. Validate both channels, worst errors, renewal, strong field, both clocks and several seeds. Adopt only if acceptable; exact regeneration stays a reference mode.
5. **Combined.** Spatial inside temporal, the field reused across spatial rays, correct weights, post-processing once, deterministic order, adequate precision, bounded 8K memory on 4 GB, watchdog untouched.
6. **Segments and VR.** Production-path film-clock segments: distant, intermediate, close, 14 r_g, strong field, photon sphere, late trajectory, interior-aft. 8K equirectangular outputs, before and after the spatial fix. Tagged monoscopic 360° clips at high resolution plus a compatibility preview, validated with ffprobe and spherical metadata inspection, without claiming a headset test.
7. **Performance.** End-to-end throughput by phase, with real encoder capability tests, board and system memory, a sustained run, and five- and ten-minute estimates.
8. **Reproducibility.** Single frames, resume, segments, identical replays, exact timestamps, stable schedules, stored metadata.
9. **Documentation, tests and deliverables.** Scientific status of every component. Full regression, legacy pixel identity, production/tool agreement. `docs/DISK-01-10.md`, a review ZIP and an acceptance checklist. No full five-minute 8K film.

Stop for independent review before promoting D09 to the production default, I2 or Phase 6.

**Execution.** Work continues on branch `disk-01-iteration-10`, created from the iteration 09 tip (c37f402).

### DISK-01 / 10 results: production integration and recommended preset D09-S1-R3 · 2026-12-08

**Work.** Branch `disk-01-iteration-10`, from c37f402. All measurements on the RTX 3050 with `GL_RENDERER` checked. No default changed; legacy pixel-identical.

**Decisions.**
- **Production renderer.** `cosmic_engine/offline.py` drives the preview's own shaders, field and display, adding:
  - presets and typed overrides;
  - the shutter (deterministic centred strata; camera, observer and disk time per sub-frame; float32 accumulation; display once; 4 → 8 → 16 schedule);
  - shot-bounded exposures;
  - S1;
  - R3;
  - resumable PNG or streamed, spherically tagged video (`cosmic_engine/media.py`).

  The CLI requires `--preset`. D09 renders are pixel-identical to the accepted iteration 09 stills and to the review shutter.
- **Spatial.** S1 (2×2) adopted:
  - 8K p99 error against 8×8 falls from 5.3–11.4 codes to 1.0–4.1;
  - S0's radiance loss (up to 0.9%) disappears;
  - flicker against a 4×4 reference falls by 23–48%.

  S3 rejected (most error is geometric: stars, thin arcs, edges). S4 not justified.
- **Field reuse.** R3 adopted (1–3 fields per frame; worst pixel 3 codes at 14 r_g; exact on the diagnostic clock). R2 rejected (cannot follow renewal). Exact regeneration kept as the reference.
- **Alternatives measured and not adopted:**
  - R1 alone (worst 6–9 codes on the film clock);
  - 4×4 (available for hero shots);
  - SVT-AV1 (360° playback support not assessed).

**Evidence** (`renders/refinements/DISK-01/10/`):
- `spatial/`, `reuse/`, `flicker/`;
- `segments/`: nine passages at 1080p and six at 8K equirectangular, D09 against `D09-S1-R3`, comparison clips, and four tagged reels (8K HEVC level 6.1 at 73 Mb/s, 4K H.264 level 5.2 at 16 Mb/s; V1 and V2 spherical metadata; BT.709);
- `performance/`, `checks/`.

**Performance.**
- **8K end to end:**
  - `D09-S1-R3`: 1.6 s per frame with 4 samples, 3.9–4.2 s with 16;
  - D09: 1.2 s and 3.6–3.7 s.
- **1080p:** `D09-S1-R3` takes 0.25–0.53 s against D09's 0.57–2.41 s.
- **Estimates:** the five-minute film takes 11.8 h at 8K and 2.3 h at 1080p; ten minutes takes 22.5 h at 8K.
- **Memory:** the board peaks at 1287 MiB; host needs are in the open issues below.
- **Encoders:** libx265 at 8K and libx264 outpace the renderer. NVENC is unavailable because FFmpeg 9.1 needs NVENC API 13.1 and driver 576.28 provides 13.0. The driver was not changed.
- **Stability:** 67 minutes of continuous 8K rendering with no thermal drift and no driver events.

**Verification.**
- 86 tests pass with OpenGL; legacy pixel-identical at nine presets.
- Replays, single frames and resumed segments are identical.
- The schedule steps are invisible: 0.10 codes of mean brightness.

**Open issues.**
- No headset viewing by a person.
- Residual shimmer on the photon ring and the lensed stars next to it (both presets).
- The rarest flicker extremes are only partly reduced by 2×2.
- At 8K, S1 costs more than R3 saves. Space–time stratification and direct accumulation are unvalidated optimizations.
- Host resources: the 8K encoders need 2.5–8 GB of RAM; with other applications open, the pagefile grew and free disk fell to 4.2 GB.

**Owner feedback.** None yet.

**Next authorized action.** Independent review of `independent-review.zip` (plus `headset-8k.zip`). Stop before making D09 the production default, I2 or Phase 6.

## 2026-12-08 · LENS-01/01 opened

Owner accepted iteration 10 and authorized I2. Source checkpoint 9d819d2; RTX 3050 standalone OpenGL device verified. Next: independent orbit and image diagnostics.

**LENS-01/01 numerical and production checkpoint.** The independent PG tetrad and first-integral quadrature are in tools/lens01_reference.py. The actual thin-surface shader was instrumented separately. All 5,400 ordinary directions agreed on fate. The largest sky-boundary displacement over 24 observer/radius combinations was 0.000178 degrees. Rare high-order intersections and escape directions fail much closer to the critical direction. Native matched 1080p and 8K production frames and phase timings were captured; all nine legacy presets and four exact D09 controls reproduced. See renders/refinements/LENS-01/01. Next: localize the critical errors, finish optical and temporal maps, package independent review.

**LENS-01/01 optics and motion checkpoint.** Matched full-sky and perspective diagnostic scenes, an 8K-footprint test, 210 diagnostic film-clock frames and a 60-frame D09 horizon segment are recorded. Narrow-ring positions on 117 meridian probes distinguish source-coordinate error from observer-image displacement. Hermite interpolation at the local state contributed at most 0.00000160 r_g on those probes. Equal disk coordinates gave identical broad and intermittent channels on the accepted field. The centered-state experiment resolves the static tangent stall but worsens some higher-order coordinates. The offline R3 archived frame reproduced pixel for pixel. Next: assemble comparisons and independent-review report.

## 2026-12-08 · LENS-01/01 delivered

**Handoff.** A Codex session began the audit and recorded the two checkpoints above. At the owner's request ("Finish it here"), Claude Code committed that work as `19dbfbc` on the new branch `lens-01-iteration-01` and completed the iteration.

**Objective.** Establish the accuracy and limits of the existing Schwarzschild ray tracer before changing anything (brief in requirements.md).

**Approach.**
- An independent float64 conserved-quantity quadrature (`tools/lens01_reference.py`), cross-checked by an order-12 Taylor ODE to within 2×10⁻⁵°.
- GPU probes of the real `lensed_scene`, compiled separately with output instrumentation only.
- Controls by text substitution in temporary shader copies; the repository shaders were never edited.

**Results.**
- **Ordinary rays:** 5,400 rays at 24 observer states; escape p99 0.0007°, max 0.015°; 0 fate errors.
- **Shadow radius:** within 0.00018°.
- **Disk images:** orders 1–4 within 0.00014°; Hermite interpolation ≤ 1.6×10⁻⁶ r_g.
- **Observer frame:** tetrad and frequencies match the independent formulation to 4×10⁻¹³.
- **Interior:** continuous through the horizon; white-hole and second-exterior directions excluded.
- **Maps:** 4.7 M rays with 0 unresolved, 0 invalid and 0 fate errors.
- **Near-critical band** (`tools/lens01_band.py`): errors above 1 px only within about 10⁻³ rad. At 3×10⁻³ rad the worst is 0.26 px.
- **Cause near critical:** float32 rounding amplified by the logarithmic sensitivity; halving the step and doubling the budget do not help.
- **8K critical patch:** geodesic error ≤ 1 code against footprint sampling error of 77–119 codes (p99).

**Optics** (`tools/lens01_optics.py`):
- The blue glow is g³: 20–26× within 4° of the critical curve at the photon sphere, as predicted by theory g.
- Lensing alone conserves surface brightness.
- The colour comes from the RGB hue approximation.
- The g = 4 cap binds only inside the horizon, by at most 11%.
- Stars become arcs through genuine lensing, with radial compression up to 1,100×.

**Rejected.** The centred-variable trial (w = u − ⅓) fixes a diagnostic-only stall at a static observer on the photon sphere, but worsens near-critical errors. Its effect on production frames is at most 1 code at 8K.

**Validation.**
- 95 tests pass with OpenGL; 73 pass and 22 are skipped without it.
- Nine legacy presets and the accepted D09 stills and equirect frames are pixel-identical.
- The R3 replay is identical.
- The equirect seam differs by at most 1 code.
- The production horizon crossing is continuous.

**Artifacts.** `renders/refinements/LENS-01/01/` and `independent-review.zip`.

**Open issues.**
- The sky and star filter uses the unlensed footprint.
- The static preview applies no frequency shift.
- The hue tint and g cap are presentation choices pending I5.
- Emission time is simultaneous.

**Owner feedback.** None yet.

**Next authorized action.** Independent review. Proposed next: LENS-01/02, a lensed pixel footprint. I3, Phase 6 and any default change await approval.

## 2026-12-08 · LENS-01/02 in progress (checkpoint)

**Decision recorded.** Independent review accepted LENS-01/01. The RK4 solver is retained unchanged; the centred-variable solver is rejected (DECISIONS.md). The LENS-01/02 brief is logged verbatim in requirements.md. Work is on `lens-01-iteration-02`.

**Done so far.**
- **Research.** Read DNGR (James et al. 2015) §2.2 and Appendix A.3.1, and Igehy 1999 §3.1.1 with the dt/dx addendum.
  - DNGR treats stars as point sources collected by a beam about two pixels wide. Magnification comes from the beam's change in solid angle, so images do not stretch. It quotes a 2% phase flicker target, and multiple beams per pixel where the beam is nonlinear.
  - Igehy: a first-order footprint parallelogram; edges still need supersampling.
- **Audit.** The production footprint is an isotropic observer-frame scalar, taken from derivatives in uniform control flow. It is not transported through the lens. Stars are filtered with it; the band, galaxies and dust are point-sampled. The disk uses the estimate pixel × r_obs / incidence.
- **Experimental mode (non-default).** `lens_footprint` in `cosmic_engine/shaders/lens_footprint.glsl` and `cosmic_engine/lens.py`:
  - integrated sensitivity w″ = (6u − 1)w beside the accepted RK4;
  - the symmetric Jacobian diag(Φ′, sin Φ / sin α);
  - box-filtered diffuse sky;
  - point stars through the mapped observer PSF, with a cell walk and mean-radiance remainder;
  - log-linear strata near the critical curve, integrated along the map;
  - the captured sliver from C(r).
  With the mode off, the config digests and the shader are unchanged. Checkpoint commit `592683b`.
- **References.**
  - CPU lens-map tables: Φ within 3×10⁻⁶ rad and Φ′ within 0.1% for Δ ≥ 10⁻⁹ rad.
  - A catalogue replica matches the GPU stars exactly.
  - Converged diffuse-pixel references by integrating in Φ; their own uncertainty is ≤ 0.04% at p99.
- **Validation.**
  - F2 is accurate to 10⁻⁵ relative far from the critical curve and 1% at 10⁻⁴ rad. The 1/Δ asymptote is better within 10⁻⁴ rad, so the anchor blends to it there.
  - Neighbouring rays (F1) fail within about one pixel of the curve.
  - The GPU's acos is accurate only to 6.7×10⁻⁵ rad, so the critical angle now uses atan2.
- **Patch result (diffuse sky).** Near and on the critical curve, p95 relative error is 10–70% for production S1 and 0.07–1.2% for the lens mode at S1. That matches F0 at 16×16 to 32×32, and 32×32 is itself not converged on the critical row.
- **Disk.** The production disk footprint estimate is 20–200× too small for second-order images.

**Next.** Star flux tests, the disk decision, native 8K frames, reference-based flicker, motion, performance, regression, report and bundle.

**LENS-01/02 checkpoint (later the same day).**
- **Accuracy fixes.**
  - The critical angle uses atan2: the RTX 3050's acos errs by up to 6.7×10⁻⁵ rad.
  - Near-critical strata integrate the diffuse sky along the log map: the map is self-similar, so linear strata never converged.
  - The linear-footprint limit is now a 3% slope change, after a galaxy core 3.5 px from the curve showed a 5% error at 10%.
  - Caustics use only a floor on the tangential factor.
- **Performance fix.** The sky is evaluated once, after the orbit loop. Per 8K pass this went from 209–1,369 ms (one draw stopped the GPU, nvlddmkm 153) to 79–105 ms, against 43–47 ms in production. Lens-mode passes are drawn in 16 bands, each under 13 ms.
- **Final patch study (diffuse sky).** Critical rows: lens point S1 p95 0.09–0.40% and max 0.23–4.3%, against production S1 at 17–70% and 43–429%, and production 32×32 at up to 99%. Energy bias ≤ 0.04%. The uniform sky is exact: 1 visible, 0 captured, 0.5 straddling.
- **Stars (pre-final run).** At Einstein-ring caustics the point stars keep flux within 2–4% of μF, sub-pixel phase spread at most 0.7%, and PSF size. Production S1 swings 82–220% (median) and draws 2-pixel arcs.
- **Commits.** `592683b`, `e608e1b`, `1acb903`, `946991e`.
- **Still running.** Final stars, 8K frames, flicker and motion; then regression, report and bundle.

**LENS-01/02 resumed, 2026-12-08.** The distant 8K render had completed all five images but failed to serialize NumPy integer crop coordinates. The frame tool now emits native Python coordinates and atomically replaces its metrics file. The RTX 3050 retry is under way. The star and five-view flicker runs had already finished. On all five motion views the point-star mode lowers the 99th percentile of frame-change error, but increases the 99.9th percentile. The latter is concentrated on a narrow arc and shared by the finite-star variant. This is a review issue; a separate source-isolation test is in progress.

**RTX regression and analytic-source checkpoint.** All nine legacy images, four D09 reference comparisons and archived D09-S1-R3 frame 10888 reproduce exactly. Experimental replays, single frames and resumed output agree. At the panorama seam the eight-column maximum difference after a half-turn is one display code. The GPU-enabled suite reported 104 passes and two FFmpeg-dependent skips. The diagnostic sources now include an inclined uniform-sky boundary, an analytic gradient, a wave, a thin emitting ribbon and a four-order narrow-ring cut. Axis-aligned half coverage passes; the rotated single-sample uniform box differs from its analytic area by at most 0.00858. Outputs are in source-controls.json and checks/. An NVIDIA event 153 coincided with overlapping captures. Remaining captures run serially, one state and method per process; dense controls can use padded native-resolution regions.

## 2026-12-08 · LENS-01/02 delivered

**Collaboration.** While this session was paused (usage limit), a Codex session continued in the same checkout. It added the isolated 8K capture tool, the analytic source controls and the flicker-tail isolation, reran the regression suite (104 passed, 2 FFmpeg skips), and captured six 8K states. Its last capture loop was allowed to finish before this session resumed GPU work, with no overlapping GPU runs afterwards.

**Defect found from Codex's isolation.** The near-critical strata normalised the log map by |delta| with no floor, so a sample whose float32 angle equals the critical angle produced NaN. The HDR clamp turned it into 60000/64 = 937.5, the flicker tail on a narrow arc. Fix: a 1e-7 rad floor (float32's angular resolution) on both scales (`756c62d`). Stress test: 0 non-finite in 201 million samples. Uniform sky, replay, seam, 8K captures, flicker and motion clips were rerun on the fixed shader (`tools/lens02_rerun.sh`).

**Results (final).**
- Critical rows: p95 0.09–0.40%.
- Analytic sources: within 0.0001–0.0028.
- Stars: at most 0.7% phase spread at caustics.
- 8K critical-curve p99: 8–11 codes, against 19–40 for production.
- Flicker p99.9: 13–32 codes, against 39–69 for production.
- Regression: all pixel-identical with the mode off.

**Open.**
- The tiled 8x8 dense controls of the lens modes show a white band in the outer 7 rows and columns of the frame. This is capture-tool only; pole and seam were measured with an 8-px margin.
- The finite-star variant's own 8x8 control was not captured.
- The disk footprint is unchanged.

**Owner feedback.** None yet. **Next authorized action.** Independent review.

## 2026-12-08 · LENS-01/02 accepted, LENS-01/03 opened

**Owner feedback (independent review).** LENS-01/02 accepted. The reviewer inspected the spherical comparisons, the native 8K crops and all five decoded motion clips; the visual results support the point-star model. Adopted as the development comparison configuration: D09-S1-R3, `lens_footprint="point"`, the existing RK4 solver, integrated radial sensitivity, Schwarzschild tangential Jacobian, near-critical log-linear map, lens-aware diffuse sky and unresolved point stars, with the existing sampling schedule. The finite-star variant stays an experimental reference. Keep the interactive default; keep mode off pixel-identical; do not reopen D09.

**Next authorized action.** LENS-01/03 (brief in requirements.md), on branch `lens-01-iteration-03` from `f842962`. The handover files DECISION_LOG.md and CURRENT_STATE.md that the brief names are in the parent folder (`vr_vids/`), next to the repository, and PROJECT_CONTEXT.md is untracked at the repository root.

## 2026-12-09 · LENS-01/03 in progress (checkpoint)

**Done (branch `lens-01-iteration-03`).**
- `727c30e` 02 acceptance recorded, brief logged.
- `d17fa04` Capture artefact fixed. Undrawn pixels kept the constructor frame: 60000 in lens modes, since there is no camera at r = 0. The panorama bloom reads across the seam and poles. Now the target is cleared and halos wrap. Tiled windows equal full-frame controls (0 px differ; the old tiling was off by up to 255 codes).
- `db6739b` Disk footprint implementation, `lens_disk` modes, off by default. Mode off and lens-point are pixel-identical to the DISK-01/10 and LENS-01/02 archives (frame 10888).
  - Analytic Jacobian, checked against float64 quadrature differences:
    - first order: max 2.7e-5;
    - second order: p95 ≤ 6e-4;
    - third order: max 1.3e-3.
  - float32 neighbouring rays are noisier: 1e-2 at 0.01 px, and up to 44% at 1 px on second order.
  - kappa_alpha matches the measured curvature (median ratio 1.0, log correlation 1.00 for second order).
- References A–H at 7 states (`tools/lens03_references.py`).
  - Second-order p95 error on full D09: production 78–640%. With line-emission: 2–160%; 6–16% where linear.
  - Raw-channel filtering biases second-order means by −3 to −9%; per-tap emission by about −1%; prefiltered radiance by about 0%.
  - Edge ramps must be box-averaged over the footprint's radial extent. Widening production's smoothstep by the corrected width was wrong for large footprints; that ablation is `grad-smooth`.

**Next.**
1. Rerun the references with the two-pass emulation on the line-emission base.
2. Compositing (`tools/lens03_compositing.py`), star audit (`tools/lens03_stars.py`).
3. 8K frames (`tools/lens03_frames.py`), cost (`tools/lens03_cost.py`), flicker and motion (`tools/lens03_flicker.py`, `tools/lens03_motion.py`).
4. Regression (`tools/lens03_checks.py`), the report and the ZIP.

**Uncommitted.** P2 single fetch in `flow_emission` (LENS_DISK only), lens-sky support in `tools/lens03_disk.py`, and the new tools.

## 2026-12-09 · LENS-01/03 delivered

**Scope.** The LENS-01/03 brief (requirements.md): lensed disk footprints, boundary integration and production efficiency.

**Done.**
- Every brief section has a numbered section in `docs/LENS-01-03.md`.
- Tools `tools/lens03_*.py`, tests `tests/test_lens03.py`, artefacts in `renders/refinements/LENS-01/03/`.
- Records updated: PHYSICS, BENCHMARKS, DECISIONS, PROJECT_STATUS, ROADMAP, README and requirements.
- Handover files updated: `../DECISION_LOG.md`, `../CURRENT_STATE.md` and `PROJECT_CONTEXT.md`.

**Decisions taken during the iteration** (all experimental, for review):
- box-averaged edges instead of production's ramp form (which failed on large footprints);
- per-tap emission instead of raw-channel filtering;
- second-pass threshold κ > 0.03 plus inner-edge straddling, 4 × 4 sub-samples;
- prefiltered radiance not adopted;
- single-pass dense controls for the candidate (equivalent at 1/8-pixel footprints; avoids the risky path).

**Incidents.**
- Three nvlddmkm 153 resets (01:45, 01:51, 01:56 on 2026-12-09) in single-process 8K runs.
- One 8K run stopped when C: filled (page-file growth).

Both were mitigated as recorded in the report, section 13.

**Owner feedback.** None yet. **Next authorized action.** Independent review.

## 2026-12-09 · RING-01/01 in progress (checkpoint)

**Committed.**
- `e9db140`: I2 acceptance recorded, brief logged.
- `6997540`: `ring_view` image-order diagnostic views (per-crossing disk light, sky, stars, diffuse, fate, critical curve, order map). The parts sum to the normal image (1e-4).
- `49de56f`: the construction frame had non-finite rays from a zero camera basis; fixed.
- `27c2894`: exact trapezoid inner-edge coverage mode; study tools.

**Results so far.**
- **Shadow:** 0 misclassified rays of about 2M per state for 9 falling and 4 static observers. Coverage error p99 is 0.4%; the shutter smear is at most 0.15 px at 8K.
- **Float64 image geometry:** successive separations from the critical curve shrink by e^-pi = 0.0432 from order 3 on, at every radius including the interior.
- **Image widths at 8K:** order 2 is resolved (3–20 px); order 3 is unresolved (0.13–0.43 px wide); order 4 is negligible.
- **Flux by order (economical, 4K equirectangular):** order 3 is at most 2% of total flux, orders 4+ at most 0.03%; near and inside the horizon order 2 carries 33–38%.
- **Bloom:** it widens the display ring to 3.3–5.2 degrees half-maximum at and inside the horizon, against 0.26–0.6 without bloom.

**Running (chain3):** flicker with image-order masks (the first attempt mislabelled sky as order 5+ and was restarted), motion, the anisotropic third-order references, edge coverage, the per-pixel 8K study with sheets, and the point-strip 8K validation.

## 2026-12-09 · RING-01/01 delivered

**Scope.** The RING-01/01 brief (requirements.md): shadow geometry, higher-order images and photon-ring convergence.

**Done.** `docs/RING-01-01.md` (sections 0–18), tools `tools/ring01_*.py`, tests `tests/test_ring01.py`, artefacts in `renders/refinements/RING-01/01/`. Records and handover files updated.

**Decisions taken during the iteration** (experimental, for review):
- diagnostic views by geometric crossing index, with the light each crossing contributes;
- anisotropic dense references for third order;
- the exact trapezoid edge as an optional mode, not swapped in;
- κ-adaptive subdivision proposed for I10, not built (divergence in the current second pass).

**Incidents.**
- The flicker masks first mislabelled sky as order 5+; fixed and rerun.
- Dense reference patches exceeded the texture size limit; they now render in column groups.
- No driver resets.

**Owner feedback.** None yet. **Next authorized action.** Independent review.

## 2026-12-09 · Repository published to GitHub

**Decision.** At the owner's request, a remote was added: `origin`, https://github.com/tarun0409/black-hole-vr.git, a public repository that was empty. All 17 branches and the tag `phase5-baseline` were pushed as they were. Previously all commits had stayed local.

**Checks before the push.**
- The history is linear; every branch is an ancestor of `ring-01-iteration-01`.
- 204 tracked files; about 530 KB packed.
- No keys, tokens, `.env` files, media or machine paths were tracked.

**Owner decisions.**
- Push to the public repository as is. The owner was told that the personal author email on 49 commits, and the briefs and review notes, become public.
- `main` stays at DISK-01/04 (`ea2fac5`).
- `PROJECT_CONTEXT.md` stays untracked.

**Access.** HTTPS through the saved Git Credential Manager sign-in. No SSH key is registered with GitHub.

**Kept local.** `renders/` (8.2 GB, git-ignored) and the review ZIPs; GitHub refuses files over 100 MB in git. The handover files in the parent folder are outside the repository.

**Verification.** `git ls-remote` matched every local branch and the tag.

**Next authorized action.** Unchanged: independent review of RING-01/01. Push only on the owner's request.

## 2026-12-09 · RING-01/01 accepted as an audit; RING-01/02 opened

**Owner and reviewer decision** (the RING-01 / 02 brief, section 1): RING-01/01 is accepted as a scientific and numerical audit. The accepted items are listed in Where to resume.
- **Preferred developmental configurations:** the exact-edge modes, economical `point-strip` + `line-emission-exact` and quality `point-strip` + `line-emission-x-exact`, after combined regression validation. Predecessors are kept for regression.
- **Disagreement:** the reviewer disagrees with deferring third-order integration entirely to I10. Iteration 02 must build references whose uncertainty is below the measured errors and investigate accurate integration:
  - R1: adaptive observer-plane integration;
  - R2: boundary-aware interval integration;
  - R3: change of variable;
  - R4: κ-adaptive subdivision.
- **Also required:** fourth and higher orders, worst-case pixels, the 1 r_g mechanism, critical-curve flicker attribution, exact-edge validation, and documentation corrections (crossing index vs image order; "photon-sphere vicinity" for 3.1 r_g).

**Work started.** Branch `ring-01-iteration-02` from `7dcd236`.

## 2026-12-09 · RING-01/02 delivered

**Scope.** Higher-order radiance integration and convergence (the RING-01/02 brief).

**Done.** `docs/RING-01-02.md`, `tools/ring02_*.py`, `tests/test_ring02.py`, `cosmic_engine/data/ring_graded.json`, the graded modes. Artefacts in `renders/refinements/RING-01/02/`.

**Decisions taken during the iteration (experimental, for review):**
- detection by geometry (reach table);
- graded budget 32 × 2 per S1 sample (64 × 4 measured as the fine option);
- the sky integrated once per graded sample (re-integrating it per sub-sample made frames about 20× slower);
- the 8K second pass drawn in finer bands.

**Rejected:** uniform κ-adaptive subdivision; smaller RK4 steps; compensated summation; integrated approximations for crossings ≥ 5.

**Incidents.**
- A worker out-of-memory error (chunked).
- A main-process texture-switch bottleneck (batched).
- Adaptive cubature not terminating at the critical point (documented as a finding).
- No driver resets.

**Owner feedback.** None yet. **Next authorized action.** Independent review.

## 2026-12-09 · RING-01/03 in progress (checkpoint)

**Implemented (commits `ac4497e`, `09dde44`, `f38c7f7`):**
- **The table.** A float64 closed-form orbit table: u, ∂u/∂φ, ∂u/∂l and ∂²u/∂l² over l = ln(α_c − α) for escaping rays.
  - **Layout:** a plain block for the incoming leg and a sheared block, y = φ + l, for the departing leg.
  - **Lookup:** bilinear, in float32 arithmetic.
  - **Precision of δ:** δ comes from the graded strip's own critical distance, so there is no α − α_c cancellation.
- **H3 modes.** `line-emission-xgt-exact` (32 × 2 per S1 sample), `-xgt-fine-exact` (64 × 4), `-xgt-q-exact` (32 × 8) and `-xgt-qq-exact` (64 × 16) take every crossing of an escaping graded sub-sample from the table.
- **H1 and H2** (`-xgt4-exact`, `-xgt34-exact`) are kept for comparison.
- **Tables per frame.** Each frame's tables are built in six processes, deterministically, and cached by (radius, parameters).

**Bug found and fixed.** The D09 field binds its record and index textures to units 4–12 after the camera setup. In the renderer this overwrote the table at units 10/11, so the graded pixels of every table mode lost their disk light at 8K: up to 250 codes, flux −5% to −18%. The harness was unaffected, because it binds the table last.
- **Fix:** the table moved to units 13/14, and a test guards the unit.
- **Evidence kept:** the affected outputs are in `renders/refinements/RING-01/03/frames/superseded-unit-clash/`.

**Measured so far:**
- **Lookup accuracy:** within 0.11 texel p95 and 0.22 max for crossings 1–7 at eleven radii, with no termination disagreements.
- **Reach coverage:** a 9–11% margin at 240 radii.
- **Harness convergence:**
  - at a fixed budget the table is neutral outside the horizon;
  - inside the horizon and at the film end it removes the geometric error;
  - the remaining error is sampling across ψ, and 128 × 32 (`xgt-qq`) gives ≤ 2 codes and p99 ≤ 1 at all seven states.
- **8K graded band, worst pixel:**
  - film end: `xg` 26 codes against `xgt` 3.4;
  - `xgt-qq` gives 2.2–5.0 codes, with p99 1.2–1.6.
- **8K pixels outside the band:** ordinary-sampler edges at 9–17 px from the curve reach 8–25 codes in every mode. These are outside RING-01/03's scope and will be reported.
- **Regression so far:**
  - the table-off modes (`final-exact`, `xg`) are bit-identical to RING-01/02's 8K crops;
  - CPU tests: 115 passed, 31 skipped.

**Next:** temporal strips, per-crossing 8K, the GL suite, the 1080p and sustained benchmarks, then the report and ZIP. Stop for review.

## 2026-12-10 · RING-01/03 delivered

**Objective.** Replace float32 RK4 geometry in the graded higher-order band with a float64 orbit table, then repeat RING-01/02's convergence, 8K and temporal experiments (brief in requirements.md).

**Implemented:**
- `cosmic_engine/orbit_table.py`;
- the H3 table modes `line-emission-xgt-exact`, `-xgt-fine-exact`, `-xgt-q-exact` and `-xgt-qq-exact`;
- the H1/H2 comparison modes;
- parallel per-frame builds and caching;
- texture units 13/14;
- the invalid-radius guard.

**Tools:** `tools/ring03_*.py`. **Tests:** `tests/test_ring03.py`.

**Results** (docs/RING-01-03.md):
- **Table accuracy:** 0.11 texel p95 for crossings 1–7 at eleven radii. du/dα is accurate to 10⁻⁵ at crossings 2–5; d²u/dα² is unreliable at crossings 1, 6 and 7.
- **H3 against H1/H2:** H3 is best; H1/H2 make 1 r_g worse.
- **Sampling, not geometry, remains.** With exact geometry the remaining error is sampling, mostly across ψ. `xgt-qq` meets ≤ 2 codes and p99 ≤ 1 in the harness at seven states.
- **8K graded band:**
  - `xgt-qq` 2.2–5.0 codes, against `xg` 3.8–26;
  - film end: 26 → 3.4 codes with `xgt`;
  - crossing 3 within 0.2% flux and ≤ 5% p95, crossing 4 within 1.6%, no missing pixels.
- **Temporal, full D09:** ≤ 3.9 codes with the table, 0.6–1.5 with `xgt-qq`. RK4 reached 11.3; its crossing-5+ flicker of up to 40 codes falls to about 4.
- **The 1 r_g crossing-4 temporal outlier** is a 27% error on 0.3% of one pixel's light at crossing 3's disk edge, 0.00 codes in the composite.
- **Cost:** `xgt` costs 0.87–0.97× `xg` warm, plus 7.7–31 s of table builds per frame. `xgt-qq` costs 1.4–4.2× `xg`.
- **Latency bound:** at 1080p the graded pass takes 50–83% of its 8K time, because each fragment works through its sub-samples serially (an I10 matter).

**Bug fixed.** The D09 field textures overwrote the table units. The affected outputs are kept in `frames/superseded-unit-clash/`.

**Interruption.** A clean OS restart at 23:02 on 2026-12-09 interrupted the temporal strips. They were resumed for the remaining states; no driver resets occurred.

**Open for review:**
- crossing 5+ at native 8K: slow per-pixel convergence and a +20% excess at the film end (0.002% of the crop's light, ≤ 1.4 codes), cause not established;
- the 60 r_g tangential deficit;
- the curvature channel at crossings 1, 6 and 7;
- ordinary-sampler edge pixels outside the band.

**Regression:**
- nine legacy presets, the D09 archives and the stills pixel-identical;
- table-off modes bit-identical to RING-01/02;
- replay, resume, seam, poles and finite checks pass;
- CPU 116 passed (31 skipped); with OpenGL 146 passed.

**Next:** independent review. Stop before I4 or Phase 6.

## 2026-12-10 · RING-01/03 sent for independent review

**Owner decision.** Send RING-01/03 for independent review now, with the crossing-5+ finding at native 8K left open, rather than investigating it first. The finding is a +20% excess at the film end, 0.002% of the crop's light and ≤ 1.4 codes, with its cause not established; the report lists it as open (docs/RING-01-03.md, section 21, item 3).

**Next:** await the review decision. Stop before I4 or Phase 6.

## 2026-12-10 · RING-01/03 accepted; SKY-01/01 opened

**Independent review.** RING-01/03 is accepted, and I3 is complete within the current scope, with documented residual limitations.
- **Preferred configurations** on D09-S1-R3 + `point-strip`:
  - economical experiments: `line-emission-exact`;
  - development: `line-emission-xgt-exact`;
  - quality reference: `line-emission-xgt-qq-exact` (not yet the final production configuration).
- **Carried forward:** crossing 5+ at 8K (per-pixel 44–101%, about 20% excess at the film end), the unexplained harness–production discrepancy, distant tangential sampling, the second-derivative channel, ordinary edge errors of 5–25 codes, full-film temporal convergence, no orbit-table clip, and headset validation pending.
- **The crossing-5+ issue** stays open for I10, with a reproducible failing case preserved.
- **No further broad photon-ring iteration.**

**Next.** SKY-01/01 begins on `sky-01-iteration-01`, with the brief logged verbatim in requirements.md.

## 2026-12-10 · SKY-01/01 delivered

**Objective.** Begin I4: a credible astronomical background for the full-sphere experience (brief in requirements.md).

**Done.**
- **Records.** The RING-01/03 acceptance and its limitations are recorded.
- **I10 failing case.** The crossing-5+ case is preserved with a bit-exact check (`tools/i10_cross5_case.py`).
- **Audit of S0.** An exact numpy port of its star layers shows lattice bullseyes, a narrow brightness range, uncorrelated colours and near-field dust.
- **Research.** Count anchors and licences: Gaia free with credit (commercial terms unconfirmed), ESA CC BY-SA 3.0 IGO, ESO CC BY 4.0, NASA generally free of US copyright.
- **Environment.** A fictional disk galaxy seen from inside its disk, built procedurally.
- **SKY-01** (`cosmic_engine/sky_model.py`, `sky_catalogue.py`, `shaders/sky_catalogue.glsl`; experimental `sky_model=sky01`, default S0 unchanged):
  - twelve stellar types, thin and thick disk, halo, bulge and 3D clumpy dust;
  - 1.06 M stars to V = 11, with the unresolved light from the same model;
  - an equi-angular cube index and flux-normalised kernels mapped by the lens Jacobian;
  - a spatially varying mean map;
  - two extended galaxies.

**Validation.**
- **Counts** match the anchors.
- **Flux** is conserved to 0.03%.
- **Lensed magnification** is within 0.15% of the float64 closed form at three states, with the disk occulting correctly.
- **Compositing.** At disk edges the per-pixel transmitted-sky error is 12–39% p95, but invisible (≤ 2.3 codes); whole fields are unbiased.
- **No artefacts** in arbitrary directions, seams or poles.
- **Cost:** 8K frames 5–15% faster than S0; 121 MB of textures.
- **Regression:** the presets, archives, stills, replay, resume, seam and finite checks all pass. CPU 124 passed (33 skipped); GL 157 passed.

**Bugs found and fixed during the work** (none affects production):
- **Uniform arrays.** The extended-source arrays were not being set.
- **Two GL contexts.** The sheet tool interleaved two contexts.
- **Single-star diagnostic.** It drew a false antipodal image, which the closed-form check exposed, and it had no fallback for large kernels.

**Open for review:**
- the presentation PSF and sky exposure (I6);
- the landmark's design;
- the per-sub-sample sky × transmission correction (deferred);
- latitude-resolved calibration.

**Next.** Review. Stop before I5 or Phase 6.

## 2026-12-10 · SKY-01/01 accepted; SKY-01/02 opened

**Independent review.** SKY-01/01 is accepted, and SKY-01 is approved as the developmental background universe. The accepted foundations:
- the fictional disk-galaxy environment;
- the procedural stellar populations (twelve types);
- the magnitude, temperature, distance and extinction representation;
- thin disk, thick disk, halo and bulge;
- clumpy dust;
- a direction-only celestial sphere;
- equi-angular cube indexing;
- spatially varying unresolved radiance;
- flux-normalised kernels and the existing lens mapping;
- extended radiance fields;
- texture-unit safeguards.

S0 and SKY-01/01 are preserved as references, and the interactive default is unchanged. I4 remains open.

**Reviewer's findings.** SKY-01 is more convincing than S0, and its native 8K lensed arcs are a success; S0's lattice artefacts are unacceptable for VR. However:
- the galactic band lacks visual presence;
- the bright/faint star hierarchy is weak;
- the neighbour galaxy reads as a faint smooth glow, not a recognisable landmark;
- the rear-facing samples are very dark, partly through the frequency approximation, which must not be overridden.

**Open questions raised:**
- the isolated-star flux excess (4.16%);
- the 31-code orientation difference;
- resolved/unresolved accounting;
- significant stars under the mean fallback;
- bright-source occultation.

**Next.** SKY-01/02 begins on `sky-01-iteration-02`, with the brief logged verbatim in requirements.md.


## 2026-12-10 · SKY-01/02 in progress (checkpoint)

**Completed and committed:**
- control freeze;
- accounting v2;
- structured galaxies;
- the bright-star hybrid;
- the parent PSF;
- the gain preset;
- presentation matrix;
- validation;
- galaxy path (see the earlier commits).

**This session's findings:**

- **Galaxy recognisability.** The north 18° placement was not recognisable at normal presentation. The cause:
  - it lies at galactic latitude 7.4° with foreground A_V 1.21;
  - its local background is 22.4 mag/arcsec² against a sky median of 24.4;
  - the disk centre is therefore only 3.9× the local sky.

  Moving it closer enlarges it but cannot raise its surface brightness, which is conserved. A 35° offset (b = 24°, A_V 0.66, background 24.1, contrast 17×) makes the spiral recognisable in the sky02g 50° view at 60 r_g. It stays visible along the whole trajectory: total magnification 0.73 at 60 r_g, falling to 0.17 at the end, and a second image appears from 4.9 r_g.
- **View-direction bug, fixed.** The galaxy-path tool computed view directions from bottom-up arrays with a top-down latitude formula, which inverted the pitch. Magnifications and angles from the hole were unaffected. Views were re-rendered for all three placements.
- **Spectral readiness (CPU).** Under a frequency shift a blackbody stays a blackbody at gT.
  - A single colour temperature per diffuse texel errs by 22–33% in luminance at g = 2–3 and by up to 92% at g = 0.3.
  - Five temperature bins (10 numbers per texel) hold the error to 2–5% and Δxy ≤ 0.012 for g = 0.5–3.
- **Bloom defect (pre-existing D09 presentation).** The horizontal pass samples the full-resolution scene with half-resolution offsets. A point star therefore blooms into side bars with a central dip, and its peak varies by −21%/+8% with sub-pixel phase. Downsampling first fixes this (±2–4%). Not changed here: it would alter the accepted D09 references. To be proposed as a separate improvement.
- **CPU regression:** 131 passed, 35 skipped. New tests in `tests/test_sky02.py`.

**In progress:** adopting the 35° placement; occultation, temporal, encoding, benchmark and deliverable tools; GL regression; report.

## 2026-12-10 · SKY-01/02 delivered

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

**Corrected during the work:**
- **Galaxy views.** A pitch-sign error in the galaxy-path views.
- **Synthetic star fluxes.** In the occultation and temporal tools they were 3× the brightest real star, which overflowed the half-float scene target at 8× pitch. Superseded data are kept in `*-overflow/`.
- **Stale galaxy frames.** Three cached temporal frames came from an interrupted run at another radius.
- **My process error.** One timing run overlapped a GPU job. The timing was discarded and the results were unaffected (renders are deterministic).

**Artifacts:** `renders/refinements/SKY-01/02/` (one folder per study) and `independent-review.zip`.

**Next:** independent review in a separate ChatGPT conversation. Stop before closing I4 or I5.

## 2026-12-10 · SKY-01/02 accepted; SKY-01/03 opened

**Independent review.** SKY-01/02 is accepted. The accepted elements:
- the fictional disk-galaxy environment, with the population model and its independent validation;
- accounting v2;
- the structured neighbouring galaxy: 55° inclination, north 35° placement, 400 kpc (provisionally);
- the parent-pixel PSF;
- the explicit significant-star hybrid;
- the existing occultation approximation within its demonstrated limits;
- deterministic generation;
- the cube-index architecture.

**Preferred configurations:**

| Name | Role |
| --- | --- |
| S0 | original reference |
| sky01 | frozen SKY-01/01 reference |
| sky02 | radiometric comparison reference at the parity scale |
| sky02g | cinematic development configuration |

The 2.83 gain is an explicitly artistic sky-to-disk ratio. The exact 4,096-star hybrid stays the quality reference. No experimental sky becomes the interactive default without authorization.

**Next.** I4 stays open for SKY-01/03, a focused final validation, on `sky-01-iteration-03` from `b620635`. It covers:
- candidate-cutoff sensitivity;
- the original orientation regression;
- hybrid capacity;
- mean-map residuals;
- a significance criterion (P1);
- forward-mapping feasibility (P2);
- HDR headroom;
- a headset diagnostic;
- the I5 handover;
- the I6 bloom record.

## 2026-12-10 · SKY-01/03 in progress (checkpoint)

**Done:**
- **Freeze.** sky02 and sky02g are frozen (`tools/data/sky02_freeze/`) and regenerate from scratch bit-exactly.
- **Cutoff.** No stars are promoted into the resolved range at V ≤ 11; at v_lim 12, 2 of 2.7 million. The generator is retained.
- **Orientation.** The original regression reproduces sky01's 31 / 27 / 246 exactly. sky02 gives max 4 codes, 0 pixels above 4 and 5 above 1, which is ordinary sampling.
- **P2 forward mapping.** Images are predicted within 0.11 px and 0.2% in flux, and the occulted images are exactly those crossing the disk annulus. About 1 s of CPU per radius for 4,096 stars. Integration is architectural (I10).
- **I5 frequency range.** g = 0.38–8.2 inside the horizon; the cap of 4 binds on 4–5% of the visible sky.

**Key finding, capacity.** In the strong-field fallback zones (the compressed sky beside the shadow, the tangential arcs above the disk), stars beyond the 4,096th (V 5.8–7) remain individually visible after demagnification. 4,096 against 16,384 differs by up to 82–131 codes, though flux is conserved. The reference's own convergence (to 65,536) is running.

**Running:**
- P1 (sky02p, significance-gated walk);
- deep capacity;
- the horizon and 1 r_g capacity views;
- HDR headroom (float32 scene target);
- seed 11.

The headset diagnostic (`tools/sky03_headset.py`) follows.

## 2026-12-10 · SKY-01/03 delivered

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

**Corrected during the work:**
- the freeze comparison's JSON round-trip and its shadowed variable;
- the first P1 cost measurement, which was dominated by per-sample disk-field updates; redone with the production schedule;
- the benchmark's texture-size call.

**Artifacts:** `renders/refinements/SKY-01/03/`, one folder per study.

**Next:** independent review in a separate ChatGPT conversation. Stop before I5.

## 2026-12-10 · SKY-01/03 accepted; I4 complete; LIGHT-01/01 opened

**Independent review (recorded separately from new findings).** SKY-01/03 is accepted, and I4 (background universe) is complete within its current scope. Accepted: the fictional environment, population generation and validation, accounting v2, the candidate cutoff, resolved/unresolved conservation, the parent PSF, the orientation correction, the structured galaxy (north 35°, 55° inclination, 400 kpc reference with 250 kpc as comparison), the residual mean map and the occultation approximation within its limits. Preferred configurations are unchanged (S0, sky01, sky02, sky02g); the exact 4,096-star hybrid stays the developmental reference. The reviewer verified the 21 s tour's metadata; headset feedback is still pending. The interactive default is unchanged.

**Mandatory I10 work.** The 4,096 hybrid is not converged in strongly lensed regions: up to 137 codes against 65,536 stars, 162,382 pixels above 4 codes at the photon sphere, and 65,208 even at 32,768. P1 is rejected; P2 is accepted as a proof of concept. I10 takes forward mapping (or another converged architecture), branch enumeration, partial transmission, caustics, flux-normalised PSFs, temporal continuity, catalogue scalability, array-free traversal and occupancy skipping. The failing cases stay preserved.

**Next.** I5 opens with LIGHT-01/01 (relativistic spectral transport and radiometric foundations) on `light-01-iteration-01` from `a358706`. Spectral sources must stay compatible with future forward mapping.

## 2026-12-10 · LIGHT-01/01 in progress (checkpoint)

**Done (commit `a66774d`):**
- **Reference.** A float64 spectral reference (`cosmic_engine/spectral.py`): Planck in ν and λ, the g³ / g⁵ transport, the official CIE 1931 table (downloaded with the owner's approval, md5 verified), CCM89/O'Donnell extinction, the legacy controls. The blackbody identity holds to 3e-16 and the bolometric g⁴ to 1e-13.
- **Frequency validation.** An independent Painlevé–Gullstrand tracer: the renderer's sky and disk g agree with the covariant g to about 1e-10 at every order from 60 r_g to the film end.
- **Film distributions.** The cap at g = 4 binds inside the horizon for 99% of lensed star images and for the disk's higher orders (up to g = 8.2).
- **CPU studies:**
  - the legacy RGB approximation is wrong by factors up to 10⁴;
  - atmospheres (Pickles, downloaded with approval) matter only for g < 0.7;
  - compact temperature-bin records fail in dusty fields (line-of-sight extinction), so the population is tabulated per direction instead;
  - every thin-disk scenario is blue-white.
- **Experimental GPU path.**
  - Spectral skies: `sky02s`, `sky02gs`.
  - Thermal disk models: D1–D3.
  - A float32 scene target and a clipping flag.
  - The frozen references still reproduce exactly.

**Next:** HDR study, cap study, disk candidates and asymmetry, footprint g, comparisons, performance, regression, report.

## 2026-12-10 · LIGHT-01/01 delivered

- **Frequency shifts:** the renderer's g is correct. An independent Painlevé–Gullstrand four-momentum trace agrees with the sky and disk g to about 1e-10, every order, 60 r_g to the film end.
- **RGB approximation:** inadequate (0.03–10⁴× against shifted spectra).
- **Cap:** g = 4 binds inside the horizon for 99% of lensed star images and the disk's higher orders. The film maximum is 8.2 for both sky and disk.
- **HDR:**
  - no clipping at any state at 8K;
  - headroom at least 2.9× (production) and 4.9× (spectral);
  - an explicit clip flag in half float and an optional float32 scene target (+225 MiB, no measurable time).
- **Spectral path (experimental):**
  - `sky02s` / `sky02gs`: a source table in (T, A_V, g), 6.2 MiB, at most 1.2% in Y; per-direction population tables, because temperature bins fail on line-of-sight extinction; T and A_V packed in the existing record channel;
  - the disk models D1–D3 (Page–Thorne profile);
  - in-renderer point-source check: 0.09%;
  - cost: +7–8% at 8K.
- **Scenario (proposed, not adopted):** about 10⁹ M☉ at 3% Eddington, T_max ≈ 29,000 K, D2. Every thin disk is blue-white; the golden palette is artistic. Under D2 the D09 filaments' visible contrast falls (m^~0.35), and the asymmetry is weaker than in the legacy look (2.5× against 5.1× at 14 r_g). Both are documented mechanisms.
- **Regression:**
  - CPU: 145 passed, 37 skipped;
  - GL: 182 passed;
  - sky01, sky02 and sky02g reproduce exactly;
  - production unchanged.

**Owner-approved downloads:** the CIE 1931 table (tracked, md5-verified) and 11 Pickles spectra (untracked).

**Corrected during the work:**
- the tracer's handling of rays into the past horizon;
- the unfair first diffuse-bin weighting;
- the scaled-target clip readout;
- the GL test's row selector;
- the film-end motion clip's orientation;
- the Skylight citation.

**Artifacts:** `renders/refinements/LIGHT-01/01/`.

**Next:** independent review in a separate ChatGPT conversation. Owner decisions: scenario, disk model, and whether the golden palette stays as an artistic alternative.

## 2026-12-11 · LIGHT-01/01 accepted; LIGHT-01/02 opened

**Independent review.** LIGHT-01/01 is accepted: the covariant frequency conventions and their reference, spectral transport, the CIE table, source-frame extinction and normalisation, the point-source formulation, the float32 target and clip flag, the removal of the frequency cap in the spectral path, and the lookup architecture. The per-direction diffuse representation is accepted as the preferred development architecture, subject to spatial convergence validation.

**Provisional development configuration (not production):** `sky_model=sky02gs`, `disk_spectral=D2`, `scene_f32=True`, no cap, with out-of-domain diagnostics to add. The scenario and D2 stay provisional. D0–D3 are preserved; the golden D09 palette stays as an artistic alternative and frozen reference. The interactive default is unchanged.

**Reviewer's visual findings.** The spectral sky is preferred. D1 keeps more of the D09 structure; D2 and D3 lose fine filaments, and parts of the disk read as smooth blue ribbons. The 16,400 K case keeps more contrast. The strong-field stellar fallback defects remain (I10). No headset validation.

**Correction required.** The report's luminosity for 10⁹ M☉ at 3% of Eddington (3 × 10³⁹ W, 10⁴⁷ erg/s) is wrong. Checked at the start: the error is in the prose only; the scenario data hold 3.77 × 10³⁸ W.

### LIGHT-01 / 02 delivered · 2026-12-11

**Objective.** Correct the accretion scenario, give every source a physical spectrum, and find a thermal disk material that keeps D09's structure. LIGHT-01/01 was accepted; I5 stays open.

**Done.**
- **Scenario** re-derived from constants: the data were right, only the luminosity in the prose was wrong.
- **Sky** (`sky02a`, `sky02ga`): atmospheres by luminosity class, temperature floors, infrared extinction, linear coefficient maps.
- **Material** D5: flux ∝ m², limb law, filtered as radiance.
- **Studies:** outer disk, display, disk-to-sky, inclination, footprints, HDR, crossing 5+, motion, cost.

**Problems found in my own work, and fixed.**
- Accepted 01 sky: 14 implausibly cool supergiants, up to 10× too bright under strong blueshift.
- D5 as first built was up to 48% too bright in minified disk images, because the field was averaged before becoming a temperature. `disk_radiance_filter` averages radiance: 0.7% or less at 2 × 2 on the first two orders. All D5 results were regenerated; the old ones are in `superseded-field-filter/`.
- A shader array cost 60–75% of the frame; removed.
- The out-of-domain check had moved 64 pixels of the frozen 01 path by one rounding step; the check is now in the new sky only and the freeze is exact.

**Alternatives rejected.** D1 as final material; fixed colour correction for B and C; finer direction tables; per-level normalisation; a linear four-function basis for the material (poor in cool gas); display-contrast multipliers.

**Verification.** RTX 3050. Freeze and sky controls exact; CPU and OpenGL suites pass. Cost over the accepted configuration: +14% (14 r_g), +4%, +1%; about 2 GiB of GPU memory at 8K.

**Open.** D5's amplitude is a choice. Third-order image 10–17% faint at economical sampling, as D0. Blue everywhere: neutral needs white balance, gold needs a grade (I6). Disk clock 5.1× too fast (I8). Not viewed in a headset.

**Next authorized action.** Independent review. Stop before closing I5 or starting I6.

### LIGHT-01 / 02 accepted; LIGHT-01 / 03 opened · 2026-12-11

**Independent review.** LIGHT-01/02 is accepted, including the corrected scenario, atmospheres, temperature floors, coefficient maps, D5 as a phenomenological material, radiance filtering, limb law, per-part g and float32. Scenario C stays a configurable alternative, D0 the frozen artistic reference. A warm grade may be applied later, kept distinct from the source spectrum.

**This iteration** consolidates: D5's extremes and energy, colour of filtered mixtures, stellar parameters, the warm sky's origin, the final configuration. No new physics, geometry or grading. The outer disk and the disk clock become mandatory I8 items.

### LIGHT-01 / 03 delivered · 2026-12-11

**Objective.** Audit and consolidate D5, the filter's colour, the stellar parameters and the warm sky; freeze the final I5 reference.

**Outcome.**
- **Defect found in LIGHT-01/02's D5:** 0.6% of the area carried 38% of the energy (up to 163,000 K), and its flux was not conserved per ring as claimed (film luminosity 0.82–1.53 of target).
- **Fixed:** local flux bounded at about 10× the ring mean (where a one-zone disk reaches H/r = 0.1) and a fixed radial profile. Now 0.85–1.12 and at most 51,000 K. The disk is 21–26% brighter with about a fifth less local contrast.
- **Filter:** one radiance filter for D1–D3; colour from the mixture's spectral slope (Δu'v' ≤ 0.004), no extra memory.
- **Warm sky explained:** the true infrared-bright spectra of M giants. Physical; kept.
- **Stars:** implausible combinations carry at most about 4% of strongly blueshifted light; no correction.
- **Presets:** `I5-B` (reference), `I5-C` (alternative). All frozen references exact; interactive default unchanged.

**Corrected claims.** LIGHT-01/02 said D5 keeps each ring's Page–Thorne flux. It did not. It also left the orange stars unexplained.

**Found and fixed during the work.** D1 applied its modulation twice in the new filter (caught by the light-conservation test).

**Alternatives rejected.** Per-frame normalisation; a larger power to recover contrast; a second filter map; local f_col by default.

**Verification.** RTX 3050. CPU 159 passed, 40 skipped; with OpenGL 199 passed. LIGHT-01/01, LIGHT-01/02, I5 and sky freezes exact. 8K cost equal to LIGHT-01/02's. HDR: no clipping, headroom at least 3.6×.

**Open.** I5-B's softer look is a trade-off for the reviewer. Knot size and timing remain unphysical. Not viewed in a headset.

**Next authorized action.** Independent review. Stop before closing I5 or starting I6.

### LIGHT-01 / 03 accepted, I5 complete; CINEMA-01 / 01 opened · 2026-12-11

**Independent review.** LIGHT-01/03 is accepted; I5 is complete within its current scope. Presets `I5-B` and `I5-C` (the brief quotes the digests of their 1024 × 512 freeze configurations, `70fb1af8cc32921e` and `39e678181e435887`; the full presets are `af43d95d68a76cef` and `3b74e8510ab68209`); D09-S1-R3 stays the artistic reference; the interactive default is unchanged.

**Qualifications.** The ring range of the bounded material is 0.918-1.097 in the raw JSON; smooth saturation is not a guaranteed limit after normalisation; 2,315 and 2,299 floor-affected stars need an explanation. Carried to I9: temperature-floor sensitivity, stellar tails, metallicity, dense-sightline extinction, D5's amplitude, the limb law.

**This iteration (I6)** works on presentation only: bloom sampling, spherical glare, gamut, tone curve, palettes, exposure, encoding.

### CINEMA-01 / 01 delivered · 2026-12-11

**Objective.** Correct the bloom, make post-processing consistent on the sphere, and compare presentations without touching the physics.

**Outcome.**
- **Bloom defect fixed:** the old bloom skips columns (barred halos), wanders, changes size with resolution and gives a star at a pole 5× its light. The new glare is defined in degrees on the sphere and moves 6% of the light instead of adding any.
- **Old display was not neutral:** it hides a split tone and a 0.82 gain. Kept unchanged as the legacy control.
- **New opt-in display** (`display=cinema`): glare, exposure, white balance, constant-luminance gamut handling, a balanced tone curve, dither, 8 or 10 bits. +0.08 s per 8K frame.
- **Provisional look:** C1, a half-way white balance (blue-white disk, warm sky), −0.5 EV. Preset `I6-DEV`. C3 is a labelled artistic warm grade.
- **Disk-edge leak** traced to float rounding in the edge ramp; opt-in fix `disk_edge_exact`.
- **Physical radiance** and all frozen references unchanged.

**Found and fixed during the work.** Halos shifted near the poles (2 × 2 box reduction, latitude weights, sampling locked to polar rows); marbled highlights (a display limit applied before the tone curve); my decoder's bias in the encoding study; wrong digests printed for I5-B and I5-C in LIGHT-01/03.

**Alternatives rejected.** The minimal 2 × 2 fix; additive thresholded bloom; wide glare (lifts the shadow); Khronos Neutral and Hable; a shadow toe; time-dependent exposure.

**Verification.** RTX 3050. 209 tests pass with OpenGL; all freezes exact; a drifting star's halo jumps 0.2% instead of 17%. Encoding and platform facts in the report.

**Open.** Nothing was viewed in a headset. Palette, glare strength and tone contrast are the owner's. White point must be re-chosen if I8 extends the disk.

**Next authorized action.** Independent review. Stop before CINEMA-01/02 or closing I6.

### CINEMA-01 / 01 accepted; CINEMA-01 / 02 opened · 2026-12-11

**Independent review.** CINEMA-01/01 is accepted: the spherical glare, gamut and signed-light handling, balanced curve, fixed exposure, 10-bit output and `disk_edge_exact`. `I6-DEV` is the preferred provisional configuration. C1 and compact glare are preferred; C0 is too blue, C2 too grey and brown, C3 too orange.

**Main concern.** The disk still reads as a textured material rather than an intensely luminous plasma. No headset feedback exists yet.

### CINEMA-01 / 02 delivered · 2026-12-11

**Objective.** Make the disk look luminous, refine palette and glare, validate the sphere, define SDR delivery.

**Outcome.**
- **Why the disk looked like a textured surface:** its hottest gas reached only 48% of the display's brightness and highlight contrast was squeezed 2.5-fold.
- **Refined look R1** (preset `I6-R1`): a curve that approaches white without clipping, a dark-surround contrast of 1.15, 40% white balance, 4.5% glare, −0.9 EV. Same radiance; hottest gas at 78%, local contrast 0.145 → 0.20.
- **Green cast explained:** blueshifted M-giant light is greener than a blackbody; white balance amplifies it. R1 nearly halves it.
- **Sphere validated:** turning the sky changes the picture no more with glare than without; light within 0.14% everywhere.
- **Delivery:** 10-bit video was 0.4% too bright (FFmpeg's 16-bit white level), fixed. The faint sky depends on how the player decodes our code; a 2.2 code is available for the headset test.
- **Star colour in video:** lost to 4:2:0 and compression about equally, not to bit depth.
- **Physical radiance** and all frozen references unchanged.

**Found and fixed during the work.** A hard white limit clipped the film-end disk; 10-bit level error; two parallel 8K encoders failed (now sequential).

**Corrected claim.** CINEMA-01/01 blamed bright-star colour errors on 4:2:0 alone; compression costs about as much.

**Alternatives rejected.** Hard white limit; strong desaturation; varying dither; shadow toe; green suppression. Deferred: a warm grade by light source.

**Verification.** RTX 3050. 216 tests pass with OpenGL; all freezes exact; cost unchanged.

**Open.** No headset feedback yet. R1 darkens the faint sky by one code, pales the brightest warm arc, and makes the crossing-5+ defect slightly more visible.

**Next authorized action.** Independent review. Stop before closing I6 or CINEMA-01/03.

### CINEMA-01 / 03 delivered · 2026-12-11

**Objective.** Consolidate I6: freeze R1, verify it, define SDR delivery, prepare playback tests, settle the numerical safeguards.

**Outcome.**
- **`I6-REF`:** the I6 development reference. R1 unchanged, plus invalid light removed before the glare, a 10-bit master and a separately chosen delivery.
- **Tone curve verified:** continuous, rising in luminance, GPU equals its definition. After rounding, very bright light does reach white (none of the disk in the frames tested).
- **SDR delivery defined:** the code inverts the assumed display (sRGB, 2.2, or BT.1886); no camera curve. Current sRGB code kept provisionally; 1/2.2 has the smallest worst case.
- **LCD headsets:** by Meta's guidance, 73–80% of the sky's area lies below the level they can separate (1–28% of its light). Stars survive; the glow may not.
- **10 bits against 8:** 8-bit rounding caused the extra disk variation at the film start and horizon; 10 bits remove about 90% of it. Compression then adds more than rounding did.
- **Glare buffer:** the film uses at most 1.5% of the limit. Headroom 64 still clips the five-million stress case in 4K (corrects CINEMA-01/02).
- **8K 10-bit encoding** needs 10.7 GiB; a light setting (`hevc-light10`) needs 6.8.
- **Playback files ready:** calibration, line test and YouTube test, with a guide. Nothing viewed in a headset, nothing uploaded.

**Found and fixed during the work.**
- The freeze caught a rounding change in the glare shader (104 values, 0.002 of a 10-bit code) with sanitation off; it is now a compile-time option and the freeze is exact.
- The first line test could confuse a 2.4 display with an sRGB one; a second thickness resolves it.
- The 8K 10-bit encoder nearly filled the disk through the page file; stopped, measured, replaced by lighter settings.

**Corrected claims.** CINEMA-01/02: headroom 64 does clip the five-million case in 4K; the Gaussian reference is a planar approximation (good to 10⁻⁶).

**Alternatives rejected.** Camera curve on display light; a smoother contrast start; a second accumulation target for the warm grade.

**Verification.** RTX 3050. 223 tests pass with OpenGL; all freezes exact, 68 new values among them; render cost unchanged.

**Open.** Headset curve, black level, faint-sky visibility and 10-bit playback; YouTube's conversion; encoder settings under real motion (I7).

**Next authorized action.** Independent review. Stop before I7.

### CINEMA-01 / 03 accepted, I6 complete; TEMPORAL-01 / 01 opened · 2026-12-12

**Independent review.** CINEMA-01/03 is accepted and I6 is complete within its engineering scope. Accepted: R1, compact spherical glare, sanitation before the glare, signed RGB, separate delivery transforms, HDR glare diagnostics, fixed dither, the 10-bit master, `hevc-light10` and `I6-REF`. Headset playback, final artistic choices, the effective transfer function and YouTube reproduction stay unvalidated and do not block I7.

**Next.** TEMPORAL-01/01 (I7): audit, freeze, temporal references, journey survey, diagnostics, 8K motion encoding, workflow and resume. Stop for review before TEMPORAL-01/02.

### TEMPORAL-01 / 01 delivered · 2026-12-12

**Objective.** Open I7: define the frame, build reusable temporal references, survey the journey, find the temporal problems and their causes; encoding, workflow and resume foundations.

**Outcome.**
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

**Found and fixed during the work.** Ring crops recomputed per frame would have compared different pixels between frames (one layout per window). The 8K analyses ran out of memory beside other jobs (rerun alone). The two GL test failures were memory, not regressions (pass alone).

**Alternatives rejected.** Temporal smoothing; changing the schedule, R3 or shutter before review; a local stellar fix ahead of I10.

**Verification.** RTX 3050. CPU 176 passed; GL 233 (two first failed only for memory). I6 temporal freeze exact twice, after every change. Crop sampler equals production to 2 × 10⁻⁷.

**Supplement (after the restart).** The masters were regenerated (an earlier candidate re-analysed identically) and the skipped candidates run, including the standard `hevc-master10`: it beats `hevc-light10` on error and memory on real 8K frames.

**Open.** Shadow edges; the schedule; R3; delivery encoder settings (standard x265 at a lower CRF proposed); the 3.3-core to 4.6-compatibility context change from the leak fix (identical output and speed). Nothing viewed in a headset or uploaded.

**Next authorized action.** Independent review. Stop before TEMPORAL-01/02.

### TEMPORAL-01 / 01 accepted; TEMPORAL-01 / 02 opened · 2026-12-12

**Independent review.** TEMPORAL-01/01 accepted: exposure integration, the reference methodology within its scope, the survey, error separation, continuity, spherical consistency, the 10-bit master, the 8K encoder methodology, lossless intermediates in principle, atomic output, recovery and the shadow-window fix. I7 stays open; the production schedule becomes a frozen control.

**Next.** TEMPORAL-01/02: shadow-boundary integration with an independent local reference, a measured schedule, R3, standard-x265 encoding on longer 8K motion, GOPs, chroma and metadata, storage-aware recoverable production, context contract, a clean isolated GL suite.

### TEMPORAL-01 / 02 delivered · 2026-12-14

**Objective.** Diagnose and correct shadow-boundary temporal error; measure a schedule; bound R3; standard 10-bit encoding on longer native 8K motion; storage-aware recoverable production; clean regression.

**Outcome.**
- **Freeze:** TEMPORAL-01/01 recorded (`tools/data/temporal02_freeze/temporal01.json`), verified exact; I6 temporal freeze exact after every change.
- **Boundary error:** narrow higher-order disk images moving across pixels within the exposure (83–93% at 8–60 r_g), not coverage; independent localized reference (1,025 + 997 instants) uncertain to 0.06–0.30%.
- **Correction:** geometric critical-curve flag (± 2 px, ~0.03% of a panorama) + masked refinement; `boundary_total` fixes the boundary samples per frame. Opt-in; digests unchanged.
- **Preferred:** production counts + exact field + 32 boundary samples (`9b36b2ea94a628da`): better than production in all 16 windows and four 8K panoramas; ring line p99 1.0–2.3, max 7–8 codes (production up to 42); ~87 h estimated film render (production 61). Quality option 64 samples (~104 h).
- **R3:** replaced by the exact field (R3 2–8× its disk error at 5–42 r_g; +5–8% per frame).
- **Reference finding:** the 64-sample full-frame reference shares a 64-boundary-sample candidate's instants and is 3–5 codes off on the ring line; an independent 256-instant ring reference was built for the band.
- **Encoding:** standard 10-bit CRF 12 ≈ 2.8 codes RMS; delivery ≥ 50× rendering error on matched frames and regions; keyframe pulse ×2.3–6.9; chroma siting fixed (left); x265 14.2 GiB at 180 frames.
- **Production:** `cosmic_engine/production.py`; recovery tests A–H identical to the uninterrupted run; keep-by-default retention; master types and storage strategies A–D documented.
- **Clocks:** geometric units; 1 M ≈ 4,925 s for scenario B.

**Found and fixed during the work.** A watchdog reset from an unbanded 8K masked draw (range flag; now banded). A first-frame display defect when refinement targets were created mid-frame (texture creation binds unit 31, used by the disk material): targets are now allocated before the frame, with a GL test that fails on the pre-fix code. 768 MiB of unused 8K buffers. Delivery chroma sampled at the centre while signalled left. Python `write_text` turned four LF docs into CRLF (restored).

**Alternatives rejected.** Range and hybrid flags (cost without benefit), field interpolation, 128 boundary samples at 16-sample frames, screen-space smoothing.

**Verification.** RTX 3050. CPU 182 passed. GL: the full suite crashes at `test_sky01` in this checkout (7 of 7); without collecting `test_temporal02` 233 passed; the baseline passes in full; diagnosis in the report §16 (layout-sensitive, unresolved). Freezes exact.

**Open.** GL crash; keyframe pulse; 600-frame batch memory; ring line 32 vs 64; band width near the hole; spatial resolution far out; nothing viewed in a headset or uploaded.

**Next authorized action.** Independent review. Stop before closing I7 or TEMPORAL-01/03.

### TEMPORAL-01 / 02 accepted; TEMPORAL-01 / 03 delivered · 2026-12-14

**Review outcome.** TEMPORAL-01/02 accepted (boundary methodology and refinement, exact field, 4/8/16 schedule, 32 boundary samples with 64 as quality alternative, first-frame correction, chroma siting, FFV1 architecture, recovery, retention, spherical restoration). I7 open. Preferred configuration to become the preset `I7-DEV`.

**Objective.** Consolidation: diagnose the native GL crash; settle the boundary configuration; establish 8K encoder memory; investigate the keyframe pulse; validate I7-DEV through the complete recoverable workflow at native 8K; prepare I7 closure and I8 handover. Brief logged verbatim in requirements.md.

**Work and results.**
- `I7-DEV` preset; TEMPORAL-01/02 frozen (2,475 artifacts hashed, I7-DEV reproduces 02's 8K frame bit for bit).
- GL crash: instrumented runs, currency probes, mechanism reproducers and controlled-GC suites led to the cause: moderngl_window 3.1.1's `destroy()` is a no-op, four tests leaked pyglet windows, and pyglet's finalisers (run by cyclic GC) deleted GL names in the sky diagnostic's standalone context (its VBO). Reproducer 3 of 3. Tests now close windows; clean conventional full runs.
- Context contract: pyglet's legacy creation path (shadow window off) ignores the requested 3.3 core attributes; output identical.
- Boundary width k = 2/4/8 at 32 samples and k = 4 at 64 on three 8K states against a 256-instant k = 8 reference (checked by a disjoint 512-instant set): keep k = 2, 32 samples.
- Encoder: standard x265 at 8K needs 14.1–14.3 GiB (fixed); `frame-threads=1:pools=8` identical pictures at 12.2 GiB; the owner closed Chrome for the runs. Keyframe pulse reproduced (6.8×/2.3×): error accumulation reset at key frames; ipratio/pbratio/GOP do not remove it; CRF 10 recommended; VBV-capped rate rejected.
- Production: content-checked deliveries with decoded-frame hashes, file-hash re-verification, provenance, commit-charge stop, memory-safe defaults (60/180/60). Native 8K trial of I7-DEV (distant 360–600, photon sphere 13622–13742): all recovery tests passed; bounded-retention re-render bit-identical.
- Corrections: film proper time 218.8 M (12.5 days), material 54.7 M; bounded retention deletes the lossless source; the 239-pass run deselected two tests (errata in TEMPORAL-01-02.md).
- I10 renamed "Rendering convergence and performance" with narrow higher-order disk spatial convergence mandatory; I8 revalidation list in the report.

**Owner interactions.** Chrome closed during the 8K encoder work. Asked for a cleanup of old render intermediates; agreed policy: delete nothing now, keep a prioritised standby list (`renders/cleanup-plan.json`, ~41 GiB) and delete from it only if free space falls below 40 GiB.

**Mistakes recorded.** A decode check run beside two encodes invalidated them (rerun alone); physical-memory floors stopped encodes that commit could hold (now commit-only); a socket reader failed in production checks under memory pressure (production keeps the pipe); orphaned encoders after stopping a queue (stopped by command line).

**Verification.** CPU 193 passed; conventional full GL 255 passed; process-isolated 255 passed; all freezes exact. RTX 3050 verified by GL_RENDERER.

**Next authorized action.** Independent review. Stop before closing I7 or starting I8. Push only on request.

### TEMPORAL-01 / 03 accepted, I7 complete; JOURNEY-01 / 01 delivered · 2026-12-15

**Review outcome.** TEMPORAL-01/03 accepted; I7 complete; I8 opened with the JOURNEY-01/01 brief (logged verbatim in requirements.md).

**Objective.** Extended physical accretion disk, astronomical scale and journey foundations: freeze I7; audit scenario B and the outer radius; validate the spectral domain, geodesic reach and occultation; build an outer-material architecture that preserves the inner material; correct trajectory terminology; scale, clocks, pattern speed and retarded time; matched visuals, presentation, initial distance, motion, temporal checks, performance and regression.

**Work and results.**
- I7 freeze (`tools/journey01_freeze.py`): presets, trajectory, schedule and 12 matched renders; exact after every change.
- Scenario B: 28.5% of L∞ inside 18 r_g (verified), about 10% of the visible light; self-gravity at 563 r_g; edge temperatures and structure by radius (`disk/disk.json`); literature (Shakura–Sunyaev, Page–Thorne, Goodman 2003, Sirko & Goodman 2003, Koratkar & Blaes 1999, Morgan et al. 2010, Jiang, Davis & Stone 2016).
- Spectral basis valid to about 3,000 K observed; fails below 2,500 K.
- Reach: no 18 r_g dependence in the integration; float64 coverage tables; production crossings ≤ 4e-4 relative to 600 r_g; no inner-disk occultation from the film's path.
- Extended disk: nested domains D1–D3 with the accepted generator (pattern reference 6 r_g, scaled records, domain-centred profile), outer ln r temperature table, coverage and ramp macros, units 13–15 with a conflict check. Inner material byte-identical; inner-disk pixels bit-identical.
- Visuals for five candidates and ten states (panoramas, extracted perspective views, image orders, face-on/edge-on, native 8K crops). The disk becomes a landscape; near the hole the outer disk occults the artistic sky (5–12% darker); colour physical; edge choice minor for a large disk; beaded filaments in D1 near the join at 8K.
- Clocks: marginally bound trajectory (E = 1) shown from 60 r_g; pattern 5.14× Keplerian; Keplerian clock cuts apparent motion only 1.6–2.8×; retarded-time spreads 35% of an orbit at 6 r_g.
- Performance: 8K frame time unchanged; +330 MiB VRAM.

**Mistakes recorded.** Domain samplers first shared units with the sky's cube maps (every draw failed; moved to 13–15 with a check). Macro defaults placed inside a flow-disk-only block broke legacy builds (moved). `sed -i` stripped CRLF from two files (restored from bytes). The perspective views first used a projection the cinema display refuses (now extracted from panoramas). Some report figures were first written from estimates and then corrected from the data (luminance ratios, approach time). The isolated runner was given `-q` twice, which hid its summary lines (totals counted from progress lines).

**Verification.** CPU 199 passed; conventional full GL 255 passed; process-isolated 262 passed (35 files, no crashes); JOURNEY-01, TEMPORAL-01/03, /02, /01 freezes exact. RTX 3050 verified by GL_RENDERER.

**Next authorized action.** Independent review. Stop before selecting the definitive disk, starting JOURNEY-01/02 or closing I8. Push only on request.

### JOURNEY-01 / 01 accepted; JOURNEY-01 / 02 in progress (interrupted) · 2026-12-15

**Review outcome.** JOURNEY-01/01 accepted; I8 open; 200 r_g is the working extended candidate (not selected). Brief logged verbatim in requirements.md. Branch `journey-01-iteration-02` from `381c03d`.

**Done so far.**
- JOURNEY-01/01 frozen (`tools/journey02_freeze.py`, `tools/data/journey02_freeze/journey01.json`: presets, candidates, 69 source hashes, 431 artifact hashes, r18/r200/r400 controls with inner and domain material hashes); verify exact.
- Photometry corrected (`tools/journey02_photometry.py`): the 01 tool's band limits were in metres against a nanometre grid (visible_380_780_W = 0). Visible-band power inside 200 r_g 92.5%, 400 r_g 99.2%; photopic 92.1% / 99.4%; fractions identical against 4,000 and 10^5 r_g cutoffs; taper loss on untapered integrals 7.4% of L_inf for 18 r_g, 0.05% for 200 r_g.
- Observed temperatures (`tools/journey02_tobs.py`, float64, shader g formula): 200 r_g disk has 0% below 3,500 K from 60 r_g and farther, 0.8-1% of disk solid angle (≤0.0003% of photopic light) near the hole (g 0.41-5.8); 400/563 r_g disks from 300-1,000 r_g: 27-68% of disk area and 1-3.8% of light below 3,500 K. Cooler basis needed for larger disks; plan: per-domain node sets (no extra VRAM; inner basis untouched) and an extended slope table for domains.
- Beading root cause: sub-texel filaments point-sampled at texel centres when the outer domain textures are generated (visible in the D1 material map itself; continuous at 4096, isolated dots at 1024; synthetic bead contrast 297% at 0.15 texel, 49% at 0.5, 12.5% at 1.0). Not record spacing, indexing or blending.
- Fix implemented, opt-in and default-neutral: `disk_domain_prefilter` (analytic Gaussian prefilter conserving each filament's integral, enabled after calibration; MORPH_PREFILTER define in flow_morphology*.glsl and the record support) and `disk_domain_sizes` (per-domain sides). Digests unchanged (I7-DEV b07f80e5d2531d55).

**Running at interruption.** 8K crop queue (`renders/refinements/JOURNEY-01/02/crops-queue.log`): base, M1 (2048 + prefilter 1.0), M2 (D1 4096 + 0.7), M3 (all 4096 + 0.5), with VRAM.

**Next.** Inspect M1-M3 crops and VRAM; choose the material candidate; per-domain cooler spectral nodes; feature-scale and X(r) experiments; join statistics; optics; sky gain; exposure; clocks; retarded-time reference; distance and pacing; source retention; regression; report and bundle.

### JOURNEY-01 / 02 delivered · 2026-12-15

**Objective.** Beading, outer detail and feature scale, cooler spectra, 200 against a larger disk, sky gain, distance, duration and clocks, and whether retarded time matters. Continues the interrupted entry above.

**Work and results.**
- Crops: 2048² with the prefilter trades beads for blur; D1 at 4096² with prefilter 0.7 chosen (3,652 MiB); all domains at 4096² no better at the join.
- Feature scale: hybrid C chosen over r/10 (A) and the H law (B: under-resolved, streaks). X = 10 kept. Transitions narrowed to a quarter of the overlap.
- Cool basis per domain, no extra memory; worst luminance error 0.8% (D2, 2,500–20,000 K), 2.3% (D3, 1,500–9,000 K).
- 200 r_g kept as the working extent; 400 adds 7% of visible light, mostly as a dark ring; cost stated (the sky a real disk would hide).
- Optics: no missed crossings; worst first crossing 4e-4, worst second 1e-2 (at 1 r_g).
- Sky × 0.25 with authored exposure; white balance and desaturation kept.
- Proper time = Painlevé–Gullstrand time; Keplerian clock adopted for the candidate, no artistic acceleration.
- Retarded time: horizon-regular float64 reference; significant at 6–18 r_g, minor beyond 60.
- Journey: 300 r_g, 7.5 minutes provisional; storyboard and nine motion clips.
- Temporal: the accepted samples suffice for the disk (RMS at most 0.04 codes against 32/64 samples); no pulses; near-hole flicker of the ring and stars is the same with the compact disk.
- 8K timing for C200: 9.1–51.8 s; peak VRAM 3,763 MiB.
- Source snapshots for production runs, rebuilt and checked both ways.

**Mistakes recorded.** The ring-flux profile cache was not keyed on the new prefilter (fixed; the early M1–M3 crops predate the fix). The first sampling comparison changed spatial and temporal samples together, so it could not judge temporal sampling (repeated without the sky and with spatial samples fixed). The JOURNEY-01/01 statement that the I6 look hides the temperature gradient was wrong (about 80% is displayed). The dark ending was first written as 45 s; it is 24 s. The first retarded tracer was too slow and included interior rays with E ≤ 0.

**Verification.** CPU 209 passed; conventional GL 274 passed; isolated GL 274 passed (36 files, no crashes); all five freezes exact. RTX 3050 verified by GL_RENDERER. No headset check, no full film, nothing uploaded.

**Next authorized action.** Independent review. Stop before finalizing the extended disk or starting JOURNEY-01/03. Push only on request.

### JOURNEY-01 / 03 delivered · 2026-12-16

**Objective.** Make the journey work as a whole sphere: sky against disk, pacing, a defensible crossing and ending, a last test of the disk's extent, and validation in motion. JOURNEY-01/02 accepted.

**Work and results.**
- Presentation B: sky × 0.5, exposure +0.1 → −0.4 → −0.9 EV by radius. Rear stars at 14 r_g: 6,700 (A 9,200; C 2,300).
- Interior survey: at 0.75 r_g 23% dark, 4% disk, 73% sky; the light starts 57.5° from straight ahead. Stable orientation and a shorter interior recommended; turning measured (7°/s for 75° in 20 s) and not recommended.
- Schedules A to D over one shared radius grid; B chosen provisionally (103 s between 6 and 2 r_g; 16 s dark forward).
- Opaque cover to 563 r_g built without an extra domain and not adopted; 200 r_g is a stated truncation.
- Rows of dots found in D2/D3; a wider prefilter has no effect; D3 at 4096² halves them (+38 MiB, +7% near the hole). Left to the review.
- Observed temperatures up to 180,000 K and more near the end; bases checked to 400,000 K.
- Temporal residual at most 0.032 codes RMS; boundary 32 samples sufficient; eight motion passages without a jump or seam.
- Snapshot rerender bit-identical in a rebuilt tree and environment. Cost of schedule B: 210 h.

**Mistakes recorded.** The outer fade first used the texture average (25% too dark). Exposure B first stopped at −0.4 EV and clipped 15% of the disk at the end. Two new tests were wrong, not the renderer. JOURNEY-01/02 checked the bead fix in D1 only. The laptop slept for over 13 hours during one clip.

**Verification.** CPU 214 passed; conventional GL 282 passed; isolated GL 282 passed (37 files, no crashes); all six freezes exact. RTX 3050 verified by GL_RENDERER. No headset check, no full film, nothing uploaded.

**Next authorized action.** Independent review. Stop before selecting the definitive I8 configuration, closing I8 or proceeding to I9. Push only on request.

### JOURNEY-01 / 04 delivered · 2026-12-16

**Objective.** Confirm the I8 journey on the production path: the film's clock, the outer texture at native 8K, presentation and join on schedule B, the ending by view shape, temporal sampling near 5 r_g, cost. JOURNEY-01/03 accepted for development findings.

**Work and results.**
- The reviewer's clock concern was right: four /03 studies used an isolated fall with the fast material clock. Presentation and join repeated; B stands.
- Rows of dots follow the texture grid and stay fixed while filaments pass through. D3 at 4096² cuts the moving grid measure from 0.67 to 0.27; cropped, it costs nothing. D2 stays at 2048².
- 90° × 90° forward view dark for the last 6.1 s; 100° × 100° never. Under 1% lit for about 9 s.
- No visible step at the 4 → 8 → 16 sample changes; one narrow-ring pixel off by 15 codes (I10).
- 207 h and 774 GB of full masters, as before. Snapshot rerender bit-identical.
- `I8-DEV` preset added, opt-in. **Recommended: I8 can close.**

**Mistakes recorded.** First overlap crop held almost no D3. The parity check overflowed half floats. The grid-motion check first used a gap too short to see motion. The first full GL run had two encoder tests stopped by the memory guard; rerun in full, both logs kept.

**Verification.** CPU 219 passed; conventional GL 290 passed on a full repeat (first run 288, two encoder tests stopped by the memory guard); isolated GL 290 passed; all seven freezes exact. RTX 3050 verified by GL_RENDERER. No headset check, no full film, nothing uploaded.

**Next authorized action.** Independent review. Stop before closing I8 or starting I9. Push only on request.

### SCIENCE-01 / 01 delivered · 2026-12-17

**Objective.** Close I8's evidence gap, then measure when the disk emitted the light the film shows and whether a bounded correction fits the 4 GB laptop.

**Work and results.**
- I8: `grade()` and the layer identity repaired and tested; 12 states, 20 rows, 104 shutter samples and all hashes reproduced exactly. The 156 r_g trough remains as seen from 60 r_g. I8 closed and frozen.
- Lookback in a form regular at the horizon; the reviewer's fixture to 4 × 10⁻¹¹ M; three paths agree with no branch mismatch.
- The global slice's pattern is nearly unrelated to the delayed one (light-weighted error 1.2–1.4 of the spread). `pivot` 0.19–0.28, +2–6% time, no extra memory. Rotation alone fails from afar.
- Second images hold 22% of the disk's light at the horizon, 36% at the end; a slice of their own cuts their error from 0.53 to 0.14 (emulated).

**Mistakes recorded.** Tent weights ignored by the outer domains (caught by a flat-material test, now in the suite). One-ray truth for averaged pixels. Pivot fit oscillating in the interior. Moving edges in the motion statistics. A slow clip path.

**Verification.** CPU 239 passed; conventional GL 313 passed; isolated GL 313 passed (no crashes); all eight freezes exact. RTX 3050 verified by GL_RENDERER. No headset check, no production render, nothing uploaded.

**Next authorized action.** Independent review. I9 stays open. Push only on request.

### SCIENCE-01 / 02 delivered · 2026-12-17

**Reviewer's decision on 01.** Accepted; I8 closed; `pivot` the opt-in working benchmark; analysis corrections required.

**Objective.** Correct /01's analysis, then decide whether later images of the inner disk deserve their own emission time on the 4 GB laptop.

**Work and results.**
- All reviewer figures reproduced (16 phases, 139 of 6,450 and 164 of 3,746 pixels). Light shares now measured: 24.8% in second images at the horizon, 39.0% at the end.
- `disk_delay = "later"`: continuous lookback, one 43 MiB map made in the generator's own scratch textures, chosen per crossing. Null, resume, access and end-to-end checks pass.
- Second-image error at 8K 0.80 → 0.16, 0.63 → 0.11, 0.40 → 0.14 (5 r_g, horizon, last frame); whole disk −4, −17, −29%. It survives half spacing, production sampling and motion. First images identical.
- Cost +12.8 h (+6%); memory peak within 11 MiB of I8's.
- At normal brightness visible in native crops only, not in a whole view.

**Mistakes recorded.** A first curve from the mean lookback, 1 M too old near the end; all studies repeated. A probe that compared nothing. A window metric dominated by a few dark edge pixels.

**Verification.** CPU 254 passed, 76 skipped; conventional GL 330 passed; isolated GL 330 passed, no native crashes; all 9 freezes exact. RTX 3050 verified by GL_RENDERER. No headset check, no production render, nothing uploaded.

**Next authorized action.** Independent review. I9 stays open. Push only on request.

### SCIENCE-01 / 03 delivered · 2026-12-18

**Reviewer's decision on 02.** Accepted: compact `later` is the opt-in I9 benchmark, `pivot` the fallback; the full-size map is dropped; two statements to be corrected.

**Objective.** Keep `later`'s exact pixels and recover its 12.8 h by not making each field twice.

**Work and results.**
- Froze `later` before touching the engine. Tracing the live path confirmed that the boundary pass remakes exactly the main pass's fields, in order.
- Four modes: separate, schedule, buffer, combined. All bit-identical at 2K (16 frames, reverse order, six windows, resume) and 8K (4, 8, 16 samples).
- Rendering 161.2 → 133.5 h; `pivot` as it is takes 149.2. A `pivot` with the same change would take about 128 h (estimate, not built).
- Card peak 3,903 → 3,099 MiB, no evictions.
- Corrections: first images differ in 4–25 rim pixels at 8–40 r_g (real second-image light in shared pixels); the applied clock's lowest rate is 0.959 at 40 r_g.

**Alternatives left out.** One map per shutter (an approximation); extending the schedule to `pivot` and I8 (refused, unproven).

**Mistakes recorded.** Tools only: a tracer that stopped on unset uniforms, GL tests too slow at first, one batch past its time limit.

**Verification.** CPU 258 passed; process-isolated GL 340 passed, all exit 0; conventional one-process GL not run (commit headroom 13.4 GiB, it needs about 16.7); all 10 freezes exact; sources unchanged. RTX 3050 verified by GL_RENDERER. No headset check, no production render, nothing uploaded.

**Next authorized action.** Independent review. I9 stays open. Push only on request.

### SCIENCE-01 / 03 reviewed · 2026-12-18

**Reviewer's decision.** Technical pass for fresh renders of the tested C200 configuration; use the three opt-in settings together; separate path is the truth control, `pivot` the fallback. No preset or production decision.

**Reproduced here.** The reviewer's audit and CPU probes, run on the submitted ZIP (SHA-256 `2b1d9249…`), give their `results.json` and `probes.json` exactly.

**Defects to fix first in /04:** resume accepts a changed shot, an empty PNG or an empty MP4 with a matching digest; a failure partway through the first refinement setup leaves it marked ready; preflight accepts an unknown journey, 2/32 sampling and uncropped O563.

**Corrections:** relative, not absolute, radius error; ten hashed timed 8K frames; ledger measured at frame zero; O563 was refused for its smoothing setting, not its lens.

**Next authorized action.** SCIENCE-01/04: how much sky and disk a finite emitting surface hides.

### SCIENCE-01 / 04 checkpoint 1 · 2026-12-18

**Done.** The review's three defects fixed in `cosmic_engine/offline.py` with `tests/test_science04.py` (CPU: resume identity for PNG and stream outputs, fresh-process resume, preflight case by case; GL: failures injected on a fresh renderer at the depth mask, the shared framebuffer and the first program, each leaving nothing behind and retrying to the control's pixels). `tests/test_science03.py` and `tools/science03_state.py` now mark their small-texture renderers as fixtures.

**Order of work, recorded honestly:** the engine was edited before the combined freeze was recorded. The freeze was therefore recorded from a clean worktree of `9cf262e` (the untouched /03 engine), then verified on the fixed engine: exact.

**Verification.** CPU 265 passed; `test_science04` GL 9 passed; `test_science03` GL 10 passed; combined freeze recorded (19 frames, equal to /03's separate freeze; 8K digest `65a8995d90f64873`) and verified exact. RTX 3050 by GL_RENDERER.

### SCIENCE-01 / 04 delivered · 2026-12-18

**Done.** Sections 2–5 of the brief, report [SCIENCE-01-04.md](docs/SCIENCE-01-04.md), bundle `renders/refinements/SCIENCE-01/04/independent-review.zip`. New CPU tools `tools/science04_geometry.py`, `_pixels`, `_height`, `_extent`, `_compare`, `_native`, `_timeline`, `_summary`, `_seam`, `_images`, `_bundle`. No engine change after checkpoint 1.

**Decisions and rationale.**
- **Controls:** extent is compared uncropped C200 → O563 with delay off on both sides (single-pass lens; O563's /02 refusal was `disk_outer_smooth` against the D3 crop). C400 and S563 separate coverage from outer material. Crop and emission time are measured on their own.
- **Height:** an independent float64 slab model (z = ±kH(ρ), k = 0/1/4/7, scenario B's α-disk H). Visibility and a steady proxy first; photometry not attempted.
- **Recommendation:** retain C200 (disclosed truncation; a creative choice for the opening) and the crop; pursue finite height as photometry next.

**Verification.**
- **Geometry:** the reference matches the reviewer's 8192² table within 2 × 10⁻⁵ and the shader masks on 99.66–99.97% of the sphere.
- **Height:** the 1024²/257 survey agrees with 512²/129 to 1.2 × 10⁻⁴ (cover).
- **Regression:** CPU 265 passed; isolated GL 349 passed; 11 freezes exact; sources unchanged. Conventional GL was skipped for headroom.
- **Native 8K:** three controls, three states. C200c's digest equals I8-DEV.

**Corrections found here.**
- **Interior reference:** the first reference counted interior rays of negative photon energy as visible; fixed. The renderer was right.
- **Mask images:** the early mask PNGs used the old reference and moved to `compare/superseded-old-reference/`.
- **Driver counters:** native attempt 1 read them after the context closed. It is kept in `native-attempt1/`, and its hashes are identical.

**Open.**
- **Before review:** nothing.
- **Still open in I9:** first-image age, thermodynamics and spectra, morphology, absolute brightness, sky gain, interior interpretation, and the bottom-pole row spread (I10).
- **Not timed:** the 8K runs, which overlapped a CPU survey.

**Next authorized action.** Independent review of SCIENCE-01/04.

### SCIENCE-01 / 04 reviewed · 2026-12-18

**Reviewer's decision.** Keep cropped C200, disclosed; extent comparison and checkpoint 1 fixes accepted in their tested scope; the emitting surface and the interior interpretation stay open. No preset or production decision.

**Confirmed here against the /04 sources:** `science04_height.cover` has no bisection despite its docstring and the report; `science04_native.py` maps 2K to 8K by 4 instead of 3.75; the report's interior explanation overstated what a negative Killing energy implies.

**Main new evidence from the review:** at 4H the steady proxy rises to +92% at the last frame, but with frequency shifts and a limb law only +16.5%; /04 held its 3 r_g value for the last 3,976 frames. The extra O563 disk light offsets half the sky light it hides at the opening.

**Next authorized action.** SCIENCE-01/05 on the owner's go-ahead: does a raised emitting surface change the visible film enough to model?

### SCIENCE-01 / 05 delivered · 2026-12-18

**Question.** Does a raised emitting surface change the visible film enough to model? Branch `science-01-iteration-05` from `38810f1` (clean but for the untracked local files).

**Done.**
- **/04 corrections** from stored results, inventory-checked: height cover had no bisection; film averages both ways; direct O563 → S563; native 16-bit statistics and the ×3.75 mapping; the interior explanation (Killing energy; positive-E rays between 122.5° and 127.8° are dark too).
- **Resume checkpoint `c7dea5d`.**
- **A float64 thin and raised surface reference** (`tools/science05_surface.py`). Checks: another integrator; the analytic plane; the shader's g and μ; convergence over grid, step and quadrature.
- **Staged transfer** over 22 radii (proxy, bolometric, limb, visible band; taper; annular; rotation).
- **A steady GPU control** (I8-DEV with `disk_flux_power = 0`) agreeing with the reference to ≤ 0.55% of the disk light.
- **Raised surfaces substituted** into it and presented through the film's display at 20 states, with a sampling bridge, seams, poles, the frames around the sample-count switches, a decomposition and film integrals.

**Results.** 4H: +5.8% visible disk light over the film, 4.6% of the sphere over 10 codes (3.8% geometric, 0.35% absorbable by exposure); 1H 0.4%; 7H 8.2%. Light separates from extent; geometry does not.

**Decision proposed.** Keep the plane, disclosed. The surface height (thermalisation 1.6–3.0 H, scattering 3.5–4.1 H in the same model) is the dominant uncertainty.

**Process notes.**
- A first study pass mislabelled slab images. It is kept in `superseded-before-68cc29d/`; light and cover were unaffected.
- Every reported number was regenerated at `68cc29d`.
- The region calibration (`tools/science05_calibration.py`) was added after the regression began.

**Verification.** CPU 278 passed, 84 skipped; isolated GL 362 passed, every file exit 0, no native crashes; conventional GL not run (14.96 GiB headroom, needs about 16.7); 11 freezes exact; sources unchanged at `68cc29d`. RTX 3050 verified by GL_RENDERER. No headset check, no production render, nothing uploaded.

**Next authorized action.** Independent review. I9 stays open. Push only on request.

### SCIENCE-01 / 05 reviewed · 2026-12-19

**Reviewer's decision.** Height of the radiating layer matters. Keep the C200 plane with the crop and the working combination; the surface is not determined. The scattering-depth surface is the next candidate, against the thermalisation proxy and 4H on one sharp-edge convention.

**Findings.**
- **Display.** Reweighting to the 16 2K anchors: 4H 4.589% over 10 codes, remainder 3.818%.
- **Solver defects reproduced:** classification at the root; a missed plane crossing on a final outward step; the delay on fast outward steps; film anchors.
- **Independent C++ survey:** scattering depth 1 gives +5.18% visible disk light over the film and +18.66% at the last frame. The thermalisation proxy gives +2.56% and +8.72%.
- **Wording to correct:** the scattering photosphere's 3.5–4.1 H range excludes the innermost knots, where τ_es,0 < 1.

**Verified here.** Archive checksums; the four STEADY layers and 36 display sources match the replay's manifest; the review patch (CRLF variant) applies as a dry run. Nothing run or applied.

**Next authorized action.** None yet: waiting for the owner on the RTX replay and the patch.

**Update.** RTX replay run 2026-12-19 (RTX 3050, GL_RENDERER checked; driver 576.28): replayed plane within 0.125 codes of the stored frames. Sphere over 10 codes against the plane, sharp edges: 14 r_g 4H 10.87% / scattering depth 9.55% / thermalisation 1.31%; 5 r_g 8.98 / 8.38 / 4.77%; horizon 4.37 / 4.19 / 3.00%; last 3.61 / 3.26 / 2.05%. Scattering depth against 4H: 0.01-0.39%. `replay-20261219-083756.zip` (18 files) kept in `renders/refinements/SCIENCE-01/05/review-of-05/replay/`, for the reviewer.

### SCIENCE-01 / 05 RTX replay reviewed · 2026-12-19

**Reviewer's decision.** The replay is accepted as a four-state display check of height sensitivity. The plane, the crop and the working combination stay as they are. The scattering-depth surface is the candidate for physical study, 4H the comparison, and thermalisation a different quantity.

**Findings.**
- **Integrity:** the returned files match the issued manifest, maps, sources and runner.
- **Scattering vs 4H:** they differ by more than 10 codes on 0.005% (14 r_g), 0.005% (5 r_g), 0.21% (horizon) and 0.39% (last frame) of the sphere.
- **Scattering vs thermal:** up to 3.94% at 5 r_g.
- **Where the change lies at the last frame:** mostly outside the forward view; 0.72% of the disk-light change is forward.
- **Sampling:** four rays per pixel move the integrated gains by at most 0.03 points, but edges vary by up to 7.9% at the end.

**Suggested next diagnostic:** matched sub-pixel coverage on both sides, side views at the last frame, and luminance before glare with nonpositive luminance separated from out-of-gamut channels.

**Next authorized action.** None: waiting for the owner's brief.

## 2026-12-19 · SCIENCE-01/06 delivered (distributed emission through the atmosphere)

**Brief.** `LOCAL-CODEX.md` in `SCIENCE-01-06-Local-Codex.zip` (logged in requirements.md; copy in `renders/refinements/SCIENCE-01/06/brief/`): take over the provisional C++ atmosphere tracer, surveys, probes and prepared display maps; validate them; apply the /05 review patch separately; run the RTX display comparison; integrate, test, document and package.

**Work.**
- **Patch (`a355c2d`).** The CRLF variant applied after `git apply --check` (the LF variant does not apply). Independent RK4 at π/32768: the fast-outward delay converges to 64.72031 (original 64.971 at π/512); the terminal plane hit at r = 189.7106 is found (the original missed it at π/512 and π/1024). /05 figures kept.
- **Tracer.** Built with MSVC through a binary-stdout wrapper, source unchanged. All supplied CSVs reproduce (≤ 4e-9). `model.dat` regenerates from the repository (≤ 3e-14); the photosphere sits at τ_es = 1.
- **Independent reference** (`tools/science06_reference.py`): 60 supplied, 800 unbiased and 157 targeted rays (inner edge, outer rim, grazing). Plane and surface ≤ 2e-5 (8e-4 on dim inner-edge rays at the last state); distributed emission median 1.4e-5, 99th percentile 0.26% at the map step. An apparent inner-edge offset was the reference's own sampling (converges onto the tracer at 16× samples). No material tracer defect; no survey rerun for a fix.
- **Convergence:** step, orbit step, N 512–1024 and 21 → 41 states within 0.05 points on the film. Free-free extinction ~1e-6. Limb slope 2.06 → 1.5: up to 1.5 points.
- **Display (RTX 3050, 576.28).** Supplied runner unchanged; control within 0.125 codes; CPU plane vs GPU plane 0.06–1.0% over 10 codes (the floor). Lossless RGB16, metrics recomputed exactly, regional split and six-direction views added (`tools/science06_analysis.py`). Maps rebuilt from source (`tools/science06_maps.py`).
- **Tests:** `tests/test_science06.py` (11): limb law and flux, table regeneration, photosphere depth, reference vs stored tracer values, the built tracer rerun, packings, regions, metrics.

**Decision (recommended, pending review).** Keep the surface; do not replace it with distributed emission on this evidence. Alternatives: replace now (rejected: within the prescribed source's uncertainty); plane only (production unchanged).

**Verification.** Regression: CPU 294 passed, 84 skipped; process-isolated GL 378 passed in 46 files, every file exit 0, no native crashes; conventional one-process GL not run (13.27 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `009edcb`.

**Open.** Prescribed source (no scattering solution, thermalisation or colour correction); coordinate height; unlit outer rim seen only at 300 r_g; ~1% unresolved structure on rare inner-edge rays; display floor 0.06–1.0%; no film-average screen percentage from five states; GPU execution time not measured; SciPy probes not run (NumPy reference instead). Open questions from /05 kept.

**Artifacts.** `renders/refinements/SCIENCE-01/06/` (brief, patch, maps, maps-rebuilt, display, analysis, cpu, regression, independent-review.zip); code in `tools/science06/`, `tools/science06_*.py`, `tests/test_science06.py`, data in `tools/data/science06/`.

**Next authorized action.** Independent review. Stop before /07, deployment or production changes. Push only on request.

## 2026-12-19 · SCIENCE-01/06 reviewed; SCIENCE-01/07 started

**Reviewer's decision on /06 (in the /07 brief).** The stationary matched comparison is accepted for the prescribed source. Vertical electron depth one stays the candidate reference surface. Distributed emission is kept as a sensitivity case, not an upper bound: there is no established bound on other source functions.

**Review findings to correct or carry.**
- **Reintegration of the main 21-state CSV over 27,000 frames:** +6.30453% volume vs plane, +5.17905% surface vs plane, +1.00468% volume vs surface (a mean of direct ratios); the dense 41-state value is +1.00275%. The six disjoint cube faces reconstruct all 45 matched threshold fractions; the 100° forward window overlaps them and must be reported separately. At the last frame, volume vs surface: forward window 0.00356% of the over-10 area, down face 46.08%.
- **The 1.5-point sensitivity** compared volume with the plane at one state; it does not bound the film-average volume vs surface gap. On the 120-ray log, the horizon V/E gains are +2.476% (slope 2.06) and +2.257% (1.5); the last are -1.228% and -1.585%, the opposite sign of the converged +6.23%. The brightest two rays supply 76.19% of the final volume light in that subset.
- **Corrections asked:** the C++ free-free switch changes both extinction and the source depth (the report said extinction only); the surface fallback where the midplane depth is below one; negative channels of positive luminance vs nonpositive luminance in I6; how the 0.05-point convergence claim was computed; signed percentage points with the estimator and grid named.

**/07 brief.** `SCIENCE-01-07-Codex.md` (logged in requirements.md; copy in `renders/refinements/SCIENCE-01/07/brief/`). Question: is keeping a single scattering surface robust when the source changes, especially near and inside the horizon? Two-basis reconstruction of the linear source family, converged grids, matched 1.5 display comparisons, a Milne benchmark, and a recommendation. Branch `science-01-iteration-07` from `d74a7ab`.

**Next authorized action.** SCIENCE-01/07 implementation through the review bundle; stop for independent review before /08.

## 2026-12-19 · SCIENCE-01/07 delivered (source dependence of surface vs distributed emission)

**Brief.** `SCIENCE-01-07-Codex.md` (logged in requirements.md): record the /06 review and correct /06; reproduce the 120-ray subsets and resolve the discrepancy; a two-basis reconstruction of the linear source family checked against independent direct evaluations; converged grids; slope sensitivity with both estimators; a Milne benchmark; matched 1.5 display comparisons; a recommendation.

**Work.**
- **Tracer** `tools/science07/atmosphere07.cpp`: the /06 tracer plus basis integrals A, B per model, direct slope, free-free coupling switch, node offsets and stratified jitter, per-ray records. Direct 2.06 = /06 to 4.5e-16; basis = direct to 1.6e-15; basis = independent reference (direct per slope) ≤ 2e-4 per state at slopes 0, 0.8, 1.5, 2.06.
- **Surveys and convergence:** 21 and 41 states, N 512–1536 (3072 at key states), ds 0.025–0.00625, orbit step, offsets, four jitter seeds; film V/E within 0.002 points, slope shifts within 0.001.
- **120-ray subsets:** regenerated identically; effective sample counts 39 → 2.2 from 14 r_g to the last frame; the brightest two rays 76.2% at the end. The −1.23% last-frame value is sampling; 75% of the last-frame volume light lies within 5% of the escape-cone edge.
- **Milne:** Feautrier solver (isotropic and Thomson), classical constants recovered.
- **Display:** both slopes from one map bake; reconstructed 2.06 maps match /06 (1-ulp rounding, a few edge pixels); two unchanged runner runs on the RTX 3050 (576.28); cross-slope analysis `tools/science07_display.py`; compact lossless RGB16 for last and 5 r_g.
- **Corrections to /06** recorded separately; the /06 report and evidence unchanged.

**Findings.** Over the film (frame means, 21 states, N 768, ds 0.0125) distributed emission adds +1.005% / +0.991% / +0.941% visible light over the depth-one surface at limb slopes 2.06 / 1.5 / 0; paired shifts −0.014 and −0.064 points, numerical spread ≤ 0.002 points. Per state V/E − 1 at 2.06 → 1.5 → 0: 5 r_g +1.51 / +1.45 / +1.19%, horizon +3.23 / +3.17 / +2.91%, last +6.24 / +6.35 / +6.77% (±0.03). Inside the horizon 61% of |V − E| (last frame) is on grazing rays through the upper atmosphere that never reach τ_v = 1. RTX display, V vs E over 10 codes at 2.06 / 1.5: 1.15 / 1.27% (5 r_g), 1.24 / 1.29% (horizon), 1.66 / 1.72% (last); the paired residual change exceeds 10 codes only on 0.038% of the sphere at the last frame (max 12.3 codes), none forward. The 120-ray discrepancy was angular sampling (effective sample count 2.2 at the last frame). Two-basis reconstruction exact (1.6e-15 vs direct; reference ≤ 2e-4 at slopes 0, 0.8, 1.5, 2.06). Milne (Thomson, computed): the 2.06 law within −1.6…+3.4%; it moves plane and surface light by +0.4…+2.6% and E/P by −0.02 points over the film.

**Decision (recommended, pending review).** Keep the surface for the film; distributed transfer selectively for the final interior; next I9 issue the upper atmosphere's vertical structure and kinematics. Alternatives: replace the surface everywhere (rejected); require a self-consistent atmosphere now (deferred).

**Verification.** CPU 303 passed, 84 skipped; process-isolated GL 387 passed in 47 files, every file exit 0, no native crashes; conventional one-process GL not run (13.69 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `076d463`.

**Open.** Prescribed linear grey source (no scattering solution, thermalisation or colour correction); Milne check on faces only; corotation at height, coordinate height; five display states; GPU execution time not measured. Open questions from /05 and /06 kept.

**Artifacts.** `renders/refinements/SCIENCE-01/07/` (brief, cpu, maps, display, analysis, regression, independent-review.zip); code in `tools/science07/`, `tools/science07_*.py`, `tests/test_science07.py`, data in `tools/data/science07/`.

**Next authorized action.** Independent review. Stop before /08, deployment or production changes. Push only on request.

## 2026-12-19 · SCIENCE-01/07 reviewed; SCIENCE-01/08 started

**Reviewer's decision on /07 (in the /08 brief).** The resolution of the 120-ray sign discrepancy and the source-slope comparison within the tested family are accepted. Main 27,000-frame V/E − 1: +1.00468% (b = 2.06), +0.99083% (b = 1.5), difference −0.01385 points; last frame at N = 3072 +6.2321% at 2.06. /06 is recorded as reviewed with the corrections supplied in /07. /07 raw results preserved.

**Interpretation corrections for the new records.**
- +6.24% is V/E − 1; the surface's shortfall relative to V is 1 − E/V ≈ 5.87%. Do not interchange denominators ("the surface misses 6.2–6.8%" in /07 used the wrong denominator).
- At the last frame (b = 2.06) rays with no E hit carry 61.27% of the integrated absolute difference, 66.61% of the net gain and 3.91% of total V light (3.90% at N = 3072). Whether they really graze the atmosphere is not yet shown: a missing hit cannot distinguish a thin column, an edge, a boundary convention or a missed event, and a small vertical depth does not imply a small line-of-sight depth.
- The forward 100° square holds 6.69% of the V–E over-10 area at the horizon and 0.00356% at the last frame; "never forward" is wrong. The slope response has exceptions outside the horizon (14 r_g). The stress-case (b = 0) jitter reaches 0.0024 points and is reported separately.
- Verified by the reviewer: both document copies, all 25 code manifest hashes, direct film ratios, the compact RGB16 comparisons (V–E over 10 at 2.06: 1.15147% at 5 r_g, 1.66301% last; paired residual change 0% and 0.03813%).

**/08 brief.** `SCIENCE-01-08-Codex.md` (logged in requirements.md; copy in `renders/refinements/SCIENCE-01/08/brief/`). Question: does the upper atmosphere require a separate interior reference? Locate the no-hit contribution, then vary the vertical profile (p = 2, 3, 1.5, matched-height controls), coordinate vs proper height and rotation aloft; a diagnostic hybrid (E on E rays, V elsewhere); matched display at 5 r_g, horizon, 1.25 r_g and last. Branch `science-01-iteration-08` from `0b6dade`.

**Next authorized action.** SCIENCE-01/08 through the review bundle; stop for independent review before /09.

## 2026-12-20 · SCIENCE-01/08 delivered (upper atmosphere and the interior reference)

**Brief.** `SCIENCE-01-08-Codex.md` (logged in requirements.md): locate the no-hit contribution; vary the vertical profile (p = 2, 3, 1.5, matched controls), coordinate vs proper height and rotation aloft; a diagnostic hybrid; converged film and interior estimates; matched display at 5 r_g, the horizon, 1.25 r_g and the last frame; a recommendation.

**Work.**
- **Tracer** `tools/science08/atmosphere08.cpp`: /07 plus the profile family (incomplete gamma; adaptive cutoff and window; matched controls), proper height, four rotation laws, per-ray diagnostics (V above the surface, missed-root search, edges, termination) and the hybrid. Defaults reproduce /07 (1e-12 on sample rays; film +1.00468%).
- **Fix during the iteration:** the chord correction first used the Gaussian curvature for every profile; the independent reference showed a 5e-4 bias for p = 3; the profile's own curvature is now used (Gaussian unchanged bit-for-bit) and every non-Gaussian survey, map and display was rerun; the superseded outputs are kept, labelled.
- **Independent reference** `tools/science08_reference.py` (tabulated density integral, 64-point proper height, own faces, 3-D kinematics): 580 rays × 6 variants; state sums ≤ 7.5e-5 at step 0.005, no hit mismatches.
- **Display:** `tools/science08/replay08.py` (replay06 generalised by manifest); one RTX run with 11 kinds per state; analysis, hit-boundary and temporal checks in `tools/science08_display.py`; compact lossless RGB16 for the last frame and 1.25 r_g.

**Findings.** At b = 2.06 the interior excess of distributed emission over the depth-one surface is genuine grazing emission from the upper atmosphere: no missed roots, deep columns or missing depth-one solutions; no-hit rays stay ≥ 3.5 H high at τ_v < 0.5 but are optically thick along the line of sight (89% of their light beyond τ = 1). At the last frame no-hit rays carry 66.6% of the net (3.91% of V), almost all on rays crossing the support's edge cylinders inside the window: the inner ISCO edge 54%, the outer rim 12%. V/E − 1 film / interior frames / last frame: Gaussian +1.005 / +4.25 / +6.24%; p = 3 +0.557 / +2.26 / +3.12%; p = 1.5 +1.592 / +7.01 / +9.96%; matched depth one p = 3 / 1.5 +0.705 / +1.303% film, +4.28 / +8.22% last; proper height and rotation aloft ≤ 0.003 points; ±5% shear −0.11 / +0.09 film, −0.38 / +0.32 last; combinations +0.51 to +1.77% film, +2.97 to +10.55% last (interaction ≤ 0.3 points). Interior frames (7.5% of the film) hold 14–16% of the film's integrated excess; 1 − E/V at the last frame 2.9–9.6%. Numerical spread ≤ 0.04 points. RTX display (5 r_g, horizon, 1.25 r_g, last), V vs E over 10 codes: Gaussian 1.15 / 1.24 / 1.11 / 1.66%, p = 1.5 up to 2.66%, p = 3 down to 0.11%; change of the signed V − E residual (p = 1.5) up to 2.63%. The hybrid (E on E rays, V elsewhere) recovers 66% of the last-frame gap but 2% at 5 r_g and seams at the hit boundary (0.9% of boundary pairs over 10 codes beyond both models).

**Decision (recommended, pending review).** One surface for the film; full distributed transfer as a selective, bracketed interior reference; the hybrid a diagnostic only; next I9 issue the inner-edge convention.

**Verification.** CPU 314 passed, 84 skipped; process-isolated GL 398 passed in 48 files, every file exit 0, no native crashes; conventional one-process GL not run (14.18 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `3b4b6d5`.

**Open.** Sharp inner and outer edges of the support (they decide most of the interior excess); diagnostic profiles only; prescribed source; four display states and no rendered sequence; GPU execution time not measured. Open questions from /05–/07 kept.

**Artifacts.** `renders/refinements/SCIENCE-01/08/` (brief, cpu, maps, display, analysis, regression, independent-review.zip); code in `tools/science08/`, `tools/science08_*.py`, `tests/test_science08.py`, data in `tools/data/science08/`.

**Next authorized action.** Independent review. Stop before /09, deployment or production changes. Push only on request.

## 2026-12-20 · SCIENCE-01/08 reviewed; SCIENCE-01/09 started

**/08 review (received with the /09 brief).** Accepted for the tested atmosphere family and the reference decision: E for the film; V the selective interior reference across profile tails; Hy a diagnostic only. Attribution to a specific boundary left open. Requested corrections (flag overlap, label moves, bit identity, weighted statements, film range from +0.5103%, Hy recovery 10.99% integrated vs 20.74% frame-mean ratio, 2,024 strict interior frames) reproduced from the /08 surveys and recorded in `docs/SCIENCE-01-08-corrections.md`.

**/09 brief.** `SCIENCE-01-09-Codex.md` (logged in requirements.md; copy in `renders/refinements/SCIENCE-01/09/brief/`). Question: which disk boundary actually changes the interior view? Ordered crossings and radial light bins; paired C2 tapers of each edge and both, matched sharp displacements and source-off controls; factorial against the profile spread for p = 2, 1.5, 3; convergence; 21- and 41-state film; matched RTX display at the opening, horizon, 1.25 r_g and the last frame. Branch `science-01-iteration-09` from `cdd021b`.

**Next authorized action.** SCIENCE-01/09 through the review bundle; stop for independent review before /10.

## 2026-12-20 · SCIENCE-01/09 delivered (disk boundaries and the interior view)

**Work.**
- **Tracer** `tools/science09/atmosphere09.cpp`: /08 plus the E/V support, search padding, source masks, a mirrored black inner wall (control), radial light bins split at the bin edges, and an ordered crossing scan independent of the window and depth cap. Defaults reproduce /08 bit for bit (44 fields), the 21-state survey and the /08 maps (float32 identical).
- **Edges** `tools/science09_edges.py`: C2 tapers with H and T held, face recomputed, τ0 = 1 row inserted; removed-column-matched displacements; refined radial table.
- **Grids:** main (baselines, tapers, displacements, source-off, tails), extra (outer zero-width limit at 300…14 r_g; 41 states), convergence (seven settings), mirrored-wall controls.
- **Probes:** 384 rays × 12 variants against the independent reference; the deepest-τ rays at the inner column and one grazing hit resolved at step 0.00125 and 262,144 samples.
- **Display:** one RTX run (`replay08.py` unchanged), 15 kinds per state at five states; control equal to /08 to 0 codes. An earlier attempt stopped at the runner's print step (missing volume-vs-plane pair); the pair was added to the manifest and the run repeated; the aborted folder is kept, labelled.

**Findings.** No disk boundary measurably changes the interior view. C2 tapers of the column at the inner edge (0.05, 0.25, 1 r_g) and the outer rim (1, 5, 20 r_g), alone and together, with H and T held and E recomputed (no face where τ0 ≤ 1), change D = V − E at the interior states by at most 0.03% of P (last-frame baseline 7.40%; profile spread ±4–5 points), additively (interaction ≤ 1e-5 points), for p = 2, 1.5 and 3; the strict-interior film V/E − 1 by ≤ 0.04 points; on the RTX display the signed V − E residual by ≤ 0.042% of the sphere over 10 codes at the last frame (V vs E 1.66%). Numerical spread of those changes 0.01–0.02 points. The no-hit light is emitted at 8–40 r_g (median 15–17 r_g at the last frame, 0.003% below 7 r_g); the /08 'inner edge 54%' was a geometric label. The inner column is self-tapered: 6–7 r_g supplies 3.6% of the last-frame residual. The outer rim matters only at the opening: a taper replaces the black-wall convention by a lit lateral face, V/E − 1 at 300 r_g +0.35% (20 r_g taper) to +35.6% (0.05 r_g), with no convergent zero-width limit; film frame mean +0.03 to +0.27 points, integrated ≤ 0.007, strict interior ≤ 0.006; display ≤ 0.16% of the sphere over 10 codes at the opening. A sharp inner displacement exposes a hot lateral face (D ×76 of P) unless the black-wall rule is mirrored at the inner edge (then +0.37% of P).

**Decision (recommended, pending review).** Decision unchanged: the depth-one surface for the film; full distributed transfer as the selective interior reference bracketed over the vertical tail; the hybrid a diagnostic only. Next I9 question (not started): the vertical structure of the upper atmosphere at 8–40 r_g; the outer-rim treatment second, only if the opening frames carry a scientific claim; plunging-region gas untested.

**Verification.** CPU 331 passed, 84 skipped; process-isolated GL 415 passed in 49 files, every file exit 0, no native crashes; conventional one-process GL not run (13.74 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `55140dd`.

**Open.** Lateral edge structure (the source depends on vertical depth only); no gas inside the ISCO or beyond 200 r_g; the vertical tail; prescribed source; five display stills, no display sequence; GPU execution time not measured.

**Artifacts.** `renders/refinements/SCIENCE-01/09/` (brief, corrections, cpu, tables, maps, display, analysis, regression, independent-review.zip); code in `tools/science09/`, `tools/science09_*.py`, `tests/test_science09.py`, data in `tools/data/science09/`.

**Next authorized action.** Independent review. Stop before /10, deployment or production changes. Push only on request.

## 2026-12-20 · SCIENCE-01/09 reviewed; SCIENCE-01/10 started

**/09 review (received with the /10 brief).** Accepted: the /08 corrections; smooth column changes near either boundary have a small interior effect compared with the vertical profile; E for film comparisons, V selectively for the interior, Hy diagnostic. Corrections reproduced from the /09 outputs and recorded in `docs/SCIENCE-01-09-corrections.md`.

**/10 brief.** `SCIENCE-01-10-Codex.md` (logged in requirements.md; copy in `renders/refinements/SCIENCE-01/10/brief/`). Question: can the disk support the atmosphere we render? Reproduce the force check; solve a minimal grey hydrostatic vertical structure with one heating and one gravity alternative; carry it through the film transfer with a tabulated-Gaussian control, independent rays, convergence, 21/41-state playback and matched RTX display. Branch `science-01-iteration-10` from `8eb29f0`.

**Next authorized action.** SCIENCE-01/10 through the review bundle; stop for independent review before /11.

## 2026-12-20 · SCIENCE-01/10 delivered (vertical support of the scattering atmosphere)

**Work.**
- **Structure** `tools/science10_vertical.py`, `tools/science10_structure.py`: force check (analytic and numerical), force residuals of the Gaussian and p = 1.5, 3 against column and height, the grey hydrostatic solver (RK4 shooting in ln column with the exact isothermal tail; second method shooting from the midplane in height), heating and gravity alternatives, profile tables for all 199 rows, MIXED fallback tables, an RMS-matched Gaussian control.
- **Tracer** `tools/science10/atmosphere10.cpp`: the /09 tracer with tabulated vertical shapes (vprof) and skin splitting (vsplit). Without vprof bit-identical to /09; the tabulated Gaussian reproduces /09 to every printed digit.
- **Reference** `tools/science10_reference.py`; **probes** 256 rays × 5 profiles; the tracer converged, the 65,536-sample reference approaching it at 262,144 samples.
- **Grids:** 21-state surveys of the Gaussian control, RMS-matched Gaussian, solved, quadratic heating, relativistic gravity and three fallbacks; 41-state solved and Gaussian; nine numerical settings. A watcher meant to start the convergence runs after the main grid resolved `bash` to WSL and did not start them; they were started by hand (log kept).
- **Display:** one RTX run (`replay08.py` unchanged), seven kinds at the opening, 14 r_g, the horizon, 1.25 r_g and the last frame; controls equal /09 to 0 codes. R = 1 has no /05 presentation calibration and is not a distinct case.

**Findings.** Under the brief's closure (constant heating per mass, grey Eddington, gas plus radiation) the Gaussian half column of RMS height H lacks 37.03-37.27% of its weight in support at 8-40 r_g (analytic and numerical agree; the disk is radiation dominated and the one-zone H assumes a mean height H). The grey hydrostatic solution with the one-zone column is a near-uniform slab up to about Gamma H with a gas skin of width 0.02-0.03 H: tau_es = 1 at 1.06-1.15 H against 3.53-3.69 H for the Gaussian, RMS height 0.58 H; all 199 rows supported, none inverted; a second method, the isothermal analytic limit and mesh and top-boundary refinement agree to 1e-7. Quadratic heating gives a similar photosphere but an 80-87% inverted (unstable) column; relativistic vertical gravity compresses it to 0.76-1.05 H. In the film transfer (all else as /09) V and E nearly coincide: V/E - 1 +0.027% over the film, +0.093% in the strict interior, +0.109% at the last frame (Gaussian +1.005 / +4.250 / +6.240%), no-hit share of V 0.010%; but E itself falls: E/P - 1 +1.489% over the film, +4.579% interior, +5.040% last (Gaussian +5.179 / +16.454 / +18.625%), outside the /08 family (p = 3 +4.188% film). An RMS-matched Gaussian takes 61% of the last-frame V - E residual and 63% of the E change; the shape takes the rest. Numerical spread <= 0.04 points (E, V changes), +-0.005 points ((V - E)/P); 41 states within 0.004 points. RTX display (sphere over 10 codes): E solved vs E 1.9-3.3% inside the horizon and 2.8% at 14 r_g, V solved vs V 3.2-6.0%, V vs E under the solved structure <= 0.006% (Gaussian 1.24-1.66%). MIXED outer fallback (old Gaussian beyond 150 r_g) restores up to 1.27% of P of V - E at the last frame, depending on the transition width.

**Decision (recommended, pending review).** Keep E for film comparisons, with its height from a supported structure (V and E agree to 0.03% over the film once supported); keep full V as the selective interior reference only for atmospheres extended beyond gas and radiation support, reported as a bracket from the solved structure to the Gaussian or p = 1.5 family; revise the tested profile range (parameterise by support or photosphere height, not tail shape at fixed RMS H). Next I9 question (not started): the non-thermal (magnetic or turbulent) vertical support of the 8-40 r_g annuli, which places the photosphere between 1.1 H and about 3.5 H.

**Verification.** CPU 342 passed, 84 skipped; process-isolated GL 426 passed in 50 files, every file exit 0, no native crashes; conventional one-process GL not run (13.76 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `08c5f0a`.

**Open.** Non-thermal (magnetic, turbulent) support; grey LTE closure; heating profile (quadratic law unstable); one-zone column; the disk beyond 200 r_g; prescribed visible source; five display stills; GPU execution time not measured.

**Artifacts.** `renders/refinements/SCIENCE-01/10/` (brief, corrections, structure, cpu, tables, maps, display, analysis, regression, independent-review.zip); code in `tools/science10/`, `tools/science10_*.py`, `tests/test_science10.py`, data in `tools/data/science10/`.

**Next authorized action.** Independent review. Stop before /11, deployment or production changes. Push only on request.

## 2026-12-20 · SCIENCE-01/10 reviewed; SCIENCE-01/11 started

**/10 review.** Accepted conditional on the grey static model with its prescribed visible source; reviewer checks recorded apart from the local tests; clarifications (deficit stated two ways, V/E against E/P, the small no-hit light and its radial split, display small area and peaks, the skin tail, inversion as a warning, neither height a bound) recomputed from the archived /10 outputs in docs/SCIENCE-01-10-clarifications.md.

**/11 brief.** `SCIENCE-01-11-Codex.md` (logged in requirements.md; copy in `renders/refinements/SCIENCE-01/11/brief/`). Question: what additional vertical force reproduces the old extended atmospheres, and when does V differ materially from E?

## 2026-12-21 · SCIENCE-01/11 delivered (added vertical support and the image)

**Decision.** keep E as the film reference with its height from a stated support assumption; selective V for interior frames when support is concentrated near the photosphere or the tail is extended (the same E height hides V − E changes of +0.28 to +6.88 points of P at the last frame); the support level is not constrained, so carry E/P as a height-parameterised sensitivity. P frozen; no production switch. Next I9 question (not started): the photosphere height and gradient at 8–40 r_g in a magnetically supported scenario-B disk with its column, calibrated against radiation MHD.

**Findings.** The old Gaussian's photosphere height (3.53–3.72 H) needs an extra upward force of 72–73% of gravity at τ_es = 1, equivalent to uniform support f ≈ 0.71 of gravity (70% of the weight) or to f_skin ≈ 0.72 above τ ≈ 10 (0.9–1.7% of the weight, interior a 0.6 H slab). E/P follows the photosphere height (last frame +5.04% at f = 0, +17.61% at f = 0.7, +29.69% at f = 0.8; film +1.49 / +4.93 / +7.55%); V/E follows the structure above it: at identical E the last-frame V/E − 1 is +0.34% (uniform), +1.01% (skin), +5.95% (Gaussian tail). Uniform support to f = 0.8 keeps V/E − 1 ≤ 0.17% over the film. The radiation-dominated vertical equations are exponentially ill-conditioned (relaxation replaces shooting); the /10 row interpolation misplaced the thin E surface (fixed by aligned blending, ≤ 0.009 points at zero force). RTX display at the last frame, V vs E over 10 codes: 0.15% (uniform), 0.35% (skin), 1.60% (Gaussian tail); E at f = 0.7 vs f = 0, 1.8%.

**Approach.** Inversion of the Gaussian, p = 1.5 and p = 3 under the /10 closure (analytic and numerical); a bounded force fraction f(μ) Qz in the /10 vertical equations with an updated isothermal tail; relaxation solver (shooting kept as the second method; it cannot reach the root at 8-40 r_g in supported cases); constant, skin and body laws, a row-matched skin law and a height-matched Gaussian at the f = 0.7 heights, radial selection and relativistic gravity; a tracer option (atm11 `vblend=1`) aligning rows at their depth-one heights; 16-case screen at N = 384, 14 full surveys, 41-state checks, numerics including N = 1536; 292 key rays against an independent reference with a fine check; RTX stills at 14 r_g, the horizon, 1.25 r_g and the last frame.

**Alternatives considered.** One support fraction for the film (no evidence selects it); V everywhere (unnecessary under declining-density support); calibration on published radiation-MHD runs (different mass, column, radius and regime; context only).

**Verification.** CPU 352 passed, 84 skipped; process-isolated GL 436 passed in 51 files, every file exit 0, no native crashes; conventional one-process GL not run (14.82 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `00fefa4`. The Gaussian display controls equal /10 to 0 codes; the bundle checks are listed in the report.

**Open issues.** The support level and its depth distribution are unconstrained; the one-zone column is held fixed; force laws are illustrative; seven unmatched rows at 6.03-6.12 r_g (weight 1.8e-5); a photon-ring ray needs 4,096 orbit steps per π.

**Artifacts.** `renders/refinements/SCIENCE-01/11/` (brief, clarifications, structure, checks, cpu, tables, maps, display, analysis, regression, independent-review.zip).

**Next authorized action.** Independent review of SCIENCE-01/11; stop before /12. Push only on request.

## 2026-12-21 · SCIENCE-01/11 reviewed; SCIENCE-01/12 started

**/11 review.** Accepted the /10 clarifications and /11 as a conditional study; reviewer checks recorded apart from local tests; clarifications recomputed in docs/SCIENCE-01-11-clarifications.md (f70 vs hg70 V 1.51874% over 10 codes; skm70 positive density slope 0.61-0.65 H; local height derivatives 11.19 and 2.04 replacing the /11 exponential-sensitivity inference).

**/12 brief.** `SCIENCE-01-12-Codex.md` (logged in requirements.md; copy in `renders/refinements/SCIENCE-01/12/brief/`). Question: can the disk column and support be constrained together?

## 2026-12-21 · SCIENCE-01/12 delivered (column and support)

**Decision.** E stays a conditional film reference (support acting in optical depth, a stated photosphere height, any column 0.04-1 x: V/E <= 0.26% film, <= 1.11% last); selective V for shelf-like atmospheres (skin, column-fraction, extended tails); support level and distribution unconstrained, so keep the conditional range; stop force-law sweeps. Next I9 question (not started): validity of the prescribed thermal source where E forms (scattering-dominated, non-LTE, colour correction).

**Findings.** The /11 row blending lost or double-counted column (g(0) down to 0.921 at the inner edge, 0.967 in the radial transition); a column-preserving anchored blending (atm12 vblend=2) fixes it, and the error was optically hidden (photosphere heights within 0.007 H, film <= 1e-5 points, stills <= 0.1 code). At fixed support in absolute optical depth, reducing the one-sided column to 0.1 or 0.04 changes the photosphere by -0.02 to -0.20 H and the last-frame E/P by -0.09 to -0.59 points and V/E by +0.09 to +0.30 points. Attaching the same skin support to the column fraction instead drops the photosphere to 1.5 H at C = 0.1, E/P by 9.3 points and raises V/E to +8.98% at the last frame (+2.17% film). Jiang et al. 2019 (free full text) publishes no inner profiles; its Rosseland polar-path depths and ~6 deg photosphere are not comparable observables. RTX last frame, V vs E over 10 codes: 0.15-0.19% (uniform), 0.28-0.29% (skin), 1.49% (column-fraction).

**Approach.** Column diagnostics of the /11 blending on the actual tables and against direct off-grid solves; anchored column-preserving blending in a new tracer mode with an independent reference; literature conventions table and a polar-path diagnostic; column multiplier C = 1, 0.3, 0.1, 0.04 for none, uniform, skin (absolute depth) and the column-fraction control at ten annuli; reduced-column tracer tables; screen and 13 full surveys with 41-state checks and refinement; RTX stills at 14 r_g, the horizon, 1.25 r_g and the last frame.

**Alternatives considered.** Calibration on published runs (no usable profiles); more force-law sweeps (no further constraint); adopting a reduced column (thermalisation unverified).

**Verification.** CPU 359 passed, 84 skipped; process-isolated GL 443 passed in 52 files, every file exit 0, no native crashes; conventional one-process GL not run (12.49 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact; sources unchanged at `b655606`. Display controls equal /11 to 0 codes; bundle checks in the report.

**Open issues.** Support level and depth attachment unconstrained; thermalisation at low column; the next I9 question is the thermal source where E forms.

**Artifacts.** `renders/refinements/SCIENCE-01/12/` (brief, clarifications, interp, column, path, cpu, tables, maps, display, analysis, regression, independent-review.zip).

**Next authorized action.** Independent review of SCIENCE-01/12; stop before /13. Push only on request.
## 2026-12-21 · SCIENCE-01/12 reviewed; SCIENCE-01/13 started

**/12 review.** Accepted as a conditional sensitivity study; reviewer checks recorded apart from local tests; clarifications in docs/SCIENCE-01-12-clarifications.md (skin vs skinmu E 1.33406% / V 0.05837% over 10 codes; mixed face interval 6.000129-6.000166 r_g bounded at <= 6.6e-8 % of light; skinmu refinement converged to about 0.02 points).

**/13 brief.** `SCIENCE-01-13-Codex.md` (logged in requirements.md; copy in `renders/refinements/SCIENCE-01/13/brief/`). Question: does the prescribed source predict the light that escapes?

## 2026-12-21 · SCIENCE-01/13 delivered (escaping spectrum)

**Decision.** E stays the film reference for geometry and relative light with a stated spectral uncertainty (E/P interior +-3.5 points, film mean +-0.3); the prescribed blackbody stays a labelled artistic source, neither confirmed nor replaced; no colour factor. Next I9 decision (not started): whether to solve an energy-conserving (radiative-equilibrium) LTE temperature before any spectral source enters the film.

**Findings.** The solved spectra (free-free + electron scattering, Feautrier, fixed /12 temperature) fail energy closure in every case (free-free C = 1 +36-40% from hot deep layers; reduced columns 0.47-1.06 x F0, grey 0.12-0.99); they are not diluted blackbodies (free-free fits 8-21% rms) and darken less toward the limb (b ~ 1.5-1.75 at 550 nm against 2.06). Optical free-free light thermalises near tau_es 1-3, the bolometric light at tau_es 12-90; the /12 one-zone tau* tracked only the uniform profile. In the film the solved spectra lower E/P - 1 in every case: film mean by 0.08-0.32 points, strict interior by 0.5-2.2, last frame by 0.8-3.5 (skin70-C0.1 +16.53% -> +13.06%); raw, flux-normalised and cool-masked variants agree within 0.35 points; the cause is the non-Planck spectral shape sampled at E's larger Doppler factors. Absolute brightness (E_new/E0 0.31-1.03) and colour are conditional on the failed energy budget. On identical selected rays V and E change alike (V_new/V0 = E_new/E0 within 0.01-0.02); no-hit V light dims to 0.34-0.43. RTX display: the spectral change covers 2.9-9.5% of the sphere over 10 codes, 10-30x the change between support laws; coverage unchanged; controls equal /12 to 0 codes. A first pass clamped g at 4 (the film reaches 8.63) and was superseded (kept as *-g4).

**Approach.** Grey and free-free depths for 16 structures at ten annuli; a Feautrier finite atmosphere benchmarked analytically and against /07 Milne; the reviewer table reproduced within its convergence spread; full-continuum energy budgets and diluted-blackbody fits; emergent angular spectra at 33 radii per structure with 6 withheld; per-ray re-weighting of the frozen film P and E (21 states, N 768) with attribution; spectral V on 168 selected rays per case; RTX stills at the opening, horizon, 1.25 r_g and last frame.

**Revision within the iteration.** The first pass tabulated ln g only to ln 4 and wavelengths to 5,000 nm while the film reaches g = 8.63; the absolute control exposed it (-17% at the last frame). Grids widened, tables, film, rays, maps and display rebuilt; the control closes within 1.2%; a test guards the range; superseded outputs kept as `*-g4/`.

**Alternatives considered.** Adopting the solved spectra or a colour factor as the film source (energy closure fails); film-wide spectral V (impractical here; selected rays instead).

**Verification.** CPU 368 passed, 84 skipped; process-isolated GL 452 passed in 53 files, every file exit 0, no native crashes; conventional one-process GL not run (10.65 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact (temporal02 verified in a standalone rerun after an in-run MemoryError at 2.9 GiB free); sources unchanged at `f98bd75`. Display controls equal /12 to 0 codes; bundle checks in the report.

**Open issues.** Energy closure of the solved atmospheres; cool annuli outside the continuum model; film-wide V under a spectral source.

**Artifacts.** `renders/refinements/SCIENCE-01/13/` (brief, clarifications, depths, transfer, source, cpu, tables, vrays, maps, display, analysis, regression, superseded *-g4, independent-review.zip).

**Bundle.** independent-review.zip 51.1 MiB, 194 entries: CRC, duplicates, identical report and clarifications, no local paths, patch on 74e505e, compact RGB16 exact, reconstruction exit 0; 583 files kept local with hashes.

**Next authorized action.** Independent review of SCIENCE-01/13; stop before /14. Push only on request.

## 2026-12-21 · SCIENCE-01/13 reviewed; SCIENCE-01/14 started

**/13 review.** Accepted as a fixed-temperature transfer experiment; corrections in docs/SCIENCE-01-13-clarifications.md (thermalisation depths, tail bound, withdrawn uncertainty reading).

**/14 brief.** `SCIENCE-01-14-Codex.md` (logged in requirements.md; copy in `renders/refinements/SCIENCE-01/14/brief/`).

## 2026-12-22 · SCIENCE-01/14 delivered (thermal balance)

**Decision.** Keep E as the geometric film reference with the prescribed source labelled as such; adopt no spectrum from /13 or /14. Next I9 decision (not started): include Compton exchange in the coupled transfer and energy equations, uniform heating first, or stop pursuing a physical source for the film.

**Findings.** Uniform heating is inadmissible for the free-free continuum: T >= (q0/(A rho))^2 diverges in tenuous gas at every radius and structure (mass above 1e6 K 1.1e-7 to 2.7e-3), although the global flux still closes. Two controls that move <= 0.5% of the power close the budget at all radii solved (surface 6.5e-4, depth 6.7e-4 F0, worst layer 8.1e-3), removing the /13 flux defects. The balanced optical flux is 28-50% of a T_eff blackbody (550 nm, 14.149 r_g); visible light agrees between controls within 4%, but the infrared that Doppler shifts bring into the film does not for skin70 (2 um 0.67 against 0.53). Film: E_new/E0 0.25-0.64; skin70 last-frame E/P - 1 +16.53% -> +12.92% (rho) / +14.24% (ramp), skinmu +7.29% -> +6.50 / +6.59%, none-C1 +5.04% -> +4.40 / +4.46%. V/E - 1 at the last frame falls slightly and agrees between controls (skin70 +1.06% -> +0.46 / +0.41%; skinmu +8.98% -> +7.56 / +7.80%). Omitted Compton exchange amounts to 0.21-0.25 F0 (reduced columns) and 1.3-3.7 F0 (C = 1), would cool the rho control's hot layers and warm the ramp's cold ones, and removes the divergence.

**Approach.** The analytic bound before any iteration, scanned over 39 radii; a coupled transfer and energy solver on fixed columns with refinements and a second guess; energy-balanced tables in the /13 format; one trace of 21 states re-weighted by every source; a stratified probability sample for V; RTX stills at the opening, horizon, 1.25 r_g and last frame.

**Corrected within the iteration.** The frequency grid tied to T_eff missed hot layers at the inner edge (now sized from the bound, tested); the V control variate was unbounded at the cool inner edge (now clipped); a first replay stopped on a missing pair in the manifest (log folder kept).

**Alternatives considered.** Adopting one control, capping the temperature, rescaling the flux, or iterating the density first (see docs/DECISIONS.md).

**Verification.** CPU 378 passed, 84 skipped; process-isolated GL 462 passed in 54 files, every file exit 0, no native crashes; conventional one-process GL not run (14.9 GiB commit headroom, the suite needs about 16.7; all its tests ran isolated); all 11 freezes exact on the first attempt; sources unchanged at `a35641f`. Display controls equal /13 to 0 codes; bundle checks in the report.

**Open issues.** Compton exchange; heating profile; bound-free opacity; cool annuli; density consistent with the new temperature.

**Artifacts.** `renders/refinements/SCIENCE-01/14/`.

**Next authorized action.** Independent review of SCIENCE-01/14; stop before /15. Push only on request.

## 2026-12-22 · SCIENCE-01/14 reviewed; SCIENCE-01/15 started

**/14 review.** Accepted as a conditional free-free energy experiment. The review showed that the V estimate depended on the estimator; two errors in the V integration were found and repaired (docs/SCIENCE-01-14-clarifications.md).

**/15 brief.** `SCIENCE-01-15-Codex.md` (logged in requirements.md; copy in `renders/refinements/SCIENCE-01/15/brief/`).

**Owner's instruction on waiting (same day).** No repeated polling of long jobs: run them in the background with one local watcher and resume on completion, error or stall.

## 2026-12-22 · SCIENCE-01/15 delivered (Compton exchange)

**Decision.** Keep the prescribed source in the film, labelled, and E as the geometric reference. The uniform-heating Compton source is the first that closes the energy budget without an arbitrary control; use it only as a labelled comparison source. Next I9 decision (not started): add bound-free opacity to the same solver (hydrogen alone is 1.0-1.8 x free-free at 550 nm in the photosphere), or close the physical-source question.

**Findings.** With Compton exchange the original uniform heating gives a finite, converged atmosphere on every fixed column and radius solved (387 states over five structures; emergent flux within 7.1e-6 F0 and local balance within 2.1e-8 F0 where T_eff >= 1e4 K); at zero coupling it fails as in /14, and T_top scales as 1/lambda. Supported domain 6.124-72.68 r_g (theta_e <= 6.1e-4); only the innermost 0.003 r_g is relativistic, in gas already excluded as too cool. Uniform heating leaves the skin above tau_es 0.01 out of force balance (up to 2.4 g). The /14 gap between heating controls does not close for skin70 (rho/ramp at g = 7: 1.77 -> 1.74): the ramp withholds heat from the photosphere itself (tau_es < 2.4), while uniform and rho agree within 7%. Film, last frame, uniform heating: skin70 E/E0 0.669 and E/P - 1 +12.95% (ramp 0.466, +14.25%), skinmu 0.520 and +6.56%, none-C1 0.497 and +4.41%. Compton exchange changes the stills by <= 3 codes against /14 for the same heating law. V integration repaired (path step; table source read at equal column fraction): the published /14 V/E values were 0.4-0.8 points too low; now V/E - 1 at the last frame is +0.83% (skin70), +7.91% (skinmu), +0.21% (none-C1) under uniform heating, and hardly depends on the heating law (<= 0.16 points).

**Approach.** A conservative detailed-balance form of the exchange, tested in a closed box; Newton solution of radiation and temperature at every depth; coupling strength 0 to 1 and continuation; separate refinements and starting states; cached states over 39 radii and three heating laws; the /14 traced rays re-weighted; V on a path refined by optical depth with a table reader checked against a known answer; RTX stills at four states.

**Corrected within the iteration.** The first V pass read the tables 0.36-0.88% too dim (found because V fell below E in none-C1); the frequency grid at the cold inner edge exceeded double precision; the /14 expectation that exchange would pull the heating controls together was wrong.

**Alternatives considered.** See docs/DECISIONS.md.

**Verification.** On `fe45bd1`: CPU 387 passed, 84 skipped; process-isolated GL 471 passed in 55 files, no native crashes; all eleven freezes exact. Conventional one-process GL not run (13.3 GiB of commit headroom against about 16.7 needed). Display controls equal /14 to 0 codes; bundle checks in the report.

**Open issues.** Bound-free opacity; the heating profile in the photosphere; density consistent with the new temperature; cool annuli.

**Artifacts.** `renders/refinements/SCIENCE-01/15/`.

**Next authorized action.** Independent review of SCIENCE-01/15; stop before /16. Push only on request.

## 2026-12-22 · Remote to be kept up to date

**Owner's instruction.** "push and keep the remote repo up to date". This replaces "push only on request".

**Applied as.** After each completed iteration, scan the new commits for credentials, machine paths, personal data and large files, then push all branches as fast-forwards. No force pushes. `main` stays at DISK-01/04 until the owner moves it. `renders/` and the review ZIPs stay local.

**Scan before this push.** 123 commits on 32 branches not yet on the remote (RING-01/02 to SCIENCE-01/15): no credentials, machine paths or e-mail addresses in the files; largest file 0.9 MiB. The author e-mail is in the commit metadata, as on the branches already public. `tools/data/atmospheres/library.npz` derives from public STScI grids that state no licence and ask for citation (given in its README).

**First attempt failed.** GitHub rejected the saved sign-in; a new one through Git Credential Manager is needed from the owner.

**Review bundle.** `renders/refinements/SCIENCE-01/15/independent-review.zip` was built at `29cdd3f`; this entry is the only later change.

## 2026-12-22 · Pushing on hold

**Owner's instruction.** "ignore pushing as of now". This suspends the entry above: no push until the owner asks again.

**State.** Nothing was pushed: both attempts ended at the GitHub sign-in. The remote still has 17 branches, up to RING-01/01. 33 local branches are not on it (the entry above says 32; that count was wrong).

## 2026-12-22 · All branches pushed

**Owner's instruction.** The owner asked to try the push again, which lifts the hold above and restores the instruction to keep the remote up to date.

**Result.** 33 branches added (RING-01/02 to SCIENCE-01/15). All 50 branches on the remote were compared with the local ones and are identical. No force; `main` unchanged at DISK-01/04.

## 2026-12-22 · SCIENCE-01/15 reviewed; SCIENCE-01/16 delivered (recombination and bound-free opacity)

**/15 review.** Accepted as a conditional Compton-exchange experiment. Its corrections are in docs/SCIENCE-01-15-clarifications.md.

**/16 brief.** `SCIENCE-01-16-Codex.md` (logged in requirements.md; copy in `renders/refinements/SCIENCE-01/16/brief/`). It excludes pushing, publishing and destructive cleanup.

**Decision.** Keep the prescribed source in the film, labelled, and E as the geometric reference. For physical comparisons use the source with bound-free opacity (model C or D) instead of /15's. Next I9 decision (not started): let the density respond to the solved temperature and opacity, or close the physical-source question.

**Findings.** LTE recombination alone changes the film's light by at most 3.1% where all controls pass. Hydrogen bound-free opacity raises it by 26-114% at the last frame (E/E0 0.888 skin70, 0.654 skinmu, 1.065 none-C1) and by 53-91% at the opening on the credible domain: the photosphere absorbs the disk's own ultraviolet light, cool layers warm (68 r_g 7,700 -> 10,900 K) and Compton exchange falls from 0.105 to 0.024 F0 at 14 r_g. The heating law stops mattering for skin70 (ramp against uniform at the last frame -30.4% -> -0.4%; within 6% in the band even with a tenth of the hydrogen opacity). E/P - 1 at the last frame stays +13.9% / +6.8% / +4.7%. V/E - 1 at the last frame under C: +0.90 +- 0.02% (skin70), +8.21 +- 0.10% (skinmu), +0.38 +- 0.09% (none-C1), against +0.88, +7.89 and +0.24% under A. Credible domain 6.1-100 / 6.1-108 / 6.1-93 r_g; 45-52% of the solved light at the opening and 0.5-0.8% at the last frame lies outside it. LTE is doubtful at 7-43 r_g in skin70 (n = 2 and 3 populations 2-3.4x), and metals could move the 14 r_g band by up to 12-24%. 987 of 1,097 states accepted (77 of them balanced but outside /15's strict stopping rule); failures at 6.03-6.15 r_g and beyond 108-147 r_g recorded.

**Approach.** Matched controls A to D and N on the unchanged /12 columns; ionisation solved inside the joint Newton iteration; photoionisation edges on frequency-cell faces; numerical acceptance kept apart from physical coverage; 153 starting states, linear stability, 81 refinements, 62 withheld-radius solves; matched opacity tests for metals and non-LTE; the /14 rays re-weighted; V with paired draws; RTX stills at four states.

**Corrected within the iteration.** Newton oscillation at the foot of the hot skin; singular matrices from cold starts; a stopping rule that rejected balanced states; interpolation errors up to 5.9% near 40 r_g found by extra withheld radii (film effect at most 0.16%); several figures in the first draft of the report, checked against the records before delivery.

**Alternatives considered.** See docs/DECISIONS.md.

**Verification.** On the final sources `5e24c69`: CPU 405 passed / 84 skipped; process-isolated GL 489 passed in 56 files, none skipped, no native crashes; all eleven freezes exact on the RTX 3050. The conventional one-process GL run was skipped (12.7 GiB of commit free, about 16.7 needed). RTX stills at four states: controls equal /15's to 0 display codes; at the last frame C against the prescribed source changes 3.2% of the sphere by more than 10 codes (skin70), and ramp against uniform heating under C changes none. A table scan found invalid cells in one failed state and 42 other rows, none at a wavelength the film uses.

**Open issues.** Density response (force residual up to 0.6 g just below the photosphere at 6.3 r_g); non-LTE populations at 7-43 r_g; metals; the opening's cool annuli. C: is near the 40 GiB cleanup threshold; nothing was deleted because the brief forbids it.

**Artifacts.** `renders/refinements/SCIENCE-01/16/`.

**Next authorized action.** Independent review of SCIENCE-01/16; stop before /17. Do not push /16 until the owner says so.

## 2026-12-22 · SCIENCE-01/16 pushed

**Owner's instruction.** After the delivery the owner approved pushing the SCIENCE-01/16 branch, which lifts the hold in the entry above.

**Result.** `science-01-iteration-16` was added to the remote without force, after a scan of its commits for credentials, machine paths, personal data and large files found nothing. `main` is unchanged at DISK-01/04. The report's line "Nothing is pushed" describes the state at delivery and is kept, so that the report stays identical to the copy in the review bundle.

**Next authorized action.** Independent review of SCIENCE-01/16; stop before /17.
