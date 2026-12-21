# SCIENCE-01/12 column-consistent tracer and commands

`atmosphere12.cpp` extends the /11 tracer ([../science11/atmosphere11.cpp](../science11/atmosphere11.cpp), unchanged). Without `vblend=2` it
reproduces /11 bit for bit (test). See [docs/SCIENCE-01-12.md](../../docs/SCIENCE-01-12.md).

| Option | Meaning |
| --- | --- |
| `vblend=2` | between model rows, map s = \|z\|/H monotonically to each row with the midplane and the depth-one height anchored (C1 smoothstep shift below the face, linear fallback where it would not be monotone, a pure shift above); k is multiplied by the mapping derivative; τ0 g and τ0 k blended with the row weights. g(0) = 1, k = −dg/ds and τ_es(E) = 1 exactly. `vblend=1` (/11) is kept as a control. |

## Commands (repository root, project virtual environment, `OMP_NUM_THREADS=14`)

```sh
cmd /c tools\science12\build.bat
python tools/science12_clarifications.py
python tools/science12_interp.py probe renders/refinements/SCIENCE-01/12/interp/probes.json CASE=MODEL.dat:MODEL.vprof:SPEC ...   # f0, f70, skm70, f70-in40w20
python tools/science12_column.py check renders/refinements/SCIENCE-01/12/column
bash tools/science12/tables.sh renders/refinements/SCIENCE-01/12/cpu
python tools/science12_path.py renders/refinements/SCIENCE-01/12/path/path_C1.json NAME=MODEL.dat:MODEL.vprof ...
bash tools/science12/grid-screen.sh renders/refinements/SCIENCE-01/12/cpu
bash tools/science12/grid.sh renders/refinements/SCIENCE-01/12/cpu
CONV_CASES="f70-C0.1 skin70-C0.1" bash tools/science12/grid-conv.sh renders/refinements/SCIENCE-01/12/cpu
python tools/science12_analysis.py renders/refinements/SCIENCE-01/12/cpu/surveys renders/refinements/SCIENCE-01/12/tables renders/refinements/SCIENCE-01/12/cpu/conv
python tools/science12_tables.py renders/refinements/SCIENCE-01/12/tables/tables12.md
python tools/science12_maps.py bake renders/refinements/SCIENCE-01/12/maps base 14rg horizon 1.25rg last   # likewise f70c1, skinc1, f70cr, skincr, skinmu
python tools/science12_maps.py pack renders/refinements/SCIENCE-01/12/maps 14rg horizon 1.25rg last
python -I tools/science08/replay08.py --repo . --data renders/refinements/SCIENCE-01/12/maps/data --out renders/refinements/SCIENCE-01/12/display
python tools/science12_display.py RUN_DIR renders/refinements/SCIENCE-01/11/display/science08-20261221-002725 renders/refinements/SCIENCE-01/12/maps renders/refinements/SCIENCE-01/12/analysis 1.25rg
python tools/science12_coverage.py RUN_DIR renders/refinements/SCIENCE-01/12/maps renders/refinements/SCIENCE-01/12/analysis/coverage12.json
python tools/science12_bundle.py
```
