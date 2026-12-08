"""RTX-only DISK-01/09 experiments. Each stage writes to its own iteration directory."""

import argparse
import hashlib
import json
from time import perf_counter

import numpy as np
from PIL import Image

import flow08_render as r8
from cosmic_engine.flow import FlowField, FlowSettings
from flow07_morph import VERTEX
from flow08_equivalence import WIDE, copy_uniforms
from flow08_profile import context
from flow06_display import record, sheet

OUT = r8.OUT.parent / "09"
REFERENCE = tuple(("search", level, axis, value) for level in (0, 1) for axis, value in enumerate((10, 15)))
SHARES = (0, .2, .25, .3, .35, .4)


def coverage():
    ctx = context()
    directory = OUT / "coverage"
    directory.mkdir(parents=True, exist_ok=True)
    for name in ("O-fast", "O-B", "O-BE"):
        for seed in (42, 137, 917):
            path = directory / f"{name}-{seed}.json"
            if path.exists():
                continue
            side = 2048
            chans = 2 if name == "O-BE" else 1
            fields = [FlowField(ctx, VERTEX, FlowSettings(field=name, size=side, seed=seed, morph=w),
                                6., 18.) for w in ((), WIDE, REFERENCE)]
            texture = ctx.texture((side, side), chans, dtype="f4")
            target = ctx.framebuffer([texture])
            rows = []
            for f in fields[1:]:
                for uniform in ("morph_mix", "morph_offset", "morph_nest", "morph_split_offset", "flow_f2_gain"):
                    original = fields[0].program.get(uniform, None)
                    if original is not None:
                        f._set(uniform, original.value)
            for t in (0., 48., 119.99, 120., 120.01, 240., 299.5):
                arrays, timings = [], []
                for f in fields:
                    began = perf_counter()
                    f.prepare(t)
                    f._bind_index()
                    f.program["flow_time"].value = t
                    target.use()
                    for band in range(4):
                        target.viewport = (0, band * side//4, side, side//4)
                        f.quad.render(vertices=3)
                        ctx.finish()
                    timings.append(1000*(perf_counter()-began))
                    arrays.append(np.frombuffer(texture.read(), "f4").reshape(side,side,chans))
                for label, array in zip(("narrow","wide"), arrays[:2]):
                    for c in range(chans):
                        diff = np.abs(array[:,:,c] - arrays[2][:,:,c])
                        y,x = np.unravel_index(diff.argmax(), diff.shape)
                        rows.append(dict(t=t, window=label, channel=c, max=float(diff.max()),
                                         count_gt_1e5=int((diff>1e-5).sum()), xy=[int(x),int(y)],
                                         wall_ms_narrow_wide_reference=timings))
            record(path, {"renderer":ctx.info["GL_RENDERER"], "rows":rows})
            target.release()
            texture.release()
            for f in fields:
                f.release()
    ctx.release()


def args_for(field, share=.3, palette="amber", side=4096):
    extra = ["--disk-flow-morph", json.dumps(WIDE)]
    if field == "O-BE":
        extra += ["--disk-flow-mapping","E","--disk-flow-temperature-exponent",".25",
                  "--disk-flow-detail-gain",str(share),"--disk-flow-palette",palette]
    return r8.case(field, side, *extra)


CASES = {**{k:r8.CASES[k] for k in ("V7","O","BE40-T4")}, "legacy":[],
         "wide-O":args_for("O-fast"), "wide-B":args_for("O-B")}
CASES.update({f"E{int(f*100)}":args_for("O-BE",f) for f in SHARES})
PALETTE_CASES = {p:args_for("O-BE", .30, p) for p in ("warm","amber","blackbody","ember","amber35","amber45")}


def captures(names):
    r8.r7.OUT = OUT
    r8.r7.CASES.update(CASES)
    for name in names:
        if not (OUT / "stills" / name / "manifest.json").exists():
            r8.r7.stills([name], views=("close-disk","face-on","distant","intermediate","cut-14rg","cut-photon"))
    for key in ("cut-14rg","face-on","distant","close-disk","intermediate","cut-photon"):
        for tag in ("720p","native"):
            panels = [(n,Image.open(OUT/"stills"/n/f"{key}-{tag}.png")) for n in names]
            sheet(OUT/f"{names[0]}-{key}-{tag}.jpg",panels,width=512 if tag=="native" else 400)


def radial():
    ctx = context()
    directory = OUT / "flux"
    directory.mkdir(parents=True, exist_ok=True)
    for seed, side in ((42,2048),(137,2048),(917,2048),(42,4096)):
        path = directory / f"{side}-{seed}.json"
        if path.exists():
            continue
        f = FlowField(ctx,VERTEX,FlowSettings(field="O-BE",size=side,seed=seed,morph=WIDE,mapping="E"),6.,18.)
        # Uniform lattice subsample at full field resolution. Fixed positions across times.
        stride = side//512
        coords = ((np.arange(0,side,stride)+.5)/side-.5)*f.extent
        r = np.hypot(coords[:,None],coords)
        mask = (r>=6)&(r<18)
        rr = r[mask]
        bins = (rr-6).astype(int)
        counts = np.bincount(bins)
        flux = (6/rr)**3*(1-np.sqrt(6/rr))
        rows = []
        for t in range(301):
            f.update(float(t), tiles=4)
            values = f.read_split(0)[::stride,::stride][mask]
            raw = np.exp(.6*(values[:,0]-.5)/.19)
            b = raw / f.split_norm[0]
            d = values[:,1] / f.split_norm[1]
            row = dict(t=t,broad=np.bincount(bins,b)/counts,fine=np.bincount(bins,d)/counts,
                       raw_flux=[np.mean(flux*raw),np.mean(flux*values[:,1])],
                       relative_flux=[np.average(b,weights=flux), np.average(d,weights=flux)],
                       fine_p=np.percentile(d,[50,95,99,99.9,100]),var=np.var(values,axis=0))
            rows.append({k:np.asarray(v).tolist() for k,v in row.items()})
        last = f.texture.read()
        f.update(13.4,tiles=4)
        f.update(300.,tiles=4)
        record(path,dict(renderer=ctx.info["GL_RENDERER"],replay_equal=last==f.texture.read(),
                         calibration=f.split_norm,ideal_flux=float(flux.mean()),rows=rows))
        f.release()
    ctx.release()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("stage",choices=("coverage","shares","flux","palettes"))
    stage = p.parse_args().stage
    if stage == "palettes":
        CASES.update(PALETTE_CASES)
        captures(list(PALETTE_CASES))
    else:
        {"coverage":coverage, "flux":radial, "shares":lambda:captures(list(CASES))}[stage]()
