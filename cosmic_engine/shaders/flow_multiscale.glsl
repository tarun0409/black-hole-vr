// DISK-01/05 experiment F2: multi-scale finite-lifetime structure.
// Included after flow_field.glsl only when FLOW_F2 is defined; F is unchanged.
//
// F renews every scale with one lifetime, so all scales are sheared equally and
// the disk reads as uniformly combed. F2 sums four scale components. Each is
// renewed in epochs like F, moves at the local Keplerian rate within an epoch,
// and has its own renewal bands, offset so no band boundaries coincide.
//  * Lifetime shortens with size as l^(2/3), the Kolmogorov-like scaling of an
//    eddy turnover time, used here as an artistic proxy: large structures persist
//    and shear into arcs while small ones renew before they are combed out.
//  * Amplitude per scale follows l^(1/3) (a passive-scalar inertial-range slope).
//  * A slowly renewed large-scale envelope modulates the two finest scales
//    (intermittency), giving regions dense with fine filaments and quieter regions.
// None of this solves MHD. It is procedural structure with motivated scalings.
uniform float flow_f2_lifetime;       // lifetime of the largest scale, local orbital periods
uniform float flow_f2_intermittency;  // log-amplitude width of the fine-scale envelope
uniform float flow_f2_gain;           // calibrated so the tracer standard deviation matches F

const vec4 f2_frequency = vec4(0.45, 1.2, 3.1, 8.0);   // cycles per r_g (wavelength 2.2 to 0.125 r_g)
const vec4 f2_weight = vec4(1.0, 0.72, 0.52, 0.375);    // (f / f0)^(-1/3)
const float f2_band_width = 0.24;                       // ln r, as in F

float f2_noise(vec2 q, float frequency, float salt) {
    vec3 x = vec3(q * frequency, 3.7 * salt) + flow_key;
    // A gentle domain warp keeps features off the value-noise lattice directions.
    vec2 warp = vec2(noise(0.5 * x + vec3(5.2, 1.3, 0.0)), noise(0.5 * x + vec3(-2.8, 7.1, 0.0))) - 0.5;
#ifdef K_WARP
    // DISK-01/07 K: stronger, lower-frequency warp of the two finest scales only.
    if (salt >= 3.0 && salt < 5.0) {
        warp = vec2(noise(0.25 * x + vec3(5.2, 1.3, 0.0)), noise(0.25 * x + vec3(-2.8, 7.1, 0.0))) - 0.5;
        warp *= 2.6 / 1.1;
    }
#endif
#ifdef K_GRADIENT
    // DISK-01/07 K: gradient noise (quintic) in place of value noise at every scale.
    float n = gnoise(x + vec3(1.1 * warp, 0.0));
#else
    float n = noise(x + vec3(1.1 * warp, 0.0)) - 0.5;
#endif
#ifdef K_RIDGE
    // DISK-01/07 K: resolved creases along the zero set of the two finest scales.
    // sqrt(n^2 + e^2) is a smooth |n|; e sets the crease width relative to the gradient.
    if (salt >= 3.0 && salt < 5.0) {
        n = 0.0975 - sqrt(n * n + 0.0004);
        n *= 1.70;
    }
#endif
    return n;
}

float f2_epoch(vec2 p, float r, float wc, float cadence, float age, float epoch, float band,
               float frequency, float salt) {
    vec2 q = flow_turn(p, -wc * flow_time - (flow_omega(r) - wc) * age * cadence);
    vec2 offset = 17.0 * vec2(sin(2.37 * epoch + band + salt), sin(1.73 * band - 0.81 * epoch + 2.1 * salt));
    return f2_noise(q + offset, frequency, salt);
}

float f2_band(vec2 p, float r, float band, float offset, float lifetime, float frequency, float salt) {
    // Band b spans radial coordinate [b, b + 1); its inner edge sets the reference rate.
    float wc = flow_omega(flow_radii.x * exp(f2_band_width * (band - offset)));
    float cadence = 0.5 * lifetime * flow_tau / wc;
    vec2 local = flow_turn(p / r, -wc * flow_time);
    float phase = flow_time / cadence + 1.8 * noise(vec3(2.7 * local, band + 7.0 * salt) + flow_key)
                + 0.63 * band + 0.37 * salt;
    float k = floor(phase);
    float age = fract(phase);
    float s = smoothstep(0.0, 1.0, age);
    return cos(0.25 * flow_tau * s) * f2_epoch(p, r, wc, cadence, age + 1.0, k - 1.0, band, frequency, salt)
         + sin(0.25 * flow_tau * s) * f2_epoch(p, r, wc, cadence, age, k, band, frequency, salt);
}

