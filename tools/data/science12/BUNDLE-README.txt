SCIENCE-01/12 independent-review bundle: can the disk column and support be constrained together?

Start with SCIENCE-01-12.md (the report) and SCIENCE-01-11-clarifications.md. INDEX.md has the film and display headline tables.
  brief/                 the iteration brief, verbatim
  code/                  the patch from 95f0571 (the completed /11 state), the changed files, and manifests (base and final hashes)
  clarifications/        clarifications11.json: the /11 review values recomputed, the skm70 density slope and the local height derivatives
  interp/                probes.json: g(0), int k ds, k + dg/ds, tau_es on E and heights against direct off-grid solves for the fixed (/10), aligned
                         (/11) and anchored (/12) blending, at the edges, the tau0 = 1 crossing, smooth rows and the radial transition
  column/                column_check.json and column_profiles.csv: structure for C = 1, 0.3, 0.1, 0.04 x four support laws at ten annuli
  path/                  the polar-path electron-depth diagnostic for comparison with published global simulations
  cpu/models/            the reduced-column model tables (.dat) and per-row structure (.json); the shape tables (.vprof) stay local
  cpu/screen/, cpu/surveys/, cpu/conv/  survey summaries (screen, 21 and 41 states; angular, orbit and transfer refinement)
  tables/                state_integrals.json (compact), frames.txt (the 27,000 playback radii), analysis12.json, tables12.md
  maps/data/manifest.json, display/ (runner results without the PNGs), analysis/ (display12.json, regions12.csv, coverage12.json, views,
                         compact lossless RGB16 for the last frame and 1.25 r_g)
  regression/            CPU suite, process-isolated GL suite and the eleven freezes, with the source hashes
  reconstruct.py         python reconstruct.py .   rebuilds the interpolation and column summaries, the state and film tables and the display
                         metrics (NumPy only)
