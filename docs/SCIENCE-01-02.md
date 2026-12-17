# SCIENCE-01 / 02 — A separate emission time for the inner disk's later images

**Status:** delivered for independent review (2026-12-17). Branch `science-01-iteration-02` from `1912740` (the completed SCIENCE-01/01). **I9 stays open.** Defaults, presets and masters are unchanged; the new modes are opt-in.

## Summary

- **Yes, the later images gain from a time of their own.** The inner disk's second image shows material 9 to 30 M older than the first. With its own map, its error at 8K falls from 0.80 to **0.16** of the pattern's spread at 5 r_g, from 0.63 to **0.11** at the horizon and from 0.40 to **0.14** at the last frame. The first image does not change at all.
- **It is affordable.** The compact map adds 43 MiB and does not raise the card's peak. It costs 8–13% more per frame inside 60 r_g: about **13 hours on a 211-hour film (+6%)**.
- **Few viewers would notice.** At normal brightness the methods look alike. What changes is *which* streaks the second image shows. In a native 8K crop beside the reference the difference is easy to find: at 5 r_g, 33% of that image is off by more than 10 codes with `pivot`, 1% with the new map.
- **It only matters near the hole.** Over the whole disk the error falls by 4% at 5 r_g, 17% at 2 and 29% at 0.75. From 14 r_g outward it changes less than 0.2%.
- **Every correction the reviewer asked for is made,** and every reviewer figure is reproduced. My /01 light shares were too low: second images hold 24.8% of the disk's light at the horizon, not 22.3%.
- **Recommendation:** take `disk_delay = "later"` as the working benchmark in place of `pivot`, still opt-in. `pivot` remains a sound fallback if the 13 hours matter more (section 10).

## 1. The corrected analysis

Evidence of /01 is untouched; everything here is under `SCIENCE-01/02`.

### One pivot

Reported statistics now use the renderer's own function; the unheld fit has its own name and serves diagnostics only. An independent evaluation agrees to 3 × 10⁻¹⁴ M in all domains, at every survey state, on both sides of 5 r_g, at the last frame and at the endpoint. After a reused shutter field, the lookback actually bound is right within 10⁻¹² M.

| Observer | D_p, survey → held (M) | First image, 95% phase (rad) | Second image, 95% phase (rad) |
| --- | --- | --- | --- |
| 3 r_g | 5.223 → 5.083 | 0.290 → 0.296 | 0.999 → 1.006 |
| 2 | 5.777 → 5.083 | 0.219 → 0.248 | 0.879 → 0.914 |
| 1.25 | 5.653 → 5.083 | 0.178 → 0.191 | 0.746 → 0.770 |
| 0.75 | 5.731 → 5.083 | 0.159 → 0.145 | 0.701 → 0.732 |

- All 16 figures equal the reviewer's. These replace the interior rows of /01's section 6.
- Gross lookbacks and image-to-image delays did not move. Outside 5 r_g the largest change is 1.4 × 10⁻⁶ rad.
- Dependent columns (wrapped phase, residual time, lifetimes, light-weighted) are refreshed in `pivot/compare.json`, old beside new. The fall from 5 to 0.75 r_g lasts 4.964 M; the "10 M" comment is corrected.

### Coverage from all four rays

| State | Old second-image pixels of the inner disk | Of these, another ray disagrees | Reviewer |
| --- | --- | --- | --- |
| 5 r_g | 6,328 | 96 | – |
| 2 | 6,450 | **139** | 139 of 6,450 |
| 0.75 | 3,746 | **164** | 164 of 3,746 |
| Last frame | 3,736 | 151 | – |

Pure rows now need all four rays on the same crossing. Mixed crossings, partial misses and pixels that span material domains are separate rows (`compare/geometry.json`). Whole-disk figures keep every valid disk pixel.

### Where the disk's light is

Measured in the renderer, crossing by crossing, with real opacity, blend weights and solid angles, before exposure. The parts add up to the whole image within 4 × 10⁻⁵; the rest is fifth and later crossings.

