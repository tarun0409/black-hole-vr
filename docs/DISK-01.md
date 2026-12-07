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

The non-OpenGL suite passed 17 tests, with four opt-in graphics tests skipped. The owner completed the captures on the RTX 3050, driver 576.28. Verified every image hash, the paired settings and sampling protocol, and nine pixel-identical legacy stills against the earlier RTX reference. Both candidate modes retain the main lensed arc and a thin secondary image in the matched views. The conservative outward-facing interior frame matched the baseline; the thicker cinematic volume became visible near the lower edge of that frame.

All three 30-frame sequences were delivered. Across the 3.8-second texture turnover, the whole-frame mean absolute RGB delta was 0.737 for conservative and 1.320 for cinematic on an 8-bit scale. Both fall within their respective sequence's adjacent-frame ranges. This is evidence against a full-frame pop in the sampled transition. Fine-scale tracking and obvious visible shear still require qualitative review.

| RTX 3050 sample | Legacy GPU ms | Conservative GPU ms | Cinematic GPU ms |
| --- | ---: | ---: | ---: |
| 720p, median across nine preset medians | 2.759 | 5.335 | 6.991 |
| 720p, close disk | 2.723 | 9.604 | 12.105 |
| 720p, edge-on | 3.786 | 6.599 | 8.279 |
| 4K, close disk | 20.339 | 80.402 | 103.504 |

The 4K close-up ran at 52.65, 12.33 and 9.69 offscreen FPS respectively, with median CPU submission of 0.055, 0.071 and 0.063 ms. WDDM reported the same dedicated allocation for all three modes at each size: 31.42 MiB at 720p and 189.18 MiB at 4K. These are brief render-only tests with no presentation, readback or encoding. They do not establish sustained video throughput.

### Visual assessment

The face-on candidate views show more irregular structure. The matched close-up is less convincing: a broad blue-white patch loses visible detail even at 4K, and the edge-on disk has blunt, slab-like outer ends. The horizon and interior-limb views are also softer. Layer integration and highlight compression are plausible contributors to the washout, but neither was isolated in this run. On this evidence, iteration 01 falls short of the high-resolution detail criterion and is not ready to replace the accepted disk.

## Review artifacts

- [Nine-preset overview](../renders/refinements/DISK-01/01/overview.png) and [native-pixel 4K detail crops](../renders/refinements/DISK-01/01/4k-detail-crops.png).
- [Legacy motion](../renders/refinements/DISK-01/01/suite-720p/before/close-disk-motion.gif), [conservative motion](../renders/refinements/DISK-01/01/suite-720p/conservative/close-disk-motion.gif), and [cinematic motion](../renders/refinements/DISK-01/01/suite-720p/cinematic/close-disk-motion.gif). The PNG sequences adjacent to the GIFs retain the original pixels.
- [720p paired metrics, conservative](../renders/refinements/DISK-01/01/suite-720p/paired-conservative/comparison.json) and [cinematic](../renders/refinements/DISK-01/01/suite-720p/paired-cinematic/comparison.json). [4K paired metrics, conservative](../renders/refinements/DISK-01/01/detail-4k/paired-conservative/comparison.json) and [cinematic](../renders/refinements/DISK-01/01/detail-4k/paired-cinematic/comparison.json). Side-by-side stills sit next to these JSON files.
- [Iteration 01 Git bundle](../renders/refinements/DISK-01/01/disk-01-iteration-01.bundle), candidate commit `70a9d57`. The renderer remained unchanged during this evidence review.

## Reproduction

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

The transfer loop increased GPU time, particularly in the close view. Thin edges and narrow relativistic images may undersample the medium. The fixed-angle footprint is only an estimate in strongly lensed regions. The exactly radial ray shortcut used by the existing integrator bypasses disk transfer. Any next iteration should isolate the material and tone response before adding texture contrast, and test the radial edge taper independently. The prior look remains the default pending explicit acceptance or further refinement instructions.
