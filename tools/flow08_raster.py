"""DISK-01/08 experiment A3: filament rasterization prototype (not production).

Each spawned filament of a level is drawn as one instanced quad covering its
exact-zero support (|along| < half-length, |across| < 14 widths plus bends) after
the reference shear mapping, expanded by the frame's largest displacement. The
fragment shader evaluates the reference per-candidate arithmetic for that one
filament (including O's search-window test) at the texel's displaced position and
additive blending accumulates the level sum in float32, in instance order.

The level sums are compared with the indexed gather's morph_layer(q, level), and
the draw is timed with the fragment count (samples-passed queries). Nesting,
parent coupling, cavities and saturation are per-texel operations applied after
both level sums exist (a resolve pass), so they are not part of the comparison.

Run from the project venv: python tools/flow08_raster.py [side]
"""

import json
from pathlib import Path
from statistics import median
import sys

import moderngl
import numpy as np

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TOOLS))
from flow07_morph import VERTEX, SHADERS  # noqa: E402
from flow08_profile import context, time_draws  # noqa: E402
from cosmic_engine.flow import FlowField, FlowSettings, flow_defines, flow_sources  # noqa: E402

OUT = ROOT / "renders/refinements/DISK-01/08/raster"

RASTER_VERTEX = """
uniform int raster_level;
uniform float raster_expand;      // r_g: largest displacement this frame plus margins
uniform float flow_extent;
flat out vec4 v_a;
flat out vec4 v_b;
flat out vec4 v_c;
flat out vec4 v_d;
flat out ivec3 v_id;              // j, canonical cell, slot

void main() {
    int level = raster_level;
    vec4 rows = level == 0 ? morph_rows[0] : morph_rows[1];
    vec4 life_p = level == 0 ? morph_life[0] : morph_life[1];
    int slots = m_slots(rows);
    int cells = int(rows.y);
    int per_row = cells * slots;
    int row_index = gl_InstanceID / per_row;
    int column = gl_InstanceID - row_index * per_row;
    int canonical = column / slots;
    int s = column - canonical * slots;
    int j = (level == 0 ? morph_rec_rows.x : morph_rec_rows.z) + row_index;
    ivec2 at = ivec2(column, m_record_row(level, j));
    v_a = texelFetch(morph_record_a, at, 0);
    v_b = texelFetch(morph_record_b, at, 0);
    v_c = texelFetch(morph_record_c, at, 0);
    v_d = texelFetch(morph_record_d, at, 0);
    v_id = ivec3(j, canonical, s);
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0);    // outside the target: nothing is drawn
    if (v_d.x < 0.0) return;
    float dl = rows.x;
    float cell_angle = flow_tau / rows.y;
    float wj = flow_omega(flow_radii.x * exp((float(j) + 0.5) * dl));
    float life = life_p.x * flow_tau / wj * (1.0 + life_p.y * (2.0 * v_a.y - 1.0));
    float generation = flow_time / life + v_a.z;
    float age = clamp((generation - v_d.y) * life, 0.0, life);
    float rc = v_a.w, wc = v_d.w;
    float shear = 1.0 + life_p.z * (2.0 * v_b.x - 1.0);
    float phi_birth = (float(canonical) + v_a.x) * cell_angle + wj * (flow_time - age);
    float centre = phi_birth + wc * age;
    float ha = v_b.w * 1.0001 + 1e-3;
    float hx = v_d.z + 1e-3;
    // Bound the sheared support in a frame aligned with the filament's centre angle.
    vec2 low = vec2(1e9), high = vec2(-1e9);
    for (int edge = 0; edge < 4; ++edge) {
        for (int n = 0; n < 16; ++n) {
            float f = float(n) / 16.0 * 2.0 - 1.0;
            vec2 local = edge == 0 ? vec2(f, -1.0) : edge == 1 ? vec2(1.0, f) : edge == 2 ? vec2(-f, 1.0) : vec2(-1.0, -f);
            float along = local.x * ha, across = local.y * hx;
            float dx = -v_b.y * along + v_b.z * across;
            float dy = v_b.z * along + v_b.y * across;
            float r = rc + dx;
            float phi = centre + shear * (flow_omega(r) - wc) * age + dy / rc - centre;
            vec2 point = vec2(r * cos(phi), r * sin(phi));
            low = min(low, point);
            high = max(high, point);
        }
    }
    // Margin for the curve between samples (one sixteenth of the extent) and the displacement.
    vec2 span = high - low;
    float pad = 0.08 * max(span.x, span.y) + raster_expand;
    low -= pad;
    high += pad;
    int corner = gl_VertexID;
    vec2 pick = corner == 0 ? vec2(0, 0) : corner == 1 ? vec2(1, 0) : corner == 2 ? vec2(0, 1)
              : corner == 3 ? vec2(1, 0) : corner == 4 ? vec2(1, 1) : vec2(0, 1);
    vec2 local = mix(low, high, pick);
    vec2 point = vec2(cos(centre) * local.x - sin(centre) * local.y, sin(centre) * local.x + cos(centre) * local.y);
    gl_Position = vec4(point / flow_extent * 2.0, 0.0, 1.0);
}
"""

