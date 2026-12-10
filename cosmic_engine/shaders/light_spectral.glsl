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
