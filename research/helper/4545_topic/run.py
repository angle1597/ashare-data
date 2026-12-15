#!/usr/bin/env python3
"""4545 62 capacity: entry-day turnover (amt) of slotted legs, 5%/10% participation.
Frozen 62 engine copied from 4539/4504 (signal t-1 close, entry t close, exit t+10
close, limit-down defer, sealed limit-up no entry, 8 slots, burst-day cand>20 skip,
30 seeds). Capacity only, no new rule, formal_pass=0, paper only.
amt unit: bs_aligned_v2 amt in yuan (verified amt/(close*V)~100, V in lots).
Run: python3 run.py > output.txt"""
import pathlib, datetime, warnings
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
O,C,H,L,V=(d[k].astype(float).copy() for k in 'OCHLV')
ISST=bs['isST'].astype(float); AMT_BS=bs['amt'].astype(float); T,N=C.shape
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=0 capacity_audit_only")
# amt unit check
m=np.isfinite(C)&np.isfinite(V)&np.isfinite(AMT_BS)&(V>0)&(AMT_BS>0)
ratio=(AMT_BS[m]/(C[m]*V[m]))
print(f"AMT_UNIT n={int(m.sum())} amt_over_closeV p5={np.percentile(ratio,5):.2f} p25={np.percentile(ratio,25):.2f} "
      f"med={np.percentile(ratio,50):.2f} p75={np.percentile(ratio,75):.2f} p95={np.percentile(ratio,95):.2f} "
      f"=> amt=yuan, V=lots(100sh); amt_med_yuan={np.median(AMT_BS[m]):.3e}")
main=np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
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
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V)*100,0.0); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
hi60=np.full_like(C,np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2)
off60=Cf/hi60-1
s=days.index(next(x for x in days if x>='2021-01-04')); e=max(i for i,x in enumerate(days) if x<='2026-11-30')
t23=max(i for i,x in enumerate(days) if x<='2023-12-31'); L_=e-s+1
print(f"WINDOW {days[s]}..{days[e]} days={L_} seg_split={days[t23]} universe=mainboard PIT_isST incl_delisted_in_panel")
def tstat(x):
    x=np.asarray(x,float); x=x[np.isfinite(x)]
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x)>2 and x.std(ddof=1)>0 else float('nan')
# benchmark PIT EW
valid=np.isfinite(C)&(np.abs(R)<=0.25)
elig_b=np.zeros_like(valid); elig_b[1:]=(main[None,:]&valid[:-1]&(ISST[:-1]<0.5)&(Cf[:-1]>=3)&valid[1:])
cnt_b=elig_b.sum(1); r_b=np.where(cnt_b>0,np.where(elig_b,R,0).sum(1)/np.maximum(cnt_b,1),0.0)
months={}
for t in range(s,e):
    idx=np.where(elig_b[t])[0]; nxt=np.where(elig_b[t+1])[0]
    w=np.zeros(N); w[idx]=(1/len(idx))*(1+R[t,idx])/(1+r_b[t]); tgt=np.zeros(N); tgt[nxt]=1/len(nxt)
    months[days[t][:7]]=months.get(days[t][:7],0.0)+0.5*np.abs(w-tgt).sum()
def bench_nav(rate):
    nav=np.zeros(L_); eq=1.0
    for k,t in enumerate(range(s,e+1)):
        eq*=(1+r_b[t])
        if t==e or days[t+1][:7]!=days[t][:7]: eq*=(1-rate*months.get(days[t][:7],0.0))
        nav[k]=eq
    return nav
# 62 frozen
def pct_mats(price_floor=3.0):
    elig=main&traded&(nhist>=120)&(Cf>=price_floor)&(ISST<0.5)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
    def pct(x):
        Pp=np.full_like(x,np.nan)
        for t in range(T):
            ii=np.where(elig[t])[0]
            if len(ii)<300: continue
            o=np.argsort(np.argsort(x[t,ii])); Pp[t,ii]=(o+0.5)/len(ii)
        return Pp
    return elig,pct(r20),pct(amt20),pct(off60)
elig,pr,pa,po=pct_mats()
mask=elig&(pr>0.6)&(pa<=0.2)&(po<=0.2)
cv={}; burst_days=0; cand_pre=0
for t in range(s,e):
    cand_pre+=int(mask[t-1].sum())
    if int(mask[t-1].sum())>20: burst_days+=1; continue
    ii=np.where(mask[t-1]&traded[t]&elig[t]&~luS[t])[0]
    if len(ii): cv[t]=ii
print(f"FUNNEL panel_stocks={N} mainboard={int(main.sum())} window_days={L_} cand_pre_burst_stockdays={cand_pre} "
      f"burst_days_skipped={burst_days} CAND62 total={sum(len(v) for v in cv.values())} cand_days={len(cv)}")
