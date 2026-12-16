# JOURNEY-01 / 04 — Confirming the I8 journey on the production path

**Status:** delivered for independent review (2026-12-16). Branch `journey-01-iteration-04` from `0b2c368`. JOURNEY-01/03 accepted for its development findings; I8 open until this is reviewed. Interactive defaults are unchanged and every new option is opt-in.

## Summary

- **The reviewer's clock concern was right.** Four JOURNEY-01/03 studies (presentation, join, outer disk, starting distance) used a separate study fall and the fast material clock instead of schedule B. It was an error in a study tool, not in the renderer. Section 2 says which results were affected.
- **Presentation B stands on the film's own clock.** Rear-star counts and exposure conclusions change by under 1% where they are large; mean brightness changes by at most 3%.
- **The film's clock is correct:** closed-form proper time to 9 × 10⁻¹³ M on all 27,000 frames, and Kepler rotation to within 0.4% measured in the textures.
- **D3 at 4096² is adopted.** The rows of dots follow the old texture's grid and stay fixed while the filaments move through them. The finer texture removes that pattern and leaves a weaker one at half the spacing. Cropping it to the part the 200 r_g disk uses makes it **free**: same texture size, same frame time.
- **D2 stays at 2048².** Its residue is smaller than D3's after the fix; a few faint ladder edges remain when enlarged.
- **The ending is restated by viewing geometry.** /03's "100° / 88° view" figures were circular cones. A 90° × 90° view is dark for the last 6 s; a 100° × 100° view never is.
- **Sampling transitions at 5 r_g leave no step.** Cost of the film: about **207 h** and 774 GB of masters, unchanged within measurement error.
- One opt-in preset, **`I8-DEV`**, now holds the whole configuration.
- **Recommendation: I8 can close** (section 10).

## 1. Starting point

| | |
| --- | --- |
| Revision | `0b2c368`, source tree `3e1c40b73cdd…` (75 sources) |
| Dirty state when frozen | `requirements.md` (the new brief), `PROJECT_CONTEXT.md` (local, untracked), the freeze tool itself |
| Hardware | NVIDIA GeForce RTX 3050 4GB Laptop GPU, driver 576.28, OpenGL 4.6 (`GL_RENDERER` checked in every run) |
| Frozen | the /03 working configuration, the schedule of all 27,000 frames, control renders at eight frames, hashes of 1,549 existing artefacts: `tools/data/journey04_freeze/journey03.json` |

The freeze was recorded from unmodified code, before any edit. The two configurations compared differ only in D3: **control** 4096, 2048, 2048 and **reference** ("fine") 4096, 2048, 4096. "Crop" is the optimised form of the reference (section 4).

## 2. Which clock each /03 result used

The tool `journey02_layers.py` built its own fall starting at 300 r_g (or at the target radius beyond 60 r_g) with the material clock × 1, which is 5.14 times Keplerian.

| /03 result | Clock really used | Consequence |
| --- | --- | --- |
| Presentation (section 5), join (3), outer disk (2), starting distance (7) | **isolated study fall, fast material** | The right optics at each radius, the wrong material state. Presentation and join are repeated here. Not schedule-B frames: their captions should be read "isolated observer at this radius" |
| Beading grid, previews, storyboards, endings, clips | schedule B, Keplerian | valid |
| Temporal sampling, boundary, native crops, timing, snapshot rerender | schedule B, Keplerian | valid |
| Survey, thermal ranges | no material clock needed | valid; the survey's innermost ring was 4.3° off-axis, so it missed the small shadow beyond 60 r_g |

How far apart the two were, in disk time (M): at 150 r_g 0.007 against 76.96; at 14 r_g 48.6 against 117.8; at 2 r_g 54.4 against 119.0. At 150 r_g the material at 10 r_g was about eight turns away from where the film has it.

**The outer-disk and starting-distance studies were not repeated.** They compare extents and compositions at a fixed radius; the pattern's phase does not change the solid angles, sizes or memory they report. Their sky-light percentages were measured on the other pattern and are not restated as schedule-B values.

