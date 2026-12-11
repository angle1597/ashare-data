#!/usr/bin/env python3
"""57: combo of best 3 versions (equal / risk-parity), correlation & combo drawdown.

Sleeve choice (pre-stated, from helper-56 base rows, 0.5% cost):
 62 cold D+gate lag1  med 2.535  mdd -0.216  seg 1.175/2.247  (8-slot portfolio)
 W4 LU next-day low-open med 3.7996 mdd -0.3247 seg 2.6825/1.3281 (1-day, 247 signals)
 41 draft hold20     med 4.6153 mdd -0.4251 seg 1.0964/4.5778 (event drift)
Excluded: 42 unlock>=5% med 2.5031 but late segment 0.7355<1 (fails two-segment
line) and mdd -0.3796. Mechanisms differ: neglected-cold rebound / limit-up
low-open repair / incentive-draft drift. NOTE: user decision is single-stock;
this combo is research only, not an execution recommendation. Sleeve terminals
are 30-seed lottery medians (W4/41 single-stock baskets), not single-ticket
expectations.
Engines/candidates identical to helper-56 run.py (cold slot engine; 41 events
from events41.csv copied from helper-56; W4 rebuilt from panel). Baselines must
reproduce helper-56 RESULT56 base rows before combining (asserted/printed).
Daily sleeve NAV: cold = slot-engine mark-to-market eq; baskets = cash when
idle, during holding cap_before*(1+f*((1+ret)*Cf[t]/Cf[exit]-1)), exit day
cap_before*(1+f*(ret-cost)) -> terminal identical to basket_runs (except a
position still open at 2026-11-30 is marked, not exited; counted).
Combo: monthly rebalance (first trading day, before that day's return) to
target weights, drift within month. Equal = 1/3. Risk-parity = weights
proportional to 1/vol, vol = std of sleeve daily returns over prior 60 trading
days (PIT, per seed/cost; first 60d equal), capped to [0.10,0.50] then
renormalised (cap pre-stated: calendar vol rewards W4 idle days). Sleeve trade
costs 0.25/0.5/1% inside sleeves; combo rebalancing cost NOT charged (turnover
reported). Rolling OOS: RP weights from prior 3 calendar years' vol, fixed for
test year 2024/2025/2026 (monthly reset), vs equal same years.
Random control: 30 Dirichlet(1,1,1) fixed target weights, monthly reset, 0.5%.
"""
import json, os, csv, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
ISST = bs["isST"].astype(bool)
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
hi60 = pd.DataFrame(Hf).rolling(60).max().values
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
above = lvl > pd.Series(lvl).rolling(20).mean().values
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
ddays = days[s:e+1]; ND = e-s+1
print(f"WINDOW {days[s]}..{days[e]} {ND} days cand_cold_cells={int(mask[s:e+1].sum())}")

COSTS = (0.0025, 0.005, 0.01); NSEED = 30
# ---------- cold slot engine (identical to 62-deep/56, curve kept) ----------
def cold_run(costs=COSTS, nsim=NSEED):
    K, Hd, lag = 8, 10, 1; cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        mm = mask[t-lag] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs); curves = np.zeros((nsim, ND, nc)); ntr = np.zeros(nsim)
    active = np.zeros((nsim, ND))
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((K, nc), 1.0/K)
        hold = [-1]*K; ent = [0]*K; exd = [0]*K; eq = np.zeros((ND, nc)); tl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + r - np.array(costs)); tl += 1; hold[j] = -1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(1 + P[t, hold[j]]/P[ent[j], hold[j]]-1)
            eq[t-s] = v.sum(0); active[k, t-s] = sum(h >= 0 for h in hold)
        curves[k] = eq; ntr[k] = tl
    return curves, ntr, active

