# SCIENCE-01/14 thermal-balance tools and commands

/14 asks whether the /13 free-free + electron-scattering continuum, on the fixed /12 density columns, can radiate the prescribed one-sided
flux F0 under the original uniform heating q0 = F0/m0, where that law fails, and what the energy-balanced spectra do to the film. Production,
presets, shaders and defaults are unchanged. See [docs/SCIENCE-01-14.md](../../docs/SCIENCE-01-14.md).

| Tool | Purpose |
| --- | --- |
| `science14_balance.py` | the analytic emissivity A rho T^1/2, the bound T >= (q/(A rho))^2, the heating laws (uniform reference; rho and ramp controls), the feasibility scan over all radii |
| `science14_rt.py` | the thermal-balance solver (Feautrier transfer, Newton local and Unsold-Lucy flux correction; the frequency grid sized by the column's own bound) |
| `science14_solve.py` | benchmark-radius runs with refinements, second guess, top boundary, forces, depth markers; the 8-40 r_g extension |
| `science14_source.py` | the energy-balanced source tables in the /13 format (33 + 6 radii, both controls) |
| `science14_film.py` | trace the 21 playback states once, re-weight with any table set, range events, restricted domain, stratified V sample |
| `science14_maps.py` | display maps: prescribed, /13 fixed-T and both controls on one trace per state |
| `science14_analysis.py` | spectra at the benchmark radius; film estimators |
| `science14_checks.py` | transition scale, direct solves at sampled rays, denser radial grid, flat slab, omitted Compton exchange, display peaks |
| `science14_display.py`, `science14_bundle.py`, `science14/reconstruct.py` | RTX analysis, review bundle, standalone reconstruction |
| `science14_clarifications.py` | the /13 review values |

## Commands (repository root, project virtual environment; one BLAS thread per job when jobs run in parallel)

```sh
python tools/science14_clarifications.py
SCI13_NSTRUCT=3000 python tools/science14_balance.py scan renders/refinements/SCIENCE-01/14/feasibility CASE          # five structures
SCI13_NSTRUCT=3000 python tools/science14_solve.py bench renders/refinements/SCIENCE-01/14/balance/CASE CASE
SCI13_NSTRUCT=3000 python tools/science14_solve.py radii renders/refinements/SCIENCE-01/14/balance 8 10 20 30 40 -- CASE
SCI13_NSTRUCT=3000 python tools/science14_source.py tables renders/refinements/SCIENCE-01/14/source LAW CASE          # LAW rho, ramp; four structures
python tools/science14_source.py bands renders/refinements/SCIENCE-01/14/source LAW CASE
SCI13_NSTRUCT=3000 python tools/science14_analysis.py spectra renders/refinements/SCIENCE-01/14/tables
python tools/science14_film.py trace renders/refinements/SCIENCE-01/14/cpu CASE                                       # skin70-C0.1 skinmu-C0.1 none-C1
python tools/science14_film.py eval renders/refinements/SCIENCE-01/14/cpu renders/refinements/SCIENCE-01/14/source/LAW LAW skin70-C0.1 skinmu-C0.1 none-C1
python tools/science14_film.py eval renders/refinements/SCIENCE-01/14/cpu renders/refinements/SCIENCE-01/13/source t13 skin70-C0.1 skinmu-C0.1 none-C1
python tools/science14_film.py trace renders/refinements/SCIENCE-01/14/cpu41 skin70-C0.1 tools/data/science06/dense.txt   # 41 states; also skinmu-C0.1; then eval as above
python tools/science14_film.py vsample renders/refinements/SCIENCE-01/14/cpu renders/refinements/SCIENCE-01/14/source/LAW LAW CASE STATE 50 4 1414   # last, 1.25rg
python tools/science14_checks.py merge LAW skin70-C0.1 skinmu-C0.1 none-C1      # then eval with source/LAW-merged as LAW-merged
python tools/science14_checks.py slab LAW skin70-C0.1 skinmu-C0.1 none-C1
SCI13_NSTRUCT=3000 python tools/science14_checks.py scale renders/refinements/SCIENCE-01/14/checks CASE rho3e5 rho rho3e6 ramp0.003 ramp ramp0.03
SCI13_NSTRUCT=3000 python tools/science14_checks.py direct renders/refinements/SCIENCE-01/14/checks skin70-C0.1 LAW STATE 0 1
SCI13_NSTRUCT=3000 python tools/science14_checks.py exchange renders/refinements/SCIENCE-01/14/checks CASE rho ramp
python tools/science14_analysis.py feasibility renders/refinements/SCIENCE-01/14/tables
python tools/science14_analysis.py film renders/refinements/SCIENCE-01/14/tables t13 rho ramp rho-merged ramp-merged
python tools/science14_maps.py bake renders/refinements/SCIENCE-01/14/maps VARIANT opening-300rg horizon 1.25rg last      # base, skin, skinmu
python tools/science14_maps.py pack renders/refinements/SCIENCE-01/14/maps opening-300rg horizon 1.25rg last
python -I tools/science08/replay08.py --repo . --data renders/refinements/SCIENCE-01/14/maps/data --out renders/refinements/SCIENCE-01/14/display
python tools/science14_display.py RUN_DIR RUN13_DIR renders/refinements/SCIENCE-01/14/maps renders/refinements/SCIENCE-01/14/analysis
python tools/science14_bundle.py
```
