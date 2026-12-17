# SCIENCE-01 / 03 — Keep the older inner disk, make each field once

**Status:** delivered for independent review (2026-12-18). Branch `science-01-iteration-03` from `d145a22` (the completed SCIENCE-01/02). **I9 stays open.** Defaults, presets, shaders and masters are unchanged; both new settings are off unless asked for.

## Summary

- **Yes.** The renderer made every disk field twice per frame. Making each one once gives the same picture, bit for bit, in every comparison: whole frames at 2048 and at 7680 pixels, with 4, 8 and 16 shutter samples.
- **The 12.8-hour premium is gone, and more.** With the older inner disk (`later`), the projected film falls from 161.2 to **133.5 hours** of rendering. That is 27.7 h less than `later` as it was and 15.6 h less than `pivot` as it is.
- **The comparison with `pivot` needs a caveat.** `pivot` makes its fields twice too. Given the same change it would, by my estimate, take about 128 h, so `later` would still cost roughly 6 h more like for like. I did not build or test that.
- **Memory improved by much more than I expected.** One accumulation buffer instead of three saves 900 MiB. The card's peak falls from 3,903 to **3,099 MiB**, the margin grows from 193 to **997 MiB**, and the driver evicted nothing.
- **Recommendation:** use both settings together (`boundary_schedule = "fused"`, `boundary_buffers = "shared"`) for `later` work, still opt-in (section 7).
- **Two statements of /02 are corrected** (section 1). First images are not strictly identical in `pivot` and `later`: 4 to 25 pixels differ at five distances. And the disk's applied clock briefly runs *slower* than the observer's, at 0.959 of its rate near 40 r_g.

| Mode | Schedule | Buffers | Result against the frozen path | 8K frame at the horizon | Card, peak |
| --- | --- | --- | --- | --- | --- |
| `separate` (the original) | fields made twice | three | – | 53.6 s | 3,903 MiB |
| `schedule` | **made once** | three | exact | 45.3 | 3,903 |
| `buffer` | made twice | **one** | exact | 53.5 | 3,099 |
| `combined` | **made once** | **one** | exact | **45.0** | **3,099** |

## 1. The control, and corrections to /02

The control is the I8-DEV preset with only `disk_delay = "later"`, frozen from the untouched engine before any change (`freeze/later.json`): digest `a9f550a50c76558c` at 7680 × 3840 and `87b92e7ad40f16fc` at 2048 × 1024. It holds 16 stored frames at 2K and 3 at 8K. I8-DEV `4a4cbab99b62a68f` and `pivot` `c8be4a441dda27e5` are as before. /02's study configuration (`93f0191263ff4116`) differs from this control in one field only, its name (I7-DEV for I8-DEV), so its numbers apply.

/02 is left intact. Its corrections:

| /02 said | Corrected |
| --- | --- |
| First images are identical in `pivot` and `later`; "does not change at all" | Nearly. See the next table |
| The slice's own time runs at 1.1 to 6.5 times the observer's | That is the *fitted* curve. The *applied* one runs at 0.959 to 6.46 |
| Second images hold 24.8% of the disk's light at the horizon | Right for the ring-mean disk only. See the light table below |

### First images

"Inner disk, first image" in /02 means pixels whose four rays all hit the disk first at 6–17 r_g.

| Observer | Pixels in the group | Pixels that differ | Change of the score: light / solid angle | Direct difference `later` − `pivot`: light / solid angle |
| --- | --- | --- | --- | --- |
| 300, 190, 60 r_g | 386 to 8,345 | 0 | 0 | 0 |
| 40 | 18,583 | 4 | +8.3e-8 / +2.8e-7 | 1.5e-4 / 3.9e-4 |
| 30 | 34,812 | 5 | −1.1e-6 / −4.4e-5 | 5.9e-4 / 3.2e-3 |
| 20 | 105,794 | 7 | −9.4e-7 / −2.5e-5 | 8.9e-4 / 4.1e-3 |
| 14 | 370,160 | 9 | −2.2e-7 / −5.7e-6 | 3.6e-4 / 2.3e-3 |
| 8 | 730,586 | 25 | −3.7e-7 / −5.6e-6 | 4.7e-4 / 1.8e-3 |
| 5 and nearer | 38,694 to 597,645 | 0 | 0 | 0 |

