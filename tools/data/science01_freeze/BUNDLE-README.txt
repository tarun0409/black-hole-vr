SCIENCE-01 / iteration 01 - closing I8, and when the disk emitted its light
===========================================================================
Start with SCIENCE-01-01.md (Summary first). I8 is recorded closed; I9 stays open for the reviewer.

Evidence by report section:
   1  I8 repair and repeat          i8/ (run.log is the index; compare.json old against new; logs of every command)
                                    i8/present-v2/ (states with hashes, grade, parity, join, the extra 60 r_g control)
   2  frozen control                freeze/i8.json (configurations, digests, schedule, frame hashes, environment)
   4  before the opening            validate/history.json
   5  the lookback                  delay/check.json, delay-check.log; validate/shader.json
   6  what the film contains        delay/survey.json, higher.json, images.json, pivot.json
   7  methods                       validate/marker.json; methods/direct.json, converge.json, converge-native.json, spans.json
   8  results                       compare/linear.json, display.json, view-*.jpg; motion/measure.json, *.mp4, *-still.jpg
   9  cost                          perf/ (i8, pivot, each also synchronised; compare.json)
  10  tests                         regression/ (run.log is the index; sources.txt: SHA-256 of the files that ran)
      code                          code/science01-changes.patch against 5204ca7; code/files/: the new and changed files as they ran

Names: global = I8; phase = rotation only; pivot = one slice per material domain (the opt-in mode); pivot2 and orders = emulated variants
with two inner slices; reference = time-ordered ladder of slices. Lookback D = T_obs - T_em > 0, in M.
Stills: top row at normal brightness, bottom row |difference| from the reference x 8. Clips: x 4, graded without glare.
Left out for size: linear image arrays (methods/*.npz, motion/*.npz), /04 layers and layers-v2, geometry caches. They are kept locally.
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset or uploaded.
