// SCIENCE-01/01 (experimental; compiled only with DISK_DELAY): the emission time of each disk crossing (cosmic_engine/disk_delay.py).
//
// Lookback D = T_obs - T_em > 0 in Painleve-Gullstrand time, units of M. With E normalised to 1, b = L / E, Q = b |du/dphi|:
//     D = int b / (1 + Q) dphi  +  inward past leg [F-(r0) - F-(r1)]  or outward past leg [F+(r1) - F+(r0)],
//     F-+(r) = r +- 2 sqrt(2r) + 4 ln(sqrt r -+ sqrt 2).
// The integral is bounded and the outward form is regular at r = 2. At fixed observer event dD = p . dx with the photon's covector p, which
// gives the exact derivatives of the mapped texture lookup.
//
// Each material domain k holds one slice at lookback disk_delay_slice[k]. Material seen at lookback D is found in that slice rotated forward by
// the Keplerian angle omega(r) (D - slice): exact for advection and shear, not for births, decay or the filaments' own shear spread.
uniform vec4 disk_delay_slice;   // lookback of the field now held by the domains 6-18, 16-54, 48-162, 144-486 r_g
uniform vec4 disk_delay_left;    // weight of the slice: falls linearly to 0 at this much less (left) or more (right) lookback than the slice's.
uniform vec4 disk_delay_right;   // 0: no limit on that side. Tents over a ladder of slices add up to 1 (references; several slices per domain).
                                 // left < 0: the domain is switched off (an exhausted ladder), whatever the offset
uniform int disk_delay_image;    // studies: 0 every image; 1 first crossings of the disk plane only; 2 later ones only; 10 + k: the k-th only
#ifdef DISK_DELAY_LATER
// SCIENCE-01/02: later crossings read the inner 6-18 r_g domain from a map of their own, generated at their own lookback. The other domains,
// and the first crossing, are as without it. disk_delay_later_on = 0 while the two lookbacks are equal: every crossing then reads the first map.
uniform sampler2D disk_delay_later_map;
uniform float disk_delay_later_slice;
uniform int disk_delay_later_on;
#endif
uniform float disk_delay_rate;   // pattern speed times r^(3/2), rad per M (1: Keplerian)

int disk_delay_order = 1;               // which crossing of the disk plane this is, misses included (a miss still takes time)
float disk_delay_d = 0.0;               // the current crossing's centre: lookback, its gradient on the disk, the point
vec2 disk_delay_grad = vec2(0.0);
vec2 disk_delay_centre = vec2(0.0);
vec2 disk_delay_keep_x = vec2(0.0);
vec2 disk_delay_keep_y = vec2(0.0);

float disk_delay_in(float r) { return r + 2.0 * sqrt(2.0 * r) + 4.0 * log(sqrt(r) - 1.4142135623730951); }
float disk_delay_out(float r) { return r - 2.0 * sqrt(2.0 * r) + 4.0 * log(sqrt(r) + 1.4142135623730951); }

