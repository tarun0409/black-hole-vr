"""TEMPORAL-01/02 section 23: the offline renderer's OpenGL context, with and without pyglet's shadow window.
Per mode (one process each): the configuration pyglet was asked for and the one it reports, GL_VERSION, GLSL version, the
profile mask and context flags as queried, whether a legacy (compatibility-only) call is accepted (glBegin/glEnd: an error
in a core context), renderer limits used by the engine, and a frame's hash (the output must not change).
Run from the project venv: python tools/temporal02_context.py [shadow|noshadow]"""
import hashlib
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "renders/refinements/TEMPORAL-01/02/context"


def probe(mode):
    from cosmic_engine import offline as O
    import pyglet
    pyglet.options["shadow_window"] = mode == "shadow"
    r = O.OfflineRenderer(replace(O.PRESETS["I6-REF"], width=512, height=256), require_renderer="RTX 3050")
    try:
        from pyglet import gl
        res = {"mode": mode}
        win = getattr(r.view.wnd, "_window", None)
        cfg = getattr(getattr(win, "context", None), "config", None)
        res["pyglet_config"] = {k: getattr(cfg, k, None) for k in ("major_version", "minor_version", "forward_compatible", "opengl_api", "debug",
                                                                   "double_buffer", "depth_size")} if cfg else None
        res["requested_by_moderngl_window"] = {"gl_version": list(getattr(r.view.wnd, "gl_version", ()) or ())}
        res["info"] = {k: r.ctx.info.get(k) for k in ("GL_VERSION", "GL_VENDOR", "GL_RENDERER", "GL_MAX_TEXTURE_SIZE", "GL_MAX_TEXTURE_IMAGE_UNITS",
                                                       "GL_MAX_COMBINED_TEXTURE_IMAGE_UNITS", "GL_MAX_DRAW_BUFFERS", "GL_MAX_FRAGMENT_UNIFORM_COMPONENTS")}
        v = gl.GLint()
        for name, enum in (("GL_CONTEXT_PROFILE_MASK", 0x9126), ("GL_CONTEXT_FLAGS", 0x821E), ("GL_MAJOR_VERSION", 0x821B), ("GL_MINOR_VERSION", 0x821C)):
            v.value = -1
            gl.glGetIntegerv(enum, v)
            res[name] = {"value": v.value, "glGetError_after": int(gl.glGetError())}
        res["GL_SHADING_LANGUAGE_VERSION"] = gl.gl_info.get_version_string() if False else r.ctx.info.get("GL_SHADING_LANGUAGE_VERSION")
        # a compatibility-only call: accepted in a compatibility context, GL_INVALID_OPERATION in a core one
        while gl.glGetError():
            pass
        import ctypes
        gl32 = ctypes.windll.opengl32          # GL 1.1 entry points are exported by opengl32.dll itself (pyglet 2 omits them)
        gl32.glBegin(0x0004)                   # GL_TRIANGLES
        gl32.glEnd()
        res["legacy_glBegin_error"] = int(gl32.glGetError())     # 0: accepted (compatibility); 0x502: invalid operation (core)
        gl32.glMatrixMode(0x1700)              # GL_MODELVIEW: removed from core
        res["legacy_glMatrixMode_error"] = int(gl32.glGetError())
        rgb, _ = r.render(13682 / 60.0, O.Shot("f", 0.0, O.FILM_SECONDS))
        res["frame_sha256"] = hashlib.sha256(rgb.tobytes()).hexdigest()
        (OUT / f"{mode}.json").write_text(json.dumps(res, indent=1, default=str))
        print(json.dumps(res, default=str))
    finally:
        r.close()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 1:
        probe(sys.argv[1])
    else:
        for m in ("shadow", "noshadow"):
            subprocess.run([sys.executable, __file__, m], check=True)
