"""LENS-01/02 GPU probes on the RTX 3050 (standalone context, GL_RENDERER checked).

Trace: the real lensed_scene (production F0, or a lens-footprint mode) for explicit view directions
and explicit observer footprint vectors, returning scene-linear radiance plus fate, escape angle and
the integrated dPhi/dalpha. Options remove the disk and the frequency factors for geometry-only tests.
Source: evaluate the procedural sky at explicit source directions (no lensing): the production sky,
its diffuse part, its stars, or one lens-aware star layer.
Instrumentation is inserted as text into copies of the shader sources; the repository is untouched.
"""
from pathlib import Path
import sys

import moderngl
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SHADERS = ROOT / "cosmic_engine/shaders"
OUT = ROOT / "renders/refinements/LENS-01/02"
sys.path.insert(0, str(ROOT))
from cosmic_engine.lens import defines, tables  # noqa: E402
from cosmic_engine.offline import PRESETS  # noqa: E402

FATES = ("budget", "escape", "capture", "excluded", "opaque")


def insert(source, token, replacement):
    if source.count(token) != 1:
        raise ValueError(f"Missing or ambiguous anchor: {token}")
    return source.replace(token, replacement)


def read(name):
    return (SHADERS / name).read_text(encoding="utf8").replace("\r\n", "\n")


STAR_LINES = ("    light += stars(direction, footprint, 74.0, star_seed);\n",
              "    light += stars(direction, footprint, 145.0, star_seed ^ 0x51ed270bu) * (0.16 + 0.24 * band);\n")
DIFFUSE_LINES = ("    vec3 light = vec3(0.00025, 0.00035, 0.00065);\n",
                 "    light += vec3(0.012, 0.010, 0.014) * band * mottling;\n")


UNIFORM = "vec3 sample_universe(vec3 origin, vec3 direction, float footprint) {\n"

ANALYTIC_SKIES = {
    "gradient": "return 0.5 + 0.4 * direction;",
    "wave": "return vec3(0.5 + 0.45 * cos(40.0 * direction.z));",
    "ribbon": "return vec3(exp(-0.5 * pow((direction.z - 0.2) / 0.006, 2.0)));",
}

def universe(sky):
    text = read("universe.glsl")
    if sky in ANALYTIC_SKIES:
        text = insert(text, UNIFORM, UNIFORM + ANALYTIC_SKIES[sky] + "\n")
    if sky == "uniform":
        text = insert(text, UNIFORM, UNIFORM + "    return vec3(1.0);\n")
    if sky == "diffuse":
        for line in STAR_LINES:
            text = insert(text, line, "")
    elif sky == "stars":
        text = insert(text, DIFFUSE_LINES[0], "    vec3 light = vec3(0.0);\n")
        text = insert(text, DIFFUSE_LINES[1], "")
        text = text.replace("    light += galaxy(", "    light += 0.0 * galaxy(")
        text = text.replace("    light += dust_cloud(", "    light += 0.0 * dust_cloud(")
    return text


def lens_module(sky):
    text = read("lens_footprint.glsl")
    stars_head = "vec3 lens_stars(vec3 origin, vec3 source, vec3 axis_e, vec3 axis_n, vec2 stretch, float pixel) {\n"
    diffuse_head = "vec3 lens_diffuse(vec3 origin, vec3 direction) {\n"
    if sky in ANALYTIC_SKIES:
        text = insert(text, stars_head, stars_head + "return vec3(0.0);\n")
        text = insert(text, diffuse_head, diffuse_head + ANALYTIC_SKIES[sky] + "\n")
    if sky == "uniform":
        text = insert(text, stars_head, stars_head + "    return vec3(0.0);\n")
        text = insert(text, diffuse_head, diffuse_head + "    return vec3(1.0);\n")
    if sky == "diffuse":
        text = insert(text, stars_head, stars_head + "    return vec3(0.0);\n")
    elif sky == "stars":
        text = insert(text, diffuse_head, diffuse_head + "    return vec3(0.0);\n")
    return text


