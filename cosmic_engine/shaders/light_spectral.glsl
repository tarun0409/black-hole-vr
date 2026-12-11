// LIGHT-01/01 (experimental; compiled with SKY_SPECTRAL and/or SPECTRAL_DISK): spectral transport from compact tables
// built by cosmic_engine/spectral_gpu.py from the float64 reference (cosmic_engine/spectral.py).
//
// Vacuum transport conserves I_nu / nu^3, so a source of rest spectrum I_em(nu) is observed as g^3 I_em(nu / g); a
// blackbody at T is observed as a blackbody at g T, with no further factor. Every table stores (ln Y, x, y): the
// luminance in the log and the CIE 1931 chromaticity, converted here to linear sRGB (D65); negative components (out
// of the sRGB gamut) are kept through accumulation.
//
//   spec_source_lut   (T, A_V, g): a reddened blackbody per unit rest-frame luminance (extinction in the emitted
//                     frame, CCM89/O'Donnell R_V = 3.1). Stars, the explicit set and galaxy components.
//   spec_pop_*        (direction, g): the exact unresolved (diffuse) and mean-map population mixtures per unit rest
//                     luminance (world-frame equirectangular).
//   spec_bb_lut       T: absolute blackbody luminance (cd m^-2) and chromaticity (the disk models).

uniform sampler3D spec_source_lut;
uniform sampler3D spec_pop_diffuse;
uniform sampler3D spec_pop_mean;
uniform sampler2D spec_bb_lut;
uniform vec2 spec_ln_t;          // ln T range of the source table
uniform float spec_a_max;        // A_V range [0, spec_a_max]
uniform vec2 spec_ln_g;          // ln g range of the source and population tables
uniform vec2 spec_ln_bb;         // ln T range of the blackbody table
uniform float spec_g_cap;        // > 0: frequency-cap experiment (g = min(g, cap)); 0: none
#ifdef SPEC_ATMOSPHERE
// LIGHT-01/02 (cosmic_engine/spectral_sky.py): the source table holds stellar atmospheres, spec_columns temperature
// columns for each of three luminosity classes side by side, then one column per composite galaxy population. Populations
// are linear: observed XYZ = sum_k a_k(direction) b_k(g), with a_k in mip-mapped cubes.
uniform int spec_columns;
uniform sampler2D sky_basis_tex;      // rows 0-11 the diffuse basis, 12-23 the mean map's; columns ln g (linear sRGB)
uniform samplerCube sky_diffuse_k0;
uniform samplerCube sky_diffuse_k1;
uniform samplerCube sky_diffuse_k2;
uniform samplerCube sky_mean_k0;
uniform samplerCube sky_mean_k1;
uniform samplerCube sky_mean_k2;
#endif
float spec_out_of_domain = 0.0;  // LIGHT-01/02: 1 when a lookup left its g range (carried by alpha, black_hole.frag)

float sky_spec_g = 1.0;          // the current sample's sky frequency ratio (set by black_hole.frag)

const mat3 SPEC_XYZ_TO_SRGB = mat3(3.2406, -0.9689, 0.0557,     // columns (GLSL is column-major)
                                   -1.5372, 1.8758, -0.2040,
                                   -0.4986, 0.0415, 1.0570);

vec3 spec_rgb(vec3 lnyxy) {
    float Y = exp(lnyxy.x);
    float y = max(lnyxy.z, 1e-6);
    return SPEC_XYZ_TO_SRGB * vec3(lnyxy.y / y * Y, Y, (1.0 - lnyxy.y - lnyxy.z) / y * Y);
}

float spec_axis(float v, vec2 range, int n) {
    // Texel-centre coordinate of v on a table axis of n nodes spanning range (clamped to the domain).
    float u = clamp((v - range.x) / (range.y - range.x), 0.0, 1.0);
    return (0.5 + u * float(n - 1)) / float(n);
}

float spec_g(float g) {
    return spec_g_cap > 0.0 ? min(g, spec_g_cap) : g;
}

vec3 spec_source(float teff, float av, float g) {
    ivec3 n = textureSize(spec_source_lut, 0);
    vec3 uvw = vec3(spec_axis(log(teff), spec_ln_t, n.x), spec_axis(av, vec2(0.0, spec_a_max), n.y),
                    spec_axis(log(spec_g(g)), spec_ln_g, n.z));
    return spec_rgb(texture(spec_source_lut, uvw).xyz);
}

