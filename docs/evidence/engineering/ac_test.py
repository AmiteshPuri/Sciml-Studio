# AppContainer probe: no admin, no profile registration; SID derived from a throwaway name. ACL grants only on scratch copies.
import ctypes as C, ctypes.wintypes as W, os, sys, json, subprocess, socket, threading
import sandbox_test3 as S
k=S.k; ue=S.ue; adv=S.adv
name="probe.scratch.appcontainer"
p=C.c_void_p(); hr=ue.DeriveAppContainerSidFromAppContainerName(name,C.byref(p)); assert hr==0, hex(hr&0xffffffff)
sidstr=S.sidstr(p)
here=os.getcwd(); pyroot=os.path.join(here,"ac_py"); outdir=os.path.join(here,"sb_out")
R={"sid":sidstr}
def ic(*a): 
    r=subprocess.run(["icacls",*a],capture_output=True,text=True); return r.returncode
R["grant_py"]=ic(pyroot,"/grant",f"*{sidstr}:(OI)(CI)RX","/T","/Q")
R["grant_out"]=ic(outdir,"/grant",f"*{sidstr}:(OI)(CI)M")
R["grant_probe"]=ic(os.path.join(here,"probe2.py"),"/grant",f"*{sidstr}:R")
srv=socket.socket(); srv.bind(("127.0.0.1",0)); srv.listen(5)
threading.Thread(target=lambda:[srv.accept() for _ in range(20)],daemon=True).start()
from multiprocessing import shared_memory
shm=shared_memory.SharedMemory(create=True,size=4096)
env=dict(os.environ); env.update(PROBE_HOME=os.path.expanduser("~"),PROBE_OUT=outdir,PROBE_NOACCESS=os.path.join(here,"sb_noaccess"),PROBE_PORT=str(srv.getsockname()[1]),PROBE_SHM=shm.name)
env["TEMP"]=env["TMP"]=outdir
py=os.path.join(pyroot,"python.exe")
try: R["appcontainer_no_caps"]=S.run(py,["-I",os.path.join(here,"probe2.py")],env,ac=p,timeout=60000)
except Exception as e: R["appcontainer_no_caps"]=repr(e)
try: R["same_copy_normal"]=S.run(py,["-I",os.path.join(here,"probe2.py")],env,timeout=60000)
except Exception as e: R["same_copy_normal"]=repr(e)
ic(pyroot,"/remove",f"*{sidstr}","/T","/Q"); ic(outdir,"/remove",f"*{sidstr}"); ic(os.path.join(here,"probe2.py"),"/remove",f"*{sidstr}")
print(json.dumps(R,indent=1)); shm.close()
