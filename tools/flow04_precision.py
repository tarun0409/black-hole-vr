"""DISK-01/04 storage-precision ablation for the grid-advected cases.

The main review stores the tracer in R16F. Short probes showed the bounded MacCormack
case losing tracer with R16F state and conserving it with R32F. This runs G-zero,
H-limiter and H for five simulated minutes in both formats, seed 42, 2048², using the
unchanged flow04 Field and shaders. Only the texture format differs."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import moderngl
import numpy as np

from flow03 import HZ, check_device, pixels, write_json
from flow04 import DURATION, EXTENT, Field, identity, pixel_radii
from flow04_stats import OUT
from refinement import measure

CASES = ("G-zero", "H-limiter", "H")
FORMATS = {"R16F": ("f2", np.float16), "R32F": ("f4", np.float32)}


class StateFormat:
    """Context proxy that swaps the state texture format and delegates everything else."""

    def __init__(self, ctx, dtype):
        self._ctx, self._dtype = ctx, dtype

    def texture(self, size, components, data=None, **kwargs):
        if kwargs.get("dtype") == "f2":
            kwargs["dtype"] = self._dtype
        return self._ctx.texture(size, components, data, **kwargs)

    def __getattr__(self, name):
        return getattr(self._ctx, name)


def run(ctx, case, label, n, seed, directory):
    dtype, numpy_type = FORMATS[label]
    field = Field(StateFormat(ctx, dtype), case, n, seed)
    full = ctx.simple_framebuffer((n, n), components=4)
    radius = pixel_radii(n)
    interior = (radius > 6.3) & (radius < 17.5)
    grad_mask = interior[:-1, :-1]
    series, hashes = [], {}
    for t in range(DURATION+1):
        field.seek(t*HZ)
        raw_native = np.frombuffer(field.states[field.front].read(), numpy_type).reshape(n, n)
        raw = raw_native.astype(np.float32)
        gx = raw[:-1, 1:]-raw[:-1, :-1]
        gy = raw[1:, :-1]-raw[:-1, :-1]
        grad = float(np.sqrt(np.mean((gx*gx+gy*gy)[grad_mask])))
        series.append(dict(t=t, mean=float(raw[interior].mean()), sd=float(raw[interior].std()),
                           gradient_rms_per_rg=grad*n/EXTENT))
        if t in (60, 300):
            hashes[str(t)] = sha256(raw_native.tobytes()).hexdigest()
            field.display(full, 0)
            density = pixels(full)
            cx, cy = int(n*(0.5+9.6/EXTENT)), int(n*(0.5-7.2/EXTENT))
            density.crop((cx-256, cy-256, cx+256, cy+256)).save(directory/f"{case}-{label}-t{t}-crop.png")
    began = perf_counter()
    while perf_counter()-began < 1.0:
        field.seek(field.tick+1)
        ctx.finish()
    update = measure(field, lambda: field.seek(field.tick+1), full, 30)
    full.release()
    return {"series": series, "raw_sha256": hashes, "state_bytes": len(field.states)*n*n*np.dtype(numpy_type).itemsize,
            "update_gpu_median_ms": update["gpu_median_ms"], "update": update}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT/"precision")
    parser.add_argument("--size", type=int, default=2048)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    ctx = moderngl.create_standalone_context(require=330)
    check_device(ctx)
    args.out.mkdir(parents=True, exist_ok=False)
    result = {"renderer": ctx.info["GL_RENDERER"], "flow04_implementation": identity(),
              "script_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
              "n": args.size, "seed": args.seed, "duration_s": DURATION, "runs": {}}
    for case in CASES:
        for label in FORMATS:
            print(f"{case} {label}", flush=True)
            result["runs"][f"{case}-{label}"] = run(ctx, case, label, args.size, args.seed, args.out)
    # The R16F runs must reproduce the archived main-review state exactly.
    checks = {}
    for case in CASES:
        manifest = OUT/f"{args.size}-{args.seed}-{case}/manifest.json"
        if manifest.exists():
            archived = {str(s["t"]): s["raw_sha256"] for s in json.loads(manifest.read_text())["snapshots"]}
            ours = result["runs"][f"{case}-R16F"]["raw_sha256"]
            checks[case] = {t: archived.get(t) == h for t, h in ours.items()}
    result["r16f_matches_main_review"] = checks
    result["hashes"] = {p.name: sha256(p.read_bytes()).hexdigest() for p in args.out.glob("*.png")}
    write_json(args.out/"precision.json", result)
    print(f"Precision ablation: {args.out.resolve()}")


if __name__ == "__main__":
    main()
