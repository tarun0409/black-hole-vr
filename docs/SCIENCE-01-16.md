# SCIENCE-01/16 · Does recombination change the light seen during the fall?

Analysis only. Production, presets, shaders, defaults, the C200 plane P, combination `65a8995d90f64873`, master and Phase 6 are unchanged. The film keeps the prescribed source, and E stays the labelled geometric reference. Nothing is pushed or published. Branch `science-01-iteration-16` from the completed /15 tip `82b1528`. Brief: verbatim in requirements.md. /15 review: [SCIENCE-01-15-clarifications.md](SCIENCE-01-15-clarifications.md).

## Decision

**Counting free electrons correctly changes little. Adding hydrogen photoionisation changes a lot: the disk is 26–114% brighter at the last frame than in /15, and the choice of heating law stops mattering for skin70. The accuracy of E does not change materially.**

Models: **A** fully ionised (= /15), **B** ionisation balance, **C** = B + hydrogen bound-free, **D** = C + helium bound-free, **N** = D + H⁻. Uniform heating unless stated. "Credible domain" is defined in §4.

| Question | Answer | Evidence |
| --- | --- | --- |
| **Physical coverage** | Model C is numerically accepted and inside its own opacity limits at 6.1–100 r_g (skin70), 6.1–108 (skinmu), 6.1–93 (none-C1). /15's T_eff mask gave 6.15–70. **The opening is still not covered:** 37% of prescribed light and 52% of solved light comes from outside (skin70). At the last frame 0.5% does. | §4 |
| **Is LTE itself safe there?** | Not everywhere. The estimated n = 2 and 3 populations are within 1.5× of LTE at 6.1–6.6 r_g and beyond about 70 r_g, but off by 2–3.4× at 7–43 r_g in skin70. Those annuli supply 77–96% of its light from 14 r_g inward. | §4 |
| **Heating sensitivity near the end** | **Gone in this model.** skin70 last frame, ramp against uniform: −30.4% in A, −29.4% in B, **−0.4% in C**. It stays small even if the hydrogen opacity is 10 times too large. | §5, §6 |
| **Accuracy of E** | Hardly changed. E/P − 1 at the last frame, A → C: skin70 +13.2 → +13.9%, skinmu +6.7 → +6.8%, none-C1 +4.5 → +4.7%. V/E − 1: C against A at the last frame, skin70 +0.90 ± 0.02 against +0.88 ± 0.01%, skinmu +8.21 ± 0.10 against +7.89 ± 0.04%, none-C1 +0.38 ± 0.09 against +0.24 ± 0.01%. | §6, §7 |
| **Does the added opacity change the opening?** | Yes, by +67% (skin70), +53% (skinmu) and +91% (none-C1) in E on the credible domain. This is not a prediction of the whole opening. | §6 |
| **Does it change the ending?** | Yes: +32%, +26% and +114%. E is then 0.89, 0.65 and 1.07 times the prescribed source. | §6 |
| **What does ionisation alone do?** | Little: +0.2 to +3.1% at the last frame and −0.9 to +2.6% at any named state, where A, B and C all pass. | §6 |
| **What now dominates?** | The vertical density structure (0.65–1.07 at the last frame), then non-LTE and metals. | §9 |

**Recommendation.** Keep the prescribed source in the film, labelled. Use model C or D in place of the /15 source for any physical comparison. **Next I9 decision:** let the density respond to the solved temperature and opacity, or close the physical-source question with the range above (§9).

**Checks.** 405 CPU tests pass, 489 tests pass process-isolated on the RTX 3050 with none skipped, and all eleven freezes are exact (§10). Review bundle: `renders/refinements/SCIENCE-01/16/independent-review.zip`.

## 1. The /15 review

Full text in [SCIENCE-01-15-clarifications.md](SCIENCE-01-15-clarifications.md); every review figure reproduces from the saved records.
- **Force table.** The 3% does not hold near the inner edge. At 6.3 r_g the residual is 15.0% (none-C1, τ_es 0.1–1) and 9.1% (skinmu, 1–10). Doubling the depth points or taking the gradient over cell faces changes it by less than a point, so it is a property of the fixed column.
- **`last_scattering` renamed** to the old electron depth where total vertical extinction reaches 1. It has no value at 6.0002 r_g and 550 nm in the two skin structures.
- **T_eff ≥ 10⁴ K is a radial selection.** 32 of 69 selected uniform columns and 59 of 69 ramp columns still contain cooler gas.

## 2. Scale before solving

**The review's check reproduces** (skin70, 68.376 r_g, fixed /15 T and ρ, median normal contribution depth):

| λ | Old τ_es (review) | T, K | H ionised | n_e ratio | Free-free ratio |
| --- | --- | --- | --- | --- | --- |
| 550 nm | 1.267 (1.265) | 7,462 (7,457) | 0.914 (0.912) | 0.752 (0.751) | 0.481 (0.480) |
| 2 µm | 0.968 (0.966) | 6,899 (6,895) | 0.681 (0.679) | 0.561 (0.559) | 0.268 (0.266) |

**Missing opacity at the /15 contribution depth, skin70** (all populations at the /15 T and ρ):

| r (r_g), λ | T, K | H bf / H ff | H bf / total ff | He bf / ff | H⁻ / ff |
| --- | ---: | ---: | ---: | ---: | ---: |
| 6.3, 550 nm / 2 µm | 13,206 / 9,215 | 4.77 / 1.24 | 4.61 / 1.24 | 0.16 / 0 | 0 / 0 |
| 14.149 | 38,303 / 33,726 | 0.86 / 0.25 | 0.60 / 0.17 | 0.36 / 0.07 | 0 / 0 |
| 50.3 | 9,197 / 8,435 | 11.1 / 1.43 | 11.1 / 1.43 | 0 / 0 | 0 / 0 |
| 68.4 | 7,462 / 6,899 | 20.0 / 1.97 | 20.0 / 1.97 | 0 / 0 | 0.07 / 0.01 |
| 79.7 | 6,808 / 6,321 | 26.8 / 2.28 | 26.8 / 2.28 | 0 / 0 | 0.45 / 0.04 |
| 108 | 5,739 / 5,375 | 49.0 / 3.04 | 49.0 / 3.04 | 0 / 0 | 9.5 / 0.36 |

