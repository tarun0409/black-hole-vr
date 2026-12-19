# SCIENCE-01/08 — Does the upper atmosphere require a separate interior reference?

Improvement SCIENCE-01, iteration 08. Branch `science-01-iteration-08`, from the completed /07 tip `0b6dade`.
- **Brief:** `SCIENCE-01-08-Codex.md`, logged verbatim in [requirements.md](../requirements.md).
- **Production:** the thin C200 plane and working combination `65a8995d90f64873`, unchanged.
- **Candidate science reference:** the depth-one surface.
- **Scope kept:** no default, preset, production shader, master, Phase 6, publishing or push. I8 closed, I9 open.

Notation:
- **Models:** P is the thin plane, E the vertical electron-depth-one surface, V the distributed emission, Hy the diagnostic hybrid
  (E on rays that hit E, V on the rays that miss it).
- **Slope:** the limb slope is b = 2.06 throughout; no slope sweep in this iteration.
- **Units:** all differences are signed percentage points ("points"), with the estimator named. V/E − 1 is V's excess over E. 1 − E/V
  is E's shortfall relative to V (5.87% at the last frame on the main grid); the two denominators are kept apart.

## Summary

- **Where the interior excess comes from.** It is genuine grazing emission from the upper atmosphere, and it enters through the edges
  of the support.
  - **The no-hit rays.** At the last frame, rays with no E hit carry 66.6% of the net V − E and 3.91% of V; at N = 3072 it is 3.90% of V.
    None are missed roots, deep columns or rows without a depth-one solution:
    - a refined search between nodes finds no dip below the face;
    - the independent reference agrees on every hit or miss (580 rays × 6 variants);
    - every no-hit ray stays at least 3.5 H high, with vertical depth below 1.
  - **Optically thick along the line of sight.** 89% of their light comes on rays whose line-of-sight depth exceeds 1, and 45% beyond 22.
  - **Where they cross the plane.** All the no-hit light except 0.3% (rows with τ_es0 < 1) is on rays that cross the support's edge
    cylinder inside the atmosphere's angular window:
    the inner ISCO edge (54% of the last-frame net excess) or the outer rim (12%). Their plane crossing then falls outside the annulus,
    where E has no surface.
  - **The rest.** On rays that do hit E, 90% of V is emitted above E and balances E's light to within the remaining third of the net.
- **The effect survives every tested alternative, but its size depends on the tail of the vertical profile.** V/E − 1 at b = 2.06,
  main 21-state grid (frame means of direct ratios over the 27,000 frames):

  | Variant | Film | Interior frames (R < 2) | Last frame |
  | --- | ---: | ---: | ---: |
  | Gaussian (/07 baseline) | +1.005% | +4.25% | +6.24% |
  | Lighter tail, p = 3, same column and RMS height | +0.557% | +2.26% | +3.12% |
  | Heavier tail, p = 1.5 | +1.592% | +7.01% | +9.96% |
  | p = 3, depth one held at the Gaussian height | +0.705% | +2.90% | +4.28% |
  | p = 1.5, depth one held at the Gaussian height | +1.303% | +5.61% | +8.22% |
  | Proper instead of coordinate height | +1.007% | +4.25% | +6.24% |
  | Rotation Ω = r^(−3/2) / constant ℓ on vertical lines | +1.006% / +1.005% | +4.25% | +6.24% |
  | Bounded shear ±5% of Ω at the depth-one height | +0.892% / +1.099% | +3.90 / +4.54% | +5.86 / +6.56% |
  | Combined heavy (p = 1.5, proper height, shear −5%) | +1.767% | +7.56% | +10.55% |
  | Combined light (p = 3, proper height, shear +5%) | +0.510% | +2.11% | +2.97% |

  - **Proper vs coordinate height** changes nothing material (≤ 0.003 points), because z/ρ ≤ 0.05 in the emitting layers.
  - **Physically motivated rotation aloft** moves the light-weighted Ω by 7e-4 or less, which is also immaterial.
  - **The tail shape is the dominant factor.** Holding depth one fixed (matched controls), it still moves the last frame by about ±2 points.
- **Film average: keep the single surface.** The film gain over E is +0.56% to +1.77% across the tested alternatives. The interior frames
  (7.5% of the film) supply 14–16% of the film's integrated excess light; 30–33% if the frame means of direct ratios are summed instead.
  The no-hit rays supply 6–16% of the film's net excess.
- **Final interior: the excess is consequential and model-dependent.** 1 − E/V is 2.9–9.6% at the last frame across the alternatives.
  - **On the RTX 3050 display** (sphere over 10 codes): 0.8–2.7% at the last frame, depending on the variant (Gaussian 1.66%). The
    change of the signed V − E residual between profiles reaches 2.6% of the sphere over 10 codes at the last frame, and 2.0% at 1.25 r_g.
  - **Where on screen:** down 46%, left 31% and right 21% at the last frame, and 0.0036% in the forward 100° window. At the horizon the
    forward window holds 6.7%, and at 5 r_g 8.9%.
