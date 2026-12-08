"""DISK-01/08 track A: a measured profile of candidate O's field generation.

The reference shaders are never edited. Each profiling variant is built from the
exact O generator source with textual insertions (stage cut-offs, counters or
removed parts), compiled separately and timed on the RTX 3050 with GL_TIME_ELAPSED,
synchronizing after every sample. Candidate counts per stage come from a counting
build of the same loop. Static instruction mixes come from the NVIDIA program
binary, which embeds the driver's intermediate assembly (NVfp5.0). Hardware
register allocation, and therefore occupancy, is not exposed by the GL driver.

Run from the project venv: python tools/flow08_profile.py timing|counts|static|all
"""

import argparse
import ctypes
from collections import Counter
import json
from pathlib import Path
import re
from statistics import median
import sys

import moderngl
import numpy as np

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TOOLS))
from flow07_morph import VERTEX, SHADERS  # noqa: E402
from cosmic_engine.flow import FlowField, FlowSettings, flow_defines, flow_sources  # noqa: E402

OUT = ROOT / "renders/refinements/DISK-01/08/profile"
TIME = 48.0  # the film's 14 r_g pose is at about 48 disk seconds

# Insertion points in the unmodified reference sources (each must occur exactly once).
A_HASH = "                // Each slot renews on its own schedule, so populations never reset together."
A_SPAWN = "                float age = a * life;"
A_TILT = "                float tilt = shape.z + shape.w * (2.0 * m_rand(hg, 7u) - 1.0);"
A_WIDTH = "                // Width and brightness vary along the filament (finite knots, not uniform strands)."
A_ADD = "                total += amplitude * envelope * taper * profile;"
A_SLOT = "                if (float(s) >= rows.z) break;"
A_LAYER_END = "    return total;\n}\n\n// Weak coherent displacement"
A_FINE = "    vec2 q = p + morph_displacement(p, r);\n    float level0 = morph_layer(q, 0);\n    float layer = morph_mix.x * level0 + morph_mix.y * morph_nested(q, level0);"
A_ENVELOPE = ("    float envelope = exp(flow_f2_intermittency * f2_component(p, r, 2.0 * flow_f2_lifetime, 0.30, 9.0) / 0.12\n"
              "                         - 0.5 * flow_f2_intermittency * flow_f2_intermittency);")
A_RAW = "    if (morph_raw >= 2) return morph_raw_value(p, r);"
A_TOTAL0 = "    float total = 0.0;\n    int row_search"
A_GENERATE = "        value = flow_value(p);"

PROFILE_HEADER = """
#ifndef PROF_STOP
#define PROF_STOP 0
#endif
#ifndef PROF_LEVELS
#define PROF_LEVELS 3
#endif
uniform int prof_counter;
uniform int prof_level;
"""

STAGES = {
    1: (A_HASH, "#if PROF_STOP == 1\n                total += 1e-30 * float(h & 1u); continue;\n#endif\n"),
    2: (A_SPAWN, "#if PROF_STOP == 2\n                total += 1e-30 * (a + float(hg & 1u)); continue;\n#endif\n"),
    3: (A_TILT, "#if PROF_STOP == 3\n                total += 1e-30 * (dx + dy); continue;\n#endif\n"),
    4: (A_WIDTH, "#if PROF_STOP == 4\n                total += 1e-30 * sa; continue;\n#endif\n"),
}
FINE_SWITCH = """    vec2 q = p;
#ifndef PROF_NO_DISPLACEMENT
    q += morph_displacement(p, r);
#endif
#if (PROF_LEVELS & 1) != 0
    float level0 = morph_layer(q, 0);
#else
    float level0 = morph_nest.y;
#endif
#if (PROF_LEVELS & 2) != 0
    float layer = morph_mix.x * level0 + morph_mix.y * morph_nested(q, level0);
#else
    float layer = morph_mix.x * level0;
#endif"""
ENVELOPE_SWITCH = "#ifdef PROF_NO_ENVELOPE\n    float envelope = 1.0;\n#else\n" + A_ENVELOPE + "\n#endif"
COUNTERS = {
    A_TOTAL0: "    float total = 0.0;\n    float c_search = 0.0, c_spawn = 0.0, c_pass = 0.0, c_shape = 0.0, c_any = 0.0, c_1e4 = 0.0;\n    int row_search",
    A_SLOT: A_SLOT + "\n                c_search += 1.0;",
    A_SPAWN: "                c_spawn += 1.0;\n" + A_SPAWN,
    A_TILT: "                c_pass += 1.0;\n" + A_TILT,
    A_WIDTH: "                c_shape += 1.0;\n" + A_WIDTH,
    A_ADD: ("                { float v = amplitude * envelope * taper * profile; total += v;\n"
            "                  c_any += float(v > 0.0); c_1e4 += float(abs(v) > 1e-4); }"),
    A_LAYER_END: ("    if (prof_counter == 1) return c_search;\n    if (prof_counter == 2) return c_spawn;\n"
                  "    if (prof_counter == 3) return c_pass;\n    if (prof_counter == 4) return c_shape;\n"
                  "    if (prof_counter == 5) return c_any;\n    if (prof_counter == 6) return c_1e4;\n" + A_LAYER_END),
    A_RAW: "    if (prof_counter > 0) return morph_layer(p + morph_displacement(p, r), prof_level);\n" + A_RAW,
}
COUNTER_NAMES = {1: "searched", 2: "spawned", 3: "passed_early_rejection", 4: "inside_length",
                 5: "nonzero_contribution", 6: "contribution_above_1e-4"}

