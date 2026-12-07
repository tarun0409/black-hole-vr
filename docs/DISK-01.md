# DISK-01 / 01 — structured accretion disk

## Objective

Replace broad concentric texture bands with coherent, shearing plasma structure while retaining the approved Phase 5 disk for comparison. Keep the Schwarzschild lensing and infall observer models in the same camera and display pipeline.

## Changes implemented

The accepted disk was a zero-thickness emitting plane. Its radial cosine produced regular bands, and the filter progressively faded the aliased high-frequency texture as a single advected pattern wound up. Brightness, texture, and color were evaluated together at a plane crossing.

The experimental disk has a Gaussian vertical density profile, optically thick and thin regions, a separate radial temperature law, and multi-scale texture that advects at the local orbital rate. The original shader path compiles by default with `--disk-preset legacy`. The experimental choices are `--disk-preset conservative` and `--disk-preset cinematic`.

| Control | Conservative | Cinematic | Meaning |
| --- | ---: | ---: | --- |
| `--disk-aspect-ratio` | 0.045 | 0.070 | Pressure scale height H/R |
| `--disk-turbulence` | 0.65 | 1.0 | Strength of procedural density and heating variations |
| `--disk-density-slope` | 0.75 | 0.85 | Power-law exponent of the characteristic column density |
| `--disk-temperature` | 9500 K | 8700 K | Effective display temperature normalized at 49/36 of the inner edge |
| `--disk-temperature-slope` | 0.75 | 0.70 | Outer radial temperature exponent |
| `--disk-optical-depth` | 3.6 | 2.0 | Nominal face-on gray optical depth at the reference radius |

`--disk-luminosity` scales emitted light independently of opacity. Exposure and bloom remain display settings. The cinematic preset gives mixing and heating variations more weight and exposes more of the motion through its lower nominal optical depth.

## Technical approach and scientific assumptions

- **Dynamics.** The equatorial inner boundary remains the Schwarzschild ISCO at 6 r_g. The local texture rate follows Ω ∝ R⁻³ᐟ². For circular equatorial geodesics in Schwarzschild coordinates, this radial dependence is also recovered from the relativistic orbital equations. The normalization in preview seconds is artistic. Pressure, inflow, magnetism, off-equatorial force balance, proper-time evolution of turbulent cells and the plunging flow are outside this model. [Schwarzschild circular-orbit relation and ISCO, equations 148–150](https://cds.cern.ch/record/2812678/files/2202.04658.pdf#page=18)
- **Density and geometry.** An isothermal vertical hydrostatic profile motivates the Gaussian. A configurable H/R stands in for the thermal and orbital pressure scale rather than a solution for pressure. The shader truncates integration smoothly at 2.5H. It uses a cylindrical annulus for the very thin equatorial disk. [Finite-thickness thin-disk models](https://academic.oup.com/mnras/article/496/1/497/5854579)
- **Transport and emission.** Column density and vertical height determine gray absorption. The source function uses a separate local flux, based on a Newtonian zero-torque thin-disk law, with T proportional to F¹ᐟ⁴. The conservative slope preserves the nominal far-field profile. The cinematic slope and heat perturbations are artistic. Each cell uses attenuation exp(−τ) and emission S(1 − exp(−τ)). The source color uses three Planck samples normalized against 6500 K, so it approximates thermal color without modeling an actual bandpass, accretion rate, black hole mass, scattering or spectrum. The display temperature and emission multiplier do not specify these physical quantities. [Shakura and Sunyaev thin disk](https://articles.adsabs.harvard.edu/pdf/1973a%26a....24..337s)
- **Ray integration.** The existing midpoint and RK4 photon paths are used to traverse the volume. The renderer clips integration to the disk's radial and angular support and uses up to three approximate transfer cells within each angular step. In lensed modes it applies the existing bounded redshift and beaming transform to cell emission using an approximate circular emitter frame. Local path length is evaluated with a static spatial metric outside the disk's inner boundary. Frequency-dependent opacity, exact comoving optical path length, retarded emission time and full relativistic radiative transfer are omitted. The straight-ray mode integrates the same medium with a Euclidean segment.
- **Procedural structure.** The coarse field uses periodic azimuth and log-radius coordinates. A trailing twist and geometry-aligned domain warp correlate broad density structures with smaller filaments. Fine variations and high-dissipation patches affect the source. Advected patches turn over and crossfade with no frame-random reset. Pixel footprint and accumulated shear filter unresolved scales. Turbulence here is procedural, with no MHD equations solved. [Example of an actual stratified MRI simulation](https://doi.org/10.1088/0004-637x/730/2/94)

## Files and rollback

- [plasma_disk.glsl](../cosmic_engine/shaders/plasma_disk.glsl) and [black_hole.frag](../cosmic_engine/shaders/black_hole.frag) define the plasma transfer and integration.
- [plasma.py](../cosmic_engine/plasma.py), [preview.py](../cosmic_engine/preview.py), [preview_options.py](../cosmic_engine/preview_options.py) and [the preview entry point](../cosmic_engine/__main__.py) configure the presets.
- [refinement.py](../tools/refinement.py), [review_disk.py](../tools/review_disk.py) and [test_plasma.py](../tests/test_plasma.py) cover capture, review and validation.

Select `--disk-preset legacy` for the previously accepted look. The untouched reference is also available at tag `phase5-baseline` in the [baseline Git bundle](../renders/refinements/BASELINE/01/phase5-baseline.bundle).

## Validation and before-and-after performance

The non-OpenGL suite passed 17 tests with four opt-in graphics tests skipped. The candidate shader compiled during the context probe. The probe then identified Intel Iris Xe and rejected it before rendering or timing. The current Codex session therefore has no acceptable candidate screenshot, motion sample, or performance metrics. The [earlier RTX 3050 baseline](../renders/refinements/BASELINE/01/rtx3050/manifest.json) measures 1.37–3.78 ms median GPU time per preset at 1280 × 720. A new same-session baseline is required for the candidate comparison. Cost and appearance acceptance remain open.

From regular desktop PowerShell run:

```powershell
.\.venv\Scripts\python.exe tools\review_disk.py
```

This produces matched legacy, conservative and cinematic captures at the nine existing 720p poses, a fixed-camera 30-frame PNG sequence and GIF through a texture turnover, and a matched 3840 × 2160 close-disk comparison. The tool checks for `RTX 3050` before measuring and locks the same exposure, camera, seed, timestamp and resolution for each comparison. See [the DISK-01 artifact directory](../renders/refinements/DISK-01/01/) for `suite-720p` and `detail-4k` once generated. Use `--out` to keep retries separate.

For a quick side-by-side interactive inspection without capture:

```powershell
.\.venv\Scripts\python.exe -m cosmic_engine --scene black-hole --lensing schwarzschild --look cinematic --disk-preset conservative
```

## Known limitations and potential regressions

The bounded transfer loop can increase GPU cost, particularly through long grazing paths. Thin edges and narrow relativistic images may still undersample the medium. The fixed-angle footprint is only an estimate in strongly lensed regions. The exactly radial ray shortcut used by the existing integrator bypasses disk transfer. Maximum shear, apparent brightness, and local motion after patch turnover still require independent visual review. The prior look remains the default until the owner accepts an improvement.