def trace_source(mode="off", geometry_only=False, no_disk=False, sky="full", extra=""):
    head = "#version 330 core\n" + defines(mode) + extra
    if mode != "off":
        head += "#define LENS_PROBE\n"
    body = read("black_hole.frag").rsplit("void main()", 1)[0]
    body = insert(body, "vec3 lensed_scene(vec3 origin, vec3 direction, float footprint) {",
                  "vec4 path = vec4(0.0);\nvec3 lensed_scene(vec3 origin, vec3 direction, float footprint) {")
    body = insert(body, "if (energy <= 0.0) {", "if (energy <= 0.0) { path.x = 3.0;")
    body = insert(body, "if (cosine <= 0.0) {", "if (cosine <= 0.0) { path.x = 2.0;")
    body = insert(body, "vec3 sky = sample_universe(origin, radial", "path.x = 1.0; vec3 sky = sample_universe(origin, radial")
    body = insert(body, "        vec2 next = orbit_step(state, h, accurate);\n",
                  "        vec2 next = orbit_step(state, h, accurate);\n        path.z = float(i + 1);\n")
    body = insert(body, "            float escape_angle = angle + h * state.x / (state.x - next.x);\n",
                  "            float escape_angle = angle + h * state.x / (state.x - next.x);\n"
                  "            path.xy = vec2(1.0, escape_angle);\n")
    body = insert(body, "if (next.x >= 0.5 && next.y >= 0.0) {", "if (next.x >= 0.5 && next.y >= 0.0) { path.x = 2.0;")
    body = insert(body, "vec4 path = vec4(0.0);\n", "vec4 path = vec4(0.0);\nvec4 hit = vec4(0.0);\n")
    body = insert(body, "                float disk_radius = 1.0 / u;\n",
                  "                float disk_radius = 1.0 / u;\n"
                  "                if (hit.x == 0.0 && disk_radius >= inner_radius && disk_radius <= disk_outer_radius)"
                  " hit = vec4(disk_radius, crossing, length(plane), 1.0);\n")
    if no_disk:
        body = insert(body, "            if (u > 0.0 && u < 0.2) {", "            if (false) {")
    if geometry_only:
        body = insert(body, "vec3 shifted_light(vec3 light, float frequency_ratio) {",
                      "vec3 shifted_light(vec3 light, float frequency_ratio) {\n    return light;")
    if mode != "off":
        body = insert(body, "            float lens_dphi = -mix(lens_w.x, lens_w_next.x, lens_f) / mix(state.y, next.y, lens_f);\n",
                      "            float lens_dphi = -mix(lens_w.x, lens_w_next.x, lens_f) / mix(state.y, next.y, lens_f);\n"
                      "            path.w = lens_dphi;\n")
    main = """
uniform sampler2D audit_rays;
uniform sampler2D audit_dx;
uniform sampler2D audit_dy;
layout(location = 1) out vec4 result_path;
layout(location = 2) out vec4 result_probe;
layout(location = 3) out vec4 result_hit;
void main() {
    ivec2 p = ivec2(gl_FragCoord.xy);
    vec3 d = texelFetch(audit_rays, p, 0).xyz;
    vec3 dx = texelFetch(audit_dx, p, 0).xyz;
    vec3 dy = texelFetch(audit_dy, p, 0).xyz;
#ifdef LENS_FOOTPRINT
    lens_pixel_x = dx;
    lens_pixel_y = dy;
#endif
    float footprint = max(length(dx), length(dy));
    vec3 origin = infalling ? center + vec3(0.0, 0.0, observer_radius * gravitational_radius) : camera_position;
    vec3 light = lensed_scene(origin, d, footprint);
    fragment_color = vec4(light, 1.0);
    result_path = path;
    result_hit = hit;
#ifdef LENS_PROBE
    result_probe = lens_probe;
#else
    result_probe = vec4(0.0);
#endif
}
"""
    parts = [universe(sky), read("schwarzschild.glsl")] + ([lens_module(sky)] if mode != "off" else [])
    return head + "\n".join(parts) + "\n" + body + main


def source_source(lens_stars=1):
    head = "#version 330 core\n#define LENS_FOOTPRINT\n" + f"#define LENS_STARS {lens_stars}\n#define LENS_DIFFUSE 1\n#define LENS_NONLINEAR 1\n"
    main = """
uniform sampler2D source_dirs;   // xyz direction, w footprint (radians)
uniform int source_mode;         // 0 production sky, 1 diffuse only, 2 production stars, 3 layer 1, 4 layer 2
void main() {
    vec4 s = texelFetch(source_dirs, ivec2(gl_FragCoord.xy), 0);
    vec3 d = normalize(s.xyz);
    vec3 origin = vec3(0.0, 0.0, -24.0) + vec3(0.0, 0.0, source_origin_z);
    vec3 e = normalize(cross(abs(d.z) < 0.9 ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0), d));
    vec3 n = cross(d, e);
    vec3 value;
    if (source_mode == 0) value = sample_universe(origin, d, s.w);
    else if (source_mode == 1) value = lens_diffuse(origin, d);
    else if (source_mode == 2) value = stars(d, s.w, 74.0, star_seed)
        + stars(d, s.w, 145.0, star_seed ^ 0x51ed270bu) * (0.16 + 0.24 * lens_band(d));
    else if (source_mode == 3) value = lens_star_layer(d, e, n, vec2(1.0), s.w, 74.0, star_seed, vec3(0.0));
    else value = lens_star_layer(d, e, n, vec2(1.0), s.w, 145.0, star_seed ^ 0x51ed270bu, vec3(0.0));
    fragment_color = vec4(value, 1.0);
}
"""
    files = ["universe.glsl", "schwarzschild.glsl", "lens_footprint.glsl"]
    return head + "uniform float source_origin_z;\n" + "\n".join(read(f) for f in files) + "\n" + main


