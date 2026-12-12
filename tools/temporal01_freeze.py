"""TEMPORAL-01/01 section 4: the frozen I6 temporal baseline. record|verify tools/data/temporal01_freeze/i6_temporal.json.

Five short I6-REF sequences through the unchanged production path at a reduced size (2048 x 1024; the temporal schedule,
R3 field strata and 2 x 2 spatial sampling as in production): the film start, the 4 -> 8 schedule step (frame 12936), the
photon sphere, the horizon crossing (frame 14400) and the film's last frames. Per frame: exact timestamps, observer states,
disk times, temporal sample and field times, spatial offsets, configuration digests; SHA-256 of every individual temporal
sample's scene-linear image (float32, as drawn), the accumulated scene-linear frame, the unquantised display frame (half
float), the 10-bit output; the 8-bit output of I6-REF and the I6-R1 and I6-DEV controls; the decoded planes of each sequence
encoded with hevc-light10 (8-bit hevc-master for the 8-bit controls).
Run from the project venv: python tools/temporal01_freeze.py record|verify"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
REC = ROOT / "tools/data/temporal01_freeze/i6_temporal.json"
SEQUENCES = {"start": (0, 3), "step-4to8": (12935, 3), "photon-sphere": (13682, 3), "horizon": (14399, 3), "end": (17997, 3)}
SIZE = dict(width=2048, height=1024)
sha = lambda a: hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def configs():
    from cosmic_engine.offline import PRESETS
    return {"I6-REF": replace(PRESETS["I6-REF"], **SIZE), "I6-REF 8-bit": replace(PRESETS["I6-REF"], output_bits=8, **SIZE),
            "I6-R1": replace(PRESETS["I6-R1"], **SIZE), "I6-DEV": replace(PRESETS["I6-DEV"], **SIZE)}


def capture_renderer(cfg, samples):
    from cosmic_engine.offline import OfflineRenderer

    class Capture(OfflineRenderer):
        def _scene_pass(self):
            super()._scene_pass()
            if samples is not None:
                data = self.scene.read(components=3, dtype="f4", alignment=1)
                samples.append(hashlib.sha256(data).hexdigest())
    return Capture(cfg, require_renderer="RTX 3050")


def video(frames, codec):
    from cosmic_engine import media
    with tempfile.TemporaryDirectory() as d:
        e = media.Encoder(Path(d) / "a.mp4", (frames[0].shape[1], frames[0].shape[0]), 60, codec)
        for f in frames:
            e.write(f)
        e.close()
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(Path(d) / "a.mp4"), "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        p = media.probe(Path(d) / "a.mp4")
    return {"decoded": hashlib.sha256(raw).hexdigest(), "pix_fmt": p["pix_fmt"], "color": p["color"]}


def run():
    from cosmic_engine.offline import FILM_SECONDS, Shot
    film = Shot("film", 0.0, FILM_SECONDS)
    out = {"size": [SIZE["width"], SIZE["height"]], "presets_full_size": {}, "configs": {}, "sequences": {}}
    from cosmic_engine.offline import PRESETS
    for n in ("I6-REF", "I6-R1", "I6-DEV"):
        out["presets_full_size"][n] = PRESETS[n].digest()
    for cname, cfg in configs().items():
        out["configs"][cname] = {"digest": cfg.digest(), "config": asdict(cfg)}
        samples = [] if cname == "I6-REF" else None
        r = capture_renderer(cfg, samples)
        try:
            for sname, (first, count) in SEQUENCES.items():
                seq = out["sequences"].setdefault(sname, {})
                outputs = []
                for index in range(first, first + count):
                    if samples is not None:
                        samples.clear()
                    rgb, meta = r.render(index / 60.0, film)
                    row = {"output": sha(rgb)}
                    if cname == "I6-REF":
                        lin = r.scene_linear(index / 60.0, film)
                        half = np.frombuffer(r.frame.read(components=3, alignment=1, dtype="f2"), np.float16)
                        row.update({"scene_linear": sha(lin), "display_half": sha(half), "sample_scene_linear": list(samples),
                                    "film_seconds": meta["film_seconds"], "exposure_shift_s": meta["exposure_shift_s"],
                                    "sample_film_seconds": meta["sample_film_seconds"], "sample_states": meta["sample_states"],
                                    "field_times": meta["field_times"], "spatial_offsets": meta["spatial_offsets"],
                                    "temporal_samples": meta["temporal_samples"], "digest": meta["digest"],
                                    "scene_mean_rgb": lin.reshape(-1, 3).astype(np.float64).mean(0).tolist(),
                                    "output_mean": float(rgb.astype(np.float64).mean())})
                    seq.setdefault(str(index), {})[cname] = row
                    outputs.append(rgb)
                    print(cname, sname, index, row["output"][:12], flush=True)
                codec = "hevc-light10" if rgb.dtype == np.uint16 else "hevc-master"
                seq.setdefault("video", {})[cname] = {"codec": codec, **video(outputs, codec)}
        finally:
            r.close()
    return out


def compare(a, b, path=""):
    bad = []
    if isinstance(a, dict):
        for k in a:
            if k in ("config",):
                continue
            if k not in b:
                bad.append(f"{path}/{k} missing")
            else:
                bad += compare(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list):
        if len(a) != len(b):
            bad.append(f"{path} length {len(a)} != {len(b)}")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                bad += compare(x, y, f"{path}[{i}]")
    elif a != b:
        bad.append(f"{path}: {a} != {b}")
    return bad


def main(mode):
    if mode == "record":
        REC.parent.mkdir(parents=True, exist_ok=True)
        REC.write_text(json.dumps(run(), indent=1))
        print("recorded", REC)
        return 0
    rec = json.loads(REC.read_text())
    bad = compare(rec, run())
    print("verify:", "exact" if not bad else f"{len(bad)} differences")
    for b in bad[:40]:
        print("  ", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "verify"))
