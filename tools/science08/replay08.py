"""SCIENCE-01/08 display runner: tools/science06/replay06.py generalised to the kinds, pairs and states named by the map manifest.
Presentation unchanged (cinema.PostProcessor, look from the caller, transfer srgb-bt709, exposure_path(R), 10-bit; the stored STEADY
frame's control replay; sky transmitted by t1/t0 relative to the plane; lossless RGB16 output). Changes from replay06.py: --data and --out
arguments, kinds/pairs/states from manifest.json, the layer file named per state in the manifest, a downward PNG view added, and the
ZIP entry count taken from the folder. Run from the Cosmic Engine root with the project's Python:
  python -I tools/science08/replay08.py --repo . --data MAPS/data --out DIR [--check-maps]
"""
from pathlib import Path
from dataclasses import replace
import argparse, ctypes, hashlib, json, os, platform, subprocess, sys, time, zipfile
import numpy as np
BASE=Path(__file__).resolve().parent
DATA=BASE/'data'
KINDS=('plane','es','volume')
PAIRS=(('volume','plane'),('es','plane'),('volume','es'))
L=np.array([.2126,.7152,.0722],dtype='f4')
def require(ok,message):
    if not ok:raise RuntimeError(message)
def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def decode(data):
    require(data.dtype==np.uint8 and data.shape==(2,4,1024,2048),'Invalid map layout')
    words=np.ascontiguousarray(data.transpose(1,2,3,0)).view('<u2')[...,0]
    qty=np.cumsum(words,axis=2,dtype='<u2').view('<f2').transpose(1,2,0).astype(np.float32)
    require(np.isfinite(qty).all() and qty[...,3].min()>=0 and qty[...,3].max()<=1,'Invalid radiance or cover')
    return np.ascontiguousarray(qty)
def weight(h=1024):
    w=np.sin(np.pi*(np.arange(h)+.5)/h)
    return w/w.sum()
def avg(v,w):
    return float(w@np.mean(v,axis=1,dtype=np.float64))
def maps(label,rec):
    path=DATA/(label+'.npz')
    require(digest(path)==rec['sha256'],'Damaged map '+label)
    with np.load(path,allow_pickle=False) as z:
        require(set(z.files)==set(KINDS),'Missing model')
        out={name:decode(z[name]) for name in KINDS}
    for key,d in out.items():
        target=rec['models'][key]
        y=avg(d[:,:,:3]@L,weight())
        require(abs(y/target['mean_Y']-1)<.001,'Mapped light disagrees with reference')
        require(abs(avg(d[...,3],weight())-target['coverage'])<.0001,'Mapped cover disagrees with reference')
    return out
def validate(repo,m,only):
    require(m['N']==4096 and m['width']==2048 and KINDS[0]=='plane','Wrong manifest')
    for name,h in m['sources'].items():
        p=repo/name
        require(p.is_file() and digest(p)==h,'Missing or changed source: '+str(p))
    files={}
    for label in m['states']:
        record=m['states'][label]
        maps(label,record)
        if not only:
            p=repo/record['layer_file']
            require(p.is_file() and digest(p)==record['layer'],'Missing or different STEADY layer: '+str(p))
            files[label]=p
    return files
def ratios(c0,c1):
    # Sky already has the control's holes. Only remove additional coverage.
    # Uncovered sky cannot be reconstructed. Count all unsupported recovery.
    t0=1-c0;t1=1-c1
    return np.minimum(1.,np.divide(t1,t0,out=np.ones_like(t1),where=t0>0)),np.maximum(0.,t1-t0)
def describe(a,w):
    y=a@L
    return {'negative_channels':int((a<0).sum()),'out_of_gamut_positive_Y':int(((a.min(2)<0)&(y>0)).sum()),
            'negative_Y':int((y<0).sum()),'nonpositive_nonblack_Y':int(((y<=0)&(np.abs(a).max(2)>0)).sum()),
            'min_Y':float(y.min()),'mean_Y':avg(y,w),'negative_Y_magnitude':avg(np.maximum(0.,-y),w)}
