# SCIENCE-01/11 aligned-blending tracer and commands

`atmosphere11.cpp` extends the /10 tracer ([../science10/atmosphere10.cpp](../science10/atmosphere10.cpp), unchanged). Without `vblend=` it
reproduces /10 bit for bit (test). See [docs/SCIENCE-01-11.md](../../docs/SCIENCE-01-11.md).

| Option | Meaning |
| --- | --- |
| `vblend=0` | 1: between model rows, blend τ0 g and τ0 k of the two rows at a fixed offset from each row's own depth-one height (s_j = s − face(r)/H(r) + face_j/H_j), then divide by the interpolated τ0, so τ_es = 1 exactly on the interpolated E face. Rows without a face blend at fixed s. |

The profile tables come from `tools/science11_structure.py` (relaxation solutions with an added force fraction, `tools/science11_support.py`),
in the /10 VPRF format with a configurable height range (`--xmax`, default 14 H).

## Commands (repository root, project virtual environment, `OMP_NUM_THREADS=14`)

```sh
cmd /c tools\science11\build.bat
python tools/science11_clarifications.py
python tools/science11_structure.py invert renders/refinements/SCIENCE-01/11/structure
python tools/science11_structure.py forward renders/refinements/SCIENCE-01/11/structure
python tools/science11_structure.py validate renders/refinements/SCIENCE-01/11/structure
bash tools/science11/tables.sh renders/refinements/SCIENCE-01/11/cpu            # the traced tables, the row-matched skin law, the matched Gaussian
python tools/science11_checks.py esurface renders/refinements/SCIENCE-01/11/checks/esurface.json NAME[@aligned]=M.dat:M.vprof ...
bash tools/science11/grid-screen.sh renders/refinements/SCIENCE-01/11/cpu       # N = 384 screen at the key states
bash tools/science11/grid.sh renders/refinements/SCIENCE-01/11/cpu              # 21 states, N = 768, paired with f0b; 41 states for f70, skm70
bash tools/science11/grid-conv.sh renders/refinements/SCIENCE-01/11/cpu         # numerics; then SETS=n1536 THIN_CASES=" " alone
python tools/science11_analysis.py renders/refinements/SCIENCE-01/11/cpu/surveys renders/refinements/SCIENCE-01/11/cpu/models renders/refinements/SCIENCE-01/11/tables renders/refinements/SCIENCE-01/11/cpu/conv
python tools/science11_tables.py renders/refinements/SCIENCE-01/11/tables/tables11.md
python tools/science11_probes.py renders/refinements/SCIENCE-01/11/cpu renders/refinements/SCIENCE-01/11/cpu/probes
python tools/science11_finecheck.py renders/refinements/SCIENCE-01/11/cpu 3
python tools/science11_maps.py bake renders/refinements/SCIENCE-01/11/maps base 14rg horizon 1.25rg last   # likewise f0b, f70, skm70, hg70
python tools/science11_maps.py pack renders/refinements/SCIENCE-01/11/maps 14rg horizon 1.25rg last
python -I tools/science08/replay08.py --repo . --data renders/refinements/SCIENCE-01/11/maps/data --out renders/refinements/SCIENCE-01/11/display
python tools/science11_display.py RUN_DIR renders/refinements/SCIENCE-01/10/display/science08-20261220-181255 renders/refinements/SCIENCE-01/11/maps renders/refinements/SCIENCE-01/11/analysis 1.25rg
python tools/science11_coverage.py RUN_DIR renders/refinements/SCIENCE-01/11/maps renders/refinements/SCIENCE-01/11/analysis/coverage11.json
python tools/science11_bundle.py
```