| Observer | Second image, ring-mean disk | Second image, actual material | Inner domain alone (ring-mean / actual) | /01's estimate |
| --- | --- | --- | --- | --- |
| 60 r_g | 0.04% | 0.04% | 0.03 / 0.03% | 0.06–0.07% |
| 14 | 0.22 | 0.23 | 0.17 / 0.18 | 0.34 |
| 5 | 6.7 | 7.6 | 4.9 / 5.8 | 6.8 |
| 3 | 17.0 | 17.7 | 12.8 / 13.6 | – |
| 2 | **24.8** | 25.3 | **18.9** / 19.5 | 22.3 |
| 1.25 | 32.5 | 32.9 | 25.1 / 25.5 | – |
| 0.75 | **39.0** | 39.2 | **30.3** / 30.7 | 35.7 |

The last column is the B(gT) estimate of /01's `higher.json`, over all radii. Third images hold 1.0% at the horizon and 1.9% at the end.

### Provenance

Every stored image now carries a manifest: engine and tool hashes, observer event, clock, seed, resolution, sampling, fit, ladder and an array digest. A read or append that does not match is refused, and tests exercise the real entry points cold and warm. No /01 image was reused; all were made again.

## 2. The frozen benchmark

`tools/data/science02_freeze/pivot.json`, recorded from `1912740` before any engine change: digest `c8be4a441dda27e5` at 7680 × 3840, engine source `cb9d6726cfb3667a`. `I8-DEV` stays `4a4cbab99b62a68f`. Both verify exactly on the final code (section 9).

## 3. The second lookback

D_l is the median lookback, by solid angle, of the visible second image of 6–17 r_g. It was traced at 72 radii on a sky grid graded towards the critical curve, because a uniform grid misses the narrow band. The fit is a Chebyshev series of order 5 in ln(r + 2).

| Observer | 14 r_g | 5 | 2 | 0.75 |
| --- | --- | --- | --- | --- |
| /01's per-state medians (M) | 43.49 | 23.75 | 17.31 | 13.73 |
| Traced here (M) | 43.5 | 23.71 | 17.35 | 13.79 |
| Fit (M) | 42.4 | 23.74 | 17.16 | 13.94 |

- **Off the nodes:** 17 radii traced afresh; the fit is within 0.81 M everywhere, and within 0.25 M from 2.3 r_g inward (0.27 and 0.36 M at 4.2 and 3.4).
- **Smoothness:** the slice's own time runs at 1.1 to 6.5 times the observer's and never turns back. Higher orders gain a few tenths of an M and swing that rate. There is a real kink near 8 r_g, where the visible part of the second image changes.
- **Ramp:** outside 60 r_g D_l equals D_p exactly and no second map is made. From 60 to 30 r_g it moves to the fit along a smoothstep in ln r. The start is filmed in section 7; the 30 r_g end is continuous in value and slope but was not filmed.
- **Fit against implementation:** the two-pass emulation with this schedule and the renderer's full map agree to all printed digits. The schedule itself costs up to 0.011 in the second image's error against /01's per-state medians (0.136 against 0.125 at 0.75 r_g) and gains 0.03 at 14 r_g.

`fit/fit.json` holds the curve, its derivatives, residuals by order and the off-node checks.

## 4. The renderer path

`disk_delay = "later"`: a later crossing of the inner domain reads a map of its own, chosen per geometric crossing before any filtering. A first crossing that misses the disk still counts as a crossing. The other domains and first crossings are as in `pivot`.

| Storage | What is kept | Size |
| --- | --- | --- |
| `later` | response levels 1 and up of the usual 4096² map, as a 2048² chain | 42.7 MiB |
| `later-full` | level 0 too; the quality check | 170.7 MiB |

The second map is made first, with the generator's own field, response and mip textures, then copied; the first images' slice is made afterwards in the same textures. Kept levels are bit-equal to their source.

