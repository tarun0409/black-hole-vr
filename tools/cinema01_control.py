"""CINEMA-01/01 sections 4, 26: the frozen displays. record|verify tools/data/cinema01_freeze/display.json: the 8-bit output
(1024 x 512 equirectangular, one sample) of the legacy display, bloom on and off, for I5-B, I5-C and D09-S1-R3, and of the
provisional looks, at three film states; the legacy display's constants. Run: python tools/cinema01_control.py record|verify"""
import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
REC = ROOT / "tools/data/cinema01_freeze/display.json"
LEGACY = dict(order=["bloom added to the scene", "split tone", "gain 0.82", "tone curve on the peak channel", "highlight desaturation", "sRGB transfer", "8-bit rounding"],
              exposure_ev=-0.5, exposure_applied="in the scene pass, before storage", bloom_strength=0.16, bloom_threshold="smoothstep(0.7, 1.5, peak channel)", bloom_kernel="9-tap, offsets 1.3846 and 3.2308 half-resolution texels", bloom_x_scale="1 / max(0.15, cos latitude)",
              bloom_storage="RGBA16F, half resolution", split_tone=dict(shadows=[0.88, 0.96, 1.08], highlights=[1.035, 1.01, 0.96], luminance=[0.015, 0.55]), gain=0.82, tone="wide-shoulder: knee 0.12, width 0.23, join 4.0", desaturation="0.20 x smoothstep(0.6, 0.98, mapped peak)",
              white_balance="none (D65), apart from the split tone", gamut="none: negative components reach 0 at the 8-bit target", sky_gain="2.83 (sky02g, sky02ga)", transfer="sRGB", video_tags="BT.709 primaries, transfer and matrix, limited range, 4:2:0")


def main(mode):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from light01_compare import present
    import light01_frequency as F
    base = dict(width=1024, height=512, spatial_samples=1, shutter_degrees=0.0, field_reuse="exact")
    cases = {"I5-B legacy": PRESETS["I5-B"], "I5-C legacy": PRESETS["I5-C"], "D09-S1-R3 legacy": PRESETS["D09-S1-R3"], **{f"I6-DEV {k}": replace(PRESETS["I6-DEV"], cinema_look=k) for k in ("C0", "C1", "C2", "C3")}}
    out = {}
    for n, c in cases.items():
        c = replace(c, **base)
        r = OfflineRenderer(c, "RTX 3050"); out[n] = dict(digest=c.digest())
        for s in ("cut-14rg", "photon-sphere", "end"):
            t = F.film_states()[s][0]; shot = Shot(s, t - 1, t + 1, 0.0, 0.0)
            rgb, _ = r.render(t, shot); out[n][s] = hashlib.sha256(rgb.tobytes()).hexdigest()
            if "legacy" in n:
                out[n][s + " bloom off"] = hashlib.sha256(present(r, 0.0).tobytes()).hexdigest()
                r.view.display.present["bloom_strength"].value = c.bloom
        r.close(); print(n, {k: v[:10] for k, v in out[n].items()}, flush=True)
    if mode == "record":
        REC.parent.mkdir(parents=True, exist_ok=True)
        REC.write_bytes((json.dumps(dict(legacy_display=LEGACY, cases=out), indent=1) + "\n").encode()); return 0
    want = json.loads(REC.read_text())["cases"]
    bad = [f"{n} {k}" for n, w in want.items() for k in w if out[n][k] != w[k]]
    print("display freeze: " + ("reproduced exactly" if not bad else "DIFFERS: " + ", ".join(bad)))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
