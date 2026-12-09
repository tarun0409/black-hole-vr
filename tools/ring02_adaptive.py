"""RING-01/02 experiment R1: adaptive observer-plane integration of single pixels, as an independent check.

Integrates the same thin-ray radiance as tools/ring02_reference.py (closed-form geometry, the renderer's
compositing, GPU-evaluated emission) over the pixel square by recursive subdivision, without the line
breakpoints of R2/R3. Each cell is integrated with a 3 x 3 Gauss-Legendre product rule; the embedded 2 x 3 and
3 x 2 rules estimate the error along x (alpha) and y (psi) separately, and a cell whose estimate exceeds its
share of the tolerance is split along the worse axis (anisotropic subdivision), or both. Two variants:
  variance   the error estimate alone decides (ordinary adaptive cubature);
  events     in addition a cell is split whenever geometry says something changes inside it: the escape /
             capture boundary alpha = alpha_c lies in it, or for some crossing k the disk-radius state at its
             corners differs (inside the inner edge, opaque annulus, outer ramp, beyond the disk, or no crossing),
             which catches an emitting interval even when every node misses it (an image narrower than the cell).
Run from the project venv: python tools/ring02_adaptive.py <state> <patch> <source> <freq> i,j [i,j ...]
"""
import json
import sys
import time

import numpy as np

import ring02_reference as rr
from ring02_patchref import OUT as REFS, end_state, patch_definition

G3x, G3w = np.polynomial.legendre.leggauss(3)
G2x, G2w = np.polynomial.legendre.leggauss(2)


def radiance(ref, emission, state, source, x, y, freq, sky, chunk=150000):
    """Thin-ray radiance (n, 3) at patch points: every crossing and the sky from one geometry evaluation
    (in chunks of bounded memory)."""
    if x.size > chunk:
        parts = [radiance(ref, emission, state, source, x[i:i + chunk], y[i:i + chunk], freq, sky, chunk)
                 for i in range(0, x.size, chunk)]
        return tuple(np.concatenate([p[k] for p in parts]) for k in range(3))
    a, p = ref.patch.angles(x, y)
    o, phis, r = ref.geometry(a, p)
    n, K = r.shape
    c = rr.coverage(r)
    t = np.ones(n)
    stopped = np.zeros(n, bool)
    w = np.zeros((n, K))
    for j in range(K):
        w[:, j] = np.where(stopped, 0.0, t) * c[:, j]
        hit = (c[:, j] > 0) & ~stopped
        t = np.where(hit, t * (1.0 - c[:, j]), t)
        stopped |= hit & (t < 0.001)
    light = np.zeros((n, 3))
    ii, jj = np.nonzero(w > 0)
    if ii.size:
        ph, rk, ps = phis[ii, jj], r[ii, jj], p[ii]
        tangent = np.stack((np.cos(ps), np.sin(ps), np.zeros_like(ps)), -1)
        radial = np.array([0.0, 0.0, 1.0])
        outward = np.cos(ph)[:, None] * radial + np.sin(ph)[:, None] * tangent
        point = rk[:, None] * outward
        ex, ey = ref.axes
        e = emission(state, source, np.stack((point @ ex, point @ ey), -1), rk)
        if freq:
            ray_tangent = np.cos(ph)[:, None] * tangent - np.sin(ph)[:, None] * radial
            vel = np.cross(ref.normal, outward)
            vel /= np.linalg.norm(vel, axis=-1, keepdims=True)
            speed = 1.0 / np.sqrt(rk - 2.0)
            gamma = 1.0 / np.sqrt(1.0 - speed * speed)
            ef = gamma * (o.energy[ii] / np.sqrt(1.0 - 2.0 / rk) + speed * o.angular[ii] / rk * (ray_tangent * vel).sum(-1))
            e = rr.shifted(e, 1.0 / np.maximum(ef, 1e-6))
        np.add.at(light, ii, w[ii, jj][:, None] * e)
    if sky:
        s = np.full((n, 3), float(sky))
        if freq:
            s = rr.shifted(s, 1.0 / o.energy)
        light += (np.where(stopped | (o.kind != 0), 0.0, t))[:, None] * s
    return light, r, o.kind


def signature(r, kind):
    """Per-crossing disk state at a point: 0 inside 6, 1 opaque, 2 ramp, 3 beyond 18 or escaped, 4 captured/none."""
    s = np.where(r < rr.R_IN, 0, np.where(r <= rr.RAMP, 1, np.where(r < rr.R_OUT, 2, 3)))
    s = np.where(np.isinf(r), 3, s)
    return np.concatenate([s, kind[:, None]], 1)