Scores and differences are rms over the reference's spread. The reviewer's two figures at 30 r_g are reproduced.

- **Cause: real second-image light on a shared pixel.** Every differing pixel lies at the disk's inner rim (mean radius 6–7 r_g) beside another crossing. The renderer shades a footprint wider than the four rays used to sort pixels. There, part of that footprint sees the second image, which correctly uses the other map.
- **Not a leak, an overlap effect or rounding.** At these five distances the pixels that differ are exactly those containing such light. No pixel without it differs.
- **Two traced pixels.** At 30 r_g, pixel (1066, 532) holds 38% second-image light; its contrast moves from 1.81 to 1.98, and the reference has 2.26. At 8 r_g, pixel (983, 646) is almost all second image and moves from 1.11 to 1.37, against 1.38.
- **Size:** the misplaced light is 1 to 5 millionths of the group's.

### Fitted and applied lookback

Between 60 and 30 r_g the map moves from the first image's lookback to the fitted second-image median along a smoothstep in log radius.

| Observer (r_g) | Fitted median (M) | Applied (M) | Smoothstep | Rate of the disk's time per observer time |
| --- | --- | --- | --- | --- |
| 60 | 107.77 | 79.34 | 0 | 1.229 |
| 50 | 95.38 | 71.50 | 0.171 | 1.066 |
| **45** | **89.00** | **70.80** | 0.374 | 0.994 |
| **40.05** | – | – | – | **0.959, the minimum** |
| 35 | 75.66 | 71.89 | 0.874 | 1.029 |
| 30 | 68.58 | 68.58 | 1 | 1.375 |
| 5 | 23.74 | 23.74 | 1 | 2.400 |
| 2 | 17.16 | 17.16 | 1 | 3.228 |
| 0.75 | 13.94 | 13.94 | 1 | 6.464, the maximum |

- **The material never runs backwards.** The rate 1 + √(2/r) dD_l/dr stays positive everywhere.
- **Both joins are smooth.** At 60 and 30 r_g the value jumps by less than 3 × 10⁻⁹ M and the rate agrees from both sides (1.22893 and 1.37499).
- **The fields that are reused behave differently.** Within one shutter sample they stand still (rate 0); from one to the next they step at the continuous rate. Holding them misplaces the material's age by at most 0.03 M at 190 r_g and 0.00003 M at the horizon.

### Light in second images

Share of the disk's light, weighted by solid angle, one exposure time, 2048 × 1024. The denominator is the light of crossings 1 to 4 in the same rendering. "Inner" is the part from the inner domain, the only part `later` changes.

| Observer | Ring-mean disk | of which inner | `pivot` material | of which inner | `later` material (new) | of which inner |
| --- | --- | --- | --- | --- | --- | --- |
| 14 r_g | 0.22% | 0.17 | 0.23% | 0.18 | 0.24% | 0.19 |
| 5 | 6.67 | 4.93 | 7.65 | 5.79 | 7.79 | 5.94 |
| 2, horizon | **24.79** | 18.91 | **25.30** | **19.47** | **25.78** | 19.98 |
| 0.75 | 39.05 | 30.33 | 39.27 | 30.71 | 39.63 | 31.12 |

The four orders recombine to the whole picture's light within 5 × 10⁻⁵. Single pixels near the critical curve miss up to 12% of the peak, because fifth and later crossings are not in the sum.

## 2. What the renderer did

A frame is drawn at n = 4, 8 or 16 shutter times, then a thin band around the critical curve is drawn again at 32 times. That second loop uses the n fields of the first. I instrumented the untouched engine (`live/separate-1024.json`); tracing changed no pixel.

- **Premise 1 holds.** The boundary loop asks for exactly the main loop's field times, in the same order, after the main loop has overwritten them. So each is made twice.
- **Premise 2 holds.** The geometric mask needs only the shutter's end points, the camera and the image size. It can be drawn before the first scene draw.
- **Each boundary time keeps its own observer.** Its radius is within 6 × 10⁻⁸ r_g and its remaining lookback within 8 × 10⁻⁶ M of the direct calculation.

## 3. What was changed

Only `cosmic_engine/offline.py` changed; no shader did.

