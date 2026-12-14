"""TEMPORAL-01/03 section 4: which part of a garbage collection after test_schwarzschild's pattern breaks the next draw.

Child modes (Python's automatic GC disabled; test_schwarzschild's window leaked; then the minimal VAO of
temporal03_glrepro in a new standalone context, a forced collection, and the draw):
  plain        gc.collect() as is (crashes: temporal03_glrepro schw-gc-draw-small)
  saveall      gc.set_debug(DEBUG_SAVEALL): finalizers run but the collected objects are kept, not deallocated
  before       the collection made before the new context and its objects exist
  types        the collected objects' types, from a DEBUG_SAVEALL collection, written to stdout (no draw)
Parent: 3 processes per mode; exit status (0xC0000005: access violation).
Run from the project venv: python tools/temporal03_glgc.py [MODE ...]"""
import collections
import gc
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/TEMPORAL-01/03/gl-crash"


def child(mode):
    import temporal03_glrepro as R
    gc.disable()
    gc.collect()
    R.leak_schwarzschild()
    out = {"mode": mode}
    if mode == "before":
        out["collected"] = gc.collect()
    if mode in ("saveall", "types"):
        gc.set_debug(gc.DEBUG_SAVEALL)
    if mode == "types":
        out["collected"] = gc.collect()
        c = collections.Counter(f"{type(o).__module__}.{type(o).__qualname__}" for o in gc.garbage)
        out["types"] = dict(c.most_common(25))
        print(json.dumps(out), flush=True)
        return
    s, vao, fbo = R.minimal()
    if mode != "before":
        out["collected"] = gc.collect()
    print(json.dumps(out), flush=True)
    out["pixel"] = R.draw(fbo, vao)
    print(json.dumps(out), flush=True)


def main(modes):
    res = {}
    for m in modes or ("plain", "saveall", "before", "types"):
        rows = []
        for _ in range(1 if m == "types" else 3):
            p = subprocess.run([sys.executable, "-X", "faulthandler", __file__, "--child", m], capture_output=True, text=True, cwd=ROOT)
            last = [ln for ln in p.stdout.splitlines() if ln.startswith("{")]
            rows.append({"exit_hex": f"{p.returncode & 0xFFFFFFFF:#010x}", "last": json.loads(last[-1]) if last else None,
                         "stderr_tail": p.stderr[-800:]})
        res[m] = rows
        print(m, [r["exit_hex"] for r in rows], json.dumps(rows[-1]["last"])[:600], flush=True)
    (OUT / "glgc.json").write_bytes(json.dumps(res, indent=1).encode())


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--child":
        child(sys.argv[2])
    else:
        main(sys.argv[1:])
