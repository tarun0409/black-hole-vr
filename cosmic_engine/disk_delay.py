"""SCIENCE-01/01 (experimental, disk_delay != ""): the disk seen at its emission times instead of on one time slice.

A frame at observer time T_obs receives light that left the disk D = T_obs - T_em earlier (Painleve-Gullstrand time, M): 340 M for the inner
disk at the film's opening, 6 to 30 M near the hole, longer still for later images. The accepted renderer (disk_delay = "") shows the slice
T_obs everywhere. Modes:
    phase   the same slice, every lookup turned back by the Keplerian angle of its whole lookback: the right place, the wrong age
    pivot   each of the four material domains holds its own slice at a reference lookback D_p(domain, r_obs); lookups are turned by what remains,
            D - D_p. No extra textures: the domains have separate fields already
    later   as pivot, and every later image of the inner 6-18 r_g domain reads a map of its own at the lookback D_l(r_obs) (SCIENCE-01/02): the
            second image shows material 9 to 30 M older than the first. The map keeps response levels 1 and up of the 4,096-cell chain (43 MiB)
    later-full  the same with level 0 (171 MiB): the quality reference of that mode
The reference lookback keeps its full change along the fall, so the material visibly runs faster on the approach, as it should.

PIVOT: Chebyshev coefficients in x = (2 ln(r + 2) - ln 302 - ln 2.75) / (ln 302 - ln 2.75) of the solid angle x omega mean of D over the direct
image of each domain (tools/science01_survey.py pivot, for the film's camera and fall from 300 r_g). Held constant inside 5 r_g: the rest of
the fall lasts 4.96 M and the fitted D_p moves by under 1 M. The pivot is an expansion point, not a result: the shader uses every ray's own D.
Material times before the opening event are negative; the generator is defined there (docs/SCIENCE-01-01.md).
"""
from __future__ import annotations

import math

import numpy as np

MODES = ("phase", "pivot", "later", "later-full")
PIVOT = ((100.43696, 150.50593, 72.77610, 20.22585, 5.27210, 2.74161, 0.14347, -0.45552, 0.12130, 0.21714, -0.05636, -0.18603, 0.08674),
         (95.59100, 133.12982, 79.01320, 27.57816, 2.38511, -0.57502, 1.06569, 0.78636, 0.20115, -0.21826, -0.40245, -0.06212, 0.37558),
         (98.98993, 77.54526, 63.62081, 39.42127, 14.45661, 1.11056, -0.92478, -0.14188, -0.36870, -1.20127, -0.49255, 0.24555, 0.84127),
         (146.42359, 4.69687, 16.76801, 25.41942, 22.67817, 13.14942, 4.44626, -0.87094, -1.99251, -1.52879, -0.61592, 0.07049, 0.27079))
HOLD = 5.0
# SCIENCE-01/02: median lookback (solid angle) of the visible second image of 6-17 r_g, same variable, not held (tools/science02_fit.py).
LATER = (123.02781, 158.78706, 66.24958, 21.86551, 7.09665, 1.78344)
LATER_FROM, LATER_FULL = 60.0, 30.0      # r_g: outside the first D_l = D_p (no second map is made); inside the second D_l is the fit
LATER_UNIT = 5                           # free in the scene draws (the field generator's records use it while generating)
RANGE = (0.75, 300.0)                    # observer radii the fits cover
NORMAL = (math.sin(math.radians(8)) * math.sin(math.radians(68)), math.cos(math.radians(8)) * math.sin(math.radians(68)), math.cos(math.radians(68)))


def defines(argv) -> str:
    mode = getattr(argv, "disk_delay", "")
    if not mode:
        return ""
    if mode not in MODES:
        raise ValueError(f"disk_delay must be one of {MODES}")
    if not argv.disk_extent > 0 or argv.disk_domain_basis != "cool" or argv.lens_disk == "off" or argv.disk_outer_smooth:
        raise ValueError("disk_delay needs the extended disk with the cool basis and a lens_disk mode, without disk_outer_smooth")
    return "#define DISK_DELAY\n" + ("#define DISK_DELAY_LATER\n" if mode.startswith("later") else "")


def pivot(radius: float) -> np.ndarray:
    """Reference lookback (M) of the four material domains for an observer at `radius`."""
    a, b = math.log(2.75), math.log(302.0)
    x = (2 * math.log(max(radius, HOLD) + 2) - a - b) / (b - a)
    return np.array([np.polynomial.chebyshev.chebval(x, c) for c in PIVOT])


def later(radius: float) -> float:
    """Lookback (M) of the later images' inner slice: D_p outside 60 r_g, the second image's median inside 30, a smoothstep in ln r between."""
    a, b = math.log(2.75), math.log(302.0)
    x = (2 * math.log(radius + 2) - a - b) / (b - a)
    s = min(max(math.log(LATER_FROM / radius) / math.log(LATER_FROM / LATER_FULL), 0.0), 1.0)
    s = s * s * (3 - 2 * s)
    first = float(pivot(radius)[0])
    return first if s == 0.0 else first + s * (float(np.polynomial.chebyshev.chebval(x, LATER)) - first)


