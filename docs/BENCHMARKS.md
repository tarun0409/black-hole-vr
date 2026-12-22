# Benchmarks

## SCIENCE-01 iteration 16 (2026-12-22, RTX 3050, GL_RENDERER checked)

Details: [SCIENCE-01-16.md](SCIENCE-01-16.md) sections 8 and 11. `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, `3.3.0 NVIDIA 576.28`; no other GPU or CPU job during the display run.
- **Display (presentation, not GPU execution time):** `tools/science08/replay08.py` unchanged, 2048 x 1024, look I6, srgb-bt709, 10-bit, 16 presentations per state, four states, 3 min 54 s; median repeat 172-223 ms, first call 172-466 ms; process peak 1.48 GiB working set, 1.92 GiB commit; 3.75 of 4.00 GiB video memory free.
- **Coupled atmosphere (NumPy, one thread per process, nine at once):** median 30 s per state, 6 s to 16 min; 397 jobs in 2 h 31 min, with four more processes on the last 110.
- **Not measured:** GPU execution time alone; interactive frame intervals (no change to the interactive renderer).

## SCIENCE-01 iteration 15 (2026-12-22, RTX 3050, GL_RENDERER checked)

Details: [SCIENCE-01-15.md](SCIENCE-01-15.md) section 11. `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, `3.3.0 NVIDIA 576.28`; no other GPU or CPU job during the display run.
- **Display (presentation, not GPU execution time):** `tools/science08/replay08.py` unchanged, 2048 x 1024, look I6, four states, 15 kinds, about 3 min; median repeat 153-216 ms; process peak 1.48 GiB working set.
- **Offline throughput (CPU):** one coupled atmosphere (about 415 depths x 200-350 frequencies, Newton) 7-40 s on one thread, up to 90 s at the inner edge; 381 states with structures and tables in 26 min, nine at a time; 72 V jobs of 200-240 rays in 3 min 38 s, eight at a time.
- **Not measured:** GPU execution time alone; interactive frame intervals (no change to the interactive renderer).

## SCIENCE-01 iteration 14 (2026-12-22, RTX 3050, GL_RENDERER checked)

Details: [SCIENCE-01-14.md](SCIENCE-01-14.md) section 11. `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, `3.3.0 NVIDIA 576.28`; no other GPU or CPU job during the display run.
- **Display (presentation, not GPU execution time):** `tools/science08/replay08.py` unchanged, 2048 x 1024, look I6, four states, 15 kinds, 3 min 15 s; median repeat 155-179 ms; process peak 1.48 GiB working set.
- **Offline throughput (CPU):** thermal balance 5-17 s per radius (one thread), 90-280 s at the inner edge with a shared CPU; eight 39-radius table sets about 2 h in parallel; re-weighting 63 saved states under 1 min; spectral V about 0.15 s per ray with the per-ray set-up cached (1.5 s before, identical results).
- **Not measured:** GPU execution time alone; interactive frame intervals (no change to the interactive renderer).

## SCIENCE-01 iteration 13 (2026-12-21, RTX 3050, GL_RENDERER checked)

Details: [SCIENCE-01-13.md](SCIENCE-01-13.md) section 10. `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, `3.3.0 NVIDIA 576.28`; two single-threaded CPU ray jobs ran during the display run (wall time not a clean benchmark).
- **Display (presentation, not GPU execution time):** `tools/science08/replay08.py` unchanged, 2048 x 1024, look I6, srgb-bt709, 10-bit, 14 presentations per state, four states, 3 min 06 s; median repeat 170-207 ms, first call 164-466 ms; process peak 1.28 GiB working set, 1.77 GiB commit; 3.93 of 4.00 GiB video memory available.
- **Offline throughput (CPU):** /12 structure about 30 s (3,000 points, one BLAS thread; oversubscribed BLAS took 15 min and was stopped); source tables 39 radii x 110 wavelengths x 16 angles in 13-17 min per structure (four in parallel, one thread each); band tables < 10 s; screen 4 cases x 7 states at N 384 in 3 min; film 3 cases x 21 states at N 768 in 19 min (with a concurrent map bake); spectral V about 3 s per ray; atm13 map tracing 9-60 s per state (477 s for 12).
- **Not measured:** GPU execution time alone; interactive frame intervals (no change to the interactive renderer); the depth survey, reviewer table, spectra and skinmu refinement were not timed separately.

## SCIENCE-01 iteration 12 (2026-12-21, RTX 3050, GL_RENDERER checked)

Details: [SCIENCE-01-12.md](SCIENCE-01-12.md) section 10. `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, `3.3.0 NVIDIA 576.28`; no other GPU or CPU job during the display run.
- **Display (presentation, not GPU execution time):** `tools/science08/replay08.py` unchanged, 2048 x 1024, look I6, srgb-bt709, 10-bit, 14 presentations per state (13 kinds and the original), four states, 3 min 34 s; median repeat 173-207 ms, first call 167-463 ms; process peak 1.32 GiB working set, 1.79 GiB commit; 3.93 of 4.00 GiB video memory available.
- **Offline CPU tracer (throughput):** atm12 (MSVC `/O2 /openmp /fp:precise`, 14 threads). `rays` survey at N 768: 21 states 331-639 s including the reduction (trace 10-22 s per state); 41 states 702-723 s; N 1536 run alone 38-65 s per state. Map trace 4096 x 2048 rays: 32-274 s per state (14 r_g slowest).
- **Vertical structure (NumPy, one thread):** reduced-column 199-row tables about 3-6 min each with continuation.
- **Not measured:** GPU execution time alone; interactive frame intervals (no change to the interactive renderer).

## SCIENCE-01 iteration 11 (2026-12-21, RTX 3050, GL_RENDERER checked)

Details: [SCIENCE-01-11.md](SCIENCE-01-11.md) section 9. `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, `3.3.0 NVIDIA 576.28`; no other GPU or CPU job during the display run.
- **Display (presentation, not GPU execution time):** `tools/science08/replay08.py` unchanged, 2048 × 1024, look I6, srgb-bt709, 10-bit, 12 presentations per state (11 kinds and the original), four states, 2 min 32 s in all; median repeat 155-173 ms, first call 152-441 ms; process peak 1.20 GiB working set, 1.65 GiB commit; 3.93 of 4.00 GiB video memory available.
- **Offline CPU tracer (throughput, mostly with other CPU jobs running):** atm11 (MSVC `/O2 /openmp /fp:precise`, 14 threads). `rays` survey per state at N 768: 9-24 s (12-13 s with less contention); 21 states 354-712 s including the reduction; 41 states 774-943 s; N 1536 run alone 35-53 s per state. Map trace 4096 × 2048 rays: 27-273 s (tabulated, 14 r_g slowest), 11-22 s (analytic Gaussian).
- **Vertical structure (NumPy, one thread):** relaxation of 199 rows at n = 6,000 about 1-2 min per support law with continuation; row-matched skin table about 20 min (24 warm bisections).
- **Not measured:** GPU execution time alone; interactive frame intervals (no change to the interactive renderer).

## SCIENCE-01 iteration 10 (2026-12-20, RTX 3050, GL_RENDERER checked)

Details: [SCIENCE-01-10.md](SCIENCE-01-10.md) section 7. `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, `3.3.0 NVIDIA 576.28`; nothing else on the GPU (nvidia-smi 0 MiB before), 58-60 °C.
- **Display (presentation, not GPU execution time):** `tools/science08/replay08.py` unchanged, 2048 × 1024, look I6, srgb-bt709, 10-bit, 7 kinds per state, five states; median repeat 154-175 ms, first call 155-438 ms; process peak 0.88 GiB working set, 1.1 GiB commit; GL_NVX 3.93 of 4.00 GiB available; eviction counter unchanged during the run (15,875, system total).
- **Offline CPU tracer (throughput):** MSVC `/O2 /openmp /fp:precise`, 14 threads. `rays` survey per state at N 768: tabulated Gaussian 3.5-7.9 s, solved profile with skin splitting 6.4-15.2 s (21 states 245 s against 354 s including the reduction); map trace 4096 × 2048 rays: 3-13 s (Gaussian profiles), 9-138 s (solved; 14 r_g slowest). Vertical solve, 199 rows: about 40 s (NumPy).
- **Not measured:** GPU execution time alone.

## SCIENCE-01 iteration 09 (2026-12-20, RTX 3050, GL_RENDERER checked)

Details: [SCIENCE-01-09.md](SCIENCE-01-09.md) section 8. `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, `3.3.0 NVIDIA 576.28`; nothing else on the GPU (nvidia-smi 0 MiB before the run).
- **Display (presentation, not GPU execution time):** `tools/science08/replay08.py` unchanged, 2048 × 1024, look I6, srgb-bt709, 10-bit, 15 kinds per state, five states; median repeat 155–177 ms, first call 155–458 ms; process peak 1.52 GiB working set, 1.36 GiB commit; GL_NVX 3.93 of 4.00 GiB available; eviction counter unchanged during the run (15,547, system total).
- **Offline CPU tracer (throughput):** MSVC `/O2 /openmp /fp:precise`, 14 threads. `rays` survey with radial bins and crossings at N 768: 3.5–6.5 s per state; map trace 4096 × 2048 rays: 3–11 s per state and variant. Grids, probes and maps ran one at a time.
- **Not measured:** GPU execution time alone; GPU temperature.