void disk_delay_set(float r0, float cosine, float sine, float energy, vec3 radial, vec3 tangent, float crossing, float disk_radius,
                    vec3 disk_x, vec3 disk_y) {
    // The orbit again up to the crossing (production step size, landing on the crossing), so that a crossing taken from the orbit table has a
    // delay as well. Costs no sensitivity integration.
    disk_delay_order = int(floor(crossing / orbit_pi + 1e-4)) + 1;     // as the orbit table counts: the first lies in (0, pi)
    float b = r0 * sine / energy;
    vec2 state = infall_initial_state(r0, cosine, sine);
    bool inward = state.y > 0.0;
    bool turned = false;
    float angle = 0.0;
    float sum = 0.0;
    for (int i = 0; i < 1152 && angle < crossing; ++i) {
        float h = min(orbit_step_size(state, true), crossing - angle);
        if (h < 1e-6) break;
        vec2 next = orbit_step(state, h, true);
        float a0 = orbit_derivative(state).y;
        float a1 = orbit_derivative(next).y;
        float mid = 0.5 * (state.y + next.y) - 0.125 * h * (a1 - a0);
        if (state.y > 0.0 && next.y <= 0.0) {
            turned = true;                             // |u'| has a corner here: its two sides apart (u' is linear over so short a step)
            float z = h * state.y / (state.y - next.y);
            sum += z / 6.0 * (b / (1.0 + b * state.y) + 4.0 * b / (1.0 + 0.5 * b * state.y) + b)
                 + (h - z) / 6.0 * (b + 4.0 * b / (1.0 - 0.5 * b * next.y) + b / (1.0 - b * next.y));
        } else {
            sum += h / 6.0 * (b / (1.0 + b * abs(state.y)) + 4.0 * b / (1.0 + b * abs(mid)) + b / (1.0 + b * abs(next.y)));
        }
        state = next;
        angle += h;
    }
    float u = 1.0 / disk_radius;
    float q2 = max(1.0 - b * b * u * u * (1.0 - 2.0 * u), 0.0);
    float q = sqrt(q2);
    float v = sqrt(2.0 * u);
    float radial_part;
    float p_r;
    if (inward && !turned) {
        radial_part = disk_delay_in(r0) - disk_delay_in(disk_radius);
        p_r = -(q + v) / (1.0 - 2.0 * u);
    } else {
        if (turned) {
            // Periapsis: the smaller root of b^2 w^2 (1 - 2 w) = 1, then Newton (the closed form cancels for large b).
            float w = 1.0 / 6.0 + cos((acos(clamp(1.0 - 54.0 / (b * b), -1.0, 1.0)) + 12.566370614359172) / 3.0) / 3.0;
            float k = 1.0 / (b * b);
            for (int i = 0; i < 3; ++i) {
                float slope = 2.0 * w - 6.0 * w * w;
                if (slope > 1e-3 * w) w -= (w * w * (1.0 - 2.0 * w) - k) / slope;
            }
            float rp = 1.0 / w;
            radial_part = disk_delay_in(r0) - disk_delay_in(rp) + disk_delay_out(disk_radius) - disk_delay_out(rp);
        } else {
            radial_part = disk_delay_out(disk_radius) - disk_delay_out(r0);
        }
        p_r = (1.0 - b * b * u * u) / (q + v);
    }
    disk_delay_d = sum + radial_part;
    vec3 e = orbit_direction(radial, tangent, crossing);
    vec3 covector = p_r * e + (b * u) * orbit_direction(tangent, -radial, crossing);
    disk_delay_grad = vec2(dot(covector, disk_x), dot(covector, disk_y));
    disk_delay_centre = disk_radius * vec2(dot(e, disk_x), dot(e, disk_y));
}

bool disk_delay_uses_later(int k) {
#ifdef DISK_DELAY_LATER
    return k == 0 && disk_delay_order >= 2 && disk_delay_later_on != 0;
#else
    return false;
#endif
}

float disk_delay_enter(int k, inout vec2 point) {
    // Maps a lookup point and the footprint vectors into domain k's slice; returns the slice's weight (1 with one slice per domain).
    float slice = disk_delay_slice[k];
#ifdef DISK_DELAY_LATER
    if (disk_delay_uses_later(k)) slice = disk_delay_later_slice;
#endif
    float offset = disk_delay_d + dot(disk_delay_grad, point - disk_delay_centre) - slice;
    float r = length(point);
    float rate = disk_delay_rate * pow(r, -1.5);
    float phase = rate * offset;
    mat2 turn = mat2(cos(phase), sin(phase), -sin(phase), cos(phase));
    vec2 across = vec2(-point.y, point.x);
    vec2 strain = rate * disk_delay_grad - (1.5 * phase / (r * r)) * point;     // d(phase) = strain . dx
    disk_delay_keep_x = lens_disk_x;
    disk_delay_keep_y = lens_disk_y;
    lens_disk_x = turn * (lens_disk_x + across * dot(strain, lens_disk_x));
    lens_disk_y = turn * (lens_disk_y + across * dot(strain, lens_disk_y));
    point = turn * point;
    if (disk_delay_image != 0) {
        if (disk_delay_image == 1 && disk_delay_order > 1) return 0.0;
        if (disk_delay_image == 2 && disk_delay_order < 2) return 0.0;
        if (disk_delay_image > 10 && disk_delay_order != disk_delay_image - 10) return 0.0;
    }
    if (disk_delay_left[k] < 0.0) return 0.0;
    float limit = offset < 0.0 ? disk_delay_left[k] : disk_delay_right[k];
    return limit > 0.0 ? max(1.0 - abs(offset) / limit, 0.0) : 1.0;
}

void disk_delay_leave() {
    lens_disk_x = disk_delay_keep_x;
    lens_disk_y = disk_delay_keep_y;
}

#ifdef DISK_DELAY_PROBE
vec3 disk_delay_probe(float radius) {
    float slice = disk_delay_slice[0];
#ifdef DISK_DELAY_LATER
    if (disk_delay_uses_later(0)) slice = disk_delay_later_slice;
#endif
#if DISK_DELAY_PROBE == 1
    return vec3(radius, disk_delay_d, float(disk_delay_order));
#elif DISK_DELAY_PROBE == 2
    return vec3(disk_delay_centre, slice);
#else
    return vec3(disk_delay_grad, disk_delay_uses_later(0) ? 1.0 : 0.0);
#endif
}
#endif
