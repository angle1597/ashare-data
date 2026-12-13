#!/usr/bin/env python3
"""HELPER_TODO 1590: one-price-down exit-day bookkeeping audit, full sample.
Question (1585 follow-up): in the baseline engine (verbatim 1585/1580/1575),
how many ACTUAL exit days are one-price down (O=H=L=C and engine return<0),
and what is the terminal-value difference if such exits are deferred vs not?
Audit only: no rule adopted, no new selection parameters.
Variants, all same 30 seeds:
  BASE  = verbatim engine: exit at entry+10 close, defer only if not traded
          or dnS (R<=-9.5% and close at low); force at panel end E.
  DEFER = full engine rerun, exit additionally blocked on one-price-down
          days (slot stays occupied, later picks/RNG may change); force at E.
  FIXED = bookkeeping only: BASE picks/entries/slots frozen; each BASE trade
          whose actual exit is one-price-down is repriced at the first later
          traded day that is neither one-price-down nor dnS (else E).
          Overlap with later same-slot entries is ignored by construction.
One-price-down != proven unfillable: no order-book/queue data, UNVERIFIED.
Trials: 1 base config x 2 exit bookkeepings (+1 fixed repricing) x 3 costs
x 30 seeds, all reported; base rule from ~15,000 prior sets.
"""
import os
from collections import Counter
import numpy as np, pandas as pd

F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df = pd.read_csv(F, usecols=["date", "symbol", "open", "high", "low", "close",
                             "volume", "amount", "prev_close", "isST", "turnover"])
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d: i for i, d in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
def mat(col):
    m = np.full((T, N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
O, H, L, C, V, AMTV, PC, TURN, ISST = (mat(c) for c in
    ("open", "high", "low", "close", "volume", "amount", "prev_close", "turnover", "isST"))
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
# --- 1590 definition ---
one_down = traded & (O == H) & (H == L) & (L == C) & (R < 0)
one_down_present = np.isfinite(C) & (O == H) & (H == L) & (L == C) & (R < 0)
print(f"ONE_DOWN panel stockdays traded={int(one_down.sum())} present_incl_untraded={int(one_down_present.sum())} "
      f"of_traded={int(traded.sum())} share={one_down.sum()/traded.sum():.6f} "
      f"one_down_and_dnS={int((one_down & dnS).sum())} one_down_not_dnS={int((one_down & ~dnS).sum())} "
      f"one_down_isST1={int((one_down & (ISST == 1)).sum())} one_down_isST0={int((one_down & (ISST == 0)).sum())}", flush=True)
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
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o + 0.5) / len(idx)
    return P_
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0) & (ISST == 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
codes = np.array([s[-6:] for s in syms])
S, E = 61, T - 1
sub = base_mask[S-1:E-1]
print(f"SIGNAL window {days[S-1]}..{days[E-2]} ({E-S} days) ENTRY {days[S]}..{days[E]} gate_open={int(above[S:E].sum())}/{E-S}", flush=True)
print(f"CHECK cand_sd={int(sub.sum())} cand_distinct={int(sub.any(0).sum())} [1585/1580: 4928/630]", flush=True)
# candidate nominal-exit funnel (signal+11), descriptive
ts, js = np.where(sub); ts = ts + (S - 1); txs_all = ts + 11
valid = txs_all <= E; n_beyond = int((~valid).sum()); ts, js, txs = ts[valid], js[valid], txs_all[valid]
od_nom = one_down[txs, js]
print(f"CAND_NOMINAL_EXIT n={len(ts)} nominal_beyond_panel_excluded={n_beyond} one_down={int(od_nom.sum())} ({od_nom.mean():.4f}) "
      f"one_down_not_dnS={int((od_nom & ~dnS[txs, js]).sum())} one_down_dnS={int((od_nom & dnS[txs, js]).sum())} "
      f"one_down_isST1={int((od_nom & (ISST[txs, js] == 1)).sum())} dnS={int(dnS[txs, js].sum())} "
      f"not_traded={int((~traded[txs, js]).sum())}", flush=True)

COSTS = np.array([0.0025, 0.005, 0.01]); Hd = 10
cands = [None] * T
for t in range(S, E):
    if not above[t]:
        continue
    idx = np.where(base_mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx):
        cands[t] = idx

def run(defer_one_down, nsim=30, seed0=0):
    nc = len(COSTS); curves = np.zeros((nsim, E-S+1, nc)); all_trades = []
    slot_final = np.zeros((nsim, 8, nc)); open_end = np.zeros(nsim, int)
    for k in range(nsim):
        rng = np.random.default_rng(seed0 + k)
        cap = np.full((8, nc), 1.0/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8
        trades = []
        for t in range(S, E+1):
            for j in range(8):
                i = hold[j]
                blocked = dnS[t, i] or (defer_one_down and one_down[t, i]) if i >= 0 else False
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not blocked) or t == E):
                    r = P[t, i] / P[ent[j], i] - 1; cap[j] *= (1 + r - COSTS)
                    trades.append(dict(seed=k, slot=j, i=int(i), code=codes[i], entry=ent[j],
                                       nominal=exd[j], exit=t, r=float(r),
                                       exit_one_down=bool(one_down[t, i]),
                                       nom_one_down=bool(one_down[min(exd[j], E), i]),
                                       exit_isST=float(ISST[t, i]) if np.isfinite(ISST[t, i]) else np.nan,
                                       exit_R=float(R[t, i]), forced_end=bool(t == E and exd[j] > E)))
                    hold[j] = -1
            if t < E and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = {h for h in hold if h >= 0}
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
            eq = cap.sum(0).copy()
            for j in range(8):
                if hold[j] >= 0:
                    eq += cap[j] * (P[t, hold[j]] / P[ent[j], hold[j]] - 1)
            curves[k, t-S] = eq
        all_trades.append(trades)
        for j in range(8):
            slot_final[k, j] = cap[j] * (P[E, hold[j]] / P[ent[j], hold[j]]) if hold[j] >= 0 else cap[j]
        open_end[k] = sum(h >= 0 for h in hold)
        assert abs(slot_final[k].sum(0)[1] - curves[k, -1, 1]) < 1e-9
    return curves, all_trades, slot_final, open_end

