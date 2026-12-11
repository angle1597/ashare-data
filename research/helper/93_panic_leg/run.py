#!/usr/bin/env python3
"""93: panic-leg independent discrimination. Pre-registered ONE cell only:
62 BASE frozen + panic leg (limit-down>=50 next-day MA20-gate bypass, 88 sizing/hold,
0.5% main cost, NO score-filter leg). Keep as observation add-on leg ONLY if paired
weekly-diff t>2 AND both segments positive AND removing top-3 panic events still >0;
else 88 overall downgraded. No threshold scan. Reproduce 62 BASE 2.5349, 88 PANIC
3.0256, 88 COMBO 3.1165 first (COMBO only as reproduction check, not a candidate).
Top-3 events: panic gate-off entry dates ranked by trade contribution
sum_seed,trades (r-0.005)/8 (approx portfolio log contribution), then PANIC rerun
with those 3 bypass signal days removed vs BASE.
"""
import json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
turn = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=True)["turn"].astype(float)
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
name_of = {r.code.replace(".", "")[-6:]: r.name for r in meta.itertuples()}
print(f"DATA v2 T={T} N={N} {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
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
hi60 = pd.DataFrame(Hf).rolling(60, min_periods=1).max().values; hi60[:59] = np.nan
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t] & np.isfinite(x[t]))[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p, amtp, offp = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
def gate_above(w=20): return lvl > pd.Series(lvl).rolling(w).mean().values
above = gate_above(20)
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} {e-s+1} days")
panic_cnt = (main[None,:] & traded & (~ISST) & (R <= -0.095)).sum(axis=1)

# ---------- score features (PIT, signal-day close) ----------
def ret_w(w):
    x = np.full_like(C, np.nan); x[w:] = Cf[w:]/Cf[:-w]-1; return x
def ma_ratio(w):
    cs = np.cumsum(np.where(np.isfinite(Cf), Cf, 0), 0); ma = cs.copy(); ma[w:] = (cs[w:]-cs[:-w])/w; ma[:w] /= np.arange(1, w+1)[:, None]
    return Cf/ma-1
vol20 = np.full_like(C, np.nan)
cs1, cs2 = np.cumsum(Rc, 0), np.cumsum(Rc**2, 0)
mu = (cs1[20:]-cs1[:-20])/20; vol20[20:] = np.sqrt(np.maximum((cs2[20:]-cs2[:-20])/20-mu**2, 0))
amt5 = rsum(AMT, 5)/5
hi250 = pd.DataFrame(Hf).rolling(250, min_periods=1).max().values; hi250[:249] = np.nan
lo250 = pd.DataFrame(Lf).rolling(250, min_periods=1).min().values; lo250[:249] = np.nan
amp = np.where(traded, (Hf-Lf)/np.maximum(Cf, 1e-9), np.nan)
amp5 = rsum(np.nan_to_num(amp), 5)/5
turn20 = rsum(np.nan_to_num(turn), 20)/20
gap = np.full_like(C, np.nan); gap[1:] = O[1:]/Cf[:-1]-1
FEATS = {
 "r1": R.copy(), "r5": ret_w(5), "r10": ret_w(10), "r20": r20, "r60": ret_w(60),
 "vol20": vol20, "amt20": amt20, "amt5_20": amt5/np.maximum(amt20, 1e-9),
 "off60": off60, "off250": Cf/hi250-1, "pos250": (Cf-lo250)/np.maximum(hi250-lo250, 1e-9),
 "ma20r": ma_ratio(20), "ma60r": ma_ratio(60),
 "up14": rsum((Rc > 0).astype(float), 14)/14,
 "lu20": rsum(luS.astype(float), 20), "dn20": rsum(dnS.astype(float), 20),
 "amp5": amp5, "turn20": turn20, "gap": gap, "logprice": np.log(np.maximum(Cf, 1e-9)),
}
fnames = list(FEATS); print(f"FEATURES {len(fnames)} {fnames}")
FP = np.empty((T, N, len(fnames)), dtype=np.float32)
for _i, _k in enumerate(fnames):
    FP[:, :, _i] = pct(FEATS.pop(_k), elig) - 0.5
del FEATS  # T,N,F percentile centered
fwd = np.full_like(C, np.nan); fwd[:-11] = P[11:]/P[1:-10]-1  # signal t -> entry t+1, exit t+11
# check alignment: fwd[t]=P[t+11]/P[t+1]-1
assert abs(fwd[100, 0] - (P[111, 0]/P[101, 0]-1)) < 1e-12

