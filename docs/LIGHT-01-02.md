# LIGHT-01 / 02 — Physical source spectra, accretion scenario and thermal material refinement

**Status:** delivered for independent review (2026-12-11). Branch `light-01-iteration-02` from `d1006fc`. Production is unchanged: the interactive default, D09, S0, sky01, sky02, sky02g and all eleven frozen LIGHT-01/01 configurations render bit-identically. New options: `sky_model=sky02a|sky02ga`, `disk_flux_power`, `disk_limb`, `disk_part_g`, `disk_fcol < 0`.

Artifacts: `renders/refinements/LIGHT-01/02/`; bundle `independent-review.zip`.

## Summary

| Question | Answer |
| --- | --- |
| Was the scenario data wrong? | No, only the prose. For 10⁹ M☉ at 3% of Eddington, L = 3.77 × 10³⁸ W. Independently re-derived, every stored L, Ṁ and T_max is right to 0.02%. |
| What does our 6–18 r_g disk represent? | 28.5% of a full disk's luminosity, and 2–21% of its visible light. The omitted outer disk matters far out (8× the light at the film's start) and little inside 5 r_g (about 1.2–1.3×). |
| Do stellar atmospheres matter? | Yes. Blackbodies are 1.5–2× off for the unresolved sky at g = 0.5 and 4, at no extra lookups per star. Adopted. |
| Anything wrong in the accepted iteration? | Yes: 14 implausibly cool "supergiants" made resolved starlight up to 10× too bright under strong blueshift. Fixed by physical temperature floors. |
| Was the diffuse table converged in angle? | Not in the Galactic plane (p99 17%). Replaced by linear coefficient maps, which are also exact under filtering, where the old scheme erred by up to 480%. |
| Why did D2 look like smooth ribbon? | D09's amplitude implies only 0.074 dex of temperature scatter. D2 cut material contrast from 0.49 to 0.16. |
| Recommended material | **D5**: stronger local flux fluctuations (F ∝ m², energy conserved per ring at every scale) with the scattering limb law. Contrast 0.32 at 29,225 K, 0.44 at 16,434 K. Phenomenological, and labelled so. |
| Recommended scenario | **B** (10⁹ M☉, 3%). **C** stays a serious alternative. **A** is dropped: its inner disk is only marginally thermalised. |
| Does white balance make it gold? | No. A disk-neutral white balance gives grey-white; gold needs a deliberate artistic grade. |

## 1. Corrected scenario (sections 5, 6)

`tools/light02_scenario.py` (`scenario/scenario.json`) derives everything from constants, sharing no formula code with the old tool. Checks: the closed-form Page–Thorne flux against the old quadrature, 2.5 × 10⁻⁷; ∫ 4πrF·E dr = η Ṁc² to 2 × 10⁻⁶; L_Edd = 1.2571 × 10³¹ W per M☉.

**Quantities that must not be equated:**

| Quantity | Definition | Value |
| --- | --- | --- |
| L/L_Edd | the scenario's parameter | 0.10, 0.03, 0.03 |
| Ṁ/Ṁ_Edd, with Ṁ_Edd = L_Edd/(0.1c²) | a common convention | 0.175, 0.052, 0.052 (η = 0.0572, not 0.1) |
| L of the full disk | ηṀc², both faces, at infinity | 1.26 × 10³⁸, 3.77 × 10³⁸, 3.77 × 10³⁹ W |
| L of the modelled 6–18 r_g annulus | same integral, truncated | 28.5% of it |
| Photons captured by the hole | isotropic emission in the gas's frame | 0.42% of the full disk, 1.3% of the annulus |

