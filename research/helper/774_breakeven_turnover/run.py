#!/usr/bin/env python3
"""774 成本0.25/0.5/1%三档下盈亏平衡换手率. Paper only, no orders, no new parameter search (trials=0).
W4 frozen (761/44 caliber): LU t-1, no LU t-2, main, PIT non-ST t-1, close>=3, rp60<=0.5;
 entry t open in [0.96,0.97]xprev close, buy open, sell next-day close (defer susp/limit-down);
 single stock 10k 100-share lot, 30 seeds. factor=1+f*(r-cost).
Cold frozen (769: P1 cold_A + 62 entry-gate): elig=main&traded&nhist>=120&Cf>=3&~isST&bad60==0;
 mask pct(r20)>0.6 & pct(off60)<=0.2 & pct(amt20)<=0.2; gate entry-day main EW>MA20;
 entry signal+1 close (skip sealed LU/susp), 8 slots, hold 10d close sell (defer), slot factor=(1+r-cost).
Panic leg: frozen_rules.json not found locally and TODO P1 line gives only terminal 2.0441, no
 slots/hold/entry rule -> NOT computed here, marked unverified (do not invent rule).
Definitions:
 years = window trading days/252. turnover_rt/yr = (trades/yr)*avg entry weight
   (W4 weight=lot frac f; cold weight=1/8 nominal slot). One-way turnover = rt/2.
 gross edge/trade = pooled gross r over 30 seeds (selection randomness only, trades overlap).
 breakeven cost c*: bisection on median terminal over 30 seeds =1, exact from recorded trade lists.
 annual drag(tier) approx = turnover_rt*cost; exact log drag/yr=(ln term_med(0)-ln term_med(c))/years.
 breakeven turnover(tier) = G/c where G=ln term_med(0)/years (gross log return/yr);
   ratio actual/breakeven = turnover_rt*c/G (<1 profitable at that tier, approx log-linear).
Data cache_full5_v2.npz + bs_aligned_v2.npz (env W4_DATA_DIR overrides dir, as 761).
"""
import os, json, warnings, datetime as dt
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats
BASE=os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
d=np.load(f'{BASE}/data/cache_full5_v2.npz',allow_pickle=True)
O,C,H,L,V=[d[k].astype(float) for k in 'OCHLV']
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
T,N=C.shape
b=np.load(f'{BASE}/bs_aligned_v2.npz',allow_pickle=True); ISST=b['isST'].astype(bool)
assert list(b['days'])==days and list(b['syms'])==syms
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'DATA774 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
traded=np.isfinite(C)&(np.nan_to_num(V)>0)
Cf=C.copy()
for t in range(1,T): Cf[t]=np.where(np.isfinite(Cf[t]),Cf[t],Cf[t-1])
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
bad=np.abs(R)>0.25; Rc=np.where(bad,0.,R); valid=np.isfinite(C)&~bad
LU=valid&(R>=0.095)
Hf=np.where(np.isfinite(H),H,Cf); Lf=np.where(np.isfinite(L),L,Cf)
luS=traded&(R>=0.095)&(Cf>=Hf*0.999); dnS=traded&(R<=-0.095)&(Cf<=Lf*1.001)
yrs=np.array([int(x[:4]) for x in days]); didx={x:i for i,x in enumerate(days)}
S,E=didx['2021-01-04'],didx['2026-11-30']
YEARS=(E-S+1)/252.0
print(f'WINDOW774 {days[S]}..{days[E]} trading_days={E-S+1} years252={YEARS:.4f}')
print('PANIC774 frozen_rules.json not found locally; TODO P1 line only terminal=2.0441, rule details unverified -> panic leg not computed')

# ---------- shared stats ----------
def bisect_breakeven(term_fn, lo=0.0, hi=0.30):
    # term_fn(c)=median terminal; assume decreasing, term_fn(lo)>1>term_fn(hi) else report bounds
    flo,fhi=term_fn(lo),term_fn(hi)
    if flo<=1: return float('nan'),flo,fhi
    if fhi>1: return float('nan'),flo,fhi
    for _ in range(60):
        mid=(lo+hi)/2
        if term_fn(mid)>1: lo=mid
        else: hi=mid
    return (lo+hi)/2,flo,fhi

