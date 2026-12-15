// LENS-01/03 (experimental; compiled only with LENS_DISK): the pixel footprint on the thin disk.
//
// Production sizes the disk's texture level and edge ramps with a flat-space estimate,
// pixel angle x observer distance / max(0.22, |plane|). That is close for direct images but far too
// small wherever lensing stretches the beam: by a median 42x for second-order images at 14 r_g and
// 20x for direct images at the horizon (LENS-01/02, section 15). Here the footprint is mapped exactly
// (to first order) through the Schwarzschild symmetry, as LENS-01/02 did for the sky.
//
// A ray's orbital plane contains the outward radial r and the launch tangent t(psi), where psi rotates
// the plane about r. Along the orbit the position is e(phi, psi) / u(phi; alpha) with
// e = cos(phi) r + sin(phi) t(psi). The k-th disk crossing sits at the orbit angle phi_k where
// N . e(phi_k, psi) = 0 (N the disk normal): it depends on psi only, never on alpha. So, with
// w = du/dalpha (the LENS-01/02 sensitivity) and u' = du/dphi at the crossing,
//     dP/dalpha   = -(w / u^2) e(phi_k)
//     dP/dpsi     = sin(phi_k) n / u                          the plane rotates (n = r x t)
//                 + (e_phi / u - (u' / u^2) e) dphi_k/dpsi      the crossing moves along the orbit
//     dphi_k/dpsi = -sin(phi_k) (N . n) / (N . e_phi)           |N . e_phi| = |plane|: grazing when small
// and an observer footprint vector p maps through dalpha = p . e_alpha, dpsi = (p . n) / sin(alpha).
// Both columns lie in the disk plane (N . dP = 0 identically). They give the footprint parallelogram
// P + s V_x + t V_y, |s|, |t| <= 1/2, in disk coordinates (r_g), and so the texture derivatives.
//
// Linearity. The second variation v = d2u/dalpha2 is integrated beside w (v'' = (6u - 1) v + 6 w^2,
// v(0) = 0, v'(0) = d2/dalpha2 of the launch slope), so the relative change of dP/dalpha across the
// footprint's radial half-extent R_alpha is known: kappa_alpha = R_alpha |v / w - 2 w / u|. Across psi,
// kappa_psi = R_psi |dphi_k/dpsi| is the change of the crossing angle. Both are kept in
// lens_disk_linearity (the largest over the crossings that contribute).
//
// LENS_DISK 1  corrected footprint, hardware trilinear (textureGrad, the texture's anisotropy as set)
//           2  corrected footprint, LENS_DISK_TAPS samples along the major axis (each textureGrad over
//              its share of the parallelogram): extended anisotropic integration, raw channels averaged
//           3  as 2, but the emission (mapping, palette, radial flux) is evaluated per sample and averaged
// LENS_DISK_EDGE 1  the edges averaged over the footprint's radial extent E: the sharp inner edge (a
//                   linear ramp of width E) and the source's 1.8 r_g outer ramp, 1 - smoothstep(outer - 1.8,
//                   outer, r), through its antiderivative (exact for a uniform radial spread of width E)
//                0  ablation: production's ramp form, smoothstep(inner -+ E) and the outer ramp widened by
//                   +-E, which changes the ramp's slope everywhere once E is comparable to 1.8 r_g

#ifndef LENS_DISK_TAPS
#define LENS_DISK_TAPS 8
#endif
#ifndef LENS_DISK_EDGE
#define LENS_DISK_EDGE 0
#endif
// LENS_DISK_EXCEPTIONAL  two-pass integration (black_hole.frag main): samples with a contributing
//                        crossing whose kappa exceeds lens_disk_limit, or whose footprint straddles
//                        the sharp inner edge (more than lens_disk_edge_limit on each side), are
//                        re-rendered as LENS_DISK_SUBDIVISION^2 sub-samples in a second pass.
#ifndef LENS_DISK_SUBDIVISION
#define LENS_DISK_SUBDIVISION 4
#endif
#ifndef LENS_DISK_LIMIT
#define LENS_DISK_LIMIT 0.03
#endif
const float lens_disk_limit = LENS_DISK_LIMIT;
#ifndef LENS_DISK_EDGE_LIMIT
#define LENS_DISK_EDGE_LIMIT 0.02
#endif
const float lens_disk_edge_limit = LENS_DISK_EDGE_LIMIT;
#ifndef LENS_DISK_WIDTH_MAX
#define LENS_DISK_WIDTH_MAX 8.0
#endif
const int lens_disk_taps = LENS_DISK_TAPS;   // most samples along the major axis (modes 2 and 3)
const float lens_disk_anisotropy = 16.0;     // the hardware's ratio, assumed per sample

