#!/usr/bin/env python3
"""2027: cold-62 exhaustion-period opportunity cost (descriptive only).
Reuses 2021 exhaustion definition/engine and 2023 FILT equal-weight caliber.

Frozen rule reproduced unchanged from helper 2015/2018 run.py (62 D+gate lag1):
elig = main board, traded, nhist>=120, close>=3, non-ST point-in-time,
no |ret|>25% in prior 60d, finite r20/off60, amt20>0.
mask = elig & pct(r20)>0.6 & pct(amt20)<=0.2 & pct(off60)<=0.2
(percentiles over full elig universe that day).
Entry: signal day t-1 mask, entry day t close, gate = main-board equal-weight
level above its 20d MA on entry day, entry-day elig, traded, not sealed
limit-up. K=8 slots, hold 10 trading days, exit defer sealed limit-down /
suspended, 30 seeds random pick among candidates, roundtrip cost.
No parameter change, no threshold scan, no new split. 2015 already judged
parity split-half not both passing -> downgraded to observation; this audit
does not report a pass.

Audit definitions (entry-day aligned):
- raw signal pool on entry day t = |mask[t-1]|.
- executable candidates on t = |mask[t-1] & elig[t] & traded[t] & ~luS[t]|
  (counted regardless of gate, so gate-off vs candidate-zero are separable).
- exhausted day = gate closed OR executable candidates == 0.
- occupancy = occupied slots / 8, averaged over 30 seeds and days;
  empty share = 1 - occupancy; fully-empty = seed-days with 0 occupied /8.
Monthly rows aggregate entry days in that calendar month.
Rolling OOS (descriptive, rule frozen, no fitting): standalone calendar-year
runs and standalone rolling 3-year windows, capital reset each window.
"""
import os, datetime as dt, json
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"FUNNEL syms={N} main={int(main.sum())}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0); Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0., R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); o = cs.copy(); o[w:] = cs[w:]-cs[:-w]; return o
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2); off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); above = lvl > pd.Series(lvl).rolling(20).mean().values
print(f"FUNNEL elig_stockdays={int(elig.sum())} mask_stockdays={int(mask.sum())} gate_days_allpanel={int(above.sum())}/{T}")

START, END = "2021-01-04", "2026-11-30"
s0 = days.index(next(x for x in days if x >= START))
e0 = max(i for i, x in enumerate(days) if x <= END)

def run(mask_, start=START, end=END, K=8, Hd=10, lag=1, costs=(0.0025, 0.005, 0.01), nsim=30, track_occ=False):
    s = days.index(next(x for x in days if x >= start))
    e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s, e):
        if not above[t]: continue
        idx = np.where(mask_[t-lag] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; occ = np.zeros((nsim, e-s+1)) if track_occ else None
    empty_w = np.zeros((nsim, e-s+1)) if track_occ else None
    entries = np.zeros((nsim, e-s+1)) if track_occ else None
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((K, nc), 1/K)
        hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e-s+1, nc)); ntl = 0
        for t in range(s, e+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    cap[j] *= (1+P[t, i]/P[ent[j], i]-1-np.array(costs)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                    if track_occ: entries[k, t-s] = len(pick)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum(0)
            if track_occ:
                occ[k, t-s] = sum(1 for h in hold if h >= 0)
                empty_w[k, t-s] = sum(v[j,1] for j in range(K) if hold[j] < 0) / eq[t-s,1] if eq[t-s,1]>0 else 0.
        fin[k] = eq[-1]; mdd[k] = (eq/np.maximum.accumulate(eq, 0)-1).min(0)
        ntr[k] = ntl; curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, s=s, e=e, curves=np.array(curves), occ=occ, entries=entries,
                cand_days=sum(c is not None for c in cands[s:e]), empty_w=empty_w)

def summ(o, ci=1):
    f = o["fin"][:, ci]
    return dict(med=round(float(np.median(f)), 4), p10=round(float(np.percentile(f, 10)), 4),
                p90=round(float(np.percentile(f, 90)), 4),
                mdd_med=round(float(np.median(o["mdd"][:, ci])), 4),
                ntr_med=int(np.median(o["ntr"])), cand_days=o["cand_days"])

def weekly_series(o):
    cur = o["curves"][:, :, 1]; dd = days[o["s"]:o["e"]+1]
    lr = np.diff(np.log(np.median(cur, axis=0))); br = mret[o["s"]+1:o["e"]+1]; wk = {}
    for i, x in enumerate(dd[1:]):
        k = dt.date.fromisoformat(x).isocalendar()[:2]
        wk.setdefault(k, [0., 0.]); wk[k][0] += lr[i]; wk[k][1] += br[i]
    a = np.array([wk[k][0] for k in sorted(wk)]); b = np.array([wk[k][1] for k in sorted(wk)])
    return a, b

full = run(mask, track_occ=True)
seg1 = run(mask, end="2023-12-29"); seg2 = run(mask, start="2024-01-02")
ctrl = run(elig)  # random control: elig pool, same gate/slots/hold/cost
a, b = weekly_series(full); ac, _ = weekly_series(ctrl)
t_ew = stats.ttest_rel(a, b); t_ctrl = stats.ttest_rel(a, ac)
print("FULL costs", {str(c): summ(full, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))})
print("SEG 2021-23", summ(seg1), "2024-26", summ(seg2))
print("CONTROL elig-random 0.5%", summ(ctrl))
print(f"WEEKLY n_weeks={len(a)} t_vs_EW={t_ew.statistic:.3f} p={t_ew.pvalue:.4f} "
      f"t_vs_control={t_ctrl.statistic:.3f} p={t_ctrl.pvalue:.4f} "
      f"mean_wk_excess_vs_EW={np.mean(a-b):.5f} vs_control={np.mean(a-ac):.5f}")
