"""TEMPORAL-01/03 section 4: do moderngl objects deallocated by Python delete their GL names in the *current* context?

Context A creates a program, VBO, VAO, texture and framebuffer; context B (created after, so current) creates the same
kinds of objects, which receive the same small GL names. A's Python objects are then dropped (refcount deallocation, no
release() call) while B is current. Reported: glIsVertexArray / glIsFramebuffer / glIsBuffer / glIsProgram / glIsTexture
for B's names before and after (opengl32 entry points through B), and B's draw result. Mode "keep" keeps A's objects.
Run from the project venv: python tools/temporal03_glnames.py drop|keep"""
import ctypes
import json
import sys

import moderngl
import numpy as np

gl32 = ctypes.WinDLL("opengl32")
gl32.wglGetProcAddress.restype = ctypes.c_void_p


def fn(name):
    return ctypes.WINFUNCTYPE(ctypes.c_ubyte, ctypes.c_uint)(gl32.wglGetProcAddress(name.encode()))


def objects(ctx):
    prog = ctx.program(vertex_shader="#version 330\nin vec2 p; void main(){ gl_Position = vec4(p, 0.0, 1.0); }",
                       fragment_shader="#version 330\nout vec4 c; void main(){ c = vec4(0.25, 0.5, 0.75, 1.0); }")
    vbo = ctx.buffer(np.array([-1, -1, 3, -1, -1, 3], "f4").tobytes())
    vao = ctx.simple_vertex_array(prog, vbo, "p")
    tex = ctx.texture((8, 8), 4, dtype="f4")
    fbo = ctx.framebuffer([tex])
    return {"prog": prog, "vbo": vbo, "vao": vao, "tex": tex, "fbo": fbo}


def alive(o):
    is_va, is_fb, is_buf, is_prog = fn("glIsVertexArray"), fn("glIsFramebuffer"), fn("glIsBuffer"), fn("glIsProgram")
    gl32.glIsTexture.restype = ctypes.c_ubyte
    return {"vao": bool(is_va(o["vao"].glo)), "fbo": bool(is_fb(o["fbo"].glo)), "vbo": bool(is_buf(o["vbo"].glo)),
            "prog": bool(is_prog(o["prog"].glo)), "tex": bool(gl32.glIsTexture(o["tex"].glo))}


mode = sys.argv[1]
a = moderngl.create_standalone_context(require=330)
oa = objects(a)
b = moderngl.create_standalone_context(require=330)
ob = objects(b)
res = {"mode": mode, "names_A": {k: v.glo for k, v in oa.items()}, "names_B": {k: v.glo for k, v in ob.items()}, "B_alive_before": alive(ob)}
if mode == "drop":
    del oa
res["B_alive_after"] = alive(ob)
print(json.dumps(res), flush=True)
ob["fbo"].use()
ob["vao"].render()
res["B_pixel"] = [round(float(x), 3) for x in np.frombuffer(ob["fbo"].read(components=4, dtype="f4"), np.float32)[:4]]
print(json.dumps(res), flush=True)