vec2 spec_unpack(float code) {
    // T_eff and A_V packed by spectral_gpu.pack_t_a: q_A * 4096 + q_T (an exact integer in float32).
    float qa = floor(code / 4096.0 + 1e-4);
    float qt = code - 4096.0 * qa;
    return vec2(exp(spec_ln_t.x + qt / 4095.0 * (spec_ln_t.y - spec_ln_t.x)), qa / 4095.0 * spec_a_max);
}

vec3 spec_pop(sampler3D table, vec3 d, float g) {
    ivec3 n = textureSize(table, 0);
    float lon = atan(d.x, -d.z);
    float lat = asin(clamp(d.y, -1.0, 1.0));
    vec3 uvw = vec3(lon / 6.283185307179586 + 0.5, 0.5 - lat / 3.141592653589793, spec_axis(log(spec_g(g)), spec_ln_g, n.z));
    return spec_rgb(texture(table, uvw).xyz);
}

vec3 spec_blackbody(float t) {
    // Absolute blackbody surface luminance (cd m^-2) as linear sRGB.
    if (t <= 1.0) {
        return vec3(0.0);
    }
    int n = textureSize(spec_bb_lut, 0).x;
    return spec_rgb(texture(spec_bb_lut, vec2(spec_axis(log(t), spec_ln_bb, n), 0.5)).xyz);
}

float spec_luma(vec3 rgb) {
    return dot(rgb, vec3(0.2126, 0.7152, 0.0722));
}

void spec_check_g(float g) {
    float x = log(g);
    if (x < spec_ln_g.x || x > spec_ln_g.y) {
        spec_out_of_domain = 1.0;
    }
}

#ifdef SPEC_ATMOSPHERE
vec3 spec_column(float column, float av, float g) {
    // A continuous column of the class-aware source table (texel centres at integers).
    ivec3 n = textureSize(spec_source_lut, 0);
    return spec_rgb(texture(spec_source_lut, vec3((column + 0.5) / float(n.x), spec_axis(av, vec2(0.0, spec_a_max), n.y),
                                                  spec_axis(log(spec_g(g)), spec_ln_g, n.z))).xyz);
}

vec3 spec_record(float code, float g) {
    // q_A (10 bits) * 2^14 + class (2) * 2^12 + temperature column (12): spectral_sky.pack.
    float qa = floor(code / 16384.0);
    float rest = code - 16384.0 * qa;
    float cls = floor(rest / 4096.0);
    float qt = rest - 4096.0 * cls;
    return spec_column(cls * float(spec_columns) + qt / 4095.0 * float(spec_columns - 1), qa / 1023.0 * spec_a_max, g);
}

vec3 sky_population(vec4 a0, vec4 a1, vec4 a2, int row) {
    // sum_k a_k b_k(g). The basis rows (linear sRGB) are read here with hardware filtering along ln g: keeping them in an
    // array for the whole shader cost 60-75% of the frame in register pressure, the twelve fetches nothing measurable.
    ivec2 n = textureSize(sky_basis_tex, 0);
    float u = spec_axis(log(spec_g(sky_spec_g)), spec_ln_g, n.x);
    float dv = 1.0 / float(n.y);
    float v = (float(row) + 0.5) * dv;
    vec3 sum = a0.x * textureLod(sky_basis_tex, vec2(u, v), 0.0).rgb + a0.y * textureLod(sky_basis_tex, vec2(u, v + dv), 0.0).rgb
             + a0.z * textureLod(sky_basis_tex, vec2(u, v + 2.0 * dv), 0.0).rgb + a0.w * textureLod(sky_basis_tex, vec2(u, v + 3.0 * dv), 0.0).rgb;
    sum += a1.x * textureLod(sky_basis_tex, vec2(u, v + 4.0 * dv), 0.0).rgb + a1.y * textureLod(sky_basis_tex, vec2(u, v + 5.0 * dv), 0.0).rgb
         + a1.z * textureLod(sky_basis_tex, vec2(u, v + 6.0 * dv), 0.0).rgb + a1.w * textureLod(sky_basis_tex, vec2(u, v + 7.0 * dv), 0.0).rgb;
    return sum + a2.x * textureLod(sky_basis_tex, vec2(u, v + 8.0 * dv), 0.0).rgb + a2.y * textureLod(sky_basis_tex, vec2(u, v + 9.0 * dv), 0.0).rgb
         + a2.z * textureLod(sky_basis_tex, vec2(u, v + 10.0 * dv), 0.0).rgb + a2.w * textureLod(sky_basis_tex, vec2(u, v + 11.0 * dv), 0.0).rgb;
}
#endif
