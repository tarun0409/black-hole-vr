# JOURNEY-01 / 03 — Immersive journey composition, full-sphere presentation and interior experience

**Status:** delivered for independent review (2026-12-16). Branch `journey-01-iteration-03` from `e6878fd`. JOURNEY-01/02 accepted; I8 open. The definitive I8 configuration is **not** selected; every new option is off by default.

## Summary

- **The ending is not dark; the view straight ahead is.** At 0.75 r_g, 23% of the sphere is dark, all of it within 57.5° of the infall direction, and 73% is open sky. A viewer who looks 45° to either side has light over about 40% of a 90° view. Recommended: a stable orientation, freely explored, with a shorter interior (your A + C). No forced turn.
- **Sky gain × 0.5 with an exposure authored along the path** (candidate B) replaces × 0.25. At 14 r_g the rear view keeps 6,700 detectable stars, against 2,300 at × 0.25 and 9,200 at the accepted gain, while the disk stays readable from a distance.
- **Revised 7.5-minute pacing (B):** 103 s between 6 and 2 r_g instead of 57, 34 s inside the horizon instead of 47, and 16 s of completely dark 100° forward view instead of 24.
- **Outer disk:** opaque cover to 563 r_g now costs no extra memory or time, but from 300 r_g it replaces 29% of the sky's light with a mostly black surface. 200 r_g stays the working extent, as a stated truncation.
- **New defect found:** faint rows of dots remain in the two outer material domains at 8K. It is not last iteration's filament defect but the magnified 2048² textures. The outermost domain at 4096² halves them for 38 MiB and about 7% more time near the hole. **This is the one open technical choice.**
- **Thermal range:** near the end about 80% of the disk's light is observed above 60,000 K, the limit of last iteration's check. The accepted reconstruction is within 1.4% up to 400,000 K.
- **Source snapshot:** frames re-rendered from a rebuilt tree match the originals bit for bit on this machine.
- **Temporal checks pass** at every tested radius. Cost: about 148 h of rendering, 210 h in all, for 7.5 minutes (provisional).

**Preferred development configuration (not a preset, not selected):** `WORKING` in `tools/journey03_layers.py` =
`I7-DEV` + C200 (`disk_extent=200 disk_domain_sizes=4096,2048,2048 disk_domain_prefilter=0.7 disk_domain_basis=cool disk_domain_blend=0.25 disk_domain_scales=0.94,0.69,0.57`) + Keplerian clock + `journey=B-7.5min video_minutes=7.5 fall_start=300 sky_gain_scale=0.5 exposure_curve=B`.

## 1. Freeze of JOURNEY-01/02 (section 4)

`tools/journey03_freeze.py`, `tools/data/journey03_freeze/journey02.json`, recorded from clean code before any edit: 74 source and 425 artefact hashes, controls `r200-01`, `A400` and `C200`, and the journey timeline. Re-verified on the final sources (section 18).

## 2. Disk extent: a final opacity test (section 5)

Three larger disks, none with an additional material domain: C400; **O563**, textured to 400 r_g and then fading to each ring's mean emission, opaque to 563; and **S563**, the same fade from 200 r_g. The taper at 463–563 r_g is a stated assumption: 563 r_g is the model-dependent self-gravity radius, not an observed edge. All use presentation B (`outer/`).

| From | Disk | Share of the sphere covered | Disk light | Sky light left | Disk area darker than the Milky Way | Sphere changed by > 10 codes |
| --- | --- | --- | --- | --- | --- | --- |
| 600 r_g | C200 / C400 / O563 | 1.1 / 5.6 / 14.7% | 1 / 1.20 / 1.24 | 1 / 0.93 / 0.87 | 25 / 81 / 93% | – / 1.5 / 2.5% |
| 400 | C200 / C400 / O563 | 2.6 / 17.1 / 30.2 | 1 / 1.29 / 1.32 | 1 / 0.84 / 0.76 | 27 / 83 / 90 | – / 3.1 / 4.6 |
| 300 | C200 / C400 / O563 | 5.4 / 28.3 / 36.5 | 1 / 1.29 / 1.30 | 1 / 0.78 / 0.71 | 28 / 78 / 83 | – / 5.0 / 6.2 |
| 150 | C200 / C400 / O563 | 27.6 / 40.5 / 43.0 | 1 / 1.03 / 1.03 | 1 / 0.81 / 0.77 | 33 / 52 / 55 | – / 3.2 / 3.9 |
| 60 | C200 / C400 / O563 | 41.4 / 44.7 / 45.6 | 1 / 1.00 / 1.00 | 1 / 0.90 / 0.88 | 15 / 21 / 23 | – / 1.0 / 1.2 |
| 14 | C200 / C400 / O563 | 43.7 / 44.5 / 44.7 | 1 / 1.00 / 1.00 | 1 / 0.96 / 0.95 | 4 / 6 / 6 | – / 0.3 / 0.3 |

