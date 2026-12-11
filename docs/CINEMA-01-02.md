# CINEMA-01 / 02 — Cinematic refinement, spherical validation and display delivery

**Status:** accepted by the independent review (2026-12-11). Branch `cinema-01-iteration-02` from `32ca9a7`. Presentation only: scene-linear radiance, every frozen configuration, `I6-DEV` and the interactive default are bit-identical. New: the look **R1**, the preset **`I6-R1`**, an optional 2.2 output code, configurable glare headroom, and a level correction for 10-bit video.

Artifacts: `renders/refinements/CINEMA-01/02/`; bundle `independent-review.zip`. **No headset feedback has been received, and nothing was viewed in a headset.**

## Summary

| Question | Answer |
| --- | --- |
| Why did the disk look like a textured surface? | Its hottest gas reached only 48% of the display's brightness (14 r_g), and the curve squeezed highlight contrast 2.5-fold. The top of the display was never used. |
| What fixes it? | A curve that lets the hottest gas approach white without cutting it off, plus the modest extra contrast a dark surround needs. Same radiance. Hottest gas: 48% → 78%. Local contrast: 0.145 → 0.20. |
| Did alpha help? | Little: 0.145 → 0.157 from 0.5 to 1.0, because the white balance already narrows the gap between luminance and peak channel. |
| White balance? | 40% instead of 50%: less brown sky, less green at the horizon, still a hot blue-white disk. |
| What is the green cast? | Real. Blueshifted M-giant light is greener than any blackbody. White balance amplifies it; R1 nearly halves it. |
| Glare? | 4.5%, same compact widths. |
| Is the sphere uniform? | Yes. Turning the sky changes the picture no more with glare than without it. Total light is within 0.14% at every orientation, poles included. |
| Delivery defects? | One fixed: 10-bit video was 0.4% too bright. One exposed: faint sky depends strongly on how the player decodes our code. |

## 1. Freeze (section 4)

`tools/cinema02_control.py`: 81 hashes from three film states (1024 × 512, one sample): 16 look × glare combinations, five tone curves, 8 and 10 bits, the legacy display, and scene-linear frames with both disk-edge modes. Recorded with the untouched CINEMA-01/01 engine, then verified with this one. Full-preset digests are listed separately from the reduced-size ones (`tools/data/cinema01_freeze/cinema01.json`).

## 2. Why the disk looked dull (section 5)

Visible disk light spans about 3.8 stops (5th to 95th percentile) at 14 r_g. Under I6-DEV's curve:

| Disk brightness percentile, 14 r_g | 5 | 50 | 95 | 99 | 99.9 |
| --- | --- | --- | --- | --- | --- |
| Displayed, I6-DEV | 5% | 22% | 38% | 43% | **48%** |
| Curve slope there | 0.96 | 0.60 | 0.43 | 0.39 | **0.37** |
| Displayed, **R1** | 4% | 22% | 57% | 69% | **78%** |

The eye reads a surface whose highlights never near white as a lit, matte object. Glare cannot repair that; more exposure only brightens it.

**The curve.** On x = Y^α P^(1−α) (luminance Y, peak channel P), after gamut handling, so both are positive:
1. x ← 0.03 (x/0.03)^1.15 above 0.03; unchanged below, so the faint sky is not touched.
2. m = x (1 + x/4) / (1 + x): the extended Reinhard form with white at 2.
3. Above 0.65, m eases toward 1 exponentially. White is approached, never reached.
4. Highlights lose up to 35% of their saturation as the peak channel goes from 0.6 to 1.

**Step 1 is the dark-surround contrast.** Images seen in the dark look flatter than the same image in a lit room, and video practice compensates with an end-to-end exponent of roughly 1.1–1.2. Our pipeline had none. This is general background knowledge, not a source I checked for this report; 1.15 was chosen by eye within that range.

**Step by step** (`looks/combined.png`; one exposure for all views):