def train_score(test_year, lam=100.0, monthly=False):
    """Return score pct matrix rows for test period. Annual: train prior 3 cal years.
    Monthly variant handled separately via expanding retrain each month of test years."""
    score = np.full((T, N), np.nan)
    periods = []
    if monthly:
        for y in range(2022, 2027):
            for mo in range(1, 13): periods.append((y, mo))
    else:
        periods = [(test_year, None)]
    for (y, mo) in periods:
        if mo is None:
            te = [t for t in range(T) if days[t][:4] == str(y)]
            tr_lo, tr_hi_date = f"{y-3}-01-01", f"{y}-01-01"
        else:
            te = [t for t in range(T) if days[t][:7] == f"{y}-{mo:02d}"]
            tr_lo, tr_hi_date = f"{y-3}-{mo:02d}-01", f"{y}-{mo:02d}-01"
        if not te: continue
        # train signal days: every 5th day, label end t+11 < first test day (purge), date in window
        tr = [t for t in range(60, te[0]-11) if days[t] >= tr_lo and days[t] < tr_hi_date and t % 5 == 0]
        Xs, ys = [], []
        for t in tr:
            idx = np.where(elig[t] & np.isfinite(fwd[t]) & np.all(np.isfinite(FP[t]), axis=1))[0]
            if len(idx): Xs.append(FP[t, idx]); ys.append(np.clip(fwd[t, idx], -0.3, 0.3))
        X = np.vstack(Xs).astype(float); yv = np.concatenate(ys); yv = yv-yv.mean()
        beta = np.linalg.solve(X.T@X + lam*np.eye(X.shape[1]), X.T@yv)
        for t in te:
            idx = np.where(elig[t])[0]
            raw = np.full(N, np.nan); raw[idx] = np.nan_to_num(FP[t, idx])@beta
            o = np.argsort(np.argsort(raw[idx])); score[t, idx] = (o+0.5)/len(idx)
        print(f"SCORE train->{y}-{mo} ntrain={len(yv)} ndays={len(tr)} beta_norm={np.linalg.norm(beta):.4f} "
              f"top={[(fnames[i], round(float(beta[i]),4)) for i in np.argsort(-np.abs(beta))[:5]]}")
    return score

score = np.full((T, N), np.nan)
for y in range(2022, 2027):
    sc = train_score(y); rows = [t for t in range(T) if days[t][:4] == str(y)]; score[rows] = sc[rows]
scored = np.isfinite(score)
print(f"FUNNEL elig_cells={int(elig[s:e+1].sum())} cand_cells={int(mask[s:e+1].sum())} "
      f"cand_scored={int((mask[s:e+1]&scored[s:e+1]).sum())} cand_unscored_2021={int((mask[s:e+1]&~scored[s:e+1]).sum())}")
for q in (0.05, 0.10, 0.20, 0.30):
    kept = mask & (~scored | (score > q))
    print(f"FUNNEL q={q} kept_cand={int(kept[s:e+1].sum())} dropped={int(mask[s:e+1].sum()-kept[s:e+1].sum())} "
          f"drop_share_scored={float((mask&scored&(score<=q))[s:e+1].sum()/max((mask&scored)[s:e+1].sum(),1)):.4f}")


for y in range(2022,2027):
    rows=[t for t in range(s,e+1) if days[t][:4]==str(y)]
    cs=score[rows][mask[rows]&scored[rows]]; es=score[rows][elig[rows]&scored[rows]]
    print(f"CAND_SCORE {y} n={len(cs)} q10={np.percentile(cs,10):.3f} med={np.median(cs):.3f} share_le0.1={(cs<=0.1).mean():.4f} share_le0.2={(cs<=0.2).mean():.4f} share_le0.3={(cs<=0.3).mean():.4f} elig_med={np.median(es):.3f}")

import gc; del FP, turn, hi250, lo250, vol20, amp, amp5, turn20, gap, amt5, O, H, L, V, Hf, Lf, R, Rc, Cf, C, amt20, r20, off60, hi60, AMT, r20p, amtp, offp, bad, bad60, nhist, ISST, fwd; gc.collect()
# ---------- panic count (12/47 definition) ----------
for thr in (30,50,80,120):
    print(f"PANIC thr={thr} days_in_window={int((panic_cnt[s:e+1]>=thr).sum())}")
print(f"PANIC gate_off_and_panic_next: panic50_signal_days={int((panic_cnt[s:e]>=50).sum())} "
      f"entry_gate_off={int(((panic_cnt[s:e]>=50)&(~above[s+1:e+1])).sum())} entry_gate_on={int(((panic_cnt[s:e]>=50)&(above[s+1:e+1])).sum())}")