def run62(seed,cost):
    K=8; rng=np.random.default_rng(seed)
    cap=np.full(K,0.125); hold_i=np.full(K,-1); ent_f=np.ones(K); exd=np.zeros(K,int)
    eq=np.zeros(L_); legs=0; leg_list=[]; open_leg=[None]*K
    for t in range(s,e+1):
        for j in range(K):
            if hold_i[j]>=0 and t>=exd[j] and ((traded[t,hold_i[j]] and not dnS[t,hold_i[j]]) or t==e):
                gross=float(P[t,hold_i[j]]/ent_f[j]); cap[j]*=float(gross-cost); legs+=1
                lg=open_leg[j]; lg['exit_t']=t; lg['gross']=gross; lg['net']=gross-cost
                leg_list.append(lg); open_leg[j]=None; hold_i[j]=-1
        if t<e and t in cv:
            free=[j for j in range(K) if hold_i[j]<0]
            held=set(h for h in hold_i if h>=0)
            cl=[i for i in cv[t] if i not in held]
            if free and cl:
                pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                tot=float(sum(cap[k]*(P[t,hold_i[k]]/ent_f[k] if hold_i[k]>=0 else 1.0) for k in range(K)))
                for j,i in zip(free,pick):
                    hold_i[j]=int(i); exd[j]=t+10; ent_f[j]=P[t,i]
                    open_leg[j]=dict(seed=seed,slot=j,stock=int(i),sym=syms[int(i)],entry_t=t,
                                     w_entry=float(cap[j]/tot),cap_entry=float(cap[j]))
        v=cap.copy()
        for j in range(K):
            if hold_i[j]>=0: v[j]=cap[j]*P[t,hold_i[j]]/ent_f[j]
        eq[t-s]=v.sum()
    for j in range(K):
        if open_leg[j] is not None:
            lg=open_leg[j]; lg['exit_t']=e+1; lg['gross']=float(P[e,hold_i[j]]/ent_f[j]); lg['net']=lg['gross']-cost
            leg_list.append(lg)
    return eq,legs,leg_list
wk_endk=[]; seen={}
for k,t in enumerate(range(s,e+1)):
    key=datetime.date.fromisoformat(days[t]).isocalendar()[:2]
    if key not in seen: seen[key]=len(wk_endk); wk_endk.append(k)
    else: wk_endk[seen[key]]=k
wk_endk=np.array(wk_endk)
def weekly_log(nav): return np.diff(np.log(nav[wk_endk]))
COSTS=(0.0025,0.005,0.01)
legs05=None
for cost in COSTS:
    rr=[run62(sd,cost) for sd in range(30)]
    eqs=np.array([x[0] for x in rr]); med=np.median(eqs,axis=0)
    b=bench_nav(cost); y=weekly_log(med); x=weekly_log(b)
    dd=float(np.median([np.min(q/np.maximum.accumulate(q)-1) for q in eqs]))
    print(f"COST62 cost={cost:.4f} term={np.median(eqs[:,-1]):.4f} p10={np.percentile(eqs[:,-1],10):.4f} "
          f"p90={np.percentile(eqs[:,-1],90):.4f} dd_med={dd:.4f} seg1={np.median(eqs[:,t23-s]):.4f} "
          f"seg2={np.median(eqs[:,-1]/eqs[:,t23-s]):.4f} week_t={tstat(y):.3f} excess_t_vs_bench={tstat(y-x):.3f} "
          f"legs_med={np.median([x_[1] for x_ in rr]):.0f} bench_term={b[-1]:.4f} bench_week_t={tstat(x):.3f}")
    if cost==0.005: legs05=[x_[2] for x_ in rr]; eqs05=eqs
assert abs(float(np.median(eqs05[:,-1]))-2.7307)<0.00005, np.median(eqs05[:,-1])
print(f"REPLICA_OK 4539/4504 cost05 term={np.median(eqs05[:,-1]):.4f} cand={sum(len(v) for v in cv.values())} cand_days={len(cv)}")

# ---------- capacity ----------
all_legs=[lg for ll in legs05 for lg in ll]
print(f"LEGS pooled30={len(all_legs)} per_seed={len(all_legs)/30:.1f} open_at_end={sum(1 for lg in all_legs if lg['exit_t']==e+1)}")
def q(a): 
    a=np.asarray(a,float); a=a[np.isfinite(a)]
    return dict(n=len(a),min=float(a.min()),p5=float(np.percentile(a,5)),p10=float(np.percentile(a,10)),
                p25=float(np.percentile(a,25)),med=float(np.median(a)),p75=float(np.percentile(a,75)),
                p90=float(np.percentile(a,90)),mean=float(a.mean()))
def fmt(tag,st,unit="wan"):
    f=1e4 if unit=="wan" else 1.0
    print(f"{tag} n={st['n']} min={st['min']/f:.2f} p5={st['p5']/f:.2f} p10={st['p10']/f:.2f} p25={st['p25']/f:.2f} "
          f"med={st['med']/f:.2f} p75={st['p75']/f:.2f} p90={st['p90']/f:.2f} mean={st['mean']/f:.2f} unit={unit}_yuan")
