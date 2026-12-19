# SCIENCE-01/08 variant tracer and commands

The /07 tracer ([../science07/atmosphere07.cpp](../science07/atmosphere07.cpp), unchanged) extended in `atmosphere08.cpp`. It adds:
- controlled vertical-structure and rotation variants;
- per-ray diagnostics of where the volume's excess over the depth-one surface comes from;
- the diagnostic hybrid: the surface on rays that hit it, the volume elsewhere.

With the default settings it reproduces /07. See [docs/SCIENCE-01-08.md](../../docs/SCIENCE-01-08.md).

| Argument | Meaning |
| --- | --- |
| `model.dat MODE N steps_per_pi log_step ff ffmode slopeD offset` | as /07 (`MODE` rays, map or probe) |
| `p` | density ∝ exp(−(h/a)^p), with a = H √(Γ(1/p)/Γ(3/p)) (same one-sided column and RMS height); 2 = the /06 Gaussian |
| `matched` | 1: choose a per radius so that τ_v = 1 at the Gaussian depth-one height (undefined where τ0 < 1: RMS a kept, row flagged) |
| `eps` | omitted vertical depth that sets the height cutoff for p ≠ 2 (the Gaussian keeps s = 9) |
| `lengthMode` | 0 coordinate height z; 1 proper vertical length l on the Schwarzschild slice at fixed cylindrical ρ |
| `rotMode eta` | 0 Ω = ρ^(−3/2); 1 r^(−3/2); 2 constant specific angular momentum on vertical lines; 3 bounded shear Ω = ρ^(−3/2)(1 + η min(h/h1, 3)²) |
| `diag` | 1: per-ray diagnostics (missed-root search between nodes) in rays and probe modes |

The `rays` records have 44 float64 fields: the /07 fields, then
- V before the surface hit;
- the minimum h/H, the greatest τ_v and the minimum (|z| − face)/H;
- the light-weighted ρ, and V by crossing window;
- entry and exit through the inner and outer cylinders;
- thin-row, missed-root, termination and depth-cap flags;
- the light-weighted shear, the line-of-sight depth and τ moment;
- the hybrid.

`map` writes 16 float32 per ray: P, E, V and hybrid XYZ, then the four coverages.

## Commands (repository root, project virtual environment, `OMP_NUM_THREADS=14`)

```sh
cmd /c tools\science08\build.bat
bash tools/science08/grid.sh renders/refinements/SCIENCE-01/08/cpu/surveys        # first pass
bash tools/science08/grid-fix.sh renders/refinements/SCIENCE-01/08/cpu/surveys    # non-Gaussian rerun after the curvature fix
python tools/science08_survey.py combo tools/data/science06/radii.txt 768 1024 0.0125 --p 1.5 --length 1 --rot 3 --eta -0.05 --out renders/refinements/SCIENCE-01/08/cpu/surveys
python tools/science08_summary.py renders/refinements/SCIENCE-01/08/cpu/surveys renders/refinements/SCIENCE-01/08/cpu/summary08.json
python tools/science08_probes.py renders/refinements/SCIENCE-01/08/cpu/surveys renders/refinements/SCIENCE-01/08/cpu/probes
python tools/science08_maps.py bake renders/refinements/SCIENCE-01/08/maps base      # likewise p15, p3, p15m; and base f26995 ... for neighbouring frames
python tools/science08_maps.py pack renders/refinements/SCIENCE-01/08/maps
python tools/science08_maps.py validate renders/refinements/SCIENCE-01/08/maps renders/refinements/SCIENCE-01/07/maps/slope-2.06/data
python -I tools/science08/replay08.py --repo . --data renders/refinements/SCIENCE-01/08/maps/data --out renders/refinements/SCIENCE-01/08/display --check-maps
python -I tools/science08/replay08.py --repo . --data renders/refinements/SCIENCE-01/08/maps/data --out renders/refinements/SCIENCE-01/08/display
python tools/science08_display.py RUN_DIR RUN07_206_DIR renders/refinements/SCIENCE-01/08/maps renders/refinements/SCIENCE-01/08/analysis
```

`replay08.py` is `tools/science06/replay06.py` with the kinds, pairs, states and layer files taken from the map manifest. The
presentation is unchanged.