- **The hybrid is a useful diagnostic, not a reference.** Hy keeps E's light on hit rays and adds V on the edge-grazing rays.
  - **What it recovers in linear light:** 66% of the V − E gap at the last frame, 42% at 1.25 r_g, 26% at the horizon, 2% at 5 r_g, and
    21% over the film.
  - **On screen,** Hy vs V over 10 codes falls to 0.25% at the last frame, against 1.66% for E vs V.
  - **Seams:** at the hit boundary the hybrid's jump exceeds both models' by more than 10 codes on 0.9% of boundary pixel pairs at the
    last frame (0.02% at 5 r_g).
  - **What it misses:** the above-surface emission on hit rays, −1.96% against V at the last frame.
- **Recommendation.**
  - **Film:** keep the depth-one surface as the reference.
  - **Final interior (R ≲ 2):** use full distributed transfer as a selective reference, not the hybrid, and report it as a bracket over the
    vertical-profile tail, not a single number.
  - **Stronger physics** is justified only where interior brightness is claimed.
  - **The next consequential I9 issue** (not started) is the inner-edge convention: the atmosphere is truncated at ρ = 6, with no gas in
    the plunging region. The vertical tail comes second.

## 1. Starting point and the /07 review

- **Checkout.** `science-01-iteration-07` at `0b6dade`, clean apart from the owner's untracked archives. The /08 branch was cut there.
- **Reviews recorded** in snapshots.md and requirements.md: /06 as reviewed with the corrections made in /07, and /07 as reviewed.
- **The /07 review's interpretation corrections** are applied here:
  - V/E − 1 and 1 − E/V are kept separate.
  - The no-hit shares are reproduced: 61.27% of |V − E|, 66.61% of the net and 3.91% of V at the last frame; 3.90% of V at N = 3072.
  - "Never forward" is replaced by measured forward-window shares.
- **/07 limit recovered before any new physics.** The /08 tracer at its defaults reproduces the /07 tracer:
  - 23 shared probe columns on 800 rays, to ≤ 1e-13 relative (rounding from the reordered accumulation);
  - the stored sample rays, to 1e-12 (test);
  - the 21-state survey: film +1.00468% V/E, last frame +6.2398%.
  - The baseline maps equal the /07 slope-2.06 maps to within 1 binary16 ulp, with no coverage changes.
  - The baseline display frames equal /07's to 0.125 code.

## 2. Method

- **The tracer.** `tools/science08/atmosphere08.cpp` is the /07 tracer with additions marked "08:". Common rays, the C200 support,
  local Page–Thorne flux, spectral response, orbit, orientation and the /05 calibration and exposure are kept. The additions:
  - **Profile family.** Density ∝ exp(−(h/a)^p) per unit height h, normalised to the same one-sided column τ_es0 and the same RMS height
    H at each cylindrical radius: a = H √(Γ(1/p)/Γ(3/p)). The vertical depth is τ_v = τ_es0 Q(1/p, (h/a)^p), with Q the regularised upper
    incomplete gamma function. p = 2 runs the /06 closed forms.
    - **Depth one:** the locus solves Q(1/p, (h1/a)^p) = 1/τ_es0 per table row. The face slope, and hence the normal, follow from the same
      table as before.
    - **Cutoff:** the height cutoff for p ≠ 2 is set by the omitted vertical depth (ε = 1e-12 at the deepest column), not the Gaussian
      9 H. The angular search window is widened to match: s ≤ 12.8 (p = 1.5), 6.8 (p = 3); window 0.138 and 0.074 rad.
    - **The chord correction** of the log-linear depth step uses each profile's own curvature, p(p − 1)s^(p−2)/(a/H)^p. It is exactly 1,
      the /06 factor, for the Gaussian. A first pass used the Gaussian factor for every profile. The independent reference exposed a
      5e-4 bias at the map step for p = 3; every non-Gaussian survey, map and display was then rerun. The superseded outputs are kept,
      labelled.
  - **Matched-height control.** a is chosen per radius so that τ_v = 1 at the Gaussian depth-one height, at fixed column. This changes the
    RMS height: for p = 1.5 to 0.83 H (0.82–0.85 over 6.5–30 r_g), for p = 3 to 1.24 H (1.22–1.26). Matching is undefined in the two
    innermost rows (τ_es0 < 1), which keep the RMS-normalised a and are flagged. Unmatched, the depth-one height moves by a median
    factor of 1.21 (p = 1.5) and 0.80 (p = 3).
  - **Proper height.** On the Schwarzschild time slice at fixed cylindrical ρ, with r² = ρ² + z², the vertical proper length is
    dl/dz = √(ρ²/r² + (z/r)²/(1 − 2/r)), integrated by 4-point Gauss–Legendre.
    - The profile is normalised in l. The faces are converted to coordinate height by Newton iteration.
    - The photon path ds′ = r² dφ/(gL) is invariant and unchanged, so the Jacobian is not counted twice.
    - The equatorial limit dl/dz → 1 is tested.
  - **Rotation aloft,** about the disk normal:
    - Ω = ρ^(−3/2), the /07 cylindrical law;
    - Ω = r^(−3/2), Keplerian at the spherical radius;
    - constant specific angular momentum on vertical lines, Ω = ρ^(−3/2)(1 − 2/r)/(1 − 2/ρ);
    - a bounded shear sensitivity, Ω = ρ^(−3/2)(1 + η min(h/h1, 3)²) with η = ±0.05. This is ±5% at the depth-one height, light-weighted
      |ΔΩ/Ω| = 6.5% in V. It is labelled as a sensitivity, not a model.

    All four recover ρ^(−3/2) at z = 0. The frequency shift is g = √(1 − 2/r − Ω²ρ²)/(E − ΩL_z); a spacelike flow aborts, and none
    occurred. The comoving path and the emission cosine use the same g. The face normal has no φ component, so it stays orthogonal to the
    flow. The source law is unchanged.
  - **Diagnostics per ray** (`rays` mode, 44 float64 fields):
    - V emitted before the E hit, with the hit segment split linearly at the root;
    - the minimum h/H, the greatest τ_v, and the minimum (|z| − face)/H, with a 16-point search between nodes for a missed dip below the face;
    - the line-of-sight depth;
    - the light-weighted emission radius and height, and V by crossing window;
    - entry and exit through the inner and outer cylinders;
    - thin-row, termination and depth-cap flags.
  - **The hybrid** is written in every mode. Its coverage is E's on hit rays and V's elsewhere.
