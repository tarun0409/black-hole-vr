# SCIENCE-01/06 — correction record

Added in SCIENCE-01/07 (2026-12-19) after the independent review of /06. The /06 report ([SCIENCE-01-06.md](SCIENCE-01-06.md)), its
raw evidence and its review bundle are kept as delivered; this record states what was wrong or unclear and the corrected reading. The
/07 two-basis tracer reproduces the /06 tracer to ≤ 1.6e-15, so every corrected number below is computed on the same rays.

## 1. Free-free switch: it changes the source depth too

- **/06 said:** a separate run "adds free-free opacity to the extinction only".
- **Correct:** the C++ switch (`ff_factor`, `layer()` in `tools/science06/atmosphere.cpp`) adds the free-free term both to the extinction
  coefficient and to the vertical depth τ_v that enters the source S ∝ 1 + 2.06 τ_v. The independent reference does the same. It also
  enters the outer-rim wall test.
- **Measured separately in /07** (`ffmode` 0 = /06 coupling, 1 = extinction only), main 21-state grid, film frame means:

  | Variant | V/E − 1 | V/P − 1 | E/P − 1 |
  | --- | ---: | ---: | ---: |
  | Coupled, as /06 | −0.00003 points | −0.00003 points | 0 |
  | Extinction only | −0.00007 points | −0.00008 points | 0 |

  Both are negligible: free-free is ∝ e^(−s²) and the light comes from s ≈ 3.5–4. Neither variant models thermalisation.

## 2. The surface where the midplane depth is below one

- The two innermost table rows (ρ = 6.0001 and 6.000129) have τ_es0 = 0.556 and 0.793. Their face height is zero. Between the second row and
  the third (ρ = 6.000166, face 3.1e-5 r_g) the face height is linearly interpolated, so it rises from zero.
- **Where the face height is zero, there is no surface.** A ray that crosses the plane there passes through and continues to its next
  crossing. The tracer needs |z| ≤ face, and the reference needs face > 0. The distributed model still integrates the semi-transparent
  column there.
- **Unlit cylinder wall.** A ray that enters the annulus through its inner or outer cylinder already inside |z| ≤ face stops on an unlit
  opaque wall in the surface model. This is the "radial" branch of `surface()`; /07 flags it as `dark`.
  - The volume has the analogue only at the outer rim, where τ_v ≥ 1.
  - On the /07 grids such entries occur only at the 300 r_g opening state, through the outer rim, on 0.157% of the sphere. This is the
    same set as the volume's wall.
  - There are none at any other state and none through the inner edge.

## 3. Nonpositive luminance vs negative channels (I6 replay, /06 §6)

| Kind | Per state (14 r_g, 8 r_g, 5 r_g, horizon, last) | Notes |
| --- | --- | --- |
| Nonpositive luminance (Y ≤ 0, pixel not black) | 0, 1, 3, 36, 2 pixels | Identical in every model, including the stored original: from the base scene, not the disks. These equal the negative-Y counts, since no pixel has Y = 0 exactly with a nonzero channel. |
| Positive luminance with a negative channel (out of gamut) | plane 73, 94, 198, 1,053, 1,418; surface 73, 94, 197, 1,038, 1,380; volume 73, 93, 197, 1,025, 1,309 pixels; stored original 102, 259, 3,824, 1,450, 1,468 | /06 gave "73–1,422". 1,422 was the plane's count of negative *channels* at the last state, which includes the channels of the 2 nonpositive-luminance pixels. The pixel range is 73–1,418. |

The display clips both kinds. The /07 runs at slope 1.5 give the same nonpositive counts. Their out-of-gamut counts are within a few
pixels of these.

## 4. The "0.05-point" convergence claim

- **How it was made.** /06 compared the `low` survey (N 512, ds 0.02), `main` (N 768, ds 0.0125) and `fine` (N 1024, ds 0.01). Each
  comparison changed the angular resolution and the line-of-sight step together. "Within 0.05 points" was the largest per-state change of
  V/P − 1 (0.061 points, main → fine) rounded down. It was not a film-mean change, and it did not separate the two numerical parameters.
- **Corrected figures.** Frame means of direct ratios over 27,000 frames, signed percentage points:

  | Change | V/P − 1 | E/P − 1 | V/E − 1 | Largest per-state change |
  | --- | ---: | ---: | ---: | --- |
  | low → main | +0.0007 | +0.0008 | −0.0000 | V/P 0.017, V/E 0.016 |
  | main → fine | +0.0043 | +0.0043 | −0.0001 | V/P 0.061, V/E 0.012 |
  | main → dense, 41 states | −0.0197 | −0.0173 | −0.0019 | — |

- **/07 separates the parameters** on matched grids (SCIENCE-01-07.md §4): N alone, step alone, orbit step, offsets and stratified
  jitter. The film V/E − 1 moves by at most 0.0016 points over that grid, and 0.0024 points at slope 0.

## 5. Headline estimators, stated exactly

| /06 headline | Estimator and grid | Exact value |
| --- | --- | ---: |
| Distributed vs plane, film | Frame mean of direct ratios, main 21-state survey (N 768, ds 0.0125), linear in ln R | +6.30453% |
| Surface vs plane, film | Same | +5.17905% |
| Distributed vs surface, film | Same; a mean of direct V/E ratios, not (V/P) − (E/P) | +1.00468% |
| Distributed vs surface, film, 41 states | Same estimator, dense survey (N 512, ds 0.02) | +1.00275% |
| Distributed vs surface, film, 41 states at main settings (/07) | Same estimator, N 768, ds 0.0125 | +1.00309% |
| "Ratio of integrals" row | mean_frames V / mean_frames P − 1 (V/P +6.278%, E/P +5.346%) | V/E by this estimator, not given in /06: +0.884% |

- **The 100° forward window** overlaps the cube faces and was reported in the same table as them. It is a separate region. In the last
  state's volume-vs-surface comparison it holds 0.00356% of the over-10-code area; the down face holds 46.08%. The six disjoint faces
  reconstruct all 45 matched threshold fractions exactly (checked again in /07).
- **The "1.5-point" source sensitivity** (/06 §1 and §5) compared distributed emission with the plane, on 120 uniform rays, at one state:
  the horizon, V/P +22.94% → +21.45%. It is not an uncertainty on the film-average distributed-vs-surface gap. On the same 120 rays, the
  direct V/E gains are:

  | State | Slope 2.06 | Slope 1.5 | Shift |
  | --- | ---: | ---: | ---: |
  | Horizon | +2.475% | +2.254% | −0.221 points |
  | Last frame | −1.227% | −1.589% | −0.362 points |

  The review quoted these from the rounded log as 2.476 / 2.257 and −1.228 / −1.585%.
  - The last-frame values have the opposite sign to the converged +6.24%. The subset's effective sample count there is 2.2, and the brightest
    two rays carry 76.2% of its volume light. The converged, paired values are in SCIENCE-01-07.md.
- **Signed percentage points** are used in /07 throughout, and each headline names its estimator and grid.
