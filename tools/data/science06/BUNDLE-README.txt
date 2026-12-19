SCIENCE-01/06 independent-review bundle
=========================================

Question: does integrating emission through a stratified atmosphere change the result enough to replace the vertical-electron-depth-one
(scattering) surface in the reference? Report: SCIENCE-01-06.md (identical to docs/SCIENCE-01-06.md; its SHA-256 is printed by the
bundle check). The brief is brief/LOCAL-CODEX.md.

Index
  SCIENCE-01-06.md            the report (summary, validation, light, display, timing, regression, limits, rollback)
  INDEX.md                    this index in short, with the headline numbers
  brief/LOCAL-CODEX.md        the brief as received
  code/science06-changes.patch  every code change since ab9d18e (the reviewed /05 state), including the /05 review patch (a355c2d);
                              applies to a clean export of ab9d18e and gives exactly the files in code/files/ (checked when built)
  code/base-manifest.txt, code/final-manifest.txt   SHA-256 of each changed file before and after
  code/files/                 the final files: tools/science06/ (supplied tracer and scripts unchanged, Windows wrapper, build),
                              tools/science06_reference.py, _maps.py, _analysis.py, _bundle.py, tests/test_science06.py, the review
                              patch's files, and tools/data/science06/ (model table, ray lists, supplied and Windows survey CSVs, probe
                              comparisons, limb sensitivity)
  patch/                      independent check of the /05 review patch (delay and terminal crossing vs a pi/32768 RK4)
  cpu/                        film estimates (all grids), the supplied summary script's output, tracer-vs-reference validation
  maps/manifest.json          the prepared maps' manifest (the .npz maps stay local; hashes in local-files.json)
  maps-rebuilt/rebuild.json   the maps rebuilt on Windows from source, compared with the prepared ones
  display/science06-*/        the RTX run: results.json and the runner's 60 matched PNG views (front, left, right); the RGB16 panoramas
                              and the run's own ZIP stay local (hashes in local-files.json)
  analysis/                   analysis.json (lossless read-back, recomputed metrics, regions, linear-light split, cover),
                              regions.csv, views-*.png (six directions incl. back, up, down, and difference heat maps)
  regression/                 CPU, isolated GL and freeze logs, source hashes before and after
  local-files.json            files kept locally, with sizes and SHA-256
  PHYSICS.md, BENCHMARKS.md, DECISIONS.md, PROJECT_STATUS.md   project records at packaging time

Reproduce: tools/science06/README.md lists every command (build, surveys, probes, display runner, analysis, map rebuild).