S563 gives the same totals as O563 within 0.5%, but shows a visible change from textured to smooth at 200 r_g (`outer/panoramas`).

- **Cost of O563:** none measured. 8K frames take 8.2–54.5 s (C200 8.2–53.9) at 3,731 MiB, because the three existing domains already span 490 r_g.
- **Decision: keep 200 r_g.** The larger disk is physically more complete, but from 300 r_g it is a black surface around the viewer that hides the system's outline and the lower sky.
- **Stated consequence:** the 200 r_g edge is a deliberate truncation. A thin disk reaching 400–563 r_g would hide another 23–31% of the sphere at the start, 13–15% at 150 r_g and 1% at 14. C200 does not represent the whole physically expected disk. O563 stays available for I9.

## 3. Material consolidation (section 6)

**Conservation.** The M2 prefilter conserves a filament's integrated amplitude *before* thermal conversion. The radiance that follows is non-linear in temperature and is normalised afterwards by each ring's mean, recomputed for the filtered field. These are two separate statements; neither implies the other.

**D2/D3 transition.** Contrast on rings as actually seen (`join/`): no dip at 156 r_g from 300 r_g, about 3–5% from 150 r_g. The D1/D2 transition (52 r_g) is about 9% lower than its neighbours from 60 r_g (0.63 against 0.70). Nothing stands out in the continuous passage at 190 r_g, with the transition in view (`film/clip-transition-150`). Contrast was not boosted.

**New: residual dots in D2 and D3.** JOURNEY-01/02 checked the bead correction only in D1. Native 8K crops show rows of dots on steep diagonals in D3 from 190 r_g and, rarely, in D2 from 60 r_g (`beads/comparison.png`, the 190 r_g row displayed at twice the brightness):

| Variant | Fine contrast (under 9 px) from 190 / 60 r_g | What is seen | Peak VRAM | 8K frame at 60 / 3 / 0.76 r_g |
| --- | --- | --- | --- | --- |
| Working: 4096, 2048, 2048, prefilter 0.7 | 0.268 / 0.085 | dots about 6 px apart | 3,730 MiB | 8.8 / 46.4 / 53.9 s |
| Prefilter 1.0 | 0.264 / 0.083 | unchanged | 3,765 | – |
| **D3 at 4096²** | 0.316 / 0.085 | half the size; threads nearly continuous | 3,768 | 10.0 / 50.0 / 57.1 |
| D2 and D3 at 4096² | 0.331 / 0.100 | D2 also finer | 3,831 | 10.7 / 54.3 / 60.6 |

A wider filter does not help, so sub-texel filaments are not the cause. The spacing follows the texture: a D3 texel is about 0.48 r_g, 5–6 px of an 8K panorama here. This points to bilinear magnification of a grid that is too coarse. Fine contrast *rises* with resolution because real detail appears, so it is not a defect score; the judgement is visual. The affected area is dim (mean code 16), and visibility in a headset is unknown. **Proposed:** D3 at 4096². It was not adopted because every check below was made on C200. An untested alternative is smoother (bicubic) sampling of the domains.

**Not investigated:** the kinked streaks of scale B (its failing case stays in the JOURNEY-01/02 artefacts) and the absolute displacement scale. No sign of either was seen with the hybrid scale in the views examined.

## 4. Observed temperatures against the validated range (section 7)

`tools/journey03_thermal.py`: the working disk with a 0.15 dex material scatter (±3σ).

