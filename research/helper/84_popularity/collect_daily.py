#!/usr/bin/env python3
"""Daily popularity snapshot collector (suggestion only; no workflow created here).
Run once per trading day after close, e.g. cron 15:30 Asia/Shanghai:
  python3 collect_daily.py /path/to/popularity_snapshots.csv
Appends EM top-100 (getAllCurrentList pageSize=100; pageSize=1000 returned empty
when probed 2026-12-11) and THS day hot list. Stops on 403/429, no bypass.
After >=250 trading days this enables a proper two-segment test of #84.
Note EM getHisList already gives trailing 120 calendar days per stock, so a
weekly full-universe pull (fetch_em_his.py) also backfills; daily top-100
snapshots are the cheap alternative and capture THS, which has no public history.
"""
import requests, csv, os, sys, datetime as dt
H={"User-Agent":"Mozilla/5.0","Content-Type":"application/json"}
B={"appId":"appId01","globalId":"786e4c21-70dc-435a-93bb-38"}
out=sys.argv[1] if len(sys.argv)>1 else "popularity_snapshots.csv"
now=dt.datetime.now().isoformat(timespec="seconds"); rows=[]
r=requests.post("https://emappdata.eastmoney.com/stockrank/getAllCurrentList",
    json={**B,"marketType":"","pageNo":1,"pageSize":100},headers=H,timeout=15)
print("EM",r.status_code)
if r.status_code in (403,429): raise SystemExit("EM blocked, stop")
for it in r.json().get("data") or []:
    rows.append([now,"em",it.get("rk"),it.get("sc"),it.get("rc"),it.get("hisRc")])
r=requests.get("https://dq.10jqka.com.cn/fuyao/hot_list_data/out/hot_list/v1/stock",
    params={"stock_type":"a","type":"day","list_type":"normal"},headers=H,timeout=15)
print("THS",r.status_code)
if r.status_code in (403,429): raise SystemExit("THS blocked, stop")
for it in (r.json().get("data") or {}).get("stock_list") or []:
    rows.append([now,"ths",it.get("order"),it.get("code"),it.get("hot_rank_chg"),it.get("rate")])
new=not os.path.exists(out)
with open(out,"a",newline="") as f:
    w=csv.writer(f)
    if new: w.writerow(["ts","source","rank","code","rank_chg","extra"])
    w.writerows(rows)
print(f"appended {len(rows)} rows -> {out}")
