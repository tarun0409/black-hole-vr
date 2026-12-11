"""CINEMA-01/03: memory, speed, size and error of 8K x265 settings. 48 frames of a real 8K picture sliding two pixels a frame.
Run from the project venv: python tools/cinema03_encoder.py"""
import ctypes
import json
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import media  # noqa: E402
import cinema03_playback as P  # noqa: E402

OUT = ROOT / "renders/refinements/CINEMA-01/03/encoder"
N = 48


def peak_gib(process):
    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [(f"v{k}", ctypes.c_size_t) for k in range(8)]
    c = Counters(); c.cb = ctypes.sizeof(c); ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(process._handle)), ctypes.byref(c), c.cb)
    return dict(peak_working_set_gib=c.v0 / 2 ** 30, peak_committed_gib=c.v7 / 2 ** 30)


def main():
    import moderngl
    OUT.mkdir(parents=True, exist_ok=True); ctx = moderngl.create_standalone_context(require=330); a = P.scene(ctx, "cut-14rg", "srgb"); ctx.release()
    frames = {b: P.quantise(a, b) for b in (8, 10)}; del a; res = {}
    base = {8: media.CODECS["hevc-master"], 10: media.CODECS["hevc-master10"]}
    for name, bits, extra in (("8-bit, current", 8, ""), ("10-bit, current", 10, ""), ("10-bit, 2 frame threads", 10, ":frame-threads=2"), ("10-bit, 2 frame threads, lookahead 10", 10, ":frame-threads=2:rc-lookahead=10"), ("10-bit, 1 frame thread, lookahead 8, 3 B-frames", 10, ":frame-threads=1:rc-lookahead=8:bframes=3")):
        enc, args = base[bits]; args = [x + extra if x.startswith("log-level") else x for x in args]; key = "study" + ("10" if bits == 10 else ""); media.CODECS[key] = (enc, args)
        f = OUT / "t.mp4"; t = time.time(); e = media.Encoder(f, (7680, 3840), 30, key)
        try:
            for k in range(N):
                e.write(np.roll(frames[bits], 2 * k, 1))
            e.close(); mem = peak_gib(e.process); s = time.time() - t
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vf", "select=eq(n\\,30),extractplanes=y", "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
            y = np.frombuffer(raw, np.uint16 if bits == 10 else np.uint8).astype(np.float32).reshape(3840, 7680) / (4 if bits == 10 else 1); src = np.roll(frames[bits], 60, 1).astype(np.float32) / (65535 if bits == 10 else 255) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
            res[name] = dict(**mem, seconds_per_frame=s / N, mbps_at_30=f.stat().st_size * 8 / N * 30 / 1e6, luma_error_8bit_codes=float(np.sqrt((((y - 16) / 219 - src) ** 2).mean()) * 255))
        except (OSError, RuntimeError) as err:
            res[name] = dict(failed=str(err)); e.abort()
        print(name, json.dumps(res[name]), flush=True); f.unlink(missing_ok=True); (OUT / "encoder.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
