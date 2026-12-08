"""Independent local boost, circular-emitter frequency, and full production seam checks."""
from dataclasses import replace
import json
from math import cos,pi,sin,sqrt

import numpy as np
from lens01_gpu import OUT
from lens01_reference import momentum
from cosmic_engine.offline import OfflineRenderer,PRESETS,Shot


def run():
    boosts=[]
    frequency=[]
    for r in (60.,30.,14.,8.,5.,3.1,3.,2.5,2.1,2.0001):
        v=sqrt(2/r); f=1-2/r
        for a in np.linspace(.01,pi-.01,129):
            c,s=cos(a),sin(a)
            e,l,dr,_,_=momentum(r,c,s,True)
            # Normalize the spatial momentum in a hovering observer's tetrad.
            # The inverse boost in outward source directions has a plus sign.
            c_static=dr/e
            s_static=sqrt(f)*l/(r*e)
            boosts.append([abs(c_static-(c+v)/(1+v*c)),abs(s_static-s*sqrt(f)/(1+v*c))])
            for re in (6.,10.,18.):
                for orientation in (-1.,0.,1.):
                    # Contract the past covector with a circular four-velocity.
                    omega=re**(-1.5)
                    emitter_ut=1/sqrt(1-3/re)
                    covariant=emitter_ut*(e+omega*l*orientation)
                    speed=1/sqrt(re-2); gamma=1/sqrt(1-speed**2)
                    shader=gamma*(e/sqrt(1-2/re)+speed*l/re*orientation)
                    frequency.append(abs(covariant-shader))
    cfg=replace(PRESETS["D09-S1-R3"],width=1024,height=512)
    r=OfflineRenderer(cfg,"RTX 3050")
    try:
        a,_=r.render(228.,Shot("seam",227.,229.,0.,0.))
        b,_=r.render(228.,Shot("seam",227.,229.,180.,0.))
        diff=abs(a.astype(int)-np.roll(b,512,axis=1))
        data=dict(renderer=r.renderer,boost_cos_sin_max=np.max(boosts,axis=0).tolist(),
                  emitter_contraction_max_abs=max(frequency),seam_frame_deg=[0,180],
                  whole_roll_code_percentiles=np.percentile(diff,[50,95,99,100]).tolist(),
                  seam_8_column_code_percentiles=np.percentile(diff[:,np.r_[0:4,1020:1024]],[50,95,99,100]).tolist())
    finally:
        r.close()
    (OUT/"observer.json").write_text(json.dumps(data,indent=2))


if __name__=="__main__":
    run()