- **`boundary_schedule = "fused"`:** after drawing a shutter time, the renderer draws its 8, 4 or 2 boundary times at once, while its fields are still in place. Each still sets its own camera, observer and remaining rotation.
- **`boundary_buffers = "shared"`:** both kinds of sample go into one accumulation. The mask's depth sends main samples to pixels outside the band and boundary samples to pixels inside. The refined and composite targets, two RGBA32F textures of 450 MiB each at 8K, are never allocated.
- **Order within each pixel is unchanged,** and so are weights, offsets, precision, bands, synchronisation and watchdog limits.
- **Anything unproven is refused by name** before a window opens: other delays or projections, the range and hybrid masks, exact boundary fields, adaptive reuse, a closed shutter, other totals, and the two-pass O563 cover.
- **A frame that fails halfway** leaves no masked target, depth test or half-made field behind.
- **Digests:** unchanged when off. Each mode has its own, so cached frames of one are never taken for another's.

Counts for one warm frame, `separate` → `combined`:

| Shutter times | Generations of each outer field (D1–D3) | Inner fields (both maps) | Compact copies | Bindings | Scene draws, main + boundary |
| --- | --- | --- | --- | --- | --- |
| 4, outside 60 r_g | 8 → **4** | 8 → 4 | 0 | 36 | 16 + 128 |
| 4, inside | 8 → 4 | 16 → 8 | 8 → 4 | 36 | 16 + 128 |
| 8 | 16 → 8 | 32 → 16 | 16 → 8 | 40 | 32 + 128 |
| 16 | 32 → **16** | 64 → 32 | 32 → **16** | 48 | 64 + 128 |
| 4, shutter crossing 60 (two cases) | 8 → 4 | 12 → 6, 14 → 7 | 4 → 2, 6 → 3 | 36 | 16 + 128 |

No stored frame's shutter actually crosses 60 r_g; those two cases are made-up times between frames 8,331 and 8,332. They are in the 60 r_g window of section 4 too.

## 4. Is it the same picture?

Three SHA-256 hashes per frame: the linear light before display (raw RGBA32F), the mask, and the final 16-bit pixels. Same card and driver. **Nothing differed anywhere.**

| Comparison with the original path | Frames | Modes | Result |
| --- | --- | --- | --- |
| 7680 × 3840 against the freeze: 19,812 (4 samples), 19,813 (8), 24,975 (16, horizon) | 3 | all four | **exact** |
| 7680 × 3840, every frame timed in section 5 | 10 places, repeated | `separate`, `combined`; 3 places for the single changes | **exact** |
| 2048 × 1024 against the freeze | 16 | all four | **exact** |
| The same frames in reverse order | 16 | `schedule`, `combined` | **exact** |
| Contiguous windows, 2048 × 1024: 60 r_g, 30, 4→8 samples, 8→16, the 5 r_g hold, both ends of the film | 45 exposures | all four | **exact** |
| Export stopped and resumed across 60 r_g and across 19,873 (512 wide) | 2 × 4 | all four | **exact** PNG files; another mode's frames not reused |

- **The 16 frozen frames:** 0, 1, 3,542, 8,331/8,332 (60 r_g), 11,143/11,144 (30), 14,452, 19,812/19,813, 19,872/19,873, 19,932/19,933 (the hold), 24,975 and 26,999. The pairs were found from the renderer's own timeline, one on each side of each event.
- **Shifted shutters:** frame 0 is the only stored frame whose shutter is moved (by 1/240 s). The 450 s endpoint, a diagnostic and not a stored frame, has the other; it is in the "ends" window.
- **Pictures:** `images/` has the same 640 × 480 crop of the horizon frame by both paths, across the mask's edge, their difference × 65,535 (black) and the mask.

## 5. Time

7680 × 3840, complete production sampling, elapsed time with readback, one process at a time with nothing else on the card. Order of runs: pivot, separate, combined, schedule, buffer, combined, separate, pivot. Each run draws a warm-up frame, then four frames at every place, of which the first is discarded. Median [range] over the six frames of two runs, in seconds:

