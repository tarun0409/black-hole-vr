"""Offline production renderer (DISK-01/10).

Renders film frames through the same scene code as the interactive preview
(ShaderPreview, CinematicDisplay, FlowField), adding what a film needs:

* Named, overridable configurations (`PRESETS`, `RenderConfig`). The D09 release
  candidate is a preset; nothing here changes the interactive defaults.
* Temporal integration: a centred box shutter with stratified midpoint sub-frames.
  Each sub-frame evaluates the film timeline (observer proper time, radius and the
  disk clock = proper time / 4) and the shot's camera at its own time. Scene-linear
  radiance is accumulated in float32; bloom, grading and the tone curve run once.
* A deterministic sample schedule: `temporal_samples` normally, `strong_samples` once
  the observer is inside `strong_radius`, stepping through powers of two over the
  `ramp_seconds` before that time.
* Spatial supersampling: s x s stratified sub-pixel rays per output pixel, each with
  the sub-pixel footprint, accumulated with the temporal samples. The disk field is
  generated once per temporal sample and reused by every spatial sample.
* Field reuse: "exact" (regenerate at every temporal sample, the reference), "adaptive"
  (R3: the exposure is split into m equal strata, m = ceil(d / field_texel_bound) where d
  is the inner disk edge's predicted displacement over the exposure in field texels,
  capped at the sample count; every sample uses its stratum's field) and, for
  experiments, "midpoint" (one field per exposure) and "endpoints" (fields at the
  exposure ends, channels interpolated linearly before emission mapping).
* Shots: a camera orientation over a film interval. Exposures never leave the shot or
  the film: a window that would cross a boundary is shifted inside it, and the shift
  is recorded in the frame metadata.
* Resumable output: one PNG and one JSON sidecar per frame, keyed by the
  configuration digest; frames whose sidecar matches are skipped. Or streamed output:
  frames piped to FFmpeg (no image files), resumable per segment.
* Profiling: with `profile=True` every phase ends with a GPU synchronization so the
  per-phase wall times are attributable (otherwise GPU work is asynchronous and lands
  in whichever phase next waits for it, normally the readback).

Run: python -m cosmic_engine.offline --preset D09 --shot close-disk --frames 0 120 --out DIR
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, fields, replace
import hashlib
import json
from math import log2, radians
from pathlib import Path
import time as clock

import moderngl
import numpy as np
import pyglet

# TEMPORAL-01/01: pyglet's hidden shadow window shares its object space with every window, so the GL objects of a closed
# renderer stayed allocated (331 MiB of VRAM per 1024 x 512 renderer, without bound) and pyglet's own objects were deleted
# later, after their context (the "glDeleteProgram is not exported" exceptions at teardown). Offline renderers own their
# context outright; set before any pyglet window exists. The interactive preview is unaffected.
pyglet.options["shadow_window"] = False
import moderngl_window  # noqa: E402

from .camera import Camera
from .delivery import DELIVERY
from .infall import InfallTimeline, RadialInfall

FILM_SECONDS = 300.0


@dataclass(frozen=True)
class RenderConfig:
    name: str = "custom"
    # Scene: the Phase 5 film.
    video_minutes: float = 5.0
    fall_start: float = 60.0
    lensing: str = "schwarzschild"
    star_seed: int = 42
    fov: float = 65.0
    disk_luminosity: float = 1.0
    disk_outer_radius: float = 18.0
    disk_inclination: float = 68.0
    bloom: float = 0.16
    look: str = "cinematic"
    # Disk material ("off" keeps the legacy disk).
    disk_flow: str = "off"
    field_size: int = 4096
    flow_seed: int = 42
    mapping: str = "A"
    intermittent_share: float | None = None
    temperature_exponent: float | None = None
    palette: str = "legacy"
    tone_curve: str = "phase5"
    exposure: float = 0.0
    anisotropic: bool = False
    # Output.
    projection: str = "equirectangular"
    width: int = 7680
    height: int = 3840
    fps: float = 60.0
    # Temporal sampling. shutter_degrees 0 is a point sample at the frame time.
    shutter_degrees: float = 0.0
    temporal_samples: int = 1
    strong_samples: int = 1
    strong_radius: float = 5.0
    ramp_seconds: float = 2.0
    # Spatial sampling: sub-pixel samples per axis (1 point, 2 for 2x2).
    spatial_samples: int = 1
    # Field: exact | midpoint | endpoints | adaptive. "adaptive" (R3) regenerates the field
    # ceil(d / field_texel_bound) times per exposure, where d is the inner disk edge's predicted
    # displacement over the exposure in field texels (capped at the temporal sample count).
    field_reuse: str = "exact"
    field_texel_bound: float = 1.0
    # Clock: "film" (disk time = observer proper time / 4) or "diagnostic" (observer held at the
    # shot's start, disk time = film seconds), the accelerated stress clock of iterations 07-09.
    clock: str = "film"
    # LENS-01/02 experimental lens-aware pixel footprints (cosmic_engine/lens.py); "off" is production.
    lens_footprint: str = "off"
    # LENS-01/03 experimental lensed disk footprints (cosmic_engine/lens.py DISK_MODES); "off" is production.
    lens_disk: str = "off"
    # RING-01/01 image-order diagnostic views (cosmic_engine/ring.py); "off" is production.
    ring_view: str = "off"
    # SKY-01 background universe: "s0" is production; "sky01" the experimental population-model sky.
    sky_model: str = "s0"
    # LIGHT-01/01 experiments (defaults are production and are left out of the digest).
    disk_spectral: str = "off"        # off (D0, the accepted palette) | D1 | D2 | D3 thermal models
    disk_t_peak: float = 2.0e4        # K, the Page-Thorne profile's maximum effective temperature
    disk_fcol: float = 1.0            # D3 colour-correction factor
    disk_spec_scale: float = 0.0      # scene units per cd m^-2 (0: matched to D0's mean rest luminance)
    spectral_g_cap: float = 0.0       # > 0: cap g in the spectral tables (the frequency-cap experiment)
    legacy_g_cap: float = 4.0         # the RGB approximation's cap (production 4)
    scene_f32: bool = False           # float32 scene target without the 60,000 clamp (the HDR reference path)
    scene_scale: float = 1.0          # scene-linear scale before the render target, reversed in accumulation
    disk_g_mode: int = 0              # diagnostic decomposition of the disk's g (section 17); 0 is the full g
    disk_flux_power: float = 1.0      # LIGHT-01/02: local flux ~ m^p / <m^p> (phenomenological for p > 1)
    disk_limb: bool = False           # LIGHT-01/02: electron-scattering limb darkening
    disk_part_g: bool = False         # LIGHT-01/02: the disk's g per footprint part instead of the centre ray's
    disk_radiance_filter: bool = False  # LIGHT-01/02: filter the thermal material as radiance, not as the field
    disk_radiance_version: int = 1    # LIGHT-01/03: 2 is the consolidated material (disk_material.py), for D1, D2 and D3
    disk_flux_limit: float = 0.0      # LIGHT-01/03: bound X of the local flux ratio (version 2); 0: none
    disk_edge_exact: bool = False     # CINEMA-01/01: no rounding residue of the disk beyond its outer edge
    display: str = "legacy"           # CINEMA-01/01: legacy (postprocess.py) | cinema (cinema.py, equirectangular only)
    cinema_look: str = "C1"           # a name in cinema.LOOKS
    cinema_glare: str = ""            # override the look's glare or tone curve; "": as the look
    cinema_tone: str = ""
    cinema_exposure: float = 0.0      # stops added to the look's exposure
    output_bits: int = 8              # 10: uint16 frames for 10-bit encoding (cinema display)
    delivery: str = ""                # CINEMA-01/03: a name in delivery.DELIVERY (output code and tag); "": the look's own code, tagged BT.709
    boundary_refine: int = 0          # TEMPORAL-01/02: > 0: flagged pixels are integrated with n x m stratified samples (m = this)
    boundary_tau: float = 0.1         # range flag: (max - min) / mean of the base samples' luminance above tau, widened by one pixel
    boundary_flag: str = "geometric"  # geometric: within boundary_k pixels of the critical curve during the exposure | range |
                                      # hybrid: geometric, or range above boundary_tau where the brightest base sample exceeds boundary_bright
    boundary_k: float = 2.0           # half-width of the geometric band, in panorama pixels
    boundary_bright: float = 10.0     # hybrid: scene luminance of the bright sources refined by the range test
    boundary_total: int = 0           # > 0: m = max(1, boundary_total // n) per frame (the same boundary sample count whatever n), overriding boundary_refine
    disk_extent: float = 0.0          # JOURNEY-01/01 (experimental): outer radius of an extended disk (r_g); 0 keeps the 6-18 r_g disk.
                                      # The inner 6-18 r_g material is the frozen field; outer material comes from nested domains
    disk_domain_size: int = 2048      # texture side of each outer material domain
    disk_domain_sizes: str = ""       # JOURNEY-01/02 (experimental): per-domain sides, comma-separated (e.g. "4096,2048,2048");
                                      # empty: disk_domain_size for every domain
    disk_domain_prefilter: float = 0.0  # JOURNEY-01/02 (experimental): analytic texel prefilter of the outer domains' filaments,
                                      # sigma as a fraction of the domain texel; 0 = point-sampled (the JOURNEY-01/01 candidate)
    disk_domain_basis: str = "accepted"  # JOURNEY-01/02 (experimental): outer domains' response nodes: "accepted" or "cool"
                                      # (per-domain nodes and an extended colour slope, observed T to about 1,500 K)
    disk_domain_scales: str = ""      # JOURNEY-01/02 (experimental): per-domain filament scale factors on the r/10 law
    disk_domain_blend: float = 1.0    # JOURNEY-01/02 (experimental, cool basis): width of the D1/D2 and D2/D3 transitions as a fraction
                                      # of the overlap in ln r (1: the whole overlap); blending independent fields lowers contrast
    disk_domain_limits: str = ""      # JOURNEY-01/02 (experimental): per-domain flux bounds X (empty: disk_flux_limit)
    disk_outer_smooth: str = ""       # JOURNEY-01/03 (experimental, cool basis): "a,b": from a to b r_g the last domain's material fades to
                                      # its own mean response (no texture beyond b, so the disk may extend past the last domain)
    disk_outer_ramp: float = 0.0      # JOURNEY-01/03 (experimental): width (r_g) of the outer coverage ramp; 0: as disk_outer_edge
    journey: str = ""                 # JOURNEY-01/03 (experimental): a name in journey.SCHEDULES (its duration and start radius must match
                                      # video_minutes and fall_start); "": the accepted InfallTimeline
    sky_gain_scale: float = 1.0       # JOURNEY-01/03 (experimental, presentation): multiplies the sky's presentation gain
    exposure_curve: str = ""          # JOURNEY-01/03 (experimental, presentation): journey.exposure_curve name, the look's exposure as a
                                      # function of the observer's radius; "": the look's constant exposure
    disk_domain_crop: str = ""        # JOURNEY-01/04 (experimental): per-domain side in texels of the central part kept after calibration (0: all);
                                      # the texel, world coordinates, records and normalisation stay those of disk_domain_sizes
    disk_delay: str = ""              # SCIENCE-01/01 and 02 (experimental): "" shows the whole disk on the observer's time slice; "phase",
                                      # "pivot", "later" and "later-full" (disk_delay.py) approximate each crossing's emission time
    material_clock_scale: float = 1.0 # JOURNEY-01/01 (experimental): multiplies the material clock (disk_time = proper time / 4);
                                      # 1 / 5.14 turns the pattern at the Keplerian rate per M of observer proper time
    disk_outer_edge: str = "taper"    # extended disk's outer edge: "taper" (the accepted 1.8 r_g artistic ramp) or "sharp"
                                      # (a truncation antialiased over the pixel footprint only)
    boundary_field: str = "stratum"   # refinement sub-samples: "stratum" reuses the base stratum's disk field; "exact" computes each
                                      # sub-sample's own (R3 inside the refinement otherwise biases moving material)
    boundary_schedule: str = "separate"  # SCIENCE-01/03 (experimental): "separate" draws the boundary samples after the base samples, making every
                                      # field again; "fused" draws each base sample's boundary samples while its fields are still in place
    boundary_buffers: str = "separate"   # SCIENCE-01/03 (experimental): "separate" accumulations and a composite, or one "shared" accumulation that
                                      # the mask routes both kinds of sample into. Both options: the supported case only (boundary_reuse_problems)

    def scene_args(self) -> list[str]:
        args = ["--scene", "infall", "--look", self.look, "--lensing", self.lensing, "--seed", str(self.star_seed),
                "--fov", str(self.fov), "--exposure", str(self.exposure), "--bloom", str(self.bloom),
                "--disk-luminosity", str(self.disk_luminosity), "--disk-outer-radius", str(self.disk_outer_radius),
                "--disk-inclination", str(self.disk_inclination), "--fall-start", str(self.fall_start),
                "--projection", self.projection]
        if self.tone_curve != "phase5":
            args += ["--tone-curve", self.tone_curve]
        if self.lens_footprint != "off":
            args += ["--lens-footprint", self.lens_footprint]
        if self.lens_disk != "off":
            args += ["--lens-disk", self.lens_disk]
        if self.ring_view != "off":
            args += ["--ring-view", self.ring_view]
        if self.sky_model != "s0":
            args += ["--sky-model", self.sky_model]
        if self.disk_spectral != "off":
            args += ["--disk-spectral", self.disk_spectral, "--disk-t-peak", str(self.disk_t_peak), "--disk-fcol", str(self.disk_fcol),
                     "--disk-spec-scale", str(self.disk_spec_scale)]
        if self.spectral_g_cap > 0:
            args += ["--spectral-g-cap", str(self.spectral_g_cap)]
        if self.legacy_g_cap != 4.0:
            args += ["--legacy-g-cap", str(self.legacy_g_cap)]
        if self.scene_f32:
            args.append("--scene-f32")
        if self.disk_g_mode:
            args += ["--disk-g-mode", str(self.disk_g_mode)]
        if self.disk_flux_power != 1.0:
            args += ["--disk-flux-power", str(self.disk_flux_power)]
        if self.disk_limb:
            args.append("--disk-limb")
        if self.disk_part_g:
            args.append("--disk-part-g")
        if self.disk_radiance_filter:
            args.append("--disk-radiance-filter")
        if self.disk_radiance_version != 1:
            args += ["--disk-radiance-version", str(self.disk_radiance_version)]
        if self.disk_edge_exact:
            args.append("--disk-edge-exact")
        if self.display != "legacy":
            args += ["--display", self.display, "--cinema-look", self.cinema_look, "--cinema-exposure", str(self.cinema_exposure), "--output-bits", str(self.output_bits)]
            args += [v for k, o in (("--cinema-glare", self.cinema_glare), ("--cinema-tone", self.cinema_tone)) if o for v in (k, o)]
            args += ["--delivery", self.delivery] if self.delivery else []
        if self.disk_flux_limit > 0:
            args += ["--disk-flux-limit", str(self.disk_flux_limit)]
        if self.disk_extent > 0:
            args += ["--disk-extent", str(self.disk_extent), "--disk-domain-size", str(self.disk_domain_size),
                     "--disk-outer-edge", self.disk_outer_edge]
            if self.disk_domain_sizes:
                args += ["--disk-domain-sizes", self.disk_domain_sizes]
            if self.disk_domain_prefilter > 0:
                args += ["--disk-domain-prefilter", str(self.disk_domain_prefilter)]
            if self.disk_domain_basis != "accepted":
                args += ["--disk-domain-basis", self.disk_domain_basis]
            if self.disk_domain_scales:
                args += ["--disk-domain-scales", self.disk_domain_scales]
            if self.disk_domain_blend != 1.0:
                args += ["--disk-domain-blend", str(self.disk_domain_blend)]
            if self.disk_domain_limits:
                args += ["--disk-domain-limits", self.disk_domain_limits]
            if self.disk_domain_crop:
                args += ["--disk-domain-crop", self.disk_domain_crop]
            if self.disk_outer_smooth:
                args += ["--disk-outer-smooth", self.disk_outer_smooth]
            if self.disk_outer_ramp > 0:
                args += ["--disk-outer-ramp", str(self.disk_outer_ramp)]
            if self.disk_delay:
                args += ["--disk-delay", self.disk_delay]
        if self.disk_flow != "off":
            args += ["--disk-flow", self.disk_flow, "--disk-flow-size", str(self.field_size),
                     "--disk-flow-seed", str(self.flow_seed), "--disk-flow-mapping", self.mapping]
            if self.intermittent_share is not None:
                args += ["--disk-flow-detail-gain", str(self.intermittent_share)]
            if self.temperature_exponent is not None:
                args += ["--disk-flow-temperature-exponent", str(self.temperature_exponent)]
            if self.palette != "legacy":
                args += ["--disk-flow-palette", self.palette]
            if self.anisotropic:
                args.append("--disk-flow-anisotropic")
        return args

    def digest(self) -> str:
        data = asdict(self)
        if data["lens_footprint"] == "off":
            del data["lens_footprint"]   # keeps the digests of configurations that predate LENS-01/02
        if data["lens_disk"] == "off":
            del data["lens_disk"]        # and LENS-01/03
        if data["ring_view"] == "off":
            del data["ring_view"]        # and RING-01/01
        if data["sky_model"] == "s0":
            del data["sky_model"]        # and SKY-01
        for key, default in LIGHT_DEFAULTS.items():   # and LIGHT-01
            if data[key] == default:
                del data[key]
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:16]

    def with_overrides(self, items: list[str]) -> "RenderConfig":
        """Apply KEY=VALUE overrides with the field's type."""
        types = {f.name: f.type for f in fields(self)}
        changes = {}
        for item in items:
            key, _, value = item.partition("=")
            if key not in types:
                raise ValueError(f"Unknown setting {key}")
            kind = str(types[key])
            if value.lower() == "none":
                changes[key] = None
            elif "bool" in kind:
                changes[key] = value.lower() in ("1", "true", "yes")
            elif "int" in kind and "float" not in kind:
                changes[key] = int(value)
            elif "float" in kind:
                changes[key] = float(value)
            else:
                changes[key] = value
        return replace(self, **changes)