# ---------- baskets (41/W4): selection identical to 56 basket_runs ----------
didx = {x: i for i, x in enumerate(days)}; cidx = {x[-6:]: i for i, x in enumerate(syms)}
def basket_select(cands, seed, choice=False):
    """cands list of dicts en,ex,ret,f,i. Returns taken list (56 rng order)."""
    by_day = {}
    for c in cands: by_day.setdefault(c["en"], []).append(c)
    rng = np.random.default_rng(seed); free = -1; taken = []
    for en in sorted(by_day):
        if en <= free: continue
        lst = by_day[en]
        c = lst[int(rng.choice(len(lst))) if choice else rng.integers(len(lst))]
        taken.append(c); free = c["ex"]
    return taken
def basket_terminal(cands, cost, choice=False):
    caps, dds, tks = [], [], []
    for sd in range(NSEED):
        cap, eq = 1.0, [1.0]; taken = basket_select(cands, sd, choice)
        for c in taken:
            cap *= (1 + c["f"]*(c["ret"]-cost)); eq.append(cap)
        eq = np.array(eq); caps.append(cap)
        dds.append(float((eq/np.maximum.accumulate(eq)-1).min())); tks.append(len(taken))
    return np.array(caps), np.array(dds), np.array(tks)
def basket_curves(cands, choice=False):
    curves = np.ones((NSEED, ND, len(COSTS))); active = np.zeros((NSEED, ND))
    open_end = np.zeros(NSEED)
    for sd in range(NSEED):
        taken = basket_select(cands, sd, choice)
        cap = np.ones(len(COSTS)); cur = None
        ti = 0
        for t in range(s, e+1):
            while ti < len(taken) and taken[ti]["en"] <= t and cur is None:
                cur = taken[ti]; ti += 1
            if cur is not None and t >= cur["en"]:
                active[sd, t-s] = 1
                if t >= cur["ex"]:
                    cap = cap*(1 + cur["f"]*(cur["ret"]-np.array(COSTS)))
                    curves[sd, t-s] = cap; cur = None
                else:
                    fac = (1+cur["ret"])*Cf[t, cur["i"]]/Cf[cur["ex"], cur["i"]]
                    curves[sd, t-s] = cap*(1 + cur["f"]*(fac-1))
            else:
                curves[sd, t-s] = cap
        open_end[sd] = 1 if cur is not None else 0
    return curves, active, open_end

