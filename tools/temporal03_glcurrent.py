"""TEMPORAL-01/03 section 4: what releasing or finalising one standalone moderngl context does to another context's currency.

On Windows a standalone moderngl context (glcontext's WGL backend) is made current when it is created and is not made current
again by later moderngl calls. This probe records wglGetCurrentContext / wglGetCurrentDC (opengl32) around each event:
  create A, create B          which context is current after each creation
  A.release() while B in use  does releasing another context change the current one
  del A (no release) + gc     does finalising an unreleased context change it
  with B: ...                 does the context manager restore currency
and whether a GL call on B still works afterwards (a 4x4 clear and read through B's framebuffer). Output JSON on stdout.
Run from the project venv: python tools/temporal03_glcurrent.py"""
from __future__ import annotations

import ctypes
import gc
import json
import sys

import moderngl

gl = ctypes.WinDLL("opengl32")
gl.wglGetCurrentContext.restype = ctypes.c_void_p
gl.wglGetCurrentDC.restype = ctypes.c_void_p


def current():
    return {"hglrc": gl.wglGetCurrentContext() or 0, "hdc": gl.wglGetCurrentDC() or 0}


def gl_works(ctx):
    """A clear and read through ctx; it reports whether the expected value came back (a dead current context reads zeros)."""
    if gl.wglGetCurrentContext() in (None, 0):
        return "no current context (call skipped: it would be undefined)"
    tex = ctx.texture((4, 4), 4)
    fbo = ctx.framebuffer([tex])
    fbo.use()
    ctx.clear(0.25, 0.5, 0.75, 1.0)
    data = bytes(fbo.read(components=4))
    fbo.release(); tex.release()
    return "ok" if data[:4] == bytes([64, 128, 191, 255]) else f"unexpected {list(data[:4])}"


def scenario(kind):
    log = []
    a = moderngl.create_standalone_context(require=330)
    log.append(("created A", current()))
    b = moderngl.create_standalone_context(require=330)
    cb = current()
    log.append(("created B", cb))
    if kind == "release":
        a.release()
        log.append(("A.release()", current()))
    elif kind == "finalise":
        del a
        gc.collect()
        log.append(("del A; gc.collect()", current()))
    elif kind == "release-then-enter":
        a.release()
        log.append(("A.release()", current()))
        with b:
            log.append(("inside with B", current()))
            works = gl_works(b)
        log.append(("after with B", current()))
        b.release()
        return {"kind": kind, "events": log, "B_current_after_event": log[-3][1] == cb, "gl_on_B": works}
    after = current()
    works = gl_works(b)
    b.release()
    log.append(("B.release()", current()))
    return {"kind": kind, "events": log, "B_current_after_event": after == cb, "gl_on_B": works}


if __name__ == "__main__":
    kind = sys.argv[1] if len(sys.argv) > 1 else "release"
    print(json.dumps(scenario(kind), indent=1))
