# TEMPORAL-01 / 01 — Temporal convergence, numerical stability and motion-delivery foundations

**Status:** delivered for independent review (2026-12-12). Branch `temporal-01-iteration-01` from `1614f2b`. Opens I7. Scene-linear radiance, `I6-REF` and every earlier preset are unchanged: the frozen I6 temporal baseline replays bit for bit after the changes. The interactive default is unchanged.

Artifacts: `renders/refinements/TEMPORAL-01/01/`; bundle `independent-review.zip`. All GPU work on the NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked in every process). **Nothing was viewed in a headset or uploaded.**

## Summary

| Question | Answer |
| --- | --- |
| Is the production temporal integration correct? | Yes, in its order: scene-linear radiance is averaged over a box shutter and presented once. Rebuilding a frame from its samples reproduces the renderer to 2 × 10⁻⁷. |
| Is it converged? | Against a 64-sample reference (itself checked against trapezoid and Simpson rules on the same 129 samples): **0.03–0.15% at p99** in all 11 windows across the journey, **0.05–0.30 of a 10-bit code** after the I6 look. Its frame-to-frame change is 0.07–0.42 codes at p99; the scene's own change is 18–89 codes. |
| Where does it fail? | **Shadow edges**: 1–8.5% at p99 relative, up to 50 codes at single pixels. Second, the R3 field reuse, which adds as much error as the quadrature at 14–30 r_g. Both are below visibility at p99; both are named, measured and preserved. |
| Are 16 samples needed in the strong field? | No measured case needs them: 4 exact-field samples give 0.09–0.17% at p99 there (16 give 0.03–0.11%). The 16-sample ramp costs about two-thirds of the film's render time. **Not changed in this iteration**; a reduced schedule is the first proposal for TEMPORAL-01/02. |
| What dominates the difference from a better image? | **Spatial sampling of stars**, by far. A star is drawn as a Gaussian the width of the sample footprint, so its image keeps sharpening with more sub-pixel samples (8 × 8 against 16 × 16: 127% p99 in the distant view, 27× at the photon sphere). The disk and the diffuse sky converge normally. This is the I10 stellar problem, not a temporal one. |
| Do stars pop? | Mostly no: single stars keep 99.1–99.99% of their exact flux, frame after frame. **One preserved failure**: a compact star image at the photon sphere and the horizon keeps only 67–92% of its flux, jumping by up to 21% between frames. Assigned to I10. |
| Is the journey continuous? | Yes. Radius and proper time are strictly monotonic. No flash at the horizon: the sphere's light changes by 0.04% per 0.05 s across it. The film clock's *acceleration* steps at 240 s by design (cinematic time compression); its rate is continuous. |
| Does the material step? | No. Births and deaths use a sin² envelope; the field is regenerated per sample (or stratum). Disk time all but stops after the horizon (cinematic clock). The whole disk is evaluated at one time (no retarded emission time). |
| Encoding | Compression dominates the delivered error: 3–7 ten-bit codes RMS against 0.4 for the conversion alone, and 2–4 codes of frame-to-frame residual, about 10× the render's own temporal error. 4:2:0 alone halves star colour saturation. CRF 12 or 240 Mbit/s keeps materially more than the current CRF 16 or 120 Mbit/s. On real 8K frames the standard x265 settings beat the "light" ones on both error and memory (8.3 against 9.6 GiB committed), reversing CINEMA-01/03's sliding-picture result. |
| Workflow | Render to short lossless segments (FFV1 10-bit, 29 MB a frame), encode the delivery once from them. Section 14. |
| Resume | Fixed two defects: 10-bit frames could not be written in the resumable per-frame mode, and a sidecar cut short by a kill crashed the resume. Both fixed and tested by killing a real render. Joined segments lose their 360° tags (re-tag after joining) and pulse in quality at every segment start. |
| Regression | Fixed a VRAM leak: every renderer closed in one process kept 331 MiB of VRAM (pyglet's shadow window). This was the source of the teardown exceptions in the GL logs. CPU 176 passed; GL 233 passed (two first failed only for memory, beside an 8K analysis). All freezes exact. |
| Recommendation | Accept the temporal methodology and infrastructure. TEMPORAL-01/02: shadow-edge integration, the schedule, R3's error, and the delivery encoder settings. |

## 1. Audit of the temporal implementation (section 5)

Read from the source (`cosmic_engine/offline.py`, `infall.py`, `flow.py`, `cinema.py`, the shaders), not from earlier reports.

| Item | What the code does |
| --- | --- |
| Frame timestamp | Frame `i` is film time `t = i / 60` (`render_segment`). The film has frames 0–17,999. |
| Frame centre | The exposure is centred on `t`; near the film's ends it is shifted to stay inside [0, 300] s and the shift recorded (`exposure_shift_s`). Only frame 0 is shifted, by 1/240 s. |
| Shutter | Box, 180° (`shutter_degrees`): 1/120 s at 60 FPS. Equal weights. |
| Sample count | `samples_at(t)`: 4; 8 from 215.584 s; 16 from 216.584 s (the observer crosses 5 r_g at 217.584 s; 2 s ramp). A function of **film time only**, set from a radius: a heuristic, not a measured error. Over the film: 12,936 frames at 4, 60 at 8, 5,004 at 16. |
| Sample positions | Stratified midpoints (k + ½)/n, identical in every frame. No jitter, no random numbers. |
| Observer | Radial free fall from rest at infinity, from 60 r_g (`RadialInfall`). Film time maps to proper time through `InfallTimeline`: a cubic blend before the horizon (240 s), linear after. Every temporal sample evaluates proper time, radius and camera at **its own** time. The camera's orientation is fixed per shot; nothing rotates during the film. |
| Disk material | Disk time = proper time / 4, per sample. The 4096² field is regenerated on the GPU for a disk time (`flow.update`); filament records per generation with a sin² birth-and-death envelope (no popping). |
| Field reuse (R3) | `I6-REF` uses `field_reuse = adaptive`: the exposure is split into m strata (m = the inner edge's displacement in field texels, rounded up, capped at the sample count); each sample uses its stratum's field. **Camera and observer are per sample; the material is per stratum.** m is 1 in 5,925 frames, 2 in 5,038, 3 in 7,037. |
| Sky | Static in the world; its image depends on the observer's radius only and is recomputed per sample. Explicit stars: a fixed set of the 4,096 brightest (no per-frame selection). Per pixel, the blend between cell kernels, the explicit walk and the mean map depends on the lensed footprint (`coverage`, a smoothstep), so it changes as images stretch. |
| Spatial sampling | 2 × 2 stratified offsets, identical every frame, each with a ½-pixel footprint (`footprint_scale = 1/s`). The field is shared by a sample's spatial passes. |
| Geodesics, orbit tables | Per pixel and sample in the shader for `line-emission-exact` (production). The float64 orbit tables exist only for the RING-01/03 quality modes; not used by `I6-REF`. |
| Adaptive scheduling | Only the film-time ramp and R3. No screen-space motion, angular velocity or error estimate. |
| Accumulation | Each sample's scene-linear radiance (float32 scene target) is added with weight 1/(n s²) into an RGBA32F target by GPU blending. |
| Display order | Once per frame, on the accumulated light: glare, exposure, white balance, gamut, tone curve, code, dither. No gamma-encoded or tone-mapped averaging. |
| Output | `I6-REF`: half-float display frame, read back, scaled to uint16. Dither: a fixed per-pixel pattern (seed 0), identical every frame. |
| Resume | Per-frame PNG + JSON sidecar keyed by the configuration digest, or streamed segments keyed by digest, codec and frame range. |

**Consistency of a sample's state.** Observer, camera, sky and lensing belong to the sample's own time. The material belongs to its R3 stratum's centre, so within a stratum the disk and the observer are up to half a stratum apart. That approximation is measured below (field reuse).

**Source time.** The renderer evaluates the whole disk at one global disk time per sample: an **instantaneous-field approximation**. It is not retarded emission-time rendering. The far side, higher-order images and the near side show the same material age, although their light left at different times; near the photon sphere the delay between image orders is of order 10–20 r_g/c. The cinematic clock (disk time = proper time / 4) is also artistic. Both matter for scientific review (I9) and for the physical material clock (I8); neither creates a temporal discontinuity.

## 2. Frozen I6 temporal baseline (section 4)

`tools/temporal01_freeze.py`, record `tools/data/temporal01_freeze/i6_temporal.json`. Recorded with the unchanged renderer and replayed exactly twice, the second time after the teardown fix (`logs/freeze-verify*.log`).
- **Sequences** (production path at 2048 × 1024, schedule, R3 and 2 × 2 as in production): film start (frames 0–2, with the exposure shift), the 4 → 8 step (12935–12937), the photon sphere (13682–13684), the horizon (14399–14401), the end (17997–17999).
- **Per frame:** timestamps, observer states, disk times, sample and field times, spatial offsets, digests; SHA-256 of all 704 individual temporal-and-spatial sample images (float32), the accumulated scene-linear frame, the unquantised display frame (half float) and the 10-bit output.
- **Controls:** the 8-bit output of `I6-REF`, `I6-R1` and `I6-DEV` at the same frames; the decoded planes of every sequence encoded (hevc-light10, or hevc-master for 8 bits).
- Full-size digests: `I6-REF` `f1c79254b16d4052`, unchanged. All earlier freezes (CINEMA-01/01–03, LIGHT, SKY, display) are rerun by the regression suite (section 18).

## 3. What a frame is (section 6)

These definitions come before any convergence measurement. They are implemented in `cosmic_engine/temporal.py`.

- **Instantaneous image I(t).** Scene-linear radiance at one film time: one observer state, one camera, one disk time.
- **Exposure-integrated frame.** F(t₀) = (1/T) ∫ I(t) dt over [t₀ − T/2, t₀ + T/2], with T = shutter/360/fps. This is the production target: a box shutter, integrated in scene-linear light, then presented once.
- **Temporal quadrature.** An estimate of F from samples of I at chosen times. Production uses the midpoint rule with n = 4, 8 or 16.
- **Motion blur.** What F shows that I(t₀) does not. It is a presentation choice, fixed by T. A 0° shutter means F = I(t₀): no blur, and no quadrature error.
- **Temporal supersampling.** More samples of the same F. This reduces quadrature error only; the target stays the same.
- **Same-time numerical samples.** Several evaluations at one timestamp: the 2 × 2 spatial samples, and the R3 field shared within a stratum. These reduce spatial error, or approximate the material. They do not integrate over time.

**Convergence tests hold T fixed.** Changing the shutter changes F; the shutter study (section 7) treats it as a presentation choice, not as convergence.

**The reference.** For each frame, 129 instantaneous images at fractions j/128 of the exposure. From the same samples this grid gives exactly:
- the midpoint rules for n = 1, 2, 4, …, 64;
- the 128-step trapezoid rule;
- Simpson's rule.

The reference is the 64-sample midpoint. Its own error is estimated from its distance to the trapezoid and Simpson rules on the same grid. Every grid sample regenerates the disk field at its own time (exact field). The production frame is rebuilt from its own samples and R3 field strata, then compared with the reference. Its deviation from the exact-field n-sample midpoint is the error added by field reuse.

**Accumulation and ordering.** The code averages radiance before any display step. No gamma-encoded or tone-mapped frames are averaged. This is verified: rebuilding the production frame from its samples in float64 reproduces the renderer's float32 accumulation to 2 × 10⁻⁷ relative (`validate/`).

**Error.** error = candidate − reference, in scene-linear radiance.
- Relative luminance error uses the guard max(Y_ref, Y_floor), with Y_floor = 0.0028. That is the scene luminance I6 shows at display-linear 0.0015, the near-black level an LCD headset cannot separate (CINEMA-01/03). So relative errors in almost-black pixels cannot dominate.
- Also reported: chromaticity (rg) error where the reference is above the floor, the error integrated over the region, maximum and high percentiles, and the first and second differences of the residual over frames.
- Regions come from the RING-01/01 component views at the frame centre: direct disk, higher-order disk (crossings 2 to 5+), stars, diffuse sky. Each pixel is assigned to its dominant component. Shadow boundaries are pixels within 2 px of a change between captured and escaping rays. Near-black pixels are those below the floor.

## 4. The full journey (section 10)

`tools/temporal01_survey.py survey`: the whole sphere at 2048 × 1024, every 2 s over 300 s plus dense times around the schedule step (every 0.25 s, 214–219 s), the photon sphere (every 0.5 s), the horizon (every 0.05 s, 239–241 s) and the end; 230 times. Per time: a 17-sample grid over the exposure, the next frame, the component views, the production schedule and R3 strata. Charts: `figures/survey-*.svg`, `figures/observer-*.svg`.

| Stretch | Mean light (scene units) | Light change, fastest | 4-sample error, p99 (vs 8) | Frame-to-frame change, p99 |
| --- | --- | --- | --- | --- |
| 0–100 s (60 → 37 r_g) | 0.009–0.014 | slow | ≤ 0.03% | ≤ 1.2% |
| 100–200 s (37 → 9 r_g) | 0.014–0.13 | 4.8%/s at 162 s | ≤ 0.06% | ≤ 17% |
| 200–217.5 s (9 → 5 r_g) | 0.08–0.13 | 4.7%/s at 212–215 s | ≤ 0.09% | ≤ 25% |
| 217.5–240 s (5 → 2 r_g) | 0.07–0.12 | — | ≤ 0.12% | ≤ 23% |
| 240–300 s (2 → 0.75 r_g) | 0.12–0.19 | — | ≤ 0.12% | ≤ 7.8% |

- **No flash, no step anywhere.** Across the horizon the sphere's light changes smoothly (0.11679 → 0.11705 between 239.85 and 240.15 s) and its component shares change by less than 0.1%.
- **Higher-order images** carry at most 5.3% of the sphere's light.
- **Motion at 8K is slow on this trajectory**: the shadow edge moves at most 0.29 px per frame (228.6 s); the far-field aberration of stars at most 2 px per frame (232.5 s). The material's inner edge moves at most 2.3 field texels per exposure (80 s) and 0.03 after the horizon.
- **Difficult regions:** the close approach (100–240 s), where frame-to-frame change is largest; shadow edges throughout; strong-field stars.
- **Recommended reference windows** for later iterations: the 11 windows below (all re-runnable), plus 212–216 s (fastest light change) and the shadow-edge crops of the photon sphere and the horizon.

## 5. Temporal reference convergence (section 8)

`tools/temporal01.py windows`. Native 8K crops (7680 × 3840 panorama, yaw 0): 1024 × 512 around the hole far out, two 512 × 512 crops on the critical curve from 5 r_g in; the rear across the longitude seam; zenith and nadir bands at the photon sphere. Five consecutive frames per window, one crop layout per window. For each frame: 129 exact-field instantaneous images, the production frame from its own samples and strata, component views, a 4 × 4 spatial image at the frame centre, and for the middle frame a joint reference (16 samples × 4 × 4). The crop sampler matches the production renderer to 2 × 10⁻⁷ relative (`validate/`).

**Convergence of the nested midpoint rules**, p99 relative luminance error against the 64-sample reference (charts `figures/convergence-*.svg`):

| Window | n = 1 | 2 | 4 | 8 | 16 | 32 | Reference uncertainty (Simpson vs 64) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| distant (centre) | 0.090% | 0.036% | 0.019% | 0.012% | 0.008% | 0.006% | 0.001% |
| intermediate (centre) | 0.381% | 0.096% | 0.033% | 0.017% | 0.011% | 0.007% | 0.002% |
| cut-14rg (centre) | 0.637% | 0.179% | 0.077% | 0.041% | 0.022% | 0.014% | 0.003% |
| close-disk (centre) | 0.369% | 0.161% | 0.092% | 0.054% | 0.031% | 0.018% | 0.004% |
| ramp-4to8 (ring) | 0.649% | 0.273% | 0.150% | 0.092% | 0.054% | 0.034% | 0.008% |
| strong-4.9 (ring) | 0.693% | 0.277% | 0.154% | 0.092% | 0.053% | 0.031% | 0.007% |
| photon-sphere (ring) | 0.859% | 0.314% | 0.162% | 0.098% | 0.057% | 0.034% | 0.008% |
| horizon (ring) | 0.285% | 0.166% | 0.091% | 0.048% | 0.028% | 0.020% | 0.005% |
| late-1.75 (ring) | 0.307% | 0.183% | 0.105% | 0.061% | 0.037% | 0.027% | 0.007% |
| interior-1.0 (ring) | 0.436% | 0.249% | 0.144% | 0.082% | 0.054% | 0.036% | 0.010% |
| end (ring) | 0.560% | 0.304% | 0.173% | 0.101% | 0.065% | 0.051% | 0.014% |

The reference's own uncertainty is 10–20× below the production error everywhere. Error falls roughly as 1/n to 1/n^1.5: the integrand is smooth except at moving edges.

**Production against the reference** (all regions; per-region tables in `summary.json`):

| Window | r (r_g) | n | R3 strata | Region | Production p99 | 4-sample exact-field p99 | Field reuse p99 | Shadow edge p99 | Display p99 (10-bit codes) | Display max | Residual change per frame, p99 (codes) | Scene change per frame, p99 (codes) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| distant | 58.98 | 4 | 2 | centre | 0.026% | 0.019% | 0.024% | 1.0% | 0.05 | 28.7 | 0.07 | 18.3 |
| intermediate | 30.00 | 4 | 3 | centre | 0.122% | 0.033% | 0.096% | 5.2% | 0.23 | 38.4 | 0.36 | 48.9 |
| cut-14rg | 14.00 | 4 | 2 | centre | 0.152% | 0.077% | 0.097% | 6.1% | 0.25 | 49.6 | 0.40 | 56.2 |
| close-disk | 8.00 | 4 | 1 | centre | 0.104% | 0.092% | 0.022% | 8.5% | 0.17 | 39.3 | 0.25 | 37.0 |
| close-disk | 8.00 | 4 | 1 | seam | 0.010% | 0.010% | 0.000% | — | 0.00 | 1.5 | 0.00 | 1.8 |
| ramp-4to8 | 5.42 | 8 | 1 | ring | 0.130% | 0.150% | 0.079% | 5.3% | 0.30 | 37.4 | 0.42 | 68.4 |
| strong-4.9 | 4.90 | 16 | 1 | ring | 0.095% | 0.154% | 0.069% | 3.4% | 0.19 | 11.9 | 0.25 | 74.5 |
| photon-sphere | 3.10 | 16 | 1 | ring | 0.066% | 0.162% | 0.030% | 3.0% | 0.15 | 11.2 | 0.21 | 88.9 |
| photon-sphere | 3.10 | 16 | 1 | seam | 0.002% | 0.005% | 0.000% | — | 0.00 | 8.8 | 0.00 | 1.2 |
| photon-sphere | 3.10 | 16 | 1 | zenith | 0.013% | 0.035% | 0.000% | — | 0.01 | 1.3 | 0.01 | 25.2 |
| photon-sphere | 3.10 | 16 | 1 | nadir | 0.014% | 0.040% | 0.000% | — | 0.01 | 2.1 | 0.01 | 29.1 |
| horizon | 2.00 | 16 | 1 | ring | 0.030% | 0.091% | 0.009% | 1.4% | 0.06 | 7.6 | 0.09 | 14.4 |
| late-1.75 | 1.75 | 16 | 1 | ring | 0.037% | 0.105% | 0.009% | 2.8% | 0.08 | 20.9 | 0.11 | 16.1 |
| interior-1.0 | 1.00 | 16 | 1 | ring | 0.054% | 0.144% | 0.007% | 1.2% | 0.10 | 24.8 | 0.14 | 27.4 |
| interior-1.0 | 1.00 | 16 | 1 | seam | 0.000% | 0.001% | 0.000% | — | 0.00 | 0.1 | 0.00 | 0.1 |
| end | 0.75 | 16 | 1 | ring | 0.065% | 0.173% | 0.006% | 1.4% | 0.11 | 35.0 | 0.17 | 35.9 |
| end | 0.75 | 16 | 1 | seam | 0.000% | 0.001% | 0.000% | — | 0.00 | 0.1 | 0.00 | 0.1 |

Readings:
- **Production is below visibility at p99 everywhere**: 0.05–0.30 ten-bit codes. Its frame-to-frame change (0.07–0.42 codes) is 100–400× smaller than the scene's own motion.
- **Single-pixel maxima** reach 8–50 codes, at shadow edges and at stars on them (maps `figures/*-production-residual.png`).
- **Shadow edges** are the hardest region: 1–8.5% at p99 relative, and a thin bright line on every residual map. Integration across a moving occulting edge is the first target for TEMPORAL-01/02.
- **R3 field reuse** contributes 0.02–0.10% at p99: as much as the quadrature itself at 14–30 r_g (where strata < samples). Its errors follow the material's texture (maps).
- **The 4 → 8 step** (frame 12936) lowers the production error from 0.18% to 0.13% p99 without any visible change: the target is the same.
- **Seam and poles** converge like everything else (0.0003–0.014% p99).

## 6. Spatial against temporal error (section 8)

`tools/temporal01_survey.py spatial`: one instant, s × s sub-pixel samples, s = 1–16, by component (`spatial/spatial.json`). p99 relative difference from s = 16:

| Case | Component | s = 1 | 2 (production) | 4 | 8 | Total light, s = 2 |
| --- | --- | --- | --- | --- | --- | --- |
| distant | diffuse sky | 0.67% | 0.25% | 0.08% | 0.02% | +0.003% |
| distant | disk | 10% | 3.2% | 0.7% | 0.12% | +0.16% |
| distant | stars | 1040% | 855% | 397% | 127% | −0.06% |
| intermediate | diffuse / disk / stars | 2.3% / 9.9% / 781% | 0.7% / 2.5% / 394% | 0.2% / 0.6% / 135% | 0.07% / 0.24% / 49% | +0.03% / +0.05% / −1.9% |
| photon sphere | diffuse / disk / stars | 2.3% / 6.2% / 177× | 1.2% / 1.7% / 225× | 0.6% / 0.5% / 165× | 0.2% / 0.14% / 27× | +0.09% / +0.02% / +1.8% |

- **The disk and the diffuse sky converge normally**, and production's 2 × 2 is within 0.25–3.2% of 16 × 16 at a single instant, far more than the temporal error.
- **Stars do not converge with spatial sampling.** The kernel width is the sample's footprint, so with more samples a star's image shrinks toward a point and pixel values keep changing; only the flux is kept (within 0.06–1.9%). Whether a star covers one pixel or nine is a definition of the renderer, not an error to integrate away.
- **Joint reference:** production against 16 temporal × 4 × 4 spatial samples differs by exactly the spatial difference (e.g. distant 88% p99, all of it stars); production against the temporal reference by 0.03%. Spatial error is not mistaken for temporal error here.
- Under motion the same definition shows as **star twinkle**: star pixels change by 49–83% at p99 between consecutive frames in the strong field, whatever the shutter (section 7). I10's forward-mapped stellar images must define the image independently of the sample count.

## 7. Frame rate and shutter (section 7)

`tools/temporal01_survey.py shutter`: one 129-sample grid over a 360° exposure (1/60 s) holds the instantaneous image and the 90°, 180° and 360° references; 60 FPS 360° is also exactly 30 FPS 180°. Detail energy (Laplacian) relative to the instantaneous image, and star peaks:

| Case | Disk detail at 90° / 180° / 360° | Higher-order detail at 180° / 360° | Star peaks at 360° |
| --- | --- | --- | --- |
| distant | 99.95% / 99.8% / 99.3% | 99.99% / 99.96% | −0.0004% |
| close disk (8 r_g) | 99.6% / 98.4% / 93.8% | 99.5% / 98.1% | −0.11% |
| strong field (4.9 r_g) | 99.7% / 98.9% / 95.6% | 98.9% / 96.2% | −0.34% |
| photon sphere | 99.7% / 99.0% / 96.0% | 98.6% / 95.5% | −0.54% |
| interior (1 r_g) | 100% / 100% / 99.9% | 99.0% / 97.4% | −0.07% |

- On the film clock **every shutter shows nearly the instantaneous image**: per-frame motion is sub-pixel, so motion blur is not visible and does not hide aliasing (frame-to-frame change is the same at all shutters).
- The 180° shutter costs at most 1.6% of disk detail; 360° (or 30 FPS) up to 6%.
- **No shutter is selected.** On this trajectory the choice barely matters; it should be revisited with the I8 journey, whose speeds may be very different. A 0° shutter would remove all quadrature error (and its cost) at the price of exact strobing of fast features, which this trajectory does not have.
- Headset-like views: the crops are near the equator, where the panorama is close to a perspective view; full headset sampling remains I11.

## 8. Stellar temporal diagnostics (section 11)

`tools/temporal01_stars.py`. **Single stars** (`stars/single.json`): one-star catalogues with the production hybrid packing (sky02g, geometric), rendered at native 8K through the production integration and through the exact single-star evaluation (`sky_solo`), at 30 consecutive frames of the strong field, the photon sphere, the horizon and the interior. Five stars: behind the hole at 2° and 9°, at 30° from it, at the rear seam, and near the zenith.

| Star | Production / exact flux (min–max over frames) | Largest frame-to-frame jump of the ratio | Image appearances |
| --- | --- | --- | --- |
| behind 2° (Einstein-ring vicinity), 4 windows | 0.9998–0.9999 | 0.013% | none |
| behind 9°, strong field / photon sphere | 0.9913–0.9979 | 0.37% | one, physical (also in the exact image) |
| at the rear seam, 4 windows | 0.9998–1.0000 | 0.011% | none |
| near the zenith, 3 windows | 0.9985–0.9995 | 0.064% | none |
| **30° from the hole, photon sphere** | **0.753–0.925** | **15%** | one, physical |
| **30° from the hole, horizon** | **0.672–0.917** | **21%** | none |
| 30° strong field | 0.9996–0.9998 | 0.014% | none |

- The exact images change smoothly; where an image appears, it does so in the exact rendering too (physical, near a caustic).
- **The production integration follows them closely except for one star**, whose compact (5–6 pixel) images lose 8–33% of their light, varying frame to frame. This is numerical popping of the explicit-star integration, independent of the shutter. Preserved in `tools/data/temporal01_failing/cases.json` with frames, crops and per-frame ratios; acceptance criterion for I10: ratio within 1% and frame-to-frame change below 0.5%.
- Not measured (images outside the capped crop or hidden): four star–window pairs, listed in the failing-case file.
- **Capacity** (`stars/capacity.json`): 4,096 against 16,384 explicit stars at the photon sphere, 30 frames. Total star light agrees within 0.1% in every frame (steady to 0.02%). Pixels differ by 118% at p99: the stars ranked 4,097–16,384 enter production through the mean map, as a smooth glow instead of points. The difference moves with the stars (it changes as much from frame to frame as the image itself), so it is a representation limit, not flicker. The mean map is not a converged individual-star renderer.
- No smoothing, larger stars or stronger glare was tried. No local correction was attempted: the failing star's images are compact, so the loss is in the kernel walk itself, which the I10 forward mapper will replace.

## 9. Higher-order disk, material and observer (sections 12–14)

**Higher-order images** (crossings 2 to 5+, from the component views): production error 0.04–2.1% at p99 in the higher-order-dominated pixels, largest far out where those images are a few pixels wide; 0.04–0.36% from 5 r_g in. Their frame-to-frame residual is 12–330× below their own change. The crossing-5+ failing case (`tools/data/i10_cross5/`) is unchanged and rerun by the regression suite; its numerical excess remains assigned to I10. No physical image was removed.

**Material:** no steps. Field births and deaths are smooth (sin² envelope); the field is regenerated per sample or stratum with no tick quantisation; float32 phase precision at the end of the film (disk time 54.7) is 0.003 field texel. The material's motion within an exposure is at most 2.3 field texels (80 s); after the horizon the cinematic clock all but stops the disk (proper time advances 0.017 s per film second). Instantaneous-field approximation: section 1.

**Observer** (`tools/temporal01_observer.py`, every film frame): radius and proper time strictly monotonic; largest frame-to-frame second differences just before 240 s, smooth. At 240 s the clock's acceleration steps (d²r/dt² from 0.0148 to −0.00007 r_g/s²; dτ/dt continuous at 0.01712): a designed change of traversal, from the cinematic time compression, not numerical. The shadow's radius grows continuously through r = 2 (42.098° → 42.108° over frames 14398–14402). No orientation, basis or keyframe changes exist within the film. The horizon window's error is the same on both sides of r = 2 (0.030% p99).

## 10. Adaptive scheduling (section 15)

- The current schedule is a **heuristic of film time** (through the 5 r_g crossing). Its samples are not where the error is: the hardest region (shadow edges) is present throughout, and strong-field windows converge as well with 4 samples (0.09–0.17% p99, about 0.3–0.4 codes estimated) as the far field does.
- Sample-count transitions add no discontinuity (the target is unchanged; error 0.18% → 0.13% at the 4 → 8 step).
- **Measured indicators, along the film:** shadow-edge motion ≤ 0.29 px per frame; star aberration ≤ 2 px per frame; material ≤ 2.3 texels per exposure. All three predict that a few samples suffice on this trajectory, which the references confirm.
- **Cost** (`cost/film-estimate.json`, from the 8K cost survey scaled to four measured production frames): production 61 h for the film (51–64 h), fixed 4 samples 30 h, fixed 8 57 h, 4 with 8 inside 5 r_g 40 h, fixed 16 110 h. Encoding excluded. The range reflects the spread of the calibration only; the survey pass was measured with the diagnostic hooks compiled.
- **Proposed criterion** (for TEMPORAL-01/02, not applied): choose n per frame so that the predicted displacement of the fastest narrow feature (shadow edge, critical-curve images, material inner edge) within the exposure is below one pixel or texel per sample, with a floor of 4, and verify on the reference windows that p99 stays below 0.5 code. Handle shadow edges by integration (section 20), not by more samples everywhere.

## 11. Spherical temporal consistency (section 17)

Seam crops at 8 r_g, the photon sphere, inside the horizon and at the end, and zenith and nadir bands at the photon sphere: production 0.0003–0.014% p99, display ≤ 0.006 codes p99 (poles), residual change ≤ 0.008 codes per frame. A star at the seam keeps 99.98–100% of its exact flux in every frame; one near the zenith 99.85–99.95%. The compact glare is applied to whole panoramas in the production frames and adds no temporal behaviour of its own (it is linear in the accumulated light). Seam and pole clips: `clips/region-*.mp4`.

## 12. Display and quantisation (section 18)

The I6 look applied to production and reference crops (glare off: crops are not whole spheres) turns the 0.03–0.15% scene-linear error into **0.05–0.30 codes at p99** (10-bit), changing the rounded code of 2–8% of pixels. The tone curve compresses the bright disk and stretches mid-tones; the error is never amplified above a third of a code at p99. CINEMA-01/03 measured the quantisation steps themselves (10-bit removes about 90% of 8-bit's added disk variation); with the fixed dither the pattern is the same in every frame (seed 0), so it adds no flicker. Encoding then adds far more than either (section 13). The look was not changed.

## 13. Native 8K real-motion encoding (sections 19–21)

`tools/temporal01_encode.py`. Four genuine 8K motion windows rendered once through the production path (`I6-REF`, 24 frames each, 0.4 s): the distant starfield and hole (frames 360–383), the close evolving material (12262–), the photon sphere's narrow structures (13682–) and the interior, whose sphere is mostly dark rear-facing sky (17421–). Each is stored as a lossless 10-bit RGB master (FFV1, 29 MB per frame) and every candidate is encoded from the same master, one encoder at a time. The masters were deleted once when the page file had grown to 19.9 GB (123 MB left free on C:) and regenerated after a restart; re-analysing an earlier candidate against the regenerated master gives identical numbers, so the render path is reproducible end to end. The masters are kept in the repository folder (not in the bundle). Decoded candidates are compared with the master in 10-bit RGB codes over 8 consecutive frames, by region: the disk (bright, extended), star peaks (local maxima outside the disk) and near-black sky. Two references without any encoder isolate the conversion itself: R′G′B′ → Y′CbCr BT.709 limited range → back, at 4:2:0 and at 4:4:4.

| Window | Candidate | Mbit/s | All: RMS / p99 (10-bit codes) | Residual change per frame, RMS | Disk detail kept | Disk RMS | Star peaks kept, median / p10 | Star saturation kept | Near-black RMS | Near-black levels kept | s per frame | Peak committed (GiB) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| distant | yuv420p10-only | — | 0.45 / 1.0 | 0.16 | 100.0% | 0.39 | 100% / 99% | 57% | 0.46 | 790 of 792 | — | — |
| distant | yuv444p10-only | — | 0.43 / 1.1 | 0.14 | 100.0% | 0.38 | 100% / 99% | 100% | 0.45 | 792 of 792 | — | — |
| distant | 8bit-crf16 | 116 | 3.22 / 10.8 | 0.51 | 93.0% | 6.40 | 97% / 84% | 45% | 2.56 | 414 of 792 | 0.63 | 5.7 |
| distant | master10-crf16 | 112 | 2.78 / 9.9 | 0.47 | 91.4% | 6.04 | 95% / 83% | 44% | 2.03 | 795 of 792 | 0.81 | 8.3 |
| distant | light10-crf16 | 94 | 3.58 / 13.3 | 0.60 | 90.5% | 7.20 | 93% / 75% | 44% | 2.54 | 789 of 792 | 0.84 | 9.6 |
| distant | light10-crf12 | 128 | 2.35 / 8.4 | 0.50 | 93.6% | 5.08 | 96% / 86% | 45% | 1.72 | 790 of 792 | 1.02 | 9.6 |
| distant | light10-crf20 | 67 | 5.52 / 21.4 | 0.64 | 85.6% | 10.22 | 87% / 46% | 48% | 3.66 | 796 of 792 | 0.98 | 9.5 |
| distant | light10-120M | 104 | 4.32 / 15.7 | 0.54 | 87.8% | 9.62 | 92% / 69% | 44% | 3.07 | 793 of 792 | 0.98 | 9.5 |
| distant | light10-240M | 192 | 2.29 / 8.0 | 0.46 | 92.7% | 5.72 | 96% / 86% | 45% | 1.69 | 786 of 792 | 1.04 | 9.7 |
| distant | light444-crf16 | 97 | 3.60 / 13.3 | 0.60 | 90.2% | 7.25 | 93% / 75% | 49% | 2.55 | 792 of 792 | 1.56 | 12.5 |
| close-disk | yuv420p10-only | — | 0.40 / 1.0 | 0.39 | 100.0% | 0.38 | 100% / 98% | 55% | 0.40 | 690 of 690 | — | — |
| close-disk | yuv444p10-only | — | 0.36 / 1.0 | 0.37 | 100.1% | 0.38 | 100% / 99% | 100% | 0.35 | 690 of 690 | — | — |
| close-disk | 8bit-crf16 | 129 | 4.12 / 14.9 | 3.22 | 89.9% | 4.19 | 91% / 67% | 42% | 2.99 | 374 of 690 | 0.69 | 5.8 |
| close-disk | master10-crf16 | 131 | 3.51 / 13.7 | 2.27 | 87.9% | 3.47 | 91% / 69% | 40% | 2.39 | 686 of 690 | 0.88 | 8.3 |
| close-disk | light10-crf16 | 109 | 4.14 / 16.8 | 2.43 | 86.5% | 3.91 | 88% / 59% | 40% | 2.81 | 681 of 690 | 0.90 | 9.5 |
| close-disk | light10-crf12 | 183 | 2.93 / 11.5 | 2.00 | 90.6% | 2.85 | 92% / 74% | 41% | 2.00 | 687 of 690 | 0.92 | 9.6 |
| close-disk | light10-crf20 | 63 | 5.82 / 24.2 | 2.98 | 81.2% | 5.43 | 81% / 24% | 47% | 3.73 | 682 of 690 | 0.82 | 9.6 |
| close-disk | light10-120M | 115 | 5.15 / 20.9 | 2.88 | 82.4% | 5.06 | 85% / 50% | 42% | 3.27 | 684 of 690 | 0.88 | 9.6 |
| close-disk | light10-240M | 233 | 3.08 / 12.3 | 2.10 | 89.7% | 3.06 | 92% / 73% | 41% | 2.01 | 687 of 690 | 0.92 | 9.4 |
| close-disk | light444-crf16 | 111 | 4.16 / 16.9 | 2.44 | 86.4% | 3.93 | 88% / 59% | 47% | 2.83 | 684 of 690 | 1.42 | 12.4 |
| photon-sphere | yuv420p10-only | — | 0.39 / 1.0 | 0.35 | 100.0% | 0.40 | 100% / 98% | 59% | 0.37 | 737 of 735 | — | — |
| photon-sphere | yuv444p10-only | — | 0.35 / 1.0 | 0.31 | 100.0% | 0.38 | 100% / 98% | 100% | 0.34 | 736 of 735 | — | — |
| photon-sphere | 8bit-crf16 | 176 | 4.58 / 17.0 | 3.38 | 89.6% | 7.12 | 91% / 69% | 44% | 2.71 | 393 of 735 | 0.69 | 5.8 |
| photon-sphere | master10-crf16 | 167 | 4.20 / 16.4 | 2.98 | 88.6% | 6.77 | 91% / 70% | 44% | 2.19 | 726 of 735 | 0.88 | 8.4 |
| photon-sphere | light10-crf16 | 144 | 4.84 / 19.2 | 3.15 | 87.8% | 7.52 | 89% / 62% | 45% | 2.53 | 727 of 735 | 0.88 | 9.6 |
| photon-sphere | light10-crf12 | 238 | 3.43 / 13.5 | 2.53 | 91.7% | 5.34 | 93% / 75% | 45% | 1.85 | 728 of 735 | 0.94 | 9.6 |
| photon-sphere | light10-crf20 | 83 | 6.80 / 27.4 | 3.83 | 82.3% | 10.51 | 83% / 36% | 50% | 3.37 | 724 of 735 | 0.82 | 9.6 |
| photon-sphere | light10-120M | 125 | 6.51 / 26.0 | 3.95 | 82.0% | 10.63 | 85% / 54% | 46% | 3.11 | 726 of 735 | 0.84 | 9.5 |
| photon-sphere | light10-240M | 253 | 3.87 / 15.5 | 2.85 | 90.1% | 6.22 | 92% / 73% | 46% | 1.96 | 727 of 735 | 0.90 | 9.5 |
| photon-sphere | light444-crf16 | 145 | 4.86 / 19.3 | 3.16 | 87.7% | 7.54 | 89% / 62% | 51% | 2.54 | 728 of 735 | 1.38 | 12.3 |
| interior | yuv420p10-only | — | 0.34 / 1.0 | 0.28 | 99.9% | 0.42 | 100% / 98% | 59% | 0.31 | 690 of 690 | — | — |
| interior | yuv444p10-only | — | 0.30 / 1.0 | 0.25 | 100.0% | 0.38 | 100% / 98% | 100% | 0.27 | 689 of 690 | — | — |
| interior | 8bit-crf16 | 129 | 3.78 / 14.2 | 2.20 | 93.6% | 7.06 | 93% / 72% | 44% | 2.18 | 372 of 690 | 0.59 | 6.3 |
| interior | master10-crf16 | 123 | 3.44 / 13.5 | 1.90 | 93.0% | 6.78 | 93% / 73% | 44% | 1.70 | 682 of 690 | 0.77 | 8.5 |
| interior | light10-crf16 | 104 | 4.07 / 16.3 | 2.03 | 92.2% | 7.82 | 91% / 65% | 44% | 1.99 | 684 of 690 | 0.79 | 9.6 |
| interior | light10-crf12 | 166 | 2.86 / 11.4 | 1.67 | 94.7% | 5.53 | 94% / 77% | 45% | 1.45 | 684 of 690 | 0.86 | 9.6 |
| interior | light10-crf20 | 64 | 5.75 / 23.5 | 2.40 | 88.7% | 10.98 | 85% / 39% | 48% | 2.67 | 684 of 690 | 0.79 | 9.6 |
| interior | light10-120M | 111 | 5.08 / 20.4 | 2.41 | 89.8% | 10.19 | 88% / 58% | 45% | 2.33 | 683 of 690 | 0.82 | 9.6 |
| interior | light10-240M | 222 | 2.96 / 11.7 | 1.77 | 94.4% | 5.87 | 94% / 77% | 46% | 1.44 | 685 of 690 | 0.86 | 9.6 |
| interior | light444-crf16 | 106 | 4.08 / 16.4 | 2.03 | 92.1% | 7.84 | 91% / 65% | 51% | 2.00 | 683 of 690 | 1.25 | 12.2 |

- **CINEMA-01/03's result is reproduced on real motion:** compression dominates. The 10-bit conversion alone costs 0.34–0.45 codes RMS; every encoder costs 3–7 codes RMS (10–15×). The encoders' frame-to-frame residual, 2.0–4.0 codes RMS on moving content, is about 10× the production render's whole temporal error (0.07–0.42 codes p99). Lower variation after encoding is lost detail, not stability: the disk keeps 81–94% of its fine-detail energy.
- **4:2:0 versus compression.** Chroma subsampling alone keeps only 55–59% of a star's colour saturation (4:4:4 keeps 100%) and no luminance detail is lost. Compression then removes a little more colour (40–47% kept at 4:2:0; 47–51% with 4:4:4 compression) and most of the luminance error. 4:4:4 encoding costs 1.6× the time and 12.4 GiB committed, and gains only star colour; not recommended for delivery.
- **8 against 10 bits.** At CRF 16 the 8-bit encode has a similar overall error but keeps only 372–414 of 690–792 near-black luminance levels (banding); 10-bit keeps 98–100%. The 10-bit master stays preferred.
- **Rate.** CRF 16 (`hevc-light10`) gives 94–144 Mbit/s; CRF 12 183–238 Mbit/s with 30% less error, 90–92% disk detail and 92–93% star peaks. A fixed 240 Mbit/s matches CRF 12; a fixed 120 Mbit/s is worse than CRF 16 at similar size (82% disk detail, star peaks p10 50–54%). CRF 20 loses star peaks badly (p10 24–36%).
- **YouTube** (section 21): the official 8K 48–60 FPS SDR guidance is 120–240 Mbit/s. The 25 s test file at 18 Mbit/s (CINEMA-01/03) is far below that and is a compatibility test only. On these windows HEVC at 120 Mbit/s already loses 18% of disk detail; **a 240 Mbit/s (or CRF 12) upload preserves materially more**. The guidance's codec differs from HEVC, so the figures are comparison points, not equivalences. Nothing was uploaded; no YouTube rendition was supplied. YouTube Studio's downloadable copy would not show the highest-quality playback stream.
- **The light settings are neither lighter nor better on real frames.** The standard `hevc-master10` (x265 defaults) at CRF 16 has 13–22% less error than `hevc-light10` at CRF 16 (all regions, every window), keeps more disk detail and star peaks, and peaks at **8.3–8.5 GiB committed against 9.5–9.7**, at the same speed, for 15–20% more bitrate. CINEMA-01/03 had measured the reverse (10.7 against 6.8 GiB) on a sliding still picture: real motion changes the encoder's memory. `hevc-light10` CRF 12 is better still (at 30–45% more bitrate than master10 CRF 16).
- **Encoder parameters held:** x265 preset medium; the light settings (frame threads 1, lookahead 8, 3 B-frames) for `light*`, x265 defaults for `master10` and the 8-bit control; default GOP (one key frame in 24 frames); BT.709 primaries and matrix, limited range, chroma location left unset (FFmpeg default; not measured); colour tags as production.
- **Recommended for the next encoder decision:** return to the standard x265 settings (`hevc-master10`) and lower the CRF toward 12–13 for the master, or 240 Mbit/s for an upload; 4:2:0, 10-bit, fixed closed GOPs aligned with segments. `hevc-light10` should not stay the development encoder on memory grounds. Not yet adopted (a decision for review).

## 14. Memory and the production workflow (section 22)

Measured on this laptop (16 GB, Windows 11), 8K `I6-REF`:

| Process | Peak committed | Peak working set |
| --- | --- | --- |
| Renderer (production path) | 4.7–5.2 GiB | 2.1–2.6 GiB |
| VRAM | 2,064 MiB of 4,096 | — |
| FFV1 lossless writer | 2.6 GiB | 2.5 GiB |
| x265 8-bit, CRF 16 | 5.7–6.3 GiB | 5.0–5.2 GiB |
| x265 10-bit light (`hevc-light10`) | **9.5–9.7 GiB** | 7.9–8.0 GiB |
| x265 10-bit light, 4:4:4 | 12.3–12.4 GiB | 8.1–8.4 GiB |
| x265 10-bit standard (`hevc-master10`), CRF 16 | **8.3–8.5 GiB** | 6.9 GiB |

- **A — render and encode at once** (`render_segment` streaming): renderer 4.7 + encoder 6.7 GiB committed (11.4 together) for 24 distant frames, 5.9 s per frame. Works; one machine-wide failure (page file, disk) loses the whole segment.
- **B — render to a lossless master, encode separately:** render 6.0 s per frame including FFV1 (renderer 5.2 + FFV1 2.6 GiB); encode afterwards at 0.8–0.9 s per frame with the encoder alone in memory. **The light 10-bit encoder grew the page file by up to 7.7 GB and left 2.5 GB free on C:** even alone (before a restart; with free memory the standard encoder needs less, section 13).
- **C — short recoverable segments:** verified (section 15): a killed segment costs only itself.
- **D — compressed intermediates**, per 8K frame: raw 10-bit RGB 177 MB; FFV1 10-bit 29 MB (lossless); zlib of the 10-bit codes 51 MB; half-float scene-linear radiance 177 MB raw, 145 MB with zlib (noise-like low bits). For the film (18,000 frames): FFV1 0.52 TB, scene-linear about 2.6 TB, the delivery at 120 Mbit/s 4.5 GB.

What each intermediate allows:
- **Scene-linear radiance**: any change of look, glare, exposure or delivery without re-rendering physics — but 2.6 TB, not practical here.
- **Display-encoded 10-bit master** (FFV1): any encoder, bitrate, container or segmenting; no change of look.
- **Encoded delivery**: nothing without generation loss.

**Recommendation:** render in short segments (about 2 s) to lossless FFV1 10-bit masters, one renderer process per segment, recoverable; encode the delivery once from the joined masters, alone, with the standard x265 settings, checking free disk space first (it needs about 8.5 GiB of commit; the light settings 9.6; on this machine that means several GB of free disk for the page file). Keep masters only for the passage being worked on (0.52 TB for the whole film exceeds this machine); keep the 120 Mbit/s or 240 Mbit/s delivery permanently. Scene-linear storage is reserved for short reference windows.

## 15. Resume and segment boundaries (section 23)

`tools/temporal01_resume.py`, 36 photon-sphere frames at 1024 × 512 through the unchanged production path (`resume/resume.json`):
- **Per-frame mode, killed after 3 frames, a truncated sidecar planted:** the rerun skipped 3 frames and re-rendered 5; every PNG and every sidecar (without timings) is identical to an uninterrupted run. Exact timestamps, sample times, field times and dither are restored by construction (all deterministic) and confirmed by the identical files.
- **Defects found and fixed (in `render_segment`, render path untouched):**
  1. 10-bit output could not be written in per-frame mode at all (PIL cannot write 16-bit RGB). Added `media.write_png` (8- and 16-bit RGB, written beside the target and renamed); verified exact through FFmpeg.
  2. A sidecar cut short by an interruption made the resume crash on `json.loads`. Sidecars are now written beside the target and renamed, and an unreadable sidecar means the frame is not done.
- **Streamed segments, the middle one killed mid-way:** it left only a `.partial.mp4`; the rerun skipped the finished segment, re-rendered the killed one and rendered the last; the re-rendered segment is byte-identical to an uninterrupted render. Segment records are contiguous (no gap, no overlap, frame counts equal).
- **Joining without re-encoding** (concat demuxer): 36 frames, timestamps continuous (1/60 s steps), audio muxed against it ends within one frame (0.6 s both). **Two findings:** the joined file loses the 360° tags (`media.make_spherical` restores them, verified); and each segment starts with a key frame, so the encoding error falls by about 2.3 ten-bit codes (RMS) at every boundary and climbs again (a quality pulse); brightness bias stays within 0.2 codes, no brightness step. The single 36-frame encode has one key frame and drifts instead. For delivery: join lossless masters and encode once, or encode with fixed closed GOPs aligned to segment boundaries.

## 16. Matched clips (section 25)

`clips/`: per 8K master, a native 1024 × 512 crop of master, light10 CRF 16, 8-bit CRF 16 and light10 at 120 Mbit/s side by side, real time and slowed four times by repeating frames (labelled; no interpolation); seam, zenith and nadir regions at the photon sphere; the horizon crossing (production frames 14340–14459 at 2048 × 1024). Residual and temporal-residual maps for every window: `figures/*-production-residual.png`, `*-temporal-residual-d1.png`, `*-reference-change-d1.png`, `*-production-vs-joint.png`, display pairs `*-display-production-vs-reference.png`.

## 17. Performance (section 24)

Production 8K frames (`encode/*/source.json`, unsynchronised; GPU work lands in the scene phase):

| Window | Samples | Scene (16 or 64 passes) | Field | Readback | Frame |
| --- | --- | --- | --- | --- | --- |
| distant | 4 | 4.17 s | 0.31 s | 0.60 s | 6.0 s |
| close disk | 4 | 4.96 s | 0.16 s | 0.59 s | 6.8 s |
| photon sphere | 16 | 26.7 s | 0.16 s | 0.58 s | 28.3 s |
| interior | 16 | 30.3 s | 0.17 s | 0.62 s | 32.0 s |

- **Temporal integration is the frame's cost**: one temporal sample = 4 spatial passes (1.0–1.9 s at 8K) plus its field share. A full 8K scene pass costs 1.45× more inside the horizon than far out (cost survey, `figures/cost-pass.svg`); stellar and higher-order work are inside the pass and were not separated.
- Field regeneration 0.13–0.31 s per update (R3 keeps it to 1–3 per frame). Display processing is negligible; readback 0.6 s; writing the FFV1 master 0.14 s; x265 0.6–1.4 s per frame on the CPU, separately.
- Film estimate: section 10 (61 h production schedule, ±15%).

## 18. Regression (section 26)

- **CPU:** 176 passed, 57 skipped (`regression/cpu.log`).
- **OpenGL:** 231 passed, 2 failed in the full run (`regression/gl.log`); both failures were allocations (`MemoryError`, an incomplete framebuffer) while two 8K encode analyses were exhausting the 16 GB of memory beside the suite. Rerun alone, both pass (`regression/gl-rerun-light02.log`): 233 of 233. **No teardown exceptions** in the log (CINEMA-01/03's log had them).
- **Teardown warnings — a real leak, fixed.** `tools/temporal01_teardown.py` (`regression/gl-teardown-*.json`): six renderers created and closed in one process left **331 MiB of VRAM each** (2 GB after six). pyglet's hidden shadow window shares its object space with every window, so a closed renderer's textures stayed allocated, and pyglet's own objects were deleted later, after their context was gone: the `glDeleteProgram is not exported` exceptions in the logs. Production renders (one renderer per process) were unaffected; tools and tests creating several renderers per process were not (the 4 GB board and the earlier driver resets). `offline.py` now disables the shadow window before any pyglet window exists: VRAM stays at 10 MiB through six renderers; the freeze is still exact. The interactive preview is unchanged. No dependency was changed.
- **Side effect of the fix, measured** (`tools/temporal01_context.py`, `regression/context-*.json`): without the shadow window pyglet creates the context directly, and the driver returns a **4.6 compatibility context** where the shadow window had obtained a **3.3 core** one. Four production frames (2048 × 1024, photon sphere) are byte-identical either way and take the same time (6.5–6.6 s, two alternating runs each). The shaders are `#version 330`; the one thing lost is that the offline renderer no longer *enforces* core-profile rules (the interactive preview still does). Recorded as a potential regression; a core context without the shadow window would need a pyglet change, which was not undertaken.
- All freezes exact: CINEMA-01/01, /02, display, LIGHT-01/01, /02, SKY-01, control (through the suite), the new I6 temporal freeze.

## 19. Recommended next iteration (TEMPORAL-01/02)

1. **Shadow-edge temporal integration:** the one region above 1% (p99). Measure whether the error is the edge's motion within the exposure or its coverage estimate per sample, and correct within the existing architecture.
2. **Schedule:** replace the film-time 16-sample ramp by a measured criterion (section 10); verify on all windows (target: p99 < 0.5 code, max at shadow edges bounded). Potential saving: about half the film's render time.
3. **R3:** bound its error by the same criterion, or regenerate the field per sample where it dominates (14–30 r_g).
4. **Delivery encoding:** move the development encoder back to the standard x265 settings at a lower CRF (section 13); fixed closed GOPs; join-then-encode; free-disk checks.
5. Re-run the reference windows after any I8 or I10 change (the infrastructure is reusable: `cosmic_engine/temporal.py`, `tools/temporal01*.py`).

## 20. Preserved failing cases and later-phase responsibilities

`tools/data/temporal01_failing/cases.json` (with acceptance criteria):
- **Stars (I10):** the 30° star at the photon sphere and the horizon (67–92% of its flux, jumps to 21%); star images that do not converge with spatial sampling; the mean-map fallback (4,096 against 16,384).
- **Shadow edges (TEMPORAL-01/02):** 1–8.5% p99 in every window.
- **Crossing 5+ (I10):** `tools/data/i10_cross5/`, unchanged.
- **I8:** disk extent and outer material, the journey, cinematic and physical clocks (disk time nearly stops after the horizon), the shutter choice, temporal revalidation.
- **I9:** the instantaneous-field approximation (no retarded emission time) and its scientific significance; source-time and photometric limits.
- **I10:** stellar convergence and forward-mapped images, crossing 5+, higher-order scheduling, GPU cost, glare headroom, readback; temporal revalidation.
- **I11:** headset playback, YouTube delivery (nothing uploaded; no rendition supplied), angular resolution, comfort, final delivery settings.

## Files

- **New:** `cosmic_engine/temporal.py`; `tools/temporal01.py` (crop sampler, validation, windows), `temporal01_survey.py` (survey, cost, spatial, shutter), `temporal01_stars.py`, `temporal01_observer.py`, `temporal01_encode.py`, `temporal01_resume.py`, `temporal01_freeze.py`, `temporal01_report.py`, `temporal01_charts.py`, `temporal01_clips.py`, `temporal01_teardown.py`, `temporal01_bundle.py`; `tests/test_temporal01.py`; `tools/data/temporal01_freeze/i6_temporal.json`; `tools/data/temporal01_failing/cases.json`.
- **Changed:** `cosmic_engine/offline.py` (pyglet shadow window off; per-frame 16-bit PNG; atomic, tolerant sidecars), `cosmic_engine/media.py` (`write_png`).
- **Restore the accepted baseline:** `git checkout 1614f2b -- cosmic_engine/offline.py cosmic_engine/media.py` (the render path itself is unchanged; the freeze is exact either way).
