#!/usr/bin/env python3
"""88: combo3 cold+panic-add+score-filter ablation. Based on 19 score + 74 engine.
Pre-declared arms: BASE / PANIC(gate bypass next day after >=50 limit-downs, lag1 close buy) /
FILT(score q20 drop, 19/56) / COMBO(both). Sensitivities: thr30/80, q10/q30, Hd5/15 combo,
random-bypass placebo. Mechanism: panic forced selling -> next-day cold rebound, idle cash deployed
when MA20 gate would block; score filter drops predicted losers. Prior evidence: 12/47 panic
increment falsified/observation, 19/56 filter zero drawdown improvement -> expect no gain;
ablation must show it. Original 18w/ml model UNVERIFIED (19).
---
19: score-model mine-filter on cold pool D+gate lag1 (62 final).
Original research/18w/ml/ not found in repo (404) nor local -> UNVERIFIED;
score rebuilt here: ridge (numpy, lambda=100 pre-fixed) on 20 PIT price/volume/
turnover features, cross-sectional percentile among elig, target = fwd 10d return
(entry t+1 close -> t+11 close, winsor +-30%). Annual retrain: test year Y trained
on signal days in prior 3 calendar years with label end < Jan1(Y) (purge).
2021 unscored (data starts 2020-09-28) -> filter inactive there; clean comparison
also reported for 2022-01-04..2026-11-30. Filter: drop candidates whose score
percentile among elig that day <= q (q=0.10/0.20 main).
Engine identical to 62-deep run.py (features/elig/slot/cost). Base must reproduce
62: 0.5% med 2.535 p10 2.185 mdd -0.216; segments 1.175/2.247.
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
rng_pl = np.random.default_rng(88)
nonpanic = [t for t in range(s, e) if panic_cnt[t] < 50 and not above[t+1]]
pl_days = set(int(x) for x in rng_pl.choice(nonpanic, size=int(((panic_cnt[s:e]>=50)&(~above[s+1:e+1])).sum()), replace=False))
print(f"PLACEBO random gate-off bypass signal days={len(pl_days)} (matched count, seed88)")

# ---------- slot engine (74, + panic gate bypass) ----------
def run(mask_=None, panic_thr=None, bypass_days=None, K=8, Hd=10, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0, capacity_cny=None):
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i,x in enumerate(days) if x <= end)
    cands=[None]*T; is_panic_entry=[False]*T
    for t in range(s0, e0):
        pan = panic_thr is not None and panic_cnt[t-1] >= panic_thr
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
ARMS={
 "BASE": dict(),
 "PANIC": dict(panic_thr=50),
 "FILT": dict(mask_=filt(0.20)),
 "COMBO": dict(mask_=filt(0.20), panic_thr=50),
 "COMBO_thr30": dict(mask_=filt(0.20), panic_thr=30),
 "COMBO_thr80": dict(mask_=filt(0.20), panic_thr=80),
 "COMBO_q10": dict(mask_=filt(0.10), panic_thr=50),
 "COMBO_q30": dict(mask_=filt(0.30), panic_thr=50),
 "COMBO_H5": dict(mask_=filt(0.20), panic_thr=50, Hd=5),
 "COMBO_H15": dict(mask_=filt(0.20), panic_thr=50, Hd=15),
 "PLACEBO_BYPASS": dict(bypass_days=pl_days),
 "BASE_NOGATE": dict(bypass_days=set(range(T))),
 "COMBO_NOGATE": dict(mask_=filt(0.20), bypass_days=set(range(T))),
}
RES={}; runs={}
for tag,kw in ARMS.items():
    o=run(curve=True,collect=2 if tag in ("BASE","PANIC","FILT","COMBO") else 1,**kw); runs[tag]=o
    tr=pd.DataFrame(o["trades"])
    rec={f"cost{c}":summ(o,ci) for ci,c in enumerate((0.0025,0.005,0.01))}
    rec["yearly_0.5%"]=yearly(o,1)
    rec["seg_2021-23"]=summ(run(end="2023-12-29",**kw),1)
    rec["seg_2024-26"]=summ(run(start="2024-01-02",**kw),1)
    rec["weekly_t_vs_bench"]=weekly_ttest(o,1)
    rec["avg_slot_fill"]=round(float(np.median(o["expo"],axis=0).mean()),4)
    rec["panic_trade_share"]=round(float(tr.panic.mean()),4) if len(tr) else None
    rec["trade_mean_net05"]=round(float((tr.r-0.005).mean()),5) if len(tr) else None
    if len(tr) and tr.panic.any() and (~tr.panic).any():
        rec["panic_trade_mean_net05"]=round(float((tr[tr.panic].r-0.005).mean()),5)
        rec["panic_trade_win"]=round(float(((tr[tr.panic].r-0.005)>0).mean()),4)
        rec["normal_trade_mean_net05"]=round(float((tr[~tr.panic].r-0.005).mean()),5)
    RES[tag]=rec; print(f"ARM {tag}: {rec}",flush=True)
    o["curves"]=np.median(o["curves"],axis=0,keepdims=True); o["expo"]=np.median(o["expo"],axis=0,keepdims=True); gc.collect()
    if tag in ("BASE","PANIC","FILT","COMBO"):
        tr.assign(entry_day=[days[t] for t in tr.ent],exit_day=[days[t] for t in tr.ex],
                  code=[syms[i][-6:] for i in tr.i]).to_csv(f"{OUT}/trades_{tag}.csv",index=False)
print(f"BENCH main-board EQW: {bench_stats()} seg21-23={bench_stats(end='2023-12-29')} seg24-26={bench_stats(start='2024-01-02')}")
for a in ("PANIC","FILT","COMBO","PLACEBO_BYPASS"):
    print(f"WEEKLY-T {a} vs BASE: {weekly_ttest(runs[a],1,other=runs['BASE'])}")
print(f"WEEKLY-T COMBO vs PANIC: {weekly_ttest(runs['COMBO'],1,other=runs['PANIC'])}")
print(f"WEEKLY-T COMBO vs FILT: {weekly_ttest(runs['COMBO'],1,other=runs['FILT'])}")
rc=run(mask_=elig,curve=True)
print(f"RANDOM-CONTROL gated elig: cost0.005={summ(rc,1)} weekly_t_base_vs_random={weekly_ttest(runs['BASE'],1,other=rc)} weekly_t_combo_vs_random={weekly_ttest(runs['COMBO'],1,other=rc)}")
# interaction (ablation arithmetic on log medians)
import math
lm={k:math.log(RES[k]["cost0.005"]["med"]) for k in ("BASE","PANIC","FILT","COMBO")}
print(f"ABLATION log_med={ {k:round(v,4) for k,v in lm.items()} } panic_add={lm['PANIC']-lm['BASE']:.4f} filt_add={lm['FILT']-lm['BASE']:.4f} combo_add={lm['COMBO']-lm['BASE']:.4f} interaction={lm['COMBO']-lm['PANIC']-lm['FILT']+lm['BASE']:.4f}")
# placebo distribution: 20 random gate-off bypass masks, matched 63 days
pl_meds=[]; pl_mdds=[]
for sd in range(88,108):
    r_=np.random.default_rng(sd)
    bd=set(int(x) for x in r_.choice(nonpanic,size=len(pl_days),replace=False))
    o=run(costs=(0.005,),bypass_days=bd)
    pl_meds.append(float(np.median(o["fin"][:,0]))); pl_mdds.append(float(np.median(o["mdd"][:,0])))
pl_meds=np.array(pl_meds); pl_mdds=np.array(pl_mdds)
print(f"PLACEBO-DIST n=20 med_of_meds={np.median(pl_meds):.4f} p10={np.percentile(pl_meds,10):.4f} p90={np.percentile(pl_meds,90):.4f} min={pl_meds.min():.4f} max={pl_meds.max():.4f} share>=PANIC({RES['PANIC']['cost0.005']['med']})={float((pl_meds>=RES['PANIC']['cost0.005']['med']).mean()):.4f} mdd_med={np.median(pl_mdds):.4f} mdd_p10={np.percentile(pl_mdds,10):.4f}")
print(f"PLACEBO-DIST meds={ [round(float(x),4) for x in pl_meds] }")
# breakeven + concentration + capacity (COMBO vs BASE)
grid=tuple(round(0.001*i,4) for i in range(0,31))
def breakeven(kw,target=1.0):
    o=run(costs=grid,**kw); vals=np.array([np.median(o["fin"][:,ci]) for ci in range(len(grid))])
    for i in range(len(grid)-1):
        if (vals[i]-target)*(vals[i+1]-target)<=0 and vals[i]!=vals[i+1]:
            return round(float(grid[i]+(target-vals[i])*(grid[i+1]-grid[i])/(vals[i+1]-vals[i])),4)
    return None
for tag in ("BASE","COMBO"):
    print(f"BREAKEVEN {tag}: med=1 at cost {breakeven(ARMS[tag])} med=bench({bench_stats()['fin']}) at {breakeven(ARMS[tag],bench_stats()['fin'])}")
for tag in ("BASE","COMBO"):
    cur=np.median(runs[tag]["curves"][:,:,1],axis=0); dd=np.array(days[s:e+1])
    months=sorted(set(x[:7] for x in dd)); lmo={}; prev=1.0
    for mo in months:
        idx=np.where([x[:7]==mo for x in dd])[0]; lmo[mo]=float(np.log(cur[idx[-1]]/prev)); prev=cur[idx[-1]]
    top3=sorted(lmo.items(),key=lambda kv:-kv[1])[:3]; tot=sum(lmo.values())
    print(f"CONCENTRATION {tag}: total_log={tot:.4f} top3={[(a,round(b,4)) for a,b in top3]} share={sum(b for _,b in top3)/tot:.4f} terminal_wo_top3={np.exp(tot-sum(b for _,b in top3)):.4f} pos_months={sum(1 for v in lmo.values() if v>0)}/{len(months)} worst_month={min(lmo.items(),key=lambda kv:kv[1])}")
# rolling: standalone years per main arm + prior-3y arm selection
yr_med={}
for tag in ("BASE","PANIC","FILT","COMBO"):
    yrs={}
    for y in range(2021,2027):
        yrs[y]=summ(run(start=f"{y}-01-01",end=f"{y}-12-31" if y<2026 else "2026-11-30",**ARMS[tag]),1)["med"]
    yr_med[tag]=yrs; print(f"ROLLING-FIXED {tag} standalone years (empty start): {yrs} prod24-26={yrs[2024]*yrs[2025]*yrs[2026]:.4f}")
sel_prod=1.0
for y in (2024,2025,2026):
    prior={tag: float(np.prod([yr_med[tag][yy] for yy in range(y-3,y)])) for tag in yr_med}
    best=max(prior,key=prior.get); sel_prod*=yr_med[best][y]
    print(f"ROLLING-SELECT {y}: prior3y={ {k:round(v,4) for k,v in prior.items()} } chosen={best} realized={yr_med[best][y]}")
print(f"ROLLING-SELECT prod2024-26={sel_prod:.4f} vs fixed BASE {yr_med['BASE'][2024]*yr_med['BASE'][2025]*yr_med['BASE'][2026]:.4f} vs fixed COMBO {yr_med['COMBO'][2024]*yr_med['COMBO'][2025]*yr_med['COMBO'][2026]:.4f}")
for acct in (100_000,500_000,2_000_000):
    o=run(costs=(0.005,),capacity_cny=acct,collect=2,**ARMS["COMBO"]); tr=pd.DataFrame(o["trades"])
    print(f"CAPACITY COMBO acct={acct}: {summ(o,0)} bind_share={float((tr.f<0.999).mean()):.4f} mean_f={float(tr.f.mean()):.4f}")
# best/worst trades COMBO seed0
tr=pd.DataFrame(runs["COMBO"]["trades"]); tr0=tr[tr.seed==0].copy()
tr0["code"]=[syms[i][-6:] for i in tr0.i]; tr0["entry_day"]=[days[t] for t in tr0.ent]; tr0["exit_day"]=[days[t] for t in tr0.ex]
for lab,sub in (("BEST10",tr0.nlargest(10,"r")),("WORST10",tr0.nsmallest(10,"r"))):
    print(lab+" COMBO seed0: "+str([(r.code,r.entry_day,round(float(r.r),4),bool(r.panic)) for r in sub.itertuples()]))
print("TRIALS: 13 arms (4 main ablation + 6 sensitivities + 1 placebo + 2 nogate) + 20 placebo masks x 3 costs same sims, 30 seeds; segments/years/breakeven/capacity/rolling are re-slices; cold definition + score + panic thr inherited from 62/19/47 prior searches (~15000 sets), not re-searched")
json.dump(RES,open(f"{OUT}/results.json","w"),ensure_ascii=False,indent=1,default=str)
pd.DataFrame([dict(arm=k,cost025=v["cost0.0025"]["med"],cost05=v["cost0.005"]["med"],cost1=v["cost0.01"]["med"],
    p10=v["cost0.005"]["p10"],p90=v["cost0.005"]["p90"],mdd=v["cost0.005"]["mdd_med"],ntr=v["cost0.005"]["ntr"],
    seg1=v["seg_2021-23"]["med"],seg2=v["seg_2024-26"]["med"],weekly_t_bench=v["weekly_t_vs_bench"]["t"],
    slot_fill=v["avg_slot_fill"],panic_share=v["panic_trade_share"]) for k,v in RES.items()]).to_csv(f"{OUT}/summary.csv",index=False)
print("DONE")
