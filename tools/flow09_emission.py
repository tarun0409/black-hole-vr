"""Native band contrast and scene-linear allocation of radiance to the brightest disk cores."""

from dataclasses import replace
import numpy as np
from PIL import Image

from flow09 import OUT,SHARES,args_for
from flow05_metrics import luminance,DetailAnalyzer
from flow05_render import CONFIG,open_view,read_rgb
from flow06_render import poses,set_pose,video_sink
from flow06_display import record,sheet
from flow07_render import native_box
from cosmic_engine.flow import LEGACY_MODULATION_MEAN


def audit():
    rows={}
    items=poses()
    for share in SHARES:
        args=args_for("O-BE",share)
        v=open_view(items["close-disk"],args,(1280,720))
        size=(1280,720)
        f=v.ctx.simple_framebuffer(size,components=4)
        for key in ("distant","face-on","close-disk"):
            mask=np.load(OUT.parent/"05/stages/720p/V6-F2-Cr-ev-1"/f"{key}-stages"/"probes-f16.npz")["first"][...,3]>0
            set_pose(v,items[key],size,key)
            parts=[]
            for part in (0,1,2):
                v.flow.split_part=part
                f.use()
                v.render_frame(size)
                rgb=np.frombuffer(v.display.targets[0][1].read(),"f2").reshape(size[1],size[0],4)[::-1,:,:3]
                parts.append(luminance(rgb.astype("f4"))[mask])
            total,broad,inter=parts
            # Both partial images contain the same transmitted sky. Remove it algebraically.
            sky=broad+inter-total
            disk=total-sky
            fine=inter-sky
            core=disk>=np.percentile(disk,99)
            name=f"E{round(share*100)}"
            crop=Image.open(OUT/"stills"/name/(key+"-native.png"))
            gray=luminance(np.asarray(crop,"f4"))
            band=DetailAnalyzer(np.ones_like(gray,bool),{}).spectrum(gray)
            rows[f"{name}/{key}"]=dict(top1_radiance_share=float(disk[core].sum()/disk.sum()),
                 fine_fraction=float(fine.sum()/disk.sum()),fine_fraction_at_core=float(fine[core].sum()/disk[core].sum()),
                 disk_radiance_p50_p95_p99_p999_max=np.percentile(disk,[50,95,99,99.9,100]).tolist(),
                 native_display_band_rms=[r["rms"] for r in band])
        f.release()
        v.wnd.close()
    record(OUT/"cores.json",rows)


def comparison():
    pose=poses()["close-disk"]
    size=(960,540)
    view=open_view(pose,args_for("O-BE",.30),size)
    f=view.ctx.simple_framebuffer(size,components=4)
    field=view.flow
    field.update(0.,tiles=4)
    vals=field.read_split()[field.annulus_mask()]
    broad=np.exp(.6*(vals[:,0]-.5)/.19).mean()/field.split_norm[0]
    fine=vals[:,1].mean()/field.split_norm[1]
    del vals
    cases=((.4,3),(.3,3),(.3,6))
    from PIL import ImageDraw
    with video_sink(OUT/"material-motion.mp4",(1440,294),30) as (write,_):
        for i in range(120):
            set_pose(view,{**pose,"shader_time":40+i/30},size,"compare")
            field.update(view.animation_time,tiles=4)
            field.bind(view.program)
            canvas=Image.new("RGB",(1440,294))
            for k,(share,palette) in enumerate(cases):
                view.program["flow_palette"].value=palette
                view.program["flow_params"].value=(.6,1.,.25,share)
                view.program["flow_norm"].value=LEGACY_MODULATION_MEAN/((1-share)*broad+share*fine)
                f.use()
                view.display.draw(view.triangle,size)
                canvas.paste(Image.fromarray(read_rgb(f)).resize((480,270),Image.Resampling.LANCZOS),(480*k,24))
                ImageDraw.Draw(canvas).text((480*k+4,4),f"f={share} | {'P35' if palette==6 else 'P3'}",fill="white")
            write(canvas)
    f.release()
    view.wnd.close()


if __name__=="__main__":
    audit()
    comparison()
