uniform float elapsed_time;
uniform float exposure;
uniform float disk_luminosity;
uniform float disk_outer_radius;
// JOURNEY-01/01: the disk's coverage radius and outer ramp (the extended disk redefines both; see disk_domains.py)
#ifndef DISK_COVER_OUTER
#define DISK_COVER_OUTER disk_outer_radius
#endif
#ifndef DISK_OUTER_RAMP
#define DISK_OUTER_RAMP 1.8
#endif
uniform vec3 disk_normal;
uniform int lensing_mode;
uniform bool infalling;
uniform float observer_radius;
uniform float footprint_scale;  // DISK-01/10: sub-pixel footprint for spatial supersampling; 1 by default
uniform bool render_hdr;
uniform float scene_scale;      // LIGHT-01/01: scene-linear scale before the render target (reversed in accumulation); 1
#ifdef SPECTRAL_DISK
// LIGHT-01/01 disk emission models (experimental): 1 D1 blackbody at the radial profile with the material field as an
// emissivity; 2 D2 blackbody whose temperature carries the field as local flux (T ~ F^1/4); 3 D3 D2 colour-corrected
// (I = f^-4 B(f T)). disk_spec_scale maps luminance (cd m^-2) to scene units (one constant per configuration).
uniform int disk_spec_model;
uniform float disk_spec_t_peak;     // K, the profile's maximum effective temperature
uniform float disk_spec_fcol;
uniform float disk_spec_scale;
uniform float disk_spec_tprof[64];  // T / T_max on [disk_spec_r.x, disk_spec_r.y] (Page-Thorne)
uniform vec2 disk_spec_r;
// Diagnostic decomposition (section 17), exterior observers only: g = D_obs G_grav D_em with static observers at both
// ends as the control frames: G_grav = sqrt(1 - 2/r_e) / sqrt(1 - 2/r_o), D_obs = sqrt(1 - 2/r_o) / E (the observer's
// motion), D_em = (E / sqrt(1 - 2/r_e)) / (-p.u_em) (the emitter's motion). 0: the full g; 1: g = 1 (geometry only);
// 2: G_grav; 3: D_em; 4: D_obs; 5: G_grav D_em (as a static observer at r_o would see).
uniform int disk_g_mode;
// LIGHT-01/02 thermal material options (defaults reproduce D2 / D3):
uniform float disk_spec_power;      // p: local flux F = F(r) m^p / <m^p> (1: D09's own amplitude)
uniform float disk_spec_norm[12];   // 1 / <m^p> over the annulus at each mip level of the field (energy conserved at any scale)
uniform bool disk_part_g;           // LIGHT-01/02: g per footprint part, g(r) = sqrt(1 - 3/r) / (E - L_z r^-3/2) at fixed E, L_z
uniform bool disk_spec_limb;        // electron-scattering limb law I(mu) / I_mean = (1 + 2.06 mu) / 2.373 (flux-normalised)
#ifdef DISK_RADIANCE_FILTER
// LIGHT-01/02 (disk_radiance.py): the material's visible response at four reference temperatures, filtered as radiance.
uniform sampler2D disk_radiance_map;
#if DISK_RADIANCE_FILTER == 2
// LIGHT-01/03 (disk_material.py): the colour from the filtered spectrum's own slope.
uniform sampler2D disk_radiance_slope;     // r: slope d ln Y / d ln T over 1/T; g: 1/T over the slope
uniform vec3 disk_radiance_axes;           // largest 1/T; slope range
uniform vec4 disk_radiance_nodes;          // s(T_k), s(T) = 1 / (1 + T / disk_radiance_t)
uniform float disk_radiance_t;
float disk_slope_fetch(float u, int channel) {
    float size = float(textureSize(disk_radiance_slope, 0).x);
    return textureLod(disk_radiance_slope, vec2((clamp(u, 0.0, 1.0) * (size - 1.0) + 0.5) / size, 0.5), 0.0)[channel];
}
vec3 disk_radiance(vec4 f, float t) {
    // Absolute emission (cd m^-2, linear sRGB) of the filtered material whose unmodulated observed temperature is t.
    const vec3 luma = vec3(0.2126, 0.7152, 0.0722);
    if (t < 600.0) return vec3(0.0);
    vec4 n = disk_radiance_nodes;
    float s = 1.0 / (1.0 + t / disk_radiance_t);
    vec4 d = vec4(s) - n;
    vec4 k = 1.0 / vec4((n.x - n.y) * (n.x - n.z) * (n.x - n.w), (n.y - n.x) * (n.y - n.z) * (n.y - n.w),
                        (n.z - n.x) * (n.z - n.y) * (n.z - n.w), (n.w - n.x) * (n.w - n.y) * (n.w - n.z));
    vec4 w = k * vec4(d.y * d.z * d.w, d.x * d.z * d.w, d.x * d.y * d.w, d.x * d.y * d.z);
    vec4 dw = k * vec4(d.y * d.z + d.y * d.w + d.z * d.w, d.x * d.z + d.x * d.w + d.z * d.w,
                       d.x * d.y + d.x * d.w + d.y * d.w, d.x * d.y + d.x * d.z + d.y * d.z);
    vec4 lf = log(max(f, vec4(6.0e-8)));
    float y = exp(dot(w, lf)) * dot(spec_blackbody(t), luma);
    float slope = disk_slope_fetch(1.0 / (t * disk_radiance_axes.x), 0) - s * (1.0 - s) * dot(dw, lf);
    float inverse = disk_slope_fetch((slope - disk_radiance_axes.y) / (disk_radiance_axes.z - disk_radiance_axes.y), 1);
    vec3 colour = spec_blackbody(1.0 / max(inverse, 1.0e-8));
    return colour * (y / max(dot(colour, luma), 1e-30));
}
#else
uniform sampler2D disk_radiance_inverse;   // ln T over ln luminance
uniform vec2 disk_radiance_ln_y;
uniform vec4 disk_radiance_nodes;          // s(T_k), s(T) = 1 / (1 + T / disk_radiance_t)
uniform float disk_radiance_t;
vec3 disk_radiance(vec4 f, float t) {
    // Absolute emission (cd m^-2, linear sRGB) of the filtered material whose unmodulated observed temperature is t.
    const vec3 luma = vec3(0.2126, 0.7152, 0.0722);
    if (t < 300.0) return vec3(0.0);
    vec4 n = disk_radiance_nodes;
    vec4 d = vec4(1.0 / (1.0 + t / disk_radiance_t)) - n;
    vec4 w = vec4(d.y * d.z * d.w / ((n.x - n.y) * (n.x - n.z) * (n.x - n.w)), d.x * d.z * d.w / ((n.y - n.x) * (n.y - n.z) * (n.y - n.w)),
                  d.x * d.y * d.w / ((n.z - n.x) * (n.z - n.y) * (n.z - n.w)), d.x * d.y * d.z / ((n.w - n.x) * (n.w - n.y) * (n.w - n.z)));
    float y = exp(dot(w, log(max(f, vec4(6.0e-8))))) * dot(spec_blackbody(t), luma);
    float size = float(textureSize(disk_radiance_inverse, 0).x);
    float u = clamp((log(max(y, 1e-30)) - disk_radiance_ln_y.x) / (disk_radiance_ln_y.y - disk_radiance_ln_y.x), 0.0, 1.0);
    vec3 colour = spec_blackbody(exp(textureLod(disk_radiance_inverse, vec2((u * (size - 1.0) + 0.5) / size, 0.5), 0.0).r));
    return colour * (y / max(dot(colour, luma), 1e-30));
}
#endif
#endif
float spec_disk_g = 1.0;            // the current crossing's frequency ratio
float spec_disk_mu = 1.0;           // cosine of the photon's angle to the disk normal in the gas's frame

float disk_spec_fcol_at(float t) {
    // disk_spec_fcol > 0: that constant; < 0: the temperature-dependent correction of Done et al. 2012.
    if (disk_spec_fcol > 0.0) {
        return disk_spec_fcol;
    }
    float hot = pow(8.355e8 / max(t, 1.0), 1.0 / 9.0);                  // (72 keV / k T)^(1/9)
    return t < 3.0e4 ? 1.0 : (t < 1.0e5 ? min(pow(t / 3.0e4, 0.82), hot) : hot);
}

float disk_spec_profile(float radius) {
    float u = clamp((radius - disk_spec_r.x) / (disk_spec_r.y - disk_spec_r.x), 0.0, 1.0) * 63.0;
    int i = int(min(floor(u), 62.0));
    return mix(disk_spec_tprof[i], disk_spec_tprof[i + 1], u - float(i));
}
#endif

const vec3 center = vec3(0.0, 0.0, -24.0);
const float gravitational_radius = 0.8;
const float shadow_radius = 5.1961524;
const float inner_radius = 6.0;

