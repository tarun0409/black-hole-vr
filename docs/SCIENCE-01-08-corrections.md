# SCIENCE-01/08 corrections

Recorded with SCIENCE-01/09 on 2026-12-20. The independent review accepted /08 for the tested atmosphere family and for the reference
decision:
- keep E, the vertical electron-depth-one surface, for film comparisons;
- use full V, distributed transfer, as a selective interior reference across profile tails;
- keep Hy as a diagnostic only.

The attribution of the interior excess to a specific boundary was left open. SCIENCE-01/09 tests it ([SCIENCE-01-09.md](SCIENCE-01-09.md)).

Every number below was reproduced locally before use, from the existing /08 surveys and per-ray records. Nothing was rerendered.
- **Tool:** `tools/science09_corrections.py`.
- **Output:** `renders/refinements/SCIENCE-01/09/corrections/corrections08.json`, included in the /09 bundle.

## What the review verified, reproduced

- **Gaussian V/E − 1.** +1.0047% as a 27,000-frame mean and +0.8842% as a ratio of integrated light. The last frame gives +6.2398% at
  N = 768 and +6.2321% at N = 3072.
- **No-hit rays at the last frame.** Rays missing E carry 3.9121% of total V, 66.6081% of the signed V − E and 61.2701% of |V − E|.
- **Display.** The Gaussian V vs E over-ten-code fractions at the two supplied checkpoints are 1.11224% (1.25 r_g) and 1.66301% (last
  frame) of the sphere. They were recomputed directly from the /08 lossless RGB16 evidence with the standalone decoder
  (`tools/science09/reconstruct.py`) and equal the /08 values.

## Corrections

1. **The inner and outer labels overlap. Neither measures an edge effect.**
   - The /08 classifier tested the inner flag first. At the last frame, after excluding thin rows and missed roots, 12,766 luminous rays
     were assigned to inner, and 10,270 of them also carry the outer flag. Those 10,270 carry 99.9966% of the class's light.
   - As shares of the total net excess:

     | Flags | Share |
     | --- | ---: |
     | Both | 53.87887% |
     | Inner alone | 0.00183% |
     | Outer alone | 12.43412% |
     | Thin rows | 0.29331% |

   - These are geometric labels: the ray passes through one or both cylinders inside the angular search window. Neither the 53.88% nor the
     0.00183% measures the effect of changing the inner boundary.
   - The /08 statements to correct:
     - "the inner ISCO edge (54% of the last-frame net excess) or the outer rim (12%)";
     - the "Inner (ρ = 6 edge)" and "Outer (ρ = 200 rim)" rows of the accounting table;
     - "it enters through the edges of the support".
   - SCIENCE-01/09 replaces the labels with:
     - ordered crossings over the whole orbit;
     - radial bins of the attenuated light;
     - controlled boundary changes on paired rays.
2. **The labels move with numerical settings while the light does not.**

   | Comparison | State | Inner label, share of net | V/E − 1 | V relative difference | E |
   | --- | --- | --- | --- | ---: | --- |
   | p15 → k-p15-eps15 (cutoff only) | horizon | 0.3865% → 13.740% | +5.05402% in both | 5.9e-13 | identical |
   | base → p2m (matched Gaussian) | 1.25 r_g | 10.5325% → 0.0805% | — | −1.9e-9 | identical |

3. **Bit identity, stated precisely.**
   - Base and base-recheck (before and after the curvature fix) give identical P, E and V totals at all 21 states: relative difference
     0.0. This holds for the survey totals in the JSON; the per-ray records of the recheck were not kept.
   - The matched controls leave E identical at all 21 states (0.0). This holds for E only.
   - V of p2m differs from the Gaussian baseline by up to 3.5e-9 relative, because p2m goes through the incomplete-gamma table.
   - k-p15-eps15 differs from p15 in V by 5.9e-13 relative.
4. **The /08 emission-radius histogram bins per-ray mean radii, not the light.** SCIENCE-01/09 accumulates each segment's attenuated
   contribution into radial bins, split at the bin edges. See SCIENCE-01-09.md §1.
5. **No-hit heights and depths are weighted statements.**
   - At the last frame, 12 luminous no-hit rays dip below 3.5 H, and five reach a vertical depth of 0.5 or more. All of them are in the
     thin-row subset.
   - They carry 6.5e-7 and 2.5e-7 of the no-hit light respectively.
   - Weighted: 99.99994% of the no-hit light stays at or above 3.5 H, and 99.99998% stays at τ_v < 0.5.
   - "Every no-hit ray stays at least 3.5 H high" should read "the no-hit light (by weight)", with these exceptions.
6. **Film range and hybrid recovery.**
   - The tested film range, including the light combination, begins at +0.5103%: frame mean of V/E − 1 from +0.5103% to +1.7669%.
   - The hybrid's recovery has two different measures:
     - integrated light, Σ(Hy − E)/Σ(V − E) over the frames: 10.99% of the Gaussian film net;
     - the ratio of frame-mean gains over E, fm(Hy/E − 1)/fm(V/E − 1): 20.74%. The /08 "21% over the film" is this ratio.
   - Temporal conclusions are limited to the measured linear-light samples: frames 26,995–26,999 and 26,039–26,043.
7. **Interior frames: 2,024, not 2,025.**
   - The scheduled horizon frame 24,975 evaluates to R = 1.9999999999998, so "R < 2" counted it as interior.
   - The horizon is now classified explicitly:
     - frames 0–24,974 are exterior;
     - frame 24,975 is the horizon frame, reported separately;
     - frames 24,976–26,999 are the strict interior.
   - Applied in `tools/science09_film.py`, with a test of the boundary.
   - Corrected tables, regenerated from the existing /08 surveys:

     | Variant | Film frame mean | Strict interior | Interior share of film integrated excess | Hy recovery, integrated / frame-mean ratio |
     | --- | ---: | ---: | ---: | ---: |
     | Gaussian | +1.0047% | +4.2499% | 15.3254% | 10.99% / 20.74% |
     | p = 3 | +0.5574% | +2.2552% | 14.2822% | 6.48% / 13.15% |
     | p = 1.5 | +1.5919% | +7.0110% | 16.3365% | 15.93% / 27.98% |
     | p = 3 matched | +0.7051% | +2.9023% | 14.6580% | 9.05% / 17.73% |
     | p = 1.5 matched | +1.3028% | +5.6144% | 15.7816% | 12.71% / 23.29% |
     | Proper height | +1.0074% | +4.2520% | 15.2658% | 10.94% / 20.68% |
     | Rotation r^−3/2 | +1.0057% | +4.2527% | 15.3172% | 10.98% / 20.72% |
     | Rotation, constant ℓ | +1.0045% | +4.2495% | 15.3263% | 10.99% / 20.74% |
     | Shear +5% | +0.8923% | +3.9023% | 15.9580% | 12.52% / 23.39% |
     | Shear −5% | +1.0991% | +4.5434% | 14.9180% | 9.97% / 18.92% |
     | Heavy combination | +1.7669% | +7.5625% | 15.7895% | 14.22% / 25.19% |
     | Light combination | +0.5103% | +2.1090% | 14.6266% | 7.12% / 14.40% |

   - The /08 "interior frames hold 14–16% of the film's integrated excess" stands: 14.28–16.34% with the strict interior. The /08
     interior values change only in the last digits.

## Unchanged

The film decision (one surface), the selective interior reference across profile tails, the hybrid's diagnostic role, the display
values, the profile-tail ranges and the numerical spread are unaffected by these corrections.
