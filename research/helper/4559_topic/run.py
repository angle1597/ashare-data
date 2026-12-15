#!/usr/bin/env python3
"""4559 62 max-contributor single-stock removal: terminal & weekly t.
Frozen 62 engine as 4541 (mainboard incl panel delisted, PIT isST<0.5, price>=3,
nhist>=120, bad60=0, r20 pct>0.6/amt20 pct<=0.2/off60 pct<=0.2, burst cand>20 skip,
signal t-1, entry t close, exit t+10 close dnS-defer, sealed luS no entry, 8 slots,
30 seeds). Attribution only, frozen rule unchanged, formal_pass=0.
Max contributor defined at 0.5% cost: stock whose ALL legs removed (no refill,
cash in slot, original schedule) gives largest mean terminal drop over 30 seeds.
Variants: (A) no-refill cash-locked slot on original schedule/rng picks;
(B) refill: stock removed from candidate pool, rerun same 30 seeds (other
candidates may fill slot same/later day). Costs 0.25/0.5/1%, weekly t on median
curve, two segments, PIT mainboard EW bench control.
Run: python3 run.py > output.txt"""
import pathlib, datetime, warnings
from collections import defaultdict
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
print("ITEM 4559 topic=62_max_contributor_removal date=2026-12-15 trials_new=0 formal_pass=0")
print("PREREG max_def=cost0.5%_largest_mean_terminal_drop_all_legs_no_refill variants=norefill_cash_original_schedule,refill_exclude_from_candidates_rerun30seeds")

d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); T,N=C.shape
print(f"FUNNEL npz T={T} N={N} {days[0]}..{days[-1]} isST_true_last={int((ISST[-1]>=0.5).sum())}")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"FUNNEL mainboard_syms={int(main.sum())} nonmain_syms={int((~main).sum())} (panel incl delisted, PIT isST)")
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.0,R)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
nhist=np.cumsum(traded,0); P=np.cumprod(1+Rc,axis=0)
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
t23=max(i for i,x in enumerate(days) if x<='2023-12-31'); L_=e-s+1
print(f"WINDOW {days[s]}..{days[e]} days={L_} seg_split={days[t23]}")

valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=(main[None,:]&valid[:-1]&(ISST[:-1]<0.5)&(Cf[:-1]>=3)&valid[1:])
cnt_b=elig_b.sum(1)
r_b=np.where(cnt_b>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt_b,1),0.0)
print(f"FUNNEL bench_elig_per_day_mean={cnt_b[s:e+1].mean():.1f}")

elig=main&traded&(nhist>=120)&(Cf>=3)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    Pp=np.full_like(x,np.nan)
    for t in range(T):
        ii=np.where(elig[t])[0]
        if len(ii)<300: continue
        o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
    return Pp
pr,pa,po=pct(r20),pct(amt20),pct(off60)
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
cv={}; burst=0; sealed=0; pre_seal=0
for t in range(s,e):
    if int(mask[t-1].sum())>20: burst+=1; continue
    pre=np.where(mask[t-1]&traded[t]&elig[t])[0]
    pre_seal+=len(pre); sealed+=int(luS[t,pre].sum()) if len(pre) else 0
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cv[t]=ii
print(f"FUNNEL elig_stockdays={int(elig[s:e].sum())} cand_stockdays_pre_burst={int(mask[s:e].sum())} burst_skip={burst} "
      f"cand_days={len(cv)} cand_total={sum(len(v) for v in cv.values())} sealed_lu_excluded={sealed}/{pre_seal}")