vec2 lens_disk_x = vec2(0.0);       // footprint of the current crossing in disk coordinates (r_g),
vec2 lens_disk_y = vec2(0.0);       // per screen axis (lens_pixel_x, lens_pixel_y)
vec2 lens_disk_kappa = vec2(0.0);       // (kappa_alpha, kappa_psi) of the current crossing
float lens_disk_ea = 0.0;               // radial extents of the two footprint vectors (RING-01/01 exact edge)
float lens_disk_eb = 0.0;
vec4 lens_disk_partials = vec4(0.0);    // its dP/dalpha and dP/dpsi in disk coordinates (r_g per radian)
vec2 lens_disk_linearity = vec2(0.0);   // max of lens_disk_kappa over the crossings that contribute
float lens_disk_edge = 0.0;             // max over them of min(f, 1 - f), f the inner-edge covered fraction
#ifdef LENS_DISK_PROBE
vec4 lens_disk_probe = vec4(0.0);   // first contributing crossing: dP/dalpha, dP/dpsi
vec4 lens_disk_probe2 = vec4(0.0);  // its kappa_alpha, kappa_psi, crossing order, radius
#endif

float lens_disk_launch_curvature(float radius, float cosine, float sine, bool falling) {
    // v'(0) = d2/dalpha2 of the launch slope u'(0): -(cos + sqrt(2/r)) / (r sin) when falling,
    // -cos sqrt(1 - 2/r) / (r sin) static (schwarzschild.glsl).
    float s3 = sine * sine * sine;
    if (falling) {
        float v = sqrt(2.0 / radius);
        return -(v * sine * sine + 2.0 * cosine * (1.0 + v * cosine)) / (radius * s3);
    }
    return -2.0 * cosine * sqrt(1.0 - 2.0 / radius) / (radius * s3);
}

vec2 lens_disk_curvature_step(vec2 state, vec2 w, vec2 v, float h, bool accurate) {
    // The RK4 stages of orbit_step and lens_sensitivity_step, applied to v'' = (6u - 1) v + 6 w^2.
    vec2 k1 = orbit_derivative(state);
    vec2 l1 = vec2(w.y, (6.0 * state.x - 1.0) * w.x);
    vec2 m1 = vec2(v.y, (6.0 * state.x - 1.0) * v.x + 6.0 * w.x * w.x);
    vec2 s2 = state + 0.5 * h * k1;
    vec2 w2 = w + 0.5 * h * l1;
    vec2 v2 = v + 0.5 * h * m1;
    vec2 m2 = vec2(v2.y, (6.0 * s2.x - 1.0) * v2.x + 6.0 * w2.x * w2.x);
    if (!accurate) {
        return v + h * m2;
    }
    vec2 l2 = vec2(w2.y, (6.0 * s2.x - 1.0) * w2.x);
    vec2 k2 = orbit_derivative(s2);
    vec2 s3 = state + 0.5 * h * k2;
    vec2 w3 = w + 0.5 * h * l2;
    vec2 v3 = v + 0.5 * h * m2;
    vec2 m3 = vec2(v3.y, (6.0 * s3.x - 1.0) * v3.x + 6.0 * w3.x * w3.x);
    vec2 l3 = vec2(w3.y, (6.0 * s3.x - 1.0) * w3.x);
    vec2 k3 = orbit_derivative(s3);
    vec2 s4 = state + h * k3;
    vec2 w4 = w + h * l3;
    vec2 v4 = v + h * m3;
    vec2 m4 = vec2(v4.y, (6.0 * s4.x - 1.0) * v4.x + 6.0 * w4.x * w4.x);
    return v + (h / 6.0) * (m1 + 2.0 * m2 + 2.0 * m3 + m4);
}

float lens_hermite(vec2 start, vec2 end, float h, float t) {
    // The cubic Hermite interpolant of orbit_inverse_radius (accurate mode), for any (value, slope) pair.
    float t2 = t * t;
    float t3 = t2 * t;
    return (2.0 * t3 - 3.0 * t2 + 1.0) * start.x + (t3 - 2.0 * t2 + t) * h * start.y
         + (-2.0 * t3 + 3.0 * t2) * end.x + (t3 - t2) * h * end.y;
}

