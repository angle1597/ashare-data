#!/usr/bin/env python3
"""Item 323: item-62 stop-loss -8%/-10%/-15% vs no-stop, incl. sealed limit-down cannot-sell handling.

Overlap with item 296: -8%/-10% arms and the deferral rule are identical to 296
(which tested -5/-8/-10); this item drops -5%, adds -15%, and instruments the
cannot-sell path that 296 applied but did not quantify: per stop trade, trigger-day
sealed-limit-down flag, execution lag (exec day - trigger day), days skipped for
sealed limit-down vs suspension/untraded, overshoot beyond -thr at trigger close
and at actual execution, and extra return vs a naive fill at trigger+1 open
(ignoring the seal; diagnostic only, not executable). Scheduled-exit deferral
(sealed limit-down/suspension past day 10) is likewise counted in every arm.

Engine reused verbatim from helper-292 (62 = cold pool D+gate lag1: T close signal,
T+1 close buy if gate open & re-eligible & not sealed limit-up, 8 slots, hold 10td,
close sell, sealed limit-down/suspension deferral; main board incl. delisted,
point-in-time isST, listed>=120d, price>=3; costs 0.25/0.5/1% round-trip; 30 seeds).

Stop-loss implementation (the only change):
- Trigger: on any close t with ent < t < scheduled exit handling, engine return
  P[t]/P[ent]-1 <= -thr (P = cumprod of clipped daily returns, the engine's own
  price index; entry price = T+1 close). No trigger on entry day (bought at close).
- Execution (T+1): sell at NEXT trading day's OPEN. Return =
  (P[t]/P[ent]) * (O[t+1]/C[t]) - 1, i.e. adjusted close-to-trigger times raw
  open/close ratio of execution day (adjustment cancels). If execution day is
  untraded or sealed limit-down, defer day by day to first tradable non-sealed
  day's open; at window end force close exit (engine rule).
- Slot released on execution day before entry step, so it can be refilled the
  same day at close under original rules (gate open + cold candidates, same rng
  stream seed=k per arm; picks diverge across arms only via refill timing).
- Scheduled 10d exit unchanged; a stop pending for day exd executes at exd open,
  pre-empting the scheduled close exit.
Trials: 4 fixed arms (none/-8/-10/-15%) x 30 seeds x 3 costs, pre-fixed, no search.
none/stop8/stop10 must reproduce item 296 exactly (same engine/seeds) - checked in output.
Data: cache_full5_v2.npz + bs_aligned_v2.npz (daily_bs.parquet-derived isST).
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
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
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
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
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days) gate_open={int(above[S:E].sum())}/{E-S}")

def run(thr=None, K=8, Hd=10, costs=(0.0025,0.005,0.01), nsim=30, start=S, end=E):
    cold=[None]*T
    for t in range(start,end):
        idx=np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cold[t]=idx
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim)
    curves=[]; all_trades=[]; occ=np.zeros((nsim,end-start+1))
    for k in range(nsim):
        rng=np.random.default_rng(k)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; pend=[-1]*K  # pend=trigger day
        sk_dn=[0]*K; sk_un=[0]*K  # skipped exit days: sealed limit-down / untraded-or-no-open
        eq=np.zeros((end-start+1,nc)); tl=[]
        for t in range(start,end+1):
            # exits first: pending stop at today's open, else scheduled close exit
            for j in range(K):
                i=hold[j]
                if i<0: continue
                if pend[j]>=0 and t>pend[j]:
                    if (traded[t,i] and not dnS[t,i] and np.isfinite(O[t,i]) and np.isfinite(C[t-1,i]) and C[t-1,i]>0) or t==end:
                        if t==end and not (traded[t,i] and not dnS[t,i]):
                            r=P[t,i]/P[ent[j],i]-1
                        else:
                            r=(P[t-1,i]/P[ent[j],i])*(O[t,i]/C[t-1,i])-1
                        cap[j]*=(1+r-np.array(costs))
                        trig=pend[j]; naive=np.nan
                        if trig+1<=end and np.isfinite(O[trig+1,i]) and np.isfinite(C[trig,i]) and C[trig,i]>0:
                            naive=(P[trig,i]/P[ent[j],i])*(O[trig+1,i]/C[trig,i])-1
                        tl.append((ent[j],t,i,r,'stop',t-ent[j],trig,t-trig,sk_dn[j],sk_un[j],
                                   P[trig,i]/P[ent[j],i]-1,naive,bool(dnS[trig,i]),t==end))
                        hold[j]=-1; pend[j]=-1; sk_dn[j]=0; sk_un[j]=0
                    else:
                        if dnS[t,i]: sk_dn[j]+=1
                        else: sk_un[j]+=1
                    continue
                if t>=exd[j] and ((traded[t,i] and not dnS[t,i]) or t==end):
                    r=P[t,i]/P[ent[j],i]-1
                    cap[j]*=(1+r-np.array(costs))
                    tl.append((ent[j],t,i,r,'sched',t-ent[j],-1,t-exd[j],sk_dn[j],sk_un[j],np.nan,np.nan,False,t==end))
                    hold[j]=-1; sk_dn[j]=0; sk_un[j]=0
                elif t>=exd[j]:
                    if dnS[t,i]: sk_dn[j]+=1
                    else: sk_un[j]+=1
            # entries at close (refill released slots under original rules)
            if t<end and above[t] and cold[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[i for i in cold[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=int(i); ent[j]=t; exd[j]=t+Hd; pend[j]=-1
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*P[t,hold[j]]/P[ent[j],hold[j]]
            eq[t-start]=v.sum(0); occ[k,t-start]=sum(1 for h in hold if h>=0)
            # stop trigger at today's close (not entry day; not if already pending)
            if thr is not None and t<end:
                for j in range(K):
                    i=hold[j]
                    if i>=0 and pend[j]<0 and t>ent[j] and P[t,i]/P[ent[j],i]-1 <= -thr:
                        pend[j]=t
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=len(tl)
        curves.append(eq); all_trades.append(tl)
    return dict(fin=fin,mdd=mdd,ntr=ntr,curves=np.array(curves),trades=all_trades,occ=occ,start=start,end=end)

def summ(o,ci=1):
    f=o["fin"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(o["mdd"][:,ci])),3),
                ntr=int(np.median(o["ntr"])))

ARMS=[("none",None),("stop8",0.08),("stop10",0.10),("stop15",0.15)]
res={}
for tag,thr in ARMS:
    o=run(thr); res[tag]=o
    print(f"FULL {tag}: 0.25%={summ(o,0)} 0.5%={summ(o,1)} 1%={summ(o,2)} occ_mean={o['occ'].mean():.2f}",flush=True)
    for tp in ('stop','sched'):
        rr=np.array([x[3]-0.005 for tl in o['trades'] for x in tl if x[4]==tp])
        hh=np.array([x[5] for tl in o['trades'] for x in tl if x[4]==tp],dtype=float)
        if len(rr): print(f"TRADES {tag} {tp}: pooled_n={len(rr)} per_seed={len(rr)/30:.1f} mean_net05={rr.mean():.4f} med={np.median(rr):.4f} win={np.mean(rr>0):.3f} hold_td_mean={hh.mean():.2f}")
    rr=np.array([x[3]-0.005 for tl in o['trades'] for x in tl])
    print(f"TRADES {tag} ALL: pooled_n={len(rr)} mean_net05={rr.mean():.4f} med={np.median(rr):.4f} win={np.mean(rr>0):.3f} worst={rr.min():.4f} p5={np.percentile(rr,5):.4f}")
    st=[x for tl in o['trades'] for x in tl if x[4]=='stop']
    sc=[x for tl in o['trades'] for x in tl if x[4]=='sched']
    if st:
        lag=np.array([x[7] for x in st],float); skd=np.array([x[8] for x in st],float); sku=np.array([x[9] for x in st],float)
        trg=np.array([x[10] for x in st]); act=np.array([x[3] for x in st]); nav=np.array([x[11] for x in st])
        dfd=[x for x in st if x[7]>1]
        print(f"CANNOTSELL {tag} stop: n={len(st)} per_seed={len(st)/30:.1f} share_of_trades={len(st)/(len(st)+len(sc)):.4f} "
              f"trig_day_sealedLD_share={np.mean([x[12] for x in st]):.4f} exec_lag_mean={lag.mean():.3f} lag_p90={np.percentile(lag,90):.1f} lag_max={lag.max():.0f} "
              f"deferred_share={np.mean(lag>1):.4f} deferred_n={len(dfd)} skip_sealedLD_days_per_seed={skd.sum()/30:.2f} skip_untraded_days_per_seed={sku.sum()/30:.2f} "
              f"forced_end_n={sum(x[13] for x in st)}")
        print(f"CANNOTSELL {tag} stop overshoot: trigger_close_ret mean={trg.mean():.4f} med={np.median(trg):.4f} worst={trg.min():.4f} "
              f"actual_exec_ret mean={act.mean():.4f} med={np.median(act):.4f} worst={act.min():.4f} "
              f"share_exec_worse_than_-thr-2pp={np.mean(act< -thr-0.02):.4f} share_exec_worse_than_-thr-5pp={np.mean(act< -thr-0.05):.4f}")
        if dfd:
            da=np.array([x[3] for x in dfd]); dn=np.array([x[11] for x in dfd]); ok=np.isfinite(dn)
            print(f"CANNOTSELL {tag} deferred_only: n={len(dfd)} lag_mean={np.mean([x[7] for x in dfd]):.2f} actual_ret_mean={da.mean():.4f} "
                  f"naive_nextopen_ret_mean={np.nanmean(dn):.4f} extra_vs_naive_mean={np.mean(da[ok]-dn[ok]):.4f} extra_vs_naive_med={np.median(da[ok]-dn[ok]):.4f} "
                  f"share_extra_negative={np.mean(da[ok]-dn[ok]<0):.4f} naive_finite_n={int(ok.sum())}")
    if sc:
        lag=np.array([x[7] for x in sc],float)
        print(f"CANNOTSELL {tag} sched: n={len(sc)} deferred_share={np.mean(lag>0):.4f} deferred_n={int((lag>0).sum())} "
              f"lag_mean={lag.mean():.3f} lag_max={lag.max():.0f} skip_sealedLD_days_per_seed={sum(x[8] for x in sc)/30:.2f} "
              f"skip_untraded_days_per_seed={sum(x[9] for x in sc)/30:.2f} forced_end_n={sum(x[13] for x in sc)}")

base=res['none']
for tag,thr in ARMS[1:]:
    o=res[tag]
    for ci,c in ((0,'0.25%'),(1,'0.5%'),(2,'1%')):
        d=o['fin'][:,ci]-base['fin'][:,ci]
        print(f"PAIRED {tag}-none cost {c}: diff med={np.median(d):.3f} p10={np.percentile(d,10):.3f} p90={np.percentile(d,90):.3f} ratio med={np.median(o['fin'][:,ci]/base['fin'][:,ci]):.3f} share_seeds_better={np.mean(d>0):.3f}")

dd=np.array(days[S:E+1])
for tag,thr in ARMS:
    cur=res[tag]['curves'][:,:,1]; yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dd])[0]
        i0=max(idx[0]-1,0); rr=cur[:,idx[-1]]/cur[:,i0]-1 if y>2021 else cur[:,idx[-1]]-1
        yr[y]=(round(float(np.median(rr)),3),round(float(np.percentile(rr,10)),3))
    print(f"YEARLY {tag} 0.5% med/p10: {yr}")
for seg,a,b in (("2021-23","2021-01-04","2023-12-29"),("2024-26","2024-01-02","2026-11-30")):
    s0=days.index(next(x for x in days if x>=a)); e0=max(i for i,x in enumerate(days) if x<=b)
    for tag,thr in ARMS:
        print(f"SEGMENT {seg} {tag} standalone 0.5%: {summ(run(thr,start=s0,end=e0),1)}",flush=True)

def weekly(o,ci=1):
    cur=o['curves'][:,:,ci]; out={}
    lr=np.diff(np.log(cur),axis=1)
    for i,x in enumerate(dd[1:]):
        key=dt.date.fromisoformat(x).isocalendar()[:2]
        out[key]=out.get(key,0)+lr[:,i]
    return np.array([out[k] for k in sorted(out)])
wk={}
for i,x in enumerate(dd[1:]):
    key=dt.date.fromisoformat(x).isocalendar()[:2]; wk[key]=wk.get(key,0)+mret[S+1+i]
br=np.array([wk[k] for k in sorted(wk)])
wb=weekly(base)
for tag,thr in ARMS:
    w=weekly(res[tag])
    t,p=stats.ttest_1samp(w.mean(1)-br,0)
    print(f"WEEKLY {tag} vs EQW: n={len(br)} mean_diff={ (w.mean(1)-br).mean():.5f} t={t:.2f} p={p:.4f}")
    if tag!='none':
        t,p=stats.ttest_1samp(w.mean(1)-wb.mean(1),0)
        print(f"WEEKLY {tag} vs none: mean_diff={(w.mean(1)-wb.mean(1)).mean():.5f} t={t:.2f} p={p:.4f}")
lv=np.cumprod(1+mret[S+1:E+1]); pk=np.maximum.accumulate(lv)
print(f"BENCH main-board EQW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
fy={}
for y in (2023,2024,2025,2026):
    s0=days.index(next(x for x in days if x>=f"{y}-01-01")); e0=max(i for i,x in enumerate(days) if x<=("2026-11-30" if y==2026 else f"{y}-12-31"))
    fy[y]=tuple(summ(run(thr,start=s0,end=e0),1)["med"] for tag,thr in ARMS)
print(f"FIXED-PARAM yearly standalone med 0.5% (none,stop8,stop10,stop15) NOT rolling OOS: {fy} cum={[round(float(np.prod([fy[y][j] for y in fy])),3) for j in range(4)]}")
print("REPRO check vs item296: none 0.5% med/p10/p90/mdd=2.535/2.185/2.947/-0.216; stop8=2.364/1.876/3.023/-0.243; stop10=2.363/2.188/2.716/-0.25")
print("NOTE: stop trigger close<=entry*(1-thr), exec next-day open (defer if untraded/sealed limit-down); "
      "slot refilled same day at close under original gate/cold rules. Open-fill slippage 未核实. Pooled trades overlap, not independent.")
