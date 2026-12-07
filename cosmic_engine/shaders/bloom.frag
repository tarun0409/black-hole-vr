#version 330 core

uniform sampler2D source;
uniform vec2 target_size;
uniform vec2 direction;
uniform bool prefilter;
uniform bool panorama;
out vec4 fragment_color;

vec3 sample_light(vec2 uv) {
    if (panorama) {
        // Across a pole, continue along the same meridian at the opposite longitude.
        if (uv.y < 0.0) {
            uv = vec2(uv.x + 0.5, -uv.y);
        } else if (uv.y > 1.0) {
            uv = vec2(uv.x + 0.5, 2.0 - uv.y);
        }
    }
    vec3 color = texture(source, uv).rgb;
    if (prefilter) {
        float peak = max(color.r, max(color.g, color.b));
        color *= smoothstep(0.7, 1.5, peak);
    }
    return color;
}

void main() {
    vec2 uv = gl_FragCoord.xy / target_size;
    vec2 offset = direction;
    if (panorama) {
        float latitude = (uv.y - 0.5) * 3.14159265359;
        offset.x /= max(0.15, cos(latitude));
    }
    vec3 light = sample_light(uv) * 0.227027;
    light += (sample_light(uv + 1.384615 * offset) + sample_light(uv - 1.384615 * offset)) * 0.316216;
    light += (sample_light(uv + 3.230769 * offset) + sample_light(uv - 3.230769 * offset)) * 0.070270;
    fragment_color = vec4(light, 1.0);
}