def report_line(name, terms_by_cost, trades_pooled, ntr_med, hold_med, weight_avg, invested_frac, cstar):
    # trades_pooled: list of gross r; terms_by_cost dict cost->array30
    med={c:float(np.median(v)) for c,v in terms_by_cost.items()}
    G=np.log(med[0.0])/YEARS if med[0.0]>0 else float('nan')
    tpy=ntr_med/YEARS; turnover=tpy*weight_avg
    r=np.array(trades_pooled)
    print(f"LINE774 {name} ntr_med={ntr_med} trades_per_year={tpy:.4f} hold_days_med={hold_med:.4f} "
          f"weight_avg={weight_avg:.4f} turnover_rt_per_year={turnover:.4f} turnover_oneway_per_year={turnover/2:.4f} "
          f"invested_frac={invested_frac:.4f}")
    print(f"EDGE774 {name} pooled_trades={len(r)} gross_mean={r.mean():.4f} gross_median={np.median(r):.4f} "
          f"win_gross={np.mean(r>0):.4f} gross_logret_per_year_G={G:.4f} term_med_cost0={med[0.0]:.4f}")
    print(f"BREAKEVEN_COST774 {name} c_star_median_terminal_eq1={cstar:.4f} ({cstar*100:.4f}% roundtrip) "
          f"check_term_at_cstar={float(np.median(terms_by_cost['cstar'])):.4f}" if 'cstar' in terms_by_cost else
          f"BREAKEVEN_COST774 {name} c_star={cstar}")
    for c in (0.0025,0.005,0.01):
        drag_approx=turnover*c
        drag_exact=(np.log(med[0.0])-np.log(med[c]))/YEARS if med[c]>0 else float('nan')
        be_turn=G/c if c>0 else float('nan')
        ratio=turnover/be_turn if be_turn and np.isfinite(be_turn) else float('nan')
        print(f"TIER774 {name} cost={c:.4%} term_med={med[c]:.4f} drag_approx_per_year={drag_approx:.4f} "
              f"drag_exact_log_per_year={drag_exact:.4f} breakeven_turnover_rt_per_year={be_turn:.4f} "
              f"actual_over_breakeven={ratio:.4f} headroom_x={1/ratio if ratio>0 else float('nan'):.4f}")
    return dict(med=med,G=G,turnover=turnover,tpy=tpy)

def p2_stats(name, terms05, dd_med, seg, yr, weekly, ctrl_med, roll_str):
    print(f"P2_774 {name} term05_med={np.median(terms05):.4f} p10={np.percentile(terms05,10):.4f} "
          f"p90={np.percentile(terms05,90):.4f} dd_medseed_or_med={dd_med:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} "
          f"yr={json.dumps(yr)} weekly_n={weekly[0]} weekly_mean_excess={weekly[1]:.4f} weekly_t={weekly[2]:.2f} "
          f"weekly_p={weekly[3]:.4f} ew_term={weekly[4]:.4f} ctrl_rand_med05={ctrl_med:.4f} "
          f"diff_med={np.median(terms05)-ctrl_med:.4f} roll={roll_str}")

def weekly_t(curve_daily, s_idx):
    # curve_daily aligned days[s_idx..E]; EW daily main-board (769 mret def) same span
    lr=np.diff(np.log(np.maximum(curve_daily,1e-12)))
    br=mret[s_idx+1:E+1]
    wk={}
    for i,dd in enumerate(days[s_idx+1:E+1]):
        k=dt.date.fromisoformat(dd).isocalendar()[:2]
        wk.setdefault(k,[0.,0.]); wk[k][0]+=lr[i]; wk[k][1]+=br[i]
    a=np.array([wk[k][0] for k in sorted(wk)]); bb=np.array([wk[k][1] for k in sorted(wk)])
    tt,pp=stats.ttest_rel(a,bb)
    return len(a),float(np.mean(a-bb)),float(tt),float(pp),float(np.exp(bb.sum()))

