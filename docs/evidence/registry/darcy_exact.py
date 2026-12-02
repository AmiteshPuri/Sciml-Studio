import sys; sys.path.insert(0,sys.argv[1])
from rh5 import *
import scipy.sparse as sp, scipy.sparse.linalg as sla
ids={0.01:133217,0.1:133218,1.0:133219,10.0:133220,100.0:133221}
N=64
U={}; NU=None
for b,i in ids.items():
    f,rf=ropen(f"https://darus.uni-stuttgart.de/api/access/datafile/{i}"); U[b]=f["tensor"][:N,0].astype(np.float64)
    if b==1.0: NU=f["nu"][:N].astype(np.float64)
    f.close()
n=128; dx=1.0/n
def solve(nu,beta=1.0):
    # cell-centred FV on [0,1]^2. ghost cells u=0 one cell outside (generator stencil), face coefficient arithmetic mean, nu copied into ghosts
    nup=np.pad(nu,1,mode="edge")
    ax=0.5*(nup[1:,1:-1]+nup[:-1,1:-1])/dx**2; ay=0.5*(nup[1:-1,1:]+nup[1:-1,:-1])/dx**2
    idx=np.arange(n*n).reshape(n,n)
    d=(ax[:-1]+ax[1:]+ay[:,:-1]+ay[:,1:]).ravel()
    r=[idx.ravel()];c=[idx.ravel()];v=[d]
    r.append(idx[1:].ravel());c.append(idx[:-1].ravel());v.append(-ax[1:-1].ravel())
    r.append(idx[:-1].ravel());c.append(idx[1:].ravel());v.append(-ax[1:-1].ravel())
    r.append(idx[:,1:].ravel());c.append(idx[:,:-1].ravel());v.append(-ay[:,1:-1].ravel())
    r.append(idx[:,:-1].ravel());c.append(idx[:,1:].ravel());v.append(-ay[:,1:-1].ravel())
    A=sp.csc_matrix((np.concatenate(v),(np.concatenate(r),np.concatenate(c))),shape=(n*n,n*n))
    return sla.spsolve(A,np.full(n*n,beta)).reshape(n,n)
S=np.stack([solve(NU[k]) for k in range(N)])
nrm=lambda a: np.sqrt((a**2).mean((1,2)))
for b in ids:
    e=nrm(U[b]-b*S)/nrm(U[b])
    print(f"beta {b}: nRMSE of exact discrete steady solution vs stored label, samples 0-{N-1} (part of the PDEBench test split): mean {e.mean():.4f} median {np.median(e):.4f} p90 {np.quantile(e,.9):.4f} max {e.max():.3f}; frac>1% {np.mean(e>0.01):.2f}")
# linearity across files: u_beta/beta same field?
for b in ids:
    e=nrm(U[b]/b-U[100.0]/100)/nrm(U[100.0]/100); print("beta",b,"rel diff of u/beta vs beta=100 file median %.4f mean %.4f"%(np.median(e),e.mean()))
m=(NU<0.5).mean((1,2)); e=nrm(U[0.01]-0.01*S)/nrm(U[0.01]); print("corr(nRMSE at beta 0.01, fraction of low-permeability cells) = %.3f"%np.corrcoef(e,m)[0,1], "unique nu", np.unique(NU)[:5])
