void main() {
    vec3 direction = scene_ray();
    float footprint = max(length(dFdx(direction)), length(dFdy(direction)));
    fragment_color = display_color(sample_universe(camera_position, direction, footprint));
}
