# SCIENCE-01/10 · Clarifications from the independent review

Recorded in SCIENCE-01/11 (2026-12-20). The review accepted the /09 corrections and the /10 results **conditional on the grey static model with its prescribed visible source**.

## What the reviewer checked (reviewer checks, not local tests)

- All 193 archive entries by CRC, both copies of the report, the brief and the 23 code hashes.
- The 27,000 playback radii, the survey averages and both compact RGB16 checkpoints.
- A separate collocation solve in log column, started from the supplied samples, recovered all 21 tested depth-one heights within 8e−9 H.

The local /10 test results (342 CPU passed and 84 skipped, 426 GL passed, 11 freezes exact, 11 /10 unit tests) remain in docs/SCIENCE-01-10.md §9. They are separate from these reviewer checks.

## Clarifications

Every value below is recomputed from the archived /10 outputs by `tools/science11_clarifications.py`; nothing is rerun. The output is `renders/refinements/SCIENCE-01/11/clarifications/clarifications10.json`.

1. **Two ways to state the deficit.** Under the baseline assumptions the Gaussian lacks 37.03–37.27% of its support **as a fraction of its weight**. Taking support as the denominator instead, the weight exceeds the available support by 58.8–59.4%. H is the one-zone comparison scale, not a measured height.
2. **V/E without extra support.** With gas and radiation alone, 100(V/E − 1) has a film frame mean of +0.02725%, a strict-interior mean of +0.09252% and a last-frame value of +0.10855%. With relativistic vertical gravity the last-frame value is +0.11293%. The /10 last-frame change from 18.625% to 5.040% is in **E/P − 1**, a different quantity from V/E − 1.
3. **Small does not mean absent.** At the last frame, rays that miss the solved surface supply 0.00973% of V and 8.97% of the net V − E. The sum of absolute per-ray differences |V − E| divided by total E is 0.30159%.
   - By emission radius, the archived bins put 98.09% of that no-hit light at ≥ 100 r_g and 76.71% at ≥ 180 r_g. None of it is emitted in 8–40 r_g.
   - Recheck at N = 1536: 98.29% and 78.46%. Across nine numerical settings the ≥ 100 r_g share stays between 98.08% and 98.57%, and the ≥ 180 r_g share between 76.64% and 78.46%. The two offset settings change the no-hit total by up to 16.5%, because the sampled rays change.
   - The /09 Gaussian instead put 92.39% of its no-hit light in 8–40 r_g, and only 1.96% at ≥ 100 r_g.
   - SCIENCE-01/11 tracks both regions for every case.
4. **Display: small area, local peaks.** Solved V and solved E differ by more than ten codes on 0.00466% of the final sphere, with a maximum of 142.5 codes. The other stills: 0.00115% (max 25.8) at 14 r_g, 0.00603% (max 108.2) at the horizon and 0.00613% (max 103.7) at 1.25 r_g.
   - Small area and local peaks are reported separately. The five stills do not establish perceptual or temporal equivalence.
5. **The skin has a finite tail.** At r = 8 r_g (τ0 = 4436), τ_es at 1.1, 1.2, 1.5 and 2.0 H is 22.6, 4.52e−3, 2.4e−33 and 3.2e−138.
6. **Stability.** The /10 quadratic-heating structure has a static density inversion. That is a warning about stability, not a computed instability growth rate.
7. **Neither height is a proven bound.** Neither the solved 1.1 H nor the Gaussian 3.5 H bounds the photosphere height. SCIENCE-01/11 keeps three things apart:
   - measured inputs (the one-zone column, flux and gravity);
   - illustrative force laws;
   - the actual scenario-B disk.

   No magnetic fraction is assigned from the viscosity parameter α alone.