float f2_component(vec2 p, float r, float lifetime, float frequency, float salt) {
    float offset = fract(0.618034 * salt);
#ifdef F2_REMOVE_OFFSET
    offset = 0.0;
#endif
    float radial = log(r / flow_radii.x) / f2_band_width + offset;
    float band = floor(radial);
    float s = smoothstep(0.0, 1.0, radial - band);
    return cos(0.25 * flow_tau * s) * f2_band(p, r, band, offset, lifetime, frequency, salt)
         + sin(0.25 * flow_tau * s) * f2_band(p, r, band + 1.0, offset, lifetime, frequency, salt);
}

float f2_value(vec2 p) {
    float r = max(length(p), 1e-4);
    float total = 0.0;
    // Envelope: a coarse, long-lived component, standardized (value noise sd ~ 0.12).
#ifdef MORPH_SKIP_ENVELOPE
    // DISK-01/08: with parent coupling on, the filament modulation does not use the
    // envelope and the replaced fine components are absent, so it is evaluated only
    // when coupling is off. Output is bit-identical (docs/DISK-01-08.md).
    float envelope = 1.0;
    if (morph_mix.z <= 0.0) {
        envelope = exp(flow_f2_intermittency * f2_component(p, r, 2.0 * flow_f2_lifetime, 0.30, 9.0) / 0.12
                       - 0.5 * flow_f2_intermittency * flow_f2_intermittency);
    }
#else
    float envelope = exp(flow_f2_intermittency * f2_component(p, r, 2.0 * flow_f2_lifetime, 0.30, 9.0) / 0.12
                         - 0.5 * flow_f2_intermittency * flow_f2_intermittency);
#endif
#ifdef FLOW_MORPH
    float coarse = 0.0;
#endif
    for (int i = 0; i < 4; ++i) {
#ifdef F2_REMOVE_SINGLE
        if (i > 0) break;
#endif
#ifdef MORPH_FINE
        if (i == 3) break;  // DISK-01/07: the finest scale is replaced by morph_fine below
#endif
#ifdef MORPH_TWO_LEVEL
        if (i == 2) break;  // DISK-01/07: both fine scales are replaced by nested filaments
#endif
        float lifetime = flow_f2_lifetime * pow(f2_frequency[0] / f2_frequency[i], 2.0 / 3.0);
#ifdef F2_REMOVE_LIFETIME
        lifetime = flow_f2_lifetime;
#endif
        float weight = f2_weight[i];
#ifdef F2_FINE_WEIGHT
        if (i == 3) weight = 0.60;
#endif
#ifdef F2_REMOVE_AMPLITUDE
        weight = 1.0;
#endif
#ifdef F2_REMOVE_INTERMITTENCY
        envelope = 1.0;
#endif
        float component = weight * f2_component(p, r, lifetime, f2_frequency[i], float(i + 1));
        total += i >= 2 ? envelope * component : component;
#ifdef FLOW_MORPH
        if (i < 2) coarse += component;
#endif
    }
#ifdef MORPH_FINE
#ifndef MORPH_NO_RAW  // DISK-01/08: calibration-only path, compiled into a separate program
    if (morph_raw >= 2) return morph_raw_value(p, r);
#endif
    total += morph_fine(p, r, coarse, envelope);
    // Optional cavities: emissivity suppressed where the parent scales are low.
    total -= morph_nest.z * smoothstep(0.8, 1.8, -coarse / 0.2045);
#endif
#if defined(MORPH_FINE) || defined(K_GRADIENT) || defined(K_RIDGE) || defined(K_WARP)
    total -= morph_offset;
    if (morph_raw == 1) return total;
#endif
    // Soft saturation instead of a hard clamp: amplified fine structure in active
    // regions approaches the [0, 1] limits smoothly instead of forming flat patches.
#ifdef F2_REMOVE_SATURATION
    return clamp(0.5 + flow_f2_gain * total, 0.005, 0.995);
#else
    return 0.5 + 0.495 * tanh(flow_f2_gain * total / 0.495);
#endif
}
