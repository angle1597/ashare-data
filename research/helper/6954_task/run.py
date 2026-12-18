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

p("HELPER 6954 本批汇总")
p("6950-6953全打勾(见各output),无新过线候选,62/548/632纸面HOLD 0/30,DAILY已更新,6712/6725等fetch-daily出现未收口")
p("formal_pass=0")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
