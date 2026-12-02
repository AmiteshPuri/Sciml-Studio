import ctypes as C, ctypes.wintypes as W, subprocess, sys, os, json, msvcrt, socket, threading, uuid
from multiprocessing import shared_memory
adv = C.WinDLL("advapi32", use_last_error=True); k = C.WinDLL("kernel32", use_last_error=True); ue = C.WinDLL("userenv", use_last_error=True)

class SI(C.Structure):
    _fields_ = [("cb", W.DWORD), ("r", W.LPWSTR), ("d", W.LPWSTR), ("t", W.LPWSTR), ("X", W.DWORD), ("Y", W.DWORD), ("XS", W.DWORD), ("YS", W.DWORD), ("XC", W.DWORD), ("YC", W.DWORD), ("FA", W.DWORD), ("F", W.DWORD), ("sw", W.WORD), ("cb2", W.WORD), ("lp2", C.c_void_p), ("i", W.HANDLE), ("o", W.HANDLE), ("e", W.HANDLE)]
class SIX(C.Structure): _fields_ = [("s", SI), ("l", C.c_void_p)]
class PI(C.Structure): _fields_ = [("p", W.HANDLE), ("t", W.HANDLE), ("pid", W.DWORD), ("tid", W.DWORD)]
class SA(C.Structure): _fields_ = [("sid", C.c_void_p), ("a", W.DWORD)]
class TML(C.Structure): _fields_ = [("l", SA)]
class SC(C.Structure): _fields_ = [("sid", C.c_void_p), ("caps", C.c_void_p), ("n", W.DWORD), ("r", W.DWORD)]

k.GetCurrentProcess.restype = W.HANDLE
adv.OpenProcessToken.argtypes = [W.HANDLE, W.DWORD, C.POINTER(W.HANDLE)]
adv.DuplicateTokenEx.argtypes = [W.HANDLE, W.DWORD, C.c_void_p, C.c_int, C.c_int, C.POINTER(W.HANDLE)]
adv.SetTokenInformation.argtypes = [W.HANDLE, C.c_int, C.c_void_p, W.DWORD]
adv.CreateProcessAsUserW.argtypes = [W.HANDLE, W.LPCWSTR, W.LPWSTR, C.c_void_p, C.c_void_p, W.BOOL, W.DWORD, C.c_void_p, W.LPCWSTR, C.c_void_p, C.c_void_p]
k.CreateProcessW.argtypes = [W.LPCWSTR, W.LPWSTR, C.c_void_p, C.c_void_p, W.BOOL, W.DWORD, C.c_void_p, W.LPCWSTR, C.c_void_p, C.c_void_p]
k.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]; k.TerminateProcess.argtypes = [W.HANDLE, C.c_uint]; k.GetExitCodeProcess.argtypes = [W.HANDLE, C.POINTER(W.DWORD)]
k.InitializeProcThreadAttributeList.argtypes = [C.c_void_p, W.DWORD, W.DWORD, C.POINTER(C.c_size_t)]
k.UpdateProcThreadAttribute.argtypes = [C.c_void_p, W.DWORD, C.c_size_t, C.c_void_p, C.c_size_t, C.c_void_p, C.c_void_p]
adv.ConvertStringSidToSidW.argtypes = [W.LPCWSTR, C.POINTER(C.c_void_p)]; adv.ConvertSidToStringSidW.argtypes = [C.c_void_p, C.POINTER(W.LPWSTR)]
adv.CreateRestrictedToken.argtypes = [W.HANDLE, W.DWORD, W.DWORD, C.c_void_p, W.DWORD, C.c_void_p, W.DWORD, C.c_void_p, C.POINTER(W.HANDLE)]
adv.GetTokenInformation.argtypes = [W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.POINTER(W.DWORD)]
ue.DeriveAppContainerSidFromAppContainerName.argtypes = [W.LPCWSTR, C.POINTER(C.c_void_p)]

def sid(s):
    p = C.c_void_p(); assert adv.ConvertStringSidToSidW(s, C.byref(p)), C.get_last_error(); return p
def sidstr(p):
    s = W.LPWSTR(); adv.ConvertSidToStringSidW(p, C.byref(s)); return s.value
def tok():
    h = W.HANDLE(); assert adv.OpenProcessToken(k.GetCurrentProcess(), 0x000F01FF, C.byref(h)), C.get_last_error(); return h
def low():
    d = W.HANDLE(); assert adv.DuplicateTokenEx(tok(), 0x02000000, None, 2, 1, C.byref(d)), C.get_last_error()
    t = TML(); t.l.sid = sid("S-1-16-4096"); t.l.a = 0x20
    assert adv.SetTokenInformation(d, 25, C.byref(t), C.sizeof(t) + 12), C.get_last_error(); return d