def run62(seed,cost,mode='base',excl=-1):
    K=8; rng=np.random.default_rng(seed)
    cap=np.full(K,0.125); hold=np.full(K,-1); cash=np.zeros(K,bool)
    ent=np.ones(K); exd=np.zeros(K,int); eq=np.zeros(L_); legs=[]; removed=[]; open_leg=[None]*K
    for t in range(s,e+1):
        for j in range(K):
            if hold[j]>=0 and t>=exd[j] and ((traded[t,hold[j]] and not dnS[t,hold[j]]) or t==e):
                gross=float(P[t,hold[j]]/ent[j]); lg=open_leg[j]
                lg['exit_t']=t; lg['gross']=gross; lg['open_end']=False
                if cash[j]:
                    lg['net']=1.0; removed.append(lg)  # cap unchanged, schedule preserved
                else:
                    cap[j]*=float(gross-cost); lg['net']=gross-cost; legs.append(lg)
                open_leg[j]=None; hold[j]=-1; cash[j]=False
        if t<e and t in cv:
            free=[j for j in range(K) if hold[j]<0]
            held=set(h for h in hold if h>=0)
            cl=[i for i in cv[t] if i not in held and not (mode=='refill' and i==excl)]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                if mode=='refill_same_day' and excl in pick:
                    # preserve all other original picks; replace only excl slot same day
                    rest=[i for i in cl if i not in pick]
                    repl=int(rest[0]) if rest else None  # deterministic, no rng draw: later picks unchanged
                    pick=[(repl if i==excl else i) for i in pick]
                    pairs=[(j,i) for j,i in zip(free,pick) if i is not None]
                else:
                    pairs=list(zip(free,pick))
                for j,i in pairs:
                    hold[j]=int(i); exd[j]=t+10; ent[j]=P[t,i]
                    cash[j]=(mode=='norefill' and int(i)==excl)
                    open_leg[j]=dict(seed=seed,slot=j,stock=int(i),sym=syms[int(i)],entry_t=t)
        v=cap.copy()
        for j in range(K):
            if hold[j]>=0 and not cash[j]: v[j]=cap[j]*P[t,hold[j]]/ent[j]
        eq[t-s]=v.sum()
    slot_final=cap.copy()
    for j in range(K):
        if open_leg[j] is not None:
            gross=float(P[e,hold[j]]/ent[j]); lg=open_leg[j]
            lg['exit_t']=e+1; lg['gross']=gross; lg['open_end']=True
            if cash[j]:
                lg['net']=1.0; removed.append(lg)
            else:
                lg['net']=gross-cost; legs.append(lg); slot_final[j]=cap[j]*gross
    return eq,legs,removed,slot_final

def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
wk_endk=[]; seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen: seen[key]=len(wk_endk); wk_endk.append(k)
    else: wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk)
bench=np.cumprod(1+r_b[s:e+1]); bwk=np.diff(np.log(bench[wk_endk]))
print(f"BENCH gross_term={bench[-1]:.4f} seg1={bench[t23-s]:.4f} seg2={bench[-1]/bench[t23-s]:.4f} "
      f"dd={np.min(bench/np.maximum.accumulate(bench)-1):.4f} week_t={tstat(bwk):.3f} weeks={len(bwk)}")

# ---- identify max contributor at 0.5% (exact no-refill drop) ----
base05=[run62(sd,0.005) for sd in range(30)]
base_term=np.array([q[0][-1] for q in base05])
# group leg factors by (seed,slot,stock): closed f=gross-cost, open_end f=gross (eq mark, cost not yet deducted)
grp=defaultdict(float); grp_n=defaultdict(int)
stock_legs=defaultdict(list)
for sd,q in enumerate(base05):
    for lg in q[1]:
        f=lg['gross'] if lg['open_end'] else lg['gross']-0.005
        key=(sd,lg['slot'],lg['stock']); grp[key]+=np.log(f); grp_n[key]+=1
        stock_legs[lg['stock']].append(lg)
excl_term={st:base_term.copy() for st in stock_legs}
for (sd,slot,st),logf in grp.items():
    sf=base05[sd][3][slot]
    excl_term[st][sd]-=sf*(1.0-np.exp(-logf))
rows=[]
for st,et in excl_term.items():
    lgs=stock_legs[st]; net=np.array([l['gross']-0.005 for l in lgs])
    rows.append(dict(stock=st,sym=syms[st],mean_drop=float(base_term.mean()-et.mean()),
                     med_term_excl=float(np.median(et)),mean_term_excl=float(et.mean()),
                     n_legs=len(lgs),n_seeds=len(set(l['seed'] for l in lgs)),
                     sum_log_net=float(np.log(np.maximum(net,1e-9)).sum()),
                     leg_net_mean=float(net.mean()-1),leg_win=float((net>1).mean())))
rows.sort(key=lambda r:-r['mean_drop'])
print(f"FUNNEL stocks_with_legs={len(rows)} base05_term_mean={base_term.mean():.4f} base05_term_med={np.median(base_term):.4f}")
for rank,r in enumerate(rows[:10],1):
    print(f"TOP{rank} sym={r['sym']} mean_drop={r['mean_drop']:.4f} med_term_excl={r['med_term_excl']:.4f} "
          f"mean_term_excl={r['mean_term_excl']:.4f} legs_pooled={r['n_legs']} seeds_present={r['n_seeds']} "
          f"sum_log_net05={r['sum_log_net']:.4f} leg_net_mean={r['leg_net_mean']:+.4f} leg_win={r['leg_win']:.4f}")
drops=np.array([r['mean_drop'] for r in rows])
print(f"CONTROL_DROP_DIST n_stocks={len(drops)} p50={np.percentile(drops,50):.4f} p90={np.percentile(drops,90):.4f} "
      f"p99={np.percentile(drops,99):.4f} max={drops.max():.4f} min={drops.min():.4f} frac_positive={(drops>0).mean():.4f}")