float lens_hermite_slope(vec2 start, vec2 end, float h, float t) {
    // Its derivative with respect to the orbit angle.
    float t2 = t * t;
    return (6.0 * t2 - 6.0 * t) * (start.x - end.x) / h
         + (3.0 * t2 - 4.0 * t + 1.0) * start.y + (3.0 * t2 - 2.0 * t) * end.y;
}

float lens_disk_footprint(vec3 disk_axis, vec3 radial, vec3 tangent, float cosine, float sine, float crossing,
                          vec2 state, vec2 next, vec2 w0, vec2 w1, vec2 v0, vec2 v1, float h, float fraction,
                          float u, vec3 disk_x, vec3 disk_y) {
    // Sets lens_disk_x / lens_disk_y for this crossing (Hermite-interpolated like its radius) and returns
    // the radial extent E of the footprint parallelogram (r_g): the width of the inner and outer edge ramps.
    float slope = lens_hermite_slope(state, next, h, fraction);
    float w = lens_hermite(w0, w1, h, fraction);
    float v = lens_hermite(v0, v1, h, fraction);
    vec3 n = cross(radial, tangent);
    vec3 e = orbit_direction(radial, tangent, crossing);
    vec3 e_phi = orbit_direction(tangent, -radial, crossing);
    float rho = 1.0 / u;
    float s = sin(crossing);
    float across = dot(disk_axis, e_phi);
    across = abs(across) > 1e-6 ? across : (across < 0.0 ? -1e-6 : 1e-6);
    float dphi_dpsi = -s * dot(disk_axis, n) / across;
    vec3 d_alpha = -(w * rho * rho) * e;
    vec3 d_psi = (rho * s) * n + (rho * e_phi - (slope * rho * rho) * e) * dphi_dpsi;
    vec3 e_alpha = cosine * tangent - sine * radial;
    vec2 da = vec2(dot(lens_pixel_x, e_alpha), dot(lens_pixel_y, e_alpha));
    vec2 dpsi = vec2(dot(lens_pixel_x, n), dot(lens_pixel_y, n)) / sine;
    vec3 vx = d_alpha * da.x + d_psi * dpsi.x;
    vec3 vy = d_alpha * da.y + d_psi * dpsi.y;
    lens_disk_x = vec2(dot(vx, disk_x), dot(vx, disk_y));
    lens_disk_y = vec2(dot(vy, disk_x), dot(vy, disk_y));
    // Linearity across the footprint's half-extents in alpha and psi.
    float kappa_alpha = 0.5 * (abs(da.x) + abs(da.y)) * abs(v / (abs(w) > 1e-20 ? w : 1e-20) - 2.0 * w * rho);
    float kappa_psi = 0.5 * (abs(dpsi.x) + abs(dpsi.y)) * abs(dphi_dpsi);
    lens_disk_kappa = vec2(kappa_alpha, kappa_psi);
    lens_disk_partials = vec4(dot(d_alpha, disk_x), dot(d_alpha, disk_y), dot(d_psi, disk_x), dot(d_psi, disk_y));
    lens_disk_ea = abs(dot(vx, e));
    lens_disk_eb = abs(dot(vy, e));
    return lens_disk_ea + lens_disk_eb;
}

void lens_disk_accept(float crossing, float radius, float extent, float inner_edge) {
    // The current crossing contributes (non-zero coverage). A footprint straddling the sharp inner
    // edge is recorded too: there the sky behind is composited with the centre ray's transmission,
    // so the second pass also takes such samples (per-sub-sample compositing).
    lens_disk_linearity = max(lens_disk_linearity, lens_disk_kappa);
    float inner = clamp((radius - inner_edge) / extent + 0.5, 0.0, 1.0);
    lens_disk_edge = max(lens_disk_edge, min(inner, 1.0 - inner));
#ifdef LENS_DISK_PROBE
    if (lens_disk_probe2.w == 0.0) {
        lens_disk_probe = lens_disk_partials;
        lens_disk_probe2 = vec4(lens_disk_kappa, floor(crossing / 3.14159265) + 1.0, radius);
    }
#endif
}

