// DISK-01/05 experimental disk field: the iteration 04 finite-lifetime tracer F.
// A procedural tracer in disk-plane coordinates (units of r_g), not a physical
// density. Requires noise() from universe.glsl. Arithmetic matches
// tools/flow03/field.frag and tools/flow04/evolution.frag so the field is the
// one reviewed in iteration 04.
uniform vec2 flow_radii;       // inner and outer disk radius
uniform vec3 flow_key;         // seed offset into the noise field
uniform float flow_lifetime;   // local orbital periods per epoch; 0 selects exact rotation (B)
uniform float flow_time;       // disk animation time, the clock used by the legacy texture

const float flow_tau = 6.283185307;

vec2 flow_turn(vec2 p, float a) {
    return vec2(cos(a)*p.x - sin(a)*p.y, sin(a)*p.x + cos(a)*p.y);
}

// Same radial law and normalization as the legacy disk texture.
#ifdef FLOW_OMEGA_REF
// JOURNEY-01/01: an outer material domain keeps the inner disk's pattern speed (reference radius 6 r_g), whatever its own
// inner radius; the inner field compiles the original line below.
float flow_omega(float r) { return 1.4 * pow(FLOW_OMEGA_REF / max(r, FLOW_OMEGA_REF), 1.5); }
#else
float flow_omega(float r) { return 1.4 * pow(flow_radii.x / max(r, flow_radii.x), 1.5); }
#endif

float flow_tracer(vec2 p) {
    vec3 q = vec3(p / flow_radii.x, 0) + flow_key;
    float coarse = noise(q * 2.7);
    vec3 warped = q + vec3(coarse, noise(q * 3.2 + 4.1), 0) * 0.23;
    float medium = noise(warped * 10.0);
    float fine = noise(warped * 29.0);
    return clamp(0.50 + 0.88*(coarse-0.5) + 0.67*(medium-0.5) + 0.30*(fine-0.5), 0.02, 0.98);
}

float flow_epoch(vec2 p, float r, float wc, float cadence, float age, float epoch, float band) {
    vec2 q = flow_turn(p, -wc*flow_time - (flow_omega(r)-wc)*age*cadence);
    // Material coordinates receive an independent offset at each local birth.
    vec2 offset = 17.0 * vec2(sin(2.37*epoch + band), sin(1.73*band - 0.81*epoch));
    return flow_tracer(q + offset) - 0.5;
}

float flow_band(vec2 p, float r, float band) {
    float wc = flow_omega(flow_radii.x*exp(0.24*band));
    float cadence = 0.5*flow_lifetime*flow_tau/wc;
    vec2 local = flow_turn(p/r, -wc*flow_time);
    float phase = flow_time/cadence + 1.8*noise(vec3(2.7*local, band)+flow_key) + 0.63*band;
    float k = floor(phase);
    float age = fract(phase);
    float s = smoothstep(0.0,1.0,age);
    // Smooth endpoints and unit squared weights reduce contrast pulsing.
    return cos(0.25*flow_tau*s)*flow_epoch(p,r,wc,cadence,age+1.0,k-1.0,band)
         + sin(0.25*flow_tau*s)*flow_epoch(p,r,wc,cadence,age,k,band);
}

#ifdef FLOW_F2
float f2_value(vec2 p);  // DISK-01/05 multi-scale experiment, flow_multiscale.glsl
#endif

float flow_value(vec2 p) {
#ifdef FLOW_F2
    return f2_value(p);
#endif
    float r = max(length(p), 1e-4);
    if (flow_lifetime <= 0.0) {
        return flow_tracer(flow_turn(p, -flow_omega(r)*flow_time));
    }
    float radial = log(r/flow_radii.x)/0.24;
    float s = smoothstep(0.0,1.0,fract(radial));
    float a = flow_band(p,r,floor(radial));
    float b = flow_band(p,r,floor(radial)+1.0);
    return clamp(0.5+cos(0.25*flow_tau*s)*a+sin(0.25*flow_tau*s)*b,0.005,0.995);
}
