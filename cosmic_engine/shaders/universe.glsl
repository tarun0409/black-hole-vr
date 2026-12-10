uniform vec2 resolution;
uniform float tan_half_fov;
uniform vec3 camera_right;
uniform vec3 camera_up;
uniform vec3 camera_forward;
uniform vec3 camera_position;
uniform uint star_seed;
uniform bool equirectangular;
uniform vec2 pixel_offset;   // DISK-01/10: sub-pixel sample position (pixels); zero by default
out vec4 fragment_color;

uint hash(uint value) {
    value ^= value >> 16u;
    value *= 0x7feb352du;
    value ^= value >> 15u;
    value *= 0x846ca68bu;
    return value ^ (value >> 16u);
}

float random(uint value) {
    return float(hash(value) >> 8u) / 16777216.0;
}

uint cell_id(ivec3 cell, uint seed) {
    return hash(uint(cell.x) ^ seed)
        ^ hash(uint(cell.y) + 0x9e3779b9u)
        ^ hash(uint(cell.z) + 0x85ebca6bu);
}

float noise(vec3 point) {
    ivec3 cell = ivec3(floor(point));
    vec3 f = fract(point);
    f = f * f * (3.0 - 2.0 * f);
    float a = mix(random(cell_id(cell, 0u)), random(cell_id(cell + ivec3(1, 0, 0), 0u)), f.x);
    float b = mix(random(cell_id(cell + ivec3(0, 1, 0), 0u)), random(cell_id(cell + ivec3(1, 1, 0), 0u)), f.x);
    float c = mix(random(cell_id(cell + ivec3(0, 0, 1), 0u)), random(cell_id(cell + ivec3(1, 0, 1), 0u)), f.x);
    float d = mix(random(cell_id(cell + ivec3(0, 1, 1), 0u)), random(cell_id(cell + ivec3(1, 1, 1), 0u)), f.x);
    return mix(mix(a, b, f.y), mix(c, d, f.y), f.z);
}

// Ray generation can change independently of the world-space scene.
vec3 perspective_ray() {
    vec2 plane = (2.0 * (gl_FragCoord.xy + pixel_offset) - resolution) / resolution.y * tan_half_fov;
    return normalize(camera_forward + plane.x * camera_right + plane.y * camera_up);
}

vec3 scene_ray() {
    if (!equirectangular) {
        return perspective_ray();
    }
    const float pi = 3.141592653589793;
    vec2 angle = ((gl_FragCoord.xy + pixel_offset) / resolution - 0.5) * vec2(2.0 * pi, pi);
    float equator = cos(angle.y);
    return normalize(
        sin(angle.x) * equator * camera_right
        + sin(angle.y) * camera_up
        + cos(angle.x) * equator * camera_forward
    );
}

vec3 stars(vec3 direction, float footprint, float scale, uint seed) {
    vec3 sample_point = direction * scale;
    uint id = cell_id(ivec3(floor(sample_point)), seed);
    vec3 jitter = (vec3(random(id), random(id + 1u), random(id + 2u)) - 0.5) * 0.30;
    vec3 offset = fract(sample_point) - 0.5 - jitter;
    float radial = dot(offset, direction);
    vec3 tangent = offset - radial * direction;
    float brightness = pow(random(id + 3u), 6.0);
    float width = mix(0.018, 0.065, brightness);
    float filter_width = max(width, footprint * scale * 0.62);
    float core = exp(-dot(tangent, tangent) / (2.0 * filter_width * filter_width));
    // The star reaches zero before the cell boundary, including at low resolutions.
    float support = 1.0 - smoothstep(0.20, 0.34, length(offset));
    float energy = pow(width / filter_width, 2.0);
    float temperature = random(id + 4u);
    vec3 color = mix(vec3(1.0, 0.67, 0.43), vec3(0.57, 0.75, 1.0), temperature);
    color = mix(color, vec3(1.0, 0.95, 0.89), 0.45);
    return color * core * support * energy * mix(0.035, 1.7, brightness);
}

vec3 galaxy(vec3 ray, vec3 center, float scale, float flattening, vec3 tint) {
    vec3 across = normalize(cross(vec3(0.0, 1.0, 0.0), center));
    vec3 up = cross(center, across);
    vec2 disk = vec2(dot(ray, across), dot(ray, up) / flattening) / scale;
    float radius = length(disk);
    if (dot(ray, center) <= 0.0 || radius >= 4.0) {
        return vec3(0.0);
    }
    float angle = atan(disk.y, disk.x + 1e-6);
    float arms = pow(0.5 + 0.5 * cos(2.0 * angle + 4.0 * log(0.35 + radius)), 4.0);
    float core = exp(-6.0 * radius * radius);
    float envelope = 1.0 - smoothstep(2.5, 4.0, radius);
    return tint * envelope * (0.13 * core + exp(-1.65 * radius) * (0.012 + 0.032 * arms));
}

vec3 dust_cloud(vec3 origin, vec3 ray, vec3 center, float radius, vec3 tint) {
    vec3 relative = center - origin;
    float along = dot(relative, ray);
    vec3 closest = origin + max(0.0, along) * ray;
    vec3 local = (closest - center) / radius;
    float distance_squared = dot(local, local);
    if (distance_squared >= 9.0) {
        return vec3(0.0);
    }
    float density = exp(-distance_squared * 1.8) * (1.0 - smoothstep(6.0, 9.0, distance_squared));
    float front = smoothstep(-radius, radius, along);
    float structure = 0.65 * noise(3.0 * local) + 0.35 * noise(9.0 * local);
    return tint * density * front * structure;
}

vec3 sample_universe(vec3 origin, vec3 direction, float footprint) {
#ifdef SKY_CATALOGUE
    // SKY-01: the population-model sky (sky_catalogue.glsl), a celestial sphere at infinity.
    return sky_universe(direction, footprint);
#else
    vec3 band_normal = normalize(vec3(0.28, 0.92, 0.18));
    float latitude = abs(dot(direction, band_normal));
    float band = exp(-latitude * latitude * 42.0);
    float mottling = noise(direction * 12.0) * noise(direction * 36.0);
    vec3 light = vec3(0.00025, 0.00035, 0.00065);
    light += vec3(0.012, 0.010, 0.014) * band * mottling;
    light += stars(direction, footprint, 74.0, star_seed);
    light += stars(direction, footprint, 145.0, star_seed ^ 0x51ed270bu) * (0.16 + 0.24 * band);
    light += galaxy(direction, normalize(vec3(-0.24, 0.15, -1.0)), 0.022, 0.53, vec3(0.83, 0.77, 1.0));
    light += galaxy(direction, normalize(vec3(0.47, -0.21, -1.0)), 0.012, 0.33, vec3(1.0, 0.72, 0.51));
    light += galaxy(direction, normalize(vec3(0.5, 0.35, 1.0)), 0.018, 0.65, vec3(0.64, 0.80, 1.0));
    light += dust_cloud(origin, direction, vec3(7.0, -3.0, -15.0), 6.0, vec3(0.012, 0.008, 0.006));
    light += dust_cloud(origin, direction, vec3(-9.0, -4.0, -25.0), 11.0, vec3(0.007, 0.008, 0.015));
    light += dust_cloud(origin, direction, vec3(-6.0, 2.0, 14.0), 6.0, vec3(0.011, 0.006, 0.008));
    return light;
#endif
}

vec4 display_color(vec3 linear_color) {
    vec3 mapped = linear_color / (1.0 + linear_color);
    return vec4(pow(mapped, vec3(1.0 / 2.2)), 1.0);
}