# ---------- slot engine (74, + panic gate bypass) ----------
def run(mask_=None, panic_thr=None, bypass_days=None, exclude_days=None, K=8, Hd=10, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0, capacity_cny=None):
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i,x in enumerate(days) if x <= end)
    cands=[None]*T; is_panic_entry=[False]*T
    for t in range(s0, e0):
        pan = panic_thr is not None and panic_cnt[t-1] >= panic_thr and not (exclude_days and (t-1) in exclude_days)
        pl = bypass_days is not None and (t-1) in bypass_days
        if not (above[t] or pan or pl): continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t]=idx; is_panic_entry[t]=bool(panic_cnt[t-1]>=50)
    nc=len(costs); fin=np.zeros((nsim,nc)); mdd=np.zeros((nsim,nc)); ntr=np.zeros(nsim)
    curves=[]; trades=[]; expo=[]
    for k in range(nsim):
        rng=np.random.default_rng(k)
        cap=np.full((K,nc),1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K; frac=[1.0]*K; pflag=[False]*K
        eq=np.zeros((e0-s0+1,nc)); ex_daily=np.zeros(e0-s0+1); tl=[]
        for t in range(s0,e0+1):
            for j in range(K):
                i=hold[j]
                if i>=0 and t>=exd[j] and (traded[t,i] and not dnS[t,i] or t==e0):
                    r=P[t,i]/P[ent[j],i]-1
                    cap[j]*=(1+frac[j]*(r-np.array(costs)))
                    tl.append(dict(seed=k,ent=ent[j],ex=t,i=int(i),r=float(r),panic=bool(pflag[j]),
                        score=float(score[ent[j]-1,i]) if np.isfinite(score[ent[j]-1,i]) else np.nan,
                        f=float(frac[j]),amt_en=float(AMT_BS[ent[j],i]) if np.isfinite(AMT_BS[ent[j],i]) else np.nan))
                    hold[j]=-1
            if t<e0 and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0)
                    cl=[int(i) for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=i; ent[j]=t; exd[j]=t+Hd; pflag[j]=is_panic_entry[t]
                        if capacity_cny is not None:
                            slot_cny=cap[j,0]*capacity_cny; a=AMT_BS[t,i]
                            frac[j]=1.0 if not np.isfinite(a) else min(1.0,0.01*a/slot_cny)
                        else: frac[j]=1.0
            v=cap.copy()
            for j in range(K):
                if hold[j]>=0: v[j]=cap[j]*(1+frac[j]*(P[t,hold[j]]/P[ent[j],hold[j]]-1))
            eq[t-s0]=v.sum(0); ex_daily[t-s0]=sum(1 for h in hold if h>=0)/K
        fin[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=len(tl)
        if curve: curves.append(eq); expo.append(ex_daily)
        if collect==2 or (collect==1 and k==0): trades.extend(tl)
    out=dict(fin=fin,mdd=mdd,ntr=ntr,yrs=(e0-s0)/243,s=s0,e=e0,trades=trades)
    if curve: out["curves"]=np.array(curves); out["expo"]=np.array(expo)
    return out

def summ(o,ci=1):
    f=o["fin"][:,ci]; md=o["mdd"][:,ci]; med=np.median(f)
    return dict(med=round(float(med),4),p10=round(float(np.percentile(f,10)),4),p90=round(float(np.percentile(f,90)),4),
                cagr=round(float(med**(1/o["yrs"])-1),4),mdd_med=round(float(np.median(md)),4),ntr=int(np.median(o["ntr"])))
def yearly(o,ci=1):
    cur=o["curves"][:,:,ci]; dd=np.array(days[o["s"]:o["e"]+1]); yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dd])[0]
        if not len(idx): continue
        i0=max(idx[0]-1,0); i1=idx[-1]
        rr=cur[:,i1]/cur[:,i0]-1 if y>2021 else cur[:,i1]-1
        yr[y]=(round(float(np.median(rr)),4),round(float(np.percentile(rr,10)),4))
    return yr
def bench_stats(start="2021-01-04",end="2026-11-30"):
    s0=days.index(next(x for x in days if x>=start)); e0=max(i for i,x in enumerate(days) if x<=end)
    lv=np.cumprod(1+mret[s0+1:e0+1]); pk=np.maximum.accumulate(lv)
    dd=np.array(days[s0:e0+1]); by={}; prev=1.0
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dd[1:]])[0]
        if not len(idx): continue
        v=lv[idx[-1]]; by[y]=round(float(v/prev-1),4); prev=v
    return dict(fin=round(float(lv[-1]),4),mdd=round(float((lv/pk-1).min()),4),by_year=by)
