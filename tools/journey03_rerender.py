"""JOURNEY-01/03 section 28: re-render a recorded reference frame from a preserved source snapshot (RTX 3050).

1 write a source snapshot of the working tree with the configuration (cosmic_engine/source_snapshot.py)
2 render reference frames from the working tree in a fresh process: scene-linear and 10-bit display SHA-256, GL strings, versions
3 rebuild the tree from the ZIP alone in an empty temporary folder; create a new virtual environment there and copy into it exactly
  the installed packages whose versions the snapshot records (no network: this does not test that the versions can still be obtained)
4 render the same frames with the rebuilt tree, its environment and empty caches; compare every hash, and the regenerated caches
Output: renders/refinements/JOURNEY-01/03/rerender/. Run: python tools/journey03_rerender.py"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, replace
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/JOURNEY-01/03/rerender"
RADII = (150.0, 14.0, 2.0)


def config():
    from cosmic_engine import offline as O
    from journey03_layers import WORKING
    return replace(O.PRESETS["I7-DEV"], width=2048, height=1024, output_bits=10, **WORKING)


def child(path):
    import numpy as np
    from cosmic_engine import offline as O
    cfg = config()
    sha = lambda a: hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    rec = {"digest": cfg.digest(), "gl": {k: r.ctx.info[k] for k in ("GL_VENDOR", "GL_RENDERER", "GL_VERSION")}, "python": sys.version.split()[0], "numpy": np.__version__,
           "source_is_rebuilt_tree": not (ROOT / ".git").exists(), "frames": {}}
    try:
        for R in RADII:
            t = O.film_time_at_radius(R, r.fall, r.timeline)
            rgb, meta = r.render(t, O.Shot("journey", 0.0, cfg.video_minutes * 60))
            rec["frames"][str(R)] = {"t": t, "scene_linear_sha256": sha(r.scene_linear(t, None)), "final_sha256": sha(rgb), "samples": meta["temporal_samples"]}
    finally:
        r.close()
    cache = ROOT / "renders/cache"
    rec["caches"] = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(cache.rglob("*")) if p.is_file()} if cache.exists() else {}
    Path(path).write_bytes(json.dumps(rec, indent=1).encode())


def main():
    from cosmic_engine import source_snapshot as SS
    OUT.mkdir(parents=True, exist_ok=True)
    rec = SS.write(OUT, asdict(config()))
    print("snapshot", rec["file"], rec["files"], "files", "dirty" if rec["git_dirty"] else "clean")
    subprocess.run([sys.executable, __file__, "child", str(OUT / "original.json")], cwd=ROOT, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out = {"snapshot": rec}
    with tempfile.TemporaryDirectory(prefix="rebuild-") as tmp:
        tree, env = Path(tmp) / "tree", Path(tmp) / "venv"
        out["files_different_after_rebuild"] = SS.rebuild(OUT / rec["file"], tree)
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(env)], check=True)
        site = env / "Lib" / "site-packages"
        copied = {}
        for d in metadata.distributions():
            base = Path(d.locate_file("")).resolve()
            for f in d.files or ():
                src = (base / f).resolve()
                if base in src.parents and src.is_file() and "__pycache__" not in src.parts:       # packages only: no scripts, no editable link
                    (site / f).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, site / f)
            copied[d.metadata["Name"]] = d.version
        out["environment"] = {"packages": copied, "source": "copied from the local environment at the recorded versions"}
        py = env / "Scripts/python.exe"
        e = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON") and k != "VIRTUAL_ENV"}
        where = subprocess.run([str(py), "-c", "import numpy, moderngl, sys; print(numpy.__file__.startswith(sys.prefix) and moderngl.__file__.startswith(sys.prefix))"], cwd=tree, env=e, capture_output=True, text=True).stdout.strip()
        out["environment"]["packages_loaded_from_new_environment"] = where == "True"
        out["caches_before"] = (tree / "renders/cache").exists()
        t0 = time.perf_counter()
        p = subprocess.run([str(py), str(tree / "tools/journey03_rerender.py"), "child", str(OUT / "rebuilt.json")], cwd=tree, env=e, capture_output=True, text=True)
        if p.returncode:
            raise RuntimeError(p.stderr[-3000:])
        out["rebuilt_run_s"] = time.perf_counter() - t0
    a, b = (json.loads((OUT / f"{n}.json").read_text()) for n in ("original", "rebuilt"))
    out["digest_equal"], out["gl_equal"] = a["digest"] == b["digest"], a["gl"] == b["gl"]
    out["frames_equal"] = {R: {k: a["frames"][R][k] == b["frames"][R][k] for k in ("scene_linear_sha256", "final_sha256")} for R in a["frames"]}
    out["caches_regenerated_equal"] = {k: a["caches"].get(k) == v for k, v in b["caches"].items()}
    out["ran_from_rebuilt_tree"] = b["source_is_rebuilt_tree"]
    (OUT / "rerender.json").write_bytes(json.dumps(out, indent=1).encode())
    print(json.dumps({k: v for k, v in out.items() if k != "snapshot"}, indent=1))


if __name__ == "__main__":
    child(sys.argv[2]) if sys.argv[1:2] == ["child"] else main()
