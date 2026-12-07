// Write the F tracer into a square disk-plane texture centred on the black hole.
// Texel centres map to disk coordinates p = (uv - 0.5) * flow_extent. The field
// is evaluated a margin beyond both disk edges, so filtering at the rendered
// edges never mixes in an artificial zero.
uniform float flow_side;
uniform float flow_extent;
uniform float flow_margin;

void main() {
    vec2 uv = gl_FragCoord.xy / flow_side;
    vec2 p = (uv - 0.5) * flow_extent;
    float r = length(p);
    float value = 0.0;
    if (r > flow_radii.x - flow_margin && r < flow_radii.y + flow_margin) {
        value = flow_value(p);
    }
    fragment_color = vec4(value, 0.0, 0.0, 1.0);
}
