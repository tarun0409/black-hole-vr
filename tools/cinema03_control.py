"""CINEMA-01/03 section 3: the frozen CINEMA-01/02 presentation. record|verify tools/data/cinema02_freeze/cinema02.json.
Four film states at a reduced size (1024 x 512, one sample; their digests are kept apart from the full presets'): I6-DEV, I6-R1,
R1 without glare, with 3% and 4.5%, with the 2.2 code, each in 8 and 10 bits; the artistic warm disk from separately rendered
light; and the 8- and 10-bit video paths (the decoded planes of a short encode). With it: every look's parameters, the glare
definition, the sources' hashes (recorded, not compared: later code must reproduce the images, not the text).
Run from the project venv: python tools/cinema03_control.py record|verify"""
import hashlib
import json
import subprocess
import sys
import tempfile
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
REC = ROOT / "tools/data/cinema02_freeze/cinema02.json"
SOURCES = ("cinema.py", "media.py", "offline.py", "spectral.py", "shaders/cinema_present.frag", "shaders/cinema_glare.frag")
WARM_DISK = (0.361, 0.364)
sha = lambda a: hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def looks(C):
    r = C.LOOKS["R1"]
    return {"I6-DEV": C.LOOKS["C1"], "I6-R1": r, "R1 glare off": replace(r, glare="off"), "R1 glare 3%": replace(r, glare_scale=0.5),
            "R1 glare 4.5%": replace(r, glare_scale=0.75), "R1 2.2 code": replace(r, transfer="power 2.2")}


def video(frame, codec):
    from cosmic_engine import media
    with tempfile.TemporaryDirectory() as d:
        e = media.Encoder(Path(d) / "a.mp4", (frame.shape[1], frame.shape[0]), 30, codec)
        for _ in range(3):
            e.write(frame)
        e.close(); p = media.probe(Path(d) / "a.mp4")
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(Path(d) / "a.mp4"), "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return dict(decoded=hashlib.sha256(raw).hexdigest(), pix_fmt=p["pix_fmt"], color=p["color"])


def main(mode):
    from cosmic_engine import cinema as C
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    import light01_frequency as F
    small = dict(width=1024, height=512, spatial_samples=1, shutter_degrees=0.0, field_reuse="exact")
    cases = looks(C); base = replace(PRESETS["I5-B"], disk_edge_exact=True)
    out = {"size": [1024, 512], "presets_full_size": {n: PRESETS[n].digest() for n in ("I5-B", "I5-C", "I6-DEV", "I6-R1")},
           "reduced_size_digest": replace(base, **small).digest(), "looks": {n: asdict(x) for n, x in cases.items()}, "glare": C.GLARE, "warm_disk_white": WARM_DISK, "frames": {}, "video": {}}
    scenes = {}
    for part, kw in (("all", {}), ("disk", dict(ring_view="disk"))):
        r = OfflineRenderer(replace(base, **small, **kw), "RTX 3050"); out["renderer"] = r.renderer
        for s in ("distant", "cut-14rg", "photon-sphere", "end"):
            t = F.film_states()[s][0]; shot = Shot(s, t - 1, t + 1, 0.0, 0.0)
            r.render(t, shot); scenes[s, part] = r.scene_linear(t, shot)
        if part == "disk":
            for bits in (8, 10):
                p = C.PostProcessor(cases["I6-R1"], context=r.ctx, bits=bits)
                for s in ("distant", "cut-14rg", "photon-sphere", "end"):
                    x, d = scenes[s, "all"], scenes[s, "disk"]; row = out["frames"].setdefault(s, {"scene_linear": sha(x), "disk_only": sha(d)})
                    p.load(x)
                    for n, look in cases.items():
                        p.set(look); a = p.show(); row[f"{n} {bits}-bit"] = sha(a)
                        if s == "cut-14rg" and n in ("I6-R1", "R1 2.2 code"):
                            v = a if bits == 8 else np.round(np.clip(a, 0, 1) * 65535).astype(np.uint16)
                            out["video"][f"{n} {bits}-bit"] = video(v, "hevc-master" if bits == 8 else "hevc-master10")
                    look = cases["I6-R1"]
                    y = d.astype(np.float64) @ C.adaptation(look.white_xy, 1.0, WARM_DISK).T + (x - d.astype(np.float64)) @ C.adaptation(look.white_xy, look.white_strength).T
                    p.load(y.astype(np.float32)); p.set(replace(look, white_xy=None)); row[f"ARTISTIC warm disk {bits}-bit"] = sha(p.show())
                p.close()
        r.close()
    out = json.loads(json.dumps(out)); n = sum(len(v) for v in out["frames"].values()) + len(out["video"])
    if mode == "record":
        out["sources_sha256"] = {f: hashlib.sha256((ROOT / "cosmic_engine" / f).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for f in SOURCES}
        out["commit"] = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
        out["ffmpeg"] = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0].split(" Copyright")[0]
        REC.parent.mkdir(parents=True, exist_ok=True); REC.write_bytes((json.dumps(out, indent=1) + "\n").encode()); print("recorded", n); return 0
    want = json.loads(REC.read_text())
    bad = [f"{f} {k}" for f, v in want["frames"].items() for k, h in v.items() if out["frames"][f][k] != h] + [k for k, v in want["video"].items() if out["video"][k] != v]
    bad += [k for k in ("presets_full_size", "reduced_size_digest", "glare", "warm_disk_white") if out[k] != want[k]]
    bad += [f"look {n}" for n, v in want["looks"].items() if any(out["looks"][n][k] != q for k, q in v.items())]      # later fields may be added
    print("CINEMA-01/02 freeze: " + (f"reproduced exactly ({n} values)" if not bad else "DIFFERS: " + ", ".join(bad[:12])))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
