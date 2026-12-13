#!/usr/bin/env python3
"""1831 gate逐月前瞻23字段存在性核查 (只核查,无回测).
依据: 2026-12-13 PAT get-file 实拉 angle1597/ashare-data
 research/helper/{1826,1821,1816,1811,1806,1801,1796,1787}_任务/{report.md,run.py,output.txt}
 及 research/helper/1765_task/{report.md,run.py,output.txt} (1765_任务三文件404).
状态定义: 定位=引擎/逐信号内存变量中逐项找到(未落盘逐行); 部分=仅聚合/子集/近似量/向量中间量;
 缺失=实拉文件中未定位(可派生不等于存在). 落盘逐行=output.txt中有逐信号/逐候选/逐日行.
"""
# (组, 字段, 状态, 定位证据 file:line/变量, 缺口)
ROWS=[
("A","signal_idx/date","定位","1796 run.py:238-245 baskets dict t=t,year=days[t][:4]","date未存入dict,靠days[t]派生;output仅BASKET1796聚合,未落盘逐行"),
("A","month_key","缺失","1796 baskets仅year;1806 run.py:136 months/midx为月聚合索引","逐信号month_key未存,仅days[t][:7]可派生"),
("A","gate_above_prev","定位","1796 run.py:244 gate_open=bool(above_f[t-1])","未落盘逐行"),
("A","mask_nonempty+pool_size","部分","1796 run.py:240-241 idx非空才入baskets,n=len(idx);1806 run.py:168 pool_n=mask_f[t-1].sum()仅前5月","n是可交易子集(mask&traded&elig&~luS)非mask pool_size;全段pool_size逐信号缺失"),
("A","basket_fwd10_log","定位","1796 run.py:242 fwd=mean(logP[t+10,idx]-logP[t,idx]);244 fwd_log","聚合方式=候选log的mean(非mean收益的log);未落盘逐行"),
("A","ew_fwd10_log","定位","1796 run.py:243 ew=logEW[t+1:t+11].sum();245 ew_log","未落盘逐行"),
("A","excess_fwd10_log","定位","1796 run.py:245 excess=fwd-ew","未落盘逐行"),
("A","fwd_end_idx/date","缺失","1796 run.py:238 range(1,len(days)-10),242用t+10","fwd_end未存,仅t+10/days[t+10]可派生"),
("A","fwd_complete_flag","缺失","1796 run.py:238-239 循环界与日期界,无flag;PANEL days至2026-12-08","2026-11信号窗越过2026-11-30但在面板内,处置无逐行标记,未核实"),
("A","basket_n_valid","部分","1796 run.py:245 n=len(idx);output basket_n_med","n为t日候选数,非t+10价格有效数;停牌/退市/无价进分母与否未核实"),
("A","ew_n_valid","缺失","1765_task run.py:56-57 mret=Rc[t,m[t]].mean(),计数未存","等权分母逐日计数缺失"),
("B","signal_idx+code","部分","1796 run.py:240 idx=np.where(...)[0];1765_task run.py:11 syms","逐候选行未存/未输出,仅循环内idx向量"),
("B","cand_fwd10_log","部分","1796 run.py:242 logP[t+10,idx]-logP[t,idx]向量后取mean","逐候选值未存"),
("B","elig_flags","部分","1765_task run.py:42-43 base_elig/elig_b,61-62 mask三pct条件;1796 elig_f","三项pct分位逐候选flag未存,pct_within内联重算"),
("B","isST_at_signal","定位","1765_task run.py:14 ISST=bs[isST],42 base_elig含~ISST","引擎矩阵定位;逐候选行未落盘,矩阵值本项未拉未核实"),
("B","price_valid_flag","部分","1765_task run.py:18 traded=isfinite(C)&V>0,19-22 Cf前填/Rc截尾","无逐候选price_valid_flag;t+10有效性未标记"),
("B","adj_basis","缺失","1765_task run.py:21-22 R/Rc,51 P=cumprod(1+Rc),14 RAW=close_bs","无adj_basis字段;篮子logP基与等权logEW基是否一致未核实"),
("C","trade_idx/date全1431日映射","定位","1765_task run.py:11 days,23-24 s0/e0/dts;output PANEL ndays=1431 window2021-01-04..2026-11-30","全1431映射未逐日落盘,值在本地npz未拉"),
("C","gate_open_flag逐日","定位","1765_task run.py:58-59 above=lvl>ma;1806 run.py:163 gate_open=above_f[t-1]","逐日数组内存定位;output仅月/年聚合"),
("C","mask_nonempty逐日","定位","1765_task run.py:61-62 mask;1796/1806 mask_f","逐日数组内存定位;output仅cand_days聚合"),
("C","daily_basket_log","部分","1806 run.py:170-175 bask=log1p(Rc[t,cidx].mean())仅前5正月;output CAND1806 basket_log_sum","全1431日逐日列缺失,仅5月聚合;与前瞻口径不可混"),
("C","daily_ew_log","定位","1796 run.py:42 logEW=log1p(mret_f);1806 run.py:135 ew_d","逐日数组内存定位;output仅月/年和"),
("C","cash_day_flag","部分","1796 run.py:163-167 n_cg计数(day_overnight假&not above[t-2]);1811 gate_cash_days合计401","逐日flag未存且随种子持仓而变;401为聚合口径"),
]
from collections import Counter
print("1831 23字段存在性核查 (A11+B6+C6)")
for r in ROWS: print(f"{r[0]} {r[1]} | {r[2]} | {r[3]} | 缺口:{r[4]}")
checks=[]
def chk(name,cond):
    checks.append(cond); print(f"CHECK {name}={cond}")
chk("total_23",len(ROWS)==23)
for g,n in [("A",11),("B",6),("C",6)]:
    chk(f"group_{g}_{n}",sum(1 for r in ROWS if r[0]==g)==n)
c=Counter(r[2] for r in ROWS)
print("STATUS_COUNT",dict(c),"sum=",sum(c.values()))
chk("status_sum_23",sum(c.values())==23)
chk("status_定位10_部分8_缺失5",c["定位"]==10 and c["部分"]==8 and c["缺失"]==5)
for g in "ABC":
    cg=Counter(r[2] for r in ROWS if r[0]==g); print(f"GROUP {g}",dict(cg))
chk("group_status_sums",all(sum(Counter(r[2] for r in ROWS if r[0]==g).values())==n for g,n in [("A",11),("B",6),("C",6)]))
chk("missing_list_5",[r[1] for r in ROWS if r[2]=="缺失"]==["month_key","fwd_end_idx/date","fwd_complete_flag","ew_n_valid","adj_basis"])
chk("no_duplicate_fields",len(set(r[1] for r in ROWS))==23)
chk("all_have_evidence_or_gap",all(r[3] and r[4] for r in ROWS))
print("落盘逐行字段=0/23 (实拉output仅聚合行: BASKET1796/CAND1806/DECOMP1796等,无逐信号/逐候选/逐日明细表)")
print(f"CHECKS {sum(checks)}/{len(checks)} fails={len(checks)-sum(checks)}")
