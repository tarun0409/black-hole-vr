// SKY-01 (experimental; compiled only with SKY_CATALOGUE): the population-model sky (cosmic_engine/sky_catalogue.py).
// The background is a celestial sphere at infinity: radiance depends on direction only (no origin, no parallax).
//
//   resolved stars   catalogue records (direction, linear-sRGB flux, effective temperature), bucketed into the
//                    cells of an equi-angular cube map; each star is a flux-normalised Gaussian kernel. The
//                    kernel's width is the observer-plane point-spread function (pixel integration, 0.62 pixel
//                    sigma as the production stars, or a wider presentation PSF) mapped to the source plane by the
//                    lens stretch: a point source keeps its image size and carries magnified flux mu F.
//   resolved mean    where a kernel outgrows the probe window, the stars' mean radiance (a mip-mapped cube map of
//                    the same catalogue) replaces the sum: the converged value, which varies over the sky.
//   unresolved light stars fainter than the catalogue limit, integrated from the same population model (cube map).
//   extended sources analytic Sersic profiles (galaxies), surface brightness in the same units.

uniform sampler2D sky_star_pos;        // RGBA32F: direction xyz, luminance flux
uniform sampler2D sky_star_rgb;        // RGBA32F: linear sRGB flux, effective temperature (K)
uniform usampler2D sky_cells;          // RG32UI: first record, record count; (n, 6 n) for the six faces
uniform samplerCube sky_diffuse;       // unresolved starlight radiance
uniform samplerCube sky_mean;          // resolved stars' mean radiance, mip-mapped
uniform int sky_cell_n;                // cells per face edge
uniform int sky_rec_width;             // records per texture row
uniform float sky_mean_texel;          // radians per sky_mean base texel (face centre)
uniform float sky_psf;                 // presentation PSF sigma (radians, observer plane); 0: pixel integration only
uniform int sky_solo;                  // diagnostic: only this record (all its lensed images); -1 for all
uniform bool sky_force_mean;           // diagnostic: the resolved stars' mean everywhere (the converged field)
uniform int sky_sources;               // extended sources in use (<= 4)
uniform vec3 sky_src_centre[4];
uniform vec3 sky_src_major[4];         // unit vector along the major axis (tangent at the centre)
uniform vec4 sky_src_shape[4];         // disk scale length (rad), axis ratio, bulge Re (rad), unused
uniform vec3 sky_src_rgb[4];           // disk central surface brightness (linear sRGB radiance)
uniform vec3 sky_src_bulge_rgb[4];

#ifndef SKY_PROBE_MAX
#define SKY_PROBE_MAX 5
#endif
#ifndef SKY_CELL_STARS_MAX
#define SKY_CELL_STARS_MAX 96
#endif

// SKY-01/02 (SKY_PARENT_PSF): the parent pixel's footprint while a flagged sample is subdivided, so every
// sub-sample evaluates star kernels of the parent pixel's width (0 outside subdivision). Without it, sub-samples
// evaluate kernels a factor `parts` narrower: the flagged pixel draws its stars concentrated while its unflagged
// neighbours draw them spread, so flux is partly duplicated and a flag flipping at its threshold makes stars sparkle.
float sky_parent_footprint = 0.0;

// SKY-01/02 (SKY_GAIN): an artistic background-to-disk radiance ratio, applied to the sky only. It is not an observer
// exposure (which scales the disk too) and not a property of the population; 1 is the presentation-scale parity.
#ifdef SKY_GAIN
uniform float sky_gain;
#define SKY_G(x) ((x) * sky_gain)
#else
#define SKY_G(x) (x)
#endif

