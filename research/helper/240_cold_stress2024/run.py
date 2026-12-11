#!/usr/bin/env python3
"""Item 240: cold-pool (62 = D+gate lag1) stress test 2024-02 and 2024-09/10.
Drawdown, candidate exhaustion, limit-up-sealed cannot-buy share.
Continuous portfolio run 2021-01-04..2026-11-30 sliced at stress windows
(positions carried in, as live). Rules identical to item 62/10 v2:
main-board prefixes, real per-day isST excluded, incl delisted, listed>=120d,
price>=3, no |R|>25% in prior 60d; cold 3 conditions r20p>0.6, amtp<=0.2, offp<=0.2
(percentiles within eligible); T signal, T+1 close buy if entry-day eligible/traded/
not limit-up-sealed AND main-board EQW level above 20d MA (gate); 8 slots, hold 10d,
sell close, defer if limit-down-sealed/not traded; |R|>25% days zeroed (Rc).
Costs 0.25/0.5/1% round-trip per slot capital. Seeds 0..29.
Data: ~/workspace/18w-work/data/cache_full5_v2.npz + ~/workspace/18w-work/bs_aligned_v2.npz
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)     # sealed limit-up: cannot buy at close
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)    # sealed limit-down: cannot sell
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
# market-wide sealed limit-up / limit-down counts (main board, non-ST)
lu_cnt = (main & ~ISST & luS).sum(1); dn_cnt = (main & ~ISST & dnS).sum(1)

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")

def run(mask_, gate=True, K=8, Hd=10, costs=(0.0025,0.005,0.01), nsim=30, start=S, end=E):
    cands = [None]*T
    for t in range(start, end):
        if gate and not above[t]: continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim,nc)); mdd = np.zeros((nsim,nc)); ntr = np.zeros(nsim)
    curves = []; all_trades = []; occ = np.zeros((nsim, end-start+1))
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K,nc), 1.0/K); hold = [-1]*K; ent=[0]*K; exd=[0]*K
        eq = np.zeros((end-start+1,nc)); tl=[]
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t,i] and not dnS[t,i]) or t == end):
                    r = P[t,i]/P[ent[j],i]-1
                    cap[j] *= (1+r-np.array(costs)); hold[j]=-1; tl.append((ent[j],t,i,r))
            if t < end and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=int(i); ent[j]=t; exd[j]=t+Hd
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0); occ[k,t-start]=sum(1 for h in hold if h>=0)
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=len(tl)
        curves.append(eq); all_trades.append(tl)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),trades=all_trades,occ=occ,start=start,end=end)

def summ(o,ci=1):
    f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(o["mdd"][:,ci])),3),
                ntr=int(np.median(o["ntr"])))

sel = run(mask, gate=True)
nogate = run(mask, gate=False)
rand = run(elig, gate=True)
for tag,o in (("D+gate lag1 (62 selected)",sel),("D no-gate lag1 (counterfactual)",nogate),("random-control gated",rand)):
    print(f"FULL {tag}: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)}",flush=True)
# segments / yearly / weekly t (selected, 0.5%)
cur = sel["curves"][:,:,1]; dd=np.array(days[S:E+1])
yr={}
for y in range(2021,2027):
    idx=np.where([x[:4]==str(y) for x in dd])[0]
    i0=max(idx[0]-1,0); rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
    yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
print(f"YEARLY 0.5% med/p10: {yr}")
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    o=run(mask,gate=True,start=s0,end=e0); print(f"SEGMENT {seg} standalone 0.5%: {summ(o,1)}")
med_curve=np.median(cur,axis=0)
lr=np.diff(np.log(med_curve)); br=mret[S+1:E+1]; wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]
    wk.setdefault(key,[0.0,0.0]); wk[key][0]+=lr[i]; wk[key][1]+=br[i]
a=np.array([wk[k][0] for k in sorted(wk)]); b=np.array([wk[k][1] for k in sorted(wk)])
t,p=stats.ttest_rel(a,b)
print(f"WEEKLY paired t vs main-board EQW: n={len(a)} mean_excess={np.mean(a-b):.4f} t={t:.2f} p={p:.4f}")
lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
print(f"SELECTION contribution 0.5% (sel med - random med): {summ(sel,1)['med']-summ(rand,1)['med']:.3f}")
# fixed-param yearly (not true OOS: params chosen on full sample; labelled as such)
fy={}
for y in (2023,2024,2025,2026):
    s0=days.index(next(x for x in days if x>=f"{y}-01-01")); e0=max(i for i,x in enumerate(days) if x<=("2026-11-30" if y==2026 else f"{y}-12-31"))
    fy[y]=summ(run(mask,gate=True,start=s0,end=e0),1)["med"]
print(f"FIXED-PARAM yearly standalone med 0.5% (params full-sample-chosen, NOT rolling OOS): {fy} cum={np.prod(list(fy.values())):.3f}")

# ---------- stress windows ----------
def win_idx(a,b):
    return [t for t in range(T) if a <= days[t] <= b]
def curve_stats(o, idx, ci=1):
    """window return from close before window; max DD within window incl pre-window close as first peak point."""
    c=o["curves"][:,:,ci]; i0=idx[0]-o["start"]-1; seg=c[:,i0:idx[-1]-o["start"]+1]
    ret=seg[:,-1]/seg[:,0]-1
    pk=np.maximum.accumulate(seg,axis=1); mdd=(seg/pk-1).min(1)
    trough=np.argmin(seg/np.maximum.accumulate(seg,axis=1),axis=1)
    medseg=np.median(seg,axis=0)
    return dict(ret_med=round(float(np.median(ret)),4),ret_p10=round(float(np.percentile(ret,10)),4),
                ret_p90=round(float(np.percentile(ret,90)),4),mdd_med=round(float(np.median(mdd)),4),
                mdd_p10=round(float(np.percentile(mdd,10)),4),
                med_curve_trough_day=days[idx[0]-1+int(np.argmin(medseg/np.maximum.accumulate(medseg)))],
                med_curve_min_ret_vs_pre=round(float(medseg.min()/medseg[0]-1),4))
def funnel(idx):
    cn=np.array([int(mask[t].sum()) for t in idx]); el=np.array([int(elig[t].sum()) for t in idx])
    gate=np.array([bool(above[t]) for t in idx])
    # entry-day blockage: signal t in window (entry t+1, may fall just after window)
    tot=lu_block=inelig_block=nottraded=gate_closed_cand=0; sig_days_with_cand=0
    for t in idx:
        cand=np.where(mask[t])[0]; tot+=len(cand)
        if len(cand): sig_days_with_cand+=1
        if t+1<T:
            lu_block+=int(luS[t+1,cand].sum())
            nottraded+=int((~traded[t+1,cand]).sum())
            inelig_block+=int((traded[t+1,cand] & ~elig[t+1,cand] & ~luS[t+1,cand]).sum())
            if not above[t+1]: gate_closed_cand+=len(cand)
    return dict(days=len(idx),elig_med=int(np.median(el)),cand_med=float(np.median(cn)),cand_mean=round(float(cn.mean()),2),
                cand_min=int(cn.min()),cand_max=int(cn.max()),zero_days=int((cn==0).sum()),
                lt8_days=int((cn<8).sum()),gate_open_days=int(gate.sum()),
                sig_candidates=int(tot),entry_lu_sealed=int(lu_block),
                entry_lu_share=round(lu_block/tot,4) if tot else None,
                entry_inelig_share=round(inelig_block/tot,4) if tot else None,
                entry_nottraded_share=round(nottraded/tot,4) if tot else None,
                gate_closed_cand_share=round(gate_closed_cand/tot,4) if tot else None,
                mkt_lu_med=int(np.median(lu_cnt[idx])),mkt_lu_max=int(lu_cnt[idx].max()),
                mkt_dn_med=int(np.median(dn_cnt[idx])),mkt_dn_max=int(dn_cnt[idx].max()))
def trade_stats(o, idx):
    lo,hi=idx[0],idx[-1]; ent_r=[]; exit_r=[]; deferred=0; n_exit=0; n_ent_per=[]
    for tl in o["trades"]:
        n_ent_per.append(sum(1 for en,ex,i,r in tl if lo<=en<=hi))
        for en,ex,i,r in tl:
            if lo<=en<=hi: ent_r.append(r-0.005)
            if lo<=ex<=hi:
                exit_r.append(r-0.005); n_exit+=1
                if ex-en>10: deferred+=1
    f=lambda v: dict(n=len(v),mean=round(float(np.mean(v)),4),med=round(float(np.median(v)),4),
                     p10=round(float(np.percentile(v,10)),4),win=round(float(np.mean(np.array(v)>0)),3)) if v else None
    return dict(entries_per_seed_med=float(np.median(n_ent_per)),entered_trades_pooled=f(ent_r),
                exited_trades_pooled=f(exit_r),exit_deferred_share=round(deferred/n_exit,4) if n_exit else None)
def bench_win(idx):
    r=mret[idx[0]:idx[-1]+1]; lv=np.cumprod(1+r); seg=np.concatenate([[1.0],lv])
    pk=np.maximum.accumulate(seg)
    return dict(ret=round(float(lv[-1]-1),4),mdd=round(float((seg/pk-1).min()),4),
                worst_day=days[idx[int(np.argmin(r))]],worst_day_ret=round(float(r.min()),4),
                best_day=days[idx[int(np.argmax(r))]],best_day_ret=round(float(r.max()),4))

WINDOWS=[("2024-02","2024-02-01","2024-02-29"),("2024-09","2024-09-01","2024-09-30"),
         ("2024-10","2024-10-01","2024-10-31"),("2024-09-10","2024-09-01","2024-10-31"),
         ("2024-09-24..10-08 surge","2024-09-24","2024-10-08"),
         ("2024-01-22..02-08 crash-leg","2024-01-22","2024-02-08"),
         ("2024 full year (ref)","2024-01-01","2024-12-31")]
RES={}
for name,a,b in WINDOWS:
    idx=win_idx(a,b)
    print(f"\n=== STRESS {name} {days[idx[0]]}..{days[idx[-1]]} ({len(idx)} trading days) ===")
    print(f"BENCH EQW: {bench_win(idx)}")
    print(f"FUNNEL: {funnel(idx)}")
    for tag,o in (("D+gate",sel),("D no-gate",nogate),("random gated",rand)):
        cs={c:curve_stats(o,idx,ci) for ci,c in enumerate((0.0025,0.005,0.01))}
        print(f"{tag} curve 0.25%={cs[0.0025]} 0.5%={cs[0.005]} 1%={cs[0.01]}")
    occ=sel["occ"][:,idx[0]-S:idx[-1]-S+1]
    print(f"OCCUPANCY D+gate slots held: mean={occ.mean():.2f}/8 med_day={np.median(occ):.0f} full8_day_share={np.mean(occ==8):.3f} empty_day_share={np.mean(occ==0):.3f}")
    print(f"TRADES D+gate: {trade_stats(sel,idx)}")
    # daily detail
    for t in idx:
        print(f"  {days[t]} elig={int(elig[t].sum())} cand={int(mask[t].sum())} gate={bool(above[t])} "
              f"mkt_ret={mret[t]:+.4f} mkt_lu={int(lu_cnt[t])} mkt_dn={int(dn_cnt[t])} "
              f"cand_nextday_lu={int(luS[t+1][mask[t]].sum()) if t+1<T else 'NA'}")
    RES[name]=dict(bench=bench_win(idx),funnel=funnel(idx),sel=curve_stats(sel,idx,1),
                   nogate=curve_stats(nogate,idx,1),rand=curve_stats(rand,idx,1),trades=trade_stats(sel,idx))
# full-sample funnel reference
allidx=list(range(S,E+1))
print(f"\nFUNNEL full 2021-01-04..2026-11-30: {funnel(allidx)}")
print(f"FUNNEL 2024 full: {funnel(win_idx('2024-01-01','2024-12-31'))}")
json.dump(RES,open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1,default=str)
print("SAVED results.json")
print("NOTE slippage/intraday fill at close: 未核实 (no full-pool minute data); sealed-limit-up defined R>=9.5% & close>=high*0.999")

# ---------- exhaustion decomposition + entry timeline ----------
r20p=pct(r20,elig); amtp=pct(amt20,elig); offp=pct(off60,elig)
def stages(idx):
    f=lambda m: int(np.median([int(m[t].sum()) for t in idx]))
    return dict(elig=f(elig),r20_top40=f(elig&(r20p>0.6)),amt_bot20=f(elig&(amtp<=0.2)),
                off_deep20=f(elig&(offp<=0.2)),r20_and_amt=f(elig&(r20p>0.6)&(amtp<=0.2)),
                r20_and_off=f(elig&(r20p>0.6)&(offp<=0.2)),amt_and_off=f(elig&(amtp<=0.2)&(offp<=0.2)),
                all3=f(mask))
for nm,a,b in (("2024-02","2024-02-01","2024-02-29"),("2024-09","2024-09-01","2024-09-30"),
               ("2024-10","2024-10-01","2024-10-31"),("2024 full","2024-01-01","2024-12-31"),
               ("full sample","2021-01-04","2026-11-30")):
    print(f"STAGES median/day {nm}: {stages(win_idx(a,b))}")
# candidate-zero stretch containing Feb 2024 + gate-closed stretch + entries around it
cn=np.array([int(mask[t].sum()) for t in range(T)])
t0=days.index("2024-02-01"); lo=t0
while lo>0 and cn[lo-1]==0: lo-=1
hi=t0
while hi<T-1 and cn[hi+1]==0: hi+=1
print(f"ZERO-CAND stretch containing 2024-02: {days[lo]}..{days[hi]} ({hi-lo+1} trading days)")
glo=t0
while glo>0 and not above[glo-1]: glo-=1
print(f"GATE-CLOSED stretch ending in Feb: {days[glo]}..{days[days.index('2024-02-21')]} gate reopens 2024-02-22={bool(above[days.index('2024-02-22')])}")
ents=sorted(set(en for tl in sel["trades"] for en,ex,i,r in tl))
before=[e for e in ents if days[e]<"2024-02-01"]; after=[e for e in ents if days[e]>="2024-02-01"]
print(f"ENTRIES D+gate around Feb2024: last entry day before Feb={days[before[-1]]} first entry day from Feb={days[after[0]]}")
occ=sel["occ"]
jan=win_idx("2024-01-01","2024-03-31")
print(f"OCCUPANCY 2024Q1 mean slots={occ[:,jan[0]-S:jan[-1]-S+1].mean():.2f}/8 empty_day_share={np.mean(occ[:,jan[0]-S:jan[-1]-S+1]==0):.3f}")
for t in win_idx("2024-03-01","2024-03-15"):
    print(f"  {days[t]} cand={int(mask[t].sum())} gate={bool(above[t])}")
