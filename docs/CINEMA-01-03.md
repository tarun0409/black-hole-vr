# CINEMA-01 / 03 — Final cinematic consolidation and playback validation

**Status:** delivered for independent review (2026-12-11). Branch `cinema-01-iteration-03` from `f9d46e0`. Presentation only: scene-linear radiance, all earlier configurations and the interactive default are unchanged. New: the preset **`I6-REF`**, separately chosen delivery transforms, removal of invalid light before the glare, and playback test files.

Artifacts: `renders/refinements/CINEMA-01/03/`; bundle `independent-review.zip`. **No headset feedback has been received. Nothing was viewed in a headset or uploaded.**

## Summary

| Question | Answer |
| --- | --- |
| Is the R1 curve sound? | Yes. Continuous, rising in luminance for all 400 colours tested, and the GPU matches the definition. One slope step, at 3% light, is worth at most 1.3 ten-bit codes. Kept unchanged. |
| Does any pixel reach white? | Yes, despite the soft limit: a neutral light above 3.1 rounds to 255 in 8 bits. In the film's frames that is at most 6 pixels in 100,000, stars and none of the disk. |
| How should SDR be mastered? | By inverting the assumed display. The BT.709 camera curve would add a contrast exponent of 1.25 on top of R1's 1.15. |
| Which delivery code? | Provisionally the present one (sRGB code, BT.709 tag). A 1/2.2 code has the smallest worst case; the headset test should decide. |
| What will a Quest show? | Meta says its LCD headsets do not separate levels below 13 of 255. **73–80% of the sky's area is below that**, holding 1–28% of the sky's light. |
| Was 8-bit rounding the cause of the extra variation? | Yes, for the disk. 10 bits remove most of it, until compression adds its own, which is larger. |
| Can invalid light still do harm? | No. It is removed before the glare; valid out-of-gamut colours are untouched. |
| Does the glare buffer clip? | Not in the film: at most 1.5% of the limit. The five-million case **does** still clip at headroom 64 in 4K, as suspected. |
| Recommendation | Close I6's architecture. Keep look and delivery provisional until the headset test. |

## 1. Freeze (section 3)

`tools/cinema03_control.py`: 68 hashes, recorded with the untouched CINEMA-01/02 engine and reproduced with this one. Four film states at 1024 × 512, one sample:
- `I6-DEV`, `I6-R1`, R1 without glare, at 3% and at 4.5%, and with the 2.2 code, each in 8 and 10 bits;
- the artistic warm disk from separately rendered light;
- the 8- and 10-bit video paths (decoded samples).

The record (`tools/data/cinema02_freeze/cinema02.json`) holds every parameter, the sources' hashes, and full-preset digests kept apart from the reduced-size one.

## 2. The tone curve (section 4)

**Definition.** For linear light after glare, exposure and white balance, with luminance Y and largest channel P:

1. **Gamut:** if a channel is negative, move toward neutral at constant Y until it is zero. Y ≤ 0 gives black.
2. **Weighting:** x = Y^0.8 P^0.2.
3. **Contrast** (artistic, not a headset calibration): above x = 0.03, x → x (x/0.03)^0.15.
4. **Extended Reinhard**, white W = 2: m = x (1 + x/W²) / (1 + x).
5. **Soft shoulder:** above 0.65, m → 0.65 + 0.35 (1 − e^(−(m − 0.65)/0.35)).
6. The colour is scaled by m/x, keeping its hue.
7. **Highlight desaturation:** the largest channel's distance from Y shrinks by 35% × smoothstep(0.6, 1).
8. **Channel limit:** above 0.8, the largest channel eases to 1 in the same way, by losing saturation at constant Y.
9. **Output:** clamp to 0–1, delivery code, dither of ± half a step, rounding.

**Joints** (neutral light, float64; `tone.json`). The slope is the local contrast, d log(out) / d log(in).

| Joint | Displayed light | Value jump | Slope below → above |
| --- | --- | --- | --- |
| Contrast starts | 2.9% | 0 | **0.978 → 1.125** |
| Shoulder starts | 65% | 0 | 0.799 → 0.799 |
| Desaturation starts | 60% | 0 | 0.811 → 0.811 |
| Channel limit starts | 80% | 0 | 0.467 → 0.466 |