# cross-check alternative rankings (descriptive)
by_log=max(rows,key=lambda r:r['sum_log_net']); by_med=min(rows,key=lambda r:r['med_term_excl'])
print(f"ALT_RANK by_sum_log_net sym={by_log['sym']} sum_log={by_log['sum_log_net']:.4f} mean_drop={by_log['mean_drop']:.4f}")
print(f"ALT_RANK by_lowest_med_term_excl sym={by_med['sym']} med_term_excl={by_med['med_term_excl']:.4f} mean_drop={by_med['mean_drop']:.4f}")
MAX=rows[0]['stock']; MAXSYM=rows[0]['sym']
ent_days=sorted(set(days[l['entry_t']] for l in stock_legs[MAX]))
print(f"MAX sym={MAXSYM} legs_pooled={rows[0]['n_legs']} seeds_present={rows[0]['n_seeds']} "
      f"entry_days_distinct={len(ent_days)} first_entry={ent_days[0]} last_entry={ent_days[-1]}")
for yr in range(2021,2027):
    sel=[l for l in stock_legs[MAX] if days[l['entry_t']][:4]==str(yr)]
    if sel:
        net=np.array([l['gross']-0.005 for l in sel])
        print(f"MAX_YEAR {yr} legs_pooled={len(sel)} leg_net_mean={net.mean()-1:+.4f} win={(net>1).mean():.4f} max_leg_net={net.max()-1:+.4f}")

# ---- variants x costs ----
def summarize(mode,cost):
    rr=base05 if (mode=='base' and cost==0.005) else [run62(sd,cost,mode,MAX) for sd in range(30)]
    eqs=np.array([q[0] for q in rr]); med=np.median(eqs,axis=0)
    wk=np.diff(np.log(med[wk_endk]))
    legs=[l for q in rr for l in q[1]]; removed=[l for q in rr for l in q[2]]
    closed=[l for l in legs if not l['open_end']]
    net=np.array([l['gross']-cost for l in closed])
    print(f"VAR mode={mode} cost={cost:.4f} term_med={med[-1]:.4f} term_mean={eqs[:,-1].mean():.4f} "
          f"p10={np.percentile(eqs[:,-1],10):.4f} p90={np.percentile(eqs[:,-1],90):.4f} "
          f"dd_medcurve={np.min(med/np.maximum.accumulate(med)-1):.4f} seg1={med[t23-s]:.4f} seg2={med[-1]/med[t23-s]:.4f} "
          f"week_t={tstat(wk):.3f} excess_week_t_vs_bench_gross={tstat(wk-bwk):.3f} weeks={len(wk)} "
          f"legs_med_per_seed={np.median([len(q[1]) for q in rr]):.1f} legs_pooled={len(legs)} removed_legs_pooled={len(removed)} "
          f"leg_net_mean_closed={net.mean()-1:+.4f} leg_win_closed={(net>1).mean():.4f}")
    return med,rr
meds={}
for mode in ('base','norefill','refill_same_day','refill'):
    for cost in (0.0025,0.005,0.01):
        meds[(mode,cost)]=summarize(mode,cost)[0]
# verify ranking formula vs norefill rerun at 0.5%
nr=[run62(sd,0.005,'norefill',MAX) for sd in range(30)]
pred=excl_term[MAX]; actual=np.array([q[0][-1] for q in nr])
print(f"VERIFY norefill_pred_vs_rerun max_abs_diff={np.abs(pred-actual).max():.2e} pred_med={np.median(pred):.4f} rerun_med={np.median(actual):.4f}")
# yearly leg net (0.5%, closed, pooled) per mode
for mode in ('base','norefill','refill_same_day','refill'):
    rr=[run62(sd,0.005,mode,MAX) for sd in range(30)] if mode!='base' else base05
    legs=[l for q in rr for l in q[1] if not l['open_end']]
    parts=[]
    for yr in range(2021,2027):
        sel=[l for l in legs if days[l['entry_t']][:4]==str(yr)]
        if sel: parts.append(f"{yr}:{np.mean([l['gross']-0.005 for l in sel])-1:+.4f}(n{len(sel)})")
    print(f"YEARLEG mode={mode} cost=0.0050 "+" ".join(parts))
print("NOTE attribution only: max chosen in-sample from same sample (winner's-curse direction, drop overstated vs ex-ante); "
      "frozen 62 unchanged, no adoption, paper 0/30, slippage unverified, bench gross (excess descriptive)")
print("formal_pass=0")
