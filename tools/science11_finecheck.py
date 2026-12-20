"""SCIENCE-01/11 fine check of the worst key rays: the reference at 16x the samples per window (1,048,576) and the tracer at a finer step
and split (ds 0.00125, vdl 0.1, vdx 0.05, vmaxd 16) and at 4096 orbit steps per pi, for the rays whose V differs most between tracer and
reference in probes11.json.
Usage: python tools/science11_finecheck.py CPU_DIR [n_per_variant]"""
from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science06_reference as SR  # noqa: E402
import science10_reference as R10  # noqa: E402
import science10_structure as ST  # noqa: E402
import science11_reference as R11  # noqa: E402
import science08_probes as P8  # noqa: E402

EXE = ROOT / "tools" / "science11" / "build" / "atm11.exe"


def tracer(rows, model, vprof, ds, extra=(), B="1024"):
    lst = "\n".join(" ".join("%.17g" % v for v in r) for r in rows) + "\n"
    r = subprocess.run([str(EXE), str(model), "probe", "4", B, repr(ds), "0", "0", "2.06", "0.5", "2.0", "0", "1e-12", "0", "0", "0.0", "1",
                        "vprof=" + str(vprof), "vsplit=1", "vblend=1", *extra], input=lst.encode(), capture_output=True, check=True)
    return np.genfromtxt(io.StringIO(r.stdout.decode()), delimiter=",", names=True)


def main(cpu, k=4):
    cpu = Path(cpu)
    pr = cpu / "probes"
    P = np.loadtxt(pr / "p11.txt")
    tags = (pr / "p11-tags.txt").read_text().split()
    R11.install()
    light = SR.Light()
    out = {}
    for name in ("f70", "skm70", "skin70-t3", "f80"):
        ref = np.load(pr / f"ref-{name}.npz")
        cpp = np.load(pr / f"cpp-{name}-0.005.npz")
        rel = np.where(ref["volume"] > 1e-9 * ref["volume"].max(), np.abs(cpp["volume"] / np.where(ref["volume"] > 0, ref["volume"], 1) - 1), 0)
        worst = np.argsort(-rel)[:k]
        model, vprof = cpu / "models" / f"{name}.dat", cpu / "models" / f"{name}.vprof"
        vt = R11.aligned(ST.read_table(vprof), model)
        m, var = R10.setup(model, 2.0)
        fine = tracer(P[worst], model, vprof, 0.00125, ("vdl=0.1", "vdx=0.05", "vmaxd=16"))
        orb = tracer(P[worst], model, vprof, 0.005, B="4096")
        rows = []
        for j, i in enumerate(worst):
            r16 = R10.ray(m, light, var, *P[i], samples=1 << 20, vt=vt)
            rows.append({"ray": int(i), "tag": tags[i], "ref65k": float(ref["volume"][i]), "ref1M": r16["volume"], "cpp_0.005": float(cpp["volume"][i]),
                         "cpp_fine": float(fine["volume"][j]), "cpp_B4096": float(orb["volume"][j]),
                         "alpha_over_critical": float(P[i][1] / P8.crit(P[i][0])),
                         "B4096_vs_ref1M": float(orb["volume"][j] / r16["volume"] - 1) if r16["volume"] else None, "cpp_vs_ref1M": float(cpp["volume"][i] / r16["volume"] - 1) if r16["volume"] else None,
                         "fine_vs_ref1M": float(fine["volume"][j] / r16["volume"] - 1) if r16["volume"] else None,
                         "ref65k_vs_ref1M": float(ref["volume"][i] / r16["volume"] - 1) if r16["volume"] else None})
            print(name, rows[-1], flush=True)
        out[name] = rows
    (pr / "fine-check.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1], *(int(a) for a in sys.argv[2:3]))
