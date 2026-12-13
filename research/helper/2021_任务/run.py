#!/usr/bin/env python3
"""2021: cold-62 candidate exhaustion audit (monthly candidates / gate / occupancy).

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
            if track_occ: occ[k, t-s] = sum(1 for h in hold if h >= 0)
        fin[k] = eq[-1]; mdd[k] = (eq/np.maximum.accumulate(eq, 0)-1).min(0)
        ntr[k] = ntl; curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, s=s, e=e, curves=np.array(curves), occ=occ, entries=entries,
                cand_days=sum(c is not None for c in cands[s:e]))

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
json.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "monthly.json"), "w"),
          ensure_ascii=False, indent=1)
print("DONE")
