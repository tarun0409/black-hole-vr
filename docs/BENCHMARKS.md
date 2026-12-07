# Benchmarks

## Phase 5 visual baseline

The fixed-pose reference and repeat measurements report GPU query time, CPU submission time, offscreen FPS and WDDM process memory per preset. See [the baseline report](VISUAL_BASELINE.md#validation-and-performance) and the two manifests for raw measurements.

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
