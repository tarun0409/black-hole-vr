# SCIENCE-01/09 — Which disk boundary actually changes the interior view?

Improvement SCIENCE-01, iteration 09. Branch `science-01-iteration-09`, from the accepted /08 tip `cdd021b`.
- **Brief:** `SCIENCE-01-09-Codex.md`, logged verbatim in [requirements.md](../requirements.md).
- **Production:** the thin C200 plane and working combination `65a8995d90f64873`, unchanged.
- **Reference decision under test:** E (vertical electron-depth-one surface) for the film; V (full distributed transfer) as a selective
  interior reference across profile tails; Hy as a diagnostic only.
- **Scope kept:** no default, preset, production shader, master, Phase 6, publishing or push. I8 closed, I9 open. The /08 evidence is
  untouched.

Notation:
- **Models:** P is the thin plane with the original 6..200 r_g support. It is the frozen common denominator of every comparison. E, V and
  Hy as in /08.
- **Slope:** b = 2.06 throughout; Gaussian profile unless p = 1.5 or p = 3 is named.
- **Units:** changes are signed percentage points ("points") of the quantity named. "% of P" means a change in the sum over the sphere
  divided by the baseline P sum of the same state. D = V − E.
- **States:** key radii 300 r_g (the opening), 14, 5, 3 r_g, the horizon, 1.6, 1.25, 1 r_g and the last frame (R = 0.750363 r_g).
- **Edge changes:**
  - **Tapers** `tiW` (inner) and `toW` (outer), width W in r_g, and `tioWi-Wo` for both edges. Each taper multiplies the surface density
    by a C2 smootherstep over the band, keeping H and T and recomputing E.
  - **Sharp displacements** `diX` and `doX` move the edge by the distance that removes the same column (§2).
  - **Source-off controls** `siW` and `soW` disable the source over the same bands at the baseline opacity.

## Summary

- **/08 review corrections** are reproduced and recorded in [SCIENCE-01-08-corrections.md](SCIENCE-01-08-corrections.md). The /08
  inner and outer labels overlapped and did not measure an edge effect.
- **No boundary measurably changes the interior view.** Paired changes on identical rays, over the interior states (horizon to the last
  frame), from tapers of each edge alone and of both:

  | Change | D = V − E, % of P (last frame; baseline +7.402) | V/E − 1 (last; baseline +6.240%) | Film strict-interior V/E | RTX, last frame, signed V − E residual over 10 codes |
  | --- | ---: | ---: | ---: | ---: |
  | Inner taper 0.05 / 0.25 / 1 r_g | +0.0004 / +0.0089 / +0.0223 | −0.0000 / +0.0054 / +0.0124 | +0.0011 / +0.0055 / +0.0124 | — / 0.023% / 0.036% of the sphere |
  | Outer taper 1 / 5 / 20 r_g | −0.0002 / +0.0006 / +0.0051 | −0.0001 / +0.0007 / +0.0049 | +0.0003 / +0.0015 / +0.0062 | 0.001% / 0.002% / 0.006% |
  | Both (0.05+1, 0.25+5, 1+20 r_g) | sum of the two, interaction ≤ 1e-5 points | likewise | +0.0014 / +0.0071 / +0.0186 | 0.042% for 1+20 r_g |
  | Profile spread for scale (p = 1.5 / p = 3) | +4.864 / −3.819 | +3.716 / −3.115 | +2.76 / −1.99 (/08) | 2.6% (/08) |

  - The largest interior change, the 1 r_g inner taper, is 0.3% of the baseline residual and 1/200 of the profile spread. The numerical
    spread of that change across seven settings is 0.012–0.022 points (§5): the sign is resolved, the size is at the numerical floor.
  - Inner and outer effects are additive: the interaction term is below 1e-5 points at every state and for all three profiles.
  - The same holds for p = 1.5 and p = 3 (largest: p = 1.5, inner 1 r_g taper at 1.25 r_g, +0.092 points against a residual of 7.955).
- **Where the interior excess comes from instead.** Radial bins of the attenuated light, split at the bin edges, show the no-hit V at the
  last frame emitted between 8 and 40 r_g (5–95% of the light between 8 and 40 r_g; median bin 15–17 r_g; 0.003% below 7 r_g). At gas
  level, half of the last-frame net crosses neither edge inside the gas at all. Inner-cylinder crossings by the brightest no-hit rays
  happen at |z| 0.1–1 r_g above the plane, outward, at image order 0 and transmission 1: geometry, not gas at the edge. The excess is the
  grazing upper atmosphere over the body of the disk.
