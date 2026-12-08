"""Centered shutters on diagnostic or actual film clocks. Integrate exposed scene-linear RGB."""

import argparse
from time import perf_counter

import moderngl
import numpy as np
from PIL import Image

from flow09 import OUT, args_for
from flow05_render import open_view, read_rgb
from flow05_metrics import luminance
from flow06_render import cut, poses, set_pose, video_sink
from flow06_display import record, sheet
from flow07_morph import VERTEX
from flow07_render import native_box


class Shutter:
    def __init__(self, key, size, panorama, palette, share, side):
        self.pose = poses()[key]
        self.size = size
        args = args_for("O-BE",share,palette,side)
        if panorama:
            args += ["--projection","equirectangular"]
        self.view = open_view(self.pose,args,size)
        self.ctx = self.view.ctx
        self.frame = self.ctx.simple_framebuffer(size,components=4)
        self.frame.use()
        self.view.render_frame(size)
        self.scene, self.texture = self.view.display.targets[0]
        self.accum = self.ctx.texture(size,4,dtype="f4")
        self.target = self.ctx.framebuffer([self.accum])
        self.copy = self.ctx.program(vertex_shader=VERTEX,fragment_shader="""#version 330
uniform sampler2D source;
uniform float weight;
out vec4 color;
void main(){ color = weight * texelFetch(source, ivec2(gl_FragCoord.xy), 0); }
""")
        self.quad = self.ctx.vertex_array(self.copy,[])

    def sample(self, t, film):
        state = {**self.pose, **(cut(t) if film else {"shader_time":t})}
        set_pose(self.view,state,self.size,"sample")
        f = self.view.flow
        f.update(state["shader_time"],tiles=4)
        f.bind(self.view.program)
        self.scene.use()
        self.view.triangle.render(vertices=3)

    def integrate(self,t,film,fps,angle,n):
        self.target.clear()
        for i in range(n):
            self.sample(t+((i+.5)/n-.5)*angle/(360*fps),film)
            self.target.use()
            self.texture.use(0)
            self.copy["weight"].value = 1/n
            self.ctx.enable(moderngl.BLEND)
            self.ctx.blend_func = moderngl.ONE,moderngl.ONE
            self.quad.render(vertices=3)
            self.ctx.disable(moderngl.BLEND)
        self.scene.use()
        self.accum.use(0)
        self.copy["weight"].value = 1
        self.quad.render(vertices=3)
        self.view.display.present_scene(self.frame)

    def close(self):
        for obj in (self.frame,self.target,self.accum,self.quad,self.copy):
            obj.release()
        self.view.wnd.close()


def convergence(palette,share):
    directory=OUT/"convergence"
    directory.mkdir(exist_ok=True)
    for key,start,film in (("close-disk",40.,False),("cut-14rg",poses()["cut-14rg"]["film_seconds"],True),
                           ("cut-photon",poses()["cut-photon"]["film_seconds"],True),("face-on",291.,False)):
        path=directory/f"{key}-{palette}-{share}.json"
        if path.exists():
            continue
        size=(3840,2160)
        s=Shutter(key,size,False,palette,share,4096)
        x,y,right,bottom=native_box(key,size)
        viewport=(x,size[1]-bottom,right-x,bottom-y)
        rows=[]
        # Nested dyadic temporal lattice. Each configuration uses actual midpoint quadrature.
        # 32 midpoints per shutter for the reference. Reuse identical physical sample times.
        for frame in (0,7):
            cache={}
            def sample(tick):
                if tick not in cache:
                    s.sample(start+frame/60+tick/(60*256),film)
                    a=np.frombuffer(s.scene.read(viewport=viewport,components=3,dtype="f2"),"f2")
                    cache[tick]=luminance(a.astype("f4").reshape(bottom-y,right-x,3))
                return cache[tick]
            for fps,angle in ((30,180),(60,90),(60,180),(60,360)):
                width=256*60/fps*angle/360
                def exposure(n):
                    return sum(sample(round(((i+.5)/n-.5)*width)) for i in range(n))/n
                ref=exposure(32)
                for n in (1,2,4,8,16):
                    v=exposure(n)
                    error=np.abs(v-ref)
                    rows.append(dict(frame=frame,fps=fps,angle=angle,n=n,mean=float(error.mean()),
                                     p99=float(np.percentile(error,99)),maximum=float(error.max()),
                                     reference_mean=float(ref.mean()),
                                     gradient_ratio=float(np.mean(abs(np.diff(v)))/max(1e-9,np.mean(abs(np.diff(ref)))))))
        record(path,dict(renderer=s.ctx.info["GL_RENDERER"],pose=s.pose,film=film,start=start,rows=rows))
        s.close()


