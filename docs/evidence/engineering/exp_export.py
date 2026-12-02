import torch, sys, json, os, time, zipfile
R={"torch":torch.__version__,"py":sys.version.split()[0],"cuda":torch.cuda.is_available()}
class Spec(torch.nn.Module):
    def __init__(s,c,m):
        super().__init__(); s.m=m; s.w1=torch.nn.Parameter(torch.randn(c,c,m,m,dtype=torch.cfloat)/c); s.w2=torch.nn.Parameter(torch.randn(c,c,m,m,dtype=torch.cfloat)/c)
    def forward(s,x):
        B,C,H,W=x.shape; f=torch.fft.rfft2(x); o=torch.zeros(B,C,H,W//2+1,dtype=torch.cfloat,device=x.device)
        o[:,:,:s.m,:s.m]=torch.einsum("bixy,ioxy->boxy",f[:,:,:s.m,:s.m],s.w1); o[:,:,-s.m:,:s.m]=torch.einsum("bixy,ioxy->boxy",f[:,:,-s.m:,:s.m],s.w2)
        return torch.fft.irfft2(o,s=(H,W))
class FNO(torch.nn.Module):
    def __init__(s,c=16,m=8):
        super().__init__(); s.a=torch.nn.Conv2d(3,c,1); s.s=torch.nn.ModuleList([Spec(c,m) for _ in range(2)]); s.k=torch.nn.ModuleList([torch.nn.Conv2d(c,c,1) for _ in range(2)]); s.b=torch.nn.Conv2d(c,1,1)
    def forward(s,x):
        x=s.a(x)
        for a,b in zip(s.s,s.k): x=torch.nn.functional.gelu(a(x)+b(x))
        return s.b(x)
class MP(torch.nn.Module): # scatter-style message passing without PyG
    def __init__(s,c=16): super().__init__(); s.e=torch.nn.Linear(2*c,c); s.n=torch.nn.Linear(2*c,c)
    def forward(s,h,ei):
        m=s.e(torch.cat([h[ei[0]],h[ei[1]]],-1)); agg=torch.zeros_like(h).index_add_(0,ei[1],m); return s.n(torch.cat([h,agg],-1))
dev="cuda" if R["cuda"] else "cpu"; torch.manual_seed(0)
m=FNO().to(dev).eval(); x=torch.randn(2,3,64,64,device=dev)
with torch.no_grad(): y=m(x)
try:
    B=torch.export.Dim("B",min=1,max=64); ep=torch.export.export(m,(x,),dynamic_shapes={"x":{0:B}}); torch.export.save(ep,"fno.pt2"); ep2=torch.export.load("fno.pt2")
    with torch.no_grad(): z=ep2.module()(x); z5=ep2.module()(torch.cat([x,x,x[:1]]))
    R["fno_export"]=f"OK reload maxdiff={float((z-y).abs().max()):.2e} dynB out={tuple(z5.shape)}"; R["fno_pt2_bytes"]=os.path.getsize("fno.pt2"); R["fno_pt2_members"]=[n for n in zipfile.ZipFile("fno.pt2").namelist()][:14]
except Exception as e: R["fno_export"]=f"FAIL {type(e).__name__}: {str(e)[:300]}"
try:
    H=torch.export.Dim("H",min=32,max=256); W=torch.export.Dim("W",min=32,max=256); ep=torch.export.export(m,(x,),dynamic_shapes={"x":{2:H,3:W}}); 
    with torch.no_grad(): R["fno_export_dynamic_resolution"]="OK "+str(tuple(ep.module()(torch.randn(2,3,96,96,device=dev)).shape))
except Exception as e: R["fno_export_dynamic_resolution"]=f"FAIL {type(e).__name__}: {str(e)[:260]}"
try:
    h=torch.randn(50,16,device=dev); ei=torch.randint(0,50,(2,200),device=dev); g=MP().to(dev).eval(); N=torch.export.Dim("N",min=2,max=10000); E=torch.export.Dim("E",min=2,max=100000)
    ep=torch.export.export(g,(h,ei),dynamic_shapes={"h":{0:N},"ei":{1:E}})
    with torch.no_grad(): R["gnn_index_add_export"]="OK "+str(tuple(ep.module()(torch.randn(70,16,device=dev),torch.randint(0,70,(2,333),device=dev)).shape))
except Exception as e: R["gnn_index_add_export"]=f"FAIL {type(e).__name__}: {str(e)[:260]}"
try:
    t=time.time(); p=torch._inductor.aoti_compile_and_package(torch.export.export(m,(x,)),package_path=os.path.join(os.getcwd(),"fno_aoti.pt2")); a=torch._inductor.aoti_load_package(p)
    with torch.no_grad(): z=a(x)
    R["fno_aoti"]=f"OK {time.time()-t:.0f}s maxdiff={float((z-y).abs().max()):.2e}"; R["fno_aoti_members"]=[n for n in zipfile.ZipFile(p).namelist()][:20]
except Exception as e: R["fno_aoti"]=f"FAIL {type(e).__name__}: {str(e)[:400]}"
try:
    import safetensors, safetensors.torch as st
    st.save_file({k:v for k,v in m.state_dict().items()},"fno.safetensors"); q=st.load_file("fno.safetensors"); R["safetensors"]=f"OK {safetensors.__version__} dtypes={sorted({str(v.dtype) for v in q.values()})}"
except Exception as e: R["safetensors"]=f"FAIL {type(e).__name__}: {str(e)[:200]}"
for f in ("fno.pt2","fno_aoti.pt2","fno.safetensors"):
    if os.path.exists(f): os.remove(f)
print(json.dumps(R,indent=1))
