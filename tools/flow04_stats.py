"""Intrinsic annular statistics and an independent numerical evaluation of tracer B."""

import argparse
import json
from pathlib import Path
import random

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "renders/refinements/DISK-01/04"
TIMES = (0, 3, 12, 30, 60)
SEEDS = (42, 137, 917)
RADII = (7.5, 12.0, 16.5)
# Geometry shared with the GLSL field: inner and outer radius in r_g, the full
# width of the square texture in r_g, and F's renewal band width in ln r.
INNER, OUTER = 6.0, 18.0
EXTENT = 2.08 * OUTER
BAND = 0.24


def omega(r):
    """Angular speed in radians per simulation second, matching the shader."""
    return 1.4 * (INNER / np.maximum(r, INNER))**1.5


def bilinear(raw, x, y):
    """Sample raw[row, column] at continuous pixel coordinates (column x, row y)."""
    n = raw.shape[0]
    x, y = np.clip(x, 0, n-1.001), np.clip(y, 0, n-1.001)
    i, j = x.astype(int), y.astype(int)
    u, v = x-i, y-j
    return ((1-v)*((1-u)*raw[j, i]+u*raw[j, i+1])
            + v*((1-u)*raw[j+1, i]+u*raw[j+1, i+1]))


def disk_to_pixels(r, theta, n):
    """Disk-plane polar position to pixel coordinates of an OpenGL (bottom-up) readback."""
    return (0.5+r*np.cos(theta)/EXTENT)*n-0.5, (0.5+r*np.sin(theta)/EXTENT)*n-0.5


def ring_sample(raw, radius, count):
    theta = np.arange(count)*(2*np.pi/count)
    return bilinear(raw, *disk_to_pixels(radius, theta, raw.shape[0]))


def _wrap(angle):
    return (angle+np.pi) % (2*np.pi) - np.pi


def pattern_speed(tracks, dt):
    """Angular speed of the dominant pattern on each ring.

    tracks has shape (time, ring, angle). The cross-correlation between
    consecutive samples is accumulated over time before locating its peak, which
    gives one robust shift per ring. Returns radians per unit time per ring."""
    count = tracks.shape[2]
    a = np.fft.rfft(tracks - tracks.mean(axis=2, keepdims=True), axis=2)
    cross = np.fft.irfft((a[1:]*np.conj(a[:-1])).sum(axis=0), n=count, axis=1)
    speeds = []
    for c in cross:
        m = int(np.argmax(c))
        left, mid, right = c[m-1], c[m], c[(m+1) % count]
        denominator = left - 2*mid + right
        offset = 0.5*(left-right)/denominator if denominator else 0.0
        speeds.append(float(_wrap((m+offset)*2*np.pi/count)/dt))
    return speeds