| | A | **B** | C |
| --- | --- | --- | --- |
| Mass, L/L_Edd | 10⁸ M☉, 10% | 10⁹ M☉, 3% | 10¹⁰ M☉, 3% |
| Ṁ | 0.39 M☉/yr | 1.16 M☉/yr | 11.6 M☉/yr |
| T_max (at 9.55 r_g) | 70,222 K | 29,225 K | 16,434 K |
| Peak flux per face | 1.4 × 10¹² W/m² | 4.1 × 10¹⁰ | 4.1 × 10⁹ |
| Annulus visible output (360–830 nm, local) | 3.3 × 10³⁵ W | 9.2 × 10³⁶ | 3.0 × 10³⁸ |
| Thickness H/r, 7–18 r_g | ≤ 0.036 | ≤ 0.011 | ≤ 0.011 |
| Scattering optical depth (α = 0.1) | 790–3,000 | 2,600–9,000 | 2,600–9,600 |
| Effective (thermalising) depth at 9.55–18 r_g | **1.6–2.1** | 15–20 | 13–17 |
| Radiation / gas pressure at 9.55 r_g | 1,100 | 180 | 310 |
| Colour correction (Done et al. 2012) | about 2.0 | 1 | 1 |
| Self-gravity radius (Toomre Q = 1) | 2,700 r_g | 580 | 215 |

**Validity of the thin disk.** All three are geometrically thin and optically thick to scattering. A is only marginally *effectively* thick at α = 0.1 (24 at α = 0.01), so a thermal surface is least secure there. All are radiation-pressure dominated inside 18 r_g, where the α disk is formally unstable: a known open problem, not resolved here. The vertical structure is a one-zone estimate, good to a factor of a few.