- **The inner column is self-tapered.** The model table's surface density already rises from τ0 = 0.56 at 6.0001 r_g to 636 at
  6.016 r_g and 1.2e4 at 6.2 r_g; T/Tpeak is 0.48 at 6.25 r_g. Any taper ≤ 1 r_g changes little, because the gas it removes is cool and
  close to the hole. Disabling the source over 6–7 r_g (si1) removes 13.6% of P from V and 13.3% from E, and only 0.27% of P from D:
  the 6–7 r_g band supplies 3.6% of the last-frame residual. The 6–6.25 r_g band supplies 0.17%.
- **The outer rim matters only at the opening, and there it is a convention.** The baseline treats the outer cylinder as an opaque black
  wall (the /06–/08 rule). Tapering the rim replaces that wall by a thinning column whose lateral face is lit from the deep interior.
  - At 300 r_g, V/E − 1 rises from +0.022% (sharp black wall) to +0.35% (20 r_g taper), +1.08% (5), +3.66% (1), +10.4% (0.25) and
    +35.6% (0.05 r_g). The zero-width limit is not the sharp wall: it diverges.
  - By 200 r_g the effect has fallen to 0.04–0.05 points, and below 60 r_g to ≤ 0.004 points.
  - Over the film it moves the frame mean of V/E − 1 by +0.268 points (1 r_g taper; +0.215 with 41 states), but the integrated ratio by
    only +0.006 points and the strict interior by +0.0003: an early-exterior effect.
  - On the RTX display at the opening it moves 0.16% of the sphere by more than 10 codes in V (1 r_g taper), 0.78% of the forward 100°
    window.
- **The sharp inner displacement exposes the same mechanism at the inner edge.** Moving the inner edge out by 0.50 r_g (removing the same
  column as the 1 r_g taper) without a wall rule leaves a vertical face of τ0 ≈ 1e4 gas that V sees sideways at the deep Milne source
  (1 + bτ_v): D rises by 76 times P at the last frame. With the black outer-wall rule mirrored at the inner edge (`iwall=1`, a control),
  the same displacement removes about 4.2% of P from V and 4.5% from E and changes D by +0.37% of P.
- **Decision unchanged.** Keep E for the film and full V as the selective interior reference bracketed over the vertical-profile tail.
  No boundary change in the tested family alters that, at any interior state, in linear light or on the display.
- **What remains unconstrained** (§9): gas inside the ISCO (none in this model); the lateral structure of an edge (the source depends on
  vertical depth only, so any steep face is lit by deep-interior source values); the disk beyond 200 r_g; and, most important for the
  interior, the vertical-profile tail.
- **Next I9 question, prioritised:** the vertical structure of the upper atmosphere at 8–40 r_g, which sets the interior excess
  (±4–5 points at the last frame against ≤ 0.03 for any boundary). The outer-rim treatment comes second and matters only if the opening
  frames (R ≳ 150 r_g) carry a scientific claim.

## 1. Starting point and the /08 review

- **Checkout.** `science-01-iteration-08` at `cdd021b`, clean apart from the owner's untracked archives. The /09 branch was cut there.
- **Review recorded** in requirements.md and snapshots.md: /08 accepted for the tested family and for the reference decision; boundary
  attribution open.
- **Corrections reproduced** with `tools/science09_corrections.py` from the existing /08 surveys and per-ray records; nothing was
  rerendered. They are in [SCIENCE-01-08-corrections.md](SCIENCE-01-08-corrections.md) and `corrections/corrections08.json`:
  - flag overlap: 12,766 rays labelled inner, 10,270 of them also outer, carrying 99.9966% of the class light; net shares both 53.87887%,
    inner alone 0.00183%, outer alone 12.43412%, thin 0.29331%;
  - label moves without light moves (p15 → k-p15-eps15 at the horizon: inner label 0.3865% → 13.740%, V 5.9e-13 relative);
  - bit identity stated precisely (base vs recheck identical; matched controls identical in E only);
  - weighted no-hit statements (12 and 5 thin-row exceptions carrying 6.5e-7 and 2.5e-7 of the no-hit light);
  - film range from +0.5103%; Hy recovery 10.99% integrated vs 20.74% frame-mean ratio;
  - 2,024 strict interior frames (frame 24,975 is the horizon frame, R = 1.9999999999998), Gaussian +4.2499%, interior share 15.3254%.
  - The /08 RGB16 checkpoints decode to the /08 values exactly (1.11224% and 1.66301% over 10 codes).
- **/08 limit recovered.** The /09 tracer at its defaults reproduces all 44 /08 per-ray fields bit for bit (test), the 21-state survey
  (film V/E − 1 +1.00468%, last frame +6.2398%), and the /08 baseline maps exactly (float32 identical at the four shared states,
  `maps/validate-vs-08.json`). The /09 display control frames equal /08's to 0 codes at those states.

