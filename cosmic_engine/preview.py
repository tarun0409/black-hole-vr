import json
from importlib.resources import files
from math import cos, degrees, pi, radians, sin, tan
from pathlib import Path

import moderngl
import moderngl_window

from .camera import Camera
from .flow import FlowField, FlowSettings, flow_defines, flow_sources
from .infall import END_RADIUS, HORIZON_RADIUS, InfallTimeline, RadialInfall
from .plasma import DISK_EXPERIMENTS, PLASMA_OPTIONS, resolve_plasma
from .preview_options import TONE_CURVES, add_scene_arguments, timing_label


class ShaderPreview(moderngl_window.WindowConfig):
    gl_version = (3, 3)
    title = "Cosmic Engine"
    aspect_ratio = None

    add_arguments = staticmethod(add_scene_arguments)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        for key in ("GL_VENDOR", "GL_RENDERER", "GL_VERSION"):
            print(f"{key} = {self.ctx.info[key]}", flush=True)

        shaders = files("cosmic_engine").joinpath("shaders")
        self.scene = self.argv.scene
        self.pan = self.argv.pan
        self.panorama = self.argv.projection == "equirectangular"
        self.has_camera = self.scene != "waves"
        self.has_black_hole = self.scene in ("black-hole", "infall")
        self.plasma = resolve_plasma(self.argv.disk_preset, {
            field: getattr(self.argv, f"plasma_{field}") for field in PLASMA_OPTIONS
        })
        self.cinematic = self.argv.look == "cinematic" or (
            self.argv.look == "auto" and self.scene == "infall" and self.argv.video_minutes is not None
        )
        start_radius = self.argv.fall_start or (60.0 if self.argv.video_minutes else 30.0)
        self.fall = RadialInfall(start_radius) if self.scene == "infall" else None
        self.timeline = (
            InfallTimeline(self.argv.video_minutes * 60) if self.fall and self.argv.video_minutes else None
        )
        self.playback_time = 0.0
        self.fall_time = 0.0
        self.animation_time = 0.0
        self.last_render_time = 0.0
        self.paused = False
        fragment = "black_hole.frag" if self.has_black_hole else "universe.frag"
        self.flow_settings = None
        if self.has_black_hole and getattr(self.argv, "disk_flow", "off") != "off":
            self.flow_settings = FlowSettings(
                field=self.argv.disk_flow, mapping=self.argv.disk_flow_mapping, size=self.argv.disk_flow_size,
                seed=self.argv.disk_flow_seed, lod_bias=self.argv.disk_flow_lod_bias,
                sigma=self.argv.disk_flow_sigma, flux_exponent=self.argv.disk_flow_flux_exponent,
                temperature_exponent=self.argv.disk_flow_temperature_exponent,
                detail_gain=self.argv.disk_flow_detail_gain, palette=self.argv.disk_flow_palette,
                blackbody_peak_k=self.argv.disk_flow_blackbody_peak,
                morph=tuple(tuple(item) for item in json.loads(self.argv.disk_flow_morph)),
                anisotropic=getattr(self.argv, "disk_flow_anisotropic", False))
        self.flow = None
        if self.has_camera:
            sources = ["universe.glsl", fragment]
            defines = ""
            if self.flow_settings:
                defines += "#define FLOW_DISK\n" + "".join(f"#define {d}\n" for d in flow_defines(self.flow_settings))
                if self.argv.disk_flow_diagnostics:
                    defines += "#define FLOW_DIAGNOSTICS\n"
                for offset, name in enumerate(flow_sources(self.flow_settings)[1:]):
                    sources.insert(1 + offset, name)
            if self.has_black_hole:
                sources.insert(1, "schwarzschild.glsl")
                if self.argv.disk_experiment != "off":
                    defines += f"#define DISK_EXPERIMENT {DISK_EXPERIMENTS.index(self.argv.disk_experiment)}\n"
                if self.argv.disk_color == "gold":
                    defines += "#define GOLD_DISK_COLOR\n"
                if self.plasma:
                    defines += "#define PLASMA_DISK\n"
                    if self.argv.disk_diagnostics:
                        defines += "#define DISK_DIAGNOSTICS\n"
                    sources.insert(2, "plasma_disk.glsl")
                lens_mode = getattr(self.argv, "lens_footprint", "off")
                lens_disk = getattr(self.argv, "lens_disk", "off")
                if lens_mode != "off" or lens_disk != "off":
                    from .lens import defines as lens_defines
                    defines += lens_defines(lens_mode, lens_disk)
                    sources.insert(len(sources) - 1, "lens_footprint.glsl")
                    if lens_disk != "off":
                        sources.insert(len(sources) - 1, "lens_disk.glsl")
                if getattr(self.argv, "ring_view", "off") != "off":
                    # RING-01/01 diagnostic views, before the lens modules (they read ring_sky_part).
                    defines += "#define RING_VIEW\n"
                    at = sources.index("lens_footprint.glsl") if "lens_footprint.glsl" in sources else len(sources) - 1
                    sources.insert(at, "ring_view.glsl")
            self.sky = None
            if getattr(self.argv, "sky_model", "s0") != "s0":
                # SKY-01: the population-model sky, before universe.glsl (whose sample_universe calls it).
                defines += "#define SKY_CATALOGUE\n"
                if self.argv.sky_model.startswith("sky02"):
                    defines += "#define SKY_PARENT_PSF\n"      # SKY-01/02: sub-samples keep the parent's star kernel
                    defines += "#define SKY_GALAXY_V2\n"       # SKY-01/02: structured galaxies
                    defines += "#define SKY_BRIGHT\n"          # SKY-01/02: explicit bright stars in the fallback
                    defines += "#define SKY_GAIN\n"            # SKY-01/02: artistic sky-to-disk ratio (default 1)
                if self.argv.sky_model.startswith("sky02p"):
                    defines += "#define SKY_SIGNIFICANCE\n"    # SKY-01/03 P1: radiative significance criterion
                if self.argv.sky_model.endswith("-geo"):
                    defines += "#define GEOMETRY_ONLY\n"     # diagnostic: no frequency factors anywhere
                if self.argv.sky_model in ("sky02s", "sky02gs", "sky02a", "sky02ga"):
                    defines += "#define SKY_SPECTRAL\n"       # LIGHT-01/01: spectral transport of the sky
                if self.argv.sky_model in ("sky02a", "sky02ga"):
                    defines += "#define SPEC_ATMOSPHERE\n"    # LIGHT-01/02: atmospheres, linear population maps
                sources.insert(0, "sky_catalogue.glsl")
            disk_spectral = getattr(self.argv, "disk_spectral", "off")
            if self.has_black_hole and disk_spectral != "off":
                if not self.flow_settings:
                    raise ValueError("--disk-spectral needs the flow disk (--disk-flow)")
                defines += "#define SPECTRAL_DISK\n"          # LIGHT-01/01: thermal disk emission models
                if getattr(self.argv, "disk_radiance_filter", False):
                    version = getattr(self.argv, "disk_radiance_version", 1)
                    if self.argv.disk_flow_anisotropic or version == 1 and (disk_spectral != "D2" or getattr(self.argv, "disk_flux_limit", 0.0)):
                        raise ValueError("--disk-radiance-filter: D1, D3 and --disk-flux-limit need --disk-radiance-version 2; no anisotropic flow")
                    defines += f"#define DISK_RADIANCE_FILTER {version}\n"
                elif getattr(self.argv, "disk_flux_limit", 0.0):
                    raise ValueError("--disk-flux-limit needs --disk-radiance-filter and version 2")
            if self.has_black_hole and getattr(self.argv, "legacy_g_cap", 4.0) != 4.0:
                defines += f"#define LEGACY_G_CAP {float(self.argv.legacy_g_cap):.1f}\n"
            if getattr(self.argv, "scene_f32", False):
                defines += "#define SCENE_F32\n"
            if getattr(self.argv, "disk_edge_exact", False):
                defines += "#define DISK_EDGE_EXACT\n"         # CINEMA-01/01
            if getattr(self.argv, "disk_extent", 0.0) > 0:
                if getattr(self.argv, "disk_radiance_version", 1) != 2 or not getattr(self.argv, "disk_radiance_filter", False):
                    raise ValueError("--disk-extent needs the filtered thermal material (--disk-radiance-filter, version 2)")
                from .disk_domains import scene_defines
                defines += scene_defines(self.argv)           # JOURNEY-01/01: extended disk, outer material domains
                if getattr(self.argv, "disk_delay", ""):
                    from .disk_delay import defines as delay_defines
                    defines += delay_defines(self.argv)       # SCIENCE-01/01: emission times (after lens_disk.glsl, whose footprint it maps)
                    sources.insert(len(sources) - 1, "disk_delay.glsl")
            if "SKY_SPECTRAL" in defines or "SPECTRAL_DISK" in defines:
                sources.insert(0, "light_spectral.glsl")
            fragment_shader = "#version 330 core\n" + defines + "\n".join(
                shaders.joinpath(name).read_text(encoding="utf-8")
                for name in sources
            )
        else:
            fragment_shader = shaders.joinpath("preview.frag").read_text(encoding="utf-8")
        vertex_shader = shaders.joinpath("preview.vert").read_text(encoding="utf-8")
        self.program = self.ctx.program(vertex_shader=vertex_shader, fragment_shader=fragment_shader)
        self.triangle = self.ctx.vertex_array(self.program, [])
        if getattr(self, "sky", None) is None and getattr(self.argv, "sky_model", "s0") != "s0":
            from .sky_catalogue import build, preset
            self.sky = build(preset(self.argv.sky_model), progress=lambda m: print("sky model:", m, flush=True)).upload(self.ctx)
            self.sky.bind(self.program)
        self.disk_spectral = None
        if self.has_black_hole and getattr(self.argv, "disk_spectral", "off") != "off":
            from .spectral_gpu import disk_textures, set_disk_uniforms
            self.disk_spectral = disk_textures(self.ctx)
            self.disk_spectral.bind(self.program)
            set_disk_uniforms(self.program, self.argv)
        if self.flow_settings:
            self.flow = FlowField(self.ctx, vertex_shader, self.flow_settings, 6.0, self.argv.disk_outer_radius)
            if getattr(self.argv, "lens_disk", "off") != "off":
                from .lens import disk_anisotropy
                self.flow.texture.anisotropy = disk_anisotropy(self.argv.lens_disk)
            if self.disk_spectral is not None and getattr(self.argv, "disk_flux_power", 1.0) != 1.0:
                from .spectral_gpu import flux_power_norm
                if "disk_spec_norm" in self.program:
                    self.program["disk_spec_norm"].value = flux_power_norm(self.flow, self.argv.disk_flux_power)
            if getattr(self.argv, "disk_radiance_filter", False):
                if self.argv.disk_radiance_version == 2:
                    from .disk_material import DiskMaterial
                    self.flow.radiance = DiskMaterial(self.ctx, vertex_shader, self.flow, self.argv.disk_spectral, self.argv.disk_t_peak,
                                                      self.argv.disk_flux_power, self.argv.disk_flux_limit, self.argv.disk_fcol)
                else:
                    from .disk_radiance import DiskRadiance
                    self.flow.radiance = DiskRadiance(self.ctx, vertex_shader, self.flow, self.argv.disk_flux_power)
            if getattr(self.argv, "disk_extent", 0.0) > 0:
                from .disk_domains import DiskDomains
                self.flow.extra = DiskDomains(self.ctx, vertex_shader, self.flow, self.argv)
            print(f"Experimental disk field {self.flow_settings.field}, mapping {self.flow_settings.mapping}, "
                  f"{self.flow_settings.size}² texture", flush=True)
        self.display = None
        if self.cinematic:
            from .postprocess import CinematicDisplay

            make = CinematicDisplay
            if getattr(self.argv, "display", "legacy") == "cinema":      # CINEMA-01/01: the spherical presentation pipeline
                from .cinema import display_from_options
                make = None
                self.display = display_from_options(self.ctx, vertex_shader, self.argv, self.panorama)
            if make is not None:
                self.display = CinematicDisplay(self.ctx, vertex_shader, self.argv.bloom, panorama=self.panorama,
                                                tone_curve=TONE_CURVES.index(getattr(self.argv, "tone_curve", "phase5")),
                                                scene_dtype="f4" if getattr(self.argv, "scene_f32", False) else "f2")
        self.score = None
        if self.fall and self.argv.audio:
            from .ambient import AmbientScore

            self.score = AmbientScore(self.argv.audio_volume)
            print(f"Ambient audio backend = {self.score.driver}", flush=True)
            if self.score.driver in ("SilentDriver", "unavailable"):
                print("Ambient audio has no active output device.", flush=True)
        self.narration = None
        if self.timeline and self.argv.narration:
            from pyglet.text import Label

            from .narration import StationNarration, TARGET_DESIGNATION, TARGET_NAME

            self.narration = StationNarration(self.argv.preview_speed, self.argv.audio_volume, self.argv.narration_dir)
            self.target_label = Label(
                f"{TARGET_NAME.upper()}  ·  {TARGET_DESIGNATION}",
                font_name="Segoe UI", font_size=14, anchor_y="top", color=(219, 231, 242, 255),
            )
            self.caption_label = Label(
                font_name="Segoe UI", font_size=13, anchor_x="center", anchor_y="bottom",
                align="center", multiline=True, width=500, color=(234, 241, 248, 255),
            )
        self.elapsed = 0.0
        self.frame_count = 0
        self.camera = Camera()
        if self.has_camera:
            self.program["equirectangular"].value = self.panorama
            if "star_seed" in self.program:     # unused (optimised out) with the SKY-01 catalogue sky
                self.program["star_seed"].value = self.argv.seed
            self.program["tan_half_fov"].value = tan(radians(self.argv.fov) / 2)
            # DISK-01/10 spatial sampling hooks: whole-pixel rays by default (offline renderer sets them).
            if "footprint_scale" in self.program:
                self.program["footprint_scale"].value = 1.0
        if self.has_black_hole:
            mode = 2 if self.fall else ("off", "fast", "schwarzschild").index(self.argv.lensing)
            self.program["lensing_mode"].value = mode
            self.program["infalling"].value = self.fall is not None
            inclination = radians(self.argv.disk_inclination)
            roll = radians(8)
            self.program["disk_normal"].value = (
                sin(roll) * sin(inclination), cos(roll) * sin(inclination), cos(inclination)
            )
            self.program["disk_outer_radius"].value = self.argv.disk_outer_radius
            self.program["disk_luminosity"].value = self.argv.disk_luminosity
            self.program["exposure"].value = 2 ** self.argv.exposure
            self.program["render_hdr"].value = self.cinematic
            if "scene_scale" in self.program:
                self.program["scene_scale"].value = 1.0
            if self.plasma:
                for field in PLASMA_OPTIONS:
                    self.program[f"plasma_{field}"].value = getattr(self.plasma, field)

    def update_camera(self, frametime: float) -> None:
        keys = self.wnd.keys
        pressed = self.wnd.is_key_pressed
        if pressed(keys.R):
            self.camera = Camera()
            self.fall_time = 0.0
            self.playback_time = 0.0
            self.paused = False
        else:
            turn = (pressed(keys.RIGHT) - pressed(keys.LEFT), pressed(keys.UP) - pressed(keys.DOWN))
            move = (
                pressed(keys.D) - pressed(keys.A),
                pressed(keys.E) - pressed(keys.Q),
                pressed(keys.W) - pressed(keys.S),
            )
            self.camera.update(frametime, turn, move, speed=0.0 if self.fall else 2.0)
            if self.pan:
                self.camera.rotate(radians(12) * max(0.0, min(frametime, 0.1)), 0.0)
        right, up, forward = self.camera.basis()
        self.program["camera_right"].value = right
        self.program["camera_up"].value = up
        self.program["camera_forward"].value = forward
        self.program["camera_position"].value = self.camera.position
        if self.fall:
            radius = self.fall.radius_at_time(self.fall_time)
            self.program["observer_radius"].value = radius
            if "lens_critical_offset" in self.program:
                from .lens import set_uniforms
                set_uniforms(self.program, radius, seed=self.argv.seed)
            if self.narration:
                self.caption_label.text = self.narration.update(self.playback_time, self.timeline.duration, self.paused)
            if self.score:
                # Pyglet's default listener faces -Z. Express the inward cue in camera space.
                direction = (-right[2], -up[2], forward[2])
                progress = self.fall_time / self.fall.time_at_radius(END_RADIUS)
                envelope = 1.0
                if self.timeline:
                    envelope = min(1.0, self.playback_time / 2.0, (self.timeline.duration - self.playback_time) / 8.0)
                if self.narration and self.narration.player and self.narration.player.playing:
                    envelope *= 0.27
                self.score.update(progress, envelope, direction, not self.paused and radius > END_RADIUS)

    def on_close(self) -> None:
        if self.narration:
            self.narration.close()
        if self.score:
            self.score.close()
            self.score = None

    def on_key_event(self, key, action, modifiers) -> None:
        if self.fall and action == self.wnd.keys.ACTION_PRESS:
            if key == self.wnd.keys.SPACE:
                self.paused = not self.paused
            elif key == self.wnd.keys.B:
                self.camera.rotate(pi, -2.0 * self.camera.pitch)

    def on_mouse_drag_event(self, x: int, y: int, dx: int, dy: int) -> None:
        if self.has_camera:
            self.camera.rotate(radians(0.15 * dx), radians(-0.15 * dy))

    def on_render(self, time: float, frametime: float) -> None:
        width, height = self.wnd.buffer_size
        if width <= 0 or height <= 0:
            return

        self.draw_scene(time, frametime, (width, height))
        if self.narration and not self.panorama:
            if 1.0 <= self.playback_time < 8.0:
                self.target_label.position = (width * 0.05, height * 0.92, 0)
                self.target_label.draw()
            if self.caption_label.text:
                self.caption_label.position = (width / 2, height * 0.08, 0)
                self.caption_label.width = max(1, round(width * 0.72))
                self.caption_label.draw()
        self.update_title(width, height, frametime)

    def draw_scene(self, time: float, frametime: float, size: tuple[int, int], *, fixed_time: bool = False) -> None:
        self.program["resolution"].value = size
        if self.fall:
            if fixed_time:
                if self.timeline:
                    self.playback_time = min(time, self.timeline.duration)
                    self.fall_time = self.timeline.proper_time_at(self.playback_time, self.fall)
                else:
                    self.fall_time = min(time * self.argv.fall_rate, self.fall.time_at_radius(END_RADIUS))
            elif not self.paused:
                elapsed = max(0.0, time - self.last_render_time)
                if self.timeline:
                    self.playback_time = min(
                        self.timeline.duration, self.playback_time + elapsed * self.argv.preview_speed
                    )
                    self.fall_time = self.timeline.proper_time_at(self.playback_time, self.fall)
                else:
                    end_time = self.fall.time_at_radius(END_RADIUS)
                    self.fall_time = min(end_time, self.fall_time + elapsed * self.argv.fall_rate)
            self.last_render_time = time
        if self.has_camera:
            self.update_camera(frametime)
        if self.scene != "universe":
            animation_time = self.fall_time / (4.0 if self.timeline else self.argv.fall_rate) if self.fall else time
            self.set_animation_time(animation_time)
        self.render_frame(size)

    def set_animation_time(self, time: float) -> None:
        """Single disk clock for the legacy texture uniform and the experimental field."""
        self.animation_time = time
        uniform = self.program.get("elapsed_time", None)
        if uniform is not None:
            uniform.value = time

    def render_frame(self, size: tuple[int, int]) -> None:
        """Draw the current state into the bound framebuffer. Capture tools call this too."""
        if self.flow:
            self.flow.update(self.animation_time)
            self.flow.bind(self.program)
        if self.display:
            self.display.draw(self.triangle, size)
        else:
            self.triangle.render(mode=moderngl.TRIANGLES, vertices=3)

    def update_title(self, width: int, height: int, frametime: float) -> None:
        if frametime > 0:
            self.elapsed += frametime
            self.frame_count += 1
        if self.elapsed >= 0.5:
            label = timing_label(self.frame_count, self.elapsed)
            title = f"{self.title} | {width}x{height} | {label}"
            if self.has_camera:
                yaw = degrees(self.camera.yaw)
                pitch = degrees(self.camera.pitch)
                title += f" | Yaw {yaw:.1f}° Pitch {pitch:.1f}° | Drag to look"
            if self.fall:
                radius = self.fall.radius_at_time(self.fall_time)
                if abs(radius - HORIZON_RADIUS) < 1e-6:
                    location = "Horizon"
                else:
                    location = "Outside" if radius > HORIZON_RADIUS else "Inside"
                title = (f"{self.title} | {location} | r={radius:.3f} r_g | "
                         f"Proper time {self.fall_time:.2f} t_g | {label}")
                if self.timeline:
                    minutes, seconds = divmod(int(round(self.playback_time, 9)), 60)
                    title += f" | Video {minutes}:{seconds:02d} ({100 * self.playback_time / self.timeline.duration:.1f}%)"
                if self.paused:
                    title += " | Paused"
                if radius <= END_RADIUS:
                    title += " | End of preview"
            self.wnd.title = title
            self.elapsed = 0.0
            self.frame_count = 0


