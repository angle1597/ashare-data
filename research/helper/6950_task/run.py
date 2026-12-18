#!/usr/bin/env python3

import pandas as pd, statistics
from pathlib import Path
DATA="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
OUT=Path(__file__).resolve().parent/"output.txt"
lines=[]
def p(s=""):
    print(s); lines.append(str(s))
def load():
    df=pd.read_csv(DATA,dtype={"code":str}); df["code"]=df["code"].str.zfill(6)
    for c in ["open","high","low","close","volume","prev_close"]:
        df[c]=pd.to_numeric(df[c],errors="coerce")
    df["ret"]=df["close"]/df["prev_close"]-1
    return df
CAND="603668,000635,002696,000566,600396,002617,000955,002682,002320,002693,002119,605188,603163,603069,002163,000572".split(",")
def pool(df):
    b=df[df.date=="2026-12-18"].copy()
    return b[b.ret>=0.098].sort_values("code")
def pool_nonw4(df):
    x=pool(df); return x[~x.code.isin(CAND)]
def pos(r):
    if r.high==r.low: return None
    return (r.open-r.low)/(r.high-r.low)

import subprocess,json
p("HELPER 6950 fetch-daily中间复查")
out=subprocess.run(["python3",str(Path.home()/"workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"),"list-runs","angle1597","ashare-data"],capture_output=True,text=True)
p(f"exit={out.returncode}")
d=json.loads(out.stdout); p(f"status={d.get('status')}")
if d.get('status') in (403,429):
    p("403/429停记,不重试")
else:
    runs=d["payload"]["workflow_runs"]
    for r in runs: p(f"{r['name']} created={r['created_at']} status={r['status']} conclusion={r['conclusion']} id={r['id']}")
    fd=[r for r in runs if "fetch" in r["name"].lower()]
    p(f"fetch-daily in latest5: {len(fd)}")
    p("判定: 今日fetch-daily未出现于最新5条则记延迟不判失败不手动触发,6712/6725不打勾;出现且完成才另行收口")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
