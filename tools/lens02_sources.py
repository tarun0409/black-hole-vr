"""Known extended sources, rotated shadow-edge boxes and narrow-ring coverage on native 8K rays."""
import csv
import json
from math import pi

import numpy as np
from lens02_gpu import Context, OUT
from lens02_patches import PITCH, geometry
from lens02_reference import lens_map


def extended(gpu, m, kind, n):
    # A meridional pixel row at fixed source azimuth. The two transverse
    # sub-rays also sample the azimuth. Return means of the red channel.
    centers = m.edge + PITCH * np.array([-10.3, -2.2, -.61, -.33, -.02, .23, .57])
    offset = ((np.arange(n) + .5) / n - .5) * PITCH
    a = (centers[:, None, None] + offset[None, :, None]) + np.zeros((1, 1, n))
    az = .7 + offset[None, None, :] / np.sin(centers[:, None, None]) + np.zeros_like(a)
    d, ea, ep = geometry(a.reshape(-1,n), az.reshape(-1,n))
    result = {}
    for mode in ("off", "point"):
        light, *_ = gpu.trace(m.r, True, d, ea*PITCH/n, ep*PITCH/n, mode=mode, sky=kind, no_disk=True, geometry_only=True)
        result[mode] = light[...,0].reshape(len(centers),n,n).mean((1,2)).tolist()
    # Independent measure: integrate in log(distance to critical angle);
    # d alpha = |delta| d log(delta). The azimuth average is analytic.
    for pieces in (512,2048):
        values = []
        for center in centers:
            near = max(1e-10, m.edge-center-PITCH/2)
            far = m.edge-center+PITCH/2
            if far <= near:
                values.append(0.)
                continue
            edges = np.linspace(np.log(near),np.log(far),pieces+1)
            nodes, weights = np.polynomial.legendre.leggauss(8)
            x = (edges[1:]+edges[:-1])[:,None]/2 + nodes*(edges[1]-edges[0])/2
            delta = np.exp(x)
            phi = m(m.edge-delta)
            z = np.cos(phi)
            if kind=="gradient":
                half_az=PITCH/(2*np.sin(center))
                radiance=.5+.4*np.sin(phi)*np.cos(.7)*np.sinc(half_az/pi)
            elif kind=="wave":
                radiance=.5+.45*np.cos(40*z)
            else:
                radiance=np.exp(-.5*((z-.2)/.006)**2)
            values.append(float(np.sum(radiance*delta*weights)*(edges[1]-edges[0])/(2*PITCH)))
        result[f"quadrature_{pieces}"]=values
    return result


def oblique(gpu,m):
    # GPU finite, rotated tangent-plane footprints. Compare against the exact
    # area of the clipped parallelogram to first order in its angular extent.
    angle=.57
    offsets=np.linspace(-.76,.76,33)
    alpha=m.edge+offsets[:,None]*PITCH
    d,ea,ep=geometry(alpha,np.full_like(alpha,.7))
    dx=PITCH*(np.cos(angle)*ea+np.sin(angle)*ep)
    dy=PITCH*(-np.sin(angle)*ea+np.cos(angle)*ep)
    light,*_=gpu.trace(m.r,True,d,dx,dy,mode="point",sky="uniform",geometry_only=True,no_disk=True)
    a,b=np.cos(angle),np.sin(angle)
    s=-offsets+(a+b)/2
    pos=lambda x: np.maximum(x,0)**2
    expected=(pos(s)-pos(s-a)-pos(s-b)+pos(s-a-b))/(2*a*b)
    return dict(offset_px=offsets.tolist(),analytic=expected.tolist(),gpu=light[:,0,0].tolist(),
                max_abs=float(np.max(abs(light[:,0,0]-expected))))


def rings(gpu):
    path=OUT.parent/"01/ring-positions.csv"
    with path.open(newline="") as f:
        saved=list(csv.DictReader(f))
    rows=[]
    for order in (1,2,3,4):
        group=[x for x in saved if float(x["r"])==14 and x["fall"]=="True" and float(x["azimuth"])==.7 and int(x["order"])==order]
        if len(group)!=3:
            raise ValueError("Missing ring endpoints from LENS-01/01")
        lo,hi=np.radians(sorted(float(x["cpu_launch_deg"]) for x in group if float(x["ring_rg"])!=10))
        centres=(lo+hi)/2+PITCH*np.arange(-6.25,6.26,.25)
        exact=np.maximum(0,np.minimum(centres+PITCH/2,hi)-np.maximum(centres-PITCH/2,lo))/PITCH
        results={}
        for n in (2,8,32,128):
            alpha=centres[:,None]+PITCH*((np.arange(n)+.5)/n-.5)
            d,ea,ep=geometry(alpha,np.full_like(alpha,.7))
            gpu.trace(14.,True,d,ea*PITCH/n,ep*PITCH/n,mode="off")
            rad,phi,_,hit=np.moveaxis(gpu.last_hit,-1,0)
            coverage=np.mean((hit>0)&(np.floor(phi/pi)+1==order)&(rad>=9.85)&(rad<=10.15),axis=1)
            results[str(n)]=float(np.max(abs(coverage-exact)))
        rows.append(dict(order=order,width_8k_pixels=(hi-lo)/PITCH,coverage_max_abs=results))
    return rows


if __name__=="__main__":
    gpu=Context()
    try:
        m=lens_map(3.1,True)
        data=dict(renderer=gpu.renderer,oblique=oblique(gpu,m),rings=rings(gpu),
                  extended={kind:extended(gpu,m,kind,2) for kind in ("gradient","wave","ribbon")})
        (OUT/"source-controls.json").write_text(json.dumps(data,indent=2,allow_nan=False))
    finally:
        gpu.close()
