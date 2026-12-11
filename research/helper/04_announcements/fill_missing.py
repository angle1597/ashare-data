"""Fill calendar days 2021-01-01..2026-11-30 missing from all checkpoints (single pass, limited retries in em_day).
Writes into data_raw_fill/. 403/429 -> stop immediately."""
import os, json, glob, datetime as dt, sys
os.environ.setdefault("OUT", "data_raw_fill"); os.makedirs("data_raw_fill", exist_ok=True)
import pandas as pd
from backfill2 import em_day
done=set()
for f in glob.glob("data_raw*/checkpoint.json"):
    if "data_raw_fill" in f: continue
    done |= set(json.load(open(f))["done"])
days=[]; d=dt.date(2021,1,1)
while d<=dt.date(2026,11,30):
    if str(d) not in done: days.append(d)
    d+=dt.timedelta(days=1)
print("missing_days", len(days), [str(x) for x in days], flush=True)
ckp="data_raw_fill/checkpoint.json"
ck=json.load(open(ckp)) if os.path.exists(ckp) else {"done":[],"blocked":None}
fdone=set(ck["done"])
for day in days:
    if str(day) in fdone: continue
    try: rows=em_day(day)
    except RuntimeError as ex:
        ck["blocked"]=str(ex); json.dump(ck,open(ckp,"w")); print("STOP BLOCKED",ex); sys.exit(2)
    except Exception as ex:
        print("DAY FAIL",day,type(ex).__name__,ex,flush=True); continue
    if rows:
        df=pd.DataFrame(rows); ym=str(day)[:7].replace("-","")
        p=f"data_raw_fill/ann_raw_{ym}.parquet"
        if os.path.exists(p): df=pd.concat([pd.read_parquet(p),df],ignore_index=True)
        df.drop_duplicates(["art_code","code"],keep="first").to_parquet(p,index=False,compression="zstd")
    fdone.add(str(day)); ck["done"]=sorted(fdone); json.dump(ck,open(ckp,"w"))
    print(day,len(rows),flush=True)
print("FILL_DONE")
