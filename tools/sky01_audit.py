"""SKY-01/01 section 1: audit of the existing (S0) background universe.

Part 1, CPU (exact): the star layers of cosmic_engine/shaders/universe.glsl reproduced bit for bit in numpy (the
shader's 32-bit hash, cell ids, jitter, brightness, width, colour). Every lattice cell whose star can be seen is
enumerated, so the catalogue is the shader's own, not a sample:
  a star is the point p = cell + 0.5 + jitter in the scaled lattice (scale 74 or 145 cells per unit direction);
  it is seen in direction p/|p| with peak weight support(|R - |p||) (the shader's radial taper), R = scale;
  its flux (radiance integrated over solid angle, pixel footprint below its width) is
      F = 2 pi (width / R)^2 * peak * support * colour,   peak = mix(0.035, 1.7, b), b = u^6, width = mix(0.018, 0.065, b);
  layer 2 is multiplied by (0.16 + 0.24 band(direction)).
Reported: effective star counts, counts by flux (magnitudes on an arbitrary zero point), the slope of log N(<m),
colour (chromaticity and an equivalent correlated colour temperature), angular widths, density over the sphere
(equal-area bins; cube-lattice structure against the angle from the lattice axes), the integrated light of every
sky component, and the calibrated point-star means for comparison.

Part 2, GPU: equirectangular renders of each component alone (no black hole, no lensing) from the shader itself,
plus the dust clouds seen from observer positions along the film (they are evaluated from the camera origin).
Run from the project venv: python tools/sky01_audit.py [cpu] [gpu]
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "renders/refinements/SKY-01/01/audit"
SEED = 42
LAYERS = ((74.0, SEED), (145.0, SEED ^ 0x51ED270B))
BAND_NORMAL = np.array([0.28, 0.92, 0.18]) / np.linalg.norm([0.28, 0.92, 0.18])
M32 = np.uint64(0xFFFFFFFF)


def hash32(v):
    v = np.asarray(v, np.uint64) & M32
    v ^= v >> np.uint64(16)
    v = (v * np.uint64(0x7FEB352D)) & M32
    v ^= v >> np.uint64(15)
    v = (v * np.uint64(0x846CA68B)) & M32
    return v ^ (v >> np.uint64(16))


def random(v):
    return (hash32(v) >> np.uint64(8)).astype(np.float64) / 16777216.0


def cell_id(cells, seed):
    c = cells.astype(np.int64) & 0xFFFFFFFF
    x, y, z = (c[:, i].astype(np.uint64) for i in range(3))
    return hash32(x ^ np.uint64(seed)) ^ hash32((y + np.uint64(0x9E3779B9)) & M32) ^ hash32((z + np.uint64(0x85EBCA6B)) & M32)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def band(d):
    lat = np.abs(d @ BAND_NORMAL)
    return np.exp(-lat * lat * 42.0)


def catalogue(scale, seed):
    """Every star of a layer that can be seen: direction, support, brightness b, width (rad), flux (RGB), colour t."""
    r = scale
    lo, hi = int(np.floor(-r - 2)), int(np.ceil(r + 2))
    out = []
    zs = np.arange(lo, hi + 1)
    for x in range(lo, hi + 1):
        yy, zz = np.meshgrid(np.arange(lo, hi + 1), zs, indexing="ij")
        cells = np.stack([np.full(yy.size, x), yy.ravel(), zz.ravel()], 1)
        centre = cells + 0.5
        dist = np.linalg.norm(centre, axis=1)
        keep = np.abs(dist - r) < 1.0
        if not keep.any():
            continue
        cells = cells[keep]
        ids = cell_id(cells, seed)
        jitter = (np.stack([random(ids), random(ids + np.uint64(1)), random(ids + np.uint64(2))], 1) - 0.5) * 0.30
        p = cells + 0.5 + jitter
        pd = np.linalg.norm(p, axis=1)
        sample = p / pd[:, None] * r                      # the sky point at the star's direction
        same = np.all(np.floor(sample).astype(np.int64) == cells, axis=1)
        support = (1.0 - smoothstep(0.20, 0.34, np.abs(r - pd))) * same
        m = support > 0
        b = random(ids[m] + np.uint64(3)) ** 6
        t = random(ids[m] + np.uint64(4))
        out.append(dict(direction=p[m] / pd[m, None], support=support[m], b=b, t=t))
    cat = {k: np.concatenate([o[k] for o in out]) for k in out[0]}
    b = cat["b"]
    peak = 0.035 + (1.7 - 0.035) * b
    width_cells = 0.018 + (0.065 - 0.018) * b
    cat["width_rad"] = width_cells / r
    orange, blue, white = np.array([1.0, 0.67, 0.43]), np.array([0.57, 0.75, 1.0]), np.array([1.0, 0.95, 0.89])
    colour = orange + (blue - orange) * cat["t"][:, None]
    colour = colour + (white - colour) * 0.45
    cat["colour"] = colour
    cat["flux"] = (2 * np.pi * cat["width_rad"] ** 2 * peak * cat["support"])[:, None] * colour
    return cat


def cct_from_linear_srgb(rgb):
    """Equivalent correlated colour temperature (McCamy) of linear sRGB triples, treating them as colours."""
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = rgb @ m.T
    s = xyz.sum(1)
    x, y = xyz[:, 0] / s, xyz[:, 1] / s
    n = (x - 0.3320) / (0.1858 - y)
    return 449 * n ** 3 + 3525 * n ** 2 + 6823.3 * n + 5520.33, np.stack([x, y], 1)


def equal_area_bins(d, n_z=60, n_lon=120):
    z = np.clip(d[:, 2], -1, 1 - 1e-12)
    lon = np.arctan2(d[:, 1], d[:, 0])
    iz = ((z + 1) / 2 * n_z).astype(int)
    il = ((lon + np.pi) / (2 * np.pi) * n_lon).astype(int) % n_lon
    return iz * n_lon + il, n_z * n_lon


def cpu():
    OUT.mkdir(parents=True, exist_ok=True)
    luma = np.array([0.2126, 0.7152, 0.0722])
    report = {"layers": {}}
    means = json.loads((ROOT / "cosmic_engine/data/lens_footprint.json").read_text())["star_mean"]
    for (scale, seed), name in zip(LAYERS, ("layer1", "layer2")):
        cat = catalogue(scale, seed)
        d = cat["direction"]
        w = cat["support"]
        flux = cat["flux"]
        if name == "layer2":
            flux = flux * (0.16 + 0.24 * band(d))[:, None]
        fl = flux @ luma
        mag = -2.5 * np.log10(fl / fl.max())                     # 0 = the layer's brightest star
        order = np.sort(mag)
        n_cum = np.arange(1, order.size + 1)
        sel = (order > 1.0) & (order < order[-1] - 1.0)
        slope = float(np.polyfit(order[sel], np.log10(n_cum[sel]), 1)[0])
        hist_m = np.histogram(mag, bins=np.arange(0, np.ceil(mag.max()) + 0.5, 0.5))
        cct, xy = cct_from_linear_srgb(cat["colour"])
        idx, nb = equal_area_bins(d)
        counts = np.bincount(idx, weights=w, minlength=nb)
        # Cube-lattice structure: effective density against the angle from the nearest lattice axis.
        axis_angle = np.degrees(np.arccos(np.abs(d).max(1)))
        bins_axis = np.arange(0, 55.1, 2.5)
        dens_axis = []
        for a0, a1 in zip(bins_axis[:-1], bins_axis[1:]):
            # solid angle of the region with axis angle in [a0, a1): 6 caps
            sa = 6 * 2 * np.pi * (np.cos(np.radians(a0)) - np.cos(np.radians(a1)))
            sel_a = (axis_angle >= a0) & (axis_angle < a1)
            if a1 > 45:
                sa = np.nan                                       # caps overlap beyond 45 deg
            dens_axis.append(dict(deg=[float(a0), float(a1)], stars_per_sr=float(w[sel_a].sum() / sa) if sa == sa else None))
        sky_mean = flux.sum(0) / (4 * np.pi)
        report["layers"][name] = dict(
            scale_cells_per_unit=scale, seed=int(seed),
            effective_stars=float(w.sum()), stars_with_any_support=int(w.size),
            stars_per_sr=float(w.sum() / (4 * np.pi)), stars_per_square_degree=float(w.sum() / 41252.96),
            mean_separation_deg=float(np.degrees(np.sqrt(4 * np.pi / w.sum()))),
            brightness_b="u^6 (u uniform): median %.2e, 1%% of stars above %.3f" % (np.median(cat["b"]), np.quantile(cat["b"], 0.99)),
            peak_radiance_range=[0.035, 1.7],
            width_arcmin_p5_p50_p95=[float(x) for x in np.percentile(np.degrees(cat["width_rad"]) * 60, [5, 50, 95])],
            width_in_8k_pixels_p50=float(np.median(cat["width_rad"]) / (2 * np.pi / 7680)),
            magnitude_range=float(mag.max()), log_n_slope_per_mag=slope,
            magnitude_histogram=dict(edges=hist_m[1].tolist(), counts=hist_m[0].tolist()),
            flux_share_brightest_1pct=float(np.sort(fl)[::-1][: max(1, fl.size // 100)].sum() / fl.sum()),
            colour_cct_K_p5_p50_p95=[float(x) for x in np.percentile(cct, [5, 50, 95])],
            colour_correlated_with_flux=float(np.corrcoef(cat["t"], fl)[0, 1]),
            density_equal_area_bins=dict(bins=nb, mean=float(counts.mean()), std=float(counts.std()),
                                         poisson_std=float(np.sqrt(counts.mean())), max=float(counts.max()), min=float(counts.min())),
            density_vs_axis_angle=dens_axis,
            mean_radiance_from_catalogue=sky_mean.tolist(),
            calibrated_mean=means["lens_star_mean1" if name == "layer1" else "lens_star_mean2"])
        np.savez_compressed(OUT / f"{name}-catalogue.npz", direction=d.astype(np.float32), flux=flux.astype(np.float32),
                            width_rad=cat["width_rad"].astype(np.float32), support=w.astype(np.float32), t=cat["t"].astype(np.float32))
        print(name, json.dumps({k: v for k, v in report["layers"][name].items() if k not in ("magnitude_histogram", "density_vs_axis_angle")}), flush=True)
    (OUT / "audit-cpu.json").write_text(json.dumps(report, indent=1))


GPU_MAIN = """
uniform int component;   // 0 all, 1 floor, 2 band (mottled), 3 stars layer 1, 4 stars layer 2 (with band factor),
                         // 5 galaxies, 6 dust, 7 band factor alone (no mottling)
