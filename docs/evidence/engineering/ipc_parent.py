import subprocess,sys,json,time,os,numpy as np,tempfile,statistics as st
from multiprocessing import shared_memory
child=sys.argv[1]; MB=int(sys.argv[2]); d=sys.argv[3]
t0=time.perf_counter()
p=subprocess.Popen([child,"-I","-u","ipc_child.py"],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
hello=json.loads(p.stdout.readline()); spawn=time.perf_counter()-t0
def send(m): p.stdin.write((json.dumps(m)+"\n").encode()); p.stdin.flush()
def recv(): return json.loads(p.stdout.readline())
lat=[]
for _ in range(500):
    t=time.perf_counter(); send({"op":"ping"}); recv(); lat.append((time.perf_counter()-t)*1e6)
n=MB*2**20//4; shape=(MB,2**18); a=np.random.default_rng(0).standard_normal(shape,dtype=np.float32)
res={"parent":sys.version.split()[0],"child":hello,"spawn_to_hello_s":round(spawn,2),"ping_us_median":round(st.median(lat),1),"payload_MB_each_way":MB}
def rep(name,f,k=3):
    ts=[]
    for _ in range(k): t=time.perf_counter(); f(); ts.append(time.perf_counter()-t)
    best=min(ts); res[name]={"best_s":round(best,3),"GBps_roundtrip(2x payload)":round(2*MB/1024/best,2)}
def shm():
    s=shared_memory.SharedMemory(create=True,size=a.nbytes); o=shared_memory.SharedMemory(create=True,size=a.nbytes)
    np.ndarray(shape,np.float32,s.buf)[:]=a; send({"op":"shm","in":s.name,"out":o.name,"shape":shape}); r=recv(); b=np.ndarray(shape,np.float32,o.buf).copy(); s.close();o.close();s.unlink();o.unlink(); assert abs(r["v"]-2*a[-1,-1])<1e-6
rep("shared_memory_fresh",shm)
S=shared_memory.SharedMemory(create=True,size=a.nbytes); O=shared_memory.SharedMemory(create=True,size=a.nbytes)
def shm2():
    np.ndarray(shape,np.float32,S.buf)[:]=a; send({"op":"shm","in":S.name,"out":O.name,"shape":shape}); recv(); np.ndarray(shape,np.float32,O.buf).copy()
rep("shared_memory_reused_segment",shm2,4); S.close();O.close()
def npy():
    i=os.path.join(d,"in.npy"); o=os.path.join(d,"out.npy"); np.save(i,a); send({"op":"npy","in":i,"out":o}); r=recv(); b=np.array(np.load(o,mmap_mode="r")); del b; os.remove(i); os.remove(o)
rep("npy_files_mmap",npy)
def pipe():
    send({"op":"pipe","n":a.nbytes}); p.stdin.write(a.tobytes()); p.stdin.flush(); recv(); left=a.nbytes; buf=bytearray()
    while left: c=p.stdout.read(min(left,1<<22)); buf+=c; left-=len(c)
rep("stdin_stdout_raw",pipe)
send({"op":"quit"}); p.wait(); print(json.dumps(res,indent=1))
