# Physics and approximations

Phase 0 waves are a procedural graphics demonstration. Their center, radius and color are artistic functions of pixel position and elapsed time. They carry no physical units or astronomical interpretation.

In Phase 1, the distribution of stars, their warm and cool color palette, and the spiral galaxies are artistic. They use no star catalogue, calibrated color temperatures or photometric units. Nearby dust uses distance to the viewing ray and procedural noise to approximate the appearance of diffuse clouds. Scene distances have arbitrary units. The dust model omits absorption, scattering and radiative transfer.

## Phase 2 black hole preview

Local distances use gravitational radii, r_g = GM/c². The preview represents the far-field Schwarzschild shadow as a Euclidean occluder with radius 3√3 r_g, the critical photon impact parameter. The radius of the event horizon is 2 r_g. A foreground disk surface can cover part of the silhouette. The proxy darkens every ray from camera positions inside it, so close approaches and interior views are outside the model's useful range. [Perlick and Tsupko, black hole shadow review](https://arxiv.org/abs/2105.07101)

The disk is an emitting plane with an inner radius of 6 r_g, the Schwarzschild innermost stable circular orbit. Its Newtonian thin-disk flux profile is proportional to x⁻³ (1 − x⁻¹ᐟ²), with x = r / (6 r_g). The normalized flux peaks at x = 49/36 and its fourth root drives an artistic visible palette. The texture rotates at 1.4 (6 r_g / r)³ᐟ² radians per preview second, using a Keplerian radial dependence and an artistic time scale. [Shakura and Sunyaev, thin accretion disk model](https://ui.adsabs.harvard.edu/abs/1973A%26A....24..337S/abstract) · [Schwarzschild ISCO review](https://doi.org/10.1007/s41114-019-0020-4)

Noise and filaments approximate the appearance of plasma structure. The outer taper, brightness and palette are artistic. The shader omits finite thickness, fluid or magnetic dynamics, gravitational lensing, multiple images, Doppler beaming and redshift. A camera exactly in the disk plane sees no surface from this infinitesimally thin model.

## Phase 3 Schwarzschild ray tracing

Spherical symmetry confines each ray to a plane through the center. With distances in r_g and u = r_g/r, the shader solves u″ = 3u² − u in the orbital angle. The first integral is (u′)² + u² − 2u³ = 1/b², where b is the conserved impact parameter in r_g. A static observer supplies the local view angle α from the outward radial direction. The initial derivative is −cos(α)√(1 − 2/r₀)/(r₀ sin(α)), with r₀ expressed in r_g. The photon sphere is at 3 r_g and the critical impact parameter for rays from infinity is 3√3 r_g. [Gralla, Holz and Wald, black hole shadows and rings](https://doi.org/10.1103/PhysRevD.100.024018) · [Perlick and Tsupko, shadow review](https://arxiv.org/abs/2105.07101)

The fast preview uses explicit midpoint integration with steps up to 0.12 radians and linear interpolation at disk crossings. Schwarzschild mode uses fourth-order Runge–Kutta with steps up to 0.025 radians and cubic Hermite interpolation at crossings. Both shrink steps when u changes rapidly. Rays end at u = 0 for escape, u = 0.5 for capture, or an iteration limit of 224 or 1152 steps. Unresolved rays contribute only any disk light already encountered. The near-radial case uses the radial escape or capture direction. The validation compares GPU deflections against independent quadrature and checks capture, escape, the circular orbit and weak-field bending.

At each crossing of the thin disk plane the shader checks the emitting annulus. An opaque hit can hide later crossings. A later crossing that reaches the emitting annulus can produce a higher-order image in another part of the view. The disk uses the original artistic emission, with no redshift, Doppler boosting or light travel time. Background sampling uses the escape direction, including for the artistic dust. The pixel footprint is estimated from the incident ray, so extremely narrow arcs and highly distorted stars can alias. Close to the critical curve, coarse steps and finite GPU precision can shift or lose higher-order images. At or inside the event horizon the preview returns black. Infalling observer frames and interior visualization are later milestones.

## Phase 4 freely falling observer

The infall scene uses Schwarzschild spacetime with the local frame of an observer dropped from rest at infinity. Units are r_g = GM/c² and t_g = GM/c³. For this radial path dr/dτ = −√(2/r), so r(τ) = [r₀³ᐟ² − 3√2 τ/2]²ᐟ³. Starting at r₀ = 30, the horizon is reached at τ ≈ 76.126 t_g. The preview ends at 0.75 r_g and holds the final rendered state. [Hamilton and Lisle, Painlevé–Gullstrand free-fall frame](https://arxiv.org/abs/gr-qc/0411060)

The local frame uses ingoing Painlevé–Gullstrand time to initialize a past-directed ray, with unit frequency at the observer. Set v = √(2/r), and let c be the cosine of the angle from outward radial in that frame. The ray has past-directed radial momentum v + c, angular momentum magnitude L = r√(1 − c²), and reversed (future-directed) Killing energy q = 1 + vc. The shader initializes the same orbit equation with u′ = −(v + c)/L. This incorporates aberration without applying a separate screen warp. Rays traced backward from the interior can cross the horizon outward and reach exterior emitters. The renderer sources light only from the exterior disk and sky, and terminates at the inward past-ray horizon to exclude light from a white-hole region. [Hamilton and Lisle, Painlevé–Gullstrand free-fall frame](https://arxiv.org/abs/gr-qc/0411060)

The sky uses frequency ratio g = ν_obs/ν_em = 1/q. The disk uses the frequency in a Keplerian circular emitter's frame, obtained by contracting its four-velocity with the ray momentum. The corresponding speed relative to a local static frame is 1/√(r − 2). The shader applies an approximate hue shift to the existing RGB palette and scales specific intensity by g³ with a preview cap at g = 4. The inputs contain no calibrated spectra, and the render omits retarded emission time, interior emission, tidal deformation and matter dynamics. [Skylight, relativistic intensity transport](https://doi.org/10.1093/mnras/stac1857)

### Exterior sky seen from inside

For this radial observer, Cunningham's equation 14 gives b/r = sin(α)/(1 + √(2/r) cos(α)), where α is measured from outward radial. The edge of the direct observer-side exterior sky has b = 3√3. GPU tests use a uniform sky with no disk contribution and verify sky visibility half a degree on either side of the predicted boundary, plus the redshift along the outward axis. [Cunningham, optical appearance near and inside a Schwarzschild black hole](https://doi.org/10.1103/PhysRevD.12.323)

| Radius in r_g | Exterior sky half-angle | Outward-axis frequency ratio |
| --- | ---: | ---: |
| 2.00 | 137.90° | 0.5000 |
| 1.00 | 126.73° | 0.4142 |
| 0.75 | 122.54° | 0.3798 |

This checks the observer-side sky boundary and the axial frequency shift. Detailed color and intensity remain limited by the artistic palette, brightness cap, and lack of calibrated source spectra. The scene omits light from a second asymptotic region and from material inside the horizon.
