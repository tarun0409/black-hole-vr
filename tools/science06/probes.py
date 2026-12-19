"""Deterministic ray checks using adaptive DOP853 orbits and an independent uniform midpoint sweep."""
from pathlib import Path
import numpy as np, math, subprocess, io, csv, json, sys
from scipy.integrate import solve_ivp
root=Path(__file__).resolve().parent
with (root/'model.dat').open() as f:
    n,peak=f.readline().split();peak=float(peak)
    rho,H,es,_,_=np.loadtxt(f,max_rows=int(n)).T
    count,start,step=map(float,f.readline().split());logY=np.loadtxt(f)[:,1]
    logT=start+np.arange(int(count))*step
def check(R,alpha,psi,n):
    v=(2/R)**.5; ca=math.cos(alpha); L=R*math.sin(alpha);E=1+v*ca
    inc,roll=np.deg2rad([68,8])
    along=np.sin(inc)*np.sin(psi+roll); vertical=np.cos(inc)
    lz=-L*np.sin(inc)*np.cos(psi+roll)
    def done(t,x):return x[0]-.5
    def gone(t,x):return x[0]
    done.terminal=gone.terminal=True
    done.direction=1;gone.direction=-1
    sol=solve_ivp(lambda t,x:[x[1],3*x[0]**2-x[0]],(0,12*math.pi),[1/R,-(v+ca)/L],rtol=2e-12,atol=1e-14,events=[done,gone],dense_output=True,method='DOP853',max_step=.15)
    if not sol.success:raise RuntimeError('orbit')
    first=np.arctan2(vertical,-along)
    out=tau=0.
    for mid in np.arange(first,sol.t[-1]+.315,np.pi):
        lo=max(0,mid-.315);hi=min(sol.t[-1],mid+.315)
        if hi<=lo:continue
        ds=(hi-lo)/n
        p=lo+(np.arange(n)+.5)*ds
        u=sol.sol(p)[0]
        c=vertical*np.cos(p)+along*np.sin(p);r=np.sqrt(1-c*c)/u
        ok=(r>=rho[0])&(r<=200)
        if not np.any(ok):continue
        r,u,c=[x[ok] for x in (r,u,c)]
        height=np.interp(r,rho,H)
        s=np.abs(c)/(u*height)
        col=np.interp(r,rho,es)
        g=np.sqrt(1-2*u-1/r)/(E-lz*r**(-1.5))
        dt=col*np.sqrt(2/np.pi)*np.exp(-s*s/2)/height*ds/(g*L*u*u)
        startTau=tau+np.cumsum(dt)-dt
        tau+=sum(dt)
        active=(startTau<30)&(dt>1e-19)
        if not np.any(active):continue
        r,g,col,s,dt,startTau=[x[active] for x in (r,g,col,s,dt,startTau)]
        from scipy.special import erfc
        ztau=col*erfc(s/np.sqrt(2))
        x=np.sqrt(r);h=np.sqrt(3)
        F=3/(8*np.pi*r*r*x*(r-3))*(x-np.sqrt(6)-h*.5*np.log((x-h)*(np.sqrt(6)+h)/((x+h)*(np.sqrt(6)-h))))
        T=29225*g*np.maximum(0,F/peak)**.25
        Y=np.exp(np.interp(np.log(np.maximum(200,T)),logT,logY))
        out+=np.sum(Y*(1+2.06*ztau)/(1+2.06*2/3)*np.exp(-startTau)*(-np.expm1(-dt)))
        if tau>26:break
    return out
def run():
    rng=np.random.default_rng(64873)
    probes=[]
    for R in [14.,8.,5.,2.,.750363429512]:
        v=np.sqrt(2/R);sq=27/R**2
        c=((3-R)*np.sqrt((R+6)/R**3)-sq*v)/(1+sq*v*v)
        end=math.acos(np.clip(c,-1,1)) if R<=3 else math.pi
        for m in range(1000):
            a=end*(1-rng.uniform()**2) if R<=3 else end*rng.uniform()
            probes.append((R,a,2*np.pi*rng.uniform()))
    def calc(ds):
        raw=subprocess.check_output(['./atm',str(root/'model.dat'),'probe','4','1024',str(ds),'0'],input=''.join('%s %s %s\n'%p for p in probes).encode())
        return np.genfromtxt(io.BytesIO(raw),names=True,delimiter=',')
    cases=calc(.02);fine=calc(.005);out=[]
    for R in np.unique(cases['R']):
        keep=np.flatnonzero((cases['R']==R)&(cases['volume']>1.e5)&(cases['wall']==0))
        assert len(keep)>=12
        ix=keep[np.argsort(cases['volume'][keep])[np.linspace(0,len(keep)-1,12).astype(int)]]
        for i in ix:
            p=probes[i]
            y1=check(*p,32768);y2=check(*p,65536)
            out.append([*p,cases['volume'][i],fine['volume'][i],y1,y2,abs(cases['volume'][i]/y2-1),abs(fine['volume'][i]/y2-1),abs(y1/y2-1)])
    with open('results/probes.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['R','alpha','psi','map_step','fine_step','ref32','ref64','err_map','err_fine','ref_change']);w.writerows(out)
    print('median and max relative differences at step .02, .005, reference grid change')
    print(np.quantile(np.array(out)[:,-3:],[.5,1],axis=0))
if __name__=='__main__':run()
