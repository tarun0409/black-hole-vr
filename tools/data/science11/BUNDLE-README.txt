SCIENCE-01/11 independent-review bundle: how much extra support would change the image?

Start with SCIENCE-01-11.md (the report) and SCIENCE-01-10-clarifications.md. INDEX.md has the film and display headline tables.
  brief/                 the iteration brief, verbatim
  code/                  the patch from b2f5b2e (the completed /10 state), the changed files, and manifests (base and final hashes)
  clarifications/        clarifications10.json: the /10 review values recomputed from the archived /10 outputs
  structure/             inversion.json (the extra acceleration and pressure the Gaussian, p = 1.5 and p = 3 need, analytic and numerical, the
                         manufactured and conditioning checks), force_budget.csv (compact force budgets against column and height),
                         forward.json and forward_profiles.csv (forward solutions with added support at ten annuli), validation11.json (mesh,
                         top boundary, the shooting method)
  checks/                esurface.json: tau_es evaluated on the interpolated E surface, /10 blending against aligned blending
  cpu/models/            the profile model tables (.dat, depth-one heights) and per-row structure (.json, incl. matched heights and force
                         budgets); the binary shape tables (.vprof) stay local (hashes in local-files.json)
  cpu/screen/            the N = 384 screen of every candidate at the key states
  cpu/surveys/, cpu/conv/  survey summaries (21 and 41 states; numerical settings, N = 1536)
  cpu/probes/            key rays: tracer against the independent reference, and the fine check (reference samples, tracer step, orbit step)
  tables/                state_integrals.json (compact), frames.txt (the 27,000 playback radii), analysis11.json, tables11.md
  maps/data/manifest.json, display/ (runner results without the PNGs), analysis/ (display11.json, regions11.csv, coverage11.json, views,
                         compact lossless RGB16 for the last frame and 1.25 r_g)
  regression/            CPU suite, process-isolated GL suite and the eleven freezes, with the source hashes
  reconstruct.py         python reconstruct.py .   rebuilds the force inversion, the state and film tables and the display metrics (NumPy only)
