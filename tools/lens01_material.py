"""Equal-emitter checks at orders 1, 3 and 2, 4, using the accepted RTX flow texture."""
import csv
from dataclasses import replace
import json
from math import atan2,cos,pi,sin,sqrt
from pathlib import Path

import numpy as np
from PIL import Image
from lens01_gpu import OUT,ROOT,SHADERS,Probe
from lens01_rings import rays
from cosmic_engine.offline import PRESETS,OfflineRenderer


def run():
    rows=list(csv.DictReader((OUT/"ring-positions.csv").open()))
    p=Probe()
    data=[]
    try:
        normal=p.normal
        ex=np.cross(normal,[0,1,0]);ex/=np.linalg.norm(ex);ey=np.cross(normal,ex)
        for entry in rows:
            if entry["r"]!="14.0" or entry["azimuth"]!="0.7" or entry["ring_rg"]!="10.0":
                continue
            order=int(entry["order"]); az=.7
            alpha=np.radians(float(entry["cpu_launch_deg"]))
            _,hits,aux,_,_=p.run(14.,True,rays(alpha,az),order=order)
            if int(hits[0,0,1])!=order:
                continue
            expected=atan2(-normal[2],normal[0]*cos(az)+normal[1]*sin(az))%pi+(order-1)*pi
            def point(phi,r):
                d=np.array([sin(phi)*cos(az),sin(phi)*sin(az),cos(phi)])
                return [r*float(d@ex),r*float(d@ey)]
            data.append(dict(order=order,ideal=point(expected,10),gpu_hit=point(float(aux[0,0,1]),float(hits[0,0,0]))))
        grazing=[]
        for epsilon in (0.,3e-7,3e-6,1e-3):
            # Plane n=(0,1,eps) and all rays in x-z. Nonzero eps gives the same
            # geometric crossing at pi/2 while the shader coplanar cutoff differs.
            p.program["disk_normal"].value=tuple(np.array([0.,1.,epsilon])/sqrt(1+epsilon**2))
            a=np.linspace(.05,pi-.05,512)
            hit=p.run(14.,True,rays(a,0.))[1][0]
            grazing.append(dict(normal_z=epsilon,hard_annulus_hits=int(np.sum(hit[:,1]>0))))
    finally:
        p.close()
    cfg=replace(PRESETS["D09-S1-R3"],width=96,height=48)
    r=OfflineRenderer(cfg,"RTX 3050")
    try:
        t=181.40964966834224
        disk_time=r.state(t)["disk_time"]
        r.flow.update(disk_time,tiles=4)
        fs="""#version 330 core
uniform sampler2D field; uniform vec2 uv; out vec4 col;
void main(){col=textureLod(field,uv,0.);}"""
        prog=r.ctx.program(vertex_shader=(SHADERS/"preview.vert").read_text(),fragment_shader=fs)
        vao=r.ctx.vertex_array(prog,[])
        target=r.ctx.simple_framebuffer((1,1),components=4,dtype="f4")
        target.use()
        r.flow.texture.use(0)
        for row in data:
            for key in ("ideal","gpu_hit"):
                prog["uv"].value=tuple(np.array(row[key])/r.flow.extent+.5)
                vao.render(vertices=3)
                row[key+"_field"]=np.frombuffer(target.read(components=2,dtype="f4"),np.float32).tolist()
        target.release();vao.release();prog.release()
    finally:
        r.close()
    current=OUT/"checks/replay/frame_010888.png"
    prior=ROOT/"renders/refinements/DISK-01/10/checks/replay/cut-14rg/single/frame_010888.png"
    replay=np.array_equal(np.asarray(Image.open(current)),np.asarray(Image.open(prior)))
    (OUT/"material.json").write_text(json.dumps(dict(film_time=t,disk_time=disk_time,lod=0,
        intersections=data,grazing=grazing,R3_pixel_identical_to_iteration10=bool(replay)),indent=2))


if __name__=="__main__":
    run()