ev41 = []
df41 = pd.read_csv(f"{OUT}/events41.csv", dtype={"code": str})
for r in df41.itertuples():
    if not (r.buyable is True or str(r.buyable) == "True") or not np.isfinite(r.ret20): continue
    en = didx[str(r.signal_date)[:10]]; i = cidx[str(r.code).zfill(6)]
    ev41.append(dict(en=en, ex=en+20, ret=float(r.ret20), f=1.0, i=i))
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().values
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().values
rp60 = (Cf-L60)/np.maximum(H60-L60, 1e-12)
evw4 = []
for en in range(s, e):
    cand = np.where(LU[en-1] & ~LU[en-2] & main & valid[en-1] & ~ISST[en-1]
                    & (Cf[en-1] >= 3) & np.isfinite(rp60[en-1]) & (rp60[en-1] <= 0.5))[0]
    for i in cand:
        op = O[en, i]/Cf[en-1, i] if np.isfinite(O[en, i]) else np.nan
        if not (0.96 <= op <= 0.97): continue
        x = en+1
        while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
        if x >= T or not np.isfinite(C[x, i]): continue
        p = O[en, i]; sh = int(10000//(p*100))*100; f = sh*p/10000 if sh > 0 else 0.0
        evw4.append(dict(en=en, ex=x, ret=float(C[x, i]/p-1), f=float(f), i=int(i)))
print(f"FUNNEL57 cand41={len(ev41)} candW4={len(evw4)} cand_cold_cells={int(mask[s:e+1].sum())}")

cold_curves, cold_ntr, cold_active = cold_run()
w4_curves, w4_active, w4_open = basket_curves(evw4, choice=True)
d41_curves, d41_active, d41_open = basket_curves(ev41, choice=False)
SLEEVES = ["62cold", "W4", "41draft20"]
CUR = {"62cold": cold_curves, "W4": w4_curves, "41draft20": d41_curves}  # seed,day,cost
print(f"FUNNEL57 trades_med cold={int(np.median(cold_ntr))} "
      f"W4={int(np.median(basket_terminal(evw4,0.005,True)[2]))} "
      f"41={int(np.median(basket_terminal(ev41,0.005)[2]))} "
      f"active_share cold={float((cold_active>0).mean()):.4f} W4={float(w4_active.mean()):.4f} "
      f"41={float(d41_active.mean()):.4f} all3_active={float(((cold_active>0)&(w4_active>0)&(d41_active>0)).mean()):.4f} "
      f"open_at_end_med W4={float(np.median(w4_open))} 41={float(np.median(d41_open))}")

# baseline reproduction vs helper-56 RESULT56 base
BASE = {"62cold": dict(med=[3.119,2.535,1.676], p10=2.185, p90=2.947, mdd=-0.216),
        "W4": dict(med=[5.3617,3.7996,1.9034], p10=2.8857, p90=4.7325, mdd=-0.3247),
        "41draft20": dict(med=[5.4286,4.6153,3.3319], p10=1.9965, p90=9.1764, mdd=-0.4251)}
for name in SLEEVES:
    if name == "62cold":
        caps = {c: cold_curves[:, -1, ci] for ci, c in enumerate(COSTS)}
        eq = cold_curves[:, :, 1]; mdd = float(np.median((eq/np.maximum.accumulate(eq,1)-1).min(1)))
    else:
        ev, ch = (evw4, True) if name == "W4" else (ev41, False)
        caps = {c: basket_terminal(ev, c, ch)[0] for c in COSTS}
        mdd = float(np.median(basket_terminal(ev, 0.005, ch)[1]))
    meds = [float(np.median(caps[c])) for c in COSTS]
    p10, p90 = float(np.quantile(caps[0.005],.1)), float(np.quantile(caps[0.005],.9))
    ok = all(abs(meds[i]-BASE[name]["med"][i]) < 0.002 for i in range(3)) and abs(mdd-BASE[name]["mdd"]) < 0.002
    print(f"BASELINE57 {name} med={ [round(x,4) for x in meds] } p10={p10:.4f} p90={p90:.4f} "
          f"mdd_exit_or_mtm={mdd:.4f} target_med={BASE[name]['med']} match={ok}")
    assert ok, name

# sleeve daily returns seed,day,cost,sleeve
SR = np.zeros((NSEED, ND, len(COSTS), 3))
for j, name in enumerate(SLEEVES):
    cv = CUR[name]; prev = np.concatenate([np.ones((NSEED,1,len(COSTS))), cv[:, :-1]], axis=1)
    SR[:, :, :, j] = cv/prev-1
bench_r = mret[s:e+1].copy(); bench_r[0] = mret[s]  # bench curve from day s return
bench_curve = np.cumprod(1+bench_r)
print(f"BENCH57 mainboard_ew_gross fin={bench_curve[-1]:.4f} "
      f"mdd={float((bench_curve/np.maximum.accumulate(bench_curve)-1).min()):.4f} "
      f"note=56口径cumprod(mret[s+1:e+1])=1.346,此处含首日")

def cap_weights(w, lo=0.10, hi=0.50):
    w = np.array(w, float); w = w/w.sum()
    for _ in range(50):
        w2 = np.clip(w, lo, hi); w2 = w2/w2.sum()
        if np.max(np.abs(w2-w)) < 1e-12: w = w2; break
        w = w2
    return w
month_start = [i for i in range(ND) if i == 0 or ddays[i][:7] != ddays[i-1][:7]]
def combo_curves(mode, ci, fixed_w_by_year=None):
    """mode equal|rp|fixed(dict year->w per seed) ; returns curves, mean_turnover, weights_log"""
    curves = np.zeros((NSEED, ND)); turns = []; wlog = []
    for sd in range(NSEED):
        cap = np.full(3, 1/3); total = 1.0
        for i in range(ND):
            if i in month_start:
                if mode == "equal": w = np.full(3, 1/3)
                elif mode == "fixed": w = fixed_w_by_year[sd][int(ddays[i][:4])]
                elif i < 60: w = np.full(3, 1/3)
                else:
                    vol = SR[sd, i-60:i, ci, :].std(axis=0, ddof=1)
                    w = cap_weights(1/np.maximum(vol, 1e-9))
                if i > 0:
                    cur_w = cap/cap.sum(); turns.append(float(np.abs(w-cur_w).sum()/2))
                cap = cap.sum()*w
                if sd == 0: wlog.append((ddays[i], [round(float(x),4) for x in w]))
            cap = cap*(1+SR[sd, i, ci, :]); curves[sd, i] = cap.sum()
    return curves, float(np.mean(turns)) if turns else 0.0, wlog

def wk_returns(curve1d):
    lr = np.diff(np.log(np.concatenate([[1.0], curve1d])))
    wk = {}
    for i, ds in enumerate(ddays):
        k = dt.date.fromisoformat(ds).isocalendar()[:2]; wk[k] = wk.get(k, 0.0)+lr[i]
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])
_, bench_wk = wk_returns(bench_curve)
def curve_stats(curves_by_cost):
    """curves_by_cost list over COSTS of (seed,day). Returns dict."""
    meds = [float(np.median(c[:, -1])) for c in curves_by_cost]
    c = curves_by_cost[1]
    mdd = float(np.median((c/np.maximum.accumulate(c,1)-1).min(1)))
    def seg_ratio(lo, hi):
        idx = [i for i, x in enumerate(ddays) if lo <= x <= hi]
        i0 = idx[0]-1
        base = c[:, i0] if i0 >= 0 else np.ones(NSEED)
        return float(np.median(c[:, idx[-1]]/base))
    yr = {y: seg_ratio(f"{y}-01-01", f"{y}-12-31") for y in range(2021, 2027)}
    ts, tas = [], []
    for sd in range(NSEED):
        _, wk = wk_returns(c[sd])
        d_ = wk-bench_wk; ts.append(d_.mean()/(d_.std(ddof=1)/np.sqrt(len(d_))))
        tas.append(wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk))))
    # monthly concentration / worst month / longest dd (per seed, median)
    months = sorted(set(x[:7] for x in ddays)); top3, worst, longdd = [], [], []
    for sd in range(NSEED):
        ml = []
        for mo in months:
            idx = [i for i, x in enumerate(ddays) if x[:7] == mo]
            base = c[sd, idx[0]-1] if idx[0] > 0 else 1.0
            ml.append(np.log(c[sd, idx[-1]]/base))
        ml = np.array(ml); tot = ml.sum()
        top3.append(float(np.sort(ml)[-3:].sum()/tot) if tot > 0 else np.nan)
        worst.append(float(np.exp(ml.min())-1))
        pk = np.maximum.accumulate(c[sd]); under = c[sd] < pk
        run = mx = 0
        for u in under:
            run = run+1 if u else 0; mx = max(mx, run)
        longdd.append(mx)
    # breakeven cost: log(med) linear in cost, root
    x = np.array(COSTS); y = np.log(meds)
    slope, intercept = np.polyfit(x, y, 1)
    be = float(-intercept/slope) if slope < 0 else float("nan")
    return dict(med_cost0025=round(meds[0],4), med_cost005=round(meds[1],4), med_cost01=round(meds[2],4),
                p10_005=round(float(np.quantile(c[:,-1],.1)),4), p90_005=round(float(np.quantile(c[:,-1],.9)),4),
                mdd_mtm_005=round(mdd,4), seg2021_23_curve=round(seg_ratio("2021-01-01","2023-12-31"),4),
                seg2024_26_curve=round(seg_ratio("2024-01-01","2026-12-31"),4),
                yearly_curve={str(k): round(v,4) for k,v in yr.items()},
                weekly_t_vs_bench_med=round(float(np.median(ts)),3),
                weekly_t_abs_med=round(float(np.median(tas)),3), n_weeks=len(bench_wk),
                top3_month_share_med=round(float(np.nanmedian(top3)),4),
                worst_month_med=round(float(np.median(worst)),4),
                longest_dd_days_med=int(np.median(longdd)), breakeven_cost_approx=round(be,4))

