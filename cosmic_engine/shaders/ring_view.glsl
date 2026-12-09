// RING-01/01 (diagnostic; compiled only with RING_VIEW): what each pixel's light is made of.
//
// lensed_scene adds light front to back: each thin-disk crossing contributes T_before * coverage * emission,
// then the sky arrives weighted by the remaining transmission. Here every term is also recorded by its
// geometric plane-crossing index k (k = 1 for the first crossing of the disk plane along the past-directed
// ray, whether or not that crossing lies on the emitting annulus; crossing angles are phi_1 + (k - 1) pi).
// The selected view replaces the sample's light. The parts sum exactly to the normal image. The geometric
// overlay (critical curve) and the classification are separate views, never mixed with radiance.
//
// ring_view   0 normal; 1 fate classification; 2 critical curve; 3 dominant-contribution order map;
//             11..15 disk light of crossing index 1, 2, 3, 4, >= 5; 20 all disk light; 21 sky (diffuse and
//             stars); 22 point stars only; 23 diffuse sky only (22 and 23 need a lens sky mode).
// Colours (views 1 and 3): escape blue, capture red, excluded (energy <= 0) green, step budget yellow,
// stopped by an opaque disk white; order 1 orange, 2 green, 3 cyan, 4 magenta, >= 5 white, sky grey.

uniform int ring_view;
int ring_sky_part = 0;   // 1 stars only, 2 diffuse only (checked in lens_footprint.glsl)
vec3 ring_orders[5] = vec3[5](vec3(0.0), vec3(0.0), vec3(0.0), vec3(0.0), vec3(0.0));
vec3 ring_sky = vec3(0.0);
int ring_fate = 0;   // 0 step budget, 1 escape, 2 capture, 3 excluded, 4 opaque

void ring_reset() {
    for (int k = 0; k < 5; ++k) {
        ring_orders[k] = vec3(0.0);
    }
    ring_sky = vec3(0.0);
    ring_fate = 0;
}

void ring_add(float crossing, vec3 contribution) {
    int k = int(clamp(floor(crossing / orbit_pi + 1e-4), 0.0, 4.0));
    ring_orders[k] += contribution;
}

float ring_critical_cosine(float r, bool falling) {
    // cos(alpha_c) of the shadow edge (LENS-01/01, lens_critical_cosine): static, then the falling observer
    // by the aberration of the radial boost.
    float static_cosine = (3.0 - r) * sqrt((r + 6.0) / (r * r * r));
    if (!falling) {
        return static_cosine;
    }
    float k2 = 27.0 / (r * r);
    float v = sqrt(2.0 / r);
    return (static_cosine - k2 * v) / (1.0 + k2 * v * v);
}

vec3 ring_select(vec3 light, float alpha, float alpha_c, float alpha_step) {
    if (ring_view == 0) {
        return light;
    }
    if (ring_view == 1) {
        vec3 colours[5] = vec3[5](vec3(1.0, 1.0, 0.0), vec3(0.0, 0.3, 1.0), vec3(1.0, 0.0, 0.0),
                                  vec3(0.0, 1.0, 0.0), vec3(1.0));
        return colours[ring_fate];
    }
    if (ring_view == 2) {
        // The critical curve alpha = alpha_c, one pixel wide (a geometric overlay, no radiance).
        return vec3(clamp(1.0 - abs(alpha - alpha_c) / max(alpha_step, 1e-9), 0.0, 1.0));
    }
    if (ring_view == 3) {
        vec3 colours[6] = vec3[6](vec3(1.0, 0.5, 0.0), vec3(0.0, 1.0, 0.0), vec3(0.0, 0.8, 1.0),
                                  vec3(1.0, 0.0, 1.0), vec3(1.0), vec3(0.25));
        const vec3 luma = vec3(0.2126, 0.7152, 0.0722);
        float best = dot(ring_sky, luma);
        int index = 5;
        for (int k = 0; k < 5; ++k) {
            float value = dot(ring_orders[k], luma);
            if (value > best) {
                best = value;
                index = k;
            }
        }
        return best > 0.0 ? colours[index] : vec3(0.0);
    }
    if (ring_view >= 11 && ring_view <= 15) {
        return ring_orders[ring_view - 11];
    }
    if (ring_view == 20) {
        return ring_orders[0] + ring_orders[1] + ring_orders[2] + ring_orders[3] + ring_orders[4];
    }
    return ring_sky;   // 21, 22, 23 (the sky part is chosen in lens_footprint.glsl)
}
