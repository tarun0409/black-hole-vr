// LENS-01/02 (experimental; compiled only with LENS_FOOTPRINT or LENS_DISK): lens-aware pixel footprints.
// LENS_SENSITIVITY (set by either mode) compiles the observer footprint vectors and the sensitivity w;
// the sky part below them compiles only with LENS_FOOTPRINT.
//
// The production renderer filters the sky with the pixel's observer-frame angular size. Here the
// observer footprint (two vectors from screen derivatives of the view direction, taken in main() in
// uniform control flow) is carried through the Schwarzschild lens map.
//
// Spherical symmetry makes the observer-to-source Jacobian diagonal in the frames
// (e_alpha, n) -> (E_phi, n):  diag(dPhi/dalpha, sin Phi / sin alpha). The radial factor comes from the
// launch sensitivity w = du/dalpha, integrated beside the accepted RK4 orbit with w'' = (6u - 1) w,
// w(0) = 0, w'(0) = q / (r sin^2 alpha), and the escape-event correction dPhi/dalpha = -w / u' at u = 0.
//
// LENS_STARS     0 production stars; 1 point stars: the production star profile becomes an
//                observer-plane PSF mapped to the source (images keep their size, flux scales with
//                magnification); 2 finite stars of the production width, resolved and stretched.
// LENS_DIFFUSE   1: box integration of the band, galaxies and dust over the mapped pixel footprint.
// LENS_NONLINEAR 1: where the radial slope changes by more than 3% across the half-pixel (near the
//                critical curve) or the sample is captured but its footprint reaches the escaping side,
//                the pixel is integrated through a log-linear radial map anchored on the exact critical
//                direction: the diffuse sky along that map at points uniform in the observer measure, the
//                stars in strata. Einstein-ring caustics need no strata: only the star kernel's tangential
//                width collapses there, and lens_tangential bounds it by the factor's spread.
// The sky is evaluated once, after the orbit loop (lens_background), for escaped and captured samples
// alike: inlining the heavy branch inside the loop cost up to 15x more GPU time (LENS-01/02 section 13).

uniform vec3 lens_star_mean1;        // mean radiance of the first star layer
uniform vec3 lens_star_mean2;        // the same for the second layer, before its band factor
uniform float lens_critical_offset;  // C in Phi ~ C - ln(alpha_c - alpha) near the critical curve
vec3 lens_pixel_x = vec3(0.0);       // observer footprint of this sample (pixel step x footprint_scale)
vec3 lens_pixel_y = vec3(0.0);
#ifdef LENS_PROBE
vec4 lens_probe = vec4(0.0);         // dPhi/dalpha, linearity measure, strata used, star walk cells
#endif

#ifndef LENS_STRATA
#define LENS_STRATA 4
#endif
#ifndef LENS_DIFFUSE_STEP
#define LENS_DIFFUSE_STEP 0.003
#endif
#ifndef LENS_RADIAL_SUB
#define LENS_RADIAL_SUB 128
#endif
#ifndef LENS_PHI_STEP
#define LENS_PHI_STEP 0.003
#endif
const int lens_radial_sub = LENS_RADIAL_SUB;   // most diffuse points along one stratum's radial extent
const float lens_phi_step = LENS_PHI_STEP;     // radians of sky between them, before that cap
#ifndef LENS_LINEAR_LIMIT
#define LENS_LINEAR_LIMIT 0.03
#endif
const float lens_linear_limit = LENS_LINEAR_LIMIT;   // relative change of the radial slope across the half-pixel
const int lens_strata = LENS_STRATA;     // K: observer-plane strata per axis in the nonlinear branch
const int lens_walk = 12;                // star-walk half-cell steps each side of the sample
#ifndef LENS_DIFFUSE_MAX
#define LENS_DIFFUSE_MAX 64
#endif
const int lens_diffuse_max = LENS_DIFFUSE_MAX;   // most diffuse samples along a linear footprint
const float lens_diffuse_step = LENS_DIFFUSE_STEP;   // radians between diffuse samples along a footprint