## 2. Method

- **Tracer.** `tools/science09/atmosphere09.cpp` is the /08 tracer with additions marked "09:". New `key=value` options:
  - `rin rout`: the E and V support (P keeps 6..200);
  - `pad`: factor on the angular search window;
  - `srcin srcout`: source disabled at unchanged opacity over the edge bands; an E hit there is unlit;
  - `iwall`: the black outer-wall rule mirrored at the inner cylinder (control only; a no-op on the baseline, tested);
  - `bins=PATH`: per ray, attenuated V in 49 radial bins (fine near 6 and 200), split uniformly in ρ at the bin edges, and the part emitted
    before the E hit.
  - **Ordered crossings:** a scan of the whole orbit, independent of the search window and the depth cap, records for each cylinder the
    number of geometric, slab (|z|/r ≤ 0.103) and in-gas crossings, and for the first slab crossing |z|, direction, image order,
    foreground transmission and τ_v. It also records midplane crossings inside the support.
- **Tapers** (`tools/science09_edges.py`). Over the band, the column τ_es0 is multiplied by 6x⁵ − 15x⁴ + 10x³ (C2 at both ends; x = 0 at
  the edge). H and T are held. The depth-one face is recomputed as z1 = √2 H erfcinv(1/τ0) where τ0 > 1, and 0 where τ0 ≤ 1, so there is
  no fictitious E face. A τ0 = 1 row is inserted and the band is resampled finely; rows outside the band are copied exactly. Widths:

  | Taper | 0.05 | 0.25 | 1 (inner) | 1 | 5 | 20 r_g (outer) |
  | --- | ---: | ---: | ---: | ---: | ---: | ---: |
  | Width / H at the band | 39 | 88 | 78 | 1.6 | 8.2 | 34.2 |
  | Matched sharp displacement (r_g) | 0.0272 | 0.1335 | 0.4971 | 0.4999 | 2.4962 | 9.9356 |

  The zero-width limit is the baseline table itself (test). The displacement removes the same integrated column as the taper.
- **Controls.** Sharp displacements (the /08 wall rules; with and without the mirrored inner wall), source-off bands at the baseline
  opacity (a formal decomposition into the band's received emission and its opacity effect), and the sky counted once per ray (escaping
  rays that reach the sky; no ray counts both a sky and a wall).
- **Surveys** (`tools/science09_survey.py`): 768 × 1024 rays per state, step 0.0125, 21 states over the 27,000-frame schedule, with
  `--pair` against the baseline's per-ray records for absolute and signed paired differences, hit gain and loss, and fixed baseline
  groups (hit, dark, missed, thin, inner only, outer only, both, neither).
- **Grids:** `grid.sh` (baselines for p = 2, 1.5, 3; all tapers; displacements; source-off; tails at p = 1.5 and 3), `grid-extra.sh`
  (outer widths 0.25 and 0.05 r_g at the opening radii 300…14 r_g; 41-state film check), `grid-conv.sh` (convergence),
  `grid-iwall.sh` (mirrored inner wall).
- **Analysis:** `tools/science09_interventions.py` (factorial, controls, tails, film), `science09_summary.py` (compact state integrals,
  outer limit, 41-state check, convergence), `science09_probes.py` (independent rays), `science09_maps.py` and `science09_display.py`
  (matched RTX views), `science09_tables.py` (the tables of this report, `analysis/report-tables.md`).

## 3. Crossings, emission and attenuation (baseline, Gaussian)

- **Cross-tabulation** (share of the signed net V − E; "other" is luminous no-hit rays):

  | Level | State | hit, outer only | hit, neither | hit, both | hit, inner only | no-hit, outer only | no-hit, both | no-hit, neither | thin |
  | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
  | slab (geometric) | horizon | 56.41% | 15.62% | 2.21% | −1.00% | 26.77% | — | — | — |
  | slab | last | 19.37% | 8.27% | 5.38% | 0.38% | 12.62% | 53.69% | — | 0.29% |
  | in gas | horizon | 40.12% | 33.11% | — | — | 26.06% | — | 0.71% | — |
  | in gas | last | 20.04% | 13.35% | — | — | 16.29% | — | 50.03% | 0.29% |

  Dark and missed rays carry none of the net. The /08 "both" class (53.7% at the last frame) is a slab-level geometric label: inside the
  gas, the same light crosses neither cylinder.
