"""Controlled sky sources, disk markers, ray-fate and angular error maps. No production settings edited."""
import json
from math import acos, cos, pi, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from lens01_gpu import OUT, Probe
from lens01_reference import critical_cosine, trace

DEST = OUT/"maps"
FATE_RGB = np.array([[255,0,255],[146,171,211],[18,20,26],[95,55,72],[252,183,81],[255,0,0]],np.uint8)


def atlas(stars=False):
    w,h=1440,720
    image=Image.new("RGB",(w,h),(0,0,0))
    d=ImageDraw.Draw(image)
    if stars:
        rng=np.random.default_rng(137)
        for i in range(40):
            x=int(rng.uniform(12,w-30))
            y=int(h*acos(rng.uniform(-.96,.96))/pi)
            color=((255,190,115),(149,199,255),(232,242,227),(148,244,196))[i%4]
            d.ellipse((x-4,y-4,x+4,y+4),fill=color)
            d.text((x+5,y-5),f"S{i+1:02d}",fill=color)
    else:
        for j in range(0,180,30):
            for k in range(0,360,30):
                fill=(38+int(k/6),47+int((180-j)/4),99 if j<90 else 52)
                d.rectangle((4*k,4*j,4*k+119,4*j+119),fill=fill,outline=(173,177,164))
                d.text((4*k+5,4*j+4),f"{k} / {90-j:+}",fill=(250,238,203))
    return np.asarray(image)


GRID,STARS=atlas(),atlas(True)


def sphere(w,h,lo=0.,hi=pi,dx=.5,dy=.5):
    a=(np.arange(h)+dy)/h*(hi-lo)+lo
    az=(np.arange(w)+dx)*2*pi/w
    c=np.broadcast_to(np.cos(a)[:,None],(h,w))
    return np.stack((c,np.sin(a)[:,None]*np.cos(az),np.sin(a)[:,None]*np.sin(az),
                     np.full_like(c,(hi-lo)/h)),axis=-1),a


def perspective(w,h):
    y,x=np.mgrid[:h,:w]
    x=(2*(x+.5)-w)/h*np.tan(np.radians(45))
    y=(h-2*(y+.5))/h*np.tan(np.radians(45))
    d=np.stack((-np.ones_like(x),x,y),axis=-1)
    d/=np.linalg.norm(d,axis=-1,keepdims=True)
    return np.dstack((d,np.full_like(x,2/h)))


def rgb(value):
    return Image.fromarray(np.asarray(np.clip(value,0,255),np.uint8)).convert("RGB")


