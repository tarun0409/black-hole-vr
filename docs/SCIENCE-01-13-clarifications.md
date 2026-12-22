# SCIENCE-01/13 · Clarifications from the independent review

Recorded in SCIENCE-01/14 (2026-12-21). The review accepted the /12 clarifications, and accepted /13 as a **fixed-temperature transfer experiment**, with the corrections below. The original /13 report and evidence are unchanged.

## What the reviewer checked (reviewer checks, not local tests)

- The 194 archive entries, by CRC and uniqueness.
- Both supplied documents and the 22 final manifest hashes.
- 60 film reductions using the supplied 27,000 radii.
- 153 weighted comparisons on 504 selected ray records.
- 12 pairs at each lossless RGB16 checkpoint.
- A separate hydrostatic collocation solve, local opacity integration, and a sparse finite-volume Feautrier flux check:
  - 1,450 logarithmic depth points and 10 half-range angles;
  - Simpson integration in ln ν over hν/(k_B T_eff) = 0.001–500, with 200 intervals.

The local /13 logs (368 CPU passes, 84 skips, 452 isolated GL passes, eleven exact freezes after the temporal02 rerun) are separate from these checks; see docs/SCIENCE-01-13.md §9.

## Corrections and clarifications

Recomputed by `tools/science14_clarifications.py` (`renders/refinements/SCIENCE-01/14/clarifications/clarifications13.json`).

### 1. The optical-depth summary was wrong

The /13 report said that optical free-free light thermalises "near τ_es ≈ 1–3", close to E. The /13 depth survey itself gives larger values for the reduced columns. The table below gives effective depth one at the **emitted** 550 nm and 2 µm at 14.14945 r_g (/13 `depths/depths.json`). It reproduces the reviewer's values to four decimals.

| Structure | τ_es at 550 nm | τ_es at 2 µm | Fixed-T free-free F_bol/F0, refined (reviewer) |
| --- | ---: | ---: | ---: |
| none-C1 | 1.6884 | 0.4671 | 1.36262 (1.36259) |
| f70-C1 | 2.2862 | 0.6532 | 1.39496 (1.39490) |
| skin70-C0.1 | 9.0836 | 1.6226 | 0.94599 (0.94605) |
| skinmu-C0.1 | 5.1446 | 2.5623 | 1.05962 (1.05968) |
| f70-C0.04 | 4.1052 | 1.0134 | 0.47231 (0.47232) |

- **These are thermalisation diagnostics.** Optical thermalisation lies at τ_es 1.7–2.3 for the C = 1 columns and 4–9 for the reduced ones.
- **Three different depths.** Thermalisation is distinct from last scattering (τ_ν = 1, near τ_es ≈ 0.9–1 at these wavelengths). It is also distinct from the angle-dependent contribution to the escaping light, and from the geometrical E surface (τ_es = 1). SCIENCE-01-14 §5 reports all of them, for the fixed-temperature and the energy-balanced columns.

### 2. The energy defect survives refinement

- **The refined flux.** Simpson in ln ν over 0.001–500 kT_eff (200 and 400 intervals), depth subgrids of 900 and 1,800 points, and 8, 10 and 16 angles agree within 4e−5 F0.
- **Against /13.** The /13 values are higher by 0.0005–0.0013 F0.
- **At this radius:**
  - free-free skin70-C0.1 is 5.4% low and skinmu-C0.1 6.0% high;
  - the C = 1 columns are 36–39% high, and f70-C0.04 is 53% low.
- **The 33% skin70 deficit** belongs to the grey-opacity control, not to the free-free continuum.
- **Single annulus only.** These are single-annulus values. The /13 source tables (33 radii) show the defect varying across radii (SCIENCE-01-13 §4).

### 3. The /13 tail bound used the wrong denominator

- **What /13 did.** It divided the omitted Planck tail at T_max by σT_max⁴.
- **The correct bound** relative to F0 = σT_eff⁴ is π∫B_ν(T_max)dν beyond each grid edge, divided by F0 (in LTE I_ν ≤ B_ν(T_max)). For the /13 grid (0.02–40 kT_eff) it is uninformative: up to 56 F0 above the grid for the C = 1 columns, because T_max is the 145 kK midplane. The lower tail is ≤ 2.2e−6.
- **The defensible statement is the direct comparison:**
  - the wide grid reproduces F_bol to 4e−5;
  - its own Planck-tail bounds are below 3e−10;
  - the /13 grid errs by ≤ 0.0013 F0.
- **The 10–12,000 nm source-table window** (the shape diagnostic and film tables) holds 99.85–99.93% of the refined flux for the C = 1 columns and ≥ 99.999% for the reduced ones.

### 4. The film interpretation is withdrawn

- **What /13 measured.** With the skin70-C0.1 solved source, E/P − 1 moved:

  | Measure | Prescribed | Solved |
  | --- | ---: | ---: |
  | Frame mean | 4.628% | 4.313% |
  | Integrated ratio | 4.752% | 4.921% |
  | Last frame, raw | 16.531% | 13.063% |
  | Last frame, masked | — | 12.829% |

- **These are measured changes for the tested variants.** The /13 reading as a ±3.5-point uncertainty bound is **withdrawn**.
- **P is a comparison geometry.** E/P alone does not measure E's accuracy against V.
- **V/E.** The /12 film-wide V/E values apply only to the prescribed source.
  - The /13 selected rays cannot establish even the direction of the full change in V/E.
  - A smaller absolute no-hit V contribution does not determine its ratio to E.
- **The mixed-edge light fraction** (/12 clarification 2) is kept separate from a bound on light occulted behind that edge; it is not such a bound.
- **Only the corrected wide-g outputs are cited.** The `*-g4` first pass is superseded.
