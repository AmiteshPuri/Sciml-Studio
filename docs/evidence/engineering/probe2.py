import sys, os, json, socket, ctypes as C, time
r = {"python": sys.version.split()[0]}
# 1 CUDA through the driver only (no torch)
try:
    n = C.WinDLL("nvcuda.dll")
    def ck(x, w):
        if x: raise RuntimeError(f"{w} -> {x}")
    ck(n.cuInit(0), "cuInit"); d = C.c_int(); ck(n.cuDeviceGet(C.byref(d), 0), "cuDeviceGet")
    ctx = C.c_void_p(); ck(n.cuCtxCreate_v2(C.byref(ctx), 0, d), "cuCtxCreate")
    p = C.c_ulonglong(); N = 64 * 2**20
    ck(n.cuMemAlloc_v2(C.byref(p), C.c_size_t(N)), "cuMemAlloc")
    ck(n.cuMemsetD32_v2(p, C.c_uint(0x3F800000), C.c_size_t(N // 4)), "cuMemset")
    buf = (C.c_float * 4)(); ck(n.cuMemcpyDtoH_v2(buf, p, C.c_size_t(16)), "cuMemcpyDtoH")
    ck(n.cuMemFree_v2(p), "free"); ck(n.cuCtxDestroy_v2(ctx), "ctxDestroy")
    r["cuda_driver"] = "OK " + str(list(buf))
except Exception as e:
    r["cuda_driver"] = f"FAIL {type(e).__name__}: {e}"
# 2 torch, if asked
if "torch" in sys.argv:
    try:
        import torch
        x = torch.randn(256, 256, 64, device="cuda"); y = torch.fft.rfft2(x.movedim(-1, 0))
        r["torch"] = f"OK {torch.__version__} fft {float(y.abs().mean()):.3f}"
    except Exception as e:
        r["torch"] = f"FAIL {type(e).__name__}: {str(e)[:160]}"
# 3 what can it touch (names only, no content is read or printed)
def attempt(f):
    try: f(); return "allowed"
    except Exception as e: return f"denied ({type(e).__name__})"
home = os.environ.get("PROBE_HOME", "")
def wr():
    q = os.path.join(os.environ.get("PROBE_NOACCESS",""), "probe.tmp"); open(q, "w").close(); os.remove(q)
r["write_user_profile"] = attempt(wr)
r["list_user_documents"] = attempt(lambda: os.listdir(os.path.join(home, "Documents")))
r["list_user_home"] = attempt(lambda: os.listdir(home))
out = os.environ.get("PROBE_OUT", "")
r["write_granted_outdir"] = attempt(lambda: open(os.path.join(out, "x.txt"), "w").close())
def net(h, p):
    s = socket.create_connection((h, p), timeout=4); s.close()
r["tcp_internet"] = attempt(lambda: net("1.1.1.1", 443))
r["tcp_loopback"] = attempt(lambda: net("127.0.0.1", int(os.environ.get("PROBE_PORT", "1"))))
try:
    from multiprocessing import shared_memory
    s = shared_memory.SharedMemory(name=os.environ["PROBE_SHM"]); r["open_parent_shm"] = "allowed"
    s.close()
except Exception as e:
    r["open_parent_shm"] = f"denied ({type(e).__name__}: {str(e)[:60]})"
print(json.dumps(r), flush=True)