#ifdef FLOW_DISK
// DISK-01/05 experimental field. The F tracer is generated per frame into a
// mip-mapped disk-plane texture (cosmic_engine/flow.py) and sampled here in disk
// coordinates, so every lensed image of a disk point reads the same structure.
uniform sampler2D flow_field;
uniform float flow_extent;      // texture width in r_g
uniform float flow_texel;       // r_g per texel at mip level 0
uniform float flow_lod_bias;
uniform int flow_mapping;       // 0 A, 1 B, 2 C, 3 D, 4 E (split fields)
uniform vec2 flow_split_norm;   // E: annulus means of exp(sigma z_broad) and of the intermittent channel
uniform int flow_split_part;    // E diagnostics: 0 both, 1 thermal part only, 2 intermittent part only
uniform int flow_palette;       // experimental emitted chromaticity at fixed emitted Y
uniform sampler2D flow_blackbody_lut;  // P4: linear sRGB blackbody chromaticity over log10 T
uniform float flow_blackbody_peak;     // P4: assumed effective temperature at the flux peak (K)
uniform vec2 flow_blackbody_range;     // P4: log10 T range of the lookup table
uniform float flow_blackbody_samples;
uniform vec4 flow_params;       // log-density width, flux exponent, temperature exponent, fine gain
uniform float flow_norm;        // matches the legacy mean texture modulation
uniform vec2 flow_tracer_stats; // tracer mean and standard deviation
uniform float flow_low_level;   // fixed mip level of mapping D's low-pass

#ifdef FLOW_DIAGNOSTICS
vec4 flow_first_probe = vec4(0.0);  // texture tracer, exact tracer, emitted luminance, radius
vec4 flow_path_probe = vec4(0.0);   // accumulated rest luminance, observed luminance, crossings, lod
bool flow_first_seen = false;
const vec3 flow_luma = vec3(0.2126, 0.7152, 0.0722);
#endif

#ifdef FLOW_ANISOTROPIC
// DISK-01/10 S3: the disk-plane footprint of the current crossing as an ellipse (r_g vectors in
// disk coordinates), set by the crossing code; sampled with hardware anisotropic filtering.
vec2 flow_major = vec2(0.0);
vec2 flow_minor = vec2(0.0);
#endif

vec4 flow_fetch(vec2 uv, float lod) {
#ifdef FLOW_ANISOTROPIC
    return textureGrad(flow_field, uv, flow_major / flow_extent, flow_minor / flow_extent);
#elif defined(LENS_DISK)
    return lens_disk_fetch(flow_field, uv, lens_disk_x / flow_extent, lens_disk_y / flow_extent);
#else
    return textureLod(flow_field, uv, lod);
#endif
}

#ifdef DISK_DOMAINS
// JOURNEY-01/01 (experimental): outer material domains of the extended disk (cosmic_engine/disk_domains.py).
uniform sampler2D disk_dom_map0;
uniform sampler2D disk_dom_map1;
uniform sampler2D disk_dom_map2;
uniform float disk_dom_extent0;
uniform float disk_dom_extent1;
uniform float disk_dom_extent2;
uniform float disk_dom_texel0;
uniform float disk_dom_texel1;
uniform float disk_dom_texel2;
uniform vec2 disk_dom_radii0;
uniform vec2 disk_dom_radii1;
uniform vec2 disk_dom_radii2;
uniform float disk_ext_tprof[128];  // T / T_max uniform in ln r over disk_ext_lnr (the 6-19 r_g table clamps beyond 19)
uniform vec2 disk_ext_lnr;

float disk_ext_profile(float radius) {
    if (radius <= 18.0) {
        return disk_spec_profile(radius);
    }
    float u = clamp((log(radius) - disk_ext_lnr.x) / (disk_ext_lnr.y - disk_ext_lnr.x), 0.0, 1.0) * 127.0;
    int i = int(min(floor(u), 126.0));
    return mix(disk_ext_tprof[i], disk_ext_tprof[i + 1], u - float(i));
}

vec4 disk_dom_fetch(sampler2D map, vec2 point, float extent, float texel, float footprint_rg) {
    vec2 uv = point / extent + 0.5;
#ifdef LENS_DISK
    return lens_disk_fetch(map, uv, lens_disk_x / extent, lens_disk_y / extent);
#else
    return textureLod(map, uv, log2(max(footprint_rg, texel) / texel) + flow_lod_bias);
#endif
}

// Partition of unity in ln r: the inner domain ends at 18 r_g, each outer domain starts at its own inner radius; neighbours
// overlap from the later one's inner radius to the earlier one's outer radius.
vec4 disk_dom_response(vec4 inner, vec2 point, float radius, float footprint_rg) {
    float lr = log(radius);
    float w1 = smoothstep(log(disk_dom_radii0.x), log(18.0), lr);
    vec4 response = inner * (1.0 - w1);
    float w2 = 0.0;
#if DISK_DOMAIN_COUNT >= 2
    w2 = smoothstep(log(disk_dom_radii1.x), log(disk_dom_radii0.y), lr);
#endif
    float w3 = 0.0;
#if DISK_DOMAIN_COUNT >= 3
    w3 = smoothstep(log(disk_dom_radii2.x), log(disk_dom_radii1.y), lr);
#endif
    float d1 = w1 * (1.0 - w2);
    float d2 = w2 * (1.0 - w3);
    if (d1 > 0.0) response += d1 * disk_dom_fetch(disk_dom_map0, point, disk_dom_extent0, disk_dom_texel0, footprint_rg);
#if DISK_DOMAIN_COUNT >= 2
    if (d2 > 0.0) response += d2 * disk_dom_fetch(disk_dom_map1, point, disk_dom_extent1, disk_dom_texel1, footprint_rg);
#endif
#if DISK_DOMAIN_COUNT >= 3
    if (w3 > 0.0) response += w3 * disk_dom_fetch(disk_dom_map2, point, disk_dom_extent2, disk_dom_texel2, footprint_rg);
#endif
    return response;
}
#ifdef DISK_DOMAIN_COOL
// JOURNEY-01/02: each outer domain has its own response nodes, so every domain is reconstructed to radiance before blending
// (a second reconstruction only inside the overlaps). The colour slope continues to 450 K (the accepted table ends at 1,200 K).
uniform vec4 disk_dom_nodes0;
uniform vec4 disk_dom_nodes1;
uniform vec4 disk_dom_nodes2;
uniform float disk_dom_tscale0;
uniform float disk_dom_tscale1;
uniform float disk_dom_tscale2;
uniform vec2 disk_dom_join0;           // transition D1 -> D2 and D2 -> D3 (r_g)
uniform vec2 disk_dom_join1;
uniform float disk_ext_slope[128];     // d ln Y / d ln T, uniform in 1/T over 0 .. disk_ext_axes.x
uniform float disk_ext_inverse[128];   // 1/T, uniform in the slope over disk_ext_axes.yz
uniform vec3 disk_ext_axes;
#ifdef DISK_OUTER_SMOOTH
uniform vec2 disk_outer_smooth;        // ln r_g: start and end of the fade to the mean response
uniform vec4 disk_outer_mean;          // the last domain's response averaged over its annulus
#endif

vec3 disk_cool_radiance(vec4 f, float t, vec4 n, float scale) {
    // disk_radiance (version 2) with the domain's nodes and the extended slope tables.
    const vec3 luma = vec3(0.2126, 0.7152, 0.0722);
    if (t < 600.0) return vec3(0.0);       // below 1e-15 of a 5,000 K surface
    float s = 1.0 / (1.0 + t / scale);
    vec4 d = vec4(s) - n;
    vec4 k = 1.0 / vec4((n.x - n.y) * (n.x - n.z) * (n.x - n.w), (n.y - n.x) * (n.y - n.z) * (n.y - n.w),
                        (n.z - n.x) * (n.z - n.y) * (n.z - n.w), (n.w - n.x) * (n.w - n.y) * (n.w - n.z));
    vec4 w = k * vec4(d.y * d.z * d.w, d.x * d.z * d.w, d.x * d.y * d.w, d.x * d.y * d.z);
    vec4 dw = k * vec4(d.y * d.z + d.y * d.w + d.z * d.w, d.x * d.z + d.x * d.w + d.z * d.w,
                       d.x * d.y + d.x * d.w + d.y * d.w, d.x * d.y + d.x * d.z + d.y * d.z);
    vec4 lf = log(max(f, vec4(6.0e-8)));
    float y = exp(dot(w, lf)) * dot(spec_blackbody(t), luma);
    float u = clamp(1.0 / (t * disk_ext_axes.x), 0.0, 1.0) * 127.0;
    int i = int(min(floor(u), 126.0));
    float slope = mix(disk_ext_slope[i], disk_ext_slope[i + 1], u - float(i)) - s * (1.0 - s) * dot(dw, lf);
    u = clamp((slope - disk_ext_axes.y) / (disk_ext_axes.z - disk_ext_axes.y), 0.0, 1.0) * 127.0;
    i = int(min(floor(u), 126.0));
    vec3 colour = spec_blackbody(1.0 / max(mix(disk_ext_inverse[i], disk_ext_inverse[i + 1], u - float(i)), 1.0e-8));
    return colour * (y / max(dot(colour, luma), 1e-30));
}

