"""LENS-01/03 disk-only scene programs on the production renderer's context and D09 field.

DiskScene compiles the production scene shader (D09-S1-R3: field O-BE-wide, mapping E, palette amber35)
with a chosen lens_disk mode, a uniform sky value (0 for disk-only radiance, 1 with the disk's
emission off for its transmission), the frequency factors optionally removed, and a main() that
traces an observer-aligned patch: pixel (i, j) of side P at the 8K pitch, n_x x n_y rays per pixel
(centred strata or hashed jitter), each with a footprint of 1/n of the pixel (method rays use the
S1 layout: 2 x 2 centred strata, half-pixel footprints, as the offline renderer).

Sources (disk-plane textures in the field's layout, LINEAR_MIPMAP_LINEAR, built mips):
  A uniform opaque disk          B annuli with sharp edges (7.5-10.5 and 12.5-13.5 r_g)
  C smooth radial gradient       D radial (0.4 and 0.05 r_g) and azimuthal (96 per turn) frequencies
  E narrow filaments: 32 logarithmic spiral arms, Gaussian section sigma 0.012 r_g (1.3 texels)
  F D09 broad (thermal) channel  G D09 intermittent channel   H full D09
A-E are read through a linear mapping (modulation = texture value) and keep the production radial
flux profile, palette and edges, so the filtering of raw values is exact for them; F-H use mapping E.

Prefiltered radiance (extra containing PREFILTERED, an experiment of section 9 only): the rest-frame
emission of every texel (mapping, palette and radial flux, at level 0) is baked into an RGB texture
with its own mips and sampled over the footprint in place of the raw channels; the frequency factor
is applied after.
"""
from dataclasses import replace
from math import pi
import sys

import moderngl
import numpy as np

from lens02_gpu import ROOT, insert, lens_module, read
from lens02_gpu import universe as lens_universe

sys.path.insert(0, str(ROOT))
from cosmic_engine.flow import flow_defines, flow_sources  # noqa: E402
from cosmic_engine.lens import DISK_MODES, defines  # noqa: E402
from cosmic_engine.offline import PRESETS, OfflineRenderer  # noqa: E402

PITCH = pi / 3840
SOURCES = "ABCDEFGH"
UNIFORM = "vec3 sample_universe(vec3 origin, vec3 direction, float footprint) {\n"

