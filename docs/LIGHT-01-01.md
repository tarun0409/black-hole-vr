# LIGHT-01 / 01 — Relativistic spectral transport and radiometric foundations

**Status:** accepted (2026-12-11), with the errata below. Branch `light-01-iteration-01` from `a358706` (SKY-01/03, accepted). Production is unchanged: the interactive default, D09, S0, sky01, sky02 and sky02g render bit-identically. Everything new is behind experimental options (`sky_model=sky02s|sky02gs`, `disk_spectral=D1|D2|D3`, `scene_f32`, `spectral_g_cap`, `legacy_g_cap`, `disk_g_mode`).

**I4 acceptance (recorded separately).** SKY-01/03 is accepted and I4 is complete within its scope. The mandatory I10 stellar work is recorded in [snapshots.md](../snapshots.md) and requirements.md (4,096 against 65,536 stars: up to 137 codes and 162,382 pixels above 4 codes at the photon sphere). It is unchanged by this iteration, and its failing cases are preserved.

Artifacts: `renders/refinements/LIGHT-01/01/` (one folder per study); review bundle `independent-review.zip`.

## Errata (added by LIGHT-01/02)

| Where | Was | Correct |
| --- | --- | --- |
| §12, luminosity of 10⁹ M☉ at 3% | 3 × 10³⁹ W (10⁴⁷ erg/s) | 3.77 × 10³⁸ W (3.77 × 10⁴⁵ erg/s). Prose only: the scenario data and T_max were right. |
| §12, scope | "Every" thin disk is blue-white; 1% of Eddington as the thin-disk limit | True of the models tested (6–18 r_g, zero torque, 10–10¹⁰ M☉, 1–100% of Eddington). The transition depends on viscosity, roughly α². |
| §8, §10, stars cooler than the table | 14 stars below 2,000 K called negligible | Negligible at rest, not when shifted: normalised at V, they supplied 7% of the resolved starlight at g = 2, and made it up to 10× too bright at g = 8. Fixed by physical temperature floors. |
| §13, filament contrast | 0.90 (D0) to 0.69 (D2) | That mask included sky and edges. On disk pixels alone: 0.49 to 0.16. |
| §14, centre-ray g on third-order pixels | ≤ 1.3% | Based on four fully covered pixels. With partly covered pixels: 5–8% at p90, up to 18%, for one sample per pixel. |

## Summary

| Question | Answer |
| --- | --- |
| Are the renderer's frequency shifts right? | Yes. An independent four-momentum trace (Painlevé–Gullstrand, float64) agrees with the renderer's sky and disk g to about 1e-10 at every image order, from 60 r_g to the film end, through the horizon. |
| Is the RGB approximation adequate? | No. Against the physically shifted spectrum it is wrong by factors from 0.03 to 10⁴, depending on temperature and g (a G2V star at g = 0.38: 90× too bright; a 2,000 K star at g ≈ 7: the visible flux rises 22,900×, the approximation gives at most 64×). |
| Does the g = 4 cap matter? | Yes, inside the horizon. There, 99% of lensed star images and all of the disk's second and third orders have g > 4; the film reaches g = 8.2 (sky) and 8.2 (third-order disk). |
| HDR | No clipping occurs in any measured state. The production half-float path has an explicit clip flag. A float32 path costs about 225 MiB at 8K and no measurable time. The spectral candidate has more headroom than the legacy path (4.9× against 2.9× at the minimum). |
| Spectral representation | The source table (T, A_V, g) holds p99 0.38% and a maximum of 1.2% in luminance, Δu'v' ≤ 0.002, at 6.5 MiB. Compact temperature bins fail in dusty fields because of the extinction spread along the line of sight, not the temperature mix, so the population is tabulated per direction instead (exact mixture, ≤ 1.1% in g interpolation). |
| What colour is the disk physically? | Blue-white, for every optically thick thin disk at 6–18 r_g around a black hole of any mass (x, y ≈ 0.24–0.27). The golden palette is artistic. |
| Recommended scenario | A supermassive black hole, about 10⁹ M☉ at 3% of Eddington (T_max ≈ 29,000 K), with an optically thick Page–Thorne disk and D2 emission. Proposed for review, not adopted. |

## 1. Existing implementation audit (section 4)

**Where the frequency shift happens** (`cosmic_engine/shaders/black_hole.frag`):

| Path | g | Applied to | Notes |
| --- | --- | --- | --- |
| Sky, infalling observer (all lensing modes, footprints, graded samples, orbit-table samples) | `1 / energy`, energy = 1 + √(2/r) cos α (`infall_energy`, schwarzschild.glsl), α from the outward radial at the observer | The whole composited sky of the sample (stars, explicit set, mean map, diffuse, galaxy) after integration over the sample's footprint | One g per sample, which is exact for the sky: g depends only on the observer-frame direction. |
| Thin-disk crossing, infalling observer | `1 / emitted_frequency`, emitted_frequency = γ(E/√(1 − 2/r) + v L/r (t̂·v̂)), v = 1/√(r − 2), L = r_o sin α | The crossing's emitted RGB (after line-emission's per-part averaging) | One g per crossing, from the centre ray of the (sub-)sample. The orbit-table path presents table crossings to the same code, so the convention is shared. |
| Plasma disk (not production) | the same formula per cell | each cell, before compositing | `plasma_shifted_cell` (capped at 4) under DISK_EXPERIMENT 5 |
| Static or free camera (`infalling` false) | none | — | Exterior previews only; the film is always infalling. |

**The RGB approximation** (`shifted_light`): g is capped at 4; the tint is 2^([−0.65, −0.15, 0.65]·clamp(log₂ g, −2, 2)), and the light is multiplied by g³. The cap and tint clamp bound the colour change to ±2 octaves. g³ is the specific-intensity factor at a fixed frequency, applied to band-integrated RGB.

**Conventions.**
- Units: M = 1, with r_g = 0.8 scene units in the straight-ray scene.
- Photon: the reversed (past-directed) ray is integrated, with the Binet equation u'' = 3u² − u in the orbital plane spanned by the radial and the view direction.
- Observer: the raindrop observer, falling from rest at infinity. E and L are the photon's Killing energy and angular momentum per unit observed frequency.
- Emitter: Keplerian circular, u^t = 1/√(1 − 3/r), prograde about `disk_normal`.
- Disk: a thin plane with soft edges. Coverage is the opacity (grey, opaque), and crossings are composited front to back with transmission.

**Intensity multipliers.**
- Disk: `disk_luminosity · 4 · flux(r) · modulation`, where flux(r) is the Newtonian zero-torque profile r⁻³(1 − √(6/r)), normalised.
- Palette: amber35 for D09, with chromaticity set at fixed emitted Y by a temperature-like index flux^0.25 · m^0.25.
- Sky: the catalogue's linear-sRGB fluxes (blackbody through the analytic CMF fit and a power-law extinction, Y ≈ V), times the presentation scale and the sky02g gain.

**Clamping and storage.**
- Scene radiance: `min(exposure · light, 60000)` into an RGBA16F target. This is a second clamp, below the format's 65,504, and it was silent.
- Accumulation is float32, and the display copies the accumulation back into the half-float scene target before bloom.
- Exposure: 2^(−0.5) for D09.

**Lens magnification and PSF.** Star kernels are flux-normalised Gaussians whose source-plane width is the observer-plane PSF mapped by the lens stretch, so a point source keeps its image size and carries μF. μ is the observer-frame Jacobian of the launch angles, so aberration is included.

**Higher orders.** Each plane crossing is composited in order. The graded and orbit-table paths reproduce the same crossing code per sub-sample.

**Shared conventions.** The same g conventions hold in ordinary rays, lens-aware footprints, graded samples, orbit-table crossings and both sky integrations: all use `energy` and the crossing formula above. The one difference is where g is evaluated: the centre ray of each (sub-)sample (section 14).

**Control.** The approximation is preserved bit-exactly (`sky02g`, D0, the legacy cap). `legacy_g_cap` removes the cap for the cap study only.

## 2. Scientific derivations and references (section 5)