- **Radial origin of V** (attenuated, bins split at the edges; closure to 1e-10 of V):

  | State | No-hit share of V / of net | No-hit light 5% / 50% / 95% radius | No-hit below 7 r_g | V below 7 r_g | V at ≥ 180 r_g | E hits below 7 r_g |
  | --- | ---: | --- | ---: | ---: | ---: | ---: |
  | horizon | 0.84% / 26.8% | 20–23 / 27–32 / 100–120 r_g | 0.0001% | 10.30% | 0.011% | 10.47% |
  | 1.25 r_g | 1.60% / 42.0% | 15–17 / 20–23 / 65–80 r_g | 0.0004% | 10.59% | 0.011% | 10.80% |
  | last | 3.91% / 66.6% | 8–8.5 / 15–17 / 32–40 r_g | 0.0029% | 10.76% | 0.013% | 11.21% |

  The inner 1 r_g holds a tenth of both V and E, almost equally, so its contribution to V − E is small (§4).
- **Gain and loss of E hits.** Tapers never create E hits; they remove them where the column falls below τ = 1. At the last frame the
  1 r_g inner taper loses 430 hits (D +0.030% of P from those rays), kept hits move D by −0.028% and no-hit rays by +0.020%; the 20 r_g
  outer taper loses 64 hits (+0.012%) and lowers no-hit V by 0.007%.
- **Padding alone** (`pad=1.5`) leaves every state sum and every paired change unchanged to the last printed digit (convergence table,
  §5; test).
- **Independent rays.** `tools/science09_probes.py`: 384 rays (both-cylinder, outer-only, hit, inner-cut, outer-cut, deepest-τ no-hit,
  critical-angle and uniform sets at four states) × 12 variants, tracer at steps 0.02 and 0.005 against the uniform-midpoint reference
  (65,536 samples per window).
  - P and E: ≤ 3.3e-4 and 5.9e-4 summed per set, ≤ 8.8e-4 and 2.8e-3 per ray, the largest on the inner- and outer-cut sets at the
    steep edges; hit and dark identical on every ray except one.
  - V: ≤ 9.2e-4 summed per set at step 0.005 (2.2e-3 at the map step 0.02) and ≤ 5.9e-3 per ray (8.8e-2 on dim rays at 0.02), on every
    set except the deepest-τ no-hit rays, whose light is emitted at ρ = 6.001–6.005 where τ0 rises a thousandfold
    in 0.016 r_g. There the tracer and reference differ by up to 10% per ray at the default resolution; at step 0.00125 and 262,144
    reference samples they agree to 0.1–1.7% (`cpu/probes/fine-check.txt`). These rays carry 1e-10–1e-5 of the state's V.
  - The one hit mismatch (5 r_g outer taper, 1.25 r_g, a ray grazing the thinning face at ρ ≈ 100) resolves at step 0.00125: the hit is
    real and the coarser steps step over a tangency.
  - si1 shows "100%" relative V errors on rays whose V is 0 in the tracer and 1e-22–1e-31 in the reference (sources masked exactly vs
    interpolation leakage): not an error.

## 4. Paired boundary changes

Full tables: `analysis/report-tables.md`; data: `tables/summary09.json`.

- **Factorial** (Q0 baseline; i, o single-edge changes; x interaction; % of P0):

  | Family | State | D: Q0 | i | o | x | V/E − 1: Q0 | i | o | x |
  | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
  | narrow (0.05, 1) | 300 r_g | +0.022 | +0.0000 | +3.6111 | 0.00000 | +0.022 | +0.0000 | +3.6397 | 0.00000 |
  | narrow | last | +7.402 | +0.0004 | −0.0002 | 0.00000 | +6.240 | −0.0000 | −0.0001 | 0.00000 |
  | mid (0.25, 5) | 300 r_g | +0.022 | −0.0001 | +1.0447 | 0.00000 | +0.022 | −0.0001 | +1.0537 | −0.00001 |
  | mid | last | +7.402 | +0.0089 | +0.0006 | 0.00000 | +6.240 | +0.0054 | +0.0007 | −0.00000 |
  | wide (1, 20) | horizon | +3.712 | +0.0016 | +0.0046 | −0.00000 | +3.235 | −0.0006 | +0.0043 | −0.00000 |
  | wide | 1.25 r_g | +4.595 | +0.0077 | +0.0086 | −0.00000 | +3.946 | +0.0041 | +0.0079 | −0.00000 |
  | wide | last | +7.402 | +0.0223 | +0.0051 | 0.00000 | +6.240 | +0.0124 | +0.0049 | −0.00000 |
  | p = 1.5, wide | last | +12.266 | +0.0259 | +0.0091 | −0.00000 | +9.956 | +0.0056 | +0.0084 | −0.00001 |
  | p = 3, wide | last | +3.583 | +0.0315 | +0.0038 | 0.00000 | +3.125 | +0.0263 | +0.0037 | 0.00000 |

  Absolute per-ray |dD| summed: at most 0.13% of P for the 1 r_g inner taper at the last frame (0.17% at p = 1.5): the signed changes are
  small because the per-ray changes are small, not because they cancel.
