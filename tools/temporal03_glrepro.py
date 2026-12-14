"""TEMPORAL-01/03 section 4: what a moderngl draw does when its context is not the current one (one fresh process each).

Scenarios (a 3-vertex VAO over a VBO in standalone context S, drawn into a 64 x 64 float framebuffer, as SKY-01's
CatalogueSky does; then read back):
  control        S current throughout
  nocurrent      another standalone context X created after S and released before the draw: no context is current
  wrongcurrent   X created after S and still current at the draw (S's object names are looked up in X)
  with-guard     as nocurrent, but the draw and read made inside `with S:` (moderngl makes S current, then clears it)
  sky-nocurrent  the actual CatalogueSky (tools/sky01_gpu.py, SKY-01 assets at 512 x 256) after X's release
  sky-gc         the actual CatalogueSky, with an earlier OfflineRenderer closed and a leaked standalone context
                 finalised between construction and draw
  leak-*         test_infall's pattern: a ShaderPreview infall window (pyglet, 320 x 180) "destroyed" with wnd.destroy(),
                 which moderngl_window 3.1.1 implements as a no-op, so the window, its WGL context and GPU objects stay
                 alive until Python's cyclic GC finalises them (garbage collection disabled in these children to control
                 when). Then the test_sky01 flux test's CatalogueSky (2048 x 1024):
                   leak-sky          the leaked window never finalised
                   leak-gc-before    finalised (gc.collect) before the CatalogueSky is constructed
                   leak-gc-mid       finalised after construction, before the draw (an allocation-triggered GC in the test)
                   close-gc-mid      as leak-gc-mid with wnd.close() instead of destroy(): the window really closed
                   leak-gc-mid-small as leak-gc-mid with the minimal VAO instead of the CatalogueSky
  schw-*         test_schwarzschild's pattern (a 16 x 16 hidden pyglet window, gl_version 3.3, a program and an empty
                 VAO drawn into a framebuffer, then destroy()), followed by the test_sky01 flux test with the leaked
                 window finalised at a chosen point: right after the sky's standalone context is created (context),
                 after its assets are uploaded (upload), before the draw (draw); auto keeps Python's automatic GC
                 (as in the suite); close-gc-context closes the window instead of destroy()
                 Component isolation, the window kept referenced and torn down by hand just before the draw:
                   pyclose-draw     only its pyglet window closed (DestroyWindow, wglDeleteContext of its context)
                   ctxrelease-draw  only its moderngl context released
                   delctx-draw      only wglDeleteContext(window's HGLRC) through opengl32, nothing else
                   gc-draw-small    the leaked window finalised before the minimal VAO's draw (no sky assets)
Each child reports its outcome on stdout; the parent records the exit status (0xC0000005: access violation).
Run from the project venv: python tools/temporal03_glrepro.py [SCENARIO]"""
from __future__ import annotations

import ctypes
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/TEMPORAL-01/03/gl-crash"
SCENARIOS = ("control", "nocurrent", "wrongcurrent", "with-guard", "sky-nocurrent", "sky-gc",
             "leak-sky", "leak-gc-before", "leak-gc-mid", "close-gc-mid", "leak-gc-mid-small",
             "schw-gc-context", "schw-gc-upload", "schw-gc-draw", "schw-auto", "schw-close-gc-context",
             "schw-pyclose-draw", "schw-ctxrelease-draw", "schw-delctx-draw", "schw-gc-draw-small")
gl32 = ctypes.WinDLL("opengl32")
gl32.wglGetCurrentContext.restype = ctypes.c_void_p


def minimal():
    import moderngl
    s = moderngl.create_standalone_context(require=330)
    prog = s.program(vertex_shader="#version 330\nin vec2 p; void main(){ gl_Position = vec4(p, 0.0, 1.0); }",
                     fragment_shader="#version 330\nout vec4 c; void main(){ c = vec4(0.25, 0.5, 0.75, 1.0); }")
    vbo = s.buffer(np.array([-1, -1, 3, -1, -1, 3], "f4").tobytes())
    vao = s.simple_vertex_array(prog, vbo, "p")
    tex = s.texture((64, 64), 4, dtype="f4")
    fbo = s.framebuffer([tex])
    return s, vao, fbo


def draw(fbo, vao):
    fbo.use()
    vao.render()
    data = np.frombuffer(fbo.read(components=4, dtype="f4"), np.float32)
    return [round(float(x), 3) for x in data[:4]]


def leak_window(close=False):
    """test_infall.test_exterior_sky_remains_visible_through_horizon's window, released as that test releases it."""
    import moderngl_window
    from cosmic_engine.preview import ShaderPreview
    preview = moderngl_window.create_window_config_instance(
        ShaderPreview, args=["--window", "pyglet", "--hidden", "true", "--size", "320x180", "--scene", "infall"])
    frame = preview.ctx.simple_framebuffer(preview.wnd.buffer_size, components=3)
    frame.use()
    preview.on_render(1.0, 0.0)
    frame.read(components=3)
    if close:
        preview.wnd.close()
    else:
        preview.wnd.destroy()


def leak_schwarzschild(close=False):
    import moderngl_window
    window = moderngl_window.get_local_window_cls("pyglet")(size=(16, 16), visible=False, gl_version=(3, 3), vsync=False)
    program = window.ctx.program(vertex_shader="#version 330\nvoid main(){ gl_Position = vec4(0.0); }",
                                 fragment_shader="#version 330\nout vec4 r; void main(){ r = vec4(1.0); }")
    target = window.ctx.simple_framebuffer((6, 2), components=4, dtype="f4")
    target.use()
    window.ctx.vertex_array(program, []).render(vertices=3)
    target.read(components=4, dtype="f4")
    window.close() if close else window.destroy()
    return window


