# Requirements

Detailed requirement prompts from the owner, saved verbatim, newest last. Read this file together with [snapshots.md](snapshots.md) when catching up: snapshots.md records what was done and decided, and this file records what was asked.

## 2026-12-08 · DISK-01 / iteration 10 — Production integration, sampling correctness and final acceptance

- **Received:** 2026-12-08 10:56 IST, pasted into the Claude Code session on branch `disk-01-iteration-10`.
- **Status:** delivered on 2026-12-08 (commits dcce634 to ba766ca); awaiting independent review. See [DISK-01-10.md](docs/DISK-01-10.md).

```text
DISK-01 / Iteration 10 — Production integration, sampling correctness and final acceptance
1. Independent review decision
Iteration 09 is accepted.
D09 is approved as the accretion disk release candidate:

* O-BE-wide at 4096².
* Mapping E.
* Intermittent contribution f = 0.30.
* Temperature exponent 0.25.
* P35 / amber35 palette.
* T2 wide-shoulder tone curve.
* Exposure −0.5 EV.
* 60 FPS.
* 180-degree shutter.
* Four temporal samples in ordinary passages.
* Sixteen temporal samples in the strongly lensed passage, with the existing gradual transition.

The independent reviewer inspected the full-frame comparisons, native detail crops, emission-share sweep, palette comparison, spatial supersampling comparison and selected decoded motion sequences.
The reviewer agrees with the morphology, emission-share and palette decisions.
Do not initiate another broad morphology, emissivity or colour investigation unless new evidence reveals a significant deficiency.
D09 is not yet approved as the production default.
The outstanding tasks are production integration, spatial sampling correctness, temporal validation and final acceptance.
2. Integrate D09 into the production rendering architecture
Move the necessary rendering capabilities from the experimental review tools into the actual offline rendering pipeline.
Avoid duplicating substantial rendering logic between review tooling and production.
Preserve the existing legacy implementation and all accepted experimental configurations.
Provide a named, reproducible D09 release-candidate preset.
Ensure that all settings can be explicitly overridden.
The configuration should include:

* Field generator and resolution.
* Emission mapping.
* Intermittent contribution.
* Temperature exponent.
* Palette.
* Tone curve.
* Exposure.
* Spatial sampling.
* Temporal sampling.
* Shutter interval.
* Frame rate.

Do not silently change production defaults before independent acceptance.
3. Implement production temporal integration
Port the validated shutter implementation from tools/flow09_shutter.py into the production renderer.
Requirements:

* Deterministic subframe timestamps.
* Centred stratified midpoint sampling.
* Camera position and orientation evaluated at each subframe.
* Disk time evaluated at each subframe.
* Scene-linear floating-point radiance accumulation.
* Display transformation applied only after accumulation.
* Configurable shutter angle.
* Configurable temporal sample count.
* Deterministic adaptive sample schedule.
* Compatibility with perspective and equirectangular projections.

Preserve the existing four-to-sixteen sample transition as the initial release-candidate schedule.
Handle film boundaries, cuts and any discontinuous camera transitions explicitly.
Ensure that shutter sampling does not accidentally evaluate invalid timeline states.
Verify equivalence between production and review-tool renders.
Do not change the existing observer trajectory or disk clock as part of this task.
4. Resolve spatial undersampling
Iteration 09 established that distant glitter originates primarily from spatial undersampling of narrow, luminous structures.
Implement an explicit spatial sampling solution.
S0 — Point-sampled control
Preserve the current renderer as the reference.
S1 — 2×2 spatial supersampling
Evaluate four stratified subpixel ray directions for every output pixel.
Average scene-linear radiance before nonlinear display processing.
Reuse the same intrinsic disk field across spatial samples at the same timestamp.
Do not regenerate the field for each subpixel ray.
Ensure correct horizontal wrapping and spherical projection behaviour.
Avoid allocating a complete supersampled 16K framebuffer if equivalent tiled or sequential accumulation provides the same result with lower memory consumption.
S2 — Higher-sample reference
Evaluate a higher spatial sample count at representative patches and poses.
Determine whether S1 is sufficiently converged.
Use higher sampling as a diagnostic reference rather than assuming four samples are exact.
S3 — Anisotropic footprint filtering
Investigate anisotropic disk-field footprint integration as an independent alternative.
Account for the projected disk-space footprint of a viewing ray.
Pay particular attention to inclined disk surfaces and rapidly changing ray mappings near the black hole.
Do not apply texture filtering across unrelated disk intersections or discontinuous lensing branches.
Compare accuracy and performance against supersampling.
Reject the approach if it introduces unacceptable complexity or errors.
S4 — Adaptive spatial sampling
If justified by the results, investigate deterministic adaptive spatial sampling.
Use actual sampling requirements rather than arbitrary camera-distance-based brightness reduction.
Evaluate the risk of visible sampling transitions.
Do not adopt adaptive complexity unless it provides a meaningful benefit.
5. Spatial sampling acceptance
The selected approach should demonstrate:

* Reduced distant glitter.
* Preserved coherent fine filaments.
* No unnecessary global blur.
* No significant loss of mean radiance.
* Stable behaviour under camera motion.
* Correct spherical wrapping.
* No visible sampling transitions.
* Acceptable memory requirements.

Compare against a higher-sample reference.
Evaluate full-frame images and native-resolution crops.
Include stars, thin lensed structures and the disk in the evaluation.
Do not treat all remaining bright structures as sampling artefacts. Genuine resolved luminous structures should remain visible.
6. Investigate temporal field reuse
The current production candidate regenerates the complete 4096² field for every temporal subsample.
The film's disk clock advances only approximately 0.002 disk seconds during a typical 180-degree exposure.
Near the photon sphere, the major temporal sampling requirement appears to originate from camera movement through the strongly lensed scene.
Investigate whether field generation can be decoupled from temporal ray evaluation.
R0 — Exact control
Regenerate the field at every temporal sample.
R1 — Exposure-centred field reuse
Generate one field at the exposure midpoint.
Reuse it while recalculating ray propagation and camera state at every temporal sample.
R2 — Endpoint field interpolation
Generate fields at the beginning and end of the exposure.
Interpolate the underlying broad and intermittent channels at the required sample times.
Apply emission mapping consistently after the appropriate field interpolation.
R3 — Adaptive field sampling
If warranted, investigate a deterministic strategy that selects field update frequency independently of camera sampling frequency.
Do not assume that the slowly evolving disk always permits field reuse.
Preserve exact regeneration as a configurable reference mode.
7. Validate field reuse approximations
Compare R1 and R2 against R0.
Evaluate:

* Inner disk.
* Bright intermittent cores.
* Local renewal events.
* Fast-moving narrow filaments.
* Strong-field viewpoints.
* Actual film clock.
* Accelerated diagnostic clock.
* Several deterministic seeds.

Measure:

* Maximum and percentile field errors.
* Both emission channels.
* Linear radiance differences.
* Final-display differences.
* Local temporal errors.
* Fine-filament retention.
* Performance.

Inspect worst-error locations.
Averaged image similarity alone is insufficient.
Adopt field reuse only if the measured error and perceptual consequences are acceptable.
If neither approximation is acceptable, retain exact regeneration.
Performance optimisation is not a mandatory production acceptance condition.
8. Combined spatial and temporal integration
Evaluate the selected spatial and temporal methods together.
Ensure that:

* Spatial sampling operates within each temporal sample.
* The disk field is reused across spatial rays at the same time.
* Scene-linear accumulation is correctly weighted.
* Post-processing is applied once at the appropriate stage.
* The sample ordering remains deterministic.
* The accumulation pipeline does not overflow or lose meaningful precision.
* No unnecessary intermediate buffers are allocated.

Investigate memory consumption at actual 8K equirectangular resolution.
Use bounded workloads compatible with the RTX 3050's 4 GB VRAM.
Do not modify GPU watchdog settings.
9. Validate representative film segments
Generate production-path video samples at:

* Initial distant observation.
* Intermediate approach.
* Close accretion disk.
* Actual 14 r_g film viewpoint.
* Strong-field approach.
* Photon-sphere passage.
* Representative late trajectory.
* Interior-aft view where relevant.

Use actual film-clock timing.
Include representative 8K monoscopic equirectangular outputs.
Ensure that these are generated by the actual offline rendering architecture, not exclusively by experimental tools.
Compare D09 before and after the spatial sampling fix.
Generate sufficient motion duration to evaluate shimmer, glitter, renewal continuity and sampling transitions.
10. Headset evaluation package
Produce short, correctly tagged monoscopic 360-degree videos suitable for user evaluation.
Where feasible, include:

* Distant/intermediate approach.
* Close disk.
* Strong-field passage.
* Point sampling versus spatially corrected rendering.

Provide a reasonably high-resolution sample that can demonstrate fine-detail quality, in addition to a smaller compatibility preview.
Document:

* Projection.
* Resolution.
* Frame rate.
* Codec.
* Pixel format.
* Spherical metadata.
* Video duration.

Validate the encoded files using FFprobe and an appropriate spherical metadata inspection method.
Do not claim actual headset validation unless a human has performed it.
This is an early VR acceptance check, not a substitute for I11.
11. Production performance
Measure representative end-to-end production rendering throughput.
Include:

* Record and index generation.
* Field generation.
* Field interpolation or reuse, if adopted.
* Mip generation.
* Spatial ray evaluation.
* Temporal ray evaluation.
* Radiance accumulation.
* Display processing.
* GPU readback.
* Video encoding.
* Board-level GPU memory where measurable.
* System memory.
* Sustained GPU stability.

Evaluate 720p or 1080p for convenient preview generation and actual 8K equirectangular output for production estimates.
Verify available encoder capabilities with actual test encodes.
Do not assume that a particular hardware encoder supports 8K solely because it appears in FFmpeg's encoder list.
Measure representative sustained rendering workloads.
Report estimated production time for five-minute and ten-minute videos.
Distinguish measured results from estimates.
12. Reproducibility and resumability
Validate the production renderer's ability to:

* Render a specific output frame independently.
* Resume interrupted rendering.
* Render timeline segments independently.
* Reproduce frames with the same seed and configuration.
* Preserve exact frame timestamps.
* Preserve sample schedules across resumed runs.

Store sufficient metadata to reproduce the selected release candidate.
Avoid changing deterministic seeds or sampling sequences across rendering restarts.
13. Final scientific documentation
Document the scientific status of every adopted disk component.
Explicitly distinguish:

* Physically motivated orbital rotation.
* Procedural structure generation.
* Filament morphology.
* Artistic intermittent emission.
* Mean-flux normalization.
* Effective temperature approximation.
* Artistic palette.
* Relativistic frequency-shift approximation.
* Camera exposure integration.
* Existing observer and disk clock assumptions.

The intermittent emission component is not a validated consequence of MHD or optically thick radiative transfer.
The 30% contribution is an artistic parameter.
P35 is an artistic colour presentation.
Do not imply that the disk is a research-grade GRMHD simulation.
Preserve the physically motivated reference configurations.
Identify scientific issues that belong to later refinement tasks without attempting unrelated redesigns during this iteration.
14. Regression tests
Run the complete CPU and GPU regression suites.
Verify:

* All nine legacy baseline presets remain pixel-identical.
* Existing accepted experimental configurations remain reproducible.
* D09 field validation remains valid.
* Production and review-tool configurations agree.
* Deterministic frame replay works.
* Spatial and temporal accumulation are correctly implemented.
* Equirectangular seam and pole handling remain correct.
* There are no new GPU stability regressions.

Preserve logical Git checkpoints.
15. Production acceptance criteria
The release candidate should demonstrate:

* Correct filament evaluation within the validated numerical tolerance.
* Convincing luminous material appearance.
* Sustained multi-scale structural diversity.
* The accepted P35 palette.
* No dominant spatial glitter.
* Preserved fine filament detail.
* Converged spatial sampling in tested views.
* Justified temporal sampling.
* Stable actual film-clock motion.
* Functional offline rendering.
* Reliable GPU execution.
* Representative 8K spherical output.
* Reproducible configuration.
* Explicit scientific limitations.

Do not require bit-identical equivalence for a justified sampling improvement that intentionally changes the rendered result.
Do not accept an optimisation that silently reduces visual quality.
Do not reopen previously resolved morphology or palette decisions without specific evidence.
16. Scope of the production render
Do not render the complete five-minute final 8K film yet.
Subsequent gravitational lensing, photon-ring, starfield, relativistic lighting and VR improvements will change the final output.
Instead, establish that the production renderer works through representative high-quality segments and a sustained benchmark.
Preserve the ability to render the full film when the remaining project phases are complete.
17. Deliverables
Create docs/DISK-01-10.md and an independent-review ZIP containing:

1. Production integration summary.
2. Named D09 release-candidate configuration.
3. Spatial convergence results.
4. Before-and-after glitter comparisons.
5. Temporal production integration validation.
6. Field reuse and interpolation experiments.
7. Combined sampling results.
8. Representative native 4K crops.
9. Actual 8K spherical outputs.
10. Tagged VR test clips.
11. End-to-end performance measurements.
12. Regression test results.
13. Scientific assumptions and limitations.
14. Final acceptance checklist.
15. Recommended production settings.
16. Any remaining significant blockers.

If all mandatory criteria are satisfied, explicitly recommend final I1 acceptance.
If significant unresolved problems remain, explain their cause and propose focused follow-up work.
18. Project philosophy
There is no predetermined iteration limit.
Quality takes precedence over speed or checklist completion.
However, new experiments must address demonstrated deficiencies or offer meaningful architectural, scientific or visual benefits.
Do not introduce complexity merely because another iteration is possible.
Preserve all accepted baselines.
Stop for independent review before promoting D09 to the production default, proceeding to I2 or resuming Phase 6.
```