| Check | Result |
| --- | --- |
| **End to end in the shader** (launch direction to crossing, image number, radius, D, held slice, gradient; 6 radii, against float64 rays) | image number never wrong on 692,000 pixels; radius error at most 1.3 × 10⁻³ r_g in the median and 0.03 r_g anywhere; turn error at most 9 × 10⁻⁵ rad |
| **Right map** | chosen for every second crossing and for no first crossing |
| **Same-age null test** | bit-identical at 300, 14, 2 and 0.75 r_g. With the second map forced on at the same age, at most 0.4% per pixel inside (level 0 is missing) |
| **Any order, resumed** | five states again in reverse, and a fresh renderer: bit-identical |
| **Start of the ramp** | off at 60.010 r_g, on at 59.996; first difference between the two lookbacks 7 × 10⁻⁷ M |
| **Refused** | falls from beyond 300 r_g, compact disk, the O563 cover, other field reuse, another inclination |
| **Off paths** | global, phase and pivot compile without the new code; both freezes exact |

**Material at each sample's own emission time** (47–48 single rays per state, every domain set to that ray's own time; error over spread):

| Observer | First image, both methods | Second image, pivot | Second image, later |
| --- | --- | --- | --- |
| 14 r_g | 0.31 | 0.78 | **0.17** |
| 5 | 0.19 | 0.71 | **0.19** |
| 2 | 0.16 | 0.57 | **0.21** |
| 0.75 | 0.18 | 0.34 | **0.22** |

This check uses no ladder. It confirms the gain independently of the reference.

## 5. Results over the whole sphere

2048 × 1024, one shutter time. Error of the contrast (image over ring-mean image) against the ladder at 1 M, over the reference's own spread, weighted by solid angle × ring-mean light. Two unrelated patterns score 1.41.

| Observer | Whole disk: global | pivot | later | Inner disk, second image: share of light | pivot | later |
| --- | --- | --- | --- | --- | --- | --- |
| 300 r_g | 1.408 | 0.204 | 0.204 | – | – | – |
| 190 | 1.404 | 0.233 | 0.233 | – | – | – |
| 60 | 1.399 | 0.197 | 0.197 | – | – | – |
| 30 | 1.379 | 0.188 | 0.188 | 0.0% | 1.126 | 0.270 |
| 14 | 1.304 | 0.238 | 0.238 | 0.1 | 0.688 | 0.146 |
| 8 | 1.331 | 0.261 | 0.254 | 1.4 | 0.899 | 0.200 |
| 5 | 1.225 | 0.282 | **0.270** | 4.8 | 0.767 | **0.150** |
| 4 | 1.236 | 0.282 | 0.262 | 7.9 | 0.710 | 0.124 |
| 3 | 1.260 | 0.270 | **0.239** | 12.3 | 0.645 | **0.108** |
| 2 | 1.281 | 0.241 | **0.200** | 17.7 | 0.508 | **0.126** |
| 1.25 | 1.313 | 0.210 | **0.163** | 22.5 | 0.411 | **0.135** |
| 0.75 | 1.311 | 0.189 | **0.134** | 24.6 | 0.380 | **0.136** |
| Last frame | 1.311 | 0.189 | **0.134** | 24.8 | 0.380 | **0.137** |

- **/01's `orders` emulation is reproduced:** 0.2380, 0.2704, 0.2006 and 0.1323 at 14, 5, 2 and 0.75 r_g (then 0.2380, 0.2700, 0.2006, 0.1322).
- **By solid angle alone the whole-disk gain almost vanishes** (0.338 to 0.335 at 2 r_g), because second images are bright and narrow. The second-image rows gain the same by either weight.
- **Outer second images (17–51 r_g) improve a little too,** from 0.152 to 0.116 at 2 r_g, through the inner domain's share of the overlap. Mixed pixels go from 0.705 to 0.344 there.
- **First-image rows are identical** in `pivot` and `later`.
- **At the sphere's 2,048-pixel width `later` and `later-full` differ by at most 0.001** in the rows above.
- **What remains is the first image's age error** (0.28 at 5 r_g, 0.13 at 0.75). It is now the largest part nearly everywhere.

All rows, with both weights, coverage, bias and percentiles: `compare/linear.json`.

