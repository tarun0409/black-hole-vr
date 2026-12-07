#version 330 core

uniform sampler2D scene_color;
uniform sampler2D bloom_color;
uniform vec2 resolution;
uniform float bloom_strength;
uniform int tone_curve;  // 0 accepted Phase 5 curve; 1 DISK-01/05 log-linear highlight experiment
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

// Experimental display curve: identity below a lower knee, then a near-constant
// slope in log luminance across the highlights, with a smooth roll to 1. The
// same total highlight range is spread evenly instead of concentrated at the knee.
vec3 tone_map_log_linear(vec3 color) {
    float peak = max(color.r, max(color.g, color.b));
    const float knee = 0.20;
    const float slope = 0.42;      // d log(mapped) / d log(peak) above the knee
    float mapped = peak;
    if (peak > knee) {
        float u = log(peak / knee);
        float limit = log(1.0 / knee);
        // Blend from slope 1 at the knee to the log-linear slope, then soft-clip at 1.
        float v = slope * u + (1.0 - slope) * (1.0 - exp(-u / (1.0 - slope))) * (1.0 - slope);
        mapped = knee * exp(limit * tanh(v / limit));
    }
    color *= mapped / max(peak, 1e-6);
    return mix(color, vec3(mapped), 0.20 * smoothstep(0.6, 0.98, mapped));
}

// DISK-01/06. Keep a linear toe, reserve display range over the measured
// range of disk radiances, then join a bounded tail with the same derivative.
float wide_shoulder(float x) {
    const float knee = 0.12, width = 0.23, join_x = 4.0;
    float shoulder = knee + width * log(1.0 + max(0.0, min(x, join_x) - knee) / width);
    if (x <= join_x) return min(x, shoulder);
    float slope = width / (width + join_x - knee);
    float tail = (x - join_x) * slope;
    return shoulder + tail / (1.0 + tail / (1.0 - shoulder));
}

vec3 photographic(vec3 color) {
    float y = dot(color, vec3(0.2126, 0.7152, 0.0722));
    float mapped = y / (1.0 + y);
    vec3 chroma = color / (1.0 + y) - mapped;
    float high = max(chroma.r, max(chroma.g, chroma.b));
    return mapped + chroma * min(1.0, (1.0 - mapped) / max(high, 1e-8));
}

void main() {
    vec2 uv = gl_FragCoord.xy / resolution;
    vec3 linear_color = texture(scene_color, uv).rgb + bloom_strength * texture(bloom_color, uv).rgb;
    float luminance = dot(linear_color, vec3(0.2126, 0.7152, 0.0722));
    vec3 grade = mix(vec3(0.88, 0.96, 1.08), vec3(1.035, 1.01, 0.96), smoothstep(0.015, 0.55, luminance));
    vec3 graded = linear_color * grade * 0.82;
    vec3 output_color;
    if (tone_curve == 2) {
        float peak = max(graded.r, max(graded.g, graded.b));
        float m = wide_shoulder(peak);
        output_color = mix(graded * (m / max(peak, 1e-6)), vec3(m), 0.20 * smoothstep(0.6, 0.98, m));
    } else if (tone_curve == 3) {
        output_color = photographic(graded);
    } else {
        output_color = tone_curve == 1 ? tone_map_log_linear(graded) : tone_map(graded);
    }
    fragment_color = vec4(to_srgb(output_color), 1.0);
}
