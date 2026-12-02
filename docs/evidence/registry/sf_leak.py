import sys; sys.path.insert(0,sys.argv[1])
from rh5 import *
SCS=["1e-1","2e-1","5e-1","1e0","2e0","5e0","1e1"]
H={"v1_HF":"https://huggingface.co/datasets/polymathic-ai/shear_flow/resolve/main/data/{s}/shear_flow_Reynolds_{r}_Schmidt_{c}.hdf5",
   "v2_Flatiron":"https://users.flatironinstitute.org/~polymathic/data/the_well/datasets/shear_flow/data/{s}/shear_flow_Reynolds_{r}_Schmidt_{c}.hdf5"}
tot=0
for v,u in H.items():
    for re in ["1e5"]:
        D={}
        for s in ("train","test"):
            for c in SCS:
                f,rf=ropen(u.format(s=s,r=re,c=c)); g=f["scalars"]
                D[s,c]=[(float(a),int(b),int(d)) for a,b,d in zip(np.atleast_1d(g["width"][()]),np.atleast_1d(g["n_shear"][()]),np.atleast_1d(g["n_blobs"][()]))]
                y=f["dimensions/y"][:]; f.close(); tot+=rf.nbytes
        same=sum(len([t for t in D["test",c] if t in D["train",c]]) for c in SCS); n=sum(len(D["test",c]) for c in SCS)
        other=sum(len([t for t in D["test",c] if any(t in D["train",k] for k in SCS if k!=c)]) for c in SCS)
        print(v,"Re",re,"test n",n,"test IC in train at SAME Sc:",same,"| at OTHER Sc:",other,"| train per file",len(D["train","1e0"]),"unique",len(set(D["train","1e0"])),"| y range",y.min(),y.max())
print("bytes",tot)
