import os,time,json,shutil,sys,numpy as np
root=sys.argv[1]; res={}
rng=np.random.default_rng(0)
def bench(nfiles,kb):
    d=os.path.join(root,f"f_{nfiles}_{kb}"); os.makedirs(d,exist_ok=True); data=rng.bytes(kb*1024)
    t=time.perf_counter()
    for i in range(nfiles):
        # same pattern as an atomic store write: temp name then replace
        q=os.path.join(d,f"{i}.partial"); 
        with open(q,"wb") as f: f.write(data)
        os.replace(q,os.path.join(d,str(i)))
    w=time.perf_counter()-t
    t=time.perf_counter(); n=sum(1 for e in os.scandir(d) if e.stat()); s=time.perf_counter()-t
    t=time.perf_counter()
    for i in range(nfiles):
        with open(os.path.join(d,str(i)),"rb") as f: f.read()
    r=time.perf_counter()-t
    t=time.perf_counter(); shutil.rmtree(d); x=time.perf_counter()-t
    tot=nfiles*kb/1024
    return dict(total_MB=round(tot),write_s=round(w,2),write_MBps=round(tot/w,1),scan_s=round(s,2),read_s=round(r,2),read_MBps=round(tot/r,1),delete_s=round(x,2),us_per_file_write=round(w/nfiles*1e6))
res["10000 x 32 KiB (unsharded small chunks)"]=bench(10000,32)
res["2500 x 128 KiB"]=bench(2500,128)
res["20 x 16 MiB (shards)"]=bench(20,16384)
# single file with 32 KiB random-access reads = reading inner chunks out of a shard
p=os.path.join(root,"one.bin"); t=time.perf_counter()
with open(p,"wb") as f:
    for _ in range(20): f.write(rng.bytes(16*2**20))
w=time.perf_counter()-t; idx=rng.permutation(10000); t=time.perf_counter()
with open(p,"rb",buffering=0) as f:
    for i in idx: f.seek(int(i)*32768); f.read(32768)
r=time.perf_counter()-t; os.remove(p)
res["one 320 MiB file, 10000 random 32 KiB reads"]=dict(write_s=round(w,2),read_s=round(r,2),read_MBps=round(312.5/r,1))
print(json.dumps(res,indent=1))
