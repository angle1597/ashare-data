#!/usr/bin/env python3
"""HELPER_TODO 1585: 600421 holding-period isST-onset exit audit.
The one candidate (of 600421's 55, 1580) whose nominal exit (signal+11 panel
days) falls inside an isST segment: price/volume/isST in-segment
executability check. Audit only: no rule change, no new parameters/filter.
Candidate/engine calibres verbatim 1580/1575; baseline replicated only for
P2 table. isST announcement/effective timing, ST reason, suspension/
delisting status, true sealed-queue fillability: UNVERIFIED.
Trials: 1 config (baseline replication) x 3 costs x 30 seeds, all reported;
base rule from ~15,000 prior sets.
"""
import csv, json, os
import numpy as np, pandas as pd
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
IND_CSV = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv")
ROWS1560 = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv")
INTERVAL = 0.5
D1565 = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1217-1213/1565_task")
LOG = os.path.join(D1565, "fetch_log_1565.csv")
ROWS = os.path.join(D1565, "sw_rows_1565.csv")

df = pd.read_csv(F, usecols=["date", "symbol", "open", "high", "low", "close",
                             "volume", "amount", "prev_close", "isST", "turnover"])
print(f"COLUMNS {list(df.columns)} industry_column_present="
      f"{any(c in df.columns for c in ('industry','sector','sw'))}", flush=True)
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d: i for i, d in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
def mat(col):
    m = np.full((T, N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
O, H, L, C, V, AMTV, PC, TURN, ISST = (mat("open"), mat("high"), mat("low"), mat("close"),
                             mat("volume"), mat("amount"), mat("prev_close"), mat("turnover"), mat("isST"))
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}", flush=True)
main = np.array([s[2:5] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
turn_ok = np.isfinite(TURN)
turn20 = rsum(np.where(turn_ok, TURN, 0.0), 20) / np.maximum(rsum(turn_ok, 20), 1)
turn20[rsum(turn_ok, 20) < 15] = np.nan
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as swv
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:] = np.nanmax(swv(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 60) & (Cf >= 3) & (ISST == 0) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0) & np.isfinite(turn20)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0) & (ISST == 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# --- 1585 AUDIT ---
S, E = 61, T - 1
sub = base_mask[S-1:E-1]; sig_days = days[S-1:E-1]; tot_sd = int(sub.sum())
print(f"SIGNAL window {sig_days[0]}..{sig_days[-1]} ({len(sig_days)} days)", flush=True)
print(f"CHECK cand_sd={int(sub.sum())} cand_distinct={int(sub.any(0).sum())} [1580: 4928/630]", flush=True)
codes = np.array([s[-6:] for s in syms]); code2j = {codes[j]: j for j in range(N)}
present = np.isfinite(C)
j = code2j["600421"]
cand_idx = np.where(base_mask[S-1:E-1, j])[0] + (S-1)
ext_all = cand_idx + 11
inside = [int(t) for t in cand_idx if ISST[t+11, j] == 1]
print(f"TARGET600421 cand_sd={len(cand_idx)} cand {days[cand_idx.min()]}..{days[cand_idx.max()]} "
      f"nominal_exit_isST1={len(inside)}/{len(cand_idx)} signals={[days[t] for t in inside]} "
      f"exit_traded={int(traded[ext_all, j].sum())}/{len(cand_idx)}", flush=True)
assert len(inside) == 1, inside
t0 = inside[0]; te = t0 + 1; tx = t0 + 11  # signal, entry T+1, nominal exit entry+10
print(f"TRADE signal={days[t0]} entry_T+1={days[te]} nominal_exit_signal+11={days[tx]} "
      f"signal_close={C[t0,j]:.3f} entry_close={C[te,j]:.3f} exit_close={C[tx,j]:.3f} "
      f"hyp_gross_entry_to_exit={C[tx,j]/C[te,j]-1:.4f}", flush=True)
for cst in (0.0025, 0.005, 0.01):
    print(f"HYP_NET cost={cst} net={C[tx,j]/C[te,j]-1-cst:.4f} (engine bookkeeping 1+r-cost; hypothetical, see entry check)", flush=True)
# entry reachability under engine rules (verbatim): gate & elig & traded & not sealed LU
print(f"ENTRY_CHECK {days[te]} gate_above={bool(above[te])} elig={bool(elig[te,j])} traded={bool(traded[te,j])} "
      f"luS_sealed={bool(luS[te,j])} isST={ISST[te,j]:.0f} close={C[te,j]:.3f} price_ge3={bool(Cf[te,j]>=3)} "
      f"engine_reachable={bool(above[te] and elig[te,j] and traded[te,j] and not luS[te,j])}", flush=True)
# which elig sub-conditions fail at entry
print(f"ELIG_DETAIL entry main={bool(main[j])} traded={bool(traded[te,j])} nhist={int(nhist[te,j])} "
      f"close_ge3={bool(Cf[te,j]>=3)} isST0={bool(ISST[te,j]==0)} bad60={int(bad60[te,j])} "
      f"r20_fin={bool(np.isfinite(r20[te,j]))} off60_fin={bool(np.isfinite(off60[te,j]))} "
      f"amt20={amt20[te,j]:.4g} turn20_fin={bool(np.isfinite(turn20[te,j]))}", flush=True)
print(f"SIGNAL_CHECK {days[t0]} cand={bool(base_mask[t0,j])} elig={bool(elig[t0,j])} isST={ISST[t0,j]:.0f} "
      f"close={C[t0,j]:.3f} ret_vs_prevclose={R[t0,j]:.4f} luS_sealed={bool(luS[t0,j])} "
      f"r20p={r20p[t0,j]:.4f} amtp={amtp[t0,j]:.4f} offp={offp[t0,j]:.4f}", flush=True)
pool = np.where(base_mask[t0] & traded[te] & ~luS[te] & elig[te])[0] if above[te] else np.array([],dtype=int)
print(f"ENTRY_POOL gate_open={bool(above[te])} engine_candidate_pool_that_day={len(pool)} "
      f"600421_in_pool={bool(j in pool)}", flush=True)
# daily path signal..exit+3 panel days
print("PATH date present isST O H L C ret_engine prev_close_field volume amount turnover traded dnS10 luS one_price amt_over_closeXvol")
for t in range(t0, tx+4):
    if not present[t, j]:
        print(f"PATH {days[t]} present=0 isST=NA (no row; suspension/other UNVERIFIED)"); continue
    one = bool(O[t,j]==H[t,j]==L[t,j]==C[t,j])
    ratio = AMTV[t,j]/(C[t,j]*V[t,j]) if V[t,j]>0 else float('nan')
    print(f"PATH {days[t]} present=1 isST={ISST[t,j]:.0f} O={O[t,j]:.3f} H={H[t,j]:.3f} L={L[t,j]:.3f} C={C[t,j]:.3f} "
          f"ret={R[t,j]:.4f} prev_close={PC[t,j] if np.isfinite(PC[t,j]) else 'NA'} vol={V[t,j]:.0f} amt={AMTV[t,j]:.0f} "
          f"turn={TURN[t,j]:.4f} traded={int(traded[t,j])} dnS10={int(dnS[t,j])} luS={int(luS[t,j])} one_price={int(one)} amt/(C*vol)={ratio:.4f}")
hold = np.arange(te, tx+1)
seg_days = [int(t) for t in hold if ISST[t,j]==1]
print(f"HOLD entry..exit panel_days={len(hold)} present={int(present[hold,j].sum())} traded={int(traded[hold,j].sum())} "
      f"isST1_days={[days[t] for t in seg_days]} norow_days={[days[t] for t in hold if not present[t,j]]} "
      f"dnS10_days={int(dnS[hold,j].sum())} close_min={np.nanmin(C[hold,j]):.3f} close_max={np.nanmax(C[hold,j]):.3f}", flush=True)
for t in seg_days + [tx]:
    print(f"SEGDAY {days[t]} isST={ISST[t,j]:.0f} ret={R[t,j]:.4f} one_price={bool(O[t,j]==H[t,j]==L[t,j]==C[t,j])} "
          f"close_eq_low={bool(C[t,j]==L[t,j])} vol={V[t,j]:.0f} turn={TURN[t,j]:.4f} "
          f"vol_vs_entry={V[t,j]/V[te,j]:.4f} vol_vs_signal={V[t,j]/V[t0,j]:.4f} dnS10_engine={bool(dnS[t,j])} "
          f"engine_would_sell_at_nominal_exit={bool(traded[t,j] and not dnS[t,j]) if t==tx else 'NA'}", flush=True)
# first panel day after nominal exit that is traded & not one-price-down (descriptive only)
nxt = None
for t in range(tx+1, min(tx+15, T)):
    if traded[t,j] and not (O[t,j]==H[t,j]==L[t,j]==C[t,j] and R[t,j] < -0.04):
        nxt = t; break
print(f"AFTER_EXIT first_traded_not_oneprice_down={days[nxt] if nxt else 'NONE'} close={C[nxt,j]:.3f} "
      f"ret={R[nxt,j]:.4f} vol={V[nxt,j]:.0f} isST={ISST[nxt,j]:.0f} hyp_gross_entry_to_that={C[nxt,j]/C[te,j]-1:.4f} "
      f"(descriptive; no rule change)", flush=True)
print("AUDIT_NOTE isST announcement/effective timing, ST reason, no-row day reason, "
      "sealed-queue actual fillability, amount/volume unit consistency: UNVERIFIED; audit only, no rule change", flush=True)

COSTS = np.array([0.0025, 0.005, 0.01]); Hd = 10
print(f"ENTRY window {days[S]}..{days[E]} ({E-S+1} days) gate_open_days={int(above[S:E].sum())}/{E-S}",
      flush=True)
elig_cnt = elig[S-1:E].sum(1)
print(f"FUNNEL elig/day median={np.median(elig_cnt):.0f} mean={elig_cnt.mean():.1f}", flush=True)
cand_days = sub.sum(1)
print(f"FUNNEL baseline cand_stockdays={tot_sd} cand/day median={np.median(cand_days):.1f} "
      f"mean={cand_days.mean():.2f} zero_days={int((cand_days==0).sum())}/{len(cand_days)}",
      flush=True)

TRACK = {"target_entry_seeds": 0, "any600421_trades_per_seed": [], "target_exit_dates": []}
def run(mask_, nsim=30, seed0=0):
    cands = [None] * T
    for t in range(S, E):
        if not above[t]:
            continue
        idx = np.where(mask_[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx):
            cands[t] = idx
    nc = len(COSTS); curves = np.zeros((nsim, E-S+1, nc)); ntr = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(seed0 + k); n600 = 0
        cap = np.full((8, nc), 1.0/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8; ntl = 0
        for t in range(S, E+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == E):
                    r = P[t, i] / P[ent[j], i] - 1; cap[j] *= (1 + r - COSTS); hold[j] = -1; ntl += 1
                    if i == code2j["600421"] and ent[j] == te:
                        TRACK["target_exit_dates"].append(days[t])
            if t < E and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = {h for h in hold if h >= 0}
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
                        if int(i) == code2j["600421"]:
                            n600 += 1
                            if t == te: TRACK["target_entry_seeds"] += 1
            eq = cap.sum(0).copy()
            for j in range(8):
                if hold[j] >= 0:
                    eq += cap[j] * (P[t, hold[j]] / P[ent[j], hold[j]] - 1)
            curves[k, t-S] = eq
        ntr[k] = ntl; TRACK["any600421_trades_per_seed"].append(n600)
    return curves, ntr

def summ(curves):
    fin = curves[:, -1, :]; out = {}
    for ci, c in enumerate(COSTS):
        v = fin[:, ci]
        out[str(c)] = dict(med=round(float(np.median(v)), 4),
                           p10=round(float(np.percentile(v, 10)), 4),
                           p90=round(float(np.percentile(v, 90)), 4))
    med_curve = np.median(curves[:, :, 1], axis=0)
    mdds = [(curves[k, :, 1] / np.maximum.accumulate(curves[k, :, 1]) - 1).min()
            for k in range(curves.shape[0])]
    out["mdd_seedmed_05"] = round(float(np.median(mdds)), 4)
    def ratio(d0, d1):
        i0 = max(i for i, d in enumerate(days) if d <= d0) - S
        i1 = max(i for i, d in enumerate(days) if d <= d1) - S
        base = np.ones(curves.shape[0]) if i0 < 0 else curves[:, i0, 1]
        return round(float(np.median(curves[:, i1, 1] / base)), 4)
    out["seg_2024_2025_05"] = round(float(np.median(
        curves[:, max(i for i, d in enumerate(days) if d <= "2025-12-31") - S, 1])), 4)
    out["seg_2026_05"] = ratio("2025-12-31", days[E])
    out["year_2024_partial_05"] = round(float(np.median(
        curves[:, max(i for i, d in enumerate(days) if d <= "2024-12-31") - S, 1])), 4)
    out["year_05"] = {str(y): ratio(f"{y-1}-12-31", f"{y}-12-31") for y in (2025, 2026)}
    wk = pd.Series(med_curve, index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    ew = pd.Series(lvl[S:E+1], index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    d = (wk.pct_change() - ew.pct_change()).dropna()
    out["weekly_t_vs_ew"] = round(float(d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))), 3) \
        if len(d) > 2 and d.std(ddof=1) > 0 else None
    out["weeks"] = int(len(d)); out["wk_excess_mean"] = round(float(d.mean()), 5)
    return out

ew_fin = float(lvl[E] / lvl[S-1]); ew_curve = lvl[S:E+1] / lvl[S-1]
ew_mdd = float((ew_curve / np.maximum.accumulate(ew_curve) - 1).min())
print(f"CONTROL equal_weight fin={ew_fin:.4f} mdd={ew_mdd:.4f} window {days[S]}..{days[E]} (gross)",
      flush=True)

curves_b, ntr_b = run(base_mask); sb = summ(curves_b); fin_b = curves_b[:, -1, 1]
print(f"\nBASELINE ntr_med={np.median(ntr_b):.0f} ({int(ntr_b.min())}-{int(ntr_b.max())}) "
      f"fin_med 0.25/0.5/1% = {sb['0.0025']['med']}/{sb['0.005']['med']}/{sb['0.01']['med']} "
      f"p10_05={sb['0.005']['p10']} p90_05={sb['0.005']['p90']} "
      f"p10_025={sb['0.0025']['p10']} p90_025={sb['0.0025']['p90']} "
      f"p10_1={sb['0.01']['p10']} p90_1={sb['0.01']['p90']} mdd05={sb['mdd_seedmed_05']} "
      f"seg24-25={sb['seg_2024_2025_05']} seg26={sb['seg_2026_05']} "
      f"y2024p={sb['year_2024_partial_05']} y2025={sb['year_05']['2025']} y2026={sb['year_05']['2026']} "
      f"wk_t={sb['weekly_t_vs_ew']} weeks={sb['weeks']} wk_excess={sb['wk_excess_mean']} "
      f"(1535 baseline replication: 2.4993/2.2559/1.837)", flush=True)


print(f"\nSUMMARY1585 target_signal={days[t0]} entry={days[te]} exit={days[tx]} baseline05={sb['0.005']['med']} EW={ew_fin:.4f}",
      flush=True)
print(f"TRACK target_entry_picked_seeds={TRACK['target_entry_seeds']}/30 target_exit_dates={TRACK['target_exit_dates']} any600421_trades_per_seed_med={float(np.median(TRACK['any600421_trades_per_seed']))} range={min(TRACK['any600421_trades_per_seed'])}-{max(TRACK['any600421_trades_per_seed'])}", flush=True)
print("TRIALS configs=1 baseline-replication x 3 costs x 30 seeds; audit descriptive only, "
      "no rule change/filter/new params; isST timing semantics UNVERIFIED; "
      "base rule from ~15,000 prior sets", flush=True)