**Now impossible to repeat.** `tools/journey04_state.py` is the only way these tools obtain a frame. A radius is turned into a film time by the production schedule, and each result stores the bracketing frames, shutter times, field times, configuration digest and linear and final hashes. Cached layers are keyed by clock, configuration and source; a layer from another clock or texture is refused (tested).

### Checks of the film's clock

| Check | Result |
| --- | --- |
| Proper time against ⅔ (300^1.5 − r^1.5)/√2, all 27,000 frames | largest error 9 × 10⁻¹³ M; total 2,449.18 M = 139.6 days |
| Pattern rotation measured in the generated textures, four domains, against r^(−3/2) | ratios 0.997–1.004 |
| Radius | strictly decreasing |
| Last stored frame | 26,999 at 449.983 s, r = 0.75036. The mathematical endpoint (450 s, 0.75) is not a stored frame |
| Shutter | the first exposure is shifted +4.17 ms so that it does not start before the film; the last stored exposure is not shifted |
| Exposure B | applied once: a frame with the curve equals a frame with the equivalent constant, bit for bit, at 300, 14 and 1.4 r_g |

| Radius | Film time | Frames either side |
| --- | --- | --- |
| 150 r_g | 75.142 s | 4508 / 4509 |
| 60 | 138.862 | 8331 / 8332 |
| 14 | 240.880 | 14452 / 14453 |
| 3 | 383.722 | 23023 / 23024 |
| 2 | 416.250 | 24975 |
| 1 | 440.824 | 26449 / 26450 |

## 3. Presentation on schedule B

Production renders at 4096 × 2048, graded from the stored linear layers (`present/`). Sky × 0.5, exposure B. In brackets: the /03 value from the isolated clock.

| r_g | Rear stars above 5 / 10 / 20 codes | Sphere below 10 codes | Mean code | Disk clipped | Disk darker than the Milky Way it hides |
| --- | --- | --- | --- | --- | --- |
| 300 | 30,796 / 22,323 / 10,528 (22,329 at 10) | 74% | 8.4 (8.4) | 0.00% | 29% (28) |
| 150 | 29,044 / 19,989 / 8,966 (19,986) | 63 | 13.9 (13.9) | 0.00 | 33 (31) |
| 60 | 22,099 / 13,571 / 5,706 (13,576) | 53 | 27.8 (27.0) | 0.00 | 13 (14) |
| 14 | 12,696 / 6,723 / 2,692 (6,719) | 47 | 53.1 (54.6) | 0.58 (0.60) | 4 (4) |
| 3 | 2,806 / 1,329 / 535 (1,329) | 56 | 24.9 (25.1) | 0.14 (0.14) | 17 (15) |
| 2 | 1,701 / 824 / 367 (824) | 58 | 21.7 (21.8) | 0.30 (0.31) | 20 (19) |
| 1 | 721 / 382 / 178 (382) | 58 | 18.3 (18.3) | 3.35 (3.23) | 26 (24) |
| 0.75 | 531 / 287 / 139 (284) | 57 | 17.1 (17.1) | 7.55 (7.01) | 27 (26) |

**A and C against B, same layers** (rear stars above 10 codes / disk darker than the sky it hides / disk clipped):

| r_g | A: sky × 1, −0.9 EV | **B** | C: sky × 0.25 |
| --- | --- | --- | --- |
| 300 | 22,323 / 48% / 0% | 22,323 / 29 / 0 | 22,323 / 15 / 0.05 |
| 14 | 9,202 / 7 / 0.03 | 6,723 / 4 / 0.58 | 2,279 / 2 / 0.03 |
| 2 | 1,455 / 33 / 0.09 | 824 / 20 / 0.30 | 382 / 13 / 0.07 |
| 0.75 | 527 / 42 / 9.3 | 287 / 27 / 7.6 | 150 / 17 / 6.8 |

