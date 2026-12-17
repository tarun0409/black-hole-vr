# SCIENCE-01 / 01 — Closing I8, and when the disk emitted its light

**Status:** delivered for independent review (2026-12-17). Branch `science-01-iteration-01` from `5204ca7` (the completed JOURNEY-01/04). **I8 is closed. I9 is open.** Defaults, presets and masters are unchanged; the new mode is opt-in.

## Summary

- **I8 closed.** The reviewer was right: the exported `grade()` would have crashed, and stored layers were read without checking their identity. Both are repaired and tested. Every old number, array and hash was reproduced exactly. One sentence of the old report needed narrowing (section 1).
- **The film shows the wrong moment of the disk.** Light from the inner disk left 340 M before the opening frame, 1.7 orbits at 10 r_g. I8 draws every point at the observer's own time. Its disk pattern is therefore almost **unrelated** to the physically delayed one over most of the fall. It looks plausible, because the statistics are the same.
- **A bounded correction works.** Each of the four material domains already has its own texture, so each can hold its own emission time; the small remainder is a Keplerian rotation computed per ray. Light-weighted error falls from 1.2–1.4 to **0.19–0.28** of the pattern's spread. Cost at 8K: **2–6% more time, no more video memory**.
- **Rotation alone is inadequate.** From 60 r_g outward it winds the inner disk into false swirls.
- **Second images matter at the end.** They carry 0.1% of the disk's light at 60 r_g, 22% at the horizon and 36% at 0.75 r_g. The correction is weakest there. A second inner slice for them alone brings their error from 0.53 to 0.14 at the horizon (emulated, not yet a renderer mode).
- **Recommended next step:** build that second inner slice and test it within the 366 MiB of memory that remain (section 12).

## 1. I8: the repair and the decision

### What was wrong

| Defect | Cause | Repair |
| --- | --- | --- |
| `grade()` unpacked two values into three names | I removed the parity check from it after the run that made the evidence | `faces, res = face_of(...), {}` |
| The layer key left out `sky_gain_scale` and `exposure_curve`, although the cache holds scaled sky, a graded frame and metadata | a wrong idea of what the layers depend on | one versioned key: full resolved configuration, exact film time, engine source hash |
| `grade`, `parity` and `join` read files without any key | a separate reader | one reader and one check (`checked_layers`) for collection and reading |
| The unit sky assumed a gain of 0.5 | hard-coded | recovered with the recorded, positive scale |
| No hashes of the layers | omission | linear, disk, sky and final hashes in every record |

- The reader builds the production schedule and inversion itself and recovers each film time without the renderer. The renderer refuses to store a state if the two times differ in any bit.
- `JOURNEY-01-04-study-fix.patch` was not on this machine; the fixes were written directly.
- `layers/` and `present/` are untouched; the repeat is in `layers-v2/` and `present-v2/`.
- `tests/test_journey04_study.py`: the real `layers`, `grade`, `parity` and `join` entry points on small doubles; cache hits; changed gain, exposure, clock and source; wrong time, name and variant; inconsistent records; altered arrays; the endpoint against the last frame; and, on the RTX 3050, identical times and keys in renderer and reader.

### What was reproduced

Run one after another in separate processes on the RTX 3050 (`i8/run.log`, every exit 0; comparison `i8/compare.json`).

| Check | Result |
| --- | --- |
| 12 layer states: time, radius, clocks, exposure, gain, digest, source | identical |
| Disk, sky and final arrays of the 12 states against the old files | identical hashes |
| 104 shutter samples of the mapped states | identical; proper time within 1.3 × 10⁻¹² M of the closed form; generator time exact |
| Last stored frame | 26,999 at 449.98333 s, 0.750363 r_g, −0.9 EV |
| 20 presentation rows | identical |
| Joins of the 4 old states | identical |
| Warm cache | same 12 states and hashes |

**Equality of the display path.** Three separate measures, over all 12 states:

| Grading path | Same stored 16-bit value | Same upper ten bits | Largest error |
| --- | --- | --- | --- |
| Study, 32-bit float | 35–69% | 89–99% | 53 steps, 0.83 of 64 |
| Production half-float levels, output to nearest | 65–84% | 92–99% | 32 steps, 0.5 |
| The same, output toward zero | 9 states exact; 1, 1 and 3 values differ | 100% (one value differs) | 32 steps |