vec2 lens_sensitivity_step(vec2 state, vec2 w, float h, bool accurate) {
    // The same stages as orbit_step, applied to the variational equation of u'' = 3u^2 - u.
    vec2 k1 = orbit_derivative(state);
    vec2 l1 = vec2(w.y, (6.0 * state.x - 1.0) * w.x);
    vec2 s2 = state + 0.5 * h * k1;
    vec2 w2 = w + 0.5 * h * l1;
    vec2 l2 = vec2(w2.y, (6.0 * s2.x - 1.0) * w2.x);
    if (!accurate) {
        return w + h * l2;
    }
    vec2 k2 = orbit_derivative(s2);
    vec2 s3 = state + 0.5 * h * k2;
    vec2 w3 = w + 0.5 * h * l2;
    vec2 l3 = vec2(w3.y, (6.0 * s3.x - 1.0) * w3.x);
    vec2 k3 = orbit_derivative(s3);
    vec2 s4 = state + h * k3;
    vec2 w4 = w + h * l3;
    vec2 l4 = vec2(w4.y, (6.0 * s4.x - 1.0) * w4.x);
    return w + (h / 6.0) * (l1 + 2.0 * l2 + 2.0 * l3 + l4);
}

#ifdef LENS_FOOTPRINT
float lens_critical_cosine(float r, bool falling) {
    float static_cosine = (3.0 - r) * sqrt((r + 6.0) / (r * r * r));
    if (!falling) {
        return static_cosine;
    }
    float k2 = 27.0 / (r * r);
    float v = sqrt(2.0 / r);
    return (static_cosine - k2 * v) / (1.0 + k2 * v * v);
}

float lens_critical_angle(float r, bool falling) {
    // atan2, not acos: on the RTX 3050 acos errs by up to 6.7e-5 rad (atan2 by 2.5e-7), which is a
    // large fraction of the critical offset for samples within a pixel of the critical curve.
    float c = lens_critical_cosine(r, falling);
    return atan(sqrt(max(1.0 - c * c, 0.0)), c);
}

float lens_erf(float x) {
    // Abramowitz and Stegun 7.1.26, |error| < 1.5e-7.
    float t = 1.0 / (1.0 + 0.3275911 * abs(x));
    float y = 1.0 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t
                     + 0.254829592) * t * exp(-x * x);
    return sign(x) * y;
}

vec3 lens_arc(vec3 start, vec3 direction, float angle) {
    // Point at angle along the great circle leaving start in the tangent direction.
    return cos(angle) * start + sin(angle) * direction;
}

float lens_band(vec3 direction) {
    vec3 band_normal = normalize(vec3(0.28, 0.92, 0.18));
    float latitude = abs(dot(direction, band_normal));
    return exp(-latitude * latitude * 42.0);
}

vec3 lens_diffuse(vec3 origin, vec3 direction) {
#ifdef RING_VIEW
    if (ring_sky_part == 1) {
        return vec3(0.0);
    }
#endif
#ifdef SKY_CATALOGUE
    return sky_diffuse_at(direction);
#else
    // sample_universe without its two star layers (same terms in the same order).
    float band = lens_band(direction);
    float mottling = noise(direction * 12.0) * noise(direction * 36.0);
    vec3 light = vec3(0.00025, 0.00035, 0.00065);
    light += vec3(0.012, 0.010, 0.014) * band * mottling;
    light += galaxy(direction, normalize(vec3(-0.24, 0.15, -1.0)), 0.022, 0.53, vec3(0.83, 0.77, 1.0));
    light += galaxy(direction, normalize(vec3(0.47, -0.21, -1.0)), 0.012, 0.33, vec3(1.0, 0.72, 0.51));
    light += galaxy(direction, normalize(vec3(0.5, 0.35, 1.0)), 0.018, 0.65, vec3(0.64, 0.80, 1.0));
    light += dust_cloud(origin, direction, vec3(7.0, -3.0, -15.0), 6.0, vec3(0.012, 0.008, 0.006));
    light += dust_cloud(origin, direction, vec3(-9.0, -4.0, -25.0), 11.0, vec3(0.007, 0.008, 0.015));
    light += dust_cloud(origin, direction, vec3(-6.0, 2.0, 14.0), 6.0, vec3(0.011, 0.006, 0.008));
    return light;
#endif
}

