"""Read-only probes of the real thin-surface lensed_scene. Compile a separate MRT program."""
from pathlib import Path
import numpy as np
import moderngl

ROOT = Path(__file__).resolve().parents[1]
SHADERS = ROOT / "cosmic_engine/shaders"
OUT = ROOT / "renders/refinements/LENS-01/01"


def insert(source, token, replacement):
    if source.count(token) != 1:
        raise ValueError(f"Ambiguous or missing shader instrumentation anchor: {token}")
    return source.replace(token, replacement)


def centered_sources(orbit, scene):
    begin=orbit.index("vec2 orbit_derivative")
    end=orbit.index("float orbit_inverse_radius")
    translated=orbit[begin:end].replace("orbit_derivative","center_derivative").replace("orbit_step","center_step")
    translated=insert(translated,"3.0 * state.x - 1.0","3.0 * state.x + 1.0")
    scene=insert(scene,"float angular_momentum = radius * sine;",
                 "vec2 carried=vec2((3.0-radius)/(3.0*radius),state.y); float angular_momentum = radius * sine;")
    scene=insert(scene,"vec2 next = orbit_step(state, h, accurate);",
                 "carried=center_step(carried,h,accurate); vec2 next=vec2(carried.x+1./3.,carried.y);")
    return orbit+"\n"+translated,scene


def source(centered=False):
    orbit = (SHADERS / "schwarzschild.glsl").read_text()
    universe = (SHADERS / "universe.glsl").read_text(encoding="utf8")
    scene = (SHADERS / "black_hole.frag").read_text(encoding="utf8").rsplit("void main()",1)[0]
    head, body = scene.split("vec3 lensed_scene")
    fields = """
uniform sampler2D audit_rays;
uniform float step_scale;
uniform int limit_override;
uniform bool transparent_probe;
uniform bool direct_sky;
uniform int inspect_order;
vec4 segment = vec4(0.);
float ordered_radius = 0.;
vec4 path = vec4(0.0); // fate, angle, steps, max relative invariant drift
vec4 hits = vec4(0.0); // first radius, its plane crossing index, second radius, crossed horizon out
vec4 aux = vec4(0.0); // turning radius, first hit angle, hit count, Killing energy / observer frequency
vec3 sky_probe = vec3(0.0);
float orbit_constant(vec2 s){return dot(s,s)-2.0*s.x*s.x*s.x;}
"""
    def edit(a,b):
        nonlocal body
        body = insert(body,a,b)
    edit("if (energy <= 0.0)", "aux.w = infalling ? energy : sqrt(1.0-2.0/radius); if (energy <= 0.0)")
    edit("if (energy <= 0.0) {","if (energy <= 0.0) { path.x=3.0;")
    edit("if (cosine <= 0.0) {","if (cosine <= 0.0) { path.x=2.0;")
    edit("vec3 sky = sample_universe(origin, radial", "path.x=1.0; hits.w=float(radius<2.0); vec3 sky = sample_universe(origin, radial")
    edit("return infalling ? shifted_light(sky", "sky_probe=sky; return infalling ? shifted_light(sky")
    edit("float angle = 0.0;", "float initial=orbit_constant(state); int plane_index=0; float angle = 0.0;")
    edit("i < step_limit","i < (limit_override>0 ? limit_override : step_limit)")
    edit("= orbit_step_size(state, accurate);","= step_scale*orbit_step_size(state, accurate);")
    edit("vec2 next = orbit_step(state, h, accurate);","""vec2 next = orbit_step(state, h, accurate);
        path.z=float(i+1); path.y=angle+h;
        path.w=max(path.w,abs(orbit_constant(next)-initial)/max(abs(initial),1.e-20));
        if(any(isnan(next))||any(isinf(next))){path.x=5.;return light;}
        if(state.x>=0.5 && next.x<0.5) hits.w=1.;
        if(state.y*next.y<0.) aux.x=1./orbit_inverse_radius(state,next,h,state.y/(state.y-next.y),accurate);""")
    edit("if (crossing <= angle + h) {","if (crossing <= angle + h) { plane_index++;")
    edit("if (u > 0.0 && u < 0.2)", """if (plane_index==inspect_order && u>0.) {
                segment=vec4(state,h,(crossing-angle)/h); ordered_radius=1./u;
            }
            if (u > 0.0 && u < 0.2)""")
    edit("if (coverage > 0.0) {","""if (disk_radius>=inner_radius && disk_radius<=disk_outer_radius) {
                    if(aux.z==0.) {hits.xy=vec2(disk_radius,plane_index);aux.y=crossing;}
                    if(aux.z==1.) hits.z=disk_radius;
                    aux.z++;
                }
                if (coverage > 0.0 && !transparent_probe) {""")
    edit("if (transmission < 0.001) {\n                        return light;",
         "if (transmission < 0.001) { path.x=4.;\n                        return light;")
    edit("vec3 background = sample_universe(origin, sky, footprint);","path.xy=vec2(1.,escape_angle); vec3 background = sample_universe(origin, sky, footprint); sky_probe=background;")
    edit("if (next.x >= 0.5 && next.y >= 0.0) {","if (next.x >= 0.5 && next.y >= 0.0) { path.x=2.;")
    main = """
layout(location=1) out vec4 result_hits;
layout(location=2) out vec4 result_aux;
layout(location=3) out vec4 result_sky;
void main(){
    vec4 ray=texelFetch(audit_rays,ivec2(gl_FragCoord.xy),0);
    vec3 d=vec3(ray.yz,ray.x);
    vec3 origin=center+vec3(0.,0.,observer_radius*gravitational_radius);
    vec3 light=lensed_scene(origin,d,ray.w);
    fragment_color=path;
    result_hits=hits;
    result_aux=aux;
    if(inspect_order>0) result_aux.x=ordered_radius;
    result_sky=inspect_order>0 ? segment : vec4(direct_sky ? sample_universe(origin,d,ray.w) : sky_probe,dot(light,vec3(.2126,.7152,.0722)));
}
"""
    if centered:
        orbit,body=centered_sources(orbit,body)
    return "\n".join(("#version 330 core",universe,orbit,head,fields,"vec3 lensed_scene"+body,main))