| Observer | Observed T, 1 / 50 / 99% | Below the domain's range: area / light | Above 60,000 K: area / light |
| --- | --- | --- | --- |
| 300 r_g | 5,000 / 6,400 / 17,600 K | 0.03% / 0 | 0 / 0.04% |
| 60 | 4,700 / 10,500 / 29,100 | 0.05% / 0 | 0.1 / 1.0% |
| 14 | 5,300 / 22,300 / 50,300 | 0.05% / 0 | 2.6 / 10.7% |
| 3 | 3,700 / 17,600 / 68,000 | 0.9% / 0 | 7.2 / 31% |
| 2 | 3,600 / 17,600 / 89,800 | 0.9% / 0 | 12.7 / 48% |
| 0.75 | 3,500 / 18,700 / 179,800 | 1.0% / 0 | 27 / 80% |

(Light shares shown as 0 are below 0.0005%.)

- **Cold side:** no significant new population.
- **Hot side:** significant, and not stated before. JOURNEY-01/02 checked its domain bases to 60,000 K; LIGHT-01/03 had checked the inner nodes to 150,000 K. The same independent Planck evaluation, continued to 400,000 K, gives worst luminance errors of 1.1% (D1 and the inner disk), 1.4% (D2) and 0.8% (D3), and colour errors up to Δu′v′ 0.0002. No change is needed.
- **Four separate things.** *Relative spectral error* is the figure above. *Absolute radiance error* scales with the light, so 1% here is far more light than 10% at 2,000 K. *Display significance:* much of this light is at the top of the tone curve or clipped (section 5), which hides the error in this presentation only. *Headset visibility* is unmeasured (I11). A lower exposure would reveal more of it.
- A per-pixel exact-spectrum comparison stays with I9.

## 5. Presentation of the whole sphere (sections 8–12)

Presentation only, on stored scene-linear layers; the I6 R1 architecture, 40% adaptation, desaturation and glare are unchanged (`present/`).

| Candidate | Sky gain | Exposure |
| --- | --- | --- |
| A, accepted | × 1 | −0.9 EV |
| **B, preferred** | × 0.5 | +0.1 EV at 300 r_g → −0.4 from 30 to 6 → −0.9 at 1 r_g |
| C, JOURNEY-01/02 | × 0.25 | +1.1 → −0.9 EV |
| D = B + shadow curve | × 0.5 | as B; exponent 0.75 below 2% of display white, zero stays zero |
| E, physical hierarchy | 10⁻¹³ | −0.9 EV: in practice no sky at all |

**Rear view: stars more than 10 codes above their surroundings**

| | 300 r_g | 60 | 30 | 14 | Photon sphere | Horizon | End |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A | 22,300 | 16,600 | 13,200 | 9,200 | 2,130 | 1,460 | 530 |
| **B** | 22,300 | 13,600 | 9,900 | 6,700 | 1,330 | 820 | 280 |
| C | 22,300 | 6,400 | 3,500 | 2,300 | 510 | 380 | 150 |
| D | 24,300 | 16,900 | 13,300 | 9,800 | 2,310 | 1,470 | 490 |

**Disk and highlights**

| | Disk area darker than the Milky Way it hides: 300 / 60 / 14 r_g | Mean code of the sphere: 300 / 14 / horizon / end | Disk clipped: 14 / horizon / 1 r_g / end |
| --- | --- | --- | --- |
| A | 47 / 23 / 6% | 7.8 / 48 / 26 / 21 | 0.0 / 0.1 / 3.6 / 8.8% |
| **B** | 28 / 14 / 4 | 8.4 / 55 / 22 / 17 | 0.6 / 0.3 / 3.2 / 7.0 |
| C | 14 / 8 / 2 | 9.2 / 46 / 17 / 14 | 0.0 / 0.1 / 3.1 / 6.2 |

- **Why B.** C gains a clearer distant disk by giving up 60–75% of the rear stars between 60 and 14 r_g. B keeps about three quarters of A's at 14–30 r_g and removes 40% of the dark-silhouette area.
- **The rear sky is dark near the hole for physical reasons.** Light from behind is redshifted and aberration gathers the sky forward: even at A's gain the rear view averages 1.5 codes at the photon sphere and 0.6 at the horizon. Brightening it enough would clip the light in front.
- **D** recovers A's star counts with B's disk, but it is a non-physical curve that raises faint light, and its value depends on the headset's blacks. Kept as an option for I11.
- **Shadow.** Nothing is added to light-free directions. The codes found there (up to 19 at the end in B, next to the ring) are the accepted compact glare; E, without sky, still has up to 7.
- **Threshold sensitivity.** `compare.json` holds counts at 5, 10 and 20 codes and near-black shares at 5, 10 and 16 for all six views. These are display diagnostics, not headset visibility.