vec4 lens_disk_fetch(sampler2D field, vec2 uv, vec2 dx, vec2 dy) {
    // The disk texture over the footprint parallelogram uv + s dx + t dy, |s|, |t| <= 1/2 (texture units).
#if LENS_DISK == 2
    // Extended anisotropic integration: split the parallelogram along its longer side into n parts whose
    // ratio the hardware can filter (lens_disk_anisotropy), and average them.
    bool x_major = dot(dx, dx) >= dot(dy, dy);
    vec2 major = x_major ? dx : dy;
    vec2 minor = x_major ? dy : dx;
    float span = length(major);
    float breadth = abs(major.x * minor.y - major.y * minor.x) / max(span, 1e-20);
    int n = int(clamp(ceil(span / (lens_disk_anisotropy * max(breadth, 1e-20))), 1.0, float(lens_disk_taps)));
    vec4 sum = vec4(0.0);
    for (int i = 0; i < n; ++i) {
        vec2 at = uv + ((float(i) + 0.5) / float(n) - 0.5) * major;
        sum += textureGrad(field, at, major / float(n), minor);
    }
    return sum / float(n);
#else
    return textureGrad(field, uv, dx, dy);
#endif
}

int lens_disk_split(out vec2 step_rg) {
    // Mode 3: the number of parts along the longer footprint vector and the step between their centres.
    bool x_major = dot(lens_disk_x, lens_disk_x) >= dot(lens_disk_y, lens_disk_y);
    vec2 major = x_major ? lens_disk_x : lens_disk_y;
    vec2 minor = x_major ? lens_disk_y : lens_disk_x;
    float span = length(major);
    float breadth = abs(major.x * minor.y - major.y * minor.x) / max(span, 1e-20);
    int n = int(clamp(ceil(span / (lens_disk_anisotropy * max(breadth, 1e-20))), 1.0, float(lens_disk_taps)));
    step_rg = major / float(n);
    if (x_major) {
        lens_disk_x = step_rg;
    } else {
        lens_disk_y = step_rg;
    }
    return n;
}

float lens_disk_trapezoid_cdf(float x, float a, float b) {
    // RING-01/01, LENS_DISK_EDGE 2: P(s a + t b <= x) for s, t uniform on [-1/2, 1/2] (a trapezoid density).
    float hi = max(a, b);
    float lo = min(a, b);
    if (lo < 1e-6 * hi) {
        return clamp(x / max(hi, 1e-20) + 0.5, 0.0, 1.0);
    }
    float h1 = 0.5 * (hi - lo);
    float h2 = 0.5 * (hi + lo);
    if (x <= -h2) return 0.0;
    if (x >= h2) return 1.0;
    if (x < -h1) return (x + h2) * (x + h2) / (2.0 * hi * lo);
    if (x > h1) return 1.0 - (h2 - x) * (h2 - x) / (2.0 * hi * lo);
    return lo / (2.0 * hi) + (x + h1) / hi;
}

float lens_disk_ramp_integral(float x) {
    // Antiderivative of smoothstep(0, 1, x), continued as 0 below 0 and with slope 1 above 1.
    float c = clamp(x, 0.0, 1.0);
    return c * c * c - 0.5 * c * c * c * c + max(x - 1.0, 0.0);
}

#ifndef DISK_OUTER_RAMP
#define DISK_OUTER_RAMP 1.8     // JOURNEY-01/01: the extended disk may set its own outer ramp
#endif
float lens_disk_coverage(float radius, float inner, float outer, float extent) {
    // LENS_DISK_EDGE 1: the annulus coverage averaged over radius +- E/2. LENS_DISK_EDGE 2 (RING-01/01):
    // the sharp inner edge covered exactly for a straight edge across the linear footprint (a trapezoid).
#if LENS_DISK_EDGE == 2
    float inner_part = lens_disk_trapezoid_cdf(radius - inner, lens_disk_ea, lens_disk_eb);
#else
    float inner_part = clamp((radius - inner) / extent + 0.5, 0.0, 1.0);
#endif
    float x = (radius - (outer - DISK_OUTER_RAMP)) / DISK_OUTER_RAMP;
    float h = 0.5 * extent / DISK_OUTER_RAMP;
#ifdef DISK_EDGE_EXACT
    // CINEMA-01/01 (opt-in): beyond the ramp the coverage is exactly zero. The quotient below is 1 there only up to
    // rounding, which leaves a faint trace of the disk outside its edge.
    if (x - h >= 1.0) {
        return 0.0;
    }
#endif
    float ramp = (lens_disk_ramp_integral(x + h) - lens_disk_ramp_integral(x - h)) / (2.0 * h);
    return inner_part * (1.0 - ramp);
}