RASTER_FRAGMENT = """
uniform int raster_level;
uniform int raster_displace;
uniform sampler2D raster_displacement;
uniform float flow_side;
uniform float flow_extent;
uniform float flow_margin;
flat in vec4 v_a;
flat in vec4 v_b;
flat in vec4 v_c;
flat in vec4 v_d;
flat in ivec3 v_id;

void main() {
    int level = raster_level;
    vec4 rows = level == 0 ? morph_rows[0] : morph_rows[1];
    vec4 life_p = level == 0 ? morph_life[0] : morph_life[1];
    vec4 shape = level == 0 ? morph_shape[0] : morph_shape[1];
    vec4 deform = level == 0 ? morph_deform[0] : morph_deform[1];
    vec4 detail = level == 0 ? morph_detail[0] : morph_detail[1];
    ivec2 search = level == 0 ? morph_search[0] : morph_search[1];
    vec2 uv = gl_FragCoord.xy / flow_side;
    vec2 p0 = (uv - 0.5) * flow_extent;
    float r0 = length(p0);
    if (!(r0 > flow_radii.x - flow_margin && r0 < flow_radii.y + flow_margin)) discard;
    vec2 p = p0;
    if (raster_displace != 0) p = p0 + texelFetch(raster_displacement, ivec2(gl_FragCoord.xy), 0).xy;
    // The reference candidate for this texel, as in morph_layer.
    float r = max(length(p), 1e-4);
    float phi = atan(p.y, p.x);
    float dl = rows.x;
    float cells = rows.y;
    float cell_angle = flow_tau / cells;
    int row = int(floor(log(r / flow_radii.x) / dl));
    float omega_here = flow_omega(r);
    float tilt_max = max(abs(shape.z + shape.w), abs(shape.z - shape.w));
    float bound_cos = cos(min(tilt_max, 1.5));
    float bound_sin = sin(min(tilt_max, 1.5));
    float reach_along = shape.y * exp(2.5 * life_p.w);
    float reach_across = reach_along * (abs(deform.x) + abs(deform.y))
                       + 6.0 * shape.x * exp(2.5 * deform.w) * (1.0 + abs(detail.y));
    int row_search = search.x > 0 ? search.x : MORPH_ROW_SEARCH;
    int cell_search = search.y > 0 ? search.y : MORPH_CELL_SEARCH;
    int j = v_id.x;
    if (abs(j - row) > row_search) discard;
    float rj = flow_radii.x * exp((float(j) + 0.5) * dl);
    float wj = flow_omega(rj);
    int k0 = int(floor((phi - wj * flow_time) / cell_angle));
    int offset = v_id.y - (k0 - cell_search);
    offset -= int(cells) * int(floor(float(offset) / cells));
    if (offset > 2 * cell_search) discard;
    int k = k0 - cell_search + offset;
    float life = life_p.x * flow_tau / wj * (1.0 + life_p.y * (2.0 * v_a.y - 1.0));
    float generation = flow_time / life + v_a.z;
    float g = floor(generation);
    if (g != v_d.y) discard;
    float a = generation - g;
    float age = a * life;
    float wc = v_d.w;
    float rc = v_a.w;
    float phi_birth = (float(k) + v_a.x) * cell_angle + wj * (flow_time - age);
    float shear = 1.0 + life_p.z * (2.0 * v_b.x - 1.0);
    float dphi = m_wrap(phi - phi_birth - wc * age - shear * (omega_here - wc) * age);
    float scale = rc / 10.0;
    float dx = r - rc;
    float dy = rc * dphi;
    if (abs(dy) * bound_cos - abs(dx) * bound_sin > reach_along * scale) discard;
    if (abs(dx) * bound_cos - abs(dy) * bound_sin > reach_across * scale) discard;
    float along = -dx * v_b.y + dy * v_b.z;
    float across = dx * v_b.z + dy * v_b.y;
    float half_length = v_b.w;
    float sa = along / half_length;
    if (abs(sa) >= 1.0) discard;
    float along_phase = v_c.y;
    float width = v_c.x * (1.0 + detail.y * sin(m_pi * 1.3 * sa + along_phase));
    across -= half_length * (v_c.z * sa * sa + deform.y * sin(m_pi * sa + v_c.w));
    float taper = 1.0 - pow(abs(sa), 2.0 * detail.x);
    taper *= taper * taper;
    taper *= 1.0 + detail.z * sin(m_pi * detail.w * sa + 1.7 * along_phase);
    float q = across / width;
    float profile = exp(-0.5 * q * q);
    float envelope = sin(m_pi * a);
    envelope *= envelope;
    fragment_color = vec4(v_d.x * envelope * taper * profile, 0.0, 0.0, 0.0);
}
"""