vec3 lens_cell_star(ivec3 cell, uint seed, vec3 point, vec3 axis_e, vec3 axis_n, vec2 stretch, float pixel_cells) {
    // One cell's star seen through a kernel diagonal in (E, n). Without lensing (stretch 1) this is
    // the production star: filter width max(width, 0.62 pixel), energy (width / filter)^2, and the
    // cell-support taper, here applied to the star's offset along the line of sight only (which stars
    // are visible), not across the sky, where the kernel and the walk below take over.
    uint id = cell_id(cell, seed);
    vec3 jitter = (vec3(random(id), random(id + 1u), random(id + 2u)) - 0.5) * 0.30;
    vec3 offset = point - (vec3(cell) + 0.5 + jitter);
    vec2 t = vec2(dot(offset, axis_e), dot(offset, axis_n));
    float support = 1.0 - smoothstep(0.20, 0.34, abs(dot(offset, point)) / length(point));
    float brightness = pow(random(id + 3u), 6.0);
    float width = mix(0.018, 0.065, brightness);
#if LENS_STARS == 2
    vec2 sigma2 = vec2(width * width) + 0.3844 * pixel_cells * pixel_cells * stretch * stretch;
#else
    float filter_width = max(width, pixel_cells * 0.62);
    vec2 sigma2 = filter_width * filter_width * stretch * stretch;
#endif
    float energy = width * width / sqrt(sigma2.x * sigma2.y);
    float core = exp(-0.5 * (t.x * t.x / sigma2.x + t.y * t.y / sigma2.y));
    float temperature = random(id + 4u);
    vec3 color = mix(vec3(1.0, 0.67, 0.43), vec3(0.57, 0.75, 1.0), temperature);
    color = mix(color, vec3(1.0, 0.95, 0.89), 0.45);
    return color * core * support * energy * mix(0.035, 1.7, brightness);
}

vec3 lens_star_layer(vec3 source, vec3 axis_e, vec3 axis_n, vec2 stretch, float pixel, float scale, uint seed,
                     vec3 mean) {
    // Sum the stars of the cells along the kernel's major axis. Where the kernel outgrows the walk,
    // blend to the layer's mean radiance (the converged value of a footprint covering many stars);
    // the part of the kernel beyond the walk is also replaced by the mean, so the sum is unbiased.
    float pixel_cells = pixel * scale;
#if LENS_STARS == 2
    vec2 sigma = sqrt(vec2(0.065 * 0.065) + 0.3844 * pixel_cells * pixel_cells * stretch * stretch);
#else
    vec2 sigma = max(0.065, 0.62 * pixel_cells) * stretch;
#endif
    bool radial = sigma.x >= sigma.y;
    float major = max(sigma.x, sigma.y);
    vec3 axis = radial ? axis_e : axis_n;
    float reach = 3.0 * major;
    float limit = 0.5 * float(lens_walk);
    float walk_weight = 1.0 - smoothstep(0.5 * limit, limit, reach);
    vec3 total = vec3(0.0);
    if (walk_weight > 0.0) {
        int steps = int(ceil(min(reach, limit) / 0.5));
        vec3 point = source * scale;
        ivec3 previous = ivec3(2147483647);
        for (int j = -lens_walk; j <= lens_walk; ++j) {
            if (abs(j) > steps) {
                continue;
            }
            ivec3 cell = ivec3(floor(scale * lens_arc(source, axis, 0.5 * float(j) / scale)));
            if (cell == previous) {
                continue;
            }
            previous = cell;
            total += lens_cell_star(cell, seed, point, axis_e, axis_n, stretch, pixel_cells);
#ifdef LENS_PROBE
            lens_probe.w += 1.0;
#endif
        }
        float seen = lens_erf((0.5 * float(steps) + 0.5) / (1.41421356 * major));
#ifdef LENS_STAR_STRIP
        // LENS-01/03: the walk visits the cells along the major axis, a strip about one cell wide. A
        // kernel wider than that across the axis also reaches stars beside the strip, which the walk
        // misses (10% of the mean at 0.5 cells, 40% at 1 cell); count them in the remainder too. The
        // kernels' width across the strip is taken at the flux-weighted mean star width, 0.050 cells
        // (widths 0.018-0.065 with brightness; the brighter, wider stars carry most of the flux).
        vec2 across = max(0.050, 0.62 * pixel_cells) * stretch;
        seen *= lens_erf(0.5 / (1.41421356 * min(across.x, across.y)));
#endif
        total += mean * (1.0 - seen);
    }
    return walk_weight * total + (1.0 - walk_weight) * mean;
}