#ifdef LENS_DISK_GRADED
// RING-01/02 (experimental, LENS_DISK_GRADED): samples whose footprint lies within lens_graded_margin footprints
// of the critical curve are flagged 2 in the first pass and integrated in the second by graded sub-sampling: the
// footprint s in [-1/2, 1/2]^2 (directions d + s.x X + s.y Y) is cut into LENS_DISK_GRADED_U strips across the
// launch angle's gradient u = s . uh, their edges spaced geometrically in distance from the critical point u_c
// (the strong-deflection coordinate, in which every crossing radius is smooth), and each strip's chord sampled
// at LENS_DISK_GRADED_V points. Strip weights are exact: u's density over the square is the trapezoid of
// lens_disk_trapezoid_cdf. Every sub-sample keeps a lens-aware footprint (its strip's width by the chord's
// share), so line-emission filtering continues inside each strip.
uniform float lens_alpha_c;                 // the observer's critical angle (cosmic_engine/lens.py)
uniform float lens_graded_reach;            // how far third-order images reach from the curve (rad, falling observer)
const float lens_graded_margin = 0.5;       // footprints of margin around that band
const float lens_graded_dmin = 2e-3;        // innermost strip distance from u_c (footprint units, 1e-3 px at S1)

float lens_graded_e = 0.0;   // signed distance of the last graded strip's centre from u_c (< 0: escaping side)

struct LensGraded {
    vec2 uh;        // unit gradient of alpha in footprint coordinates
    vec2 vh;
    float a;        // |uh.x|, |uh.y|: the trapezoid widths of u's density
    float b;
    float half_u;   // u in [-half_u, half_u]
    float uc;       // the critical point along u
    float scale;    // d alpha per unit u
};

LensGraded lens_graded_frame(vec3 direction, vec3 base_x, vec3 base_y) {
    LensGraded f;
    vec3 d = normalize(direction);
    float rho = length(d.xy);
    vec3 e_alpha = vec3(d.z * d.xy / max(rho, 1e-12), -rho);     // unit vector of increasing alpha
    vec2 g = vec2(dot(e_alpha, base_x), dot(e_alpha, base_y));     // d alpha / d s
    float gl = max(length(g), 1e-20);
    f.uh = g / gl;
    f.vh = vec2(-f.uh.y, f.uh.x);
    f.a = abs(f.uh.x);
    f.b = abs(f.uh.y);
    f.half_u = 0.5 * (f.a + f.b);
    f.uc = (lens_alpha_c - atan(rho, d.z)) / gl;
    f.scale = gl;
    return f;
}

// Graded when the footprint overlaps the band from the critical point to lens_graded_reach beyond it on the
// escaping side (alpha < alpha_c, i.e. u < uc), with a margin: the third-order images all lie in that band.
bool lens_graded_near(LensGraded f) {
    float margin = lens_graded_margin * 2.0 * f.half_u;
    return f.uc > -f.half_u - margin && f.uc - lens_graded_reach / f.scale < f.half_u + margin;
}

// Strip [lo', hi'] of graded strip i of n over u in [lo, hi] with critical point uc (as tools/lens03_disk.py's
// patch_graded_cell over a pixel): edges at distances growing geometrically from dmin, the innermost strip
// reaching the critical point, strips allotted to its two sides in proportion to their logarithmic ranges.
vec2 lens_graded_cell(float lo, float hi, float uc, int i, int n, float dmin) {
    float da = lo - uc;
    float db = hi - uc;
    if (da >= 0.0 || db <= 0.0) {
        float s = da >= 0.0 ? 1.0 : -1.0;
        float near = min(abs(da), abs(db));
        float far = max(abs(da), abs(db));
        float start = max(near, dmin);
        float e0 = i == 0 ? near : start * pow(far / start, float(i) / float(n));
        float e1 = start * pow(far / start, float(i + 1) / float(n));
        vec2 cell = vec2(uc + s * e0, uc + s * e1);
        lens_graded_e = s * 0.5 * (e0 + e1);
        return s > 0.0 ? cell : cell.yx;
    }
    // Higher-order disk images lie only on the escaping side (u < uc); the captured side holds at most the
    // first crossing's smooth light, so it gets an eighth of the strips.
    int na = clamp(int(floor(float(n) * 0.875 + 0.5)), 1, n - 1);
    bool left = i < na;
    int m = left ? na : n - na;
    int j = left ? na - 1 - i : i - na;
    float far = left ? -da : db;
    float start = min(dmin, far);
    float e0 = j == 0 ? 0.0 : start * pow(far / start, float(j) / float(m));
    float e1 = start * pow(far / start, float(j + 1) / float(m));
    lens_graded_e = (left ? -0.5 : 0.5) * (e0 + e1);
    return left ? vec2(uc - e1, uc - e0) : vec2(uc + e0, uc + e1);
}