# EW daily (769 def) for gate + weekly
m_ew=main&traded&~bad&(np.arange(T)[:,None]>0)
mret=np.array([Rc[t,m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl=np.cumprod(1+mret); ma20=pd.Series(lvl).rolling(20).mean().values; above=lvl>ma20

# ================= W4 (761 exact) =================
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60); CAP=10_000.0
def exit_day(en,i):
    x=en+1
    while x<T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i]<=-0.095)): x+=1
    return x if x<T and np.isfinite(C[x,i]) else None
def lot_frac(price):
    if not np.isfinite(price) or price<=0: return 0.0
    sh=int(CAP//(price*100))*100
    return sh*price/CAP if sh>0 else 0.0
def build_w4():
    sig,pool,n_cand={},{},0
    for t in range(S+1,E):
        cand=np.where(LU[t-1]&~LU[t-2]&main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3)
                      &np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5))[0]
        n_cand+=len(cand)
        if len(cand):
            op=O[t,cand]/Cf[t-1,cand]; keep=cand[(op>=0.96)&(op<=0.97)]
            if len(keep): sig[t]=[int(i) for i in keep]
        pool[t]=[int(i) for i in np.where(main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3))[0]]
    return sig,pool,n_cand
def run_w4(sig,seed0=0,lo=None,hi=None,entry_days=None):
    lo=S if lo is None else lo; hi=E if hi is None else hi; out=[]
    for sd in range(30):
        rng=np.random.default_rng(seed0+sd); tl=[]; free=lo
        for en in sorted(entry_days if entry_days is not None else sig):
            if en<lo or en>=hi or en<free: continue
            idx=[i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i=int(rng.choice(idx)); x=exit_day(en,i)
            if x is None or x<=en: continue
            tl.append((en,x,i)); free=x+1
        trades,free2=[],lo
        for en,x,i in tl:
            if en<free2: continue
            f=lot_frac(O[en,i])
            if f<=0: continue
            trades.append(dict(en=en,x=x,i=i,r=float(C[x,i]/O[en,i]-1),f=float(f),yr=int(yrs[en])))
            free2=x+1
        out.append(trades)
    return out
def w4_terms(trades_by_seed,cost):
    return np.array([float(np.prod([1+t['f']*(t['r']-cost) for t in tr] or [1.0])) for tr in trades_by_seed])
sig,pool,n_cand=build_w4()
print(f'FUNNEL774 W4 cand={n_cand} signal_days={len(sig)} signals={sum(len(v) for v in sig.values())}')
w4_trades=run_w4(sig)
w4_terms_by={c:w4_terms(w4_trades,c) for c in (0.0,0.0025,0.005,0.01)}
cstar_w4,_,_=bisect_breakeven(lambda c: float(np.median(w4_terms(w4_trades,c))))
w4_terms_by['cstar']=w4_terms(w4_trades,cstar_w4)
pooled=[t['r'] for tr in w4_trades for t in tr]
ntr_med=int(np.median([len(tr) for tr in w4_trades]))
hold_med=float(np.median([t['x']-t['en'] for tr in w4_trades for t in tr]))
w_avg=float(np.mean([t['f'] for tr in w4_trades for t in tr]))
inv=float(np.median([sum((t['x']-t['en'])*t['f'] for t in tr)/(E-S+1) for tr in w4_trades]))
res_w4=report_line('W4',w4_terms_by,pooled,ntr_med,hold_med,w_avg,inv,cstar_w4)
# W4 P2 extras: dd/seg/yr from median seed at 0.5%, daily curve median seed, ctrl, roll24m
terms05=w4_terms_by[0.005]; med_seed=w4_trades[int(np.argsort(terms05)[15])]
eq,curve=1.0,[1.0]
for t in med_seed: eq*=1+t['f']*(t['r']-0.005); curve.append(eq)
curve=np.array(curve); dd=float(np.min(curve/np.maximum.accumulate(curve)-1))
def seg_w4(m): return float(np.median([np.prod([1+t['f']*(t['r']-0.005) for t in tr if m(t['yr'])] or [np.nan]) for tr in w4_trades]))
yr_w4={}
for y in range(2021,2027):
    vals=[float(np.prod([1+t['f']*(t['r']-0.005) for t in tr if t['yr']==y] or [np.nan])) for tr in w4_trades]
    yr_w4[y]=None if np.all(np.isnan(vals)) else round(float(np.nanmedian(vals)),4)
daily=np.ones(E-S+1); eq=1.0; ti=0
for t in med_seed:
    for day in range(t['en'],t['x']+1):
        if S<=day<=E: daily[day-S]=eq*(1+t['f']*(Cf[day,t['i']]/O[t['en'],t['i']]-1))
    eq*=1+t['f']*(t['r']-0.005)
    if t['x']+1<=E: daily[t['x']+1-S:]=eq
ctrl_w4=float(np.median(w4_terms(run_w4(pool,seed0=1000,entry_days=list(sig)),0.005)))
roll=[]
for a in range(2021,2025):
    lo=next(i for i in range(S,E) if yrs[i]==a); hi=next((i for i in range(S,E) if yrs[i]==a+2),E)
    roll.append(f"{days[lo]}..{days[hi-1]}:{np.median(w4_terms(run_w4(sig,lo=lo,hi=hi),0.005)):.4f}")
p2_stats('W4',terms05,dd,(seg_w4(lambda y:y<=2023),seg_w4(lambda y:y>=2024)),yr_w4,
         weekly_t(daily,S),ctrl_w4,';'.join(roll)+' (24m step12m pseudo-OOS)')

# ================= Cold (769 exact, entry gate) =================
def rsum(x,w):
    cs=np.cumsum(x,0,dtype=float); out=cs.copy(); out[w:]=cs[w:]-cs[:-w]; return out
bad60=rsum(bad,61); AMT=np.where(traded,Cf*np.nan_to_num(V),0.); amt20=rsum(AMT,20)/20
r20=np.full_like(C,np.nan); r20[20:]=Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60=np.full_like(C,np.nan); hi60[59:]=np.nanmax(sw(Hf,60,axis=0),axis=2); off60=Cf/hi60-1
nhist=np.cumsum(traded,0)
elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)&(bad60==0)&np.isfinite(r20)&np.isfinite(off60)&(amt20>0)
def pct(x):
    P=np.full_like(x,np.nan)
    for t in range(T):
        idx=np.where(elig[t])[0]
        if len(idx)<300: continue
        o=np.argsort(np.argsort(x[t,idx])); P[t,idx]=(o+0.5)/len(idx)
    return P