- **Value** is continuous everywhere. The slope is continuous everywhere except where contrast starts, by design. Spreading that step over one stop would change the output by at most 1.3 ten-bit codes. Not worth breaking the accepted curve.
- **Rising:** luminance never falls with brightness, for 400 random colours over ten decades. A single channel can fall, because highlights lose saturation: by more than one 8-bit code in 18 of the 400 colours and at most 2.8 codes, only for extremely pure ones. Disk and star colours: none.
- **GPU against definition:** within 2.2 × 10⁻⁶.

**White is reachable after rounding.** Mathematically the curve only approaches 1. In finite numbers it arrives:

| Neutral light reads pure white from | 8 bits | 10 bits | float32 |
| --- | --- | --- | --- |
| Luminance before the curve | 3.1 | 3.9 | 9.5 |

Blue-white disk light behaves differently: however bright, its largest channel stays at or below 98%, because only 35% of the saturation is removed.

| 4K frames | Film start | 14 r_g | Photon sphere | Horizon | Film end |
| --- | --- | --- | --- | --- | --- |
| Pixels with a channel at 255 | 0.00008% | 0.0002% | 0.0001% | 0.006% | 0.006% |
| Of the disk's pixels | 0 | 0 | 0 | 0 | 0 |

CINEMA-01/02's "0.13% of the disk at the limit" counted codes of 254 and above, from a study run with 6% glare and another disk mask. With R1's final values and this mask it is 0 as well.

## 3. Mastering for SDR (sections 7, 8)

**Three different things.** An *OETF* turns scene light into a code (a camera). An *EOTF* turns a code into light (a display). Their product is the *end-to-end response*. Our picture is already display light, so the correct code is the **inverse of the assumed display's EOTF**, and no camera curve belongs in it.

**What the sources say** (read for this report):
- **BT.709-6** defines the camera curve, primaries, matrix and levels (16–235, 64–940). Its own note says that in production the encoding is adjusted so the picture looks right on a BT.1886 monitor.
- **BT.1886** defines that monitor: L = a (V + b)^2.4, with a and b set by the display's white and black. With zero black it is a pure 2.4 power. Its appendix uses 100 cd/m² as reference white.
- **sRGB** is a piecewise curve close to a 2.2 power, intended for a dim room with some glare.
- **YouTube** recommends BT.709 throughout, and converts an sRGB transfer label to BT.709.
- **Meta's mastering guide** gives no transfer curve for any headset. It says white is typically 100 cd/m² and that LCD headsets do not separate levels "below 13 out of 255", which it equates to 0.0015 linear.

**A clue, not a measurement.** 13/255 is 0.0014 on a 2.2 display, 0.0040 on an sRGB one and 0.0008 on a 2.4 one. Meta's two numbers agree only for a power near 2.2. That hints at a 2.2 response; it does not establish the Quest 3's.

**The mistake avoided.** The camera curve followed by a BT.1886 display gives an end-to-end exponent of 1.25 from 18% to white, and more in the shadows. With R1's 1.15, highlights would get about 1.44. A faint 1% would be shown at 0.06%.

### The four paths

All: BT.709 primaries and matrix, limited range, 4:2:0, left-sited chroma, 8 or 10 bits, fixed dither. Defined in `cosmic_engine/delivery.py`, chosen with `delivery=`, independent of the look.

| | Name | Code | Transfer tag | Exact on |
| --- | --- | --- | --- | --- |
| A | `srgb` | sRGB curve | sRGB | an sRGB monitor, through a player that reads tags |
| B | `bt1886` | 1/2.4 power | BT.709 | a BT.1886 display, white 100, black 0 cd/m² |
| C | `power22` | 1/2.2 power | BT.709 | a 2.2 display |
| D | `srgb-bt709` (**current**) | sRGB curve | BT.709 | an sRGB display, through a player that shows BT.709 video as sRGB |

**A and D are the same signal**; only the label differs (tested: identical samples). One comparison serves both.

**Error in stops on each display** (`paths.json`):

| Code | Display | 0.1% | 0.2% | 1% | 5% | 18% | Midtone contrast |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A, D | sRGB | 0 | 0 | 0 | 0 | 0 | 1.00 |
| | 2.2 | −3.8 | −2.6 | −0.7 | −0.1 | 0 | 1.04 |
| | 2.4 | −5.1 | −3.7 | −1.3 | −0.5 | −0.2 | 1.13 |
| B | sRGB | +2.2 | +1.7 | +0.9 | +0.4 | +0.2 | 0.89 |
| | 2.2 | +0.8 | +0.7 | +0.6 | +0.4 | +0.2 | 0.92 |
| | 2.4 | 0 | 0 | 0 | 0 | 0 | 1.00 |
| C | sRGB | +1.7 | +1.3 | +0.5 | +0.1 | 0 | 0.96 |
| | 2.2 | 0 | 0 | 0 | 0 | 0 | 1.00 |
| | 2.4 | −0.9 | −0.8 | −0.6 | −0.4 | −0.2 | 1.09 |