**On the display** (presentation B, 8-bit codes; rms over the second image, all radii):

| Observer | global | pivot | later | Whole disk, pivot → later |
| --- | --- | --- | --- | --- |
| 14 r_g | 11.6 | 7.1 | **1.8** | 5.51 → 5.51 |
| 5 | 15.5 | 7.0 | **1.6** | 5.41 → 5.29 |
| 2 | 10.4 | 4.0 | **1.2** | 2.41 → 2.17 |
| 0.75 | 4.3 | 1.0 | **0.5** | 0.99 → 0.91 |

These are the study's 8-bit presentation codes, not codes after the delivery conversion.

## 6. Native 8K density

640 × 480 patches of the 7680 × 3840 sphere, against a ladder at half the usual spacing (0.5 M). Inner second image, light-weighted error over spread:

| Patch | global | pivot | later | later-full | Reference spacing 1 M / 2 M |
| --- | --- | --- | --- | --- | --- |
| 5 r_g, over the shadow | 1.411 | 0.798 | **0.157** | 0.157 | 0.007 / 0.015 |
| 2 r_g, horizon | 1.511 | 0.629 | **0.114** | 0.114 | 0.003 / 0.010 |
| Last frame | 1.364 | 0.397 | **0.139** | 0.140 | 0.004 / 0.011 |
| 60 r_g, first image (control) | 1.417 | 0.437 | 0.437 | 0.437 | 0.012 / 0.032 |
| 14 r_g, D0/D1 transition (control) | 1.385 | 0.214 | 0.214 | 0.214 | 0.027 / 0.036 |

**The gain survives refinement.** It is 63 to 156 times the change from halving the reference's spacing.

**With the production shutter, 2 × 2 sampling and the boundary pass** (reference at 2 M):

| Patch | Error, pivot → later | Display rms, codes | Share over 10 codes | 99th percentile |
| --- | --- | --- | --- | --- |
| 5 r_g | 0.797 → **0.154** | 11.6 → **2.6** | 33.2 → **1.1%** | 34 → 10 |
| 2 r_g | 0.626 → **0.112** | 9.0 → **2.0** | 22.3 → **0.7%** | 28 → 9 |
| Last frame | 0.394 → **0.138** | 2.4 → **1.0** | 0.7 → **0.0%** | 9 → 5 |

- **Dropping level 0 costs nothing visible:** `later` and `later-full` differ by at most 0.0004 in error here, and by 0.004 on mixed edge pixels.
- **Brightness:** the second image's light in the patch moves from 0.966–0.990 of the reference's to 0.996–1.009.
- **By eye,** at normal brightness (`compare/native-*.png`): the streaks of `later` match the reference one for one. `pivot` shows equally plausible streaks in other places. I could not tell them apart in the whole-sphere views.

`compare/horizon-crop.npz` holds 96 × 96 of these pixels without loss. The bundle's README gives the six lines that recompute its figures: global 1.588, pivot 0.647, later 0.081.

## 7. In motion

Consecutive 60 fps film frames, whole sphere at 2048 × 1024, with each frame's own sky, ring-mean image and full surroundings for glare.

| Clip | Frames | Sampling | Covers |
| --- | --- | --- | --- |
| `horizon` | 24,950–24,999 | one shutter time | 2.015 → 1.986 r_g |
| `end` | 26,946–26,999 | one shutter time | to the last frame |
| `switch` | 8,318–8,347 | production | the second map switching on at 60 r_g |
| `transition` | 19,806–19,943 (2.3 s) | production | 4 → 8 → 16 shutter samples (frames 19,813 and 19,873) and the hold at 5 r_g (19,933) |

**At the horizon,** steady pixels of the second image (1,953 pixels, 19% of it; at least 2 pixels from an edge):