mask=elig&(pct(r20)>0.6)&(pct(off60)<=0.2)&(pct(amt20)<=0.2)
P=np.cumprod(1+Rc,axis=0)
print(f"FUNNEL774 COLD cand_stockdays={int(mask.sum())} cand_days={int((mask.sum(1)>0).sum())}")
def run_cold(mask_=None,start='2021-01-04',end='2026-11-30',costs=(0.0,0.0025,0.005,0.01),record=False):
    mask_=mask if mask_ is None else mask_
    s=days.index(next(x for x in days if x>=start)); e=max(i for i,x in enumerate(days) if x<=end)
    cands=[None]*T
    for t in range(s,e):
        if not above[t]: continue
        idx=np.where(mask_[t-1]&traded[t]&~luS[t]&elig[t])[0]
        if len(idx): cands[t]=idx
    nc=len(costs); fin=np.zeros((30,nc)); mdd=np.zeros((30,nc)); curves=[]; all_trades=[]
    for k in range(30):
        rng=np.random.default_rng(k); cap=np.full((8,nc),1/8); hold=[-1]*8; ent=[0]*8; exd=[0]*8
        eq=np.zeros((e-s+1,nc)); slot_trades=[[] for _ in range(8)]; open_fac=[1.0]*8
        for t in range(s,e+1):
            for j in range(8):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e):
                    gross=P[t,i]/P[ent[j],i]-1
                    cap[j]*=(P[t,i]/P[ent[j],i]-np.array(costs)); hold[j]=-1
                    slot_trades[j].append(dict(en=ent[j],x=t,i=int(i),r=float(gross),yr=int(yrs[ent[j]])))
            if t<e and cands[t] is not None:
                free=[j for j in range(8) if hold[j]<0]
                if free:
                    cl=[i for i in cands[t] if i not in set(h for h in hold if h>=0)]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick): hold[j]=int(i); ent[j]=t; exd[j]=t+10
            v=cap.copy()
            for j in range(8):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-s]=v.sum(0)
        for j in range(8):
            if hold[j]>=0: open_fac[j]=float(P[e,hold[j]]/P[ent[j],hold[j]])
        fin[k]=eq[-1]; mdd[k]=(eq/np.maximum.accumulate(eq,0)-1).min(0); curves.append(eq)
        all_trades.append((slot_trades,open_fac))
    return (fin,mdd,np.array(curves),s,e,all_trades) if record else (fin,mdd,np.array(curves),s,e)
