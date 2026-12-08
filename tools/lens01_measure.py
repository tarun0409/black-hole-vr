"""Finite-observer ray comparisons. Angles in CSV are radians unless named _deg."""
import csv
import json
from math import acos, atan2, cos, degrees, pi, sin, sqrt

import numpy as np
from lens01_gpu import OUT, Probe
from lens01_reference import critical_cosine, momentum, trace

STATIC = (60.,30.,14.,8.,5.,3.1,3.,2.5,2.1)
INFALL = STATIC + (2.0001,2.,1.9999,1.75,1.,.75)
FATES = ["budget","escape","capture","excluded","opaque","invalid"]


def sample_angles(r, fall):
    edge = acos(critical_cosine(r,fall))
    samples = [(a,"ordinary") for a in np.arange(.5,180,.8)*pi/180]
    samples += [(edge+sign*10.**(-p),f"edge-1e-{p}") for sign in (-1,1) for p in range(2,11)]
    samples += [(a,"axis") for a in (0,1e-7,9e-6,1.1e-5,pi-1.1e-5,pi-9e-6,pi)]
    if r < 2 and fall:
        zero = acos(-sqrt(r/2))
        samples += [(zero+delta,"zero-energy") for delta in (-1e-6,0.,1e-6)]
    return samples


def stats(data):
    x = np.asarray(list(data),float)
    return dict(zip(("p50","p95","p99","max"),map(float,np.percentile(x,[50,95,99,100])))) if len(x) else {}