RES = []
def emit(name, curves_by_cost, extra=""):
    r = dict(name=name, **curve_stats(curves_by_cost), extra=extra)
    RES.append(r); print("RESULT57 " + json.dumps(r, ensure_ascii=False), flush=True); return r

for name in SLEEVES:
    emit(f"sleeve_{name}", [CUR[name][:, :, ci] for ci in range(3)],
         extra="mdd=MTM日频(41/W4与原exit-only口径不同,见BASELINE57)")
combo = {}
for mode in ("equal", "rp"):
    cs, turns = [], []
    for ci in range(3):
        cv, tn, wlog = combo_curves(mode, ci); cs.append(cv); turns.append(tn)
        if mode == "rp" and ci == 1:
            ws = np.array([w for _, w in wlog])
            print(f"RP_WEIGHTS seed0 monthly mean={ [round(float(x),4) for x in ws.mean(0)] } "
                  f"min={ [round(float(x),4) for x in ws.min(0)] } max={ [round(float(x),4) for x in ws.max(0)] } "
                  f"first_rp={wlog[3]} last={wlog[-1]}")
    combo[mode] = cs
    emit(f"combo_{mode}", cs, extra=f"monthly_rebal_turnover_mean_cost005={turns[1]:.4f} rebal_cost_not_charged")

