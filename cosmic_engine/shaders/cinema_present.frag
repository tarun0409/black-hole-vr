// CINEMA-01/01: glare composite, exposure and white balance, gamut, tone, transfer function, dither (cinema.py).
uniform sampler2D scene;
uniform sampler2D level0;
uniform sampler2D level1;
uniform sampler2D level2;
uniform sampler2D level3;
uniform sampler2D level4;
uniform sampler2D level5;
uniform float weights[6];
uniform int level_count;
uniform float fraction;
uniform float storage_scale;
uniform mat3 colour;             // exposure times white balance, on linear sRGB
uniform int tone;
uniform float toe;
uniform float contrast;
uniform float transfer_power;    // 0: the sRGB curve
uniform vec4 radiant;            // CINEMA-01/02: alpha, white, whiten, whiten_from
uniform float dither_step;
uniform int seed;
out vec4 fragment_color;
const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);
#ifdef SANITIZE
// CINEMA-01/03: light whose luminance is not positive does not exist: black before any scattering. Colours outside the gamut (a
// negative component, positive luminance) pass unchanged. A compile-time switch: with it off, the program is the accepted one, bit for bit.
vec3 valid(vec3 c) {
    return dot(c, vec3(0.2126, 0.7152, 0.0722)) > 0.0 ? c : vec3(0.0);
}
#else
#define valid(c) c
#endif

vec3 smooth_fetch(sampler2D t, vec2 uv) {
    // Cubic B-spline magnification from four bilinear taps.
    vec2 size = vec2(textureSize(t, 0));
    vec2 p = uv * size - 0.5;
    vec2 i = floor(p), f = p - i;
    vec2 w0 = (1.0 - f) * (1.0 - f) * (1.0 - f) / 6.0;
    vec2 w1 = (4.0 - 6.0 * f * f + 3.0 * f * f * f) / 6.0;
    vec2 w3 = f * f * f / 6.0;
    vec2 w2 = 1.0 - w0 - w1 - w3;
    vec2 a = w0 + w1, b = w2 + w3;
    vec2 ua = (i - 0.5 + w1 / a) / size, ub = (i + 1.5 + w3 / b) / size;
    return a.y * (a.x * textureLod(t, ua, 0.0).rgb + b.x * textureLod(t, vec2(ub.x, ua.y), 0.0).rgb)
         + b.y * (a.x * textureLod(t, vec2(ua.x, ub.y), 0.0).rgb + b.x * textureLod(t, ub, 0.0).rgb);
}

vec3 toward_neutral(vec3 c, float y, bool display) {
    // Largest saturation that keeps every component >= 0 at this luminance and, for display values (y in [0, 1]), <= 1.
    // Scene-linear light has no upper limit: that limit applies only after the tone curve.
    vec3 d = c - y;
    float low = min(d.r, min(d.g, d.b)), high = max(d.r, max(d.g, d.b));
    float k = 1.0;
    if (low < 0.0) k = min(k, y / -low);
    if (display && high > 1.0 - y) k = min(k, (1.0 - y) / high);
    return y + k * d;
}

float wide_shoulder(float x) {       // the accepted DISK-01/06 curve
    const float knee = 0.12, width = 0.23, join_x = 4.0;
    float shoulder = knee + width * log(1.0 + max(0.0, min(x, join_x) - knee) / width);
    if (x <= join_x) return min(x, shoulder);
    float slope = width / (width + join_x - knee);
    float tail = (x - join_x) * slope;
    return shoulder + tail / (1.0 + tail / (1.0 - shoulder));
}

vec3 hable(vec3 x) {                 // J. Hable 2010, constants as published
    const float A = 0.15, B = 0.50, C = 0.10, D = 0.20, E = 0.02, F = 0.30;
    return ((x * (A * x + C * B) + D * E) / (x * (A * x + B) + D * F)) - E / F;
}

vec3 khronos_neutral(vec3 color) {   // Khronos PBR Neutral, Apache-2.0, unmodified
    const float startCompression = 0.8 - 0.04;
    const float desaturation = 0.15;
    float x = min(color.r, min(color.g, color.b));
    float offset = x < 0.08 ? x - 6.25 * x * x : 0.04;
    color -= offset;
    float peak = max(color.r, max(color.g, color.b));
    if (peak < startCompression) return color;
    const float d = 1. - startCompression;
    float newPeak = 1. - d * d / (peak + d - startCompression);
    color *= newPeak / peak;
    float g = 1. - 1. / (desaturation * (peak - newPeak) + 1.);
    return mix(color, newPeak * vec3(1, 1, 1), g);
}