## 2026-12-08 · LENS-01 / 01

- **Received:** 2026-12-08, logged here by the Codex session that started the work; completed in Claude Code on branch `lens-01-iteration-01`.
- **Status:** delivered on 2026-12-08; awaiting independent review. See [LENS-01-01.md](docs/LENS-01-01.md).

```text
# LENS-01 / Iteration 01 — Schwarzschild geodesic accuracy, observer optics and gravitational lensing audit

## 1. Independent review decision

DISK-01 iteration 10 is accepted.

I1 accretion disk refinement is complete for the current project scope.

The independent reviewer recommends `D09-S1-R3` as the accepted production accretion disk configuration.

Record this decision in the project documentation.

Preserve:

- Legacy Phase 5 renderer.
- D09 exact-regeneration reference.
- D09-S1 spatial reference.
- D09-S1-R3 accepted production configuration.
- All prior experimental configurations.
- Iteration 10 source checkpoints and reproducibility artifacts.

Use D09-S1-R3 as the standard configuration for subsequent development comparisons.

Retain the explicit-preset offline CLI and legacy regression references. Any change to the interactive default must be explicit, documented and authorized.

Final headset release validation remains pending.

Do not render the complete five-minute production film.

Begin I2 gravitational lensing refinement.

## 2. Primary objective

Establish the accuracy, numerical stability and physical limitations of the existing Schwarzschild ray-tracing system.

The current implementation already solves Schwarzschild null geodesics and supports a freely falling observer, including interior visualization.

Do not assume that a new solver is automatically necessary.

First establish:

- What the current solver calculates correctly.
- Where its errors become significant.
- Which errors are caused by numerical integration.
- Which errors originate in observer-frame transformations.
- Which errors originate in disk intersection calculations.
- Which errors originate in background sampling.
- Which errors originate in spatial or temporal undersampling.
- Which limitations are deliberate physical approximations.

This iteration is primarily a scientific and numerical audit.

Implement focused corrections only where supported by clear evidence.

## 3. Inspect existing ray-tracing architecture

Inspect the complete relevant implementation, including:

- cosmic_engine/shaders/black_hole.frag
- cosmic_engine/shaders/universe.glsl
- Observer-frame transformations.
- RadialInfall.
- InfallTimeline.
- Existing geodesic validation tools.
- Frequency-shift calculations.
- Disk intersection logic.
- Escape and capture classification.
- Interior observer handling.
- OfflineRenderer spatial and temporal accumulation.
- PHYSICS.md.

Document the actual mathematical and computational pipeline.

Verify rather than assume the current implementation matches its documentation.

Identify any fallback paths, artistic approximations, hardcoded limits and unresolved-ray behaviour.

## 4. Scientific reference investigation

Inspect authoritative references relevant to the current Schwarzschild model.

Include, where applicable:

- Schwarzschild null geodesics.
- Gravitational deflection.
- Critical impact parameter.
- Photon sphere.
- Multiple gravitationally lensed images.
- Black hole shadow versus photon ring.
- Finite-distance observer shadow geometry.
- Local orthonormal tetrads.
- Relativistic aberration.
- Optical appearance for a radially infalling observer.
- Horizon-penetrating coordinates.
- Exterior sky visibility from inside the horizon.

Start with the references already recorded in PHYSICS.md, including Gralla, Holz and Wald; Perlick and Tsupko; Cunningham; and Hamilton and Lisle.

Record the specific references and equations actually inspected.

Do not treat Interstellar, NASA illustrations or visually similar black hole renders as numerical ground truth.

Distinguish scientific references from cinematic references.

Do not introduce Kerr spin during this iteration.

## 5. Establish an independent high-accuracy reference solver

Create or extend an independent CPU reference implementation.

Do not merely reproduce the GPU shader's exact numerical integration method and assume agreement proves correctness.

Investigate appropriate independent approaches:

- High-order adaptive integration with strict tolerances.
- Direct geodesic integration in suitable spacetime coordinates.
- Conserved-quantity quadrature.
- Analytic or semi-analytic Schwarzschild solutions where practical.

Use complementary approaches in difficult regimes where a single numerical reference may itself be unreliable.

Validate the reference solver against known analytic results.

Use consistent units:

r_g = GM/c²

t_g = GM/c³

For Schwarzschild spacetime:

- Event horizon: r = 2 r_g.
- Photon sphere: r = 3 r_g.
- Critical asymptotic impact parameter: b = 3√3 r_g.
- Schwarzschild ISCO: r = 6 r_g.

Distinguish the critical impact parameter from the physical radius of the horizon and from the angular radius of the shadow for a finite-distance moving observer.

## 6. Validate conserved quantities

Audit the existing orbital equation:

u'' = 3u² − u

and its first integral.

Measure conservation error along numerical trajectories.

Where applicable, independently validate:

- Null condition.
- Energy.
- Angular momentum.
- Impact parameter.
- Orbital-plane consistency.
- Initial momentum normalization.
- Affine direction and sign conventions.

Include:

- Weak-field rays.
- Near-radial rays.
- Rays with turning points.
- Captured rays.
- Escaping rays.
- Near-critical rays.
- Rays that cross the horizon in the past-directed integration.

Pay particular attention to degenerate cases involving very small angular momentum or Killing energy.

Avoid numerically unstable division by quantities approaching zero.

## 7. Near-critical convergence study

The current implementation uses RK4 with angular steps up to 0.025 radians and a finite iteration budget.

Investigate its accuracy for rays approaching the critical curve.

Evaluate rays on both sides of the relevant capture/escape boundary.

Use progressively smaller offsets from the critical impact parameter or observer-frame critical direction.

Measure:

- Capture and escape classification.
- Total deflection.
- Number of orbital windings.
- Turning-point radius.
- Disk intersection positions.
- Escape direction.
- Numerical conservation error.
- Iteration count.
- Unresolved-ray rate.
- Sensitivity to initial direction.

Compare against the independent reference.

Investigate the effects of:

- Maximum step size.
- Adaptive step control.
- Integration order.
- Floating-point precision.
- Turning-point treatment.
- Iteration limits.
- Termination conditions.

Do not blindly reduce step size or increase the iteration budget.

Identify the dominant numerical failure modes.

## 8. Static observer validation

Construct controlled validation scenes using a static observer outside the event horizon.

Use a uniform sky and disable the disk for shadow-boundary tests.

Evaluate representative radii:

- 60 r_g.
- 30 r_g.
- 14 r_g.
- 8 r_g.
- 5 r_g.
- 3.1 r_g.
- 3 r_g.
- 2.5 r_g.
- 2.1 r_g.

Validate angular shadow geometry against applicable finite-distance Schwarzschild solutions.

Account for the correct angular branch when the observer is inside the photon sphere but outside the horizon.

Test the full celestial sphere, not merely the forward image.

Do not apply static-observer formulae at or inside the horizon, where such an observer is not physically defined.

## 9. Freely falling observer validation

Independently audit the current Painlevé–Gullstrand observer-frame initialization.

Validate the observer tetrad and conversion between local viewing directions and geodesic initial conditions.

Compare against a separately formulated reference.

Test:

- Observer velocity.
- Local radial and transverse directions.
- Aberration.
- Shadow angular extent.
- Angular location of the exterior sky.
- Capture and escape classifications.
- Frequency-shift sign conventions.
- Continuity across the photon sphere.
- Continuity across the event horizon.

Use the actual existing radial infall trajectory.

Evaluate representative radii from 60 r_g through the horizon to the current minimum interior radius.

Do not change the trajectory during these comparisons.

## 10. Interior visualization audit

The current renderer traces past-directed rays from an interior observer toward exterior sources.

Verify whether this correctly represents the portion of the exterior universe visible to that observer.

Investigate:

- Horizon-crossing ray behaviour.
- Correct past-directed integration.
- Exterior emitter visibility.
- Interior termination conditions.
- Exclusion of white-hole contributions.
- Exclusion of unsupported additional asymptotic regions.
- Angular visibility of the exterior sky.
- Numerical continuity around horizon crossing.

Use the physical scenario of an infalling observer and the intended exterior sources.

Do not introduce hypothetical wormholes, alternate universes or singularity visual effects as physical predictions.

Clearly document what the selected spacetime model does and does not represent.

## 11. Replace complex backgrounds with diagnostic sources

Before judging cinematic lensing quality, construct controlled diagnostic scenes.

### Scene A — Uniform celestial sphere

Use constant radiance with no stars or disk.

Purpose: validate capture, escape, visible-sky geometry and brightness transformations independently.

### Scene B — Angular coordinate grid

Use labelled celestial longitude and latitude, with distinguishable hemispheres.

Purpose: reveal distortions, image parity, repeated images and discontinuities.

### Scene C — Sparse identifiable stars

Use deterministic stars with individually identifiable positions and colours.

Purpose: track multiple images of the same source through the observer trajectory.

### Scene D — Disk coordinate grid

Replace the production material temporarily with a diagnostic disk containing radial and azimuthal markers.

Purpose: verify disk intersections and consistency between direct and higher-order images.

### Scene E — Narrow emitting rings

Use controlled emitting annuli at known radii.

Purpose: validate direct and higher-order disk image positions and magnifications.

### Scene F — Production control

Restore D09-S1-R3 and the existing background.

Purpose: establish how measured scientific corrections translate into the actual cinematic experience.

Keep all diagnostic modes non-default.

## 12. Produce a ray-classification map

Generate image-space and spherical diagnostic maps distinguishing:

- Escaped rays.
- Captured rays.
- Unresolved rays.
- Direct disk hits.
- Higher-order disk hits.
- Horizon-crossing rays.
- Invalid numerical states.

Document image-order conventions.

Do not assume disk crossing count is automatically equivalent to a particular published image-order definition.

Measure the proportion and spatial distribution of unresolved rays.

Identify whether unresolved-ray fallback produces artificial dark bands, missing images or apparently sharp boundaries.

## 13. Audit disk intersection accuracy

Compare GPU disk intersection positions against the independent reference.

Investigate:

- Cubic Hermite interpolation.
- Multiple crossings.
- Near-grazing intersections.
- Rapid changes near the critical curve.
- Disk inner and outer boundaries.
- Opaque surface termination.
- Disk intersection ordering.

For multiple images of the same disk position, verify consistent intrinsic field sampling when evaluated under the existing shared disk-clock assumption.

Do not redesign D09's morphology or emission model.

Do not interpret the existing simultaneous-emission approximation as physically correct retarded-time rendering.

## 14. Separate geometric lensing from other visual effects

Investigate the broad blue region and stretched stars visible around the strong-field shadow.

Generate independent controls for:

- Geometric lensing only.
- Lensing with the infalling observer frame.
- Frequency-dependent brightness transformation disabled or enabled.
- Approximate RGB hue shift disabled or enabled.
- Background procedural structure disabled or enabled.
- Spatial sampling changes.
- Temporal sampling changes.

Identify the contributions of:

- Gravitational deflection.
- Aberration.
- Frequency shift.
- Existing brightness cap.
- Approximate colour response.
- Background sampling.
- Numerical artefacts.

Do not remove an effect merely because it looks unfamiliar.

Do not preserve an effect merely because it looks cinematic.

Full spectral emission refinement belongs to I5. This iteration should isolate and document the relevant effects.

## 15. Photon ring boundaries and scope

I3 will separately investigate black hole shadow and photon-ring presentation.

For I2, establish whether the existing geodesic solver generates the correct underlying geometry.

Distinguish:

- Mathematical critical curve.
- Apparent shadow boundary.
- Direct disk image.
- Higher-order lensed disk images.
- Photon-ring emission.

Do not add an arbitrary glowing outline at the critical curve.

Document whether any existing ring-like features arise from actual ray intersections, background distortion or explicitly artistic additions.

Do not initiate a broad photon-ring aesthetic redesign during this iteration.

## 16. Sampling versus geodesic accuracy

Iteration 10 substantially reduced spatial and temporal sampling errors.

However, increased sampling cannot correct a systematically inaccurate geodesic solver.

Separate:

A. Ray integration error.

B. Pixel-footprint sampling error.

C. Temporal exposure sampling error.

D. Background and disk texture filtering error.

Use identical high-sampling references when isolating numerical ray-tracing error.

Evaluate representative patches near the critical curve.

Do not conclude that a smoother image is necessarily a more scientifically accurate image.

Preserve the accepted spatial and temporal accumulation architecture.

## 17. Candidate numerical improvements

Only after identifying specific limitations, investigate appropriate corrections.

Potential approaches include:

- Improved adaptive step-size control.
- Better local error estimation.
- Event-aware turning-point handling.
- Improved horizon and escape termination.
- More accurate disk crossing interpolation.
- Analytic treatment of degenerate rays.
- Hybrid analytic and numerical ray evaluation.
- Better handling of near-critical trajectories.

These are possible directions, not mandatory implementations.

Do not rewrite the entire shader without evidence.

If the existing solver already meets a particular accuracy criterion, preserve it.

Compare each modification independently against the accepted solver and the CPU reference.

## 18. Validation metrics

Report relevant errors in physically and visually meaningful units:

- Angular escape-direction error.
- Shadow angular-radius error.
- Disk intersection coordinate error.
- Deflection-angle error.
- Conserved-quantity residual.
- Capture/escape disagreement rate.
- Unresolved-ray rate.
- Higher-order image position error.
- Pixel displacement at representative output resolutions.

Use percentile and maximum errors.

Include worst-case examples.

At 7680 pixels across 360° longitude, the nominal longitude sampling interval is 0.046875°.

Use angular rather than raw pixel error where projection distortion makes pixel measurements misleading.

Account for the different angular footprints of perspective and equirectangular projections.

Do not invent a universal numerical tolerance.

Derive proposed accuracy requirements from reference uncertainty, visible image displacement and intended rendering resolution.

## 19. Temporal continuity

Evaluate controlled sequences through:

- Distant approach.
- Intermediate approach.
- Close disk.
- Strong-field region.
- Photon sphere.
- Event horizon.
- Interior observer positions.

Investigate whether stars, disk images and shadow boundaries move continuously.

Identify:

- Numerical popping.
- Abrupt ray classification changes.
- Lost or appearing images.
- Temporal aliasing.
- Discontinuous fallback behaviour.
- Unstable higher-order images.

Distinguish genuine physical image transitions from numerical defects.

Use the production renderer's existing sampling configuration initially.

Revalidate the four-to-sixteen temporal sample schedule if geodesic changes materially affect the required sampling rate.

## 20. Performance

Benchmark the current solver and promising corrected candidates on the RTX 3050.

Measure:

- GPU scene execution.
- Iteration count distributions.
- Worst-case ray workloads.
- Unresolved-ray rate.
- Field generation.
- Spatial and temporal integration.
- Total frame rendering time.
- Memory consumption.

Evaluate 1080p and representative 8K spherical views.

The accepted D09-S1-R3 disk must remain unchanged.

Do not compromise scientific correctness merely to maintain existing rendering times.

Where substantial computational cost is necessary, document it.

Where redundant calculations are identified, investigate quality-preserving alternatives.

Maintain bounded GPU workloads.

## 21. Review artifacts

Generate matched diagnostic and cinematic comparisons showing:

- Current GPU solution.
- Independent reference.
- Error maps.
- Ray-classification maps.
- Angular coordinate grid distortions.
- Identifiable star images.
- Disk intersection diagnostics.
- Higher-order image structure.
- Static versus infalling observer results.
- Exterior versus interior observer results.

Include native-resolution crops and representative motion sequences.

Use consistent display settings for controlled comparisons.

Provide explicit labels for all diagnostic exaggerations and false-colour error maps.

Do not use favourable viewpoints exclusively.

## 22. Regression and preservation

Maintain the accepted DISK-01-10 source checkpoint.

Preserve all previous rendering configurations.

Run the full CPU and GPU regression suites.

Verify:

- Legacy pixel identity when using its original solver.
- D09-S1-R3 material identity.
- Deterministic rendering.
- Spatial and temporal accumulation correctness.
- Equirectangular wrapping.
- Offline rendering compatibility.
- Resume functionality.

Any intended image change arising from a scientifically justified geodesic correction must be documented rather than treated as an unexplained regression.

## 23. Acceptance criteria for iteration 01

This iteration should establish:

- An independently validated numerical reference.
- The actual accuracy of the existing GPU geodesic solver.
- Known limitations across the full observer trajectory.
- Root causes of significant optical artefacts.
- Correctness of observer-frame initialization.
- Scientific validity and limitations of interior rendering.
- The relative importance of integration and sampling errors.
- Specific, evidence-supported recommendations for subsequent refinement.

If the existing solver is already sufficiently accurate in certain regimes, explicitly accept those regimes.

If substantial defects are found, provide focused experiments to address them.

Do not declare scientific success merely because the rendered black hole looks plausible.

## 24. Deliverables

Create docs/LENS-01-01.md.

Include:

1. Existing implementation audit.
2. Scientific references.
3. Mathematical derivations and conventions.
4. Independent reference solver.
5. Numerical validation results.
6. Near-critical convergence analysis.
7. Static observer validation.
8. Freely falling observer validation.
9. Interior visualization audit.
10. Disk intersection validation.
11. Ray-classification maps.
12. Optical-effect isolation experiments.
13. Representative diagnostic and cinematic renders.
14. Motion samples.
15. Performance measurements.
16. Scientific limitations.
17. Recommended next experiments.

Create a compact independent-review ZIP with the most informative evidence.

Record I1 as accepted and I2 as active in the project status documents.

## 25. Project philosophy

Quality takes precedence over iteration count.

There is no predetermined iteration limit.

Every iteration must deliver significant scientific, visual, numerical, architectural or diagnostic progress.

Do not introduce complexity for its own sake.

Do not resume broad accretion disk morphology experimentation unless new evidence reveals a meaningful deficiency.

Do not proceed to I3 or resume Phase 6 without explicit approval.

Stop for independent review.
```
