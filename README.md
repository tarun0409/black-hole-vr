# Cosmic Engine

Cosmic Engine is a code-driven graphics project for immersive astronomical videos. The interactive preview opens a procedural universe with stars, distant galaxies and nearby dust.

For a new session, start with the [project handoff and decision history](snapshots.md). It identifies the accepted renderer, the latest experiment and the next review decision.

For the standalone face-on accretion experiments, see the [DISK-01 / 03 preview and RTX capture commands](docs/DISK-01-03.md#reproduce-on-the-rtx-3050) and the [DISK-01 / 04 five-minute study](docs/DISK-01-04.md#reproduce-on-the-rtx-3050).

## Windows setup

From the repository root in PowerShell, with Python 3.12 and a desktop driver supporting OpenGL 3.3 or newer:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m cosmic_engine --size 1280x720
```

Reuse the existing virtual environment if it is already present. The install command needs access to the Python package index. If Codex blocks the connection, run the install and preview commands in a regular desktop PowerShell from this directory. Activation is optional.

The terminal prints `GL_VENDOR`, `GL_RENDERER` and `GL_VERSION`. An NVIDIA renderer string naming the RTX 3050 confirms the preview is using that GPU. The window title shows the current framebuffer resolution and a short average of interactive FPS and milliseconds per frame. Framebuffer dimensions count actual drawable pixels and can differ from the requested window dimensions. Use `--no-vsync` to request uncapped presentation. Close the window when finished.

## Universe controls

The camera starts still. Use `--pan` to turn right automatically at 12 degrees per second. The title shows yaw and pitch so you can check whether the camera is turning.

| Control | Action |
| --- | --- |
| Click and drag | Look around |
| Arrow keys | Look left, right, up or down |
| W / S | Move forward or backward |
| A / D | Strafe left or right |
| Q / E | Move down or up relative to the camera |
| R | Reset position and orientation |

Use `--seed 42` to select the star layout and `--fov 65` to set the vertical field of view in degrees. Use `--scene waves` to run the original Phase 0 preview.

## Black hole preview

```powershell
.\.venv\Scripts\python.exe -m cosmic_engine --scene black-hole --size 1280x720
```

The camera starts pointed at the disk, whose texture rotates continuously. The usual camera controls also work in this scene.

| Option | Default | Effect |
| --- | --- | --- |
| `--exposure` | 0 | Brightness of the whole scene before tone mapping, in stops from −8 to +8 |
| `--disk-luminosity` | 1 | Disk emission multiplier from 0 to 20 |
| `--disk-outer-radius` | 18 | Outer disk radius from 8 to 40 gravitational radii |
| `--disk-inclination` | 68 | Tilt in degrees from 0 (face-on) to 85, as seen from the reset pose |
| `--lensing` | `fast` | Choose `off` for the original straight-ray view, `fast` for coarse ray tracing or `schwarzschild` for higher-accuracy ray tracing |

To review the higher-accuracy lensing mode:

```powershell
.\.venv\Scripts\python.exe -m cosmic_engine --scene black-hole --lensing schwarzschild --size 1280x720
```

Both lensing modes bend rays around a nonrotating black hole. The far side of the thin disk becomes visible above the shadow, and more strongly bent rays can produce additional images. See [physics and approximations](docs/PHYSICS.md) for the physical inputs and rendering limits.

To preview the experimental DISK-01/05 disk field, add `--look cinematic --disk-flow F --disk-flow-mapping C`. Two optional flags change the result:
- `--disk-flow-temperature-exponent 0.125` gives the restrained colour response.
- `--exposure -1` gives the recommended display headroom.

`--disk-flow F2` selects the multi-scale experiment. Without these flags the accepted disk renders unchanged. See [DISK-01-05.md](docs/DISK-01-05.md).

The DISK-01/06 candidate adds `--disk-flow-palette amber --tone-curve wide-shoulder --exposure -0.5` to F2 with mapping C and temperature exponent 0.125.
- **Palettes.** `--disk-flow-palette` also accepts `neutral`, `warm` and `blackbody`. Every palette keeps the emitted luminance. For `blackbody`, set the assumed peak temperature in kelvin with `--disk-flow-blackbody-peak`.
- **Tone curves.** `--tone-curve photographic` is the alternative highlight curve.

See [DISK-01-06.md](docs/DISK-01-06.md).

DISK-01/07 adds the experimental morphology field `--disk-flow O`. It keeps F2's large scales and adds nested, sheared, finite-length filaments. Use it with the V7 display flags above and `--disk-flow-size 4096` for native 4K detail. Generating it takes about 1 s per frame at 4096² (see O-fast below). The fields `K-grad`, `K-ridge`, `K-warp`, `K-gabor`, `L`, `L2`, `L3` and `L3-dense` are recorded experiments. See [DISK-01-07.md](docs/DISK-01-07.md).

DISK-01/08 adds experimental fields, all non-default:
- **`--disk-flow O-fast`** gives exactly O's field, bit for bit, about eight times faster: 34 ms at 2048², about 120 ms at 4096². It uses per-timestamp filament records and a candidate index.
- **`--disk-flow O-B`** adds more local diversity: a short-lived share of fine filaments, orientation domains, and shorter meso filaments.
- **`--disk-flow O-E` and `O-BE` with `--disk-flow-mapping E`** share the local flux between a broad thermal part and an intermittent, dissipation-like part. Set its share with `--disk-flow-detail-gain` (for example 0.40) and use `--disk-flow-temperature-exponent 0.25` for the thermalized temperature law.
- **`--disk-flow-palette ember`** is an artistic deeper-amber grading.

See [DISK-01-08.md](docs/DISK-01-08.md).

DISK-01/09 adds wide-search presets (`O-fast-wide`, `O-B-wide`, `O-BE-wide`; ±5 rows and ±9 cells, which removes rare filament truncation) and the palettes `amber35` and `amber45`. The recommended review configuration, D09, is `--disk-flow O-BE-wide --disk-flow-size 4096 --disk-flow-mapping E --disk-flow-detail-gain 0.30 --disk-flow-temperature-exponent 0.25 --disk-flow-palette amber35 --tone-curve wide-shoulder --exposure -0.5`. Its 60 FPS 180° shutter is in `tools/flow09_shutter.py`. See [DISK-01-09.md](docs/DISK-01-09.md).

The default `--disk-preset legacy` preserves the accepted Phase 5 disk. The experimental `--disk-preset conservative` and `--disk-preset cinematic` use a finite-thickness disk with sheared procedural plasma. See the [DISK-01 review report](docs/DISK-01.md) for the controls, model assumptions and RTX comparison command.

## Falling observer preview

```powershell
.\.venv\Scripts\python.exe -m cosmic_engine --scene infall --size 1280x720
```

The camera follows an automatic radial fall. The title shows the radius in gravitational radii and the observer's proper time in units of GM/c³. The event horizon is at 2 gravitational radii and the default preview crosses it about 19 seconds after launch.

- **B** turns the view 180°. Look back near the crossing to see light from outside the black hole.
- **Space** pauses or resumes the fall. **R** restarts it.
- Drag or use the arrow keys to look around. Translation follows the fall trajectory.
- `--fall-rate 1` gives one unit of proper time per playback second. The default is 4.

The infall scene uses the higher-accuracy Schwarzschild integrator and ends at 0.75 gravitational radii. The front view can go dark before the horizon while the sky is still visible behind the observer.

### Cinematic pacing preview

```powershell
.\.venv\Scripts\python.exe -m cosmic_engine --scene infall --size 1280x720 --video-minutes 5 --preview-speed 30
```

The five-minute cut crosses the horizon at 4:00 and spends the final minute inside. The 30× preview runs in 10 seconds and crosses at 8 seconds. Remove `--preview-speed 30` to watch at the intended pace. The window title shows both video progress and observer proper time. Use **B** to turn toward the exterior sky. The timeline accepts 5–10 minutes for pacing comparisons.

For cinematic review with the optional ambient score, run at playback speed:

```powershell
.\.venv\Scripts\python.exe -m cosmic_engine --scene infall --size 1280x720 --video-minutes 5 --audio
```

The timed cut starts at 60 gravitational radii and uses the cinematic tone map, color grade and bloom. Use `--fall-start 30` to match the closer starting pose of the physics preview. Adjust global exposure with `--exposure`, bloom strength with `--bloom` (default 0.16), or switch to `--look baseline` for a display-only comparison at the same pose. The stationary black hole uses the baseline by default and accepts `--look cinematic` for comparison.

The optional procedural score is a low drone with audible upper harmonics and a quieter camera-relative cue. The timed cut fades in over the first two video seconds. Use `--audio-volume 1` for maximum app volume (default 0.8). The terminal reports the audio backend when `--audio` is enabled. The accelerated preview speeds up the picture timeline while the loop plays at its normal pitch.

### Waypoint Station narration

```powershell
.\.venv\Scripts\python.exe -m cosmic_engine --scene infall --video-minutes 5 --audio --narration
```

`--narration` introduces the fictional target Vesper and schedules Rao’s calls at 0:25, 1:40, 3:40, 4:08 and 4:45 in the five-minute cut. The last two are onboard recordings and there is no voice at 4:00. The ambient score drops while Rao speaks. At normal speed the preview uses a Windows desktop voice, with a band-limited radio effect. If Windows cannot render the voice, the terminal reports the failure and the preview displays the calls as timed captions. Accelerated playback also uses captions.

Use `--narration-dir PATH` to audition recorded performances. Start with a single `rao-1.wav` for the 0:25 cue. The other calls appear as captions until you provide `rao-2.wav` through `rao-5.wav`. Use dry mono or stereo 16-bit PCM WAV. The preview applies compression, radio filtering, and brief static at the edges of each call. The script lives in [narration.py](cosmic_engine/narration.py).

For the first take, read: “Descent, Waypoint. Rao here. You’re lined up on Vesper. The gold band ahead is the disk.” Use short pauses and a steady speaking pitch. Aim for about 10 seconds.

## Offline production renderer

`cosmic_engine.offline` renders film frames through the same scene code as the preview, with a motion-blur shutter, sub-pixel supersampling and resumable output. Choose a named preset. `D09-S1-R3` is the accepted production disk and standard for development comparisons (D09 material, 60 FPS 180° shutter with 4 to 16 samples, 2×2 supersampling, adaptive field reuse). `legacy` reproduces the Phase 5 reference. The interactive preview retains its existing default. See the [Schwarzschild optics audit](docs/LENS-01-01.md).

Experimental and off by default: `--set lens_footprint=point` carries each pixel's footprint through the lens map. It integrates the sky correctly next to the black hole's shadow and renders stars as point sources whose lensed images keep their size and carry the magnified flux. It costs about twice production per scene pass. Independent review accepted it as the development comparison configuration (D09-S1-R3 with `lens_footprint=point`); the presets and the interactive default are unchanged. [Report](docs/LENS-01-02.md)

Experimental and off by default (LENS-01/03): `--set lens_disk=line-emission-x` maps each pixel's footprint onto the accretion disk through the same lens map, so strongly lensed and higher-order disk images are filtered over their real (often hundreds of times longer) footprint. The emission is evaluated along the footprint, the edges are averaged over it, and samples whose footprint is not linear are rendered again, subdivided. `lens_disk=line-emission` is the one-pass version, at nearly the cost of `lens_footprint=point`. `lens_footprint=point-strip` corrects the point-star mean where lensing compresses the sky in both directions. Independent review accepted these and completed I2. The maintained configurations are the previous reference (`point`, disk off), the economical one (`point-strip` + `line-emission`) and the final-quality I2 reference (`point-strip` + `line-emission-x`). [Report](docs/LENS-01-03.md)

Diagnostic and non-default (RING-01/01): `--set ring_view=order-2` (or `order-1`, `order-3`, `order-4`, `order-5+`, `disk`, `sky`, `stars`, `diffuse`, `classification`, `critical`, `order-map`) shows what each pixel's light is made of: the disk light of each crossing of the disk plane, the lensed sky, the fate of each ray or the critical curve. The parts sum to the normal image. [Shadow and photon-ring audit](docs/RING-01-01.md)

Experimental, non-default (RING-01/02): `--set lens_footprint=point-strip lens_disk=line-emission-xg-exact` integrates samples within the third-order band of the critical curve by graded sub-sampling (32 x 2 per S1 sample; `line-emission-xg-fine-exact` 64 x 4). It is slower near the hole. [Higher-order integration](docs/RING-01-02.md)

Experimental, non-default (RING-01/03): `lens_disk=line-emission-xgt-exact` uses the same graded sub-samples, but takes each escaping sub-sample's disk crossings from a per-frame float64 orbit table instead of the float32 geodesic. `line-emission-xgt-qq-exact` (64 x 16 per S1 sample) is the recommended final-quality budget, at 1.4–4.2× `xg`'s frame time. The tables are built in parallel on the CPU, about 30 s per 16-sample frame. [Orbit tables](docs/RING-01-03.md)

Experimental, non-default (SKY-01/01): `--set sky_model=sky01` replaces the background with a population-model sky.
- **What it is:** a fictional disk galaxy seen from inside its disk, with 1.06 million catalogue stars, unresolved light, dust lanes and a neighbouring galaxy, treated as a celestial sphere at infinity.
- **First use** generates and caches the model, which takes about 8 minutes.
- **`sky01-geo`** turns frequency factors off, for diagnostics.

[Background universe](docs/SKY-01-01.md)

Experimental, non-default (SKY-01/02, under review): `--set sky_model=sky02` adds:
- consistent resolved/unresolved accounting;
- a structured neighbour spiral, placed clear of the galactic band;
- exact evaluation of the 4,096 brightest stars near the critical curve;
- stable star kernels in graded pixels.

`sky02g` adds the developmental sky-to-disk ratio (×2.83, sky only). The bright-star hybrid costs 2.4–4.2× per 8K frame in the strong field. [Sky iteration 02](docs/SKY-01-02.md)

SKY-01/03 (accepted; I4 complete) froze sky02 and sky02g (`tools/sky02_control.py verify sky02`) and validated them. `sky02p` is a non-default experiment, a significance-gated hybrid that was not adopted. [Sky iteration 03](docs/SKY-01-03.md)

Experimental, non-default (LIGHT-01/01, accepted as a development candidate): spectral transport.
- `--set sky_model=sky02gs` (or `sky02s`) shifts every sky source as a reddened blackbody through compact spectral tables, instead of the RGB approximation.
- `--set disk_spectral=D2 disk_t_peak=29000` gives a thermal Page–Thorne disk.
- `--set scene_f32=true` gives a float32 scene target.

[Spectral transport](docs/LIGHT-01-01.md)

Experimental, non-default (CINEMA-01/03, accepted): `--preset I6-REF` is the I6 development reference: the look of `I6-R1`, a 10-bit master (`--encode hevc-light10`) and a separate delivery code (`--set delivery=srgb-bt709`, `power22` or `bt1886`). [Consolidation](docs/CINEMA-01-03.md), [playback tests](docs/PLAYBACK-TEST.md)

Temporal validation (TEMPORAL-01/01, accepted): `tools/temporal01.py windows` builds 64-sample references on native 8K crops; `tools/temporal01_freeze.py verify` replays the frozen I6 temporal baseline. [Report](docs/TEMPORAL-01-01.md)

Boundary refinement and production workflow (TEMPORAL-01/02, accepted): `--preset I7-DEV` (the I7 development configuration, TEMPORAL-01/03; equivalent to `--preset I6-REF --set field_reuse=exact boundary_total=32`) refines the shadow boundary with 32 samples per frame and replaces R3 with the exact disk field; `python -m cosmic_engine.production run|status|verify|assemble --preset I7-DEV ...` renders recoverable FFV1 segments, encodes content-checked closed-GOP delivery batches (x265 `frame-threads=1:pools=8`: 12.2 GiB committed at 8K; close memory-heavy applications) and assembles the tagged film. [Report](docs/TEMPORAL-01-02.md), [consolidation](docs/TEMPORAL-01-03.md)

Experimental, non-default (CINEMA-01/02, accepted): `--preset I6-R1` is the refined presentation: highlights that approach white, a dark-surround contrast, a 40% white balance and 4.5% glare. [Refinement and delivery](docs/CINEMA-01-02.md)

Experimental, non-default (CINEMA-01/01, accepted): `--preset I6-DEV` is I5-B through the new presentation: spherical energy-conserving glare, a half-way white balance and a balanced tone curve. `--set cinema_look=C0` (physical colour), `C2` (neutral disk) or `C3` (warm, artistic) changes the palette; `output_bits=10` with `--encode hevc-master10` gives 10-bit video. [Post-processing](docs/CINEMA-01-01.md)

Experimental, non-default (LIGHT-01/03, accepted): `--preset I5-B` is the physical reference (10⁹ solar masses at 3% of Eddington, bounded thermal material, stellar atmospheres); `I5-C` is the 10¹⁰ solar-mass alternative. [Spectral consolidation](docs/LIGHT-01-03.md)

Experimental, non-default (LIGHT-01/02, accepted): `--set sky_model=sky02ga disk_spectral=D2 disk_t_peak=29225 disk_flux_power=2 disk_limb=true disk_part_g=true disk_radiance_filter=true scene_f32=true` is the refined candidate, with stellar atmospheres and the D5 thermal material. [Physical sources](docs/LIGHT-01-02.md)

```powershell
.\.venv\Scripts\python.exe -m cosmic_engine.offline --preset D09-S1-R3 --shot cut-14rg --out renders\film\cut-14rg --require-renderer "RTX 3050"
```

This writes one PNG and one JSON sidecar per film frame; rerunning skips finished frames. Add `--encode "hevc-master,h264-preview@3840x1920"` to stream frames to FFmpeg instead (an 8K HEVC master and a 4K H.264 preview, both tagged as monoscopic 360° video), with no image files. Override any setting with `--set`, for example `--set projection=perspective width=1920 height=1080` or `--set field_reuse=exact`. `--frames FIRST STOP` renders part of a shot. Shots are `distant`, `intermediate`, `cut-14rg`, `close-disk`, `ramp`, `strong-field`, `photon-sphere`, `late` and `interior-aft`. FFmpeg must be on `PATH` for `--encode`. See the [iteration 10 report](docs/DISK-01-10.md).

## Tests

For fixed-pose screenshot capture, GPU timing and side-by-side comparisons, see the [visual regression baseline](docs/VISUAL_BASELINE.md).

```powershell
.\.venv\Scripts\python.exe -m pytest
```

To include the Schwarzschild and horizon-crossing shader validation on a desktop with an OpenGL driver:

```powershell
$env:COSMIC_TEST_OPENGL = '1'
.\.venv\Scripts\python.exe -m pytest
Remove-Item Env:COSMIC_TEST_OPENGL
```

The same non-graphics tests can run before package installation:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The vertex shader covers the window with one triangle. In the universe preview, the fragment shader builds a viewing ray for each pixel. The starfield uses the ray's world direction, so stars stay fixed in the sky as the camera turns. Nearby dust also uses camera position, so moving can change its apparent position relative to the stars.

See [project status](docs/PROJECT_STATUS.md), [vision](docs/PROJECT_VISION.md), [roadmap](docs/ROADMAP.md), [decisions](docs/DECISIONS.md), [physics](docs/PHYSICS.md) and [benchmarks](docs/BENCHMARKS.md).
