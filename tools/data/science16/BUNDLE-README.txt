SCIENCE-01/16 independent-review bundle: does recombination change the light seen during the fall?

Start with SCIENCE-01-16.md (the report) and SCIENCE-01-15-clarifications.md. INDEX.md has the headline film table.
Models: A fully ionised, free-free (as /15); B H/He ionisation balance; C = B + H I bound-free; D = C + He bound-free; N = D + H-.
  brief/                 the iteration brief, verbatim
  code/                  the patch from 82b1528 (the completed /15 state), the changed files, and manifests (base and final hashes)
  clarifications/        clarifications15.json: the /15 review figures recomputed; force-*.json: the 6.3 r_g force gradients under refinement
  scale/, atomic/        the pre-solve screen (review table, ratios to H and H/He free-free); cross-section, Milne, charge-root and level-truncation checks, constants
  profiles/              profile-CASE-LAW-MODEL-R.npz: T, rho, J_nu(m) in double precision, frequency cells and faces, ion fractions, n_e, opacity components,
                         heating, cooling and Compton terms, extinction and source at 550 nm, 2 um, both sides of the Balmer and Paschen edges, 2.42 and 3.85 um
  profiles/tables        compact float32 table sets by source: T, rho, electron opacity, H+ fraction, I(r, lambda, u), log band ratio to the prescribed source
                         NaN in main_I marks a cell where the solver returned no physical intensity; invalid_cells counts them by radius (tables/scan16.json)
  checks/                every diagnostic of every solved state (CASE-LAW-MODEL-R.json), accepted or not
  refine/, starts/, stability/   depth, frequency, angle, edge, tail and atomic variants; starting states and continuation; linear stability
  limits/                limits.json: size of the omitted metal and non-LTE physics (estimates); test-*.json: matched solves with changed opacity
  held/, fine/           source tables against direct solves at radii outside them; the film with those radii added (fine16.json)
  lines/, observer/      hydrogen-line estimate on the solved columns; band integrals at the actual g and angle on 0.05 nm steps
  tables/                coverage16.json (numerical acceptance, credible coverage, thresholds, light outside), film16.json, film16-41.json, radii.txt, frames.txt
  film/                  radius-binned light of P and E for every source at the 21 traced states (domain masks can be re-applied)
  vsample/, vsum.json, dark/, vcheck/   paired V draws (rays, probabilities, weights, all sources), totals, dark directions, numerical error
  maps/, display/, analysis/   map manifest and bake logs; runner results; display16.json, regions16.csv, views, two lossless RGB16 checkpoints
  figures/               the figures of the report
  regression/            CPU suite, process-isolated GL suite and the eleven freezes, with the source hashes
  reconstruct.py         python reconstruct.py .   rebuilds ionisation, opacity, energy balance, film, V and display numbers (NumPy only)
