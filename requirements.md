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

## 2026-12-08 · LENS-01 / 02 — Lens-aware pixel footprints and finite-beam sampling

- **Received:** 2026-12-08 18:07 IST, pasted into the Claude Code session; work on branch `lens-01-iteration-02` from `263d7e2`.
- **Status:** delivered on 2026-12-08, together with a Codex session in the same checkout; accepted by the independent review on 2026-12-08 (recorded in the LENS-01 / 03 brief below, section 1). See [LENS-01-02.md](docs/LENS-01-02.md).

```text
LENS-01 / Iteration 02 — Lens-aware pixel footprints and finite-beam sampling
1. Independent review decision
LENS-01 iteration 01 is accepted.
Retain the existing production Schwarzschild geodesic solver:

* RK4.
* Maximum angular step 0.025 radians.
* Existing adaptive step restriction.
* Existing 1152-step budget.
* Existing Painlevé–Gullstrand observer frame.
* Existing disk intersection method.
* Existing capture and escape classifications.

The ordinary-ray, shadow-boundary, observer-frame and disk-intersection validation results are sufficient for the current film.
The centred-variable experimental solver is rejected.
Preserve the independent quadrature reference, Taylor integrator, validation tools, diagnostic outputs and all accepted source checkpoints.
Do not initiate another general geodesic-solver redesign.
2. Primary objective
Correct the dominant remaining gravitational-lensing rendering limitation:
The pixel footprint is currently estimated in the observer frame but is not transported through the gravitational lens map.
Iteration 01 established that near-critical spatial sampling errors greatly exceed geodesic integration errors.
Develop and validate a lens-aware sampling or filtering approach that improves:

* Stellar image stability.
* Energy retention of unresolved stellar images.
* Sampling of highly distorted background regions.
* Thin lensed arcs.
* Disk texture sampling where relevant.
* Temporal consistency during the actual observer trajectory.
* Native 8K spherical rendering quality.

Do not merely blur the region surrounding the black hole.
The objective is more accurate integration of the observed pixel, not suppression of physically correct optical effects.
3. Research references
Inspect the following references, particularly their relevant mathematical and implementation sections:

1. Oliver James, Eugénie von Tunzelmann, Paul Franklin and Kip Thorne, Gravitational Lensing by Spinning Black Holes in Astrophysics, and in the Movie Interstellar (2015).

https://arxiv.org/abs/1502.03808
Investigate DNGR's:

* Elliptical ray bundles.
* Beam propagation.
* Extended-source filtering.
* Point-star rendering.
* Critical curves and caustics.
* Spatial and temporal image stability.

2. Homan Igehy, Tracing Ray Differentials, SIGGRAPH 1999.

https://graphics.stanford.edu/papers/trd/
Investigate the mathematical basis for estimating source-plane footprints using ray differentials.

3. The relevant Schwarzschild references already recorded in PHYSICS.md.

Identify which methods can be simplified using spherical symmetry.
Do not introduce Kerr spin merely to reproduce DNGR's methods.
Record actual sources inspected and distinguish the implemented mathematics from proposed extensions.
4. Diagnose the existing footprint calculation
Inspect:

* scene_ray().
* dFdx and dFdy usage.
* footprint_scale.
* sample_universe().
* stars().
* Disk footprint and edge coverage.
* Mipmap selection.
* Existing anisotropic filtering experiments.
* S1 spatial supersampling.
* OfflineRenderer.

Determine how the observer-frame pixel dimensions currently influence filtering.
Establish the difference between:

* Observer angular footprint.
* Source-sky angular footprint.
* Disk-plane footprint.
* Physical stellar angular size.
* Artificial rendering filter width.
* Output-pixel integration.

Determine whether shader derivatives are evaluated within valid, uniform control flow.
Do not assume GPU screen-space derivatives remain reliable across divergent ray termination or unrelated intersections.
5. Establish converged sampling references
Extend iteration 01's diagnostic patch experiments.
Use the independent CPU reference and sufficiently dense observer-plane integration.
Investigate 4×4, 8×8, 16×16 and higher sample counts where necessary.
Do not assume 16×16 is converged near the critical curve.
Where uniform supersampling converges slowly, use independently validated adaptive subdivision or numerical quadrature.
Evaluate patches at:

* Ordinary sky regions.
* Distant black hole.
* Intermediate approach.
* 14 r_g.
* Photon sphere.
* Immediately outside the critical curve.
* Pixels intersecting the critical curve.
* Horizon crossing.
* Interior views.
* Einstein-ring caustics.
* Disk boundaries and lensed disk arcs.

Include source fields with known analytical or numerical integrals wherever practical.
Separate reference-solver uncertainty from spatial integration uncertainty.
6. Experiment F0 — Existing sampling control
Preserve D09-S1-R3 exactly.
Use its existing observer-frame footprint and 2×2 spatial integration as the primary production reference.
Retain higher uniform supersampling as an independent numerical control.
Do not change the accretion disk, palette, tone mapping or frequency-shift approximation during the primary comparisons.
7. Experiment F1 — Neighbouring-ray footprint
Investigate tracing neighbouring observer rays to estimate the mapped source footprint.
Evaluate neighbouring rays along both independent pixel axes.
Calculate the resulting source-space displacement using appropriate spherical tangent-plane coordinates.
Where relevant, calculate disk-plane displacement for corresponding intersections.
Compare forward and centred finite differences.
Investigate sensitivity to the angular separation between probe rays.
Requirements:

* Correct angular wrapping.
* Correct behaviour near spherical poles.
* No differentiation across unrelated ray branches.
* No mixing of captured and escaped rays.
* No mixing of unrelated disk crossing orders.
* No artificial filtering across the shadow boundary.

Use this experiment as a straightforward reference for more efficient differential methods.
8. Experiment F2 — Integrated ray differentials
Investigate propagating sensitivities alongside the accepted geodesic integration.
For the existing orbit equation:
u'' = 3u² − u
a launch-parameter sensitivity w = ∂u/∂p satisfies:
w'' = (6u − 1)w
Derive the appropriate launch conditions and propagation equations.
Account for:

* Observer direction.
* Orbital plane orientation.
* Observer-frame basis.
* Escape-event timing.
* Asymptotic source direction.
* Disk crossing angles.
* Disk-plane intersection coordinates.

The derivative of the ray state at a fixed integration parameter is not necessarily the derivative of the final escape direction or disk intersection. Include the relevant event-dependent corrections.
Validate against finite differences and the independent CPU solver.
Investigate precision loss near critical trajectories.
Do not adopt the method if differential instability outweighs its computational benefit.
9. Experiment F3 — Schwarzschild-specific lens Jacobian
Investigate exploiting spherical symmetry to calculate the local mapping between observer and source directions.
Derive the appropriate radial and tangential mapping derivatives.
Pay attention to the direction of the Jacobian:

* Observer-to-source derivatives describe the source footprint.
* Source-to-observer derivatives describe image magnification.

Do not interchange these quantities.
Evaluate the two-dimensional footprint, including orientation and anisotropy.
Use tangent-space vectors rather than subtracting wrapped longitude coordinates.
Investigate analytic expressions, integrated sensitivities or validated interpolation of a one-dimensional lens map.
If lookup tables are considered, account for observer radius, observer state, branch boundaries and extreme near-critical gradients.
Do not interpolate across capture/escape discontinuities.
10. Experiment F4 — Anisotropic source filtering
Using the best validated footprint estimate, investigate anisotropic integration of extended source radiance.
Possible approaches:

* Elliptical weighted-average filtering.
* Explicit samples over the mapped footprint.
* Anisotropic texture filtering where applicable.
* Multi-scale procedural source integration.
* Analytically integrated source kernels.

Preserve the actual observer-plane integration measure.
A source-plane ellipse is only a local linear approximation to the lens map.
Where the mapping is nonlinear, an unweighted average over the mapped source ellipse may not equal the desired observer-pixel integral.
Document the weighting and normalization used.
Do not multiply extended-source surface brightness by a magnification determinant.
Gravitational lensing changes the apparent area and total received flux of resolved sources, not their specific intensity along an individual ray independently of frequency shifts.
11. Experiment F5 — Stellar flux and unresolved sources
Investigate point-like stellar sources separately from extended diffuse emission.
The existing finite procedural stars combine source appearance and numerical filtering.
Determine whether their effective widths or brightnesses become inconsistent under extreme lensing.
Construct controlled scenes with individually identifiable stars having known source flux.
Measure:

* Integrated image flux.
* Image centroid.
* Image elongation.
* Radial width.
* Tangential width.
* Flux distribution across neighbouring pixels.
* Multiple-image positions.
* Variation with subpixel phase.
* Variation with observer motion.

Test isolated stars, dense star fields and stars near caustics.
Distinguish physical magnification from artificial brightness introduced by filtering.
Investigate finite-beam collection or flux-preserving kernels inspired by DNGR where appropriate.
Do not redesign the entire procedural background catalogue.
That belongs to I4.
12. Handle nonlinear and discontinuous footprints
A single Jacobian or ellipse cannot adequately represent every pixel.
Investigate cases where the footprint:

* Straddles the critical curve.
* Contains both captured and escaping rays.
* Wraps around the source sphere.
* Crosses a caustic.
* Contains rapidly changing magnification.
* Intersects multiple disk branches.
* Crosses a disk edge.
* Contains a change in image order.

Develop an explicit validity criterion for the local linear approximation.
Where a single footprint is invalid, investigate conservative fallback methods:

* Observer-plane subdivision.
* Additional deterministic samples.
* Multiple local footprints.
* Separate integration of distinct visibility regions.

Do not regularize a divergent Jacobian by choosing an arbitrary clamp without measuring the resulting image error.
Any finite cap or fallback must have a documented numerical purpose.
13. Disk footprint experiment
The primary problem concerns the sky and stars, but the same architecture may improve disk-plane sampling.
Evaluate this independently.
Investigate:

* Projected disk-space footprint.
* Grazing angles.
* Strongly lensed intersections.
* Thin disk arcs.
* Anisotropic filament sampling.
* Disk boundary coverage.

Preserve D09's intrinsic structure, material, emissivity and palette.
The earlier DISK-01 anisotropic footprint experiment was rejected because geometry dominated the remaining error.
Do not repeat that experiment unchanged.
Use the new lens-aware footprint only where it demonstrates a benefit.
Do not reopen accretion disk morphology refinement.
14. Validate radiance and energy behaviour
Use controlled source scenes:
A. Uniform radiance sky.
B. Smooth angular gradients.
C. Known angular-frequency patterns.
D. Isolated stars with known flux.
E. Multiple stars near caustics.
F. Extended narrow emitting structures.
G. Diagnostic disk rings.
H. Production sky and D09-S1-R3.
The uniform sky must remain uniform under geometry-only lensing in visible directions.
Shadow-boundary pixels should contain the appropriate integrated contribution from visible and captured regions.
Measure resolved-source radiance and unresolved-source integrated flux separately.
Keep frequency shifts disabled during geometry-only conservation tests.
Restore them in separate production tests.
15. Evaluate actual native 8K image quality
Produce matched comparisons at 7680×3840 equirectangular resolution.
Include:

* Distant observation.
* Intermediate approach.
* 14 r_g.
* Strong field.
* Photon sphere.
* Horizon crossing.
* Interior.
* Representative directions away from the black hole.

Provide native-resolution crops around:

* Stretched stars.
* Thin lensed arcs.
* Critical curve.
* Bright background band.
* Disk boundaries.
* Ordinary, weakly distorted sky.

Compare against converged reference patches.
Do not rely exclusively on full-frame mean or percentile errors, because the most difficult regions occupy very little image area.
Include worst-case patches and local error distributions.
16. Temporal stability
Use the actual film clock and accepted observer trajectory.
Evaluate the best filtering candidates in deterministic 60 FPS sequences.
Retain the accepted shutter integration initially.
Repeat the reference-based sampling-flicker measurement established in DISK-01 iteration 10:
E_t = I_t − R_t
Flicker_t = |E_t − E_(t−1)|
Use a sufficiently converged reference.
Investigate:

* Stellar popping.
* Apparent star disappearance.
* Brightness instability.
* Moving caustic images.
* Fine-arc shimmer.
* Temporal changes in footprint size.
* Switching between normal filtering and nonlinear fallbacks.

Do not mistake legitimate physical changes in magnification for flicker.
Evaluate whether the new spatial method changes temporal sampling requirements.
17. VR compatibility
Preserve:

* Equirectangular wrapping.
* Pole behaviour.
* Camera independence.
* Deterministic frame replay.
* Scene-linear accumulation.
* Offline rendering compatibility.
* Resumability.

Ensure that neighbouring-ray and differential calculations use the correct projected pixel directions.
Do not assume an equirectangular pixel subtends a constant solid angle over the sphere.
Avoid camera-facing or screen-space effects that cause discontinuities when the viewer looks around.
18. Performance
Benchmark the independent candidates on the RTX 3050.
Measure:

* Additional ray integration.
* Differential propagation.
* Footprint computation.
* Source filtering.
* Nonlinear fallback cost.
* Scene pass time.
* Total frame time.
* Memory requirements.
* Worst-case GPU workloads.

Compare at 1080p and native 8K spherical resolution.
The current production reference is approximately:

* 46 ms per 8K scene pass at 14 r_g.
* 48 ms per 8K scene pass near the photon sphere.

Do not optimise prematurely.
However, investigate whether spherical symmetry can substantially reduce the cost of footprint calculation.
A computationally expensive reference implementation is acceptable if it establishes a trustworthy basis for a later efficient implementation.
Maintain bounded GPU workloads.
19. Controlled integration
Keep experimental methods non-default.
Compare:

* F0: existing D09-S1-R3.
* High-sampling reference.
* Neighbouring-ray footprint.
* Integrated differential footprint.
* Schwarzschild Jacobian footprint.
* Best extended-source filter.
* Best unresolved-star integration.
* Best justified combined candidate.

Use ablations to establish the contribution of each retained method.
Do not adopt a more complicated architecture if a simpler method achieves equivalent accuracy and visual quality.
20. Scientific limitations and scope
Preserve and document:

* Schwarzschild spacetime.
* Existing radial free fall.
* Current shared disk clock.
* No retarded emission time.
* Procedural RGB source sky.
* Existing g³ specific-intensity approximation.
* Approximate RGB hue shift.
* Existing frequency cap.

The physical invariant intensity transformation is frequency-dependent. Applying g³ to an arbitrary RGB image remains an approximation.
Do not claim the reported interior cap effect is a global bound across all directions and observer radii.
Full spectral treatment belongs to I5.
Higher-order photon-ring integration belongs to I3.
Do not introduce decorative photon-ring emission or arbitrary glowing outlines.
21. Acceptance criteria
A successful candidate should demonstrate:

* More accurate source-footprint estimation.
* Significant reduction in near-critical spatial integration errors.
* Reduced sampling flicker.
* Better preservation of stellar flux.
* Correct extended-source radiance.
* Preservation of legitimate stellar elongation.
* No arbitrary global blur.
* No artificial light leaking into captured regions.
* Correct handling of nonlinear and discontinuous footprints.
* Stable behaviour during camera and observer motion.
* Preserved ordinary-sky and disk quality.
* Correct spherical wrapping.
* Reproducible output.
* Documented performance.

Do not judge success solely by producing smoother imagery.
The result must converge toward a trustworthy reference.
22. Regression and preservation
Run the complete CPU and GPU regression suites.
Preserve:

* Legacy renderer.
* D09-S1-R3.
* Accepted RK4 implementation.
* Independent reference solver.
* All iteration 01 scientific findings.

The new sampling mode must be optional until accepted.
Confirm that disabling the experimental mode reproduces the accepted baseline.
23. Deliverables
Create docs/LENS-01-02.md.
Provide:

1. Research summary.
2. Mathematical footprint derivation.
3. Existing filtering audit.
4. Independent converged references.
5. Footprint validation.
6. Differential and Jacobian comparisons.
7. Extended-source radiance tests.
8. Stellar-flux tests.
9. Nonlinear and discontinuous footprint handling.
10. Native 8K comparison crops.
11. Reference-based flicker analysis.
12. Motion samples.
13. Performance measurements.
14. Scientific limitations.
15. Recommended candidate and rationale.

Create a compact independent-review ZIP.
Include the most informative native-resolution crops, error maps, matched production images and motion samples.
Explicitly identify whether the remaining limitations should be addressed in another I2 iteration or deferred to I3, I4 or I5.
24. Project philosophy
Quality takes precedence over iteration count.
There is no predetermined iteration limit.
However, the existing geodesic solver has been validated sufficiently for the current production scope.
Do not revisit resolved numerical questions without new evidence.
Focus on finite-pixel integration and lens-aware source filtering.
Stop for independent review before promoting the new sampling mode, proceeding to I3 or resuming Phase 6.
```

## 2026-12-08 · LENS-01 / 03 — Lensed disk footprints, boundary integration and production efficiency

- **Received:** 2026-12-08 22:45 IST, pasted into the Claude Code session; work on branch `lens-01-iteration-03` from `f842962`.
- **Status:** delivered on 2026-12-09; accepted by the independent review (recorded in the RING-01 / 01 brief below, section 1), which completes I2. See [LENS-01-03.md](docs/LENS-01-03.md).

```text
LENS-01 / Iteration 03 — Lensed disk footprints, boundary integration and production efficiency
1. Independent review decision
LENS-01 iteration 02 is accepted.
Adopt the following as the accepted development comparison configuration:

* D09-S1-R3.
* lens_footprint="point".
* Existing Schwarzschild RK4 geodesic solver.
* Integrated radial sensitivity.
* Schwarzschild-specific tangential Jacobian.
* Near-critical log-linear mapping.
* Lens-aware diffuse sky integration.
* Unresolved point-star integration.
* Existing spatial and temporal sampling schedule.

The independent reviewer inspected the supplied spherical comparisons, native 8K crops and decoded all five motion clips.
The visual results support the adoption of the point-star model.
The finite-star variant is not selected as the production model, but should remain available as an experimental reference.
Keep the interactive default unchanged unless explicitly authorized.
Preserve the mode-off configuration as a pixel-identical regression reference.
Do not reopen the accepted D09 accretion disk morphology, emission share, palette or structure generation architecture.
2. Primary objective
Correct the remaining disk-plane footprint deficiency.
Iteration 02 demonstrated that the existing disk footprint estimate is approximately correct for ordinary direct images, but substantially underestimates the major axis of the actual footprint in strongly lensed and higher-order images.
Reported median major-axis ratios:

* 14 r_g, direct: 0.75.
* 14 r_g, second order: 42.
* 3.1 r_g, direct: 7.1.
* 3.1 r_g, second order: 85.
* 2 r_g, direct: 20.
* 2 r_g, second order: 211.

The median second-order anisotropy at the horizon is 59, with p95 reaching 667.
The goal is accurate integration of the accepted material over the observer pixel.
Do not simply blur higher-order disk images or reduce filament brightness.
3. Establish independent disk-only references
Construct sufficiently converged observer-plane integration references for the disk, separate from the sky.
Use several controlled source models:
A. Uniform opaque emitting disk.
B. Uniform emitting annulus with sharp radial boundaries.
C. Smooth radial emission gradient.
D. Analytic radial and azimuthal frequency patterns.
E. Narrow filament-like structures with known geometry.
F. Accepted D09 broad emission channel.
G. Accepted D09 intermittent emission channel.
H. Complete D09 radiative material.
Disable frequency shifts initially when isolating the geometry and integration behaviour.
Then restore them in separate radiative tests.
Evaluate reference convergence explicitly.
Uniform supersampling alone may not converge efficiently for extremely compressed higher-order images.
Investigate adaptive subdivision, crossing-event-aware integration or independently validated quadrature where necessary.
Do not assume 16 × 16 or 32 × 32 sampling is automatically a trustworthy reference.
Quantify reference uncertainty.
4. Derive the disk-plane Jacobian
Extend the integrated sensitivity from LENS-01/02 to disk intersections.
The current radial sensitivity satisfies:
w'' = (6u − 1)w
For the radial launch-direction derivative, the disk crossing angle remains fixed when the orbital plane is unchanged.
For P = e(phi_k)/u(phi_k), the radial variation is:
dP/dalpha = −w(phi_k)e(phi_k)/u(phi_k)^2
For the independent azimuthal derivative, account for:

* Rotation of the orbital plane.
* Variation of the disk-crossing angle.
* Dependence of the intersection radius on that crossing angle.
* Changes in the intersection direction.
* Degenerate and near-grazing plane intersections.

Derive the complete event-corrected disk-plane Jacobian.
Do not assume the sky Jacobian can be directly reused for disk intersections.
Validate the mathematical derivation against independent finite differences and reference ray traces.
5. Experiment D1 — Neighbouring-ray footprint reference
Extend the existing neighbouring-ray diagnostic.
Compare the same physical intersection branch and crossing order across nearby rays.
Calculate both independent disk-plane footprint vectors.
Investigate:

* Forward versus centred differences.
* Probe separation.
* Float32 cancellation.
* Rapidly changing intersection radii.
* Grazing intersections.
* Disk boundaries.
* Multiple crossings.
* Changes of visible intersection order.

Reject derivatives across unrelated branches.
Treat rejected derivatives as evidence that the local linear approximation may be invalid.
Use this experiment as a reference, not necessarily as the production implementation.
6. Experiment D2 — Integrated disk differentials
Implement and validate the event-corrected analytic disk-plane differential using the existing geodesic sensitivity.
Preserve the accepted RK4 orbit arithmetic.
Calculate:

* Two mapped footprint vectors.
* Major and minor axes.
* Orientation.
* Anisotropy.
* Relevant disk texture-space derivatives.

Validate the conversion from physical disk coordinates into the actual flow-field texture coordinates.
Account for coordinate wrapping and texture boundaries.
Test ordinary direct images and highly distorted higher-order images.
Identify where the analytic footprint is accurate and where it becomes invalid.
7. Experiment D3 — Hardware anisotropic filtering
Investigate textureGrad or equivalent explicit-gradient filtering using the corrected disk footprint.
This differs fundamentally from the rejected DISK-01/10 S3 experiment, which used an unlensed footprint estimate.
Verify:

* Actual supported maximum texture anisotropy.
* Texture filter configuration.
* Mipmap generation.
* Behaviour for highly elongated footprints.
* Both broad and intermittent field channels.
* Accuracy of the selected mip levels.

The measured anisotropy can greatly exceed practical hardware filtering limits.
Determine whether hardware filtering alone is sufficient.
Do not assume that supplying correct derivatives guarantees a correct integral.
8. Experiment D4 — Extended anisotropic integration
Where hardware filtering is insufficient, investigate more accurate footprint integration.
Potential approaches:

* Explicit samples along the major axis.
* Mipmap integration across the minor axis.
* Elliptical weighted-average filtering.
* Stratified integration of the mapped parallelogram.
* Analytic integration of suitable source fields.

Use the observer-plane integration measure.
Do not apply magnification factors to resolved surface radiance.
Validate constant-radiance sources and total image flux separately.
Do not select the most complicated implementation by default.
Retain only methods that demonstrably improve convergence.
9. Nonlinear emission mapping
The accepted disk contains separate broad and intermittent channels and a nonlinear emission and colour response.
Investigate whether filtering the underlying tracer channels before converting them into radiance gives the same result as integrating the emitted radiance itself.
In general, the mean of a nonlinear function need not equal the function of the mean.
Compare:

* Filtering raw field channels followed by emission mapping.
* Evaluating emission at multiple footprint samples followed by radiance accumulation.
* Prefiltered radiance representations, where appropriate.
* Other justified approximations.

Account for radial emissivity, temperature response, relativistic frequency shift and the current disk transmission model.
Do not change the accepted material merely to simplify filtering.
Measure biases in mean radiance and highlight distributions.
If an approximation is adopted, document the regimes in which it is valid.
10. Handle discontinuous disk footprints
A single ellipse is not valid when a footprint crosses unrelated intersections or visibility boundaries.
Investigate pixels that:

* Straddle the inner disk edge.
* Straddle the outer disk edge.
* Contain different disk crossing orders.
* Contain disk hits and sky rays.
* Cross capture/escape boundaries.
* Contain changes in frontmost intersection.
* Contain grazing rays.
* Span highly nonlinear disk-plane mappings.

Develop a measurable validity criterion.
Where local linear integration fails, investigate conservative observer-plane subdivision or separate branch integration.
Do not filter across unrelated disk intersections.
Preserve physically correct visibility and opacity ordering.
11. Sky and disk compositing
Iteration 02 integrates the sky footprint while weighting it by the centre ray's disk transmission.
This approximation may become inaccurate when disk coverage or transmission varies substantially across the same footprint.
Construct controlled comparisons against independently integrated per-ray compositing.
Evaluate:

* Disk-edge coverage.
* Sky contributions behind disk boundaries.
* Multiple disk crossings.
* Higher-order intersections.
* Partial pixel coverage.
* Thin bright arcs over background stars.

In particular, distinguish the integral of sky radiance multiplied by transmission from separately averaged quantities.
Identify any leakage, bias or incorrect obscuration.
Correct meaningful defects without redesigning the entire radiative transfer model.
12. Preserve the accepted disk appearance
For ordinary direct views, the new renderer should remain visually close to the accepted D09-S1-R3 material.
Do not introduce unnecessary softness.
Compare native 4K and native 8K detail crops at:

* Distant view.
* Intermediate approach.
* 14 r_g.
* 5 r_g.
* Photon sphere.
* Horizon.
* Interior.

Include both direct and higher-order images.
Measure fine-band detail, spatial integration error and local radiance retention.
A loss of unresolved high-frequency detail is acceptable when supported by the converged reference.
A loss of genuinely resolved detail is not acceptable.
13. Combined disk and sky validation
Compare:

* D09-S1-R3, lens mode off.
* Accepted lens-point sky with original disk filtering.
* Corrected disk footprint with unchanged sky.
* Corrected disk and accepted lens-point sky.
* Higher-accuracy reference.

Separate disk and sky contributions in diagnostic images.
Identify the origin of residual native 8K errors, including the individual 100–140 code maxima previously associated with disk structures near the critical curve.
Do not assume that every remaining maximum necessarily has the same cause.
Evaluate both local worst-case errors and broader perceptual relevance.
14. Temporal validation
Use the actual film clock and observer trajectory.
Retain the existing shutter and 4 → 8 → 16 temporal schedule initially.
Generate deterministic motion comparisons covering:

* Close disk.
* Strong field.
* Photon sphere.
* Horizon.
* Interior.

Repeat the reference-based flicker measurement:
E_t = I_t − R_t
Flicker_t = |E_t − E_(t−1)|
Report mean, p99, p99.9, maximum and spatial distribution.
Separate disk-related errors from background-related errors where possible.
Investigate whether switching between linear and nonlinear footprint methods creates visible temporal transitions.
Revalidate the temporal schedule where the corrected spatial integration materially changes temporal convergence.
15. Fix the regional capture artefact
Iteration 02 found a white border in the outermost seven rows and columns of tiled dense lens-mode controls.
The full-frame renderer did not exhibit the same issue in the tested cases.
Investigate the regional scissor/capture implementation.
Check:

* Tile boundaries.
* Viewport and scissor state.
* Render target initialization.
* Derivative quad alignment.
* Halo size.
* Post-processing dependencies.
* Accumulation and readback.

Compare tiled captures against full-frame rendering at manageable resolutions.
Correct the tool before relying on affected edge regions for further convergence tests.
Do not hide the issue by permanently excluding the affected pixels.
16. Audit unresolved-star approximations
Preserve the accepted point-star model.
Perform limited robustness validation of:

* The unresolved mean-radiance remainder.
* The finite star-cell traversal.
* Caustic kernel regularization.
* Extremely large mapped footprints.
* The use of seed-specific mean star radiance.

The current mean radiance constants are calibrated for seed 42.
Ensure alternate star seeds either obtain correctly calibrated constants or are explicitly unsupported by this mode.
Do not silently reuse seed-42 statistics for arbitrary catalogues.
The mean-radiance substitution is an approximation for unresolved contributions, not preservation of individual stellar identities.
Do not initiate the full star catalogue redesign; that belongs to I4.
17. Track C — Profile the lens-aware shader
Iteration 02 increased 8K scene-pass costs from approximately 43–47 ms to 79–105 ms.
The report found that the expensive nonlinear branch increases compiled shader cost even when rarely executed.
Investigate:

* Register pressure.
* Shader branching.
* Instruction duplication.
* Warp divergence.
* Star-cell traversal.
* Diffuse source evaluation.
* Near-critical strata.
* Disk differential propagation.
* Texture integration.

Use measurable ablations.
Do not claim precise hardware occupancy or instruction counts if the available OpenGL tools cannot expose them.
18. Experiment P1 — Separate exceptional integration
Investigate separating ordinary linear-footprint rendering from expensive nonlinear integration.
Potential architecture:
Pass 1:

* Trace the accepted geodesic.
* Compute the required footprint quantities.
* Render ordinary samples.
* Flag samples requiring nonlinear treatment.

Pass 2:

* Evaluate the expensive integration only where required.
* Combine the result using the correct visibility, radiance and sample weights.

Evaluate feasible implementations using the existing OpenGL 3.3 context.
Consider:

* Intermediate buffers.
* Stencil masks.
* Tile classification.
* Compact active regions where practical.
* Shader specialization.
* Additional draw and memory costs.

Do not assume a second full-screen shader pass will automatically solve the register-pressure problem.
Preserve deterministic rendering and correct pixel values.
19. Experiment P2 — Quality-preserving evaluation improvements
Where justified, investigate:

* Reuse of already computed geodesic quantities.
* Sharing disk and sky differential calculations.
* Avoiding repeated source evaluations.
* Efficient mapped-footprint integration.
* Adaptive source-evaluation budgets based on measured convergence.

Do not reduce integration accuracy solely to recover the previous rendering time.
Preserve the expensive reference path.
If no meaningful performance improvement is possible without added complexity or approximation, retain the existing implementation.
20. GPU stability and performance
Retain bounded workloads and the 16-band draw strategy where needed.
Do not modify Windows watchdog settings.
Measure:

* Disk differential cost.
* Disk filtering cost.
* Sky filtering cost.
* Exceptional integration cost.
* Scene-pass time.
* Accumulation time.
* Total frame time.
* Memory usage.
* GPU stability.

Benchmark at 1080p and native 8K equirectangular resolution.
Measure representative sustained rendering workloads if feasible.
Report rendering estimates separately from actual measured frame and segment times.
There is no mandatory performance target.
Quality remains more important than rendering speed.
21. Scientific scope
Preserve the existing Schwarzschild spacetime, observer trajectory and disk clock.
Do not introduce:

* Kerr spin.
* Retarded emission-time rendering.
* A new disk morphology.
* Decorative photon-ring emission.
* A new spectral model.
* Arbitrary critical-curve brightness enhancements.

The existing frequency-shift and RGB limitations remain assigned to I5.
Higher-order image integration and photon-ring presentation remain assigned to I3.
However, correct sampling of the existing disk images belongs to this iteration.
22. Regression and preservation
Preserve:

* Legacy Phase 5 renderer.
* D09-S1-R3.
* LENS-01/01 reference solver.
* LENS-01/02 accepted lens-point configuration.
* Existing experimental variants.
* The 201-million-sample non-finite stress-test methodology.

Run complete CPU and GPU regression suites.
Verify deterministic replay and resume functionality.
Verify equirectangular seam and pole handling.
Ensure disabling the new disk-footprint mode reproduces the accepted lens-point renderer.
Maintain logical Git checkpoints.
23. Acceptance criteria
The next candidate should demonstrate:

* Validated event-corrected disk-plane footprint derivatives.
* More accurate disk texture and radiance integration.
* Reduced strong-field and higher-order sampling errors.
* Correct handling of disk-edge and image-order discontinuities.
* Correct disk and sky compositing.
* Preservation of genuinely resolved D09 filament detail.
* Reduced reference-based sampling flicker where the disk is responsible.
* No new non-finite samples.
* Preserved accepted sky and star quality.
* Correct spherical projection behaviour.
* Deterministic production rendering.
* Documented numerical, scientific and performance limitations.

Performance optimisation is desirable but not mandatory for acceptance.
Do not judge a smoother disk image as automatically more accurate.
Use converged references.
24. Deliverables
Create docs/LENS-01-03.md.
Provide:

1. Disk-footprint mathematical derivation.
2. Independent converged disk references.
3. Neighbouring-ray and integrated differential validation.
4. Hardware anisotropic filtering experiments.
5. Nonlinear emission-filtering comparison.
6. Disk-edge and branch-discontinuity tests.
7. Disk and sky compositing tests.
8. Native 8K comparisons.
9. Temporal and flicker measurements.
10. Regional capture tool correction.
11. Unresolved-star approximation checks.
12. Performance optimisation experiments.
13. Regression and GPU stability results.
14. Scientific limitations.
15. Recommended production configuration.
16. Remaining I2 acceptance blockers.

Create a compact independent-review ZIP containing the most informative diagnostics, native crops, motion samples and supporting measurements.
Update PROJECT_CONTEXT.md, DECISION_LOG.md and CURRENT_STATE.md as appropriate.
Distinguish independent acceptance decisions from new experimental recommendations.
25. Project philosophy
Quality takes precedence over iteration count.
There are no predetermined stopping rules.
Continue only while experiments deliver meaningful scientific, visual, numerical, architectural or diagnostic progress.
Do not reopen resolved questions without new evidence.
If the disk-plane footprint and remaining compositing problems are satisfactorily resolved, explicitly recommend final I2 acceptance.
Stop for independent review before proceeding to I3 or resuming Phase 6.
```

## 2026-12-09 · RING-01 / 01 — Shadow geometry, higher-order images and photon-ring convergence

- **Received:** 2026-12-09, pasted into the Claude Code session; work on branch `ring-01-iteration-01` from `0fac5dd`.
- **Status:** delivered on 2026-12-09; accepted by the independent review as a scientific and numerical audit (recorded in the RING-01 / 02 brief below, section 1). I3 is not yet complete. See [RING-01-01.md](docs/RING-01-01.md).

```text
RING-01 / Iteration 01 — Shadow geometry, higher-order images and photon-ring convergence
1. Independent review decision
LENS-01 iteration 03 is accepted.
I2 gravitational lensing refinement is complete within the current project scope.
Accepted engineering foundations:

* Existing Schwarzschild RK4 geodesic solver.
* Integrated ray sensitivity and Schwarzschild sky Jacobian.
* Near-critical log-linear sky mapping.
* Point-source stellar integration.
* Event-corrected disk-plane Jacobian.
* Integrated second variation and footprint curvature assessment.
* Lens-aware anisotropic disk sampling.
* Per-tap emission integration.
* Subdivision of strongly nonlinear and disk-edge footprints.
* Corrected regional capture and tiled-control architecture.

The independent reviewer recommends adopting point-strip as the preferred stellar configuration.
Maintain three explicit configurations on D09-S1-R3:

1. Previous reference: lens_footprint=point, lens_disk=off.
2. Economical development configuration: lens_footprint=point-strip, lens_disk=line-emission.
3. Final-quality I2 reference: lens_footprint=point-strip, lens_disk=line-emission-x.

Validate the combined point-strip configurations before promotion, since the principal iteration 03 candidate used point.
Preserve all previous accepted configurations, checkpoints and regression references.
Keep the interactive default unchanged unless explicitly authorized.
2. Record outstanding I2 limitations
Carry forward the following issues:

* Third-order disk images remain unconverged, especially at 1 r_g.
* The third-order reference itself has significant sampling uncertainty.
* Increasing exceptional subdivision does not consistently improve the deepest interior third-order patches.
* Point-star occlusion near sharp disk edges remains approximate.
* Point-strip corrects unresolved radiance statistically rather than reconstructing individual stars.
* Centre-ray frequency shifts are used across mapped footprints.
* The two-pass candidate has a significant performance cost.
* The uniform radial-spread edge approximation is not generally exact for a two-dimensional parallelogram.
* No headset validation has been conducted.

Assign performance optimization primarily to I10, stellar occlusion to I4, and spectral integration to I5.
Investigate third-order image convergence and relevant boundary errors during I3 because they directly affect the photon-ring objective.
Do not reopen accretion disk morphology or broad gravitational-lensing research without specific new evidence.
3. Primary objective
Establish the physical origin, accuracy and numerical convergence of the luminous structures surrounding the black hole shadow.
Determine what the existing renderer actually displays.
Distinguish:

* Event horizon.
* Photon sphere.
* Mathematical critical curve.
* Apparent shadow.
* Direct disk image.
* Higher-order disk images.
* Photon subrings.
* Background stellar images.
* Diffuse lensed sky.
* Bloom and other display-processing effects.

Do not introduce an arbitrary luminous ring at the critical curve.
The objective is accurate and convincing optical structure, not simply a brighter or sharper outline.
4. Scientific reference investigation
Inspect authoritative literature, including the relevant sections of:

* Gralla, Holz and Wald, Black Hole Shadows, Photon Rings, and Lensing Rings (2019).
* Johnson et al., Universal Interferometric Signatures of a Black Hole's Photon Ring (2020).
* Perlick and Tsupko's analytical shadow references.
* Darwin and Bozza's strong-deflection treatments.
* James et al.'s DNGR paper.

Start with references already recorded in PHYSICS.md.
Investigate:

* Image-order conventions.
* Logarithmic strong deflection.
* Exponential narrowing of successive subrings.
* Dependence of ring brightness on the emission model.
* Optically thin versus optically thick emission.
* Finite-distance observers.
* Aberration for radially infalling observers.
* Visibility and interpretation of higher-order images inside the horizon.

Record actual equations and references inspected.
Do not directly apply asymptotic distant-observer results to the infalling observer without deriving or validating the transformation.
Distinguish observational EHT image characteristics from the optical appearance of our fictional accretion disk.
Do not assume that a narrow bright photon ring is universally present for every physically reasonable illumination model.
5. Audit the current ring-generating implementation
Inspect the relevant shader and offline-rendering paths.
Identify every source of light contributing to the apparent ring.
Determine:

* Maximum orbital integration budget.
* Maximum disk crossing count.
* Whether every crossing is evaluated.
* Whether crossing count includes non-emitting regions.
* How image-order labels are assigned.
* Opacity and transmission treatment.
* Contribution of background stars and diffuse sky.
* Existing artistic ring-like additions, if any.
* Bloom's contribution to apparent ring width.
* Numerical termination and fallback behaviour.

Produce a precise account of the existing implementation rather than relying on its documentation alone.
6. Construct an image-order diagnostic mode
Provide non-default rendering modes showing:

* Geometric critical curve.
* Capture and escape classification.
* Direct disk image only.
* Second-order disk contribution only.
* Third-order contribution only.
* Fourth and higher contributions where supported.
* Total disk radiance.
* Background sky only.
* Background point stars only.
* Combined linear HDR radiance.
* Final display output.

Use unambiguous order conventions.
Record both geometric plane crossing index and radiative image order if they are not equivalent.
Allow image orders to be false-coloured for diagnosis.
Clearly label all diagnostic colours.
Do not mix the critical curve overlay with emitted radiance.
7. Validate shadow geometry
Extend the accepted LENS-01/01 validation rather than repeating the entire audit.
Use disk-free, uniform-radiance diagnostic skies.
Compare the apparent boundary against the independently derived finite-distance shadow geometry for:

* Static exterior observers.
* The accepted radially falling observer.
* Photon-sphere crossing.
* Horizon crossing.
* Interior observer states.

Evaluate the full celestial sphere.
Measure angular position and pixel-integrated coverage separately.
A mathematically sharp capture boundary should still produce partially covered output pixels when sampled over a finite footprint.
Investigate whether apparent boundary width originates from:

* Geometric error.
* Finite-pixel coverage.
* Spatial integration.
* Temporal exposure.
* Bloom.
* Luminous structures adjacent to the shadow.

Preserve the established continuity across the horizon.
8. Measure higher-order image geometry
Construct controlled emitting disks and annuli at known radii.
Evaluate:

* Narrow radial rings.
* Uniform opaque emitting annulus.
* Smooth radial radiance profile.
* Azimuthal coordinate markers.
* Localized bright emitting patches.
* Accepted D09 broad emission.
* Accepted D09 intermittent emission.
* Complete D09 material.

For every relevant observer state, measure:

* Angular location of each image order.
* Apparent angular width.
* Radial and tangential magnification.
* Image parity.
* Separation from the critical curve.
* Integrated radiance.
* Contribution to output-pixel brightness.

Compare against independent float64 quadrature and analytically motivated strong-deflection results.
Do not treat the coordinate radius of the photon sphere as the angular position of the photon ring.
9. Establish independent higher-order integration references
This is a central requirement.
The LENS-01/03 reference uses 4096 jittered rays per pixel through the existing GPU solver. Its uncertainty becomes significant in the most difficult third-order patches.
Develop a more trustworthy reference where necessary.
Potential methods:

* Independent float64 disk intersection mapping.
* Adaptive observer-plane subdivision.
* Integration in a logarithmic near-critical coordinate.
* Explicit identification of image-order intervals.
* Event-aware quadrature.
* Analytic strong-deflection approximations validated against numerical reference solutions.

Use complementary methods when possible.
Do not assume that adding more uniformly distributed rays solves a logarithmically compressed structure.
Quantify reference uncertainty.
Separate:

* Geodesic error.
* Intersection-position error.
* Spatial integration error.
* Source texture sampling error.
* Nonlinear emission integration error.

Begin with analytic source functions before evaluating the complete procedural D09 field.
10. Investigate successive subring convergence
Determine how the geometric width and integrated contribution of successive higher-order images change.
For representative source and observer configurations, examine:

* First order.
* Second order.
* Third order.
* Fourth order.
* Higher orders where numerically meaningful.

Evaluate the expected exponential narrowing in applicable regimes.
Do not assume that successive subring brightness or flux follows a universal geometric ratio independent of opacity and emission.
Measure the actual contribution of unresolved orders to output pixels.
Determine whether truncating the image-order calculation is acceptable at 8K angular resolution.
Establish a justified truncation criterion based on omitted radiance or flux, rather than an arbitrary number of crossings.
If the existing renderer already includes all perceptually important contributions, explicitly establish that result.
11. Investigate the LENS-01/03 third-order limitation
Revisit the problematic patches at:

* 60 r_g.
* 14 r_g.
* 5 r_g.
* Photon sphere.
* Horizon.
* 1 r_g interior.

Particularly investigate the non-monotonic convergence at 1 r_g, where reported third-order p95 error was:

* Single pass: 504%.
* 2 × 2 exceptional subdivision: 269%.
* 3 × 3: 229%.
* 4 × 4: 319%.

Determine whether the discrepancy comes from:

* Reference uncertainty.
* Inadequate observer-plane sampling.
* Strongly nonlinear disk footprints.
* Incorrect visibility classification.
* Changes in crossing order.
* Field filtering.
* Edge coverage.
* Frequency-shift variation.
* Near-critical numerical conditioning.
* An interaction of several mechanisms.

Do not dismiss the errors solely because the affected structures occupy a small area.
Measure their actual contribution to the visible ring and its temporal stability.
12. Investigate a dedicated higher-order integration architecture
Only if the diagnostics establish a meaningful limitation, investigate alternatives to general pixel subdivision.
Possible approaches:
A. Existing line-emission-x as the reference control.
B. Higher uniform subdivision as a convergence diagnostic.
C. Adaptive subdivision restricted to the relevant image order.
D. Observer-plane quadrature with boundaries determined by disk crossing events.
E. Logarithmic integration near the critical curve, analogous to the successful LENS-01/02 sky integration.
F. A hybrid analytic/numerical estimate for unresolved higher orders.
These are hypotheses, not mandatory implementations.
Preserve the observer-plane integration measure.
Account for opacity and front-to-back ordering.
Do not sum all geometric disk crossings as independent visible radiative contributions if earlier opaque intersections obscure them.
Do not introduce a generic artificial glow to represent unresolved photon subrings.
13. Correct edge coverage if relevant
The current radial box-coverage approximation uses the full projected radial extent of the footprint.
For a general parallelogram, the projected coordinate is the sum of two uniform variables and is not necessarily uniformly distributed.
Investigate exact coverage for a linearized straight disk edge, using analytic integration or polygon clipping.
Compare against the existing approximation and independently integrated references.
Evaluate the curved-edge approximation separately.
Determine whether exact coverage improves the higher-order image problem enough to justify integration.
Do not change ordinary direct-disk appearance without evidence.
14. Separate geometry from frequency shifts and display processing
Produce controlled ring comparisons with:

* Geometry-only constant radiance.
* Actual D09 emissivity.
* Frequency shifts enabled.
* Frequency shifts disabled.
* Approximate RGB tint enabled and disabled.
* Bloom enabled and disabled.
* Scene-linear radiance.
* Final display transformation.

Measure the apparent width and brightness of each relevant structure at each stage.
Determine which part of the current ring's appearance comes from actual lensed emission and which part comes from display processing.
Do not redesign the spectral pipeline; that belongs to I5.
Do not broadly redesign bloom or cinematic grading; those belong to I6.
Record any demonstrated limitations for those phases.
15. Evaluate resolution dependence
Investigate the ring appearance at:

* 720p perspective.
* 1080p perspective.
* 4K perspective.
* 4K equirectangular.
* 8K equirectangular.
* Higher-resolution regional references where justified.

Use angular units where appropriate.
At 7680 pixels across 360 degrees, the nominal longitude sampling interval is 0.046875 degrees.
Determine which structures are resolved, partially resolved or unresolved.
A subpixel ring can contribute substantial integrated radiance without being spatially resolved.
Do not artificially widen it merely to make it visible.
Preserve physically motivated integrated brightness.
Account for the actual angular footprint of spherical pixels.
16. Observer trajectory and interior appearance
Investigate the ring's evolution along the accepted trajectory.
Include:

* Distant observation at 60 r_g.
* Intermediate approach.
* 14 r_g.
* 5 r_g.
* Photon sphere.
* Event horizon.
* 1.75 r_g.
* 1 r_g.
* Minimum supported interior radius where applicable.

Measure the change in angular size, image-order locations and apparent brightness.
Preserve the validated observer-frame transformation.
Do not introduce an artificial visual transition at the event horizon.
Explicitly document which interior optical features are supported by the chosen spacetime and illumination model.
17. Motion and temporal stability
Generate deterministic 60 FPS comparison sequences using the actual film clock.
Evaluate:

* Approach toward the photon sphere.
* Strong-field ring motion.
* Horizon crossing.
* Interior ring appearance.
* Higher-order image appearance and disappearance.
* Brightness variation of narrow unresolved structures.

Repeat reference-based flicker measurements.
Include masks specifically for:

* Direct disk.
* Higher-order disk images.
* Critical-curve vicinity.
* Background sky.

Distinguish legitimate physical motion and magnification from sampling artefacts.
Measure maximum errors as well as means and percentiles.
Revalidate temporal sampling if the new ring integration materially changes convergence.
Do not assume that the previous 4 → 8 → 16 schedule remains sufficient without relevant evidence.
18. Production performance
Use the economical I2 configuration for routine investigations where appropriate.
Use the quality reference and independently converged references for acceptance comparisons.
The expensive line-emission-x mode currently requires 27.5–39.5 seconds per 8K strong-field output frame.
Do not perform unnecessary full-film renders.
Where a dedicated higher-order integration approach can improve both accuracy and performance, investigate that opportunity.
Preserve the current quality reference even if a faster method is developed.
Do not reduce quality merely to recover earlier rendering times.
Record optimization opportunities for I10.
Retain bounded GPU submissions and the established driver-stability safeguards.
19. Engineering robustness
Retain the per-band synchronization and safe framebuffer binding introduced in iteration 03.
Investigate invalid initialization states where relevant. The regional capture audit found a non-finite construction-frame path at observer radius zero; avoid allowing invalid camera states to enter production rendering.
Record explicit pixel-level finite-value checks for the new ring modes.
Ensure missing statistics are not presented as measured NaN values without explanation.
In particular, the iteration 03 flicker report prints nan for background maxima, while the supplied JSON omits that statistic. Clarify whether it is unmeasured or invalid before drawing conclusions.
Preserve deterministic replay, resumability and spherical seam correctness.
20. Visual review deliverables
Produce:

* Full-frame comparison sheets.
* Native-resolution critical-curve crops.
* Image-order contribution maps.
* Separate sky and disk radiance images.
* Ring-width profiles.
* Angular geometry comparisons.
* Reference error maps.
* Spatial convergence comparisons.
* Bloom-off and bloom-on comparisons.
* Representative interior images.
* Motion comparisons.
* Relevant native 8K spherical crops.

Show the worst-performing patches as well as representative successful ones.
Include both diagnostic and cinematic presentations.
Do not use only magnified, contrast-enhanced diagnostics when demonstrating visual importance.
21. Acceptance criteria
Iteration 01 should establish:

* The actual physical origin of the existing luminous rings.
* Correct distinctions between shadow, critical curve and higher-order images.
* Validated higher-order image geometry.
* Trustworthy references for strongly compressed disk structures.
* The cause and visual significance of the remaining third-order errors.
* The contribution of omitted or unresolved image orders.
* The influence of frequency shifts and display processing.
* Whether a dedicated higher-order integration method is necessary.
* Specific evidence-based recommendations for subsequent refinement.

Do not declare success merely because the ring looks cinematic.
A successful scientific audit may conclude that some existing components already require no change.
22. Scope
Do not introduce Kerr spin.
Do not introduce a new accretion disk morphology.
Do not implement speculative interior visual effects.
Do not perform a broad spectral redesign.
Do not undertake a complete background-universe redesign.
Do not render the final five-minute film.
The current task concerns shadow geometry and the radiative contribution of higher-order optical images.
23. Documentation and regression
Create docs/RING-01-01.md.
Update:

* PROJECT_CONTEXT.md.
* DECISION_LOG.md.
* CURRENT_STATE.md.
* PHYSICS.md.
* BENCHMARKS.md.
* PROJECT_STATUS.md.
* ROADMAP.md.
* Other applicable repository records.

Record the independent acceptance of I2 separately from the new experimental findings.
Preserve all accepted configurations and logical Git checkpoints.
Run complete CPU and GPU regression suites.
Create an independent-review ZIP containing the report, the most informative render comparisons, native crops, quantitative data and motion samples.
24. Project philosophy
Quality takes precedence over iteration count.
There is no predetermined iteration limit.
Every experiment should deliver significant scientific, visual, numerical, architectural or diagnostic progress.
Do not introduce complexity for its own sake.
Do not dismiss an unresolved numerical error without establishing its visual or physical significance.
Do not continue pursuing negligible errors when their irrelevance has been convincingly demonstrated.
Stop for independent review before proceeding to I4 or resuming Phase 6.
```

## 2026-12-09 · RING-01 / 02 — Higher-order radiance integration and convergence

- **Received:** 2026-12-09, pasted into the Claude Code session; work on branch `ring-01-iteration-02` from `7dcd236`.
- **Status:** delivered on 2026-12-09; accepted by the independent review (recorded in the RING-01 / 03 brief below, section 1). I3 remains open. See [RING-01-02.md](docs/RING-01-02.md).

```text
RING-01 / Iteration 02 — Higher-order radiance integration and convergence
1. Independent review decision
RING-01 iteration 01 is accepted as a scientific and numerical audit.
The independent reviewer accepts:

* Existing Schwarzschild shadow geometry.
* Existing geodesic solver.
* Observer-frame transformations.
* Horizon-crossing continuity.
* Physical interpretation of the ring structures.
* Higher-order image geometry.
* Numerically validated asymptotic e^(−π) narrowing.
* Image-order diagnostic infrastructure.
* Combined point-strip configurations.
* Exact straight-edge coverage.
* Existing unrestricted disk crossing evaluation.
* Construction-frame and observer validation corrections.

Preserve all accepted configurations, tools, references and checkpoints.
Adopt the exact inner-edge coverage modes as the preferred developmental configurations, subject to combined regression validation:

* Economical: D09-S1-R3 + point-strip + line-emission-exact.
* Quality reference: D09-S1-R3 + point-strip + line-emission-x-exact.

Keep their non-exact predecessors as regression references.
The interactive default remains unchanged unless explicitly authorized.
I3 is not yet complete.
The independent reviewer disagrees with deferring the unresolved third-order radiance integration entirely to I10.
The reported 59% error at 32 × 32 samples per output pixel establishes improving convergence but does not establish adequate convergence.
The purpose of iteration 02 is to establish trustworthy reference integrals and investigate an accurate higher-order integration method.
Full production optimization may remain deferred to I10.
2. Primary objectives
A. Establish independently validated reference integrals for highly compressed disk images.
B. Correct the significant third-order spatial integration errors.
C. Determine the accuracy requirements and local relevance of fourth and higher orders.
D. Identify the remaining sources of critical-curve sampling instability.
E. Preserve the accepted disk, sky and ordinary ray behaviour.
Do not undertake unrelated visual redesigns.
3. Reference limitations
The previous 64 × 64 jittered references were inadequate for third-order images.
The new anisotropic and balanced dense references are improved but retain substantial uncertainty:

* Uniform emission: up to approximately 3%.
* Full D09 and filament sources: materially larger uncertainty, in some cases 20–40%.
* Differences between anisotropic and balanced references: 8–29%.

These references remain useful diagnostics but should not automatically be treated as numerical ground truth.
Construct a reference whose uncertainty is demonstrably smaller than the errors being measured.
Begin with geometry-only uniform sources and analytically defined emission fields.
Do not optimize the production renderer against a reference that is itself unconverged.
4. Experiment R1 — Adaptive observer-plane integration
Investigate independent adaptive integration over an observer pixel.
Use the LENS-01/01 float64 reference solver where appropriate.
Evaluate:

* Adaptive quadrature.
* Recursive subdivision.
* Anisotropic subdivision along the dominant nonlinear direction.
* Event-aware subdivision near visibility boundaries.
* Deterministic integration rules.

Explicitly investigate whether the estimator can detect very narrow emitting intervals.
Ordinary adaptive integration may miss a narrow feature when all its initial samples fall outside that feature.
Use geometric boundary information or another reliable detection method rather than relying exclusively on sample variance.
Measure reference uncertainty through independently tightened tolerances and complementary integration strategies.
5. Experiment R2 — Boundary-aware image-order integration
Investigate the feasibility of using the geometry established by ring01_geometry.py to locate the contributing angular intervals for each image order.
For fixed orbital-plane angle ψ, disk intersections satisfy:
ρ_k(α, ψ) = R.
Find the relevant roots corresponding to:

* Inner disk boundary.
* Outer disk boundary.
* Outer emission ramp.
* Changes in earlier-intersection visibility.
* Capture and escape boundaries.
* Relevant changes in radiative contribution.

The existing geometry tool already finds image locations for selected disk radii and orders.
Investigate whether this can be extended to identify the actual emitting intervals within an observer pixel.
For each interval:

* Determine its intersection with the output-pixel footprint.
* Integrate the appropriate emitted radiance.
* Preserve the actual observer-plane integration measure.
* Account for earlier opaque or partially covered disk crossings.
* Integrate sky and disk compositing consistently.

Do not assume every geometric crossing produces an independently visible image.
Do not assume that a footprint is linear simply because its geometric boundaries are known.
The initial purpose of this experiment is to establish a trustworthy reference, not necessarily a fast production algorithm.
6. Experiment R3 — Change of integration variable
Where justified, investigate evaluating the narrow angular intervals through a different integration variable.
Potential alternatives:

* Disk intersection radius.
* Logarithmic distance from the critical angle.
* An appropriate conserved quantity.
* A validated strong-deflection coordinate.

For a monotonic branch, an angular integral can be transformed using the appropriate derivative of the inverse mapping.
Account for:

* Jacobian weighting.
* Multiple monotonic branches.
* Observer-plane projection.
* Angular pixel boundaries.
* Orbital-plane orientation.
* Visibility and opacity.
* Frequency-shift treatment.

Do not confuse source-plane area integration with observer-plane pixel integration.
Do not introduce a magnification multiplier for resolved surface radiance.
Validate the transformed integral against an independent calculation.
This is an experimental mathematical approach, not a mandated production implementation.
7. Experiment R4 — κ-adaptive subdivision
Implement or emulate Codex's proposed adaptive subdivision independently of R2 and R3.
Evaluate the existing line-emission-x-exact as the control.
The report shows that third-order footprints have κ of approximately 6–10 at p95, with substantially larger extremes.
Investigate selecting the subdivision count based on:

* Footprint curvature.
* Image order.
* Projected footprint dimensions.
* Visibility changes.
* Estimated integration error.

Include the proposed 16 × 16 per S1 sample as one tested configuration, not a guaranteed sufficient value.
Test additional sample budgets where reference comparisons demonstrate a need.
Investigate anisotropic subdivision because the dominant nonlinearity is frequently aligned with the radial launch angle.
Compare against equivalent isotropic subdivision.
Preserve lens-aware source filtering within valid sub-footprints.
Do not switch to point-like dense sampling merely because the original footprint is nonlinear; iteration 01 established that this converges considerably more slowly in tested cases.
Avoid arbitrary maximum subdivision limits that silently create large numerical errors.
Practical computational caps may exist, but their resulting errors must be measured and documented.
8. Revisit all problematic third-order patches
Required cases:

* 60 r_g.
* 14 r_g.
* 5 r_g.
* Photon-sphere vicinity.
* Horizon.
* 1 r_g.
* Minimum supported interior radius where relevant.

Use the same observer states and source configurations from RING-01/01.
Sources:
A. Uniform opaque disk.
B. Analytic radial gradient.
C. Analytic azimuthal structure.
D. Narrow emitting structures.
E. Accepted broad D09 emission.
F. Accepted intermittent D09 emission.
G. Complete D09 emission.
For the first controlled comparisons, keep frequency factors disabled where necessary to isolate geometry and sampling.
Restore the accepted frequency treatment in separate experiments.
Do not redesign the emission model.
9. Explain the non-monotonic convergence
Iteration 01 reproduced the non-monotonic third-order error at 1 r_g even with uniform emission.
Investigate the precise mechanism using the improved reference.
Determine whether the observed behaviour is attributable to:

* Sampling lattice alignment.
* Inaccurate linear footprint approximation.
* Unresolved visibility intervals.
* Contributions from earlier disk crossings.
* Edge-coverage approximations.
* Reference error.
* Other identified mechanisms.

The report's current explanation is strongly supported but should be made more explicit using geometric interval and per-pixel contribution diagnostics.
Include worst-case pixels.
Show how each candidate converges for those particular pixels rather than only reporting aggregate patch errors.
10. Validate fourth and higher orders
The previous study established that orders ≥ 4 have little total scene luminosity but can change individual pixels substantially.
Do not truncate them on the basis of whole-frame flux alone.
Investigate:

* Per-order integrated flux.
* Local pixel contributions.
* Maximum pixel differences.
* Effective angular widths.
* Visibility intervals.
* Numerical reference uncertainty.
* Contribution to temporal instability.

For sufficiently narrow orders, investigate whether an integrated approximation is defensible.
Any approximation must preserve relevant local brightness and correct visibility.
Do not replace unresolved orders with a decorative luminous outline.
The exact geometric crossing path remains the control.
11. Convergence metrics and acceptance thresholds
Use multiple complementary metrics:

* Absolute scene-linear radiance error.
* Relative error against the patch mean.
* Integrated per-order flux bias.
* Local display-code differences.
* P95, P99 and maximum errors.
* Spatial distribution of error.
* Ring continuity.
* Temporal reference-based flicker.
* Numerical reference uncertainty.

Patch-mean-normalized errors can become very large for sparse luminous structures. Retain these metrics for comparison, but also report absolute errors and perceptually relevant display differences.
Derive proposed numerical tolerances from:

* Reference uncertainty.
* Intended 8K angular resolution.
* Integrated brightness accuracy.
* Display consequences.
* Actual temporal behaviour.

Do not declare convergence merely because increasing the sample count reduces the error.
Show that further reference refinement changes the result by an acceptably small amount.
12. Critical-curve temporal error
Iteration 01 reports residual critical-curve p99.9 flicker of approximately 67–71 display codes in the final configuration.
The report attributes much of this to the moving edge and compressed sky.
Strengthen this diagnosis.
Investigate:

* Uniform-sky geometry-only motion.
* Disk-only motion.
* Diffuse-sky-only motion.
* Point-star-only motion.
* Third-order image contributions.
* Fourth and higher-order contributions.
* Combined scene motion.

Use dynamic or contribution-based masks where appropriate, rather than relying exclusively on the middle frame's classification.
The reference must be sufficiently converged for the feature being measured.
Distinguish the legitimate motion of a sharp boundary from the numerical error in its pixel coverage.
Do not assume that boundary motion itself is an artefact.
Preserve the current temporal schedule initially.
Reassess temporal sampling only where measured spatial corrections make this necessary.
13. Exact edge integration
Adopt the exact trapezoid-CDF inner-edge method after regression validation.
Preserve the prior box-coverage implementation.
Verify:

* Degenerate projected widths.
* Nearly equal widths.
* Extremely anisotropic footprints.
* Correct numerical limits.
* Direct-disk appearance.
* Sky compositing.
* Higher-order disk boundaries.

The exact straight-edge solution does not establish exact integration of curved edges or nonlinear mapped footprints.
Investigate those limitations only where they materially contribute to the remaining higher-order errors.
Do not redesign the accepted soft outer emission ramp without evidence.
14. Candidate selection
Compare independently:

* Existing economical exact-edge configuration.
* Existing final-quality exact-edge configuration.
* κ-adaptive subdivision.
* Anisotropic adaptive subdivision.
* Boundary-aware integration, if feasible.
* Transformed-coordinate integration, if feasible.
* Independently validated reference.

Choose the simplest method that achieves justified numerical and visual accuracy.
If adaptive subdivision solves the problem adequately, retain it.
If boundary-aware or transformed-coordinate integration provides substantially more trustworthy results or better asymptotic behaviour, retain that architecture for further development.
Do not assume that one approach is preferable before evaluating the evidence.
15. Performance and implementation scope
The current final-quality configuration requires approximately 4.2–39.1 seconds per 8K output frame.
Avoid unnecessarily expensive full-frame experiments during reference development.
Use regional crops and targeted ray sets initially.
Produce representative native 8K comparisons once a candidate is sufficiently promising.
A computationally expensive but trustworthy reference is acceptable.
For a production candidate, investigate how exceptional samples can be isolated from ordinary GPU workloads.
Potential architecture:

* Flag relevant image-order samples.
* Classify their required integration budget.
* Group exceptional work by region or complexity.
* Evaluate it through dedicated bounded workloads.
* Composite it consistently into the scene-linear output.

Do not require completion of the full I10 GPU scheduling redesign during this iteration.
However, if the selected accuracy method is impractical in the current second-pass architecture, provide a working reference implementation and a concrete production integration design.
Do not defer the accuracy investigation merely because the current GPU scheduling is inefficient.
16. Visual and motion validation
Generate matched comparisons at representative observer states.
Include:

* Full-frame views.
* Native 8K critical-curve crops.
* Third-order contribution images.
* Fourth and higher-order contribution images.
* Reference error maps.
* Worst-case pixel diagnostics.
* Geometric interval overlays.
* Bloom-on and bloom-off controls.
* Selected actual film-clock motion clips.

Preserve the accepted material and palette.
Do not suppress genuine radiance variation to make the ring look uniform.
Do not artificially widen the subrings.
Distinguish the influence of numerical sampling from bloom and spectral treatment.
17. Documentation corrections
Clarify:

* The distinction between geometric crossing index and radiative image order.
* The conditions under which crossing order corresponds to additional half-orbits.
* The distinction between source orientation or parity and the side of the critical curve occupied by an image.
* The asymptotic nature of e^(−π) geometric narrowing.
* Why geometric narrowing does not establish a universal flux ratio.
* The distinction between evaluating all geometric crossings and accurately integrating all image contributions.

The observer state at 3.1 r_g should be described as the photon-sphere vicinity; the Schwarzschild photon sphere itself is at 3 r_g.
Verify that comparisons use matching actual observer states and not merely matching rounded state labels.
Keep the approximations associated with the interior illumination model explicit.
18. Scientific and visual scope
Preserve:

* Schwarzschild spacetime.
* Existing radial infall trajectory.
* D09 material.
* Accepted geodesic solver.
* Accepted sky model.
* Existing disk clock.
* Existing spectral approximation.
* Existing display curve and bloom settings.

Spectral improvements belong to I5.
Bloom refinement belongs to I6.
Background star catalogue and edge occlusion refinement belong to I4.
General GPU optimization belongs primarily to I10.
Do not introduce Kerr spin, speculative interior structures or artificial photon-ring emission.
19. Regression and robustness
Run complete CPU and GPU regression suites.
Verify:

* All accepted legacy references.
* Previous lens-point configuration.
* Accepted I2 configurations.
* Exact-edge configurations.
* Deterministic frame replay.
* Resumability.
* Seam and pole handling.
* Finite scene-linear accumulation.
* Image-order contribution reconstruction.
* GPU stability.

Retain the construction-frame correction and invalid-observer checks.
Maintain bounded GPU workloads.
Do not change Windows watchdog settings.
20. Deliverables
Create docs/RING-01-02.md.
Include:

1. Reference uncertainty investigation.
2. Independently validated higher-order reference integrals.
3. Adaptive integration experiments.
4. Boundary-aware integration experiments.
5. Transformed-coordinate experiments, if feasible.
6. Comparison with κ-adaptive subdivision.
7. Third-order convergence results.
8. Fourth and higher-order contribution analysis.
9. Worst-case pixel diagnostics.
10. Critical-curve flicker attribution.
11. Exact-edge integration validation.
12. Native 8K visual comparisons.
13. Motion samples.
14. Performance measurements.
15. Recommended accuracy architecture.
16. Production integration requirements.
17. Remaining limitations and their assigned refinement stages.

Create an independent-review ZIP.
Update PROJECT_CONTEXT.md, DECISION_LOG.md and CURRENT_STATE.md as appropriate.
Distinguish prior independent acceptance from new experimental recommendations.
21. Final I3 acceptance criteria
I3 can be closed when:

* Shadow and image-order geometry remain validated.
* Higher-order references have adequately quantified uncertainty.
* A justified integration method has been demonstrated.
* Significant third-order radiance errors are corrected or convincingly bounded.
* Fourth and higher-order contributions are handled appropriately.
* Remaining local errors have a demonstrated cause and quantified visual significance.
* No artificial ring widening or emission is introduced.
* Accepted disk and sky quality is preserved.
* Remaining engineering integration work has a concrete, validated technical foundation.

Full performance optimization need not block I3 if the correct integration method has been demonstrated.
Quality takes precedence over iteration count.
Do not introduce complexity for its own sake.
Do not dismiss meaningful numerical errors simply because they affect a small fraction of the frame.
Stop for independent review before proceeding to I4 or resuming Phase 6.
```

## 2026-12-09 · RING-01 / 03 — High-precision orbit tables and final higher-order integration

- **Received:** 2026-12-09, pasted into the Claude Code session; work on branch `ring-01-iteration-03` from `6987a6b`.
- **Status:** delivered on 2026-12-10; accepted by the independent review (recorded in the SKY-01 / 01 brief below, section 1), which completes I3 within the current scope. See [RING-01-03.md](docs/RING-01-03.md).

```text
RING-01 / Iteration 03 — High-precision orbit tables and final higher-order integration
1. Independent review decision
RING-01 iteration 02 is accepted.
The independent reviewer accepts:

* Boundary-aware reference integration.
* Float64 closed-form Schwarzschild orbit reference.
* Strong-deflection coordinate transformation.
* Geometric detection of potentially unresolved higher-order images.
* Graded spatial integration.
* Exact straight-edge coverage.
* Corrected interpretation of crossing index, image order and asymptotic narrowing.
* Reference-based numerical flicker measurements.
* Combined exact-edge regression validation.

The preferred higher-order development candidate is:

* D09-S1-R3.
* lens_footprint=point-strip.
* lens_disk=line-emission-xg-exact.

Preserve line-emission-xg-fine-exact as a higher-budget control.
Preserve the previous economical and final-exact configurations.
Do not promote the experimental candidate to the interactive default without explicit authorization.
I3 remains open.
The independent reviewer agrees that the remaining float32 geodesic precision limitation warrants a focused follow-up iteration before I3 acceptance.
2. Primary objectives
A. Implement a high-precision orbit-table architecture for exceptional near-critical trajectories.
B. Correct the significant intersection-position errors affecting crossing 4 and higher, and crossing 3 inside the horizon.
C. Establish whether the graded integration method converges once its geometric precision limitation is removed.
D. Validate numerical stability and temporal continuity.
E. Measure the computational benefits and costs of the new architecture.
Do not redesign the ordinary-ray solver, accretion disk, sky catalogue, spectrum or cinematic display.
3. Preserve the independent reference
Retain the RING-01/02 reference architecture:

* Closed-form float64 Schwarzschild orbit solutions.
* Geometric emitting-interval detection.
* Boundary-aware integration.
* Logarithmic near-critical coordinates.
* Per-ray emission evaluation.
* Correct observer-plane integration measure.

The reference must remain independent of the candidate orbit-table interpolation.
Do not modify the reference merely to make a candidate appear more accurate.
Its reported standard-to-fine convergence is strong, but not a certified global mathematical error bound.
For newly introduced extreme cases, verify reference convergence independently.
4. Investigate the orbit-table representation
Implement and evaluate the proposed table:
u(phi, log|alpha − alpha_c|)
Use the existing float64 closed-form orbit calculation from tools/ring02_orbit.py.
Start with the proposed dimensions:

* 512 launch-parameter samples.
* 4096 orbit-angle samples.
* Logarithmic critical-distance domain.
* Sufficient orbit-angle range to cover the relevant crossings.

These are initial experimental values, not mandatory final dimensions.
Investigate:

* Table resolution.
* Uniform versus adaptive spacing along each axis.
* Float32 storage after float64 generation.
* Alternative radial variables where justified.
* Bilinear interpolation.
* Higher-order interpolation, if necessary.
* Additional derivative channels, if justified.
* Memory requirements.

The previous report estimates approximately 0.1 texel intersection accuracy.
Treat this as a hypothesis to validate rather than an established result.
Do not assume that the most accurate table representation is necessarily the largest one.
5. Preserve near-critical coordinate precision
This is critical.
If alpha and alpha_c are first represented in float32 and then subtracted, the resulting cancellation may destroy the accuracy required for higher-order images.
Use critical-relative coordinates consistently.
Investigate:

* Accurate computation of the signed critical distance.
* Representation of the logarithmic coordinate.
* Coordinate generation for graded strips.
* Conversion between observer-frame directions and the critical-relative coordinate.
* Handling of both sides of the critical curve.
* Preservation of subpixel position.
* Behaviour when the nominal launch angle equals the critical angle in float32.

Do not reconstruct an absolute float32 angle and subsequently subtract alpha_c if this loses the relevant information.
Validate the complete coordinate path, not merely table interpolation given ideal inputs.
6. Establish valid orbit domains
The table must not interpolate between physically unrelated or invalid states.
Account for:

* Escaping trajectories.
* Captured trajectories.
* Turning points.
* Horizon crossing.
* Orbit termination.
* Crossings before and after an emitting interval.
* Near-radial degeneracies.
* Non-positive Killing energy in the selected interior model.
* The exact critical trajectory.

Store or derive the appropriate validity information.
Do not interpolate across escape, capture or invalid regions without a justified treatment.
The table should reproduce the same intended exterior-source spacetime model as the accepted reference.
If only the escaping-side table is required for the higher-order disk integration, keep its scope explicit and preserve the ordinary solver for other branches.
7. Validate individual table lookups
Compare against the independent float64 orbit solution for a dense set of launch parameters and orbit angles.
Include:

* All existing film observer states.
* Intermediate observer radii not used to construct the reach table.
* Both ordinary and extreme critical distances.
* Crossings 1 through at least 7 where physically relevant.
* Multiple orbital-plane orientations.
* Radial turning points.
* Disk edges.
* Film end at 0.75 r_g.

Report:

* Absolute error in u.
* Relative error in u.
* Absolute crossing-radius error.
* Crossing-position error in disk texels.
* Crossing classification disagreements.
* Visibility and termination disagreements.
* Worst-error locations.

Evaluate errors at interpolation-cell boundaries and between stored grid points, not merely at the table entries.
Use float64 source calculations as the geometry control.
Separate errors caused by:

* Table discretization.
* Storage precision.
* Interpolation arithmetic.
* Input-coordinate precision.
* Crossing-event reconstruction.

8. Validate footprint derivatives
The existing lens-aware disk integration depends on accurate footprint derivatives.
Investigate how the orbit table supplies:

* Radial launch-parameter derivatives.
* Orbit-angle derivatives.
* Event-corrected disk-plane derivatives.
* Local footprint orientation.
* Major and minor axes.
* Relevant curvature or nonlinearity estimates.

Compare:

* Finite differences of the interpolated table.
* Interpolation of independently calculated derivatives.
* Other justified approaches.

A small position error does not guarantee a small derivative error.
In particular, piecewise-linear interpolation can produce derivative discontinuities at cell boundaries.
Measure the impact on anisotropic filtering, edge coverage and temporal stability.
Avoid introducing additional channels unless they provide a demonstrated benefit.
9. Implement hybrid geometry evaluation
Retain the accepted float32 RK4 solver for ordinary rays.
Implement an optional hybrid candidate that uses the high-precision table where justified.
Compare at least:

* H0: existing graded configuration with RK4.
* H1: table geometry for crossings 4 and higher.
* H2: H1 plus crossing 3 inside the horizon.
* H3: all relevant crossings of a flagged graded sample evaluated through one consistent table orbit.

H3 is worth investigating because mixing crossing positions from two numerical orbit representations could produce subtle visibility or ordering inconsistencies.
Do not assume that H3 is necessary.
Select the simplest architecture that preserves accuracy, consistent crossing order and opacity.
Avoid tracing a complete expensive RK4 orbit if the validated table can provide all required geometric information.
Maintain exact front-to-back compositing.
Do not sum higher-order contributions that should be obscured by earlier intersections.
10. Revalidate the graded integration
Once the high-precision geometry is implemented, repeat the RING-01/02 convergence experiments.
Compare:

* Standard graded with RK4.
* Fine graded with RK4.
* Standard graded with table geometry.
* Fine graded with table geometry.
* Additional justified sampling budgets.
* Boundary-aware float64 reference.

Test the existing problematic observer states:

* 60 r_g.
* 14 r_g.
* 5 r_g.
* Photon-sphere vicinity.
* Horizon.
* 1 r_g.
* Film end.

Use uniform sources, analytic structures, narrow filaments and complete D09 emission.
Separate geometry-only tests from frequency-enabled tests.
Do not attribute every residual error to geodesic precision.
At 60 r_g, the earlier experiments also identified insufficient tangential sampling of the textured field. Investigate that independently.
11. Validate the minimum critical-distance cutoff
The current graded method begins its geometric spacing at a finite minimum critical distance.
An accurate orbit table may extend substantially closer to the critical curve than the integration scheme samples.
Investigate:

* The actual minimum critical distance reached by the production graded integrator.
* The contributions of crossing 5, 6, 7 and higher.
* The effect of decreasing the cutoff.
* Whether the omitted intervals have measurable radiance.
* Whether more logarithmic strata are necessary.
* Whether a justified remainder bound can be established.

The table's domain alone does not establish integration completeness.
Do not introduce an arbitrary unresolved-ring glow.
Any omitted contribution must be justified through measured or mathematically supported local radiance bounds.
Preserve the distinction between geometric narrowing and flux ratios.
12. Geometric detection robustness
Validate the existing reach table across the complete supported observer-radius interval.
The current table is interpolated with a 10% margin and is specific to the 6–18 r_g disk.
Investigate:

* Intermediate observer states.
* Orbital-plane orientations.
* Maximum actual reach.
* The conservativeness of the interpolation margin.
* Pixel orientation.
* Perspective projection.
* Equirectangular projection.
* Seam and pole regions.
* Partially covered footprints.

Verify that all materially contributing higher-order regions are flagged.
The first-pass detection problem must not reappear between sampled observer states.
Document the conditions requiring reach-table regeneration.
13. Validate sky and disk compositing
The graded implementation integrates the lens-aware sky over the parent footprint and weights it using the sub-samples' transmission.
This remains an approximation when sky radiance and disk transmission are correlated across the footprint.
Preserve the accepted sky architecture, but check whether the new table geometry introduces meaningful changes in:

* Disk-edge occlusion.
* Shadow-edge coverage.
* Transmission.
* Partial visibility.
* Sky leakage.
* Combined scene radiance.

Do not broadly redesign the star catalogue or diffuse sky.
Full sky integration improvements remain assigned to I4.
14. Table generation and reuse
Measure the actual cost of generating the proposed orbit table.
The previous report estimates roughly one second per observer state.
Measure separately:

* CPU float64 calculation.
* Conversion to the GPU representation.
* Upload cost.
* Texture allocation.
* Lookup cost.
* Derivative calculation.
* Total output frame rendering time.

Investigate whether table generation can be reduced through:

* Vectorized calculation.
* Reuse of invariant mathematical quantities.
* Efficient closed-form evaluation.
* Smaller validated tables.
* Interpolation between neighbouring observer states.
* Other justified mathematical representations.

Do not assume neighbouring observer states can share a table without introducing measurable error.
The near-critical geometry is sensitive to both observer radius and launch-angle mapping.
If temporal table interpolation is investigated, compare against independently generated tables at the actual subframe states.
Validate deterministic replay and resume functionality.
Cache keys must include all state and configuration quantities that materially affect the table.
15. Accuracy and performance trade-offs
Benchmark the candidate on the RTX 3050.
Compare the existing RK4 graded path and the table-based candidate at:

* 1080p.
* Native 8K equirectangular.
* Ordinary 4-temporal-sample passages.
* Strong-field 16-temporal-sample passages.

Report:

* CPU table construction time.
* GPU upload time.
* Geodesic evaluation time.
* Disk sampling time.
* Exceptional-pass time.
* Total frame rendering time.
* GPU and system memory.
* Sustained stability.

Do not exclude table generation from end-to-end benchmarks.
A significant performance improvement would be valuable, but it is not a substitute for accuracy.
The full compacted GPU workload scheduling redesign remains primarily assigned to I10.
If the new representation naturally eliminates redundant work, implement and measure that benefit.
16. Native 8K acceptance
Repeat the RING-01/02 native equirectangular reference comparisons.
Include:

* 14 r_g.
* Photon-sphere vicinity.
* Horizon.
* 1 r_g.
* Film end where feasible.

Measure:

* P95 and P99 relative pixel errors.
* Maximum display-code errors.
* Per-crossing flux bias.
* Crop flux bias.
* Missing-image pixels.
* Intersection-position accuracy.
* Worst-case image-order contributions.

Use additional regions if the previous equatorial crops do not cover the worst table-interpolation cases.
Adopt the proposed RING-01/02 targets as initial numerical objectives:

* Display error no greater than 4 codes per pixel, with p99 no greater than 1 code.
* Crossing-3 relative pixel error no greater than 5% at p95.
* Crossing-3 patch flux within 2%.
* Crossing-4 patch flux within 10%.
* Maximum reference-based numerical frame-to-frame error no greater than 4 codes.

These are proposed engineering targets, not universal perceptual thresholds.
If any target is missed, establish its cause and perceptual significance.
Do not manipulate masks or normalize errors differently merely to pass a threshold.
17. Temporal validation
Use the actual film clock.
Repeat the exact per-frame reference strip tests.
Include:

* Shadow-edge-only.
* Uniform disk.
* Full D09.
* Crossing 3.
* Crossing 4.
* Crossing 5 and higher.

Investigate:

* Table interpolation discontinuities.
* Changes between RK4 and table evaluation.
* Changes between generated observer-state tables.
* Graded-band transitions.
* Derivative discontinuities.
* Higher-order image popping.
* Residual numerical flicker.

Preserve legitimate physical motion.
Revalidate the existing temporal sample schedule at the corrected worst-case regions.
Do not assume that eliminating spatial errors automatically establishes temporal convergence.
Generate representative comparison clips where computationally practical.
A complete film render is not required.
18. Scientific scope
Preserve:

* Schwarzschild spacetime.
* Accepted observer trajectory.
* D09 accretion material.
* Existing opacity model.
* Existing shared disk clock.
* Existing approximate frequency transformation.
* Existing cinematic palette and display.
* Existing bloom settings.

Do not introduce Kerr spin, retarded-time rendering, new plasma morphology or speculative interior visual effects.
The table is a numerical representation of the existing geodesic model, not a new physical approximation unless specifically documented.
I4 retains responsibility for sky and stellar catalogue refinement.
I5 retains responsibility for spectral treatment.
I6 retains responsibility for bloom and cinematic presentation.
I10 retains responsibility for broader performance optimization.
19. Regression and robustness
Run complete CPU and OpenGL regression suites.
Verify:

* Nine legacy presets remain pixel-identical.
* D09 production references remain unchanged.
* Accepted I2 references remain reproducible.
* Existing exact-edge configurations remain reproducible.
* Existing graded configurations remain reproducible when the table is disabled.
* Deterministic table generation.
* Independent frame rendering.
* Resume functionality.
* Seam and pole handling.
* Finite scene-linear radiance.
* Correct image-order contribution reconstruction.
* Invalid-observer rejection.
* Bounded GPU workloads.

Do not modify Windows watchdog settings.
Preserve logical Git checkpoints.
20. Deliverables
Create docs/RING-01-03.md and an independent-review ZIP.
Include:

1. Table representation and mathematical derivation.
2. Critical-relative coordinate precision validation.
3. Orbit-domain and termination handling.
4. Independent interpolation-error measurements.
5. Crossing-position validation.
6. Footprint derivative validation.
7. Hybrid architecture comparisons.
8. Graded integration convergence.
9. Critical-distance cutoff analysis.
10. Higher-order contribution measurements.
11. Geometric detection validation.
12. Native 8K comparisons.
13. Temporal reference-based error measurements.
14. Representative motion comparisons.
15. Complete performance breakdown.
16. Regression and stability results.
17. Remaining scientific and numerical limitations.
18. Recommended development and quality configurations.

Update PROJECT_CONTEXT.md, DECISION_LOG.md and CURRENT_STATE.md.
Record independent acceptance decisions separately from experimental recommendations.
21. Final I3 acceptance criteria
I3 should be closed when:

* Shadow and higher-order image geometry remain validated.
* Significant missing-image errors are corrected.
* The extreme-trajectory precision limitation is corrected or convincingly bounded.
* The selected graded integration demonstrates justified numerical convergence.
* Locally significant crossing-4 and higher contributions are retained.
* Remaining errors have established causes and quantified visual significance.
* Temporal stability is sufficiently demonstrated for the tested cases.
* No decorative or artificial photon-ring emission is introduced.
* Accepted disk and sky quality is preserved.
* The production integration architecture is functional and reproducible.

Full GPU scheduling optimization need not block I3.
However, do not defer unresolved accuracy problems solely because their eventual implementation might also improve performance.
Quality takes precedence over iteration count.
There is no predetermined iteration limit.
Do not continue experiments that cannot deliver meaningful progress.
Stop for independent review before proceeding to I4 or resuming Phase 6.
```

## 2026-12-10 · SKY-01 / 01 — Astronomical background universe, stellar populations and extended sources

- **Received:** 2026-12-10, pasted into the Claude Code session; work on branch `sky-01-iteration-01` from `d0bc072`.
- **Status:** delivered on 2026-12-10; accepted by the independent review (recorded in the SKY-01 / 02 brief below, section 1). I4 remains open. See [SKY-01-01.md](docs/SKY-01-01.md).

```text
SKY-01 / Iteration 01 — Astronomical background universe, stellar populations and extended sources
1. Independent review decision
RING-01 iteration 03 is accepted.
I3 — Shadow and photon ring — is complete within the current project scope, with explicitly documented residual limitations.
Accepted:

* Float64 closed-form Schwarzschild orbit geometry.
* Split plain/sheared orbit-table representation.
* Critical-relative coordinates.
* H3 consistent evaluation of escaping graded orbits.
* Geometric detection of unresolved higher-order images.
* Graded radiance integration.
* Third- and fourth-crossing integration.
* Reference-based temporal stability in the tested composite scenes.

Preferred configurations, on D09-S1-R3 + point-strip:

* Economical experiments: line-emission-exact.
* Development: line-emission-xgt-exact.
* Quality reference: line-emission-xgt-qq-exact.

Preserve all previous configurations and independent numerical references.
The quality reference is not yet the final production configuration.
Keep the interactive default unchanged.
2. Record outstanding limitations
Carry forward:

* Native 8K crossing-5+ per-pixel errors remain 44–101% at p95 in the final-quality candidate.
* The film-end crossing-5+ excess is approximately 20%, representing 0.002% of the tested crop's light and at most 1.4 display codes.
* The discrepancy between the harness and production renderer remains unexplained.
* Distant tangential sampling remains imperfect.
* The second-derivative channel is unreliable in some extreme crossings.
* Ordinary primary and secondary disk-edge errors outside the graded band reach 5–25 codes.
* The complete film's temporal convergence has not been established.
* No new orbit-table motion clip was supplied.
* Final headset validation remains pending.

The crossing-5+ discrepancy must remain an open engineering issue.
Preserve a reproducible failing case for I10, including the production and harness configurations, reference data, actual observer state and affected pixels.
Revalidate its significance after I5 and before final scientific acceptance.
Do not initiate another broad photon-ring refinement iteration.
3. Begin I4 — Background universe
The objective is to create a convincing astronomical environment for a full-sphere VR experience.
The background should provide:

* Credible astronomical appearance.
* Natural variation in stellar brightness, colour and density.
* Coherent extended astronomical structures.
* Recognisable celestial landmarks.
* Physically motivated gravitational lensing.
* Stable unresolved stellar images.
* Correct spherical projection.
* Convincing scale and isolation.
* Compatibility with future spectral rendering.

The universe must not merely look like a procedural noise texture populated with uniformly distributed stars.
Do not use AI-generated video or AI-generated astronomical imagery as the primary implementation.
Continue with procedural, code-driven rendering and appropriately licensed astronomical data where justified.
4. Audit the existing background architecture
Inspect all relevant implementation and documentation, including:

* cosmic_engine/shaders/universe.glsl.
* Star generation and catalogue logic.
* Star-cell traversal.
* Star radiance and colour.
* Existing diffuse sky and galactic structures.
* sample_universe().
* point and point-strip lens modes.
* Near-critical logarithmic sky integration.
* Seed-specific radiance calibration.
* Unresolved mean-radiance remainder.
* Existing frequency transformations.
* Disk transmission and sky compositing.
* Offline spatial and temporal accumulation.

Document the actual implementation.
Determine:

* How many stars exist effectively.
* Their angular distribution.
* Their brightness distribution.
* Their colour distribution.
* Their apparent rendering widths.
* Whether their radiance is normalized.
* The origin and scale of diffuse structures.
* Whether the universe changes with observer translation.
* Which quantities represent physical models and which are artistic approximations.

Generate diagnostic outputs of each component independently.
5. Research astronomical reference models
Investigate authoritative astronomical references and appropriate public datasets.
Relevant subjects include:

* Stellar apparent magnitude.
* Stellar colour and effective temperature.
* Observed stellar number counts.
* Galactic structure.
* Stellar population distributions.
* The Milky Way's diffuse appearance and dust lanes.
* Extended astronomical source distributions.
* Point-source image formation.
* Astronomical sky maps.

Investigate appropriate resources from Gaia, ESA, NASA, ESO and other authoritative astronomical archives where relevant.
Record actual sources, dataset limitations, licences and attribution requirements.
Do not assume every astronomical image or survey is unrestricted for commercial YouTube use.
Distinguish scientific reference data from artistic visual reference material.
Do not imply that our fictional black hole has a known actual position in the Milky Way.
6. Define the fictional astronomical environment
Investigate what background environment is appropriate for the current black hole scenario.
The mass and observer trajectory may affect what constitutes a credible environment.
Compare plausible environments rather than assuming a specific real celestial location.
Possible directions:
A. A relatively sparse stellar environment.
B. A galaxy-associated sky with a recognisable galactic plane.
C. A more distant extragalactic environment where extended sources contribute.
D. A scientifically motivated fictional sky using procedural astronomical populations.
These are research and visual-design alternatives, not mandatory final settings.
Identify implications for the perceived scale of the black hole and the visual journey.
Avoid making unsupported claims about the black hole's location or surrounding astrophysical population.
Provide a recommended environment and rationale.
7. Establish background visual references
Generate matched references and comparison sheets for:

* Ordinary unobstructed sky.
* Dense stellar regions.
* Sparse stellar regions.
* Galactic plane.
* Dark dust structures.
* Bright and faint stellar populations.
* Extended celestial objects.
* Regions containing only diffuse emission.

Identify visual characteristics worth reproducing.
Avoid:

* Excessive saturation.
* Uniformly bright stars.
* Dense colourful nebulae everywhere.
* Obvious procedural repetition.
* Artificial star streaks.
* Decorative objects that undermine astronomical scale.
* Backgrounds that compete excessively with the accretion disk.

The goal is a cinematic but credible astronomical environment.
8. Experiment S0 — Existing sky control
Preserve the current production background exactly.
Use it as the primary visual and numerical reference.
Retain:

* Its procedural seed.
* Existing source radiance calibration.
* point-strip integration.
* Current diffuse background.
* Existing frequency treatment.

Do not change the accepted D09 accretion disk during background experiments.
Initially disable spectral tint and frequency factors where necessary to evaluate the intrinsic background.
Restore them in separate combined tests.
9. Experiment S1 — Improved stellar population
Investigate a more credible distribution of apparent stellar brightness.
The astronomical magnitude relation is:
F2/F1 = 10^(-0.4(m2-m1))
Use this or an appropriately justified equivalent to construct brightness distributions.
Do not assume that all stars have equal intrinsic luminosity or distance.
Distinguish:

* Apparent magnitude.
* Absolute magnitude.
* Physical source flux.
* Displayed brightness.
* Artificial point-spread width.

Investigate the relationship between star counts and apparent magnitude.
Compare the existing distribution against scientifically motivated alternatives.
Preserve deterministic generation and stable stellar identity.
Ensure increasing resolution does not randomly change which stars exist.
10. Experiment S2 — Stellar colours
Investigate physically motivated stellar colour distributions.
Use appropriate stellar temperature or colour-index distributions.
Do not assign arbitrary highly saturated colours to every star.
Distinguish the intrinsic rest-frame stellar appearance from its relativistically shifted appearance.
Full spectral transport belongs to I5.
Nevertheless, design the source representation so that future spectral rendering can use it.
Potential source parameters:

* Apparent flux.
* Effective temperature or representative spectral class.
* Source direction.
* Relevant extinction parameters.

Avoid a representation that permanently collapses all source information into arbitrary RGB values.
If RGB is used for now, document its limitations and preserve underlying physical parameters where practical.
11. Experiment S3 — Large-scale stellar density
Investigate nonuniform stellar distributions.
Compare:

* Uniform spherical distribution.
* Galactic-plane concentration.
* Multiple stellar population components.
* Spatially correlated distributions.
* Density modulation associated with dust or other justified astronomical structure.

The distribution must remain coherent over the complete celestial sphere.
Avoid dependence on the camera's current orientation.
Do not regenerate stars as the observer turns.
Investigate spherical catalogue structures, equal-area distributions and spatial indexing where appropriate.
Measure angular density statistics and identify any visible grid or cell artifacts.
12. Experiment S4 — Diffuse galactic background
Investigate a coherent extended diffuse background that provides natural large-scale landmarks.
Possible approaches:

* Procedural galactic emission.
* Multi-scale diffuse stellar light.
* Dust-lane modulation.
* Properly licensed astronomical sky maps.
* Hybrid procedural and data-driven representations.

Compare independently.
Preserve genuinely dark regions.
Ensure the diffuse component does not double-count light already represented by individually resolved stars.
Investigate consistency between the faint-star population and the diffuse unresolved component.
Avoid ordinary screen-space noise that changes when the camera rotates.
Use a spherical radiance representation compatible with the accepted lens mapping.
13. Experiment S5 — Extended astronomical sources
Investigate a small number of physically and visually plausible extended sources.
Examples might include distant galaxies or diffuse astronomical structures.
Do not assume every such source belongs in the selected environment.
Extended sources must be integrated as extended radiance fields, not as artificially stretched point stars.
Investigate:

* Surface-brightness profiles.
* Angular dimensions.
* Morphology.
* Orientation.
* Spectral parameters for future I5 use.
* Coherent lens distortion.
* Multiple-image appearance.

The objective is to provide identifiable astronomical landmarks that demonstrate gravitational lensing.
Do not populate the sky with oversized decorative galaxies.
14. Investigate procedural versus data-driven catalogues
Compare practical alternatives:
A. Entirely procedural deterministic catalogue.
B. Procedural catalogue calibrated against astronomical distributions.
C. Actual astronomical catalogue with controlled orientation.
D. Hybrid catalogue with procedural faint-source completion.
Consider:

* Scientific credibility.
* Visual quality.
* Data availability.
* Catalogue completeness.
* Licence and attribution.
* Memory.
* GPU lookup performance.
* Determinism.
* Support for future spectral modelling.
* Suitability for a fictional observer location.

Do not adopt a real catalogue simply because it contains more stars.
Determine which approach best serves the current experience.
If a real Earth-observed catalogue is used, do not misrepresent it as the exact sky around an unrelated fictional black hole.
15. Preserve point-star flux correctness
The accepted point-strip implementation substantially improved unresolved stellar flux stability.
Any new stellar distribution must preserve those properties.
Revalidate:

* Integrated flux.
* Image centroid.
* Subpixel brightness stability.
* Multiple-image consistency.
* Stellar identity.
* Caustic magnification.
* Near-critical integration.
* Seam and pole behaviour.
* Mean radiance of unresolved contributions.

The current mean-radiance constants depend on calibrated seeds.
A nonuniform catalogue may require spatially varying unresolved-radiance statistics.
Do not reuse uniform seed-specific constants where they are no longer valid.
Investigate whether the current star-cell traversal remains appropriate for the new distribution.
Preserve the accepted point-strip implementation as a reference.
16. Point-spread function and visibility
Investigate how unresolved stars should appear at different output resolutions.
Distinguish:

* Physical angular source extent.
* Optical or artistic point-spread function.
* Pixel integration.
* Display resolution.
* Bloom.
* Video encoding.
* Headset presentation.

Do not enlarge stars merely to ensure visibility without preserving their integrated flux.
Evaluate bright-star profiles, faint-star visibility and small-source stability.
The point-spread function may legitimately depend on the intended presentation.
Record the distinction between physical source radiance and display response.
Full cinematic bloom refinement belongs to I6.
17. Correct sky and disk compositing
Investigate the outstanding centre-footprint transmission approximation.
Currently, the lens-aware sky is integrated over a parent footprint and weighted by transmission estimated from disk sub-samples.
This can be inaccurate when stellar radiance and disk transmission vary together within a pixel.
Construct controlled tests with:

* A single bright star crossing a disk edge.
* A dense star field behind an opaque disk.
* A diffuse source behind the inner disk boundary.
* A source partially obscured by higher-order disk images.
* Stars near the critical curve.
* Stars inside the soft outer emission ramp.

Compare against independent per-ray or boundary-aware compositing references.
Measure:

* Light leakage.
* Missing stellar flux.
* Incorrect occultation.
* Partial pixel coverage.
* Temporal stability.

Correct meaningful defects without redesigning the accepted disk opacity model.
Preserve physical front-to-back ordering.
Do not treat the product of separately averaged sky radiance and transmission as universally equivalent to their correctly integrated product.
18. Background representation and spatial scale
Document whether the background is treated as a celestial sphere at infinity.
That approximation is likely appropriate for distant astronomical sources over the current trajectory.
However, it does not provide physical translation parallax for nearby objects.
If nearby sources are introduced, investigate their distances and geometry separately.
Do not use exaggerated background parallax merely to create a sense of forward motion.
The existing gravitational lensing and aberration should provide meaningful optical evidence of the observer's motion.
Preserve compatibility with future stereoscopic rendering without inventing artificial depth for an effectively infinite source sphere.
19. Controlled lensing experiments
Evaluate the candidate background in:

* Ordinary weak-field regions.
* Distant black hole view.
* Intermediate approach.
* Close approach.
* Strong-field region.
* Photon-sphere vicinity.
* Horizon crossing.
* Interior observer states.
* Forward, lateral and rear-facing directions.

Include controlled scenes showing:

* Individually identifiable stars.
* Multiple images of a selected star.
* Extended astronomical structures.
* A coherent large-scale galactic landmark.
* Geometry-only lensing.
* Lensing with existing frequency shifts.

Do not redesign the accepted geodesic solver or orbit table.
Preserve legitimate strong-field image distortion.
Investigate how the extended structures communicate the optical effects to the viewer.
20. Full-sphere VR assessment
Generate equirectangular outputs and perspective crops from arbitrary directions.
Evaluate:

* Spherical continuity.
* Seam wrapping.
* Pole behaviour.
* Star density at different latitudes.
* Large-scale structural continuity.
* Camera orientation independence.
* Perceived visual repetition.
* Background stability during observer motion.
* Compatibility with future headset evaluation.

Do not assess the universe exclusively through forward-facing black hole screenshots.
The entire celestial sphere is part of the experience.
21. Performance-aware experiment design
The RING-01/03 final-quality renderer currently requires up to approximately 658 seconds per 8K frame including initial table construction.
Do not render every background experiment with that configuration.
Use a hierarchy:

1. Background-only diagnostic modes.
2. Ordinary perspective renders.
3. Economical combined configurations.
4. Development orbit-table configuration for selected strong-field tests.
5. Final-quality configuration for necessary acceptance comparisons.

Where disk integration is irrelevant to the experiment, disable it explicitly.
Use native 8K regional crops rather than unnecessary full-frame renders.
Preserve all accepted quality references.
Measure background catalogue generation, memory, lookup cost and rendering cost independently where practical.
Do not perform the full I10 scheduling redesign during this iteration.
Record opportunities for:

* GPU workload compaction.
* CPU/GPU pipeline overlap.
* More efficient source indexing.
* Adaptive sampling.
* Quality-preserving filtering.

22. Scientific and visual scope
Preserve:

* Schwarzschild spacetime.
* Existing observer trajectory.
* Accepted geodesic solver and orbit table.
* D09 material and plasma structure.
* Existing disk clock.
* Accepted higher-order image integration.
* Existing frequency-shift approximation during controlled comparisons.

Do not introduce:

* Kerr spin.
* New disk morphology.
* Retarded emission time.
* Speculative interior structures.
* Arbitrary glowing photon rings.
* A complete spectral redesign.
* A broad cinematic post-processing redesign.

The blue interior band's spectral appearance remains assigned to I5.
Do not remove physically motivated frequency effects merely because they look unusual.
23. Acceptance criteria
A successful background candidate should demonstrate:

* A meaningful visual improvement over the existing sky.
* Credible stellar brightness and colour distributions.
* Coherent large-scale celestial structure.
* Deterministic source identities.
* Preservation of point-star flux.
* Correct extended-source radiance.
* Correct gravitational lensing.
* Stable unresolved sources.
* No obvious procedural grids or repetition.
* Correct spherical seams and poles.
* Appropriate disk occultation.
* Compatibility with future spectral rendering.
* Documented source licences where applicable.
* Practical memory and rendering requirements.

Do not declare success merely because the sky contains more stars, more colours or more visual complexity.
The background must serve the experience.
24. Regression and engineering robustness
Run complete CPU and GPU regression suites.
Preserve:

* Nine legacy presets.
* D09 accepted references.
* Accepted lens configurations.
* RING-01/03 orbit-table modes.
* Independent reference tools.
* Existing image-order diagnostics.
* Deterministic replay.
* Resumability.
* Finite-value checks.
* GPU workload safeguards.

Pay particular attention to texture-unit allocation.
RING-01/03 identified an orbit-table binding conflict with the D09 textures. The corrected allocation must remain protected if new catalogue or background textures are introduced.
Do not silently exceed supported texture units or GPU memory.
25. Deliverables
Create docs/SKY-01-01.md.
Include:

1. Existing background architecture audit.
2. Astronomical research and references.
3. Proposed astronomical environment.
4. Stellar population experiments.
5. Brightness and colour distribution studies.
6. Large-scale density experiments.
7. Diffuse galactic background experiments.
8. Extended-source experiments.
9. Procedural versus data-driven comparison.
10. Point-star flux validation.
11. Disk occultation diagnostics.
12. Full-sphere visual comparisons.
13. Representative gravitationally lensed views.
14. Native-resolution crops.
15. Motion samples where practical.
16. Performance and memory measurements.
17. Scientific and artistic limitations.
18. Recommended development direction.

Create a compact independent-review ZIP with the most informative evidence.
Update PROJECT_CONTEXT.md, DECISION_LOG.md, CURRENT_STATE.md, PHYSICS.md and other applicable project documentation.
26. Project philosophy
Quality takes precedence over iteration count.
There is no arbitrary iteration limit.
Every iteration must deliver significant scientific, visual, architectural, numerical or diagnostic progress.
Do not revisit resolved questions without new evidence.
Do not introduce complexity for its own sake.
The background universe should be designed with the final VR experience in mind, rather than optimised exclusively for attractive still images.
Stop for independent review before proceeding to I5 or resuming Phase 6.
```

## 2026-12-10 · SKY-01 / 02 — Astronomical visual identity, extended landmarks and stellar integration

- **Received:** 2026-12-10, pasted into the Claude Code session; work on branch `sky-01-iteration-02` from `6dafdee`.
- **Status:** delivered on 2026-12-10; accepted by the independent review (recorded in the SKY-01 / 03 brief below, section 1). I4 remains open. See [SKY-01-02.md](docs/SKY-01-02.md).

```text
SKY-01 / Iteration 02 — Astronomical visual identity, extended landmarks and stellar integration
1. Independent review decision
SKY-01 iteration 01 is accepted.
The independent reviewer approves adopting SKY-01 as the developmental background universe.
Accepted foundations:

* Fictional disk-galaxy environment.
* Scientifically motivated procedural stellar populations.
* Twelve approximate stellar population types.
* Magnitude, temperature, distance and extinction representation.
* Thin disk, thick disk, halo and bulge.
* Clumpy interstellar dust.
* Direction-dependent celestial sphere.
* Equi-angular cube indexing.
* Spatially varying unresolved stellar radiance.
* Flux-normalised stellar kernels.
* Existing gravitational lens mapping.
* Extended radiance-field representation.
* Texture-unit allocation and regression safeguards.

Preserve S0 as the original reference.
Preserve SKY-01/01 as an explicit reproducible baseline before implementing new candidates.
Keep the interactive default unchanged.
I4 remains open.
2. Independent visual findings
The reviewer inspected the supplied comparison sheets, native 8K crops, individual perspective renders and both decoded motion clips.
The principal findings:

* SKY-01 is substantially more astronomically convincing than S0.
* The native 8K lensed stellar arcs are a particularly successful improvement.
* S0's lattice-axis artefacts are unacceptable for full-sphere VR.
* SKY-01's galactic band has insufficient visual presence at the current presentation settings.
* The stellar field lacks a sufficiently pronounced hierarchy between bright and faint stars in several cinematic views.
* The neighbouring galaxy appears primarily as a faint smooth elliptical glow, even in its magnified 8x exposure diagnostic.
* The neighbouring galaxy does not yet provide the intended recognisable optical landmark.
* The rear-facing motion sample is extremely dark in both configurations.
* The existing frequency-shift approximation contributes to this darkness and must not be arbitrarily overridden.
* The accepted accretion disk appearance is preserved.

Both motion clips decoded successfully: 180 frames each at 60 FPS.
The independent reviewer measured approximately 93.1% and 91.1% of the first decoded rear-facing frame's pixels at grayscale codes 0–2, for S0 and SKY-01 respectively.
In the top fifth of the first forward-facing comparison frame, SKY-01 had greater mean grayscale brightness but weaker high-percentile bright-star peaks. The presentation problem is therefore not necessarily solved by globally increasing exposure.
3. Primary objectives
A. Establish a visually compelling astronomical background without compromising its scientific foundation.
B. Improve the recognisability of the neighbouring galaxy.
C. Develop a stronger natural hierarchy of stellar brightness and visual structure.
D. Correct or bound inconsistencies in resolved/unresolved radiance accounting.
E. Investigate individually significant stars in strongly lensed footprints.
F. Resolve the outstanding isolated-star flux and orientation-invariance discrepancies.
G. Determine whether targeted sky/disk occultation correction is necessary.
Do not redesign the entire astronomical population unless the experiments establish a specific defect.
4. Preserve the accepted control
Create an explicit SKY-01/01 control.
Record:

* Population seed.
* Model parameters.
* Generated catalogue.
* Resolved and unresolved maps.
* Extended-source parameters.
* Presentation scale.
* PSF.
* Renderer configuration.
* Numerical and visual references.

All candidates must be compared against matched controls.
Preserve the accepted D09 material and RING-01/03 geometry.
5. Preliminary exposure and PSF experiments
Final cinematic grading belongs to I6.
However, preliminary presentation experiments are necessary now to determine whether the astronomical environment itself is visually suitable.
Compare SKY-01/01 against controlled variants of:

* Exposure.
* Background-to-disk radiance scale.
* Flux-preserving stellar PSF.
* Bright-star presentation.
* Display highlight compression.
* Diffuse background contrast.

Investigate exposure offsets such as 0, +1, +2 and +3 EV where useful.
Distinguish:

* Changes to the intrinsic scene radiance.
* Changes to the overall observer exposure.
* Changes to the stellar point-spread function.
* Changes to the artistic background-to-disk brightness ratio.

These operations are not physically equivalent.
Do not silently treat an independent sky brightness multiplier as a physical camera exposure.
Do not make all stars equally visible.
Preserve the natural magnitude hierarchy.
Do not enlarge faint stars solely to guarantee their visibility.
Do not introduce arbitrary per-star brightness boosts.
Retain the intrinsic stellar catalogue and radiance as independent references.
Assess whether the new sky's subdued appearance is caused by the actual population, its presentation, video compression or an interaction of these factors.
6. Preliminary VR presentation tests
Generate matched perspective views using the same spherical environment.
Include:

* Galactic centre.
* Galactic anticentre.
* Galactic poles.
* Dust lanes.
* Neighbouring galaxy.
* Forward approach.
* Lateral directions.
* Rear-facing directions.
* Photon-sphere vicinity.
* Horizon and interior.

Use representative viewport fields of view, including 60° and wider headset-like views.
Compare native 8K angular sampling and realistic reduced viewport sampling.
Do not assess the complete equirectangular image as if it were the headset viewport.
Investigate:

* Bright-star visibility.
* Faint-star visibility.
* Galactic-band recognition.
* Contrast after resampling.
* Visibility of dust structure.
* Interaction with the bright accretion disk.
* Whether the sky remains visually coherent when the viewer turns.

If possible, provide a short encoded 360° diagnostic suitable for direct Quest 3 evaluation.
Use the economical renderer where appropriate.
A full final-quality film render is not required.
7. Extended-source morphology
Preserve the existing smooth exponential-disk and central-bulge galaxy as the control.
Investigate more structured procedural galaxy models.
Potential components:

* Exponential stellar disk.
* Central bulge.
* Logarithmic spiral arms.
* Irregular arm widths and brightness.
* Radial variation in pitch angle.
* Dust extinction lanes.
* Diffuse star-forming regions.
* Small-scale stellar-density variation.
* Asymmetry between arms.
* A faint companion galaxy.

Use procedural, code-driven radiance fields.
Do not introduce generative AI imagery.
Do not reproduce a particular real galaxy image.
Investigate authoritative astronomical morphology references.
Record the physical interpretation and artistic approximations of each component.
Avoid treating visible galaxies as flat decorative sprites whose orientation changes with the camera.
Their spherical source orientation must remain fixed.
8. Galaxy orientation and angular extent
Compare plausible galaxy inclinations.
For example:

* Nearly face-on.
* Moderately inclined.
* Existing 70° inclination.
* More edge-on.

Investigate which morphology best serves the lensing demonstration.
Compare the existing angular extent against smaller and somewhat larger physically plausible alternatives.
Connect the angular extent to a plausible physical galaxy size and distance.
Do not assume that every nearby galaxy would be visible through the selected dust column.
Preserve the current fictional environment.
Do not exaggerate galaxy size simply to make it visually impressive.
The intended result is a credible extended source that can be recognised before and during gravitational distortion.
9. Galaxy landmark placement
The current spiral is approximately 18° from the hole's direction.
Determine how this placement affects its appearance along the actual observer trajectory.
Generate a sequence of controlled observer states showing:

* The original source position.
* Primary lensed image.
* Secondary lensed images where present.
* Magnification.
* Stretching and compression.
* Partial occultation.
* Changes in apparent orientation.

Compare alternative source alignments only where they provide a more informative visual journey.
Do not independently animate the galaxy or make it move in response to the camera.
Its apparent motion must originate from the observer trajectory and lens mapping.
10. Resolved and unresolved radiance accounting
The current resolved/unresolved split contains a known inconsistency.
A star may be selected as resolved using the voxel's mean extinction, then fall below the magnitude threshold after its individual extinction is calculated. Its light is then dropped rather than transferred explicitly.
The opposite classification error may also be possible: stars initially classified as unresolved may be individually bright enough along lower-extinction directions.
Investigate both directions.
Establish the expected and measured radiance lost, duplicated or incorrectly classified.
Use consistent statistical treatment of the extinction distribution.
Possible approaches:

* Improved voxel-level extinction integration.
* Conditional sampling using a distribution of extinction.
* Conservative candidate generation followed by exact classification.
* Explicit radiance transfer between components.
* Other justified methods.

Do not generate billions of individual stars unnecessarily.
11. Magnitude-threshold invariance
Compare magnitude thresholds of approximately V = 10, 11 and 12.
Where practical, include a deeper threshold as a reference.
Measure:

* Total expected stellar radiance.
* Total realised stellar radiance.
* Resolved fraction.
* Unresolved fraction.
* Angular radiance distribution.
* Latitude-dependent flux.
* Colour distribution.
* Memory and generation costs.

Changing the threshold should principally redistribute light between resolved and unresolved representations, rather than changing the underlying expected sky brightness.
Account for Monte Carlo population variance.
Use coupled seeds or matched population realisations where practical.
Preserve stellar identities within overlapping magnitude ranges if the generation architecture supports it.
Do not recalibrate every variant to exposure parity before measuring intrinsic radiance conservation.
12. Independent population validation
The current population matches the whole-sky V < 6 and V < 10 calibration anchors reasonably well.
These matches do not independently validate its spatial and spectral distributions.
Investigate additional published measurements of:

* Stellar counts by galactic latitude.
* Stellar counts by magnitude.
* Bright-star spectral types.
* Colour distributions.
* Integrated surface brightness.
* Differences between the galactic centre and anticentre.
* Dust extinction distributions.

Use observed data as calibration and validation references, not as an assertion that the fictional sky must reproduce the Milky Way exactly.
Distinguish data used for fitting from independently tested quantities.
Investigate multiple seeds to determine sensitivity to individual bright stars.
Do not overfit a fictional galaxy to Earth-based astronomical measurements.
13. Individual-star flux discrepancy
The independent reviewer inspected data/gpu/gpu.json.
The isolated-star test reports:

* rendered_flux_rel_spread = 0.00250967.
* rendered_over_catalogue = 1.04157426.

The latter corresponds to an approximately 4.16% apparent flux excess.
The report discusses the subpixel spread but does not explain the absolute discrepancy.
Investigate whether this originates from:

* Background contamination in the test.
* Incomplete subtraction of unresolved radiance.
* Kernel normalization.
* Angular integration weights.
* Projection.
* Interpolation.
* Half-precision storage.
* Sampling or numerical error.

Construct a genuinely isolated single-star test.
Measure both absolute flux accuracy and variation across subpixel positions.
Use multiple stellar brightnesses, locations and colours.
Do not infer individual-source accuracy from whole-catalogue flux conservation.
14. Orientation-invariance discrepancy
The supplied seam-sky01.json reports:

* Whole-frame p99: 0 codes.
* Whole-frame maximum: 31 codes.
* Seam maximum: 2 codes.
* Pole maximum: 0 codes.

Locate the pixels responsible for the 31-code difference.
Determine their associated stars or source structures.
Investigate:

* Cube-face transitions.
* Spatial index boundaries.
* Star-kernel truncation.
* Changes in sampling lattice.
* Direction-coordinate precision.
* Lensing Jacobian variation.
* Different subpixel footprint positions.
* Display transformation sensitivity.

Distinguish an exact aligned spherical roll from a rotation that legitimately changes the pixel integration footprint.
Do not describe the discrepancy as float rounding without establishing the mechanism.
Correct meaningful defects or quantify why they are acceptable.
15. Individually significant stars near the critical curve
The current renderer substitutes a spatially varying mean radiance when the mapped stellar footprint becomes too large to traverse.
This is reasonable for a statistically dense faint population.
It may suppress individually important stellar images.
Construct controlled scenes with:

* One very bright star.
* One moderately bright star.
* Several nearby stars of different magnitudes.
* A dense faint population.
* The complete SKY-01 catalogue.

Evaluate the existing mean fallback as the control.
Measure:

* Integrated flux.
* Individual image visibility.
* Image location.
* Image width.
* Magnification.
* Multiple-image consistency.
* Temporal stability.
* Transition into and out of the mean approximation.

Include both sides of the relevant lens mapping where physically appropriate.
Evaluate 4K and 8K spherical resolutions.
16. Hybrid stellar integration experiment
Only if the preceding diagnostics establish a meaningful limitation, investigate separating the catalogue into classes based on individual radiative significance.
Potential architecture:
A. Explicitly evaluated bright sources.
B. Existing cube-index integration for ordinary sources.
C. Spatially varying statistical radiance for unresolved faint populations.
Class boundaries need not be fixed magnitude thresholds. They may depend on expected image contribution and mapped footprint geometry.
Ensure that every source contribution is accounted for exactly once.
If a bright source is explicitly evaluated, remove its contribution from the corresponding mean fallback.
Investigate smooth transitions between explicit and statistical integration.
Do not allow stars to disappear or reappear abruptly when a kernel crosses a traversal threshold.
Preserve deterministic source identity.
Do not implement a new expensive architecture merely to solve a visually negligible case.
17. Sky/disk occultation
The current approximation separately averages sky radiance and disk transmission.
The desired quantity is the average of their product.
The existing experiments establish small composite errors for the tested ordinary fields, but do not exhaust deliberately difficult bright-source cases.
Construct controlled experiments involving:

* Bright stars crossing the primary disk's inner edge.
* Bright stars crossing its outer ramp.
* Bright stars behind higher-order disk images.
* A compact luminous galaxy core.
* A structured extended source partly occulted by the disk.
* Sources near the critical curve.
* Source images moving across disk boundaries.

Compare against independently converged visibility and radiance integration.
Measure both isolated sky errors and their consequences in the complete image.
If significant defects exist, investigate targeted correction.
Potential approaches:

* Explicit visibility for individually significant stars.
* Event-aware integration of bright sources.
* Selective sub-sample sky evaluation.
* Boundary-aware integration.
* More accurate correlation between sky radiance and transmission.

Do not enable the expensive per-sub-sample sky integration globally without measured justification.
18. Spectral readiness
Preserve stellar effective temperature, extinction and flux.
Check whether all parameters necessary for a future spectral treatment can be retrieved efficiently during rendering.
The current GPU representation retains effective temperature, while additional parameters exist in the CPU catalogue.
Investigate how I5 could access extinction without rebuilding unrelated geometry.
For diffuse populations, investigate retaining sufficient population or spectral information to reconstruct an approximate spectrum rather than merely shifting an already collapsed RGB colour.
For extended sources, retain physically interpretable spectral parameters where practical.
Do not implement the complete I5 spectral redesign.
Do not change the accepted frequency-shift approximation during controlled SKY-01 comparisons.
19. Temporal and encoding validation
The previous motion clips are qualitative.
Generate additional controlled motion tests where relevant.
Investigate:

* Bright-star movement across pixel boundaries.
* Transition between explicit and mean radiance.
* Bright-source occultation.
* Galaxy deformation.
* Fine stellar patterns under motion.
* Cube-face and projection transitions.

Measure reference-based temporal error for selected difficult stellar cases.
Do not assume that the previous point-strip temporal validation automatically establishes equivalent behaviour for the new catalogue and fallback architecture.
Encode representative samples using realistic video settings.
Compare pre-encoding and decoded frames.
Measure:

* Faint-star retention.
* Bright-star peak retention.
* Temporal instability.
* Compression-induced disappearance.
* Banding in diffuse structures.
* Dark-region quantization.

Distinguish renderer defects from encoding limitations.
Full-film temporal validation remains assigned to I7.
20. Performance-aware implementation
The current sky-only rendering cost is approximately 39 ms at 8K.
Preserve this efficient architecture wherever practical.
Measure the cost of:

* Richer extended sources.
* Additional stellar parameters.
* Bright-source integration.
* Improved mean radiance.
* Occultation corrections.
* Population-accounting changes.

Use background-only and economical rendering configurations for most experiments.
Use the RING-01/03 development or quality reference only where needed.
Avoid unnecessarily expensive full-frame comparisons.
Do not sacrifice scientific or visual quality merely to maintain the current 39 ms benchmark.
Likewise, do not introduce expensive complexity without measurable benefit.
21. Required visual deliverables
Produce matched comparisons of:

* S0.
* Accepted SKY-01/01.
* Exposure and PSF candidates.
* Galactic-band variants where justified.
* Extended-source morphology candidates.
* Different galaxy inclinations.
* Galaxy images along the actual observer trajectory.
* Bright-source lensing diagnostics.
* Resolved versus unresolved radiance.
* Sky/disk occultation tests.
* Native 8K crops.
* Representative headset-like perspective views.
* Encoded motion samples.

Use identical viewpoints and clearly labelled presentation settings.
Include normal presentation images, not only magnified or exposure-enhanced diagnostics.
The intended galaxy landmark must be recognisable in the actual cinematic presentation.
22. Scientific and engineering scope
Preserve:

* Schwarzschild spacetime.
* Accepted observer trajectory.
* D09 material.
* Existing orbit table.
* Existing higher-order integration.
* Current disk opacity.
* Current film clock.
* The existing frequency approximation for controlled comparisons.
* All accepted numerical reference tools.

Do not introduce:

* Kerr spin.
* New accretion disk morphology.
* Speculative interior structures.
* Artificial photon-ring emission.
* Arbitrary star streaks.
* Decorative nearby dust clouds.
* Artificial depth or parallax.
* A full spectral redesign.
* Final cinematic grading.

Preserve the reproducible I10 crossing-5+ failing case.
23. Acceptance criteria
The iteration should establish:

* A more visually compelling sky without sacrificing the accepted astronomical model.
* Recognisable extended astronomical landmarks.
* Consistent resolved/unresolved radiance accounting.
* Justified stellar population validation.
* Explained or corrected individual-star flux discrepancies.
* Explained orientation-invariance discrepancies.
* A justified treatment of significant stars in strongly lensed regions.
* Appropriate bright-source occultation.
* Stable temporal presentation.
* Practical memory and performance.

Do not declare success merely because the sky is brighter or the galaxy is larger.
If an experiment shows that an existing approximation is sufficient, document the evidence and retain the simpler implementation.
24. Regression and documentation
Run complete CPU and OpenGL regression suites.
Preserve:

* S0.
* SKY-01/01.
* Nine legacy presets.
* D09 references.
* Accepted I2 configurations.
* RING-01/03 orbit-table modes.
* I10 crossing-5+ case.
* Deterministic replay and resume.
* Finite-value checks.
* Seam and pole behaviour.
* Texture-unit allocation safeguards.
* Bounded GPU submissions.

Create docs/SKY-01-02.md.
Update PROJECT_CONTEXT.md, DECISION_LOG.md, CURRENT_STATE.md, PHYSICS.md and other applicable project records.
Create an independent-review ZIP containing the report, relevant JSON measurements, comparison images, regression logs and motion samples.
Include the numerical data required to reproduce any claimed acceptance measurement.
25. Project philosophy
Quality takes precedence over iteration count.
Every iteration must deliver meaningful scientific, visual, numerical, architectural or diagnostic progress.
Do not introduce complexity for its own sake.
Do not confuse astronomical realism with a visually uninteresting presentation.
Do not confuse visual spectacle with astronomical credibility.
The objective is a convincing immersive universe in which the extraordinary appearance of the black hole emerges naturally from the underlying physics.
Stop for independent review before closing I4 or proceeding to I5.
```

## 2026-12-10 · SKY-01 / 03 — Final background validation and significant stellar image integration

- **Received:** 2026-12-10, pasted into the Claude Code session; work on branch `sky-01-iteration-03` from `b620635`.
- **Status:** delivered on 2026-12-10; accepted on 2026-12-10 (I4 complete within its current scope; see the LIGHT-01 / 01 entry). See [SKY-01-03.md](docs/SKY-01-03.md).

```text
SKY-01 / Iteration 03 — Final background validation and significant stellar image integration
1. Independent review decision
SKY-01 iteration 02 is accepted.
The independent reviewer inspected the supplied native galaxy crops, 100° perspective comparison sheets, exposure experiments, trajectory views, bright-star crops, numerical JSON files, regression logs and encoded-video metadata.
Accepted:

* Fictional disk-galaxy environment.
* Population model and independent astronomical validation.
* Accounting-v2 architecture.
* Structured neighbouring galaxy.
* 55° galaxy inclination.
* North 35° source placement.
* 400 kpc galaxy distance, provisionally.
* Parent-pixel PSF correction.
* Explicit significant-star hybrid.
* Existing occultation approximation within demonstrated limits.
* Deterministic catalogue generation.
* Existing cube-index architecture.

Preferred configurations:

* S0: original unchanged reference.
* sky01: frozen SKY-01/01 reference.
* sky02: preferred radiometric comparison reference at the established parity scale.
* sky02g: preferred cinematic development configuration.

The 2.83 sky gain is an explicitly artistic sky-to-disk ratio, not a physical camera exposure or a calibrated astrophysical brightness.
Retain the exact 4,096-star hybrid as the quality reference.
Do not promote any experimental sky to the interactive default without authorization.
I4 remains open for a focused final validation iteration.
2. Primary objectives
A. Close the limited outstanding numerical questions.
B. Establish the visual significance of the remaining stellar fallback limitations.
C. Investigate more efficient integration of significant stellar images without sacrificing accuracy.
D. Prepare a meaningful headset diagnostic.
E. Establish the final I4 configurations and handover requirements for I5.
Do not undertake another broad population, morphology or cinematic presentation redesign.
3. Preserve the accepted configurations
Freeze SKY-01/02 with:

* Model parameters and seed.
* Candidate catalogue.
* Resolved and unresolved maps.
* Structured galaxy.
* Source placement and distance.
* Sky gain.
* Parent PSF.
* Exact bright-star hybrid.
* Numerical reference outputs.

Record asset hashes and deterministic regeneration requirements.
Preserve all previous D09, I2 and RING-01/03 configurations.
Retain the reproducible I10 crossing-5+ case.
4. Candidate-generation cutoff sensitivity
Accounting v2 successfully conserves realised radiance across operating thresholds V = 10, 11 and 12.
However, these tests partition the same candidate population.
The candidate-generation cutoff V_cand = 12.5 still depends on average voxel extinction, while individually generated stars use more specific extinction estimates.
Conduct a limited sensitivity study to determine whether lower-extinction sightlines can promote stars from beyond the candidate-generation cutoff into the resolved range.
Compare:

* Existing candidate cutoff.
* A deeper cutoff.
* A further refinement where necessary.

Use coupled population realisations or explicitly account for Monte Carlo variance.
Measure:

* Expected total radiance.
* Actual radiance.
* Resolved counts and fluxes.
* Latitude-dependent discrepancies.
* Extinction-dependent discrepancies.
* Bright-source identities where practical.

Do not recalibrate brightness before measuring the differences.
If the residual effect is small, document the limitation and retain the existing generator.
Do not regenerate arbitrarily deeper catalogues without evidence of benefit.
5. Repeat the original orientation regression
The parent-PSF correction produces substantial improvement in targeted yaw and roll tests.
Repeat the exact original whole-frame regression that produced:

* Maximum: 31 display codes.
* 27 pixels above four codes.
* 246 pixels above one code.

Use matching observer state, resolution, orientation transformation and rendering configuration.
Report the corrected whole-frame statistics.
Distinguish ordinary sampling-footprint differences from actual orientation-dependent rendering defects.
Preserve the parent-pixel PSF correction.
6. Validate significant-star hybrid capacity
The accepted hybrid explicitly evaluates the 4,096 brightest stars.
Investigate whether this count is sufficient across the relevant observer states and catalogue seeds.
Compare selected capacities, such as:

*
   256.
* 1,024.
* 4,096.
* 8,192, if justified.

Include controlled stars immediately above and below the selection threshold.
Evaluate:

* Individual image flux.
* Peak brightness.
* Centroid.
* Image width.
* Multiple-image consistency.
* Image retention near the critical curve.
* Mean-map residual accuracy.
* Temporal transitions.
* Composite display consequences.

A fixed apparent-magnitude ranking may not always correspond to the most significant observed image after lens magnification.
Investigate whether that distinction matters in our actual renderer.
Do not simply increase the explicit catalogue size without establishing a need.
Preserve the 4,096-star implementation as the reference.
7. Mean-map residual validation
The isolated-star diagnostics identified mean-map flux errors of approximately +3%, +10% and −17% at cube-face centres, edges and corners respectively.
The bright-star hybrid removes individually significant sources from this approximation.
Validate the remaining faint-source mean map using:

* Dense realistic stellar fields.
* Sparse fields.
* Sources near cube boundaries.
* Strongly nonuniform density.
* Several catalogue seeds.
* Representative lens footprints.

Determine whether the remaining statistical approximation is sufficient.
Do not require exact recovery of individual genuinely unresolved faint stars.
Preserve aggregate flux and avoid visible discontinuities.
8. Experiment P1 — Radiative significance criterion
Investigate the proposed significance-based alternative to evaluating every potentially relevant bright star.
Use a conservative estimate of the star's possible contribution to the observer footprint.
Account for:

* Intrinsic flux.
* Lens magnification.
* Mapped footprint dimensions.
* Local source radiance.
* Proximity to caustics.
* Display consequences.

If the exact walk is skipped, use a consistently constructed mean-map representation.
Do not omit a source from both explicit and statistical paths.
Do not count it twice.
Avoid abrupt changes in representation as the observer moves.
Compare against the exact hybrid using individual-image, aggregate-flux and temporal metrics.
Do not select a threshold solely because it improves performance.
9. Experiment P2 — Forward mapping feasibility
Investigate whether the spherical symmetry of Schwarzschild spacetime and the existing float64 orbit reference permit efficient forward mapping of significant stellar images.
This is a feasibility experiment, not a mandated production rewrite.
For a selected distant point source:

* Identify observer launch directions that map to the source.
* Determine physically relevant image branches.
* Calculate image magnification using the validated lens Jacobian or equivalent reference.
* Evaluate image visibility and disk transmission.
* Integrate the observer-plane PSF with correct flux normalization.
* Account for projection and spherical wrapping.

Investigate using existing orbit tables or inverse mappings where justified.
Compare the forward-mapped images against the accepted inverse-mapped hybrid.
Include:

* Ordinary stars.
* Multiple lensed images.
* Strongly magnified sources.
* Near-critical sources.
* Disk occultation.
* Horizon and interior observer states.
* Near-caustic cases.

Do not treat divergent point-source caustic magnification as a finite ordinary image without an appropriate regularization or source-size model.
Do not artificially draw a ring at the critical curve.
Investigate whether forward mapping can isolate significant-star work from ordinary observer-pixel evaluation.
Measure a representative proof-of-concept workload before proposing a complete integration architecture.
If the implementation would require a major redesign, preserve the experiment and concrete findings for I10.
10. Performance selection
Compare:

* Existing exact hybrid.
* Reduced-capacity hybrid.
* Significance-based integration.
* Forward-mapping proof of concept, if feasible.
* Existing mean fallback.

Measure the same observer states and frame configurations.
Include:

* Sky-only GPU time.
* Strong-field sky evaluation.
* Native 8K economical frame cost.
* Memory.
* Additional CPU work.
* Temporal stability.

The accepted exact hybrid currently increases measured economical 8K frame costs from 1.79 to 4.29 seconds at 14 r_g and from 6.20 to 25.90 seconds near the photon sphere.
Avoid sacrificing meaningful stellar images merely to recover the previous performance.
Full production optimization belongs to I10.
If no simpler candidate preserves the required quality, retain the exact hybrid.
11. Occultation and HDR headroom
The tested bright-source occultation errors do not justify globally enabling per-subsample sky evaluation.
Retain the current approximation.
Conduct only limited additional tests if the new significant-star architecture changes its behaviour.
The earlier high-flux reference test exposed half-float overflow.
Establish the available HDR headroom for:

* Brightest catalogue stars.
* Strongly magnified stellar images.
* Sky gain.
* Current frequency-shift factors.

Inspect maxima before the half-float target and HDR clamp.
Use float32 reference targets where necessary.
Document overflow risk for I5, where physically motivated spectral shifts may substantially alter radiance.
Do not conclude that the current dynamic range is adequate merely because stored pixels are finite.
12. Headset diagnostic
Produce a more useful 360° diagnostic than the existing two-second clip.
Use the economical rendering configuration where possible.
Preferred format:

* Native 7680 × 3840.
* Monoscopic equirectangular.
* 60 FPS for moving segments.
* High-quality HEVC.
* Correct spherical metadata.

Provide several short segments or held panoramic views covering:

1. Distant black hole with the galactic band.
2. Neighbouring galaxy at the accepted 400 kpc distance.
3. The 250 kpc alternative.
4. Close approach.
5. Strong-field distorted sky.
6. Rear-facing darkness.

Use still panoramas where motion is unnecessary.
For a moving diagnostic, prefer a short representative passage rather than an expensive complete sequence.
The independent reviewer has extracted the existing master for the user's Quest 3 evaluation.
Incorporate actual user observations if supplied.
Do not claim that headset validation has occurred without user feedback or actual device testing.
13. Preserve the galaxy design
Retain:

* Structured spiral morphology.
* 55° inclination.
* North 35° source placement.
* 400 kpc distance as the reference.
* 250 kpc comparison alternative.

Do not redesign the galaxy solely because its structure is subtle in a reduced desktop image.
Evaluate recognisability in the intended angular viewport.
Clarify that 0.46° is the disk scale length, not the total visible angular extent.
Clarify that the demonstrated inclination-independent total brightness concerns the adopted transparent-disk normalization and should not automatically be generalized to dust-obscured galaxies.
14. Encoding validation
Preserve the existing CRF-16 master and CRF-24 compression experiment.
Do not treat CRF-24 as an exact YouTube simulation.
Provide a short diagnostic suitable for an eventual unlisted YouTube comparison.
Record:

* Pre-encoding point-source contrast.
* Retained stars.
* Dark-region crushing.
* Temporal compression artifacts.
* Master bitrate.
* Playback requirements.

Do not compensate for encoding loss by arbitrarily boosting individual stellar fluxes.
Final delivery grading and encoding optimization remain I6/I7 responsibilities.
15. Mandatory I6 bloom correction
Preserve the diagnosed bloom issue and reproduction tool.
Record:

* Existing horizontal pass undersampling.
* Artificial bar-like profiles.
* Subpixel-phase peak variation.
* Proposed 2 × 2 prefilter followed by half-resolution blur.

This is a numerical correction, not merely an optional aesthetic improvement.
Do not modify the accepted production bloom in this iteration.
I6 must evaluate the corrected implementation against D09 and SKY-02 references.
16. Prepare I5 handover
Do not implement the full relativistic spectral model yet.
Document the source parameters available for:

* Individual stars.
* Explicit significant stars.
* Unresolved stellar populations.
* Diffuse galactic background.
* Structured neighbouring galaxy.
* Accretion disk.

Preserve stellar effective temperature and extinction.
Record the texture-packing alternatives.
Preserve the spectral-mixture comparison data.
The proposed five-temperature-bin diffuse representation performs well around g = 0.5–3 but still has meaningful luminance errors at g = 0.3.
I5 must validate the spectral approximation over the actual frequency-shift range of the film, including strong redshift and blueshift.
Do not assume five bins are universally sufficient.
17. Scientific and engineering scope
Preserve Schwarzschild spacetime, observer trajectory, disk clock, D09 material, accepted geodesics, orbit tables, higher-order image integration and current frequency approximation.
Do not introduce:

* New disk morphology.
* New galaxy environment.
* Arbitrary star streaks.
* Artificial nearby clouds.
* Speculative interior effects.
* Kerr spin.
* Retarded-time rendering.
* Full spectral redesign.
* Final cinematic grading.

Do not undertake a broad GPU scheduling redesign during this iteration.
18. Regression
Run complete CPU and OpenGL suites.
Verify:

* S0 and SKY-01/01 controls.
* Frozen SKY-01/02.
* Nine legacy presets.
* D09 references.
* Accepted lens and photon-ring modes.
* I10 crossing-5+ failing case.
* Deterministic replay.
* Resumability.
* Finite values and HDR headroom.
* Spherical seams and poles.
* Texture-unit allocation.
* Bounded GPU workloads.

Address relevant regression failures rather than silently modifying reference images.
Maintain logical Git checkpoints.
19. Deliverables
Create docs/SKY-01-03.md and a compact independent-review ZIP.
Include:

1. Candidate-cutoff sensitivity results.
2. Original orientation regression repeated.
3. Significant-star capacity measurements.
4. Residual mean-map validation.
5. Significance-based integration results.
6. Forward-mapping feasibility results.
7. Accuracy and performance comparison.
8. HDR headroom findings.
9. Headset diagnostic files.
10. Native visual comparisons.
11. I5 handover requirements.
12. I6 bloom correction record.
13. Regression logs.
14. Recommended final I4 configurations.
15. Explicit remaining limitations.

Update PROJECT_CONTEXT.md, DECISION_LOG.md, CURRENT_STATE.md and relevant project documentation.
20. Final I4 acceptance criteria
I4 should close when:

* The astronomical environment is visually coherent and scientifically justified.
* Remaining accounting and orientation questions are resolved or bounded.
* Significant stellar images are preserved.
* Residual faint-source approximations are justified.
* Occultation limitations are documented.
* A reproducible quality reference exists.
* Further performance work has a concrete technical foundation.
* The I5 spectral handover is complete.

Actual headset feedback should inform the visual decisions where available, but final headset validation remains I11.
Do not initiate another iteration solely to reduce already negligible numerical discrepancies.
Quality takes precedence over iteration count. Every additional experiment must deliver meaningful progress.
Stop for independent review before closing I4 or proceeding to I5.
```

## 2026-12-10 · LIGHT-01 / 01 — Relativistic spectral transport and radiometric foundations

- **Received:** 2026-12-10, pasted into the Claude Code session; work on branch `light-01-iteration-01` from `a358706`.
- **Status:** delivered on 2026-12-10; accepted on 2026-12-11 (the disk scenario and D2 stay provisional; see the LIGHT-01 / 02 entry). See [LIGHT-01-01.md](docs/LIGHT-01-01.md).

```text
LIGHT-01 / Iteration 01 — Relativistic spectral transport and radiometric foundations
1. Independent review decision
SKY-01 iteration 03 is accepted.
I4 — Background universe — is complete within its current scope, with explicitly documented outstanding production requirements.
Accepted:

* Fictional astronomical environment.
* Stellar population generation and validation.
* Accounting-v2 architecture.
* Candidate-generation cutoff.
* Resolved/unresolved radiance conservation.
* Parent-pixel PSF correction.
* Original orientation regression correction.
* Structured neighbouring galaxy.
* North 35° placement and 55° inclination.
* 400 kpc reference distance, with 250 kpc as a comparison alternative.
* Residual mean-map representation for genuinely unresolved sources.
* Existing occultation approximation within demonstrated limits.

Preferred configurations:

* S0: original unchanged reference.
* sky01: frozen SKY-01/01 reference.
* sky02: radiometric comparison reference.
* sky02g: cinematic development configuration.

Retain the exact 4,096-star hybrid as the developmental reference.
The independent reviewer extracted and verified the metadata of the supplied 21-second 8K headset tour. Actual headset feedback remains pending.
The interactive default remains unchanged.
2. Mandatory outstanding I10 stellar rendering work
The 4,096-star hybrid is not a converged stellar renderer in strongly lensed regions.
The supplied deeper comparisons establish:

* Maximum display differences of up to 137 codes against the 65,536-star comparison.
* At the photon-sphere viewpoint, 162,382 pixels differ by more than four codes between 4,096 and 65,536 explicit stars.
* Even 32,768 explicit stars differ from the deeper comparison in 65,208 pixels.
* Aggregate radiance conservation does not establish correct individual stellar image structure.

Preserve these failing cases.
This is an outstanding production accuracy requirement, not merely an optional optimization.
P1 is rejected: its significance bound is not strictly conservative and it provides no performance benefit.
P2 forward mapping is accepted as a proof of concept, not a completed implementation.
Assign the following to I10:

* Forward-mapped stellar image integration or an alternative demonstrably converged architecture.
* Robust enumeration of non-monotonic inverse-map branches.
* Partial disk transmission.
* Caustic treatment.
* Flux-normalised observer-plane PSF integration.
* Temporal continuity.
* Scalability toward the full visible catalogue.
* Array-free single-row traversal.
* Hierarchical occupancy skipping.

Do not implement the complete forward-mapping production pipeline during I5.
Design the spectral source representation so that it remains compatible with future forward mapping.
Revalidate stellar image significance after the spectral and cinematic transformations.
3. Begin I5 — Relativistic lighting
Primary objectives:
A. Establish physically motivated source spectra.
B. Replace approximate RGB frequency transformations with validated spectral transport.
C. Establish a sufficiently accurate and efficient spectral representation.
D. Eliminate silent HDR clipping.
E. Investigate the physically observed colour and brightness of the accretion disk and astronomical background.
F. Determine the significance of the existing frequency-shift cap.
G. Preserve the accepted optical geometry and material structure.
Do not treat the existing artistic colour palette as physical ground truth.
Do not undertake final cinematic grading during this iteration.
4. Audit the existing frequency implementation
Inspect all relevant shader, CPU and offline rendering paths.
Identify:

* Frequency-shift calculations for the sky.
* Frequency-shift calculations for disk intersections.
* Observer-frame conventions.
* Emitter four-velocity.
* Photon four-momentum.
* Coordinate systems.
* Existing Keplerian circular emitter model.
* Current intensity multipliers.
* Approximate RGB hue transformations.
* Frequency-factor clamping.
* Scene radiance clamping.
* Exposure.
* Opacity and transmission.
* Lens magnification.
* Point-source PSF normalization.
* Higher-order disk integration.
* Ordinary and table-based orbit paths.

Document the actual implementation rather than relying exclusively on existing documentation.
Identify whether the same physical frequency conventions are used in:

* Ordinary rays.
* Lens-aware footprints.
* Graded samples.
* Orbit-table crossings.
* Sky catalogue integration.
* Explicit significant-star integration.

Preserve the existing approximate frequency implementation as a reproducible control.
5. Scientific references
Investigate authoritative references on:

* General-relativistic radiative transfer.
* Invariance of I_nu / nu^3.
* Frequency shifts from photon four-momentum and observer/emitter four-velocities.
* Bolometric versus band-limited radiance.
* Planck spectra.
* Stellar photometry.
* Extinction and reddening.
* CIE colour matching.
* Relativistic accretion disk emission.
* Optically thick and optically thin emission.
* Thin-disk temperature profiles.
* Doppler beaming.
* Observed black hole images.

Relevant starting references include:

* Lindquist, Relativistic Transport Theory.
* Modern general-relativistic radiative transfer literature.
* Skylight: a new code for general-relativistic ray-tracing and radiative transfer in arbitrary space-times.
* James et al., the DNGR paper.
* Novikov–Thorne and related thin-disk models.
* Official CIE 1931 colour-matching datasets.
* Existing references in PHYSICS.md.

Record the actual equations, sources and assumptions inspected.
Distinguish scientifically established transformations from artistic source-model choices.
6. Validate the frequency-shift geometry
Use the invariant frequency ratio:
g = (-p · u_obs) / (-p · u_em).
Preserve consistent future-directed versus past-directed photon conventions.
Validate against independently derived analytic or float64 reference calculations.
Required cases:

* Flat-spacetime stationary emitter and observer.
* Special-relativistic approaching and receding sources.
* Static Schwarzschild observers outside the horizon.
* Gravitational frequency shifts.
* Radially infalling observer.
* Keplerian disk emitter.
* Combined gravitational and Doppler effects.
* Direct disk images.
* Higher-order disk images.
* Photon-sphere vicinity.
* Horizon crossing.
* Interior observer states.

For circular emitters, validate the existing disk velocity model and its domain of validity.
Do not assume circular stable orbits exist inside the Schwarzschild ISCO.
The accepted disk lies at approximately 6–18 r_g; preserve its geometry.
Account for the ray direction in the emitter's frame.
Ensure ordinary and orbit-table paths reproduce consistent frequency shifts.
Measure numerical errors and continuity.
Do not redesign the validated geodesic architecture unless specific new evidence implicates it.
7. Establish the actual frequency-shift distribution
SKY-01/03 measured the uncapped sky range as approximately g = 0.38–8.22.
Reproduce and extend this investigation.
Measure separately for:

* Background diffuse sky.
* Ordinary individual stars.
* Explicit significant stars.
* Extended galaxies.
* Direct disk images.
* Second-order disk images.
* Third-order disk images.
* Fourth and higher-order contributions.

Use the actual observer trajectory and film clock.
Report:

* Minimum and maximum g.
* Percentile distributions.
* Solid-angle-weighted distribution.
* Radiance-weighted distribution.
* Frequency-shift maps.
* Fraction affected by the existing cap.
* Worst-case sample values.

Do not assume the sky's measured frequency range also bounds all disk frequency factors.
Use actual observer states, not only rounded radius labels.
8. HDR safety before spectral implementation
The existing per-sample scene target is RGBA16F.
Its finite upper limit is 65,504, and the driver may clamp excessive values without generating Inf.
SKY-01/03 measured headroom as low as 2.9× inside the horizon under the current capped approximation.
Implement an optional RGBA32F scene-linear reference path.
Inspect and measure:

* Values before render-target conversion.
* Values before exposure, where possible.
* Intermediate accumulation.
* Maximum RGB and luminance values.
* Clipping and saturation.
* Non-finite values.
* Extreme stellar magnification.
* Strong blueshift.
* Higher-resolution reference renders.

Compare:
A. Existing half-float scene target.
B. Float32 reference target.
C. Carefully scaled half-float representation, if justified.
Any scaling must be consistently reversed or accounted for before display processing.
Do not alter physical radiance relationships simply to fit the numerical representation.
Measure complete peak VRAM allocation, bandwidth and frame time on the RTX 3050.
Finite stored pixels alone are not evidence of correct HDR handling.
Establish explicit clipping diagnostics.
9. Construct the independent spectral reference
Implement a CPU float64 spectral reference.
For vacuum transport:
I_nu,obs(nu) = g^3 I_nu,em(nu/g).
Verify separately that bolometric radiance transforms as g^4.
When operating in wavelength coordinates, apply the corresponding wavelength-space transformation consistently.
Validate the equivalence between frequency-space and wavelength-space calculations.
Do not mix their spectral-density units.
For a blackbody, demonstrate the identity between the correctly shifted spectrum and a blackbody at temperature gT.
Do not multiply that shifted blackbody by g^3 a second time.
Distinguish:

* Absolute blackbody surface radiance.
* Normalised spectral shape.
* Band-integrated radiance.
* Apparent point-source flux.
* Geometric magnification.
* Photometric normalization.

Use appropriate spectral integration tolerances and reference wavelength sampling.
Preserve this reference independently of the optimized GPU representation.
10. Colour science
Investigate official CIE 1931 colour-matching functions and their appropriate use.
Implement:

* Spectral integration into XYZ.
* A documented linear display-RGB conversion.
* Explicit handling of white point and gamut.
* Scene-linear HDR storage.
* Final display transformation only after physical radiance accumulation.

Compare the existing analytic colour-matching-function approximation with tabulated data.
Measure:

* Luminance error.
* Chromaticity error.
* Spectral-line response where relevant.
* Behaviour at extreme temperatures.
* Out-of-gamut colours.
* Numerical convergence.

Do not clamp negative RGB components independently before accumulating physically valid spectra without investigating the resulting colour error.
Distinguish gamut mapping from physical emission.
Preserve the existing display curve and bloom for controlled comparisons. If temporary diagnostic display transformations are necessary, label them clearly.
11. Individual stellar spectra
The accepted catalogue retains:

* Apparent magnitude.
* Absolute magnitude.
* Effective temperature.
* Extinction A_V.
* Stellar type.
* Direction.
* Distance.

Develop a physically motivated spectral source model.
Start with blackbody spectra as a controlled approximation.
Investigate whether representative stellar atmosphere spectra would materially improve the visible shifted results.
Do not require an unnecessarily complex stellar atmosphere model without measured benefit.
Normalize spectra consistently with the catalogue's photometry.
The current catalogue approximates V-band flux as luminance Y.
Investigate the consequences of this approximation and preserve the existing normalization as a comparison reference.
Where a photometrically calibrated model is introduced, define the exact bandpass and normalization.
Do not inadvertently normalize shifted stellar spectra back to their original observed brightness.
The source spectrum's normalization must remain fixed before applying the frequency transformation.
12. Extinction and reddening
The current stellar catalogue uses an approximate optical extinction law.
Investigate:

* Wavelength-dependent extinction.
* Appropriate optical and near-infrared source-frame coverage.
* Validity of extrapolation at the emitted wavelengths accessed by extreme shifts.
* Stellar temperatures and extinction mixtures.
* Foreground extinction for the neighbouring galaxy.

Apply extinction before the frequency transformation in the existing distant-source model.
State the approximation that the astronomical background and its extinction are treated as an effective distant source spectrum.
Do not pretend that this represents a fully distributed relativistic dust-transfer model.
Avoid applying extinction twice to already reddened RGB values.
Evaluate the proposed R16F extinction texture and bit-packed record alternatives.
Measure precision, memory, texture-unit allocation and performance.
Preserve compatibility with explicit significant-star records and future forward mapping.
13. Unresolved and diffuse stellar spectra
The diffuse sky is unresolved starlight, not an independently emitting nebula.
SKY-01/02 established that a single effective colour temperature is insufficient to represent a stellar population under substantial frequency shifts.
Investigate:

* One effective temperature as the control.
* Three-bin representation.
* Five-bin representation.
* Six to eight bins.
* Additional bins where justified.
* Alternative spectral basis representations.
* Temperature and extinction mixtures.

Validate over the actual sky frequency range, initially g = 0.38–8.22.
Extend the domain if the independent geometry validation establishes a need.
Use the complete twelve-population mixture as the reference.
Include:

* Galactic centre.
* Anticentre.
* Galactic poles.
* Dust lanes.
* Low-extinction fields.
* High-extinction fields.
* Different catalogue seeds where relevant.

Measure luminance and chromaticity errors separately.
Ensure the faint resolved-star mean map and genuinely unresolved population retain their appropriate spectral information.
Do not double-count individually rendered stars.
Preserve consistency between explicit-source and mean-map representations after spectral shifting.
Investigate spatial interpolation and mip filtering of the spectral representation.
Do not assume that averaging effective temperatures preserves the average shifted spectrum.
Choose the simplest representation that meets justified accuracy requirements.
14. Extended galaxy spectra
Preserve the accepted galaxy geometry.
Use the existing physically interpretable components:

* Stellar disk.
* Young population.
* Central bulge.
* Dust lanes.
* Foreground extinction.
* Companion, where present.

Evaluate their shifted spectra independently.
Investigate whether the H II knots require a simple emission-line component or whether their existing young-star approximation is sufficient for the intended resolution.
Measure the galaxy's appearance through the actual lens mapping.
Do not independently change its morphology, source placement or angular size to compensate for spectral effects.
Retain both 400 kpc and 250 kpc configurations.
15. Accretion disk physical scenario
This is a central objective of I5.
The accepted D09 disk has a procedurally evolving material field, but its temperature scale and golden palette remain artistic.
Establish which physical accretion scenario the current film is intended to approximate.
Inspect the existing black hole mass assumptions and narrative.
If a physical mass or accretion rate is not established, do not silently select one.
Compare scientifically plausible scenarios, including where appropriate:

* Stellar-mass black hole with a hot disk.
* Supermassive black hole with an optically thick accretion disk.
* Cooler, lower-accretion-rate supermassive black hole.

Record implications for:

* Effective temperature.
* Spectral energy distribution.
* Visible versus ultraviolet or X-ray emission.
* Disk luminosity.
* Optical depth.
* Consistency with the fictional observer journey.
* Relative brightness of the astronomical background.

Do not introduce a fully new black hole scenario without documenting the consequences.
Recommend a coherent physical scenario for independent review.
The observer's survival is a separate narrative assumption; do not imply that a physically intense accretion environment would be safe.
16. Disk emission experiments
Preserve the D09 morphology, temporal field and geometric annulus.
Compare physically motivated emission models.
Potential candidates:
D0. Existing artistic palette and frequency approximation.
D1. Blackbody surface emission with a justified radial temperature profile.
D2. Thermal emission with local temperature variations derived consistently from the accepted material field.
D3. A physically motivated colour-corrected thermal spectrum.
D4. A documented phenomenological combination of thermal and other emission components, only if justified.
Do not assume optically thin synchrotron emission is interchangeable with an optically thick thermal photosphere.
Investigate the consistency between the selected spectrum and the existing opacity model.
For a thermalized surface, investigate the relationship between local emitted flux and effective temperature:
F = sigma T_eff^4.
If the existing D09 field modulates emissivity rather than bolometric flux, distinguish those interpretations.
Do not count the same brightness modulation twice through both the temperature and an independent emission multiplier.
Preserve the broad and intermittent structures accepted during DISK-01.
If the physical spectrum changes the visibility of those structures, document the mechanism rather than immediately redesigning the material.
17. Disk velocity and relativistic brightness asymmetry
Generate controlled comparisons showing:

* Geometry only.
* Gravitational frequency shift only, with a clearly defined control frame.
* Emitter motion effects.
* Observer motion effects.
* Complete invariant frequency ratio.
* Existing RGB approximation.
* Physically shifted spectra.

These decompositions are diagnostic; the combined invariant transformation remains the physical result.
Investigate the observed brightness and colour asymmetry between approaching and receding disk regions.
Evaluate:

* Face-on views.
* Edge-on views.
* Intermediate inclinations.
* Close approach.
* Photon-sphere vicinity.
* Horizon.
* Interior.

Do not introduce an arbitrary bright-side multiplier.
Do not assume that visually dramatic brightness asymmetry is automatically evidence of correctness.
18. Correct radiance integration across footprints
The existing lens-aware integration generally uses a centre-ray frequency factor across a mapped footprint.
That approximation may be inadequate in the strong-field and higher-order regions.
The spectral transformation is nonlinear in g and source temperature.
Investigate:

* Centre-ray spectrum transformation.
* Per-tap frequency evaluation.
* Per-subsample spectral evaluation.
* Frequency-aware source prefiltering.
* Boundary-aware reference integration.

Measure errors in:

* Direct disk images.
* Higher-order disk images.
* Critical-curve regions.
* Extended galaxy images.
* Highly stretched stellar footprints.

Do not average RGB or temperature before applying a nonlinear transformation unless the resulting approximation has been validated.
Retain the accepted RING-01/03 orbit-table and graded integration architecture.
Revisit the preserved crossing-5+ case and measure whether its composite visual significance increases under the new spectrum.
Full numerical and performance redesign remains I10, unless the spectral study reveals an immediate blocker.
19. Point-source flux and surface radiance
Keep these quantities distinct.
Extended-source surface radiance is transformed according to relativistic radiative transfer.
Its observed image flux is obtained through integration over observer solid angle.
For point stars, the accepted geometric lens magnification already accounts for the angular mapping.
Derive the correct combination of:

* Source spectral flux.
* Frequency transformation.
* Observer-frame geometric magnification.
* PSF normalization.
* Disk transmission.

Do not apply the geometric magnification twice.
Do not independently apply an additional aberration factor if it is already contained in the observer-frame Jacobian.
Use controlled point-source and extended-source tests to establish consistency.
Preserve the ability to transfer this formulation into the future forward-mapping renderer.
20. Spectral opacity and compositing
The existing disk opacity is an accepted approximation.
Investigate whether the proposed source spectra remain compatible with it.
For the initial controlled experiments, retain grey opacity where appropriate.
Document that assumption.
If wavelength-dependent opacity is scientifically necessary for a selected model, investigate it separately.
Preserve correct front-to-back ordering of disk intersections.
Do not transform already composited light using one frequency factor when the contributing emitters have different four-velocities.
Apply the appropriate spectral transformation to each contributing source.
Do not introduce full volumetric GR radiative transfer unless required by the selected physical model and demonstrated visual objectives.
21. Frequency cap investigation
The current sky renderer caps g at 4.
The actual sky frequency-shift range reaches approximately 8.22.
Compare:

* Existing capped RGB approximation.
* Existing RGB approximation without cap, using safe HDR diagnostics.
* Physically shifted spectra with the same cap.
* Physically shifted spectra without the cap.

Identify which differences originate from:

* Removing the cap.
* Correct spectral redistribution.
* Correct intensity transformation.
* Improved numerical storage.
* Display processing.

Use safe float32 reference targets.
Do not merely replace the current cap with a larger arbitrary cap.
If a computational approximation imposes a finite domain, establish a justified domain and document behaviour outside it.
Measure the actual effect on the interior blue band and rear-facing sky.
22. GPU spectral implementation
Investigate practical approaches:

* Direct spectral quadrature as a reference.
* Precomputed temperature-dependent lookup tables.
* Shifted blackbody lookup tables.
* Temperature/extinction/frequency-dependent lookup tables.
* Low-rank spectral bases.
* Compact population-mixture representations.

Measure interpolation accuracy across the complete required parameter domain.
Include extreme g and temperature combinations.
Validate against the independent float64 spectral reference.
Separate source spectral normalization from frequency-dependent observed colour and intensity.
Preserve deterministic rendering.
Do not introduce hundreds of per-ray wavelength samples into the production shader if a validated compact representation provides equivalent accuracy.
23. Visual comparison requirements
Produce matched comparisons for:

* S0/legacy RGB control.
* sky02 radiometric reference.
* sky02g cinematic reference.
* Physically shifted individual stars.
* Physically shifted diffuse sky.
* Extended galaxy spectra.
* Disk emission candidates.
* Combined scene.

Include:

* Native-resolution crops.
* Scene-linear luminance maps.
* Chromaticity maps.
* Frequency-factor maps.
* HDR clipping diagnostics.
* Bloom-off controls.
* Existing bloom-on presentation.
* Matched exposure.
* Separately labelled diagnostic exposure comparisons.

Use representative observer states from distant approach through the film end.
Include forward, lateral and rear-facing views.
Do not select the scientific model exclusively by which render looks most cinematic.
24. Temporal and spherical consistency
Generate short deterministic motion comparisons using the actual film clock.
Investigate:

* Colour changes as stars move through strong frequency gradients.
* Brightness changes of unresolved images.
* Disk filament appearance.
* Higher-order ring brightness.
* Horizon-crossing continuity.
* Temporal lookup-table interpolation.
* Sky/disk compositing.
* Spherical seams and poles.

Distinguish genuine physical brightness variation from numerical instability.
Full temporal convergence remains I7.
Do not introduce an artificial visual transition at the event horizon.
25. Performance and memory
Use the economical disk renderer for routine experiments.
Use the accepted development and quality configurations for selected acceptance comparisons.
Measure separately:

* Spectral reference cost.
* GPU spectral lookup cost.
* Additional texture memory.
* Float32 scene-target cost.
* Ordinary sky evaluation.
* Significant-star evaluation.
* Disk emission evaluation.
* Higher-order integration.
* Native 8K frame cost.

Do not perform a full final-film render.
Preserve the existing performance findings for I10.
Do not sacrifice spectral correctness solely to retain existing frame times.
Conversely, avoid computational complexity that provides no meaningful scientific or visual improvement.
26. Proposed acceptance measurements
Establish numerical objectives using:

* Independent reference uncertainty.
* Frequency-shift error.
* Absolute radiance error.
* Relative luminance error.
* Chromaticity error.
* Integrated point-source flux.
* Native-resolution display consequences.
* Temporal stability.

For spectral lookup and compact mixture experiments, begin with engineering objectives of approximately 1–2% luminance error and small chromaticity discrepancies in ordinary cases.
Derive appropriate tolerances for extreme shifts and low-radiance regions.
Do not allow relative errors in nearly dark pixels to dominate the entire assessment.
Record absolute errors and visual consequences.
These are initial engineering objectives, not universal perceptual thresholds.
Do not manipulate exposure or normalization to conceal spectral inaccuracies.
27. Preserve scope
Preserve:

* Schwarzschild spacetime.
* Existing observer trajectory.
* Accepted D09 material.
* Accepted disk geometry.
* Orbit tables.
* Graded photon-ring integration.
* Frozen astronomical catalogues.
* Existing film clock.
* Previous accepted configurations.

Do not introduce:

* Kerr spin.
* New plasma morphology.
* Speculative interior emission.
* New galaxy environment.
* Artificial photon-ring emission.
* Artificial star streaks.
* Retarded-time rendering.
* Full GPU scheduling redesign.
* Final cinematic grading.

The mandatory bloom correction remains assigned to I6.
Record any spectral consequences for that correction.
28. Regression
Run the complete CPU and OpenGL regression suites.
Verify:

* Legacy and frozen references.
* D09 reproducibility.
* SKY-01/01 and SKY-01/02 frozen configurations.
* Accepted lensing and orbit-table modes.
* Existing frequency approximation when selected.
* Deterministic spectral lookup generation.
* Frequency invariance tests.
* HDR headroom.
* Absence of silent clipping in the reference path.
* Finite scene-linear values.
* Spherical seams and poles.
* Resume functionality.
* Texture-unit allocation.
* GPU stability.

Preserve the I10 crossing-5+ and strong-field stellar convergence cases.
29. Deliverables
Create docs/LIGHT-01-01.md and a compact independent-review ZIP.
Include:

1. Existing implementation audit.
2. Scientific derivations and references.
3. Independent frequency-shift validation.
4. Actual frequency distributions.
5. HDR clipping and memory investigation.
6. Independent CPU spectral reference.
7. Colour-science validation.
8. Individual stellar spectrum experiments.
9. Diffuse population spectral representation.
10. Extended galaxy spectral experiments.
11. Proposed physical accretion scenario.
12. Disk emission candidates.
13. Relativistic brightness asymmetry comparisons.
14. Frequency-aware footprint integration.
15. Frequency-cap investigation.
16. Native visual comparisons.
17. Motion comparisons.
18. Performance and memory measurements.
19. Regression logs.
20. Recommended next iteration.

Update PROJECT_CONTEXT.md, DECISION_LOG.md, CURRENT_STATE.md, PHYSICS.md, BENCHMARKS.md and other applicable project records.
Record independent I4 acceptance separately from new experimental findings.
30. Project philosophy
Quality takes precedence over iteration count.
There is no arbitrary iteration limit.
Every iteration must deliver meaningful scientific, visual, numerical, architectural or diagnostic progress.
Do not mistake physically accurate frequency transformation for physically accurate source emission: both must be investigated.
Do not confuse visible brightness with bolometric luminosity.
Do not preserve artistic colours at the expense of scientific correctness merely because they are familiar.
Do not sacrifice visual coherence by making undocumented physical assumptions.
Stop for independent review before proceeding to LIGHT-01/02 or closing I5.
```

## 2026-12-11 · LIGHT-01 / 02 — Physical source spectra, accretion scenario and thermal material refinement

- **Received:** 2026-12-11, pasted into the Claude Code session; work on branch `light-01-iteration-02` from `d1006fc`.
- **Status:** delivered on 2026-12-11; accepted by the independent review (recorded in the LIGHT-01 / 03 brief below, section 1). I5 remains open. See [LIGHT-01-02.md](docs/LIGHT-01-02.md).

```text
LIGHT-01 / Iteration 02 — Physical source spectra, accretion scenario and thermal material refinement
1. Independent review decision
LIGHT-01/01 is accepted.
The independent reviewer accepts:

* Covariant frequency-shift conventions.
* Independent Painlevé–Gullstrand four-momentum reference.
* Relativistic spectral transport.
* Frequency-space and wavelength-space transformations.
* Blackbody temperature-shift identity.
* Official CIE colour-matching functions.
* Source-frame extinction.
* Fixed source-frame photometric normalization.
* Point-source magnification and spectral transport formulation.
* Float32 scene-linear reference target.
* Explicit HDR clipping diagnostics.
* Removal of the arbitrary production frequency cap in the spectral path.
* Individual-source spectral lookup architecture.
* Deterministic spectral table generation.

The direction-dependent diffuse spectral representation is accepted as the preferred development architecture, subject to spatial convergence validation.
Preferred provisional spectral configuration:

* sky_model=sky02gs.
* disk_spectral=D2.
* scene_f32=True.
* No artificial frequency cap.
* Preserve the validated lookup domain and add explicit out-of-domain diagnostics.

This is a development candidate, not the final production configuration.
The proposed physical scenario and D2 emission model remain provisional.
Preserve D0, D1, D2 and D3.
Preserve the golden D09 palette as an artistic alternative and frozen comparison reference.
Keep the interactive default unchanged.
I5 remains open.
2. Independent visual findings
The reviewer accessed the 350-entry archive, inspected the principal disk comparisons, scenario-temperature comparison, strong-field crops, horizon and interior panoramas, and successfully decoded all four 60-frame motion comparisons.
The principal findings:

* The spectral sky is preferable to the legacy RGB approximation.
* The near-critical blue band becomes whiter and reveals warm spectral structures.
* The redshifted rear sky becomes substantially darker.
* The thermal disk's blue-white appearance is physically motivated for the tested scenario.
* D1 preserves more of the accepted D09 material structure.
* D2 and D3 substantially reduce the visibility of fine plasma filaments.
* Some sections of the thermal disk resemble smooth blue ribbons rather than complex luminous plasma.
* The cooler 16,400 K scenario retains more apparent filament contrast than the hotter scenarios.
* Existing strong-field stellar fallback defects remain visible and must not be confused with physically correct extended stellar images.
* Actual headset validation has not occurred.

The reviewer does not reject the thermal emission model because it changes the familiar golden appearance.
However, the material interpretation and presentation must be investigated before permanently adopting D2.
3. Primary objectives
A. Validate and improve stellar atmosphere spectra.
B. Establish the angular accuracy of the diffuse spectral representation.
C. Correct and complete the physical accretion scenario analysis.
D. Determine whether D09's procedural field should be interpreted solely as thermal-flux modulation.
E. Develop a more convincing physically motivated thermal disk appearance.
F. Clarify the scientific and artistic presentation conventions.
G. Preserve the accepted numerical transport architecture.
Do not repeat broad frequency-shift derivations unless a new defect is discovered.
Do not undertake final cinematic grading or the full I10 scheduling redesign.
4. Freeze LIGHT-01/01
Record reproducible configurations for:

* Legacy sky02g + D0.
* Spectral sky + D0.
* Spectral sky + D1.
* Spectral sky + D2.
* Spectral sky + D3.
* Cooler and hotter physical scenarios.
* Capped and uncapped spectral controls.
* Float32 reference path.

Record spectral asset hashes, generation parameters and source references.
Preserve all previous D09, SKY and RING configurations.
Preserve the I10 strong-field stellar convergence and crossing-5+ failing cases.
5. Correct the physical scenario calculations
The report quotes approximately 3 × 10³⁹ W for a 10⁹ solar-mass black hole at 3% of Eddington.
Using L_Edd ≈ 1.26 × 10³¹ W per solar mass, the corresponding luminosity is approximately 3.78 × 10³⁸ W.
Determine whether the discrepancy exists only in the written report or also affects the numerical scenario calculations.
Independently verify:

* Eddington luminosity.
* Accretion rate.
* Radiative efficiency.
* Page–Thorne temperature normalization.
* Peak effective temperature.
* Local emitted surface flux.
* Total emitted luminosity.
* Luminosity escaping to infinity, where relevant.
* Visible-band luminosity.
* Tidal acceleration.
* Physical size and time scales.

Distinguish:

* L/L_Edd.
* Mass accretion rate relative to a defined Eddington accretion rate.
* Full theoretical disk luminosity.
* Luminosity emitted by the modelled 6–18 r_g annulus.

Do not silently equate these quantities.
Correct the report and scenario data where necessary.
6. Refine the scientific scope of the accretion scenario
Compare the existing candidate scenarios:
A. 10⁸ solar masses, 10% Eddington, approximately 70,000 K.
B. 10⁹ solar masses, 3% Eddington, approximately 29,000 K.
C. 10¹⁰ solar masses, 3% Eddington, approximately 16,400 K.
B remains the preferred provisional scenario.
C remains a serious alternative because it preserves greater visible material contrast.
Investigate the physical validity of the thin-disk approximation for each.
Do not treat 1% of Eddington as a universal transition between optically thick disks and radiatively inefficient accretion.
Document the assumptions affecting:

* Disk optical thickness.
* Effective temperature.
* Scattering-dominated photospheres.
* Disk thickness.
* Accretion state.
* Radiative efficiency.
* Black hole mass.
* Environmental plausibility.

Restrict conclusions about blue-white disk colour to the actual models and parameter ranges tested.
Do not make universal claims about every possible optically thick accretion disk.
7. Physical scale and narrative implications
For the proposed billion-solar-mass black hole, the horizon radius is approximately 19.7 AU.
The modelled emitting annulus extends to approximately 178 AU.
Calculate:

* Horizon diameter.
* Disk dimensions.
* Proper time along the accepted radial infall.
* Proper time from the event horizon to the film endpoint.
* Orbital periods across the disk.
* Relationship between physical dynamical times and the existing film clock.

Do not change the cinematic trajectory in this iteration.
Record the actual time compression for I8.
The current five-minute film is a compressed representation of the physical journey.
Preserve the distinction between surviving tidal forces and surviving the radiation environment.
Do not describe the journey as physically survivable without qualification.
8. Outer disk extent feasibility
Our existing annulus ends at 18 r_g.
That boundary predates the selection of a physical thin-disk scenario.
Investigate whether the omitted cooler outer disk contributes significant visible light.
Perform controlled analytical or inexpensive rendering experiments for:

* Existing 6–18 r_g annulus.
* Extended Page–Thorne profile to 30 r_g.
* Extension to 60 r_g.
* Further extension where physically justified.

Use physically consistent temperature and surface-flux normalization.
Measure:

* Bolometric luminosity fraction.
* Visible luminosity fraction.
* Radial contribution to observed light.
* Effect on the apparent disk silhouette.
* Background occultation.
* Contribution to direct and higher-order images.
* Effect on the selected observer trajectory.

These are diagnostics, not authorization to replace the accepted disk geometry.
If the outer disk is materially important, present architectural alternatives:

* Explicitly model only the luminous inner disk and disclose that scope.
* Add a physically justified outer emission component.
* Adopt another scientifically coherent scenario.

Do not silently alter accepted geometry.
Any future annulus extension must account for reach-table regeneration, occultation, orbit integration and earlier validation assumptions.
9. Stellar atmosphere spectral library
The blackbody-versus-Pickles study establishes significant errors in some stellar types under strong frequency shifts.
Investigate atmosphere spectra using appropriate existing empirical or theoretical libraries.
Compare:

* Blackbody reference.
* Stellar-type atmosphere templates.
* Temperature-interpolated templates.
* Temperature and luminosity-class interpolation where practical.

The existing stellar catalogue retains population type as well as effective temperature.
Do not assume that temperature uniquely determines a stellar spectrum.
Include representative dwarfs, giants and supergiants.
Investigate the significance of:

* Surface gravity.
* Ultraviolet line blanketing.
* Balmer discontinuity.
* Molecular absorption.
* Infrared spectral structure.
* Representative metallicity.

Use a scientifically justified approximation appropriate for the fictional population.
Do not introduce a detailed parameter grid without demonstrated benefit.
Record actual sources, wavelength coverage, limitations and asset licences.
10. Spectral wavelength coverage
The actual frequency-shift range requires emitted wavelengths of approximately 137 nm to 6.8 µm.
The Pickles library does not fully cover that complete interval for every stellar type.
Investigate:

* Available empirical coverage.
* Atmosphere-model coverage beyond Pickles.
* Infrared extrapolation.
* Smooth matching between measured and modelled spectra.
* Sensitivity to the ultraviolet tail.
* Molecular features in cool stars.
* Extreme redshift and blueshift.

Do not treat a blackbody tail as a validated stellar atmosphere spectrum merely because it joins smoothly.
Quantify extrapolation uncertainty.
Validate the physical source spectra before building GPU lookup tables.
11. Atmosphere-template importance
Evaluate atmosphere versus blackbody differences using the actual catalogue and film states.
Report:

* Individual-source luminance and chromaticity.
* Integrated population radiance.
* Brightest visible individual sources.
* Galactic-plane appearance.
* Rear-facing sky.
* Interior critical-curve region.
* Extended galaxy components.
* Absolute radiance differences.
* Relative errors.
* Display consequences.

The extreme relative errors of very cool redshifted stars may correspond to negligible absolute radiance.
Do not select model complexity solely from maximum relative errors.
However, do not retain a simpler model solely because the affected region is dark.
If atmosphere templates improve the population-level result at essentially unchanged shader cost, prefer them.
12. Source-frame photometric normalization
The current renderer uses CIE Y as its effective source magnitude normalization.
Investigate whether adopting a tabulated Johnson V response materially changes the existing population's photometric interpretation.
Preserve the frozen catalogue and its original normalization as a control.
Compare:

* Existing Y-normalized catalogue.
* Physically calibrated V-band normalization.
* Colour-dependent differences.
* Rest-frame flux conservation.
* Shifted spectra.

Do not silently change stellar apparent magnitudes.
Do not renormalize a shifted source to its original visible brightness.
If the existing approximation is adequate, document its colour term and retain it.
13. Extinction law refinement
The source-frame extinction architecture is accepted.
The extrapolation beyond 3.3 µm remains a limitation.
Investigate appropriate infrared extinction references over the wavelength range required by the film.
Include:

* Existing CCM/O'Donnell extrapolation.
* Alternative infrared prescriptions.
* Highly obscured stellar populations.
* Diffuse population spectra.
* Extended galaxy components.

The most heavily obscured populations may become relatively important under strong blueshift.
Quantify actual scene consequences rather than assuming the absolute extinction coefficient is always negligible.
Preserve the effective distant-source approximation.
Do not introduce distributed relativistic dust transfer.
14. Diffuse spectral angular convergence
The adopted population representation uses 256 × 128 direction samples and 64 frequency samples.
Its frequency interpolation error is well characterised.
Angular interpolation is not yet sufficiently validated.
Compare:

* 256 × 128.
* 512 × 256.
* Selected finer regional or direct population-mixture references.
* Adaptive angular representations, only if justified.

Include:

* Galactic centre.
* Dust lanes.
* Galactic poles.
* Highly obscured regions.
* Sharp extinction gradients.
* Strongly blueshifted near-critical regions.
* Multiple catalogue seeds where appropriate.

Measure:

* Absolute and relative luminance errors.
* Chromaticity.
* Angular gradients.
* Display differences.
* Integrated regional radiance.
* Memory and performance.

Do not assume smooth spectral ratios in the regions where dust extinction varies rapidly.
Investigate whether multiplying a high-resolution rest luminance map by a coarser interpolated spectral factor introduces meaningful errors.
Validate the mean-map and genuinely unresolved populations independently.
15. Diffuse spectral filtering
Investigate whether the current ordering of population spectral interpolation and spatial filtering is sufficient.
A large lens footprint may span source regions with different spectra and extinction distributions.
The desired quantity is the integrated shifted radiance across that footprint.
Compare:

* Current rest-radiance mip × centre spectral factor.
* Frequency-specific radiance integration.
* Spectral-factor-aware filtering.
* Selected directly integrated references.

Do not multiply separately averaged quantities without investigating their correlation.
Evaluate ordinary and strongly stretched footprints.
If the approximation remains visually adequate, document its bounds and retain the simpler representation.
Preserve source accounting: no source may appear twice or disappear from every representation.
16. GPU lookup validation
Retain the current logarithmic luminance and chromaticity representation as the initial control.
Validate new tables against the independent CPU float64 spectral reference.
Atmosphere spectra contain sharper features than blackbodies, so the previous frequency resolution may not remain adequate.
Measure:

* P95 and P99 luminance errors.
* Maximum luminance errors.
* Absolute errors for faint sources.
* Chromaticity.
* Interpolation at cell boundaries.
* Full supported temperature, extinction and g domains.
* Actual catalogue parameter coverage.
* Clamped source parameters.
* Out-of-domain frequency samples.

The previous random validation covered A_V up to 6, while the catalogue and table support additional extinction values.
Validate the complete used domain.
Investigate the 14 catalogue stars below the 2,000 K table floor.
Correct or explicitly bound their treatment.
Retain the old cap as a diagnostic control only.
17. Interpret the D09 field physically
D09 was constructed as a procedural evolving material model.
D2 interprets its local modulation entirely as bolometric thermal-flux variation:
T_local = T_base × m^(1/4).
This is a reasonable thermalized-photosphere interpretation, but not the only possible material model.
Audit the physical meaning of the existing D09 channels.
Determine whether they should represent:

* Local energy dissipation.
* Effective temperature variation.
* Surface filling factor.
* Emissivity variation.
* Photospheric structure.
* Optical-depth variation.
* Scattering effects.
* A phenomenological combination.

Do not arbitrarily reinterpret a channel to make the image more attractive.
Record which interpretations are physically motivated and which remain artistic.
18. Thermal material experiments
Preserve the accepted D09 morphology and flow field.
Compare:

* D0: original golden artistic palette.
* D1: thermal spectrum with emissivity modulation.
* D2: thermal flux modulation.
* D3: colour-corrected thermal flux.
* A justified mixed thermal/material interpretation.
* A limited photospheric or viewing-angle emission experiment if scientifically motivated.

Investigate physically plausible temperature fluctuations and their effect on local visible contrast.
Possible additional considerations:

* Subpixel filling fractions.
* Limb darkening or brightening.
* Scattering-dominated atmosphere.
* Physically motivated colour corrections varying with temperature.
* Surface-temperature inhomogeneity.

Do not introduce new plasma morphology.
Do not introduce an arbitrary filament contrast multiplier.
Do not count local energy modulation twice through temperature and a separate emissivity multiplier.
Any candidate must document its bolometric energy interpretation.
If a model is phenomenological, label it as such.
19. Preserve visible material quality
Compare the selected thermal material candidates at approximately:

* 16,400 K.
* 29,000 K.
* 70,000 K.

Generate matched close-up crops and ordinary viewing-scale images.
Measure:

* Local log-luminance contrast.
* Multi-scale spatial spectra.
* Fine filament visibility.
* Large-scale intermittent structures.
* Brightness asymmetry.
* Radial temperature structure.
* Temporal material coherence.
* Energy normalization.

D2 reduced the measured local detail contrast from 0.90 to 0.69.
The objective is not necessarily to restore the exact D0 value.
The objective is to establish a physically defensible material representation that remains visually convincing.
Do not optimize numerical contrast measurements independently of actual rendered appearance.
20. Preliminary display experiments
Final cinematic grading remains I6.
Limited display experiments are authorized now because the intrinsic thermal disk is difficult to assess through the legacy display settings.
Compare:

* Existing D65 presentation.
* Neutral white-balance controls.
* Disk-oriented white balance.
* A restrained warm cinematic grade.
* Matched luminance controls.
* Bloom off.

Distinguish:

* Physical spectral radiance.
* White balance.
* Gamut mapping.
* Exposure.
* Artistic colour grading.

Do not modify the physical source spectrum to obtain a desired screen colour.
Do not present a deliberately warm grade as an intrinsically golden thermal disk.
Preserve the scene-linear reference outputs.
Do not implement final bloom or adaptive exposure during this iteration.
21. Absolute disk-to-sky brightness
The physical disk-to-sky surface-brightness ratio is vastly greater than our existing presentation ratio.
Explicitly compare:
A. Physically calibrated scene radiance where possible.
B. Literal single-exposure diagnostic.
C. Existing independently scaled disk and sky.
D. A documented scientific-visualization presentation transform.
The project intends a scientifically grounded immersive visualization rather than a claim of literal unaided human-eye perception.
Preserve meaningful relative brightness and spectral transformations within each source representation.
Document every independent source normalization and presentation gain.
Investigate whether the physical calibration changes any interpretation of stellar or disk occultation.
Do not imply that ordinary global tone mapping can preserve the visibility of both sources without a substantial dynamic-range compromise.
Final presentation selection remains I6.
22. Frequency-aware footprint integration
The previous study found the centre-g-per-part approximation adequate for most tested hot-disk cases.
Repeat selected difficult cases using the refined source and material models.
Include:

* Strong temperature variation.
* Actual D09 field rather than profile-only controls.
* Inner zero-torque edge.
* Higher-order disk images.
* Highly stretched stellar footprints.
* Structured galaxy images.

Compare centre g, per-part g and independent reference integration where necessary.
If the cooler physical scenario is selected, the inner-edge errors may become more significant.
Implement targeted per-part or per-tap g refinement only if justified.
The preserved crossing-5+ failing case must be evaluated directly using representative new spectral conditions.
Do not infer its final composite significance exclusively from an approximate power-law response in g.
23. HDR and negative RGB handling
Retain float32 as the spectral reference path.
The report states that half-float storage flushes most negative spectral components to zero.
Investigate the actual mechanism:

* Format conversion.
* Values below representable magnitude.
* Shader clamp.
* Post-processing clamp.
* Texture copy.
* Gamut handling.
* Hardware behaviour.

Half-float is a signed representation; negative values alone are not a reason for zeroing them.
Preserve physically valid XYZ or equivalent scene-linear accumulation.
Do not clamp individual source RGB components merely to simplify the display pipeline.
Repeat HDR stress tests with the refined stellar atmosphere spectra and thermal material.
Measure per-sample maxima and accumulated values.
Check the copy into the display and bloom buffers.
The mandatory bloom sampling correction remains I6.
24. Dedicated inclination sweep
The previous iteration used the existing film's effective viewing angles.
Generate controlled thermal-disk comparisons at:

* Face-on.
* Moderately inclined.
* Existing inclination.
* Nearly edge-on.

Preserve the same intrinsic disk.
Use controlled observer states and explicitly identify any non-film diagnostic camera.
Ensure frequency transformations are properly defined for the diagnostic camera rather than silently disabled.
Measure:

* Relativistic brightness asymmetry.
* Colour variation.
* Direct and higher-order image appearance.
* Material visibility.
* Viewing-angle emission effects.

Do not change the film trajectory based solely on these experiments.
The sweep should improve understanding of the source model and future Cosmic Engine reuse.
25. Temporal validation
Generate short matched motion sequences for promising candidates.
Include:

* Ordinary approach.
* Close material view.
* Photon-sphere passage.
* Horizon crossing.
* Interior rear sky.
* Film end.

Measure:

* Per-pixel luminance stability.
* Local chromaticity stability.
* Stellar image continuity.
* Filament coherence.
* Lookup interpolation continuity.
* Higher-order image behaviour.

Do not rely exclusively on whole-frame mean luminance.
Distinguish genuine physical motion from numerical variation using appropriate reference comparisons.
Full-film temporal convergence remains I7.
26. Performance and memory
Measure:

* New source-table memory.
* Population spectral-table memory.
* Asset generation time.
* GPU lookup overhead.
* Peak VRAM.
* Native 8K economical frame cost.
* Selected strong-field cost.
* Float32 scene storage.
* Any additional material evaluation.

Preserve the RTX 3050 benchmark environment.
Do not undertake I10's full scheduling redesign.
Retain the exact stellar hybrid and its known limitations.
Do not sacrifice source accuracy merely to reduce a lookup table by a few MiB.
Do not introduce expensive source models that provide no meaningful scientific or visual benefit.
27. Acceptance objectives
The iteration should establish:

* Corrected physical scenario calculations.
* A justified physical scenario or a clearly narrowed selection.
* Appropriate treatment of stellar atmosphere spectra.
* Documented wavelength extrapolation.
* Validated diffuse angular representation.
* Reliable source normalization.
* A convincing physically motivated thermal material.
* Explained and validated local contrast behaviour.
* Correct HDR and signed-colour handling.
* A clear distinction between physical radiance and presentation.
* A sufficiently mature spectral architecture for I5 acceptance.

Do not require another iteration merely because a candidate is less visually familiar than D0.
Do not accept a candidate merely because it is more visually attractive.
Both scientific credibility and immersive quality matter.
28. Preserve scope
Preserve:

* Schwarzschild spacetime.
* Existing observer trajectory and film clock.
* D09 morphology.
* Accepted optical geometry.
* Orbit-table architecture.
* Graded higher-order integration.
* Frozen astronomical catalogues.
* Existing sky environment and galaxy geometry.
* Existing production configurations.

Do not introduce:

* Kerr spin.
* Retarded-time rendering.
* New plasma simulations.
* Arbitrary photon-ring emission.
* New galaxy environment.
* Broad GPU scheduling redesign.
* Final cinematic grading.
* Unapproved production disk-geometry changes.

The outer disk study is diagnostic only.
29. Regression and deliverables
Run the complete CPU and OpenGL suites.
Preserve all frozen references.
Validate:

* Spectral-table determinism.
* Source-frame normalization.
* Frequency-shift invariance.
* HDR clipping diagnostics.
* Signed colour.
* Spherical seams and poles.
* Resume functionality.
* Texture-unit allocation.
* GPU stability.

Create docs/LIGHT-01-02.md and an independent-review ZIP.
Include:

1. Corrected physical scenario calculations.
2. Physical scale and time analysis.
3. Outer disk extent study.
4. Stellar atmosphere comparisons.
5. Wavelength coverage and extrapolation.
6. Photometric and extinction validation.
7. Diffuse spectral angular convergence.
8. Spectral filtering validation.
9. GPU lookup accuracy.
10. D09 material interpretation.
11. Thermal material candidates.
12. Scenario-temperature comparisons.
13. Preliminary display comparisons.
14. Physical versus presentation brightness.
15. Frequency-aware integration.
16. HDR and negative-component findings.
17. Inclination sweep.
18. Native visual comparisons.
19. Motion samples.
20. Performance measurements.
21. Raw regression logs.
22. Recommended final physical and material scenario.
23. Remaining limitations and next steps.

Update PROJECT_CONTEXT.md, DECISION_LOG.md, CURRENT_STATE.md, PHYSICS.md, BENCHMARKS.md and applicable repository records.
Quality takes precedence over iteration count.
Every additional experiment must deliver meaningful scientific, visual, numerical or architectural progress.
Stop for independent review before closing I5 or proceeding to I6.
```

## 2026-12-11 · LIGHT-01 / 03 — Spectral consolidation and final I5 acceptance

- **Received:** 2026-12-11, pasted into the Claude Code session; work on branch `light-01-iteration-03` from `b2763f7`.
- **Status:** delivered on 2026-12-11; accepted by the independent review (recorded in the CINEMA-01 / 01 brief below, section 1), which completes I5 within the current scope. See [LIGHT-01-03.md](docs/LIGHT-01-03.md).

```text
LIGHT-01 / Iteration 03 — Spectral consolidation and final I5 acceptance
1. Independent review decision
LIGHT-01/02 is accepted.
The independent reviewer accessed the 151-entry archive, verified the bundled report against the separately uploaded Markdown report, inspected the principal thermal material, inclination, sky and display comparisons, checked selected numerical JSON files and regression logs, and decoded all six motion files successfully.
Accepted:

* Corrected physical scenario calculations.
* ATLAS9 and PHOENIX stellar atmosphere architecture.
* Stellar luminosity-class representation.
* Temperature-floor corrections.
* Source-frame photometric normalization.
* Revised infrared extinction law.
* Linear spectral coefficient maps.
* Twelve-function diffuse spectral basis.
* D5 phenomenological thermal material.
* Energy-normalised flux modulation.
* Radiance-aware filtering.
* Scattering limb-law approximation.
* Per-part frequency evaluation.
* Float32 scene-linear reference.
* Explicit clipping and lookup-domain diagnostics.
* Explanation of half-float negative-component underflow.

Preferred physical reference:

* Scenario B.
* Schwarzschild black hole.
* Mass = 10^9 solar masses.
* L/L_Edd = 0.03.
* Page–Thorne baseline T_max = 29,225 K.
* D5 material.
* disk_flux_power=2.
* disk_limb=true.
* disk_part_g=true.
* disk_radiance_filter=true.
* sky_model=sky02ga.
* scene_f32=true.
* No artificial frequency cap.

Retain scenario C, 10^10 solar masses and T_max = 16,434 K, as a configurable alternative.
Retain D0 as the frozen artistic reference.
A warm cinematic grade may subsequently be applied to D5's physically transported radiance. This must remain distinct from altering the physical source spectrum.
These are the reviewer's recommended development choices, subject to owner approval.
Keep the interactive default unchanged.
I5 remains open for one focused consolidation iteration.
2. Primary objectives
A. Validate the physical and numerical consequences of D5's strongest thermal fluctuations.
B. Close the limited outstanding stellar-parameter and spectral-table questions.
C. Establish adequate colour accuracy for radiance-filtered thermal mixtures.
D. Verify the complete recommended configuration.
E. Freeze the final I5 developmental reference and prepare the I6 handover.
Do not repeat broad frequency-shift derivations, stellar population redesigns, material morphology experiments or physical scenario searches without evidence of a new significant defect.
3. Freeze LIGHT-01/02
Create explicit reproducible references for:

* D0 legacy.
* LIGHT-01/01 spectral configurations.
* Refined atmosphere sky with D2.
* D5 scenario B.
* D5 scenario C.
* Radiance-filtered and superseded field-filtered D5.
* Float32 reference targets.
* Selected preliminary display transformations.

Record configuration digests, material field parameters, atmosphere assets, spectral table keys, coefficient maps and generation requirements.
Preserve all existing D09, SKY, LENS and RING references.
4. D5 physical fluctuation audit
D5 is accepted as a phenomenological thermal model, not a first-principles plasma simulation.
Its local flux follows:
F_local = F_PageThorne(r) * m^2 / mean(m^2).
The report establishes that the brightest 0.1% of texels can exceed approximately 85 times their reference mean flux.
At the baseline temperature maximum, this implies local effective temperatures approaching 89,000 K.
Investigate:

* Local effective-temperature distributions.
* Flux-weighted temperature distributions.
* Peak temperatures.
* Fraction of bolometric energy in the hottest regions.
* Local surface-flux extremes.
* Applicability of the thermal photosphere approximation.
* Temperature-dependent scattering and colour correction.
* Whether the strongest fluctuations remain compatible with a thin emitting surface.
* Spatial extent and persistence of the extreme patches.

Do not extrapolate the one-zone steady disk model into a definitive statement about transient local vertical structure.
Evaluate the limitations explicitly.
The cited quasar inhomogeneity literature motivates thermal fluctuations but does not independently validate D5's amplitude or spatial and temporal scales.
5. Energy normalization across radius and time
Verify the claim that D5 preserves the Page–Thorne flux per ring.
Establish exactly how mean(m^2) is obtained:

* Global mean.
* Per-ring mean.
* Per-frame mean.
* Ensemble mean.
* Fixed normalization.

These are not interchangeable.
Measure radial and global bolometric flux conservation across:

* Several radii.
* Multiple material seeds.
* Representative film times.
* Long-duration field evolution.
* Different footprint sizes.

Investigate whether the normalization introduces artificial global brightness changes or correlations.
If the existing normalization is sufficient, retain it.
If not, adopt the simplest correction that preserves temporal coherence and the intended mean radial flux profile.
Do not independently renormalize visible radiance to conceal physical differences.
6. Local atmosphere and colour-correction feasibility
Scenario B has a baseline maximum effective temperature of approximately 29,225 K, but D5's local temperatures can be substantially greater.
Compare:

* Accepted D5 blackbody emission.
* D5 with locally evaluated temperature-dependent f_col.
* Selected physically motivated atmosphere approximations where warranted.

Preserve bolometric energy when applying colour corrections.
Validate the scattering limb-law normalization.
Investigate whether a single limb law remains an adequate approximation across the temperature distribution.
Do not implement a complete vertical radiative-transfer solver.
The objective is to determine whether the existing approximation is sufficiently credible and visually accurate.
If local colour corrections produce negligible meaningful improvements, document that and retain D5.
7. Radiance filtering consolidation
Radiance-aware filtering is accepted.
Make it available consistently for all thermal material models, including D2.
The existing D5 representation stores luminance responses at four reference temperatures and reconstructs a blackbody colour of equivalent brightness.
This correctly improves visible-light averaging but does not exactly preserve the chromaticity of mixed-temperature spectra.
Investigate:

* Existing four-reference-temperature representation.
* Additional reference temperatures where justified.
* Directly filtered linear XYZ or another compact linear colour representation.
* A small spectral or colour basis representation, if useful.

Use independently integrated temperature mixtures as references.
Include:

* Ordinary hot inner-disk regions.
* Extreme D5 temperature fluctuations.
* Cool inner-edge regions.
* Minified direct disk images.
* Elongated higher-order footprints.
* Scenario B and C.
* The full observed gT range.

Measure integrated radiance, chromaticity, native display differences, memory and performance.
Do not add a substantially more expensive representation for a visually negligible discrepancy.
Keep the existing successful radiance filter as the control.
8. Stellar parameter consistency
The temperature floors corrected 14 extreme sub-2,000 K supergiants and affected 2,315 stars overall.
The frozen catalogue remains unchanged.
Perform a limited astrophysical consistency audit of the corrected spectral source parameters.
Use:

* Absolute magnitude.
* Effective temperature.
* Luminosity class.
* Model bolometric correction.
* Implied bolometric luminosity.
* Implied stellar radius.

Identify implausible combinations that could dominate the strongly blueshifted visible light.
Evaluate consistency between:

* Explicit individual stars.
* The resolved-star mean representation.
* The statistically generated unresolved population.
* Galaxy composite populations where applicable.

Ensure the same temperature-floor and atmosphere conventions are applied consistently wherever the equivalent populations are represented.
Preserve catalogue identities and apparent magnitudes unless a specific correction is independently justified.
Do not undertake another broad catalogue redesign.
9. Refined sky attribution
The new sky exhibits conspicuous warm and orange structures near the critical region.
Establish their physical and numerical origin.
Compare controlled variants that isolate:

* Stellar atmosphere spectra.
* Temperature floors.
* Infrared extinction.
* Linear spectral coefficient maps.
* Galaxy composite spectra.
* Display gamut handling.

Identify the stellar populations contributing most strongly to the warm features.
Confirm that the features are not caused by:

* Out-of-domain lookups.
* Temperature interpolation.
* Incorrect luminosity-class decoding.
* Double extinction.
* Negative-channel clamping.
* Mean-map accounting errors.

Preserve the warm features if they are explained by the underlying spectra and transfer.
Do not alter their colours merely to make the scene resemble the legacy blue sky.
10. Final spectral lookup and filtering checks
The adopted source table achieves good light-weighted accuracy, despite large relative errors for nearly dark cool sources.
Complete only targeted validation of:

* Extreme-redshift hot-star spectra.
* The actual atmosphere-library temperature boundaries.
* Parameter extrapolation, if any.
* Full catalogue packing and decoding.
* Spectral source normalization.
* Basis reconstruction positivity and signed colour.
* Bright-source and mean-map consistency.
* Actual strong-field elongated footprints.

For the linear coefficient maps, distinguish exact linear filtering of the represented basis at fixed g from approximations caused by varying g, spherical sampling and finite angular resolution.
Do not reopen the twelve-function basis selection without evidence of a significant defect.
Record residual uncertainties in stellar metallicity and infrared extinction.
11. Outer disk — mandatory I8 investigation
The current 6–18 r_g annulus represents only approximately 28.6% of the theoretical full disk's bolometric emission and 9.1% of its visible output in scenario B.
The outer-disk investigation establishes that extending the disk to 60 r_g increases observed disk light approximately:

* 8.1 times at the film start.
* 5.1 times at 30 r_g.
* 1.37 times at 14 r_g.
* 1.23 times near the photon sphere.
* 1.27 times at the film end.

This is a major film-composition question, not a negligible omitted component.
Do not change the accepted disk geometry during I5.
Create a mandatory I8 work item to investigate:

* Existing compact inner disk.
* Extended Page–Thorne outer emission.
* Continuous temperature profile.
* Physically motivated outer boundary.
* Lower-cost material representation at large radii.
* Smooth transition from detailed D09 inner material.
* Updated orbit reach and occultation.
* Effect on the complete observer journey.
* Effect on sky visibility and neighbouring galaxy.
* Physical and cinematic colour variations.
* Performance and VR composition.

Do not permanently decide to omit the outer disk solely to preserve the initial appearance.
Retain the current annulus as the I5 reference.
I6 grading will be provisional until the final geometry and composition are selected during I8.
12. Physical scale and disk clock
Record scenario B as the preferred physical reference.
Preserve the existing cinematic trajectory for now.
Carry to I8:

* Actual proper infall times.
* Nonuniform cinematic time compression.
* Local physical orbital periods.
* The procedural material clock's approximately 5.1-fold mismatch with the Keplerian angular velocity at the inner edge.
* Whether material pattern motion should follow the gas, represent a distinct physical pattern speed, or remain a disclosed cinematic approximation.

Do not imply the observer survives the physical radiation environment.
Do not change the film clock in this iteration.
13. HDR and signed colour
Retain the float32 scene-linear path.
Repeat selected stress cases with the final spectral and material representation.
Verify:

* Maximum pre-storage radiance.
* No hidden shader clamps.
* No non-finite samples.
* No lookup-domain violations.
* Signed linear colour preservation.
* Accumulation correctness.
* Scene-target and display-copy behaviour.

The half-float underflow investigation is accepted and does not need repeating.
The final bloom and display pipeline remain I6 responsibilities.
Preserve the physical-radiance calibration diagnostic, including the small disk-edge leakage observed under the literal disk-to-sky brightness ratio.
14. Temporal and performance confirmation
Generate a small set of matched motion comparisons for the final candidate.
Use representative:

* Close material view.
* Photon-sphere passage.
* Horizon crossing.
* Film endpoint.

If no material or spectral representation changes, do not regenerate an extensive duplicate motion suite.
Measure local luminance and chromaticity against appropriate references.
Preserve the reported rear-sky and strong-field temporal discrepancies for I7 and I10.
Record:

* Native 8K warm-frame cost.
* Peak GPU memory.
* Spectral asset generation cost.
* Additional radiance-filtering costs.
* Final quality-reference configuration.

Do not perform a complete film render or an architectural GPU redesign.
15. I6 handover requirements
I6 must evaluate cinematic presentation using the accepted physical spectral configuration.
Mandatory investigations:

* Correct bloom prefiltering before half-resolution blur.
* Elimination of star-halo bar artefacts.
* Flux and subpixel-phase stability.
* Float32 or appropriately scaled bloom storage.
* Explicit gamut mapping.
* Negative linear-colour handling.
* Scene-linear to display transformation.
* Highlight roll-off.
* Fixed white balance.
* Partially neutralised blue-white presentation.
* Disk-neutral white balance.
* Restrained warm artistic grade.
* Exposure and disk-to-sky presentation ratio.
* Dark rear-hemisphere visibility.
* Spherical seam and pole consistency.
* VR-appropriate post-processing.
* Preliminary video encoding consequences.

Do not present a golden cinematic grade as the intrinsic colour of scenario B.
The independent reviewer visually prefers a partially neutralised blue-white presentation as the starting point, but final presentation remains undecided.
Preserve a raw physical-colour reference.
Document the separate exposure of the disk and sky as a scientific-visualization choice.
16. Outstanding I10 requirements
Preserve:

* Strong-field stellar convergence failure.
* 4,096 versus deeper explicit-star comparisons.
* Forward-mapping stellar proof of concept.
* Robust image-branch enumeration requirement.
* Significant-source occultation.
* Crossing-5+ numerical defect.
* Higher-order image integration and scheduling.
* Final production GPU optimization.

The new thermal disk reduces the visual significance of crossing-5+, but this does not resolve its numerical error.
Do not close these requirements merely because the complete display difference is small.
17. Regression and final configuration
Run complete CPU and OpenGL regression suites.
Verify frozen controls.
Produce a named reproducible final I5 configuration with:

* Physical scenario B.
* D5 material or a demonstrably improved consolidated D5 variant.
* Refined atmosphere sky.
* Radiance-aware material filtering.
* Per-part frequency evaluation.
* Float32 scene-linear storage.
* No artificial frequency cap.

Preserve scenario C as an alternative.
Preserve D0 as an artistic historical reference.
Do not change the interactive default.
18. Deliverables
Create docs/LIGHT-01-03.md and a compact independent-review ZIP containing:

1. D5 fluctuation and local-energy analysis.
2. Radial and temporal normalization audit.
3. Local colour-correction findings.
4. Thermal-mixture filtering accuracy.
5. Stellar parameter consistency audit.
6. Warm-sky attribution.
7. Targeted spectral and HDR validation.
8. Final native visual comparisons.
9. Selected motion results, if changed.
10. Performance and memory measurements.
11. Frozen final I5 configuration and asset hashes.
12. Raw regression logs.
13. I6 handover.
14. Mandatory I8 outer-disk and clock requirements.
15. Preserved I7 and I10 requirements.
16. Remaining scientific and artistic limitations.

Update PROJECT_CONTEXT.md, DECISION_LOG.md, CURRENT_STATE.md, PHYSICS.md, BENCHMARKS.md and applicable repository records.
19. Final I5 acceptance criteria
I5 should close when:

* Relativistic spectral transport is validated.
* The physical reference scenario is justified.
* D5's energy and temperature interpretation is documented and numerically consistent.
* Significant stellar parameter defects are corrected or bounded.
* The radiance filter's colour approximation is adequate for the intended use.
* The preferred spectral configuration is reproducible.
* HDR safety is established for tested workloads.
* Scientific radiance and artistic presentation are clearly distinguished.
* Remaining tasks have explicit ownership in I6–I11.

Do not start another iteration merely to eliminate negligible errors.
Do not force I5 to close if a meaningful new defect emerges.
Quality takes precedence over iteration count.
Stop for independent review before closing I5 or proceeding to I6.
```

## 2026-12-11 · CINEMA-01 / 01 — Cinematic post-processing, optical glare and spherical HDR presentation

- **Received:** 2026-12-11, pasted into the Claude Code session; work on branch `cinema-01-iteration-01` from `adaa967`.
- **Status:** delivered on 2026-12-11; accepted by the independent review (recorded in the CINEMA-01 / 02 brief below, section 1). I6 remains open. See [CINEMA-01-01.md](docs/CINEMA-01-01.md).

```text
CINEMA-01 / Iteration 01 — Cinematic post-processing, optical glare and spherical HDR presentation
1. Independent review decision
LIGHT-01/03 is accepted.
I5 — Relativistic lighting — is complete within its current scope.
The independent reviewer accessed the 98-entry archive, verified that the bundled report matches the separate Markdown report byte for byte, inspected the principal comparison renders, checked numerical JSON files and regression logs, and decoded all four 30-frame motion comparisons.
Accepted:

* Scenario B as the preferred physical reference.
* Scenario C as the cooler physical alternative.
* Bounded D5 phenomenological thermal material.
* Fixed radial normalization.
* Radiance filter version 2.
* Shared thermal material filtering.
* Optional local colour correction, disabled by default.
* Scattering limb-law approximation.
* Refined stellar atmosphere spectra.
* Linear spectral coefficient maps.
* Physically motivated warm stellar features.
* Float32 scene-linear storage.
* Uncapped relativistic spectral transport.

Preferred presets:

* I5-B, digest 70fb1af8cc32921e.
* I5-C, digest 39e678181e435887.

Preferred development configuration: I5-B with economical lensing.
Quality reference: I5-B with lens_disk=line-emission-xgt-qq-exact.
Preserve D09-S1-R3 as the historical artistic reference.
The interactive default remains unchanged.
2. Review qualifications and documentation corrections
Correct the bounded seed-42 time-averaged ring flux range to the raw JSON values, approximately 0.918–1.097, rather than 0.93–1.08.
Distinguish the smooth flux saturation from a guaranteed post-normalization flux limit across all possible seeds and radii.
Explain the difference between the 2,315 floor-affected stars reported in LIGHT-01/02 and the 2,299 in LIGHT-01/03.
Preserve for I9:

* Temperature-floor sensitivity.
* Implausible stellar luminosity/radius tails.
* Solar-metallicity approximation.
* Dense-sightline infrared extinction uncertainty.
* Thermal material amplitude and local photosphere limitations.
* Uncertainty in the scattering limb law.

Negative reconstructed Y from the spectral basis is an approximation error, not a physically valid negative radiance.
Distinguish it from valid signed RGB components resulting from out-of-gamut spectra.
Do not reopen I5 solely to address these limited qualifications.
3. Begin I6 — Cinematic post-processing
The objective is a compelling immersive scientific visualization based on the accepted physical renderer.
Primary objectives:
A. Correct the existing bloom sampling defect.
B. Establish spherical, angularly consistent post-processing.
C. Preserve valid scene-linear radiance and colour through the display pipeline.
D. Develop restrained, convincing optical glare.
E. Investigate highlight roll-off and exposure.
F. Improve perceived accretion-disk luminosity and material readability.
G. Develop coherent cinematic colour treatments.
H. Preserve visibility and immersion across the complete celestial sphere.
I6 must not modify the accepted physical source spectra or geodesics merely to improve aesthetics.
Final presentation remains provisional until I8 establishes the final disk extent and observer journey.
4. Freeze the I5 controls
Preserve all existing I5-B and I5-C scene-linear references.
Record the current display transformation, including:

* Source-specific brightness normalization.
* Sky gain.
* Exposure.
* White balance.
* Tone curve.
* Gamut handling.
* Bloom threshold and intensity.
* Blur radius and sampling.
* Output colour encoding.

Generate bloom-off and bloom-on references.
Preserve the existing display pipeline as an explicit legacy control.
New post-processing must be selectable independently of the physical configuration.
Do not silently replace the historical display reference.
5. Audit the complete display pipeline
Inspect the actual implementation from the scene-linear render target to the encoded video.
Document:

* Per-sample scene storage.
* Spatial and temporal accumulation.
* Scene-linear colour space.
* Intermediate render targets.
* Negative-component handling.
* RGB and luminance clamps.
* White balance.
* Exposure.
* Bloom extraction.
* Bloom filtering.
* Bloom compositing.
* Gamut mapping.
* Tone mapping.
* Transfer function.
* Output quantization.
* Video colour metadata.

Establish the order in which these operations occur.
Identify where scene-linear radiance ceases to represent the physical model.
Distinguish physical source normalization from artistic presentation.
Identify any implicit OpenGL framebuffer or texture conversion affecting the output.
Do not assume the existing display pipeline is correct merely because its images are attractive.
6. Mandatory bloom sampling correction
SKY-01/02 established that the current horizontal bloom pass downsamples while skipping full-resolution image columns, producing artificial bar-like stellar halos.
Reproduce the defect.
Use controlled scenes with:

* One-pixel impulse.
* Subpixel stellar kernel.
* Narrow bright line.
* Multiple nearby bright stars.
* Extended bright disk.
* Narrow curved photon image.
* Bright source near the equirectangular seam.
* Bright source near a pole.

Compare:
B0. Existing bloom.
B1. Full-resolution reference convolution.
B2. Explicit 2 × 2 prefilter followed by half-resolution blur.
B3. A justified higher-quality downsampling filter if necessary.
Measure:

* Integrated halo intensity.
* Kernel shape.
* Peak variation across subpixel phase.
* Horizontal and vertical symmetry.
* Centroid.
* Monotonicity.
* Halo width.
* Temporal stability.
* GPU cost.

The corrected implementation must eliminate the artificial bar-like profiles.
Do not hide the defect by merely reducing bloom intensity.
7. Bloom radiance and energy conventions
Establish whether bloom represents:

* A flux-redistributing optical point-spread function.
* A deliberately additive artistic glare effect.
* A combination of the two.

These are different models.
For a flux-redistributing model, ensure the unscattered and scattered components conserve the intended integrated radiance.
If additive bloom is used, document its additional energy and artistic interpretation.
Investigate whether the current threshold introduces discontinuities as stars cross brightness boundaries.
Compare smooth bright-pass thresholds and a normalized PSF representation.
Avoid a universal glow applied equally to every luminous object.
Retain a bloom-off scientific reference.
8. Spherical post-processing
Equirectangular pixels have different solid angles at different latitudes.
A fixed image-space blur is not angularly isotropic.
Investigate:

* Existing image-space convolution.
* Latitude-dependent horizontal kernel scaling.
* Spherical convolution reference.
* Cubemap-based filtering.
* Angularly defined multi-resolution bloom.
* Other efficient approaches where justified.

Do not assume a latitude-scaled Gaussian is exact near the poles.
For broad kernels, investigate actual spherical geometry.
Compare equal-angular-size impulse responses at latitudes:

* 0°.
* 30°.
* 60°.
* 80°.
* Near the pole.

Test the longitude seam and pole crossing.
Measure halo symmetry in extracted perspective views, not only in the equirectangular image.
Use appropriate solid-angle weighting when testing integrated radiance.
The post-processing architecture should be reusable for future VR experiences.
9. Angular and resolution invariance
Define optical glare parameters in angular units where practical.
Compare:

* 1920 × 960.
* 3840 × 1920.
* 7680 × 3840.
* Selected perspective diagnostics.

A halo should not become physically larger merely because output resolution increases.
Investigate the distinction between:

* Physical angular optical response.
* Pixel reconstruction.
* Source angular size.
* Display-pixel PSF.
* Headset viewport sampling.

Do not introduce arbitrary resolution-dependent sharpening or glow.
Document any intentional presentation dependence on display resolution.
10. Multi-scale optical glare
Investigate a restrained hierarchy of optical responses:

* Compact luminous core.
* Small bright-source halo.
* Broader low-intensity scattering tail.
* Extended disk glare.

Compare simple Gaussian, multi-Gaussian and other justified PSF shapes.
Research relevant optical glare and photographic bloom references.
Do not require a physically complete human-eye model.
Do not introduce anamorphic streaks, large diffraction spikes, colourful lens flares or decorative lens dirt as the default.
Such effects can imply a specific camera rather than an immersive observer.
The goal is to communicate intense luminosity while preserving material structure and astronomical detail.
11. HDR bloom storage
I5-B's measured scene maximum reaches 18,067 in the selected stress tests.
The final stellar integration architecture may produce larger values.
Investigate:

* Existing half-float bloom buffers.
* Float32 reference bloom buffers.
* Properly scaled half-float buffers.
* Intermediate accumulation precision.
* Underflow of faint halo contributions.
* Overflow in bright-source stress tests.

Test before and after exposure scaling.
Do not infer safety merely from the absence of non-finite stored values.
Record pre-conversion maxima and explicit clipping diagnostics.
Select the simplest safe representation for I6 development.
12. Colour-space and gamut handling
Preserve signed scene-linear RGB until the appropriate display transformation.
Distinguish:

* Physically valid XYZ.
* Valid negative linear RGB arising from out-of-gamut colours.
* Negative XYZ or luminance caused by spectral-basis approximation.
* Negative values caused by numerical filtering.

Investigate neutral-axis or luminance-preserving gamut compression.
Compare against existing component clipping.
Measure:

* Luminance preservation.
* Hue preservation.
* Chromaticity.
* Out-of-gamut source behaviour.
* Extreme stellar colours.
* Warm M-giant features.
* Near-critical blueshifted sky.
* Very faint redshifted regions.

Do not permit genuinely negative luminance to enter logarithms or other undefined display operations.
Do not use gamut mapping to conceal significant physical radiance errors.
Keep the raw scene-linear reference unchanged.
13. Tone mapping and highlight roll-off
The final I5-B disk is approximately 21–26% brighter than LIGHT-01/02's D5 at matched exposure.
The existing tone curve suppresses some of its visible material contrast.
Investigate:

* Existing tone mapping.
* A simple luminance-based curve.
* A justified filmic curve.
* A modern colour-preserving display transform.
* Highlight shoulder variations.
* Shadow toe variations.

Research the actual definitions and licences of any adopted external transforms.
Do not label an approximation to a known transform as that transform's exact implementation.
Compare:

* Highlight detail retention.
* Midtone contrast.
* Fine plasma visibility.
* Hue shifts.
* Highlight desaturation.
* Bright-star hierarchy.
* Faint-star visibility.
* Dark-region quantization.

Preserve the appearance of genuinely bright emitted light.
Do not use excessive local contrast enhancement to make the thermal material resemble the old artistic palette.
14. White balance and cinematic palette
Use I5-B as the primary source.
Compare at minimum:
C0. Raw D65 presentation.
C1. Partially neutralized blue-white disk.
C2. Disk-neutral white balance.
C3. Restrained warm cinematic grade.
C4. Original golden D09 reference, clearly labelled as a different artistic source model.
Also compare I5-C in selected views.
The independent reviewer prefers C1 as a starting point.
Do not automatically adopt that preference without visual comparisons.
Use documented chromatic adaptation or grading transformations.
Do not modify the physical emission spectrum to achieve a desired display colour.
Evaluate the consequences for both the disk and the astronomical background.
Preserve the physically motivated M-giant warm structures.
A golden grade must be labelled artistic.
15. Exposure and disk-to-sky presentation
The physical median disk-to-sky luminance difference is approximately 46 stops.
Our scientific visualization deliberately scales these components separately.
Preserve the calibrated physical-radiance diagnostic.
Compare:

* Existing independently normalized disk and sky.
* Alternative documented sky-to-disk presentation ratios.
* Fixed global exposure offsets.
* Highlight-preserving tone mapping.
* Selected spatial dynamic-range compression, if justified.

Investigate disk exposure offsets around the value needed to compensate for the approximately 25% brightness increase in I5-B.
A reduction of about 0.32 EV would approximately compensate for a uniform 25% increase before tone mapping, but the actual material changes are spatially nonuniform.
Do not assume that this adjustment is necessarily the correct artistic choice.
Avoid arbitrary per-object brightness boosts.
Distinguish a presentation gain from physical source radiance.
The final visualization must disclose separate disk and sky exposure.
16. Dark rear hemisphere
The redshifted rear sky is physically much darker than the forward region.
Do not simply cancel the relativistic dimming.
Investigate:

* Fixed exposure.
* Shadow toe adjustments.
* Output quantization.
* Faint-source contrast.
* Display black level.
* Video compression.
* Possible restrained spatial dynamic-range compression.

Preserve meaningful physical differences between observer directions.
Do not artificially brighten the rear hemisphere to match the forward hemisphere.
Record the consequences of each presentation variant.
A pre-rendered YouTube video cannot adapt exposure to the viewer's actual headset orientation.
Do not implement gaze-dependent auto-exposure and claim that it will operate during ordinary YouTube playback.
17. Temporal exposure behaviour
Compare fixed exposure with limited time-dependent exposure experiments, only where justified.
Avoid abrupt automatic exposure changes when:

* The black hole fills more of the frame.
* The disk crosses the field of view.
* A bright star approaches a critical region.
* The observer crosses the horizon.

Do not introduce an artificial horizon-crossing flash.
A time-dependent exposure schedule must have a documented rationale and smooth response.
Do not allow the equirectangular seam or the selected preview orientation to influence exposure.
Full-film temporal validation belongs to I7.
18. Physical calibration and disk-edge leakage
The existing literal photometric diagnostic exposes a small disk radiance leak outside the disk edge.
Investigate and preserve a reproducible case.
Determine whether it originates from:

* Floating-point coverage error.
* Material edge interpolation.
* Radiance filtering.
* Compositing.
* An inappropriate residual contribution.

Correct it if the mechanism is local and well understood.
If it requires changes to accepted coverage geometry, preserve the failing case and assign the correction to I8 or I10.
Do not claim that the existing renderer supports fully calibrated absolute photometric presentation until the leakage is addressed.
The scientific visualization's independently scaled presentation remains valid within its documented scope.
19. Distinguish physical rings from post-processing halos
Use the accepted RING-01/03 geometry and integration references.
Compare:

* Physical photon images without bloom.
* Physical images with corrected bloom.
* Existing legacy bloom.
* Multiple restrained optical glare strengths.

Measure narrow-image contrast, apparent width and visibility.
Do not draw extra rings.
Do not use bloom to conceal unresolved higher-order integration errors.
Preserve the crossing-5+ failing case.
Reassess its display significance under the candidate tone curves and glare models.
20. Preserve stellar image structure
The existing explicit-star hybrid remains unconverged in strong-field regions.
I10 must address that independently.
I6 must not compensate for missing stellar image structure by:

* Enlarging every star.
* Increasing arbitrary bloom.
* Adding artificial streaks.
* Sharpening statistical mean-radiance structures.

Evaluate optical glare using controlled converged single-source references.
Preserve the source-specific limitations of the existing renderer.
Design the post-processing architecture to remain compatible with future forward-mapped stellar images.
21. VR presentation diagnostics
Generate representative full-sphere and perspective comparisons.
Include:

* Film start.
* Intermediate approach.
* Close disk.
* Photon-sphere vicinity.
* Horizon.
* Interior.
* Film end.
* Rear-facing views.
* Galactic plane.
* Neighbouring galaxy.

Extract perspective viewports at representative headset-like fields of view.
Evaluate:

* Disk luminosity.
* Plasma detail.
* Black-hole shadow readability.
* Fine stellar visibility.
* Halo angular size.
* Peripheral glare.
* Seam and pole behaviour.
* Natural colour variation.
* Dark-region visibility.

Do not judge a VR experience only from reduced equirectangular comparison sheets.
22. Preliminary encoding assessment
Investigate the complete display-to-video pipeline.
Record:

* Output bit depth.
* Colour space.
* Transfer function.
* Colour primaries.
* Matrix coefficients.
* Full versus limited range.
* Chroma subsampling.
* Encoder settings.
* Spherical metadata.

Compare selected 8-bit and 10-bit master experiments where supported.
Measure the consequences for:

* Faint stars.
* Small bright stars.
* Smooth dark gradients.
* Bloom tails.
* Fine disk structures.
* Highlight colour.
* Banding.

Distinguish source rendering from encoded delivery.
Do not assume HEVC CRF comparisons reproduce YouTube's transcoding.
Research current official YouTube and Quest playback requirements where relevant.
Final delivery optimization remains I7/I11.
23. Headset diagnostic
Produce a short, practical I6 comparison suitable for user evaluation in Quest 3.
Use held panoramic views where movement is unnecessary.
Compare selected presentations rather than producing an unnecessarily long expensive film.
Prefer:

* Native 8K monoscopic equirectangular.
* Correct spherical metadata.
* High-quality compatible encoding.
* Clearly documented comparison order.
* A practical playback bitrate.

Include at least:

* Legacy display.
* Corrected bloom.
* Preferred neutral or partially neutralized presentation.
* Restrained warm grade.

Keep source geometry and material identical between presentation variants.
The headset comparison is preliminary.
Do not claim device validation without actual user feedback.
24. Performance and memory
Measure post-processing independently of physical scene rendering.
Record:

* Bloom passes.
* Downsampling.
* Spherical filtering.
* Tone mapping.
* Gamut compression.
* Additional memory.
* Peak VRAM.
* Native 8K frame cost.
* Interactive viewport cost, where practical.

The current physical renderer uses approximately 2 GiB of additional GPU memory.
Avoid unnecessary full-resolution intermediate buffers.
Preserve a higher-precision reference path.
Optimize only after establishing numerical and visual correctness.
Do not undertake I10's complete rendering architecture redesign.
25. Preserve I8 requirements
I6 presentation is provisional.
I8 must still investigate:

* Extending the disk beyond 18 r_g.
* Physically motivated outer boundaries.
* Cooler outer emission.
* Updated orbit reach and occultation.
* Outer-disk material.
* Re-derived radial normalization and flux constraints.
* Physical observer time.
* Cinematic time compression.
* Disk pattern speed.
* Thermal fluctuation persistence.
* Complete journey composition.

Validate the I6 architecture against selected synthetic cooler and larger disk cases without changing production geometry.
Do not permanently tune the final grade exclusively to the current compact annulus.
26. Regression and acceptance
Run the complete CPU and OpenGL regression suites.
Preserve:

* All frozen I5 and earlier configurations.
* Raw physical scene-linear output.
* Source asset hashes.
* Deterministic rendering.
* Resumability.
* Texture-unit safeguards.
* HDR checks.
* Spherical seams and poles.
* Accepted geodesics.
* Strong-field stellar convergence failing cases.
* Crossing-5+ failing case.

A successful first I6 iteration should establish:

* Corrected bloom sampling.
* Validated angular response.
* Appropriate signed-colour and gamut handling.
* Documented display transformations.
* Meaningful cinematic candidate comparisons.
* Practical performance.
* Clear remaining artistic decisions.

Do not declare success solely because the image is brighter, warmer or more saturated.
27. Deliverables
Create docs/CINEMA-01-01.md and a compact independent-review ZIP.
Include:

1. Existing display-pipeline audit.
2. Bloom defect reproduction.
3. Corrected impulse-response measurements.
4. Spherical halo and seam diagnostics.
5. Angular and resolution convergence.
6. HDR buffer tests.
7. Gamut and signed-colour comparisons.
8. Tone-curve comparisons.
9. White-balance and grading candidates.
10. Exposure and sky/disk presentation studies.
11. Rear-hemisphere comparisons.
12. Photon-image and stellar-detail comparisons.
13. Representative native 8K crops.
14. Full-sphere and headset-like views.
15. Motion samples.
16. Preliminary encoded-video assessment.
17. Quest diagnostic, where practical.
18. Performance and memory data.
19. Raw regression logs.
20. Recommended next I6 direction.
21. Explicit remaining limitations.

Update PROJECT_CONTEXT.md, DECISION_LOG.md, CURRENT_STATE.md, PHYSICS.md, BENCHMARKS.md and relevant repository records.
Quality takes precedence over iteration count.
Every iteration must deliver meaningful scientific, visual, numerical, architectural or diagnostic progress.
Do not introduce visual effects merely because they are customary in science-fiction films.
Stop for independent review before proceeding to CINEMA-01/02 or closing I6.
```

## 2026-12-11 · CINEMA-01 / 02 — Cinematic refinement, spherical validation and display delivery

- **Received:** 2026-12-11, pasted into the Claude Code session; work on branch `cinema-01-iteration-02` from `32ca9a7`.
- **Status:** delivered on 2026-12-11; accepted by the independent review (recorded in the CINEMA-01 / 03 brief below, section 1). I6 remains open. See [CINEMA-01-02.md](docs/CINEMA-01-02.md).

```text
CINEMA-01 / Iteration 02 — Cinematic refinement, spherical validation and display delivery
1. Independent review decision
CINEMA-01/01 is accepted.
The independent reviewer accessed the 113-entry review archive, verified that its bundled report matches the separately uploaded Markdown report byte for byte, inspected the principal visual comparisons, checked selected numerical JSON files and regression logs, and decoded all four motion comparison files.
Accepted:

* Diagnosis of the legacy bloom undersampling defect.
* Replacement with an angularly defined spherical glare model.
* Energy-redistributing optical PSF.
* Threshold-free glare.
* Great-circle filtering.
* Improved downsampling.
* Scaled half-float glare buffers within tested limits.
* Luminance-preserving gamut compression.
* Explicit treatment of negative reconstructed luminance.
* Balanced tone-mapping architecture.
* Fixed exposure.
* Opt-in disk_edge_exact correction.
* Preservation of raw physical scene-linear references.
* 10-bit output support.

Preferred provisional configuration:
I6-DEV = I5-B + C1 + compact glare + balanced curve + −0.5 EV + disk_edge_exact.
Retain every legacy and frozen I5 configuration.
Keep the interactive default unchanged.
I6 remains open.
2. Independent visual findings
The reviewer inspected the actual palette, glare, tone, rear-hemisphere and controlled bloom comparison sheets.
Findings:

* C1 is the preferred starting palette.
* C0 is excessively blue for the intended cinematic presentation.
* C2 makes the disk grey-white and the sky excessively brown in several views.
* C3 makes the entire astronomical environment too orange.
* Compact glare is preferable to restrained and strong glare.
* Strong glare noticeably fills the black hole's shadow and weakens the physical photon images.
* The luminance-based tone curve retains more desirable material detail than the balanced curve.
* Khronos Neutral produces striking contrast but removes too much faint background light.
* The stronger shadow-toe adjustments mainly reveal a diffuse reddish haze rather than distinct stellar structures.
* The most important remaining visual concern is that the disk still resembles a textured material rather than an intensely luminous plasma.

The 64-second Quest diagnostic is present in the user's repository but absent from the independent-review ZIP. No actual headset validation has occurred.
Incorporate owner feedback if available.
3. Primary objectives
A. Improve the perception of emitted light from the accretion disk.
B. Refine C1's palette without sacrificing physically meaningful stellar colours.
C. Improve material readability through the display transform.
D. Consolidate compact optical glare.
E. Validate spherical rotational invariance and bound polar errors.
F. Establish an explicitly defined SDR delivery colour pipeline.
G. Prepare a preferred cinematic presentation for final I6 validation.
Do not reopen I5's physical emission models.
Do not change D09 morphology, stellar source spectra, physical geodesics or observer trajectory to compensate for presentation weaknesses.
4. Freeze CINEMA-01/01
Create reproducible controls for:

* Legacy display with bloom on and off.
* C0, C1, C2 and C3.
* I6-DEV.
* Glare off, compact, restrained and strong.
* Balanced and luminance tone curves.
* 8-bit and 10-bit display output.
* Exact and legacy disk-edge modes.

Record all parameters and hashes.
Keep the raw scene-linear reference unchanged.
When comparing display-only variants, use identical scene radiance, geometry and material.
5. Improve perception of disk luminosity
The bounded D5 material has physically motivated structure but currently appears less luminous than the original golden D09 presentation.
Investigate how perceived luminosity depends on:

* Highlight distribution.
* Highlight shoulder.
* Highlight chromaticity.
* Display saturation.
* Exposure.
* Compact glare.
* Contrast between the disk and its surroundings.
* Preservation of fine material structure.

Use the existing physical radiance field.
Do not introduce:

* Artificial bright filaments.
* Arbitrary local emissivity boosts.
* New texture noise.
* Artificial inner-rim emission.
* Additional geometric photon rings.
* Excessive local sharpening.

Compare matched views of:

* Distant approach.
* 14 r_g.
* Close material.
* Nearly edge-on disk.
* Photon-sphere vicinity.
* Horizon and film endpoint.

Evaluate the actual rendered impression rather than maximizing one numerical contrast metric.
The intended result is a luminous plasma appearance, not simply a brighter image.
6. Generalized balanced tone curve
The existing balanced curve uses the geometric mean of luminance and peak channel.
Investigate the generalization:
x = Y^alpha * P^(1-alpha)
where Y is luminance and P is the maximum appropriate linear RGB component.
Compare alpha values around:

* 0.5 — accepted balanced.
* 0.65.
* 0.8.
* 1.0 — luminance-based.

Investigate a compatible highlight shoulder and upper-gamut treatment.
Do not evaluate logarithms or fractional powers of invalid negative quantities.
Measure:

* Local material contrast.
* Disk brightness.
* Highlight clipping.
* Hue preservation.
* Saturation.
* Relative brightness hierarchy.
* Faint-star visibility.
* Shadow preservation.
* Display consequences at matched disk luminance.

The previous luminance variant retained more local detail but brought approximately 0.4–1.6% of the disk to the display limit.
Determine whether an intermediate weighting and improved shoulder recover much of its contrast without clipping.
Retain the current balanced curve as the control.
Do not optimize exclusively against the existing local contrast statistic.
7. Highlight desaturation
The accepted balanced curve gradually reduces saturation in bright highlights.
Investigate whether this produces the intended impression of intense thermal emission.
Compare:

* Current highlight desaturation.
* No highlight desaturation.
* A slightly earlier onset.
* A smoother shoulder-coupled response.
* Other justified colour-preserving approaches.

Avoid excessive desaturation that turns the disk into a grey surface.
Do not make physically blue emission white by silently modifying the source spectrum.
Record the transformation separately from the physical model.
8. Refine the partial white balance
C1 is preferred, but its exact adaptation strength is provisional.
Compare adaptation strengths of approximately:

* 0%.
* 25%.
* 40%.
* 50%.
* 65%.
* 100%.

Use a documented interpolation convention.
Distinguish interpolation of white-point chromaticity from interpolation of the adaptation transform.
Compare both where their differences matter.
Include I5-C in selected views.
Do not permanently choose a white point that assumes the disk will always end at 18 r_g.
I8 may introduce cooler outer emission.
9. Explain C1's green cast
Investigate the greenish region near the horizon.
Isolate:

* Original physical spectrum.
* Bradford adaptation.
* White-point interpolation.
* Negative-component handling.
* Gamut compression.
* Tone mapping.
* Highlight desaturation.
* Encoding.

Report chromaticity before and after each relevant transformation.
Determine whether the green appearance is:

* A legitimate consequence of the selected adaptation.
* An undesirable artistic consequence.
* A numerical or colour-pipeline defect.

Do not introduce an arbitrary green-channel suppression.
If a different adaptation strength naturally avoids the undesirable colour, prefer the simpler solution.
Preserve the underlying physical spectral features.
10. Optional warm artistic presentation
C3 creates a tan-gold disk but also turns the sky orange.
Investigate a restrained artistic alternative in which disk and sky presentation are controlled more independently.
This is a secondary experiment, not the preferred scientific reference.
Use actual source contributions rather than screen-space object masks or colour thresholds.
If separate grading requires source-aware accumulation, establish its architectural implications.
Do not permit:

* Visible grade boundaries at disk edges.
* Inconsistent treatment of higher-order disk images.
* Colour discontinuities at occultation boundaries.
* Artificial changes to the emitted physical spectra.

If the experiment requires substantial additional physical rendering architecture, defer it.
Retain the raw physical-colour reference and disclose the artistic grade.
11. Compact glare refinement
Retain the spherical PSF architecture.
The existing compact model scatters 6% of the source light with components at 0.15°, 0.45° and 1.35°.
Compare a small range of variants around it:

* Glare off.
* 3% scattering.
* 4.5%.
* Existing 6%.
* 8%, retaining compact widths.
* Selected changes in compact component weights.

Do not automatically introduce the broad 4° or 12° components.
The supplied strong-glare comparisons establish that those wider tails can substantially fill the black hole's shadow.
Measure:

* Stellar halo appearance.
* Narrow photon-image contrast.
* Black-hole shadow median and high-percentile brightness.
* Material contrast.
* Brightness perception.
* Angular halo width.
* Temporal stability.

Normalize kernels appropriately over solid angle.
Preserve the energy-redistributing interpretation.
Do not apply a threshold that causes brightness-dependent halo popping.
Select the weakest glare that effectively communicates luminosity without producing distracting artificial effects.
12. Spherical rotational invariance
The first iteration establishes good halo energy conservation up to latitude 89°, but the exact-pole test loses approximately 6.3% of scattered light.
The broad components also show up to 23% azimuthal unevenness near the pole.
The reported tests primarily used the strong five-component configuration.
Repeat the relevant measurements for the selected compact configuration.
Measure scattered-component flux and total output flux separately.
Construct a spherical rotation test:

1. Generate controlled spherical source fields.
2. Apply different rotations before the display pipeline.
3. Process the rotated fields.
4. Reproject the results into a common orientation.
5. Compare against a converged spherical reference.

Account for ordinary resampling errors in the comparison.
Include:

* Isolated bright stars.
* Uniform radiance.
* Narrow luminous curves.
* Extended luminous surfaces.
* A dense stellar population.
* Representative Cosmic Engine panoramas.

Place bright features near and across:

* The longitude seam.
* Zenith.
* Nadir.
* Latitudes 80–90°.

Evaluate both angularly integrated energy and extracted perspective-view halo shape.
If compact glare's residual polar errors are visually negligible, retain the existing architecture.
If the errors are meaningful, investigate targeted polar sampling, local normalization or another justified correction.
Do not replace the entire spherical glare architecture without evidence of benefit.
13. Spherical filtering and signed radiance
Investigate whether negative reconstructed luminance from the spectral approximation can spread through the glare convolution before display sanitation.
Distinguish:

* Physically meaningful signed RGB components.
* Invalid negative luminance.
* Small numerical filtering errors.

Do not clamp valid out-of-gamut RGB before optical scattering.
Quantify any effect of negative-luminance residuals on neighbouring positive sources.
If negligible, document and retain the current implementation.
Maintain a raw scene-linear reference independent of the presentation pipeline.
14. HDR glare headroom
The scaled half-float representation is accepted within demonstrated limits.
The future I10 stellar renderer may increase peak source radiance.
Extend the stress tests to include:

* Multiple overlapping bright stars.
* Extended bright arcs.
* High-flux point sources.
* Bright structures near a pole.
* Mixed very bright and faint fields.

Verify the maximum intermediate value before every half-float conversion.
Preserve the float32 reference.
Investigate whether the scale should remain fixed or be explicitly configurable.
Do not introduce uncontrolled frame-dependent scaling.
The current extremely faint halo underflow appears below practical display visibility, but re-evaluate it against the final 10-bit transform.
15. Exposure
Preserve fixed exposure as the control and preferred architecture.
Compare a narrow range around the selected −0.5 EV display exposure.
Distinguish the additional display exposure from the scene's existing −0.5 EV setting.
Record the combined exposure convention clearly.
Compare at least:

* −0.75 EV.
* −0.5 EV.
* −0.25 EV.
* 0 EV.

Investigate the interaction with the refined tone shoulder and highlight saturation.
Do not introduce time-dependent exposure without demonstrated need.
Do not normalize every comparison independently in a way that conceals actual brightness differences across the journey.
Preserve the separate disk and sky presentation scales as explicitly artistic scientific-visualization parameters.
16. Rear hemisphere
The current shadow-toe experiments do not provide sufficient visual benefit to justify altering the rear sky.
Retain the unmodified toe provisionally.
Investigate the dark rear hemisphere using:

* Raw scene-linear radiance.
* Unquantized display output.
* 8-bit display.
* 10-bit display.
* Encoded and decoded video.

Distinguish:

* Physically negligible radiance.
* Tone-curve suppression.
* Quantization loss.
* Compression loss.
* Display black-level limitations.

Do not simply maximize the number of nonblack pixels.
Do not cancel physical redshift dimming.
If owner headset feedback indicates that the rear view is unsatisfactory, investigate restrained presentation alternatives with explicitly documented compromises.
17. Delivery colour pipeline
The existing renderer applies an sRGB transfer function before encoding with BT.709 metadata.
Establish an explicitly defined end-to-end SDR pipeline.
Investigate the appropriate relationship among:

* Scene-linear RGB.
* Display-referred linear light.
* Display transform.
* Output transfer function.
* Video colour primaries.
* YCbCr matrix coefficients.
* Full and limited range.
* Decoder and display interpretation.

Do not assume that merely matching function names or metadata guarantees correct playback.
Construct a controlled calibration chart including:

* Neutral grayscale.
* Near-black steps.
* Smooth dark gradients.
* Saturated primary and secondary colours.
* Representative stellar colours.
* Bright thermal disk colours.

Compare the existing pipeline with correctly specified alternatives.
Measure encoded and decoded values.
Document the intended SDR viewing assumptions.
Retain the legacy encoding path as a control.
Use current official delivery specifications where relevant, distinguishing recommended upload formats from confirmed device playback capability.
18. Dithering and 10-bit master
Adopt 10-bit as the preferred master candidate, subject to validation.
Compare:

* 8-bit without dither.
* 8-bit with dither.
* 10-bit without dither.
* 10-bit with dither.

Investigate whether the dither is:

* Fixed in screen coordinates.
* Fixed on the sphere.
* Frame-varying.
* Deterministic across resume and replay.

Evaluate temporal flicker, spherical seams and compression efficiency.
Do not introduce perceptible noise merely to improve a static banding metric.
Measure native decoded values before and after colour conversion.
The previous held-frame tests are useful but insufficient for motion validation.
Generate selected short moving samples at practical delivery settings.
Full-film delivery optimization remains I7 and I11.
19. Bright stars and chroma subsampling
The previous experiments suggest that bright-star colour errors are dominated by 4:2:0 subsampling rather than bit depth.
Verify this attribution using controlled comparisons that isolate:

* Bit depth.
* Quantization.
* Chroma subsampling.
* Encoder compression.
* Chroma siting.
* Small-source angular sampling.

Use a 4:4:4 or lossless diagnostic reference where practical.
This does not imply that the final YouTube upload should use an unsupported delivery format.
Do not enlarge or recolour every star merely to compensate for compression.
Preserve physically meaningful stellar colour and hierarchy.
Carry any unresolved delivery limitations into I7 and I11.
20. Disk-edge leakage
Retain disk_edge_exact as the preferred development option.
The outer-edge correction is accepted provisionally.
Clarify the distinction between:

* Maximum faint residual outside the disk.
* Largest overall changed pixel.
* Number of changed pixels.
* Residual inner-edge emission.

Verify that the correction removes only contributions that should be absent according to the intended ramp and footprint integration.
Investigate the remaining inner-edge residue only if it can be diagnosed locally without changing accepted geometry.
Preserve the absolute-photometry failing case for I8 and I9.
Do not claim complete calibrated physical presentation while the residual remains unresolved.
21. Native comparisons
Produce matched presentation comparisons using identical physical inputs.
Include:

* I6-DEV.
* Refined tone-curve candidates.
* Refined partial white balances.
* Compact glare candidates.
* Preferred combined configuration.
* Optional warm artistic alternative.
* Selected I5-C comparisons.

Provide:

* Native-resolution disk crops.
* Ordinary viewing-scale images.
* 95–110° headset-like perspective views.
* Full equirectangular images.
* Rear-facing views.
* Pole and seam views.

Clearly label exposure, tone, glare and palette settings.
Avoid changing several parameters at once in the initial diagnostic comparisons.
Evaluate the combined candidate after isolating the individual effects.
22. Motion validation
The first iteration's four motion comparisons decoded successfully.
Their reported close-disk variation increases from 0.039 to 0.047 at P99, which may be legitimate revealed material motion.
Generate selected matched clips for the refined presentation.
Distinguish:

* Genuine motion of disk material.
* Physical stellar brightness variation.
* Numerical glare variation.
* Tone-mapping-induced temporal amplification.
* Dithering.
* Compression artifacts.

Use reference-based temporal metrics where practical.
Preserve the drifting-star reproduction.
Do not use whole-frame mean stability as the sole evidence of temporal quality.
Full-film temporal convergence remains I7.
23. Headset comparison
The existing 64-second held-panorama diagnostic is valuable.
Incorporate actual owner observations if available.
If the preferred configuration changes substantially, create a focused comparison between:

* I6-DEV.
* Refined preferred configuration.
* One meaningful palette or glare alternative.

Provide practical spherical playback files.
Where the native 7680 × 3840 file is too demanding, consider an explicitly labelled 7200 × 3600 comparison.
Do not claim headset compatibility or visual acceptance without actual playback evidence.
Include the exact file path, timing order, codec settings and metadata in the report.
Include a compact headset diagnostic in the review ZIP if practical, or clearly identify that it remains in the repository.
24. Performance
Measure post-processing independently.
Record:

* Glare filtering cost.
* Tone and gamut transformation.
* Dither.
* 8-bit and 10-bit output.
* Readback.
* Peak VRAM.
* Warm 8K frame cost.

The current post-processing adds approximately 80 ms per 8K frame.
Preserve this efficient architecture.
The additional 10-bit readback cost may be deferred to I10 unless a straightforward correction is available.
Do not undertake the complete physical-renderer scheduling redesign.
25. Preserve later-phase requirements
I7:

* Full-film temporal convergence.
* Strong-field stellar temporal discrepancies.
* Encoding under representative motion.
* Temporal dither and delivery stability.

I8:

* Mandatory outer-disk investigation.
* Updated orbit reach and occultation.
* Cooler outer material.
* Re-derived flux bounds and radial normalization.
* Physical observer time and material clock.
* Final journey composition.
* Reassessment of white point and exposure after geometry selection.

I9:

* Stellar temperature-floor sensitivity.
* Stellar population uncertainties.
* Phenomenological thermal material limitations.
* Absolute photometry and remaining edge residue.

I10:

* Mandatory strong-field stellar convergence.
* Forward-mapping architecture or equivalent.
* Crossing-5+ numerical defect.
* Higher-order integration.
* GPU scheduling and production rendering cost.

I11:

* Actual headset playback.
* Final angular sampling.
* Delivery resolution and codec selection.
* VR presentation and comfort.

Do not conceal these unresolved physical and numerical limitations using post-processing.
26. Regression
Run complete CPU and OpenGL suites.
Verify:

* Frozen legacy and I5 references.
* Frozen CINEMA-01/01.
* Scene-linear reproducibility.
* Display parameter independence.
* Deterministic dither.
* Resume functionality.
* HDR headroom.
* Signed colour.
* Spherical seam and pole behaviour.
* No new clipping.
* Preserved stellar and crossing-5+ failing cases.

Record configuration digests with their actual output dimensions and relevant settings.
Do not confuse reduced-resolution freeze digests with full preset digests.
27. Deliverables
Create docs/CINEMA-01-02.md and a compact independent-review ZIP containing:

1. Frozen CINEMA-01/01 controls.
2. Disk luminosity and highlight experiments.
3. Refined tone curves.
4. Partial white-balance sweep.
5. Green-cast attribution.
6. Optional warm artistic grade findings.
7. Compact glare comparisons.
8. Spherical rotational-invariance measurements.
9. Polar and HDR diagnostics.
10. Defined SDR delivery pipeline.
11. Calibration-chart encode/decode comparisons.
12. 10-bit and dither results.
13. Bright-star chroma-subsampling diagnostics.
14. Native visual comparisons.
15. Selected motion samples.
16. Headset diagnostic or its exact repository location.
17. Performance and memory.
18. Raw regression logs.
19. Preferred cinematic configuration.
20. Remaining limitations and recommended final I6 work.

Update PROJECT_CONTEXT.md, DECISION_LOG.md, CURRENT_STATE.md, PHYSICS.md, BENCHMARKS.md and relevant repository records.
28. Project philosophy
Quality takes precedence over iteration count.
This iteration should refine the cinematic presentation, not expand into unrelated physical modelling.
Do not confuse increased brightness with luminosity perception.
Do not confuse stronger bloom with greater immersion.
Do not sacrifice the black hole's shadow, physically meaningful photon images or natural stellar colours merely to create spectacle.
The intended result is a scientifically grounded, visually compelling immersive environment.
Stop for independent review before closing I6 or proceeding to CINEMA-01/03.
```

## 2026-12-11 · CINEMA-01 / 03 — Final cinematic consolidation and playback validation

- **Received:** 2026-12-11, pasted into the Claude Code session; work on branch `cinema-01-iteration-03` from `f9d46e0`.
- **Status:** accepted on 2026-12-12 (TEMPORAL-01 / 01 brief, section 1); I6 complete. See [CINEMA-01-03.md](docs/CINEMA-01-03.md).

```text
CINEMA-01 / Iteration 03 — Final cinematic consolidation and playback validation
1. Independent review decision
CINEMA-01/02 is accepted.
The independent reviewer accessed the 112-entry archive, verified the bundled report byte for byte against the separately uploaded report, inspected the actual native perspective comparisons, rear views, tone and palette sweeps, glare comparisons, calibration chart, selected numerical JSON files and regression logs.
All four 30-frame motion comparisons decoded successfully.
The reviewer also extracted the compact 64-second headset comparison without re-encoding and independently verified its video metadata.
Accepted:

* R1 extended Reinhard tone architecture.
* Soft highlight shoulder.
* Luminance weighting alpha = 0.8.
* Contrast exponent 1.15 as an artistic presentation parameter.
* Highlight desaturation.
* 40% partial Bradford white balance.
* Green-cast attribution to shifted stellar spectra.
* Compact 4.5% glare.
* Spherical rotational-invariance results within tested limits.
* Existing spherical glare architecture.
* Configurable glare headroom.
* Exact outer-edge correction.
* 10-bit level conversion correction.
* Deterministic fixed dither.
* 10-bit SDR master as the preferred candidate.

Preferred development configuration:
I6-R1, full-size digest 2ad4b83b69dc5ec3.
Preserve I6-DEV, every earlier display configuration, raw scene-linear radiance and the interactive default.
The warm source-aware grade is visually attractive but remains an artistic alternative.
The independent reviewer recommends R1 as the primary presentation for the first film.
No headset validation has occurred unless the owner subsequently provides feedback.
2. Scope
This is a focused consolidation iteration.
Do not repeat broad tone, palette, glare, exposure or material experiments without evidence of a significant unresolved problem.
Primary objectives:

* Freeze the accepted R1 architecture.
* Establish properly defined SDR delivery references.
* Prepare meaningful playback tests.
* Resolve limited numerical safeguards.
* Confirm 10-bit temporal behaviour.
* Incorporate owner headset feedback if available.
* Prepare the final I6 configuration and I7 handover.

Do not modify the accepted physical emission, geometry, material field or stellar populations.
3. Freeze CINEMA-01/02
Record reproducible controls for:

* I6-DEV.
* I6-R1.
* R1 without glare.
* R1 with 3% glare.
* R1 with 4.5% glare.
* R1 with the optional 2.2 output encoding.
* Existing 8-bit and 10-bit delivery paths.
* Separately rendered warm artistic experiment.

Record complete parameter sets, source hashes, output dimensions and configuration digests.
Distinguish full-preset digests from reduced-size diagnostic digests.
4. R1 tone-curve verification
Retain the selected extended Reinhard architecture.
Document the exact mathematical implementation, including:

* Luminance and peak-channel weighting.
* Contrast exponent.
* Extended Reinhard white parameter.
* Soft-shoulder function.
* Highlight desaturation.
* Gamut treatment.
* Output quantization.

Verify monotonicity and continuity at the contrast and shoulder transition points.
Check derivative continuity where intended.
Distinguish asymptotic mathematical behaviour from finite-bit-depth output saturation.
The combined JSON reports approximately 0.13% of disk pixels at the display limit at the film endpoint.
Do not claim that no final pixel can reach white merely because the mathematical shoulder approaches white asymptotically.
Document contrast exponent 1.15 as an artistic choice, not a calibrated headset-response correction.
Retain the current curve unless the verification identifies a meaningful defect.
5. Preserve accepted artistic decisions
Preferred provisional values:

* alpha = 0.8.
* White parameter = 2.
* Contrast exponent = 1.15.
* Partial Bradford adaptation = 40%.
* Compact glare scattering = 4.5%.
* Additional look exposure = −0.9 EV.
* Scene exposure = −0.5 EV.
* Maximum highlight desaturation = 35%.

Do not reopen the green-cast investigation.
Its physical origin and amplification by chromatic adaptation have been established.
Preserve the natural M-giant spectral structures.
Adjust these artistic parameters only if owner feedback or a targeted diagnostic demonstrates a meaningful improvement.
Retain 3% glare as a comparison alternative.
Do not reintroduce the broad glare tails.
6. Warm artistic grade
Preserve the successful source-aware warm-disk experiment.
Do not implement a second full-size float32 accumulation target merely to make this alternative available.
If the owner substantially prefers the warm grade, investigate the least expensive architecture that:

* Preserves the raw physical-radiance reference.
* Grades actual source contributions.
* Handles all higher-order images consistently.
* Preserves occultation.
* Introduces no screen-space mask boundaries.

Otherwise, defer production implementation.
Do not present the warm palette as the intrinsic emission colour of scenario B.
7. SDR mastering and reference-display definition
The most important outstanding issue is the end-to-end playback transfer function.
The existing pipeline produces sRGB-encoded display values tagged BT.709.
This is an explicitly documented compatibility approximation, not an established universal display response.
Investigate authoritative references for:

* BT.709 video signal conventions.
* BT.1886 reference display EOTF.
* sRGB transfer functions.
* Display-referred SDR mastering.
* YouTube's current colour-space standardization.
* Limited-range YCbCr conversion.

The independent reviewer verified that YouTube recommends BT.709 SDR and states that sRGB transfer characteristics are converted to BT.709.
Reference:
https://support.google.com/youtube/answer/1722171
ITU BT.1886:
https://www.itu.int/rec/r-rec-bt.1886/en
Distinguish camera OETF, display EOTF and end-to-end system response.
Do not apply the BT.709 camera curve blindly to already display-referred linear light.
Do not introduce an unintended second dark-surround contrast correction.
8. Delivery reference candidates
Preserve the existing sRGB-code control.
Establish and compare:
A. Desktop sRGB reference.
B. A clearly defined conventional BT.709 SDR mastering path targeting a BT.1886 reference display.
C. Existing experimental inverse gamma 2.2 output.
D. Existing sRGB-code-with-BT.709-tags compatibility path.
If two variants produce identical or nearly identical signals under the adopted assumptions, document that rather than duplicating unnecessary work.
Define each path's:

* Intended display response.
* Encoded signal.
* Colour primaries.
* Transfer metadata.
* YCbCr matrix.
* Signal range.
* Chroma siting.
* Quantization.

For BT.1886, state the assumed display black and white levels.
An ideal-black inverse gamma 2.4 diagnostic is sufficient as an initial reference, provided its assumptions are explicit.
Do not claim that any candidate reproduces the actual Quest 3 response without measurement.
9. Calibration and playback diagnostic
Generate a short spherical calibration video using the selected delivery candidates.
Include:

* Near-black grayscale steps.
* Smooth dark gradients.
* Neutral midtones.
* Bright reference patches.
* Representative stellar spectra.
* Warm M-giant colours.
* Blue-white disk colours.
* Actual rear-facing astronomical views.
* A representative disk close-up.

Keep the underlying display-linear target identical when comparing encoding functions.
Label candidates unambiguously.
Provide a practical 10-bit master and, where needed, an 8-bit playback-compatible diagnostic.
Prefer held panoramas for these comparisons.
Record exact segment order and playback assumptions.
Actual headset evaluation should distinguish brightness preference from calibrated correctness.
A viewer's subjective preference alone does not establish which EOTF the device applies.
If possible, use calibration steps and controlled playback comparisons to narrow the response.
10. Actual YouTube delivery test preparation
Prepare a short, correctly tagged spherical diagnostic suitable for an eventual unlisted YouTube upload.
Include both dark background and bright disk material.
Do not render a complete film.
Do not upload anything publicly or to the owner's account without authorization.
Record the expected source characteristics and a comparison procedure for:

* Local master playback.
* YouTube playback.
* Available resolution.
* Colour appearance.
* Near-black detail.
* Stellar saturation.
* Banding.
* Compression artefacts.

The result of YouTube's actual transcoding remains unvalidated until such a test is performed.
11. Ten-bit temporal comparison
The current motion study finds that distant and horizon views exhibit more temporal variation than their scene-linear references.
The report suggests 8-bit quantization may explain this.
Test that hypothesis directly.
Use identical rendered frames and compare:

* Unquantized display-linear output.
* 8-bit output.
* 10-bit output.
* 10-bit encoded and decoded output.
* Dither on and off.

Include the distant and horizon sequences.
Compare temporal residuals against the unquantized display transform in the same numerical domain.
Do not infer numerical convergence solely from lower displayed variation than scene-linear variation.
Preserve fixed deterministic dither provisionally.
Frame-varying dither is rejected by the existing evidence.
Carry full-film temporal convergence into I7.
12. Invalid luminance before glare
The spectral-basis approximation produces a small number of pixels with invalid negative luminance.
The aggregate energy is negligible, but the supplied JSON records local changes of up to approximately 27 ten-bit codes when these values are sanitized.
Implement or evaluate an explicitly defined sanitation step before optical scattering.
Preserve all physically valid signed RGB colours with positive luminance.
Do not clip valid negative RGB components independently.
Preserve the raw scene-linear reference.
Confirm that genuinely invalid light cannot spread into neighbouring positive regions through glare.
Use the previous pathological negative-light case as a safeguard test.
If a correction is adopted, record it as part of the presentation pipeline.
13. HDR glare diagnostics
Retain the scaled half-float glare implementation and float32 reference.
The five-million-intensity stress case still records a stored maximum at the half-float limit with headroom 64, despite a small final display discrepancy.
Do not conclude that clipping has been eliminated from post-conversion values alone.
Provide targeted diagnostics of:

* Maximum pre-conversion values.
* Actual overflow counts.
* Conversion underflow.
* Intermediate accumulation.
* Final display differences.

Preserve the default headroom unless current workloads justify changing it.
Final headroom selection remains dependent on the I10 stellar renderer.
Do not undertake a new glare-storage architecture.
14. Spherical validation closure
The compact glare rotation results are sufficient for I6.
Do not redesign the spherical convolution architecture.
Clarify whether the analytic Gaussian reference is an exact spherical convolution or a local planar approximation.
Preserve the documented polar scattered-light discrepancy of approximately 3.2%.
Distinguish it from the much smaller total-light discrepancy of approximately 0.14%.
Carry ordinary panorama resampling, angular resolution and viewport sampling into I11.
15. Disk-edge and numerical requirements
Retain disk_edge_exact.
The outer-edge correction is accepted.
The remaining faint inner-edge emission is explained by the physical temperature profile approaching zero.
Do not automatically remove those contributions.
Preserve the absolute photometric diagnostics.
Revalidate edge treatment during I8 if the disk is extended.
Preserve the crossing-5+ case.
R1 increases the visibility of its known 20% excess to as much as seven display codes in four pixels.
The defect remains assigned to I10.
Do not suppress it through presentation.
16. Owner headset feedback
If feedback is available, incorporate it.
Prioritize:

* R1 versus I6-DEV luminosity.
* Blue-white versus warm palette.
* Faint-star visibility.
* R1 sRGB versus gamma 2.2.
* Rear-facing darkness.
* Excessive glare.
* Banding and playback behaviour.

Avoid changing several parameters simultaneously.
If no headset feedback is available, complete the engineering consolidation with a clearly provisional presentation decision.
Do not create an artificial blocker requiring headset feedback before any I7 work can begin.
Actual device and delivery acceptance remains mandatory before final production.
17. Final I6 configuration
Produce a named final I6 development reference.
It should retain the accepted R1 physical and cinematic architecture.
Include a separately selectable delivery transform rather than conflating all mastering decisions with the artistic look.
Document:

* Preferred look.
* Scientific source reference.
* Artistic presentation gains.
* Glare.
* Tone mapping.
* White balance.
* Exposure.
* Gamut handling.
* Output encoding.
* Preferred master.
* Playback limitations.

Keep the interactive default unchanged.
All final presentation decisions remain subject to I8's disk extent and composition changes.
18. Later-phase requirements
I7:

* Reference-based temporal convergence.
* Full-film temporal consistency.
* Strong-field stellar temporal discrepancies.
* Real-motion compression.
* 10-bit delivery and deterministic replay.
* Local versus display-domain variation.

I8:

* Mandatory outer-disk investigation.
* Updated reach tables and occultation.
* Cooler outer emission and material.
* Radial flux normalization.
* Physical observer and material clocks.
* Journey composition.
* Reassessment of exposure and white balance.

I9:

* Stellar population limitations.
* Temperature-floor sensitivity.
* Phenomenological thermal material.
* Physical source assumptions.
* Absolute photometry.

I10:

* Mandatory stellar convergence.
* Forward-mapped stellar images or equivalent.
* Crossing-5+ numerical correction.
* Higher-order integration.
* GPU architecture and scheduling.
* Glare headroom.
* 10-bit readback optimization.

I11:

* Actual Quest playback.
* YouTube delivery verification.
* Angular sampling.
* Headset comfort and final resolution.

19. Regression and deliverables
Run the complete CPU and OpenGL suites.
Verify all frozen controls.
Create docs/CINEMA-01-03.md and a compact independent-review ZIP containing:

1. Final R1 configuration.
2. Tone-curve verification.
3. SDR mastering definitions.
4. Calibration and playback comparisons.
5. Transfer-function diagnostics.
6. Matched 8-bit and 10-bit temporal results.
7. Signed-light sanitation findings.
8. Glare headroom diagnostics.
9. Selected final visual comparisons.
10. Headset diagnostic or repository location.
11. Performance confirmation.
12. Raw regression logs.
13. I7 handover.
14. Explicit unresolved delivery and later-phase requirements.

Update PROJECT_CONTEXT.md, DECISION_LOG.md, CURRENT_STATE.md, PHYSICS.md, BENCHMARKS.md and relevant repository records.
20. Acceptance philosophy
This should consolidate I6 rather than begin another extensive visual search.
Quality takes precedence over iteration count.
Do not introduce another iteration merely to choose between nearly indistinguishable artistic settings.
Do not close a meaningful numerical or delivery defect simply to satisfy an iteration forecast.
If the engineering requirements are satisfied but headset feedback remains unavailable, recommend closing I6's architecture with provisional artistic and delivery selections.
Stop for independent review before proceeding to I7.
```

## 2026-12-12 · TEMPORAL-01 / 01 — Temporal convergence, numerical stability and motion-delivery foundations

- **Received:** 2026-12-12, pasted into the Claude Code session; work on branch `temporal-01-iteration-01` from `1614f2b`.
- **Status:** accepted on 2026-12-12 (TEMPORAL-01 / 02 brief, section 1); I7 open. See [TEMPORAL-01-01.md](docs/TEMPORAL-01-01.md).
- **Note:** the sample-count list in section 8 arrived flattened in the paste (bullets holding "1.", "2.", "4." ...). It is kept as received; it reads as 1, 2, 4, 8, 16, 32 and 64 where needed.

```text
TEMPORAL-01 / Iteration 01 — Temporal convergence, numerical stability and motion-delivery foundations
1. Independent review decision
CINEMA-01/03 is accepted.
I6 — Cinematic post-processing — is complete within its engineering scope.
The independent reviewer accessed the 66-entry archive, verified that the bundled Markdown report matches the separately uploaded report byte for byte, inspected the principal I6-REF visual comparisons and simulated display-response images, examined selected numerical JSON and regression logs, and extracted and verified the metadata of the compact 69-second spherical calibration video.
Accepted:

* R1 tone-mapping architecture.
* Compact spherical optical glare.
* Invalid luminance sanitation before glare.
* Preservation of valid signed RGB.
* Independent delivery transformations.
* Pre-conversion HDR glare diagnostics.
* Fixed deterministic dither.
* Preferred 10-bit master.
* Memory-efficient development encoding.
* I6-REF development configuration.

Preferred configuration:

* I6-REF, full-size digest f1c79254b16d4052.
* I5-B physical scenario.
* Exact disk edge.
* Bounded D5 material.
* Refined atmosphere sky.
* Compact 4.5% glare.
* R1 tone curve.
* 40% partial Bradford adaptation.
* Total exposure −1.4 EV.
* Invalid-light sanitation enabled.
* Glare storage scale 8.
* Provisional delivery=srgb-bt709.
* Development encoder hevc-light10.

Retain every earlier accepted and frozen configuration.
Keep the interactive default unchanged.
Actual headset playback, final artistic preferences, the effective delivery transfer function and YouTube reproduction remain unvalidated.
These do not block I7.
2. Begin I7 — Temporal consistency
The primary objective is a temporally coherent immersive video, not merely attractive individual frames.
Investigate the complete chain:
Physical scene evolution → numerical scene evaluation → spatial integration → temporal integration → cinematic presentation → quantization → encoding → playback.
Distinguish genuine physical variation from numerical instability.
Do not suppress scientifically meaningful motion merely to improve a flicker statistic.
Do not introduce arbitrary frame smoothing, optical-flow interpolation or temporal denoising as a substitute for correct rendering.
3. Scope and sequencing
I7 must establish reusable temporal-validation infrastructure and correct significant defects that can be addressed within the existing architecture.
The current compact inner disk, observer trajectory and material clock remain the development controls.
I8 may substantially change:

* Disk extent.
* Outer material.
* Observer journey.
* Cinematic time compression.
* Physical material clock.
* Composition and presentation.

I10 will substantially improve:

* Strong-field stellar integration.
* Explicit-star convergence.
* Forward-mapped stellar images or equivalent.
* Higher-order disk integration.
* Rendering cost.

Do not spend excessive computing resources attempting definitive final-film convergence for configurations known to be provisional.
However, do not defer readily correctable defects merely because later stages exist.
Preserve failing cases and establish measurable acceptance criteria for future revalidation.
4. Freeze the I6 baseline
Freeze representative I6-REF temporal sequences.
Include:

* Existing production temporal schedule.
* Individual scene-linear samples.
* Accumulated scene-linear frames.
* Unquantized display output.
* Quantized 8-bit and 10-bit output.
* Encoded and decoded output.
* Exact timestamps.
* Observer states.
* Material times.
* Random seeds and sample positions.
* Configuration digests.

Retain the I6-R1 and I6-DEV controls where necessary.
Do not alter the accepted scene-linear references.
5. Audit the current temporal rendering implementation
Inspect actual source code rather than relying only on documentation.
Identify:

* Video frame timestamp convention.
* Frame centres.
* Shutter interval.
* Temporal sample count.
* Temporal sample positions and weights.
* Observer interpolation.
* Material evolution.
* Procedural field updates.
* Astronomical environment evaluation.
* Spatial sampling.
* Geodesic and orbit-table reuse.
* Adaptive integration scheduling.
* Accumulation format and precision.
* Display processing order.
* Frame output.
* Resume and replay behaviour.

Establish whether every temporal sample uses a mutually consistent observer and material state.
Identify which quantities are evaluated independently per sample and which are reused from a frame-centre approximation.
Document potential temporal approximations.
6. Define temporal integration
Clearly distinguish:

* An instantaneous image at a selected cinematic time.
* An exposure-integrated image.
* Temporal quadrature used to approximate that exposure.
* Motion blur as a presentation choice.
* Temporal supersampling used to reduce numerical integration error.

For an exposure-integrated frame, define the target as the weighted integral of scene-linear radiance across the selected shutter interval.
Do not average gamma-encoded or tone-mapped frames as a substitute for scene-linear integration.
Investigate the correctness of the current accumulation and presentation ordering.
Distinguish integrating different physical timestamps from evaluating multiple numerical samples at the same timestamp.
The desired frame must be defined before convergence can be measured.
7. Frame-rate and shutter investigation
Retain 60 FPS as the primary development target.
Compare selected 30 FPS controls where useful.
Investigate representative shutter intervals:

* Instantaneous.
* 90 degrees.
* 180 degrees.
* 360 degrees.

These are diagnostic presentation choices, not automatic production requirements.
Measure:

* Stellar motion visibility.
* Fine disk filament readability.
* Higher-order ring clarity.
* Motion aliasing.
* Apparent blur.
* Rapid angular expansion.
* Headset-like perspective views.

Do not assume a conventional 180-degree cinema shutter is optimal for pre-rendered 360-degree VR.
Do not permanently select the final shutter until the I8 observer journey is established.
8. Independent temporal reference integration
Construct an independently verifiable temporal-reference workflow.
Compare the current production schedule against progressively denser temporal quadrature.
Use appropriate sequences of sample counts such as:

* 
   1. 
* 
   2. 
* 
   4. 
* 
   8. 
* 
   16. 
* 
   32. 
* 64, where needed.

Do not assume that the largest chosen count is automatically converged.
For difficult cases, compare quadrature families or further refinement.
Use deterministic sample positions.
When comparing different temporal sample counts, hold the exposure interval fixed.
Changing the shutter interval changes the target image and is not a convergence test.
Perform selected joint spatial and temporal convergence experiments so that spatial error is not incorrectly attributed to temporal integration.
9. Error metrics
CINEMA-01/03 established that lower temporal variation does not necessarily indicate higher quality.
The encoded close disk varies less because compression removes genuine detail.
Use reference-based residuals in the appropriate numerical domain.
For each frame, define:
error = candidate − converged reference.
Measure:

* Absolute radiance error.
* Relative error with appropriate low-light handling.
* Integrated radiance error.
* Luminance error.
* Chromaticity error.
* Display-code differences.
* Temporal first differences of the residual.
* Temporal second differences of the residual.
* Persistent spatially coherent errors.
* Maximum and high-percentile errors.

Report errors separately for:

* Disk pixels.
* Direct disk images.
* Higher-order disk images.
* Stellar images.
* Diffuse sky.
* Shadow boundaries.
* Near-black regions.

Avoid allowing relative errors in almost-black pixels to dominate the assessment.
Preserve actual difference images and temporal residual maps.
Do not rely exclusively on whole-frame average brightness or one aggregate error statistic.
10. Survey the complete journey
Construct an economical temporal survey over the existing 300-second cinematic trajectory.
The purpose is to identify difficult regions, not to produce a complete high-quality film.
Use:

* Coarse sampling throughout the entire journey.
* Denser sampling where instability is detected.
* Representative consecutive-frame windows.
* Selected full-sphere and perspective views.

Include at minimum:

* Distant approach.
* Intermediate approach.
* Close disk.
* Near-edge-on geometry where relevant.
* 14 r_g.
* 4.9 r_g.
* Photon sphere.
* Immediately before and after horizon crossing.
* Interior.
* Film endpoint.
* Rear-facing universe.

Use exact observer states and timestamps.
Identify intervals with unusual changes in brightness, image structure, integration cost or sample-count requirements.
Recommend a targeted set of difficult temporal reference windows.
Do not render the entire film at expensive final-quality settings.
11. Stellar temporal stability
Strong-field stellar convergence remains a known mandatory production requirement for I10.
Investigate the temporal consequences of the existing hybrid architecture.
Measure:

* Explicit-source selection changes.
* Candidate-list changes.
* Individual image appearance and disappearance.
* Source flux continuity.
* PSF motion.
* Changes between explicit and unresolved representations.
* Partial disk occultation.
* Critical-curve crossing.
* Changes in lens magnification.
* Chromaticity changes from frequency shift.
* Contributions near the panorama seam and poles.

Use controlled individual-source experiments and selected dense-population scenes.
Distinguish:

* Physical image creation and disappearance near lensing caustics.
* Numerical popping.
* Under-sampled image motion.
* Changes caused by the explicit-star capacity.
* Legitimate source brightness variation.

Compare the existing 4,096-star configuration with selected deeper references.
Do not treat the current unresolved or mean-map fallback as a converged individual-star renderer.
Do not conceal its defects using temporal smoothing, larger artificial stars or stronger glare.
Preserve a compact suite of failing temporal cases for I10.
If a small local correction can be implemented without prejudicing the future forward-mapping architecture, evaluate it.
Do not implement the entire production stellar forward mapper during this iteration.
12. Higher-order disk temporal stability
Preserve the accepted RING-01/03 integration architecture.
Investigate:

* Narrow image motion across pixels.
* Changes in intersection count.
* Changes in integration classification.
* Orbit-table transitions.
* Graded sampling transitions.
* Adaptive scheduling.
* Shadow-edge stability.
* Partial occultation.
* Per-part spectral evaluation.

Use reference comparisons for second-, third-, fourth- and higher-order disk contributions.
Preserve and evaluate the crossing-5+ defect under I6-REF.
The known numerical excess remains assigned to I10 unless a straightforward correction is demonstrated.
Do not remove physical images to improve temporal statistics.
Distinguish genuine motion of a narrow luminous image from sampling instability.
13. Material temporal coherence
Preserve the accepted bounded D5 field.
Investigate whether the current material evolution is sufficiently smooth under the existing cinematic clock.
Measure:

* Local feature displacement.
* Differential rotation.
* Filament persistence.
* Changes in temperature.
* Material birth and decay.
* Temporal field interpolation.
* Local radiance continuity.
* Radiance filtering during motion.
* Numerical reproducibility.

Inspect whether texture-update timing or quantized simulation ticks introduce visible steps.
Do not reopen the accepted morphology or thermal material unless a specific significant defect is identified.
The physical orbital clock, thermal timescales and their relationship to cinematic time remain I8 requirements.
Distinguish the current renderer's treatment of source time from retarded emission-time rendering.
Do not claim that every observed source is evaluated at its physically correct past emission time if the current model uses an instantaneous-field approximation.
Document the significance of this limitation for later scientific review.
14. Observer and camera continuity
Audit the observer's cinematic trajectory and orientation.
Investigate:

* Position continuity.
* Velocity and acceleration.
* Orientation continuity.
* Basis-vector continuity.
* Interpolation across keyframes.
* Near-horizon numerical behaviour.
* Apparent angular-size changes.
* Forward and rear hemisphere motion.
* Panorama coordinate changes.

The event horizon must not introduce an artificial visual discontinuity.
Do not introduce an arbitrary horizon-crossing flash.
Separate numerical problems from deliberate cinematic changes in traversal speed.
Preserve the existing trajectory.
I8 remains responsible for the final physical and cinematic journey.
15. Adaptive temporal scheduling
Inspect the current production sample-count schedule.
Determine whether it is based on:

* Observer radius.
* Estimated screen-space motion.
* Apparent angular velocity.
* Material evolution.
* Strong-field classification.
* Heuristics.
* Measured error.

Compare fixed and adaptive sample counts on selected windows.
Investigate whether sample-count transitions themselves introduce discontinuities.
Develop measurable criteria for allocating temporal samples.
Potential indicators:

* Maximum expected angular displacement.
* Estimated local radiance variation.
* Narrow-image motion.
* Material frequency content.
* Exposure duration.
* Reference-based convergence data.

Do not introduce an expensive adaptive estimator without measuring its benefit.
Do not optimize solely to reduce sample counts.
The goal is a demonstrably adequate rendering approximation.
16. Deterministic sample sequences
Investigate the numerical properties of the temporal sample sequence.
Compare existing samples against appropriate deterministic stratified or low-discrepancy alternatives where justified.
Measure:

* Convergence.
* Temporal aliasing.
* Correlation between adjacent frames.
* Periodicity.
* Seam consistency.
* Reproducibility.

Avoid introducing frame-dependent random noise that merely converts coherent artifacts into flicker.
Preserve bit-exact resume and replay where the current architecture supports it.
Explicitly document any unavoidable non-determinism.
17. Spherical temporal consistency
Evaluate temporal stability over the complete celestial sphere.
Include:

* Longitude seam.
* Zenith.
* Nadir.
* High latitudes.
* Rotated panorama orientations.
* Features crossing the seam.
* Stars passing near a pole.
* Extended luminous arcs.

Distinguish errors originating from the physical renderer, spherical projection, glare and perspective viewport resampling.
Retain the accepted compact spherical glare architecture.
Do not use only forward-facing perspective images to assess temporal quality.
Full headset angular sampling remains I11.
18. Display-domain temporal response
Use I6-REF.
Compare:

* Scene-linear reference.
* Unquantized display transform.
* Glare off and on.
* Fixed exposure.
* Fixed white balance.
* Highlight shoulder.
* Gamut handling.
* 8-bit output.
* 10-bit output.
* Fixed dither.

Determine how the display transform amplifies or compresses existing residuals.
Do not interpret a reduction in displayed variation as proof of improved physical convergence.
Do not alter the accepted look simply to conceal rendering instability.
The final look and delivery transform remain independently configurable.
19. Video compression baseline
CINEMA-01/03 found that compression-related temporal residuals substantially exceed 10-bit quantization residuals in selected sequences.
Reproduce this result.
Investigate the complete encoding path, including:

* Input frame format.
* RGB-to-YCbCr conversion.
* Quantization.
* Chroma subsampling.
* Chroma siting.
* Encoder preset.
* CRF or bitrate.
* GOP structure.
* B-frames.
* Reference frames.
* Lookahead.
* Threading.
* Rate control.
* Decoding.
* Output colour metadata.

Preserve a high-quality decoded reference where practical.
Distinguish 4:2:0 chroma loss from lossy compression.
20. Native 8K real-motion encoding
The previous experiments largely used short reduced-resolution sequences, held panoramas or a synthetic translating image.
Generate selected genuine native 8K motion windows.
Choose representative intervals of manageable length.
Include:

* Distant starfield and black hole.
* Close evolving material.
* Strong-field narrow luminous structures.
* Dark rear-facing sky.

Render each source window once and reuse its frames across encoding experiments.
Compare meaningful encoding candidates rather than an unnecessarily exhaustive Cartesian parameter search.
Investigate:

* 8-bit control.
* 10-bit standard master.
* 10-bit lightweight master.
* Selected CRF levels.
* Practical higher-quality bitrates.
* Lossless or 4:4:4 diagnostic where feasible.

Measure:

* Spatial residual.
* Temporal residual.
* Disk filament retention.
* Small stellar image retention.
* Stellar colour saturation.
* Near-black gradient quality.
* Banding.
* Output size.
* Encoding time.
* Peak resident and committed memory.

Do not evaluate the complete final film.
21. YouTube upload-quality considerations
The supplied 25-second YouTube test uses approximately 18 Mbps.
This is suitable as a preliminary compatibility diagnostic, but it is not necessarily a production-quality upload reference.
Current YouTube official SDR guidance recommends:

* 8K at 24–30 FPS: 80–160 Mbps.
* 8K at 48–60 FPS: 120–240 Mbps.

The documented recommended codec and our HEVC source differ, so do not assume identical quality at identical bitrates.
Treat these figures as useful comparison points rather than guaranteed optimal HEVC settings.
Reference:
https://support.google.com/youtube/answer/1722171
Investigate whether a higher-quality short diagnostic materially improves source quality.
If the owner supplies actual YouTube playback feedback or a genuine transcoded rendition, incorporate it.
Do not confuse YouTube Studio's downloadable copy with a guaranteed reproduction of the highest-quality playback stream.
Do not upload anything without authorization.
22. Memory-efficient production workflow
The owner's system has:

* NVIDIA RTX 3050 4 GB Laptop GPU.
* Intel Core i5-13500H.
* 16 GB system RAM.
* Windows 11.

CINEMA-01/03 measured approximately:

* Standard 10-bit x265 encoder: 10.7 GiB peak committed memory.
* Lightweight 10-bit encoder: 6.8 GiB peak committed memory.

The standard configuration caused substantial page-file growth and nearly exhausted disk space.
Investigate the practical architecture for final rendering and encoding.
Compare:
A. Existing simultaneous rendering and streaming encode.
B. Separate rendering and encoding phases.
C. Recoverable short intermediate segments.
D. Compressed intermediate frames or masters.
E. Other justified memory-efficient approaches.
Measure:

* System committed memory.
* Process working set.
* VRAM.
* Peak disk usage.
* Intermediate storage.
* Rendering overhead.
* Encoding overhead.
* Recovery after interruption.
* Quality loss from intermediate encoding.
* Ability to change delivery settings without repeating expensive physical rendering.

Do not assume that intermediate storage must retain every raw frame.
Consider the difference between preserving raw physical radiance, preserving display-linear output and preserving already encoded delivery frames.
Each supports different subsequent changes.
Recommend a scalable workflow appropriate to the actual system constraints.
23. Resume, replay and segment boundaries
The eventual full film may require substantial rendering time.
Validate:

* Interruption and resume.
* Exact timestamp restoration.
* Material-state restoration.
* Sample-sequence restoration.
* Dither reproducibility.
* Duplicate or omitted frame detection.
* Segment ordering.
* Timestamp continuity.
* Audio compatibility where applicable.
* Encoder segment joining.

Investigate whether separately encoded segments introduce visible GOP, bitrate or brightness discontinuities.
Preserve meaningful recovery checkpoints.
Do not require restarting the entire render after a failure near the film's end.
24. Performance
Measure temporal integration cost separately from:

* Spatial integration.
* Material updates.
* Stellar evaluation.
* Higher-order disk evaluation.
* Display processing.
* GPU readback.
* Encoder cost.
* Storage overhead.

Use representative RTX 3050 measurements.
Estimate the cost of alternative temporal schedules across the current journey using measured data.
Do not extrapolate a single expensive photon-sphere frame to the entire film.
Report the uncertainties of any full-film cost estimate.
The full production performance redesign remains I10.
25. Required visual deliverables
Generate compact, clearly labelled comparisons.
Include:

* Production temporal sampling against reference.
* Slow-motion diagnostics for selected unstable features.
* Real-time motion comparisons.
* Temporal residual maps.
* Stellar-source continuity examples.
* Higher-order ring stability.
* Material motion.
* Horizon-crossing continuity.
* Spherical seam and pole motion.
* Encoding comparisons.

Use matched timestamps and identical source conditions.
Where a comparison uses an altered shutter or playback speed, label it clearly.
Do not interpolate frames merely to make a diagnostic look smoother.
26. Regression
Run complete CPU and OpenGL regression suites.
Preserve:

* All frozen I6 and earlier configurations.
* Scene-linear reproducibility.
* Exact accepted display presets.
* Deterministic dither.
* Resume functionality.
* HDR safety.
* Signed colour handling.
* Geodesic validation.
* Spherical seams and poles.
* Strong-field stellar convergence cases.
* Crossing-5+ failing cases.

Investigate the OpenGL teardown warnings in the supplied regression logs.
The previous full suite passed, but pyglet reports resource-deletion exceptions during cleanup.
Establish whether these are harmless context-lifetime warnings or evidence of resource leaks that could affect long-running rendering.
Correct locally if appropriate.
Do not undertake an unrelated dependency migration.
27. Preserve later-phase requirements
I8:

* Mandatory outer-disk extension investigation.
* Re-derived reach and occultation.
* Outer material and thermal spectrum.
* Radial normalization.
* Physical time and material clock.
* Final observer journey.
* Reassessment of cinematic presentation.
* Temporal revalidation after major changes.

I9:

* Stellar population uncertainties.
* Temperature-floor sensitivity.
* Phenomenological material limitations.
* Absolute photometry.
* Source-time approximations and scientific implications.

I10:

* Mandatory stellar convergence.
* Robust forward-mapped image integration or equivalent.
* Crossing-5+ correction.
* Higher-order image scheduling.
* GPU architecture.
* Final glare headroom.
* Readback optimization.
* Final temporal revalidation after renderer changes.

I11:

* Actual headset playback.
* YouTube delivery.
* Angular resolution.
* Comfort.
* Final delivery settings.

28. Deliverables
Create docs/TEMPORAL-01-01.md and a compact independent-review ZIP.
Include:

1. Existing temporal implementation audit.
2. Frozen temporal controls.
3. Exposure and temporal-integration definitions.
4. Full-journey economical survey.
5. Representative temporal reference convergence.
6. Spatial-versus-temporal error attribution.
7. Stellar temporal diagnostics.
8. Higher-order disk diagnostics.
9. Material and observer continuity.
10. Adaptive-schedule findings.
11. Spherical temporal diagnostics.
12. Display and quantization comparisons.
13. Native 8K real-motion encoding results.
14. Memory and production-workflow investigation.
15. Resume and segment-boundary validation.
16. Representative matched motion clips.
17. Residual maps and numerical data.
18. Performance measurements.
19. Raw regression logs.
20. Recommended next temporal iteration.
21. Explicit preserved failing cases and later-phase responsibilities.

Update PROJECT_CONTEXT.md, DECISION_LOG.md, CURRENT_STATE.md, PHYSICS.md, BENCHMARKS.md and applicable repository records.
29. Acceptance philosophy
Quality takes precedence over iteration count.
Do not mistake physical brightness variation for numerical flicker.
Do not mistake temporal smoothing for correct integration.
Do not mistake reduced motion after compression for improved temporal fidelity.
Do not mistake aggregate radiance conservation for preserved astronomical image structure.
Every experiment must deliver meaningful scientific, visual, numerical, architectural or diagnostic progress.
The first I7 iteration should establish the problems, their causes and the reference methodology before attempting a broad temporal-rendering redesign.
Stop for independent review before proceeding to TEMPORAL-01/02 or closing I7.
```

## 2026-12-12 · TEMPORAL-01 / 02 — Targeted temporal integration, efficient scheduling and recoverable production

- **Received:** 2026-12-12, pasted into the Claude Code session; work on branch `temporal-01-iteration-02` from `1d6b626`.
- **Status:** delivered on 2026-12-13; accepted by independent review on 2026-12-14 (see TEMPORAL-01 / 03). I7 open. See [TEMPORAL-01-02.md](docs/TEMPORAL-01-02.md).

```text
TEMPORAL-01 / Iteration 02 — Targeted temporal integration, efficient scheduling and recoverable production
1. Independent review decision
TEMPORAL-01/01 is accepted.
The independent reviewer accessed the 285-entry archive, verified that the bundled report matches the separately uploaded Markdown report byte for byte, inspected representative native display comparisons, temporal residual maps, joint spatial-temporal residual maps, numerical JSON, encoder diagnostics, resume results and regression logs.
Accepted:

* Scene-linear exposure integration.
* Temporal reference methodology within its demonstrated scope.
* Full-journey diagnostic survey.
* Separation of temporal, spatial and material-reuse errors.
* Material continuity.
* Observer and horizon-crossing continuity.
* Spherical temporal consistency within tested limits.
* Ten-bit master preference.
* Native 8K real-motion encoder methodology.
* Lossless intermediate architecture in principle.
* Atomic per-frame output and sidecars.
* Interrupted-render recovery.
* Pyglet shadow-window VRAM retention correction.
* Preservation of the frozen I6 temporal baseline.

I7 remains open.
Preferred physical and cinematic reference remains I6-REF, digest f1c79254b16d4052.
Keep the interactive default unchanged.
The current production temporal schedule is a frozen control, not the preferred future schedule.
2. Primary objectives
A. Diagnose and correct shadow-boundary temporal integration.
B. Replace excessive global temporal sampling with a justified, measured schedule.
C. Bound or remove significant R3 material field approximation errors.
D. Improve video encoding quality using representative native 8K motion.
E. Consolidate recoverable, memory-efficient and storage-aware production.
F. Complete isolated regression validation.
Do not reopen accepted material morphology, physical spectra, astronomical populations, cinematic grading or geodesic geometry without evidence of a specific significant defect.
Do not undertake I10's stellar forward-mapping architecture during this iteration.
3. Freeze TEMPORAL-01/01
Preserve:

* Existing I6-REF production schedule.
* Existing R3 field reuse.
* Exact-field temporal controls.
* All eleven temporal reference windows.
* Shadow-boundary residual maps.
* Joint spatial-temporal references.
* Single-star failing cases.
* Capacity comparison.
* Native 8K source-master hashes.
* Encoder benchmark configurations.
* Resume and interruption tests.
* GPU teardown results.

Record actual sample positions, exposure intervals, spatial offsets, component masks, field times and configuration digests.
Preserve every earlier frozen reference.
4. Reference methodology qualifications
The 129-point exposure grid is accepted as an efficient way to derive multiple midpoint, trapezoid and Simpson estimates.
However, these estimates share an underlying sample grid.
For smooth integrands, their agreement provides useful convergence evidence. For discontinuous moving boundaries, they may share similar sampling errors.
For selected difficult shadow-boundary pixels, construct a more independent reference using:

* Additional time samples at different positions.
* Higher spatial sampling where relevant.
* Explicit visibility-transition localization.
* Independent interval subdivision.
* Another justified high-accuracy integration method.

Do not simply declare 64 samples converged in every boundary pixel because aggregate P99 error is small.
Report the uncertainty of the localized reference.
Retain the existing reference grid for ordinary regions.
5. Diagnose shadow-boundary error
The production renderer exhibits:

* Shadow-boundary P99 relative error of approximately 1–8.5%.
* Individual display differences reaching approximately 50 ten-bit codes.
* A narrow elevated-error line in representative residual maps.

Investigate whether the principal causes are:

* Binary visibility changes within the exposure.
* Inadequate spatial coverage.
* Changes in captured-versus-escaping classification.
* Near-critical ray behaviour.
* Narrow higher-order disk images.
* Partial occultation.
* Incorrect interaction between footprint integration and temporal integration.
* Material variation.
* Stellar integration.

Separate these causes rather than treating every residual near the shadow as the same defect.
Use native 8K diagnostic crops and isolated component views.
Include distant, intermediate, 14 r_g, close disk, photon sphere, horizon and interior states.
Measure the width, spatial coherence and persistence of the residual boundary.
6. Targeted shadow-boundary integration
Investigate inexpensive, physically consistent approaches such as:
A. Existing uniform temporal quadrature.
B. Higher temporal sampling restricted to affected regions.
C. Fractional spatial-temporal coverage integration.
D. Visibility-event localization and interval splitting.
E. Conservative boundary-region classification followed by refinement.
These are candidate approaches, not mandatory implementations.
A moving visibility transition can sometimes be integrated more accurately by locating its crossing time than by uniformly increasing the number of full-scene evaluations.
However, do not assume that fractional shadow coverage multiplied by one radiance value is exact. Visible radiance can vary substantially near the critical curve.
Preserve the actual time-dependent emission and optical mapping.
Investigate:

* Multiple transitions within an exposure.
* Tangential boundary motion.
* Different spatial sample locations.
* Extended luminous arcs.
* Stellar images near the boundary.
* Disk occultation.

Do not artificially blur the shadow, enlarge the photon ring or suppress higher-order images.
Do not introduce screen-space smoothing as a substitute for coverage integration.
7. Shadow-boundary acceptance
Use the improved localized reference.
Report:

* Absolute scene-linear error.
* Guarded relative luminance error.
* Display-domain P95, P99 and P99.9.
* Maximum display difference.
* Number and angular extent of affected pixels.
* First and second temporal differences of the residual.
* Integrated radiance.
* Actual native visual comparisons.

The desired result is a meaningful reduction in the localized error without compromising the accepted shadow geometry or narrow physical images.
Aim to reduce the existing 1–8.5% boundary P99 errors substantially, and eliminate large coherent display residuals where practical.
Do not impose an unsupported universal maximum-error threshold merely to declare convergence.
Establish justified bounds from reference uncertainty, angular extent and actual visual significance.
Retain any unresolved numerical defect as an explicit failing case.
8. Temporal schedule redesign
The existing schedule is:

* 4 samples for 12,936 frames.
* 8 samples for 60 frames.
* 16 samples for 5,004 frames.

The existing estimated rendering cost is 60.64 hours, excluding encoding.
The fixed four-sample estimate is 30.43 hours.
The exact-field four-sample measurements achieve approximately 0.09–0.17% P99 error in the tested strong-field regions.
Compare:

* Existing production schedule.
* Fixed four samples.
* Fixed eight samples.
* Four samples with targeted boundary refinement.
* A simple measured adaptive schedule.
* Other configurations only where they demonstrate a meaningful benefit.

Use the established displacement indicators:

* Shadow-edge motion.
* Narrow critical-image motion.
* Stellar angular motion.
* Material displacement within the exposure.

A displacement criterion alone is not proof of convergence. Validate it against actual residuals.
Prefer the simplest schedule that meets the required accuracy.
Do not introduce an unnecessarily expensive adaptive estimator.
9. Sampling schedule validation
Re-evaluate all eleven temporal reference windows.
Include additional windows at:

* 212–216 seconds.
* Existing sample-count transitions.
* Maximum shadow-edge displacement.
* Maximum material displacement.
* Strongest stellar aberration.
* Horizon crossing.

Use identical exposure targets.
The proposed general-region target is P99 below 0.5 equivalent ten-bit display codes.
Also measure:

* Component-specific errors.
* Boundary-specific errors.
* Bright-source errors.
* Frame-to-frame residual.
* High-percentile and maximum differences.
* Spatial extent of errors.

Do not use general-region P99 to hide narrow coherent defects.
The display comparisons in iteration 01 omit glare because they operate on crops. Retain that diagnostic, but validate selected successful candidates on complete panoramas with the actual I6-REF display pipeline.
Check schedule transitions for changes in numerical error and visible continuity.
Preserve the current 180-degree shutter provisionally.
The final shutter decision remains dependent on the I8 observer journey.
10. R3 material field reuse
The current R3 approximation contributes as much error as temporal quadrature in some regions.
At 30 r_g:

* Four-sample exact-field P99 error: 0.033%.
* R3 field-reuse P99 error: 0.096%.

At 14 r_g:

* Exact-field error: 0.077%.
* Field-reuse error: 0.097%.

With fewer temporal samples, exact field regeneration may become an inexpensive alternative.
Compare:
A. Existing adaptive field reuse.
B. Exact field evaluation for every temporal sample.
C. A stricter displacement-based reuse criterion.
D. Interpolation between bracketing fields, only if justified.
Measure:

* Material-specific scene-linear error.
* Display-domain error.
* Temporal residual.
* Local feature coherence.
* Radiance-filtering consequences.
* GPU update cost.
* Peak VRAM.
* Total frame cost.

If investigating interpolation, distinguish interpolating the underlying material from interpolating emitted radiance.
D5's thermal response is nonlinear.
Do not introduce field interpolation without verifying that it preserves the intended energy and material behaviour.
Prefer exact-field evaluation if its cost is acceptable.
11. Rendering performance
Repeat representative native 8K benchmarks for the selected schedule and field configuration.
Measure:

* Number of temporal evaluations.
* Number of spatial passes.
* Targeted boundary-refinement cost.
* Field updates.
* Physical rendering.
* Display processing.
* Readback.
* Intermediate writing.
* Peak VRAM.
* System committed memory.

Update the complete-film cost estimate using measured configurations across the current journey.
Distinguish measured costs from extrapolated costs.
The previous estimate's range reflects calibration spread, not a complete statistical confidence interval.
Do not claim that the final production film will render in 30 hours. I8 and I10 may substantially alter the workload.
12. Preserve stellar failing cases for I10
The stellar investigation establishes a fundamental limitation.
The Gaussian image width depends on the numerical sample footprint, so increasing spatial sampling changes the target image rather than converging toward a fixed image.
I10 must distinguish:

* Physical source angular extent.
* Lensed image geometry.
* Final pixel reconstruction.
* Numerical sample footprint.
* Optical glare.

Preserve the failing 30-degree star:

* Photon sphere flux recovery: approximately 75–93%.
* Horizon flux recovery: approximately 67–92%.
* Frame-to-frame flux-ratio changes up to 21%.

Retain the proposed I10 acceptance criteria:

* Flux ratio within 1% of the validated reference.
* Frame-to-frame ratio change below 0.5% in the preserved failing case.

Also preserve:

* 4,096 versus 16,384 explicit-source comparison.
* Sample-count-dependent stellar PSF.
* Mean-map representation limitation.
* Existing strong-field stellar convergence cases.

These acceptance criteria apply to the defined diagnostic cases, not all possible astrophysical image transitions.
Do not smooth, enlarge or recolour stars to conceal the defects.
13. Physical clock and source time
Preserve the existing observer trajectory during this iteration.
Carry to I8:

* The deliberate acceleration discontinuity in the cinematic clock at the horizon.
* Near-stationary material evolution after the horizon.
* Physical observer time.
* Material pattern speed.
* Shutter selection after the journey is revised.

Clarify whether proper time and material time in the implementation are expressed in geometric units or physical seconds.
For scenario B, one gravitational time unit is approximately 4,925 physical seconds.
The instantaneous-field approximation is documented and accepted only as an explicit approximation.
Carry to I9:

* Different emission times for direct and higher-order images.
* The reported 10–20 r_g/c delay scale.
* The effect of those delays on evolving thermal material.
* Whether retarded emission-time modelling is necessary for the final scientific interpretation.

Do not implement retarded-time rendering during this iteration.
14. Metric consistency
Keep scene-linear, display-linear and encoded-domain residuals separate.
The previous report compares encoding RMS residuals with rendering P99 residuals.
That is useful qualitatively but does not establish an exact numerical ratio between the two.
For selected matched sequences, measure both rendering and delivery errors using compatible:

* Numerical domains.
* Regions.
* Frame sets.
* Residual definitions.
* Statistical measures.

Preserve absolute residual measures independently of relative-error floors.
The current guarded luminance floor derives from a provisional LCD visibility assumption. It must not conceal physically meaningful faint-sky or stellar errors.
Include sensitivity to the floor where relevant.
Do not make definitive claims of headset invisibility without actual playback evidence.
15. Native 8K encoder selection
The current tests favour standard x265 settings over lightweight settings on real motion.
However, the available standard encoder comparison is primarily CRF 16.
Evaluate:

* Standard 10-bit CRF 16.
* Standard 10-bit CRF 13.
* Standard 10-bit CRF 12.
* Selected higher-quality reference.
* Existing lightweight CRF 12 control.
* Relevant bitrate-controlled comparison around 240 Mbit/s.

Do not repeat every previously investigated candidate.
Use the same lossless source masters whenever possible.
Extend selected real-motion sequences beyond the current 24-frame windows.
Include enough frames to evaluate multiple GOPs, lookahead and rate-control behaviour.
Prefer short native 8K sequences of manageable rendering cost over a complete film render.
Measure:

* Overall and regional RMS.
* P99 and high-percentile error.
* Fine material detail.
* Stellar peaks.
* Stellar saturation.
* Dark-sky fidelity.
* Temporal residual.
* Compression stability.
* Bitrate.
* File size.
* Encoder speed.
* Working set and committed memory.

The current 16 GB laptop must not run simultaneous memory-intensive encoding analyses.
Do not assume that standard CRF 12 has the same memory requirements as standard CRF 16.
16. GOP structure and compression boundaries
The interrupted-render tests establish that separately encoded short delivery segments produce periodic quality changes at their keyframes.
Investigate:

* Continuous delivery encoding.
* Fixed closed GOPs.
* Longer independently encoded delivery batches.
* Keyframe alignment.
* Scene-cut behaviour.
* Rate-control recovery.
* Concatenation without re-encoding.

Distinguish lossless recovery checkpoints from delivery GOP boundaries.
A two-second lossless intermediate segment need not imply a two-second independently encoded delivery segment.
Measure quality pulses using consecutive decoded frames near segment and GOP boundaries.
Verify timestamps, frame counts, audio synchronization and metadata.
Prefer the simplest reliable configuration.
17. Chroma subsampling and colour metadata
The current results establish that 4:2:0 alone retains only approximately 55–59% of measured stellar saturation in the tested sources.
Preserve the 4:4:4 diagnostic reference.
Do not adopt 4:4:4 delivery solely because it provides a higher saturation metric.
The previous lossy 4:4:4 test provides limited improvement at substantial memory and processing cost.
Verify:

* Actual chroma siting.
* RGB-to-YCbCr matrix.
* Limited-range conversion.
* Primaries.
* Transfer metadata.
* Encoder and decoder conventions.

The report notes that the encoder's chroma location was left to defaults and not measured.
Resolve that ambiguity in the preferred encoding configuration.
Preserve the independent delivery transformations established during I6.
Actual Quest and YouTube response remains unvalidated.
18. Production intermediate architecture
Accept lossless FFV1 10-bit RGB as the preferred candidate for preserving rendered delivery frames.
The measured average is approximately 29 MB per 8K frame.
At 60 FPS:

* Two-second segment: approximately 3.48 GB.
* Five-minute film: approximately 522 GB.

The full scene-linear intermediate is considerably larger.
Explicitly distinguish:

* Physical scene-linear master.
* Display-linear master.
* Display-encoded RGB master.
* Delivery video.

Each preserves a different range of later editing options.
A lossless display-encoded master does not allow arbitrary changes to the cinematic look without loss or physical rerendering.
Do not represent it as a substitute for the physical scene-linear reference.
19. Resolve the storage and concatenation strategy
The previous recommendation proposes discarding intermediate masters after processing each passage while also recommending a single final encode from all joined lossless masters.
These objectives need an explicit storage strategy.
Investigate at least:
A. Full lossless-master retention followed by one delivery encode.
B. Bounded-storage batch rendering and encoding.
C. Larger verified delivery batches with aligned closed GOPs.
D. External intermediate storage.
Do not assume the owner has an additional 522 GB available.
Do not require purchasing hardware before establishing the practical alternatives.
Develop a configurable production workflow supporting:

* Full-master retention where storage permits.
* Bounded temporary storage.
* Configurable segment length.
* Configurable delivery-batch length.
* Recovery checkpoints.
* Verified output before intermediate deletion.
* Explicit preservation or deletion policy.

Default to preserving expensive completed work.
Do not automatically delete the only recoverable source of a rendered passage.
20. Disk-space and memory safeguards
The previous experiments encountered critically low free system-drive space and substantial page-file growth.
Add practical safeguards before long-running rendering and encoding:

* Available disk-space checks.
* Estimated intermediate size.
* Estimated output size.
* Page-file growth allowance.
* Configurable minimum free-space reserve.
* Detection of existing partial outputs.
* Safe interruption before disk exhaustion.
* Explicit error reporting.

Monitor peak committed memory and working set separately.
Do not launch multiple heavy encoders automatically.
Where appropriate, isolate renderer and encoder processes.
Measure the overhead of creating a renderer per segment versus keeping a renderer alive across several recoverable checkpoints now that the VRAM leak is corrected.
Choose the most reliable practical option.
21. Resume and integrity consolidation
Retain the atomic PNG and JSON-sidecar changes.
Extend recovery tests to the selected lossless intermediate format.
Verify:

* Interruption during rendering.
* Interruption during intermediate writing.
* Interruption during final encoding.
* Missing or corrupted manifests.
* Truncated intermediate files.
* Duplicate and omitted frames.
* Configuration mismatch.
* Exact resumed timestamps.
* Material state reproducibility.
* Deterministic dither.
* Segment integrity.
* Recovery without unnecessary physical rerendering.

Do not treat a segment as complete merely because a file exists.
Verify expected frame counts and appropriate integrity records.
Test the chosen bounded-storage workflow using a small reproducible sequence.
22. Spherical metadata and final muxing
The current concatenation test loses spherical metadata.
Integrate metadata restoration and verification into the final assembly workflow.
Validate:

* Monoscopic equirectangular projection.
* Spherical metadata.
* Frame rate.
* Resolution.
* Colour metadata.
* Signal range.
* Codec.
* Frame count.
* Continuous timestamps.
* Audio synchronization, where applicable.

Do not claim actual headset or YouTube compatibility solely from container metadata.
The existing playback tests and future actual device validation remain required.
23. GPU resource lifetime
Accept the shadow-window correction.
The supplied diagnostic shows approximately 2,002 MiB of retained VRAM after six renderer instances before the correction, and 10 MiB after the correction.
Preserve the repeated-create/destroy regression.
Investigate the offline context contract sufficiently to document it accurately.
The new diagnostic reports OpenGL 4.6 with a profile mask of zero, while the previous context reports OpenGL 3.3 with a core-profile bit.
A zero profile mask alone is insufficient to establish the exact context profile.
Verify:

* Context creation attributes.
* Validity of the profile-mask query.
* Core versus compatibility behaviour.
* Shader version.
* Relevant renderer capabilities.
* Repeated initialization and cleanup.

Do not undertake a broad pyglet migration solely to restore the old context version.
If the changed context is acceptable and frozen output remains exact, retain the memory correction.
24. Regression
Run the complete CPU suite.
Run the entire OpenGL suite in isolation, with no simultaneous high-memory encoding or analysis.
Iteration 01 recorded 231 passes and two allocation failures in its initial full OpenGL run, followed by two successful isolated reruns.
This is not the same as a single clean full-suite run.
Require a clean isolated full-suite result before final I7 acceptance, or explicitly diagnose and document any remaining failure.
Verify:

* Frozen I6 temporal baseline.
* Earlier display and physical references.
* Deterministic rendering.
* Temporal schedule independence.
* Exact-field and reuse controls.
* Resume integrity.
* GPU resource lifetime.
* Signed colour.
* HDR safety.
* Spherical seams and poles.
* Stellar failing cases.
* Crossing-5+ failing case.

Record new regression tests and actual logs.
25. Preserve later-phase requirements
I8:

* Mandatory outer-disk investigation.
* Revised reach and occultation.
* Outer material and thermal spectrum.
* Radial flux normalization.
* Physical observer and material clocks.
* Journey composition.
* Shutter selection.
* Exposure and white balance.
* Temporal revalidation.

I9:

* Stellar population limitations.
* Temperature-floor sensitivity.
* Phenomenological thermal material.
* Absolute photometry.
* Instantaneous-field approximation and retarded emission-time significance.

I10:

* Mandatory stellar spatial and temporal convergence.
* Sample-count-independent stellar image definition.
* Robust image-branch enumeration.
* Forward-mapped stars or equivalent.
* Preserved 30-degree-star failure.
* Explicit-star capacity and mean-map limitations.
* Crossing-5+ correction.
* Higher-order image scheduling.
* GPU architecture.
* Glare headroom.
* Readback optimization.
* Final temporal revalidation.

I11:

* Actual Quest playback.
* Actual YouTube delivery.
* Angular resolution.
* Viewer comfort.
* Final delivery settings.

Do not close a known production-quality defect merely because its correction belongs to a later phase.
26. Deliverables
Create docs/TEMPORAL-01-02.md and a compact independent-review ZIP containing:

1. Shadow-boundary error attribution.
2. Independent localized reference validation.
3. Targeted integration candidates.
4. Accepted or preferred boundary correction.
5. Temporal schedule comparisons.
6. R3 field-reuse findings.
7. Native visual and residual comparisons.
8. Full-sphere validation of selected candidates.
9. Updated temporal convergence tables.
10. Native 8K performance.
11. Revised film-cost estimates.
12. Standard high-quality 10-bit encoder experiments.
13. Longer real-motion compression comparisons.
14. GOP and segment-boundary findings.
15. Chroma and metadata validation.
16. Storage-aware production workflow.
17. Lossless recovery tests.
18. Resource-lifetime and context findings.
19. Raw isolated regression logs.
20. Preferred new temporal configuration.
21. Explicit outstanding defects and I7 closure recommendations.

Update PROJECT_CONTEXT.md, DECISION_LOG.md, CURRENT_STATE.md, PHYSICS.md, BENCHMARKS.md and applicable repository records.
27. Acceptance philosophy
Quality takes precedence over iteration count.
A reduced temporal sample count is acceptable only when supported by reference convergence.
Do not sacrifice a scientifically meaningful narrow image to improve performance.
Do not confuse rendering residuals with video compression residuals.
Do not conceal stellar instability using blur or temporal smoothing.
Do not trade away recovery reliability merely to simplify encoding.
The objective is a visually coherent, numerically defensible and practically producible VR film.
Stop for independent review before closing I7 or proceeding to TEMPORAL-01/03.
```

## 2026-12-14 · TEMPORAL-01 / 03 — Temporal consolidation, production validation and native resource safety

- **Received:** 2026-12-14, pasted into the Claude Code session; work on branch `temporal-01-iteration-03` from `90954ad`.
- **Status:** delivered on 2026-12-14; accepted by independent review on 2026-12-15 (see JOURNEY-01 / 01). I7 complete within its current engineering scope. See [TEMPORAL-01-03.md](docs/TEMPORAL-01-03.md).

```text
TEMPORAL-01 / Iteration 03 — Temporal consolidation, production validation and native resource safety
1. Independent review decision
TEMPORAL-01/02 is accepted. I7 remains open.
The independent reviewer accessed the 253-entry archive, verified ZIP integrity and byte-identical report correspondence, inspected actual boundary and photon-ring comparisons, checked numerical JSON, encoder results, production recovery diagnostics and regression logs.
The supplied assembled films A, B, G and H were independently verified to have identical SHA-256 hashes. The A film decoded successfully and its stream characteristics were verified.
Accepted:

* Independent localized temporal reference methodology.
* Attribution of boundary errors primarily to higher-order disk images.
* Geometry-driven selective temporal refinement.
* Exact material evaluation per base temporal sample.
* Retention of the 4/8/16 base schedule.
* 32 boundary samples as the development candidate.
* 64 boundary samples as a quality alternative.
* First-frame texture allocation correction.
* Removal of unused refinement buffers.
* Corrected chroma siting.
* FFV1 lossless intermediate architecture.
* Verified recovery and manifest reconstruction.
* Configurable retention policies.
* Automatic spherical metadata restoration.

Preferred configuration:
replace(PRESETS["I6-REF"], field_reuse="exact", boundary_total=32, boundary_flag="geometric", boundary_k=2.0)
Reported digest: 9b36b2ea94a628da.
Establish this as I7-DEV, preserving every earlier preset and the interactive default.
2. Scope
This should be a focused consolidation iteration.
Primary objectives:
A. Diagnose the reproducible native OpenGL crash.
B. Consolidate the boundary-refinement configuration.
C. Establish manageable native 8K encoder resource requirements.
D. Investigate and reduce keyframe quality pulsing.
E. Validate I7-DEV through the complete recoverable production workflow.
F. Prepare I7 closure and I8 handover.
Do not repeat the complete temporal convergence investigation.
Do not reopen accepted material morphology, physical spectra, stellar populations, cinematic grading or observer geometry.
Do not implement the complete I10 stellar or photon-ring spatial integration redesign.
3. Freeze TEMPORAL-01/02
Preserve:

* Frozen I6-REF.
* TEMPORAL-01/01 references.
* Independent localized boundary references.
* 32-, 64- and 256-sample boundary experiments.
* Native full-sphere comparisons.
* Exact-field and R3 controls.
* Geometric and hybrid flag diagnostics.
* First-frame texture-binding failure reproduction.
* Encoder source-master hashes.
* Production recovery tests.
* Context and resource diagnostics.
* Every preserved failing case.

Record complete configuration and environment information.
Distinguish frozen controls from provisional new defaults.
4. Priority investigation — native OpenGL access violation
The current full suite reproducibly crashes in:
tests/test_sky01.py::CatalogueSkyGL::test_catalogue_stars_conserve_flux_and_render_finite
The stack reaches vao.render in tools/sky01_gpu.py.
Evidence:

* Current full collection repeatedly crashes.
* SKY-01 passes in isolation.
* Collection of test_temporal02 can influence the crash even when its tests are deselected.
* The previous baseline passes the complete suite with cold and warm caches.
* The remaining reduced collection passes.
* Frozen rendering output remains exact.

Do not describe the root cause as established.
The hypothesis of latent native-memory corruption or invalid resource lifetime is plausible but unproven.
Investigate:

* Context creation and destruction.
* Context-current state.
* Standalone versus windowed contexts.
* Shared object namespaces.
* VAO, buffer, framebuffer and program lifetime.
* Resource deletion ordering.
* Buffer bounds and attribute layouts.
* Cross-context object usage.
* Stale GL state.
* Texture-unit bindings.
* Python garbage-collection timing.
* Native library interactions.

Inspect the actual diagnostic and production source.
Attempt to construct the smallest reliable reproducer.
Use collection-only and import-only bisection where appropriate.
Distinguish an import-set dependency from a demonstrated root cause.
5. Native diagnostics and authorization
Investigate application-local debug contexts, available GL diagnostics and KHR_debug where supported.
Record actual error messages, context identifiers and relevant object state.
Prefer targeted instrumentation over broad unrelated changes.
Do not enable system-wide Windows Page Heap, replace GPU drivers, modify system settings or install intrusive system diagnostics without explicit owner approval.
If such an experiment is necessary, report exactly what it requires and why.
Do not perform unauthorized system changes.
6. Regression isolation
Implement or evaluate a sequential process-isolated GL test runner.
Each test file or justified context group should run in a fresh process.
Record every exit status and test result.
Do not omit the failing test.
Isolation is a useful production and diagnostic safeguard, but is not evidence that the underlying native defect has been corrected.
Aim for a clean conventional full-suite run after the root-cause correction.
If the conventional suite still fails, document:

* Reproducibility.
* What has been ruled out.
* Whether production rendering exercises the failing resource interaction.
* Process-isolated suite results.
* Residual production risk.
* Recommended next action.

Do not silently waive the failure.
Reconcile the report's 239-pass reduced collection with the two deselected tests recorded in the raw log.
7. OpenGL context contract
Retain the accepted shadow-window VRAM correction.
The current context accepts legacy GL calls, but its reported profile mask is zero despite no GL error.
Document the observed behaviour without overstating the exact profile classification.
Investigate whether context creation follows the requested attributes.
Preserve frozen output and the repeated-create/destroy memory test.
Do not undertake an unrelated pyglet migration.
8. Boundary-band refinement
Retain the current geometric refinement architecture.
Compare boundary widths:

* k = 2.
* k = 4.
* k = 8, where justified.

Use the difficult photon-sphere, horizon and 14 r_g states.
Evaluate the residual pixels immediately outside the current band.
Measure:

* Boundary-specific P99, P99.9 and maximum error.
* Pixels above one and four ten-bit codes.
* Angular extent of errors.
* Residuals outside the band.
* Native ring appearance.
* GPU cost and VRAM.

The current refinement is dominated by draw overhead rather than flagged-pixel count.
Test whether a modestly wider band provides meaningful improvement without significant extra cost.
Do not widen the band merely to capture unrelated bright stars elsewhere in the panorama.
9. Boundary sample count
Use 32 boundary samples as the preferred development candidate.
Retain 64 as the quality alternative and 256 as a diagnostic reference.
The measured boundary P99 and maximum errors are approximately halved by increasing 32 to 64 samples, but the estimated film cost increases from 87 to 104 hours.
Do not permanently settle this choice before I10 resolves spatial convergence of narrow higher-order images.
Perform only targeted additional comparisons where necessary.
For selected difficult cases, verify that the 256-instant reference's estimated uncertainty is consistent with independent denser or differently positioned samples.
The composite display-domain ring reference is an approximation because glare and tone mapping operate on the complete accumulated image. Document or bound this effect.
Do not claim that the 256-point reference is exact.
10. Material field evaluation
Adopt exact material evaluation per base temporal sample.
Preserve R3 as a control.
Document the distinction between:

* Exact field at every base sample.
* Field reuse during masked refinement subsamples.
* Exact field regeneration during every masked subsample.

The previous comparison found negligible boundary differences from exact refinement-field evaluation.
Verify this in the most demanding material-motion case if needed.
Carry revalidation after the I8 physical material-clock changes.
Do not introduce field interpolation merely to save a small amount of time.
11. First-frame texture state and GPU safety
Preserve the regression reproducing the first-frame display defect.
The correction allocates refinement textures before frame bindings are established.
Retain this approach.
Document the texture-unit 31 collision and the remaining uncertainty about the precise affected consumer.
Audit other mid-frame resource allocation and implicit binding paths where relevant to the GL crash.
Preserve the banded rendering path that avoids Windows GPU watchdog resets.
Do not increase watchdog timeouts to conceal overly expensive GPU submissions.
12. Encoder memory investigation
Native 8K tests show:

* Standard x265, 24 frames: approximately 8.3 GiB committed.
* Standard x265, 180 frames: approximately 14.2 GiB committed.
* Lightweight x265, 180 frames: approximately 10.4 GiB committed.

The production default of 600-frame delivery batches is unvalidated.
Investigate the actual causes of the increasing encoder memory requirement.
Compare selected changes to:

* Worker-pool size.
* Frame threads.
* Lookahead.
* Reference-frame count.
* B-frame structure.
* GOP length.
* Batch size.

Preserve standard CRF 12 as the quality control.
Use existing source masters where practical.
Do not repeat expensive physical rendering unnecessarily.
Seek a configuration that retains most of the standard encoder's quality while providing sufficient memory headroom on this 16 GB system.
13. Encoder resource safeguards
Benchmark representative batch sizes progressively.
Start with validated short batches.
Attempt larger batches only when the measured resource envelope supports them.
Do not launch a 600-frame native 8K encode merely to discover whether it exhausts the system.
Measure:

* Encoder committed memory.
* Peak working set.
* Machine-wide memory pressure.
* Available system-drive space.
* Page-file growth.
* Throughput.
* Temporary disk usage.

Use explicit abort thresholds and existing free-space safeguards.
Keep the lightweight encoder as a fallback.
Select a conservative trial batch default based on evidence.
Avoid simultaneous memory-intensive processes.
14. Keyframe quality pulse
Reproduce the closed-GOP and independent-batch results using the existing native 8K masters.
The previous measurements found approximately:

* 6.8–6.9× temporal residual increase at distant-scene keyframes.
* 2.3× increase in the close-disk scene.

Investigate a focused set of mitigations:
A. Standard CRF 12 closed-GOP control.
B. Adjusted ipratio and pbratio where appropriate.
C. Lower CRF at matched GOP.
D. Longer GOP interval.
E. A higher-quality bitrate-controlled candidate.
Test one variable at a time before combining successful settings.
Do not intentionally worsen keyframe quality merely to reduce the pulse ratio.
Measure absolute image fidelity and temporal residual together.
The goal is improved consistency without sacrificing genuine fine detail.
15. GOP and batch architecture
Keep lossless rendering checkpoint length independent of delivery GOP and delivery-batch length.
Compare continuous encoding and independently encoded batches with aligned closed GOPs.
Use matching encoder settings and input frames.
Validate:

* Reconstruction quality around boundaries.
* Residual into and out of keyframes.
* Seeking behaviour.
* Frame and timestamp continuity.
* Compatible stream parameter sets.
* Successful concatenation.
* Spherical metadata restoration.

The eventual complete film may use different batch sizes depending on available storage and memory.
Do not permanently select the final GOP solely from three-second diagnostics.
16. High-quality encoding references
Retain:

* Standard CRF 12.
* Standard CRF 8 or 10 quality candidate.
* Standard 240 Mbit/s candidate.
* Lightweight CRF 12 fallback.

The close-disk CRF 8 reference was not evaluated in iteration 02.
Complete this comparison if it materially informs the selected production configuration.
Measure small-star retention, disk detail, faint-sky structure, colour saturation, temporal consistency, bitrate and memory.
The final delivery choice remains dependent on I11 playback and actual YouTube testing.
Do not confuse a high-quality local master with the final transcoded YouTube stream.
17. Native 8K production trial
The previous recovery trials used I6-REF at 1024 × 512.
The previous 180-frame encoder source masters also used the frozen I6-REF, not the new refined configuration.
Conduct a targeted end-to-end production trial using I7-DEV at native 7680 × 3840.
Include:

* At least one distant or intermediate passage.
* One strong-field passage containing the narrow ring and bright lensed structures.
* Multiple lossless checkpoints.
* At least one delivery-batch boundary.
* Actual refinement and exact-field evaluation.
* Final assembly and metadata restoration.

Choose manageable passage lengths based on measured render cost.
Do not render the complete five-minute film.
Reuse the resulting masters for all subsequent delivery comparisons.
18. Recovery and integrity
Extend the accepted recovery tests to the new configuration and native production workflow.
Where practical, verify:

* Interrupted master writing.
* Interrupted delivery encoding.
* Corrupt or missing manifests.
* Configuration mismatch.
* Restart without redundant rendering.
* Hash verification.
* Frame-count and timestamp integrity.
* Correct recovery of bounded-retention runs.

Inspect whether delivery verification includes persistent content-integrity information.
Frame count and decodability alone are not comprehensive evidence of correct content.
Ensure a corrupt delivery cannot be mistaken for a valid completed batch.
19. Retention policy correction
The default keep policy is accepted.
Bounded retention deliberately discards lossless intermediates after delivery verification.
Correct the statement that this retains the only recoverable source.
After deletion:

* The verified lossy delivery remains.
* Deterministic physical rerendering remains possible under the necessary environment.
* The original lossless intermediate is no longer directly recoverable.

Document this consequence explicitly.
Preserve the code version, assets, configuration, shader hashes and environment needed for reproduction.
Do not promise cross-driver or cross-machine bitwise determinism without evidence.
Retain lossless masters by default.
Never perform destructive cleanup without the configured policy.
20. Verification cost
Deep verification currently costs approximately 2.3 seconds per native 8K frame, or 11.5 hours for the planned film.
Investigate efficient verification without weakening recovery integrity.
Possible approaches include streaming hashes, verified manifest reuse and avoiding redundant decoding of unchanged files.
Distinguish initial integrity validation from subsequent checks.
Do not replace complete verification with sparse sampling immediately before deleting the only lossless intermediate.
Measure the actual benefit.
21. Performance and storage
Update the estimated film cost after selecting the final I7 development configuration.
Separate:

* Rendering.
* Field updates.
* Boundary refinement.
* Readback.
* Lossless writing.
* Integrity verification.
* Delivery encoding.
* Assembly.

Record actual disk-space requirements and memory pressure.
Preserve configurable output location and retention.
The current estimated complete FFV1 master is 522 GB.
External storage may eventually be useful, but do not require an owner hardware purchase during this iteration.
Final production estimates remain provisional until I8 and I10.
22. Metric consistency
Continue using matched numerical domains, regions and statistics.
The previous 50× or greater comparison concerns delivery residual versus temporal rendering residual on selected matched frames.
It does not establish that compression dominates every physical or spatial rendering error.
Some diagnostic scenes were temporally unrelated.
Distinguish those intra-like stress cases from continuous-motion results.
Do not use general-region P99 to conceal narrow physical structures.
Do not claim headset invisibility without actual headset validation.
23. Physical-time documentation correction
The current trajectory begins at 60 r_g.
The report's 77.2 M proper-time interval corresponds to 30 → 0.75 r_g, not the complete film.
For radial free fall from rest at infinity, the full interval is approximately:
(2 / (3 sqrt(2))) × (60^(3/2) − 0.75^(3/2)) = 218.8 M.
For scenario B this corresponds to approximately 12.5 physical days.
With the existing material-clock division by four, the complete material advance is approximately 54.7 M.
Verify these values against the actual trajectory and correct the documentation.
Distinguish:

* Geometric time.
* Physical observer proper time.
* Material time.
* Film playback time.

Do not change the trajectory in I7.
Carry definitive physical clock and source-time work into I8 and I9.
24. Preserve mandatory I10 spatial requirements
Rename the scope of I10 to Rendering convergence and performance.
Preserve the stellar image requirements:

* Sample-count-independent physical and reconstruction footprint.
* Strong-field individual-star convergence.
* Explicit-source capacity limitations.
* Preserved 30-degree-star failure.
* Robust image-branch enumeration and integration.

Add narrow higher-order disk spatial convergence as a mandatory I10 requirement.
The 2 × 2 versus 4 × 4 comparison changes boundary values by up to 430% at the distant viewpoint.
These are estimator differences, not absolute error against a converged physical reference.
I10 must establish an independently converged spatial target for these narrow images.
Preserve the crossing-5+ numerical excess.
Do not attempt to solve these problems using artificial blur, enlarged stars, brighter glare or temporal oversampling alone.
25. I8 handover
Prepare an explicit list of I7 assumptions that must be revalidated when the journey changes:

* Base temporal sampling schedule.
* Boundary angular movement.
* Boundary width.
* Boundary sample count.
* Material field reuse within refinement.
* Shutter interval.
* Material temporal frequency.
* Observer velocity and acceleration.
* Strong-field exposure.
* Full-sphere temporal continuity.

I8 remains responsible for:

* Mandatory outer-disk extension.
* Cooler outer material and emission.
* Updated reach and occultation.
* Physical observer and material clocks.
* Cinematic time compression.
* Final journey composition.
* Exposure and white-balance reassessment.

Do not permanently optimize the temporal system exclusively for the current compact disk and 300-second trajectory.
26. Final regression
Run the complete CPU suite.
Run the complete GL suite without concurrent memory-intensive workloads.
Prefer a clean conventional full-suite execution.
Also run the complete process-isolated suite if introduced.
Verify:

* All frozen I6 and earlier configurations.
* TEMPORAL-01/01 and TEMPORAL-01/02 controls.
* Geometric refinement.
* Exact fields.
* Texture allocation order.
* Resource lifetime.
* Resume and integrity.
* Corrected chroma siting.
* Spherical assembly.
* Preserved stellar and higher-order failing cases.

Clearly distinguish a clean full-suite pass, isolated passes and unresolved native crashes.
27. Deliverables
Create docs/TEMPORAL-01-03.md and a compact independent-review ZIP containing:

1. Native GL crash investigation and reproducer.
2. Resource and context findings.
3. Actual regression logs.
4. Boundary-width comparison.
5. Selected boundary configuration.
6. Encoder memory investigation.
7. Keyframe-pulse mitigation experiments.
8. Native 8K production-trial results.
9. Matched rendering and encoded comparisons.
10. Recovery and integrity results.
11. Retention and storage safeguards.
12. Updated performance estimates.
13. Preferred I7 development preset and digest.
14. Explicit unresolved production risks.
15. I8 handover and mandatory I10 convergence requirements.

Include selected native crop motion comparisons around keyframes where practical.
Update PROJECT_CONTEXT.md, CURRENT_STATE.md, DECISION_LOG.md, PHYSICS.md, BENCHMARKS.md and relevant repository records.
28. Acceptance philosophy
Quality takes precedence over iteration count.
However, do not repeat experiments whose conclusions are already established.
Do not seek final temporal convergence for a trajectory known to change during I8.
Do not overlook native resource-safety defects merely because individual tests pass.
Do not sacrifice image quality to suppress a numerical flicker metric.
Do not confuse lossy delivery retention with lossless recovery.
I7 can close when the temporal architecture, production workflow and resource requirements are sufficiently validated, with later-phase responsibilities explicitly preserved.
If a significant native crash or production defect remains, keep it open and recommend targeted work.
Stop for independent review before closing I7 or proceeding to I8.
```

## 2026-12-15 · JOURNEY-01 / 01 — Extended physical accretion disk, astronomical scale and journey foundations

- **Received:** 2026-12-15, pasted into the Claude Code session; work on branch `journey-01-iteration-01` from `114118c`.
- **Status:** delivered on 2026-12-15; accepted by the independent review on 2026-12-15 (recorded in the JOURNEY-01 / 02 brief below, section 1). See [JOURNEY-01-01.md](docs/JOURNEY-01-01.md).

```text
JOURNEY-01 / Iteration 01 — Extended physical accretion disk, astronomical scale and journey foundations
1. Independent review decision
TEMPORAL-01/03 is accepted.
I7 — Temporal consistency — is complete within its current engineering scope.
The independent reviewer accessed the 151-entry review archive, verified ZIP integrity and byte-identical correspondence between the bundled and separately uploaded report, inspected actual ring and encoder comparison images, examined crash diagnostics, regression logs, production manifests and numerical measurements.
The original and regenerated frame logs for both rerendered 60-frame segments were independently compared: all 120 recorded SHA-256 frame hashes match.
Accepted:

* Demonstrated native GL crash mechanism and explicit window-lifetime correction.
* Three clean conventional full GL runs, each 255 passed.
* Process-isolated regression safeguard.
* Existing geometric refinement architecture.
* Boundary width k = 2.
* 32 boundary samples for development.
* 64 boundary samples as a quality alternative.
* Exact material evaluation per base sample.
* Native 8K production architecture.
* Recoverable FFV1 intermediate workflow.
* Delivery integrity and retention safeguards.
* Encoder memory configuration frame-threads=1:pools=8.
* CRF 10 as the preferred subsequent delivery candidate.
* I7-DEV as the current development reference.

I7-DEV full-size digest: b07f80e5d2531d55.
Preserve every earlier configuration and the interactive default.
Actual headset playback, keyframe-pulse visibility and YouTube delivery remain I11 requirements.
2. Begin I8 — Cosmic scale and observer journey
The project has so far developed and refined a comparatively compact inner accretion disk.
We must now reconsider the actual astronomical environment and the experience of travelling through it.
I8 responsibilities:

* Physically motivated outer-disk extension.
* Cooler outer material and emission.
* Radial luminosity normalization.
* Updated geodesic reach and occultation.
* Material structure over substantially larger spatial scales.
* Physical observer and material clocks.
* Cinematic time compression.
* Journey composition.
* Initial observer distance and orientation.
* Exposure and white-balance reassessment.
* Temporal revalidation after changes.

The first iteration should primarily establish the extended physical disk and its optical implications.
Do not finalize the cinematic journey before investigating the environment.
3. Project philosophy
Quality takes precedence over iteration count.
Every iteration must produce meaningful physical, numerical, architectural, visual or diagnostic progress.
Do not choose a smaller disk merely because it is easier to render.
Equally, do not choose an enormous disk merely because it creates a more spectacular image.
The physical scenario and the intended immersive experience must justify the selected configuration.
Preserve the ability to distinguish scientific modelling from artistic presentation.
4. Freeze the I7 reference
Freeze:

* I7-DEV and its full configuration.
* I6-REF.
* Earlier physical and cinematic presets.
* Current 6–18 r_g disk.
* Current 300-second trajectory.
* Current physical and cinematic clocks.
* Current exact-field temporal integration.
* Current boundary refinement.
* Current radiance and delivery transforms.
* Current production workflow.
* Every preserved stellar and higher-order image failing case.

Record matched scene-linear, display-linear and final visual controls.
Do not change historical preset digests.
Keep the interactive default unchanged.
5. Audit the existing physical scenario
Inspect actual source code and the accepted I5 physical-model documentation.
Establish the complete current scenario B:

* Black hole mass.
* Schwarzschild spacetime.
* Accretion rate or Eddington ratio.
* Radiative efficiency.
* Inner boundary.
* Outer boundary.
* Page–Thorne radial flux profile.
* Effective temperature.
* Colour correction.
* Limb behaviour.
* Optical-depth and opacity assumptions.
* Material flux bounds.
* Stellar environment.
* Physical versus presentation luminosity scales.

The current report describes a 10^9 solar-mass black hole at approximately 3% Eddington, with a disk extending from 6 to 18 r_g and maximum effective temperature near 29,225 K.
Verify these parameters and their exact implementation.
Distinguish physical assumptions from inherited legacy parameters that may no longer affect the selected rendering path.
Do not assume every field in RenderConfig remains active.
6. Physical outer-disk investigation
The current 6–18 r_g annulus is estimated in the accepted physics documentation to contain approximately 28.5% of the full idealized thin disk's luminosity.
Verify this result independently against the implemented relativistic radial flux law.
Investigate plausible outer radii.
Illustrative diagnostic values:

* 18 r_g — frozen control.
* 30 r_g.
* 60 r_g.
* 100 r_g.
* 200 r_g.
* Larger radii if physically motivated.

These are experimental checkpoints, not predetermined production candidates.
Research appropriate primary or authoritative references for thin accretion disks around supermassive black holes.
Consider:

* Thin-disk validity.
* Optical thickness.
* Radial temperature distribution.
* Gas versus radiation pressure.
* Vertical structure.
* Thermal timescales.
* Self-gravity at sufficiently large radii.
* Physical outer truncation.
* Relevant uncertainties.

Do not assume that the Page–Thorne model remains physically applicable to arbitrarily large radii without qualification.
Distinguish the physically plausible disk extent from the extent that contributes materially to visible-light images.
7. Radial flux and luminosity normalization
Extend the physical radial flux calculation without renormalizing the accepted inner disk merely to preserve its previous total integrated brightness.
For each candidate radius, measure:

* Bolometric luminosity.
* Luminosity in the rendered spectral range.
* Fraction of the idealized full-disk luminosity.
* Emission-weighted radius.
* Annular contribution to the observed image.
* Effective temperature profile.
* Relative contributions from inner and outer material.

Distinguish local emitted flux, emitted luminosity and observer-dependent received radiance.
Account for the appropriate radial integration convention.
Document whether quantities refer to one disk face or both.
Do not confuse coordinate annular area with relativistic proper area.
Preserve the physical scenario B normalization.
Treat exposure and artistic disk-to-sky presentation gains as separate later decisions.
8. Outer-disk thermal emission
Use the accepted spectral rendering architecture.
Investigate how the outer temperature profile changes the emitted spectrum.
Ensure the spectral basis remains valid for cooler material.
Measure:

* Temperature range.
* Thermal chromaticity.
* Spectral approximation error.
* Visible-band intensity.
* Observed frequency shifts.
* Gamut behaviour.
* Interaction with existing colour correction.

If the extended disk reaches temperatures outside the validated spectral-basis domain, explicitly extend or redesign that domain.
Do not silently clamp cooler temperatures into the old inner-disk range.
Do not assign artificial orange or red colours according to radius.
The observed colour gradient should originate in the physical thermal model and relativistic transport.
9. Geodesic reach and crossing audit
The existing exact disk integration and higher-order image architecture were developed for the 6–18 r_g annulus.
Audit every assumption tied to the current outer radius.
Inspect:

* Ray reach.
* Captured-versus-escaping classification.
* Disk-plane crossing enumeration.
* Intersection intervals.
* Geometric breakpoints.
* Strong-deflection coordinates.
* Orbit tables and lookup ranges.
* Earlier-crossing occultation.
* Direct versus higher-order image classification.
* Near-critical ray treatment.
* Interior observer rays.
* Partial footprint integration.

The current documentation describes certain higher-order images and captured-ray crossings as consequences of the compact annulus.
Those conclusions must be re-derived for the extended disk.
Do not assume they remain valid when the outer boundary changes.
10. Independent optical references
Extend the accepted float64 Schwarzschild orbit references to the candidate radii.
Construct controlled cases where the existing compact-disk assumptions may fail.
Include:

* Observer outside the disk's outer radius.
* Observer at a comparable radius to the disk's outer edge.
* Observer radially inside the disk extent.
* Nearly edge-on views.
* Face-on views.
* Strong-field views.
* Photon sphere.
* Horizon.
* Interior observer.

Distinguish the observer's radial position from whether the observer actually intersects the physical disk plane.
Validate crossing order and opaque occultation against independent ray references.
Do not treat physically obscured higher-order images as a rendering defect.
Conversely, do not remove visible images to simplify the implementation.
Preserve the existing crossing-5+ failing case for I10.
If the extended disk reveals additional defects, record them explicitly.
11. Outer material architecture
The accepted bounded D5 material was developed over a compact radial domain.
Simply stretching its texture across a larger disk could destroy the inner structure that we spent ten iterations refining.
Investigate:

* Existing material coordinates.
* World-space feature sizes.
* Radial texture resolution.
* Local turbulence scale assumptions.
* Differential rotation.
* Outer material continuity.
* Inner and outer thermal response.
* Radial boundary transitions.
* Multiscale filtering.
* Procedural field generation cost.

Retain the accepted inner material as a frozen control.
Consider candidate architectures such as:

* Multiple radial material domains.
* Logarithmic radial coordinates.
* Multiresolution procedural fields.
* Independently generated outer material with continuous overlap.
* Other justified world-space approaches.

Do not select an architecture solely because it resembles one large existing texture.
Avoid visible seams, repeated texture patterns and abrupt changes in filament scale.
12. Preserve the accepted inner material
The inner disk must not become less accurate or lose its established visual structure merely because the outer disk is larger.
Compare the 6–18 r_g portion of every candidate with the frozen reference.
Measure:

* Local feature scales.
* Flux normalization.
* Material statistics.
* Spectral response.
* Angular and radial coherence.
* Native crop detail.
* Temporal motion.
* Sampling and filtering behaviour.

Where the inner physical material is unchanged, its emitted radiance should remain unchanged.
Observed images may legitimately change because new outer material alters occultation or introduces additional radiative contributions.
Distinguish these effects.
13. Material physics over the extended radius
Review the assumptions used by bounded D5.
The existing local flux limit was motivated by a particular range of disk radii and physical thickness estimates.
Re-evaluate that justification for cooler outer material.
Investigate:

* Radial disk thickness.
* Characteristic turbulence scale.
* Thermal response.
* Flux contrast.
* Relevant dynamical times.
* Material feature lifetime.
* Dependence on local orbital frequency.

Do not automatically extrapolate the inner disk's flux bounds or material lifetime to every outer radius.
The procedural material remains phenomenological; do not present it as a GRMHD simulation.
At this stage, prioritize a defensible architecture and significant physical differences over unnecessary material-model complexity.
14. Outer-edge treatment
Retain disk_edge_exact.
Investigate the physical and numerical treatment of the selected outer boundary.
Distinguish:

* A physical disk truncation.
* A smooth change in emissivity.
* A computational rendering cutoff.
* An artistic taper.

Do not apply an arbitrary sharp edge if it produces a visibly implausible termination.
Do not introduce a broad fade that silently removes substantial physical luminosity.
Revalidate:

* Floating-point leakage.
* Footprint integration.
* Outer-edge occultation.
* Absolute photometric diagnostics.
* Higher-order images of the outer edge.

Document remaining approximation errors.
15. Observer trajectory terminology
Correct the inconsistency between:

* Radial free fall from rest at infinity.
* Radial free fall from rest at 60 r_g.

The current equation dr/dτ = −sqrt(2/r) corresponds to the marginally bound radial Schwarzschild trajectory.
The visualization begins at 60 r_g, but the observer already has inward velocity under this model.
Verify the actual implementation, initial four-velocity, conserved energy and local tetrad.
Use physically precise terminology.
If considering alternative trajectories, distinguish them explicitly from the existing control.
Do not silently alter the accepted observer geodesic.
16. Physical scales and clocks
For scenario B, establish a definitive physical scale table:

* Gravitational radius in kilometres and astronomical units.
* Event horizon radius and diameter.
* ISCO radius.
* Candidate outer disk radii.
* Gravitational time unit.
* Observer proper time.
* Orbital periods at representative disk radii.
* Current material-clock advance.
* Film playback time.

Distinguish:
A. Coordinate time used to describe orbital material.
B. Observer proper time.
C. Local material proper time where relevant.
D. Procedural material simulation time.
E. Cinematic playback time.
The current film spans approximately 218.78 M of observer proper time, or 12.47 physical days, from 60 to 0.75 r_g.
Its existing material clock advances approximately 54.70 M.
Verify these values against the actual trajectory.
17. Material pattern speed audit
Inspect the legacy normalization of the procedural material's differential rotation.
Distinguish its radial dependence from its absolute physical angular speed.
Compare the implemented pattern speed with the appropriate Schwarzschild circular-orbit frequency.
Identify the relationship between:

* Physical angular velocity.
* Coordinate time.
* Observer proper time.
* Material simulation time.
* Cinematic time compression.

Do not assign material evolution directly to observer proper time without documenting the physical approximation.
Investigate whether the current material clock substantially underestimates or overestimates physical orbital evolution.
Provide illustrative motion comparisons using physically motivated candidate clocks.
Do not permanently select the new material clock in this iteration unless its justification is clear.
18. Retarded emission-time implications
The current renderer evaluates the entire disk at one global material time.
Extending the disk increases the potential difference between the emission times of photons arriving at the same observer event.
Investigate the scale of the resulting approximation.
Estimate relevant light-travel and strong-field delays for representative direct and higher-order paths.
Compare them with:

* Orbital timescales.
* Material feature lifetime.
* Thermal evolution timescales.

Use a consistent spacetime time coordinate.
Do not infer physical source-time relationships simply by subtracting arbitrary observer proper times.
The existing I9 requirement remains: determine whether retarded emission-time modelling is necessary for the final scientific interpretation.
If the extended disk makes this architectural issue substantially more important, identify the consequences early.
Do not implement a complete retarded-time renderer without independent review.
19. Native visual exploration
Generate meaningful matched comparisons of the compact and extended disk candidates.
Include:

* Distant approach.
* Current initial radius.
* Intermediate approach.
* 30 r_g.
* 14 r_g.
* Close material.
* Face-on.
* Nearly edge-on.
* Photon sphere.
* Horizon.
* Interior.
* Rear-facing universe.

Provide:

* Full equirectangular panoramas.
* Conventional perspective views.
* Headset-like 95–110 degree perspective views.
* Native material crops.
* Direct and higher-order image isolation.
* Thermal colour and luminosity comparisons.
* Occultation diagnostic views.

Use fixed presentation controls initially.
Do not independently normalize every radius candidate in a way that hides real brightness differences.
20. Presentation reassessment
After establishing the extended physical radiance, evaluate the accepted R1 cinematic presentation.
Investigate whether cooler outer material naturally improves:

* Warm-to-cool colour separation.
* Perceived scale.
* Plasma luminosity.
* Foreground-to-background hierarchy.
* Shadow readability.
* Overall immersion.

Retain the existing 40% partial Bradford adaptation, R1 curve, compact glare and fixed exposure as the initial control.
Only perform a targeted exposure and white-balance comparison after the physical candidates are understood.
Do not reopen the complete I6 tone-mapping architecture.
Do not use artificial warm grading to compensate for an incorrectly implemented outer temperature profile.
21. Initial journey exploration
The existing five-minute journey begins at 60 r_g.
An extended disk may significantly change the context of this starting position.
Investigate candidate initial distances relative to the physical disk extent.
Consider:

* Beginning outside the visible disk.
* Beginning at a distance that establishes the full astronomical object.
* The apparent angular size of the black hole.
* The apparent angular size of the disk.
* The amount of visible surrounding universe.
* The viewer's ability to understand the object before approaching it.

Do not assume that the final initial distance must be 60 r_g.
Do not permanently change the physical trajectory yet.
Produce matched establishing views and a preliminary recommendation.
22. Preliminary cinematic structure
The reviewer proposes four broad acts:

1. Encounter and scale establishment.
2. Approach and extended-disk immersion.
3. Strong-field optical experience.
4. Horizon crossing and interior.

Treat this as a preliminary composition framework, not an approved storyboard.
The physical journey need not allocate equal time to each act.
Identify which astronomical effects deserve sustained viewing time.
Do not impose rapid camera rotations or artificial flashes for dramatic effect.
Preserve the distinction between an observer moving through spacetime and a viewer freely rotating their head inside the 360-degree video.
Detailed pacing and trajectory selection belong to a subsequent I8 iteration.
23. Temporal revalidation requirements
I7-DEV was validated for the compact disk and existing trajectory.
Do not assume the same integration parameters remain adequate after major changes.
Preserve and later revalidate:

* 4/8/16 base temporal samples.
* Geometric boundary sweep.
* Boundary width k = 2.
* 32/64 boundary samples.
* Refinement-stratum material reuse.
* 180-degree shutter.
* Material temporal frequency.
* Observer velocity and acceleration.
* Strong-field sampling.
* Full-sphere temporal continuity.

For this iteration, perform sufficient targeted tests to detect significant new problems.
Do not repeat the complete I7 investigation before selecting the extended physical scene.
24. Rendering performance and memory
The owner's development hardware remains:

* RTX 3050 Laptop GPU, 4 GB VRAM.
* Intel Core i5-13500H.
* 16 GB system RAM.
* Windows 11.

Measure the additional cost introduced by each extended-disk architecture.
Include:

* Field generation.
* Texture memory.
* Geodesic and crossing evaluation.
* Direct and higher-order integration.
* Peak VRAM.
* Native 8K frame time.
* Temporal field updates.
* Refinement costs.

Use banded rendering where required to avoid GPU watchdog resets.
Do not alter Windows watchdog settings.
Avoid requiring more hardware before identifying architectural alternatives.
Performance is important, but do not reject a physically and visually superior candidate prematurely.
I10 remains the full rendering convergence and performance phase.
25. Preserve I10 convergence requirements
The following remain mandatory:

* Sample-count-independent stellar image definition.
* Strong-field stellar spatial and temporal convergence.
* Explicit-source capacity limitations.
* Robust stellar image-branch enumeration.
* Preserved 30-degree-star failing case.
* Narrow higher-order disk spatial convergence.
* Crossing-5+ numerical correction.
* Efficient localized integration.
* GPU scheduling.
* Final temporal revalidation.

The previous 2 × 2 versus 4 × 4 spatial comparison changes narrow boundary values by up to 430%.
Do not interpret temporal convergence against the current spatial estimator as full physical convergence.
The extended disk must not conceal these defects.
26. Production integrity follow-ups
Preserve the accepted production architecture.
The native trial provenance records indicate a dirty Git working tree.
Before final production, establish reproducible source retention, not merely source hashes.
Record or preserve:

* Committed source revision or complete source snapshot.
* Required shaders.
* Required assets.
* Configuration.
* Dependency versions.
* Relevant environment details.

Do not promise cross-machine or cross-driver bitwise determinism.
Delivery content-check optimization remains an I10 follow-up.
Any future render-time reference statistics must retain sufficient spatial and temporal sensitivity; simple aggregate statistics are not a substitute for meaningful content verification.
Do not undertake the complete production optimization during I8.
27. Regression
Run complete CPU and conventional GL suites.
Preserve the process-isolated GL runner.
Verify:

* All frozen presets.
* I7-DEV output.
* Existing temporal references.
* Explicit window closure.
* Resource-lifetime discipline.
* No mixed live pyglet and standalone contexts.
* Geodesic references.
* Current compact disk.
* Spectral references.
* Spherical consistency.
* Existing production recovery.
* Preserved stellar and higher-order failing cases.

Add appropriate new tests for extended disk reach, occultation, radial flux and material coordinates.
Do not modify earlier frozen configurations to make the new experiments pass.
28. Deliverables
Create docs/JOURNEY-01-01.md and a compact independent-review ZIP containing:

1. Existing physical scenario audit.
2. Literature and physical-model references.
3. Outer-disk radius investigation.
4. Radial luminosity and temperature profiles.
5. Spectral-domain validation.
6. Re-derived geodesic reach and occultation.
7. Independent optical comparisons.
8. Outer material architecture experiments.
9. Inner-material preservation tests.
10. Outer-edge diagnostics.
11. Physical scale table.
12. Observer trajectory and clock audit.
13. Material pattern-speed findings.
14. Retarded emission-time significance assessment.
15. Matched native visual comparisons.
16. Selected motion comparisons.
17. Preliminary presentation findings.
18. Initial-distance and composition exploration.
19. Native RTX 3050 performance and memory.
20. Raw regression logs.
21. Preferred physical disk candidate or justified next experiments.
22. Remaining limitations and recommended next iteration.

Update PROJECT_CONTEXT.md, CURRENT_STATE.md, DECISION_LOG.md, PHYSICS.md, BENCHMARKS.md and applicable repository records.
Preserve the distinction between accepted decisions and proposed candidates.
29. Acceptance philosophy
I8 is an opportunity to substantially improve the astronomical environment and the immersive experience.
Do not treat the current compact disk, five-minute duration or initial observer distance as immutable.
Do not confuse increased geometric size with scientific accuracy.
Do not compromise the established inner material to extend the outer disk.
Do not use artistic colour as a substitute for physical spectra.
Do not allow a cinematic decision to silently change the underlying physical interpretation.
Explore alternatives, measure their consequences and preserve reproducible controls.
Stop for independent review before selecting the definitive extended disk, beginning JOURNEY-01/02 or closing I8.
```

## 2026-12-15 · JOURNEY-01 / 02 — Extended material refinement, spectral completeness and journey composition

- **Received:** 2026-12-15, pasted into the Claude Code session; work on branch `journey-01-iteration-02` from `381c03d`.
- **Status:** delivered on 2026-12-15; accepted by the independent review on 2026-12-15 (recorded in the JOURNEY-01 / 03 brief below, section 1). See [JOURNEY-01-02.md](docs/JOURNEY-01-02.md).

```text
JOURNEY-01 / Iteration 02 — Extended material refinement, spectral completeness and journey composition
1. Independent review decision
JOURNEY-01/01 is accepted. I8 remains open.
The independent reviewer accessed the 322-entry archive, verified ZIP integrity and byte-identical correspondence with the separately uploaded report, inspected the actual panorama and perspective montages, inclination comparisons, native material crops, radial photometry, spectral diagnostics, inner-material hashes, reach records and regression logs.
All four supplied 90-frame side-by-side motion comparisons decoded successfully.
Accepted:

* Scenario B physical framework.
* Extended Page–Thorne radial flux.
* Preservation of the existing physical luminosity normalization.
* Nested radial material architecture.
* Byte-identical inner material preservation.
* Direct-image preservation at 6–15 r_g.
* Extended geodesic reach within tested limits.
* Opaque disk occultation within tested geometry.
* Existing exact-edge treatment.
* Corrected marginally bound observer terminology.
* Physical scale and clock audit.
* All frozen I7 and earlier references.

No final extended disk or journey has been selected.
Retain I7-DEV, digest b07f80e5d2531d55, as the accepted compact-disk development reference.
Use the 200 r_g disk as the working extended candidate, not the final physical selection.
2. Primary objectives
A. Diagnose and eliminate the first outer domain's beaded filament artifact.
B. Improve outer material detail and physically motivated feature scales.
C. Extend the thermal spectral basis for cooler observed emission.
D. Compare 200 r_g against a spectrally valid larger disk.
E. Resolve the conflict between artistic sky gain and extended disk emission.
F. Explore initial observer distance, journey duration and physical clocks.
G. Establish the significance and feasibility of retarded-time material evaluation.
Do not repeat the complete JOURNEY-01/01 investigation.
Do not reopen accepted inner-disk morphology without evidence of a specific defect.
3. Freeze JOURNEY-01/01
Preserve:

* Every historical preset.
* I7-DEV and its compact disk.
* Twelve matched I7 freeze renders.
* Original 18 r_g material.
* Extended 60, 200 and 400 r_g candidates.
* Current nested domain implementation.
* Native join and beading crops.
* Current spectral basis.
* Current radial photometry.
* Current and Keplerian-clock motion comparisons.
* Reach and occultation diagnostics.
* Existing sky gain and I6 presentation.

Record complete parameter sets, source hashes, material times and configuration digests.
Keep the interactive default unchanged.
4. Physical disk extent
The 200 r_g candidate contains approximately:

* 89.2% of the idealized full-disk luminosity at infinity.
* 92.1% of the locally emitted photopic luminous flux of the adopted reference disk.

The 400 r_g candidate contains approximately:

* 94.3% of luminosity at infinity.
* 99.4% of the locally emitted photopic luminous flux.

The one-zone model estimates Q = 1 at approximately 563 r_g.
Treat this self-gravity radius as model-dependent, not an exact physical truncation.
Do not allow limitations of the current spectral basis or texture layout to determine the physical disk extent prematurely.
Investigate:

* 200 r_g working candidate.
* Spectrally corrected 400 r_g candidate.
* A physically motivated outer transition approaching the estimated self-gravity region, if justified.

Distinguish physical truncation, computational emissivity cutoff and opaque disk coverage.
A region that contributes little visible light may still occult the background. Do not automatically remove physical opacity merely because local emission is faint.
If the larger candidates offer negligible experiential or scientific improvement, a smaller computationally adequate model may be selected with explicit justification.
Do not implement an unnecessarily large full-resolution fourth domain merely to reach a numerical radius.
5. Photometry correction
The supplied disk/disk.json records visible_380_780_W = 0 for every radial candidate.
Investigate and correct this diagnostic.
Report separately:

* Bolometric emitted power.
* Conserved luminosity at infinity.
* Local visible-band radiant power, 380–780 nm.
* CIE photopic luminous flux in lumens.
* Observer-dependent received radiance.

Do not describe photopic luminous flux as visible-band radiant power.
Retain the established radial normalization and comoving-area conventions.
Verify whether the reported fractions depend materially on the 4,000 r_g reference cutoff.
Check the finite 1.8 r_g taper's luminosity effect independently of the untapered physical disk integral.
6. Cooler spectral basis — mandatory
The current filtered mixture reconstruction has reported luminance errors of:

* ≤0.44% above 3,500 K.
* Approximately 3.8% at 2,500–3,500 K.
* Approximately 51% at 1,200–2,500 K.
* Approximately 99% below 1,200 K.

Even a 200 r_g disk can generate observed temperatures below its nominal 4,900 K edge temperature because of redshift and local material variation.
Audit actual observed temperature distributions for the candidate disks.
Include:

* Direct disk images.
* Higher-order images.
* Approaching and receding material.
* Distant observer.
* 60, 30 and 14 r_g.
* Photon sphere.
* Horizon.
* Interior.

Measure the fraction of pixels and integrated radiance outside the current spectral domain.
Investigate cooler response nodes and an extended colour-slope table.
Use a suitable independent Planck-spectrum reference.
Do not silently clamp temperatures into the old domain.
Validate:

* Single-temperature samples.
* Thermal mixtures.
* Filtered material.
* Large frequency shifts.
* Luminance.
* Chromaticity.
* Gamut treatment.
* Near-black numerical behaviour.

Where visible emission becomes negligible, establish a justified absolute-radiance error bound rather than allowing near-zero relative errors to dominate.
Preserve historical spectral configurations.
7. Diagnose the beading artifact
The actual native crop views/crops/zoom-join.png contains regularly spaced bright beads along outer-domain filaments.
The original inner material does not exhibit the same defect.
Investigate the material through the complete pipeline:

1. Filament geometry and records.
2. Record spacing and interpolation.
3. Spatial indexing.
4. Procedural amplitude.
5. Rasterization to material texture.
6. Thermal response.
7. Texture filtering.
8. Domain blending.
9. Observed ray footprint.
10. Final presentation.

Use controlled isolated filaments and actual generated fields.
Compare the same world-space region with:

* Existing record spacing.
* Denser records.
* Alternative interpolation if justified.
* Different texture resolutions.
* Different reconstruction filters.
* Domain blending disabled and enabled.

Identify the cause rather than attempting to hide the defect through blur, bloom or exposure.
Preserve the diagnostic before and after correction.
8. Material resolution and join quality
The approximate world-space texel sizes are:

* Inner field: 0.009 r_g.
* D1: 0.055 r_g.
* D2: 0.16 r_g.
* D3: 0.49 r_g.

D1 is about six times coarser than the inner field in absolute world-space resolution.
Determine whether the existing outer fields adequately resolve their intended feature widths.
Use identical physical patches at different texture resolutions.
Compare:

* Native detail.
* Spatial spectra.
* Filament transverse profiles.
* Longitudinal brightness continuity.
* Reconstruction error.
* Texture aliasing.
* Radiance filtering.
* Join statistics.

Do not automatically require identical absolute texel spacing across the entire disk.
The relevant requirement is adequate sampling of the intended physical structures and continuous perceived detail through joins.
Investigate selective higher-resolution material near the inner/outer transition, revised domain spacing, compact representations or other justified architectures.
Preserve the accepted inner field.
9. Outer material feature scale
Compare three controlled candidates:
A. Existing self-similar r/10 scale.
B. Scale proportional to the estimated physical disk thickness H.
C. A gradual hybrid between these laws.
Calibrate them to the accepted inner material at the transition.
The current r/10 scale grows from about 10 H in the inner disk to 33–43 H at 200–400 r_g.
An H-based hypothesis may produce outer material 2–4 times finer than the current continuation.
However, do not assert that all accretion-disk structures must scale with H.
Large-scale coherent structures may coexist with smaller turbulent features.
Investigate:

* Filament width.
* Coherent structure length.
* Characteristic radial and azimuthal scales.
* Native detail.
* Edge-on foreground appearance.
* Spatial spectra.
* Temporal evolution.
* Filtering requirements.
* GPU memory.

Preserve the accepted phenomenological nature of the model.
Do not present procedural morphology as a GRMHD simulation.
10. Radial material flux bound
The current D5 bound X = 10 was motivated by the inner disk.
The one-zone thickness calculation allows larger flux multiples at greater radii.
Investigate whether a radius-dependent X(r) provides physically and visually meaningful improvement.
Compare it independently of the feature-scale experiment.
Include:

* Mean annular emitted flux.
* Local thermal contrast.
* Flux distribution.
* Effective temperature distribution.
* Bright-feature prevalence.
* Thermal reconstruction error.
* Temporal coherence.

A larger allowed flux contrast is not automatically a better material model.
Do not adopt the largest value permitted by a thickness argument.
Preserve the physical ring-mean normalization.
11. Domain transition validation
The current domains blend independently generated radiance across overlapping radial intervals.
Validate that the blend preserves:

* Mean emitted flux.
* Thermal chromaticity.
* Appropriate local contrast.
* Spatial frequency distribution.
* Temporal continuity.

Blending statistically independent fields can reduce local variance even if the mean remains correct.
Investigate whether this produces an observable low-contrast annular transition.
Do not artificially increase overlap contrast without measuring the underlying statistics.
Retain bit-identical inner-material preservation and direct-image preservation where applicable.
12. Extended optical validation
Retain the accepted ray integration.
The previous GPU comparison used a 96 × 32 directional grid and the broader CPU survey used 240 × 96.
Distinguish P99 crossing-radius errors from worst-case bounds.
Validate selected difficult extended-disk cases:

* Near-grazing ray.
* Observer near the outer radius.
* Higher-order outer-disk image.
* Strong redshift.
* Inner and outer occultation.
* Outer-edge footprint.

Clarify whether the reported sky coverage and whole-sphere luminance measurements are weighted by actual solid angle or are uniform equirectangular pixel averages.
Report both where useful.
Do not describe a panorama's unweighted pixel fraction as a fraction of celestial solid angle.
Do not generalize absence of inner-image occultation beyond the tested thin-disk geometry and observer path.
Preserve crossing-5+ and narrow-image convergence as I10 requirements.
13. Presentation conflict — sky gain
The existing artistic sky gain causes cooler outer material to appear darker than the background it occults.
Near the hole, the extended disk reduces mean scene luminance by approximately 5–13% relative to the compact control.
From 300 r_g the existing 400 r_g candidate can appear as a dark ellipse against the artificially amplified Milky Way.
Investigate meaningful fixed sky-gain candidates.
Include:

* Existing artistic gain.
* Reduced gain.
* A substantially more physically ordered disk-to-sky presentation.
* Physical radiance reference where useful.

Separate physical radiance from presentation gain.
Apply source gains consistently across direct and higher-order images and occultation.
Do not vary intrinsic sky brightness arbitrarily with observer radius or disk extent.
Do not add artificial haze or stars to concealed regions.
Measure:

* Disk-to-sky luminance hierarchy.
* Occluded-background comparisons.
* Faint-star visibility.
* Rear-hemisphere appearance.
* Whole-sphere visual balance.

Actual headset visibility remains I11.
14. Exposure, white balance and colour
Retain the I6 R1 tone architecture.
The extended disk is approximately five times brighter on average near the previous starting distance.
Evaluate targeted alternatives:

* Fixed I6 exposure.
* A revised fixed exposure.
* Smooth act-dependent global exposure.
* Existing 40% partial Bradford adaptation.
* Reduced white-balance strength.
* Reduced highlight desaturation.

Change one parameter family at a time before combining successful choices.
Do not reopen the complete I6 tone-mapping search.
Do not artificially warm the outer disk.
Reveal the physically present thermal variation through a defensible display transformation.
If using an exposure transition, validate its continuity and absence of objectionable brightness pumping.
Distinguish automatic exposure, authored cinematic exposure and physical scene evolution.
15. Physical material clock
The existing generator's radial pattern law is Keplerian, but its normalization under the current observer-time mapping is 5.14 times the Keplerian coordinate-time rate.
Retain the legacy clock as a frozen artistic control.
Establish a physically normalized material reference.
Compare:

* Legacy clock.
* Keplerian coordinate-time normalization with a documented global-time approximation.
* A justified artistic acceleration, if required for perceptibility.

Do not confuse local gas proper time, Schwarzschild coordinate time, Painlevé–Gullstrand time, observer proper time and film time.
The previous comparison uses Keplerian evolution per observer proper time as a provisional approximation. Do not label it fully retarded physical evolution.
Reassess material feature lifetime as well as angular velocity.
16. Retarded emission-time feasibility
The existing compact-disk emission-time spread reaches approximately 32–36 M, around 35% of an orbit at 6 r_g.
This is potentially significant.
Investigate a horizon-regular source-time definition compatible with the existing Schwarzschild ray references and raindrop observer.
Consider Painlevé–Gullstrand time or another justified regular coordinate.
Construct a small independent reference for:

* Direct-image emission time.
* First higher-order emission time.
* Multiple images of a common source.
* Observer near the horizon.
* Observer inside the horizon.

Verify signs, path ordering and time-coordinate transformations.
Avoid using divergent Schwarzschild coordinate-time differences directly through horizon crossing.
Evaluate a controlled rotating material feature with global-time versus retarded-time appearance.
Determine whether the phase displacement is visually and scientifically significant.
Investigate practical implementation requirements:

* Ray delay calculation.
* Material history.
* Analytic procedural evaluation.
* Multiple emission times per image footprint.
* GPU memory.
* Temporal integration.

Do not implement a complete production retarded-time renderer in this iteration unless a small, demonstrably correct solution emerges.
I9 remains responsible for the scientific decision and necessary production corrections.
17. Initial observer distance
Compare initial distances such as:

* 60 r_g — frozen control.
* 200 r_g.
* 300 r_g.
* 400 r_g.
* 600 r_g.
* 1,000 r_g where useful.

Use the selected extended disk candidates.
Evaluate:

* Apparent disk size.
* Apparent shadow size.
* Full-system readability.
* Surrounding universe.
* Forward and rear views.
* Headset-like field of view.
* Initial sense of scale.

For the 200 r_g candidate, 300–400 r_g is the reviewer's preliminary preference.
For larger disks, reconsider the appropriate establishing distance.
Do not permanently select a starting distance solely from a flat-space angular-size approximation.
18. Longer physical journey and cinematic pacing
For the marginally bound radial geodesic ending at 0.75 r_g:

* Start at 60 r_g: approximately 12.47 physical days.
* Start at 300 r_g: approximately 139.6 days.
* Start at 600 r_g: approximately 394.9 days.

The outer material cannot be assumed effectively stationary solely from the previous twelve-day journey.
Recompute material evolution for each relevant candidate.
Explore a preliminary smooth cinematic mapping between physical observer time and playback time.
Investigate:

* Initial establishing interval.
* Distant approach.
* Emergence of the extended disk as a landscape.
* Close material.
* Strong-field optical phenomena.
* Horizon crossing.
* Interior.

The proposed four-act structure remains provisional.
Avoid abrupt clock-rate changes and horizon-specific artificial flashes.
Preserve the correct local observer tetrad and relativistic transport even when the cinematic clock is accelerated.
19. Film duration
Five minutes is not immutable.
Compare preliminary pacing frameworks for approximately:

* Five minutes.
* Seven to eight minutes.
* Ten minutes, if justified.

These are planning candidates, not production render requests.
Investigate how much viewing time is available for important astronomical effects.
Do not render multiple complete films.
Generate inexpensive storyboards, sparse chronological previews and selected continuous passages.
Use the actual engine geometry rather than unrelated concept art.
Do not select duration solely to minimize rendering time.
20. Visual deliverables
Produce matched comparisons including:

* Existing compact disk.
* JOURNEY-01/01 extended control.
* Corrected beading candidate.
* Outer feature-scale candidates.
* Corrected spectral candidates.
* 200 versus larger disk.
* Sky-gain comparisons.
* Exposure and colour comparisons.
* Preliminary establishing views.
* Representative journey sequence.

Include:

* Full equirectangular panoramas.
* 100-degree perspective views.
* Rear and peripheral views.
* Native 8K material crops.
* Join close-ups.
* Isolated material diagnostics.
* Short continuous-motion clips.

Label all comparisons with actual configurations, timestamps, resolutions and display transforms.
Do not use independently normalized images to conceal physical brightness differences.
21. Performance and resource safety
The existing extended candidate uses approximately 3,460 MiB dedicated VRAM at native 8K.
Nominal remaining capacity is approximately 636 MiB.
Evaluate the additional cost of:

* Cooler spectral responses.
* Higher material resolution.
* Additional domains.
* H-scaled morphology.
* Material updates.
* Refined time evaluation.

Investigate native 8K strong-field states.
The previous near-zero frame-time increase is demonstrated at 30 and 14 r_g, not across the entire journey.
Preserve explicit GL resource lifetime, texture-unit ownership and banded GPU scheduling.
Avoid unnecessary simultaneous allocations.
Do not modify Windows watchdog or system settings.
Do not reject a promising architecture solely because its first implementation exceeds memory; investigate economical alternatives.
22. Temporal revalidation
Perform targeted checks for the selected material and journey candidates.
Include:

* Beading motion.
* Texture filtering and aliasing.
* Domain transition continuity.
* Material-clock changes.
* Observer angular displacement.
* Boundary refinement.
* Strong-field ring integration.
* Exposure continuity.

Do not assume the 4/8/16 base schedule and 32-sample boundary refinement remain sufficient for a substantially accelerated journey.
Do not repeat the complete I7 suite until the main physical and cinematic choices are sufficiently mature.
Preserve full temporal revalidation as an I8/I10 requirement.
23. Production source retention
Implement or retain a clearly specified production provenance solution.
Hashes of modified source files do not preserve those files.
A final production run should require either:

* A recoverable committed source revision.
* An explicit complete source snapshot.

If implementing the proposed snapshot option, include:

* Binary Git diff.
* Required untracked source.
* Required configuration and asset content or recoverable asset references.
* Dependency versions.
* Reproducible source verification.

Verify that a recorded snapshot can actually rebuild the relevant source tree.
Do not claim recoverability merely because a manifest contains hashes.
Do not perform unrelated destructive repository cleanup.
24. Preserve later-phase responsibilities
I9:

* Full scientific accuracy audit.
* Thin-disk physical assumptions.
* Outer-disk uncertainty.
* Material physics and thermal assumptions.
* Absolute photometry.
* Retarded emission-time significance and necessary corrections.

I10:

* Stellar spatial and temporal convergence.
* Sample-count-independent stellar footprint.
* Explicit-source capacity.
* Robust image-branch integration.
* Preserved 30-degree-star failure.
* Narrow higher-order disk convergence.
* Crossing-5+ correction.
* GPU architecture and scheduling.
* Final temporal revalidation.
* Production verification optimization.

I11:

* Actual Quest playback.
* Delivery transfer function.
* Near-black visibility.
* Video compression.
* Keyframe-pulse visibility.
* YouTube transcoding.
* Viewer comfort and final angular resolution.

Do not conceal known rendering defects through presentation changes.
25. Regression
The current report records:

* CPU: 199 passed.
* Conventional GL: 255 passed before the new JOURNEY tests.
* Process-isolated GL: 262 passed.
* Frozen references: exact.

Run the complete CPU and conventional GL suites on the final current test collection.
Also retain the process-isolated runner.
Verify:

* Earlier preset digests.
* I7-DEV output.
* JOURNEY-01/01 controls.
* Inner-material hashes.
* Geodesic reach.
* Spectral reference.
* Outer-material continuity.
* Explicit texture-unit ownership.
* GL resource lifetime.
* Production recovery.
* Preserved failing cases.

Do not describe the previous 255-test conventional run as a full run of the newer 262-test collection.
26. Deliverables
Create docs/JOURNEY-01-02.md and a compact independent-review ZIP containing:

1. Beading root-cause investigation.
2. Corrected material candidate.
3. Native material resolution comparisons.
4. Outer feature-scale experiments.
5. Radial flux-bound experiments.
6. Domain transition validation.
7. Cooler spectral basis validation.
8. Actual observed-temperature distributions.
9. Corrected visible-band photometry.
10. Extended physical disk comparisons.
11. Optical and occultation checks.
12. Sky-gain investigation.
13. Exposure and colour comparisons.
14. Physical-clock findings.
15. Retarded-time feasibility diagnostics.
16. Establishing-distance comparisons.
17. Preliminary journey and pacing alternatives.
18. Native 8K performance and memory.
19. Selected motion comparisons.
20. Regression logs.
21. Preferred extended development configuration or justified next experiments.
22. Explicit unresolved limitations.

Update PROJECT_CONTEXT.md, CURRENT_STATE.md, DECISION_LOG.md, PHYSICS.md, BENCHMARKS.md and relevant repository records.
27. Acceptance philosophy
Quality takes precedence over iteration count.
Do not settle on a physically truncated disk merely to avoid correcting the spectral model.
Do not increase geometric extent without considering opacity, material resolution and observational consequences.
Do not sacrifice the accepted inner material.
Do not confuse artistic sky gain with physical radiance.
Do not manufacture thermal colours that the physical model does not produce.
Do not confuse orbital normalization with a complete emission-time model.
Do not choose journey pacing independently of the material clock.
Every experiment should produce meaningful scientific, visual, numerical or architectural progress.
Stop for independent review before finalizing the extended disk or proceeding to JOURNEY-01/03.
```

## 2026-12-15 · JOURNEY-01 / 03 — Immersive journey composition, full-sphere presentation and interior experience

- **Received:** 2026-12-15, pasted into the Claude Code session; work on branch `journey-01-iteration-03` from `e6878fd`.
- **Status:** delivered on 2026-12-16; accepted for its development findings on 2026-12-16 (recorded in the JOURNEY-01 / 04 brief below). I8 stays open. See [JOURNEY-01-03.md](docs/JOURNEY-01-03.md). JOURNEY-01/02 accepted; I8 open.

```text
JOURNEY-01 / Iteration 03 — Immersive journey composition, full-sphere presentation and interior experience
1. Independent review decision
JOURNEY-01/02 is accepted. I8 remains open.
The independent reviewer accessed the 260-entry archive, verified ZIP integrity and byte-identical correspondence with the separately uploaded report, inspected actual material-resolution comparisons, native join crops, sky-gain comparisons, extended-disk presentation montages, the journey storyboard, retarded-time pattern comparisons, selected numerical JSON and regression logs.
Accepted:

* Beading root cause: subtexel filament point sampling.
* Analytic brightness-preserving filament prefilter.
* D1 resolution of 4096².
* M2 material configuration.
* Hybrid C feature-scale law as the working choice.
* Constant flux bound X = 10.
* Narrower domain transitions provisionally.
* Domain-specific cooler thermal response nodes.
* Corrected visible-band photometry.
* Solid-angle-weighted optical and luminance diagnostics.
* Keplerian global-time material clock.
* Horizon-regular retarded-time reference.
* Source-snapshot architecture.
* Clean conventional and process-isolated GL regression.
* Preservation of earlier frozen references.

The definitive disk extent, presentation, journey duration, pacing and interior composition remain unselected.
2. Working configuration
Use the existing C200 candidate as the primary extended control:
I7-DEV +
disk_extent=200
disk_domain_sizes=4096,2048,2048
disk_domain_prefilter=0.7
disk_domain_basis=cool
disk_domain_blend=0.25
disk_domain_scales=0.94,0.69,0.57
Reported performance configuration digest: 3e3893c4d8301993.
Use the physically normalized Keplerian global-time clock for journey experiments.
Retain the legacy clock as an artistic historical control.
Use 300 r_g and 450 seconds as the provisional trajectory and duration.
Do not treat sky gain × 0.25 or the current authored exposure as selected final settings.
3. Primary objectives
A. Resolve the full-sphere presentation conflict between disk visibility and surrounding universe visibility.
B. Improve the cinematic pacing and composition of the observer journey.
C. Design a scientifically defensible and immersive event-horizon crossing and interior ending.
D. Perform a final targeted investigation of extended physical opacity.
E. Validate the selected journey and presentation through actual continuous motion.
F. Consolidate outstanding I8 material and optical issues.
G. Prepare for I8 closure and the I9 scientific audit.
Do not repeat the complete JOURNEY-01/01 or JOURNEY-01/02 investigations.
Do not reopen the complete I6 tone-mapping architecture.
Do not implement the complete I9 retarded-time renderer or I10 convergence redesign during this iteration.
4. Freeze JOURNEY-01/02
Preserve:

* Every historical preset.
* I7-DEV.
* JOURNEY-01/01 candidates.
* C200.
* M1, M2 and M3 resolution comparisons.
* Analytic prefilter diagnostics.
* Feature-scale candidates A, B and C.
* Radial flux-bound comparisons.
* Cooler thermal reconstruction references.
* Corrected photometry.
* Extended optical references.
* Existing sky-gain comparisons.
* Authored exposure candidate.
* Legacy and Keplerian clock comparisons.
* Retarded-time reference.
* Current 450-second journey.
* Current storyboard.
* Native performance measurements.
* Source-snapshot tests.

Record actual configuration digests and source hashes.
Keep the interactive default unchanged.
5. Final targeted disk-extent investigation
The 200 r_g disk remains the preferred detailed-material candidate.
It contains approximately:

* 89.2% of the idealized luminosity at infinity.
* 92.5% of local 380–780 nm radiant power.
* 92.1% of photopic luminous flux.

The 400 r_g disk contains approximately 99% of the corresponding visible quantities.
The main remaining difference is opacity, not emitted visible light.
At 300 r_g the 200 r_g disk covers approximately 5.4% of the celestial sphere, while the 400 r_g disk covers approximately 28.3%.
Investigate a limited additional candidate separating:

* High-detail thermal material extent.
* Economical outer thermal emission.
* Physical opaque coverage.
* Physical or modelled outer truncation.

For example, preserve detailed material to 200 r_g and continue lower-cost emission and opaque coverage toward 400–563 r_g.
Do not assume this architecture is preferable before evaluating its visual and physical consequences.
Avoid allocating another full-resolution material domain unnecessarily.
Use a physically motivated taper or explicitly stated truncation assumption.
Compare the resulting appearance at 600, 400, 300, 150, 60 and 14 r_g.
Include complete panoramas, not only forward views.
If the 200 r_g truncation remains preferable, document the associated missing occultation as a deliberate physical-model assumption.
Do not claim that a 200 r_g truncation represents the entire physically expected thin disk.
6. Outer material consolidation
Accept the M2 prefilter correction.
The beading artifact is resolved in the tested D1 views.
Preserve the distinction between conservation of integrated filament amplitude before thermal conversion and the final normalized thermal radiance.
The remaining material concerns are:

* D2 and D3 softness at their inner ends.
* Residual variance dip near the D2/D3 overlap.
* Unexplained kinked streaks in fully H-scaled candidate B.
* Absolute displacement-field scale assumptions.

Use targeted experiments to determine whether any of these defects are significantly visible during the actual selected journey.
Inspect the D2/D3 transition during continuous motion.
Measure spatial structure and contrast across the join.
Do not artificially amplify contrast merely to remove the measured variance dip.
Do not reopen the accepted inner morphology.
Preserve B's failing case if the kinked-streak cause is not investigated further.
7. Thermal reconstruction follow-up
The cooler basis is accepted within its tested domain.
Retain domain-specific response nodes and reconstruct each domain to radiance before blending.
Preserve the independent Planck-spectrum reference.
A per-pixel exact-spectrum comparison of representative extended images remains desirable during I9.
For I8, verify that the selected material and extent do not create a materially significant new population of out-of-domain samples.
Distinguish:

* Relative spectral error.
* Absolute radiance error.
* Display-domain significance.
* Actual headset visibility.

Do not claim that small absolute errors are necessarily invisible under every possible exposure.
8. Presentation objective — the entire celestial sphere matters
The existing proposal of sky gain × 0.25 with authored exposure improves the distant disk.
However, the supplied storyboard shows an extremely dark rear hemisphere through much of the journey.
The detected rear stellar maxima at 14 r_g decrease from approximately 20,700 to 8,700.
This count is a numerical diagnostic, not a direct measure of headset-visible stars.
The project is a 360-degree experience, not a conventional forward-facing film.
The viewer may look toward:

* The black hole.
* The disk landscape.
* The upper sky.
* The rear universe.
* Peripheral lensed images.
* The remaining luminous directions inside the horizon.

Do not optimize the forward viewport while neglecting the rest of the celestial sphere.
9. Sky-gain and exposure alternatives
Compare a focused set of presentation candidates:
A. Existing accepted sky gain × 1.0 and original exposure.
B. Sky gain × 0.5 with revised authored global exposure.
C. Sky gain × 0.25 with the current authored exposure.
D. Sky gain × 0.5 with revised exposure and restrained near-black presentation treatment, if justified.
E. Physical relative-radiance control.
The physical disk-to-sky radiance hierarchy differs dramatically from the cinematic representation.
Preserve this distinction in configuration and documentation.
Use fixed intrinsic sky gain within each candidate.
Do not dynamically change astronomical sky brightness according to disk extent or observer position merely to conceal occultation effects.
Global authored exposure may vary smoothly along the journey.
Do not use separate arbitrary exposures for the front and rear hemispheres.
10. Near-black presentation
If investigating a restrained shadow treatment, preserve:

* Exact black in genuinely light-free directions.
* Physical occultation.
* The black-hole shadow.
* Relative colour information where practical.
* Spatial consistency.
* Temporal continuity.

Do not introduce a universal positive black offset.
Do not add artificial stars, illumination or haze to captured-ray regions.
Do not create an emissive artificial interior.
Any nonphysical shadow treatment must remain an explicitly labelled presentation choice.
Retain the accepted R1 architecture, 40% Bradford adaptation, highlight desaturation and compact spherical glare unless a specific significant defect is demonstrated.
11. Full-sphere presentation metrics
Evaluate each presentation candidate using:

* Solid-angle-weighted disk radiance.
* Solid-angle-weighted sky radiance.
* Forward, rear, lateral, zenith and nadir views.
* Near-black display-code distribution.
* Faint stellar visibility diagnostics.
* Stellar local contrast.
* Diffuse sky structure.
* Disk brightness hierarchy.
* Occulted-background comparison.
* Shadow preservation.
* Highlight detail.
* Exposure continuity.

Use the existing provisional LCD threshold only as one diagnostic.
Include threshold sensitivity.
Do not equate a display-code threshold with measured Quest 3 visibility.
Actual headset evaluation remains I11.
12. Authored exposure
The existing candidate increases distant exposure by two stops relative to the previous presentation while reducing sky gain.
Investigate an exposure path appropriate to each sky-gain alternative.
Use a smooth deterministic function of observer state or playback time.
Validate:

* Exposure value.
* First derivative.
* Second derivative where relevant.
* Maximum rate of change.
* Brightness continuity.
* Absence of visible pumping.
* Near-horizon behaviour.
* Full-sphere consistency.

Do not introduce an artificial exposure event at the horizon.
Avoid dynamic exposure that depends unpredictably on the distribution of rendered pixels.
Retain the physical scene-linear radiance independently.
13. Physical material clock
Adopt the Keplerian global-time material reference.
For the marginally bound observer, elapsed proper time equals elapsed PG time.
For circular material at fixed radius:
dφ/dT = r^(-3/2).
This gives the correct circular-orbit normalization on a global PG time slice.
It is not a retarded emission-time renderer.
The proposed journey from 300 r_g to 0.75 r_g spans approximately 139.6 physical days.
The inner disk completes approximately 26.5 rotations at 6 r_g.
There is already visible material evolution during the distant approach.
Do not introduce artistic acceleration without a specific demonstrated need.
Retain physical feature lifetimes in local orbital-period units.
Preserve the legacy 5.14× clock as a historical control.
14. Retarded emission time handover
The new horizon-regular reference is accepted within its demonstrated scope.
The measured inner-disk phase differences and rotating-pattern comparisons establish significant consequences of ignoring emission delay.
I9 must investigate a practical production correction, rather than merely restating the limitation.
Preserve:

* Independent PG delay reference.
* Schwarzschild exterior comparison.
* Step-halving convergence.
* Direct and second-image delay distributions.
* Same-source multiple-image cases.
* Horizon and interior cases.
* Rotating-pattern comparisons.

Document the distinction between:
A. Global PG slice.
B. Retarded angular lookup.
C. Retarded material evaluation including feature creation and decay.
D. Cached material history.
Angular lookup alone does not reproduce material births, deaths and nonlinear filtering.
Do not present it as exact retarded material evolution.
Consider compact procedural evaluation and history representations during I9.
Do not implement the complete retarded-time renderer during this I8 iteration.
15. Starting distance
Retain 300 r_g as the preferred initial distance for C200.
The float64 optical calculations give approximately:

* Disk angular width: 74 degrees.
* Disk angular height: 41 degrees.
* Shadow diameter: 1.8 degrees.
* Solid-angle coverage: 5.4%.

Compare 300 and 400 r_g establishing views under the improved presentation.
Include larger starting radii only where a larger opaque disk candidate justifies them.
Consider:

* Full-system readability.
* Initial shadow visibility.
* Space surrounding the object.
* Material evolution.
* Viewer orientation.
* Initial opportunity to explore the full sphere.

Do not permanently select the starting distance solely from the angular-width statistic.
16. Journey pacing
The existing 450-second timeline allocates approximately:

* 81 s outside 200 r_g.
* 111 s from 200 to 60 r_g.
* 93 s from 60 to 18 r_g.
* 62 s from 18 to 6 r_g.
* 57 s from 6 to 2 r_g.
* 47 s inside the horizon.

The reviewer considers the current initial and intermediate passages potentially too compositionally similar.
Investigate reallocating some playback time toward the most interesting optical phenomena.
Do not equate cinematic time with uniform physical proper time.
Preserve the marginally bound physical trajectory and local observer tetrad.
Only the mapping between physical observer time and playback time should change unless an alternative trajectory is explicitly investigated and labelled.
Use a smooth monotonic mapping.
Avoid abrupt changes in cinematic clock rate.
Do not introduce a discontinuity at the event horizon.
17. Alternative pacing frameworks
Compare a small number of justified schedules:
A. Existing 7.5-minute schedule.
B. A revised 7.5-minute schedule giving greater emphasis to the strong-field regime.
C. A more compact approximately 6-minute experience.
D. A longer schedule only if additional viewing time materially improves the experience.
Use inexpensive chronological previews and selected continuous-motion windows.
Do not render multiple complete native 8K films.
Evaluate the extent to which each stage reveals a new astronomical phenomenon rather than simply increasing apparent size.
The current 7.5-minute duration remains provisional.
18. Strong-field optical experience
Identify specific observer intervals showing distinctive optical effects.
Include:

* Increasing gravitational lensing.
* Changes in direct and higher-order disk images.
* Aberration of the surrounding universe.
* Frequency shifts.
* Apparent shadow expansion.
* Photon-sphere passage.
* Event-horizon crossing.
* Interior optical geometry.

Use actual ray-traced output.
Do not introduce fictitious optical effects to improve dramatic pacing.
Where scientifically appropriate, identify visual phenomena that could later be explained through optional narration.
Do not describe every narrow luminous curve as the photon sphere.
Distinguish the geometric photon sphere, critical curve, shadow and higher-order luminous images.
19. Ending investigation — mandatory
The existing storyboard becomes completely dark in a 100-degree forward view from approximately 426 seconds to the endpoint.
The narrower 88-degree view loses the luminous region earlier.
This does not imply that the entire celestial sphere is dark.
The light moves outside the centred forward viewport.
Construct a full-sphere interior survey.
Include:

* Immediately before crossing.
* Horizon.
* Several interior observer radii.
* Existing endpoint at 0.75 r_g.

Measure:

* Solid angle containing escaping-source light.
* Luminous angular regions relative to the infall direction.
* Direct and higher-order disk contributions.
* Visible sky contributions.
* Distribution of display luminance.
* Changes in the most informative viewing directions.

Use actual 360-degree panoramas and matched perspective extractions.
Do not infer the full-sphere appearance from the forward crop alone.
20. Interior viewing composition
Compare three approaches:
A. Preserve a stable forward orientation and allow the viewer to explore freely.
B. Slowly redirect the nominal panorama orientation toward informative lateral optical structures.
C. Shorten the interior interval and redistribute the available viewing time.
The reviewer's preliminary preference is a combination of A and C.
A panorama orientation change is not a physical change to the infall trajectory.
Any authored rotation of the sphere can induce unwanted perceived motion in VR.
Measure its angular velocity and acceleration.
Do not force a rapid camera turn.
Do not assume that a chosen default viewing direction prevents the user from looking elsewhere.
Preserve the freedom to explore the complete sphere.
21. Attention guidance
Consider whether sparse narration or spatial audio could encourage the viewer to explore the relevant directions.
Illustrative concepts:

* Draw attention to the lensed disk beside the viewer.
* Encourage looking back toward the changing visible universe.
* Explain that crossing the horizon does not create a visible physical surface.
* Allow periods without narration for observation.

Do not permanently add narration, visual arrows, subtitles or other presentation elements without independent review.
Prepare optional attention-guidance timing as part of the storyboard.
Do not add sound as though it physically propagates through empty space.
Any soundtrack or spatial cue is a cinematic element.
22. Scientific endpoint
Retain 0.75 r_g as the current endpoint unless a different endpoint is justified.
The simulation does not reach the classical singularity.
Do not depict a fabricated singularity surface, luminous tunnel or quantum-gravity effect.
Distinguish:

* Event-horizon crossing.
* Interior evolution.
* The classical singularity.
* Limits of the adopted physical model.
* Physical survival of an observer.

The experience represents an idealized observer and modeled optical environment.
It must not claim to depict a real surviving human journey.
23. Selected continuous-motion passages
Render representative passages of sufficient duration to assess the revised composition.
Include:

* Initial establishing interval.
* Distant approach.
* Disk landscape.
* One outer-domain transition.
* Close disk.
* Photon-sphere approach.
* Horizon crossing.
* Interior ending.

Prefer economical full-sphere rendering with appropriate perspective extractions.
Use selected native 8K crops or short native passages where resolution matters.
Do not rely exclusively on isolated stills.
Retain exact timestamps and physical observer states.
Where alternative view orientations are compared, use the same underlying panoramas when possible.
24. Temporal validation
Use I7-DEV integration as the starting point.
The revised journey changes:

* Cinematic clock rate.
* Apparent angular displacement.
* Material evolution.
* Exposure schedule.
* Potential panorama orientation.

Revalidate representative challenging windows.
Compare against denser temporal references while keeping the exposure interval and spatial estimator fixed.
Measure:

* Display-domain temporal integration residual.
* First and second differences of reference residual.
* Material motion.
* Stellar motion.
* Narrow-image motion.
* Boundary sweep.
* Exposure continuity.
* Domain transition stability.
* Spherical seam and pole behaviour.

Do not interpret raw second differences of rendered frames as pure numerical instability.
Genuine physical variation contributes to that statistic.
Preserve the known unresolved strong-field stellar and ring spatial defects for I10.
25. Shutter and sampling
Retain the 180-degree shutter provisionally.
The previous reduced-resolution sky-free material tests show adequate base temporal integration in the tested windows.
They do not establish complete native 8K temporal convergence of the revised full sphere.
Investigate whether the new trajectory introduces any specific inadequacy in:

* 4/8/16 base sampling.
* Geometric boundary refinement.
* Boundary width k = 2.
* 32/64 boundary samples.
* Refinement material-time reuse.

Do not repeat the complete I7 architecture investigation.
Final joint spatial-temporal convergence remains dependent on I10.
26. Native resource measurements
The C200 candidate reaches approximately 3,763 MiB dedicated VRAM on the 4 GB RTX 3050.
Nominal remaining capacity is approximately 333 MiB.
Native frame times range from approximately 9 seconds in exterior states to 52 seconds in the tested deep-interior state.
Investigate the resource implications of selected new presentation and opacity candidates.
Measure representative initial-distance states, which were not included in the previous native benchmark.
Preserve banded rendering, explicit resource lifetime and texture-unit ownership.
Do not increase Windows watchdog timeouts.
Avoid unnecessary concurrent high-memory applications.
Do not add large new texture allocations without establishing their necessity.
The complete GPU architecture optimization remains I10.
27. Updated production-cost estimate
The previous five-minute compact-disk estimates no longer represent the proposed journey.
For each shortlisted pacing framework, estimate production cost using measured frame times across the actual timeline.
Do not extrapolate the most expensive interior frame to the entire film.
Separate:

* Scene rendering.
* Material evaluation.
* Boundary refinement.
* Display processing.
* Readback.
* Lossless intermediate writing.
* Initial integrity verification.
* Delivery encoding.
* Delivery content verification.
* Final assembly.

Report estimated storage for full-master retention and bounded-retention modes.
Use measured or explicitly labelled assumed intermediate compression rates.
Final production estimates remain provisional until I9, I10 and I11.
Do not reduce duration or scientific quality solely to improve the current cost estimate.
28. Production source snapshot
Accept the new source-snapshot architecture in principle.
The previous tests reconstruct the source tree and reproduce the configuration digest.
Complete one targeted validation:

* Rebuild the relevant tree from the preserved snapshot.
* Recreate the required environment and caches.
* Render a recorded reference frame.
* Compare the resulting scene-linear and final output hashes.

Document any environment-dependent differences.
Dependency version records are not equivalent to preserving dependency binaries.
Do not promise cross-machine or cross-driver bitwise reproducibility.
Preserve all existing interruption and recovery safeguards.
29. Preserve I9 requirements
The scientific audit must address:

* Thin-disk assumptions.
* Outer physical truncation.
* Missing occultation where applicable.
* Thermal and spectral uncertainty.
* Phenomenological material morphology.
* Temperature-floor sensitivity.
* Absolute photometry.
* Artistic sky gain.
* Global-time approximation.
* Practical retarded emission-time correction.
* Observer interpretation and interior limitations.

Preserve the independent retarded-time reference and rotating-pattern cases.
Do not silently defer a known significant source-time error beyond the scientific audit.
30. Preserve I10 requirements
Mandatory rendering convergence and performance work:

* Sample-count-independent stellar image definition.
* Robust stellar image-branch enumeration.
* Strong-field stellar spatial and temporal convergence.
* Explicit-source capacity limitations.
* Preserved 30-degree-star failing case.
* Narrow higher-order disk spatial convergence.
* Crossing-5+ correction.
* Remaining interior crossing discrepancies.
* Efficient localized integration.
* Material-domain update scheduling.
* Memory-efficient retarded-time support where required.
* GPU architecture.
* Production verification optimization.
* Final temporal revalidation.

The previous measured stellar and narrow-ring spatial defects remain unresolved.
Do not conceal them through blur, glare, stronger tone mapping or excessive temporal smoothing.
31. Preserve I11 requirements
Actual device validation remains mandatory:

* Quest 3 playback.
* Effective delivery transfer function.
* Near-black visibility.
* Rear and lateral sky visibility.
* Colour reproduction.
* Angular resolution.
* Material detail after video compression.
* Keyframe quality pulsing.
* YouTube transcoding.
* Viewer comfort.
* Default orientation.
* Final delivery parameters.

Do not permanently settle headset-specific artistic decisions using desktop screenshots alone.
32. Regression
Run the complete CPU, conventional GL and process-isolated GL suites.
Preserve:

* Earlier preset digests.
* I7-DEV.
* JOURNEY-01/01 and JOURNEY-01/02 references.
* Accepted inner material.
* Beading correction.
* Cooler thermal basis.
* Radial photometry.
* Extended optical references.
* Explicit context and resource lifetime.
* Production recovery.
* Source-snapshot integrity.
* Preserved stellar and higher-order failing cases.

The previous final suites record 209 CPU passes and 274 conventional and isolated GL passes.
Verify the final current test collection, not only the previous count.
33. Deliverables
Create docs/JOURNEY-01-03.md and a compact independent-review ZIP containing:

1. Final targeted extended-opacity comparison.
2. Selected material consolidation results.
3. Full-sphere sky-gain and exposure comparisons.
4. Rear and peripheral visibility diagnostics.
5. Updated presentation candidates.
6. Establishing-distance comparisons.
7. Alternative cinematic pacing frameworks.
8. Actual chronological storyboards.
9. Strong-field optical feature survey.
10. Full-sphere interior survey.
11. Alternative ending compositions.
12. Continuous-motion previews.
13. Selected native-resolution diagnostics.
14. Temporal revalidation.
15. Updated production-cost estimates.
16. Resource measurements.
17. Source-snapshot rerender verification.
18. Raw regression logs.
19. Preferred combined I8 development configuration.
20. Explicit outstanding scientific and rendering limitations.
21. Recommended I8 closure or justified remaining experiments.

Update PROJECT_CONTEXT.md, CURRENT_STATE.md, DECISION_LOG.md, PHYSICS.md, BENCHMARKS.md and applicable repository records.
34. Acceptance philosophy
Quality takes precedence over iteration count.
The experience must work as a complete celestial sphere, not merely as a forward-facing screenshot.
Do not sacrifice the surrounding universe solely to improve the disk's appearance.
Do not fabricate optical phenomena to improve the ending.
Do not force unnecessary camera rotation.
Do not confuse global-time orbital correctness with retarded emission-time correctness.
Do not reopen already accepted architectures without evidence of significant benefit.
Every experiment must deliver meaningful scientific, visual, numerical, cinematic or architectural progress.
Stop for independent review before selecting the definitive I8 configuration, closing I8 or proceeding to I9.
```

## 2026-12-16 · JOURNEY-01 / 04 — Confirm the I8 journey on the production path

- **Received:** 2026-12-16, pasted into the Claude Code session; work on branch `journey-01-iteration-04` from `0b2c368`.
- **Status:** delivered on 2026-12-16; journey choices and `I8-DEV` accepted for development, with an evidence gap to close first (recorded in the SCIENCE-01 / 01 brief below). See [JOURNEY-01-04.md](docs/JOURNEY-01-04.md). JOURNEY-01/03 accepted for its development findings; I8 open.

```text
JOURNEY-01/04 — Confirm the I8 journey on the production path
Continue Cosmic Engine on the local Windows machine. Record JOURNEY-01/03 as accepted for its development findings. I8 remains open pending this confirmation. Prepare one reproducible I8 development candidate for independent review. Stop there. Leave I9, production rendering, headset delivery and uploads untouched.
1. Protect the existing work
Read the current project instructions, status, decisions, physics notes and JOURNEY-01/03 report. Inspect the actual working tree and branch. Preserve the completed /03 work, including any uncommitted changes. The report names e6878fd as the parent of /03. Do not restore that parent over the current work. Follow the project’s normal branch convention for journey-01-iteration-04. Record the exact starting revision, dirty state, source tree hash and GPU driver.

Before edits, freeze the actual /03 WORKING candidate, its resolved settings, frame schedule and a small set of deterministic render controls. Keep the /03 comparison layers, native defect crops and test failures as evidence with their original metadata. Preserve all older presets and interactive defaults, including I7-DEV b07f80e5d2531d55 and I6-REF f1c79254b16d4052. Old presets must retain their original digests and outputs. Keep experimental options opt-in.
2. Use this working decision
Start from WORKING in tools/journey03_layers.py. Resolve the actual values through the production parser and renderer. Use two configurations differing only in D3 resolution for the first comparison.
Setting	Working value
Scene and path	Scenario B, Chandra. Existing radial E = 1 infall, inclination and roll. Start at 300 r_g and end at 0.75 r_g. Stable orientation.
Schedule	journey=B-7.5min, video_minutes=7.5, fall_start=300, 60 fps, 27,000 output frames
Disk	C200, disk_extent=200, existing edge ramp, disk_domain_prefilter=0.7, disk_domain_basis=cool, disk_domain_blend=0.25, disk_domain_scales=0.94,0.69,0.57, flux limit 10
Textures	/03 control 4096,2048,2048. Preferred reference 4096,2048,4096. Keep the inner material unchanged.
Material	Existing Keplerian constant, approximately material_clock_scale=0.19440394783993475. Reuse the project constant at full precision. Keep the global PG slice.
Presentation	sky_gain_scale=0.5, exposure_curve=B, unchanged I6 look and scene exposure. Verify that the absolute look EV is applied exactly once.
Integration	I7-DEV, 7680 × 3840 mono equirectangular, 180° shutter, 2 × 2 spatial, exact base fields, current 4 / 8 / 16 temporal schedule and k = 2, 32-sample boundary refinement. Retain the existing delivery settings for diagnostics.
C200 is a deliberate truncation for this film. Keep O563 as the I9 occultation control. Keep presentation D for I11. Do not restart the broad extent, grading or pacing searches. No camera spin, synthetic light, horizon effect, narration or audio in this pass.
3. Establish which clock each result used
This is the main correction to the /03 evidence. In the review ZIP, the film and material times in layers/C200.json at 60, 30 and 14 r_g exactly match freeze/journey02.json under the previous C200 controls. The 150 r_g layer says 0 s, the horizon says 240 s and the endpoint says 300 s. The rebuilt journey frames at 150, 14 and 2 r_g use 75.141794, 240.879666 and 416.25 s. The horizon motion clip also straddles 416.25 s. This is evidence of two sampling paths. Check the implementation before attributing a renderer bug.
- Trace the source of the presentation, join, endpoint, texture and timing studies. Identify which used isolated radius controls and which used schedule B. Preserve valid control experiments. Correct captions and qualify results as needed.
- Build a shared function that maps target radius to exact schedule time, bracketing real frame indices and shutter sample states. Use the actual production state and actual material update time. Export the full resolved configuration, hashes, clock scale, observer proper time, per-domain field times, exposure and sample counts with each study. Include cache keys and reject accidental reuse of layers from another clock or texture configuration.
- Independently verify proper time from the start using √2 / 3 × (300^1.5 − r^1.5) in units of M. Compare the Keplerian phases modulo 2π at fixed radii, allowing for the actual shutter sample and generator epoch. Distinguish a mathematical endpoint at 450 s from the last stored frame. Record the first and last exposures and any shot-boundary clamping.
- At 300, 150, 60, 14, 3, 2, 1 and 0.75 r_g, remeasure presentation B on schedule B. Use the same sampled scene for control A and C grades at 300, 14, 2 and the end. Check the rear star diagnostics at 5, 10 and 20 codes, all six view directions, near-black area, dark silhouette and disk clipping. Compare against the original controls. Show that grading the stored linear layers reproduces the direct production output for matched settings, accounting for quantisation, glare and dithering. Report any mismatch with a difference image. Keep the threshold results separate from headset perception.
4. Confirm D3 detail efficiently
Use the full D3 4096² candidate as the quality reference. The 190 r_g /03 crop shows smaller residual dots. The 60 r_g D3-only PNG is byte-identical to the working crop. Treat D2 separately.
1. Reproduce both old defect cases and capture matching schedule-B crops at 190 and 60 r_g, plus the D2/D3 overlap as seen from 150 r_g. Include orientation, pixel coordinates, time, seed and angular scale. Verify that D3 contributes to the selected D3 crop. Recheck the contrast near 52 and 156 r_g using adjacent rings. Show normal brightness first and label any diagnostic amplification.
2. Render one short continuous real-time comparison at 60 fps across the worst outer patch, with native 8K pixel density. A validated region render with sufficient filter and glare margins is fine. Verify one crop against a complete 8K frame. Compare control and finer D3 at identical times. Check for a grid that moves against the filaments, shimmer, blur or a new join. Include a short D2 crop sequence if the 60 r_g defect remains evident. Use the D2 + D3 4096² variant as a diagnostic there. Decide on D2 from moving evidence. Fine contrast or the number of changed pixels alone cannot score the defect.
3. Check whether the residual follows the projected grid with the local disk-to-image mapping or a controlled subtexel shift. Keep the cause provisional if this is inconclusive. A narrower period alone cannot prove convergence.
One bounded optimisation is worth testing if the mapping permits it. The nominal D3 grid spans roughly ±490 r_g, while C200 samples an outer radius of 200 r_g. For a centred Cartesian field, the central 2048² cells of the full 4096² grid would cover roughly ±245 r_g at identical pitch. Verify the actual mapping first. If straightforward, generate only those cells with the original world coordinates, phase, procedural records, normalisation, boundary support and LOD semantics. This cuts the base cell count to one quarter. Do not rescale the physical field or assume the coarsest mips agree. Verify support at oblique and high-order crossings, the transition and outer edge. Compare with the full 4096² reference in linear and display space at distant, near and interior radii. Check memory and wall time. If exact equivalence is expensive or uncertain, keep the full 4096² D3 and leave the optimisation for I10. Do not hold I8 open for this experiment.
5. Report the ending by viewing geometry
Keep stable orientation to 0.75 r_g. Retain 1.25 r_g as an editorial fallback for headset review. The 15.63 and 28.33 seconds in /03 describe centred angular cutoffs. Verify how the code calculated them. Label a cone, a horizontal span and a rectangular viewport separately.
- For the last 45 s of schedule B, calculate the dark half-angle at every frame. Give geometric coverage for 88° and 100° cones, 90° × 90°, 100° × 90°, 100° × 100° and the actual preview rectangle. State horizontal and vertical field of view and projection. Use the pinhole corner angle atan(hypot(tan(H/2), tan(V/2))). At the endpoint, 57.462° is inside the 59.318° corner of a 100° square. About 1.01% of its flat pixels remain outside the geometric cone. The corner of a 100° × 90° view reaches 57.268°.
- Separately sample matched rendered frames at the horizon, 1.5, 1.25, 1 and the endpoint. Tabulate fractions above 5, 10 and 16 codes, including glare, for forward, both ±45°, ±90° and rear. Include 1% and 5% lit-area crossings where the temporal data support them. Distinguish solid angle from pixel fraction. Use bins with uncertainty when samples are sparse. No headset claims.
- Include a brief storyboard from 6:45 to the last frame at real schedule timestamps. Compare the forward and lateral view in sync. Annotate a possible viewing invitation around 6:45–6:50 on the review sheet only. At 7:00 the narrower cone has under two seconds before it goes dark. Keep the world stationary in orientation.
- A coarse angular survey can miss a small shadow. The /03 survey reports zero dark samples at 300 r_g despite a 0.911° half-angle. Keep critical-curve geometry, source visibility and display threshold separate. Use an analytic cap check where applicable. Label unresolved samples as such.
6. Verify the selected configuration and stop for review
- Test consecutive real output frames on both sides of each sample-count change near 5 r_g, including the 8-sample interval. Log the actual transitions. The /03 boundary JSON contains 4 and 16 base samples. Compare to denser temporal references with spatial settings held constant. Measure local residuals and first and second differences in the outer defect region, the transition windows and a lateral interior view. Use small native-density crops or documented lower-resolution diagnostics. Keep final spatial convergence and separate boundary time-reuse validation open for I10.
- Measure native wall times on matched states with warm repeats where feasible. Include 190, 60, 5.2, 4.5, 2 and 0.76 r_g. Record peak VRAM, system commit, device, failure or fallback, and updated 27,000-frame cost including verification and storage. Distinguish unsynchronised CPU submission buckets from measured GPU costs. Preserve banded rendering, watchdog settings, retained masters and recovery semantics. No cleanup of existing masters.
- If the selected configuration passes, add a single opt-in I8-DEV preset. Confirm exact configuration equivalence apart from the preset name, and compare linear and final hashes to the study path. Verify a clean snapshot rerender of representative outer, inner and horizon frames. Keep all legacy freezes and tests. Run the CPU suite, full conventional GL and full process-isolated GL sequentially. Include exit codes and any warnings or failures, plus the /03 freeze. Do not mask mismatches by refreshing expectations.
- Deliver docs/JOURNEY-01-04.md and renders/refinements/JOURNEY-01/04/independent-review.zip with the same report, evidence index, machine-readable settings and states, comparison images, short clips, test logs, snapshot hashes, performance data and the relevant code changes or patch. Verify ZIP integrity and that the report matches. State exactly what ran. Recommend whether I8 can close, then stop for independent review.
Preserve the I9 work on retarded material evaluation, occultation and physical uncertainty, the I10 work on stars, higher-order images, temporal convergence and memory, and the I11 work on real headset comfort, black levels, transfer function, compression and YouTube delivery. The goal of this pass is a trustworthy development baseline.
```

## 2026-12-16 · SCIENCE-01 / 01 — Close the I8 evidence gap, then audit when the disk emitted its light

- **Received:** 2026-12-16, pasted into the Claude Code session; work on branch `science-01-iteration-01` from `5204ca7` (the completed JOURNEY-01/04).
- **Status:** delivered on 2026-12-17; accepted by the independent review with analysis corrections (recorded in the SCIENCE-01 / 02 brief below): I8 closed, I9 open, `pivot` the working benchmark. See [SCIENCE-01-01.md](docs/SCIENCE-01-01.md).

```text
Cosmic Engine · SCIENCE-01/01
Close the I8 evidence gap, then audit when the disk emitted its light
Continue the local Windows project. The independent review accepts the JOURNEY-01/04 journey choices and the opt-in I8-DEV configuration for development. Run the narrow verification in section 1 first. If it passes, record I8 closed and begin the first I9 scientific accuracy study in this same work session. No new journey search is needed. Stop after this study for independent review.

Read the project instructions, current state, decisions, physics notes and the relevant reports and source. Preserve the current working tree, uncommitted work, existing freezes, presets, outputs and user files. The submitted /04 patch was relative to 0b2c368. That is the parent of /04. Start from the actual completed /04 work. Record revision, dirty state, renderer and study source hashes, environment, driver and GL_RENDERER. Follow the existing branch and checkpoint convention. Use the repository's official I9 name if it already has one.
1. Verify the final study tools before changing the engine
The original bundle contains credible evidence, but its exported study code cannot regenerate all of it. Preserve the old evidence unchanged. Correct only the study tools and regression coverage in this step.
- In tools/journey04_present.py, the exported grade() assigns two values to three variables. The corrected line is faces, res = face_of(2048, 4096), {}. The separate parity() function stays. The earlier passing suites did not exercise this path.
- The original Study.key removes sky_gain_scale and exposure_curve even though the cache contains scaled sky, an already graded final frame and metadata. The standalone reader for grade, parity and join bypasses the key. Use one versioned key and one reader for every path. Include the full resolved configuration, exact film time and engine source hash. Independently recover the requested time with the production inversion and schedule, including the exact final stored frame. Check the stored variant, time, configuration, digest and source before accepting arrays. Recover the unit sky with the recorded positive scale. Store actual linear and final hashes for all twelve layer states.
- If available, inspect the companion JOURNEY-01-04-study-fix.patch and run git apply --check before applying to matching files. It was tested on the exported /04 sources with CPU doubles. If absent, already applied or the tree differs, implement or merge the equivalent fixes directly. Preserve any newer local corrections. Keep the original layers/ and present/ intact. Use fresh layers-v2/ and present-v2/ or an equivalent isolated output tree. Check available disk and memory first.
- Test the real grade entry point, cache hits, changed gain, changed exposure, changed clock, changed source, wrong timestamp, variant and inconsistent records. Test the exact endpoint separately from the last frame. The companion tests cover the CPU control flow. Verify that the renderer and reader resolve identical time keys on the real implementation. Investigate any discrepancy at its source.
- Using the project's environment, run the following commands sequentially in separate processes on the RTX 3050. Retain outputs and exit codes. Then rerun the layer collection from the warm cache and compare hashes.
python -m pytest -q tests/test_journey04_study.py
python tools/journey04_present.py layers
python tools/journey04_present.py grade
python tools/journey04_present.py parity
python tools/journey04_present.py join
Compare the 12 states and 20 presentation rows to the original JSON. Check the 104 recorded shutter samples with mappings, the last stored frame, production exposure, view statistics, joins and the linear and final hashes wherever old hashes exist. Compare original 16-bit storage equality, upper-ten-bit equality and error in units of 64 separately. The old JSON records exact 16-bit equality and a maximum difference of 53 steps for the study pass. It does not substantiate the quoted 90–99% same-code claim. If quoting actual delivery-code equality, use the real quantizer and specify it. Check whether the 156 r_g contrast trough seen from 60 r_g (0.94, 0.82, 0.87 near 141, 156 and 172) persists relative to control at that view before generalising the improvement measured from 150 r_g. A single extra matched control at 60 r_g is enough.

If B still wins on the same grounds and the preset, clock and input layers agree, close I8. Document the original defect and corrected results. If a material discrepancy survives diagnosis, keep I8 open, preserve the disagreement and stop before modifying the renderer. Do not refresh expected outputs to force a pass. A reported count change that is explained and does not alter the choice can be documented without repeating I8.
2. Freeze the I8 control
Use the actual I8-DEV preset. Record the full production digest at 7680 × 3840 separately from diagnostic resolutions. Verify the resolved configuration against the /04 study path and exact hashes on representative outer, inner and horizon frames at a practical matched size. Preserve the legacy and interactive defaults and all prior freezes, including I7-DEV b07f80e5d2531d55 and I6-REF f1c79254b16d4052.
Setting	Frozen choice
Camera	Scenario B, E = 1 radial infall shown from 300 to 0.75 r_g, existing inclination and roll, stable orientation
Time	Schedule B, 7.5 minutes, 60 fps, 27,000 frames, 180° shutter. Horizon at 416.25 s. Last frame 26,999 at 449.983333 s
Material	C200, 4096/2048/4096, central 2048² D3 crop, Keplerian scale 0.19440394783993475, existing seeds, prefilter, basis and blends
Display	Sky × 0.5, exposure B and I6 look. Hold all colour and exposure settings fixed
Integration	Existing 2 × 2 spatial, 4/8/16 base and 32 boundary samples. Record the actual time used by every diagnostic ray
The 1.25 r_g fallback, a possible 6:45–6:50 invitation to glance sideways and presentation D belong in I11. Keep the tested endpoint. No editorial, audio or delivery changes.
3. Start the I9 scientific audit
Build a concise evidence table covering the observer and interior interpretation, geodesics and source visibility, redshift and intensity transport, thermal and spectral assumptions, optical thickness and missing occultation, the C200 edge, procedural morphology and lifetimes, absolute brightness, artistic sky gain, and emission time. For each give the relevant implementation, assumptions, past independent checks, unresolved question and its likely effect on this film. Distinguish physical assumptions, artistic choices and numerical errors. Use primary references actually inspected for new scientific claims. Keep O563 for a later controlled occultation comparison, disabling the C200 crop where incompatible.

The experiment in this round concerns emission time. At one observer shutter sample, the current film evaluates the entire disk on one Painlevé–Gullstrand (PG) time slice. Determine where a physically delayed evaluation changes what viewers see, and whether a bounded approximation can reproduce the important changes on the 4 GB laptop.
Audit time conventions first
Read tools/journey02_retarded.py and section 14 of JOURNEY-01/02. The earlier 0.2–0.8 rad figures describe deviations about a median. The 9–31 M figure compares two images of one source. Separate both from the total propagation time. Include the actual opening at 300 r_g.
- Set T = 0 at the opening observer event. Along the E = 1 trajectory T_obs is the observer proper time in M from the start. Track a positive lookback D = T_obs − T_em and state the sign convention of any existing signed API. Evaluate each source event at T_em. With the current convention the generator argument is material_clock_scale * T_em / 4. Apply the conversion once. Keep film seconds, M, generator time and phase separate. Use source radius for the angular velocity.
- Test pre-opening history. T_em can be negative. Check procedural record generation, birth and death, interpolation, seeding, cache identity, random access and restart at negative times. Never clamp at the opening or reset the pattern per frame. A fixed origin translation is possible only with a consistent translation of the entire history and controls. Preserve every time-dependent common delay even if a pivot is used to reduce residuals.
- Verify emission at each contributing disk crossing and each shutter sample. Count geometric crossings separately from visible images. Enforce existing opaque coverage. An earlier missed plane crossing still consumes propagation time. Keep the static sky unchanged. Check the existing frequency shift and avoid applying a second brightness correction solely because a different emission time was sampled.
Independent opening-ray fixture
Use this as a small reproducible check of units, sign and epoch. It is a prescribed continuum ray, independent of pixel centres, for a meridional separation of 22° from observer to the near equatorial disk. R = 300, inward past branch with no radial turn, E normalised to 1. In project units define Q(r) = sqrt(1 − b²(1 − 2/r)/r²). Solve for impact parameter b from the first integral in PHYSICS.md, then integrate the reported PG relation on that branch.
integral[rho,R] b / (r² Q) dr = 22 pi / 180
D = integral[rho,R] (1/Q + sqrt(2/r)) / (1 − 2/r) dr
Emitter rho	b	D in M	Unwrapped ΩD in radians
10	3.88131538434	339.6321905234	10.74011289
60	27.50993843367	276.1690910754	0.59422127
The independent review obtained these results by quadrature and checked them by integrating the orbit and PG time in orbital angle. At rho = 10 the first event has T_em ≈ −339.63219 M and generator time ≈ −16.50646. This is about 1.71 orbits of material age. Its effect on a film pixel must be measured. The exterior fixture is restricted to this branch. Use horizon-regular equations for the general case.
Reference and experiment
1. Cross-check the float64 delay tracer by a genuinely separate path. Include analytic radial limits, step halving, direct and turning rays, near-critical rays on both sides, crossing orders 1–4 where present, a tracked source seen in multiple images, and interior observers. Check the null constraint, future energy for exterior emitters, monotonic ordering of crossing times, horizon continuity and loss of precision near critical directions. Report branch failures separately from timing errors. Reconcile the two fixture rows to numerical convergence.
2. Sample actual states at 300, 190, 60, 30, 14, 5, 3, 2, 1.25 and 0.75 r_g plus the last frame. Log absolute lookback, differential delays between images of the same source at one arrival time, and residual about a clearly defined pivot. Give unwrapped and wrapped phase, feature age in lifetimes and delay gradients across pixels. Stratify by source radius and order. Include solid-angle and received-light weighting. Identify under-resolved or missed samples.
3. Establish ground truth with a stationary axisymmetric control, an analytic moving marker and a feature with finite lifetime. Then use the actual procedural material for selected rays and small matched patches. Evaluate selected source events directly or stream reference maps in time order with a demonstrated convergence test. Hold spatial filtering and optics constant. Show convergence against finer time sampling and an independent subset of direct evaluations.
4. Compare the frozen global slice, phase-only correction and a practical delayed approximation. One promising option generates the field at a continuous representative emission time per shutter sample and corrects the remaining per-ray displacement. The pivot must carry its full changing delay. Measure errors due to feature birth, decay, shear and time variation across a footprint. Check the full mapped derivatives against nearby rays. Test overlaps and boundary samples for seams and duplicated shifts. Keep any code opt-in and retain a bit-identical off path.
5. Provide matched images at normal brightness, native-density crops, fixed-scale residuals and short consecutive 60 fps examples including a recognisable inner feature, a higher-order image and a horizon or interior view. Use small regions or lower-resolution diagnostics where appropriate. Log first and second differences of reference error, outliers, temporal bias, and linear versus display errors. Compare methods at matched observer events and report differences in occlusion. Identify which failures are due to integration, material history, field filtering or existing image sampling.
6. Measure completed GPU elapsed time after warm-up, CPU submission, RAM and system commit, VRAM peak including initialisation and headroom. I8 measured 3,762 MiB peak on a 4,096 MiB card. Stream sparse references or process small batches. Keep the existing memory guard, banding and watchdog settings. Benchmark the best candidate against I8 at matched states. Separate measured costs and projections. A useful result may be evidence that an approximation is inadequate.
4. Deliver and stop
Preserve the project’s regression protocol. Run applicable CPU, full conventional GL and process-isolated GL sequentially on the final code. Include all freezes, warnings and failed attempts. Repeat affected checks if anything changes after testing. Exercise the actual study entry points. Check the exported patch against the recorded base and include hashes for the exact files that ran.

Deliver docs/SCIENCE-01-01.md and renders/refinements/SCIENCE-01/01/independent-review.zip with an identical report, index, I8 repair and verification, complete resolved settings, scripts or patches, numerical references, state logs, images, clips, timing, memory, tests and limitations. Check CRCs, unique paths and report identity. Preserve large layers and source snapshots locally. Update the project status and decision log, identifying what was verified and what remains provisional.

Recommend one path for the next science iteration. Keep I9 open for independent review. Leave the remaining scientific audit, I10 convergence and I11 real headset tests visible. Do not begin a production render, change defaults, remove masters, publish or upload.
```

## 2026-12-17 · SCIENCE-01 / 02 — A separate emission time for the inner disk's later images

- **Received:** 2026-12-17, pasted into the Claude Code session; work on branch `science-01-iteration-02` from `1912740` (the completed SCIENCE-01/01).
- **Status:** delivered on 2026-12-17; I9 open; awaiting independent review. See [SCIENCE-01-02.md](docs/SCIENCE-01-02.md).

```text
Cosmic Engine · SCIENCE-01/02
Does the inner disk need a separate emission time for its later images?
Continue the local Windows project from the completed SCIENCE-01/01 tree. This brief is self-contained. No reviewer files are needed. Read the project rules, current state, decision log, PHYSICS, /01 report, relevant JOURNEY-01/04 and TEMPORAL reports, and the implementation before changing anything. Use the existing branch and checkpoint convention. Record the actual starting revision and dirty state, preserve unrelated work including requirements and context edits, and keep the original evidence untouched. The hash 5204ca7 is the parent of /01. Do not reset to it.
Decision from independent review
- I8 is closed. The repaired study reproduces the prior comparisons. Preserve I8-DEV as the frozen control. At 7680 × 3840 its digest is 4a4cbab99b62a68f. Preserve all eight existing freezes, including I7-DEV b07f80e5d2531d55 and I6-REF f1c79254b16d4052. Do not reopen the journey or retune presentation.
- I9 stays open. Accept the changing per-domain emission time plus per-ray residual rotation, disk_delay="pivot", as the working benchmark. Leave it opt-in. Retain global and phase as controls. Defer an I9 preset until the choice below has been reviewed.
- Test one improvement. The second geometric crossing of the inner disk can show substantially older material. Give the later images their own D0 response at a continuous lookback. Decide if it is worth the memory and time on this 4 GiB laptop. A well-supported decision to keep pivot alone is a successful outcome.
Keep Scenario B, radial E = 1 infall, inclination and roll, Schedule B (300 to 0.75 r_g, 450 s, 60 fps, 27,000 frames, 180° shutter), C200 with cropped D3, the existing seeds, spectrum, opacity, clocks, sky × 0.5, display B and production sampling fixed. Horizon at 416.25 s. Distinguish frame 26,999 at 449.983333 s from the analytic endpoint at 450 s. Do not start a master render.
1. Correct the analysis before ranking candidates
Work in new evidence and cache directories under SCIENCE-01/02. Keep the old /01 outputs intact. Fix the actual study paths, run them on the corrected code and add focused regression tests.

One pivot definition. In /01, tools/science01_survey.py::pivot_at evaluates the unconstrained fit. cosmic_engine/disk_delay.py::pivot evaluates the stored rounded coefficients at max(radius, 5). Use the renderer function for reported production statistics, and a separately named fit function for fitting and diagnostics. Preserve the existing renderer numbers as a control. Verify all four domains at every survey state, both sides of 5, and the true final frame. Test the lookback actually bound after a reused shutter field separately. Refresh phase, wrapped phase, residual time, lifetimes and any other dependent columns, including light-weighted ones. Confirm the gross D and image-to-image delays stay unchanged. Correct the stale “10 M” comment. From 5 to 0.75 the remaining proper time is about 4.96 M.

Independent CPU checks on centre rays over the 2048 × 1024 sphere give the following approximate values. D0 here means 6 ≤ source radius < 17. Each p95 is the solid-angle percentile of |D − Dp| ρ^(−3/2), in radians. It measures how far the shader must rotate the lookup. Measure the remaining image error separately.
Observer	Survey Dp (M)	Held Dp (M)	First p95, survey → held	Second p95, survey → held
3	5.223	5.083	0.290 → 0.296	0.999 → 1.006
2	5.777	5.083	0.219 → 0.248	0.879 → 0.914
1.25	5.653	5.083	0.178 → 0.191	0.746 → 0.770
0.75	5.731	5.083	0.159 → 0.145	0.701 → 0.732
Classify coverage correctly. tools/science01_compare.py::geometry checks only the (.25,.25) and (.75,.75) diagonal. The documentation implies four points or a 90% threshold. At 2 r_g an independent geometric trace finds 139 of 6,450 D0 second-image diagonal candidates disagree at another quarter point. At 0.75 it finds 164 of 3,746, before applying the flat-light threshold. These counts persisted when the integration step was halved. Use them as geometric cross-checks and document differences due to GPU sampling.
- Reproduce the old classification once, then use all actual sample locations and weights. For pure-order rows require agreement of all four for the single 2 × 2 pass. Separate geometric order, misses, mixed coverage, radially mixed samples and domain blend weights. A first plane crossing through the hole or beyond the disk still consumes propagation time. A later geometric crossing can be the first visible one.
- Keep whole-disk metrics over every valid disk pixel, including mixed pixels. Give separate pure and mixed results. For actual light shares accumulate per-order linear contributions before exposure with the real opacity, blend weights and solid angles. Recombine to the full image and test conservation. Include both the ring-mean control and actual material. Label the B(gT) estimates in higher.json separately. The quoted 22.3% and 35.7% cover the whole second image across radii. Measure the fraction affected by D0 alone separately.
- Report solid-angle and light-weighted errors separately for each stratum. Include the denominator and coverage for each. Retain /01's whole-disk metric for continuity. Its RMS is normalized by the reference contrast spread, with weights equal to solid angle times flat radiance. Its old per-order rows used solid angle alone.
Provenance. The old geometry cache keys only on state name. The orders array was appended to older NPZ files after the shader selector changed, retaining the earlier source identifier. Give every method and reference a validated manifest with actual code and shader hashes, observer event, camera, resolution, sample pattern, clock, seed, fit, ladder parameters, method and array digests. Reject mismatched reads and appends. Exercise real study entry points on cold and warm paths with changed inputs. Reuse old expensive results only if you can demonstrate equivalence to final code at matched states and trace their origin. Otherwise regenerate the affected evidence. No need to redo I8.
2. Establish a fair comparison
Freeze the exact /01 pivot configuration and representative output hashes for this comparison. Record the real config, environment, driver, renderer and study hashes. Check the RTX 3050 is selected.
- Reproduce /01’s two-pass orders emulation at matched states, including its per-state median or fallback. Preserve it as a historical result. The earlier label pivot2 means two ages blended in time and is a different experiment.
- Use a deterministic continuous second-image D0 lookback for the new test. Derive it from a suitably resolved sampling of the visible second image versus observer radius. Sample the narrow band directly where a uniform grid is sparse. Show the fitted curve and derivatives, interpolation residuals, and independent off-node checks. The old medians were approximately 43.49 M at 14, 23.75 at 5, 17.31 at 2 and 13.73 at 0.75. Avoid per-frame sample medians and discontinuous fallback switches.
- Re-run the two-pass emulation with this same continuous schedule to isolate fit error from implementation error. Keep D0 first-image timing, D1–D3, seeds, overlaps, opacity and optics fixed. Measure the impact on first images separately. Test any change to primary timing as a separately identified control only if needed.
- In /01 the whole-disk error changed from 0.2383 to 0.2380 at 14, 0.2815 to 0.2700 at 5, 0.2414 to 0.2006 at 2 and 0.1885 to 0.1322 at the endpoint. The much larger 0.528 to 0.138 horizon result concerns just D0’s second-image stratum. No displayed or moving result for orders was supplied. Verify the gain at normal brightness.
3. Implement one opt-in renderer path and measure its real footprint
Select the primary or later D0 map per contributing geometric crossing, before filtering. Use an explicit crossing index where possible. Test grazing rays, first misses, partial edge coverage, legitimate later orders and the D0/D1 blend. Keep full lookback and its spatial derivatives. Use T_em = T_obs − D and the source angular velocity. Convert PG time to generator units once. Preserve negative times, chronological or random access, resumed runs, and the existing redshift and intensity factors. Avoid an extra arrival-rate multiplier. Ensure that fields reused in refinement use their actual held time for each map. Keep the disabled shader and I8 output unchanged.

Check active texture units, map formats, storage lifetimes, mip generation, bindings and filtering in the actual code. Reuse the field as scratch if possible. Do not disturb the other domains or retained primary history. A full 4096² RGBA16F mip chain adds about 170.7 MiB before overhead. An additional RG16F field with mips would bring that to 256 MiB. The observed 334–366 MiB spare was a sampled whole-card figure. It does not guarantee an allocation will fit.

Test a smaller representation early. Inspect the native later-image D0 footprint, including anisotropic taps and the smallest mip levels actually needed. One option is to generate the later material first with the usual 4096² processing, retain only response levels 1 through 12 as a 2048² RGBA16F chain, then reuse scratch storage for the primary. The retained chain is about 42.7 MiB before overhead. Preserve physical extent, adjust explicit level indices and texel-dependent filtering, and verify gradient-based fetches. Generating the field directly at 2048² is a distinct approximation because the material response is nonlinear.

Use the matched full-resolution two-pass result to quantify the cost of dropping level 0, including bright filaments, distorted strips and boundaries. If needed, test the full map in a smaller viewport or streamed passes. Try the full resident version at 8K only with measured margin. If full-size storage proves safe and clearly superior, prefer correctness. If the extra generation cost dominates where the benefit is negligible, consider a continuous ramp from the primary lookback to the separate one. Omit the extra update only where the two times are identical. Check the ramp endpoints in motion. No abrupt activation or lookback jumps.
4. Verify the effect in light, on screen and in motion
Use a staged experiment. Shortlist with small diagnostics, then spend GPU time on matched samples where the decision depends on it. Band and stream the reference. Preserve the existing memory and watchdog guards.
1. Compare the original control, pivot, matched two-pass reference for the implementation, and the real candidate against the time-ordered ladder. Retain the 11 /01 states for the affordable comparisons. Include off-fit states and both the last frame and endpoint. Do not infer a win below the reference uncertainty. Halve time spacing on decisive later-image patches and at the endpoint, with spatial sampling fixed. Test the sum of tent weights at exact knots and exhausted domains. Explicitly zero inactive rungs if needed. Preserve constant-material brightness, including at seams.
2. Check the actual shader from launch direction to crossing, selected image, radius, D, held age, derivatives and filtered response. The /01 shader test supplied the CPU crossing radius in ray.w. Retain that unit test and supplement it with end-to-end measurements against independent rays. For a sparse subset, evaluate material at each contributing sample's own emission time, including the second image. The old direct check set all maps to one centre-ray age and still used the mapped shader. Separate errors from lookup, history, interpolation, resolution and sampling.
3. Produce matched normal-brightness views and fixed-gain residuals with the real candidate. Show whole-sphere and native 8K-density crops. Include a first-image control around 60 or 14, later images near 5, 2 and the end, and a D0/D1 transition. Compare sphere-wide linear flux, normalized contrast, exposure-B display RMS, high percentiles, maxima and shares above 10 diagnostic codes. Preserve native first-image detail. Report actual delivery codes only if measured with the delivery conversion.
4. Make consecutive 60 fps comparisons through the 5 r_g hold and sampling transition, at the horizon, and toward the last frame. Include at least one sequence longer than one second and both sides of each switch. Use production shutter, spatial and boundary sampling for decisive subsets. Include a longer pivot-versus-candidate run with selected dense reference windows if necessary. Verify actual sampling changes from state logs. Build the reference with consistent per-sample time and weights.
5. Keep steady-region metrics for comparison. Add edge-inclusive linear and display residuals, with per-frame flats or absolute errors near zero. Report the steady fraction, signed bias, RMS of the temporal mean, frame-difference correlation, first and second differences and worst frames separately. The /01 horizon steady mask retained about 27% of disk pixels. A small signed mean can coexist with large persistent local errors. The old clips reused one projected sky and omitted glare. Refresh the projected sky at each event for display comparisons and use full surrounds or a validated guard band. Label diagnostic shortcuts.
6. Show that disabled mode, coverage, physical intensity factors, sample clocks and first-image-only regions stay invariant where expected. Check the selector with an identical-age null test, resumability after an intervening frame, and use outside the fitted camera’s domain. Reject or clearly delimit incompatible settings.
5. Choose, document and stop
Benchmark matched actual stored frames of I8, pivot and viable candidates in separate sequential processes at 7680 × 3840, including initialization, the two sides of 5, horizon and near-end. Reuse /01's poses where possible. Separate warm completed frame time with readback, CPU submission, synchronized stage timing, and the new field generation and copy cost. Repeat noisy timings. Sample whole-card memory more frequently around allocations, record allocation estimates, process and system commit, and watch for paging or stalls. Report measured peaks and conservative headroom separately from projected film hours. Never weaken a guard to make the configuration pass.

Recommend the separate map only if the benefit survives reference refinement and real shutter and boundary tests, improves relevant visible details, preserves the primary image, and fits repeatably with defensible headroom and time cost. Otherwise retain pivot and explain the limiting evidence. If variants are visually indistinguishable, report that alongside any scientific gain. No automatic promotion.

Run the project's CPU and GL regression protocol on the final code, including all freezes and actual study entry points. The prior conventional GL suite reached the system commit limit. Start with adequate headroom and run suites sequentially. If the monolithic process is unsafe, preserve the guards, use process-isolated tests, report exact coverage and any unrun conventional checks. Keep failed attempts, logs and exit codes. Recheck affected evidence after changes. Do not refresh old expected outputs to force success.

Deliver docs/SCIENCE-01-02.md and renders/refinements/SCIENCE-01/02/independent-review.zip with an identical report, index, actual revision, settings and manifests, reproducible code or cleanly applicable patch, corrected /01 tables, raw numerical summaries, matched stills and clips, performance, memory and tests. Preserve large working arrays locally. Include a small lossless numerical crop with the matched masks, flat, reference and methods so the reviewer can recompute at least one horizon result without the engine. Verify unique paths, CRCs, report identity, patch against the recorded base and hashes of the files that ran. Update the project status and decisions.

Stop for independent review. Keep the remaining I9 questions visible, including thickness and occultation, C200 versus O563, spectrum, morphology, absolute brightness, sky gain and interior interpretation. Preserve I10 convergence work and I11 headset and delivery work. No new preset, default change, production render, master deletion, publication or upload.
```

## 2026-12-17 · SCIENCE-01 / 03 — Keep the older inner disk and stop making each field twice

- **Received:** 2026-12-17, pasted into the Claude Code session with `SCIENCE-01-02-checks.zip` (the reviewer's checks, kept local); work on branch `science-01-iteration-03` from `d145a22` (the completed SCIENCE-01/02).
- **Status:** delivered on 2026-12-18; technical pass on review (2026-12-18) for fresh renders of the tested C200 configuration; corrections carried into SCIENCE-01/04. See [SCIENCE-01-03.md](docs/SCIENCE-01-03.md).

```text
Cosmic Engine · SCIENCE-01/03
Can we keep the older inner disk and stop making each field twice?
Continue on the local Windows machine from the completed SCIENCE-01/02 tree. This task is self-contained. No reviewer files are required. Read the project rules, current state, decision log, PHYSICS, /02 report and relevant JOURNEY and TEMPORAL sections. Follow the existing branch and checkpoint convention. Record the actual starting revision, dirty files, platform, GPU and driver. Preserve unrelated work, all evidence and masters. The revision 1912740 is the parent of /02. Do not reset to it.
Decision
Accept the compact `disk_delay="later"` as the opt-in I9 scientific benchmark and preferred emission-time choice for a future I9 preset. Keep `pivot` intact as the fallback. Keep I8 closed and I9 open. Make no new preset. Leave the defaults, journey, materials, delay fits, switch radii and presentation alone.
In /02 the inner second image at production sampling went from 0.797 to 0.154 at 5 r_g, 0.626 to 0.112 at the horizon and 0.394 to 0.138 on the last frame, in units of reference contrast spread. The independent 96 × 96 horizon check reproduced 0.646506 → 0.080569 for one shutter instant, with all 36,864 subray orders matching at two integration step sizes. The actual whole-disk benefit is smaller. There is no reason to carry the full-resolution second map.
The open practical question is cost. /02 projects 224.0 h for compact versus 211.2 h for pivot. Can we recover that difference and improve memory headroom while keeping every sampled ray, material time and delivered pixel identical to the existing compact path? A verified negative result is useful. Test exact reuse first. Defer the proposed one-map-per-shutter approximation and all changes to the science model.
1. Freeze the control and qualify the evidence

* Follow the /02 freeze pattern before touching engine code. Resolve the actual I8-DEV preset with only disk_delay set to later. Record 7680 × 3840 and 2048 × 1024 digests, scene arguments, camera and events, source and shader hashes, lookbacks, active map status, linear and final output hashes on representative stored frames. Preserve the nine earlier freezes, including I8-DEV 4a4cbab99b62a68f and I8-DEV + pivot c8be4a441dda27e5 at 8K. The /02 study manifest carries the I7-DEV name. Diff every resolved field, including the name, before reusing those numbers. Keep study and preset digests distinct.
* Lock Scenario B, radial E = 1, 68° inclination and 8° roll, 300 → 0.75 r_g, Schedule B, 450 s at 60 fps, 180° shutter, 2 × 2 offsets, 4/8/16 main times and 32 geometric boundary times. Keep C200 with cropped D3, seeds, opacity, clocks, spectra, sky gain 0.5, exposure B, actual resolution and output settings fixed. Frame 24,975 is the horizon at 416.25 s. Frame 26,999 at 449.983333 s is the last stored frame. The 450 s endpoint is a diagnostic only.
* Add a small correction table in /03, leaving /02 intact. In compare/linear.json, D0 6–17 order 1 changes slightly at observer radii 8, 14, 20, 30 and 40. At 30 the change in RMS/spread is −1.105e−6 with light weights and −4.419e−5 with solid angle. Trace a worst pixel or two. Separate truly pure primary contributions from partial/filter footprints, overlap and numerical differences. Quantify any leakage without changing the benchmark. Test direct image differences as well as the difference between two error scores.
* Distinguish the fitted second-image median from the applied smoothstep in log radius. The fit is about 89.001 M at 45 r_g and the applied value about 70.804 M. Check the continuous rate of the actual material time, 1 + sqrt(2/r) dD_l/dr, and the reused fields separately. A numerical grid suggests a positive minimum near 0.959 at 40 r_g. Verify both 60 and 30 joins. Label the horizon's 24.79% as ring-mean order 2 and 25.30% as pivot material order 2, of which 19.47 percentage points come from D0. Measure later shares if quoting them for later. Specify the captured-order denominator and recombination residual.

2. Test the scheduling change in isolation
Inspect cosmic_engine/offline.py, especially render, _field, _set_camera, _refine_setup, _refine and _scene_pass. In the current stratum path the boundary loop revisits exactly the main field times in order after the main loop has finished. The geometric flag uses the actual shifted shutter endpoints, fixed camera basis, critical angle, band and image dimensions. It can be computed before the first scene draw. Check both premises by instrumenting the live path.
Add an explicit opt-in experiment with the original separate path as the default. Keep the experiment narrow, covering the supported I8-DEV journey, compact later, geometric equirectangular flag, exact main field reuse, stratum boundary fields, 32 total boundary times and compatible single-pass lens mode. Preserve all other paths, including range/hybrid, exact boundary fields, unsupported cameras and O563 restrictions. Reject unsupported explicit combinations clearly. Do not silently label a fallback as an optimized result. Preserve old digests when off. Include actual scheduling and buffer choices in new manifests and caches.
First retain the separate accumulators and composite, to isolate field reuse.

1. Allocate all resources before texture bindings. Keep exposure_times, frame shifts, orbit table preparation, sub-time formula and offset order identical. Compute the existing geometric flag and depth once. Compare flag bytes directly to the control.
2. For n main times let m = 32 // n. At each k set the base camera, generate the very same field set for times[k], bind it and render all four main offsets to the base accumulator. Keep the full scene draw, derivative footprints, bands, synchronizations and watchdog protections.
3. Before overwriting that field set, process sub-times i = k*m through (k+1)*m − 1 in original order. At each i set the sub-time camera, observer, sky, animation and orbit state. Rebind flow and delay with that sub-time's proper_time so the residual rotation is correct. Keep all parent field contents and generation timestamps, including D1–D3 and compact D0. Audit whether camera setup, texture rebinding, the ramp or profile hooks trigger an unintended update. Do not substitute the parent camera or advance the maps. Draw the original four offsets under the mask with the original boundary weights.
4. Preserve the per-pixel addition order, precision, scene_scale reversal and final readback. Restore the unmasked scene, depth, blend, framebuffer and bindings between passes and on failure. Confirm the next frame and a restarted renderer agree. Retain meaningful timings and flag metadata. Test for stale results when crossing 60 in either order.
5. Count actual material generations, compact copies, cache hits and bindings separately. A warm active frame with 16 distinct parent times should usually go from 32 compact generations to 16, with all 4 × (16 + 32) scene samples retained. At 4 and 8 times check the corresponding counts, including off and partially active shutters. Explain exceptions. Do not infer wall time saved from call counts.

3. Test a single accumulation buffer
The geometric mask is binary and each pixel ultimately selects exactly one stream. The current refined and composite RGBA32F targets each use 450 MiB at 7680 × 3840. Avoiding both could remove 900 MiB of logical allocation. Establish their actual formats and lifetime before claiming any saving.

* Try a framebuffer attaching the existing accum texture and the existing mask depth. Clear accum once through its color-only framebuffer before writing depth. Flagged depth is 1 and other depth is 0. If the copy triangle's fragment depth is 0.5, GL_GREATER routes the main copy to unflagged pixels and GL_LESS routes the boundary draw and copy to flagged pixels. Confirm depth and state on this backend. Keep main scene shading unmasked. Disable depth writes per framebuffer after the flag draw. Use ONE, ONE and the original weights. Never read from a texture while rendering to it. Keep the normal downstream accum handle. Avoid creating the old targets via lazy setup. Release all shared resources correctly.
* An independent surfaceless Mesa test of the /02 geometric, copy and composite shaders with synthetic RGBA32F inputs matched 2,359,296 float channels bit for bit over 18 cases. This demonstrates the routing idea only. Verify the real engine on the RTX 3050, especially texture state, edge derivatives and any restored depth settings.
* Compare separate, schedule-only and combined modes. If practical include buffer-only to isolate memory effects. Test empty, full, thin and moving masks and a high dynamic range pattern cheaply. Preserve a useful exact partial success if the combined mode fails. Never weaken precision, reduce samples or change references to pass.

4. Verify correctness before measuring speed
Use small controlled tests first. Then compare the actual resolved reference and each viable mode on identical frames. Exercise real entry points, fresh processes and warm caches, reverse order, repeated frames and resume. Cover the first and last shifted shutters, a far frame, both sides of 60 and 30, an active middle frame, frames immediately before and after the switches at 19,813 and 19,873, the 5 r_g hold near 19,933 and the horizon. Derive and report actual bracket frames from the renderer. Use short contiguous 2K windows for transitions. Avoid using only pairs wholly after a switch.
Require bitwise equality on the same GPU and driver against the original compact path for the flag, finite full scene-linear result before post, and final output at its configured precision. Compare aligned parents, generated lookbacks, shader bindings, sub-time residuals and per-pixel sample counts. Include representative full 8K checks spanning 4, 8 and 16 times with the final code. Stream or hash results sequentially to stay within memory limits. Localize any mismatch by stage, position, mask and maximum difference. Do not promote a differing candidate as exact. Preserve failures. Do not rerun delay ladders merely to prove equality. Use fresh cache keys including method, source, shaders, full settings, event, scheduling and precision. Verify cold/warm reads and stale-cache rejection.
5. Decide and stop
Benchmark matched full 8K stored frames in separate sequential processes. Use /02's timing poses for comparability, including the near end, plus a real 8-sample state. Compare original later and the best exact candidate, with pivot as the cost control. Include warm-up and repeated complete frames with readback, median and range, initialization, and separately synchronized stage profiles. Record raw frame timings. Show rendering and all-stage estimates with explicit frame counts, interpolation and uncertainty. A stage timer or a saved field generation is insufficient evidence of throughput.
Measure logical allocations and observed residency separately. Log starting driver availability, high-frequency whole-card usage around allocations, process and system commit, driver evictions, stalls and paging. Repeat matched runs in different orders. /02 saw 3903.4 MiB vs 3893.1 for pivot and different starting availability. A small eviction count alone cannot establish safety. Preserve memory, timeout and GPU guards. Prefer isolated processes when commit is tight. Run the project's final CPU and GL regression protocol, old and new freezes and actual new study paths. Use the conventional monolithic suite only with adequate headroom. Preserve logs, exit codes and explicit coverage of anything skipped. Never refresh a prior golden to force success.
Deliver docs/SCIENCE-01-03.md and renders/refinements/SCIENCE-01/03/independent-review.zip. Include the identical report and index, original revision and working state, reproducible source or a patch verified on the recorded base, source hashes before and after tests, complete configs, manifests, matched per-frame hashes, timing and memory data, tests and small representative images or difference crops. Verify unique paths, CRCs and report identity. Update project state and decisions. Keep large working files local.
Recommend the fastest proven exact path with defensible headroom or retain the original. Keep it opt-in pending independent review. Report how much of the projected 12.8 h premium remains. Then stop. The next science question is thickness and occultation, including a fair C200/O563 comparison with compatible controls. Keep first-image age, thermal and spectral assumptions, morphology, absolute brightness, sky gain and interior interpretation open. Preserve I10 convergence and I11 headset and delivery work. No master render, deletion, publication or external upload.

Check the file just pasted in the repo: SCIENCE-01-02-checks.zip
```

## 2026-12-18 · SCIENCE-01 / 04 — How much sky and disk does a finite emitting surface hide?

- **Received:** 2026-12-18, in `science04.zip` (kept local, untracked) with the independent review of SCIENCE-01/03 and its checks; work on branch `science-01-iteration-04` from `0ea47db` (the completed SCIENCE-01/03).
- **Status:** delivered on 2026-12-18; reviewed 2026-12-18: cropped C200 kept, extent comparison and the checkpoint 1 fixes accepted in their tested scope; emitting surface and interior interpretation left open; corrections carried into SCIENCE-01/05. See [SCIENCE-01-04.md](docs/SCIENCE-01-04.md).

```text
# Cosmic Engine · SCIENCE-01/04
## How much sky and disk does a finite emitting surface hide?

Continue from the completed SCIENCE-01/03 checkout on the local Windows machine. This brief is self-contained. Read the repository guidance, requirements, latest status and decisions, PHYSICS, the SCIENCE-01 reports, and relevant JOURNEY-01/03–04 and TEMPORAL sections. Follow the existing branch and checkpoint practice. Record the real starting commit, dirty state, Python, OS, GL renderer and driver. d145a22 is the parent of /03. Do not reset to it. Preserve unrelated work, evidence, freezes, presets and masters.

**Review outcome.** /03 passes for fresh renders of the tested C200 configuration. Keep I8 closed and I9 open. The opt-in working combination is I8-DEV plus `disk_delay="later"`, `boundary_schedule="fused"`, `boundary_buffers="shared"`. Its 8K digest is `65a8995d90f64873`. Keep compact separate `a9f550a50c76558c`, pivot `c8be4a441dda27e5` and I8-DEV `4a4cbab99b62a68f` unchanged. Keep all ten freezes and the /03 evidence. No preset or production decision.

The question is whether the deliberate 200 r_g truncation or the zero-height approximation materially misrepresents what a falling viewer sees. Separate the effects of radial extent, height, opacity, lighting and presentation. Deliver a decision with evidence. Avoid making a new production shader a prerequisite for answering the question.

### 1. Establish a trustworthy comparison

Before touching the engine, freeze the resolved combined control alongside the previous ones. Include source and shader hashes, settings, camera, clock, sample times, active map state, linear RGBA32F, flag and final RGB16 hashes. Cover 4/8/16 samples at 2K and representative 8K stored frames including 19,812, 19,813 and 24,975. Compare against /03 before recording any new reference. Preserve the direct separate control. A mismatch needs localization.

Address the review findings in a separate small checkpoint before relying on resumed research outputs. Keep historical records intact and put corrections in /04.

- The offline PNG skip in `render_segment` accepts a same-digest sidecar after yaw changes from 0° to 15°, even with an empty PNG. The stream skip accepts an empty MP4 with an old shot, matching codec, digest and range. Reproduce these cases with temporary files. Use the existing production identity and integrity machinery where practical. Cover shot pose and bounds, the exact requested frame or sequence including step, method, precision, source and shaders, resolved settings, renderer and outputs. Verify before overwriting metadata. Commit successful outputs atomically and reject corrupt, swapped or stale content. Retain configuration digests. Test valid warm reuse, mode and camera changes, partial writes, requested stills and fresh-process recovery. Scope the repair to affected paths. Keep old masters safe. Use new identity-specific study directories regardless.
- On a fresh renderer inject a failure after `sample_fbo` exists, then at or after `shared_fbo` creation. Today the first object doubles as a ready flag. Ensure rollback and safe close or deterministic disposal and clean reconstruction. Test retry against a fresh control, preserve the original failure, keep the existing warm failure tests. Do not force a real OOM or driver reset.
- Distinguish supported study fixtures from public combinations. Reject incompatible options before opening a window where possible. Test unknown schedules, unjustified sampling variants, actual O563 settings, crop, delay and true two-pass modes individually. Never silently downgrade.
- /03 timed four consecutive frames per pose and hashed only the last, giving ten distinct timed 8K matches in addition to three pre-edit freeze matches. Its max radius error 5.73e−8 is relative. The primary group uses four first crossings and mean radius in [6,17), with a light cut. The age bound is a local estimate. Correct these descriptions. Label the memory ledger as a frame-zero measurement. On activation the compact map adds about 10.67 MiB of mips beyond its 32 MiB base. Measure it live where relevant. Keep render measurements separate from projections.

### 2. Resolve the compatible controls from code

Keep the same Schwarzschild E=1 fall, scenario B, inclination 68°, roll 8°, fixed camera, 300 → 0.75 r_g, B-7.5min, 450 s at 60 fps, 180° shutter, Keplerian clock, seeds, material parameters, spectral model, exposure B, sky gain 0.5, spatial 2 × 2, main 4/8/16, 32 geometric boundary times and output transform. Keep the actual stored last frame 26,999 separate from the diagnostic endpoint at 450 s. Anchor the horizon to frame 24,975. Use the renderer's timeline and verify actual sample states. Do not reuse old isolated material layers as film states.

1. Inspect `disk_delay.defines`, `disk_domains.outer_smooth`, crop validation, texture units, lens mode selection and the shader. /02's actual O563 refusal names `disk_outer_smooth`. A nonzero D3 crop also conflicts with the smooth extension. The old O563 overrides do not change `lens_disk`. Verify actual pass count with `disk_two_pass` and a live trace. Do not assume O563 needs a two-pass lens. Check that the 400–486 material transition is independent of the 463–563 coverage taper.
2. First compare C200 cropped against C200 uncropped at identical parent texture resolution. Then compare uncropped C200 and O563 at the same resolution. O563 means `disk_extent=563`, `disk_outer_smooth="400,486"`, `disk_outer_ramp=100`, `disk_domain_crop=""`. Include an intermediate 400 extent or a coverage-only extension to separate the lost sky from new outer emission. Use a common lens, sampling and timing path. Check for shared-region changes introduced by the extent-dependent profile table, response normalization, D3 filtering and visibility.
3. Use geometry and steady ring means first. If necessary, compare **both** sides with delay disabled and the same separate path, clearly labelling the control. Bridge from that C200 to the working C200. Quantify timing and sampling confounds. Do not compare delayed C200 directly with global-time O563 as if only extent changed. Enable a new delayed extension only when required and validated. Inspect generator history, D3 validity, held lookbacks, texture units, filter support and outer mean initialization. Do not simply delete a guard. If native full D3 is unsafe, measure matched lower-resolution controls and a convergence bridge. Retain existing guardrails.
4. Provide a table of resolved changes and measured eligibility for each pair. Keep resolution and crop changes out of any physical difference attributed to extent.

### 3. Independent geometry first

Build a float64 reference for backward rays using the established infalling tetrad and null orbits. Check static geometry, capture versus escape, turning orbits, first visible surface and later visible crossings. Validate thin disk results against existing reference and actual shader masks. Use solid-angle weights throughout. Separate a ray's geometric support, opacity-weighted cover, loss of unobscured sky, replacement of another disk image and lost sky luminance. The last two can differ substantially from geometric area.

An independent check uses u = 1/r, u'' = 3u² − u in orbital angle, local launch polar angle α from the outward radial, u(0) = 1/R and u'(0) = −(cos α + √(2/R))/(R sin α). Plane crossing phases are atan2(cos i, −sin i cos ψ) + kπ, with screen azimuth measured from the projected disk normal. Integrate the full sphere with a sharp inner radius 6. For a point-ray opacity control take smoothstep(0,1,(outer−r)/width), widths 1.8 and 100, composited in crossing order. Below are fractions of the entire local sphere from an independent 8192 × 8192 midpoint quadrature. Confirm convergence and explain discrepancies against these point-ray models before comparing filtered pixels. No extra files are needed.

| Observer | Smooth C200 | Smooth O563 | Sharp C200 | Sharp O563 |
|---:|---:|---:|---:|---:|
| 300 | 0.053388 | 0.347387 | 0.054053 | 0.365058 |
| 150 | 0.274498 | 0.423801 | 0.276011 | 0.429807 |
| 60 | 0.413249 | 0.453599 | 0.413573 | 0.455756 |
| 14 | 0.436681 | 0.445864 | 0.436750 | 0.446387 |

At 300 the added cover is 29.40 percentage points with the assumed tapers and 31.10 with sharp edges. This is not a claim that 29.40% of sky light disappears. Diagnose the historical JOURNEY figures by identifying the original estimator, sample grid, footprint and edge definition.

### 4. Test finite height as an independent variable

- Derive a defensible range from the project's scenario B disk assumptions and primary sources. Cite sources and state uncertainties. Separate pressure scale height H, effective photospheric height, the optical depth assumption and any artistic sensitivity cases. The old 0.03 feature-scale example, a local flux bound and the steady disk estimates are distinct. Do not assume H is the emitting surface or that the self-gravity estimate of 563 r_g is an observed edge.
- Define the coordinate convention explicitly. For example use cylindrical coordinates ρ = r sin θ and z = r cos θ about the disk normal and surfaces z = ±Z(ρ). State how the radial support, rims, taper and inner hole are treated. Distinguish a change in photospheric location from added absorption. Do not silently emit from a vertical wall.
- Test zero height and a physically motivated bracket for both extents. Separate changes due to height alone, extent alone and their interaction. Solve for the first valid surface along the curved ray, including grazing entry, tangencies, repeated crossings, both faces, rims, capture and near-critical rays. Preserve occultation ordering. Use the thin limit, independent root checks, tightened integration and angular sampling to quantify convergence. Report unresolved solid angle and error relative to the measured effect. Keep plane-crossing counts distinct from surface encounters.
- Use visibility-only or steady sources first. If height changes a meaningful region, make diagnostic images with documented assumptions for emission, surface normals, limb law, orbital motion, shifts and delay. A geometry-only mask cannot establish exact surface photometry. Keep the zero-height control and the current production science path intact.

### 5. Decide using what reaches the viewer

Survey the opening, crossing the outer region, 150, 60, 30, 14, 8, 5, 3, horizon, interior and last frame. Refine where the largest differences or visibility changes occur. Distinguish whole-sphere totals from forward, rear, lateral, pole and freely viewed rectilinear crops. Report sky solid angle and luminance, order-resolved direct and later disk light, occultation of the inner or far side, critical-region behaviour and sensitivity to ramp and resolution. Weight the journey by actual frame duration. Give matched linear-light, absolute display-code and perceptual comparisons at fixed presentation. Include representative native crops, readable masks, difference scales and short aligned sequences around changes. Check for seam, poles, shimmer and popping. Keep diagnostic and creative exposure separate.

Use compact surveys and selected 8K confirmations where safe. Record actual resource use, driver availability, evictions, process/system commit, effective sampling cadence and allocation marks. Keep watchdog synchronization and memory stops. Use isolated GL test processes on this 4 GB laptop. Run CPU and isolated GL regressions, prior and new freezes and the actual study entry points on final sources. Only attempt monolithic GL with demonstrated headroom. Preserve failures, skipped coverage and exit codes. No weakening references.

Recommend which approximation to retain, explicitly disclose or pursue further. Distinguish the physically supported result from a creative preference. If the main uncertainty is still greater than the effect, identify the experiment that would resolve it. Keep first-image age, thermodynamics and spectra, morphology, absolute brightness, sky gain and interior interpretation open. I10 remains convergence and I11 remains headset and delivery.

Update the project status, decisions and relevant documentation. Deliver `docs/SCIENCE-01-04.md` and `renders/refinements/SCIENCE-01/04/independent-review.zip` with identical report, short index, reproducible patch against the recorded base, added or changed sources and tests, resolved controls, raw compact evidence, sampling conventions, representative images, logs, hashes and source verification. Include a small machine-readable trajectory or exact timeline implementation so an independent reviewer can integrate the estimates. Check paths, CRCs, report identity, patch application and source hashes. Leave large arrays local with an inventory. Stop for independent review. No default changes, master render, deletion, publication or external upload.
```

## 2026-12-18 · SCIENCE-01 / 05 — Does a raised emitting surface change the visible film enough to model?

- **Received:** 2026-12-18, in `science05.zip` (kept local, untracked; copy in `renders/refinements/SCIENCE-01/05/review-of-04/`) with the independent review of SCIENCE-01/04; to start from `science-01-iteration-04`.
- **Status:** delivered on 2026-12-18; reviewed 2026-12-19 (height matters; plane kept; scattering-depth surface the next candidate; a review patch and an RTX replay offered, no new brief). See [SCIENCE-01-05.md](docs/SCIENCE-01-05.md).

```text
# Cosmic Engine · SCIENCE-01/05
## Does a raised emitting surface change the visible film enough to model?

Continue in the local Windows repository from the completed SCIENCE-01/04 checkout. This prompt is self-contained. Read the repository guidance and requirements, status, decisions, PHYSICS, the SCIENCE-01 reports, and the relevant LIGHT, JOURNEY, RING and TEMPORAL sections. Use the project's branch and checkpoint practice. Record the actual starting commit and dirty state. `0ea47db` preceded /04 and `ced51c8` was an intermediate checkpoint. Do not reset to either. Preserve unrelated work, all eleven freezes, historical evidence, defaults, shaders, presets and masters.

**Independent decision.** I8 stays closed. I9 stays open. Cropped C200 remains the working composition. Disclose the 200 $r_g$ truncation and the extra sky at the opening. The opt-in study renderer remains I8-DEV plus `disk_delay="later"`, `boundary_schedule="fused"` and `boundary_buffers="shared"`, digest `65a8995d90f64873` at 7680 × 3840 and `a07becf9468908a2` at 2048 × 1024. Preserve separate later `a9f550a50c76558c`, pivot `c8be4a441dda27e5` and I8-DEV `4a4cbab99b62a68f` at native size. Keep the original separate path as a control. No production surface implementation or preset decision in this iteration.

**Main deliverable.** Make a reproducible, independent visible-band comparison of the thin disk and plausible raised photospheres through the last stored frame. Provide actual paired images at fixed presentation. Decide whether to retain the plane with a quantified error, pursue a supported surface model, or resolve a specific dominant uncertainty first. A table of intersections or changes in local flux alone cannot answer this.

### 1. Close the small /04 corrections separately

Preserve /04 raw results. Put corrections in the new report and update current scientific and project summaries. Work from the original records. Keep these tasks separate from the main experiment.

- `science04_height.cover` used the first inside sample and an adjacent-sample rim guess. The stated bisection is absent. Across the supplied 512/129 and 1024/257 files the largest difference in absolute sharp cover is 0.0005683 at 5, C200, 4H. The maximum change in the added cover is 0.0002168 at 3, C200, 7H. The steady proxy differences still support investigating height. At 30 and 7H the share whose first radius moves by more than 20% is 4.73% for C200 and 6.76% for O563. Report interactions per metric.
- `science04_summary` interpolates in log observer radius at the 27,000 stored frames. The height survey was clamped below 3 for 3,976 frames. Distinguish time means of fractional changes from ratios of time-integrated quantities. O563 gives −9.92% sky and −1.55% total under the first definition, approximately −2.80% and −0.33% under the second when absolute quantities are separately interpolated. The threshold area of 2.010% reproduces. Opening disk light added offsets about 49.8% of the sky light lost. Use C200c as the crop denominator. The 1.774% S563 result compares C200u to S563. Compute a direct O563 versus S563 comparison from existing cached layers, verifying their hashes first. C400 has its own taper and emission. Keep the explicit delay guard against `disk_outer_smooth` even with crop removed. O563 is single-pass.
- The archived native previews are the high bytes of locally saved RGB16 crops. Recompute the original-window statistics from those arrays, verifying the inventory. Supply lossless 16-bit crops or compressed arrays with pixel format and hashes. The scale from 2048 × 1024 to 7680 × 3840 is 3.75 on each axis. Store normalized angular bounds and the exact pixel rectangles. A 160 × 120 window maps to 600 × 450. Label old windows as examples. Use the corrected mapping for new work. No rerender just to replace an illustration. All C200c/C200u full-frame hashes differ despite small crop errors. Qualify the 2K threshold result and the 8K evidence separately.
- Correct the interior explanation. $E=1+\sqrt{2/R}\cos\alpha$ is normalized conserved Killing energy. A future photon has positive local frequency $-p\cdot u$. Our disk and sky are external sources on one side. Nonpositive-E directions cannot fetch those sources. Some positive-E directions also fail to reach them. At $R=0.75$ the zero-E boundary is 127.761° from outward, while the renderer's critical angle is 122.538°. The corresponding inward spherical caps cover 19.381% and 23.107%. At the last stored radius they are 127.772° and 122.545°. Test the distinction with a 125° ray, the analytic mask and an unfiltered trace. Keep the dark source boundary, state which emitters are omitted and avoid general claims about all collapse geometries. See [Riazuelo](https://arxiv.org/abs/1511.06025), [Hamilton](https://arxiv.org/abs/1611.05524) and [Grib & Pavlov](https://arxiv.org/abs/2206.13961).

Use a small engineering checkpoint for the remaining resume edge cases. Test in temporary directories with controlled doubles. Keep the passing fresh-setup and recovery cases.

1. Validate supplied renderer config and any required renderer constraint identically before warm reuse and cold work, both paths. The current warm stream skips three frames with a same-name renderer carrying a different config. Both paths accept a supplied device A with `require_renderer="device B"`. Define the warm policy when no live renderer is supplied and preserve valid documented reuse.
2. Check the types and required fields of sidecars, stream records, per-output records and file maps before accessing them. Test `[]` as a sidecar and `"files": 123` in an otherwise valid record. Empty outputs must fail before successful metadata publication, even when an encoder reports success. Enforce positive size on reuse too. Hash large files incrementally.
3. Make encoder construction exception safe. If encoder two fails, abort encoder one and close the owned renderer. Preserve the primary exception. Test a failed second close, partial output and safe recovery. Be precise about per-file renames, manifest integrity and rollback. Protect existing good outputs. Use identity-specific study folders. Avoid unrelated export refactoring.

### 2. Define a fair surface comparison

Keep scenario B, $M=10^9 M_\odot$, $L/L_{\rm Edd}=0.03$, viscosity parameter 0.1, zero torque at 6, Schwarzschild E=1 radial infall, inclination 68°, roll 8°, fixed camera, schedule B-7.5min, 300 → 0.75 $r_g$, 60 fps for 450 seconds, 180° shutter, Keplerian clock, the same sky, gain 0.5, spectral choices, exposure B and output transform. Preserve 2 × 2 spatial samples, main 4/8/16 and 32 geometric times for production comparisons. Use simpler instantaneous point rays for an explicitly separate reference. Bridge sampling before attributing a display difference to height.

- Recompute scenario B's H table from the existing model and compare with the /04 SHA and values. Document coordinate radius, vertical coordinate, proper thickness, pressure scale height, one-sided optical depth and effective emitting surface. Distinguish scattering, absorption and thermalization. Where the disk model permits it, infer a radius-dependent sensitivity from its own optical depths and state the atmospheric assumptions. Use primary sources. The Gaussian example $z/H=\sqrt 2\,\mathrm{erfc}^{-1}(1/\tau_0)$ gives 3.29–3.89 for $\tau_0=10^3$–$10^4$. The approximately 7H photosphere in [Hirose, Krolik & Stone](https://arxiv.org/abs/astro-ph/0510741) is from a local gas-pressure-dominated patch. Neither value is a measurement of this disk.
- Retain the comparison family $z=\pm kH(\rho)$, $\rho=r\sin\theta,\ z=r\cos\theta$, $6\le\rho\le200$, $k=0,1,4,7$. Treat 4H as a sensitivity example and 7H as a stress case. Document any different physical model alongside it. Use sharp support first. A ray entering through the outer rim is absorbed with zero emission in this control. Include both faces, the inner hole and the thin limit. Then separate opacity from height using the accepted radial taper, including the fate of partially transmitted rays. Do not silently turn the rim into a lamp. Include selected O563 checks of interaction at the opening, 30, 14 and late in the fall, using compatible common settings.
- Use a float64 event solver with continuous signed distances, bracket refinement and an independent check. Detect narrow intervals even when the plane crossing lies beyond an edge or beyond escape. Check tangencies, radial extrema, near-ISCO behaviour, rim-first hits, repeated entries, both faces, polar rays, capture, interior launches and the critical curve. Search the full path for the first valid surface event. Verify that its normal faces the photon and distinguish a change of face or image from a radius change. Treat plane-crossing order and surface entry count separately.
- For a backward orbit with $u=1/r$, $u''=3u^2-u$, $u'(0)=-(\cos\alpha+\sqrt{2/R})/(R\sin\alpha)$, the phase measured from the observer gives $z/r=\cos i\cos\phi+\sin i\cos\psi\sin\phi$. Use this as one check. Compare against an alternative numerical method or parameterization. Vary orbit accuracy, root tolerances, angular grids and radial interpolation independently. Track residuals, missed-bracket tests, unresolved solid angle **and its potential light**. At $R\le3$, sample the escape-cone boundary densely. One quadrature uses $\alpha=\alpha_c(1-x^3)$, $0<x<1$, with the full solid-angle Jacobian and the full sphere denominator. Uniform polar sampling can miss a large fraction of the transferred light even when geometric coverage looks converged.

### 3. Test radiative transfer before adding texture

Build up the same thin and raised models in matched stages. Keep each stage's evidence. Use the existing Page–Thorne local ring flux, with documented inner limit. Start with the unshifted first-surface proxy, then isotropic bolometric transfer, then add limb dependence, then visible-band spectral transfer, sky, exposure, glare and display. Keep texture and motion out until this sequence is understood.

- Normalize the photon to unit frequency in the falling camera. Use $g=(-p\cdot u_{\rm obs})/(-p\cdot u_{\rm em})$ and $\mu=(p\cdot n)/(-p\cdot u_{\rm em})$, with future-directed photon momentum from emitter to observer and outward unit surface normal in the emitting frame. Compute the metric-normalized surface gradient, project if required, and check the signs, normalization and orthogonality. Investigate invalid samples instead of hiding them with clamps.
- One reference uses circular supported rotation, $\Omega=\rho^{-3/2}$, $g=\sqrt{1-2/r-\rho^2\Omega^2}/(E-\Omega L_z)$. Verify the equatorial limit. Justify the off-plane prescription, check timelikeness and test a plausible alternative. State how local flux per face and annular power change with surface area. Compare fixed local flux with an annular-power-preserving sensitivity when it matters. Avoid counting projected area twice.
- Compare $g^4 F/\pi$ with the same expression times $(1+2.06\mu)/(1+2\times2.06/3)$. In frequency-specific transport use $I_{\nu,\rm obs}=g^3 I_{\nu,\rm em}(\nu_{\rm obs}/g)$. Check blackbody temperature scaling and the bolometric integral. See [Gralla, Holz & Wald, equations 10–11](https://arxiv.org/abs/1906.00873). Reproduce the project's visible-band colour integration and document the working colour space and transfer functions. Establish agreement against a thin, steady, like-for-like reference before comparing with the evolving production image.
- Evaluate travel time to the actual surface, including both faces, in the project's clock convention with a horizon-regular formulation. Verify against the earlier thin-delay reference. A stationary axisymmetric source must be invariant to a time shift. On selected dynamic pairs use the same seeds, ring means, material, frequency model and shutter times. Separate movement of the hit, change of frequency, change of emission time and approximation error in the production delay model. A plane-trained compact delay fit needs independent validation on a raised surface. Do not bypass guards.

**Independent checks for C200 at 4H versus the plane.** These are approximate point-ray sphere integrals with sharp edges, first opaque contact, non-emitting rim, the supplied piecewise-linear H table, fixed local flux, cylindrical rotation and the normalized limb law above. Resolve disagreements on scientific grounds. These values are not targets to tune to.

| Observer $r_g$ | Extra cover, points | Unshifted proxy | Shifted isotropic | Shifted with limb law |
|---|---:|---:|---:|---:|
| 60 | 0.65 | +0.36% | +0.16% | −0.61% |
| 30 | 0.63 | +2.89% | +2.14% | +0.95% |
| 14 | 0.62 | +7.20% | +5.27% | +4.52% |
| 8 | 0.62 | +8.48% | +5.58% | +7.20% |
| 5 | 0.63 | +10.88% | +8.30% | +12.77% |
| 3 | 0.64 | +19.82% | +10.17% | +14.88% |
| 2 | 0.82 | +30.47% | +10.67% | +15.36% |
| 1.25 | 1.09 | +48.36% | +11.11% | +15.90% |
| Last stored | 1.59 | +92.02% | +11.54% | +16.46% |

Twenty-three radii gave time means of roughly +9.68% for the 4H unshifted proxy and +5.52% for the limb-weighted bolometric model. Neither predicts a display-code area. The 7H last result was especially sensitive to angular sampling. Uniform versus critical-focused grids differed by about 4.2 percentage points in the relative limb-weighted result. Demonstrate independent convergence.

### 4. Show what survives on screen

- Use the actual timeline, including the opening, 200, 150, 60, 30, 14, 8, 5, 3, horizon, 1.25, the last stored frame and extra radii where changes are rapid. Frame 24,975 is the horizon. Frame 26,999 is at 449.983333 s and $R\simeq0.75036343$. Exactly 450 seconds and 0.75 are diagnostics. Include 19,812/19,813 and 19,872/19,873 when bridging sampling changes.
- Deliver aligned thin and raised images, including the near-hole region and interior. Supply full-sphere summaries and rectilinear views selected by angular bounds. Include absolute display differences and scales, linear-light differences, and maps of first radius, order, occultation, $g$, $\mu$ and time change for representative cases. Give readable crops of the bright side, dim side, rim, underside and critical region. Prioritize matched comparisons over big contact sheets.
- Measure sky support and Y, disk Y split by face and order, absolute and relative changes, angular displacement and changed area. Report max-channel RGB16/257 exceeding 3 and 10, perceptual lightness and a suitable colour measure, plus the six faces. Distinguish point rays from filtered radiometry and post-processing spill. Use the same presentation on both sides. Compare height and extent at common measurement stages. Include a local temporal check near the largest changes, and inspect seams and poles. State what the sampling cannot resolve.
- Integrate using the actual frame times and state the estimator, edge handling, weighting and interpolation sensitivity. Use both a mean of percentages and a ratio of integrals where helpful. Report numerical error separately from sensitivity to height, optical depth and the assumed velocity. Explain whether the main effect is a displacement, new illumination, occultation, a spectrum change or a combination.

### 5. Verify, record and stop for review

Prefer compact CPU studies and tiled diagnostic images. Use selected matched higher-resolution confirmations where safe. Respect the existing 4 GB RTX 3050 guardrails, watchdog synchronization, allocation and memory limits. Record renderer, driver, CPU, commit, resident and committed memory, card availability, evictions and effective sampling cadence. Avoid timing during other heavy work. Keep failed attempts. Do not provoke a driver reset. Run CPU and isolated GL regressions, all eleven freezes and the relevant study entry points on final sources. Only attempt a conventional monolithic GL run with demonstrated headroom. Keep skips and exit codes explicit. Check analysis scripts and their inputs against the version that produced each reported number.

Deliver `docs/SCIENCE-01-05.md` and `renders/refinements/SCIENCE-01/05/independent-review.zip`. Include an identical report, short index, base and final source manifests, reproducible patch, changed code and tests, source and input hashes, commands, exact settings, compact numerical outputs, convergence and failure evidence, camera and timeline, representative lossless images or small arrays and the scripts needed to reproduce the reported comparisons. Include enough independent ray samples to reconstruct normals, velocities, frequency shift and hit time. Verify CRCs, paths, report identity, application of the patch and agreement of source hashes after final packaging. Inventory large omitted arrays locally. Update status, decisions and relevant science documentation.

Keep first-image age, broader thermal and spectral assumptions, morphology, absolute brightness, sky gain and interior interpretation open unless the evidence resolves them directly. I10 remains convergence and I11 headset and delivery. Stop for independent review. No default or preset changes, production film render, destructive cleanup, publishing or external upload.
```

## 2026-12-19 · SCIENCE-01 / 06 — Does distributed emission through a stratified atmosphere change the result enough to replace the scattering surface?

- **Received:** 2026-12-19, as `LOCAL-CODEX.md` in `SCIENCE-01-06-Local-Codex.zip` (kept local, untracked; copy in `renders/refinements/SCIENCE-01/06/brief/`), with provisional C++ tracer, survey results, prepared display maps and the /05 review patch; to start from `science-01-iteration-05`.
- **Status:** delivered on 2026-12-19; independent review pending. See [SCIENCE-01-06.md](docs/SCIENCE-01-06.md).

```text
# Local Codex task · SCIENCE-01/06

Take over the current Cosmic Engine iteration locally. The owner has approved /06 and restored the local implementation and independent ChatGPT review workflow. Finish the iteration through the independent-review bundle. No need to wait for an intermediate design decision.

## Starting point

Read AGENTS.md, snapshots.md, requirements.md and relevant project records. Preserve unrelated work. The supplied snapshot was branch science-01-iteration-05, HEAD 0f94712c389835403dbc3cf4b92c952c4d6adb72, snapshot de887af0691c. Check for local drift. Follow repo branch and logging conventions for science-01-iteration-06. Record the /05 review and this brief. No push, production film, change to presets, master or default, or Phase 6 work. Keep the thin C200 crop and working combination 65a8995d90f64873. I8 closed, I9 open.

The /05 review supported height sensitivity. The original RTX check of four STEADY states showed the scattering surface vs plane over ten codes on 9.551%, 8.379%, 4.187% and 3.264% of the sphere at 14, 5, horizon and last respectively. The direct scattering vs 4H area was no larger than 0.387%. The last forward crop missed most of the change. Record those as previous evidence. Inspect the included /05 patch to correct face classification, terminal crossing, delay integration and duplicate film anchors in a separate reversible step. Check first whether equivalent fixes exist. Apply only one patch variant if needed, using git apply --check first. Keep the original measurements intact.

## Objective

Assess whether integrating emission along a ray through a stratified atmosphere changes the result enough to justify replacing the single scattering surface in the reference. Compare thin plane, vertical electron depth 1 and distributed emission with matched sampling. Distinguish a prescribed source from a self-consistent scattering solution. Preserve all open science questions.

## Existing work to reuse

- code/ contains the provisional C++17/OpenMP tracer, optical depth inputs, model table, generator and Python analysis. results/ contains existing survey CSVs, 60 independent ray probes and logs. No Windows build is required to read these. Use the handoff root as cwd. Regenerate the summary with Python code/summary.py REPO_ROOT. Use the project virtual environment. Check the map manifest inputs against source and data before reuse. Identify dependencies and document exact commands. The independent probes need SciPy. The supplied Linux shell commands are reproduction references. Adapt paths and binary stdout for Windows if recompiling. Do not require an entire rerun or install a compiler solely to use validated precomputed maps.
- The model uses a Gaussian scattering coefficient, proper path increment r² dφ/(g L), and a grey source proportional to (1 + 2.06 τ_vertical)/(1 + 2 × 2.06/3) times the shifted Planck spectrum. Check that its plane-parallel formal integral recovers the chosen limb law. It is a prescribed source, with a separate free-free opacity sensitivity. Audit radial boundary events, cutoff, grazing cases, dark outer rim, unresolved near-edge structure, normalization, signs and orbit convergence. Report errors honestly. The initial 21-state CPU run gave about +6.30% visible Y vs plane and +5.18% for a single scattering surface, as playback-frame means. These are provisional, never acceptance thresholds. Verify against the denser 41-state grid, ray samples, and changing step and resolution.
- send/ has a draft Python display runner and five prepared map archives. Each averages a 4096 × 2048 grid into 2048 × 1024 pixels. The script has not been run on the GPU. Inspect and test it first. Run send/replay06.py --repo REPO_ROOT --check-maps, then run without --check-maps using the repository's normal Python environment. The script needs existing renders/refinements/SCIENCE-01/05/layers/STEADY-{14rg,8rg,5rg,horizon,last}.npz. Verify hashes and resolve mismatches without overwriting /05. Confirm RTX 3050 and preserve existing 4 GB guards. Avoid regenerating scenes where layers are available. Diagnose and fix failures locally. No production shader changes.
- Verify the stored control replay and quantify the matched CPU plane vs original GPU plane separately. Check newly exposed sky, occlusion, negative luminance vs negative channels, sky-free and additive sensitivities. Compare both raised models directly and against plane. Report solid-angle RGB16/257 differences above 1, 3, 10, mean, max, regional results, and matched timing with what is included. Inspect forward and lateral views, especially at the end. Check the lossless RGB16 unpacking, results and ZIP inventory. Five display checkpoints cannot establish a film-average screen percentage. Reuse valid results, fix material problems and rerun only affected measurements.

## Finish

Integrate maintainable code and tests into the project. Recheck CPU, relevant isolated GL tests, baseline freezes and local GPU/memory diagnostics following project policy. Record measured results, assumptions, errors, limits, any unavailable checks, and rollback in docs/SCIENCE-01-06.md and refresh project records. Preserve earlier checkpoints. Package renders/refinements/SCIENCE-01/06/independent-review.zip containing the same report, short index, final code or verifiable diff, hashes, commands, tests and logs, compact CPU and GPU evidence and representative matched views including side views. Verify CRCs and report identity. Keep large raw files local and list their hashes. Return the two exact local paths and a short status. Stop before /07, deployment or production changes.
```

## 2026-12-19 · SCIENCE-01 / 07 — Is the single scattering surface robust when the atmospheric source changes?

- **Received:** 2026-12-19, as `SCIENCE-01-07-Codex.md` in the repository root (kept local, untracked; copy in `renders/refinements/SCIENCE-01/07/brief/`); includes the independent review of /06. To branch from the completed /06 tip (`d74a7ab`).
- **Status:** delivered on 2026-12-19; reviewed (accepted within the tested source family; interpretation corrections carried into /08, see the /08 brief). See [SCIENCE-01-07.md](docs/SCIENCE-01-07.md).

```text
# Cosmic Engine · SCIENCE-01/07 · Local Codex task

Proceed through implementation, local validation, reporting and independent-review packaging. Work locally on the existing branch history. Follow AGENTS.md, read snapshots.md with requirements.md, log this prompt verbatim, and check status, decisions, physics and benchmarks. Preserve unrelated changes. Record the /06 review and branch from its current completed tip for /07. Keep the thin cropped C200 control and working combination 65a8995d90f64873. I8 closed, I9 open. No preset, shader, default, master, Phase 6, production render, external upload or push.

## Independent review of /06

Accept the stationary matched comparison for the prescribed source. Keep vertical electron depth one as the candidate reference surface. Retain distributed emission as a sensitivity case. There is no established upper bound on other source functions.

- Reintegrating the main 21-state CSV over 27,000 frames gives +6.30453% volume vs plane, +5.17905% surface vs plane and +1.00468% volume vs surface. The last number is an average of direct ratios. The dense 41-state value is +1.00275%. The six disjoint cube-face summaries reconstruct all 45 matched display threshold fractions. The 100° forward window overlaps the cube faces. Report its result separately. In the last volume–surface comparison the forward window contains about 0.00356% of the over-ten area. The downward cube face contains 46.08%.
- The reported 1.5 percentage point sensitivity compares volume with the plane at a single state. It cannot establish the uncertainty in the film-average volume vs surface gap. At the horizon the rounded source log gives direct V/E gains of +2.476% and +2.257% for slopes 2.06 and 1.5, a shift of about −0.219 points. At the end it gives −1.228% and −1.585%. Here E denotes the depth-one surface. The baseline final sign disagrees with the converged survey near +6.23%. The brightest two rays supply 76.19% of final volume light in the uniform 120-ray subset of ref800.csv. Agreement between two solvers on those rays validates their calculations at those directions, not their angular integral. Distinguish the 120 uniform and 40 targeted rays at each state.
- Preserve /06 raw evidence. Add a correction record. The C++ free-free switch modifies both the extinction coefficient and the vertical depth entering the source. Recheck the report’s extinction-only wording. Clarify the surface fallback when the midplane depth is below one. Distinguish negative channels of positive luminance from nonpositive luminance in I6. Check how the 0.05-point convergence claim was calculated. Use consistent signed percentage points and name the estimator and exact grid behind each headline.

## Question for /07

Is the decision to retain a single scattering surface robust when the atmospheric source changes, especially near and inside the horizon? Separate angular sampling, numerical transfer error and genuine model sensitivity. This is a reference-only investigation. Avoid unrelated features.

### 1. Resolve the discrepancy efficiently

Reproduce the 120-ray subsets from the original inputs. Tabulate the direct volume/surface ratios by slope and state, nonzero counts, brightest one and two shares, and effective sample count (sum of contributions squared divided by sum of squared contributions). Show which directions dominate. Check power concentration near the escape boundary and the inner and outer edges. Resolve any disagreement with the review before interpreting it.

For fixed extinction and trajectories the linear source family needs only two basis integrals. Accumulate them together in float64 for each plane, surface and volume ray. For slope b reconstruct intensity as (A + b B)/(1 + 2 b/3). On a face A is shifted intensity and B is A times the emission cosine. For volume use the attenuated shifted spectrum and that same integrand times vertical depth, with exactly the same optical-depth quadrature. The existing height or tau moments of already limb-weighted Y are not this second basis. Confirm with independent direct evaluations at 0, 1.5 and 2.06 and a held-out intermediate slope. Verify the constant plane-parallel limit and flux normalization. Keep extinction, rotation, disk flux, spectrum, support, sharp rim, and camera identical for this test. Include an extinction-only free-free check and distinguish the prior coupled variant.

### 2. Establish the answer on converged grids

Use the /06 deterministic spherical quadrature and critical-angle focusing. Compare 21 and 41 playback states at matched angular and integration settings. Vary angular resolution and line-of-sight step separately. Include convergence at the last stored frame, horizon and 5 r_g, plus offset or independently stratified angular sampling to expose missed narrow features. Use the actual camera at frame 26,999 and test convergence of paired differences. Preserve solver checks at grazing directions, the rim and the inner edge. Document unresolved residuals rather than tuning to a target. If uncertainty overlaps the effect, refine locally until the decision is supported or state the measured limitation.

For each slope report V/P−1, E/P−1 and V/E−1 by state and as both playback-frame means of direct ratios and ratios of integrated light. P is the thin plane. Use the same log-radius interpolation and 27,000 actual frames. Compute the change in V/E−1 between slopes directly on the same rays and frames. Give signed shifts in percentage points. Also report integrated absolute spatial differences, light redistributed between directions, and where the effect is concentrated. Slope zero is a stress case. A change of slope is a controlled sensitivity test and supplies no physical upper bound. Check the linear law against a flux-normalized conservative electron-scattering Milne angular benchmark on plane and surface if available. Do not claim a volume scattering solution from an emergent angular law alone.

### 3. Verify the display impact

Reuse valid /06 GPU evidence for the 2.06 case. Keep original STEADY frames, 2 × 2 matched sampling, calibrated linear light, I6 and exposure path. Produce matched 1.5 comparisons at the same five camera states with the existing 2K presentation. Validate the reconstructed 2.06 maps before relying on them. If maps need rebuilding, generate both basis fields in the same trace, tile as necessary and reuse them for all slopes. Honor the RTX 3050 4 GB safeguards, verified renderer, temperature and memory limits, and process isolation. Do not rerender the film.

Compare volume vs surface directly for each slope. Also compare the change of source within each model. Report RGB16/257 maximum-channel differences above 1, 3 and 10, mean, maximum, solid-angle and six disjoint face results, plus a separate 100° forward view. Preserve a paired spatial measure of the change in the signed volume-minus-surface residual across slopes. Compare with numerical and matched-plane discrepancies without subtracting thresholded areas as if they were pixel errors. Include the final downward view, both sides and the near-hole arc at 5 r_g. Review sky treatment, glare and negative luminance where they affect the decision. Five snapshots do not determine a whole-film display area.

### 4. Finish and return

Make an explicit recommendation on keeping the surface, using distributed transfer selectively, or requiring a stronger atmosphere reference. Separate the film-average and final interior decisions. Keep physical limitations explicit. If the source dependence is small, identify the next consequential I9 issue without starting another iteration.

Run the relevant CPU tests, process-isolated GL regression and eleven freezes on final sources. Document failures, skips, timings and device details. Update project records. Include source hashes, patch, reproducible commands, raw compact CSVs and JSON, paired quadrature diagnostics, matched views and tests. Include compact lossless RGB16 evidence for at least the last and 5 r_g volume/surface pairs at both slopes with a decoder, or exact integer per-pixel difference maps if size prevents that. Preserve larger arrays locally with hashes. Verify the archive, report identity and patch applicability.

Return the exact paths to docs/SCIENCE-01-07.md and renders/refinements/SCIENCE-01/07/independent-review.zip. Stop for independent review before /08.
```

## 2026-12-19 · SCIENCE-01 / 08 — Does the upper atmosphere require a separate interior reference?

- **Received:** 2026-12-19, as `SCIENCE-01-08-Codex.md` in the repository root (kept local, untracked; copy in `renders/refinements/SCIENCE-01/08/brief/`); includes the independent review of /07. To start from the completed /07 tip (`0b6dade`).
- **Status:** delivered on 2026-12-20; accepted by independent review for the tested atmosphere family and the reference decision (recorded with /09; corrections in [SCIENCE-01-08-corrections.md](docs/SCIENCE-01-08-corrections.md)). See [SCIENCE-01-08.md](docs/SCIENCE-01-08.md).

```text
# Cosmic Engine · SCIENCE-01/08 · Does the upper atmosphere require a separate interior reference?

Run this iteration locally through implementation, evidence, regression, and independent-review packaging. Follow the repository’s AGENTS.md, requirements.md, snapshots.md and relevant project records. Log this brief verbatim. Inspect the worktree, preserve unrelated work and start from the completed /07 tip following repo conventions. Record /06 as reviewed with the supplied corrections and /07 as reviewed below. Keep production on the thin C200 plane and working combination 65a8995d90f64873. The depth-one surface is the candidate science reference. I8 closed, I9 open. No default, preset, production shader, master, Phase 6, publishing, push or destructive cleanup.

## /07 independent review

Accept the resolution of the 120-ray sign discrepancy and the source-slope comparison within the tested family. The main 27,000-frame average of V/E − 1 is +1.00468% for b = 2.06 and +0.99083% for b = 1.5. Their difference is −0.01385 percentage points. At the last frame the N = 3072 estimate is +6.2321% at 2.06. The large discrepancy in the sparse sample is angular sampling. Preserve /07 raw results.

Correct the interpretation in the new records.

- V is distributed emission, E the vertical electron-depth-one surface, P the thin plane. +6.24% is V/E − 1. Expressing E’s shortfall relative to V gives 1 − E/V ≈ 5.87% on the main grid. Do not interchange the denominators.
- At the last frame with b = 2.06, rays with no E hit account for 61.27% of the integrated absolute difference, 66.61% of the net gain, and 3.91% of the total V light. At N = 3072 the latter is 3.90%. Establish whether those rays genuinely graze the atmosphere. A missing hit alone cannot distinguish an optically thin column, edge, boundary convention or missed event. A small vertical depth does not imply a small line-of-sight depth.
- The forward 100° square contains 6.69% of the V–E over-ten-code area at the horizon and 0.00356% at the last frame, b = 2.06. The forward cube face and this square are separate measures. Avoid “never forward.” The slope response also has exceptions outside the horizon, including 14 r_g. Report the convergence limit separately for the stress case, whose reported jitter reaches 0.0024 points.
- The independent reviewer verified both document copies, all 25 code manifest hashes, direct film ratios and the compact RGB16 comparisons at 5 r_g and the last frame. At b = 2.06 the latter two V–E over-ten shares are 1.15147% and 1.66301%. The paired residual change exceeds ten on 0% and 0.03813% respectively.

## Decision to make

Determine whether the interior excess remains consequential after changing the vertical density profile, coordinate-height convention and velocity above the disk. Separate movement of E from changes in the diffuse emission above it. Answer for the mean film, the final interior, and the particular directions affected. Do not expand into a production renderer, a general atmosphere solver or a new source-slope sweep.

### 1. Locate the contribution first

- Reproduce /07 Gaussian P, E and V with b = 2.06, common rays, fixed C200 support, local Page–Thorne flux, spectral response, orbit, orientation and exposure. Reuse verified inputs, /07 controls, basis code and stored STEADY layers. Check the /07 limit before introducing new physics.
- For rays with no E hit record minimum height in H, greatest vertical optical depth along supported segments, cumulative comoving line-of-sight optical depth, emission-weighted radius and height, contribution by segment, radial entry or exit, and termination status. Distinguish a genuinely shallow crossing from a missed surface root, a missing depth-one solution, rim and ISCO effects. For E-hit rays separate light emitted before the first E crossing from deeper contributions and attenuation. Give mutually exclusive accounting that reconstructs total V, signed V−E and absolute differences. Flag dark walls separately.
- Start at 5, 3, 2, 1.6, 1.25, 1 and the actual last stored radius near 0.75036343 r_g. Include 14 r_g as an exterior check. Resolve where the excess begins and where it moves on the sphere. R is the observer position. The emitting gas remains outside the ISCO.

### 2. Controlled physics variations

- Start with Gaussian, a lighter tail and a heavier tail. A useful diagnostic family is density proportional to exp[−(|z|/a)^p] at p = 2, 3 and 1.5. Normalize to the same one-sided scattering column and RMS height at each cylindrical radius. For a proper distance variable l, a = H sqrt[Γ(1/p)/Γ(3/p)] in the untruncated family. Verify normalization numerically, recover the Gaussian at p = 2, and solve each model’s vertical depth-one locus and normal consistently. Choose the integration extent from the omitted optical depth and demonstrate convergence of the grazing signal. Do not blindly reuse a Gaussian nine-H cutoff or angular search window. These are controlled sensitivity cases, not measured density profiles.
- Separate photosphere displacement from tail shape. Include a matched-height control, for example rescale each alternative at fixed column to put depth one at the Gaussian locus. Report the resulting change in RMS height and flag where matching is undefined. Keep partially transparent material in V even where no E exists.
- Isolate coordinate height versus proper length. Specify the spatial slice, vertical path and frame. One check uses fixed cylindrical radius ρ on a Schwarzschild time slice outside the ISCO with r² = ρ² + z² and (dl/dz)² = ρ²/r² + (z/r)²/(1−2/r). Verify the equatorial limit. Normalize in the chosen length variable. Do not double-count that Jacobian in the invariant photon path.
- Test a physically motivated variation of circular motion aloft, recovering the equatorial rate, alongside the /07 cylindrical rotation. Show how large the velocity change actually is in the emitting layers. If tiny, add a clearly labeled bounded shear sensitivity with justified scale. Enforce a timelike four-velocity. Recompute frequency shift, emission cosine and comoving optical path together. Keep the normal orthogonal to the flow. Do not change the source law to compensate.
- Vary one factor at a time. Then combine the most informative credible variations to check interaction. Keep opacity and source-depth conventions explicit. Avoid presenting a tested range as a physical upper bound.

### 3. Convergence, controls and decision

Use critical-angle focusing, independent offsets and local adaptive checks on high-contribution directions and thin tails. Refine angular, path and height cutoffs separately. Compare with independent adaptive or otherwise distinct integration on representative rays selected by power and disagreement, plus an unbiased validation sample. Report the remaining numerical spread with each material change. Test the near-critical and annulus boundary cases where a class can flip. Include normalization, optically thin and deep-column limits, conservation of weights and exact baseline recovery in automated tests.

Carry the baseline and decision-changing variants through matched 21- and 41-state playback estimates or a demonstrated equivalent refinement over all 27,000 actual frames. Keep frame means of direct ratios and ratios of integrated light separate. Report V/P, E/P, V/E, signed and absolute differences, redistribution, no-hit shares and the fraction of the whole film’s excess originating inside the horizon. Use a separate time-weighted interior summary. Show whether changes in absolute brightness are common to both models.

For the reference decision, evaluate the diagnostic hybrid that keeps E on rays hitting E and uses V only for rays missing E. Compare that hybrid against full V in linear light and on screen. Account for transmission and sky once. Check for discontinuities across the hit boundary and nearby camera frames. Do not implement a hard switch at the horizon. If the hybrid introduces artifacts, document them and retain the clean comparison.

### 4. Matched display and delivery

Use local RTX 3050 with existing 4 GB guardrails, device verification and matched I6 settings. Reuse valid /07 images. Generate the minimum new matched display maps needed to discriminate the baseline, hybrid, and physically informative variants at 5 r_g, the horizon, an intermediate interior position and the last frame. Keep matched subpixel coverage. Give downward, left, right and forward comparisons, six disjoint faces, and the separate 100° forward window. Compare changes within E and V and the signed change of V−E across variants. Report directly paired RGB16/257 thresholds 1, 3 and 10, mean and maximum, with negative luminance, sky, glare and sampling controls. Treat unresolved sky recovery or poor numerical convergence explicitly. No film-wide display percentage from sparse checkpoints. Add a short matched local sequence if testing temporal stability.

Conclude which contribution dominates, whether the effect survives plausible alternatives and whether one surface, a selective reference, or stronger physics is justified. Identify the next consequential I9 issue without starting /09. Run CPU tests, isolated GL regression and all eleven freezes on final sources. Record timings, memory, renderer, exact methods, assumptions, numerical limits, failures, skips, rollback and project records.

Return docs/SCIENCE-01-08.md and renders/refinements/SCIENCE-01/08/independent-review.zip. Package the identical report, brief, source hashes, applicable patch, tests, logs, commands, compact per-state integrals and ray samples, matched views, lossless RGB16 evidence and decoder for the last and one intermediate state. Include enough data to reconstruct the no-hit split and film estimates. Keep large working arrays local with hashes. Verify CRCs, paths, hashes and patch applicability. Stop for independent review.
```

## 2026-12-20 · SCIENCE-01 / 09 — Which disk boundary actually changes the interior view?

- **Received:** 2026-12-20, as `SCIENCE-01-09-Codex.md` in the repository root (kept local, untracked; copy in `renders/refinements/SCIENCE-01/09/brief/`); includes the independent review of /08. To start from the completed /08 tip (`cdd021b`).
- **Status:** delivered 2026-12-20 (docs/SCIENCE-01-09.md; renders/refinements/SCIENCE-01/09/independent-review.zip); accepted by independent review with corrections, recorded in docs/SCIENCE-01-09-corrections.md (SCIENCE-01/10).

```text
# Cosmic Engine · SCIENCE-01/09 · Which disk boundary actually changes the interior view?

Complete this iteration locally through implementation, independent numerical checks, matched display evidence, regression and packaging. Start from the completed /08 tip including its records. Inspect the worktree, preserve unrelated work, follow AGENTS.md and repository conventions, and log this brief verbatim in requirements.md. Update snapshots.md and the project records. Keep the original /08 evidence intact.

I8 closed, I9 open. Production remains the thin C200 plane and working combination `65a8995d90f64873`. Keep defaults, presets, production shaders, master and Phase 6 untouched. No publishing, push or destructive cleanup. Keep the experiments in analysis tools. Return the two artifacts below without a source ZIP.

## Independent review to record

Accept /08 for the tested atmosphere family and the reference decision. Keep E (vertical electron-depth-one surface) for film comparisons and full V (distributed transfer) as a selective interior reference across profile tails. Retain Hy only as a diagnostic. The attribution to a specific boundary remains open.

The independent review verified the 203 ZIP entries by CRC, matching report and brief, 36 file hashes, playback estimates, the supplied N = 768 rays, and directly paired RGB16 comparisons at 1.25 r_g and the last frame. Gaussian V/E − 1 is +1.0047% as a 27,000-frame mean and +0.8842% as a ratio of integrated light. The last frame gives +6.2398% at N = 768 and +6.2321% at N = 3072. The Gaussian V versus E over-ten-code fractions are 1.11224% and 1.66301% of the sphere at the two supplied checkpoints.

Write a short /08 correction in the records and include it in the review bundle. Reproduce these findings locally before using them.

- At the last frame, rays missing E carry 3.9121% of total V, 66.6081% of signed V − E and 61.2701% of the absolute difference. The grazing signal is well supported. However, the /08 classifier gives the inner flag priority over the outer flag. Of the 12,766 luminous rays assigned to inner after excluding thin rows and missed roots, 10,270 also have the outer flag. They carry 99.9966% of that class’s light. As shares of the total net excess, both flags account for 53.87887%, inner alone 0.00183%, outer alone 12.43412%, thin 0.29331%. These are geometric labels within the search window. Neither the 53.88% nor the 0.00183% measures the effect of changing the inner boundary.
- At the horizon in p15 versus k-p15-eps15, changing the cutoff moves the inner label from 0.3865% to 13.74% of net excess while V/E − 1 stays +5.05402%. At 1.25 r_g the base versus p2m inner share moves from 10.5325% to 0.0805%. Check the actual tiny numerical differences before claiming bit identity. The reported emission-radius histogram bins per-ray mean radii. Compute segment contributions below to locate the light itself.
- At the last frame 12 luminous no-hit rays dip below 3.5 H and five reach vertical depth ≥ 0.5. These carry negligible power and are in the thin-row subset. Use weighted statements and report exceptions. The tested film range including combo-light begins at +0.5103%. Distinguish integrated recovery by Hy (10.99% of Gaussian film net) from the ratio of frame-mean gains over E (20.74%). Restrict temporal conclusions to the measured linear-light samples.
- cpu/summary08.json counts 2,025 interior frames. The scheduled horizon frame 24,975 evaluates to about 1.9999999999998. Classify the horizon explicitly and use frames 24,976–26,999 for the strict interior, 2,024 frames. Test the boundary and regenerate corrected tables from existing surveys. Expect Gaussian interior +4.2499% and 15.3254% of film integrated excess. No need to rerender /08.

## 1. Separate crossing, emission and attenuation

Reproduce the /08 Gaussian baseline on common rays with b = 2.06, unchanged orbit, orientation, calibration, spectrum, source law and exposure. Use R for the observer, ρ for disk cylindrical radius. Include R near 14, 5, 3, 2, 1.6, 1.25, 1 and the actual final frame near 0.75036343 r_g. Reuse verified existing controls.

- Trace ordered crossings of both cylinders and the midplane independently of the atmospheric search window and optical-depth early termination. Track direction, image order, height, actual local opacity and foreground transmission. Distinguish geometric crossings from those within material. Keep the legacy flags separately. Give inner only, outer only, both and neither, cross-tabulated by hit, thin-row, dark wall and missed-root status. Test that changing the search padding alone leaves geometry and converged light stable.
- Accumulate the actual attenuated V contribution of each segment into radial bins, splitting at bin boundaries. Include fine bins close to 6 and 200 and resolve the bright annuli in between. Bin E by first physical hit. Track transmission, V emitted before and after the E hit, and surviving sky separately. Sum the bins back to the unbinned totals. Keep changes on rays that gain or lose E hits. Report any missed roots and dim tails separately.
- Inspect selected bright double-crossing rays and comparable controls with a distinct integration method. Include rays near tangencies, radial cutoffs, the critical cone and τ_vertical = 1, plus a uniform validation sample. Diagnose root or truncation errors before interpreting the edge experiment.

## 2. Change the boundaries on paired rays

The primary experiment is a controlled sensitivity test within the existing disk model. Keep the same physical quantities on the shared disk. Do not change mass, accretion rate, flux normalization, disk age, exposure or the orbit to compensate.

- Start with the original sharp support 6 ≤ ρ ≤ 200. Smoothly reduce the scattering column to zero over a resolved narrow band just outside 6, then separately just inside 200, then both. Use a differentiable monotone taper. State widths in r_g and local H, justify them from the model and test at least two widths per edge plus the zero-width limit. Show actual changes to the depth-one height and column. Hold the prescribed temperature and H of the remaining gas fixed for this experiment. Recompute opacity, source depth, the E locus, normals, transmission and any wall behavior consistently. Handle τ₀ < 1 without a fictitious E face and retain V there. Freeze the original P as a common denominator.
- Include a separate sharp-boundary displacement control at each edge within the table domain, paired to the taper widths or removed column. Distinguish loss of emitting area from a change in opacity or occultation. Use a source-disabled control at fixed opacity or a formal transfer decomposition to separate removed local emission from light revealed or obscured farther along the ray. Include the sky once. Check the opening R = 300 for outer-wall effects.
- For each observable Q report Q₀, Qᵢ − Q₀, Qₒ − Q₀ and Qᵢₒ − Qᵢ − Qₒ + Q₀. State the signs, absolute units and denominators. Evaluate V/P₀, E/P₀, (V − E)/P₀ and V/E − 1 separately. Retain total absolute per-ray differences and signed changes so cancellation and common brightness changes are visible. Report results on fixed baseline ray groups as well as the full sphere. Compare the effects with the /08 profile spread. Repeat the decisive cases for p = 1.5 and 3 at least at the horizon, 1.25 r_g and last frame.
- These interventions measure sensitivity to the specified edge treatments. They cannot determine the luminosity of gas inside the ISCO. Keep the primary experiment free of assumed plunging-region emission, inward extrapolation of circular orbits or a new production disk. Explicitly identify what remains unconstrained. If a physical inflow model is warranted, say which measured effect motivates it.

## 3. Numerical and VR decision

Use the smallest runs that resolve the decision. Start at the key states. Refine the radial table, path step, angular grid with shifted nodes or jitter, and search padding separately. Recheck the optical-depth cap, support and termination logic. Resolve paired changes against their own convergence spread. Mark unresolved signs as such. Add automated tests for overlap accounting, horizon membership, zero perturbation, bin closure, wall and thin-row limits, transmission and independent ray agreement.

Carry the baseline and consequential cases through matched 21-state playback estimates over all 27,000 frames. Verify the decision with 41 states or equivalent local refinement. Separate direct frame means, integrated ratios and strict interior results. Include any significant early exterior effect. Use existing evidence when settings and hashes match.

Use the local RTX 3050 with the existing 4 GB precautions and verified renderer. For the decisive comparison, use matched I6 presentation at the horizon, 1.25 r_g and last frame plus an exterior control. Include calibrated before-display light, paired changes within E and V, and the change in the signed V − E residual. Use matched subpixels, sky coverage, glare and negative-value checks. Give solid-angle-weighted RGB16/257 max-channel thresholds 1, 3 and 10, mean and maximum, six disjoint faces and the separate forward 100° window. Separate within-view fractions from shares of total affected area. No film-wide display or flicker inference from stills.

Conclude which intervention measurably changes the view, where, and whether it changes the reference decision. If the effects are small or depend strongly on the chosen width, say so. Prioritize the next I9 question by the measured impact and remaining uncertainty. Do not start /10.

## Delivery

Run the CPU suite, process-isolated GL regression and all eleven freezes on the final sources. Record renderer, timing, memory, skips, failures, command lines, exact revisions, assumptions and rollback. Verify the patch on a clean export and check ZIP paths, CRCs and hashes.

Return `docs/SCIENCE-01-09.md` and `renders/refinements/SCIENCE-01/09/independent-review.zip`. Include the identical report, brief, /08 corrections, changed code and applicable patch, hashes, tests and logs, compact state integrals, paired ray and radial evidence, matched views, and lossless RGB16 with decoder at the last frame and one intermediate state. Include a small standalone reconstruction script for the principal overlap, intervention, film and display tables. Leave large working arrays local with hashes. Stop for independent review.
```

## 2026-12-20 · SCIENCE-01 / 10 — Can the disk support the atmosphere we render?

- **Received:** 2026-12-20, as `SCIENCE-01-10-Codex.md` in the repository root (kept local, untracked; copy in `renders/refinements/SCIENCE-01/10/brief/`); includes the independent review of /09. To start from the completed /09 tip (`8eb29f0`).
- **Status:** delivered 2026-12-20 for independent review (docs/SCIENCE-01-10.md; renders/refinements/SCIENCE-01/10/independent-review.zip); accepted by independent review conditional on the grey static model with its prescribed visible source, with clarifications recorded in docs/SCIENCE-01-10-clarifications.md (SCIENCE-01/11).

```text
# Cosmic Engine · SCIENCE-01/10 · Can the disk support the atmosphere we render?

Complete this iteration locally through implementation, validation, regression and independent-review packaging. Start at the completed /09 tip including records. Check the worktree, preserve unrelated files, follow AGENTS.md and the repo conventions, log this brief verbatim in requirements.md, and update snapshots.md and the science records. Keep /08 and /09 raw evidence intact. I8 closed, I9 open. Analysis only. Preserve production thin C200 and combination `65a8995d90f64873`, defaults, presets and production shaders. No master changes, Phase 6, publishing, push or destructive cleanup.

## Decision

Determine how a vertically supported density profile changes the electron depth-one surface E and the distributed transfer V, compared with the /09 Gaussian and /08 tail variations. Keep P as the frozen plane. Decide whether E remains adequate for film comparisons, where full V still matters and whether the tested profile range needs revising. A conditional solution with an explicit heating and support model is useful. Do not claim a unique physical atmosphere or a universal bound from the one-zone data.

## Independent review to record

Accept the /08 corrections and the /09 conclusion that changing the column smoothly near either boundary has a small interior effect compared with changing the vertical profile. Keep E for film comparisons, V selectively for the interior and Hy diagnostic. The independent review checked ZIP integrity, both reports and brief, all 27 source-manifest hashes, the 12 corrected /08 film rows, playback radii, survey sums, radial bins and both compact RGB16 checkpoints. Add a concise /09 correction to the report package and project records.

- The main survey has 768² = 589,824 rays per state. B = 1024 is orbit steps per π. Compute maxima from all states, including R = 1, and name the observable. For the combined 1 + 20 r_g tapers the change in 100(V−E)/P reaches +0.06016 points at R = 1 for Gaussian (seven checks +0.05564 to +0.07239), +0.10081 at R = 1.25 for p = 1.5, and +0.03532 at the last frame for p = 3. The blanket 0.03 ceiling fails. The p = 1.5 interaction reaches about 1.43e−5 points at R = 8. The changes are small, sometimes resolved. For the corresponding strict interior mean of 100(V/E−1) the shifts are +0.01862, +0.03619 and +0.01009 points.
- The last-frame 0.04224% of the sphere above ten codes is the Gaussian combined-taper change in the signed V−E residual. Display coverage was five Gaussian checkpoints. Neither the heavy-tail peak at R = 1.25 nor the Gaussian peak at R = 1 has a matched /09 display test for that profile and state. Separate smooth tapers, sharp displacements, wall conventions and source-off controls. The sampled opening trend does not prove mathematical divergence as width tends to zero. Gas inside the ISCO remains untested. Reuse existing data for these corrections.
- At the last frame, 8–40 r_g supplies 92.39% of Gaussian V on rays missing E and 83.46% of the net V−E by radial bin accounting. At the horizon the corresponding shares are 80.26% and 83.66%. Prioritize these annuli while retaining the full support for transfer. Emission location alone does not measure sensitivity to a local change.

## 1. Reproduce the force check before changing the tracer

Use scenario B from `tools/journey01_disk.py`, the one-zone inputs from `tools/light02_scenario.py` and the exact /09 baseline model table. Confirm the mass, luminosity, Page–Thorne per-face flux F₀, two-sided Σ, one-sided scattering depth τ₀, H, and units. Audit the meaning of H in the one-zone equations and its reuse as Gaussian RMS height. Keep H as a comparison scale when solving for the vertical structure.

Reproduce this independent diagnostic at the existing rows nearest cylindrical radii 8, 10, 14, 16, 20, 30 and 40 r_g. It is a new controlled test under specified assumptions. Use SI, vertical acceleration Qz with Q = GM/r³ as in the one-zone code, column m measured downward from the surface, m₀ = Σ/2 = τ₀/κ_es, and u = sqrt(2/π). Assume constant heating per mass, F(m) = F₀(1−m/m₀), constant scattering opacity, and a grey Eddington temperature proxy with gas and radiation temperatures identified.

- Gaussian half-column weight W = u m₀ Q H. Integrated radiation force ΔP_rad = κ_es F₀ m₀/(2c). Gas pressure at the midplane P_g0 = u m₀ k_B T₀/(H μ m_p), with T₀⁴ = 3 F₀ (τ₀/2 + 2/3)/(4 σ_SB) and negligible surface gas pressure.
- Check the fractional support deficit 1 − (P_g0 + ΔP_rad)/W by analytic and independent numerical integration. Using κ_es = 0.034 m²/kg, μ = 0.62 and unrounded table radii gives about 0.3703–0.3727. This is a pressure-budget diagnostic specific to that closure. It says nothing directly about the size or sign of a brightness error. If it differs, reconcile inputs before interpreting it.
- Plot or tabulate the cumulative force residual against column and height, including the scattering layers. Compare the Gaussian with p = 1.5 and 3 at the same column and RMS height. Distinguish missing pressure support from the freedom to change the density, heating or gravity. State explicitly which residual is local and which is integrated.

## 2. Solve a minimal vertical model

Use a one-dimensional, plane-parallel, grey hydrostatic calculation in each annulus as a controlled alternative. For methodological context see [Hubeny & Hubeny, equations 33–42](https://arxiv.org/pdf/astro-ph/9804288) and [Blaes et al. on magnetic support](https://arxiv.org/abs/astro-ph/0601380). Document assumptions and departures. A full non-LTE or radiation-MHD calculation is outside this iteration.

1. Fix F₀ and m₀. For the baseline heating above, solve dz/dm = −1/ρ_gas and dP_g/dm = Qz − κ_es F(m)/c with a stated equation of state and consistent grey temperature closure. Equivalently solve total pressure once. Enforce reflection symmetry with z(m₀) = 0, F(m₀) = 0 and the correct outward flux at the surface. Treat the low-column boundary by asymptotics or a converged finite cutoff. Do not add radiation force twice, prescribe a Gaussian height to the solution, or silently clip negative pressures.
2. Start with the seven radii. Check one alternative normalized heating law, for example F = F₀[1−(m/m₀)²], varying only that assumption. Separately test a justified relativistic vertical gravity correction with documented coordinates and units at the key annuli. Keep the original one-zone column fixed when isolating these effects. Identify any unsupported, inverted or unstable layers and report the limits of a static grey model. Leave magnetic or turbulent support as an explicit uncertainty unless independently constrained. Do not tune it to match a desired image.
3. Verify column, midplane symmetry, force balance, luminosity and convergence under mesh and top-boundary refinement. Recover the analytic isothermal gas-only Gaussian with radiation force disabled in a separate test. Cross-check representative annuli by independent quadrature or a second solution method. Compare RMS height, heights at τ_es = 10, 1, 0.1 and 0.01 where defined, density gradients and the high-altitude column against /08. Use both r_g and H units.
4. Extend converged profiles across the emitting disk using verified radial interpolation. Test sensitivity to low-column rows near 6, poorly constrained outer rows and radial resolution. If an equilibrium fails, show why and quantify the affected light. Carry through a clearly labelled fallback sensitivity using the old profiles outside the valid range with a smooth transition and a transition-width check. Never report a mixed model as a fully solved disk.

## 3. Measure the effect on the film

- Keep /09 sharp C200 support and wall convention, b = 2.06, orbital kinematics, ray schedule, source law, spectral response, calibration and exposure fixed. The grey solution supplies density and scattering depth. Keep the prescribed visible source based on the same effective temperature to isolate geometry. Describe this as a transfer sensitivity. Keep energy balance of the structural calculation separate from the prescribed visible source.
- Derive E, its normal and V extinction from the same monotone column/height data. Handle optically thin rows, tangencies and grazing tails. Check the tracer’s profile-specific curvature approximation and any search window, cutoff or lookup inherited from the analytic profiles. Reproduce /09 via a tabulated Gaussian control. Include independent direct ray integration for bright misses, affected hits, critical directions and a uniform sample. Test the vertical and grazing optical depths and convergence of the paired differences.
- At the opening, R near 14, 5, 3, 2, 1.6, 1.25, 1 and the actual last frame, report changes in E/P, V/P, V/E−1, 1−E/V, signed and absolute differences, redistribution, no-hit shares and radial origin. Separate common movement of E and V from their difference. Compare against the /08 p = 1.5, 2, 3 values. Attribute shape versus height using an RMS-matched Gaussian control if material. Avoid inferring a boundary effect from ray labels.
- Use matched playback estimates for the baseline and decision-changing cases, 21 states checked against 41 or equivalent refinement, over 27,000 frames. Separate direct frame means, ratios of integrated light and the 2,024 strict interior frames. Frame 24,975 is the horizon. Bound sampling error at the actual extrema. If the tested family fails to constrain the result, state exactly which freedom remains.
- On the verified local RTX 3050, retain 4 GB safeguards and matched I6 presentation. Reuse unchanged controls. Render decisive cases at an exterior control, the horizon, the largest measured interior departure and the last frame. Include R = 1 if distinct and material. Measure changes within E and V and in the signed residual, matched sky and subpixels, linear light and RGB16/257 maximum-channel thresholds 1, 3, 10, mean, max, solid-angle-weighted sphere, six disjoint faces and the separate forward 100° window. Keep within-window percentages separate from shares. Do not extrapolate stills to film-wide display or temporal claims.

## Delivery

Give a decision with assumptions, numerical spread and remaining physical uncertainty. Identify the next material I9 question without starting /11. Run CPU tests, process-isolated GL regression and all eleven freezes on the final sources. Record device, timings, memory, failures, skips, commands, revisions and rollback. Verify patch applicability on a clean export, ZIP paths, CRCs and hashes.

Return `docs/SCIENCE-01-10.md` and `renders/refinements/SCIENCE-01/10/independent-review.zip`. Include the identical report, brief, /09 corrections, patch and source hashes, tests and logs, compact annulus profiles and force residuals, key rays, state integrals and frame radii, comparison views, lossless RGB16 for the last and peak intermediate checkpoints, plus a small standalone script to reconstruct the main tables and display metrics. Keep large arrays local with hashes. Stop for independent review.
```

## 2026-12-20 · SCIENCE-01 / 11 — How much extra support would change the image?

- **Received:** 2026-12-20, as `SCIENCE-01-11-Codex.md` in the repository root (kept local, untracked; copy in `renders/refinements/SCIENCE-01/11/brief/`); includes the independent review of /10. To start from the completed /10 tip (`b2f5b2e`).
- **Status:** delivered 2026-12-21 for independent review (docs/SCIENCE-01-11.md; renders/refinements/SCIENCE-01/11/independent-review.zip); accepted by independent review as a conditional study with qualifications, recorded in docs/SCIENCE-01-11-clarifications.md (SCIENCE-01/12).

```text
# Cosmic Engine · SCIENCE-01/11 · How much extra support would change the image?

Complete this iteration locally through implementation, checks, matched rendering, regression and independent-review packaging. Start from the completed /10 tip including records. Inspect the worktree, preserve unrelated work, follow AGENTS.md and repo conventions, log this brief verbatim in requirements.md and update snapshots.md and the relevant science records. Preserve /09 and /10 raw evidence. I8 closed, I9 open. Analysis only. Keep the thin C200 production plane and working combination `65a8995d90f64873`, defaults, presets, production shaders, master and Phase 6 unchanged. No push, publishing or destructive cleanup.

## Decision

Find what additional vertical force is required to reproduce the old extended atmospheres and when distributed transfer V materially differs from an electron depth-one surface E. Test whether the same E height can hide different V results. Keep the thin plane P frozen. Decide which model is adequate for film reference, which cases warrant selective V and what the available evidence actually constrains. A measured sensitivity with an explicit remaining uncertainty is a valid result. No production switch.

## /10 independent review to record

Accept the /09 corrections and /10 results conditional on the grey static model with its prescribed visible source. The reviewer checked all 193 archive entries by CRC, both report copies and the brief, the 23 code hashes, 27,000 playback radii, the survey averages and both compact RGB16 checkpoints. A separate collocation solve in log column using the supplied samples as starting guesses recovered all 21 tested depth-one heights within 8e−9 H. Preserve the local test results separately from reviewer checks.

Add concise /10 clarifications to the records and bundle.

- Under the baseline assumptions the Gaussian has a 37.03–37.27% deficit **as a fraction of its weight**. Its weight exceeds the available support by about 59% if support is the denominator. H is the one-zone comparison scale.
- Gas and radiation alone give a film frame mean of 100(V/E−1) = +0.02725%, strict interior +0.09252% and last frame +0.10855%. With relativistic gravity the last is +0.11293%. The last-frame change from 18.625% to 5.040% is E/P−1, distinct from V/E−1.
- Small does not imply absent. At the last frame the solved no-hit rays supply 0.00973% of V and 8.97% of net V−E. The sum of absolute ray differences divided by total E is 0.30159%. The archived radial bins put 98.09% of that small no-hit light at ≥100 r_g and 76.71% at ≥180 r_g (78.46% at N = 1536). Recheck this split. The /09 Gaussian instead put 92.39% in 8–40 r_g. Track both regions.
- The solved V versus E difference exceeds ten codes on 0.00466% of the final sphere, with a maximum of 142.5 codes. Report small area and local peaks separately. The five stills do not establish perceptual or temporal equivalence. The skin has a small finite tail, e.g. at r = 8 the baseline τ_es at 1.2 H is approximately 0.00452. A static density inversion is a warning about stability, not a computed instability growth rate.
- Neither 1.1 H nor 3.5 H is a proven bound. Distinguish measured inputs, illustrative force laws and the actual scenario-B disk. Do not assign a magnetic fraction from α alone.

## 1. Invert the old profiles before choosing a support law

Reproduce the /10 zero-extra-force solution. Use the same SI inputs, scenario B, one-sided column m₀, flux F₀ per face, Newtonian Q, heating F/F₀ = 1−μ, grey temperature, and definitions μ = m/m₀ measured down from the top, x = z/H, Γ = κ_es F₀/(c Q H), ε = k_B T/(μ_mol m_p Q H²). Write p_g = P_g/(m₀ Q H). Vary only one assumption per control.

- On the old Gaussian and p = 1.5 and 3 profiles, reconstruct the signed extra acceleration needed for exact balance. In QH units it is a_req = x − Γ(1−μ) − dp_g/dμ. Integrate from zero column to obtain the required extra pressure relative to the top. Keep negative gradients, distinguish pressure from its derivative, and use a limit or absolute acceleration at the midplane. A small pressure normalized by the entire column can provide most of the force locally.
- Independent Gaussian check. Let h = √(2/π) exp(−x²/2), μ = erfc(x/√2), p_g = h ε. Then dp_g/dμ = x ε + h dε/dμ. At τ_es = 1, a_req/x ranges from 0.7171 to 0.7324 over the seven /10 annuli, including 0.7306 at 8 r_g. Verify analytically and numerically and compare at τ = 10, 0.1 and 0.01. This is the force required by a prescribed profile under one closure. It is not a measured magnetic force. Check that forward integration of a manufactured pressure-gradient case recovers the intended density.
- Review the regime and limitations of [Blaes et al. 2006, especially Figs. 3–4](https://arxiv.org/abs/astro-ph/0601380), [Jiang et al. 2019](https://arxiv.org/abs/1904.01674) and [Jiang et al. 2025](https://arxiv.org/abs/2505.09671). For any quantitative transfer compare mass, radius, efficiency and Eddington conventions, column, pressure regime, heating, magnetic geometry and definition of height. Distinguish a net vertical force including tension from a magnetic pressure alone. Use the sources for context where they cannot calibrate this disk. If unavailable, record that limit and proceed with labelled sensitivities.

## 2. Forward solve and separate overall height from support in the skin

Use a bounded additional force fraction f(μ) with a_extra = f(μ) Q z. Keep radiation force counted once. In /10 variables solve dp_g/dμ = [1−f(μ)]x − Γ(1−μ) and dx/dμ = −ε/p_g, with the same flux, m₀ and midplane symmetry. Integrate the extra pressure independently to verify total balance. Update the upper-tail boundary for the new acceleration. Do not reuse the unmodified Gaussian tail condition. Verify top cutoff, pressure positivity, inversions, aspect ratio and conditioning. Exclude failed or geometrically invalid solutions from physical recommendations and report their weights.

- First use constant f. Check exact recovery of /10 at f = 0 and equivalence to Q_eff = (1−f)Q in the vertical equations only. Start with representative fractions such as 0, 0.25, 0.50 and 0.70 as sensitivity tests. Refine selectively where heights or image metrics change materially. A constant f is a control, not a magnetic model.
- Then vary depth dependence at fixed input column. One example is f_body + (f_skin−f_body)/(1+(μ/μ_t)^q) with 0 ≤ f_body ≤ f_skin < 1. Choose and justify a transition column and width. Show support in mass and optical-depth coordinates. Test at least one smooth case concentrated toward the surface. Report required pressure, the column sharing the force, RMS height, τ = 1 height and the density gradient and optical column above it.
- Make a discriminating pair at matched τ = 1 height over the emitting annuli. Match two different force profiles, or use a height-matched Gaussian tracer control with its inferred support clearly labelled. Match the radial slope as well and measure residual E differences. A single matched radius is insufficient. If no valid match exists, quantify the mismatch and separate its effect. Report how V depends on the shape at fixed height.
- Solve across the supported 6–200 r_g disk for the decisive cases. Use annuli nearest 8, 10, 14, 16, 20, 30, 40 plus outer checks near 100, 150 and 190 r_g. Compare global added support to support applied selectively with smooth radial transitions to distinguish the inner disk from the exterior. Check sensitivity to transition widths if they contribute. Keep /09 sharp boundaries fixed. Do not extrapolate a local calibration silently to other radii. Retain the fixed one-zone column as a controlled assumption and explain how it limits interpretation.

## 3. Trace, measure and decide

Keep b = 2.06, prescribed visible source, kinematics, schedule, calibration, sky and exposure fixed. Recompute E and its normals, extinction and vertical depth from consistent profiles. Check interpolation between radii by evaluating τ_es on the actual E surface. Test the thinnest skin and longest tail for search-window, height-grid and integration errors. Exercise segments with one or both endpoint opacities zero and nonzero midpoint opacity, especially near tangencies. Keep radial attribution by actual attenuated segments. Cross-check bright misses, changed hits and an unbiased sample with an independent resolved integration.

Screen candidates cheaply on the CPU. Carry only the baseline, informative supported cases and matched-height control through full comparisons. Reuse verified /10 evidence by hash. At R near 300, 14, 5, 3, 2, 1.6, 1.25, 1 and the actual last frame report E/P−1, V/P−1, V/E−1, signed and absolute differences, missed-surface contributions and radial origin. Show where the old Gaussian sits relative to forward solutions. Treat thresholds as diagnostics and quantify numerical spread at the extrema. Check the leading case under the /10 relativistic gravity correction separately.

Use 21-state playback estimates over all 27,000 frames, checked by 41 states or targeted refinement. Separate frame means and integrated light. Frame 24,975 is the horizon, frames 24,976–26,999 the strict interior. Compute extrema over every state. Present a compact decision table mapping the force assumption to height, film and final E/P and V/E, and display impact. If no evidence selects a preferred fraction, give conditional conclusions and identify which measurements would change the film decision.

Use the verified local RTX 3050 with existing 4 GB precautions for matched I6 stills at an informative exterior position, the horizon, the largest distinct interior discrepancy and the last frame. Reuse controls. Measure within E and V, V versus E, and the signed residual change at matched subpixels and sky coverage. Include linear light, RGB16/257 maximum-channel thresholds 1, 3, 10, mean, peak and location, six disjoint faces and the separate forward 100° window. Check whether isolated large differences are numerical or associated with physical coverage changes. Avoid temporal claims from stills.

## Delivery

Give the reference decision and next consequential I9 question. Do not start /12. Run CPU tests, process-isolated GL regression and all eleven freezes on the final sources. Record renderer, timings, memory, skips, failures, sources, exact commands, revisions and rollback. Verify patch applicability, archive paths, CRCs and hashes.

Return `docs/SCIENCE-01-11.md` and `renders/refinements/SCIENCE-01/11/independent-review.zip`. Include the identical report, /10 clarifications, brief, applicable patch and source hashes, tests and logs, compact profiles with force budgets and matched heights, paired state and radial integrals, frame radii, key rays, matched views and lossless RGB16 at final and intermediate checkpoints. Include a small standalone reconstruction script for the main force, film and display numbers. Keep large working tables local with hashes. Stop for independent review.
```

## 2026-12-21 · SCIENCE-01 / 12 — Can the disk column and support be constrained together?

- **Received:** 2026-12-21, as `SCIENCE-01-12-Codex.md` in the repository root (kept local, untracked; copy in `renders/refinements/SCIENCE-01/12/brief/`); includes the independent review of /11. To start from the completed /11 tip (`95f0571`).
- **Status:** delivered 2026-12-21 for independent review (docs/SCIENCE-01-12.md; renders/refinements/SCIENCE-01/12/independent-review.zip); accepted by independent review as a conditional sensitivity study, clarifications recorded in docs/SCIENCE-01-12-clarifications.md (SCIENCE-01/13).

```text
# Cosmic Engine · SCIENCE-01/12 · Can the disk column and support be constrained together?

Complete /12 locally from the completed /11 tip including records. Follow AGENTS.md and repository conventions. Inspect the worktree, preserve unrelated work, log this brief verbatim in requirements.md and update snapshots.md and relevant science records. Keep /10 and /11 evidence and tools reproducible. I8 closed, I9 open. Analysis only. Freeze the thin C200 production plane P, working combination `65a8995d90f64873`, production shaders, presets, defaults, master and Phase 6. No push, publishing or destructive cleanup.

## Decision to make

Can comparable radiation-MHD results actually select a vertical electron depth-one surface E and the density gradient around it for scenario B? How much does the assumed one-sided mass column affect E versus P and distributed transfer V versus E? First separate any numerical change from the physical sensitivity. Conclude whether E remains adequate as a conditional film reference, where V is needed, and whether further force-law sweeps have scientific value. An explicitly unconstrained result is valid. Complete the numerical work even if external data are inaccessible.

## Carry forward the independent review

Accept the /10 clarifications and /11 as a conditional study with the following qualifications. Add a concise /11 clarification record and include it in the bundle. Distinguish the reviewer's independent checks from the local regression.

- Review checked 248 archive entries, the report, clarifications, brief, 26 final manifest hashes, 27,000 playback radii, survey reductions and both compact RGB16 checkpoints. A separate higher-order collocation solve in ln μ with ln(p_g/μ), top τ_es = 1e−9 and exported samples as initial guesses recovered 42 depth-one heights across six laws and seven annuli within 3e−6 H.
- The uniform f70 and height-matched Gaussian hg70 have identical last-frame E pixels. Comparing their V images directly, the maximum absolute channel change exceeds ten codes on 1.51874% of the final sphere and 1.01277% at R = 1.25 r_g. Reproduce this from the /11 compact files. The last-frame 100(V/E−1) is +0.34327% for f70, +1.00822% for skm70 and +5.95240% for hg70. Keep hg70 as a diagnostic. skm70 targets f70 with seven unmatched inner rows. Check the positive d ln ρ/d(z/H) around τ_es = 1 in skm70 and report its extent. Static inversions alone give no growth rate.
- Exponential amplification in one-way shooting does not establish exponential physical sensitivity of the boundary-value solution. Correct that inference. At the row near 14.14945 r_g and uniform f = 0.70, check centered perturbations ±1e−4, then halve the step. The reviewer finds d(z₁/H)/df ≈ 11.19 for a uniform perturbation and ≈ 2.04 per unit amplitude for δf[1−exp(−(τ_es/50)²)] applied at depth. These are local derivatives.

## 1. Resolve the column inconsistency before attributing an image change

In /11 `tools/science11/atmosphere11.cpp`, inspect `vshape` with vblend = 1 and the corresponding reference. Let s = |z|/H, g be the fraction of one-sided column above s, and k = ρH/m₀. Shifting each bracketing row to align its face and clamping negative s to zero can hold g constant while using positive k. The other row then starts above its midplane. Aligning τ_es(E) alone leaves the column unchecked.

Independent continuum diagnostic using the /11 .dat offsets and fresh solves of the two bracketing rows, with τ₀ weights and the same clamp. At each radial midpoint the target for both columns is 1.

| Case | Cylindrical radius in r_g | g(0) | Integral of k from 0 upward |
| --- | ---: | ---: | ---: |
| f70-in40w20 | 46.107128 | 0.966911 | 1.005659 |
| f70 | 8.110104 | 0.997914 | 0.999568 |
| skm70 | 8.110104 | 0.993078 | 0.998571 |

Recheck against actual .vprof tables, including the finite tail. Trace which quantities feed attenuation, source and step selection. Measure g(0), ∫k ds, k + dg/ds, monotonicity, positivity, τ_es(E), and continuity across joins. Separate deep errors from τ_es ≈ 0.01–10. Include smooth rows, the radial transition, both disk edges and the τ₀ = 1 crossing. Keep /11 blending as a named control.

Implement a consistent analysis interpolation. For example, map s monotonically to each source row with both the midplane and depth-one height anchored, and include the mapping derivative in k. Alternatively interpolate cumulative optical depth monotonically, derive density from it and locate E on that same curve. Ensure stability at vanishing face height. For τ₀ < 1 mark the missing surface and preserve the distributed column. Track any effect of the existing boundary treatment separately. Check with direct off-grid vertical solves and radial refinement independent of the interpolator. Test analytic profiles and refinement of the vertical mesh and tail.

Compare old and corrected results at C = 1 on common rays, especially the transition case, the inner edge and the last frame. Report changes in E and V separately against measured numerical spread. A deep column error may be optically hidden. If a tested result shifts materially, revise that result with a clear link to its original value.

## 2. Test whether the published observables are comparable

Start with [Jiang et al. 2019, Figs. 3, 6 and 10 and §§3.2–3.5](https://doi.org/10.3847/1538-4357/ab4a00) and [the preprint](https://arxiv.org/abs/1904.01674). The [2025 study](https://arxiv.org/abs/2505.09671) starts at 50 r_g. Check for directly usable published profiles or tabulations in the inner radii. Bound the search and record source, figure, measurement method, precision and access limits. Distinguish full-text checks from supplied leads.

- Tabulate mass, Ṁ convention, efficiency, gravity, radius and steady region, averaging, height definition, integration path, one- versus two-sided column and opacity. Scenario B has M = 10⁹ solar masses, L/L_Edd = 0.03, η ≈ 0.0572 and Ṁ ≈ 0.0525 in units 10 L_Edd/c². Verify conventions. Keep RMS height, one-zone H, scattering surface and thermalisation surface distinct.
- AGN0.07 reports Rosseland depth roughly 2 at 6 r_g and 100 at 14 r_g, measured toward the rotation axis in polar angle, including absorption and scattering. Our τ_es is vertical at fixed cylindrical radius. The authors' factor of roughly ten uses their own α-disk comparator. Neither this factor nor 100/2397 directly measures the scenario-B column multiplier.
- Where feasible compare paths by integrating electron depth at fixed spherical radius with cylindrical radius r sin θ, z = r cos θ and the appropriate path element. State the missing domain, opacity and geometry assumptions. Label this a path diagnostic. Use comparable public data only where supported, with uncertainty and radial limits. Avoid inferring a force fraction from a pressure ratio, a plotted scale height or α alone.

## 3. Isolate column and support

Start from the /11 scenario-B grey model. At fixed F₀, Q, one-zone reference H, electron opacity, heating F/F₀ = 1−μ and prescribed visible source b = 2.06, multiply one-sided m₀ and τ₀ by C. Recompute μ = m/m₀, temperature, ε, hydrostatic solution, density, opacities used in transfer and emergent heights consistently. Keep Γ fixed. This is a controlled sensitivity test. Document which steady accretion and thermalisation conditions remain unverified. Never tune brightness to compensate.

Screen C = 1, 0.3, 0.1, 0.04 for zero support, uniform f = 0.70 and skin70-t10 with f = 0.70/[1+(τ_es/10)²]. The low values are stress cases. Add one control holding the transition fixed in fractional column μ instead of absolute depth, starting from the same C = 1 law. Compare a global reduction with one confined smoothly to the inner overlap region for the most informative case. Avoid extrapolating a simulation calibration beyond its steady region.

Independent check near 14.14945 r_g, baseline τ₀ ≈ 2397.24. Values are z₁/H with H held fixed.

| Support | C = 1 | C = 0.1 | C = 0.04 |
| --- | ---: | ---: | ---: |
| Uniform 0.70 | 3.423589 | 3.348383 | 3.307102 |
| skin70-t10 | 3.240399 | 3.228746 | 3.209233 |

Use continuation as needed. Check pressure balance, top and mesh sensitivity, density slope, inverted mass, height in H and r_g, optical depth above the surface and the validity of the grey closure. Report where optical thickness or thermalisation fails or is unknown. Measure the change with C at fixed support and the difference between those changes across support laws. Separate loss of an E surface from changing thickness above it.

## 4. Carry only informative cases through the film and display

Reuse hashed controls where valid. Screen at the opening, R near 14, 5, 2, 1.25 and 1 r_g and the actual last frame. Carry a matched C = 1 and reduced-column pair for uniform and skin support through the full comparison, plus any case that changes the decision. Use common rays and subpixels. Show signed and absolute differences, E/P−1, V/P−1 and V/E−1, missed-surface light, and radial attribution including 6–8, 8–15, 15–40 and ≥100 r_g. Preserve finer bins near the edges. Check extrema with angular, orbit and transfer refinement.

Estimate playback on all 27,000 actual frame radii from 21 states, checking key results with 41 states or targeted refinement. Separate frame means from integrated-light ratios. Frame 24,975 is the horizon. Strict interior is 24,976–26,999. Identify maxima across states. Use the local RTX 3050 and existing 4 GB precautions for matched I6 stills at an informative exterior state, horizon, largest distinct interior discrepancy and last frame. Compare E across C, V across C and V versus E. Include linear light, solid-angle weighted RGB16/257 maximum-channel thresholds 1, 3 and 10, mean, peak and location, six disjoint faces, the separate forward 100° window and sky coverage. Resolve outliers. Stills establish no temporal or perceptual equivalence.

## Delivery

Lead with a decision table covering numerical correction, column, support, film and interior effects, display area and calibration status. If support remains unconstrained, retain a conditional range and name the missing measurement. Recommend the next consequential I9 question, including whether to move on from force-law sweeps. Stop before /13.

Run CPU tests, isolated GL regression and all eleven freezes on final sources. Record timings, memory, skips, failures, renderer, exact commands, revisions and rollback. Verify the patch on the completed /11 base and check final hashes, archive paths, CRCs, duplicate names and reconstruction from a clean extraction.

Return `docs/SCIENCE-01-12.md` and `renders/refinements/SCIENCE-01/12/independent-review.zip`. Include the identical report, /11 clarifications, this brief, applicable patch and changed sources, manifests, records, compact source-comparison table, profiles and interpolation probes, paired state and radial integrals, frame radii, key rays, matched views, lossless RGB16 at final and intermediate checkpoints, test logs and a standalone reconstruction script. Keep large arrays local with hashes. No full source archive is needed.
```

## 2026-12-21 · SCIENCE-01 / 13 — Does the prescribed source predict the light that escapes?

- **Received:** 2026-12-21, as `SCIENCE-01-13-Codex.md` in the repository root (kept local, untracked; copy in `renders/refinements/SCIENCE-01/13/brief/`); includes the independent review of /12. To start from the completed /12 tip (`74e505e`).
- **Status:** delivered 2026-12-21 for independent review (docs/SCIENCE-01-13.md; renders/refinements/SCIENCE-01/13/independent-review.zip); accepted by independent review as a fixed-temperature transfer experiment, clarifications recorded in docs/SCIENCE-01-13-clarifications.md (SCIENCE-01/14).

```text
# Cosmic Engine · SCIENCE-01/13 · Does the prescribed source predict the light that escapes?

Complete /13 locally from the completed /12 tip including records. Follow AGENTS.md and repository conventions. Inspect the worktree, preserve unrelated work and prior raw evidence, log this brief verbatim in requirements.md and update snapshots.md and the relevant science records. I8 closed, I9 open. Analysis only. Freeze production, the C200 thin plane, combination `65a8995d90f64873`, presets, shaders, defaults, master and Phase 6. No push, publishing or destructive cleanup.

## Decision

Close the force-law sweep. Use the existing structures to test the assumption shared by the plane P, electron depth-one surface E and distributed transfer V. The current source gives a shifted blackbody spectrum at T_eff with a prescribed depth factor (1 + 2.06 τ_es)/(1 + 2.06 × 2/3). How much do true absorption and scattering change the escaping spectrum, its angular distribution, and the relative accuracy of E? Distinguish a change in total light from a change in the error of an approximation. Identify what the physics allows us to use as a film reference.

## Carry forward the independent review

Accept /12 as a conditional sensitivity study. Add concise /12 clarifications and include them in the review bundle. Preserve the original records.

- The reviewer checked 225 archive entries, both documents and the brief, 25 manifest hashes, the playback radii, 228 film reductions, 17 direct comparisons and three signed residual comparisons at each of two RGB16 checkpoints. A separate collocation solve in ln μ with ln(p_g/μ) and top τ_es = 1e−9 used sampled profiles as initial guesses. All 160 depth-one heights agree within 5e−6 H. Keep local regression results separate from these checks.
- The interpolation repair stands. The five controls change the checked film quantities by less than 0.00001 percentage points. At the final frame f70-C1 E is identical to /11 and V peaks at 32/257 ≈ 0.125 code difference. The stored anchored ∫k ds differs from one by up to 2.03e−6 at the tested midpoints. Exact continuum identities have finite table and quadrature errors.
- Inspect mixed face/no-face intervals. At r ≈ 6.000148 r_g the interpolated face can be positive when the one-sided τ₀ is below one. The f70 probe reports τ on that face ≈ 0.904. For /13 explicitly distinguish a missing E surface from a truncated or occulting edge. Preserve V's real column. Bound any difference on old-source rays including occultation before attributing a change to new physics. Keep the prior edge convention as a control.
- At C = 0.1 compare skin70-t10 directly with skin70-mu. The latter moves final E/P down 9.239 points but V/P down only 0.832 points. Directly comparing the two E images changes 1.33406% of the final sphere by more than ten codes. Comparing V images changes 0.05837%. The +8.98155% V/E residual is largely a loss of accuracy of E. Reproduce these comparisons. Obtain the missing targeted refinement of skinmu-C0.1 at least at the last and intermediate states (N, orbit, transfer), and check its 21-state film estimate with 41 states or adaptive refinement. The C = 0.04 fractional-column screen reached +10.03% at N = 384. Keep screening and converged results separate. Limit bounds to the cases tested.
- The /12 midplane τ* was a scaled one-zone diagnostic shared by every support law. Recompute it from each profile. A fixed T_eff at a given radius also means the old E is never intrinsically cooler merely because its height changes. Check radius, angle, coverage and redshift before assigning causes.

## 1. Reconstruct the depths from the local gas

Use scenario B, the /12 flux per face F₀, one-zone comparison H, constant κ_es = 0.034 m²/kg, and the existing grey temperature and density profiles. Write m for downward mass column, μ = m/m₀ for fractional column and u for the outward angle cosine. Keep τ_es, true absorption, total optical depth and effective thermalisation depth separate.

Start at the ten /12 annuli with the same 16 combinations for inexpensive depth checks. For the transfer study concentrate on f70-C1, skin70-C0.1 and skinmu-C0.1. Use f70-C0.04 as a low-column stress case and the unsupported C = 1 solution as a control. Reuse verified structures. Avoid new support parameters.

- Preserve the /12 estimate for comparison. Compute local grey κ_a = 6.4 × 10¹⁸ ρ T^(−7/2) in SI from the solved ρ and T. Integrate κ_a dm and the local effective depth ∫√[3κ_a(κ_a + κ_es)] dm from the top. Separately evaluate √[3τ_a(τ_a + τ_es)] with integrated columns. Record where each reaches unity, the local T, z/H, τ_es and the gradient there, plus any missing crossing. The two expressions need not agree for depth-dependent coefficients.
- Repeat the depth integral for frequency-specific true absorption. For a reproducible continuum test use fully ionised H/He with X = 0.70 and Y = 0.30, Gaunt factor 1 and coherent isotropic electron scattering. Keep /12 molecular weight and κ_es for comparability. For cgs ρ, number densities in cm⁻³, T in K, ν in Hz and m_p in grams, use n_e = 0.85ρ/m_p and ΣZ_i²n_i = ρ/m_p. The free-free coefficient per cm is 3.7 × 10⁸ T^(−1/2) n_e ΣZ_i²n_i ν^(−3) [1 − exp(−hν/kT)]. Convert to opacity per mass before integrating. Verify units and the low-frequency limit. This is a controlled continuum model. Flag cool annuli, partial ionisation, bound-free edges, lines, metals and energy exchange outside it. Never add the grey mean to this monochromatic absorption.
- Method references are [Davis et al., Eq. 3](https://arxiv.org/pdf/astro-ph/0408590), [Rybicki & Lightman, chapter 5](https://faculty.wcas.northwestern.edu/yoram/teaching/23astron441CP2013/00web/01papers/rlChap5.pdf) and [Hubeny et al. on AGN disk atmospheres](https://arxiv.org/abs/astro-ph/9911317). Use references for definitions and limitations. Record direct checks and unavailable material separately. No imported colour factor or fitted magnetic fraction.

## 2. Solve the finite atmosphere and check its energy budget

Adapt the /07 Feautrier work or implement an independently verified equivalent. In a static plane-parallel half slab let dτν = (κ_aν + κ_es) dm, εν = κ_aν/(κ_aν + κ_es), and Sν = (1−εν)Jν + εν Bν[T(m)]. Use zero incident light at the top, reflection symmetry at the midplane, and no artificial black lower boundary. Start with fixed /12 temperature and density. This solves for the radiation field given LTE thermal emissivity. It does not solve non-LTE level populations or establish radiative equilibrium.

Benchmark with pure isothermal absorption through both halves, a constant source, the /07 conservative isotropic Milne limit with appropriate deep flux, and the exact /12 prescribed linear-source limit. Check the formal integral of the converged source against emergent angle intensities, positivity, the energy moment and convergence in depth, angular and frequency quadrature. Resolve the top, grazing rays, the thermalisation layer and the midplane. Use stable implicit or accelerated methods for large scattering depths.

Independent test at r = 14.14945094448 r_g, T_eff ≈ 26,473.91 K. Values use fixed /12 profiles and no renormalisation. Grey runs use the local Kramers opacity above at every frequency. The final column uses the monochromatic coefficient. Both 550 nm columns are local Fν/[πBν(T_eff)] at ν = c/(550 nm), integrated over the outward hemisphere. The grey bolometric ratio uses B = σT⁴/π.

| Case | Local grey τ_eff at midplane | Grey F_bol/F₀ | Grey 550 nm | Free-free 550 nm |
| --- | ---: | ---: | ---: | ---: |
| f70-C1 | 22.7620 | 0.981322 | 0.108824 | 0.534599 |
| skin70-C0.1 | 2.8740 | 0.673104 | 0.053304 | 0.266895 |
| skinmu-C0.1 | 3.3203 | 0.724117 | 0.074642 | 0.360897 |
| f70-C0.04 | 0.7250 | 0.118656 | 0.018133 | 0.394471 |

Reproduce or explain differences with measured convergence. These are numerical benchmarks for deliberately simple assumptions. They are unsuitable as target film brightnesses.

Compute the full continuum F_bol/F₀ by integrating over frequency, including tail bounds. Check F(m)/F₀ against 1−μ and 4π∫κ_aν(Bν−Jν)dν against F₀/m₀. Separate solver conservation from disagreement with prescribed heating. If defects exceed numerical error, show where the energy is lost or gained. Keep those cases explicitly conditional. Never silently rescale a failed energy budget. If useful, show a separately labelled flux-normalised shape comparison alongside the raw output. Quantify whether a diluted blackbody can represent both intensity and angular dependence across the relevant bands. Report residuals even when a fit fails.

## 3. Measure the film consequence without changing production

Use solved annuli spanning emitting radii 6–200 r_g, refining radial interpolation against withheld direct solves. The /12 f70-C1 radial integrals place about 73% of the opening V light at ≥40 r_g and 27% of the final V light inside 8 r_g. Restricting the calculation to 8–40 r_g would miss both. Show the contribution of weakly modelled regions. If a spectrum is unavailable, explicitly mask its contribution and give a bound or labelled baseline substitution. Keep geometry, kinematics, sky, exposure, source flux scale, subpixels and timing fixed.

- Compute observer bands with the existing spectral response using Iν,obs = g³ Iν,em(ν_obs/g). Check against the shifted Planck control, frequency coverage and direct quadrature. A single blackbody temperature lookup cannot represent an arbitrary spectrum.
- Keep frozen P₀, E₀ and V₀ controls. Evaluate analysis-only P and E with the same new angular intensities at their respective hit angles. Separate absolute source changes from E/P geometry changes. For key matched rays compute V from the same local depth-dependent source and total extinction at the local photon frequency along the ray. Use the existing fluid-frame path element. Validate the flat slab limit against E before interpreting a curved-ray residual. Label the use of independent local slabs as an approximation to multidimensional scattering.
- First screen the opening, 14, 5, 2, 1.25, 1 r_g and the final frame. Focus on the two C = 0.1 skin cases and the C = 1 control. Carry the informative comparison through 21 states over the 27,000 actual playback radii with targeted refinement. Give direct ratio means, integrated light, strict interior (24,976–26,999), horizon (24,975), extrema and last separately. Keep selective V results distinct from film-wide estimates. Where full spectral V is impractical, use converged representative rays and angular subsets with explicit coverage and error estimates. No extrapolation of sparse V to a film bound.
- Render matched I6 stills for the leading comparison on the RTX 3050 using existing 4 GB precautions. Include opening, horizon, 1.25 r_g and final, with linear light, chromaticity and solid-angle weighted RGB16/257 thresholds 1, 3, 10, peak and location, six disjoint faces, forward 100° view and sky coverage. Separate spectral effects from coverage. Keep still-image conclusions separate from motion and headset judgments.

## Delivery

State what is robust, what fails energy closure and what can be trusted about E versus V. Give the next consequential I9 decision. Keep production frozen and stop before /14. Run CPU tests, process-isolated GL regression and all eleven freezes on final sources. Record revisions, exact commands, renderer, timings, memory, failures, skips and rollback. Check patch application on the completed /12 base, archive paths, duplicates, CRCs, hashes and reconstruction after clean extraction.

Return `docs/SCIENCE-01-13.md` and `renders/refinements/SCIENCE-01/13/independent-review.zip`. Include identical report, /12 clarifications, brief, records, applicable patch and changed sources, manifests, compact profiles, opacity and unit checks, angular spectra and energy residuals, benchmark and convergence tables, selected rays, state and radial integrals, playback radii, matched views, two lossless RGB16 checkpoints, regression logs and a standalone reconstruction script. Keep large arrays local with hashes. No full source ZIP.
```

## 2026-12-21 · SCIENCE-01 / 14 — Can the atmosphere radiate the power supplied to it?

- **Received:** 2026-12-21, as `SCIENCE-01-14-Codex.md` in the repository root (kept local, untracked; copy in `renders/refinements/SCIENCE-01/14/brief/`); includes the independent review of /13. To start from the completed /13 tip (`5e2d38c`).
- **Status:** delivered 2026-12-22 for independent review (docs/SCIENCE-01-14.md; renders/refinements/SCIENCE-01/14/independent-review.zip); accepted by independent review as a conditional free-free energy experiment, corrections recorded in docs/SCIENCE-01-14-clarifications.md (SCIENCE-01/15).

```text
# Cosmic Engine · SCIENCE-01/14 · Can the atmosphere radiate the power supplied to it?

Complete /14 locally from the completed /13 tip including records. Inspect the worktree, follow AGENTS.md and repository conventions, preserve unrelated work and prior evidence, log this brief verbatim in requirements.md and update snapshots.md and the relevant science records. I8 closed, I9 open. Analysis only. Freeze the production C200 plane, combination `65a8995d90f64873`, presets, shaders, defaults, master and Phase 6. No push, publishing or destructive cleanup.

## Decision

Require an energy budget before using a new physical spectrum. Determine whether the /13 continuum at fixed density can carry the prescribed one-sided Page–Thorne flux F₀ under the original heating law. Where the surface layers make that law physically inconsistent, quantify how much dissipation must move and whether the escaping spectrum depends on how it moves. Then test the consequences for the film. Keep the original failed case visible. A physically diagnosed failure is a legitimate result.

## 1. Record the /13 review and correct the scope

Accept /12 clarifications and /13 as a fixed-temperature transfer experiment. Add concise /13 clarifications without altering the original report or evidence. Separate the independent checks below from local regression.

- The reviewer verified the 194 archive entries by CRC and uniqueness, both supplied documents, 22 final manifest hashes, 60 film reductions using the supplied 27,000 radii, 153 weighted comparisons on 504 selected ray records, and 12 pairs at each lossless RGB16 checkpoint. The local logs show 368 CPU passes and 84 skips, 452 isolated GL passes and eleven exact freezes after the temporal02 rerun.
- Correct the optical-depth summary. At r = 14.14945094448 r_g, effective depth one at **emitted** 550 nm occurs at the following τ_es. A separate hydrostatic collocation solve and local opacity integration reproduce these values. These are diagnostics of thermalisation. Keep distinct the last scattering, the angle-dependent contribution to escaping light and the geometrical E surface.

| Structure | τ_es at 550 nm | τ_es at 2 µm | Independent fixed-T free-free F_bol/F₀ |
| --- | ---: | ---: | ---: |
| none-C1 | 1.6884 | 0.4671 | 1.36259 |
| f70-C1 | 2.2862 | 0.6532 | 1.39490 |
| skin70-C0.1 | 9.0837 | 1.6226 | 0.94605 |
| skinmu-C0.1 | 5.1446 | 2.5624 | 1.05968 |
| f70-C0.04 | 4.1053 | 1.0134 | 0.47232 |

- The independent flux check used a sparse finite-volume Feautrier solve with 1,450 logarithmic depth points, 10 half-range angles and Simpson integration in ln ν over 0.001–500 in hν/(k_B T_eff), 200 intervals. The /13 free-free results differ by ≤0.0014 F₀. The original energy defect survives. At this radius free-free skin70 is about 5.4% low and skinmu about 6.0% high. The 33% skin70 deficit belongs to the grey opacity control. Distinguish single-annulus values from the wider radial grid.
- The /13 upper-tail estimate divides by σT_max⁴. To bound omitted flux relative to F₀ use the correct denominator and an explicit integral estimate or a wider grid. Independently refine frequency, depth and angle. Check both the benchmark frequency quadrature and the 10–12,000 nm table used for the shape diagnostic.
- With the skin70 source, E/P−1 moves from 4.628% to 4.313% as a frame mean and from 4.752% to 4.921% as an integrated ratio. The last frame moves from 16.531% to 13.063% raw or 12.829% masked. Treat these as measured changes for the tested variants. Withdraw the interpretation as a ±3.5-point uncertainty bound. P is a comparison geometry. E/P alone does not measure E's accuracy against V.
- /12 film-wide V/E values apply only to the prescribed source. The /13 selected rays cannot establish even the direction of the full change in V/E. A smaller absolute no-hit contribution does not determine its ratio to E. Keep the earlier mixed-edge light fraction separate from a bound on light occulted behind that edge. Use only the corrected wide-g outputs.

## 2. Test feasibility before iterating the temperature

Use the same m (downward mass column), μ = m/m₀, fixed /12 density ρ(m), vertical coordinate and F₀ per face. Keep κ_es = 0.034 m²/kg, coherent isotropic scattering and /13's fully ionised H/He free-free opacity, Gaunt factor 1, stimulated emission included. The original q₀ = F₀/m₀ is energy deposited per unit mass per second. Local balance requires

    4π ∫ κ_aν (Bν(T) − Jν) dν = q(m)
    F(m) = ∫[m,m₀] q(m′) dm′     with F(0) = F₀ and F(m₀) = 0.

For this particular opacity the all-frequency thermal emission per mass is analytic. The Planck and stimulated-emission factors leave exp(−hν/k_BT). With SI ρ and T, verify

    4π ∫ κ_ff,ν Bν(T) dν = A ρ √T
    A = 8π (3.7 × 10⁸)(0.85)(10⁻⁴) k_B / [(10³ m_p)² c²] ≈ 4.3401708 × 10¹³
    T ≥ [q/(Aρ)]²   since Jν ≥ 0.

This necessary lower bound is independent of iteration strategy. Uniform q₀ and ρ → 0 force it to diverge. A finite grid can hide that failure. The bound is an internal consistency check on the assumed free-free gas. Never present its extrapolated extremes as physical gas temperatures. Check the opacity with [Rybicki & Lightman, Eq. 5.18b](https://faculty.wcas.northwestern.edu/yoram/teaching/23astron441CP2013/00web/01papers/rlChap5.pdf) and compare the surface-heating issue with [Hubeny et al. 2001](https://arxiv.org/abs/astro-ph/0105507). Their models supply context only.

At the same benchmark radius the two C = 0.1 cases have q₀ ≈ 3.9505 × 10⁶ W/kg. Reproduce these independent checks on the original densities.

- skin70-C0.1 has T_min > 10⁶ K above the layer with τ_es ≈ 0.01016. The affected fraction of one-sided mass and uniform heating is ≈4.24 × 10⁻⁵.
- skinmu-C0.1 also has a detached interval. T_min > 10⁶ K at τ_es below 0.02292 and again between 0.10338 and 0.72541. The combined fraction is ≈0.00269 and T_min at τ_es = 0.3 is ≈3.44 × 10⁶ K. Check all crossings. A change confined to the topmost numerical cells can miss the second interval.
- Here 10⁶ K is a diagnostic level. Separately locate k_BT_min comparable to m_e c², where the assumed nonrelativistic emissivity is untenable. Report the associated power, optical depths, distribution of true absorption and overlap with escaping radiation. Scan all emitting radii cheaply.

## 3. Solve for thermal balance on fixed density columns

Preserve uniform q₀ as the reference and quantify its admissible domain. Do not drive the solver into an invalid regime merely to get a small residual. Continue with two explicitly labelled controls that keep total heating fixed and reduce dissipation in tenuous gas. These are sensitivity tests, with no inferred physical heating prescription.

1. Use q = q₀ w / ∫₀¹ w dμ with w = ρ/(ρ + ρ_t), ρ_t = q₀/(A√T_s), T_s = 10⁶ K. This modifies heating, with T still an unknown. At 14.14945 r_g the fractional power moved, ½∫₀¹ |q/q₀−1| dμ, is ≈0.00520 for skin70 and ≈0.00333 for skinmu.
2. Compare an independently shaped control with w = min(1, μ/0.01), normalised the same way. Verify its lower bound including the detached layer. Test sensitivity to the transition scale only where it changes a decision. Report F(m) for each law. The target 1−μ applies only to the uniform case.

Use /13 as a baseline. Solve the coupled frequency-dependent transfer and material energy equations at fixed ρ, updating κ_ff,ν, total optical depth, ε_ν, Bν and Jν with temperature. Keep the vacuum upper boundary and symmetric midplane. Use a stable implicit or accelerated temperature correction, with flux control at depth, local emission minus absorption in the outer layers, and continuation from a well-resolved case. Retain positive temperatures and check a second initial guess. In weakly coupled layers use the analytic emissivity to check for missing high-frequency power. Do not use a temperature cap, an artificial absorption floor or a rescaling of emergent intensity to obtain closure.

Start at r ≈ 14.14945 r_g with f70-C1, skin70-C0.1 and skinmu-C0.1. Include none-C1 as a control and f70-C0.04 as a stress test. Extend credible solutions first to 8, 10, 20, 30 and 40 r_g, then to the radii required for the comparison below. Use the same grid or quantified interpolation for paired results.

- Verify fixed-T /13 controls, isothermal absorption, a flux-carrying diffusion limit, the emergent formal integral versus the angular moment and independent energy integration. Refine the top boundary, depth, angle, frequency bandwidth and quadrature. Track emitted and absorbed power separately to expose cancellation. Integrate the full spectrum independently of the observer-band grid.
- Target |F_surface/F₀−1| < 10⁻³ and a maximum depth flux error < 3 × 10⁻³ F₀. Report the integrated absolute local imbalance ∫|cooling−q|dm/F₀, signed residual, worst layers, mass and escaping power affected. Test numerical spread against the film differences. Label unresolved cases and continue with defensible comparisons. Report heating in W/kg and optical depths for failed layers.
- At fixed density, changing T and flux can spoil hydrostatic balance. Re-evaluate gas-pressure gradients and the net radiative acceleration ∫κ_ext,ν Fν dν/c against the retained gravity and support. Quantify the remaining force imbalance near the emitting layers. Check where Compton exchange, ionisation, non-LTE populations or omitted absorption may matter. Keep this a fixed-density test. No force-law sweep.

## 4. Decide what reaches the film

Compare the prescribed source, /13 fixed-temperature spectra, and each resolved energy-balanced control. Show emitted spectra, flux, limb dependence, effective depths and contribution functions at visible and infrared wavelengths sampled by the film. Distinguish the optical depth of thermalisation from the geometry of last scattering. Keep the same camera, ray weights, geometry, exposure, sky and colour response. No brightness tuning.

- Reuse verified matched hits. Check the actual emitted wavelengths λ_em = g λ_obs, including g up to 8.63 and any extremes outside the grid, with direct observer-band quadrature on high-weight rays. Count clamp and extrapolation events and their light. Refine around the inner edge and the cool transition. Separate everything outside the model from predictions. At the opening 56–66% of solved E light came from cool gas. For unsupported radii use a labelled common baseline substitution, measure its light share in P and E and provide a restricted-domain comparison.
- Screen opening, 14, 5, 2, 1.25, 1 r_g and last. Carry the leading credible matched P and E cases through 21 states over all 27,000 actual playback radii. Check key differences with 41 states or adaptive refinement. Give E_new/E₀ and P_new/P₀ separately from E/P−1, reporting frame means, integrated light, strict interior frames 24,976–26,999, horizon frame 24,975, extrema and last frame.
- For V use the same converged local source and extinction on the curved ray. Verify the flat-slab limit. At the final frame and an intermediate state use a weighted stratified sample distinguishing bright hit, grazing, V-only and other directions, with known inclusion probabilities, independent repeats and uncertainty on the ratio of sums. Keep selected extreme rays separate. A state estimate is not a film-wide bound.
- If no control passes, quantify the affected luminosity and area using the existing rays and show failure maps. Do not render an unphysical solution as a candidate. Otherwise use the RTX 3050 with 4 GB precautions for matched I6 stills of the leading comparison at the opening, horizon, 1.25 r_g and last. Report linear light, chromaticity, solid-angle weighted RGB16/257 thresholds 1, 3, 10, peaks and location, six disjoint faces and the separate forward 100° view.

## Delivery

Lead with a decision table covering energy balance, surface heating sensitivity, force residuals, domain, film effect and what remains uncalibrated. State which conclusions survive both controls. Recommend the next consequential I9 decision and stop before /15. Run CPU tests, isolated GL regression and all eleven freezes against final sources. Run memory-heavy checks separately, preserve failure and retry logs, record memory, timings, commands, revisions, renderer, skips and rollback.

Return `docs/SCIENCE-01-14.md` and `renders/refinements/SCIENCE-01/14/independent-review.zip`. Include the identical report, /13 clarifications, brief, records, applicable patch and changed sources, hashes, compact physical profiles including the benchmark radius, all heating and cooling terms, spectral and optical-depth grids, convergence and failure data, sampled rays with weights, state integrals, playback radii, matched images or failure maps, lossless checkpoints, tests and a standalone reconstruction script. Check patch application on the completed /13 base, CRCs, paths, duplicate names, hashes and clean extraction. Keep large working arrays local with hashes. No full source ZIP.
```

## 2026-12-22 · SCIENCE-01 / 15 — Can Compton scattering balance the disk atmosphere?

- **Received:** 2026-12-22, as `SCIENCE-01-15-Codex.md` in the repository root (kept local, untracked; copy in `renders/refinements/SCIENCE-01/15/brief/`); includes the independent review of /14. To start from the completed /14 tip (`911b463`).
- **Status:** delivered 2026-12-22 for independent review (docs/SCIENCE-01-15.md; renders/refinements/SCIENCE-01/15/independent-review.zip); accepted by independent review as a conditional Compton-exchange experiment, corrections recorded in docs/SCIENCE-01-15-clarifications.md (SCIENCE-01/16).

```text
# Cosmic Engine · SCIENCE-01/15 · Can Compton scattering balance the disk atmosphere?

Complete /15 locally from the completed /14 tip including records. Inspect the worktree, follow AGENTS.md and repo conventions, preserve unrelated changes and prior evidence, log this brief verbatim in requirements.md and update snapshots.md and the science records. I8 closed, I9 open. Analysis only. Freeze the production C200 plane, combination `65a8995d90f64873`, presets, shaders, defaults, master and Phase 6. Keep the prescribed source labelled as such and E as the geometric film reference. No push, publishing or destructive cleanup.

## Decision to make

Can the original uniform heating per unit mass give a finite, converged atmosphere on the fixed /12 density columns when photons can exchange energy with electrons? Does the choice of heating still affect the light seen during the fall, particularly the skin70 infrared shifted into view at g = 4–8? Separate mathematical convergence, validity of the approximation, force balance and film relevance. A failure with its cause and affected light quantified is a useful result. Complete the independent checks and reporting even if a solver branch fails.

## 1. Record the independent review and repair the V comparison

Accept the /13 clarifications and /14 as a conditional free-free energy experiment. Add docs/SCIENCE-01-14-clarifications.md. Leave the original report, evidence and historical results intact.

- Independent checks covered 347 archive entries by CRC and uniqueness, the two reports and the brief, 15 final source hashes, 60 nonuniform profiles and five stalled uniform runs, 312 radial diagnostics, 600 film metrics reduced from state sums and 27,000 radii, four 41-state comparisons, 14,400 ray draws and 17 pairs at each of two RGB16 checkpoints. The /14 local logs separately show 378 CPU passes, 84 skips, 462 isolated GL passes and eleven exact freezes.
- Both controls recover the surface flux within 0.000647 F₀. The integrated absolute local imbalance exceeds 0.001 F₀ in 82 of 312 entries, including 10 with T_eff ≥ 10,000 K. Worst 0.008246 F₀ at 6.05 r_g. The two default controls move up to 0.524% of the power across the scan. For skin70 on the last frame, E_new/E₀ is 0.64037 vs 0.45271 and E/P−1 is +12.916% vs +14.236% (ρ vs ramp). Keep these two measures separate.
- The /14 stratified draw probability is p_i = w_i V₀_i / V₀,h. V₀ is the cached tracer. V_old is the independently reintegrated prescribed ray. The reported ratio using V_new/V_old estimates a tracer-weighted change. Its expectation for the numerator is Σ w_i V₀_i V_new,i / V_old,i on sampled support. For the direct reintegrated total use Σ_h [known_h + V₀,h mean_h(V_new,i / V₀_i − c_i)], with the existing control c and known_h = Σ_h w_i V₀_i c_i. Equivalently use the recorded probabilities in a Hansen–Hurwitz estimator. Divide by the matched exact E_new total.
- Reproduce both quantities from the saved draws. These are final-frame V/E−1 estimates in percent on V₀ > 0, with standard errors across four repeats for the direct column.

| Structure | /14 ρ | Direct ρ | /14 ramp | Direct ramp |
| --- | ---: | ---: | ---: | ---: |
| none-C1 | −0.183 | +1.336 ± 0.050 | −0.165 | +1.383 ± 0.051 |
| skin70-C0.1 | +0.456 | +0.481 ± 0.085 | +0.409 | +0.439 ± 0.101 |
| skinmu-C0.1 | +7.562 | +7.613 ± 0.050 | +7.799 | +7.853 ± 0.192 |

For none-C1, other-E contributes 1.309 of the 1.519 percentage point shift under ρ. Even the prescribed reintegration gives about +1.72% vs +0.117% cached. Locate the cause. Recover the same ray IDs and compare the old and new integrals at successively finer path resolution, against a split or adaptive optical-depth reference. Check the surface crossing, vertical interpolation, endpoints, window and step size. Verify the flat-slab limit for both. Use a small population with known totals to test the sampler. Check support where wV₀ = 0 explicitly, adding a stratum or a mixture with positive probabilities wherever light is possible. Distinguish statistical error from path bias. Neither estimator establishes the converged V until this check passes. Keep any unresolved V result provisional. Continue the atmosphere work independently.

## 2. Reproduce the exchange and screen the surface

At 14.14945094448 r_g a separate finite-volume Feautrier solve on the supplied /14 T and density profiles recovered the exchange on the coherent field. The refinement used 1,500 log-depth points, 10 half-range angles and 361 log frequencies with wider tails. The following values for the ρ control are normalized by F₀. Positive C means gas cooling.

| Structure | ∫ C dm / F₀ | ∫ abs(C) dm / F₀ |
| --- | ---: | ---: |
| none-C1 | −0.06740 | 1.33633 |
| f70-C1 | +0.27869 | 3.62296 |
| skin70-C0.1 | +0.20746 | 0.25098 |
| skinmu-C0.1 | +0.20638 | 0.25204 |
| f70-C0.04 | +0.21132 | 0.21159 |

Report heating, cooling, signed and absolute exchange by depth for the old field and after coupling. Large opposing rates can cancel. These diagnostics alone cannot predict a luminosity change.

In the tenuous limit, test q₀ = F₀/m₀ against Compton cooling alone on the old field. With τ₀ = κ_es m₀ and J_bol = ∫Jν dν, the required k_B(T−T_C)/(m_e c²) is [F₀/(4πJ_bol)]/(4τ₀). Recompute on the full grid. A separate transfer solve on the compact skin70 ρ profiles estimates 1.074, 0.299, 0.114, 0.024 and 0.0045 at r = 6.0002, 6.0005, 6.001, 6.003 and 6.01 r_g. The ramp field gives similar values. This is a warning about the nonrelativistic approximation on a frozen field. It does not prove the coupled temperature. Check top cutoff dependence, actual local cooling and the changed field. Flag unsupported regions explicitly.

## 3. Couple frequency redistribution to transfer and gas energy

Retain the /14 one-sided Page–Thorne F₀, density, vertical geometry, composition, free-free emission/absorption, vacuum surface and symmetric midplane. Add angle-averaged thermal Compton redistribution in the local fluid frame. State the approximation and regime. Use a conservative discretization on a common physical frequency grid at every depth of an annulus. For example, with y = hν/(k_B T_eff), θ_* = k_B T_eff/(m_e c²), θ_e = k_B T(m)/(m_e c²) and n = c²Jν/(2hν³), the change per scattering is

    K[n] = y⁻² ∂_y {y⁴ [θ_e ∂_y n + θ_* n(1+n)]}.

- Include diffusion, recoil and stimulated scattering. Keep the angular scattering term once. For an isotropic correction add λ κ_es (2hν³/c²) K[n] to the emissivity per mass in the transfer equation. Derive the consistent sign and units in the code's convention. The same discrete energy gained by radiation enters the gas as cooling. Solve q = 4π∫κ_ff(Bν−Jν)dν + C with the iterated radiation field and opacity. Independently compare C with the /14 analytic moment, accounting for finite boundaries. Do not apply a cooling-only patch, rescale the spectrum, clip temperatures or silently discard negative populations.
- λ = 0 must reproduce /14 controls and the uniform failure. Use continuation toward λ = 1 as useful. For uniform heating start at finite coupling from a converged control, then continuously restore q₀ with fixed integrated heating. Try a distinct initial state, check for inversions, multiple branches and stalled residuals. Keep failures. Recheck the returned state after the last update.
- Demonstrate photon conservation of scattering via ∫y²K dy and its boundary terms, separate true photon sources, and verify energy via ∫y³K dy. Test Planck equilibrium, Bose–Einstein equilibrium for scattering alone, and drift of dilute narrow spectra on both sides of 4k_B T. Show quantitative convergence, positivity, a closed-scattering number test near roundoff, and an independent check of the spectral residual. Widen both frequency tails and refine frequency, depth and angle separately. Normalize tail errors to F₀. Test sensitivity to the hot surface and cool interior separately.
- Reference methods and limitations are discussed in [Hubeny et al.](https://arxiv.org/abs/astro-ph/0105507) and [Acharya et al.](https://arxiv.org/abs/2105.04496). Document any differences in the operator and conventions.

## 4. Establish where the solution can be used

Start with skin70-C0.1 at the benchmark. Compare uniform, ρ and ramp heating. Extend to skinmu-C0.1 including its detached layer, none-C1 and f70-C1 for deep cancellation, and f70-C0.04 for low column. Reuse verified /14 inputs. Screen 8, 10, 20, 30 and 40 r_g plus the inner edge and cool outer disk. Expand the leading viable skin cases over the film's radial support with independent held-out annuli. Cache converged states and resume by input and solver hashes. Prioritize converged comparisons over a large sweep.

- Target surface and independently integrated emergent flux errors ≤ 0.001 F₀, max depth flux error ≤ 0.003 F₀ and ∫abs(q−cooling)dm ≤ 0.001 F₀. Also report the worst scaled local residual, location, failed mass, power and optical depth. Explicitly test low-density gas and q → 0 layers using a scale that stays meaningful there. Require stable T, spectrum and angular band ratios under refinement. Give achieved errors and justify exclusions. Global flux alone cannot pass a branch.
- Measure θ_e, relevant hν/(m_e c²), energy and photon support, and force residuals using updated pressure and radiation at fixed density. Track cool/partially ionized regions separately. Keep LTE, missing bound-free/line opacity, the angular approximation and lack of hydrostatic readjustment visible. A finite uniform solution does not select the true dissipation law.
- Show T, T_C, heating/cooling, flux, effective depths, contribution to emergent intensity and angular spectra at 550 nm and 2 µm. Compare absolute and shape-only spectra and observed bands at g = 1, 4.4, 7 and over actual g and angle support. Quantify whether the /14 control spread shrinks or grows. Check interpolation directly on light-weighted hits.

## 5. Film test and delivery

Reuse the /14 geometry and verified ray caches. Keep exposure, camera, colour response, sky and motion fixed. Carry supported comparisons through P and E at 21 states and the 27,000 actual playback radii. Check key differences with 41 states or adaptive refinement. Report E_new/E₀, P_new/P₀ and E/P−1 separately for frame mean, integrated light, strict interior frames 24,976–26,999, horizon 24,975, extrema and last. Show opening, 14, 5, 2, 1.25, 1 r_g and last. Use matched valid domains and give excluded light and solid angle under a named reference. Avoid interpolation across failed annuli. Label any fallback composite and keep it separate.

For V at 1.25 r_g and last use the converged frequency-coupled source and consistent extinction along the curved ray. Validate the tabulated source against the emergent slab including redistribution. Use paired draws across heating laws, repeated samples, direct totals, paired differences and uncertainty. Keep state estimates separate from film-wide claims. For a supported comparison render matched I6 stills at opening, horizon, 1.25 r_g and last on the RTX 3050 with 4 GB precautions. Include linear light, chromaticity, solid-angle weighted RGB16/257 thresholds 1, 3, 10, peaks, six disjoint faces and the separate forward 100° view. Where no credible comparison survives, deliver failure maps and affected light instead.

Lead the report with a decision table. Record assumptions, evidence, failed attempts, revisions, commands, timings, memory, renderer, skips and rollback. Run CPU tests, isolated GL regression and all eleven freezes on final sources. Serialize memory-heavy checks. Preserve failure and retry logs. Recommend the next consequential I9 decision and stop before /16.

Return `docs/SCIENCE-01-15.md`, `docs/SCIENCE-01-14-clarifications.md` and `renders/refinements/SCIENCE-01/15/independent-review.zip`. Include the identical documents, brief, records, patch and changed sources, manifests, compact benchmark profiles with Jν, frequency faces, quadrature weights, exchange and residual terms, refinement data, supported-domain masks, sampled rays and probabilities, film sums, playback radii, images or failure maps, lossless checkpoints where rendered, regression evidence and a standalone reconstruction script. Verify patch application on the completed /14 base, CRCs, safe unique paths, hashes and reconstruction from a clean extraction. Keep large working arrays local with hashes. No full source ZIP.
```

## 2026-12-22 · SCIENCE-01 / 16 — Does recombination change the light seen during the fall?

- **Received:** 2026-12-22, as `SCIENCE-01-16-Codex.md` in the repository root (kept local, untracked; copy in `renders/refinements/SCIENCE-01/16/brief/`); includes the independent review of /15. To start from the completed /15 tip with its records (`82b1528`).
- **Status:** delivered 2026-12-22 for independent review (docs/SCIENCE-01-16.md; renders/refinements/SCIENCE-01/16/independent-review.zip).

```text
# Cosmic Engine · SCIENCE-01/16 · Does recombination change the light seen during the fall?

Complete /16 locally from the completed /15 tip including its records. Inspect the worktree, follow AGENTS.md and repo conventions, preserve unrelated changes and previous evidence, log this brief verbatim in requirements.md and update snapshots.md and the relevant science records. I8 closed, I9 open. Analysis only. Freeze production C200 plane P, combination `65a8995d90f64873`, presets, shaders, defaults, master and Phase 6. Keep the prescribed source in the film and E as the labelled geometric reference. No push, publishing or destructive cleanup.

## Decision

Measure separately how changing the free electron abundance and adding hydrogen photoionization change the observed continuum. Can an LTE hydrogen and helium ionization calculation with the leading bound-free opacity make a defensible comparison over more of the opening? Does it change the infrared heating sensitivity near the end or the accuracy of E against V? Keep density and height fixed to isolate these effects. A convergence failure, a thermally ambiguous branch or an unsupported region is a result to quantify. Continue the other tests, regression and delivery.

## 1. Record the /15 review

Accept the /14 clarifications and /15 as a coupled energy and transfer experiment on fixed columns. Add docs/SCIENCE-01-15-clarifications.md. Keep the original report and evidence intact.

- The independent review verified 667 archive entries by CRC and uniqueness, both supplied reports, the brief and 16 final hashes. It checked 387 state diagnostics, reconstructed 261 film quantities using 27,000 playback radii, compared four 41-state runs, recomputed 9,600 /14 ray-law records through both repairs and all 11,520 paired /15 draws, and checked 20 RGB16 pairs at each of two checkpoints. /15 local logs separately show 387 CPU passes, 84 skips, 471 isolated GL passes in 55 files and eleven exact freezes.
- For all 15 benchmark fields the reviewer rebuilt the Bose frequency flux, formed the energy moment from face fluxes by summation by parts, and integrated the reflected slab with exponential integrals for the angular average of the piecewise-linear source. Worst emergent flux error below 2.92e−6 F₀, integrated absolute energy residual 1.41e−12 F₀ or less, relative scattering photon imbalance below 1.3e−16. For uniform skin70 the signed exchange is +0.06477 F₀ and the absolute exchange 0.10547 F₀. The /15 energy result stands.
- For /14 none-C1 at the last frame under ρ heating the direct estimate was +1.336%, became −0.151% with the path repair and +0.315% with both repairs. For /15 uniform heating, V/E−1 is +0.208%, +0.830% and +7.910% for none-C1, skin70 and skinmu respectively. Keep the two-state scope and V₀-positive support explicit. The dark-ray tests used prescribed light.
- Qualify the force table by radius. The quoted 3% cannot be extrapolated across the warm grid. At 6.3 r_g under uniform heating the stored maximum reaches 15.0% for none-C1 at τ_es = 0.1–1 and 9.07% for skinmu at 1–10. Check the gradients there under refinement. The 6.11e−4 maximum θ_e applies to the three warm film structures. Including the extra warm columns gives 1.51e−3.
- Rename the stored /15 last_scattering diagnostic. It gives the old electron depth where total vertical extinction depth reaches one. Distinguish it from a distribution of final scattering events, the thermalisation depth and the intensity contribution function. Flag a missing crossing when total depth stays below one.
- Treat T_eff ≥ 10,000 K as a radial selection. Of 69 selected uniform film columns, 32 contain cooler gas (10 skin70, 6 skinmu, 16 none-C1). Of 69 ramp columns, 59 do. For skin70 the excluded annuli supply 50.90% of prescribed E and 63.09% of uniform E at the opening, 2.62% and 3.02% of integrated E, and 0.90% and 0.58% at the end. Keep each denominator visible.

## 2. Establish the scale before solving

Reproduce this independent check with uncompressed states. It used log interpolation of the /15 compact T and ρ at the median normal emergent contribution depth, uniform skin70, r ≈ 68.376 r_g, T_eff ≈ 10,409 K. The screening model uses charge-neutral ground-state Saha H and He, X = 0.70, Y = 0.30 and fixed /15 T and ρ. Ratios use the fully ionised /15 values at identical local conditions.

| Emitted wavelength | Old τ_es at median | T in K | H ionised | n_e ratio | Free-free opacity ratio |
| --- | ---: | ---: | ---: | ---: | ---: |
| 550 nm | 1.265 | 7,457 | 0.912 | 0.751 | 0.480 |
| 2 µm | 0.966 | 6,895 | 0.679 | 0.559 | 0.266 |

These values flag the need to recompute the field. After coupling, locate the new contribution depths. Check 6.3, 14.14945094448, 50.3, 68.4 and representative cooler radii. Reproduce /15's hydrogen-only opacity estimate with a documented level cutoff. Give separate ratios to H free-free and total H/He free-free. The /15 estimate alone does not rank all missing opacities.

## 3. Solve matched controls

Use the same /12 mass columns, F₀, vertical coordinate, /15 heating per mass, boundary conditions and conservative thermal Compton operator. Uniform is the primary law. Preserve the ρ and ramp laws for matched comparisons. Reuse verified caches with input and code hashes.

1. A reproduces /15 fully ionised free-free plus Compton. Recover its normalization before introducing any physical-constant changes.
2. B solves local LTE populations for H I/II and He I/II/III with charge neutrality and number conservation. Update scattering, Compton rate, free-free and gas pressure consistently. This isolates electron abundance with bound-free opacity switched off.
3. C adds at least H I bound-free absorption and its LTE inverse process to B. Re-solve T and J together. Estimate the importance of He I and He II continua in the heating, cooling and escaping bands. Include a matched additional control where material and tractable. Quantify unresolved helium, H⁻, line, metal, molecular and non-LTE limitations before extending any physical claim to cool annuli.

Use n_e σ_T / ρ for electron scattering, and n_e Σ Z_i² n_i for free-free. Maintain the same local scattering rate in angular redistribution, the Kompaneets term, gas energy and momentum. Document the reference opacity normalization. Solve or refresh populations throughout the nonlinear iteration, including the temperature dependence in the correction. Provide low and high ionization limits and an independent charge-root check. Check that the fixed-density force diagnostic includes the change in particle count and radiative acceleration.

For hydrogen use a documented cross-section and a consistent finite-level partition or occupation model. State thresholds, degeneracies, Gaunt factors, units and stimulated recombination. Enforce LTE Kirchhoff balance with the stimulated factor counted once. Test neutral and ionised limits, cross-sections on each side of thresholds, level truncation and suppression of high levels. Avoid a divergent infinite hydrogen partition sum. A pure-hydrogenic estimate for neutral helium requires independent validation.

Resolve frequency edges in both the solve and the emitted tables. Verify the Lyman, Balmer, Paschen, Brackett, Pfund and higher relevant series limits. Use edge-aware quadrature or demonstrably converged refinement. Preserve scattering photon conservation, Bose equilibrium and the discrete gas/radiation energy identity if the grid changes. Check shifted edges in observer wavelength at actual g and angle, with a finer independent band integral. A coarse smooth interpolant through an edge can hide the effect being measured.

Method references include [Rutten, Radiative Transfer in Stellar Atmospheres, §2](https://www.astro.amu.edu.pl/~voyager/SPECTROSCOPY/Ksiazki/afy.pdf), [Saha and level populations](https://home.ifa.hawaii.edu/users/kud/teaching_09/6_Stellar_spectra.pdf) and [Hubeny et al., H/He disk spectra](https://arxiv.org/abs/astro-ph/9911317). Cite the actual atomic data and approximations used locally. Keep the distinction between this LTE test and non-LTE models clear.

## 4. Acceptance and coverage

Start with uniform skin70 at 14.14945 and 68.376 r_g, then the inner transition at 6.3. Include skinmu and none-C1, the 8–40 r_g screen, outer cool annuli and the inner-edge validity screen. Expand viable comparisons to the /15 film grid with withheld radii and adaptive refinement across recombination. Test distinct temperature starts and forward and reverse continuation in opacity and radius. Track branches, inversions, stability diagnostics and failures. Do not silently cap, clip, extrapolate across a failed annulus or renormalize a spectrum.

- Retain /15 targets for surface and independent emergent flux (≤ 0.001 F₀), depth flux (≤ 0.003 F₀) and integrated absolute gas imbalance (≤ 0.001 F₀). Report local residuals, failed mass and power, charge and species errors, photon number, energy moment, positivity and refinement in depth, angles, frequencies, edge location and tails. Verify increased resolution changes the measured effect less than its size or report it as unresolved.
- At the benchmark and transitions plot T, populations, n_e, opacity components, signed and absolute Compton exchange, total and scattering depths, force residual and emergent contribution by mass. Include 550 nm, 2 µm, both sides of the Balmer and Paschen edges and observer bands at g = 1, 4.4 and 7. Compare A→B, B→C and A→C. Keep the alternate heating comparison on skin70 through the layers responsible for g = 4–8.
- Map accepted numerical solutions separately from credible physical coverage. Use local properties weighted by the contributions to the escaping light. Quantify cool and unsupported light by state, full film and strict interior under the prescribed and solved sources. Retain the old mask as a control. Document any new mask with the sensitivity of the conclusions to it.

## 5. Carry the result to the film

Keep P and the existing E geometry fixed for the primary comparison. Preserve m or the /12 reference optical coordinate to locate gas on a ray. Integrate the new τ_es = ∫κ_es dm and total frequency-dependent extinction separately. Never reuse the old constant κ_es as the new path opacity. Measure where the new τ_es = 1 surface lies and the light affected by missing crossings. Label any moved-surface comparison separately. Verify V with the same local source, range checks, slab limit and adaptive path refinement. Check support for the new sources on previously dark directions. Use paired direct totals, common draws and statistical and systematic errors at 1.25 r_g and last.

For viable comparisons reuse 21 traced states and the 27,000 playback radii. Cross-check with 41 states or adaptive refinement. Report E/E₀, P/P₀, E/P−1 and the incremental effects on matched domains. Give opening, 14, 5, 2, 1.25, 1 r_g and last, frame mean, integrated light, horizon frame 24,975, strict interior frames 24,976–26,999 and extrema. Identify sampled-state versus playback extrema. Keep fallback composites separate. Hold camera, exposure, sky and response fixed. Render matched I6 opening, horizon, 1.25 r_g and last stills for the leading comparison on the RTX 3050 with 4 GB precautions. Report linear light, chromaticity, solid-angle weighted RGB16/257 thresholds 1, 3 and 10, peaks, six disjoint faces and forward 100°. If no credible comparison survives, supply failure maps and affected light.

## Delivery

Lead with a decision table on physical coverage, heating sensitivity, accuracy of E, and whether the added opacity materially changes the opening or ending. Recommend the next consequential I9 decision and stop before /17. Run CPU tests, isolated GL regression and all eleven freezes on final sources. Serialize memory-heavy checks. Record commands, revisions, renderer, timings, memory, skips, failures, retries and rollback.

Return `docs/SCIENCE-01-16.md`, `docs/SCIENCE-01-15-clarifications.md` and `renders/refinements/SCIENCE-01/16/independent-review.zip`. Package the identical documents, brief, records, applicable patch, changed sources, hashes, compact benchmark and transition profiles including Jν, atomic inputs, populations, frequency faces and weights, energy terms, contribution curves, refinement and failure evidence, domain masks, rays with probabilities, state sums, playback radii, display evidence and standalone reconstruction. Verify patch application on the completed /15 base, CRCs, safe unique paths, hashes and clean extraction. Keep large working arrays local with hashes. No full source ZIP.
```