vec3 lens_stars(vec3 origin, vec3 source, vec3 axis_e, vec3 axis_n, vec2 stretch, float pixel) {
#ifdef RING_VIEW
    if (ring_sky_part == 2) {
        return vec3(0.0);
    }
#endif
#ifdef SKY_CATALOGUE
    // SKY-01: catalogue stars; the observer-plane kernel (presentation PSF or pixel integration) mapped by the
    // lens stretch, as the accepted point-star treatment.
    return SKY_G(sky_stars(source, axis_e, axis_n, max(sky_psf, 0.62 * max(pixel, sky_parent_footprint)) * stretch));
#elif LENS_STARS == 0
    return stars(source, pixel, 74.0, star_seed)
        + stars(source, pixel, 145.0, star_seed ^ 0x51ed270bu) * (0.16 + 0.24 * lens_band(source));
#else
    return lens_star_layer(source, axis_e, axis_n, stretch, pixel, 74.0, star_seed, lens_star_mean1)
        + lens_star_layer(source, axis_e, axis_n, stretch, pixel, 145.0, star_seed ^ 0x51ed270bu, lens_star_mean2)
          * (0.16 + 0.24 * lens_band(source));
#endif
}

vec3 lens_diffuse_box(vec3 origin, vec3 source, vec3 axis_e, vec3 axis_n, vec2 edge_x, vec2 edge_y) {
    // Average over the mapped (sub)pixel: stratified along the longer mapped edge, exact on the sphere.
#if LENS_DIFFUSE
    vec2 major = dot(edge_x, edge_x) >= dot(edge_y, edge_y) ? edge_x : edge_y;
    float extent = length(major);
    int count = int(clamp(ceil(extent / lens_diffuse_step), 1.0, float(lens_diffuse_max)));
    if (count == 1) {
        return lens_diffuse(origin, source);
    }
    vec3 along = (major.x * axis_e + major.y * axis_n) / extent;
    vec3 sum = vec3(0.0);
    for (int j = 0; j < lens_diffuse_max; ++j) {
        if (j >= count) {
            break;
        }
        float u = (float(j) + 0.5) / float(count) - 0.5;
        sum += lens_diffuse(origin, lens_arc(source, along, u * extent));
    }
    return sum / float(count);
#else
    return lens_diffuse(origin, source);
#endif
}

float lens_tangential(float phi, float dphi, float reach, float sine) {
    // The tangential factor sin(Phi) / sin(alpha), kept from collapsing where sin(Phi) changes sign within
    // the footprint (an Einstein-ring caustic): the factor's RMS spread over a radial reach of +-reach,
    // |cos Phi dPhi/dalpha| reach / (sqrt(3) sin alpha), is its smallest meaningful value. Its only use is
    // the tangential width of star kernels; without it a star on a caustic gets an unbounded peak.
    float tf = sin(phi) / sine;
    float spread = abs(cos(phi) * dphi) * reach * 0.57735 / sine;
    return (tf < 0.0 ? -1.0 : 1.0) * max(abs(tf), spread);
}

vec3 lens_source(vec3 origin, vec3 radial, vec3 tangent, vec3 normal, float phi, float dphi, float tf,
                 vec2 a, vec2 b, float pixel) {
    // Filtered sky radiance for a sample whose source direction is cos(phi) r + sin(phi) t; a and b
    // are the radial and azimuthal (angle) components of its two observer footprint edges.
    vec3 source = orbit_direction(radial, tangent, phi);
    vec3 axis_e = orbit_direction(tangent, -radial, phi);
    vec2 edge_x = vec2(dphi * a.x, tf * b.x);
    vec2 edge_y = vec2(dphi * a.y, tf * b.y);
    vec2 stretch = vec2(abs(dphi), abs(tf));
    return lens_diffuse_box(origin, source, axis_e, normal, edge_x, edge_y)
         + lens_stars(origin, source, axis_e, normal, stretch, pixel);
}

