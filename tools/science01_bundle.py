"""SCIENCE-01/01 independent-review bundle: renders/refinements/SCIENCE-01/01/independent-review.zip. Contents: BUNDLE-README.txt. Checked after
writing: CRC of every entry, unique paths, the report equal to docs/SCIENCE-01-01.md byte for byte, valid JSON, no local paths, the patch applying to
5204ca7, and the enclosed source files equal to those hashed for the regression. Run: python tools/science01_bundle.py"""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from journey01_bundle import jpeg  # noqa: E402
from lens03_bundle import add  # noqa: E402
from temporal03_bundle import scrub  # noqa: E402

BASE = ROOT / "renders/refinements/SCIENCE-01/01"
V2 = ROOT / "renders/refinements/JOURNEY-01/04/present-v2"
START = "5204ca7"
CODE = ("cosmic_engine", "tools", "tests")


def git(*a, **k):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, check=k.pop("check", True), **k).stdout


def changed():
    tracked = git("diff", "--name-only", START, "--", *CODE).decode().split()
    return sorted({*tracked, *git("ls-files", "--others", "--exclude-standard", "--", *CODE).decode().split()})


def patch(files):
    """Against the starting revision whether or not the files are committed yet."""
    old = set(git("ls-tree", "-r", "--name-only", START).decode().splitlines())
    out = git("diff", "--no-color", "--binary", START, "--", *[f for f in files if f in old])
    for f in files:
        if f not in old and "tools/data/" not in f:
            out += git("diff", "--no-color", "--no-index", "--", "/dev/null", f, check=False)
    return out


def applies(data):
    """The patch on a clean export of START gives exactly the present files."""
    with tempfile.TemporaryDirectory() as tmp:
        tar = git("archive", START)
        subprocess.run(["tar", "-x", "-C", tmp], input=tar, check=True)
        p = Path(tmp) / "x.patch"
        p.write_bytes(data)
        subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
        r = subprocess.run(["git", "apply", "--whitespace=nowarn", "x.patch"], cwd=tmp, capture_output=True, text=True)
        return r.returncode == 0 and all((Path(tmp) / f).read_bytes() == (ROOT / f).read_bytes() for f in changed() if "tools/data/" not in f), r.stderr[:300]


def main():
    out, files = BASE / "independent-review.zip", changed()
    data = patch(files)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(ROOT / "tools/data/science01_freeze/BUNDLE-README.txt", "README.txt")
        for d in ("SCIENCE-01-01", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            add(z, ROOT / f"docs/{d}.md", f"{d}.md")
        z.writestr("code/science01-changes.patch", data)
        for f in files:
            if "tools/data/" not in f:
                z.write(ROOT / f, f"code/files/{f}")
        z.writestr("freeze/i8.json", scrub((ROOT / "tools/data/science01_freeze/i8.json").read_text(encoding="utf-8")))
        for base, prefix in ((BASE, ""), (V2, "i8/present-v2/")):
            for p in sorted(base.rglob("*")):
                rel = p.relative_to(base)
                if p.is_dir() or p == out or p.suffix in (".npy", ".npz", ".zip"):
                    continue
                name = prefix + rel.as_posix()
                if p.suffix in (".log", ".json", ".csv", ".txt"):
                    z.writestr(name, scrub(p.read_text(encoding="utf-8", errors="replace")))
                elif p.suffix == ".mp4":
                    add(z, p, name)
                elif p.suffix == ".png":
                    jpeg(z, p, name[:-4] + ".jpg")
    report = (ROOT / "docs/SCIENCE-01-01.md").read_bytes()
    with zipfile.ZipFile(out) as z:
        bad, names = z.testzip(), z.namelist()
        text = [n for n in names if n.endswith((".json", ".log", ".csv", ".txt", ".md", ".patch", ".py", ".frag", ".glsl"))]
        leaks = [n for n in text if Path.home().name.encode() in z.read(n)]
        for n in names:
            if n.endswith(".json"):
                json.loads(z.read(n))
        same = z.read("SCIENCE-01-01.md") == report
        ran = {f.lstrip("*"): h for h, f in (ln.split(None, 1) for ln in (BASE / "regression/sources.txt").read_text().splitlines()[1:])}
        stale = [f for f in files if f in ran and hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != ran[f]]
        new = [f for f in files if f not in ran]
    ok, why = applies(data)
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB", len(names), "entries | CRC", bad or "OK", "| duplicates", len(names) - len(set(names)), "| report identical", same,
          hashlib.sha256(report).hexdigest()[:16], "| path leaks", leaks, "| patch applies to", START, ok, why, "| changed since the regression", stale, "| added since", new)


if __name__ == "__main__":
    main()
