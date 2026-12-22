# Physics and approximations

The [finite-observer lensing audit](LENS-01-01.md) derives the initial past null momentum and documents the regimes verified against independent orbit quadrature. The infalling sky boundary is continuous at the horizon. The GPU resolves ordinary directions accurately but can misidentify exterior sources on nearly critical trajectories. Static previews omit the physical intensity shift. The infall RGB transform is a bounded presentation of frequency shifts. The emitter model assumes one illuminated exterior and a common disk time for all intersections.

LENS-01/01 accuracy regimes, measured against the float64 reference on the RTX 3050: ordinary escape directions within 0.0007° at p99 and 0.015° at worst; shadow radius within 0.00018°; disk images of orders 1–4 within 0.00014°. Errors above one 8K pixel occur only within about 10⁻³ rad of the critical curve. They are float32 rounding amplified by the logarithmic divergence of the deflection, dφ/db ≈ −1/(b − b_c). Smaller steps and larger budgets do not remove them, and there the pixel-footprint error is about a hundred times larger. The broad glow beside the shadow is the falling observer's g³ factor; lensing alone conserves surface brightness. Its blue colour is the RGB hue approximation. Near the critical curve, stars become arcs through genuine lensing: radial compression of 19–1,100 times within 2.5°. The star filter still uses the unlensed pixel footprint. [Audit, sections 6, 12 and 16](LENS-01-01.md)

LENS-01/02 lens-aware footprints (experimental mode, off by default). The pixel footprint is carried through the lens map. In the observer's radial frame, the observer-to-source Jacobian is diag(dPhi/dalpha, sin Phi / sin alpha). Its radial factor comes from the launch sensitivity w = du/dalpha, integrated beside the accepted RK4 orbit with w'' = (6u - 1) w, plus the escape-event correction dPhi/dalpha = -w/u'. Within 1e-4 rad of the critical curve the strong-deflection asymptote Phi = C(r) - ln(alpha_c - alpha) takes over. The diffuse sky is averaged over the mapped pixel with the observer-plane measure; surface brightness is not multiplied by magnification. Near the critical curve the average is taken along a log-linear map anchored on the exact critical direction, and parts of a pixel beyond the curve contribute nothing. Stars are treated as unresolved point sources. Real stars are microarcseconds to milliarcseconds across, far below an 8K pixel. The production star profile becomes an artistic observer-plane point-spread function, mapped to the source plane. An image therefore keeps that function's size and carries magnified flux mu F (DNGR's point-star treatment, here in the backward direction). The 'finite' variant instead treats the profile width as a physical source size and lets images stretch. Where a pixel's mapped footprint covers more star cells than the walk reaches, the remainder uses the layer's measured mean radiance. That is the converged value of an unresolved star field, and the estimate stays unbiased. Approximations: the frequency factors (g^3, RGB hue, cap) use the pixel centre's g; linearity is assumed where the radial slope changes by under 3% across the pixel; the tangential factor is bounded below by its spread at Einstein-ring caustics; and float32 arithmetic is used throughout. [Report](LENS-01-02.md)