// LIGHT-01/01 (SKY_SPECTRAL): every source's colour comes from its rest-frame luminance and its spectral parameters,
// transported to the sample's frequency ratio sky_spec_g (light_spectral.glsl); the legacy RGB records are not used.
vec3 sky_record_colour(sampler2D rgb_tex, ivec2 at, float lum) {
#ifdef SKY_SPECTRAL
    spec_check_g(sky_spec_g);      // LIGHT-01/02: only lookups that happen raise the out-of-domain flag
#endif
#ifdef SPEC_ATMOSPHERE
    return lum * spec_record(texelFetch(rgb_tex, at, 0).w, sky_spec_g);
#elif defined(SKY_SPECTRAL)
    vec2 ta = spec_unpack(texelFetch(rgb_tex, at, 0).w);
    return lum * spec_source(ta.x, ta.y, sky_spec_g);
#else
    return texelFetch(rgb_tex, at, 0).rgb;
#endif
}

vec3 sky_mean_rgb(vec3 d, float lod) {
#ifdef SPEC_ATMOSPHERE
    sky_basis_update(sky_spec_g);
    return sky_population(textureLod(sky_mean_k0, d, lod), textureLod(sky_mean_k1, d, lod), textureLod(sky_mean_k2, d, lod), 12);
#elif defined(SKY_SPECTRAL)
    return spec_luma(textureLod(sky_mean, d, lod).rgb) * spec_pop(spec_pop_mean, d, sky_spec_g);
#else
    return textureLod(sky_mean, d, lod).rgb;
#endif
}

vec3 sky_diffuse_rgb(vec3 d, float lod) {
#ifdef SKY_SPECTRAL
    spec_check_g(sky_spec_g);
#endif
#ifdef SPEC_ATMOSPHERE
    float l = max(lod - 1.0, 0.0);              // these cubes have half the RGB cube's resolution
    sky_basis_update(sky_spec_g);
    return sky_population(textureLod(sky_diffuse_k0, d, l), textureLod(sky_diffuse_k1, d, l), textureLod(sky_diffuse_k2, d, l), 0);
#elif defined(SKY_SPECTRAL)
    return spec_luma(textureLod(sky_diffuse, d, lod).rgb) * spec_pop(spec_pop_diffuse, d, sky_spec_g);
#else
    return textureLod(sky_diffuse, d, lod).rgb;
#endif
}

ivec2 sky_cell(vec3 d) {
    // Cube face as the GL convention (+X, -X, +Y, -Y, +Z, -Z); equi-angular coordinates within the face.
    vec3 a = abs(d);
    int face;
    float sc, tc, ma;
    if (a.x >= a.y && a.x >= a.z) {
        face = d.x > 0.0 ? 0 : 1; ma = a.x; sc = d.x > 0.0 ? -d.z : d.z; tc = -d.y;
    } else if (a.y >= a.z) {
        face = d.y > 0.0 ? 2 : 3; ma = a.y; sc = d.x; tc = d.y > 0.0 ? d.z : -d.z;
    } else {
        face = d.z > 0.0 ? 4 : 5; ma = a.z; sc = d.z > 0.0 ? d.x : -d.x; tc = -d.y;
    }
    vec2 uv = atan(vec2(sc, tc) / ma) * (4.0 / 3.141592653589793);    // [-1, 1]
    ivec2 ij = clamp(ivec2(floor((uv * 0.5 + 0.5) * float(sky_cell_n))), ivec2(0), ivec2(sky_cell_n - 1));
    return ivec2(ij.x, face * sky_cell_n + ij.y);
}

vec3 sky_cell_sum(ivec2 cell, vec3 source, vec3 axis_e, vec3 axis_n, vec2 sigma) {
    uvec2 range = texelFetch(sky_cells, cell, 0).xy;
    vec3 sum = vec3(0.0);
    vec2 inv = 1.0 / (sigma * sigma);
    float norm = 1.0 / (6.283185307179586 * sigma.x * sigma.y);
    for (int k = 0; k < SKY_CELL_STARS_MAX; ++k) {
        if (uint(k) >= range.y) {
            break;
        }
        int index = int(range.x) + k;
        ivec2 at = ivec2(index % sky_rec_width, index / sky_rec_width);
        vec4 pos = texelFetch(sky_star_pos, at, 0);
        vec3 offset = pos.xyz - source;
        vec2 t = vec2(dot(offset, axis_e), dot(offset, axis_n));
        float q = t.x * t.x * inv.x + t.y * t.y * inv.y;
        if (q < 18.0) {
            sum += sky_record_colour(sky_star_rgb, at, pos.w) * (norm * exp(-0.5 * q));
        }
    }
    return sum;
}

