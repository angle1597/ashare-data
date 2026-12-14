#!/usr/bin/env python3
"""2665 冷门池最新名单合规自检 (paper only).
名单出处: 正式冷门池账本 research/paper_tracking.md 仅2026-12-09空仓1行(helper2650核);
最新可核名单 = helper947 paper_log_recon_20261201_1211.csv 中 signal_date=2026-12-11 的4只SIGNAL
(913引擎DRAFT未定版对账行,非正式纸面信号,pool全取假设,eps/isST在原csv标未核实).
逐条规则: 主板前缀600/601/603/605/000/001/002/003; 非ST(point-in-time isST,最新可核2026-12-08,
12-09~11面板isST空白); 价>=3(信号日前收=2026-12-10收盘,及12-11收盘); 最近财报不亏(无可靠源=未核实);
次日(2026-12-14)非涨停封死(gap补数有行才判,无行=未核实); T+1(计划D+1开盘入场/持10日,计划层面).
不编名单/财报; trials=1自检零调参.
"""
import csv, gzip, json, os
HOME=os.path.expanduser("~"); OUT=os.path.dirname(os.path.abspath(__file__))
PANEL=f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
GAP=f"{HOME}/workspace/data-3y/gap_20261214.csv"
RECON=f"{HOME}/workspace/helper947/paper_log_recon_20261201_1211.csv"
MAIN=('600','601','603','605','000','001','002','003')
# 1) 最新名单: 947 csv 最大 signal_date 的 SIGNAL 行
rows=list(csv.DictReader(open(RECON)))
sig=[r for r in rows if r['row_type']=='SIGNAL']
latest=max(r['signal_date'] for r in sig)
pool=[r for r in sig if r['signal_date']==latest]
syms=[r['sym'] for r in pool]
# 2) 面板: 每只 2026-12-08(isST最新可核)/12-10/12-11 行; 12-08 isST 全市场计数校验编码
px={}; isst_counts={}
with gzip.open(PANEL,'rt') as f:
    for r in csv.DictReader(f):
        if r['date']=='2026-12-08': isst_counts[r['isST']]=isst_counts.get(r['isST'],0)+1
        if r['symbol'] in syms and r['date']>='2026-12-08': px[(r['date'],r['symbol'])]=r
# 3) 次日 2026-12-14 gap 补数
gap={}; gap_rows=0
if os.path.exists(GAP):
    for r in csv.DictReader(open(GAP)):
        gap_rows+=1; gap[r['symbol']]=r
checks=[]
for r in pool:
    s=r['sym']; code=s[-6:]
    d10=px.get(('2026-12-10',s)); d11=px.get(('2026-12-11',s)); d08=px.get(('2026-12-08',s))
    g=gap.get(s)
    main_ok=code[:3] in MAIN
    isst08=d08['isST'] if d08 else None
    nonst=('通过' if isst08=='0' else '不通过' if isst08=='1' else '未核实')
    c10=float(d10['close']) if d10 else None; c11=float(d11['close']) if d11 else None
    price_ok=(c10 is not None and c10>=3 and c11 is not None and c11>=3)
    if g:
        o,h,l,pv=float(g['open']),float(g['high']),float(g['low']),float(g['prev_close'])
        sealed=(pv>0 and o>=pv*1.095 and abs(h-l)<1e-9)
        nxt=('不通过(次日开盘封死涨停一字)' if sealed else f'通过(2026-12-14开盘{o:.2f}/前收{pv:.2f} {(o/pv-1)*100:+.2f}%,未封死)')
    else:
        nxt='未核实(2026-12-14补数无行,停牌/未补不可区分)'
    checks.append(dict(sym=s,signal_date=latest,data_through=r['data_through'],
        main_board='通过' if main_ok else '不通过',
        non_ST_20261208_PIT=f"{nonst}(isST={isst08};12-09~11面板isST空白,期间摘帽/戴帽未核实)",
        price_ge3=f"{'通过' if price_ok else '不通过'}(12-10收{c10},12-11收{c11})",
        latest_report_no_loss='未核实(947 csv eps_ttm标未核实,本地无可靠财报源,不编)',
        next_day_not_sealed_limitup=nxt,
        T_plus_1='通过(计划层面:D+1开盘假设入场,持10日,入场当日不可卖;非正式信号实际成交未核实)',
        eps_ttm_raw=r['eps_ttm'][:20]+'...'))
def cnt(key,word): return sum(1 for c in checks if c[key].startswith(word))
res=dict(topic=2665,formal_cold_pool_ledger='research/paper_tracking.md仅2026-12-09空仓观察1行,正式名单0只(helper2650)',
 list_source=f'helper947/paper_log_recon_20261201_1211.csv signal_date={latest} SIGNAL {len(pool)}只(913引擎DRAFT未定版对账,非正式)',
 pool_n=len(pool),syms=syms,panel_isST_counts_20261208=isst_counts,gap_20261214_rows=gap_rows,
 checks=checks,
 summary=dict(main_pass=cnt('main_board','通过'),nonST_pass=cnt('non_ST_20261208_PIT','通过'),
   nonST_fail=cnt('non_ST_20261208_PIT','不通过'),price_pass=cnt('price_ge3','通过'),
   report_unverified=cnt('latest_report_no_loss','未核实'),
   nextday_pass=cnt('next_day_not_sealed_limitup','通过'),
   nextday_unverified=cnt('next_day_not_sealed_limitup','未核实'),
   t1_pass_plan=cnt('T_plus_1','通过')),
 trials=1,formal_passing_candidates=0,
 verdict='正式冷门池名单0只;最新对账名单4只中主板4/4、价>=3 4/4、非ST仅1/4(3只2026-12-08 PIT isST=1)、财报4/4未核实、次日非封死1通过3未核实,T+1计划4/4;合规不通过,不得按正式冷门池执行')
print(json.dumps(res,ensure_ascii=False,indent=1))
json.dump(res,open(f'{OUT}/results.json','w'),ensure_ascii=False,indent=1)
