"""SCIENCE-01/12 surveys: tools/science09_survey.py (unchanged: reduction, radial bins, crossings, paired differences, per-ray files) driving
the /12 tracer (tools/science12/build/atm12.exe; the /11 tracer plus vblend=2) with a tabulated vertical profile.

Usage: python tools/science10_survey.py NAME RADII.txt N B DS [science09_survey options] [--vprof T.vprof] [--vsplit 1] [--vdl 0.5]
       [--vdx 0.25] [--vmaxd 12] [--vblend 1]
With --vprof, pass the matching --model NAME.dat (the profile's own depth-one heights). Without --vprof the arithmetic is the /09 tracer's.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science09_survey as S9  # noqa: E402

EXE = ROOT / "tools" / "science12" / "build" / "atm12.exe"
SRC = ROOT / "tools" / "science12" / "atmosphere12.cpp"
EXTRA: list[str] = []


def run_rays(R, N, B, ds, v, offset=0.5, exe=EXE):
    opts = ["rin=%r" % v["rin"], "rout=%r" % v["rout"], "pad=%r" % v["pad"], "srcin=%r" % v["srcin"], "srcout=%r" % v["srcout"]] + \
           (["iwall=%d" % v["iwall"]] if v.get("iwall") else []) + EXTRA
    with tempfile.TemporaryDirectory() as folder:
        path, bpath = Path(folder) / "rays.bin", Path(folder) / "bins.bin"
        with open(path, "wb") as out:
            r = subprocess.run([str(exe), str(v["model"]), "rays", str(N), str(B), repr(ds), "0", "0", "2.06", repr(offset), repr(v["p"]), str(int(v["matched"])),
                                repr(v["eps"]), "0", "0", "0.0", "1", *opts, "bins=" + str(bpath)],
                               input=(repr(R) + "\n").encode(), stdout=out, stderr=subprocess.PIPE, check=True)
        raw = np.fromfile(path, dtype="<f8")
        bins = np.fromfile(bpath, dtype="<f4")
    if raw.size != N * N * len(S9.FIELDS) or bins.size != N * N * 2 * S9.NB:
        raise RuntimeError("unexpected record count %d / %d" % (raw.size, bins.size))
    return raw.reshape(N * N, len(S9.FIELDS)), bins.reshape(N * N, 2, S9.NB), r.stderr.decode().strip()


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    keys = {"--vprof": "vprof", "--vsplit": "vsplit", "--vdl": "vdl", "--vdx": "vdx", "--vmaxd": "vmaxd", "--vblend": "vblend"}
    rest, info = [], {}
    i = 0
    while i < len(argv):
        if argv[i] in keys:
            k, val = keys[argv[i]], argv[i + 1]
            if k == "vprof":
                val = str(Path(val).resolve())
                info["vprof_sha256"] = S9.sha256(val)
                info["vprof"] = Path(val).name
            else:
                info[k] = val
            EXTRA.append("%s=%s" % (k, val))
            i += 2
        else:
            rest.append(argv[i])
            i += 1
    S9.EXE, S9.run_rays = EXE, run_rays
    S9.main(rest)
    name = rest[0]
    out = Path(rest[rest.index("--out") + 1])
    f = out / (name + ".json")
    d = json.loads(f.read_text(encoding="utf-8"))
    d["source_sha256"] = S9.sha256(SRC)
    d["tracer"] = "atm12"
    d["vertical"] = info
    f.write_text(json.dumps(d, indent=1, allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    main()
