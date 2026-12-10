# Development roadmap

Each phase ends with a checkpoint and owner review.

Refinement checkpoint, 2026-12-10. I1 is accepted. LENS-01/01 and LENS-01/02 are accepted; D09-S1-R3 with `lens_footprint=point` is the development comparison configuration. LENS-01/03 is accepted and I2 is complete. I3 (RING-01, shadow geometry, higher-order images and photon-ring convergence): iteration 01 is accepted as an audit; iteration 02 (higher-order radiance integration and convergence) is accepted; iteration 03 (float64 orbit tables and final higher-order integration) is accepted, and I3 is complete within the current scope; its residual limitations are recorded in DECISIONS. The preferred modes are `line-emission-xgt-exact` (development) and `line-emission-xgt-qq-exact` (quality reference). I4 (background universe) is active: SKY-01/01 (population-model sky of a fictional disk galaxy, `sky_model=sky01`) is accepted as the developmental background; SKY-01/02 (visual identity, landmarks, stellar integration) is in progress. Phase 6 awaits separate authorization.

| Phase | Scope |
| --- | --- |
| 0. Environment | Set up Git, Python and graphics dependencies. Open a resizable animated shader preview, report the OpenGL device and display preview timing. |
| 1. Procedural universe | Build deterministic stars with brightness and color variation, distant galaxies and dust. Keep directions consistent in world space. Add camera motion and rotation, perspective ray generation and interactive preview with a path to spherical projection. |
| 2. Black hole visualization | Approximate the shadow and build a procedural disk with differential rotation, temperature-dependent color, plasma turbulence and configurable luminosity and exposure. |
| 3. Lensing | Start with a cheap approximation. Validate numerical photon geodesics in Schwarzschild spacetime before considering Kerr. Investigate the photon sphere, capture, the apparent shadow and multiple disk images. |
| 4. Falling observer | Model radial free fall, proper time and observer frames. Add aberration, gravitational frequency shifts, Doppler beaming, horizon crossing and a scientifically defensible treatment of the interior. |
| 5. Cinematic refinement | Develop HDR, tone mapping, bloom, grading, plasma detail, apparent scale, camera pacing and ambient or spatial audio. |
| 6. VR and optimization | Generate spherical rays for genuine monoscopic equirectangular rendering. Benchmark the resolutions in BENCHMARKS.md. Review seams, temporal consistency, acceleration, motion comfort and quality. Consider stereoscopy later. |
| 7. Video production | Render frames offline with resumption, encode with FFmpeg, integrate audio and spherical metadata, and test YouTube VR playback. |

The first video will run five minutes. It targets 4K minimum with 8K preferred and 30 FPS with 60 FPS preferred if feasible. The format is monoscopic 360-degree equirectangular. Benchmark results will guide the final resolution and frame rate.

The first video's horizon crossing occurs at 4:00. The first four minutes cover the approach and the last minute covers the interior. The edit maps playback time nonlinearly to the observer's proper time while keeping the physical trajectory continuous and inward.