class Context:
    def __init__(self):
        self.ctx = moderngl.create_standalone_context(require=330)
        self.renderer = self.ctx.info["GL_RENDERER"]
        if "RTX 3050" not in self.renderer:
            raise RuntimeError(f"Active renderer is {self.renderer}; the RTX 3050 is required")
        self.vertex = read("preview.vert")
        self.programs = {}

    def program(self, key, source):
        if key not in self.programs:
            program = self.ctx.program(vertex_shader=self.vertex, fragment_shader=source)
            self.programs[key] = (program, self.ctx.vertex_array(program, []))
        return self.programs[key]

    def draw(self, key, source, inputs, uniforms, outputs):
        program, vao = self.program(key, source)
        h, w = next(iter(inputs.values())).shape[:2]
        textures = []
        for unit, (name, data) in enumerate(inputs.items()):
            t = self.ctx.texture((w, h), 4, np.ascontiguousarray(data, dtype="f4"), dtype="f4")
            t.use(unit)
            if name in program:      # an input the program does not read is optimised away
                program[name].value = unit
            textures.append(t)
        for name, value in uniforms.items():
            if name in program:
                program[name].value = value
        targets = [self.ctx.texture((w, h), 4, dtype="f4") for _ in range(outputs)]
        fbo = self.ctx.framebuffer(targets)
        try:
            fbo.use()
            with self.ctx.query(time=True) as timer:
                vao.render(vertices=3)
            data = [np.frombuffer(t.read(), np.float32).reshape(h, w, 4).copy() for t in targets]
            return data, timer.elapsed / 1e6
        finally:
            fbo.release()
            for t in targets + textures:
                t.release()

    def trace(self, r, falling, rays, dx, dy, mode="off", geometry_only=False, no_disk=False, star_seed=42,
              sky="full", extra=""):
        """rays, dx, dy: (h, w, 3) view directions and observer footprint vectors (observer frame,
        +z outward radial). Returns radiance, path (fate, angle, steps, dPhi/dalpha), probe, GPU ms."""
        key = ("trace", mode, geometry_only, no_disk, sky, extra)
        config = PRESETS["D09-S1-R3"]
        inc, roll = np.radians([config.disk_inclination, 8.0])
        normal = (np.sin(roll) * np.sin(inc), np.cos(roll) * np.sin(inc), np.cos(inc))
        pad = lambda a: np.concatenate([a, np.zeros(a.shape[:2] + (1,))], axis=-1)
        from cosmic_engine.lens import critical_offset
        means = tables()["star_mean"]
        uniforms = dict(observer_radius=r, infalling=falling, lensing_mode=2, disk_normal=normal,
                        disk_outer_radius=config.disk_outer_radius, disk_luminosity=1.0, elapsed_time=0.0,
                        star_seed=star_seed, camera_position=(0.0, 0.0, -24.0 + 0.8 * r),
                        lens_critical_offset=critical_offset(r, falling) if (falling or r > 2) else 0.0,
                        lens_star_mean1=tuple(means["lens_star_mean1"]), lens_star_mean2=tuple(means["lens_star_mean2"]))
        (light, path, probe, hit), ms = self.draw(key, trace_source(mode, geometry_only, no_disk, sky, extra),
                                                  dict(audit_rays=pad(rays), audit_dx=pad(dx), audit_dy=pad(dy)),
                                                  uniforms, 4)
        self.last_hit = hit
        return light[..., :3], path, probe, ms

    def source(self, directions, footprint, mode, r=60.0, star_seed=42, lens_stars=1):
        """Sky radiance at explicit source directions (h, w, 3) with an isotropic footprint (radians)."""
        data = np.concatenate([directions, np.broadcast_to(np.asarray(footprint, float), directions.shape[:2])[..., None]], -1)
        (value,), ms = self.draw(("source", lens_stars), source_source(lens_stars), dict(source_dirs=data),
                                 dict(source_mode=mode, star_seed=star_seed, source_origin_z=0.8 * r), 1)
        return value[..., :3]

    def close(self):
        for program, vao in self.programs.values():
            vao.release()
            program.release()
        self.ctx.release()
