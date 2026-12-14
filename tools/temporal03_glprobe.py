"""TEMPORAL-01/03 section 4: pytest plugin that records OpenGL context currency through a GL test run (diagnostic only).

Load with: pytest -p temporal03_glprobe (tools/ on PYTHONPATH). Environment: COSMIC_GLPROBE_LOG (output path, JSON lines).
Records, flushed line by line so a native crash leaves the trail:
  test        each test's setup and teardown, with the current WGL context (opengl32 wglGetCurrentContext / DC)
  create      every moderngl context (the HGLRC current right after creation) and each OfflineRenderer's pyglet window context
  gc          every cyclic garbage collection that changes the current context (generation, objects collected)
  draw        before each band of SKY-01's CatalogueSky.render: the current context against the one it was created with;
              a mismatch is recorded and, with COSMIC_GLPROBE_STRICT=1, raised as a Python error instead of drawing
Changes no GL state."""
from __future__ import annotations

import ctypes
import gc
import json
import os
import sys
import time

_gl = ctypes.WinDLL("opengl32")
_gl.wglGetCurrentContext.restype = ctypes.c_void_p
_gl.wglGetCurrentDC.restype = ctypes.c_void_p
_LOG = open(os.environ.get("COSMIC_GLPROBE_LOG", "glprobe.jsonl"), "a", buffering=1)
_STRICT = os.environ.get("COSMIC_GLPROBE_STRICT") == "1"
_KNOWN: dict[int, str] = {}
_STATE = {"test": None, "gc_before": None}


def cur():
    return _gl.wglGetCurrentContext() or 0


def name(h):
    return _KNOWN.get(h, "none" if h == 0 else f"unknown {h:#x}")


def log(kind, **kw):
    _LOG.write(json.dumps({"t": round(time.perf_counter(), 4), "kind": kind, "test": _STATE["test"], "current": name(cur()), **kw}) + "\n")


def _gc_cb(phase, info):
    if phase == "start":
        _STATE["gc_before"] = cur()
    elif cur() != _STATE["gc_before"]:
        log("gc", generation=info.get("generation"), collected=info.get("collected"), before=name(_STATE["gc_before"]))


gc.callbacks.append(_gc_cb)


def _wrap_moderngl():
    import moderngl
    orig = moderngl.create_context

    def create_context(*a, **kw):
        ctx = orig(*a, **kw)
        h = cur()
        _KNOWN[h] = f"moderngl#{len(_KNOWN)} ({'standalone' if kw.get('standalone') else 'detect'}) in {_STATE['test']}"
        ctx.extra = dict(ctx.extra or {}, hglrc=h) if isinstance(ctx.extra, (dict, type(None))) else ctx.extra
        log("create", hglrc=_KNOWN[h])
        return ctx

    moderngl.create_context = create_context
    moderngl.create_standalone_context = lambda **kw: create_context(standalone=True, **kw)


def _wrap_offline():
    """Label the pyglet window context of each OfflineRenderer (patching pyglet itself changed its WGL entry-point
    resolution in the first probe run: see the report)."""
    from cosmic_engine import offline as O
    orig_init, orig_close = O.OfflineRenderer.__init__, O.OfflineRenderer.close

    def init(self, *a, **kw):
        orig_init(self, *a, **kw)
        h = cur()
        _KNOWN[h] = f"pyglet-window#{len(_KNOWN)} in {_STATE['test']}"
        log("create", hglrc=_KNOWN[h])

    def close(self, *a, **kw):
        r = orig_close(self, *a, **kw)
        log("renderer-close")
        return r

    O.OfflineRenderer.__init__, O.OfflineRenderer.close = init, close


def _wrap_sky():
    try:
        import sky01_gpu as G
    except Exception:  # noqa: BLE001
        return
    orig_init, orig_render = G.CatalogueSky.__init__, G.CatalogueSky.render

    def init(self, *a, **kw):
        orig_init(self, *a, **kw)
        self._probe_hglrc = cur()
        log("sky-init", own=name(self._probe_hglrc))

    def render(self, *a, **kw):
        vao = self.vao
        own = self._probe_hglrc

        class Probe:
            def render(self_, *ra, **rk):
                c = cur()
                if c != own:
                    log("draw-mismatch", own=name(own))
                    if _STRICT:
                        raise RuntimeError(f"CatalogueSky draw with {name(c)} current instead of {name(own)}")
                return vao.render(*ra, **rk)

        self.vao = Probe()
        try:
            log("sky-render", own=name(own))
            return orig_render(self, *a, **kw)
        finally:
            self.vao = vao

    G.CatalogueSky.__init__, G.CatalogueSky.render = init, render


def pytest_configure(config):
    _wrap_moderngl()
    log("configure", argv=sys.argv[1:])


def pytest_collection_finish(session):
    _wrap_offline()
    _wrap_sky()
    log("collected", n=len(session.items))


def pytest_runtest_setup(item):
    _STATE["test"] = item.nodeid
    log("setup")


def pytest_runtest_teardown(item, nextitem):
    log("teardown")


def pytest_runtest_logreport(report):
    if report.when == "call":
        log("result", outcome=report.outcome)