| Local contrast / brightest 0.1% | Film start | 14 r_g | Close disk | Photon sphere | Horizon |
| --- | --- | --- | --- | --- | --- |
| I6-DEV | 0.27 / 41% | 0.145 / 48% | 0.151 / 46% | 0.28 / 46% | 0.29 / 61% |
| + curve | 0.33 / 57% | 0.173 / 72% | 0.170 / 68% | 0.30 / 68% | 0.32 / 87% |
| + contrast 1.15 | 0.38 / 65% | 0.199 / 79% | 0.196 / 76% | 0.35 / 76% | 0.37 / 92% |
| + 40% white balance | 0.38 / 65% | 0.198 / 78% | 0.196 / 75% | 0.35 / 75% | 0.37 / 92% |

No filament, emissivity, noise, rim, ring or sharpening was added. `looks/others.png` shows a nearly edge-on disk and I5-C.

## 3. Tone variants (section 6)

Exposure matched once, at 14 r_g, then held (`looks/tone.png`, `looks/contrast.png`):

| 14 r_g | Local contrast | Brightest 0.1% | Disk at the display limit |
| --- | --- | --- | --- |
| Accepted curve, α = 0.5 (control) | 0.145 | 48% | 0 |
| α = 0.65 / 0.8 / 1.0 | 0.149 / 0.152 / 0.157 | 49 / 51 / 53% | 0 |
| Extended, white 5 / 3 / 2 / 1.5 (α = 0.8, hard limit) | 0.159 / 0.164 / 0.173 / 0.184 | 60 / 65 / 75 / 87% | 0 / 0 / 0 / 0.08% |
| White 2, soft limit, contrast 1.0 / 1.1 / **1.15** / 1.2 / 1.3 | 0.173 / 0.190 / **0.199** / 0.207 / 0.223 | 72 / 77 / **79** / 81 / 84% | 0 |

- **The soft limit matters at the film's end:** 7–13% of the disk hit pure white with a hard limit; 0.1% does now.
- **α = 0.8** is used: slightly more detail than 0.5, less strain on blue highlights than 1.0.
- **Cost:** the sky's median code falls from 4 to 3, because the matched exposure is 0.4 EV lower. Contrast 1.3 drops it to 2.

**Highlight desaturation (section 7).** None keeps the hottest gas pale blue; 35% makes it nearly white; 70–100% turns it faintly yellow against the blue and starts to look like a stain. 35% is used (`looks/whiten.png`).

## 4. White balance and the green cast (sections 8, 9)

**Convention.** Strength s scales the logarithm of the Bradford cone gains: gains^s. The alternative moves the white point's chromaticity a fraction s toward the disk's. At 25% and 50% the two put the disk within 0.001 in x and y of each other, so the choice does not matter here.

| Strength (`looks/balance.png`) | Look |
| --- | --- |
| 0% | saturated blue; excessive |
| 25% | clearly blue; neutral-brown sky |
| **40%** | hot blue-white; warm sky without a brown veil |
| 50% (C1) | paler; sky browner; greenest horizon of the usable range |
| 65% | greyish disk |
| 100% | grey disk, brown sky |

On I5-C (`looks/balance-I5-C.png`) the same 40% gives an almost white disk with dark neutral lanes. The white point assumes the present inner disk and must be chosen again in I8.

**The green region** at the horizon, 11.7% of the bright sky's pixels, stage by stage. "Off-blackbody" is the distance above the blackbody curve in u′v′; positive is greener.

| Stage | x, y | Off-blackbody |
| --- | --- | --- |
| Physical light | 0.284, 0.309 | **+0.009** |
| Adapted 25% / 40% / 50% / 100% | — | +0.011 / +0.012 / +0.013 / +0.017 |
| + I6-DEV's tone, then glare | 0.315, 0.346 | +0.012 |
| + R1's tone and 40% balance | 0.309, 0.333 | +0.008 |
| + R1's highlight desaturation | 0.309, 0.332 | +0.007 |

