"""RING-01/02: the renderer's own crossing radii against float64, for the error floor of every GPU candidate.

The production geodesic (RK4 in orbit angle, h <= 0.025 rad, float32, Hermite interpolation at the crossing)
is traced for rays in each third-order patch, through the production shader with a probe that records the
radius of crossing k (disk-plane crossing index) for each ray. The same float32 directions are traced in
float64 by tools/ring02_orbit.py, so direction rounding is excluded; it is measured separately by tracing the
unrounded directions in float64. Reported per state and crossing: |r_gpu - r_64| as p50 / p95 / max in r_g
and in disk-field texels (0.0091 r_g), over rays whose crossing lands on the disk (6-18 r_g).
Run from the project venv: python tools/ring02_geodesic.py
"""
import json
import sys

import moderngl
import numpy as np

import ring02_orbit as orb
import ring02_reference as rr
from lens02_gpu import read
from lens03_disk import PITCH, DiskScene
from ring02_patchref import OUT as REFS, end_state, patch_definition

OUT = REFS.parent / "geodesic"
STATES = ("distant", "cut-14rg", "strong-field", "photon-sphere", "horizon", "interior", "end")
MAIN = """
uniform sampler2D probe_dirs;
uniform int probe_k;
void main() {
    vec3 d = texelFetch(probe_dirs, ivec2(gl_FragCoord.xy), 0).xyz;
    vec3 origin = center + vec3(0.0, 0.0, observer_radius * gravitational_radius);
    probe_radius = -1.0;
    lensed_scene(origin, d, 1e-7);
    fragment_color = vec4(probe_radius, 0.0, 0.0, 1.0);
}
"""
HOOK = "                float disk_radius = 1.0 / u;\n"


