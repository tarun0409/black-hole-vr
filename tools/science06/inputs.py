"""Create the table used by the reference. Requires NumPy and the /05 source tree."""
import json,sys,numpy as np
from pathlib import Path
def write(folder,out):
    sys.path[:0]=[str(folder),str(folder/'tools')]
    import light02_scenario as LS
    from cosmic_engine import spectral as S
    z=json.loads(Path(__file__).with_name('height-model.json').read_bytes())['rows']
    tab=np.array([[r[k] for k in ['rho','H_rg','tau_es0','scattering_photosphere_over_H','tau_ff0']] for r in z])
    tab[:,3]*=tab[:,1]
    assert np.max(tab[:,1]/tab[:,0])<.0115
    peak=LS.pt_closed(np.linspace(6.001,40,200001)).max()
    ts=np.geomspace(200,5.e6,3000)
    lam=S.grid(1)
    xyz=np.stack([S.xyz(lam,S.planck_lam(lam,t)) for t in ts])
    with open(out,'w') as f:
        print(len(tab),peak,file=f)
        np.savetxt(f,tab,fmt='%.17g')
        print(len(ts),np.log(ts[0]),np.log(ts[-1]/ts[0])/(len(ts)-1),file=f)
        np.savetxt(f,np.log(np.maximum(xyz,1e-300)),fmt='%.17g')
if __name__=='__main__':write(Path(sys.argv[1]).resolve(),sys.argv[2])
