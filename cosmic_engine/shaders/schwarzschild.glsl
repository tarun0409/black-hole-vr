const float orbit_pi = 3.141592653589793;

vec2 orbit_initial_state(float radius, float cosine, float sine) {
    return vec2(1.0 / radius, -cosine * sqrt(1.0 - 2.0 / radius) / (radius * sine));
}

float infall_energy(float radius, float cosine) {
    return 1.0 + sqrt(2.0 / radius) * cosine;
}

vec2 infall_initial_state(float radius, float cosine, float sine) {
    return vec2(1.0 / radius, -(sqrt(2.0 / radius) + cosine) / (radius * sine));
}

float orbit_step_size(vec2 state, bool accurate) {
    return min(accurate ? 0.025 : 0.12, 0.05 / max(abs(state.y), 0.05));
}

vec2 orbit_derivative(vec2 state) {
    return vec2(state.y, state.x * (3.0 * state.x - 1.0));
}

vec2 orbit_step(vec2 state, float step_size, bool accurate) {
    vec2 k1 = orbit_derivative(state);
    vec2 k2 = orbit_derivative(state + 0.5 * step_size * k1);
    if (!accurate) {
        return state + step_size * k2;
    }
    vec2 k3 = orbit_derivative(state + 0.5 * step_size * k2);
    vec2 k4 = orbit_derivative(state + step_size * k3);
    return state + (step_size / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4);
}

float orbit_inverse_radius(vec2 start, vec2 end, float h, float fraction, bool accurate) {
    if (!accurate) {
        return mix(start.x, end.x, fraction);
    }
    float t = fraction;
    float t2 = t * t;
    float t3 = t2 * t;
    return (2.0 * t3 - 3.0 * t2 + 1.0) * start.x
         + (t3 - 2.0 * t2 + t) * h * start.y
         + (-2.0 * t3 + 3.0 * t2) * end.x
         + (t3 - t2) * h * end.y;
}

vec3 orbit_direction(vec3 radial, vec3 tangent, float angle) {
    return cos(angle) * radial + sin(angle) * tangent;
}
