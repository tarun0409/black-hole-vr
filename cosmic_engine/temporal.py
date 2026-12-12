"""TEMPORAL-01: reusable temporal-validation infrastructure (no rendering, no GL).

Definitions (docs/TEMPORAL-01-01.md section 3):

* Instantaneous image I(t): scene-linear radiance at one film time t (one observer state, one disk time).
* Exposure-integrated frame F(t0) = (1 / T) * integral of I(t) over [t0 - T/2, t0 + T/2], T = shutter / 360 / fps:
  the target of a production frame (box shutter, scene-linear). Changing T changes the target.
* Temporal quadrature: an estimate of F from samples of I at deterministic times inside the exposure.
* A dyadic grid of n + 1 instantaneous images at fractions j / n (j = 0..n) of the exposure carries, exactly, the
  midpoint rules of every N dividing n / 2 (positions (2k + 1) / 2N), the composite trapezoid rule and Simpson's rule.
  Rules from one grid share their samples, so their differences isolate the quadrature from everything else.

Metrics compare a candidate with a reference in scene-linear radiance (error = candidate - reference), with relative
errors guarded by a luminance floor so that almost-black pixels cannot dominate."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

LUMA = np.array([0.2126, 0.7152, 0.0722])
GRID = 128


def grid_fractions(n: int = GRID) -> np.ndarray:
    """Exposure fractions of the dyadic grid, j / n for j = 0..n (0 opens the shutter, 1 closes it)."""
    return np.arange(n + 1) / n


def grid_times(centre: float, duration: float, n: int = GRID) -> np.ndarray:
    return centre + (grid_fractions(n) - 0.5) * duration


def midpoint_fractions(count: int) -> np.ndarray:
    """The production rule (offline.exposure_times): stratified midpoints (k + 0.5) / count."""
    return (np.arange(count) + 0.5) / count


def rules(n: int = GRID) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Quadrature rules carried by the grid: name -> (grid indices, weights summing to 1)."""
    out = {}
    count = 1
    while count <= n // 2:
        idx = ((2 * np.arange(count) + 1) * n) // (2 * count)
        out[f"mid{count}"] = (idx, np.full(count, 1.0 / count))
        count *= 2
    w = np.full(n + 1, 1.0 / n)
    w[[0, -1]] *= 0.5
    out[f"trap{n}"] = (np.arange(n + 1), w)
    s = np.ones(n + 1)
    s[1:-1:2], s[2:-1:2] = 4.0, 2.0
    out[f"simpson{n}"] = (np.arange(n + 1), s / (3.0 * n))
    return out


class RuleAccumulator:
    """Accumulates the grid's images (in any order) into every rule, in float64; images are discarded after use."""

    def __init__(self, n: int = GRID, names: tuple[str, ...] | None = None):
        self.n = n
        self.rules = {k: v for k, v in rules(n).items() if names is None or k in names}
        self.sums: dict[str, np.ndarray] = {}
        self.added: set[int] = set()

    def needed(self) -> list[int]:
        return sorted({int(j) for idx, _ in self.rules.values() for j in idx})

    def add(self, j: int, image: np.ndarray) -> None:
        if j in self.added:
            raise ValueError(f"Grid sample {j} added twice")
        self.added.add(j)
        image = np.asarray(image, np.float64)
        for name, (idx, w) in self.rules.items():
            hit = np.nonzero(idx == j)[0]
            if hit.size:
                self.sums[name] = self.sums.get(name, 0.0) + w[hit].sum() * image

    def result(self, name: str) -> np.ndarray:
        idx, _ = self.rules[name]
        missing = set(int(j) for j in idx) - self.added
        if missing:
            raise ValueError(f"Rule {name} lacks grid samples {sorted(missing)[:5]}")
        return self.sums[name]


# ------------------------------------------------------------------------------------------------ metrics
def luminance(x: np.ndarray) -> np.ndarray:
    return np.asarray(x, np.float64) @ LUMA


def chromaticity(x: np.ndarray) -> np.ndarray:
    """rg chromaticity of linear RGB (sum-normalised), with non-positive sums as 1/3."""
    x = np.asarray(x, np.float64)
    s = x.sum(-1, keepdims=True)
    return np.where(s > 0, x / np.where(s > 0, s, 1.0), 1.0 / 3.0)[..., :2]


def stats(values: np.ndarray) -> dict:
    v = np.asarray(values, np.float64).ravel()
    if v.size == 0:
        return {"n": 0}
    a = np.abs(v)
    return {"n": int(v.size), "mean": float(v.mean()), "rms": float(np.sqrt((v * v).mean())),
            "p50": float(np.percentile(a, 50)), "p99": float(np.percentile(a, 99)), "p999": float(np.percentile(a, 99.9)),
            "max": float(a.max())}


