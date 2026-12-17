"""SCIENCE-01/03 independent-review bundle: renders/refinements/SCIENCE-01/03/independent-review.zip. Contents: BUNDLE-README.txt. Checked after
writing: CRC of every entry, unique paths, the report equal to docs/SCIENCE-01-03.md byte for byte, valid JSON, no local paths, the patch giving
exactly these files on a clean export of d145a22, and the enclosed sources equal to those hashed for the regression. Run: python tools/science03_bundle.py"""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science02_bundle as B  # noqa: E402
from temporal03_bundle import scrub  # noqa: E402

BASE, B.START = ROOT / "renders/refinements/SCIENCE-01/03", "d145a22"


def main():
    out, files, left = BASE / "independent-review.zip", B.changed(), []
    data = B.patch(files)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(ROOT / "tools/data/science03_freeze/BUNDLE-README.txt", "README.txt")
        for d in ("SCIENCE-01-03", "SCIENCE-01-02", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            z.write(ROOT / f"docs/{d}.md", f"{d}.md")
        z.writestr("code/science03-changes.patch", data)
        for f in files:
            if "tools/data/" not in f:
                z.write(ROOT / f, f"code/files/{f}")
        for d, n in (("science01", "i8"), ("science02", "pivot"), ("science03", "later")):
            z.writestr(f"freeze/{n}.json", scrub((ROOT / f"tools/data/{d}_freeze/{n}.json").read_text(encoding="utf-8")))
        for p in sorted(BASE.rglob("*")):
            name = p.relative_to(BASE).as_posix()
            if p.is_dir() or p == out:
                continue
            if p.suffix in (".log", ".json", ".csv", ".txt"):
                z.writestr(name, scrub(p.read_text(encoding="utf-8", errors="replace")))
            elif p.suffix == ".png":
                z.write(p, name)
            else:
                left.append({"file": name, "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
        z.writestr("local-files.json", json.dumps(left, indent=1))
    report = (ROOT / "docs/SCIENCE-01-03.md").read_bytes()
    with zipfile.ZipFile(out) as z:
        bad, names = z.testzip(), z.namelist()
        leaks = [n for n in names if not n.endswith(".png") and Path.home().name.encode() in z.read(n)]
        for n in names:
            if n.endswith(".json"):
                json.loads(z.read(n))
        same = z.read("SCIENCE-01-03.md") == report
        ran = {f.lstrip("*"): h for h, f in (ln.split(None, 1) for ln in z.read("regression/sources.txt").decode().splitlines()[1:])}
        stale = [f for f in files if f in ran and hashlib.sha256(z.read(f"code/files/{f}") if "tools/data/" not in f else (ROOT / f).read_bytes()).hexdigest() != ran[f]]
        new = [f for f in files if f not in ran]
    ok, why = B.applies(data)
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB", len(names), "entries | CRC", bad or "OK", "| duplicates", len(names) - len(set(names)), "| report identical", same, hashlib.sha256(report).hexdigest()[:16],
          "| path leaks", leaks, "| patch applies to", B.START, ok, why, "| changed since the regression", stale, "| added since", new, "| files kept locally", len(left))


if __name__ == "__main__":
    main()
