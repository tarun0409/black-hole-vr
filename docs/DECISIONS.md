# Engineering decisions

## Shader-first stack

Start with Python 3.12, ModernGL, GLSL 3.30 and moderngl-window with its Pyglet backend. A fragment shader can directly express mathematical scenes, which keeps the first experiment small. Revisit the choice if measured performance or technical requirements favor another approach.

The preview uses a full-screen triangle and two uniforms for elapsed time and drawable dimensions. Uniforms are inputs shared by all shader invocations in a draw. Pixel coordinates use the framebuffer height for both axes so resizing preserves the circular wave pattern.

Direct graphics dependency versions are pinned in pyproject.toml. The tests also run with the standard library. Transitive dependencies currently resolve at installation time. Add explicit NumPy use, SciPy numerical integration, YAML experience configuration and FFmpeg encoding when the corresponding work requires them.

The live preview defaults to refresh synchronization. FPS and frame time summarize wall-clock frame intervals over roughly half a second, including any refresh wait. Reproducible offline rendering will require an explicit frame clock and configuration inputs.

## World-space sky sampling

The universe preview generates a perspective ray from the pixel, vertical field of view and camera basis. The environment accepts a world-space origin and direction, so spherical projection can supply different rays to the same scene sampler. Star layers hash cells on a virtual sphere using integer coordinates and a seed. Each star fades to zero within its cell, avoiding a discontinuity at the lookup boundary. The shader estimates pixel angular footprint to soften undersampled stars.

Stars and galaxies sit at effectively infinite distance. Nearby dust uses scene-space cloud centers and responds to translation. The keyboard preview starts at a fixed pose and uses frame time to move at a consistent rate during normal rendering. It caps large movement steps after stalls. Offline camera paths can supply explicit poses independently of keyboard timing.

## Black hole render path

Keep the universe as the default preview and use `--scene black-hole` for Phase 2. Both camera scenes compile their fragment entry point with the same `universe.glsl` source for rays, environment sampling, noise and display mapping. The black hole shader handles its own disk intersection and shadow occlusion. Explicit elapsed time controls disk texture motion, so the shader can render a fixed pose and time reproducibly.

The owner preferred the original Phase 2 disk after reviewing alternatives. The active shader uses the original sheared procedural texture and attenuates fine detail where the projected pixel width and accumulated shear make it difficult to resolve.

Phase 3 defaults to coarse midpoint ray tracing for the black hole scene. The higher-accuracy mode uses the same disk and sky with a smaller RK4 step. The off mode retains the Phase 2 render, which serves as a visual baseline.

## Falling observer

Keep the automatic radial trajectory in Python and initialize infalling rays in GLSL using the horizon-regular local frame. Infall is a separate scene with the higher-accuracy integrator. The stationary preview remains a comparison baseline. The playback clock controls proper time, and the preview ends at a finite interior radius so reviewers can inspect the result.

The optional cinematic timeline maps 80% of video time to the approach and 20% to the interior. A cubic approach clock joins a linear interior clock with the same positive rate at the horizon. This preserves smooth inward motion. Preview speed advances video time independently of that mapping. The standard infall preview still uses a constant proper-time rate.

## Cinematic rendering and audio

The timed cut starts at 60 r_g so the disk grows substantially during the approach. The same trajectory still reaches the horizon at the 80% mark. Starting radius is independently configurable for scale review.

