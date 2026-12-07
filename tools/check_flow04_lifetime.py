"""Independent sparse analytic check of F over five minutes of preview time."""

import json
import random

import numpy as np

from flow04_stats import OUT, RADII, SEEDS, noise


def rotate(x,y,a):
    return np.cos(a)*x-np.sin(a)*y,np.sin(a)*x+np.cos(a)*y


def tracer(x,y,key):
    x,y,z=x/6+key[0],y/6+key[1],key[2]
    c=noise(2.7*x,2.7*y,2.7*z)
    warp=noise(3.2*x+4.1,3.2*y+4.1,3.2*z+4.1)
    x,y=x+0.23*c,y+0.23*warp
    return np.clip(0.5+0.88*(c-0.5)+0.67*(noise(10*x,10*y,10*z)-0.5)
                   +0.30*(noise(29*x,29*y,29*z)-0.5),0.02,0.98)


def finite(x,y,r,t,key,lifetime):
    w=1.4*(6/r)**1.5
    radial=np.log(r/6)/0.24
    band=np.floor(radial)
    def weights(age):
        phi=np.pi/2*age**2*(3-2*age)
        return np.cos(phi),np.sin(phi)
    def packet(b):
        wc=1.4*np.minimum(1,np.exp(-1.5*0.24*b))
        cadence=np.pi*lifetime/wc
        lx,ly=rotate(x/r,y/r,-wc*t)
        phase=t/cadence+1.8*noise(2.7*lx+key[0],2.7*ly+key[1],b+key[2])+0.63*b
        k=np.floor(phase)
        age=phase-k
        def sample(age,epoch):
            qx,qy=rotate(x,y,-wc*t-(w-wc)*age*cadence)
            return tracer(qx+17*np.sin(2.37*epoch+b),qy+17*np.sin(1.73*b-0.81*epoch),key)-0.5
        left,right=weights(age)
        return left*sample(age+1,k-1)+right*sample(age,k)
    left,right=weights(radial-band)
    return np.clip(0.5+left*packet(band)+right*packet(band+1),0.005,0.995)


def main():
    rows=[]
    for seed in SEEDS:
        rng=random.Random(seed)
        key=[rng.uniform(-30,30) for _ in range(3)]
        for radius in RADII:
            r=radius+np.linspace(-0.6,0.6,28)[:,None]
            theta=np.arange(256)[None,:]*(2*np.pi/256)
            x,y=r*np.cos(theta),r*np.sin(theta)
            for t in (0,3,12,30,60,120,180,240,300):
                w=1.4*(6/r)**1.5
                fields={"B":tracer(*rotate(x,y,-w*t),key)}
                fields.update({name:finite(x,y,r,t,key,life) for name,life in (("F-short",0.32),("F",0.64))})
                for case,a in fields.items():
                    # Fixed fine radial displacement isolates shear independently
                    # of the coarse spacing used to cover the measurement annulus.
                    shift=0.012
                    rr=r+shift
                    xx,yy=rr*np.cos(theta),rr*np.sin(theta)
                    if case=="B":
                        nearby=tracer(*rotate(xx,yy,-1.4*(6/rr)**1.5*t),key)
                    else:
                        nearby=finite(xx,yy,rr,t,key,0.32 if case=="F-short" else 0.64)
                    rows.append(dict(case=case,radius=radius,seed=seed,t=t,mean=a.mean(),sd=a.std(),
                                     radial_delta_0012=float(np.abs(nearby-a).mean())))
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/"five-minute-analytic.json").write_text(json.dumps(rows,indent=1),encoding="utf-8")


if __name__=="__main__":
    main()