MAIN = """
uniform vec3 patch_centre;
uniform vec3 patch_ax;          // pixel step along the patch's x axis (radians, as a vector)
uniform vec3 patch_ay;
uniform ivec2 patch_n;          // rays per pixel along x and y
uniform int patch_pixels;
uniform ivec2 patch_origin;     // grid offset of this draw
uniform float patch_jitter;     // 0: centred strata, else a hash seed
uniform float patch_scale;      // ray footprint relative to the pixel, per axis (x)
uniform float patch_scale_y;
uniform int patch_graded;       // RING-01/02: 1 grades the x sub-samples geometrically towards alpha = alpha_c
uniform float patch_alpha_c;
uniform float patch_dmin;       // innermost graded distance from the critical point (pixels)
uniform int patch_table;        // RING-01/03: 1 evaluates escaping graded sub-samples through the orbit table
float patch_graded_e = 0.0;     // signed distance of the last graded cell's centre from the critical point
layout(location = 1) out vec4 out_probe;

float patch_alpha(float x, float y) {
    vec3 v = normalize(patch_centre + x * patch_ax + y * patch_ay);
    return atan(length(v.xy), v.z);
}

// Cell [lo, hi] (pixel x units) of graded sub-sample i of n in the pixel [x0, x0 + 1] whose critical point is xc:
// edges at distances growing geometrically from patch_dmin, the innermost cell reaching the critical point
// itself, cells allotted to the two sides in proportion to their logarithmic ranges.
vec2 patch_graded_cell(float x0, float xc, int i, int n) {
    float da = x0 - xc;
    float db = x0 + 1.0 - xc;
    if (da >= 0.0 || db <= 0.0) {
        float s = da >= 0.0 ? 1.0 : -1.0;
        float near = min(abs(da), abs(db));
        float far = max(abs(da), abs(db));
        float start = max(near, patch_dmin);
        float e0 = i == 0 ? near : start * pow(far / start, float(i) / float(n));
        float e1 = start * pow(far / start, float(i + 1) / float(n));
        vec2 cell = vec2(xc + s * e0, xc + s * e1);
        patch_graded_e = s * 0.5 * (e0 + e1);
        return s > 0.0 ? cell : cell.yx;
    }
    // Higher-order disk images lie only on the escaping side (x < xc); the captured side holds at most the
    // first crossing's smooth light, so it gets an eighth of the cells.
    int na = clamp(int(floor(float(n) * 0.875 + 0.5)), 1, n - 1);
    bool left = i < na;
    int m = left ? na : n - na;
    int j = left ? na - 1 - i : i - na;            // 0 nearest the critical point
    float far = left ? -da : db;
    float start = min(patch_dmin, far);
    float e0 = j == 0 ? 0.0 : start * pow(far / start, float(j) / float(m));
    float e1 = start * pow(far / start, float(j + 1) / float(m));
    patch_graded_e = (left ? -0.5 : 0.5) * (e0 + e1);
    return left ? vec2(xc - e1, xc - e0) : vec2(xc + e0, xc + e1);
}

uint patch_hash(uint x) {
    x ^= x >> 16; x *= 0x7feb352du; x ^= x >> 15; x *= 0x846ca68bu; x ^= x >> 16;
    return x;
}

void main() {
    ivec2 g = ivec2(gl_FragCoord.xy) + patch_origin;
    ivec2 pix = g / patch_n;
    ivec2 sub = g - pix * patch_n;
    vec2 jitter = vec2(0.5);
    if (patch_jitter > 0.0) {
        uint h = patch_hash(uint(g.x) * 9781u + uint(g.y) * 6271u + uint(patch_jitter * 977.0));
        jitter = vec2(float(h & 0xffffu), float(h >> 16)) / 65536.0;
    }
    vec2 xy = vec2(pix) - 0.5 * float(patch_pixels) + (vec2(sub) + jitter) / vec2(patch_n);
    float graded_weight = 1.0;
    float scale_x = patch_scale;
    if (patch_graded == 1) {
        float x0 = float(pix.x) - 0.5 * float(patch_pixels);
        float a0 = patch_alpha(x0, xy.y);
        float a1 = patch_alpha(x0 + 1.0, xy.y);
        float xc = x0 + (patch_alpha_c - a0) / (a1 - a0);
        vec2 cell = patch_graded_cell(x0, xc, sub.x, patch_n.x);
        xy.x = 0.5 * (cell.x + cell.y);
        scale_x = max(cell.y - cell.x, 0.0);
        graded_weight = scale_x * float(patch_n.x);   // the pixel mean is then the width-weighted mean
#ifdef LENS_ORBIT_TABLE
        if (patch_table == 1 && patch_graded_e < 0.0) {   // escaping side: delta from the cell's own distance
            lens_table_set(-patch_graded_e * (a1 - a0));
        }
        lens_graded_captured = patch_table == 1 && patch_graded_e > 0.0;
#endif
    }
    vec3 d = normalize(patch_centre + xy.x * patch_ax + xy.y * patch_ay);
    vec3 px = patch_ax * scale_x;
    vec3 py = patch_ay * patch_scale_y;
#ifdef LENS_SENSITIVITY
    lens_pixel_x = px;
    lens_pixel_y = py;
#endif
    float footprint = max(length(px), length(py));
    vec3 origin = center + vec3(0.0, 0.0, observer_radius * gravitational_radius);
#ifdef RING_VIEW
    ring_reset();
#endif
    vec3 light = lensed_scene(origin, d, footprint);
#ifdef RING_VIEW
    // RING-01/02: one crossing's contribution (11-15: crossings 1-4 and 5+) or the sky's (21).
    if (ring_view >= 11 && ring_view <= 15) light = ring_orders[ring_view - 11];
    if (ring_view == 21) light = ring_sky;
#endif
    fragment_color = vec4(light * graded_weight, 1.0);
#ifdef LENS_DISK_PROBE
    out_probe = vec4(lens_disk_linearity, lens_disk_probe2.z, lens_disk_edge);
#else
    out_probe = vec4(0.0);
#endif
}
"""


