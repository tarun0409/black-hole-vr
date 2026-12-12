"""TEMPORAL-01/01: the offline renderer with and without pyglet's shadow window: GL version and profile, frame time, output.
Run from the project venv: python tools/temporal01_context.py shadow|noshadow (one process each)."""
import hashlib
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import offline as O  # noqa: E402  (sets shadow_window False)
import pyglet  # noqa: E402

mode = sys.argv[1]
pyglet.options["shadow_window"] = mode == "shadow"      # before the first window: restores the old behaviour for the A/B
cfg = replace(O.PRESETS["I6-REF"], width=2048, height=1024)
r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
info = {k: r.ctx.info[k] for k in ("GL_VERSION", "GL_RENDERER")}
info["profile_mask"] = r.ctx.info.get("GL_CONTEXT_PROFILE_MASK")
times, hashes = [], []
for i in range(4):
    t0 = time.perf_counter()
    rgb, meta = r.render((13682 + i) / 60.0, O.Shot("f", 0.0, 300.0))
    times.append(time.perf_counter() - t0)
    hashes.append(hashlib.sha256(rgb.tobytes()).hexdigest()[:16])
r.close()
info.update(frame_s=times, hashes=hashes)
out = ROOT / "renders/refinements/TEMPORAL-01/01/regression" / f"context-{mode}.json"
out.write_text(json.dumps(info, indent=1))
print(json.dumps(info))
