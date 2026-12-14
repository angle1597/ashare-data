#!/usr/bin/env python3
"""2814 纸面双轨明日(2026-12-15)预检与台账补齐: 只读核查, fail-closed, 不出信号."""
import csv, gzip, json, os
import numpy as np
W=os.path.expanduser('~/workspace')
def rd(p):
    with open(p,encoding='utf-8',errors='replace') as f: return f.read()

# 1 面板/isST 止日
d=np.load(f'{W}/18w-work/data/cache_full5_v2.npz',allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(x) for x in d['syms']]
print(f"PANEL {days[0]}..{days[-1]} T={len(days)} N={len(syms)} keys={sorted(d.files)}")
b=np.load(f'{W}/18w-work/bs_aligned_v2.npz',allow_pickle=True)
print(f"BS keys={sorted(b.files)} isST_shape={b['isST'].shape} isST_true_lastday={int(b['isST'][-1].sum())}")
assert days[-1]=='2026-12-08' and len(syms)==3446
i305=syms.index('sz002305') if 'sz002305' in syms else [i for i,s in enumerate(syms) if '002305' in s][0]
print(f"002305 sym={syms[i305]} isST_last10={b['isST'][-10:,i305].astype(int).tolist()} C_last={float(d['C'][-1,i305]):.2f}")
elig=int((np.isfinite(d['C'][-1])&~b['isST'][-1]&(d['C'][-1]>=3)).sum())
print(f"elig_2026-12-08 finiteC&~isST&C>=3 count={elig} 002305_in_elig={bool(np.isfinite(d['C'][-1,i305]) and not b['isST'][-1,i305] and d['C'][-1,i305]>=3)} delta_if_wrongly_nonST=0 (C<3价滤双挡)")

# 2 gap_20261214 字段
gp=f'{W}/data-3y/gap_20261214.csv'
with open(gp,encoding='utf-8') as f:
    r=list(csv.DictReader(f)); cols=list(r[0].keys())
print(f"gap_20261214 rows={len(r)} dates={sorted(set(x['date'] for x in r))} cols={cols}")
print(f"gap has_isST={'isST' in cols} has_amount={'amount' in cols} has_Cf={'Cf' in cols} has_valid={'valid' in cols} row002305={[x for x in r if '002305' in x['symbol']]}")
assert len(r)==3191 and 'isST' not in cols

# 3 合并 csv 延段覆盖 12-01..12-14
cov={}
with gzip.open(f'{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz','rt',encoding='utf-8') as f:
    for x in csv.DictReader(f):
        if x['date']>='2026-12-01':
            c=cov.setdefault(x['date'],[0,0,0,0]); c[0]+=1
            c[1]+= x['isST']!=''; c[2]+= x['isST']=='1'; c[3]+= x['amount']!=''
for k in sorted(cov): print(f"csv {k} rows={cov[k][0]} isST_nonnull={cov[k][1]} isST1={cov[k][2]} amount_nonnull={cov[k][3]}")
assert cov['2026-12-08'][1]==cov['2026-12-08'][0] and all(cov[k][1]==0 for k in cov if k>'2026-12-08')

# 4 2802 纸面缺失 / 2743 预注册 0/30 / 台账源
r2802=rd(f'{W}/helper2801_2805/2802_纸面对账/report.md')
print(f"2802 exists=True cold_missing_1210_11_14={'12-10/11/14 无冷门纸面记录' in r2802} formal_pass0={'formal_pass=0' in r2802} closed0={'closed=0' in r2802}")
r2743=rd(f'{W}/helper2746_2750/base/2743_中盘预注册__report.md')
print(f"2743 exists=True settled_0of30={'0/30' in r2743} queue_en_from_20261215={'入场日 en ≥ 2026-12-15' in r2743} formal_pass0={'formal_pass=0' in r2743}")
r2738=rd(f'{W}/goals/goal-4/hidden_files/helper-1927-1214/2738_纸面台账/report.md')
print(f"2738 W4_dual={'W4_MID' in r2738 and 'W4_ALL' in r2738} cold_track={'冷门' in r2738}")
tpl=rd(f'{W}/goals/goal-4/hidden_files/helper-20261212-0827/506_cold_paper_ledger/ledger_template.csv')
print(f"506 rows={len(tpl.strip().splitlines())-1} example_only={'示例行' in tpl}")
cj=json.load(open(f'{W}/goals/goal-4/hidden_files/helper-63/paper/cold_2026-12-09.json',encoding='utf-8'))
print(f"cold_json signal={cj.get('signal_date',cj.get('date','?'))} keys={sorted(cj)[:8]} (旧轨8槽/gate入场日,2802已判漂移)")

# 5 2026-12-15 出具条件逐项 fail-closed (双轨)
conds=[
 ("W4-1","信号日s=12-14 isST/isST_source齐全(2743 BLOCKED_ISST_UNKNOWN门)",False,"面板isST止12-08,gap无isST字段,覆盖0/3191"),
 ("W4-2","Cf/valid可判(首板R/rp60/CAP分档冻结口径)",False,"gap仅不复权OHLCV+prev_close,无Cf/valid"),
 ("W4-3","en=12-15开盘带[0.96,0.97]记录窗09:25-09:35可执行",False,"未开盘且上游字段缺,落带亦永不转正式(无补填)"),
 ("W4-4","CAP三分位合格宇宙可构建(valid&非ST&Cf>=3)",False,"同W4-1/2,宇宙不可构建"),
 ("COLD-1","冷门mask日12-14 isST/amt/Cf齐全(1641冻结)",False,"isST/amount延段覆盖0,面板止12-08"),
 ("COLD-2","冷门台账实记行在位(506)",False,"506仅模板示例行,12-10/11/14缺失(2802)"),
 ("COLD-3","旧纸面2只持仓可记冻结轨成绩",False,"旧轨8槽/gate lookahead,卖出12-23未到closed=0"),
 ("BOTH-1","002305单例构成放行理由",False,"isST仍1(2693/2700,未独立核实)+C=1.87<3双挡,delta=0"),
 ("BOTH-2","观察/正式分离标注",True,"OBSERVATION_ONLY沿2682/2700"),
]
for cid,name,ok,why in conds: print(f"{'PASS' if ok else 'FAIL'} {cid} {name} :: {why}")
npass=sum(ok for *_,ok,_w in [(c[0],c[1],c[2],c[3]) for c in conds])
print(f"conditions_pass={npass}/{len(conds)} formal_list_2026-12-15=[] formal_signal_issued=0 formal_pass=0 paper_settled=0/30")
print("LEDGER_补齐(明日只记BLOCKED行不补填): W4_MID/W4_ALL各1行 BLOCKED_ISST_UNKNOWN(s=2026-12-14,en=2026-12-15); 冷门506首实记行 BLOCKED_ISST_AMT_CF_MISSING(mask=2026-12-14); 12-10/11/14历史缺失标注MISSING不回填; 旧轨2只open单列观察卖12-23")
assert npass==1
print("ASSERT OK trials=0_new paper_only=1")
