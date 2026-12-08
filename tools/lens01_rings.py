"""Measure image locations and radial image widths of a known annulus along meridians."""
import csv
from math import acos,atan2,cos,degrees,pi,sin

import numpy as np
from lens01_gpu import OUT,Probe
from lens01_precision import series
from lens01_reference import critical_cosine,trace


def rays(a,az):
    a=np.atleast_1d(a)
    return np.stack((np.cos(a),np.sin(a)*cos(az),np.sin(a)*sin(az),np.zeros_like(a)),axis=-1)[None]


def run():
    p=Probe()
    rows=[]
    try:
        for r,fall in ((14.,True),(3.1,True),(2.,True),(.75,True),(3.1,False)):
            edge=acos(critical_cosine(r,fall))
            for az in (.7,3.7):
                theta=atan2(-p.normal[2],p.normal[0]*cos(az)+p.normal[1]*sin(az))%pi
                # Independent brackets on each side of the separatrix plus ordinary sky.
                offsets=np.geomspace(1e-7,.5,220)
                angles=np.unique(np.clip(np.r_[np.linspace(.01,pi-.01,260),edge-offsets,edge+offsets],.00001,pi-.00001))
                for order in (1,2,3,4):
                    target_phi=theta+(order-1)*pi
                    radius=p.run(r,fall,rays(angles,az),order=order)[2][0,:,0]
                    def cpu(a):
                        path=trace(r,cos(a),sin(a),fall)
                        return path.radius_at(target_phi) or 0
                    def gpu(a):
                        return float(p.run(r,fall,rays(a,az),order=order)[2][0,0,0])
                    for target in (9.85,10.,10.15):
                        brackets=np.flatnonzero((radius[:-1]-target)*(radius[1:]-target)<=0)
                        for i in brackets:
                            if min(radius[i:i+2])<6 or max(radius[i:i+2])>18:
                                continue
                            a,b=angles[i:i+2]
                            lhs,rhs=cpu(a),cpu(b)
                            if (lhs-target)*(rhs-target)>0 or min(lhs,rhs)<=0:
                                continue
                            def solve(fn):
                                lo,hi=a,b
                                sign=fn(lo)>target
                                for _ in range(27):
                                    mid=(lo+hi)/2
                                    if (fn(mid)>target)==sign: lo=mid
                                    else: hi=mid
                                return (lo+hi)/2
                            ra,ga=solve(cpu),solve(gpu)
                            _,hit,aux,seg,_=p.run(r,fall,rays(ra,az),order=order)
                            u,up,h,f=map(float,seg[0,0])
                            local_u,_=series(u,up,h*f)
                            rows.append(dict(r=r,fall=fall,azimuth=az,order=order,ring_rg=target,
                                             cpu_launch_deg=degrees(ra),gpu_launch_deg=degrees(ga),
                                             displacement_deg=degrees(ga-ra),gpu_radius_at_cpu_ray=float(aux[0,0,0]),
                                             local_interpolation_error_rg=float(aux[0,0,0])-1/local_u,
                                             first_emitting_order=int(hit[0,0,1])))
    finally:
        p.close()
    with (OUT/"ring-positions.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0]);writer.writeheader();writer.writerows(rows)


if __name__=="__main__":
    run()
