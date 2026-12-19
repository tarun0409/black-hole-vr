SCIENCE-01/07 independent-review bundle
=========================================

Question: is keeping a single scattering surface (vertical electron depth one) robust when the atmospheric source changes, especially
near and inside the horizon? Report: SCIENCE-01-07.md (identical to docs/SCIENCE-01-07.md; its SHA-256 is printed by the bundle check).
Corrections to /06: SCIENCE-01-06-corrections.md. The brief is brief/SCIENCE-01-07-Codex.md.

Index
  SCIENCE-01-07.md             the report (summary, method, validation, convergence, sensitivity, Milne, display, timing, recommendation,
                               regression, files, limits and rollback)
  SCIENCE-01-06-corrections.md the correction record for /06 asked by the review
  INDEX.md                     headline numbers
  code/science07-changes.patch every code change since d74a7ab (the completed /06 state); applies to a clean export of d74a7ab and gives
                               exactly the files in code/files/ (checked when built; tools/data/ files are in code/files/ only)
  code/base-manifest.txt, code/final-manifest.txt   SHA-256 of each changed file before and after
  code/files/                  tools/science07/ (two-basis tracer, Windows wrapper, build, grid script, README with commands),
                               tools/science07_*.py, tools/science06_reference.py (additive slopes/ffmode), tests/test_science07.py,
                               tools/data/science07/ (Milne law table, probes, reference at four slopes, main and dense survey summaries)
  cpu/surveys/*.json           every survey summary (basis sums per state; per-grid settings and hashes); grid.log; film-main.json
  cpu/converge.json            convergence tables (film and key states; jitter spread)
  cpu/summary07.json           headline tables: film by slope, states, shifts, absolute and redistributed light, Milne, where V-E lies
  cpu/probes/                  probes07.json (basis vs tracer direct vs reference at slopes 0, 0.8, 1.5, 2.06; free-free variants; the
                               120-ray subsets), p800 tracer CSVs at steps 0.02 and 0.005, the reference at four slopes, the regenerated list
  cpu/milne/                   milne.json (laws, checks), convergence.txt
  maps/                        basis.json (trace times, hashes), validate-2.06.json (against the /06 prepared maps), slope manifests
  display/slope-{1.5,2.06}/    the unchanged runner (replay06.py) as run, results.json and the slope's map manifest; RGB16 panoramas,
                               runner PNGs, maps and ZIPs stay local (hashes in local-files.json)
  analysis/                    display07.json (control, matched, source, residual, linear light, luminance), regions07.csv,
                               views-slopes-*.png, compact-rgb16-{last,5rg}.npz: exact RGB16 of the surface and volume at slopes 2.06 and
                               1.5. Decode with decode() in code/files/tools/science07_display.py: the surface at 2.06 is stored as the runner
                               packs RGB16, the other three frames as differences from it modulo 65536 in the same packing.
  regression/                  CPU, isolated GL and freeze logs, source hashes before and after
  local-files.json             files kept locally, with sizes and SHA-256
  PHYSICS.md, BENCHMARKS.md, DECISIONS.md, PROJECT_STATUS.md   project records at packaging time