# name: (extra defines, use the empty generator)
VARIANTS = {
    "O": ((), False),
    "empty": ((), True),
    "no-envelope": (("PROF_NO_ENVELOPE",), False),
    "f2-side": (("PROF_LEVELS 0", "PROF_NO_DISPLACEMENT"), False),
    "f2-side-no-envelope": (("PROF_LEVELS 0", "PROF_NO_DISPLACEMENT", "PROF_NO_ENVELOPE"), False),
    "f2-side+N": (("PROF_LEVELS 0",), False),
    "meso": (("PROF_LEVELS 1",), False),
    "fine": (("PROF_LEVELS 2",), False),
    "no-N": (("PROF_NO_DISPLACEMENT",), False),
    "stop-hash": (("PROF_STOP 1",), False),
    "stop-spawn": (("PROF_STOP 2",), False),
    "stop-reject": (("PROF_STOP 3",), False),
    "stop-length": (("PROF_STOP 4",), False),
    "fine-stop-hash": (("PROF_LEVELS 2", "PROF_STOP 1"), False),
    "fine-stop-spawn": (("PROF_LEVELS 2", "PROF_STOP 2"), False),
    "fine-stop-reject": (("PROF_LEVELS 2", "PROF_STOP 3"), False),
    "fine-stop-length": (("PROF_LEVELS 2", "PROF_STOP 4"), False),
}


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError(f"insertion point not unique: {old[:60]!r}")
    return text.replace(old, new)


def variant_source(settings, defines=(), empty=False, counting=False):
    names = flow_sources(settings, "flow_generate.frag")
    text = "\n".join(SHADERS.joinpath(name).read_text(encoding="utf-8") for name in names)
    text = replace_once(text, "uniform ivec2 morph_search[2];", "uniform ivec2 morph_search[2];" + PROFILE_HEADER)
    if counting:
        for old, new in COUNTERS.items():
            text = replace_once(text, old, new)
    else:
        for anchor, block in STAGES.values():
            text = replace_once(text, anchor, block + anchor)
        text = replace_once(text, A_FINE, FINE_SWITCH)
        text = replace_once(text, A_ENVELOPE, ENVELOPE_SWITCH)
    if empty:
        text = replace_once(text, A_GENERATE, "        value = 0.5 + 1e-6 * r;")
    header = "#version 330 core\n" + "".join(f"#define {name}\n" for name in flow_defines(settings) + tuple(defines))
    return header + text


def context():
    ctx = moderngl.create_standalone_context(require=330)
    if "RTX 3050" not in ctx.info["GL_RENDERER"]:
        ctx.release()
        raise SystemExit("RTX 3050 context required")
    return ctx


class Variant:
    """A profiling build of the generator with the calibrated O uniforms."""

    def __init__(self, ctx, flow, source, side):
        self.ctx, self.side = ctx, side
        self.program = ctx.program(vertex_shader=VERTEX, fragment_shader=source)
        self.quad = ctx.vertex_array(self.program, [])
        for name in self.program:
            source_uniform = flow.program.get(name, None)
            if isinstance(source_uniform, moderngl.Uniform):
                self.program[name].value = source_uniform.value
        self.program["flow_side"].value = float(side)
        for name in ("prof_counter", "prof_level"):
            if name in self.program:
                self.program[name].value = 0

    def draw(self, target, time):
        target.use()
        if "flow_time" in self.program:
            self.program["flow_time"].value = float(time)
        self.quad.render(mode=moderngl.TRIANGLES, vertices=3)

    def release(self):
        self.quad.release()
        self.program.release()


def time_draws(ctx, draw, samples):
    """GL_TIME_ELAPSED per draw, synchronized after every sample (watchdog-safe)."""
    draw()
    ctx.finish()
    values = []
    for _ in range(samples):
        query = ctx.query(time=True)
        with query:
            draw()
        ctx.finish()
        values.append(query.elapsed / 1e6)

    return values


