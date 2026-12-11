# LIGHT-01 / 03 — Spectral consolidation and final I5 reference

**Status:** accepted (2026-12-11); I5 complete within its current scope. Corrected after review: the ring range in §3, the wording on the flux limit in §2, the floor count in §6. Branch `light-01-iteration-03` from `b2763f7`. The interactive default, D09, the skies and every frozen LIGHT-01/01 and LIGHT-01/02 configuration render bit-identically. New: the presets `I5-B` and `I5-C`, and the options `disk_radiance_version=2` and `disk_flux_limit`.

Artifacts: `renders/refinements/LIGHT-01/03/`; bundle `independent-review.zip`.

## Summary

| Question | Answer |
| --- | --- |
| Are D5's extremes physical? | **No.** 0.6% of the area carried 38% of the energy, at up to 980 times the mean flux and 163,000 K. A thin disk cannot hold such patches. |
| Did D5 keep each ring's Page–Thorne flux? | **No; my claim was wrong.** The norm was one constant for the whole disk. The film's luminosity wandered between 0.82 and 1.53 of its target, and single rings of other seeds reached 8 times theirs. |
| What changed? | The local flux is bounded at about 10 times the ring mean, where one-zone thickness reaches H/r = 0.1, and normalised by a fixed radial profile. Luminosity stays within 0.85–1.12; the hottest gas is 51,000 K. |
| What does it cost visually? | In scenario B the disk is 21–26% brighter and loses about a fifth of its local contrast (§8). |
| Is the radiance filter's colour good enough? | It is now. The colour comes from the filtered spectrum's own slope, at no extra memory: Δu'v' ≤ 0.004 over the whole range, against up to 0.024 before. Every thermal model uses the same filter. |
| Should f_col be applied locally? | Not by default: 7–9% less light, no visible colour change. It stays available. |
| Are the stellar parameters sound? | Yes where it matters. Implausible combinations carry at most 4% of strongly blueshifted light. |
| Why is the sky warm near the hole? | M giants. Their true spectra are very bright in the infrared, which blueshift brings into view. With blackbody stars the warm features vanish. Physical; kept. |

## 1. Freeze (section 3)

`tools/light03_control.py record|verify light02` stores eight configurations at three film states: D0 with both skies, LIGHT-01/01's D2, the refined sky with D2, D5 for B and C, the superseded field-filtered D5, and a half-float target. Each record holds the settings, digest, material constants, the scene-linear frame's hash and one accepted display transform, plus hashes of the atmosphere library, source table, coefficient maps, bases and star records (`tools/data/light02_freeze/`).

## 2. D5's fluctuations (section 4)

`tools/light03_d5.py`, full-resolution field, 25 film times plus 21 long-run times, five seeds. Seed 42 (the film's), scenario B:

| | LIGHT-01/02's D5 | Final, bounded |
| --- | --- | --- |
| Temperature, by area: median / 99% / 99.9% / maximum | 18,800 / 50,300 / 82,700 / **163,500 K** | 22,700 / 43,800 / 48,500 / **50,700 K** |
| Temperature, by emitted energy: median / 99% | 45,500 / 155,700 K | 31,700 / 48,700 K |
| Largest local flux over the ring's mean | 980 (the histogram's end) | 9.6 |
| Area and energy above 5 × the mean | 2.7% / 56% | 2.9% / 19% |
| Area and energy above 20 × | 0.6% / 38% | 0 / 0 |
| Temperature scatter | 0.148 dex | 0.127 dex |

Scenario C has the same ratios; its maximum falls from 92,000 to 28,500 K.

**Why a bound.** In the inner disk radiation pressure holds the surface up, so thickness grows with flux. The same one-zone model as LIGHT-01/02, at multiples of the mean flux (α = 0.1; B and C agree to 1%):

| Flux | H/r at 9.55 r_g | H/r at 14–18 r_g | Effective optical depth at 9.55 r_g |
| --- | --- | --- | --- |
| 1 × | 0.007 | 0.010–0.011 | 17–20 |
| 3 × | 0.021 | 0.031–0.032 | 2 |
| **10 ×** | 0.070 | **0.104–0.108** | 0.2 |
| 100 × | 0.70 | 1.0–1.1 | < 0.1 |
| 1,000 × | 7.0 | 10–11 | — |

