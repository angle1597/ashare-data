#!/usr/bin/env python3
"""4071 回购双门事件研究首跑: 按4066预注册规格, 对4041已解析600篇测持10日.
规格写死不调参: keep + 双字段 + 溢价(cap/公告日含前最近收盘-1)>=20% + 金额上限>=5000万;
公告日后首交易日收盘入场, 持10交易日收盘离场(封跌停/停牌顺延), 8槽等权空槽现金,
同日候选>空槽 30种子随机, 同code持仓期抑制, 往返成本0.5%主列(另0.25/1%描述).
注: 4066前置条件为全量2101篇解析后才跑; 本项按任务对已解析样本首跑, 结论降级观察.
数据: ../4041_task/merged_fields_600.csv; 面板 ~/workspace/18w-work/data/cache_full5_v2.npz
+ ~/workspace/18w-work/bs_aligned_v2.npz (isST PIT). 复跑: cd 4071_task && python3 run.py > output.txt
"""
import csv, math
from pathlib import Path
import numpy as np
W = Path.home()/"workspace"; HERE = Path(__file__).resolve().parent
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials=1 (4066 prereg single config)")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)
P=np.cumprod(1+Rc,axis=0)
code2j={s[2:]:j for j,s in enumerate(syms)}
day_idx={x:i for i,x in enumerate(days)}
import bisect
rows=list(csv.DictReader(open(HERE.parent/"4041_task/merged_fields_600.csv",encoding='utf-8')))
print(f"FUNNEL parsed600={len(rows)}")
keep=[r for r in rows if r['title_group']=='keep']; print(f"FUNNEL keep={len(keep)}")
both=[r for r in keep if r['amt_high_wan'] and r['cap_yuan']]; print(f"FUNNEL both_fields={len(both)}")
# dedup same code same day first
seen=set(); ded=[]
for r in sorted(both,key=lambda r:(r['announce_date'],r['code'],r['art_code'])):
    k=(r['announce_date'],r['code'])
    if k in seen: continue
    seen.add(k); ded.append(r)
print(f"FUNNEL dedup_same_code_day={len(ded)}")
ev=[]; n_nocode=n_noprev=n_prem=n_amt=0
for r in ded:
    j=code2j.get(r['code'])
    if j is None: n_nocode+=1; continue
    ai=bisect.bisect_right(days,r['announce_date'])-1  # announce day or before
    if ai<0 or not np.isfinite(Cf[ai,j]) or Cf[ai,j]<=0: n_noprev+=1; continue
    prem=float(r['cap_yuan'])/Cf[ai,j]-1
    if prem<0.20: n_prem+=1; continue
    if float(r['amt_high_wan'])<5000: n_amt+=1; continue
    ev.append(dict(r, j=j, ai=ai, prem=prem))
print(f"FUNNEL premium_gate_pass={len(ev)+n_amt} premium_fail={n_prem} nocode={n_nocode} noprevclose={n_noprev}")
print(f"FUNNEL amount_gate_pass={len(ev)} amount_fail={n_amt}")
# entry = first trading day after announce_date
cand={}; n_noentry=n_inelig=n_lu=0; ev_in=[]
for e in ev:
    ei=bisect.bisect_right(days,e['announce_date'])
    if ei>=T: n_noentry+=1; continue
    if not elig[ei,e['j']]: n_inelig+=1; continue
    if luS[ei,e['j']]: n_lu+=1; continue
    e['ei']=ei; ev_in.append(e); cand.setdefault(ei,[]).append(e['j'])
print(f"FUNNEL entry_eligible={len(ev_in)} no_entry_day={n_noentry} ineligible_at_entry={n_inelig} sealed_lu_at_entry={n_lu} entry_days={len(cand)}")
print("EVENTS "+" ".join(f"{e['announce_date']}:{e['code']}:prem{e['prem']:.3f}:amt{e['amt_high_wan']}" for e in ev_in))
s=days.index(next(x for x in days if x>='2021-01-04')); e_end=T-1
print(f"WINDOW {days[s]}..{days[e_end]}")
def run(seed,cost,s_,e_,cands):
    rng=np.random.default_rng(seed); K,Hd=8,10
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
def stats(cost,s_,e_,cands,seeds=range(30)):
    terms=[];dds=[];ntr=[];curves=[]
    for sd in seeds:
        eq,tr,_=run(sd,cost,s_,e_,cands); terms.append(eq[-1]);curves.append(eq);ntr.append(len(tr))
        dds.append(np.min(eq/np.maximum.accumulate(eq)-1))
    terms=np.array(terms)
    return dict(med=float(np.median(terms)),p10=float(np.percentile(terms,10)),p90=float(np.percentile(terms,90)),
                dd=float(np.median(dds)),ntr=float(np.median(ntr)),curve=np.median(curves,axis=0))
def rand_cands(seed,univ=None):
    rng=np.random.default_rng(1000+seed); out={}
    for t,cl in cand.items():
        pool=np.where(elig[t]&traded[t]&~luS[t])[0]
        pool=np.array([i for i in pool if i not in set(cl)])
        if univ is not None: pool=np.array([i for i in pool if univ[i]])
        if len(pool): out[t]=list(rng.choice(pool,min(len(cl),len(pool)),replace=False))
    return out
def rand_stats(cost,s_,e_,univ=None):
    terms=[]
    for sd in range(30):
        eq,_,_=run(sd,cost,s_,e_,rand_cands(sd,univ)); terms.append(eq[-1])
    return float(np.median(terms)),float(np.percentile(terms,10)),float(np.percentile(terms,90))
