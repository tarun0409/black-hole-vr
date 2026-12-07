from argparse import ArgumentTypeError
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class PlasmaDisk:
    aspect_ratio: float
    turbulence: float
    density_slope: float
    temperature: float
    temperature_slope: float
    optical_depth: float


PLASMA_PRESETS = {
    "conservative": PlasmaDisk(0.045, 0.65, 0.75, 9500.0, 0.75, 3.6),
    "cinematic": PlasmaDisk(0.070, 1.0, 0.85, 8700.0, 0.70, 2.0),
}

DISK_EXPERIMENTS = (
    "off", "density", "emissivity", "outer-edge", "rotation", "thermal-shift",
    "volume-taper", "volume-sampling",
)
VOLUME_EXPERIMENTS = ("thermal-shift", "volume-taper", "volume-sampling")

# CLI ranges bound the preview model, rather than describe physical priors.
PLASMA_OPTIONS = {
    "aspect_ratio": ("--disk-aspect-ratio", 0.01, 0.12, "Pressure scale height H/R."),
    "turbulence": ("--disk-turbulence", 0.0, 1.5, "Procedural disturbance amplitude."),
    "density_slope": ("--disk-density-slope", 0.0, 3.0, "Column-density radial exponent."),
    "temperature": ("--disk-temperature", 4500.0, 30000.0, "Reference effective temperature in kelvin."),
    "temperature_slope": ("--disk-temperature-slope", 0.35, 1.1, "Outer radial temperature exponent."),
    "optical_depth": ("--disk-optical-depth", 0.1, 12.0, "Face-on gray optical depth at the reference radius."),
}


def resolve_plasma(preset: str, overrides: dict[str, float | None]) -> PlasmaDisk | None:
    if preset == "legacy":
        if any(value is not None for value in overrides.values()):
            raise ArgumentTypeError("Disk plasma controls require a conservative or cinematic disk preset")
        return None
    base = PLASMA_PRESETS[preset]
    values = {}
    for field, (flag, low, high, _) in PLASMA_OPTIONS.items():
        value = overrides.get(field)
        if value is None:
            value = getattr(base, field)
        if not isfinite(value) or not low <= value <= high:
            raise ArgumentTypeError(f"{flag} must be between {low:g} and {high:g}")
        values[field] = value
    return PlasmaDisk(**values)