#ifdef DISK_DELAY
float disk_delay_inner = 1.0;           // the inner field's window weight (disk_delay.glsl), set by flow_emission
vec3 disk_delayed_radiance(int k, sampler2D map, vec2 point, float extent, float texel, float footprint_rg, float t, vec4 nodes, float scale) {
    float weight = disk_delay_enter(k, point);
    vec4 f = weight > 0.0 ? disk_dom_fetch(map, point, extent, texel, footprint_rg) : vec4(1.0);
    disk_delay_leave();
    return weight > 0.0 ? weight * disk_cool_radiance(f, t, nodes, scale) : vec3(0.0);
}
#endif

vec3 disk_dom_radiance(vec4 inner, vec2 point, float radius, float footprint_rg, float t) {
    float lr = log(radius);
    float w1 = smoothstep(log(disk_dom_radii0.x), log(18.0), lr);
    float w2 = 0.0;
#if DISK_DOMAIN_COUNT >= 2
    w2 = smoothstep(log(disk_dom_join0.x), log(disk_dom_join0.y), lr);
#endif
    float w3 = 0.0;
#if DISK_DOMAIN_COUNT >= 3
    w3 = smoothstep(log(disk_dom_join1.x), log(disk_dom_join1.y), lr);
#endif
    float d1 = w1 * (1.0 - w2);
    float d2 = w2 * (1.0 - w3);
#ifdef DISK_DELAY
    vec3 sum = w1 < 1.0 ? (1.0 - w1) * disk_delay_inner * disk_radiance(inner, t) : vec3(0.0);
    if (d1 > 0.0) sum += d1 * disk_delayed_radiance(1, disk_dom_map0, point, disk_dom_extent0, disk_dom_texel0, footprint_rg, t, disk_dom_nodes0, disk_dom_tscale0);
#if DISK_DOMAIN_COUNT >= 2
    if (d2 > 0.0) sum += d2 * disk_delayed_radiance(2, disk_dom_map1, point, disk_dom_extent1, disk_dom_texel1, footprint_rg, t, disk_dom_nodes1, disk_dom_tscale1);
#endif
#if DISK_DOMAIN_COUNT >= 3
    if (w3 > 0.0) sum += w3 * disk_delayed_radiance(3, disk_dom_map2, point, disk_dom_extent2, disk_dom_texel2, footprint_rg, t, disk_dom_nodes2, disk_dom_tscale2);
#endif
    return sum;
#else
    vec3 sum = w1 < 1.0 ? (1.0 - w1) * disk_radiance(inner, t) : vec3(0.0);
    if (d1 > 0.0) sum += d1 * disk_cool_radiance(disk_dom_fetch(disk_dom_map0, point, disk_dom_extent0, disk_dom_texel0, footprint_rg),
                                                 t, disk_dom_nodes0, disk_dom_tscale0);
#if DISK_DOMAIN_COUNT >= 2
    if (d2 > 0.0) sum += d2 * disk_cool_radiance(disk_dom_fetch(disk_dom_map1, point, disk_dom_extent1, disk_dom_texel1, footprint_rg),
                                                 t, disk_dom_nodes1, disk_dom_tscale1);
#endif
#if DISK_DOMAIN_COUNT >= 3
    if (w3 > 0.0) {
        vec4 f3 = disk_dom_fetch(disk_dom_map2, point, disk_dom_extent2, disk_dom_texel2, footprint_rg);
#ifdef DISK_OUTER_SMOOTH
        // JOURNEY-01/03: fade to the material's own ring-mean response (disk_domains.py): the same mean radiance without structure.
        f3 = mix(f3, disk_outer_mean, smoothstep(disk_outer_smooth.x, disk_outer_smooth.y, lr));
#endif
        sum += w3 * disk_cool_radiance(f3, t, disk_dom_nodes2, disk_dom_tscale2);
    }
#endif
    return sum;
#endif
}
#endif
#define DISK_PROFILE disk_ext_profile
#else
#define DISK_PROFILE disk_spec_profile
#endif

vec3 flow_emission(vec2 point, float radius, float footprint_rg) {
    vec2 uv = point / flow_extent + 0.5;
    float lod = log2(max(footprint_rg, flow_texel) / flow_texel) + flow_lod_bias;
#ifdef DISK_DELAY
    vec2 delayed_point = point;             // SCIENCE-01/01: the inner field's slice; the outer domains map the point themselves
    disk_delay_inner = disk_delay_enter(0, delayed_point);
    uv = delayed_point / flow_extent + 0.5;
#endif
#ifdef LENS_DISK
    // LENS-01/03 (P2): one footprint integration serves both channels (each costs up to
    // LENS_DISK_TAPS hardware-filtered taps here).
    vec4 flow_sample = flow_fetch(uv, lod);
    float tracer = flow_sample.r;
#else
    float tracer = flow_fetch(uv, lod).r;
#endif
    float z = (tracer - flow_tracer_stats.x) / flow_tracer_stats.y;
    float sigma = flow_params.x;
    float modulation;
    float temperature_factor = 1.0;
    if (flow_mapping == 0) {
        // A: the tracer replaces the legacy texture as a linear brightness factor.
        modulation = tracer / flow_tracer_stats.x;
    } else if (flow_mapping == 4) {
        // E (DISK-01/08): a split field. The local flux is shared between a broad thermal
        // modulation (log-normal surface density, as B and C) and an intermittent emissivity
        // (dissipation-like ribbons), each normalized to mean one, so the mean emitted flux
        // is that of every other mapping: (1 - f) exp(sigma z) / <.> + f D / <D>, f = params.w.
        // The effective temperature follows the total local flux with C's exponent.
#ifdef LENS_DISK
        float intermittent = max(flow_sample.g, 0.0) / flow_split_norm.y;
#else
        float intermittent = max(flow_fetch(uv, lod).g, 0.0) / flow_split_norm.y;
#endif
        float thermal = exp(sigma * flow_params.y * z) / flow_split_norm.x;
        float f = flow_params.w;
        modulation = (1.0 - f) * thermal + f * intermittent;
        temperature_factor = pow(max(modulation, 1e-6), flow_params.z);
        if (flow_split_part == 1) modulation = (1.0 - f) * thermal;
        if (flow_split_part == 2) modulation = f * intermittent;
    } else if (flow_mapping == 3) {
        // D: log-normal mapping with fine structure (relative to a fixed-scale
        // disk-plane low-pass) weighted separately from broad structure.
        float low = textureLod(flow_field, uv, max(flow_low_level, lod)).r;
        float z_low = (low - flow_tracer_stats.x) / flow_tracer_stats.y;
        modulation = exp(sigma * (z_low + flow_params.w * (z - z_low)));
    } else {
        // B and C: log-normal surface-density ratio; dissipation, and hence
        // emitted flux, scales as density to the flux exponent. C also raises
        // the effective temperature as flux to the 1/4, through its exponent.
        modulation = exp(sigma * flow_params.y * z);
        if (flow_mapping == 2) {
            temperature_factor = exp(sigma * flow_params.z * z);
        }
    }
#ifdef SPECTRAL_DISK
    float spec_modulation = modulation;        // mean one (before the legacy texture normalisation)
#endif
    modulation *= flow_norm;

    // Legacy radial flux profile and palette. The tracer does not tint the color
    // in A, B or D: the legacy hot-tint weight uses its neutral mean value.
    float x = radius / inner_radius;
    float flux = pow(1.0 / x, 3.0) * max(0.0, 1.0 - inversesqrt(x));
    flux /= 0.0566528;
    float temperature = pow(flux, 0.25) * temperature_factor;
    vec3 cool = vec3(0.95, 0.16, 0.025);
    vec3 warm = vec3(1.0, 0.45, 0.10);
    vec3 hot = vec3(0.91, 0.94, 1.0);
    vec3 spectrum = mix(cool, warm, smoothstep(0.40, 0.81, temperature));
    spectrum = mix(spectrum, hot, smoothstep(0.76, 1.02, temperature) * 0.8);
    if (flow_palette != 0) {
        const vec3 weights = vec3(0.2126, 0.7152, 0.0722);
        float emitted_y = dot(spectrum, weights);
        float t = smoothstep(0.4, 1.12, temperature);
        vec3 tint = vec3(1.0);
        if (flow_palette == 2) tint = mix(vec3(1.0, 0.63, 0.36), vec3(1.0, 0.91, 0.78), t);
        if (flow_palette == 3) tint = mix(vec3(1.0, 0.42, 0.12), vec3(1.0, 0.78, 0.48), t);
        if (flow_palette == 5) {
            // P5 ember (DISK-01/08, artistic grading): a deeper amber body whose pale end is
            // reached only above the inner-disk temperature, i.e. by locally hotter (brighter) gas.
            float te = smoothstep(0.75, 1.45, temperature);
            tint = mix(vec3(1.0, 0.34, 0.07), vec3(1.0, 0.86, 0.62), te);
        }
        if (flow_palette >= 6) {
            vec3 amber = mix(vec3(1.0, 0.42, 0.12), vec3(1.0, 0.78, 0.48), t);
            vec3 ember = mix(vec3(1.0, 0.34, 0.07), vec3(1.0, 0.86, 0.62), smoothstep(0.75, 1.45, temperature));
            tint = mix(amber, ember, flow_palette == 6 ? 0.35 : 0.65);
        }
        if (flow_palette == 4) {
            // P4: blackbody chromaticity at an assumed absolute effective temperature.
            // Luminance stays the emitted Y above; only chromaticity changes.
            float log_t = log(flow_blackbody_peak * max(temperature, 1e-4)) / log(10.0);
            float u = clamp((log_t - flow_blackbody_range.x) / (flow_blackbody_range.y - flow_blackbody_range.x), 0.0, 1.0);
            float texel = 1.0 / flow_blackbody_samples;
            tint = texture(flow_blackbody_lut, vec2(0.5 * texel + u * (1.0 - texel), 0.5)).rgb;
        }
        spectrum = tint * (emitted_y / dot(tint, weights));
    }
    vec3 emission = spectrum * (disk_luminosity * 4.0 * flux * modulation);
#ifdef SPECTRAL_DISK
    {
        // Thermal surface: the observed spectrum is B(g T) (D3: f^-4 B(g f T)); the field enters once, either as an
        // emissivity (D1) or through the local flux, F ~ T^4 (D2, D3), never both.
        float t_local = disk_spec_t_peak * disk_spec_profile(radius);
        float emissivity = 1.0;
        if (disk_spec_model == 1) {
#if !defined(DISK_RADIANCE_FILTER) || DISK_RADIANCE_FILTER != 2
            emissivity = spec_modulation;      // version 2 carries it in the filtered responses
#endif
        } else {
            float flux_ratio = max(spec_modulation, 1e-6);
            if (disk_spec_power != 1.0) {
                float level = clamp(lod, 0.0, 10.999);
                flux_ratio = pow(flux_ratio, disk_spec_power) * mix(disk_spec_norm[int(level)], disk_spec_norm[int(level) + 1], fract(level));
            }
            t_local *= pow(flux_ratio, 0.25);
        }
        float f = disk_spec_model == 3 ? disk_spec_fcol_at(t_local) : 1.0;
        if (disk_spec_limb) {
            emissivity *= (1.0 + 2.06 * spec_disk_mu) / 2.373;
        }
#ifdef DISK_RADIANCE_FILTER
#ifdef LENS_DISK
#ifdef DISK_DELAY_LATER
        // Chosen per crossing before any filtering; both maps span the same extent, so uv and its derivatives serve either size.
        vec4 response = disk_delay_uses_later(0)
            ? lens_disk_fetch(disk_delay_later_map, uv, lens_disk_x / flow_extent, lens_disk_y / flow_extent)
            : lens_disk_fetch(disk_radiance_map, uv, lens_disk_x / flow_extent, lens_disk_y / flow_extent);
#else
        vec4 response = lens_disk_fetch(disk_radiance_map, uv, lens_disk_x / flow_extent, lens_disk_y / flow_extent);
#endif
#else
        vec4 response = textureLod(disk_radiance_map, uv, lod);
#endif
#ifdef DISK_DELAY
        disk_delay_leave();
#endif
#ifdef DISK_DOMAIN_COOL
        if (radius > disk_dom_radii0.x) {
            emission = (disk_luminosity * disk_spec_scale * emissivity)
                     * disk_dom_radiance(response, point, radius, footprint_rg, spec_g(spec_disk_g) * disk_spec_t_peak * DISK_PROFILE(radius));
        } else
#elif defined(DISK_DOMAINS)
        if (radius > disk_dom_radii0.x) {
            response = disk_dom_response(radius > 18.0 ? vec4(0.0) : response, point, radius, footprint_rg);
        }
#endif
        emission = (disk_luminosity * disk_spec_scale * emissivity)
                 * disk_radiance(response, spec_g(spec_disk_g) * disk_spec_t_peak * DISK_PROFILE(radius));
#ifdef DISK_DELAY
        if (radius <= disk_dom_radii0.x) emission *= disk_delay_inner;
#endif
#else
        emission = (disk_luminosity * disk_spec_scale * emissivity / (f * f * f * f)) * spec_blackbody(spec_g(spec_disk_g) * f * t_local);
#endif
    }
#endif
#ifdef FLOW_DIAGNOSTICS
    if (!flow_first_seen) {
        flow_first_seen = true;
        flow_first_probe = vec4(tracer, flow_value(point), dot(emission, flow_luma), radius);
        flow_path_probe.w = lod;
    }
#endif
    return emission;
}
#endif

