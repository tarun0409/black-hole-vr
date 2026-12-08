"""Critical-curve microscope and matched footprint integration on a native 8K angular lattice."""
import json
from math import acos,cos,pi,sin

import numpy as np
from PIL import Image,ImageDraw
from lens01_gpu import Probe,OUT
from lens01_maps import FATE_RGB,board,rgb,sphere
from lens01_reference import critical_cosine,trace


def source(phi,az,escape):
    # Smooth, bounded, band-limited in Cartesian sky directions, with fixed source radiance.
    x=np.sin(phi)*np.cos(az); y=np.sin(phi)*np.sin(az); z=np.broadcast_to(np.cos(phi),x.shape)
    return np.stack((.5+.40*np.cos(19*x+23*y),.5+.4*np.cos(31*z),.5+.4*np.sin(47*x-13*z)),axis=-1)*escape[...,None]


def run():
    directory=OUT/"maps"
    stats={}
    p=Probe()
    try:
        r=3.1
        edge=acos(critical_cosine(r,True))
        h,w=24,96
        pitch=pi/3840
        totals={}
        for sub in (1,2,4,16):
            cpu=np.zeros((h,w,3))
            gpu=np.zeros_like(cpu)
            for y in range(sub):
                alpha=edge+(np.arange(h)+(y+.5)/sub-h/2+.17)*pitch
                refs=[trace(r,cos(a),sin(a),True) for a in alpha]
                phi=np.array([v.angle() for v in refs])[:,None]
                mask=np.array([v.kind=="escape" for v in refs])[:,None]
                az=.7+(np.arange(w*sub)+.5)*pitch/sub
                c=np.broadcast_to(np.cos(alpha)[:,None],(h,w*sub))
                rays=np.stack((c,np.sin(alpha)[:,None]*np.cos(az),np.sin(alpha)[:,None]*np.sin(az),
                               np.full_like(c,pitch/sub)),axis=-1)
                path=p.run(r,True,rays)[0]
                gpu+=source(path[...,1],az,path[...,0]==1).reshape(h,w,sub,3).mean(2)/sub
                cpu+=source(phi,az,mask).reshape(h,w,sub,3).mean(2)/sub
            totals[sub]=(gpu,cpu)
        def errors(a,b):
            return np.percentile(255*abs(a-b),[50,95,99,100]).tolist()
        for n,(gpu,cpu) in totals.items():
            stats[str(n)] = dict(matched_geodesic_error=errors(gpu,cpu),reference_spatial_error=errors(cpu,totals[16][1]))
        board([("GPU, 4x4",rgb(255*totals[4][0])),("Quadrature, 4x4",rgb(255*totals[4][1])),
               ("Matched integrator error x32",rgb(255*32*abs(totals[4][0]-totals[4][1]))),
               ("Spatial error, CPU 2x2 vs 16x16, x4",rgb(255*4*abs(totals[2][1]-totals[16][1])))],480).save(directory/"8k-native-patch.png")
        r=3.
        lo,hi=pi/2-6e-6,pi/2+6e-6
        rays,a=sphere(384,256,lo,hi)
        path=p.run(r,False,rays)[0]
    finally:
        p.close()
    q=Probe(True)
    try:
        cand=q.run(r,False,rays)[0]
    finally:
        q.close()
    expected=np.broadcast_to(np.where(a[:,None]<pi/2,1,2),path.shape[:2])
    stats["magnified_static_tangent"]={key:np.bincount(arr.astype(int).ravel(),minlength=6).tolist()
                                      for key,arr in (("production",path[...,0]),("centered",cand[...,0]),("analytic",expected))}
    board([("Accepted solver, 12 microradians total height",rgb(FATE_RGB[path[...,0].astype(int)])),
           ("Analytic capture / escape",rgb(FATE_RGB[expected])),
           ("Centered trial, identical directions",rgb(FATE_RGB[cand[...,0].astype(int)])),
           ("Budget exhaustion only, magenta",rgb((path[...,0]==0)[...,None]*np.array([255,0,255])))],384).save(directory/"budget-microscope.png")
    (directory/"8k-patch.json").write_text(json.dumps(stats,indent=2))


if __name__=="__main__":
    run()
