#!/usr/bin/env python3
"""fetch-daily 19:07中间复查"""
import pandas as pd, numpy as np
from pathlib import Path
DATA="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
OUT=Path(__file__).resolve().parent/"output.txt"
lines=[]
def p(s=""):
    print(s); lines.append(str(s))
def load():
    df=pd.read_csv(DATA, dtype={"code":str})
    df["code"]=df["code"].str.zfill(6)
    for c in ["open","high","low","close","volume","prev_close"]:
        df[c]=pd.to_numeric(df[c],errors="coerce")
    df["ret"]=df["close"]/df["prev_close"]-1
    return df

import subprocess, json
p("HELPER 6765 fetch-daily 19:07中间复查")
out=subprocess.run(["python3",str(Path.home()/"workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"),"list-runs","angle1597","ashare-data"],capture_output=True,text=True)
p(f"exit={out.returncode}")
d=json.loads(out.stdout); p(f"status={d.get('status')}")
runs=d["payload"]["workflow_runs"]
for r in runs:
    p(f"{r['name']} created={r['created_at']} status={r['status']} conclusion={r['conclusion']} id={r['id']}")
fd=[r for r in runs if "fetch" in r["name"] or "daily" in r["name"]]
p(f"fetch/daily in latest5: {len(fd)}")
p("判定: 最新运行仍为auction-0930(2026-12-18T06:53:06Z success)则fetch-daily今日未出现,6712/6725不打勾,21:00的6745不变;无403/429证据(status200)")

OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
