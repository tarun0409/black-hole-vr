SCIENCE-01/08 independent-review bundle
=========================================

Question: does the upper atmosphere require a separate interior reference? Report: SCIENCE-01-08.md (identical to docs/SCIENCE-01-08.md;
its SHA-256 is printed by the bundle check). The brief is brief/SCIENCE-01-08-Codex.md.

Index
  SCIENCE-01-08.md            the report
  INDEX.md                    headline numbers
  code/science08-changes.patch   every code change since 0b6dade (the completed /07 state); applies to a clean export of 0b6dade and gives
                              exactly the files in code/files/ (checked when built; tools/data/ files are in code/files/ only)
  code/base-manifest.txt, code/final-manifest.txt   SHA-256 of each changed file before and after
  code/files/                 tools/science08/ (variant tracer, Windows wrapper, build, grid scripts, replay08.py, README with commands),
                              tools/science08_*.py, tests/test_science08.py, tools/data/science08/ (key radii, the 580-ray probe list and
                              tags, survey summaries of every variant: per-state basis sums, totals, ray-class accounting, no-hit
                              distributions, where fields)
  rays/base-{1.25rg,last}-rays.npz   the baseline survey's per-ray records at 1.25 r_g and the last frame (N 768, 589,824 rays), the fields
                              that reconstruct the no-hit split and the class accounting (w, alpha, psi, plane, es, volume, hyb, ce, dark,
                              occ, vbefore, minS, maxTau, minDist, depth, rhoW, height, entIn, entOut, exIn, exOut, thinRow, missed, term;
                              classes as in tools/science08_survey.classes)
  cpu/surveys/*.json          every survey summary, including the superseded first pass (before-curvature-fix/), and the logs
  cpu/summary08.json, cpu/tables.txt   film, state, check and accounting tables
  cpu/probes/                 probes08.json (tracer vs independent reference, six variants, 580 rays, steps 0.02 and 0.005), the ray list
  maps/                       basis.json (trace times, hashes, tracer logs), validate-vs-07.json, data/manifest.json (kinds, pairs, states,
                              layer hashes, per-kind mean Y and coverage)
  display/science08-*/        the RTX run's results.json; RGB16 panoramas, runner PNGs and ZIP stay local (hashes in local-files.json)
  analysis/                   display08.json (control, matched pairs, faces and forward window, residual changes, linear light, hit
                              boundary, temporal, luminance), regions08.csv, views-*.png, tables.txt, compact-rgb16-{last,1.25rg}.npz:
                              exact RGB16 of es, volume, hybrid, plane, es_p15, volume_p15, hybrid_p15. Decode with decode() in
                              code/files/tools/science08_display.py: es in the runner's packing, the others as differences from it modulo
                              65536 in the same packing.
  regression/                 CPU, isolated GL and freeze logs, source hashes before and after
  local-files.json            files kept locally, with sizes and SHA-256
  PHYSICS.md, BENCHMARKS.md, DECISIONS.md, PROJECT_STATUS.md   project records at packaging time
