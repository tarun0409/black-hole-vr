SCIENCE-01 / iteration 03 - the compact later map without making each field twice
================================================================================
Start with SCIENCE-01-03.md (Summary first). I9 stays open; nothing was promoted and no preset was made.

Evidence by report section:
   1  frozen control and corrections   freeze/later.json (freeze/pivot.json, freeze/i8.json: the earlier ones); evidence/primary.json, clock.json,
                                       light.json, later-shares.json
   2  the live path, premises          live/separate-1024.json (before), live/schedule-, buffer-, combined-1024.json (after)
   3  implementation                   code/science03-changes.patch against d145a22; code/files/: new and changed files as they ran
   4  equality                         equal/frozen-MODE-WIDTH.json (SHA-256 per frame against the freeze), frozen-*-reverse, window-*.json, resume-512.json
   5  time and memory                  perf/ (one process per file: raw frame timings, hashes of timed frames, memory marks, texture ledger);
                                       perf/compare.json: tables and projection; windows-events.txt: driver resets logged meanwhile
      pictures                         images/ (lossless crops of the horizon frame by both paths, their difference x 65535, the mask)
   6  tests                            regression/ (run.log is the index; sources.txt: SHA-256 of the files that ran, checked again afterwards)
study-run.log indexes the study runs with their exit codes; study-sources.txt and -after.txt: the sources they ran.

Modes: separate = the frozen path (default); schedule = boundary_schedule "fused"; buffer = boundary_buffers "shared"; combined = both.
Configuration of every run: the I8-DEV preset with disk_delay = "later" plus those two settings; digests in each file.
local-files.json lists what was left out (raw memory samples), with hashes. They are kept locally.
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset or uploaded.