- **The old "90–99% on the same 10-bit code"** was not supported by the old JSON. It is now measured as *upper ten bits of the stored integer*. This is not equality of the delivery, whose quantizer is ffmpeg's conversion to 10-bit Y′CbCr; that was not measured.

**The trough at 156 r_g depends on the viewpoint.** Ring contrast near 141 / 156 / 172 r_g:

| Seen from | Old texture | Cropped 4096² |
| --- | --- | --- |
| 150 r_g | 1.08 / 1.04 / 1.10 | 1.08 / **1.14** / 1.21 |
| 60 r_g (new matched control) | 0.94 / 0.82 / 0.89 | 0.94 / **0.82** / 0.87 |

The finer texture removes the trough from 150 r_g only. From 60 r_g it remains, 0.821 against 0.820. The old report's "dip at 156 r_g is removed" holds for that one view; the residual belongs to I10.

**Decision.** Presentation B still keeps most of A's rear stars (6,723 of 9,202 at 14 r_g; C 2,279) with a clearer disk than A. Preset, clock and input layers agree. **I8 is closed.**

## 2. The frozen control

`tools/data/science01_freeze/i8.json`, recorded before any engine change.

| | |
| --- | --- |
| Production digest, `I8-DEV`, 7680 × 3840 | `4a4cbab99b62a68f` |
| Engine source hash | `c73c088c000c3356`, the same as JOURNEY-01/04's |
| Preset against the /04 study path | same configuration but for the name; identical linear and final hashes at 190, 14, 2 and 1.25 r_g and the last frame (2048 × 1024) |
| Schedule | 27,000 frames hashed: times, radii, proper and generator times, exposure |
| Older presets | all unchanged, I7-DEV `b07f80e5d2531d55` and I6-REF `f1c79254b16d4052` included |

After the engine change, `tools/science01_freeze.py verify` is still exact.

## 3. Evidence table for I9

*Kind:* P physical assumption, A artistic choice, N numerical.

| Subject | Implementation and assumptions | Checked before | Open question | Likely effect on this film |
| --- | --- | --- | --- | --- |
| **Observer and interior** (P) | E = 1 radial free fall; PG frame; `infall.py`, `schwarzschild.glsl`. Non-rotating hole, point observer | proper time to 10⁻¹² M; exterior sky edge against Cunningham's equation 14; continuity through r = 2 | spin; what "seeing" means for an extended, tidally stressed body | spin would move the inner edge and break left–right symmetry: large, but a different scenario |
| **Geodesics, source visibility** (N) | RK4 in orbital angle, float64 tables near the critical curve; every crossing evaluated | float64 tracers; now a third path (section 5) | orders 3–4 at sub-pixel width (0.6–1.5 pixels near the end) | small; I10 |
| **Redshift, intensity** (P) | g from the disk's circular orbit; B(gT) spectra, so I/ν³ is conserved | JOURNEY-01/02 spectra; LIGHT-01 | none found here. Emission time adds **no** further brightness factor: g already contains the arrival-rate effect (section 4) | none |
| **Thermal and spectral** (P) | Page–Thorne mean flux, zero torque at 6 r_g, colour correction 1 | closed form to 10⁻⁵; bases to 400,000 K | real colour corrections, scattering atmosphere, inner torque | colour and contrast of the inner disk |
| **Thickness and occultation** (P) | razor-thin, opaque, flat | – | a disk of H/r ≈ 0.01–0.1 hides part of itself and of the sky near the plane; returning radiation | moderate near the plane crossing of sight lines |
| **The 200 r_g edge** (P) | deliberate truncation | JOURNEY-01/03: a 563 r_g disk hides 23–31% more of the sphere at the opening | a controlled comparison with `O563`; it needs the crop switched off (the code refuses the pair) | large at 300–150 r_g, none near the hole |
| **Morphology, lifetimes** (A) | procedural filaments, lifetimes 0.1–1 local orbit, flux bound X = 10 | statistics and continuity | no simulation behind it; the delay's visible effect scales with these lifetimes | defines what is seen moving |
| **Absolute brightness** (P/A) | relative units | – | physical luminance is far beyond any display | presentation only |
| **Sky gain** (A) | sky × 0.5 with exposure B; physically 10¹³–10¹⁴ times fainter against the disk | JOURNEY-01/02, /03 | keep it disclosed | large, deliberate |
| **Emission time** (P) | one PG slice for the whole disk | JOURNEY-01/02: deviations about a median | this report | **large: the pattern shown is nearly unrelated to the delayed one** |