LIGHT_DEFAULTS = dict(disk_spectral="off", disk_t_peak=2.0e4, disk_fcol=1.0, disk_spec_scale=0.0, spectral_g_cap=0.0,
                      legacy_g_cap=4.0, scene_f32=False, scene_scale=1.0, disk_g_mode=0, disk_flux_power=1.0, disk_limb=False, disk_part_g=False,
                      disk_radiance_filter=False, disk_radiance_version=1, disk_flux_limit=0.0,
                      disk_edge_exact=False, display="legacy", cinema_look="C1", cinema_glare="", cinema_tone="", cinema_exposure=0.0, output_bits=8, delivery="",
                      boundary_refine=0, boundary_tau=0.1, boundary_flag="geometric", boundary_k=2.0, boundary_bright=10.0, boundary_field="stratum", boundary_total=0,
                      disk_extent=0.0, disk_domain_size=2048, disk_outer_edge="taper", material_clock_scale=1.0,
                      disk_domain_sizes="", disk_domain_prefilter=0.0, disk_domain_basis="accepted", disk_domain_scales="",
                      disk_domain_limits="", disk_domain_blend=1.0, disk_outer_smooth="", disk_outer_ramp=0.0,
                      journey="", sky_gain_scale=1.0, exposure_curve="", disk_domain_crop="", disk_delay="",
                      boundary_schedule="separate", boundary_buffers="separate")

D09 = RenderConfig(name="D09", disk_flow="O-BE-wide", field_size=4096, mapping="E", intermittent_share=0.30,
                   temperature_exponent=0.25, palette="amber35", tone_curve="wide-shoulder", exposure=-0.5,
                   shutter_degrees=180.0, temporal_samples=4, strong_samples=16, strong_radius=5.0, ramp_seconds=2.0)
PRESETS = {
    "legacy": RenderConfig(name="legacy"),
    # The iteration 09 release candidate, point-sampled in space (S0).
    "D09": D09,
    # The same with 2x2 stratified spatial supersampling (S1).
    "D09-S1": replace(D09, name="D09-S1", spatial_samples=2),
    # S3 alternative: anisotropic disk-footprint filtering instead of supersampling (rejected).
    "D09-S3": replace(D09, name="D09-S3", anisotropic=True),
    # Recommended for acceptance: D09 with S1 and R3 adaptive field reuse (one-texel bound).
    "D09-S1-R3": replace(D09, name="D09-S1-R3", spatial_samples=2, field_reuse="adaptive", field_texel_bound=1.0),
}
# LIGHT-01/03: the final I5 developmental references (docs/LIGHT-01-03.md): scenario B, 10^9 solar masses at 3% of Eddington,
# and its alternative C, 10^10. Economical lensing; the quality reference sets lens_disk=line-emission-xgt-qq-exact.
PRESETS["I5-B"] = replace(PRESETS["D09-S1-R3"], name="I5-B", lens_footprint="point-strip", lens_disk="line-emission-exact", sky_model="sky02ga",
                          scene_f32=True, disk_spectral="D2", disk_t_peak=29225.0, disk_flux_power=2.0, disk_limb=True, disk_part_g=True,
                          disk_radiance_filter=True, disk_radiance_version=2, disk_flux_limit=10.0)
