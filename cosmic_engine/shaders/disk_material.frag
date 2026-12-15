#version 330 core
// LIGHT-01/03 (disk_material.py): each texel's visible response at four reference temperatures, to be filtered as radiance.
uniform sampler2D field;
uniform sampler2D response_lut;  // ln f_k over ln(x f^4), nodes at the texel centres
uniform vec2 tracer_stats;
uniform vec2 split_norm;
uniform float sigma;             // sigma times the flux exponent
uniform float share;
uniform int model;               // 1 emissivity, 2 local flux, 3 local flux with a colour correction
uniform float power;
uniform float limit;             // X of q = m^p / (1 + m^p / X); 0: none
uniform vec4 mean_flux;          // <q>(r): cubic in (r - 12) / 6
uniform vec2 radii;
uniform float side;
uniform float extent;
uniform float fcol;              // D3: > 0 constant, < 0 f_col(T) of Done et al. 2012
uniform float t_peak;
uniform float tprof[64];
uniform vec2 profile_r;
uniform vec2 ln_q;
out vec4 response;

float colour_correction(float t) {
    if (fcol > 0.0) return fcol;
    float hot = pow(8.355e8 / max(t, 1.0), 1.0 / 9.0);
    return t < 3.0e4 ? 1.0 : (t < 1.0e5 ? min(pow(t / 3.0e4, 0.82), hot) : hot);
}

void main() {
    vec2 s = texelFetch(field, ivec2(gl_FragCoord.xy), 0).rg;
    float m = max((1.0 - share) * exp(sigma * (s.r - tracer_stats.x) / tracer_stats.y) / split_norm.x + share * max(s.g, 0.0) / split_norm.y, 1e-6);
    float r = clamp(length((gl_FragCoord.xy / side - 0.5) * extent), radii.x, radii.y);
    float q = pow(m, power);
    if (limit > 0.0) q /= 1.0 + q / limit;
#ifdef DOMAIN_PROFILE
    float a = (r - DOMAIN_PROFILE.x) / DOMAIN_PROFILE.y;   // JOURNEY-01/01 outer domain
#else
    float a = (r - 12.0) / 6.0;
#endif
    float x = q / (mean_flux.x + a * (mean_flux.y + a * (mean_flux.z + a * mean_flux.w)));
    if (model == 1) {
        response = vec4(min(x, 6.0e4));
        return;
    }
    float f4 = 1.0;
    if (model == 3) {
        float u = clamp((r - profile_r.x) / (profile_r.y - profile_r.x), 0.0, 1.0) * 63.0;
        int i = int(min(floor(u), 62.0));
        float f = colour_correction(t_peak * mix(tprof[i], tprof[i + 1], u - float(i)) * pow(x, 0.25));
        f4 = f * f * f * f;
    }
    float n = float(textureSize(response_lut, 0).x);
    float v = clamp((log(x * f4) - ln_q.x) / (ln_q.y - ln_q.x), 0.0, 1.0);
    response = min(exp(textureLod(response_lut, vec2((v * (n - 1.0) + 0.5) / n, 0.5), 0.0)) / f4, vec4(6.0e4));
}