**Exposure along schedule B:** monotonic from +0.1 to −0.9 EV; fastest 0.0091 EV/s, at most 0.0010 EV/s² and 0.00015 EV per frame. It is a smoothstep in ln r per leg, a function of the observer's radius only, so it cannot react to the image. The horizon lies inside the last leg and is not a node (rate there 0.0069 EV/s). The last leg exists because holding −0.4 EV would clip 9% of the disk at 1 r_g and 15% at the end. Scene-linear radiance is untouched.

## 6. Clock and emission time (sections 13–14)

The Keplerian clock is adopted as the reference (dφ/dT = r^(−3/2); 139.6 days and 26.5 turns at 6 r_g from start to end), with no artistic acceleration; lifetimes stay in local periods and the 5.14 × clock is a historical control. In schedule B the innermost disk turns once in 4 s of screen time from 200 r_g, 20 s from 60, 213 s from 14 and 850 s from 6: the disk is nearly frozen during the strong-field passage.

**Handover to I9.** Four different things, which must not be confused:

| | What it gives | What it misses |
| --- | --- | --- |
| A. Global PG slice (now) | Correct orbits on one global time | All emission delays; phase errors of 0.2–0.8 rad at 6–18 r_g |
| B. Retarded angular lookup, Ω(r)ΔT | Where features were | Births, deaths, non-linear filtering, changed footprints. *Not* retarded material |
| C. Retarded material evaluation | Features as they existed at emission | Cost: the field evaluated at each sample's own time |
| D. Cached material history | C, interpolated between slices | Memory: about 210 MiB per slice of the inner field and map at today's sizes |

Preserved in `tools/journey02_retarded.py` and its artefacts: the independent PG delay reference, the Schwarzschild-time comparison, step halving, direct and second-image delays, same-source cases, horizon and interior cases, and rotating patterns. Compact procedural evaluation and compressed histories remain to be tried.

## 7. Starting distance (section 15)

Under presentation B (`start/establishing-300-400`):

| Start | Shadow | 200 r_g disk | Share of the sphere | Physical time to reach 200 r_g |
| --- | --- | --- | --- | --- |
| **300 r_g** | 1.82°, 39 px at 8K | 74° × 41° | 5.4% | 64 days |
| 400 | 1.38°, 30 px | 55° × 26° | 2.6% | 139 days |

From both, the whole system, the shadow and the surrounding sky can be read at once. 400 r_g leaves more space around the object, but it shows a smaller shadow and adds distance in which little changes. 300 r_g fills much of a forward view without surrounding the viewer and leaves 95% of the sphere open for a first look around. **300 r_g is kept.** A more distant start would be justified only with a larger disk.

## 8. Pacing (sections 16–17)

Only playback time is mapped; path, tetrad and physical state at each radius are identical in every schedule (`cosmic_engine/journey.py`, `pacing/`). The previews therefore share one set of 1,350 full-sphere frames.

| | A, 7.5 min | **B, 7.5 min** | C, 6 min | D, 9 min |
| --- | --- | --- | --- | --- |
| Beyond 200 r_g | 81 s | 55 | 41 | 69 |
| 200–60 | 111 | 84 | 62 | 105 |
| 60–18 | 93 | 82 | 62 | 96 |
| 18–6 | 62 | **93** | 75 | 112 |
| 6–2 | 57 | **103** | 87 | 123 |
| Inside 2 r_g | 47 | **34** | 32 | 35 |
| Horizon at | 6:43 | 6:56 | 5:28 | 8:25 |
| Forward view entirely dark, 100° / 88° | 24 / 41 s | **16 / 28** | 15 / 28 | 16 / 29 |
| Largest change of the clock rate | 4.4%/s | 6.6 | 6.4 | 7.1 |
| Image change, quietest / busiest 10 s | 0.015 / 2.8 codes/s | 0.031 / 2.0 | 0.043 / 2.7 | 0.024 / 1.7 |

"Image change" is the change of brightness on a coarse grid over the whole sphere, so stars and material flicker average out: a measure of composition, not of interest.