#ifdef SKY_BRIGHT
uniform sampler2D sky_bright_pos;      // RGBA32F: direction xyz, luminance flux (the bright set, by coarse cell)
uniform sampler2D sky_bright_rgb;      // RGBA32F: linear sRGB flux, effective temperature
uniform usampler2D sky_bright_cells;   // RG32UI: first record, count; (nb, 6 nb)
uniform int sky_bright_n;              // coarse cells per face edge
uniform int sky_bright_width;          // records per texture row
#ifndef SKY_BRIGHT_STEPS
#define SKY_BRIGHT_STEPS 96
#endif

ivec2 sky_bright_cell(vec3 d) {
    vec3 a = abs(d);
    int face;
    float sc, tc, ma;
    if (a.x >= a.y && a.x >= a.z) {
        face = d.x > 0.0 ? 0 : 1; ma = a.x; sc = d.x > 0.0 ? -d.z : d.z; tc = -d.y;
    } else if (a.y >= a.z) {
        face = d.y > 0.0 ? 2 : 3; ma = a.y; sc = d.x; tc = d.y > 0.0 ? d.z : -d.z;
    } else {
        face = d.z > 0.0 ? 4 : 5; ma = a.z; sc = d.z > 0.0 ? d.x : -d.x; tc = -d.y;
    }
    vec2 uv = atan(vec2(sc, tc) / ma) * (4.0 / 3.141592653589793);
    ivec2 ij = clamp(ivec2(floor((uv * 0.5 + 0.5) * float(sky_bright_n))), ivec2(0), ivec2(sky_bright_n - 1));
    return ivec2(ij.x, face * sky_bright_n + ij.y);
}

vec3 sky_bright_cell_sum(ivec2 cell, vec3 source, vec3 axis_e, vec3 axis_n, vec2 sigma) {
    uvec2 range = texelFetch(sky_bright_cells, cell, 0).xy;
    vec3 sum = vec3(0.0);
    vec2 inv = 1.0 / (sigma * sigma);
    float norm = 1.0 / (6.283185307179586 * sigma.x * sigma.y);
    for (int k = 0; k < 64; ++k) {
        if (uint(k) >= range.y) {
            break;
        }
        int index = int(range.x) + k;
        ivec2 at = ivec2(index % sky_bright_width, index / sky_bright_width);
        vec4 star_pos = texelFetch(sky_bright_pos, at, 0);
        vec3 star = star_pos.xyz;
        if (dot(star, source) < 0.5) {
            continue;
        }
        vec3 offset = star - source;
        vec2 t = vec2(dot(offset, axis_e), dot(offset, axis_n));
        float q = t.x * t.x * inv.x + t.y * t.y * inv.y;
        if (q < 18.0) {
            sum += sky_record_colour(sky_bright_rgb, at, star_pos.w) * (norm * exp(-0.5 * q));
        }
    }
    return sum;
}

