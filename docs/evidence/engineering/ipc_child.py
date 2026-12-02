import sys, json, time, numpy as np
from multiprocessing import shared_memory
out=sys.stdout; inp=sys.stdin
print(json.dumps({"hello":sys.version.split()[0],"numpy":np.__version__}),flush=True)
for line in inp:
    m=json.loads(line); t=time.perf_counter()
    if m["op"]=="ping": r={}
    elif m["op"]=="shm":
        s=shared_memory.SharedMemory(name=m["in"]); a=np.ndarray(m["shape"],np.float32,s.buf); o=shared_memory.SharedMemory(name=m["out"]); b=np.ndarray(m["shape"],np.float32,o.buf)
        np.multiply(a,2.0,out=b); r={"v":float(b[-1,-1])}; del a,b; s.close(); o.close()
    elif m["op"]=="npy":
        a=np.load(m["in"],mmap_mode="r"); b=np.lib.format.open_memmap(m["out"],mode="w+",dtype=np.float32,shape=a.shape); np.multiply(a,2.0,out=b); r={"v":float(b[-1,-1])}; b.flush() if m.get("flush") else None; del a,b
    elif m["op"]=="pipe":
        n=m["n"]; raw=sys.stdin.buffer.read(n); a=np.frombuffer(raw,np.float32)*2.0; r={"v":float(a[-1])}
        print(json.dumps({**r,"child_s":time.perf_counter()-t}),flush=True); sys.stdout.buffer.write(a.tobytes()); sys.stdout.buffer.flush(); continue
    elif m["op"]=="quit": break
    print(json.dumps({**r,"child_s":time.perf_counter()-t}),flush=True)
