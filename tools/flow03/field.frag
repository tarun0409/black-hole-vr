// The host prefixes GLSL 330, the existing universe noise, and the legacy tracer.
uniform sampler2D last_state;
uniform vec2 radii;
uniform float side;
uniform float field_time;
uniform float step_size;
uniform int method; // legacy, anisotropic, shear, curl, advected
uniform vec3 key;

// LEGACY_TRACER

vec2 turn(vec2 p, float a) {
    return vec2(cos(a)*p.x - sin(a)*p.y, sin(a)*p.x + cos(a)*p.y);
}

float omega(float r) { return 1.4 * pow(radii.x / max(r, radii.x), 1.5); }

// Same irregular initial tracer for B, C and D, sampled in disk coordinates.
float tracer(vec2 p) {
    vec3 q = vec3(p / radii.x, 0) + key;
    float coarse = noise(q * 2.7);
    vec3 warped = q + vec3(coarse, noise(q * 3.2 + 4.1), 0) * 0.23;
    float medium = noise(warped * 10.0);
    float fine = noise(warped * 29.0);
    return clamp(0.50 + 0.88*(coarse-0.5) + 0.67*(medium-0.5) + 0.30*(fine-0.5), 0.02, 0.98);
}

float strands(vec2 p) {
    float radius = length(p);
    vec2 az = turn(p / radius, -omega(radius) * field_time);
    float lr = log(radius / radii.x);
    vec2 twist = turn(az, 1.8 * lr);
    float broad = noise(vec3(twist * 3.1, lr * 4.2) + key);
    float bend = noise(vec3(az * 4.5, lr * 9.0) + key + 3.1);
    // Nonperiodic radial coordinates and periodic angular coordinates. Local
    // variation in the radial warp and contour width breaks up parallel layers.
    float lane = lr + 0.12*(broad-0.5) + 0.043*(bend-0.5);
    vec3 q = vec3(twist * 5.0, lane * 23.0) + key;
    float middle = noise(q);
    float width = mix(0.055, 0.21, bend);
    float ridge = 1.0 - smoothstep(0.012, width, abs(middle - 0.54));
    float threads = noise(vec3(twist * 11.5, lane * 81.0 + 1.6*middle) + key);
    return clamp(0.43 + 0.71*(broad-0.5) + 0.57*(middle-0.5)
                 + 0.29*(threads-0.5) + 0.24*ridge*bend, 0.02, 0.98);
}

// Rotated gradient of a seeded streamfunction in annulus coordinates.
// Window both the potential and its radial derivative to zero at each edge.
vec2 eddy(vec2 p, float t) {
    float r = max(length(p), 1e-6);
    float span = radii.y - radii.x;
    float s = clamp((r-radii.x)/span, 0.0, 1.0);
    float window = pow(sin(3.14159265*s), 2.0);
    float slope = 3.14159265 * sin(6.2831853*s) / span;
    vec2 q = turn(p / radii.x, -0.32*t);
    vec3 phase = vec3(dot(q,vec2(3.2,1.7)), dot(q,vec2(-2.1,4.6)), dot(q,vec2(6.1,-2.9))) + key;
    vec3 weights = vec3(0.29, 0.17, 0.084);
    float psi = dot(weights, sin(phase));
    vec3 c = weights*cos(phase);
    vec2 grad = vec2(dot(c, vec3(3.2,-2.1,6.1)), dot(c,vec3(1.7,4.6,-2.9)));
    grad = window * turn(grad, 0.32*t) + radii.x * slope * psi * p/r;
    return 0.30*radii.x*vec2(-grad.y,grad.x);
}

vec2 departure(vec2 p, float t, float dt) {
    // Strang split the exactly integrated circular flow around a midpoint curl step.
    p = turn(p, -0.5 * dt * omega(length(p)));
    vec2 mid = p - 0.5 * dt * eddy(p, t);
    p -= dt * eddy(mid, t - 0.5*dt);
    return turn(p, -0.5 * dt * omega(length(p)));
}

void main() {
    vec2 p = (2.0 * gl_FragCoord.xy / side - 1.0) * (1.04*radii.y);
    float r = length(p);
    float value = 0.0;
    if (r > radii.x && r < radii.y) {
        if (method == 0) {
            value = legacy_tracer(p, r, 2.08*radii.y/side);
        } else if (method == 1) {
            value = strands(p);
        } else if (method == 2) {
            value = tracer(turn(p, -omega(r)*field_time));
        } else if (method == 3) {
            int steps = int(ceil(field_time*8.0));
            float dt = field_time / float(max(steps, 1));
            for (int i = 0; i < steps; ++i)
                p = departure(p, field_time - float(i)*dt, dt);
            value = tracer(p);
        } else if (step_size == 0.0) {
            value = tracer(p);
        } else {
            p = departure(p, field_time, step_size);
            value = texture(last_state, 0.5 + p/(2.08*radii.y)).r;
        }
    }
    fragment_color = vec4(value, 0, 0, 1);
}
