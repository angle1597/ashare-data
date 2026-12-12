#!/usr/bin/env python3
"""1403 cold-pool v2 weekly paper-tracking ledger (paper only, no orders).
Engine reused verbatim from ~/workspace/helper981/run.py Panel/run_cold:
cold_A maskA=elig&(pr>0.6)&(po<=0.2)&(pa<=0.2), gate above[t-1] (main-board
EW level > MA20), 8 slots, hold10, lag1: candidates from maskA[t-1], buy at
close t (not sealed limit-up, traded), exit close t+10 (defer sealed
limit-down/no-trade), cost deducted roundtrip at exit. Panel helper942 ext
2021-01-04..2026-12-11 (12-09..11 isST placeholder unverified), 30 seeds,
costs 0.25/0.5/1%. Ledger: historical weeks as paper weeks (true paper starts
2026-12-14, not yet begun). Weekly snapshot = maskA set at last trading day
of ISO week; added/removed vs prior week snapshot; weekly return = cold
basket eq factor that week (median 30 seeds, 0.5% main). 0 new params."""
import math, os, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np, pandas as pd
from run import Panel, run_cold, mdd, stats, weekly_log

p = Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
          os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
days, syms = p.days, p.syms
a, b = p.di["2021-01-04"], p.di["2026-12-11"]
dates = days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
ew_rets = ew[1:] / ew[:-1] - 1
print(f"ITEM1403 WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} PANEL {days[0]}..{days[-1]} T={p.T} N={p.N} main={int(p.main.sum())}")
print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ew_rets[ret_yrs<=2023]):.4f} "
      f"seg24-26={np.prod(1+ew_rets[ret_yrs>=2024]):.4f} "
      + " ".join(f"yr{y}={np.prod(1+ew_rets[ret_yrs==y]):.4f}" for y in range(2021, 2027)))

def tstat(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) < 2 or v.std(ddof=1) == 0: return len(v), float('nan'), float('nan')
    return len(v), float(v.mean()), float(v.mean() / (v.std(ddof=1) / math.sqrt(len(v))))

# funnel
elig_n = p.elig[a:b+1].sum(1); mask_n = p.maskA[a:b+1].sum(1)
gate = p.above[a-1:b]  # above[t-1] for entry day t in a..b
print(f"FUNNEL1403 elig_per_day_med={np.median(elig_n):.0f} min={elig_n.min()} max={elig_n.max()} "
      f"maskA_per_day_med={np.median(mask_n):.0f} min={mask_n.min()} max={mask_n.max()} "
      f"gate_open_days={int(gate.sum())}/{len(gate)} gate_closed={int((~gate).sum())}")

def summarize(tag, eqs, ntrs=None):
    eqs = np.array(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
    seg = [float(np.median([np.prod(1+rets[k, m]) for k in range(len(eqs))]))
           for m in (ret_yrs <= 2023, ret_yrs >= 2024)]
    yrs = [float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in range(2021, 2027)]
    ts, te = [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates); ts.append(tstat(lw.values)[2])
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        te.append(tstat((df.iloc[:, 0] - df.iloc[:, 1]).values)[2])
    roll = []
    for y0 in range(2021, 2026):
        m = (ret_yrs >= y0) & (ret_yrs <= y0 + 1)
        roll.append(float(np.median([np.prod(1+rets[k, m]) for k in range(len(eqs))])))
    print(f"{tag} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
          f"seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} "
          + " ".join(f"yr{y}={yrs[y-2021]:.4f}" for y in range(2021, 2027))
          + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} nweeks={len(ew_w)}"
          + (f" ntr_med={np.median(ntrs):.0f}" if ntrs is not None else "")
          + " roll2y=" + "/".join(f"{v:.4f}" for v in roll) + " (2021-22..2025-26 pseudo-OOS)")
    return eqs

eqs_by_cost = {}
for cost in (0.0025, 0.005, 0.01):
    eqs, ntrs, alltr = [], [], []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, cost, sd); eqs.append(eq); ntrs.append(len(tr)); alltr.append(tr)
    eqs_by_cost[cost] = (np.array(eqs), alltr)
    summarize(f"COLD1403 cost={cost:.3%}", eqs, ntrs)
# control: random eligible (same gate/slots/hold), 0.5%
eqs_r, ntrs_r = [], []
for sd in range(30):
    eq, tr = run_cold(p, a, b, 0.005, sd, rand=True); eqs_r.append(eq); ntrs_r.append(len(tr))
summarize("CTRL1403 random_elig cost=0.500%", eqs_r, ntrs_r)
# trade layer 0.5%
trs = [tr for seed_tr in eqs_by_cost[0.005][1] for tr in seed_tr]
net = np.array([r - 0.005 for _, _, _, r, _ in trs])
print(f"TRADE1403 cost=0.500% n_all_seeds={len(trs)} ntr_med={len(trs)/30:.0f} net_mean={net.mean():.4f} "
      f"net_median={np.median(net):.4f} winrate={(net>0).mean():.4f}")