def summ(curves, label):
    fin = curves[:, -1, :]; out = {}
    for ci, c in enumerate(COSTS):
        v = fin[:, ci]
        out[c] = (float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90)))
    med_curve = np.median(curves[:, :, 1], axis=0)
    mdds = [(curves[k, :, 1] / np.maximum.accumulate(curves[k, :, 1]) - 1).min() for k in range(30)]
    def ratio(d0, d1):
        i0 = max(i for i, d in enumerate(days) if d <= d0) - S
        i1 = max(i for i, d in enumerate(days) if d <= d1) - S
        base = np.ones(30) if i0 < 0 else curves[:, i0, 1]
        return float(np.median(curves[:, i1, 1] / base))
    wk = pd.Series(med_curve, index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    ew_s = pd.Series(lvl[S:E+1], index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    d = (wk.pct_change() - ew_s.pct_change()).dropna()
    wt = float(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    print(f"{label} fin_med/p10/p90 0.25%={out[0.0025][0]:.4f}/{out[0.0025][1]:.4f}/{out[0.0025][2]:.4f} "
          f"0.5%={out[0.005][0]:.4f}/{out[0.005][1]:.4f}/{out[0.005][2]:.4f} "
          f"1%={out[0.01][0]:.4f}/{out[0.01][1]:.4f}/{out[0.01][2]:.4f} mdd05_seedmed={np.median(mdds):.4f} "
          f"seg24-25={np.median(curves[:, max(i for i,dd in enumerate(days) if dd<='2025-12-31')-S,1]):.4f} "
          f"seg26={ratio('2025-12-31', days[E]):.4f} y2024p={np.median(curves[:, max(i for i,dd in enumerate(days) if dd<='2024-12-31')-S,1]):.4f} "
          f"y2025={ratio('2024-12-31','2025-12-31'):.4f} y2026={ratio('2025-12-31','2026-12-31'):.4f} "
          f"wk_t_vs_ew={wt:.3f} weeks={len(d)} wk_excess={d.mean():.5f}", flush=True)
    return out

ew_fin = float(lvl[E] / lvl[S-1]); ew_curve = lvl[S:E+1] / lvl[S-1]
print(f"CONTROL equal_weight fin={ew_fin:.4f} mdd={(ew_curve/np.maximum.accumulate(ew_curve)-1).min():.4f} (gross)", flush=True)
elig_cnt = elig[S-1:E].sum(1); cand_days = sub.sum(1)
print(f"FUNNEL elig/day median={np.median(elig_cnt):.0f} cand/day median={np.median(cand_days):.1f} "
      f"mean={cand_days.mean():.2f} zero_days={int((cand_days==0).sum())}/{len(cand_days)}", flush=True)

cur_b, tr_b, slot_b, open_b = run(False); cur_d, tr_d, slot_d, open_d = run(True)
print(f"OPEN_AT_END base med={np.median(open_b):.0f} range={open_b.min()}-{open_b.max()} defer med={np.median(open_d):.0f} range={open_d.min()}-{open_d.max()} (entered last 10d, marked, not in trade count)", flush=True)
for label, tr in (("BASE", tr_b), ("DEFER", tr_d)):
    ntr = np.array([len(x) for x in tr], float)
    od = np.array([sum(t['exit_one_down'] for t in x) for x in tr], float)
    nom = np.array([sum(t['nom_one_down'] for t in x) for x in tr], float)
    late = np.array([sum(t['exit'] > t['nominal'] for t in x) for x in tr], float)
    late_days = [t['exit'] - t['nominal'] for x in tr for t in x if t['exit'] > t['nominal']]
    print(f"{label} ntr_med={np.median(ntr):.0f} ({int(ntr.min())}-{int(ntr.max())}) total_trades_30seeds={int(ntr.sum())} "
          f"exit_one_down_per_seed med={np.median(od):.1f} mean={od.mean():.2f} range={int(od.min())}-{int(od.max())} "
          f"total={int(od.sum())} share_of_trades={od.sum()/ntr.sum():.4f} seeds_with_any={int((od>0).sum())}/30 "
          f"nominal_one_down_per_seed med={np.median(nom):.1f} total={int(nom.sum())} "
          f"exit_after_nominal_per_seed med={np.median(late):.1f} total={int(late.sum())} "
          f"late_days_med={np.median(late_days) if late_days else float('nan'):.1f} late_days_max={max(late_days) if late_days else 0}", flush=True)

# BASE affected-trade detail (distinct across seeds)
aff = [t for x in tr_b for t in x if t['exit_one_down']]
cnt = Counter((t['code'], days[t['entry']], days[t['exit']]) for t in aff)
print(f"BASE_AFFECTED total_seed_trades={len(aff)} distinct_code_entry_exit={len(cnt)} "
      f"exit_isST1={sum(t['exit_isST']==1 for t in aff)} exit_isST0={sum(t['exit_isST']==0 for t in aff)} "
      f"exit_R_le_-0.095={sum(t['exit_R']<=-0.095 for t in aff)} "
      f"exit_R_(-0.095,-0.04]={sum(-0.095<t['exit_R']<=-0.04 for t in aff)} "
      f"exit_R_(-0.04,0)={sum(-0.04<t['exit_R']<0 for t in aff)} "
      f"exit_after_nominal={sum(t['exit']>t['nominal'] for t in aff)} forced_end={sum(t['forced_end'] for t in aff)}", flush=True)
seen = {}
for t in aff:
    seen.setdefault((t['code'], days[t['entry']], days[t['exit']]), t)
for key in sorted(seen, key=lambda k: k[2]):
    t = seen[key]; i, x = t['i'], t['exit']
    # first later clean day
    nxt = next((u for u in range(x+1, E+1) if traded[u, i] and not one_down[u, i] and not dnS[u, i]), E)
    print(f"AFFECTED code={t['code']} entry={days[t['entry']]} nominal={days[min(t['nominal'],E)]} exit={days[x]} "
          f"seeds={cnt[key]} exit_close={C[x,i]:.3f} exit_R={t['exit_R']:.4f} isST={t['exit_isST']:.0f} "
          f"vol={V[x,i]:.0f} turn={TURN[x,i] if np.isfinite(TURN[x,i]) else float('nan'):.4f} trade_r={t['r']:.4f} "
          f"next_clean={days[nxt]} next_close={C[nxt,i] if np.isfinite(C[nxt,i]) else float('nan'):.3f} "
          f"r_if_next_clean={P[nxt,i]/P[t['entry'],i]-1:.4f} defer_panel_days={nxt-x}", flush=True)

nom_tr = [t for x in tr_b for t in x if t['nom_one_down']]
print(f"BASE_NOMINAL_ONE_DOWN total={len(nom_tr)} nominal_dnS={sum(bool(dnS[min(t['nominal'],E), t['i']]) for t in nom_tr)} "
      f"nominal_not_dnS={sum(not dnS[min(t['nominal'],E), t['i']] for t in nom_tr)} "
      f"of_these_actual_exit_one_down={sum(t['exit_one_down'] for t in nom_tr)} "
      f"actual_exit_after_nominal={sum(t['exit']>t['nominal'] for t in nom_tr)}", flush=True)
for t in aff:
    i = t['i']
    for u in range(t['nominal'], min(t['exit']+8, E+1)):
        if np.isfinite(C[u, i]):
            print(f"AFFECTED_PATH {days[u]} code={t['code']} O={O[u,i]:.3f} H={H[u,i]:.3f} L={L[u,i]:.3f} C={C[u,i]:.3f} "
                  f"R={R[u,i]:.4f} isST={ISST[u,i]:.0f} vol={V[u,i]:.0f} turn={TURN[u,i] if np.isfinite(TURN[u,i]) else float('nan'):.4f} "
                  f"one_down={int(one_down[u,i])} dnS={int(dnS[u,i])} traded={int(traded[u,i])}")
        else:
            print(f"AFFECTED_PATH {days[u]} code={t['code']} present=0 (reason UNVERIFIED)")
sb = summ(cur_b, "BASE"); sd = summ(cur_d, "DEFER")
for ci, c in enumerate(COSTS):
    diff = cur_d[:, -1, ci] - cur_b[:, -1, ci]
    rel = cur_d[:, -1, ci] / cur_b[:, -1, ci] - 1
    print(f"PAIRED_DEFER_MINUS_BASE cost={c} med_diff={np.median(diff):.4f} mean_diff={diff.mean():.4f} "
          f"p10={np.percentile(diff,10):.4f} p90={np.percentile(diff,90):.4f} range={diff.min():.4f}..{diff.max():.4f} "
          f"med_rel={np.median(rel):.4f} seeds_defer_gt_base={int((diff>1e-9).sum())}/30 eq={int((abs(diff)<=1e-9).sum())} lt={int((diff<-1e-9).sum())} "
          f"med_of_meds_diff={sd[c][0]-sb[c][0]:.4f}", flush=True)

# FIXED repricing: scale affected slot's final marked equity by factor ratio
fixed_fin = np.zeros((30, 3)); n_repriced = []
for k in range(30):
    sf = slot_b[k].copy()
    for t in tr_b[k]:
        if t['exit_one_down'] and t['exit'] < E:
            i = t['i']
            nxt = next((u for u in range(t['exit']+1, E+1)
                        if traded[u, i] and not one_down[u, i] and not dnS[u, i]), E)
            r_new = P[nxt, i] / P[t['entry'], i] - 1
            sf[t['slot']] *= (1 + r_new - COSTS) / (1 + t['r'] - COSTS)
    fixed_fin[k] = sf.sum(0)
    n_repriced.append(sum(t['exit_one_down'] and t['exit'] < E for t in tr_b[k]))
print(f"FIXED repriced_per_seed med={np.median(n_repriced):.1f} total={sum(n_repriced)}", flush=True)
for ci, c in enumerate(COSTS):
    v = fixed_fin[:, ci]; diff = v - cur_b[:, -1, ci]
    print(f"FIXED cost={c} fin_med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f} "
          f"paired_med_diff_vs_base={np.median(diff):.4f} mean_diff={diff.mean():.4f} "
          f"range={diff.min():.4f}..{diff.max():.4f} seeds_gt={int((diff>1e-9).sum())}/30 eq={int((abs(diff)<=1e-9).sum())} lt={int((diff<-1e-9).sum())}", flush=True)
print("AUDIT_NOTE one-price-down is a daily-bar shape only; sealed-queue fillability, "
      "isST timing semantics, suspension/delisting status: UNVERIFIED; audit only, no rule adopted", flush=True)
print("TRIALS 1 base config x 2 exit bookkeepings (BASE/DEFER full rerun) + FIXED repricing x 3 costs x 30 seeds, "
      "all reported; no selection-parameter search; base rule from ~15,000 prior sets", flush=True)