- **B remains the working choice** for the same reason as before: most of A's rear stars, with a clearer disk than A.
- **All six views** (forward, rear, left, right, zenith, nadir) with star counts at three thresholds and near-black shares at 5, 10 and 16 codes are in `present/grade.json`. The rear view is nearly black inside 3 r_g: it averages 1.6 codes at 3 r_g, 0.5 at the horizon and under 0.05 at the end.
- **D3's texture size does not affect these conclusions.** With the /03 textures, star counts at 150, 14 and 2 r_g agree within one star at 10 codes, and the share of disk darker than the sky moves from 33% to 32% at 150 r_g.
- These are display-code thresholds, not what a person perceives in a headset. Presentation D remains available for I11.

**Does grading stored layers reproduce the production frame?** Yes. Twelve frames were compared (`present/parity.json`, 16-bit output values, 64 to one 10-bit code):

| Grading path | Largest difference | Frames bit-identical |
| --- | --- | --- |
| Study tool, 32-bit float throughout | 53 (0.83 of a 10-bit code) | none |
| Production's half-float glare levels and output, rounded to nearest | 32 (half a code) | none |
| The same, output rounded toward zero, as this GPU appears to write half floats | 32, in one value | **9 of 12** |

- In the last row the other three frames differ in one to three of 25 million values.
- The study tool's own precision leaves 90–99% of values on the same 10-bit code. Exposures are identical. The table above uses the study path, so its figures carry that sub-code difference.

## 4. The outer texture at native 8K

### What the dots are

A bilinearly magnified texture has the most fine detail at texel centres and the least between them. Each pixel of a native crop was traced to the disk with an independent float64 ray tracer, and the fine contrast was folded at the texture's own spacing. A pattern tied to the grid gives a large value there and a small one at unrelated spacings.

| Native crop, 7680 × 3840 | Texture | Fold at its own texel | Largest of four unrelated spacings | Fold at the old texel |
| --- | --- | --- | --- | --- |
| 190 r_g, worst D3 tile | control 2048² | **0.36** | 0.03 | – |
| | 4096² | 0.14 | | 0.008 |
| | 8192²-equivalent (diagnostic) | 0.04 | | |
| 150 r_g, overlap, D3 part | control | 0.41 | 0.12 | – |
| | 4096² | 0.26 | 0.05 | 0.009 |
| 60 r_g, D2 | 2048² | 0.08 | 0.003 | – |
| | 4096² | 0.02 | 0.009 | |

- **The /03 defect crops were reproduced pixel for pixel** for the control and both reference textures at 190 and 60 r_g.
- **D3 contributes where claimed.** The 190 r_g tile (pixel 3000, 2920, 600 × 600, 0.047° per pixel) is the only 600-pixel tile of that view lying wholly inside D3. The 150 r_g crop (centre pixel 2700, 3200) covers 134–162 r_g, with D3's weight averaging 0.43. Pixel, angle, time and seed of each crop: `d3/still.json`. D2 and D3 overlap between about 149 and 157 r_g.
- **At normal brightness** the control shows blocky rows of dots along the filaments; the 4096² crop shows continuous strands.

### In motion

Consecutive 60 fps frames at native 8K: 90 from 190 r_g, 60 from 60 r_g (`d3/motion-190rg.mp4`, `motion-60rg.mp4`; the file marked `x2-diagnostic` is brightened).

| | 190: control | 190: 4096² crop | 190: 8192²-equiv. | 60: D2 2048² | 60: D2 4096² |
| --- | --- | --- | --- | --- | --- |
| Grid fold, stronger axis | 0.67 | **0.27** | 0.06 | **0.12** | 0.03 |
| Filament motion over 0.7 s ÷ Kepler | 0.94 | 1.00 | 1.00 | 1.00 | 1.00 |
| Grid phase, largest drift | 1.3° | 1.1° | 4.2° | 0.3° | 0.9° |
| Second ÷ first difference in time | 0.48 | 0.48 | 0.51 | 0.40 | 0.37 |
| Fine contrast | 0.16 | 0.25 | 0.32 | 0.10 | 0.12 |
| Largest step of the mean level, codes | 0.03 | 0.03 | 0.03 | 0.015 | 0.014 |

