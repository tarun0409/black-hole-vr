# CINEMA-01 / 01 — Post-processing, optical glare and spherical presentation

**Status:** delivered for independent review (2026-12-11). Branch `cinema-01-iteration-01` from `adaa967`. Everything new is opt-in. Physical scene-linear radiance, every frozen I5 and earlier configuration, and the interactive default are bit-identical. New: `display=cinema`, the looks C0–C3, 10-bit output, `disk_edge_exact`, and the provisional preset `I6-DEV`.

Artifacts: `renders/refinements/CINEMA-01/01/`; bundle `independent-review.zip`. **Nothing was viewed in a headset.**

## Summary

| Question | Answer |
| --- | --- |
| Is the bloom defect real? | Yes. One star's halo has separate horizontal bars with gaps. It also wanders by a pixel, changes width with resolution, depends on a threshold, and gives a star at a pole 5 times too much light. |
| Is it fixed? | Yes. The new glare is defined in degrees on the sphere. Light is conserved to 0.4% up to 89° latitude (6% low exactly at a pole), and halos are round to 7% up to 80°. |
| Does it add light? | No. It moves 6% of each pixel's light into a halo. There is no threshold. |
| Was the old display neutral? | **No.** It contains a hidden split tone (cool shadows, warm highlights) and a 0.82 gain. Earlier reports called it "accepted D65"; that was imprecise. |
| Which palette? | **C1**, a half-way white balance: a blue-white disk against the warm sky. Not final. |
| Cost | +0.08 s per 8K frame (0.107 s against 0.027 s) and 60 MiB at peak. |
| The disk-edge leak | Explained and fixed, opt-in: rounding in the edge ramp. A few pixels per frame were visibly wrong. |

## 1. Freeze (section 4)

`tools/cinema01_control.py`: 8-bit hashes of the legacy display, bloom on and off, for I5-B, I5-C and D09-S1-R3, and of the four looks, at three film states; plus the legacy display's constants (`tools/data/cinema01_freeze/display.json`). `postprocess.py`, `bloom.frag` and `cinematic.frag` are untouched.

## 2. The existing pipeline (section 5)

| Step | What happens | Where | Still physical? |
| --- | --- | --- | --- |
| 1 | Disk and sky each scaled by their own constant; sky gain 2.83; exposure −0.5 EV | scene pass | relative radiance within each source, yes |
| 2 | Stored as signed float32 linear sRGB (I5) | scene target | yes |
| 3 | Samples averaged in float32 | accumulation | yes |
| 4 | Bright pass smoothstep(0.7, 1.5) on the peak channel, then a half-resolution blur | half float | **no** |
| 5 | 0.16 × blur **added** | `cinematic.frag` | no |
| 6 | **Split tone:** × (0.88, 0.96, 1.08) in shadows to × (1.035, 1.01, 0.96) in highlights; × 0.82 | same | no: an artistic grade |
| 7 | Tone curve on the peak channel; up to 20% highlight desaturation | same | no |
| 8 | sRGB transfer, 8-bit rounding | RGBA8 target | — |
| 9 | HEVC 4:2:0, BT.709 tags, limited range | `media.py` | — |

- **Light stops representing the model at step 4.**
- **Negative components** are never handled. They survive to the 8-bit target and become 0 there, which raises those pixels' luminance.
- **No implicit sRGB conversion** happens in OpenGL: no sRGB textures or framebuffer conversion are used.
- **Transfer mismatch:** frames are encoded with the sRGB curve and tagged BT.709. This is the common convention, and players treat both alike, but it is not exact.

## 3. The bloom defect (section 6)

`tools/cinema01_bloom.py`. One bright pixel, 16 sub-pixel phases; B1 is the same kernel at full resolution, B2 a 2 × 2 average followed by the half-resolution blur.

Horizontal profile of one star's halo (share of light per half-resolution texel):

| | | | | | centre | | | | |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B0, existing | 0 | 0 | 0.13 | 0 | **0.46** | 0.23 | **0** | 0.17 | 0.01 |
| B1 and B2 | 0.02 | 0.05 | 0.12 | 0.19 | 0.23 | 0.19 | 0.12 | 0.05 | 0.02 |