Worst case at 0.2% light: 3.7 stops for the current code, 1.7 for B, **1.3 for C**.

**Display black.** With B on a display whose black is 0.05 cd/m², 0.2% light shows as 0.55%: lifted, not crushed. A code matched to each black is available for diagnostics (`bt1886_inverse`), not for delivery, since the real black is unknown.

**YouTube.** If "converted" meant recalculating with the camera curve, an sRGB-labelled upload would lose 1.5 stops in the shadows even on an sRGB display. Upload only BT.709-labelled files.

### The faint sky on an LCD headset

Share of the sky below code 13, where Meta says levels merge:

| | Film start | 14 r_g | Photon sphere | Horizon | Film end |
| --- | --- | --- | --- | --- | --- |
| Area, current code | 78% | 80% | 73% | 74% | 80% |
| Light, current code | **28%** | 15% | 1.5% | 1.0% | 0.6% |
| Area, 1/2.2 code | 52% | 63% | 62% | 65% | 73% |
| Light, 1/2.2 code | 10% | 7% | 0.6% | 0.4% | 0.2% |

Stars survive. The smooth glow between them may not. This is the strongest argument for testing the code and the exposure in the headset before finishing the film. I changed nothing for it: it is guidance for LCDs in general, not a measurement of the Quest 3.

**Decision:** D stays, as a provisional choice with known weaknesses. If the headset turns out to behave like a 2.2 or 2.4 power, choose C or B; it is one setting.

## 4. Playback tests (sections 9, 10)

`tools/cinema03_playback.py`; instructions and answer tables in [PLAYBACK-TEST.md](PLAYBACK-TEST.md).

- **Calibration video,** 69 s of held panoramas. First the same code values for everyone: near-black squares, and lines whose average light must match one solid square. The matching square depends on the display's curve, not on taste. Then the chart, the film start, a rear view and the close disk, each in three codes (P, Q, R) with identical target light.
- **YouTube test,** 25 s, with two real moving 8K shots, for an eventual unlisted upload by the owner.

- **Line test,** 32 s: the same lines in two thicknesses. It exists because of a flaw I found in my first version: a player that blends pixels in code values would make thin bright lines on a 2.4 display read 137, exactly what an sRGB display gives. With lines twice as thick the ranges no longer overlap, and the difference between the two reveals that kind of player.

| File (8K unless stated) | Samples | Bitrate | Worst patch error after decoding, 8-bit codes |
| --- | --- | --- | --- |
| Calibration, 10-bit | Main 10, BT.709 tag | 4 Mbit/s (held pictures) | 0.2 panel, 0.4 chart |
| Calibration, 8-bit, 7200 × 3600 | Main, BT.709 tag | 5 Mbit/s | 0.6 panel, 1.2 chart |
| Calibration, sRGB tag | the 10-bit samples, relabelled | same | same |
| Calibration, 4K copy (in the ZIP) | Main | 1.8 Mbit/s | 0.3 panel, 0.9 chart |
| YouTube test | Main 10, BT.709 tag, 25 s at 30 fps | 18 Mbit/s | 0.2 panel, 0.3 chart |

Every file carries both kinds of spherical metadata. They were decoded and measured on this computer only.

## 5. 8 bits or 10, over time (section 11)

The same 30 rendered frames (1920 × 960, 60 FPS, production schedule) at every stage, in display-linear light. *Variation* is the second difference between frames over four times the mean, 99th percentile. *Residual* is the same measure on the difference from the unquantised picture: what the stage itself added (`temporal.json`).