def sequences(palette,share,n,vr,only=None):
    folder=OUT/("spherical" if vr else "motion")
    folder.mkdir(exist_ok=True)
    items=poses()
    keys=("distant","intermediate","close-disk","cut-14rg","cut-photon","interior-aft") if vr else (
        "close-disk","face-on","distant","intermediate","cut-150","cut-14rg","cut-photon")
    if only:
        keys=tuple(k for k in keys if k in only)
    for key in keys:
        film=key.startswith("cut-") or key=="interior-aft"
        start=items[key].get("film_seconds",285. if film else (290. if key=="face-on" else 40.))
        size=(7680,3840) if vr else ((3840,2160) if key=="close-disk" else (960,540))
        s=Shutter(key,size,vr,palette,share,4096)
        configs=((60,180,n),) if vr else ((30,0,1),(60,0,1),(60,180,n))
        if only and not vr:
            configs=((60,180,n),)   # targeted reruns: only the shutter configuration
        for fps,angle,samples in configs:
            stem=f"{key}-{palette}-{share}-{fps}-{angle}-{samples}"
            if (folder/(stem+".json")).exists():
                continue
            panels=[]
            changes=[]
            traces=[]
            previous=None
            count=4 if vr else 2*fps
            began=perf_counter()
            output_size=(1024,512) if vr else ((512,360) if size[0]==3840 else size)
            with video_sink(folder/(stem+".mp4"),output_size,fps) as (write,codec):
                for i in range(count):
                    s.integrate(start+i/fps,film,fps,angle,samples)
                    image=Image.fromarray(read_rgb(s.frame))
                    if vr:
                        image.save(folder/f"{stem}-{i}.jpg",quality=96,subsampling=0)
                        image=image.resize(output_size,Image.Resampling.LANCZOS)
                    elif size[0]==3840:
                        image=image.crop(native_box(key,size))
                    lumin=luminance(np.asarray(image,"f4"))
                    traces.append(lumin[::16,::16].copy())
                    if previous is not None:
                        difference=np.abs(lumin-previous)
                        changes.append(np.percentile(difference,[50,95,99,100]).tolist())
                    previous=lumin
                    write(image)
                    if i in (0,count//2,count-1):
                        panels.append((f"{key} | frame {i}",image))
            wall=perf_counter()-began
            series=np.asarray(traces)
            ft=np.abs(np.fft.rfft(series-series.mean(0),axis=0))**2
            freqs=np.fft.rfftfreq(count,1/fps)
            record(folder/(stem+".json"),dict(renderer=s.ctx.info["GL_RENDERER"],size=size,encoded=output_size,
                   change_p50_p95_p99_max=changes,power_above_12hz=float(ft[freqs>12].sum()/max(ft.sum(),1e-20)),
                   fps=fps,frames=count,angle=angle,n=samples,film=film,start=start,codec=codec,wall_s=wall))
            sheet(folder/(stem+".jpg"),panels,width=320)
        s.close()


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=("convergence","motion","vr"))
    p.add_argument("--palette",default="amber35")
    p.add_argument("--share",type=float,default=.3)
    p.add_argument("--samples",type=int,default=4)
    p.add_argument("--keys",nargs="*")
    a=p.parse_args()
    if a.stage=="convergence":
        convergence(a.palette,a.share)
    else:
        sequences(a.palette,a.share,a.samples,a.stage=="vr",a.keys)