vec3 sky_bright_stars(vec3 source, vec3 axis_e, vec3 axis_n, vec2 sigma) {
    // Walk the coarse cells along the kernel's major axis (great circle), and across it where the minor reach
    // spans cells: the kernel may be stretched over many degrees near the critical curve.
    bool radial = sigma.x >= sigma.y;
    vec3 major = radial ? axis_e : axis_n;
    vec3 minor_axis = radial ? axis_n : axis_e;
    float reach_major = min(3.0 * max(sigma.x, sigma.y), 1.4);
    float reach_minor = min(3.0 * min(sigma.x, sigma.y), 1.4);
    float cell = 1.5707963 / float(sky_bright_n) * 0.70;
    int n_major = int(min(ceil(2.0 * reach_major / (0.5 * cell)) + 1.0, float(SKY_BRIGHT_STEPS)));
    int n_minor = int(min(ceil(2.0 * reach_minor / (0.5 * cell)) + 1.0, 3.0));
    vec3 total = vec3(0.0);
    ivec2 seen[64];                       // every coarse cell is summed once (rows across the kernel overlap)
    int count = 0;
    for (int j = 0; j < 3; ++j) {
        if (j >= n_minor) {
            break;
        }
        float om = n_minor > 1 ? reach_minor * (2.0 * float(j) / float(n_minor - 1) - 1.0) : 0.0;
        vec3 row = cos(om) * source + sin(om) * minor_axis;
        // Cell edges are great circles, so a row (a great-circle arc shorter than pi) crosses each convex cell once:
        // within a row only consecutive repeats occur. Only cells of earlier rows need a search.
        int row_start = count;
        ivec2 previous = ivec2(-1);
        for (int i = 0; i < SKY_BRIGHT_STEPS; ++i) {
            if (i >= n_major || count >= 64) {
                break;
            }
            float o = n_major > 1 ? reach_major * (2.0 * float(i) / float(n_major - 1) - 1.0) : 0.0;
            ivec2 c = sky_bright_cell(cos(o) * row + sin(o) * major);
            if (c == previous) {
                continue;
            }
            previous = c;
            bool repeated = false;
            for (int m = 0; m < 64; ++m) {
                if (m >= row_start || repeated) {
                    break;
                }
                repeated = seen[m] == c;
            }
            if (repeated) {
                continue;
            }
            seen[count] = c;
            count += 1;
            total += sky_bright_cell_sum(c, source, axis_e, axis_n, sigma);
        }
    }
    return total;
}
#endif

#if defined(SKY_BRIGHT) && defined(SKY_SIGNIFICANCE)
// SKY-01/03 P1: radiative significance. An upper bound on any explicit star's flux within the walk's reach, from an
// atlas of per-texel maxima (GL cube texels at 32 >> L per face edge), sampled along the walk's own rows at a level
// whose smallest texel (about a third of the face-centre texel) is at least twice the sample spacing.
uniform samplerCube sky_mean_bright;    // the explicit set's mean radiance (faint + bright mean = all-star mean)
uniform sampler2D sky_bright_max;       // R32F atlas (63 x 192)
uniform float sky_sig_eps;              // significance threshold on peak / local mean radiance

float sky_bright_max_at(vec3 d, int level) {
    vec3 a = abs(d);
    int face;
    float sc, tc, ma;
    if (a.x >= a.y && a.x >= a.z) {
        face = d.x > 0.0 ? 0 : 1; ma = a.x; sc = d.x > 0.0 ? -d.z : d.z; tc = -d.y;
    } else if (a.y >= a.z) {
        face = d.y > 0.0 ? 2 : 3; ma = a.y; sc = d.x; tc = d.y > 0.0 ? d.z : -d.z;
    } else {
        face = d.z > 0.0 ? 4 : 5; ma = a.z; sc = d.z > 0.0 ? d.x : -d.x; tc = -d.y;
    }
    int n = 32 >> level;
    ivec2 ij = clamp(ivec2(floor((vec2(sc, tc) / ma * 0.5 + 0.5) * float(n))), ivec2(0), ivec2(n - 1));
    return texelFetch(sky_bright_max, ivec2(64 - (64 >> level) + ij.x, face * 32 + ij.y), 0).r;
}