- **Tapers against controls** (% of P):

  | Change | State | Taper dV / dE / dD | Sharp displacement dD | Sharp + black inner wall dV / dE / dD | Source-off dV / dE |
  | --- | --- | --- | ---: | --- | --- |
  | inner 0.25 | last | +0.048 / +0.039 / +0.009 | +588 | −0.487 / −0.551 / +0.064 | −1.631 / −1.618 |
  | inner 1 | horizon | +0.074 / +0.073 / +0.002 | +5,298 | −3.855 / −4.024 / +0.169 | −12.20 / −12.01 |
  | inner 1 | last | +0.144 / +0.122 / +0.022 | +7,587 | −4.170 / −4.543 / +0.373 | −13.57 / −13.30 |
  | outer 5 | 300 r_g | +1.395 / +0.350 / +1.045 | −0.005 | (outer wall is black already) | −1.434 / −1.398 |
  | outer 20 | 300 r_g | +0.595 / +0.268 / +0.328 | +0.003 | | −5.848 / −5.816 |
  | outer 20 | last | −0.007 / −0.012 / +0.005 | −0.001 | | −0.016 / −0.016 |

  - **Inner tapers raise V and E together.** A taper removes column, but the face drops with it and E then reaches hotter-looking
    lines of sight on the kept rays; V gains the same. Their difference stays at the numerical floor.
  - **Sharp inner displacements** are dominated by the wall convention. Without a rule at the inner cylinder, a vertical face of
    τ0 ≈ 1e4 is seen sideways at the Milne source of its deep layers; with the mirrored black wall the displacement simply deletes light
    from V and E alike.
  - **Outer tapers at the opening** add V on kept E-hit rays (+1.43% of P for 5 r_g): rays that hit E in the disk body pass through the
    lit lateral face of the thinning rim on the way. The sharp displacement, with its black wall, does nothing comparable.
  - **Source-off decomposition.** Over 6–7 r_g the band's received emission is 13.6% of P in V and 13.3% in E; its contribution to D is
    0.27% of P (3.6% of the residual). Over 180–200 r_g it is 0.016% of P in both and zero in D at the last frame.
- **Outer zero-width limit** (V/E − 1 by radius; x-base is the sharp black wall):

  | Outer taper | 300 | 200 | 150 | 100 | 60 | 30 | 14 r_g |
  | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
  | sharp black wall | +0.0224% | +0.0192% | +0.0436% | +0.0752% | +0.1226% | +0.2263% | +0.4470% |
  | 20 r_g | +0.3532% | +0.0625% | +0.0832% | +0.0871% | +0.1265% | +0.2276% | +0.4476% |
  | 5 r_g | +1.0761% | +0.0716% | +0.0689% | +0.0819% | +0.1245% | +0.2268% | +0.4472% |
  | 1 r_g | +3.6621% | +0.0518% | +0.0565% | +0.0776% | +0.1232% | +0.2264% | +0.4470% |
  | 0.25 r_g | +10.3946% | +0.0326% | +0.0494% | +0.0757% | +0.1228% | +0.2263% | +0.4470% |
  | 0.05 r_g | +35.6369% | +0.0245% | +0.0443% | +0.0753% | +0.1227% | +0.2263% | +0.4470% |

  At the opening, V/E − 1 grows roughly as W^−0.8 as the taper narrows. Below 200 r_g the narrow tapers converge to the sharp wall,
  because the camera no longer sees the rim's face.
- **The R = 300 opening** is the only state where any boundary change exceeds 0.03 points.

## 5. Convergence

Paired D changes (% of P) under one changed setting at a time: angular grid N 1536, path step 0.00625, orbit step B 2048, nodes offset by
a quarter step, jittered nodes, search padding 1.5, and the refined radial table with its own tapers (`tables/summary09.json`,
"convergence"):

| Change | State | Main | Range over the seven settings |
| --- | --- | ---: | --- |
| inner 1 | last | +0.0223 | +0.0119 … +0.0223 |
| inner 0.25 | last | +0.0089 | −0.0090 … +0.0090 |
| outer 20 | last | +0.0051 | +0.0051 … +0.0102 |
| both 1+20 | last | +0.0274 | +0.0221 … +0.0293 |
| outer 5 | 1.25 r_g | +0.0028 | +0.0007 … +0.0029 |