def shift_rings(rings, angle):
    """Rotate periodic samples by angle radians in the positive direction (Fourier shift)."""
    count = rings.shape[-1]
    k = np.arange(count//2+1)
    # b(theta) = a(theta - angle) multiplies mode k by exp(-i k angle).
    phase = np.exp(-1j*np.multiply.outer(np.asarray(angle, dtype=float), k))
    return np.fft.irfft(np.fft.rfft(rings, axis=-1)*phase, n=count, axis=-1)


def comoving_correlation(track, speed, lags, dt=1.0, start=0):
    """Mean correlation between a ring and its earlier state advanced at `speed`.

    track has shape (time, angle) and is sampled every dt. For each lag the ring
    at time t is rotated by speed*lag and correlated with the ring at t+lag, for
    every t >= start. A pattern that only moves at `speed` keeps correlation 1."""
    track = track - track.mean(axis=1, keepdims=True)
    result = []
    for lag in lags:
        steps = int(round(lag/dt))
        first = int(np.ceil(start/dt))
        if first + steps >= len(track):
            result.append(None)
            continue
        predicted = shift_rings(track[first:len(track)-steps], speed*steps*dt)
        later = track[first+steps:]
        num = (predicted*later).sum(axis=1)
        den = np.sqrt((predicted**2).sum(axis=1)*(later**2).sum(axis=1))
        valid = den > 0
        result.append(float((num[valid]/den[valid]).mean()) if valid.any() else None)
    return result


def e_folding(lags, values):
    """First lag where the correlation falls to 1/e, linearly interpolated."""
    previous = (0.0, 1.0)
    for lag, value in zip(lags, values, strict=True):
        if value is None:
            return None
        if value <= 1/np.e:
            (l0, v0) = previous
            return float(l0 + (v0-1/np.e)*(lag-l0)/(v0-value))
        previous = (lag, value)
    return None


def band_profile(raw, step=0.01, angles=1024):
    """Fine radial profiles of ring mean, variance and angular/radial gradient energy."""
    r = np.arange(6.3, 17.5, step)
    theta = np.arange(angles)*(2*np.pi/angles)
    x, y = disk_to_pixels(r[:, None], theta[None, :], raw.shape[0])
    a = bilinear(raw, x, y)
    angular = ((np.roll(a, -1, axis=1)-a)**2).mean(axis=1) / (2*np.pi*r/angles)**2
    radial = np.empty_like(r)
    radial[:-1] = ((a[1:]-a[:-1])**2).mean(axis=1)/step**2
    radial[-1] = radial[-2]
    return {"r": r, "mean": a.mean(axis=1), "variance": a.var(axis=1),
            "angular_gradient": angular, "radial_gradient": radial}


def fold_band(r, profile, bins=12, band=BAND):
    """Fold a radial profile on F's renewal period in ln r.

    Each value is divided by its own mean over one full period centred on it, which
    removes slow radial trends but keeps any modulation locked to the bands. Returns
    the binned relative profile and its peak-to-peak amplitude."""
    lr = np.log(r/INNER)
    cumulative = np.concatenate([[0], np.cumsum(0.5*(profile[1:]+profile[:-1])*np.diff(lr))])
    def integral(x):
        return np.interp(x, lr, cumulative)
    usable = (lr-band/2 >= lr[0]) & (lr+band/2 <= lr[-1])
    trend = (integral(lr+band/2)-integral(lr-band/2))/band
    relative = profile[usable]/trend[usable]
    phase = (lr[usable]/band) % 1
    index = np.minimum((phase*bins).astype(int), bins-1)
    folded = np.bincount(index, relative, bins)/np.maximum(np.bincount(index, minlength=bins), 1)
    return folded.tolist(), float(folded.max()-folded.min())


def prediction_errors(frames, extent_px_per_rg, dt, speeds):
    """Mean absolute error predicting each frame from the previous one.

    frames: (count, side, side) top-down images. speeds maps a label to an angular
    speed that is either a scalar or a function of radius. Matches iteration 03."""
    count, height, width = frames.shape
    py, px = np.indices((height, width))
    center = (width-1)/2
    x, y = (px-center)/extent_px_per_rg, (center-py)/extent_px_per_rg
    radius = np.hypot(x, y)
    mask = (radius > INNER+0.3) & (radius < OUTER-0.5)
    x, y, radius = x[mask], y[mask], radius[mask]
    errors = {}
    for label, speed in speeds.items():
        angle = -(speed(radius) if callable(speed) else speed)*dt
        u = center + extent_px_per_rg*(x*np.cos(angle)-y*np.sin(angle))
        v = center - extent_px_per_rg*(y*np.cos(angle)+x*np.sin(angle))
        i, j = u.astype(int), v.astype(int)
        s, t = u-i, v-j
        before = frames[:-1]
        predicted = ((1-t)*((1-s)*before[:, j, i]+s*before[:, j, i+1])
                     + t*((1-s)*before[:, j+1, i]+s*before[:, j+1, i+1]))
        errors[label] = float(np.abs(predicted-frames[1:][:, mask]).mean())
    return errors


def annulus(radius):
    radii = radius + np.linspace(-0.7, 0.7, 256)
    angles = np.arange(1024) * (2*np.pi/1024)
    return radii[:, None], angles[None, :]


def crossing(correlation, step):
    hits = np.flatnonzero(correlation <= 1/np.e)
    if not hits.size:
        return None
    i = hits[0]
    a, b = correlation[i-1:i+1]
    return float(step * (i-1 + (a - 1/np.e)/(a-b)))


def diagnostics(a, radius):
    a = a.astype(float)
    dr, ds = 1.4/(len(a)-1), 2*np.pi*radius/a.shape[1]
    fluct = a - a.mean(axis=1, keepdims=True)
    angular_power = (abs(np.fft.rfft(fluct, axis=1))**2).mean(axis=0)
    ac = np.fft.irfft(angular_power)
    # Pad to avoid treating the two radial edges as adjacent. Correct pair counts.
    rad_fft = np.fft.rfft(fluct, n=2*len(a), axis=0)
    rc = np.fft.irfft((abs(rad_fft)**2).mean(axis=1))[:len(a)] / np.arange(len(a),0,-1)
    lr = crossing(rc[:len(rc)//2]/max(rc[0],1e-20), dr)
    la = crossing(ac[:len(ac)//2]/max(ac[0],1e-20), ds)
    radial_power = (abs(np.fft.rfft(fluct*np.hanning(len(a))[:,None], axis=0))**2).mean(axis=1)
    da = (np.roll(a,-1,axis=1)-np.roll(a,1,axis=1))/(2*ds)
    gr = np.gradient(a,dr,axis=0)
    # Chord lengths above a ring's mean. Exclude runs cut by radial patch edges.
    bright = fluct > 0
    widths = []
    for col in bright[:,::8].T:
        edges = np.flatnonzero(col[1:] != col[:-1])+1
        widths.extend(np.diff(edges)[col[edges[:-1]]]*dr)
    quantiles = np.percentile(widths, [10,50,90]).tolist() if widths else []
    return {
        "radius":radius, "mean":a.mean(), "variance":a.var(), "radial_e_length_rg":lr,
        "azimuthal_e_length_rg":la, "axis_length_ratio":la/lr if lr and la else None,
        "bright_radial_chords_rg_p10_p50_p90":quantiles,
        "radial_to_angular_gradient_rms":np.sqrt(np.mean(gr**2)/max(np.mean(da**2),1e-20)),
        "angular_mode_power_fraction":(angular_power/max(angular_power.sum(),1e-20)).tolist(),
        "radial_power_fraction":(radial_power/max(radial_power.sum(),1e-20)).tolist(),
        "radial_top_quarter_frequency_power":radial_power[3*len(radial_power)//4:].sum()/max(radial_power.sum(),1e-20),
    }


def mixhash(v):
    v = np.asarray(v,dtype=np.uint32)
    v = (v ^ (v >> 16))*np.uint32(0x7feb352d)
    v = (v ^ (v >> 15))*np.uint32(0x846ca68b)
    return v ^ (v >> 16)


def noise(x,y,z):
    x,y,z = np.broadcast_arrays(x,y,z)
    coords = [np.floor(c).astype(np.int32).astype(np.uint32) for c in (x,y,z)]
    fx,fy,fz = [s*s*(3-2*s) for s in (v-np.floor(v) for v in (x,y,z))]
    def layer(k):
        lanes = []
        for j in (0,1):
            key = mixhash(coords[1]+np.uint32(0x9e3779b9+j)) ^ mixhash(coords[2]+np.uint32(0x85ebca6b+k))
            pair = [(mixhash(mixhash(coords[0]+np.uint32(i)) ^ key)>>8).astype(float)/16777216 for i in (0,1)]
            lanes.append(pair[0]+fx*(pair[1]-pair[0]))
        return lanes[0]+fy*(lanes[1]-lanes[0])
    n = layer(0)
    return n+fz*(layer(1)-n)


def tracer_b(radius, time, seed):
    r,theta = annulus(radius)
    rng = random.Random(seed)
    kx,ky,kz = [rng.uniform(-30,30) for _ in range(3)]
    angle = theta - 1.4*(6/r)**1.5*time
    x,y = r/6*np.cos(angle)+kx, r/6*np.sin(angle)+ky
    c = noise(x*2.7,y*2.7,kz*2.7)
    v = noise(x*3.2+4.1,y*3.2+4.1,kz*3.2+4.1)
    x,y = x+0.23*c,y+0.23*v
    return np.clip(0.5+0.88*(c-0.5)+0.67*(noise(x*10,y*10,kz*10)-0.5)
                   +0.30*(noise(x*29,y*29,kz*29)-0.5),0.02,0.98)


def polar_sample(raw, radius):
    r,th = annulus(radius)
    n = raw.shape[0]
    # OpenGL readback is bottom-up.
    x,y = (0.5+r*np.cos(th)/37.44)*n-0.5, (0.5+r*np.sin(th)/37.44)*n-0.5
    i,j = x.astype(int), y.astype(int)
    u,v = x-i,y-j
    return (1-v)*((1-u)*raw[j,i]+u*raw[j,i+1])+v*((1-u)*raw[j+1,i]+u*raw[j+1,i+1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=OUT/"B-continuum.json")
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    rows = []
    for seed in SEEDS:
        for time in TIMES:
            for radius in RADII:
                row = diagnostics(tracer_b(radius,time,seed),radius)
                rows.append(dict(seed=seed,time=time,orbits=time*1.4*(6/radius)**1.5/(2*np.pi),**row))
    args.out.write_text(json.dumps(rows,allow_nan=False),encoding="utf-8")
