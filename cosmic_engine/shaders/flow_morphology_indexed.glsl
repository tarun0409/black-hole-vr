// DISK-01/08 track A: candidate O's filament layer, evaluated from per-timestamp
// filament records and a conservative candidate index (non-default; the reference
// morph_layer in flow_morphology.glsl is unchanged and remains the reference).
//
// Records (flow_morph_records.frag) hold every per-filament quantity that the
// reference recomputes from hashes at every texel: renewal, age, birth position,
// shear, tilt, length, width, bend, envelope and amplitude, computed with the
// reference expressions. The index (flow_morph_index.frag) stores, for each texel
// row, row offset and co-rotating cell (subdivided into bins), a bit mask over the
// reference search window (cells x slots) of the filaments whose exact-zero support
// can overlap that bin. Each texel then visits only the set bits, in the reference
// order (row, cell, slot), and applies the reference arithmetic and tests, so the
// sum is the reference sum: skipped candidates contribute exactly zero there.
// Texel rows outside the indexed range fall back to the full reference window.

uniform sampler2D morph_record_a;   // draws: birth offset in the cell, lifetime spread, renewal phase; rc
uniform sampler2D morph_record_b;   // draw: shear variation; sin tilt, cos tilt, half-length
uniform sampler2D morph_record_c;   // base width, along phase, bend, S-bend phase
uniform sampler2D morph_record_d;   // amplitude (-1: not spawned), generation index, support half-width, wc
uniform usampler2D morph_index0;    // candidate masks, level 0
uniform usampler2D morph_index1;    // candidate masks, level 1
uniform ivec4 morph_rec_rows;       // level 0: first record row j, row count; level 1: same
uniform ivec4 morph_index_rows;     // level 0: first indexed texel row, row count; level 1: same
uniform ivec2 morph_index_bins;     // bins per cell (azimuthal), per row (radial)
#ifdef MORPH_POPULATIONS
// DISK-01/08 track B (non-default): filament populations, per level: share of slots with
// a short lifetime, that lifetime factor, orientation-domain tilt amplitude (rad), extra
// short-lived slots per cell that spawn only in active domains (B3).
uniform vec4 morph_pop[2];
// Domain field: scale (r_g at r = 10), lifetime (local orbital periods), activity
// threshold, extra-slot spawn probability at full activity.
uniform vec4 morph_domain;
uniform sampler2D morph_record_e;   // lifetime factor
#endif

const int m_debruijn[32] = int[32](0, 1, 28, 2, 29, 14, 24, 3, 30, 22, 20, 15, 25, 17, 4, 8,
                                   31, 27, 13, 23, 21, 19, 16, 7, 26, 12, 18, 6, 11, 5, 10, 9);

// Index of the lowest set bit (GLSL 3.30 core has no findLSB).
int m_lsb(uint v) { return m_debruijn[((v & (0u - v)) * 0x077CB531u) >> 27]; }

int m_slots(vec4 rows) {
    int slots = 0;
    for (int s = 0; s < 4; ++s) {
        if (float(s) < rows.z) slots = s + 1;   // the reference loop: s < 4, break at s >= rows.z
    }
    return slots;
}

int m_slot_count(int level, vec4 rows) {
#ifdef MORPH_POPULATIONS
    return m_slots(rows) + int(level == 0 ? morph_pop[0].w : morph_pop[1].w);
#else
    return m_slots(rows);
#endif
}

