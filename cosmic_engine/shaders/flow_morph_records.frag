// DISK-01/08 track A: per-timestamp filament records for the indexed O evaluator.
// One fragment per (level, row j, canonical cell, slot). Every quantity is computed
// with the reference expressions of morph_layer (flow_morphology.glsl), so the
// indexed evaluator reads the same values the reference recomputes per texel.
// Rows: level 0 rows first, then level 1 (morph_rec_rows). Columns: cell * slots + slot.
uniform float morph_support_widths;  // 14: beyond it the reference profile is exactly zero
layout(location = 1) out vec4 morph_out_b;
layout(location = 2) out vec4 morph_out_c;
layout(location = 3) out vec4 morph_out_d;
#ifdef MORPH_POPULATIONS
layout(location = 4) out vec4 morph_out_e;
#endif

void main() {
    ivec2 xy = ivec2(gl_FragCoord.xy);
    int level = xy.y < morph_rec_rows.y ? 0 : 1;
    int j = level == 0 ? morph_rec_rows.x + xy.y : morph_rec_rows.z + xy.y - morph_rec_rows.y;
    vec4 rows = level == 0 ? morph_rows[0] : morph_rows[1];
    vec4 life_p = level == 0 ? morph_life[0] : morph_life[1];
    vec4 shape = level == 0 ? morph_shape[0] : morph_shape[1];
    vec4 deform = level == 0 ? morph_deform[0] : morph_deform[1];
    vec4 detail = level == 0 ? morph_detail[0] : morph_detail[1];
    int slots = m_slot_count(level, rows);
    int canonical = xy.x / slots;
    int s = xy.x - canonical * slots;
    fragment_color = vec4(0.0);
    morph_out_b = vec4(0.0);
    morph_out_c = vec4(0.0);
    morph_out_d = vec4(-1.0, 0.0, 0.0, 0.0);
#ifdef MORPH_POPULATIONS
    vec4 pop = level == 0 ? morph_pop[0] : morph_pop[1];
    bool extra = s >= m_slots(rows);
    morph_out_e = vec4(1.0, 0.0, 0.0, 0.0);
#endif
    if (canonical >= int(rows.y)) return;
    float dl = rows.x;
    uint seed = m_seed() ^ (uint(level) * 0xb5297a4du);
    float rj = flow_radii.x * exp((float(j) + 0.5) * dl);
    float wj = flow_omega(rj);
    uint h = hash(seed ^ hash(uint(j + 8192) * 0x9e3779b9u ^ hash(uint(canonical) * 0x85ebca6bu
                                                                 ^ uint(s) * 0xc2b2ae35u)));
#ifdef MORPH_POPULATIONS
    // B1: a slot-level share lives shorter (a property of the slot, so renewal stays exact);
    // B3: extra slots are all short-lived.
    float life_factor = (extra || m_rand(h, 21u) < pop.x) ? pop.y : 1.0;
    morph_out_e = vec4(life_factor, 0.0, 0.0, 0.0);
    float life = life_p.x * flow_tau / wj * (1.0 + life_p.y * (2.0 * m_rand(h, 1u) - 1.0)) * life_factor;
#else
    float life = life_p.x * flow_tau / wj * (1.0 + life_p.y * (2.0 * m_rand(h, 1u) - 1.0));
#endif
    float generation = flow_time / life + m_rand(h, 2u);
    float g = floor(generation);
    float a = generation - g;
    uint hg = hash(h ^ (uint(int(g) + 65536) * 0x632be5abu));
    float rc = flow_radii.x * exp((float(j) + m_rand(hg, 4u)) * dl);
    float wc = flow_omega(rc);
#ifdef MORPH_POPULATIONS
    // Domain value at the filament's birth place and time (B2 tilt, B3 activity).
    float birth_time = flow_time - a * life;
    float domain = m_domain(rc, (float(canonical) + m_rand(hg, 5u)) * flow_tau / rows.y + wj * birth_time, birth_time);
    float activity = smoothstep(morph_domain.z, morph_domain.z + 0.6, domain);
    if (m_rand(hg, 3u) > (extra ? morph_domain.w * activity : rows.w)) return;
#else
    if (m_rand(hg, 3u) > rows.w) return;
#endif
    float scale = rc / 10.0;
    float tilt = shape.z + shape.w * (2.0 * m_rand(hg, 7u) - 1.0);
#ifdef MORPH_POPULATIONS
    tilt += pop.z * domain;   // B2: neighbours born together share an orientation offset
#endif
    float half_length = shape.y * scale * exp(life_p.w * clamp(m_gauss(hg, 8u), -2.5, 2.5));
    float along_phase = flow_tau * m_rand(hg, 14u);
    float width = shape.x * scale * exp(deform.w * clamp(m_gauss(hg, 9u), -2.5, 2.5));
    float bend = deform.x * (2.0 * m_rand(hg, 10u) - 1.0);
    float amplitude = exp(deform.z * m_gauss(hg, 12u) - 0.5 * deform.z * deform.z);
    // Half-width across the filament outside which the reference contribution is
    // exactly zero: the Gaussian profile underflows (exp(-0.5 q^2) = 0 for q > 13.2
    // in float32) beyond 14 widths, plus the largest bend and S-bend offsets.
#ifdef MORPH_PREFILTER
    // JOURNEY-01/02: the evaluators widen the profile (sqrt(w^2 + s^2)); the support follows it.
    float support = morph_support_widths * sqrt(width * width * (1.0 + abs(detail.y)) * (1.0 + abs(detail.y))
                                                + morph_prefilter * morph_prefilter)
                  + (abs(bend) + abs(deform.y)) * half_length;
#else
    float support = morph_support_widths * width * (1.0 + abs(detail.y)) + (abs(bend) + abs(deform.y)) * half_length;
#endif
    // Lifetime, generation phase, age, shear and envelope are formed per texel from the
    // stored random draws, with the reference expressions: in the reference they are
    // fused into neighbouring operations (single rounding), so values computed here
    // would differ in the last bits. The generation index checks that both agree.
    fragment_color = vec4(m_rand(hg, 5u), m_rand(h, 1u), m_rand(h, 2u), rc);
    morph_out_b = vec4(m_rand(hg, 6u), sin(tilt), cos(tilt), half_length);
    morph_out_c = vec4(width, along_phase, bend, flow_tau * m_rand(hg, 11u));
    morph_out_d = vec4(amplitude, g, support, wc);
}
