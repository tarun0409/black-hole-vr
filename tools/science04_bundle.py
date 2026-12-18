"""SCIENCE-01/04 independent-review bundle: renders/refinements/SCIENCE-01/04/independent-review.zip. Contents: BUNDLE-README.txt. Checked after
writing: CRC of every entry, unique paths, the report equal to docs/SCIENCE-01-04.md byte for byte, valid JSON, no local paths, the patch giving
exactly these files on a clean export of 0ea47db, and the enclosed sources equal to those hashed for the regression (files added after it began
are listed). Arrays (.npz, .npy) and the reviewer's own /03 material stay local; local-files.json lists them with hashes.
Run: python tools/science04_bundle.py"""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science02_bundle as B  # noqa: E402
from temporal03_bundle import scrub  # noqa: E402

BASE, B.START = ROOT / "renders/refinements/SCIENCE-01/04", "0ea47db"
SKIP = ("review-of-03/", "compare/superseded-old-reference/", "native-attempt1/")


def main():
    out, files, left = BASE / "independent-review.zip", B.changed(), []
    data = B.patch(files)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(ROOT / "tools/data/science04_freeze/BUNDLE-README.txt", "README.txt")
        for d in ("SCIENCE-01-04", "SCIENCE-01-03", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            z.write(ROOT / f"docs/{d}.md", f"{d}.md")
        z.writestr("code/science04-changes.patch", data)
        for f in files:
            if "tools/data/" not in f:
                z.write(ROOT / f, f"code/files/{f}")
        z.writestr("freeze/combined.json", scrub((ROOT / "tools/data/science04_freeze/combined.json").read_text(encoding="utf-8")))
        for p in sorted(BASE.rglob("*")):
            name = p.relative_to(BASE).as_posix()
            if p.is_dir() or p == out:
                continue
            keep = not name.startswith(SKIP) or (name.startswith("native-attempt1/") and p.suffix in (".log", ".json"))
            if keep and p.suffix in (".log", ".json", ".csv", ".txt"):
                z.writestr(name, scrub(p.read_text(encoding="utf-8", errors="replace")))
            elif keep and p.suffix == ".png":
                z.write(p, name)
            else:
                left.append({"file": name, "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
        z.writestr("local-files.json", json.dumps(left, indent=1))
    report = (ROOT / "docs/SCIENCE-01-04.md").read_bytes()
    with zipfile.ZipFile(out) as z:
        bad, names = z.testzip(), z.namelist()
        leaks = [n for n in names if not n.endswith(".png") and Path.home().name.encode() in z.read(n)]
        for n in names:
            if n.endswith(".json"):
                json.loads(z.read(n))
        same = z.read("SCIENCE-01-04.md") == report
        ran = {f.lstrip("*"): h for h, f in (ln.split(None, 1) for ln in z.read("regression/sources.txt").decode().splitlines()[1:])}
        after = dict(ln.rsplit(": ", 1) for ln in z.read("regression/sources-after.txt").decode().splitlines() if ln.strip())  # sha256sum -c
        stale = [f for f in files if f in ran and hashlib.sha256(z.read(f"code/files/{f}") if "tools/data/" not in f else (ROOT / f).read_bytes()).hexdigest() != ran[f]]
        head = z.read("regression/sources.txt").decode().splitlines()[0].strip()
        at_head = {f for f in files if f not in ran and B.git("show", f"{head}:{f}", check=False) == (ROOT / f).read_bytes()}
        new = [f for f in files if f not in ran and f not in at_head]
    ok, why = B.applies(data)
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB", len(names), "entries | CRC", bad or "OK", "| duplicates", len(names) - len(set(names)),
          "| report identical", same, hashlib.sha256(report).hexdigest()[:16], "| path leaks", leaks, "| patch applies to", B.START, ok, why,
          "| sources rechecked OK after", set(after) == set(ran) and set(after.values()) == {"OK"}, "| committed at", head[:7], len(at_head), "| changed since the regression", stale, "| added since", new, "| files kept locally", len(left))


if __name__ == "__main__":
    main()