# correlations per seed, cost005, daily & weekly, median matrix; down-week weekly
def corr_median(series_list):
    """series_list: 3 arrays (seed, T). Returns median corr matrix + p10/p90 off-diag."""
    mats = []
    for sd in range(NSEED):
        X = np.vstack([x[sd] for x in series_list]); mats.append(np.corrcoef(X))
    mats = np.array(mats); return np.median(mats, axis=0), mats
daily_series = [SR[:, :, 1, j] for j in range(3)]
cd, cd_all = corr_median(daily_series)
wk_series = [np.array([wk_returns(CUR[n][sd, :, 1])[1] for sd in range(NSEED)]) for n in SLEEVES]
cw, cw_all = corr_median(wk_series)
down = bench_wk < 0
cwd, _ = corr_median([x[:, down] for x in wk_series])
for label, mat, allm in (("daily", cd, cd_all), ("weekly", cw, cw_all), ("weekly_bench_down", cwd, None)):
    pairs = {}
    for a, b in ((0,1),(0,2),(1,2)):
        pairs[f"{SLEEVES[a]}~{SLEEVES[b]}"] = round(float(mat[a,b]),4)
        if allm is not None:
            pairs[f"{SLEEVES[a]}~{SLEEVES[b]}_p10p90"] = [round(float(np.quantile(allm[:,a,b],.1)),4),
                                                         round(float(np.quantile(allm[:,a,b],.9)),4)]
    print(f"CORR57 {label} median_over_seeds {json.dumps(pairs)} n_down_weeks={int(down.sum())}/{len(down)}")

