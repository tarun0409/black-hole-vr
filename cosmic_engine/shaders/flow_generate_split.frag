// DISK-01/08 C2: write the split field (broad tracer, intermittent emissivity) into a
// two-channel disk-plane texture, over the same domain as flow_generate.frag.
uniform float flow_side;
uniform float flow_extent;
uniform float flow_margin;

void main() {
    vec2 uv = gl_FragCoord.xy / flow_side;
    vec2 p = (uv - 0.5) * flow_extent;
    float r = length(p);
    vec2 value = vec2(0.0);
    if (r > flow_radii.x - flow_margin && r < flow_radii.y + flow_margin) {
        value = f2_split(p);
    }
    fragment_color = vec4(value, 0.0, 1.0);
}