def weekly_series(vals,s0,e0):
    dd=np.array(days[s0:e0+1]); lr=np.diff(np.log(vals)); wk={}
    for i,dstr in enumerate(dd[1:]):
        key=dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key]=wk.get(key,0.0)+lr[i]
    keys=sorted(wk); return keys,np.array([wk[k] for k in keys])
def weekly_ttest(o,ci=1,other=None):
    cur=np.median(o["curves"][:,:,ci],axis=0); keys,a=weekly_series(cur,o["s"],o["e"])
    if other is None:
        br=mret[o["s"]+1:o["e"]+1]; wk={}
        dd=np.array(days[o["s"]:o["e"]+1])
        for i,dstr in enumerate(dd[1:]):
            key=dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key]=wk.get(key,0.0)+br[i]
        b=np.array([wk[k] for k in keys])
    else:
        _,b=weekly_series(np.median(other["curves"][:,:,ci],axis=0),other["s"],other["e"])
    t,p=stats.ttest_rel(a,b)
    return dict(n_weeks=len(keys),mean_wk_excess=round(float(np.mean(a-b)),5),t=round(float(t),3),p=round(float(p),4))


filt = lambda q: mask & (~scored | (score > q))
ARMS={"BASE":dict(),"PANIC":dict(panic_thr=50),"COMBO_REPRO":dict(mask_=filt(0.20),panic_thr=50)}
RES={}; runs={}
for tag,kw in ARMS.items():
    o=run(curve=True,collect=2,**kw); runs[tag]=o
    tr=pd.DataFrame(o["trades"])
    rec={f"cost{c}":summ(o,ci) for ci,c in enumerate((0.0025,0.005,0.01))}
    rec["yearly_0.5%"]=yearly(o,1)
    rec["seg_2021-23"]=summ(run(end="2023-12-29",**kw),1)
    rec["seg_2024-26"]=summ(run(start="2024-01-02",**kw),1)
    rec["weekly_t_vs_bench"]=weekly_ttest(o,1)
    rec["avg_slot_fill"]=round(float(np.median(o["expo"],axis=0).mean()),4)
    rec["panic_trade_share"]=round(float(tr.panic.mean()),4) if len(tr) else None
    rec["trade_mean_net05"]=round(float((tr.r-0.005).mean()),5) if len(tr) else None
    if len(tr) and tr.panic.any():
        rec["panic_trade_mean_net05"]=round(float((tr[tr.panic].r-0.005).mean()),5)
        rec["panic_trade_win"]=round(float(((tr[tr.panic].r-0.005)>0).mean()),4)
    RES[tag]=rec; print(f"ARM {tag}: {rec}",flush=True)
    o["curves"]=np.median(o["curves"],axis=0,keepdims=True); o["expo"]=np.median(o["expo"],axis=0,keepdims=True); gc.collect()
print(f"BENCH main-board EQW: {bench_stats()} seg21-23={bench_stats(end='2023-12-29')} seg24-26={bench_stats(start='2024-01-02')}")
print(f"REPRO BASE med05={RES['BASE']['cost0.005']['med']} target62=2.5349 diff={RES['BASE']['cost0.005']['med']-2.5349:.4f}")
print(f"REPRO PANIC med05={RES['PANIC']['cost0.005']['med']} target88=3.0256 diff={RES['PANIC']['cost0.005']['med']-3.0256:.4f}")
print(f"REPRO COMBO med05={RES['COMBO_REPRO']['cost0.005']['med']} target88=3.1165 diff={RES['COMBO_REPRO']['cost0.005']['med']-3.1165:.4f}")
# paired weekly diff PANIC-BASE, overall + segments (median curves, 88 method)
def weekly_diff(oa,ob,ci=1):
    ka,a=weekly_series(np.median(oa["curves"][:,:,ci],axis=0),oa["s"],oa["e"])
    _,b=weekly_series(np.median(ob["curves"][:,:,ci],axis=0),ob["s"],ob["e"])
    return ka,a-b
keys,diff=weekly_diff(runs["PANIC"],runs["BASE"])
t,p=stats.ttest_1samp(diff,0)
print(f"PAIRED PANIC-BASE weekly: n_weeks={len(keys)} mean_wk_logdiff={diff.mean():.5f} t={t:.3f} p={p:.4f} total_logdiff={diff.sum():.4f} pos_weeks={(diff>0).mean():.4f}")
for lab,cond in (("2021-23",lambda k:k[0]<=2023),("2024-26",lambda k:k[0]>=2024)):
    dd=np.array([d for k,d in zip(keys,diff) if cond(k)])
    tt,pp=stats.ttest_1samp(dd,0)
    print(f"PAIRED-SEG {lab}: n_weeks={len(dd)} mean_wk_logdiff={dd.mean():.5f} t={tt:.3f} p={pp:.4f} total_logdiff={dd.sum():.4f}")