float sky_bright_bound(vec3 source, vec3 axis_e, vec3 axis_n, vec2 sigma) {
    bool radial = sigma.x >= sigma.y;
    vec3 major = radial ? axis_e : axis_n;
    vec3 minor_axis = radial ? axis_n : axis_e;
    float reach_major = min(3.0 * max(sigma.x, sigma.y), 1.4);
    float reach_minor = min(3.0 * min(sigma.x, sigma.y), 1.4);
    int level = 0;
    for (; level < 5; ++level) {
        float tmin = 0.6667 / float(32 >> level);
        if (2.0 * reach_major <= 6.0 * tmin && reach_minor <= 0.5 * tmin) {
            break;
        }
    }
    float tmin = 0.6667 / float(32 >> level);
    int n_major = min(int(ceil(2.0 * reach_major / (0.5 * tmin))) + 1, 13);
    int n_minor = reach_minor > 0.25 * tmin ? 3 : 1;
    float m = 0.0;
    for (int j = 0; j < 3; ++j) {
        if (j >= n_minor) {
            break;
        }
        float om = n_minor > 1 ? reach_minor * (2.0 * float(j) / float(n_minor - 1) - 1.0) : 0.0;
        vec3 row = cos(om) * source + sin(om) * minor_axis;
        for (int i = 0; i < 13; ++i) {
            if (i >= n_major) {
                break;
            }
            float o = n_major > 1 ? reach_major * (2.0 * float(i) / float(n_major - 1) - 1.0) : 0.0;
            m = max(m, sky_bright_max_at(cos(o) * row + sin(o) * major, level));
        }
    }
    return m;
}
#endif

vec3 sky_stars(vec3 source, vec3 axis_e, vec3 axis_n, vec2 sigma) {
    // Sum the kernels of the stars in every cell the kernel's 3-sigma box touches. The box is probed at half
    // the smallest cell size (equi-angular cells are within a factor 1.4 of each other), so no touched cell is
    // missed; repeated cells are skipped. Beyond SKY_PROBE_MAX probes per axis, blend to the mean map.
    if (sky_solo >= 0) {
        // Diagnostic: the one selected star's kernel, evaluated directly (exact at any kernel size).
        ivec2 at = ivec2(sky_solo % sky_rec_width, sky_solo / sky_rec_width);
        vec4 star_pos = texelFetch(sky_star_pos, at, 0);
        vec3 star = star_pos.xyz;
        if (dot(star, source) < 0.5) {
            return vec3(0.0);     // the tangent-plane test is only valid near the star (not at its antipode)
        }
        vec3 offset = star - source;
        vec2 t = vec2(dot(offset, axis_e), dot(offset, axis_n)) / sigma;
        return sky_record_colour(sky_star_rgb, at, star_pos.w) * exp(-0.5 * dot(t, t)) / (6.283185307179586 * sigma.x * sigma.y);
    }
    float cell = 1.5707963 / float(sky_cell_n) * 0.70;
    vec2 reach = 3.0 * sigma;
    vec2 need = ceil(2.0 * reach / (0.5 * cell)) + 1.0;
    float limit = float(SKY_PROBE_MAX);
    float coverage = sky_force_mean ? 0.0 : 1.0 - smoothstep(0.6 * limit, limit, max(need.x, need.y));
    vec3 total = vec3(0.0);
    if (coverage > 0.0) {
        ivec2 n = ivec2(min(need, vec2(limit)));
        ivec2 seen[SKY_PROBE_MAX * SKY_PROBE_MAX];
        int count = 0;
        for (int i = 0; i < SKY_PROBE_MAX; ++i) {
            if (i >= n.x) {
                break;
            }
            float oe = n.x > 1 ? reach.x * (2.0 * float(i) / float(n.x - 1) - 1.0) : 0.0;
            for (int j = 0; j < SKY_PROBE_MAX; ++j) {
                if (j >= n.y) {
                    break;
                }
                float on = n.y > 1 ? reach.y * (2.0 * float(j) / float(n.y - 1) - 1.0) : 0.0;
                ivec2 c = sky_cell(normalize(source + oe * axis_e + on * axis_n));
                bool repeated = false;
                for (int m = 0; m < SKY_PROBE_MAX * SKY_PROBE_MAX; ++m) {
                    if (m >= count) {
                        break;
                    }
                    repeated = repeated || seen[m] == c;
                }
                if (!repeated) {
                    seen[count] = c;
                    count += 1;
                    total += sky_cell_sum(c, source, axis_e, axis_n, sigma);
                }
            }
        }
    }
    if (coverage >= 1.0) {
        return total;
    }
#ifdef SKY_BRIGHT
    // SKY-01/02 hybrid: the mean map holds the faint stars only; the bright set is evaluated explicitly (exact kernels),
    // so individually significant images keep their position, width and peak where the cell probes give out.
    if (coverage < 1.0) {
        float lod_b = log2(max(2.5 * max(sigma.x, sigma.y) / sky_mean_texel, 1.0));
#ifdef SKY_SIGNIFICANCE
        // P1: walk only where some explicit star could stand out against the local mean (soft switch, so the
        // representation changes gradually); elsewhere the explicit set enters through its own mean map. Every star
        // is in exactly one of the faint mean, the explicit walk or the explicit set's mean (weights w and 1 - w).
        vec3 faint_mean = textureLod(sky_mean, source, lod_b).rgb;
        vec3 bright_mean = textureLod(sky_mean_bright, source, lod_b).rgb;
        float peak = sky_bright_bound(source, axis_e, axis_n, sigma) / (6.283185307179586 * sigma.x * sigma.y);
        float local = max(dot(faint_mean + bright_mean, vec3(0.2126, 0.7152, 0.0722)), 1e-30);
        float w = smoothstep(0.5 * sky_sig_eps, 2.0 * sky_sig_eps, peak / local);
        vec3 bright = (1.0 - w) * bright_mean;
        if (w > 0.0) {
            bright += w * sky_bright_stars(source, axis_e, axis_n, sigma);
        }
        return coverage * total + (1.0 - coverage) * (faint_mean + bright);
#else
        return coverage * total + (1.0 - coverage) * (sky_mean_rgb(source, lod_b) + sky_bright_stars(source, axis_e, axis_n, sigma));
#endif
    }
#endif
    // The converged value: the resolved mean filtered over the kernel's extent.
    float lod = log2(max(2.5 * max(sigma.x, sigma.y) / sky_mean_texel, 1.0));
    return coverage * total + (1.0 - coverage) * sky_mean_rgb(source, lod);
}

