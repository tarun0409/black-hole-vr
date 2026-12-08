"""LENS-01/03 section 16: audit of the unresolved point-star approximation (lens_star_layer).

The LENS-01/02 point-star layers sum the stars of the cells met along the kernel's major axis, replace the
part of the kernel beyond that walk by the layer's mean radiance, and blend to the mean alone once the
kernel outgrows the walk. The means are constants measured for star seed 42. Checks, on the RTX 3050
(standalone context, the shader's own functions at explicit source directions, no lensing):
  seeds        each layer's mean radiance over the sphere for 16 seeds (4 x 1024^2 random directions
               each, four independent batches for the sampling error), against the seed-42 constants
  bias         the mean over random directions of the full layer evaluation (walk, remainder, blend)
               against the constant, for kernels from 0.01 to 64 cells and stretch 1, 8 and 64
  traversal    the walk's own sum (remainder off) against a brute-force sum over every cell within
               four cells of the sample, for kernels small enough to fit that block
Run from the project venv: python tools/lens03_stars.py
"""
import json
import sys

import numpy as np

from lens02_gpu import ROOT, Context, read
from lens02_tables import sphere

sys.path.insert(0, str(ROOT))
from cosmic_engine.lens import tables  # noqa: E402

OUT = ROOT / "renders/refinements/LENS-01/03/stars"
SCALES = (74.0, 145.0)
SEED2 = 0x51ED270B

MAIN = """
uniform sampler2D dirs;
uniform float pixel;          // footprint (radians)
uniform vec2 kernel_stretch;
uniform float layer_scale;
uniform uint layer_seed;
uniform vec3 layer_mean;
uniform int audit_mode;       // 0 the layer as rendered; 1 the walk alone (no remainder or blend); 2 brute force
vec3 brute(vec3 source, vec3 axis_e, vec3 axis_n, vec2 stretch, float pixel_size, float scale, uint seed) {
    vec3 point = source * scale;
    ivec3 c0 = ivec3(floor(point));
    vec3 total = vec3(0.0);
    for (int x = -4; x <= 4; ++x)
        for (int y = -4; y <= 4; ++y)
            for (int z = -4; z <= 4; ++z)
                total += lens_cell_star(c0 + ivec3(x, y, z), seed, point, axis_e, axis_n, stretch, pixel_size * scale);
    return total;
}
void main() {
    vec3 d = normalize(texelFetch(dirs, ivec2(gl_FragCoord.xy), 0).xyz);
    vec3 e = normalize(cross(abs(d.z) < 0.9 ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0), d));
    vec3 n = cross(d, e);
    vec3 value;
    if (audit_mode == 2) value = brute(d, e, n, kernel_stretch, pixel, layer_scale, layer_seed);
    else value = lens_star_layer(d, e, n, kernel_stretch, pixel, layer_scale, layer_seed, audit_mode == 1 ? vec3(0.0) : layer_mean);
    fragment_color = vec4(value, 1.0);
}
"""


def source(walk_only=False, strip=False):
    head = "#version 330 core\n#define LENS_SENSITIVITY\n#define LENS_FOOTPRINT\n#define LENS_STARS 1\n#define LENS_DIFFUSE 1\n#define LENS_NONLINEAR 1\n"
    if strip:
        head += "#define LENS_STAR_STRIP" + chr(10)
    text = read("lens_footprint.glsl")
    if walk_only:
        # The walk alone: no blend to the mean, whatever the kernel size.
        text = text.replace("float walk_weight = 1.0 - smoothstep(0.5 * limit, limit, reach);", "float walk_weight = 1.0;")
    return head + "\n".join([read("universe.glsl"), read("schwarzschild.glsl"), text]) + MAIN


