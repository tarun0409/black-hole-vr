// DISK-01/08 track A: conservative candidate index for the indexed O evaluator.
// One fragment per (texel row i, row offset dj, canonical co-rotating cell k0 of row
// j = i + dj, radial bin, azimuthal bin). The bit (dk + C) * slots + s is set when
// filament (j, k0 + dk, s) can contribute a non-zero value to any texel whose
// reference search assigns it to this bin. Texels of the bin, mapped back to the
// filament's birth frame by the reference transformation, fill a parallelogram:
// radially [ra, rb] - rc, and azimuthally rc * (u + base + g(r)) with
// g(r) = -shear * age * Omega(r), concave above the inner edge (chord + gap bound).
// The filament's non-zero support is a rectangle in its rotated frame: |along| below
// the half-length, |across| below the zero-profile support. A separating-axis test
// decides overlap, with margins larger than the float error of the texel arithmetic.
uniform int index_level;
layout(location = 0) out uvec4 index_mask;

float m_project_min(vec2 axis, vec2 v0, vec2 v1, vec2 v2, vec2 v3) {
    return min(min(dot(axis, v0), dot(axis, v1)), min(dot(axis, v2), dot(axis, v3)));
}

float m_project_max(vec2 axis, vec2 v0, vec2 v1, vec2 v2, vec2 v3) {
    return max(max(dot(axis, v0), dot(axis, v1)), max(dot(axis, v2), dot(axis, v3)));
}

bool m_separated(vec2 axis, vec2 v0, vec2 v1, vec2 v2, vec2 v3, vec2 e_al, vec2 e_ac, float ha, float hx) {
    float extent = abs(dot(axis, e_al)) * ha + abs(dot(axis, e_ac)) * hx;
    return m_project_min(axis, v0, v1, v2, v3) > extent || m_project_max(axis, v0, v1, v2, v3) < -extent;
}