- The interior changes are at the numerical floor: ~0.01–0.02 points, against a residual of 4–7 points.
- Padding and the orbit step change nothing to the printed digits; the path step and the radial table change the inner 1 r_g taper's
  effect by ≤ 0.001 points. Jitter and the node offset dominate the spread (angular sampling of the thin edge features).
- **Film with 41 states.** The baseline frame mean of V/E − 1 is +1.00309% (21 states: +1.00468%), integrated +0.88335% (+0.88423%),
  strict interior +4.24878% (+4.24990%). Changes verified with 41 states: inner 1 r_g +0.0014 / +0.0027 / +0.0134 points (frame mean /
  integrated / interior); outer 20 r_g +0.029 / +0.003 / +0.006; both +0.030 / +0.005 / +0.020; outer 1 r_g +0.215 / +0.006 / +0.0003.
  Only the outer 1 r_g frame mean moves between grids (0.268 → 0.215), because its effect lives at R > 200, between sparse states.

## 6. Film estimates (21 states over 27,000 frames)

Changes in points against the matching baseline (Gaussian, or the same tail):

| Change | Frame mean V/E | Integrated V/E | Strict interior V/E | Early exterior (R > 14) D/P |
| --- | ---: | ---: | ---: | ---: |
| inner 0.05 / 0.25 / 1 | +0.0004 / +0.0012 / +0.0018 | +0.0008 / +0.0023 / +0.0038 | +0.0011 / +0.0055 / +0.0124 | +0.0000 / +0.0001 / +0.0002 |
| outer 1 / 5 / 20 | +0.268 / +0.083 / +0.032 | +0.006 / +0.003 / +0.003 | +0.0003 / +0.0015 / +0.0062 | +0.497 / +0.153 / +0.057 |
| both narrow / mid / wide | +0.269 / +0.084 / +0.034 | +0.007 / +0.005 / +0.007 | +0.0014 / +0.0071 / +0.0186 | +0.497 / +0.153 / +0.057 |
| p = 1.5: inner 1, outer 20, both | +0.003 / +0.037 / +0.040 | +0.005 / +0.003 / +0.008 | +0.029 / +0.008 / +0.036 | +0.0002 / +0.065 / +0.065 |
| p = 3: inner 1, outer 20, both | +0.001 / +0.029 / +0.030 | +0.003 / +0.002 / +0.006 | +0.006 / +0.004 / +0.010 | +0.0001 / +0.051 / +0.051 |
| source off 6–7 / 180–200 r_g | +0.073 / −0.002 | +0.021 / +0.001 | +0.303 / +0.003 | +0.0005 / −0.005 |
| sharp inner 0.4971, black inner wall | +0.080 | +0.040 | +0.475 | +0.0006 |
| sharp outer 9.9356 | +0.0006 | +0.0004 | +0.0012 | +0.0005 |

- The baseline: frame mean +1.00468%, integrated +0.88423%, strict interior +4.24990% (frames 24,976–26,999; frame 24,975 is the
  horizon).
- **Early exterior.** Every outer taper's film effect is in the frame mean of the opening frames, where few frames sit at large ratios.
  The integrated ratio, weighted by light, barely moves.
- **Interior.** No taper moves the strict interior by more than 0.04 points at any tested tail.

## 7. Display (RTX 3050)

- **Run.** `tools/science08/replay08.py` (the /08 runner, unchanged) on the /09 maps: `display/science08-20261220-142411`. GL_RENDERER
  `NVIDIA GeForce RTX 3050 4GB Laptop GPU/PCIe/SSE2`, driver 576.28, I6 look, sRGB/BT.709, the per-R exposure path. Five states: the
  300 r_g opening (exterior control), 5 r_g, the horizon, 1.25 r_g and the last frame. 15 kinds per state: P, E, V and E, V for six edge
  changes. No other GPU job ran.
- **Control.** At the four states shared with /08, the original, P, E and V frames equal /08's to 0 codes. V vs E over 10 codes at the
  last frame is 1.66301% of the sphere, as in /08.
