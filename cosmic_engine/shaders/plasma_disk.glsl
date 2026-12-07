uniform float plasma_aspect_ratio;
uniform float plasma_turbulence;
uniform float plasma_density_slope;
uniform float plasma_temperature;
uniform float plasma_temperature_slope;
uniform float plasma_optical_depth;

// Finite correlation time for the procedural field, in artistic preview seconds.
const float turnover = 3.8;
const float disk_support_heights = 2.5;

float plasma_angular_speed(float radius, float inner_edge) {
    return 1.4 * pow(inner_edge / radius, 1.5);
}

vec2 rotate_disk(vec2 v, float phi) {
    float c = cos(phi);
    float s = sin(phi);
    return vec2(c * v.x - s * v.y, s * v.x + c * v.y);
}

float resolved_noise(vec3 coordinate, float footprint) {
    float weight = 1.0 - smoothstep(0.24, 0.8, footprint);
    if (weight <= 0.0) {
        return 0.5;
    }
    return mix(0.5, noise(coordinate), weight);
}

vec3 advected_plasma(vec2 radial_direction, float log_radius, float age, float epoch,
                    float time, float omega, float footprint) {
    // A mean orbit carries replacement fields while their local rates shear them.
    const float mean_omega = 0.65;
    float phase = mean_omega * time + (omega - mean_omega) * age;
    vec2 advected = rotate_disk(radial_direction, -phase);
    float angular_blur = footprint * (1.0 + 1.5 * omega * age);

    // Twisting a continuous periodic field with log radius makes irregular
    // trailing structures without imposing an identical arm at every azimuth.
    vec2 spiral = rotate_disk(advected, 2.5 * log_radius);
    float large = resolved_noise(vec3(spiral * 2.6, log_radius * 5.0 + 13.0 * epoch),
                                 max(8.0 * footprint, 2.6 * angular_blur));
    float warp = (large - 0.5) * plasma_turbulence;
    vec2 filament = rotate_disk(advected, 1.5 * log_radius + 0.36 * warp);
    float medium = resolved_noise(vec3(filament * 7.0, log_radius * 21.0 + 0.8 * warp + 31.0 * epoch),
                                  max(25.0 * footprint, 7.0 * angular_blur));
    float fine = resolved_noise(vec3(filament * 26.0, log_radius * 74.0 + 1.5 * warp + 47.0 * epoch),
                                max(80.0 * footprint, 26.0 * angular_blur));
    return vec3(large, medium, fine);
}

vec3 plasma_texture(vec2 point, float radius, float pixel_width, float time, float inner_edge) {
    // Overlap deterministic advected patches rather than resetting a texture per frame.
    float omega = plasma_angular_speed(radius, inner_edge);
    float epoch = floor(time / turnover);
    float age = time - epoch * turnover;
    float blend = smoothstep(0.0, turnover, age);
    float footprint = pixel_width / radius;
    float log_radius = log(radius / inner_edge);
    vec2 radial_direction = point / radius;
    vec3 previous = advected_plasma(radial_direction, log_radius, age + turnover,
                                    epoch - 1.0, time, omega, footprint);
    vec3 current = advected_plasma(radial_direction, log_radius, age,
                                   epoch, time, omega, footprint);
    return mix(previous, current, blend);
}

vec3 plasma_bands(float temperature) {
    // Sample representative visible bands and normalize them to a neutral 6500 K source.
    // This is an RGB color proxy, not a spectrum integrated against sensor primaries.
    vec3 wavelength_nm = vec3(610.0, 545.0, 460.0);
    vec3 exponent_scale = 1.4387769e7 / wavelength_nm;
    vec3 white = exp(exponent_scale / 6500.0) - 1.0;
    return white / (exp(min(exponent_scale / max(1600.0, temperature), vec3(24.0))) - 1.0);
}

const vec3 plasma_luma = vec3(0.2126, 0.7152, 0.0722);

