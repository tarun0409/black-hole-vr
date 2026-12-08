# Cosmic Engine

- When the owner supplies a detailed requirements prompt, append it verbatim to the root [requirements.md](requirements.md) before starting the work. Save later supplements and revisions as separate entries. On every catch-up, read requirements.md alongside snapshots.md.

- Update snapshots.md and the relevant project records after each completed task within an iteration. Record partial progress when interrupted.

- Start with the root [snapshots.md](snapshots.md) for the current review state and decision history. Read README.md, docs/PROJECT_STATUS.md, docs/ROADMAP.md and the relevant decisions before resuming.
- After every iteration, including rejected or incomplete experiments, append a dated snapshot to snapshots.md and refresh its “Where to resume” section. Record decisions, alternatives, rationale, owner feedback, verification, artifacts, open issues and the next authorized action. Record later review outcomes and changes in direction when they arrive. Preserve earlier entries and keep the linked project records consistent.
- Stop at each milestone for owner review. Update the checkpoint with work completed, artifacts, decisions, known issues, open questions and the next concrete action.
- Generate primary visuals procedurally in code. Avoid generative imagery and manually authored assets for the first experience.
- Keep Python application logic and GLSL separate. Start with simple, testable implementations and configuration for meaningful inputs.
- Treat the owner as an experienced software engineer. Explain graphics concepts when they arise.
- Document scientific models, assumptions and artistic approximations in docs/PHYSICS.md.
- Record measured performance in docs/BENCHMARKS.md. Distinguish interactive frame intervals, GPU execution time and offline throughput. Verify OpenGL device selection from its renderer string.
- Evaluate local performance before considering hardware purchases or cloud GPUs. Defer FFmpeg until video work and avoid installing full game engines or the CUDA toolkit during setup.

## Visual and scientific refinement

The goal is exceptional cinematic quality with scientific credibility and practical rendering performance. Phase 6 is paused until the owner approves resuming it after the Phase 4 and 5 refinements.

1. Work on one improvement at a time. Assign an improvement ID and iteration number, and preserve the previous accepted implementation as the comparison baseline. Keep each change independently revertible and keep unrelated work outside the improvement.
2. Capture reproducible before-and-after screenshots. Match the camera position and orientation, simulation timestamp, framebuffer resolution, exposure, and other relevant settings. Record the exact commands or configuration and identify the baseline used.
3. Save comparison artifacts in `renders/refinements/<improvement-id>/<iteration>/` with consistent before-and-after names. Capture additional viewing angles when relevant. Produce short, matched animation samples when the change affects motion or temporal consistency.
4. Capture review images and benchmark the baseline and candidate on the RTX 3050 under equivalent conditions. Confirm the active renderer from `GL_RENDERER`. Treat an unavailable RTX context as a measurement blocker. Record resolution, scene and settings, sample duration or frame count, and what the timing includes. Identify any metrics that could not be measured.
5. Deliver a structured completion report with the objective, changes implemented, technical approach, files modified, scientific assumptions and approximations, validation results, before-and-after performance metrics, known limitations, potential regressions, and paths to the comparison artifacts. Include how to restore the accepted baseline.
6. Each improvement receives independent review in a separate ChatGPT conversation before acceptance. Provide enough context and evidence for that review. Stop after delivering the report and wait for explicit acceptance or further refinement instructions before advancing. Treat revisions as new iterations of the same improvement and keep the prior evidence.