- **B is the working choice.** It cuts the part of the approach that changes least and spreads change more evenly. The passage from 18 r_g to the end lasts 3 min 50 s rather than 2 min 46 s.
- **C** has the same shape and is the stronger option if the film must be shorter; its middle is busier.
- **D** adds no new phenomenon, only longer looks; it is not recommended without a headset reason.
- All schedules are smooth and monotonic, with nothing special at the horizon. Storyboards: 16 frames each for A to D; eight-times-faster previews for A, B and C.

## 9. Strong-field experience (section 18)

Measured features along schedule B, from a float64 survey of 28 radii (`survey/`) and the ray-traced frames:

| Interval | r_g | What the viewer really sees | Possible narration later |
| --- | --- | --- | --- |
| 0:00–1:00 | 300–188 | The whole system; light from the far side of the disk arches over the shadow | Yes: scale, the shadow |
| 1:00–3:00 | 188–33 | The disk becomes a landscape: from 5% to over 40% of the sphere | – |
| 3:00–4:00 | 33–14 | Lensing visibly lifts the far side; disk light ranges from 0.75 to 1.8 times its emitted frequency | Yes: bent light |
| 4:00–5:14 | 14–6 | The far side arches overhead as the observer falls past the disk's inner radius; the second image of the disk grows from 0.5 to 0.8% of the sphere | Yes: one disk seen twice |
| 5:14–6:24 | 6–3 | The disk shrinks from 36 to 16% of the sphere and the sky grows from 60 to 75%, crowded forward by aberration | Yes: look around |
| ≈ 6:24 | 3 | The radius of the photon sphere. Nothing is drawn there and nothing sudden happens; the dark half-angle is 35° | Yes, with care |
| 6:56 | 2 | The horizon. No surface, flash or jump; the dark half-angle is 42° | Yes: there is no visible surface |
| 6:56–7:30 | 2–0.75 | A thin, bright, strongly blueshifted ring widens around a dark cone that reaches 115° across; the rear universe fades | Silence |

Four things that must not be confused: the **photon sphere** is a place (r = 3 r_g); the **critical curve** is a set of directions separating captured from escaping rays, different for each observer; the **shadow** is the dark region inside it, whose outline also depends on the light sources; the narrow bright curves next to it are **higher-order images** of the disk and sky. None of the bright curves is the photon sphere.

## 10. The interior, whole sphere (section 19)

| Observer | Dark half-angle | Dark / disk / open sky | Second image | Frequency ratio, disk (1–99%) | Sky |
| --- | --- | --- | --- | --- | --- |
| 2.5 r_g | 38.3° | 10.8 / 12.6 / 76.6% | 0.80% | 0.50–3.0 | 0.53–3.2 |
| 2 (horizon) | 42.1° | 12.8 / 9.9 / 77.3 | 0.69 | 0.48–3.6 | 0.50–3.6 |
| 1.5 | 46.9° | 15.8 / 7.3 / 76.8 | 0.65 | 0.44–4.3 | 0.47–4.3 |
| 1 | 53.3° | 20.0 / 4.9 / 75.1 | 0.45 | 0.41–5.9 | 0.42–5.6 |
| 0.75 (end) | 57.5° | 23.1 / 3.6 / 73.3 | 0.39 | 0.39–7.2 | 0.38–6.6 |

Beyond 60° from the infall direction every direction carries light, at every interior radius. Display brightness is concentrated in a narrow band next to the dark cone; the rear averages below 1 code. The most informative direction therefore moves from straight ahead to roughly 45–90° off-axis, in any direction. Panoramas and matched views: `present/`, `endings/views-by-direction`, `film/clip-ending`.

Share of a 90° view above 5 codes, by the direction the viewer faces (horizontal; mean of both sides):

| | 0° | 30° | 45° | 60° | 75° | 90° | 120° | 180° |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Horizon | 38% | 50 | 55 | 54 | 56 | 53 | 26 | 3 |
| 1.5 r_g | 16 | 44 | 49 | 48 | 49 | 51 | 23 | 1 |
| 1 r_g | 1 | 36 | 43 | 40 | 40 | 44 | 21 | 0 |
| End | 0 | 31 | 40 | 36 | 35 | 38 | 21 | 0 |

## 11. Ending compositions (sections 20–22)