- /15's hydrogen-only estimate (1.810 and 0.392 at 34 kK) reproduces with 34–40 levels. Against total H/He free-free it is 1.267 and 0.275.
- **These numbers cannot be used directly.** After coupling, the photosphere at 68.4 r_g warms from 7,462 K to 10,900 K and H⁻ becomes negligible (§5).

## 3. The matched controls

**Unchanged from /15:** /12 mass columns, density, height, F0, heating laws, boundaries, Compton operator, angle and depth discretisation, and the joint Newton solution for J and T.

**Gas** (`tools/science16_ion.py`):
- **Composition.** X = 0.70, Y = 0.30. Local LTE for H I/II and He I/II/III, with charge neutrality and number conservation, solved again at every Newton step. The temperature derivatives of the populations are in the correction.
- **Levels.** 60 hydrogen levels with weight 2n² and Hummer–Mihalas occupation probabilities, in the form of the TLUSTY manual (arXiv:1706.01935, eqs 107–108). These make the partition sum finite. He II is hydrogenic with charge 2.
- **Scattering.** κ_es = 0.034 n_e/n_e,full m²/kg, so A recovers /15 exactly. With CODATA σ_T the constant is 0.033807; the difference moves the bands by at most 0.26%. The same local rate enters angular redistribution, the Compton term, gas energy and radiation force.
- **Free-free.** 3.7 × 10⁸ T^−½ n_e ΣZ²n ν⁻³, Gaunt factor 1, as before.
- **Bound-free.**

| Source | Data |
| --- | --- |
| H I, He II | Kramers cross-section with bound-free Gaunt factors: exact for n = 1, Menzel–Pekeris/Seaton expansion above. Threshold 6.303 Mb at 91.13 nm. Within 0.8% of exact hydrogenic values to 3× threshold |
| He I | Opacity Project fits as used in SYNSPEC, not hydrogenic. The hydrogenic form would be 20–48% too low for n = 2 |
| H⁻ | John (1988), bound-free and free-free |
| Energies | 13.59829, 24.58739, 54.41536 eV |

- **LTE emission.** Kirchhoff's law with the stimulated factor (1 − e^(−hν/kT)) applied once. Milne relation satisfied to 7 × 10⁻¹⁵.

**Frequency cells.** Every threshold of H n ≤ 20, He I and He II lies on a cell face, in the solve and in the emitted tables. Photon number, Bose equilibrium and the gas/radiation energy identity hold on the uneven grid. The film tables carry both sides of every edge.

**Method references.** Rutten, *Radiative Transfer in Stellar Atmospheres*, §2; Kudritzki's Saha and level-population notes; Hubeny et al. (astro-ph/9911317), whose disk models are non-LTE, unlike this test.

**Accuracy** (worst over all accepted states in the credible domains; targets in brackets):

| Quantity | A | B | C | D |
| --- | ---: | ---: | ---: | ---: |
| States | 216 | 162 | 216 | 136 |
| Surface flux error (1e−3) | 3.2e−6 | 4.6e−6 | 4.3e−6 | 5.8e−6 |
| Independent emergent flux (1e−3) | 1.3e−5 | 2.0e−4 | 4.3e−5 | 5.1e−5 |
| Flux at any depth (3e−3 F0) | 4.8e−6 | 6.5e−6 | 5.5e−6 | 7.2e−6 |
| Integrated absolute gas imbalance (1e−3 F0) | 3.9e−8 | 8.1e−9 | 2.2e−7 | 8.7e−7 |
| Largest layer residual over its own heating (no target) | 2.2e−5 | 6.3e−4 | 2.2e−3 | 4.0e−4 |
| Mass with residual above 1e−3 of its heating | 0 | 0 | 0 | 0 |
| J from an independent solver, τ_es > 1e−3 | 1.0e−5 | 2.8e−3 | 3.2e−4 | 3.2e−4 |
| Charge; species; photon number | 2e−16; 0; 2e−16 | 7e−13; 4e−16; 2e−16 | 7e−13; 4e−16; 5e−16 | 7e−13; 4e−16; 3e−16 |

- J is positive everywhere. θ_e ≤ 1.5 × 10⁻³.
- The discrete exchange differs from its analytic moment by 0.05% of the gross exchange. That sits in the thermalised interior: ≤ 4 × 10⁻⁴ F0 above τ_es = 100.
- "Mass above 1e−3" uses a floor of 10⁻⁶ of the column's mean heating. The largest layer residuals (2.2e−3) are in ramp-heated layers below that floor.

**Refinement** (largest change in the observed band at g = 1, 4.4 and 7 over three directions; mostly C at 6.3, 14.149 and 68.376 r_g, 81 runs):

| Change | Largest effect |
| --- | ---: |
| Depth × 2; frequency × 2; 16 angles | 0.075% (B at 6.3 r_g); 0.06%; 0.01% |
| Tails, surface cut, 32 aligned levels, 120 levels, added front points | 0.002% |
| 40 levels | 0.02% |
| Sharp level cutoff at n = 60; dissolved-level continuum | 0.08%; 0.18% |
| κ_es from CODATA constants | 0.26% |
| Bound-free Gaunt factor 1 | 0.35% |
| Edges **not** aligned with the frequency cells | 0.6% |
| Ground state only | 14% at 14.149 r_g; about **40%** at 6.3 and 68.4 r_g (balanced, but not strictly converged) |

The measured effects are 6–100%, so resolution is not the limit. Excited levels are essential.

## 4. Acceptance and coverage