- **The filaments move and the grid does not.** The residue is therefore a fixed pattern that filaments pass through, at about 0.13 texels per frame in D3.
- **No added blur, shimmer or pulse.** The finer texture has more contrast, and its share of irregular change (second over first difference) is the same as the control's. In absolute terms its frame differences are larger, because there is more detail to move.
- **No new join.** Contrast of neighbouring rings on schedule B, from 150 r_g: 1.08 at 141, 1.14 at 156 and 1.21 at 172 r_g. The control dips there (1.08, 1.04, 1.10), so /03's small dip at 156 r_g is removed. Near 52 r_g, seen from 60: 0.68 at 47, 0.59 at 52, 0.68 at 57. **That small dip remains**; it belongs to the D1/D2 blend and is not visible as a ring in the crops.

### Decisions

- **D3 at 4096²: adopted.** It reduces the defect clearly; it does not remove it.
- **D2 at 2048²: kept.** Its residue is less than half of what D3 has after the fix. Enlarged twice, the moving clip still shows faint ladder-like edges on a few filaments, and the finer D2 shows fewer. This is an I10 option. It would cost real memory, because D2 is used across its full width and cannot be cropped.
- **Cropped D3.** With the disk ending at 200 r_g, only the central half of the 4096² texture is ever sampled. The renderer generates and keeps that part alone: 2048² cells at the 4096² spacing (`disk_domain_crop`).
  - Texture data are bit-identical to the full texture at mip levels 0–10, at three disk times.
  - At ten radii (4096 × 2048) no pixel differs by more than 1 display code (22 to 3,110 pixels per frame). A control that only reorders the arithmetic of the texture coordinate gives similar differences, so most of this is rounding. At 2 r_g there is a small extra edge effect, up to 0.4% of local light and still within 1 code.
  - It is refused if its margin is too small or if the outer fade is on. The full texture stays available as the quality reference.

## 5. The ending by viewing geometry

Three things are separate: the **captured cone** (directions that come from the hole), **visible light** including glare, and **display thresholds**. None is a headset measurement.

### Geometry

The cone's half-angle is 57.46° at the last stored frame. A rectangle is dark only when the cone reaches its corner, atan √(tan²(H/2) + tan²(V/2)).

| View | Corner | Entirely inside the dark cone from | Until the end |
| --- | --- | --- | --- |
| 88° circular cone (/03 "88° view") | 44° | 421.67 s | 28.3 s |
| 100° circular cone (/03 "100° view") | 50° | 434.38 | 15.6 s |
| **90° × 90°** | 54.74° | 443.84 | **6.1 s** |
| 106.5° × 74° (the 16:9 preview) | 56.95° | 448.77 | 1.2 s |
| 100° × 90° | 57.27° | 449.53 | 0.5 s |
| **100° × 100°** | 59.32° | never | 1.0% of its pixels stay outside the cone |

/03's "16 s" and "28 s" of complete forward darkness hold for circular cones only; for square views the film is never dark for that long.

### Light in production frames

Share of a 90° × 90° view above 5 / 10 / 16 codes, percent, glare included:

| r_g | Forward | 45° left | 45° right | 90° left | 90° right | Rear |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | 38 / 37 / 36 | 57 / 49 / 42 | 50 / 42 / 37 | 56 / 49 / 43 | 47 / 41 / 36 | 3 / 3 / 2 |
| 1.5 | 16 / 15 / 14 | 51 / 44 / 37 | 45 / 38 / 33 | 53 / 47 / 42 | 46 / 40 / 36 | 1 / 0 / 0 |
| 1.25 | 7 / 7 / 6 | 48 / 41 / 35 | 43 / 36 / 31 | 50 / 44 / 39 | 44 / 38 / 34 | 0 |
| 1 | 1 / 1 / 1 | 45 / 38 / 33 | 40 / 33 / 29 | 45 / 40 / 35 | 40 / 35 / 31 | 0 |
| 0.75 | 0 / 0 / 0 | 41 / 35 / 30 | 37 / 31 / 26 | 39 / 34 / 30 | 35 / 30 / 27 | 0 |