def boot_p10(trades,cost,nb=500):
    f=np.array([1+t[3]-cost for t in trades]); n=len(f)
    if n<16: return float('nan')
    rng=np.random.default_rng(7); per=n//8; out=[]
    for _ in range(nb):
        samp=rng.choice(f,size=per*8,replace=True).reshape(8,per); out.append(np.prod(samp,axis=1).mean())
    return float(np.percentile(out,10))
def seg_cand(a,b,src=None):
    src=cand if src is None else src
    return {t:v for t,v in src.items() if a<=days[t]<=b}
def seg_stats(a,b,cost=0.005,src=None):
    s_=days.index(next(x for x in days if x>=a)); e_=max(i for i,x in enumerate(days) if x<=b)
    return stats(cost,s_,e_,seg_cand(a,b,src))
def evaluate(label,cands,univ=None):
    st=stats(0.005,s,e_end,cands)
    rm,rp10,rp90=rand_stats(0.005,s,e_end,univ) if univ is None else (None,None,None)
    if univ is not None: # random within half, counts from half cand
        terms=[]
        for sd in range(30):
            rng=np.random.default_rng(1000+sd); rc={}
            for t,cl in cands.items():
                pool=np.where(elig[t]&traded[t]&~luS[t]&univ)[0]
                pool=np.array([i for i in pool if i not in set(cl)])
                if len(pool): rc[t]=list(rng.choice(pool,min(len(cl),len(pool)),replace=False))
            eq,_,_=run(sd,0.005,s,e_end,rc); terms.append(eq[-1])
        rm=float(np.median(terms))
    seg1=seg_stats('2021-01-04','2023-12-31',src=cands); seg2=seg_stats('2024-01-01',days[e_end],src=cands)
    _,tr0,delayed=run(0,0.005,s,e_end,cands); bt=boot_p10(tr0,0.005)
    lines=[st['med']>1.44, seg1['med']>1 and seg2['med']>1, st['p10']>1, st['med']-rm>0.2, bt>1]
    print(f"{label} med={st['med']:.4f} p10={st['p10']:.4f} p90={st['p90']:.4f} dd_med={st['dd']:.4f} trades_med={st['ntr']:.0f} delayed_exits_seed0={delayed}")
    print(f"{label} seg2021-23={seg1['med']:.4f} seg2024-26={seg2['med']:.4f} random_med={rm:.4f} incr={st['med']-rm:.4f} boot_p10={bt:.4f} seed0_trades={len(tr0)}")
    print(f"{label} FIVE lines={lines} score={sum(lines)}/5")
    return st,seg1,seg2,rm,bt,lines,tr0
st,seg1,seg2,rm,bt,lines,tr0=evaluate("FULL",cand)
for cost in (0.0025,0.01):
    x=stats(cost,s,e_end,cand); print(f"COST {cost} med={x['med']:.4f} p10={x['p10']:.4f} p90={x['p90']:.4f}")
# diagnostics
rets=np.array([t[3]-0.005 for t in tr0])
print(f"DIAG seed0 trades={len(tr0)} net_ret_mean={rets.mean():.4f} median={np.median(rets):.4f} hit50={(rets>=0.5).mean():.4f} win={(rets>0).mean():.4f}" if len(rets) else "DIAG no trades")
for y in range(2021,2027):
    a,b=f"{y}-01-01",f"{y}-12-31"
    if a>days[e_end]: continue
    x=seg_stats(max(a,'2021-01-04'),min(b,days[e_end]))
    n=sum(len(v) for t,v in cand.items() if a<=days[t]<=b)
    print(f"YEAR {y} cand={n} med={x['med']:.4f} trades_med={x['ntr']:.0f}")
# weekly t on median curve + elig EW control
curve=st['curve']; wk=curve[4::5]; wr=np.diff(np.log(wk))
tstat=wr.mean()/(wr.std(ddof=1)/math.sqrt(len(wr))) if len(wr)>2 else float('nan')
print(f"WEEKLY n={len(wr)} t={tstat:.4f}")
ew=np.ones(T)
for t in range(s+1,e_end+1):
    ii=np.where(elig[t-1])[0]; ew[t]=ew[t-1]*(1+Rc[t,ii].mean()) if len(ii) else ew[t-1]
print(f"CONTROL elig_ew_terminal={ew[e_end]/ew[s]:.4f} (from {days[s]})")
ewk=ew[s:e_end+1][4::5]; ewr=np.diff(np.log(ewk)); m=min(len(wr),len(ewr)); diff=wr[:m]-ewr[:m]
print(f"WEEKLY diff_vs_ew t={diff.mean()/(diff.std(ddof=1)/math.sqrt(m)):.4f} n={m}")
# split half by code last digit
lastdigit=np.array([int(x[-1]) for x in syms]); half_lines={}
for name,univ in [('odd',lastdigit%2==1),('even',lastdigit%2==0)]:
    hc={t:[i for i in v if univ[i]] for t,v in cand.items()}; hc={t:v for t,v in hc.items() if v}
    print(f"HALF {name} cand={sum(len(v) for v in hc.values())}")
    half_lines[name]=evaluate(f"HALF_{name}",hc,univ)[5]
formal=1 if all(lines) and all(half_lines['odd']) and all(half_lines['even']) else 0
print(f"formal_pass={formal} (full {sum(lines)}/5 odd {sum(half_lines['odd'])}/5 even {sum(half_lines['even'])}/5; parsed-sample only, 4066 full-2101 precondition unmet)")
