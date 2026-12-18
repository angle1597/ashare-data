#!/usr/bin/env python3
import pandas as pd
from pathlib import Path
DATA="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
OUT=Path(__file__).resolve().parent/"output.txt"; lines=[]
def p(s=""): print(s); lines.append(str(s))
CAND="603668,000635,002696,000566,600396,002617,000955,002682,002320,002693,002119,605188,603163,603069,002163,000572".split(",")
df=pd.read_csv(DATA,dtype={"code":str}); df["code"]=df["code"].str.zfill(6)
b=df[df.date=="2026-12-18"].set_index("code")
p("HELPER 6956 W4观察16只12-21纸面预注册冻结 signal_date=2026-12-18 observe_date=2026-12-21")
p("规则冻结: 12-21开盘价/12-18收盘价-1 in [-4%,-3%] 触发; 触发者纸面以12-21开盘价记入场,12-22收盘离场,扣0.5%往返成本; 分母16只全记,未触发记0笔不删; 不下单不改带宽; 结果只进92号计数(n/50),不改W4观察标签除非92号判别线触发")
n=0
for c in CAND:
    r=b.loc[c]; n+=1
    p(f"{c} close1218={r.close:.2f} trigger_open_low={r.close*0.96:.4f} trigger_open_high={r.close*0.97:.4f}")
p(f"denominator={n} unique={len(set(CAND))} 603825_in={ '603825' in CAND } 名称未核实 isST缺失 纸面观察不下单 formal_pass=0")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