The cinematic display draws exposed linear light to a floating-point framebuffer, filters bright regions in two half-resolution passes, and composites bloom before tone mapping and sRGB encoding. A restrained grade cools shadows and warms highlights. The separate baseline display keeps earlier looks available at the same pose. The desktop preview presents SDR. The bloom kernel uses screen coordinates, so Phase 6 needs to evaluate seam handling for panoramic output. The display uses the standard piecewise sRGB transfer function. [Khronos OpenVG specification, sRGB equations](https://registry.khronos.org/OpenVG/specs/openvg_1_0_1.pdf#page=21)

The optional score generates a deterministic mono loop in memory, with a centered bed and a quieter directional cue positioned relative to the camera. The cue is musical. It does not represent sound propagation in space. Audio playback follows pause and end state, with fades on the timed cut. Offline mixdown and spatial video delivery remain production work. [Pyglet positional audio](https://pyglet.readthedocs.io/en/latest/programming_guide/media.html#positional-audio)

## Waypoint Station narration

Vesper is the mission call sign for the fictional coordinate-based X-ray designation CXOU J184732.9−312845. Astronaut Rao speaks from Waypoint Station during the approach. The two interior cues are onboard recordings. A centered, band-limited voice should remain easy to follow as the viewer turns. The five calls are driven by video time. The 80% crossing is silent. [Chandra discovered-source naming convention](https://cxc.harvard.edu/cdo/scipubs.html)

Use local desktop speech for a scratch performance or provide five WAV takes. At accelerated speeds or when speech generation fails, timed captions keep the same script and cues available for review.
## 2026-12-08 · Accretion disk production acceptance

Independent review accepted `D09-S1-R3` as the production disk configuration for comparisons and authorized I2. The offline CLI takes an explicit preset. Changing the interactive default requires explicit owner approval. Preserve the legacy regressions, D09 exact, D09-S1 and the iteration 10 checkpoint.

## 2026-12-08 · Schwarzschild solver retained

Independent review accepted LENS-01/01. The production solver stays as it is: RK4 with a maximum angular step of 0.025 rad, the existing adaptive step restriction and the 1,152-step budget, together with the existing PG observer frame, disk intersection method and capture/escape classification. Its validation is sufficient for the current film. The centred-variable solver is rejected. Do not redesign the solver without new evidence. Preserve the independent quadrature reference, the Taylor integrator and the LENS-01/01 tools and outputs. Next: lens-aware pixel footprints (LENS-01/02). [Audit](LENS-01-01.md)

## 2026-12-08 · Lens-aware point mode for development comparisons

Independent review accepted LENS-01/02. The accepted development comparison configuration is now D09-S1-R3 with `lens_footprint="point"`: the existing Schwarzschild RK4 solver, the integrated radial sensitivity, the Schwarzschild tangential Jacobian, the near-critical log-linear map, lens-aware diffuse sky integration, unresolved point stars and the existing spatial and temporal schedule. The reviewer inspected the spherical comparisons, the native 8K crops and all five decoded motion clips. The finite-star variant is not selected; keep it as an experimental reference. The interactive default and the preset definitions are unchanged unless the owner authorizes otherwise. Mode off stays the pixel-identical regression reference. Do not reopen the D09 disk morphology, emission share, palette or structure generation. Next: lensed disk footprints, boundary integration and efficiency (LENS-01/03). [Report](LENS-01-02.md)

## 2026-12-09 · Lensed disk footprints (recommendation, awaiting review)

LENS-01/03 recommends, for independent review, D09-S1-R3 with `lens_footprint="point"` and `lens_disk="line-emission-x"`:
- the disk-plane footprint from the analytic crossing Jacobian;
- box-averaged edges;
- emission evaluated along the footprint;
- nonlinear and inner-edge samples re-rendered as 4 x 4 sub-samples.

`lens_disk="line-emission"` is the one-pass alternative. `point-strip` corrects the point-star remainder where kernels widen in both directions.

These are recommendations, not decisions. Defaults, presets and the accepted lens-point configuration are unchanged and stay pixel-identical when the new modes are off.

Not adopted:
- hardware filtering alone;
- production's edge-ramp form;
- more taps;
- prefiltered radiance (a baked texture per field update for a small gain);
- a per-tap frequency factor;
- a looser second-pass threshold.

[Report](LENS-01-03.md)

## 2026-12-09 · I2 accepted; three explicit lensing configurations

Independent review accepted LENS-01/03 and declared the I2 gravitational-lensing refinement complete within the current scope. Accepted foundations:
- the Schwarzschild RK4 solver;
- the integrated sensitivity and sky Jacobian;
- the near-critical log-linear sky map;
- point-source stars;
- the event-corrected disk-plane Jacobian with the integrated second variation and curvature assessment;
- lens-aware anisotropic disk sampling;
- per-tap emission;
- subdivision of nonlinear and disk-edge footprints;
- the corrected regional capture and tiled controls.

The reviewer recommends `point-strip` as the preferred star configuration, to be validated in combination before promotion. Three explicit configurations on D09-S1-R3 are maintained:
1. Previous reference: `lens_footprint=point`, `lens_disk=off`.
2. Economical development: `lens_footprint=point-strip`, `lens_disk=line-emission`.
3. Final-quality I2 reference: `lens_footprint=point-strip`, `lens_disk=line-emission-x`.

The interactive default and all earlier accepted configurations are unchanged.

Outstanding I2 limitations carried forward:
- **I3:** third-order convergence, including the reference uncertainty and the non-monotonic subdivision at 1 r_g.
- **I4:** point-star occlusion at edges and the statistical nature of point-strip.
- **I5:** the centre-ray frequency factor.
- **I10:** two-pass cost.
- **Also open:** the uniform radial-spread edge approximation; no headset validation.

Next: RING-01 (I3). [Report](LENS-01-03.md)

## 2026-12-09 · Photon-ring audit (recommendations, awaiting review)

RING-01/01 found no artificial ring and no need to change the solver, the shadow geometry, the order handling (every crossing is evaluated; nothing is truncated) or the temporal schedule. Recommended for review:
- promote the economical and final-quality point-strip configurations (validated at native 8K, deterministic, seam-correct);
- adopt exact inner-edge coverage (`line-emission-x-exact`) in the final-quality configuration;
- implement κ-adaptive subdivision for samples whose first contributing crossing is of order ≥ 3 within I10's second-pass redesign, not as a new algorithm now;
- leave bloom width near the horizon to I6 and spectral variation across footprints to I5.

Rejected:
- a point-sampling fallback for nonlinear footprints (worse);
- truncating after order 4 (it would change a one-pixel arc by more than 4 codes);
- artificial ring enhancement.

[Report](RING-01-01.md)

## 2026-12-09 · RING-01/01 accepted as an audit; exact edges preferred

**Independent review.** RING-01/01 is accepted as a scientific and numerical audit. Accepted:
- shadow geometry, the geodesic solver, observer-frame transformations and horizon continuity;
- the ring interpretation, higher-order image geometry and asymptotic e^-pi narrowing;
- the image-order diagnostics, the combined point-strip configurations, exact straight-edge coverage and unrestricted crossing evaluation;
- the construction-frame and observer-validation fixes.

**Configurations.** The preferred developmental configurations, after combined regression validation, are economical D09-S1-R3 + `point-strip` + `line-emission-exact` and quality reference D09-S1-R3 + `point-strip` + `line-emission-x-exact`. The non-exact modes remain regression references. The interactive default is unchanged.

**Not accepted.** Deferring the unresolved third-order radiance integration entirely to I10. I3 remains open: RING-01/02 must establish trustworthy references and an accurate higher-order integration method.

## 2026-12-09 · RING-01/02 higher-order integration (recommendations, awaiting review)

**Findings.**
- **Reference.** A float64 boundary-aware reference (closed-form orbits, exact emitting intervals, quadrature in log|α − α_c|) is accurate to ≤ 0.4% per pixel.
- **Detection failure.** The production configurations miss third-order lines entirely: radiance-based flagging never sees them. The result is up to 213 codes per patch.
- **Graded sub-sampling** in the strong-deflection coordinate, with geometric detection from a per-observer reach table, cuts the worst patch error to 4–12 codes at 32 × 2 per S1 sample.
- **Floor.** The remaining floor is the renderer's float32 geodesic: crossing 4 off by 2.5–10 texels, and 80–190 texels inside the horizon. It is not sampling.

**Recommended for review:**
- adopt `line-emission-xg-exact` as the final-quality higher-order method, with `line-emission-x-exact` kept as the regression reference;
- build a per-frame float64 orbit table for crossings ≥ 4 and the interior;
- schedule the graded band as bounded work (I10).

**Rejected:**
- radiance-based detection;
- uniform κ-adaptive subdivision (lattice-dependent, misses crossing 4);
- smaller RK4 steps and compensated summation (they do not reduce the floor);
- integrated approximations for crossings ≥ 5;
- artificial ring emission or widening.

[Report](RING-01-02.md)

## 2026-12-09 · RING-01/02 accepted; xg is the preferred higher-order candidate

**Independent review.** RING-01/02 is accepted. Accepted elements:
- boundary-aware reference integration;
- the float64 closed-form orbit reference;
- the strong-deflection coordinate;
- geometric detection;
- graded spatial integration;
- exact straight-edge coverage;
- the corrected crossing-index and narrowing interpretation;
- reference-based flicker measurements;
- the combined exact-edge regression.

**Candidates and preservation.**
- **Preferred higher-order development candidate:** D09-S1-R3 + `point-strip` + `line-emission-xg-exact`.
- **Preserved:** `line-emission-xg-fine-exact` as a higher-budget control, plus the economical and final-exact configurations.
- **Interactive default:** unchanged without explicit authorization.

**I3 remains open:** the float32 geodesic precision limitation is to be addressed by a focused follow-up (RING-01/03, orbit tables).

## 2026-12-10 · RING-01/03 orbit tables (recommendations; accepted, see below)

**Findings.**
- **Accuracy.** A per-state float64 orbit table (256 × (1024 + 1024), split plain/sheared, 8 MB, 4–10 s to build) locates crossings 1–7 within 0.11 texel. That is 25× to 2,000× better than RK4.
- **Where it matters.** With the table, geometry is no longer the limit. It removes the inside-horizon and film-end errors: film end at 8K, band worst pixel 26 → 3.4 codes; crossing-4 flux −10% → −2%. It removes RK4's crossing-5+ flicker: up to 40 → about 4 codes.
- **What remains** is sampling, mostly across ψ.
- **A renderer bug.** The D09 field's textures overwrote the table's texture units. Fixed by moving the table to units 13/14, with a test.

**Recommended for review:**
- **Final quality:** `line-emission-xgt-qq-exact` (64 × 16 per S1 sample, H3).
- **Development:** `line-emission-xgt-exact` (32 × 2, about `xg`'s cost).
- **Kept as controls:** `xg` and `xg-fine`.
- **The 10⁻³ px critical-distance cutoff is kept.**
- **Exact per-sub-frame tables are kept:** the frame-centre table costs up to 0.44 texel.

**Rejected:**
- **H1/H2** (table only for later crossings). Mixing representations within one orbit made 1 r_g worse: 19 codes against 12.
- **Linear blending of tables across radii.** Neighbouring tables are tabulated about different α_c.
- **A smaller inner cutoff.** It coarsens the outer cells and does not improve flux.
- **`xgt-q`.** No gain in the equatorial 8K crops.

**Open for the reviewer:**
- the 60 r_g tangential deficit;
- crossing 5+ at native 8K: slow per-pixel convergence and a +20% excess at the film end (0.002% of the crop's light, ≤ 1.4 codes), cause not established;
- d²u/dα² accuracy at crossings 1, 6 and 7;
- the ordinary sampler's edge pixels outside the band.

[Report](RING-01-03.md)

## 2026-12-10 · RING-01/03 accepted; I3 complete; SKY-01 (I4) opened

**Independent review.** RING-01/03 is accepted, and I3 is complete within the current scope, with documented residual limitations. Accepted:
- float64 closed-form orbit geometry;
- the split plain/sheared orbit table;
- critical-relative coordinates;
- H3;
- geometric detection;
- graded integration;
- third- and fourth-crossing integration;
- reference-based temporal stability in the tested composite scenes.

**Preferred configurations** on D09-S1-R3 + `point-strip`:

| Use | Configuration |
| --- | --- |
| Economical experiments | `line-emission-exact` |
| Development | `line-emission-xgt-exact` |
| Quality reference | `line-emission-xgt-qq-exact` (not yet the final production configuration) |

All previous configurations and references are preserved, and the interactive default is unchanged.

**Carried forward** (the review's list):
- **Crossing 5+ at native 8K:** per-pixel p95 is 44–101% with `xgt-qq`. At the film end crossing 5+ is about 20% too bright: 0.002% of the crop's light, ≤ 1.4 codes. The harness–production discrepancy is unexplained. It stays an open engineering issue, with a reproducible failing case preserved for I10; its significance is to be revalidated after I5.
- **Other numerics:** distant tangential sampling is imperfect, and the second-derivative channel is unreliable at extreme crossings.
- **Edge pixels:** disk edges outside the graded band reach 5–25 codes.
- **Not yet established or supplied:** temporal convergence of the full film, an orbit-table motion clip, and headset validation.

**Preserved failing case for I10:** `tools/i10_cross5_case.py`, with data in `tools/data/i10_cross5/` (tracked).
- **Contents:** the film-end and horizon observer states, the production and harness configurations, standard and fine references, the `xg`/`xgt`/`xgt-qq` crossing-5+ crops and the 64 affected pixels per state.
- **Reproduction:** `check` re-renders the production crops bit for bit and confirms the failure persists. Verified 2026-12-10.

**No further broad photon-ring iteration.** I4 (background universe) begins as SKY-01/01. [Brief](../requirements.md)

## 2026-12-10 · SKY-01/01 background universe (recommendations; accepted, see below)

**Findings.**
- **S0 is artistic.**
  - Its lattice stars leave bullseye holes and rings at the six axis directions.
  - Brightness spans only 7 magnitudes (log N slope 0.12–0.14).
  - Colours are uncorrelated with brightness.
  - Its dust clouds are near-field and change 3–4.5× during the fall.
- **SKY-01, a population model of a fictional disk galaxy seen from inside its disk,** reproduces the anchors:
  - whole-sky counts of 5,202 at V < 6 and 403,887 at V < 10 (references about 5,000 and 380,000), slope 0.47;
  - naked-eye colours of 3,600–13,500 K;
  - plane concentration and dust lanes;
  - unresolved light from the same model, with no double counting.
- **On the GPU it keeps the point-star treatment:**
  - flux conserved to 0.03%;
  - lensed magnification within 0.15% of the float64 closed form;
  - correct disk occultation;
  - 121 MB of textures and no frame-cost increase.
- **Sky × transmission at disk-image edges.** Separately averaged, it errs per pixel (12–39% p95 in the transmitted sky) but is invisible (≤ 2.3 codes) and unbiased over whole fields.

**Recommended for review:**
- **Environment:** a fictional disk galaxy seen from inside (B built as D), with no real location and no real catalogue.
- **Development background:** adopt SKY-01 as the `sky_model=sky01` option. S0 stays the default.
- **Hand to I6:** presentation PSF and exposure. **Hand to I5:** spectral rendering from the stored Teff.

**Rejected:**
- **A real Earth-observed catalogue** (Gaia, Tycho). It would place the hole at the Sun with Earth's constellations, and its commercial terms are unconfirmed.
- **Licensed survey sky maps.** Licence terms, and the real-sky implication.
- **Uniform seed-calibrated star means** for a non-uniform sky.
- **Background parallax for a sense of motion.**

[Report](SKY-01-01.md)

## 2026-12-10 · SKY-01/01 accepted; SKY-01/02 opened

**Independent review.** SKY-01/01 is accepted, and SKY-01 is approved as the developmental background universe. The accepted foundations:
- the fictional disk-galaxy environment;
- the procedural stellar populations (twelve types);
- the magnitude, temperature, distance and extinction representation;
- thin disk, thick disk, halo and bulge;
- clumpy dust;
- a direction-only celestial sphere;
- equi-angular cube indexing;
- spatially varying unresolved radiance;
- flux-normalised kernels and the existing lens mapping;
- extended radiance fields;
- texture-unit safeguards.

S0 and SKY-01/01 are preserved as references, and the interactive default is unchanged. I4 remains open.

**Reviewer's findings.** SKY-01 is more convincing than S0, and its native 8K lensed arcs are a success; S0's lattice artefacts are unacceptable for VR. However:
- the galactic band lacks visual presence;
- the bright/faint star hierarchy is weak;
- the neighbour galaxy reads as a faint smooth glow, not a recognisable landmark;
- the rear-facing samples are very dark, partly through the frequency approximation, which must not be overridden.

**Open questions raised:**
- the isolated-star flux excess (4.16%);
- the 31-code orientation difference;
- resolved/unresolved accounting;
- significant stars under the mean fallback;
- bright-source occultation.

[Brief](../requirements.md)


## 2026-12-10 · SKY-01/02 sky candidate (recommendations; awaiting review)

**Findings and fixes:**
- **Control:** SKY-01/01 frozen and reproduced bit-exactly.
- **Accounting v2:** one grid and one threshold; every star counted once; threshold-invariant to 5.6e-16.
- **Validation:** independent, against Tycho-2 latitude counts, the naked-eye count and the O/B fractions; not fitted.
- **4.16% excess:** explained as neighbouring stars plus mean-map seam reconstruction of lone spikes.
- **31-code orientation difference:** explained as sub-sample kernel widths; fixed by the parent PSF (×50–65 smaller).
- **Bright stars near the critical curve:** exact with the 4,096-star hybrid; the control smeared them (peaks 3–61%).
- **Galaxy:** a structured spiral (arms, dust lanes, knots, Freeman disk, inclination-correct), moved to 35° north of the hole (b = 24°, contrast 17× against 3.9×). Recognisable at normal presentation and visible along the whole trajectory.
- **Presentation:** a sky-only ratio ×2.83 (`sky02g`) recommended for development; grading is I6's.
- **Occultation:** no significant defect, so no correction.
- **Temporal:** stable (flux within 0.07–0.15%).
- **Encoding:** the HEVC master keeps 87–100% of point sources; streaming rates lose faint stars (encoder limit). A Quest 3 sample was produced.
- **Spectral readiness:** five temperature bins per diffuse texel recommended for I5.
- **Cost:** the exact hybrid costs 2.4–4.2× per 8K frame in the strong field (the open decision).
- **Finding:** the presentation bloom under-samples point sources (pre-existing; separate improvement).
- **Regression:** CPU 131 passed, GL 166 passed.

**Recommended for review:**
- **Development background:** adopt `sky02` (or `sky02g` with the artistic ×2.83 sky-to-disk ratio) as the development background. S0 stays the default; sky01 stays the control.
- **Galaxy:** north, 35° from the hole, 400 kpc, r_d 3.2 kpc, inclination 55°.
- **Hybrid cost** (one of):
  - keep the exact hybrid and accept its cost;
  - restrict it to development and quality configurations;
  - fund a significance criterion with an all-star mean map.
- **Hand to I5:** star extinction packing (a parallel R16F texture, or packing into the record) and a five-bin diffuse spectral record.
- **Hand to I6:** final grading of the sky ratio.
- **Separate improvement:** the bloom downsample fix, which changes the D09 references.

**Rejected:**
- **Moving the galaxy closer** to make it recognisable: surface brightness is conserved, so contrast is set by placement.
- **Exposure increases for sky presence:** they change the disk.
- **A 3′ PSF:** it loses stars and draws a fallback boundary ring.
- **A flux-encoded mean map:** it did not fix the seam errors.
- **A step cap on the hybrid's walk:** it drops stars from long arcs.
- **Coarser bright index cells:** no speed gain.

[Report](SKY-01-02.md)

## 2026-12-10 · SKY-01/02 accepted; SKY-01/03 opened

**Independent review.** SKY-01/02 is accepted. The accepted elements:
- the fictional disk-galaxy environment, with the population model and its independent validation;
- accounting v2;
- the structured neighbouring galaxy: 55° inclination, north 35° placement, 400 kpc (provisionally);
- the parent-pixel PSF;
- the explicit significant-star hybrid;
- the existing occultation approximation within its demonstrated limits;
- deterministic generation;
- the cube-index architecture.

**Preferred configurations:**

| Name | Role |
| --- | --- |
| S0 | original reference |
| sky01 | frozen SKY-01/01 reference |
| sky02 | radiometric comparison reference at the parity scale |
| sky02g | cinematic development configuration |

The 2.83 gain is an explicitly artistic sky-to-disk ratio. The exact 4,096-star hybrid stays the quality reference. No experimental sky becomes the interactive default without authorization.

**Next.** I4 stays open for SKY-01/03, a focused final validation, on `sky-01-iteration-03` from `b620635`. It covers:
- candidate-cutoff sensitivity;
- the original orientation regression;
- hybrid capacity;
- mean-map residuals;
- a significance criterion (P1);
- forward-mapping feasibility (P2);
- HDR headroom;
- a headset diagnostic;
- the I5 handover;
- the I6 bloom record.

[Brief](../requirements.md)

## 2026-12-10 · SKY-01/03 final I4 validation (recommendations; awaiting review)

**Findings:**
- **Freeze:** sky02 and sky02g are frozen (`tools/data/sky02_freeze/`) and regenerate from scratch bit-exactly.
- **Cutoff:** no star is lost from the resolved range at V ≤ 11; at v_lim 12, 2 in 2.7 million. The generator is retained.
- **Orientation:** the original regression (sky01 31 / 27 / 246) becomes max 4 codes, 0 pixels above 4 and 5 above 1 with sky02.
- **Capacity:** in strong-field fallback zones, stars beyond the explicit set remain individually visible. 4,096 against 16,384 differs by up to 82–131 codes over 1–4% of a 60° view, with flux exact. Convergence is slow, and the result holds across seeds.
- **Mean map:** sufficient for faint sources (flux 0.1%, mip bias at most 2% at edges and corners, invisible seams).
- **P1 significance criterion:** implemented but no gain, and its bound is not strictly conservative. Not adopted.
- **P2 forward mapping:** feasible (0.11 px, 0.2% flux, occultation exact, about 1 s CPU per radius). Integration is assigned to I10.
- **Performance:** the exact 4,096 hybrid is retained. Its cost is the walk's length and per-thread array, which gives concrete I10 foundations.
- **HDR:** headroom before the half-float target falls to 2.9× inside the horizon, a risk for I5.
- **Headset:** six 8K segments and a 21 s tour (HEVC CRF 16, spherical tags). Not viewed in a headset.
- **Handovers:** the I5 handover (film g range 0.38–8.2) and the I6 bloom correction are recorded.
- **Regression:** CPU 135 passed, GL 171 passed.

**Recommended final I4 configurations:**
- S0: the original reference.
- sky01: frozen.
- sky02: frozen, the radiometric reference.
- sky02g: frozen, cinematic development.
- The exact 4,096 hybrid as the quality reference; `bright_n=16384` optionally for quality renders (+27% at the photon sphere).
- The galaxy as accepted.

**Handed on:**
- **I10:** forward mapping and the walk-cost foundations (an array-free single-row path, occupancy skipping).
- **I5:** extinction packing, a validated diffuse spectral record over g = 0.38–8.2, and float32 scene headroom.
- **I6:** the bloom correction.

**Rejected:**
- **P1:** no saving.
- **Reduced capacities:** they lose visible stars.
- **A deeper candidate cutoff:** no effect at V ≤ 11.

[Report](SKY-01-03.md)

## 2026-12-10 · SKY-01/03 accepted; I4 complete; LIGHT-01/01 opened

**Independent review (recorded separately from LIGHT-01's findings).**
- SKY-01/03 is accepted, and I4 is complete within its current scope.
- Preferred configurations are unchanged: S0, sky01, sky02, sky02g, with the exact 4,096 hybrid as the developmental reference.
- The 4,096 hybrid is not converged in strongly lensed regions (up to 137 codes against 65,536 stars). The mandatory stellar work is assigned to I10: forward mapping or another converged architecture, branch enumeration, partial transmission, caustics, flux-normalised PSFs, temporal continuity, catalogue scalability, array-free traversal and occupancy skipping.
- P1 is rejected. P2 is accepted as a proof of concept.

## 2026-12-10 · LIGHT-01/01 relativistic spectral transport (recommendations; awaiting review)

**Findings:**
- **Frequency conventions:** correct. The renderer's sky and disk g agree with an independent covariant trace to about 1e-10.
- **RGB approximation:** inadequate. Against shifted spectra it errs by factors of 0.03–10⁴.
- **The g = 4 cap:** binds inside the horizon for 99% of lensed star images and all of the disk's higher orders (film maximum g = 8.2).
- **HDR:** no clipping in any measured state. Production headroom falls to 2.9×; the spectral path's minimum is 4.9×.
- **Compact representation:**
  - the source table (T, A_V, g), 6.5 MiB, at most 1.2% in Y;
  - the diffuse population tabulated per direction, because temperature bins fail on the line-of-sight extinction spread.
- **Physical disk:** blue-white for every thin-disk scenario. The golden palette is artistic.

**Recommendations (not adopted; owner decisions):**
1. **Scenario:** a supermassive black hole of about 10⁹ M☉ at 3% Eddington. Thin, optically thick Page–Thorne disk, T_max ≈ 29,000 K.
2. **Disk model D2:** a thermal photosphere with the D09 field as local flux, counted once. D1 and D3 are documented alternatives.
3. **Development configuration:** the spectral sky (`sky02gs`), D2 and a float32 scene target, with no frequency cap (table domain g ∈ [0.25, 12]).
4. **Keep:** blackbody sources, with atmosphere templates next. Extinction is CCM/O'Donnell in the emitted frame, records packed (T, A_V) in the existing channel.

**Rejected:**
- a larger cap;
- compact bin records for the diffuse light;
- an emission-line component for the galaxy at the current resolution;
- wavelength-dependent disk opacity;
- per-tap g everywhere: ≤ 1.3% except at the inner edge, which is handed to I10.

**Revisit if:**
- the owner chooses a cooler scenario (filament contrast, inner-edge g);
- the rear sky's atmosphere effect is visible (atmosphere templates);
- I6 changes the display (white balance, gamut, bloom buffers).

Reference: `docs/LIGHT-01-01.md`, branch `light-01-iteration-01`.

## 2026-12-11 · LIGHT-01/01 accepted; LIGHT-01/02 physical sources, scenario and thermal material (recommendations; awaiting review)

**Review.** LIGHT-01/01 is accepted. The scenario and D2 stay provisional, I5 stays open, and the golden D09 palette stays as an artistic alternative.

**Findings:**
- **Scenario:** only the report's luminosity was wrong (3.77 × 10³⁸ W is right for 10⁹ M☉ at 3%). The modelled annulus gives 28.5% of a full disk's light and about 10% of its visible light.
- **Defect found in 01:** 14 catalogue supergiants below 2,000 K made resolved starlight up to 10× too bright under strong blueshift. Fixed by temperature floors in the spectral model; the catalogue is unchanged.
- **Atmospheres:** ATLAS9 and PHOENIX by luminosity class replace blackbodies (1.5–2× in the unresolved sky at g = 0.5 and 4).
- **Diffuse light:** 01's table was not converged in the Galactic plane, and filtering with a centre factor erred by up to 480%. Linear coefficient maps replace it.
- **Material filtering:** D5 with the field filtered was up to 48% too bright in minified disk images. It is now filtered as radiance (0.7% or less at production sampling, first and second orders).
- **Material:** D09 implies only 0.074 dex of temperature scatter, which is why D2 looked smooth (contrast 0.16 against D0's 0.49).

**Recommendations (owner decisions):**
1. **Scenario B** (10⁹ M☉, 3% of Eddington, 29,225 K). C stays an alternative. Drop A: only marginally thermalised.
2. **Material D5:** local flux ∝ m², energy conserved, scattering limb law, filtered as radiance. Phenomenological amplitude (0.15 dex), labelled as such.
3. **Development configuration:** `sky_model=sky02ga`, `disk_spectral=D2`, `disk_flux_power=2`, `disk_limb=True`, `disk_part_g=True` (optional: no visible benefit measured), `disk_radiance_filter=True`, `scene_f32=True`, no cap.
4. **Scope statement:** the film shows the luminous inner disk, 6–18 r_g. An outer disk would be its own improvement.

**Rejected:**
- D1 as the final material (no physical basis at these optical depths);
- a fixed colour correction of 1.7 for B and C;
- finer direction tables (linear maps are better and filter exactly);
- per-level normalisation of the filtered field (conserves total energy, not visible light);
- any display-contrast multiplier.

**Revisit if:**
- I6 chooses a white balance or a warm grade;
- I8 revisits the disk clock (5.1× faster than Keplerian in proper time) or the outer disk;
- I10 integrates forward-mapped stars.

Reference: `docs/LIGHT-01-02.md`, branch `light-01-iteration-02`.

## 2026-12-11 · LIGHT-01/02 accepted; LIGHT-01/03 consolidation and the final I5 reference (awaiting review)

**Review.** LIGHT-01/02 accepted. Preferred physical reference: scenario B with D5 and `sky02ga`; C a configurable alternative; D0 the frozen artistic reference.

**Findings and changes:**
- **Defect found in LIGHT-01/02's D5:** 0.6% of the area carried 38% of the energy (up to 163,000 K), and its flux was not conserved per ring as claimed (film luminosity 0.82–1.53 of target).
- **Fixed:** local flux bounded at about 10× the ring mean (where a one-zone disk reaches H/r = 0.1) and a fixed radial profile. Now 0.85–1.12 and at most 51,000 K. The disk is 21–26% brighter with about a fifth less local contrast.
- **Filter:** one radiance filter for D1–D3; colour from the mixture's spectral slope (Δu'v' ≤ 0.004), no extra memory.
- **Warm sky explained:** the true infrared-bright spectra of M giants. Physical; kept.
- **Stars:** implausible combinations carry at most about 4% of strongly blueshifted light; no correction.
- **Presets:** `I5-B` (reference), `I5-C` (alternative). All frozen references exact; interactive default unchanged.

**Decisions (recommended):**
1. Adopt `I5-B` as the I5 developmental reference, despite its softer look than LIGHT-01/02's D5.
2. No local colour correction by default: 7–9% less light, no visible colour change. Available through D3.
3. Keep the single scattering limb law.

**Rejected:**
- per-frame or per-ring-instant normalisation (hides real variability, adds artificial correlation);
- a larger flux power or contrast multiplier to recover the lost contrast;
- a second filter map (+171 MiB for an invisible gain);
- changing the warm stars' colours or the frozen catalogue.

**Assigned:** outer disk and disk clock to I8 (mandatory); bloom, gamut, white balance and exposure to I6; temporal sky variation to I7; stellar convergence and crossing 5+ to I10.

Reference: `docs/LIGHT-01-03.md`, branch `light-01-iteration-03`.

## 2026-12-11 · LIGHT-01/03 accepted, I5 complete; CINEMA-01/01 presentation pipeline (awaiting review)

**Review.** LIGHT-01/03 accepted. `I5-B` with economical lensing is the development reference.

**Findings and changes:**
- **Bloom defect fixed:** the old bloom skips columns (barred halos), wanders, changes size with resolution and gives a star at a pole 5× its light. The new glare is defined in degrees on the sphere and moves 6% of the light instead of adding any.
- **Old display was not neutral:** it hides a split tone and a 0.82 gain. Kept unchanged as the legacy control.
- **New opt-in display** (`display=cinema`): glare, exposure, white balance, constant-luminance gamut handling, a balanced tone curve, dither, 8 or 10 bits. +0.08 s per 8K frame.
- **Provisional look:** C1, a half-way white balance (blue-white disk, warm sky), −0.5 EV. Preset `I6-DEV`. C3 is a labelled artistic warm grade.
- **Disk-edge leak** traced to float rounding in the edge ramp; opt-in fix `disk_edge_exact`.
- **Physical radiance** and all frozen references unchanged.

**Decisions (recommended, provisional until I8):**
1. Glare redistributes light; compact profile (0.15–1.35°). Wider profiles lift the shadow.
2. C1 palette, balanced tone curve, one fixed exposure for the film.
3. No shadow toe for the rear hemisphere and no time-dependent exposure.
4. 10-bit HEVC as the candidate master format (halves banding).

**Rejected:**
- the minimal 2 × 2 bloom fix (cures the bars, keeps the other faults);
- an additive bloom with a threshold;
- Khronos Neutral (deletes a quarter of the sky at 14 r_g) and Hable (hue shifts, no stated licence);
- raising the sky gain.

**Open for the owner:** palette, glare strength, tone contrast, rear view; all need headset feedback.

Reference: `docs/CINEMA-01-01.md`, branch `cinema-01-iteration-01`.

## 2026-12-11 · CINEMA-01/01 accepted; CINEMA-01/02 refined presentation (awaiting review)

**Review.** CINEMA-01/01 accepted; `I6-DEV` the provisional configuration.

**Findings and changes:**
- **Why the disk looked like a textured surface:** its hottest gas reached only 48% of the display's brightness and highlight contrast was squeezed 2.5-fold.
- **Refined look R1** (preset `I6-R1`): a curve that approaches white without clipping, a dark-surround contrast of 1.15, 40% white balance, 4.5% glare, −0.9 EV. Same radiance; hottest gas at 78%, local contrast 0.145 → 0.20.
- **Green cast explained:** blueshifted M-giant light is greener than a blackbody; white balance amplifies it. R1 nearly halves it.
- **Sphere validated:** turning the sky changes the picture no more with glare than without; light within 0.14% everywhere.
- **Delivery:** 10-bit video was 0.4% too bright (FFmpeg's 16-bit white level), fixed. The faint sky depends on how the player decodes our code; a 2.2 code is available for the headset test.
- **Star colour in video:** lost to 4:2:0 and compression about equally, not to bit depth.
- **Physical radiance** and all frozen references unchanged.

**Decisions (recommended, provisional until I8):**
1. `I6-R1` replaces `I6-DEV` as the development presentation.
2. 10-bit HEVC as the master, with fixed dither.
3. The spherical glare architecture stays as it is; headroom configurable, fixed per render.
4. The output code stays sRGB, tagged BT.709, until a headset test says otherwise.

**Rejected:**
- a hard white limit (7–13% of the film-end disk clipped);
- strong highlight desaturation (looks like a stain);
- frame-varying dither (flickers after compression);
- a shadow toe and any green suppression.

**Deferred:** a warm grade by light source (artistic; needs a second accumulation target).

**Needs the owner:** headset feedback on brightness, faint sky and output code.

Reference: `docs/CINEMA-01-02.md`, branch `cinema-01-iteration-02`.

## 2026-12-14 · TEMPORAL-01/02 accepted; TEMPORAL-01/03 consolidation (I7; accepted 2026-12-15)

**Review.** TEMPORAL-01/02 accepted; I7 open. Preferred configuration established as the preset `I7-DEV` (digest `b07f80e5d2531d55`; `9b36b2ea94a628da` under the name `I6-REF`, the digest reported in 02). Every earlier preset and the interactive default unchanged.

**Findings and changes:**
- **Native GL crash resolved.** moderngl_window 3.1.1's `destroy()` is a no-op; four tests leaked pyglet windows; pyglet still treated a leaked window's context as current, and its finalisers (run by Python's cyclic GC during `test_sky01`) deleted GL names in the catalogue sky's standalone context, its VBO among them. Minimal reproducer 3 of 3. Tests now close windows; two clean conventional full runs (255 passed).
- **Context contract:** pyglet creates the renderer's context through its legacy path when no pyglet context exists (shadow window off), ignoring the requested 3.3 core attributes; output identical either way; recorded.
- **Boundary width:** the band's error depends only on the sample count; k = 4/8 only touch already small residuals just outside it (+5–18% time). Keep k = 2, 32 samples (64 the quality alternative). The 256-instant reference agrees with an independent 512-instant set to 0.25–0.48 codes p99, max 2.5.
- **Encoder memory:** standard x265 needs 14.1–14.3 GiB committed at 8K, a fixed pipeline cost (equal at 60 and 180 frames); `frame-threads=1:pools=8` gives identical pictures at 12.2 GiB. Encoding needs memory-heavy applications closed.
- **Keyframe pulse:** reproduced (6.8× distant, 2.3× close-disk); it is error accumulation within a GOP reset at each key frame, not a bad key frame; ipratio, pbratio and GOP length do not change it; lower CRF reduces its absolute size; VBV-capped rate starves key frames.
- **Production:** content-checked deliveries with decoded-frame hashes, file-hash re-verification (0.022 against 2.1 s per frame), provenance, commit-charge stop, memory-safe x265 defaults. Native 8K I7-DEV trial: every recovery test passed; bounded-retention re-rendering bit-identical on this machine.
- **Corrections:** the film's proper time is 218.8 M (12.5 days), not 77.2 M; bounded retention deletes the lossless source (lossy delivery and deterministic re-rendering remain); the 239-pass run deselected two tests.

**Decisions (recommended):**
1. Adopt `I7-DEV` as the I7 development configuration; revalidate after I8 and I10 (handover list in the report).
2. Production defaults: x265 `frame-threads=1:pools=8`, 60-frame checkpoints, 180-frame batches, closed GOP 60, CRF 12 control; trial delivery candidate CRF 10; reject VBV-capped rates.
3. Keep `keep` retention by default; bounded retention only after the content check.
4. Close windows explicitly; never keep a pyglet window beside standalone moderngl contexts.
5. I10 renamed "Rendering convergence and performance", with narrow higher-order disk spatial convergence mandatory.

**Rejected:** widening the band (no benefit where it matters); ipratio/pbratio or GOP changes to suppress the pulse metric; a VBV-capped 300 Mbit/s delivery; the socket reader in production integrity checks; changing the trajectory in I7.

Reference: `docs/TEMPORAL-01-03.md`, branch `temporal-01-iteration-03`.

## 2026-12-13 · TEMPORAL-01/01 accepted; TEMPORAL-01/02 (I7, awaiting review)

**Review.** TEMPORAL-01/01 accepted; I7 open; the production schedule frozen as a control.

**Findings and changes:**
- **Shadow boundary:** the error is narrow higher-order disk images moving across pixels within the exposure (83–93% of it at 8–60 r_g), not coverage or classification; visibility events are rare. Localized reference (1,025 + 997 instants) uncertain to 0.06–0.30%.
- **Geometric boundary refinement:** flag the critical curve's band over the exposure (± 2 px, about 0.03% of a panorama) analytically and integrate only those pixels with more samples. The boundary equals a 32-sample frame; no blur, ring and shadow untouched. Opt-in (`boundary_total`, `boundary_refine`, `boundary_flag`); digests unchanged.
- **Preferred configuration:** production sample counts, exact field, 32 boundary samples (`9b36b2ea94a628da`). Better than the frozen production schedule in every window and 8K panorama (photon sphere: pixels over 4 codes 184 → 107; 14 r_g: 197 → 15); about 1.4–1.6× its frame cost (~87 h estimated for the film against 61).
- **R3 replaced by the exact field:** R3 is the largest non-boundary error at 5–42 r_g (2–8×); the exact field costs 5–8% per frame.
- **Remaining:** the photon-ring line keeps 7–8-code single-pixel maxima with 32 boundary samples (3–5 with 64, about 17% more render time; measured against an independent 256-instant ring reference, since the 64-sample full-frame reference shares a 64-sample candidate's instants and is itself 3–5 codes off on the ring); far from the hole the boundary is spatially unresolved by the 2 × 2 footprint (4 × 4 changes it 110–430%): temporal refinement cannot fix that.
- **Encoding:** delivery error is at least 50× the rendering error on the same frames and regions; standard 10-bit CRF 12 ≈ 2.8 codes RMS (CRF 8 1.9; 240 Mbit/s 1.4–2.6). Keyframes pulse (frame-to-frame residual ×2.3–6.9 at a closed GOP or batch boundary). x265 memory grows with sequence length (14.2 GiB at 180 frames).
- **Defects fixed:** delivery chroma sampled at the centre while signalled left; a first-frame display defect when textures were created mid-frame (they bind to unit 31); 768 MiB of unused 8K buffers; an unbanded masked 8K draw caused a watchdog reset.
- **Production workflow:** `cosmic_engine/production.py` (hashed frame logs, atomic manifests, deep verification, closed-GOP batches, assembly with spherical metadata); eight recovery tests identical to the uninterrupted run; default retention keeps every master.
- **Clocks:** geometric units (G = c = M = 1); 1 M ≈ 4,925 s for scenario B; the fall is 77.2 M (4.4 days). Retarded time not implemented (I9).

**Decisions (recommended):**
1. Adopt geometric boundary refinement with a fixed boundary sample count per frame (`boundary_total`); no screen-space smoothing, no widening or suppression of the ring.
2. Replace R3 with the exact field per sample. Do not interpolate fields (D5 is non-linear).
3. Preferred temporal configuration for TEMPORAL-01/03's production trials: production counts + exact field + 32 boundary samples. `I6-REF` stays frozen. Quality option: 64 boundary samples (ring line halved, ~17% more render time); the review chooses.
4. Allocate GPU textures before a frame begins (texture creation binds the default unit, 31, which the disk material uses).
5. Delivery: standard x265 10-bit, left chroma sited and signalled, closed GOPs; CRF 12 by default, lower where bitrate allows; the keyframe pulse to be mitigated before production.
6. Production: segments with hashed frame logs; never delete the only recoverable source; masters on a second drive for the film (strategy C).

**Rejected:** range and hybrid flags (cost without benefit; the range flag's large masked draws risk the watchdog); field interpolation; 128 boundary samples at 16-sample frames (twice the cost for the last few codes); claiming a film render time.

Reference: `docs/TEMPORAL-01-02.md`, branch `temporal-01-iteration-02`.

## 2026-12-12 · CINEMA-01/03 accepted (I6 complete); TEMPORAL-01/01 (I7, awaiting review)

**Review.** CINEMA-01/03 accepted; `I6-REF` is the preferred configuration, `hevc-light10` the development encoder, `srgb-bt709` provisional.

**Findings and changes:**
- **Temporal methodology:** definitions of a frame (exposure-integrated scene-linear light), a 129-sample dyadic reference per frame carrying every midpoint rule to 64, trapezoid and Simpson, a native-8K crop sampler equal to the production renderer to 2 × 10⁻⁷; reusable (`cosmic_engine/temporal.py`, `tools/temporal01*.py`).
- **Production is converged at p99:** 0.03–0.15% scene-linear, 0.05–0.30 ten-bit codes after the look, in 11 windows from 60 r_g to the film's end; its frame-to-frame change is 100–400× below the scene's.
- **Weak spots:** shadow edges (1–8.5% p99), R3 field reuse (as large as the quadrature at 14–30 r_g).
- **Schedule:** a film-time heuristic; 4 samples would suffice in every measured window. 16 samples inside 5 r_g cost about two-thirds of the film's 61 h. Not changed yet.
- **Spatial dominates:** star images depend on the sample count (no convergence); disk and diffuse sky converge. An I10 problem.
- **Stars:** single stars keep 99.1–99.99% of their flux frame after frame, except one preserved failure (67–92%, jumps to 21%) at the photon sphere and horizon.
- **Journey:** continuous; no horizon flash; the film clock's acceleration steps at 240 s by design. Shutter barely matters on this trajectory (motion is sub-pixel per frame); none selected.
- **Fixed:** a 331 MiB-per-renderer VRAM leak (pyglet shadow window; also the teardown exceptions); 10-bit per-frame output and truncated-sidecar resume.
- **Encoding and workflow:** compression dominates the delivered error (3–7 codes RMS, about 10× the render's temporal error); 4:2:0 halves star saturation. On real 8K frames the standard x265 settings (`hevc-master10`) beat `hevc-light10` on error and memory (8.3 against 9.6 GiB), reversing CINEMA-01/03. Recommended workflow: short lossless FFV1 segments, then one delivery encode. Joined segments need re-tagging and pulse at key frames.
- **Frozen:** the I6 temporal baseline (`tools/data/temporal01_freeze/`), exact after all changes. Failing cases: `tools/data/temporal01_failing/`.

**Decisions (recommended):**
1. The temporal target is the exposure-integrated scene-linear frame; convergence is always measured at a fixed shutter, against a reference whose own error is estimated.
2. Errors are judged in scene-linear radiance with a luminance floor at the near-black display level, and in 10-bit display codes; never by reduced frame-to-frame variation alone.
3. Keep the production schedule, R3 and the shutter unchanged in this iteration; propose a measured schedule in TEMPORAL-01/02.
4. Offline renderers own their GL context (pyglet shadow window off).
5. Production workflow: short lossless 10-bit segments, one delivery encode from the joined masters, free-disk checks before 8K encoding.
6. Proposed: the development encoder returns to the standard x265 settings (`hevc-master10`, lower CRF); `hevc-light10` is not lighter on real frames.

**Rejected:** temporal smoothing or denoising; larger stars or stronger glare to hide stellar defects; selecting a shutter before I8's journey; a local stellar correction ahead of I10's forward mapper.

## 2026-12-11 · CINEMA-01/02 accepted; CINEMA-01/03 consolidation (awaiting review)

**Review.** CINEMA-01/02 accepted. The reviewer recommends R1 as the film's primary look; the warm disk stays an artistic alternative.

**Findings and changes:**
- **`I6-REF`:** the I6 development reference. R1 unchanged, plus invalid light removed before the glare, a 10-bit master and a separately chosen delivery.
- **Tone curve verified:** continuous, rising in luminance, GPU equals its definition. After rounding, very bright light does reach white (none of the disk in the frames tested).
- **SDR delivery defined:** the code inverts the assumed display (sRGB, 2.2, or BT.1886); no camera curve. Current sRGB code kept provisionally; 1/2.2 has the smallest worst case.
- **LCD headsets:** by Meta's guidance, 73–80% of the sky's area lies below the level they can separate (1–28% of its light). Stars survive; the glow may not.
- **10 bits against 8:** 8-bit rounding caused the extra disk variation at the film start and horizon; 10 bits remove about 90% of it. Compression then adds more than rounding did.
- **Glare buffer:** the film uses at most 1.5% of the limit. Headroom 64 still clips the five-million stress case in 4K (corrects CINEMA-01/02).
- **8K 10-bit encoding** needs 10.7 GiB; a light setting (`hevc-light10`) needs 6.8.
- **Playback files ready:** calibration, line test and YouTube test, with a guide. Nothing viewed in a headset, nothing uploaded.

**Decisions (recommended):**
1. Close I6's architecture with `I6-REF`; look and delivery stay provisional until a headset test and I8.
2. Delivery is a setting of its own (`delivery=`), never part of the look.
3. Upload only BT.709-labelled files: YouTube converts an sRGB label, and its page does not say how.
4. Glare headroom stays at 8; I10 repeats the pre-conversion diagnostic.

**Rejected:**
- the BT.709 camera curve on display light (an extra exponent of 1.25);
- smoothing the curve's slope step at 3% (at most 1.3 ten-bit codes);
- sanitation as a run-time switch (it changed rounding by 0.002 of a code with the switch off; now a compile-time option).

**Needs the owner:** the headset test in `docs/PLAYBACK-TEST.md`; later an unlisted YouTube upload.

Reference: `docs/CINEMA-01-03.md`, branch `cinema-01-iteration-03`.

## 2026-12-22 · SCIENCE-01/16 recombination and bound-free opacity: the light rises, the heating law stops mattering, E's accuracy does not change; density response next, or stop (pending review)

**/15 review (received with the /16 brief).** Accepted /15 as a conditional Compton-exchange experiment. Corrections in [SCIENCE-01-15-clarifications.md](SCIENCE-01-15-clarifications.md): the 3% force figure does not hold near the inner edge, `last_scattering` is a total-extinction depth, and T_eff >= 1e4 K is a radial selection.

**Recommended.** Keep the prescribed source in the film, labelled, and E as the geometric reference. For physical comparisons use the source with bound-free opacity (model C or D) instead of /15's. Next I9 decision (not started): let the density respond to the solved temperature and opacity, or close the physical-source question.

**Evidence.** LTE recombination alone changes the film's light by at most 3.1% where all controls pass. Hydrogen bound-free opacity raises it by 26-114% at the last frame (E/E0 0.888 skin70, 0.654 skinmu, 1.065 none-C1) and by 53-91% at the opening on the credible domain: the photosphere absorbs the disk's own ultraviolet light, cool layers warm (68 r_g 7,700 -> 10,900 K) and Compton exchange falls from 0.105 to 0.024 F0 at 14 r_g. The heating law stops mattering for skin70 (ramp against uniform at the last frame -30.4% -> -0.4%; within 6% in the band even with a tenth of the hydrogen opacity). E/P - 1 at the last frame stays +13.9% / +6.8% / +4.7%. V/E - 1 at the last frame under C: +0.90 +- 0.02% (skin70), +8.21 +- 0.10% (skinmu), +0.38 +- 0.09% (none-C1), against +0.88, +7.89 and +0.24% under A. Credible domain 6.1-100 / 6.1-108 / 6.1-93 r_g; 45-52% of the solved light at the opening and 0.5-0.8% at the last frame lies outside it. LTE is doubtful at 7-43 r_g in skin70 (n = 2 and 3 populations 2-3.4x), and metals could move the 14 r_g band by up to 12-24%. 987 of 1,097 states accepted (77 of them balanced but outside /15's strict stopping rule); failures at 6.03-6.15 r_g and beyond 108-147 r_g recorded.

**Alternatives.** Put model C in the film (rejected: LTE is doubtful and metals are missing where the light forms, and the opening is half outside the credible domain); a non-LTE or metal model first (deferred: a larger step needing new data, and the heating result survives large opacity errors); more heating laws (rejected: they no longer move the light).

**Revisit when** the density follows the solved temperature, or non-LTE populations are available.

Reference: [SCIENCE-01-16.md](SCIENCE-01-16.md); `renders/refinements/SCIENCE-01/16/independent-review.zip`.

## 2026-12-22 · SCIENCE-01/15 Compton exchange: uniform heating admissible; heating of the photosphere still matters for skin70; V repaired; bound-free opacity next, or stop (accepted by independent review as a conditional Compton-exchange experiment; force table and depth label corrected in /16)

**/14 review (received with the /15 brief).** Accepted /14 as a conditional free-free energy experiment. The V comparison is corrected in [SCIENCE-01-14-clarifications.md](SCIENCE-01-14-clarifications.md).

**Recommended.** Keep the prescribed source in the film, labelled, and E as the geometric reference. The uniform-heating Compton source is the first that closes the energy budget without an arbitrary control; use it only as a labelled comparison source. Next I9 decision (not started): add bound-free opacity to the same solver (hydrogen alone is 1.0-1.8 x free-free at 550 nm in the photosphere), or close the physical-source question.

**Evidence.** With Compton exchange the original uniform heating gives a finite, converged atmosphere on every fixed column and radius solved (387 states over five structures; emergent flux within 7.1e-6 F0 and local balance within 2.1e-8 F0 where T_eff >= 1e4 K); at zero coupling it fails as in /14, and T_top scales as 1/lambda. Supported domain 6.124-72.68 r_g (theta_e <= 6.1e-4); only the innermost 0.003 r_g is relativistic, in gas already excluded as too cool. Uniform heating leaves the skin above tau_es 0.01 out of force balance (up to 2.4 g). The /14 gap between heating controls does not close for skin70 (rho/ramp at g = 7: 1.77 -> 1.74): the ramp withholds heat from the photosphere itself (tau_es < 2.4), while uniform and rho agree within 7%. Film, last frame, uniform heating: skin70 E/E0 0.669 and E/P - 1 +12.95% (ramp 0.466, +14.25%), skinmu 0.520 and +6.56%, none-C1 0.497 and +4.41%. Compton exchange changes the stills by <= 3 codes against /14 for the same heating law. V integration repaired (path step; table source read at equal column fraction): the published /14 V/E values were 0.4-0.8 points too low; now V/E - 1 at the last frame is +0.83% (skin70), +7.91% (skinmu), +0.21% (none-C1) under uniform heating, and hardly depends on the heating law (<= 0.16 points).

**Alternatives.** Put the uniform-heating source in the film (rejected for now: bound-free opacity is missing where the visible light forms); keep refining Compton scattering (rejected: it changes the stills by <= 3 codes); readjust the density first (deferred: it matters above tau_es 0.01, not where the light forms).

**Revisit when** bound-free opacity is included, or a vertically resolved heating profile is available.

Reference: [SCIENCE-01-15.md](SCIENCE-01-15.md); `renders/refinements/SCIENCE-01/15/independent-review.zip`.

## 2026-12-22 · SCIENCE-01/14 thermal balance: uniform heating inadmissible for free-free gas; balanced spectra depend on the heating profile; Compton exchange next (accepted by review as a conditional free-free energy experiment; V values corrected in /15)

**/13 review (received with the /14 brief).** Accepted /13 as a fixed-temperature transfer experiment. Corrections in [SCIENCE-01-13-clarifications.md](SCIENCE-01-13-clarifications.md): thermalisation depths, the tail bound, and withdrawal of the +-3.5-point uncertainty reading.

**Recommended.** Keep E as the geometric film reference with the prescribed source labelled as such; adopt no spectrum from /13 or /14. Next I9 decision (not started): include Compton exchange in the coupled transfer and energy equations, uniform heating first, or stop pursuing a physical source for the film.

**Evidence.** Uniform heating is inadmissible for the free-free continuum: T >= (q0/(A rho))^2 diverges in tenuous gas at every radius and structure (mass above 1e6 K 1.1e-7 to 2.7e-3), although the global flux still closes. Two controls that move <= 0.5% of the power close the budget at all radii solved (surface 6.5e-4, depth 6.7e-4 F0, worst layer 8.1e-3), removing the /13 flux defects. The balanced optical flux is 28-50% of a T_eff blackbody (550 nm, 14.149 r_g); visible light agrees between controls within 4%, but the infrared that Doppler shifts bring into the film does not for skin70 (2 um 0.67 against 0.53). Film: E_new/E0 0.25-0.64; skin70 last-frame E/P - 1 +16.53% -> +12.92% (rho) / +14.24% (ramp), skinmu +7.29% -> +6.50 / +6.59%, none-C1 +5.04% -> +4.40 / +4.46%. V/E - 1 at the last frame falls slightly and agrees between controls (skin70 +1.06% -> +0.46 / +0.41%; skinmu +8.98% -> +7.56 / +7.80%). Omitted Compton exchange amounts to 0.21-0.25 F0 (reduced columns) and 1.3-3.7 F0 (C = 1), would cool the rho control's hot layers and warm the ramp's cold ones, and removes the divergence.

**Alternatives.** Adopt one control's spectrum (rejected: skin70 E_new/E0 differs by 41% between controls at the last frame); cap the temperature or rescale the flux (rejected: hides the failure); density-consistent iteration first (deferred: Compton exchange changes the temperature it would use).

**Revisit when** a solution with Compton exchange exists.

Reference: [SCIENCE-01-14.md](SCIENCE-01-14.md); `renders/refinements/SCIENCE-01/14/independent-review.zip`.

## 2026-12-21 · SCIENCE-01/13 escaping spectrum: E/P robust in sign, absolute brightness and colour conditional; next an energy-conserving temperature (accepted by review as a fixed-temperature transfer experiment; clarifications in /14)

**/12 review (received with the /13 brief).** Accepted /12 as a conditional sensitivity study; reviewer checks (225 entries, 25 manifest hashes, the radii, 228 film reductions, 17 direct and 3 signed residual comparisons at each RGB16 checkpoint, an independent collocation recovering 160 heights within 5e-6 H) recorded apart from local tests. Clarifications in [SCIENCE-01-12-clarifications.md](SCIENCE-01-12-clarifications.md), with the skinmu-C0.1 refinement (converged to about 0.02 points at the last frame, 0.004 on the film).

**Recommended.** E stays the film reference for geometry and relative light with a stated spectral uncertainty (E/P interior +-3.5 points, film mean +-0.3); the prescribed blackbody stays a labelled artistic source, neither confirmed nor replaced; no colour factor. Next I9 decision (not started): whether to solve an energy-conserving (radiative-equilibrium) LTE temperature before any spectral source enters the film.

**Evidence.** The solved spectra (free-free + electron scattering, Feautrier, fixed /12 temperature) fail energy closure in every case (free-free C = 1 +36-40% from hot deep layers; reduced columns 0.47-1.06 x F0, grey 0.12-0.99); they are not diluted blackbodies (free-free fits 8-21% rms) and darken less toward the limb (b ~ 1.5-1.75 at 550 nm against 2.06). Optical free-free light thermalises near tau_es 1-3, the bolometric light at tau_es 12-90; the /12 one-zone tau* tracked only the uniform profile. In the film the solved spectra lower E/P - 1 in every case: film mean by 0.08-0.32 points, strict interior by 0.5-2.2, last frame by 0.8-3.5 (skin70-C0.1 +16.53% -> +13.06%); raw, flux-normalised and cool-masked variants agree within 0.35 points; the cause is the non-Planck spectral shape sampled at E's larger Doppler factors. Absolute brightness (E_new/E0 0.31-1.03) and colour are conditional on the failed energy budget. On identical selected rays V and E change alike (V_new/V0 = E_new/E0 within 0.01-0.02); no-hit V light dims to 0.34-0.43. RTX display: the spectral change covers 2.9-9.5% of the sphere over 10 codes, 10-30x the change between support laws; coverage unchanged; controls equal /12 to 0 codes. A first pass clamped g at 4 (the film reaches 8.63) and was superseded (kept as *-g4).

**Alternatives.** Adopt the solved spectra as the film source (rejected: energy closure fails by 6-88%); adopt a diluted-blackbody or imported colour factor (rejected: free-free fits miss by 8-21% rms, grey fits are unphysical); keep the prescribed source without qualification (rejected: E/P inside the horizon moves by up to 3.5 points with the source).

**Revisit when** an energy-conserving temperature structure is available at the emitting radii.

Reference: [SCIENCE-01-13.md](SCIENCE-01-13.md); `renders/refinements/SCIENCE-01/13/independent-review.zip`.

## 2026-12-21 · SCIENCE-01/12 column and support: E a conditional film reference; selective V for shelf-like atmospheres; stop force-law sweeps (accepted by review as a conditional sensitivity study; clarifications in /13)

**/11 review (received with the /12 brief).** Accepted /10 clarifications and /11 as a conditional study; reviewer checks (248 entries, 26 manifest hashes, 27,000 radii, survey reductions, both RGB16 checkpoints, a higher-order collocation recovering 42 heights within 3e-6 H) recorded apart from local tests. Clarifications in [SCIENCE-01-11-clarifications.md](SCIENCE-01-11-clarifications.md), including the corrected sensitivity inference (local derivatives 11.19 and 2.04, not exponential).

**Recommended.** E stays a conditional film reference (support acting in optical depth, a stated photosphere height, any column 0.04-1 x: V/E <= 0.26% film, <= 1.11% last); selective V for shelf-like atmospheres (skin, column-fraction, extended tails); support level and distribution unconstrained, so keep the conditional range; stop force-law sweeps. Next I9 question (not started): validity of the prescribed thermal source where E forms (scattering-dominated, non-LTE, colour correction).

**Evidence.** The /11 row blending lost or double-counted column (g(0) down to 0.921 at the inner edge, 0.967 in the radial transition); a column-preserving anchored blending (atm12 vblend=2) fixes it, and the error was optically hidden (photosphere heights within 0.007 H, film <= 1e-5 points, stills <= 0.1 code). At fixed support in absolute optical depth, reducing the one-sided column to 0.1 or 0.04 changes the photosphere by -0.02 to -0.20 H and the last-frame E/P by -0.09 to -0.59 points and V/E by +0.09 to +0.30 points. Attaching the same skin support to the column fraction instead drops the photosphere to 1.5 H at C = 0.1, E/P by 9.3 points and raises V/E to +8.98% at the last frame (+2.17% film). Jiang et al. 2019 (free full text) publishes no inner profiles; its Rosseland polar-path depths and ~6 deg photosphere are not comparable observables. RTX last frame, V vs E over 10 codes: 0.15-0.19% (uniform), 0.28-0.29% (skin), 1.49% (column-fraction).

**Alternatives.** Calibrate the column or force on published radiation-MHD runs (not possible: no inner profiles; different mass, opacity, path and column; context only); keep sweeping force laws (rejected: the result is controlled by unmeasured properties a sweep cannot constrain); adopt a reduced column (not justified: thermalisation unverified, and the column barely matters at fixed optical-depth support).

**Revisit when** a vertically resolved radiation-MHD structure at scenario-B parameters is available, or when the source/thermalisation study changes E/P.

Reference: [SCIENCE-01-12.md](SCIENCE-01-12.md); `renders/refinements/SCIENCE-01/12/independent-review.zip`.

## 2026-12-21 · SCIENCE-01/11 added vertical support: E stays the film reference with a stated support height; selective V when support is concentrated near the photosphere (accepted by review as a conditional study; clarifications in /12)

**/10 review (received with the /11 brief).** Accepted conditional on the grey static model with its prescribed visible source; reviewer checks (193 CRCs, report copies, brief, 23 code hashes, 27,000 radii, survey averages, both RGB16 checkpoints, an independent collocation recovering 21 depth-one heights to 8e-9 H) recorded apart from local tests. Clarifications in [SCIENCE-01-10-clarifications.md](SCIENCE-01-10-clarifications.md).

**Recommended.** Keep E as the film reference with its height from a stated support assumption; selective V for interior frames when support is concentrated near the photosphere or the tail is extended (the same E height hides V − E changes of +0.28 to +6.88 points of P at the last frame); the support level is not constrained, so carry E/P as a height-parameterised sensitivity. P frozen; no production switch. Next I9 question (not started): the photosphere height and gradient at 8–40 r_g in a magnetically supported scenario-B disk with its column, calibrated against radiation MHD.

**Evidence.** The old Gaussian's photosphere height (3.53–3.72 H) needs an extra upward force of 72–73% of gravity at τ_es = 1, equivalent to uniform support f ≈ 0.71 of gravity (70% of the weight) or to f_skin ≈ 0.72 above τ ≈ 10 (0.9–1.7% of the weight, interior a 0.6 H slab). E/P follows the photosphere height (last frame +5.04% at f = 0, +17.61% at f = 0.7, +29.69% at f = 0.8; film +1.49 / +4.93 / +7.55%); V/E follows the structure above it: at identical E the last-frame V/E − 1 is +0.34% (uniform), +1.01% (skin), +5.95% (Gaussian tail). Uniform support to f = 0.8 keeps V/E − 1 ≤ 0.17% over the film. The radiation-dominated vertical equations are exponentially ill-conditioned (relaxation replaces shooting); the /10 row interpolation misplaced the thin E surface (fixed by aligned blending, ≤ 0.009 points at zero force). RTX display at the last frame, V vs E over 10 codes: 0.15% (uniform), 0.35% (skin), 1.60% (Gaussian tail); E at f = 0.7 vs f = 0, 1.8%.

**Alternatives.** Choose one support fraction for the film (rejected: no evidence selects it; the photosphere height depends exponentially on the force distribution); use V everywhere (not needed under declining-density support: ≤ 0.17% over the film); keep the old Gaussian (rejected as a structure: its tail is the largest V − E case at a given height); calibrate on published radiation-MHD runs (not possible: different mass, column, radius and pressure regime).

**Revisit when** the photosphere height or the upper-layer vertical force at 8-40 r_g is constrained for scenario B, when the column changes, or when a radiation-MHD vertical structure at comparable parameters is available.

Reference: [SCIENCE-01-11.md](SCIENCE-01-11.md); `renders/refinements/SCIENCE-01/11/independent-review.zip`.

## 2026-12-20 · SCIENCE-01/10 vertical support: E stays for film comparisons with a supported height; the profile range needs revising (accepted by review, conditional on the grey static model; clarifications in /11)

**/09 review (received with the /10 brief).** Accepted: the /08 corrections, and smooth column changes near either boundary have a small interior effect compared with changing the vertical profile; E for film comparisons, V selectively for the interior, Hy diagnostic. Corrections recorded in [SCIENCE-01-09-corrections.md](SCIENCE-01-09-corrections.md): 768^2 rays per state; maxima over all states (+0.06016 Gaussian R = 1, +0.10081 p = 1.5 R = 1.25, +0.03532 p = 3 last; the 0.03 ceiling fails; interaction up to 1.43e-5); display coverage limited to five Gaussian checkpoints; interventions kept apart; the opening trend sampled, not a proven divergence; gas inside the ISCO untested; 8-40 r_g radial shares.

**Recommended.** Keep E for film comparisons, with its height from a supported structure (V and E agree to 0.03% over the film once supported); keep full V as the selective interior reference only for atmospheres extended beyond gas and radiation support, reported as a bracket from the solved structure to the Gaussian or p = 1.5 family; revise the tested profile range (parameterise by support or photosphere height, not tail shape at fixed RMS H). Next I9 question (not started): the non-thermal (magnetic or turbulent) vertical support of the 8-40 r_g annuli, which places the photosphere between 1.1 H and about 3.5 H. No default, preset, shader or master changed; I8 closed, I9 open.

**Evidence.** Under the brief's closure (constant heating per mass, grey Eddington, gas plus radiation) the Gaussian half column of RMS height H lacks 37.03-37.27% of its weight in support at 8-40 r_g (analytic and numerical agree; the disk is radiation dominated and the one-zone H assumes a mean height H). The grey hydrostatic solution with the one-zone column is a near-uniform slab up to about Gamma H with a gas skin of width 0.02-0.03 H: tau_es = 1 at 1.06-1.15 H against 3.53-3.69 H for the Gaussian, RMS height 0.58 H; all 199 rows supported, none inverted; a second method, the isothermal analytic limit and mesh and top-boundary refinement agree to 1e-7. Quadratic heating gives a similar photosphere but an 80-87% inverted (unstable) column; relativistic vertical gravity compresses it to 0.76-1.05 H. In the film transfer (all else as /09) V and E nearly coincide: V/E - 1 +0.027% over the film, +0.093% in the strict interior, +0.109% at the last frame (Gaussian +1.005 / +4.250 / +6.240%), no-hit share of V 0.010%; but E itself falls: E/P - 1 +1.489% over the film, +4.579% interior, +5.040% last (Gaussian +5.179 / +16.454 / +18.625%), outside the /08 family (p = 3 +4.188% film). An RMS-matched Gaussian takes 61% of the last-frame V - E residual and 63% of the E change; the shape takes the rest. Numerical spread <= 0.04 points (E, V changes), +-0.005 points ((V - E)/P); 41 states within 0.004 points. RTX display (sphere over 10 codes): E solved vs E 1.9-3.3% inside the horizon and 2.8% at 14 r_g, V solved vs V 3.2-6.0%, V vs E under the solved structure <= 0.006% (Gaussian 1.24-1.66%). MIXED outer fallback (old Gaussian beyond 150 r_g) restores up to 1.27% of P of V - E at the last frame, depending on the transition width.

**Alternatives.** Keep the Gaussian geometry for E (rejected: not an equilibrium under the closure; overstates E/P by 3.7 film points and 13.6 points at the last frame); a mixed solved/Gaussian disk (rejected as a model: depends on the transition width; kept as a labelled sensitivity); tune magnetic support to an image (not done: unconstrained).

**Revisit when** the non-thermal vertical support is constrained, when the heating profile or the column changes, or when a non-grey or radiation-MHD structure is available.

Reference: [SCIENCE-01-10.md](SCIENCE-01-10.md); `renders/refinements/SCIENCE-01/10/independent-review.zip`.

## 2026-12-20 · SCIENCE-01/09 disk boundaries: no boundary changes the interior view; reference decision unchanged (accepted by independent review; corrections recorded in /10)

**/08 review (received with the /09 brief).** Accepted for the tested family and the reference decision: E for the film, V as the selective interior reference across profile tails, Hy a diagnostic only. Boundary attribution left open. Corrections reproduced and recorded in [SCIENCE-01-08-corrections.md](SCIENCE-01-08-corrections.md): overlapping inner/outer labels (not an edge measurement), label moves, bit identity stated precisely, weighted no-hit statements, film range from +0.5103%, hybrid recovery 10.99% integrated vs 20.74% frame-mean ratio, 2,024 strict interior frames (Gaussian +4.2499%, share 15.3254%).

**Recommended.** Decision unchanged: the depth-one surface for the film; full distributed transfer as the selective interior reference bracketed over the vertical tail; the hybrid a diagnostic only. Next I9 question (not started): the vertical structure of the upper atmosphere at 8–40 r_g; the outer-rim treatment second, only if the opening frames carry a scientific claim; plunging-region gas untested. No default, preset, shader or master changed; I8 closed, I9 open.

**Evidence.** No disk boundary measurably changes the interior view. C2 tapers of the column at the inner edge (0.05, 0.25, 1 r_g) and the outer rim (1, 5, 20 r_g), alone and together, with H and T held and E recomputed (no face where τ0 ≤ 1), change D = V − E at the interior states by at most 0.03% of P (last-frame baseline 7.40%; profile spread ±4–5 points), additively (interaction ≤ 1e-5 points), for p = 2, 1.5 and 3; the strict-interior film V/E − 1 by ≤ 0.04 points; on the RTX display the signed V − E residual by ≤ 0.042% of the sphere over 10 codes at the last frame (V vs E 1.66%). Numerical spread of those changes 0.01–0.02 points. The no-hit light is emitted at 8–40 r_g (median 15–17 r_g at the last frame, 0.003% below 7 r_g); the /08 'inner edge 54%' was a geometric label. The inner column is self-tapered: 6–7 r_g supplies 3.6% of the last-frame residual. The outer rim matters only at the opening: a taper replaces the black-wall convention by a lit lateral face, V/E − 1 at 300 r_g +0.35% (20 r_g taper) to +35.6% (0.05 r_g), with no convergent zero-width limit; film frame mean +0.03 to +0.27 points, integrated ≤ 0.007, strict interior ≤ 0.006; display ≤ 0.16% of the sphere over 10 codes at the opening. A sharp inner displacement exposes a hot lateral face (D ×76 of P) unless the black-wall rule is mirrored at the inner edge (then +0.37% of P).

**Alternatives.** Attribute the excess to the inner edge (rejected: a geometric label; tapers and source-off bands change it by ≤ 3.6%); adopt a tapered outer rim (not adopted: changes only the opening, through an unconstrained lateral source; zero-width limit divergent); a sharp displaced edge as the control (rejected without a wall rule: exposes a hot lateral face).

**Revisit when** the opening frames carry a scientific claim (outer rim), when gas inside the ISCO is modelled, or when a constrained vertical structure replaces the profile family.

Reference: [SCIENCE-01-09.md](SCIENCE-01-09.md); `renders/refinements/SCIENCE-01/09/independent-review.zip`.

## 2026-12-20 · SCIENCE-01/08 upper atmosphere: one surface for the film; full distributed transfer as a selective, bracketed interior reference (accepted by independent review; corrections recorded in /09)

**/07 review (received with the /08 brief).** Accepted: the 120-ray sign discrepancy was angular sampling; the source-slope comparison holds within the tested family (main film V/E − 1 +1.00468% at b = 2.06, +0.99083% at 1.5). Interpretation corrected in the new records: V/E − 1 and 1 − E/V kept apart; the no-hit shares not yet a proof of grazing; "never forward" replaced by forward-window shares; the stress-case jitter reported separately.

**Recommended.** Keep the vertical-depth-one surface as the reference for the film (film gain of V over E +0.5% to +1.8% across the tested profiles; interior frames hold 14–16% of the film's excess light). For the final interior (R ≲ 2) use full distributed transfer as a selective reference where interior brightness matters, reported as a bracket over the vertical tail (1 − E/V 2.9–9.6% at the last frame), or disclose it. Do not use the hybrid (E on E rays, V elsewhere) as a reference: it recovers 66% of the gap at the end but 2% at 5 r_g, drops the above-surface light of hit rays and seams at the hit boundary. Production plane, C200 crop and working combination `65a8995d90f64873` unchanged; I8 closed, I9 open.

**Evidence.** At b = 2.06 the interior excess of distributed emission over the depth-one surface is genuine grazing emission from the upper atmosphere: no missed roots, deep columns or missing depth-one solutions; no-hit rays stay ≥ 3.5 H high at τ_v < 0.5 but are optically thick along the line of sight (89% of their light beyond τ = 1). At the last frame no-hit rays carry 66.6% of the net (3.91% of V), almost all on rays crossing the support's edge cylinders inside the window: the inner ISCO edge 54%, the outer rim 12%. V/E − 1 film / interior frames / last frame: Gaussian +1.005 / +4.25 / +6.24%; p = 3 +0.557 / +2.26 / +3.12%; p = 1.5 +1.592 / +7.01 / +9.96%; matched depth one p = 3 / 1.5 +0.705 / +1.303% film, +4.28 / +8.22% last; proper height and rotation aloft ≤ 0.003 points; ±5% shear −0.11 / +0.09 film, −0.38 / +0.32 last; combinations +0.51 to +1.77% film, +2.97 to +10.55% last (interaction ≤ 0.3 points). Interior frames (7.5% of the film) hold 14–16% of the film's integrated excess; 1 − E/V at the last frame 2.9–9.6%. Numerical spread ≤ 0.04 points. RTX display (5 r_g, horizon, 1.25 r_g, last), V vs E over 10 codes: Gaussian 1.15 / 1.24 / 1.11 / 1.66%, p = 1.5 up to 2.66%, p = 3 down to 0.11%; change of the signed V − E residual (p = 1.5) up to 2.63%. The hybrid (E on E rays, V elsewhere) recovers 66% of the last-frame gap but 2% at 5 r_g and seams at the hit boundary (0.9% of boundary pairs over 10 codes beyond both models).

**Alternatives.** One surface everywhere (rejected for the interior: the excess is real and 3–10%); the hybrid as the interior reference (rejected: seams, incomplete); a self-consistent atmosphere now (deferred: not needed for the film; for the interior the inner-edge convention matters first).

**Revisit when** interior frames carry scientific claims, when gas inside the ISCO (plunging region) is modelled, or when a self-consistent vertical structure replaces the diagnostic profile family.

Reference: [SCIENCE-01-08.md](SCIENCE-01-08.md); `renders/refinements/SCIENCE-01/08/independent-review.zip`.

## 2026-12-19 · SCIENCE-01/07 source dependence: keep the surface for the film; distributed transfer selectively for the final interior (pending review)

**/06 review (received with the /07 brief).** The stationary matched comparison is accepted for the prescribed source; vertical electron depth one stays the candidate reference surface; distributed emission is a sensitivity case, not an upper bound. Corrections asked and made in [SCIENCE-01-06-corrections.md](SCIENCE-01-06-corrections.md) (free-free coupling, surface fallback, I6 luminance categories, the 0.05-point claim, estimators).

**Recommended.** Keep the depth-one surface as the reference for the film average: the distributed gain over it (+1.00%) barely depends on the source (−0.014 points at slope 1.5, −0.064 at 0, numerical spread ≤ 0.002) and is no larger than the angular-law uncertainty of either surface (+1.2% film, Milne vs linear). For the final interior (horizon on) use distributed transfer selectively or disclose the shortfall: the surface misses 2.9–6.8% of the light there at every slope, mostly on grazing rays through the upper atmosphere. A self-consistent scattering solution is not needed for the slope question; the next consequential I9 issue is the upper atmosphere's vertical structure and kinematics. Plane in production, C200 crop and working combination `65a8995d90f64873` unchanged; I8 closed, I9 open.

**Evidence.** Over the film (frame means, 21 states, N 768, ds 0.0125) distributed emission adds +1.005% / +0.991% / +0.941% visible light over the depth-one surface at limb slopes 2.06 / 1.5 / 0; paired shifts −0.014 and −0.064 points, numerical spread ≤ 0.002 points. Per state V/E − 1 at 2.06 → 1.5 → 0: 5 r_g +1.51 / +1.45 / +1.19%, horizon +3.23 / +3.17 / +2.91%, last +6.24 / +6.35 / +6.77% (±0.03). Inside the horizon 61% of |V − E| (last frame) is on grazing rays through the upper atmosphere that never reach τ_v = 1. RTX display, V vs E over 10 codes at 2.06 / 1.5: 1.15 / 1.27% (5 r_g), 1.24 / 1.29% (horizon), 1.66 / 1.72% (last); the paired residual change exceeds 10 codes only on 0.038% of the sphere at the last frame (max 12.3 codes), none forward. The 120-ray discrepancy was angular sampling (effective sample count 2.2 at the last frame). Two-basis reconstruction exact (1.6e-15 vs direct; reference ≤ 2e-4 at slopes 0, 0.8, 1.5, 2.06). Milne (Thomson, computed): the 2.06 law within −1.6…+3.4%; it moves plane and surface light by +0.4…+2.6% and E/P by −0.02 points over the film.

**Alternatives.** Replace the surface with distributed emission everywhere (rejected: the film gain is ~1% and within the angular-law uncertainty); require a stronger atmosphere reference now (deferred: not needed for the source question, possibly for the interior); keep the surface everywhere without disclosure (rejected for the interior).

**Revisit when** interior frames carry scientific claims, or a self-consistent atmosphere (source function, thermalisation, vertical structure, kinematics) enters the reference.

Reference: [SCIENCE-01-07.md](SCIENCE-01-07.md); `renders/refinements/SCIENCE-01/07/independent-review.zip`.

## 2026-12-19 · SCIENCE-01/06 distributed emission: keep the scattering surface as the candidate; distributed emission a checked upper bound (pending review)

**Recommended.** Do not replace the vertical-electron-depth-one surface in the reference with distributed emission on this evidence. The extra change is small except near the end, lies outside the forward view at the last frame, and is the same size as the uncertainty of the prescribed source. Keep the plane in production, the C200 crop and the working combination `65a8995d90f64873`; I8 closed, I9 open.

**Distributed emission vs the surface.** Over the film, distributed emission adds +1.00% visible light to the surface's +5.18% (+6.29% against the plane; 21 and 41 states, finer step and resolution within 0.05 points); per state +0.4% at 14 r_g rising to +6.2% at the last frame. RTX display, sphere over 10 codes, distributed vs surface: 0.04% / 0.13% / 1.15% / 1.24% / 1.66% at 14 r_g / 8 r_g / 5 r_g / horizon / last (against the plane 11.20 / 11.64 / 9.23 / 4.90 / 4.76%; surface vs plane 9.55 / 10.44 / 8.37 / 4.19 / 3.33%, reproducing the /05 replay within 0.07 points). At the last frame none of the over-10 change is in the forward view (down 46%, left 30%, right 21%). The limb slope of the prescribed source moves the gain by up to 1.5 points, comparable to the whole gap.

**Validated.** The provisional C++ tracer reproduces on Windows (MSVC) to 4e-9; an independent NumPy reference agrees per ray to ~1e-5 (99th percentile 0.26% at the map step on 800 unbiased rays); the prepared maps rebuild bit-identically except ≤ 9 surface-edge pixels per state; the RTX output unpacks losslessly and its metrics recompute exactly. No material defect; nothing rerun for a fix.

**Also.** The /05 review patch is applied as its own commit (`a355c2d`) after an independent RK4 check; the /05 measurements are kept as they were.

**Alternatives.** Replace the surface with distributed emission now (rejected: within the source-model uncertainty, and the source is prescribed, not solved); keep only the plane (unchanged for production; the surface remains the physical candidate).

**Revisit when** a self-consistent scattering and thermalisation solution (source function, colour correction, limb law from the solution) is in the reference, or when the end-state side views matter for a delivered framing.

Reference: [SCIENCE-01-06.md](SCIENCE-01-06.md); `renders/refinements/SCIENCE-01/06/independent-review.zip`.

## 2026-12-19 · SCIENCE-01/05 RTX replay reviewed: scattering depth the candidate for physical study, 4H the comparison

**Reviewer's decision.** Accept the replay as a four-state display check of the sensitivity to disk height. Keep the cropped C200 plane, the working combination `65a8995d90f64873`, I8 closed and I9 open. No production or repository change, no rollback. The variable electron-scattering depth is the candidate for physical study; 4H stays a convenient comparison. The image match cannot locate where radiation decouples from the real atmosphere; thermalisation depth is a different quantity.

**Findings.**
- **Integrity.** The returned ZIP matches the issued manifest, map hashes, sources and runner. Replayed plane within 32/257 code. Forward plane previews identical to /05's.
- **Direct comparisons (sphere over 10 codes).** Scattering vs 4H: 0.0052% at 14 r_g, 0.0054% at 5, 0.21% at the horizon, 0.39% at the last frame. Scattering vs thermal: 0.07%, 3.94%, 2.45%, 1.45%. Thresholded scores are cutoff-sensitive: scattering vs 4H differs by more than 1 code on 8.48% at 5 r_g.
- **Where.** At the last frame only 0.72% of the absolute disk-light change lies in the 100° forward view (left 36.8%, right 28.6%, below 20.0%, above 14.5%).
- **Sampling (CPU, 2K against 4 rays per pixel).** Scattering gain: 3.867 → 3.867% at 14 r_g; 18.633 → 18.660% at the last frame. Local edge sensitivity 0.2–7.9%, largest at the end.
- **Negative channels.** 34,479 negative RGB components at 5 r_g (0.55%); their display impact is not established.

**Recommended next diagnostic (not a brief).** Matched sub-pixel coverage on plane and raised surfaces, side views at the last frame, and luminance before glare with nonpositive luminance separated from out-of-gamut channels.

Reference: `renders/refinements/SCIENCE-01/05/review-of-05/rtx-review/` (local).

## 2026-12-19 · SCIENCE-01/05 review: height matters; plane kept; scattering-depth surface the next candidate

**Reviewer's decision.** Accept /05 as evidence that the height of the radiating layer matters. Keep the C200 thin plane with the crop as the working control, and the fused/shared configuration `65a8995d90f64873` unchanged. I8 closed, I9 open. No effect on production, presets or masters. The film estimates do not determine the emitting surface. A fixed 4H stays a comparison. The variable scattering-depth (τ_es = 1) surface is the better candidate for the next display check, to be compared with the thermalisation proxy and 4H on one sharp-edge convention.

**Findings of the review** (on the /05 source, snapshot `de887af0…`, HEAD `0f94712`):
- **Display reweighting.** Using only the 16 distinct 2K anchors (dropping the 1K sampling-bridge entries) gives 4H 4.58920% over 10 codes (was 4.58888%); 1H 0.397%, 7H 8.245%; uniform scale 0.348%, geometric remainder 3.818%.
- **Solver defects, reproduced:**
  - (1) face/rim classification mixed the start-of-step radius with the refined angle: 353 changes at the last 4H survey; light +21.515% → +21.572%;
  - (2) a plane crossing on a step ending at u ≤ 0 is missed (one ray near 189.71 r_g);
  - (3) the PG delay on fast outward steps is off by up to 0.25 M at the sample angles; the proposed analytic split brings it to 1.6 × 10⁻⁵ M;
  - (4) the film tool should exclude auxiliary resolutions and reject duplicate radii.
- **Independent C++ survey of visible disk Y, film mean:** 1H +1.38%, thermalisation proxy +2.56%, scattering depth 1 **+5.18%**, 4H +5.78%, 7H +10.69% (last frame: +4.73 / +8.72 / +18.66 / +21.56 / +45.52%). Variants: total depth 2/3 +5.34%; Gaussian-normalised free-free +2.43%; polarized Milne angular law moves the scattering-surface result by only −0.02 points.
- **Correction to /05's wording:** the scattering photosphere is not 3.5–4.1 H at every knot; the innermost knots have τ_es,0 < 1 (zero height is a convention there).

**Pending (owner's choice).** A proposed patch (`science05-review-crlf.patch`: the four solver/film fixes and a test file), not applied.

**RTX replay run 2026-12-19 (RTX 3050, GL_RENDERER checked; driver 576.28):** replayed plane within 0.125 codes of the stored frames. Sphere over 10 codes against the plane, sharp edges: 14 r_g 4H 10.87% / scattering depth 9.55% / thermalisation 1.31%; 5 r_g 8.98 / 8.38 / 4.77%; horizon 4.37 / 4.19 / 3.00%; last 3.61 / 3.26 / 2.05%. Scattering depth against 4H: 0.01-0.39%. `replay-20261219-083756.zip` (18 files) kept in `renders/refinements/SCIENCE-01/05/review-of-05/replay/`, for the reviewer.

Reference: `renders/refinements/SCIENCE-01/05/review-of-05/` (local).

## 2026-12-18 · SCIENCE-01/05 raised emitting surface: the plane kept, disclosed; the surface height is the dominant uncertainty (reviewed 2026-12-19)

**Question.** Does a raised emitting surface change the visible film enough to model?

**Evidence** (float64 reference against the thin plane; steady GPU frames through the film's own display; C200):
- **Size on screen.** A surface at 4H (this disk's own scattering photosphere, 3.5–4.1 H) changes 4.6% of the sphere by more than 10 codes over the film, against 2.0% for the whole outer disk. That reaches 11–12% at 8–14 r_g.
- **Brightness.** It brightens the visible disk by +5.8% over the film and by +16.6% / +21.5% at the horizon and the last frame.
- **Mostly geometry.** A uniform brightness scale explains 0.35% of the sphere over 10 codes; 3.8% is geometric (silhouette, displaced images).
- **Scales with the height:** 0.4% / 4.6% / 8.2% for 1 / 4 / 7 H.

**Decision (provisional, pending review).**
- **Keep the plane, disclosed:** about −6% of the disk's visible light over the film and −15 to −18% from the horizon on for a 4H photosphere; the silhouette about 0.5° low near the hole.
- **No production surface yet.** The thermalisation (1.6–3.0 H) and scattering (3.5–4.1 H) surfaces of the same model bracket a range whose image effect spans 0.4–4.6%. That uncertainty dominates every numerical error (≤ 0.4 points) and every other model choice (rotation < 0.03 points, annular flux 0.2 points).

**Alternatives considered.**
- **An opt-in slab in the shader now:** rejected until the surface height and emission law are known.
- **Holding the plane without disclosure:** rejected, because the error is on screen.

**Also in /05.**
- **/04 corrections:** height cover without bisection; both film estimators; direct O563 → S563 0.18%; native statistics from 16 bits and the ×3.75 mapping; interior explanation (Killing energy).
- **Resume checkpoint** `c7dea5d`: renderer validation on both paths, malformed records as misses, no empty outputs, exception-safe encoders.

**Next:** model the emergent surface of a scattering-dominated atmosphere in the reference (apparent surface, angular law, colour correction), then decide on an opt-in production surface.

Reference: `docs/SCIENCE-01-05.md`, branch `science-01-iteration-05`.

## 2026-12-18 · SCIENCE-01/04 review: C200 kept, surface open; SCIENCE-01/05 received

**Reviewer's decision.** I8 closed, I9 open. Keep cropped C200 as the working composition and disclose the 200 r_g truncation and the extra sky at the opening. The extent comparison and the checkpoint 1 fixes are accepted in their tested scope. The emitting surface and the interior interpretation stay open. No preset, default or production change.

**Findings of the review** (checked here against the /04 sources where noted):
- **Height is not settled by cover.** Rays integrated to the horizon and the last stored frame (which /04 held at its 3 r_g value for 3,976 frames) give, for C200 at 4H, +92% in the unshifted proxy at the last frame but +16.5% with frequency shifts and a limb law; film means 4H +9.7% (proxy) and +5.5% (shifted, limb). Neither is a display-code area.
- **`science04_height.cover` has no bisection** (confirmed: its docstring and the report say it does; the code takes the first inside sample). Cover differences between the two grids reach 5.7e-4, not 1.2e-4.
- **Extent light.** The extra O563 disk light offsets 49.8% of the sky light lost at the opening; "hidden sky" alone misses it. Time means of percentages and ratios of integrals differ (−9.92% vs −2.80% sky).
- **Native crops.** The selector scales by 4, not 3.75 (confirmed in `science04_native.py`); the archived previews are high bytes only.
- **Interior wording.** E is the conserved Killing energy, not local photon energy; nonpositive-E rays cannot reach our exterior sources, and some positive-E rays (between 122.5° and 127.8° at R = 0.75) cannot either. The dark region stays; the general claim in /04 was too strong.
- **Resume edge cases:** renderer config and `require_renderer` not checked on both paths; malformed sidecars raise; empty outputs can be accepted; encoder construction not exception safe.

**Next:** SCIENCE-01/05, a visible-band comparison of the thin disk against raised photospheres through the last stored frame, with the /04 corrections and resume fixes kept separate.

## 2026-12-18 · SCIENCE-01/04 finite emitting surface: extent and height (reviewed)

**Checkpoint 1.** The review's three defects fixed in `cosmic_engine/offline.py`: output identity for resume (PNG and stream), transactional refinement setup, preflight limited to the tested I8-DEV settings. The combined control was frozen from the untouched /03 engine and verifies exact.

**Controls.** Every extent comparison is uncropped C200 against O563 (`disk_extent=563`, `disk_outer_smooth="400,486"`, `disk_outer_ramp=100`, `disk_domain_crop=""`), delay off on both sides, the same single-pass lens; C400 and S563 separate coverage from outer material; the crop and the emission-time bridge are measured on their own.

**Findings.** The truncation hides sky early in the fall (2.0% of the sphere over 10 codes, film-weighted; none hidden disk). The crop is pixel-equivalent. Finite height moves the visible surface near the hole far more than it changes cover.

**Recommendation.** Retain C200 with the crop and disclose the truncation; the opening's outer disk is a creative choice. Next science step: a photometric slab surface in the float64 reference (normals, limb law, shifts, emission time) at one or two heights, before any production surface.

**Do not repeat:** compare a delayed C200 with a global-time O563; quote "disk light > 0" pixel counts as sky lost; integrate interior rays of negative photon energy as visible.

## 2026-12-18 · SCIENCE-01/03 review: technical pass; SCIENCE-01/04 received

**Reviewer's decision.** Pass for fresh renders of the tested C200 configuration. The opt-in working combination is I8-DEV with `disk_delay = "later"`, `boundary_schedule = "fused"` and `boundary_buffers = "shared"` (8K digest `65a8995d90f64873`). Compact separate `a9f550a50c76558c`, `pivot` `c8be4a441dda27e5` and I8-DEV `4a4cbab99b62a68f` stay as controls. No preset or production decision. Use a new output directory per study identity until resume is fixed.

**Defects found by the review, reproduced here on the submitted ZIP:**
- **Resume reuses wrong images.** `render_segment` skips a frame whose sidecar has the same digest even after the shot changes (yaw 0° → 15°) or when the PNG is empty; the stream path accepts an empty MP4. Older than /03; not the cause of /03's agreement, whose loops draw afresh.
- **Setup is not transactional.** A failure after `sample_fbo` exists leaves `_refine_setup` believing it is done.
- **Preflight is wider than reported.** An unknown journey, 2/32 sampling and the uncropped O563 settings pass `boundary_reuse_problems`.
- **Wording:** the boundary radius error is relative (5.73e-8); ten timed 8K frames, not every timed frame, were hashed; the texture ledger is a frame-zero figure (the active map adds about 10.67 MiB of mips).

**Correction to SCIENCE-01/03:** O563 does not need a two-pass lens. Its /02 refusal names `disk_outer_smooth`, which conflicts with a nonzero D3 crop.

**Next:** SCIENCE-01/04, the finite emitting surface: radial extent (C200 against O563) and height, with these fixes in a separate first checkpoint.

## 2026-12-18 · `later` accepted as I9 benchmark; SCIENCE-01/03 each field made once (technical pass)

**Reviewer's decision.** The compact `disk_delay = "later"` is the opt-in I9 scientific benchmark and the preferred emission-time choice for a future I9 preset; `pivot` stays as the fallback. No new preset. The full-size second map is dropped.

**Implemented, opt-in, in no preset:** `boundary_schedule = "fused"` draws each shutter time's boundary samples while its fields are still in place, instead of making all fields again afterwards. `boundary_buffers = "shared"` sends both kinds of sample into one accumulation through the depth mask.

**Result.** Bit-identical to the original path in every comparison (2K and 8K; 4, 8 and 16 samples). Rendering 161.2 → 133.5 h, below `pivot` as it is (149.2 h); card peak 3,903 → 3,099 MiB.

**Why both:** the schedule gives all the time, the buffer all the memory, and they do not interact.

**Refused rather than generalised:** anything but the I8 journey with `later`. Extending it to `pivot` would need its own proof.

**Recommended, for the review to decide:** `combined` for all `later` work.

Reference: `docs/SCIENCE-01-03.md`, branch `science-01-iteration-03`.

## 2026-12-17 · SCIENCE-01/01 accepted with corrections; SCIENCE-01/02 later images (I9, accepted)

**Reviewer's decision.** I8 closed; `pivot` accepted as the opt-in working benchmark; I9 open, its preset deferred. Analysis corrections were requested.

**Corrected.** One pivot definition (the renderer's), four-ray coverage, measured light shares, validated manifests. All reviewer figures reproduced. **Correction to SCIENCE-01/01:** second images hold 24.8% of the disk's light at the horizon and 39.0% at 0.75 r_g, not 22.3 and 35.7%.

**Implemented, opt-in, in no preset:** `disk_delay = "later"`: later images of the inner domain read a map at their own continuous lookback. Second-image error at 8K 0.80 → 0.16 (5 r_g), 0.63 → 0.11 (horizon), 0.40 → 0.14 (last frame). First images identical. +12.8 h on a 211 h film; 43 MiB, no higher peak.

**Rejected:** the full-size second map (171 MiB, no gain, most evictions); a curve fitted to the mean lookback (1 M too old near the end).

**Recommended, for the review to decide:** `later` as the I9 working benchmark. The difference is visible in native crops, not in a whole view; keeping `pivot` is defensible on time.

Reference: `docs/SCIENCE-01-02.md`, branch `science-01-iteration-02`.

## 2026-12-17 · I8 closed; SCIENCE-01/01 emission times (I9, accepted with analysis corrections)

**I8 closed.** JOURNEY-01/04's journey choices and `I8-DEV` were accepted for development, subject to verifying the study tools. The exported `grade()` was broken and stored layers were read without an identity check; both repaired, every old result reproduced exactly. **Correction to JOURNEY-01/04:** the contrast trough at 156 r_g is removed only as seen from 150 r_g; from 60 r_g it remains (0.821 against 0.820).

**Found (I9):** the single time slice shows a disk pattern nearly unrelated to the physically delayed one over most of the fall (lookback 340 M, 1.7 orbits at 10 r_g, at the opening).

**Implemented, opt-in, not selected:** `disk_delay = "pivot"`: each of the four material domains holds its own emission-time slice, the rest is a per-ray Keplerian rotation with exact derivatives. Light-weighted error 0.19–0.28 of the pattern's spread (global 1.2–1.4) for 2–6% more time and no memory.

**Rejected:** rotation alone (`phase`; false swirls from 30 r_g outward); two inner slices blended in lookback (worse inside 5 r_g).

**Recommended next:** a second inner slice for later images only (22–36% of the disk's light from the horizon to the end), judged on memory, time and error. **For the review:** whether pivot enters an opt-in I9 preset.

Reference: `docs/SCIENCE-01-01.md`, branch `science-01-iteration-01`.

## 2026-12-16 · JOURNEY-01/03 accepted for development findings; JOURNEY-01/04 confirms the I8 journey (awaiting review)

**Review.** JOURNEY-01/03 accepted for its development findings; I8 open because some studies did not use the film's clock (the JOURNEY-01/04 brief).

**Found:** the /03 presentation, join, outer-disk and starting-distance studies used an isolated fall with the fast material clock. An error in a study tool, not the renderer. Presentation and join repeated on schedule B; the conclusions hold.

**Adopted for the I8 configuration (opt-in preset `I8-DEV`):** D3 at 4096², cropped to the part the 200 r_g disk uses (`disk_domain_crop`), at no cost in time or texture size; D2 unchanged at 2048²; presentation B; schedule B from 300 r_g; stable orientation; end at 0.75 r_g.

**Rejected or not adopted:** the full 4096² D3 (about 6–16% slower in warm repeats, same picture within one code; kept as reference); D2 at 4096² (real memory cost, cannot be cropped; I10 option); ending at 1.25 r_g (a 90° view is still 7% lit; editorial fallback for the headset check); a viewing invitation in the film (marked on a review sheet only).

**Wording corrected:** dark-view times must name the view's shape. A 90° × 90° view is dark for the last 6.1 s; 100° × 100° never is; /03's 16 s and 28 s were circular cones.

Reference: `docs/JOURNEY-01-04.md`, branch `journey-01-iteration-04`.

## 2026-12-16 · JOURNEY-01/02 accepted; JOURNEY-01/03 whole-sphere presentation, pacing and ending (I8, awaiting review)

**Review.** JOURNEY-01/02 accepted; 200 r_g, the Keplerian clock and 300 r_g preferred; sky × 0.25 judged too dark for the rest of the sphere; a stable orientation with a shorter interior preferred (the JOURNEY-01/03 brief).

**Found:** the ending is dark only straight ahead (73% of the sphere is open sky at 0.75 r_g); near the end 80% of the disk's light is observed above 60,000 K, where the accepted bases are still within 1.4%; D2 and D3 still show rows of dots at 8K, from magnified 2048² textures, not from sub-texel filaments.

**Implemented (opt-in, default-neutral; no preset changed):** `journey` schedules, `sky_gain_scale`, `exposure_curve`, `disk_outer_smooth`, `disk_outer_ramp`.

**Working development candidate (not selected, not a preset):** C200 as before; sky × 0.5 with `exposure_path`; schedule B-7.5min; 300 r_g; stable orientation to 0.75 r_g.

**Rejected or not adopted:** opaque cover to 400–563 r_g (costs nothing, but a black surface around the viewer; its absence is a stated truncation); sky × 0.25 (up to three quarters of the rear stars lost between 60 and 14 r_g); a wider prefilter against the dots (no effect); turning the panorama toward the light (an unrequested world rotation, unnecessary at a 45° glance); 400 r_g as the start; a 9-minute film; boosting contrast in the transitions.

**For the review to decide:** D3 at 4096² (+38 MiB, +7% per frame near the hole; recommended); the shadow curve D waits for I11. **Deferred to I9:** retarded emission time.

Reference: `docs/JOURNEY-01-03.md`, branch `journey-01-iteration-03`.

## 2026-12-15 · JOURNEY-01/01 accepted; JOURNEY-01/02 material, spectra and journey composition (I8, awaiting review)

**Review.** JOURNEY-01/01 accepted; I8 open; 200 r_g the working extended candidate (the JOURNEY-01/02 brief).

**Found:** the beading is point sampling of sub-texel filaments when the outer textures are generated, not record spacing or blending; the 01 photometry's visible band was zero through a unit error; proper time along the film's observer is Painlevé–Gullstrand time, so a Keplerian clock per proper time is an exact global slice; the sky, not the disk, supplies three quarters of the light at the horizon at the accepted gain.

**Implemented (opt-in, default-neutral; no preset changed):** `disk_domain_prefilter`, `disk_domain_sizes`, `disk_domain_basis=cool`, `disk_domain_scales`, `disk_domain_limits`, `disk_domain_blend`; `cosmic_engine/journey.py` (paced playback, authored exposure); `cosmic_engine/source_snapshot.py` (a verified source snapshot for every production run).

**Working development candidate (not selected, not a preset):** C200 = 200 r_g, D1 at 4096² with prefilter 0.7, cool basis, hybrid feature scale, transitions a quarter of the overlap wide, X = 10; sky gain × 0.25 with authored exposure; Keplerian clock; 300 r_g, 7.5 minutes.

**Rejected or not adopted:** prefiltering at 2048² (trades beads for blur); every domain at 4096² (no visible gain at the join, 226 MiB more); feature scale following H (under-resolved at this memory, streak artefact); larger flux bounds outward (spottier without a physical reason); one spectral set for all temperatures (8–10% error); boosting contrast in the transitions; 400 r_g as the working extent (7% more visible light, a mostly dark ring, a start at 600–1,000 r_g), with the sky that a larger real disk would hide stated as its cost; lower white balance or highlight desaturation (no useful gain); the legacy clock for a long journey (2.6 times the irregular frame-to-frame change); artistic acceleration.

**Deferred:** retarded emission time (I9; significant for the inner disk); the dark ending and rear hemisphere; D2 and D3 softness.

Reference: `docs/JOURNEY-01-02.md`, branch `journey-01-iteration-02`.

## 2026-12-15 · TEMPORAL-01/03 accepted (I7 complete); JOURNEY-01/01 extended disk and journey foundations (I8, awaiting review)

**Review.** TEMPORAL-01/03 accepted; I7 complete; I8 open (the JOURNEY-01/01 brief, section 1).

**Findings:** scenario B verified (28.5% of the luminosity at infinity inside 18 r_g, about 10% of the visible light; T_max 29,225 K at 9.55 r_g); a thin disk becomes self-gravitating at about 563 r_g; the spectral basis is valid to about 3,000 K observed; nothing in the ray integration depends on the outer radius (production crossings match float64 to ≤ 4e-4 to 600 r_g); from the film's path the outer disk never occults inner-disk images. The trajectory is the marginally bound radial geodesic (E = 1, from rest at infinity) shown from 60 r_g, not "from rest at 60 r_g". The material pattern turns 5.14× faster than Keplerian. Retarded-time spreads reach 35% of an orbit at 6 r_g (existing I9 issue).

**Implemented (opt-in, default-neutral):** `disk_extent`, `disk_domain_size`, `disk_outer_edge`: nested outer material domains (16–54, 48–162, 144–486 r_g) continuing the accepted generator self-similarly, an outer ln r temperature table, coverage-radius and ramp macros; `material_clock_scale` for clock comparisons. Inner material byte-identical; every digest and freeze exact.

**Proposed (not decided):** a 200 r_g disk as the preferred physical candidate; a journey start near 300–600 r_g; JOURNEY-01/02 on the beaded join, H-scaled outer features and X(r), presentation (sky gain tied to disk light, exposure per state, saturation), the material clock, and cooler spectral nodes if 400 r_g is wanted; source retention by snapshot for dirty-tree production runs.

**Rejected:** stretching the accepted field over a larger disk (coarsens the inner texel 11×); a log-polar rewrite; independently generated outer material with a different law.

Reference: `docs/JOURNEY-01-01.md`, branch `journey-01-iteration-01`.
