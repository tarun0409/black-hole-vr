"""SCIENCE-01/14 independent-review bundle: renders/refinements/SCIENCE-01/14/independent-review.zip. Contents: tools/data/science14/BUNDLE-README.txt.
Checked after writing: CRC of every entry, unique paths, the report and the /13 clarifications equal to docs/ byte for byte, valid JSON, no local
paths, the patch giving exactly the changed files on a clean export of 5e2d38c (the completed /13 state), the enclosed sources against those hashed
for the regression, the compact lossless RGB16 decoding exactly, and the standalone reconstruction running on a clean extraction. The full source
tables, traced rays, map bases and data and the runner's ZIP stay local, listed with hashes in local-files.json.
Run: python tools/science14_bundle.py"""
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science02_bundle as B  # noqa: E402
from science05_bundle import manifest  # noqa: E402
from temporal03_bundle import scrub  # noqa: E402

BASE, B.START = ROOT / "renders/refinements/SCIENCE-01/14", "5e2d38c"
SKIP = ("brief/", "cpu/rays/", "cpu41/rays/", "maps/", "source/", "display-failed-pairs/")
TEXT = (".log", ".json", ".csv", ".txt", ".py", ".md", ".sh")
CASES = ("none-C1", "f70-C1", "skin70-C0.1", "skinmu-C0.1")


def profiles(law, case):
    """Compact float32 profiles of one table set: T, rho on the column grid, I(r, lambda, u) and the band ratio to the prescribed source."""
    z, b = np.load(BASE / f"source/{law}/{case}.npz"), np.load(BASE / f"source/{law}/{case}-bands.npz")
    out = {k: z[k].astype(np.float32) for k in ("lam_em", "u", "mu_s", "main_r", "main_T", "main_rho", "main_I", "main_Fbol_over_F0", "main_Teff", "main_m0",
                                                "main_F0", "held_r", "held_I")}
    out["band_lng"] = b["lng"].astype(np.float32)
    out["band_log_ratio_Y"] = np.log(np.maximum(b["main_xyz"][..., 1], 1e-300) / np.maximum(b["main_xyz_control"][..., 1], 1e-300)).astype(np.float32)
    buf = io.BytesIO()
    np.savez_compressed(buf, **out)
    return buf.getvalue()


def index():
    a = json.loads((BASE / "tables/film14.json").read_text(encoding="utf-8"))
    lines = ["# SCIENCE-01/14 short index", "", "Report: SCIENCE-01-14.md. /13 clarifications: SCIENCE-01-13-clarifications.md. Code: code/. Contents: README.txt. "
             "Reconstruct: python reconstruct.py . (NumPy only).", "", "## E/P - 1 (percent)", "", "| Case | Source | Frame mean | Interior | Last | E_new/E0 last |",
             "| --- | --- | ---: | ---: | ---: | ---: |"]
    for c in ("skin70-C0.1", "skinmu-C0.1", "none-C1"):
        for tag, k in (("t13", "E/P old"), ("t13", "E/P new"), ("rho", "E/P new"), ("ramp", "E/P new")):
            e = a[tag][c]
            name = "prescribed" if k == "E/P old" else {"t13": "/13 fixed T", "rho": "balanced, rho", "ramp": "balanced, ramp"}[tag]
            lines.append("| %s | %s | %+.3f | %+.3f | %+.3f | %s |" % (c, name, e[k]["frame_mean"], e[k]["interior"], e["last"][k],
                                                                       "1" if k == "E/P old" else "%.3f" % (1 + e["last"]["Enew/E0"] / 100)))
    return "\n".join(lines) + "\n"


