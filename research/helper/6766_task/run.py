#!/usr/bin/env python3
"""12-18开盘缺口与日内方向实查"""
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

df=load(); d=df[df.date=="2026-12-18"].copy()
d["gap"]=d.open/d.prev_close-1; d["intra"]=d.close/d.open-1
p(f"HELPER 6766 rows={len(d)}")
p(f"gap median={d.gap.median()*100:.3f}% mean={d.gap.mean()*100:.3f}% up={(d.gap>0).sum()} down={(d.gap<0).sum()} flat={(d.gap==0).sum()}")
for lo,hi in [(-1,-0.05),(-0.05,-0.02),(-0.02,0),(0,0.02),(0.02,0.05),(0.05,1)]:
    p(f"gap[{lo*100:.0f}%,{hi*100:.0f}%): {((d.gap>=lo)&(d.gap<hi)).sum()}")
p(f"intra median={d.intra.median()*100:.3f}% up={(d.intra>0).sum()} down={(d.intra<0).sum()}")
p(f"gap>0&close>open={((d.gap>0)&(d.intra>0)).sum()} gap>0&close<open={((d.gap>0)&(d.intra<0)).sum()} gap<0&close>open={((d.gap<0)&(d.intra>0)).sum()} gap<0&close<open={((d.gap<0)&(d.intra<0)).sum()}")
p(f"ret median={d.ret.median()*100:.3f}% (复核6760 -0.357%)")

OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
