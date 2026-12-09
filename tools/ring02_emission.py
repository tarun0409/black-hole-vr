"""RING-01/02: the renderer's rest-frame disk emission at arbitrary disk points, evaluated on the GPU.

The reference integrals need the radiance of an infinitely thin ray: the production emission (flow_emission:
the disk field or an analytic source in the field's texture, its mapping, the radial flux profile and the
palette) at the exact disk point of a float64 crossing, with no footprint filtering (lod = flow_lod_bias = 0,
bilinear at level 0, as the renderer's own thin rays). Rather than port that code, a fragment program built
from the production shader source (via tools/lens03_disk.DiskScene, with LENS_DISK off so that flow_fetch is a
plain textureLod) evaluates disk_emission(point, radius, 0) for a list of points read from a float texture.
Frequency factors, coverage and compositing are applied by the caller in float64.
"""
import moderngl
import numpy as np

from lens02_gpu import read

MAIN = """
uniform sampler2D ring_points;   // x, y in disk coordinates (r_g), radius, 1 if valid
void main() {
    vec4 p = texelFetch(ring_points, ivec2(gl_FragCoord.xy), 0);
    fragment_color = vec4(p.w > 0.5 ? disk_emission(p.xy, p.z, 0.0) : vec3(0.0), 1.0);
}
"""
WIDTH = 4096
UNIT = 14


class Emission:
    def __init__(self, scene):
        self.scene = scene
        self.program = scene.ctx.program(vertex_shader=read("preview.vert"),
                                         fragment_shader=scene.source_text("off", 0.0, True, False, "", MAIN))
        self.vao = scene.ctx.vertex_array(self.program, [])
        self.bound = None

    def bind(self, state, source):
        if self.bound == (state["disk_time"], state["observer_radius"], source):
            return
        self.scene.set_field(source, state["disk_time"])
        self.scene.bind(self.program, state, source, "off")
        self.bound = (state["disk_time"], state["observer_radius"], source)

    def __call__(self, state, source, points, radii, chunk=1 << 22):
        """Rest-frame emission (n, 3) float64 at disk points (n, 2) with cylindrical radii (n,)."""
        self.bind(state, source)
        n = len(radii)
        out = np.zeros((n, 3))
        ctx = self.scene.ctx
        for start in range(0, n, chunk):
            stop = min(n, start + chunk)
            m = stop - start
            h = -(-m // WIDTH)
            data = np.zeros((h * WIDTH, 4), np.float32)
            data[:m, 0:2] = points[start:stop]
            data[:m, 2] = radii[start:stop]
            data[:m, 3] = 1.0
            tex = ctx.texture((WIDTH, h), 4, data.tobytes(), dtype="f4")
            tex.filter = (moderngl.NEAREST, moderngl.NEAREST)
            target = ctx.texture((WIDTH, h), 4, dtype="f4")
            fbo = ctx.framebuffer([target])
            try:
                tex.use(location=UNIT)
                self.program["ring_points"].value = UNIT
                fbo.use()
                band = max(1, (1 << 21) // WIDTH)
                for y in range(0, h, band):
                    fbo.scissor = (0, y, WIDTH, min(band, h - y))
                    self.vao.render(vertices=3)
                    ctx.finish()
                fbo.scissor = None
                out[start:stop] = np.frombuffer(target.read(), np.float32).reshape(-1, 4)[:m, :3]
            finally:
                fbo.release()
                target.release()
                tex.release()
        return out

    def close(self):
        self.vao.release()
        self.program.release()
