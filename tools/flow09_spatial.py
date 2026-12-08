"""Matched spatial sampling checks and spherical viewing directions."""

import numpy as np
from PIL import Image

from flow09 import OUT
from flow09_shutter import Shutter
from flow05_render import read_rgb
from flow05_metrics import luminance
from flow06_display import record,sheet
from flow06_render import poses,set_pose


def spatial():
    folder=OUT/"spatial"
    folder.mkdir(exist_ok=True)
    configs=poses()
    results={}
    for share in (0,.30,.40):
        for key in ("distant","face-on","cut-14rg"):
            size=(1280,720)
            v=Shutter(key,size,False,"amber35",share,4096)
            t=configs[key]["shader_time"]
            v.sample(t,False)
            v.view.display.present_scene(v.frame)
            image=read_rgb(v.frame)
            # Render the same rays at 2x density on both axes, area-average linear HDR, then apply native bloom.
            big=(2560,1440)
            fb=v.ctx.simple_framebuffer(big,components=4,dtype="f2")
            fb.use()
            v.view.program["resolution"].value=big
            v.view.triangle.render(vertices=3)
            arr=np.frombuffer(fb.read(components=4,dtype="f2"),"f2").reshape(720,2,1280,2,4)
            avg=arr.mean(axis=(1,3),dtype="f4").astype("f2")
            v.texture.write(avg.tobytes())
            v.view.display.present_scene(v.frame)
            ss=read_rgb(v.frame)
            mask=np.load(OUT.parent/"05/stages/720p/V6-F2-Cr-ev-1"/f"{'close-disk' if key=='cut-14rg' else key}-stages"/"probes-f16.npz")["first"][...,3]>0
            error=np.abs(luminance(image.astype("f4"))-luminance(ss.astype("f4")))[mask]
            results[f"{key}-{share}"]={"mean":float(error.mean()),"p95_p99_max":np.percentile(error,[95,99,100]).tolist()}
            sheet(folder/f"{key}-{share}.jpg",[("Point",Image.fromarray(image)),("2x2 linear average",Image.fromarray(ss))],columns=2,width=640)
            fb.release()
            v.close()
    record(folder/"spatial.json",results)


SPHERE_KEYS=("distant","intermediate","close-disk","cut-14rg","cut-photon","interior-aft")


def sphere(keys=SPHERE_KEYS):
    """One process per view is advisable (python tools/flow09_spatial.py sphere <key>): each view opens three
    windows with 4096² fields, and host memory ran out when all six ran in one process."""
    import json
    folder=OUT/"spatial"
    folder.mkdir(exist_ok=True)
    path=folder/"direction.json"
    metrics=json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    size=(7680,3840)
    for key in keys:
        # Probe centre, off-centre, both poles and the longitude seam at native scale.
        centres=[(3840,1920),(4224,2160),(8,1920),(3840,24),(3840,3816)]
        tiles=[]
        for side in (2048,4096):
            v=Shutter(key,size,True,"amber35",.3,side)
            v.sample(v.pose["shader_time"],False)
            v.view.display.present_scene(v.frame)
            rgb=read_rgb(v.frame)
            patches=[rgb[max(0,y-24):y+24,max(0,x-48):x+48].copy() for x,y in centres]
            tiles.append(patches)
            v.close()
            del rgb
        p=Shutter(key,(3840,2160),False,"amber35",.3,4096)
        p.sample(p.pose["shader_time"],False)
        p.view.display.present_scene(p.frame)
        pic=read_rgb(p.frame)
        # Nearest perspective pixel for each central panorama ray. Both images use top-down coordinates.
        u,vv=np.meshgrid(np.arange(-48,48)+.5,np.arange(-24,24)+.5)
        az=u*2*np.pi/7680
        el=-vv*np.pi/3840
        tan=p.view.program["tan_half_fov"].value
        ix=np.floor(1920+1080*np.tan(az)/tan).astype(int)
        iy=np.floor(1080-1080*np.tan(el)/(np.cos(az)*tan)).astype(int)
        projected=pic[iy,ix]
        diffs=[np.abs(a.astype("f4")-b) for a,b in zip(*tiles)]
        metrics[key]={"2k_4k_mean_p99_codes_by_direction":[[float(d.mean()),float(np.percentile(d,99))] for d in diffs],
                      "centre_perspective_panorama_mae":float(np.abs(projected.astype("f4")-tiles[1][0]).mean())}
        sheet(folder/f"{key}-direction.png",[("Perspective rays",Image.fromarray(projected)),("8K sphere",Image.fromarray(tiles[1][0]))],columns=2,width=384)
        p.close()
        record(path,metrics)


def regression():
    from flow05_render import CONFIG,open_view
    from refinement import read_presets
    rows={}
    for k,pose in read_presets(CONFIG,[]).items():
        size=(1280,720)
        v=open_view(pose,[],size)
        f=v.ctx.simple_framebuffer(size,components=4)
        f.use()
        v.render_frame(size)
        prior=np.asarray(Image.open(OUT.parent/"08/legacy-regression"/(k+".png")).convert("RGB"))
        rows[k]=int(np.abs(prior.astype("i2")-read_rgb(f)).max())
        f.release()
        v.wnd.close()
    record(OUT/"legacy.json",rows)


if __name__=="__main__":
    import sys
    if len(sys.argv)>1 and sys.argv[1]=="sphere":
        sphere(tuple(sys.argv[2:]) or SPHERE_KEYS)
    elif len(sys.argv)>1 and sys.argv[1]=="regression":
        regression()
    else:
        regression()
        spatial()
        sphere()
