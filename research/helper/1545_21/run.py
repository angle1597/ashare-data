#!/usr/bin/env python3
"""HELPER_TODO 1545: monthly vs weekly rebalancing cost drag.
Base = cold-pool candidate, item62 D+gate lag1 as reproduced in 1534/1535
(engine reused; baseline cell H10 must replicate 1534 cap=inf x H10:
2.4993/2.2559/1.8370 at 0.25/0.5/1%):
 main board, price>=3, point-in-time isST excluded, no |daily ret|>25% in 60d,
 >=60 traded days in panel, finite 20d mean turnover (1534 elig, kept for
 replication); candidate = r20 top40% & amt20 (close*vol proxy) lowest20% &
 drawdown-from-60d-high deepest20%; 8 slots equal weight, signal T close,
 buy T+1 close (lag1), sell at hold-H close, defer limit-down/suspended,
 force-close last day, market gate = entry-day main-board EW level > 20d MA.
This item only: same candidate rule / same entry / same 30 seeds, vary ONLY
the staggered slot holding period H in {5 (weekly), 10 (baseline),
20 (monthly)} trading days. This is a per-slot hold length, NOT a
synchronised calendar full-portfolio rebalance (that would break baseline
replication); slots refill on any day a slot is free and the gate is open.
Costs {0 (gross), 0.25, 0.5, 1}% round-trip, charged once at exit as
cap *= (1 + r - cost), identical bookkeeping to 1534/1535.
Reported per H: trades, actual hold length, slot occupancy, annualised
one-way turnover (capital-weighted, gross column: sum over exits of
exit slot value / portfolio equity that day, divided by years =
curve trading days/252; buy-side likewise), cost drag = gross terminal
minus net terminal (median and paired-seed median, plus % of gross and
annualised drag 1-(net/gross)^(1/years)), net terminal med/p10/p90,
weekly t vs main-board EW, drawdown, two segments, yearly.
Controls: main-board EW (gross) and random-elig same-shape at each H
(same gate/entry/costs/seeds) to separate holding-length exposure from
candidate selection. No other parameter scanned; base rule itself from
~15,000 prior sets (item62/1525).
Trials: 3 strategy H x 4 costs (incl. gross) x 30 seeds + 3 random controls
x 4 costs x 30 seeds, all reported, no peak picking.
Data: local 3y daily 2023-12-12..2026-12-11, unadjusted; isST missing last
3 days -> ineligible at entry (as 1534).
"""
import os, json
import numpy as np, pandas as pd