vec3 lens_strata_sky(vec3 origin, vec3 radial, vec3 tangent, vec3 normal, float alpha, float delta,
                     float phi, float amplitude, vec2 a, vec2 b, float pixel) {
    // Observer-plane strata through the log-linear radial map
    //   Phi(alpha + d) = phi - amplitude * ln((delta - d) / |delta|),  delta = alpha_c - alpha,
    // which keeps the sample's exact slope (amplitude = dPhi/dalpha * delta) and the exact critical
    // direction. Near the critical direction the map is self-similar: a stratum next to it spans about
    // two radians of sky whatever its width. Each stratum's diffuse sky is therefore integrated along
    // the map itself, at points uniform in d (the observer measure), not along its tangent. Points
    // beyond the critical direction are captured and add nothing. For a captured sample (delta < 0),
    // lens_background passes the asymptote: amplitude 1 and phi = C - ln(-delta).
    // Strata: lens_strata along the pixel axis with the larger radial change; along the other axis only
    // as many as its share of the radial change needs (1 for a pixel aligned with the radial direction).
    vec3 sum = vec3(0.0);
    bool along_x = abs(a.x) >= abs(a.y);
    float major_change = abs(along_x ? a.x : a.y);
    float minor_change = abs(along_x ? a.y : a.x);
    int minor_strata = int(clamp(ceil(float(lens_strata) * minor_change / max(major_change, 1e-30)), 1.0,
                                 float(lens_strata)));
    float inverse = 1.0 / float(lens_strata);
    float minor_inverse = 1.0 / float(minor_strata);
    float stratum_reach = 0.5 * inverse * major_change + 0.5 * minor_inverse * minor_change;
    float scale = max(abs(delta), 1e-7);   // the same floor as lens_background's anchor (see there)
#if LENS_DIFFUSE
    // Diffuse sky: one line along the major axis through each minor stratum, at points uniform in d
    // (the observer measure) mapped through the log-linear map: their density along the sky falls as the
    // weight of the far windings does. As many points as the line's sky arc needs at lens_phi_step, at most
    // lens_radial_sub (all of them when the line reaches the critical direction).
    for (int j = 0; j < lens_strata; ++j) {
        if (j >= minor_strata) {
            break;
        }
        float m = (float(j) + 0.5) * minor_inverse - 0.5;
        vec2 base = along_x ? vec2(0.0, m) : vec2(m, 0.0);
        float d0 = dot(base, a);
        float near = delta - (d0 + 0.5 * major_change);
        float arc = near > 0.0 ? abs(amplitude) * log((delta - d0 + 0.5 * major_change) / near) : 1e9;
        int count = int(clamp(ceil(arc / lens_phi_step), 1.0, float(lens_radial_sub)));
        float sub = 1.0 / float(count);
        vec3 diffuse = vec3(0.0);
        for (int k = 0; k < lens_radial_sub; ++k) {
            if (k >= count) {
                break;
            }
            float o = (float(k) + 0.5) * sub - 0.5;
            vec2 point = base + (along_x ? vec2(o, 0.0) : vec2(0.0, o));
            float dk = dot(point, a);
            if (dk >= delta) {
                continue;
            }
            float az = dot(point, b) / sin(alpha);
            vec3 tk = cos(az) * tangent + sin(az) * normal;
            diffuse += lens_diffuse(origin, orbit_direction(radial, tk, phi - amplitude * log((delta - dk) / scale)));
        }
        sum += diffuse * sub * minor_inverse;
    }
#endif
    // Stars (and, without LENS_DIFFUSE, the diffuse sky at stratum centres): lens_strata x minor strata,
    // each with its own local slope.
    vec3 strata = vec3(0.0);
    for (int i = 0; i < lens_strata; ++i) {
        for (int j = 0; j < lens_strata; ++j) {
            if (j >= minor_strata) {
                break;
            }
            vec2 cell = vec2((float(i) + 0.5) * inverse - 0.5, (float(j) + 0.5) * minor_inverse - 0.5);
            vec2 uv = along_x ? cell : cell.yx;
            float d = dot(uv, a);
            float azimuth = dot(uv, b) / sin(alpha);
            vec3 t2 = cos(azimuth) * tangent + sin(azimuth) * normal;
            vec3 n2 = cross(radial, t2);
            if (d >= delta) {
                continue;
            }
            float phi2 = phi - amplitude * log((delta - d) / scale);
            float slope = amplitude / (delta - d);
            float tf = lens_tangential(phi2, slope, stratum_reach, sin(alpha + d));
            vec3 source = orbit_direction(radial, t2, phi2);
            vec3 axis_e = orbit_direction(t2, -radial, phi2);
#if !LENS_DIFFUSE
            strata += lens_diffuse(origin, source);
#endif
            strata += lens_stars(origin, source, axis_e, n2, vec2(abs(slope), abs(tf)), pixel);
        }
    }
#ifdef LENS_PROBE
    lens_probe.z = float(lens_strata * minor_strata);
#endif
    return sum + strata * inverse * minor_inverse;
}

