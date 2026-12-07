# Phase 5 visual regression baseline

## Objective and result

BASELINE iteration 01 freezes the approved Phase 5 perspective renderer and establishes reproducible stills and measurements for independent review. The renderer's Python and shader files were untouched during this task. Nine reference images and nine repeat images matched pixel for pixel. No motion or temporal rendering behavior changed in this iteration.

## Pipeline and scientific scope

| Stage | Existing behavior | Classification |
| --- | --- | --- |
| Camera and clock | Python supplies a world pose, view basis, field of view, and disk animation time to the full-screen shader. Infall evaluates an analytic radial trajectory and initializes rays in the falling observer's frame. The five-minute cinematic cut remaps playback time so crossing occurs at 4:00. | Physical trajectory and observer frame for the chosen Schwarzschild model. Playback retiming is editorial. |
| Ray tracing | The shader integrates the Schwarzschild null-orbit equation with midpoint or RK4 steps and checks disk intersections, capture and escape. The straight-ray mode uses a spherical shadow proxy. | Numerical approximation to general relativity in the lensed modes. Geometric proxy in straight-ray mode. |
| Accretion disk | An inclined thin annulus obscures and emits along rays. Its radial flux and rotation use a Newtonian thin-disk profile and Keplerian radial dependence. Animated noise and filaments supply plasma detail. | Thin-disk and orbit approximations. Palette, turbulence appearance, animation scale, outer edge and luminosity are artistic. |
| Relativistic appearance | Infall initializes aberrated rays and computes frequency ratios from observer and emitter frames. The preview applies a capped brightness factor and a hue shift to existing RGB colors. | Physically calculated ray initialization and frequency ratio. RGB shifts and brightness cap are rendering approximations. |
| Sky and display | Seeded stars and galaxies are sampled by direction. Procedural dust depends on position. The look uses linear HDR, exposure, half-resolution bloom, tone mapping, color grading and SDR encoding. | Artistic sky and display response. There is no calibrated sky spectrum, plasma simulation or full radiative transfer. |
| UI and soundtrack | Desktop labels, captions, narration and ambient score are layered around the renderer. The capture runner calls only the scene and display passes. | Presentation. |

The existing [physics notes](PHYSICS.md) document the integrator, horizon behavior and limitations. Known visual issues include undersampled thin arcs near the critical curve, approximate star filtering under extreme lensing, and simplified exterior-only lighting inside the horizon. These are visible in the reference where applicable and remain part of the comparison baseline.

## Baseline and capture configuration

The [TOML configuration](../configs/phase5-baseline.toml) defines nine views at 1280 × 720 with seed 42 and exposure 0. It uses the approved perspective look. Edge-on and face-on move the stationary camera around the same inclined disk. The other presets pin the freely falling observer at explicitly chosen radii. The two interior views show the sky boundary and the outward-looking sky. Disk animation time is specified explicitly for each still. It is an independent shader input for this diagnostic set. The manifest records both it and the physical proper time of the infall pose. These stills need not correspond to a timestamp in the edited five-minute video.

The source snapshot is commit `78c0657958ab16d755118ae90efb5cda6edcc154`, tagged `phase5-baseline` in [phase5-baseline.bundle](../renders/refinements/BASELINE/01/phase5-baseline.bundle). The main repo's `.git` rejected staging because its index is read-only in this session. The bundle was made in a separate local Git store without replacing the working files or changing the main index. It contains the paused Phase 6 source already present before this task. The captures use perspective and leave Phase 6 paused.

To restore or inspect the reference safely, clone the bundle into a new directory:

```powershell
git clone --branch phase5-baseline .\renders\refinements\BASELINE\01\phase5-baseline.bundle .\renders\accepted-phase5
```

The capture tool can use that checkout without switching your current branch or overwriting any files. To undo a later accepted improvement, revert its own commit. Keep this tag and the comparison evidence.

## Reproduce and compare an improvement

From the project root, use a fresh numbered iteration directory:

```powershell
.\.venv\Scripts\python.exe tools/refinement.py capture --source .\renders\accepted-phase5 --out .\renders\refinements\IMP-01\01\before
.\.venv\Scripts\python.exe tools/refinement.py capture --config .\configs\phase5-baseline.toml --out .\renders\refinements\IMP-01\01\after
.\.venv\Scripts\python.exe tools/refinement.py compare .\renders\refinements\IMP-01\01\before .\renders\refinements\IMP-01\01\after --out .\renders\refinements\IMP-01\01\paired
```

Repeat `--preset NAME` on both runs to limit the set. For a diagnostic comparison, copy the TOML and change an existing setting such as `bloom = 0.0` or `look = "baseline"` for the candidate. Stationary views can also select the lensing mode. Infall always uses RK4. Match the accepted pose, resolution, seed, shader time, exposure and field of view. The comparison refuses mismatched locked settings, checks the saved RGB hashes, and produces full-resolution side-by-side PNGs and JSON metrics. It flags when the driver or sample counts differ. Run both sides on the same machine and GPU with comparable power and load.

## Validation and performance

All 18 tests passed with desktop OpenGL enabled. The reference and repeat images match in all nine presets, and all recorded renderer source hashes agree. A comparison guard test verified that a bloom change is accepted and an exposure mismatch is rejected.

