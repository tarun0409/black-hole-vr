"""DISK-01/08 experiment C1: candidate O's components, exposed separately.

The O-fast library is evaluated with a diagnostic main that returns, per point,
exactly the intermediate quantities of f2_value for O:
  coarse      F2's two largest scales (2.2 and 0.83 r_g)
  level0      meso filament sum (raw)
  nested      fine filament sum times the nesting factor (raw)
  modulation  parent coupling exp(0.7 z - 0.245), z = coarse / 0.2045
  cavity      the cavity term subtracted where the parents are low
  |D|         the displacement magnitude (r_g)
  total       the pre-saturation total, and the final tracer
Statistics are over the annulus at 2048² (texel 0.018 r_g) at three times; maps
use exact patches. Interpretation (density, temperature, dissipation, artistic)
is in docs/DISK-01-08.md.

Run from the project venv: python tools/flow08_components.py
"""

import json
from pathlib import Path
import sys

import moderngl
import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TOOLS))
from flow07_morph import VERTEX, SHADERS  # noqa: E402
from flow08_profile import context  # noqa: E402
from cosmic_engine.flow import FlowField, FlowSettings, flow_defines, flow_sources  # noqa: E402

OUT = ROOT / "renders/refinements/DISK-01/08/components"

MAIN = """
uniform float flow_side;
uniform float flow_extent;
uniform float flow_margin;
uniform vec2 patch_center;
uniform float patch_size;      // > 0: an exact patch centred on patch_center; 0: the texture grid
layout(location = 1) out vec4 component_b;

void main() {
    vec2 uv = gl_FragCoord.xy / flow_side;
    vec2 p = patch_size > 0.0 ? patch_center + (uv - 0.5) * patch_size : (uv - 0.5) * flow_extent;
    float r0 = length(p);
    fragment_color = vec4(0.0);
    component_b = vec4(0.0);
    if (!(r0 > flow_radii.x - flow_margin && r0 < flow_radii.y + flow_margin)) return;
    float r = max(length(p), 1e-4);
    float coarse = 0.0;
    for (int i = 0; i < 2; ++i) {
        float lifetime = flow_f2_lifetime * pow(f2_frequency[0] / f2_frequency[i], 2.0 / 3.0);
        coarse += f2_weight[i] * f2_component(p, r, lifetime, f2_frequency[i], float(i + 1));
    }
    vec2 d = morph_displacement(p, r);
    vec2 q = p + d;
    float level0 = morph_layer(q, 0);
    float nested = morph_nested(q, level0);
    float z = coarse / 0.2045;
    float modulation = exp(morph_mix.z * z - 0.5 * morph_mix.z * morph_mix.z);
    float cavity = morph_nest.z * smoothstep(0.8, 1.8, -coarse / 0.2045);
    float total = coarse + modulation * (morph_mix.x * level0 + morph_mix.y * nested) - cavity - morph_offset;
    float tracer = 0.5 + 0.495 * tanh(flow_f2_gain * total / 0.495);
    fragment_color = vec4(coarse, level0, nested, modulation);
    component_b = vec4(cavity, length(d), total, tracer);
}
"""
NAMES = ("coarse", "level0", "nested", "modulation", "cavity", "displacement", "total", "tracer")


class Components:
    def __init__(self, ctx, field, side):
        self.ctx, self.field, self.side = ctx, field, side
        lib = "#version 330 core\n" + "".join(f"#define {d}\n" for d in flow_defines(field.settings)) + "\n".join(
            SHADERS.joinpath(name).read_text(encoding="utf-8") for name in flow_sources(field.settings))
        self.program = ctx.program(vertex_shader=VERTEX, fragment_shader=lib + MAIN)
        for name in self.program:
            uniform = field.program.get(name, None)
            if isinstance(uniform, moderngl.Uniform) and name != "flow_time":
                self.program[name].value = uniform.value
        self.program["flow_side"].value = float(side)
        self.quad = ctx.vertex_array(self.program, [])
        self.textures = [ctx.texture((side, side), 4, dtype="f4") for _ in range(2)]
        self.framebuffer = ctx.framebuffer(color_attachments=self.textures)

    def evaluate(self, time, center=(0.0, 0.0), size=0.0):
        self.field.prepared = None
        self.field.prepare(time)
        self.field._bind_index()
        for name, value in (("flow_time", time), ("patch_center", tuple(center)), ("patch_size", size)):
            self.program[name].value = value
        self.framebuffer.use()
        self.quad.render(vertices=3)
        a, b = (np.frombuffer(t.read(alignment=1), np.float32).reshape(self.side, self.side, 4) for t in self.textures)
        return {name: (a if i < 4 else b)[..., i % 4] for i, name in enumerate(NAMES)}


def moments(values):
    m, s = float(values.mean()), float(values.std())
    centred = (values - m) / max(s, 1e-12)
    return {"mean": m, "sd": s, "skewness": float((centred ** 3).mean()), "kurtosis": float((centred ** 4).mean()),
            "p1": float(np.percentile(values, 1)), "p50": float(np.percentile(values, 50)),
            "p99": float(np.percentile(values, 99))}