GATHER_MAIN = """
uniform int gather_level;
uniform int raster_displace;
uniform sampler2D raster_displacement;
uniform float flow_side;
uniform float flow_extent;
uniform float flow_margin;
void main() {
    vec2 uv = gl_FragCoord.xy / flow_side;
    vec2 p0 = (uv - 0.5) * flow_extent;
    float r0 = length(p0);
    float value = 0.0;
    if (r0 > flow_radii.x - flow_margin && r0 < flow_radii.y + flow_margin) {
        vec2 p = p0;
        if (raster_displace != 0) p = p0 + texelFetch(raster_displacement, ivec2(gl_FragCoord.xy), 0).xy;
        value = morph_layer(p, gather_level);
    }
    fragment_color = vec4(value, 0.0, 0.0, 1.0);
}
"""

DISPLACEMENT_MAIN = """
uniform float flow_side;
uniform float flow_extent;
uniform float flow_margin;
void main() {
    vec2 uv = gl_FragCoord.xy / flow_side;
    vec2 p = (uv - 0.5) * flow_extent;
    float r = length(p);
    vec2 value = vec2(0.0);
    if (r > flow_radii.x - flow_margin && r < flow_radii.y + flow_margin) {
        value = morph_displacement(p, max(length(p), 1e-4));
    }
    fragment_color = vec4(value, 0.0, 1.0);
}
"""


def library(settings):
    return "#version 330 core\n" + "".join(f"#define {d}\n" for d in flow_defines(settings)) + "\n".join(
        SHADERS.joinpath(name).read_text(encoding="utf-8") for name in flow_sources(settings))


def copy(field, program):
    for name in program:
        uniform = field.program.get(name, None)
        if uniform is None and field.records_program is not None:
            uniform = field.records_program.get(name, None)
        if isinstance(uniform, moderngl.Uniform) and name != "flow_time":
            program[name].value = uniform.value


