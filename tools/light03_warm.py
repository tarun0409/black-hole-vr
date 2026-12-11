"""LIGHT-01/03 section 9: where the refined sky's warm features come from. One ingredient changed at a time, each variant
built in its own cache directory: LIGHT-01/01's sky; blackbody instead of atmosphere spectra; no temperature floors; the
CCM infrared extinction; the accepted sky; and its stars and diffuse light alone. Then, on the CPU, the populations' light
and colour at the frequency ratios of the view. Run from the project venv: python tools/light03_warm.py"""
import json
import shutil
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/LIGHT-01/03/warm"
VARIANTS = ("01", "blackbody", "no-floors", "ccm-infrared", "accepted", "accepted-stars", "accepted-diffuse")
VIEWS = {"photon-sphere": (48.0, 4.0), "cut-14rg": (0.0, 0.0)}


def job(v):
    from PIL import Image
    from cosmic_engine import atmospheres as AT, spectral_sky as Q
    if v in ("blackbody", "no-floors", "ccm-infrared"):
        Q.CACHE = OUT / f"cache-{v}"
    if v == "blackbody":
        AT.ln_ratio = lambda cls, t, lam: np.zeros(np.broadcast_shapes(np.shape(np.asarray(t)[..., None]), np.shape(lam)))
    if v == "no-floors":
        AT.T_FLOOR = np.array([2000.0, 2000.0, 2000.0])
    if v == "ccm-infrared":
        Q.LAW = "ccm"
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from light01_compare import present
    import light01_frequency as F
    r = OfflineRenderer(replace(PRESETS["I5-B"], width=1024, height=1024, projection="perspective", fov=48.0, spatial_samples=2, shutter_degrees=0.0, field_reuse="exact",
                                sky_model="sky02gs" if v == "01" else "sky02ga", ring_view=v.split("-")[1] if v.startswith("accepted-") else "sky"), "RTX 3050")
    for s, (yaw, pitch) in VIEWS.items():
        t = F.film_states()[s][0]
        shot = Shot(s, t - 1, t + 1, yaw, pitch)
        r.render(t, shot)
        np.save(OUT / f"{v}-{s}.npy", r.scene_linear(t, shot).astype(np.float32))
        al = np.frombuffer(r.accum.read(alignment=1), np.float32)[3::4]
        Image.fromarray(present(r, 0.0)).save(OUT / f"{v}-{s}.png")
        print("OK", v, s, "out of domain", int((al > 1000).sum()), flush=True)
    r.close()


