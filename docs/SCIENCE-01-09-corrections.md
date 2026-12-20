# SCIENCE-01/09 corrections

Recorded with SCIENCE-01/10 on 2026-12-20. The independent review accepted:
- the /08 corrections;
- the /09 conclusion that changing the column smoothly near either boundary has a small interior effect compared with changing the
  vertical profile;
- the reference decision: E for film comparisons, V selectively for the interior, Hy a diagnostic.

The review checked the ZIP integrity, both reports and the brief, all 27 source-manifest hashes, the 12 corrected /08 film rows, the
playback radii, the survey sums, the radial bins and both compact RGB16 checkpoints.

Every number below was reproduced from the existing /09 outputs; nothing was rerun.
- **Tool:** `tools/science10_corrections.py`.
- **Output:** `renders/refinements/SCIENCE-01/10/corrections/corrections09.json`, included in the /10 bundle.

## Corrections

1. **Survey size.** The main survey traces N² = 768² = 589,824 rays per state. B = 1024 is the number of orbit steps per π, not a ray
   count. The /09 report's "768 × 1024 rays per state" is wrong.
2. **Maxima over all states, with the observable named.** The /09 tables keyed only the labelled states, so they skipped R = 8 and
   other unlabelled states; R = 1 was included. Over all 21 states except the 300 r_g opening, the largest change in 100 (V − E)/P from the
   combined 1 + 20 r_g tapers is:

   | Profile | State | Change in 100 (V − E)/P | Seven numerical checks |
   | --- | --- | ---: | --- |
   | Gaussian | R = 1 | +0.06016 | +0.05564 … +0.07239 |
   | p = 1.5 | R = 1.25 | +0.10081 | — |
   | p = 3 | last frame | +0.03532 | — |

   - The /09 blanket ceiling ("≤ 0.03 points of D/P at the interior states") fails.
   - The interaction term reaches −1.43e-5 points for p = 1.5 at R = 8 (−3.3e-6 Gaussian, −5.6e-8 p = 3), not "below 1e-5 at every
     state".
   - These changes are small and sometimes resolved: the Gaussian R = 1 change keeps its sign across all seven numerical checks.
   - The corresponding strict-interior frame means of 100 (V/E − 1) shift by +0.01862 (Gaussian), +0.03619 (p = 1.5) and +0.01009 (p = 3)
     points. The /09 film table is correct.
3. **Display.** The last-frame 0.04224% of the sphere over ten codes is the Gaussian combined-taper change in the signed V − E residual.
   - The /09 display covered five Gaussian checkpoints only.
   - Neither the heavy-tail peak (p = 1.5 at R = 1.25) nor the Gaussian peak (R = 1) had a matched display test.
4. **Keep the interventions apart.** Smooth column tapers, sharp displacements, wall conventions and source-off controls answer different
   questions. The /09 summary statements "no boundary measurably changes the interior view" and "no tested boundary changes the interior"
   should read: *smooth changes of the column near either boundary have a small interior effect compared with changing the vertical
   profile*.
   - Sharp displacements are dominated by the wall convention. Without a wall rule, an exposed face is lit sideways by the deep source;
     with the mirrored black inner wall, the 0.4971 r_g displacement still changes D by +0.37% of P at the last frame.
   - Source-off bands measure the band's own received emission, not a boundary change.
5. **The opening trend is sampled, not a proven divergence.** At 300 r_g, V/E − 1 grows as the outer taper narrows over the sampled widths
   (20 → 0.05 r_g: +0.35% → +35.6%). This does not prove mathematical divergence as the width tends to zero. "No convergent zero-width
   limit" and "diverges" should read "grows without levelling off over the sampled widths".
6. **Gas inside the ISCO remains untested.** The inner tapers only move the column outward.
7. **Radial origin, stated precisely.** By the /09 radial-bin accounting:

   | State | 8–40 r_g share of Gaussian V on rays missing E | 8–40 r_g share of the net V − E |
   | --- | ---: | ---: |
   | horizon | 80.26% | 83.66% |
   | last frame | 92.39% | 83.46% |

   - The net share per bin is the attenuated V emitted in the bin minus the E light whose hit lies in the bin.
   - These annuli are prioritised in SCIENCE-01/10, while the transfer keeps the full support.
   - Where light is emitted does not by itself measure how sensitive the result is to a local change there.

## Unchanged

The reference decision, the film estimates, the factorial structure (inner and outer effects additive), the profile-tail dominance, the
display values at the five tested checkpoints and the outer-rim opening sensitivity are unaffected.