| Disk: variation / residual | Film start | Horizon | Close disk | Film end |
| --- | --- | --- | --- | --- |
| Scene-linear light | 0.0028 | 0.0033 | 0.0797 | 0.0117 |
| **Unquantised display** | 0.0028 / 0 | 0.0030 / 0 | 0.0757 / 0 | 0.0061 / 0 |
| 8 bits | **0.0073** / 0.0070 | **0.0075** / 0.0069 | 0.0759 / 0.0081 | 0.0095 / 0.0081 |
| 10 bits | **0.0032** / 0.0021 | **0.0035** / 0.0021 | 0.0757 / 0.0021 | 0.0063 / 0.0022 |
| 8 bits, encoded and decoded | 0.0125 / 0.0128 | 0.0122 / 0.0132 | 0.0678 / 0.0377 | 0.0173 / 0.0188 |
| 10 bits, encoded and decoded | 0.0089 / 0.0090 | 0.0155 / 0.0160 | 0.0677 / 0.0348 | 0.0155 / 0.0170 |

- **The hypothesis is confirmed.** Unquantised, the film start and the horizon vary no more than the scene. Rounding to 8 bits causes the excess; 10 bits remove about 90% of it.
- **Compression is the larger problem** (CRF 16, 6–8 Mbit/s at this size). Its residual is 4–17 times that of 10-bit rounding. After encoding, 10 bits still win at the film start, close up and at the end, but lose slightly at the horizon.
- **Lower is not better by itself.** The encoded close disk varies less than the truth because detail was lost. Its residual shows the damage. The film end's display variation is below the scene's because the curve compresses highlights; neither proves convergence.
- **Dither** does not change these figures by more than a few percent before encoding. It stays fixed.
- **The dark sky** tells the same story before encoding at the horizon and the end (8-bit residual about twice the 10-bit). At the film start 10 bits are slightly worse at the 99th percentile (0.0066 against 0.0058) and half as large on average (rms).

**Conclusion:** master in 10 bits; spend effort on bitrate and encoder settings in I7. These are short, small clips, not a convergence result.

## 6. Invalid light (section 12)

**Rule:** before any scattering, a pixel whose scene luminance is zero or negative becomes black. Everything else passes untouched, including valid colours with a negative channel. It happens in the display shaders as they read the scene; the stored scene is not modified (checked bit for bit). Opt-in (`Look.sanitize`), on in `I6-REF`.

| 4K frame | Invalid pixels | Share of light | Pixels changed by more than one 10-bit code | Largest change | Valid out-of-gamut pixels |
| --- | --- | --- | --- | --- | --- |
| Film start, 14 r_g | 0 | 0 | 0 | 0 | 65, 398 |
| Photon sphere | 26 | 3 × 10⁻⁷ | 26 | 3 | 2,917 |
| Horizon | 130 | 3 × 10⁻⁷ | 27 | 5 | 5,617 |
| Interior | 15 | 6 × 10⁻⁸ | 15 | 27 | 6,859 |
| Film end | 6 | 3 × 10⁻⁸ | 6 | 12 | 6,874 |

Almost every visible change is at an invalid pixel itself, which now receives its neighbours' glare instead of being a black dot.

**Pathological case,** one pixel of −5 in a sky of 0.001: before, it blackened 37 pixels in 4K (43 in 8K) and dimmed thousands. Now the picture is bit-identical to one where the bad pixel never existed.

## 7. Glare storage (section 13)

Each level was run in float32 with the half-float scale and read **before** conversion (`headroom.json`). The half-float limit is 65,504.

| | Largest value before conversion | Overflowing values | Display change, 10-bit codes |
| --- | --- | --- | --- |
| **Film frames**, 4K and 8K, headroom 8 | 19–983 (**≤ 1.5% of the limit**) | 0 | ≤ 0.55 |
| 500,000 in 4K, headroom 8 | 62,224 (95%) | 0 | 0.8 |
| 5,000,000 in 4K, headroom 8 / **64** | 622,236 / **77,779** | 9 / **3** | 58 / 0.6 |
| 5,000,000 in 8K, headroom 8 / 64 | 87,894 / 10,987 | 6 / 0 | 54 / 0.7 |
| Two touching, 8K, headroom 8 / 64 | 175,788 / 21,974 | 6 / 0 | 143 / 0.8 |

- **Correction to CINEMA-01/02.** Headroom 64 does not prevent clipping of the five-million case in 4K. Three values overflow; the display barely changes because the star is already white and its halo is dominated by its neighbours.
- **The size matters.** In 8K the first pass averages neighbours before storing, so the same star needs a seventh of the room.
- **Underflow:** at most 0.05% of the film's values are lost to zero at headroom 8, and up to 2.5% at headroom 64, all far below visibility.
- **Where:** the largest value is always in the first pass. Later levels only average.

