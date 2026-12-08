"""Isolate bright tails of the matched 1080p flicker maps on the actual production shader."""
from dataclasses import replace
import json
from tempfile import TemporaryDirectory
from pathlib import Path
import shutil
from unittest.mock import patch

import numpy as np
from PIL import Image
from lens02_flicker import BASE, shots, luminance
from lens02_gpu import OUT, SHADERS


def run():
    from cosmic_engine.offline import OfflineRenderer

    shot = shots()["strong-field"]
    t = shot.start + 0.75
    mask = np.asarray(Image.open(OUT / "flicker/strong-field-lens-point-flicker-x8.png")) >= 240
    rows = {}
    for label, mode, edit in [
        ("production", "off", None), ("point", "point", None), ("linear", "linear", None),
        ("diffuse", "diffuse", None), ("stars", "stars", None),
        ("sky extinguished", "point", "lens_light *= 0.0;"),
        ("finite check", "point", "if (any(isnan(lens_light)) || any(isinf(lens_light))) lens_light = vec3(0.0);"),
    ]:
        with TemporaryDirectory() as temp:
            folder = Path(temp) / "shaders"
            shutil.copytree(SHADERS, folder)
            if edit:
                frag = folder / "black_hole.frag"
                original = frag.read_text(encoding="utf8")
                target = "    light += transmission * (infalling ? shifted_light(lens_light"
                assert original.count(target) == 1
                frag.write_text(original.replace(target, "    "+edit+"\n"+target), encoding="utf8")
            with patch("cosmic_engine.preview.files", return_value=Path(temp)):
                cfg = replace(BASE, projection="perspective", width=1920, height=1080, lens_footprint=mode)
                renderer = OfflineRenderer(cfg, "RTX 3050")
                try:
                    img, _ = renderer.render(t, shot)
                    linear = renderer.scene_linear(t, shot)
                    y = luminance(img)
                    hdr = linear.max(-1)
                    rows[label] = dict(high_tail_pixels=int(mask.sum()), display_mean=float(y[mask].mean()),
                                       hdr_p50_p95_p99_max=np.percentile(hdr[mask],[50,95,99,100]).tolist(),
                                       above100=int((hdr>100).sum()))
                    if label=="production":
                        baseline=y
                    rows[label]["absolute_codes_p50_p95_p99_max"] = np.percentile(abs(y[mask]-baseline[mask]),[50,95,99,100]).tolist()
                finally:
                    renderer.close()
    (OUT / "flicker/outliers.json").write_text(json.dumps(dict(t=t,rows=rows),indent=2))


if __name__=="__main__":
    run()