def main(side=4096, times=(48.0, 120.0)):
    ctx = context()
    field = FlowField(ctx, VERTEX, FlowSettings(field="O-fast", size=side), 6.0, 18.0)
    lib = library(field.settings)
    # The vertex stage needs the field library without universe.glsl's fragment-only ray code.
    universe = SHADERS.joinpath("universe.glsl").read_text(encoding="utf-8")
    cut = universe.index("// Ray generation can change")
    vertex_lib = lib.replace(universe, universe[:cut]).replace("out vec4 fragment_color;", "")
    raster = ctx.program(vertex_shader=vertex_lib + RASTER_VERTEX,
                         fragment_shader=lib + RASTER_FRAGMENT)
    gather = ctx.program(vertex_shader=VERTEX, fragment_shader=lib + GATHER_MAIN)
    displacement = ctx.program(vertex_shader=VERTEX, fragment_shader=lib + DISPLACEMENT_MAIN)
    for program in (raster, gather, displacement):
        copy(field, program)
        for name, value in (("flow_side", float(side)), ("flow_extent", field.extent), ("flow_margin", 0.7)):
            if name in program:
                program[name].value = value
    raster_quad = ctx.vertex_array(raster, [])
    gather_quad = ctx.vertex_array(gather, [])
    displacement_quad = ctx.vertex_array(displacement, [])
    accumulation = ctx.texture((side, side), 1, dtype="f4")
    accumulation_fbo = ctx.framebuffer(color_attachments=[accumulation])
    reference = ctx.texture((side, side), 1, dtype="f4")
    reference_fbo = ctx.framebuffer(color_attachments=[reference])
    displaced = ctx.texture((side, side), 2, dtype="f4")
    displaced.filter = (moderngl.NEAREST, moderngl.NEAREST)
    displaced_fbo = ctx.framebuffer(color_attachments=[displaced])
    geometry = field.index_geometry
    results = {"renderer": ctx.info["GL_RENDERER"], "side": side, "cases": {}}
    for time in times:
        field.prepared = None
        field.prepare(time)
        field._bind_index()
        displaced.use(location=12)
        for program in (raster, gather, displacement):
            program["flow_time"].value = time
            if "raster_displacement" in program:
                program["raster_displacement"].value = 12
        displaced_fbo.use()
        displacement_quad.render(vertices=3)
        d = np.frombuffer(displaced.read(alignment=1), np.float32).reshape(side, side, 2)
        max_displacement = float(np.hypot(d[..., 0], d[..., 1]).max())
        for displace in (0, 1):
            expand = (max_displacement + 0.01) if displace else 0.01
            for level in (0, 1):
                instances = geometry[level]["records"][1] * geometry[level]["cells"] * geometry[level]["slots"]
                raster["raster_level"].value = level
                raster["raster_displace"].value = displace
                raster["raster_expand"].value = expand
                gather["gather_level"].value = level
                gather["raster_displace"].value = displace

                def draw():
                    accumulation_fbo.use()
                    accumulation_fbo.clear(0.0, 0.0, 0.0, 0.0)
                    ctx.enable(moderngl.BLEND)
                    ctx.blend_func = moderngl.ONE, moderngl.ONE
                    ctx.blend_equation = moderngl.FUNC_ADD
                    raster_quad.render(mode=moderngl.TRIANGLES, vertices=6, instances=instances)
                    ctx.disable(moderngl.BLEND)

                def draw_gather():
                    reference_fbo.use()
                    gather_quad.render(vertices=3)
                raster_ms = median(time_draws(ctx, draw, 5))
                gather_ms = median(time_draws(ctx, draw_gather, 5))
                query = ctx.query(samples=True)
                with query:
                    draw()
                contributing_fragments = query.samples
                ours = np.frombuffer(accumulation.read(alignment=1), np.float32).reshape(side, side)
                draw_gather()
                theirs = np.frombuffer(reference.read(alignment=1), np.float32).reshape(side, side)
                differ = ours.view(np.uint32) != theirs.view(np.uint32)
                diff = np.abs(ours.astype(np.float64) - theirs)
                key = f"t{time}/level{level}/{'displaced' if displace else 'undisplaced'}"
                results["cases"][key] = {
                    "raster_ms": raster_ms, "gather_level_ms": gather_ms, "instances": instances,
                    "fragments_not_discarded": int(contributing_fragments), "expand_rg": expand,
                    "identical_bits": bool(not differ.any()), "texels_differing": int(differ.sum()),
                    "max_abs_difference": float(diff.max()),
                    "max_relative_difference": float((diff / np.maximum(np.abs(theirs), 1e-12))[differ].max()) if differ.any() else 0.0}
                print(key, {k: v for k, v in results["cases"][key].items() if k != "instances"}, flush=True)
        results[f"t{time}/max_displacement_rg"] = max_displacement
    # Total rasterized fragments, without discards, for the overdraw estimate.
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"raster-{side}.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    ctx.release()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4096)
