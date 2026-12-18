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
def pool_nonw4(df):
    b=df[df.date=="2026-12-18"].copy()
    pool=b[b.ret>=0.098].copy()
    return pool[~pool.code.isin(CAND)].sort_values("code")
def pos(r):
    if r.high==r.low: return None
    return (r.open-r.low)/(r.high-r.low)

df=load(); b=df[df.date=="2026-12-18"].set_index("code"); nw=pool_nonw4(df)
wv=[pos(b.loc[c]) for c in CAND]; wv=[v for v in wv if v is not None]
nv=[pos(r) for _,r in nw.iterrows()]; nunk=sum(v is None for v in nv); nv=[v for v in nv if v is not None]
p("HELPER 6948 W4与非W4大涨子集开盘区间位置对照 2026-12-18")
p(f"W4 n=16 可算={len(wv)} median={statistics.median(wv):.4f} min={min(wv):.4f} max={max(wv):.4f} <=0.1:{sum(v<=0.1 for v in wv)} >=0.9:{sum(v>=0.9 for v in wv)}")
p(f"非W4 n={len(nw)} 可算={len(nv)} 未核实={nunk} median={statistics.median(nv):.4f} min={min(nv):.4f} max={max(nv):.4f} <=0.1:{sum(v<=0.1 for v in nv)} >=0.9:{sum(v>=0.9 for v in nv)}")
p(f"中位差(W4-非W4)={statistics.median(wv)-statistics.median(nv):+.4f}")
p("真实封板未核实,仅描述不立信号,formal_pass=0")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