uint mix_bits(uint h) {
    h ^= h >> 16; h *= 0x7feb352du; h ^= h >> 15; h *= 0x846ca68bu; h ^= h >> 16;
    return h;
}

void main() {
    ivec2 at = ivec2(gl_FragCoord.xy);
    vec3 light = valid(texelFetch(scene, at, 0).rgb);
    if (level_count > 0) {
        vec2 uv = gl_FragCoord.xy / vec2(textureSize(scene, 0));
        vec3 halo = weights[0] * smooth_fetch(level0, uv);
        if (level_count > 1) halo += weights[1] * smooth_fetch(level1, uv);
        if (level_count > 2) halo += weights[2] * smooth_fetch(level2, uv);
        if (level_count > 3) halo += weights[3] * smooth_fetch(level3, uv);
        if (level_count > 4) halo += weights[4] * smooth_fetch(level4, uv);
        if (level_count > 5) halo += weights[5] * smooth_fetch(level5, uv);
        light = mix(light, halo / storage_scale, fraction);
    }
    vec3 c = colour * light;
    float y = dot(c, LUMA);
    c = y > 0.0 ? toward_neutral(c, y, false) : vec3(0.0);
    y = max(y, 0.0);
    if (toe != 1.0 && y > 0.0 && y < 0.02) c *= pow(y / 0.02, toe - 1.0);
    if (tone == 0) {
        float peak = max(c.r, max(c.g, c.b));
        c *= wide_shoulder(peak) / max(peak, 1e-9);
    } else if (tone == 1) {
        float m = wide_shoulder(y);
        c = toward_neutral(c * (m / max(y, 1e-9)), m, true);
    } else if (tone == 2) {
        c = hable(2.0 * c) / hable(vec3(11.2));
    } else if (tone == 3) {
        c = khronos_neutral(c);
    } else if (tone == 4 && y > 0.0) {
        // The accepted curve on the geometric mean of luminance and peak channel; then channels above 0.75 ease toward 1
        // by a gradual loss of saturation at constant luminance, so a coloured highlight whitens without a visible edge.
        float n = sqrt(y * max(c.r, max(c.g, c.b)));
        float scale = wide_shoulder(n) / n;
        c *= scale;
        y = min(y * scale, 1.0);
        float peak = max(c.r, max(c.g, c.b));
        if (peak > 0.75) {
            float eased = 0.75 + 0.25 * (1.0 - exp(-(peak - 0.75) / 0.25));
            c = mix(vec3(y), c, clamp((max(eased, y) - y) / max(peak - y, 1e-6), 0.0, 1.0));
        }
    }
    if (tone == 6 && y > 0.0) {
        // Every component is >= 0 and y > 0 here, so the powers are defined.
        float x = pow(y, radiant.x) * pow(max(c.r, max(c.g, c.b)), 1.0 - radiant.x);
        float boost = x > 0.03 ? pow(x / 0.03, contrast - 1.0) : 1.0;
        c *= boost; y *= boost; x *= boost;
        float scale = wide_shoulder(x) / x;                  // white 0: the accepted curve
        if (radiant.y > 0.0) {
            float m = x * (1.0 + x / (radiant.y * radiant.y)) / (1.0 + x);
            if (m > 0.65) m = 0.65 + 0.35 * (1.0 - exp(-(m - 0.65) / 0.35));      // white is approached, never reached
            scale = m / x;
        }
        c *= scale;
        y = min(y * scale, 1.0);
        float peak = max(c.r, max(c.g, c.b));
        float keep = 1.0 - radiant.z * smoothstep(radiant.w, 1.0, peak);
        float limit = y + keep * (peak - y);
        if (limit > 0.8) limit = 0.8 + 0.2 * (1.0 - exp(-(limit - 0.8) / 0.2));
        c = mix(vec3(y), c, clamp((max(limit, y) - y) / max(peak - y, 1e-6), 0.0, 1.0));
    }
    c = clamp(c, 0.0, 1.0);
    vec3 code = mix(12.92 * c, 1.055 * pow(max(c, vec3(1e-9)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c));
    if (transfer_power > 0.0) code = pow(max(c, vec3(0.0)), vec3(transfer_power));
    if (dither_step > 0.0) {
        // Triangular noise of +- one step, fixed for a pixel and seed, the same in the three channels (no colour noise).
        uint h = mix_bits(uint(at.x) + 65536u * uint(at.y) + 0x9e3779b9u * uint(seed));
        float n = (float(h & 0xffffu) - float(h >> 16)) / 65536.0;
        code += (any(greaterThan(c, vec3(0.0))) ? n : 0.0) * dither_step * 0.5;
    }
    fragment_color = vec4(code, 1.0);
}
