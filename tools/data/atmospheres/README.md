# Stellar-atmosphere library (derived)

`library.npz`: ln(F_λ / πB_λ(T_eff)) for three luminosity classes (dwarf, giant, supergiant) on 81 temperatures (2,000–50,000 K) at 1,092 wavelengths (90 nm–10 µm). Built by `tools/light02_atmospheres.py build`; the original files are not redistributed here.

- **3,500–50,000 K:** ATLAS9-ODFNEW, solar abundance: Castelli & Kurucz 2004 ([astro-ph/0405087](https://arxiv.org/abs/astro-ph/0405087)), in the STScI distribution `ck04models/ckp00` (76 files).
- **2,000–3,400 K:** PHOENIX, solar abundance (Allard et al.), in the STScI distribution `phoenix/phoenixm00` (5 files: 2000, 2400, 2800, 3200, 3400 K), averaged onto the ATLAS9 wavelengths.
- **Retrieved** 2026-12-11 from `https://archive.stsci.edu/hlsps/reference-atlases/cdbs/grid/`. The distribution states no licence; the authors ask for citation.
- **Surface gravity** follows temperature along each class (`cosmic_engine/atmospheres.py`, LOGG), clipped to the gravities each grid has.