#ifdef MORPH_POPULATIONS
// A smooth domain field in material coordinates, renewed in epochs like F: continuous in
// radius, angle and time, advected and sheared by the flow within an epoch, never wound up.
// Evaluated once per filament at its birth place and time. Roughly in [-1, 1].
float m_domain(float r, float phi, float t) {
    float omega = flow_omega(r);
    float period = morph_domain.y * flow_tau / omega;
    float offset = 2.3 * log(r);
    float phase = t / period + offset;
    float k = floor(phase);
    float s = smoothstep(0.0, 1.0, phase - k);
    float scale = morph_domain.x * r / 10.0;
    float total = 0.0;
    for (int e = 0; e < 2; ++e) {
        float epoch = k - 1.0 + float(e);
        float start = (epoch - offset) * period;
        float angle = phi - omega * (t - start);   // material angle at the epoch's start
        vec2 x = r * vec2(cos(angle), sin(angle)) / scale;
        float n = (noise(vec3(x, 1.618 * epoch + 5.0) + flow_key) - 0.5) / 0.166;
        total += (e == 0 ? cos(0.25 * flow_tau * s) : sin(0.25 * flow_tau * s)) * n;
    }
    return clamp(0.5 * total, -1.0, 1.0);
}
#endif

int m_record_row(int level, int j) {
    return level == 0 ? j - morph_rec_rows.x : morph_rec_rows.y + j - morph_rec_rows.z;
}

bool m_record_valid(int level, int j) {
    int offset = level == 0 ? j - morph_rec_rows.x : j - morph_rec_rows.z;
    int count = level == 0 ? morph_rec_rows.y : morph_rec_rows.w;
    return offset >= 0 && offset < count;
}

