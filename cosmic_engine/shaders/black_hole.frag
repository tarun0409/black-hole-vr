uniform float elapsed_time;
uniform float exposure;
uniform float disk_luminosity;
uniform float disk_outer_radius;
uniform vec3 disk_normal;
uniform int lensing_mode;
uniform bool infalling;
uniform float observer_radius;
uniform bool render_hdr;

const vec3 center = vec3(0.0, 0.0, -24.0);
const float gravitational_radius = 0.8;
const float shadow_radius = 5.1961524;
const float inner_radius = 6.0;

vec3 disk_emission(vec2 point, float radius, float pixel_width) {
    // Trace the texture backward through a radius-dependent angular velocity.
    float angular_speed = 1.4 * pow(inner_radius / radius, 1.5);
    float phase = elapsed_time * angular_speed;
    float c = cos(phase);
    float s = sin(phase);
    vec2 advected = mat2(c, -s, s, c) * (point / radius);
    vec3 texture_point = vec3(advected * 5.0, (radius - inner_radius) * 1.3);
    float shear_width = pixel_width * (1.3 + 7.5 * phase / radius);
    float broad = mix(noise(texture_point), 0.5, smoothstep(0.3, 1.2, shear_width));
    float fine = mix(noise(texture_point * 3.4 + 11.0), 0.5, smoothstep(0.12, 0.42, shear_width));
    float plasma = 0.10 + 2.0 * pow(0.58 * broad + 0.42 * fine, 2.5);
    float filament = 0.77 + 0.23 * cos(9.5 * radius + 6.0 * broad);
    filament = mix(filament, 0.77, smoothstep(0.12, 0.45, pixel_width));

    // The profile peaks at x = 49/36, where its unscaled value is (36/49)^3 / 7.
    float x = radius / inner_radius;
    float flux = pow(1.0 / x, 3.0) * max(0.0, 1.0 - inversesqrt(x));
    flux /= 0.0566528;
    float temperature = pow(flux, 0.25);
    vec3 cool = vec3(0.95, 0.16, 0.025);
    vec3 warm = vec3(1.0, 0.45, 0.10);
    vec3 hot = vec3(0.91, 0.94, 1.0);
    vec3 spectrum = mix(cool, warm, smoothstep(0.40, 0.81, temperature));
    spectrum = mix(spectrum, hot, smoothstep(0.76, 1.02, temperature) * (0.6 + 0.4 * broad));
    return spectrum * (disk_luminosity * 4.0 * flux * plasma * filament);
}

vec3 black_hole_scene(vec3 origin, vec3 direction, float footprint) {
    // Local coordinates are in units of GM/c^2, with an ordinary straight ray.
    vec3 local = (origin - center) / gravitational_radius;
    float along = -dot(local, direction);
    float impact = length(local + along * direction);
    float shadow_width = max(0.001, footprint * along * 0.65);
    float shadow = 0.0;
    float shadow_hit = 1e20;
    if (dot(local, local) < shadow_radius * shadow_radius) {
        shadow = 1.0;
        shadow_hit = 0.0;
    } else if (along > 0.0) {
        shadow = 1.0 - smoothstep(shadow_radius - shadow_width, shadow_radius + shadow_width, impact);
        shadow_hit = along - sqrt(max(0.0, shadow_radius * shadow_radius - impact * impact));
    }

    vec3 background = vec3(0.0);
    if (shadow < 1.0) {
        background = sample_universe(origin, direction, footprint) * (1.0 - shadow);
    }

    float incidence = dot(direction, disk_normal);
    if (abs(incidence) < 1e-5) {
        return background;
    }
    float hit = -dot(local, disk_normal) / incidence;
    if (hit <= 0.0) {
        return background;
    }

    vec3 intersection = local + hit * direction;
    float radius = length(intersection);
    float pixel_width = min(0.8, footprint * hit / max(0.12, abs(incidence)));
    float inner_edge = smoothstep(inner_radius - pixel_width, inner_radius + pixel_width, radius);
    float outer_edge = 1.0 - smoothstep(disk_outer_radius - 1.8 - pixel_width,
                                        disk_outer_radius + pixel_width, radius);
    float disk_coverage = inner_edge * outer_edge;
    if (disk_coverage <= 0.0) {
        return background;
    }
    vec3 disk_x = normalize(cross(disk_normal, vec3(0.0, 1.0, 0.0)));
    vec3 disk_y = cross(disk_normal, disk_x);
    float visibility = hit < shadow_hit ? 1.0 : 1.0 - shadow;
    vec2 point = vec2(dot(intersection, disk_x), dot(intersection, disk_y));
    vec3 emission = disk_emission(point, radius, pixel_width);
    return mix(background, emission * visibility, disk_coverage);
}

vec3 shifted_light(vec3 light, float frequency_ratio) {
    // The input is an artistic RGB palette. Approximate the color shift and
    // apply the specific-intensity factor within a bounded preview range.
    float g = min(frequency_ratio, 4.0);
    float shift = clamp(log2(max(g, 0.01)), -2.0, 2.0);
    vec3 tint = exp2(vec3(-0.65, -0.15, 0.65) * shift);
    return light * tint * (g * g * g);
}