Intel Iris Xe, OpenGL 3.3 build 32.0.101.5768, 1280 × 720. Each preset used a fresh process, five warm-up frames and 48 timed frames. GPU medians use OpenGL `GL_TIME_ELAPSED` around the scene and display passes. CPU submission measures time spent issuing those commands, including any driver stalls, with the final drain excluded. Offscreen FPS uses wall time for the entire batch through GPU completion. The timed batch excludes presentation, framebuffer readback and PNG encoding. [Khronos timer query documentation](https://wikis.khronos.org/opengl/Timer_Query)

| Preset | GPU ms, reference / repeat | CPU submit ms, reference / repeat | Offscreen FPS, reference / repeat |
| --- | ---: | ---: | ---: |
| Distant | 7.904 / 7.937 | 0.032 / 0.005 | 115.3 / 121.7 |
| Intermediate | 8.027 / 8.032 | 0.027 / 0.021 | 120.4 / 118.8 |
| Close disk | 5.719 / 5.729 | 0.021 / 0.012 | 169.9 / 165.0 |
| Edge-on | 8.424 / 8.431 | 0.026 / 0.005 | 112.6 / 113.7 |
| Face-on | 7.310 / 7.113 | 0.041 / 0.005 | 133.8 / 110.7 |
| Near photon sphere | 5.479 / 5.516 | 0.029 / 0.028 | 175.9 / 163.5 |
| Near horizon | 4.983 / 5.847 | 0.032 / 0.005 | 188.2 / 112.7 |
| Interior limb | 5.221 / 5.221 | 0.026 / 0.008 | 181.3 / 187.5 |
| Interior aft | 3.917 / 3.918 | 0.021 / 0.028 | 239.0 / 235.5 |

Windows WDDM counters for the Intel runs reported 0 MiB dedicated and 89.1 MiB shared process GPU allocation in every sample. These are point-in-time process allocations across adapters, including the context and driver resources, with per-adapter counter rows in each manifest. They do not establish peak use. [Microsoft WDDM GPU accounting](https://devblogs.microsoft.com/directx/gpus-in-the-task-manager/)

### RTX 3050 desktop baseline

The owner's run selected the NVIDIA GeForce RTX 3050 4GB Laptop GPU with OpenGL 3.3 driver 576.28 for all nine presets. The renderer file hashes and resolved capture settings matched the Intel reference. Each PNG matched its manifest hash. The RTX manifest did not record a Git commit, so the renderer file hashes establish the source match. The sampling protocol was the same: 1280 × 720, five warm-up frames and 48 timed frames per preset.

| Preset | Median GPU time (ms) | Median CPU submission (ms) | Offscreen FPS |
| --- | ---: | ---: | ---: |
| Distant | 3.340 | 0.033 | 300.1 |
| Intermediate | 3.521 | 0.031 | 281.8 |
| Close disk | 2.725 | 0.032 | 364.0 |
| Edge-on | 3.783 | 0.033 | 263.2 |
| Face-on | 2.991 | 0.033 | 332.0 |
| Near photon sphere | 2.764 | 0.031 | 359.4 |
| Near horizon | 2.613 | 0.032 | 379.5 |
| Interior limb | 2.591 | 0.032 | 382.2 |
| Interior aft | 1.370 | 0.033 | 721.3 |

WDDM reported 31.4 MiB dedicated and 11.6–11.9 MiB shared process allocation across adapters. Use the [RTX manifest](../renders/refinements/BASELINE/01/rtx3050/manifest.json) and adjacent PNGs as the reference for future visual and performance reviews. The Intel data above is historical. Future review captures and benchmarks use the RTX 3050 exclusively.

## Known limitations and potential regressions

- Short wall-clock batches vary even with identical code, particularly at the near-horizon and face-on presets. Repeat noisy cases and compare GPU medians alongside batch FPS before attributing a performance change.
- Exact RGB identity was verified on one driver. Different GPUs and GL drivers can produce small numeric differences. No portable pixel threshold has been established.
- This harness fixes the perspective framebuffer and visual settings. It measures neither interactive FPS nor complete offline video throughput. Motion samples are only needed when reviewing motion or temporal changes.
- The capture tool directly sets the existing camera and shader uniforms. Future changes to those uniforms or to scene setup may require updating the harness. The manifests provide source-file hashes and resolved values for audit.

## Files and review artifacts

- Capture and comparison tool in [tools/refinement.py](../tools/refinement.py), presets in [configs/phase5-baseline.toml](../configs/phase5-baseline.toml), and comparison checks in [tests/test_refinement.py](../tests/test_refinement.py).
- [Contact sheet](../renders/refinements/BASELINE/01/baseline-contact-sheet.png), [reference manifest](../renders/refinements/BASELINE/01/reference/manifest.json), [repeat manifest](../renders/refinements/BASELINE/01/repeat/manifest.json), and [comparison metrics](../renders/refinements/BASELINE/01/paired/comparison.json). Full-resolution PNGs are next to their manifests. The paired directory contains before-and-after panels such as [the edge-on disk](../renders/refinements/BASELINE/01/paired/edge-on.png) and [the interior sky boundary](../renders/refinements/BASELINE/01/paired/interior-limb.png).
- Project entry points and history are linked from [README.md](../README.md), [PROJECT_STATUS.md](PROJECT_STATUS.md) and [BENCHMARKS.md](BENCHMARKS.md). Test discovery is limited to the root project's `tests/` so archived Git checkouts do not add duplicate tests.

This baseline is awaiting independent review and owner acceptance. Phase 6 remains paused.
