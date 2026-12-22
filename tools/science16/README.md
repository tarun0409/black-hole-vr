# SCIENCE-01/16 ionisation and bound-free opacity: tools and commands

/16 asks whether recombination, and then hydrogen photoionisation, change the light seen during the fall, on the fixed /12 density columns with the /15 energy balance. Production, presets, shaders and defaults are unchanged. See [docs/SCIENCE-01-16.md](../../docs/SCIENCE-01-16.md).

**Models:** A fully ionised, free-free (as /15); B hydrogen and helium ionisation balance; C = B + H I bound-free; D = C + He I and He II bound-free; N = D + H⁻.

| Tool | Purpose |
| --- | --- |
| `science16_ion.py` | populations, partition functions with occupation probabilities, cross-sections, opacities and derivatives, frequency cells with faces on the edges |
| `science16_column.py` | the coupled Newton solver for radiation and temperature with changing electrons |
| `science16_solve.py` | cached states (hash of sources, inputs and options), every check, refinements, starting states, stability |
| `science16_atomcheck.py`, `science16_scale.py` | atomic checks; the pre-solve scale table |
| `science16_limits.py` | size of the omitted metal and non-LTE physics: estimates, and matched solves with changed opacity |
| `science16_lines.py` | estimate of the hydrogen lines on the solved columns |
| `science16_source.py` | source and opacity tables (44 + 6 radii) |
| `science16_vray.py` | V along a curved ray with the solved electron density and total extinction |
| `science16_film.py` | film light by radius, paired V draws, dark directions, numerical error of V |
| `science16_tables.py` | numerical acceptance, credible coverage, film tables |
| `science16_observer.py` | band integrals at the actual Doppler factor and angle on fine wavelength steps |
| `science16_maps.py`, `science16_display.py` | matched display maps and the RTX analysis |
| `science16_plots.py` | figures and compact profiles |
| `science16_clarifications.py`, `science16_bundle.py`, `science16/reconstruct.py` | /15 review figures, review bundle, standalone reconstruction |

## Commands (repository root, project virtual environment; one BLAS thread per job when jobs run in parallel; B = renders/refinements/SCIENCE-01/16)

```sh
python tools/science16_atomcheck.py ; python tools/science16_scale.py
python tools/science16_solve.py solve B/checks CASE LAW MODELS R         # e.g. skin70-C0.1 uniform ABCD 14.149450944479696
python tools/science16_solve.py refine B/refine CASE MODEL R VARIANT ; python tools/science16_solve.py starts B/starts CASE MODEL R
python tools/science16_solve.py stability B/stability CASE MODEL R [LAW]
python tools/science16_limits.py estimate B/limits ; python tools/science16_limits.py test B/limits CASE R TEST [LAW]
python tools/science16_lines.py bands B/lines CASE LAW MODEL R[,R]
python tools/science16_source.py piece CASE R LAW-MODEL[,LAW-MODEL] ; python tools/science16_source.py assemble CASE LAW-MODEL
python tools/science16_film.py eval B/cpu CASE TAGS ; python tools/science16_film.py eval B/cpu41 CASE TAGS 41
python tools/science16_tables.py coverage B/tables ; python tools/science16_tables.py film B/tables ; python tools/science16_tables.py film B/tables cpu41
python tools/science16_tables.py held B/held CASE MODEL R                 # table ratio against a direct solve at a radius outside the table
python tools/science16_source.py fine CASE uniform-C R[,R] ; python tools/science16_film.py eval B/fine CASE uniform-C,uniform-Cfine ; python tools/science16_tables.py fine B/fine
python tools/science16_tables.py scan B/tables                              # invalid or spiky table cells, in and outside the wavelengths the film uses
python tools/science16_film.py vsample B/cpu CASE STATE REP N TAGS ; python tools/science16_film.py vsum B/cpu
python tools/science16_film.py dark B/cpu CASE STATE N TAGS ; python tools/science16_film.py vcheck B/cpu CASE STATE N TAGS
python tools/science16_maps.py composite CASE LO HI ; python tools/science16_maps.py bake B/maps VARIANT STATES ; python tools/science16_maps.py pack B/maps STATES
python -I tools/science08/replay08.py --repo . --data B/maps/data --out B/display ; python tools/science16_display.py RUN_DIR RUN15_DIR B/maps B/analysis
python tools/science16_plots.py profiles B/profiles CASE LAW R ; python tools/science16_plots.py figures B/profiles B/tables B/figures
python tools/science16_clarifications.py main B/clarifications ; python tools/science16_bundle.py
```