| r_g (samples) | `pivot` | `later`, separate | `later`, combined | Combined against separate |
| --- | --- | --- | --- | --- |
| 299 (4) | 9.08 [9.06–9.16] | 9.05 [9.03–9.07] | **7.48** [7.47–7.50] | −17% |
| 60.5 (4) | 8.51 [8.45–8.57] | 8.49 [8.42–8.56] | **6.87** [6.87–6.89] | −19 |
| 45 (4) | 8.69 [8.68–8.70] | 9.83 [9.80–9.91] | **7.63** [7.62–7.66] | −22 |
| 14 (4) | 10.23 [10.18–10.25] | 11.30 [11.24–11.34] | **9.16** [9.10–9.22] | −19 |
| 5.2 (4) | 14.59 [14.50–14.71] | 15.69 [15.60–15.73] | **13.54** [13.38–13.56] | −14 |
| 5.07 (8) | 23.80 [23.61–24.71] | 25.94 [25.79–26.26] | **21.65** [21.43–21.70] | −17 |
| 5.03 (16) | 42.33 [42.20–42.50] | 46.83 [46.69–46.96] | **38.19** [38.07–38.29] | −18 |
| 4.97 (16) | 42.82 [42.67–43.83] | 47.28 [47.22–47.56] | **38.62** [38.59–38.68] | −18 |
| 2 (16) | 49.39 [49.07–49.84] | 53.57 [53.44–54.09] | **45.02** [44.91–45.15] | −16 |
| 0.76 (16) | 53.63 [53.39–55.11] | 57.91 [57.82–58.02] | **49.36** [49.30–49.44] | −15 |

- **All of the saving comes from the schedule.** Schedule alone gives 7.65, 21.71 and 45.33 s at 45, 5.07 and 2 r_g; the buffer alone gives 9.78, 25.94 and 53.48 s, as slow as the original.
- **Stages, each ended by glFinish:** remaking the fields in the boundary pass took 1.5 to 2.1 s at 4 samples and 8.4 s at 16. It now takes 0.01 s. Scene drawing, boundary drawing, display and readback are unchanged.
- **Start-up** is 17 s in every mode.

### The film

27,000 frames. Seconds per frame are interpolated in log radius within each group, as in /02. "Low" and "high" put every place at its fastest or slowest frame.

| Frames | Number | `pivot` | `later`, separate | `later`, combined |
| --- | --- | --- | --- | --- |
| 4 samples, outside 60 r_g | 8,332 | 20.5 h | 20.4 | 16.7 |
| 4 samples, inside | 11,481 | 34.5 | 38.0 | 31.1 |
| 8 samples | 60 | 0.4 | 0.4 | 0.4 |
| 16 samples | 7,127 | 93.8 | 102.3 | 85.3 |
| **Rendering, median** | 27,000 | **149.2** | **161.2** | **133.5** |
| Low – high | | 148.4–151.1 | 160.7–162.2 | 133.1–133.9 |
| **All stages** (+61.7 h, not measured again) | | 210.9 | 222.9 | **195.3** |

| Extra rendering hours over `pivot` as it is | |
| --- | --- |
| `later` as projected in /02 | +12.8 h |
| `later`, same path, measured again here | +12.0 |
| **`later`, combined** | **−15.6** |

**None of the premium remains against today's `pivot`.** Against a `pivot` that also made its fields once, about 6 h would remain. Two routes agree: /02's stage times for `pivot` (1.5 s a frame at 4 samples, 6.4 s at 16) give it about 21 h to save; and the second map itself, at 0.14 s each, adds about 6 h over the film.

These are projections from ten places. No long run was made, and days of rendering can be slowed by heat or other programs, which this does not include.

## 6. Memory

| MiB unless noted | `pivot` | `later`, separate | `later`, combined |
| --- | --- | --- | --- |
| Textures allocated by the renderer | 3,682 | 3,714 | **2,814** |
| of which boundary targets | 1,041 | 1,041 | **141** |
| Card in use before → after the boundary targets | 2,859 → 3,860–3,892 | 2,919 → 3,860 | 2,919 → **3,056** |
| **Card, peak** (two runs) | 3,893 / 3,861 | 3,903 / 3,903 | **3,099 / 3,099** |
| **Margin of 4,096** | 203 / 235 | 193 / 193 | **997 / 997** |
| Driver's own "available", start → end | 1,462 → 232–264 | 1,209–1,334 → 221 | 1,366–1,398 → **1,057** |
| Evictions during the run (MiB moved) | 86–87 (2,750) | 5–6 (160–216) | **0** |
| Process commit, peak | 6.40 GiB | 6.44 | **5.55** |
| System commit, start / peak of 31.5 GiB | 18.2–18.5 / 24.3–24.7 | 18.2–18.3 / 24.3 | 18.3–18.4 / **23.4** |
| Physical memory free, lowest | 3.2–3.9 GiB | 3.6–3.9 | 3.8–4.0 |