- **Origin:** the stars. An M giant at g = 3–4 is +0.008 from its molecular bands; a K giant +0.003 to +0.005; an A dwarf 0.
- **Amplified** by white balance, because lifting the warm end pulls such light toward yellow-green.
- **Not a defect:** no negative component in the region; gamut handling, tone and glare change it by less than 0.001.
- **R1** cuts visibly green pixels from 11.3% to 4.7% of the bright sky, through a lower strength and whiter highlights. No green suppression was added, and the physical feature remains.

## 5. A warm grade by light source (section 10; ARTISTIC)

Separate white points for light emitted by the disk and by the sky, applied to the two contributions **before** they are added (`looks/warm.png`). Every image order, edge and occultation is then consistent by construction; no masks are involved.

A disk adapted to a 4,500 K white with the sky at 40% gives a luminous gold disk under a natural sky. It is far better than C3. It is still not the colour of scenario B.

**Architecture.** It needs the disk's and the sky's light kept apart to the end: a second float32 accumulation target (about 470 MiB at 8K) or two 3 × 3 matrices inside the scene shader, which would no longer store raw radiance. I kept it as an experiment on separately rendered layers and added nothing to the renderer.

## 6. Glare (section 11)

Refined look; compact widths 0.15°, 0.45°, 1.35° (`looks/glare.png`):

| Scattered | Shadow, 99th percentile code: film start / 14 r_g / photon sphere / film end | Third-order image over its dark side | Brightest star's halo | Disk contrast, 14 r_g |
| --- | --- | --- | --- | --- |
| off | 0 / 0 / 0 / 0 | — | 0.19° | 0.205 |
| 3% | 5 / 2 / 8 / 29 | 306 | 0.47° | 0.201 |
| **4.5%** | 7 / 4 / 12 / 37 | 208 | 0.47° | 0.200 |
| 6% (I6-DEV) | 9 / 5 / 15 / 43 | 160 | 0.56° | 0.198 |
| 8% | 12 / 6 / 19 / 51 | 118 | 0.56° | 0.196 |
| 6%, more core / more halo | 6 / 4 / 12 / 35 and 12 / 6 / 18 / 49 | 240 / 121 | 0.47° / 0.56° | 0.200 / 0.197 |

The median shadow code is 0–1 in every case. 4.5% is the weakest setting that still gives bright stars a clear halo at the film's start, and it makes the photon image 30% clearer than 6%. 3% is nearly the same; this is a close call.

## 7. The sphere (section 12)

`tools/cinema02_sphere.py`, R1's glare. Fields of Gaussian spots have a closed-form halo, so the reference is exact. Each field was turned to nine orientations **before** the display pipeline: equator, seam, latitudes 45°, 80°, 85°, 89°, zenith, nadir and the seam at −80°.

| Field | Scattered light | Total output light | Halo error, rms |
| --- | --- | --- | --- |
| Three stars | 0.998–0.999; 0.968 at the poles | ≥ 0.9986 | 2–3%; 5% at the poles |
| Narrow arc | 0.997–0.999 | 0.9999 | 1–2% |
| Extended surface | 0.998–0.999 | 0.9999 | 0.3–0.6% |
| 3,000 stars | 0.999 | 0.9999 | 2–3% |
| Uniform sky | 0.9993–0.9999 everywhere | — | — |

**The visible result.** The same perspective view was extracted from every orientation and compared with the equator's, with glare and without. Largest difference, in 8-bit codes:

| | With glare, p99 / maximum | Without glare |
| --- | --- | --- |
| Stars, worst orientation | 0.05 / 36 | 0 / 36 |
| Arc | 0.6 / 16 | 0.6 / 16 |
| Surface | 0.6 / 2.3 | 0.6 / 2.6 |
| 3,000 stars | 9.8 / 42 | 9.8 / 41 |
| Photon-sphere panorama turned to the seam, 85° and zenith (5-pixel mean) | 5.8 rms 1.4 | 6.5 rms 1.6 |

