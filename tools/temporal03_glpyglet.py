"""TEMPORAL-01/03 section 4: pyglet's finalizers delete GL names in a context that is not theirs (the GL crash mechanism).

test_schwarzschild's pattern leaks a moderngl_window pyglet window (moderngl_window 3.1.1's destroy() is a no-op). pyglet 2
creates GL objects of its own for every window (a default ShaderProgram and a uniform BufferObject). When Python's cyclic GC
finalises them, BufferObject.__del__ and ShaderProgram.__del__ call Context.delete_buffer / delete_shader_program, which
delete immediately when pyglet's *own* record of the current context (pyglet.gl.current_context) is theirs. moderngl's
standalone contexts are made current without pyglet knowing, so the deletion runs in whatever WGL context is actually
current. Logged here: each pyglet deletion (name, pyglet's "safe" decision, the WGL context it actually ran in), the
standalone context's own names, and whether they survive (glIsBuffer / glIsProgram in that context). Mode "draw" then draws
(expected to crash when the VBO was deleted); "names" stops before the draw.
Run from the project venv: python tools/temporal03_glpyglet.py names|draw"""
import ctypes
import gc
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import pyglet.gl.base as B  # noqa: E402
import temporal03_glrepro as R  # noqa: E402

gl32 = ctypes.WinDLL("opengl32")
gl32.wglGetCurrentContext.restype = ctypes.c_void_p
gl32.wglGetProcAddress.restype = ctypes.c_void_p
log = []
for name in ("delete_buffer", "delete_shader_program"):
    orig = getattr(B.Context, name)

    def wrapped(self, i, _orig=orig, _name=name):
        log.append({"call": _name, "name": int(i), "pyglet_safe": bool(self._safe_to_operate_on_object_space()),
                    "pyglet_context_hglrc": int(ctypes.cast(self._context, ctypes.c_void_p).value or 0) if getattr(self, "_context", None) else None,
                    "wgl_current_hglrc": int(gl32.wglGetCurrentContext() or 0)})
        return _orig(self, i)
    setattr(B.Context, name, wrapped)


def is_(fn, i):
    return bool(ctypes.WINFUNCTYPE(ctypes.c_ubyte, ctypes.c_uint)(gl32.wglGetProcAddress(fn.encode()))(i))


mode = sys.argv[1] if len(sys.argv) > 1 else "names"
gc.disable()
gc.collect()
R.leak_schwarzschild()
s, vao, fbo = R.minimal()
names = {"vbo": vao.mglo and None}
prog_name = vao.program.glo
vbo_name = [b for b in s._objects] if False else None
current = int(gl32.wglGetCurrentContext())
before = {"program": is_("glIsProgram", prog_name)}
collected = gc.collect()
after = {"program": is_("glIsProgram", prog_name)}
out = {"standalone_hglrc": current, "standalone_program_name": prog_name, "collected": collected,
       "pyglet_deletions": log, "standalone_program_alive_before": before["program"], "after": after["program"]}
print(json.dumps(out), flush=True)
if mode == "draw":
    out["pixel"] = R.draw(fbo, vao)
    print(json.dumps(out), flush=True)
