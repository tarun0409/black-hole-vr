SCIENCE-01/13 independent-review bundle: does the prescribed source predict the light that escapes?

Start with SCIENCE-01-13.md (the report) and SCIENCE-01-12-clarifications.md. INDEX.md has the film and display headline tables.
  brief/                 the iteration brief, verbatim
  code/                  the patch from 74e505e (the completed /12 state), the changed files, and manifests (base and final hashes)
  clarifications/        clarifications12.json: the /12 review values recomputed (skin against skinmu, mixed face intervals, C = 1 controls)
  depths/                depths.json, depths.csv: grey Kramers and free-free effective depths (local and integrated) per structure and radius
  transfer/              bench.json (analytic and Milne benchmarks, the reviewer table at 14.149 r_g with its convergence), spectra.json,
                         angular_spectra.csv and energy.csv (F(m)/F0 against 1 - mu and the heating residual), logs
  profiles/              compact float32 profiles per structure: T and rho on the column grid, the emergent I(r, lambda, u), the band ratio tables
  source/                table summaries and logs (the full tables stay local)
  cpu/screen/, cpu/film/, cpu/refine/   per-state sums: N = 384 screen, the 21-state film at N = 768, the skinmu refinement
  tables/                state-*.json (per-state sums), radii.txt, frames.txt (the 27,000 playback radii), film13.json, held13.json
  vrays/                 vrays13.json: V with the prescribed and the solved source on identical selected rays
  maps/data/manifest.json, display/ (runner results without the PNGs), analysis/ (display13.json, regions13.csv, views,
                         compact lossless RGB16 for the last frame and 1.25 r_g)
  regression/            CPU suite, process-isolated GL suite and the eleven freezes, with the source hashes
  reconstruct.py         python reconstruct.py .   rebuilds the energy, limb, state, film, V-ray and display tables (NumPy only)
