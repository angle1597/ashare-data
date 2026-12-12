#!/usr/bin/env python3
"""1339 eps two-leg (1216 sole paper line) 2026 daily ledger. Paper only.

Frozen rule (1314/1327/1137 caliber, 0 new params):
 eps-cold = maskA & PIT epsTTM>0 (fin cache_fin_bs.parquet, pubDate<=signal
 day t-1 via as-of on panel days), 8 slots hold10 lag1 close, gate above[t-1];
 panic LD>=50 (nDN[t-1]>=50), 3 slots hold10, entry t close;
 sleeves 1/2 each, monthly rebalance prior close, drift, cost tau*c
 (combine_k 1134/1137 via 1327, verbatim).
Two 2026 calibers: (i) fresh-start 2026 first trading day..2026-12-11,
legs re-run from empty; (ii) full-period 2021-01-04..2026-12-11 continuous
run sliced to 2026 (carryover holdings/weights kept, curve normalised to
1.0 at last 2025 trading day). 30 paired seeds (eps-cold seed s + panic
deterministic), costs 0.25/0.5/1%, main 0.5%.
Anchor: full eps two-leg 0.5% terminal median ~= 2.1780 (1137/1216).
2026 segment is pseudo-OOS (rule selected on full sample); true paper
tracking starts 2026-12-12. Ledger occupancy = end-of-day held slots,
interval [entry, exit) from trade lists (1327 convention), median across
seeds for eps-cold, deterministic for panic.
Offline: local panel npz + fin parquet only. pyarrow from /tmp/pylibs if
present (17.0.0; bundled numpy excluded there by construction)."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_panic, mdd, weekly_log = (
    h.Panel, h.run_cold, h.run_panic, h.mdd, h.weekly_log)
HERE = os.path.dirname(os.path.abspath(__file__))

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

def combine_k(leg_rets, dates, rebal_cost):
    """1327 combine_k verbatim (k=2)."""
    R = leg_rets.T; k = R.shape[1]
    months = [d[:7] for d in dates]
    w = np.full(k, 1.0/k); val = 1.0; eq = [1.0]; turns = []
    for t in range(len(R)):
        if months[t+1] != months[t]:
            target = np.full(k, 1.0/k)
            turn = float(np.abs(target - w).sum() / 2); turns.append(turn); w = target
            val *= (1 - turn * rebal_cost)
        r = float(w @ R[t]); val *= (1 + r); eq.append(val)
        w = w * (1 + R[t]) / (1 + r)
    return np.array(eq), turns

def run_combo(p, a, b, cost):
    dates = p.days[a:b+1]
    cold_eqs, cold_trs = [], []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, cost, sd)
        cold_eqs.append(eq); cold_trs.append(tr)
    panic_eq, panic_tr, panic_days = run_panic(p, a, b, cost, 0)
    cold_eqs = np.array(cold_eqs); combo_eqs, turns_all = [], []
    for sd in range(30):
        lr = np.array([cold_eqs[sd][1:]/cold_eqs[sd][:-1]-1,
                       panic_eq[1:]/panic_eq[:-1]-1])
        eq, turns = combine_k(lr, dates, cost)
        combo_eqs.append(eq); turns_all += turns
    return dict(dates=dates, cold_eqs=cold_eqs, cold_trs=cold_trs,
                panic_eq=panic_eq, panic_tr=panic_tr, panic_days=panic_days,
                combo_eqs=np.array(combo_eqs), turns=turns_all)

def occ_series(trades, a, ndays):
    occ = np.zeros(ndays)
    for (en, ex, i, r, cap) in trades:
        lo, hi = max(en, a), min(ex, a + ndays)
        if hi > lo: occ[lo-a:hi-a] += 1
    return occ

def weekly_t(eq, dates, ew_w):
    lw = weekly_log(eq, dates)
    t_self = lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw)))
    df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
    d = (df.iloc[:, 0] - df.iloc[:, 1]).values
    t_vs = d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))
    return float(t_self), float(t_vs), len(lw)

def curve_stats(tag, eqs, dates, ew_w):
    eqs = np.atleast_2d(np.asarray(eqs, float))
    tm, t10, t90 = q(eqs[:, -1]); dm, d10, d90 = q([mdd(e) for e in eqs])
    ts = [weekly_t(eqs[k], dates, ew_w) for k in range(len(eqs))]
    print(f"CURVE1339 {tag} nseeds={len(eqs)} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
          f"weekly_t_self_med={np.median([x[0] for x in ts]):.2f} "
          f"vsEW_t_med={np.median([x[1] for x in ts]):.2f} nweeks={ts[0][2]}")
    return tm

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser(
        '~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1339 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    a26 = next(i for i in range(a, b+1) if p.days[i] >= "2026-01-01")
    dates, dates26 = p.days[a:b+1], p.days[a26:b+1]
    print(f"WINDOW1339 full={dates[0]}..{dates[-1]} ndays={b-a+1} "
          f"fresh2026={dates26[0]}..{dates26[-1]} ndays26={b-a26+1} "
          f"slice_base_day={p.days[a26-1]} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())}")
    print("CONV1339 epscold=maskA&PIT_epsTTM>0(pubDate<=signal_t-1) 8slot hold10 "
          "lag1close gate_above[t-1]; panic nDN[t-1]>=50 3slot hold10 entry_t_close; "
          "sleeves 1/2 monthly rebalance prior close drift tau*c (combine_k 1327); "
          "30 paired seeds panic deterministic; costs 0.25/0.5/1% main 0.5%; "
          "fresh2026=legs rerun empty from 2026 first trading day; "
          "slice2026=full continuous run cut at 2026, normalised 1.0 at slice_base_day; "
          "occupancy=[entry,exit) end-of-day slots; trials=0 new params; "
          "2026 pseudo-OOS, true paper from 2026-12-12; "
          "2026-12-09..11 isST placeholder/amount NaN unverified")

    # ---- PIT epsTTM as-of panel days (1257 lineage) ----
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1339 rows={len(fin)} codes={fin['code'].nunique()} "
          f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} "
          f"epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    mask_orig = p.maskA.copy()
    mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b+1)
    print(f"EPS1339 fin_codes_matched={matched}/{fin['code'].nunique()} "
          f"maskA_cells={int(mask_orig[sl].sum())} eps_pos_cells={int(mask_eps[sl].sum())} "
          f"kept={mask_eps[sl].sum()/mask_orig[sl].sum():.4f} "
          f"eps_cand_days2026_signal={int((mask_eps[a26-1:b].sum(1)>0).sum())}/{b-a26+1}")
    p.maskA = mask_eps

    ew_full = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew26 = np.concatenate([[1.0], np.cumprod(1 + p.mret[a26:b+1])])  # base a26-1
    ew_w_full = weekly_log(ew_full, dates)
    ew_w_fresh = weekly_log(ew26[1:], dates26)
    ew_w_slice = weekly_log(ew26, [p.days[a26-1]] + dates26)
    print(f"EW1339 full_term={ew_full[-1]:.4f} full_mdd={mdd(ew_full):.4f} "
          f"yr2026_factor={ew26[-1]:.4f} yr2026_mdd={mdd(ew26):.4f}")

    store = {}
    for cost in (0.0025, 0.005, 0.01):
        full = run_combo(p, a, b, cost)
        fresh = run_combo(p, a26, b, cost)
        store[cost] = (full, fresh)
        i26 = a26 - a  # index of first 2026 day in full eq; base i26-1
        slice_eqs = full['combo_eqs'][:, i26-1:] / full['combo_eqs'][:, i26-1:i26]
        slice_cold = full['cold_eqs'][:, i26-1:] / full['cold_eqs'][:, i26-1:i26]
        slice_panic = full['panic_eq'][i26-1:] / full['panic_eq'][i26-1]
        slice_dates = [p.days[a26-1]] + dates26
        print(f"LEG1339 cost={cost:.3%} full_epscold_ntr_med="
              f"{np.median([len(t) for t in full['cold_trs']]):.1f} "
              f"full_panic_ntr={len(full['panic_tr'])} "
              f"full_rebal_turn_mean={np.mean(full['turns']):.4f} "
              f"fresh_epscold_ntr_med={np.median([len(t) for t in fresh['cold_trs']]):.1f} "
              f"fresh_panic_ntr={len(fresh['panic_tr'])} "
              f"fresh_panic_entry_days={len({t[0] for t in fresh['panic_tr']})} "
              f"fresh_rebal_turn_mean={np.mean(fresh['turns']):.4f} "
              f"slice_epscold_entries2026_med="
              f"{np.median([sum(1 for t in tr if t[0]>=a26) for tr in full['cold_trs']]):.1f} "
              f"slice_panic_entries2026={sum(1 for t in full['panic_tr'] if t[0]>=a26)}")
        curve_stats(f"full_epscold cost={cost:.3%}", full['cold_eqs'], dates, ew_w_full)
        curve_stats(f"full_panic cost={cost:.3%}", full['panic_eq'][None, :], dates, ew_w_full)
        curve_stats(f"full_combo cost={cost:.3%}", full['combo_eqs'], dates, ew_w_full)
        curve_stats(f"fresh2026_epscold cost={cost:.3%}", fresh['cold_eqs'], dates26, ew_w_fresh)
        curve_stats(f"fresh2026_panic cost={cost:.3%}", fresh['panic_eq'][None, :], dates26, ew_w_fresh)
        curve_stats(f"fresh2026_combo cost={cost:.3%}", fresh['combo_eqs'], dates26, ew_w_fresh)
        curve_stats(f"slice2026_epscold cost={cost:.3%}", slice_cold, slice_dates, ew_w_slice)
        curve_stats(f"slice2026_panic cost={cost:.3%}", slice_panic[None, :], slice_dates, ew_w_slice)
        curve_stats(f"slice2026_combo cost={cost:.3%}", slice_eqs, slice_dates, ew_w_slice)
        # full segments / yearly (combo, median of per-seed factors)
        rets = full['combo_eqs'][:, 1:] / full['combo_eqs'][:, :-1] - 1
        ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
        seg = [float(np.median([np.prod(1 + rets[k, m]) for k in range(30)]))
               for m in (ret_yrs <= 2023, ret_yrs >= 2024)]
        yrs = [float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(30)]))
               for y in range(2021, 2027)]
        print(f"SEG1339 cost={cost:.3%} combo seg21-23_med={seg[0]:.4f} seg24-26_med={seg[1]:.4f} "
              + " ".join(f"yr{y}={v:.4f}" for y, v in zip(range(2021, 2027), yrs)))

    full05, fresh05 = store[0.005]
    tm = float(np.median(full05['combo_eqs'][:, -1]))
    print(f"ANCHOR1339 full_combo05_term_med={tm:.4f} expected1137_1216=2.1780 "
          f"diff={tm-2.1780:+.4f} epscold05_term_med="
          f"{np.median(full05['cold_eqs'][:,-1]):.4f} panic05_term={full05['panic_eq'][-1]:.4f}")
    assert abs(tm - 2.1780) < 5e-5, tm

    # ---- 2026 ledger (0.5%) ----
    i26 = a26 - a; nd26 = b - a26 + 1
    slice_combo = full05['combo_eqs'][:, i26-1:] / full05['combo_eqs'][:, i26-1:i26]
    cold_occ_fresh = np.array([occ_series(tr, a26, nd26) for tr in fresh05['cold_trs']])
    panic_occ_fresh = occ_series(fresh05['panic_tr'], a26, nd26)
    cold_occ_slice = np.array([occ_series(tr, a26, nd26) for tr in full05['cold_trs']])
    panic_occ_slice = occ_series(full05['panic_tr'], a26, nd26)
    rows = []
    for j, t in enumerate(range(a26, b+1)):
        rows.append(dict(
            date=p.days[t],
            gate_above_t_1=bool(p.above[t-1]),
            eps_candidates_t_1=int(mask_eps[t-1].sum()),
            nDN_t=int(p.nDN[t]),
            panic_trigger_t=bool(p.nDN[t] >= 50),
            panic_entry_signal_t=bool(p.nDN[t-1] >= 50),
            epscold_occ_fresh_med=float(np.median(cold_occ_fresh[:, j])),
            panic_occ_fresh=float(panic_occ_fresh[j]),
            epscold_occ_slice_med=float(np.median(cold_occ_slice[:, j])),
            panic_occ_slice=float(panic_occ_slice[j]),
            combo_nav_fresh_med=float(np.median(fresh05['combo_eqs'][:, j])),
            combo_nav_fresh_p10=float(np.percentile(fresh05['combo_eqs'][:, j], 10)),
            combo_nav_fresh_p90=float(np.percentile(fresh05['combo_eqs'][:, j], 90)),
            combo_nav_slice_med=float(np.median(slice_combo[:, j+1])),
            combo_nav_slice_p10=float(np.percentile(slice_combo[:, j+1], 10)),
            combo_nav_slice_p90=float(np.percentile(slice_combo[:, j+1], 90)),
            epscold_nav_fresh_med=float(np.median(fresh05['cold_eqs'][:, j])),
            panic_nav_fresh=float(fresh05['panic_eq'][j]),
            ew_nav_2026=float(ew26[j+1]),
        ))
    led = pd.DataFrame(rows)
    led.to_csv(os.path.join(HERE, 'ledger.csv'), index=False, float_format='%.6f')
    trig26 = int(led['panic_trigger_t'].sum()); sig26 = int(led['panic_entry_signal_t'].sum())
    print(f"LEDGER1339 rows={len(led)} {led['date'].iloc[0]}..{led['date'].iloc[-1]} "
          f"gate_open_days={int(led['gate_above_t_1'].sum())} "
          f"eps_cand_total={int(led['eps_candidates_t_1'].sum())} "
          f"eps_cand_mean={led['eps_candidates_t_1'].mean():.2f} "
          f"panic_trigger_days2026={trig26} panic_entry_signal_days2026={sig26} "
          f"epscold_occ_fresh_mean_med={np.median(cold_occ_fresh.mean(1)):.4f} "
          f"panic_occ_fresh_mean={panic_occ_fresh.mean():.4f} "
          f"panic_occ_fresh_empty_share={(panic_occ_fresh==0).mean():.4f} "
          f"epscold_occ_slice_mean_med={np.median(cold_occ_slice.mean(1)):.4f} "
          f"panic_occ_slice_mean={panic_occ_slice.mean():.4f} "
          f"combo_fresh_final_med={led['combo_nav_fresh_med'].iloc[-1]:.4f} "
          f"combo_slice_final_med={led['combo_nav_slice_med'].iloc[-1]:.4f}")
    # monthly factors of median curves (fresh / slice)
    for tag, col in (('fresh', 'combo_nav_fresh_med'), ('slice', 'combo_nav_slice_med')):
        mf = []
        prev = 1.0
        for m, g in led.groupby(led['date'].str[:7]):
            mf.append(f"{m}:{g[col].iloc[-1]/prev:.4f}"); prev = g[col].iloc[-1]
        print(f"MONTH1339 {tag}_median_curve " + " ".join(mf))
    print("NOTE1339 2026 is pseudo-OOS replay (eps filter + legs + 1/2 weights selected "
          "knowing 2021-2026 outcomes, hist ~15000 param sets predecessor count unverified); "
          "true paper tracking from 2026-12-12 freeze; fresh vs slice differ by carryover "
          "holdings/sleeve weights and rng path, neither is live; occupancy slot approx, "
          "MTM weights/lot rounding/slippage beyond fixed cost unverified; fin pubDate "
          "same-day timing and restatements unverified; delisted final-crash/dividend "
          "adjustment unverified; 2026-12-09..11 placeholder unverified; combo holds up "
          "to 11 names, conflicts single-stock decision, research only. Paper only, no orders.")
    print("TRIALS1339 trials=0 new parameters, 0 search; descriptive ledger of frozen line")
    print("DONE1339")

if __name__ == "__main__":
    main()
