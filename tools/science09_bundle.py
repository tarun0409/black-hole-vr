"""SCIENCE-01/09 independent-review bundle: renders/refinements/SCIENCE-01/09/independent-review.zip. Contents: tools/data/science09/BUNDLE-README.txt.
Checked after writing: CRC of every entry, unique paths, the report and the /08 corrections equal to docs/ byte for byte, valid JSON, no local
paths, the patch giving exactly the changed files on a clean export of cdd021b (the completed /08 state), the enclosed sources equal to those
hashed for the regression, the compact lossless RGB16 decoding exactly, and the standalone reconstruction script running on the bundle.
Large arrays (per-ray pair files, map bases and data, the runner's ZIP) stay local, listed with hashes in local-files.json.
Run: python tools/science09_bundle.py"""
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

BASE, B.START = ROOT / "renders/refinements/SCIENCE-01/09", "cdd021b"
SKIP = ("brief/", "cpu/pairs/", "cpu/test/", "maps/basis/", "maps/data/", "cpu/models/")
TEXT = (".log", ".json", ".csv", ".txt", ".py", ".md", ".sh")


def index():
    s = json.loads((BASE / "tables/summary09.json").read_text(encoding="utf-8"))
    lines = ["# SCIENCE-01/09 short index", "", "Report: SCIENCE-01-09.md. /08 corrections: SCIENCE-01-08-corrections.md. Code: code/. Tables: tables/ "
             "(state integrals, frames, summary). Reconstruct: python reconstruct.py . (NumPy only).", "",
             "## Film: change of the frame mean of V/E - 1 against the baseline (percentage points)", "", "| Case | d fm V/E | d integrated V/E | d strict interior V/E |",
             "| --- | ---: | ---: | ---: |"]
    for n, c in s["film_changes"].items():
        lines.append(f"| {n} | {100 * c['frame_mean_V/E']:+.4f} | {100 * c['integral_V/E']:+.4f} | {100 * c['interior_frame_mean_V/E']:+.4f} |")
    if (BASE / "analysis/display09.json").exists():
        d = json.loads((BASE / "analysis/display09.json").read_text(encoding="utf-8"))
        lines += ["", "## RTX display, sphere over 10 codes", "", "| State | V vs E | dV inner 1 | dE inner 1 | dV outer 20 | dE outer 20 | dD inner 1 | dD outer 20 | dD both |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for lab, st in d["states"].items():
            m, r = st["matched"], st["residual"]
            lines.append(f"| {lab} | {100 * m['volume_vs_es']['over_10']:.4f}% | {100 * m['volume_ti1_vs_volume']['over_10']:.4f}% | {100 * m['es_ti1_vs_es']['over_10']:.4f}% | "
                         f"{100 * m['volume_to20_vs_volume']['over_10']:.4f}% | {100 * m['es_to20_vs_es']['over_10']:.4f}% | {100 * r['ti1']['over_10']:.4f}% | "
                         f"{100 * r['to20']['over_10']:.4f}% | {100 * r['tio']['over_10']:.4f}% |")
        lines += ["", f"Device: {d['renderer']}, {d['driver']}.", ""]
    return "\n".join(lines)


def main():
    out, files, left = BASE / "independent-review.zip", B.changed(), []
    data = B.patch(files)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(ROOT / "tools/data/science09/BUNDLE-README.txt", "README.txt")
        z.writestr("INDEX.md", index())
        z.write(BASE / "brief/SCIENCE-01-09-Codex.md", "brief/SCIENCE-01-09-Codex.md")
        for d in ("SCIENCE-01-09", "SCIENCE-01-08-corrections", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            z.write(ROOT / f"docs/{d}.md", f"{d}.md")
        z.write(ROOT / "tools/science09/reconstruct.py", "reconstruct.py")
        z.writestr("code/science09-changes.patch", data)
        z.writestr("code/base-manifest.txt", manifest(B.START, files))
        z.writestr("code/final-manifest.txt", "\n".join(f"{hashlib.sha256((ROOT / f).read_bytes()).hexdigest()}  {f}" for f in files) + "\n")
        for f in files:
            z.write(ROOT / f, f"code/files/{f}")
        z.write(BASE / "cpu/models/edges.json", "cpu/models/edges.json")
        for p in sorted(BASE.rglob("*")):
            name = p.relative_to(BASE).as_posix()
            if p.is_dir() or p == out or name == "cpu/models/edges.json":
                continue
            keep = not name.startswith(SKIP)
            runner_png = name.startswith("display/") and p.suffix == ".png"
            if keep and p.suffix in TEXT:
                z.writestr(name, scrub(p.read_text(encoding="utf-8", errors="replace")))
            elif keep and p.suffix == ".png" and not runner_png:
                z.write(p, name)
            elif keep and p.suffix == ".npz" and name.startswith(("analysis/compact-rgb16-", "cpu/probes/")):
                z.write(p, name)
            else:
                left.append({"file": name, "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
        z.writestr("maps/data/manifest.json", (BASE / "maps/data/manifest.json").read_text(encoding="utf-8"))
        z.writestr("local-files.json", json.dumps(left, indent=1))
    report, corr = (ROOT / "docs/SCIENCE-01-09.md").read_bytes(), (ROOT / "docs/SCIENCE-01-08-corrections.md").read_bytes()
    with zipfile.ZipFile(out) as z:
        bad, names = z.testzip(), z.namelist()
        leaks = [n for n in names if not n.endswith((".png", ".npz")) and Path.home().name.encode() in z.read(n)]
        for n in names:
            if n.endswith(".json"):
                json.loads(z.read(n))
        same = z.read("SCIENCE-01-09.md") == report and z.read("SCIENCE-01-08-corrections.md") == corr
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
          "| report+corrections identical", same, hashlib.sha256(report).hexdigest()[:16], "| path leaks", leaks, "| patch applies to", B.START, ok, why,
          "| regression at", head[:7], "| unchanged since at HEAD", len(at_head), "| changed since the regression", stale, "| added since", new,
          "| compact evidence", exact, "| reconstruct exit", rec.returncode, "| files kept locally", len(left))


if __name__ == "__main__":
    main()
