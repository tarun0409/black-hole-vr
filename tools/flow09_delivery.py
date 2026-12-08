"""Short headset clip, split-channel motion, final material comparisons and throughput."""

from hashlib import sha256
import struct
import subprocess
from time import perf_counter
from uuid import UUID

import numpy as np
from PIL import Image

from flow09 import OUT,WIDE,FlowSettings,FlowField,VERTEX,context,r8,args_for
from flow09_shutter import Shutter
from flow04_stats import RADII,ring_sample,pattern_speed,omega
from flow05_render import read_rgb
from flow06_display import record,sheet
from flow06_render import poses,video_sink


def atoms(data):
    pos=0
    while pos<len(data):
        size,kind=struct.unpack_from(">I4s",data,pos)
        if size<8 or pos+size>len(data):
            raise ValueError("Unexpected MP4 atom size")
        yield kind,data[pos:pos+size]
        pos+=size


def tagged(src,dst):
    # The file is created by this study, with a single video track and no audio.
    def box(kind,data):
        return struct.pack(">I4s",8+len(data),kind)+data
    xml=b'''<rdf:SphericalVideo xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:GSpherical="http://ns.google.com/videos/1.0/spherical/"><GSpherical:Spherical>true</GSpherical:Spherical><GSpherical:Stitched>true</GSpherical:Stitched><GSpherical:StitchingSoftware>Cosmic Engine</GSpherical:StitchingSoftware><GSpherical:ProjectionType>equirectangular</GSpherical:ProjectionType><GSpherical:StereoMode>mono</GSpherical:StereoMode></rdf:SphericalVideo>'''
    marker=box(b"uuid",UUID("ffcc8263-f855-4a93-8814-587a02521fdd").bytes+xml)
    out=bytearray()
    movie=None
    for kind,atom in atoms(src.read_bytes()):
        if kind==b"moov":
            children=list(atoms(atom[8:]))
            if sum(k==b"trak" for k,_ in children)!=1:
                raise ValueError("Expected one track")
            movie=box(kind,b"".join(box(k,v[8:]+marker) if k==b"trak" else v for k,v in children))
            out.extend(box(b"free",bytes(len(atom)-8)))
        else:
            out.extend(atom)
    if movie is None:
        raise ValueError("Missing moov")
    dst.write_bytes(out+movie)


def headset():
    folder=OUT/"spherical"
    s=Shutter("cut-14rg",(2048,1024),True,"amber35",.3,4096)
    t=s.pose["film_seconds"]
    src=folder/"headset-source.mp4"
    with video_sink(src,s.size,60) as (write,_):
        for i in range(180):
            s.integrate(t+i/60,True,60,180,4)
            write(Image.fromarray(read_rgb(s.frame)))
    s.close()
    tagged(src,folder/"headset-mono-360.mp4")


def tracks():
    directory=OUT/"tracks"
    directory.mkdir(exist_ok=True)
    ctx=context()
    for seed,side in ((42,2048),(137,2048),(917,2048),(42,4096)):
        path=directory/f"{seed}-{side}.json"
        if path.exists():
            continue
        f=FlowField(ctx,VERTEX,FlowSettings(field="O-BE-wide",mapping="E",size=side,seed=seed),6.,18.)
        data=[[],[]]
        regional=[]
        for t in range(301):
            f.update(float(t),tiles=4)
            # Read the mip closest to 1024² for sub-orbital correlations at common angular bandwidth.
            field=f.read_split(side.bit_length()-1024 .bit_length())
            contrast=[]
            for c in range(2):
                rings=np.array([ring_sample(field[...,c],r,1024) for r in RADII])
                data[c].append(rings)
                contrast.append(np.std(rings.reshape(3,16,64),axis=2).tolist())
            regional.append(contrast)
        record(path,dict(seed=seed,size=side,radii=RADII,expected=[omega(r) for r in RADII],
                         measured=[pattern_speed(np.asarray(d),1) for d in data],
                         regional_rms_by_time=regional))
        f.release()
    ctx.release()


def timing():
    r8.OUT=OUT
    r8.CASES["wide"]=args_for("O-BE",.3,"amber35")
    r8.r7.SIZES["sphere8k"]=(7680,3840)
    r8.CASES["wide-sphere"]=r8.CASES["wide"]+["--projection","equirectangular"]
    r8.CASES["narrow-sphere"]=r8.CASES["BE40-T4"]+["--projection","equirectangular"]
    r8.timing(("wide-sphere","narrow-sphere"),("sphere8k",))
    s=Shutter("cut-14rg",(7680,3840),True,"amber35",.3,4096)
    t=s.pose["film_seconds"]
    rows=[]
    for i in range(5):
        began=perf_counter()
        s.integrate(t+i/60,True,60,180,4)
        s.ctx.finish()
        drawn=perf_counter()
        pic=Image.fromarray(read_rgb(s.frame))
        read=perf_counter()
        import io
        buf=io.BytesIO()
        pic.save(buf,format="JPEG",quality=96,subsampling=0)
        rows.append([drawn-began,read-drawn,perf_counter()-read])
    mem=subprocess.check_output(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"],text=True)
    record(OUT/"timing/shutter.json",dict(renderer=s.ctx.info["GL_RENDERER"],board_used_mib=int(mem.strip()),
                                          draw_readback_jpeg_seconds=rows))
    s.close()


if __name__=="__main__":
    import sys
    {"tracks":tracks,"headset":headset,"timing":timing}[sys.argv[1]]()
