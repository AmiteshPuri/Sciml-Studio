import torch, json
R={"torch":torch.__version__}; f,t=torch.cuda.mem_get_info(); R["free_MB"],R["total_MB"]=f>>20,t>>20
torch.cuda.set_per_process_memory_fraction(0.1)
try: x=torch.empty(1200*2**20,dtype=torch.uint8,device="cuda"); R["cap_0.1"]="NOT enforced"
except torch.cuda.OutOfMemoryError as e: R["cap_0.1"]="enforced: OutOfMemoryError before allocation; "+str(e)[:150]
torch.cuda.set_per_process_memory_fraction(1.0)
torch.cuda.reset_peak_memory_stats(); x=torch.randn(16,32,256,256,device="cuda"); y=torch.fft.rfft2(x); R["peak_alloc_MB"]=torch.cuda.max_memory_allocated()>>20; R["peak_reserved_MB"]=torch.cuda.max_memory_reserved()>>20
f2,_=torch.cuda.mem_get_info(); R["device_used_delta_MB"]=(f-f2)>>20; R["cuda_context_overhead_MB_estimate"]=R["device_used_delta_MB"]-R["peak_reserved_MB"]
print(json.dumps(R,indent=1))
