// DISK-01/07 experimental intrinsic morphology (non-default; F and F2 are unchanged).
// Included between flow_field.glsl and flow_multiscale.glsl when a morphology field
// is selected. Everything here is a procedural tracer with motivated statistics,
// not a solution of MHD.
//
// K  replaces F2's value noise (gradient noise, ridged creases, stronger warping).
// L  replaces F2's finest component(s) with explicit finite-length filaments that live
//    in co-rotating polar cells, are born with a trailing tilt, are advected and
//    sheared exactly by differential rotation, and fade in and out individually.
//    Two levels can be nested: level 1 (fine) is concentrated inside level 0.
// M  couples the filament layer to F2's own large scales (clusters, quiet regions).
// N  adds weak, renewed coherent displacement (curl of a stream function) and
//    per-filament bending and shear variation.

float f2_component(vec2 p, float r, float lifetime, float frequency, float salt);

#ifndef MORPH_CELL_SEARCH
#define MORPH_CELL_SEARCH 3   // cells searched each side; covers drift and shear over a lifetime
#endif
#ifndef MORPH_ROW_SEARCH
#define MORPH_ROW_SEARCH 1    // rows searched each side
#endif
#ifndef MORPH_GRADIENT_SCALE
#define MORPH_GRADIENT_SCALE 0.585  // measured: value noise sd 0.166, raw gradient noise sd 0.283
#endif

// ---------------------------------------------------------------- gradient noise
vec3 m_grad(ivec3 c) {
    const vec3 g[12] = vec3[12](vec3(1, 1, 0), vec3(-1, 1, 0), vec3(1, -1, 0), vec3(-1, -1, 0),
                                vec3(1, 0, 1), vec3(-1, 0, 1), vec3(1, 0, -1), vec3(-1, 0, -1),
                                vec3(0, 1, 1), vec3(0, -1, 1), vec3(0, 1, -1), vec3(0, -1, -1));
    return g[cell_id(c, 0x68e31da4u) % 12u];
}

// Perlin gradient noise with quintic (C2) interpolation, scaled to the value
// noise's measured standard deviation (0.166) so F2's weights and envelope keep their meaning.
float gnoise(vec3 x) {
    ivec3 i = ivec3(floor(x));
    vec3 f = fract(x);
    vec3 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    float n000 = dot(m_grad(i), f);
    float n100 = dot(m_grad(i + ivec3(1, 0, 0)), f - vec3(1, 0, 0));
    float n010 = dot(m_grad(i + ivec3(0, 1, 0)), f - vec3(0, 1, 0));
    float n110 = dot(m_grad(i + ivec3(1, 1, 0)), f - vec3(1, 1, 0));
    float n001 = dot(m_grad(i + ivec3(0, 0, 1)), f - vec3(0, 0, 1));
    float n101 = dot(m_grad(i + ivec3(1, 0, 1)), f - vec3(1, 0, 1));
    float n011 = dot(m_grad(i + ivec3(0, 1, 1)), f - vec3(0, 1, 1));
    float n111 = dot(m_grad(i + ivec3(1, 1, 1)), f - vec3(1, 1, 1));
    float n = mix(mix(mix(n000, n100, u.x), mix(n010, n110, u.x), u.y),
                  mix(mix(n001, n101, u.x), mix(n011, n111, u.x), u.y), u.z);
    return MORPH_GRADIENT_SCALE * n;
}

// ---------------------------------------------------------------- filament layers
// One parameter block per level (0: meso or single, 1: fine).
uniform vec4 morph_rows[2];    // row height (ln r), cells per ring, slots per cell, spawn probability
uniform vec4 morph_life[2];    // lifetime (local orbital periods), lifetime spread, shear variation, length log-sigma
uniform vec4 morph_shape[2];   // birth width, half-length (r_g at r = 10; both scale with r), birth tilt, tilt spread (rad)
uniform vec4 morph_deform[2];  // curvature, S-bend (fraction of length), log-amplitude sigma, log-width sigma
uniform vec4 morph_detail[2];  // taper flatness (1 spindle .. 3 ribbon), width modulation, knot contrast, knots per length
uniform vec4 morph_mix;        // level 0 weight, level 1 weight, parent coupling, displacement (r_g)
uniform vec4 morph_nest;       // child concentration in level 0 (0..1), level 0 raw mean, cavity depth, unused
uniform float morph_offset;    // calibrated mean of the raw total
uniform int morph_raw;         // calibration only: 1 raw total, 2 raw level 0, 3 raw nested level 1
uniform ivec2 morph_search[2]; // rows and cells searched each side, per level (0 = compile-time defaults)
#ifdef MORPH_PREFILTER
// JOURNEY-01/02: analytic texel prefilter (outer domains only). A filament's Gaussian cross-section (sigma = width) is
// convolved with a Gaussian of sigma morph_prefilter (r_g, a fraction of the texel): width -> sqrt(w^2 + s^2), amplitude
// x w / sqrt(w^2 + s^2), so the integrated brightness across the filament is unchanged and nothing narrower than the
// grid can represent is point-sampled (the beading of JOURNEY-01/01).
uniform float morph_prefilter;
#endif
#ifdef MORPH_DISPLACEMENT_LOOP
uniform int morph_loop_count;  // 4; a uniform so the displacement loop is not unrolled
#endif

