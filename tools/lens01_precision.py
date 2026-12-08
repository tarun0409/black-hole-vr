"""Separate roundoff in launch from angular integration; cross-check quadrature with a Taylor ODE.
All precision variants here are CPU diagnostics; actual GPU measurements live in rays.csv.
"""
import csv
from math import acos, cos, degrees, pi, sin, sqrt

import numpy as np
from lens01_gpu import OUT
from lens01_reference import critical_cosine, momentum, trace


def series(u,p,h):
    # Coefficients of u(phi+x); general convolution from u''=3u^2-u.
    a = [u,p]
    for n in range(11):
        a.append((3*sum(a[k]*a[n-k] for k in range(n+1))-a[n])/((n+1)*(n+2)))
    v,dp = a[-1],0.
    for coeff in reversed(a[:-1]):
        dp = dp*h + v
        v = v*h + coeff
    return v,dp


def endpoint(u,p,step,method):
    angle=0.
    for _ in range(5000):
        h=min(step,.05/max(abs(p),.05))
        if method=="Taylor":
            v,q=series(u,p,h)
        else:
            a=u*(3*u-1)
            b=(u+h*p/2)*(3*(u+h*p/2)-1)
            mid=u+h*(p+h*a/2)/2
            c=mid*(3*mid-1)
            end=u+h*(p+h*b/2)
            d=end*(3*end-1)
            v=u+h*(p+h*(a+b+c)/6)
            q=p+h*(a+2*b+2*c+d)/6
        if v<=0:
            frac=u/(u-v)
            if method=="Taylor":
                for _ in range(3):
                    vv,qq=series(u,p,frac*h)
                    frac-=vv/(qq*h)
            return "escape",angle+h*frac
        if v>=.5 and q>=0:
            return "capture",angle+h
        u,p=v,q
        angle+=h
    return "budget",angle


def run():
    rows=[]
    for r,fall in ((60,False),(3.,False),(2.1,False),(14,True),(3.,True),(2.,True),(.75,True)):
        edge=acos(critical_cosine(r,fall))
        for offset in (-.1,-.001,-1e-5,-1e-7,-1e-9,.001,1e-7):
            c,s=cos(edge+offset),sin(edge+offset)
            _,L,dr,_,_=momentum(r,c,s,fall)
            path=trace(r,c,s,fall)
            angle=path.angle()
            for method,step,rounded in (("Taylor",.08,False),("Taylor",.04,False),
                                        ("RK4",.025,False),("RK4",.0125,False),("RK4",.025,True)):
                u,p=1/r,-dr/L
                if rounded:
                    u,p=float(np.float32(u)),float(np.float32(p))
                fate,phi=endpoint(u,p,step,method)
                rows.append(dict(r=r,fall=fall,offset=offset,method=method,step=step,rounded_state=rounded,
                                 cpu=path.kind,integrated=fate,reference_phi=angle,integrated_phi=phi,
                                 escape_error_deg=degrees(abs(phi-angle)) if path.kind==fate=="escape" else None))
    with (OUT/"precision.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)


if __name__=="__main__":
    run()