**Headroom 8 stays:** 65 times more than the present film needs. I10 must repeat this with its forward-mapped stars, using this diagnostic and not the stored maximum.

## 8. The spherical reference (section 14)

**Clarification.** CINEMA-01/02's reference was a *local planar approximation*: Gaussian widths added in quadrature, with a first-order correction of the normalisation. Compared with exact spherical convolution (a Legendre transform), it differs by at most 1.1 × 10⁻⁶ of the peak at 0.15°, 0.45° and 1.35°. So "closed form" was right for practical purposes and "exact" was not strictly right.

The rotation results stand:
- **Scattered light** of an isolated star exactly at a pole: **3.2%** too low.
- **Total light** of that star: 0.14% too low, because only 4.5% is scattered.

These are different quantities. Panorama resampling, angular resolution and viewport sampling go to I11.

## 9. Kept as they are (sections 5, 6, 15)

- **Parameters:** α 0.8, white 2, contrast 1.15, balance 40%, glare 4.5%, exposure −0.9 − 0.5 EV, desaturation 35%. The 3% glare remains available (`glare_scale=0.5`); so does the green starlight.
- **Warm grade:** an artistic alternative, frozen, from separately rendered light. Not in the renderer, and not scenario B's colour. If the owner prefers it, the cheapest sound route is a second render of the disk's light only (`ring_view=disk`), which preserves every image order and occultation without masks. Its cost was not measured.
- **`disk_edge_exact`** stays. Faint inner-edge light belongs to the model and is not removed. Recheck in I8.
- **Crossing 5 and beyond:** the known 20% excess is worth up to 7 codes in 4 pixels under R1. Assigned to I10, not hidden.

## 10. Headset feedback (section 16)

None has arrived. Every visual choice remains provisional, and this does not block I7. Device and delivery acceptance is required before the final film.

## 11. The I6 development reference (section 17)

`PRESETS["I6-REF"]`, full-size digest `f1c79254b16d4052`:

```
python -m cosmic_engine.offline --preset I6-REF --shot cut-14rg --encode hevc-light10 --out <folder>
```

| | Value |
| --- | --- |
| Scientific source | `I5-B` with `disk_edge_exact`; 16-bit float panoramas for diagnostics, float32 in the renderer |
| Look (artistic) | `I6` = R1 + invalid light removed |
| Delivery (separate) | `delivery=srgb-bt709`; alternatives `power22`, `bt1886`, `srgb` |
| Master | 10-bit HEVC, CRF 16, 4:2:0, BT.709: `hevc-light10` on 16 GB, `hevc-master10` with more memory |
| 8-bit version | `--set output_bits=8`, `hevc-master` |
| Subject to | I8 (disk size, composition, exposure, white point); the headset test |

`I6-R1`, `I6-DEV` and all others keep their digests.

**Selected views** (`visuals/`): 100° views, rear views, native 8K crops and spheres; the artistic warm disk once; and how three codes look on three displays, simulated for a desktop monitor. `I6-REF` differs from `I6-R1` in 0 pixels of the 8K frame at the film start and 14 r_g, 223 at the photon sphere (by 1 code) and 67 at the film's end (by at most 6): the removed invalid light.

## 12. Performance

RTX 3050 (`GL_RENDERER` checked), 7680 × 3840, production schedule, warm frames, one process each, control first and last. An earlier run was discarded because a video decode ran beside it.

| | Frame, 14 r_g | Frame, photon sphere | Display step | of which glare | Readback | Peak GPU memory |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `I6-R1`, 8-bit (first / last) | 4.87 / 4.89 s | 26.89 / 26.86 s | 0.11 s | 99–101 ms | 0.04 s | 2,084–2,135 MiB |
| `I6-R1`, 10-bit | 5.29 s | 27.32 s | 0.11 s | 100–101 ms | 0.46 s | 2,196 MiB |
| **`I6-REF`**, 10-bit | 5.27 s | 27.26 s | 0.11 s | 102 ms | 0.45 s | 2,196 MiB |

Removing invalid light costs nothing measurable. The only extra time is the 10-bit readback (I10).

**8K encoding needs a lot of memory** (`tools/cinema03_encoder.py`; a real 8K picture sliding two pixels a frame, 48 frames, CRF 16):