def metrics(x,y,w):
    d=np.max(np.abs(x.astype('i4')-y.astype('i4')),axis=-1)
    return {**{'over_'+str(k):avg(d>257*k,w) for k in (1,3,10)},'mean':avg(d,w)/257,'max':float(d.max()/257.)}
def show(pp,scene,look):
    pp.load(scene);pp.set(look)
    y=pp.show()
    require(y.shape==scene.shape and np.isfinite(y).all(),'Display readback failed')
    return np.round(np.clip(y.astype(np.float16).astype(np.float32),0.,1.)*65535).astype(np.uint16)
def timed(pp,scene,look):
    times=[]
    for j in range(3):
        pp.ctx.finish();t=time.perf_counter()
        frame=show(pp,scene,look)
        pp.ctx.finish();times.append(time.perf_counter()-t)
    return frame,dict(first_ms=times[0]*1e3,repeats_ms=[x*1e3 for x in times[1:]],median_repeat_ms=float(np.median(times[1:]))*1e3)
def memory(ctx):
    p={}
    if os.name!='nt':return p
    try:
        from ctypes import wintypes as wt
        class Counters(ctypes.Structure):
            _fields_=[('size',wt.DWORD),('faults',wt.DWORD)]+[(n,ctypes.c_size_t) for n in ('peak','working','a','b','c','d','page','maxpage','private')]
        t=Counters();t.size=ctypes.sizeof(t)
        api=ctypes.WinDLL('psapi')
        if api.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(t),t.size):
            p.update(working_MiB=t.working/2**20,peak_MiB=t.peak/2**20,process_commit_MiB=t.private/2**20)
        if 'GL_NVX_gpu_memory_info' in ctx.extensions:
            gl=ctypes.WinDLL('opengl32')
            for name,code in [('card_kib',0x9047),('available_kib',0x9049),('evictions',0x904A),('evicted_kib',0x904B)]:
                n=ctypes.c_int()
                gl.glGetIntegerv(code,ctypes.byref(n));p[name]=n.value
    except (OSError,AttributeError,ValueError) as e:p['unavailable']=str(e)
    return p
def raw(out,label,frames):
    # Exact RGB16. Adjacent differences modulo 65536 and separated bytes are lossless.
    payload={}
    for key,a in frames.items():
        val=a.transpose(2,0,1).astype('<u2',order='C',copy=True)
        val[:,:,1:]=val[:,:,1:]-val[:,:,:-1]
        b=np.ascontiguousarray(val.view('u1').reshape(3,1024,2048,2).transpose(3,0,1,2))
        payload[key]=b
        assert np.array_equal(np.cumsum(np.ascontiguousarray(b.transpose(1,2,3,0)).view('<u2')[...,0],axis=2,dtype='<u2').transpose(1,2,0),a)
    np.savez_compressed(out/(label+'-rgb16.npz'),**payload)
