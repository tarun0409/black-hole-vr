"""Bake matched averaged ray maps. Usage from the CPU study folder: python code/maps.py /path/to/source /path/to/unpacked-review"""
import numpy as np,json,sys,subprocess,time,tempfile,hashlib,os
from pathlib import Path
def sha(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(repo,review):
    out=Path('send/data');out.mkdir(exist_ok=True,parents=True)
    sys.path.insert(0,str(repo))
    from cosmic_engine import spectral as S
    read=lambda n: json.loads((review/n).read_bytes())
    layers={d['file']:d['sha256'] for d in read('local-files.json')}
    orig=read('present/present.json')
    src=repo/'cosmic_engine'
    m={'study':'SCIENCE-01/06','width':2048,'N':4096,'substeps':1024,'ds':.02,
       'inputs':{n:sha(n) for n in ['code/model.dat','code/atmosphere.cpp','code/maps.py']},
       'sources':{p.relative_to(repo).as_posix():sha(p) for p in [src/k for k in ['cinema.py','journey.py','delivery.py','spectral.py']]+sorted((src/'shaders').glob('*')) if p.is_file()},'states':{}}
    w=np.sin((np.arange(1024)+.5)*np.pi/1024)[:,None];w/=w.sum()*2048
    luma=np.array([.2126,.7152,.0722])
    for label in ['last','horizon','5rg','8rg','14rg']:
        t=time.perf_counter()
        row=orig[label];R=row['observer_radius'];K=row['calibration']['K']
        rec={'frame':row['frame'],'R':R,'K':K,'layer':layers['layers/STEADY-'+label+'.npz'],'models':{}}
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'rays.bin'
            with path.open('wb') as stream:
                subprocess.run(['./atm','code/model.dat','map','4096','1024','.02','0'],input=(str(R)+'\n').encode(),stdout=stream,check=True)
            raw=np.memmap(path,dtype='<f4',mode='r',shape=(4096//2,4096,12))
            assert np.isfinite(raw).all() and raw[:,:,9:].min()>=0 and raw[:,:,9:].max()<=1
            def avg(z):return z.reshape(1024,2,2048,2).mean(axis=(1,3),dtype=np.float64)
            full={};packed={}
            for j,key in enumerate(['plane','es','volume']):
                xyz=np.stack([avg(raw[:,:,j*3+k]) for k in range(3)],axis=-1)*K
                rgb=S.to_srgb(xyz)
                cover=avg(raw[:,:,9+j])
                if j==0:baseY=xyz[...,1];baseC=cover
                full[key]=np.concatenate((rgb,cover[...,None]),axis=-1)
                a=full[key].astype('<f2')
                assert np.isfinite(a).all()
                q=a[:,:,:3].astype(float)
                rec['models'][key]=dict(mean_Y=float((w*xyz[:,:,1]).sum()),gain=float((w*xyz[:,:,1]).sum()/(w*baseY).sum()-1),coverage=float((w*cover).sum()),newly_hidden=float((w*np.maximum(0,cover-baseC)).sum()),newly_open=float((w*np.maximum(0,baseC-cover)).sum()),rel_quant_error=float((w*np.abs((rgb-q)@luma)).sum()/(w*baseY).sum()),max_cover_error=float(np.abs(a[:,:,3]-cover).max()))
                # Lossless left difference on binary16 words, separated byte planes for DEFLATE.
                words=np.ascontiguousarray(a.transpose(2,0,1)).view('<u2')
                words[:,:,1:]=words[:,:,1:]-words[:,:,:-1]
                packed[key]=np.ascontiguousarray(words.view('u1').reshape(4,1024,2048,2).transpose(3,0,1,2))
            rec['delta_volume_vs_es_L1_over_plane']=float((w*abs((full['volume'][:,:,:3]-full['es'][:,:,:3])@luma)).sum()/(w*baseY).sum())
            del raw
        dest=out/(label+'.npz')
        np.savez_compressed(dest,**packed)
        rec['sha256']=sha(dest);m['states'][label]=rec
        (out/'manifest.json').write_text(json.dumps(m,indent=2,allow_nan=False))
        print(label,round(time.perf_counter()-t,1),dest.stat().st_size,rec['models']['volume'],flush=True)
if __name__=='__main__':write(*[Path(a).resolve() for a in sys.argv[1:]])