## SCIENCE-01 iteration 08 (2026-12-20, RTX 3050, GL_RENDERER checked)

Details: [SCIENCE-01-08.md](SCIENCE-01-08.md) section 8. `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, `3.3.0 NVIDIA 576.28`; nothing else on the GPU, 59–61 °C.
- **Display (presentation, not GPU execution time):** `tools/science08/replay08.py` (replay06 presentation), 2048 × 1024, look I6, srgb-bt709, 10-bit, 11 kinds per state; median repeat 154–175 ms, first call 154–460 ms; process peak 1.2 GiB working set, 1.7 GiB commit; GL_NVX 3.93 of 4.00 GiB available; eviction counter unchanged (15,171, system total).
- **Offline CPU tracer (throughput):** MSVC `/O2 /openmp /fp:precise`, 14 threads. `rays` survey with diagnostics at N 768: 3.2–8 s per state (116 s for 21 states); N 3072: 60–100 s per key state; map trace 4096 × 2048 rays with four models: 7.9–16.2 s per state and variant. Reference probes shared the CPU with part of the grid, so times are indicative.
- **Not measured:** GPU execution time alone.

## SCIENCE-01 iteration 07 (2026-12-19, RTX 3050, GL_RENDERER checked)

Details: [SCIENCE-01-07.md](SCIENCE-01-07.md) section 8. `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, `3.3.0 NVIDIA 576.28`; nothing else on the GPU (nvidia-smi), 58–63 °C.
- **Display (presentation, not GPU execution time):** the /06 runner unchanged, 2048 × 1024, look I6, srgb-bt709, 10-bit; timed between `ctx.finish()` calls (upload, glare and present, float readback). Median repeat 154–171 ms, first call 154–429 ms; 57 s per five-state run. Working set peak 596 MiB, commit 1.16 GiB; GL_NVX 3.93 of 4.00 GiB available; eviction counter unchanged (14,801, system total).
- **Offline CPU tracer (throughput), two bases:** MSVC `/O2 /openmp /fp:precise`, 14 threads on 16 logical cores. `rays` survey at N 768: 0.8–3.3 s per state, 57 s for 21 states with the Python reduction; N 3072: 19–45 s per key state; map trace 4096 × 2048 rays, all models, both bases: 8.7–12.6 s per state (as /06: the basis adds no measurable cost). Single-threaded reference probes ran during the grid, so grid times are indicative.
- **Not measured:** GPU execution time alone (no timer queries).

## SCIENCE-01 iteration 06 (2026-12-19, RTX 3050, GL_RENDERER checked)

