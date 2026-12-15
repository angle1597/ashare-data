import os, glob
ROOT=os.path.expanduser("~/workspace")
SKIP={"venv","venv-paper","expert-lane-B",".git","node_modules","__pycache__"}
hits=[]
for dp,dns,fns in os.walk(ROOT):
    dns[:]=[d for d in dns if d not in SKIP and not d.startswith("venv") and not d.startswith(".venv")]
    for f in fns:
        low=f.lower()
        if any(k in low for k in ["north","hsgt","mutual_stock"]) or "北向" in f:
            p=os.path.join(dp,f)
            # exclude scripts/logs/reports (not data)
            ext=os.path.splitext(f)[1].lower()
            hits.append((p,ext,os.path.getsize(p)))
data=[h for h in hits if h[1] in (".csv",".parquet",".pkl",".npz",".json",".xlsx",".gz")]
print(f"north_named_files_total={len(hits)}")
for p,e,s in sorted(hits): print(f"FILE {p} ext={e} bytes={s}")
print(f"north_data_files={len(data)}")
rows=0
for p,e,s in data:
    n="未核实"
    if e==".csv":
        with open(p,errors="ignore") as fh: n=max(0,sum(1 for _ in fh)-1)
        rows+=n
    print(f"DATA_ROWS {p} rows={n} bytes={s}")
print(f"north_data_rows_csv_sum={rows}")
for d in [".crawl-tmp/run/north/data",".crawl-tmp/fixes/run/north_q/data",".crawl-tmp/fixes/run/north_day/data"]:
    p=os.path.join(ROOT,d)
    files=os.listdir(p) if os.path.isdir(p) else []
    print(f"DIR {p} exists={os.path.isdir(p)} files={len(files)} {files}")
for log in [".crawl-tmp/run/north.log",".crawl-tmp/fixes/run/north_q.log"]:
    p=os.path.join(ROOT,log)
    txt=open(p,errors="ignore").read() if os.path.exists(p) else ""
    print(f"LOG {p} busy_count={txt.count('服务器繁忙')} code9701={'9701' in txt}")
print("quarterly_snapshot_files=0" if not data else f"quarterly_snapshot_files={len(data)}")
print("cross_with_62=未做(北向0行)" if not data else "cross_with_62=待交叉")
print("formal_pass=0")
