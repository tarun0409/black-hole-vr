"""DISK-01/08 track A: equivalence of the optimized O evaluators with the reference.

Every comparison renders the generator programs into float32 targets (the values
before the R16F production texture) and also compares the R16F textures. The
reference O is generated in synchronized bands (watchdog-safe).

Stages:
  fields   O-fast and O-records against O: seeds 42, 137, 917; 2048² and 4096²;
           t = 0, 48, 120, 240, 299.5 s.
  wide     the widest-search reference (5 rows, 9 cells each side at both levels):
           the reference and the indexed evaluator with that window must agree, and
           O's own window is compared with it (its truncation, as in iteration 07).
  renewal  a debug build counts texels where a visited record's generation differs
           from the texel's own renewal arithmetic (the only inexact path).
  replay   out-of-order times and independent instances reproduce the same bits.

Run from the project venv: python tools/flow08_equivalence.py fields|wide|renewal|replay|all
"""

import argparse
import json
from pathlib import Path
import sys

import moderngl
import numpy as np

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TOOLS))
from flow07_morph import VERTEX, SHADERS  # noqa: E402
from flow08_profile import context  # noqa: E402
from cosmic_engine.flow import FlowField, FlowSettings, flow_defines, flow_sources  # noqa: E402

OUT = ROOT / "renders/refinements/DISK-01/08/equivalence"
SEEDS = (42, 137, 917)
TIMES = (0.0, 48.0, 120.0, 240.0, 299.5)
WIDE = (("search", 0, 0, 5), ("search", 0, 1, 9), ("search", 1, 0, 5), ("search", 1, 1, 9))


class Float32Target:
    """Renders a field's generator program into a float32 texture of the field's size."""

    def __init__(self, ctx, side):
        self.ctx, self.side = ctx, side
        self.texture = ctx.texture((side, side), 1, dtype="f4")
        self.framebuffer = ctx.framebuffer(color_attachments=[self.texture])

    def render(self, field, time, program=None, bands=1):
        program = program or field.program
        field.prepare(time)
        if field.index is not None:
            field._bind_index()
        program["flow_time"].value = float(time)
        quad = self.ctx.vertex_array(program, [])
        self.framebuffer.use()
        for band in range(bands):
            y0, y1 = band * self.side // bands, (band + 1) * self.side // bands
            self.framebuffer.viewport = (0, y0, self.side, y1 - y0)
            quad.render(mode=moderngl.TRIANGLES, vertices=3)
            self.ctx.finish()
        self.framebuffer.viewport = (0, 0, self.side, self.side)
        quad.release()
        return np.frombuffer(self.texture.read(alignment=1), np.float32).reshape(self.side, self.side).copy()

    def release(self):
        self.framebuffer.release()
        self.texture.release()


def compare(reference, candidate, extent):
    ref_bits, cand_bits = reference.view(np.uint32), candidate.view(np.uint32)
    differ = ref_bits != cand_bits
    difference = np.abs(reference.astype(np.float64) - candidate.astype(np.float64))
    result = {"identical_bits": bool(not differ.any()), "texels_differing": int(differ.sum()),
              "max_abs_difference": float(difference.max()),
              "p99_9_abs_difference": float(np.percentile(difference, 99.9))}
    if differ.any():
        iy, ix = np.unravel_index(np.argmax(difference), difference.shape)
        side = reference.shape[0]
        point = ((np.array([ix, iy]) + 0.5) / side - 0.5) * extent
        result["worst"] = {"x": float(point[0]), "y": float(point[1]), "r": float(np.hypot(*point)),
                           "reference": float(reference[iy, ix]), "candidate": float(candidate[iy, ix])}
    return result


def bands_for(side):
    return 8 if side >= 4096 else 2


def fields(sizes=(2048, 4096)):
    ctx = context()
    results = {"renderer": ctx.info["GL_RENDERER"], "cases": {}}
    for side in sizes:
        target = Float32Target(ctx, side)
        for seed in SEEDS:
            built = {name: FlowField(ctx, VERTEX, FlowSettings(field=name, size=side, seed=seed), 6.0, 18.0)
                     for name in ("O", "O-fast") + (("O-records",) if side == 2048 and seed == 42 else ())}
            reference = built["O"]
            calibration = {name: {"gain": field.gain, "offset": field.morph["offset"], "mix": field.morph["mix"],
                                  "nest": field.morph["nest"]} for name, field in built.items()}
            for time in TIMES:
                ref32 = target.render(reference, time, bands=bands_for(side))
                reference.update(time, force=True, tiles=bands_for(side))
                ref16 = reference.texture.read(alignment=1)
                for name, field in built.items():
                    if name == "O":
                        continue
                    key = f"{name}@{side}/seed{seed}/t{time}"
                    cand32 = target.render(field, time)
                    field.update(time, force=True)
                    entry = compare(ref32, cand32, reference.extent)
                    entry["r16f_identical"] = field.texture.read(alignment=1) == ref16
                    entry["calibration_identical"] = calibration[name] == calibration["O"]
                    results["cases"][key] = entry
                    print(key, entry["identical_bits"], entry["r16f_identical"], entry["max_abs_difference"], flush=True)
            for field in built.values():
                field.release()
        target.release()
    results["all_identical"] = all(c["identical_bits"] and c["r16f_identical"] and c["calibration_identical"]
                                   for c in results["cases"].values())
    ctx.release()
    return results


