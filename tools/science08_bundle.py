"""SCIENCE-01/08 independent-review bundle: renders/refinements/SCIENCE-01/08/independent-review.zip. Contents: tools/data/science08/BUNDLE-README.txt.
Checked after writing: CRC of every entry, unique paths, the report equal to docs/SCIENCE-01-08.md byte for byte, valid JSON, no local paths,
the patch giving exactly the changed files on a clean export of 0b6dade (the completed /07 state), the enclosed sources equal to those hashed
for the regression (files added or changed after it began are listed), the compact lossless RGB16 decoding exactly. Inside, besides text:
the compact RGB16 evidence, the per-ray samples of the base survey at 1.25 r_g and the last frame (reduced to the fields that reconstruct
the no-hit split), PNG views. Other arrays and ZIPs stay local, listed with hashes in local-files.json.
Run: python tools/science08_bundle.py"""
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science02_bundle as B  # noqa: E402
from science05_bundle import manifest  # noqa: E402
from temporal03_bundle import scrub  # noqa: E402

BASE, B.START = ROOT / "renders/refinements/SCIENCE-01/08", "0b6dade"
SKIP = ("brief/", "analysis-superseded", "display/superseded", "maps/basis/", "maps/data/")
RAY_FIELDS = ("w", "alpha", "psi", "plane", "es", "volume", "hyb", "ce", "dark", "occ", "vbefore", "minS", "maxTau", "minDist", "depth", "rhoW",
              "height", "entIn", "entOut", "exIn", "exOut", "thinRow", "missed", "term")


def index():
    s = json.loads((BASE / "cpu/summary08.json").read_text(encoding="utf-8"))
    d = json.loads((BASE / "analysis/display08.json").read_text(encoding="utf-8"))
    lines = ["# SCIENCE-01/08 short index", "", "Report: SCIENCE-01-08.md. Code: code/. Evidence: cpu/, maps/, display/, analysis/, regression/, rays/.", "",
             "## V/E - 1, b = 2.06 (frame means of direct ratios over 27,000 frames; main 21-state grid)", "",
             "| Variant | film | interior frames | last frame | no-hit share of last-frame net |", "| --- | ---: | ---: | ---: | ---: |"]
    for n in ("base", "p3", "p15", "p3m", "p15m", "proper", "rot1", "rot2", "shp", "shm", "combo"):
        f, st = s["film"].get(n), s["states"].get(n, {}).get("last")
        if f and st:
            lines.append(f"| {n} | {100 * f['frame_mean']['V/E']:+.3f}% | {100 * f['interior_frame_mean']['V/E']:+.2f}% | {100 * st['V/E-1']:+.2f}% | {st['nohit_net_share']:.3f} |")
    lines += ["", "## RTX display, sphere over 10 codes", "", "| State | V vs E | V vs E p=1.5 | V vs E p=3 | hybrid vs V | dD p=1.5 |", "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for lab, st in d["states"].items():
        m = st["matched"]
        lines.append(f"| {lab} | {100 * m['volume_vs_es']['over_10']:.3f}% | {100 * m['volume_p15_vs_es_p15']['over_10']:.3f}% | {100 * m['volume_p3_vs_es_p3']['over_10']:.3f}% | "
                     f"{100 * m['hybrid_vs_volume']['over_10']:.3f}% | {100 * st['variants']['p15']['over_10']:.3f}% |")
    lines += ["", f"Device: {d['renderer']}, {d['driver']}.", ""]
    return "\n".join(lines)


def main():
    out, files, left = BASE / "independent-review.zip", B.changed(), []
    data = B.patch(files)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(ROOT / "tools/data/science08/BUNDLE-README.txt", "README.txt")
        z.writestr("INDEX.md", index())
        z.write(BASE / "brief/SCIENCE-01-08-Codex.md", "brief/SCIENCE-01-08-Codex.md")
        for d in ("SCIENCE-01-08", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            z.write(ROOT / f"docs/{d}.md", f"{d}.md")
        z.writestr("code/science08-changes.patch", data)
        z.writestr("code/base-manifest.txt", manifest(B.START, files))
        z.writestr("code/final-manifest.txt", "\n".join(f"{hashlib.sha256((ROOT / f).read_bytes()).hexdigest()}  {f}" for f in files) + "\n")
        for f in files:
            z.write(ROOT / f, f"code/files/{f}")
        for lab in ("1.25rg", "last"):
            src = BASE / f"cpu/surveys/base-{lab}-rays.npz"
            with np.load(src) as r:
                keep = {k: (r[k].astype(np.float32) if k in ("alpha", "psi", "minS", "maxTau", "minDist", "depth") else r[k]) for k in RAY_FIELDS}
            buf = io.BytesIO()
            np.savez_compressed(buf, **keep)
            z.writestr(f"rays/base-{lab}-rays.npz", buf.getvalue())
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
            elif keep and p.suffix == ".npz" and name.startswith("analysis/compact-rgb16-"):
                z.write(p, name)
            else:
                left.append({"file": name, "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
        for name in ("maps/data/manifest.json",):
            z.writestr(name, (BASE / name).read_text(encoding="utf-8"))
        z.writestr("local-files.json", json.dumps(left, indent=1))
    report = (ROOT / "docs/SCIENCE-01-08.md").read_bytes()
    with zipfile.ZipFile(out) as z:
        bad, names = z.testzip(), z.namelist()
        leaks = [n for n in names if not n.endswith((".png", ".npz")) and Path.home().name.encode() in z.read(n)]
        for n in names:
            if n.endswith(".json"):
                json.loads(z.read(n))
        same = z.read("SCIENCE-01-08.md") == report
        ran = {f.lstrip("*"): h for h, f in (ln.split(None, 1) for ln in z.read("regression/sources.txt").decode().splitlines()[1:])}
        head = z.read("regression/sources.txt").decode().splitlines()[0].strip()
        stale = [f for f in files if f in ran and hashlib.sha256(z.read(f"code/files/{f}")).hexdigest() != ran[f]]
        at_head = {f for f in files if f not in ran and B.git("show", f"{head}:{f}", check=False) == (ROOT / f).read_bytes()}
        new = [f for f in files if f not in ran and f not in at_head]
        exact = {}
        import science08_display as SD
        for n in names:
            if n.startswith("analysis/compact-rgb16-"):
                exact[n] = z.read(n) == (BASE / n).read_bytes() and all(v.dtype.name == "uint16" for v in SD.decode(BASE / n).values())
    ok, why = B.applies(data)
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB", len(names), "entries | CRC", bad or "OK", "| duplicates", len(names) - len(set(names)),
          "| report identical", same, hashlib.sha256(report).hexdigest()[:16], "| path leaks", leaks, "| patch applies to", B.START, ok, why,
          "| regression at", head[:7], "| unchanged since at HEAD", len(at_head), "| changed since the regression", stale, "| added since", new,
          "| compact evidence", exact, "| files kept locally", len(left))


if __name__ == "__main__":
    main()
