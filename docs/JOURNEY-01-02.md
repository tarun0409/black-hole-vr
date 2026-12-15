# JOURNEY-01 / 02 — Extended material refinement, spectral completeness and journey composition

**Status:** delivered for independent review (2026-12-15). Branch `journey-01-iteration-02` from `381c03d`. JOURNEY-01/01 accepted; I8 open. The definitive disk, journey, duration and presentation are **not** selected; every new option is off by default.

## Summary

- **Beading: cause found and removed.** Filaments narrower than a domain texel were point-sampled when the outer textures are generated, so a thin line became a row of dots. An analytic prefilter that conserves each filament's brightness, with D1 at 4096², removes it.
- **Spectra to about 1,500 K.** Each outer domain has its own four response nodes: no extra memory, inner basis untouched. Worst luminance error 0.8% for D2 (2,500–20,000 K) and 2.3% for D3 (1,500–9,000 K), against 42% for the accepted nodes at 1,500–2,500 K.
- **Photometry corrected.** The visible-band power was 0 because of a unit error; it is 92.5% inside 200 r_g and 99.2% inside 400 r_g.
- **Extent: 200 r_g stays the working candidate**, now for reasons other than spectral or memory limits: with correct spectra, 400 r_g adds 7% of the visible light, mostly as a dark outer ring, and looks the same from 60 r_g inward.
- **Feature scale:** a hybrid between r/10 and the disk thickness H is the working choice; the full H law is under-resolved at this memory and shows its own artefact. The flux bound stays at X = 10.
- **Sky against disk:** a quarter of the sky gain plus an exposure authored along the path removes the dark-disk silhouette while the distant sky looks as bright as now. Cost: a darker rear hemisphere near the hole.
- **Clock:** the observer's proper time is Painlevé–Gullstrand time, so a Keplerian clock per proper time is an exact global time slice. From 300 r_g it gives visible rotation without artistic acceleration; with the legacy clock the irregular frame-to-frame change is 2.6 times larger at 100 r_g.
- **Retarded time matters for the inner disk** (pattern displaced by 0.5–0.7 of its own standard deviation on a test pattern) and hardly beyond 60 r_g. A horizon-regular float64 reference now exists; nothing was implemented in the renderer.
- **Journey (provisional):** start at 300 r_g, 7.5 minutes. The last 24 seconds are completely dark in a 100° forward view: an open composition problem.

Working development candidate, **not a preset and not selected** (`tools/journey02_layers.py`, `C200`):
`I7-DEV` + `disk_extent=200 disk_domain_sizes=4096,2048,2048 disk_domain_prefilter=0.7 disk_domain_basis=cool disk_domain_blend=0.25 disk_domain_scales=0.94,0.69,0.57`.

## 1. Freeze of JOURNEY-01/01 (section 3)

`tools/journey02_freeze.py`, `tools/data/journey02_freeze/journey01.json`: every preset and candidate configuration with digests, 69 source hashes, 431 artefact hashes, and re-rendered controls (18, 200 and 400 r_g at 60, 30 and 14 r_g) with material times and the hashes of the inner and outer fields and maps. Verified **exact** before and after the changes of this iteration.

## 2. Beading: root cause (section 7)

The beads are already in D1's own material texture, before ray tracing, blending, filtering or display (`tools/journey02_bead_probe.py`, `beads/base-pair.png`). Stage by stage:

| Stage | Finding |
| --- | --- |
| Filament records, spacing, interpolation, index | Not the cause. Filaments are continuous analytic curves evaluated per texel; records hold parameters, not points along a curve |
| **Rasterisation to the material texture** | **The cause.** The generator evaluates a Gaussian cross-section at the texel centre only. The fine level's width is 0.0015 r: 0.026 r_g at 17 r_g, half a D1 texel (0.055) |
| Thermal response, mip filtering, bilinear sampling | Turn the dots into beads; do not create them |
| Domain blending, ray footprint, display | Not involved |