def o_field(ctx, seed=42, size=4096):
    return FlowField(ctx, VERTEX, FlowSettings(field="O", size=size, seed=seed), 6.0, 18.0)


def timing(sizes=(2048, 4096), samples=5):
    ctx = context()
    flow = o_field(ctx)
    settings = flow.settings
    results = {"renderer": ctx.info["GL_RENDERER"], "time": TIME, "samples": samples,
               "synchronized_per_sample": True, "target": "R16F, as the production generator", "cases": {}}
    for side in sizes:
        texture = ctx.texture((side, side), 1, dtype="f2")
        target = ctx.framebuffer(color_attachments=[texture])
        for name, (defines, empty) in VARIANTS.items():
            variant = Variant(ctx, flow, variant_source(settings, defines, empty), side)
            values = time_draws(ctx, lambda: variant.draw(target, TIME), samples)
            results["cases"][f"{name}@{side}"] = {"median_ms": median(values), "samples_ms": values}
            print(f"{name:>22} @{side}: {median(values):8.2f} ms", flush=True)
            variant.release()
        target.release()
        texture.release()
    flow.release()
    ctx.release()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "timing.json").write_text(json.dumps(results, indent=1), encoding="utf-8")


def equivalence(side=2048, times=(0.0, 48.0, 120.0)):
    """The no-envelope build must reproduce O exactly (the envelope is unused when parent coupling is on)."""
    ctx = context()
    flow = o_field(ctx)
    texture = ctx.texture((side, side), 1, dtype="f4")
    target = ctx.framebuffer(color_attachments=[texture])
    out = {}
    builds = {name: Variant(ctx, flow, variant_source(flow.settings, VARIANTS[name][0]), side)
              for name in ("O", "no-envelope")}
    for time in times:
        data = {}
        for name, variant in builds.items():
            variant.draw(target, time)
            data[name] = np.frombuffer(texture.read(alignment=1), np.float32).copy()
        out[str(time)] = {"identical_bits": bool(np.array_equal(data["O"].view(np.uint32), data["no-envelope"].view(np.uint32))),
                          "max_abs_difference": float(np.abs(data["O"] - data["no-envelope"]).max())}
    print(out)
    ctx.release()
    return out


def counts(side=2048, times=(48.0, 120.0)):
    ctx = context()
    flow = o_field(ctx)
    variant = Variant(ctx, flow, variant_source(flow.settings, counting=True), side)
    texture = ctx.texture((side, side), 1, dtype="f4")
    target = ctx.framebuffer(color_attachments=[texture])
    centres = (np.arange(side) + 0.5) / side - 0.5
    radius = np.hypot(centres[None, :], centres[:, None]) * flow.extent
    evaluated = (radius > 6.0 - 0.7) & (radius < 18.0 + 0.7)
    rings = {"6-8": (6, 8), "9-11": (9, 11), "13-15": (13, 15), "17-18": (17, 18)}
    result = {"side": side, "times": list(times), "levels": {}}
    for level, name in ((0, "meso"), (1, "fine")):
        stats = {}
        for counter, label in COUNTER_NAMES.items():
            variant.program["prof_counter"].value = counter
            variant.program["prof_level"].value = level
            values = []
            for time in times:
                variant.draw(target, time)
                values.append(np.frombuffer(texture.read(alignment=1), np.float32).reshape(side, side).copy())
            values = np.stack(values)
            sel = values[:, evaluated]
            stats[label] = {"mean": float(sel.mean()), "p50": float(np.percentile(sel, 50)),
                            "p99": float(np.percentile(sel, 99)), "max": float(sel.max()),
                            "by_radius": {key: float(values[:, (radius > lo) & (radius < hi)].mean())
                                          for key, (lo, hi) in rings.items()}}
            print(name, label, round(stats[label]["mean"], 2), round(stats[label]["max"], 1), flush=True)
        result["levels"][name] = stats
    ctx.release()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "counts.json").write_text(json.dumps(result, indent=1), encoding="utf-8")


# NVIDIA program binary: intermediate assembly between "!!NVfp5.0" and "END".
OPCLASSES = {
    "transcendental": ("EX2", "LG2", "SIN", "COS", "RSQ", "RCP", "POW", "DIV"),
    "float_arith": ("ADD", "MUL", "MAD", "DP2", "DP3", "DP4", "FLR", "FRC", "TRUNC", "MIN", "MAX", "ABS", "CMP",
                    "LRP", "SSG", "SLT", "SGT", "SGE", "SLE", "SEQ", "SNE"),
    "integer_bits": ("XOR", "AND", "OR", "SHR", "SHL", "NOT"),
    "control": ("IF", "ELSE", "ENDIF", "REP", "ENDREP", "BRK", "CONT", "CAL", "RET", "BB", "KIL"),
    "move_convert": ("MOV", "I2F", "F2I", "CVT"),
}