| x265 settings | Committed memory | Time per frame | Size at 30 fps | Luma error, 8-bit codes |
| --- | --- | --- | --- | --- |
| 8 bits, current | 7.0 GiB | 0.21 s | 29 Mbit/s | 0.65 |
| 10 bits, current (`hevc-master10`) | **10.7 GiB** | 0.89 s | 27 Mbit/s | 0.46 |
| 10 bits, light (`hevc-light10`, new) | 6.8 GiB | 0.78 s | 23 Mbit/s | 0.60 |

On this 16 GB computer the 10-bit master made Windows grow its page file by about 12 GB and nearly filled the disk. The light settings avoid that; the test videos use them. This probably also explains why two 8K encoders at once failed in CINEMA-01/02. The final film needs a decision in I7: light settings, short segments, or more memory.

## 13. Regression (section 19)

| Check | Result |
| --- | --- |
| CINEMA-01/02 freeze, 68 values | reproduced exactly |
| CINEMA-01/01 freeze, 81 values; its display freeze | reproduced exactly |
| LIGHT-01/01, LIGHT-01/02 and I5 freezes; sky01, sky02, sky02g | reproduced exactly |
| CPU suite / full suite with OpenGL | 168 passed, 55 skipped / 223 passed |

**The freeze caught a defect of mine.** My first version of the invalid-light step used a run-time switch. With the switch off, the compiler rounded differently: 104 values at 14 r_g changed by at most 0.002 of a 10-bit code. Invisible, but not "unchanged". It is now a compile-time option, so configurations without it run the accepted program. All checks above, and the benchmark, are from the corrected version.

`tests/test_cinema03.py` adds seven tests: the preset, each delivery against its display, BT.1886, transfer tags, invalid light (the pathological case and not-a-number), valid out-of-gamut colours, and the GPU curve against its definition. In `cinema02_control.py` only the list of ignored new fields changed, not the record.

## 14. Handover to I7

1. **Reference-based temporal convergence** for the whole film: compare with more temporal samples, in scene-linear light *and* display light. Use the residual, not the variation.
2. **Strong-field stars:** their known frame-to-frame discrepancies.
3. **Encoder settings under real motion** at 8K: the largest measured error here. Try higher bitrates and x265 settings for dark, fine detail, within the memory limits of §12.
4. **10-bit delivery and replay:** fixed dither, deterministic resume.
5. **Tools ready:** `cinema03_study.py temporal`, the clips in `02/frames`, the moving 8K shots.

**Later:** I8 outer disk, clocks, flux, journey, then exposure and white point. I9 stellar populations, temperature floors, material, absolute photometry. I10 stars, crossing 5+, glare headroom, 10-bit readback. I11 Quest playback, YouTube, angular sampling, comfort, resolution.

## 15. Unresolved

| Item | Needs |
| --- | --- |
| The headset's real transfer curve and black | the calibration video and the owner |
| Whether the faint sky is visible; exposure and code | the same |
| YouTube's conversion and quality | an unlisted upload by the owner |
| Look R1 against personal preference | the owner, in the headset |
| 10-bit playback support on the device | the same test |
| Temporal convergence over the film | I7 |

## 16. Limitations

- Display behaviour is modelled (sRGB, 2.2, 2.4), not measured.
- The near-black threshold is Meta's general LCD guidance.
- The line test narrows the display's curve; neighbouring squares differ by 5–7% in light, so one wrong square is easy.
- Temporal figures come from half-second clips at 1920 × 960.
- The renderer's 10-bit frame passes through a half-float buffer, precise to a quarter of a 10-bit step near white.

## 17. Restoring the baseline

Use `I6-R1`; or check out `f9d46e0`.

## 18. Files and sources

**Engine:** `delivery.py` (new), `cinema.py`, `media.py`, `offline.py`, `preview_options.py`, `shaders/cinema_glare.frag`, `shaders/cinema_present.frag`. **Tools:** `tools/cinema03_{control,study,encoder,playback,final,bundle}.py`. **Data:** `tools/data/cinema02_freeze/cinema02.json`. **Tests:** `tests/test_cinema03.py`.

**Sources** (read on 2026-12-11): [BT.709-6](https://www.itu.int/rec/R-REC-BT.709), [BT.1886](https://www.itu.int/rec/r-rec-bt.1886/en), [YouTube upload settings](https://support.google.com/youtube/answer/1722171), [sRGB](https://www.w3.org/Graphics/Color/sRGB.html), [Meta colour and brightness mastering](https://developers.meta.com/vr/resources/color-brightness-mastering/).
