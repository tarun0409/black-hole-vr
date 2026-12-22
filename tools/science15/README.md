# SCIENCE-01/15 Compton-coupled atmospheres: tools and commands

/15 asks whether the original uniform heating gives a finite, converged atmosphere on the fixed /12 density columns once photons exchange energy with electrons, and
whether the heating law still changes the film. Production, presets, shaders and defaults are unchanged. See [docs/SCIENCE-01-15.md](../../docs/SCIENCE-01-15.md).

| Tool | Purpose |
| --- | --- |
| `science15_compton.py` | the conservative exchange operator and the Newton solver for radiation and temperature at every depth |
| `science15_solve.py` | cached states (hash of sources, inputs and options), the checks of every returned state, refinements, the exchange on the /14 field |
| `science15_lambda.py` | coupling strength 0 against /14, uniform heating as the coupling goes to 0, continuation from the ramp control |
| `science15_source.py` | source tables (33 + 6 radii, three heating laws) in the /13 format |
| `science15_vray.py`, `science15_vsample.py` | V on a path refined by optical depth; the /14 draws re-integrated; sampler and support tests |
| `science15_film.py` | film re-weighting on the /14 traced rays, supported domain, paired V draws, film estimators |
| `science15_checks.py` | direct solves at sampled film hits, withheld radii, flat slab, spectral shape |
| `science15_maps.py`, `science15_display.py` | matched display maps and the RTX analysis |
| `science15_clarifications.py`, `science15_bundle.py`, `science15/reconstruct.py` | /14 review figures, review bundle, standalone reconstruction |

## Commands (repository root, project virtual environment; one BLAS thread per job when jobs run in parallel; B = renders/refinements/SCIENCE-01/15)

```sh
python tools/science15_vsample.py redo B/v14 CASE STATE REP             # none-C1 skin70-C0.1 skinmu-C0.1; last 1.25rg; 0-3
python tools/science15_vsample.py tables B/v14 CASE STATE              # the prescribed source through the table reader
python tools/science15_vsample.py population B/v14 CASE last ; python tools/science15_vsample.py support B/v14 CASE STATE
python tools/science15_solve.py oldfield B/oldfield CASE
python tools/science15_solve.py solve B/bench 1 14.149450944479696 uniform,rho,ramp CASE     # five structures
python tools/science15_solve.py refine B/refine CASE LAW [VARIANT]
python tools/science15_lambda.py zero B/lambda CASE ; python tools/science15_lambda.py scan B/lambda CASE
python tools/science15_source.py piece CASE R                           # resumes from cached states
python tools/science15_source.py assemble CASE
python tools/science15_solve.py solve B/screen 1 R uniform,rho,ramp CASE  # f70-C1, f70-C0.04 at 8-40 r_g
python tools/science15_checks.py held B/checks ; python tools/science15_checks.py slab LAW CASE ... ; python tools/science15_checks.py shape B/checks CASE
python tools/science15_checks.py direct B/checks CASE LAW STATE 0 1 ; python tools/science15_checks.py inner B/checks CASE LAW
python tools/science15_checks.py merge CASE uniform ; python tools/science15_checks.py radial B/checks CASE last REP
python tools/science15_film.py eval B/cpu LAW CASE ... ; python tools/science15_film.py eval41 B/cpu41 LAW CASE ...
python tools/science15_film.py domain B/tables CASE ... ; python tools/science15_film.py tables B/tables
python tools/science15_film.py vsample B/cpu CASE STATE REP 60 ; python tools/science15_film.py vsum B/cpu
python tools/science15_clarifications.py
python tools/science15_maps.py bake B/maps VARIANT opening-300rg horizon 1.25rg last ; python tools/science15_maps.py pack B/maps opening-300rg horizon 1.25rg last
python -I tools/science08/replay08.py --repo . --data B/maps/data --out B/display
python tools/science15_display.py RUN_DIR RUN14_DIR B/maps B/analysis
python tools/science15_bundle.py
```
