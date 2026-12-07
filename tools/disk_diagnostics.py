"""Read floating-point disk probes from a fixed frame and exercise the display."""

from array import array
from math import log2
from pathlib import Path


def percentiles(values: list[float]) -> dict:
    values.sort()
    if not values:
        return {}
    low, middle, high = (values[round(q * (len(values) - 1))] for q in (0.05, 0.50, 0.95))
    return {"p05": low, "p50": middle, "p95": high,
            "contrast_p05_p95": (high - low) / max(1e-10, high + low)}


def srgb_linear(value: int) -> float:
    x = value / 255
    return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4


def diagnose(view, frame, draw, output: Path) -> dict:
    from PIL import Image

    width, height = frame.size
    pixels = width * height
    # Attachment zero is the regular HDR output. The next four carry
    # un-tonemapped material and transfer instrumentation.
    textures = [view.ctx.texture(frame.size, 4, dtype="f4") for _ in range(5)]
    probe_frame = view.ctx.framebuffer(textures)
    try:
        probe_frame.use()
        view.triangle.render(vertices=3)
        hdr, material, transfer, exposure, midplane = [
            array("f", probe_frame.read(components=4, dtype="f4", attachment=index))
            for index in range(5)
        ]
    finally:
        frame.use()
        probe_frame.release()
        for texture in textures:
            texture.release()

    disk = [i for i in range(pixels) if transfer[4 * i] > 0.05]
    # The close-up inspection crop from iteration 01, in normalized top-left coordinates.
    crop = [i for i in disk if 0.36 <= (i % width + 0.5) / width < 0.51
            and 0.72 <= 1.0 - (i // width + 0.5) / height < 0.94]
    midplane_disk = [i for i in disk if midplane[4 * i + 1] > 0.0]
    midplane_crop = [i for i in crop if midplane[4 * i + 1] > 0.0]
    output.mkdir()
    (output / "linear-hdr-bottom-up-rgba32f.bin").write_bytes(hdr.tobytes())

    def save_map(name, values, scale) -> None:
        grayscale = bytes(round(255 * min(1.0, max(0.0, scale(value)))) for value in values)
        Image.frombytes("L", frame.size, grayscale).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(output / f"{name}.png")

    def image_stats(values, disk_mask=disk, crop_mask=crop) -> dict:
        stats = {"disk": percentiles([values[i] for i in disk_mask]),
                 "inspection_crop": percentiles([values[i] for i in crop_mask])}
        crop_set = set(crop_mask)
        deltas = [abs(values[i] - values[j]) / max(1e-8, values[i] + values[j])
                  for i in crop_mask for j in (i + 1, i + width) if j in crop_set]
        stats["mean_adjacent_crop_contrast"] = sum(deltas) / len(deltas) if deltas else None
        return stats

    luma = (0.2126, 0.7152, 0.0722)
    stages = {
        "density": (material[::4], lambda v: v / 1.6),
        "temperature-k": (material[1::4], lambda v: v / 18000.0),
        "source-emission": (material[2::4], lambda v: log2(1 + max(0.0, v)) / 3),
        "emissivity": (material[3::4], lambda v: log2(1 + max(0.0, v)) / 4),
        "optical-depth": (transfer[::4], lambda v: log2(1 + max(0.0, v)) / 4),
        "accumulated-rest-radiance": (transfer[1::4], lambda v: log2(1 + max(0.0, v)) / 5),
        "accumulated-observed-radiance": (transfer[2::4], lambda v: log2(1 + max(0.0, v)) / 5),
        "linear-hdr-before-tone-map": ([
            sum(hdr[4 * i + k] * weight for k, weight in enumerate(luma)) for i in range(pixels)
        ], lambda v: log2(1 + max(0.0, v)) / 5),
    }
    report = {"disk_pixels": len(disk), "inspection_crop_pixels": len(crop), "stages": {}, "sweep": {}}
    report["raw_hdr"] = {"width": width, "height": height, "dtype": "little-endian float32 RGBA",
                         "row_order": "OpenGL bottom-up", "file": "linear-hdr-bottom-up-rgba32f.bin"}
    for name, (values, scale) in stages.items():
        save_map(name, values, scale)
        report["stages"][name] = image_stats(values)
    for index, name in enumerate(("density", "temperature-k", "source-emission", "emissivity")):
        values = midplane[index::4]
        label = f"midplane-{name}"
        save_map(label, values, stages[name][1])
        report["stages"][label] = image_stats(values, midplane_disk, midplane_crop)
    report["midplane_pixels"] = len(midplane_disk)
    hdr_preview = bytearray(3 * pixels)
    for index, value in enumerate(stages["linear-hdr-before-tone-map"][0]):
        scale = log2(1 + max(0.0, value)) / (5 * max(value, 1e-8))
        for channel in range(3):
            hdr_preview[3 * index + channel] = round(255 * min(1.0, max(0.0, scale * hdr[4 * index + channel])))
    Image.frombytes("RGB", frame.size, bytes(hdr_preview)).transpose(
        Image.Transpose.FLIP_TOP_BOTTOM
    ).save(output / "linear-hdr-log-color-preview.png")
    report["fractions"] = {
        "disk_tau_ge_3": sum(transfer[4 * i] >= 3 for i in disk) / max(1, len(disk)),
        "disk_reached_tau_early_out": sum(transfer[4 * i] >= 6.90775 for i in disk) / max(1, len(disk)),
        "disk_hdr_exceeds_clamp_60000": sum(exposure[4 * i + 1] > 60000 for i in disk) / max(1, len(disk)),
        "disk_capped_shift_radiance_fraction": sum(transfer[4 * i + 3] for i in disk)
        / max(1e-10, sum(transfer[4 * i + 2] for i in disk)),
    }
    lookup = tuple(srgb_linear(i) for i in range(256))
    original_exposure = view.program["exposure"].value
    try:
        for ev in (-2, -1, 0, 1, 2):
            view.program["exposure"].value = original_exposure * 2 ** ev
            draw()
            rgb = frame.read(components=3, alignment=1)
            image = Image.frombytes("RGB", frame.size, rgb).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            image.save(output / f"final-{ev:+d}ev.png")
            tone_mapped = [
                sum(lookup[rgb[3 * i + k]] * weight for k, weight in enumerate(luma)) for i in range(pixels)
            ]
            report["sweep"][f"{ev:+d}"] = image_stats(tone_mapped)
            if ev == 0:
                save_map("tone-mapped-linear", tone_mapped, lambda value: value)
                linear_lookup = bytes(round(255 * value) for value in lookup)
                linear_rgb = Image.frombytes("RGB", frame.size, rgb.translate(linear_lookup))
                linear_rgb.transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(output / "tone-mapped-linear-rgb.png")
    finally:
        view.program["exposure"].value = original_exposure
    report["interpretation"] = (
        "Midplane maps sample the first emitting-annulus crossing. The other material maps average over the "
        "visible ray path. Optical depth stops at ray early-out. "
        "Linear HDR includes exposure but no bloom, grade or tone mapping. Tone-mapped linear is decoded "
        "from the actual SDR pass and retains its 8-bit quantization. Comparison crop is fixed in screen coordinates."
    )
    return report