The differences are ordinary resampling of the panorama itself; the glare adds nothing measurable. CINEMA-01/01's 6% polar loss concerned scattered light only, for the five-component profile and a star exactly on the pole. For the selected glare it is 3% of 4.5%, or 0.14% of the star's light. **The architecture is kept unchanged.**

## 8. Signed light and headroom (sections 13, 14)

**Invalid negative luminance** (spectral-basis error) occurs in 0, 130, 15 and 6 pixels of a 4K frame at 14 r_g, the horizon, the interior and the film's end: at most 3 × 10⁻⁷ of the light. Setting it to zero before the glare changes the display by at most 5–27 ten-bit codes, at those spots in near-black sky. In a deliberately absurd case (one pixel of −5 in a sky of 0.001) it blackens 37 neighbours but stays finite. Negligible in practice; retained. Thousands of pixels with a *valid* negative component pass through untouched, as they should.

**Headroom.** Half float against float32, largest display difference in ten-bit codes:

| Case | Stored / limit | Difference |
| --- | --- | --- |
| 40 overlapping stars of 18,067 | 14% | 0.6 |
| Arc of 20,000, two pixels wide | 4% | 0.6 |
| Polar star of 200,000 | 5% | 0.3 |
| Mixed 10⁻⁴ to 10⁵ | 16% | 0.6 |
| Single 500,000 | 95% | 0.6 |
| Single 5,000,000 | **clipped** | 58; with headroom 64: 0.7 |

The scale is fixed (8), now configurable, and never changes per frame. I10 can raise it to 64 without a visible cost. `glare_peak()` reports the largest stored value against the limit. Faint-halo underflow is below 0.6 of a ten-bit code in every case.

## 9. Exposure (section 15)

**Convention:** total = the scene's own −0.5 EV (inside the stored radiance) + the look's. I6-DEV is −0.5 − 0.5 = −1.0 EV; R1 is −0.5 − 0.9 = **−1.4 EV**. They give the same median disk brightness, because R1's contrast step brightens midtones.

| R1 at 14 r_g | −1.25 | **−0.9** | −0.75 | −0.5 | −0.25 | 0 |
| --- | --- | --- | --- | --- | --- | --- |
| Median disk / brightest 0.1% | 17 / 71% | **22 / 78%** | 24 / 81% | 28 / 84% | 33 / 87% | 39 / 89% |
| Local contrast | 0.205 | **0.198** | 0.195 | 0.188 | 0.180 | 0.172 |
| Sky median code | 2 | **3** | 3 | 4 | 5 | 6 |

More exposure helps the sky and flattens the disk. −0.5 to −0.9 is the useful range; a headset may favour the brighter end. Fixed for the whole film.

## 10. Rear hemisphere (section 16)

R1's unmodified shadows. Where the rear light goes, stage by stage (`delivery/rear.json`):

| Rear hemisphere | 14 r_g | Photon sphere | Horizon | Film end |
| --- | --- | --- | --- | --- |
| Pixels with no light at all in the scene | 0 | 0.2% | 0.07% | 0.002% |
| Median scene brightness | 7 × 10⁻⁴ | 5 × 10⁻⁴ | 4 × 10⁻⁴ | 1 × 10⁻⁴ |
| Median after the display transform (of 1) | 4 × 10⁻⁴ | 3 × 10⁻⁴ | 2 × 10⁻⁴ | 0.7 × 10⁻⁴ |
| Below half a step: 8 bits / 10 bits | 0.1 / 0% | 23 / 3% | 32 / 10% | 52 / 34% |
| Share of the light kept after 8-bit / 10-bit encoding and decoding | 102 / 101% | 100 / 100% | 100 / 100% | 99 / 101% |