- **Accounting** (`tools/science08_survey.py`). The ray classes are mutually exclusive:

  | Class | Rays |
  | --- | --- |
  | Hit | lit E hit |
  | Dark | E stopped on an unlit cylinder wall |
  | Missed | dip below the face between nodes |
  | Thin | crossed rows with τ_es0 < 1 |
  | Inner | entered or left through ρ = 6 inside the window |
  | Outer | likewise through ρ = 200 |
  | Shallow | otherwise, no hit, τ_v < 1 throughout |
  | Deep | no hit although τ_v ≥ 1 at a node |

  Their V, E, signed V − E and |V − E| add up to the state totals to ≤ 2.2e-16 at every state and variant.
- **Film estimators** (`tools/science08_film.py`): the 27,000 B-7.5min frames, ratios interpolated linearly in ln R.
  - frame means of direct ratios, and ratios of integrated light, kept separate;
  - a separate interior summary over frames with R < 2 (24,976–26,999, 2,024 frames);
  - the share of the film's excess that originates inside the horizon;
  - no-hit shares.
- **Independent reference** (`tools/science08_reference.py`), built on the /06 NumPy reference with methods distinct from the tracer:
  - τ_v from a cumulatively integrated density table rather than the incomplete gamma;
  - proper height by a 64-point trapezoid;
  - its own bisection for the faces;
  - 3-D vector kinematics for every rotation law;
  - uniform midpoint transfer at 65,536 samples per window.

## 3. Locating the contribution (Gaussian, b = 2.06, main grid)

**By state:**

| State | V/E − 1 | 1 − E/V | No-hit share of V | of net V − E | of \|V − E\| | Hit share of net | V above E on hit rays, share of V |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 14 r_g (exterior check) | +0.447% | 0.445% | 0.00% | 0.6% | 0.6% | 99.4% | 62% |
| 5 r_g | +1.508% | 1.485% | 0.02% | 1.6% | 1.6% | 98.4% | 84% |
| 3 r_g | +2.568% | 2.503% | 0.28% | 11.4% | 11.1% | 88.6% | 92% |
| Horizon | +3.235% | 3.133% | 0.84% | 26.8% | 25.5% | 73.2% | 92% |
| 1.6 r_g | +3.577% | 3.453% | 1.19% | 34.6% | 32.7% | 65.4% | 92% |
| 1.25 r_g | +3.946% | 3.796% | 1.60% | 42.0% | 39.5% | 58.0% | 92% |
| 1 r_g | +4.756% | 4.540% | 2.39% | 52.7% | 49.6% | 47.3% | 91% |
| Last (0.75036 r_g) | +6.240% | 5.873% | 3.91% | 66.6% | 61.3% | 33.4% | 90% |

- **Where the excess begins.** It begins at 3 r_g, where no-hit rays first matter, and grows to two-thirds of the net at the last frame.
- **Hit rays.** V is mostly emitted above E: the hit-ray net is a small difference of large terms (above-E light 15× the net at the last
  frame).
- **Class shares** (share of the net V − E / of V):

  | Class | 14 r_g | 5 r_g | Horizon | 1.25 r_g | 1 r_g | Last |
  | --- | --- | --- | --- | --- | --- | --- |
  | Inner (ρ = 6 edge) | 0 / 0 | 0 / 0 | 0 / 0 | 10.5% / 0.40% | 33.5% / 1.52% | 53.9% / 3.16% |
  | Outer (ρ = 200 rim) | 0.6% / 0.00% | 1.6% / 0.02% | 26.8% / 0.84% | 31.5% / 1.20% | 18.8% / 0.85% | 12.4% / 0.73% |
  | Thin (τ_es0 < 1 rows) | 0 | 0 | 0 | 0.01% | 0.4% | 0.3% |
  | Missed, deep, dark | 0 | 0 | 0 | 0 | 0 | 0 |
  | Shallow | 0 | 0 | 0 | 0 | 0 | 0 (64% of the sphere, no light) |

  - **Outer-class rays** pass along the disk out to its rim.
  - **Inner-class rays** pass over the ISCO edge of the support into the plunging region, where the model has no gas.
  - **Emission radii at the last frame** (light-weighted): inner-class light comes from 6.5–8 r_g (41%) and 8–12 r_g (44%);
    outer-class light from 20–50 r_g (71%) and 50–200 r_g (19%). Outer-class rays skim the outer disk over a long path.
  - **Shallow-class rays carry no light.** A ray that crosses the plane inside the annulus without touching an edge always meets E.
