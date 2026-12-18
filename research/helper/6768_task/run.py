#!/usr/bin/env python3
"""12-18大涨50只五日构成实查"""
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

df=load()
b=df[df.date=="2026-12-18"].copy(); pool=b[b.ret>=0.098].copy()
a=df[df.date=="2026-12-11"].set_index("code")
pool["ret5"]=pool.code.map(lambda c: pool.set_index("code").loc[c,"close"]/a.loc[c,"close"]-1 if c in a.index else np.nan)
p(f"HELPER 6768 pool>=9.8% n={len(pool)} ret5 median={pool.ret5.median()*100:.2f}% >=30%:{(pool.ret5>=0.3).sum()} >=50%:{(pool.ret5>=0.5).sum()} <0:{(pool.ret5<0).sum()}")
for d in ["2026-12-16","2026-12-17"]:
    x=df[df.date==d].set_index("code")
    n=sum(1 for c in pool.code if c in x.index and x.loc[c,"ret"]>=0.098)
    p(f"{d} 同池>=9.8%: {n}")
p("top ret5: "+ ", ".join(f"{r.code}:{r.ret5*100:.1f}%" for r in pool.sort_values('ret5',ascending=False).head(10).itertuples()))
p("名称未核实,isST缺失,仅描述不追高")

OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
