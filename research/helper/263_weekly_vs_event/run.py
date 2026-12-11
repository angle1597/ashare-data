#!/usr/bin/env python3
"""Item 263: 62 cold-pool execution comparison: weekly rebalance vs event-immediate buy.
Baseline engine identical to helper-236 baseline_62 (8 slots, hold 10d, T signal
T+1 close buy, gate entry-day main EQW > 20d MA, r20 top40% & amt20 lowest20%
& off60 deepest20%, main-board, price>=3, real daily isST excluded, entry-day
recheck eligibility/traded/not limit-up-sealed, roundtrip cost deducted at exit).
Variants (3 total, no parameter search; weekday = first trading day of ISO week, fixed a priori):
 A event_daily_hold10   : baseline. Any day a slot is free and gate open, buy that close.
 B weekly_entry_hold10  : entries ONLY on first trading day of each ISO week
                          (signal = previous trading day, gate checked entry day);
                          exits still hold-10d daily. Isolates entry frequency, same hold.
 C weekly_rebalance     : on first trading day of each ISO week sell all sellable
                          holdings at close, then buy up to 8 from that day's candidates
                          (signal prev day, gate entry day; gate closed -> stay cash).
                          Unsellable (suspended/limit-down sealed) retried daily,
                          slot blocked, no midweek buys. Hold ~= 5 trading days.
All: T+1 executable (signal day T, buy T+1 close; sells >=1 day after buy),
costs 0.25/0.5/1% roundtrip, 30 seeds (0-29), same seeds across variants.
"""
import os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from collections import Counter

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]}")
print(f"prefix counter: {dict(Counter(s[:5] for s in syms))}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"main-board syms {int(main.sum())}/{N}")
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
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0) \
       & main & (Cf >= 3) & (~ISST)

def make_mask(elig_):
    def pct(x):
        P = np.full_like(x, np.nan)
        for t in range(T):
            idx = np.where(elig_[t])[0]
            if len(idx) < 300: continue
            o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
        return P
    return elig_ & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

mask = make_mask(elig)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:,None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# first trading day of each ISO week
week_key = [dt.date.fromisoformat(x).isocalendar()[:2] for x in days]
is_first = np.zeros(T, dtype=bool)
for t in range(T):
    if t == 0 or week_key[t] != week_key[t-1]: is_first[t] = True

def run(mode, K=8, Hd=10, lag=1, costs=(0.0025,0.005,0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i,x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if mode != "event" and not is_first[t]: continue
        if not above[t]: continue
        mm = mask[t-lag] & traded[t] & elig[t] & ~luS[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin_ = np.zeros((nsim,nc)); mdd = np.zeros((nsim,nc)); ntr = np.zeros(nsim)
    expo = np.zeros(nsim); hold_days = []; curves=[]
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K,nc), 1.0/K); hold=[-1]*K; ent=[0]*K; exd=[0]*K
        eq = np.zeros((e-s+1,nc)); ntl=0; expo_sum=0.0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i < 0: continue
                due = (t >= exd[j]) if mode != "rebal" else (is_first[t] and t > ent[j]) or t >= exd[j]
                # rebal: exd = next-week retry deadline set far; due on first-day, retry daily if unsellable via exd=t
                if due and (traded[t,i] and not dnS[t,i] or t == e):
                    r = P[t,i]/P[ent[j],i]-1; cap[j] *= (1+r-np.array(costs))
                    if k == 0: hold_days.append(t-ent[j])
                    hold[j]=-1; ntl+=1
                elif due and mode == "rebal":
                    exd[j] = t+1  # retry next day
            if t < e and cands[t] is not None:
                free=[j for j in range(K) if hold[j]<0]
                if free:
                    held=set(h for h in hold if h>=0); cl=[i for i in cands[t] if i not in held]
                    pick=list(rng.choice(cl,len(free),replace=False)) if len(cl)>len(free) else cl
                    for j,i in zip(free,pick):
                        hold[j]=int(i); ent[j]=t
                        exd[j]= t+Hd if mode != "rebal" else t+9999
            expo_sum += sum(1 for h in hold if h >= 0)/K
            v=cap.copy()
            for j in range(K):
                i=hold[j]
                if i>=0: v[j]=cap[j]*P[t,i]/P[ent[j],i]
            eq[t-s]=v.sum(0)
        fin_[k]=eq[-1]; pk=np.maximum.accumulate(eq,0); mdd[k]=(eq/pk-1).min(0); ntr[k]=ntl
        expo[k]=expo_sum/(e-s+1)
        if curve: curves.append(eq)
    out=dict(fin=fin_,mdd=mdd,ntr=ntr,expo=expo,hold_days=hold_days,s=s,e=e)
    if curve: out["curves"]=np.array(curves)
    return out

def summ(o, ci):
    f=o["fin"][:,ci]; md=o["mdd"][:,ci]
    return dict(med=round(float(np.median(f)),3),p10=round(float(np.percentile(f,10)),3),
                p90=round(float(np.percentile(f,90)),3),mdd_med=round(float(np.median(md)),3),
                ntr=int(np.median(o["ntr"])),expo_med=round(float(np.median(o["expo"])),3))

s0 = days.index("2021-01-04"); e0 = max(i for i,x in enumerate(days) if x <= "2026-11-30")
cand_per_day = mask[s0:e0+1].sum(1)
n_weeks = int(is_first[s0:e0+1].sum()); gate_first = int((is_first[s0:e0+1] & above[s0:e0+1]).sum())
print(f"FUNNEL window_days={e0-s0+1} elig_mean={elig[s0:e0+1].sum(1).mean():.1f} cand_mean={cand_per_day.mean():.2f} cand_median={np.median(cand_per_day):.0f} zero_cand_days={int((cand_per_day==0).sum())}")
print(f"FUNNEL iso_weeks_in_window={n_weeks} gate_open_first_days={gate_first} gate_open_days={int(above[s0:e0+1].sum())}")

MODES = [("A_event_daily_hold10","event"),("B_weekly_entry_hold10","weekly_entry"),("C_weekly_rebalance","rebal")]
results = {}; outs = {}
for name, mode in MODES:
    o = run(mode, curve=True); outs[name]=o
    seg1 = summ(run(mode, end="2023-12-29"),1); seg2 = summ(run(mode, start="2024-01-02"),1)
    r = dict(costs={f"cost{c}":summ(o,ci) for ci,c in enumerate((0.0025,0.005,0.01))},
             seg2021_23=seg1, seg2024_26=seg2)
    results[name]=r
    hd = o["hold_days"]
    print(f"VARIANT {name}: {r} hold_days_seed0 mean={np.mean(hd):.2f} median={np.median(hd):.0f} n_seed0={len(hd)}", flush=True)
    # yearly 0.5%
    cur=o["curves"][:,:,1]; dts=np.array(days[o["s"]:o["e"]+1]); yr={}
    for y in range(2021,2027):
        idx=np.where([x[:4]==str(y) for x in dts])[0]; i0=max(idx[0]-1,0); i1=idx[-1]
        rr = cur[:,i1]/cur[:,i0]-1 if y>2021 else cur[:,i1]-1
        yr[y]=(round(float(np.median(rr)),3), round(float(np.percentile(rr,10)),3))
    print(f"YEARLY {name} 0.5% med/p10: {yr}")
    # weekly t vs bench
    lr=np.diff(np.log(np.median(cur,axis=0))); br=mret[o["s"]+1:o["e"]+1]; wk={}
    for i,dd in enumerate(dts[1:]):
        key=dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key,[0.0,0.0]); wk[key][0]+=lr[i]; wk[key][1]+=br[i]
    keys=sorted(wk); a=np.array([wk[k][0] for k in keys]); b=np.array([wk[k][1] for k in keys])
    tt,pp=stats.ttest_rel(a,b)
    print(f"WEEKLY_T {name} vs mainEQW: n_weeks={len(keys)} mean_wk_excess={np.mean(a-b):.4f} t={tt:.2f} p={pp:.4f}")

