"""JOURNEY-01/04 independent-review bundle: renders/refinements/JOURNEY-01/04/independent-review.zip.
Contents: the report and records, the brief's requirement log entry, the JOURNEY-01/03 freeze record, every numerical JSON (settings, clocks,
states, hashes) and raw log (local paths scrubbed), comparison images, native crops (PNG), clips and the code changes as a patch. Left out, and
kept in the folder: float arrays, scene-linear layers and the source snapshot ZIP. The bundle is checked after writing: CRC of every entry, the
report equal to docs/JOURNEY-01-04.md byte for byte, no local paths. Run: python tools/journey04_bundle.py"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from journey01_bundle import jpeg  # noqa: E402
from lens03_bundle import add  # noqa: E402
from temporal03_bundle import scrub  # noqa: E402

BASE = ROOT / "renders/refinements/JOURNEY-01/04"
START = "0b2c368"
CODE = ("cosmic_engine", "tools", "tests")
README = (ROOT / "tools/data/journey04_freeze/BUNDLE-README.txt")


def patch():
    """Tracked changes and new source files against the starting revision, whether or not they are committed yet."""
    out = subprocess.run(["git", "diff", "--no-color", START, "--", *CODE, ":(exclude)tools/data"], cwd=ROOT, capture_output=True, check=True).stdout
    new = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "--", *CODE], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    for f in new:
        if "tools/data/" not in f:
            out += subprocess.run(["git", "diff", "--no-color", "--no-index", "--", "/dev/null", f], cwd=ROOT, capture_output=True).stdout
    return out


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(README, "README.txt")
        for d in ("JOURNEY-01-04", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            add(z, ROOT / f"docs/{d}.md", f"{d}.md")
        z.writestr("code/journey04-changes.patch", patch())
        z.writestr("freeze/journey03.json", scrub((ROOT / "tools/data/journey04_freeze/journey03.json").read_text(encoding="utf-8")))
        for p in sorted(BASE.rglob("*")):
            rel = p.relative_to(BASE)
            if p.is_dir() or p == out or p.suffix in (".npy", ".npz", ".zip") or rel.as_posix() == "freeze/journey03.json":
                continue
            if rel.parts[0] == "rerender" and p.suffix not in (".json", ".log"):
                continue
            if p.suffix in (".log", ".json", ".csv"):
                z.writestr(rel.as_posix(), scrub(p.read_text(encoding="utf-8", errors="replace")))
            elif p.suffix in (".mp4", ".jpg") or (p.suffix == ".png" and rel.parts[0] == "d3"):
                add(z, p, rel.as_posix())
            elif p.suffix == ".png":
                jpeg(z, p, rel.with_suffix(".jpg").as_posix())
    report = (ROOT / "docs/JOURNEY-01-04.md").read_bytes()
    with zipfile.ZipFile(out) as z:
        bad = z.testzip()
        names = z.namelist()
        text = [n for n in names if n.endswith((".json", ".log", ".csv", ".txt", ".md", ".patch"))]
        leaks = [n for n in text if Path.home().name.encode() in z.read(n)]
        same = z.read("JOURNEY-01-04.md") == report
        for n in names:
            if n.endswith(".json"):
                json.loads(z.read(n))
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB", len(names), "entries", "integrity", bad or "OK",
          "report identical", same, "sha256", hashlib.sha256(report).hexdigest()[:16], "path leaks", leaks[:5], "duplicates", len(names) - len(set(names)))


if __name__ == "__main__":
    main()
