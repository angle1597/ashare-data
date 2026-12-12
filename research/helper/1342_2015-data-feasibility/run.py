#!/usr/bin/env python3
"""1342 2015压力数据可行性:只读盘点本地日线源覆盖,不联网不爬取。"""
import os, sys, glob, json, csv, re
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np
H=os.path.expanduser("~")
def npz_info(p):
    try:
        z=np.load(p, allow_pickle=True)
        out=[f"{p} sizeMB={os.path.getsize(p)/1e6:.1f} keys={list(z.files)}"]
        for k in z.files:
            a=z[k]
            extra=""
            if k.lower() in ("dates","date","days") or (a.dtype.kind in "US" and a.size and re.match(r"\d{4}",str(a.flat[0]))):
                extra=f" range={a.flat[0]}..{a.flat[-1]}"
            if a.dtype.kind=="f" and a.ndim==2:
                extra=f" nonnan_firstcol={int(np.isfinite(a[:,0]).sum())} nonnan_lastcol={int(np.isfinite(a[:,-1]).sum())}"
            out.append(f"  {k} shape={a.shape} dtype={a.dtype}{extra}")
        return out
    except Exception as e:
        return [f"{p} ERR {e}"]
print("== A npz panels ==")
for pat in ["workspace/18w-work/data/*.npz","workspace/helper942/*.npz","workspace/ashare-data/research/data/*.npz"]:
    for p in sorted(glob.glob(f"{H}/{pat}")):
        print("\n".join(npz_info(p)))
print("\n== B meta.csv ==")
p=f"{H}/workspace/18w-work/data/meta.csv"
rows=list(csv.DictReader(open(p,encoding="utf-8")))
print(p,"rows",len(rows),"cols",list(rows[0]))
for c in rows[0]:
    vals=[r[c] for r in rows if r[c]]
    print(f" {c}: nonblank={len(vals)} min={min(vals) if vals else '-'} max={max(vals) if vals else '-'}")
ipo15=[r for r in rows if r.get("ipoDate","")<="2015-12-31" and (not r.get("outDate") or r["outDate"]>="2015-01-01")]
print("listed_in_2015_by_meta(ipo<=2015-12-31 & (out blank or >=2015-01-01))=",len(ipo15))
print("outDate_nonblank=",sum(1 for r in rows if r.get("outDate")))
print("\n== C fin_bs / daily_bs ==")
try:
    import pyarrow.parquet as pq
    for p in [f"{H}/workspace/18w-work/data/fin_bs.parquet",f"{H}/workspace/ashare-data/research/data/cache_fin_bs.parquet",f"{H}/workspace/18w-work/data/daily_bs.parquet"]:
        if not os.path.exists(p): print(p,"MISSING"); continue
        md=pq.read_metadata(p); print(p,"rows",md.num_rows,"cols",md.schema.names)
        t=pq.read_table(p)
        for c in t.column_names:
            if any(s in c.lower() for s in ("date","stat","pub")):
                col=t.column(c).to_pylist(); vals=[str(v) for v in col if v is not None]
                print(f"  {c}: nonnull={len(vals)} min={min(vals) if vals else '-'} max={max(vals) if vals else '-'}")
        if "isST" in t.column_names:
            print("  isST_true=",sum(1 for v in t.column('isST').to_pylist() if v in (1,True,'1')))
except Exception as e: print("parquet ERR",e)
print("\n== D data-3y ==")
for f in ["summary.json","manifest.md"]:
    p=f"{H}/workspace/data-3y/{f}"
    print(p, open(p,encoding="utf-8",errors="ignore").read()[:1500] if os.path.exists(p) else "MISSING")
print("\n== E ashare-data/research/data listing ==")
for p in sorted(glob.glob(f"{H}/workspace/ashare-data/research/data/*")):
    print(os.path.basename(p), f"{os.path.getsize(p)/1e6:.2f}MB")
print("\n== F crawl scripts (read-only head/grep) ==")
for d in ["workspace/ashare-data/research/crawl_draft","workspace/ashare-data/.github/workflows"]:
    print(d, sorted(os.path.basename(p) for p in glob.glob(f"{H}/{d}/*")))
for name in ["hf_backfill.py","common.py","ann.py"]:
    p=f"{H}/workspace/ashare-data/research/crawl_draft/{name}"
    if os.path.exists(p):
        print(f"-- {name} head --"); print("\n".join(open(p,encoding="utf-8",errors="ignore").read().splitlines()[:8]))
for name in ["fetch_long.py","fetch_all_main.py","build_full.py","fetch_qfq.py","bs_arr.py"]:
    p=f"{H}/workspace/ashare-data/research/scripts/{name}"
    if os.path.exists(p):
        lines=open(p,encoding="utf-8",errors="ignore").read().splitlines()
        hits=[l.strip()[:160] for l in lines if re.search(r"20(1[0-9]|2[0-6])[-/]|start|begin|baostock|bs\.|qfq|adjust",l,re.I)][:12]
        print(f"-- scripts/{name} hits --"); print("\n".join(hits) or "(none)")
print("\n== G estimate 2015 size (ESTIMATE) ==")
# 2015 trading days ~244 (estimate, unverified); stocks from meta ipo15
for days in (240,244,250):
    print(f"est days={days} stocks_meta2015={len(ipo15)} rows_est={days*len(ipo15)}")
