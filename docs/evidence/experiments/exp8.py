"""NTFS small-file cost vs one sharded file: how prediction artifacts should be stored on this machine. Writes only inside the scratchpad, then deletes."""
import os, time, json, shutil, numpy as np, sqlite3
root = os.path.abspath("io_test"); shutil.rmtree(root, ignore_errors=True); os.makedirs(root)
blob = np.random.default_rng(0).standard_normal(2048, dtype=np.float32).tobytes()   # 8 KB, the size of one gzip'd 64x64 chunk
n = 4000; out = {}
d = os.path.join(root, "many"); os.makedirs(d)
t = time.time()
for i in range(n):
    with open(os.path.join(d, f"{i}"), "wb") as f: f.write(blob)
out["small_files_write_per_s"] = n / (time.time() - t)
t = time.time()
for i in range(n):
    with open(os.path.join(d, f"{i}"), "rb") as f: f.read()
out["small_files_read_per_s"] = n / (time.time() - t)
t = time.time(); shutil.rmtree(d); out["small_files_delete_per_s"] = n / (time.time() - t)
t = time.time()
with open(os.path.join(root, "one"), "wb") as f:
    for i in range(n): f.write(blob)
out["one_file_write_records_per_s"] = n / (time.time() - t)
out["files_if_dataset_converted_chunk_for_chunk"] = 216000
out["est_seconds_to_write_216k_small_files"] = 216000 / out["small_files_write_per_s"]
con = sqlite3.connect(os.path.join(root, "q.db")); out["sqlite_version"] = sqlite3.sqlite_version
con.execute("pragma journal_mode=wal"); con.execute("create table t(a)")
t = time.time()
for i in range(500):
    with con: con.execute("insert into t values(?)", (i,))
out["sqlite_wal_commits_per_s"] = 500 / (time.time() - t); con.close()
shutil.rmtree(root); json.dump(out, open("exp8.json", "w"), indent=1); print(json.dumps(out, indent=1))