When the lit share of the **forward** view (above 10 codes) falls through a level. Rendered frames one second apart bracket each time; the value is interpolated. At 5 and 16 codes the times move by at most 1 s.

| View | Through 5% | Through 1% | Last stored frame |
| --- | --- | --- | --- |
| 90° × 90° | 7:15.4 | 7:20.8 | 0.0% |
| 100° × 90° | 7:21.2 | 7:26.6 | 0.1% |
| 106.5° × 74° | 7:22.6 | 7:26.9 | 0.1% |
| 100° × 100° | 7:25.6 | does not | 1.8% |

- **`ending/storyboard-ending.png`** shows 6:45 to the last stored frame with the forward view, the view 55° to the right and the whole sphere from the same frame.
- **The ring stays available to either side to the end**, which is why the stable orientation is kept. A viewer who looks only forward in a 90° view has about 9 s (above 10 codes, under 1%) with almost nothing to see.
- **A possible viewing invitation** at 6:45–6:50 is marked on that review sheet only. Nothing was added to the film.
- **Small shadows.** At 300 r_g the cone is compared with its analytic solid angle instead of being sampled, since a coarse ring can miss it.
- **Endpoint 0.75 r_g kept.** 1.25 r_g (7:14.0) stays the editorial fallback: a 90° view there is still 7% lit.

## 6. Temporal sampling

The renderer's own rule gives 4 samples to frame 19,812, **8 samples for 60 frames** (19,813–19,872, r 5.095–5.047) and 16 from 19,873. The change is complete one second before 5 r_g. The boundary pass always has 32. Consecutive stored frames were rendered with the production counts and with 64, keeping spatial samples and exposure fixed (4096 × 2048; the outer tile at native 8K). Units: 8-bit codes.

| Frames | Residual RMS per frame | Worst pixel | 1st / 2nd difference of the residual | Real motion, RMS |
| --- | --- | --- | --- | --- |
| 4 → 8, three each side | 0.026, 0.029, 0.029 → 0.022, 0.021, 0.019 | 15.2 | 0.036 / 0.063 | 0.46 |
| 8 → 16, three each side | 0.020, 0.020, 0.021 → 0.016, 0.015, 0.015 | 2.8 | 0.026 / 0.045 | 0.46 |
| Across 5 r_g (16) | 0.015–0.016 | 2.2 | 0.022 / 0.039 | 0.46 |
| Interior, 1.25 r_g (16) | 0.019 | 3.0 | 0.027 / 0.047 | 1.07 |
| Interior, 90° view to the right | 0.022 | 2.1 | 0.032 / 0.055 | 1.21 |
| Outer tile, native 8K (4) | 0.047 | 1.0 | 0.067 / 0.116 | 2.57 |

- **No visible step at either change:** the residual falls smoothly and its mean stays below 0.0003 codes.
- **One exception to note:** the worst pixel in the 4-sample frames near 5.09 r_g is off by 15 codes, in the narrow ring region ahead. 99.9% of pixels are within 0.72 codes. This is the known thin-feature defect of I10.
- **Not claimed:** full spatial convergence at 8K. The boundary pass also reuses the base samples' material times, which this comparison does not isolate. Both stay with I10.

## 7. Cost, memory and the preset

Native 7680 × 3840, wall time per frame including display and readback. Each state: one cold frame and two warm repeats on the following frames.

