SCIENCE-01/15 independent-review bundle: can Compton scattering balance the disk atmosphere?

Start with SCIENCE-01-15.md (the report) and SCIENCE-01-14-clarifications.md. INDEX.md has the headline film table.
  brief/                 the iteration brief, verbatim
  code/                  the patch from 911b463 (the completed /14 state), the changed files, and manifests (base and final hashes)
  clarifications/        clarifications14.json: the /14 review figures recomputed, the repaired V table
  v14/                   the /14 draws, the same rays on the converged path (redo-*), sampler (population-*) and support (support-*) tests
  profiles/bench         benchmark states, double precision: T, rho, J_nu(m), frequency faces, weights, all heating and cooling terms, residual, flux
  profiles/tables        compact float32 table sets (33 + 6 radii, three heating laws): T, rho, I(r, lambda, u), log band ratio to the prescribed source
  bench/, screen/        every check of the states at 14.149 r_g (five structures) and at 8-40 r_g (f70-C1, f70-C0.04)
  source/                per-radius checks of the film structures at 39 radii (CASE.json per heating law, pieces/)
  refine/, lambda/       separate refinements and starting states; coupling strength 0 to 1, continuation from the ramp control
  oldfield/              Compton exchange on the coherent /14 field; the tenuous limit at the inner radii
  checks/                direct solves at sampled film hits, withheld radii, flat slab, spectral shape
  tables/                state-CASE-LAW.json (state sums), film15.json, domain15.json (supported domain and excluded light), radii.txt, frames.txt
  vsample/, cpu/         paired V draws (rays, probabilities, weights, all sources), vsum.json; cpu41/ the 41-state check
  maps/, display/, analysis/   map manifest and bake logs; runner results; display15.json, regions15.csv, views, two lossless RGB16 checkpoints
  regression/            CPU suite, process-isolated GL suite and the eleven freezes, with the source hashes
  reconstruct.py         python reconstruct.py .   rebuilds the atmosphere, V, film and display numbers (NumPy only)
