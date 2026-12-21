# SCIENCE-01/13 source-spectrum tools and commands

/13 asks whether the prescribed film source (a blackbody at T_eff with the 2.06 linear limb law) predicts the light that leaves the solved
atmospheres. It solves a finite scattering atmosphere with Kramers or free-free absorption and electron scattering (Feautrier), tabulates the
emergent angular spectra, and re-weights the stored film rays by the ratio of solved to prescribed band intensity. Production, presets, shaders and
defaults are unchanged. See [docs/SCIENCE-01-13.md](../../docs/SCIENCE-01-13.md).

`atmosphere13.cpp` extends the /12 tracer ([../science12/atmosphere12.cpp](../science12/atmosphere12.cpp), unchanged). Without `mapx=1` it
reproduces /12 bit for bit (test).

| Option | Meaning |
| --- | --- |
| `mapx=1` | in map mode, append six floats per pixel: the plane and E hit's A = Y(gT) and B = A mu components and the hit radius, so the source can be replaced after tracing |

| Tool | Purpose |
| --- | --- |
| `science13_atmos.py` | structures (from /11 and /12), opacities, the Feautrier solver, formal integral, flux and heating moments |
| `science13_transfer.py` | effective depths, benchmarks, the reviewer table at 14.149 r_g, angular spectra and energy residuals |
| `science13_source.py` | emergent-intensity and band tables at 33 radii (and 6 held radii) per structure |
| `science13_film.py` | re-weights the per-ray film integrals with the band ratio (raw, shape and masked variants) |
| `science13_vray.py`, `science13_vrays.py` | spectral V on selected rays (spectral source, free-free and electron extinction, g^3 I(nu/g)) |
| `science13_analysis.py` | film estimators and the held-radius interpolation check |
| `science13_maps.py`, `science13_display.py` | display maps with the solved spectra and the RTX display analysis |
| `science13_clarifications.py` | the /12 review values |

## Commands (repository root, project virtual environment; single-threaded BLAS when jobs run in parallel)

```sh
cmd /c tools\science13\build.bat
python tools/science13_clarifications.py
SCI13_NSTRUCT=3000 python tools/science13_transfer.py depths renders/refinements/SCIENCE-01/13/depths
python tools/science13_transfer.py bench renders/refinements/SCIENCE-01/13/transfer
SCI13_NSTRUCT=3000 python tools/science13_transfer.py spectra renders/refinements/SCIENCE-01/13/transfer
SCI13_NSTRUCT=3000 python tools/science13_source.py tables renders/refinements/SCIENCE-01/13/source CASE     # none-C1 f70-C1 skin70-C0.1 skinmu-C0.1
python tools/science13_source.py bands renders/refinements/SCIENCE-01/13/source CASE
bash tools/science13/film.sh renders/refinements/SCIENCE-01/13/cpu   # N = 384 screen and the 21-state film at N = 768 with saved rays
bash tools/science13/skinmu-refine.sh renders/refinements/SCIENCE-01/13/cpu/refine   # skinmu-C0.1 refinement (/12 clarification)
python tools/science13_analysis.py film renders/refinements/SCIENCE-01/13/tables renders/refinements/SCIENCE-01/13/cpu/film skin70-C0.1 skinmu-C0.1 none-C1
python tools/science13_analysis.py held renders/refinements/SCIENCE-01/13/tables
python tools/science13_vrays.py renders/refinements/SCIENCE-01/13/cpu renders/refinements/SCIENCE-01/13/vrays/CASE CASE
python tools/science13_maps.py bake renders/refinements/SCIENCE-01/13/maps VARIANT opening-300rg horizon 1.25rg last   # base f70 skin skinmu
python tools/science13_maps.py pack renders/refinements/SCIENCE-01/13/maps opening-300rg horizon 1.25rg last
python -I tools/science08/replay08.py --repo . --data renders/refinements/SCIENCE-01/13/maps/data --out renders/refinements/SCIENCE-01/13/display
python tools/science13_display.py RUN_DIR renders/refinements/SCIENCE-01/12/display/science08-20261221-114947 renders/refinements/SCIENCE-01/13/maps renders/refinements/SCIENCE-01/13/analysis
python tools/science13_bundle.py
```