# ---- weekly ledger ----
eqs05 = eqs_by_cost[0.005][0]
# week key per date index in [a,b]; snapshot at last trading day of ISO week
wk_of = [pd.Timestamp(d).strftime("%G-W%V") for d in dates]
weeks = []
for k, w in enumerate(wk_of):
    if not weeks or weeks[-1][0] != w: weeks.append([w, k, k])
    else: weeks[-1][2] = k
rows = []; prev_set = None
for w, k0, k1 in weeks:
    t_snap = a + k1
    cur = set(np.where(p.maskA[t_snap])[0].tolist())
    added = len(cur - prev_set) if prev_set is not None else len(cur)
    removed = len(prev_set - cur) if prev_set is not None else 0
    # weekly factor: eq at k1 vs eq just before week (k0-1), first week vs eq[0] base 1.0 at k=0... use eq[k1]/eq[k0-1] if k0>0 else eq[k1]/1.0
    base = eqs05[:, k0-1] if k0 > 0 else np.ones(30)
    fac = eqs05[:, k1] / base
    ew_fac = ew[k1] / (ew[k0-1] if k0 > 0 else 1.0)
    gate_days = int(p.above[a+k0-1:a+k1].sum()) if k1 >= k0 else 0
    ntr_wk = float(np.median([sum(1 for en, *_ in eqs_by_cost[0.005][1][sd] if a+k0 <= en <= a+k1) for sd in range(30)]))
    rows.append(dict(week=w, end=dates[k1], pool=len(cur), added=added, removed=removed,
                     gate_days=gate_days, ndays=k1-k0+1, fac_med=float(np.median(fac)),
                     fac_p10=float(np.percentile(fac, 10)), fac_p90=float(np.percentile(fac, 90)),
                     ew_fac=float(ew_fac), cum_med=float(np.median(eqs05[:, k1])), ntr_med=ntr_wk))
    prev_set = cur
led = pd.DataFrame(rows)
print(f"LEDGER1403 weeks={len(led)} {led.week.iloc[0]}..{led.week.iloc[-1]} pool_med={led.pool.median():.0f} "
      f"pool_min={led.pool.min()} pool_max={led.pool.max()} added_med={led.added.iloc[1:].median():.0f} "
      f"removed_med={led.removed.iloc[1:].median():.0f} churn_added_share_med={(led.added.iloc[1:]/led.pool.iloc[1:]).median():.4f} "
      f"weeks_gate_all_closed={int((led.gate_days==0).sum())} weeks_fac_med_gt1={int((led.fac_med>1).sum())}/{len(led)} "
      f"fac_med_median={led.fac_med.median():.4f} fac_med_mean={led.fac_med.mean():.4f} worst_week={led.loc[led.fac_med.idxmin(),'week']}={led.fac_med.min():.4f} "
      f"best_week={led.loc[led.fac_med.idxmax(),'week']}={led.fac_med.max():.4f}")
for y in range(2021, 2027):
    g = led[led.end.str[:4] == str(y)]
    print(f"LEDGERYR1403 {y} weeks={len(g)} pool_med={g.pool.median():.0f} added_med={g.added.median():.0f} "
          f"removed_med={g.removed.median():.0f} gate_closed_weeks={int((g.gate_days==0).sum())} "
          f"fac_gt1_weeks={int((g.fac_med>1).sum())}/{len(g)} cum_end_med={g.cum_med.iloc[-1]:.4f}")
print("LEDGER1403_TABLE week end pool added removed gate_days/ndays fac_med fac_p10 fac_p90 ew_fac cum_med ntr_med")
for _, r in led.iterrows():
    print(f"WK1403 {r.week} {r.end} pool={r.pool} added={r.added} removed={r.removed} "
          f"gate={r.gate_days}/{r.ndays} fac_med={r.fac_med:.4f} fac_p10={r.fac_p10:.4f} fac_p90={r.fac_p90:.4f} "
          f"ew_fac={r.ew_fac:.4f} cum_med={r.cum_med:.4f} ntr_med={r.ntr_med:.0f}")
# latest snapshot detail (for paper start 2026-12-14)
t_last = b
cur = np.where(p.maskA[t_last])[0]
print(f"LATEST1403 snapshot_date={days[t_last]} pool={len(cur)} gate_above_prev={bool(p.above[t_last-1])} "
      f"syms={' '.join(syms[i][-6:] for i in cur[:60])}{' ...' if len(cur)>60 else ''}")
print("NOTE1403 true paper ledger starts 2026-12-14 (not yet begun); above is historical weeks replayed as paper weeks; "
      "snapshot=maskA at week last trading day, added/removed vs prior week snapshot (first week added=pool); "
      "weekly fac includes open-position MTM + exit costs that week, median 30 seeds 0.5%; "
      "2026-12-09..11 isST placeholder unverified; delisted final-crash/dividend/slippage beyond fixed cost unverified; "
      "pseudo-OOS (rule selected knowing 2021-2026, hist ~15000 param sets). Trials: 0 new params selected. Paper only, no orders.")
print("DONE1403")