| r_g | Control: cold, warm, warm | **Crop** | Full 4096² |
| --- | --- | --- | --- |
| 190 | 8.70, 8.75, 8.72 s | 9.05, 8.75, 8.73 | 10.37, 10.12, 9.96 |
| 60 | 8.67, 8.41, 8.49 | 8.64, 8.41, 8.41 | 9.84, 9.58, 9.51 |
| 5.2 | 14.57, 14.15, 13.97 | 14.52, 14.14, 14.05 | 15.71, 15.08, 14.86 |
| 4.5 | 42.1, 41.9, 42.0 | 42.1, 42.0, 42.1 | 45.3, 45.3, 45.7 |
| 2 | 48.1, 48.0, 47.8 | 48.1, 47.9, 47.8 | 51.7, 51.5, 51.3 |
| 0.76 | 52.7, 52.4, 52.4 | 52.6, 52.5, 52.4 | 56.4, 56.0, 55.9 |
| Peak device memory (4,096 MiB) | 3,730 MiB | 3,762 | 3,734 |
| Peak process commit | 5.96 GiB | 5.94 | 6.18 |
| Peak system commit (limit 28.1 GiB) | 25.2 GiB | 25.2 | 25.5 |

- **Failures:** none. The crop was also timed at 300, 120, 30, 14, 8, 3 and 1 r_g (`perf/crop.json`).
- **Device memory is for the whole machine,** desktop included, and varies by some 30 MiB between runs. It cannot rank the three: by size the crop's texture equals the control's, and the full one is four times larger.
- **The machine has little room.** 18 GiB of commit was already in use before each run.
- **Where the time goes.** The unsynchronised stage times are times spent submitting work, not GPU costs: they show 0.001 s for the boundary refinement that really takes seconds. A separate run that waits after every stage gives the real split:

| Synchronised, seconds | 190 r_g | 5.2 | 2 | 0.76 |
| --- | --- | --- | --- | --- |
| Material, base samples | 1.6 | 1.6 | 6.2 | 6.2 |
| Scene rays | 3.4 | 5.4 | 27.6 | 30.5 |
| Boundary rays | 1.4 | 4.8 | 6.6 | 8.3 |
| Material, boundary samples | 1.6 | 1.6 | 6.3 | 6.2 |
| Accumulation, display, readback | 0.8 | 0.9 | 1.5 | 1.5 |
| Frame | 9.0 | 14.4 | 48.4 | 52.8 |

**The film, 27,000 frames (19,813 / 60 / 7,127 at 4 / 8 / 16 samples):**

| | Hours |
| --- | --- |
| Rendering | 145 (control 145; full 4096² 158) |
| Packing, hashing, lossless writing | 4.9 |
| First verification | 16.1 |
| Encoding / content check / assembly | 6.0 / 34.5 / 0.2 |
| **Total** | **207** (8.6 days) |
| Full masters | 774 GB; with bounded retention the largest 180-frame batch is 5.3 GB |

The stages after rendering use TEMPORAL-01/03's measured rates. The film does not fit on this disk as full masters. Everything is provisional until I9 to I11.

**Preset `I8-DEV`** (opt-in): I7-DEV plus the 200 r_g outer domains with cropped D3, the Keplerian clock, schedule B at 7.5 min from 300 r_g, sky × 0.5 and exposure B. The tests show that it equals the study path except for its name, with identical linear and final hashes. I7-DEV `b07f80e5d2531d55` and I6-REF `f1c79254b16d4052` are unchanged.

## 8. Reproducibility and regression

**Snapshot rerender.** A source snapshot was unpacked and rebuilt with a new environment and no caches. Frames at 190, 14 and 2 r_g have the same scene-linear and final hashes as the original tree, and all ten regenerated caches are equal (`rerender/rerender.json`). Same machine, GPU and driver.

**Regression**, one job after another with nothing else of this project running (`regression/`):

| Check | Result |
| --- | --- |
| CPU suite | **219 passed**, 71 skipped |
| Conventional full GL suite (one process), first run | 288 passed, **2 failed** (below) |
| Conventional full GL suite, full repeat | **290 passed** |
| Process-isolated GL suite | **290 passed**, every exit 0, no native crashes |
| JOURNEY-01/03, 01/02 and 01/01 configurations (freeze tools `journey04`, `03`, `02`) | **exact** |
| I7 and I6 baselines (freeze tools `journey01`, `temporal03`, `02`, `01`) | **exact** |