**Numerical acceptance.** Of 1,097 states, 987 are accepted: 910 meet /15's rule and 77 are *settled*. The other 110 miss a target.
- *Settled* means balanced to 1e−6 F0 with temperature steps below 1e−5, while the last full step still left negative photon numbers in cells that hold no energy. These states also have to meet the flux targets. This is my addition to /15's rule and is reported separately everywhere.

| Where | What fails |
| --- | --- |
| C at 6.03–6.07 r_g | Emergent flux +2% to +52% off, or no convergence: the ionisation front is not resolved. 6.07 passes only for skinmu |
| C beyond 147, 108 and 108 r_g (skin70, skinmu, none-C1) | Emergent flux 0.1–13% off, and some runs do not converge |
| B at 6.05–6.15 r_g, all structures | Same front; up to 40% off (skinmu, 6.1) |
| B, none-C1 at 6.03, 6.2–6.3 and beyond 58.7 r_g | Recombination front at large depth; up to 2% off, or no convergence. A table built through them is 36% wrong at 70 r_g and is not used |
| C with ρ heating at 6.01, 6.0005 and 6.0002 r_g | Singular matrix from cold starts; solved again from the uniform state. The last one still does not converge. All lie outside the credible domain |

No state was clipped, capped or renormalised. Failed radii are never bridged in the credible domain; the "all radii" figures and the stills use them as solved.

**Credible coverage** is separate. At each radius I take the worst of four views (550 nm, 2 µm, and 550 nm seen at g = 4.4 and 7), weighted by the escaping light:
- H⁻ would supply at most 10% of the absorption;
- at most 10% of the light leaves gas below 7,000 K, where metals, molecules and lines are not modelled;
- A and C both pass numerically, in one unbroken range around 14 r_g.

| | skin70-C0.1 | skinmu-C0.1 | none-C1 |
| --- | --- | --- | --- |
| **Credible domain (r_g)** | **6.1–100** | **6.1–108.3** | **6.1–92.9** |
| Same, B accepted too | 6.2–100 | 6.2–108.3 | 6.45–58.7 |
| H⁻ limit 2% / 30% | 6.1–100 / 6.1–100 | 6.1–108 / 6.1–108 | 6.15–92.9 / 6.1–92.9 |
| Light limit 2% / 30% | 6.1–100 / 6.1–108 | 6.1–100 / 6.1–108 | 6.1–86 / 6.1–100 |
| Temperature limit 6,000 / 8,000 / 10,000 K | 126 / 79.7 / 50.3 (outer end) | 108 / 86 / 54 | 108 / 74 / 50.3 |
| Old mask, T_eff ≥ 10⁴ K | 6.15–70 | 6.15–70 | 6.15–70 |

![Coverage](../renders/refinements/SCIENCE-01/16/figures/fig-coverage.png)

**Light from outside the domain, E, percent of all light:**

| Structure, mask | Source | Opening | 14 r_g | 2 r_g | 1.25 r_g | Last | Integrated | Interior, integrated |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| skin70, credible | prescribed | 36.5 | 0.08 | 0.36 | 0.43 | 0.50 | 1.16 | 0.42 |
| | C | **51.8** | 0.19 | 0.48 | 0.52 | 0.55 | 2.17 | 0.51 |
| skin70, old mask | prescribed | 52.4 | 0.28 | 0.88 | 1.02 | 1.08 | 2.90 | 0.99 |
| | C | 67.5 | 0.52 | 1.10 | 1.16 | 1.14 | 4.48 | 1.14 |
| skinmu, credible | prescribed / C | 32.6 / 45.5 | 0.07 / 0.16 | 0.41 / 0.64 | 0.51 / 0.74 | 0.60 / 0.84 | 0.96 / 1.94 | 0.50 / 0.74 |
| none-C1, credible | prescribed / C | 39.9 / 44.3 | 0.13 / 0.17 | 0.58 / 0.54 | 0.72 / 0.64 | 0.84 / 0.75 | 1.50 / 1.91 | 0.70 / 0.63 |

The conclusions of the decision table do not depend on the mask. With the old mask, skin70's last-frame E/E0 is unchanged (0.888) and E/P − 1 is +14.4% instead of +13.9%.

**What the domain does not guarantee:**

| Limitation | Size |
| --- | --- |
| **Non-LTE** | Estimated departure of n = 2 / n = 3 at the median depth (photoionisation and recombination of each level alone, plus collisions): 0.93–0.99 / 1.0–1.2 at 6.1–6.3 r_g; **2.8–3.4 / 2.2–2.6 at 14 r_g in skin70**, 2.1–2.3 / 1.8–1.9 in skinmu, 1.3–1.7 / 1.2–1.5 in none-C1; 0.85–0.88 / 1.4–1.5 at 68 r_g in skin70. Outside 1.5×: 6.8–70 r_g (skin70; 7–43 outside 2×), 7–37 (skinmu), 9–17 (none-C1) |
| Same, share of E's credible light outside 1.5× | Last frame 92% (skin70), 83% (skinmu), 46% (none-C1) |
| Hydrogen level 2 and 3 opacity × 2.8 and 2.2, source kept LTE | 14 r_g: +6%, −3%, −3% at g = 1, 4.4, 7. 68 r_g with the local factors (0.88, 1.4): +3%, −1%, −1% |
| **Metals** | Textbook Kramers ratio of metal bound-free to free-free: 0.2–16 (Z = 0.0134). Tested by adding 2× and 10× the free-free opacity in gas above 40,000 K: skin70 at 14 r_g +4% and +12% at g = 4.4, +2% and +5% at g = 7; skinmu +8% and +19%, +12% and +24%; none-C1 under 0.4%; no change at 6.3 and 68 r_g, where the gas is cooler |
| Metal continua in the far ultraviolet | They begin at 152 nm. At 68 r_g only 2% of the flux lies below that, so they cannot move much energy; at 8–14 r_g about 60% does |
| **Lines** | Hydrogen lines alone change the observed bands by at most 0.35%. Metal line blanketing is not modelled |
| Molecules, Rayleigh scattering | Negligible inside the domain |