- **Paired changes** (fraction of the sphere over 1 / 3 / 10 codes; mean and max in codes):

  | State | Change | Within E | Within V | Signed V − E residual | Forward 100°, within V over 10 |
  | --- | --- | --- | --- | --- | ---: |
  | 300 r_g | outer 1 | 0.22 / 0.18 / 0.14%, 0.026, 32 | 0.25 / 0.19 / 0.16%, 0.090, 118 | 0.23 / 0.17 / 0.13%, 0.065, 98 | 0.78% |
  | 300 r_g | outer 5 | 0.29 / 0.20 / 0.12%, 0.028, 95 | 0.31 / 0.21 / 0.14%, 0.052, 65 | 0.23 / 0.14 / 0.09%, 0.027, 48 | 0.69% |
  | 300 r_g | outer 20 | 0.36 / 0.21 / 0.11%, 0.031, 124 | 0.38 / 0.22 / 0.12%, 0.038, 110 | 0.21 / 0.11 / 0.03%, 0.012, 78 | 0.60% |
  | 300 r_g | inner 0.25, 1 | 0 | 0 | 0 | 0 |
  | horizon | inner 1 | 0.42 / 0.07 / 0.001%, 0.015, 43 | 0.34 / 0.06 / 0.003%, 0.014, 44 | 0.04 / 0.02 / 0.002%, 0.004, 42 | 0.003% |
  | horizon | outer 20 | 0.02 / 0.02 / 0.017%, 0.005, 85 | 0.04 / 0.02 / 0.004%, 0.002, 24 | 0.06 / 0.04 / 0.020%, 0.007, 85 | 0.016% |
  | 1.25 r_g | both 1+20 | 0.33 / 0.07 / 0.012%, 0.014, 104 | 0.33 / 0.08 / 0.007%, 0.013, 105 | 0.11 / 0.05 / 0.013%, 0.008, 89 | 0.004% |
  | last | inner 1 | 0.29 / 0.10 / 0.037%, 0.017, 72 | 0.25 / 0.09 / 0.028%, 0.015, 69 | 0.10 / 0.07 / 0.036%, 0.012, 64 | 0 |
  | last | outer 20 | 0.006 / 0.006 / 0.005%, 0.002, 88 | 0.014 / 0.008 / 0.001%, 0.001, 18 | 0.020 / 0.014 / 0.006%, 0.002, 88 | 0 |
  | last | both 1+20 | 0.30 / 0.11 / 0.042%, 0.019, 88 | 0.26 / 0.10 / 0.028%, 0.016, 69 | 0.12 / 0.08 / 0.042%, 0.015, 88 | 0 |
  | last | V vs E (baseline) | | | 4.77 / 2.58 / 1.663%, 0.837, 125 | |

  Every state and change is in `analysis/report-tables.md`, `analysis/display09.json` and `analysis/regions09.csv`.
- **Where.** At the last frame the residual changes sit down, left and right (as the residual itself: down 46%, left 31%, right 21%);
  none in the forward 100° window. At the opening the outer-taper changes concentrate on the rim, 0.6–0.8% of the forward window.
- **Size.** The largest interior change, both tapers at the last frame, moves 0.042% of the sphere by more than 10 codes in the residual,
  against 1.66% for V vs E and 2.6% for the /08 profile spread.
- **No flicker inference** is drawn from these stills. The film-level linear-light estimates (§6) carry the temporal information.
- **Evidence.** Lossless RGB16 with the standalone decoder for the last frame and 1.25 r_g (`analysis/compact-rgb16-*.npz`, all 15
  kinds, round trip exact), view sheets for every state.

## 8. Timing and memory

- **CPU tracer**, MSVC `/O2 /openmp /fp:precise`, 14 threads:
  - survey, 768 × 1024 rays with bins and crossings: 3.5–6.5 s per state;
  - map trace, 4096 × 2048 rays, all models: 3–11 s per state and variant;
  - the grids ran one at a time; the probes and the maps ran after them alone.
- **RTX display.** The timed presentation covers upload, the I6 glare and present pass and the float readback, between `ctx.finish()`
  calls: median repeat 155–177 ms, first call 155–458 ms. Peak working set 1.52 GiB, commit 1.36 GiB; GL_NVX reported 3.93 of 4.00 GiB
  available. GPU execution time alone is not measured.

## 9. Conclusions, what remains unconstrained, and the next question

- **Which boundary changes the interior view?** None of those tested, by more than the numerical floor. Interior changes from C2
  tapers of either edge, alone or together, stay below 0.03 points of D/P and 0.042% of the sphere over 10 codes, for three profiles.
  The excess is upper-atmosphere grazing emission over 8–40 r_g, not an edge effect. The /08 attribution to "the inner ISCO edge (54%)"
  is withdrawn (see the corrections).
- **Where boundaries do matter:** the opening frames (R ≳ 150–200 r_g), through the outer rim's lateral face, whose brightness depends
  on the rim's shape and on the wall convention, with no convergent zero-width limit.
- **Decision.** Unchanged: E for the film; V as the selective interior reference bracketed over the vertical tail; Hy diagnostic.
- **Unconstrained:**
  - **Gas inside the ISCO.** The model has none; the inner taper moves the column outward only. Plunging-region emission is untested.
  - **Lateral edge structure.** The source depends on vertical depth only. A steep face (sharp displacement, narrow outer taper) is lit
    by deep-interior source values seen sideways. Neither the black-wall rule nor the taper is physically derived.
  - **The disk beyond 200 r_g.** The rim and the opening view depend on it.
  - **The vertical tail** (unchanged from /08): ±4–5 points at the last frame.
  - The prescribed source, thermal and spectral assumptions, first-image age and absolute brightness (unchanged).