class LaterMap:
    """The later images' response map of the inner domain. It is made with the first map's own generator, textures and mip chain, which are then
    reused: `full` keeps every level, otherwise levels 1 and up become a chain of half the side over the same extent. Texture gradients are in
    uv, so the hardware picks the same stored level either way and only clamps where level 0 was wanted."""

    def __init__(self, context, flow, full: bool):
        import moderngl
        source = flow.radiance.map
        self.context, self.level, self.time = context, 0 if full else 1, None
        side = source.size[0] >> self.level
        self.map = context.texture((side, side), 4, dtype="f2")
        self.map.filter, self.map.anisotropy = source.filter, source.anisotropy
        self.map.repeat_x = self.map.repeat_y = False
        self.framebuffer = context.framebuffer(color_attachments=[self.map])
        self.program = context.program(vertex_shader="#version 330\nvoid main(){ vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1); gl_Position = vec4(4.0 * p - 1.0, 0.0, 1.0); }",
                                       fragment_shader="#version 330\nuniform sampler2D source;\nuniform int level;\nout vec4 color;\nvoid main() { color = texelFetch(source, ivec2(gl_FragCoord.xy), level); }")
        self.quad = context.vertex_array(self.program, [])

    def update(self, flow, time: float, tiles: int) -> None:
        """Leaves the generator holding `time`: the caller then makes the first map."""
        import moderngl
        if self.time == time:
            return
        flow.update(time, tiles=tiles)
        flow.radiance.update(flow)
        previous = self.context.fbo
        self.framebuffer.use()
        flow.radiance.map.use(location=0)
        self.program["source"].value, self.program["level"].value = 0, self.level
        self.quad.render(mode=moderngl.TRIANGLES, vertices=3)
        self.map.build_mipmaps()
        try:
            previous.use()
        except AttributeError:
            pass
        self.time = time

    def nbytes(self) -> int:
        return int(self.map.size[0] ** 2 * 8 * 4 / 3)

    def release(self) -> None:
        for item in (self.framebuffer, self.map, self.quad, self.program):
            item.release()


class DiskDelay:
    """Chooses the domains' slices and tells the scene shader which ones it holds."""

    def __init__(self, mode: str, clock_scale: float, fall, flow=None):
        if getattr(fall, "start_radius", RANGE[1]) > RANGE[1]:
            raise ValueError(f"disk_delay is fitted for observers from {RANGE[1]:g} to {RANGE[0]:g} r_g")
        self.mode, self.scale, self.fall = mode, clock_scale, fall
        self.rate = clock_scale * 1.4 * 6 ** 1.5 / 4            # generator pattern speed x r^1.5 per M
        self.left = self.right = (0.0, 0.0, 0.0, 0.0)            # weights of a ladder of slices (tools/science01_methods.py); 0: one slice
        self.image = 0
        self.later_map = LaterMap(flow.context, flow, mode == "later-full") if mode.startswith("later") else None
        self.later_held = None                                   # generator time of the later map in use; None: the first map serves every image
        self.checked = False

    def lookbacks(self, proper_time: float) -> np.ndarray:
        return np.zeros(4) if self.mode == "phase" else pivot(self.fall.radius_at_time(proper_time))

    def update(self, flow, disk_time: float, tiles: int) -> None:
        """Fields for a frame whose observer clock reads disk_time (generator units, = scale T_obs / 4)."""
        observer = 4 * disk_time / self.scale
        times = disk_time - self.scale * self.lookbacks(observer) / 4
        if self.later_map is not None:
            radius = self.fall.radius_at_time(observer)
            wanted = later(radius)
            self.later_held = None if wanted == float(pivot(radius)[0]) else float(disk_time - self.scale * wanted / 4)
            if self.later_held is not None:
                self.later_map.update(flow, self.later_held, tiles)       # first: the same field and map textures then take the first images' slice
        flow.extra.times = tuple(float(t) for t in times[1:])
        flow.update(float(times[0]), tiles=tiles)

    def bind(self, program, flow, proper_time: float) -> None:
        """Lookback of the slices actually held, seen from the exact time of the rays drawn next (a sub-sample may reuse a field)."""
        held = (flow.time, *flow.extra.times)
        for name, value in (("disk_delay_slice", tuple(proper_time - 4 * t / self.scale for t in held)), ("disk_delay_left", tuple(self.left)), ("disk_delay_right", tuple(self.right)), ("disk_delay_rate", self.rate), ("disk_delay_image", self.image)):
            if name in program:
                program[name].value = value
        if self.later_map is not None:
            on = self.later_held is not None
            self.later_map.map.use(location=LATER_UNIT)
            for name, value in (("disk_delay_later_map", LATER_UNIT), ("disk_delay_later_on", int(on)), ("disk_delay_later_slice", proper_time - 4 * self.later_held / self.scale if on else 0.0)):
                if name in program:
                    program[name].value = value
        if not self.checked:
            self.check(program)
            self.checked = True

    def check(self, program) -> None:
        """The lookback fits belong to the film's inclination; no other sampler may share the later map's unit."""
        if "disk_normal" in program and not np.allclose(program["disk_normal"].value, NORMAL, atol=1e-6):
            raise ValueError("disk_delay is fitted for the film's disk inclination")
        for name in program:
            member = program[name]
            if self.later_map is not None and name != "disk_delay_later_map" and getattr(member, "gl_type", 0) in (0x8B5E, 0x8DD2, 0x8DCA, 0x8B60, 0x8B5F, 0x8DC1) and member.value == LATER_UNIT:
                raise RuntimeError(f"sampler {name} shares texture unit {LATER_UNIT} with the later images' map")

    def release(self) -> None:
        if self.later_map is not None:
            self.later_map.release()