def logon_sid():
    n = W.DWORD(); h = tok(); adv.GetTokenInformation(h, 28, None, 0, C.byref(n)); b = C.create_string_buffer(n.value)
    assert adv.GetTokenInformation(h, 28, b, n, C.byref(n)), C.get_last_error()
    arr = C.cast(C.byref(b, C.sizeof(C.c_void_p)), C.POINTER(SA)); return sidstr(arr[0].sid)
def wrestricted(syn):
    L = [sid("S-1-1-0"), sid(logon_sid()), sid(syn)]; a = (SA * 3)()
    for i, x in enumerate(L): a[i].sid = x; a[i].a = 0
    h = W.HANDLE(); assert adv.CreateRestrictedToken(tok(), 0x1 | 0x8, 0, None, 0, None, 3, a, C.byref(h)), C.get_last_error(); return h
def run(py, args, env, token=None, ac=None, timeout=90000, caps=None):
    r, w = os.pipe(); hw = msvcrt.get_osfhandle(w); os.set_handle_inheritable(hw, True)
    e = "".join(f"{a}={b}\0" for a, b in sorted(env.items(), key=lambda x: x[0].upper())) + "\0"; eb = C.create_unicode_buffer(e, len(e))
    six = SIX(); si = six.s; si.cb = C.sizeof(SIX); si.F = 0x100; si.o = hw; si.e = hw; si.i = None; pi = PI()
    cmd = C.create_unicode_buffer('"%s" ' % py + " ".join(args)); flags = 0x400 | 0x8
    if ac:
        n = C.c_size_t(); k.InitializeProcThreadAttributeList(None, 1, 0, C.byref(n)); lst = C.create_string_buffer(n.value)
        assert k.InitializeProcThreadAttributeList(lst, 1, 0, C.byref(n)), C.get_last_error()
        sc = SC(ac, None, 0, 0)
        assert k.UpdateProcThreadAttribute(lst, 0, 0x20009, C.byref(sc), C.sizeof(sc), None, None), C.get_last_error()
        six.l = C.cast(lst, C.c_void_p); flags |= 0x80000
        ok = k.CreateProcessW(None, cmd, None, None, True, flags, eb, os.getcwd(), C.byref(six), C.byref(pi))
    else:
        si.cb = C.sizeof(SI)
        ok = adv.CreateProcessAsUserW(token, None, cmd, None, None, True, flags, eb, os.getcwd(), C.byref(six), C.byref(pi)) if token else k.CreateProcessW(None, cmd, None, None, True, flags, eb, os.getcwd(), C.byref(six), C.byref(pi))
    err = C.get_last_error(); os.close(w)
    if not ok:
        os.close(r); return {"launch": f"FAIL winerror {err} {C.FormatError(err)}"}
    if k.WaitForSingleObject(pi.p, timeout) != 0: k.TerminateProcess(pi.p, 1)
    out = b""
    while True:
        c = os.read(r, 65536)
        if not c: break
        out += c
    c = W.DWORD(); k.GetExitCodeProcess(pi.p, C.byref(c)); os.close(r)
    t = out.decode(errors="replace").strip().splitlines()
    try: return json.loads(t[-1])
    except Exception: return {"exit": hex(c.value), "out": "\n".join(t)[-400:]}

if __name__ == "__main__":
    py = sys.executable; here = os.getcwd(); outdir = os.path.join(here, "sb_out"); os.makedirs(outdir, exist_ok=True)
    srv = socket.socket(); srv.bind(("127.0.0.1", 0)); srv.listen(5)
    threading.Thread(target=lambda: [srv.accept() for _ in range(20)], daemon=True).start()
    shm = shared_memory.SharedMemory(create=True, size=4096)
    env = dict(os.environ); env.update(PROBE_HOME=os.path.expanduser("~"), PROBE_OUT=outdir, PROBE_NOACCESS=os.path.join(here,"sb_noaccess"), PROBE_PORT=str(srv.getsockname()[1]), PROBE_SHM=shm.name)
    syn = "S-1-5-21-" + "-".join(str((uuid.uuid4().int >> i) & 0x7fffffff) for i in (0, 32, 64)) + "-5001"
    R = {}
    which = sys.argv[1:] or ["normal", "low", "wr"]
    if "normal" in which: R["normal"] = run(py, ["-I", "probe2.py", "torch"], env)
    if "low" in which: R["low_integrity"] = run(py, ["-I", "probe2.py", "torch"], env, token=low())
    if "wr" in which:
        subprocess.run(["icacls", outdir, "/grant", f"*{syn}:(OI)(CI)M"], capture_output=True)
        R["write_restricted_token"] = run(py, ["-I", "probe2.py", "torch"], env, token=wrestricted(syn))
        subprocess.run(["icacls", outdir, "/remove", f"*{syn}"], capture_output=True)
    print(json.dumps(R, indent=1)); shm.close()