print("BENCH_EW_terminal", round(float(np.prod(1+mret[s0+1:e0+1])), 4))
# yearly standalone (capital reset) + rolling 3y standalone
for y in range(2021, 2027):
    o = run(mask, start=f"{y}-01-01", end=f"{y}-12-31" if y < 2026 else END)
    print(f"YEAR {y}", summ(o))
for y0 in range(2021, 2025):
    o = run(mask, start=f"{y0}-01-01", end=f"{y0+2}-12-31" if y0+2 < 2026 else END)
    print(f"ROLL3Y {y0}-{y0+2}", summ(o))

# ---- exhaustion audit, entry-day aligned ----
idxs = list(range(s0, e0+1))  # entry days incl. final mark day; candidate stats use t<e0 entries
raw = np.array([int(mask[t-1].sum()) for t in idxs], dtype=float)
exe = np.array([int((mask[t-1] & elig[t] & traded[t] & ~luS[t]).sum()) for t in idxs], dtype=float)
gate = np.array([bool(above[t]) for t in idxs])
elig_n = np.array([int(elig[t-1].sum()) for t in idxs], dtype=float)
occ_mean = full["occ"].mean(0)          # mean occupied slots per day (30 seeds)
fully_empty = (full["occ"] == 0).mean(0)
entries_mean = full["entries"].mean(0)
exhausted = (~gate) | (exe == 0)
# final day e0 is mark-only (no entry); exclude it from candidate/gate day stats
core = np.arange(len(idxs)-1)
print(f"AUDIT entry_days={len(core)} gate_open={int(gate[core].sum())} gate_closed={int((~gate[core]).sum())} "
      f"gate_open_share={gate[core].mean():.4f}")
print(f"AUDIT exec_cand0_days={int((exe[core]==0).sum())} raw_cand0_days={int((raw[core]==0).sum())} "
      f"exhausted_days={int(exhausted[core].sum())} exhausted_share={exhausted[core].mean():.4f} "
      f"gate_closed_and_cand0={int(((~gate[core])&(exe[core]==0)).sum())} "
      f"gate_open_but_cand0={int((gate[core]&(exe[core]==0)).sum())} "
      f"gate_closed_but_cand_pos={int(((~gate[core])&(exe[core]>0)).sum())}")
print(f"AUDIT occupancy_mean_slots={occ_mean.mean():.4f}/8 occupancy_share={occ_mean.mean()/8:.4f} "
      f"empty_slot_share={1-occ_mean.mean()/8:.4f} fully_empty_seedday_share={fully_empty.mean():.4f} "
      f"entries_per_seed_total_mean={entries_mean.sum():.2f}")
