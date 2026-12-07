#version 330 core
uniform sampler2D field;
uniform vec2 output_size;
uniform vec2 radii;
uniform float falloff;
uniform int channel;
uniform bool sample_field;
out vec4 color;
void main() {
    vec2 plane = (gl_FragCoord.xy - 0.5*output_size)/min(output_size.x, output_size.y);
    float r = length(plane) * 2.08*radii.y;
    float tracer = sample_field ? texture(field, plane + 0.5).r : 0.5;
    if (r <= radii.x || r >= radii.y) { color = vec4(0,0,0,1); return; }
    float edge = 1.0-smoothstep(mix(radii.x,radii.y,0.94), radii.y,r);
    float density = tracer*pow(radii.x/r, falloff)*edge;
    float x = r/radii.x;
    float flux = pow(x,-3.0)*(1.0-inversesqrt(x))/0.0566528;
    float emission = density * flux;
    vec3 rgb = vec3(density);
    if (channel == 1) rgb = vec3(emission);
    if (channel == 2) rgb = emission * mix(vec3(1.0,0.71,0.39), vec3(1.0,0.96,0.83), emission);
    if (channel == 3) rgb = mix(mix(vec3(0.035,0.02,0.16),vec3(0.04,0.60,0.64),
                                    smoothstep(0.03,0.49,density)), vec3(1.0,0.86,0.32),
                               smoothstep(0.46,0.88,density));
    color = vec4(rgb,1.0);
}
