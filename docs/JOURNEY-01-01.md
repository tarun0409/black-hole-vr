# JOURNEY-01 / 01 — Extended physical accretion disk, astronomical scale and journey foundations

**Status:** delivered for independent review (2026-12-15). Branch `journey-01-iteration-01` from `114118c`. TEMPORAL-01/03 accepted; I7 complete; I8 open. No disk is selected and I8 is not closed.

## Summary

- **I7 frozen** (I7-DEV b07f80e5d2531d55, I6-REF and earlier presets, trajectory, schedule, 12 matched renders): verifies exact after every change of this iteration.
- **Scenario B audited.** The 6–18 r_g annulus holds 28.5% of the luminosity at infinity (verified independently) but only about **10% of the visible light**: half of the disk's visible light comes from beyond about 65 r_g, 92% from inside 200 r_g. A standard thin disk becomes self-gravitating at about **563 r_g** (Goodman 2003), a physical motivation for an edge of a few hundred r_g.
- **Spectral basis** valid to about 3,000 K observed (a 200 r_g edge is 4,900 K); below 2,500 K it fails (51% error) and needs cooler nodes.
- **Geometry**: nothing in the ray integration depended on 18 r_g; the production shader matches float64 crossing radii to ≤ 4 × 10⁻⁴ out to 600 r_g; the outer disk never occults inner-disk images from the film's path (22° above the plane).
- **Extended disk implemented as an opt-in candidate** (`disk_extent`): three nested outer material domains continuing the accepted generator self-similarly, without stretching it. Inner material byte-identical; inner-disk pixels (6–15 r_g) bit-identical; every preset digest unchanged.
- **Visual consequences**: the disk becomes a landscape (from 60 r_g a 200 r_g disk fills 41% of the sky); near the hole the scene darkens 5–12% because the outer disk occults the artistic sky (a presentation conflict); colour is physically correct (blue-white 8,000–12,000 K gas from the film's path).
- **Defect found**: beaded filaments in the first outer domain near the join at native 8K.
- **Trajectory** is the marginally bound geodesic from rest at infinity, shown from 60 r_g (0.18 c inward there). The material pattern turns **5.14× faster than Keplerian**; a Keplerian clock reduces apparent motion only 1.6–2.8× because the fall dominates. Retarded-time spreads already reach 35% of an orbit at 6 r_g (an existing I9 issue); the extension does not make them proportionally worse.
- **Performance**: 8K frame time unchanged (8.0–8.6 s); +330 MiB VRAM (3,460 of 4,096 MiB).
- **Regression**: CPU 199 passed; isolated GL 262 passed; conventional GL 255 passed; all freezes exact.
- **Proposed** (not selected): a 200 r_g disk, a journey start near 300–600 r_g, and JOURNEY-01/02 on the join defect, outer feature scale, presentation and clock (section 21).

## 0. Freeze of the I7 reference (section 4)

`tools/journey01_freeze.py` (`tools/data/journey01_freeze/i7.json`) records every preset's digest and full configuration, the film schedule, the trajectory (`fall_start` 60, 300 s, 218.78 M of proper time, 54.70 M of material time, `disk_outer_radius` 18), and matched controls of `I7-DEV` and `I6-REF` at 2048 × 1024 through the actual display at six states (60, 30, 14 r_g, photon sphere, horizon, 1 r_g): SHA-256 of the scene-linear radiance, of the display-linear light (the 16-bit codes decoded) and of the final codes, with luminance statistics; arrays in `renders/refinements/JOURNEY-01/01/freeze/`. `verify` recomputes everything and re-renders all twelve controls. Fields added in this iteration must sit at their defaults in every preset (the digest excludes default-valued new fields). After every change below: **verify exact**. The interactive default is unchanged.

## 1. Scenario B as implemented (section 5)

Audited from the code (I7-DEV's actual path) and the accepted physics records:

| Quantity | Implementation | Value |
| --- | --- | --- |
| Spacetime | Schwarzschild, geometric units G = c = M = 1 | |
| Mass, luminosity | scenario B (LIGHT-01/02; physical only through the temperature normalisation) | 10⁹ M☉, L = 0.03 L_Edd = 3.77 × 10³⁸ W |
| Radiative efficiency | η = 1 − E(6) | 0.0572; Ṁ = 1.16 M☉/yr |
| Inner boundary | `inner_radius = 6.0` in black_hole.frag (zero torque at the ISCO) | 6 r_g |
| Outer boundary | `disk_outer_radius` uniform (coverage), **and** the material field's extent (`FlowField`: 2.08 × outer radius, 4096² texels) | 18 r_g, with a 1.8 r_g artistic ramp from 16.2 r_g (`lens_disk_coverage`) |
| Radial flux | Page & Thorne (1974) by quadrature (`spectral_gpu.page_thorne_flux`) | independently matches the closed form to 1.3 × 10⁻⁵ (section 3) |
| Effective temperature | `disk_spec_t_peak` × T(r)/T_max from a **64-sample table on 6–19 r_g, clamped outside** | T_max 29,225 K at 9.55 r_g (verified) |
| Thermal material | D2: T = T(r) x^{1/4}, x = q/⟨q⟩(r), bounded q = m²/(1 + m²/10); ⟨q⟩(r) a **cubic in (r − 12)/6 fitted on 6–18 r_g**; filtered as radiance (four responses at 3,500, 6,000, 16,000 K and the hot limit) | |
| Colour correction | `disk_fcol` = 1 (none; B is effectively thick, LIGHT-01/02) | |
| Limb | scattering law I(µ) ∝ 1 + 2.06 µ in the gas frame | on |
| Optical depth | an opaque thermal surface (no transparency, no thickness in the I7 path) | |
| Flux bound | X = 10, motivated by H/r = 0.1 at 10× mean flux at 14–18 r_g | re-evaluated in section 7 |
| Frequency shift | exact g for Keplerian emitters and the raindrop observer; per-part g across footprints | |
| Stellar environment | `sky02ga`: the accepted spectral population sky | |
| Physical vs presentation | `disk_spec_scale` auto: one constant (scene units per cd m⁻²) from the 6–18 r_g area mean, fixed; sky gain artistic; the physical disk-to-starlight ratio is about 10¹⁴ | the extended disk keeps this constant: it adds real light rather than renormalising |

**Inactive legacy fields** in the I7-DEV path: `palette`, `tone_curve`, `exposure`, `bloom`, `look`, `temperature_exponent` (superseded by the spectral D2 material and the cinema display); the legacy procedural texture and its 1.4 rad/s clock (replaced by the D09 field, which keeps the same pattern-speed law).

**Assumptions tied to the 6–18 r_g annulus** (each would silently break an extension): the material field's extent (texels coarsen in proportion to the outer radius), the 6–19 r_g temperature table (clamps beyond 19), the ⟨q⟩(r) cubic (fitted on 6–18), the filament record and index radii of the morphology generator (`INDEX_RADII` 4.5–20.5, `RECORD_RADII` 2.5–36 r_g), the 1.8 r_g outer ramp, and `disk_scale_auto`'s 6–18 r_g normalisation (kept deliberately).

## 2. Literature and physical-model references (section 6)

- **Thin-disk structure:** Shakura & Sunyaev 1973 (A&A 24, 337), the α disk and its radiation-pressure, gas-pressure/electron-scattering and gas-pressure/free-free regions; Novikov & Thorne 1973 and **Page & Thorne 1974** (ApJ 191, 499), the relativistic time-averaged flux used here; Thorne 1974 (ApJ 191, 507).
- **Optical/UV continuum of AGN and the limits of the thin-disk model:** [Koratkar & Blaes 1999](https://ned.ipac.caltech.edu/level5/Sept04/Koratkar/Koratkar_contents.html) (PASP 111, 1): current models do not satisfactorily explain the observed optical/UV continuum.
- **Disk sizes from microlensing:** [Morgan et al. 2010](https://ar5iv.arxiv.org/html/1002.4160) (arXiv:1002.4160): measured sizes at 0.8 µm are about 4× larger than a thin disk with the same temperature profile, which points to flatter temperature profiles than thin-disk theory predicts. The outer temperature law is therefore an assumption with known tension against observation.
- **Self-gravity and the outer edge:** [Goodman 2003](https://arxiv.org/pdf/astro-ph/0201001) (MNRAS 339, 937): the outer parts of standard steady QSO disks are self-gravitating and would fragment into stars; QSO disks probably do not extend beyond about a thousand Schwarzschild radii. [Sirko & Goodman 2003](https://arxiv.org/abs/astro-ph/0209469) (MNRAS 341, 501): marginally self-gravitating disks kept at Toomre Q ≈ 1 by extra heating produce a second near-infrared peak and are limited to less than about 10⁵ Schwarzschild radii (about 1 pc) by observed spectra.
- **Stability of the radiation-pressure inner disk:** Lightman & Eardley 1974 (the α disk is formally unstable where P_rad ≫ P_gas); [Jiang, Davis & Stone 2016](https://ar5iv.arxiv.org/html/1601.06836) (ApJ 827, 10): radiation-MHD shearing boxes at about 3% Eddington around 5 × 10⁸ M☉ stay stable for more than 10 thermal times with the iron opacity bump, and collapse with only electron-scattering and free-free opacity; [Jiang & Blaes 2020](https://arxiv.org/abs/2006.08657): global simulations at 30–100 r_g find opacity-driven convection and luminosity variations of a factor 3–6 over years.

## 3. Outer-disk radius investigation (sections 6–7)

`tools/journey01_disk.py` (`disk/disk.json`), scenario B, independent of the renderer: the closed-form Page–Thorne flux (checked against the renderer's quadrature: 1.3 × 10⁻⁵), the one-zone α disk of LIGHT-01/02 (α = 0.1, gas + radiation pressure, electron scattering + Kramers opacity) evaluated at each radius.

**Conventions.** F(r) is the flux per face in the orbiting gas's frame. Luminosity at infinity (Page–Thorne's conserved quantity, both faces): L∞(R) = ∫₆^R 4π r F E dr, with r dr the equatorial √−g element of Schwarzschild coordinates; L∞(∞) = ηṀc². Locally emitted luminosity (both faces): ∫ 2F dA_co over the comoving proper area dA_co = 2π r γ dr / √(1 − 2/r) (coordinate area 2π r dr and the static proper area 2π r dr / √(1 − 2/r) differ from it; the table uses L∞ for fractions and the comoving area for local and visible light). Visible light: the luminous flux (CIE Y) of B(T(r)) emitted locally, both faces; what an observer receives depends on position and is measured by rendering (section 9).

| Outer radius | L∞ fraction | Visible light (fraction of the disk to 4,000 r_g) | T_eff at the edge | H/r | P_rad / P_gas | τ_eff | Toomre Q | Orbit | Thermal time | Edge, AU |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 18 (control) | 28.5% | 10.1% | 23,700 K | 0.011 | 276 | 15 | 6.3 × 10⁴ | 27 d | 44 d | 178 |
| 30 | 48.5% | 22.1% | 17,700 K | 0.0095 | 154 | 31 | 1.4 × 10⁴ | 59 d | 94 d | 296 |
| 60 | 69.6% | 47.3% | 11,400 K | 0.0065 | 47 | 122 | 1,140 | 166 d | 265 d | 592 |
| 100 | 80.1% | 69.3% | 8,000 K | 0.0046 | 17 | 367 | 169 | 358 d | 1.6 yr | 987 |
| 200 | 89.2% | 92.1% | 4,900 K | 0.0031 | 4.5 | 1,440 | 15 | 2.8 yr | 4.4 yr | 1,974 |
| 400 | 94.3% | 99.4% | 3,000 K | 0.0023 | 1.45 | 3,760 | 2.2 | 7.8 yr | 12.5 yr | 3,948 |
| 600 | 96.1% | 99.9% | 2,200 K | 0.0021 | 0.83 | 5,440 | 0.88 | 14 yr | 23 yr | 5,922 |
| 1,000 | 97.6% | 100% | 1,500 K | 0.0020 | 0.45 | 7,500 | 0.33 | 31 yr | 49 yr | 9,871 |

Emission-weighted radius (whole disk): **bolometric 90 r_g at 2,000 r_g but 12.6 r_g inside 18 r_g; visible 86 r_g** (12.7 r_g for the 6–18 annulus). Half the visible light comes from beyond about 65 r_g; 92% from inside 200 r_g; 99.4% from inside 400 r_g. Self-gravity (Q = 1): **563 r_g** (5,560 AU); radiation and gas pressure equal at 521 r_g.

**Physically plausible extent against visible extent.** A standard steady thin disk is internally consistent out to the self-gravity radius, about 560 r_g here (Goodman's "about a thousand Schwarzschild radii" for typical QSOs); beyond it the disk needs extra heating or fragments, so a truncation near 400–600 r_g is physically motivated, not arbitrary. Nearly all of the disk's visible light (99%) comes from inside 400 r_g. The 6–18 r_g annulus holds 28.5% of the luminosity but only about 10% of the visible light: the compact disk is the hottest, not the most visible, part of the object. Uncertainties: α, the opacity (the iron bump), the microlensing size tension, and the temperature law beyond the radiation-pressure region (all could change the outer brightness by factors of order unity).

## 4. Spectral domain (section 8)

`tools/journey01_spectral.py` (`spectral/spectral.json`): the accepted filtered material's reconstruction against the exact mixture spectrum (a single texel, and a mixture with the material's 0.15 dex temperature scatter bounded as D5), over observed temperatures 600–60,000 K.

| Observed temperature | Single texel | Mixture: luminance / Δu′v′ |
| --- | --- | --- |
| ≥ 3,500 K | exact | ≤ 0.44% / ≤ 0.002 (the validated domain) |
| 2,500–3,500 K | exact | 3.8% / 0.005 |
| 1,200–2,500 K | exact | **51%** / 0.030 |
| 600–1,200 K | Δu′v′ 0.16 (slope table ends at 1,200 K) | **99%** / 0.069 |

The basis holds down to about 3,000 K observed and fails below 2,500 K (nodes start at 3,500 K; the colour-slope table at 1,200 K). A disk to 200 r_g (edge 4,900 K) stays inside the validated domain even with moderate redshift; a disk to 400–560 r_g (edge 3,000–2,300 K, lower after redshift on the receding side) needs an explicit extension: cooler response nodes (for example 1,500 and 2,500 K, a second texture of responses) and the slope table extended below 1,200 K. Silent clamping is not acceptable and was not done. Blackbody chromaticity: 30,000 K x, y = 0.250, 0.249; 11,000 K 0.275, 0.282; 6,700 K 0.310, 0.321; 4,100 K 0.377, 0.375; 2,500 K 0.480, 0.414; 1,500 K 0.586, 0.393 (outside sRGB, handled by the display's gamut compression). The visible surface brightness at 2,500 K is about 1/24,000 of that at 30,000 K.

## 5. Geodesic reach, crossings and occultation (sections 9–10)

**Implementation audit.** Rays are integrated in u = 1/r against orbit angle until they escape (u → 0) or are captured; a disk-plane crossing is evaluated wherever u < 0.2 (r > 5) and the disk's coverage function decides whether it is on the disk. Nothing in the orbit integration depends on the outer radius; the outer radius enters only the coverage (and the `inside` test of footprint parts). The orbit tables and strong-deflection coordinates (RING-01/03, xgt modes) are indexed by launch angle and observer radius, not disk radius. The plasma-disk path (not used by I7-DEV) bounds its march by the outer radius explicitly.

**Float64 reference** (`tools/journey01_reach.py`, `reach/reach.json`; `tools/lens01_reference.py` quadrature; 240 × 96 sky directions, crossings 1–4, the film's falling observer at 10 radii, disk inclination 68°, roll 8°). The observer's radial line lies 22° above the disk plane: it never meets the plane, so "inside the disk extent" means r < R_out at that elevation.

| Observer | Sky covered by the disk, R_out = 18 | 30 | 60 | 100 | 200 | 400 |
| --- | --- | --- | --- | --- | --- | --- |
| 300 r_g | 0.0% | 0.0% | 0.3% | 1.1% | 5.4% | 28.3% |
| 200 | 0.0 | 0.2 | 0.8 | 2.5 | 16.5 | 37.2 |
| 100 | 0.4 | 0.8 | 3.8 | 15.8 | 36.6 | 43.1 |
| **60 (film start)** | **0.6** | 2.2 | 14.9 | 32.4 | **41.3** | 44.6 |
| 30 | 3.0 | 13.6 | 34.6 | 40.3 | 43.8 | 45.3 |
| 14 | 20.7 | 33.5 | 40.1 | 42.2 | 43.8 | 44.5 |
| 6 | 27.6 | 31.4 | 33.9 | 34.9 | 35.6 | 36.0 |
| 3 | 11.4 | 13.3 | 14.6 | 15.2 | 15.6 | 15.8 |
| 2 | 7.1 | 8.3 | 9.3 | 9.7 | 9.9 | 10.1 |
| 1 | 3.5 | 4.1 | 4.6 | 4.7 | 4.9 | 5.0 |

**Re-derived statements** (PHYSICS.md's compact-annulus wording):
- *Captured rays reach the disk only at crossing 1, and only for observers beyond about 14 r_g:* **still true** for every extension tested (captured-ray hits at crossings 2–4: 0 at R_out up to 400).
- *Every higher-order image lies outside the critical curve:* unaffected by the outer radius (a property of the orbit).
- **No inner-disk image is hidden by the extension**, at any order or observer radius at this resolution: from 22° above the plane, the outer disk lies beyond, not in front of, the inner disk; it adds images, never occults existing ones (a thicker or warped outer disk would change this).
- Higher-order images gain modestly: from 0.46–0.55% to 0.77–0.90% of the sky near the hole at R_out = 200.
- Crossings occur to 10⁴–10⁶ r_g: there is no geometric reach limit.

**The production shader against the reference** (`tools/journey01_gpureach.py`, `reach/gpu.json`: the real `lensed_scene` with the disk made transparent, `tools/lens03_gpu.DiskAudit`, against the same directions in float64): crossing presence agrees in 99.97–100% of rays; crossing radius error p99 ≤ 3 × 10⁻⁵ inside 200 r_g, ≤ 4.3 × 10⁻⁴ (0.26 r_g at 600) for 200–600 r_g, ≤ 1.2 × 10⁻³ for 600–2,000 r_g (worst at second crossings near the hole). The production geometry is valid for any disk the physics supports. The crossing-5+ failing case (I10) is untouched.

## 6. Outer material architecture (sections 11, 13)

**Why not stretch.** The accepted D09/D5 field is one 4096² texture spanning 2.08 × the outer radius. Raising `disk_outer_radius` to 200 r_g would coarsen every texel 11× (0.009 → 0.10 r_g), destroying the inner structure refined over ten iterations, and would also move the field's radial normalisation, temperature table and filament records out of their fitted ranges.

**What the generator already is.** The morphology draws filaments at a scale proportional to the local radius (`scale = r/10` times its parameters, `flow_morphology_indexed.glsl`), its time bands are logarithmic in radius, and lifetimes are counted in local orbital periods: the accepted material is **self-similar in radius**. A larger disk therefore needs more texture *range*, not a different texture *law*.

**Candidate implemented: nested radial domains** (`cosmic_engine/disk_domains.py`, opt-in `disk_extent > 0`):
- The inner 6–18 r_g field and material are the frozen control, untouched.
- Outer domains D1 16–54, D2 48–162, D3 144–486 r_g, each about 3.4× in radius, each the same generator with its own seed on its own texture (side `disk_domain_size`, 2048 by default) spanning 2.08 × its outer radius, so every domain has the same texel-to-radius ratio as the inner field at half the side (texel 0.055 r_g at 54, 0.16 at 162, 0.49 at 486).
- The pattern speed keeps the inner reference (1.4 (6/r)^{3/2}: compile-time `FLOW_OMEGA_REF 6` in the domains' generator programs only); filament records and index span the same multiple of each domain's inner radius as the accepted field's (scaled from 6 r_g; the accepted field keeps its constants).
- Each domain has its own filtered thermal material, normalised to the Page–Thorne ring flux by its own ⟨q⟩(r) cubic centred on its radii (compile-time `DOMAIN_PROFILE` in the domains' material programs only). Responses are radiance, so blending neighbours across their overlap (smoothstep in ln r) preserves each ring's mean flux; the inner domain blends out over 16–18 r_g.
- Beyond 18 r_g the effective temperature comes from a 128-sample Page–Thorne table uniform in ln r (the accepted 64-sample 6–19 table, which clamps beyond 19, stays in use inside 18 r_g).
- Scene integration behind `#define DISK_DOMAINS` only: the domains' response maps on texture units 13–15 (free in the line-emission disk modes; the spectral sky owns 26–30, and a first attempt there made every draw fail because a `samplerCube` and a `sampler2D` shared units; `DiskDomains.check_units` now refuses any configuration with a shared unit), the coverage radius `disk_ext_outer`, and the outer ramp.
- Every existing preset compiles exactly as before: defaults of the new macros expand to the original tokens, the domain-only code is behind defines, and the I7 freeze verifies bit for bit.

**Rejected alternatives** (not implemented): stretching the single field (above); a log-polar field (a rewrite of the morphology generator for no gain, since the generator is already self-similar); one domain per octave (more texture units than are free); independently generated outer material with a different law (would introduce a scale discontinuity at the join, which the self-similar continuation avoids).

**Material physics at larger radii** (`tools/journey01_material.py`, `disk/material.json`, the one-zone model):

| Radius | H/r at mean flux | H | Flux multiple for H/r = 0.1 | Filament scale (r/10) ÷ H |
| --- | --- | --- | --- | --- |
| 10 r_g | 0.0077 | 0.08 r_g | 13 | 13 |
| 14 | 0.0104 | 0.15 | **9.7** | 9.6 |
| 18 | 0.0108 | 0.19 | **9.3** | 9.3 |
| 30 | 0.0095 | 0.28 | 11 | 11 |
| 60 | 0.0065 | 0.39 | 16 | 15 |
| 100 | 0.0046 | 0.46 | 23 | 22 |
| 200 | 0.0031 | 0.61 | 40 | 33 |
| 400 | 0.0023 | 0.94 | 73 | 43 |

- **Flux bound X = 10:** justified where it was derived (9.3–9.7 at 14–18 r_g); further out, where gas pressure takes over, the same thickness argument would allow 16–73× contrasts, so the constant bound is *more* restrictive than the physics at large radii. Kept unchanged (phenomenological, and a stronger contrast is not obviously better); a radius-dependent X(r) is a candidate for JOURNEY-01/02.
- **Feature scale:** the self-similar r/10 scale stays about 10 H through the inner disk but grows to 20–40 H at 100–400 r_g. If turbulent structure scales with H, the outer filaments should be 2–4× finer than this continuation draws them. Recorded as the main physical approximation of the outer material; changing it would break the self-similar continuation and needs its own experiment.
- **Lifetimes and timescales:** lifetimes in local pattern periods scale as r^{3/2} like the dynamical time; thermal times (1/αΩ: 44 d at 18 r_g, 4.4 yr at 200 r_g) exceed the film's 12.5 days everywhere beyond about 12 r_g, so the outer material is effectively frozen over the film at any physical clock (section 10).
- The procedural material remains phenomenological; it is not a GRMHD simulation.

## 7. Inner-material preservation (section 12)

`tools/journey01_inner.py`, `tools/journey01_inner_radius.py` (`inner/`):
- **Material level:** the inner field texture and its filtered thermal material map are **byte-identical** (SHA-256) with the disk extended to 60 or 200 r_g and without, at the same material time.
- **Image level:** 2048 × 1024 direct-image views (disk light of the first plane crossing, `ring_view order-1`) at 30 r_g, 14 r_g and the photon sphere; each pixel's first-crossing radius from the production shader's own orbit (the disk made transparent, `DiskAudit`):

| First-crossing radius | 30 r_g | 14 r_g | Photon sphere |
| --- | --- | --- | --- |
| 6–15 r_g | **100% identical** (largest difference 0) | **100%** | **100%** |
| 15–16 r_g | 95.5% | 99.1% | 84% (footprints reaching the 16 r_g join) |
| 16–18 r_g | 0% (by design) | 0% | 0% |

The inner disk's emitted radiance is unchanged wherever its material is unchanged. The only changes inside 18 r_g are in the 16–18 r_g annulus, where the accepted *artistic* 1.8 r_g taper (16.2–18 r_g, coverage falling to zero) is no longer an edge and the first outer domain blends in. Observed images also change through new light: the outer disk's own images, and its glare in the display (section 12); no occultation of inner-disk images occurs (section 5).

## 8. Physical scale table (section 16)

Scenario B, M = 10⁹ M☉ (`tools/journey01_clocks.py`, `clocks/clocks.json`):

| Quantity | Value |
| --- | --- |
| Gravitational radius r_g = GM/c² | 1.4766 × 10⁹ km = **9.871 AU** |
| Gravitational time GM/c³ (1 M) | **4,925.5 s** (1.37 h) |
| Event horizon radius / diameter | 19.74 AU / 39.5 AU |
| Photon sphere (3 r_g) | 29.6 AU |
| ISCO (6 r_g) | 59.2 AU |

| Disk radius | AU | Orbital period (coordinate time) | Period in the gas's own proper time | Orbital speed |
| --- | --- | --- | --- | --- |
| 6 r_g | 59 | 5.3 d | 3.7 d | 0.50 c |
| 9.55 (T_max) | 94 | 10.6 d | 8.8 d | 0.36 c |
| 18 | 178 | 27.4 d | 25.0 d | 0.25 c |
| 30 | 296 | 58.9 d | 55.8 d | 0.19 c |
| 60 | 592 | 166 d | 162 d | 0.13 c |
| 100 | 987 | 358 d | 353 d | 0.10 c |
| 200 | 1,974 | 2.8 yr | 2.75 yr | 0.07 c |
| 400 | 3,948 | 7.8 yr | 7.8 yr | 0.05 c |
| 563 (Q = 1) | 5,557 | 13.1 yr | 13.1 yr | 0.04 c |

The film: 218.78 M of observer proper time (**12.47 days**) from 60 to 0.75 r_g, 217.76 M to the horizon; 300 s of playback, a mean compression of **3,592×**; the material clock advances 54.70 M.

## 9. Observer trajectory and clocks (sections 15–16)

**The trajectory is the marginally bound radial geodesic.** `infall.py` implements τ(r) = (r₀^{3/2} − r^{3/2}) / (1.5√2), i.e. dr/dτ = −√(2/r): conserved energy E = −u_t = **1** (free fall from rest at infinity), u^t = 1/(1 − 2/r), u^r = −√(2/r). The film starts it at r₀ = 60 r_g, where the observer already falls inward at **0.183 c relative to a static observer** (u^t = 1.0345). It is **not** "free fall from rest at 60 r_g" (that would be E = √(1 − 2/60) = 0.983, a different, bound geodesic starting at zero speed). The renderer's frame is the Painlevé–Gullstrand ("raindrop") observer of this geodesic, whose proper time is PG time (`lens01_reference.momentum`: observer (1, −v, 0) in PG coordinates); its tetrad's radial leg is the PG radial direction. Correct terminology for the records: **"radial free fall from rest at infinity (marginally bound), shown from 60 r_g"**. Coordinate time diverges at the horizon; proper time does not.

**Five clocks.** A, Schwarzschild coordinate time t (orbital material, Keplerian Ω = r^{−3/2} per M of t); B, the observer's proper time τ (218.78 M over the film); C, the orbiting gas's proper time, dτ_m = √(1 − 3/r) dt; D, procedural material time `disk_time` = τ/4 (54.70 M over the film); E, playback (300 s).

## 10. Material pattern speed (section 17)

The D09 field turns at **1.4 (6/r)^{3/2} rad per unit of material time** (`flow_field.glsl: flow_omega`, the legacy texture's law), with structure lifetimes counted in local pattern periods. Per M of observer proper time that is 0.35 (6/r)^{3/2}; the Keplerian rate is (6/r)^{3/2} / 6^{3/2} = 0.068 (6/r)^{3/2} per M of coordinate time. **The radial law is Keplerian; the absolute rate is 5.14× faster at every radius** (relative to the gas's own proper time, 3.6× at 6 r_g). Over the film:

| Radius | Orbits, current material clock | Keplerian, per observer proper time | Keplerian, gas proper time |
| --- | --- | --- | --- |
| 6 r_g | 12.2 | 2.4 | 3.4 |
| 18 | 2.35 | 0.46 | 0.50 |
| 60 | 0.39 | 0.07 | 0.08 |
| 200 | 0.06 | 0.01 | 0.01 |

The current clock therefore **overestimates** orbital evolution by about 5×. Mapping material evolution to the observer's proper time is itself an approximation: what the observer sees at one event left different parts of the disk at different coordinate times (section 11), and coordinate time has no global meaning for an observer crossing the horizon. Candidate clocks for I8: (i) Keplerian per observer proper time (`disk_time` ×1/5.14: the inner disk turns 2.4 times during the film, the outer disk at 200 r_g 1% of a turn); (ii) Keplerian per proper time with a cinematic factor chosen for perceptibility, stated as artistic; (iii) per-emission-time evaluation (retarded time, I9). Not selected here: the physical clock makes the outer disk effectively static on screen, and that consequence needs the journey's pacing (JOURNEY-01/02) before a choice. Motion comparisons at the two rates: section 13.

## 11. Retarded emission time (section 18)

Along exact null geodesics (float64 reference paths), the Schwarzschild coordinate time from each disk crossing to the observer, dt = r² / (b (1 − 2/r)) dφ, for sample rays in eight orbital planes; the spread among rays landing in the same radius band is the spread of emission times of light arriving together:

| Observer | 6–18 r_g, direct | 18–60, direct | 60–200, direct | 200–400, direct | first higher-order images |
| --- | --- | --- | --- | --- | --- |
| 60 r_g | 34 M (1.9 d) | 98 M | 240 M | 273 M | spreads ≤ 9 M; delays 49–93 M after the direct light |
| 30 r_g | 36 M | 75 M | 136 M | 193 M | ≤ 3 M |
| 14 r_g | 32 M | 62 M | 133 M | 149 M | ≤ 14 M |

Against the orbital periods (92 M at 6 r_g, 480 M at 18, 2,900 M at 60, 17,800 M at 200): **the inner disk's 32–36 M spread is 35% of an orbit at 6 r_g** (2.3 rad of Keplerian rotation, 12 rad at the current material clock) — already significant for the existing compact disk (the I9 requirement stands). For the outer disk the spread is 1–8% of a local orbit, so **extending the disk does not make the approximation proportionally worse**; it adds absolute delays of up to about 270 M (15 days). Compared with material lifetimes (local pattern periods) the same proportions hold; thermal times (1/αΩ) are longer still. Consequence: a global material time is a better approximation for the outer disk than for the inner disk; the inner disk is where retarded time matters, and it matters more the faster the material clock runs (the 5.14× clock multiplies the visible error). No retarded-time renderer was implemented.

## 12. Matched visual comparisons (sections 19–21)

`tools/journey01_views.py` (`views/`), five candidates under one fixed presentation (I7-DEV: the I6 display, look and fixed exposure, compact glare, 10-bit): **r18** (the frozen control), **r60**, **r200**, **r400** (`disk_extent`, nested domains, the accepted 1.8 r_g ramp) and **r200-sharp** (pixel-footprint truncation). Ten observer states on the film's marginally bound geodesic: 1,000, 600, 300 r_g (the geodesic started further out: views only), 60 (film start), 30, 14, 7, the photon sphere, the horizon, 1 r_g inside. View types: equirectangular 4096 × 2048 with scene-linear arrays (`pano/`); perspective 1920 × 1080 at 65° and 100° forward and 100° rear, extracted from the panoramas because the cinema display works on the whole sphere (`persp/`); image-order isolation (`orders/`, disk light of crossings 1 and 2 and the order map) at 30, 14 r_g and the photon sphere; face-on (inclination 15°) and edge-on (86°) at 30 r_g (`incl/`); native 7680 × 3840 at 30 and 14 r_g with crops located by first-crossing radius from the production shader's own geometry (`crops/`). Montages: `montage-pano.png`, `montage-persp100.png`, `montage-incl.png`.

**Scene luminance relative to the control** (mean, scene-linear, whole sphere):

| State | r60 | r200 | r400 |
| --- | --- | --- | --- |
| 1,000 / 600 / 300 r_g | 1.00 / 1.01 / 1.05 | 1.00 / 1.01 / 1.07 | 0.99 / 0.96 / **0.91** |
| 60 r_g (film start) | 3.02 | 4.80 | 4.77 |
| 30 r_g | 5.32 | 5.37 | 5.36 |
| 14 r_g | 1.46 | 1.46 | 1.46 |
| 7 r_g | 1.04 | 1.03 | 1.03 |
| photon sphere / horizon / 1 r_g | 0.95 / 0.91 / 0.90 | 0.93 / 0.89 / 0.87 | 0.93 / 0.88 / 0.87 |

From afar the 400 r_g disk makes the scene *darker* (0.91 at 300 r_g): its cool outer gas (3,000–5,000 K) occults more of the artistic Milky Way than it adds (the dark ellipse in `montage-pano.png`).

**Apparent sizes** (`views/angular.json`; flat-space estimate of the disk's angular width from 22° above the plane, shadow from the critical curve): from 1,000 r_g the shadow is 0.57° across and the disks 2.1° (R 18), 6.9° (60), 23° (200), 44° (400); from 300 r_g 1.8° against 6.9°, 23°, 67°, 106°; from the film start (60 r_g) 8.1° against 33°, 90°, 147°, 163°.

**Findings.**
1. **Composition changes in kind.** The compact disk is an object in the sky at every state outside 14 r_g. A disk of 60 r_g or more is a landscape: from the film's start the 200 and 400 r_g disks fill the lower hemisphere and the hole sits small within them (`montage-persp100.png`). Inside about 30 r_g the 60, 200 and 400 r_g candidates look nearly identical.
2. **The inner disk is preserved.** Pixel-identical inner-disk light (section 7); in the final display images the inner disk differs only through glare from the outer disk's light (the compact glare spreads it) and the 16–18 r_g join.
3. **Near and inside the hole the extended scenes are darker (0.88–0.95).** Traced with the production geometry: in the darkened pixels the first crossing lies at 19–36 r_g (median 18.9) and the second at 19–150 r_g; none hides an inner-disk image. These rays reached the **sky** in the control and the opaque outer disk now blocks them. The sky carries the accepted *artistic* gain (physically starlight is about 10¹⁴ times fainter than the disk), so the occulted sky outshines the cool, strongly redshifted outer disk seen there. Physically the outer disk would outshine the sky it hides. This is a **presentation conflict exposed by the extension**, not a rendering error (section 13).
4. **Colour is physical.** Scene-linear chromaticity under the observer at 60 r_g is x, y = 0.273, 0.278 (an 11,000 K blackbody is 0.275, 0.282: gas at about 56 r_g, 11,800 K, slightly blueshifted by the 0.18 c infall). From the film's path most of the visible disk is 8,000–12,000 K and reads blue-white; warmer colour (x, y ≈ 0.32, 0.33, about 6,000 K) appears only from beyond about 300 r_g. The I6 look's desaturation narrows the difference further.
5. **Edges.** Sharp against taper at 200 r_g: 0.01–0.12% of pixels change, total light by less than 0.015% (the 4,900 K edge is faint); the few larger single-pixel differences are stars cut by the sharp edge. The edge treatment, decisive for the bright 18 r_g edge, is a minor choice for a large disk; the 1.8 r_g taper is kept as the candidates' default.
6. **Higher orders change modestly.** Second-order disk light gains 25–33% at 14 r_g and the photon sphere, barely changes at 30 r_g; 60 → 200 r_g adds almost nothing (the outer disk's second-order images are thin and dim), consistent with the float64 audit.
7. **Face-on and edge-on.** Face-on: a smooth radial fade from the hot inner disk to the dim edge with continuous spiral structure through the joins. Edge-on (2.1 r_g above the plane at 30 r_g): the compact disk is the familiar thin ring; extended disks become a luminous floor to the horizon with the lensed far side as an arch over the shadow. Here the self-similar texture's weakness shows: filaments near the observer look large and soft (section 6: r/10 ≈ 10–20 H at 30–60 r_g).
8. **Native 8K.** At the join (15–19 r_g) the inner material is identical and the outer domain continues without a seam, but is visibly softer (its absolute texel at 18 r_g is 0.055 r_g against the inner field's 0.009). **Defect:** chains of evenly spaced bright beads along some filaments in the first outer domain near the join (`crops/zoom-join.png`), absent from the accepted inner material and from the far outer material. Probable causes: the domain's filament-record spacing (scaled from the inner field) or its coarser texel; not investigated further in this iteration.

## 13. Presentation reassessment (section 22)

With presentation fixed (I6), the extension exposes three conflicts:
- **Sky gain against disk extent.** The artistic sky gain made sense for a compact disk that left most of the sphere to the sky. With an extended disk the sky is occulted over up to 45% of the sphere from 60 r_g, and near the hole the bright artistic sky behind the outer disk is replaced by the dimmer (physically far brighter than starlight) outer disk, darkening the scene by 5–12%. Options: reduce the sky gain as the disk grows; keep it and accept the effect; or derive the sky's display level from the disk's (a physically ordered relation). Not chosen here.
- **Exposure.** The fixed I6 exposure was set for the compact disk: from 60 r_g the extended scenes are about 5× brighter on average, and the extended disk dominates the frame. The display's compression keeps them viewable (no clipping catastrophe at the fixed exposure), but the hole loses visual dominance. An exposure that follows the journey (fixed per act or slowly adapting) needs its own study.
- **Colour.** Desaturation in the I6 look hides the physical temperature gradient across the outer disk; with a large disk this gradient is one of the main cues of scale.

Candidate R1/I6 variants (exposure per state, sky gain tied to disk light, look saturation) were not rendered in this iteration: the comparisons above use the fixed presentation, as the brief requires initially. Recommendation: first decide the disk extent and the journey's starting distance (section 14), then tune exposure and sky gain together for that composition.

## 14. Journey: initial distance and composition (sections 23–24)

The scale of the object is established only when the disk is seen whole. From the float64 coverage table (section 5) and the apparent sizes (section 12):
- **From 60 r_g (the current start)** a 200 r_g disk already covers 41% of the sky; the observer starts *inside* the disk's extent (above it), so the whole disk is never seen.
- **From 300 r_g** a 200 r_g disk spans about 67° (5% of the sky): seen whole, with room around it. A 400 r_g disk spans about 106°.
- **From 600–1,000 r_g** a 200 r_g disk is a 23–37° object with the shadow below 1°: a good establishing view of the whole system, but the hole itself is not legible.

Recommendation (preliminary): start the journey at about **300–600 r_g** for a 200 r_g disk. On the same marginally bound geodesic the approach from 600 to 60 r_g takes (600^{3/2} − 60^{3/2}) / (1.5√2) = 6,709 M of proper time (382 days): about 31× the current film's 218.78 M, so it requires its own time compression (or a different camera path) and a decision on the four acts. The four acts remain preliminary; nothing was changed in the trajectory or schedule.

## 15. Material motion (sections 17, 19)

`tools/journey01_motion.py` (`motion/`): 1.5 s clips (90 frames at 60 fps, the film's own timeline and shutter, I7-DEV temporal integration) rendered 4096 × 2048 and extracted as 1280 × 720 at 90°, looking 35° below the infall direction; mean frame-to-frame change of scene-linear luminance:

| Disk / observer | Current clock | Keplerian clock (× 1/5.14) | Ratio |
| --- | --- | --- | --- |
| 18 r_g, at 30 r_g | 0.00048 | 0.00017 | 2.8× |
| 18 r_g, at 14 r_g | 0.00151 | 0.00092 | 1.6× |
| 200 r_g, at 30 r_g | 0.00081 | 0.00034 | 2.4× |
| 200 r_g, at 14 r_g | 0.00188 | 0.00118 | 1.6× |

The Keplerian clock reduces apparent change by only 1.6–2.8×, not 5.14×: the rest comes from the observer's own fall (0.18–0.4 c: perspective and aberration change continuously). With a physical clock, the outer disk's apparent motion during the approach would be dominated by the journey itself. Side-by-side clips: `motion/*-current-vs-keplerian.mp4`. The clock scale is an experimental, default-neutral field (`material_clock_scale`, default 1; every preset digest is unchanged).

## 16. Temporal revalidation (section 25)

Targeted only, at native 8K (`views/crops/`): boundary refinement flags the same fraction of pixels with the extended disk as without (0.0135% at 30 r_g, 0.0251% at 14 r_g; the critical-band geometry does not depend on disk extent), and its cost rises by 0.5 s (the field re-evaluation of the refinement samples includes the domains). The motion clips show no temporal artefact specific to the domains at 1280 × 720. Not done: the full TEMPORAL-01 metric suite on the extended disk (flicker, ghosting, keyframe pulse); the field's keyframe interpolation in the domains uses the same mechanism as the inner field.

## 17. Performance and VRAM (section 26)

RTX 3050 4 GB Laptop GPU (GL_RENDERER verified in every run log), I7-DEV:

| | r18 | r60 | r200 | r400 |
| --- | --- | --- | --- | --- |
| 4096 × 2048 frame, 1,000–14 r_g | 4.2–4.9 s | 4.4–5.3 s | 4.7–5.5 s | 4.6–5.5 s |
| 4096 × 2048, 7 r_g / photon sphere / interior | 6.4 / 21.5 / 24.4 s | 6.9 / 23.7 / 26.7 s | 7.2 / 25.1 / 28.1 s | 7.2 / 25.1 / 28.3 s |
| Peak VRAM at 4096 × 2048 | 1,595 MiB | 1,815 | 1,926 | 1,926 |
| 7680 × 3840 frame at 30 / 14 r_g | 8.2 / 8.3 s | – | 8.0 / 8.6 s | – |
| Peak VRAM at 8K | 3,129 MiB | – | 3,460 MiB | – |
| Peak process commit at 8K | 5.15 GiB | – | 5.57 GiB | – |

At 8K the extended disk costs almost no frame time: field updates +0.4–0.5 s, boundary refinement +0.5 s, offset by a scene pass 1 s cheaper (fewer rays reach the sky). Domain initialisation (morphology calibration and material maps for three domains) about 30 s per process. The binding constraint is **VRAM**: +330 MiB at 8K, leaving about 640 MiB of the 4 GB. A fourth domain or cooler spectral nodes (section 4) would need measuring first. Frame times include display and readback; they are offline throughput, not interactive frame intervals.

## 18. Production integrity: source retention (section 27)

The TEMPORAL-01/03 trial's provenance recorded a dirty tree (hashes of modified files only): the exact source of a production frame could not be rebuilt from the repository. Proposed for I8 (not implemented here): a production run refuses to start on a dirty tree unless given `--snapshot`, which writes the full diff against the recorded commit (`git diff --binary HEAD`) and the untracked source files into the run's provenance folder; the manifest records the commit, the diff's hash and the snapshot's path, and a verifier rebuilds the tree in a temporary worktree and re-renders a recorded frame bit for bit. Hashes then identify the source; the snapshot retains it.

## 19. Outer-edge diagnostics (section 14)

`disk_edge_exact` is retained unchanged (the accepted exact-edge footprint for the compact disk). The extended candidates move the edge with `disk_ext_outer` and keep the same coverage function (`lens_disk_coverage`, its ramp now a macro: 1.8 r_g by default, about 10⁻³ r_g for `sharp`).

Kinds of boundary, as implemented:
- **Physical truncation**: none is modelled. A thin disk physically ends where it becomes self-gravitating (about 560 r_g here, section 3) or where its supply ends; no candidate reaches that radius.
- **Smooth change in emissivity**: Page–Thorne emissivity falls continuously (T ∝ r^{−3/4}); no artificial change is applied.
- **Computational cutoff**: the disk's coverage ends at R_out; nothing beyond is evaluated (the domain maps end at 486 r_g).
- **Artistic taper**: the 1.8 r_g linear coverage ramp.

**Photometry** (`disk/edge.json`; luminosity at infinity in the ramp's band, half removed):

| R_out | Luminosity inside R_out | Removed by the 1.8 r_g taper (share of the rendered disk) |
| --- | --- | --- |
| 18 (control) | 28.6% | **7.5%** |
| 60 | 69.6% | 0.54% |
| 200 | 89.2% | 0.05% |
| 400 | 94.3% | 0.013% |

The taper, a noticeable artistic loss for the compact disk, is photometrically negligible for a large disk; the sharp edge differs by at most 0.015% of the frame's light (section 12). **Leakage**: the float64 crossing radii agree with the production shader to ≤ 4 × 10⁻⁴ relative to 600 r_g (section 5), i.e. ≤ 0.08 r_g at 200 r_g, well inside the 1.8 r_g ramp; at the sharp edge, single-pixel star leakage along the edge line is the only difference observed. **Footprint integration**: footprints are integrated against the same coverage function; footprints straddling the edge give partial coverage as before. **Occultation**: the outer edge never occults inner-disk images from the film's path (section 5). **Higher-order images of the edge**: second-order disk light changes by less than 3% between R_out 60 and 200 (section 12); the edge's higher-order images are thin arcs near the critical curve. Not done: a dedicated sharp-edge leakage test at 8K with grazing views; the photometric table assumes a linear ramp.

## 20. Regression (section 27)

Raw logs: `regression/`.

| Suite | Result |
| --- | --- |
| CPU suite | **199 passed**, 63 skipped (GL tests without the GL flag), exit 0 (`cpu.log`) |
| Conventional full GL suite, after the shader changes | **255 passed**, exit 0 (`gl-check-1.log`; before the JOURNEY GL test was added) |
| Process-isolated GL suite (every test file in its own process) | **262 passed** in 35 files (255 + the 7 JOURNEY tests), no failures, no native crashes (`isolated/`; the runner's summary lines are empty because `-q` was passed twice, so the totals were counted from the progress lines) |
| JOURNEY-01 freeze (I7-DEV b07f80e5d2531d55, I6-REF, 12 matched renders) | **exact** (`freeze-journey01.log`) |
| TEMPORAL-01/03, /02, /01 freezes | **exact** |

New tests (`tests/test_journey01.py`): radial flux against Page–Thorne and the 28.5% share; domain selection, outer profile normalisation and scene defines; reach (a far ray crosses the plane beyond 200 r_g); and a GL test (an extended disk renders finite, brighter, and leaves the inner material map's hash unchanged).

## 21. Candidates and recommendation (section 28, item 21)

**No disk is selected; I8 is not closed.** Proposed, for the review:
1. **Preferred physical candidate: R_out = 200 r_g** with nested domains and the 1.8 r_g taper. It holds 89% of the luminosity at infinity and 92% of the visible light; its edge (4,900 K) stays inside the validated spectral basis with margin; it costs about 330 MiB of VRAM at 8K and no meaningful frame time; it is well inside the self-gravity radius (563 r_g), so the edge is a modelling choice, stated as such.
2. **R_out = 400 r_g** is physically better motivated as "the whole thin disk" (99.4% of the visible light; the edge near Q ≈ 2) but needs cooler spectral nodes (edge 3,000 K, lower when redshifted) and was rendered with the spectral basis outside its validated domain; it is not recommended until that extension is made.
3. **R_out = 60 r_g** is a smaller change but leaves the journey's start at the edge of the disk.
4. **The compact 18 r_g disk** remains the accepted control.

Next experiments (JOURNEY-01/02, proposed): (a) remove the beading in the first outer domain and match its absolute detail at the join; (b) H-scaled outer feature size and a radius-dependent flux bound X(r), compared with the self-similar continuation; (c) presentation for the extended disk: sky gain tied to disk light, exposure per state, look saturation; (d) the establishing distance (300–600 r_g) and the corresponding time compression; (e) the material clock (Keplerian per proper time, or a stated cinematic factor); (f) cooler spectral nodes if 400 r_g is wanted.

## 22. Limitations

- The outer disk uses the inner material's self-similar continuation: its feature scale (r/10, 20–40 H at 100–400 r_g) is a phenomenological choice; the procedural material is not a GRMHD simulation.
- The one-zone α disk (α = 0.1, gas + radiation pressure, electron scattering + Kramers) is uncertain by factors of order unity in the outer disk; observed AGN disks appear larger than thin-disk predictions (microlensing).
- The disk is geometrically thin and opaque in the renderer; a flared or warped outer disk would change occultation (the observer at 22° above the plane is not grazing).
- Retarded emission time is not implemented (section 11); the global material clock remains 5.14× Keplerian (section 10).
- The 400 r_g candidate was rendered outside the validated spectral domain.
- Perspective views are extracted from 4096 × 2048 panoramas (11.4 px/deg); the 65° views are upsampled.
- No headset validation; no full-film or production render was made; nothing was uploaded.

## 23. Restoring the baseline

Every change is opt-in: `disk_extent` (default 0), `disk_domain_size`, `disk_outer_edge` and `material_clock_scale` (default 1) leave every preset's digest and the I7 freeze bit-identical. To remove the candidate code entirely: `git checkout 114118c -- cosmic_engine` (the TEMPORAL-01/03 commit), or revert the JOURNEY-01/01 commits.