const float m_pi = 3.14159265;

uint m_seed() {
    return hash(uint(int(flow_key.x * 1000.0)) ^ hash(uint(int(flow_key.y * 1000.0)) ^ 0x2545f491u));
}

float m_rand(uint h, uint k) { return random(hash(h ^ (k * 0x27d4eb2du))); }

float m_gauss(uint h, uint k) {
    float u = max(m_rand(h, k), 1e-7);
    return sqrt(-2.0 * log(u)) * cos(flow_tau * m_rand(h, k + 101u));
}

float m_wrap(float a) { return a - flow_tau * floor(a / flow_tau + 0.5); }

#ifdef MORPH_INDEXED
// DISK-01/08: the same layer from per-timestamp filament records and a candidate index
// (flow_morphology_indexed.glsl, included after this file).
float morph_layer(vec2 p, int level);
#else
float morph_layer(vec2 p, int level) {
    vec4 rows = morph_rows[level], life_p = morph_life[level];
    vec4 shape = morph_shape[level], deform = morph_deform[level], detail = morph_detail[level];
    float r = max(length(p), 1e-4);
    float phi = atan(p.y, p.x);
    float dl = rows.x;
    float cells = rows.y;
    float cell_angle = flow_tau / cells;
    int row = int(floor(log(r / flow_radii.x) / dl));
    uint seed = m_seed() ^ (uint(level) * 0xb5297a4du);
    float omega_here = flow_omega(r);
    float tilt_max = max(abs(shape.z + shape.w), abs(shape.z - shape.w));
    float bound_cos = cos(min(tilt_max, 1.5));
    float bound_sin = sin(min(tilt_max, 1.5));
    float reach_along = shape.y * exp(2.5 * life_p.w);  // at r = 10; draws truncated at 2.5 sigma
    float reach_across = reach_along * (abs(deform.x) + abs(deform.y))
                       + 6.0 * shape.x * exp(2.5 * deform.w) * (1.0 + abs(detail.y));
    float total = 0.0;
    int row_search = morph_search[level].x > 0 ? morph_search[level].x : MORPH_ROW_SEARCH;
    int cell_search = morph_search[level].y > 0 ? morph_search[level].y : MORPH_CELL_SEARCH;
    for (int dj = -row_search; dj <= row_search; ++dj) {
        int j = row + dj;
        float rj = flow_radii.x * exp((float(j) + 0.5) * dl);
        float wj = flow_omega(rj);
        // Cells co-rotate with their row's reference rate.
        int k0 = int(floor((phi - wj * flow_time) / cell_angle));
        for (int dk = -cell_search; dk <= cell_search; ++dk) {
            int k = k0 + dk;
            int canonical = k - int(cells) * int(floor(float(k) / cells));
            for (int s = 0; s < 4; ++s) {
                if (float(s) >= rows.z) break;
                uint h = hash(seed ^ hash(uint(j + 8192) * 0x9e3779b9u ^ hash(uint(canonical) * 0x85ebca6bu
                                                                             ^ uint(s) * 0xc2b2ae35u)));
                // Each slot renews on its own schedule, so populations never reset together.
                float life = life_p.x * flow_tau / wj * (1.0 + life_p.y * (2.0 * m_rand(h, 1u) - 1.0));
                float generation = flow_time / life + m_rand(h, 2u);
                float g = floor(generation);
                float a = generation - g;
                uint hg = hash(h ^ (uint(int(g) + 65536) * 0x632be5abu));
                if (m_rand(hg, 3u) > rows.w) continue;
                float age = a * life;
                float rc = flow_radii.x * exp((float(j) + m_rand(hg, 4u)) * dl);
                float wc = flow_omega(rc);
                // Birth position in the row's cell frame; each material point then keeps its
                // own Keplerian rate, so the filament is advected and sheared exactly.
                float phi_birth = (float(k) + m_rand(hg, 5u)) * cell_angle + wj * (flow_time - age);
                float shear = 1.0 + life_p.z * (2.0 * m_rand(hg, 6u) - 1.0);
                float dphi = m_wrap(phi - phi_birth - wc * age - shear * (omega_here - wc) * age);
                float scale = rc / 10.0;
                float dx = r - rc;
                float dy = rc * dphi;
                // Conservative early rejection before the per-filament shape is drawn:
                // bounds on half-length, width, tilt, bend and width modulation.
                if (abs(dy) * bound_cos - abs(dx) * bound_sin > reach_along * scale) continue;
                if (abs(dx) * bound_cos - abs(dy) * bound_sin > reach_across * scale) continue;
                float tilt = shape.z + shape.w * (2.0 * m_rand(hg, 7u) - 1.0);
                float along = -dx * sin(tilt) + dy * cos(tilt);
                float across = dx * cos(tilt) + dy * sin(tilt);
                // Log-normal draws truncated at 2.5 sigma bound every filament's reach.
                float half_length = shape.y * scale * exp(life_p.w * clamp(m_gauss(hg, 8u), -2.5, 2.5));
                float sa = along / half_length;
                if (abs(sa) >= 1.0) continue;
                // Width and brightness vary along the filament (finite knots, not uniform strands).
                float along_phase = flow_tau * m_rand(hg, 14u);
                float width = shape.x * scale * exp(deform.w * clamp(m_gauss(hg, 9u), -2.5, 2.5))
                            * (1.0 + detail.y * sin(m_pi * 1.3 * sa + along_phase));
                across -= half_length * (deform.x * (2.0 * m_rand(hg, 10u) - 1.0) * sa * sa
                                         + deform.y * sin(m_pi * sa + flow_tau * m_rand(hg, 11u)));
                // (1 - |s|^(2n))^3: n = 1 is a spindle, larger n a ribbon of nearly constant
                // width with short tapered tips. Compact and C2 at the tips for any n >= 1.
                float taper = 1.0 - pow(abs(sa), 2.0 * detail.x);
                taper *= taper * taper;
                taper *= 1.0 + detail.z * sin(m_pi * detail.w * sa + 1.7 * along_phase);
                float envelope = sin(m_pi * a);
                envelope *= envelope;                    // fades in and out, C1 at birth and death
                float amplitude = exp(deform.z * m_gauss(hg, 12u) - 0.5 * deform.z * deform.z);
#ifdef MORPH_PREFILTER
                float prefilter_gain = width / sqrt(width * width + morph_prefilter * morph_prefilter);
                width /= prefilter_gain;
#else
                const float prefilter_gain = 1.0;
#endif
                float q = across / width;
#ifdef MORPH_GABOR
                float profile = exp(-0.5 * q * q) * cos(2.4 * q + flow_tau * m_rand(hg, 13u));
#else
                float profile = exp(-0.5 * q * q);
#endif
                total += amplitude * envelope * taper * profile * prefilter_gain;
            }
        }
    }
    return total;
}
#endif

