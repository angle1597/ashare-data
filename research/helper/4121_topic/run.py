#!/usr/bin/env python3
"""4121 回购公告后20/60日超额收益分格(七格全量2101篇,4091/4092口径重测).
机制: 回购=管理层估值信号+后续真实买盘(强制/半强制流,实施期数月),金额上限越大潜在买盘/信号越强,
价上限溢价越大愿付价越高;但公告多已预期、买量受限,慢变量,未必有20/60日超额,本项只测不假设成立.
写死规格(事前,不扫阈值): keep+双字段+剔hard_anomaly=1(4117标注共2篇:600577在keep+双字段内剔除,600579为hetero且cap缺失本不在样本内);同code同日首篇.
分格只用既有4066门槛: amt_high>=5000万 与 premium>=20% 的2x2四格+边际+全样本.
 premium=cap/公告日(含)前最近交易日收盘-1 (公告时可知).
入场: 公告日后首交易日收盘(T+1,公告盘后可知保守假设,沿用4071);入场须主板/上市>=120日/PIT非ST/价>=3/未封涨停.
持20或60交易日收盘离场,封跌停/停牌顺延;超出面板末日未完成事件剔除并计数.
事件超额=个股净收益(扣往返成本)-同期主板elig等权收益(同入场-离场窗);成本主列0.5%,另0.25/1%.
组合五线: 全样本8槽等权空槽现金,同日超槽30种子随机,同code持仓抑制(沿用4071引擎口径).
五线 L1终值中位>1.44 L2两段均>1 L3 p10>1 L4相对同期随机增量>0.2 L5交易bootstrap p10>1;
formal_pass须全样本+代码末位奇/偶每半五线全过(每持有期分别判),任一不过=0.
试验计数: 事件分格(全样本+四格+2边际对=9组)x2持有期=18 + 组合主配置2 =20个已报告配置;阈值未扫描.
数据: ../4117_task/merged_fields.csv; 面板 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
复跑: cd 4121_task && python3 run.py > output.txt  (产出 bins.csv, events.csv)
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
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials=20 (9 groups x2 horizons event + 2 portfolio; thresholds 5000wan/20% from 4066, no scan)")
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
# elig EW daily return (hold elig[t-1] into t), prefix log for window control
ew_r=np.zeros(T)
for t in range(1,T):
    ii=np.where(elig[t-1])[0]
    ew_r[t]=Rc[t,ii].mean() if len(ii) else 0.0
ew_logpref=np.concatenate([[0],np.cumsum(np.log1p(ew_r))])  # ew_logpref[t+1]-ew_logpref[ei+1]=log ret ei->t
def ew_ret(ei,xi): return math.exp(ew_logpref[xi+1]-ew_logpref[ei+1])-1
code2j={s[2:]:j for j,s in enumerate(syms)}

rows=list(csv.DictReader(open(HERE.parent/"4117_task/merged_fields.csv",encoding='utf-8')))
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
print(f"EVENTS announce {min(e['announce_date'] for e in ev)}..{max(e['announce_date'] for e in ev)} entry {days[min(e['ei'] for e in ev)]}..{days[max(e['ei'] for e in ev)]}")

def exit_idx(e,Hd):
    xi=e['ei']+Hd
    while xi<T and not (traded[xi,e['j']] and not dnS[xi,e['j']]): xi+=1
    return xi if xi<T else None

def group_of(e):
    a=e['amt']>=5000; p=e['prem']>=0.20
    return f"amt{'GE' if a else 'LT'}5000_prem{'GE' if p else 'LT'}20"
GROUPS=['ALL','amtGE5000_premGE20','amtGE5000_premLT20','amtLT5000_premGE20','amtLT5000_premLT20',
        'amtGE5000','amtLT5000','premGE20','premLT20']
def in_group(e,g):
    if g=='ALL': return True
    if g=='amtGE5000': return e['amt']>=5000
    if g=='amtLT5000': return e['amt']<5000
    if g=='premGE20': return e['prem']>=0.20
    if g=='premLT20': return e['prem']<0.20
    return group_of(e)==g

def tstat(x):
    x=np.array(x,float)
    if len(x)<3 or x.std(ddof=1)==0: return float('nan')
    return float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

bin_rows=[]; event_rows=[]
for Hd in (20,60):
    recs=[]; n_incomplete=0; n_delayed=0
    for e in ev:
        xi=exit_idx(e,Hd)
        if xi is None: n_incomplete+=1; continue
        if xi>e['ei']+Hd: n_delayed+=1
        gross=P[xi,e['j']]/P[e['ei'],e['j']]-1
        ctrl=ew_ret(e['ei'],xi)
        rec=dict(e,xi=xi,gross=gross,ctrl=ctrl,
                 net=gross-0.005, excess=gross-0.005-ctrl,
                 excess025=gross-0.0025-ctrl, excess100=gross-0.01-ctrl,
                 week=datetime.date.fromisoformat(days[e['ei']]).isocalendar()[:2])
        recs.append(rec)
        event_rows.append([Hd,e['announce_date'],days[e['ei']],days[xi],e['code'],group_of(e),
                           f"{e['amt']:.1f}",f"{e['prem']:.4f}",f"{gross:.6f}",f"{ctrl:.6f}",f"{rec['excess']:.6f}"])
    print(f"H{Hd} events_complete={len(recs)} incomplete_beyond_panel={n_incomplete} delayed_exit={n_delayed}")
    for g in GROUPS:
        sub=[r for r in recs if in_group(r,g)]
        if not sub:
            print(f"BIN H{Hd} {g} n=0"); continue
        exc=np.array([r['excess'] for r in sub]); net=np.array([r['net'] for r in sub])
        # weekly t: weekly mean excess across entry weeks
        wk={}
        for r in sub: wk.setdefault(r['week'],[]).append(r['excess'])
        wk_means=[np.mean(v) for v in wk.values()]
        seg={}
        for nm,(a,b) in [('2021-23',('2021-01-01','2023-12-31')),('2024-26',('2024-01-01','2026-12-31'))]:
            s=[r['excess'] for r in sub if a<=r['announce_date']<=b]
            seg[nm]=(len(s),float(np.mean(s)) if s else float('nan'),float(np.median(s)) if s else float('nan'))
        yrs={}
        for y in range(2021,2027):
            s=[r['excess'] for r in sub if r['announce_date'][:4]==str(y)]
            if s: yrs[y]=(len(s),round(float(np.mean(s)),4))
        line=(f"BIN H{Hd} {g} n={len(sub)} weeks={len(wk)} net_mean={net.mean():.4f} net_med={np.median(net):.4f} "
              f"ctrl_mean={np.mean([r['ctrl'] for r in sub]):.4f} excess_mean={exc.mean():.4f} excess_med={np.median(exc):.4f} "
              f"excess_p10={np.percentile(exc,10):.4f} excess_p90={np.percentile(exc,90):.4f} win_excess={(exc>0).mean():.4f} "
              f"hit50_net={(net>=0.5).mean():.4f} weekly_t={tstat(wk_means):.4f} event_t={tstat(exc):.4f} "
              f"excess025_mean={np.mean([r['excess025'] for r in sub]):.4f} excess100_mean={np.mean([r['excess100'] for r in sub]):.4f} "
              f"seg2021-23 n={seg['2021-23'][0]} mean={seg['2021-23'][1]:.4f} med={seg['2021-23'][2]:.4f} "
              f"seg2024-26 n={seg['2024-26'][0]} mean={seg['2024-26'][1]:.4f} med={seg['2024-26'][2]:.4f} years={yrs}")
        print(line)
        bin_rows.append([Hd,g,len(sub),len(wk),f"{net.mean():.6f}",f"{np.median(net):.6f}",
                         f"{exc.mean():.6f}",f"{np.median(exc):.6f}",f"{tstat(wk_means):.6f}",
                         seg['2021-23'][0],f"{seg['2021-23'][1]:.6f}",seg['2024-26'][0],f"{seg['2024-26'][1]:.6f}"])

with open(HERE/"bins.csv","w",newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['horizon','group','n','weeks','net_mean','net_med','excess_mean','excess_med','weekly_t','seg2123_n','seg2123_excess_mean','seg2426_n','seg2426_excess_mean']); w.writerows(bin_rows)
with open(HERE/"events.csv","w",newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['horizon','announce_date','entry_date','exit_date','code','cell','amt_high_wan','premium','gross_ret','control_ew_ret','excess_net05']); w.writerows(event_rows)

# ---- portfolio five-line (ALL, per horizon), 4071 engine ----
s=days.index(next(x for x in days if x>='2021-01-04')); e_end=T-1
print(f"WINDOW {days[s]}..{days[e_end]}")
def run(seed,cost,s_,e_,cands,Hd):
    rng=np.random.default_rng(seed); K=8
    cap=np.full(K,1.0/K); hold=np.full(K,-1); ent=np.zeros(K,int); exd=np.zeros(K,int)
    eq=np.zeros(e_-s_+1); trades=[]; delayed=0
    for t in range(s_,e_+1):
        for j in range(K):
            i=hold[j]
            if i>=0 and t>=exd[j]:
                if (traded[t,i] and not dnS[t,i]) or t==e_:
                    if t>exd[j]: delayed+=1
                    r=P[t,i]/P[ent[j],i]-1; cap[j]*=(1+r-cost); hold[j]=-1
                    trades.append((ent[j],t,int(i),r))
        if t<e_ and t in cands:
            free=[j for j in range(K) if hold[j]<0]; held=set(h for h in hold if h>=0)
            cl=[i for i in cands[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
        eq[t-s_]=v.sum()
    return eq,trades,delayed
def stats(cost,s_,e_,cands,Hd,seeds=range(30)):
    terms=[];dds=[];ntr=[];curves=[]
    for sd in seeds:
        eq,tr,_=run(sd,cost,s_,e_,cands,Hd); terms.append(eq[-1]);curves.append(eq);ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms=np.array(terms)
    return dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),p90=float(np.percentile(terms,90)),
                dd=float(np.median(dds)),ntr=float(np.median(ntr)),curve=np.median(curves,axis=0))
def boot_p10(trades,cost,nb=500):
    f=np.array([1+t[3]-cost for t in trades]); n=len(f)
    if n<16: return float('nan')
    rng=np.random.default_rng(7); per=n//8; out=[]
    for _ in range(nb):
        samp=rng.choice(f,size=per*8,replace=True).reshape(8,per); out.append(np.prod(samp,axis=1).mean())
    return float(np.percentile(out,10))
def seg_stats(a,b,cands,Hd,cost=0.005):
    s_=days.index(next(x for x in days if x>=a)); e_=max(i for i,x in enumerate(days) if x<=b)
    return stats(cost,s_,e_,{t:v for t,v in cands.items() if a<=days[t]<=b},Hd)
_pool_cache={}
def pool_for(t,univ_key,univ):
    k=(t,univ_key)
    if k not in _pool_cache:
        pool=np.where(elig[t]&traded[t]&~luS[t])[0]
        if univ is not None: pool=pool[univ[pool]]
        _pool_cache[k]=pool
    return _pool_cache[k]
def evaluate(label,cands,Hd,univ=None):
    st=stats(0.005,s,e_end,cands,Hd)
    terms=[]; uk='all' if univ is None else ('odd' if univ[lastdigit%2==1].all() else 'even')
    for sd in range(30):
        rng=np.random.default_rng(1000+sd); rc={}
        for t,cl in cands.items():
            pool=pool_for(t,uk,univ); clset=set(cl); k=min(len(cl),len(pool))
            pick=[]
            while len(pick)<k:
                cand_i=int(pool[rng.integers(len(pool))])
                if cand_i not in clset and cand_i not in pick: pick.append(cand_i)
            if pick: rc[t]=pick
        eq,_,_=run(sd,0.005,s,e_end,rc,Hd); terms.append(eq[-1])
    rm=float(np.median(terms))
    seg1=seg_stats('2021-01-04','2023-12-31',cands,Hd); seg2=seg_stats('2024-01-01',days[e_end],cands,Hd)
    _,tr0,delayed=run(0,0.005,s,e_end,cands,Hd); bt=boot_p10(tr0,0.005)
    lines=[st['med']>1.44, seg1['med']>1 and seg2['med']>1, st['p10']>1, st['med']-rm>0.2, bt>1]
    print(f"{label} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f} delayed_exits_seed0={delayed}")
    print(f"{label} seg2021-23={seg1['med']:.4f} seg2024-26={seg2['med']:.4f} random_med={rm:.4f} incr={st['med']-rm:.4f} boot_p10={bt:.4f} seed0_trades={len(tr0)}")
    print(f"{label} FIVE lines={lines} score={sum(lines)}/5")
    return st,seg1,seg2,rm,bt,lines,tr0

cand={}
for e in ev: cand.setdefault(e['ei'],[]).append(e['j'])
lastdigit=np.array([int(x[-1]) for x in syms])
for Hd in (20,60):
    st,seg1,seg2,rm,bt,lines,tr0=evaluate(f"PORT_H{Hd}_FULL",cand,Hd)
    for cost in (0.0025,0.01):
        x=stats(cost,s,e_end,cand,Hd); print(f"PORT_H{Hd} COST {cost} med={x['med']:.4f} p10={x['p10']:.4f} p90={x['p90']:.4f}")
    for y in range(2021,2027):
        a,b=f"{y}-01-01",f"{y}-12-31"
        if a>days[e_end]: continue
        x=seg_stats(max(a,'2021-01-04'),min(b,days[e_end]),cand,Hd)
        n=sum(len(v) for t,v in cand.items() if a<=days[t]<=b)
        print(f"PORT_H{Hd} YEAR {y} cand={n} med={x['med']:.4f} trades_med={x['ntr']:.0f}")
    curve=st['curve']; wk=curve[4::5]; wr=np.diff(np.log(wk))
    ew=np.ones(T)
    for t in range(s+1,e_end+1): ew[t]=ew[t-1]*(1+ew_r[t])
    ewk=ew[s:e_end+1][4::5]; ewr=np.diff(np.log(ewk)); m=min(len(wr),len(ewr)); diff=wr[:m]-ewr[:m]
    print(f"PORT_H{Hd} WEEKLY n={len(wr)} t={tstat(wr):.4f} diff_vs_ew_t={tstat(diff):.4f} control_ew_terminal={ew[e_end]/ew[s]:.4f}")
    half_lines={}
    for name,univ in [('odd',lastdigit%2==1),('even',lastdigit%2==0)]:
        hc={t:[i for i in v if univ[i]] for t,v in cand.items()}; hc={t:v for t,v in hc.items() if v}
        print(f"PORT_H{Hd} HALF {name} cand={sum(len(v) for v in hc.values())}")
        half_lines[name]=evaluate(f"PORT_H{Hd}_HALF_{name}",hc,Hd,univ)[5]
    formal=1 if all(lines) and all(half_lines['odd']) and all(half_lines['even']) else 0
    print(f"PORT_H{Hd} formal_pass={formal} (full {sum(lines)}/5 odd {sum(half_lines['odd'])}/5 even {sum(half_lines['even'])}/5; 2101 full parsed)")
print("formal_pass=0 unless both horizons above show 1 (see per-horizon lines); full 2101 parsed; formal_pass per horizon above, downgrade observation unless 1")
