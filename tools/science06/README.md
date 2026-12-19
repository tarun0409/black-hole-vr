# SCIENCE-01/06 tracer and supplied scripts

Stationary Schwarzschild transfer through a prescribed Gaussian electron-scattering atmosphere, compared with the thin plane and the
vertical-electron-depth-one surface on the same rays. See [docs/SCIENCE-01-06.md](../../docs/SCIENCE-01-06.md).

| File | Origin | Role |
| --- | --- | --- |
| `atmosphere.cpp` | supplied, unchanged | the tracer (C++17, OpenMP): `survey`, `map` and `probe` modes |
| `atmosphere_win.cpp` | new | Windows wrapper: binary stdout, so map rasters are not newline-translated; includes `atmosphere.cpp` |
| `build.bat` | new | MSVC build to `build/atm.exe` (finds Visual Studio through vswhere) |
| `inputs.py`, `height-model.json` | supplied, unchanged | regenerate `tools/data/science06/model.dat` from the /04 thickness table and `cosmic_engine.spectral` |
| `survey.sh`, `summary.py`, `maps.py`, `probes.py` | supplied, unchanged | Linux reproduction references (`probes.py` needs SciPy, not installed here) |
| `replay06.py` | supplied, unchanged | the RTX display runner; reads `data/` beside it and writes `science06-<time>/` and its ZIP beside it |
| `make_probes.py`, `targeted.py`, `cmp800.py`, `limb_sens.py` | new | the ray samples and comparisons of the audit |
| `../science06_reference.py` | new | independent NumPy single-ray reference |
| `../science06_maps.py` | new | rebuild the prepared maps with the tracer and compare |
| `../science06_analysis.py` | new | lossless RGB16 read-back, recomputed and regional display metrics, matched views |

## Commands (repository root, project virtual environment)

```bat
tools\science06\build.bat
```

Surveys (the supplied runs; `fine` is new). From `tools/science06` with the model table and lists in `tools/data/science06`:

```sh
export OMP_NUM_THREADS=14
build/atm.exe ../data/science06/model.dat survey 384 1024 .04 0 < ../data/science06/probes.txt > coarse.csv   # likewise medium .02, small .01, tiny .005
build/atm.exe ../data/science06/model.dat survey 384 2048 .01 0 < ../data/science06/probes.txt > orbit.csv
build/atm.exe ../data/science06/model.dat survey 768 1024 .0125 0 < ../data/science06/radii.txt > main.csv
build/atm.exe ../data/science06/model.dat survey 512 1024 .02 0 < ../data/science06/radii.txt > low.csv
build/atm.exe ../data/science06/model.dat survey 512 1024 .02 1 < ../data/science06/radii.txt > absorption.csv
build/atm.exe ../data/science06/model.dat survey 512 1024 .02 0 < ../data/science06/dense.txt > dense.csv
build/atm.exe ../data/science06/model.dat survey 1024 1024 .01 0 < ../data/science06/radii.txt > fine.csv
```

`summary.py REPO_ROOT` reads `results/*.csv` relative to the working directory (copy the CSVs and the supplied `probes.csv` there).

Probes: `atm.exe model.dat probe 4 1024 DS 0 < list.txt`, one `R alpha psi` per line. The reference:
`python tools/science06_reference.py probes LIST.txt TRACER.csv OUT.csv`.

Display (RTX 3050, nothing else on the GPU): put the five prepared maps and `manifest.json` in `tools/science06/data/`, then

```sh
python -I tools/science06/replay06.py --repo . --check-maps
python -I tools/science06/replay06.py --repo .
python tools/science06_analysis.py tools/science06/science06-<time> tools/science06/data renders/refinements/SCIENCE-01/06/analysis
python tools/science06_maps.py tools/science06/build/atm.exe tools/science06/data renders/refinements/SCIENCE-01/06/maps-rebuilt
```

The recorded run used the runner from the extracted handoff folder; its output is kept in `renders/refinements/SCIENCE-01/06/display/`.