| | global | pivot | later |
| --- | --- | --- | --- |
| Error over spread | 1.28 | 0.55 | **0.075** |
| Worst / best frame | 1.39 / 1.22 | 0.60 / 0.49 | 0.090 / 0.063 |
| Signed bias | −0.054 | −0.035 | 0.002 |
| Rms of the time mean | 0.98 | 0.47 | 0.064 |
| Frame changes, correlation with the reference's | 0.19 | 0.82 | **0.99** |
| First / second difference of the error (reference's own 0.077 / 0.050) | 0.100 / 0.073 | 0.046 / 0.051 | 0.013 / 0.020 |

**Edge-inclusive, every disk pixel,** per-frame means:

| Clip | Linear rms over mean disk light, pivot → later | Display rms, second image | Worst frame, whole disk |
| --- | --- | --- | --- |
| `horizon` | 0.122 → 0.094 | 4.0 → 1.2 codes | 2.40 → 2.15 codes |
| `end` | 0.060 → 0.038 | 1.0 → 0.5 | 1.00 → 0.92 |

- **No switch is visible.** At 60 r_g the two methods differ by at most 0.8 of a code in any pixel of any frame. In `transition` the largest frame-to-frame change of the picture is 0.43 codes rms, between ordinary frames, for both methods; nothing stands out at either sampling change or at 5 r_g.
- **First images are identical in both methods,** on every steady pixel of every stored frame.
- **With production sampling on pairs of frames** at both sampling changes, at the horizon and at the end, errors equal the one-shutter-time errors within 0.003, in contrast and in codes (`compare/windows.json`).
- **At the end** the second image is too narrow at this size for a steady-pixel figure; the native patch above and the edge-inclusive row serve instead.
- **Near the hole the film is almost still:** these clips cover 0.01 to 0.17 M. The gain is in which pattern is shown, not in how it moves.

## 8. Cost

7680 × 3840, complete production sampling, one process per configuration, matched stored frames, one warm-up frame, mean of two warm frames including readback. Repeats agree within 0.6 s.

| r_g | I8 | pivot | later | later-full | later against pivot |
| --- | --- | --- | --- | --- | --- |
| 299 | 8.95 s | 9.13 | 9.15 | 9.21 | +0.2% |
| 60.5 | 8.02 | 8.57 | 8.55 | 8.60 | −0.1 |
| 45 | 8.20 | 8.78 | 9.92 | 10.08 | +13.0 |
| 14 | 9.69 | 10.27 | 11.39 | 11.54 | +10.9 |
| 5.2 | 14.07 | 14.67 | 15.81 | 15.94 | +7.8 |
| 5.03 | 40.32 | 42.30 | 46.90 | 47.24 | +10.9 |
| 4.97 | 40.89 | 42.80 | 47.43 | 47.68 | +10.8 |
| 2 | 47.83 | 49.39 | 53.90 | 53.99 | +9.1 |
| 0.76 | 52.46 | 53.56 | 58.41 | 58.38 | +9.1 |
| **Film, rendering (projected)** | 143.6 h | 149.5 | **162.2** | 163.1 | **+12.8 h** |
| **Film, all stages (projected)** | 205.3 h | 211.2 | **224.0** | 224.8 | **+6.0%** |

With each stage ended by glFinish, the second map takes 1.1 s a frame outside 5 r_g and 4.4 s inside, 0.14 s for each of its 8 or 32 updates. Scene rays cost the same.

| Memory | I8 | pivot | later | later-full |
| --- | --- | --- | --- | --- |
| Card after the first map / after the second (MiB) | – | – | 2,859 / 2,919 | 2,859 / 2,987 |
| Card, peak | 3,893 | 3,893 | 3,903 | 3,878 |
| Margin of 4,096 | 203 | 203 | **193** | 218 |
| Driver evictions during the run | 72 | 72 | 5 | 267 |
| System commit, before / peak (GiB) | 17.1 / 22.6 | 17.1 / 22.6 | 17.1 / 22.7 | 17.0 / 22.6 |

- **The margin did not shrink,** and later frames ran at steady times in two separate processes. I still read "193 MiB" with care: the driver fills the card and evicts even for I8, so a whole-card peak is not a measure of free memory. The eviction count is better evidence, and `later` had the fewest.
- **`later-full` evicts most** and gains nothing. It is not a candidate.
- **Finer sampling explains the lower margins than in /01** (334–366 MiB, sampled about once a second).

## 9. Tests

| Check (final sources; RTX 3050 by `GL_RENDERER`) | Result |
| --- | --- |
| CPU suite | **254 passed**, 76 skipped (the GL tests) |
| Conventional full GL suite (one process) | **330 passed** (313 + 17 for this work) |
| Process-isolated GL suite | **330 passed**, every exit 0, no native crashes |
| Freezes: `pivot` (`science02`), I8 (`science01`), JOURNEY-01/04, 03, 02, 01, TEMPORAL-01/03, 02, 01 | all 9 **exact** |
| Off and `pivot` programs | no trace of the second map; digests unchanged |

Nothing was left unrun, and no old expected output was refreshed.

- **Files that ran:** hashed before the run (`regression/sources.txt`) and unchanged after it (`sources-after.txt`). The bundle holds these files and a patch against `1912740`; its builder applies the patch to a clean export and compares every file.
- **Warnings:** the same six deprecation notices from NumPy and PyGLM.
- **Memory:** the conventional GL suite is at the edge on this machine. Sampled commit peaked at 32.6 GiB, above the usual 31.5 GiB limit; it passed because Windows enlarged the page file to 33.6 GiB for a while. Free physical memory fell to 0.06 GiB during one of the older freezes. The isolated suite is the safer routine check (`regression/memory.csv`).

### Mistakes recorded

- **The first curve** used the mean lookback. It lay 1 M too old near the end and kept a third less of the gain there; higher orders even ran time backwards. Its logs are in `first-fit/`; every study was repeated with the final curve.
- **/01's analysis:** the unheld fit in survey columns, two rays of four, and arrays appended under an old manifest, as the review found.
- **A first end-to-end check** compared nothing, because the probe's values passed through the exposure.
- **A first window metric** divided production edge pixels by a one-sample ring-mean image and reported a frame error of 0.53 at the end, from a few pixels with almost no light. It now uses steady pixels, weighted by light (0.007); display codes cover the edges.
- **A first re-measurement** was started with the wrong Python and stopped at once; the results above are from the run that completed.

### Limits

- The curve belongs to this camera, inclination and fall.
- Reference ladders at production sampling and in motion use 2 M spacing (error about 0.01–0.02).
- The dense reference covers the horizon and end clips. `transition` compares the two methods with each other, with the reference on two pairs of frames.
- Two pixels from an edge is a lenient meaning of "steady" for the second image.
- Same GPU and driver for bit-exact statements. No headset, no delivery encoding, no production render.

**To restore:** nothing to do; `disk_delay` is off by default and `pivot` is unchanged. `git checkout 1912740 -- cosmic_engine` removes the code.

## 10. Recommendation

**Take `later` as the working benchmark for I9, opt-in, in no preset.** Against the brief's criteria:

| Criterion | Finding |
| --- | --- |
| Survives a finer reference | yes; the gain is at least 63 times the reference's change |
| Survives real shutter and boundary sampling | yes, unchanged |
| Improves visible details | yes at 8K density, in the second image; not noticeable in a whole view |
| Preserves the first image | yes, identical |
| Fits repeatably | yes; peak within 11 MiB of I8's, steady times |
| Time | +12.8 h, +6% of the film |

The reasonable case against it is the time: 13 hours for something an audience is unlikely to notice. I favour it because it removes a known error from an image that holds a quarter to two fifths of the disk's light in the film's last half minute.

**An idea to test before any production use:** inside 5 r_g the material barely moves within one shutter, yet both maps are made again for every shutter sample. Holding them for a whole frame could save more time than the second map costs. Not measured.

**For the reviewer to decide:** `later` or `pivot` for a future I9 preset. I have made none.

**Still open in I9:** thickness and occultation; `C200` against `O563`; thermal and spectral assumptions; morphology; absolute brightness; sky gain; interior interpretation; the first image's remaining age error. **I10:** convergence of stars, narrow and third images, texture residue, the 52 and 156 r_g troughs. **I11:** headset checks and delivery.