def analyse():
    from PIL import Image
    from cosmic_engine import atmospheres as AT, sky_catalogue as SC, sky_model as SM, spectral as S, spectral_sky as Q
    from light01_sheets import grid
    from light02_display import gamut
    import light01_frequency as F
    L, res = S.SRGB_TO_XYZ[1], {}
    for s, (yaw, pitch) in VIEWS.items():
        im = {v: np.load(OUT / f"{v}-{s}.npy").astype(float) for v in VARIANTS}
        ref = im["accepted"]
        y = ref @ L
        rb = lambda x: x[..., 0] / np.maximum(x[..., 2], 1e-12)
        warm = (y > np.percentile(y[y > 0], 90)) & (rb(ref) > 1.5)                       # bright and reddish in the accepted sky
        row = dict(warm_pixels=int(warm.sum()))
        for v, x in im.items():
            tot = x.reshape(-1, 3).sum(0)
            yy = x @ L
            own = (yy > np.percentile(y[y > 0], 90)) & (rb(x) > 1.5)
            row[v] = dict(light=float(tot @ L), xy=S.chromaticity(tot @ S.SRGB_TO_XYZ.T).tolist(), warm_pixels=int(own.sum()), light_in_accepted_warm_pixels=float(yy[warm].sum() / y[warm].sum()),
                          red_over_blue_there=float(x[warm, 0].sum() / x[warm, 2].sum()))
        g = gamut(ref)
        row["gamut mapping"] = dict(warm_pixels=int(((g @ L > np.percentile(y[y > 0], 90)) & (rb(g) > 1.5)).sum()), pixels_with_negative=int((ref.min(-1) < 0).sum()), negative_in_warm=int((ref[warm].min(-1) < 0).sum()) if warm.any() else 0)
        # the sky's g over the view (raindrop observer): 1 / (1 + sqrt(2 / r) cos(angle from the outward radius))
        ro = F.film_states()[s][1]
        px = (np.arange(1024) + 0.5) / 512 - 1
        X, Yy = np.meshgrid(px * np.tan(np.radians(24)), -px * np.tan(np.radians(24)))
        d = np.stack([X, Yy, -np.ones_like(X)], -1); d /= np.linalg.norm(d, axis=-1, keepdims=True)
        a, b = np.radians(yaw), np.radians(pitch)
        c = d[..., 1] * np.cos(b) - d[..., 2] * np.sin(b), d[..., 1] * np.sin(b) + d[..., 2] * np.cos(b)
        inward = np.cos(a) * -c[1] + np.sin(a) * -d[..., 0]
        gm = 1 / np.maximum(1 + np.sqrt(2 / ro) * -inward * 1.0, 1e-3)
        gm2 = 1 / np.maximum(1 + np.sqrt(2 / ro) * inward, 1e-3)
        row["g candidates over warm pixels (toward = outward / inward sign)"] = [[float(q) for q in np.percentile(k[warm], (5, 50, 95))] if warm.any() else None for k in (gm, gm2)]
        res[s] = row
        print(s, json.dumps(row, indent=0)[:3500])
        grid([Image.open(OUT / f"{v}-{s}.png").resize((640, 640)) for v in VARIANTS[:5]] + [Image.fromarray((np.repeat(warm[..., None], 3, 2) * 255).astype(np.uint8)).resize((640, 640))],
             ["LIGHT-01/01 sky", "blackbody spectra", "no temperature floors", "CCM infrared extinction", "accepted sky", "bright warm pixels (accepted)"], 3, f"{s}: sky light only, matched exposure").save(OUT / f"variants-{s}.png")
    # populations
    st = SC.preset("sky02ga")
    m = np.load(SC.CACHE / f"model-{st.key()}.npz")
    cls, yv = AT.TYPE_CLASS[m["kind"]], m["rgb"] @ SC.LUMA
    t = AT.spectral_teff(cls, m["teff"])
    pops = {}
    for g in (0.6, 0.8, 1.0, 1.3, 1.6, 2.0, 3.0):
        o = np.concatenate([Q.lookup(a, b, c, g) for a, b, c in zip(*(np.array_split(q, 40) for q in (cls, t, np.minimum(m["av"], 8.0))))]) * yv[:, None]
        tot = o[:, 1].sum()
        rgb = S.to_srgb(o)
        warm = rgb[:, 0] > 1.5 * np.maximum(rgb[:, 2], 1e-30)
        pops[str(g)] = {"all": dict(light=float(tot / yv.sum()), xy=S.chromaticity(o.sum(0)).tolist(), warm_share=float(o[warm, 1].sum() / tot)),
                        **{n.name: dict(share=float(o[m["kind"] == j, 1].sum() / tot), xy=S.chromaticity(o[m["kind"] == j].sum(0)).tolist(), share_of_warm=float(o[warm & (m["kind"] == j), 1].sum() / max(o[warm, 1].sum(), 1e-30))) for j, n in enumerate(SM.TYPES) if (m["kind"] == j).any()}}
        print("g", g, "light", round(pops[str(g)]["all"]["light"], 2), "warm share", round(pops[str(g)]["all"]["warm_share"], 2), {n: (round(q["share"], 2), np.round(q["xy"], 2).tolist(), round(q["share_of_warm"], 2)) for n, q in pops[str(g)].items() if n != "all" and q["share"] > 0.05})
    res["populations"] = pops
    (OUT / "warm.json").write_text(json.dumps(res, indent=1))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for v in VARIANTS:
        if not all((OUT / f"{v}-{s}.npy").exists() for s in VIEWS):
            q = subprocess.run([sys.executable, __file__, "job", v], capture_output=True, text=True)
            print(v, [l for l in q.stdout.splitlines() if l.startswith("OK")] or "FAILED " + q.stderr[-2500:], flush=True)
        shutil.rmtree(OUT / f"cache-{v}", ignore_errors=True)
    analyse()


if __name__ == "__main__":
    job(sys.argv[2]) if len(sys.argv) > 1 else main()