- **Physical:** the rear is dark because it is redshifted; almost every pixel still has some light.
- **Tone curve:** it keeps shadows linear. Exposure, not suppression, sets the level.
- **Quantisation** removes the faintest quarter to half of pixels in 8 bits, far fewer in 10. They carry about 1% of the light.
- **Compression** adds an error of 1–2 codes, larger than the faint background itself.
- **The display** decides most: a player using a pure 2.2 or 2.4 curve would remove nearly all of this (§11).

The toe stays unmodified. 10 bits is the one lossless improvement; the output code is the one worth testing in the headset.

## 11. The SDR delivery pipeline (section 17)

**Definition.** Scene-linear sRGB → look (glare, exposure, white balance, gamut, tone) → display-linear light, 0–1 → output code → R′G′B′ → Y′CbCr with the BT.709 matrix, limited range, 4:2:0, left-sited chroma → HEVC, tagged BT.709 for primaries, transfer and matrix.

**Viewing assumption:** an SDR display showing our code with the sRGB curve, in the dark. The BT.709 transfer tag is what YouTube asks for and what players expect. It does **not** mean the code follows the BT.709 camera curve, and it must not be changed to that curve.

**What a player does to it.** Error in stops, by display-linear brightness:

| Our code | Player decodes with | 0.2% | 1% | 5% | 18% | Extra midtone contrast |
| --- | --- | --- | --- | --- | --- | --- |
| **sRGB (current)** | sRGB | 0 | 0 | 0 | 0 | 1.00 |
| | pure 2.2 power | **−2.6** | −0.7 | −0.1 | 0 | 1.04 |
| | BT.1886 (2.4) | **−3.7** | −1.3 | −0.5 | −0.2 | 1.13 |
| | inverse camera curve | +1.5 | +1.2 | +0.6 | +0.3 | 0.85 |
| 1/2.2 power (option) | sRGB | +1.3 | +0.5 | +0.1 | 0 | 0.96 |
| | pure 2.2 power | 0 | 0 | 0 | 0 | 1.00 |
| | BT.1886 (2.4) | −0.8 | −0.6 | −0.4 | −0.2 | 1.09 |

The faint sky sits near 0.1–0.2%. **If the headset's player uses a plain 2.2 or 2.4 curve, most of it disappears**, and this has nothing to do with our tone curve. A 1/2.2 code halves the worst case among the three likely players. It is available (`transfer="power 2.2"`) and is letter D in the headset file. The default stays sRGB until someone looks.

**Calibration chart** (`delivery/chart.png`: greys, near-blacks, gradients, saturated, stellar and disk colours), encoded and decoded:

| Worst error in 8-bit codes | Greys | Near-black | Saturated | Stars | Disk | Steps in a 0–12% gradient |
| --- | --- | --- | --- | --- | --- | --- |
| 8-bit 4:2:0, CRF 16 | 0.8 | 0.6 | 1.7 | 1.8 | 1.7 | 34 |
| 10-bit before this iteration | **1.0** | 0.2 | 1.6 | 1.1 | 1.1 | 113 |
| **10-bit, corrected** | 0.14 | 0.14 | 0.4 | 0.5 | 0.4 | 113 |

**Defect fixed.** FFmpeg's scaler takes 65,280, not 65,535, as white for 16-bit RGB, so CINEMA-01/01's 10-bit files were 0.4% too bright: one whole code at white. `media.Encoder` now compensates, and a test guards it.

## 12. Dither and 10 bits (section 18)

Held 4K frames, two states; banding is the error left after averaging 5 × 5 pixels in smooth dark areas, in 8-bit codes.

| | Before encoding | CRF 16 | 15 Mbit/s |
| --- | --- | --- | --- |
| 8-bit, none | 0.16–0.18 | 0.35–0.41 | 0.56–0.57 |
| 8-bit, fixed | 0.09 | 0.29–0.35 | 0.52–0.54 |
| 8-bit, varying per frame | 0.09 | 0.34–0.38 | **0.63–0.69**, and 0.5 codes of flicker |
| 10-bit, none | 0.02 | 0.19 | 0.39–0.44 |
| **10-bit, fixed** | 0.02 | 0.19 | 0.40–0.44 |
| 10-bit, varying | 0.02 | 0.20 | 0.44–0.45 |