- **No-hit ray properties at the last frame** (light-weighted):

  | Property | Distribution |
  | --- | --- |
  | Minimum height (h/H) | 3.5–4: 26%; 4–4.5: 39%; 4.5–5: 29%; 5–6: 6% |
  | Greatest vertical depth τ_v | < 0.1: 60%; 0.1–0.5: 40%; none reaches 0.5 |
  | Line-of-sight depth | > 1: 89%; > 22: 45% |
  | Emission height | 4–4.5 H: 75% |
  | Crossing window | all in the first |
  | Termination | all escape outward |
  | Missed roots | none: the minimum distance above the face found by the refined search is +0.001 H |

  A small vertical depth does not mean a small line-of-sight depth here.
- **On the sphere.** By the grid's angle at the last frame, the no-hit net lies mid-cone: 84% between t = 0.5 and 0.875, that is
  α ≈ 0.33–0.88 α_c. Only 1.3% is in the quarter nearest the escape-cone edge (survey `where` fields). On screen the volume-vs-surface change
  lies down, left and right at the last frame (§7).

## 4. Controlled variations (one factor at a time, then combined)

- **Per-state V/E − 1** at 14 r_g, 5 r_g, horizon, 1.25 r_g and last; [E/P − 1 at the last frame]; no-hit share of the net at the last frame:

  | Variant | 14 r_g | 5 r_g | Horizon | 1.25 r_g | Last | E/P − 1, last | No-hit net |
  | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
  | Gaussian | +0.45% | +1.51% | +3.23% | +3.95% | +6.24% | +18.62% | 0.67 |
  | p = 3 | +0.26% | +0.86% | +1.79% | +2.20% | +3.12% | +14.66% | 0.55 |
  | p = 1.5 | +0.69% | +2.34% | +5.05% | +6.64% | +9.96% | +23.20% | 0.72 |
  | p = 3 matched | +0.33% | +1.07% | +2.24% | +2.74% | +4.28% | +18.62% | 0.64 |
  | p = 1.5 matched | +0.56% | +1.94% | +4.22% | +5.18% | +8.22% | +18.62% | 0.69 |
  | Proper height | +0.45% | +1.51% | +3.24% | +3.95% | +6.24% | +18.62% | 0.67 |
  | Ω = r^(−3/2) | +0.45% | +1.51% | +3.24% | +3.95% | +6.24% | +18.63% | 0.67 |
  | Constant ℓ | +0.45% | +1.51% | +3.23% | +3.95% | +6.24% | +18.62% | 0.67 |
  | Shear +5% | +0.39% | +1.28% | +2.90% | +3.60% | +5.86% | +17.32% | 0.71 |
  | Shear −5% | +0.49% | +1.70% | +3.52% | +4.24% | +6.56% | +19.86% | 0.64 |
  | Heavy combination | +0.78% | +2.68% | +5.57% | +7.18% | +10.55% | +25.05% | 0.69 |
  | Light combination | +0.24% | +0.76% | +1.65% | +2.06% | +2.97% | +13.85% | 0.58 |

- **Separating movement of E from changes in the diffuse emission above it** (V/E − 1, last frame; film in brackets):
  - **Heavier tail.** +3.72 points (+0.587) in all:
    - +1.98 (+0.298) at fixed depth-one height: a change of the diffuse emission above E;
    - +1.74 (+0.289) from moving the depth-one locus up by 21%. E itself brightens: E/P +4.58 points at the last frame.
  - **Lighter tail.** −3.12 points (−0.447) in all: −1.96 (−0.300) from the diffuse emission and −1.16 (−0.147) from E moving down by 20%.
  - **The matched controls leave E unchanged** (survey E bit-identical; display E identical to the code). The whole matched change is
    therefore in V.
- **Velocity in the emitting layers.** Light-weighted |Ω/Ω_cyl − 1| in V is 5.7e-4 to 7.2e-4 for r^(−3/2) and 7e-5 to 9e-5 for constant
  ℓ. The shear sensitivity is 6.5% by construction.
- **Interaction.** The combinations depart from the sum of their single-factor changes by small amounts: heavy +0.27 points at the last
  frame (+0.08 film), light +0.23 (+0.06).
- **No tested range is a physical bound.** The profiles are diagnostic families, not measured atmospheres.

## 5. Convergence and controls

