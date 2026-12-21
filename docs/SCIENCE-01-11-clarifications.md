# SCIENCE-01/11 · Clarifications from the independent review

Recorded in SCIENCE-01/12 (2026-12-21). The review accepted the /10 clarifications and /11 as a **conditional study**, with the qualifications below.

## What the reviewer checked (reviewer checks, not local tests)

- The 248 archive entries, the report, the clarifications, the brief and the 26 final manifest hashes.
- The 27,000 playback radii, the survey reductions and both compact RGB16 checkpoints.
- A separate higher-order collocation solve in ln μ with ln(p_g/μ) as the variable, top boundary at τ_es = 1e−9 and the exported samples as initial guesses. It recovered 42 depth-one heights, across six laws and seven annuli, within 3e−6 H.

The local /11 results (352 CPU tests passed and 84 skipped, 436 isolated GL tests passed, 11 freezes exact, 10 /11 unit tests) remain in docs/SCIENCE-01-11.md §8, separate from these reviewer checks.

## Clarifications

Recomputed by `tools/science12_clarifications.py`, which writes `renders/refinements/SCIENCE-01/12/clarifications/clarifications11.json`. Items 1–3 come from the /11 outputs; item 4 from two local relaxation solves.

1. **Same E, different V.** The uniform f70 and height-matched Gaussian hg70 have identical E pixels at the last frame and at 1.25 r_g (0 codes). Comparing their V images directly from the /11 compact lossless files, the maximum absolute channel change exceeds:

   | State | 1 code | 3 codes | 10 codes | Peak |
   | --- | ---: | ---: | ---: | ---: |
   | Last frame | 4.433% | 2.404% | 1.51874% | 121.9 codes |
   | 1.25 r_g | 3.466% | 2.068% | 1.01277% | 118.8 codes |

   All figures are fractions of the sphere.
2. **Last-frame 100(V/E − 1).** +0.34327% for f70, +1.00822% for skm70, +5.95240% for hg70.
   - hg70 stays a diagnostic control. Its implied support is of the Gaussian kind, not a forward solution.
   - skm70 targets f70's heights. Its seven innermost rows (6.03–6.12 r_g) remain unmatched.
3. **skm70 density slope.** Near the photosphere, d ln ρ/d(z/H) is positive on 124 of the 156 rows with τ0 > 1 inside 200 r_g, and on all 60 rows in 8–40 r_g.
   - In 8–40 r_g the positive slope spans 0.61–0.65 H in height and τ_es 0.49–3.1, reaching at most 4.03 per H and holding at most 0.11% of the half column.
   - A static inversion alone gives no growth rate; it is reported as a warning only.
4. **Correction to /11.** Exponential amplification in one-way shooting does not establish exponential physical sensitivity of the boundary-value solution. /11's statement that the photosphere height "depends exponentially on the force distribution beneath it" is withdrawn. The amplification is a property of the integration direction.
   - **Local derivatives.** At the row nearest 14.14945 r_g (τ0 = 2397.24, z1 = 3.42359 H at uniform f = 0.70), centred differences with steps 1e−4, 5e−5 and 2.5e−5 give:
     - d(z1/H)/df = 11.1922, for a uniform perturbation;
     - 2.0383 per unit amplitude, for δf [1 − exp(−(τ_es/50)²)] applied at depth.
   - **Precision.** Both are converged to 1e−6 in step size and match the reviewer's 11.19 and 2.04.
   - **What follows.** These are local, finite derivatives. The boundary-value problem is well posed and only moderately sensitive; shooting fails because it integrates along the growing mode, not because the photosphere is ill-determined.
