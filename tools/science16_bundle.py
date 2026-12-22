"""SCIENCE-01/16 independent-review bundle: renders/refinements/SCIENCE-01/16/independent-review.zip. Contents: tools/data/science16/BUNDLE-README.txt.
Checked after writing: CRC of every entry, unique safe paths, the report and the /15 clarifications equal to docs/ byte for byte, valid JSON, no local paths, the
patch giving exactly the changed files on a clean export of 82b1528 (the completed /15 state), the enclosed sources against those hashed for the regression, the
compact lossless RGB16 decoding exactly, and the standalone reconstruction on a clean extraction. Solver states, full source tables, traced rays, map bases and the
runner's ZIP stay local, listed with hashes in local-files.json.
Run: python tools/science16_bundle.py"""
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

BASE, B.START = ROOT / "renders/refinements/SCIENCE-01/16", "82b1528"
SKIP = ("brief/", "states/", "structures/", "maps/", "source/", "cpu/", "cpu41/", "profiles/", "trial/")
TEXT = (".log", ".json", ".csv", ".txt", ".py", ".md", ".sh")


def table(tag, case):
    """Compact float32 table set of one source."""
    z, b = np.load(BASE / f"source/{tag}/{case}.npz"), np.load(BASE / f"source/{tag}/{case}-bands.npz")
    bad = ~np.isfinite(z["main_I"]) | (z["main_I"] < 0) | (z["main_I"] > 1e30)
    z = {k: z[k] for k in z.files} | {"main_I": np.where(bad, np.nan, z["main_I"])}
    out = {k: z[k].astype(np.float32) for k in ("lam_em", "u", "mu_s", "main_r", "main_T", "main_rho", "main_es", "main_hii", "main_I", "main_Teff", "main_m0", "main_F0", "held_r", "held_I", "held_T")}
    out["invalid_cells"] = bad.sum((1, 2)).astype(np.int32)
    out["converged"] = np.concatenate([z["main_converged"], z["held_converged"]])
    out["band_lng"] = b["lng"].astype(np.float32)
    out["band_log_ratio_Y"] = np.log(np.maximum(b["main_xyz"][..., 1], 1e-300) / np.maximum(b["main_xyz_control"][..., 1], 1e-300)).astype(np.float32)
    buf = io.BytesIO()
    np.savez_compressed(buf, **out)
    return buf.getvalue()


def index():
    a = json.loads((BASE / "tables/film16.json").read_text(encoding="utf-8"))
    lines = ["# SCIENCE-01/16 short index", "", "Report: SCIENCE-01-16.md. /15 clarifications: SCIENCE-01-15-clarifications.md. Code: code/. Contents: README.txt. "
             "Reconstruct: python reconstruct.py . (NumPy only).", "", "## Light on the credible domain (E/E0) and the geometry comparison (E/P - 1, percent)", "",
             "| Structure | Source | E/E0 opening | E/E0 mean | E/E0 last | E/P-1 mean | E/P-1 last |", "| --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    for c in a:
        for t, e in a[c]["credible"].items():
            if t == "domain" or " / " in t:
                continue
            q, p = e.get("E/E0"), e["E/P"]
            lines.append("| %s | %s | %s | %+.3f | %+.3f |" % (c, t, "%.3f | %.3f | %.3f" % (q["states"]["300rg"], q["frame_mean"], q["states"]["last"]) if q else "1 | 1 | 1", 100 * (p["frame_mean"] - 1), 100 * (p["states"]["last"] - 1)))
    return "\n".join(lines) + "\n"


def main():
    out, files, left = BASE / "independent-review.zip", B.changed(), []
    data = B.patch(files)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(ROOT / "tools/data/science16/BUNDLE-README.txt", "README.txt")
        z.writestr("INDEX.md", index())
        z.write(BASE / "brief/SCIENCE-01-16-Codex.md", "brief/SCIENCE-01-16-Codex.md")
        for d in ("SCIENCE-01-16", "SCIENCE-01-15-clarifications", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            z.write(ROOT / f"docs/{d}.md", f"{d}.md")
        z.write(ROOT / "tools/science16/reconstruct.py", "reconstruct.py")
        z.writestr("code/science16-changes.patch", data)
        z.writestr("code/base-manifest.txt", manifest(B.START, files))
        z.writestr("code/final-manifest.txt", "\n".join(f"{hashlib.sha256((ROOT / f).read_bytes()).hexdigest()}  {f}" for f in files) + "\n")
        for f in files:
            z.write(ROOT / f, f"code/files/{f}")
        for f in sorted((BASE / "source").glob("*/*-bands.npz")):
            if f.parent.name not in ("pieces", "composite-C"):
                c = f.stem[:-6]
                z.writestr(f"profiles/tables/{c}-{f.parent.name}.npz", table(f.parent.name, c))
        for d, sub in (("profiles", ""), ("cpu/film", "film/"), ("cpu/vsample", "vsample/"), ("cpu/dark", "dark/"), ("cpu/vcheck", "vcheck/")):
            for p in sorted((BASE / d).glob("*.*")):
                z.write(p, (sub or "profiles/") + p.name)
        for p in sorted((BASE / "cpu41/film").glob("*.npz")):
            z.write(p, "film41/" + p.name)
        z.write(BASE / "cpu/vsum.json", "vsum.json")
        z.write(ROOT / "tools/data/science06/radii.txt", "tables/radii.txt")
        z.writestr("tables/frames.txt", (ROOT / "renders/refinements/SCIENCE-01/12/tables/frames.txt").read_text(encoding="utf-8"))
        for p in sorted(BASE.rglob("*")):
            name = p.relative_to(BASE).as_posix()
            if p.is_dir() or p == out:
                continue
            keep = not name.startswith(SKIP) or name.startswith(("maps/basis.json", "maps/bake")) and p.suffix in (".json", ".log")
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
    report, corr = (ROOT / "docs/SCIENCE-01-16.md").read_bytes(), (ROOT / "docs/SCIENCE-01-15-clarifications.md").read_bytes()
    with zipfile.ZipFile(out) as z:
        bad, names = z.testzip(), z.namelist()
        leaks = [n for n in names if not n.endswith((".png", ".npz")) and Path.home().name.encode() in z.read(n)]
        for n in names:
            if n.endswith(".json"):
                json.loads(z.read(n))
        same = z.read("SCIENCE-01-16.md") == report and z.read("SCIENCE-01-15-clarifications.md") == corr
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