def evaluate(gpu, dirs, pixel, stretch, layer, seed, mode, mean=(0.0, 0.0, 0.0), walk_only=False, strip=False):
    uniforms = dict(pixel=pixel, kernel_stretch=stretch, layer_scale=SCALES[layer], layer_seed=seed if layer == 0 else seed ^ SEED2,
                    layer_mean=tuple(mean), audit_mode=mode)
    padded = np.concatenate([dirs, np.zeros(dirs.shape[:2] + (1,))], -1)
    (value,), _ = gpu.draw(("stars", walk_only, strip), source(walk_only, strip), dict(dirs=padded), uniforms, 1)
    return value[..., :3]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    means = tables()["star_mean"]
    constant = [np.array(means["lens_star_mean1"]), np.array(means["lens_star_mean2"])]
    gpu = Context()
    result = {"renderer": gpu.renderer, "constants_seed_42": [c.tolist() for c in constant]}
    luma = np.array([0.2126, 0.7152, 0.0722])
    try:
        batches = [sphere(1024, 100 + b) for b in range(4)]
        # 1. Seeds.
        seeds = {}
        for seed in list(range(16)) + [42]:
            entry = {}
            for layer in (0, 1):
                values = [evaluate(gpu, dirs, 1e-6, (1.0, 1.0), layer, seed, 0, constant[layer]).reshape(-1, 3).mean(0) for dirs in batches]
                lum = np.array(values) @ luma
                entry[f"layer {layer + 1}"] = {"mean_over_constant": float(lum.mean() / (constant[layer] @ luma)),
                                               "batch_standard_error": float(lum.std(ddof=1) / 2 / (constant[layer] @ luma))}
            seeds[str(seed)] = entry
            print("seed", seed, {k: round(v["mean_over_constant"], 4) for k, v in entry.items()}, flush=True)
        ratios = np.array([[v[f"layer {k}"]["mean_over_constant"] for k in (1, 2)] for s, v in seeds.items() if s != "42"])
        result["seeds"] = seeds
        result["seed_spread"] = {"layer 1": [float(ratios[:, 0].min()), float(ratios[:, 0].max()), float(ratios[:, 0].std())],
                                 "layer 2": [float(ratios[:, 1].min()), float(ratios[:, 1].max()), float(ratios[:, 1].std())]}
        # 2. Bias across kernel sizes (seed 42): the rendered layer's mean over directions.
        bias = {}
        for stretch in ((1.0, 1.0), (8.0, 1.0), (64.0, 1.0)):
            for cells in (0.01, 0.1, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 64.0):
                row = {}
                for layer in (0, 1):
                    pixel = cells / SCALES[layer]
                    values = [evaluate(gpu, dirs, pixel, stretch, layer, 42, 0, constant[layer]).reshape(-1, 3) @ luma for dirs in batches[:2]]
                    m = np.array([v.mean() for v in values])
                    row[f"layer {layer + 1}"] = [float(m.mean() / (constant[layer] @ luma) - 1), float(abs(m[0] - m[1]) / 2 / (constant[layer] @ luma))]
                bias[f"stretch {stretch[0]:g} cells {cells:g}"] = row
                print("bias", stretch, cells, {k: [round(x, 4) for x in v] for k, v in row.items()}, flush=True)
        result["bias_vs_kernel"] = bias
        # 3. Traversal: the walk against brute force over a 9^3 block (kernels within the block).
        dirs = sphere(512, 7)
        traversal = {}
        for stretch in ((1.0, 1.0), (4.0, 1.0)):
            for cells in (0.05, 0.2, 0.5):
                row = {}
                for layer in (0, 1):
                    pixel = cells / SCALES[layer]
                    walk = evaluate(gpu, dirs, pixel, stretch, layer, 42, 1, walk_only=True) @ luma
                    full = evaluate(gpu, dirs, pixel, stretch, layer, 42, 2) @ luma
                    significant = full > 1e-3 * full.max()
                    rel = np.abs(walk - full)[significant] / full[significant]
                    row[f"layer {layer + 1}"] = {"sum_ratio": float(walk.sum() / full.sum()),
                                                 "rel_error_p50_p99_max": [float(x) for x in np.percentile(rel, (50, 99, 100))],
                                                 "directions_compared": int(significant.sum())}
                traversal[f"stretch {stretch[0]:g} cells {cells:g}"] = row
                print("traversal", stretch, cells, {k: round(v["sum_ratio"], 5) for k, v in row.items()}, flush=True)
        result["traversal"] = traversal
    finally:
        gpu.close()
    (OUT / "stars.json").write_text(json.dumps(result, indent=1))


def strip_bias():
    """The rendered layer's mean over random directions, accepted remainder against LENS_STAR_STRIP,
    including kernels wide in both directions (stretch 4 x 4, 8 x 8)."""
    path = OUT / "stars.json"
    result = json.loads(path.read_text())
    means = tables()["star_mean"]
    constant = [np.array(means["lens_star_mean1"]), np.array(means["lens_star_mean2"])]
    luma = np.array([0.2126, 0.7152, 0.0722])
    gpu = Context()
    batches = [sphere(1024, 100 + b) for b in range(2)]
    out = {}
    try:
        for stretch in ((1.0, 1.0), (4.0, 4.0), (8.0, 8.0), (8.0, 1.0)):
            for cells in (0.05, 0.2, 0.5, 1.0, 2.0, 4.0, 8.0):
                row = {}
                for strip in (False, True):
                    for layer in (0, 1):
                        pixel = cells / SCALES[layer]
                        m = np.array([(evaluate(gpu, dirs, pixel, stretch, layer, 42, 0, constant[layer], strip=strip).reshape(-1, 3) @ luma).mean()
                                      for dirs in batches])
                        row[f"{'strip' if strip else 'accepted'} layer {layer + 1}"] = [float(m.mean() / (constant[layer] @ luma) - 1),
                                                                                       float(abs(m[0] - m[1]) / 2 / (constant[layer] @ luma))]
                out[f"stretch {stretch[0]:g}x{stretch[1]:g} cells {cells:g}"] = row
                print("strip", stretch, cells, {k: round(v[0] * 100, 2) for k, v in row.items()}, flush=True)
    finally:
        gpu.close()
    result["bias_accepted_vs_strip"] = out
    path.write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    strip_bias() if sys.argv[1:] == ["strip"] else main()
