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
            sum += texelFetch(sky_star_rgb, at, 0).rgb * (norm * exp(-0.5 * q));
        }
    }
    return sum;
}

vec3 sky_stars(vec3 source, vec3 axis_e, vec3 axis_n, vec2 sigma) {
    // Sum the kernels of the stars in every cell the kernel's 3-sigma box touches. The box is probed at half
    // the smallest cell size (equi-angular cells are within a factor 1.4 of each other), so no touched cell is
    // missed; repeated cells are skipped. Beyond SKY_PROBE_MAX probes per axis, blend to the mean map.
    if (sky_solo >= 0) {
        // Diagnostic: the one selected star's kernel, evaluated directly (exact at any kernel size).
        ivec2 at = ivec2(sky_solo % sky_rec_width, sky_solo / sky_rec_width);
        vec3 star = texelFetch(sky_star_pos, at, 0).xyz;
        if (dot(star, source) < 0.5) {
            return vec3(0.0);     // the tangent-plane test is only valid near the star (not at its antipode)
        }
        vec3 offset = star - source;
        vec2 t = vec2(dot(offset, axis_e), dot(offset, axis_n)) / sigma;
        return texelFetch(sky_star_rgb, at, 0).rgb * exp(-0.5 * dot(t, t)) / (6.283185307179586 * sigma.x * sigma.y);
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
    // The converged value: the resolved mean filtered over the kernel's extent.
    float lod = log2(max(2.5 * max(sigma.x, sigma.y) / sky_mean_texel, 1.0));
    return coverage * total + (1.0 - coverage) * textureLod(sky_mean, source, lod).rgb;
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

vec3 sky_diffuse_at(vec3 d) {
    return textureLod(sky_diffuse, d, 0.0).rgb + sky_extended(d);
}

vec3 sky_tangent(vec3 d) {
    vec3 helper = abs(d.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
    return normalize(cross(helper, d));
}

vec3 sky_universe(vec3 direction, float footprint) {
    // Unlensed view (the production black hole scene's direct sky and the plain universe view): isotropic
    // kernel of the pixel's angular size; the diffuse light at the pixel's level of detail.
    vec3 e = sky_tangent(direction);
    vec3 n = cross(direction, e);
    float sigma = max(sky_psf, 0.62 * footprint);
    float lod = log2(max(footprint / (0.5 * 1.5707963 / float(textureSize(sky_diffuse, 0).x)), 1.0));
    return textureLod(sky_diffuse, direction, lod).rgb + sky_extended(direction)
         + sky_stars(direction, e, n, vec2(sigma));
}
