"""SCIENCE-01/06 independent-review bundle: renders/refinements/SCIENCE-01/06/independent-review.zip. Contents: tools/data/science06/BUNDLE-README.txt.
Checked after writing: CRC of every entry, unique paths, the report equal to docs/SCIENCE-01-06.md byte for byte, valid JSON, no local paths,
the patch giving exactly the changed files on a clean export of ab9d18e (the reviewed /05 state), the enclosed sources equal to those hashed
for the regression (files added or changed after it began are listed). Large arrays (.npz) and ZIPs stay local, listed in local-files.json.
Run: python tools/science06_bundle.py"""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science02_bundle as B  # noqa: E402
from science05_bundle import manifest  # noqa: E402
from temporal03_bundle import scrub  # noqa: E402

BASE, B.START = ROOT / "renders/refinements/SCIENCE-01/06", "ab9d18e"
SKIP = ("brief/",)


def index():
    a = json.loads((BASE / "analysis/analysis.json").read_text(encoding="utf-8"))
    f = json.loads((BASE / "cpu/film-estimates.json").read_text(encoding="utf-8"))
    lines = ["# SCIENCE-01/06 short index", "", "Report: SCIENCE-01-06.md. Code: code/. Evidence: cpu/, display/, analysis/, regression/.", "",
             "## Linear light over the film (frame means)", "", "| Grid | distributed vs plane | surface vs plane | distributed vs surface |", "| --- | ---: | ---: | ---: |"]
    for k in ("main", "dense", "fine"):
        m = f[k]["frame_mean"]
        lines.append(f"| {k} ({f[k]['states']} states) | {100 * m['volume_vs_plane']:+.2f}% | {100 * m['es_vs_plane']:+.2f}% | {100 * m['volume_vs_es']:+.2f}% |")
    lines += ["", "## RTX display, sphere over 10 codes (matched)", "", "| State | distributed-plane | surface-plane | distributed-surface | CPU plane vs GPU plane |", "| --- | ---: | ---: | ---: | ---: |"]
    for s, r in a["states"].items():
        m = r["metrics"]
        lines.append(f"| {s} | {100 * m['volume_vs_plane']['over_10']:.2f}% | {100 * m['es_vs_plane']['over_10']:.2f}% | {100 * m['volume_vs_es']['over_10']:.2f}% | {100 * m['plane_vs_original']['over_10']:.2f}% |")
    lines += ["", f"Device: {a['renderer']}, {a['driver']}.", ""]
    return "\n".join(lines)


def main():
    out, files, left = BASE / "independent-review.zip", B.changed(), []
    data = B.patch(files)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(ROOT / "tools/data/science06/BUNDLE-README.txt", "README.txt")
        z.writestr("INDEX.md", index())
        with zipfile.ZipFile(BASE / "brief/SCIENCE-01-06-Local-Codex.zip") as b:
            z.writestr("brief/LOCAL-CODEX.md", b.read("LOCAL-CODEX.md"))
        for d in ("SCIENCE-01-06", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            z.write(ROOT / f"docs/{d}.md", f"{d}.md")
        z.writestr("code/science06-changes.patch", data)
        z.writestr("code/base-manifest.txt", manifest(B.START, files))
        z.writestr("code/final-manifest.txt", "\n".join(f"{hashlib.sha256((ROOT / f).read_bytes()).hexdigest()}  {f}" for f in files) + "\n")
        for f in files:
            z.write(ROOT / f, f"code/files/{f}")
        for p in sorted(BASE.rglob("*")):
            name = p.relative_to(BASE).as_posix()
            if p.is_dir() or p == out:
                continue
            keep = not name.startswith(SKIP)
            if keep and p.suffix in (".log", ".json", ".csv", ".txt", ".py", ".md"):
                z.writestr(name, scrub(p.read_text(encoding="utf-8", errors="replace")))
            elif keep and p.suffix == ".png":
                z.write(p, name)
            else:
                left.append({"file": name, "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
        z.writestr("local-files.json", json.dumps(left, indent=1))
    report = (ROOT / "docs/SCIENCE-01-06.md").read_bytes()
    with zipfile.ZipFile(out) as z:
        bad, names = z.testzip(), z.namelist()
        leaks = [n for n in names if not n.endswith(".png") and Path.home().name.encode() in z.read(n)]
        for n in names:
            if n.endswith(".json"):
                json.loads(z.read(n))
        same = z.read("SCIENCE-01-06.md") == report
        ran = {f.lstrip("*"): h for h, f in (ln.split(None, 1) for ln in z.read("regression/sources.txt").decode().splitlines()[1:])}
        head = z.read("regression/sources.txt").decode().splitlines()[0].strip()
        stale = [f for f in files if f in ran and hashlib.sha256(z.read(f"code/files/{f}")).hexdigest() != ran[f]]
        at_head = {f for f in files if f not in ran and B.git("show", f"{head}:{f}", check=False) == (ROOT / f).read_bytes()}
        new = [f for f in files if f not in ran and f not in at_head]
    ok, why = B.applies(data)
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB", len(names), "entries | CRC", bad or "OK", "| duplicates", len(names) - len(set(names)),
          "| report identical", same, hashlib.sha256(report).hexdigest()[:16], "| path leaks", leaks, "| patch applies to", B.START, ok, why,
          "| regression at", head[:7], "| unchanged since at HEAD", len(at_head), "| changed since the regression", stale, "| added since", new,
          "| files kept locally", len(left))


if __name__ == "__main__":
    main()