These are opacity tests, not non-LTE or metal models. **At 14 r_g they reach 12% (skin70) and 24% (skinmu), as large as the hydrogen effect there.**

**Branches and stability** (`starts/`, `stability/`):
- 153 distinct starts at 17 states: isothermal, /12, the other models' states (opacity continued both ways) and the neighbouring radii's states (radius continued both ways). Six did not balance; every other start gives the same photosphere.
- **Two thermal states exist in a few layers at the foot of the hot skin** (skin70, C: τ_es 0.008–0.009 at 14 r_g, 1.6–2.3 × 10⁻⁴ at 68 r_g). They hold ≤ 6 × 10⁻⁶ of the heat and move the bands by ≤ 0.04%. In skinmu at 14 r_g they reach τ_es 0.02–0.13 and move the band by up to 0.8%.
- No state has a growing thermal mode at fixed density. At fixed pressure the same thin layers would be unstable (Field's criterion); in skinmu that range is τ_es 0.007–0.7, which includes the photosphere.

## 5. What changes inside the disk

**skin70-C0.1.** Median depth of the escaping 550 nm light in old τ_es, contribution-weighted temperature, and Compton exchange:

| r (r_g) | Model | Median depth | T, K | H ionised | Where new τ_es = 1 (old τ_es) | ∫C, ∫\|C\| (F0) |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 6.3 | A | 0.95 | 13,100 | 0.97 (implied) | 1 | −0.0038, 0.0062 |
| | B | 1.43 | 13,100 | 0.96 | 1.51 | −0.0038, 0.0062 |
| | **C** | 0.70 | **15,400** | 1.00 | 1.13 | −0.0000, 0.0004 |
| 14.149 | A | 1.20 | 51,000 | 1.00 | 1 | +0.0648, 0.1055 |
| | B | 1.21 | 51,300 | 1.00 | 1.01 | +0.0648, 0.1055 |
| | **C** | 1.17 | **36,900** | 1.00 | 1.01 | +0.0033, 0.0242 |
| 50.3 | A / B / **C** | 1.26 / 1.66 / 1.35 | 9,800 / 10,300 / **13,300** | 0.87 / 0.96 / 1.00 | 1 / 1.35 / 1.16 | absolute 0.057 / 0.056 / 0.001 |
| 68.4 | A | 1.26 | 7,700 | 0.66 (implied) | 1 | −0.0089, 0.0390 |
| | B | 2.62 | 8,200 | 0.81 | 2.26 | −0.0094, 0.0385 |
| | **C** | 1.40 | **10,900** | 1.00 | 1.21 | −0.0007, 0.0009 |
| 100 | A / B / **C** | 1.27 / 5.95 / 1.43 | 6,100 / 6,900 / **8,900** | 0.39 / 0.51 / 0.99 | 1 / 5.02 / 1.25 | absolute 0.022 / 0.021 / 0.000 |

![Temperature](../renders/refinements/SCIENCE-01/16/figures/fig-temperature.png)
![Ionisation](../renders/refinements/SCIENCE-01/16/figures/fig-ionisation.png)

- **Ionisation alone (B)** makes the cool layers more transparent, so the light escapes from deeper gas at nearly the same temperature. The brightness barely changes.
- **Hydrogen absorption (C)** lets the photosphere take up the disk's own ultraviolet light. Its layers warm at 6.3 and beyond about 40 r_g, hydrogen stays ionised, and the cool annuli almost vanish. At 14 r_g the opposite happens: the hot layer at τ_es ≈ 3 cools.
- **Compton exchange nearly disappears.** Its absolute value falls from 0.105 F0 to 0.024 (C) and 0.009 (D) at 14 r_g. /15's result still holds: without it, uniform heating fails in the thin skin.

![Opacity](../renders/refinements/SCIENCE-01/16/figures/fig-opacity.png)
![Compton](../renders/refinements/SCIENCE-01/16/figures/fig-compton.png)

**Observer-band ratio to the prescribed source, u = ½** (g = 1 / 4.4 / 7):

| Structure, r | A | B | C | D |
| --- | --- | --- | --- | --- |
| skin70, 6.3 | 0.469 / 0.465 / 0.458 | 0.469 / 0.472 / 0.477 | **0.780 / 0.817 / 0.824** | 0.792 / 0.822 / 0.829 |
| skin70, 14.149 | 0.307 / 0.840 / 0.986 | 0.307 / 0.845 / 1.004 | **0.333 / 0.769 / 0.928** | 0.354 / 0.780 / 0.936 |
| skin70, 30 | 0.252 / 0.515 / 0.573 | 0.253 / 0.544 / 0.634 | **0.383 / 0.755 / 0.943** | – |
| skin70, 68.4 | 0.290 / 0.376 / 0.409 | 0.299 / 0.388 / 0.469 | **0.515 / 0.676 / 0.768** | 0.524 / 0.680 / 0.770 |
| none-C1, 14.149 | 0.366 / 0.428 / 0.429 | 0.361 / 0.431 / 0.435 | **0.755 / 0.954 / 0.994** | 0.773 / 0.961 / 1.000 |
| f70-C1, 14.149 | 0.323 / 0.413 / 0.420 | 0.318 / 0.416 / 0.428 | **0.670 / 0.924 / 0.985** | 0.692 / 0.939 / 1.003 |
| skinmu, 14.149 | 0.310 / 0.489 / 0.614 | 0.311 / 0.491 / 0.615 | **0.407 / 0.538 / 0.615** | 0.417 / 0.549 / 0.635 |
| f70-C0.04, 14.149 | 0.504 / 0.972 / 1.176 | 0.504 / 0.972 / 1.177 | **0.512 / 0.883 / 0.986** | 0.538 / 0.887 / 0.989 |

![Bands](../renders/refinements/SCIENCE-01/16/figures/fig-bands.png)

**Balmer edge.** In C the light just blueward of 364.6 nm is 24% dimmer than redward at 6.3 r_g, and 10% brighter at 14 r_g. The two sides are equal in A and B. Contribution curves on both sides of the Balmer and Paschen edges: `figures/fig-contribution-edges.png`; for the observer bands: `fig-contribution.png`.

**Why the heating law stops mattering.** At 14 r_g the layers above τ_es = 1 receive 0.0043 F0 of local heat (uniform) or 0.0009 (ramp). Without bound-free opacity they absorb only 0.003–0.004 F0 of radiation, so the local heat sets their temperature. With it they absorb and re-emit about 0.06 F0, 14 times the uniform local heat, and follow the radiation field.

| Ramp over uniform, skin70 at 14.149 r_g | g = 4.4 | g = 7 |
| --- | ---: | ---: |
| No bound-free (A) | −31.8% | −46.2% |
| 1% of the hydrogen opacity | −12.7% | −17.4% |
| 3% | −8.9% | −12.0% |
| 10% | −4.3% | −6.0% |
| 30% | −1.7% | −2.5% |
| **Full (C)** | **−0.5%** | **−0.8%** |

So the result survives a large error in the hydrogen opacity, including the LTE doubt above.

![Heating](../renders/refinements/SCIENCE-01/16/figures/fig-heating.png)

**Force balance is worse in C away from 14 r_g** (largest residual over gravity, including the changed particle count and radiation force):

| skin70 | τ_es 0.01–0.1 | 0.1–1 | 1–10 |
| --- | ---: | ---: | ---: |
| 6.3 r_g: A / B / C | 0.07 / 0.22 / 0.05 | 0.03 / 0.22 / 0.09 | 0.04 / 0.04 / **0.24** |
| 14.149: A / B / C | 0.09 / 0.09 / 0.00 | 0.00 / 0.01 / 0.00 | 0.00 / 0.00 / 0.00 |
| 68.4: A / B / C | 0.01 / 0.17 / 0.05 | 0.00 / 0.21 / 0.04 | 0.00 / 0.19 / 0.04 |

none-C1 and skinmu reach 0.60 and 0.53 at 6.3 r_g in C (τ_es 1–10). In skinmu at 14 r_g the step between the two thermal states leaves a spike of 1.6 near τ_es 0.1. The fixed columns are therefore inconsistent with the warmer gas at the inner edge (`figures/fig-force.png`).

## 6. The film

**Method.** The /14 rays at 21 states, re-weighted, with P and E fixed. Estimates over the 27,000 playback radii. Everything below is on the **credible domain** for all sources alike.

**E/E0, and P/P0 in brackets:**

| Structure | Source | Opening | 14 r_g | 5 r_g | 2 r_g | 1.25 r_g | 1 r_g | Last | Frame mean | Integrated |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| skin70 | A | 0.287 | 0.328 | 0.362 | 0.491 | 0.575 | 0.617 | 0.670 | 0.344 | 0.339 |
| | B | 0.295 | 0.328 | 0.361 | 0.494 | 0.585 | 0.631 | 0.691 | 0.348 | 0.340 |
| | **C** | 0.480 (0.480) | 0.384 (0.386) | 0.531 (0.532) | 0.662 (0.668) | 0.763 (0.775) | 0.817 (0.834) | **0.888** (0.912) | 0.501 (0.502) | 0.458 (0.457) |
| | D | 0.491 | 0.402 | 0.553 | 0.681 | 0.780 | 0.833 | 0.904 | 0.516 | 0.476 |
| skinmu | A | 0.363 | 0.321 | 0.362 | 0.407 | 0.449 | 0.476 | 0.520 | 0.359 | 0.341 |
| | **C** | 0.556 (0.556) | 0.432 (0.433) | 0.519 (0.520) | 0.552 (0.553) | 0.591 (0.592) | 0.616 (0.618) | **0.654** (0.658) | 0.518 (0.518) | 0.477 (0.478) |
| none-C1 | A | 0.416 | 0.371 | 0.420 | 0.452 | 0.473 | 0.483 | 0.498 | 0.412 | 0.394 |
| | **C** | 0.793 (0.793) | 0.738 (0.738) | 0.844 (0.845) | 0.944 (0.946) | 0.998 (1.001) | 1.027 (1.031) | **1.065** (1.070) | 0.804 (0.804) | 0.773 (0.773) |

**Incremental change in E, percent:**

| Structure | Step | Opening | 14 r_g | 5 r_g | 2 r_g | 1.25 r_g | 1 r_g | Last | Integrated |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| skin70 | A → B | +2.6 | −0.1 | −0.3 | +0.6 | +1.7 | +2.3 | +3.2 | +0.1 |
| | B → C | +63.0 | +17.2 | +47.2 | +34.0 | +30.5 | +29.5 | +28.4 | +34.8 |
| | A → C | +67.2 | +17.1 | +46.7 | +34.8 | +32.7 | +32.5 | +32.5 | +35.0 |
| | C → D | +2.3 | +4.7 | +4.0 | +2.8 | +2.2 | +2.0 | +1.8 | +3.8 |
| skinmu | A → B / A → C | +1.3 / +53.4 | 0.0 / +34.5 | −0.1 / +43.4 | +0.3 / +35.7 | +0.5 / +31.4 | +0.6 / +29.2 | +0.8 / +25.8 | 0.0 / +40.2 |
| none-C1 | A → B / A → C | +5.5 / +90.7 | −0.9 / +98.8 | −1.6 / +101 | −1.6 / +109 | −1.5 / +111 | −1.3 / +112 | −0.9 / +114 | −0.5 / +96.3 |

H⁻ (D → N) changes nothing inside the domain (< 0.005%). B fails at 6.1–6.15 r_g and, for none-C1, beyond 58.7 r_g, so the A → B rows include a few failed B states. On the range where A, B and C all pass, A → B at the last frame is +3.1%, +0.7% and +0.2%, and in none-C1 it stays within −0.9 to +0.7%.

**Heating law, E over uniform heating, skin70:**

| | Opening | 14 r_g | 2 r_g | 1.25 r_g | Last | Frame mean |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ramp, A | −3.6% | −7.1% | −16.9% | −22.9% | **−30.4%** | −7.9% |
| Ramp, B | +0.2% | −6.8% | −16.1% | −21.8% | −29.4% | −6.1% |
| Ramp, C | −0.1% | 0.0% | −0.2% | −0.3% | **−0.4%** | −0.1% |
| ρ, A / C | −0.5 / 0.0% | −1.7 / −0.1% | −1.9 / 0.0% | −2.3 / 0.0% | −2.7 / −0.05% | −1.1 / 0.0% |

**E/P − 1, percent:**

| Structure | Source | Opening | 14 r_g | 5 r_g | 2 r_g | 1.25 r_g | 1 r_g | Last | Mean | Integrated | Interior |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| skin70 | prescribed | −1.00 | +3.39 | +8.10 | +13.55 | +15.11 | +15.84 | +16.93 | +4.55 | +4.85 | +15.09 |
| | A | −1.00 | +3.59 | +7.80 | +12.07 | +12.65 | +12.86 | +13.17 | +4.22 | +5.16 | +12.62 |
| | **C** | −1.01 | +2.82 | +7.90 | +12.63 | +13.32 | +13.54 | **+13.91** | +4.28 | +5.01 | +13.27 |
| skinmu | prescribed | −0.48 | +1.59 | +3.70 | +6.12 | +6.78 | +7.05 | +7.43 | +2.08 | +2.24 | +6.74 |
| | A | −0.48 | +1.55 | +3.57 | +5.89 | +6.35 | +6.49 | +6.67 | +2.02 | +2.26 | +6.30 |
| | **C** | −0.48 | +1.42 | +3.57 | +5.94 | +6.44 | +6.60 | **+6.83** | +2.02 | +2.20 | +6.39 |
| none-C1 | prescribed | −0.37 | +1.17 | +2.50 | +4.22 | +4.68 | +4.87 | +5.17 | +1.43 | +1.59 | +4.66 |
| | A | −0.38 | +1.14 | +2.37 | +3.96 | +4.26 | +4.36 | +4.53 | +1.37 | +1.58 | +4.24 |
| | **C** | −0.36 | +1.21 | +2.36 | +4.04 | +4.37 | +4.49 | **+4.68** | +1.40 | +1.63 | +4.35 |

- The horizon frame 24,975 is the 2 r_g state; "Interior" is frames 24,976–26,999.
- **Extrema.** E/E0 under C is lowest at 20, 14 and 30 r_g (0.378, 0.432, 0.703; playback frames 12,767, 14,453 and 11,143) and highest at the last frame (26,999) in all three. The playback extrema equal the sampled ones to 2 × 10⁻⁶.
- **All radii, unsupported gas included:** skin70 last frame E/E0 0.889, E/P − 1 +13.57%; opening 0.633.
- **Labelled composite** (prescribed source outside the domain): skin70 E/E0 0.670 at the opening and 0.889 at the end, E/P − 1 +13.5% at the end. It mixes two sources and is not a better estimate.

**Numerical errors of these figures:**

| Check | Result |
| --- | --- |
| 41 states instead of 21 | ≤ 0.011 points of E/P, ≤ 0.0005 of E/E0 |
| A against /15's own tables | ≤ 0.10% in light, ≤ 0.03% at the last frame |
| Table against 62 direct solves at 13 radii outside it | up to 5.9% at 40 r_g (skin70 C), 3.4% at 25 and 3.1% at 7.2 r_g (none-C1 C), at most 1.9% in every other accepted state |
| **Film change when those radii are added** | ≤ 0.16% in light, ≤ 0.021 points of E/P |
| Invalid or spiky cells in 880 table rows | 43 rows hold some non-finite or negative intensities, all outside the 137–7,162 nm that the film's rays use (g 0.379–8.63). Inside that range none is invalid, and in the 625 accepted credible rows no cell is more than 1.9% off its neighbours |
| Film rays re-integrated on 0.05 nm steps at their own g and angle | 44 rays drawn by their light, model C: the solver's own band rule agrees to 0.002%. The table differs by up to 2.6% on a single ray inside the credible domain (none-C1, 7.2 r_g; median 0.12%), averaging −0.01% over those 38 rays. Two rays beyond 160 r_g, outside the domain, differ by up to 2.3% |

## 7. V with the solved gas

**Method.** Each point on a curved ray finds its gas by the old /12 optical coordinate. The new electron depth ∫κ_es ds and the total extinction at each wavelength are integrated separately; the old constant opacity is not reused. Common draws and paths for all sources, four strata, 240 rays per repeat; 12 repeats at the last frame and 4 at 1.25 r_g. Four were planned. After seeing them I added eight at the last frame for every structure, because the skinmu and none-C1 errors were wide, and pooled all twelve. The first four alone gave C − A = +0.02 ± 0.05, +0.52 ± 0.28 and +0.38 ± 0.24 points. Totals include all radii.

**V/E − 1, percent (± standard error of the repeats):**

| Structure, state | Prescribed | A | B | **C** | D | C − A, paired |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| skin70, 1.25 r_g | +0.81 ± 0.00 | +0.79 ± 0.04 | +0.80 ± 0.05 | **+0.78 ± 0.03** | +0.83 ± 0.06 | −0.00 ± 0.06 |
| skin70, last | +1.06 ± 0.00 | +0.88 ± 0.01 | +0.88 ± 0.01 | **+0.90 ± 0.02** | +0.90 ± 0.02 | +0.02 ± 0.02 |
| skinmu, 1.25 r_g | +7.72 ± 0.00 | +7.41 ± 0.07 | +7.44 ± 0.11 | **+7.29 ± 0.04** | +7.31 ± 0.05 | −0.12 ± 0.05 |
| skinmu, last | +9.00 ± 0.00 | +7.89 ± 0.04 | +7.97 ± 0.12 | **+8.21 ± 0.10** | +8.20 ± 0.08 | +0.32 ± 0.12 |
| none-C1, 1.25 r_g | +0.11 ± 0.00 | +0.22 ± 0.01 | +1.22 ± 0.24 | **+0.33 ± 0.03** | +0.32 ± 0.02 | +0.11 ± 0.03 |
| none-C1, last | +0.12 ± 0.00 | +0.24 ± 0.00 | +1.34 ± 0.17 | **+0.38 ± 0.09** | +0.36 ± 0.07 | +0.15 ± 0.09 |

skin70 heating laws, last frame: ramp A +0.92 ± 0.01, ramp C +0.89 ± 0.02, ρ C +0.90 ± 0.02. Ramp minus uniform in C: −0.014 ± 0.003, paired.

- **E's accuracy does not change materially with ionisation or bound-free opacity.** The paired change A → C is +0.02 ± 0.02 (skin70), +0.32 ± 0.12 (skinmu) and +0.15 ± 0.09 points (none-C1) at the last frame. skinmu still needs V: E misses about 8% of its light with every source.
- **B in none-C1 (+1.34%) is not usable:** its tables include radii where B failed (§4).
- **The electron surface moves, mostly without effect.** Along the rays that make E, weighted by light, the new τ_es = 1 lies at an old path depth of 1.01 (A), 1.39 (B) and **1.07 (C)** for skin70 at the last frame, and at 1.17 and 1.46 under C for skinmu and none-C1. Light on rays that never reach the new τ_es = 1: at most 0.02% under C and 0.09% under B. Moving E there would be a different geometry; the film and all figures above keep the old one.
- **Dark directions.** 900 rays per state among directions the old map leaves dark, in three groups (next to lit ones, the photon-ring edge, elsewhere). Gas lies on up to 85% of the first group's paths, but its light is under 10⁻¹⁶ of V for every source: the geometry excludes it, not the old opacity.
- **Systematic error.** Halving the path step moves the total by at most 0.010%, halving the wavelength step by at most 0.015%. The prescribed source, tabulated and read back through the whole chain, returns +0.02 to +0.03%, and the direct integral exceeds the cached /14 V by 0.01–0.02%. All are below the statistical errors except for the prescribed source. The table interpolation error of §6 adds to E and V alike.
- **Scope.** Two states, rays with prescribed V light, independent plane-parallel slabs along curved rays.

## 8. Display (RTX 3050)

**Run.** `replay08.py` (unchanged), `display/science08-20261222-221028`: four states, 16 presentations each, nothing else running. GL_RENDERER `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, driver 576.28; 3 min 54 s in all, median presentation 172–223 ms, peak process memory 1.48 GiB, 3.75 of 4.00 GiB of video memory free throughout.

**Controls.** The original, P, E and V frames equal /15's to 0 codes at all four states. Display E/E0 equals the CPU film to 0.001, and E/P within 0.02 points. E's coverage is unchanged. These stills include all radii.

**Sphere over 1 / 3 / 10 codes (percent, solid-angle weighted RGB16/257):**

| Pair, E unless stated | Opening | Horizon | 1.25 r_g | Last (mean, peak codes) |
| --- | --- | --- | --- | --- |
| **skin70: C vs prescribed** | 5.42 / 5.04 / 0.95 | 10.97 / 10.27 / 8.75 | 7.24 / 6.57 / 5.17 | 4.79 / 4.17 / 3.16 (0.94, 58) |
| **skin70: C vs A** | 5.42 / 5.39 / 2.82 | 10.73 / 9.88 / 5.40 | 7.30 / 6.42 / 3.23 | 5.24 / 4.30 / 1.91 (0.60, 59) |
| skin70: B vs A | 4.81 / 2.77 / 0.00 | 0.96 / 0.16 / 0.02 | 1.10 / 0.28 / 0.02 | 0.92 / 0.31 / 0.02 (0.04, 30) |
| skin70: C vs B | 5.42 / 5.39 / 1.59 | 10.70 / 9.89 / 5.37 | 7.25 / 6.41 / 3.16 | 5.13 / 4.25 / 1.84 (0.57, 58) |
| skin70: D vs C | 2.68 / 0.56 / 0.00 | 7.78 / 1.25 / 0.00 | 4.83 / 0.46 / 0.00 | 3.16 / 0.21 / 0.00 (0.07, 5) |
| skin70 A: ramp vs uniform | 0.23 / 0.04 / 0.00 | 5.63 / 3.39 / 1.77 | 3.77 / 2.37 / 1.46 | 2.87 / 1.59 / 1.06 (0.32, 45) |
| **skin70 C: ramp vs uniform** | 2.88 / 0.79 / 0.00 | 0.01 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 | **0.00 / 0.00 / 0.00** (0.00, 2) |
| skin70: composite vs C | 4.40 / 4.01 / 0.02 | 0.28 / 0.13 / 0.01 | 0.18 / 0.05 / 0.00 | 0.09 / 0.01 / 0.00 (0.00, 8) |
| skinmu: C vs prescribed | 5.43 / 5.40 / 1.55 | 10.78 / 10.00 / 8.54 | 7.17 / 6.33 / 5.28 | 4.82 / 3.87 / 3.05 (0.88, 57) |
| skinmu: C vs A | 5.43 / 5.40 / 1.98 | 10.31 / 9.82 / 7.60 | 6.59 / 6.16 / 3.93 | 4.12 / 3.75 / 1.97 (0.48, 43) |
| P, skin70: C vs prescribed | 5.43 / 5.06 / 0.96 | 10.19 / 9.52 / 7.90 | 6.25 / 5.68 / 4.32 | 3.61 / 3.13 / 2.19 (0.67, 58) |

**Location, skin70 C vs prescribed, over 10 codes within each region (percent):**

| State | Front | Back | Right | Left | Up | Down | Forward 100° | Peak (longitude, latitude) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Opening | 5.7 | 0 | 0 | 0 | 0 | 0 | 4.8 | 88 codes (0°, 2°) |
| Horizon | 6.2 | 3.1 | 12.6 | 15.1 | 2.9 | 12.6 | 8.9 | 61 (−73°, 2°) |
| 1.25 r_g | 0.2 | 0.6 | 8.3 | 9.7 | 2.3 | 9.9 | 1.4 | 58 (−75°, 2°) |
| Last | 0 | 0 | 4.7 | 6.0 | 0.6 | 7.6 | 0 | 58 (70°, −6°) |

- **Colour.** Mean chromaticity of skin70 E at the last frame: prescribed (0.244, 0.240), A (0.250, 0.249), C (0.251, 0.249). The solved disk is slightly less blue; bound-free opacity itself changes the hue little.
- **Opening.** The heating difference there comes from gas beyond 100 r_g, outside the credible domain. The labelled composite shows a faint ring where its two sources meet at 100 r_g.
- Sheets: `analysis/views-*.png`. Faces and all pairs: `analysis/regions16.csv`. Lossless checkpoints: `analysis/compact-rgb16-{last,1.25rg}.npz`.

## 9. Next consequential I9 decision (not started)

**Let the density respond to the solved temperature and opacity, or close the physical-source question.**

- **Why density.** The heating law was the largest open sensitivity in /15. In this model it is gone. What remains is the assumed structure: the three warm columns give E/E0 = 0.65, 0.89 and 1.07 at the last frame, and E/P − 1 = +6.8%, +13.9% and +4.7%.
- **Why it is testable.** The solver already returns the force residual. Model C leaves 24–60% of gravity unbalanced just below the photosphere at 6.3 r_g (τ_es 1–10), 4–22% at 68 r_g, and under 1% at 14 r_g in skin70. Iterating the height at fixed column mass needs no new data.
- **What it cannot settle.** Which column mass and heating the real disk has.
- **Non-LTE and metals come second.** They could shift the level by several percent at 7–43 r_g. They need a level-population solver and metal data, a larger step, and the heating result survives them on the evidence of §5.
- **If the owner prefers to stop,** nothing in the film depends on this. The report gives the range.

Stopped before /17.

## 10. Regression

On the committed sources `5e24c69` (HEAD and sources unchanged during the run), `regression/`, 76 min in total, with nothing else running:
- **CPU suite:** 405 passed, 84 skipped, in four parallel shards of whole test files (5 min). This is /15's 387 plus the 18 tests in `tests/test_science16.py`. The skips are tests that need the GPU context or an environment switch; the isolated suite below runs them.
- **Process-isolated GL suite:** 489 passed, none skipped, in 56 files, every file exit 0, no native crashes (33 min). The runner's own totals line prints empty, as in /15; the count comes from the progress lines of the 56 logs.
- **Conventional one-process GL:** not run. 12.7 GiB of commit headroom against about 16.7 needed; every test ran isolated.
- **Freezes:** all eleven exact (science01–04, journey01–04, temporal01–03), one at a time with 11.8–20.5 GiB free (38 min). No retry was needed. GL_RENDERER in the freeze logs: RTX 3050.

## 11. Performance, failures, files and rollback

| Job | Time |
| --- | --- |
| One coupled state, one thread | median 30 s, 6 s to 16 min, with nine running |
| Main sweep, 397 jobs | 2 h 31 min with nine workers, plus a four-worker helper on the last 110 |
| Source tables: 150 pieces, 20 assemblies | 3 min |
| Refinement, starts, stability and lines, 142 jobs | 44 min with the light-path jobs alongside |
| Film at 21 and 41 states | 5 min |
| Map bake, 2 structures × 4 states, and packing | 25 min alongside other jobs |

**Failures and revisions kept:**
- **Newton oscillation** at the skin's foot. Fixed with a pseudo-time term and a guard on the pivot; the equations are unchanged and the final steps are full Newton steps.
- **Three singular matrices** in the sweep (§4). The solver now tries the next start.
- **"Not converged" was too strict** for 77 accepted states that are balanced. Now a separate class (§4).
- **Slow radiation solves** came from denormal numbers. Flushing them to zero is 4.5 times faster and gives identical results.
- **Invalid table cells, found while packing the bundle.** The ramp C state at 147 r_g had failed and returned non-physical numbers at 10–23 nm, and 42 other rows hold negative values at 10–23 nm, 77.8 nm or 11,032 nm (a hydrogen edge). The film reader would have clipped them silently. None lies where a film ray reads (§6), so no result changed. A scan and a test now guard this.
- **Failed states enter only the "all radii" figures.** They were used there as solved. At the opening, the +2.6% between ramp and uniform heating in C comes from them (147 r_g: flux +18%).
- **Table interpolation near 40 r_g** was found by the added withheld radii, not by the original six.

**Not measured.** Interactive frame intervals and GPU execution time alone: the renderer is unchanged.

**Files.** `tools/science16_*.py`, `tools/science16/`, `tools/data/science16/`, `tests/test_science16.py`, this report and the clarifications. No existing source is modified. Commands: [tools/science16/README.md](../tools/science16/README.md).

**Rollback.** `git checkout 82b1528` restores the accepted /15 state.

## 12. Assumptions and limitations

- **LTE** for every population and source function. Doubtful at about 7–43 r_g in skin70 (§4).
- **Composition.** Hydrogen and helium only; no metals, molecules or line blanketing.
- **Fixed density and height.** The columns are out of force balance at the inner edge under C.
- **Free-free Gaunt factor 1,** as in /13–/15, to keep A equal to /15. Compton exchange in the diffusion limit, without Klein–Nishina corrections.
- **Bound electrons do not Compton scatter** in this model; only free electrons do.
- **Coverage.** The credible domain says that the model's own ingredients are complete enough there. It does not say that the disk's structure or heating is right.
- **Geometry.** Independent slabs, no radial transport or irradiation. P is a comparison geometry. f70-C1 and f70-C0.04 were solved at 8–40 r_g only.