| Option | Inside the horizon | 100° forward view dark | Note |
| --- | --- | --- | --- |
| Present (schedule A) | 47 s | 24 s | |
| **A + C: stable orientation, schedule B** | 34 s | 16 s | **Recommended** |
| A + C, ending at 1 r_g | 25 s | 7 s | |
| A + C, ending at 1.25 r_g | 18 s | 0 s | never dark in a 100° view; gives up the widest ring |
| B: the panorama turns 75° in 20 s | 34 s | – | peak 7.0°/s, 1.1°/s² |
| B: 75° over the whole interior (34 s) | 34 s | – | peak 4.1°/s, 0.37°/s² |

- **Turning is not recommended.** A turn of the whole world that the viewer did not make is a recognised cause of discomfort, and it is unnecessary: a 45° glance already reveals the ring. A turn also guarantees nothing, because the viewer may be looking elsewhere. The angular figures assume an ease with zero velocity and acceleration at both ends. No turned clip was rendered: the panoramas are the same and only the recentring differs.
- **The endpoint stays at 0.75 r_g**, with 1.25 r_g as the alternative if a headset test finds the forward darkness too long.
- **No singularity is shown.** The film distinguishes: crossing the horizon (seen, uneventful); the interior fall (modelled by classical general relativity); the singularity (not reached, not depicted); the limits of the model (a non-rotating hole, a thin disk that neither heats nor scatters light near the observer, no quantum effects); and the observer's survival (not claimed: an idealised point observer in a modelled optical environment).

**Optional attention guidance, for review only (nothing was added):**

| Time (schedule B) | Cue | Purpose |
| --- | --- | --- |
| 0:20 | none, or one sentence | Invite a first look all round |
| 2:45 | sound from below and behind | The disk now surrounds the viewer |
| 4:25 | one sentence, then 30 s of silence | The disk seen twice; the arch overhead |
| 5:25 | soft cue behind | Look back: the universe is dimming there and crowding forward |
| 6:50 | one sentence | The horizon has no visible surface |
| 7:00 | cue rising at both sides, then silence | Move the gaze to the ring before the forward view darkens (≈ 7:14) |

Any sound is cinematic; none travels through this space.

## 12. Continuous motion (section 23)

Eight passages at 60 fps with exact timestamps and states (`film/clip-*.mp4`, `.json`): forward, four sides, rear and the whole sphere from the same panoramas; 120 frames each (photon sphere and ending 90). 4096 × 2048 outside 5 r_g, 2048 × 1024 inside. Native 8K crops at nine positions: `film/native/`.

| Passage | Radius | Largest step of the mean level (codes) | Change across the wrap seam / between neighbouring columns |
| --- | --- | --- | --- |
| Establishing | 292 r_g | 0.0003 | 2.20 / 2.27 |
| Distant approach | 170 | 0.005 | 2.01 / 2.08 |
| Outer transition | 190 | 0.003 | 2.07 / 2.12 |
| Landscape | 80 | 0.017 | 1.47 / 1.50 |
| Close disk | 12 | 0.013 | 0.72 / 0.77 |
| Photon sphere | 3.1 | 0.002 | 0.33 / 0.37 |
| Horizon | 2.02 | 0.002 | 0.21 / 0.23 |
| Ending | 0.80 | 0.003 | 0.06 / 0.07 |

No jump, pulse or seam in any passage.

## 13. Temporal checks (sections 24–25)

The shutter (180°) and the spatial estimator are fixed. The accepted 4 / 8 / 16 samples are compared with 32 / 64 over three consecutive frames at 2048 × 1024, in 8-bit codes on the whole sphere. Only the *residual against the dense reference* is judged; raw frame differences contain real motion.

| Observer | Residual RMS, full image | Worst pixel | First / second difference of the residual | Real frame-to-frame change |
| --- | --- | --- | --- | --- |
| 285 r_g | 0.014 | 0.9 | 0.019 / 0.034 | 0.14 |
| 150 | 0.027 | 1.0 | 0.038 / 0.066 | 1.08 |
| 60 | 0.032 | 0.9 | 0.045 / 0.079 | 1.04 |
| 12 | 0.028 | 0.9 | 0.040 / 0.070 | 0.59 |
| 4 | 0.015 | 2.1 | 0.020 / 0.035 | 0.33 |
| 3 | 0.014 | 1.2 | 0.019 / 0.034 | 0.33 |
| 2 | 0.015 | 1.8 | 0.021 / 0.037 | 0.47 |
| 1 | 0.018 | 3.0 | 0.026 / 0.046 | 0.75 |