def run_preview(
    size: tuple[int, int], *, vsync: bool, scene: str, seed: int, fov: float, pan: bool = False,
    exposure: float = 0.0, disk_luminosity: float = 1.0,
    disk_outer_radius: float = 18.0, disk_inclination: float = 68.0,
    lensing: str = "fast", fall_rate: float = 4.0,
    video_minutes: float | None = None, preview_speed: float = 1.0,
    look: str = "auto", bloom: float = 0.16, fall_start: float | None = None, audio: bool = False,
    audio_volume: float = 0.8,
    narration: bool = False, narration_dir: Path | None = None,
    projection: str = "perspective", frame: Path | None = None, at: float = 0.0, benchmark: bool = False,
    disk_preset: str = "legacy", plasma_overrides: dict[str, float | None] | None = None,
    disk_experiment: str = "off", disk_color: str = "neutral", flow_args: list[str] | None = None,
    tone_curve: str = "phase5",
) -> None:
    args = [
        "--window", "pyglet", "--size", f"{size[0]}x{size[1]}", "--vsync", str(vsync),
        "--scene", scene, "--seed", str(seed), "--fov", str(fov),
        "--exposure", str(exposure), "--disk-luminosity", str(disk_luminosity),
        "--disk-outer-radius", str(disk_outer_radius), "--disk-inclination", str(disk_inclination),
        "--lensing", lensing,
        "--fall-rate", str(fall_rate),
        "--look", look, "--bloom", str(bloom),
        "--projection", projection,
        "--disk-preset", disk_preset,
        "--disk-experiment", disk_experiment, "--disk-color", disk_color,
    ]
    for field, value in (plasma_overrides or {}).items():
        if value is not None:
            args.extend((PLASMA_OPTIONS[field][0], str(value)))
    args.extend(flow_args or [])
    if tone_curve != "phase5":
        args += ["--tone-curve", tone_curve]
    if pan:
        args.append("--pan")
    if video_minutes is not None:
        args += ["--video-minutes", str(video_minutes), "--preview-speed", str(preview_speed)]
    if fall_start is not None:
        args += ["--fall-start", str(fall_start)]
    if audio and not (frame or benchmark):
        args.append("--audio")
    if narration and not (frame or benchmark):
        args.append("--narration")
    if narration_dir is not None:
        args += ["--narration-dir", str(narration_dir)]
    if audio or narration:
        args += ["--audio-volume", str(audio_volume)]
    if frame or benchmark:
        from .capture import capture_preview

        capture_preview(ShaderPreview, args, size, at, frame, benchmark)
    else:
        moderngl_window.run_window_config(ShaderPreview, args=args)
