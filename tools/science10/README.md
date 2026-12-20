# SCIENCE-01/10 tabulated-profile tracer and commands

`atmosphere10.cpp` extends the /09 tracer ([../science09/atmosphere09.cpp](../science09/atmosphere09.cpp), unchanged). Without `vprof=` it
reproduces /09 bit for bit (test). See [docs/SCIENCE-01-10.md](../../docs/SCIENCE-01-10.md).

| Option | Meaning |
| --- | --- |
| `vprof=PATH` | per model row, the vertical shapes g(x) = τ_v/τ0 and k(x) = −dg/dx on x = z/H, and the chord curvature, from `tools/science10_structure.py table`. Blended linearly between rows at fixed x. The depth-one faces come from the matching model table. Requires p = 2, unmatched. |
| `vsplit=0` | 1: split segments at the phase midpoint while \|ln(k_r/k_l)\| > `vdl` (0.5) or \|Δx\|√κ > `vdx` (0.25), up to `vmaxd` (12) levels: resolves the thin skin of a supported profile |

## Commands (repository root, project virtual environment, `OMP_NUM_THREADS=14`)

```sh
cmd /c tools\science10\build.bat
python tools/science10_corrections.py
python tools/science10_structure.py check renders/refinements/SCIENCE-01/10/structure
python tools/science10_structure.py table renders/refinements/SCIENCE-01/10/cpu/models solved     # also: gauss --gauss, quad --heating quadratic,
#   rel --gravity rel, fb-out150w10 --outer 150,10, fb-out150w40 --outer 150,40, fb-in10 --inner 10,10,
#   solved-refined --model renders/refinements/SCIENCE-01/09/cpu/models/refined.dat
python tools/science10_structure.py rmsgauss renders/refinements/SCIENCE-01/10/cpu/models rmsg renders/refinements/SCIENCE-01/10/cpu/models/solved.json
bash tools/science10/grid.sh renders/refinements/SCIENCE-01/10/cpu
bash tools/science10/grid-conv.sh renders/refinements/SCIENCE-01/10/cpu
python tools/science10_analysis.py renders/refinements/SCIENCE-01/10/cpu/surveys renders/refinements/SCIENCE-01/10/cpu/conv renders/refinements/SCIENCE-01/10/tables
python tools/science10_probes.py renders/refinements/SCIENCE-01/10/cpu renders/refinements/SCIENCE-01/10/cpu/probes
python tools/science10_maps.py bake renders/refinements/SCIENCE-01/10/maps base opening-300rg 14rg horizon 1.25rg last   # likewise solved, rmsg
python tools/science10_maps.py validate renders/refinements/SCIENCE-01/10/maps last
python tools/science10_maps.py pack renders/refinements/SCIENCE-01/10/maps opening-300rg 14rg horizon 1.25rg last
python -I tools/science08/replay08.py --repo . --data renders/refinements/SCIENCE-01/10/maps/data --out renders/refinements/SCIENCE-01/10/display
python tools/science10_display.py RUN_DIR renders/refinements/SCIENCE-01/09/display/science08-20261220-142411 renders/refinements/SCIENCE-01/10/maps renders/refinements/SCIENCE-01/10/analysis 1.25rg
python tools/science10_bundle.py
```