- **The two failures** are delivery-encoding tests in `test_temporal03.py`. The production encoder's guard stopped them: "machine commit charge exceeded its limit" (90%). No output was wrong.
- **Likely cause:** other programs on the machine. Memory was not recorded in that run; half an hour later a browser held about 6.6 GiB. The repeat ran with it closed, on unchanged code and limits, and peaked at 25.7 of 31.6 GiB (81%, sampled every 10 s).
- **Consequence for production:** the guard works, and a long encode needs other large programs closed.
- After the suites, only the parity study in `tools/journey04_present.py`, which no test uses, and documents changed.

**What ran, exactly.** On the RTX 3050: the /03 freeze, crop checks (texture data at three disk times, frames at ten radii), clock and exposure checks, still crops for five texture variants at three radii, 390 native 8K motion frames in five clips, 12 layer sets, 45 ending frames, three temporal windows with an interior and a native outer tile, four timing runs, the parity study, the snapshot rerender, the conventional GL suite twice, the isolated one once, and the freezes. On the CPU: clock, geometry, light, grid-motion and cost analyses. **Not run:** the full film, a continuous native passage longer than 1.5 s, any headset or compression check, any upload. No existing master was deleted.

**Mistakes recorded.**
- The first 150 r_g overlap crop contained almost no D3 and was re-centred.
- The first parity check overflowed in half-float arithmetic and reported "not a number"; it was corrected, rerun, and rerun again with the second rounding mode.
- The grid-motion check first compared frames only 0.1 s apart, too short to see the filaments move, and was repeated at 0.7 s.

## 9. Limitations and later work

- **Residual dots** in D3 (weaker, half the spacing) and D2; contrast dip near 52 r_g.
- **C200 is a deliberate truncation** of the disk at 200 r_g. O563 is kept as I9's occultation control.
- **No emission delay:** one global time for the whole disk.
- **Star counts and code thresholds** are diagnostics. Comfort, blacks and detail after compression are unmeasured.
- **Same machine, GPU and driver only** for the bit-exact results.

Preserved unchanged:
- **I9:** thin-disk assumptions, outer truncation, missing occultation, thermal and spectral uncertainty, morphology, temperature floor, absolute photometry, sky gain, global time, a practical retarded-time correction, interior interpretation.
- **I10:** star images independent of sample count, robust image branches, star and narrow-image convergence (including the 15-code pixel of section 6), source capacity, the 30° star case, crossing 5 and above, interior crossings, localized integration, domain update scheduling, memory for retarded time, GPU architecture, verification speed, final temporal revalidation, the boundary pass's time reuse. *Added:* D2 at 4096², and an exact crop when the disk's extent changes.
- **I11:** Quest 3 playback, transfer function, near-black, rear and lateral sky, colour, resolution, detail after compression, keyframe pulsing, YouTube transcoding, comfort, default orientation, presentation D, the ending's forward darkness and the viewing invitation, delivery parameters.

## 10. Recommendation

**I8 can close**, with `I8-DEV` as its configuration: C200 with cropped 4096² D3, D2 unchanged, Keplerian clock, schedule B from 300 r_g in 7.5 minutes, presentation B, stable orientation, end at 0.75 r_g.

- The open technical choice of /03 is settled, at no cost in time or texture size.
- The findings that rested on the wrong clock were repeated, and they hold.
- What remains is either physics (I9), narrow-feature quality (I10) or needs a headset (I11).

One thing the reviewer may prefer to decide first is whether about nine nearly dark seconds in a fixed forward 90° view are acceptable. The alternative is to end at 1.25 r_g; that is an editorial change of one number, and I recommend leaving it to the headset check.

Nothing here closes I8, starts I9, selects delivery settings or begins production.

**Restoring the baseline:** all options default to off. `git checkout 0b2c368 -- cosmic_engine` restores the JOURNEY-01/03 code.