vec3 sky_extended(vec3 d) {
    vec3 light = vec3(0.0);
    for (int i = 0; i < 4; ++i) {
        if (i >= sky_sources) {
            break;
        }
        vec3 c = sky_src_centre[i];
        float cosine = dot(d, c);
        if (cosine < 0.9) {
            continue;
        }
        vec3 major = sky_src_major[i];
        vec3 minor = cross(c, major);
        vec2 t = vec2(dot(d, major), dot(d, minor));          // gnomonic-like offsets (radians, small)
        vec4 s = sky_src_shape[i];
        float r_disk = length(vec2(t.x, t.y / s.y)) / s.x;      // inclined exponential disk
        float r_bulge = length(vec2(t.x, t.y / max(s.y, 0.6))) / s.z;
        // Exponential disk (Sersic n = 1) and de Vaucouleurs bulge (n = 4, normalised at its effective radius,
        // b_4 = 7.669), truncated where both are negligible.
        light += sky_src_rgb[i] * exp(-r_disk) * (r_disk < 12.0 ? 1.0 : 0.0);
        light += sky_src_bulge_rgb[i] * exp(-7.669 * (pow(max(r_bulge, 1e-4), 0.25) - 1.0)) * (r_bulge < 40.0 ? 1.0 : 0.0);
    }
    return light;
}



