SCIENCE-01 / iteration 05 - does a raised emitting surface change the visible film enough to model?
=====================================================================================================
Start with SCIENCE-01-05.md (Summary first). I9 stays open; nothing was promoted, no preset was made and no default changed. The production
renderer has no raised surface: every raised image here is the float64 reference's surface substituted into the steady GPU frame.

Evidence by report section:
   1  /04 corrections         corrections/corrections.json (estimators, direct O563 -> S563, native 16-bit statistics and the x3.75 window mapping);
                              corrections/native16/ (the stored 8K crops as 16-bit PNG); sphere/interior.json (zero-E and critical boundaries, test rays)
   2  resume checkpoint       code/files/cosmic_engine/offline.py, tests/test_science05.py (commit c7dea5d)
   3  surface model           height-model.json (H recomputed: identical to /04's table; optical depths; scattering photosphere and thermalisation
                              heights per radius)
   4  reference and checks    code/files/tools/science05_surface.py (solver), checks.json (another integrator; analytic plane), sphere/converge.json
                              (grid, step, quadrature), sphere/survey-512-first-run-image-label-bug.json (superseded: wrong image labels for slabs;
                              light and cover identical to the corrected run)
   5  transfer stages         sphere/survey-512.json (22 radii x C200 k = 0, 1, 4, 7; O563 at 7 radii: cover, rim, proxy, isotropic, limb, visible
                              XYZ, taper, movement, delay, by face and image), sphere/velocity-384.json (rotation off the plane), film.json
   6  on screen               layers/STEADY.json (the steady GPU control: resolved config, digest, hashes per state); present/present.json (per state:
                              calibration, presentation check, codes, dL*, dE, faces, light by face and image, geometry, decomposition);
                              present/seam.json; present/views/ (selected rectilinear views, 768 px: base, k1, k4, k7, |difference| x 10,
                              and for 4H: rho ratio, g ratio, mu, delay change, linear-light difference); pixels/*.json (reference run records)
   8  tests                   regression/ (run.log is the index; sources.txt / sources-after.txt)

View names: STATE-DIRECTION-TAG.png. Directions (yaw, pitch, horizontal fov, degrees; yaw positive to the right of forward = into the hole at the
film's fixed camera): forward (0, 0, 100), left (-90, 0, 100), down (0, -60, 100). Tags: base (steady thin), k1/k4/k7 (raised, same presentation),
k4-diff10 (max-channel |code difference| x 10, 8-bit codes), k4-rho-ratio (first radius raised / thin, colour 0.8 -> 1.2), k4-dg (g ratio 0.9 -> 1.1),
k4-mu and k0-mu (emission cosine 0 -> 1), k4-ddelay (delay change -2 -> +2 M), k4-linear-diff (log10 |linear difference| -6 -> -1). Colour maps run
dark blue -> magenta -> orange -> yellow; black is no value.
Sampling: the base is the renderer's (2 x 2 offsets, 4/8/16 + 32 times); the surfaces are point rays at pixel centres (2048 x 1024), instantaneous,
with the sampling bridge to 2 x 2 sub-pixel points in present/present.json (STATE@1024 against STATE@1024-s2).
Shares are of the whole sphere by solid angle; codes are 8-bit (RGB16 / 257); film means weight each of the 27,000 stored frames equally.

code/science05-changes.patch applies to 31ffbd7 (the completed SCIENCE-01/04) and gives code/files/ exactly; base-manifest.txt and
final-manifest.txt hash every changed file before and after. local-files.json lists what was left out (2K layers and reference arrays, presentation
codes, the remaining views), with hashes. They are kept locally.
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset, published or uploaded.
