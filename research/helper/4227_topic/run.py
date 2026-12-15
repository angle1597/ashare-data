#!/usr/bin/env python3
"""4227 回购公告 premLT20 入口历史样本重跑: 样本数/命中率/扣成本后超额/两段.
参考: 4178 漏斗 premLT20=186/1956=9.51%(去重后、入口过滤前口径,本项复核该分母);
4126 预注册排雷与 4131 去2024簇复核(入口合格 premLT20=168, H20完整164/H60完整158).
机制/排雷假设(先行): prem=cap_yuan/公告日含前最近收盘-1 低(<0.20,4066既有阈值)意味着
愿付最高价离现价近:估值信号弱、托底空间小、更像程序性/护盘表态. 本项只重跑入口历史
样本作排雷描述,不扫阈值、不改门槛、不救活、不重跑组合五线、不作买入信号;
补集 prem>=0.20 不作买入/加分; formal_pass=0 写死.
口径沿用4126/4131: keep+双字段+剔hard_anomaly+同code同日首篇; 主板前缀600/601/603/605/
000/001/002/003,上市>=120日,PIT isST<0.5,价>=3,入场未封涨停; 公告盘后可知假设,
公告后首交易日收盘入场(T+1),持20/60交易日收盘离场,封跌停/停牌顺延,超面板未完成剔除;
事件超额=个股收益-往返成本-同期主板elig等权同窗收益(成本0.25%/0.5%/1%三列,主列0.5%);
命中率双报: win_excess=超额(0.5%成本)>0占比, hit50_net=扣0.5%成本净收益>=50%占比,
另报 win_net=净收益>0占比; 两段=公告年2021-23 / 2024-26; 周t=入场周周均超额跨周t.
试验计数: 重跑既有配置2(H20/H60 premLT20),新增阈值/子集0.
数据: ~/workspace/4117_task/merged_fields.csv; 面板 ~/workspace/18w-work/data/cache_full5_v2.npz
 + ~/workspace/18w-work/bs_aligned_v2.npz
复跑: cd ~/workspace/helper-work/4227_topic && python3 run.py > output.txt
"""
import csv, math, bisect, datetime
from collections import Counter
from pathlib import Path
import numpy as np
W=Path.home()/"workspace"; HERE=Path(__file__).resolve().parent
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=0 rerun_configs=2 (H20/H60 premLT20 entry sample; no threshold scan, no portfolio rerun)")
print("REF 4178 funnel premLT20=186/1956=9.51% (dedup-stage, pre-entry-filter; rechecked below) 4126/4131 entry-eligible premLT20=168 H20_complete=164 H60_complete=158")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
Rc=np.where(np.abs(R)>0.25,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)
P=np.cumprod(1+Rc,axis=0)
ew_r=np.zeros(T)
for t in range(1,T):
    ii=np.where(elig[t-1])[0]
    ew_r[t]=Rc[t,ii].mean() if len(ii) else 0.0
ew_logpref=np.concatenate([[0],np.cumsum(np.log1p(ew_r))])
def ew_ret(ei,xi): return math.exp(ew_logpref[xi+1]-ew_logpref[ei+1])-1
code2j={s[2:]:j for j,s in enumerate(syms)}

mp=W/"4117_task/merged_fields.csv"
assert mp.exists(), "merged_fields.csv not found in ~/workspace/4117_task"
print(f"DATA merged_fields={mp}")
rows=list(csv.DictReader(open(mp,encoding='utf-8')))
print(f"FUNNEL merged2101={len(rows)}")
keep=[r for r in rows if r['title_group']=='keep']; print(f"FUNNEL keep={len(keep)}")
both=[r for r in keep if r['amt_high_wan'] and r['cap_yuan']]; print(f"FUNNEL both_fields={len(both)}")
clean=[r for r in both if r['hard_anomaly']!='1']; print(f"FUNNEL excl_hard_anomaly={len(clean)} excluded={len(both)-len(clean)}")
seen=set(); ded=[]
for r in sorted(clean,key=lambda r:(r['announce_date'],r['code'],r['art_code'])):
    k=(r['announce_date'],r['code'])
    if k in seen: continue
    seen.add(k); ded.append(r)
print(f"FUNNEL dedup_same_code_day={len(ded)}")
# prem at dedup stage (4178 funnel stage): needs code in panel + prev close
ded_prem=[]; n_nocode_d=n_noprev_d=0
for r in ded:
    j=code2j.get(r['code'])
    if j is None: n_nocode_d+=1; continue
    ai=bisect.bisect_right(days,r['announce_date'])-1
    if ai<0 or not np.isfinite(Cf[ai,j]) or Cf[ai,j]<=0: n_noprev_d+=1; continue
    ded_prem.append(dict(r,j=j,ai=ai,prem=float(r['cap_yuan'])/Cf[ai,j]-1))
lt_ded=[e for e in ded_prem if e['prem']<0.20]
print(f"FUNNEL dedup_with_prem={len(ded_prem)} nocode={n_nocode_d} noprevclose={n_noprev_d} premLT20_at_dedup={len(lt_ded)} share_of_dedup_with_prem={len(lt_ded)}/{len(ded_prem)}={len(lt_ded)/len(ded_prem)*100:.2f}% share_of_dedup_all={len(lt_ded)}/{len(ded)}={len(lt_ded)/len(ded)*100:.2f}%")
print(f"FUNNEL premLT20_at_dedup_by_announce_year={dict(sorted(Counter(e['announce_date'][:4] for e in lt_ded).items()))}")
# entry stage (4126/4131)
ev=[]; n_nocode=n_noprev=n_noentry=n_inelig=n_lu=0
lt_entry_drops=Counter()
for e in ded_prem:
    r=e; j=e['j']
    ei=bisect.bisect_right(days,r['announce_date'])
    if ei>=T:
        n_noentry+=1
        if e['prem']<0.20: lt_entry_drops['no_entry_day']+=1
        continue
    if not elig[ei,j]:
        n_inelig+=1
        if e['prem']<0.20: lt_entry_drops['ineligible_at_entry']+=1
        continue
    if luS[ei,j]:
        n_lu+=1
        if e['prem']<0.20: lt_entry_drops['sealed_lu_at_entry']+=1
        continue
    ev.append(dict(r,ei=ei,amt=float(r['amt_high_wan'])))