vec3 sky_tangent(vec3 d) {
    vec3 helper = abs(d.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
    return normalize(cross(helper, d));
}


#ifdef SKY_GALAXY_V2
// SKY-01/02 structured galaxies (sky02): radiance fields in each galaxy's own disk plane, de-projected from the fixed
// sky orientation (line of nodes along `major`, inclination through the projected axis ratio). Per source, 8 vec4:
//   0 centre.xyz, cos(maximum radius)          1 major.xyz, projected axis ratio of the disk
//   2 disk scale r_d (rad), bulge R_e (rad), bulge axis ratio, seed
//   3 arm pitch at 2 r_d (rad), pitch change per r_d (rad), arm count, arm phase
//   4 arm contrast, arm width (fraction of a period), dust optical depth, star-forming knot rate
//   5 disk central radiance rgb, small-scale variation amplitude
//   6 young (arm) population radiance rgb, knot radiance factor
//   7 bulge radiance at R_e rgb, near-side sign (+1/-1: which side of the minor axis faces the observer)
uniform vec4 sky_gal[32];
#ifdef SKY_SPECTRAL
uniform vec4 sky_gal_spec[4];          // LIGHT-01/01: per source T_eff of the disk, young and bulge populations; foreground A_V
#endif

vec3 sky_gal_colour(vec3 rest_rgb, int k, int component) {
#ifdef SPEC_ATMOSPHERE
    return spec_luma(rest_rgb) * spec_column(float(3 * spec_columns + component), sky_gal_spec[k].w, sky_spec_g);
#elif defined(SKY_SPECTRAL)
    vec4 sp = sky_gal_spec[k];
    float t = component == 0 ? sp.x : (component == 1 ? sp.y : sp.z);
    return spec_luma(rest_rgb) * spec_source(t, sp.w, sky_spec_g);
#else
    return rest_rgb;
#endif
}

float sky_hash21(vec2 p, float seed) {
    p = fract(p * vec2(0.1031, 0.1030) + seed * 0.0973);
    p += dot(p, p.yx + 33.33);
    return fract((p.x + p.y) * p.x);
}

float sky_vnoise(vec2 p, float seed) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = sky_hash21(i, seed), b = sky_hash21(i + vec2(1.0, 0.0), seed);
    float c = sky_hash21(i + vec2(0.0, 1.0), seed), d = sky_hash21(i + vec2(1.0, 1.0), seed);
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

vec3 sky_galaxy(vec3 d, int k) {
    vec4 p0 = sky_gal[8 * k], p1 = sky_gal[8 * k + 1], p2 = sky_gal[8 * k + 2], p3 = sky_gal[8 * k + 3];
    vec4 p4 = sky_gal[8 * k + 4], p5 = sky_gal[8 * k + 5], p6 = sky_gal[8 * k + 6], p7 = sky_gal[8 * k + 7];
    float cosine = dot(d, p0.xyz);
    if (cosine < p0.w) {
        return vec3(0.0);
    }
    vec3 minor = cross(p0.xyz, p1.xyz);
    vec2 t = vec2(dot(d, p1.xyz), dot(d, minor)) / cosine;          // gnomonic sky offsets (rad)
    vec2 g = vec2(t.x, t.y / p1.w) / p2.x;                          // disk plane, in scale lengths
    float R = length(g);
    float theta = atan(g.y, g.x);
    float seed = p2.w;
    // Small-scale stellar-density variation (two octaves, in the disk plane).
    float grain = 1.0 + p5.w * ((sky_vnoise(g * 6.0, seed) - 0.5) + 0.5 * (sky_vnoise(g * 17.0, seed + 3.0) - 0.5));
    // Logarithmic spiral arms with a pitch that changes with radius; phase along the arm from the integrated pitch.
    float pitch = clamp(p3.x + p3.y * (R - 2.0), 0.12, 0.7);
    float wind = log(max(R, 0.08)) / tan(pitch);
    float phase = p3.z * (theta - wind - p3.w);
    // Irregular arms: brightness and width modulated along each arm (noise in log R and arm index).
    float arm_id = floor(fract((theta - wind - p3.w) / 6.2831853 * p3.z) * p3.z);
    float along = sky_vnoise(vec2(log(max(R, 0.08)) * 3.0, arm_id * 7.1), seed + 11.0);
    float width = p4.y * (0.7 + 0.6 * along);
    float wave = 0.5 + 0.5 * cos(phase);
    float arm = pow(wave, 1.0 / max(width, 0.05)) * (0.55 + 0.9 * along);
    float arm_zone = smoothstep(0.6, 1.4, R) * (1.0 - smoothstep(3.5, 5.0, R));
    // Dust lane on the concave (inner) edge of each arm: shifted phase, narrower.
    float lane = pow(0.5 + 0.5 * cos(phase + 0.9), 1.0 / max(0.5 * width, 0.04));
    float tau = p4.z * lane * arm_zone * exp(-0.35 * R) * (0.6 + 0.8 * sky_vnoise(g * 9.0, seed + 5.0));
    // Star-forming knots: compact clumps along the arms.
    float knot_field = sky_vnoise(g * 22.0, seed + 17.0);
    float knots = smoothstep(1.0 - p4.w, 1.0, knot_field) * arm * arm_zone;
    float disk = exp(-R) * grain * (R < 7.0 ? 1.0 : 0.0);
    vec3 c_disk = sky_gal_colour(p5.rgb, k, 0);
    vec3 c_young = sky_gal_colour(p6.rgb, k, 1);
    vec3 light = c_disk * disk * (1.0 + p4.x * arm * arm_zone) * exp(-tau);
    light += c_young * arm * arm_zone * exp(-R) * exp(-0.5 * tau);
    light += c_young * p6.w * knots * exp(-R * 0.8);
    // de Vaucouleurs bulge (oblate, seen at the disk's inclination); the dust in the plane hides its far half
    // where it lies behind the disk (the near side of the minor axis, p7.w).
    float rb = length(vec2(t.x, t.y / max(p2.z, 0.05))) / p2.y;
    float bulge = exp(-7.669 * (pow(max(rb, 1e-4), 0.25) - 1.0)) * (rb < 40.0 ? 1.0 : 0.0);
    float behind = smoothstep(-0.2, 0.2, p7.w * t.y / max(p2.y, 1e-6));
    light += sky_gal_colour(p7.rgb, k, 2) * bulge * exp(-tau * behind);
    return light;
}

vec3 sky_extended_v2(vec3 d) {
    vec3 light = vec3(0.0);
    for (int k = 0; k < 4; ++k) {
        if (k >= sky_sources) {
            break;
        }
        light += sky_galaxy(d, k);
    }
    return light;
}
#endif

vec3 sky_extended_any(vec3 d) {
#ifdef SKY_GALAXY_V2
    return sky_extended_v2(d);
#else
    return sky_extended(d);
#endif
}

vec3 sky_diffuse_at(vec3 d) {
    return SKY_G(sky_diffuse_rgb(d, 0.0) + sky_extended_any(d));
}

vec3 sky_universe(vec3 direction, float footprint) {
    // Unlensed view (the production black hole scene's direct sky and the plain universe view): isotropic
    // kernel of the pixel's angular size; the diffuse light at the pixel's level of detail.
    vec3 e = sky_tangent(direction);
    vec3 n = cross(direction, e);
    float sigma = max(sky_psf, 0.62 * footprint);
#ifdef SPEC_ATMOSPHERE
    float lod = log2(max(footprint / (0.5 * 1.5707963 / float(2 * textureSize(sky_diffuse_k0, 0).x)), 1.0));
#else
    float lod = log2(max(footprint / (0.5 * 1.5707963 / float(textureSize(sky_diffuse, 0).x)), 1.0));
#endif
    return SKY_G(sky_diffuse_rgb(direction, lod) + sky_extended_any(direction)
         + sky_stars(direction, e, n, vec2(sigma)));
}