def program_assembly(program):
    gl = ctypes.windll.opengl32
    gl.wglGetProcAddress.restype = ctypes.c_void_p

    def proc(name, *args):
        return ctypes.WINFUNCTYPE(None, *args)(gl.wglGetProcAddress(name.encode()))

    get_iv = proc("glGetProgramiv", ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_int))
    get_binary = proc("glGetProgramBinary", ctypes.c_uint, ctypes.c_int, ctypes.POINTER(ctypes.c_int),
                      ctypes.POINTER(ctypes.c_uint), ctypes.c_void_p)
    length = ctypes.c_int()
    get_iv(program.glo, 0x8741, ctypes.byref(length))  # GL_PROGRAM_BINARY_LENGTH
    buffer = ctypes.create_string_buffer(length.value)
    written, fmt = ctypes.c_int(), ctypes.c_uint()
    get_binary(program.glo, length.value, ctypes.byref(written), ctypes.byref(fmt), buffer)
    text = buffer.raw[:written.value].decode("latin1")
    start = text.find("!!NVfp5.0")
    end = re.search(r"\nEND\s", text[start:])  # not ENDIF or ENDREP
    return text[start:start + end.start()]


def opcode_mix(assembly):
    lines = [line.strip() for line in assembly.splitlines()[1:]]
    ops = Counter()
    for line in lines:
        match = re.match(r"([A-Z][A-Z0-9]*)", line)
        if match and not line.startswith(("TEMP", "PARAM", "ATTRIB", "OUTPUT", "OPTION", "SHORT", "INT", "FLAT")):
            ops[match.group(1)] += 1
    classes = {name: sum(count for op, count in ops.items() if op in members) for name, members in OPCLASSES.items()}
    temps = re.search(r"\nTEMP (R0[^;]*);", assembly)
    return {"instructions": sum(ops.values()), "classes": classes, "opcodes": dict(ops.most_common()),
            "virtual_temporaries": len(temps.group(1).split(",")) if temps else None}


def static():
    ctx = context()
    flow = o_field(ctx, size=256)
    result = {}
    for name in ("O", "no-envelope", "f2-side", "f2-side+N", "meso", "fine", "stop-hash", "stop-spawn",
                 "stop-reject", "stop-length"):
        defines, empty = VARIANTS[name]
        variant = Variant(ctx, flow, variant_source(flow.settings, defines, empty), 256)
        result[name] = opcode_mix(program_assembly(variant.program))
        print(name, result[name]["instructions"], result[name]["classes"], flush=True)
        variant.release()
    ctx.release()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "static.json").write_text(json.dumps(result, indent=1), encoding="utf-8")


def stability(side=4096, time=TIME):
    """Bounded submissions: per-band GPU time of banded generation, and the whole-frame cost."""
    import time as clock
    ctx = context()
    result = {"renderer": ctx.info["GL_RENDERER"], "side": side, "cases": {}}
    for name in ("O", "O-fast"):
        field = FlowField(ctx, VERTEX, FlowSettings(field=name, size=side), 6.0, 18.0)
        for tiles in (1, 4, 8, 16):
            field.prepare(time)
            if field.index is not None:
                field._bind_index()
            field.framebuffer.use()
            field.program["flow_time"].value = time
            band_ms = []
            start = clock.perf_counter()
            for band in range(tiles):
                y0, y1 = band * side // tiles, (band + 1) * side // tiles
                field.framebuffer.viewport = (0, y0, side, y1 - y0)
                query = ctx.query(time=True)
                with query:
                    field.quad.render(mode=moderngl.TRIANGLES, vertices=3)
                ctx.finish()
                band_ms.append(query.elapsed / 1e6)
            wall = (clock.perf_counter() - start) * 1e3
            field.framebuffer.viewport = (0, 0, side, side)
            result["cases"][f"{name}/{tiles}"] = {"longest_submission_ms": max(band_ms), "sum_gpu_ms": sum(band_ms),
                                                  "wall_ms": wall}
            print(name, tiles, round(max(band_ms), 1), round(sum(band_ms), 1), round(wall, 1), flush=True)
        field.release()
    ctx.release()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "stability.json").write_text(json.dumps(result, indent=1), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("timing", "counts", "static", "equivalence", "stability", "all"))
    stage = parser.parse_args().stage
    if stage in ("equivalence", "all"):
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "no-envelope-equivalence.json").write_text(json.dumps(equivalence(), indent=1), encoding="utf-8")
    if stage in ("static", "all"):
        static()
    if stage in ("counts", "all"):
        counts()
    if stage in ("timing", "all"):
        timing()
    if stage in ("stability", "all"):
        stability()