float morph_layer(vec2 p, int level) {
    vec4 rows = morph_rows[level], life_p = morph_life[level];
    vec4 shape = morph_shape[level], deform = morph_deform[level], detail = morph_detail[level];
    float r = max(length(p), 1e-4);
    float phi = atan(p.y, p.x);
    float dl = rows.x;
    float cells = rows.y;
    float cell_angle = flow_tau / cells;
    float radial = log(r / flow_radii.x) / dl;
    int row = int(floor(radial));
    float omega_here = flow_omega(r);
    float tilt_max = max(abs(shape.z + shape.w), abs(shape.z - shape.w));
    float bound_cos = cos(min(tilt_max, 1.5));
    float bound_sin = sin(min(tilt_max, 1.5));
    float reach_along = shape.y * exp(2.5 * life_p.w);
    float reach_across = reach_along * (abs(deform.x) + abs(deform.y))
                       + 6.0 * shape.x * exp(2.5 * deform.w) * (1.0 + abs(detail.y));
    float total = 0.0;
    int row_search = morph_search[level].x > 0 ? morph_search[level].x : MORPH_ROW_SEARCH;
    int cell_search = morph_search[level].y > 0 ? morph_search[level].y : MORPH_CELL_SEARCH;
    int slots = m_slot_count(level, rows);
    int nbits = (2 * cell_search + 1) * slots;
    int first = level == 0 ? morph_index_rows.x : morph_index_rows.z;
#ifdef MORPH_POPULATIONS
    // Domain tilts widen the conservative early rejection.
    float tilt_wide = tilt_max + (level == 0 ? morph_pop[0].z : morph_pop[1].z);
    bound_cos = cos(min(tilt_wide, 1.5));
    bound_sin = sin(min(tilt_wide, 1.5));
#endif
    int count = level == 0 ? morph_index_rows.y : morph_index_rows.w;
    bool indexed = row >= first && row < first + count;
#ifdef MORPH_INDEX_OFF
    indexed = false;   // A1 alone: records, but the full reference window
#endif
    int sub_r = clamp(int(floor((radial - float(row)) * float(morph_index_bins.y))), 0, morph_index_bins.y - 1);
    for (int dj = -row_search; dj <= row_search; ++dj) {
        int j = row + dj;
        if (!m_record_valid(level, j)) continue;
        float rj = flow_radii.x * exp((float(j) + 0.5) * dl);
        float wj = flow_omega(rj);
        float u = (phi - wj * flow_time) / cell_angle;
        int k0 = int(floor(u));
        uvec4 mask = uvec4(0xffffffffu);
        if (indexed) {
            int sub_u = clamp(int(floor((u - float(k0)) * float(morph_index_bins.x))), 0, morph_index_bins.x - 1);
            int kc = k0 - int(cells) * int(floor(float(k0) / cells));
            ivec2 at = ivec2(kc * morph_index_bins.x + sub_u,
                             ((row - first) * (2 * row_search + 1) + dj + row_search) * morph_index_bins.y + sub_r);
            mask = level == 0 ? texelFetch(morph_index0, at, 0) : texelFetch(morph_index1, at, 0);
        }
        int record_row = m_record_row(level, j);
        for (int w = 0; w < 4; ++w) {
            int valid = clamp(nbits - 32 * w, 0, 32);
            uint m = mask[w] & (valid == 32 ? 0xffffffffu : (1u << uint(valid)) - 1u);
            while (m != 0u) {
                int b = 32 * w + m_lsb(m);
                m &= m - 1u;
                int cell = b / slots;
                int s = b - cell * slots;
                int k = k0 + cell - cell_search;
                int canonical = k - int(cells) * int(floor(float(k) / cells));
                ivec2 at = ivec2(canonical * slots + s, record_row);
                vec4 rd = texelFetch(morph_record_d, at, 0);
                if (rd.x < 0.0) continue;   // not spawned this generation
                vec4 ra = texelFetch(morph_record_a, at, 0);
                vec4 rb = texelFetch(morph_record_b, at, 0);
                // Renewal, with the reference expressions (wj is this texel's, as there).
#ifdef MORPH_POPULATIONS
                float life = life_p.x * flow_tau / wj * (1.0 + life_p.y * (2.0 * ra.y - 1.0))
                           * texelFetch(morph_record_e, at, 0).x;
#else
                float life = life_p.x * flow_tau / wj * (1.0 + life_p.y * (2.0 * ra.y - 1.0));
#endif
                float generation = flow_time / life + ra.z;
                float g = floor(generation);
                // A record from another generation can only differ at a renewal instant,
                // where the reference envelope sin^2(pi a) is below 1e-12: skip it.
                if (g != rd.y) continue;
                float a = generation - g;
                float age = a * life;
                float wc = rd.w;
                float rc = ra.w;
                // From here on: the reference arithmetic and tests, in the reference order.
                float phi_birth = (float(k) + ra.x) * cell_angle + wj * (flow_time - age);
                float shear = 1.0 + life_p.z * (2.0 * rb.x - 1.0);
                float dphi = m_wrap(phi - phi_birth - wc * age - shear * (omega_here - wc) * age);
                float scale = rc / 10.0;
                float dx = r - rc;
                float dy = rc * dphi;
                if (abs(dy) * bound_cos - abs(dx) * bound_sin > reach_along * scale) continue;
                if (abs(dx) * bound_cos - abs(dy) * bound_sin > reach_across * scale) continue;
                float along = -dx * rb.y + dy * rb.z;
                float across = dx * rb.z + dy * rb.y;
                float half_length = rb.w;
                float sa = along / half_length;
                if (abs(sa) >= 1.0) continue;
                vec4 rcw = texelFetch(morph_record_c, at, 0);
                float along_phase = rcw.y;
                float width = rcw.x * (1.0 + detail.y * sin(m_pi * 1.3 * sa + along_phase));
                across -= half_length * (rcw.z * sa * sa + deform.y * sin(m_pi * sa + rcw.w));
                float taper = 1.0 - pow(abs(sa), 2.0 * detail.x);
                taper *= taper * taper;
                taper *= 1.0 + detail.z * sin(m_pi * detail.w * sa + 1.7 * along_phase);
#ifdef MORPH_PREFILTER
                float prefilter_gain = width / sqrt(width * width + morph_prefilter * morph_prefilter);
                width /= prefilter_gain;
#else
                const float prefilter_gain = 1.0;
#endif
                float q = across / width;
                float profile = exp(-0.5 * q * q);
                float envelope = sin(m_pi * a);
                envelope *= envelope;
                total += rd.x * envelope * taper * profile * prefilter_gain;
            }
        }
    }
    return total;
}
