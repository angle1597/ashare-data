#!/usr/bin/env python3
import pandas as pd
from pathlib import Path
DATA="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
OUT=Path(__file__).resolve().parent/"output.txt"; lines=[]
def p(s=""): print(s); lines.append(str(s))
df=pd.read_csv(DATA,dtype={"code":str})
p(f"HELPER 6957 62/548/632纸面HOLD门复查 rows={len(df)} latest_date={df.date.max()}")
sub=df[(df.date>="2026-12-09")&(df.date<="2026-12-18")]
for date,g in sub.groupby("date"):
    p(f"{date} rows={len(g)} isST_nonnull={int(g.isST.notna().sum())} amount_nonnull={int(g.amount.notna().sum())} turnover_nonnull={int(g.turnover.notna().sum())}")
p(f"gap_rows={len(sub)} isST_missing={int(sub.isST.isna().sum())} amount_missing={int(sub.amount.isna().sum())} turnover_missing={int(sub.turnover.isna().sum())}")
p("缺口不变,62/548/632纸面HOLD 0/30,不回填不恢复,formal_pass=0")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