def residual(candidate: np.ndarray, reference: np.ndarray, masks: dict[str, np.ndarray], floor: float) -> dict:
    """Scene-linear residual statistics per region. floor: the luminance below which relative errors are measured
    against the floor instead of the pixel (low-light guard)."""
    c, r = np.asarray(candidate, np.float64), np.asarray(reference, np.float64)
    e = c - r
    ye, yr = luminance(e), luminance(r)
    rel = ye / np.maximum(yr, floor)
    chroma = np.linalg.norm(chromaticity(c) - chromaticity(r), axis=-1)
    bright = yr > floor
    out = {}
    for name, m in masks.items():
        m = np.asarray(m, bool)
        if not m.any():
            out[name] = {"pixels": 0}
            continue
        out[name] = {"pixels": int(m.sum()),
                     "abs_luminance": stats(ye[m]),
                     "rel_luminance": stats(rel[m]),
                     "integrated_rel": float(ye[m].sum() / max(yr[m].sum(), 1e-30)),
                     "abs_rgb_max": float(np.abs(e[m]).max()),
                     "chroma": stats(chroma[m & bright]) if (m & bright).any() else {"n": 0}}
    return out


def temporal_differences(residuals: list[np.ndarray], masks: dict[str, np.ndarray], floor: float, reference_y: np.ndarray) -> dict:
    """First and second differences over frames of the luminance residual (flicker added by the approximation),
    relative to the guarded reference luminance (time-averaged)."""
    y = np.stack([luminance(e) for e in residuals])
    scale = np.maximum(reference_y, floor)
    out = {}
    for name, m in masks.items():
        if not np.asarray(m, bool).any():
            continue
        row = {}
        if y.shape[0] >= 2:
            row["d1_rel"] = stats((np.diff(y, axis=0) / scale)[:, m])
        if y.shape[0] >= 3:
            row["d2_rel"] = stats(((y[:-2] - 2 * y[1:-1] + y[2:]) / scale)[:, m])
        row["persistent_rel"] = stats((y.mean(0) / scale)[m])   # the part shared by every frame (coherent error)
        out[name] = row
    return out


# ------------------------------------------------------------------------------------------------ regions
@dataclass
class Components:
    """Instantaneous component images of one frame (scene-linear), from the RING-01/01 diagnostic views."""
    total: np.ndarray
    order1: np.ndarray
    higher: np.ndarray          # orders 2..5+
    stars: np.ndarray
    diffuse: np.ndarray


def region_masks(comp: Components, floor: float, captured: np.ndarray | None = None) -> dict[str, np.ndarray]:
    """Pixels by the component that dominates them (luminance), plus shadow boundaries and near-black."""
    y = {k: luminance(getattr(comp, k)) for k in ("total", "order1", "higher", "stars", "diffuse")}
    disk = y["order1"] + y["higher"]
    dominant = np.argmax(np.stack([y["order1"], y["higher"], y["stars"], y["diffuse"]]), axis=0)
    lit = y["total"] > floor
    masks = {"all": np.ones_like(lit), "disk": (disk > 0.5 * y["total"]) & lit,
             "direct_disk": (dominant == 0) & lit, "higher_order_disk": (dominant == 1) & lit,
             "stars": (dominant == 2) & lit & (y["stars"] > 0.5 * y["total"]),
             "diffuse_sky": (dominant == 3) & lit, "near_black": ~lit}
    if captured is not None:
        c = np.asarray(captured, bool)
        edge = np.zeros_like(c)
        edge[:-1] |= c[:-1] != c[1:]
        edge[1:] |= c[:-1] != c[1:]
        edge[:, :-1] |= c[:, :-1] != c[:, 1:]
        edge[:, 1:] |= c[:, :-1] != c[:, 1:]
        grown = edge.copy()
        for axis in (0, 1):
            for shift in (-2, -1, 1, 2):
                grown |= np.roll(edge, shift, axis=axis)
        masks["shadow_boundary"] = grown
    return masks


# ------------------------------------------------------------------------------------------------ observer
def observer_kinematics(times: np.ndarray, fall, timeline, h: float = 1e-3) -> dict[str, np.ndarray]:
    """Observer proper time, radius and their film-time derivatives (central differences, float64)."""
    times = np.asarray(times, np.float64)
    tau = np.array([timeline.proper_time_at(t, fall) for t in times])
    r = np.array([fall.radius_at_time(x) for x in tau])
    def radius(t):
        return np.array([fall.radius_at_time(timeline.proper_time_at(x, fall)) for x in t])
    def ptime(t):
        return np.array([timeline.proper_time_at(x, fall) for x in t])
    # Derivatives at the film's ends are taken just inside them (the clock is defined on [0, duration] only).
    mid = np.clip(times, h, timeline.duration - h)
    lo, hi = mid - h, mid + h
    dr = (radius(hi) - radius(lo)) / (2 * h)
    dtau = (ptime(hi) - ptime(lo)) / (2 * h)
    d2r = (radius(hi) - 2 * radius(mid) + radius(lo)) / h ** 2
    d2tau = (ptime(hi) - 2 * ptime(mid) + ptime(lo)) / h ** 2
    return {"t": times, "tau": tau, "r": r, "dr_dt": dr, "d2r_dt2": d2r, "dtau_dt": dtau, "d2tau_dt2": d2tau,
            "disk_time": tau / 4.0}
