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

df=load(); x=pool(df)
p("HELPER 6953 大涨50池全池开盘区间位置 2026-12-18")
vals=[]; unk=[]; sel=[]
for _,r in x.iterrows():
    v=pos(r)
    if v is None: unk.append(r.code); p(f"{r.code} pos=未核实(high=low)")
    else:
        vals.append(v)
        if v<=0.1: sel.append(r.code)
        p(f"{r.code} open={r.open} high={r.high} low={r.low} pos={v:.4f} W4={r.code in CAND}")
p(f"n={len(x)} 可算={len(vals)} 未核实={len(unk)} {unk} median={statistics.median(vals):.4f} min={min(vals):.4f} max={max(vals):.4f} <=0.1:{len(sel)} 占可算={len(sel)/len(vals):.2%} 与两子集10+15={10+15}对回={len(sel)==25}")
p("真实封板未核实,isST缺失仅描述,formal_pass=0")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
