# Synthetic turbulence-like fields (k^-2 amplitude spectrum), one "shard" per variable; inner chunk = one frame.
import numpy as np, json, os
from compression import zstd
rng=np.random.default_rng(0); T=100; out={}
def field(N,seed,t):
    r=np.random.default_rng(seed); k=np.fft.fftfreq(N,1/N); kx=np.fft.rfftfreq(N,1/N); K=np.sqrt(k[:,None]**2+kx[None,:]**2); K[0,0]=1
    amp=K**-2.5*np.exp(-(K/(N/3))**4); ph=r.uniform(0,2*np.pi,amp.shape)+0.05*t*np.sqrt(K); f=np.fft.irfft2(amp*np.exp(1j*ph)*N*N,s=(N,N)); return (f/f.std()).astype("<f4")
def shuffle(b,size): a=np.frombuffer(b,np.uint8).reshape(-1,size); return a.T.tobytes()
for N in (64,128,256,512):
    frames={v:[field(N,s,t) for t in range(T if N<512 else 50)] for s,v in enumerate(("ref","pred","unc"))}
    for enc in ("f4raw","f4zstd","f2zstd","u8raw","u8zstd"):
        tot=0; idx={}
        for v,fs in frames.items():
            with open(f"{v}_{N}_{enc}.bin","wb") as fh:
                idx[v]=[]
                for a in fs:
                    if enc=="f4raw": b=a.tobytes()
                    elif enc=="f4zstd": b=zstd.compress(shuffle(a.tobytes(),4),1)
                    elif enc=="f2zstd": b=zstd.compress(shuffle(a.astype("<f2").tobytes(),2),1)
                    else:
                        q=np.clip((a+5)/10*255,0,255).astype(np.uint8).tobytes(); b=q if enc=="u8raw" else zstd.compress(q,1)
                    idx[v].append([fh.tell(),len(b)]); fh.write(b); tot+=len(b)
        out[f"{N}_{enc}"]={"N":N,"enc":enc,"T":len(fs),"bytes_per_frame_3fields":tot//len(fs),"idx":idx}
json.dump(out,open("manifest.json","w")); print({k:v["bytes_per_frame_3fields"] for k,v in out.items()})
