# Feasibility: supervise a process tree with a Windows Job Object, no admin, stdlib+ctypes only.
import ctypes as C, ctypes.wintypes as W, subprocess, sys, time, os, json
k=C.WinDLL("kernel32",use_last_error=True)
class BASIC(C.Structure): _fields_=[("PerProcessUserTimeLimit",C.c_int64),("PerJobUserTimeLimit",C.c_int64),("LimitFlags",W.DWORD),("MinWS",C.c_size_t),("MaxWS",C.c_size_t),("ActiveProcessLimit",W.DWORD),("Affinity",C.c_size_t),("PriorityClass",W.DWORD),("SchedulingClass",W.DWORD)]
class IOC(C.Structure): _fields_=[(n,C.c_uint64) for n in "a b c d e f".split()]
class EXT(C.Structure): _fields_=[("Basic",BASIC),("Io",IOC),("ProcessMemoryLimit",C.c_size_t),("JobMemoryLimit",C.c_size_t),("PeakProcessMemoryUsed",C.c_size_t),("PeakJobMemoryUsed",C.c_size_t)]
KILL=0x2000; JOBMEM=0x200
k.CreateJobObjectW.restype=W.HANDLE; k.OpenProcess.restype=W.HANDLE
k.SetInformationJobObject.argtypes=[W.HANDLE,C.c_int,C.c_void_p,W.DWORD]
k.QueryInformationJobObject.argtypes=[W.HANDLE,C.c_int,C.c_void_p,W.DWORD,C.c_void_p]
k.AssignProcessToJobObject.argtypes=[W.HANDLE,W.HANDLE]; k.CloseHandle.argtypes=[W.HANDLE]
def job(mem=None):
    h=k.CreateJobObjectW(None,None); e=EXT(); e.Basic.LimitFlags=KILL|(JOBMEM if mem else 0); e.JobMemoryLimit=mem or 0
    assert k.SetInformationJobObject(h,9,C.byref(e),C.sizeof(e)),C.get_last_error(); return h
def alive(pid):
    h=k.OpenProcess(0x1000,False,pid)
    if not h: return False
    c=W.DWORD(); k.GetExitCodeProcess(W.HANDLE(h),C.byref(c)); k.CloseHandle(h); return c.value==259
py=sys.argv[1]
tree="import subprocess,sys,time,os;p=subprocess.Popen([sys.executable,'-c','import subprocess,sys,time,os;q=subprocess.Popen([sys.executable,\"-c\",\"import time;time.sleep(60)\"]);print(q.pid,flush=True);time.sleep(60)'],stdout=subprocess.PIPE,text=True);print(os.getpid(),p.pid,p.stdout.readline().strip(),flush=True);time.sleep(60)"
out={}
# A: plain terminate() of parent only
p=subprocess.Popen([py,"-c",tree],stdout=subprocess.PIPE,text=True); pids=[int(x) for x in p.stdout.readline().split()]
p.terminate(); p.wait(); time.sleep(0.5); out["A_terminate_only_survivors"]=[alive(x) for x in pids]
for x in pids: subprocess.run(["taskkill","/PID",str(x),"/F"],capture_output=True)
# B: job object; suspended start then assign, so no child escapes
h=job(); p=subprocess.Popen([py,"-c",tree],stdout=subprocess.PIPE,text=True,creationflags=0x4)
assert k.AssignProcessToJobObject(h,int(p._handle)),C.get_last_error()
nt=C.WinDLL("ntdll"); nt.NtResumeProcess.argtypes=[W.HANDLE]; nt.NtResumeProcess(int(p._handle))
pids=[int(x) for x in p.stdout.readline().split()]; before=[alive(x) for x in pids]
t=time.perf_counter(); k.CloseHandle(h); p.wait(); out["B_job_before"]=before; out["B_kill_ms"]=round((time.perf_counter()-t)*1e3,1); time.sleep(0.3); out["B_job_after_close_survivors"]=[alive(x) for x in pids]
# C: supervisor dies hard -> children die (handle closed by kernel)
sup=f"import sys;sys.argv=['x',{py!r}];exec(open({os.path.abspath(__file__)!r}).read().split('py=sys.argv[1]')[0]);h=job();p=subprocess.Popen([{py!r},'-c','import time;time.sleep(60)'],creationflags=4);k.AssignProcessToJobObject(h,int(p._handle));C.WinDLL('ntdll').NtResumeProcess(W.HANDLE(int(p._handle)));print(p.pid,flush=True);time.sleep(60)"
s=subprocess.Popen([py,"-c",sup],stdout=subprocess.PIPE,text=True); cp=int(s.stdout.readline()); a=alive(cp); s.kill(); s.wait(); time.sleep(0.5); out["C_worker_alive_before_after_supervisor_kill"]=[a,alive(cp)]
# D: memory cap 600 MB -> MemoryError in child, host untouched
h=job(600*2**20); p=subprocess.Popen([py,"-c","b=[]\ntry:\n  for i in range(40): b.append(bytearray(50*2**20))\n  print('no limit')\nexcept MemoryError: print('MemoryError at',len(b)*50,'MB')"],stdout=subprocess.PIPE,text=True,creationflags=0x4)
k.AssignProcessToJobObject(h,int(p._handle)); nt.NtResumeProcess(int(p._handle)); out["D_mem_cap"]=p.communicate()[0].strip()
e=EXT(); k.QueryInformationJobObject(h,9,C.byref(e),C.sizeof(e),None); out["D_peak_job_mb"]=round(e.PeakJobMemoryUsed/2**20); k.CloseHandle(h)
out["admin"]=bool(C.windll.shell32.IsUserAnAdmin()); out["python"]=sys.version.split()[0]
print(json.dumps(out,indent=1))
