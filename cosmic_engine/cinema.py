"""CINEMA-01/01: the presentation pipeline (opt-in; RenderConfig.display = "cinema"; postprocess.py stays the legacy control).

Scene-linear sRGB in (signed, float32), display-encoded sRGB out. Order of operations:
  1 glare     the scene is spread by an optical point-spread function defined in degrees on the sphere, and redistributed:
              (1 - s) L + s sum_k w_k G_k * L, sum w_k = 1. Nothing is added and there is no brightness threshold.
  2 exposure  one gain (stops), then white balance (a Bradford chromatic adaptation, a 3 x 3 matrix on linear colour)
  3 gamut     colours with a negative component move toward neutral at constant luminance; luminance <= 0 becomes black
  4 tone      one of TONES; 5 the sRGB transfer function; 6 dither of one display step (optional)

Spherical glare. Each Gaussian G_k works on an equirectangular level a fraction of sigma fine: halvings weighted 1 3 3 1
and by solid angle, then a box along longitude 1 / cos(latitude) texels wide (so every texel covers the same angle and
rows near a pole are not under-sampled), then a gather over great-circle offsets around each texel's direction. Directions
have no seam and no pole, so the halo is round everywhere. The kernel's variance is reduced by that of the boxes and
interpolations (along each axis: longitude texels shrink toward the poles), so its width does not depend on the resolution.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from importlib.resources import files

import numpy as np

from . import spectral as S
from .delivery import DELIVERY

TONES = ("legacy-curve", "shoulder-luminance", "hable", "khronos-neutral", "balanced", "linear", "radiant")
# Point-spread functions: scattered fraction s, and Gaussians (sigma in degrees, weight). A hierarchy falling roughly as
# 1 / angle^2 (the Stiles-Holladay law of disability glare) between 0.15 and the widest component; the strengths are artistic.
GLARE = {
    "off": (0.0, ()),
    "compact": (0.06, ((0.15, 0.50), (0.45, 0.30), (1.35, 0.20))),
    "restrained": (0.08, ((0.15, 0.40), (0.45, 0.27), (1.35, 0.19), (4.0, 0.14))),
    "strong": (0.16, ((0.15, 0.32), (0.45, 0.25), (1.35, 0.19), (4.0, 0.14), (12.0, 0.10))),
}
BRADFORD = np.array([[0.8951, 0.2664, -0.1614], [-0.7502, 1.7135, 0.0367], [0.0389, -0.0685, 1.0296]])
D65 = np.array([0.95047, 1.0, 1.08883])
MAX_RADIUS = 40            # taps of the gather
SPACING = 0.8              # texels between taps: not a whole number, or the lattice locks onto the polar rows (12% too much light)
INTERPOLATION = 1 / 2      # texels^2 per axis: bilinear taps (1/6) and cubic B-spline magnification (1/3)


@dataclass(frozen=True)
class Look:
    """Everything the presentation adds to the physical radiance."""
    glare: str = "compact"
    exposure_ev: float = -0.5
    white_xy: tuple | None = None         # the chromaticity shown as neutral; None: D65 (no change)
    white_strength: float = 1.0           # 0 none, 1 complete: an interpolation in log cone space
    target_xy: tuple | None = None        # where white_xy is moved to; None: D65 (other: an artistic grade)
    tone: str = "balanced"
    toe: float = 1.0                      # exponent of the shadows below 2% (1: none)
    dither: bool = True
    transfer: str = "srgb"         # the output code: "srgb", "power 2.2" or "power 2.4" (delivery.py; not part of the artistic look)
    # CINEMA-01/02, tone = "radiant" only: the curve works on Y^alpha P^(1 - alpha) (luminance Y, peak channel P) and is
    # x (1 + x / white^2) / (1 + x): linear in the shadows, steeper in the highlights than the accepted curve, then easing
    # toward 1 from 0.65 so that no highlight is cut off. Highlights lose `whiten` of their
    # saturation as the mapped peak goes from `whiten_from` to 1; channels above 0.8 always ease into the display's limit.
    alpha: float = 0.8
    white: float = 3.0
    whiten: float = 0.35
    whiten_from: float = 0.6
    contrast: float = 1.0         # dark-surround contrast: exponent of x above 0.03 (below it, the shadows stay linear)
    glare_scale: float = 1.0              # multiplies the scattered fraction
    sanitize: bool = False                # CINEMA-01/03: light with luminance <= 0 (spectral-basis error) becomes black before the glare


def adaptation(white_xy, strength=1.0, target_xy=None):
    """Linear sRGB matrix: Bradford adaptation of white_xy toward the target (D65)."""
    if white_xy is None or strength == 0:
        return np.eye(3)
    xyz = lambda xy: np.array([xy[0] / xy[1], 1.0, (1 - xy[0] - xy[1]) / xy[1]])
    a, b = BRADFORD @ xyz(white_xy), BRADFORD @ (D65 if target_xy is None else xyz(target_xy))
    return S.XYZ_TO_SRGB @ np.linalg.inv(BRADFORD) @ np.diag((b / a) ** strength) @ BRADFORD @ S.SRGB_TO_XYZ


def levels(width, height, psf):
    """Per Gaussian: (reduction factor, texel in degrees, sigma in texels, weight). Texels of at most sigma / 2.2; a factor of 2
    is allowed up to sigma / 1.6, so the finest level never works at full resolution when half is enough; wide levels (3 degrees and up) use
    sigma / 5: they are tiny textures, and a coarse texel there would displace halos around stars near a pole."""
    out = []
    for sigma, weight in psf:
        f = 1
        while 360.0 / width * (2 * f) * 0.999999 <= sigma / (1.6 if f == 1 else (2.2 if sigma < 3 else 5.0)) and width % (2 * f) == 0 and height % (2 * f) == 0 and height // (2 * f) >= 8:
            f *= 2
        texel = 360.0 / width * f
        out.append((f, texel, sigma / texel, weight))
    return out


def halo(theta_deg, psf):
    """The normalised halo, per steradian, at an angle: the analytic reference."""
    t = np.asarray(theta_deg, float)
    return sum(w * np.exp(-0.5 * (t / s) ** 2) / (2 * math.pi * (math.radians(s) ** 2) * (1 - math.radians(s) ** 2 / 3)) for s, w in psf)


class CinemaDisplay:
    """The same interface as postprocess.CinematicDisplay. buffer: dtype of the glare levels ("f2" scaled, or "f4")."""

    def __init__(self, context, vertex_shader, look: Look = Look(), *, panorama=True, scene_dtype="f4", buffer="f2", output_bits=8, headroom=8.0):
        if not panorama:
            raise ValueError("The cinema display works on the whole sphere (equirectangular); extract perspective views from its output")
        if look.tone not in TONES or look.glare not in GLARE:
            raise ValueError(f"Unknown tone {look.tone} or glare {look.glare}")
        self.context, self.look, self.scene_dtype, self.buffer, self.bits = context, look, scene_dtype, buffer, output_bits
        self.vertex_shader, self.programs, self.quads = vertex_shader, {}, {}
        self._select()
        self.size, self.targets, self.levels = None, (), []
        self.storage_scale = 1.0 if buffer == "f4" else 1.0 / headroom        # half float: holds 65,504 x headroom scene units (fixed, never per frame)
        self.seed = 0

    def _select(self):
        """The programs for the look's sanitize setting, compiled once each."""
        key = self.look.sanitize
        if key not in self.programs:
            load = lambda n: files("cosmic_engine").joinpath("shaders", n).read_text(encoding="utf-8")
            make = lambda body: self.context.program(vertex_shader=self.vertex_shader, fragment_shader="#version 330 core\n" + ("#define SANITIZE\n" if key else "") + body)
            source = load("cinema_glare.frag")
            self.programs[key] = (*(make(f"#define PASS {k}\n" + source) for k in (0, 1, 2)), make(load("cinema_present.frag")))
            self.quads.update({p: self.context.vertex_array(p, []) for p in self.programs[key]})
        self.reduce, self.longitude, self.gather, self.present = self.programs[key]

    # ------------------------------------------------------------------ targets
    def _texture(self, size, dtype):
        import moderngl
        t = self.context.texture(size, 4, dtype=dtype)
        t.filter = (moderngl.LINEAR, moderngl.LINEAR)
        t.repeat_x, t.repeat_y = True, False
        return self.context.framebuffer(color_attachments=[t]), t

    def _free(self):
        for fb, t in (*self.targets, *(x for lv in self.levels for x in lv["out"]), *self.scratch.values()) if self.size else ():
            fb.release(); t.release()

    def allocate(self, size, scene=None):
        if size == self.size:
            return
        self._free()
        self.size = size
        self.targets = (scene or self._texture(size, self.scene_dtype),)
        self.scratch, self.levels = {}, []
        fraction, psf = GLARE[self.look.glare]
        self.fraction = fraction * self.look.glare_scale
        for f, texel, sigma, weight in (levels(*size, psf) if self.fraction > 0 else ()):
            s = (size[0] // f, size[1] // f)
            k = 1
            while k <= f:                                   # the chain of halvings; k = 1 only if a level works at full size
                if ("a", k) not in self.scratch and k > 1:
                    self.scratch["a", k] = self._texture((size[0] // k, size[1] // k), self.buffer)
                k *= 2
            if ("b", f) not in self.scratch:
                self.scratch["b", f] = self._texture(s, self.buffer)
            self.levels.append(dict(factor=f, sigma=sigma, weight=weight, size=s, texel=math.radians(texel), out=[self._texture(s, self.buffer)]))

    def glare_peak(self):
        """The largest stored component of the reduced scene over the format's limit: 1 means clipped."""
        kind = np.float32 if self.buffer == "f4" else np.float16
        stored = [t for (k, f), (_, t) in self.scratch.items() if k == "a" and f == 2 or k == "b" and f == 1]
        return max((float(np.abs(np.frombuffer(t.read(), kind)[:]).max()) for t in stored), default=0.0) / (65504.0 if self.buffer == "f2" else 3.4e38)

    @property
    def nbytes(self):
        per = 16 if self.buffer == "f4" else 8
        return sum(per * t.size[0] * t.size[1] for _, t in (*self.scratch.values(), *(x for lv in self.levels for x in lv["out"])))

    # ------------------------------------------------------------------ drawing
    def _pass(self, program, target, **uniforms):
        import moderngl
        target.use()
        for k, v in uniforms.items():
            if k in program:
                program[k].value = v
        self.quads[program].render(mode=moderngl.TRIANGLES, vertices=3)

    def draw(self, triangle, size):
        import moderngl
        destination = self.context.fbo
        self.allocate(size)
        self.targets[0][0].use()
        triangle.render(mode=moderngl.TRIANGLES, vertices=3)
        self.present_scene(destination)

    def glare_levels(self):
        """Run the glare passes on the scene target."""
        self._select()
        scene, done = self.targets[0][1], {}
        for lv in self.levels:
            f = lv["factor"]
            if f not in done:
                k = 2
                while k <= f:
                    if ("reduced", k) not in done:
                        (scene if k == 2 else self.scratch["a", k // 2][1]).use(location=0)
                        self._pass(self.reduce, self.scratch["a", k][0], source=0, storage_scale=self.storage_scale if k == 2 else 1.0)
                        done["reduced", k] = True
                    k *= 2
                (scene if f == 1 else self.scratch["a", f][1]).use(location=0)
                self._pass(self.longitude, self.scratch["b", f][0], source=0, storage_scale=self.storage_scale if f == 1 else 1.0)
                done[f] = True
            self.scratch["b", f][1].use(location=0)
            self._pass(self.gather, lv["out"][0][0], source=0, sigma=lv["sigma"], fixed_variance=1 / 12 / f ** 2, scaled_variance=INTERPOLATION + (1 - f ** -2) / 4, texel=lv["texel"], radius=min(MAX_RADIUS, int(math.ceil(3.3 * lv["sigma"] / SPACING))), spacing=SPACING)

    def present_scene(self, destination):
        self.glare_levels()
        look = self.look
        self.targets[0][1].use(location=0)
        for i, lv in enumerate(self.levels):
            lv["out"][0][1].use(location=1 + i)
        n = len(self.levels)
        m = (2.0 ** look.exposure_ev * adaptation(look.white_xy, look.white_strength, look.target_xy))
        u = {f"level{i}": 1 + i for i in range(n)}
        self._pass(self.present, destination, scene=0, level_count=n, fraction=self.fraction, storage_scale=self.storage_scale,
                   weights=[self.levels[i]["weight"] if i < n else 0.0 for i in range(6)], colour=tuple(m.T.ravel().tolist()),
                   tone=TONES.index(look.tone), toe=look.toe, radiant=(look.alpha, look.white, look.whiten, look.whiten_from), contrast=look.contrast, transfer_power={"srgb": 0.0, "power 2.2": 1.0 / 2.2, "power 2.4": 1.0 / 2.4}[look.transfer], dither_step=1.0 / (2 ** self.bits - 1) if look.dither else 0.0, seed=self.seed, **u)

    def release(self):
        self._free()
        self.size = None
        for p, q in self.quads.items():
            q.release(); p.release()


# ------------------------------------------------------------------------------------------------ looks (docs/CINEMA-01-01.md)
def hot_disk_white():
    """The chromaticity of I5-B's mean disk light, seen at 14 r_g."""
    return (0.249, 0.247)


WARM = (0.3805, 0.3767)        # a 4,000 K daylight-locus white: where the artistic grade puts the disk's light
LOOKS = {
    "C0": Look(),
    "C1": Look(white_xy=hot_disk_white(), white_strength=0.5),
    "C2": Look(white_xy=hot_disk_white()),
    "C3": Look(white_xy=hot_disk_white(), target_xy=WARM),
    # CINEMA-01/02, the refined look: a curve that lets the hottest gas approach white, a dark-surround contrast, a 40% white
    # balance and 4.5% glare. The same radiance as every other look.
    "R1": Look(white_xy=hot_disk_white(), white_strength=0.4, tone="radiant", white=2.0, contrast=1.15, exposure_ev=-0.9, glare_scale=0.75),
}
# CINEMA-01/03, the I6 development reference: R1, with invalid light removed before the glare.
LOOKS["I6"] = replace(LOOKS["R1"], sanitize=True)


def display_from_options(context, vertex_shader, argv, panorama):
    """The display of a renderer configured with display = "cinema"."""
    look = LOOKS[argv.cinema_look]
    changes = {k: v for k, v in (("glare", argv.cinema_glare), ("tone", argv.cinema_tone)) if v}
    if argv.delivery:
        changes["transfer"] = DELIVERY[argv.delivery].transfer
    look = replace(look, exposure_ev=look.exposure_ev + argv.cinema_exposure, **changes)
    return CinemaDisplay(context, vertex_shader, look, panorama=panorama, scene_dtype="f4" if argv.scene_f32 else "f2", output_bits=argv.output_bits)


class PostProcessor:
    """Presents stored scene-linear frames without the scene renderer (studies and tests)."""

    def __init__(self, look=Look(), *, context=None, buffer="f2", bits=8, headroom=8.0):
        import moderngl
        self.own = context is None
        self.ctx = context or moderngl.create_standalone_context(require=330)
        vs = files("cosmic_engine").joinpath("shaders/preview.vert").read_text(encoding="utf-8")
        self.display = CinemaDisplay(self.ctx, vs, look, buffer=buffer, output_bits=bits, headroom=headroom)
        self.frame, self.bits = None, bits

    def load(self, linear):
        """Top-down (h, w, 3) scene-linear radiance."""
        h, w = linear.shape[:2]
        self.display.allocate((w, h))
        self.display.targets[0][1].write(np.concatenate([linear[::-1], np.ones((h, w, 1))], -1).astype(np.float32).tobytes())
        if self.frame is None or self.frame.size != (w, h):
            t = self.ctx.texture((w, h), 4, dtype="f1" if self.bits == 8 else "f4")
            self.frame = self.ctx.framebuffer(color_attachments=[t])

    def set(self, look):
        same = (look.glare, look.glare_scale) == (self.display.look.glare, self.display.look.glare_scale)
        self.display.look = look
        if not same and self.display.size:
            scene, size = self.display.targets[0], self.display.size
            self.display.targets, keep = (), scene
            self.display._free()
            self.display.size = None
            self.display.targets, self.display.scratch, self.display.levels = (), {}, []
            self.display.allocate(size, keep)

    def show(self):
        """Display-encoded output, top-down: uint8, or float (0-1) for other depths."""
        self.display.present_scene(self.frame)
        w, h = self.frame.size
        if self.bits == 8:
            return np.frombuffer(self.frame.read(components=3, alignment=1), np.uint8).reshape(h, w, 3)[::-1].copy()
        return np.frombuffer(self.frame.read(components=3, alignment=1, dtype="f4"), np.float32).reshape(h, w, 3)[::-1].copy()

    def scattered(self):
        """The weighted halo sum_k w_k G_k * L on the finest level (scene units), for measurements."""
        self.display.glare_levels()
        return [(lv, np.frombuffer(lv["out"][0][1].read(), np.float16 if self.display.buffer == "f2" else np.float32).reshape(lv["size"][1], lv["size"][0], 4)[::-1, :, :3].astype(np.float64) / self.display.storage_scale)
                for lv in self.display.levels]

    def close(self):
        self.display.release()
        if self.own:
            self.ctx.release()


def view(panorama, yaw, pitch, fov=90.0, size=1024, aspect=1.0):
    """A perspective view (degrees; yaw right, pitch up) of a top-down equirectangular image, bilinear."""
    w = int(size * aspect)
    t = math.tan(math.radians(fov) / 2)
    x, y = np.meshgrid(((np.arange(w) + 0.5) / w * 2 - 1) * t * aspect, (1 - (np.arange(size) + 0.5) / size * 2) * t)
    d = np.stack([x, y, np.ones_like(x)], -1)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    p, a = math.radians(pitch), math.radians(yaw)
    y2, z2 = d[..., 1] * math.cos(p) + d[..., 2] * math.sin(p), d[..., 2] * math.cos(p) - d[..., 1] * math.sin(p)
    x3, z3 = d[..., 0] * math.cos(a) + z2 * math.sin(a), z2 * math.cos(a) - d[..., 0] * math.sin(a)
    H, W = panorama.shape[:2]
    u = (np.arctan2(x3, z3) / (2 * math.pi) + 0.5) * W - 0.5
    v = np.clip((0.5 - np.arcsin(np.clip(y2, -1, 1)) / math.pi) * H - 0.5, 0, H - 1)
    i, j = np.floor(u).astype(int), np.minimum(np.floor(v).astype(int), H - 2)
    fu, fv = (u - i)[..., None], (v - j)[..., None]
    i0, i1 = i % W, (i + 1) % W
    q = panorama.astype(np.float32)
    out = (1 - fv) * ((1 - fu) * q[j, i0] + fu * q[j, i1]) + fv * ((1 - fu) * q[j + 1, i0] + fu * q[j + 1, i1])
    return np.clip(np.round(out), 0, 255).astype(np.uint8) if panorama.dtype == np.uint8 else out
