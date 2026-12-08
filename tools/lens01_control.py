"""Matched film frames, sampling controls and acceptance regressions on the RTX."""
from dataclasses import replace
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

import numpy as np
from PIL import Image
from lens01_gpu import OUT, ROOT, SHADERS, centered_sources

sys.path.insert(0, str(ROOT))
from cosmic_engine.offline import InfallTimeline, OfflineRenderer, PRESETS, RadialInfall, representative_shots


class TimedDraw:
    def __init__(self, renderer):
        self.ctx = renderer.ctx
        self.draw = renderer.view.triangle
        self.queries = []

    def render(self, **kwargs):
        with self.ctx.query(time=True) as q:
            self.draw.render(**kwargs)
        self.queries.append(q)


def measure(label, centered=False):
    directory = OUT / "production"
    directory.mkdir(parents=True, exist_ok=True)
    width,height,projection = (7680,3840,"equirectangular") if label=="8k" else (1920,1080,"perspective")
    shots = representative_shots(RadialInfall(60),InfallTimeline(300))
    rows = {}
    for control in (("centered",) if centered else ("S1-R3",) if label=="8k" else ("S1-R3","point-time","point-space","point-both")):
        cfg = replace(PRESETS["D09-S1-R3"],width=width,height=height,projection=projection)
        if control in ("point-time","point-both"):
            cfg = replace(cfg,shutter_degrees=0.)
        if control in ("point-space","point-both"):
            cfg = replace(cfg,spatial_samples=1)
        r = OfflineRenderer(cfg,"RTX 3050",profile=True)
        timer = TimedDraw(r)
        r.view.triangle = timer
        try:
            for name in ("cut-14rg","photon-sphere","interior-aft"):
                shot = shots[name]
                t = shot.start+.5
                r.render(t-1/60,shot)
                timer.queries.clear()
                start = time.perf_counter()
                rgb,meta = r.render(t,shot)
                wall = time.perf_counter()-start
                draws = [q.elapsed/1e6 for q in timer.queries]
                timer.queries.clear()
                key = f"{label}-{name}-{control}"
                im = Image.fromarray(rgb)
                im.resize((960,round(960*height/width)),Image.Resampling.LANCZOS).save(directory/f"{key}.png")
                x,y = width//2,height//2
                crop = im.crop((x-256,y-128,x+256,y+128))
                crop.save(directory/f"{key}-native.png")
                delta = None
                if control!="S1-R3":
                    base = Image.open(directory/f"{label}-{name}-S1-R3-native.png")
                    diff = np.abs(np.asarray(base,dtype=float)-np.asarray(crop))
                    delta = np.percentile(diff,[50,95,99,100]).tolist()
                mem = subprocess.check_output(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"],text=True).strip()
                rows[key] = dict(meta=meta,framebuffer=[width,height],scene_gpu_ms=draws,
                                 synchronized_frame_s=wall,board_memory_mib_after_frame=mem,
                                 crop_code_error_p50_p95_p99_max=delta)
                suffix="-centered" if centered else ""
                (directory/f"{label}{suffix}.json").write_text(json.dumps(rows,indent=2))
                print(key,round(wall,3),flush=True)
        finally:
            r.view.triangle=timer.draw
            r.close()


if __name__=="__main__":
    if "--centered" in sys.argv:
        with tempfile.TemporaryDirectory() as temp:
            shaders=Path(temp)/"shaders"
            shutil.copytree(SHADERS,shaders)
            orbit,scene=shaders/"schwarzschild.glsl",shaders/"black_hole.frag"
            x,y=centered_sources(orbit.read_text(encoding="utf8"),scene.read_text(encoding="utf8"))
            orbit.write_text(x,encoding="utf8")
            scene.write_text(y,encoding="utf8")
            with patch("cosmic_engine.preview.files",return_value=Path(temp)):
                measure(sys.argv[1],True)
    elif sys.argv[1]=="checks":
        import flow10_checks
        flow10_checks.OUT = OUT/"checks"
        flow10_checks.regression()
        flow10_checks.accepted()
    else:
        measure(sys.argv[1])