F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df = pd.read_csv(F, usecols=["date", "symbol", "open", "high", "low", "close", "volume", "isST", "turnover"])
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d: i for i, d in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
def mat(col):
    m = np.full((T, N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
O, H, L, C, V, TURN = mat("open"), mat("high"), mat("low"), mat("close"), mat("volume"), mat("turnover")
ISST = mat("isST")
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}")

main = np.array([s[2:5] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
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
turn_ok = np.isfinite(TURN)
turn20 = rsum(np.where(turn_ok, TURN, 0.0), 20)/np.maximum(rsum(turn_ok, 20), 1)
turn20[rsum(turn_ok, 20) < 15] = np.nan
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 60) & (Cf >= 3) & (ISST == 0) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0) & np.isfinite(turn20)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0) & (ISST == 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

COSTS = np.array([0.0, 0.0025, 0.005, 0.01])  # col0 = gross
S = 61; E = T-1
YEARS = (E-S+1)/252.0
print(f"ENTRY window {days[S]}..{days[E]} ({E-S+1} trading days, {YEARS:.4f} years at 252/yr) "
      f"gate_open_days={int(above[S:E].sum())}/{E-S}")
elig_cnt = elig[S-1:E].sum(1)
print(f"FUNNEL elig/day median={np.median(elig_cnt):.0f} mean={elig_cnt.mean():.1f}")
cand_days = base_mask[S-1:E-1].sum(1)
print(f"FUNNEL baseline cand_stockdays={int(cand_days.sum())} cand/day median={np.median(cand_days):.1f} "
      f"mean={cand_days.mean():.2f} zero_days={int((cand_days==0).sum())}/{len(cand_days)}")
# entry-day candidate funnel after gate + entry recheck (same for all H)
entry_cand = []
for t in range(S, E):
    if not above[t]: continue
    idx = np.where(base_mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): entry_cand.append(len(idx))
print(f"FUNNEL entry_days_with_cand={len(entry_cand)} entry_cand_stockdays={sum(entry_cand)} "
      f"cand/day median={np.median(entry_cand):.1f}")

def run(mask_, Hd, nsim=30, seed0=0):
    cands = [None]*T
    for t in range(S, E):
        if not above[t]: continue
        idx = np.where(mask_[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); curves = np.zeros((nsim, E-S+1, nc)); ntr = np.zeros(nsim)
    turn_sell = np.zeros(nsim); turn_buy = np.zeros(nsim)
    occ = np.zeros(nsim); holds = [[] for _ in range(nsim)]; forced = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(seed0+k)
        cap = np.full((8, nc), 1.0/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8; ntl = 0
        for t in range(S, E+1):
            def equity_gross():
                eq = cap[:, 0].sum()
                for j in range(8):
                    if hold[j] >= 0:
                        eq += cap[j, 0]*(P[t, hold[j]]/P[ent[j], hold[j]]-1)
                return eq
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == E):
                    r = P[t, i]/P[ent[j], i]-1
                    turn_sell[k] += cap[j, 0]*(1+r)/equity_gross()
                    cap[j] *= (1+r-COSTS); hold[j] = -1; ntl += 1
                    holds[k].append(t-ent[j])
                    if t == E and exd[j] > E: forced[k] += 1
            if t < E and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = {h for h in hold if h >= 0}
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        turn_buy[k] += cap[j, 0]/equity_gross()
                        hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            occ[k] += sum(1 for h in hold if h >= 0)/8
            eq = cap.sum(0).copy()
            for j in range(8):
                if hold[j] >= 0: eq += cap[j]*(P[t, hold[j]]/P[ent[j], hold[j]]-1)
            curves[k, t-S] = eq
        ntr[k] = ntl
    meta = dict(ntr=ntr, turn_sell=turn_sell, turn_buy=turn_buy,
                occ=occ/(E-S+1), holds=holds, forced=forced)
    return curves, meta

def summ(curves, meta):
    fin = curves[:, -1, :]; out = {}
    for ci, c in enumerate(COSTS):
        v = fin[:, ci]
        out[str(c)] = dict(med=round(float(np.median(v)), 4),
                           p10=round(float(np.percentile(v, 10)), 4),
                           p90=round(float(np.percentile(v, 90)), 4))
    gross = fin[:, 0]
    out["drag"] = {}
    for ci, c in enumerate(COSTS[1:], start=1):
        net = fin[:, ci]
        out["drag"][str(c)] = dict(
            drag_med_of_meds=round(float(np.median(gross)-np.median(net)), 4),
            drag_paired_med=round(float(np.median(gross-net)), 4),
            drag_pct_gross_med=round(float(np.median((gross-net)/gross)), 4),
            net_over_gross_med=round(float(np.median(net/gross)), 4),
            drag_annualised_med=round(float(np.median(1-(net/gross)**(1/YEARS))), 4))
    # weekly t / drawdown / segments at 0.5% (col 2) and gross (col 0)
    for tag, ci in (("05", 2), ("gross", 0)):
        mdds = [(curves[k, :, ci]/np.maximum.accumulate(curves[k, :, ci])-1).min()
                for k in range(curves.shape[0])]
        out[f"mdd_seedmed_{tag}"] = round(float(np.median(mdds)), 4)
        med_curve = np.median(curves[:, :, ci], axis=0)
        out[f"mdd_medcurve_{tag}"] = round(float((med_curve/np.maximum.accumulate(med_curve)-1).min()), 4)
        wk = pd.Series(med_curve, index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
        ew = pd.Series(lvl[S:E+1], index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
        d = (wk.pct_change()-ew.pct_change()).dropna()
        out[f"weekly_t_{tag}"] = round(float(d.mean()/(d.std(ddof=1)/np.sqrt(len(d)))), 3) \
            if len(d) > 2 and d.std(ddof=1) > 0 else None
        out[f"wk_excess_{tag}"] = round(float(d.mean()), 5)
    out["weeks"] = int(len(d))
    def ratio(d0, d1, ci=2):
        i0 = max(i for i, dd in enumerate(days) if dd <= d0)-S
        i1 = max(i for i, dd in enumerate(days) if dd <= d1)-S
        base = np.ones(curves.shape[0]) if i0 < 0 else curves[:, i0, ci]
        return round(float(np.median(curves[:, i1, ci]/base)), 4)
    out["seg_2024_2025_05"] = round(float(np.median(
        curves[:, max(i for i, dd in enumerate(days) if dd <= "2025-12-31")-S, 2])), 4)
    out["seg_2026_05"] = ratio("2025-12-31", days[E])
    out["year_2024_partial_05"] = round(float(np.median(
        curves[:, max(i for i, dd in enumerate(days) if dd <= "2024-12-31")-S, 2])), 4)
    out["year_05"] = {str(y): ratio(f"{y-1}-12-31", f"{y}-12-31") for y in (2025, 2026)}
    allholds = np.concatenate([np.array(h) for h in meta["holds"]]) if meta["holds"][0] else np.array([np.nan])
    out.update(
        ntr_med=float(np.median(meta["ntr"])), ntr_min=int(meta["ntr"].min()), ntr_max=int(meta["ntr"].max()),
        trades_per_year_med=round(float(np.median(meta["ntr"])/YEARS), 2),
        hold_actual_mean=round(float(np.mean(allholds)), 3),
        hold_actual_med=float(np.median(allholds)),
        forced_close_med=float(np.median(meta["forced"])),
        occupancy_med=round(float(np.median(meta["occ"])), 4),
        turnover_sell_annual_med=round(float(np.median(meta["turn_sell"])/YEARS), 4),
        turnover_buy_annual_med=round(float(np.median(meta["turn_buy"])/YEARS), 4),
        turnover_sell_total_med=round(float(np.median(meta["turn_sell"])), 4),
        turnover_mech_annual_med=round(float(np.median(meta["ntr"])/8/YEARS), 4))
    return out

ew_fin = float(lvl[E]/lvl[S-1]); ew_curve = lvl[S:E+1]/lvl[S-1]
ew_mdd = float((ew_curve/np.maximum.accumulate(ew_curve)-1).min())
print(f"CONTROL equal_weight fin={ew_fin:.4f} mdd={ew_mdd:.4f} window {days[S]}..{days[E]} (gross)")

cells = {}
for Hd, tag in ((5, "H5_weekly"), (10, "H10_baseline"), (20, "H20_monthly")):
    curves, meta = run(base_mask, Hd); s = summ(curves, meta); s["curves_fin"] = curves[:, -1, :]
    cells[tag] = s
    print(f"\nCELL {tag}: ntr_med={s['ntr_med']:.0f} ({s['ntr_min']}-{s['ntr_max']}) "
          f"trades/yr={s['trades_per_year_med']} hold_actual mean={s['hold_actual_mean']} med={s['hold_actual_med']} "
          f"forced_med={s['forced_close_med']:.0f} occupancy={s['occupancy_med']}")
    print(f"  TURNOVER annual one-way sell={s['turnover_sell_annual_med']} buy={s['turnover_buy_annual_med']} "
          f"mech(ntr/8/yr)={s['turnover_mech_annual_med']} total_sell={s['turnover_sell_total_med']} "
          f"(full-occupancy theory {252/Hd:.1f}/yr)")
    print(f"  FIN med gross/0.25/0.5/1% = {s['0.0']['med']}/{s['0.0025']['med']}/{s['0.005']['med']}/{s['0.01']['med']} "
          f"p10_05={s['0.005']['p10']} p90_05={s['0.005']['p90']} mdd05={s['mdd_seedmed_05']} "
          f"mdd_gross={s['mdd_seedmed_gross']} seg24-25={s['seg_2024_2025_05']} seg26={s['seg_2026_05']} "
          f"y24p={s['year_2024_partial_05']} y25={s['year_05']['2025']} y26={s['year_05']['2026']} "
          f"wk_t05={s['weekly_t_05']} wk_excess05={s['wk_excess_05']} wk_t_gross={s['weekly_t_gross']}")
    for c in ("0.0025", "0.005", "0.01"):
        dg = s["drag"][c]
        print(f"  DRAG cost={c}: gross-net med_of_meds={dg['drag_med_of_meds']} paired_med={dg['drag_paired_med']} "
              f"pct_gross_med={dg['drag_pct_gross_med']} net/gross_med={dg['net_over_gross_med']} "
              f"annualised_drag_med={dg['drag_annualised_med']}")

base = cells["H10_baseline"]
print(f"\nREPRO baseline H10 0.25/0.5/1% med={base['0.0025']['med']}/{base['0.005']['med']}/{base['0.01']['med']} "
      f"target 2.4993/2.2559/1.8370 (item1534/1535)")
diffs = {}
for tag in ("H5_weekly", "H20_monthly"):
    s = cells[tag]; diffs[tag] = {}
    for ci, c in enumerate(COSTS):
        d = s["curves_fin"][:, ci]-base["curves_fin"][:, ci]
        diffs[tag][str(c)] = dict(diff_med=round(float(np.median(d)), 4),
                                  ratio_med=round(float(np.median(s["curves_fin"][:, ci]/base["curves_fin"][:, ci])), 4),
                                  cell_gt_base_seeds=int((d > 0).sum()))
        print(f"DIFF {tag}-H10 cost={c}: diff_med={diffs[tag][str(c)]['diff_med']:+.4f} "
              f"ratio_med={diffs[tag][str(c)]['ratio_med']:.4f} cell>base seeds={diffs[tag][str(c)]['cell_gt_base_seeds']}/30")
    print(f"DIFF {tag}-H10 turnover_sell_annual {s['turnover_sell_annual_med']} vs {base['turnover_sell_annual_med']} "
          f"ratio={s['turnover_sell_annual_med']/base['turnover_sell_annual_med']:.4f}; "
          f"drag05 paired {s['drag']['0.005']['drag_paired_med']} vs {base['drag']['0.005']['drag_paired_med']}; "
          f"mdd05 {s['mdd_seedmed_05']} vs {base['mdd_seedmed_05']}; wk_t05 {s['weekly_t_05']} vs {base['weekly_t_05']}")

randoms = {}
for Hd, tag in ((5, "H5_weekly"), (10, "H10_baseline"), (20, "H20_monthly")):
    curves, meta = run(elig.copy(), Hd); s = summ(curves, meta)
    randoms[tag] = {k: v for k, v in s.items() if k != "curves_fin"}
    print(f"CONTROL random_elig_{tag} ntr_med={s['ntr_med']:.0f} turnover_sell_annual={s['turnover_sell_annual_med']} "
          f"occupancy={s['occupancy_med']} fin_med gross/0.25/0.5/1% = "
          f"{s['0.0']['med']}/{s['0.0025']['med']}/{s['0.005']['med']}/{s['0.01']['med']} "
          f"p10_05={s['0.005']['p10']} mdd05={s['mdd_seedmed_05']} wk_t05={s['weekly_t_05']} "
          f"drag05_paired={s['drag']['0.005']['drag_paired_med']}")

out_cells = {tag: {k: v for k, v in s.items() if k != "curves_fin"} for tag, s in cells.items()}
print("\nJSON " + json.dumps({"ew_fin": round(ew_fin, 4), "ew_mdd": round(ew_mdd, 4),
      "years": round(YEARS, 4), "cells": out_cells, "diffs_vs_H10": diffs,
      "random": randoms}, ensure_ascii=False))
print("TRIALS strategy 3 H (5/10/20) x 4 costs (0/0.25/0.5/1%) x 30 seeds + random control 3 H x 4 x 30; "
      "base rule prior ~15000 sets (item62/1525); no other parameter scanned, no peak adoption")