print(f"FUNNEL entry_eligible={len(ev)} nocode={n_nocode_d} noprevclose={n_noprev_d} no_entry_day={n_noentry} ineligible_at_entry={n_inelig} sealed_lu_at_entry={n_lu} entry_days={len(set(e['ei'] for e in ev))}")
print(f"EVENTS announce {min(e['announce_date'] for e in ev)}..{max(e['announce_date'] for e in ev)} by_announce_year={dict(sorted(Counter(e['announce_date'][:4] for e in ev).items()))}")
ev_lt=[e for e in ev if e['prem']<0.20]
print(f"FUNNEL premLT20_entry_eligible={len(ev_lt)} premGE20={len(ev)-len(ev_lt)} share_entry={len(ev_lt)}/{len(ev)}={len(ev_lt)/len(ev)*100:.2f}% premLT20_dropped_at_entry={dict(lt_entry_drops)} premLT20_by_announce_year={dict(sorted(Counter(e['announce_date'][:4] for e in ev_lt).items()))}")
print(f"FUNNEL premLT20_entry_unique_codes={len(set(e['code'] for e in ev_lt))} entry_days={len(set(e['ei'] for e in ev_lt))} prem_min={min(e['prem'] for e in ev_lt):.4f} prem_med={float(np.median([e['prem'] for e in ev_lt])):.4f} prem_max={max(e['prem'] for e in ev_lt):.4f}")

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
        print(f"SUBSET H{Hd} {label} n=0"); return
    exc=np.array([r['excess'] for r in sub]); net=np.array([r['net'] for r in sub])
    wk={}
    for r in sub: wk.setdefault(r['week'],[]).append(r['excess'])
    wk_means=[np.mean(v) for v in wk.values()]
    yrs={}
    for y in range(2021,2027):
        s=[r['excess'] for r in sub if r['announce_date'][:4]==str(y)]
        if s: yrs[y]=(len(s),round(float(np.mean(s)),4))
    print(f"SUBSET H{Hd} {label} n={len(sub)} weeks={len(wk)} unique_codes={len(set(r['code'] for r in sub))} "
          f"net_mean={net.mean():.4f} net_med={np.median(net):.4f} "
          f"ctrl_mean={np.mean([r['ctrl'] for r in sub]):.4f} excess_mean={exc.mean():.4f} excess_med={np.median(exc):.4f} "
          f"excess_p10={np.percentile(exc,10):.4f} excess_p90={np.percentile(exc,90):.4f} "
          f"win_excess={int((exc>0).sum())}/{len(sub)}={(exc>0).mean():.4f} win_net={int((net>0).sum())}/{len(sub)}={(net>0).mean():.4f} "
          f"hit50_net={int((net>=0.5).sum())}/{len(sub)}={(net>=0.5).mean():.4f} weekly_t={tstat(wk_means):.4f} weekly_mean={np.mean(wk_means):.4f} event_t={tstat(exc):.4f} "
          f"excess025_mean={np.mean([r['excess025'] for r in sub]):.4f} excess100_mean={np.mean([r['excess100'] for r in sub]):.4f} years={yrs}")

for Hd in (20,60):
    recs=[]; n_incomplete=0; n_delayed=0; lt_incomplete=0; lt_delayed=0
    for e in ev:
        xi=exit_idx(e,Hd)
        if xi is None:
            n_incomplete+=1
            if e['prem']<0.20: lt_incomplete+=1
            continue
        if xi>e['ei']+Hd:
            n_delayed+=1
            if e['prem']<0.20: lt_delayed+=1
        gross=P[xi,e['j']]/P[e['ei'],e['j']]-1
        ctrl=ew_ret(e['ei'],xi)
        recs.append(dict(e,xi=xi,gross=gross,ctrl=ctrl,net=gross-0.005,
                         excess=gross-0.005-ctrl,excess025=gross-0.0025-ctrl,excess100=gross-0.01-ctrl,
                         week=datetime.date.fromisoformat(days[e['ei']]).isocalendar()[:2]))
    print(f"H{Hd} events_complete={len(recs)} incomplete_beyond_panel={n_incomplete} delayed_exit={n_delayed}")
    lt=[r for r in recs if r['prem']<0.20]; ge=[r for r in recs if r['prem']>=0.20]
    print(f"H{Hd} premLT20_complete={len(lt)} premLT20_incomplete={lt_incomplete} premLT20_delayed_exit={lt_delayed} premGE20_complete={len(ge)}")
    describe(Hd,'premLT20_FULL',lt)
    describe(Hd,'premLT20_seg2021-23',[r for r in lt if r['announce_date']<='2023-12-31'])
    describe(Hd,'premLT20_seg2024-26',[r for r in lt if r['announce_date']>='2024-01-01'])
    describe(Hd,'premGE20_FULL_complement_not_buy',ge)
print("formal_pass=0 (exclusion-evidence descriptive rerun only; premLT20 entry sample, not a buy signal, complement premGE20 not a buy signal, no portfolio rerun, no threshold scan, downgrade observation)")
