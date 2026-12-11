"""CINEMA-01/02 sections 4, 26: the frozen CINEMA-01/01 presentation. record|verify tools/data/cinema01_freeze/cinema01.json.
From one scene-linear frame per film state (preset I5-B at the recorded size, one sample; its hash is stored too): the 8-bit
output of the legacy display, every look x glare, every tone curve, and 10-bit output; and the scene-linear frame with
disk_edge_exact. Digests are those of the recorded reduced-size configurations, listed beside the full presets'.
Run from the project venv: python tools/cinema02_control.py record|verify"""
import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
REC = ROOT / "tools/data/cinema01_freeze/cinema01.json"
sha = lambda a: hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def main(mode):
    from cosmic_engine import cinema as C
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    import light01_frequency as F
    small = dict(width=1024, height=512, spatial_samples=1, shutter_degrees=0.0, field_reuse="exact")
    cases = {f"{l} {g}": replace(C.LOOKS[l], glare=g, tone="balanced") for l in ("C0", "C1", "C2", "C3") for g in ("off", "compact", "restrained", "strong")}
    cases |= {f"C1 compact {t}": replace(C.LOOKS["C1"], glare="compact", tone=t) for t in ("legacy-curve", "shoulder-luminance", "hable", "khronos-neutral")}
    out = {"size": [1024, 512], "presets_full_size": {n: PRESETS[n].digest() for n in ("I5-B", "I5-C", "I6-DEV")}, "looks": {n: {k: v for k, v in vars(x).items() if k not in ("alpha", "white", "whiten", "whiten_from", "contrast", "transfer", "sanitize")} for n, x in cases.items()}, "glare": C.GLARE, "frames": {}}
    for label, c in (("I5-B", PRESETS["I5-B"]), ("I5-B disk_edge_exact", replace(PRESETS["I5-B"], disk_edge_exact=True))):
        r = OfflineRenderer(replace(c, **small), "RTX 3050")
        for s in ("distant", "cut-14rg", "end"):
            t = F.film_states()[s][0]; shot = Shot(s, t - 1, t + 1, 0.0, 0.0)
            legacy, _ = r.render(t, shot); x = r.scene_linear(t, shot)
            row = {"digest": replace(c, **small).digest(), "scene_linear": sha(x), "legacy": sha(legacy)}
            if label == "I5-B":
                for bits in (8, 10):
                    p = C.PostProcessor(C.LOOKS["C1"], context=r.ctx, bits=bits); p.load(x)
                    for n, look in cases.items() if bits == 8 else [("C1 compact", cases["C1 compact"])]:
                        p.set(look); row[f"{n} {bits}-bit"] = sha(p.show())
                    p.close()
            out["frames"][f"{label} {s}"] = row
        r.close()
    out = json.loads(json.dumps(out))
    if mode == "record":
        REC.write_bytes((json.dumps(out, indent=1) + "\n").encode()); print("recorded", sum(len(v) for v in out["frames"].values())); return 0
    want = json.loads(REC.read_text())
    bad = [f"{f} {k}" for f, v in want["frames"].items() for k, h in v.items() if out["frames"][f][k] != h] + [k for k in ("presets_full_size", "looks", "glare") if out[k] != want[k]]
    print("CINEMA-01/01 freeze: " + (f"reproduced exactly ({sum(len(v) for v in want['frames'].values())} values)" if not bad else "DIFFERS: " + ", ".join(bad[:12])))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