def integrate(ref, emission, state, source, i, j, freq=False, sky=0.0, tol=1e-4, events=True, max_cells=400000,
              initial=1):
    half = ref.patch.pixels / 2
    x0, y0 = i - half, j - half
    cells = [(x0 + a / initial, y0 + b / initial, 1.0 / initial, 1.0 / initial) for a in range(initial) for b in range(initial)]
    total = np.zeros(3)
    scale = None
    evaluations, accepted, forced = 0, 0, 0
    lum = lambda v: v @ rr.LUMA
    while cells:
        if len(cells) > max_cells:
            raise RuntimeError("cell budget exceeded")
        xs, ys, hx, hy = (np.array(v) for v in zip(*cells))
        # 3 x 3 nodes per cell plus the 2 x 3 / 3 x 2 embedded rules (x nodes of G2 at the same y nodes etc.)
        gx3 = xs[:, None] + 0.5 * hx[:, None] * (G3x + 1)
        gy3 = ys[:, None] + 0.5 * hy[:, None] * (G3x + 1)
        gx2 = xs[:, None] + 0.5 * hx[:, None] * (G2x + 1)
        gy2 = ys[:, None] + 0.5 * hy[:, None] * (G2x + 1)
        pts = [(gx3[:, :, None], gy3[:, None, :]), (gx2[:, :, None], gy3[:, None, :]), (gx3[:, :, None], gy2[:, None, :])]
        vals = []
        for px, py in pts:
            px, py = np.broadcast_arrays(px, py)
            light, _, _ = radiance(ref, emission, state, source, px.ravel(), py.ravel(), freq, sky)
            vals.append(light.reshape(px.shape + (3,)))
            evaluations += px.size
        area = (hx * hy)[:, None]
        q33 = np.einsum("cabk,a,b->ck", vals[0], G3w, G3w) * area / 4
        q23 = np.einsum("cabk,a,b->ck", vals[1], G2w, G3w) * area / 4
        q32 = np.einsum("cabk,a,b->ck", vals[2], G3w, G2w) * area / 4
        if scale is None:
            scale = max(abs(lum(q33.sum(0))), 1e-12)
        ex, ey = np.abs(lum(q33 - q23)), np.abs(lum(q33 - q32))
        share = tol * scale * (hx * hy)
        split_x = ex > share
        split_y = ey > share
        if events:
            # Corner signatures and the critical point: geometric evidence of an event inside the cell.
            cx = np.stack((xs, xs + hx, xs, xs + hx), 1)
            cy = np.stack((ys, ys, ys + hy, ys + hy), 1)
            _, rc, kc = radiance(ref, emission, state, source, cx.ravel(), cy.ravel(), False, 0.0)
            sig = signature(rc, kc).reshape(len(cells), 4, -1)
            changes = (sig != sig[:, :1]).any(axis=(1, 2))
            xc = ref.critical_x(ys + 0.5 * hy)
            contains_c = np.isfinite(xc) & (xc > xs) & (xc < xs + hx)
            event = (changes | contains_c) & (hx > 1e-11) & (hx * hy >= 1e-9)   # bounded like the error splits
            forced += int((event & ~(split_x | split_y)).sum())
            split_x |= event
        # A cell of area below 1e-9 pixel contributes at most 1e-9 of the brightest radiance: accepted (near the
        # critical point every crossing's image keeps the error estimate comparable to the cell's own value).
        tiny = (hx < 1e-12) | (hx * hy < 1e-9)
        split_x &= ~tiny
        split_y &= (hy > 1e-3) & ~tiny
        done = ~(split_x | split_y)
        total += q33[done].sum(0)
        accepted += int(done.sum())
        nxt = []
        for c, (sx, sy) in enumerate(zip(split_x, split_y)):
            if done[c]:
                continue
            x, y, w, h = cells[c]
            xs_ = (x, x + w / 2) if sx else (x,)
            ys_ = (y, y + h / 2) if sy else (y,)
            for a in xs_:
                for b in ys_:
                    nxt.append((a, b, w / 2 if sx else w, h / 2 if sy else h))
        cells = nxt
    return total, dict(evaluations=evaluations, cells=accepted, event_splits=forced)


def main(name, label, source, freq, pixels):
    from lens02_frames import states
    from lens03_disk import DiskScene
    from ring02_emission import Emission
    out = REFS.parent / "adaptive"
    out.mkdir(parents=True, exist_ok=True)
    defn = patch_definition(name, label)
    scene = DiskScene()
    emission = Emission(scene)
    results = {}
    try:
        state = end_state() if name == "end" else scene.renderer.state(states()[name])
        ref = rr.Reference(state["observer_radius"], rr.Patch(defn["alpha"], defn["psi"]))
        for i, j in pixels:
            for events in (False, True):
                for tol in ((1e-2, 1e-3, 1e-4) if source == "A" else (1e-2, 1e-3)):
                    began = time.perf_counter()
                    try:
                        total, info = integrate(ref, emission, state, source, i, j, freq, tol=tol, events=events)
                        value = float(total @ rr.LUMA)
                    except RuntimeError as err:
                        value, info = None, dict(error=str(err))
                    info["seconds"] = time.perf_counter() - began
                    results[f"{i},{j} {'events' if events else 'variance'} tol {tol:g}"] = dict(luminance=value, **info)
                    print(name, label, source, (i, j), "events" if events else "variance", tol, value, info, flush=True)
        path = out / f"{name}-{label}-{source}-{'freq' if freq else 'nofreq'}.json"
        old = json.loads(path.read_text()) if path.exists() else {}
        old.update(results)
        path.write_text(json.dumps(old, indent=1))
    finally:
        emission.close()
        scene.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == "freq",
         [tuple(int(v) for v in s.split(",")) for s in sys.argv[5:]])
