SCIENCE-01 / iteration 04 - how much sky and disk a finite emitting surface hides
================================================================================
Start with SCIENCE-01-04.md (Summary first). I9 stays open; nothing was promoted, no preset was made and no default changed.

Evidence by report section:
   1  checkpoint 1                     freeze/combined.json (the working combination, recorded from the untouched /03 engine); checkpoint1/ (logs);
                                       code/: the resume, setup and preflight fixes and tests/test_science04.py
   2  controls                         extent/<control>.json: resolved settings, changes to I8-DEV and digest of each control
   3  geometry                         geometry/cover-N.json (float64 reference at N x N, the reviewer's table); code/files/tools/science04_geometry.py,
                                       science04_pixels.py (pixel -> launch angle, the mask comparison)
   4  height                           height/thickness.json (H of scenario B), height-512-129.json and height-1024-257.json (convergence), survey logs
   5  viewer                           compare/extent.json (every state and pair: classes, light, display codes, faces, shared-region change, mask
                                       agreement); summary.json (film-weighted); timeline.csv (all 27,000 frames: time, observer radius, samples);
                                       compare/images/ (2K masks and |difference| x 10 for four states); compare/seam.json;
                                       native/ (8K: hashes, memory and driver counters per control; 640 x 480 crops at the windows of largest change);
                                       sequence/sequence.json (frames 3,297-3,326)
   7  tests                            regression/ (run.log is the index; sources.txt and sources-after.txt: the commit and the hashes of uncommitted
                                       files as they ran, checked again afterwards; isolated/: one log per GL test file)

Controls: C200c = I8-DEV; C200u = crop ""; C400 = + extent 400; O563 = + extent 563, smooth "400,486", ramp 100; S563 = O563 with smooth
"200,260"; WORKING = I8-DEV + disk_delay "later", boundary_schedule "fused", boundary_buffers "shared". Delay is off in every control but WORKING.
Sampling conventions: shares are of the whole sphere by solid angle unless stated; display codes are 8-bit (RGB16 / 257); a frame's weight is its
duration, and each frame takes the value of the nearest surveyed state.

code/science04-changes.patch applies to 0ea47db (the completed SCIENCE-01/03) and gives code/files/ exactly.
native-attempt1/ holds the first 8K attempt's logs and JSON (driver counters read too late; frame hashes identical to native/).
local-files.json lists what was left out (layer arrays, pixel references, 16-bit crops, the reviewer's own /03 material, superseded masks), with
hashes. They are kept locally.
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset, published or uploaded.