# paired seed diff B-A, C-A at 0.5%
for name in ("B_weekly_entry_hold10","C_weekly_rebalance"):
    diff = outs[name]["fin"][:,1]-outs["A_event_daily_hold10"]["fin"][:,1]
    ratio = outs[name]["fin"][:,1]/outs["A_event_daily_hold10"]["fin"][:,1]
    print(f"PAIRED {name}-A 0.5%: diff_med={np.median(diff):+.3f} diff_p10={np.percentile(diff,10):+.3f} diff_p90={np.percentile(diff,90):+.3f} ratio_med={np.median(ratio):.3f} seeds_better={int((diff>0).sum())}/30")

bench = float(lvl[e0]/lvl[s0-1]); bpk=np.maximum.accumulate(lvl[s0:e0+1]); bmdd=float((lvl[s0:e0+1]/bpk-1).min())
print(f"BENCH mainEQW terminal(from prev close)={bench:.3f} mdd={bmdd:.3f} alt lvl[e]/lvl[s]={lvl[e0]/lvl[s0]:.3f}")
# random control (event timing, gated) for P2
def run_random():
    # reuse run() machinery via mask=elig trick: monkeypatch global mask
    global mask
    saved = mask; mask = elig
    o = run("event"); mask = saved; return o
o_rc = run_random()
print(f"RANDOM control gated event: {{ {', '.join(f'cost{c}: {summ(o_rc,ci)}' for ci,c in enumerate((0.0025,0.005,0.01)))} }}")
print(f"SELECTION contribution A 0.5% med diff vs random: {results['A_event_daily_hold10']['costs']['cost0.005']['med']-summ(o_rc,1)['med']:.3f}")
cum=1.0; parts={}
for y in range(2023,2027):
    oy=run("event", start=f"{y}-01-01", end=f"{y}-12-31" if y<2026 else "2026-11-30")
    sy=summ(oy,1); parts[y]=sy; cum*=sy["med"]
print(f"ROLLING A fixed-param yearly standalone 0.5%: {parts} cum_product_of_medians={cum:.3f}")
bm = results['A_event_daily_hold10']['costs']['cost0.005']
for name,r in results.items():
    c=r['costs']['cost0.005']
    print(f"DELTA {name}: med {c['med']} ({c['med']-bm['med']:+.3f}) p10 {c['p10']} ({c['p10']-bm['p10']:+.3f}) mdd {c['mdd_med']} ({c['mdd_med']-bm['mdd_med']:+.3f}) ntr {c['ntr']} expo {c['expo_med']}")
print("TRIALS: 3 variants (event / weekly-entry-hold10 / weekly-rebalance), each 30 seeds x 3 costs + 2 segments; weekday fixed first-trading-day a priori; no parameter search")