def run(centered=False):
    directory = OUT/"centered" if centered else OUT
    directory.mkdir(parents=True,exist_ok=True)
    probe = Probe(centered)
    rows, shadows, disks = [],[],[]
    try:
        for falling,radii in ((False,STATIC),(True,INFALL)):
            for r in radii:
                edge = acos(critical_cosine(r,falling))
                samples = sample_angles(r,falling)
                angles = np.array([a for a,_ in samples])
                az = np.arange(len(samples))*2.399963229728653
                rays = np.stack((np.cos(angles),np.sin(angles)*np.cos(az),np.sin(angles)*np.sin(az),
                                 np.full_like(angles,1.e-4)),axis=-1)[None]
                refs = []
                for angle,tag in samples:
                    c,s = cos(angle),sin(angle) if angle!=pi else 0.
                    path = trace(r,c,s,falling)
                    refs.append((path,path.angle(),momentum(r,c,s,falling)))
                for mode,scale,limit,label in ((2,1.,0,"accepted"),(2,.5,2304,"half-step"),(2,1.,2304,"double-budget"),(1,1.,0,"fast")):
                    data,hits,aux,_,_ = probe.run(r,falling,rays,mode,scale,limit)
                    for i,((angle,tag),(path,total,mom)) in enumerate(zip(samples,refs)):
                        fate,phi,steps,drift = data[0,i]
                        gpu = FATES[int(fate)]
                        row = dict(observer="fall" if falling else "static",r=r,mode=label,set=tag,
                                   alpha_deg=degrees(angle),edge_offset_rad=angle-edge,reference=path.kind,gpu=gpu,
                                   expected_angle=total,gpu_angle=float(phi),steps=int(steps),
                                   relative_invariant_drift=float(drift),null_residual=mom[3],local_frequency=mom[4],
                                   killing_energy=mom[0],energy_error=float(aux[0,i,3])-mom[0],
                                   angular_momentum=mom[1],horizon_out=int(hits[0,i,3]),turn_reference=None,turn_gpu=None,
                                   angle_error_deg=degrees(abs(phi.item()-total)) if gpu==path.kind=="escape" else None)
                        if len(path.segments)==2:
                            row.update(turn_reference=1/path.turn,turn_gpu=float(aux[0,i,0]) or None)
                        row["sky_separation_deg"] = (abs((row["angle_error_deg"]+180)%360-180)
                                                      if row["angle_error_deg"] is not None else None)
                        row["reference_windings"] = total/(2*pi) if path.segments else None
                        row["gpu_windings"] = float(phi)/(2*pi)
                        rows.append(row)
                        # Compare all intersections, including missed hits, on a deterministic stratified subset.
                        if label!="accepted" or (i%11 and tag!="edge-1e-5") or path.kind not in ("capture","escape"):
                            continue
                        normal = probe.normal
                        plane_y = normal[0]*cos(az[i])+normal[1]*sin(az[i])
                        crossing = atan2(-normal[2],plane_y)%pi
                        expected = []
                        for order,phi_hit in enumerate(np.arange(crossing,total,pi),1):
                            radius = path.radius_at(phi_hit)
                            if radius is not None and 6 <= radius <= probe.outer:
                                expected.append((order,radius,phi_hit))
                        first = expected[0] if expected else (0,0.,0.)
                        actual = hits[0,i]
                        disks.append(dict(r=r,fall=falling,alpha_deg=degrees(angle),set=tag,azimuth=az[i],
                                          count_cpu=len(expected),count_gpu=int(aux[0,i,2]),order_cpu=first[0],
                                          order_gpu=int(actual[1]),radius_cpu=first[1],radius_gpu=float(actual[0]),
                                          second_cpu=expected[1][1] if len(expected)>1 else 0.,second_gpu=float(actual[2]),
                                          plane_angle_error=float(aux[0,i,1])-first[2] if first[0] and actual[1]==first[0] else None))
                lo,hi = edge-.005,edge+.005
                for _ in range(32):
                    m=(lo+hi)/2
                    ray=np.array([[[cos(m),sin(m),0.,0.]]])
                    if probe.run(r,falling,ray)[0][0,0,0]==1:
                        lo=m
                    else:
                        hi=m
                shadows.append(dict(r=r,fall=falling,shadow_radius_deg=180-degrees(edge),
                                    gpu_shadow_radius_deg=180-degrees((lo+hi)/2),edge_error_deg=degrees((lo+hi)/2-edge)))
    finally:
        probe.close()
    for name,data in (("rays",rows),("shadow",shadows),("disk-hits",disks)):
        with (directory/f"{name}.csv").open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=data[0]);writer.writeheader();writer.writerows(data)
    summary = {}
    for mode in ("accepted","half-step","double-budget","fast"):
        for group in ("ordinary","edge-1e-2","edge-1e-4","edge-1e-6","edge-1e-8","edge-1e-10","axis","zero-energy"):
            subset=[x for x in rows if x["mode"]==mode and x["set"]==group]
            compare=[x for x in subset if x["reference"]!="critical"]
            summary[f"{mode}/{group}"]=dict(n=len(subset),disagreements=sum(x["gpu"]!=x["reference"] for x in compare),
                    unresolved=sum(x["gpu"]=="budget" for x in subset),escape_error_deg=stats(x["angle_error_deg"] for x in subset if x["angle_error_deg"] is not None),
                    steps=stats(x["steps"] for x in subset),relative_drift=stats(x["relative_invariant_drift"] for x in subset))
    summary["shadow_abs_deg"]=stats(abs(x["edge_error_deg"]) for x in shadows)
    summary["disk"] = dict(n=len(disks),count_disagreements=sum(x["count_cpu"]!=x["count_gpu"] for x in disks),
                           first_order_disagreements=sum(x["order_cpu"]!=x["order_gpu"] for x in disks),
                           first_radius_abs_rg=stats(abs(x["radius_cpu"]-x["radius_gpu"]) for x in disks if x["order_cpu"] and x["order_gpu"]==x["order_cpu"]),
                           repeat_radius_abs_rg=stats(abs(x["second_cpu"]-x["second_gpu"]) for x in disks if x["second_cpu"] and x["second_gpu"]))
    (directory/"ray-summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False))


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--centered",action="store_true")
    run(parser.parse_args().centered)
