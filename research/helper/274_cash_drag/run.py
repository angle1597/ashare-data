#!/usr/bin/env python3
"""Item 274: cold pool (62 D+gate lag1) idle-cash share & cash drag; gate-closed cash
parked in treasury/money-fund HYPOTHETICAL-rate sensitivity.
Rates are EXPLICIT HYPOTHETICAL INPUTS (grid 0/0.5/1/1.5/2/2.5/3% p.a.), NOT claimed
actual money-fund/treasury yields (actual yields unverified, no rate data in cache).
Engine = item 62/269 verbatim (8 slots, hold 10d, T+1 close buy, gate=main-board EW
above 20d MA on entry day, main-board non-ST >=3, incl delisted, costs roundtrip).
Cash accrual variant: at each trading day t>s, slots idle at previous close earn
(1+r)^(calendar_days(t-1->t)/365)-1 on their slot capital, credited before that day's
exits/entries (so accrued cash compounds into later trades). Modes:
  all_idle       : every idle slot-day earns (upper bound of parking);
  gate_closed    : only intervals ending on a gate-closed day earn (item wording).
r=0 must replicate baseline 2.535 exactly. Redemption lag/fees, bond price moves,
tax: NOT modelled (unverified) -> uplift is gross hypothetical.
Trials: 7 rates x 2 modes = 14 configs (r=0 shared) + segments at 0/1/2% all_idle;
grid fixed a priori, no search, no picking a rate.
"""
import os, datetime as dt, hashlib
import numpy as np, pandas as pd
from scipy import stats
W = os.path.expanduser("~/workspace/18w-work")
for _f in ("data/cache_full5_v2.npz", "bs_aligned_v2.npz"):
    _h = hashlib.sha256(open(f"{W}/{_f}", "rb").read()).hexdigest()[:16]
    print(f"INPUT {_f} sha256[:16]={_h}")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape; print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
r20p = pct(r20); amtp = pct(amt20); offp = pct(off60)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
cal = np.array([dt.date.fromisoformat(x).toordinal() for x in days])

def run(mask_, K=8, Hd=10, lag=1, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False,
        cash_rate=0.0, cash_mode="all_idle", track=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        mm = mask_[t-lag] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; nhold = np.zeros((nsim, e-s+1)); cashw = np.zeros((nsim, e-s+1))
    entries = np.zeros(e-s+1)  # seed-0 entries per day (deterministic-ish count check)
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            if cash_rate > 0 and t > s and (cash_mode == "all_idle" or not above[t]):
                f = (1+cash_rate)**((cal[t]-cal[t-1])/365.0)
                for j in range(K):
                    if hold[j] < 0: cap[j] *= f
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(costs)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                    if k == 0: entries[t-s] = len(pick)
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0)
            if track:
                nhold[k, t-s] = sum(1 for h in hold if h >= 0)
                ci = list(costs).index(0.005) if 0.005 in costs else 0
                cashw[k, t-s] = sum(cap[j, ci] for j in range(K) if hold[j] < 0)/eq[t-s, ci]
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl
        if curve: curves.append(eq)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e-s)/243, s=s, e=e, entries=entries)
    if curve: out["curves"] = np.array(curves)
    if track: out["nhold"] = nhold; out["cashw"] = cashw
    return out

def summ(o, ci):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3), cagr=round(float(med**(1/o["yrs"])-1), 3),
                mdd_med=round(float(np.median(md)), 3), ntr=int(np.median(o["ntr"])))

# ---- baseline replicate + tracking ----
o = run(mask, curve=True, track=True)
BASE = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
cur = o["curves"][:, :, 1]; dts = np.array(days[o["s"]:o["e"]+1]); yr = {}
for y in range(2021, 2027):
    idx = np.where([x[:4] == str(y) for x in dts])[0]; i0 = max(idx[0]-1, 0); i1 = idx[-1]
    rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
    yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
BASE["yearly_0.5%"] = yr
for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    BASE[seg] = summ(run(mask, **kw), 1)
lr = np.diff(np.log(np.median(cur, axis=0))); br = mret[o["s"]+1:o["e"]+1]; wk = {}
for i, dd in enumerate(dts[1:]):
    key = dt.date.fromisoformat(dd).isocalendar()[:2]; wk.setdefault(key, [0.0, 0.0])
    wk[key][0] += lr[i]; wk[key][1] += br[i]
keys = sorted(wk); a = np.array([wk[k][0] for k in keys]); b = np.array([wk[k][1] for k in keys])
tt, pp = stats.ttest_rel(a, b)
BASE["weekly_ttest_0.5%"] = dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)), 4),
                                 t=round(float(tt), 2), p=round(float(pp), 4))
