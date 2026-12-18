#!/usr/bin/env python3
# 合成演练:冻结判定行字段,只验格式不预判触发;真实判定12-21/12-22填数
from pathlib import Path
OUT=Path(__file__).resolve().parent/"output.txt"; lines=[]
def p(s=""): print(s); lines.append(str(s))
CAND="603668,000635,002696,000566,600396,002617,000955,002682,002320,002693,002119,605188,603163,603069,002163,000572".split(",")
FIELDS=["code","close_1218","open_1221","open_gap_pct","triggered[-4%,-3%]","entry_open","close_1222","net_ret_after_0.5pct","counts_toward_92"]
p("HELPER 6962 W4 12-21纸面判定行冻结(合成演练)")
p("fields="+",".join(FIELDS))
p("规则:open_gap=open_1221/close_1218-1;triggered=1 iff gap in [-0.04,-0.03];entry=open_1221(仅触发);net=close_1222/entry-1-0.005(仅触发,未触发记NA不删行);counts_toward_92=triggered;分母恒16")
p("fail-closed:任一code缺12-21开盘或触发者缺12-22收盘,该行记MISSING且整批判定HOLD,不以其余行先报;缺行不得删分母;停牌/无数据未核实单列不填0")
# 合成3例验格式
cases=[("SYN-A",10.00,9.65,9.90),("SYN-B",10.00,9.80,10.10),("SYN-C",10.00,None,None)]
for code,c18,o21,c22 in cases:
    if o21 is None: p(f"{code} close1218={c18} open1221=MISSING -> row=MISSING batch=HOLD"); continue
    gap=o21/c18-1; trig=1 if -0.04<=gap<=-0.03 else 0
    net=(c22/o21-1-0.005) if trig else None
    p(f"{code} gap={gap:+.4%} triggered={trig} entry={o21 if trig else 'NA'} net={f'{net:+.4%}' if net is not None else 'NA'} counts92={trig}")
p(f"denominator={len(CAND)} unique={len(set(CAND))} codes={','.join(CAND)}")
p("合成演练不预判真实触发,不下单,formal_pass=0")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
