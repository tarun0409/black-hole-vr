# SCIENCE-01/12 · Clarifications from the independent review

Recorded in SCIENCE-01/13 (2026-12-21). The review accepted /12 as a **conditional sensitivity study**, with the qualifications below. The original /12 records are unchanged.

## What the reviewer checked (reviewer checks, not local tests)

- The 225 archive entries, both documents, the brief and the 25 manifest hashes.
- The playback radii, the 228 film reductions, 17 direct comparisons, and three signed residual comparisons at each of the two RGB16 checkpoints.
- A separate collocation solve in ln μ with ln(p_g/μ), top τ_es = 1e−9 and sampled profiles as initial guesses. All 160 depth-one heights agree within 5e−6 H.

The local /12 results (359 CPU tests passed and 84 skipped, 443 isolated GL tests passed, 11 freezes exact) remain in docs/SCIENCE-01-12.md §9, separate from these reviewer checks.

## Clarifications

Recomputed by `tools/science13_clarifications.py`, which writes `renders/refinements/SCIENCE-01/13/clarifications/clarifications12.json`. The skinmu refinement comes from new runs (`tools/science13/skinmu-refine.sh`).

1. **The interpolation repair stands.** The five C = 1 controls change the checked film quantities by less than 0.00001 percentage points. At the final frame f70-C1's E is identical to /11's (0 raw units), and V peaks at 32 raw units, 32/257 = 0.125 code. The stored anchored ∫k ds differs from 1 by up to 2.03e−6 at the tested midpoints. The exact continuum identities carry finite table and quadrature errors.
2. **Mixed face/no-face intervals.** On the f70 table exactly one interval is mixed: 6.000129–6.000166 r_g, with τ0 = 0.793 → 1.131 and faces 0 → 2.97e−5 r_g. There the interpolated face is positive while the one-sided τ0 is below one, and τ_es on that face is about 0.904 (0.880 for skm70).
   - **What the tracer does there.** It treats the positive interpolated face as an E surface. This is a truncated edge that occults, not a missing surface. V keeps the real column.
   - **Bound.** Over every /12 survey case and the key states, E light from hits in 6–6.0003 r_g is ≤ 6.6e−8 % of E and V light from there ≤ 5.1e−8 % of V. In 6–6.01 r_g the figures are ≤ 0.0043% and ≤ 0.0046%.
   - **Convention.** The prior edge convention is kept as the control; no /13 change is attributed to it.
3. **skin70-t10 against skin70-mu at C = 0.1, last frame.**
   - **Light totals.** skinmu moves E/P down 9.2389 points but V/P down only 0.8315 points, and its V/E − 1 is +8.98155%.
   - **Direct image comparisons** (/12 compact RGB16):

     | Comparison | Last frame, over 10 codes | 1.25 r_g, over 10 codes |
     | --- | ---: | ---: |
     | E against E | 1.33406% | 1.69289% |
     | V against V | 0.05837% | 0.03074% |

   - **What follows.** The +8.98% V/E residual is largely a loss of accuracy of E, not a change of V.
4. **Targeted refinement of skinmu-C0.1** (new).
   - **Refinement at the key states.** Changes in V/E − 1 and E/P − 1, in points:

     | Setting | V/E − 1 | E/P − 1 |
     | --- | --- | --- |
     | N = 1536 | +0.007 (last), +0.010 (1.25 r_g) | ≤ 0.004 |
     | Orbit 2,048 per π | 0 | 0 |
     | Transfer step 0.003125 with finer split | +0.015 (last, 1.25 r_g), +0.028 (14 r_g) | 0 |

   - **41 states** agree with the 21-state film estimate within 0.004 points (V/E frame mean), 0.015 (V/E strict interior) and 0.004 (E/P).
   - **Converged values.** The last-frame +8.98% V/E is converged to about 0.02 points. The film +2.17% is converged to about 0.004.
   - **The C = 0.04 fractional-column case.** It reached +10.03% only in the N = 384 screen. It is a screening value, not a converged result. Bounds are limited to the cases tested.
5. **The /12 midplane τ*** was a scaled one-zone diagnostic shared by every support law. /13 recomputes the effective depths from each profile's own density and temperature (SCIENCE-01-13 §1).
   - **T_eff is fixed by radius.** At a given radius the flux, and so T_eff, is the same for every structure. The old E is therefore never intrinsically cooler merely because its height changes.
   - **What differs between E images instead:** the hit radius, angle, coverage and redshift at the hit. These are checked before any cause is assigned.
