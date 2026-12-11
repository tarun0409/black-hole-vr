// CINEMA-01/01: spherical glare (cinema.py). PASS 0 halves the resolution, weighted by solid angle; PASS 1 averages
// along longitude over 1 / cos(latitude) texels; PASS 2 gathers a Gaussian over great-circle offsets.
uniform sampler2D source;
out vec4 result;
const float PI = 3.14159265358979;
#ifdef SANITIZE
// CINEMA-01/03: light whose luminance is not positive does not exist: black before any scattering. Colours outside the gamut (a
// negative component, positive luminance) pass unchanged. A compile-time switch: with it off, the program is the accepted one, bit for bit.
vec3 valid(vec3 c) {
    return dot(c, vec3(0.2126, 0.7152, 0.0722)) > 0.0 ? c : vec3(0.0);
}
#else
#define valid(c) c
#endif

#if PASS == 0
uniform float storage_scale;
void main() {
    // Halve the resolution with weights 1 3 3 1 along each axis, so a star's light keeps its centroid (a 2 x 2 box would
    // move it by up to half a texel as the star crosses texel edges). Along latitude the weights change slowly toward the
    // poles: counting rows from the nearer pole, fine row 2J gives b(J) = (J/2 - 1/8) / (2J + 1/2) of its light to coarse row
    // J - 1 (1/4 far away, nothing for the polar row), which keeps both a star's light and a constant field exact there.
    ivec2 size = textureSize(source, 0);
    ivec2 at = ivec2(gl_FragCoord.xy);
    bool south = 2 * at.y < size.y / 2;
    int row = south ? at.y : size.y / 2 - 1 - at.y;
    const float tent[4] = float[4](0.125, 0.375, 0.375, 0.125);
    float n = float(row);
    float own = row == 0 ? 0.0 : (0.5 * n - 0.125) / (2.0 * n + 0.5);
    float next = (0.5 * n + 0.375) / (2.0 * n + 2.5);
    float across[4] = float[4](row == 0 ? 0.0 : 0.25, 1.0 - own, 0.75, next);
    vec3 sum = vec3(0.0);
    float total = 0.0;
    for (int j = 0; j < 4; ++j) {
        int k = 2 * row - 1 + j;                              // fine row from the pole
        if (k < 0 || k >= size.y) continue;
        int y = south ? k : size.y - 1 - k;
        float w = across[j] * sin((float(y) + 0.5) / float(size.y) * PI);
        for (int i = 0; i < 4; ++i) {
            sum += w * tent[i] * valid(texelFetch(source, ivec2((2 * at.x - 1 + i + size.x) % size.x, y), 0).rgb);
        }
        total += w;
    }
    result = vec4(sum / total * storage_scale, 1.0);
}
#elif PASS == 1
uniform float storage_scale;
void main() {
    ivec2 size = textureSize(source, 0);
    ivec2 at = ivec2(gl_FragCoord.xy);
    float c = sin((float(at.y) + 0.5) / float(size.y) * PI);
    float half_width = min(0.5 / max(c, 1e-6), 0.5 * float(size.x));
    int n = int(ceil(half_width - 0.5));
    vec3 sum = valid(texelFetch(source, at, 0).rgb) * min(2.0 * half_width, 1.0);
    for (int k = 1; k <= n; ++k) {
        float w = clamp(half_width - float(k) + 0.5, 0.0, 1.0);
        sum += w * (valid(texelFetch(source, ivec2((at.x + k) % size.x, at.y), 0).rgb) + valid(texelFetch(source, ivec2((at.x - k + size.x) % size.x, at.y), 0).rgb));
    }
    result = vec4(sum / (2.0 * half_width) * storage_scale, 1.0);
}
#else
uniform float sigma;    // texels
uniform float fixed_variance;    // of the reduction, the same angle everywhere (PASS 1)
uniform float scaled_variance;   // of the interpolations: texels along longitude cover cos(latitude) of their width
uniform float texel;    // radians
uniform int radius;
uniform float spacing;  // texels between taps
vec3 tap(vec2 uv) {
    // Bilinear; between the outermost row's centre and the pole, toward the next row's value at the pole itself: a constant
    // stays constant and the polar row keeps its light exactly (a clamped fetch gives it 8% too much).
    float rows = float(textureSize(source, 0).y);
    float d = min(uv.y, 1.0 - uv.y) * rows;
    if (d >= 0.5) return textureLod(source, uv, 0.0).rgb;
    bool south = uv.y < 0.5;
    vec3 edge = textureLod(source, vec2(uv.x, south ? 0.5 / rows : 1.0 - 0.5 / rows), 0.0).rgb;
    vec3 next = textureLod(source, vec2(uv.x, south ? 1.5 / rows : 1.0 - 1.5 / rows), 0.0).rgb;
    return mix(next, edge, 2.0 * d);
}
void main() {
    vec2 uv = gl_FragCoord.xy / vec2(textureSize(source, 0));
    float lon = (uv.x - 0.5) * 2.0 * PI;
    float lat = (uv.y - 0.5) * PI;
    vec3 d = vec3(cos(lat) * sin(lon), sin(lat), cos(lat) * cos(lon));
    vec3 east = vec3(cos(lon), 0.0, -sin(lon));
    vec3 north = vec3(-sin(lat) * sin(lon), cos(lat), -sin(lat) * cos(lon));
    float c = cos(lat);
    vec2 variance = max(vec2(sigma * sigma - fixed_variance) - scaled_variance * vec2(c * c, 1.0), vec2(1e-6));
    vec3 sum = tap(uv);
    float total = 1.0;
    float limit = (float(radius) + 0.5) * spacing;
    for (int j = -radius; j <= radius; ++j) {
        for (int i = -radius; i <= radius; ++i) {
            vec2 o = spacing * vec2(float(i), float(j));
            float r = length(o);
            if (r == 0.0 || r > limit) continue;
            float a = r * texel;
            float w = exp(-0.5 * dot(o * o, 1.0 / variance)) * sin(a) / a;
            vec3 q = cos(a) * d + (sin(a) / r) * (o.x * east + o.y * north);
            sum += w * tap(vec2(atan(q.x, q.z) / (2.0 * PI) + 0.5, asin(clamp(q.y, -1.0, 1.0)) / PI + 0.5));
            total += w;
        }
    }
    result = vec4(sum / total, 1.0);
}
#endif
