"""Image-space structure metrics for the DISK-01/05 detail survival analysis.

All functions take float arrays in screen space plus a boolean mask of disk
pixels. Band-pass detail is a difference of Gaussians on masked, normalized
convolution, so the black hole shadow and background do not leak into disk
statistics."""

import numpy as np

# Difference-of-Gaussian bands in pixels: (inner sigma, outer sigma).
BANDS = ((0.0, 1.0), (1.0, 2.0), (2.0, 4.0), (4.0, 8.0), (8.0, 16.0))


def gaussian_kernel(sigma: float) -> np.ndarray:
    radius = max(1, int(np.ceil(3.0 * sigma)))
    x = np.arange(-radius, radius + 1, dtype=np.float64)
    kernel = np.exp(-0.5 * (x / sigma) ** 2)
    return kernel / kernel.sum()


def blur(values: np.ndarray, sigma: float) -> np.ndarray:
    """Gaussian blur with zero padding, by FFT convolution of the separable kernel."""
    if sigma <= 0:
        return values.astype(np.float64)
    kernel = gaussian_kernel(sigma)
    radius = len(kernel) // 2
    height, width = values.shape
    shape = (height + 2 * radius, width + 2 * radius)
    padded = np.zeros(shape)
    padded[radius:radius + height, radius:radius + width] = values
    full = np.zeros(shape)
    full[:len(kernel), :len(kernel)] = np.outer(kernel, kernel)
    result = np.fft.irfft2(np.fft.rfft2(padded) * np.fft.rfft2(full), s=shape)
    # Signal pixel i sits at padded index i + radius and the kernel centre at
    # index radius, so its blurred value lands at i + 2 radius, with no wrap-around.
    return result[2 * radius:2 * radius + height, 2 * radius:2 * radius + width]


def masked_blur(values: np.ndarray, mask: np.ndarray, sigma: float) -> np.ndarray:
    """Normalized convolution: the blur of values inside the mask only."""
    weight = blur(mask.astype(np.float64), sigma)
    return blur(np.where(mask, values, 0.0), sigma) / np.maximum(weight, 1e-9)


def band_pass(values: np.ndarray, mask: np.ndarray, inner: float, outer: float) -> np.ndarray:
    return masked_blur(values, mask, inner) - masked_blur(values, mask, outer)


def relative_contrast(values: np.ndarray, mask: np.ndarray) -> dict:
    v = values[mask]
    if v.size == 0:
        return {}
    p05, p50, p95 = np.percentile(v, (5, 50, 95))
    return {"p05": float(p05), "p50": float(p50), "p95": float(p95),
            "relative_p05_p95": float((p95 - p05) / max(1e-12, p95 + p05))}


def interior(mask: np.ndarray, margin: int) -> np.ndarray:
    """Mask pixels at least `margin` pixels from any non-mask pixel (4-neighbour erosion)."""
    core = mask.copy()
    for _ in range(margin):
        shrunk = core.copy()
        shrunk[1:, :] &= core[:-1, :]
        shrunk[:-1, :] &= core[1:, :]
        shrunk[:, 1:] &= core[:, :-1]
        shrunk[:, :-1] &= core[:, 1:]
        core = shrunk
    return core


def detail_spectrum(values: np.ndarray, mask: np.ndarray, reference: np.ndarray | None = None) -> list[dict]:
    """Per band: RMS band-pass amplitude and, optionally, correlation with a reference.

    Statistics use pixels whose outer-band support stays inside the mask."""
    rows = []
    for inner, outer in BANDS:
        core = interior(mask, int(np.ceil(2 * outer)))
        if core.sum() < 50:
            rows.append({"band_px": [inner, outer], "rms": None, "correlation": None, "pixels": int(core.sum())})
            continue
        detail = band_pass(values, mask, inner, outer)[core]
        row = {"band_px": [inner, outer], "rms": float(np.sqrt(np.mean(detail ** 2))), "pixels": int(core.sum())}
        if reference is not None:
            ref = band_pass(reference, mask, inner, outer)[core]
            denominator = np.sqrt(np.sum(detail ** 2) * np.sum(ref ** 2))
            row["correlation"] = float(np.sum(detail * ref) / denominator) if denominator > 0 else None
        rows.append(row)
    return rows


class DetailAnalyzer:
    """detail_spectrum with the mask blurs, cores and reference band-passes computed once.

    Results equal detail_spectrum; this only avoids repeating identical convolutions
    when many stages share one mask and reference."""

    def __init__(self, mask: np.ndarray, references: dict[str, np.ndarray]):
        self.mask = mask
        sigmas = sorted({s for band in BANDS for s in band if s > 0})
        self.weights = {s: np.maximum(blur(mask.astype(np.float64), s), 1e-9) for s in sigmas}
        self.cores = [interior(mask, int(np.ceil(2 * outer))) for _, outer in BANDS]
        self.references = {key: [self._band(ref, inner, outer)[core]
                                 for (inner, outer), core in zip(BANDS, self.cores, strict=True)]
                           for key, ref in references.items()}

    def _blur(self, values: np.ndarray, sigma: float) -> np.ndarray:
        if sigma <= 0:
            return values.astype(np.float64)
        return blur(np.where(self.mask, values, 0.0), sigma) / self.weights[sigma]

    def _band(self, values, inner, outer):
        return self._blur(values, inner) - self._blur(values, outer)

    def spectrum(self, values: np.ndarray, reference: str | None = None) -> list[dict]:
        rows = []
        for index, ((inner, outer), core) in enumerate(zip(BANDS, self.cores, strict=True)):
            if core.sum() < 50:
                rows.append({"band_px": [inner, outer], "rms": None, "correlation": None, "pixels": int(core.sum())})
                continue
            detail = self._band(values, inner, outer)[core]
            row = {"band_px": [inner, outer], "rms": float(np.sqrt(np.mean(detail ** 2))), "pixels": int(core.sum())}
            if reference is not None:
                ref = self.references[reference][index]
                denominator = np.sqrt(np.sum(detail ** 2) * np.sum(ref ** 2))
                row["correlation"] = float(np.sum(detail * ref) / denominator) if denominator > 0 else None
            rows.append(row)
        return rows


def srgb_to_linear(code: np.ndarray) -> np.ndarray:
    x = code.astype(np.float64) / 255.0
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def luminance(rgb: np.ndarray) -> np.ndarray:
    return rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722
