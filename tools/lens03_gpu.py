"""LENS-01/03 GPU probes on the RTX 3050 (standalone context, GL_RENDERER checked).

Disk audit: the real lensed_scene for explicit view directions and observer footprint vectors, with
the disk made transparent so the orbit runs to its fate, recording the first three geometric disk-plane
crossings (u > 0): the crossing point in disk coordinates, the shader's analytic columns dP/dalpha and
dP/dpsi (lens_disk.glsl) and its linearity measures. Instrumentation is inserted as text into copies of
the shader sources; the repository is untouched.
"""
import numpy as np

from lens02_gpu import Context, insert, read, universe
from cosmic_engine.lens import critical_offset, defines, tables
from cosmic_engine.offline import PRESETS

CROSSING = "            float u = orbit_inverse_radius(state, next, h, (crossing - angle) / h, accurate);\n"


def disk_normal(config=None):
    config = config or PRESETS["D09-S1-R3"]
    inc, roll = np.radians([config.disk_inclination, 8.0])
    return np.array([np.sin(roll) * np.sin(inc), np.cos(roll) * np.sin(inc), np.cos(inc)])


def disk_axes(normal):
    ex = np.cross(normal, [0.0, 1.0, 0.0])
    ex /= np.linalg.norm(ex)
    return ex, np.cross(normal, ex)


def audit_source(disk="grad", extra=""):
    head = "#version 330 core\n" + defines("off", disk) + extra
    body = read("black_hole.frag").rsplit("void main()", 1)[0]
    body = insert(body, "vec3 lensed_scene(vec3 origin, vec3 direction, float footprint) {",
                  "vec4 audit_a[3];\nvec4 audit_b[3];\nint audit_k = 0;\nvec4 path = vec4(0.0);\n"
                  "vec3 lensed_scene(vec3 origin, vec3 direction, float footprint) {")
    body = insert(body, CROSSING, CROSSING +
                  "            if (u > 0.0 && audit_k < 3) {\n"
                  "                lens_disk_footprint(disk_normal, radial, tangent, cosine, sine, crossing, state, next,\n"
                  "                    lens_w, lens_w_next, lens_v, lens_v_next, h, (crossing - angle) / h, u, disk_x, disk_y);\n"
                  "                vec3 audit_p = orbit_direction(radial, tangent, crossing) / u;\n"
                  "                audit_a[audit_k] = vec4(dot(audit_p, disk_x), dot(audit_p, disk_y), lens_disk_partials.xy);\n"
                  "                audit_b[audit_k] = vec4(lens_disk_partials.zw, lens_disk_kappa);\n"
                  "                audit_k++;\n"
                  "            }\n")
    body = insert(body, "            if (u > 0.0 && u < 0.2) {", "            if (false) {")
    body = insert(body, "            float escape_angle = angle + h * state.x / (state.x - next.x);\n",
                  "            float escape_angle = angle + h * state.x / (state.x - next.x);\n"
                  "            path.xy = vec2(1.0, escape_angle);\n")
    body = insert(body, "        vec2 next = orbit_step(state, h, accurate);\n",
                  "        vec2 next = orbit_step(state, h, accurate);\n        path.z = float(i + 1);\n")
    main = """
uniform sampler2D audit_rays;
uniform sampler2D audit_dx;
uniform sampler2D audit_dy;
layout(location = 1) out vec4 out_b0;
layout(location = 2) out vec4 out_a1;
layout(location = 3) out vec4 out_b1;
layout(location = 4) out vec4 out_a2;
layout(location = 5) out vec4 out_b2;
layout(location = 6) out vec4 out_path;
void main() {
    ivec2 p = ivec2(gl_FragCoord.xy);
    vec3 d = texelFetch(audit_rays, p, 0).xyz;
    lens_pixel_x = texelFetch(audit_dx, p, 0).xyz;
    lens_pixel_y = texelFetch(audit_dy, p, 0).xyz;
    float footprint = max(length(lens_pixel_x), length(lens_pixel_y));
    for (int k = 0; k < 3; ++k) { audit_a[k] = vec4(0.0); audit_b[k] = vec4(0.0); }
    vec3 origin = infalling ? center + vec3(0.0, 0.0, observer_radius * gravitational_radius) : camera_position;
    lensed_scene(origin, d, footprint);
    fragment_color = audit_a[0];
    out_b0 = audit_b[0]; out_a1 = audit_a[1]; out_b1 = audit_b[1]; out_a2 = audit_a[2]; out_b2 = audit_b[2];
    out_path = vec4(path.xyz, float(audit_k));
}
"""
    parts = [universe("full"), read("schwarzschild.glsl"), read("lens_footprint.glsl"), read("lens_disk.glsl")]
    return head + "\n".join(parts) + "\n" + body + main


def scene_uniforms(r, falling, normal):
    config = PRESETS["D09-S1-R3"]
    means = tables()["star_mean"]
    return dict(observer_radius=r, infalling=falling, lensing_mode=2, disk_normal=tuple(normal),
                disk_outer_radius=config.disk_outer_radius, disk_luminosity=1.0, elapsed_time=0.0, star_seed=42,
                camera_position=(0.0, 0.0, -24.0 + 0.8 * r),
                lens_critical_offset=critical_offset(r, falling) if (falling or r > 2) else 0.0,
                lens_star_mean1=tuple(means["lens_star_mean1"]), lens_star_mean2=tuple(means["lens_star_mean2"]))


class DiskAudit(Context):
    def crossings(self, r, falling, rays, dx, dy, disk="grad", extra=""):
        """rays, dx, dy: (h, w, 3) observer-frame directions and footprint vectors (+z outward radial).
        Returns (point, d_alpha, d_psi, kappa): (h, w, 3, 2) arrays per crossing index (NaN where the ray
        has no such crossing), and the path (fate, escape angle, steps, crossings)."""
        pad = lambda a: np.concatenate([a, np.zeros(a.shape[:2] + (1,))], axis=-1)
        outputs, _ = self.draw(("audit", disk, extra), audit_source(disk, extra),
                               dict(audit_rays=pad(rays), audit_dx=pad(dx), audit_dy=pad(dy)),
                               scene_uniforms(r, falling, disk_normal()), 7)
        path = outputs[6]
        a = np.stack(outputs[0:6:2], 2)
        b = np.stack(outputs[1:6:2], 2)
        valid = np.arange(3)[None, None, :] < path[..., 3:4]
        nan = lambda x: np.where(valid[..., None], x, np.nan)
        return nan(a[..., 0:2]), nan(a[..., 2:4]), nan(b[..., 0:2]), nan(b[..., 2:4]), path