PRESETS["I5-C"] = replace(PRESETS["I5-B"], name="I5-C", disk_t_peak=16434.0)
# CINEMA-01/01: I5-B seen through the provisional presentation (look C1), without the rounding residue at the disk's edge.
PRESETS["I6-DEV"] = replace(PRESETS["I5-B"], name="I6-DEV", display="cinema", cinema_look="C1", disk_edge_exact=True)
# CINEMA-01/02: the same physics through the refined look R1.
PRESETS["I6-R1"] = replace(PRESETS["I6-DEV"], name="I6-R1", cinema_look="R1")
# CINEMA-01/03: the I6 development reference: R1 with invalid light removed, a 10-bit master and an explicit, separately chosen delivery.
PRESETS["I6-REF"] = replace(PRESETS["I6-R1"], name="I6-REF", cinema_look="I6", output_bits=10, delivery="srgb-bt709")
# TEMPORAL-01/03: the I7 development configuration accepted from TEMPORAL-01/02 (docs/TEMPORAL-01-02.md): I6-REF with an exact disk
# field at every base sample and 32 geometric boundary samples per frame (m = 32 // n). Provisional until I8 and I10 revalidate it.
PRESETS["I7-DEV"] = replace(PRESETS["I6-REF"], name="I7-DEV", field_reuse="exact", boundary_total=32, boundary_flag="geometric", boundary_k=2.0)
# JOURNEY-01/04: the I8 development candidate (docs/JOURNEY-01-04.md): I7-DEV with the 200 r_g disk, D3's 4,096-cell texture (its
# central 2,048 cells, all that a 200 r_g disk reads), the Keplerian clock, schedule B and presentation B. Provisional: I9 to I11 revalidate it.
PRESETS["I8-DEV"] = replace(PRESETS["I7-DEV"], name="I8-DEV", disk_extent=200.0, disk_domain_sizes="4096,2048,4096", disk_domain_crop="0,0,2048",
                            disk_domain_prefilter=0.7, disk_domain_basis="cool", disk_domain_blend=0.25, disk_domain_scales="0.94,0.69,0.57",
                            material_clock_scale=1 / (1.4 * 6 ** 1.5 / 4), journey="B-7.5min", video_minutes=7.5, fall_start=300.0,
                            sky_gain_scale=0.5, exposure_curve="B")
FIELD_REUSE = ("exact", "adaptive", "midpoint", "endpoints")
LENS_BANDS = 16   # scene-pass bands for the experimental lens-footprint modes
FLAG_UNIT = 15    # texture unit of the LENS-01/03 two-pass flags
ORBIT_UNIT = 13   # RING-01/03 orbit table (13) and its phi_end (14); units 4-12 carry the D09 field's records and index


@dataclass(frozen=True)
class Shot:
    """A camera over a film interval (film seconds). Orientation in degrees."""
    name: str
    start: float
    end: float
    yaw: float = 0.0
    pitch: float = 0.0
    position: tuple[float, float, float] = (0.0, 0.0, 0.0)


def film_time_at_radius(radius: float, fall: RadialInfall, timeline: InfallTimeline) -> float:
    """First film time at which the observer is inside `radius` (the fall is monotonic)."""
    lo, hi = 0.0, timeline.duration
    if fall.radius_at_time(timeline.proper_time_at(hi, fall)) > radius:
        return float("inf")
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if fall.radius_at_time(timeline.proper_time_at(mid, fall)) > radius:
            lo = mid
        else:
            hi = mid
    return hi


def representative_shots(fall: RadialInfall, timeline: InfallTimeline, seconds: float = 4.0) -> dict[str, Shot]:
    """Representative film segments with the review presets' camera orientations."""
    def at(radius):
        return film_time_at_radius(radius, fall, timeline)
    # "ramp" spans the sample schedule's 4 -> 8 -> 16 steps (2 s and 1 s before 5 r_g).
    starts = {"distant": 0.0, "intermediate": at(30.0), "close-disk": at(8.0), "cut-14rg": at(14.0),
              "ramp": at(5.0) - 3.0, "strong-field": at(5.0), "photon-sphere": at(3.1), "late": at(1.75),
              "interior-aft": at(1.0)}
    orient = {"distant": (0.0, 0.0), "intermediate": (0.0, 0.0), "close-disk": (0.0, 0.0), "cut-14rg": (0.0, 0.0),
              "ramp": (48.0, 4.0), "strong-field": (48.0, 4.0), "photon-sphere": (48.0, 4.0), "late": (66.0, 5.0),
              "interior-aft": (180.0, 0.0)}
    shots = {}
    for name, start in starts.items():
        end = min(timeline.duration, start + seconds)
        shots[name] = Shot(name, start, end, *orient[name])
    return shots


# SCIENCE-01/04: what the fused schedule and the shared accumulation were proven on. The tested scope is the resolved I8-DEV preset with the
# compact later map; any size of the sphere is allowed. A study fixture (OfflineRenderer(..., fixture=True), never the command line) may also
# change the texture sizes of the disk's fields, for quick tests; nothing physical.
BOUNDARY_REUSE_FREE = ("name", "width", "height", "disk_delay", "boundary_schedule", "boundary_buffers")
BOUNDARY_REUSE_FIXTURE = ("field_size", "disk_domain_sizes", "disk_domain_crop")


def boundary_reuse_problems(c: RenderConfig, fixture: bool = False) -> list[str]:
    """SCIENCE-01/03: why a configuration cannot use the fused schedule or the shared accumulation; empty when it can. Both are proven for the
    I8 journey with the compact later map only, and anything else is refused, never rendered some other way under the same name.
    SCIENCE-01/04: the structural conditions below are necessary, not sufficient; every other setting must also be the tested preset's."""
    from .journey import SCHEDULES
    from .lens import disk_two_pass
    total = c.boundary_total
    wants = {"boundary_schedule must be separate or fused": c.boundary_schedule in ("separate", "fused"),
             "boundary_buffers must be separate or shared": c.boundary_buffers in ("separate", "shared"),
             "disk_delay = later": c.disk_delay == "later", "a journey and the film's clock": bool(c.journey) and c.clock == "film",
             "field_reuse = exact": c.field_reuse == "exact", "boundary_field = stratum": c.boundary_field == "stratum",
             "boundary_flag = geometric on the equirectangular sphere": c.boundary_flag == "geometric" and c.projection == "equirectangular",
             "an open shutter": c.shutter_degrees > 0,
             "boundary_total = 32 and base samples that divide it": total == 32 and all(n >= 1 and 32 % n == 0 for n in (c.temporal_samples, c.strong_samples)),
             "a single-pass lens_disk mode": c.lens_disk != "off" and not disk_two_pass(c.lens_disk),
             "a known journey": c.journey in SCHEDULES}
    problems = [k for k, ok in wants.items() if not ok]
    tested, free = asdict(PRESETS["I8-DEV"]), BOUNDARY_REUSE_FREE + (BOUNDARY_REUSE_FIXTURE if fixture else ())
    changed = sorted(k for k, v in asdict(c).items() if k not in free and v != tested[k])
    if changed:
        problems.append("the tested I8-DEV settings (differs in " + ", ".join(changed) + ")")
    return problems