void main() {
    vec3 direction = scene_ray();
    float footprint = max(length(dFdx(direction)), length(dFdy(direction)));
    vec3 origin = camera_position;
    vec3 light = vec3(0.0);
    vec3 band_normal = normalize(vec3(0.28, 0.92, 0.18));
    float latitude = abs(dot(direction, band_normal));
    float band = exp(-latitude * latitude * 42.0);
    if (component == 0) light = sample_universe(origin, direction, footprint);
    if (component == 1) light = vec3(0.00025, 0.00035, 0.00065);
    if (component == 2) light = vec3(0.012, 0.010, 0.014) * band * noise(direction * 12.0) * noise(direction * 36.0);
    if (component == 3) light = stars(direction, footprint, 74.0, star_seed);
    if (component == 4) light = stars(direction, footprint, 145.0, star_seed ^ 0x51ed270bu) * (0.16 + 0.24 * band);
    if (component == 5) {
        light = galaxy(direction, normalize(vec3(-0.24, 0.15, -1.0)), 0.022, 0.53, vec3(0.83, 0.77, 1.0))
              + galaxy(direction, normalize(vec3(0.47, -0.21, -1.0)), 0.012, 0.33, vec3(1.0, 0.72, 0.51))
              + galaxy(direction, normalize(vec3(0.5, 0.35, 1.0)), 0.018, 0.65, vec3(0.64, 0.80, 1.0));
    }
    if (component == 6) {
        light = dust_cloud(origin, direction, vec3(7.0, -3.0, -15.0), 6.0, vec3(0.012, 0.008, 0.006))
              + dust_cloud(origin, direction, vec3(-9.0, -4.0, -25.0), 11.0, vec3(0.007, 0.008, 0.015))
              + dust_cloud(origin, direction, vec3(-6.0, 2.0, 14.0), 6.0, vec3(0.011, 0.006, 0.008));
    }
    if (component == 7) light = vec3(band);
    fragment_color = vec4(light, 1.0);
}
"""
COMPONENTS = {0: "all", 1: "floor", 2: "band", 3: "stars1", 4: "stars2", 5: "galaxies", 6: "dust", 7: "band-factor"}


class SkyRenderer:
    """The production universe.glsl in isolation, equirectangular, float32 output."""

    def __init__(self, width, height):
        import moderngl
        self.ctx = moderngl.create_standalone_context(require=330)
        self.renderer = self.ctx.info["GL_RENDERER"]
        src = (ROOT / "cosmic_engine/shaders/universe.glsl").read_text()
        self.prog = self.ctx.program(
            vertex_shader="#version 330\nin vec2 p; void main(){ gl_Position = vec4(p, 0.0, 1.0); }",
            fragment_shader="#version 330\n" + src + GPU_MAIN)
        vbo = self.ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], "f4").tobytes())
        self.vao = self.ctx.simple_vertex_array(self.prog, vbo, "p")
        self.size = (width, height)
        self.tex = self.ctx.texture(self.size, 4, dtype="f4")
        self.fbo = self.ctx.framebuffer([self.tex])
        for k, v in dict(resolution=self.size, equirectangular=True, camera_right=(1.0, 0.0, 0.0), camera_up=(0.0, 1.0, 0.0),
                         camera_forward=(0.0, 0.0, -1.0), star_seed=SEED, pixel_offset=(0.0, 0.0)).items():
            if k in self.prog:
                self.prog[k].value = v

    def render(self, component, origin=(0.0, 0.0, 0.0), forward=(0.0, 0.0, -1.0), right=(1.0, 0.0, 0.0)):
        self.prog["component"].value = component
        if "camera_position" in self.prog:
            self.prog["camera_position"].value = origin
        self.prog["camera_forward"].value = forward
        self.prog["camera_right"].value = right
        self.fbo.use()
        self.vao.render()
        data = np.frombuffer(self.fbo.read(components=4, dtype="f4"), np.float32).reshape(self.size[1], self.size[0], 4)
        return data[::-1, :, :3].copy()

    def close(self):
        self.ctx.release()


def tonemap(light, exposure):
    x = np.maximum(light * exposure, 0)
    return (np.clip((x / (1 + x)) ** (1 / 2.2), 0, 1) * 255).astype(np.uint8)


def gpu():
    from PIL import Image
    OUT.mkdir(parents=True, exist_ok=True)
    w, h = 4096, 2048
    sky = SkyRenderer(w, h)
    stats = {"renderer": sky.renderer, "size": [w, h], "components": {}}
    lat = (0.5 - (np.arange(h) + 0.5) / h) * np.pi
    sa = (np.cos(lat) * (2 * np.pi / w) * (np.pi / h))[:, None]          # pixel solid angle
    try:
        for c, name in COMPONENTS.items():
            light = sky.render(c)
            total = (light * sa[:, :, None]).sum((0, 1)) / (4 * np.pi)       # mean radiance over the sphere
            stats["components"][name] = dict(mean_radiance=total.tolist(), max=float(light.max()),
                                             finite=bool(np.isfinite(light).all()))
            exposure = 1.0 if name in ("all", "stars1", "stars2") else (1.0 / max(1e-9, float(np.percentile(light.max(-1), 99.5))))
            Image.fromarray(tonemap(light, exposure if name != "band-factor" else 1.0)).resize((2048, 1024), Image.LANCZOS).save(OUT / f"s0-{name}.png")
            print(name, stats["components"][name], flush=True)
        # Dust seen from the infall's observer positions (origin = centre + (0, 0, 0.8 r), centre (0, 0, -24)).
        dust = {}
        for r in (30.0, 14.0, 5.0, 2.0, 0.75):
            origin = (0.0, 0.0, -24.0 + 0.8 * r)
            light = sky.render(6, origin)
            dust[str(r)] = dict(origin=origin, mean_radiance=((light * sa[:, :, None]).sum((0, 1)) / (4 * np.pi)).tolist(),
                                max=float(light.max()))
            Image.fromarray(tonemap(light, 1.0 / 0.006)).resize((1024, 512), Image.LANCZOS).save(OUT / f"s0-dust-r{r:g}.png")
        stats["dust_along_film"] = dust
        # Orientation independence: the same direction field seen with the camera yawed 90 degrees.
        a = sky.render(0)
        b = sky.render(0, forward=(1.0, 0.0, 0.0), right=(0.0, 0.0, 1.0))
        stats["yaw_90_roll_check_max_diff"] = float(np.abs(np.roll(a, -w // 4, axis=1) - b).max())  # b(x) = a(x + 90 deg)
    finally:
        sky.close()
    (OUT / "audit-gpu.json").write_text(json.dumps(stats, indent=1))


if __name__ == "__main__":
    parts = sys.argv[1:] or ["cpu", "gpu"]
    if "cpu" in parts:
        cpu()
    if "gpu" in parts:
        gpu()
