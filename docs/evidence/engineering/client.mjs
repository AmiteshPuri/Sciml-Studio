import fs from "node:fs"; import http from "node:http"; import zlib from "node:zlib";
const port=process.argv[2], label=process.argv[3]; const M=JSON.parse(fs.readFileSync("manifest.json"));
const agent=new http.Agent({keepAlive:true,maxSockets:6});
const get=(n,a,l)=>new Promise((ok,no)=>{const r=http.get({host:"127.0.0.1",port,path:"/"+n,agent,headers:{Range:`bytes=${a}-${a+l-1}`}},s=>{const c=[];s.on("data",d=>c.push(d));s.on("end",()=>s.statusCode===206?ok(Buffer.concat(c)):no(new Error("status "+s.statusCode)))});r.on("error",no)});
const unshuffle=(b,sz)=>{const n=b.length/sz,o=new Uint8Array(b.length);for(let j=0;j<sz;j++){const base=j*n;for(let i=0;i<n;i++)o[i*sz+j]=b[base+i]}return o};
const dec=(b,enc)=>{if(enc==="f4raw")return new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length));if(enc==="u8raw")return b;const u=zlib.zstdDecompressSync(b);if(enc==="u8zstd")return u;const s=unshuffle(u,enc==="f4zstd"?4:2);return enc==="f4zstd"?new Float32Array(s.buffer):new Float16Array(s.buffer)};
const rows=[];
for(const [k,v] of Object.entries(M)){ if(v.N===64&&v.enc!=="f4zstd"&&v.enc!=="f4raw")continue;
  let tf=0,td=0,bytes=0;const t0=performance.now();const reps=2;
  for(let r=0;r<reps;r++)for(let t=0;t<v.T;t++){const a=performance.now();const bufs=await Promise.all(["ref","pred","unc"].map(n=>get(`${n}_${v.N}_${v.enc}.bin`,...v.idx[n][t])));const b=performance.now();const arr=bufs.map(x=>dec(x,v.enc));if(v.enc.startsWith("f")){const e=new Float32Array(arr[0].length);const p=arr[1],q=arr[0];for(let i=0;i<e.length;i++)e[i]=p[i]-q[i];}td+=performance.now()-b;tf+=b-a;bytes+=bufs.reduce((s,x)=>s+x.length,0)}
  const n=v.T*reps,tot=performance.now()-t0;rows.push({field:v.N+"^2",enc:v.enc,KB_per_frame:+(bytes/n/1024).toFixed(1),fetch_ms:+(tf/n).toFixed(2),decode_ms:+(td/n).toFixed(2),fps_serial:+(1000*n/tot).toFixed(0),MBps:+(bytes/1e6/(tot/1000)).toFixed(0)})}
console.log("## "+label);console.table(rows);
process.exit(0)
