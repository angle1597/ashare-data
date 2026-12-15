#!/usr/bin/env python3
"""4156 回购事件滚动样本外复核: 训练2021-23 / 测试2024-26.
机制: 回购公告(估值信号+实施期买盘)若有真实后续超额, 训练段定下的读法应在测试段同号;
4121全样本超额均值小正但周t为负、且正值集中2024-26段(2021-23段为负), 本项只问:
训练段(2021-23公告)与测试段(2024-26公告)符号是否一致, 即全样本正均值是否样本外成立.
无定参: 门槛prem<0.20为4066既有值不扫; 三组ALL/premLT20/premGE20(补集不作买入信号);
另拆测试段逐年2024/2025/2026看簇集中. formal_pass=0写死(样本外复核描述, 非新候选).
口径逐字沿4131/4121: keep+双字段+剔hard_anomaly+同code同日去重; 主板/上市>=120日/
PIT非ST/价>=3/入场未封涨停; 公告后首交易日收盘入场, 持20/60日收盘离场顺延;
超额=个股-0.5%成本-同期elig等权同窗(另0.25/1%); 周t=入场周周均超额跨周t.
分段按公告年份: train announce<=2023-12-31, test >=2024-01-01(持有窗可跨段, 注明).
试验计数: 1个预定分段复核配置(H20/H60 x 3组描述); 无阈值扫描.
数据: ~/workspace/4117_task/merged_fields.csv; 面板 cache_full5_v2.npz+bs_aligned_v2.npz
复跑: cd 4156_topic && python3 run.py > output.txt
"""
import csv, math, bisect, datetime
from pathlib import Path
from collections import Counter
import numpy as np
W = Path.home()/"workspace"; HERE = Path(__file__).resolve().parent
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O,C,H,L,V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float); T,N = C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=1 (one prespecified train2021-23/test2024-26 split; no threshold scan)")
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1,T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
Rc = np.where(np.abs(R) > 0.25, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded&(R>=0.095)&(Cf>=Hf*0.999); dnS = traded&(R<=-0.095)&(Cf<=Lf*1.001)
nhist = np.cumsum(traded,0)
elig = main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)
P = np.cumprod(1+Rc, axis=0)
ew_r = np.zeros(T)
for t in range(1,T):
    ii = np.where(elig[t-1])[0]
    ew_r[t] = Rc[t,ii].mean() if len(ii) else 0.0
ew_logpref = np.concatenate([[0], np.cumsum(np.log1p(ew_r))])
def ew_ret(ei,xi): return math.exp(ew_logpref[xi+1]-ew_logpref[ei+1])-1
code2j = {s[2:]:j for j,s in enumerate(syms)}
mp = W/"4117_task/merged_fields.csv"
assert mp.exists(), "merged_fields.csv not found"
rows = list(csv.DictReader(open(mp, encoding='utf-8')))
print(f"FUNNEL merged2101={len(rows)}")
keep = [r for r in rows if r['title_group']=='keep']; print(f"FUNNEL keep={len(keep)}")
both = [r for r in keep if r['amt_high_wan'] and r['cap_yuan']]; print(f"FUNNEL both_fields={len(both)}")
clean = [r for r in both if r['hard_anomaly']!='1']; print(f"FUNNEL excl_hard_anomaly={len(clean)}")
seen=set(); ded=[]
for r in sorted(clean, key=lambda r:(r['announce_date'],r['code'],r['art_code'])):
    k=(r['announce_date'],r['code'])
    if k in seen: continue
    seen.add(k); ded.append(r)
print(f"FUNNEL dedup_same_code_day={len(ded)}")
ev=[]; n_inelig=n_lu=n_other=0
for r in ded:
    j = code2j.get(r['code'])
    if j is None: n_other+=1; continue
    ai = bisect.bisect_right(days, r['announce_date'])-1
    if ai<0 or not np.isfinite(Cf[ai,j]) or Cf[ai,j]<=0: n_other+=1; continue
    prem = float(r['cap_yuan'])/Cf[ai,j]-1
    ei = bisect.bisect_right(days, r['announce_date'])
    if ei>=T: n_other+=1; continue
    if not elig[ei,j]: n_inelig+=1; continue
    if luS[ei,j]: n_lu+=1; continue
    ev.append(dict(r,j=j,ai=ai,ei=ei,prem=prem))
