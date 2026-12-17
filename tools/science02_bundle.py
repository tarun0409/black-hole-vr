"""SCIENCE-01/02 independent-review bundle: renders/refinements/SCIENCE-01/02/independent-review.zip. Contents: BUNDLE-README.txt. Checked after
writing: CRC of every entry, unique paths, the report equal to docs/SCIENCE-01-02.md byte for byte, valid JSON, no local paths, the patch applying to
1912740, the horizon crop giving its recorded numbers, and the enclosed source files equal to those hashed for the regression. Run: python tools/science02_bundle.py"""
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

BASE = ROOT / "renders/refinements/SCIENCE-01/02"
START = "1912740"
CROP = "compare/horizon-crop.npz"          # the only array inside: small, lossless, recomputable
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


def manifest(path):
    """The stored identity of an array that stays on this computer."""
    import numpy as np
    if path.suffix == ".npz":
        with np.load(path) as z:
            for key in ("manifest", "note"):
                if key in z.files:
                    return {"manifest": json.loads(scrub(str(z[key])))}
    return {}


def recompute(data):
    """What README.txt tells the reviewer to do, with nothing but NumPy."""
    import io
    import numpy as np
    z = np.load(io.BytesIO(data))
    note, q = json.loads(str(z["note"])), z["inner_second"]
    y = lambda k: (z[k].astype(np.float64) @ np.array(note["luma"]))[q]
    flat = y("flat")
    w = z["solid_angle"][q] * flat
    w, ref, out = w / w.sum(), y("reference_half") / flat, {}
    for m, want in note["expected_light_weighted"].items():
        got = np.sqrt((w * (y(m) / flat - ref) ** 2).sum()) / np.sqrt((w * (ref - (w * ref).sum()) ** 2).sum())
        assert abs(got - want) < 1e-9, (m, got, want)
        out[m] = round(float(got), 4)
    return out


def main():
    out, files, left = BASE / "independent-review.zip", changed(), []
    data = patch(files)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(ROOT / "tools/data/science02_freeze/BUNDLE-README.txt", "README.txt")
        for d in ("SCIENCE-01-02", "SCIENCE-01-01", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            add(z, ROOT / f"docs/{d}.md", f"{d}.md")
        z.writestr("code/science02-changes.patch", data)
        for f in files:
            if "tools/data/" not in f:
                z.write(ROOT / f, f"code/files/{f}")
        for d, n in (("science01", "i8"), ("science02", "pivot")):
            z.writestr(f"freeze/{n}.json", scrub((ROOT / f"tools/data/{d}_freeze/{n}.json").read_text(encoding="utf-8")))
        z.write(BASE / CROP, CROP)
        for p in sorted(BASE.rglob("*")):
            name = p.relative_to(BASE).as_posix()
            if p.is_dir() or p == out:
                continue
            if p.suffix in (".npy", ".npz"):
                if name != CROP:
                    left.append({"file": name, "bytes": p.stat().st_size, **manifest(p)})
            elif p.suffix in (".log", ".json", ".csv", ".txt"):
                z.writestr(name, scrub(p.read_text(encoding="utf-8", errors="replace")))
            elif p.suffix == ".mp4":
                add(z, p, name)
            elif p.suffix == ".png":
                if p.name.startswith("native-"):
                    z.write(p, name)                       # 8K-density crops stay lossless
                else:
                    jpeg(z, p, name[:-4] + ".jpg")
        z.writestr("local-arrays.json", json.dumps(left, indent=1))
    report = (ROOT / "docs/SCIENCE-01-02.md").read_bytes()
    with zipfile.ZipFile(out) as z:
        bad, names = z.testzip(), z.namelist()
        text = [n for n in names if n.endswith((".json", ".log", ".csv", ".txt", ".md", ".patch", ".py", ".frag", ".glsl"))]
        leaks = [n for n in text if Path.home().name.encode() in z.read(n)]
        for n in names:
            if n.endswith(".json"):
                json.loads(z.read(n))
        same = z.read("SCIENCE-01-02.md") == report
        ran = {f.lstrip("*"): h for h, f in (ln.split(None, 1) for ln in (BASE / "regression/sources.txt").read_text().splitlines()[1:])}
        stale = [f for f in files if f in ran and hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != ran[f]]
        new = [f for f in files if f not in ran]
        crop = recompute(z.read(CROP))
    ok, why = applies(data)
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB", len(names), "entries | CRC", bad or "OK", "| duplicates", len(names) - len(set(names)), "| report identical", same,
          hashlib.sha256(report).hexdigest()[:16], "| path leaks", leaks, "| patch applies to", START, ok, why, "| changed since the regression", stale, "| added since", new, "| crop", crop, "| arrays kept locally", len(left))


if __name__ == "__main__":
    main()