Evidence: the same filaments (same seed) are isolated dots at 1024², beads at 2048² and continuous at 4096² (`beads/resolution-series.png`), with equal means. An isolated synthetic line gives a ridge bead contrast of 297% at a width of 0.15 texel, 49% at 0.5, 12.5% at 1.0 and 6% at 1.4 (`beads/synthetic.json`). The accepted inner field never falls below about 1 texel. Every outer domain was about 2.3 times too coarse at its inner end, so this was not specific to D1.

**Correction** (`disk_domain_prefilter`, outer domains only): the cross-section is convolved with a Gaussian of a fraction of a texel, analytically: width → √(w² + s²), amplitude × w/√(w² + s²). Integrated brightness is unchanged. It is enabled after calibration, so the material's gain is that of the unfiltered generator, and each domain's ring-mean normalisation is recomputed for the filtered field.

## 3. Material resolution (section 8)

Native 8K crops at the JOURNEY-01/01 positions (`crops/join-candidates.png`) and D1 patches against an 8192² reference (`material/resolution.json`):

| D1 | RMS error at 17 r_g (share of the structure's sd) | At 30 | At 50 | Beads at 8K | Peak VRAM at 8K |
| --- | --- | --- | --- | --- | --- |
| 2048², no prefilter (JOURNEY-01/01) | 24% | 12% | 5% | yes | 3,460 MiB |
| 2048², prefilter 1.0 (M1) | 35% | 23% | 9% | no, but soft | 3,460 |
| 4096², no prefilter | 11% | 3% | 1% | residual | – |
| **4096², prefilter 0.7 (M2, chosen)** | 14% | 6% | 2% | **no** | 3,652 |
| all domains 4096², prefilter 0.5 (M3) | – | – | – | no; same as M2 at the join | 3,878 |

Prefiltering at low resolution trades beads for blur; resolution is what recovers detail, and it is needed only where the observer gets close. Mean flux agrees to 0.3% at every resolution. Power above 6 cycles per r_g at 17 r_g is 64% of the reference for M2 against 15% for M1. D2 and D3 remain at 2048²; their inner ends are softer than the accepted standard.

## 4. Feature scale (section 9)

The figure "10 H rising to 33–43 H" compared a *parameter* (r/10) with H. Measured structure is much smaller (`tools/journey02_material.py`: lag at which the autocorrelation halves):

| Radius | H | A, r/10: radial / azimuthal | B, H-scaled (4096² everywhere) | C, hybrid |
| --- | --- | --- | --- | --- |
| 12 r_g (accepted inner disk) | 0.11 r_g | 0.53 H / 1.8 H | same | same |
| 40 | 0.33 | 0.51 / 1.6 | 0.50 / 1.3 | 0.50 / 1.7 |
| 100 | 0.46 | 0.69 / 2.3 | 0.48 / 1.4 | 0.62 / 2.2 |
| 190 | 0.60 | 0.95 / 3.3 | 0.55 / 1.7 | 0.89 / 2.4 |

So the accepted continuation is about 2 times, not 4 times, coarser relative to H at 190 r_g. Factors per domain on the r/10 law: B 0.88, 0.47, 0.32; C 0.94, 0.69, 0.57 (the square root of B). Angles, lifetimes and filling factor are unchanged.

- **A** is self-similar: the disk below the observer looks statistically the same at every distance, so it gives no cue of scale.
- **B** keeps structure at 0.5 H everywhere, but only at 4096² in every domain (3,828 MiB); at 2048² the fine level is not resolved beyond 60 r_g. It also shows kinked streaks across the flow at 30 r_g (`layers/scale-nadir.png`), whose cause was **not** investigated; the generator's displacement field is in absolute units and is one suspect.
- **C** is the working choice: finer outward, no such artefact seen, 3,730 MiB. At 2048² its structure at 190 r_g is limited partly by the texture, so it is closer to A there than its factor suggests.

Not asserted: that real structure must follow H. Feature lifetimes stay proportional to the local period in all three. The material remains phenomenological.

## 5. Radius-dependent flux bound (section 10)

Compared alone, on scale A (`material/A-X*.json`). Mean annular flux is preserved (0.993 in every case).

| 70 r_g | X = 10 | half-way law (10.5, 14.5, 18.7) | thickness limit (11, 21, 35) |
| --- | --- | --- | --- |
| Contrast (sd / mean) | 1.34 | 1.51 | 1.70 |
| Flux in features above 3 × the mean | 31% | 35% | 38% |
| 1st–99th percentile temperature | 4,640–16,470 K | 4,520–17,130 | 4,410–17,720 |
| Correlation after 4 material time units | 0.89 | 0.88 | 0.86 |

The larger bounds make the outer disk spottier than the inner one (contrast 1.77 at 190 r_g against 1.19 at 12 r_g) without a physical reason beyond being permitted. **X = 10 is kept.** The spectral nodes were validated for X up to 30.

## 6. Domain transitions (section 11)

Blending independent fields keeps the mean and the colour but loses variance: contrast fell to 0.93 in the D1/D2 overlap (48–54 r_g) and 0.80 in D2/D3 (144–162), against 1.2–1.3 on either side. A real, if subtle, low-contrast annulus. `disk_domain_blend=0.25` narrows each transition to a quarter of the overlap about its centre: 1.14 and 0.91. Contrast is not boosted artificially. With the cool basis each domain is reconstructed to radiance before blending, so colour blends physically. The remaining dip is at the centre of D2/D3 (about 4.5 r_g wide). The 16–18 r_g join with the inner disk is unchanged (contrast 0.90 at 17 r_g against 1.19 at 12 and 1.30 at 25). Material on each ring stays correlated between nearby times as on single domains.

## 7. Cooler spectral basis (section 6)

**What is actually observed** (`tools/journey02_tobs.py`, float64, ring-mean temperatures; solid angle of the disk / share of its photopic light below 3,500 K):

| Observer | 200 r_g | 400 r_g | 563 r_g |
| --- | --- | --- | --- |
| 1,000 r_g | 0 / 0 | 28% / 1.9% | 68% / 3.8% |
| 300 | 0 / 0 | 27% / 1.0% | 43% / 1.3% |
| 60 | 0 / 0 | 2.2% / 0.005% | 4.1% / 0.007% |
| 14 | 0.01% / 0 | 0.6% / < 0.001% | 1.0% / < 0.001% |
| photon sphere / horizon / 1 r_g | 0.8 / 1.0 / 0.8%; ≤ 0.0003% | 1.3 / 1.7 / 1.3% | 1.6 / 1.8 / 1.6% |

With a 2σ cool tail (0.15 dex per σ) 0.6–2.5% of the 200 r_g disk's area is below 2,500 K. Frequency ratios (1st–99th percentile) run from 0.41 to 5.8 at 1 r_g. The file also has image orders and the approaching and receding split.

**Basis** (`disk_domain_basis=cool`, `tools/journey02_nodes.py`): one set cannot cover 900–60,000 K better than 8–10%, so each domain gets its own: D1 the accepted 3,500 / 6,000 / 16,000 K; D2 2,200 / 3,500 / 14,000; D3 1,500 / 2,500 / 6,000 (plus the hot limit). The colour slope table continues from 1,200 to 450 K.

| Mixture luminance error (Δu′v′) | Accepted nodes | D2 | D3 |
| --- | --- | --- | --- |
| 1,500–2,500 K | 42% (0.027) | 10% (0.010) | 1.9% (0.003) |
| 2,500–3,500 K | 6.0% (0.007) | 0.7% (0.002) | 2.0% (0.002) |
| 3,500–20,000 K | 0.6% (0.003) | ≤ 0.8% (0.002) | ≤ 3.0% (0.002) |
| 20,000–60,000 K | 1.1% | 1.5% | 2.1% |

Reference: Planck evaluated from CODATA constants outside the project's code; mixtures of 0.05–0.25 dex with X = 10 and 30 and a two-temperature pair; half-float storage included. Figures for the adopted nodes: `spectral/adopted.json`. **Near black:** below 1,500 K relative errors grow, but the absolute error is below 3 × 10⁻⁶ of a 5,000 K surface for D3 (3 × 10⁻⁵ for D2), so it cannot be seen next to any disk light. Nothing is clamped to the old range. Below 600 K (10⁻¹⁵ of a 5,000 K surface) the disk is black but still opaque. Gamut mapping is the display's, unchanged. On a 60 r_g disk, where both bases are valid, the two renders agree to 0.2% in total light (GL test).

Not done: a per-pixel comparison of the rendered 400 r_g disk against an exact spectral render.

## 8. Photometry (section 5)

`tools/journey02_photometry.py`. `journey01_disk.py` applied the band limits in metres to a wavelength grid in nanometres. Corrected, for the untapered disk (both faces; shares of the disk to 4,000 r_g; L∞ of the analytic total):

| Outer radius | L∞ | Local bolometric | Visible-band power, 380–780 nm | Photopic flux | Lost to the 1.8 r_g taper (L∞ / visible) |
| --- | --- | --- | --- | --- | --- |
| 18 r_g | 28.5% | 31.7% | 11.3% (8.98 × 10³⁶ W) | 10.1% (1.42 × 10³⁹ lm) | 7.4% / 8.9% |
| 60 | 69.6% | 72.1% | 50.4% | 47.3% | 0.54% / 1.3% |
| 200 | 89.2% | 90.6% | 92.5% (7.34 × 10³⁷ W) | 92.1% (1.29 × 10⁴⁰ lm) | 0.05% / 0.09% |
| 400 | 94.3% | 95.3% | 99.2% | 99.4% | 0.01% / 0.01% |
| 563 | 95.8% | 96.7% | 99.9% | 99.9% | – |

Visible shares do not change if the reference disk ends at 10⁴ or 10⁵ r_g. The band integral agrees with an independent SI integral to 10⁻⁶. Received radiance depends on the observer and is in section 10.

## 9. Disk extent (section 4)

With the correct spectra (`present/combined-A400.png`):
- **Light:** 400 r_g adds 5% of L∞ and 7% of the visible light.
- **Appearance:** from 600–1,000 r_g it is a larger, mostly dark disk with the same bright centre; 45% of its area is darker than the Milky Way it hides even with a tenth of the sky gain. From 60 r_g inward the two cannot be told apart.
- **Opacity does matter:** from 300 r_g it hides 28% of the sky against 5.4%. A real thin disk out to the self-gravity radius (about 563 r_g, model-dependent) would hide that sky; ending at 200 r_g leaves it visible. This is the main physical cost of the smaller candidate.
- **Journey:** 400 r_g needs an establishing distance of 600–1,000 r_g, where the shadow is under 1°.
- **Cost:** the same three domains, so no more memory.

**200 r_g is kept as the working candidate** for readability, with that cost stated. An outer transition toward 563 r_g was not built: it would add 0.5% of the visible light. The edge at 200 r_g is a *computational end of an opaque disk with an artistic 1.8 r_g taper*, not a physical truncation.

## 10. Optics and weighting (section 12)

**Weighting.** JOURNEY-01/01's reach coverages were solid-angle fractions; its whole-scene luminances were **plain pixel means**. Both now (200 r_g disk against the compact control):

| Observer | Pixel mean | Solid-angle mean | Disk light alone |
| --- | --- | --- | --- |
| 300 r_g | 1.07 | 1.09 | 12.8 |
| 60 | 4.82 | **3.91** | 13.7 |
| 30 | 5.37 | **3.98** | 6.1 |
| 14 | 1.46 | 1.29 | 1.34 |
| photon sphere / horizon / 1 r_g | 0.93 / 0.89 / 0.87 | 0.93 / 0.89 / 0.88 | 1.23 / 1.25 / 1.26 |

"About five times brighter" is therefore about four times per solid angle. The renderer's solid-angle coverage (5.4% from 300 r_g, 41.4% from 60) agrees with float64 (5.39%, 41.5%).

**Crossings** (`tools/journey02_optics.py`; a separate float64 integrator; 38,400 directions per observer plus 4,000 near-grazing and 4,000 near-critical):

| Case | First crossing: P99 / worst | Second crossing: P99 / worst |
| --- | --- | --- |
| Observer at 300, 200 (the outer radius), 190 r_g | 4 × 10⁻⁶ / 8 × 10⁻⁶ | 5 × 10⁻⁴ / 8 × 10⁻⁴ |
| 60, 14 r_g, including grazing rays | 2 × 10⁻⁵ / 4 × 10⁻⁵ | 7 × 10⁻⁴ / 1 × 10⁻³ |
| Photon sphere, 1.98 r_g | 9 × 10⁻⁵ / 2 × 10⁻⁴ | 2 × 10⁻³ / 2 × 10⁻³ |
| 1 r_g | 3 × 10⁻⁴ / 4 × 10⁻⁴ | 6 × 10⁻³ / **1 × 10⁻²** |

No crossing was found by one side only. The shader's frequency ratio equals the invariant form √(1 − 3/ρ)/(E + ΩL·t̂·v̂) to rounding. Limits: two crossings per ray; beyond 60 r_g no ray of the grazing class meets the disk within 400 r_g, so that class is empty there. The absence of inner-image occultation holds for a thin flat disk seen from this path, not in general. Crossing 5 and above and narrow-image convergence remain I10 work.

## 11. Sky gain (section 13)

Presentation only, on stored scene-linear layers (`tools/journey02_layers.py`: disk and sky stored apart, linear to 10⁻⁹; `tools/journey02_present.py`). Physically the sky is some 10¹³–10¹⁴ times fainter than the disk, so any visible sky is a presentation choice.

| 200 r_g disk, gain × | Disk area darker than the Milky Way, from 300 r_g | Sky light / disk light at 300 r_g | At the horizon |
| --- | --- | --- | --- |
| 1 (accepted, 2.83) | 49% | 4.2 | 3.1 |
| 0.5 | 29% | 2.1 | 1.6 |
| **0.25** | **14%** | 1.1 | 0.8 |
| 0.1 | 5% | 0.4 | 0.3 |

At the accepted gain the sky, not the disk, supplies three quarters of the light at the horizon; that explains the darkening reported in JOURNEY-01/01. The gain applies to direct and lensed sky alike and does not depend on position or disk.

## 12. Exposure, white balance, colour (section 14)

One family at a time, R1 kept (`present/*.png`, `present.json`):
- **White balance** 40 → 20 → 0%: the displayed colour difference between the disk's hottest and coolest fifths at 300 r_g is 0.054, 0.057, 0.061 (scene: 0.067). Small gain; near the hole it *falls*. Keep 40%.
- **Highlight desaturation** 0.35 → 0: no change beyond 14 r_g. Keep.
- **Correction to JOURNEY-01/01:** the I6 look does not hide the temperature gradient; it shows about 80% of it. What hid it was low brightness at a distance.
- **Exposure:** a fixed change moves every act together: brighter clips the close disk, darker loses the distant one.
- **Combined candidate** (`present/combined-A200.png`): sky × 0.25 and `journey.authored_exposure`, +2 EV at 300 r_g and beyond, easing in ln r to the accepted −0.9 EV at 30 r_g. The distant sky is then displayed exactly as now and the disk 4 times brighter against it. It is a function of the observer's radius, not of the image: monotonic, at most 0.025 EV/s in any candidate pacing.
- **Cost:** stars visible in the rear hemisphere at 14 r_g fall from 20,700 to 8,700 (a count of local maxima 10 codes above their surroundings), and the rear view is nearly black during the approach. A gain of 0.5 is the milder alternative. Visibility in a headset is I11.

## 13. Clocks (section 15)

Along the film's observer, proper time equals Painlevé–Gullstrand time T, and a circular orbit has dφ/dT = r^(−3/2). "Keplerian per observer proper time" is therefore exactly *the disk on the T slice through the observer*, also inside the horizon. It is a global-time picture: emission delays are not included.

| Orbits during the fall | Days | 6 r_g | 18 | 60 | 200 |
| --- | --- | --- | --- | --- | --- |
| From 60 r_g | 12.5 | 2.4 | 0.46 | 0.07 | 0.01 |
| From 300 | 139.6 | 26.5 | 5.1 | 0.84 | 0.14 |
| From 400 | 215.0 | 40.8 | 7.9 | 1.3 | 0.21 |
| From 600 | 394.9 | 75.0 | 14.4 | 2.4 | 0.39 |

The outer disk is no longer static on a long journey. On screen (300 r_g, 7.5 min), the innermost disk turns once in 13 s at 100 r_g, 25 s at 60 and 147 s at 14; meso features live 0.35 of a local period, 4.4 s at 100 r_g. The legacy clock would give 2.4 s per turn and sub-second features. **No artistic acceleration is needed for the approach.** Near the hole the disk is nearly still; whether to accept that is a decision for the review.

## 14. Retarded emission time (section 16)

`tools/journey02_retarded.py`. Along a past-directed null ray in PG coordinates, dT/dλ = −(E² + v²L²/r²)/(E + v dr/dλ) with v = √(2/r): no division by 1 − 2/r. Checks: agreement with a separate Schwarzschild-time integration to 1.6 × 10⁻⁷ M on 28 rays; step halving to 10⁻⁶ M outside and 2.5 × 10⁻³ M at 1 r_g; every delay negative; later crossings earlier. Inside the horizon rays with E ≤ 0 do not come from this exterior and are excluded.

| Observer | Delay, direct light from 6–18 r_g (5–95%) | Second image | Keplerian phase error about the median, 95%: 6–18 / 18–60 / 60–200 r_g |
| --- | --- | --- | --- |
| 60 r_g | 60–91 M | – | 0.52 / 0.28 / 0.08 rad |
| 30 | 22–54 | – | 0.83 / 0.16 / 0.07 |
| 14 | 6–28 | 41–50 M | 0.55 / 0.14 / 0.06 |
| photon sphere | 3–14 | 17–25 | 0.29 / 0.11 / 0.05 |
| horizon | 3–13 | 15–22 | 0.22 / 0.10 / 0.05 |
| 1 r_g | 3–11 | 12–24 | 0.18 / 0.09 / 0.05 |

One source seen twice from 30 r_g: the second image shows it 9–31 M earlier, 0.03 to 0.27 of its orbit. A test pattern on the inner disk differs between the global slice and true emission times by 0.68, 0.48 and 0.53 of its standard deviation at 30, 14 and 3 r_g, mainly on the lensed far side (`retarded/rotating-pattern.png`).

**Significant** for the inner disk, scientifically and visibly in patterns that can be followed; minor beyond 60 r_g. At the legacy clock the phase error would be 5 times larger. Practical routes for I9:
- *Delay:* one extra state variable in the ray integration, or a table in launch angle and radius beside the existing orbit tables.
- *Cheap material correction:* rotate the lookup by Ω(r)ΔT. It moves features to where they were, but ignores births and deaths (lifetimes are only about a third of an orbit) and changes the footprint by r dΩ/dr ΔT.
- *Full history:* several time slices of the field (inner field and map about 210 MiB per slice) exceed the memory at 8K; evaluating the generator per sample is likely too slow. Neither was measured.

Not implemented; the decision stays with I9.

## 15. Establishing distance and pacing (sections 17–19)

Float64 image sizes, with lensing and aberration (`pacing/pacing.json`):

| Distance | Shadow | 200 r_g disk | 400 r_g disk |
| --- | --- | --- | --- |
| 1,000 r_g | 0.6° | 22° × 9°, 0.4% of the sky | 44° × 20° |
| 600 | 0.9° | 36° × 16°, 1.1% | 76° × 41° |
| 400 | 1.4° | 55° × 26°, 2.6% | 129° × 87° |
| **300** | 1.8° | **74° × 41°, 5.4%** | surrounds the observer |
| 200 | 2.7° | 125° × 86° | surrounds |
| 60 | 8.1° | surrounds, 41% | surrounds |

300 r_g is the closest start that still fits the whole 200 r_g disk in a headset-like view; 400 r_g leaves more sky and a smaller hole. Both remain open.

**Pacing** (`cosmic_engine/journey.py`): the geodesic and the local frame are unchanged; only playback time is mapped, by a monotone cubic in ln r through provisional waypoints. The clock rate changes by at most 7% per second and has no corner at the horizon.

| From 300 r_g | > 200 | 200–60 | 60–18 | 18–6 | 6–2 | < 2 r_g |
| --- | --- | --- | --- | --- | --- | --- |
| 5 min | 54 s | 74 | 62 | 41 | 38 | 31 |
| **7.5 min** | 81 | 111 | 93 | 62 | 57 | 47 |
| 10 min | 108 | 148 | 124 | 83 | 76 | 63 |

7.5 minutes is proposed: at 5 the ground below moves at up to 4–5°/s and the strong field gets 38 s; 10 minutes adds time mostly where the material changes slowly. Storyboard: `film/storyboard.png` (16 frames, engine output, forward and rear).

**Open composition problem:** the dark region fills a 100° forward view from 426 s to the end (its half-angle is 42° at the horizon, 53° at 1 r_g, 57° at the end); in an 88° view from about 408 s. The light is at the sides, so the final beats need a different gaze, less time, or both.

## 16. Temporal checks (section 22)

**Within a frame.** Frames of the journey with the sky removed, 4096 × 2048, the accepted 4 (16 inside 5 r_g) temporal samples against 32 (64), spatial samples unchanged (`film/sampling-material.json`), in 8-bit display codes:

| Observer | Keplerian: RMS / worst pixel | Legacy: RMS / worst |
| --- | --- | --- |
| 270 r_g | 0.011 / 0.9 | 0.011 / 0.9 |
| 100 | 0.031 / 1.0 | 0.033 / 1.0 |
| 30 | 0.027 / 1.1 | 0.036 / 1.1 |
| 14 | 0.029 / 1.0 | 0.042 / 1.1 |
| 3 | 0.014 / 5.1 | 0.016 / 5.1 |

The accepted temporal samples are sufficient for the disk at either clock. An earlier comparison (`film/sampling.json`) also raised the spatial samples to 8 × 8 and kept the sky. It differs by 1.5–5 codes RMS, equally for both clocks: that is spatial sampling, mostly of stars, and belongs to I10.

**Between frames.** Continuous 60 fps passages of 1–1.5 s (`film/*.mp4`). "Irregular" is the mean absolute second difference, which smooth motion keeps small; the mean level is the panorama's average code.

| Passage | Disk, clock | Mean change | Irregular | Irregular, P99.9 | Largest step of the mean level |
| --- | --- | --- | --- | --- | --- |
| 100 r_g | C200, Keplerian | 1.19 codes | 0.50 | 2.4 | 0.008 |
| 100 | C200, **legacy** | 2.93 | **1.33** | **13.3** | 0.014 |
| 60 | C200, Keplerian | 1.24 | 0.50 | 2.7 | 0.008 |
| 30 (join) | C200, Keplerian | 1.03 | 0.50 | 2.7 | 0.007 |
| 30 (join) | JOURNEY-01/01 disk, Keplerian | 0.93 | 0.47 | 2.2 | 0.005 |
| Photon sphere | C200 | 0.22 | 0.26 | 9.8 | 0.003 |
| Photon sphere | **compact control** | 0.21 | 0.25 | 11.5 | 0.003 |
| Horizon | C200 | 0.19 | 0.22 | 9.6 | 0.001 |
| Horizon | **compact control** | 0.19 | 0.21 | 9.0 | 0.001 |

- No pulse or jump of the mean level anywhere, including the authored exposure.
- The join changes slightly more than in JOURNEY-01/01 because its detail is now resolved; the rows of dots are gone.
- Near the hole the irregular part exceeds the motion itself. It is the thin light ring and lensed stars (`film/near-hole-change-map.png`, right, change × 20), it is the same with the compact disk, and these clips are only 2048 × 1024. The extended disk does not cause it.

Limits: short passages, 4096 × 2048 outside 5 r_g, no continuous run of the journey, no headset check, and only the disk's dense reference was made.

## 17. Performance and memory (section 21)

RTX 3050 4 GB (GL_RENDERER checked), native 7680 × 3840, I7-DEV integration, wall-clock per frame including display and readback (`film/perf-*.json`):

| Observer | Compact control | C200 | A400 |
| --- | --- | --- | --- |
| 60 r_g | 7.9 s | 9.1 s | 8.5 s |
| 30 | 7.6 | 8.9 | 8.3 |
| 14 | 8.2 | 9.9 | 9.3 |
| 5.5 | 11.9 | 14.0 | 13.6 |
| 3 | 37.7 | 46.0 | 44.4 |
| 2 | 39.9 | 48.2 | 46.8 |
| 1 | 43.7 | 51.8 | 50.3 |
| Peak VRAM (of 4,096 MiB) | 3,167 MiB | 3,763 | 3,652 |

The field and refinement costs grow near the hole because 16 material times per frame are generated for every domain: the near-zero increase reported in JOURNEY-01/01 does not hold in the strong field. The cool basis costs no measurable memory; D1 at 4096² about 190 MiB; scale C about 80 MiB (longer record and index tables). Peak commit 5.97 GiB against 5.15. C200 is 15–22% slower than the compact control and leaves about 330 MiB of VRAM: it fits, but another full-size 8K target would not.

One frame per state, so differences of a few per cent are not resolved. The C200 column is a repeat run alone; the first run overlapped a CPU test run and is kept as `perf-C200-contaminated.json` (1–3% faster, peak 3,730 MiB; the crops also peaked at 3,730).

## 18. Source retention (section 23)

`cosmic_engine/source_snapshot.py`, used by every `production.run`: one ZIP (about 3 MB) with every tracked file as it is on disk, untracked source files, the binary diff against the commit, dependency versions, the configuration, and the hashes of regenerated caches. It is verified when written and listed in `provenance.json`; a run resumed with other sources keeps both. Tested: rebuilding from the ZIP alone and from commit plus diff both give every file exactly, and both trees import and reproduce the I7-DEV digest; a damaged file is detected. Limits: caches and the Python wheels themselves are not stored (versions are), and no production frame was re-rendered from a rebuilt tree.

## 19. Regression (section 25)

Run on the final sources, one after another, with nothing else on the GPU (`regression/`):

| Check | Result |
| --- | --- |
| CPU suite | **209 passed**, 65 skipped (GL) |
| Conventional full GL suite (one process) | **274 passed** (262 + the 12 JOURNEY-01/02 tests) |
| Process-isolated GL suite | **274 passed** in 36 files, every exit 0, no native crashes |
| JOURNEY-01/01 freeze: presets, candidates, 18 / 200 / 400 r_g renders, inner and domain material hashes | **exact** |
| I7 freeze (I7-DEV `b07f80e5d2531d55`, I6-REF `f1c79254b16d4052`, matched renders) | **exact** |
| TEMPORAL-01/03, 01/02 and 01/01 freezes | **exact** |

The suites include geodesic reach, the spectral reference, thermal and sky continuity, texture units, GL lifetime, production recovery and the preserved failing cases. The earlier 255-test run was of an older collection and is not counted.

## 20. Limitations and next steps

**Unresolved:** D2 and D3 are softer than the accepted standard at their inner ends; a residual contrast dip at 150 r_g; the streaks of scale B unexplained; the generator's displacement field is not self-similar; the sky a 200 r_g disk should hide; a dark rear hemisphere and a dark ending; retarded time; second crossings 1% off deep inside. No headset check; no full film or production render; nothing uploaded.

**Proposed for JOURNEY-01/03** (for the review to decide): confirm or change the working candidate (C200, sky × 0.25 with the authored exposure, Keplerian clock, 300 r_g, 7.5 min); compose the ending and the rear hemisphere; then temporal revalidation of the chosen journey. I9, I10 and I11 responsibilities are unchanged from the brief.

## 21. Restoring the baseline

All new options default to off; presets, digests and both freezes are exact. `git checkout 381c03d -- cosmic_engine` restores the JOURNEY-01/01 code.