fin,mdd,cur,s_c,e_c,cold_trades=run_cold(record=True)
# exact terminal(c) from recorded slot trades + open mark (no cost on open, as 769 eq)
def cold_terms(cost):
    out=[]
    for slot_trades,open_fac in cold_trades:
        tot=0.0
        for j in range(8):
            v=1/8
            for t in slot_trades[j]: v*=(1+t['r']-cost)
            v*=open_fac[j]; tot+=v
        out.append(tot)
    return np.array(out)
cold_terms_by={c:cold_terms(c) for c in (0.0,0.0025,0.005,0.01)}
print(f"CHECK774 COLD recorded_vs_engine med05 recorded={np.median(cold_terms_by[0.005]):.4f} engine={np.median(fin[:,2]):.4f} "
      f"med0 recorded={np.median(cold_terms_by[0.0]):.4f} engine={np.median(fin[:,0]):.4f}")
cstar_cold,_,_=bisect_breakeven(lambda c: float(np.median(cold_terms(c))))
cold_terms_by['cstar']=cold_terms(cstar_cold)
pooled_c=[t['r'] for slot_trades,_ in cold_trades for j in range(8) for t in slot_trades[j]]
ntr_c=int(np.median([sum(len(slot_trades[j]) for j in range(8)) for slot_trades,_ in cold_trades]))
hold_c=float(np.median([t['x']-t['en'] for slot_trades,_ in cold_trades for j in range(8) for t in slot_trades[j]]))
inv_c=float(np.median([sum(t['x']-t['en'] for j in range(8) for t in slot_trades[j])/(8*(E-S+1))
                       for slot_trades,_ in cold_trades]))
res_cold=report_line('COLD',cold_terms_by,pooled_c,ntr_c,hold_c,1/8,inv_c,cstar_cold)
# cold P2 extras
seg_c=[]
for kw in (dict(end='2023-12-29'),dict(start='2024-01-02')):
    f_,_,_,_,_=run_cold(costs=(0.005,),**kw); seg_c.append(float(np.median(f_[:,0])))
dts=np.array(days[s_c:e_c+1]); med_curve=np.median(cur[:,:,2],axis=0)
yr_c={}
for y in range(2021,2027):
    idx=np.where([x[:4]==str(y) for x in dts])[0]; i0=max(idx[0]-1,0)
    yr_c[y]=round(float(med_curve[idx[-1]]/(med_curve[i0] if y>2021 else 1.0)-1),4)
fr,_,_,_,_=run_cold(mask_=elig,costs=(0.005,))
roll_c=[]
for y in range(2022,2027):
    f_,_,_,_,_=run_cold(start=f'{y}-01-01',end=f'{y}-12-31',costs=(0.005,))
    roll_c.append(f"{y}:{np.median(f_[:,0]):.4f}")
roll_c.append(f"product={np.prod([float(x.split(':')[1]) for x in roll_c]):.4f} (yearly pseudo-OOS)")
p2_stats('COLD',cold_terms_by[0.005],float(np.median(mdd[:,2])),tuple(seg_c),yr_c,
         weekly_t(med_curve,s_c),float(np.median(fr[:,0])),';'.join(roll_c))
print('TRIALS774 zero new parameters, zero search; cost tiers + bisection only, rules frozen W4(761)/cold(769-62)')
print('NOTE774 paper only; turnover nominal-weight approx, breakeven turnover log-linear approx; real slippage/impact unverified')
print('DONE774')