def copy_uniforms(source, program, skip=("flow_time",)):
    for name in program:
        uniform = source.get(name, None)
        if isinstance(uniform, moderngl.Uniform) and name not in skip:
            program[name].value = uniform.value


def wide(side=2048, seeds=(42, 137), times=(48.0, 120.0, 299.5)):
    """Widest-search reference and the indexed evaluator with the same window, plus O's truncation."""
    ctx = context()
    target = Float32Target(ctx, side)
    results = {"window": "5 rows and 9 cells each side, both levels", "cases": {}}
    for seed in seeds:
        o = FlowField(ctx, VERTEX, FlowSettings(field="O", size=side, seed=seed), 6.0, 18.0)
        o_wide = FlowField(ctx, VERTEX, FlowSettings(field="O", size=side, seed=seed, morph=WIDE), 6.0, 18.0)
        fast_wide = FlowField(ctx, VERTEX, FlowSettings(field="O-fast", size=side, seed=seed, morph=WIDE), 6.0, 18.0)
        # Same calibration as O everywhere: only the search window differs.
        for program in (o_wide.program, fast_wide.program, *fast_wide.aux):
            copy_uniforms(o.program, program, skip=("flow_time", "morph_search"))
        fast_wide.prepared = None
        for time in times:
            reference = target.render(o, time, bands=4)
            widest = target.render(o_wide, time, bands=8)
            indexed = target.render(fast_wide, time)
            key = f"seed{seed}/t{time}"
            results["cases"][key] = {"indexed_vs_widest_reference": compare(widest, indexed, o.extent),
                                     "O_window_vs_widest (iteration 07 truncation)": compare(widest, reference, o.extent)}
            print(key, results["cases"][key]["indexed_vs_widest_reference"]["identical_bits"],
                  results["cases"][key]["O_window_vs_widest (iteration 07 truncation)"]["max_abs_difference"], flush=True)
        for field in (o, o_wide, fast_wide):
            field.release()
    target.release()
    ctx.release()
    return results


def renewal(side=2048, times=TIMES):
    """Count texels where a visited record belongs to another generation than the texel computes."""
    ctx = context()
    results = {}
    for seed in SEEDS:
        field = FlowField(ctx, VERTEX, FlowSettings(field="O-fast", size=side, seed=seed), 6.0, 18.0)
        names = flow_sources(field.settings, "flow_generate.frag")
        source = "#version 330 core\n" + "".join(f"#define {d}\n" for d in flow_defines(field.settings)) + "\n".join(
            SHADERS.joinpath(name).read_text(encoding="utf-8") for name in names)
        edits = (("                if (g != rd.y) continue;", "                if (g != rd.y) { m_mismatch = true; continue; }"),
                 ("int m_record_row(int level, int j) {", "bool m_mismatch = false;" + chr(10) + "int m_record_row(int level, int j) {"),
                 ("        value = flow_value(p);", "        value = flow_value(p);" + chr(10) + "        if (m_mismatch) value = -1.0;"))
        for old_text, new_text in edits:
            assert source.count(old_text) == 1, old_text[:50]
            source = source.replace(old_text, new_text)
        program = ctx.program(vertex_shader=VERTEX, fragment_shader=source)
        copy_uniforms(field.program, program)
        target = Float32Target(ctx, side)
        counts = {}
        for time in times:
            values = target.render(field, time, program=program)
            counts[str(time)] = int((values < 0.0).sum())
        results[f"seed{seed}"] = counts
        print(seed, counts, flush=True)
        target.release()
        program.release()
        field.release()
    ctx.release()
    return {"texels_with_generation_mismatch": results,
            "note": "A mismatch marks the texel -1; none means the inexact (skipping) path never ran."}


def replay(side=2048):
    ctx = context()
    target = Float32Target(ctx, side)
    first = FlowField(ctx, VERTEX, FlowSettings(field="O-fast", size=side, seed=917), 6.0, 18.0)
    order = (120.0, 48.0, 299.5, 120.0, 48.0)
    values = [target.render(first, time) for time in order]
    second = FlowField(ctx, VERTEX, FlowSettings(field="O-fast", size=side, seed=917), 6.0, 18.0)
    again = target.render(second, 48.0)
    result = {"order": order,
              "same_time_repeats_identical": bool(np.array_equal(values[0].view(np.uint32), values[3].view(np.uint32))
                                                   and np.array_equal(values[1].view(np.uint32), values[4].view(np.uint32))),
              "independent_instance_identical": bool(np.array_equal(values[1].view(np.uint32), again.view(np.uint32)))}
    print(result)
    for field in (first, second):
        field.release()
    target.release()
    ctx.release()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("fields", "wide", "renewal", "replay", "all"))
    stage = parser.parse_args().stage
    OUT.mkdir(parents=True, exist_ok=True)
    for name, function in (("replay", replay), ("renewal", renewal), ("wide", wide), ("fields", fields)):
        if stage in (name, "all"):
            (OUT / f"{name}.json").write_text(json.dumps(function(), indent=1, default=str), encoding="utf-8")