def child(kind):
    import gc
    import moderngl
    out = {"scenario": kind}
    if kind.startswith("schw"):
        if kind != "schw-auto":
            gc.disable()
        leaked = leak_schwarzschild(close="close" in kind)
        if kind.endswith("small"):
            s, vao, fbo = minimal()
            del leaked
            out["collected_at_draw"] = gc.collect()
            out["pixel"] = draw(fbo, vao)
            print(json.dumps(out), flush=True)
            return
        if not any(k in kind for k in ("pyclose", "ctxrelease", "delctx")):
            del leaked
        import sky01_gpu as G
        from cosmic_engine import sky_catalogue as SC
        assets = SC.build()
        point = kind.split("-gc-")[-1] if "-gc-" in kind else None
        if point == "context":
            orig = moderngl.create_standalone_context
            def create(**kw):
                ctx = orig(**kw)
                out["collected_at_context"] = gc.collect()
                return ctx
            G.__dict__["moderngl"] = moderngl
            moderngl.create_standalone_context = create
        if point == "upload":
            orig_up = assets.upload
            def upload(ctx):
                r = orig_up(ctx)
                out["collected_at_upload"] = gc.collect()
                return r
            assets.upload = upload
        sky = G.CatalogueSky(assets, (2048, 1024))
        if point == "draw":
            out["collected_at_draw"] = gc.collect()
        if "pyclose" in kind:
            leaked._window.close()
        if "ctxrelease" in kind:
            leaked.ctx.release()
        if "delctx" in kind:
            gl32.wglDeleteContext.argtypes = [ctypes.c_void_p]
            out["wglDeleteContext"] = int(gl32.wglDeleteContext(ctypes.c_void_p(int(leaked._window.context._context))))
        out["current_before_draw"] = bool(gl32.wglGetCurrentContext())
        print(json.dumps(out), flush=True)
        img, _ = sky.render(1)
        out["finite"] = bool(np.isfinite(img).all())
        out["mean"] = float(img.mean())
        sky.close()
        print(json.dumps(out), flush=True)
        return
    if kind.startswith(("leak", "close")):
        gc.disable()
        leak_window(close=kind.startswith("close"))
        out["current_after_window"] = bool(gl32.wglGetCurrentContext())
        if kind == "leak-gc-before":
            out["collected_before"] = gc.collect()
        if kind.endswith("small"):
            s, vao, fbo = minimal()
            out["collected_mid"] = gc.collect()
            out["current_before_draw"] = bool(gl32.wglGetCurrentContext())
            print(json.dumps(out), flush=True)
            out["pixel"] = draw(fbo, vao)
            print(json.dumps(out), flush=True)
            return
        import sky01_gpu as G
        from cosmic_engine import sky_catalogue as SC
        assets = SC.build()
        sky = G.CatalogueSky(assets, (2048, 1024))
        if kind in ("leak-gc-mid", "close-gc-mid"):
            out["collected_mid"] = gc.collect()
        out["current_before_draw"] = bool(gl32.wglGetCurrentContext())
        print(json.dumps(out), flush=True)
        img, _ = sky.render(1)
        out["finite"] = bool(np.isfinite(img).all())
        out["mean"] = float(img.mean())
        sky.close()
        print(json.dumps(out), flush=True)
        return
    if kind.startswith("sky"):
        import sky01_gpu as G
        from cosmic_engine import sky_catalogue as SC
        if kind == "sky-gc":
            from dataclasses import replace
            from cosmic_engine import offline as O
            O.OfflineRenderer(replace(O.PRESETS["I6-REF"], width=64, height=32)).close()
            leaked = moderngl.create_standalone_context(require=330)      # never released (as a test that forgets)
        assets = SC.build()
        sky = G.CatalogueSky(assets, (512, 256))
        out["current_after_create"] = bool(gl32.wglGetCurrentContext())
        if kind == "sky-nocurrent":
            moderngl.create_standalone_context(require=330).release()
        else:
            leaked.release()
        out["current_before_draw"] = bool(gl32.wglGetCurrentContext())
        print(json.dumps(out), flush=True)
        img, _ = sky.render(1)
        out["finite"] = bool(np.isfinite(img).all())
        out["mean"] = float(img.mean())
        sky.close()
        print(json.dumps(out), flush=True)
        return
    s, vao, fbo = minimal()
    if kind in ("nocurrent", "with-guard"):
        moderngl.create_standalone_context(require=330).release()
    elif kind == "wrongcurrent":
        x = moderngl.create_standalone_context(require=330)
        out["x"] = str(x)
    out["current_before_draw"] = bool(gl32.wglGetCurrentContext())
    print(json.dumps(out), flush=True)
    if kind == "with-guard":
        with s:
            out["pixel"] = draw(fbo, vao)
        out["current_after_with"] = bool(gl32.wglGetCurrentContext())
    else:
        out["pixel"] = draw(fbo, vao)
    print(json.dumps(out), flush=True)


def main(only):
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for kind in only or SCENARIOS:
        rows = []
        for _ in range(3):
            p = subprocess.run([sys.executable, "-X", "faulthandler", __file__, "--child", kind], capture_output=True, text=True, cwd=ROOT)
            last = [ln for ln in p.stdout.splitlines() if ln.startswith("{")]
            rows.append({"exit": p.returncode, "exit_hex": f"{p.returncode & 0xFFFFFFFF:#010x}", "last_report": json.loads(last[-1]) if last else None,
                         "stderr_tail": p.stderr[-1200:]})
        res[kind] = rows
        print(kind, [r["exit_hex"] for r in rows], rows[-1]["last_report"], flush=True)
    (OUT / "repro.json").write_bytes(json.dumps(res, indent=1).encode())


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--child":
        child(sys.argv[2])
    else:
        main(sys.argv[1:])