**What this does and does not show.** The model is a steady state; a brief flare keeps the surface density it started with and stays more opaque than the table says. It is used only for a scale: beyond about 10 × the mean, a thin emitting surface is not a defensible picture. The bound q/(1 + q/10) is smooth, so no edges appear. It limits q itself to below 10. The flux ratio is q/⟨q⟩(r), so its limit is 10/⟨q⟩(r): 9.6 for seed 42, but not a guaranteed value for every seed and radius.

**Extent and persistence** of patches above 20 ×, in the old field: about 0.03 r_g wide (three texels; the largest 0.16 r_g), against a disk thickness of 0.07–0.2 r_g. Half survive 0.4 disk seconds, in which the gas turns at most 0.6 radian on the film's disk clock. The thermal time at α = 0.1 is about 10 radians. Two limits follow, and the bound does not remove them:
- the finest knots are narrower than the disk is thick, so real radiation would blur them;
- they change faster than the gas could heat and cool.

D5 remains a phenomenological material. The quasar literature motivates temperature fluctuations, not this amplitude, scale or timing.

## 3. Energy over radius and time (section 5)

**How ⟨m²⟩ was obtained in LIGHT-01/02:** one number for the whole annulus, averaged over three times, per seed. Not per ring, not per frame. Its report said "each ring keeps its Page–Thorne flux"; that was never measured and is false.

Bolometric flux over the intended Page–Thorne flux:

| | One constant (02) | **Fixed radial profile + bound** |
| --- | --- | --- |
| Disk luminosity over the film, seed 42 | 0.82–1.53 | **0.85–1.12** |
| Over the long run, seed 42 | 0.82–2.52 | 0.85–1.18 |
| Film luminosity, four other seeds | 0.57–2.08 | 0.93–1.10 |
| Ring means over time, seed 42 | 0.93–1.95 | 0.918–1.097 |
| Ring means, four other seeds | 0.38–8.18 | 0.85–1.16 |
| A ring at one instant, standard deviation | 66% | 16% |

- **The normalisation now:** ⟨q⟩(r), a cubic in radius, fitted to ring means over 32 times of the field's long-run evolution (0–970 disk seconds) and then fixed. Nothing is recomputed per frame, so it adds no correlation between distant parts of the disk and no artificial flicker.
- **What remains** is the field's own variability: the whole disk drifts by about ±13% over the film. D09's field with no power law (D2) drifts by −5% to +16%. A real disk varies too; forcing it flat per frame would hide that and is not done.
- **Footprint size:** light at 1 × 1 and 2 × 2 samples matches 8 × 8 (§5).
- **Visible light is never renormalised.**

## 4. Local colour correction and limb law (section 6)

**f_col.** D3 now applies the Done et al. 2012 correction at each texel's own temperature, with I = f⁻⁴ B(fT) so each patch keeps its bolometric flux. With the bound, only gas above 30,000 K is affected. Against I5-B:

| View | Disk light | Darkest 5% of changes | Colour change, p95 |
| --- | --- | --- | --- |
| 14 r_g, first / second order | −7.4% / −9.4% | −18% / −17% | 0.0006 / 0.0005 |
| Photon sphere, first | −8.4% | −30% | 0.0005 |
| Film end, first | −6.9% | −24% | 0.0002 |

It dims the brightest threads a little and changes no colour visibly. The formula describes steady annuli, not short-lived knots. **Decision: off in the reference**, available as `disk_spectral=D3 disk_fcol=-1`.