Details: [SCIENCE-01-06.md](SCIENCE-01-06.md) section 7. `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, `3.3.0 NVIDIA 576.28`; nothing else on the GPU.
- **Display (interactive-style presentation, not GPU execution time):** 2048 × 1024, look I6, srgb-bt709, 10-bit, through `cinema.PostProcessor`. Timed between `ctx.finish()` calls: upload of the linear frame, glare and present, float readback. Median of two repeats 160–194 ms per frame, the same for plane, surface and distributed disks (they arrive as images); first call 180–453 ms including allocation. 4 models × 5 states, 3 calls each.
- **Offline CPU tracer (throughput):** MSVC `/O2 /openmp`, 14 threads on 16 logical cores. One state's 4096 × 2048 ray map with all three models: 8.2–13.2 s. Survey of 21 states at N = 768: 30 s; N = 1024, step 0.01: 64 s (the first surveys shared the CPU with reference probes: upper bounds).
- **Memory:** working set peak 596 MiB, commit 1.16 GiB; GL_NVX 3.93 of 4.00 GiB VRAM available.
- **Not measured:** GPU execution time alone (no timer queries); any GPU implementation of the volume integral.

## SCIENCE-01 iteration 05 (2026-12-18, RTX 3050, GL_RENDERER checked)

No benchmark this iteration.
- **The steady control (I8-DEV with `disk_flux_power = 0`) at 2048 × 1024:** about 5–6 s per layer with 4 main times and 20–26 s with 16. These ran beside CPU surveys, so they are not timings.
- **The float64 surface reference:** CPU only, 2–6 min per 2048 × 1024 state for four surfaces with four processes in parallel, and 1–6 min per radius of the 512 × 512 sphere survey with six. Also not benchmarks.
- **Not done:** no native 8K renders.

## SCIENCE-01 iteration 04 (2026-12-18, RTX 3050, GL_RENDERER checked)

Details: [SCIENCE-01-04.md](SCIENCE-01-04.md) section 5. Native 7680 × 3840, frames 0, 4,509 and 24,975, one process per control, NVML whole-card sampling, driver counters read before the context closed. A CPU-only survey ran at the same time, so frame times (8.4–53 s) are not benchmarks.

| Control | Card peak | Driver evictions | Driver available, start → end | Max system commit |
| --- | --- | --- | --- | --- |
| C200 (cropped D3, I8-DEV) | 3,900 MiB | 14 | 1,462 → 231 MiB | 22.8 GiB |
| C200, uncropped D3 | 3,928 MiB | 126 | 1,270 → 197 MiB | 23.0 GiB |
| O563 (uncropped) | 3,899 MiB | 124 | 1,270 → 213 MiB | 23.2 GiB |

Uncropped D3 costs about 30 MiB of card headroom and many more evictions at 8K.

## SCIENCE-01 iteration 03 (2026-12-18, RTX 3050, GL_RENDERER checked)

Details: [SCIENCE-01-03.md](SCIENCE-01-03.md) sections 5 and 6. Native 7680 × 3840, full production sampling, complete elapsed time with readback, median of six warm frames from two separate processes. `combined` = `later` with `boundary_schedule = "fused"` and `boundary_buffers = "shared"`; its pixels equal `later`'s bit for bit.

| Observer (r_g) | pivot | later, separate | later, combined |
| --- | --- | --- | --- |
| 299 | 9.08 s | 9.05 | 7.48 |
| 60.5 | 8.51 | 8.49 | 6.87 |
| 45 | 8.69 | 9.83 | 7.63 |
| 14 | 10.23 | 11.30 | 9.16 |
| 5.2 | 14.59 | 15.69 | 13.54 |
| 5.07 (8 samples) | 23.80 | 25.94 | 21.65 |
| 5.03 | 42.33 | 46.83 | 38.19 |
| 4.97 | 42.82 | 47.28 | 38.62 |
| 2 | 49.39 | 53.57 | 45.02 |
| 0.76 | 53.63 | 57.91 | 49.36 |
| Peak device memory (of 4,096 MiB) | 3,893 MiB | 3,903 | 3,099 |
| Film, rendering (projected) | 149.2 h | 161.2 | 133.5 |
| Film, all stages (projected) | 210.9 h | 222.9 | 195.3 |

The saving comes from the schedule; the memory from the buffers. A `pivot` with the same schedule was not built; estimated at about 128 h of rendering.

## SCIENCE-01 iteration 02 (2026-12-17, RTX 3050, GL_RENDERER checked)

Details: [SCIENCE-01-02.md](SCIENCE-01-02.md) section 8. Native 7680 × 3840, full production sampling, complete elapsed time with readback, mean of two warm frames, one process per configuration. `later` = pivot plus a 43 MiB map for later images of the inner disk (opt-in); `later-full` keeps level 0 (171 MiB).

| Observer (r_g) | I8-DEV | pivot | later | later-full |
| --- | --- | --- | --- | --- |
| 299 | 8.95 s | 9.13 | 9.15 | 9.21 |
| 60.5 | 8.02 | 8.57 | 8.55 | 8.60 |
| 45 | 8.20 | 8.78 | 9.92 | 10.08 |
| 14 | 9.69 | 10.27 | 11.39 | 11.54 |
| 5.2 | 14.07 | 14.67 | 15.81 | 15.94 |
| 4.97 | 40.89 | 42.80 | 47.43 | 47.68 |
| 2 | 47.83 | 49.39 | 53.90 | 53.99 |
| 0.76 | 52.46 | 53.56 | 58.41 | 58.38 |
| Peak device memory (of 4,096 MiB) | 3,893 MiB | 3,893 | 3,903 | 3,878 |

Projected film: 205, 211, 224 and 225 h. Memory was sampled far more often than in iteration 01, hence the higher peaks; the driver fills and evicts even for I8.

## SCIENCE-01 iteration 01 (2026-12-17, RTX 3050, GL_RENDERER checked)

Details: [SCIENCE-01-01.md](SCIENCE-01-01.md) section 9. Native 7680 × 3840, full production sampling, complete elapsed time with readback, mean of two warm frames. Pivot = `disk_delay = "pivot"` (emission times, opt-in).

| Observer (r_g) | I8-DEV | Pivot |
| --- | --- | --- |
| 299 | 9.10 s | 9.26 |
| 190 | 8.82 | 9.12 |
| 60 | 8.63 | 9.08 |
| 14 | 9.82 | 10.43 |
| 5.2 | 14.21 | 14.85 |
| 4.5 | 42.27 | 44.21 |
| 2 | 48.63 | 49.59 |
| 0.76 | 52.91 | 54.12 |
| Peak device memory (of 4,096 MiB) | 3,762 MiB | 3,730 |

Projected film: 208 h with I8-DEV, 214 h with pivot (later stages at TEMPORAL-01/03's rates). Differences of 30 MiB are not significant.

## JOURNEY-01 iteration 04 (2026-12-16, RTX 3050, GL_RENDERER checked)

Details: [JOURNEY-01-04.md](JOURNEY-01-04.md) section 7. Native 7680 × 3840, schedule B, wall time per frame with display and readback; the second warm repeat after one cold frame. Control = D3 at 2048²; crop = the part of a 4096² D3 that the 200 r_g disk uses (`I8-DEV`); full = whole 4096² D3.

| Observer (r_g) | Control | Crop | Full 4096² |
| --- | --- | --- | --- |
| 190 | 8.72 s | 8.73 | 9.96 |
| 60 | 8.49 | 8.41 | 9.51 |
| 5.2 | 13.97 | 14.05 | 14.86 |
| 4.5 | 42.0 | 42.1 | 45.7 |
| 2 | 47.8 | 47.8 | 51.3 |
| 0.76 | 52.4 | 52.4 | 55.9 |
| Peak device memory, whole machine (of 4,096 MiB) | 3,730 MiB | 3,762 | 3,734 |

Film estimate for `I8-DEV`: 145 h of rendering, 207 h in all, 774 GB of full masters or 5.3 GB per batch with bounded retention. Post-render rates come from TEMPORAL-01/03. Provisional until I9–I11.

## JOURNEY-01 iteration 03 (2026-12-16, RTX 3050, GL_RENDERER checked)

Details: [JOURNEY-01-03.md](JOURNEY-01-03.md) sections 14 and 15. Native 8K, I7-DEV integration, schedule B, one frame per state, offline wall-clock (display and readback included). C200 = working 200 r_g disk; O563 = opaque to 563 r_g; D3 / D2+D3 = those domains at 4096².

| Observer (r_g) | C200 | O563 | C200, D3 at 4096² | C200, D2 and D3 at 4096² |
| --- | --- | --- | --- | --- |
| 300 (first frame) | 10.0 s | 9.1 s | 12.0 s | 12.1 s |
| 60 | 8.8 | 8.9 | 10.0 | 10.7 |
| 14 | 9.9 | 10.3 | 11.0 | 11.9 |
| 3 | 46.4 | 46.5 | 50.0 | 54.3 |
| 0.76 | 53.9 | 54.5 | 57.1 | 60.6 |
| Peak VRAM (of 4,096 MiB) | 3,738 MiB | 3,731 | 3,768 | 3,831 |

Estimated production of the 7.5-minute schedule B: 148 h of rendering, 210 h in all; masters 767 GB in full or 5.3 GB per batch with bounded retention. Provisional until I9–I11.

## JOURNEY-01 iteration 02 (2026-12-15, RTX 3050, GL_RENDERER checked)

Details: [JOURNEY-01-02.md](JOURNEY-01-02.md) section 17. Native 8K, I7-DEV integration, one frame per state, offline wall-clock (display and readback included). C200 = 200 r_g disk, D1 at 4096², prefilter, cool basis, hybrid scale.

| Observer (r_g) | Compact control | C200 | A400 |
| --- | --- | --- | --- |
| 60 | 7.9 s | 9.1 s | 8.5 s |
| 30 | 7.6 | 8.9 | 8.3 |
| 14 | 8.2 | 9.9 | 9.3 |
| 5.5 | 11.9 | 14.0 | 13.6 |
| 3 | 37.7 | 46.0 | 44.4 |
| 2 | 39.9 | 48.2 | 46.8 |
| 1 | 43.7 | 51.8 | 50.3 |
| Peak VRAM (of 4,096 MiB) | 3,167 MiB | 3,763 MiB | 3,652 MiB |
| Peak process commit | 5.15 GiB | 5.97 GiB | – |

The extra time is field and refinement-field generation; the scene pass is unchanged at 3 r_g.

## JOURNEY-01 iteration 01 (2026-12-15, RTX 3050, GL_RENDERER checked)

Details: [JOURNEY-01-01.md](JOURNEY-01-01.md) section 17. Offline wall-clock per frame (display and readback included); GPU time is not separated.

| Measurement | Value | Includes |
| --- | --- | --- |
| I7-DEV 8K, 30 / 14 r_g, compact disk (control) | 8.2 / 8.3 s | fields 1.05/0.56, scene 4.25/4.46, refinement fields 1.73/2.07, composite 0.42/0.54, readback 0.59 |
| I7-DEV 8K, 30 / 14 r_g, disk_extent 200 | 8.0 / 8.6 s | fields 1.42/1.06, scene 3.19/3.76, refinement fields 2.21/2.56, composite 0.43/0.54, readback 0.59–0.61 |
| Peak VRAM at 8K, control / extent 200 | 3,129 / 3,460 MiB | of 4,096 MiB |
| Peak process commit at 8K, control / extent 200 | 5.15 / 5.57 GiB | |
| I7-DEV 4096 × 2048, 1,000–14 r_g: control / 60 / 200 / 400 | 4.2–4.9 / 4.4–5.3 / 4.7–5.5 / 4.6–5.5 s | |
| I7-DEV 4096 × 2048, photon sphere: control / 60 / 200 / 400 | 21.5 / 23.7 / 25.1 / 25.1 s | |
| Peak VRAM at 4096 × 2048: control / 60 / 200 / 400 | 1,595 / 1,815 / 1,926 / 1,926 MiB | |
| Outer-domain initialisation (three domains) | about 30 s per process | morphology calibration and material maps |

## TEMPORAL-01 iteration 03 (2026-12-14, RTX 3050, GL_RENDERER checked)

Details: [TEMPORAL-01-03.md](TEMPORAL-01-03.md) sections 3–9. Wall-clock per frame unless stated; GPU time is not separated from CPU work here.

| Measurement | Value | Includes |
| --- | --- | --- |
| I7-DEV 8K render, distant (4 + 32 boundary samples) | 7.23–7.34 s | fields 0.61, scene 4.17, refinement fields 1.52, composite 0.35, readback 0.57 (display inside) |
| I7-DEV 8K render, photon sphere (16 + 32) | 37.3–37.8 s | fields 2.4, scene 26.2–26.7, refinement fields 7.6, composite 0.39, readback 0.6 |
| Boundary width at 32 samples, 14 r_g / photon sphere / horizon | k2 8.9/37.8/39.9; k4 9.7/39.6/42.1; k8 10.5/42.5/45.7 s | full frame; k4-64: 12.7/47.0/50.6 s |
| Ring references in the k = 8 band | 256 instants 36/115/131 s; 512 instants 65/198/228 s | full frame |
| Packing + hashing / FFV1 writing | 0.47–0.54 / 0.13–0.17 s | per 8K frame |
| Master full verification (decode + hash) | 2.11–2.19 s | FFV1 decode ≈ 1.65 s + pipe |
| Master later check (file SHA-256) | 0.022 s | |
| Delivery content check (master + 2 delivery decodes) | 4.4–4.75 s | pipe; a socket was 8x faster for one stream but failed under memory pressure |
| x265 CRF 12, frame threads 1 + pools 8 | 0.70 s (91 Mbit/s distant), 0.90 s (245 Mbit/s strong) | 12.06–12.22 GiB committed |
| x265 memory, distant 8K, CRF 12 | defaults 14.1–14.3 GiB; ft1 12.8; ft2 13.3; ft3 13.8; pools8 13.1; ft1+pools8 12.2; la10 12.5; ref2 14.2; bf2 13.6; light 10.4 | peak committed; defaults at 60 frames = 180 frames |
| Machine baseline commit (limit 27.9 GiB) | 15.4 GiB with the owner's applications, 11.0 GiB with Chrome closed | before any encoder |
| Renderer / FFV1 writer / FFV1 decoder memory | 5.15 / 2.58 / 5.2 GiB committed | |
| Re-render of 120 bounded-retention frames | 1,906 s | render + write + verify, bit-identical |
| Full GL suite (255 tests) | 354 s | after the window-lifetime correction |

Film estimate (not measured end to end): rendering 78–89 h, packing/writing 3.1 h, initial validation 10.5–11 h, encoding 3.5–4.5 h, content check 22–24 h; total ≈ 118–132 h. Masters ≈ 525 GB.

## TEMPORAL-01 iteration 02 (2026-12-13, RTX 3050, GL_RENDERER checked)

Full 8K panoramas through the I6-REF display (wall-clock per frame through readback; one renderer per process; `renders/refinements/TEMPORAL-01/02/fullsphere/*-timing.json`):

| Configuration | 14 r_g (4 samples) | Photon sphere (16) | Horizon (16) | Peak VRAM | Peak committed |
| --- | --- | --- | --- | --- | --- |
| production (frozen) | 5.3–5.8 s | 27.5 s | 28.9 s | 2,247 MiB | 4.1 GiB |
| exact field (production counts) | 5.6–6.0 s | 29.6 s | 31.1 s | 2,063 MiB | 4.1 GiB |
| exact 4 + geometric refinement ×8 | 8.3–8.8 s | 14.1 s | 15.3 s | 3,129 MiB | 5.2 GiB |
| **preferred: exact field + 32 boundary samples** | 8.3–9.0 s | 37.8 s | 40.0 s | 3,129 MiB | 5.2 GiB |
| exact field + refinement ×8 at every n | 8.3–8.9 s | 54.4 s | 59.1 s | 3,129 MiB | 5.2 GiB |
| 64-sample reference | 81.5–82.2 s | 117.1 s | 123.5 s | | |

Field update 0.15–0.26 s each; one masked refinement sub-sample 0.09–0.28 s whatever the flagged fraction (0.03–0.08% of the panorama); readback 0.55–0.63 s. Per-stage times were not GPU-synchronised in these runs. Production workflow render stage (distant, 180 frames, three 60-frame FFV1 segments): 5.7 s per frame rendering, 8.1 s with deep verification; renderer peak committed 4.25 GiB, FFV1 writer 2.58 GiB, 1.74 GB per 60 frames. Renderer creation 7.1–7.3 s.

Film estimate (rendering only, calibrated on TEMPORAL-01/01's model): production 61 h (51–64); preferred ~87 h (73–93); exact 4 + refinement ~53 h; plus ~11.5 h of master verification and 5–6.5 h of delivery encoding. Estimates, not measurements of the whole film.

x265 on 180-frame native 8K motion (`encode/*/summary.json`, CPU): standard 10-bit 0.99–1.30 s per frame, **14.2 GiB committed** (8.3 GiB at 24 frames: memory grows with sequence length; a 600-frame batch is unmeasured); light 0.64–0.76 s, 10.4 GiB. Page file 12.9 GB.

## TEMPORAL-01 iteration 01 (2026-12-12, RTX 3050, GL_RENDERER checked)

Production `I6-REF` 8K frames (offline throughput, unsynchronised phases; `renders/refinements/TEMPORAL-01/01/encode/*/source.json`): distant 6.0 s (4 samples), close disk 6.8 s (4), photon sphere 28.3 s (16), interior 32.0 s (16). Of these, readback 0.6 s, field regeneration 0.16–0.31 s, writing an FFV1 master 0.14 s; the rest is scene passes (one temporal sample = 4 spatial passes, 1.0–1.9 s). A full 8K scene pass (one spatial sample, measured synchronised with the diagnostic hooks compiled) costs 1.45× more inside the horizon than far out. VRAM 2,064 MiB.

Film estimate (18,000 frames, encoding excluded): 61 h with the production schedule (51–64 h), 30 h with 4 samples throughout, 110 h with 16 (`cost/film-estimate.json`).

Memory, peak committed: renderer 4.7–5.2 GiB; FFV1 writer 2.6 GiB; x265 8-bit CRF 16 5.7–6.3 GiB at 0.6–0.7 s per 8K frame; `hevc-master10` 8.3–8.5 GiB at 0.8–0.9 s; `hevc-light10` 9.5–9.7 GiB at 0.8–1.0 s per frame (CINEMA-01/03's 10.7 and 6.8 GiB were measured on a sliding picture; real motion reverses them); 4:4:4 light 12.2–12.5 GiB at 1.3–1.6 s. The light encoder grew the page file by up to 7.7 GB (2.5 GB left free on C:).

VRAM leak fixed: each OfflineRenderer closed in a process kept 331 MiB (pyglet shadow window); now 10 MiB after six.

## CINEMA-01 iteration 03

RTX 3050 (`GL_RENDERER` checked), driver 576.28 (`tools/cinema03_final.py bench`). 7680 × 3840, production schedule, warm frames, one process each, control first and last.

| | Frame, 14 r_g | Frame, photon sphere | Display step | of which glare | Readback | Peak GPU memory |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `I6-R1`, 8-bit (first / last) | 4.87 / 4.89 s | 26.89 / 26.86 s | 0.11 s | 99–101 ms | 0.04 s | 2,084–2,135 MiB |
| `I6-R1`, 10-bit | 5.29 s | 27.32 s | 0.11 s | 100–101 ms | 0.46 s | 2,196 MiB |
| **`I6-REF`**, 10-bit | 5.27 s | 27.26 s | 0.11 s | 102 ms | 0.45 s | 2,196 MiB |

**8K encoding on the CPU** (`tools/cinema03_encoder.py`): 48 frames of a sliding 8K picture, CRF 16.

| x265 settings | Committed memory | Time per frame | Size at 30 fps | Luma error, 8-bit codes |
| --- | --- | --- | --- | --- |
| 8 bits, current | 7.0 GiB | 0.21 s | 29 Mbit/s | 0.65 |
| 10 bits, `hevc-master10` | 10.7 GiB | 0.89 s | 27 Mbit/s | 0.46 |
| 10 bits, `hevc-light10` | 6.8 GiB | 0.78 s | 23 Mbit/s | 0.60 |

On 16 GB, `hevc-master10` at 8K grows the Windows page file by about 12 GB.

## CINEMA-01 iteration 02

RTX 3050 (`GL_RENDERER` checked), driver 576.28 (`tools/cinema02_final.py bench`). 7680 × 3840, production schedule, warm frames, one process each, control first and last.

| Preset | Frame, 14 r_g | Frame, photon sphere | Display step (glare) | Peak GPU memory |
| --- | ---: | ---: | ---: | ---: |
| `I6-DEV` | 4.88 s | 26.88 s | 0.107 s (95 ms) | 2,084–2,135 MiB |
| `I6-R1` | 4.89 s | 26.80 s | 0.107 s (95 ms) | 2,099 MiB |
| `I6-R1`, 10-bit | 5.31 s | 27.33 s | 0.108 s + 0.50 s readback | 2,064–2,214 MiB |

Two 8K x265 encoders at once failed on this computer (a broken encoder pipe; probably memory, not confirmed); encode one at a time.

## CINEMA-01 iteration 01

RTX 3050 (`GL_RENDERER` checked), driver 576.28 (`tools/cinema01_delivery.py bench`). I5-B, 7680 × 3840, production schedule, warm frames, one process each.

| Display | Frame, 14 r_g | Frame, photon sphere | Display step | GPU memory, peak |
| --- | ---: | ---: | ---: | ---: |
| Legacy | 4.92 s | 26.85 s | 0.027 s | 2,024 MiB |
| Cinema, 8-bit | 4.89 s | 26.84 s | 0.107 s | 2,084 MiB |
| Cinema, 10-bit | 5.35 s | 27.18 s | 0.109 s + 0.5 s readback | 2,064–2,150 MiB |

Not measured: the interactive viewport (display unchanged).

## LIGHT-01 iteration 03

RTX 3050 (`GL_RENDERER` checked), driver 576.28 (`tools/light03_final.py bench`). Conditions as LIGHT-01/02 below. Accepted first and last: drift ≤ 0.4%.

| Configuration | 14 r_g (4 samples) | Photon sphere (16) | Film end (16) | GPU memory |
| --- | ---: | ---: | ---: | ---: |
| Accepted (sky02g, D0, half float) | 4.32 s | 25.97 s | 31.23 s | 1,356 MiB |
| LIGHT-01/02's D5 | 4.95 s | 27.13 s | 31.42 s | 2,022 MiB |
| `I5-B` | 4.88 s | 26.96 s | 31.25 s | 2,024–2,032 MiB |
| `I5-B` with `line-emission-xgt-qq-exact` | 33.8 s | 260 s | – | 2,150–2,246 MiB |

One-time radial profile: 22 s per field, then cached. Not measured: the interactive frame interval.

## LIGHT-01 iteration 02

RTX 3050 (`GL_RENDERER` checked), driver 576.28 (`tools/light02_bench.py`). Conditions as LIGHT-01/01 below: 7680 × 3840, production schedule, warm frames, one process per measurement. Accepted first and last: drift ≤ 0.2%.

| Configuration | 14 r_g (4 samples) | Photon sphere (16) | Film end (16) | GPU memory |
| --- | ---: | ---: | ---: | ---: |
| Accepted (sky02g, D0, half float) | 4.32 s | 25.97 s | 31.22 s | 1,356 MiB |
| LIGHT-01/01 (sky02gs, D2, float32) | 4.79 s | 26.62 s | 30.93 s | 1,655 MiB |
| Refined sky, D2, float32 | 4.82 s | 26.62 s | 31.09 s | 1,723 MiB |
| Recommended: D5, radiance-filtered | 4.93 s | 27.05 s | 31.51 s | 2,022–2,030 MiB |

- **Shader lesson.** A 24-entry basis array kept for the whole shader cost 60–75% of the frame (14 r_g 8.2 s, photon sphere 43 s). Texture reads at the point of use cost nothing measurable.
- **One-sample 8K frames:** 0.41–0.68 s with the recommended configuration.
- **Not measured:** the interactive frame interval (default unchanged).

## LIGHT-01 iteration 01

RTX 3050 (`GL_RENDERER` checked), driver 576.28 (`tools/light01_bench.py`). D09-S1-R3 economical lensing (point-strip, line-emission-exact), production shutter, schedule and adaptive field reuse, 7680 × 3840 equirectangular, warm frames, end to end (scene time within 0.5–0.7 s of it).

| Configuration | 14 r_g (4 samples) | Photon sphere (16) | Film end (16) | GPU memory (renderer, 8K) |
| --- | ---: | ---: | ---: | ---: |
| accepted (sky02g, D0, half float) | 4.32 s | 26.0 s | 31.3 s | 1,356 MiB |
| float32 scene target | 4.52 s | 24.8 s | 28.7 s | 1,581 MiB |
| spectral sky (sky02gs), D0, half float | 4.62 s | 28.1 s | 33.7 s | 1,430 MiB |
| spectral sky + D2 disk, half float | 4.64 s | 28.0 s | 33.7 s | 1,430 MiB |
| candidate: spectral sky + D2 + float32 | 4.81 s | 26.7 s | 31.0 s | 1,655 MiB |

**Notes.**
- **Spectral cost.** On the same target, the spectral sky costs +7–8% (one 3D texture fetch per star kernel, per diffuse or mean sample and per galaxy component). The spectral disk costs nothing beyond that (one 1D fetch per crossing part).
- **float32 target.** It measured 4.6% slower at 4 samples and 5–9% faster at 16. That is within the run-to-run and run-order variation of these warm single-frame timings, so the float32 target shows no measurable time cost. Its memory cost is +225 MiB.
- **Tables.**

  | Table | GPU memory | CPU build (once, then cached) |
  | --- | --- | --- |
  | Source | 6.2 MiB | 30 s |
  | Two population tables | 24 MiB each | 129 s together |
  | Blackbody | 24 KiB | 0.015 s |

  Total GPU memory for the tables: 55 MiB.
- **Not measured separately:** the higher-order integration and the significant-star walk. Their code is unchanged; their spectral cost is the per-star lookup counted above.
- **Interactive frame interval:** not measured. The interactive default is unchanged.

One-sample frames (`tools/light01_hdr.py`, the HDR study) took 0.36–0.67 s at 8K in every configuration.

## SKY-01 iteration 03

RTX 3050 (`GL_RENDERER` checked), driver 576.28 (`tools/sky03_bench.py`). D09-S1-R3 economical, production shutter, schedule and adaptive field reuse, sky02g gain, warm frames.

| Candidate | Photon sphere 1920 × 960 | 14 r_g 1920 × 960 | Photon sphere 8K | 14 r_g 8K |
| --- | ---: | ---: | ---: | ---: |
| sky01 (SKY-01/02) | 0.68 s | – | 6.20 s | 1.79 s |
| capacity 0 (hybrid code, empty set) | 4.37 s | 0.99 s | 22.8 s | 4.05 s |
| exact 1,024 | 4.76 s | 1.03 s | – | – |
| exact 4,096 (reference) | 5.50 s | 1.14 s | 26.1 s | 4.31 s |
| exact 16,384 | 8.37 s | 1.52 s | 33.2 s | 4.86 s |
| P1 4,096 (ε 0.1) | 5.56 s | 1.12 s | – | – |

**Sky only** (8192 × 4096): 81–82 ms for every hybrid candidate, against 34 ms without the hybrid code.

**Timing-only shader variants** (photon sphere, 1920 × 960):

| Variant | Time |
| --- | ---: |
| exact | 5.50 s |
| walk capped at 8 cells | 2.23 s |
| plus an 8-entry duplicate array | 1.08 s |
| no walk | 0.70 s |

**Forward mapping:** 0.95–1.3 s of Python per observer radius for 4,096 stars.

**8K stills and segments** (headset): about 4 s per frame at 14 r_g, 27 s at the photon sphere.

## SKY-01 iteration 02

RTX 3050 (`GL_RENDERER` checked), driver 576.28 (`tools/sky02_bench.py`). The 8K frames use D09-S1-R3, point-strip + line-emission-exact, production shutter and schedule, and are timed warm (the frame rendered again in the same process).

| Item | sky01 | sky02 (final) | sky02 (before the walk optimisation) |
| --- | ---: | ---: | ---: |
| 8K frame, 14 r_g (4 samples) | 1.79 s | 4.27 s | 4.91 s |
| 8K frame, photon-sphere vicinity (16 samples) | 6.20 s | 26.0 s | 35.7 s |
| Sky alone, 8192 × 4096 (GPU) | 39 ms | 81 ms | – |
| Sky alone, without the bright hybrid | – | 34 ms | – |
| GPU memory after upload | +274 MiB | +276 MiB | – |
| Asset build from cache | 2.9 s | 3.1 s | – |

**Notes:**
- sky02g costs the same as sky02.
- Accounting-v2 generation takes 525 s once per parameter set; the result is cached.
- The added cost is entirely the bright-star walk in the lensed fallback: disabling it gives 0.70 s against sky01's 0.68 s at 1920 × 960.
- The index resolution (8, 16 or 32 cells per face edge) does not change the time.

## SKY-01 iteration 01

RTX 3050 (`GL_RENDERER` checked). The population-model sky (`sky_model=sky01`) against S0 (`tools/sky01_bench.py`). For the 8K frames: D09-S1-R3, point-strip + line-emission-exact, production shutter and schedule, warm.

| Item | S0 | SKY-01 |
| --- | ---: | ---: |
| 8K frame, 14 r_g (4 samples) | 1.87 s | 1.78 s |
| 8K frame, photon-sphere vicinity (16 samples) | 7.18 s | 6.09 s |
| Sky alone, 8192 × 4096 (GPU) | – | 39 ms |
| Renderer start-up | 3.2 s | 6.6 s (asset build 2.9 s, upload 0.2 s) |
| GPU memory in use | 1,280 MiB | 1,354 MiB (121 MB of sky textures) |
| Host peak working set | 1.18 GB | 1.64 GB |

**Model generation:** 450–570 s on one CPU process, once per parameter set; the result is cached in `renders/cache/sky/`.

## RING-01 iteration 03

RTX 3050 laptop GPU (`GL_RENDERER` checked), driver 576.28. D09-S1-R3, `point-strip`, production shutter and schedule, one process per configuration and state. Warm = the frame rendered again in the same process (tables cached). End to end, a film frame also pays its table build (shown separately). Details and cold timings are in [RING-01-03.md](RING-01-03.md) section 18.

**8K equirectangular (7680 × 3840), warm frame** (`tools/ring03_frames.py`):

| State | Samples | final-exact | `xg` | `xgt` | `xgt-q` | `xgt-qq` | Table build (wall, 6 processes) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 14 r_g | 4 | 4.5 s | 10.0 s | 9.1 s | 10.3 s | 15.0 s | 7.7 s |
| Photon-sphere vicinity | 16 | 34.0 s | 88.0 s | 76.6 s | 84.8 s | 119.6 s | 28–29 s |
| Horizon | 16 | 36.9 s | 106.4 s | 103.3 s | 164.0 s | 412.4 s | 30–31 s |
| 1 r_g | 16 | 40.0 s | 138.7 s | 134.1 s | 220.7 s | 576.8 s | about 30 s |
| Film end | 16 | 40.9 s | 154.8 s | 149.7 s | 241.6 s | 625.0 s | about 30 s |

**1080p (1920 × 960), warm frame** (`tools/ring03_bench.py`):

| State | Samples | final-exact | `xg` | `xgt` | `xgt-q` | `xgt-qq` | Table build |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 14 r_g | 4 | 1.3 s | 8.2 s | 7.0 s | 7.6 s | 10.4 s | 7.7 s |
| Photon-sphere vicinity | 16 | 7.4 s | 69.0 s | 54.5 s | 58.7 s | 75.5 s | 27.3 s |
| Horizon | 16 | 8.2 s | 82.8 s | 71.0 s | 96.7 s | 214.4 s | 28.3 s |
| 1 r_g | 16 | 9.9 s | 113.1 s | 98.8 s | 133.2 s | 292.2 s | 28.3 s |

**Table cost.** One 256 × (1024 + 1024) table takes 4.2–10 s of CPU time alone, 7–10 s inside the six-process build. Upload is 3 ms, and each table occupies 8 MB of GPU memory.

**Latency bound.** The graded pass loops over sub-samples serially per fragment and is drawn in 128 synchronised bands. At 1080p it therefore takes 50–83% of its 8K time.

**Memory.** GPU memory in use is 310 MiB, +34 to +130 MiB with tables. The rendering process's peak working set is about 1.17 GB.

**Sustained.** 24 consecutive 1080p film frames at 60 FPS through the horizon passage with `xgt` (`tools/ring03_bench.py --sustained`): 16 fresh tables per frame, 384 in total; 99.0–101.2 s per frame (mean 99.9 s, no drift); scene-linear output finite; GPU memory 440–632 MiB while the 48-table cache fills; no driver-reset events (`nvlddmkm` 153/4101) in the system log.

**Stability.** No driver resets during RING-01/03. One clean OS restart (event 13) interrupted a background run, which was resumed.

## RING-01 iteration 02

RTX 3050 laptop GPU (`GL_RENDERER` checked), driver 576.28. 8K equirectangular normal view, production shutter and schedule, wall clock, warmed, one process per render (`tools/ring02_frames.py`).

| State | Samples | final-exact | `line-emission-xg-exact` | `line-emission-xg-fine-exact` |
| --- | ---: | ---: | ---: | ---: |
| 14 r_g | 4 | 4.4 s | 9.7 s | 15.8 s |
| Photon-sphere vicinity | 16 | 33.5 s | 86.9 s | 169.7 s |
| Horizon | 16 | 36.1 s | 105.6 s | 215.3 s |
| 1 r_g | 16 | 39.8 s | 138.3 s | 279.4 s |

**Throughput.** Near-critical geodesics run at about 1 M rays/s, being maximum-length orbits with sensitivity terms. The first graded version, which re-integrated the sky in every sub-sample, took 23.8 s per single-sample frame at 14 r_g.

**Offline reference cost.** One 32 × 32 boundary-aware reference patch takes 70–90 s (standard) or 165–245 s (fine) on six CPU workers plus GPU emission passes.

**Stability.** No driver resets during RING-01/02. The graded second pass draws in 8× finer bands.

## RING-01 iteration 01

RTX 3050 laptop GPU (`GL_RENDERER` checked), driver 576.28. Offline throughput per 8K equirectangular frame (7680 × 3840): wall clock, warmed, with synchronisation, production shutter and schedule (`tools/ring01_frames.py`, one process per render).

| State | Samples | Previous (point, disk off) | Economical (point-strip + line-emission) | Final (point-strip + line-emission-x) |
| --- | ---: | ---: | ---: | ---: |
| 14 r_g | 4 | 1.7 s | 1.8 s | 4.2 s |
| Photon sphere | 16 | 7.3 s | 7.5 s | 32.6 s |
| Horizon | 16 | 7.4 s | 7.5 s | 35.5 s |
| 1 r_g | 16 | 7.4 s | 7.6 s | 39.1 s |

**Cost of the new parts.**
- `point-strip` adds no measurable cost over `point`.
- The `ring_view` diagnostic views compile only when requested.
- The exact inner-edge coverage adds a few arithmetic operations per disk crossing.

**Stability.** None of the RING-01 runs reset the driver. The 8K tools ran one process per render, and the lens modes waited for each band.

## LENS-01 iteration 03

RTX 3050 laptop GPU (`GL_RENDERER` checked), driver 576.28. Per-pass GPU time is the sum of `GL_TIME_ELAPSED` over the scene draws of one S1 pass. D09-S1-R3 at one sample time with the shutter at 0 (`tools/lens03_cost.py`). These are GPU execution times, not interactive frame intervals or offline throughput.

**8K equirectangular (7680 × 3840), per scene pass.** The lens modes draw in 16 bands.

| Shot | Production | Lens point (accepted) | + disk line-emission | + disk line-emission-x (second pass) |
| --- | ---: | ---: | ---: | ---: |
| Distant | 47.6 ms | 86.1 ms | 89.5 ms | 178.3 ms (56.5) |
| 14 r_g | 44.1 ms | 79.2 ms | 83.7 ms | 232.3 ms (123.6) |
| Photon sphere | 48.2 ms | 99.7 ms | 101.7 ms | 493.9 ms (363.5) |
| Interior (late) | 48.0 ms | 104.2 ms | 104.8 ms | 551.6 ms (420.4) |

**1080p perspective, per scene pass.**

| Shot | Production | Point | Disk alone (line-emission) | Point + grad | Point + line | Point + line-emission | Point + line-emission-x (second pass) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Distant | 5.7 | 9.9 | 8.9 | 10.3 | 10.3 | 10.5 | 39.3 (26.3) |
| 14 r_g | 4.5 | 11.4 | 6.7 | 11.7 | 11.8 | 11.8 | 95.2 (81.0) |
| Photon sphere | 4.4 | 16.5 | 6.8 | 16.5 | 16.6 | 17.0 | 165.7 (146.2) |
| Interior (late) | 4.2 | 12.9 | 6.4 | 13.2 | 13.1 | 13.8 | 127.1 (111.7) |

**Single-pass disk modes.** The corrected disk footprint costs little: with the lens sky, line-emission adds 0.6–5.7% per 8K pass, and grad and line are within the same margin. On the production sky the disk mode alone adds 2–3 ms at 1080p.

**Two-pass modes.** They flag only 0.5–1.7% of samples at 1080p (0.16% at 8K distant). Their second pass nonetheless costs 0.6–4× a whole first pass, and their first pass is about 36% slower than line-emission's (MRT output and the sub-sample loop). The second pass is limited by divergence: one flagged sample makes its whole warp run all 16 sub-samples while its neighbours discard, and flagged samples cluster beside the critical curve, where the lens sky is costliest.

**Stability.** The driver reset three times (nvlddmkm event 153) during long 8K comparison runs that created a dozen 8K renderers in one process. The resets came with lens-sky and disk-mode configurations, VRAM near the 4 GB limit (3.0–3.7 GB), and no draw taking more than 90 ms. The likely cause is VRAM oversubscription and paging, not a long draw. The lens modes now wait for each band (output is unchanged), and the 8K comparison tool renders each configuration in its own process, as the LENS-01/02 capture tool did. With per-band waits, the longest 8K draw of the candidate is 24 ms and a 4-sample 8K frame takes 3.4 s (distant).

## LENS-01 iteration 02

RTX 3050 laptop GPU (`GL_RENDERER` checked), driver 576.28. Per-pass GPU time is the sum of `GL_TIME_ELAPSED` over the scene draws of one pass. D09-S1-R3 at one sample time with the shutter at 0; S1 makes 4 passes per temporal sample. Field generation, accumulation, display and readback are the same in every mode and not included. [Report](LENS-01-02.md), section 13.

**8K equirectangular (7680 × 3840), per scene pass.** The lens modes draw each pass in 16 bands; the last column is the longest single band in the point mode.

| Shot | Production | Lens linear (ablation) | Lens point (candidate) | Lens finite | Longest draw, point |
| --- | ---: | ---: | ---: | ---: | ---: |
| Distant | 47.4 ms | 83.0 ms | 85.4 ms | 86.6 ms | 6.9 ms |
| 14 r_g | 43.4 ms | 73.5 ms | 78.7 ms | 80.8 ms | 9.1 ms |
| Photon sphere | 47.1 ms | 81.9 ms | 100.0 ms | 100.2 ms | 12.2 ms |
| Late (1.75 r_g) | 46.6 ms | 81.6 ms | 104.5 ms | 103.0 ms | 12.6 ms |

**Superseded first implementation.** The near-critical branch was inlined inside the orbit loop at 209–1,369 ms per 8K pass. One single draw stopped the GPU (nvlddmkm event 153). Evaluating the sky once after the loop brought it to the figures above.

## LENS-01 iteration 01

RTX 3050 laptop GPU (`GL_RENDERER` checked by every run), driver 576.28. No production code changed, so the DISK-01/10 production timings stand. [Report](LENS-01-01.md), section 15.

**Ray-tracer probe.** One draw of 768×384 full-sky rays through the real `lensed_scene`, instrumented, with GPU time from `GL_TIME_ELAPSED` and no display:

| Observer | 60 fall | 14 fall | 3.1 fall | 2 fall | 1 fall | 0.75 fall | 3.1 static | 2.1 static |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GPU ms | 1.47 | 1.59 | 1.40 | 1.29 | 1.11 | 1.03 | 1.51 | 0.88 |
| RK4 steps, p99 / max (budget 1,152) | 168 / 211 | 200 / 259 | 204 / 272 | 193 / 249 | 170 / 242 | 158 / 254 | 222 / 316 | 185 / 287 |

**Production D09-S1-R3 frames.** Synchronized wall time per film frame, including field generation, all scene passes, accumulation, display and readback. The scene pass is the mean GPU time of one draw.

| Frame | Passes | Scene pass (ms) | Frame (s) |
| --- | ---: | ---: | ---: |
| 1080p, 14 r_g | 16 | 4.6 | 0.37 |
| 1080p, photon sphere | 64 | 4.2 | 0.47 |
| 1080p, interior aft | 64 | 2.3 | 0.35 |
| 8K equirectangular, 14 r_g | 16 | 46.0 | 1.24 |
| 8K equirectangular, photon sphere | 64 | 47.6 | 3.91 |
| 8K equirectangular, interior aft | 64 | 43.6 | 3.65 |

- Board memory after an 8K frame: 1,279 MiB.
- The rejected centred-variable trial costs 1–3% more scene time.
- Not measured: per-pixel step histograms inside production frames.

## DISK-01 iteration 10

RTX 3050 laptop GPU (`GL_RENDERER` checked by every run), i5-13500H, 16 GB RAM, FFmpeg 9.1. Offline production renderer (`cosmic_engine/offline.py`).

**GPU phases, 8K equirectangular (7680×3840).** Wall time per phase with a GPU synchronization after each; mean of 10 film frames.

| Seconds per frame | D09, 14 r_g (4 samples) | D09, photon sphere (16) | D09-S1-R3, 14 r_g | D09-S1-R3, photon sphere |
| --- | ---: | ---: | ---: | ---: |
| Scene passes | 4 | 16 | 16 | 64 |
| Field generations | 4 | 16 | 2 | 1 |
| Field | 0.555 | 2.221 | 0.270 | 0.139 |
| Scene | 0.197 | 0.847 | 0.707 | 3.070 |
| Accumulation | 0.042 | 0.167 | 0.164 | 0.666 |
| Display | 0.009 | 0.009 | 0.009 | 0.009 |
| Readback | 0.054 | 0.059 | 0.065 | 0.064 |
| Total | 0.866 | 3.316 | 1.227 | 3.962 |

Unit costs at 8K: field generation 0.14 s; scene pass 48 ms plus 10 ms accumulation.

**Interactive-size previews, render only:**
- 1280×720 perspective: D09 takes 0.58 s per frame with 4 samples and 2.28 s with 16; D09-S1-R3 takes 0.34 s and 0.30 s.
- 1920×1080 perspective: D09 takes 0.60 s and 2.36 s; D09-S1-R3 takes 0.40 s and 0.46 s.

**Offline throughput, measured end to end.** Render, readback and streaming to both encoders (8K HEVC master and 4K H.264 preview):

| Preset | 4 samples | 16 samples |
| --- | --- | --- |
| D09 | 1.19–1.22 s per frame | 3.59–3.70 s per frame |
| D09-S1-R3 | 1.59–1.63 s per frame | 3.94–4.22 s per frame |

Streaming adds 0.31 s per frame over render-only.

**Encoders on real 8K content.**
- **Production commands, raw RGB piped in:**
  - libx265 medium CRF 16 at 8K: 2.8 FPS, peak working set 5.9 GB;
  - libx264 preview at 3840×1920: 3.7 FPS;
  - libx264 at 8K: 2.9 FPS, peak working set 8.3 GB.
- **From decoded YUV:**
  - libx265 fast at 8K: 4.5 FPS;
  - libx264 medium at 8K: 4.7 FPS;
  - libx264 at 4K: 15.9 FPS;
  - SVT-AV1 preset 8 at 8K: 9.6 FPS;
  - h264_mf at 4K: 24.7 FPS.
- **Failed:**
  - NVENC: FFmpeg 9.1 needs NVENC API 13.1, driver 576.28 has 13.0;
  - hevc_mf;
  - libx265 medium inside a single decoding FFmpeg process, out of memory at 8.1 GB.

**Readback and PNG.** 8K RGB8 readback takes 0.05–0.06 s. An 8K PNG at compression level 1 takes 0.98 s to write and is 9.5–15.4 MB.

**Memory.** Board memory peaks at 1287 MiB of 4096 for every sample count. On the host, the renderer process uses 1.0–1.2 GB; the encoders use about 2.5 GB at the renderer's pace and up to 8 GB at full speed.

**Stability.** 67 minutes of continuous 8K rendering ran at 82–87 °C with no thermal drift in render time and no display-driver events.

**Estimates.** These come from a per-frame cost model fitted to the measurements; they are not end-to-end runs. For the five-minute film at 60 FPS:
- 8K streamed: D09-S1-R3 takes 11.8 h and D09 9.2 h;
- 1080p: D09-S1-R3 takes 2.3 h;
- 720p: D09-S1-R3 takes 1.9 h.

A ten-minute film takes 22.5 h at 8K and 3.6 h at 1080p with D09-S1-R3.

**Not measured:**
- NVENC throughput (unavailable);
- headset decoding;
- a full-length run.

[Report](DISK-01-10.md#8-production-performance)

## DISK-01 iteration 09

These are RTX 3050 measurements (`GL_RENDERER` checked) of 7680×3840 monoscopic equirectangular frames at the 14 r_g film pose: GL_TIME_ELAPSED medians, synchronizing after every sample. Readback and encoding are excluded from the GPU phases.

| Phase | Narrow search (BE40-T4) | Wide search (D09) |
| --- | ---: | ---: |
| Records and index | 2.2 ms | 5.9 ms |
| Field, 4096² | 114.0 ms | 128.6 ms |
| Mips | 0.8 ms | 0.8 ms |
| Scene | 43.9 ms | 43.8 ms |
| Display | 3.5 ms | 3.3 ms |
| Total GPU | 166.5 ms | 183.0 ms |

**Shutter, 60 FPS 180°, 4 samples, 8K, wall clock per output frame:** draw 0.76–0.93 s (the field is regenerated per sample), readback 0.11–0.13 s, JPEG 0.15–0.20 s, about 1.05 s in total. Board memory in use was 2593 MiB, including other processes.

**Offline estimates** (extrapolated from these per-frame costs, not measured end to end):
- five-minute film at 60 FPS with 4 samples, 16 inside 5 r_g: about 8.1 h;
- the same with 4 samples throughout: about 5.3 h;
- ten minutes: about 16 h.

**Not measured:** H.264 or HEVC encoding of 8K.

[Report](DISK-01-09.md#10-performance-and-gpu-stability)

## DISK-01 iteration 08

These are RTX 3050 measurements at the close-up pose (`GL_RENDERER` checked for "RTX 3050"): GL_TIME_ELAPSED medians of 7 samples after a warm-up, synchronizing after every sample. Phases are separate medians, and *total* is a full frame. Readback and encoding are excluded.

| Variant | Field side | Records + index ms | Field ms | Total ms 720p / 4K |
| --- | ---: | ---: | ---: | --- |
| V7 (F2) | 2048 | — | 13.9–16.6 | 16.7 / 30.8 |
| O | 2048 | — | 273–274 | 276 / 290 |
| O-fast (exactly O) | 2048 | 2.4 | 31.1 | 35.7 / 49.9 |
| O | 4096 | — | 1039–1040 | 1042 / 1056 |
| O-fast (exactly O) | 4096 | 2.4–2.5 | 116.6–117.2 | 122.5 / 137.3 |
| O-B | 4096 | 2.4 | 113.5–113.7 | 119.2 / 133.4 |
| BE40-T4 (two-channel field) | 4096 | 2.4–2.5 | 114.0–114.2 | 120.2 / 133.5 |

**Readings:**
- **Speed-up.** O-fast reproduces O bit for bit, 8.3–9.1 times faster in generation and 7.7 times in the 4K frame. The track A profile is in the report.
- **Offline throughput.** End to end, rendering plus readback, analysis and H.264 encoding ran at about 7 FPS for 960×540 clips and 5 FPS for magnified 4K clips with 4096² regeneration every frame (iteration 07: 0.9 FPS).
- **8K equirectangular** (7680×3840): 46.6 ms for scene and display with a cached field. About 160–170 ms per monoscopic 8K frame with O-fast generation is an extrapolation.
- **Stability.** Banded reference generation keeps each submission at 82 ms or less (16 bands); O-fast is one 112–123 ms submission. Watchdog settings were not changed.
- **Memory.** Records 10.9 MiB and index 16.6 MiB at 4096²; field with mips 42.7 MiB (one channel) or 85.3 MiB (two).
- **Not measured:** 8192² generation and board-level memory.

[Report](DISK-01-08.md#12-gpu-performance)

## DISK-01 iteration 07

These are RTX 3050 measurements at the close-up pose (`GL_RENDERER` checked for "RTX 3050"): GL_TIME_ELAPSED medians of 12 samples after a one-second warm-up, synchronizing after every sample. Queuing several one-second O generations, as the earlier routine did, triggered a Windows GPU watchdog reset, so every case below was re-timed this way. Phases are separate medians. Readback and encoding are excluded.

| Variant | Field ms | Mips ms | Scene ms 720p / 4K | Display ms 720p / 4K | Total ms 720p / 4K | Field MiB with mips |
| --- | ---: | ---: | --- | --- | --- | ---: |
| V7 (F2, 2048²) | 13.2–13.6 | 0.17 | 1.95 / 15.0 | 0.13 / 0.92 | 15.4 / 29.1 | 10.7 |
| V7 at 4096² | 53.1 | 0.57 | 1.95 / 15.1 | 0.13 / 0.93 | 55.7 / 68.3 | 42.7 |
| O at 2048² | 277–280 | 0.17 | 2.0 / 15.1 | 0.13 / 0.93 | 280 / 289 | 10.7 |
| O at 4096² | 1040 | 0.57 | 1.95 / 15.0 | 0.13 / 0.93 | 1043 / 1059 | 42.7 |

**Readings:**
- **Generation is the whole increase.** In O, the fine filament level is 62% of it and the displacement 17%.
- **Offline throughput.** End to end, rendering plus readback, analysis and H.264 encoding ran at 0.9 FPS with O at 4096², against 15–40 FPS for V7.
- **Not measured:** 8K output and board-level memory.

[Report](DISK-01-07.md#10-performance-rtx-3050)

## DISK-01 iteration 06

These are RTX 3050 measurements at the close-up pose (`GL_RENDERER` checked for "RTX 3050"): warm GPU timer medians of 12 samples after a one-second sustained warm-up. *Total* includes field generation, mips, scene and display (bloom, grade, curve and encode); phases and totals are separate medians. Readback and encoding are excluded.

| Variant | Field ms | Scene ms 720p / 4K | Display ms 720p / 4K | Total ms 720p / 4K |
| --- | ---: | --- | --- | --- |
| Legacy | — | 1.85 / 16.4 | 0.13 / 0.94 | 2.16 / 16.2 |
| V5: F, Cr, −1 EV | 3.4–3.6 | 1.89 / 15.7 | 0.13 / 0.96 | 5.52 / 19.2 |
| V6: F2, Cr, −1 EV | 13.2–13.7 | 1.88 / 15.1 | 0.13 / 0.95 | 15.2 / 28.9 |
| V7: F2, Cr, amber, T2 | 12.9–13.0 | 1.94 / 15.4 | 0.13 / 0.92 | 15.1 / 28.7 |
| F2-fine, amber, T2 | 12.9–13.3 | 1.98 / 15.2 | 0.13 / 0.96 | 15.1 / 29.2 |

Mips take 0.17 ms. The palettes and tone curves cost nothing measurable. F2's field generation, a fixed 13 ms per frame, dominates the added cost. The field texture with mips uses 10.7 MiB.

**Offline throughput.** The full pipeline (rendering, readback, analysis and H.264 encoding) ran at 21–48 FPS at 960×540.

**Not measured.**
- Board-level memory is not comparable across runs, because it includes other processes.
- 4K end-to-end throughput.

[Report](DISK-01-06.md#9-performance-rtx-3050-warm-gpu-timer-medians-close-up-pose)

## DISK-01 iteration 05

These are RTX 3050 measurements of the integrated renderer: cinematic look, Schwarzschild lensing, the five review presets. They are warm GPU timer medians of 12 samples after a one-second sustained warm-up. *Frame* covers the scene and display passes, with the field already generated for that time. *Field* is one regeneration of the 2048² disk-plane texture including its mips. Readback and encoding are excluded.

| Variant | 720p frame ms | 4K frame ms | Field ms |
| --- | --- | --- | ---: |
| Legacy | 2.08–3.02 | 16.6–24.2 | — |
| F, mapping A | 2.03–2.88 | 15.9–23.7 | 3.5 |
| F, Cr, −1 EV | 2.00–2.90 | 16.1–23.8 | 3.5 |
| F2, Cr, −1 EV | 1.97–2.88 | 16.6–23.9 | 13.2 |

Sampling the field costs nothing measurable: the texture lookup replaces the legacy noise. Field generation is a fixed per-frame cost, independent of output resolution, and adds 15–21% (F) or 55–80% (F2) at 4K. The field texture with mips uses 10.7 MiB. End-to-end offline throughput was not measured. [Report](DISK-01-05.md#9-performance-rtx-3050-warm-gpu-timer-medians)

## DISK-01 iteration 04

These are RTX 3050 standalone face-on fields, run from a Claude Code session whose standalone context reported `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, OpenGL 3.3.0, driver 576.28. The figures are GPU timer medians of 30 samples after a one-second sustained warm-up. Update means one new state and display samples the cached state. Readback, PNG encoding and Python statistics are excluded.

| Case | 2048² update ms | 2048² display ms | 4096² update ms | 4096² display ms |
| --- | ---: | ---: | ---: | ---: |
| B | 0.745 | 0.130 | 3.03 | 0.519 |
| F | 2.98 | 0.108 | 11.7 | 0.452 |
| G | 0.504 | 0.102 | 2.04 | 0.424 |
| H | 1.02 | 0.106 | 4.16 | 0.428 |

Offline capture throughput, which includes per-second R16F readback and statistics, was 82–114 s per five-minute case at 2048² and 139–157 s at 4096². nvidia-smi showed P0, 56–67 °C and about 14.5 W after the advected cases, with the power limit reported as N/A.

Before the warm-up was added, a smoke test of the same B display measured 3.24 ms instead of about 0.1 ms. That suggests iteration 03's cold timings overstate cost. [Report and per-case timings](DISK-01-04.md#performance)

## DISK-01 iteration 03

RTX 3050 standalone face-on fields at 2048², t = 3 s. Median GPU update time was 0.526 ms for the legacy material control, 1.002 ms for A, 0.955 ms for B, 8.488 ms for C and 0.379 ms per fixed simulation tick for D. B took a further 1.105 ms to display from its cached texture. These are separate render-only measurements, with five warm-ups and twelve samples per stage. [Evidence and interpretation](DISK-01-03.md) · [Timing table](../renders/refinements/DISK-01/03/measurements.md)

## DISK-01 iteration 02

On the RTX 3050, median GPU time at the 3840 × 2160 close-up was 16.285 ms for legacy, 25.117 ms for the isolated outer taper, 104.244 ms for iteration 01 cinematic and 105.074 ms for the neutral thermal-shift experiment. Each used 12 measured frames. The review table also includes offscreen throughput and the four-pose 720p aggregate. [Measurements and per-pose manifests](DISK-01-02.md#validation-performance-and-limitations)

## Phase 5 visual baseline

The fixed-pose Intel reference and repeat measurements report GPU query time, CPU submission time, offscreen FPS and WDDM process memory per preset. The RTX 3050 desktop baseline used the same source hashes and settings for all nine captures. At 1280 × 720 it measured 1.37–3.78 ms median GPU time per preset and 263.2–721.3 offscreen FPS. See [the baseline report](VISUAL_BASELINE.md#validation-and-performance) and the linked manifests for raw measurements.

## Phase 5 preview smoke test

On 2026-12-07, Intel Iris Xe at 1280 × 720 with VSync requested off averaged 141.66 FPS for the baseline view and 122.66 FPS for the cinematic display. Each measurement used the opening of the five-minute infall preview, approximately 0.4 seconds of warm-up and just over two seconds of wall-clock sampling with audio off. RTX 3050, sustained and offline measurements remain open.

## Phase 4 preview smoke test

On 2026-12-07, Intel Iris Xe rendered 302 infall frames in 2.173 seconds after a 0.5-second warm-up near the beginning of the trajectory. At 1280 × 720 with VSync requested off, the preview averaged 138.95 FPS or 7.197 ms/frame. This includes buffer swaps. The crossing and interior were checked with framebuffer readback. Sustained throughput and RTX 3050 timing remain open.

## Phase 3 preview smoke test

On 2026-12-07, Intel Iris Xe at 1280 × 720 with VSync requested off recorded 360.59 FPS for straight rays, 328.32 FPS for fast lensing and 126.67 FPS for Schwarzschild RK4. Each run used approximately 0.4 seconds of warm-up and just over two seconds of preview timing at the initial camera pose. These are wall-clock frame-loop measurements including buffer swaps. GPU time, sustained resources, the RTX 3050 and offline throughput remain unmeasured.

## Phase 2 preview smoke test

On 2026-12-07, Intel Iris Xe rendered 753 black hole preview frames in 2.034 seconds after a half-second warm-up, averaging 370.25 FPS or 2.701 ms/frame. The framebuffer was 1280 × 720 and VSync was requested off. The timing includes buffer swaps. Phase 2 NVIDIA timing, sustained resource use and offline throughput are unmeasured.

## Phase 1 preview smoke test

On 2026-12-07, a windowed Intel Iris Xe run at a confirmed 1280 × 720 framebuffer with VSync requested off rendered 786 universe frames in 2.033 seconds after a 0.5-second warm-up. The measured preview-loop average was 386.58 FPS or 2.587 ms/frame. This short run includes buffer swaps. GPU time, resource use and offline throughput were not measured.

The owner's desktop log on the same date confirmed `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2` with OpenGL `3.3.0 NVIDIA 576.28`. The universe preview ran for 21.84 seconds at a reported 1092.74 FPS, equivalent to about 0.915 ms per frame. Framebuffer dimensions, effective VSync and resource use are absent from the log. The Intel and NVIDIA samples used different timing procedures.

## Phase 0 desktop preview

The owner's 2026-12-07 log reported Intel as the vendor, Intel(R) Iris(R) Xe Graphics as the renderer, and OpenGL `3.3.0 - Build 32.0.101.5768`. The Phase 0 wave shader ran for 10.51 seconds at a reported 3776.06 FPS, equivalent to about 0.265 ms per frame on average. This measures preview-loop throughput. The log did not capture framebuffer resolution, effective VSync, GPU time or resource usage. Offline throughput is unmeasured.

A separate device-only `nvidia-smi` snapshot on the same date reported driver 576.28, CUDA driver compatibility 12.9, 4096 MiB VRAM, 51 °C and 0% GPU utilization. It showed a 47 W cap at capture time. The handover listed 55 W, so record the reported cap and power mode alongside future runs.

The follow-up desktop log reported NVIDIA Corporation as the vendor, `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2` as the renderer and `3.3.0 NVIDIA 576.28` as the OpenGL version. The preview ran for 5.13 seconds at a reported 1495.59 FPS, equivalent to about 0.669 ms per frame. The log does not capture framebuffer dimensions, effective VSync, GPU time or resource usage. A controlled comparison would require matching and recording those settings.

## Measurement plan

For each run record scene and revision, framebuffer resolution, VSync, warm-up and sample duration, average FPS, frame time, GPU utilization, VRAM, system RAM and sustained GPU temperature. Record offline throughput in frames per second and milliseconds per frame and identify whether readback and image writing are included. Interactive frame time includes application work and presentation waits.

Phase 6 resolutions are 1920 × 960, 3840 × 1920, 5760 × 2880 and 7680 × 3840. At 30 FPS, ten minutes is 18,000 frames. A two-hour render would allow about 400 ms per frame before encoding. This is a planning target.