class Probe:
    def __init__(self,centered=False):
        self.ctx = moderngl.create_standalone_context(require=330)
        self.renderer = self.ctx.info["GL_RENDERER"]
        if "RTX 3050" not in self.renderer:
            raise RuntimeError(self.renderer)
        self.program = self.ctx.program(vertex_shader=(SHADERS/"preview.vert").read_text(),fragment_shader=source(centered))
        self.quad = self.ctx.vertex_array(self.program, [])
        from cosmic_engine.offline import PRESETS
        config = PRESETS["D09-S1-R3"]
        inc, roll = np.radians([config.disk_inclination,8])
        self.normal = np.array([np.sin(roll)*np.sin(inc),np.cos(roll)*np.sin(inc),np.cos(inc)])
        self.outer = config.disk_outer_radius
        for name,value in dict(disk_normal=tuple(self.normal),disk_outer_radius=self.outer,star_seed=config.star_seed,
                               disk_luminosity=1.,elapsed_time=0.,audit_rays=0).items():
            if name in self.program:
                self.program[name].value = value

    def run(self,r,falling,rays,mode=2,scale=1.,limit=0,transparent=True,direct=False,order=0):
        h,w = rays.shape[:2]
        texture = self.ctx.texture((w,h),4,np.ascontiguousarray(rays,dtype="f4"),dtype="f4")
        targets = [self.ctx.texture((w,h),4,dtype="f4") for _ in range(4)]
        fb = self.ctx.framebuffer(targets)
        try:
            fb.use()
            texture.use(0)
            for key,value in dict(observer_radius=r,infalling=falling,lensing_mode=mode,step_scale=scale,
                                  limit_override=limit,transparent_probe=transparent,direct_sky=direct,inspect_order=order).items():
                self.program[key].value = value
            with self.ctx.query(time=True) as timer:
                self.quad.render(vertices=3)
            data = [np.frombuffer(t.read(),np.float32).reshape(h,w,4).copy() for t in targets]
            return *data, timer.elapsed/1e6
        finally:
            fb.release()
            texture.release()
            for t in targets:
                t.release()

    def close(self):
        self.quad.release()
        self.program.release()
        self.ctx.release()

