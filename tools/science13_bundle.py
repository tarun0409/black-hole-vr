"""SCIENCE-01/13 independent-review bundle: renders/refinements/SCIENCE-01/13/independent-review.zip. Contents: tools/data/science13/BUNDLE-README.txt.
Checked after writing: CRC of every entry, unique paths, the report and the /12 clarifications equal to docs/ byte for byte, valid JSON, no local
paths, the patch giving exactly the changed files on a clean export of 74e505e (the completed /12 state), the enclosed sources equal to those
hashed for the regression, the compact lossless RGB16 decoding exactly, and the standalone reconstruction script running on the bundle.
Compact profiles (float32: T, rho on the column grid, the emergent angular spectra I(r, lambda, u), the band ratio tables) are written from the
local source tables; the full tables, per-ray files, map bases and data and the runner's ZIP stay local, listed with hashes in local-files.json.
Run: python tools/science13_bundle.py"""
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

BASE, B.START = ROOT / "renders/refinements/SCIENCE-01/13", "74e505e"
SKIP = ("brief/", "cpu/film/rays-", "maps/basis/", "maps/data/", "source/", "maps-g4/", "source-g4/", "cpu/film-g4/rays-")
SUPERSEDED = ("display-g4/", "analysis-g4/")          # the first pass: text summaries only, images and arrays stay local
TEXT = (".log", ".json", ".csv", ".txt", ".py", ".md", ".sh")
CASES = ("none-C1", "f70-C1", "skin70-C0.1", "skinmu-C0.1")
KEEP = ("lam_em", "u", "mu_s", "main_r", "main_T", "main_rho", "main_I", "main_Fbol_over_F0", "main_Teff", "main_tau0", "main_m0", "main_H", "main_F0",
        "main_residual", "held_r", "held_I", "held_Teff", "held_Fbol_over_F0")


def profiles(case):
    z, b = np.load(BASE / f"source/{case}.npz"), np.load(BASE / f"source/{case}-bands.npz")
    out = {k: z[k].astype(np.float32) for k in KEEP}
    out["band_lng"], out["band_u"] = b["lng"].astype(np.float32), b["u"].astype(np.float32)
    out["band_log_ratio_xyz"] = np.log(np.maximum(b["main_xyz"], 1e-300) / np.maximum(b["main_xyz_control"], 1e-300)).astype(np.float32)
    buf = io.BytesIO()
    np.savez_compressed(buf, **out)
    return buf.getvalue()


def index():
    a = json.loads((BASE / "tables/film13.json").read_text(encoding="utf-8"))
    lines = ["# SCIENCE-01/13 short index", "", "Report: SCIENCE-01-13.md. /12 clarifications: SCIENCE-01-12-clarifications.md. Code: code/. Depths: depths/. "
             "Transfer: transfer/ (benchmarks, reviewer table, angular spectra, energy residuals). Profiles: profiles/. Film: tables/. V rays: vrays/. "
             "Reconstruct: python reconstruct.py . (NumPy only).", "", "## Film E/P - 1 (percent): prescribed source (old) and solved spectra (new)", "",
             "| Case | old frame mean | new frame mean | old interior | new interior | old last | new last |", "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for n, e in a.items():
        f, L = e["film"], e["film"]["last"]
        lines.append(f"| {n} | {f['old']['frame_mean']:+.4f} | {f['new']['frame_mean']:+.4f} | {f['old']['interior']:+.4f} | {f['new']['interior']:+.4f} | "
                     f"{L['E0/P0-1']:+.4f} | {L['Enew/Pnew-1']:+.4f} |")
    if (BASE / "analysis/display13.json").exists():
        d = json.loads((BASE / "analysis/display13.json").read_text(encoding="utf-8"))
        P = ("es_f70n_vs_es_f70", "es_skinn_vs_es_skin", "es_skinmun_vs_es_skinmu", "plane_skinn_vs_plane", "es_skinn_vs_es_f70n", "es_skin_vs_es_f70")
        lines += ["", "## RTX display, sphere over 10 codes", "", "| State | " + " | ".join(P) + " |", "| --- |" + " ---: |" * len(P)]
        for lab, st in d["states"].items():
            lines.append(f"| {lab} | " + " | ".join(f"{100 * st['matched'][p]['over_10']:.4f}%" for p in P) + " |")
        lines += ["", f"Device: {d['renderer']}, {d['driver']}.", ""]
    return "\n".join(lines)


def main():
    out, files, left = BASE / "independent-review.zip", B.changed(), []
    data = B.patch(files)
    vr = {}
    for p in sorted((BASE / "vrays").glob("*/vrays13.json")):
        vr.update(json.loads(p.read_text(encoding="utf-8")))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(ROOT / "tools/data/science13/BUNDLE-README.txt", "README.txt")
        z.writestr("INDEX.md", index())
        z.write(BASE / "brief/SCIENCE-01-13-Codex.md", "brief/SCIENCE-01-13-Codex.md")
        for d in ("SCIENCE-01-13", "SCIENCE-01-12-clarifications", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            z.write(ROOT / f"docs/{d}.md", f"{d}.md")
        z.write(ROOT / "tools/science13/reconstruct.py", "reconstruct.py")
        z.writestr("code/science13-changes.patch", data)
        z.writestr("code/base-manifest.txt", manifest(B.START, files))
        z.writestr("code/final-manifest.txt", "\n".join(f"{hashlib.sha256((ROOT / f).read_bytes()).hexdigest()}  {f}" for f in files) + "\n")
        for f in files:
            z.write(ROOT / f, f"code/files/{f}")
        for c in CASES:
            z.writestr(f"profiles/{c}.npz", profiles(c))
            z.writestr(f"tables/state-{c}.json", (BASE / f"cpu/film/{c}.json").read_text(encoding="utf-8") if (BASE / f"cpu/film/{c}.json").exists()
                       else (BASE / f"cpu/screen/{c}.json").read_text(encoding="utf-8"))
        z.write(ROOT / "tools/data/science06/radii.txt", "tables/radii.txt")
        z.writestr("tables/frames.txt", (ROOT / "renders/refinements/SCIENCE-01/12/tables/frames.txt").read_text(encoding="utf-8"))
        z.writestr("vrays/vrays13.json", json.dumps(vr, indent=1))
        for p in sorted(BASE.rglob("*")):
            name = p.relative_to(BASE).as_posix()
            if p.is_dir() or p == out or name.startswith("vrays/") and name.endswith(".json"):
                continue
            keep = not name.startswith(SKIP) or name.startswith("source/") and p.suffix in (".json", ".log")
            runner_png = name.startswith("display/") and p.suffix == ".png" or name.startswith(SUPERSEDED) and p.suffix in (".png", ".npz")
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
    report, corr = (ROOT / "docs/SCIENCE-01-13.md").read_bytes(), (ROOT / "docs/SCIENCE-01-12-clarifications.md").read_bytes()
    with zipfile.ZipFile(out) as z:
        bad, names = z.testzip(), z.namelist()
        leaks = [n for n in names if not n.endswith((".png", ".npz")) and Path.home().name.encode() in z.read(n)]
        for n in names:
            if n.endswith(".json"):
                json.loads(z.read(n))
        same = z.read("SCIENCE-01-13.md") == report and z.read("SCIENCE-01-12-clarifications.md") == corr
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