**Transport.**
- **Invariance.** I_ν/ν³ is invariant along a ray in vacuum (Liouville's theorem for photons). Sources: Lindquist 1966, *Ann. Phys.* 37, 487; Misner, Thorne & Wheeler 1973 §22.6; Rybicki & Lightman 1979 §4.9.
- **Frequency ratio.** g = ν_obs/ν_em = (p·u_obs)/(p·u_em). Hence I_ν,obs(ν) = g³ I_ν,em(ν/g) and I_λ,obs(λ) = g⁵ I_λ,em(gλ), using I_λ = I_ν c/λ² and λ_em = gλ_obs. The bolometric radiance transforms as g⁴.
- **Blackbody.** g³ B_ν(ν/g; T) = B_ν(ν; gT): the shifted spectrum is a blackbody at gT, and multiplying by g³ again would be an error.
- **Point sources.** F_ν,obs(ν) = μ g³ F_ν,em(ν/g), with μ = dΩ_obs/dΩ_src the observer-frame Jacobian.
- **Extended sources.** Radiance transforms as above, and flux is its integral over the observer's solid angle.
- **References for the transport.** Only the citations for Lindquist, DNGR and Skylight were checked online this iteration. The others are standard literature cited from established knowledge; the equations used are stated here and verified numerically in §3 and §6, so nothing rests on the citation alone.
  - James, von Tunzelmann, Franklin & Thorne 2015, *Class. Quantum Grav.* 32, 065001 (DNGR: ray bundles, I_ν/ν³, the camera near the hole).
  - Pelle, Reula, Carrasco & Bederian 2022, *MNRAS* (Skylight, doi:10.1093/mnras/stac1857; the brief's attribution was checked and corrected): backward camera integration, conserved quantities as a check.
  - Younsi, Wu & Fuerst 2012, *A&A* 545, A13 (covariant GR radiative transfer).
  - Cunningham 1975, *ApJ* 202, 788, and Luminet 1979, *A&A* 75, 228 (g of disk images, the transfer function, the asymmetric image).

**Thin disks.**
- **Models.** Shakura & Sunyaev 1973, *A&A* 24, 337; Novikov & Thorne 1973 (Les Houches); Page & Thorne 1974, *ApJ* 191, 499.
- **Flux.** F(r) = −Ṁ/(4π√−g) Ω,r/(E − ΩL)² ∫_{r_in}^{r} (E − ΩL) L,r dr, with Schwarzschild circular-orbit E, L and Ω, and √−g = r.
- **Efficiency.** 1 − E(6) = 0.0572 (Thorne 1974, *ApJ* 191, 507).
- **Colour correction.** f_col ≈ 1.7 for X-ray binaries (Shimura & Takahara 1995, *ApJ* 445, 780); AGN disks need f_col about 1–2.4, depending on temperature (Done et al. 2012, *MNRAS* 420, 1848).
- **Regimes.** Below about 1% of Eddington the flow becomes an ADAF (Narayan & Yi 1995). Near and above Eddington it becomes a slim disk (Abramowicz et al. 1988).
- **Observed black holes.** The EHT images (2019 *ApJL* 875 L1; 2022 *ApJL* 930 L12) are optically thin synchrotron emission at 1.3 mm from low-accretion flows. That is a different emission regime from an optically thick thermal disk, so they are not a colour reference here.

**Photometry, extinction and colour.**
- **Extinction.**
  - Cardelli, Clayton & Mathis 1989, *ApJ* 345, 245 and O'Donnell 1994, *ApJ* 422, 158, with R_V = 3.1. Checked: A_B/A_V = 1.32, A_K/A_V = 0.114.
  - Fitzpatrick 1999, *PASP* 111, 63, as the alternative law.
- **Bandpasses and spectra.**
  - Bessell 1990, *PASP* 102, 1181 (UBV bandpasses); the V filter is approximated in §7, not tabulated.
  - The Pickles 1998 *PASP* 110, 863 stellar library: 11 spectra, 115–2500 nm, downloaded with the owner's approval and kept untracked.
- **Colour.**
  - The CIE 1931 2° colour-matching functions: the official CIE dataset, CIE 018:2019 Table 6, doi:10.25039/CIE.DS.xvudnb9b, CC BY-SA 4.0, md5-verified, in `tools/data/cie/`.
  - IEC 61966-2-1 (sRGB/D65 matrix).
  - Wyman, Sloan & Shirley 2013, *JCGT* 2(2) (the legacy analytic fit).

**Established and chosen.**
- **Established:** the transport (g³, g⁵, g⁴, the gT identity), g from four-momenta, the Keplerian emitter, μ as a Jacobian, CIE colorimetry and the sRGB matrix.
- **Model choices:**
  - blackbody sources;
  - the extinction law and R_V;
  - the effective distant-source treatment of the background;
  - V ≈ Y;
  - the disk's T scale (the scenario);
  - the Page–Thorne profile with a zero-torque inner edge;
  - grey opacity;
  - D1, D2 or D3;
  - the presentation constants (sky gain, disk scale, exposure).

## 3. Independent frequency-shift validation (section 6)

Tool `tools/light01_geodesic.py` + `tools/light01_frequency.py validate` (`frequency/validation.json`). The reference traces the full photon four-momentum with Hamilton's equations in 3D Cartesian Painlevé–Gullstrand coordinates (regular across the horizon), backward from the observer, with p future-directed. It shares no code with the renderer's Binet integrator. g is computed covariantly at each disk-plane crossing as 1/(−p·u_em).

| Case | Result |
| --- | --- |
| Flat spacetime, observer and emitter at rest | g = 1 exactly |
| Special relativity: moving observer at v = 0.3, 0.9, 0.99 (Doppler and aberration against the closed forms) | 3e-15 |
| Static Schwarzschild observers at r = 60, 14, 6, 3, 2.2: sky g = 1/√(1 − 2/r_o), static emitter g = √(1 − 2/r_e)/√(1 − 2/r_o) for every direction | ≤ 3e-15 |
| Raindrop observer, sky: the renderer's 1/(1 + √(2/r) cos α) against the traced 1/E, at 60, 14, 8, 5, 3.03, 2.001, 1.999, 1, 0.75 | ≤ 4e-15 |
| Keplerian disk, the renderer's crossing formula against the covariant g at the same crossing: direct and higher orders, photon sphere, horizon ± 0.001, interior, film end | ≤ 1.4e-10 (every order present: 1–3) |
| The renderer's integrator (float64 port of the accurate RK4 Binet path) against the trace: crossing radius | 1e-7 r_g at 14 r_g; 2e-6 at the photon sphere; 8e-5 (direct) and 3e-4 (second order) at 1 r_g. Escape and capture agree on every ray. |
| Horizon crossing (r = 2 ± 1e-6, the same directions) | sky g jump 1.4e-6, escape set unchanged, disk g jump 7e-4 (the step in r over the derivative) |

**What this establishes.** The renderer's g conventions are correct in every path, and the frequency transformation is not the problem. The problems are what g is applied to (RGB rather than spectra) and the cap.

**Interior subtlety.** For the infalling observer inside the horizon, some directions have E ≤ 0, or impact parameter b > √27 with E > 0. Those rays trace back into the past horizon and do not come from the exterior. The renderer shows them black (E ≤ 0) or excludes them through its escape test. The reference reproduces this classification: its PG coordinates become singular on those rays and they are stopped, with no artefacts kept.

**Disk velocity model.** Circular Keplerian orbits are used only on the accepted annulus, 6–18 r_g. They are stable for r ≥ 6 and exist for r > 3. The soft inner edge evaluates down to r ≈ 5.4, where the formula is finite but describes a plunging region approximately (the region is not emitting in Page–Thorne: T(6) = 0).

## 4. Actual frequency distributions (section 7)

Tool `tools/light01_frequency.py distribution`. Ten film states use the film clock's exact radii (60, 29.9, 13.9, 7.9, 4.9, 3.03, 2.01, 1.74, 0.99, 0.75). Each traces 115,200 equirectangular directions. The weights:

| Class | Weighting |
| --- | --- |
| Diffuse sky | solid angle |
| Bolometric | g⁴ |
| Star images | the source solid angle mapped to each pixel (the lens Jacobian) times the catalogue's star density |
| Galaxy | the galaxy's source region |
| Disk | the first opaque crossing of each order |

Outputs: `frequency/distribution/distribution.json` and maps (`<state>-sky-g.png`, `<state>-disk-orderN-g.png`).

| State | Sky (solid angle) | Star images, flux-weighted | Galaxy | Disk order 1 | Order 2 | Order 3 |
| --- | --- | --- | --- | --- | --- | --- |
| 60 r_g | 0.85–1.22 | 0.85–1.22 | 1.18 | 0.61–1.59 | 0.95–1.24 | — |
| 14 r_g | 0.72–1.58 | 0.72–1.58 | 1.42 | 0.76–2.05 | 0.85–1.65 | 1.13–1.55 |
| photon sphere 3.03 | 0.55–2.98 | 0.55–2.94 | 2.12–2.68 | 0.53–2.54 | 1.59–3.06 | 1.93–2.91 |
| horizon 2.01 | 0.50–3.86 | 0.50–3.77 | 2.47–3.33 | 0.46–2.88 | 2.05–3.91 | 2.09–3.71 |
| 1.74 | 0.48–4.26 | 0.48–4.12 (71% > 4) | 2.63 | 0.45–3.04 | 2.24–4.25 (12% > 4) | 2.92–4.00 |
| 0.99 | 0.41–6.51 | 0.41–6.10 (99% > 4) | 3.48–5.12 (27% > 4) | 0.40–3.91 | 3.43–6.42 (94% > 4) | 3.89–6.40 |
| film end 0.75 | 0.38–8.21 | 0.38–7.43 (99% > 4) | 4.06–6.21 (all > 4) | 0.38–4.51 (66% of bolometric radiance > 4) | 4.20–7.97 (all) | 4.59–8.18 (all) |

The "> 4" fractions are the share affected by the production cap. Order 4 and higher appears only as a sliver at the horizon (g 3.32–3.39) at this grid density.

**Findings.**
- The sky's range reproduces SKY-01/03's 0.38–8.2. SKY-01/03's 4–5% of solid angle above the cap understated the cap's effect.
- Inside the horizon the lens compresses almost the whole sky behind the observer into the ring near the critical curve. There, 99% of star images, weighted by count or by flux, have g > 4.
- The disk's higher orders exceed 4 everywhere at the film end, up to g = 8.18. The sky's range therefore does not bound the disk's (the direct image's minimum, 0.38, matches the sky's), and the higher orders are the most blueshifted light in the film.
- Worst-case samples are recorded per state (`worst_sky_pixel`).

## 5. HDR clipping and memory (section 8)

**Changes (experimental, production unchanged).**
- `SCENE_F32` / `scene_f32=True` allocates an RGBA32F scene target and stores the exposed radiance without the shader's 60,000 clamp.
- `scene_scale` multiplies the stored value and is reversed exactly in the float32 accumulation (option C).
- In the half-float path, alpha now carries an explicit clipping flag, 1 + (any component > 60,000). It accumulates with the samples, so a frame's alpha minus one is the fraction of its samples that were clamped. Production frames are unchanged in RGB.

**Measurement.** Tool `tools/light01_hdr.py`, summary `tools/light01_hdr_summary.py` (`hdr/analysis.json`). The renders are 7680 × 3840, one sample, so the stored value is visible, with the forward view and the economical lensing. Peak VRAM is the increase over idle, sampled with nvidia-smi. GL_RENDERER: NVIDIA GeForce RTX 3050 4GB Laptop GPU.

| State | Legacy f16 max (headroom) | Legacy uncapped f32 | Spectral candidate f32 (sky02gs + D2) | Clip flags (all configurations) |
| --- | --- | --- | --- | --- |
| 14 r_g | 1,276 (51×) | 1,276 | 549 (119×) | 0 |
| photon sphere | 6,368 (10.3×) | 6,369 | 1,217 (54×) | 0 |
| horizon | 11,472 (5.7×) | 11,476 | 3,355 (19.5×) | 0 |
| 1.74 r_g | 12,984 (5.0×) | 12,989 | 3,161 (20.7×) | 0 |
| 0.99 r_g | 22,400 (2.9×) | 28,647 (2.3×) | 13,069 (5.0×) | 0 |
| film end | 17,216 (3.8×) | 36,858 (1.8×) | 13,372 (4.9×) | 0 |

**Results.**
- **Counts.** No configuration produces a value above 60,000, a clip flag or a non-finite value at any state.
- **Precision.** The half-float stores are within 0.09% of float32 (p50 0.035%). The scaled half-float (1/16) is identical in relative precision, with 16× more headroom and a dark-end absolute error of 1e-6 scene units.
- **Memory.** float32 costs +225 MiB (1,581 against 1,356 MiB for the renderer at 8K). The spectral tables add 74 MiB.
- **Time.** The one-sample frame time is unchanged within measurement noise (0.52–0.67 s at 8K).
- **Negative components.** Out-of-gamut values occur in the spectral path: up to 48,238 pixels of 29.5 M at the photon sphere, all small. Half float flushes most of them to zero; float32 keeps them.

**Not covered by this measurement.**
- **Accumulated frames.** A frame accumulates samples (2×2 × 4–16), so its maximum is no higher than the samples' maximum. The relevant quantity is therefore per sample, which is what this measures.
- **The worst point source.** It is analytic. The brightest catalogue star magnified 7× at g³ = 64 would exceed the half-float range in the legacy path (0.73×, SKY-01/03). In the spectral path it is bounded by the source table: the hottest stars brighten only as g^1.1 in the visible, while the coolest, faintest ones brighten most.
- **The bloom chain** keeps half-float buffers (presentation; a consequence for I6, §15).

**Recommendation.** Use the float32 scene target for the spectral path. It is cheap, removes the silent clamp as a failure mode, and keeps the explicit flag on the half-float path for the accepted control. Scaling (option C) works but adds a convention for no benefit at these headrooms.

## 6. Independent CPU spectral reference (section 9)

**Module.** `cosmic_engine/spectral.py`, float64, dense quadrature, no tables.

**Contents.**
- Planck spectra in ν (W m⁻² sr⁻¹ Hz⁻¹) and in λ (per nm), kept as separate densities.
- The transport operators `shift_nu` (g³ I(ν/g)) and `shift_lam` (g⁵ I(gλ)).
- CIE 1931 integration with trapezoid weights on 360–830 nm.
- XYZ→sRGB, extinction (CCM/O'Donnell and the legacy power law), and the `source_xyz` and `legacy_shift` controls.

| Check (tests/test_light01.py) | Result |
| --- | --- |
| g³ B_ν(ν/g; T) = B_ν(ν; gT) and g⁵ B_λ(gλ; T) = B_λ(λ; gT) | 1e-12 (2e-16 in practice) |
| Frequency-space and wavelength-space densities: I_λ = I_ν c/λ² | 1e-10 |
| Bolometric ∫ shifted = g⁴ ∫ emitted (1e10–1e18 Hz); ∫ B = σT⁴/π | 1e-13; 1.4e-9 |
| Visible band does not scale as g⁴ | Y(6000 K, g = 2)/Y(g = 1) = 6.2, not 16 |
| Quadrature: 1, 2 and 5 nm against 0.1 nm over 1,000 K–1e6 K | ΔY ≤ 7e-5, Δu'v' ≤ 3e-6 (10 nm: Δu'v' 1e-4) |

**Quantities kept distinct.**
- **Absolute radiance.** Blackbody surface radiance in W m⁻² sr⁻¹ (luminance in cd m⁻²; the disk models).
- **Normalised shape.** `source_xyz(normalise="y0")`, per unit rest Y: the stars, explicit set, galaxy and populations.
- **Band integrals.** Y against bolometric.
- **Point-source flux.** μ × shape × rest flux.
- **Magnification.** μ is the geometry's, and is not changed by the spectra (§16).
- **Photometric normalisation.** Fixed once, at g = 1, in the source frame.

## 7. Colour science (section 10)

`tools/light01_spectra.py colour` (`spectra/colour.json`).

- **The legacy analytic fit against the official table.** For blackbodies of 4,000 K–1e6 K the luminance agrees within 0.1% and Δu'v' ≤ 0.0005. At 2,000 K the error is 0.3% (0.003); at 1,000 K, 0.9% (0.018). The fit is adequate for continua, which is why the catalogue colours were reasonable.
- **Spectral lines.** The fit's ȳ at Hα (656.3 nm) is 5% high, x̄ at 700 nm is half the table's value, and z̄ at 400 nm is 15% low. The fit is not adequate for line emission; the table is used throughout the new path.
- **White point and gamut.** Linear sRGB with D65 primaries and no chromatic adaptation. A 6,500 K blackbody is near white.
  - Blackbodies below about 1,900 K are outside the sRGB gamut: their blue component is negative, down to −0.09 Y.
  - The hot limit (Rayleigh–Jeans) has chromaticity x, y = 0.240, 0.234. It is inside the gamut but far bluer than D65.
- **Negative components.** The spectral tables keep negative RGB components through accumulation. Clamping each blackbody's RGB before accumulating would change its luminance by up to 0.65% and its chromaticity by up to Δu'v' 0.010 (the reddest stars). Gamut mapping is left to the display, which is not changed in this iteration.
- **Storage.** Scene-linear HDR in float32 (§5). The display transform is applied only after physical accumulation: the accepted cinematic tone curve and bloom are used unchanged for every comparison. The diagnostic maps (log luminance, chromaticity at unit luminance, ratio) are labelled as diagnostics.

## 8. Individual stellar spectra (section 11)

`tools/light01_spectra.py stars` (`spectra/stars.json`), with 11 Pickles (1998) spectra (O5 V to M3 III and F0 I). Each is normalised to the same rest-frame Y as a blackbody at the type's temperature, then both are shifted.

| Type | g = 0.38 | 0.5 | 0.7 | 1.5 | 2 | 4 | 8.2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Y(blackbody)/Y(atmosphere): O5 V | 6.2 | 1.6 | 0.89 | 1.06 | 1.03 | 1.23 | 1.15 |
| A2 V | 1.27 | 2.1 | 1.06 | 1.21 | 1.20 | 1.61 | 1.65 |
| G2 V | 5.5 | 2.2 | 1.20 | 1.02 | 0.97 | 0.92 | 0.96 |
| K0 III | 145 | 4.6 | 1.57 | 1.07 | 1.02 | 0.90 | 1.02 |
| M3 V | 8e4 | 6.8 | 1.31 | 0.50 | 0.44 | 0.45 | 0.52 |

The g ≥ 4 columns of the cool types are partly outside Pickles' 2.5 µm coverage, where a blackbody tail is matched.

- **Where atmospheres matter.** Atmospheres change the shifted stars by less than about 25% and Δu'v' ≤ 0.02 for g of about 0.7–2 (A stars up to 60%, from the Balmer jump; M stars about 2× from molecular bands). At g ≤ 0.5 the observed visible light is the emitted ultraviolet: blackbodies over-predict cool stars' ultraviolet by factors of 4–10⁵, and atmospheres become necessary.
- **What the film sees there.** In the film that region is the rear sky inside the horizon (g < 0.5 on about 20–25% of the solid angle at the end). There the population's visible light is dominated by hot stars, whose blackbody errors are smaller (B1 V: 1.2×).
- **Recommendation.** Keep blackbodies for now. In the next iteration, replace them in the source table by atmosphere templates interpolated in T_eff: the table's shape is unchanged and the cost is identical, and the effect on the rear sky can be measured. Do not adopt a more complex atmosphere model without that measurement.
- **The V ≈ Y normalisation.** Against a Johnson-V-like Gaussian bandpass (551 nm, FWHM 88 nm; an approximation, not the tabulated filter), V/Y varies from 0.905 (2,500 K) to 1.044 (50,000 K), normalised at 5,800 K. The catalogue's "V" is therefore effectively a photopic magnitude, with a colour term of ±5–10%. LIGHT-01/01 defines the normalisation band explicitly as CIE ȳ. The rest-frame luminance is preserved exactly (the existing normalisation, as the comparison reference), and the shifted spectrum is never renormalised.
- **The legacy approximation against the physical shift.** For blackbodies, legacy/physical luminance is:

  | Type | Range | Worst case |
  | --- | --- | --- |
  | O5 V | 0.33–12 | — |
  | G2 V | 0.43–91 | — |
  | M3 V | 0.03–10⁴ | — |

  Chromaticity errors reach Δu'v' 0.05–0.11. The approximation's hue rotation is not a substitute for a shifted spectrum.
- **Catalogue coverage.** 14 of 1,071,376 stars are cooler than the table's 2,000 K floor and are clamped. None exceed 60,000 K or A_V = 8.

## 9. Extinction and reddening (section 12)

`spectra/extinction.json`.

- **The two laws.** At 440–830 nm, CCM/O'Donnell and the legacy power law differ by about 3%, and rest-frame colours by Δu'v' ≤ 0.005. They diverge where the shifts reach:
  - **Ultraviolet** (g = 0.38 observes 137–315 nm emitted): the power law over-extinguishes by 1.4–2.1× in A_λ, so a reddened star is 0.06–0.7× as bright as with CCM.
  - **Infrared** (g = 8.2 observes 3–6.8 µm emitted): the power law gives about 2× CCM's A_λ, so the source is 0.85–0.97× as bright.
- **Coverage needed.** The film's g range requires the source spectra and extinction from 137 nm to 6.8 µm. CCM covers 100 nm–3.3 µm. Beyond 3.3 µm its x^1.61 law is extrapolated: A_λ/A_V = 0.054 at 3.5 µm and 0.018 at 6.8 µm, the same order as measured mid-infrared curves (about 0.04–0.05), and documented as an extrapolation.
- **Order.** Extinction is applied in the emitted frame, before the shift. Applying it as a g = 1 factor afterwards misjudges a 5,800 K star with A_V = 3 at g = 4 by a factor of 11.
- **No double extinction.** The legacy RGB records are not reused for colour in the spectral path. Their luminance is the rest normalisation, and T_eff and A_V enter the table.
- **Records: T_eff and A_V packed in the existing fourth channel.** Option (b) from SKY-01/02: q_A·4096 + q_T, an exact integer below 2²⁴ in float32. It costs no memory and no texture unit. Precision is 0.08% in T and 0.002 mag in A_V. The record layout and the explicit set's records are unchanged, and the forward mapping can carry the same two numbers. Option (a), an R16F texture, would cost 2.1 MiB and one unit with no accuracy benefit.
- **Galaxy foreground extinction.** Per source, through the same table (A_V = 0.66 and 0.73).
- **Assumption.** The background, its extinction and the galaxy's foreground dust are an effective distant-source spectrum. This is not a distributed relativistic dust-transfer model.

## 10. Diffuse population spectra (section 13)

`tools/light01_spectra.py diffuse` (`spectra/diffuse.json`).

**Method.** The reference is the full twelve-type mixture along each line of sight: each type's temperature spread (7 Hermite nodes), every distance shell's extinction (160 shells to 30 kpc), and the generator's faint-tail weighting for the unresolved part (V > 11).

**Fields.**
- the galactic centre and anticentre;
- both poles;
- a dust lane at l = 30°;
- a low-extinction field (l = 90°, b = 20°);
- a high-extinction field (l = 10°, b = 0.5°);
- an intermediate field (l = 300°, b = 5°).

Two catalogue seeds (7 and 11) are used.

**Candidates.** Each candidate record holds the unreddened luminance weight per temperature bin, the bin's luminance-weighted temperature, and an effective A_V matched to the bin's rest-frame luminance, so every record reproduces the rest frame:
- one effective temperature (control);
- 3, 5, 6, 8 and 12 bins;
- fixed-temperature bins;
- two extinction components per bin.

| Field (seed 7, unresolved) | One T | 6 bins | 12 bins | 2 extinctions × 6 bins |
| --- | --- | --- | --- | --- |
| north pole | 94% Y, Δu'v' 0.24 | 13%, 0.003 | 5.9%, 0.002 | 13%, 0.003 |
| low extinction (l 90°, b 20°) | 85%, 0.23 | 17%, 0.008 | 6.4%, 0.002 | 16%, 0.008 |
| anticentre | > 99%, 0.10 | > 99%, 0.094 | > 99%, 0.093 | > 99%, 0.094 |
| dust lane (l 30°) | 100%, 0.15 | 170%, 0.13 | 170%, 0.12 | 100%, 0.13 |
| galactic centre | 100%, 0.14 | 157%, 0.12 | 160%, 0.11 | 100%, 0.12 |

The table gives the maximum |ΔY| over g = 0.38–8.22. Seed 11 is similar.

**Finding.** Temperature bins are not the limiting factor; the spread of extinction along the line of sight is.
- **Low g (UV):** the light comes from the nearest, least-extinguished shells.
- **High g:** the emitted infrared passes through the dust (A_λ ≈ 0.03 A_V at 4–7 µm), so heavily obscured distant populations brighten enormously relative to the rest frame.
- **Consequence:** no record with one or two extinctions per bin can follow both. In dust-free fields 12 bins reach about 6%, still above the 1–2% objective.
- **Averaging temperatures.** A 3,500 K + 20,000 K pair against a single star at their geometric-mean temperature: luminance 0.08–1.12× of the pair across g, Δu'v' up to 0.08 (`temperature_averaging_demo`). Confirmed: averaging does not preserve the average shifted spectrum.

**Adopted representation (experimental): the exact mixture tabulated per direction and g.** `spectral_gpu.diffuse_population` and `mean_population`.
- **Layout.** A world-frame equirectangular grid of 256 × 128 (1.4°), 64 log-spaced g nodes on [0.25, 12], storing (ln Y, x, y) per unit rest luminance.
- **Weights.** Built from the analytic weights on a (T: 48, A_V: 241 up to 60 mag) grid and a precomputed basis, 2 minutes on the CPU.
- **Two tables.**
  - The unresolved population (V > 11) multiplies the full-resolution diffuse map's rest luminance.
  - The mean map's own stars (resolved, outside the explicit set; their T and A from the catalogue) multiply the mean map.
- **Consequences.** Explicit stars, mean-map stars and the unresolved light all use the same physics, and nothing is double-counted: each star is in exactly one of the three, as in SKY-01/02. The g = 1 rest luminance is preserved exactly. The rest chromaticity of the diffuse light now comes from the 1.4° table rather than the full-resolution map. Measured against the map near g = 1 (the nearest table node, g = 1.027), the deviation is Δu'v' median 0.0024, p99 0.008, maximum 0.026, at the edges of small dust features.
- **Accuracy.** g interpolation reaches a maximum of 1.1% and Δu'v' 0.003 at 64 nodes (0.9% at 96; 8% at 32). The spatial interpolation is bilinear at 1.4°. Mip filtering is not needed: the factor is smooth, and the map's own mip levels carry its luminance. Memory is 25.2 MiB per table (RGB32F).

## 11. Extended galaxy spectra (section 14)

`tools/light01_spectra.py galaxy` (`spectra/galaxy.json`).
- **Components.** The disk (5,200 K), the young population (11,000 K) and the bulge (4,300 K) are each shifted through the source table with the foreground A_V (0.66 for the 400 kpc galaxy, 0.73 for the companion). Geometry, morphology, internal dust lanes, placement and size are unchanged; 250 kpc remains a preset option.
- **Effect.**

  | Component | Physical/rest luminance, g = 0.38 | g = 8.2 |
  | --- | --- | --- |
  | Disk | 6e-5× | 175× |
  | Bulge | 1e-5× | 382× |
  | Young population | 3e-3× | 29× |

  The legacy approximation gets these wrong by factors of 0.07–3,100. At g > 2 the galaxy turns from warm to white-blue and its bulge outshines its arms, a real reversal of the rest-frame look.
- **H II knots.** Adding Balmer and [O III] lines to the young continuum, at Hα equivalent widths of 100, 500 and 1,000 Å:
  - only for g ≈ 0.8–1.8, while Hα (656 nm/g) is in the visible, the knots' luminance rises by up to 3%, 35% and 69%, with Δu'v' up to 0.1 (pinker);
  - elsewhere the lines leave the visible band.

  The knots cover a few arcminutes of a 2.6° galaxy, which the film sees at g of 1.2–6.2. The young-colour approximation is sufficient at the intended resolution. A line component is recommended only if the galaxy becomes a close-up subject.
- **Lensing.** The galaxy is seen through the actual lens mapping, in the comparison renders (§16).

## 12. Proposed physical accretion scenario (section 15)

`tools/light01_disk.py scenario` (`disk/scenario.json`).

**Existing assumptions.**
- The project normalises the mass, so all lengths are in r_g, and has never fixed M or Ṁ.
- DISK-01/06 named two possibilities: a stellar-mass X-ray binary (about 10⁷ K) and a slowly accreting supermassive hole (about 10⁴ K).
- The narration's fictional designation ("Chandra") suggests an X-ray source.
- The D09 palette and its temperature-like index are artistic: DISK-01/06 and /10 say so.
- The film clock compresses time, so the disk's dynamical times aren't physical for any mass.

**Thin-disk (Page–Thorne) annulus 6–18 r_g, η = 0.0572:**

| M (M☉) | L/L_Edd | T_max | Peak λ | Visible share of the disk's bolometric output | Disk colour (x, y) | Regime | Tidal stretch across 2 m at the horizon |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | 0.1 | 4.0 × 10⁶ K | 0.7 nm | 2 × 10⁻⁵ | 0.240, 0.234 | thin, X-ray | 2 × 10⁸ m s⁻² (lethal) |
| 10⁵ | 0.1 | 4.0 × 10⁵ K | 7 nm | 1 × 10⁻⁴ | 0.241, 0.235 | thin | 2 m s⁻² |
| 4 × 10⁶ | 0.1 | 1.6 × 10⁵ K | 19 nm | 9 × 10⁻⁴ | 0.242, 0.237 | thin | 1 mm s⁻² |
| 10⁸ | 0.1 | 7.0 × 10⁴ K | 41 nm | 0.009 | 0.244, 0.241 | thin | negligible |
| 10⁹ | 0.03 | 2.9 × 10⁴ K | 99 nm | 0.08 | 0.252, 0.251 | thin | negligible |
| 10⁹ | 0.01 | 2.2 × 10⁴ K | 131 nm | 0.15 | 0.256, 0.257 | thin (at the ADAF boundary) | negligible |
| 10¹⁰ | 0.03 | 1.6 × 10⁴ K | 176 nm | 0.27 | 0.264, 0.267 | thin | negligible |
| any | < 0.01 | — | — | — | — | ADAF / RIAF: optically thin, hot two-temperature flow, synchrotron in the radio–submm; not a thermal disk | — |
| any | ≳ 0.3–1 | — | — | — | — | slim disk (H/r ~ 1, advective) | — |

**Implications.**
- **Colour.** Every optically thick thin disk on this annulus is blue-white in the visible. The coolest plausible case (10¹⁰ M☉ at 1–3% of Eddington, T_max about 13,000–16,000 K) is still bluer than D65. A golden disk (T_max below about 6,000 K) would need a thin disk around more than about 10¹¹ M☉ at under 1% of Eddington. Thin disks do not exist there, and such holes are not known.
- **Visible versus total output.** The visible light is a small part of the output: 0.002% for stellar mass, 8–27% for the most massive holes.
- **Luminosity.** 3.77 × 10⁴⁵ erg s⁻¹ (3.77 × 10³⁸ W) for 10⁹ M☉ at 3% (corrected; see the errata).
- **Optical depth.** Electron-scattering optical depths of order 10³–10⁵ for thin disks, so a photosphere exists (consistent with the existing opaque surface).
- **Relative brightness.** A thermal disk's surface luminance is 10¹⁰–10¹³ cd m⁻² (2 × 10¹⁰ at 29,000 K), against about 10⁻⁴–10⁻³ cd m⁻² for a starry sky. The ratio is about 10¹⁴: no camera exposure shows both. The film's visible starfield beside the disk (the sky02g ratio) is a presentation choice, as SKY-01/02 recorded.
- **The journey.** The observer reaching the horizon intact requires M ≳ 10⁵ M☉ (tidal stretching about 2 m s⁻² across 2 m there; lethal for stellar masses). This is separate from survival generally: a 3.8 × 10³⁸ W source with an ultraviolet peak, at 6–60 r_g, would be lethal by radiation. Survival is a narrative assumption, not a consequence of the scenario.

**Recommendation for review.**
- A supermassive black hole of about 10⁹ M☉ accreting at about 3% of Eddington.
- A geometrically thin, optically thick Page–Thorne disk on the accepted 6–18 r_g annulus, with T_max ≈ 29,000 K.
- It is the coolest regime that is clearly a thin disk, so the visible band sits nearest the spectrum's peak and the frequency shifts produce visible colour change.
- Alternatives for comparison:

  | Alternative | M (M☉) | L/L_Edd | T_max |
  | --- | --- | --- | --- |
  | A (hotter, typical quasar) | 10⁸ | 10% | 70,000 K |
  | C (coolest plausible) | 10¹⁰ | 3% | 16,400 K |

- A stellar-mass X-ray binary is rejected as the film's scenario: the observer's journey is impossible, and its disk is X-ray hot.
- **Not adopted:** the decision is the owner's. The golden palette remains the accepted D09 presentation until it is.

## 13. Disk emission candidates and relativistic brightness asymmetry (sections 16, 17)

**Candidates.** All preserve D09's morphology, temporal field and annulus; only the emitted spectrum changes. The comparisons are in `compare/` and `sheets/` (sets `main`, `asym`, `scenario`).

| Candidate | Emission | Field (mean-one modulation m) | Notes |
| --- | --- | --- | --- |
| D0 | accepted amber35 palette at fixed emitted Y, 4·F_Newton(r)·m, RGB approximation (g³, capped) | emissivity and a temperature-like index (artistic) | the control |
| D1 | m · B(T(r)), Page–Thorne T(r), T_max 29,000 K | emissivity only; colour fixed by radius | a greybody-like reading |
| D2 | B(T(r) · m^1/4) | local flux: F = σT⁴ ∝ m, counted once | **recommended**: consistent with a thermalised photosphere |
| D3 | f^−4 B(f T(r) m^1/4), f = 1.7 | as D2 | colour-corrected (scattering atmosphere) |
| D4 | — | — | not built: no thermal-plus-other component is justified for an optically thick disk in this scenario; a synchrotron or coronal component belongs to optically thin or hot flows (§12) |

**Presentation constant.** One per model: the area-weighted mean rest luminance over the annulus is matched to D0's, so the comparisons are at equal rest brightness. Measured values are 1.22 × 10⁻¹¹ scene units per cd m⁻² for D1 and D2, and 4.2 × 10⁻¹¹ for D3. D3 at fixed T_eff is 0.28× as bright as D2 in the visible and only Δu'v' 0.009 bluer at 20,000 K, so after this normalisation D3 and D2 are nearly indistinguishable (sheets). The colour correction is a brightness and scenario question, not a visible-colour one.

**What changes visibly.**
- **Colour.** Physically the disk is blue-white. On the accepted display (sRGB/D65, no white balance), a 29,000 K blackbody (x, y = 0.25, 0.25) renders periwinkle. Whether the camera is white-balanced to the disk is a grading decision, which this iteration does not make.
- **Filament contrast.** The local log-contrast (high-pass standard deviation, 14 r_g crop) falls from 0.90 (D0) to 0.78 (D1), 0.69 (D2) and 0.67 (D3). The mechanism, as the brief requires, without redesigning the material:
  - in D2 the field changes the temperature as m^1/4;
  - a 29,000 K surface's visible luminance scales as about T^1.3–1.5 near the Rayleigh–Jeans side;
  - so a factor m in local flux becomes about m^0.35 in visible luminance, against m in D0 and D1;
  - the intermittent ribbons remain, but flatter.

  This is the physical consequence of a thermal photosphere far hotter than the visible band. A cooler scenario (C, 16,400 K) would restore part of the contrast; a hotter one (A, 70,000 K) reduces it further.
- **Scenario temperature.** Over 16,400 K → 29,000 K → 70,000 K, the forward-hemisphere luminance at matched rest normalisation changes only 0.220 → 0.205 → 0.198 at 14 r_g, and the colour moves from x, y = 0.262, 0.264 to 0.247, 0.244. All three are blue-white.

**Asymmetry (section 17).** `compare/asymmetry.json`.

*Method.* Disk-dominated pixels (the brightest fifth at g = 1) are ratioed against the same disk with g = 1 (geometry only), in the D2 model. The decomposition is exact, g = D_obs · G_grav · D_em, with static observers at both ends as the control frames. It is defined only outside the horizon; at the horizon static frames need infinite acceleration and the factors diverge, so there only the full g is meaningful.

| State | Full g (p5–p95 of Y/Y_geometry) | Spread | Gravitational | Emitter motion | Observer motion | Legacy RGB (D0, against its geometry-only) |
| --- | --- | --- | --- | --- | --- | --- |
| 14 r_g | 0.81–1.99 | 2.5× | 1.1× | 2.2× | 1.9× | 0.72–3.66, 5.1× |
| photon sphere | 0.28–2.59 | 9.2× | 2.0× | 1.6× | 12.6× | 0.20–12.7, 64× |
| horizon | 0.28–2.90 | 10.3× | (diverges) | (diverges) | (diverges) | 0.16–22.6, 145× |

*Interpretation.*
- **At 14 r_g:**
  - the approaching/receding asymmetry is dominated by the emitter's orbital motion (Doppler beaming, 2.2×);
  - the observer's infall adds a forward boost (1.9×);
  - gravity contributes about 10% over the annulus.
- **Closer in:** the observer's motion dominates (aberration and Doppler toward the hole).
- **Spectral against legacy:** the spectral asymmetry is 2–14× weaker than the legacy approximation's. A hot disk's visible light responds as about g^1.3, not g³, and the legacy cap and tint do not compensate. The dramatic legacy asymmetry is therefore not evidence of correctness; the measured, weaker asymmetry follows from the four-momenta (§3) and the spectra (§6).
- **Colour asymmetry** is small: at 29,000 K a shift from g = 0.5 to 2 moves the chromaticity only Δu'v' ≈ 0.02 (Rayleigh–Jeans). Brightness carries most of the asymmetry.
- No bright-side multiplier is used.

**Views evaluated.** Forward, lateral and rear at 14 r_g; the photon sphere; the horizon; the interior; the film end. Face-on and edge-on inclinations are not rendered separately: the film's 68° disk is seen at changing effective inclination along the trajectory (nearly edge-on far out, steeply from inside). A dedicated inclination sweep is listed under limitations.

## 14. Frequency-aware footprint integration (section 18)

`tools/light01_footprint.py` (`footprint/footprint.json`).

**Method.** 8K pixels (2π/7680 rad) of the direct, second- and third-order disk images, 60 pixels per order, at the photon sphere and the film end. Each is supersampled 12 × 12 with the independent tracer. The reference is the mean over sub-rays of B(g·T(r)) for the first opaque crossing (D2 profile, field omitted). It is compared with three approximations:

| Approximation | Order 2 (g spread across the pixel up to 1.14–1.20) | Order 3 (spread up to 1.5–1.6) | Direct image |
| --- | --- | --- | --- |
| Per-part emission at the centre g (what line-emission does): 29,000 K | ≤ 0.35% (p90 0.06%) | ≤ 0.6% | p90 < 0.005%; max 2.1% at inner-edge pixels at the film end |
| the same at 10,000 K (stress) | ≤ 1.1% | ≤ 1.3% | max 6.1% (inner edge, film end) |
| One centre ray (spectrum and coverage) | ≤ 6.8% | ≤ 8.5% | up to 99% at the inner edge (the zero-torque edge, where T → 0 inside the pixel) |
| Temperature averaged before the transform | ≤ 1–12% | ≤ 0.6–2% | like the centre ray |

Δu'v' stays ≤ 0.0005 for the per-part method.

**Conclusions.**
- The accepted architecture (RING-01/03 graded and orbit-table sub-samples, line-emission parts) already evaluates the emission per part. Using the centre ray's g within a part costs ≤ 1.3% even on third-order pixels, where g varies by 1.6× across the pixel. Per-tap g is not needed now.
- The exception is the zero-torque inner edge at the film end, where T and g both vary steeply: 2% at the recommended temperature, 6% on the cool stress case. It is recorded for I10, together with per-tap g as the remedy (the g formula is cheap: one dot product per part).
- Neither RGB nor temperature should be averaged before the transform: up to 12% (confirmed).
- **Crossing 5+ (the I10 case).** Fourth and higher orders cover only slivers (g 3.3–3.4 at the horizon in the distribution study) and have g above 4 inside the horizon. Under the spectral transform their brightness relative to orders 1–3 follows the same g-dependence, which at 29,000 K is about g^1.3 in the visible rather than the legacy g³. Their composite visual significance therefore does not increase. The preserved case (`tools/data/i10_cross5/`) is unchanged.

## 15. Frequency-cap investigation (section 21)

Configurations, float32, matched exposure (`compare/` set `cap`; `sheets/cap__*`):
- legacy capped (production);
- legacy without the cap;
- spectral with the cap at 4 (`spectral_g_cap=4`);
- spectral without it.

Forward-hemisphere mean luminance, scene-linear (the hemisphere toward the hole, which holds the blue band and the disk's higher orders):

| State | Legacy capped | Legacy uncapped | Spectral (sky02gs + D2) capped | Spectral uncapped | Spectral sky, legacy disk (D0) |
| --- | --- | --- | --- | --- | --- |
| 1.74 r_g | 0.0485 | 0.0486 | 0.0348 | 0.0348 | — |
| 0.99 r_g | 0.394 | 0.509 (+29%) | 0.147 | 0.176 (+19%) | 0.489 |
| film end | 0.383 | 0.696 (+82%) | 0.139 | 0.200 (+44%) | 0.504 |

**Rear hemisphere** (the redshifted sky, g < 1, below every cap): legacy 0.0044, spectral 0.0036 at the film end. The cap has no effect there, so the 17% difference comes from the spectra.

**Attribution at the film end.**

| Source of change | Effect |
| --- | --- |
| Removing the cap (legacy) | +82% forward; the peak rises from 236 to 532 |
| Correct intensity transformation and spectral redistribution of the sky | Sky only, legacy disk kept: 0.383 → 0.504 (+32%). The blue band gains in the spectral model because cool and reddened populations brighten as g^2.5–4.5 in the visible under blueshift (5,000 K), and obscured light enters from the infrared, which the capped g³·tint underestimated. |
| The thermal disk (D2) at matched rest luminance | 0.504 → 0.200 |
| Numerical storage | Nil: half float within 0.09% and no clipping (§5) |
| Display | Unchanged and matched; all numbers above are scene-linear |

**Conclusions.**
- Neither the old cap nor a larger arbitrary one is needed. The spectral tables have a finite domain chosen from the measurements: g ∈ [0.25, 12] against the film's 0.38–8.22, a margin of 1.5×.
- Outside the domain g is clamped. That is documented and does not occur in the film.
- The spectral path keeps `spectral_g_cap` only as an experiment switch, off by default.

## 16. GPU spectral implementation and point-source consistency (sections 19, 20, 22)

**Approaches compared.** Accuracy over the full domain (T 2,000–60,000 K, A_V 0–6, g 0.38–8.22; 4,000 random points), against the float64 reference, with trilinear interpolation as on the GPU. Luminance errors are relative; Δu'v' is the chromaticity error.

| Representation | Memory | ΔY p99 | ΔY max | Δu'v' max |
| --- | --- | --- | --- | --- |
| Direct quadrature (the reference; about 470 samples per evaluation) | — | 0 | 0 | 0 |
| (T, A, g) table 64 × 33 × 64 | 1.6 MiB | 2.9% | 12% | 0.023 |
| 64 × 33 × 128 | 3.3 MiB | 0.8% | 3.5% | 0.008 |
| **64 × 33 × 256 (adopted)** | **6.5 MiB** | **0.38%** | **1.2%** | **0.002** |
| 96 × 65 × 128 | 9.2 MiB | 0.7% | 3.4% | 0.008 |
| Shifted blackbody 1D table in gT (disk, no extinction; 2,048 samples over 300 K–3 × 10⁸ K) | 24 KiB | — | < 1% (GL test) | — |
| Population: compact bins (§10) | 10–24 numbers per texel | fails in dusty fields | — | — |
| Population: per-direction mixture × 64 g (adopted) | 25 MiB each | g interpolation 1.0% | 1.1% | 0.003 |

**Decisions.**
- **Error budget.** g resolution dominates, so the table is fine in g and coarse in A (extinction is nearly linear in ln Y).
- **Storage.** Values are stored as (ln Y, x, y): smooth, positive and bounded. The shader rebuilds XYZ and applies the sRGB matrix, keeping negatives.
- **Normalisation.** Fixed per source at rest (Y = 1 at g = 1), so the record luminance is the source normalisation and only the transport changes it.
- **Determinism.** Every table is a pure function of its inputs and is cached by key (`renders/cache/spectral/`). A test checks identical regeneration.

**Shader.** `cosmic_engine/shaders/light_spectral.glsl` (included only with `SKY_SPECTRAL` or `SPECTRAL_DISK`).
- `sky_catalogue.glsl` routes every source colour through `sky_record_colour`, `sky_mean_rgb`, `sky_diffuse_rgb` and `sky_gal_colour`. In legacy builds these return exactly the previous values: sky01, sky02 and sky02g are verified to reproduce bit-exactly.
- `black_hole.frag` sets `sky_spec_g` per sample (= 1/E) before the sky is sampled, and skips the RGB shift for the sky (`sky_shift`) and for the spectral disk (`disk_shift`). Each disk crossing computes its g before its emission, and every part of a line-emission footprint and every graded or orbit-table sub-sample is transformed individually. Already-composited light is never shifted with one g.

**Texture units.**

| Units | Use |
| --- | --- |
| 26 | source table |
| 27, 28 | population tables |
| 29 | blackbody table |
| 0–25 (as before) | other textures |

The texture-unit test caps the sky at 31, and the units in use are now 0–29 (RTX 3050: 32 fragment units).

**Point source against extended source (section 19).** `tools/light01_pointsource.py` renders one catalogue star alone, through the full lensing pipeline at the photon sphere and the film end, with spectral transport and with frequency factors off (geometry only). Its images are lensed by the accepted magnification and PSF. The per-pixel ratio must equal Y_table(T, A, g(pixel)), with g from the pixel's direction:

| Star | State | Images span g | Flux-weighted error | Maximum |
| --- | --- | --- | --- | --- |
| 44,600 K, A_V 0.36 | photon sphere | 0.66–2.97 | 0.010% | 0.058% |
| 44,600 K | film end | 0.59–7.96 | 0.002% | 0.064% |
| 2,000 K, A_V 0.52 | photon sphere | 1.89–2.78 | 0.015% | 0.066% |
| 2,000 K | film end | 3.34–6.91 | 0.006% | 0.085% (visible flux × 22,900) |

**What this confirms.**
- The renderer applies μ once (the geometry's, unchanged), the spectral factor once, no extra g³ and no extra aberration factor.
- Point-source flux is μ × F_rest × Y_table(T, A, g), and an extended source's pixel radiance is I_rest × Y_table, integrated over the pixel. Both share one table, which carries over unchanged into a forward-mapping renderer (per image: μ and g from the inverse map, then the same lookup).
- **Disk transmission.** The opaque disk's coverage multiplies the transmission of everything behind it, independent of wavelength (grey). The light behind is transported with its own g before compositing.

**Opacity (section 20).** Grey opacity is kept. For an optically thick thermal photosphere the emitted spectrum is the photosphere's. Wavelength-dependent opacity would matter only for a semi-transparent layer or a colour-corrected atmosphere (D3 treats the latter phenomenologically); it is not needed for the recommended scenario. Front-to-back ordering is unchanged, and each crossing's emitter is transformed with its own g.

## 17. Native visual comparisons (section 23)

`tools/light01_compare.py` (sets `main`, `cap`, `asym`, `scenario`) and `tools/light01_sheets.py`, in `sheets/`. Region metrics are in `sheets/metrics.json`.

**Setup.**
- **Renders:** float32 scene, one sample, the economical lensing, exposure −0.5 EV for all (matched), the accepted tone curve.
- **Two framings per view:**
  - a 2048 × 1024 equirectangular overview;
  - a 1024² perspective crop at 48°, which is the 8K equirectangular pixel pitch: a native-resolution crop.
- **Presentation:** each is presented with the accepted bloom (0.16) and without it (`-nobloom`). The diagnostic maps are labelled as such: log₁₀ luminance on one scale per sheet, chromaticity at unit luminance, and log₂ luminance ratio against the first panel.
- **Views:** the distant start (60 r_g); 14 r_g forward, lateral and rear; the photon sphere at the shot orientation and rear; the horizon; the interior forward and rear; the film end forward and rear.
- **Frequency maps:** the `frequency/distribution/*-g.png` maps (sky and each disk order, per state) are the matching g maps.
- **Clipping:** the HDR diagnostics are §5; none of the comparison renders exceeds 65,504 or holds a non-finite value (per-render JSON).
- **Configurations:** S0 (original), sky02 and sky02g (the legacy RGB controls), the spectral sky with the D0 disk, D1, D2 and D3 (29,000 K), and the spectral sky at radiometric gain 1 with D2. The cap, asymmetry and scenario sets are §13 and §15.

**What the comparisons show.** Hemisphere mean luminance is measured on the yaw-0 overviews (forward means toward the hole).
- **The sky at g ≈ 1** (60 r_g) is preserved: rear-hemisphere mean 0.0034 (legacy) against 0.0029 (spectral). The 15% difference is the physical redshift at g ≈ 0.85 against the legacy g³·tint.
- **The rear sky is darker** in the spectral model at every state, 15–20% below the legacy's 0.0044 at the film end. Inside the horizon, at g ≈ 0.4–0.6, it is 6× darker in the motion clips' rear view (0.00016 against 0.00097). A redshifted stellar population loses visible light faster than g³.
- **The blue band near the critical curve is brighter and whiter** in the spectral model: +32% forward at the film end with the disk unchanged. A warm patch appears near the galactic-centre direction, where heavily obscured starlight is shifted out of the infrared.
- **The thermal disks are blue-white** (periwinkle on the accepted display). Their filaments are visibly lower in contrast in D2 and D3 than in D0 (§13), and the approaching/receding asymmetry is weaker than in the legacy look.
- **The neighbouring galaxy** is warm at rest. Along the trajectory, where g rises from 1.2 to 6, it turns white-blue, and the bulge gains relative to the arms (§11).
- **The model is not chosen by appearance.** The recommendation (§12) rests on the scenario analysis and the validation. The legacy golden look is more familiar but is not a physical colour for any thin disk.

## 18. Motion comparisons (section 24)

`tools/light01_motion.py` (`motion/motion.json`).

**Setup.**
- **Clips:** 1 s at 60 FPS on the film clock, 960 × 540 perspective, for four segments: the photon-sphere approach, the horizon crossing, the interior rear view and the film end. Each is the full D09-S1-R3 sample schedule (2 × 2 spatial, 180° shutter, 16 temporal samples near the hole, adaptive field reuse) on the float32 scene.
- **Comparison:** accepted (sky02g + D0) against the spectral candidate (sky02gs + D2, 29,000 K).
- **Previews:** side by side as H.264 (`motion/<clip>.mp4`; left accepted, right spectral).
- **Statistic:** the high-frequency part is the frame mean's deviation from a 9-frame running mean. It separates flicker from genuine evolution.

| Clip | Configuration | Frame mean, first → last | Largest frame-to-frame step | HF RMS (frame) | HF RMS (p99.9 luminance) |
| --- | --- | --- | --- | --- | --- |
| photon-sphere approach | accepted | 0.1739 → 0.1766 | 0.08% | 0.012% | 0.42% |
|  | spectral | 0.1072 → 0.1081 | 0.04% | 0.004% | 0.23% |
| horizon crossing (239.5–240.5 s) | accepted | 0.5561 → 0.5555 | 0.04% | 0.024% | 0.41% |
|  | spectral | 0.2515 → 0.2509 | 0.02% | 0.004% | 0.16% |
| interior, rear | accepted | 0.00097 → 0.00096 | 0.03% | 0.002% | 0.96% |
|  | spectral | 0.00016 → 0.00015 | 0.05% | 0.005% | 1.09% |
| film end (299–300 s, yaw 66°, pitch 5°) | accepted | 0.2444 → 0.2436 | 0.14% | 0.039% | 0.43% |
|  | spectral | 0.1551 → 0.1569 | 0.06% | 0.016% | 0.31% |

The film-end clip was first rendered facing the hole. Inside the horizon that 65° view holds only the excluded (black) directions, so it was re-rendered at the late-shot orientation.

**Findings.**
- **Stability.** The spectral path is temporally as stable as the accepted look or better. The table interpolation (g and temperature) introduces no frame-to-frame instability, and nothing changes discontinuously at the horizon: the crossing at 240 s is continuous in both, with no artificial transition.
- **Highlights.** The p99.9 fluctuations (0.2–1%) are the bright, moving star images and filaments: genuine motion, not flicker.
- **Colour and ring brightness.** These were not measured separately. The statistics cover luminance only: the frame, the centre and the p99.9 highlights. The side-by-side clips are provided for a visual check of colour changes near the critical curve and of the higher-order ring; I have not reviewed them frame by frame.
- **Scope.** Full temporal convergence remains I7.

## 19. Performance and memory (section 25)

`tools/light01_bench.py` (`bench/bench.json`). RTX 3050 (GL_RENDERER checked), 7680 × 3840, D09-S1-R3 economical lensing with the production sample schedule, warm frames, end to end.

| Configuration | 14 r_g (4 samples) | Photon sphere (16) | Film end (16) | GPU memory (renderer, 8K) |
| --- | ---: | ---: | ---: | ---: |
| accepted (sky02g, D0, half float) | 4.32 s | 26.0 s | 31.3 s | 1,356 MiB |
| float32 scene target | 4.52 s | 24.8 s | 28.7 s | 1,581 MiB |
| spectral sky (sky02gs), D0, half float | 4.62 s | 28.1 s | 33.7 s | 1,430 MiB |
| spectral sky + D2 disk, half float | 4.64 s | 28.0 s | 33.7 s | 1,430 MiB |
| candidate: spectral sky + D2 + float32 | 4.81 s | 26.7 s | 31.0 s | 1,655 MiB |

**Notes.**
- **Spectral cost.** On the same target, the spectral sky costs +7–8% (one 3D texture fetch per star kernel, per diffuse or mean sample and per galaxy component). The spectral disk costs nothing beyond that (one 1D fetch per crossing part).
- **float32 target.** It measured 4.6% slower at 4 samples and 5–9% faster at 16. That is within the run-to-run and run-order variation of these warm single-frame timings, so the float32 target shows no measurable time cost. Its memory cost is +225 MiB.
- **Tables.**

  | Table | GPU memory | CPU build (once, then cached) |
  | --- | --- | --- |
  | Source | 6.2 MiB | 30 s |
  | Two population tables | 24 MiB each | 129 s together |
  | Blackbody | 24 KiB | 0.015 s |

  Total GPU memory for the tables: 55 MiB.
- **Not measured separately:** the higher-order integration and the significant-star walk. Their code is unchanged; their spectral cost is the per-star lookup counted above.
- **Interactive frame interval:** not measured. The interactive default is unchanged.

**Other costs.**
- **Float64 reference** (CPU): 0.16 ms per spectrum at 1 nm (52 µs each when batched).
- **Independent tracer:** 115,200 directions in 61–120 s per state (CPU).
- **Section 7 distribution** (ten states): about 17 minutes of tracing.
- **Performance findings for I10:** SKY-01/03's are unchanged and preserved. The hybrid walk's cost dominates near the hole, and the spectral lookups add a fixed fraction of it.

## 20. Regression (section 28)

Logs are in `regression/`.

| Check | Result |
| --- | --- |
| CPU suite | 145 passed, 37 skipped (the GL tests); SKY-01/03 had 135 and 36. The 10 new CPU tests are in `tests/test_light01.py`. |
| GL suite (`COSMIC_TEST_OPENGL=1`) | 182 passed (SKY-01/03: 171), including the GLSL decode test against the float64 reference |
| Frozen references after the final shaders (`tools/sky02_control.py verify`) | sky01 control, sky02 and sky02g reproduced exactly |
| Legacy and D09 configuration digests | unchanged (the new fields leave the digest at their defaults; test) |
| Existing frequency approximation when selected | bit-exact (frozen references); `legacy_g_cap` only for the cap study |
| Deterministic spectral tables | identical regeneration (test); cached by content key |
| Frequency invariance and conventions | g³, g⁵, g⁴ and the blackbody identity; the renderer's sky and disk g against the covariant trace (tests) |
| HDR headroom; no silent clipping on the reference path; finite values | §5: no clipping, no non-finite values at 8K at any state; the explicit flag on the half-float path |
| Spherical seams and poles | The equirectangular population tables wrap in longitude and clamp in latitude. Their seam (world +z) falls on the yaw-0 overview's edges. Across it, the spectral-to-legacy log-luminance ratio jumps 0.0001–0.005, below the median jump between neighbouring columns (0.002–0.014), at 60 r_g, 14 r_g and the film end. Pole rows are smooth to 6e-4. The cube-map sources are unchanged. |
| Resume | `render_segment` skip logic unchanged; the digests of the new configurations include their LIGHT fields (test) |
| Texture units | 26–29 added to the experimental paths, within the 32-unit limit; the units test passes |
| GPU stability | the RTX 3050 (GL_RENDERER checked in every tool) completed every render, 8K runs one process per render, with no failed or non-finite frame. The driver event log was not inspected. |
| Preserved I10 cases | the strong-field stellar convergence cases (SKY-01/03) and `tools/data/i10_cross5/` are unchanged |

## 21. Consequences for I6 (bloom), recorded (section 27)

The mandatory bloom correction stays in I6. The spectral work adds four consequences to it:
1. **Bloom buffers.** The two half-resolution bloom buffers remain half float even with the float32 scene target. Spectral peaks reach 13,000 (film end), so a prefilter above 65,504 would clamp. The correction should use float32 or scaled bloom buffers.
2. **Halo colour.** The bloom's halo inherits the scene colour. With a blue-white thermal disk and bluer blueshifted stars, the halos turn blue. The visible colour of the bloom (and any white balance) is a grading decision for I6, together with the bar artefact recorded in SKY-01/02.
3. **Negative components.** The spectral path keeps negative (out-of-gamut) components in scene-linear radiance. Bloom and the tone curve should define their gamut handling explicitly rather than rely on clamping inside a blur.
4. **Lower peak contrast.** The spectral path's peaks are 2–5× lower than the legacy path's at the photon sphere and horizon (the hot disk's visible response is about g^1.3), so the bloom's strength calibration (0.16, set on the legacy look) should be re-evaluated on the chosen scenario.

## 22. Known limitations and potential regressions

**Limitations.**
- **Atmospheres.** Stellar spectra are blackbodies. Atmospheres differ by more than 25% only at g < 0.7 (the rear sky inside the horizon); that region's visible significance was not measured separately, and atmosphere templates are recommended (§8).
- **Extinction beyond 3.3 µm** is an extrapolation (A_λ/A_V < 0.06). It matters only at g > 4.
- **Diffuse and mean-map spectra** are tabulated at 1.4°. Spectral structure finer than that (small dust clumps) is approximated, with Δu'v' ≤ 0.026 at rest.
- **Inner edge.** The centre ray's g is used per part; at the zero-torque inner edge at the film end this costs up to 2% (29,000 K) and 6% (10,000 K) per 8K pixel (§14).
- **No inclination sweep.** Face-on and edge-on inclinations were not rendered separately (the film's inclination is fixed at 68°).
- **Headset.** Not viewed in a headset. No new headset files were produced.
- **Scenario and presentation are unsettled.**
  - The disk's absolute brightness is matched to D0 by one constant per model.
  - The scenario's physical disk-to-sky ratio (about 10¹⁴) is not represented, and the sky02g gain stays a presentation choice.
  - The white balance and grading of a blue-white disk are not decided (final grading is out of scope).
- **The I10 convergence cases** (strong-field stars, crossing 5+) are unchanged and preserved.

**Potential regressions.**
- **Bit-exact legacy paths.** Production and the frozen references render bit-exactly (verified). The shader changes are behind defines, except two always-on edits:
  - the half-float path's alpha now carries the clip flag (1 + clipped; RGB unchanged);
  - `scene_scale` is a new uniform, set to 1 by the preview and the offline renderer.

  A tool that renders with its own program setup and reads alpha, or that never sets `scene_scale`, would see a difference. None in the repository do: the regression suites pass.
- **Units.** Texture units 26–29 are now used by the experimental paths.
- **Disk.** The `D2-g*` decomposition modes are diagnostics only.

## 23. Recommended next iteration (LIGHT-01/02)

1. **Owner decisions:**
   - the physical scenario (recommended: about 10⁹ M☉, 3% of Eddington, T_max ≈ 29,000 K);
   - the disk model (recommended D2);
   - whether the golden D09 palette remains as an artistic alternative.
2. **Promote the spectral path to the development configuration** with a float32 scene target, if accepted: `sky02gs` + D2 + `scene_f32`. No frequency cap (the domain is [0.25, 12]).
3. **Atmosphere templates** (Pickles, interpolated in T_eff) in the source table. Measure the effect on the redshifted rear sky; adopt only if visible.
4. **Display handling of a blue-white disk:** white balance, gamut mapping of negative components, the bloom buffers (shared with I6). These are presentation decisions, separate from the physics.
5. **Per-part g** at the inner edge, if the scenario is cooler than about 20,000 K. Otherwise hand it to I10.
6. **A temporal check** of the spectral path at full sample counts across the whole film (with I7), and an inclination sweep if the review asks for one.

**Not recommended:**
- a larger cap;
- compact temperature-bin records for the diffuse light;
- an emission-line component for the galaxy at the current resolution;
- wavelength-dependent opacity for the thermal disk.

## 24. Restoring the accepted baseline

Nothing in production changed. Running without the experimental options (`sky_model` other than `sky02s`/`sky02gs`, `disk_spectral=off`, `scene_f32=False`, `legacy_g_cap=4`) is the accepted SKY-01/03 baseline, bit-exact. To remove the iteration entirely, check out `a358706` (or revert the LIGHT-01/01 commits). The new modules (`spectral.py`, `spectral_gpu.py`, `light_spectral.glsl`) are only loaded by the experimental options.

## 25. Files

**Engine:**
- New: `cosmic_engine/spectral.py`, `cosmic_engine/spectral_gpu.py`, `cosmic_engine/shaders/light_spectral.glsl`.
- Modified: `shaders/black_hole.frag`, `shaders/sky_catalogue.glsl`, `sky_catalogue.py`, `offline.py`, `preview.py`, `preview_options.py`, `postprocess.py`.

**Tools:**
- Data and reference: `light01_geodesic.py`, `light01_frequency.py`, `light01_spectra.py`, `light01_disk.py`, `light01_footprint.py`, `light01_pointsource.py`.
- Renders and analysis: `light01_hdr.py`, `light01_hdr_summary.py`, `light01_compare.py`, `light01_sheets.py`, `light01_motion.py`, `light01_bench.py`, `light01_bundle.py`.

**Data:** `tools/data/cie/` (the CIE table and its licence note).

**Tests:** `tests/test_light01.py`.

**Records:** `requirements.md`, `snapshots.md`, `docs/PHYSICS.md`, `docs/BENCHMARKS.md`, `docs/DECISIONS.md`, `docs/PROJECT_STATUS.md`, `../CURRENT_STATE.md`, `../DECISION_LOG.md`, `PROJECT_CONTEXT.md` (untracked).