print(f"FUNNEL entry_eligible={len(ev)} ineligible={n_inelig} sealed_lu={n_lu} other={n_other} "
      f"by_announce_year={dict(sorted(Counter(e['announce_date'][:4] for e in ev).items()))}")
assert len(ev)==1705, "entry eligible != 4121/4131 (1705), stop"

def exit_idx(e,Hd):
    xi=e['ei']+Hd
    while xi<T and not (traded[xi,e['j']] and not dnS[xi,e['j']]): xi+=1
    return xi if xi<T else None
def tstat(x):
    x=np.array(x,float)
    if len(x)<3 or x.std(ddof=1)==0: return float('nan')
    return float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))
def describe(Hd,label,sub):
    if not sub:
        print(f"SUBSET H{Hd} {label} n=0"); return None
    exc=np.array([r['excess'] for r in sub]); net=np.array([r['net'] for r in sub])
    wk={}
    for r in sub: wk.setdefault(r['week'],[]).append(r['excess'])
    wk_means=[np.mean(v) for v in wk.values()]
    print(f"SUBSET H{Hd} {label} n={len(sub)} weeks={len(wk)} net_mean={net.mean():.4f} net_med={np.median(net):.4f} "
          f"excess_mean={exc.mean():.4f} excess_med={np.median(exc):.4f} excess_p10={np.percentile(exc,10):.4f} "
          f"excess_p90={np.percentile(exc,90):.4f} win_excess={(exc>0).mean():.4f} hit50_net={(net>=0.5).mean():.4f} "
          f"weekly_t={tstat(wk_means):.4f} excess025_mean={np.mean([r['excess025'] for r in sub]):.4f} "
          f"excess100_mean={np.mean([r['excess100'] for r in sub]):.4f}")
    return float(exc.mean())

for Hd in (20,60):
    recs=[]; n_inc=n_delay=0
    for e in ev:
        xi=exit_idx(e,Hd)
        if xi is None: n_inc+=1; continue
        if xi>e['ei']+Hd: n_delay+=1
        gross=P[xi,e['j']]/P[e['ei'],e['j']]-1; ctrl=ew_ret(e['ei'],xi)
        recs.append(dict(e,xi=xi,net=gross-0.005,excess=gross-0.005-ctrl,
                         excess025=gross-0.0025-ctrl,excess100=gross-0.01-ctrl,
                         week=datetime.date.fromisoformat(days[e['ei']]).isocalendar()[:2]))
    print(f"H{Hd} events_complete={len(recs)} incomplete={n_inc} delayed_exit={n_delay}")
    groups={'ALL':recs,'premLT20':[r for r in recs if r['prem']<0.20],'premGE20':[r for r in recs if r['prem']>=0.20]}
    for g,sub in groups.items():
        tr=[r for r in sub if r['announce_date']<='2023-12-31']
        te=[r for r in sub if r['announce_date']>='2024-01-01']
        m_tr=describe(Hd,f"{g}_TRAIN2021-23",tr)
        m_te=describe(Hd,f"{g}_TEST2024-26",te)
        same = (m_tr is not None and m_te is not None and (m_tr>0)==(m_te>0))
        print(f"OOS H{Hd} {g} train_excess_mean={m_tr:.4f} test_excess_mean={m_te:.4f} sign_same={int(same)} diff_test_minus_train={m_te-m_tr:.4f}")
        if g=='ALL':
            for y in ('2024','2025','2026'):
                describe(Hd,f"ALL_TEST{y}",[r for r in te if r['announce_date'][:4]==y])
            for y in ('2021','2022','2023'):
                describe(Hd,f"ALL_TRAIN{y}",[r for r in tr if r['announce_date'][:4]==y])
print("formal_pass=0 (buyback train/test sign-consistency descriptive only; premGE20 complement not a buy signal, no threshold scan, downgrade observation)")