With the sky removed the worst single pixel is 10 codes (at 1 r_g), RMS 0.034. **Boundary refinement:** 32 samples against a wider, denser reference (k = 4, 64) leave at most 0.011 codes RMS and 3 codes at one pixel; 64 samples leave 0.002 and 0.9. k = 2 with 32 samples is sufficient. The boundary pass reuses the material times of the base samples in all variants, so this comparison does not test that reuse separately.

**Scope.** Temporal integration is adequate at these states and this size. This is not a claim of full 8K convergence. The strong-field star and narrow-ring *spatial* defects remain, unhidden, for I10; near the hole the forward face still has isolated pixels with irregular changes of 7–11 codes (99.9th percentile), as in JOURNEY-01/02.

## 14. Performance and memory (section 26)

RTX 3050 4 GB (GL_RENDERER checked), native 7680 × 3840, offline wall-clock per frame including display and readback; one frame per state.

| Observer | C200 | O563 | C200 with D3 at 4096² |
| --- | --- | --- | --- |
| 300 r_g (first frame, warm-up included) | 10.0 s | 9.1 | 12.0 |
| 200 | 9.3 | 8.7 | 10.5 |
| 120 | 8.2 | 8.2 | 9.6 |
| 60 | 8.8 | 8.9 | 10.0 |
| 30 | 9.0 | 9.1 | 10.1 |
| 14 | 9.9 | 10.3 | 11.0 |
| 8 | 12.6 | 13.0 | 13.7 |
| 5.2 | 14.6 | 14.8 | 15.6 |
| 4.5 | 42.1 | 42.7 | 46.3 |
| 3 | 46.4 | 46.5 | 50.0 |
| 2 | 48.8 | 48.9 | 52.4 |
| 1 | 52.4 | 52.7 | 56.4 |
| 0.76 | 53.9 | 54.5 | 57.1 |
| Peak VRAM (of 4,096 MiB) | 3,738 MiB | 3,731 | 3,768 |

Distant frames are no cheaper than those at 30 r_g. Peak commit for C200 is 5.87 GiB. Banded rendering, resource lifetime and Windows watchdog settings are unchanged.

## 15. Production cost (section 27)

Measured frame times interpolated over every frame of each schedule; lossless size measured on six native frames (21–29 MB). Stages after rendering use TEMPORAL-01/03's per-frame costs.

| Hours | A, 7.5 min | **B, 7.5 min** | C, 6 min | D, 9 min |
| --- | --- | --- | --- | --- |
| Scene rays | 66 | 74 | 63 | 87 |
| Material | 21 | 22 | 19 | 26 |
| Boundary refinement | 41 | 45 | 38 | 53 |
| Readback (display under 1) | 5 | 5 | 4 | 6 |
| **Rendering, all parts** | 133 | 148 | 124 | 174 |
| Lossless writing / first verification | 5 / 16 | 5 / 16 | 4 / 13 | 6 / 19 |
| Encoding / content check / assembly | 6 / 35 / 0.2 | 6 / 35 / 0.2 | 5 / 28 / 0.2 | 7 / 41 / 0.2 |
| **Total** | 195 | **210** | 174 | 248 |
| Full masters | 765 GB | 767 GB | 612 GB | 923 GB |
| Bounded retention, largest batch | 5.3 GB | 5.3 | 5.3 | 5.3 |

D3 at 4096² would add roughly 14 h to B (estimated from section 14). Full masters do not fit on this machine; bounded retention does. Provisional until I9–I11; duration and quality were not reduced to save time.

## 16. Source snapshot (section 28)

`tools/journey03_rerender.py` wrote a snapshot (518 files), rebuilt the tree elsewhere, made a new Python environment at the recorded versions, regenerated the caches from nothing and rendered 150, 14 and 2 r_g. Scene-linear hashes, final hashes, configuration digest and all ten regenerated caches are **identical**. The packages were copied from the local environment at the recorded versions, because nothing was downloaded: package *binaries* are not in the snapshot, so a lost version would still be a loss. Same machine, GPU and driver: nothing is claimed about others.