# rolling OOS: RP weights prior 3y vol fixed for test year; equal comparator
oos = {}
for mode in ("equal", "rp_oos"):
    yearly_med = {}
    for Y in (2024, 2025, 2026):
        if mode == "equal":
            cv = combo["equal"][1]
        else:
            fixed = []
            tr_idx = [i for i, x in enumerate(ddays) if Y-3 <= int(x[:4]) <= Y-1]
            for sd in range(NSEED):
                vol = SR[sd, tr_idx, 1, :].std(axis=0, ddof=1)
                fixed.append({y: (cap_weights(1/np.maximum(vol,1e-9)) if y == Y else np.full(3,1/3))
                              for y in range(2021, 2027)})
            cv, _, _ = combo_curves("fixed", 1, fixed)
            print(f"OOS57 rp_weights_{Y} seed0={ [round(float(x),4) for x in fixed[0][Y]] } "
                  f"median_over_seeds={ [round(float(np.median([fixed[sd][Y][j] for sd in range(NSEED)])),4) for j in range(3)] }")
        idx = [i for i, x in enumerate(ddays) if int(x[:4]) == Y]
        yearly_med[Y] = float(np.median(cv[:, idx[-1]]/cv[:, idx[0]-1]))
    prod = float(np.prod(list(yearly_med.values())))
    oos[mode] = dict(yearly={str(k): round(v,4) for k,v in yearly_med.items()}, product=round(prod,4))
    print(f"OOS57 {mode} {json.dumps(oos[mode])}")

# random-weight control (Dirichlet fixed targets, monthly reset, 0.5%)
rng = np.random.default_rng(12345); rand_caps = []
for draw in range(30):
    w = rng.dirichlet([1,1,1]); fixed = [{y: w for y in range(2021,2027)} for _ in range(NSEED)]
    cv, _, _ = combo_curves("fixed", 1, fixed)
    rand_caps.append(float(np.median(cv[:, -1])))  # median over sleeve seeds per weight draw
print(f"RANDOM57 dirichlet_weights med_of_meds={float(np.median(rand_caps)):.4f} "
      f"p10={float(np.quantile(rand_caps,.1)):.4f} p90={float(np.quantile(rand_caps,.9)):.4f} n_draws=30")
print(f"BENCH57 fin={bench_curve[-1]:.4f} yearly=" +
      json.dumps({y: round(float(bench_curve[[i for i,x in enumerate(ddays) if int(x[:4])==y][-1]] /
      (bench_curve[[i for i,x in enumerate(ddays) if int(x[:4])==y][0]-1] if y>2021 else 1.0)),4)
      for y in range(2021,2027)}))
print("TRIALS57 combos=2(equal,rp60_cap10_50) x costs3; oos_rp=3 yearly weight sets; "
      "random_weights=30 draws(control,not selection); sleeve params all inherited from 62/W4/41, "
      "zero search this item except rp cap/window pre-stated; prior cumulative ~15000 param sets (LESSONS)")

with open(f"{OUT}/results.csv", "w", newline="") as fh:
    keys = list(RES[0].keys()); w = csv.DictWriter(fh, fieldnames=keys); w.writeheader()
    for r in RES: w.writerow(r)
json.dump(dict(results=RES, corr_daily=cd.tolist(), corr_weekly=cw.tolist(),
               corr_weekly_down=cwd.tolist(), sleeves=SLEEVES, oos=oos,
               random_dirichlet=dict(med=float(np.median(rand_caps)),
                                     p10=float(np.quantile(rand_caps,.1)),
                                     p90=float(np.quantile(rand_caps,.9))),
               bench_fin=float(bench_curve[-1])),
          open(f"{OUT}/results.json", "w"), indent=1, ensure_ascii=False)
med_curves = pd.DataFrame({"date": ddays, "bench_ew_gross": bench_curve,
    **{f"sleeve_{n}_med005": np.median(CUR[n][:, :, 1], axis=0) for n in SLEEVES},
    **{f"combo_{m}_med005": np.median(combo[m][1], axis=0) for m in combo}})
med_curves.to_csv(f"{OUT}/daily_curves_median.csv", index=False)
print("DONE57")