#if DISK_EXPERIMENT == 5
vec3 plasma_shifted_cell(vec3 rest_light, float temperature, float ratio) {
    float flux = dot(rest_light, plasma_luma);
    float rest_luminance = dot(plasma_bands(temperature), plasma_luma);
    // Invariant specific intensity: g^3 B_(nu/g)(T) = B_nu(g T).
    vec3 observed = flux * plasma_bands(min(ratio, 4.0) * temperature) / rest_luminance;
#ifdef GOLD_DISK_COLOR
    vec3 graded = observed * vec3(1.12, 0.99, 0.81);
    return graded * (dot(observed, plasma_luma) / max(1e-12, dot(graded, plasma_luma)));
#else
    return observed;
#endif
}
#endif

#ifdef DISK_DIAGNOSTICS
vec4 diagnostic_material = vec4(0.0);
vec4 diagnostic_transfer = vec4(0.0);
float diagnostic_weight = 0.0;
vec4 diagnostic_midplane = vec4(0.0);
bool diagnostic_slice = false;
bool diagnostic_stopped = false;
#endif

#if DISK_EXPERIMENT == 5
float cell_temperature = 0.0;
#endif

// One isothermal gray cell. Return its premultiplied emission and opacity.
vec4 plasma_sample(vec2 point, float height, float path_length, float pixel_width,
                   float time, float inner_edge, float outer_edge, float luminosity) {
    float radius = length(point);
    if (radius < inner_edge || radius >= outer_edge || path_length <= 0.0) {
        return vec4(0.0);
    }
    float scale_height = plasma_aspect_ratio * radius;
    float z = abs(height) / scale_height;
    if (z >= disk_support_heights) {
        return vec4(0.0);
    }
    float reference_radius = (49.0 / 36.0) * inner_edge;
    float inner_taper = smoothstep(inner_edge, inner_edge + 0.28, radius);
    float outer_taper = 1.0 - smoothstep(outer_edge - 1.3, outer_edge, radius);
#if DISK_EXPERIMENT == 6
    float taper_coordinate = max(0.0, (radius - inner_edge) / (outer_edge - inner_edge));
    outer_taper *= exp(-3.0 * pow(taper_coordinate, 3.0));
#endif
    float vertical = exp(-0.5 * z * z) * (1.0 - smoothstep(2.05, disk_support_heights, z));

    vec3 structure = vec3(0.5);
    if (plasma_turbulence > 0.0) {
        structure = plasma_texture(point, radius, pixel_width, time, inner_edge);
    }
    // Density controls optical depth. Local dissipation, with a weaker
    // correlation to density, controls temperature and the source function.
    float density_contrast = dot(structure - 0.5, vec3(2.35, 1.15, 0.32));
    float column = pow(reference_radius / radius, plasma_density_slope)
        * inner_taper * outer_taper * exp(plasma_turbulence * density_contrast);
    float depth = plasma_optical_depth * column * vertical * path_length
        / (2.5066283 * scale_height);
    float opacity = 1.0 - exp(-min(depth, 32.0));

    float x = radius / inner_edge;
    float flux = pow(1.0 / x, 3.0) * max(0.0, 1.0 - inversesqrt(x)) / 0.0566528;
    flux *= pow(reference_radius / radius, 4.0 * (plasma_temperature_slope - 0.75));
    float ridge = 1.0 - smoothstep(0.035, 0.24, abs(structure.y - 0.58));
    float hotspot = smoothstep(0.59, 0.85, 0.72 * structure.y + 0.28 * structure.z);
    float heat = 0.54 * (structure.x - 0.5) + 0.67 * (ridge - 0.5)
        + 0.52 * (structure.z - 0.5) + 0.95 * (hotspot - 0.10);
    flux *= exp(plasma_turbulence * heat);
    float temperature = plasma_temperature * pow(max(1e-6, flux), 0.25);
    vec3 bands = plasma_bands(temperature);
    vec3 source = bands / dot(bands, plasma_luma) * (1.65 * flux * luminosity);
#if DISK_EXPERIMENT == 5
    cell_temperature = temperature;
#endif
#ifdef DISK_DIAGNOSTICS
    float density = column * vertical / (2.5066283 * scale_height);
    vec4 material_state = vec4(density, temperature, dot(source, plasma_luma),
                               plasma_optical_depth * density * dot(source, plasma_luma));
    if (diagnostic_slice) {
        diagnostic_midplane = material_state;
    } else {
        diagnostic_material += path_length * material_state;
        diagnostic_weight += path_length;
        diagnostic_transfer.x += depth;
    }
#endif
    return vec4(source * opacity, opacity);
}
