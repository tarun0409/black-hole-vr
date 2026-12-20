# SCIENCE-01/09 edge-control tracer and commands

`atmosphere09.cpp` extends the /08 tracer ([../science08/atmosphere08.cpp](../science08/atmosphere08.cpp), unchanged). With the default
settings it reproduces /08 exactly: all 44 per-ray fields are bit-identical. See [docs/SCIENCE-01-09.md](../../docs/SCIENCE-01-09.md).

Optional `key=value` arguments after the 16 /08 arguments:

| Option | Meaning |
| --- | --- |
| `rin=6 rout=200` | the support of E and V; a displaced sharp edge keeps the /08 wall rules. The plane P keeps 6..200 (the common denominator). |
| `pad=1` | factor on the angular search window; the gas still ends at the profile cutoff |
| `iwall=0` | 1: entering through the cylinder ρ = rin at τ_v ≥ 1 is an opaque black wall, as the /08 rule does at rout. A control for the sharp inner displacements; a no-op on the baseline, whose inner column starts below τ = 1. |
| `srcin=0 srcout=0` | source disabled, opacity kept, for rin ≤ ρ < rin + srcin and rout − srcout < ρ ≤ rout; an E hit there is unlit |
| `bins=PATH` | rays mode: per ray, float32 attenuated V (CIE Y) in 49 radial bins split at the bin edges, then the part emitted before the E hit |

The `rays` and `probe` records add 20 fields from an ordered scan of the whole orbit. The scan is independent of the search window and of
the depth cap. For each edge (inner and outer) it records:
- the number of geometric crossings, of crossings inside the slab |z|/r ≤ 0.103, and of crossings inside the gas;
- for the first slab crossing: |z|, direction, image order, foreground transmission and τ_v.

It also records the number of midplane crossings inside the support, the transmission at the first of them, and the sums of the two bin
arrays.

Edge tables, including the tapers, the paired sharp displacements and the refined radial table, come from `tools/science09_edges.py`.

## Commands (repository root, project virtual environment, `OMP_NUM_THREADS=14`)

```sh
cmd /c tools\science09\build.bat
python tools/science09_corrections.py renders/refinements/SCIENCE-01/08/cpu/surveys renders/refinements/SCIENCE-01/09/corrections/corrections08.json
python tools/science09_edges.py describe renders/refinements/SCIENCE-01/09/cpu/models/edges.json 0.05,0.25,1 1,5,20
python tools/science09_edges.py refine renders/refinements/SCIENCE-01/09/cpu/models/refined.dat
bash tools/science09/grid.sh renders/refinements/SCIENCE-01/09/cpu/surveys          # baselines, tapers, displacements, source-off, tails
bash tools/science09/grid-extra.sh renders/refinements/SCIENCE-01/09/cpu/extra      # outer zero-width limit, 41-state check
bash tools/science09/grid-conv.sh renders/refinements/SCIENCE-01/09/cpu/conv renders/refinements/SCIENCE-01/09/cpu/models
bash tools/science09/grid-iwall.sh renders/refinements/SCIENCE-01/09/cpu/iwall      # sharp inner displacements with a black inner wall
python tools/science09_summary.py renders/refinements/SCIENCE-01/09/cpu/surveys renders/refinements/SCIENCE-01/09/cpu/conv renders/refinements/SCIENCE-01/09/cpu/extra renders/refinements/SCIENCE-01/09/cpu/iwall renders/refinements/SCIENCE-01/09/tables
python tools/science09_probes.py renders/refinements/SCIENCE-01/09/cpu/pairs/base renders/refinements/SCIENCE-01/09/cpu/probes
python tools/science09_maps.py bake renders/refinements/SCIENCE-01/09/maps base      # likewise ti0.25 ti1 to1 to5 to20 tio1-20
python tools/science09_maps.py pack renders/refinements/SCIENCE-01/09/maps
python tools/science09_maps.py validate renders/refinements/SCIENCE-01/09/maps renders/refinements/SCIENCE-01/08/maps
python -I tools/science08/replay08.py --repo . --data renders/refinements/SCIENCE-01/09/maps/data --out renders/refinements/SCIENCE-01/09/display
python tools/science09_display.py RUN_DIR renders/refinements/SCIENCE-01/08/display/science08-20261220-022314 renders/refinements/SCIENCE-01/09/maps renders/refinements/SCIENCE-01/09/analysis
python tools/science09_tables.py renders/refinements/SCIENCE-01/09/tables renders/refinements/SCIENCE-01/09/analysis > renders/refinements/SCIENCE-01/09/analysis/report-tables.md
python tools/science09_bundle.py
```

`replay08.py` is the /08 runner, unchanged. It takes the kinds, pairs, states and layers from the /09 manifest.