- **10 bits** halve what is left after high-quality encoding. At low bitrate the encoder dominates and the gain is a quarter.
- **Fixed dither** helps 8 bits and does nothing measurable in 10. It stays on because it is free.
- **Varying dither is worse:** the encoder smears or flickers it. Not used.
- **Our dither** is fixed in panorama pixels, so it turns with the sphere rather than with the viewer's head. It is computed from pixel position and a seed, so resume and replay give identical frames, and it has no feature at the seam.

**Moving frames** (30 real frames, 1920 × 960). 10 bits against 8 at CRF 16: background error 1.5 against 1.6 codes near the disk and 1.3 against 1.4 at the film's start; flicker in black areas 0.07 against 0.08 and 0.02 against 0.03. At the equivalent of 60 Mbit/s for 8K, errors roughly double in both. Temporal variation of the disk after decoding stays at 0.068–0.069, against 0.076 before.

**10 bits is recommended as the master.** Its advantage is real in smooth dark areas and small elsewhere.

## 13. Bright stars and chroma (section 19)

4K, film start, brightest 0.3% of sky pixels, errors in 8-bit codes:

| | Brightness | Colour | Saturation kept, coloured stars |
| --- | --- | --- | --- |
| 8-bit RGB, no video | 0.2 | 0.3 | 100% |
| 4:4:4 lossless, 10 / 8 bits | 0.1 / 0.4 | 0.1 / 0.5 | 100% |
| **4:2:0 lossless**, 10 / 8 bits | 0.1 / 0.4 | **9.7 / 9.7** | **41%** |
| 4:4:4, CRF 16 | 2.3 | **8.5** | 60% |
| 4:2:0, CRF 16 (delivery) | 2.2 | 12.3 | 25% |
| 4:2:0 lossless, read with the wrong chroma position | 0.1 | 9.6 | 41% |

**CINEMA-01/01's attribution was half right.** Bit depth is indeed irrelevant (under 1 code). But colour subsampling and compression each cost about the same. Chroma position does not matter for stars this small.

**Angular size helps.** In one crop, seen at the same 0.094° per pixel, an 8K 4:2:0 image keeps 70% of coloured stars' saturation and a 4K one 49%. So delivery resolution does more for star colour than bit depth. No star was enlarged or recoloured. The limitation goes to I7 and I11.

## 14. Disk edge (section 20)

`disk_edge_exact` stays on. Two million random footprints, float32 against float64:
- Beyond the edge, exact arithmetic gives **zero** coverage (4 × 10⁻¹⁰ in float64). Float32 gives up to 0.0009 within 30 r_g, 0.007 to 100, 0.1 to 1,000 and 0.2 beyond.
- The correction sets exactly those to zero and changes **nothing** inside the edge.

Clarifying CINEMA-01/01's table: its "typical residue" (10⁻⁷ to 10⁻⁹) is the faint trace over most affected pixels; its "largest" (0.011–0.043) is the single most-changed pixel, among 2–12 visible ones; "changed pixels" (0.1–1.8 million) counts every pixel whose value moved at all.

**The inner edge** is not a residue. The model's temperature falls to zero at 6 r_g, so the disk really emits less than 10⁻⁶ of its peak within 0.004 r_g of it. Those are the faint pixels that remain. Calibrated absolute presentation is still not claimed (I8, I9).

## 15. Native comparisons (section 21)

