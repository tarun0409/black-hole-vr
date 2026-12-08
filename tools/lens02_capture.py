"""Resumable isolated 8K review captures. One state/method per invocation.
Full production frames for F0/point/finite; dense controls use the identical full-size
framebuffer and projection, rendering only disjoint tiles around each measured crop.
"""
from dataclasses import replace
import json
from pathlib import Path
import sys
import time

import numpy as np
from PIL import Image, ImageDraw
from lens02_frames import CONFIGS, CROP, H, LUMA, OUT, W, crop, states, windows, worst
from cosmic_engine.offline import OfflineRenderer, Shot

DEST = OUT / "frames"
MODES = ("F0", "lens-point", "lens-finite", "F0-8x8", "lens-point-8x8")


def write_json(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=1, allow_nan=False))
    temp.replace(path)


def select_windows(name, radius):
    folder = DEST / name
    with Image.open(folder / "F0.png") as first, Image.open(folder / "lens-point.png") as second:
        baseline = np.asarray(first)
        difference = np.abs(baseline.astype(np.int16) - np.asarray(second)) @ LUMA
        lo = windows(radius)
        lo.update({f"model-difference-{i+1}": xy for i, xy in enumerate(worst(difference))})
        # Independent of the experimental image: bright warm disk edge and blue-side band.
        r, g, b = np.moveaxis(baseline.astype(np.int16), 2, 0)
        labels = {"disk-edge": np.abs(np.diff(r, axis=0, prepend=r[:1])) * (r > b+15),
                  "blue-band": np.maximum(b-r, 0) * (b > 30)}
        for label, field in labels.items():
            lo[label] = worst(field, 1)[0]
    lo["pole"] = (W//2, CROP[1]//2)
    lo["seam"] = (CROP[0]//2, H//2)
    return lo


def tiles(boxes):
    # Sum each pixel only once even where several crops overlap. 64 pixels of
    # halo surround each requested window for the display filters.
    groups = set()
    for x,y in boxes.values():
        x0=int(np.clip(x-CROP[0]//2,0,W-CROP[0]))
        y0=int(np.clip(y-CROP[1]//2,0,H-CROP[1]))
        for j in range(max(0,y0-64)//128, (min(H,y0+CROP[1]+64)+127)//128):
            for i in range(max(0,x0-64)//256, (min(W,x0+CROP[0]+64)+255)//256):
                groups.add((j,i))
    # Merge adjacent tiles in a row to bound the number of submissions.
    result=[]
    for j in sorted({j for j,i in groups}):
        indices=sorted(i for row,i in groups if row==j)
        start=last=indices[0]
        for i in indices[1:]+[W]:
            if i!=last+1:
                result.append((256*start,H-(j+1)*128,256*(last-start+1),128))
                start=i
            last=i
    return result


def capture(name, key):
    folder=DEST/name
    folder.mkdir(parents=True,exist_ok=True)
    t=states()[name]
    shot=Shot(name,t-1,t+1,0.,0.)
    cfg=replace(CONFIGS[key],width=W,height=H,projection="equirectangular")
    renderer=OfflineRenderer(cfg,"RTX 3050",profile=True)
    dense=key.endswith("-8x8")
    try:
        if dense:
            boxes=select_windows(name,renderer.state(t)["observer_radius"])
            rects=tiles(boxes)
            def draw_region():
                for rect in rects:
                    renderer.scene.scissor=rect
                    renderer.view.triangle.render(vertices=3)
                renderer.scene.scissor=None
            renderer._scene_pass=draw_region
        else:
            renderer.render(t-1/60,shot)
        start=time.perf_counter()
        image,meta=renderer.render(t,shot)
        elapsed=time.perf_counter()-start
        if dense:
            for label,center in boxes.items():
                part,_=crop(image,center)
                Image.fromarray(part).save(folder/f"{key}-{label}.png")
            write_json(folder/"windows.json",boxes)
        else:
            temp=folder/f"{key}.tmp"
            Image.fromarray(image).save(temp,format="PNG",compress_level=1)
            temp.replace(folder/f"{key}.png")
            Image.fromarray(image).resize((1920,960),Image.Resampling.LANCZOS).save(DEST/f"{name}-{key}-1920.jpg",quality=92)
        write_json(folder/f"{key}.json",dict(frame_s=elapsed,scope="regional" if dense else "full",
                   warmed=not dense,meta=meta,resolution=[W,H]))
    finally:
        renderer.close()


def summarize(name):
    folder=DEST/name
    boxes=json.loads((folder/"windows.json").read_text())
    sheet=Image.new("RGB",(5*CROP[0],len(boxes)*(CROP[1]+20)))
    pen=ImageDraw.Draw(sheet)
    full={k:np.array(Image.open(folder/f"{k}.png")) for k in MODES[:3]}
    errors={k:{} for k in full}
    for row,(label,center) in enumerate(boxes.items()):
        parts={}
        for col,key in enumerate(MODES):
            part=crop(full[key],center)[0] if key in full else np.array(Image.open(folder/f"{key}-{label}.png"))
            parts[key]=part
            x,y=col*CROP[0],row*(20+CROP[1])
            sheet.paste(Image.fromarray(part),(x,y+20))
            pen.text((x+4,y+3),f"{name} | {label} | {key}",fill="white")
        for key in full:
            ref="F0-8x8" if key=="F0" else "lens-point-8x8"
            err=np.abs(parts[key].astype(np.int16)-parts[ref])@LUMA
            errors[key][label]=np.percentile(err,[50,95,99,100]).tolist()
    sheet.save(DEST/f"{name}-crops.png")
    path=DEST/"frames.json"
    all_results=json.loads(path.read_text()) if path.exists() else {}
    timing={k:json.loads((folder/f"{k}.json").read_text()) for k in MODES}
    all_results[name]=dict(t=states()[name],radius=timing["F0"]["meta"]["sample_states"][0]["observer_radius"],
                           crops=boxes,timing=timing,errors=errors,controls="8x8 on native crops with halo")
    write_json(path,all_results)


if __name__=="__main__":
    name,key=sys.argv[1:]
    summarize(name) if key=="summary" else capture(name,key)
