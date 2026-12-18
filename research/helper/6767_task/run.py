#!/usr/bin/env python3
"""W4观察16只五日涨幅实查"""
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

CAND="603668,000635,002696,000566,600396,002617,000955,002682,002320,002693,002119,605188,603163,603069,002163,000572".split(",")
df=load()
a=df[df.date=="2026-12-11"].set_index("code"); b=df[df.date=="2026-12-18"].set_index("code")
p("HELPER 6767 W4 16只五日(12-11->12-18)涨幅")
vals=[]
for c in CAND:
    if c in a.index and c in b.index:
        r=b.loc[c,"close"]/a.loc[c,"close"]-1; vals.append(r)
        p(f"{c} close11={a.loc[c,'close']} close18={b.loc[c,'close']} ret5={r*100:.2f}% ret18={b.loc[c,'ret']*100:.2f}%")
    else: p(f"{c} 缺行 未核实")
import statistics
p(f"n={len(vals)} median={statistics.median(vals)*100:.2f}% max={max(vals)*100:.2f}% min={min(vals)*100:.2f}% >=30%:{sum(v>=0.3 for v in vals)} >=50%:{sum(v>=0.5 for v in vals)}")
p("603825不在表: "+str("603825" not in CAND))

OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