**Limb law.** (1 + 2.06 µ)/2.373 integrates to 1.0001 of its flux. The grey absorption law (2 + 3µ)/4 differs from it by under 10% for µ > 0.2 and by up to 19% at grazing. The real uncertainty is that hot photospheres are less limb-darkened in visible light than any grey law (a hot star's V coefficient is about 0.3 against 0.6), so the single law probably overstates the effect in the cooler, more absorbing gas. LIGHT-01/02's sweep bounds the consequence: the left–right brightness ratio at the film's inclination is 1.55 with no law and 1.85 with this one. Kept.

## 5. Radiance filter (section 7)

`cosmic_engine/disk_material.py` serves D1, D2, D3 and any flux power.

**Colour from the slope.** LIGHT-01/02 took the colour of the blackbody with equal brightness. But the four stored responses already contain the mixture's spectral slope: observing at a shifted temperature is observing at a shifted frequency. The shader now differentiates its own interpolation and takes the colour of the blackbody with that slope.

Independent integration of random mixtures from D5's measured distribution (`tools/light03_mixture.py`; bounded, 4 texels per average; Δu'v' p95 / brightness p95):

| g·T | 4,000 K | 6,000 K | 8,000 K | 11,000 K | 16,434 K | 29,225 K | 70,000 K |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Equal brightness (02) | 0.022 / 7.9% | 0.017 / 0.7% | 0.013 / 0.5% | 0.009 / 0.8% | 0.005 / 1.3% | 0.002 / 0.1% | < 0.001 / 1.2% |
| **Slope**, same nodes | 0.010 / 7.9% | 0.003 / 0.7% | 0.001 / 0.5% | 0.001 / 0.8% | 0.001 / 1.3% | 0.001 / 0.1% | < 0.001 / 1.2% |
| Eight nodes (+171 MiB) | 0.001 / 0.1% | 0.002 / 0% | 0.001 / 0% | 0.001 / 0% | 0.001 / 0% | < 0.001 / 0% | < 0.001 / 0% |
| Four Y + four Z (+171 MiB) | 0.002 / 7.9% | 0.001 / 0.7% | 0.001 / 0.5% | 0.001 / 0.8% | 0.001 / 1.3% | < 0.001 / 0.1% | < 0.001 / 1.2% |

Moving the nodes to 3,500, 6,000 and 16,000 K (plus the hot limit) fixes the cool end: at most 0.004 in colour and 1.6% in brightness from 3,500 to 150,000 K. The two larger representations are not worth 171 MiB.

**In the renderer** (`tools/light03_filter.py`; 8K pitch, against 8 × 8; worst of three states, at 2 × 2):

| Material | Light, first / second order | Pixel colour, p95 |
| --- | --- | --- |
| **I5-B** | 0.2% / 0.3% | 0.0011 |
| I5-C | 0.2% / 0.2% | 0.0015 |
| D2 | 0.1% / 0.2% | 0.0009 |
| D1 | 0.0% / 0.3% | 0.0006 |
| I5-B with f_col | 0.3% / 0.4% | 0.0013 |
| D5 of LIGHT-01/02 | 0.3% / 0.4% (C: 0.7%) | 0.0017 (C: 0.0036) |

A bug found by this test: D1 first lost 14–27% of its light, because the scene shader applied the modulation a second time. Fixed before use.

## 6. Stellar parameters (section 8)

`tools/light03_stars.py`: for all 1,071,376 resolved stars and the 4,217,981 candidates behind the unresolved map, the bolometric correction of each star's own atmosphere gives its luminosity and radius.

| Type | M_V, median | Temperature | Luminosity, median (99%) | Radius, median (99%) |
| --- | --- | --- | --- | --- |
| A | 1.4 | 8,800 K | 24 (71) L☉ | 2.1 (3.8) R☉ |
| G | 4.4 | 5,750 K | 1.5 (5.5) | 1.25 (2.5) |
| G/K giant | 0.1 | 4,700 K | 100 (570) | 15 (41) |
| M giant | −1.3 | 3,600 K | 1,600 (29,000) | 101 (545) |
| Supergiant | −5.5 | 8,000 K | 23,000 (600,000) | 63 (1,750) |

The medians are ordinary stars of their kinds. Implausible combinations among the resolved stars:

| Combination | Stars | Share of visible light at g = 1 / 2 / 8.2 |
| --- | --- | --- |
| Above the Humphreys–Davidson luminosity limit | 9 | 0.00% / 0.06% / 0.18% |
| Cool supergiants larger than 1,500 R☉ | 22 | 0.04% / 0.5% / 0.9% |
| Giants brighter than 30,000 L☉ | 502 | 0.06% / 2.6% / 4.2% |
| Temperature raised to a floor by more than 0.5 K | 2,299 | 0.3% / 12% / 19% |

- **2,299 or 2,315?** LIGHT-01/02 counted every star below a floor (2,315: 2,217 giants, 98 supergiants). This audit ignored changes under 0.5 K, which drops 16 stars. Both describe the same catalogue.
- **No correction.** The unphysical tail is bounded at about 4%, and the candidates show the same shares within 1 percentage point. Catalogue identities, magnitudes and colours are untouched.
- **The floor is the largest uncertainty:** stars at a floor carry 12–19% of blueshifted starlight, so the exact value (3,200 K for giants) matters at that level.
- **The ten brightest stars** hold 4–6% of the light at g ≥ 1 and 17% at g = 0.5.
- **M dwarfs** near the bright end of their wide magnitude spread have radii of tens of solar radii. They carry at most 1% of the light.

**One convention everywhere.** Individual records, the mean map, the candidates, the analytic faint population and the galaxy composites all take temperatures through the same floor function (`atmospheres.spectral_teff`) and spectra from the same library.

## 7. The warm sky near the hole (section 9)

`tools/light03_warm.py` rebuilds the sky with one ingredient changed at a time (`warm/variants-*.png`). "Warm" pixels are the brightest tenth with red over 1.5 × blue.

| Photon sphere, sky only | Total light | Warm pixels | Light in the accepted sky's warm pixels |
| --- | --- | --- | --- |
| **Accepted sky** | 1 | 4,511 | 1 |
| Blackbody spectra instead of atmospheres | 0.55 | **43** | 0.38 |
| LIGHT-01/01's sky | 0.57 | 58 | 0.56 |
| No temperature floors | 2.26 | 5,562 | **12.7** |
| Older infrared extinction | 1.00 | 4,545 | 1.00 |

**Cause: the real spectra of M giants.** Molecular bands suppress their visible light, so they are much brighter in the infrared than a blackbody of equal visual magnitude. At the frequency ratios of these pixels (about 1.5 at 14 r_g, 1.7–2.8 at the photon sphere) that infrared is shifted into view. Of all warm starlight, M giants give 94% at g = 1.6 and 97% at g = 2. By g = 3 their light has turned neutral, so the warm zone is a band, not the whole centre.

**Ruled out:** the linear coefficient maps (the blackbody variant uses the same maps and shows no warmth); the galaxy composites (no neighbouring galaxy in these views); out-of-domain lookups (none); negative channels or gamut clamping (no negative pixel in these views; mapping changes nothing); the floors (they *reduce* the effect 13-fold); the extinction law (0.02%); class decoding and packing (no error in 1.07 million stars, §9); lost or doubled light in the mean map (LIGHT-01/02 §6, within 1.6%). Individual stars and unresolved light share the effect about equally (45% and 55%).

The warm features stay. LIGHT-01/02's report called the cause unknown; this settles it.

## 8. Native comparisons

`tools/light03_final.py views`; sheets `sheet-*.png`; matched cameras, states and exposure; D0, LIGHT-01/01's D2, LIGHT-01/02's D5, I5-B, I5-C. 48 frames: no non-finite and no out-of-domain pixel.

| Local contrast on disk pixels (scene-linear) | D2 | D5 of 02 | **I5-B** | I5-C | Disk light, I5-B over 02's D5 |
| --- | --- | --- | --- | --- | --- |
| 14 r_g, crop | 0.15 | 0.31 | **0.25** | 0.34 | 1.25 |
| 14 r_g, wide | 0.14 | 0.30 | **0.24** | 0.32 | 1.21 |
| Close material, 8 r_g | 0.11 | 0.22 | **0.17** | 0.25 | 1.26 |
| Photon sphere | 0.18 | 0.40 | **0.32** | 0.43 | 1.24 |
| Film start | 0.17 | 0.37 | **0.30** | 0.43 | 1.26 |

**The trade-off.** The bound costs about a fifth of D5's local contrast. I5-B is visibly softer than LIGHT-01/02's D5, with fewer white knots and shallower dark lanes, though its filaments stay clear and it has about 1.7 times D2's contrast. Two reasons: energy that sat in extreme knots now lights the gas between them, and the disk is about 25% brighter at the same exposure, so it sits higher on the display curve. The second is a presentation matter for I6. I did not compensate with a larger power or a contrast multiplier. I5-C keeps more structure than 02's D5 did in scenario B.

(The D2 and D5 figures differ slightly from LIGHT-01/02's because the disk mask here is built from a different pair of renders.)

## 9. Spectral tables and HDR (sections 10, 13)

`tools/light03_spectral.py`:

| Check | Result |
| --- | --- |
| Hot stars (20,000–50,000 K) at g = 0.25–0.5 | p95 0.7%, maximum 3.1%; Δu'v' p95 0.001. The shortest wavelength needed in the film is 130 nm; the library starts at 90.5 nm |
| Library limits, 2,000–50,000 K | 2 stars above (up to 54,200 K), 1 × 10⁻⁵ of the light, using the 50,000 K spectrum's shape. None below after the floors |
| Extinction | Largest A_V 5.84 of the table's 8; none clipped |
| Packing, all 1.07 million stars | no class error; temperature within 0.08%; A_V within 0.004 mag |
| Normalisation | every column and composite is 1 at g = 1 to 2 × 10⁻⁹ |
| Explicit stars expressed in the mean map's basis | total light within 0.6% from g = 0.4 to 8.2 |
| Map positivity, g ≥ 1 | negative light below 2 × 10⁻⁵ |
| Map positivity, g = 0.5 / 0.36 | mean map: 7% / 11% of directions slightly negative, 0.2% / 0.05% of the light |

The negative directions in deep redshift are cool-star regions with almost no light left. They remain signed and cancel correctly in sums. A negative Y is an approximation error of the twelve-function basis, not a physical radiance. It is different from a negative RGB component with positive Y, which is a valid colour outside the sRGB gamut.

**What is exact.** At one fixed g, averaging the maps equals averaging the represented radiance. Approximate are: the twelve-function representation (p99 1.9%), the maps' 0.18° cells, and g's change across a pixel (at most 0.93%, film end). A strongly stretched star image does not add a g error, because g depends on the viewing direction, not on the source.

**Carried uncertainties:** solar metallicity for all stars; infrared extinction on dense sightlines (about 20% at g ≈ 8); the exact value of the temperature floors (§6).

**HDR**, 7680 × 3840, float32, I5-B:

| State | Largest component | Headroom |
| --- | --- | --- |
| 14 r_g / photon sphere / horizon | 541 / 1,800 / 3,966 | 121× / 36× / 16.5× |
| Late / interior / film end | 5,205 / 11,412 / 18,067 | 12.6× / 5.7× / 3.6× |

No clipped, non-finite or out-of-domain pixel, for I5-B at all six states and I5-C at the film's end. Maxima are bit-identical to LIGHT-01/02's, since stars set them. Half float at the film's end gives 18,064. Negative components are preserved. The display and bloom copy stays half float (I6). The physical-radiance diagnostic and the small disk-edge leak of about 5 × 10⁻⁸ scene units (LIGHT-01/02 §11) are kept for I6.

## 10. Motion (section 14)

Four matched clips, 0.5 s at 60 FPS, 960 × 540, full sample schedule; left LIGHT-01/02's D5, right I5-B (`motion/*.mp4`). Metrics as in LIGHT-01/02 §16.

| Clip | Second difference, p95: 02 → I5-B | Same, reference | Numerical error change, p95 | Chromaticity, p99 |
| --- | --- | --- | --- | --- |
| Close material | 0.068 → 0.050 | 0.058 → 0.045 | 1.2% → 1.0% | 0.0016 → 0.0012 |
| Photon sphere | 0.008 → 0.007 | 0.012 → 0.011 | 9.3% → 9.2% | 0.0004 → 0.0004 |
| Horizon | 0.001 → 0.001 | 0.001 → 0.001 | 2.1% → 2.1% | < 0.0001 |
| Film end | 0.005 → 0.004 | 0.007 → 0.007 | 7.6% → 7.6% | 0.0002 → 0.0002 |

All frames finite; no whole-frame step above 0.15%. The bounded material is slightly calmer, because its brightest knots no longer flare. Nothing got worse. The strong-field sky variation is unchanged and stays with I7 and I10.

## 11. Performance and memory (section 14)

RTX 3050 (`GL_RENDERER` checked), driver 576.28; 7680 × 3840, production schedule, warm frames, one process each; accepted configuration first and last (drift ≤ 0.4%).

| Configuration | 14 r_g (4 samples) | Photon sphere (16) | Film end (16) | GPU memory |
| --- | ---: | ---: | ---: | ---: |
| Accepted (sky02g, D0, half float) | 4.32 s | 25.97 s | 31.23 s | 1,356 MiB |
| LIGHT-01/02's D5 | 4.95 s | 27.13 s | 31.42 s | 2,022 MiB |
| **I5-B** | **4.88 s** | **26.96 s** | **31.25 s** | **2,024–2,032 MiB** |
| I5-B, quality lensing | 33.8 s | 260 s | not measured | 2,150–2,246 MiB |

- The consolidated material costs nothing over LIGHT-01/02's: no extra map, no extra time.
- The quality reference is 7–10 times slower. That cost is RING-01/03's integration, not the spectra.
- **One-time costs, then cached:** the radial profile 22 s per field and setting (recomputed to identical coefficients); the sky's spectral tables and maps about 10–15 minutes of CPU, timed only coarsely from the three variant builds in §7. Start-up with caches: 8.3 s.

## 12. Regression (section 17)

| Check | Result |
| --- | --- |
| LIGHT-01/01 freeze, eleven configurations | reproduced exactly |
| LIGHT-01/02 freeze, eight configurations | reproduced exactly |
| I5 freeze, two configurations | reproduced exactly |
| sky01, sky02, sky02g | reproduced exactly |
| CPU suite | 159 passed, 40 skipped (OpenGL) |
| Full suite with OpenGL | 199 passed |

`tests/test_light03.py` adds five tests: the flux bound, mixture brightness and colour, the presets, all frozen digests, and light conservation for D1, D3 and D5.

## 13. The final I5 configuration

`PRESETS["I5-B"]` (digest `af43d95d68a76cef`) and `PRESETS["I5-C"]` (`3b74e8510ab68209`). (Corrected in CINEMA-01/01: the digests first printed here, `70fb1af8cc32921e` and `39e678181e435887`, are those of the same presets at the freeze's 1024 × 512, one sample.) Frozen with asset hashes in `tools/data/light02_freeze/i5.json`.

```
python -m cosmic_engine.offline --preset I5-B --shot cut-14rg --out <folder>
```

| Part | I5-B |
| --- | --- |
| Scenario | Schwarzschild, 10⁹ M☉, L/L_Edd = 0.03, Page–Thorne, T_max 29,225 K, 6–18 r_g |
| Material | D2 surface, flux power 2, bound 10, fixed radial profile, limb law, per-part g |
| Filter | radiance, version 2 |
| Sky | `sky02ga` |
| Storage | float32 scene-linear, no frequency cap |
| Lensing | economical (`point-strip`, `line-emission-exact`). Quality reference: `--set lens_disk=line-emission-xgt-qq-exact` |

I5-C differs only in T_max (16,434 K). D0 (`D09-S1-R3`) stays the artistic historical reference. The interactive default is unchanged.

**Against the acceptance criteria.** Transport validated (01, 02). Scenario justified (02). D5's energy and temperature now documented and consistent (§§2, 3). Stellar defects bounded (§6). Filter colour adequate (§5). Configuration reproducible (§12). HDR safe for the tested workloads (§9). Physical and presented brightness kept apart (§14). Remaining work assigned (§§14–16). In my view I5 can close, if the reviewer accepts the bounded material and its softer look.

## 14. I6 handover: presentation

1. Correct bloom prefiltering before the half-resolution blur; remove the star-halo bars.
2. Flux and sub-pixel-phase stability of the bloom; float32 or suitably scaled bloom storage (maximum 18,067).
3. Explicit gamut mapping; negative linear components must reach it unclamped.
4. Scene-linear to display transform and highlight roll-off. I5-B's disk is about 25% brighter than 02's D5 at the same exposure.
5. A fixed white balance: accepted D65, partly neutralised (the reviewer's preferred starting point), and disk-neutral. A restrained warm grade, labelled artistic.
6. Exposure and the separate scaling of disk and sky (46 stops apart physically), disclosed as a scientific-visualisation choice. Any calibrated view must remove the disk-edge leak first.
7. Visibility of the dark rear hemisphere; spherical seams and poles; VR-appropriate post-processing; what video encoding does to the result.
8. Keep a raw physical-colour reference. Never present a golden grade as scenario B's own colour.

I6 is provisional until I8 settles geometry and composition.

## 15. Mandatory I8 items

**Outer disk.** The 6–18 r_g annulus has 28.6% of a full disk's light and 9.1% of its visible light. Extending to 60 r_g multiplies the disk's light by 8.1 (film start), 5.1 (30 r_g), 1.37 (14 r_g), 1.23 (photon sphere) and 1.27 (film end). Investigate: the compact disk against extended Page–Thorne emission; a continuous temperature profile and a physically motivated outer boundary; cheaper material at large radii and a smooth transition from D09; orbit reach and occultation; the whole journey, sky and galaxy visibility; colour, performance and VR composition. Do not omit it merely to preserve the first look. The fixed radial profile, the flux bound and the one-zone thickness must be re-derived for the new extent.

**Clocks.** Proper infall time (12.4 days from 60 r_g for B) against the film's uneven compression (84× to 5,840×); local orbital periods; the material clock, 5.1 times faster than Keplerian at the inner edge; whether the pattern should follow the gas, have its own pattern speed, or stay a disclosed approximation; and D5's knots changing faster than the gas could heat or cool (§2). The journey is not survivable and must not be described as such.

## 16. Preserved requirements

- **I7:** rear-sky and strong-field temporal discrepancies; full-film temporal convergence.
- **I10:** strong-field stellar convergence; 4,096 against deeper explicit-star counts; the forward-mapping proof of concept and robust image-branch enumeration; significant-source occultation; the crossing-5+ defect; higher-order integration and scheduling; final GPU optimisation. A small display difference does not close them.

## 17. Remaining limitations

- D5's amplitude and the bound's exact value are modelling choices, guided by a one-zone steady model. The knots' size and timing are not physical.
- The disk's luminosity still varies by about ±13% over the film.
- One limb law for all temperatures; no local colour correction by default.
- The filter's colour is that of a blackbody with the mixture's slope: an approximation, below 0.004 in u'v'.
- Third-order disk images stay 10–17% faint at economical sampling, as in D0.
- The radial profile is computed once per field and cached. The first start with a new field takes about 22 s longer.
- Not done: headset viewing, the full film, the interactive frame interval.

## 18. Restoring the accepted baseline

Do not select `I5-B`/`I5-C`, or leave `disk_radiance_version` at 1 and `disk_flux_limit` at 0: LIGHT-01/02 renders bit-identically. To remove the iteration, check out `b2763f7`.

## 19. Files

- **Engine, new:** `disk_material.py`, `shaders/disk_material.frag`. **Changed:** `offline.py`, `preview.py`, `preview_options.py`, `shaders/black_hole.frag`.
- **Tools:** `tools/light03_{control,d5,mixture,filter,stars,warm,spectral,final,bundle}.py`. **Data:** `tools/data/light02_freeze/`. **Tests:** `tests/test_light03.py`.