- **Grid convergence,** per-state V/E − 1, largest change from the main grid over each set of checks (points):

  | Check | 14 r_g | 5 r_g | Horizon | 1.25 r_g | Last |
  | --- | ---: | ---: | ---: | ---: | ---: |
  | Gaussian: N 1536, N 3072, ds/2, orbit step/2, node offset 0.25, two jitter seeds | 0.0005 | 0.0055 | 0.0065 | 0.041 (one jitter seed; others ≤ 0.011) | 0.014 |
  | p = 1.5: N 1536, N 3072, ds/2, offset, jitter | 0.0006 | 0.0070 | 0.0034 | 0.013 | 0.024 |
  | Height cutoff, ε 1e-12 → 1e-15 (p = 1.5, matched p = 2) | 0 | 0 | 0 | 0 | 0 |

  - **Last frame:** N 3072 gives +6.2321% (Gaussian) and +9.9577% (p = 1.5).
  - **Spread against effect:** the numerical spread (≤ 0.04 points) is 50–100× below the profile effects (2–4 points) and 10× below the
    shear sensitivity.
- **Film, 21 vs 41 states** at matched settings:

  | Variant | 21 states | 41 states |
  | --- | ---: | ---: |
  | Gaussian | +1.0047% | +1.0031% |
  | p = 1.5 | +1.5919% | +1.5890% |
  | p = 3 | +0.5574% | +0.5552% |
  | Heavy combination | +1.7669% | +1.7639% |

  - **The p = 2 matched control** (the incomplete-gamma path with the Gaussian) reproduces the baseline bit-for-bit in film and state values.
  - **The Gaussian baseline** is bit-identical before and after the curvature fix.
- **Against the independent reference.** The sample is 580 rays: 120 uniform per state at 5 r_g, the horizon, 1.25 r_g and the last
  frame (seed 808), plus targeted rays at 1.25 r_g and the last frame: the 15 brightest no-hit, the 15 largest |V − E| hit, 10 inner-edge
  and 10 within 0.3% of the critical angle. Six variants. Step 0.005:

  | Set | Plane | Surface | Volume sums |
  | --- | ---: | ---: | ---: |
  | Uniform | ≤ 7.2e-7 | ≤ 7.2e-7 | ≤ 7.5e-5 |
  | Targeted | — | — | ≤ 5.8e-5 |

  - **Exception:** p = 3 inner-edge rays at the last frame differ by 8.1e-4. That comes from one ray of 2.4e-4 vs 5.6e-4 absolute units
    (the brightest rays carry ~1e7), in the far tail at the cutoff. Both codes converge on the other rays.
  - **Hit or miss:** 0 mismatches.
  - **V above E on hit rays:** within 5% of V (segment-level split in the tracer, sample-level in the reference).
  - **At the map step (0.02):** uniform volume sums ≤ 1.1e-4.
- **Near-critical and annulus-boundary cases,** where a class can flip, are in the targeted sets. They agree, with no hit mismatches.
- **Automated tests** (`tests/test_science08.py`, 11):
  - normalisation of the profile family and its RMS height;
  - Gaussian recovery;
  - the deep-column limb law and the thin-column limit for p = 1.5 and 3;
  - the proper-height and rotation limits;
  - exact /07 recovery and matched-Gaussian recovery by the tracer;
  - the hybrid definition;
  - weight conservation and accounting closure;
  - the compact RGB16 round trip.

## 6. Film and interior estimates

| Variant | V/P − 1 | E/P − 1 | V/E − 1 | V/E − 1, integral | Interior V/E − 1, frame mean / integral | Inside-horizon share of film excess, light / direct | No-hit share of film net | Σ\|V − E\|/P | Redistributed /P | Hy/V − 1 |
| --- | ---: | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |
| Gaussian | +6.305% | +5.179% | +1.0047% | +0.884% | +4.25 / +4.16% | 15.3 / 31.7% | 11.0% | 1.24% | 0.06% | −0.78% |
| Gaussian, 41 states | +6.289% | +5.166% | +1.0031% | +0.883% | +4.25 / +4.16% | 15.4 / 31.8% | 10.9% | 1.24% | 0.06% | −0.78% |
| p = 3 | +4.799% | +4.188% | +0.5574% | +0.496% | +2.26 / +2.22% | 14.3 / 30.3% | 6.5% | 0.68% | 0.03% | −0.48% |
| p = 1.5 | +8.049% | +6.224% | +1.5919% | +1.392% | +7.01 / +6.84% | 16.3 / 33.0% | 15.9% | 2.01% | 0.09% | −1.11% |
| p = 3 matched | +5.968% | +5.179% | +0.7051% | +0.632% | +2.90 / +2.84% | 14.7 / 30.9% | 9.1% | 0.87% | 0.04% | −0.57% |
| p = 1.5 matched | +6.640% | +5.179% | +1.3028% | +1.133% | +5.61 / +5.49% | 15.8 / 32.3% | 12.7% | 1.61% | 0.08% | −0.97% |
| Proper height | +6.307% | +5.179% | +1.0074% | +0.888% | +4.25 / +4.16% | 15.3 / 31.7% | 10.9% | 1.24% | 0.06% | −0.78% |
| Shear +5% / −5% | +5.68 / +6.88% | +4.69 / +5.64% | +0.892 / +1.099% | +0.774 / +0.978% | +3.90 / +4.54% | 16.0 / 14.9% | 12.5 / 10.0% | 1.24 / 1.36% | 0.12 / 0.06% | −0.67 / −0.87% |
| Heavy combination | +8.936% | +6.885% | +1.7669% | +1.569% | +7.56 / +7.39% | 15.8 / 32.1% | 14.2% | 2.24% | 0.10% | −1.27% |
| Light combination | +4.433% | +3.878% | +0.5103% | +0.451% | +2.11% | 14.6% | — | — | — | — |