**No universal 1% threshold.** The change to a radiatively inefficient flow depends on viscosity, roughly Ṁ_crit ∝ α² and spread over a range; about 1% corresponds to α ≈ 0.2 ([review](https://arxiv.org/pdf/astro-ph/0206218)). At 3% the thin state is reasonable but not guaranteed.

**Scope of the colour statement.** "Blue-white" holds for the models tested: zero-torque Page–Thorne annuli at 6–18 r_g. It is not a statement about every optically thick disk: extended disks turn warm outside (§3).

**Plausibility.** B is an ordinary luminous quasar. C needs one of the most massive black holes known.

## 2. Physical scale and time (section 7)

| | A | **B** | C |
| --- | --- | --- | --- |
| Horizon diameter | 3.9 AU | 39.5 AU | 395 AU |
| Modelled disk, inner–outer radius | 5.9–17.8 AU | 59–178 AU | 592–1,777 AU |
| Film start (60 r_g) | 59 AU | 592 AU | 5,922 AU |
| Proper time, 60 r_g to the horizon | 1.24 days | 12.4 days | 124 days |
| Horizon to the film's end (0.75 r_g) | 8.4 min | 1.41 h | 14.1 h |
| Film's end to the singularity | 2.5 min | 25 min | 4.2 h |
| Orbital period at 6 / 18 r_g | 0.53 / 2.7 days | 5.3 / 27 days | 53 / 274 days |
| Tidal stretch across 2 m at the horizon | 2 × 10⁻⁶ m/s² | 2 × 10⁻⁸ | 2 × 10⁻¹⁰ |

**Film clock (for I8; nothing changed).** For B the film compresses proper time 3,590× on average: 4,470× at the start, 5,840× at 48 r_g, 792× at 2.8 r_g and a constant 84× inside the horizon. The disk runs on its own clock: its texture turns at 0.35 rad per GM/c³ of proper time at 6 r_g, **5.1× faster** than the Keplerian rate that sets the Doppler shifts. That mismatch is a long-standing artistic choice and should be decided in I8.

**Survival.** Tides are negligible in all three. Radiation is not: at 6–60 r_g from a 3.8 × 10³⁸ W ultraviolet source no unprotected observer survives. The film's journey is a visualisation, not a survivable trip.

## 3. Outer disk extent (section 8; diagnostic only)

`tools/light02_outer.py` (`outer/outer.json`). Same temperature law and T_max, extended outward. The film observer's view reuses iteration 01's traced crossings, which hold every plane crossing at any radius.

| Share of the full disk inside r_out | 18 r_g | 30 | 60 | 100 | 300 |
| --- | --- | --- | --- | --- | --- |
| Bolometric | 28.6% | 48.5% | 69.6% | 80.1% | 92.5% |
| Visible: A | 2.3% | 5.6% | 14.7% | 26.6% | 67.6% |
| Visible: **B** | **9.1%** | 20.7% | 46.0% | 68.4% | 97.8% |
| Visible: C | 20.5% | 42.6% | 76.0% | 92.5% | 99.96% |

Half the visible light comes from outside 196, 66 and 35 r_g. The outer temperature in B is 11,400 K at 60 r_g and 8,000 K at 100; in C, 6,400 and 4,500 K, a genuinely warm colour.

| Film observer (B) | Disk light, r_out 30 / 60 / 300 over 18 | Sphere covered, 18 → 60 r_g | Sky visible, 18 → 60 |
| --- | --- | --- | --- |
| 60 r_g | 2.5 / 8.1 / 11.2 | 0.7% → 15% | 99% → 85% |
| 30 r_g | 3.2 / 5.1 / 5.3 | 3.1% → 35% | 97% → 65% |
| 14 r_g | 1.30 / 1.37 / 1.39 | 21% → 40% | 78% → 59% |
| 4.9 r_g | 1.12 / 1.17 / 1.19 | 22% → 27% | 72% → 67% |
| photon sphere | 1.16 / 1.23 / 1.25 | 11.5% → 14.7% | 79% → 76% |
| film end | 1.18 / 1.27 / 1.30 | 2.5% → 3.3% | 74% → 74% |

Higher-order images gain little: their share of the disk light rises from 36% to 38% at the film's end.

**What it means.** The omitted disk would transform the opening and the approach, and is a 20–30% effect after 5 r_g. A natural edge at 18 r_g is not supported by self-gravity (215–2,700 r_g).

**Options:**
1. **Keep 6–18 r_g and say so (recommended for I5).** The film shows the luminous inner disk; the caption and records state the scope.
2. **Add an outer component to 60 r_g** as its own improvement. It needs new reach tables, re-validated coverage and occultation, D09 statistics at larger radii, and a composition review, since a third of the sky would be hidden on approach.
3. **Choose a scenario with a physical small disk**, such as debris from a disrupted star. Not studied here.

## 4. Stellar atmospheres (sections 9, 10, 11)

**Library** (`tools/light02_atmospheres.py`, `cosmic_engine/atmospheres.py`; sources in `tools/data/atmospheres/README.md`). ATLAS9 (Castelli & Kurucz 2004), 3,500–50,000 K, and PHOENIX, 2,000–3,400 K, both solar abundance; three luminosity classes, with gravity following temperature. Coverage is 90 nm–10 µm, so the film's 137 nm–6.8 µm needs **no blackbody tail**.

**Against measured spectra** (Pickles 1998; visible luminance ratio to the measured star; temperatures set by rest colour):

| Star | Blackbody, g = 0.38 / 0.5 / 0.7 / 2 / 3 | Atmosphere, same |
| --- | --- | --- |
| O5 V | 7.0 / 1.7 / 0.9 / 1.00 / 1.18 | 7.8 / 1.9 / 0.9 / 0.96 / 1.11 |
| B5–7 V | 1.8 / 2.0 / 1.2 / 0.95 / 1.00 | 1.3 / 1.2 / 1.0 / 0.95 / 0.98 |
| A2 V | 2.6 / 3.2 / 1.3 / 0.99 / 1.25 | 1.4 / 1.2 / 1.0 / 0.96 / 1.18 |
| G2 V | 7.2 / 2.6 / 1.3 / 0.90 / 0.76 | 1.4 / 1.2 / 1.0 / 0.90 / 0.91 |
| F0 I | 10.8 / 7.5 / 1.3 / 0.87 / 0.88 | 1.2 / 1.0 / 1.0 / 1.00 / 1.08 |
| K0 III | — / — / 1.6 / 0.98 / 0.77 | — / — / 1.1 / 0.87 / 0.85 |

- **O stars** are the exception: neither model matches O5 V below g = 0.5 (0.7% of the resolved light).
- **M stars** can't be fitted by rest colour. Their models instead match the textbook V−K sequence: 4.8, 5.8, 6.5, 7.1 at 3560, 3420, 3330, 3240 K for giants, where blackbodies give 3.2–3.8. The textbook values are from memory, not re-verified.
- **Gravity:** at g = 0.5 a 3,600 K giant has 0.17× a dwarf's light, at g = 4 twice. Temperature alone does not fix a spectrum.
- **Metallicity** ([M/H] = −0.5): ≤ 5% above 6,700 K at g ≥ 0.7; 1.4–2.8× more ultraviolet for G–K stars at g ≤ 0.5; up to 29% less for 3,500 K. A stated uncertainty, not modelled.

**A defect in the accepted iteration.** The catalogue draws supergiant temperatures with 0.25 dex of unbounded scatter. Fourteen came out below 2,000 K (down to 1,058 K). Normalised at V, such a star would radiate an enormous infrared luminosity. They held 7% of the resolved light at g = 2 with blackbodies and would have held 72% with atmospheres. No star of that visual luminosity is cooler than about 3,400 K ([red supergiant scale](https://arxiv.org/abs/astro-ph/0504337)). The spectrum's temperature is now floored at 3,400 K (supergiants) and 3,200 K (giants): 2,315 stars, 0.35% of the rest light. The frozen catalogue is unchanged.

| Resolved starlight against the refined model | g = 0.5 | 0.7 | 1.5 | 2 | 4 | 6.5 | 8.2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| LIGHT-01/01 | 1.45 | 1.14 | 0.90 | 0.68 | 1.38 | **5.2** | **9.8** |
| Blackbodies with floors | 1.45 | 1.14 | 0.89 | 0.63 | 0.37 | 0.41 | 0.49 |

**Unresolved light.** LIGHT-01/01 was 1.7–1.9× too bright at g = 0.5 and 0.5–0.6× too faint at g = 4, in every field.

**In the film** (hemisphere toward the hole, refined over 01): 1.00 at 14 r_g, 1.10 at 4.9, 1.32 at the photon sphere, 1.61 at the horizon, 1.69 at the end. The rear hemisphere changes by ≤ 2%. The near-critical glow turns warm, from cool giants' infrared light.

**Galaxy.** Its three single blackbodies are replaced by composite populations with the same rest colour (Δu'v' 0.001–0.013). At g ≥ 3 the old components were 3–9× too faint.

## 5. Photometry and extinction (sections 12, 13)

**Photometry.** Against the tabulated Johnson V, the catalogue's ȳ-based magnitude differs by 0.030 ± 0.021 mag (p1–p99: 0.001–0.078), from 0.07 for M stars to −0.006 for O stars, plus about 0.015 per magnitude of A_V. **Retained**, with the colour term documented; no magnitude was changed.

**Extinction beyond 1.8 µm** now follows Gordon et al. (2021), the diffuse Milky Way average; the steeper CCM extrapolation is gone.

| A_λ/A_V at | 2.16 µm | 3.5 | 4.5 | 5.8 | 6.8 |
| --- | --- | --- | --- | --- | --- |
| CCM extrapolated (01) | 0.117 | 0.054 | 0.036 | 0.024 | 0.018 |
| **G21 (adopted)** | 0.117 | 0.057 | 0.040 | 0.028 | 0.025 |
| I05, dense sightlines | 0.117 | 0.067 | 0.055 | 0.049 | 0.046 |

Scene effect: G21 against CCM, ≤ 1% at g ≤ 4 and up to 7% toward the Galactic centre at g = 8.2. With I05 the centre would be 22% fainter there and ≤ 2% elsewhere. I take 20% as the uncertainty of the most obscured directions at the film's very end. The effective distant-source approximation is unchanged.

## 6. Diffuse light: angular convergence and filtering (sections 14, 15)

`tools/light02_angular.py`, at every pixel of the generator's own 1024 × 512 map, seeds 7 and 11 (worst over g 0.4–8.2):

| Representation | All sky p99 / max | Plane, \|b\| < 5° | Poles | Steepest 5% |
| --- | --- | --- | --- | --- |
| Table 256 × 128 (01) | 6.3% / 42% | 17% / 42% | 0.1% | 16% |
| Table 512 × 256 | 2.5% / 17% | 6.4% / 17% | < 0.1% | 6.2% |

So the accepted table was not converged where dust varies. It also pooled the mean map's pole rows across opposite poles, a small bug that disappears with it.

**Filtering matters more.** The old scheme multiplies filtered rest light by the spectral factor at the footprint's centre:

| Footprint (pixels of 0.35°) | Old scheme p99 / max | Linear maps p99 / max |
| --- | --- | --- |
| 9 × 9 | 6.8% / 31% | 6.4% / 8% |
| 27 × 27 | 43% / 195% | 6.0% / 7% |
| 81 × 1 strip | 147% / 480% | 4.8% / 6% |

(The linear maps in this comparison have 8 functions; the adopted 12 are better, below.)

**Adopted: linear coefficient maps** (`cosmic_engine/spectral_sky.py`). Observed light is a sum over populations, so 12 maps a_k(direction) times 12 basis functions b_k(g) reproduce it. Mip-mapping these maps averages the *radiance itself*; no factor is ever averaged apart from its light. The basis reaches p99 1.9% and maximum 2.7% on directions it never saw, in both seeds.

**The maps as built, against direct sums** (`tools/light02_maps.py`, half-float as uploaded):

| | Total light, g 0.4–8.2 | Cells, p95 | Δu'v' p95 |
| --- | --- | --- | --- |
| Mean map (1.07 M stars, 5.6° cells) | −0.4% to +1.6% | ≤ 3.8% | ≤ 0.004 |
| Unresolved (faint integral + every candidate star) | −0.4% to +0.8% | ≤ 2.1% | ≤ 0.002 |

Rest-frame light matches the frozen maps to +0.12% and −0.43%. Each star is still in exactly one of the explicit set, the mean map or the unresolved map.

## 7. Lookup tables (section 16)

`tools/light02_tables.py`. 96 uneven temperature columns per class (dense at 3,200–3,800 K, with every floor on a node), three classes, three galaxy composites, 33 A_V values to 8 mag, 256 g values.

| Set (luminance error) | p50 | p95 | p99 | Max | Δu'v' max |
| --- | --- | --- | --- | --- | --- |
| Random, film range g 0.36–8.7 | 0.05% | 0.43% | 1.7% | 33% | 0.009 |
| A_V 6–8 | 0.05% | 0.47% | 1.9% | 19% | 0.009 |
| Cell mid-points | 0.05% | 0.58% | 2.0% | 32% | 0.009 |
| Full table domain, g 0.25–12 | 0.06% | 0.65% | 3.3% | 30% | 0.013 |
| Catalogue stars as packed | 0.14% | 0.80% | 2.7% | 30% | 0.009 |

The maxima are cool stars in deep redshift: where the result is below 1% of rest light, the absolute error is at most 4 × 10⁻⁴ of rest light. Weighted by light over the catalogue, the mean error is 0.20%. The catalogue stays inside the table: A_V ≤ 5.84, no star above 60,000 K, none below the floors.

**Records** pack A_V (10 bits), class (2) and temperature column (12) into the existing channel: 0.07% in T, 0.004 mag in A_V. **Out-of-domain lookups** now raise a flag carried in alpha (1,024 per sample). No film frame raised it.

## 8. What D09's field means (section 17)

**Audit.** The field has two channels: R, a broad log-normal tracer introduced as surface density; and G, intermittent ribbons introduced as dissipation, 30% of the light. D0 uses their mean-one mix *m* as brightness and as a colour index. Measured on the annulus: σ(ln m) = 0.68, p1–p99 0.20–5.2, maximum about 100; the top 5% of texels hold 22% of the light.

| Reading | Physical standing |
| --- | --- |
| Local dissipation → local flux (D2) | **Best motivated.** In a thin disk F is set by dissipation and the surface is thermal. It needs structures to outlive the thermal time, 1/(αΩ) ≈ 1.6 orbits at α = 0.1; the shortest ribbons don't. |
| Surface density | At fixed local dissipation the flux does not depend on Σ. Channel R can only act through dissipation. |
| Emissivity, optical depth (D1) | Not motivated: effective depths are 13–20, so the surface is near a blackbody. D1 is kept as a diagnostic. |
| Filling factor of hot patches | Plausible below the resolution, and equivalent to D5. |
| Colour index (D0) | Artistic. |

**The amplitude is the real issue.** As a flux, D09's mix means a temperature scatter of only **0.074 dex**. It was tuned by eye for D0, where brightness is proportional to m. Quasar disks have been inferred to need 0.35–0.50 dex ([Dexter & Agol 2011](https://ar5iv.labs.arxiv.org/html/1012.3169)), although [a later variability test](https://arxiv.org/pdf/1503.00001) disputes it. Nothing physical fixes the amplitude at D09's value.

## 9. Thermal material candidates (sections 18, 19)

| Model | Local flux | Extra physics | Status |
| --- | --- | --- | --- |
| D0 | — | golden palette | artistic; frozen |
| D1 | F(r), brightness × m | — | diagnostic |
| D2 | F(r) m | — | physical |
| D3 | D2 | f_col(T) of Done et al. 2012 (01 used a fixed 1.7) | physical for A; f_col = 1 in B and C |
| D2L | D2 | electron-scattering limb law, (1 + 2.06 µ)/2.373 | physical (scattering opacity dominates) |
| D5h, **D5** | F(r) m^p/⟨m^p⟩, p = 1.5, 2 | limb law | **phenomenological amplitude**, 0.11 and 0.15 dex |

**Energy.** D5 conserves the Page–Thorne flux per ring. ⟨m^p⟩ is computed at every mip level (2.35 at full detail to 1.04 at the coarsest), so the energy does not depend on viewing distance. D5's visible light is lower than D2's because its hottest patches radiate in the ultraviolet. The field enters once, through temperature only.

**Contrast on disk pixels** (standard deviation of high-passed ln Y, 8K pitch). Iteration 01's 0.90 → 0.69 included sky and edges; the disk is now isolated exactly, as the pixels where two renders with identical skies differ.

| 14 r_g | 16,434 K | 29,225 K | 70,222 K | Visible light against D2 (29,225 K) |
| --- | --- | --- | --- | --- |
| D0 | 0.49 | 0.49 | 0.49 | — |
| D1 | 0.41 | 0.40 | 0.40 | 1.10 |
| D2 | 0.22 | 0.16 | 0.12 | 1 |
| D3 | 0.22 | 0.14 | 0.13 | 0.94 |
| D2L | 0.22 | 0.16 | 0.12 | 0.93 |
| D5h | 0.31 | 0.24 | 0.18 | 0.85 |
| **D5** | **0.44** | **0.32** | 0.25 | 0.70 |

The finest band (3–5 pixels) behaves alike: D0 0.100, D2 0.031, D5 0.063 at 29,225 K. Close up (8 r_g): D0 0.27, D2 0.16, D5 0.26. Sheets: `analysis/materials-*.png`, `analysis/compare-*.png`.

**Appearance.** D2 reads as smooth blue ribbon. D5 shows the accepted D09 filaments again, as hotter, bluer threads over darker gas. No new morphology and no display-contrast multiplier is involved.

**Why p = 2.** p is a free parameter and I chose it. p = 2 is the largest value that stays well below the literature's scatter and still resolves: at p = 3, ⟨m^p⟩ is already 22, so rare texels would hold most of the energy.

## 10. Display experiments (section 20; presentation only)

`tools/light02_display.py` (`display/sheet-*.png`). The scene-linear frame is the input and never changes. Steps, in order: exposure, white balance (Bradford), gamut mapping, the accepted tone curve, optionally the accepted bloom. The disk's luminance is matched across variants, and bloom-off versions are included.

| Variant | Kind | Result |
| --- | --- | --- |
| Accepted D65 | physical colour | The disk (x, y = 0.250, 0.249) shows blue |
| + gamut mapping | neutral correction | Negative components desaturate toward their own luminance instead of being clamped. Barely visible: it affects stars, not the disk |
| Half-way white balance | camera choice | Pale blue disk; the sky warms slightly |
| Disk-neutral white balance | camera choice | **Grey-white disk**, brown sky |
| Warm grade (neutral shown at 4,200 K) | **artistic** | Gold-like disk, orange sky |

White balance can make this disk neutral but not golden. A golden presentation is a grade and must be labelled as one. The choice is left to I6; the half-way balance is the mildest option that relieves the uniform blue.

## 11. Disk against sky (section 21)

Calibration: V = 0 at 2.54 × 10⁻⁶ lx for the catalogue; the disk's blackbody luminance for T_max.

| 14 r_g, B with D5 | Value |
| --- | --- |
| Disk, median | 9 × 10¹⁰ cd/m² |
| Sky, median / p99.9 / brightest star pixel | 1.1 × 10⁻³ / 7.9 × 10⁻³ / 5.6 cd/m² |
| Gap between the medians | 46 stops |
| Our presentation gain, sky over disk | 1.2 × 10¹³ |

| | `display/calibration-*.png` |
| --- | --- |
| A | Physical luminance, shown as a logarithm |
| B | One exposure: set for the disk, the sky is black; set for the sky, the disk is solid white |
| C | Independent scales for disk and sky (ours) |
| D | Recommended wording: *"a scientific visualisation; the disk and the sky are exposed separately"* |

**Every independent normalisation:** the disk constant (6.3 × 10⁻¹² scene units per cd/m² for B; matched to D0's mean rest light); the sky's scale (6.92 × 10⁻⁵, SKY-01's parity with S0); the artistic sky gain 2.83; the exposure, −0.5 EV. Within each source, relative brightness and spectral shifts are physical.

**Occultation.** At the physical ratio a partly covered pixel is all disk. Float32 rounding also leaves about 5 × 10⁻⁸ scene units of disk light just outside the outer edge: invisible here, but brighter than the sky at the physical ratio. Any future calibrated rendering must remove it.

## 12. Inclination sweep (section 24)

`analysis/inclination.png`, `analysis/inclination.json`. Diagnostic disk orientations at 13.9 r_g, with the film's free-falling observer and the full g. "Asymmetry" is the mean disk luminance on the approaching side over the receding side.

| Inclination | D0 (legacy g³) | D2 | D2 + limb law | D5 | Colour difference between sides (D5, Δu'v') |
| --- | --- | --- | --- | --- | --- |
| 0° | 0.90 | 0.97 | 0.97 | 0.94 | 0.001 |
| 45° | 1.96 | 1.39 | 1.64 | 1.62 | 0.003 |
| 68° (film) | 2.57 | 1.55 | 1.85 | 1.89 | 0.005 |
| 85° | 2.15 | 1.51 | 1.71 | 1.65 | 0.003 |

- Face-on, g is azimuthally symmetric to better than 1% at fixed radius; what remains is the field's patchiness.
- The limb law **increases** the asymmetry: aberration tips the approaching gas's emission toward its normal.
- The colour difference is tiny at 29,000 K. Brightness carries the asymmetry.
- D5's filaments stay readable at every inclination; D2's are weakest face-on and edge-on.

## 13. Frequency across a pixel, and crossing 5+ (section 22)

`tools/light02_footprint.py` (`footprint/*.json`) traces 12 × 12 independent sub-rays per pixel through the real D09 field, at the 8K pitch, one spatial sample.

| Disk image | Centre g: p90 / max error | One g per part (4 parts): p90 / max |
| --- | --- | --- |
| Second order | about 1% / 3–10% | ≤ 0.9% / ≤ 2.1% over all cases |
| Third order | 5–8% / 9–18% | |
| Inner zero-torque edge | ≤ 0.4% / ≤ 7% | |

- **Correction to 01.** Its "≤ 1.3% for the third order" rested on four pixels. The real error is several times larger.
- **Refinement (`disk_part_g`).** For a ray with fixed energy E and angular momentum L_z, g depends only on the radius it lands at: g(r) = √(1 − 3/r)/(E − L_z r^−3/2). Each footprint part uses its own radius. Against traced sub-rays the formula is within 0.03–0.34% (p90), 0.6% at worst; the centre ray's g is up to 48% off at the same points. It costs under 1% of a frame (§17).
- **Order of averaging.** A mip level averages D09's field *before* it becomes a temperature. A deliberately pessimistic test (one average over the whole pixel, full-detail ⟨m²⟩) changes visible light by 10–14% (p90) on the second order, 17–25% on the third, up to 22% on the first order at the film's end, and 73% at worst. The renderer does better, with four parts per footprint and a per-level ⟨m^p⟩, but its own error was not isolated. This is now the largest footprint uncertainty.
- **Sky.** g changes by only 0.11% across an 8K pixel at the photon sphere and 0.93% at the film's end, so one g per pixel is enough for stretched stars and the structured galaxy.

**Crossing 5+** (the preserved failing case), rendered directly with the new spectral conditions (`hdr/cross5.json`):

| State, material | Share of disk light | Largest share of any pixel | Display change if removed / 20% wrong |
| --- | --- | --- | --- |
| Film end, D0 | 0.010% | 8.5% | 3 / 1 codes |
| Film end, D5 at 29,225 K | 0.017% | 0.37% | 1 / 1 |
| Film end, D5 at 16,434 K | 0.017% | 0.55% | 1 / 1 |
| Horizon, D0 | 0.025% | 6.4% | 3 / 1 |
| Horizon, D5 at 29,225 K | 0.026% | 0.18% | 1 / 1 |
| Horizon, D5 at 16,434 K | 0.028% | 0.26% | 1 / 1 |

The thermal disk does not amplify the problem; it shrinks it. In the pixels where this component is strongest, its own light falls 8–20-fold against D0 (with the legacy g³ law), and at the film's end the refined sky behind it is also about 18 times brighter. The known +20% excess is worth at most 1 code of 255. The numerical issue itself stays with I10.

## 14. HDR and negative components (section 23)

**Mechanism of the vanishing negatives** (`hdr/negatives.json`). It is ordinary underflow, not clamping. Half float stores and returns negatives correctly down to its smallest subnormal, 5.96 × 10⁻⁸. On a film frame, 6,189 components were negative in float32; 5,718 became zero, **every one** smaller than half that subnormal, and all 471 larger ones survived. All negatives together are 3 × 10⁻⁷ of the frame's light. 01's wording ("half float flushes most negatives") was right about the count and wrong about the importance.

**8K stress** (full 7680 × 3840 sphere, one sample; `hdr/stress.json`):

| State | Largest component | Headroom below 65,504 | Clipped / non-finite / out of domain |
| --- | --- | --- | --- |
| 14 r_g | 541 | 121× | 0 / 0 / 0 |
| Photon sphere | 1,800 | 36× | 0 / 0 / 0 |
| Horizon | 3,966 | 16.5× | 0 / 0 / 0 |
| Late interior | 5,205 | 12.6× | 0 / 0 / 0 |
| Interior | 11,412 | 5.7× | 0 / 0 / 0 |
| Film end | 18,067 | **3.6×** | 0 / 0 / 0 |

- Maxima are identical for D2 and D5 and at both temperatures: blueshifted starlight sets them, not the disk.
- Half-float maxima agree with float32 to 0.04%, so half float would not clip here. float32 stays the recommended path: 3.6× is thin, and a different placement of one bright star could use it up.
- The bloom buffers are still half float. With these maxima the copy is safe. The bloom sampling correction remains I6's.

## 15. Native visuals (sections 19, 23)

155 frames at matched states (`views/`; sheets in `analysis/`; 24 native crops in the bundle): 0 non-finite and 0 out-of-domain pixels.

- **Disk.** D2 is a smooth blue sheet. D5 restores the filaments and dark lanes of D0, clearest at 16,434 K. D0's highlights stay brighter and more varied in colour.
- **Colour.** Every thermal candidate is blue throughout, with less colour variety than the golden palette.
- **Sky.** Against 01, the hemisphere toward the hole is brighter by 1.00× (14 r_g), 1.10× (4.9 r_g), 1.32× (photon sphere), 1.61× (horizon) and 1.69× (film end), from the atmospheres and infrared extinction. The rear sky changes by at most 2%.
- **Orange stars.** Many lensed stars near the hole now look orange where D0's sky showed blue. 01's spectral sky shows the same; I did not isolate which population causes it.