print(f"SEG-TERMINAL logdiff 2021-23={np.log(RES['PANIC']['seg_2021-23']['med']/RES['BASE']['seg_2021-23']['med']):.4f} 2024-26={np.log(RES['PANIC']['seg_2024-26']['med']/RES['BASE']['seg_2024-26']['med']):.4f}")
# top-3 panic events by trade contribution, rerun without them
tr=pd.DataFrame(runs["PANIC"]["trades"]); ptr=tr[tr.panic & tr.ent.map(lambda t: not above[int(t)])].copy()  # leg events only: gate-off panic entries
ptr["contrib"]=(ptr.r-0.005)/8.0/30.0
ev=ptr.groupby("ent").agg(contrib=("contrib","sum"),n=("r","size"),mean_r=("r","mean")).sort_values("contrib",ascending=False)
print(f"PANIC-EVENTS n_entry_dates={len(ev)} total_contrib_approx={ev.contrib.sum():.4f}")
for ent,row in ev.head(10).iterrows():
    print(f"EVENT entry={days[int(ent)]} signal={days[int(ent)-1]} panic_cnt={int(panic_cnt[int(ent)-1])} contrib={row.contrib:.4f} n_trades_allseeds={int(row.n)} mean_r={row.mean_r:.4f}")
top3=[int(x)-1 for x in ev.head(3).index]  # signal days to exclude
print(f"TOP3 signal_days={[days[x] for x in top3]} contrib_sum={ev.head(3).contrib.sum():.4f} share_of_event_contrib={ev.head(3).contrib.sum()/ev.contrib.sum():.4f}")
o93=run(curve=True,panic_thr=50,exclude_days=set(top3))
print(f"PANIC_WO_TOP3 cost0.005={summ(o93,1)} costs_med={[summ(o93,ci)['med'] for ci in range(3)]}")
o93["curves"]=np.median(o93["curves"],axis=0,keepdims=True)
k3,d3=weekly_diff(o93,runs["BASE"]); t3,p3=stats.ttest_1samp(d3,0)
print(f"PAIRED PANIC_WO_TOP3-BASE weekly: mean_wk_logdiff={d3.mean():.5f} t={t3:.3f} p={p3:.4f} total_logdiff={d3.sum():.4f} terminal_med_ratio={summ(o93,1)['med']/RES['BASE']['cost0.005']['med']:.4f}")
# random control + rolling standalone years
rc=run(mask_=elig,curve=True); rc_med=summ(rc,1); rc["curves"]=np.median(rc["curves"],axis=0,keepdims=True)
print(f"RANDOM-CONTROL gated elig: cost0.005={rc_med} weekly_t_panic_vs_random={weekly_ttest(runs['PANIC'],1,other=rc)} weekly_t_base_vs_random={weekly_ttest(runs['BASE'],1,other=rc)}")
for tag in ("BASE","PANIC"):
    yrs={}
    for y in range(2021,2027):
        yrs[y]=summ(run(start=f"{y}-01-01",end=f"{y}-12-31" if y<2026 else "2026-11-30",**ARMS[tag]),1)["med"]
    print(f"ROLLING-FIXED {tag} standalone years (empty start): {yrs} prod24-26={yrs[2024]*yrs[2025]*yrs[2026]:.4f}")
crit_t = bool(t>2); crit_seg = bool(np.log(RES['PANIC']['seg_2021-23']['med']/RES['BASE']['seg_2021-23']['med'])>0 and np.log(RES['PANIC']['seg_2024-26']['med']/RES['BASE']['seg_2024-26']['med'])>0)
crit_top3 = bool(d3.sum()>0)
print(f"CRITERIA weekly_t>2:{crit_t} (t={t:.3f}) both_segments_positive:{crit_seg} wo_top3_still_positive:{crit_top3} (total_logdiff={d3.sum():.4f})")
print(f"VERDICT {'KEEP observation add-on leg' if (crit_t and crit_seg and crit_top3) else 'FAIL -> 88 overall downgraded, panic leg not kept'}")
print("TRIALS: 1 pre-registered cell (PANIC vs frozen BASE) + 2 reproduction arms (BASE, COMBO) + 1 top3-removal robustness rerun + 1 random control; 30 seeds, 3 costs same sims; no threshold scan; segments/years/rolling are re-slices; inherited prior searches ~15000 sets (62/19/47/88) not re-searched")
print("DONE")
