# TEMPORAL-01 / 03 — Temporal consolidation, production validation and native resource safety

**Status:** delivered for independent review (2026-12-14). Branch `temporal-01-iteration-03` from `90954ad`. TEMPORAL-01/02 accepted; I7 open. `I6-REF` (`f1c79254b16d4052`), every earlier preset and the interactive default are unchanged; all freezes replay exactly. Artifacts: `renders/refinements/TEMPORAL-01/03/`; bundle `independent-review.zip`. All GPU work on the NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). **Nothing was viewed in a headset or uploaded.**

## Summary

| Question | Answer |
| --- | --- |
| The native GL crash? | **Root cause demonstrated and corrected.** moderngl_window 3.1.1's `destroy()` does nothing, so four tests leaked pyglet windows. pyglet kept treating a leaked window's context as current; when Python's cyclic GC later finalised that window's own pyglet objects during `test_sky01`, pyglet deleted their GL names (buffer 1, program 3) in the catalogue sky's standalone context, which was the one actually current, deleting its vertex buffer under its VAO. Minimal reproducer: access violation 3 of 3; deletion logged in the foreign context. Tests now close windows. Three clean conventional full GL runs (255 passed) after 8 of 8 crashes before (section 1). Production is not exposed. |
| Context contract? | pyglet creates the renderer's context through its legacy path (no pyglet context exists with the shadow window off), ignoring the requested 3.3 core attributes; mask 0, legacy calls accepted; output identical with the ARB core context (section 2). |
| Boundary width? | The band's own error depends only on sample count; k = 4/8 only touch residuals just outside it that are already ≤ 4.35 codes (one pixel above 4 codes in three panoramas), cost +5–18%, and leave the whole-sphere count unchanged. **Keep k = 2, 32 samples (I7-DEV)**; 64 the quality alternative. The 256-instant reference matches an independent 512-instant set to p99 0.25–0.48, max 2.5 codes (section 3). |
| Encoder memory? | Standard x265 at 8K needs 14.1–14.3 GiB committed, a fixed pipeline cost (the same at 60 and 180 frames). With the owner's usual applications the machine already commits 15.4 of 27.9 GiB, so it does not fit. `frame-threads=1:pools=8` decodes to identical pictures at 12.2 GiB and fits with memory-heavy applications closed; now the production default; batches of 180 frames (section 4). |
| Keyframe pulse? | Reproduced (6.8× distant, 2.3× close-disk). It is compression error accumulating through a GOP and reset at each key frame (key frames have 0.56–0.71× the error of other frames). ipratio, pbratio and GOP length leave it unchanged; CRF 10 reduces error 14–16% for +25% bitrate; a VBV-capped 300 Mbit/s rate starves key frames (rejected). Recommended delivery candidate CRF 10; CRF 8 reference; final choice after I11 (section 5). |
| Native 8K production trial? | I7-DEV at 7680 × 3840 through the whole workflow: 360 frames in two passages (distant 7.3 s/frame, photon sphere 37.5 s/frame), 6 lossless checkpoints, 4 delivery batches, two assembled spherical films. Every recovery test passed: killed render, rebuilt manifests, refused configuration, killed encoder, corrupted delivery, bounded retention, and a **bit-identical re-render** of 120 deleted frames from provenance (sections 6–7). |
| Integrity and retention? | Deliveries are content-checked against their masters and record every decoded frame's hash; later master checks use the file hash (0.022 against 2.1 s per frame). Correction: bounded retention deletes the lossless source; the lossy delivery and deterministic re-rendering remain (sections 7–8). |
| Film cost? | ≈ 118–132 h of serial machine time (rendering 78–89 h, content check 22–24 h, validation 10.5–11 h, encoding 3.5–4.5 h), ≈ 525 GB of masters; provisional until I8 and I10 (section 9). |
| Corrections | Proper time of the film 218.8 M (12.5 days), material 54.7 M, not 77.2 M; the 239-pass run deselected two tests; the retention statement above (sections 1, 7, 12; errata in TEMPORAL-01-02.md). |
| Regression | CPU 193 passed; **conventional full GL 255 passed, no crash**; process-isolated 255 passed; all freezes exact (section 14). |
| Recommendation | I7 can close on review: temporal architecture, production workflow and resource envelope validated at native 8K; later-phase responsibilities recorded (section 13). |

Deliverables of the brief (section 27): 1 → §1, 2 → §2, 3 → §14 and `regression/`, 4 → §3, 5 → §3, 6 → §4, 7 → §5, 8 → §6, 9 → §3, §5, §11, 10 → §6–7, 11 → §7, §9, 12 → §8–9, 13 → §0, 14 → §15, 15 → §13.

## 0. Freeze of TEMPORAL-01/02 and the I7-DEV preset (sections 1, 3)

`I7-DEV` is added to `PRESETS` as exactly the accepted configuration:
`replace(PRESETS["I6-REF"], name="I7-DEV", field_reuse="exact", boundary_total=32, boundary_flag="geometric", boundary_k=2.0)`.
A preset's digest includes its name, so `I7-DEV` has digest **`b07f80e5d2531d55`**; the same configuration under the name `I6-REF` has the reported digest **`9b36b2ea94a628da`** (asserted in `tests/test_temporal03.py`). Every earlier preset keeps its digest (recorded and tested), `I6-REF` stays `f1c79254b16d4052`, and the interactive default is untouched. `I7-DEV` is a **provisional development** configuration; `I6-REF`, the TEMPORAL-01/01 records and the TEMPORAL-01/02 artifacts are **frozen controls**.

`tools/temporal03_freeze.py record` hashed every TEMPORAL-01/02 artifact (2,475 files under `renders/refinements/TEMPORAL-01/02`, the review ZIP excluded): the localized and ring references, the 32/64/256-sample panoramas and bands, the exact-field and R3 controls, the geometric and hybrid diagnostics including the pre-fix first-frame reproduction (`fullsphere/before-setup-fix/`), the encoder source masters, the production recovery runs, the context records and every log. It also records every preset digest, the production schedule and the environment (Python 3.12.1, moderngl 5.12.0, glcontext 3.2.0, pyglet 2.1.19, moderngl_window 3.1.1, NVIDIA driver 576.28, GL_RENDERER NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2). Before recording, it rendered frame 10885 at 7680 × 3840 with `I7-DEV` and compared it with TEMPORAL-01/02's `sched-total32-10885.npy`: **bit-identical**. `verify` re-hashes all files and re-renders that frame with both `I6-REF` and `I7-DEV`.

## 1. Native OpenGL access violation (sections 4–6)