#ifndef PLASMA_DISK
#ifdef FLOW_DISK
vec3 disk_emission(vec2 point, float radius, float pixel_width) {
    return flow_emission(point, radius, pixel_width);
}
#else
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
#if DISK_EXPERIMENT == 4
    // Keep the legacy field and local orbital law. Replace indefinite winding
    // with two overlapping ages in a frame rotating at the reference rate.
    const float lifetime = 4.0;
    const float reference_omega = 0.65;
    float age = mod(elapsed_time, lifetime);
    float mean_phase = elapsed_time * reference_omega;
    vec2 field = vec2(0.0);
    for (int layer = 0; layer < 2; ++layer) {
        float local_age = age + float(1 - layer) * lifetime;
        float angle = mean_phase + (angular_speed - reference_omega) * local_age;
        float cs = cos(angle);
        float sn = sin(angle);
        vec2 direction = mat2(cs, -sn, sn, cs) * (point / radius);
        vec3 coordinate = vec3(direction * 5.0, texture_point.z);
        float width = pixel_width * (1.3 + 7.5 * angular_speed * local_age / radius);
        vec2 value = vec2(
            mix(noise(coordinate), 0.5, smoothstep(0.3, 1.2, width)),
            mix(noise(coordinate * 3.4 + 11.0), 0.5, smoothstep(0.12, 0.42, width)));
        float blend = smoothstep(0.0, lifetime, age);
        field += value * (layer == 0 ? 1.0 - blend : blend);
    }
    broad = field.x;
    fine = field.y;
#endif
    float plasma = 0.10 + 2.0 * pow(0.58 * broad + 0.42 * fine, 2.5);
#if DISK_EXPERIMENT == 1
    // Change the texture proxy for density only. Legacy coverage and color
    // still use the original field and orbital phase.
    float lr = log(radius / inner_radius);
    float warp_angle = 2.4 * lr;
    vec2 spiral = mat2(cos(warp_angle), sin(warp_angle),
                       -sin(warp_angle), cos(warp_angle)) * advected;
    float density = mix(noise(vec3(spiral * 3.1, lr * 12.0)), 0.5,
                        smoothstep(0.38, 1.25, shear_width));
    float ribbons = mix(noise(vec3(advected * 8.0, lr * 38.0 + 1.3 * density)), 0.5,
                        smoothstep(0.20, 0.75, shear_width));
    plasma = 0.10 + 2.0 * pow(0.62 * density + 0.38 * ribbons, 2.5);
#endif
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
#if DISK_EXPERIMENT == 2
    // Controlled emissivity remap at the existing opaque surface.
    // The original proxy is 0.5 at the chosen normalization point.
    plasma = 0.5 * (1.0 - exp(-plasma)) / (1.0 - exp(-0.5));
#endif
    return spectrum * (disk_luminosity * 4.0 * flux * plasma * filament);
}
#endif

#if DISK_EXPERIMENT == 3
float surface_edge(float radius, float width) {
    float x = max(0.0, (radius - inner_radius) / (disk_outer_radius - inner_radius));
    float column = exp(-2.2 * x * x * x);
    return column * (1.0 - smoothstep(disk_outer_radius - 1.8 - width,
                                     disk_outer_radius + width, radius));
}
#endif
#endif

#ifdef PLASMA_DISK
float disk_slab_sine() {
    float slope = disk_support_heights * plasma_aspect_ratio;
    return slope * inversesqrt(1.0 + slope * slope);
}

vec4 sample_disk_cell(vec3 point, vec3 disk_x, vec3 disk_y, float length, float footprint) {
    return plasma_sample(vec2(dot(point, disk_x), dot(point, disk_y)), dot(point, disk_normal),
                         length, footprint, elapsed_time, inner_radius, disk_outer_radius, disk_luminosity);
}
#endif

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