- **Common to both models.** The changes in absolute brightness are shared: across the profiles E/P − 1 moves by 2.0 points over the
  film and V/P − 1 by 3.2. Their ratio moves by about 1.
- **Mostly added light.** The redistributed fraction, (Σ|V − E| − |Σ(V − E)|)/2, is ≤ 0.13% of P over the film. V − E is mostly added
  light, not light moved between directions.

## 7. Display (RTX 3050)

- **Device and driver:** `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, `3.3.0 NVIDIA 576.28`, from GL_RENDERER. Nothing else was on
  the GPU; temperature 59–61 °C.
- **Runner.** `tools/science08/replay08.py` is replay06.py with the kinds, pairs, states and layers taken from the manifest; the
  presentation is unchanged:
  - the stored /05 STEADY frames and K;
  - look I6, srgb-bt709, exposure_path(R), 10-bit;
  - 2 × 2 matched sub-pixel sampling, with every model from one trace per variant;
  - sky by t1/t0 relative to the plane.
- **States:** 5 r_g, the horizon, 1.25 r_g (frame 26,041, the stored intermediate interior layer) and the last frame.
- **Kinds:** P, E, V, Hy (Gaussian); E, V, Hy (p = 1.5); E, V (p = 3); E, V (p = 1.5 matched).
- **Controls.**
  - **Stored frames:** replayed to ≤ 0.125 code.
  - **Baseline vs /07** at 5 r_g, the horizon and the last frame: ≤ 0.125 code.
  - **CPU vs GPU plane floor** over 10 codes: 1.00 / 0.19 / 0.13 / 0.06%.
  - **Sky:** unrecoverable newly exposed sky is ≤ 3e-6 of the sphere. The sky-free and additive variants move V vs E over 10 codes by
    ≤ 0.08 points.
  - **Negative luminance:** nonpositive luminance is 3 / 36 / 51 / 2 pixels in every kind (from the base scene). Positive-luminance
    pixels with a negative channel: 197–1,418, fewer for the raised models.

**Matched comparisons**, share of the sphere over 1 / 3 / 10 codes (mean, max codes):

| Pair | 5 r_g | Horizon | 1.25 r_g | Last |
| --- | --- | --- | --- | --- |
| V vs E, Gaussian | 9.29 / 4.57 / 1.151% (0.52, 151) | 4.71 / 2.87 / 1.238% (0.53, 121) | 4.23 / 2.24 / 1.112% (0.52, 121) | 4.77 / 2.58 / 1.663% (0.84, 125) |
| V vs E, p = 1.5 | 11.73 / 6.22 / 2.209% | 6.27 / 3.88 / 1.970% | 6.88 / 3.69 / 2.201% | 6.67 / 3.94 / 2.664% |
| V vs E, p = 3 | 6.78 / 2.73 / 0.107% | 3.51 / 1.91 / 0.650% | 2.51 / 1.45 / 0.613% | 2.46 / 1.41 / 0.822% |
| V vs E, p = 1.5 matched | 10.69 / 5.60 / 1.729% | 5.50 / 3.46 / 1.667% | 5.81 / 2.95 / 1.596% | 5.70 / 3.22 / 2.208% |
| Hy vs V | 9.08 / 4.40 / 1.024% (max 28) | 3.91 / 2.18 / 0.630% (51) | 3.20 / 1.39 / 0.364% (44) | 3.00 / 1.00 / 0.246% (44) |
| Hy vs E | 0.33 / 0.27 / 0.118% | 0.91 / 0.79 / 0.671% | 1.14 / 0.94 / 0.794% | 1.97 / 1.71 / 1.457% |
| E: p = 1.5 vs Gaussian | 10.65 / 5.07 / 0.854% | 6.01 / 2.44 / 0.788% | 4.73 / 1.67 / 0.634% | 3.91 / 1.53 / 0.768% |
| V: p = 1.5 vs Gaussian | 12.76 / 6.89 / 2.079% | 8.21 / 3.89 / 1.743% | 7.29 / 3.62 / 1.971% | 6.73 / 3.94 / 2.215% |
| E: p = 3 vs Gaussian | 10.71 / 5.08 / 0.626% | 5.87 / 2.47 / 0.797% | 4.60 / 1.67 / 0.636% | 3.50 / 1.29 / 0.661% |
| V: p = 3 vs Gaussian | 12.28 / 6.54 / 1.727% | 7.53 / 3.45 / 1.483% | 5.89 / 2.59 / 1.250% | 5.32 / 2.90 / 1.702% |
| V: p = 1.5 matched vs Gaussian (E identical) | 3.96 / 1.21 / 0.055% | 2.70 / 1.23 / 0.448% | 2.47 / 1.33 / 0.603% | 2.81 / 1.62 / 0.911% |

**Change of the signed V − E residual** against the Gaussian's, dD per channel:

| Variant | 5 r_g | Horizon | 1.25 r_g | Last | Max | Mean signed luma (codes) |
| --- | --- | --- | --- | --- | ---: | --- |
| p = 1.5 | 5.30 / 1.97 / 0.657% | 2.84 / 1.96 / 1.391% | 3.70 / 2.71 / 2.031% | 4.49 / 3.49 / 2.634% | 134–222 | +0.25 to +0.37 |
| p = 3 | 4.85 / 1.74 / 0.421% | 2.00 / 1.26 / 0.863% | 2.12 / 1.44 / 1.049% | 2.98 / 2.30 / 1.845% | — | −0.17 to −0.32 |
| p = 1.5 matched | 3.96 / 1.21 / 0.055% | 2.70 / 1.23 / 0.448% | 2.47 / 1.33 / 0.603% | 2.81 / 1.62 / 0.911% | — | +0.12 to +0.19 |

The residual change exceeds the CPU-vs-GPU floor in every state, and at the last frame it is larger than V vs E itself.

**Where the effect lies.** Over-10 shares of V vs E (Gaussian) in the six disjoint faces. The overlapping forward 100° window is a
separate measure.

| State | Down | Left | Right | Front | Back | Up | Forward 100° |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 r_g | 0 | 36.9% | 30.2% | 6.4% | 26.5% | 0 | 8.90% |
| Horizon | 5.8% | 34.8% | 28.6% | 3.4% | 25.5% | 1.9% | 6.69% |
| 1.25 r_g | 14.6% | 35.4% | 27.9% | 0.2% | 19.1% | 2.8% | 1.98% |
| Last | 46.1% | 31.3% | 21.3% | 0.0% | 0.0% | 1.4% | 0.0036% |

The faces reconstruct every sphere fraction to ≤ 3e-17. Views: `analysis/views-{5rg,horizon,1.25rg,last}.png`.

- **Linear light,** calibrated maps before sky, glare and display, signed / absolute as a share of P:

  | Quantity | 5 r_g | Horizon | 1.25 r_g | Last |
  | --- | --- | --- | --- | --- |
  | V − E | +1.65 / 1.65% | +3.71 / 3.89% | +4.59 / 4.89% | +7.41 / 8.01% |
  | Hy − V | −1.62% | −2.73% | −2.67% | −2.49% |
  | V − E, p = 1.5 | +2.59% | +5.95% | +7.96% | +12.27% |
  | V − E, p = 3 | +0.93% | +2.01% | +2.49% | +3.58% |

- **The hybrid's seams.** On pixel pairs straddling a change of E's sub-pixel coverage (17,816–24,915 pairs per state), the hybrid's
  jump exceeds both V's and E's by more than 10 codes on 0.02 / 0.39 / 0.61 / 0.94% of the pairs, and by more than 3 codes on 3–5%. The
  hybrid's mean jump, 38 codes, is between V's and E's.
- **Temporal check.** Linear light, CPU maps of the neighbouring playback frames 26,995–26,999 and 26,039–26,043:
  - frame-to-frame totals move alike for V, Hy and E (≤ 0.15%);
  - the area whose luminance changes by more than 1% of the mean is 1.88% for V, 1.91% for Hy and 1.57% for E per step at the end, and
    2.33 / 2.38 / 2.26% around 1.25 r_g.
  - The hybrid adds no flicker beyond V's in linear light. No displayed sequence was rendered.
- **Five checkpoints, no film-wide percentage.** Four display checkpoints do not give a film-wide display percentage, and none is claimed.

## 8. Timing and memory

- **CPU tracer**, MSVC 19.44 `/O2 /openmp /fp:precise`, 14 threads on 16 logical cores:

  | Work | Time |
  | --- | ---: |
  | `rays` survey with diagnostics, N 768 | 3.2–8 s per state; 116 s for 21 states including the reduction |
  | N 3072 | 60–100 s per key state |
  | Map trace, 4096 × 2048 rays, all four models | 7.9–16.2 s per state and variant (p = 1.5 matched slowest, from its wider window) |

  The reference probes ran during part of the grid, so the timings are indicative.
- **RTX display.** The timed presentation covers upload, the I6 glare and present pass, and the float readback, between `ctx.finish()`
  calls.
  - Median repeat 154–175 ms; first call 154–460 ms.
  - The process peaked at 1.2 GiB working set and 1.7 GiB commit; it holds 11 kinds per state.
  - GL_NVX reported 3.93 of 4.00 GiB available throughout. The eviction counter stayed at 15,171, a system total.
  - GPU execution time alone is not measured.

## 9. Recommendation and the next issue

- **Which contribution dominates.** Grazing emission from the atmosphere's upper layers, which a vertical-depth-one surface cannot
  represent. Most of it, at the last frame, is on rays that cross the support's edge cylinders inside the angular window: the inner ISCO
  edge, then the outer rim. On the remaining rays, the hit rays, V's above-surface light and E differ by a third of the net.
- **Whether it survives plausible alternatives.** Yes, everywhere tested: +3.0% to +10.6% V/E at the last frame.
  - Its size is set mainly by the vertical tail: a factor of 3 between p = 3 and p = 1.5, and about a factor of 2 at fixed depth-one
    height.
  - Proper height and the physically motivated rotation laws do not matter. A ±5% shear aloft moves it by about 0.35 points.
- **Film average: one surface stays justified.** E differs from V by +0.5% to +1.8% over the film across the tested profiles. The
  interior frames hold 14–16% of the film's integrated excess light.
- **Final interior: a selective reference is justified.** Use full V from about the horizon in where the interior is used for science,
  bracketed over the tail family, or disclose 1 − E/V = 2.9–9.6%.
  - The hybrid is not recommended as that reference. It recovers two-thirds of the gap at the last frame but almost none at 5 r_g; it
    drops the above-surface light of hit rays; and it seams at the hit boundary on up to 0.9% of boundary pixel pairs at more than 10
    codes.
- **Whether stronger physics is justified.** Not for the film or production. For interior claims, yes, in this order:
  - **The inner-edge convention.** The atmosphere is truncated at ρ = 6, with no gas in the plunging region. This decides 54% of the
    last-frame excess. It is the next consequential I9 issue; not started.
  - **The upper atmosphere's vertical tail.** A self-consistent vertical structure would replace the diagnostic family.
- **The other open questions are unchanged:** the prescribed source, first-image age, thermal and spectral assumptions, morphology,
  absolute brightness, sky gain and interior interpretation.

## 10. Regression

Regression ran on the final sources, `renders/refinements/SCIENCE-01/08/regression/run.log`. It started at `3b4b6d5`, with nothing
uncommitted in `cosmic_engine`, `tools` or `tests`.

| Check | Result |
| --- | --- |
| CPU suite | 314 passed, 84 skipped, exit 0 (104 s). Includes `tests/test_science08.py` (11), and `tests/test_science07.py` and `tests/test_science06.py` unchanged. |
| Process-isolated GL | 398 passed in 48 files, every file exit 0, no native crashes. Counted from the progress lines (`regression/isolated-counts.txt`); the same count gives /07's 387. |
| Conventional one-process GL | Not run: 14.18 GiB of commit headroom, and the suite added 16.7 GiB in SCIENCE-01/02. Every one of its tests ran in the isolated suite. |
| Freezes | All eleven exact: science04, science03, science02, science01, journey04, journey03, journey02, journey01, temporal03, temporal02, temporal01 |
| Sources | Unchanged during the run (HEAD `3b4b6d5` before and after) |
| GPU device | RTX 3050 confirmed from GL_RENDERER for the display run; no other GPU job ran alongside it or the GL suite |

Added after the regression began: `tools/science08_bundle.py` and `tools/data/science08/BUNDLE-README.txt` (packaging only, CPU), the
report and the records.

## 11. Files and artifacts

- **Code (tracked):**
  - `tools/science08/`: tracer, Windows wrapper, build, `grid.sh`, `grid-fix.sh`, `replay08.py`, README with commands.
  - `tools/science08_{survey,film,summary,reference,probes,maps,display,bundle}.py`.
  - `tests/test_science08.py`: 11 cases.
- **Data (tracked):** `tools/data/science08/`: key radii, the 580-ray probe list with its tags, and the survey summaries.
  - The summaries are base, dense, p15, p3, p15m, p3m, proper, rot1, rot2, shp, shm, combo, dense-p15, dense-p3 and dense-combo.
  - The first-pass non-Gaussian summaries are superseded and kept locally only.
- **Local, under `renders/refinements/SCIENCE-01/08/`:**
  - `brief/`;
  - `cpu/surveys/`: every survey JSON, per-ray NPZ for the key states, the logs and `before-curvature-fix/`;
  - `cpu/probes/`;
  - `cpu/summary08.json` and `tables.txt`;
  - `maps/`: float32 averaged fields per variant and state, the packed display maps and manifest, `validate-vs-07.json`, the
    neighbouring frames;
  - `display/`: the RTX run and its ZIP, plus the superseded first run;
  - `analysis/`: `display08.json`, `regions08.csv`, views, compact lossless RGB16 for the last frame and 1.25 r_g, `tables.txt`, plus the
    superseded first analysis;
  - `regression/`;
  - `independent-review.zip`.

## 12. Limits, and how to restore the baseline

- **Limits:**
  - **Source:** the prescribed linear source at b = 2.06; no scattering solution or thermalisation.
  - **Profiles:** diagnostic families, not measured atmospheres. The shear is a labelled sensitivity.
  - **Edges:** the inner and outer edges of the support are sharp: no gas inside ρ = 6 or beyond 200. That convention dominates the
    interior excess.
  - **Map step:** at the map step (0.02), single-ray volume errors reach several percent on dim rays. State sums stay ≤ 1.1e-4.
  - **Hybrid split:** the hybrid's V-above-E split is segment-level, within 5% of V.
  - **Display:** four display states; no rendered display sequence (the temporal check is in linear light). GPU execution time is not
    measured.
  - **Recorded HEAD:** the display run recorded `0b6dade` as the checkout's HEAD. The /08 code was committed afterwards as `3b4b6d5`;
    every display source the runner hashes was unchanged.
- **Rollback:**
  - The /08 code is commit `3b4b6d5` plus the records. Revert them to return to the /07 tree.
  - No default, preset, shader or master was touched. Production remains the thin C200 plane with working combination
    `65a8995d90f64873`.