def run_state(pp,look,rec,label,layers,out,view,Image):
    w=weight()
    with np.load(layers,allow_pickle=False) as f:
        full,sky,control=f['full'].astype('f4'),f['sky'].astype('f4'),f['final']
    require(control.dtype==np.uint16 and full.shape==sky.shape==control.shape==(1024,2048,3),'Unexpected layer layout')
    require(np.isfinite(full).all() and np.isfinite(sky).all(),'Invalid layer')
    a=maps(label,rec)
    base,t=timed(pp,full,look)
    row={'frame':rec['frame'],'R':rec['R'],'base_vs_stored':metrics(base,control,w),'time':{'original':t},'linear':{'original':describe(full,w)},'memory_before':memory(pp.ctx)}
    require(row['base_vs_stored']['max']<=1,'Stored frame disagrees by more than one code')
    frames={'original':base};disk_only={};alternate={}
    for kind,data in a.items():
        disk=np.ascontiguousarray(data[:,:,:3])
        ratio,recovered=ratios(a['plane'][...,3],data[...,3])
        scene=disk+sky*ratio[...,None]
        row['linear'][kind]={**describe(scene,w),'disk':describe(disk,w),'unrecoverable_cover':avg(recovered,w)}
        frames[kind],row['time'][kind]=timed(pp,scene,look)
        disk_only[kind]=show(pp,disk,look)
        # Secondary comparison keeps the original scene and applies matched disk differences.
        alt=full+(disk-a['plane'][...,:3])-sky*(1-ratio[...,None])
        row['linear'][kind]['additive']=describe(alt,w)
        alternate[kind]=base if kind=='plane' else show(pp,alt,look)
    row['matched_plane_vs_original']=metrics(frames['plane'],base,w)
    for mode,collection in [('matched',frames),('without_sky',disk_only),('additive',alternate)]:
        row[mode]={first+'_vs_'+second:metrics(collection[first],collection[second],w) for first,second in PAIRS}
    row['memory_after']=memory(pp.ctx)
    raw(out,label,frames)
    for k,img in frames.items():
        u=(img>>8).astype('u1')
        for d,yaw,pitch in [('front',0,0),('left',-90,0),('right',90,0),('down',0,-90)]:
            v=view(u,yaw,pitch,fov=100,size=640)
            Image.fromarray(v).save(out/(label+'-'+k+'-'+d+'.png'))
    return row
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path.cwd())
    parser.add_argument('--check-maps',action='store_true',help='Only verify source hashes and prepared CPU maps')
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    repo=args.repo.resolve()
    global DATA,KINDS,PAIRS
    DATA=args.data.resolve()
    meta=json.loads((DATA/'manifest.json').read_bytes())
    KINDS=tuple(meta['kinds']);PAIRS=tuple(tuple(p) for p in meta['pairs'])
    paths=validate(repo,meta,args.check_maps)
    if args.check_maps:
        print('Validated maps and sources, no GPU work.');return
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(repo))
    from cosmic_engine.cinema import LOOKS,PostProcessor,view
    from cosmic_engine.delivery import DELIVERY
    from cosmic_engine.journey import exposure_path
    from PIL import Image
    out=args.out.resolve()/time.strftime('science08-%Y%m%d-%H%M%S')
    out.mkdir(parents=True,exist_ok=False)
    activity={'study':'SCIENCE-01/08','maps':digest(DATA/'manifest.json'),'runner':digest(__file__),'python':sys.version.split()[0],
              'numpy':np.__version__,'platform':platform.system(),'cpu':platform.processor(),'states':{}}
    try:
        activity['commit']=subprocess.run(['git','-C',str(repo),'rev-parse','HEAD'],capture_output=True,text=True,timeout=10).stdout.strip()
    except (OSError,subprocess.TimeoutExpired):activity['commit']='unavailable'
    pp=PostProcessor(LOOKS['I6'],bits=10)
    try:
        device=pp.ctx.info['GL_RENDERER']
        require('RTX 3050' in device,'Expected RTX 3050, got '+device)
        activity.update(renderer=device,driver=pp.ctx.info['GL_VERSION'],start=memory(pp.ctx))
        print(device,activity['driver'],flush=True)
        for label,path in paths.items():
            rec=meta['states'][label]
            look=replace(LOOKS['I6'],transfer=DELIVERY['srgb-bt709'].transfer,exposure_ev=exposure_path(rec['R']))
            print('Presenting',label,flush=True)
            row=run_state(pp,look,rec,label,path,out,view,Image)
            activity['states'][label]=row
            (out/'results.json').write_text(json.dumps(activity,indent=2,allow_nan=False),encoding='utf-8')
            print('fraction over 10, volume vs plane',row['matched']['volume_vs_plane']['over_10'],flush=True)
    finally:pp.close()
    target=out.with_suffix('.zip')
    with zipfile.ZipFile(target,'x') as z:
        for f in sorted(out.iterdir()):z.write(f,f.name)
        z.write(DATA/'manifest.json','manifest.json')
    with zipfile.ZipFile(target) as z:
        require(len(z.namelist())==len(list(out.iterdir()))+1 and not z.testzip(),'Archive validation failed')
    print('Return this file:',target)
if __name__=='__main__':main()