**Literature inspected for this report.**
- [Martel & Poisson 2001](https://arxiv.org/abs/gr-qc/0001069): PG coordinates are built on freely falling observers, and the metric is regular at r = 2M.
- [Bronzwaer et al. 2018, RAPTOR](https://arxiv.org/abs/1801.10452): using one snapshot for the whole ray is the usual "fast-light" approximation; following the ray's time is "slow light". Their integrated light curves differ by under 5%. They warn that the size of the effect depends on geometry and observer.
- [Shiokawa, Gammie & Doeleman 2017](https://arxiv.org/abs/1708.02577): slow light with snapshots every 0.5 M. The approximation matters for fast, resolved structure (about half the filtered power near the plane) and little for total flux.

Our case is the resolved one. The same split appears here: total disk light differs by at most 1.6%, the pattern almost completely.

## 4. Conventions

- **T = 0** at the opening event, 300 r_g. Along the film's E = 1 fall, T_obs is the observer's proper time in M.
- **Lookback D = T_obs − T_em > 0.** The older tool `journey02_retarded.py` returns dT = T_em − T_obs = −D.
- **Generator argument** = scale × T_em / 4, with scale 0.19440394783993475, converted in one function (`generator_time`). Angular velocity uses the *source* radius: Ω = ρ^(−3/2) per M.
- **Three different quantities** that were easy to confuse:

| Quantity | Example | Meaning |
| --- | --- | --- |
| Total lookback | 340 M at the opening | how old the image is |
| Difference between images of one source | 25 M at 6.5 r_g from 60 r_g | 0.24 of an orbit |
| Deviation about a reference lookback | 0.2–0.5 rad at 6–17 r_g | what a pivot leaves over |

JOURNEY-01/02's 0.2–0.8 rad was the third; its 9–31 M the second. Neither is the total, which that report did not state for the opening.

- **No second brightness factor.** For a source at rest in the coordinates, the phase of its light gives dT_em/dT_obs = 1/E, the photon's energy ratio. 49 tracked images confirm it to 1.3 × 10⁻⁴ by differences of D. The renderer's g already carries it.
- **The film therefore runs fast on the approach.** The inner disk's emission time advances 1.09 M per M of observer time at 300 r_g, 1.23 at 60 and 1.5 at 14. A fixed lookback would lose this.
- **The sky is static** and unchanged.

### Before the opening

At T = 0 the four domains hold −352, −339, −293 and −229 M (generator time −17.1 to −11.1). Nothing is clamped or reset. Measured in the real generator (`validate/history.json`):

| Property at negative time | Result |
| --- | --- |
| Finite values, mean and spread | within the range of positive times |
| Births | 47,573 filament slots renewed between −340 and −330 M; generation numbers down to −51 |
| Through T = 0 | change per step the same before and after (0.00114, 0.00114) |
| Rotation between two negative times at 8, 12, 16 r_g | Keplerian within 0.4% |
| Random access, restart in a new process object | bit-identical field and frame |

Generation numbers are hashed with an offset of 65,536, so the history reaches back far beyond any lookback used here.

## 5. The lookback itself

With E = 1, b = L/E and Q = b|du/dφ|, the PG relation splits into a bounded integral and a closed form:

    D = ∫ b / (1 + Q) dφ  +  F₋(r₀) − F₋(r₁)   (past ray going inward)
                          or  F₊(r₁) − F₊(r₀)   (outward)
    F∓(r) = r ± 2√(2r) + 4 ln(√r ∓ √2)

Nothing is divided by 1 − 2/r, and the outward form is regular at the horizon. The gradient of D across the disk is the photon's own covector, so the derivatives of the delayed texture lookup are exact, not differenced.

**The prescribed fixture** (300 r_g, 22°, inward past branch; b solved from the first integral):

| ρ | b | D (M) | ΩD (rad) | Difference in D |
| --- | --- | --- | --- | --- |
| 10 | 3.88131538434 | 339.6321905234 | 10.74011289 | 4 × 10⁻¹¹ |
| 60 | 27.50993843367 | 276.1690910754 | 0.59422127 | 1 × 10⁻¹¹ |

At ρ = 10: T_em = −339.63219 M, generator time −16.50646, 1.709 orbits of age. The angle integration reaches the same values at fourth order: 1.5 × 10⁻⁸, 9 × 10⁻¹⁰, 5 × 10⁻¹¹ M at steps 0.02, 0.01, 0.005.

**Three paths share no integrator:** the split form in orbital angle, the earlier affine-parameter integration, and radial Gauss–Legendre quadrature. 4,000 rays at each of 12 radii, half of them within 10⁻⁷ to 0.3 rad of the critical curve on both sides:

| Check | Result |
| --- | --- |
| Rays on which the paths disagree about a crossing | **0** of 48,000 (12,940 crossings compared) |
| Orders 1–2, observers at 1.98 r_g and outside | within 6 × 10⁻⁵ M |
| Interior observers (1.25, 0.75) | order 1 within 2 × 10⁻⁴ M; order 2 within 3 × 10⁻⁴ and 0.04 M |
| Orders 3–4 very near the critical curve | up to 0.1 M at the horizon, 11 M at 0.75 r_g |
| Later crossings emitted earlier | always |
| Smallest energy of a ray that hits the disk | positive everywhere |
| Null condition along the affine path | below 8 × 10⁻⁷ |
| D through r = 2 (second difference over ± 10⁻⁴ r_g) | below 6 × 10⁻⁹ M |
| Gradient of D against neighbouring sources | 4 × 10⁻⁷ |

The large entries are ill-conditioning, not a branch error: a change of 10⁻⁷ rad moves the crossing itself. They concern orders holding under 0.1% of the light.

**In the shader** (float32, 90,000 rays per state): phase error at most 4 × 10⁻⁶ rad for first crossings and 2 × 10⁻⁴ rad for second ones, at every state. The worst third crossing at 0.75 r_g is 4 × 10⁻³ rad.

## 6. What the film contains

Visible first crossings of the opaque annulus; the pivot is the reference lookback of section 7. 5–95% ranges, weighted by solid angle (`delay/survey.json`, all states, orders and domains, with light weighting).

| Observer | Inner disk 6–17 r_g, first image: D | Total phase, median | Left after the pivot, median / 95% | in fine-filament lives, 95% | Second image: D | Left after the pivot, 95% |
| --- | --- | --- | --- | --- | --- | --- |
| 300 r_g | 333–363 M | 8.0 rad | 0.21 / 0.41 rad | 0.22 | about 377 | – |
| 190 | 212–242 | 5.2 | 0.22 / 0.41 | 0.22 | about 256 | – |
| 60 | 61–92 | 1.8 | 0.24 / 0.48 | 0.25 | 101–113 | 1.85 rad |
| 30 | 23–54 | 0.78 | 0.21 / 0.56 | 0.30 | 63–74 | 1.93 |
| 14 | 6–29 | 0.17 | 0.10 / 0.43 | 0.23 | 39–52 | 2.06 |
| 5 | 2–16 | 0.15 | 0.08 / 0.31 | 0.17 | 21–34 | 1.23 |
| 3 | 3–14 | 0.17 | 0.08 / 0.29 | 0.15 | 17–30 | 1.00 |
| 2 | 3–13 | 0.18 | 0.08 / 0.22 | 0.12 | 15–27 | 0.88 |
| 1.25 | 3–12 | 0.19 | 0.07 / 0.18 | 0.09 | 13–25 | 0.75 |
| 0.75 | 3–11 | 0.20 | 0.07 / 0.16 | 0.08 | 11–23 | 0.70 |

- **Farther out the effect shrinks:** residual phase (95%) is at most 0.24 rad at 17–51 r_g, 0.13 at 51–153 and 0.09 beyond.
- **The shortest-lived filaments** live about a third as long as the rest, so their age errors are about three times larger in lives.
- **The delay also strains the picture:** across a patch of disk, emission time changes by up to 0.6 of the displacement the material makes in that time (inner disk seen from afar). A correction that ignored this would filter the texture wrongly.

**Light in later images,** on a grid graded towards the critical curve:

| Observer | 1st | 2nd | 3rd | 4th | Width of the 2nd / 3rd at 8K |
| --- | --- | --- | --- | --- | --- |
| 300–60 r_g | 99.9% | 0.06–0.07% | 0.003% | 0 | 0.6–2.7 / 0.02–0.1 pixels |
| 14 | 99.6 | 0.34 | 0.02 | 0 | 10.5 / 0.5 |
| 5 | 93.0 | 6.8 | 0.25 | 0.01 | 43 / 1.5 |
| 2 | 76.5 | **22.3** | 1.1 | 0.05 | 26 / 1.2 |
| 0.75 | 61.8 | **35.7** | 2.4 | 0.1 | 11 / 0.6 |

Under-resolved: third images from 14 r_g outward are narrower than half a pixel at 8K, and the survey's 2,048-wide grid misses them at 190 and 300 r_g.

**One source, several images** (`delay/images.json`): a point at 6.5 r_g seen from 60, 14, 2 and 0.75 r_g shows its second image 25.1, 24.3, 17.5 and 14.1 M earlier than the first: 0.24, 0.23, 0.17 and 0.14 of an orbit. At 14 r_g the third image is 37 M earlier.

## 7. The methods

| Name | What it does |
| --- | --- |
| **global** | I8: the whole disk at T_obs |
| **phase** | the same slice; each lookup turned back by ΩD. Right place, wrong age |
| **pivot** | each material domain holds a slice at its own reference lookback D_p; lookups turned by Ω(D − D_p), footprints by the exact derivatives. `disk_delay = "pivot"` |
| **pivot2** | as pivot, with two inner slices blended in lookback (emulated by two passes) |
| **orders** | as pivot, with a second inner slice only for later images (emulated) |
| **reference** | a ladder of slices per domain with tent weights that add to one; 40–77 inner slices per image |

- **The pivot** is the mean D over each domain's first image, weighted by solid angle and Ω, fitted smoothly along the fall and held constant inside 5 r_g, where 5 M of the fall remain. It is an expansion point: every ray uses its own D.
- **Why no extra memory:** the four domains already have separate fields and maps.
- **Boundary samples** reuse a base sample's field. They now use the time that field really holds, so the reuse no longer shifts the material. Overlaps blend domains that each map the point themselves.
- **Off is off:** without the option no delay code is compiled.

### Are the reference and the mapping right?

**Analytic material through the whole renderer** (`validate/marker.json`), against float64 rays averaged over 64 positions per pixel. Error over the pattern's spread, first image:

| Pattern | 190 | 30 | 14 | 5 | 2 | 1.25 r_g |
| --- | --- | --- | --- | --- | --- | --- |
| Axisymmetric (must not change), global / pivot | 0.005 / 0.006 | 0.002 / 0.002 | 0.002 / 0.002 | 0.015 / 0.015 | 0.063 / 0.063 | 0.090 / 0.090 |
| Moving spots, global | 0.59 | 0.51 | 0.89 | 0.78 | 0.96 | 0.91 |
| Moving spots, pivot | 0.018 | 0.023 | 0.040 | 0.046 | 0.047 | 0.062 |
| Spots living 0.3 orbits, phase | 0.66 | 0.26 | 0.65 | 0.48 | 0.34 | 0.34 |
| Spots living 0.3 orbits, pivot | 0.23 | 0.15 | 0.36 | 0.36 | 0.14 | 0.12 |

- The axisymmetric control fixes the floor of *image sampling*: for second images at this size (1024 wide) it is 0.2–1.1 for every method, so those rows do not test the mapping.
- Moving features are right. What remains is *age*.

**Direct evaluation** of 30–40 single pixels per state, with all domains exactly at that pixel's own D (no ladder, no turn):

| r_g | Spread | global | phase | pivot | reference |
| --- | --- | --- | --- | --- | --- |
| 300 | 0.37 | 0.39 | 0.31 | 0.13 | 0.063 |
| 60 | 0.52 | 0.96 | 0.26 | 0.086 | 0.034 |
| 14 | 0.34 | 0.40 | 0.18 | 0.087 | 0.005 |
| 5 | 0.38 | 0.43 | 0.12 | 0.071 | 0.009 |
| 2 | 0.35 | 0.34 | 0.10 | 0.041 | 0.005 |
| 0.75 | 0.23 | 0.23 | 0.09 | 0.020 | 0.006 |

**Convergence** of the reference towards inner spacing 0.5 M (rms over spread):

| Spacing | 60 r_g, sphere at 2,048 | 60 r_g, native 8K patch | 14 r_g | 2 r_g |
| --- | --- | --- | --- | --- |
| 4 M | 0.159 | 0.074 | 0.082 | 0.101 |
| 2 M | 0.091 | 0.028 | 0.039 | 0.060 |
| 1 M (used) | 0.077 | 0.014 | 0.021 | 0.015 |

The stall at 60 r_g disappears at native density: it is the filtering of a rotated texture whose detail is finer than the pixel, not a time error. It also inflates every method's error on the sphere images beyond 30 r_g.

## 8. Results on the real material

Error of the material contrast (image over ring-mean image) against the reference, over its spread. √2 = 1.41 is the value for two unrelated patterns. 2048 × 1024, one shutter sample (`compare/linear.json`).

| Observer | Light-weighted: global | phase | **pivot** | orders | Inner disk, first image: pivot | Second image: pivot | orders |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 300 r_g | 1.41 | 0.61 | **0.20** | 0.20 | 0.27 | – | – |
| 190 | 1.40 | 0.48 | **0.24** | 0.24 | 0.28 | – | – |
| 60 | 1.40 | 0.41 | **0.20** | 0.20 | 0.38 | – | – |
| 30 | 1.38 | 0.42 | **0.19** | 0.19 | 0.43 | 1.23 | 0.32 |
| 14 | 1.30 | 0.41 | **0.24** | 0.24 | 0.31 | 0.74 | 0.18 |
| 5 | 1.23 | 0.42 | **0.28** | 0.27 | 0.39 | 0.81 | 0.18 |
| 3 | 1.26 | 0.44 | **0.27** | 0.24 | 0.38 | 0.67 | 0.13 |
| 2 | 1.28 | 0.42 | **0.24** | 0.20 | 0.34 | 0.53 | 0.14 |
| 1.25 | 1.31 | 0.39 | **0.21** | 0.16 | 0.24 | 0.43 | 0.14 |
| 0.75 | 1.31 | 0.37 | **0.19** | 0.13 | 0.17 | 0.38 | 0.14 |

- **Global:** over every band with more than 5% of the light, correlation with the reference lies between −0.03 and 0.47. It is below 0.2 from 300 to 5 r_g and rises near the end, where lookbacks are short.
- **Phase only** fails for the inner disk from afar: 1.2–1.3 at 60 r_g and beyond, little better than unrelated. It is tolerable (0.26–0.35) only from 3 r_g inward, where D is a few M.
- **One measure favours phase near the horizon:** unweighted over the inner disk's first image it scores 0.35 and 0.26 at 3 and 2 r_g, pivot 0.37 and 0.34. Under 1% of the pixels cause this: over 99% of the whole disk's area pivot's error is the smaller (0.36 against 0.61 of the spread at 2 r_g). In light, in displayed codes and at the directly evaluated pixels pivot is clearly better.
- **Pivot** correlates at 0.91 or better in every band of the first image.
- **pivot2** helps at 14 r_g (0.16) and hurts inside 5 r_g, because its fixed offsets were set for 14 r_g and cross-fading two ages lowers contrast. Not recommended.
- **Brightness is preserved:** disk light within 1.3% of the reference for pivot, 1.6% for global.
- **Occlusion is identical** for all methods: rays, coverage and opacity do not depend on time.

**On the display** (presentation B, 8-bit codes over the disk, `compare/display.json`):

| Observer | rms: global / phase / pivot | Share of the disk off by more than 10 codes |
| --- | --- | --- |
| 300 r_g | 17 / 7.5 / 2.4 | 50 / 13 / 0.5% |
| 60 | 31 / 8.3 / 4.0 | 66 / 13 / 4% |
| 14 | 32 / 9.0 / 5.5 | 70 / 18 / 7% |
| 5 | 28 / 7.9 / 5.4 | 65 / 15 / 6% |
| 2 | 18 / 4.9 / 2.4 | 48 / 6 / 1% |
| 0.75 | 11 / 2.8 / 1.0 | 28 / 1 / 0.01% |

Off the disk the rms difference is below 0.05 codes (glare). The largest single-pixel error of pivot is 87 codes, at 5 r_g.

Pictures: `compare/view-*.jpg` (normal brightness above, |difference| × 8 below, the same scale everywhere).

### In motion

60 consecutive film frames at native 8K density, 640 × 480 patches; reference ladder at 2 M (`motion/*.mp4`, residuals × 4). Graded without glare, because a patch has no surroundings.

| Clip | T_obs covered | Error per frame: global / phase / pivot | Frame differences correlated with the reference's | Second difference of the error: global / phase / pivot (reference's own) |
| --- | --- | --- | --- | --- |
| `60rg`, the inner disk | 4.6 M | 1.43 / 1.02 / **0.43** | 0.00 / 0.17 / **0.75** | 0.063 / 0.065 / 0.048 (0.050) |
| `5rg-second`, second image | 0.07 M | 1.37 / 0.79 / **0.66** | 0.09 / 0.56 / **0.67** | 0.034 / 0.029 / 0.028 (0.025) |
| `2rg-side`, horizon | 0.04 M | 1.35 / 0.60 / **0.46** | −0.01 / 0.67 / **0.78** | 0.102 / 0.068 / 0.059 (0.068) |

- **No pulse or jump:** the largest second difference of any method's error is within 1.5 times the reference's own largest; per-frame error is steady. Time-mean bias of pivot is below 3%.
- **Near the hole the film is almost frozen:** one second of film covers 0.04–0.07 M, so the delay appears as *which* pattern is shown rather than as motion. On the approach (4.6 M per second at 60 r_g, about 20 at the opening) it is visible as turning material.
- **Measured on steady pixels only,** at least 8 pixels from an edge (89, 46 and 27% of the clips' disk pixels). At moving edges the ratio to a held ring-mean image is meaningless. Edges were judged by eye in the clips; no seam or tear was seen.

### Which error is which

| Cause | Where | Size |
| --- | --- | --- |
| Integration of D | third images at the very end | under 4 × 10⁻³ rad |
| Material history (age, births, the filaments' own shear) | inner disk 5–30 r_g; second images | the whole remaining pivot error at native density |
| Field filtering of a turned texture | inner disk on the 2,048 sphere beyond 30 r_g | 0.07–0.09, 0.01 at native density |
| Existing image sampling | second images outside 14 r_g, third images | unchanged by any method (I10) |

## 9. Cost

Native 7680 × 3840, full production sampling, one configuration per process, matched stored frames, a warm-up frame first. Complete elapsed time including readback; mean of two warm frames.

| r_g | I8 | Pivot | Difference | Spread of two frames |
| --- | --- | --- | --- | --- |
| 299 | 9.10 s | 9.26 | +1.8% | 0.09 / 0.05 s |
| 190 | 8.82 | 9.12 | +3.4 | 0.04 / 0.01 |
| 60 | 8.63 | 9.08 | +5.3 | 0.06 / 0.01 |
| 14 | 9.82 | 10.43 | +6.2 | 0.00 / 0.04 |
| 5.2 | 14.21 | 14.85 | +4.6 | 0.15 / 0.16 |
| 4.5 | 42.27 | 44.21 | +4.6 | 0.02 / 0.06 |
| 2 | 48.63 | 49.59 | +2.0 | 0.00 / 0.01 |
| 0.76 | 52.91 | 54.12 | +2.3 | 0.34 / 0.19 |

| Memory | I8 | Pivot |
| --- | --- | --- |
| Device after initialisation / peak | 1,687 / 3,762 MiB | 1,644 / 3,730 |
| Headroom of 4,096 MiB | 334 | 366 |
| Process commit, peak | 5.95 GiB | 5.94 |
| System commit, before / peak (limit 31.6) | 15.7 / 21.2 | 15.5 / 21.0 |

- **Where it goes** (stages ending in glFinish): all in the scene rays, for example 27.6 → 28.9 s at 2 r_g. Field generation is unchanged. The unsynchronised runs' stage times are CPU submission and are not quoted.
- **Device memory** is the whole card's, sampled about once a second from before initialisation, and varies by about 30 MiB between runs; read the two as equal.
- **Projected:** the film's rendering 147 → 152 h, total 208 → 214 h, at TEMPORAL-01/03's rates for later stages.
- **Projected, not measured:** a second inner slice needs a 171 MiB response map if the field texture is shared, 256 MiB otherwise. It would leave 110–195 MiB.
- **The reference** is not a production method: 40–77 material times per image.

## 10. Tests and reproducibility

Final code, one job after another, nothing else on the GPU (`regression/`):

| Check | Result |
| --- | --- |
| CPU suite | **239 passed**, 74 skipped |
| Conventional full GL suite (one process) | **313 passed** (290 + 13 for the /04 study tools + 10 for this work) |
| Process-isolated GL suite | **313 passed**, every exit 0, no native crashes |
| Freezes: I8 (`science01`), JOURNEY-01/04, 03, 02, 01, TEMPORAL-01/03, 02, 01 | all 8 **exact** |
| Off path | no delay uniform in the program; I8 frames bit-identical |

- **Files that ran:** hashed before the run (`regression/sources.txt`) and unchanged after it. The bundle builder and documents were written meanwhile; no test uses them. The bundle holds these files and a patch against `5204ca7`; its builder applies the patch to a clean export and compares every file.
- **The shader changed once after the first image runs** (the image selector for *orders*). The affected validations were repeated on the final shader: shader lookback, analytic markers, history, the tests and the freeze. The marker results of `pivot` are identical to the last digit. Images and clips made before it use the same formulas with the selector at 0.
- **Warnings:** six deprecation notices from NumPy and PyGLM, as before.
- **Memory:** system commit briefly reached its limit (31.7 of 31.6 GiB, 03:09) during the conventional GL suite. Nothing failed, but the suite now has no margin on this machine.
- **The laptop slept** from 03:34 to 10:45, between freeze checks; timings in section 9 had been taken before.

**To restore I8:** nothing to do; `disk_delay` defaults to off. `git checkout 5204ca7 -- cosmic_engine` removes the code.

### Mistakes recorded

- In the first ladder the outer domains ignored their tent weights, and the reference came out 33% too bright. A flat-material partition test exposed it and is now in the suite.
- The first marker truth used one ray per pixel, which misjudged second images.
- The first pivot fit oscillated inside the horizon; it is now fitted in ln(r + 2) and held inside 5 r_g.
- The direct check at 300 r_g first divided by zero on the coolest, black rim.
- The first motion statistics included moving edges and reported spikes of 74 standard deviations, also present in the reference.
- The first clip run graded whole 8K frames for each slice and was stopped; the faster path was checked pixel for pixel.

## 11. Limits

- **Verified:** lookback and gradient by three paths; the sign, epoch and mapping with analytic material; the reference by direct evaluation at 230 pixels; first- and second-image errors at 11 film states.
- **Provisional:** `disk_delay = "pivot"` as the film's method; the pivot table, which belongs to this camera, inclination and fall; every figure of the emulated variants.
- **Not tested:** full shutter and boundary sampling in the error images (one shutter sample was used; T_obs advances by at most 0.22 M during a shutter, far out on the approach); a continuous passage longer than one second; a headset.
- **Scope of the physics:** a Schwarzschild hole, a thin opaque disk on circular orbits, and procedural material. The delay is right for that material; the material is not a simulation.
- **Same GPU and driver** for bit-exact statements.

## 12. Recommendation

**SCIENCE-01/02: give later images of the inner disk their own slice, as a real renderer mode, and accept or reject it on memory, time and error together.**

- It addresses the largest remaining error where it matters: second images hold 22–36% of the disk's light from the horizon to the end, at an error of 0.38–0.53. Emulation gives 0.14.
- The risk is concrete: 171–256 MiB of the 366 MiB left. If it does not fit, `pivot` alone is already a large improvement at 2–6% of the time.
- The first image's age error (0.3–0.4 at 5–60 r_g) remains either way. I would leave it unless the review finds it visible.

**The reviewer may wish to decide** whether `pivot` should become part of a new opt-in I9 preset now. I have not made one.

**Still open in I9:** occultation and the `O563` comparison, thickness, thermal and spectral assumptions, morphology, absolute brightness and sky gain, interior interpretation. **I10:** convergence of stars and narrow images, the 15-code ring pixel, texture residue, the 52 and 156 r_g troughs, third images. **I11:** the headset, the 1.25 r_g fallback, the sideways invitation, presentation D, delivery.

No production render was started, no default changed, no master removed, nothing published or uploaded.
