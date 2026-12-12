"""TEMPORAL-01/01 section 26: are the pyglet teardown exceptions in the GL regression log harmless, or a leak?
Six OfflineRenderer instances (I6-REF at 1024 x 512) are created, used for one frame and closed in one process. After each:
VRAM in use (nvidia-smi), the process's committed memory, its GDI and USER handle counts and thread count, the number of live
pyglet GL objects, and every exception raised in a __del__ (sys.unraisablehook), with where it came from.
Run from the project venv: python tools/temporal01_teardown.py"""
import ctypes
import gc
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import offline as O  # noqa: E402

caught = []
sys.unraisablehook = lambda u: caught.append({"object": repr(u.object)[:120], "error": f"{type(u.exc_value).__name__}: {str(u.exc_value)[:120]}"})


def vram():
    return int(subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout.split()[0])


def process():
    k32, u32 = ctypes.windll.kernel32, ctypes.windll.user32
    h = k32.GetCurrentProcess()
    class C(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [(f"v{k}", ctypes.c_size_t) for k in range(8)]
    c = C(); c.cb = ctypes.sizeof(c); ctypes.windll.psapi.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb)
    return {"committed_mib": c.v6 / 2 ** 20, "gdi": u32.GetGuiResources(h, 0), "user": u32.GetGuiResources(h, 1)}


def pyglet_objects():
    import pyglet.graphics.shader as S
    import pyglet.graphics.vertexbuffer as V
    return sum(isinstance(o, (S.ShaderProgram, V.BufferObject)) for o in gc.get_objects())


def main(mode):
    rows = [{"stage": "start", "vram_mib": vram(), **process()}]
    cfg = replace(O.PRESETS["I6-REF"], width=1024, height=512)
    for k in range(6):
        r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
        r.render(13682 / 60.0, O.Shot("film", 0.0, O.FILM_SECONDS))
        live = pyglet_objects()
        r.close()
        before = len(caught)
        del r
        gc.collect()
        rows.append({"stage": f"after instance {k + 1}", "vram_mib": vram(), "pyglet_gl_objects_while_open": live,
                     "pyglet_gl_objects_after": pyglet_objects(), "del_exceptions_this_round": len(caught) - before, **process()})
        print(rows[-1], flush=True)
    out = ROOT / "renders/refinements/TEMPORAL-01/01/regression" / f"gl-teardown-{mode}.json"
    out.write_text(json.dumps({"rows": rows, "exceptions": caught[:20], "exception_count": len(caught)}, indent=1))
    print("exceptions", len(caught), caught[:4])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "before")