- **Allocation and use agree.** 900 MiB less was allocated and 804 less was in use. The rest is the driver: with the old targets it was already at its limit and moving textures out.
- **`schedule` alone does not help memory:** 3,903 MiB, 4 evictions. **`buffer` alone does:** 3,099 and none.
- **No stalls.** The slowest timed frame was 2% above its median. Paging itself was not counted; commit stayed 6.8 GiB below its limit and the limit did not grow. Windows logged no display-driver reset or memory warning.
- **What the margin means.** With nothing evicted and the driver reporting 1,057 MiB still free, 997 MiB is the first margin in this series I would call real. In /02 I called the eviction count the better evidence; on its own it is not, since `later` then had few evictions and almost no room.

## 7. Recommendation

1. **Use `combined` for all `later` work:** `boundary_schedule = "fused"` with `boundary_buffers = "shared"`. It is the fastest path tested, every comparison is exact, and it leaves about 1 GiB free on the card.
2. **Keep it opt-in until this review is done.** A future I9 preset could then include it with `later`.
3. **Cost is no longer a reason to prefer `pivot`.** It remains a valid fallback and is untouched.

**To restore:** leave both settings at `"separate"`, the default. To remove the code: `git checkout d145a22 -- cosmic_engine`.

## 8. Tests

| Check (final sources; RTX 3050 by `GL_RENDERER`) | Result |
| --- | --- |
| CPU suite | **258 passed**, 82 skipped (the GL tests) |
| Process-isolated GL suite (every test file in its own process) | **340 passed** (330 + 10 new), every exit 0, no native crashes |
| Conventional GL suite (one process) | **not run:** 13.4 GiB of commit was free and this suite used 16.7 GiB in /02. Every one of its tests ran in the isolated suite. System commit peaked at 28.1 of 31.5 GiB during the regression |
| Freezes: `later` (new), `pivot`, I8, JOURNEY-01/04, 03, 02, 01, TEMPORAL-01/03, 02, 01 | all 10 **exact** |
| Sources before and after the study runs, and before and after this regression | unchanged (`study-sources-after.txt`, `regression/sources-after.txt`) |

The ten new tests (`tests/test_science03.py`) also cover empty, thin, full and moving masks; light from 10⁻⁶ to 10⁹; the number of samples reaching each pixel (4n outside the band, 128 inside); crossing 60 r_g in either order, repeated and restarted; recovery from a frame broken at three different points; and every refusal.

**Problems on the way, all in my own tools:** the tracer stopped on an unset uniform; the new GL tests twice ran out of time until they used smaller fields; one equality batch outlived its 10-minute limit and finished in the background. None changed a result.

## 9. Limits

- **One card, one driver** (RTX 3050 Laptop 4 GB, 576.28). Bitwise equality is not promised elsewhere; the freeze can be checked with `tools/science03_freeze.py verify`.
- **Supported case only:** the I8 journey with `later`. `pivot` and I8 could use the same idea but are refused.
- **At 8K, 3 frames were compared with the freeze and 10 with the original path run beside it.** The contiguous windows are at 2K.
- **Nothing scientific improved here.** The model, its fits and its remaining errors are those of /02.
- **Nothing was viewed in a headset,** and no film was rendered.

## 10. Still open

- **Next science question:** the disk's thickness and what it hides, with a fair C200 / O563 comparison. The O563 cover needs the two-pass lens mode, which these settings refuse; that comparison needs compatible controls first.
- **I9 also keeps open:** the first image's age error, thermal and spectral assumptions, morphology, absolute brightness, sky gain, and the interior's interpretation.
- **Later:** I10 convergence; I11 headset and delivery.