- **Next I9 question, prioritised:**
  1. **The vertical structure of the upper atmosphere at 8–40 r_g** (where the interior excess is emitted): replace the profile family
     with a constrained structure, or bound it. This alone moves the interior reference by points.
  2. **The outer-rim treatment** (lateral source or a physically motivated rim), only if the opening frames carry a scientific claim.
  3. Plunging-region gas, only if the inner-edge convention returns as a question; this iteration found no lever there.
  /10 is not started.

## 10. Regression

Regression ran on the final sources, `renders/refinements/SCIENCE-01/09/regression/run.log`, from `55140dd` with nothing uncommitted in
`cosmic_engine`, `tools` or `tests`.

| Check | Result |
| --- | --- |
| CPU suite | 331 passed, 84 skipped, exit 0 (98 s). Includes `tests/test_science09.py` (17), and the /06–/08 tests unchanged. |
| Process-isolated GL | 415 passed in 49 files, every file exit 0, no native crashes. Counted from the progress lines (`regression/isolated-counts.txt`); /08's 398 plus the 17 new tests. |
| Conventional one-process GL | Not run: 13.74 GiB of commit headroom, and the suite added 16.7 GiB in SCIENCE-01/02. Every one of its tests ran in the isolated suite. |
| Freezes | All eleven exact: science04, science03, science02, science01, journey04, journey03, journey02, journey01, temporal03, temporal02, temporal01 |
| Sources | Unchanged during the run (HEAD `55140dd` before and after) |
| GPU device | RTX 3050 confirmed from GL_RENDERER for the display run; no other GPU job ran alongside it or the GL suite |

Added after the regression began: `tools/science09_tables.py`'s output, the report and the records; `tools/science09_bundle.py` now also packs the per-ray probe arrays (packaging only, CPU).

## 11. Files and artifacts

- **Code (tracked, commit `55140dd`):**
  - `tools/science09/`: tracer, Windows wrapper, build, `grid.sh`, `grid-extra.sh`, `grid-conv.sh`, `grid-iwall.sh`, `reconstruct.py`,
    README with commands.
  - `tools/science09_{corrections,edges,film,survey,interventions,summary,reference,probes,maps,display,tables,bundle}.py`.
  - `tests/test_science09.py`: 17 cases.
- **Data (tracked):** `tools/data/science09/`: key and opening radii, the bundle README, `summary09.json` (all intervention, film,
  convergence, outer-limit and 41-state tables).
- **Records:** this report; [SCIENCE-01-08-corrections.md](SCIENCE-01-08-corrections.md).
- **Local, under `renders/refinements/SCIENCE-01/09/`:**
  - `brief/`, `corrections/`;
  - `cpu/`: models and edge tables, surveys, extra, conv, iwall, per-ray pairs (large; hashed in the bundle), probes, logs;
  - `tables/`: `state_integrals.json` (compact), `frames.txt`, `interventions09.json`, `summary09.json`;
  - `maps/`: float32 fields per variant and state, packed display maps, manifest, `validate-vs-08.json`;
  - `display/`: the RTX run and its ZIP, and an aborted first attempt (the /08 runner's print step expected a volume-vs-plane pair;
    the /09 manifest now includes it; no results were used from it);
  - `analysis/`: `display09.json`, `regions09.csv`, views, compact lossless RGB16, `report-tables.md`;
  - `regression/`;
  - `independent-review.zip`.

## 12. Limits, and how to restore the baseline

- **Limits:**
  - **Model family:** tapers of the surface density with H and T held; no change to the temperature or height profiles at the edges.
  - **Walls:** the /06–/08 black outer-wall rule is kept for the baseline and the outer displacements; the mirrored inner wall is a
    control, not a proposal.
  - **Numerics:** interior changes are at the numerical floor (§5); their sign is resolved for the 1 r_g inner and 20 r_g outer tapers,
    not for 0.25 r_g.
  - **Display:** stills at five states; no display sequence.
  - **Recorded HEAD:** the display run recorded `cdd021b`; the /09 code was committed afterwards as `55140dd`. The runner and every map
    source it hashes were unchanged.
- **Rollback:**
  - The /09 code is commit `55140dd` plus the records commit. Revert them to return to the /08 tree.
  - No default, preset, shader or master was touched. Production remains the thin C200 plane with working combination
    `65a8995d90f64873`.
