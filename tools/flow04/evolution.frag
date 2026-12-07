// Prefix contains iteration 03's frozen B tracer, rotation and angular velocity.
uniform sampler2D predicted;
uniform float strength;
uniform float lifetime_orbits;
uniform int operation;
uniform bool replenish;
const float tau = 6.283185307;

vec2 perpendicular(vec2 p) { return vec2(-p.y,p.x); }

float epochTracer(vec2 p, float r, float wc, float cadence, float age, float epoch, float band) {
    vec2 q = turn(p, -wc*field_time - (omega(r)-wc)*age*cadence);
    // Material coordinates receive an independent offset at each local birth.
    vec2 offset = 17.0 * vec2(sin(2.37*epoch + band), sin(1.73*band - 0.81*epoch));
    return tracer(q + offset) - 0.5;
}

float bandTracer(vec2 p, float r, float band) {
    float wc = omega(radii.x*exp(0.24*band));
    float cadence = 0.5*lifetime_orbits*tau/wc;
    vec2 local = turn(p/r, -wc*field_time);
    float phase = field_time/cadence + 1.8*noise(vec3(2.7*local, band)+key) + 0.63*band;
    float k = floor(phase);
    float age = fract(phase);
    float s = smoothstep(0.0,1.0,age);
    // Smooth endpoints and unit squared weights reduce contrast pulsing.
    return cos(0.25*tau*s)*epochTracer(p,r,wc,cadence,age+1.0,k-1.0,band)
         + sin(0.25*tau*s)*epochTracer(p,r,wc,cadence,age,k,band);
}

float finiteTracer(vec2 p, float r) {
    float radial = log(r/radii.x)/0.24;
    float s = smoothstep(0.0,1.0,fract(radial));
    float a = bandTracer(p,r,floor(radial));
    float b = bandTracer(p,r,floor(radial)+1.0);
    return clamp(0.5+cos(0.25*tau*s)*a+sin(0.25*tau*s)*b,0.005,0.995);
}

// Analytic polar derivatives of psi = strength*r^2*Omega*edge*potential.
vec2 perturb(vec2 p, float t) {
    float r = max(length(p),radii.x);
    vec2 er = p/r;
    float s = clamp((r-radii.x)/(radii.y-radii.x),0.0,1.0);
    float edge = 4.0*s*(1.0-s);
    // Square the envelope so the gradient also vanishes on the boundary.
    float edgeDr = 8.0*edge*(1.0-2.0*s)*r/(radii.y-radii.x);
    edge *= edge;
    vec3 grad = vec3(0);
    for (int i=0; i<4; ++i) {
        float k = vec4(6.3,13.7,29.1,58.3)[i];
        float w = vec4(0.43,0.29,0.18,0.10)[i];
        vec2 axis = turn(vec2(1,0),key.x+float(i)*2.4+t*(0.18+0.037*float(i)));
        float a = k*(dot(er,axis)+log(r/radii.x)*0.72)+key.y+float(i)*key.z;
        float b = k*(dot(er,perpendicular(axis))*0.81-log(r/radii.x)*0.55)+1.3*key.x;
        float ca = cos(a)*sin(b), cb = sin(a)*cos(b);
        grad.x += w*sin(a)*sin(b)/k;
        grad.y += w*(0.72*ca-0.55*cb);
        grad.z += w*(dot(perpendicular(er),axis)*ca+0.81*dot(er,axis)*cb);
    }
    return strength*r*omega(r)*(-edge*grad.z*er +
        (edge*grad.y + (0.5*edge + edgeDr)*grad.x)*perpendicular(er));
}

vec2 traceStep(vec2 p, float t, float dt) {
    vec2 q = turn(p,-0.5*dt*omega(length(p)));
    if (strength > 0.0) {
        vec2 mid = q-0.5*dt*perturb(q,t);
        q -= dt*perturb(mid,t-0.5*dt);
    }
    return turn(q,-0.5*dt*omega(length(q)));
}

void main() {
    vec2 uv = gl_FragCoord.xy/side;
    vec2 p = (uv-0.5)*2.08*radii.y;
    float r = length(p);
    fragment_color = vec4(0);
    if (r <= radii.x || r >= radii.y) return;
    if (operation == 6) {
        vec2 local = perturb(p,field_time);
        fragment_color = vec4(omega(r)*perpendicular(p)+local,local);
        return;
    }
    float d;
    if (operation == 0) d = tracer(turn(p,-omega(r)*field_time));
    else if (operation == 1) d = finiteTracer(p,r);
    else {
        vec2 depart = traceStep(p,field_time,step_size)/(2.08*radii.y)+0.5;
        d = texture(last_state,depart).r;
        if (operation == 4) {
            vec2 forward = traceStep(p,field_time-step_size,-step_size)/(2.08*radii.y)+0.5;
            float correction = 0.5*(texture(last_state,uv).r-texture(predicted,forward).r);
            ivec2 ij = ivec2(floor(depart*side-0.5));
            vec4 donor = vec4(texelFetch(last_state,ij,0).r, texelFetch(last_state,ij+ivec2(1,0),0).r,
                             texelFetch(last_state,ij+ivec2(0,1),0).r, texelFetch(last_state,ij+ivec2(1,1),0).r);
            d = clamp(texture(predicted,uv).r+correction, min(min(donor.x,donor.y),min(donor.z,donor.w)),
                      max(max(donor.x,donor.y),max(donor.z,donor.w)));
        }
        if (replenish && operation != 3) {
            // Distributed source in a rotating frame, drifting continuously through noise space.
            vec2 q = turn(p,-0.42*field_time);
            float src = tracer(q + vec2(0.23,-0.17)*field_time);
            float weight = 1.0-exp(-step_size*omega(r)/(0.27*tau));
            d = mix(d,src,weight);
        }
    }
    fragment_color = vec4(d,0,0,1);
}
