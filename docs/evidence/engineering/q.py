# Feasibility: SQLite lease queue, N worker processes, crash recovery through lease expiry. stdlib only.
import sqlite3, sys, os, time, json, subprocess, collections
DB=os.path.abspath("q.db")
def con():
    c=sqlite3.connect(DB,timeout=30,isolation_level=None); c.execute("pragma journal_mode=wal"); c.execute("pragma synchronous=full"); c.execute("pragma busy_timeout=30000"); return c
CLAIM="""update job set state='running', owner=?, lease_until=?, attempt=attempt+1 where id=(select id from job where state='queued' or (state='running' and lease_until<?) order by prio desc,id limit 1) returning id,attempt"""
def worker(wid,die_after):
    c=con(); n=0
    while True:
        now=time.time()
        c.execute("begin immediate"); r=c.execute(CLAIM,(wid,now+1.0,now)).fetchone(); c.execute("commit")
        if r is None:
            if c.execute("select count(*) from job where state!='done'").fetchone()[0]==0: break
            time.sleep(0.05); continue
        n+=1
        if die_after and n==die_after: os._exit(9)      # hard crash while holding a lease
        c.execute("insert into ev values(?,?,?,?)",(r[0],wid,r[1],time.time()))
        c.execute("update job set state='done' where id=? and owner=? and attempt=?",(r[0],wid,r[1]))
if len(sys.argv)>1: worker(sys.argv[1],int(sys.argv[2])); sys.exit()
for x in ("","-wal","-shm"):
    if os.path.exists(DB+x): os.remove(DB+x)
c=con(); c.execute("create table job(id integer primary key,state text,prio int,owner text,lease_until real,attempt int)"); c.execute("create table ev(job int,w text,attempt int,t real)")
N=2000; c.execute("begin"); c.executemany("insert into job values(?,'queued',0,null,0,0)",[(i,) for i in range(N)]); c.execute("commit")
t=time.time(); ps=[subprocess.Popen([sys.executable,"-I","q.py",f"w{i}",str(50 if i==0 else 0)]) for i in range(4)]
for p in ps: p.wait()
dt=time.time()-t
ev=c.execute("select job,count(*) from ev group by job").fetchall(); done=c.execute("select count(*) from job where state='done'").fetchone()[0]
print(json.dumps({"python":sys.version.split()[0],"sqlite":sqlite3.sqlite_version,"jobs":N,"done":done,"executed_once":sum(1 for e in ev if e[1]==1),"executed_more_than_once":sum(1 for e in ev if e[1]>1),"reclaimed_after_crash":c.execute("select count(*) from job where attempt>1").fetchone()[0],"exit_codes":[p.returncode for p in ps],"seconds":round(dt,2),"integrity":c.execute("pragma integrity_check").fetchone()[0]}))
c.close()
