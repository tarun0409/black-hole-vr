// DISK-01/08 experiment C2: candidate O split into two radiative fields (non-default).
// R: a broad tracer from F2's large scales, the meso filaments and the cavities,
//    with O's gain and soft saturation, re-centred (morph_split_offset). It stands for
//    photospheric surface-density structure, the thermal emission's modulation.
// G: the fine (nested) filament sum times the parent coupling, unsaturated and
//    non-negative: an intermittent emissivity in the spirit of dissipation ribbons.
// The emission mapping E (black_hole.frag) shares the local flux between them.
// The split is an explicitly artistic, physically informed presentation; see
// docs/PHYSICS.md (DISK-01 / 08) for why sharp emission ribbons are not a property
// of an optically thick thermal photosphere.
uniform float morph_split_offset;   // calibrated mean of the broad total
uniform int morph_split_raw;        // calibration only: 1 returns the broad total unsaturated

vec2 f2_split(vec2 p) {
    float r = max(length(p), 1e-4);
    float coarse = 0.0;
    for (int i = 0; i < 2; ++i) {
        float lifetime = flow_f2_lifetime * pow(f2_frequency[0] / f2_frequency[i], 2.0 / 3.0);
        coarse += f2_weight[i] * f2_component(p, r, lifetime, f2_frequency[i], float(i + 1));
    }
    vec2 q = p + morph_displacement(p, r);
    float level0 = morph_layer(q, 0);
    float nested = morph_nested(q, level0);
    float z = coarse / 0.2045;
    float modulation = exp(morph_mix.z * z - 0.5 * morph_mix.z * morph_mix.z);
    float broad = coarse + modulation * morph_mix.x * level0
                - morph_nest.z * smoothstep(0.8, 1.8, -coarse / 0.2045) - morph_split_offset;
    float fine = modulation * morph_mix.y * nested;
    if (morph_split_raw == 1) return vec2(broad, fine);
    return vec2(0.5 + 0.495 * tanh(flow_f2_gain * broad / 0.495), flow_f2_gain * fine);
}