def analytic(source, size, extent):
    c = ((np.arange(size) + 0.5) / size - 0.5) * extent
    x, y = np.meshgrid(c, c)
    r = np.hypot(x, y)
    phi = np.arctan2(y, x)
    if source == "A":
        s = np.ones_like(r)
    elif source == "B":
        s = (((r >= 7.5) & (r < 10.5)) | ((r >= 12.5) & (r < 13.5))).astype(float)
    elif source == "C":
        s = 0.1 + np.clip((r - 6.0) / 12.0, 0.0, 1.0)
    elif source == "D":
        s = 0.5 + 0.2 * np.cos(2 * pi * r / 0.4) + 0.15 * np.cos(2 * pi * r / 0.05) + 0.15 * np.cos(96 * phi)
    elif source == "E":
        arms, pitch, sigma = 32, np.radians(15.0), 0.012
        delta = np.mod(phi - np.log(np.maximum(r, 1e-3)) / np.tan(pitch) + pi / arms, 2 * pi / arms) - pi / arms
        s = 0.05 + np.exp(-0.5 * (r * np.abs(delta) * np.sin(pitch) / sigma) ** 2)
    else:
        raise ValueError(source)
    return s


class DiskScene:
    def __init__(self, config=None):
        self.config = replace(config or PRESETS["D09-S1-R3"], width=64, height=32)
        self.renderer = OfflineRenderer(self.config, "RTX 3050")
        self.ctx = self.renderer.ctx
        self.flow = self.renderer.flow
        self.gl = self.renderer.renderer
        self.programs = {}
        self.field = None        # what the flow texture holds: ("D09", time) or a source letter
        self.anisotropy = None
        self.baked = None

    def source_text(self, disk, sky, geometry_only, probe, extra, main=MAIN):
        settings = self.flow.settings
        head = "#version 330 core\n#define FLOW_DISK\n" + "".join(f"#define {d}\n" for d in flow_defines(settings))
        lens_sky = isinstance(sky, str)   # "lens:<name>": the LENS-01/02 point sky with a lens02_gpu sky
        head += defines("point" if lens_sky else "off", disk) + extra
        head += "#define LENS_DISK_PROBE\n" if probe and disk != "off" else ""
        if lens_sky:
            universe = lens_universe(sky.split(":")[1])
        else:
            universe = insert(read("universe.glsl"), UNIFORM, UNIFORM + f"    return vec3({float(sky)});\n")
        body = read("black_hole.frag").rsplit("void main()", 1)[0]
        if geometry_only:
            body = insert(body, "vec3 shifted_light(vec3 light, float frequency_ratio) {",
                          "vec3 shifted_light(vec3 light, float frequency_ratio) {\n    return light;")
        if "PREFILTERED" in extra:
            body = insert(body, "vec3 flow_emission(vec2 point, float radius, float footprint_rg) {\n",
                          "uniform sampler2D lens_radiance;\n"
                          "vec3 flow_emission(vec2 point, float radius, float footprint_rg) {\n"
                          "    return lens_disk_fetch(lens_radiance, point / flow_extent + 0.5, lens_disk_x / flow_extent,"
                          " lens_disk_y / flow_extent).rgb;\n")
        parts = [universe] + [read(n) for n in flow_sources(settings)[1:]] + [read("schwarzschild.glsl")]
        if "#define RING_VIEW" in extra:      # RING-01/02: per-crossing output (cosmic_engine/shaders/ring_view.glsl)
            parts.append(read("ring_view.glsl"))
        if lens_sky:
            parts += [lens_module(sky.split(":")[1])] + ([read("lens_disk.glsl")] if disk != "off" else [])
        elif disk != "off":
            parts += [read("lens_footprint.glsl"), read("lens_disk.glsl")]
        return head + "\n".join(parts) + "\n" + body + main

    def program(self, disk="off", sky=0.0, geometry_only=False, probe=False, extra=""):
        key = (disk, sky, geometry_only, probe, extra)
        if key not in self.programs:
            program = self.ctx.program(vertex_shader=read("preview.vert"),
                                       fragment_shader=self.source_text(disk, sky, geometry_only, probe, extra))
            self.programs[key] = (program, self.ctx.vertex_array(program, []))
        return self.programs[key]

    def set_field(self, source, disk_time):
        """Fill the disk texture: the D09 field at disk_time (F, G, H) or an analytic source (A-E)."""
        want = ("D09", disk_time) if source in "FGH" else source
        if self.field == want:
            return
        if source in "FGH":
            self.flow.update(disk_time, force=True, tiles=4)
        else:
            size = self.flow.settings.size
            cache = self.__dict__.setdefault("analytic_cache", {})
            if source not in cache:          # RING-01/02: rasterise each analytic source once per process
                data = np.zeros((size, size, self.flow.components), np.float16)
                data[..., 0] = analytic(source, size, self.flow.extent).astype(np.float32)
                cache[source] = data.tobytes()
            self.flow.texture.write(cache[source])
            self.flow.texture.build_mipmaps()
            self.flow.time = None
        self.field = want
        self.baked = None

    def bake(self, state, source):
        """The prefiltered-radiance texture of the current field: rest-frame emission per texel, mipmapped."""
        if self.baked == (self.field, source):
            return
        size = self.flow.settings.size
        if not hasattr(self, "radiance"):
            self.radiance = self.ctx.texture((size, size), 4, dtype="f2")
            self.radiance.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
            self.radiance.repeat_x = self.radiance.repeat_y = False
        main = """
void main() {
    vec2 point = (gl_FragCoord.xy / float(textureSize(flow_field, 0).x) - 0.5) * flow_extent;
    float radius = length(point);
    fragment_color = vec4(radius >= inner_radius ? flow_emission(point, radius, 0.0) : vec3(0.0), 1.0);
}
"""
        key = ("bake",)
        if key not in self.programs:
            program = self.ctx.program(vertex_shader=read("preview.vert"),
                                       fragment_shader=self.source_text("off", 0.0, False, False, "", main))
            self.programs[key] = (program, self.ctx.vertex_array(program, []))
        program, vao = self.programs[key]
        self.bind(program, state, source, "off")
        fbo = self.ctx.framebuffer([self.radiance])
        try:
            fbo.use()
            for band in range(4):
                fbo.scissor = (0, band * size // 4, size, size // 4)
                vao.render(vertices=3)
                self.ctx.finish()
        finally:
            fbo.release()
        self.radiance.build_mipmaps()
        self.baked = (self.field, source)

    def bind(self, program, state, source, disk, anisotropy=None, luminosity=None):
        from cosmic_engine.lens import set_uniforms
        self.flow.bind(program)
        set_uniforms(program, state["observer_radius"], seed=self.config.star_seed)
        if "star_seed" in program:
            program["star_seed"].value = self.config.star_seed
        if source in "ABCDE":
            for name, value in (("flow_mapping", 0), ("flow_norm", 1.0), ("flow_tracer_stats", (1.0, 1.0))):
                if name in program:
                    program[name].value = value
        elif "flow_split_part" in program:
            program["flow_split_part"].value = {"F": 1, "G": 2, "H": 0}[source]
        level = anisotropy if anisotropy is not None else (DISK_MODES[disk][1] if DISK_MODES.get(disk) else 1.0)
        self.flow.texture.anisotropy = float(level)
        c = self.config
        inc, roll = np.radians([c.disk_inclination, 8.0])
        normal = (np.sin(roll) * np.sin(inc), np.cos(roll) * np.sin(inc), np.cos(inc))
        values = dict(observer_radius=state["observer_radius"], infalling=True, lensing_mode=2, disk_normal=normal,
                      disk_outer_radius=c.disk_outer_radius, disk_luminosity=c.disk_luminosity if luminosity is None else luminosity,
                      elapsed_time=state["disk_time"], exposure=1.0, render_hdr=True)
        for name, value in values.items():
            if name in program:
                program[name].value = value

    def patch(self, state, source, centre, ax, ay, n=(2, 2), pixels=32, disk="off", jitter=0.0, scale=None,
              geometry_only=False, probe=False, sky=0.0, anisotropy=None, extra="", band_rays=1 << 22,
              luminosity=None, ring_view=None, graded=None, table_from=None):
        """Per-pixel mean radiance (pixels, pixels, 3) of a patch, and the per-pixel probe mean.
        centre, ax, ay: observer-frame direction and pixel-step vectors (+z outward radial)."""
        self.set_field(source, state["disk_time"])
        program, vao = self.program(disk, sky, geometry_only, probe, extra)
        if "PREFILTERED" in extra:
            self.bake(state, source)
        self.bind(program, state, source, disk, anisotropy, luminosity)
        if "PREFILTERED" in extra:
            self.radiance.anisotropy = self.flow.texture.anisotropy
            self.radiance.use(location=12)
            program["lens_radiance"].value = 12
        nx, ny = n
        sx, sy = (1.0 / nx, 1.0 / ny) if scale is None else scale
        values = dict(patch_centre=tuple(centre), patch_ax=tuple(ax), patch_ay=tuple(ay), patch_n=(nx, ny),
                      patch_pixels=pixels, patch_jitter=float(jitter), patch_scale=sx, patch_scale_y=sy)
        if ring_view is not None:
            values["ring_view"] = int(ring_view)
        values["patch_graded"] = 0
        values["patch_table"] = 0
        if table_from is not None:      # RING-01/03: the orbit table of this state (built and cached per radius)
            values.update(self.orbit_table(state["observer_radius"]), patch_table=1, lens_table_from=int(table_from))
        if graded is not None:          # (alpha_c, innermost distance in pixels)
            values.update(patch_graded=1, patch_alpha_c=float(graded[0]), patch_dmin=float(graded[1]))
        for name, value in values.items():
            if name in program:
                program[name].value = value
        # Columns of pixels in groups whose texture stays within the GPU's size limit (RING-01/01: 2048 or
        # more rays along x per pixel); patch_origin shifts each group's fragments to its place in the grid.
        group = max(1, min(pixels, 16384 // nx))
        h = pixels * ny
        mean = np.zeros((pixels, pixels, 3), np.float64)
        probe_mean = np.zeros((pixels, pixels, 4), np.float32)
        for c0 in range(0, pixels, group):
            cols = min(group, pixels - c0)
            w = cols * nx
            light = self.ctx.texture((w, h), 4, dtype="f4")
            probe_t = self.ctx.texture((w, h), 4, dtype="f4")
            fbo = self.ctx.framebuffer([light, probe_t])
            try:
                fbo.use()
                rows = max(ny, (band_rays // w) // ny * ny)
                if "patch_origin" in program:
                    program["patch_origin"].value = (c0 * nx, 0)
                for y in range(0, h, rows):
                    fbo.scissor = (0, y, w, min(rows, h - y))
                    vao.render(vertices=3)
                    self.ctx.finish()
                fbo.scissor = None
                # Reduced per group: each pixel's mean radiance and its largest probe values.
                mean[:, c0:c0 + cols] = np.frombuffer(light.read(), np.float32).reshape(pixels, ny, cols, nx, 4)[..., :3].mean((1, 3))
                probe_mean[:, c0:c0 + cols] = np.frombuffer(probe_t.read(), np.float32).reshape(pixels, ny, cols, nx, 4).max((1, 3))
            finally:
                fbo.release()
                light.release()
                probe_t.release()
        return mean.astype(np.float32), probe_mean

    def orbit_table(self, radius):
        """RING-01/03: bind the float64 orbit table of an observer radius at units ORBIT_UNIT and ORBIT_UNIT + 1; its uniforms."""
        from cosmic_engine.offline import ORBIT_UNIT
        from cosmic_engine.orbit_table import TABLE, build
        cache = self.__dict__.setdefault("orbit_tables", {})
        key = (float(radius), tuple(sorted(TABLE.items())))
        if key not in cache:
            table, phi_end, grid, _ = build(float(radius))
            tex = self.ctx.texture((table.shape[1], table.shape[0]), 4, table.tobytes(), dtype="f4")
            end = self.ctx.texture((phi_end.size, 1), 1, phi_end.tobytes(), dtype="f4")
            for x in (tex, end):
                x.filter = (moderngl.NEAREST, moderngl.NEAREST)
            cache[key] = (tex, end, grid, TABLE["n_p"])
        tex, end, grid, n_p = cache[key]
        tex.use(location=ORBIT_UNIT)
        end.use(location=ORBIT_UNIT + 1)
        return dict(lens_orbit_table=ORBIT_UNIT, lens_orbit_end=ORBIT_UNIT + 1, lens_orbit_grid=grid[:4], lens_orbit_shear=grid[4:], lens_orbit_np=n_p)

    def close(self):
        for program, vao in self.programs.values():
            vao.release()
            program.release()
        self.renderer.close()