| | B0 | B1 | B2 | **B3: new spherical glare** |
| --- | --- | --- | --- | --- |
| Horizontal bars with gaps | yes | no | no | no |
| Horizontal / vertical width | 1.47 / 1.69 | 1.69 / 1.69 | 1.69 / 1.69 | equal, in degrees |
| Centroid error over phase | ±0.5 texel horizontally | 0 | 0 | ≤ 0.001° below 80° |
| Width on the sky, 1920 → 7680 wide | 0.64° → 0.20° | same fault | same fault | constant |
| Bloomed share of a star at brightness 0.9 / 1.5 / 4 | 6% / 59% / 91% | same fault | same fault | always the same |
| Star at a pole | 5 × the light | not tested | not tested | 0.94 × |

**Cause:** the first pass reads the full-resolution image at half-resolution spacing with a two-pixel bilinear footprint, so it skips columns. B2 is a sufficient fix for the bars alone. It keeps the other four faults, so I went on to B3.

## 4. What the glare represents (sections 7, 10)

An optical point-spread function: L′ = (1 − s) L + s Σ wₖ Gₖ ∗ L, with Σ wₖ = 1. It **redistributes** light and adds none. There is no threshold, so a star cannot pop as it crosses one, and the disk and stars follow one rule: every object scatters the same fraction of its own light.

| Glare | Scattered | Components: width (weight) |
| --- | --- | --- |
| off | 0 | the scientific reference |
| **compact** (chosen) | 6% | 0.15° (0.50), 0.45° (0.30), 1.35° (0.20) |
| restrained | 8% | + 4° |
| strong | 16% | + 4° and 12° |

The shape falls roughly as 1/θ², the Stiles–Holladay law of scattering in the eye. The widths and strengths are artistic. I could not obtain the CIE or Spencer et al. (1995) formulas, so this is **not** a reproduction of either. No streaks, spikes, flares or lens dirt.

**Why not the wider ones.** They lift the black hole's shadow: median shadow code at the film's start 0 (off), 2 (compact), 11 (restrained), 23 (strong). The shadow is the subject.

## 5. Glare on the sphere (sections 8, 9)

Each Gaussian works on a reduced equirectangular level and gathers over **great-circle** offsets, so it has no seam and no pole. Three details were needed, each found by measurement:
- **Halving with weights 1 3 3 1.** A 2 × 2 box forgets where a star sits and shifts its halo by up to half a texel.
- **Latitude weights near the poles** that keep both a star's light and a uniform sky exact.
- **Sampling steps of 0.8 texel.** Whole steps lock onto the polar rows and gain 12%.

Equal stars, "strong" glare (all five components); halo brightness against the analytic curve and unevenness around the star:

| Latitude | Light | Brightness / curve, 0.2–10° | Unevenness, 0.2–10° |
| --- | --- | --- | --- |
| 0° (and across the seam) | 0.998 | 0.97–1.00 | ≤ 4% |
| 30° | 0.999 | 0.98–1.00 | ≤ 5% |
| 60° | 0.999 | 0.98–1.00 | ≤ 6% |
| 80° | 0.999 | 0.99–1.00 | ≤ 7% |
| 89° | 0.996 | 0.98–1.00 | ≤ 5% to 2°, 23% at 5–10° |
| 90° | **0.937** | 0.90–0.93 | 0 |

A latitude-scaled Gaussian, as the old bloom used, kept the right width to 80° but was 2.4 times too narrow at 89°.

**Resolution.** Halo brightness at 1°, 2°, 5°, 10° and 20° agrees within 0.4% between 1920, 3840 and 7680 wide. At 0.5° the 1920 image is 13% low: its pixels (0.19°) cannot resolve the 0.15° core. Nothing depends on resolution by intent.

**Not separated:** the display's own pixel response and the headset's resampling.

## 6. HDR buffers (section 11)

Glare levels are half float, scaled by 1/8, so they hold 524,000 scene units.