def q(x):
    return {f"p{p}": round(float(np.percentile(x, p)), 4) for p in (5, 10, 25, 50, 75, 90, 95)}
print("DAILY raw_signal_pool quantiles", q(raw[core]), "min", raw[core].min(), "max", raw[core].max(), "mean", round(float(raw[core].mean()), 2))
print("DAILY exec_candidates quantiles", q(exe[core]), "min", exe[core].min(), "max", exe[core].max(), "mean", round(float(exe[core].mean()), 2))
print("DAILY elig_pool quantiles", q(elig_n[core]))
print("DAILY occupancy_share quantiles", q(occ_mean/8))

months = sorted(set(days[t][:7] for t in idxs[:-1]))
rows = []
for mo in months:
    sel = np.array([i for i in core if days[idxs[i]][:7] == mo])
    rows.append(dict(month=mo, days=len(sel), gate_open=int(gate[sel].sum()),
                     gate_closed=int((~gate[sel]).sum()),
                     raw_mean=round(float(raw[sel].mean()), 1), raw_med=float(np.median(raw[sel])),
                     raw_min=int(raw[sel].min()), raw_max=int(raw[sel].max()),
                     exe_mean=round(float(exe[sel].mean()), 1), exe_med=float(np.median(exe[sel])),
                     exe_min=int(exe[sel].min()),
                     cand0=int((exe[sel] == 0).sum()), exh=int(exhausted[sel].sum()),
                     exh_share=round(float(exhausted[sel].mean()), 3),
                     occ=round(float(occ_mean[sel].mean()/8), 3),
                     empty=round(float(1-occ_mean[sel].mean()/8), 3),
                     fully_empty=round(float(fully_empty[sel].mean()), 3),
                     entries=round(float(entries_mean[sel].sum()), 1)))
print("MONTHLY month days gate_open gate_closed raw_mean raw_med raw_min raw_max exe_mean exe_med exe_min cand0_days exhausted_days exh_share occ_share empty_share fully_empty_share entries_per_seed")
for r in rows:
    print("M", r["month"], r["days"], r["gate_open"], r["gate_closed"], r["raw_mean"], r["raw_med"],
          r["raw_min"], r["raw_max"], r["exe_mean"], r["exe_med"], r["exe_min"], r["cand0"],
          r["exh"], r["exh_share"], r["occ"], r["empty"], r["fully_empty"], r["entries"])
for key in ("raw_mean", "exe_mean", "gate_open", "exh_share", "occ", "empty", "fully_empty", "entries"):
    print(f"MONTHLY_DIST {key}", q(np.array([r[key] for r in rows], dtype=float)),
          "min", min(r[key] for r in rows), "max", max(r[key] for r in rows))
full_exh = [r["month"] for r in rows if r["exh_share"] == 1.0]
half_exh = [r["month"] for r in rows if r["exh_share"] >= 0.5]
zero_gate = [r["month"] for r in rows if r["gate_open"] == 0]
print("EXHAUSTED_MONTHS exh_share=1.0:", full_exh)
print("EXHAUSTED_MONTHS exh_share>=0.5:", half_exh, "count", len(half_exh), "/", len(rows))
print("MONTHS gate_open=0:", zero_gate)
print("MONTHS any cand0 day:", [r["month"] for r in rows if r["cand0"] > 0])
# longest exhausted streaks (trading days)
streaks = []; cur = 0; start_i = None
for i in core:
    if exhausted[i]:
        if cur == 0: start_i = i
        cur += 1
    else:
        if cur: streaks.append((cur, days[idxs[start_i]], days[idxs[i-1]]))
        cur = 0
if cur: streaks.append((cur, days[idxs[start_i]], days[idxs[core[-1]]]))
streaks.sort(reverse=True)
print("EXHAUSTED_STREAKS top10 (len,start,end):", streaks[:10])
print("EXHAUSTED_STREAKS >=10d count:", sum(1 for s_ in streaks if s_[0] >= 10),
      ">=20d count:", sum(1 for s_ in streaks if s_[0] >= 20))