// Weak coherent displacement: the curl of an F2-style renewed stream function, so it
// is advected and sheared like the flow but never winds up. Amplitude in r_g.
vec2 morph_displacement(vec2 p, float r) {
    if (morph_mix.w <= 0.0) return vec2(0.0);
    const float frequency = 1.6;      // stream-function cycles per r_g
    const float lifetime = 0.5;       // its lifetime, local orbital periods
    float h = 0.02;
#ifdef MORPH_DISPLACEMENT_LOOP
    // DISK-01/08: the same four evaluations in a loop with a uniform trip count (4), which
    // is not unrolled. Inlined together they raise register pressure and cost about four
    // times as much. p + (-h, 0) equals p - (h, 0) exactly, so the result is unchanged.
    float values[4];
    for (int n = 0; n < morph_loop_count; ++n) {
        vec2 offset = n == 0 ? vec2(h, 0.0) : n == 1 ? vec2(-h, 0.0) : n == 2 ? vec2(0.0, h) : vec2(0.0, -h);
        values[n] = f2_component(p + offset, r, lifetime, frequency, 11.0);
    }
    float px = values[0] - values[1];
    float py = values[2] - values[3];
#else
    float px = f2_component(p + vec2(h, 0.0), r, lifetime, frequency, 11.0)
             - f2_component(p - vec2(h, 0.0), r, lifetime, frequency, 11.0);
    float py = f2_component(p + vec2(0.0, h), r, lifetime, frequency, 11.0)
             - f2_component(p - vec2(0.0, h), r, lifetime, frequency, 11.0);
#endif
    // Normalized so a typical displacement equals morph_mix.w (value-noise sd 0.166).
    return morph_mix.w * vec2(py, -px) / (2.0 * h * flow_tau * frequency * 0.166);
}

// Level 1 concentrated inside level 0: children follow their parents' footprint.
float morph_nested(vec2 q, float level0) {
    if (morph_mix.y <= 0.0) return 0.0;
    float parent = level0 / max(morph_nest.y, 1e-6);
    return morph_layer(q, 1) * mix(1.0, parent, morph_nest.x);
}

float morph_fine(vec2 p, float r, float coarse, float envelope) {
    vec2 q = p + morph_displacement(p, r);
    float level0 = morph_layer(q, 0);
    float layer = morph_mix.x * level0 + morph_mix.y * morph_nested(q, level0);
    // M: modulate by F2's own large scales instead of an independent envelope.
    float modulation = envelope;
    if (morph_mix.z > 0.0) {
        float z = coarse / 0.2045;    // two value-noise components, sd 0.166 * sqrt(1 + 0.72^2)
        modulation = exp(morph_mix.z * z - 0.5 * morph_mix.z * morph_mix.z);
    }
    return modulation * layer;
}

float morph_raw_value(vec2 p, float r) {
    vec2 q = p + morph_displacement(p, r);
    float level0 = morph_layer(q, 0);
    return morph_raw == 2 ? level0 : morph_nested(q, level0) / max(morph_mix.y, 1e-6);
}