vec3 lens_background(vec3 origin, vec3 radial, vec3 tangent, float cosine, float sine, float radius, bool falling,
                     vec3 exit, float pixel) {
    // The sky seen by one sample: exit = (escaped, escape angle Phi, dPhi/dalpha) from the integration.
    // Escaped samples whose footprint is locally linear use the mapped footprint directly. Escaped
    // samples within the nonlinear zone, and captured samples whose footprint reaches the escaping side,
    // are integrated in strata on the log-linear map. One call site keeps the strata code inlined once.
    vec3 normal = cross(radial, tangent);
    vec3 e_alpha = cosine * tangent - sine * radial;
    vec2 a = vec2(dot(lens_pixel_x, e_alpha), dot(lens_pixel_y, e_alpha));
    vec2 b = vec2(dot(lens_pixel_x, normal), dot(lens_pixel_y, normal));
    float alpha = atan(sine, cosine);
    float reach = 0.5 * (abs(a.x) + abs(a.y));
    bool escaped = exit.x > 0.5;
    float phi = exit.y;
    float dphi = exit.z;
#if LENS_NONLINEAR
    float delta = lens_critical_angle(radius, falling) - alpha;
    // The map's scale |delta| is floored at 1e-7 rad, float32's resolution of alpha near the critical
    // angle: closer samples cannot be told from one on the curve. Below it (delta can be exactly 0) the
    // ratio (delta - d) / scale overflowed on the GPU and produced non-finite sky values (1 sample in ~5e6).
    float scale = max(abs(delta), 1e-7);
    // Relative change of the radial slope across the half-pixel: dPhi/dalpha(d) / dPhi/dalpha(0) =
    // 1 / (1 - d / delta) on the log-linear map. Above lens_linear_limit the pixel is integrated in strata.
    float radial_change = reach / max(delta, 1e-12);
#ifdef LENS_PROBE
    lens_probe.xy = vec2(dphi, radial_change);
#endif
    if (escaped && radial_change <= lens_linear_limit) {
        return lens_source(origin, radial, tangent, normal, phi, dphi, lens_tangential(phi, dphi, reach, sine),
                           a, b, pixel);
    }
    if (!escaped && reach <= -delta) {
        return vec3(0.0);   // captured, and the whole footprint lies beyond the critical direction
    }
    // Within 1e-4 rad of the critical direction the strong-deflection asymptote Phi = C - ln(delta)
    // (slope 1 / delta) is more accurate than the float32 ray, whose escape angle and integrated slope
    // lose precision there (LENS-01/01; LENS-01/02 section 5): blend to it. Captured samples, and escaped
    // ones that the exact critical angle puts at or beyond the curve, use the asymptote alone.
    float ray_weight = (escaped && delta > 0.0) ? smoothstep(-11.5129, -8.1117, log(scale)) : 0.0;  // ln 1e-5..3e-4
    float anchor = mix(lens_critical_offset - log(scale), phi, ray_weight);
    float amplitude = mix(1.0, dphi * delta, ray_weight);
    return lens_strata_sky(origin, radial, tangent, normal, alpha, delta, anchor, amplitude, a, b, pixel);
#else
#ifdef LENS_PROBE
    lens_probe.x = dphi;
#endif
    if (!escaped) {
        return vec3(0.0);
    }
    return lens_source(origin, radial, tangent, normal, phi, dphi, lens_tangential(phi, dphi, reach, sine), a, b, pixel);
#endif
}
#endif  // LENS_FOOTPRINT