**Symptom (unchanged).** In a conventional full GL run the process dies with `Windows fatal exception: access violation` in `tests/test_sky01.py::CatalogueSkyGL::test_catalogue_stars_conserve_flux_and_render_finite`, at the first band's `vao.render()` in `tools/sky01_gpu.py` (line 90), single-threaded. Reproduced again on this branch before any correction (`gl-crash/gl-full-1.log`): **8 of 8** uninstrumented full runs since TEMPORAL-01/02.

**239-pass reconciliation.** TEMPORAL-01/02's "239 passed" run used `--deselect tests/test_sky01.py::CatalogueSkyGL`, which removes the whole class: **two** tests (the crashing flux test and `test_lensed_frame_with_catalogue_sky_is_finite`). Its log reads "239 passed, 2 deselected", 241 collected at that time; the report's "without that one test" was wrong. Two GL tests were added to `test_temporal02.py` afterwards (243 at delivery; 252 GL-mode tests with this iteration's `test_temporal03.py`).

**Investigation, in order** (all artifacts in `renders/refinements/TEMPORAL-01/03/gl-crash/`):

| Step | What was tested | Result |
| --- | --- | --- |
| Instrumented runs | pytest plugin `tools/temporal03_glprobe.py` recording the current WGL context at every test, GC pass and sky draw | Run 1 patched pyglet's context class and changed pyglet's WGL entry-point resolution (27 window tests failed with `wglChoosePixelFormatARB` missing; sky passed). Run 2 without pyglet patching: **243 passed, no crash, no currency mismatch**. Instrumentation alone removes the crash, as module collection did. |
| Currency semantics | `tools/temporal03_glcurrent.py` | Releasing standalone context A while B is in use leaves **no** context current; `with B:` exits to none; dropping an unreleased context (moderngl `gc_mode=None`) changes nothing. |
| Lost or wrong current context at the draw | `tools/temporal03_glrepro.py` (nocurrent, wrongcurrent, sky-nocurrent) | **No crash**: the draw silently writes nothing (all-zero sky). This would fail the flux assertion, not crash. `with ctx:` restores correct output. Ruled out as the crash path. |
| Leaked windows | moderngl_window 3.1.1 `Window.destroy()` is `pass`; four tests ended their windows with it (`test_cinematic`, two in `test_infall`, `test_schwarzschild` nine tests before the sky test) | The windows, their WGL contexts and GPU objects stayed alive until Python's cyclic GC finalised them. |
| GC regimes on the real suite (no code change) | plugin `tools/temporal03_gcmode.py`: collect before every test / GC off / one collect just before `test_sky01` | **252 passed in all three** (the plain suite crashes 8 of 8). A single forced collection before `test_sky01` (7,527 objects) suffices. |
| Where the finalisation must fall | `temporal03_glrepro.py schw-*` (test_schwarzschild's window, then the flux test) | Finalised after the sky's context exists but **before its objects**: clean. **After its assets are uploaded, or before its draw: access violation 3 of 3.** Window closed instead: clean. Leaving GC automatic in an isolated process: clean (no collection falls in the window). |
| Which teardown | same, with the window kept and torn down by hand | Closing its pyglet window, releasing its moderngl context, or `wglDeleteContext` on it: **clean**. GC finalisation: crash, **even for a 3-vertex VAO without sky assets**. |
| Finalizers or deallocation | `tools/temporal03_glgc.py` with `gc.DEBUG_SAVEALL` | Crash persists when objects are finalised but not freed: a **finalizer**. Collection before the new context exists: clean. The difference is the window's own objects, which become garbage once moderngl's `default_context` moves to the new context. |
| The objects | type census of that collection | pyglet 2's per-window **`ShaderProgram`** and uniform **`BufferObject`**, whose `__del__` call `Context.delete_shader_program` / `delete_buffer`. |
| The deletion | `tools/temporal03_glpyglet.py` logging each deletion | `delete_buffer(1)` with pyglet's `_safe_to_operate_on_object_space()` **true** (pyglet's context 0x10001) while the **actual WGL current context is 0x20002**, the standalone one: `glDeleteBuffers(1)` deletes *its* buffer 1, the VBO under its VAO. `delete_shader_program(3)` in the same foreign context raises `GL_INVALID_OPERATION` (no program 3 there), direct evidence that the deletions run in a context that is not pyglet's. The next draw: **access violation, 3 of 3**. Separately, moderngl's own dropped objects do not delete names in another context (`temporal03_glnames.py`, both modes clean). |

**Root cause (demonstrated).** pyglet keeps its own record of the current context (`pyglet.gl.current_context`) and decides on that record whether a finalised object may be deleted now. moderngl's standalone contexts become current without pyglet knowing. A test that leaked a pyglet window left pyglet believing that window's context was current. When Python's cyclic GC finalised the window's pyglet objects during `test_sky01`'s flux test, pyglet deleted GL **names** (buffer 1, program 3) in the standalone context that was actually current. Buffer 1 there was the catalogue sky's vertex buffer, so the next `vao.render()` read a deleted buffer and faulted in the driver. Whether a collection fell between the sky's upload and its draw depended on allocation history, which is why collecting or deselecting unrelated modules, adding instrumentation, or forcing a collection changed the outcome. It was **not** heap corruption, and nothing in the driver or in the renderer's own code was at fault.

**Correction.** The four tests now `close()` their windows (closing destroys the pyglet context and clears pyglet's record, so later finalisers queue their deletions instead of executing them). `tools/sky01_gpu.py`'s `CatalogueSky` now releases its framebuffer and texture on resize and its program, VAO and VBO on close (they were leaked; not the cause). Regression tests (`tests/test_temporal03.py::WindowLifetime`): no test may end a window with `destroy()`; moderngl_window's `destroy()` is recorded as still a no-op (revisit on upgrade); closing a window clears pyglet's current context.

**Production exposure.** The renderer runs one `OfflineRenderer` per process, closes its window, and creates no standalone context while its window is open (the cinema display uses the window's context). Within one renderer, pyglet's record and the WGL current context agree, so pyglet's deletions run in the right context. The hazard needs a pyglet window that outlives its use while another context is current: tests and diagnostics, not the production path. Rule recorded: never mix a live pyglet window with standalone moderngl contexts in one process; close windows explicitly.

**Result after the correction.** Two conventional, uninstrumented full GL runs: **255 passed, 0 crashes, exit 0** each (`gl-fixed-1.log`, `gl-fixed-2.log`). Before it, 8 of 8 full runs crashed. This is a clean conventional full-suite pass, not an isolated one; the process-isolated runner (section 2) is a separate safeguard.

**What remains uncertain.** The chain is demonstrated for the suite's crash (minimal reproducer 3 of 3, deletion logged in the foreign context). Why a read of a deleted buffer faults rather than raising a GL error is driver behaviour on a compatibility context (the standalone context accepts the draw); not investigated further. No Windows page heap, driver change or system setting was needed or used.

## 2. Context contract, isolation and resource audit (sections 6, 7, 11)

**Process-isolated runner.** `tools/gl_isolated.py` runs every test file in its own fresh Python process, sequentially, nothing skipped, and records each exit status (native crashes as exit codes), pytest summary and duration. Final run: 255 passed, all files exit 0 (section 14). It is a production and diagnostic safeguard; it is not the evidence that the crash is corrected (that is the conventional full runs).

**Context creation does not follow the requested attributes.** moderngl_window asks pyglet for OpenGL 3.3 forward-compatible. pyglet uses the ARB path (`wglCreateContextAttribsARB`) only when a pyglet context already exists (`gl_info.have_context()`). With the shadow window disabled (TEMPORAL-01/02's accepted VRAM correction) the renderer's window is the first pyglet context in its process, so pyglet takes the legacy path: a PIXELFORMATDESCRIPTOR pixel format and `wglCreateContext`, which ignore version and flags (`tools/temporal03_context.py`, `context/`):

| Mode | pyglet classes | Profile mask / flags (glGetError 0) | glBegin, glMatrixMode | Frame SHA-256, I6-REF / I7-DEV |
| --- | --- | --- | --- | --- |
| production (no shadow window) | `Win32Context`, `Win32DisplayConfig` (legacy) | 0 / 0 | accepted | `68b178ba…` / `b3a86d35…` |
| shadow window (earlier state) | `Win32ARBContext`, `Win32DisplayConfigARB` | 1 (core) / 1 (forward-compatible) | `GL_INVALID_OPERATION` | identical |

The production context behaves as a compatibility context (legacy calls accepted, GL 4.6) and reports profile mask 0; the exact profile classification of a legacy-created context is the driver's, and is not asserted further here. The output is identical in both modes for both presets, so the VRAM correction stays. By the same rule, a renderer created while another pyglet context is alive would take the ARB path (inferred from pyglet's code, not measured in the suite). No pyglet migration was undertaken.

**Mid-frame allocation audit (section 11).** The refinement targets are allocated before the frame binds anything (TEMPORAL-01/02's correction, kept; its regression test `test_hybrid_first_frame_display_matches_outside_the_flag` still reproduces the defect on the pre-fix code and passes on this one). The only other GL allocation inside a frame is `_bind_orbit_table` (float64 orbit tables, built on first use of each observer radius). Creating its two textures binds the default unit, 31, which is the disk material's `INVERSE_UNIT`. It is reached only for the `line-emission-xgt*` disk modes, not by `I6-REF` or `I7-DEV` (`line-emission-exact`). In both sample loops it runs inside `_set_camera`, before `flow.bind()`, which rebinds unit 31 for every sample, so the displaced binding is restored before any draw. Recorded as safe by ordering, not by construction: the unit-31 collision remains a hazard for any future mid-frame allocation. The exact consumer of the stale unit-31 binding in TEMPORAL-01/02's first-frame defect stays unidentified (the display stage, which runs after refinement, is the likely reader; not proven). The banded scene and masked passes that avoid Windows GPU watchdog resets are unchanged; no watchdog setting was touched.

## 3. Boundary-band width and sample count (sections 8–9)

`tools/temporal03_band.py`: `I7-DEV` with k = 2 (itself), 4, 8 at 32 boundary samples, and k = 4 at 64, on the three difficult native 7680 × 3840 panoramas (14 r_g, photon sphere, horizon) through the full I6-REF display. Reference: 256 boundary instants in the **k = 8** band (covering every candidate's band and its surroundings), the TEMPORAL-01/02 64-sample exact-field frame outside it. Display-domain 10-bit codes, luma. Regions: the k = 2 band (the photon-ring line), the annulus from k = 2 to k = 8 (**immediately outside the current band**), and the whole sphere. Band pixels at k = 2 / 4 / 8: 7,396 / 14,728 / 29,340 (14 r_g), 19,962 / 39,236 / 77,768 (photon sphere), 23,860 / 47,671 / 95,176 (horizon); the k = 2 band is identical to TEMPORAL-01/02's.

| Frame | Configuration | Band p99 / p99.9 / max | Band >1 / >4 code px | Annulus 2–8 px: p99 / max, >1 px | Whole sphere >4 px (deg²) | Frame s |
| --- | --- | --- | --- | --- | --- | --- |
| 14 r_g | production (frozen) | 7.84 / 23.9 / 42.2 | 584 / 188 | 0.46 / 3.9, 24 | 196 (0.42) | 5.8 |
| | **k2-32 (I7-DEV)** | 1.19 / 2.58 / 7.9 | 93 / 5 | 0.36 / 3.95, 24 | 13 (0.027) | 8.9 |
| | k4-32 | same | same | 0.27 / 3.95, 6 | 13 | 9.7 |
| | k8-32 | same | same | 0.09 / 0.47, 0 | 13 | 10.5 |
| | k4-64 | 0.71 / 1.73 / 3.1 | 43 / 0 | 0.27 / 3.95, 6 | 8 (0.016) | 12.7 |
| photon sphere | production | 3.30 / 7.53 / 12.3 | 1,481 / 138 | 0.36 / 4.35, 7 | 162 (0.32) | 27.5 |
| | **k2-32** | 2.27 / 5.01 / 8.4 | 754 / 46 | 0.36 / 4.35, 7 | 70 (0.135) | 37.8 |
| | k4-32 | same | same | 0.36 / 4.35, 5 | 70 | 39.6 |
| | k8-32 | same | same | 0.23 / 2.53, 4 | 69 (0.133) | 42.5 |
| | k4-64 | 1.11 / 2.38 / 4.3 | 272 / 1 | 0.36 / 4.35, 5 | 25 (0.048) | 47.0 |
| horizon | production | 1.94 / 4.55 / 9.3 | 672 / 40 | 0.18 / 2.10, 5 | 42 (0.077) | 28.9 |
| | **k2-32** | 1.04 / 3.07 / 7.3 | 265 / 11 | 0.18 / 2.10, 5 | 13 (0.023) | 39.9 |
| | k4-32 | same | same | 0.11 / 1.53, 3 | 13 | 42.1 |
| | k8-32 | same | same | 0.11 / 0.96, 0 | 13 | 45.7 |
| | k4-64 | 0.68 / 2.03 / 4.9 | 116 / 1 | 0.11 / 1.53, 3 | 3 (0.006) | 50.6 |

(Frame times include the display stage and readback; production times are TEMPORAL-01/02's.) VRAM peak 3,129 MiB in every configuration (the 1 × 1 unused targets of TEMPORAL-01/02 keep it flat).

**Findings.**
- The band's own error depends only on the sample count: k = 2, 4 and 8 give identical band statistics at 32 samples (the same instants sample the same pixels). 64 samples halve the band p99 and maximum (7–8 → 3–5 codes), as in TEMPORAL-01/02.
- Just outside the k = 2 band the residuals are already small: p99 0.18–0.36 codes, at most 4.35 codes, 5–24 pixels above one code, and **a single pixel above four codes in the three panoramas together** (photon sphere). k = 8 removes them (p99 0.09–0.23, max 0.47–2.53, 0–4 pixels above one code); k = 4 barely changes them (the photon-sphere maximum sits 4–8 px out).
- Widening changes **nothing** on the whole sphere above four codes (13, 70→69, 13 pixels): the larger residuals outside the band are not boundary motion. Outside the k = 8 band, 8 / 23 / 2 pixels exceed four codes (maxima 18.3, 10.8, 4.6 codes): the bright lensed star images already attributed in TEMPORAL-01/02 (I10), which a band of any width around the critical curve does not and should not chase.
- Cost: k = 4 adds 5–9% per frame, k = 8 12–18% (flagged pixels quadruple; the cost is draw overhead per sub-sample, not pixel count). 64 samples at k = 4 add 24–43%.
- Native ring appearance (`band/visuals/*.png`, crops around the largest band and annulus residuals; rows k2-32, k4-32, k8-32, k4-64 with |error| × 16): the ring line and the lensed disk are visually indistinguishable between widths; residual maps are near-black except the ring line itself.

**Decision (provisional, for review):** keep **k = 2** and **32 samples** (`I7-DEV` unchanged). k = 8 is the only width that clears the annulus, but it buys sub-threshold improvements (annulus maxima 2–4 codes on single pixels) for 12–18% more render time and leaves the whole-sphere count unchanged; k = 4 is dominated. 64 samples remain the quality alternative (the band's remaining 7–8-code maxima halve). Both choices must be revalidated after I8's journey and I10's spatial work (section 9).

**How good is the 256-instant reference?** An independent 512-instant set (instants (2i + 1)/1024, disjoint from the 256 set's (4j + 2)/1024) differs from it inside the k = 2 band by p99 0.25 / 0.48 / 0.39 codes and at most 0.90 / 2.46 / 1.45 codes (14 r_g / photon sphere / horizon), 0–14 pixels above one code, none above four. Its estimated uncertainty is therefore well below the 32-sample errors (p99 1.0–2.3, max 7–8) but **comparable to the 64-sample band maxima at the photon sphere** (4.3 against a reference spread of up to 2.5): it ranks 32 against 64 reliably and cannot resolve differences of a code or two between 64-sample variants. It is not exact.

**Composite display-domain reference.** Glare and tone mapping act on the whole accumulated image, so pasting the ring reference's display codes into the 64-sample frame is an approximation. Bound: `sched-exact` and `sched-total32` (TEMPORAL-01/02) share every scene pixel outside the k = 2 band and differ inside it by up to 43 / 14 / 14 codes; their display outputs outside the band differ by **at most 0.36–0.39 codes** (p99.9 0.00; no pixel above one code). The coupling of a band change to the rest of the display is therefore below 0.4 codes, under the smallest threshold reported here.

## 4. Native 8K encoder memory (sections 12–13)

`tools/temporal03_encode.py`, TEMPORAL-01/02's lossless 7680 × 3840 masters (distant and close-disk, 180 frames of I6-REF each; not re-rendered), one encoder at a time. Each encode is sampled every 0.5 s for its own committed memory and working set (process peaks), machine-wide commit charge and limit, available physical memory, page-file use, free space and output size.

**The machine envelope.** Commit limit 27.9 GiB (16 GiB RAM + page file). With the owner's usual applications open, **15.4 GiB** was committed before any encoder (Chrome 4.2 GiB, the Claude apps 2.3 GiB, system the rest); with Chrome closed, **11.0 GiB**. The safeguard stops an encoder above 90% of the commit limit (25.15 GiB) or below 15 GiB free disk. A first attempt also stopped below 0.75 and then 0.25 GiB of available physical memory; those floors stopped encodes that commit could still hold (Windows pages first), so physical memory is now recorded, not a stop condition; the aborted records are kept (`encode/distant/aborted-*.json`). Two later runs were invalidated by my own error, a decode check run beside them (`aborted-concurrent-check.json`), and rerun alone. With Chrome open, even the lightweight encoder stopped on the guard; the experiments ran with Chrome closed at the owner's agreement.

| x265 10-bit CRF 12, distant, 180 frames | Encoder peak commit / working set | Encode s | Mbit/s | Decoded pictures |
| --- | --- | --- | --- | --- |
| defaults (frame threads 4, pools 16, lookahead 20, ref 3, bframes 4) | 14.1–14.3 / 9.6 GiB; machine 25.1–25.25 GiB (guard 25.15): 60 frames passed, 120 and 180 stopped | 48 (60 fr) | 88.3 (60 fr) | — |
| frame threads 1 | 12.8 / 9.1 | 141 | 74.8 | **identical to defaults** (60-frame hash) |
| frame threads 2 / 3 | 13.3 / 13.8 | 130 / 130 | 74.8 | identical to frame threads 1 |
| pools 8 | 13.1 | 139 | 74.8 | identical |
| frame threads 1 + pools 8 | **12.2** / 10.3 | 123 | 74.8 | same metrics as frame threads 1 |
| lookahead 10 | 12.5 | 111 | 57.8 | different (luma RMS 3.33 against 2.76) |
| ref 2 | 14.2 | 139 | 75.1 | different (2.76) |
| bframes 2 | 13.6 | 117 | 72.9 | different (2.80) |
| lightweight (frame threads 1, lookahead 8, bframes 3) | 10.4 | 110 | 47.1 | different (3.62) |
| defaults at 60 / 120 / 180 frames | 14.3 / ≥ 14.1 / ≥ 14.1 (stopped) | | | |

**Causes.** The committed memory is a fixed pipeline cost at 8K, not a function of sequence or batch length: 14.3 GiB at 60 frames equals 14.2 GiB at 180 (TEMPORAL-01/02's 8.3 GiB at 24 frames was a pipeline that never filled). Frame threads add about 0.5 GiB each (12.8 / 13.3 / 13.8 / 14.2 for 1–4); a smaller pool and a shorter lookahead save 1–2 GiB; ref and B-frame counts save little. Only threading saves memory without changing the stream's pictures (frame threads 1–3 and pools 8 decode to the same bytes as each other, and frame threads 1 to the same bytes as the defaults over 60 frames).

**Decision (provisional).** Production defaults now `x265_params="frame-threads=1:pools=8"` (pictures of the standard encoder at 12.2 GiB committed: 1.3 GiB below the guard with the 11 GiB baseline; none with Chrome open), delivery batches of **180 frames** (3 × 60-frame checkpoints; memory measured flat from 60 to 180 frames; 600-frame batches were not attempted), closed GOPs of 60. Standard CRF 12 stays the quality control; the lightweight setting stays the fallback. Throughput: 0.7–0.8 s per 8K frame (distant), 0.9 s (close-disk). Page-file use peaked at 1.7 GiB. Encoding at 8K on this laptop requires closing memory-heavy applications; an encode with them open fails safely (stopped by the guard, partial output kept as `.partial`).

## 5. Keyframe pulse and GOP/batch architecture (sections 14–16)

All variants with frame threads 1 (identical pictures), closed GOPs, both masters. **Pulse into key** = mean frame-to-frame residual change into each key frame ÷ median change between non-key frames; **out of key** likewise for the frame after; **key RMS** = key frames' absolute error ÷ median of other frames'. Fidelity: luma RMS and p99 against the lossless master (10-bit R'G'B' codes), regional measures every 15th frame.

| Distant (continuous) | Mbit/s | Luma RMS / p99 | Pulse into / out of key | Key RMS ratio | Disk detail | Star peak | Near-black RMS |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A. CRF 12, GOP 60 (control) | 91.8 | 2.51 / 10.4 | 6.84 / 0.95 | 0.61 | 0.960 | 0.970 | 1.53 |
| B. ipratio 1.6 | 94.4 | 2.47 / 10.3 | 6.80 / 0.93 | 0.56 | 0.960 | 0.971 | 1.49 |
| B. ipratio 1.2 | 89.1 | 2.56 / 10.6 | 6.96 / 0.98 | 0.69 | 0.958 | 0.968 | 1.59 |
| B. pbratio 1.2 | 93.3 | 2.48 / 10.3 | 6.91 / 0.95 | 0.58 | 0.960 | 0.971 | 1.51 |
| C. CRF 10, GOP 60 | 114.5 | 2.15 / 8.8 | 6.34 / 0.91 | 0.59 | 0.967 | 0.977 | 1.33 |
| D. GOP 120 | 83.1 | 2.63 / 11.0 | 7.16 / 0.90 | 0.57 | 0.958 | 0.966 | 1.63 |
| D. GOP 180 (one key) | 74.8 | 2.76 / 11.6 | — | — | 0.957 | 0.960 | 1.74 |
| E. 300 Mbit/s (VBV 450 Mbit/s) | 191.1 | 1.83 / 6.8 | **8.20** / 4.14 | **2.98** | 0.947 | 0.966 | 1.67 |
| CRF 8 (02, default GOP) | 122.3 | 1.92 / 7.7 | — | — | 0.973 | 0.978 | 1.28 |
| 240 Mbit/s (02, default GOP) | 188.3 | 1.43 / 5.2 | — | — | 0.978 | 0.985 | 1.07 |
| CRF 12 independent 60-frame batches (02) | 88.8 | 2.56 / 10.6 | 6.91 / 0.97 | 0.71 | 0.958 | 0.968 | 1.60 |

| Close-disk | Mbit/s | Luma RMS / p99 | Pulse into / out of key | Key RMS | Disk detail | Star peak | Near-black RMS |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A. CRF 12, GOP 60 | 195.2 | 2.87 / 11.7 | 2.32 / 0.93 | 0.62 | 0.918 | 0.935 | 1.77 |
| B. ipratio 1.6 / 1.2 | 196.7 / 193.7 | 2.86 / 2.88 | 2.31 / 2.34 | 0.56 / 0.70 | 0.919 / 0.917 | 0.935 / 0.934 | 1.74 / 1.81 |
| B. pbratio 1.2 | 197.0 | 2.85 / 11.6 | 2.32 / 0.91 | 0.58 | 0.921 | 0.935 | 1.74 |
| C. CRF 10, GOP 60 | 252.4 | 2.40 / 9.6 | 2.21 / 0.93 | 0.61 | 0.933 | 0.951 | 1.50 |
| D. GOP 120 / 180 | 190.1 / 185.1 | 2.86 / 2.86 | 2.32 / — | 0.61 / — | 0.915 / 0.911 | 0.930 / 0.925 | 1.85 / 1.93 |
| E. 300 Mbit/s | 282.1 | 2.23 / 8.8 | 2.18 / 1.08 | 1.07 | 0.931 | 0.951 | 1.57 |
| **CRF 8 (now measured)** | 304.6 | 2.00 / 7.8 | — | — | 0.941 | 0.956 | 1.38 |
| 240 Mbit/s (02) | 218.5 | 2.57 / 10.3 | — | — | 0.921 | 0.938 | 1.72 |
| lightweight CRF 12 | 137.7 | 3.45 / 14.4 | — | — | 0.899 | 0.894 | 2.32 |

**Findings.**
- TEMPORAL-01/02's pulse is reproduced: **6.8× (distant), 2.3× (close-disk)** into key frames, for the continuous closed-GOP encode and for independently encoded batches alike (6.91 against 6.84: batch joins behave as ordinary key frames).
- The pulse is **not a quality loss at the key frame**: key frames have *lower* absolute error than the frames between them (key RMS 0.56–0.71 of the others), and the frame after a key changes no more than usual (out of key 0.9–1.0). Between key frames the compression error is nearly frozen in place (median change 0.55 codes RMS in the distant scene, against 2.5 codes absolute); a key frame replaces that whole pattern at once. The ratio is large in the distant scene because that scene's inter-frame change is tiny; in the close-disk scene the material moves and the ratio is 2.3.
- ipratio and pbratio move it by at most 2% either way; a stronger key frame (ipratio 1.6) slightly lowers the overall error. CRF 10 reduces the pulse slightly (6.34, 2.21) and the error by 14–16%. A longer GOP leaves each pulse unchanged and halves how often it occurs. The VBV-constrained 300 Mbit/s candidate **starves its key frames** (key error 3× the others, pulse 8.2, out-of-key 4.1): rejected; an average-bitrate candidate without a tight VBV (TEMPORAL-01/02's 240 Mbit/s) has the lowest error of all but uses the default GOP.
- No mitigation removes the pulse without worsening quality, and none was adopted to suppress the metric. The effective lever is error magnitude (CRF 10 or 8): smaller errors make the pattern switch smaller in absolute terms (distant: 0.54 × 6.3 ≈ 3.4 codes at CRF 10 against 0.55 × 6.8 ≈ 3.8 at CRF 12). Whether any of this is visible in a headset is untested (I11).
- **Recommendation (for review):** CRF 10 with closed GOPs as the trial delivery candidate (+25% bitrate, −15% error, detail and star peaks closer to the master); CRF 8 as the quality reference (+60%); keep the GOP at one or two checkpoints (60 or 120 frames) for seeking and batch independence; reject VBV-capped rates. The trial below was delivered at the CRF 12 control so that it is comparable with the accepted architecture; the final choice depends on I11 playback and the YouTube transcode, which this local master is not.

**Native crop motion around key frames.** `encode/<source>/crops/` (tool `tools/temporal03_crops.py`): native 512 × 512 crops of the master, the candidate and |error| × 16 for frames K−2 … K+2 around key frame 60, as PNG strips and lossless MP4 loops.

**What the crops show.** In a 512 × 512 high-detail native crop of the distant scene (x 3456, y 1664) the CRF 12 error is 6.3 and 6.7 codes RMS in the two frames before key frame 60, **2.5 at the key frame**, then 3.2 and 3.8: error accumulates through a GOP and the key frame resets it. CRF 10: 5.4, 5.7, 2.0, 2.9, 3.3. The VBV-capped 300 Mbit/s candidate inverts this (2.9, 3.2, **9.7**, 6.9, 5.2). Close-disk crop (x 3328, y 1280): 6.0, 6.1, 2.5, 4.5, 4.5 (CRF 12); 5.1, 5.2, 2.1, 4.0, 3.8 (CRF 10). The "pulse" is the visible boundary of that accumulation.

## 6. Native 8K production trial of I7-DEV (sections 17–18)

`tools/temporal03_trial.py`, `cosmic_engine/production.py`, `I7-DEV` at 7680 × 3840, real refinement and exact field. Records: `trial/trial.json`.

| Passage | Frames | Checkpoints | Delivery batches | Render s/frame | Base / boundary samples |
| --- | --- | --- | --- | --- | --- |
| distant (60 → ~58 r_g; its first 180 frames are TEMPORAL-01/02's I6-REF distant master frames) | 360–600 (4 s) | 4 × 60 | 2 × 120 (boundary at 480) | 7.23–7.34 | 4 / 32 |
| strong field (photon sphere at 13682) | 13622–13742 (2 s) | 2 × 60 | 2 × 60 (boundary at 13682) | 37.3–37.8 | 16 / 32 |

Render breakdown (frame-log means): distant: scene 4.17 s, boundary-refinement fields 1.52 s, base fields 0.61 s, readback 0.57 s, refinement composite 0.35 s; strong: scene 26.2–26.7 s, refinement fields 7.6 s, base fields 2.4 s, readback 0.6 s, composite 0.39 s (the display stage is not timed separately; it is inside the scene and readback figures). Packing and hashing 0.5 s, FFV1 writing 0.13–0.17 s per frame. Masters 29.1–29.3 MB per frame. Renderer process 5.15 GiB committed; FFV1 writer 2.58 GiB.

Delivery: CRF 12, closed GOP 60, `frame-threads=1:pools=8`, chroma left, BT.709 limited. Encoder 12.06–12.22 GiB committed, machine-wide peak 23.7 GiB (guard 25.15), page file ≤ 1.7 GiB; 0.70 s per frame (distant, 91 Mbit/s), 0.89–0.90 s (strong, 244–246 Mbit/s). Content check per batch: every frame, worst frame luma RMS 3.66–3.96 codes (distant) and 5.00–5.01 (strong), p99.9 ≤ 40, no problems. Assembled films (240 and 120 frames): 60/1 fps, timestamps steps 16.666–16.667 ms with no gap, colour tags tv/BT.709, chroma left, five spherical boxes (st3d, sv3d, proj, equi, uuid), no problems. Seeking to each batch boundary (`-ss`) decodes the same bytes as decoding through it.

| Recovery and integrity test (native 8K, I7-DEV) | Result |
| --- | --- |
| Renderer killed in segment 3 (frames 480–540, after 10 frames) | status after kill: segments 1–2 "manifest consistent", 3–4 "no master", the partial master kept as `.partial`; the rerun rendered only segments 3 and 4 |
| A finished segment's manifest deleted, another's corrupted | both rebuilt from the frame logs and verified by full decode (218 s), hashes equal to the originals, nothing rendered |
| Another configuration (`cinema_exposure=0.1`) on the same directory | refused (digest `b07f80e5d2531d55` against `a264a4069622fe4b`), nothing overwritten, every master still verifies |
| Encoder killed mid-batch (batch 480–600) | partial `.partial.mp4` kept, no record written; rerun encoded only that batch, rendered nothing |
| A byte of a delivered batch flipped | refused ("file differs from its record"); rerun re-encoded only that batch from masters; the film decodes identically to before (x265 output deterministic for the same settings) |
| Deep re-verification of deliveries | every batch's decoded frames match the SHA-256 recorded by the content check ("verified (decoded)"), independent of the masters |
| Bounded retention on a copy of the distant masters | each batch's masters deleted only after its content check; the film decodes identically to the keep-retention film |
| …then one delivery deleted | its segments had no masters: re-rendered from the recorded provenance (1,906 s), **all 120 re-rendered frames bit-identical to the originals' hashes**, film identical again |

**Content integrity of deliveries (section 18).** A delivery is accepted only after: encoder exit 0, exact frame count, the content check against its masters (each frame's luma RMS ≤ 8 codes and p99.9 ≤ 64; a delivery of the wrong frames, a shifted or truncated one, or a corrupt one fails it), and a record holding the file's SHA-256 and every decoded frame's SHA-256. The record is written last; anything earlier leaves only a `.partial` file. A later file check compares the file hash; a deep check decodes and compares frame hashes, which works after bounded retention has deleted the masters. A corrupt delivery cannot be mistaken for a valid batch.

## 7. Retention (section 19)

The default stays `keep`. **Correction to TEMPORAL-01/02:** bounded retention does not keep "the only recoverable source". After a batch's masters are deleted: the verified **lossy** delivery remains; the frames can be **re-rendered deterministically** from the recorded provenance under the same environment (demonstrated above on this machine and driver, 120 frames bit-identical); the **original lossless intermediate is no longer directly recoverable**. Bit-identical re-rendering across drivers or machines is not claimed. Each run now writes `provenance.json`: preset, overrides, configuration and digest, SHA-256 of every shader and engine source file, Python, NumPy, moderngl, moderngl_window, pyglet and glcontext versions, the FFmpeg version line, git commit and whether the tree was dirty, and the GL vendor, renderer and version strings. Bounded retention deletes nothing unless the batch's content check ran and its record verifies; deletion follows only the configured policy.

## 8. Verification cost (section 20)

| Check | Cost per 8K frame | Film (18,000 frames) | When |
| --- | --- | --- | --- |
| Initial validation: full decode of the master, every frame's SHA-256 against the frame log | 2.11–2.19 s (decode ≈ 1.65 s, the rest the pipe and hashing) | 10.5–11 h | once, right after writing |
| Later checks (resume, status, before encoding): SHA-256 of the file's bytes against the hash recorded at its last full decode; falls back to a full decode on any mismatch | **0.022 s** (≈ 100× cheaper) | 7 min | every later check |
| Delivery content check: master, delivery RGB and delivery YUV decoded together | 4.4–4.75 s | 22–24 h | once per batch, before acceptance (mandatory before bounded deletion) |

The file-hash check is equivalent evidence for an unchanged file: the same bytes decode to the same frames. Full decoding is never replaced by sampling before a master is deleted. A localhost socket read decoded frames about 8× faster than a Windows pipe and is used by the analysis tool; in the production checks, with three decoders open under memory pressure, it failed intermittently (WSAENOBUFS; first trial attempt, `trial/deliver-attempt1-socket.log`), so production keeps the pipe. The content check is now the largest verification cost; the obvious reduction, not implemented, is to record per-frame reference statistics while the frame is still in memory at render time, so that the check decodes only the delivery.

## 9. Updated film cost and storage (section 21)

Measured per-frame costs above, applied to the film's schedule (4 samples: 12,936 frames; 8: 60; 16: 5,004); the n = 4 cost spans 7.3 s (60 r_g) to 9.0 s (14 r_g), n = 16 spans 37.3–40.0 s. Estimated, not measured end to end; the full film was not rendered.

| Stage | Hours |
| --- | --- |
| Rendering (fields, scene, boundary refinement, display, readback) | 78–89 (I7-DEV; TEMPORAL-01/02's estimate 87) |
| of which boundary refinement (fields + composite, both regimes) | ≈ 17 |
| Packing, hashing, FFV1 writing | 3.1 |
| Initial master validation | 10.5–11 |
| Delivery encoding (CRF 12, frame threads 1) | 3.5–4.5 |
| Delivery content check | 22–24 |
| Assembly, tagging, film checks | < 0.2 |
| **Total** | **≈ 118–132 h (5–5½ days)** of serial machine time; about 96–105 h without the content check |

Storage: lossless masters 29.1–29.3 MB per frame, **≈ 525 GB** for the film (TEMPORAL-01/02 estimated 522 GB); deliveries at CRF 12, closed GOP 60: 91 Mbit/s (distant) to 245 Mbit/s (strong field), a few GB for the film. Free space on the system drive is 134 GB: the full set of masters does not fit with `keep`; an external drive or bounded retention would be needed (no purchase is requested here). Memory envelope: renderer 5.2 GiB committed plus FFV1 writer 2.6 GiB while rendering; full master decode 5.2 GiB; encoder 12.2 GiB (memory-heavy applications must be closed); stages run one at a time. All of this is provisional until I8 (journey, disk extent, clocks) and I10 (spatial convergence, performance).

## 10. Material field (section 10)

Adopted: **exact field at every base temporal sample** (`field_reuse="exact"`, I7-DEV). Three cases are distinct: (1) the exact field at every base sample, the adopted default; (2) field reuse inside masked refinement sub-samples, `boundary_field="stratum"` (the default with refinement): each sub-sample uses its base stratum's exact field; (3) exact field regeneration for every sub-sample, `boundary_field="exact"`. TEMPORAL-01/02 found (2) and (3) identical in the band to within the reported precision at all four 8K states (`refine` against `refine-xf`), including the photon sphere and horizon, where material motion is fastest; the check was not repeated here. R3 stays as a frozen control (`I6-REF`). No field interpolation is introduced. Revalidation after I8's physical material clock is recorded in the handover (section 13).

## 11. Metric consistency (section 22)

All comparisons use matched domains, regions and statistics: display-domain 10-bit codes of the same frames, luma with BT.709 weights, the same regions (band, annulus, sphere; or the encoder masks). The TEMPORAL-01/02 "50× or greater" figure compared delivery residual with temporal rendering residual on selected matched frames; it does not establish that compression dominates every physical or spatial rendering error (the narrow ring line's 7–8-code maxima and the bright lensed star images are not compression effects). The encoder diagnostic scenes are 3-second windows of continuous motion; TEMPORAL-01/02's intra-like stress cases (temporally unrelated frames) are not used here. General-region p99 is never used alone: band, annulus and maxima are reported for narrow structures. No headset validation was done; nothing here claims headset invisibility.

## 12. Physical time (section 23)

Verified against the code: every preset sets `fall_start = 60` r_g, and `InfallTimeline` maps film seconds 0–300 onto observer proper time from 60 to 0.75 r_g: **(2 / (3√2)) (60^{3/2} − 0.75^{3/2}) = 218.78 M**, which is **12.47 days** for scenario B (1 M = GM/c³ = 4,925.6 s for 10⁹ M☉); the material clock (`disk_time = proper_time / 4`) advances **54.70 M** (3.12 days). TEMPORAL-01/02's 77.2 M and 4.4 days are the interval from 30 r_g (`RadialInfall`'s default argument), not the film's; corrected in PHYSICS.md and in an erratum to the TEMPORAL-01/02 report. Four clocks: geometric time (units of M), the observer's proper time, the material clock, and film playback time (seconds; non-linear mapping to proper time, horizon at 80% of the film). The trajectory is unchanged; definitive clocks and source time belong to I8 and I9. Test: `tests/test_temporal03.py::PhysicalTime`.

## 13. I8 handover and mandatory I10 requirements (sections 24–25)

**I7 assumptions to revalidate when the journey changes (I8):**

| Assumption | Current basis | Revalidate by |
| --- | --- | --- |
| Base schedule 4/8/16 samples | strong-time switch at 217.6 s, current trajectory | re-running the localized references on the new journey's difficult states |
| Boundary angular movement | critical-curve band swept over the exposure for radial free fall | recomputing the geometric flag's sweep for the new observer motion |
| Boundary width k = 2 | section 3 (annulus residuals ≤ 4.35 codes) | repeating section 3 at the new difficult states |
| Boundary sample count 32 (64 quality) | sections 3 and TEMPORAL-01/02 | the ring reference at the new states, after I10's spatial target |
| Field reuse inside refinement (`stratum`) | identical to exact at the current material speed | repeating `refine` against `refine-xf` with I8's physical material clock |
| Shutter 180° (1/120 s) | TEMPORAL-01/01 | after the journey's speeds are known |
| Material temporal frequency | material clock = proper time / 4 | I8 physical clocks |
| Observer velocity and acceleration | radial free fall from rest at 60 r_g | the new journey |
| Strong-field exposure | 16 base samples from 5 r_g | the new journey's strong-field passages |
| Full-sphere temporal continuity | four 8K states and the trial passages | a new full-sphere set and trial |

I8 remains responsible for the mandatory outer-disk extension, cooler outer material and emission, updated reach and occultation, physical observer and material clocks, cinematic time compression, final journey composition, and exposure and white-balance reassessment. The temporal system is not tuned to the current compact disk and 300-second trajectory beyond the provisional choices above.

**I10 — Rendering convergence and performance (renamed).** Preserved and mandatory: a sample-count-independent physical and reconstruction footprint for stars; strong-field individual-star convergence; explicit-source capacity limitations; the preserved 30-degree-star failure; robust image-branch enumeration and integration; the crossing-5+ numerical excess (`tools/data/i10_cross5/`); and, **added: spatial convergence of the narrow higher-order disk images.** The 2 × 2 against 4 × 4 comparison of TEMPORAL-01/02 changes boundary values by up to 430% at the distant viewpoint; these are differences between estimators, not errors against a converged physical reference. I10 must establish an independently converged spatial target for these narrow images before the boundary sample count (32 against 64) or the band width is settled. None of these may be solved with artificial blur, enlarged stars, brighter glare or temporal oversampling alone.

## 14. Regression (section 26)

Final runs on the final code, nothing else running (`renders/refinements/TEMPORAL-01/03/regression/`):

| Run | Result |
| --- | --- |
| CPU suite | **193 passed**, 62 skipped (GL tests without the GL flag), exit 0 (`cpu.log`) |
| **Conventional full GL suite** | **255 passed, 0 crashes, exit 0** (358 s, `gl-full.log`); with the two runs of section 1, three clean conventional full runs after the correction |
| Process-isolated GL suite (`tools/gl_isolated.py`, one fresh process per test file, nothing skipped) | 255 passed, every file exit 0, no native crash (382 s, `isolated/isolated.json`) |
| TEMPORAL-01/01 freeze (`temporal02_freeze.py verify`) | exact |
| I6 temporal freeze (`temporal01_freeze.py verify`) | exact |
| TEMPORAL-01/02 freeze (`temporal03_freeze.py verify`: 2,475 artifact hashes, preset digests, schedule, 8K re-renders of I6-REF and I7-DEV) | exact |

Covered by these: every frozen preset and the interactive default (digests), TEMPORAL-01/01 and 01/02 controls, geometric refinement, exact fields, texture allocation order (the first-frame regression), resource lifetime (repeated renderers, window lifetime), resume and integrity (production tests and the trial), chroma siting and spherical assembly (production tests, trial films), and the preserved stellar and higher-order failing cases (their record tests). This is a clean conventional full-suite pass, not an isolated one; the isolated runner is an additional safeguard, not the evidence for the correction.

## 15. Unresolved risks and I7 closure

| Risk | Status |
| --- | --- |
| Native GL crash | **Resolved** (section 1): root cause demonstrated, corrected, two clean conventional full runs and a clean final run. Residual: the mechanism needs a pyglet window kept alive beside standalone moderngl contexts in one process; production never does this, and a test now forbids ending a window with `destroy()`. |
| 8K encoder memory | Standard x265 defaults need 14.1–14.3 GiB committed, over this laptop's safe envelope with its usual applications; `frame-threads=1:pools=8` gives identical pictures at 12.2 GiB, which fits only with memory-heavy applications closed. Encoding must be scheduled on a quiet machine; the guard stops it safely otherwise. 600-frame batches were not attempted (memory flat 60–180). |
| Keyframe pulse | Characterised, not removed: error accumulation within a GOP reset at each key frame; ipratio/pbratio/longer GOP do not change it; lower CRF reduces its absolute size. Visibility in a headset unknown (I11). |
| Content-check cost | 22–24 h for the film; a render-time reference statistic would remove most of it (not implemented). |
| Storage | 525 GB of masters do not fit on the system drive with `keep`; external storage or bounded retention needed for the film. A standby deletion list for old intermediates exists (`renders/cleanup-plan.json`), used only if free space falls below 40 GiB; nothing deleted. |
| Ring line and stars | 7–8-code single-pixel maxima on the ring line at 32 samples (3–5 at 64); bright lensed stars 10–18 codes outside the band: I10. |
| Context | The renderer's context is created by pyglet's legacy path and ignores the requested 3.3 core attributes; the output is identical either way; recorded, not changed. |

**Recommendation.** The temporal architecture (I7-DEV), the recoverable production workflow and its resource envelope are validated at native 8K on real passages, the native crash is resolved, and later-phase responsibilities are recorded. I7 can close on review, with the keyframe pulse's headset visibility (I11), the content-check cost and storage for the full film as recorded follow-ups. Stop here for independent review before closing I7 or starting I8.

## Files

- **New:** `tools/temporal03_freeze.py`, `temporal03_glcurrent.py`, `temporal03_glprobe.py`, `temporal03_glrepro.py`, `temporal03_glgc.py`, `temporal03_glnames.py`, `temporal03_glpyglet.py`, `temporal03_gcmode.py`, `temporal03_context.py`, `temporal03_band.py`, `temporal03_encode.py`, `temporal03_crops.py`, `temporal03_trial.py`, `temporal03_bundle.py`, `gl_isolated.py`; `tests/test_temporal03.py`; `tools/data/temporal03_freeze/temporal02.json`.
- **Changed:** `cosmic_engine/offline.py` (the `I7-DEV` preset only); `cosmic_engine/production.py` (file-hash re-verification, delivery content check and decoded-frame records, deep delivery verification, provenance, machine-wide memory stop, stage timing, memory-safe x265 defaults and 60/180/60 checkpoint/batch/GOP defaults, corrected retention documentation); `tests/test_cinematic.py`, `test_infall.py`, `test_schwarzschild.py` (windows closed instead of `destroy()`); `tools/sky01_gpu.py` (releases its GL objects); `docs/PHYSICS.md` (clocks); `docs/TEMPORAL-01-02.md` (errata appended).
- **Restore the accepted baseline:** `git checkout 90954ad -- cosmic_engine/ tests/ tools/sky01_gpu.py` (the frozen presets and the I6-REF output are unchanged either way; the test-window correction should be kept).
