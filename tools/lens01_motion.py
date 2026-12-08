"""Film-clock motion. Point-ray validation alongside shutter-integrated production evidence."""
from dataclasses import replace
import json
from math import cos,pi,sin

import numpy as np
from PIL import Image,ImageDraw

from lens01_gpu import OUT,ROOT,Probe
from lens01_maps import GRID,STARS,board,disk_maps,rgb,sky_image,sphere
from lens01_reference import trace
from cosmic_engine.infall import InfallTimeline,RadialInfall
from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot, film_time_at_radius
from flow06_render import video_sink


def run():
    dest=OUT/"motion"
    dest.mkdir(parents=True,exist_ok=True)
    fall,timeline=RadialInfall(60),InfallTimeline(300)
    starts=[("distant",0),("intermediate",film_time_at_radius(30,fall,timeline)),("close",film_time_at_radius(14,fall,timeline)),
            ("strong",film_time_at_radius(5,fall,timeline)),("photon",film_time_at_radius(3,fall,timeline)-.5),
            ("horizon",239.5),("interior",film_time_at_radius(1,fall,timeline))]
    rays,alpha=sphere(384,192)
    az=np.arctan2(rays[...,2],rays[...,1])
    source=np.maximum(GRID//2,STARS)
    probe=Probe()
    log=[]
    try:
        with video_sink(dest/"film-clock-ray-comparison.mp4",(768,432),30) as (write,codec):
            for name,start in starts:
                prev_ref=prev_gpu=None
                for k in range(30):
                    t=start+k/30
                    r=fall.radius_at_time(timeline.proper_time_at(t,fall))
                    path,hits,aux,_,_=probe.run(r,True,rays)
                    refs=[trace(r,cos(a),sin(a),True) for a in alpha]
                    ref_phi=np.array([p.angle() for p in refs])[:,None]
                    ref_mask=np.array([p.kind=="escape" for p in refs])[:,None]
                    gpu_mask=path[...,0]==1
                    gpu=sky_image(source,path[...,1],az,gpu_mask)
                    ref=sky_image(source,ref_phi,az,ref_mask)
                    delta=gpu.astype(float)-ref
                    flicker=None if prev_gpu is None else np.percentile(abs(delta-(prev_gpu-prev_ref)),[95,99,100]).tolist()
                    disk,_=disk_maps(probe,az,aux,hits)
                    sheet=board([(f"{name}  {t:.3f} film s / {r:.5f} rg | GPU",rgb(gpu)),("Independent reference",rgb(ref)),
                                 ("First emitting disk crossing",disk),("Absolute sky error x8",rgb(abs(delta)*8))],384)
                    canvas=Image.new("RGB",(768,432))
                    canvas.paste(sheet,(0,0))
                    write(canvas)
                    log.append(dict(segment=name,t=t,r=r,classification_errors=int(np.sum(gpu_mask!=ref_mask)),
                                    budget=int(np.sum(path[...,0]==0)),frame_error_codes=np.percentile(abs(delta),[95,99,100]).tolist(),
                                    frame_change_error_codes=flicker))
                    prev_gpu=gpu.astype(float)
                    prev_ref=ref.astype(float)
    finally:
        probe.close()
    (dest/"diagnostic.json").write_text(json.dumps(dict(fps=30,codec=codec,frames=log),indent=2))
    cfg=replace(PRESETS["D09-S1-R3"],width=960,height=540,projection="perspective")
    shot=Shot("horizon",239.,241.,48.,4.)
    r=OfflineRenderer(cfg,"RTX 3050")
    log=[]
    try:
        with video_sink(dest/"production-horizon.mp4",(960,540),60) as (write,codec):
            for k in range(60):
                image,meta=r.render(239.5+k/60,shot)
                write(Image.fromarray(image))
                log.append(dict(t=meta["film_seconds"],samples=meta["temporal_samples"],radius=meta["sample_states"][0]["observer_radius"] if "observer_radius" in meta["sample_states"][0] else meta["sample_states"][0]))
    finally:
        r.close()
    (dest/"horizon.json").write_text(json.dumps(dict(preset=cfg.name,fps=60,codec=codec,frames=log),indent=2))


if __name__=="__main__":
    run()
