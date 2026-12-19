# SCIENCE-01/07 two-basis tracer and commands

The /06 tracer ([../science06/atmosphere.cpp](../science06/atmosphere.cpp), unchanged) extended in `atmosphere07.cpp` to carry two
source basis integrals for the plane, the vertical-electron-depth-one surface and the distributed volume. Any linear limb slope b is then
(A + b B)/(1 + 2b/3). See [docs/SCIENCE-01-07.md](../../docs/SCIENCE-01-07.md).

| File | Role |
| --- | --- |
| `atmosphere07.cpp` | Tracer. Modes: `rays` (float64 per-ray records), `map` (21 float32 per ray: A and B XYZ for each model, then three coverages), `probe` (CSV). Arguments: `model.dat MODE N steps_per_pi log_step ff_factor ffmode slopeD offset`. `ffmode` 0 is the /06 coupling (free-free in extinction and source depth); 1 is extinction only. `slopeD` is the direct-evaluation slope; at 2.06 it reproduces /06. `offset` in [0, 1) is the angular node position (0.5 = /06 midpoint); a negative value gives stratified jitter with seed −offset. |
| `atmosphere07_win.cpp`, `build.bat` | MSVC build with binary stdout → `build/atm07.exe` |
| `grid.sh` | the convergence grid (`bash tools/science07/grid.sh OUT_DIR`) |
| `check_identity.py` | /07 probe CSV against a /06 probe CSV: direct 2.06 and basis reconstruction |
| `../science07_survey.py` | runs `rays` per state and reduces to JSON (basis sums, absolute differences, residual changes, Milne-law plane and surface, where the effect lies, sample concentration) |
| `../science07_film.py` | playback-frame estimators over the 27,000 frames |
| `../science07_converge.py`, `../science07_summary.py` | convergence tables and headline tables |
| `../science07_probes.py` | basis vs tracer direct vs independent reference at slopes 0, 0.8, 1.5, 2.06; free-free variants; the 120-ray subsets |
| `../science07_milne.py` | Feautrier solution of the conservative Milne problem (isotropic and Thomson) → `tools/data/science07/milne.csv` |
| `../science07_maps.py` | one two-basis map trace per display state; slope maps in the /06 prepared-map format; validation against /06 |
| `../science07_display.py` | cross-slope display analysis of two unchanged `replay06.py` runs; compact lossless evidence |

## Commands (repository root, project virtual environment, `OMP_NUM_THREADS=14`)

```sh
cmd /c tools\science07\build.bat
bash tools/science07/grid.sh renders/refinements/SCIENCE-01/07/cpu/surveys
python tools/science07_converge.py renders/refinements/SCIENCE-01/07/cpu/surveys renders/refinements/SCIENCE-01/07/cpu/converge.json
python tools/science07_milne.py renders/refinements/SCIENCE-01/07/cpu/milne/milne.json
python tools/science07_probes.py renders/refinements/SCIENCE-01/07/cpu/probes
python tools/science07_summary.py renders/refinements/SCIENCE-01/07/cpu renders/refinements/SCIENCE-01/07/cpu/summary07.json
python tools/science07_maps.py bake renders/refinements/SCIENCE-01/07/maps
python tools/science07_maps.py slope renders/refinements/SCIENCE-01/07/maps 2.06
python tools/science07_maps.py slope renders/refinements/SCIENCE-01/07/maps 1.5
python tools/science07_maps.py validate renders/refinements/SCIENCE-01/07/maps renders/refinements/SCIENCE-01/06/maps
```

**Display (RTX 3050, nothing else on the GPU).** For each slope, copy `tools/science06/replay06.py` unchanged into
`renders/refinements/SCIENCE-01/07/display/slope-B/`, with `data/` the slope's maps, then:

```sh
python -I renders/refinements/SCIENCE-01/07/display/slope-B/replay06.py --repo . --check-maps
python -I renders/refinements/SCIENCE-01/07/display/slope-B/replay06.py --repo .
python tools/science07_display.py RUN_1.5 RUN_2.06 RUN_06 renders/refinements/SCIENCE-01/07/maps renders/refinements/SCIENCE-01/07/analysis
```