def top_share(values, fraction=0.1):
    """Share of the summed (non-negative) quantity carried by the top fraction of texels."""
    flat = np.sort(np.maximum(values, 0.0).ravel())[::-1]
    return float(flat[:int(len(flat) * fraction)].sum() / max(flat.sum(), 1e-30))


def volume_for_half(values):
    flat = np.sort(np.maximum(values, 0.0).ravel())[::-1]
    cumulative = np.cumsum(flat) / max(flat.sum(), 1e-30)
    return float(np.searchsorted(cumulative, 0.5) / len(flat))


def statistics(side=2048, times=(48.0, 120.0, 240.0), seed=42):
    ctx = context()
    field = FlowField(ctx, VERTEX, FlowSettings(field="O-fast", size=side, seed=seed), 6.0, 18.0)
    comp = Components(ctx, field, side)
    centres = (np.arange(side) + 0.5) / side - 0.5
    radius = np.hypot(centres[None, :], centres[:, None]) * field.extent
    annulus = (radius > 6.0) & (radius < 18.0)
    mix = field.morph["mix"]
    pooled = {name: [] for name in NAMES}
    for time in times:
        values = comp.evaluate(time)
        for name in NAMES:
            pooled[name].append(values[name][annulus])
    data = {name: np.concatenate(v) for name, v in pooled.items()}
    # Contributions to the pre-saturation total, as added in f2_value.
    parts = {"coarse": data["coarse"], "meso": data["modulation"] * mix[0] * data["level0"],
             "fine": data["modulation"] * mix[1] * data["nested"], "cavity": -data["cavity"]}
    total_var = float(data["total"].var())
    names = list(parts)
    matrix = np.corrcoef(np.stack([parts[n] for n in names]))
    result = {
        "side": side, "times": times, "seed": seed, "mix": mix, "gain": field.gain,
        "moments": {name: moments(values) for name, values in data.items()},
        "contribution_moments": {name: moments(values) for name, values in parts.items()},
        "variance_share_of_total": {name: float(np.cov(parts[name], data["total"])[0, 1] / total_var) for name in names},
        "correlation": {f"{a}~{b}": float(matrix[i, j]) for i, a in enumerate(names) for j, b in enumerate(names) if j > i},
        "intermittency": {name: {"top10_share": top_share(parts[name]), "volume_for_half": volume_for_half(parts[name])}
                          for name in ("meso", "fine")},
        "fine_vs_coarse_quartiles": {},
        "saturated_fraction": float((np.abs(data["tracer"] - 0.5) > 0.45).mean()),
    }
    quartiles = np.percentile(data["coarse"], [25, 50, 75])
    bins = np.digitize(data["coarse"], quartiles)
    for q in range(4):
        sel = bins == q
        result["fine_vs_coarse_quartiles"][f"q{q + 1}"] = {"fine_mean": float(parts["fine"][sel].mean()),
                                                            "meso_mean": float(parts["meso"][sel].mean())}
    print(json.dumps({k: result[k] for k in ("variance_share_of_total", "correlation", "intermittency",
                                             "fine_vs_coarse_quartiles", "saturated_fraction")}, indent=1))
    maps(comp, field)
    ctx.release()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "components.json").write_text(json.dumps(result, indent=1), encoding="utf-8")


def to_image(values, lo, hi):
    return Image.fromarray((np.clip((values - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8).T[::-1])


def maps(comp, field, time=48.0, center=(10.0, 0.0), size=3.0):
    """A 3 r_g exact patch at r = 10: each component, with fixed per-component ranges."""
    values = comp.evaluate(time, center, size)
    mix = field.morph["mix"]
    panels = [("coarse F2", values["coarse"], -0.5, 0.5),
              ("meso x coupling", values["modulation"] * mix[0] * values["level0"], 0, 1.2),
              ("fine (nested) x coupling", values["modulation"] * mix[1] * values["nested"], 0, 1.2),
              ("coupling", values["modulation"], 0, 3),
              ("cavity", values["cavity"], 0, 0.3),
              ("|displacement| r_g", values["displacement"], 0, 0.2),
              ("pre-saturation total", values["total"], -0.6, 1.2),
              ("tracer", values["tracer"], 0, 1)]
    from PIL import ImageDraw
    tile = 360
    sheet = Image.new("L", (4 * tile, 2 * (tile + 24)), 0)
    draw = ImageDraw.Draw(sheet)
    for i, (label, data, lo, hi) in enumerate(panels):
        x, y = (i % 4) * tile, (i // 4) * (tile + 24)
        sheet.paste(to_image(data, lo, hi).resize((tile, tile), Image.LANCZOS), (x, y + 24))
        draw.text((x + 6, y + 6), f"{label} [{lo}, {hi}]", fill=255)
    OUT.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT / "components-r10-t48.png")


if __name__ == "__main__":
    statistics()
