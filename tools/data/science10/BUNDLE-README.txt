SCIENCE-01/10 independent-review bundle: can the disk support the atmosphere we render?

Start with SCIENCE-01-10.md (the report) and SCIENCE-01-09-corrections.md. INDEX.md has the film and display headline tables.
  brief/                 the iteration brief, verbatim
  code/                  the patch from 8eb29f0 (the completed /09 state), the changed files, and manifests (base and final hashes)
  corrections/           corrections09.json: the /09 review values reproduced from the /09 outputs
  structure/             force_check.json (support deficit, analytic and numerical), residuals.csv (cumulative and local force residuals of the
                         Gaussian and p = 1.5, 3 against column and height), annulus_profiles.csv (the grey hydrostatic solution at the seven
                         radii for the baseline heating, the quadratic heating and the relativistic gravity), solutions.json, validation.json
  cpu/models/            the profile model tables (.dat) and per-row structure (.json); the binary shape tables (.vprof) stay local (hashes in
                         local-files.json)
  cpu/surveys/, cpu/conv/  survey summaries (21 and 41 states; numerical settings)
  cpu/probes/            key rays: tracer against the independent reference, and the finer check
  tables/                state_integrals.json (compact), frames.txt (the 27,000 playback radii), analysis10.json (state, film, convergence)
  maps/data/manifest.json, display/ (runner results without the PNGs), analysis/ (display10.json, regions10.csv, views, compact lossless RGB16
                         for the last frame and 1.25 r_g)
  regression/            CPU suite, process-isolated GL suite and the eleven freezes, with the source hashes
  reconstruct.py         python reconstruct.py .   rebuilds the force check, state and film tables and the display metrics (NumPy only)
