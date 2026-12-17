SCIENCE-01 / iteration 02 - does the inner disk need a separate emission time for its later images?
==================================================================================================
Start with SCIENCE-01-02.md (Summary first). I9 stays open; nothing was promoted.

Evidence by report section:
   1  corrected analysis            pivot/check.json, pivot/compare.json (old against new); delay/survey.json;
                                    compare/geometry.json, shares.json; logs beside them
   2  frozen benchmark              freeze/pivot.json (and freeze/i8.json)
   3  the second lookback           fit/sample.json, fit/fit.json
   4  the renderer path             validate/probe.json, null.json, access.json, lookup.json
   5  whole sphere                  compare/linear.json, display.json, view-*.jpg
   6  native 8K density             compare/native.json, native-*.png (lossless)
   7  motion                        compare/motion.json, windows.json, *.mp4, *-still.jpg
   8  cost                          perf/ (one process per file; -profile ends each stage in glFinish; compare.json)
   9  tests                         regression/ (run.log is the index; sources.txt: SHA-256 of the files that ran)
      code                          code/science02-changes.patch against 1912740; code/files/: new and changed files as they ran
      first-fit/                    logs and results of the superseded first curve, kept as a failed attempt

Recompute one horizon number without the engine: compare/horizon-crop.npz (NumPy; 96 x 96 native pixels, lossless).
   z = np.load("compare/horizon-crop.npz"); note = json.loads(str(z["note"])); q = z["inner_second"]
   y = lambda k: (z[k].astype(float) @ np.array(note["luma"]))[q]
   w = z["solid_angle"][q] * y("flat"); w /= w.sum(); ref = y("reference_half") / y("flat"); c = y("later") / y("flat")
   sqrt(sum(w (c - ref)^2)) / sqrt(sum(w (ref - sum(w ref))^2))      pivot 0.6465, later 0.0806, global 1.5876

Names: global = I8; phase = rotation only; pivot = one slice per material domain; later = pivot plus a map of its own for later images of the
inner domain, stored from response level 1 (43 MiB); later-full = the same with level 0 (171 MiB); two-pass = later-full emulated by two
images; orders-01 = the emulation of SCIENCE-01/01 with its per-state medians; reference, -half, -double = time-ordered ladder at inner
spacing 1, 0.5 and 2 M; flat = ring-mean disk. Lookback D = T_obs - T_em > 0, in M.
Stills: normal brightness above, |difference| from the first column x 8 below. Clips: x 4.
local-arrays.json lists every array left out for size, with its manifest. They are kept locally.
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset or uploaded.
