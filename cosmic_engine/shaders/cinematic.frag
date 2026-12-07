#version 330 core

uniform sampler2D scene_color;
uniform sampler2D bloom_color;
uniform vec2 resolution;
uniform float bloom_strength;
out vec4 fragment_color;

vec3 to_srgb(vec3 linear_color) {
    return mix(12.92 * linear_color, 1.055 * pow(linear_color, vec3(1.0 / 2.4)) - 0.055,
               step(vec3(0.0031308), linear_color));
}

// Compress the peak channel and gently desaturate the brightest highlights.
vec3 tone_map(vec3 color) {
    float peak = max(color.r, max(color.g, color.b));
    const float knee = 0.37;
    float shoulder = max(0.0, peak - knee);
    float mapped = min(peak, knee) + shoulder / (1.0 + shoulder / (1.0 - knee));
    color *= mapped / max(peak, 1e-6);
    return mix(color, vec3(mapped), 0.20 * smoothstep(0.6, 0.98, mapped));
}

void main() {
    vec2 uv = gl_FragCoord.xy / resolution;
    vec3 linear_color = texture(scene_color, uv).rgb + bloom_strength * texture(bloom_color, uv).rgb;
    float luminance = dot(linear_color, vec3(0.2126, 0.7152, 0.0722));
    vec3 grade = mix(vec3(0.88, 0.96, 1.08), vec3(1.035, 1.01, 0.96), smoothstep(0.015, 0.55, luminance));
    fragment_color = vec4(to_srgb(tone_map(linear_color * grade * 0.82)), 1.0);
}
