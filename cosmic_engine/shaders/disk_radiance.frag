#version 330 core
// LIGHT-01/02: each texel's visible response at four reference temperatures (disk_radiance.py), to be filtered as radiance.
uniform sampler2D field;
uniform sampler2D response_lut;  // f_k over ln x, nodes at the texel centres
uniform vec2 tracer_stats;
uniform vec2 split_norm;
uniform float sigma;             // sigma times the flux exponent
uniform float share;
uniform float power;
uniform float norm;              // 1 / <m^p> at full detail
uniform vec2 ln_x;
out vec4 response;
void main() {
    vec2 s = texelFetch(field, ivec2(gl_FragCoord.xy), 0).rg;
    float m = (1.0 - share) * exp(sigma * (s.r - tracer_stats.x) / tracer_stats.y) / split_norm.x + share * max(s.g, 0.0) / split_norm.y;
    float u = clamp((power * log(max(m, 1e-6)) + log(norm) - ln_x.x) / (ln_x.y - ln_x.x), 0.0, 1.0);
    float n = float(textureSize(response_lut, 0).x);
    response = min(textureLod(response_lut, vec2((u * (n - 1.0) + 0.5) / n, 0.5), 0.0), vec4(6.0e4));
}