def main():
    out, files, left = BASE / "independent-review.zip", B.changed(), []
    data = B.patch(files)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(ROOT / "tools/data/science14/BUNDLE-README.txt", "README.txt")
        z.writestr("INDEX.md", index())
        z.write(BASE / "brief/SCIENCE-01-14-Codex.md", "brief/SCIENCE-01-14-Codex.md")
        for d in ("SCIENCE-01-14", "SCIENCE-01-13-clarifications", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            z.write(ROOT / f"docs/{d}.md", f"{d}.md")
        z.write(ROOT / "tools/science14/reconstruct.py", "reconstruct.py")
        z.writestr("code/science14-changes.patch", data)
        z.writestr("code/base-manifest.txt", manifest(B.START, files))
        z.writestr("code/final-manifest.txt", "\n".join(f"{hashlib.sha256((ROOT / f).read_bytes()).hexdigest()}  {f}" for f in files) + "\n")
        for f in files:
            z.write(ROOT / f, f"code/files/{f}")
        for law in ("rho", "ramp"):
            for c in CASES:
                z.writestr(f"profiles/tables/{c}-{law}.npz", profiles(law, c))
        for p in sorted((BASE / "balance").rglob("*.npz")):
            z.write(p, f"profiles/{'bench' if p.parent.name == 'bench' else 'radii'}/{p.name}")
        for p in sorted((BASE / "cpu/film").rglob("*.json")):
            if "merged" not in p.parent.name:
                z.writestr(f"tables/film-{p.parent.name}-{p.name}", p.read_text(encoding="utf-8"))
        for p in sorted((BASE / "cpu/vsample").rglob("*.json")):
            z.write(p, f"vsample/{p.parent.name}/{p.name}")
        z.write(ROOT / "tools/data/science06/radii.txt", "tables/radii.txt")
        z.writestr("tables/frames.txt", (ROOT / "renders/refinements/SCIENCE-01/12/tables/frames.txt").read_text(encoding="utf-8"))
        for p in sorted(BASE.rglob("*")):
            name = p.relative_to(BASE).as_posix()
            if p.is_dir() or p == out or name.startswith(("cpu/vsample/", "cpu/film/")) and "merged" not in name or name.startswith("balance/") and p.suffix == ".npz":
                continue
            keep = not name.startswith(SKIP) or name.startswith(("source/", "maps/basis.json", "maps/bake")) and p.suffix in (".json", ".log")
            runner_png = name.startswith("display/") and p.suffix == ".png"
            if keep and p.suffix in TEXT:
                z.writestr(name, scrub(p.read_text(encoding="utf-8", errors="replace")))
            elif keep and p.suffix == ".png" and not runner_png:
                z.write(p, name)
            elif keep and p.suffix == ".npz" and name.startswith("analysis/compact-rgb16-"):
                z.write(p, name)
            else:
                left.append({"file": name, "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
        z.writestr("maps/data/manifest.json", (BASE / "maps/data/manifest.json").read_text(encoding="utf-8"))
        z.writestr("local-files.json", json.dumps(left, indent=1))
    report, corr = (ROOT / "docs/SCIENCE-01-14.md").read_bytes(), (ROOT / "docs/SCIENCE-01-13-clarifications.md").read_bytes()
    with zipfile.ZipFile(out) as z:
        bad, names = z.testzip(), z.namelist()
        leaks = [n for n in names if not n.endswith((".png", ".npz")) and Path.home().name.encode() in z.read(n)]
        for n in names:
            if n.endswith(".json"):
                json.loads(z.read(n))
        same = z.read("SCIENCE-01-14.md") == report and z.read("SCIENCE-01-13-clarifications.md") == corr
        ran = {f.lstrip("*"): h for h, f in (ln.split(None, 1) for ln in z.read("regression/sources.txt").decode().splitlines()[1:])}
        head = z.read("regression/sources.txt").decode().splitlines()[0].strip()
        stale = [f for f in files if f in ran and hashlib.sha256(z.read(f"code/files/{f}")).hexdigest() != ran[f]]
        at_head = {f for f in files if f not in ran and B.git("show", f"{head}:{f}", check=False) == (ROOT / f).read_bytes()}
        new = [f for f in files if f not in ran and f not in at_head]
        import science08_display as SD
        exact = {n: z.read(n) == (BASE / n).read_bytes() and all(v.dtype.name == "uint16" for v in SD.decode(BASE / n).values())
                 for n in names if n.startswith("analysis/compact-rgb16-")}
        with tempfile.TemporaryDirectory() as t:
            z.extractall(t)
            rec = subprocess.run([sys.executable, "-I", str(Path(t) / "reconstruct.py"), t], capture_output=True, text=True)
    (BASE / "reconstruct-check.txt").write_text(rec.stdout + rec.stderr, encoding="utf-8", newline="\n")
    ok, why = B.applies(data)
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB", len(names), "entries | CRC", bad or "OK", "| duplicates", len(names) - len(set(names)),
          "| report+clarifications identical", same, hashlib.sha256(report).hexdigest()[:16], "| path leaks", leaks, "| patch applies to", B.START, ok, why,
          "| regression at", head[:7], "| unchanged since at HEAD", len(at_head), "| changed since the regression", stale, "| added since", new,
          "| compact evidence", exact, "| reconstruct exit", rec.returncode, "| files kept locally", len(left))


if __name__ == "__main__":
    main()
