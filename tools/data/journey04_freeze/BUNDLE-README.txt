JOURNEY-01 / iteration 04 - confirming the I8 journey on the production path
=============================================================================
Start with JOURNEY-01-04.md (Summary first). It recommends that I8 can close; that decision is the reviewer's.

Evidence by report section:
   1  starting point                 freeze/journey03.json (revision, presets, all frame times, control hashes)
   2  clocks                         clock/ (audit, schedule, rotation, exposure)
   3  presentation on schedule B     present/grade.json, states.json, sphere-*.jpg; parity.json and log-parity.log
   4  outer texture at native 8K     d3/still.json and crops (*.png), motion-*.json, grid-motion.json, motion-*.mp4;
                                     present/join.json (joins); crop/ (cropped against full texture)
   5  ending by viewing geometry     ending/ (geometry, light, frames, storyboard-ending.jpg)
   6  temporal sampling              temporal/
   7  cost and memory                perf/ (control, crop, fine, crop-profile, cost)
   8  reproducibility, regression    rerender/rerender.json, log-rerender.log; regression/ (run.log is the index)
      code changes                   code/journey04-changes.patch, against revision 0b2c368

Texture variants: control = D3 2048x2048 (JOURNEY-01/03); fine = whole 4096 D3; crop = the used part of it (I8-DEV);
  fine23 = D2 and D3 at 4096; ultra = 8192-equivalent, diagnostic only.
regression/conventional-gl.log is the first full GL run, in which the encoder's memory guard stopped two tests.
  conventional-gl-rerun.log is the full repeat, with memory in conventional-gl-rerun-memory.csv.
motion-190rg-x2-diagnostic.mp4 is brightened; the other clips are not.
Left out for size: float arrays, scene-linear layers, the source snapshot ZIP (its hashes are in rerender.json).
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset or uploaded.
