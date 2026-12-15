#!/usr/bin/env python3
"""4131 回购 premLT20 去2024簇后排雷证据复核: 4129口径下 prem<0.20 且剔2024年公告.
机制/排雷假设(先行): 回购价格上限溢价 prem=cap_yuan/公告日含前最近收盘-1 低(<0.20,4066既有阈值,
4121沿用,4126预注册排雷),意味着愿付最高价离现价近:估值信号弱、实施期买盘托底空间小(稍涨即触上限、
买入易停)、更像程序性/护盘表态. 4121 premLT20 两持有期超额全负(H20 -0.0101/t=-1.0012,
H60 -0.0254/t=-3.0297); 4129 又证全量正均值由2024簇撑起. 本项只问: premLT20 的负超额是否
靠2024簇撑起/掩盖? 剔除2024年公告后重算 H20/H60 超额与周t,纯描述排雷证据复核.
不扫阈值、不改门槛、不救活、不重跑组合五线、不作买入信号、补集 prem>=0.20 不作买入/加分;
formal_pass=0 写死(排雷描述非买入候选,不报过线).
口径完全沿用4129/4121: keep+双字段+剔hard_anomaly+同code同日首篇; 主板/上市>=120日/PIT非ST/价>=3/
入场未封涨停; 公告后首交易日收盘入场(T+1),持20/60交易日收盘离场,封跌停/停牌顺延,超面板未完成剔除;
事件超额=个股收益-0.5%往返成本-同期主板elig等权同窗收益(另0.25%/1%); 周t=入场周周均超额跨周t.
唯一新增子集: prem<0.20(严格小于;=0.20不入) 且 announce_date年份!=2024(主结果).
对照(写死,仿4129三组): premLT20_FULL(复核4121/4126) / premLT20_EX2024(主结果) /
premLT20_ONLY2024(簇本身); 另报EX2024内2021-23与2025-26两段与逐年.
试验计数: 新增描述配置2(H20/H60 x premLT20_EX2024),FULL/ONLY2024/分段为复核/对照不作选优; 阈值未扫描.
数据: merged_fields.csv(../4117_task/ 或 ~/workspace/4117_task/); 面板 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
复跑: cd 4131_task && python3 run.py > output.txt
"""
import csv, math, bisect, datetime
from pathlib import Path
import numpy as np
W=Path.home()/"workspace"; HERE=Path(__file__).resolve().parent
d=np.load(W/"18w-work/data/cache_full5_v2.npz",allow_pickle=True)
bs=np.load(W/"18w-work/bs_aligned_v2.npz",allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=2 (H20/H60 premLT20_EX2024 descriptive; no threshold scan, no portfolio rerun)")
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

cand_paths=[HERE.parent/"4117_task/merged_fields.csv", W/"4117_task/merged_fields.csv"]
mp=next((p for p in cand_paths if p.exists()), None)
assert mp is not None, "merged_fields.csv not found in ../4117_task or ~/workspace/4117_task"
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
ev=[]; n_nocode=n_noprev=n_noentry=n_inelig=n_lu=0
for r in ded:
    j=code2j.get(r['code'])
    if j is None: n_nocode+=1; continue
    ai=bisect.bisect_right(days,r['announce_date'])-1
    if ai<0 or not np.isfinite(Cf[ai,j]) or Cf[ai,j]<=0: n_noprev+=1; continue
    prem=float(r['cap_yuan'])/Cf[ai,j]-1
    ei=bisect.bisect_right(days,r['announce_date'])
    if ei>=T: n_noentry+=1; continue
    if not elig[ei,j]: n_inelig+=1; continue
    if luS[ei,j]: n_lu+=1; continue
    ev.append(dict(r,j=j,ai=ai,ei=ei,prem=prem,amt=float(r['amt_high_wan'])))
print(f"FUNNEL entry_eligible={len(ev)} nocode={n_nocode} noprevclose={n_noprev} no_entry_day={n_noentry} ineligible_at_entry={n_inelig} sealed_lu_at_entry={n_lu} entry_days={len(set(e['ei'] for e in ev))}")
from collections import Counter
print(f"EVENTS announce {min(e['announce_date'] for e in ev)}..{max(e['announce_date'] for e in ev)} by_announce_year={dict(sorted(Counter(e['announce_date'][:4] for e in ev).items()))}")
ev_lt=[e for e in ev if e['prem']<0.20]
print(f"FUNNEL premLT20_entry_eligible={len(ev_lt)} premGE20={len(ev)-len(ev_lt)} premLT20_by_announce_year={dict(sorted(Counter(e['announce_date'][:4] for e in ev_lt).items()))} premLT20_ex2024_entry={sum(1 for e in ev_lt if e['announce_date'][:4]!='2024')}")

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
    print(f"SUBSET H{Hd} {label} n={len(sub)} weeks={len(wk)} net_mean={net.mean():.4f} net_med={np.median(net):.4f} "
          f"ctrl_mean={np.mean([r['ctrl'] for r in sub]):.4f} excess_mean={exc.mean():.4f} excess_med={np.median(exc):.4f} "
          f"excess_p10={np.percentile(exc,10):.4f} excess_p90={np.percentile(exc,90):.4f} win_excess={(exc>0).mean():.4f} "
          f"hit50_net={(net>=0.5).mean():.4f} weekly_t={tstat(wk_means):.4f} weekly_mean={np.mean(wk_means):.4f} event_t={tstat(exc):.4f} "
          f"excess025_mean={np.mean([r['excess025'] for r in sub]):.4f} excess100_mean={np.mean([r['excess100'] for r in sub]):.4f} years={yrs}")

for Hd in (20,60):
    recs=[]; n_incomplete=0; n_delayed=0
    for e in ev:
        xi=exit_idx(e,Hd)
        if xi is None: n_incomplete+=1; continue
        if xi>e['ei']+Hd: n_delayed+=1
        gross=P[xi,e['j']]/P[e['ei'],e['j']]-1
        ctrl=ew_ret(e['ei'],xi)
        recs.append(dict(e,xi=xi,gross=gross,ctrl=ctrl,net=gross-0.005,
                         excess=gross-0.005-ctrl,excess025=gross-0.0025-ctrl,excess100=gross-0.01-ctrl,
                         week=datetime.date.fromisoformat(days[e['ei']]).isocalendar()[:2]))
    print(f"H{Hd} events_complete={len(recs)} incomplete_beyond_panel={n_incomplete} delayed_exit={n_delayed}")
    lt=[r for r in recs if r['prem']<0.20]
    print(f"H{Hd} premLT20_complete={len(lt)} premGE20_complete={len(recs)-len(lt)}")
    full=lt
    ex24=[r for r in lt if r['announce_date'][:4]!='2024']
    only24=[r for r in lt if r['announce_date'][:4]=='2024']
    assert len(ex24)+len(only24)==len(full)
    print(f"H{Hd} premLT20_split full={len(full)} ex2024={len(ex24)} only2024={len(only24)} share2024={len(only24)/len(full) if full else float('nan'):.4f}")
    describe(Hd,'premLT20_FULL',full)
    describe(Hd,'premLT20_EX2024',ex24)
    describe(Hd,'premLT20_ONLY2024',only24)
    describe(Hd,'premLT20_EX2024_seg2021-23',[r for r in ex24 if r['announce_date']<='2023-12-31'])
    describe(Hd,'premLT20_EX2024_seg2025-26',[r for r in ex24 if r['announce_date']>='2025-01-01'])
    # contribution accounting: sum of excess, share from 2024 (descriptive identity check)
    sf=sum(r['excess'] for r in full); se=sum(r['excess'] for r in ex24); s24=sum(r['excess'] for r in only24)
    print(f"H{Hd} premLT20_excess_sum full={sf:.4f} ex2024={se:.4f} only2024={s24:.4f} check={se+s24-sf:.6f} share2024_of_sum={(s24/sf if sf!=0 else float('nan')):.4f}")
print("formal_pass=0 (exclusion-evidence descriptive only; premLT20 ex2024, not a buy signal, complement premGE20 not a buy signal, no portfolio rerun, no threshold scan, downgrade observation)")
