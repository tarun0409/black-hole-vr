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
