#!/usr/bin/env python3
"""1658: 12-14 data checklist review - isST/amount/preclose source & timing, record only.
Checks local files actual field coverage. No strategy judgment, no list generation."""
import csv, gzip, collections, os
import numpy as np

CSV="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
TARGET_DATES=["2026-12-01","2026-12-02","2026-12-03","2026-12-04","2026-12-05","2026-12-08","2026-12-09","2026-12-10","2026-12-11"]
FIELDS=["open","high","low","close","volume","amount","prev_close","isST","turnover","source"]

stats={d:{"n":0,"blank":collections.Counter(),"source":collections.Counter(),"isST_vals":collections.Counter()} for d in TARGET_DATES}
# prev_close consistency check for last days: prev_close vs prior close per symbol (sample via dict)
last_close={}  # symbol -> (date, close)
prev_mismatch=collections.Counter(); prev_checked=collections.Counter()
total=0
with gzip.open(CSV,"rt",newline="") as f:
    r=csv.DictReader(f)
    print("HEADER",r.fieldnames)
    print("HAS_OFFICIAL_PRECLOSE_FIELD", any("preclose" in (c or "").lower() and c!="prev_close" for c in r.fieldnames))
    print("HAS_NAME_FIELD", "name" in r.fieldnames)
    for row in r:
        total+=1
        d=row["date"]; sym=row["symbol"]
        # prev_close check only for target dates (need prior close tracked for all)
        if d in stats:
            s=stats[d]; s["n"]+=1; s["source"][row.get("source","")] +=1
            for fld in FIELDS:
                if row.get(fld,"")=="" or row.get(fld) is None:
                    s["blank"][fld]+=1
            if row.get("isST","")!="":
                s["isST_vals"][row["isST"]]+=1
            # prev_close vs last_close
            if sym in last_close and row.get("prev_close","")!="":
                prev_checked[d]+=1
                try:
                    if abs(float(row["prev_close"])-last_close[sym][1])>1e-9:
                        prev_mismatch[d]+=1
                except: pass
        try:
            if row.get("close","")!="":
                last_close[sym]=(d,float(row["close"]))
        except: pass
print("TOTAL_ROWS",total)
for d in TARGET_DATES:
    s=stats[d]
    if s["n"]==0:
        print(f"DATE {d} n=0 (no rows / non-trading or missing)")
        continue
    blanks=" ".join(f"{fld}={s['blank'][fld]}/{s['n']}({s['blank'][fld]/s['n']*100:.1f}%)" for fld in FIELDS)
    print(f"DATE {d} n={s['n']} blank: {blanks}")
    print(f"DATE {d} source={dict(s['source'])} isST_vals={dict(list(s['isST_vals'].items())[:5])} prev_close_checked={prev_checked[d]} mismatch_vs_prior_close={prev_mismatch[d]}")

# npz fields
for path in ["/home/hatch/workspace/18w-work/data/cache_full5_v2.npz",
             "/home/hatch/workspace/18w-work/bs_aligned_v2.npz",
             "/home/hatch/workspace/18w-work/turn_aligned_v2.npz"]:
    print(f"\nNPZ {path} exists={os.path.exists(path)} size={os.path.getsize(path) if os.path.exists(path) else 'NA'}")
    if not os.path.exists(path): continue
    z=np.load(path,allow_pickle=True)
    for k in z.files:
        a=z[k]
        extra=""
        # try date-like
        if k.lower() in ("dates","date","days") and a.size:
            extra=f" first={a.flat[0]} last={a.flat[-1]}"
        print(f"  KEY {k} shape={a.shape} dtype={a.dtype}{extra}")
        # if 2d numeric, last row nan rate
        if a.ndim==2 and np.issubdtype(a.dtype,np.number):
            last=a[-1]; print(f"    last_row_nan={np.isnan(last.astype(float)).sum()}/{last.size} last_row_nonzero={(last!=0).sum()}")
    z.close()

# manifest key lines
print("\nMANIFEST ~/workspace/data-3y/manifest.md exists",os.path.exists("/home/hatch/workspace/data-3y/manifest.md"))
print("NOTE official preclose: no field in csv header (see above); prev_close is derived prior close per manifest - unverified vs official on ex-div days")
print("NOTE timing: data-3y local segment to 2026-12-08, Sina segment 2026-12-09~11 collected 2026-12-12 per manifest; panel npz last date printed above")
print("DONE record-only, no strategy judgment, no candidate list")
