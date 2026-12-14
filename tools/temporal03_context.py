"""TEMPORAL-01/03 section 7: which path pyglet takes to create the offline renderer's context, and what it yields.

Per mode (one process each; "noshadow" is production since TEMPORAL-01/02's VRAM correction, "shadow" the earlier state):
the pyglet context and display-config classes (Win32Context + Win32DisplayConfig: the legacy wglCreateContext path, taken
when no pyglet context exists yet; Win32ARBContext + Win32DisplayConfigARB: wglCreateContextAttribsARB with the requested
version and flags), the attributes moderngl_window requested, GL_VERSION, GL_CONTEXT_PROFILE_MASK and GL_CONTEXT_FLAGS as
queried (with glGetError after each), whether compatibility-only calls are accepted, and one frame's SHA-256 (I6-REF and
I7-DEV at 512 x 256, photon sphere): the output must not depend on the path.
Run from the project venv: python tools/temporal03_context.py [shadow|noshadow]"""
import ctypes
import hashlib
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "renders/refinements/TEMPORAL-01/03/context"


def probe(mode):
    from cosmic_engine import offline as O
    import pyglet
    pyglet.options["shadow_window"] = mode == "shadow"
    res = {"mode": mode}
    for preset in ("I6-REF", "I7-DEV"):
        r = O.OfflineRenderer(replace(O.PRESETS[preset], width=512, height=256), require_renderer="RTX 3050")
        try:
            if preset == "I6-REF":
                from pyglet import gl
                win = r.view.wnd._window
                ctx = win.context
                res["pyglet_context_class"] = type(ctx).__name__
                res["pyglet_config_class"] = type(ctx.config).__name__
                res["pyglet_had_context_before_window"] = None if mode == "shadow" else False
                res["requested"] = {k: getattr(ctx.config, k, None) for k in ("major_version", "minor_version", "forward_compatible", "debug")}
                res["moderngl_window_gl_version"] = list(getattr(r.view.wnd, "gl_version", ()) or ())
                res["info"] = {k: r.ctx.info.get(k) for k in ("GL_VERSION", "GL_VENDOR", "GL_RENDERER")}
                v = gl.GLint()
                for name, enum in (("GL_CONTEXT_PROFILE_MASK", 0x9126), ("GL_CONTEXT_FLAGS", 0x821E), ("GL_MAJOR_VERSION", 0x821B),
                                   ("GL_MINOR_VERSION", 0x821C)):
                    v.value = -1
                    gl.glGetIntegerv(enum, v)
                    res[name] = {"value": v.value, "glGetError_after": int(gl.glGetError())}
                gl32 = ctypes.windll.opengl32
                while gl32.glGetError():
                    pass
                gl32.glBegin(0x0004)
                gl32.glEnd()
                res["legacy_glBegin_error"] = int(gl32.glGetError())
                gl32.glMatrixMode(0x1700)
                res["legacy_glMatrixMode_error"] = int(gl32.glGetError())
                gl32.wglGetCurrentContext.restype = ctypes.c_void_p
                res["current_is_pyglet_context"] = gl32.wglGetCurrentContext() == ctypes.cast(ctx._context, ctypes.c_void_p).value
            rgb, _ = r.render(13682 / 60.0, O.Shot("f", 0.0, O.FILM_SECONDS))
            res[f"frame_sha256_{preset}"] = hashlib.sha256(rgb.tobytes()).hexdigest()
        finally:
            r.close()
    (OUT / f"{mode}.json").write_bytes(json.dumps(res, indent=1, default=str).encode())
    print(json.dumps(res, default=str))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 1:
        probe(sys.argv[1])
    else:
        for m in ("noshadow", "shadow"):
            subprocess.run([sys.executable, __file__, m], check=True)