# by year audit summary
for y in range(2021, 2027):
    sel = np.array([i for i in core if days[idxs[i]][:4] == str(y)])
    if len(sel) == 0: continue
    print(f"YEAR_AUDIT {y} days={len(sel)} gate_open_share={gate[sel].mean():.3f} "
          f"raw_mean={raw[sel].mean():.1f} exe_mean={exe[sel].mean():.1f} cand0={int((exe[sel]==0).sum())} "
          f"exh_share={exhausted[sel].mean():.3f} occ_share={occ_mean[sel].mean()/8:.3f} "
          f"fully_empty={fully_empty[sel].mean():.3f} entries_per_seed={entries_mean[sel].sum():.1f}")
# gate-state conditional candidate size
print(f"COND gate_open exe_mean={exe[core][gate[core]].mean():.1f} raw_mean={raw[core][gate[core]].mean():.1f} "
      f"gate_closed exe_mean={exe[core][~gate[core]].mean():.1f} raw_mean={raw[core][~gate[core]].mean():.1f}")
print(f"COND occupancy gate_open_days={occ_mean[core][gate[core]].mean()/8:.3f} gate_closed_days={occ_mean[core][~gate[core]].mean()/8:.3f}")
# warmup caveat: panel starts 2020-09-28 and elig needs nhist>=120, so
# 2021-01..03 candidate-zero is largely panel warmup, not market exhaustion.
first_mask = next(days[t] for t in range(T) if mask[t].any())
print("WARMUP first_mask_signal_day", first_mask)
rows_x = [r for r in rows if r["month"] >= "2021-04"]
print(f"EXWARMUP months={len(rows_x)} 2021-04..2026-11")
for key in ("raw_mean", "exe_mean", "gate_open", "exh_share", "occ", "empty", "fully_empty", "entries"):
    print(f"EXWARMUP_DIST {key}", q(np.array([r[key] for r in rows_x], dtype=float)),
          "min", min(r[key] for r in rows_x), "max", max(r[key] for r in rows_x))
sel_x = np.array([i for i in core if days[idxs[i]] >= "2021-04-01"])
print(f"EXWARMUP_DAILY entry_days={len(sel_x)} gate_open_share={gate[sel_x].mean():.4f} "
      f"cand0_days={int((exe[sel_x]==0).sum())} exhausted_share={exhausted[sel_x].mean():.4f} "
      f"gate_open_but_cand0={int((gate[sel_x]&(exe[sel_x]==0)).sum())}")
print("EXWARMUP exhausted_months exh=1.0:", [r["month"] for r in rows_x if r["exh_share"] == 1.0],
      "exh>=0.5 count", sum(1 for r in rows_x if r["exh_share"] >= 0.5), "/", len(rows_x))
# ---- 2027 opportunity cost: empty slots vs contemporaneous FILT EW (2023 caliber) ----
# FILT (2023): valid=finite close & |R|<=0.25; sel=valid & point-in-time non-ST & Cf>=3;
# daily EW return dyF[t]=mean Rc[t,sel[t]] (return into t). Gate/engine mret unchanged.
valid = np.isfinite(C) & ~bad
FILT = valid & ~ISST & (Cf >= 3)
dyF = np.array([Rc[t, FILT[t]].mean() if FILT[t].any() else 0. for t in range(T)])
# 2023 monthly turnover (for approximate EW-sleeve cost drag only)
turn_m = {}
for t in range(s0, e0):
    dy = dyF[t]; w = np.zeros(N); sel = FILT[t]
    w[sel] = (1/sel.sum())*(1+Rc[t, sel])/(1+dy)
    tg = np.zeros(N); tg[FILT[t+1]] = 1/max(FILT[t+1].sum(), 1)
    turn_m[days[t][:7]] = turn_m.get(days[t][:7], 0.) + 0.5*np.abs(w-tg).sum()
eqF = np.cumprod(1+dyF[s0:e0+1]); eqFc = eqF.copy()
for i in range(e0-s0):
    if days[s0+i][:7] != days[s0+i+1][:7]: eqFc[i:] *= (1-0.005*turn_m[days[s0+i][:7]])
print(f"EW_FILT_2023CALIBER gross_terminal={eqF[-1]:.4f} cost05_monthly_turnover={eqFc[-1]:.4f} "
      f"turnover_total={sum(turn_m.values()):.4f} filt_stockdays_window={int(FILT[s0:e0+1].sum())}")