def main(step=None, kahan=False):
    """step: optional largest RK4 step (rad) replacing the production 0.025, to separate truncation from rounding.
    kahan: compensated (Kahan) summation of the orbit state and the accumulated orbit angle, the same RK4 otherwise."""
    from lens02_frames import states
    OUT.mkdir(parents=True, exist_ok=True)
    scene = DiskScene()
    result = {}
    try:
        source = scene.source_text("off", 0.0, True, False, "", MAIN)
        source = source.replace("vec3 lensed_scene(vec3 origin, vec3 direction, float footprint) {",
                                "float probe_radius = -1.0;\nuniform int probe_k_hook;\n"
                                "vec3 lensed_scene(vec3 origin, vec3 direction, float footprint) {", 1)
        assert source.count(HOOK) == 1
        source = source.replace(HOOK, HOOK + "                if (int(floor(crossing / orbit_pi + 1e-4)) == probe_k - 1) probe_radius = disk_radius;\n")
        source = source.replace("uniform int probe_k_hook;\n", "uniform int probe_k;\n").replace("\nuniform int probe_k;\nvoid main()", "\nvoid main()")
        if step is not None:
            body = "    return min(accurate ? 0.025 : 0.12, 0.05 / max(abs(state.y), 0.05));"
            assert source.count(body) == 1
            source = source.replace(body, f"    return min(accurate ? {step} : 0.12, 0.05 / max(abs(state.y), 0.05));")
            source = source.replace("int step_limit = accurate ? 1152 : 224;", f"int step_limit = accurate ? {int(1152 * 0.025 / step) + 1} : 224;")
        if kahan:
            loop_step = "        vec2 next = orbit_step(state, h, accurate);\n"
            assert source.count(loop_step) == 1
            source = source.replace(loop_step, """        vec2 next;
        vec2 kahan_next;
        {
            vec2 k1 = orbit_derivative(state);
            vec2 k2 = orbit_derivative(state + 0.5 * h * k1);
            vec2 k3 = orbit_derivative(state + 0.5 * h * k2);
            vec2 k4 = orbit_derivative(state + h * k3);
            vec2 y = (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4) - kahan_c;
            next = state + y;
            kahan_next = (next - state) * kahan_one - y;    // uniform 1: keeps the compiler from folding it to 0
        }
""")
            for old_line, new_line in (("        angle += h;\n        state = next;\n",
                                        "        { float y = h - angle_c; float t = angle + y; angle_c = (t - angle) * kahan_one - y; angle = t; }\n"
                                        "        state = next;\n        kahan_c = kahan_next;\n"),
                                       ("    float angle = 0.0;\n", "    float angle = 0.0;\n    vec2 kahan_c = vec2(0.0);\n    float angle_c = 0.0;\n"),
                                       ("float probe_radius = -1.0;\n", "float probe_radius = -1.0;\nuniform float kahan_one;\n")):
                assert source.count(old_line) == 1, old_line
                source = source.replace(old_line, new_line)
        program = scene.ctx.program(vertex_shader=read("preview.vert"), fragment_shader=source)
        if kahan:
            program["kahan_one"].value = 1.0
        vao = scene.ctx.vertex_array(program, [])
        rng = np.random.default_rng(5)
        for name in STATES:
            state = end_state() if name == "end" else scene.renderer.state(states()[name])
            defn = patch_definition(name, "k3")
            patch = rr.Patch(defn["alpha"], defn["psi"])
            ref = rr.Reference(state["observer_radius"], patch)
            scene.bind(program, state, "A", "off")
            entry = {"observer_radius": float(state["observer_radius"])}
            for k in (2, 3, 4):
                # Rays on the escaping side within 6 pixels of the critical point, densest near it.
                y = rng.uniform(-16, 16, 65536)
                xc = ref.critical_x(y)
                x = xc - 10.0 ** rng.uniform(-4, np.log10(6.0), y.size)
                ok = np.isfinite(x)
                v = patch.d0 + PITCH * (x[ok, None] * patch.ea + y[ok, None] * patch.ep)
                v /= np.linalg.norm(v, axis=-1, keepdims=True)
                d32 = v.astype(np.float32)
                n = d32.shape[0]
                w = 4096
                h = -(-n // w)
                data = np.zeros((h * w, 4), np.float32)
                data[:n, :3] = d32
                tex = scene.ctx.texture((w, h), 4, data.tobytes(), dtype="f4")
                tex.filter = (moderngl.NEAREST, moderngl.NEAREST)
                target = scene.ctx.texture((w, h), 4, dtype="f4")
                fbo = scene.ctx.framebuffer([target])
                tex.use(location=14)
                program["probe_dirs"].value = 14
                program["probe_k"].value = k
                fbo.use()
                vao.render(vertices=3)
                scene.ctx.finish()
                r_gpu = np.frombuffer(target.read(), np.float32).reshape(-1, 4)[:n, 0].astype(np.float64)
                fbo.release(); target.release(); tex.release()
                d64 = d32.astype(np.float64)
                d64 /= np.linalg.norm(d64, axis=-1, keepdims=True)
                a64 = np.arctan2(np.hypot(d64[:, 0], d64[:, 1]), d64[:, 2]); p64 = np.arctan2(d64[:, 1], d64[:, 0])
                r64 = ref.geometry(a64, p64, k)[2][:, k - 1]
                ae = np.arctan2(np.hypot(v[:, 0], v[:, 1]), v[:, 2]); pe = np.arctan2(v[:, 1], v[:, 0])
                r_exact = ref.geometry(ae, pe, k)[2][:, k - 1]
                on = (r64 >= 6) & (r64 <= 18) & (r_gpu > 0)
                err = np.abs(r_gpu[on] - r64[on])
                rounding = np.abs(r64[on] - r_exact[on])
                texel = rr.TEXEL
                pct = lambda e: [float(np.percentile(e, 50)), float(np.percentile(e, 95)), float(e.max())] if e.size else None
                entry[f"crossing {k}"] = dict(rays=int(on.sum()), gpu_vs_float64_rg=pct(err),
                                              gpu_vs_float64_texels=[x / texel for x in pct(err)] if err.size else None,
                                              direction_rounding_rg=pct(rounding),
                                              relative=pct(err / r64[on]) if err.size else None)
                print(name, k, json.dumps(entry[f"crossing {k}"]), flush=True)
            result[name] = entry
            name_out = "geodesic" + (f"-step-{step}" if step else "") + ("-kahan" if kahan else "") + ".json"
            (OUT / name_out).write_text(json.dumps(result, indent=1))
    finally:
        scene.close()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "kahan"]
    main(float(args[0]) if args else None, "kahan" in sys.argv[1:])
