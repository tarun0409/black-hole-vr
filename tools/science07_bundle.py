"""SCIENCE-01/07 independent-review bundle: renders/refinements/SCIENCE-01/07/independent-review.zip. Contents: tools/data/science07/BUNDLE-README.txt.
Checked after writing: CRC of every entry, unique paths, the report equal to docs/SCIENCE-01-07.md byte for byte, valid JSON, no local paths,
the patch giving exactly the changed files on a clean export of d74a7ab (the completed /06 state), the enclosed sources equal to those hashed
for the regression (files added or changed after it began are listed), the compact lossless RGB16 evidence decoding exactly. Other arrays
(.npz) and ZIPs stay local, listed in local-files.json.
Run: python tools/science07_bundle.py"""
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

BASE, B.START = ROOT / "renders/refinements/SCIENCE-01/07", "d74a7ab"
SKIP = ("brief/",)
INSIDE = ("analysis/compact-rgb16-",)        # small lossless arrays that go in


def index():
    s = json.loads((BASE / "cpu/summary07.json").read_text(encoding="utf-8"))
    d = json.loads((BASE / "analysis/display07.json").read_text(encoding="utf-8"))
    lines = ["# SCIENCE-01/07 short index", "", "Report: SCIENCE-01-07.md; /06 corrections: SCIENCE-01-06-corrections.md. Code: code/. Evidence: cpu/, maps/, display/, analysis/, regression/.", "",
             "## Linear light over the film (main grid: 21 states, N 768, ds 0.0125; frame means of direct ratios)", "",
             "| Slope | V/P - 1 | E/P - 1 | V/E - 1 | V/E - 1 (ratio of integrals) |", "| ---: | ---: | ---: | ---: | ---: |"]
    for b in ("2.06", "1.5", "1.0", "0.0"):
        f = s["film_main"][b]
        lines.append(f"| {b} | {100 * f['frame_mean']['V/P']:+.4f}% | {100 * f['frame_mean']['E/P']:+.4f}% | {100 * f['frame_mean']['V/E']:+.4f}% | {100 * f['integral_ratio']['V/E']:+.4f}% |")
    lines += ["", "Paired V/E shifts (points): " + ", ".join(f"{k} {v:+.4f}" for k, v in s["shifts_main"].items() if k.startswith("V/E")), "",
              "## RTX display, sphere over 10 codes", "", "| State | V vs E 2.06 | V vs E 1.5 | residual change dD over 10 | dD max (codes) |", "| --- | ---: | ---: | ---: | ---: |"]
    for st, r in d["states"].items():
        lines.append(f"| {st} | {100 * r['matched']['2.06']['volume_vs_es']['over_10']:.3f}% | {100 * r['matched']['1.5']['volume_vs_es']['over_10']:.3f}% | "
                     f"{100 * r['residual']['display']['over_10']:.4f}% | {r['residual']['display']['max']:.1f} |")
    lines += ["", f"Device: {d['runs']['1.5']['renderer']}, {d['runs']['1.5']['driver']}.", ""]
    return "\n".join(lines)


def main():
    out, files, left = BASE / "independent-review.zip", B.changed(), []
    data = B.patch(files)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(ROOT / "tools/data/science07/BUNDLE-README.txt", "README.txt")
        z.writestr("INDEX.md", index())
        z.write(BASE / "brief/SCIENCE-01-07-Codex.md", "brief/SCIENCE-01-07-Codex.md")
        for d in ("SCIENCE-01-07", "SCIENCE-01-06-corrections", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            z.write(ROOT / f"docs/{d}.md", f"{d}.md")
        z.writestr("code/science07-changes.patch", data)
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
            if keep and p.suffix in (".log", ".json", ".csv", ".txt", ".py", ".md", ".sh"):
                z.writestr(name, scrub(p.read_text(encoding="utf-8", errors="replace")))
            elif keep and p.suffix == ".png" and not runner_png:
                z.write(p, name)
            elif keep and p.suffix == ".npz" and name.startswith(INSIDE):
                z.write(p, name)
            else:
                left.append({"file": name, "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
        z.writestr("local-files.json", json.dumps(left, indent=1))
    report = (ROOT / "docs/SCIENCE-01-07.md").read_bytes()
    with zipfile.ZipFile(out) as z:
        bad, names = z.testzip(), z.namelist()
        leaks = [n for n in names if not n.endswith((".png", ".npz")) and Path.home().name.encode() in z.read(n)]
        for n in names:
            if n.endswith(".json"):
                json.loads(z.read(n))
        same = z.read("SCIENCE-01-07.md") == report
        ran = {f.lstrip("*"): h for h, f in (ln.split(None, 1) for ln in z.read("regression/sources.txt").decode().splitlines()[1:])}
        head = z.read("regression/sources.txt").decode().splitlines()[0].strip()
        stale = [f for f in files if f in ran and hashlib.sha256(z.read(f"code/files/{f}")).hexdigest() != ran[f]]
        at_head = {f for f in files if f not in ran and B.git("show", f"{head}:{f}", check=False) == (ROOT / f).read_bytes()}
        new = [f for f in files if f not in ran and f not in at_head]
    import science07_display as SD
    exact = {}
    for n in names:
        if n.startswith(INSIDE):
            exact[n] = (BASE / n).read_bytes() == zipfile.ZipFile(out).read(n) and all(v.dtype.name == "uint16" for v in SD.decode(BASE / n).values())
    ok, why = B.applies(data)
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB", len(names), "entries | CRC", bad or "OK", "| duplicates", len(names) - len(set(names)),
          "| report identical", same, hashlib.sha256(report).hexdigest()[:16], "| path leaks", leaks, "| patch applies to", B.START, ok, why,
          "| regression at", head[:7], "| unchanged since at HEAD", len(at_head), "| changed since the regression", stale, "| added since", new,
          "| compact evidence", exact, "| files kept locally", len(left))


if __name__ == "__main__":
    main()