// The chord {u uh + v vh} inside the square: its v range.
vec2 lens_graded_chord(LensGraded f, float u) {
    vec2 s0 = u * f.uh;
    float lo = -1e20;
    float hi = 1e20;
    for (int k = 0; k < 2; ++k) {
        float c = f.vh[k];
        if (abs(c) > 1e-9) {
            float t0 = (-0.5 - s0[k]) / c;
            float t1 = (0.5 - s0[k]) / c;
            lo = max(lo, min(t0, t1));
            hi = min(hi, max(t0, t1));
        } else if (abs(s0[k]) > 0.5) {
            hi = lo;
        }
    }
    return vec2(lo, max(lo, hi));
}
#endif

#ifdef LENS_ORBIT_TABLE
// RING-01/03 (experimental): crossings of near-critical escaping sub-samples from a float64 orbit table
// (cosmic_engine/orbit_table.py). Columns l = ln(delta), delta = alpha_c - alpha; rows: lens_orbit_np plain rows
// y = phi (phi < phi_end / 2), then sheared rows y = phi + l. Texels (u, du/dphi, du/dl, d2u/dl2). delta comes from
// the graded strip's own distance to the critical point (full float32 relative precision; no alpha - alpha_c).
uniform sampler2D lens_orbit_table;
uniform sampler2D lens_orbit_end;     // phi_end(l), one row
uniform vec4 lens_orbit_grid;         // l0, dl, plain y0, plain dy
uniform vec2 lens_orbit_shear;        // sheared y0, dy
uniform int lens_orbit_np;            // plain rows
uniform int lens_table_from;          // first crossing read from the table (1: the whole orbit)
bool lens_table_active = false;
bool lens_graded_captured = false;   // a captured-side graded sub-sample (RK4, early exit)
float lens_table_delta = 1.0;
float lens_table_l = 0.0;
float lens_table_end = 0.0;
float lens_table_fl = 0.0;

void lens_table_set(float delta) {
    int n = textureSize(lens_orbit_end, 0).x;
    float l = log(max(delta, 1e-30));
    lens_table_fl = clamp((l - lens_orbit_grid.x) / lens_orbit_grid.y, 0.0, float(n - 1));
    lens_table_l = lens_orbit_grid.x + lens_table_fl * lens_orbit_grid.y;      // clamped to the table's range
    lens_table_delta = exp(lens_table_l);
    int i = min(int(floor(lens_table_fl)), n - 2);
    float a = lens_table_fl - float(i);
    lens_table_end = mix(texelFetch(lens_orbit_end, ivec2(i, 0), 0).r, texelFetch(lens_orbit_end, ivec2(i + 1, 0), 0).r, a);
    lens_table_active = true;
}

vec4 lens_table_at(float phi) {
    ivec2 size = textureSize(lens_orbit_table, 0);
    bool shear = phi >= 0.5 * lens_table_end;
    int row0 = shear ? lens_orbit_np : 0;
    int rows = shear ? size.y - lens_orbit_np : lens_orbit_np;
    float y = shear ? phi + lens_table_l : phi;
    float y0 = shear ? lens_orbit_shear.x : lens_orbit_grid.z;
    float dy = shear ? lens_orbit_shear.y : lens_orbit_grid.w;
    float fy = clamp((y - y0) / dy, 0.0, float(rows - 1));
    int i = min(int(floor(lens_table_fl)), size.x - 2);
    int j = min(int(floor(fy)), rows - 2);
    float a = lens_table_fl - float(i);
    float b = fy - float(j);
    vec4 p00 = texelFetch(lens_orbit_table, ivec2(i, row0 + j), 0);
    vec4 p10 = texelFetch(lens_orbit_table, ivec2(i + 1, row0 + j), 0);
    vec4 p01 = texelFetch(lens_orbit_table, ivec2(i, row0 + j + 1), 0);
    vec4 p11 = texelFetch(lens_orbit_table, ivec2(i + 1, row0 + j + 1), 0);
    return mix(mix(p00, p10, a), mix(p01, p11, a), b);
}
#endif