LENS-01/03 lensed disk footprints (experimental `lens_disk` modes, off by default). A thin-disk crossing of order k lies at the orbit angle phi_k where the disk normal N is perpendicular to e(phi, psi) = cos phi r + sin phi t(psi). That angle depends only on the orbital plane (psi), never on the launch angle alpha. So the crossing point P = e/u has dP/dalpha = -(w/u^2) e, with the same integrated sensitivity w as the sky. Its psi derivative has three parts: the plane's rotation (sin phi_k n / u), the crossing's motion along the orbit (dphi_k/dpsi = -sin phi_k (N.n)/(N.e_phi)) and the radius change along it (u' from the Hermite interpolant of the accepted RK4 states). |N.e_phi| is the disk-plane component |plane|, so grazing rays make dphi_k/dpsi large. The pixel's two screen footprint vectors map through dalpha = p.e_alpha and dpsi = (p.n)/sin alpha to a parallelogram on the disk, in disk coordinates (r_g). That parallelogram drives the texture derivatives, the edge widths and the tap layout. Linearity across the footprint is measured, not assumed. The second variation v = d^2u/dalpha^2 is integrated beside w (v'' = (6u - 1) v + 6 w^2), which gives kappa_alpha = R_alpha |v/w - 2w/u|, the relative change of dP/dalpha across the footprint's half-extent. kappa_psi is the crossing-angle change across it. Approximations:
- The edges are averaged over a uniform radial spread equal to the footprint's radial extent (a box average): the sharp inner edge becomes a linear ramp, and the source's 1.8 r_g outer ramp is averaged through its antiderivative.
- The frequency factor uses the centre ray's g. Evaluating it per tap changed the second-order error little in the references.
- The emission is evaluated at taps along the footprint's major axis. Each tap is hardware-filtered over its share of the parallelogram, and only the taps on the annulus are averaged.
- Samples whose kappa exceeds a threshold are re-rendered as 4 x 4 sub-samples in a second pass.
- Order changes inside a footprint (a neighbour escaping or captured before phi_k) are not modelled by the linear map; the second pass resolves them statistically.
[Report](LENS-01-03.md)

RING-01/01 shadow and photon-ring structure (audit; non-default diagnostic views `ring_view`). The film path draws no artificial ring. Around the shadow it shows the direct disk image, the second-order disk image (resolved at 8K), a sub-pixel third-order line (0.13–0.43 px wide, 0.006–0.04° outside the critical curve), hair-thin orders ≥ 4, and the lensed sky compressed against the curve; bloom then widens the brightest of them. The critical curve is the edge of capture at the observer's critical angle (Perlick and Tsupko for static observers, aberrated for the falling one; LENS-01/01). It is not at the photon sphere's coordinate radius, and it emits nothing.
- **Shadow:** no ray of about 2 million per observer is misclassified, for 13 observers from 60 to 0.75 r_g.
- **Strong deflection:** float64 quadrature shows the separation from the curve and the angular width of successive disk images shrinking by e^(−π) per order (Darwin; Bozza 2002, eq. 78; Johnson et al. 2020, eq. 12) from order 3 on, for the finite-distance, radially falling observer and inside the horizon. Low orders depart from it.
- **Order counting:** the renderer counts geometric crossings of the disk plane (the k-th crossing at φ_1 + (k − 1)π). Because the disk is opaque and thin, an order is visible only where earlier crossings missed the annulus. Flux ratios between orders are therefore model-dependent, not the universal e^(−π) of optically thin rings (Gralla, Holz and Wald 2019; Johnson et al. 2020).
- **Truncation:** every crossing is evaluated, so no order is truncated.
- **Exact edge (experimental):** for a straight edge across a linear footprint, the inner-edge coverage is the trapezoid CDF of the sum of two uniform variables. [Report](RING-01-01.md)

RING-01/02 higher-order radiance integration (experimental; references and the non-default graded modes).
- **Reference integrals.** Closed-form float64 Schwarzschild orbits give u(φ) in Jacobi elliptic functions of the cubic (du/dφ)² = 2u³ − u² + 1/b², with the complementary modulus computed from 1/b² − 1/27 without cancellation. A ray's orbit depends only on its launch angle α for this radially falling observer. Each pixel is integrated along lines in α, split at the geometric breakpoints of every crossing's emitting interval (r_k = 6, 16.2, 18 r_g; the critical point). Each piece is integrated in the strong-deflection coordinate log|α − α_c|, with the renderer's own thin-ray emission and compositing. Measured uncertainty is ≤ 0.4% per pixel.
- **Wording.** "Crossing k" is the k-th disk-plane crossing of the backward ray, a geometric event at φ_1(ψ) + (k − 1)π. A radiative image of order n = k − 1 is visible only where earlier crossings miss the opaque annulus. With this 6–18 r_g disk, captured rays reach the annulus only at crossing 1, and only for observers beyond about 14 r_g. Every higher-order image lies outside the critical curve.
- **The e^(−π) law is asymptotic.** It holds from crossing 3 on, and it fixes widths, not flux ratios (g³ and visibility differ per crossing).
- **Renderer precision.** The float32 RK4 geodesic (h ≤ 0.025) places crossing-4 radii to 2.5–10 texels outside the horizon, and crossing-3/4 radii to 4–10 / 80–190 texels inside it. The error is rounding inside the step, amplified by e^π per half-turn: smaller steps increase it and compensated summation of the state and angle leaves it unchanged.
- **Graded sub-sampling** (`lens_disk=line-emission-xg-exact`). Samples within the third-order band (from α_c to a tabulated reach, 1.6–4 px at 8K, `cosmic_engine/data/ring_graded.json`) are integrated by strips spaced geometrically from the critical point, with exact trapezoid weights. The sky is integrated once over the parent footprint and weighted by the strips' mean transmission. [Report](RING-01-02.md)

RING-01/03 float64 orbit tables (experimental; the non-default `line-emission-xgt*-exact` modes).
- **What the table is.** A numerical representation of the same Schwarzschild orbits, not a new approximation.
- **Coordinates.** For each observer state, u = 1/r and three derivatives are tabulated over l = ln δ, where δ = α_c − α > 0 on the escaping side. They are:
  - ∂u/∂φ;
  - ∂u/∂l, giving du/dα = −(∂u/∂l)/δ;
  - ∂²u/∂l², giving d²u/dα² = (∂²u/∂l² − ∂u/∂l)/δ².
  - **The rows:** a plain block, φ, for the incoming leg, and a sheared block, φ + l, for the departing leg, where strong deflection makes u a function of φ + ln δ.
- **Source.** Entries come from the closed-form float64 orbit (central differences of it for the derivatives), are stored as float32, and are read with bilinear float32 weights.
- **Termination.** φ_end(l) is tabulated separately, so no cell spans an escape.
- **Precision of δ.** δ is taken from each graded strip's distance to the critical point, never from a float32 α − α_c difference.
- **Measured accuracy** at eleven radii:
  - crossing radii within 0.11 disk texel at p95 for crossings 1–7;
  - du/dα within 10⁻⁵ at crossings 2–5;
  - d²u/dα² unreliable at crossing 1 (true value about 0) and at crossings 6–7, whose images are below 10⁻⁵ px.
- **Scope.** Only escaping graded sub-samples use the table, with H3: all their crossings. Captured rays keep RK4. With the table on, captured graded sub-samples stop once inside 5 r_g moving inward, where no counted crossing remains. [Report](RING-01-03.md)

Iteration 09 separates the artistic intermittent share from the intended radial flux law. The component means are estimated once per seed. Annular and time-averaged flux can differ from the intended profile. Mean matching supplies a brightness convention. Radiative equilibrium, vertical transport and retarded emission times are outside this model. The shutter integrates scene-linear radiance over an observer exposure in film time. [Measurements](DISK-01-09.md)

Phase 0 waves are a procedural graphics demonstration. Their center, radius and color are artistic functions of pixel position and elapsed time. They carry no physical units or astronomical interpretation.

In Phase 1, the distribution of stars, their warm and cool color palette, and the spiral galaxies are artistic. They use no star catalogue, calibrated color temperatures or photometric units. Nearby dust uses distance to the viewing ray and procedural noise to approximate the appearance of diffuse clouds. Scene distances have arbitrary units. The dust model omits absorption, scattering and radiative transfer.


## SCIENCE-01 / 16 recombination and bound-free opacity (analysis only; presets unchanged)

Details: [SCIENCE-01-16.md](SCIENCE-01-16.md); /15 clarifications in [SCIENCE-01-15-clarifications.md](SCIENCE-01-15-clarifications.md).
- **Model.** The /15 columns, flux, heating and joint Newton solution, plus LTE ionisation of H (X 0.70) and He (Y 0.30) with charge neutrality at every Newton step. 60 hydrogen levels with Hummer-Mihalas occupation probabilities; kappa_es = 0.034 n_e/n_e,full m^2/kg in the transfer, Compton term, gas energy and radiation force. Free-free 3.7e8 T^-1/2 n_e sum Z^2 n nu^-3, Gaunt 1. Bound-free: H I and He II hydrogenic with Menzel-Pekeris/Seaton Gaunt factors (n = 1 exact, threshold 6.303 Mb), He I Opacity Project fits, H- from John (1988). Kirchhoff emission with one stimulated factor; Milne relation to 7e-15. Every threshold lies on a frequency-cell face.
- **Controls.** A fully ionised (= /15), B ionisation only, C = B + hydrogen bound-free, D = C + helium bound-free, N = D + H-.
- **Coverage.** Numerical acceptance is separate from physical coverage. Credible domain (H- at most 10% of the absorption and at most 10% of the light from gas below 7,000 K in four views): 6.1-100 r_g (skin70), 6.1-108 (skinmu), 6.1-93 (none-C1). It leaves 45-52% of the solved light at the opening outside, and 0.5-0.8% at the last frame. LTE is doubtful inside it: estimated n = 2 and 3 populations are 2-3.4x LTE at 7-43 r_g in skin70.
- **Effect.** Ionisation alone changes the light by at most 3% where all controls pass. Hydrogen bound-free opacity lets the photosphere absorb the disk's own ultraviolet light: cool layers warm (68 r_g: 7,700 -> 10,900 K), hydrogen stays ionised, and Compton exchange falls from 0.105 to 0.024 F0 at 14 r_g. E rises by 26-114% at the last frame against /15. The heating law stops mattering (skin70, ramp against uniform at the last frame: -30.4% -> -0.4%; still within 6% in the band with a tenth of the hydrogen opacity). E/P - 1 stays +4.7 to +13.9%.
- **Omitted.** Non-LTE, metals, line blanketing, molecules, density response (force residual up to 0.6 g at tau_es 1-10, 6.3 r_g). Two thermal states exist in a few thin layers at the foot of the hot skin, with at most 0.04% effect on the light in skin70 and 0.8% in skinmu.
- **Status.** Keep the prescribed source in the film, labelled, and E as the geometric reference. Next I9 decision (not started): let the density respond to the solved temperature and opacity, or close the physical-source question.

## SCIENCE-01 / 15 Compton exchange in the atmosphere (analysis only; presets unchanged)

Details: [SCIENCE-01-15.md](SCIENCE-01-15.md); /14 clarifications in [SCIENCE-01-14-clarifications.md](SCIENCE-01-14-clarifications.md).
- **Model.** The /14 columns, flux and free-free opacity, plus angle-averaged thermal Compton exchange in the diffusion limit: change per scattering K[n] = y^-2 d_y{y^4 [th t d_y n + th n(1 + n)]}, y = h nu/kT_eff, th = kT_eff/m_e c^2, t = T/T_eff, n = c^2 J/2h nu^3. The emissivity kappa_es (2h nu^3/c^2) K enters the transfer equation and the same discrete sum cools the gas: q = 4 pi int kappa_a (B - J) dnu + C.
- **Discretisation.** Frequency flux th y^4 [n+ (1 + n) + b (n+ - n)], b = 1/(exp(dy/t) - 1): exact Planck and Bose-Einstein equilibria, photon number conserved to rounding. Newton solution for J and T at every depth.
- **Validity and omissions.** theta_e << 1, h nu << m_e c^2; no Klein-Nishina reduction; fixed density; LTE; no bound-free, lines or metals; independent slabs.
- **Effect.** With Compton exchange the original uniform heating gives a finite, converged atmosphere on every fixed column and radius solved (387 states over five structures; emergent flux within 7.1e-6 F0 and local balance within 2.1e-8 F0 where T_eff >= 1e4 K); at zero coupling it fails as in /14, and T_top scales as 1/lambda. Supported domain 6.124-72.68 r_g (theta_e <= 6.1e-4); only the innermost 0.003 r_g is relativistic, in gas already excluded as too cool. Uniform heating leaves the skin above tau_es 0.01 out of force balance (up to 2.4 g). The /14 gap between heating controls does not close for skin70 (rho/ramp at g = 7: 1.77 -> 1.74): the ramp withholds heat from the photosphere itself (tau_es < 2.4), while uniform and rho agree within 7%. Film, last frame, uniform heating: skin70 E/E0 0.669 and E/P - 1 +12.95% (ramp 0.466, +14.25%), skinmu 0.520 and +6.56%, none-C1 0.497 and +4.41%. Compton exchange changes the stills by <= 3 codes against /14 for the same heating law. V integration repaired (path step; table source read at equal column fraction): the published /14 V/E values were 0.4-0.8 points too low; now V/E - 1 at the last frame is +0.83% (skin70), +7.91% (skinmu), +0.21% (none-C1) under uniform heating, and hardly depends on the heating law (<= 0.16 points).
- **Status.** Keep the prescribed source in the film, labelled, and E as the geometric reference. The uniform-heating Compton source is the first that closes the energy budget without an arbitrary control; use it only as a labelled comparison source. Next I9 decision (not started): add bound-free opacity to the same solver (hydrogen alone is 1.0-1.8 x free-free at 550 nm in the photosphere), or close the physical-source question.

## SCIENCE-01 / 14 thermal balance of the atmosphere (analysis only; presets unchanged)

Details: [SCIENCE-01-14.md](SCIENCE-01-14.md); /13 clarifications in [SCIENCE-01-13-clarifications.md](SCIENCE-01-13-clarifications.md).
- **Model.** Fixed /12 density columns, one-sided F0, the /13 continuum. Local balance 4 pi int kappa_a (B - J) dnu = q(m) and F(m) = int_m^m0 q. For free-free gas the emission per mass is A rho T^1/2 with A = 4.3401708e13 (SI), hence T >= (q/(A rho))^2.
- **Heating.** Uniform q0 = F0/m0 (reference); controls w = rho/(rho + rho_t) with T_s = 1e6 K and w = min(1, mu/0.01), normalised to F0. Sensitivity tests, not heating prescriptions.
- **Omitted and measured.** Compton exchange C = kappa_es/(m_e c^2) int 4 pi J [4kT - h nu (1 + J c^2/(2 h nu^3))] dnu; hydrostatic residual at the new temperature. **Omitted:** bound-free, lines, metals, non-LTE, partial ionisation.
- **Effect.** Uniform heating is inadmissible for the free-free continuum: T >= (q0/(A rho))^2 diverges in tenuous gas at every radius and structure (mass above 1e6 K 1.1e-7 to 2.7e-3), although the global flux still closes. Two controls that move <= 0.5% of the power close the budget at all radii solved (surface 6.5e-4, depth 6.7e-4 F0, worst layer 8.1e-3), removing the /13 flux defects. The balanced optical flux is 28-50% of a T_eff blackbody (550 nm, 14.149 r_g); visible light agrees between controls within 4%, but the infrared that Doppler shifts bring into the film does not for skin70 (2 um 0.67 against 0.53). Film: E_new/E0 0.25-0.64; skin70 last-frame E/P - 1 +16.53% -> +12.92% (rho) / +14.24% (ramp), skinmu +7.29% -> +6.50 / +6.59%, none-C1 +5.04% -> +4.40 / +4.46%. V/E - 1 at the last frame falls slightly and agrees between controls (skin70 +1.06% -> +0.46 / +0.41%; skinmu +8.98% -> +7.56 / +7.80%). Omitted Compton exchange amounts to 0.21-0.25 F0 (reduced columns) and 1.3-3.7 F0 (C = 1), would cool the rho control's hot layers and warm the ramp's cold ones, and removes the divergence.
- **Status.** Keep E as the geometric film reference with the prescribed source labelled as such; adopt no spectrum from /13 or /14. Next I9 decision (not started): include Compton exchange in the coupled transfer and energy equations, uniform heating first, or stop pursuing a physical source for the film.

## SCIENCE-01 / 13 escaping spectrum of the solved atmospheres (analysis only; presets unchanged)

Details: [SCIENCE-01-13.md](SCIENCE-01-13.md); /12 clarifications in [SCIENCE-01-12-clarifications.md](SCIENCE-01-12-clarifications.md).
- **Model.** Static plane-parallel half slabs at the /12 grey temperature and density (LTE emission, no radiative equilibrium): dtau = (kappa_a,nu + kappa_es) dm, S = (1 - eps)J + eps B, no incident light, midplane reflection; Feautrier second order, block Thomas, exact formal integral. Grey Kramers kappa_a = 6.4e18 rho T^-3.5 SI; free-free fully ionised H/He (X 0.70, Y 0.30, Gaunt 1, n_e = 0.85 rho/m_p, sum Z^2 n = rho/m_p), 3.7e8 T^-1/2 n_e sum Z^2 n nu^-3 (1 - e^-h nu/kT) cgs; coherent isotropic electron scattering, kappa_es 0.034 m^2/kg. Outside the model: cool annuli (T_eff < 1e4 K, masked), partial ionisation, bound-free edges, lines, metals, Comptonisation.
- **Film use (analysis only).** Frozen P0 and E0 values multiplied by the band ratio Y[g^3 I_nu,em(nu/g; r, u)] / Y[prescribed](r, u, g) from 33 solved radii (110 wavelengths 10-12,000 nm, ln g to ln 12); raw, flux-normalised (shape) and cool-masked variants. V on selected rays from independent local slabs (an approximation to multidimensional scattering).
- **Effect.** The solved spectra (free-free + electron scattering, Feautrier, fixed /12 temperature) fail energy closure in every case (free-free C = 1 +36-40% from hot deep layers; reduced columns 0.47-1.06 x F0, grey 0.12-0.99); they are not diluted blackbodies (free-free fits 8-21% rms) and darken less toward the limb (b ~ 1.5-1.75 at 550 nm against 2.06). Optical free-free light thermalises near tau_es 1-3, the bolometric light at tau_es 12-90; the /12 one-zone tau* tracked only the uniform profile. In the film the solved spectra lower E/P - 1 in every case: film mean by 0.08-0.32 points, strict interior by 0.5-2.2, last frame by 0.8-3.5 (skin70-C0.1 +16.53% -> +13.06%); raw, flux-normalised and cool-masked variants agree within 0.35 points; the cause is the non-Planck spectral shape sampled at E's larger Doppler factors. Absolute brightness (E_new/E0 0.31-1.03) and colour are conditional on the failed energy budget. On identical selected rays V and E change alike (V_new/V0 = E_new/E0 within 0.01-0.02); no-hit V light dims to 0.34-0.43. RTX display: the spectral change covers 2.9-9.5% of the sphere over 10 codes, 10-30x the change between support laws; coverage unchanged; controls equal /12 to 0 codes. A first pass clamped g at 4 (the film reaches 8.63) and was superseded (kept as *-g4).
- **Status.** E stays the film reference for geometry and relative light with a stated spectral uncertainty (E/P interior +-3.5 points, film mean +-0.3); the prescribed blackbody stays a labelled artistic source, neither confirmed nor replaced; no colour factor. Next I9 decision (not started): whether to solve an energy-conserving (radiative-equilibrium) LTE temperature before any spectral source enters the film.

## SCIENCE-01 / 12 column and support together (analysis only; presets unchanged)

Details: [SCIENCE-01-12.md](SCIENCE-01-12.md); /11 clarifications in [SCIENCE-01-11-clarifications.md](SCIENCE-01-11-clarifications.md).
- **Interpolation.** Between model rows the tabulated vertical shapes are now mapped monotonically with the midplane and the depth-one height anchored (smoothstep shift below the face, linear fallback, shift above), the mapping derivative applied to the density, tau0-weighted: column g(0) = 1, k = -dg/ds and tau_es(E) = 1 exactly (atm12 vblend=2). The /11 aligned blending clamped the shifted coordinate and lost up to 8% of the column at the inner edge (3% in a radial transition), deep and optically hidden; no /11 result changes.
- **Column multiplier.** m0 and tau0 x C at fixed F0, Q, one-zone H, kappa_es, heating and source (Gamma unchanged); temperature, eps, the hydrostatic solution and heights follow. A controlled sensitivity: steady accretion and thermalisation at the reduced column are not re-derived; the midplane effective depth tau* = sqrt(3 tau_ff (tau_ff + tau_es)) falls from 22-90 (C = 1) to 1.9-7.8 (0.1) and 0.7-2.9 (0.04) at 8-40 r_g, so the grey thermal closure is unverified at C = 0.04.
- **Effect.** The /11 row blending lost or double-counted column (g(0) down to 0.921 at the inner edge, 0.967 in the radial transition); a column-preserving anchored blending (atm12 vblend=2) fixes it, and the error was optically hidden (photosphere heights within 0.007 H, film <= 1e-5 points, stills <= 0.1 code). At fixed support in absolute optical depth, reducing the one-sided column to 0.1 or 0.04 changes the photosphere by -0.02 to -0.20 H and the last-frame E/P by -0.09 to -0.59 points and V/E by +0.09 to +0.30 points. Attaching the same skin support to the column fraction instead drops the photosphere to 1.5 H at C = 0.1, E/P by 9.3 points and raises V/E to +8.98% at the last frame (+2.17% film). Jiang et al. 2019 (free full text) publishes no inner profiles; its Rosseland polar-path depths and ~6 deg photosphere are not comparable observables. RTX last frame, V vs E over 10 codes: 0.15-0.19% (uniform), 0.28-0.29% (skin), 1.49% (column-fraction).
- **Status.** E stays a conditional film reference (support acting in optical depth, a stated photosphere height, any column 0.04-1 x: V/E <= 0.26% film, <= 1.11% last); selective V for shelf-like atmospheres (skin, column-fraction, extended tails); support level and distribution unconstrained, so keep the conditional range; stop force-law sweeps. Next I9 question (not started): validity of the prescribed thermal source where E forms (scattering-dominated, non-LTE, colour correction).

## SCIENCE-01 / 11 added vertical support and the image (analysis only; presets unchanged)

Details: [SCIENCE-01-11.md](SCIENCE-01-11.md); /10 clarifications in [SCIENCE-01-10-clarifications.md](SCIENCE-01-10-clarifications.md).
- **Inversion.** For a prescribed profile under the /10 closure, the required extra acceleration per unit column is a_req = x − Γ(1 − μ) − dp_g/dμ (QH units; analytic dp_g/dμ = ε p x^(p−1)/a_H^p + k dε/dμ), and the required extra pressure is p_x(μ) = ∫ a_req dμ. The Gaussian needs a_req/x = 0.7171–0.7324 at τ_es = 1 over 8–40 r_g (0.7306 at 8 r_g; 0.65–0.68 at τ = 10, 0.78–0.79 at τ = 0.01, about 0.20 at the midplane). p_x(1) equals the /10 deficit (0.370–0.373 of the weight), with half of it at τ ≈ 380–790. p = 1.5 needs a downward force over 0.4–5.4% of the column. This is the force a prescribed profile needs, not a measured magnetic force.
- **Forward model.** An added acceleration f(μ) Qz with 0 ≤ f < 1; radiation counted once; the tail at τ = 1e−10 is isothermal with variance ε/(1 − f) about Γ(1 − μ)/(1 − f). Constant f equals Q → (1 − f)Q in the vertical equations only.
  - Laws: constant; skin f_body + (f_skin − f_body)/(1 + (μ/μ_t)^q) with μ_t = τ_t/τ0; body-only; radial smootherstep weights.
  - Fixed: the one-zone column, flux, grey closure and linear heating. Illustrative force laws, not a magnetic model (no tension, buoyancy, time dependence or column change).
- **Numerics.** In the radiation-dominated annuli (Γ ≈ 1, ε ~ 1e−3) the vertical equations have a growing mode of order exp(Γ/√((1 − f)ε)), so shooting reaches its precision limit. Relaxation (trapezoid in ln μ, ln p_g, Henyey elimination, Newton with continuation) is decisive. It agrees with /10 to 6e−7 H at f = 0 and recovers manufactured Gaussian and p = 3 profiles to ≤ 1e−6 H. Its mesh and top-boundary changes are ≤ 1e−6 H.
- **Effect.**
  - The old Gaussian's photosphere height (3.53–3.72 H) corresponds to uniform f ≈ 0.71 (70% of the weight supported), or to f_skin ≈ 0.72 above τ ≈ 10 (0.9–1.7% of the weight, interior RMS 0.6 H).
  - E/P follows the photosphere height. At the last frame E/P − 1 is +5.04% (f = 0), +17.61% (f = 0.7) and +29.69% (f = 0.8); the film frame means are +1.49%, +4.93% and +7.55%.
  - V/E follows the structure above τ = 1. At identical E (the f = 0.7 heights) the last-frame V/E − 1 is +0.34% (uniform), +1.01% (skin) and +5.95% (Gaussian tail); film frame means +0.10%, +0.25% and +0.96%.
  - Uniform support up to f = 0.8 keeps V/E − 1 ≤ 0.17% (film) and ≤ 0.56% (last frame).
  - Inner support (r ≲ 40–60 r_g) gives 92% of the uniform case's E change. Relativistic vertical gravity lowers the last-frame E/P − 1 by 2 points at f = 0.7.
  - The /10 row interpolation misplaced the thin E surface between rows (τ_es up to 8). An aligned blending (atm11 `vblend=1`) puts τ_es = 1 on it exactly and changes the zero-force V/E by ≤ 0.009 points.
  - Numerical spread ≤ 0.022 points (V/E) and ≤ 0.004 (E/P) at the last frame.
  - RTX display, last frame, over 10 codes: V vs E 0.005% (f = 0), 0.15% (f = 0.7), 0.35% (skin), 1.60% (Gaussian tail); E at f = 0.7 vs f = 0, 1.8%. Large isolated differences are coverage changes at the atmosphere's edge.
- **Status.** E stays the film reference with a stated support height; selective V for interior frames when support is concentrated near the photosphere or the tail is extended. The support level is not constrained by available evidence, so E/P is a height-parameterised sensitivity. Next I9 question (not started): the photosphere height and gradient at 8–40 r_g in a magnetically supported scenario-B disk, with its column, calibrated against radiation MHD.

## SCIENCE-01 / 10 vertical support of the scattering atmosphere (analysis only; presets unchanged)

Details: [SCIENCE-01-10.md](SCIENCE-01-10.md); /09 corrections in [SCIENCE-01-09-corrections.md](SCIENCE-01-09-corrections.md).
- **Force check.** Scenario B (M = 1e9 M_sun, L = 0.03 L_Edd), Page-Thorne F0 per face, the /09 one-zone column (Sigma two-sided, tau0 = kappa_es Sigma/2, kappa_es = 0.034 m^2/kg, mu = 0.62). The one-zone H solves (1/2) Sigma Omega^2 H = P_g + P_rad, a weight with mean height H; the transfer reused it as a Gaussian RMS height (mean height 0.798 H). With constant heating per mass and the grey Eddington closure, W = u m0 Q H, dP_rad = kappa F0 m0/(2c), P_g0 = u m0 k T0/(H mu m_p): deficit 0.370-0.373 (p = 1.5: 0.330-0.334; p = 3: 0.409-0.410). A pressure-budget statement about the closure, not a brightness error.
- **Vertical model.** dP_g/dm = Qz - kappa F(m)/c, dz/dm = -1/rho, ideal gas, sigma T^4 = (3/4) F0 (kappa int F/F0 dm + 2/3), z(m0) = 0, isothermal hydrostatic tail at tau = 1e-10; plane-parallel, static, grey, LTE, Newtonian Q = GM/r^3 (relativistic Q r/(r - 3) tested); no magnetic or turbulent support. H kept as the comparison scale.
- **Effect.** Under the brief's closure (constant heating per mass, grey Eddington, gas plus radiation) the Gaussian half column of RMS height H lacks 37.03-37.27% of its weight in support at 8-40 r_g (analytic and numerical agree; the disk is radiation dominated and the one-zone H assumes a mean height H). The grey hydrostatic solution with the one-zone column is a near-uniform slab up to about Gamma H with a gas skin of width 0.02-0.03 H: tau_es = 1 at 1.06-1.15 H against 3.53-3.69 H for the Gaussian, RMS height 0.58 H; all 199 rows supported, none inverted; a second method, the isothermal analytic limit and mesh and top-boundary refinement agree to 1e-7. Quadratic heating gives a similar photosphere but an 80-87% inverted (unstable) column; relativistic vertical gravity compresses it to 0.76-1.05 H. In the film transfer (all else as /09) V and E nearly coincide: V/E - 1 +0.027% over the film, +0.093% in the strict interior, +0.109% at the last frame (Gaussian +1.005 / +4.250 / +6.240%), no-hit share of V 0.010%; but E itself falls: E/P - 1 +1.489% over the film, +4.579% interior, +5.040% last (Gaussian +5.179 / +16.454 / +18.625%), outside the /08 family (p = 3 +4.188% film). An RMS-matched Gaussian takes 61% of the last-frame V - E residual and 63% of the E change; the shape takes the rest. Numerical spread <= 0.04 points (E, V changes), +-0.005 points ((V - E)/P); 41 states within 0.004 points. RTX display (sphere over 10 codes): E solved vs E 1.9-3.3% inside the horizon and 2.8% at 14 r_g, V solved vs V 3.2-6.0%, V vs E under the solved structure <= 0.006% (Gaussian 1.24-1.66%). MIXED outer fallback (old Gaussian beyond 150 r_g) restores up to 1.27% of P of V - E at the last frame, depending on the transition width.
- **Status.** Keep E for film comparisons, with its height from a supported structure (V and E agree to 0.03% over the film once supported); keep full V as the selective interior reference only for atmospheres extended beyond gas and radiation support, reported as a bracket from the solved structure to the Gaussian or p = 1.5 family; revise the tested profile range (parameterise by support or photosphere height, not tail shape at fixed RMS H). Next I9 question (not started): the non-thermal (magnetic or turbulent) vertical support of the 8-40 r_g annuli, which places the photosphere between 1.1 H and about 3.5 H.

## SCIENCE-01 / 09 disk boundaries and the interior excess (analysis only; presets unchanged)

Details: [SCIENCE-01-09.md](SCIENCE-01-09.md); /08 corrections in [SCIENCE-01-08-corrections.md](SCIENCE-01-08-corrections.md).
- **Edge changes.** C2 tapers of the column τ_es0 by 6x⁵ − 15x⁴ + 10x³ over inner bands of 0.05, 0.25 and 1 r_g and outer bands of 1, 5 and 20 r_g, with H and T held and the depth-one face recomputed (none where τ0 ≤ 1); sharp displacements removing the same column; the source disabled over the bands at unchanged opacity; optionally the black outer-wall rule mirrored at the inner edge (control).
- **Effect.** No disk boundary measurably changes the interior view. C2 tapers of the column at the inner edge (0.05, 0.25, 1 r_g) and the outer rim (1, 5, 20 r_g), alone and together, with H and T held and E recomputed (no face where τ0 ≤ 1), change D = V − E at the interior states by at most 0.03% of P (last-frame baseline 7.40%; profile spread ±4–5 points), additively (interaction ≤ 1e-5 points), for p = 2, 1.5 and 3; the strict-interior film V/E − 1 by ≤ 0.04 points; on the RTX display the signed V − E residual by ≤ 0.042% of the sphere over 10 codes at the last frame (V vs E 1.66%). Numerical spread of those changes 0.01–0.02 points. The no-hit light is emitted at 8–40 r_g (median 15–17 r_g at the last frame, 0.003% below 7 r_g); the /08 'inner edge 54%' was a geometric label. The inner column is self-tapered: 6–7 r_g supplies 3.6% of the last-frame residual. The outer rim matters only at the opening: a taper replaces the black-wall convention by a lit lateral face, V/E − 1 at 300 r_g +0.35% (20 r_g taper) to +35.6% (0.05 r_g), with no convergent zero-width limit; film frame mean +0.03 to +0.27 points, integrated ≤ 0.007, strict interior ≤ 0.006; display ≤ 0.16% of the sphere over 10 codes at the opening. A sharp inner displacement exposes a hot lateral face (D ×76 of P) unless the black-wall rule is mirrored at the inner edge (then +0.37% of P).
- **Edge convention.** The source depends on vertical depth only, so any steep face (a sharp edge, a narrow taper) is lit sideways by deep-interior source values; neither the black-wall rule nor a taper is derived. The model has no gas inside the ISCO and none beyond 200 r_g.
- **Status.** Decision unchanged: the depth-one surface for the film; full distributed transfer as the selective interior reference bracketed over the vertical tail; the hybrid a diagnostic only. Next I9 question (not started): the vertical structure of the upper atmosphere at 8–40 r_g; the outer-rim treatment second, only if the opening frames carry a scientific claim; plunging-region gas untested.

## SCIENCE-01 / 08 vertical structure, height convention and rotation aloft for the interior excess (analysis only; presets unchanged)

Details: [SCIENCE-01-08.md](SCIENCE-01-08.md).
- **Diagnostic profile family.** Density ∝ exp(−(h/a)^p) with a = H √(Γ(1/p)/Γ(3/p)) (same one-sided column τ_es0 and RMS height H); τ_v = τ_es0 Q(1/p, (h/a)^p); p = 2 the /06 Gaussian, 3 a lighter and 1.5 a heavier tail; matched controls hold depth one at the Gaussian height (RMS 0.83 H and 1.24 H; undefined where τ_es0 < 1). The log-linear depth step uses each profile's own curvature. Controlled sensitivity cases, not measured atmospheres.
- **Height convention.** Proper vertical length on the Schwarzschild slice at fixed cylindrical ρ, (dl/dz)² = ρ²/r² + (z/r)²/(1 − 2/r); changes the result by ≤ 0.003 points (z/ρ ≤ 0.05 in the emitting layers).
- **Rotation aloft.** Ω = r^(−3/2) and constant specific angular momentum on vertical lines change Ω by ≤ 7e-4 in the emitting layers (negligible); a labelled ±5% shear at the depth-one height moves the last frame by about ±0.35 points.
- **Effect.** At b = 2.06 the interior excess of distributed emission over the depth-one surface is genuine grazing emission from the upper atmosphere: no missed roots, deep columns or missing depth-one solutions; no-hit rays stay ≥ 3.5 H high at τ_v < 0.5 but are optically thick along the line of sight (89% of their light beyond τ = 1). At the last frame no-hit rays carry 66.6% of the net (3.91% of V), almost all on rays crossing the support's edge cylinders inside the window: the inner ISCO edge 54%, the outer rim 12%. V/E − 1 film / interior frames / last frame: Gaussian +1.005 / +4.25 / +6.24%; p = 3 +0.557 / +2.26 / +3.12%; p = 1.5 +1.592 / +7.01 / +9.96%; matched depth one p = 3 / 1.5 +0.705 / +1.303% film, +4.28 / +8.22% last; proper height and rotation aloft ≤ 0.003 points; ±5% shear −0.11 / +0.09 film, −0.38 / +0.32 last; combinations +0.51 to +1.77% film, +2.97 to +10.55% last (interaction ≤ 0.3 points). Interior frames (7.5% of the film) hold 14–16% of the film's integrated excess; 1 − E/V at the last frame 2.9–9.6%. Numerical spread ≤ 0.04 points. RTX display (5 r_g, horizon, 1.25 r_g, last), V vs E over 10 codes: Gaussian 1.15 / 1.24 / 1.11 / 1.66%, p = 1.5 up to 2.66%, p = 3 down to 0.11%; change of the signed V − E residual (p = 1.5) up to 2.63%. The hybrid (E on E rays, V elsewhere) recovers 66% of the last-frame gap but 2% at 5 r_g and seams at the hit boundary (0.9% of boundary pairs over 10 codes beyond both models).
- **Status.** The depth-one surface stays the reference for the film; full distributed transfer is advised as a selective, bracketed reference for the final interior; the hybrid is a diagnostic only. The inner-edge convention (no gas inside ρ = 6) decides most of the last-frame excess and is the next consequential I9 issue.

## SCIENCE-01 / 07 source dependence of the surface vs distributed emission (analysis only; presets unchanged)

Details: [SCIENCE-01-07.md](SCIENCE-01-07.md); /06 corrections in [SCIENCE-01-06-corrections.md](SCIENCE-01-06-corrections.md).
- **Source family.** The /06 prescribed source generalised to any limb slope b: S_b = Y(gT)(1 + b τ_v)/(1 + 2b/3) in the volume, (1 + b μ)/(1 + 2b/3) on the plane and the depth-one surface. For fixed extinction and paths every b follows from two integrals per model (A, and B = A·μ on a face or Σ Y w τ_v in the volume on the same weights): I_b = (A + bB)/(1 + 2b/3). b = 2.06 (Chandrasekhar's electron-scattering fit), 1.5 (Eddington), 0 (stress case); a controlled sensitivity, not a physical bound.
- **Milne benchmark.** The conservative Thomson-scattering Milne problem solved here (Feautrier; isotropic H(1) = 2.9078, Hopf q = 0.7104 and Thomson limb polarisation 11.71% recovered): its flux-normalised emergent law is within −1.6% to +3.4% of (1 + 2.06μ)/norm; best linear slope 1.87. An emergent law does not define a volume source; no volume scattering solution is claimed.
- **Effect.** Over the film (frame means, 21 states, N 768, ds 0.0125) distributed emission adds +1.005% / +0.991% / +0.941% visible light over the depth-one surface at limb slopes 2.06 / 1.5 / 0; paired shifts −0.014 and −0.064 points, numerical spread ≤ 0.002 points. Per state V/E − 1 at 2.06 → 1.5 → 0: 5 r_g +1.51 / +1.45 / +1.19%, horizon +3.23 / +3.17 / +2.91%, last +6.24 / +6.35 / +6.77% (±0.03). Inside the horizon 61% of |V − E| (last frame) is on grazing rays through the upper atmosphere that never reach τ_v = 1. RTX display, V vs E over 10 codes at 2.06 / 1.5: 1.15 / 1.27% (5 r_g), 1.24 / 1.29% (horizon), 1.66 / 1.72% (last); the paired residual change exceeds 10 codes only on 0.038% of the sphere at the last frame (max 12.3 codes), none forward. The 120-ray discrepancy was angular sampling (effective sample count 2.2 at the last frame). Two-basis reconstruction exact (1.6e-15 vs direct; reference ≤ 2e-4 at slopes 0, 0.8, 1.5, 2.06). Milne (Thomson, computed): the 2.06 law within −1.6…+3.4%; it moves plane and surface light by +0.4…+2.6% and E/P by −0.02 points over the film.
- **Status.** The depth-one surface stays the reference for the film; distributed transfer is advised selectively for the final interior (R ≲ 2), where the upper atmosphere (τ_v < 1, Gaussian tail, coordinate height, corotation at height) carries most of the difference and the prescribed source is least defensible.

## SCIENCE-01 / 06 distributed emission through the scattering atmosphere (analysis only; presets unchanged)

Details: [SCIENCE-01-06.md](SCIENCE-01-06.md).
- **Model.** Gaussian electron-scattering atmosphere (τ_es0 and H from the /04 table), α′ = τ_es0 √(2/π) e^(−s²/2)/H, s = |z|/H, proper fluid-frame path ds′ = r² dφ/(gL); gas on Ω = ρ^(−3/2) orbits at every height; z is coordinate height.
- **Source (prescribed, not solved).** S = Y(gT)(1 + 2.06 τ_vertical)/(1 + 2.06·2/3), T the local effective temperature. Its plane-parallel formal integral gives the limb law (1 + 2.06μ)/norm with unit flux, so it is the surfaces' emitter spread over depth. No scattering solution (S = (1 − ε)J + εB), thermalisation or colour correction; the spectrum does not depend on depth. Free-free opacity changes the result by ~1e-6 (negligible at s ≈ 3.5–4); that does not test thermalisation. (Corrected in /07: the /06 switch adds free-free to the extinction and to the source depth; extinction only gives the same, see [SCIENCE-01-06-corrections.md](SCIENCE-01-06-corrections.md).)
- **Effect.** Light-weighted emission height 3.83 H (the surface: 3.5–4.1 H). Over the film +6.29% visible light against the plane, +1.00% against the τ_es = 1 surface; +6.2% against the surface at the last frame. Changing the limb slope (2.06 → 1.5) moves the gain by up to 1.5 points.
- **Boundaries.** Annulus 6 ≤ ρ ≤ 200 (no gas inside the ISCO); the surface exists only where τ_es0 ≥ 1 (all but ρ ≤ 6.00013); an outer rim entered from outside at τ_vertical ≥ 1 is unlit (only the 300 r_g state sees it, 0.16% of the sphere); cutoffs at s > 9 and line-of-sight depth 22 (< 1e-9).
- **Status.** The scattering surface remains the reference candidate; distributed emission is an upper bound on what a finite-thickness layer adds under this prescribed source.

## SCIENCE-01 / 05 a raised emitting surface in the visible band (analysis only; presets unchanged)

Details: [SCIENCE-01-05.md](SCIENCE-01-05.md).
- **Reference.** Float64 Schwarzschild rays from the falling observer meet the plane or a slab z = ±kH(ρ) by bracketed events on a continuous signed distance. At the hit:
  - g = (−p·u_obs)/(−p·u_em), with circular rotation Ω = ρ^(−3/2) off the plane (Ω = r^(−3/2) changes nothing measurable: the surface is within 1° of the plane);
  - μ = (p·n)/(−p·u_em), with the metric-normalised outward normal;
  - emitter-to-observer delay in PG time.
- **Transfer stages.** Proxy F, bolometric g⁴F, limb (1 + 2.06μ)/2.373, and visible band as a blackbody at gT (I_ν,obs = g³I_ν,em(ν/g)) through CIE 1931.
- **Where the surface sits.** In scenario B's own atmosphere (isothermal Gaussian, assumed) photons thermalise at 1.6–3.0 H and last scatter at 3.5–4.1 H. 4H is the plausible geometric surface, 7H a stress case. The one-zone disk is radiation-pressure dominated and formally unstable.
- **Effect.** Against the plane, a 4H surface brightens the visible disk by +4% at 14 r_g, +17% at the horizon and +21.5% at the last frame (+5.8% over the film). It changes 4.6% of the sphere by more than 10 display codes over the film. Most of that is geometry (silhouette, displaced images), not a brightness change. The effect scales with k: 0.4% and 8.2% for 1 and 7 H.
- **Status.** The plane is retained; its error is disclosed and the emitting surface is open. A uniform 1 + 2.06μ limb law on a scattering atmosphere is itself an approximation.

## SCIENCE-01 / 04 extent and height of the emitting surface (analysis only; presets unchanged)

Details: [SCIENCE-01-04.md](SCIENCE-01-04.md).
- **Extent:** C200 is a deliberate truncation. A disk to 563 r_g (its self-gravity estimate, not an observed edge) would hide 29% of the sky's light at the opening and change 2% of the sphere by more than 10 codes over the film; its effect fades below 60 r_g.
- **Height (scenario B, one-zone alpha disk):** H = 0.08 r_g at 10, 0.28 at 30, 0.61 at 200, 1.22 at 563; H/r ≤ 0.011. The emitting surface is bracketed at 1, 4 (about electron-scattering depth 1 above a Gaussian atmosphere) and 7 H (the radiation-MHD photosphere of [Hirose, Krolik & Stone 2006](https://arxiv.org/abs/astro-ph/0510741)), modelled as z = ±kH(ρ) with no wall emission. The thin plane underestimates how far inward and upward the visible surface lies near the hole; photometry is untested.
- **Interior (corrected in SCIENCE-01/05):** E = 1 + √(2/R) cos α is the photon's conserved Killing energy, not a locally measured energy. Every observer measures a positive frequency.
  - **What is dark.** A backward ray with E ≤ 0 cannot reach our exterior disk or sky, and neither can positive-E rays between the renderer's critical angle and the zero-E angle (122.5° to 127.8° at R = 0.75). They return to the horizon.
  - **The rendered region is correct for this source model.** It is dark for exterior sources only. Emitters inside the horizon, a collapsing star's surface and the eternal solution's other regions are omitted, and no general statement about collapse geometries follows.

## SCIENCE-01 / 02 later images (opt-in `disk_delay = "later"`; presets unchanged)

Details: [SCIENCE-01-02.md](SCIENCE-01-02.md).
- **Later images are older:** the inner disk's second image left it 9 (at 0.75 r_g) to 30 M (at 14) before the first.
- **Approximation:** every later image of 6–18 r_g uses one slice at D_l(r_obs), the solid-angle median lookback of the visible second image, plus the Keplerian rotation Ω(D − D_l). Third images share that slice and are older still.
- **Order** counts crossings of the disk plane, including those that miss the disk: they take time too.
- **Light in second images,** measured: 0.2% of the disk's at 14 r_g, 6.7% at 5, 24.8% at the horizon, 39.0% at 0.75 (ring-mean disk). These replace the estimates of SCIENCE-01/01.

**Corrected by SCIENCE-01/03** (no change to the model):
- **Applied clock:** between 60 and 30 r_g the lookback is a blend, 70.8 M at 45 r_g where the fit gives 89.0. The disk's time runs at 0.959 (at 40 r_g) to 6.46 times the observer's and never backwards; both joins are continuous in value and rate.
- **First images** are the same as with `pivot` except where one pixel's footprint also holds second-image light: 4 to 25 pixels of a 2048 × 1024 view at 8–40 r_g.
- **Light in second images with `later`'s own material:** 0.24% at 14 r_g, 7.8% at 5, 25.8% at the horizon, 39.6% at 0.75, of crossings 1 to 4.

## SCIENCE-01 / 01 emission times (opt-in `disk_delay`; presets unchanged)

Details: [SCIENCE-01-01.md](SCIENCE-01-01.md).
- **Lookback** D = T_obs − T_em > 0 in PG time. With E = 1, b = L/E, Q = b|du/dφ|: D = ∫ b/(1 + Q) dφ + F₋(r₀) − F₋(r₁) inward, or + F₊(r₁) − F₊(r₀) outward, F∓(r) = r ± 2√(2r) + 4 ln(√r ∓ √2). Regular at r = 2 for the rays that reach an interior observer.
- **Gradient:** at a fixed observer event dD = p · dx, p the photon's covector with E = 1.
- **Rate:** a source at rest in the coordinates is seen with dT_em/dT_obs = 1/E. The frequency ratio g already contains this; no further brightness factor belongs to a delayed evaluation.
- **History before the opening:** lookbacks reach T ≈ −530 M. The generator continues there unchanged (births, Keplerian rotation, restart).
- **Approximation (`pivot`):** one slice per material domain at a reference lookback; the rest is the Keplerian rotation Ω(D − D_p). It misses births, decay and the filaments' own shear over D − D_p.
- **The default is still the single global slice,** whose pattern is nearly unrelated to the delayed one over most of the fall.

## JOURNEY-01 / 04 clocks and the shape of the dark view (opt-in; presets unchanged)

Details: [JOURNEY-01-04.md](JOURNEY-01-04.md).
- **The film's proper time** matches ⅔ (300^1.5 − r^1.5)/√2 to 9 × 10⁻¹³ M on all 27,000 frames (2,449 M, 139.6 days). The generated disk pattern turns at r^(−3/2) to within 0.4%.
- **Study correction:** the JOURNEY-01/03 presentation, join, outer-disk and starting-distance images show an isolated observer with material turning 5.14 times too fast, not schedule B.
- **Captured cone and rectangular views:** a view H × V lies wholly inside the cone only when its corner, atan √(tan²(H/2) + tan²(V/2)), does. At the last frame the cone's half-angle is 57.46°.
- **Cropped outer texture** is a storage optimisation: same texture data, no change of the model.

## JOURNEY-01 / 03 truncation, hot light and the interior view (opt-in; presets unchanged)

Details: [JOURNEY-01-03.md](JOURNEY-01-03.md).
- **Truncation at 200 r_g is deliberate.** It leaves visible some 23–31% of the sphere that a disk to 400–563 r_g would hide from 300 r_g (13–15% from 150, 1% from 14). The optional outer cover to 563 r_g (`disk_outer_smooth`, `disk_outer_ramp`) fades the material to each ring's mean emission; its 100 r_g taper is an assumption.
- **Hot light:** with a 0.15 dex scatter, 48% of the disk's light at the horizon and 80% at 0.75 r_g is observed above 60,000 K. The response nodes stay within 1.4% in luminance and Δu′v′ 0.0002 up to 400,000 K.
- **Inside the horizon** the dark cone's half-angle is 42.1° at 2 r_g, 53.3° at 1 and 57.5° at 0.75. Disk and sky fill every other direction.
- **Sky gain, exposure path and the optional shadow curve** are presentation choices. The exposure depends on the observer's radius only.
- **Time:** still the global Painlevé–Gullstrand slice; emission delay is I9.
- **No singularity** is reached or shown, and the observer is an idealised point.

## JOURNEY-01 / 02 spectra, clocks and emission time (opt-in; presets unchanged)

Details: [JOURNEY-01-02.md](JOURNEY-01-02.md).
- **Photometry corrected:** visible-band (380–780 nm) power inside 18 / 200 / 400 r_g is 11.3 / 92.5 / 99.2%; the 01 tool's band was zero through a unit error. Photopic shares are unchanged.
- **Cool spectral basis (`disk_domain_basis=cool`):** per-domain nodes D1 3,500 / 6,000 / 16,000 K, D2 2,200 / 3,500 / 14,000, D3 1,500 / 2,500 / 6,000 plus the hot limit; slope table to 450 K. It supersedes the 3,000 K limit stated below for the outer domains only.
- **Prefilter:** a filament's Gaussian cross-section of width w becomes √(w² + s²) with amplitude w/√(w² + s²): its integrated brightness is conserved. A sampling correction, not a physical model.
- **Feature scale and flux bound:** the hybrid between r/10 and H and X = 10 are phenomenological choices. Nothing asserts that real structure follows H.
- **Global time:** along the film's observer (E = 1) proper time is Painlevé–Gullstrand time T, and a circular orbit has dφ/dT = r^(−3/2). A Keplerian clock per observer proper time shows the disk on the T slice through the observer, inside the horizon too. Emission delays are not included.
- **Emission delay reference:** dT/dλ = −(E² + v²L²/r²)/(E + v dr/dλ), v = √(2/r), regular at the horizon. Phase errors of the global slice are 0.2–0.8 rad for 6–18 r_g and 0.05–0.08 rad for 60–200 r_g (95%). Not implemented in the renderer.
- **Sky gain and exposure** are presentation. Physically the sky is some 10¹³–10¹⁴ times fainter than the disk.
- **The edge at 200 r_g** is the computational end of an opaque disk, not a physical truncation; a disk to the self-gravity radius would hide more sky.

## JOURNEY-01 / 01 extended disk (experimental `disk_extent`; the compact disk and every preset unchanged)

Details: [JOURNEY-01-01.md](JOURNEY-01-01.md).
- **Scenario B (M = 10⁹ M☉, 0.03 L_Edd, Page–Thorne, zero torque at 6 r_g):** luminosity at infinity inside R: 28.5% (18 r_g), 48.5% (30), 69.6% (60), 80.1% (100), 89.2% (200), 94.3% (400). Visible (CIE Y, locally emitted) share: 10.1%, 22.1%, 47.3%, 69.3%, 92.1%, 99.4%. Edge temperatures 23,700 / 17,700 / 11,400 / 8,000 / 4,900 / 3,000 K. Self-gravity (Toomre Q = 1, one-zone α = 0.1 disk) at 563 r_g; P_rad = P_gas at 521 r_g. Conventions: L∞ = ∫ 4π r F E dr; local luminosity over the comoving proper area.
- **Trajectory:** dr/dτ = −√(2/r): the marginally bound radial geodesic (E = 1, free fall from rest at infinity), shown from 60 r_g where the observer already moves inward at 0.183 c relative to a static observer. Not "from rest at 60 r_g".
- **Pattern speed:** the procedural field turns at 1.4 (6/r)^{3/2} per unit of material time (τ/4): Keplerian in its radial law, 5.14× faster in rate (artistic).
- **Outer material:** the accepted generator is self-similar in radius (feature scale r/10, log-radial bands, lifetimes in local periods); the extended disk continues it in nested domains, each normalised to the Page–Thorne ring flux. Phenomenological: the feature scale is 10 H inside 30 r_g but 20–40 H at 100–400 r_g; the flux bound X = 10 is tighter than the thickness argument allows outside 30 r_g.
- **Spectral domain:** the filtered basis holds to about 3,000 K observed (≤ 0.44% luminance error above 3,500 K, 3.8% at 2,500–3,500 K, 51% below 2,500 K). Disks beyond about 300 r_g need cooler nodes.
- **Retarded time:** emission-time spreads for direct images, 32–36 M at 6–18 r_g (35% of an orbit at 6 r_g) and 135–273 M at 60–400 r_g (1–8% of a local orbit); not implemented.
- **Outer edge:** no physical truncation is modelled; the 1.8 r_g coverage ramp is artistic (7.5% of the compact disk's luminosity, 0.05% of a 200 r_g disk's).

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

The sky uses frequency ratio g = ν_obs/ν_em = 1/q. The disk uses the frequency in a Keplerian circular emitter's frame, obtained by contracting its four-velocity with the ray momentum. The corresponding speed relative to a local static frame is 1/√(r − 2). The shader applies an approximate hue shift to the existing RGB palette and scales specific intensity by g³ with a cap at g = 4 that also applies in production; inside the horizon it binds only within about 1° of the critical curve. The inputs contain no calibrated spectra, and the render omits retarded emission time, interior emission, tidal deformation and matter dynamics. [Skylight, relativistic intensity transport](https://doi.org/10.1093/mnras/stac1857)

### Exterior sky seen from inside

For this radial observer, Cunningham's equation 14 gives b/r = sin(α)/(1 + √(2/r) cos(α)), where α is measured from outward radial. The edge of the direct observer-side exterior sky has b = 3√3. GPU tests use a uniform sky with no disk contribution and verify sky visibility half a degree on either side of the predicted boundary, plus the redshift along the outward axis. [Cunningham, optical appearance near and inside a Schwarzschild black hole](https://doi.org/10.1103/PhysRevD.12.323)

| Radius in r_g | Exterior sky half-angle | Outward-axis frequency ratio |
| --- | ---: | ---: |
| 2.00 | 137.90° | 0.5000 |
| 1.00 | 126.73° | 0.4142 |
| 0.75 | 122.54° | 0.3798 |

This checks the observer-side sky boundary and the axial frequency shift. Detailed color and intensity remain limited by the artistic palette, brightness cap, and lack of calibrated source spectra. The scene omits light from a second asymptotic region and from material inside the horizon.

## DISK-01 / 03 standalone material experiment

The face-on test prescribes a circular Keplerian radial dependence and, for C and D, a local curl velocity from a scalar streamfunction. A tracer is sampled along analytic or numerical characteristics or transported between GPU textures. These methods test orbital shear, local deformation and numerical smoothing. The normalization, tracer morphology, emissivity weighting and warm palette are procedural choices. Physical interpretation is limited to a thin annulus, with no momentum, energy or magnetic evolution. [Model definitions and limitations](DISK-01-03.md#interpretation-and-scientific-scope)

## DISK-01 / 04 sustained-flow study

**Literature context.** In thin-disk simulations, angular momentum transport comes from magnetorotational (MRI) turbulence. Magnetic and kinetic fluctuations are comparatively localized and short-lived, while density correlations extend further and persist longer, with spiral density waves implicated. None of the four transport strategies below solves the MHD equations, and none should be described as MRI turbulence. They test whether a procedural tracer can stay irregular under Keplerian shear for five minutes. [Beckwith, Armitage & Simon](https://arxiv.org/pdf/1105.1789) · [Balbus & Hawley](https://doi.org/10.1103/RevModPhys.70.1)

**Clock and orbits.** The angular speed is Ω(r) = 1.4 (6 r_g/r)³ᐟ² rad per simulation second, on a fixed 30 Hz clock. The orbital period is 4.49 s at 6 r_g and 23.3 s at 18 r_g. Five minutes therefore covers about 67 inner and 13 outer orbits. The normalization is artistic. The radial law is Keplerian.

**Why exact advection winds up (B).** B samples the initial tracer at θ − Ω(r)t. A feature with azimuthal wavenumber m acquires a radial wavenumber that grows as m |dΩ/dr| t = 1.5 m Ω t / r. Its radial width therefore shrinks roughly as 1/t without limit, while its angular pattern is preserved exactly. This is the physical consequence of passive transport in a sheared flow, not a numerical artefact. A fixed texture grid cannot hold it indefinitely.

**Finite-lived structure (F).** The annulus is divided into log-radius bands of width 0.24 in ln r, about 27% in radius. Each band carries successive *epochs* of the tracer, each with an independent offset into the noise field. Within an epoch every point moves at its own Ω(r), so local motion stays Keplerian. Shear accumulates only over the epoch's age. Each epoch fades in and out over L local orbital periods of the band's inner edge, using weights cos(πs/2) and sin(πs/2). Because the squared weights sum to one, the variance of two independent zero-mean fields is preserved through the crossfade. A noise term offsets the renewal phase across the disk so it does not pulse in unison. Adjacent bands are crossfaded radially with the same weights. This is the regeneration strategy of advected textures, applied to orbital shear instead of a simulated fluid. Lifetimes of 0.32, 0.64 and 1.28 local periods are artistic choices of the same order as an orbital period. [Neyret, Advected Textures](https://doi.org/10.2312/SCA03/147-153)

**Weak turbulent deflection (G).** G advects the tracer on the texture grid through the Keplerian flow plus the curl of a scalar streamfunction ψ ∝ s r² Ω(r) E(r) Φ. Here Φ is a smoothly rotating sum of four plane-wave products in angle and log radius, and E vanishes with its first derivative at both annulus edges. The 2D curl of a scalar is divergence-free by construction. [Bridson, Hourihan & Nordenstam, curl noise](https://history.siggraph.org/?p=115355) Thin-disk turbulence is subsonic. With c_s/v_K = H/R and an order-of-magnitude turbulent speed √α c_s, typical α of 0.02–0.1 and H/R of 0.05–0.1 suggest δv/v_K of roughly 0.007–0.03. The √α scaling equates Reynolds stress with turbulent kinetic energy and is an estimate. The amplitude parameters 0, 0.03, 0.075 and 0.15 are reported with the measured RMS velocity ratio. Only the smallest non-zero amplitude falls within that range. The larger values exaggerate it to test visibility. [Abramowicz & Fragile, accretion disk theory review](https://arxiv.org/abs/1104.5499)

**Grid transport and replenishment (H).** Each tick backtraces from every texel and bilinearly samples the previous R16F state. This is semi-Lagrangian advection, which is stable but diffusive. The bounded MacCormack option advects forward and backward to estimate the error, adds half of it, and clamps the result to the four donor texels so it cannot create new extrema. [Selle et al., unconditionally stable MacCormack](https://doi.org/10.1007/s10915-007-9166-4) The source option relaxes the tracer toward a noise pattern with weight 1 − exp(−Δt Ω(r)/(0.27·2π)). That is a relaxation time of 0.27 local orbital periods. The source pattern rotates rigidly at 0.42 rad/s, which matches Ω(r) at about 13.4 r_g. This is an artistic replenishment term, not a physical source. A rigid pattern speed resembles a density wave's, but the source has no spiral structure.

**Diagnostic display.** Measurements use the raw R16F tracer. Images use iteration 03's fixed display, which multiplies the tracer by (6 r_g/r)^0.35 and an outer edge taper, with no per-image normalization, tone mapping or exposure. [Study report](DISK-01-04.md)

## DISK-01 / 05 renderer integration

**What is sampled.** The F tracer (above) is generated into a disk-plane texture and read at every lensed crossing of the thin disk, in disk coordinates in r_g. It rotates with the legacy law Ω = 1.4 (6 r_g/r)^3/2 rad per disk second. All lensed images of one disk point therefore read the same structure. The tracer remains a procedural structure field. Nothing here solves MHD, and visual plausibility is not validation of a turbulence model.

**From tracer to light.** Each mapping keeps the legacy Newtonian zero-torque flux profile and palette, and is mean-matched to the legacy texture's mean modulation.
- **A** treats brightness as proportional to the tracer. This is an artistic baseline.
- **B** treats the standardized tracer z as a log-normal surface-density ratio, Σ/Σ̄ = exp(0.6 z). Log-normal density distributions are typical of supersonic and MHD turbulence. The width 0.6 is an assumed order of magnitude, not a fit. In a steady thin disk the locally dissipated flux is (9/8) ν Σ Ω² with ν = α c_s H, so at fixed α, c_s and Ω the emitted flux scales as Σ. [Shakura & Sunyaev](https://ui.adsabs.harvard.edu/abs/1973A%26A....24..337S/abstract)
- **C** also lets the effective temperature follow the local flux, T_eff ∝ F^1/4 ∝ Σ^1/4, through the palette's temperature input.
- **Cr** halves that temperature exponent to 1/8. The legacy palette maps small temperature changes to large hue changes, which is an artistic response, so the restrained exponent keeps colour variation proportionate.
- **D** weights fine structure separately. It is artistic.

**Display.** Exposure scales linear radiance before the tone curve. It is a display parameter and does not change emission. The −1 EV experiment moves most disk radiance below the curve's knee, where relative contrast is transferred unchanged.

**Observer effects.** In the infall views the existing g³ intensity factor and approximate colour shift raise disk radiance by 1.18× at 60 r_g, 1.53× at 30 r_g and 2.30× at 14 r_g (medians). That pushes close views into the tone shoulder. The shift is applied to F's emission exactly as to the legacy disk's. Stationary black-hole views apply no shift.

**F2 multi-scale experiment.** Four scale components, at wavelengths 2.2, 0.83, 0.32 and 0.125 r_g, are each renewed in epochs like F:
- **Lifetimes** shorten as ℓ^2/3, the scaling of an eddy turnover time in a Kolmogorov-like cascade, used here as an artistic proxy.
- **Amplitudes** fall as ℓ^1/3, a passive-scalar inertial-range slope.
- **Intermittency:** a long-lived envelope modulates the two finest scales.
- **Renewal bands** are offset per scale so their boundaries never coincide.
- **Gain** is calibrated so the tracer standard deviation matches F (0.19).

These are motivated scalings for procedural structure, not results of a disk simulation. [Kolmogorov 1941, as reprinted in Proc. R. Soc. A](https://doi.org/10.1098/rspa.1991.0075) · [Study report](DISK-01-05.md)

## DISK-01 / 06 colour, display and clocks

**F2 over five minutes.** On three seeds at 2048² and one at 4096², F2's statistics stay stationary and its pattern speed matches the Keplerian law within 0.5%. Ablations show the multiple scales and the ℓ^{2/3} lifetimes carry its reduced alignment; the per-scale band offsets have no measured effect. The scalings remain motivated analogies, not a turbulence model.

**Luminance and chromaticity are separate.** The optional palettes (`--disk-flow-palette`) keep the emitted luminance Y of the legacy spectrum exactly and replace only its chromaticity, interpolated with the relative temperature:
- **Neutral, warm and amber.** Artistic.
- **Blackbody (P4).** Physically motivated. Planck's law is integrated against analytic CIE 1931 colour-matching functions ([Wyman, Sloan & Shirley 2013](https://jcgt.org/published/0002/02/01/)), converted to linear sRGB (D65) and normalized to Y = 1. The result is a 128-entry lookup over log₁₀ T from 3 to 8. The renderer's temperature is relative, so P4 needs an assumed absolute peak effective temperature (`--disk-flow-blackbody-peak`, default 10⁷ K).

**Blackbody regimes.**
- **Stellar-mass X-ray binary.** The disk peaks near 10⁷ K.
- **Massive, slowly accreting supermassive black hole.** The disk peaks near 10⁴ K.

Above about 10⁵ K the visible chromaticity is within 0.005 of the infinite-temperature limit (x, y) = (0.240, 0.234), so a hot disk is a single blue-white hue and only its brightness varies. The golden palettes are therefore artistic for this object. P4 treats the disk as a pure blackbody, with no colour correction or atmosphere. The existing approximate RGB Doppler tint is still applied in infall views; it is not the shift of a blackbody spectrum, which in this limit would keep the same hue.

**Display operators.** All operate on scene-linear values after the grade and are presentation choices:
- **T2, wide shoulder.** On the peak channel: identity to 0.12, then 0.12 + 0.23 ln(1 + (x − 0.12)/0.23) up to 4.0, then a bounded tail with matching slope.
- **T3, photographic.** Y/(1 + Y) on luminance, with chroma scaled to stay inside the gamut.
- **T4, radius-keyed exposure.** EV(r) = −1.5 + 1.5 smoothstep(10, 55, r), implemented only in the review tooling. It is a cinematic exposure schedule, not a model of an observer's visual adaptation.

**Clocks.** The disk animation time is the observer's proper time divided by 4, one shared clock for the whole disk.
- **No light-travel delay.** Photon travel time is ignored, so far-side and higher-order images show the same animation time as the near side.
- **Unconverted pattern speed.** It follows the legacy normalization Ω = 1.4 (6 r_g/r)^{3/2} per disk second, not converted between coordinate and proper time.
- **Shifts.** Doppler and gravitational shifts change intensity and approximate colour, not the apparent rate of evolution.

[Report](DISK-01-06.md)

## DISK-01 / 07 intrinsic filament morphology (experimental)

**What the references support.** In MRI turbulence the smallest structures live at and below the disk thickness H:
- correlations are tilted about 7–17° trailing from azimuth, with axis ratios of about 6:1;
- dissipation concentrates in thin ribbons about 0.7H long and 0.1H wide;
- half the dissipation occurs in 7.5–10% of the volume;
- most structures live under one orbit.

([Guan et al. 2009](https://arxiv.org/abs/0901.0273), [Ross & Latter 2018](https://arxiv.org/abs/1803.08757), [Zhdankin et al. 2017](https://arxiv.org/abs/1702.02857).) For a thin disk with H/R ≈ 0.03 at 6–18 r_g, that is ribbons about 0.1–0.4 r_g long and 0.02–0.05 r_g wide.

**Candidate O** (`--disk-flow O`, non-default).
- **Large scales.** O keeps F2's two largest scales, 2.2 and 0.83 r_g. They are an artistic large-scale modulation, since thin-disk MRI does not produce structure larger than H.
- **Filaments replace F2's two finest scales.** They are explicit finite-length ribbons:
  - **Cells.** They live in polar rows of constant ln r; each row's cells co-rotate at that row's Keplerian rate.
  - **Birth.** Each filament is born with a trailing tilt, about 20° for the meso level and 17° for the fine level, with a random spread, and with a log-normal width, length and brightness.
  - **Life and motion.** It fades in and out over its own life (sin² envelope). Material points keep their own Keplerian rate, so differential rotation advects and shears it exactly: it thins and lengthens as it ages.
  - **Scale.** Width and length scale with r, as H does at constant H/R.
- **Two nested levels.**
  - **Meso:** birth width 0.07 r_g, half-length 0.45 r_g at r = 10.
  - **Fine:** birth width 0.015 r_g, half-length 0.25 r_g.
  - Fine filaments are concentrated inside meso filaments.
- **Coupling, cavities and disruption.**
  - Both levels are modulated by F2's own large scales (log-normal coupling 0.7), which gives clusters and quiet regions.
  - Emissivity cavities follow the low parent regions.
  - A weak, renewed curl displacement (typical amplitude 0.08 r_g) bends the filaments without vortices. It changes on a time scale of a few seconds of disk time, about 1–2% of the local orbital velocity. That is larger than expected thin-disk turbulent velocities (of order α^(1/2) c_s, well under 1% of orbital speed), so it is an artistic disruption amplitude.

**Not supported.**
- **Sharp filament edges in the image.** An optically thick photosphere averages many structures through H, so sharp emission filaments are better supported in coronal or optically thin emission than in a thermalized photosphere.
- **The field is not MHD.** Nothing is solved: filaments do not interact, exchange energy or conserve mass. Visual plausibility is not validation.
- **Statistics are imposed.** Filament tilts, widths and lifetimes are chosen to match published statistics, not derived.

[Report](DISK-01-07.md)

## DISK-01 / 08 density, dissipation and emission (experimental)

**Optimized O is the same field.** The indexed evaluator (`--disk-flow O-fast`) reproduces candidate O bit for bit; it changes cost, not physics.

**What the sources inspected support.**
- **Where dissipation happens.** In radiation-MHD shearing boxes of a gas-pressure-dominated annulus, dissipation is spread within about 3H of the midplane and is very weak above, while the photosphere sits near 7H. Dissipation fluctuations are strongest away from the midplane, and the emergent flux follows them with a lag of only 0.1–0.2 cooling times ([Hirose, Krolik & Stone 2006](https://arxiv.org/abs/astro-ph/0510741)).
- **Vertical transport.** In radiation-dominated boxes, magnetic buoyancy carries a substantial vertical energy flux by radiation advection, and radiative damping provides tens of percent of the dissipation ([Blaes et al. 2011](https://arxiv.org/abs/1103.5052)).
- **The photosphere is inhomogeneous in density, less in temperature.** Surface densities vary by about ten times above and below the mean at the effective photosphere, driven by magnetic forces, while photon diffusion smooths temperature fluctuations. The inhomogeneities change the spectrum by about ten percent ([Davis et al. 2009](https://arxiv.org/abs/0908.0505)).
- **Coronae radiate X-rays.** Dissipation in hot, optically thin coronae, uniform or in localized active regions, is radiated by Comptonization as hard X-rays, not as thermal visible light ([Haardt, Maraschi & Ghisellini 1994](https://arxiv.org/abs/astro-ph/9405059); [Schnittman, Krolik & Noble 2013](https://arxiv.org/abs/1207.2693)).

**Consequences for this disk.**
- **Thermal photospheric emission is smooth below about H.** Heat released at depth diffuses to the photosphere through several H of optically thick gas, so horizontal structure finer than H (about 0.3 r_g at r = 10 for H/R ≈ 0.03) is averaged out in the emitted flux. A random walk spreads photons sideways about as far as they rise.
- **O's fine filaments behave like dissipation, not density.** Their sizes follow MRI dissipation ribbons, and half of their summed value lies in 5.7% of the disk's area (50% of dissipation in 7.5–10% of the volume in the shearing-box studies). Treating them as a log-normal surface density in a thermal photosphere (mapping Cr) is inconsistent.
- **Sharp emission ribbons are not established physics here.** They would need a meaningful share of the dissipation released within about one optical depth of the photosphere and thermalized there. The simulations above find little dissipation that high in gas-pressure-dominated disks, and coronal dissipation emits X-rays, not visible light.

**Experimental split emission (mapping E, `--disk-flow O-E`, explicitly artistic but energy-conserving).**
- **Two channels.** The field gives a broad tracer (F2's large scales, meso filaments and cavities, O's soft saturation) and an intermittent emissivity (the fine filaments times the parent coupling, unsaturated and non-negative).
- **Shared flux.** The local flux is F(r) [(1 − f) exp(0.6 z_broad)/⟨·⟩ + f D/⟨D⟩]. Both parts are normalized to mean one, so the mean emitted flux equals every other mapping's; f is the share released in intermittent structures (default 0.35, tested 0.25–0.55). Neither part adds light.
- **One temperature law.** The effective temperature follows the total local flux, T ∝ F^β, with β = 1/8 (Cr's restrained value) or the thermalized 1/4. No part is given its own temperature.
- **Frequency shifts.** Both parts are shifted together by the existing g³ intensity factor and approximate colour shift in infall views; stationary views apply no shift, as before.
- **Viewing angle.** Not modelled. An electron-scattering atmosphere would limb-darken the broad part, I(μ) ∝ 1 + 2.06μ (0.42 to 1.29 times the isotropic value from grazing to face-on), and an optically thin layer would limb-brighten as 1/μ. Both need the emitter-frame μ at each crossing.
- **Palettes.** At 10⁴–10⁷ K the visible chromaticity of a blackbody hardly changes above 10⁵ K, so warm palettes remain artistic grading. The ember palette (P5) is artistic.

**Track B morphology (O-B).** Changes only the procedural population:
- a share of fine slots lives 0.35 times as long;
- filaments born together share a tilt offset from a smooth, advected domain field;
- meso filaments are shorter and younger.

These are motivated by the broad lifetime distribution and local variation of MRI structures, not derived from them.

[Report](DISK-01-08.md)

## DISK-01 / 10 production configuration: scientific status of each component

D09 (iteration 09) and its production sampling (`D09-S1-R3`, iteration 10) combine physical models, numerical approximations and artistic choices. Each component is listed with what it is and what it is not.

| Component | What the renderer does | Status |
| --- | --- | --- |
| Light paths | Schwarzschild null geodesics integrated per pixel (Phase 3); multiple disk crossings, capture at the horizon. | Physical model, numerically integrated. Very thin arcs near the critical curve can be shifted or lost by step size and precision. |
| Observer | Radial free fall from rest at 60 r_g, proper time and local frames (Phase 4); film pacing maps 300 s of video nonlinearly to proper time. | Physical trajectory; the pacing is an editing choice. Unchanged in iteration 10. |
| Orbital rotation | Every structure moves at Ω(r) = 1.4 (6 r_g/r)^3/2 rad per disk second. Measured pattern speeds are 0.994–1.003 of this law in both channels. | Keplerian radial dependence; the overall rate (1.4 rad/s at the ISCO) is an artistic time scale. |
| Disk clock | Disk time = observer proper time / 4 on the film clock. | Artistic convention. There is no retarded emission time: the whole disk is evaluated at one global time, with no light-travel delay across it. |
| Procedural structure | F2 multi-scale log-normal tracer with finite-lived epochs (iterations 04–06). | Procedural, not MHD. Scales and lifetimes are motivated by MRI turbulence statistics, not solved. |
| Filaments | O-B morphology (iterations 07–08): finite-lived, sheared filaments in two nested levels, parent coupling, cavities, weak disruption, populations; ±5 rows / ±9 cells search. | Procedural. Sizes, tilts and lifetimes are imposed to resemble MRI dissipation ribbons; filaments do not interact or conserve anything. |
| Intermittent emission | Mapping E: a share f = 0.30 of the mean flux is released in the fine-filament channel, the rest in the broad channel. | Artistic and energy-conserving. Sharp emission ribbons are not established physics for a thermalized photosphere; nothing here is a validated MHD or radiative-transfer result. |
| Mean-flux normalization | Both channels are normalized to mean one per seed, so the mean emitted flux follows the thin-disk profile F(r) ∝ x⁻³(1 − x^−1/2). | A brightness convention, not radiative equilibrium. Time-averaged annular flux departs from F(r) by 1.6–3.0% rms. |
| Effective temperature | T ∝ F^1/4 of the total local flux (Stefan–Boltzmann for a thermalized emitter). | The functional form is physical; the temperature scale and its mapping to colour are not calibrated. |
| Palette | `amber35`: luminance-matched amber with 35% ember tint. | Artistic grading. A disk hotter than about 10⁵ K would appear blue-white. |
| Frequency shifts | Intensity scaled by g³ (capped at g = 4) with an approximate RGB hue shift, g from the Keplerian emitter four-velocity and the ray momentum. | Physical intensity transformation; the colour shift is an approximation, not a shifted spectrum. |
| Exposure integration | A centred 180° box shutter: n stratified midpoint sub-frames per output frame (4; 8 then 16 over the 2 s before 5 r_g; 16 inside), each evaluating camera, observer state and disk time at its own film time; scene-linear radiance averaged in float32; display applied once. | Physical model of a film camera's exposure, in video time. Converged for this content (iteration 09 §7). |
| Spatial sampling | S1: 2×2 stratified sub-pixel rays per pixel with the sub-pixel footprint, box-filtered. | Numerical integration of the pixel footprint (antialiasing). Within 0.2% radiance of an 8×8 reference. |
| Field reuse | R3: one field per exposure stratum, m = ceil(d / 1 texel) strata, d = the inner edge's displacement over the exposure; exact regeneration on the diagnostic clock. | Numerical approximation of the per-sample field: piecewise-constant in time within an exposure. Bounded against exact regeneration (iteration 10 §4). |
| Display | Bloom, cinematic grade, T2 wide-shoulder tone curve, −0.5 EV, sRGB; BT.709 limited-range video. | Artistic display transform. |
| Not modelled | Finite thickness, optical depth and vertical structure, limb darkening or brightening, polarization, Kerr spin, disk self-irradiation, retarded time, tidal effects on the observer. | — |

[Report](DISK-01-10.md)

## TEMPORAL-01 / 02 boundary integration, clocks and units (I7; no change to the physics)

- **Units.** The observer model (`cosmic_engine/infall.py`) uses geometric units, G = c = M = 1. `proper_time` is the observer's proper time in units of M (GM/c³), `observer_radius` is in M, and the disk's material clock is `disk_time = proper_time / 4` (an artistic slowdown of the material relative to the observer), also in M. Film time is playback seconds. For scenario B, 1 M ≈ 4,925.6 s. Every preset starts the fall at `fall_start = 60` r_g: the film's fall from 60 to 0.75 r_g takes (2 / (3√2)) (60^{3/2} − 0.75^{3/2}) = 218.78 M of observer proper time (about 1.078 × 10⁶ s, 12.47 days), shown in 300 s of film, and the material clock advances 218.78 / 4 = 54.70 M (about 2.69 × 10⁵ s, 3.12 days). (Corrected in TEMPORAL-01/03: TEMPORAL-01/02 quoted 77.2 M and 4.4 days, which is the interval from 30 r_g, `RadialInfall`'s default, not the film's 60.) Four clocks are distinct: geometric time (units of M; the coordinate and proper times of the model), the observer's proper time `proper_time` (M), the material clock `disk_time` (M, an artistic quarter of proper time), and film playback time (seconds; `InfallTimeline` maps it to proper time, non-linearly, with the horizon at 80% of the film). The trajectory is unchanged in I7; physical clocks and source time belong to I8 and I9.
- **Shadow boundary.** The higher-order disk images lie on and just outside the critical curve, a few pixels wide, and move across pixels within an exposure; a boundary pixel is the time integral of that narrow, bright, moving feature, so four time samples see it in four places. The geometric refinement (`boundary_refine`/`boundary_total`) flags the band the critical angle α_c(r) sweeps over the exposure (the falling observer's aberrated critical cosine, `ring_critical_cosine`), ± 2 pixels, and integrates only those pixels with more samples. It is exact geometry; it neither blurs the shadow nor widens or suppresses the ring.
- **Spatial limit at the boundary.** Far from the hole (14–60 r_g) the narrow higher-order images are unresolved by the 2 × 2 spatial footprint: 4 × 4 spatial samples change the boundary pixel values by 110–430% (p99). Temporal integration converges to the 2 × 2 estimate of the pixel, not to the converged pixel. Recorded for the footprint work (I10 or a RING follow-up).
- **Material field.** The exact field per temporal sample replaces the R3 reuse in the preferred configuration (R3 was the largest non-boundary error at 5–42 r_g). Interpolating fields was not adopted: D5's thermal response is non-linear in the advected material.
- **Retarded time** is still not modelled (instantaneous-field approximation, documented and accepted only as an approximation). The 10–20 r_g/c emission-delay scale between direct and higher-order images is about 0.6–1.1 days for scenario B: an I9 question.

[Report](TEMPORAL-01-02.md)

## TEMPORAL-01 / 01 temporal integration (I7; no change to the physics)

- **What a frame is.** The exposure-integrated scene-linear radiance over a box shutter (180° at 60 FPS: 1/120 s), estimated by stratified midpoint samples; each sample evaluates the observer, camera and lensing at its own time, and the disk field at its own time or its R3 stratum's. Presentation is applied once to the average. Motion blur is a presentation choice; more samples only reduce quadrature error.
- **Instantaneous-field approximation.** The whole disk is evaluated at one global disk time per sample. There is no retarded emission time: the near side, the far side and the higher-order images show the same material age, although their light left at times differing by order 10–20 r_g/c near the photon sphere. The disk clock (proper time / 4, almost stopped after the horizon) is cinematic. Both are I8 and I9 questions; neither causes a temporal discontinuity.
- **Observer.** Radial free fall; film time maps to proper time continuously in value and rate; the rate's derivative steps at the horizon (240 s) by design.
- **Stars.** A star's image is a Gaussian the width of the sample footprint, so its per-pixel shape depends on the spatial sample count (its flux does not). The explicit-star walk can lose up to a third of a compact image's light near the photon sphere (preserved for I10).

[Report](TEMPORAL-01-01.md)

## CINEMA-01 / 03 presentation reference (not physics; preset I6-REF)

- **Invalid light.** The spectral basis is an approximation; in a few pixels (at most 130 of a 4K frame) its error makes luminance negative. Such light does not exist. The display now drops it before scattering; the stored radiance keeps it. Valid colours with a negative sRGB channel are kept.
- **Delivery.** The output code inverts an assumed display (sRGB, 2.2 power, or BT.1886 with zero black). It carries no physics and no artistic contrast.

[Report](CINEMA-01-03.md)

## CINEMA-01 / 02 refined presentation (not physics; preset I6-R1)

The same radiance through a different curve: on x = Y^0.8 P^0.2, an exponent of 1.15 above 0.03 (dark surround), then x(1 + x/4)/(1 + x) easing toward 1 from 0.65; 35% highlight desaturation; 40% white balance; 4.5% glare. These are artistic choices.

**A physical note.** Blueshifted M-giant light (g = 3–4) lies about 0.008 in u′v′ on the green side of the blackbody curve, because of molecular bands. The greenish sky at the horizon is this light, amplified by the white balance.

[Report](CINEMA-01-02.md)

## CINEMA-01 / 01 presentation (not physics; preset I6-DEV)

Everything after the stored scene-linear radiance is presentation. In the new display, 6% of each pixel's light is scattered into a halo (Gaussians of 0.15°, 0.45° and 1.35°), falling roughly as 1/θ², the Stiles–Holladay law; widths and strength are artistic. Then one exposure, a half-way chromatic adaptation to the disk's white, gamut compression at constant luminance, and a tone curve. Disk and sky are exposed separately (about 46 stops apart physically).

**Disk edge.** Beyond the outer edge the averaged coverage should be exactly zero. Float32 rounding left about 10⁻⁷ scene units, and up to 0.04 in a few pixels. `disk_edge_exact` removes it.

[Report](CINEMA-01-01.md)

## LIGHT-01 / 03 bounded thermal material (experimental; preset I5-B)

**Local flux.** q = m²/(1 + m²/10), F = F_PT(r) q/⟨q⟩(r), T = (F/σ)^1/4. ⟨q⟩(r) is a cubic in radius fitted to the field's long-run ring means, then fixed. It replaces LIGHT-01/02's single constant, which did **not** conserve each ring's flux.

**Why the bound.** In a radiation-pressure disk the one-zone thickness is proportional to flux: H/r reaches 0.1 at 10 times the mean flux at 14–18 r_g, for scenarios B and C. The one-zone model is steady; it sets a scale, not the structure of a transient. Knots are still narrower than the disk is thick and change faster than its thermal time.

**Filtered colour.** Pixels average radiance. The colour is that of the blackbody whose visible slope d ln Y/d ln T equals the mixture's (Δu'v' ≤ 0.004 for 3,500–150,000 K).

**Warm sky.** At g of about 1.5–2.8, M giants' infrared light is shifted into view and dominates the warm features; it turns neutral by g = 3.

[Report](LIGHT-01-03.md)

## LIGHT-01 / 02 source spectra, scenario and thermal material (experimental; production unchanged)

**Sources.**
- **Stars:** ATLAS9 and PHOENIX atmospheres, solar abundance, three luminosity classes, surface gravity following temperature. Spectral temperatures are floored at 3,400 K (supergiants) and 3,200 K (giants), because the catalogue's temperature scatter is unbounded.
- **Galaxy components:** composite populations matched to the accepted rest colours.
- **Extinction:** CCM/O'Donnell below 1.8 µm, Gordon et al. 2021 beyond. Dense sightlines may differ by about 20% at g ≈ 8.
- **Unresolved light:** linear in its populations, carried by 12 coefficient maps, so filtering averages radiance itself.

**Disk.** Page–Thorne, zero torque at 6 r_g, shown only over 6–18 r_g: 28.5% of the full disk's luminosity. Proposed scenario: 10⁹ M☉ at 3% of Eddington (3.77 × 10³⁸ W, T_max 29,225 K, horizon diameter 39.5 AU). The α disk is thin (H/r ≤ 0.011) and effectively thick (τ_eff ≥ 13), and radiation-pressure dominated, which is formally unstable.

**Thermal material D5 (phenomenological amplitude).** F = F(r) m²/⟨m²⟩, T = (F/σ)^1/4, so each ring keeps its Page–Thorne flux. Pixels average the material's *radiance*, not its field: four stored responses per texel, interpolated at g·T (p99 error 3.7% above 5,000 K; colour taken from the blackbody of equal brightness). Scattering limb law I(µ) ∝ 1 + 2.06 µ, with µ in the gas's frame. D09 alone implies 0.074 dex of temperature scatter; D5 has 0.15 dex. Quasar studies have proposed 0.35–0.50 dex, which is disputed.

**Frequency across a footprint.** At fixed E and L_z, g(r) = √(1 − 3/r)/(E − L_z r^−3/2), within 0.6% of traced sub-rays. Rendered frames showed no visible benefit from it.

**Film clock.** For the proposed mass the film compresses proper time 3,590× on average (84× inside the horizon). The disk texture turns 5.1× faster than the Keplerian rate used for the Doppler shift.

[Report](LIGHT-01-02.md)

## LIGHT-01 / 01 relativistic spectral transport (experimental `sky02s` / `sky02gs`, `disk_spectral` D1–D3; production unchanged)

**Established transformations (not choices).**
- Frequency ratio g = (−p·u_obs)/(−p·u_em) with p the future-directed photon momentum (the renderer traces the reversed ray). For the raindrop observer and a static source at infinity, g = 1/E with E = 1 + √(2/r) cos α (α from the outward radial). For a Keplerian disk emitter (r ≥ 6), −p·u_em = γ(E/√(1 − 2/r) − v p_φ̂), v = 1/√(r − 2). Both match an independent Painlevé–Gullstrand four-momentum trace to about 1e-10 at every image order, from 60 r_g to the film end (LIGHT-01-01 §3).
- Vacuum transport conserves I_ν/ν³: I_ν,obs(ν) = g³ I_ν,em(ν/g), I_λ,obs(λ) = g⁵ I_λ,em(gλ), bolometric g⁴. A shifted blackbody is exactly a blackbody at gT, with no additional factor.
- Band-limited (visible) radiance does not scale as g³ or g⁴. A 5,000 K surface brightens as g^2.5–8 across g = 0.4–8; a 10⁵ K surface as g^1.1–1.2 (Rayleigh–Jeans).
- Point sources: F_ν,obs(ν) = μ g³ F_ν,em(ν/g), with μ the observer-frame Jacobian (aberration included), applied once. Extended sources: radiance transformed, flux by integration over the observer's solid angle.

**Model choices (assumptions).**
- **Stars and galaxy components:** blackbodies at the catalogue T_eff, reddened in the emitted frame, then shifted. The background is an effective distant source spectrum (not distributed relativistic dust transfer).
- **Extinction:** CCM89 with O'Donnell 1994, R_V = 3.1, applied in the emitted frame. It is extrapolated beyond 3.3 µm (A_λ/A_V < 0.03 there) and held below 100 nm.
- **Normalisation:** the rest-frame luminance stays the catalogue's (V ≈ Y, with Y now the defined band). The spectra are normalised once in the source frame, never after the shift.
- **Colour:** the CIE 1931 2° table (official 1 nm data); linear sRGB/D65 with no chromatic adaptation; negative components kept through accumulation.
- **Disk:** an optically thick thermal surface with the Page–Thorne (Novikov–Thorne, Schwarzschild, zero-torque) profile, T ∝ F^1/4, peaking at r ≈ 9.5. The D09 field enters once, either as emissivity (D1) or as local flux, T = T(r)·m^1/4 (D2). D3 adds a colour correction f^−4 B(fT). Grey opacity is unchanged.
- **Presentation:** the disk constant (scene units per cd m⁻²) and the sky gain are presentation choices; the physical disk-to-starlight ratio is about 10¹⁴.

**Scenario (proposed for review).** A thin disk around a supermassive black hole: M ~ 10⁹ M☉ at 3% Eddington, T_max ≈ 29,000 K.
- Every physically plausible thin disk at 6–18 r_g is blue-white (x, y ≈ 0.24–0.27). The golden palette is artistic.
- Stellar-mass disks peak near 10⁷ K and would be lethal: about 2×10⁸ m s⁻² of tidal stretching across 2 m at the horizon.
- Below about 1% Eddington the flow is not a thin disk.
- The observer's survival is a narrative assumption.

**Approximations in the spectral path.**
- **Tables:** compact lookup tables in (T, A_V, g) and in (direction, g), validated against the float64 reference: p99 0.4% and maximum 1.2% in luminance, Δu'v' ≤ 0.002.
- **Population tables:** they hold the exact twelve-type mixture with per-shell extinction at 2.8° resolution.
- **Disk crossings:** the centre ray's g with per-part emission. Across 8K pixels this agrees with per-sub-ray transport to within about 1% (up to 6% at the inner edge on the cool stress case).
- **Domain:** g within [0.25, 12], clamped outside. The film reaches 0.38–8.2.

[Report](LIGHT-01-01.md)

## SKY-01 / 03 final I4 validation (the accepted sky02 / sky02g unchanged)

**Cutoff.** The accounting-v2 candidate cutoff is exact in expectation at the operating limit. With the generator's linear-in-shell extinction, a faint-integral star can be resolved only if extinction rises by more than V_cand − v_lim across a shell, which happens for 2 stars in 2.7 million at v_lim 12 and none at 11.

**Strong-field fallback zones.** The pixel footprint maps to a long, narrow strip of the source sky. Each star in it forms a separate PSF-sized image carrying μF (μ < 1 there), so the correct appearance is a speckle of point images. The explicit set renders its members exactly. Fainter stars enter through the mean map with exact aggregate flux but without their points, and stars down to V ≈ 9 are visible in sky02g.

**Forward mapping.** Schwarzschild symmetry reduces the inverse map to Φ(α) per observer radius. Images of a source at (Φ_s, ψ_s) solve Φ(α) = Φ_s + 2πk (azimuth ψ_s) or 2π(k + 1) − Φ_s (ψ_s + π), with point magnification μ = sin α / (|sin Φ_s| |dΦ/dα|). μ diverges on the axis, where an Einstein ring forms and the inverse kernel or a source-size model must be used. Validated against the renderer within 0.11 px and 0.2%.

**HDR.** Per-sample scene radiance is written to a half-float target (maximum 65,504, clamped). The maxima are bright magnified, blueshifted star images near the critical curve, leaving 135× headroom at 60 r_g and 2.9× at 1 r_g.

**Galaxy.** 0.46° is the disk scale length; the disk meets the local sky at 2.8 r_d (2.6° major axis). The total-light independence of inclination belongs to the adopted transparent-disk normalisation, not to dusty galaxies in general. [Report](SKY-01-03.md)

## SKY-01 / 02 sky candidate (experimental `sky_model=sky02` / `sky02g`; S0 default and the SKY-01/01 control unchanged)

**Accounting v2.** Resolved and unresolved stars come from one fine grid (512 × 1024 directions × 160 shells) and one threshold per voxel, m_cand = v_cand − μ − A_mid (v_cand = 12.5):
- the Gaussian tail of the luminosity function above it is integrated into the faint map;
- the part below it is Poisson-sampled with the same truncation, each candidate taking extinction along its own voxel's sight line;
- an operating limit V ≤ v_lim moves fainter candidates into the unresolved map at their own pixel, so every star is counted exactly once.

Measured: threshold invariance to 5.6e-16; realised/expected 0.996.

**Structured galaxies** are analytic surface-brightness fields, not images:
- an exponential disk at Freeman's μ0 = 21.0 V mag/arcsec² and a de Vaucouleurs bulge (R_e = 0.35 r_d, μ_e = 20.5);
- two logarithmic arms with varying pitch, plus dust lanes on their concave edges;
- H II knots in a young (11,000 K) component;
- foreground extinction from the model's own dust column.

An inclined transparent disk is brighter by the path length 1/q, so the total light is independent of inclination. Dust optical depth also scales with 1/q, capped at 4. Surface brightness is conserved by distance and by lensing. A galaxy's contrast against the sky is therefore set by where it lies relative to our galaxy's band, not by its distance. The adopted neighbour is 35° from the hole toward the north galactic pole (b = 24°), at 400 kpc with r_d = 3.2 kpc. This is a fictional configuration, not a fit.

**Bright stars in the lensed fallback.**
- **Hybrid.** The 4,096 brightest stars are evaluated exactly wherever the cell probes give out: a coarse index walked along the kernel's major axis. The mean map then holds faint stars only.
- **Parent PSF.** Sub-samples of a graded pixel use the parent's footprint for the star kernel, so sub-sample flags do not change star shapes.

**Sky-to-disk ratio (`sky02g`).** An artistic radiance gain of 2.83 (+1.5 EV) on the sky only. It is labelled as presentation, is not intrinsic radiance, and its final grading belongs to I6.

**Precision note.** The per-sample scene target is half float, with a maximum of 65,504. A star's peak radiance grows as 1/pitch², times the magnification. The brightest catalogue star has about 100× headroom at the 8K pitch, but synthetic stars about 10× brighter than any real one overflow at 8× finer pitch.

[Report](SKY-01-02.md)

## SKY-01 / 01 background universe (experimental `sky_model=sky01`; the default S0 sky is unchanged)

**S0 is artistic.** Its stars are one per cell of two cubic lattices, sampled on a sphere: about 180,000 effective stars. Their brightness spans 7 magnitudes (log N slope 0.12–0.14 dex/mag), and their colours run 5,100–7,400 K, uncorrelated with brightness.
- **Bullseyes.** The lattice leaves holes and concentric rings around its six axes.
- **Near-field dust.** Its three dust clouds are evaluated from the observer's position at black-hole-scale distances, so their light changes 3–4.5× during the fall.

**SKY-01 is a stellar population model of a fictional disk galaxy** seen from inside its disk (`cosmic_engine/sky_model.py`). It is not the Milky Way, and no real location is implied.
- **Structure:**
  - twelve stellar types (absolute magnitude M_V with a Gaussian spread, effective temperature, local space density, scale height), with solar-neighbourhood-scale values;
  - an exponential thin disk (type-dependent scale heights), a thick disk, a flattened halo and a bulge;
  - a 3D dust density: an exponential layer times a log-normal clumpy field with a Kolmogorov-like spectrum.
- **Photometry:** apparent magnitude V = M_V + 5 log₁₀(d / 10 pc) + A_V, and flux ∝ 10^(-0.4 V). V is identified with luminance Y.
- **Colour:** a blackbody at the star's temperature, reddened by A_λ/A_V = (λ / 551 nm)^-1.3 (an optical power-law approximation), converted with the CIE 1931 fit used for the disk.
- **Resolved stars:** those with V ≤ 11 are drawn by Poisson sampling of a direction × distance grid, with each star's extinction integrated along its own line of sight.
- **Unresolved light:** fainter stars are integrated analytically from the same densities and dust into the unresolved light (Gaussian tail of 10^(-0.4 M)), so the two parts never double count.
- **Calibration:** whole-sky counts of 5,202 at V < 6 and 403,887 at V < 10, against about 5,000 and 380,000; log N slope 0.47 dex/mag.
- **Presentation:** one presentation constant matches S0's all-sky mean luminance.

**Rendering.** The background is a celestial sphere at infinity: radiance depends on direction only, so there is no parallax, and observer motion acts through aberration and lensing.
- **Stars** are unresolved point sources: flux-normalised Gaussian kernels whose observer-plane width is pixel integration (σ = 0.62 px) or a presentation PSF, mapped to the source plane by the lens Jacobian. An image therefore carries μF, as in the accepted point-strip treatment.
- **The converged mean.** Where a kernel exceeds the cell-probe window, the resolved stars' mean radiance (a mip-mapped cube map) replaces it. That mean varies over the sky, unlike the seed-calibrated S0 constants.
- **Extended sources** are analytic surface-brightness profiles: exponential disk plus de Vaucouleurs bulge.
- **Validation:**
  - flux conserved to 0.03% at three resolutions;
  - lensed total magnification of a single star within 0.15% of the float64 closed form at three states.
- **Approximations:**
  - no binaries, clusters, variables, proper motions or scattering nebulae;
  - RGB blackbody colours (Teff is kept per star for I5);
  - the sky × transmission product at disk-image edges (section 11 of the report). [Report](SKY-01-01.md)