#ifdef PLASMA_DISK
    float outer_sphere = disk_outer_radius * inversesqrt(1.0 - pow(disk_slab_sine(), 2.0));
    if (impact >= outer_sphere) {
        return background;
    }
    float half_path = sqrt(outer_sphere * outer_sphere - impact * impact);
    float start = max(0.0, along - half_path);
    float stop = min(along + half_path, shadow > 0.5 ? shadow_hit : 1e20);
    if (stop <= start) {
        return background;
    }
    // Intersect the finite vertical support before sampling. The height bound
    // uses the outer radius and is tightened by the Gaussian at each cell.
    float camera_height = dot(local, disk_normal);
    float slope = dot(direction, disk_normal);
    float max_height = disk_support_heights * plasma_aspect_ratio * disk_outer_radius;
    if (abs(slope) > 1e-6) {
        float a = (-max_height - camera_height) / slope;
        float b = (max_height - camera_height) / slope;
        start = max(start, min(a, b));
        stop = min(stop, max(a, b));
    } else if (abs(camera_height) >= max_height) {
        return background;
    }
    if (stop <= start) {
        return background;
    }
    vec3 disk_x = normalize(cross(disk_normal, vec3(0.0, 1.0, 0.0)));
    vec3 disk_y = cross(disk_normal, disk_x);
    int steps = int(clamp(ceil((stop - start) / 0.27), 1.0, 192.0));
    float ds = (stop - start) / float(steps);
    vec3 light = vec3(0.0);
    float transmission = 1.0;
    for (int i = 0; i < steps; ++i) {
        float distance = start + (float(i) + 0.5) * ds;
        vec4 cell = sample_disk_cell(local + direction * distance, disk_x, disk_y, ds,
                                    footprint * distance / max(0.45, sqrt(abs(slope))));
#if DISK_EXPERIMENT == 5
        if (cell.a > 0.0) {
            cell.rgb = plasma_shifted_cell(cell.rgb, cell_temperature, 1.0);
        }
#endif
#ifdef DISK_DIAGNOSTICS
        diagnostic_transfer.yz += vec2(transmission * dot(cell.rgb, plasma_luma));
#endif
        light += transmission * cell.rgb;
        transmission *= 1.0 - cell.a;
        if (transmission < 0.001) {
            break;
        }
    }
    return light + transmission * background;
#else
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
#if DISK_EXPERIMENT == 3
    outer_edge = surface_edge(radius, pixel_width);
#endif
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
#endif
}

vec3 shifted_light(vec3 light, float frequency_ratio) {
#ifdef GEOMETRY_ONLY
    return light;     // SKY-01 diagnostic (sky_model sky01-geo): lensing geometry without frequency factors
#endif
    // The input is an artistic RGB palette. Approximate the color shift and
    // apply the specific-intensity factor within a bounded preview range.
#ifndef LEGACY_G_CAP
#define LEGACY_G_CAP 4.0
#endif
    float g = min(frequency_ratio, LEGACY_G_CAP);
    float shift = clamp(log2(max(g, 0.01)), -2.0, 2.0);
    vec3 tint = exp2(vec3(-0.65, -0.15, 0.65) * shift);
    return light * tint * (g * g * g);
}

vec3 sky_shift(vec3 light, float frequency_ratio) {
#ifdef SKY_SPECTRAL
    return light;     // LIGHT-01/01: the sky was transported per source at sky_spec_g
#else
    return shifted_light(light, frequency_ratio);
#endif
}

vec3 disk_shift(vec3 light, float frequency_ratio) {
#ifdef SPECTRAL_DISK
    return light;     // LIGHT-01/01: the disk spectrum was evaluated at spec_disk_g
#else
    return shifted_light(light, frequency_ratio);
#endif
}

#ifdef LENS_DISK_GRADED
// RING-01/02 graded pass: sub-samples integrate the disk and its transmission; the sky is integrated once over the
// parent footprint by lens_background (LENS-01's near-critical sky) and weighted by their mean transmission.
bool lens_graded_skip_sky = false;
float lens_last_transmission = 0.0;
float lens_last_escaped = 0.0;
vec3 lens_last_sky = vec3(0.0);
#endif

