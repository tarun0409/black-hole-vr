SCIENCE-01/14 independent-review bundle: can the atmosphere radiate the power supplied to it?

Start with SCIENCE-01-14.md (the report) and SCIENCE-01-13-clarifications.md. INDEX.md has the headline film table.
  brief/                 the iteration brief, verbatim
  code/                  the patch from 5e2d38c (the completed /13 state), the changed files, and manifests (base and final hashes)
  clarifications/        clarifications13.json: refined fixed-T fluxes, corrected tail bounds, thermalisation depths
  feasibility/           scan-CASE.json: T_min = (q/(A rho))^2 for each heating law at 39 radii, five structures
  balance/               bench.json per structure (three laws, refinements, second guess, forces, depth markers, histories), radii-*.json (8-40 r_g)
  profiles/bench, radii  the solutions: m, rho, T, q, cooling (Em), absorption (Ab), F(m), target, nu grid and weights, F_nu, I_nu(u)
  profiles/tables        compact float32 table sets (33 radii): T, rho, I(r, lambda, u), log band ratio to the prescribed source
  source/                per-radius convergence diagnostics (CASE.json) and logs
  checks/                transition scale, direct solves at sampled rays, flat slab, omitted Compton exchange
  tables/                film-TAG-CASE.json (state integrals), film14.json, feasibility14.json, spectra14.json, held-*, radii.txt, frames.txt
  vsample/               stratified V samples: rays, selection probabilities, weights, both sources
  cpu/, cpu41/           denser-radius and 41-state film checks
  maps/, display/, analysis/   map manifest and bake log; runner results; display14.json, regions14.csv, peaks14.json, views, two lossless RGB16 checkpoints
  regression/            CPU suite, process-isolated GL suite and the eleven freezes, with the source hashes
  reconstruct.py         python reconstruct.py .   rebuilds the energy, bound, film, V and display tables (NumPy only)