print(f"BASELINE replicate62: {BASE}", flush=True)
o_rc = run(elig); RC = {f"cost{c}": summ(o_rc, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
print(f"RANDOM-CONTROL gated: {RC}", flush=True)
print(f"SELECTION-CONTRIBUTION med0.5%: {BASE['cost0.005']['med']-RC['cost0.005']['med']:.3f}", flush=True)
s, e = o["s"], o["e"]
print(f"FUNNEL window days={e-s+1} elig/day med={int(np.median(elig[s:e].sum(1)))} "
      f"cand/day med={int(np.median(mask[s:e].sum(1)))} mean={mask[s:e].sum(1).mean():.2f} "
      f"zero-cand days={int((mask[s:e].sum(1)==0).sum())} gate-open days={int(above[s:e].sum())}")

# ---- idle-cash anatomy (0.5% cost, 30 seeds; state at close after entries) ----
nh, cw = o["nhold"], o["cashw"]; gate = above[s:e+1]
def med_iqr(x): return f"med={np.median(x):.4f} p10={np.percentile(x,10):.4f} p90={np.percentile(x,90):.4f}"
print("\nIDLE ANATOMY (close state, 30 seeds)")
print(f" gate open days={gate.sum()}/{len(gate)} ({gate.mean():.4f}) closed={int((~gate).sum())} ({1-gate.mean():.4f})")
print(f" mean positions held (slot-count/8): {med_iqr(nh.mean(1))} of 8; slot idle frac: {med_iqr(1-nh.mean(1)/8)}")
print(f" capital-weighted cash weight (daily mean over window): {med_iqr(cw.mean(1))}")
print(f" cash weight on gate-closed days: {med_iqr(cw[:, ~gate].mean(1))}; gate-open days: {med_iqr(cw[:, gate].mean(1))}")
for lab, cond in [("fully empty (0 pos)", nh == 0), ("<=2 pos", nh <= 2), ("full (8 pos)", nh == 8),
                  ("cashw>50%", cw > 0.5), ("cashw>75%", cw > 0.75)]:
    print(f" days {lab}: share of days {med_iqr(cond.mean(1))}")
# longest streaks (gate deterministic; fully-empty per seed)
def longest(boolarr):
    best = cur_ = 0
    for x in boolarr:
        cur_ = cur_+1 if x else 0; best = max(best, cur_)
    return best
print(f" longest gate-closed streak={longest(~gate)} trading days; longest gate-open streak={longest(gate)}")
print(f" longest fully-empty streak per seed: {med_iqr(np.array([longest(nh[k]==0) for k in range(30)],dtype=float))} trading days")
def longest_span(boolarr):
    best = (0, 0, 0); cur_ = 0; st = 0
    for i, x in enumerate(boolarr):
        if x:
            if cur_ == 0: st = i
            cur_ += 1
            if cur_ > best[0]: best = (cur_, st, i)
        else: cur_ = 0
    return best
for lab, arr in [("gate-closed", ~gate), ("fully-empty seed0", nh[0] == 0)]:
    ln, i0, i1 = longest_span(arr)
    print(f" longest {lab} span: {ln} trading days {dts[i0]}..{dts[i1]}")
# calendar idle exposure: sum over intervals of idle slot share * cal days / total cal days
calw = np.diff(cal[s:e+1]).astype(float)
idle_share_prev = 1-nh[:, :-1]/8; cashw_prev = cw[:, :-1]
print(f" calendar-weighted idle slot share: {med_iqr((idle_share_prev*calw).sum(1)/calw.sum())}; "
      f"calendar-weighted cash weight: {med_iqr((cashw_prev*calw).sum(1)/calw.sum())} "
      f"(total cal days={int(calw.sum())}, yrs={calw.sum()/365:.2f})")
gate_cal = calw[~gate[1:]].sum()/calw.sum()
print(f" calendar share of intervals ending gate-closed: {gate_cal:.4f}; "
      f"cashw x gate-closed calendar exposure: {med_iqr((cashw_prev[:, ~gate[1:]]*calw[~gate[1:]]).sum(1)/calw.sum())}")
# yearly / segment cash weight + gate
for y in range(2021, 2027):
    idx = np.array([x[:4] == str(y) for x in dts])
    print(f" YEAR {y}: days={idx.sum()} gate_open_share={gate[idx].mean():.3f} "
          f"cashw_mean={np.median(cw[:, idx].mean(1)):.3f} mean_pos={np.median(nh[:, idx].mean(1)):.2f} "
          f"fully_empty_share={np.median((nh[:, idx]==0).mean(1)):.3f}")
for lab, idx in [("2021-23", np.array([x <= '2023-12-29' for x in dts])),
                 ("2024-26", np.array([x >= '2024-01-02' for x in dts]))]:
    print(f" SEG {lab}: days={idx.sum()} gate_open_share={gate[idx].mean():.3f} "
          f"cashw_mean={np.median(cw[:, idx].mean(1)):.3f} mean_pos={np.median(nh[:, idx].mean(1)):.2f} "
          f"fully_empty_share={np.median((nh[:, idx]==0).mean(1)):.3f}")

# ex-initial-buildup diagnostic: drop first 57 trading days (2021-01-04..2021-03-30, fully empty)
sl = slice(57, None)
print(f" EX-INITIAL57 (from {dts[57]}): days={len(dts[sl])} gate_open_share={gate[sl].mean():.4f} "
      f"cashw_mean {med_iqr(cw[:, sl].mean(1))} fully_empty_share {med_iqr((nh[:, sl]==0).mean(1))} "
      f"mean_pos {med_iqr(nh[:, sl].mean(1))}")

# ---- empty weeks (ISO weeks over trading days in window) ----
wkidx = {}
for i, dd in enumerate(dts):
    wkidx.setdefault(dt.date.fromisoformat(dd).isocalendar()[:2], []).append(i)
W_ = sorted(wkidx); print(f"\nWEEKS ISO weeks touched={len(W_)} (partial first/last included)")
gate_never = sum(1 for k in W_ if not gate[wkidx[k]].any())
gate_always = sum(1 for k in W_ if gate[wkidx[k]].all())
print(f" weeks gate never open={gate_never} ({gate_never/len(W_):.4f}); gate open every day={gate_always} ({gate_always/len(W_):.4f})")
for lab, fn in [("fully empty every day", lambda k, sd: (nh[sd, wkidx[k]] == 0).all()),
                ("mean cashw>50%", lambda k, sd: cw[sd, wkidx[k]].mean() > 0.5),
                ("mean cashw>75%", lambda k, sd: cw[sd, wkidx[k]].mean() > 0.75),
                ("mean pos<2", lambda k, sd: nh[sd, wkidx[k]].mean() < 2)]:
    shares = [np.mean([fn(k, sd) for k in W_]) for sd in range(30)]
    print(f" weeks {lab}: share {med_iqr(np.array(shares))} (count med={np.median(shares)*len(W_):.1f})")
wk_cashw = np.array([[cw[sd, wkidx[k]].mean() for k in W_] for sd in range(30)])
print(f" weekly mean cashw distribution (seed-median per week): med={np.median(np.median(wk_cashw,0)):.4f} "
      f"p25={np.percentile(np.median(wk_cashw,0),25):.4f} p75={np.percentile(np.median(wk_cashw,0),75):.4f} "
      f"p90={np.percentile(np.median(wk_cashw,0),90):.4f}")

# ---- hypothetical-rate sensitivity (0.5% cost) ----
print("\nHYPOTHETICAL CASH-RATE SENSITIVITY (input grid only; actual MMF/treasury yield UNVERIFIED)")
print(" rate_pa mode terminal_med p10 p90 mdd_med cagr uplift_vs_r0_med uplift_pct ann_uplift_pp")
res = {}
for mode in ("all_idle", "gate_closed"):
    for r in (0.0, 0.005, 0.01, 0.015, 0.02, 0.025, 0.03):
        oo = run(mask, costs=(0.005,), cash_rate=r, cash_mode=mode)
        sm = summ(oo, 0); res[(mode, r)] = sm
        up = sm["med"]-res[(mode, 0.0)]["med"] if r > 0 else 0.0
        ann = (sm["med"]/res[(mode, 0.0)]["med"])**(1/oo["yrs"])-1 if r > 0 else 0.0
        print(f" {r:.3f} {mode} {sm['med']:.3f} {sm['p10']:.3f} {sm['p90']:.3f} {sm['mdd_med']:.3f} "
              f"{sm['cagr']:.3f} uplift={up:+.3f} ({up/res[(mode,0.0)]['med']:+.2%}) ann_uplift={ann:+.4%}", flush=True)
print("CHECK r=0 all_idle med == baseline 2.535:", res[("all_idle", 0.0)]["med"])
# linear approx check: ann uplift ~= cal-weighted cashw * r
cw_cal = float(np.median((cashw_prev*calw).sum(1)/calw.sum()))
print(f"APPROX ann uplift at r=1% all_idle: cashw_cal({cw_cal:.4f})*1% = {cw_cal*0.01:.4%} vs simulated above")
# segments at 0/1/2% all_idle (independent start, same convention as BASE segments)
for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    for r in (0.0, 0.01, 0.02):
        oo = run(mask, costs=(0.005,), cash_rate=r, cash_mode="all_idle", **kw)
        print(f"SEG-RATE {seg} r={r:.3f} all_idle {summ(oo,0)}", flush=True)
print("TRIALS=7 rates x 2 modes (r=0 shared) + 2 seg x 3 rates; grid fixed a priori, no rate picked, no search")
