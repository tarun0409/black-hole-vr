"""RTX transfer-function measurement and comoving renewal inspection for DISK-01/06."""

from importlib.resources import files

import moderngl
import numpy as np
from PIL import Image

from cosmic_engine.flow import FlowField, FlowSettings
from cosmic_engine.postprocess import CinematicDisplay
from flow04_stats import bilinear, disk_to_pixels, omega
from flow05_metrics import luminance
from flow06_display import BUNDLE, OUT, curve, record, sheet, smooth
from summarize_flow04 import chart


def run():
    ctx = moderngl.create_standalone_context(require=330)
    if "RTX 3050" not in ctx.info["GL_RENDERER"]:
        raise SystemExit("Transfer/ring measurement requires RTX 3050")
    vertex = files("cosmic_engine").joinpath("shaders/preview.vert").read_text(encoding="utf-8")
    transform = CinematicDisplay(ctx, vertex, 0)
    samples = 2048
    gray = np.geomspace(.005, 32., samples).astype("f4")
    # Solve for the pregrade RGB which makes graded RGB neutral. Thus the two
    # choices of scalar driver (peak and Y) receive the same ramp, without bypassing GLSL.
    incoming = np.tile(gray[:, None], (1, 3))
    for _ in range(12):
        t = smooth(.015, .55, luminance(incoming))[:, None]
        incoming = gray[:, None] / (.82 * ([.88, .96, 1.08] + t * np.array([.155, .05, -.12])))
    texture = ctx.texture((samples, 1), 3, incoming.astype("f4").tobytes(), dtype="f4")
    texture.use(0)
    empty = ctx.texture((1, 1), 3, bytes(12), dtype="f4")
    empty.use(1)
    output = ctx.texture((samples, 1), 4, dtype="f4")
    fb = ctx.framebuffer([output])
    fb.use()
    transform.present["resolution"].value = (samples, 1)
    series, slopes, result = [], [], {}
    for name, index in (("T0/T1", 0), ("T2", 2), ("T3", 3)):
        transform.present["tone_curve"].value = index
        transform.present_quad.render(vertices=3)
        code = np.frombuffer(fb.read(components=3, dtype="f4"), "f4").reshape(-1, 3)
        y = luminance(np.where(code <= .04045, code / 12.92, ((code + .055) / 1.055) ** 2.4))
        slope = np.gradient(np.log(y), np.log(gray))
        series.append((name, list(zip(gray, y))))
        slopes.append((name, list(zip(gray, slope))))
        result[name] = {"max_abs_equation_error": float(np.abs(curve(gray, name) - y).max()),
                        "input": gray.tolist(), "linear_output": y.tolist(), "log_slope": slope.tolist()}
    for stem, title, data, axis in (("measured-curves", "Measured display response", series, "Linear SDR output"),
                                    ("measured-contrast", "Measured relative contrast transfer", slopes, "Log slope")):
        chart(BUNDLE / (stem + ".png"), title, "RTX 3050 | actual cinematic GLSL | float output decoded from sRGB",
              data, "Neutral scene-linear input after grade", axis, log_x=True)
    record(BUNDLE / "measured-transfer.json", {"renderer": ctx.info["GL_RENDERER"], "ramp": result})
    # Follow a 1.0 x 1.0 r_g patch at the inner ring angular speed through multiple finest-layer
    # renewal intervals. Select the steepest local comoving RMS transition in that interval.
    flow = FlowField(ctx, vertex, FlowSettings(field="F2", size=2048), 6, 18)
    r = 6.6
    a = (np.arange(128) + .5) / 128 - .5
    rad, arc = np.meshgrid(r + a, a)
    frames = []
    for i in range(121):
        dt = i / 60
        flow.update(290 + dt)
        theta = arc / r + omega(rad) * dt
        x, y = disk_to_pixels(rad, theta, 2048)
        frames.append(bilinear(flow.read(), x, y))
    diffs = np.sqrt((np.diff(frames, axis=0) ** 2).mean(axis=(1, 2)))
    peak = int(np.argmax(diffs))
    start = int(np.clip(peak - 2, 0, len(frames) - 6))
    sheet(BUNDLE / "inner-renewal.png", [(f"{290+i/60:.3f}s", Image.fromarray(np.uint8(255 * frames[i])))
                                        for i in range(start, start + 6)], columns=6, width=160)
    record(BUNDLE / "inner-renewal.json", {"fps": 60, "start_s": 290, "seed": 42, "radius_rg": r,
           "pixels": 128, "patch_rg": 1., "rms_comoving_changes": diffs.tolist()})
    flow.release()
    ctx.release()


if __name__ == "__main__":
    run()