# Counterfactual: cash in empty slots at close t earns dyF[t+1] (gross).
# cf daily ret = actual daily ret (0.5% cost curve) + empty_capital_weight[t] * dyF[t+1].
eq62 = full["curves"][:, :, 1]; ew_w = full["empty_w"]
r62 = eq62[:, 1:]/eq62[:, :-1]-1
cf_r = r62 + ew_w[:, :-1]*dyF[s0+1:e0+1][None, :]
cf_eq = np.empty_like(eq62); cf_eq[:, 0] = eq62[:, 0]
cf_eq[:, 1:] = eq62[:, [0]]*np.cumprod(1+cf_r, axis=1)
print(f"CF_FULLWINDOW actual_med={np.median(eq62[:,-1]):.4f} cf_gross_med={np.median(cf_eq[:,-1]):.4f} "
      f"cf_p10={np.percentile(cf_eq[:,-1],10):.4f} cf_p90={np.percentile(cf_eq[:,-1],90):.4f} "
      f"empty_cap_weight_mean={ew_w.mean():.4f} empty_count_share_mean={1-occ_mean.mean()/8:.4f}")
# Monthly, ex-warmup 2021-04..2026-11. Classification uses only that month's
# exhausted-day share (2021 definition; exhausted month = share>=0.5 as in 2021,
# full-exhausted =1.0). Returns are contemporaneous same-month: descriptive,
# NOT a tradable timing rule (month class is only fully known at month end).
rowd = {r["month"]: r for r in rows}
months_x = [r["month"] for r in rows if r["month"] >= "2021-04"]
opp = []
for mo in months_x:
    didx = [i for i in range(s0, e0+1) if days[i][:7] == mo]
    prev = didx[0]-1
    a_ret = eq62[:, didx[-1]-s0]/eq62[:, prev-s0]-1
    c_ret = cf_eq[:, didx[-1]-s0]/cf_eq[:, prev-s0]-1
    ew_ret = float(np.prod(1+dyF[didx])-1)
    capw = float(ew_w[:, [i-s0 for i in didx]].mean())
    drag = capw*0.005*turn_m.get(mo, 0.)  # approx EW internal-turnover drag at 0.5%; sleeve entry/exit extra, uncounted
    opp.append(dict(month=mo, exh=rowd[mo]["exh_share"], gate_open=rowd[mo]["gate_open"],
                    empty_count=rowd[mo]["empty"], empty_capw=capw, ew=ew_ret,
                    act_med=float(np.median(a_ret)), act_mean=float(a_ret.mean()),
                    cf_med=float(np.median(c_ret)), opp_med=float(np.median(c_ret-a_ret)),
                    opp_mean=float((c_ret-a_ret).mean()), approx_capw_ew=capw*ew_ret,
                    approx_count_ew=rowd[mo]["empty"]*ew_ret, drag05=drag,
                    opp_net_approx=float(np.median(c_ret-a_ret))-drag,
                    a_ret=a_ret, c_ret=c_ret))
print("OPP_MONTHLY month exh_share gate_open empty_count empty_capw ew_filt act62_med cf_med opp_med opp_mean approx_capw_x_ew approx_count_x_ew drag05_approx opp_net_approx")
for o in opp:
    print(f"OPP {o['month']} {o['exh']:.3f} {o['gate_open']} {o['empty_count']:.3f} {o['empty_capw']:.4f} "
          f"{o['ew']:+.4f} {o['act_med']:+.4f} {o['cf_med']:+.4f} {o['opp_med']:+.4f} {o['opp_mean']:+.4f} "
          f"{o['approx_capw_ew']:+.4f} {o['approx_count_ew']:+.4f} {o['drag05']:.4f} {o['opp_net_approx']:+.4f}")
