#version 330 core

uniform vec2 resolution;
uniform float elapsed_time;
out vec4 fragment_color;

void main() {
    vec2 pixel = (2.0 * gl_FragCoord.xy - resolution) / resolution.y;
    vec2 center = 0.3 * vec2(cos(elapsed_time), sin(elapsed_time));
    float radius = length(pixel - center);
    float wave = 0.5 + 0.5 * cos(24.0 * radius - 4.0 * elapsed_time);
    float glow = exp(-1.8 * radius) * (0.25 + 0.75 * wave);
    vec3 background = vec3(0.015, 0.023, 0.055);
    vec3 light = mix(vec3(0.13, 0.78, 0.92), vec3(0.64, 0.29, 0.93), wave);
    fragment_color = vec4(background + glow * light, 1.0);
}