def board(pairs, tile_w=448):
    tile_h=round(tile_w*pairs[0][1].height/pairs[0][1].width)
    sheet=Image.new("RGB",(2*tile_w,((len(pairs)+1)//2)*(tile_h+23)),(18,20,23))
    draw=ImageDraw.Draw(sheet)
    for i,(name,img) in enumerate(pairs):
        x,y=i%2*tile_w,i//2*(tile_h+23)
        sheet.paste(img.resize((tile_w,tile_h),Image.Resampling.LANCZOS),(x,y+23))
        draw.text((x+6,y+4),name,fill="white")
    return sheet


def sky_image(atlas,phi,az,escaped):
    longitude=(az+np.where(np.sin(phi)<0,pi,0))%(2*pi)
    col=np.floor(longitude*atlas.shape[1]/(2*pi)).astype(int)%atlas.shape[1]
    row=np.minimum(atlas.shape[0]-1,(np.arccos(np.clip(np.cos(phi),-1,1))*atlas.shape[0]/pi).astype(int))
    return atlas[row,col]*escaped[...,None]


def disk_maps(probe,az,aux,hits):
    theta=aux[...,1]
    outward=np.stack((np.sin(theta)*np.cos(az),np.sin(theta)*np.sin(az),np.cos(theta)),axis=-1)
    ex=np.cross(probe.normal,[0,1,0])
    ex/=np.linalg.norm(ex)
    ey=np.cross(probe.normal,ex)
    phase=np.arctan2(outward@ey,outward@ex)
    radius=hits[...,0]
    order=hits[...,1]
    color=np.zeros((*radius.shape,3))
    color[order==1]=[85,102,136]
    color[order>=2]=[174,84,41]
    color[(order>0)&((radius%2<.15)|((phase*6/pi)%1<.06))]=[239,206,134]
    ring=np.zeros_like(color)
    for rad,tint in ((7,[255,170,65]),(10,[142,209,246]),(15,[185,217,126])):
        ring[abs(radius-rad)<.15]=tint
    return rgb(color),rgb(ring)


def capture(probe,r,fall,projection):
    w,h=768,384
    if projection=="sphere":
        rays,angles=sphere(w,h)
    else:
        rays=perspective(w,h)
    path,hits,aux,sky,gpu_ms=probe.run(r,fall,rays)
    opaque=probe.run(r,fall,rays,transparent=False)[0][...,0]
    fate=path[...,0].astype(int)
    escaped=fate==1
    az=np.arctan2(rays[...,2],rays[...,1])
    phi=path[...,1]
    edge=np.arccos(critical_cosine(r,fall))
    cls=FATE_RGB[fate].copy()
    cls[hits[...,1]==1]=[255,184,68]
    cls[hits[...,1]>=2]=[51,222,160]
    grid=rgb(sky_image(GRID,phi,az,escaped))
    stars=rgb(sky_image(STARS,phi,az,escaped))
    disk,rings=disk_maps(probe,az,aux,hits)
    pairs=[("A  uniform, unit radiance",rgb(escaped*230)),("B  source longitude / latitude (degrees)",grid),
           ("C  labelled star catalogue, seed 137",stars),("D  first emitting plane crossing; order 1 blue, later amber",disk),
           ("E  annuli 7 (gold), 10 (blue), 15 (green) rg",rings),("Fates + material hits (legend in README)",rgb(cls)),
           ("Vacuum termination only",rgb(FATE_RGB[fate])),("Backward outward horizon crossing",rgb(255*hits[...,3]))]
    key=f"{projection}-{'fall' if fall else 'static'}-{r:g}"
    mask_expected=np.arccos(np.clip(rays[...,0],-1,1))<edge
    metrics=dict(radius=r,fall=fall,size=[w,h],gpu_probe_ms=gpu_ms,
                 fates=np.bincount(fate.ravel(),minlength=6).tolist(),
                 opaque_fates=np.bincount(opaque.astype(int).ravel(),minlength=6).tolist(),
                 analytic_classification_disagreement=int(np.sum(escaped!=mask_expected)),
                 horizon_crossing_rays=int(hits[...,3].sum()),plane_order_counts=np.bincount(hits[...,1].astype(int).ravel()).tolist(),
                 steps_p50_p95_p99_max=np.percentile(path[...,2],[50,95,99,100]).tolist())
    if projection=="sphere":
        refs=[trace(r,cos(a),sin(a),fall) for a in angles]
        ref_phi=np.array([p.angle() for p in refs])[:,None]
        ref_escape=np.array([p.kind=="escape" for p in refs])[:,None]
        err=np.abs((phi.astype(float)-ref_phi+pi)%(2*pi)-pi)*180/pi
        error_rgb=np.zeros_like(cls)
        good=escaped & ref_escape
        error_rgb[...,0]=np.minimum(255,255*err/.046875)*good
        error_rgb[escaped!=ref_escape]=[255,0,255]
        pairs.extend([("B  CPU quadrature reference",rgb(sky_image(GRID,ref_phi,az,ref_escape))),
                      ("Escape error: black 0, red >=0.046875 deg, mismatch magenta",rgb(error_rgb))])
        metrics["escaped_error_deg_p50_p95_p99_max"]=np.percentile(err[good],[50,95,99,100]).tolist()
    board(pairs).save(DEST/f"{key}.png")
    if projection=="perspective":
        grid.save(DEST/f"{key}-native-grid.png")
    # Use the actual returned procedural sky before the shader's shifted_light.
    # Fixed monotone display for all optical controls, independent of film grading.
    g=np.zeros_like(phi)
    g[escaped]=1/aux[...,3][escaped] if fall else 1.
    gcap=np.minimum(g,4)
    tint=2**(np.clip(np.log2(np.maximum(gcap,.01)),-2,2)[...,None]*np.array([-.65,-.15,.65]))
    def display(x):
        return rgb(255*(x/(1+x))**(1/2.2))
    raw=sky[...,:3].astype(float)
    flat=np.full_like(raw,.035)*escaped[...,None]
    direct=probe.run(r,fall,rays,direct=True)[3][...,:3]
    pairs=[("Straight source directions, no occluder",display(direct)),("Geodesic sky with both factors, uncapped g^3",display(raw*tint*g[...,None]**3)),
           ("Procedural sky, geometry only",display(raw)),("Same geometry, g^3 only",display(raw*gcap[...,None]**3)),
           ("Same geometry, RGB hue only",display(raw*tint)),("Both factors, production g cap 4",display(raw*tint*gcap[...,None]**3)),
           ("Uniform sky, g^3 only",display(flat*gcap[...,None]**3)),("Uniform sky, g^3 + RGB hue",display(flat*tint*gcap[...,None]**3))]
    board(pairs).save(DEST/f"{key}-optics.png")
    metrics["escaping_fraction_over_cap"]=float((g[escaped]>4).mean()) if np.any(escaped) else None
    metrics["max_g"]=float(g.max())
    return metrics


def patch(probe):
    # Four-by-four equal subrays per cell, nominal 8K meridional footprint.
    # Local atlas has full azimuth but only a short range of polar angles.
    w,h=288,48
    r=3.1
    edge=acos(critical_cosine(r,True))
    pitch=pi/3840
    lo,hi=edge-30*pitch,edge+18*pitch
    gpu=np.zeros((h,w,3))
    ref=np.zeros_like(gpu)
    for y in range(4):
        for x in range(4):
            rays,angles=sphere(w,h,lo,hi,(x+.5)/4,(y+.5)/4)
            path=probe.run(r,True,rays)[0]
            az=np.arctan2(rays[...,2],rays[...,1])
            refs=[trace(r,cos(a),sin(a),True) for a in angles]
            ref+=sky_image(GRID,np.array([p.angle() for p in refs])[:,None],az,np.array([p.kind=="escape" for p in refs])[:,None])/16.
            gpu+=sky_image(GRID,path[...,1],az,path[...,0]==1)/16.
    board([("GPU RK4, 16 identical subrays",rgb(gpu)),("CPU quadrature, same subrays",rgb(ref)),
           ("Absolute source-code difference x16",rgb(abs(gpu-ref)*16))],576).save(DEST/"critical-patch.png")
    return dict(r=r,meridian_pitch_deg=180/3840,azimuth_pitch_deg=360/w,grid_code_error=np.percentile(abs(gpu-ref),[50,95,99,100]).tolist())


def run():
    DEST.mkdir(parents=True,exist_ok=True)
    p=Probe()
    try:
        rows={}
        for r,fall in ((60,True),(14,True),(3.1,False),(3.1,True),(2.1,False),(2.,True),(1.,True),(.75,True)):
            for projection in ("sphere","perspective"):
                rows[f"{r}-{fall}-{projection}"]=capture(p,r,fall,projection)
        rows["critical_patch"]=patch(p)
        rows["renderer"]=p.renderer
        (DEST/"maps.json").write_text(json.dumps(rows,indent=2))
    finally:
        p.close()


if __name__=="__main__":
    run()
