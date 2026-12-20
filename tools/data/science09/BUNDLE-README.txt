SCIENCE-01/09 independent-review bundle
=======================================

Question: which disk boundary actually changes the interior view? Report: SCIENCE-01-09.md (identical to docs/SCIENCE-01-09.md). The /08
corrections: SCIENCE-01-08-corrections.md (identical to docs/). The brief is brief/SCIENCE-01-09-Codex.md.

Index
  SCIENCE-01-09.md              the report
  SCIENCE-01-08-corrections.md  the /08 corrections, with corrections/corrections08.json (the local reproduction of the review's findings)
  INDEX.md                      headline tables
  reconstruct.py                standalone (NumPy only): python reconstruct.py .  rebuilds the overlap, intervention, film and display tables
                                from tables/ and analysis/compact-rgb16-*.npz; its output when the bundle was built: reconstruct-check.txt
  code/science09-changes.patch  every code change since cdd021b (the completed /08 state); applies to a clean export of cdd021b and gives
                                exactly the files in code/files/ (checked when built); new files under tools/data/ are included as files only
  code/base-manifest.txt, code/final-manifest.txt   SHA-256 of each changed file before and after
  code/files/                   tools/science09/ (tracer, Windows wrapper, build, grids, reconstruct.py), tools/science09_*.py,
                                tests/test_science09.py, tools/data/science09/
  tables/                       state_integrals.json (per survey and state: sums, crossing cross-tabulations, baseline groups, radial bins,
                                sky, paired totals), frames.txt (R of the 27,000 frames), summary09.json and interventions09.json
  cpu/                          survey JSONs (surveys/, conv/), grid logs, models/edges.json (taper widths, removed columns, displacements,
                                column and depth-one height before and after), probes/ (tracer vs reference)
  corrections/                  corrections08.json
  maps/data/manifest.json       the display maps' manifest (maps stay local; hashes in local-files.json)
  display/                      the RTX run's results.json (the run's PNGs, RGB16 panoramas and ZIP stay local)
  analysis/                     display09.json, regions09.csv, views-*.png, compact lossless RGB16 at the last frame and 1.25 r_g
                                (decode: reconstruct.decode, or tools/science08_display.decode)
  regression/                   CPU, isolated GL and freeze logs, source hashes
  local-files.json              files kept locally, with sizes and SHA-256
  PHYSICS.md, BENCHMARKS.md, DECISIONS.md, PROJECT_STATUS.md   project records at packaging time

Reproduce: tools/science09/README.md lists every command.