void main() {
    int level = index_level;
    vec4 rows = level == 0 ? morph_rows[0] : morph_rows[1];
    ivec2 search = level == 0 ? morph_search[0] : morph_search[1];
    int row_search = search.x > 0 ? search.x : MORPH_ROW_SEARCH;
    int cell_search = search.y > 0 ? search.y : MORPH_CELL_SEARCH;
    int slots = m_slot_count(level, rows);
    int first = level == 0 ? morph_index_rows.x : morph_index_rows.z;
    ivec2 bins = morph_index_bins;
    ivec2 xy = ivec2(gl_FragCoord.xy);
    int kc = xy.x / bins.x;
    int sub_u = xy.x - kc * bins.x;
    int y = xy.y / bins.y;
    int sub_r = xy.y - y * bins.y;
    int span = 2 * row_search + 1;
    int i = y / span + first;
    int dj = y - (y / span) * span - row_search;
    int j = i + dj;
    uvec4 mask = uvec4(0u);
    index_mask = mask;
    if (!m_record_valid(level, j)) return;
    float dl = rows.x;
    float cells = rows.y;
    float cell_angle = flow_tau / cells;
    float rj = flow_radii.x * exp((float(j) + 0.5) * dl);
    float wj = flow_omega(rj);
    // The bin, slightly enlarged: radii of texel row i, angles of cell k0 relative to k0.
    float ra = flow_radii.x * exp((float(i) + float(sub_r) / float(bins.y)) * dl) * (1.0 - 2e-5);
    float rb = flow_radii.x * exp((float(i) + float(sub_r + 1) / float(bins.y)) * dl) * (1.0 + 2e-5);
    float u0 = (float(sub_u) / float(bins.x) - 1e-4) * cell_angle;
    float u1 = (float(sub_u + 1) / float(bins.x) + 1e-4) * cell_angle;
    float omega_a = flow_omega(ra);
    float omega_b = flow_omega(rb);
    // Float error of the texel's angle arithmetic (phi - wj t, phi_birth, wc age), radians.
    float slack = 4e-6 * (abs(wj * flow_time) + 20.0);
    int record_row = m_record_row(level, j);
    for (int cell = 0; cell <= 2 * cell_search; ++cell) {
        int dk = cell - cell_search;
        // Integer wrap: kc + dk lies in [-C, cells + C). (A float division, as in the texel
        // code, returns 219.99998 / 220 -> 0 for k = 220; texels never reach positive
        // multiples of the cell count, since phi - wj t < pi.)
        int k = kc + dk;
        int canonical = k < 0 ? k + int(cells) : (k >= int(cells) ? k - int(cells) : k);
        for (int s = 0; s < slots; ++s) {
            ivec2 at = ivec2(canonical * slots + s, record_row);
            vec4 rd = texelFetch(morph_record_d, at, 0);
            if (rd.x < 0.0) continue;
            vec4 ra4 = texelFetch(morph_record_a, at, 0);
            vec4 rb4 = texelFetch(morph_record_b, at, 0);
            vec4 life_p = level == 0 ? morph_life[0] : morph_life[1];
            float life = life_p.x * flow_tau / wj * (1.0 + life_p.y * (2.0 * ra4.y - 1.0));
#ifdef MORPH_POPULATIONS
            life *= texelFetch(morph_record_e, at, 0).x;
#endif
            float generation = flow_time / life + ra4.z;
            float r5 = ra4.x, age = (generation - rd.y) * life, wc = rd.w, rc = ra4.w;
            age = clamp(age, 0.0, life);
            float shear = 1.0 + life_p.z * (2.0 * rb4.x - 1.0);
            float base = -(float(dk) + r5) * cell_angle + (wj - wc) * age + shear * age * wc;
            float g0 = -shear * age * omega_a;
            float g1 = -shear * age * omega_b;
            float lo0 = g0, lo1 = g1, hi0 = g0, hi1 = g1;
            if (ra >= flow_radii.x) {
                // Omega'' = 3.75 Omega / r^2, largest at ra: the curve lies within gap of the chord.
                float gap = 0.125 * shear * age * 3.75 * omega_a / (ra * ra) * (rb - ra) * (rb - ra);
                hi0 += gap;
                hi1 += gap;
            } else {
                // Omega is flat inside the inner edge: monotone bounds, an axis-aligned box.
                lo1 = g0;
                hi0 = g1;
            }
            vec2 v0 = vec2(ra - rc, rc * (u0 + base + lo0));
            vec2 v1 = vec2(ra - rc, rc * (u1 + base + hi0));
            vec2 v2 = vec2(rb - rc, rc * (u0 + base + lo1));
            vec2 v3 = vec2(rb - rc, rc * (u1 + base + hi1));
            float margin = rc * (slack + 4e-6 * (1.0 + shear) * abs(wc * age)) + 2e-5 * rc;
            float ha = rb4.w * 1.0001 + margin;
            float hx = rd.z + margin;
            vec2 e_al = vec2(-rb4.y, rb4.z);
            vec2 e_ac = vec2(rb4.z, rb4.y);
            vec2 slanted = vec2(-(v2.y - v0.y) / max(v2.x - v0.x, 1e-6), 1.0);
            if (m_separated(e_al, v0, v1, v2, v3, e_al, e_ac, ha, hx)) continue;
            if (m_separated(e_ac, v0, v1, v2, v3, e_al, e_ac, ha, hx)) continue;
            if (m_separated(vec2(1.0, 0.0), v0, v1, v2, v3, e_al, e_ac, ha, hx)) continue;
            if (m_separated(slanted, v0, v1, v2, v3, e_al, e_ac, ha, hx)) continue;
            int b = cell * slots + s;
            uint bit = 1u << uint(b & 31);
            // Explicit components: a dynamically indexed vector l-value is not reliable here.
            if (b < 32) mask.x |= bit;
            else if (b < 64) mask.y |= bit;
            else if (b < 96) mask.z |= bit;
            else mask.w |= bit;
        }
    }
    index_mask = mask;
}