vec3 lensed_scene(vec3 origin, vec3 direction, float footprint) {
    vec3 local = (origin - center) / gravitational_radius;
    float radius = infalling ? observer_radius : length(local);
    if (!infalling && radius <= 2.0) {
        return vec3(0.0);
    }
    vec3 radial = infalling ? vec3(0.0, 0.0, 1.0) : local / radius;
    float cosine = dot(radial, direction);
    float energy = infalling ? infall_energy(radius, cosine) : 1.0;
    // Exterior emitters require positive Killing energy for the reversed ray.
    if (energy <= 0.0) {
        return vec3(0.0);
    }
    vec3 transverse = cross(cross(radial, direction), radial);
    float sine = length(transverse);
    if (sine < 1e-5) {
        if (cosine <= 0.0) {
            return vec3(0.0);
        }
        vec3 sky = sample_universe(origin, radial, footprint);
        return infalling ? shifted_light(sky, 1.0 / energy) : sky;
    }
    vec3 tangent = transverse / sine;
    vec2 state = infalling
        ? infall_initial_state(radius, cosine, sine) : orbit_initial_state(radius, cosine, sine);
    float angular_momentum = radius * sine;
    float angle = 0.0;
    vec2 plane = vec2(dot(disk_normal, radial), dot(disk_normal, tangent));
    // All plane crossings in this orbital plane are separated by half a turn.
    float crossing = length(plane) > 1e-6 ? mod(atan(-plane.x, plane.y), orbit_pi) : 1e20;
    if (crossing < 1e-5) {
        crossing += orbit_pi;
    }
    bool accurate = lensing_mode == 2;
    int step_limit = accurate ? 1152 : 224;
    vec3 light = vec3(0.0);
    float transmission = 1.0;
    vec3 disk_x = normalize(cross(disk_normal, vec3(0.0, 1.0, 0.0)));
    vec3 disk_y = cross(disk_normal, disk_x);

    for (int i = 0; i < step_limit; ++i) {
        float h = orbit_step_size(state, accurate);
        vec2 next = orbit_step(state, h, accurate);
        if (crossing <= angle + h) {
            float u = orbit_inverse_radius(state, next, h, (crossing - angle) / h, accurate);
            if (u > 0.0 && u < 0.2) {
                float disk_radius = 1.0 / u;
                float width = clamp(footprint * radius / max(0.22, length(plane)), 0.001, 0.6);
                float coverage = smoothstep(inner_radius - width, inner_radius + width, disk_radius);
                coverage *= 1.0 - smoothstep(disk_outer_radius - 1.8 - width,
                                             disk_outer_radius + width, disk_radius);
                if (coverage > 0.0) {
                    vec3 outward = orbit_direction(radial, tangent, crossing);
                    vec3 point = disk_radius * outward;
                    vec3 emitted = disk_emission(
                        vec2(dot(point, disk_x), dot(point, disk_y)), disk_radius, width);
                    if (infalling) {
                        vec3 ray_tangent = orbit_direction(tangent, -radial, crossing);
                        vec3 disk_velocity = normalize(cross(disk_normal, outward));
                        float speed = inversesqrt(disk_radius - 2.0);
                        float gamma = inversesqrt(1.0 - speed * speed);
                        float emitted_frequency = gamma * (
                            energy * inversesqrt(1.0 - 2.0 / disk_radius)
                            + speed * angular_momentum / disk_radius * dot(ray_tangent, disk_velocity));
                        emitted = shifted_light(emitted, 1.0 / max(emitted_frequency, 1e-6));
                    }
                    light += transmission * coverage * emitted;
                    transmission *= 1.0 - coverage;
                    if (transmission < 0.001) {
                        return light;
                    }
                }
            }
            crossing += orbit_pi;
        }
        if (next.x <= 0.0) {
            float escape_angle = angle + h * state.x / (state.x - next.x);
            vec3 sky = normalize(orbit_direction(radial, tangent, escape_angle));
            vec3 background = sample_universe(origin, sky, footprint);
            return light + transmission * (infalling ? shifted_light(background, 1.0 / energy) : background);
        }
        // An outward past-directed ray from the interior can cross into the exterior.
        if (next.x >= 0.5 && next.y >= 0.0) {
            break;
        }
        angle += h;
        state = next;
    }
    return light;
}

void main() {
    vec3 direction = scene_ray();
    float footprint = max(length(dFdx(direction)), length(dFdy(direction)));
    vec3 origin = infalling ? center + vec3(0.0, 0.0, observer_radius * gravitational_radius) : camera_position;
    vec3 light = lensing_mode == 0
        ? black_hole_scene(camera_position, direction, footprint)
        : lensed_scene(origin, direction, footprint);
    vec3 exposed = exposure * light;
    fragment_color = render_hdr ? vec4(min(exposed, vec3(60000.0)), 1.0) : display_color(exposed);
}