vec3 lensed_scene(vec3 origin, vec3 direction, float footprint) {
#ifdef LENS_DISK_GRADED
    lens_last_transmission = 0.0;
    lens_last_escaped = 0.0;
    lens_last_sky = vec3(0.0);
#endif
    vec3 local = (origin - center) / gravitational_radius;
    float radius = infalling ? observer_radius : length(local);
    if (!infalling && radius <= 2.0) {
        return vec3(0.0);
    }
    vec3 radial = infalling ? vec3(0.0, 0.0, 1.0) : local / radius;
    float cosine = dot(radial, direction);
    float energy = infalling ? infall_energy(radius, cosine) : 1.0;
#ifdef SKY_SPECTRAL
    sky_spec_g = energy > 0.0 ? 1.0 / energy : 1.0;
#endif
    // Exterior emitters require positive Killing energy for the reversed ray.
    if (energy <= 0.0) {
#ifdef RING_VIEW
        ring_fate = 3;
#endif
        return vec3(0.0);
    }
    vec3 transverse = cross(cross(radial, direction), radial);
    float sine = length(transverse);
    if (sine < 1e-5) {
        if (cosine <= 0.0) {
#ifdef RING_VIEW
            ring_fate = 2;
#endif
            return vec3(0.0);
        }
        vec3 sky = sample_universe(origin, radial, footprint);
#ifdef RING_VIEW
        ring_fate = 1;
        ring_sky += infalling ? sky_shift(sky, 1.0 / energy) : sky;
#endif
        return infalling ? sky_shift(sky, 1.0 / energy) : sky;
    }
    vec3 tangent = transverse / sine;
    vec2 state = infalling
        ? infall_initial_state(radius, cosine, sine) : orbit_initial_state(radius, cosine, sine);
#ifdef LENS_SENSITIVITY
    // LENS-01/02: launch sensitivity w = du/dalpha (w(0) = 0, w'(0) = q / (r sin^2 alpha)).
    vec2 lens_w = vec2(0.0, (infalling ? energy : sqrt(1.0 - 2.0 / radius)) / (radius * sine * sine));
    vec2 lens_w_next = lens_w;
#endif
#ifdef LENS_FOOTPRINT
    vec3 lens_exit = vec3(0.0);   // escaped (1 or 0), escape angle, dPhi/dalpha
#endif
#ifdef LENS_DISK
    // LENS-01/03: the second variation v = d2u/dalpha2, for the disk footprint's linearity.
    vec2 lens_v = vec2(0.0, lens_disk_launch_curvature(radius, cosine, sine, infalling));
    vec2 lens_v_next = lens_v;
#endif
    float angular_momentum = radius * sine;
    float angle = 0.0;
    vec2 plane = vec2(dot(disk_normal, radial), dot(disk_normal, tangent));
#ifdef PLASMA_DISK
    float plane_length = length(plane);
    float slab_sine = disk_slab_sine();
    bool coplanar = plane_length <= slab_sine;
    float half_band = coplanar ? 0.0 : asin(slab_sine / plane_length);
    float crossing = coplanar ? 0.0 : mod(atan(-plane.x, plane.y), orbit_pi);
    if (crossing + half_band >= orbit_pi) {
        crossing -= orbit_pi;
    }
    float outer_u = sqrt(1.0 - slab_sine * slab_sine) / disk_outer_radius;
    float inner_u = 1.0 / inner_radius;
    float emitter_energy = infalling ? energy : sqrt(1.0 - 2.0 / radius);
#ifdef DISK_DIAGNOSTICS
    float midplane_probe_angle = coplanar ? 1e20 : mod(atan(-plane.x, plane.y), orbit_pi);
    if (midplane_probe_angle < 1e-5) {
        midplane_probe_angle += orbit_pi;
    }
#endif
#else
    // All plane crossings in this orbital plane are separated by half a turn.
    float crossing = length(plane) > 1e-6 ? mod(atan(-plane.x, plane.y), orbit_pi) : 1e20;
    if (crossing < 1e-5) {
        crossing += orbit_pi;
    }
#endif
    bool accurate = lensing_mode == 2;
    int step_limit = accurate ? 1152 : 224;
    vec3 light = vec3(0.0);
    float transmission = 1.0;
    vec3 disk_x = normalize(cross(disk_normal, vec3(0.0, 1.0, 0.0)));
    vec3 disk_y = cross(disk_normal, disk_x);

    for (int i = 0; i < step_limit; ++i) {
        float h = orbit_step_size(state, accurate);
        vec2 next = orbit_step(state, h, accurate);
#ifdef LENS_SENSITIVITY
        lens_w_next = lens_sensitivity_step(state, lens_w, h, accurate);
#endif
#ifdef LENS_DISK
        lens_v_next = lens_disk_curvature_step(state, lens_w, lens_v, h, accurate);
#endif
#ifdef LENS_ORBIT_TABLE
        // RING-01/03: a near-critical escaping sub-sample takes its crossings from the orbit table. Each table
        // crossing is presented to the crossing code below as a short linear step centred on it, so coverage,
        // footprint, emission and front-to-back compositing are the production code's. lens_table_from 1 (H3):
        // the whole orbit from the table, termination at phi_end; > 1 (H1, H2): RK4 throughout, crossings from
        // lens_table_from on replaced for their own evaluation only.
        bool table_step = false;
        float kept_angle = angle;
        float kept_h = h;
        vec2 kept_state = state;
        vec2 kept_next = next;
        vec2 kept_w = lens_w;
        vec2 kept_wn = lens_w_next;
        vec2 kept_v = lens_v;
        vec2 kept_vn = lens_v_next;
        if (lens_table_active) {
            int crossing_index = int(floor(crossing / orbit_pi + 1e-4)) + 1;
            if (lens_table_from <= 1 && crossing >= lens_table_end) {
                angle = crossing - 10.0;          // no crossing left: the escape step
                h = 1e-3;
                state = vec2(1e-3, -1.0);
                next = vec2(-1e-3, -1.0);
            } else if (lens_table_from <= 1 || (crossing_index >= lens_table_from && crossing <= angle + h)) {
                table_step = true;
                vec4 c = crossing < lens_table_end ? lens_table_at(crossing) : vec4(0.0, -1.0, 0.0, 0.0);
                h = 1e-3;
                angle = crossing - 0.5 * h;
                state = vec2(c.x - 0.5 * h * c.y, c.y);
                next = vec2(c.x + 0.5 * h * c.y, c.y);
                float w = -c.z / lens_table_delta;
                float v = (c.w - c.z) / (lens_table_delta * lens_table_delta);
                lens_w = vec2(w, 0.0);
                lens_w_next = lens_w;
                lens_v = vec2(v, 0.0);
                lens_v_next = lens_v;
            }
        }
#endif
#ifdef PLASMA_DISK
#ifdef DISK_DIAGNOSTICS
        if (diagnostic_midplane.y == 0.0 && midplane_probe_angle <= angle + h) {
            float probe_u = orbit_inverse_radius(state, next, h, (midplane_probe_angle - angle) / h, accurate);
            if (probe_u >= outer_u && probe_u <= inner_u) {
                vec3 point = orbit_direction(radial, tangent, midplane_probe_angle) / probe_u;
                vec2 disk_point = vec2(dot(point, disk_x), dot(point, disk_y));
                diagnostic_slice = true;
                plasma_sample(disk_point, 0.0, 1.0, footprint * max(radius, 1.0 / probe_u),
                              elapsed_time, inner_radius, disk_outer_radius, disk_luminosity);
                diagnostic_slice = false;
            }
            midplane_probe_angle += orbit_pi;
        }
#endif
        if (!coplanar && angle >= crossing + half_band) {
            crossing += orbit_pi;
        }
#ifdef DISK_DIAGNOSTICS
        if (diagnostic_stopped && diagnostic_midplane.y > 0.0) {
            return light;
        }
        bool integrate_volume = !diagnostic_stopped;
#else
        bool integrate_volume = true;
#endif
        if (integrate_volume && max(state.x, next.x) >= outer_u && min(state.x, next.x) <= inner_u) {
            float begin = coplanar ? angle : max(angle, crossing - half_band);
            float end = coplanar ? angle + h : min(angle + h, crossing + half_band);
            if (end > begin) {
                float interval = end - begin;
                float first_u = orbit_inverse_radius(state, next, h, (begin - angle) / h, accurate);
                float last_u = orbit_inverse_radius(state, next, h, (end - angle) / h, accurate);
                float estimate_u = clamp((first_u + last_u) * 0.5, outer_u, inner_u);
                float estimate_dr = 1.0 / clamp(last_u, outer_u, inner_u)
                                  - 1.0 / clamp(first_u, outer_u, inner_u);
                float estimate_length = length(vec2(estimate_dr * inversesqrt(1.0 - 2.0 * estimate_u),
                                                    interval / estimate_u));
                float target_length = max(0.14, 0.65 * plasma_aspect_ratio / estimate_u);
#if DISK_EXPERIMENT == 7
                int cells = int(clamp(ceil(estimate_length / (0.5 * target_length)), 1.0, 6.0));
#else
                int cells = int(clamp(ceil(estimate_length / target_length), 1.0, 3.0));
#endif
                float cell_angle = interval / float(cells);
                for (int j = 0; j < cells; ++j) {
                    float mid = begin + (float(j) + 0.5) * cell_angle;
                    float mid_u = orbit_inverse_radius(state, next, h, (mid - angle) / h, accurate);
                    if (mid_u < outer_u || mid_u > inner_u) {
                        continue;
                    }
                    float spherical_radius = 1.0 / mid_u;
                    vec3 outward = orbit_direction(radial, tangent, mid);
                    vec3 point = spherical_radius * outward;
                    float cell_begin_u = orbit_inverse_radius(state, next, h, (mid - 0.5 * cell_angle - angle) / h, accurate);
                    float cell_end_u = orbit_inverse_radius(state, next, h, (mid + 0.5 * cell_angle - angle) / h, accurate);
                    float dr = 1.0 / clamp(cell_end_u, outer_u, inner_u) - 1.0 / clamp(cell_begin_u, outer_u, inner_u);
                    float ds = length(vec2(dr * inversesqrt(1.0 - 2.0 * mid_u), spherical_radius * cell_angle));
                    vec3 ray_tangent = orbit_direction(tangent, -radial, mid);
                    vec3 travel = normalize(dr * outward + spherical_radius * cell_angle * ray_tangent);
                    float view_width = footprint * max(radius, spherical_radius)
                        / max(0.45, sqrt(abs(dot(travel, disk_normal))));
                    vec4 cell = sample_disk_cell(point, disk_x, disk_y, ds, view_width);
                    if (cell.a > 0.0) {
                        float cylindrical_radius = length(vec2(dot(point, disk_x), dot(point, disk_y)));
                        vec3 disk_velocity = normalize(cross(disk_normal, outward));
                        float speed = inversesqrt(cylindrical_radius - 2.0);
                        float gamma = inversesqrt(1.0 - speed * speed);
                        float emitted_frequency = gamma * (
                            emitter_energy * inversesqrt(1.0 - 2.0 * mid_u)
                            + speed * angular_momentum * mid_u * dot(ray_tangent, disk_velocity));
                        float ratio = 1.0 / max(emitted_frequency, 1e-6);
#if DISK_EXPERIMENT == 5
                        vec3 observed = plasma_shifted_cell(cell.rgb, cell_temperature, ratio);
#else
                        vec3 observed = shifted_light(cell.rgb, ratio);
#endif
#ifdef DISK_DIAGNOSTICS
                        float observed_luma = transmission * dot(observed, plasma_luma);
                        diagnostic_transfer.y += transmission * dot(cell.rgb, plasma_luma);
                        diagnostic_transfer.z += observed_luma;
                        diagnostic_transfer.w += observed_luma * float(ratio > 4.0);
#endif
                        light += transmission * observed;
                        transmission *= 1.0 - cell.a;
                        if (transmission < 0.001) {
#ifdef DISK_DIAGNOSTICS
                            diagnostic_stopped = true;
                            transmission = 0.0;
                            break;
#else
                            return light;
#endif
                        }
                    }
                }
            }
        }
#else
        if (crossing <= angle + h) {
            float u = orbit_inverse_radius(state, next, h, (crossing - angle) / h, accurate);
            if (u > 0.0 && u < 0.2) {
                float disk_radius = 1.0 / u;
                float width = clamp(footprint * radius / max(0.22, length(plane)), 0.001, 0.6);
#ifdef LENS_DISK
                // LENS-01/03: the lensed footprint replaces the flat-space estimate (lens_disk.glsl).
                width = clamp(lens_disk_footprint(disk_normal, radial, tangent, cosine, sine, crossing, state, next,
                                                  lens_w, lens_w_next, lens_v, lens_v_next, h, (crossing - angle) / h,
                                                  u, disk_x, disk_y), 0.001, LENS_DISK_WIDTH_MAX);
#endif
#if defined(LENS_DISK) && LENS_DISK_EDGE >= 1
                float coverage = lens_disk_coverage(disk_radius, inner_radius, DISK_COVER_OUTER, width);
#else
                float coverage = smoothstep(inner_radius - width, inner_radius + width, disk_radius);
#if DISK_EXPERIMENT == 3
                coverage *= surface_edge(disk_radius, width);
#else
                coverage *= 1.0 - smoothstep(DISK_COVER_OUTER - DISK_OUTER_RAMP - width,
                                             DISK_COVER_OUTER + width, disk_radius);
#endif
#endif
                if (coverage > 0.0) {
                    vec3 outward = orbit_direction(radial, tangent, crossing);
                    vec3 point = disk_radius * outward;
#ifdef SPECTRAL_DISK
                    spec_disk_g = 1.0;
                    if (infalling) {
                        vec3 ray_tangent = orbit_direction(tangent, -radial, crossing);
                        vec3 disk_velocity = normalize(cross(disk_normal, outward));
                        float speed = inversesqrt(disk_radius - 2.0);
                        float gamma = inversesqrt(1.0 - speed * speed);
                        spec_disk_g = 1.0 / max(gamma * (energy * inversesqrt(1.0 - 2.0 / disk_radius)
                            + speed * angular_momentum / disk_radius * dot(ray_tangent, disk_velocity)), 1e-6);
                        // k.n in the gas's frame: the vertical momentum is unchanged by the orbital boost, its energy is 1 / g.
                        spec_disk_mu = clamp(abs(angular_momentum / disk_radius * dot(ray_tangent, disk_normal)) * spec_disk_g, 0.0, 1.0);
                        if (disk_g_mode != 0 && radius > 2.0) {
                            float g_grav = sqrt(1.0 - 2.0 / disk_radius) / sqrt(1.0 - 2.0 / radius);
                            float d_obs = sqrt(1.0 - 2.0 / radius) / energy;
                            float d_em = spec_disk_g / (g_grav * d_obs);
                            spec_disk_g = disk_g_mode == 1 ? 1.0 : (disk_g_mode == 2 ? g_grav : (disk_g_mode == 3 ? d_em
                                        : (disk_g_mode == 4 ? d_obs : g_grav * d_em)));
                        }
                    }
#endif
#ifdef FLOW_ANISOTROPIC
                    {
                        // Photon direction in the orbital plane: proportional to -u' r_hat + u t_hat
                        // (dr/dphi = -u'/u^2). Its incidence on the disk is mu = |u (n.t)| / |(u, u')|;
                        // the beam's cross-section (pixel angle x observer distance, as the isotropic
                        // path) stretches by 1 / mu along the photon's in-plane direction.
                        float up = mix(state.y, next.y, (crossing - angle) / h);
                        vec3 t_hat = orbit_direction(tangent, -radial, crossing);
                        float nt = dot(disk_normal, t_hat);
                        vec3 in_plane = -up * outward + u * (t_hat - nt * disk_normal);
                        float mu = abs(u * nt) / max(length(vec2(u, up)), 1e-6);
                        float minor_length = clamp(footprint * radius, 0.001, 0.6);
                        float major_length = clamp(minor_length / max(mu, 0.05), 0.001, 2.0);
                        vec2 major_dir = vec2(dot(in_plane, disk_x), dot(in_plane, disk_y));
                        major_dir = length(major_dir) > 1e-8 ? normalize(major_dir) : vec2(1.0, 0.0);
                        flow_major = major_dir * major_length;
                        flow_minor = vec2(-major_dir.y, major_dir.x) * minor_length;
                    }
#endif
#ifdef LENS_DISK
                    lens_disk_accept(crossing, disk_radius, width, inner_radius);
#endif
#ifdef DISK_DELAY
                    disk_delay_set(radius, cosine, sine, energy, radial, tangent, crossing, disk_radius, disk_x, disk_y);
#endif
#if defined(LENS_DISK) && LENS_DISK == 3
                    // LENS-01/03 mode 3: the emission evaluated at parts of the footprint along its major
                    // axis and averaged over those on the annulus (the coverage below accounts for the rest).
                    vec3 emitted = vec3(0.0);
                    {
                        vec2 centre = vec2(dot(point, disk_x), dot(point, disk_y));
                        vec2 step_rg;
                        int parts = lens_disk_split(step_rg);
                        float weight = 0.0;
#ifdef SPECTRAL_DISK
                        // Neighbouring rays of a footprint share E and the angular momentum about the disk axis to high
                        // order, so g varies across it through the emission radius alone (LIGHT-01/02: within 0.6%).
                        float part_centre_g = spec_disk_g;
                        bool part_g = disk_part_g && infalling && disk_g_mode == 0 && disk_radius > 3.5;
                        float part_lz = part_g ? (energy - sqrt(1.0 - 3.0 / disk_radius) / spec_disk_g) * pow(disk_radius, 1.5) : 0.0;
#endif
                        for (int part = 0; part < parts; ++part) {
                            vec2 at = centre + (float(part) + 0.5 - 0.5 * float(parts)) * step_rg;
                            float at_radius = length(at);
                            float inside = step(inner_radius, at_radius) * step(at_radius, DISK_COVER_OUTER);
#ifdef SPECTRAL_DISK
                            if (part_g && inside > 0.0) {
                                spec_disk_g = sqrt(1.0 - 3.0 / at_radius) / max(energy - part_lz * pow(at_radius, -1.5), 1e-6);
                            }
#endif
                            emitted += inside * disk_emission(at, at_radius, width);
                            weight += inside;
                        }
#ifdef SPECTRAL_DISK
                        spec_disk_g = part_centre_g;
#endif
                        emitted = weight > 0.0 ? emitted / weight : disk_emission(centre, disk_radius, width);
                    }
#else
                    vec3 emitted = disk_emission(
                        vec2(dot(point, disk_x), dot(point, disk_y)), disk_radius, width);
#endif
#ifdef FLOW_DIAGNOSTICS
                    vec3 rest_emitted = emitted;
#endif
                    if (infalling) {
                        vec3 ray_tangent = orbit_direction(tangent, -radial, crossing);
                        vec3 disk_velocity = normalize(cross(disk_normal, outward));
                        float speed = inversesqrt(disk_radius - 2.0);
                        float gamma = inversesqrt(1.0 - speed * speed);
                        float emitted_frequency = gamma * (
                            energy * inversesqrt(1.0 - 2.0 / disk_radius)
                            + speed * angular_momentum / disk_radius * dot(ray_tangent, disk_velocity));
                        emitted = disk_shift(emitted, 1.0 / max(emitted_frequency, 1e-6));
                    }
#ifdef FLOW_DIAGNOSTICS
                    flow_path_probe.x += transmission * coverage * dot(rest_emitted, flow_luma);
                    flow_path_probe.y += transmission * coverage * dot(emitted, flow_luma);
                    flow_path_probe.z += 1.0;
#endif
#ifdef RING_VIEW
                    ring_add(crossing, transmission * coverage * emitted);
#endif
#ifdef DISK_DELAY_PROBE
                    emitted = disk_delay_probe(disk_radius);      // SCIENCE-01/02: end-to-end checks of the delay path (never compiled by a preset)
#endif
                    light += transmission * coverage * emitted;
                    transmission *= 1.0 - coverage;
                    if (transmission < 0.001) {
#ifdef RING_VIEW
                        ring_fate = 4;
#endif
                        return light;
                    }
                }
            }
            crossing += orbit_pi;
        }
#endif
#ifdef LENS_ORBIT_TABLE
        if (table_step && lens_table_from > 1) {      // H1/H2: the RK4 orbit continues unchanged
            angle = kept_angle;
            h = kept_h;
            state = kept_state;
            next = kept_next;
            lens_w = kept_w;
            lens_w_next = kept_wn;
            lens_v = kept_v;
            lens_v_next = kept_vn;
        }
#endif
        if (next.x <= 0.0) {
            float escape_angle = angle + h * state.x / (state.x - next.x);
            vec3 sky = normalize(orbit_direction(radial, tangent, escape_angle));
#ifdef LENS_FOOTPRINT
            float lens_f = state.x / (state.x - next.x);
            float lens_dphi = -mix(lens_w.x, lens_w_next.x, lens_f) / mix(state.y, next.y, lens_f);
            lens_exit = vec3(1.0, escape_angle, lens_dphi);
#ifdef RING_VIEW
            ring_fate = 1;
#endif
            break;   // the sky is added once, after the loop, for escaped and captured samples alike
#else
            vec3 background = sample_universe(origin, sky, footprint);
#ifdef RING_VIEW
            ring_fate = 1;
            ring_sky += transmission * (infalling ? sky_shift(background, 1.0 / energy) : background);
#endif
            return light + transmission * (infalling ? sky_shift(background, 1.0 / energy) : background);
#endif
        }
#ifdef LENS_ORBIT_TABLE
        // RING-01/03: a captured-side graded sub-sample inside r = 5 moving inward has no disk crossing left
        // (crossings inside 5 r_g are ignored above, and such an orbit only plunges): stop as capture would.
        if (lens_graded_captured && next.x >= 0.2 && next.y > 0.0) {
            break;
        }
#endif
        // An outward past-directed ray from the interior can cross into the exterior.
        if (next.x >= 0.5 && next.y >= 0.0) {
#ifdef RING_VIEW
            ring_fate = 2;
#endif
            break;
        }
        angle += h;
        state = next;
#ifdef LENS_SENSITIVITY
        lens_w = lens_w_next;
#endif
#ifdef LENS_DISK
        lens_v = lens_v_next;
#endif
    }
#ifdef LENS_FOOTPRINT
#ifdef LENS_DISK_GRADED
    lens_last_transmission = transmission;
    lens_last_escaped = lens_exit.x;
    if (lens_graded_skip_sky) {
        return light;
    }
#endif
    vec3 lens_light = lens_background(origin, radial, tangent, cosine, sine, radius, infalling, lens_exit, footprint);
#ifdef LENS_DISK_GRADED
    lens_last_sky = infalling ? sky_shift(lens_light, 1.0 / energy) : lens_light;
#endif
#ifdef RING_VIEW
    ring_sky += transmission * (infalling ? sky_shift(lens_light, 1.0 / energy) : lens_light);
#endif
    light += transmission * (infalling ? sky_shift(lens_light, 1.0 / energy) : lens_light);
#endif
    return light;
}