class OfflineRenderer:
    """Renders frames of a configuration through the production scene code."""

    def __init__(self, config: RenderConfig, require_renderer: str | None = None, profile: bool = False, fixture: bool = False):
        from .preview import ShaderPreview

        if config.field_reuse not in FIELD_REUSE:
            raise ValueError(f"field_reuse must be one of {FIELD_REUSE}")
        if config.spatial_samples < 1 or config.temporal_samples < 1 or config.strong_samples < 1:
            raise ValueError("Sample counts must be at least 1")
        self.fused, self.shared = config.boundary_schedule != "separate", config.boundary_buffers != "separate"
        if (self.fused or self.shared) and (problems := boundary_reuse_problems(config, fixture)):
            raise ValueError("boundary_schedule / boundary_buffers need: " + "; ".join(problems))
        self.config = config
        self.profile = profile
        window = ["--window", "pyglet", "--size", "64x64", "--hidden", "true", "--vsync", "false"]
        self.view = moderngl_window.create_window_config_instance(ShaderPreview, args=window + config.scene_args())
        self.ctx = self.view.ctx
        self.renderer = self.ctx.info["GL_RENDERER"]
        if require_renderer and require_renderer not in self.renderer:
            self.view.wnd.close()
            raise RuntimeError(f"Active renderer is {self.renderer}; {require_renderer} is required")
        self.fall = RadialInfall(config.fall_start)
        self.timeline = InfallTimeline(config.video_minutes * 60.0)
        if config.journey:
            from .journey import SCHEDULES, PacedTimeline
            duration, beats = SCHEDULES[config.journey]
            if duration != config.video_minutes * 60.0 or beats[0][1] != config.fall_start:
                raise ValueError(f"journey {config.journey} needs video_minutes={duration / 60:g} and fall_start={beats[0][1]:g}")
            self.timeline = PacedTimeline(duration, beats)
        if config.sky_gain_scale != 1.0:
            if getattr(self.view, "sky", None) is None or not hasattr(self.view.sky, "gain"):
                raise ValueError("sky_gain_scale needs the spectral sky")
            self.view.sky.gain *= config.sky_gain_scale
        self.exposure_at = None
        if config.exposure_curve:
            if config.display != "cinema":
                raise ValueError("exposure_curve needs display = cinema")
            from .journey import exposure_curve
            self.exposure_at = exposure_curve(config.exposure_curve)
        self.strong_time = film_time_at_radius(config.strong_radius, self.fall, self.timeline)
        self.size = (config.width, config.height)
        program = self.view.program
        program["resolution"].value = self.size
        if config.output_bits != 8 and config.display != "cinema":
            raise ValueError("10-bit output needs display = cinema")
        self.frame = self.ctx.simple_framebuffer(self.size, components=4, dtype="f1" if config.output_bits == 8 else "f2")
        self.frame.use()
        # RING-01/01: the construction frame below is never shown, but it used to run with no camera
        # (a zero basis, so normalize(0) gave non-finite rays: the 60000 frame behind the LENS-01/02 capture
        # artefact). Give it a valid camera and observer.
        for name, value in (("observer_radius", float(config.fall_start)), ("infalling", True),
                            ("camera_forward", (0.0, 0.0, -1.0)), ("camera_right", (1.0, 0.0, 0.0)),
                            ("camera_up", (0.0, 1.0, 0.0)), ("camera_position", (0.0, 0.0, 24.0))):
            if name in program:
                program[name].value = value
        if config.lens_footprint != "off" or config.lens_disk != "off":
            from .lens import set_uniforms
            set_uniforms(program, float(config.fall_start), seed=config.star_seed)
        self.view.render_frame(self.size)       # allocates the display targets at this size
        self.scene, self.scene_texture = self.view.display.targets[0]
        self.full_scene = self.scene
        self.accum = self.ctx.texture(self.size, 4, dtype="f4")
        self.accum_fbo = self.ctx.framebuffer(color_attachments=[self.accum])
        vertex = "#version 330\nvoid main(){ vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1); " \
                 "gl_Position = vec4(4.0 * p - 1.0, 0.0, 1.0); }"
        self.copy = self.ctx.program(vertex_shader=vertex, fragment_shader="""#version 330
uniform sampler2D source;
uniform float weight;
out vec4 color;
void main() { color = weight * texelFetch(source, ivec2(gl_FragCoord.xy), 0); }
""")
        self.copy_quad = self.ctx.vertex_array(self.copy, [])
        # LENS-01/03 two-pass disk modes: pass 0 writes per-sample flags beside the scene.
        self.flags = None
        from .lens import disk_two_pass
        if disk_two_pass(config.lens_disk):
            self.flags = self.ctx.texture(self.size, 4, dtype="f2")
            self.flags.filter = (moderngl.NEAREST, moderngl.NEAREST)
            self.scene_flags = self.ctx.framebuffer(color_attachments=[self.scene_texture, self.flags])
            # Bound at the flags' unit whenever the flags are a render target, so the texture is never
            # attached and bound for sampling at once.
            self.no_flags = self.ctx.texture((1, 1), 4, dtype="f2")
        self.flow = self.view.flow
        self.delay = None
        if config.disk_delay:
            if self.flow is None or self.flow.extra is None or config.field_reuse != "exact" or config.clock == "diagnostic":
                raise ValueError("disk_delay needs the extended disk, field_reuse = exact and the film's clock")
            from .disk_delay import DiskDelay
            self.delay = DiskDelay(config.disk_delay, config.material_clock_scale, self.fall, self.flow)
        self.ends = None
        self._shot_start = 0.0
        if self.flow is not None and config.field_reuse == "endpoints":
            self._setup_endpoints()

    # ------------------------------------------------------------------ timeline
    def samples_at(self, t: float) -> int:
        """Deterministic temporal sample count for the frame at film time t."""
        c = self.config
        if c.shutter_degrees <= 0:
            return 1
        low, high = c.temporal_samples, max(c.temporal_samples, c.strong_samples)
        if t >= self.strong_time:
            return high
        start = self.strong_time - c.ramp_seconds
        if high == low or t < start:
            return low
        steps = max(1, round(log2(high / low)))
        level = min(steps - 1, int((t - start) / c.ramp_seconds * steps))
        return low * 2 ** (level + 1) if steps > 1 else high

    def exposure_times(self, t: float, shot: Shot) -> tuple[list[float], float]:
        """Sub-frame times for the frame at film time t, kept inside the shot and the film."""
        c = self.config
        n = self.samples_at(t)
        duration = c.shutter_degrees / 360.0 / c.fps
        lo, hi = max(shot.start, 0.0), min(shot.end, self.timeline.duration)
        shift = 0.0
        if duration > 0:
            if t - 0.5 * duration < lo:
                shift = lo - (t - 0.5 * duration)
            elif t + 0.5 * duration > hi:
                shift = hi - (t + 0.5 * duration)
        centre = t + shift
        times = [centre + ((k + 0.5) / n - 0.5) * duration for k in range(n)]
        return times, shift

    def state(self, t: float, shot: Shot | None = None) -> dict:
        if self.config.clock == "diagnostic":
            start = shot.start if shot is not None else self._shot_start
            tau = self.timeline.proper_time_at(start, self.fall)
            return {"film_seconds": t, "proper_time": tau, "observer_radius": self.fall.radius_at_time(tau),
                    "disk_time": t}
        tau = self.timeline.proper_time_at(t, self.fall)
        disk_time = tau / 4.0
        if self.config.material_clock_scale != 1.0:     # JOURNEY-01/01 (experimental): material clock comparisons
            disk_time *= self.config.material_clock_scale
        return {"film_seconds": t, "proper_time": tau, "observer_radius": self.fall.radius_at_time(tau),
                "disk_time": disk_time}

    # ------------------------------------------------------------------ field
    def _setup_endpoints(self):
        texture = self.flow.texture
        self.ends = []
        for _ in range(2):
            copy = self.ctx.texture(texture.size, texture.components, dtype="f2")
            copy.filter = (moderngl.NEAREST, moderngl.NEAREST)
            self.ends.append((copy, self.ctx.framebuffer(color_attachments=[copy])))
        self.blend = self.ctx.program(vertex_shader="#version 330\nvoid main(){ vec2 p = vec2(gl_VertexID & 1, "
                                      "gl_VertexID >> 1); gl_Position = vec4(4.0 * p - 1.0, 0.0, 1.0); }",
                                      fragment_shader="""#version 330
uniform sampler2D first;
uniform sampler2D second;
uniform float mix_weight;
out vec4 color;
void main() {
    ivec2 at = ivec2(gl_FragCoord.xy);
    color = mix(texelFetch(first, at, 0), texelFetch(second, at, 0), mix_weight);
}
""")
        self.blend_quad = self.ctx.vertex_array(self.blend, [])

    def _field(self, disk_time: float):
        if self.delay is not None:
            self.delay.update(self.flow, disk_time, tiles=4)
            return
        self.flow.update(disk_time, tiles=4)

    def _field_interpolated(self, weight: float):
        previous = self.ctx.fbo
        self.flow.framebuffer.use()
        self.ends[0][0].use(location=0)
        self.ends[1][0].use(location=1)
        self.blend["first"].value = 0
        self.blend["second"].value = 1
        self.blend["mix_weight"].value = weight
        self.blend_quad.render(mode=moderngl.TRIANGLES, vertices=3)
        self.flow.texture.build_mipmaps()
        self.flow.time = None
        previous.use()

    def field_updates(self, times: list[float]) -> list[float]:
        """R3: field times for an exposure (one per stratum); each sample uses its stratum's field."""
        c = self.config
        duration = c.shutter_degrees / 360.0 / c.fps
        centre = 0.5 * (times[0] + times[-1])
        if duration <= 0 or self.flow is None:
            return [centre]
        shot = Shot("", -1e9, 1e9)
        advance = abs(self.state(centre + 0.5 * duration, shot)["disk_time"] - self.state(centre - 0.5 * duration, shot)["disk_time"])
        inner = self.flow.radii[0]
        texels = 1.4 * advance * inner / self.flow.texel      # inner-edge angular speed 1.4 rad per disk second
        m = min(len(times), max(1, int(np.ceil(texels / c.field_texel_bound - 1e-9))))
        return [centre + ((i + 0.5) / m - 0.5) * duration for i in range(m)]

    def _prepare_frame_field(self, times: list[float]):
        """Field work done once per frame for the reuse modes."""
        if self.flow is None:
            return
        mode = self.config.field_reuse
        if mode == "adaptive":
            self.adaptive_times = self.field_updates(times)
            self.adaptive_current = None
        elif mode == "midpoint":
            self._field(self.state(0.5 * (times[0] + times[-1]))["disk_time"])
        elif mode == "endpoints":
            duration = self.config.shutter_degrees / 360.0 / self.config.fps
            centre = 0.5 * (times[0] + times[-1])
            self.edges = (centre - 0.5 * duration, centre + 0.5 * duration)
            for (texture, framebuffer), edge in zip(self.ends, self.edges):
                self.flow.update(self.state(edge)["disk_time"], force=True, tiles=4)
                self.ctx.copy_framebuffer(framebuffer, self.flow.framebuffer)

    # ------------------------------------------------------------------ rendering
    def _set_camera(self, shot: Shot, state: dict):
        program = self.view.program
        camera = Camera(shot.position, radians(shot.yaw), radians(shot.pitch))
        for name, basis in zip(("right", "up", "forward"), camera.basis(), strict=True):
            program["camera_" + name].value = basis
        program["camera_position"].value = camera.position
        program["infalling"].value = True
        if not (np.isfinite(state["observer_radius"]) and state["observer_radius"] > 0.0):
            raise ValueError(f"Invalid observer radius {state['observer_radius']}")
        program["observer_radius"].value = state["observer_radius"]
        if self.config.lens_footprint != "off":
            from .lens import set_uniforms
            set_uniforms(program, state["observer_radius"], seed=self.config.star_seed)
        from .lens import ORBIT_TABLE
        if self.config.lens_disk in ORBIT_TABLE:
            self._bind_orbit_table(program, state["observer_radius"])
        if getattr(self.view, "sky", None) is not None:
            self.view.sky.bind(program)       # SKY-01: units 16-20
        if self.config.ring_view != "off":
            from .ring import set_view
            set_view(program, self.config.ring_view)
        program["exposure"].value = 2 ** self.config.exposure
        program["resolution"].value = self.size
        if "scene_scale" in program:
            program["scene_scale"].value = float(self.config.scene_scale)
        if "spec_g_cap" in program:
            program["spec_g_cap"].value = float(self.config.spectral_g_cap)
        self.view.set_animation_time(state["disk_time"])

    def _prebuild_orbit_tables(self, times):
        """RING-01/03: build the orbit tables of every temporal sample of a frame in parallel worker processes
        (deterministic: the same float64 computation as a serial build)."""
        from .lens import ORBIT_TABLE
        if self.config.lens_disk not in ORBIT_TABLE:
            return
        from concurrent.futures import ProcessPoolExecutor
        from .orbit_table import TABLE, build
        cache = self.__dict__.setdefault("orbit_tables", {})
        prebuilt = self.__dict__.setdefault("orbit_prebuilt", {})
        radii = sorted({float(self.state(x)["observer_radius"]) for x in times})
        todo = [r for r in radii if (r, tuple(sorted(TABLE.items()))) not in cache]
        if len(todo) < 2:
            return
        if getattr(self, "_orbit_pool", None) is None:
            self._orbit_pool = ProcessPoolExecutor(max_workers=6)
        began = clock.perf_counter()
        for r, result in zip(todo, self._orbit_pool.map(build, todo)):
            prebuilt[(r, tuple(sorted(TABLE.items())))] = result
        stats = self.__dict__.setdefault("orbit_table_stats", {"built": 0, "cpu_s": 0.0, "upload_s": 0.0})
        stats["parallel_wall_s"] = stats.get("parallel_wall_s", 0.0) + clock.perf_counter() - began

    def _bind_orbit_table(self, program, radius: float):
        """RING-01/03: the float64 orbit table of this observer radius (built on first use, cached by the exact
        radius and the table configuration), bound at units 10 and 11 with its grid and lens_table_from."""
        from .lens import table_from
        from .orbit_table import TABLE, build
        cache = self.__dict__.setdefault("orbit_tables", {})
        key = (float(radius), tuple(sorted(TABLE.items())))
        if key not in cache:
            built = self.__dict__.get("orbit_prebuilt", {}).pop(key, None)
            table, phi_end, grid, cpu = built if built is not None else build(float(radius))
            began = clock.perf_counter()
            tex = self.ctx.texture((table.shape[1], table.shape[0]), 4, table.tobytes(), dtype="f4")
            end = self.ctx.texture((phi_end.size, 1), 1, phi_end.tobytes(), dtype="f4")
            for t in (tex, end):
                t.filter = (moderngl.NEAREST, moderngl.NEAREST)
            if len(cache) >= 48:
                for old in cache.pop(next(iter(cache)))[:2]:
                    old.release()
            cache[key] = (tex, end, grid, TABLE["n_p"], cpu, clock.perf_counter() - began)
            stats = self.__dict__.setdefault("orbit_table_stats", {"built": 0, "cpu_s": 0.0, "upload_s": 0.0})
            stats["built"] += 1
            stats["cpu_s"] += cpu
            stats["upload_s"] += cache[key][5]
        tex, end, grid, n_p, _, _ = cache[key]
        tex.use(location=ORBIT_UNIT)
        end.use(location=ORBIT_UNIT + 1)
        values = dict(lens_orbit_table=ORBIT_UNIT, lens_orbit_end=ORBIT_UNIT + 1, lens_orbit_grid=grid[:4], lens_orbit_shear=grid[4:],
                      lens_orbit_np=n_p, lens_table_from=table_from(self.config.lens_disk, radius))
        for name, value in values.items():
            if name in program:
                program[name].value = value

    def offsets(self) -> list[tuple[float, float]]:
        s = self.config.spatial_samples
        return [((i + 0.5) / s - 0.5, (j + 0.5) / s - 0.5) for j in range(s) for i in range(s)]

    def render(self, t: float, shot: Shot) -> tuple[np.ndarray, dict]:
        """Render the frame at film time t; returns top-down RGB8 and its metadata."""
        try:
            return self._render(t, shot)
        except BaseException:
            if self.fused or self.shared:
                self._recover()
            raise

    def _recover(self):
        """SCIENCE-01/03: after a frame that failed part-way: the unmasked scene, no depth test, no blending, and no field or map trusted."""
        self.scene = self.full_scene
        self.scene.scissor = None
        self.ctx.disable(moderngl.DEPTH_TEST)
        self.ctx.disable(moderngl.BLEND)
        for field in (self.flow, *self.flow.extra.fields):
            field.time = field.prepared = None
            field.framebuffer.viewport = (0, 0, *field.framebuffer.size)
        for item in (self.flow.radiance, self.flow.extra, *self.flow.extra.materials, self.delay.later_map):
            item.time = None

    def _render(self, t: float, shot: Shot) -> tuple[np.ndarray, dict]:
        self._shot_start = shot.start
        if self.refines:
            # Allocate the refinement targets before anything is bound for the frame: creating a texture binds it to the
            # context's default unit, and allocated mid-frame it displaced a binding the remaining base samples read.
            self._refine_setup()
        times, shift = self.exposure_times(t, shot)
        self._prebuild_orbit_tables(times)
        offsets = self.offsets()
        weight = 1.0 / (len(times) * len(offsets)) / self.config.scene_scale     # LIGHT-01/01: scene_scale reversed
        program = self.view.program
        sync = self.ctx.finish if self.profile else (lambda: None)
        timing = {"synchronized": self.profile, "field_s": 0.0, "field_updates": 0, "scene_s": 0.0,
                  "accumulate_s": 0.0}
        began = clock.perf_counter()
        before = self.flow.time if self.flow is not None else None
        self._prepare_frame_field(times)
        if self.flow is not None and self.flow.time != before:
            timing["field_updates"] += 1 if self.config.field_reuse == "midpoint" else 2
        self.accum_fbo.clear()
        sync()
        timing["field_s"] += clock.perf_counter() - began
        if self.fused or self.shared:              # the mask depends on the shutter's ends and the camera only: it can come first
            self._refine_flag(times, shot, timing, sync)
        plan = self._refine_plan(times, offsets) if self.refines else None
        if self.fused:
            self._refine_begin()
            timing.update(refine_s=0.0, refine_field_s=0.0)
        for k, sample_time in enumerate(times):
            state = self.state(sample_time)
            self._set_camera(shot, state)
            began = clock.perf_counter()
            before = self.flow.time if self.flow is not None else None
            if self.flow is not None:
                mode = self.config.field_reuse
                if mode == "exact":
                    self._field(state["disk_time"])
                elif mode == "adaptive":
                    m = len(self.adaptive_times)
                    duration = self.config.shutter_degrees / 360.0 / self.config.fps
                    start = 0.5 * (self.adaptive_times[0] + self.adaptive_times[-1]) - 0.5 * duration
                    stratum = min(m - 1, max(0, int((sample_time - start) / duration * m))) if duration > 0 else 0
                    if stratum != self.adaptive_current:
                        self._field(self.state(self.adaptive_times[stratum], shot)["disk_time"])
                        self.adaptive_current = stratum
                elif mode == "endpoints":
                    a, b = self.edges
                    self._field_interpolated((sample_time - a) / (b - a) if b > a else 0.5)
                if self.config.field_reuse in ("exact", "adaptive") and self.flow.time != before:
                    timing["field_updates"] += 1
                self.flow.bind(program)
                if self.delay is not None:
                    self.delay.bind(program, self.flow, state["proper_time"])
            sync()
            timing["field_s"] += clock.perf_counter() - began
            program["footprint_scale"].value = 1.0 / self.config.spatial_samples
            refining = self.refines and self.config.boundary_flag in ("range", "hybrid")
            if refining:
                self._refine_setup()
                self.sample_fbo.clear()
            for offset in offsets:
                began = clock.perf_counter()
                program["pixel_offset"].value = offset
                self.scene.use()
                self._scene_pass()
                sync()
                timing["scene_s"] += clock.perf_counter() - began
                began = clock.perf_counter()
                (self.sample_fbo if refining else self.shared_fbo if self.shared else self.accum_fbo).use()
                if self.shared:                    # unflagged pixels only: the copy triangle (depth 0.5) is in front of the mask's 0, behind its 1
                    self.ctx.depth_func = ">"
                    self.ctx.enable(moderngl.DEPTH_TEST)
                self.scene_texture.use(location=0)
                self.copy["weight"].value = weight * len(times) if refining else weight
                self.ctx.enable(moderngl.BLEND)
                self.ctx.blend_func = moderngl.ONE, moderngl.ONE
                self.copy_quad.render(mode=moderngl.TRIANGLES, vertices=3)
                self.ctx.disable(moderngl.BLEND)
                if self.shared:
                    self.ctx.disable(moderngl.DEPTH_TEST)
                sync()
                timing["accumulate_s"] += clock.perf_counter() - began
            if refining:
                self._refine_add_sample(len(times), first=k == 0)
            if self.fused:                         # this sample's fields are still in place: its boundary samples now, in the same order
                for i in range(k * plan["m"], (k + 1) * plan["m"]):
                    self._refine_sample(i, plan, times, shot, offsets, timing, sync)
        program["pixel_offset"].value = (0.0, 0.0)
        program["footprint_scale"].value = 1.0
        if self.refines:
            if not self.fused:
                self._refine(times, shot, offsets, timing, sync, plan)
            self._refine_finish(plan, timing)
        # Display once: the accumulated scene-linear radiance replaces the scene target.
        began = clock.perf_counter()
        self.scene.use()
        self.accum.use(location=0)
        self.copy["weight"].value = 1.0
        self.copy_quad.render(mode=moderngl.TRIANGLES, vertices=3)
        if self.exposure_at is not None:       # one exposure for the whole sphere, from the observer's radius at the frame's time
            radius = self.fall.radius_at_time(self.timeline.proper_time_at(t, self.fall))
            self.view.display.look = replace(self.view.display.look, exposure_ev=self.exposure_at(radius) + self.config.cinema_exposure)
        self.view.display.present_scene(self.frame)
        sync()
        timing["display_s"] = clock.perf_counter() - began
        began = clock.perf_counter()
        if self.config.output_bits == 8:
            data = self.frame.read(components=3, alignment=1)
            rgb = np.frombuffer(data, np.uint8).reshape(self.size[1], self.size[0], 3)[::-1].copy()
        else:                                   # CINEMA-01/01: display-encoded values over the full 16-bit range
            data = np.frombuffer(self.frame.read(components=3, alignment=1, dtype="f2"), np.float16).reshape(self.size[1], self.size[0], 3)
            rgb = np.round(np.clip(data[::-1].astype(np.float32), 0, 1) * 65535).astype(np.uint16)
        timing["readback_s"] = clock.perf_counter() - began
        meta = {"config": self.config.name, "digest": self.config.digest(), "shot": asdict(shot),
                "film_seconds": t, "exposure_shift_s": shift, "temporal_samples": len(times),
                "sample_film_seconds": times, "sample_states": [self.state(x) for x in times],
                "spatial_offsets": offsets, "field_reuse": self.config.field_reuse,
                "field_times": getattr(self, "adaptive_times", None) if self.config.field_reuse == "adaptive" else None,
                "renderer": self.renderer, "timing": timing}
        if self.fused or self.shared:
            meta["boundary"] = {"schedule": self.config.boundary_schedule, "buffers": self.config.boundary_buffers, "accumulations": 1 if self.shared else 2}
        return rgb, meta

    # ------------------------------------------------------------------ TEMPORAL-01/02 boundary refinement
    @property
    def refines(self) -> bool:
        return self.config.boundary_refine > 0 or self.config.boundary_total > 0

    def _refine_setup(self):
        """Targets of the refinement (allocated once): the current temporal sample, the base samples' luminance minimum and
        maximum, the flag (also a depth mask), the refined accumulation and the composite.
        SCIENCE-01/04: all or nothing. A failure part-way releases what was made and leaves the renderer as before, so a retry builds it all."""
        if getattr(self, "_refine_ready", False):
            return
        try:
            self._refine_build()
        except BaseException:
            self._refine_release()
            raise
        self._refine_ready = True

    REFINE_OBJECTS = ("lum_quad", "flag_quad", "composite_quad", "geo_quad", "lum_prog", "flag_prog", "geo_prog", "composite_prog",
                      "shared_fbo", "refined_fbo", "scene_masked", "composite_fbo", "flag_fbo", "lmin_fbo", "lmax_fbo", "sample_fbo",
                      "refined", "composite_tex", "mask_depth", "flag_tex", "lmin", "lmax", "sample_tex")

    def _refine_release(self):
        """Releases whatever the refinement made (framebuffers before their textures; the shared accumulation's texture is not its own).
        A failure to release one object does not stop the others, and the first error raised by the caller is the one that propagates."""
        self._refine_ready = False
        for name in self.REFINE_OBJECTS:
            item = self.__dict__.pop(name, None)
            if item is not None:
                try:
                    item.release()
                except Exception:
                    pass

    def _refine_build(self):
        ctx = self.ctx
        size = self.size if self.config.boundary_flag != "geometric" else (1, 1)    # the geometric flag never reads them (768 MiB at 8K)
        self.sample_tex = ctx.texture(size, 4, dtype="f4")
        self.sample_fbo = ctx.framebuffer(color_attachments=[self.sample_tex])
        self.lmin = ctx.texture(size, 1, dtype="f4")
        self.lmax = ctx.texture(size, 1, dtype="f4")
        size = self.size
        self.lmin_fbo = ctx.framebuffer(color_attachments=[self.lmin])
        self.lmax_fbo = ctx.framebuffer(color_attachments=[self.lmax])
        self.flag_tex = ctx.texture(size, 1, dtype="f1")
        self.mask_depth = ctx.depth_texture(size)
        self.flag_fbo = ctx.framebuffer(color_attachments=[self.flag_tex], depth_attachment=self.mask_depth)
        if self.shared:                # SCIENCE-01/03: no refined accumulation and no composite (two RGBA32F textures, 900 MiB at 8K)
            self.shared_fbo = ctx.framebuffer(color_attachments=[self.accum], depth_attachment=self.mask_depth)
        else:
            self.refined = ctx.texture(size, 4, dtype="f4")
            self.refined_fbo = ctx.framebuffer(color_attachments=[self.refined], depth_attachment=self.mask_depth)
        self.scene_masked = ctx.framebuffer(color_attachments=[self.scene_texture], depth_attachment=self.mask_depth)
        if not self.shared:
            self.composite_tex = ctx.texture(size, 4, dtype="f4")
            self.composite_fbo = ctx.framebuffer(color_attachments=[self.composite_tex])
        vertex = "#version 330\nvoid main(){ vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1); gl_Position = vec4(4.0 * p - 1.0, 0.0, 1.0); }"
        head = "#version 330\nconst vec3 luma = vec3(0.2126, 0.7152, 0.0722);\n"
        self.lum_prog = ctx.program(vertex_shader=vertex, fragment_shader=head + """uniform sampler2D source;
out vec4 color;
void main() { color = vec4(dot(texelFetch(source, ivec2(gl_FragCoord.xy), 0).rgb, luma)); }
""")
        self.flag_prog = ctx.program(vertex_shader=vertex, fragment_shader=head + """uniform sampler2D lmin;
uniform sampler2D lmax;
uniform sampler2D mean;
uniform float tau;
uniform float floor_lum;
uniform float bright;            // hybrid: only sources whose brightest base sample exceeds this (0: every pixel, the range flag)
uniform ivec2 size;
uniform bool geometric;          // hybrid: also the band around the critical curve
uniform vec3 camera_right;
uniform vec3 camera_up;
uniform vec3 camera_forward;
uniform vec2 alpha_range;
uniform float band;
out vec4 color;
bool wide(ivec2 at) {
    at = ivec2((at.x + size.x) % size.x, clamp(at.y, 0, size.y - 1));      // wraps across the longitude seam
    float m = dot(texelFetch(mean, at, 0).rgb, luma);
    float hi = texelFetch(lmax, at, 0).r;
    return hi > bright && hi - texelFetch(lmin, at, 0).r > tau * max(m, floor_lum);
}
bool near_critical() {
    const float pi = 3.141592653589793;
    vec2 angle = (gl_FragCoord.xy / vec2(size) - 0.5) * vec2(2.0 * pi, pi);
    float equator = cos(angle.y);
    vec3 d = normalize(sin(angle.x) * equator * camera_right + sin(angle.y) * camera_up + cos(angle.x) * equator * camera_forward);
    float alpha = atan(length(cross(vec3(0.0, 0.0, 1.0), d)), d.z);
    return alpha > alpha_range.x - band && alpha < alpha_range.y + band;
}
void main() {
    ivec2 at = ivec2(gl_FragCoord.xy);
    bool flagged = geometric && near_critical();
    for (int dy = -1; dy <= 1; ++dy)
        for (int dx = -1; dx <= 1; ++dx)
            flagged = flagged || wide(at + ivec2(dx, dy));
    color = vec4(flagged ? 1.0 : 0.0);
    gl_FragDepth = flagged ? 1.0 : 0.0;
}
""")
        self.geo_prog = ctx.program(vertex_shader=vertex, fragment_shader="""#version 330
// TEMPORAL-01/02: the view direction (universe.glsl scene_ray, equirectangular, pixel centre) and its angle from the outward
// radial (ring_view.glsl): flagged within the band around the critical angle's range over the exposure.
uniform vec3 camera_right;
uniform vec3 camera_up;
uniform vec3 camera_forward;
uniform vec2 resolution;
uniform vec2 alpha_range;
uniform float band;
out vec4 color;
void main() {
    const float pi = 3.141592653589793;
    vec2 angle = (gl_FragCoord.xy / resolution - 0.5) * vec2(2.0 * pi, pi);
    float equator = cos(angle.y);
    vec3 d = normalize(sin(angle.x) * equator * camera_right + sin(angle.y) * camera_up + cos(angle.x) * equator * camera_forward);
    vec3 radial = vec3(0.0, 0.0, 1.0);
    float alpha = atan(length(cross(radial, d)), dot(radial, d));
    bool flagged = alpha > alpha_range.x - band && alpha < alpha_range.y + band;
    color = vec4(flagged ? 1.0 : 0.0);
    gl_FragDepth = flagged ? 1.0 : 0.0;
}
""")
        self.geo_quad = ctx.vertex_array(self.geo_prog, [])
        self.composite_prog = ctx.program(vertex_shader=vertex, fragment_shader="""#version 330
uniform sampler2D base;
uniform sampler2D refined;
uniform sampler2D flag;
out vec4 color;
void main() {
    ivec2 at = ivec2(gl_FragCoord.xy);
    color = texelFetch(flag, at, 0).r > 0.5 ? texelFetch(refined, at, 0) : texelFetch(base, at, 0);
}
""")
        self.lum_quad = ctx.vertex_array(self.lum_prog, [])
        self.flag_quad = ctx.vertex_array(self.flag_prog, [])
        self.composite_quad = ctx.vertex_array(self.composite_prog, [])

    def _refine_add_sample(self, n: int, first: bool):
        """Add the finished temporal sample to the accumulation (weight 1/n) and to the luminance minimum and maximum."""
        ctx = self.ctx
        self.accum_fbo.use()
        self.sample_tex.use(location=0)
        self.copy["weight"].value = 1.0 / n
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = moderngl.ONE, moderngl.ONE
        self.copy_quad.render(mode=moderngl.TRIANGLES, vertices=3)
        self.sample_tex.use(location=0)
        self.lum_prog["source"].value = 0
        for fbo, equation, start in ((self.lmin_fbo, moderngl.MIN, 3.0e38), (self.lmax_fbo, moderngl.MAX, -3.0e38)):
            if first:
                fbo.clear(start, start, start, start)
            fbo.use()
            ctx.blend_equation = equation
            self.lum_quad.render(mode=moderngl.TRIANGLES, vertices=3)
        ctx.blend_equation = moderngl.FUNC_ADD
        ctx.disable(moderngl.BLEND)

    def _refine(self, times, shot, offsets, timing, sync, plan):
        """Flag, then integrate the flagged pixels with n x m stratified samples, each using its base stratum's field."""
        if self.flags is not None:
            raise ValueError("boundary_refine does not support the two-pass lens disk modes")
        if not self.shared:
            self._refine_flag(times, shot, timing, sync)
        timing.update(refine_s=0.0, refine_field_s=0.0)
        self._refine_begin()
        for i in range(plan["n"] * plan["m"]):
            self._refine_sample(i, plan, times, shot, offsets, timing, sync)

    def _refine_plan(self, times, offsets) -> dict:
        """The boundary samples' times, in order, and their weight: m per base sample."""
        c, n = self.config, len(times)
        m = max(1, c.boundary_total // n) if c.boundary_total > 0 else c.boundary_refine
        duration = c.shutter_degrees / 360.0 / c.fps
        centre = 0.5 * (times[0] + times[-1])
        return {"n": n, "m": m, "times": [centre + ((i + 0.5) / (n * m) - 0.5) * duration for i in range(n * m)], "weight": 1.0 / (n * m * len(offsets)) / c.scene_scale}

    def _refine_flag(self, times, shot, timing, sync):
        """Write the flag and the depth mask of this frame. Leaves the depth test off."""
        ctx, c = self.ctx, self.config
        began = clock.perf_counter()
        self._refine_setup()
        self.flag_fbo.use()
        ctx.enable(moderngl.DEPTH_TEST)
        ctx.depth_func = "1"                                   # always: the flag pass writes the mask
        geo_values = None
        if c.boundary_flag in ("geometric", "hybrid"):
            if c.projection != "equirectangular":
                raise ValueError("the geometric boundary flag needs the equirectangular projection")
            from .camera import Camera
            from math import acos, atan2, pi as PI, sqrt
            def alpha_c(r):                                    # ring_view.glsl ring_critical_cosine, falling observer
                s0 = (3.0 - r) * sqrt((r + 6.0) / r ** 3)
                k2, v = 27.0 / r ** 2, sqrt(2.0 / r)
                cc = max(-1.0, min(1.0, (s0 - k2 * v) / (1.0 + k2 * v * v)))
                return atan2(sqrt(max(1.0 - cc * cc, 0.0)), cc)
            duration = c.shutter_degrees / 360.0 / c.fps
            mid = 0.5 * (times[0] + times[-1])
            ends = sorted(alpha_c(self.state(x)["observer_radius"]) for x in (mid - 0.5 * duration, mid + 0.5 * duration))
            basis = Camera(shot.position, radians(shot.yaw), radians(shot.pitch)).basis()
            geo_values = dict(zip(("camera_right", "camera_up", "camera_forward"), basis))
            geo_values.update(alpha_range=tuple(ends), band=float(c.boundary_k) * PI / self.size[1])
        if c.boundary_flag == "geometric":
            for name, value in geo_values.items():
                self.geo_prog[name].value = value
            self.geo_prog["resolution"].value = self.size
            self.geo_quad.render(mode=moderngl.TRIANGLES, vertices=3)
        else:
            for k, (tex, name) in enumerate(((self.lmin, "lmin"), (self.lmax, "lmax"), (self.accum, "mean"))):
                tex.use(location=k)
                self.flag_prog[name].value = k
            self.flag_prog["tau"].value = float(c.boundary_tau)
            self.flag_prog["floor_lum"].value = 0.0028       # scene units (the accumulation has scene_scale reversed)
            self.flag_prog["size"].value = self.size
            self.flag_prog["bright"].value = float(c.boundary_bright) if c.boundary_flag == "hybrid" else -3.0e38
            self.flag_prog["geometric"].value = c.boundary_flag == "hybrid"
            if geo_values:
                for name, value in geo_values.items():
                    self.flag_prog[name].value = value
            self.flag_quad.render(mode=moderngl.TRIANGLES, vertices=3)
        self.scene_masked.depth_mask = False                    # moderngl keeps the depth write mask per framebuffer
        (self.shared_fbo if self.shared else self.refined_fbo).depth_mask = False
        ctx.disable(moderngl.DEPTH_TEST)
        sync()
        timing["refine_flag_s"] = clock.perf_counter() - began

    def _refine_begin(self):
        """Clear the refined accumulation's colour only (a framebuffer clear would also erase the mask). The shared one was cleared with the frame."""
        if self.shared:
            return
        self.refined_fbo.use()
        self.copy["weight"].value = 0.0
        self.accum.use(location=0)
        self.copy_quad.render(mode=moderngl.TRIANGLES, vertices=3)

    def _refine_sample(self, i, plan, times, shot, offsets, timing, sync):
        """Boundary sample i of the frame: its own camera, observer and residual lookback, its base sample's fields, the flagged pixels only."""
        ctx, c, program = self.ctx, self.config, self.view.program
        stratum = min(plan["n"] - 1, int(i / plan["m"]))
        unmasked, self.scene = self.scene, self.scene_masked
        ctx.depth_func = "<"                                    # the scene triangle (depth 0.5) passes where the mask is 1
        ctx.enable(moderngl.DEPTH_TEST)
        try:
            state = self.state(plan["times"][i])
            self._set_camera(shot, state)
            b0 = clock.perf_counter()
            if self.flow is not None:
                field_time = state if c.boundary_field == "exact" else self.state(times[stratum])
                self._field(field_time["disk_time"])                   # "stratum": the base sample's field, no new field per sub-sample
                self.flow.bind(program)
                if self.delay is not None:
                    self.delay.bind(program, self.flow, state["proper_time"])
            timing["refine_field_s"] += clock.perf_counter() - b0
            program["footprint_scale"].value = 1.0 / c.spatial_samples
            for offset in offsets:
                b0 = clock.perf_counter()
                program["pixel_offset"].value = offset
                self.scene.use()
                if c.boundary_flag != "geometric":
                    # The range flag can mark a fifth of an 8K frame (the hybrid a quarter, on a moving disk): one masked draw
                    # then outlasted the GPU watchdog (nvlddmkm event 153). Banded and synchronised, as full passes are.
                    self._scene_pass()
                else:
                    # The geometric flag marks a thin band: one draw (the early depth test leaves only the flagged pixels;
                    # two-pass lens modes are refused).
                    self.view.triangle.render(mode=moderngl.TRIANGLES, vertices=3)
                (self.shared_fbo if self.shared else self.refined_fbo).use()
                self.scene_texture.use(location=0)
                self.copy["weight"].value = plan["weight"]
                ctx.enable(moderngl.BLEND)
                ctx.blend_func = moderngl.ONE, moderngl.ONE
                self.copy_quad.render(mode=moderngl.TRIANGLES, vertices=3)
                ctx.disable(moderngl.BLEND)
                sync()
                timing["refine_s"] += clock.perf_counter() - b0
        finally:
            self.scene = unmasked
            ctx.disable(moderngl.DEPTH_TEST)

    def _refine_finish(self, plan, timing):
        """The refined pixels replace the base ones (the shared accumulation holds both already); the flagged share goes to the metadata."""
        b0 = clock.perf_counter()
        if not self.shared:
            self.composite_fbo.use()
            for k, tex in enumerate((self.accum, self.refined, self.flag_tex)):
                tex.use(location=k)
            self.composite_prog["base"].value, self.composite_prog["refined"].value, self.composite_prog["flag"].value = 0, 1, 2
            self.composite_quad.render(mode=moderngl.TRIANGLES, vertices=3)
            self.ctx.copy_framebuffer(self.accum_fbo, self.composite_fbo)
        flags = np.frombuffer(self.flag_tex.read(), np.uint8)
        timing.update(refine_composite_s=clock.perf_counter() - b0, refine_samples=plan["n"] * plan["m"], refine_flagged_fraction=float((flags > 127).mean()))

    def _scene_pass(self):
        if self.config.lens_footprint == "off" and self.config.lens_disk == "off":
            self.view.triangle.render(mode=moderngl.TRIANGLES, vertices=3)
            return
        if self.flags is None:
            self._bands(self.scene)
            return
        # LENS-01/03 two-pass disk modes: every sample, writing the flags, then the flagged samples again,
        # subdivided, over their first-pass values (the others discard).
        program = self.view.program
        self.no_flags.use(location=FLAG_UNIT)
        self.scene_flags.use()
        program["lens_pass"].value = 0
        self._bands(self.scene_flags)
        self.scene.use()
        self.flags.use(location=FLAG_UNIT)
        program["lens_flags"].value = FLAG_UNIT
        program["lens_pass"].value = 1
        # RING-01/02: graded near-critical samples cost up to 1024 geodesics each; finer bands keep every draw of
        # the second pass well inside the GPU watchdog where the ring runs along a band (its top and bottom).
        from .lens import GRADED
        self._bands(self.scene, LENS_BANDS * 8 if self.config.lens_disk in GRADED else LENS_BANDS)
        program["lens_pass"].value = 0
        self.no_flags.use(location=FLAG_UNIT)

    def _bands(self, framebuffer, bands=None):
        # LENS-01/02: the experimental modes can take over a second per 8K pass; draw them in bands of
        # even height (2 x 2 derivative quads stay whole) so no single draw nears the GPU watchdog.
        # LENS-01/03: and wait for each band. During long 8K runs with several renderers per process
        # (VRAM near its 4 GB limit) the driver reset three times (nvlddmkm event 153) although no single
        # draw took more than 90 ms; waiting bounds the queued work. Output is unaffected.
        width, height = self.size
        band = max(2, (height // (bands or LENS_BANDS) + 1) // 2 * 2)
        for y in range(0, height, band):
            framebuffer.scissor = (0, y, width, min(band, height - y))
            self.view.triangle.render(mode=moderngl.TRIANGLES, vertices=3)
            self.ctx.finish()
        framebuffer.scissor = None

    def scene_linear(self, t: float, shot: Shot) -> np.ndarray:
        """The accumulated scene-linear radiance of the last render (float32, top-down RGB)."""
        data = self.accum.read(alignment=1)
        return np.frombuffer(data, np.float32).reshape(self.size[1], self.size[0], 4)[::-1, :, :3].copy()

    def close(self):
        if self.shared:                                           # it shares the accumulation's texture: released before its owner
            self._refine_release()
        for item in (self.frame, self.accum_fbo, self.accum, self.copy_quad, self.copy):
            item.release()
        if self.delay is not None:
            self.delay.release()
        if getattr(self, "_orbit_pool", None) is not None:
            self._orbit_pool.shutdown()
        if getattr(self.view, "sky", None) is not None:
            self.view.sky.release()
        for tex, end, *_ in getattr(self, "orbit_tables", {}).values():
            tex.release()
            end.release()
        if self.flags is not None:
            self.scene_flags.release()
            self.flags.release()
            self.no_flags.release()
        if self.ends:
            for texture, framebuffer in self.ends:
                framebuffer.release()
                texture.release()
        self.view.wnd.close()


_ENGINE_SHA256 = {}


def engine_sha256() -> str:
    """SCIENCE-01/04: SHA-256 over the engine's Python sources and shaders (path and bytes), read once per process."""
    if not _ENGINE_SHA256:
        root, h = Path(__file__).resolve().parent, hashlib.sha256()
        for f in sorted([*root.glob("*.py"), *(x for x in (root / "shaders").rglob("*") if x.is_file())]):
            h.update(f.relative_to(root).as_posix().encode() + b"\0" + f.read_bytes() + b"\0")
        _ENGINE_SHA256["value"] = h.hexdigest()
    return _ENGINE_SHA256["value"]


def _file_record(path: Path) -> dict:
    """Size and SHA-256, read in 8 MiB blocks (SCIENCE-01/05: a video is never held in memory whole)."""
    h, size = hashlib.sha256(), 0
    with path.open("rb") as f:
        while block := f.read(1 << 23):
            h.update(block)
            size += len(block)
    return {"file": path.name, "bytes": size, "sha256": h.hexdigest()}


def _valid_record(rec) -> bool:
    """SCIENCE-01/05: a per-output record is {"bytes": positive int, "sha256": 64 hex digits}; anything else is a miss, never an error."""
    return (isinstance(rec, dict) and type(rec.get("bytes")) is int and rec["bytes"] > 0 and isinstance(rec.get("sha256"), str)
            and len(rec["sha256"]) == 64 and all(c in "0123456789abcdef" for c in rec["sha256"]))


def _same_file(path: Path, rec) -> bool:
    """The file exists, is not empty and has the recorded size and SHA-256 (an empty, truncated or swapped file does not; SCIENCE-01/05:
    nor does a record of empty bytes or a malformed record)."""
    try:
        return _valid_record(rec) and path.stat().st_size == rec["bytes"] and _file_record(path)["sha256"] == rec["sha256"]
    except OSError:
        return False


def _nonempty(path: Path) -> dict:
    """SCIENCE-01/05: the record of a just-written output, refused (before any metadata names it) when the output is empty."""
    rec = _file_record(path)
    if rec["bytes"] <= 0:
        raise RuntimeError(f"{path.name}: the output is empty")
    return rec


def _load_record(path: Path) -> dict:
    """A JSON record as a dict, or {} for anything else: missing, cut short, unparseable or not an object (SCIENCE-01/05: `[]` is a miss)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def check_renderer(config: RenderConfig, renderer, require_renderer: str | None) -> None:
    """SCIENCE-01/05: the same test of a supplied renderer before any reuse or work, on both output paths. It must carry exactly this configuration
    (all fields, not only the digest) and satisfy the required renderer. A renderer we create ourselves is checked by OfflineRenderer itself."""
    have = getattr(renderer, "config", None)
    if have is not None and (have.digest() != config.digest() or asdict(have) != asdict(config)):
        raise ValueError("render_segment: the renderer was made for another configuration")
    name = getattr(renderer, "renderer", None)
    if require_renderer and not (isinstance(name, str) and require_renderer in name):
        raise RuntimeError(f"Active renderer is {name}; {require_renderer} is required")


def _same_renderer(recorded, renderer, require_renderer) -> bool:
    """Whether a record's renderer allows reuse. With a live renderer: exactly its GL_RENDERER string. Without one (SCIENCE-01/05 policy, the
    stream path's warm check before any window opens): a recorded non-empty string that contains require_renderer when one is given. The live
    renderer is checked again before any new work, so a cold run never proceeds on the wrong device."""
    if not (isinstance(recorded, str) and recorded):
        return False
    if renderer is not None:
        return recorded == getattr(renderer, "renderer", None)
    return not require_renderer or require_renderer in recorded


def output_identity(config: RenderConfig, shot: Shot, method: str, **what) -> dict:
    """SCIENCE-01/04: what an output on disk was made from; a finished output is reused only when all of it matches. The renderer string is
    compared separately (it is known only once a renderer exists)."""
    return json.loads(json.dumps({"method": method, "digest": config.digest(), "config": asdict(config), "shot": asdict(shot),
                                  "engine_sha256": engine_sha256(), **what}))


def _write_json_atomic(path: Path, data) -> None:
    partial = path.with_name(path.name + ".partial")
    partial.write_text(json.dumps(data, indent=1), encoding="utf-8")
    partial.replace(path)


def render_segment(config: RenderConfig, shot: Shot, frames: range, out: Path,
                   require_renderer: str | None = None, renderer: OfflineRenderer | None = None,
                   encode: str | None = None, stills: tuple[int, ...] = ()) -> dict:
    """Render frames (film frame indices) of a shot into out/.

    Without `encode`, every frame is a PNG with a JSON sidecar, and finished frames are skipped
    on a rerun. With `encode`, a comma-separated list of codecs from media.CODECS, each
    optionally scaled ("hevc-master,h264-preview@3840x1920"), frames stream to one FFmpeg
    process per output, out/<codec>[-WxH].mp4 (spherically tagged for equirectangular output);
    metadata goes to out/segment.json, the frames listed in `stills` are also saved as PNG,
    and a finished segment is skipped whole.

    SCIENCE-01/04: a finished output is reused only if its record names the same identity (output_identity: method, configuration and digest,
    shot, the exact frame or frames with their step, the engine's sources and shaders, the renderer) and every file still has its recorded size
    and SHA-256. Outputs are written beside their target and renamed; the record is written last, also by rename. config.json is written
    only once a frame is to be rendered, so a run that reuses everything changes nothing."""
    if encode:
        return _stream_segment(config, shot, frames, out, require_renderer, renderer, encode, stills)
    from PIL import Image

    if renderer is not None:
        check_renderer(config, renderer, require_renderer)           # SCIENCE-01/05: before any reuse, as the stream path
    out.mkdir(parents=True, exist_ok=True)
    own = renderer is None
    renderer = renderer or OfflineRenderer(config, require_renderer)
    done, skipped, wall, described = 0, 0, 0.0, False
    try:
        for index in frames:
            png, sidecar = out / f"frame_{index:06d}.png", out / f"frame_{index:06d}.json"
            t = index / config.fps
            identity = output_identity(config, shot, "offline.render_segment png", frame_index=index, film_seconds=t)
            if png.exists() and sidecar.exists():
                meta = _load_record(sidecar)     # TEMPORAL-01/01: a sidecar cut short by an interruption means the frame is not done
                if (meta.get("digest") == config.digest() and meta.get("identity") == identity
                        and _same_renderer(meta.get("renderer"), renderer, None) and _same_file(png, meta.get("output"))):
                    skipped += 1
                    continue
            if not shot.start - 1e-9 <= t <= shot.end + 1e-9:
                raise ValueError(f"Frame {index} (t = {t:.4f} s) lies outside shot {shot.name}")
            if not described:
                _write_json_atomic(out / "config.json", {"config": asdict(config), "digest": config.digest(), "shot": asdict(shot)})
                described = True
            sidecar.unlink(missing_ok=True)     # the old record goes before its frame is replaced
            began = clock.perf_counter()
            rgb, meta = renderer.render(t, shot)
            meta["frame_index"], meta["identity"], meta["digest"] = index, identity, config.digest()
            begin_write = clock.perf_counter()
            if rgb.dtype == np.uint16:
                from .media import write_png
                write_png(png, rgb)      # TEMPORAL-01/01: 16-bit RGB PNG (10-bit output; PIL cannot write it)
            else:
                partial = png.with_name(png.name + ".partial")
                Image.fromarray(rgb).save(partial, format="PNG", compress_level=1)
                partial.replace(png)
            meta["output"] = _nonempty(png)            # SCIENCE-01/05: an empty frame fails here, before its sidecar exists
            meta["timing"]["write_s"] = clock.perf_counter() - begin_write
            meta["timing"]["frame_s"] = clock.perf_counter() - began
            partial = sidecar.with_name(sidecar.name + ".partial")       # TEMPORAL-01/01: the sidecar marks a finished frame,
            partial.write_text(json.dumps(meta, indent=1), encoding="utf-8")   # so it appears whole or not at all
            partial.replace(sidecar)
            wall += meta["timing"]["frame_s"]
            done += 1
    finally:
        if own:
            renderer.close()
    return {"rendered": done, "skipped": skipped, "wall_s": wall}


def _stream_segment(config, shot, frames, out, require_renderer, renderer, codec, stills) -> dict:
    from PIL import Image

    from . import media

    out.mkdir(parents=True, exist_ok=True)
    outputs = {}
    for spec in codec.split(","):
        name, _, size = spec.partition("@")
        scale = tuple(int(v) for v in size.split("x")) if size else None
        outputs[out / (f"{name}-{size}.mp4" if size else f"{name}.mp4")] = (name, scale)
    record = out / "segment.json"
    stills = tuple(sorted(int(k) for k in stills if k in frames))
    identity = output_identity(config, shot, "offline.render_segment stream", frames=[frames.start, frames.stop, frames.step], codec=codec, stills=list(stills))
    if renderer is not None:
        check_renderer(config, renderer, require_renderer)           # SCIENCE-01/05: before the warm check, as for cold work
    if record.exists() and all(video.exists() for video in outputs):
        previous = _load_record(record)
        files = previous.get("files")
        files = files if isinstance(files, dict) and all(isinstance(k, str) for k in files) else {}
        same = bool(files) and (previous.get("digest") == config.digest() and previous.get("codec") == codec
                and previous.get("frames") == [frames.start, frames.stop] and previous.get("identity") == identity
                and _same_renderer(previous.get("renderer"), renderer, require_renderer)
                and set(files) == {p.name for p in outputs} | {f"frame_{k:06d}.png" for k in stills}
                and all(_same_file(out / name, rec) for name, rec in files.items()))
        if same:
            return {"rendered": 0, "skipped": len(frames), "wall_s": 0.0}
    for index in frames:
        t = index / config.fps
        if not shot.start - 1e-9 <= t <= shot.end + 1e-9:
            raise ValueError(f"Frame {index} (t = {t:.4f} s) lies outside shot {shot.name}")
    own = renderer is None
    renderer = renderer or OfflineRenderer(config, require_renderer)
    spherical = config.projection == "equirectangular"
    # SCIENCE-01/05: the old record goes before any of its outputs is replaced. Each output is renamed into place on its own encoder's close, so a
    # failure part-way can leave some outputs of the new run beside older ones: never a matching record, so never reused, but no rollback either.
    # Studies use a folder per identity so that a good earlier generation is never in the way.
    record.unlink(missing_ok=True)
    encoders, metas, began_all = [], [], clock.perf_counter()
    try:
        for video, (name, scale) in outputs.items():                # SCIENCE-01/05: construction inside the guard, so a failed second
            encoders.append(media.Encoder(video, renderer.size, config.fps, name, scale, spherical,   # encoder aborts the first
                                          DELIVERY[config.delivery].tag if config.delivery else "bt709"))
        for index in frames:
            began = clock.perf_counter()
            rgb, meta = renderer.render(index / config.fps, shot)
            meta["frame_index"] = index
            meta["timing"]["encode_blocked_s"] = sum(encoder.write(rgb) for encoder in encoders)
            if index in stills:
                still = out / f"frame_{index:06d}.png"
                if rgb.dtype == np.uint16:
                    media.write_png(still, rgb)          # 16-bit RGB (PIL cannot write it); written beside and renamed
                else:
                    partial = still.with_name(still.name + ".partial")
                    Image.fromarray(rgb).save(partial, format="PNG", compress_level=1)
                    partial.replace(still)
            meta["timing"]["frame_s"] = clock.perf_counter() - began
            metas.append(meta)
        encoded = {}
        for video, encoder in zip(outputs, encoders):
            encoded[video.name] = encoder.close()
        files = {p.name: _nonempty(p) for p in [*outputs, *(out / f"frame_{k:06d}.png" for k in stills)]}   # SCIENCE-01/05: before the record
    except BaseException:
        for encoder in encoders:
            try:
                encoder.abort()
            except Exception:       # noqa: BLE001  SCIENCE-01/05: a failing abort never replaces the primary exception
                pass
        raise
    finally:
        if own:
            renderer.close()
    wall = clock.perf_counter() - began_all
    _write_json_atomic(record, {"config": asdict(config), "digest": config.digest(), "shot": asdict(shot),
                                "frames": [frames.start, frames.stop], "codec": codec, "encoder": encoded, "identity": identity,
                                "renderer": getattr(renderer, "renderer", None), "files": files, "wall_s": wall, "frame_meta": metas})
    return {"rendered": len(metas), "skipped": 0, "wall_s": wall}


def frame_range(shot: Shot, fps: float) -> range:
    """Film frames of a shot: start <= index / fps < end."""
    first = int(np.ceil(shot.start * fps - 1e-9))
    stop = int(np.ceil(shot.end * fps - 1e-9))
    return range(first, stop)


def main():
    parser = argparse.ArgumentParser(description="Offline production renderer (DISK-01/10).")
    parser.add_argument("--preset", choices=tuple(PRESETS), required=True,
                        help="Named configuration; there is deliberately no default.")
    parser.add_argument("--set", nargs="*", default=[], metavar="KEY=VALUE", help="Override any RenderConfig field.")
    parser.add_argument("--shot", required=True)
    parser.add_argument("--frames", type=int, nargs=2, metavar=("FIRST", "STOP"),
                        help="Film frame indices [FIRST, STOP); default: the whole shot.")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--require-renderer", default=None)
    parser.add_argument("--encode", default=None, metavar="CODEC[@WxH],...",
                        help="Stream to FFmpeg (codecs from media.CODECS, optionally scaled) instead of writing PNGs.")
    args = parser.parse_args()
    config = PRESETS[args.preset].with_overrides(args.set)
    fall, timeline = RadialInfall(config.fall_start), InfallTimeline(config.video_minutes * 60.0)
    shot = representative_shots(fall, timeline)[args.shot]
    frames = range(*args.frames) if args.frames else frame_range(shot, config.fps)
    result = render_segment(config, shot, frames, args.out, args.require_renderer, encode=args.encode)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
