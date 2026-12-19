"""Compute playback-frame estimates from the independent survey. Requires source for B-7.5min."""
import json,sys
import numpy as np
from pathlib import Path
def read(k):return np.genfromtxt('results/'+k+'.csv',delimiter=',',names=True)
def main(repo):
    sys.path.insert(0,str(repo))
    from cosmic_engine.journey import PacedTimeline,SCHEDULES
    from cosmic_engine.infall import RadialInfall
    t=PacedTimeline(*SCHEDULES['B-7.5min'])
    fall=RadialInfall(300.)
    frames=np.array([fall.radius_at_time(t.proper_time_at(f/60,fall)) for f in range(27000)])
    assert abs(frames[24975]-2)<1e-10 and abs(frames[-1]-.750363429512)<1e-10
    out={}
    for name in ('main','low','absorption','dense'):
        if not Path('results/'+name+'.csv').exists():continue
        t=read(name)
        if len(t)!=(41 if name=='dense' else 21):continue
        R=t['R'];assert np.all(np.diff(R)<0)
        def mean(z):return np.interp(np.log(frames),np.log(R[::-1]),z[::-1]).mean()
        P,E,V=t['plane'],t['es'],t['volume']
        out[name]={'n':len(t),'es_plane':mean(E/P-1),'vol_plane':mean(V/P-1),'vol_es':mean(V/E-1),'vol_plane_ratio_of_integrals':mean(V)/mean(P)-1,
            'abs_vol_vs_es_over_plane':mean(t['absVE']/P),'vol_weighted_height':mean(t['heightY'])/mean(V),
            'extra_occlusion':mean(t['coverV']-t['coverP']),'max_less_occlusion':max(t['lessCover']),
            'abs_cover_V_es':mean(t['absCoverVE']),
            'vol_by_R':{str(x):y for x,y in zip(R,V/P-1)}}
    def rel(z):return z['volume']/z['plane']-1
    for a,b in (('medium','tiny'),('small','tiny'),('orbit','small')):
        out[a+'_vs_'+b]=max(abs(rel(read(a))-rel(read(b))))
    x=read('probes')
    for k in ['err_map','err_fine','ref_change']:
        out[k]=np.quantile(x[k],[.5,.95,1]).tolist()
    Path('results/summary.json').write_text(json.dumps(out,indent=2,allow_nan=False))
    for n,a in out.items():print(n, {k:round(v,7) for k,v in a.items() if k!='vol_by_R'} if type(a)==dict else a)
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
