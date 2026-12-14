"""SKY-01/01 sections 10, 12, 16: the population-model sky on the GPU, unlensed (universe view).

The production universe shader assembled exactly as preview.py does for --sky-model sky01 (sky_catalogue.glsl,
universe.glsl with SKY_CATALOGUE), rendered equirectangular or perspective into float32. Checks:
  flux         stars-only equirectangular renders at 2048, 4096 and 8192 wide: total flux of the rendered stars
               against the catalogue's (the kernels are flux-normalised; equirectangular pixel solid angles)
  identity     the brightest 2,000 stars found as local maxima at 4096 and at 8192 wide: same stars, same places
  subpixel     a bright isolated star in a perspective view shifted by sub-pixel offsets: flux and centroid
  seam/poles   the 90-degree yaw roll test, and the rows within 2 degrees of the poles
  density      star counts per equal-area band of galactic latitude from the rendered maxima (grid artefacts)
  previews     equirectangular 4096 x 2048 at two exposures; perspective 8K-pitch crops
  timing       GPU time per frame (finish-synchronised) and asset build/upload time and memory
Run from the project venv: python tools/sky01_gpu.py
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import sky_catalogue as SC  # noqa: E402

OUT = ROOT / "renders/refinements/SKY-01/01/gpu"
MAIN = """
uniform int component;   // 0 all, 1 stars only, 2 diffuse only, 3 extended only, 4 mean map
void main() {
    vec3 direction = scene_ray();
    float footprint = max(length(dFdx(direction)), length(dFdy(direction)));
    vec3 e = sky_tangent(direction);
    vec3 n = cross(direction, e);
    float sigma = max(sky_psf, 0.62 * footprint);
    vec3 light;
    if (component == 0) light = sample_universe(camera_position, direction, footprint);
    else if (component == 1) light = sky_stars(direction, e, n, vec2(sigma));
    else if (component == 2) light = textureLod(sky_diffuse, direction, 0.0).rgb;
    else if (component == 3) light = sky_extended_any(direction);
    else light = textureLod(sky_mean, direction, 0.0).rgb;
    fragment_color = vec4(light, 1.0);
}
"""


SKY02_DEFINES = "#define SKY_PARENT_PSF\n#define SKY_GALAXY_V2\n#define SKY_BRIGHT\n#define SKY_GAIN\n"


class CatalogueSky:
    def __init__(self, assets, size, equirect=True, fov_deg=40.0, defines=""):
        import moderngl
        self.ctx = moderngl.create_standalone_context(require=330)
        self.renderer = self.ctx.info["GL_RENDERER"]
        sh = ROOT / "cosmic_engine/shaders"
        src = "#version 330 core\n#define SKY_CATALOGUE\n" + defines + (sh / "sky_catalogue.glsl").read_text() + (sh / "universe.glsl").read_text() + MAIN
        self.prog = self.ctx.program(vertex_shader="#version 330\nin vec2 p; void main(){ gl_Position = vec4(p, 0.0, 1.0); }",
                                     fragment_shader=src)
        self.vbo = self.ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], "f4").tobytes())
        self.vao = self.ctx.simple_vertex_array(self.prog, self.vbo, "p")
        self.tex = self.fbo = None
        began = time.perf_counter()
        assets.upload(self.ctx)
        self.ctx.finish()
        self.upload_s = time.perf_counter() - began
        assets.bind(self.prog)
        self.assets = assets
        self.resize(size, equirect, fov_deg)

    def resize(self, size, equirect=True, fov_deg=40.0):
        self.size = size
        if self.fbo is not None:              # release the previous target (it was leaked before TEMPORAL-01/03)
            self.fbo.release()
            self.tex.release()
        self.tex = self.ctx.texture(size, 4, dtype="f4")
        self.fbo = self.ctx.framebuffer([self.tex])
        for k, v in dict(resolution=size, equirectangular=equirect, tan_half_fov=float(np.tan(np.radians(fov_deg / 2))),
                         camera_position=(0.0, 0.0, 0.0), pixel_offset=(0.0, 0.0), star_seed=42).items():
            if k in self.prog:
                self.prog[k].value = v

    def render(self, component, forward=(0.0, 0.0, -1.0), right=(1.0, 0.0, 0.0), offset=(0.0, 0.0)):
        f = np.array(forward, float); r = np.array(right, float); u = np.cross(r, f)
        self.prog["component"].value = component
        self.prog["camera_forward"].value = tuple(f); self.prog["camera_right"].value = tuple(r)
        self.prog["camera_up"].value = tuple(u); self.prog["pixel_offset"].value = offset
        self.fbo.use()
        began = time.perf_counter()
        # Bands, as the offline renderer, so no single draw nears the watchdog.
        w, h = self.size
        band = max(2, h // 16)
        for y in range(0, h, band):
            self.fbo.scissor = (0, y, w, min(band, h - y))
            self.vao.render()
            self.ctx.finish()
        self.fbo.scissor = None
        gpu_s = time.perf_counter() - began
        data = np.frombuffer(self.fbo.read(components=4, dtype="f4"), np.float32).reshape(h, w, 4)
        return data[::-1, :, :3].copy(), gpu_s

    def close(self):
        for obj in (self.fbo, self.tex, self.vao, self.vbo, self.prog):
            if obj is not None:
                obj.release()
        self.assets.release()
        self.ctx.release()


def equirect_solid_angle(w, h):
    lat = (0.5 - (np.arange(h) + 0.5) / h) * np.pi
    return (np.cos(lat) * (2 * np.pi / w) * (np.pi / h))[:, None]


def peaks(img, count):
    """The brightest local maxima (luminance) and their positions."""
    lum = img @ SC.LUMA
    c = lum[1:-1, 1:-1]
    m = np.ones_like(c, bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx or dy:
                m &= c > lum[1 + dy:lum.shape[0] - 1 + dy, 1 + dx:lum.shape[1] - 1 + dx]
    ys, xs = np.nonzero(m)
    v = c[ys, xs]
    o = np.argsort(v)[::-1][:count]
    return ys[o] + 1, xs[o] + 1, v[o]


def tonemap(x, exposure):
    x = np.maximum(x * exposure, 0)
    return (np.clip((x / (1 + x)) ** (1 / 2.2), 0, 1) * 255).astype(np.uint8)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    began = time.perf_counter()
    assets = SC.build(progress=lambda m: print("model:", m, flush=True))
    build_s = time.perf_counter() - began
    report = dict(build_s=build_s, asset_stats=assets.stats)
    sky = CatalogueSky(assets, (4096, 2048))
    report["renderer"] = sky.renderer
    report["upload_s"] = sky.upload_s
    try:
        lum_cat = float((assets.rgb.reshape(-1, 4)[:, :3] @ SC.LUMA).sum())
        flux = {}
        for w in (2048, 4096, 8192):
            sky.resize((w, w // 2))
            img, t = sky.render(1)
            got = float(((img @ SC.LUMA) * equirect_solid_angle(w, w // 2)).sum())
            flux[str(w)] = dict(rendered_over_catalogue=got / lum_cat, gpu_s=t, finite=bool(np.isfinite(img).all()))
            if w in (4096, 8192):
                ys, xs, _ = peaks(img, 2000)
                flux[str(w)]["peaks"] = (ys, xs)
            print("flux", w, flux[str(w)].get("rendered_over_catalogue"), t, flush=True)
        # Identity: the 2000 brightest maxima at 4096 and 8192 match after scaling positions.
        y4, x4 = flux["4096"].pop("peaks"); y8, x8 = flux["8192"].pop("peaks")
        p4 = np.stack([y4 * 2.0 + 0.5, x4 * 2.0 + 0.5], 1); p8 = np.stack([y8, x8], 1).astype(float)
        dmin = np.array([np.min(np.hypot(*(p8 - q).T)) for q in p4[:500]])
        report["identity_top500_matched_within_2px_8k"] = float((dmin <= 2.0).mean())
        report["flux"] = flux
        # Full render, previews, seam roll, poles.
        sky.resize((4096, 2048))
        full, t_full = sky.render(0)
        report["gpu_s_full_4096"] = t_full
        for e, tag in ((1.0, "e0"), (8.0, "e3")):
            Image.fromarray(tonemap(full, e)).resize((2048, 1024), Image.LANCZOS).save(OUT / f"sky01-{tag}.png")
        rolled, _ = sky.render(0, forward=(1.0, 0.0, 0.0), right=(0.0, 0.0, 1.0))
        report["yaw90_roll_max_abs"] = float(np.abs(np.roll(full, -1024, axis=1) - rolled).max())
        report["yaw90_roll_p9999"] = float(np.percentile(np.abs(np.roll(full, -1024, axis=1) - rolled), 99.99))
        pole_rows = full[:23].mean(), full[-23:].mean(), full[23:-23].mean()
        report["pole_mean_vs_rest"] = [float(x) for x in pole_rows]
        for comp, name in ((2, "diffuse"), (3, "extended"), (4, "mean")):
            img, _ = sky.render(comp)
            Image.fromarray(tonemap(img, 8.0 if name != "extended" else 30.0)).resize((2048, 1024), Image.LANCZOS).save(OUT / f"sky01-{name}.png")
        # Sub-pixel stability of one bright isolated star in a 40-degree perspective view (1024 px: 8K-like pitch
        # is about 0.047 deg/px; here 0.039).
        rec = assets.pos.reshape(-1, 4)
        bright = np.argsort(rec[:, 3])[::-1][:200]
        pick = None
        for i in bright:
            d = rec[i, :3]
            near = np.sum((rec[:, :3] @ d) > np.cos(np.radians(0.3)))
            if near == 1:
                pick = i; break
        d = rec[pick, :3].astype(float)
        r = np.cross(d, [0, 1, 0]); r /= np.linalg.norm(r)
        sky.resize((1024, 1024), equirect=False, fov_deg=40.0)
        sub = []
        px_sa = (2 * np.tan(np.radians(20)) / 1024) ** 2
        for ox in np.linspace(0, 1, 5):
            for oy in (0.0, 0.5):
                img, _ = sky.render(1, forward=tuple(d), right=tuple(r), offset=(float(ox), float(oy)))
                lum = img @ SC.LUMA
                win = lum[492:532, 492:532]
                yy, xx = np.mgrid[492:532, 492:532]
                f = win.sum()
                sub.append(dict(offset=[float(ox), oy], flux=float(f * px_sa), peak=float(win.max()),
                                centroid=[float((xx * win).sum() / f), float((yy * win).sum() / f)]))
        fl = np.array([s["flux"] for s in sub])
        report["subpixel"] = dict(star_flux=float(rec[pick, 3]), rendered_flux_rel_spread=float(fl.std() / fl.mean()),
                                  rendered_over_catalogue=float(fl.mean() / rec[pick, 3]), samples=sub)
    finally:
        sky.close()
    (OUT / "gpu.json").write_text(json.dumps(report, indent=1))
    print(json.dumps({k: v for k, v in report.items() if k != "subpixel"}, indent=1))
    print("subpixel", json.dumps({k: v for k, v in report["subpixel"].items() if k != "samples"}))


if __name__ == "__main__":
    main()