def cap_block(label,legs):
    ent=np.array([AMT_BS[lg['entry_t'],lg['stock']] for lg in legs],float)
    sig=np.array([AMT_BS[lg['entry_t']-1,lg['stock']] for lg in legs],float)
    a20=np.array([amt20[lg['entry_t']-1,lg['stock']] for lg in legs],float)
    ex=np.array([AMT_BS[min(lg['exit_t'],e),lg['stock']] for lg in legs if lg['exit_t']<=e],float)
    w=np.array([lg['w_entry'] for lg in legs],float)
    print(f"CAP {label} legs_pooled={len(legs)} legs_per_seed={len(legs)/30:.1f} w_entry_med={np.median(w):.4f} "
          f"w_p10={np.percentile(w,10):.4f} w_p90={np.percentile(w,90):.4f} amt_missing_entry={int((~np.isfinite(ent)).sum())}")
    fmt(f"CAP {label} entry_amt",q(ent)); fmt(f"CAP {label} signal_amt_tminus1",q(sig))
    fmt(f"CAP {label} amt20_signal",q(a20)); fmt(f"CAP {label} exit_amt_closed_only",q(ex))
    for p in (0.05,0.10):
        fmt(f"CAP {label} single_stock_cap_p{int(p*100)}pct_entry",q(p*ent))
        fmt(f"CAP {label} implied_NAV_cap_p{int(p*100)}pct_entry_div_w",q(p*ent/w))
        # exit implied NAV (approx, w_entry, ignore growth)
        wl=np.array([lg['w_entry'] for lg in legs if lg['exit_t']<=e],float)
        fmt(f"CAP {label} implied_NAV_cap_p{int(p*100)}pct_exit_div_w_approx",q(p*ex/wl))
    # participation at hypothetical NAVs: slot=w*NAV, share=slot/entry_amt
    for nav in (1e5,1e6,1e7,5e7,1e8):
        share=w*nav/ent
        print(f"CAP {label} NAV={nav/1e4:.0f}wan slot_med_wan={np.median(w)*nav/1e4:.2f} "
              f"participation_med={np.median(share)*100:.3f}pct p75={np.percentile(share,75)*100:.3f}pct "
              f"p90={np.percentile(share,90)*100:.3f}pct frac_gt5pct={np.mean(share>0.05):.4f} frac_gt10pct={np.mean(share>0.10):.4f}")
    return ent,w
cap_block("FULL",all_legs)
cap_block("SEG1_2021_23",[lg for lg in all_legs if lg['entry_t']<=t23])
cap_block("SEG2_2024_26",[lg for lg in all_legs if lg['entry_t']>t23])
for yr in range(2021,2027):
    ll=[lg for lg in all_legs if days[lg['entry_t']][:4]==str(yr)]
    if ll: cap_block(f"Y{yr}",ll)
# controls: candidate pool amt (entry day) and PIT universe amt
cand_amt=np.array([AMT_BS[t,i] for t,ii in cv.items() for i in ii],float)
fmt("CONTROL candidate_pool_entry_amt",q(cand_amt))
uni=[]
for t in range(s,e+1):
    ii=np.where(elig_b[t])[0]; uni.append(AMT_BS[t,ii])
uni=np.concatenate(uni); fmt("CONTROL PIT_universe_amt_stockdays",q(uni))
# simultaneous entries per seed-day: sum p*amt and implied NAV=sum(p*amt)/sum(w)
from collections import defaultdict
by=defaultdict(list)
for lg in all_legs: by[(lg['seed'],lg['entry_t'])].append(lg)
multi=[v for v in by.values() if len(v)>1]
print(f"SIMUL entry_seed_days={len(by)} multi_entry_seed_days={len(multi)} max_entries_one_day={max(len(v) for v in by.values())} "
      f"entries_per_entry_day_med={np.median([len(v) for v in by.values()]):.1f}")
for p in (0.05,0.10):
    navs=np.array([sum(p*AMT_BS[lg['entry_t'],lg['stock']] for lg in v)/sum(lg['w_entry'] for lg in v) for v in by.values()])
    fmt(f"SIMUL implied_NAV_cap_p{int(p*100)}pct_per_entry_day",q(navs))
# binding constraint: min(entry,exit) implied NAV per closed leg
closed=[lg for lg in all_legs if lg['exit_t']<=e]
for p in (0.05,0.10):
    navs=np.array([p*min(AMT_BS[lg['entry_t'],lg['stock']],AMT_BS[lg['exit_t'],lg['stock']])/lg['w_entry'] for lg in closed])
    fmt(f"BINDING min_entry_exit_NAV_cap_p{int(p*100)}pct",q(navs))
print("NOTE capacity=ex_post_full_day_amt_participation_arithmetic; entry_at_close_so_full_day_amt_not_known_at_signal; "
      "no_market_impact_model; exit_approx_ignores_growth; formal_pass=0 paper_only_not_live_advice")