`native/`: A = `I6-DEV`, B = `I6-R1`, C = the artistic warm grade, D = R1 with the 2.2 code. 1024 × 1024 crops of 8K frames, 100° views (50° at the film's start), rear views, whole spheres, and R1 at the seam, zenith and nadir. Identical scene radiance in all; settings above.

## 16. Motion (section 22)

Four matched clips, 0.5 s at 60 FPS, 1920 × 960 panoramas, production schedule; `I6-DEV` above, `I6-R1` below (`motion/*.mp4`). Variation is the per-pixel second difference on the disk, p99. The same measure on the scene-linear light is the reference: what the scene itself does.

| Clip | Scene itself | I6-DEV | **I6-R1** | R1 without glare | R1 without dither |
| --- | --- | --- | --- | --- | --- |
| Close disk | 0.080 | 0.055 | **0.076** | 0.079 | 0.076 |
| Film start | 0.003 | 0.007 | 0.007 | 0.007 | 0.007 |
| Horizon | 0.003 | 0.007 | 0.008 | 0.008 | 0.008 |
| Film end | 0.012 | 0.008 | 0.009 | 0.010 | 0.009 |

- **Close up, R1 varies more because it compresses less.** It passes on 94% of each change (median), I6-DEV 68%. In this clip neither look exceeds the scene's own variation, so this is real motion made visible.
- **At the film's start and the horizon** both looks vary about twice as much as the scene itself. The disk barely changes there, and these clips are 8-bit, so rounding steps are the likely cause; a 10-bit clip was not measured.
- **Glare** lowers the variation slightly (up to 4%); **dither** does not change it.
- **Whole-frame mean:** no step above 0.03%.
- **Drifting star:** largest halo jump 0.2%, as before.

These clips were measured at 1920 × 960, not at 8K.

## 17. Headset comparison (section 23)

In `renders/refinements/CINEMA-01/02/quest/`, HEVC Main level 6, 8-bit 4:2:0, 30 fps, BT.709, both spherical tags, 64 s, held scenes:

| File | Size | In the ZIP |
| --- | --- | --- |
| `cinema-01-02-comparison-7680x3840-mono-360.mp4` | 61.9 MB, 7.7 Mbit/s | no |
| `cinema-01-02-comparison-7200x3600-mono-360.mp4` (Meta's recommended maximum) | 57.1 MB, 7.1 Mbit/s | no |
| `compact-3840x1920-mono-360.mp4` (a 4K copy, for convenience; not for judging detail) | 16.4 MB | yes |

Four places, each shown in four versions for four seconds, in this order. A small letter sits 48° below the forward direction.

| Letter | Presentation | | Seconds | Place |
| --- | --- | --- | --- | --- |
| A | `I6-DEV` (last iteration) | | 0–16 | film start |
| B | **`I6-R1`, refined** | | 16–32 | 14 r_g |
| C | **ARTISTIC:** warm disk, natural sky | | 32–48 | photon sphere (look right) |
| D | `I6-R1` with the 2.2 output code | | 48–64 | film end (look right) |

**What to look for:** does the disk in B seem to emit light, compared with A; are faint stars visible in B or only in D (that tells us how the player decodes); is D washed out; is C attractive or false; is the view behind too dark.

Geometry, material and stars are identical throughout. Decoded and checked on this computer only; **no device validation is claimed.** Meta's page does not list 7680 × 3840, so try the 7200 file first if playback stutters.

## 18. Performance (section 24)

RTX 3050 (`GL_RENDERER` checked), 7680 × 3840, production schedule, warm frames, one process each, control first and last.

| | Frame, 14 r_g | Frame, photon sphere | Display step | of which glare | Peak GPU memory |
| --- | ---: | ---: | ---: | ---: | ---: |
| `I6-DEV` | 4.88 s | 26.88 s | 0.107 s | 95 ms | 2,084–2,135 MiB |
| **`I6-R1`** | 4.89 s | 26.80 s | 0.107 s | 95 ms | 2,099 MiB |
| `I6-R1`, 10-bit | 5.31 s | 27.33 s | 0.108 s + 0.50 s readback | 96 ms | 2,064–2,214 MiB |

Gamut, balance, curve, code and dither together take 7 ms. R1 costs nothing extra. The 10-bit readback is left to I10.

## 19. Regression (section 26)

| Check | Result |
| --- | --- |
| CINEMA-01/01 freeze, 81 values; its display freeze, 7 cases | reproduced exactly |
| LIGHT-01/01, LIGHT-01/02 and I5 freezes; sky01, sky02, sky02g | reproduced exactly |
| CPU suite / full suite with OpenGL | 165 passed, 51 skipped / 216 passed |

`tests/test_cinema02.py` adds seven tests: presets and full-size digests, 10-bit level accuracy, the curve (rising, shadows unchanged, never clipping), invalid light, the 2.2 code, headroom, deterministic dither. Resume is covered by the existing suite. The strong-field stellar and crossing-5+ cases are untouched.

**Crossing 5+ under R1**, 4K: removing it changes up to 46 codes at the horizon (39 in I6-DEV) and 15 at the film's end (8), in 6–8 pixels. Its known 20% excess is worth up to 7 codes in 4 pixels. R1 makes the defect slightly *more* visible; it stays with I10.

## 20. Preferred configuration

`PRESETS["I6-R1"]` (full size; digest `2ad4b83b69dc5ec3`):

```
python -m cosmic_engine.offline --preset I6-R1 --shot cut-14rg --out <folder>
```

| | I6-DEV | **I6-R1** |
| --- | --- | --- |
| Physics | I5-B, `disk_edge_exact` | the same |
| Glare | 6%, compact | **4.5%**, compact |
| Exposure (look + scene) | −0.5 − 0.5 EV | −0.9 − 0.5 EV |
| White balance | 50% | **40%** |
| Curve | balanced, α = 0.5 | **extended, white 2, soft limit, contrast 1.15, α = 0.8** |
| Highlight desaturation | from 0.75 | 35% from 0.6, easing above 0.8 |
| Code, dither | sRGB, fixed | the same |
| Master | 8-bit HEVC | **10-bit HEVC** recommended |

**My view of I6.** The presentation is close to final for the present disk. Closing it needs two things I cannot provide: the reviewer's judgement of R1, and one look through a headset, mainly for brightness, the faint sky and the output code.

**Remaining work for CINEMA-01/03, if wanted:** adjust exposure, contrast and code to headset feedback; decide whether the warm grade by light source is worth a second accumulation target.

## 21. Limitations

- Every visual judgement here is from a monitor.
- Contrast 1.15, white 2, 40% and 4.5% are artistic choices within measured ranges.
- R1 darkens the faint sky by one code at 14 r_g, and the brightest part of the warm M-giant arc at the photon sphere turns paler than in I6-DEV.
- The white point, exposure and curve suit the present compact disk; I8 must revisit them.
- How any player decodes our code is unknown until tested.
- YouTube's transcoding was not tested. Encodes here are 4K or smaller, or held.

## 22. Preserved for later phases

I7: full-film and strong-field stellar temporal convergence; encoding under motion. I8: the outer disk with its reach, occultation, material, flux bounds and normalisation; clocks; then white point and exposure. I9: temperature floors, populations, the phenomenological material, absolute photometry. I10: strong-field stars, forward mapping, crossing 5+, higher orders, scheduling, 10-bit readback. I11: headset playback, resolution, codec, comfort. None of this is hidden or helped by post-processing.

## 23. Restoring the baseline

Use `I6-DEV`, or leave `display` at `legacy`. To remove the iteration, check out `32ca9a7`.

## 24. Files

**Engine:** `cinema.py`, `shaders/cinema_present.frag`, `media.py`, `offline.py`. **Tools:** `tools/cinema02_{control,frames,looks,sphere,delivery,final,bundle}.py`. **Data:** `tools/data/cinema01_freeze/cinema01.json`. **Tests:** `tests/test_cinema02.py`.
