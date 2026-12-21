"""SCIENCE-01/12 independent-review bundle: renders/refinements/SCIENCE-01/12/independent-review.zip. Contents: tools/data/science12/BUNDLE-README.txt.
Checked after writing: CRC of every entry, unique paths, the report and the /11 clarifications equal to docs/ byte for byte, valid JSON, no local
paths, the patch giving exactly the changed files on a clean export of 95f0571 (the completed /11 state), the enclosed sources equal to those
hashed for the regression, the compact lossless RGB16 decoding exactly, and the standalone reconstruction script running on the bundle.
Large arrays (profile tables, per-ray pair files, map bases and data, the runner's ZIP) stay local, listed with hashes in local-files.json.
Run: python tools/science12_bundle.py"""
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science02_bundle as B  # noqa: E402
from science05_bundle import manifest  # noqa: E402
from temporal03_bundle import scrub  # noqa: E402

BASE, B.START = ROOT / "renders/refinements/SCIENCE-01/12", "95f0571"
SKIP = ("brief/", "cpu/pairs/", "maps/basis/", "maps/data/", "display-11kinds/")
TEXT = (".log", ".json", ".csv", ".txt", ".py", ".md", ".sh")


def index():
    a = json.loads((BASE / "tables/analysis12.json").read_text(encoding="utf-8"))
    lines = ["# SCIENCE-01/12 short index", "", "Report: SCIENCE-01-12.md. /11 clarifications: SCIENCE-01-11-clarifications.md. Code: code/. Interpolation: interp/ "
             "(column probes). Column: column/ (structure at four column factors). Path: path/. Tables: tables/ (state integrals, frames, analysis12.json, "
             "tables12.md). Reconstruct: python reconstruct.py . (NumPy only).", "", "## Film (percent): V/E - 1 and E/P - 1, frame mean / strict interior / last frame", "",
             "| Case | V/E fm | V/E interior | V/E last | E/P fm | E/P interior | E/P last |", "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for n, f in a["film"].items():
        lines.append(f"| {n} | {f['frame_mean_V/E-1']:+.4f} | {f['interior_V/E-1']:+.4f} | {f['last_V/E-1']:+.4f} | {f['frame_mean_E/P-1']:+.4f} | "
                     f"{f['interior_E/P-1']:+.4f} | {f['last_E/P-1']:+.4f} |")
    if (BASE / "analysis/display12.json").exists():
        d = json.loads((BASE / "analysis/display12.json").read_text(encoding="utf-8"))
        P = ("volume_f70c1_vs_es_f70c1", "volume_f70cr_vs_es_f70cr", "volume_skinc1_vs_es_skinc1", "volume_skincr_vs_es_skincr", "es_f70cr_vs_es_f70c1",
             "volume_f70cr_vs_volume_f70c1", "es_skincr_vs_es_skinc1", "volume_skincr_vs_volume_skinc1")
        lines += ["", "## RTX display, sphere over 10 codes", "", "| State | " + " | ".join(P) + " |", "| --- |" + " ---: |" * len(P)]
        for lab, st in d["states"].items():
            lines.append(f"| {lab} | " + " | ".join(f"{100 * st['matched'][p]['over_10']:.4f}%" for p in P) + " |")
        lines += ["", f"Device: {d['renderer']}, {d['driver']}.", ""]
    return "\n".join(lines)


def main():
    out, files, left = BASE / "independent-review.zip", B.changed(), []
    data = B.patch(files)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(ROOT / "tools/data/science12/BUNDLE-README.txt", "README.txt")
        z.writestr("INDEX.md", index())
        z.write(BASE / "brief/SCIENCE-01-12-Codex.md", "brief/SCIENCE-01-12-Codex.md")
        for d in ("SCIENCE-01-12", "SCIENCE-01-11-clarifications", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            z.write(ROOT / f"docs/{d}.md", f"{d}.md")
        z.write(ROOT / "tools/science12/reconstruct.py", "reconstruct.py")
        z.writestr("code/science12-changes.patch", data)
        z.writestr("code/base-manifest.txt", manifest(B.START, files))
        z.writestr("code/final-manifest.txt", "\n".join(f"{hashlib.sha256((ROOT / f).read_bytes()).hexdigest()}  {f}" for f in files) + "\n")
        for f in files:
            z.write(ROOT / f, f"code/files/{f}")
        for p in sorted(BASE.rglob("*")):
            name = p.relative_to(BASE).as_posix()
            if p.is_dir() or p == out:
                continue
            keep = not name.startswith(SKIP)
            runner_png = name.startswith("display/") and p.suffix == ".png"
            if keep and p.suffix in TEXT:
                z.writestr(name, scrub(p.read_text(encoding="utf-8", errors="replace")))
            elif keep and p.suffix == ".png" and not runner_png:
                z.write(p, name)
            elif keep and p.suffix in (".npz", ".dat") and (name.startswith(("analysis/compact-rgb16-", "cpu/probes/")) or
                                                          (name.startswith("cpu/models/") and p.suffix == ".dat" and p.stat().st_size < 2 ** 22)):
                z.write(p, name)
            else:
                left.append({"file": name, "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
        z.writestr("maps/data/manifest.json", (BASE / "maps/data/manifest.json").read_text(encoding="utf-8"))
        z.writestr("local-files.json", json.dumps(left, indent=1))
    report, corr = (ROOT / "docs/SCIENCE-01-12.md").read_bytes(), (ROOT / "docs/SCIENCE-01-11-clarifications.md").read_bytes()
    with zipfile.ZipFile(out) as z:
        bad, names = z.testzip(), z.namelist()
        leaks = [n for n in names if not n.endswith((".png", ".npz")) and Path.home().name.encode() in z.read(n)]
        for n in names:
            if n.endswith(".json"):
                json.loads(z.read(n))
        same = z.read("SCIENCE-01-12.md") == report and z.read("SCIENCE-01-11-clarifications.md") == corr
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