| One-pixel source | Stored maximum | Light, half float / float32 |
| --- | --- | --- |
| 18,067 (I5-B's maximum) | 1,956 | 0.998–0.999 |
| 100,000 | 10,824 | 0.998–0.999 |
| 1,000,000 | **65,504, clipped** | 0.66 on the finest level |
| 1 | — | 0.87–1.00 |
| 0.0001 | — | 0–0.84: widest halos vanish |

Clipping starts above 600,000, 33 times the film's maximum. The vanishing halos are below 5 × 10⁻⁷ scene units, far below one display step. Float32 levels are available (`buffer="f4"`) as the reference at twice the memory.

## 7. Signed colour and gamut (section 12)

| Case | Meaning | Treatment |
| --- | --- | --- |
| Negative RGB component, positive luminance | a real colour outside sRGB | moved toward neutral at **constant luminance** |
| Zero or negative luminance | error of the spectral basis or rounding | black; never reaches a logarithm |

| | Clipping (existing) | Constant luminance (new) |
| --- | --- | --- |
| Pixels affected | ≤ 0.09% at every state | same |
| Luminance error, p99 / maximum | 0.4–155% by state / up to 19 × | 0 |
| Saturation kept, worst 1% | — | 22–95% by state |

Affected pixels are mostly single very blue or red stars. No state had a measurable share of light with negative luminance. The scene-linear reference is unchanged.

**A bug I fixed.** My first version applied the display's upper limit to scene light *before* the tone curve. That turned disk highlights into grey-yellow patches with blue islands. Early sheets with that fault were regenerated.

## 8. Tone curves (section 13)

Glare off; each curve exposed to the legacy display's disk brightness (`looks/tone.png`).

| 14 r_g / close disk / photon sphere | Local contrast | Highlight saturation kept | Highlight hue shift | Sky at code 0 |
| --- | --- | --- | --- | --- |
| Legacy display | 0.099 / 0.124 / 0.279 | 0.87–0.89 | < 0.4° | 0 / 2 / 13% |
| Accepted curve, peak channel | 0.090 / 0.119 / 0.279 | 1.00 | 0 | 0 / 1 / 12% |
| Same curve on luminance | 0.146 / 0.167 / 0.338 | 0.89–1.00 | 0 | 1 / 4 / 12% |
| Hable 2010 | 0.161 / 0.170 / 0.331 | 0.41–0.45 | 6–7° | 1 / 3 / 12% |
| Khronos PBR Neutral | 0.215 / 0.242 / 0.496 | 0.63–0.80 | 0 | **25 / 17 / 15%** |
| **Balanced** (chosen) | 0.119 / 0.146 / 0.314 | 0.97–0.98 | < 0.1° | 0 / 3 / 12% |

- **Balanced** is the accepted curve applied to the geometric mean of luminance and peak channel, with a gradual loss of saturation above 0.75. It gains 12–20% contrast over the legacy display and clips nothing.
- **Luminance** has more contrast, but 0.4–1.6% of the disk reaches the display limit.
- **Khronos Neutral** is the most striking, but its black offset deletes a quarter of the sky at 14 r_g. Implemented exactly as published (Apache-2.0).
- **Hable** uses the published constants. The page states no licence, so it is here for comparison only.

No local contrast enhancement is used.

## 9. Palettes (section 14)

Same radiance, glare and curve (`looks/palette.png`; native crops and headset-like views in `native/`).

| | Transformation | Disk (x, y) at 14 r_g | Look |
| --- | --- | --- | --- |
| Legacy | its split tone | — | blue, slightly warm highlights |
| C0 | none (D65) | 0.252, 0.251 | the physical colour: saturated blue |
| **C1** | Bradford adaptation, half-way to the disk's white | 0.283, 0.292 | luminous blue-white; warm sky clearly separate |
| C2 | complete adaptation | 0.316, 0.333 | grey-white disk, brown sky |
| C3, **artistic** | disk's white moved to a 4,000 K white | 0.383, 0.379 | tan-gold disk, orange sky |
| C4, D0 | a different, artistic source model | — | LIGHT-01/03's sheets |

**I recommend C1**, agreeing with the reviewer after comparison: it keeps the disk hot-looking and gives the strongest separation between blue-white gas and warm M-giant light. Its cost: the strongly blueshifted sky beside the disk takes a slight green cast near the horizon. C3 turns the whole sky orange, so a convincing warm grade would need more than a white balance.

I5-C was not graded separately; its disk differs by about 0.01 in x and y (LIGHT-01/03).

## 10. Exposure and the sky (sections 15, 17)

Exposure is fixed for the whole film: −0.5 EV on top of the scene's own −0.5 EV.

| C1 at 14 r_g | Disk median / 99% code | Sky median code |
| --- | --- | --- |
| 0 EV | 162 / 223 | 6 |
| −0.32 EV (undoes a uniform 25%) | 153 / 215 | 5 |
| **−0.5 EV** | 147 / 210 | 4 |
| −1 EV | 131 / 197 | 3 |

The disk's spread of codes barely changes (125–127), so exposure sets brightness here, not detail.

Sky × 2 makes the Milky Way clearer at 14 r_g but whitens the bright arc at the horizon; × 4 overwhelms it. **Kept at × 1.** One constant for the whole film, never per object.

**No time-dependent exposure.** Nothing measured justifies one, and a fixed exposure rules out any pump or flash at the horizon.

**Disclosure for viewers:** the disk and the sky are exposed separately; physically they are about 46 stops apart.

## 11. The dark rear hemisphere (section 16)

| Rear median code / share at 0 | Photon sphere | Horizon | Interior | Film end |
| --- | --- | --- | --- | --- |
| Legacy | 1 / 22% | 1 / 32% | 1 / 47% | 0 / 52% |
| **C1** | 2 / 18% | 1 / 27% | 1 / 43% | 1 / 49% |
| Shadow toe 0.8 | 4 / 2% | 3 / 7% | 2 / 24% | 2 / 31% |
| Shadow toe 0.6 | 9 / 0% | 8 / 0% | 6 / 2% | 5 / 7% |

Behind the observer it is nearly black, and that is the physics. A toe mostly raises a reddish haze, not stars. **None is applied.** Whether the rear view is worth more is a question for the headset. An ordinary YouTube video cannot adapt exposure to where the viewer looks.

## 12. Photon images and crossing 5+ (sections 19, 20)

- Glare never creates a ring. The second and third disk images come only from the accepted geometry.
- **Contrast of the third-order image** against its dark side at the photon sphere: 84 (compact), 41 (restrained), 16 (strong), 56 (legacy bloom). Compact glare keeps it clearer than the old bloom.
- **Crossing 5+**, 4K frames, economical integration:

| | Removed entirely | 20% too bright |
| --- | --- | --- |
| Horizon: legacy / C1 | 26 / 39 codes, in 7–8 pixels | 4 / 5 codes, in 1 pixel |
| Film end: legacy / C1 | 10 / 8 codes, in 6 pixels | 2 / 2 codes |

The known 20% excess is worth up to 5 codes in one pixel of a 4K frame, more than the 1 code LIGHT-01/02 found in the preserved crop. The defect stays open for I10.
- **Stars** are not enlarged, sharpened or streaked to hide the unconverged strong-field sky.

## 13. Disk-edge leak (section 18)

**Mechanism:** the averaged outer-edge ramp is a difference of two nearly equal numbers. Beyond the edge it should be exactly 1; in float32 it is not, and the error grows with radius. So a trace of disk light appeared far outside the disk.

| 4K, one sample | Residue pixels | Typical residue | Above 10⁻³ | Largest | After the fix |
| --- | --- | --- | --- | --- | --- |
| Film start | 966,000 | 1 × 10⁻⁷ | 12 | 0.011 | 57 |
| 14 r_g | 776,000 | 3 × 10⁻⁸ | 3 | 0.018 | 744 |
| Photon sphere | 119,000 | 3 × 10⁻⁹ | 2 | 0.043 | 9,387 |

`disk_edge_exact` returns zero there. It only removes light, only beyond the edge, and changes no geometry. It is opt-in because it changes frozen I5 bits. What remains is faint light at the disk's inner edge, where the model's temperature falls to zero; I did not trace every pixel. Calibrated absolute presentation is still **not** claimed.

## 14. Encoding (section 22)

Current: 8-bit HEVC Main, 4:2:0, BT.709, limited range, CRF 16, both spherical metadata versions. New: 10-bit HEVC Main 10. Held 4K frames, C1, decoded and compared with the unquantised display, errors in 8-bit codes (three states):

| | Disk | Faint sky | Bright stars | Smooth dark areas | Banding |
| --- | --- | --- | --- | --- | --- |
| 8-bit, CRF 16 | 1.2–2.5 | 1.2–1.3 | 2.3–12 | 0.7–1.1 | 0.33–0.38 |
| 8-bit, dithered | 1.2–2.5 | 1.2–1.3 | 2.3–12 | 0.8–1.1 | 0.28–0.34 |
| **10-bit, dithered** | 1.1–2.4 | 1.1 | 2.4–12 | **0.4–0.9** | **0.17** |
| 8-bit at 60 Mbit/s (8K share) | 2.1–5.2 | 1.7–2.4 | 3.2–16 | 0.9–1.3 | 0.39–0.51 |
| 10-bit at 60 Mbit/s | 2.2–5.2 | 1.7–2.3 | 3.4–16 | 0.7–1.1 | 0.31–0.41 |

- 10 bits halve banding at the same bitrate. Dither helps 8 bits a little.
- Bright stars lose most: halved colour resolution, not bit depth. At low bitrate, compression dominates everything.
- Held frames are the easiest case for an encoder. This says nothing about YouTube's transcoding.

**Platform facts (read 2026-12-11).** YouTube recommends BT.709, 4:2:0 and 120–240 Mbit/s for 8K SDR at 60 fps, and does not state a bit depth for SDR ([page](https://support.google.com/youtube/answer/1722171)). Meta's 360 page gives a **recommended maximum of 7200 × 3600** for mono, 25–60 Mbit/s and yuv420p, without naming a headset ([page](https://creator.oculus.com/media-studio/documentation/video-spec)). Our 7680 × 3840 exceeds that recommendation; I11 must decide.

## 15. Headset comparison (section 23)

`renders/refinements/CINEMA-01/01/quest/cinema-01-01-comparison-8k-mono-360.mp4` (62.7 MB; not in the ZIP): 7680 × 3840 monoscopic, 30 fps, HEVC Main level 6, 8-bit, BT.709, both spherical tags, 64 s. The scenes are held, so nothing moves. Average bitrate 7.8 Mbit/s; motion would need far more.

Each place is shown four times for four seconds, always in the same order. A small letter sits 48° below the forward direction.

| Letter | Presentation | | Seconds | Place |
| --- | --- | --- | --- | --- |
| A | legacy display, old bloom | | 0–16 | film start |
| B | C0: corrected glare, physical colour | | 16–32 | 14 r_g |
| C | C1: half-way white balance | | 32–48 | photon sphere |
| D | C3: warm grade, **artistic** | | 48–64 | film end (look right) |

Geometry, material and stars are identical between letters. Useful questions: is the disk luminous or flat; are bright stars in A barred at the film start; which colour is convincing for minutes, not seconds; is the view behind you too dark; is there visible banding.

**Not validated.** It was decoded and checked on this computer only. If 8K does not play, Meta's recommended maximum is 7200 × 3600 (§14).

## 16. Motion (sections 6, 24)

0.5 s clips at 60 FPS, full panorama 1920 × 960, full sample schedule; legacy above, `I6-DEV` below (`motion/*.mp4`).

| Clip | Per-pixel variation, p99: legacy → cinema | Largest step of the whole-frame mean |
| --- | --- | --- |
| Film start | 0.010 → 0.010 | < 0.01% |
| Close disk | 0.039 → 0.047 | 0.01% |
| Horizon | 0.019 → 0.019 | 0.01% |
| Film end | 0.027 → 0.027 | 0.02% |

The close disk varies more because the new curve shows more of its moving contrast.

**A drifting star.** One star moves two 8K pixels in 16 steps; the brightness of its halo at a fixed direction beside it is recorded. Largest jump (second difference over the mean): **17% with the old bloom, 0.2% with the new glare.**

## 17. Performance (section 24)

RTX 3050 (`GL_RENDERER` checked), 7680 × 3840, production schedule, warm frames, one process each; legacy first and last.

| | Frame, 14 r_g | Frame, photon sphere | Display step | GPU memory, peak |
| --- | ---: | ---: | ---: | ---: |
| Legacy display | 4.92 s | 26.85 s | 0.027 s | 2,024 MiB |
| **Cinema, 8-bit** | 4.89 s | 26.84 s | 0.107 s | 2,084 MiB |
| Cinema, 10-bit | 5.35 s | 27.18 s | 0.109 s (+ 0.5 s readback) | 2,064–2,150 MiB |

The glare levels hold 221 MiB; the measured peak rose by 40–126 MiB. Tone, gamut, palette and dither alone take 5 ms. The interactive viewport was not measured; its display is unchanged.

## 18. A larger, cooler disk (section 25)

A synthetic case (9,000 K peak, 40 r_g; not a physical scenario) ran through the same looks without clipping (`looks/cooler.png`). The white balances were chosen for I5-B's blue, so C1 already makes a 9,000 K disk neutral (0.322, 0.336) and C2 makes it yellowish. **The white point must be chosen again in I8.** The architecture needs no change.

## 19. Regression (section 26)

| Check | Result |
| --- | --- |
| LIGHT-01/01, LIGHT-01/02 and I5 freezes | reproduced exactly |
| sky01, sky02, sky02g | reproduced exactly |
| Legacy display, bloom off, against the hash recorded in LIGHT-01/03 | identical |
| Display freeze (seven cases), recorded then verified | reproduced exactly |
| Scene-linear output, legacy against cinema display | identical |
| CPU suite / full suite with OpenGL | 163 passed, 46 skipped / 209 passed |

`tests/test_cinema01.py` adds ten tests. The preserved strong-field stellar and crossing-5+ cases are untouched.

**Corrected from LIGHT-01/03:** the digests printed there for I5-B and I5-C, and quoted in this brief, belong to their 1024 × 512 freeze configurations. The full presets are `af43d95d68a76cef` and `3b74e8510ab68209`. Nothing in the presets changed. Also corrected, as requested: the ring range (0.918–1.097), the meaning of the flux limit, 2,299 against 2,315 stars (a 0.5 K tolerance), and negative Y against out-of-gamut colour.

## 20. Recommendation and next direction

**Provisional preset `I6-DEV`:** I5-B + C1 + compact glare + balanced curve + −0.5 EV + `disk_edge_exact`.

```
python -m cosmic_engine.offline --preset I6-DEV --shot cut-14rg --out <folder>
```

Suggested CINEMA-01/02, after review and headset feedback:
1. Glare strength and exposure, judged in the headset.
2. C1's strength, and its green cast near the horizon.
3. A warm grade that treats disk and sky differently, if the owner wants one, labelled artistic.
4. 10-bit as the master format.

**Open artistic decisions:** palette (C1 or another); compact or restrained glare; balanced or the more contrasty luminance curve; whether the rear hemisphere needs help.

## 21. Limitations

- Not viewed in a headset. Every visual judgement here is from a monitor.
- Glare widths and strengths are artistic choices.
- 6% of a star's halo light is lost exactly at a pole, and coarse halos are uneven within about 1° of it.
- The cinema display is equirectangular only. Perspective views are extracted from its output.
- The look is provisional until I8 fixes the disk's extent.
- Full-film temporal validation is I7. Final delivery format is I7 and I11.
- The stored study frames are single instants without shutter blur.

## 22. Restoring the baseline

Leave `display` at `legacy` and `disk_edge_exact` off; nothing else changed. To remove the iteration, check out `adaa967`.

## 23. Files

- **Engine, new:** `cinema.py`, `shaders/cinema_glare.frag`, `shaders/cinema_present.frag`. **Changed:** `offline.py`, `preview.py`, `preview_options.py`, `media.py`, `shaders/lens_disk.glsl`.
- **Tools:** `tools/cinema01_{control,frames,bloom,looks,leak,delivery,bundle}.py`. **Data:** `tools/data/cinema01_freeze/`. **Tests:** `tests/test_cinema01.py`.

## 24. Sources

[Khronos PBR Neutral](https://github.com/KhronosGroup/ToneMapping) (Apache-2.0 repository); [J. Hable, filmic operators](http://filmicworlds.com/blog/filmic-tonemapping-operators/); the 1/θ² Stiles–Holladay law as stated in [a CIE 2025 paper](https://files.cie.co.at/x051_2025/P1182_ID257MichelVissenberg_OA_with_cover.pdf); YouTube and Meta pages above. Not obtained: CIE 146, Spencer et al. 1995.