## 17. Changes

New options, all default-neutral: `journey` (named schedule), `sky_gain_scale`, `exposure_curve`, `disk_outer_smooth`, `disk_outer_ramp`; schedules and `exposure_path` in `cosmic_engine/journey.py`; the shot's end follows the journey's length in `production.py`. A mismatched duration or start is refused. The shader change is compiled only with the outer fade. Files: `offline.py`, `preview_options.py`, `production.py`, `disk_domains.py`, `journey.py`, `shaders/black_hole.frag`.

Tools `tools/journey03_*.py`; tests `tests/test_journey03.py` (5 CPU, 3 GL). One of them checks that the single production configuration renders the same pixels as the study tool.

**Mistakes recorded.** The outer fade first used the texture's average, which includes corners outside the disk and lost about 25% of the outer light; it now uses each ring's mean, and the affected layers were redone. Two new tests were wrong (8-bit pixels compared with 16-bit ones; a patch that included the far outer edge) and were corrected; the renderer was not at fault. The laptop slept for over 13 hours during one clip; the process resumed and finished it.

## 18. Regression (section 32)

Run on the final sources, one after another, with nothing else on the GPU (`regression/`):

| Check | Result |
| --- | --- |
| CPU suite | **214 passed**, 68 skipped (GL) |
| Conventional full GL suite (one process) | **282 passed** (274 + the 8 JOURNEY-01/03 tests) |
| Process-isolated GL suite | **282 passed** in 37 files, every exit 0, no native crashes |
| JOURNEY-01/02 freeze: presets, candidates, C200 / A400 / 01 control renders, journey timeline | **exact** |
| JOURNEY-01/01, TEMPORAL-01/03, 01/02 and 01/01 freezes | **exact** |
| Presets | I7-DEV `b07f80e5d2531d55` and I6-REF `f1c79254b16d4052` unchanged |

The suites include geodesic reach, the spectral reference, the bead correction, thermal and sky continuity, resource lifetime, production recovery, source-snapshot integrity and the preserved failing cases. Report, records and the bundle script were written afterwards; no tested source changed.

## 19. Limitations

**Scientific:** truncation at 200 r_g and the missing occultation; a global time slice without emission delay (significant at 6–18 r_g); phenomenological material; thin opaque disk without temperature floor, scattering or radiation on the observer; a sky some 10¹³ times too bright relative to the disk; a non-rotating hole.
**Rendering:** dots and softness in D2/D3; strong-field star and narrow-ring defects (I10); second crossings up to 1% off at 1 r_g, crossings 5 and above (I10); no complete 8K continuous run; small contrast dips at 52 and 156 r_g.
**Presentation:** star counts and code thresholds are diagnostics; comfort, blacks, colour and detail after compression are unmeasured (I11).
No headset check, no full film, nothing uploaded.

**Preserved for later milestones, unchanged from the brief:**
- **I9:** thin-disk assumptions, outer truncation, missing occultation, thermal and spectral uncertainty, morphology, temperature floor, absolute photometry, sky gain, global time, a *practical retarded-time correction* (not merely a restated limit), interior interpretation.
- **I10:** star images independent of sample count, robust image branches, star and narrow-image convergence, source capacity, the 30° star case, crossing 5 and above, interior crossings, localized integration, domain update scheduling, memory for retarded time, GPU architecture, verification speed, final temporal revalidation.
- **I11:** Quest 3 playback, transfer function, near-black, rear and lateral sky, colour, resolution, detail after compression, keyframe pulsing, YouTube transcoding, comfort, default orientation, delivery parameters.

## 20. Recommendation

**I8 can close after one decision and one short confirmation.**
1. **Decide D3 at 4096²** (recommended: yes). If adopted, repeat on it: the freeze, one outer clip and the memory check.
2. Confirm or change: presentation B, schedule B (7.5 min), start at 300 r_g, stable orientation ending at 0.75 r_g, 200 r_g truncation.

Further I8 experiments are not justified by these results. Retarded time is the largest known remaining scientific error in the disk and belongs to I9. Nothing here selects the configuration, closes I8 or starts I9.

**Restoring the baseline:** all options default to off. `git checkout e6878fd -- cosmic_engine` restores the JOURNEY-01/02 code.