#ifdef FLOW_DIAGNOSTICS
layout(location = 1) out vec4 flow_first_output;
layout(location = 2) out vec4 flow_path_output;
#endif

#ifdef DISK_DIAGNOSTICS
layout(location = 1) out vec4 material_probe;
layout(location = 2) out vec4 transfer_probe;
layout(location = 3) out vec4 hdr_probe;
layout(location = 4) out vec4 midplane_probe;
#endif

#ifdef LENS_DISK_EXCEPTIONAL
uniform int lens_pass;               // 0 every sample (writes the flags), 1 the flagged samples, subdivided
uniform sampler2D lens_flags;
layout(location = 1) out vec4 lens_flag_output;
#endif

void main() {
    vec3 direction = scene_ray();
    float footprint = max(length(dFdx(direction)), length(dFdy(direction))) * footprint_scale;
    vec3 origin = infalling ? center + vec3(0.0, 0.0, observer_radius * gravitational_radius) : camera_position;
#ifdef RING_VIEW
    // The view direction's angle from the outward radial and the critical angle, for the overlay.
    vec3 ring_radial = infalling ? vec3(0.0, 0.0, 1.0) : normalize(origin - center);
    float ring_alpha = atan(length(cross(ring_radial, direction)), dot(ring_radial, direction));
    float ring_r = infalling ? observer_radius : length(origin - center) / gravitational_radius;
    float ring_cos = ring_critical_cosine(ring_r, infalling);
    float ring_alpha_c = atan(sqrt(max(1.0 - ring_cos * ring_cos, 0.0)), ring_cos);
    float ring_alpha_step = 0.5 * fwidth(ring_alpha);
#endif
#ifdef LENS_SENSITIVITY
    lens_pixel_x = dFdx(direction) * footprint_scale;
    lens_pixel_y = dFdy(direction) * footprint_scale;
#endif
#ifdef LENS_DISK_EXCEPTIONAL
    // LENS-01/03 two-pass exceptional integration (lens_disk.glsl). Pass 0 renders every sample and
    // flags those whose disk footprint is not linear; pass 1 runs on the flagged samples only, splitting
    // each into LENS_DISK_SUBDIVISION^2 sub-samples (first-order directions from the screen derivatives,
    // footprints divided accordingly). One lensed_scene call site serves both passes.
#ifdef RING_VIEW
    ring_reset();
    ring_sky_part = ring_view == 22 ? 1 : (ring_view == 23 ? 2 : 0);
#endif
    int parts = 1;
    bool graded = false;
    if (lens_pass == 1) {
        float flag = texelFetch(lens_flags, ivec2(gl_FragCoord.xy), 0).r;
        if (flag < 0.5) {
            discard;
        }
        parts = LENS_DISK_SUBDIVISION;
#ifdef LENS_DISK_GRADED
        graded = flag > 1.5;
#endif
    }
    vec3 base_x = lens_pixel_x;
    vec3 base_y = lens_pixel_y;
#ifdef SKY_PARENT_PSF
    if (parts > 1) {
        sky_parent_footprint = footprint;     // SKY-01/02: star kernels at the parent pixel's width
    }
#endif
    vec3 light = vec3(0.0);
    float nonlinear = 0.0;
    float edge = 0.0;
#ifdef LENS_DISK_GRADED
    // RING-01/02: near-critical samples, graded sub-sampling (lens_disk.glsl), weights exact, sum 1.
    if (graded) {
        LensGraded gf = lens_graded_frame(direction, base_x, base_y);
        float escaped_transmission = 0.0;
        float escaped_weight = 0.0;
#ifdef LENS_FOOTPRINT
        lens_graded_skip_sky = true;
#endif
        vec3 axis_u = gf.uh.x * base_x + gf.uh.y * base_y;
        vec3 axis_v = gf.vh.x * base_x + gf.vh.y * base_y;
        for (int i = 0; i < LENS_DISK_GRADED_U; ++i) {
            vec2 cell = lens_graded_cell(-gf.half_u, gf.half_u, gf.uc, i, LENS_DISK_GRADED_U, lens_graded_dmin);
            float strip_e = lens_graded_e;
            float w = lens_disk_trapezoid_cdf(cell.y, gf.a, gf.b) - lens_disk_trapezoid_cdf(cell.x, gf.a, gf.b);
            if (w <= 0.0) {
                continue;
            }
            float um = 0.5 * (cell.x + cell.y);
            vec2 chord = lens_graded_chord(gf, um);
            float len = chord.y - chord.x;
            for (int j = 0; j < LENS_DISK_GRADED_V; ++j) {
                float v = chord.x + (float(j) + 0.5) / float(LENS_DISK_GRADED_V) * len;
                vec3 ray = normalize(direction + um * axis_u + v * axis_v);
                float wide = cell.y - cell.x;
                float tall = len / float(LENS_DISK_GRADED_V);
                lens_pixel_x = wide * axis_u;
                lens_pixel_y = tall * axis_v;
                lens_disk_linearity = vec2(0.0);
                lens_disk_edge = 0.0;
                float weight = w / float(LENS_DISK_GRADED_V);
#ifdef RING_VIEW
                vec3 kept[5] = ring_orders;
                vec3 kept_sky = ring_sky;
                ring_reset();
#endif
#ifdef LENS_ORBIT_TABLE
                if (strip_e < 0.0) {
                    lens_table_set(-strip_e * gf.scale);
                }
                lens_graded_captured = strip_e > 0.0;
#endif
                light += weight * lensed_scene(origin, ray, footprint * max(wide, tall));
#ifdef LENS_ORBIT_TABLE
                lens_table_active = false;
                lens_graded_captured = false;
#endif
                escaped_transmission += weight * lens_last_escaped * lens_last_transmission;
                escaped_weight += weight * lens_last_escaped;
#ifdef RING_VIEW
                for (int k = 0; k < 5; ++k) {
                    ring_orders[k] = kept[k] + weight * ring_orders[k];
                }
                ring_sky = kept_sky + weight * ring_sky;
#endif
            }
        }
#ifdef LENS_FOOTPRINT
        // The sky over the whole footprint, once (the parent sample), weighted by the sub-samples' mean
        // transmission over their escaping part.
        lens_graded_skip_sky = false;
        lens_pixel_x = base_x;
        lens_pixel_y = base_y;
#ifdef RING_VIEW
        vec3 kept_orders[5] = ring_orders;
        vec3 kept_ring_sky = ring_sky;
#endif
        lensed_scene(origin, direction, footprint);
        float mean_transmission = escaped_weight > 0.0 ? escaped_transmission / escaped_weight : 0.0;
        light += mean_transmission * lens_last_sky;
#ifdef RING_VIEW
        ring_orders = kept_orders;
        ring_sky = kept_ring_sky + mean_transmission * lens_last_sky;
#endif
#endif
        parts = 1;
    } else
#endif
    for (int k = 0; k < parts * parts; ++k) {
        vec2 s = (vec2(float(k % parts), float(k / parts)) + 0.5) / float(parts) - 0.5;
        vec3 ray = normalize(direction + s.x * base_x + s.y * base_y);
        lens_pixel_x = base_x / float(parts);
        lens_pixel_y = base_y / float(parts);
        lens_disk_linearity = vec2(0.0);
        lens_disk_edge = 0.0;
        light += lensed_scene(origin, ray, footprint / float(parts));
        nonlinear = max(nonlinear, max(lens_disk_linearity.x, lens_disk_linearity.y));
        edge = max(edge, lens_disk_edge);
    }
    light /= float(parts * parts);
#ifdef RING_VIEW
    for (int k = 0; k < 5; ++k) {
        ring_orders[k] /= float(parts * parts);
    }
    ring_sky /= float(parts * parts);
#endif
    bool exceptional = nonlinear > lens_disk_limit || edge > lens_disk_edge_limit;
    float flag = exceptional ? 1.0 : 0.0;
#ifdef LENS_DISK_GRADED
    if (infalling && lens_graded_near(lens_graded_frame(direction, base_x, base_y))) {
        flag = 2.0;
    }
#endif
    lens_flag_output = vec4(flag, nonlinear, edge, 1.0);
#else
#ifdef RING_VIEW
    ring_reset();
    ring_sky_part = ring_view == 22 ? 1 : (ring_view == 23 ? 2 : 0);
#endif
    vec3 light = lensing_mode == 0
        ? black_hole_scene(camera_position, direction, footprint)
        : lensed_scene(origin, direction, footprint);
#endif
#ifdef RING_VIEW
    light = ring_select(light, ring_alpha, ring_alpha_c, ring_alpha_step);
#endif
    vec3 exposed = exposure * light;
    // LIGHT-01/01: the stored scene value is exposed * scene_scale (scene_scale 1 by default; reversed by the offline
    // accumulation). The half-float target holds at most 65,504: values above 60,000 are clamped there, and alpha
    // carries an explicit clipping flag (1 + clipped), accumulated with the samples. SCENE_F32 (float32 target): no clamp.
    vec3 stored = exposed * scene_scale;
#ifdef SCENE_F32
    float clipped = 0.0;
#else
    float clipped = any(greaterThan(stored, vec3(60000.0))) ? 1.0 : 0.0;
    stored = min(stored, vec3(60000.0));
#endif
#ifdef SPEC_ATMOSPHERE
    clipped += 1024.0 * spec_out_of_domain;      // LIGHT-01/02: alpha - 1 = clipped fraction + 1024 x out-of-domain fraction
#endif
    fragment_color = render_hdr ? vec4(stored, 1.0 + clipped) : display_color(exposed);
#ifdef FLOW_DIAGNOSTICS
    flow_first_output = flow_first_probe;
    flow_path_output = flow_path_probe;
#endif
#ifdef DISK_DIAGNOSTICS
    material_probe = diagnostic_material / max(1e-9, diagnostic_weight);
    transfer_probe = diagnostic_transfer;
    hdr_probe = vec4(dot(exposed, plasma_luma), max(exposed.r, max(exposed.g, exposed.b)),
                     diagnostic_weight, dot(light, plasma_luma));
    midplane_probe = diagnostic_midplane;
#endif
}