def grp(name, sel):
    g = [o for o in opp if sel(o)]
    if not g: print(f"GROUP {name} n=0"); return
    def ms(key): 
        x = np.array([o[key] for o in g]); return f"mean={x.mean():+.4f} med={np.median(x):+.4f}"
    def comp(key): return float(np.prod([1+o[key] for o in g]))
    a_seed = np.prod(np.array([1+o["a_ret"] for o in g]), axis=0)
    c_seed = np.prod(np.array([1+o["c_ret"] for o in g]), axis=0)
    x = np.array([o["opp_med"] for o in g]); tt = stats.ttest_1samp(x, 0)
    print(f"GROUP {name} n_months={len(g)} exh {ms('exh')} empty_count {ms('empty_count')} empty_capw {ms('empty_capw')}")
    print(f"GROUP {name} ew_filt {ms('ew')} ew_compounded_noncontig={comp('ew'):.4f} "
          f"act62_med {ms('act_med')} act_compounded_of_monthly_med={comp('act_med'):.4f} "
          f"act_seed_comp med={np.median(a_seed):.4f} p10={np.percentile(a_seed,10):.4f} p90={np.percentile(a_seed,90):.4f}")
    print(f"GROUP {name} cf_med {ms('cf_med')} cf_compounded_of_monthly_med={comp('cf_med'):.4f} "
          f"cf_seed_comp med={np.median(c_seed):.4f} p10={np.percentile(c_seed,10):.4f} p90={np.percentile(c_seed,90):.4f} "
          f"cf_over_act_seed_med_ratio={np.median(c_seed/a_seed):.4f}")
    print(f"GROUP {name} opp_med {ms('opp_med')} opp_sum_monthly_med={x.sum():+.4f} opp_t_months={tt.statistic:.3f} p={tt.pvalue:.4f} "
          f"approx_capw_x_ew {ms('approx_capw_ew')} opp_net_approx {ms('opp_net_approx')} "
          f"months_opp_pos={int((x>0).sum())}/{len(g)} months_ew_pos={int(sum(o['ew']>0 for o in g))}/{len(g)} "
          f"months_act_pos={int(sum(o['act_med']>0 for o in g))}/{len(g)}")
grp("ALL_EXWARMUP", lambda o: True)
grp("EXHAUSTED_exh>=0.5", lambda o: o["exh"] >= 0.5)
grp("NONEXHAUSTED_exh<0.5", lambda o: o["exh"] < 0.5)
grp("FULL_EXHAUSTED_exh=1.0", lambda o: o["exh"] == 1.0)
for key in ("ew", "act_med", "opp_med", "empty_capw"):
    x1 = np.array([o[key] for o in opp if o["exh"] >= 0.5]); x0 = np.array([o[key] for o in opp if o["exh"] < 0.5])
    tt = stats.ttest_ind(x1, x0, equal_var=False)
    print(f"WELCH exhausted_minus_nonexhausted {key} diff_mean={x1.mean()-x0.mean():+.4f} t={tt.statistic:.3f} p={tt.pvalue:.4f} n1={len(x1)} n0={len(x0)}")
for key in ("ew", "act_med", "opp_med", "empty_capw", "empty_count"):
    x = np.array([o["exh"] for o in opp]); y = np.array([o[key] for o in opp])
    print(f"CORR exh_share_vs_{key} pearson={np.corrcoef(x,y)[0,1]:+.4f} spearman={stats.spearmanr(x,y).statistic:+.4f} n={len(opp)}")
for lab, sel in [("SEG_2021-04_2023-12", lambda o: o["month"] <= "2023-12"),
                 ("SEG_2024-01_2026-11", lambda o: o["month"] >= "2024-01")]:
    grp(lab, sel); grp(lab+"_EXHAUSTED", lambda o, s=sel: s(o) and o["exh"] >= 0.5)
    grp(lab+"_NONEXHAUSTED", lambda o, s=sel: s(o) and o["exh"] < 0.5)
for y in range(2021, 2027):
    grp(f"YEAR_{y}" + ("_Apr-Dec" if y == 2021 else ""), lambda o, y=y: o["month"][:4] == str(y))
# checks
checks = [("months_exwarmup_68", len(opp) == 68),
          ("exhausted_months_32", sum(o["exh"] >= 0.5 for o in opp) == 32),
          ("replicate_62_med_2.5349", abs(np.median(eq62[:, -1])-2.5349) < 0.0005),
          ("replicate_filt_gross_1.5202", abs(eqF[-1]-1.5202) < 0.0005),
          ("replicate_filt_cost05_1.4140", abs(eqFc[-1]-1.4140) < 0.0005),
          ("opp_finite", all(np.isfinite(o["opp_med"]) for o in opp))]
for n_, ok in checks: print(f"CHECK {n_}: {'PASS' if ok else 'FAIL'}")
assert all(ok for _, ok in checks)
print("DONE 2027")
