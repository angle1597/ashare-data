#!/usr/bin/env python3
"""1214 earnings pubDate lookahead check: is PIT epsTTM/liqaShare strictly
latest pubDate<=signal day t-1 in epscold (1132/1203/1210)?
Audit only, trials=1, zero parameter search. Paper only, no orders.
(1) Anchor: epscold frozen (maskA & PIT epsTTM>0, 8 slots hold10 lag1 close,
gate t-1), 30 seeds, costs 0.25/0.5/1%, panel 942 ext to 2026-12-11
(12-09..11 isST placeholder False, amt NaN, unverified), window
2021-01-04..2026-12-11; anchors asserted 2.3912/1.9868/1.3652.
(2) Exhaustive recomputation with an independent bisect implementation over
every maskA / epscold candidate cell: used-row pubDate vs signal day,
violations pubDate>signal day, same-day boundary share, age distribution,
next-pubDate timing vs entry day, duplicate (code,pubDate) row-order risk
(annual+Q1 same day: does the picked last row carry max statDate? eps sign
disagreement inside the group?), statDate>pubDate anomalies, pubDate weekday.
(3) Random sample: seed 1214, 100 distinct stocks drawn from epscold
candidate cells (signal day in window, entry=signal+1<=2026-12-11), one
random candidate cell per stock, listed row by row. External announcement
dates are NOT verifiable offline: every row marked unverified externally;
only internal consistency (parquet pubDate vs usable day) is checked.
(4) Predeclared sensitivity reruns (same engine/seeds/costs): strict
pubDate<signal day; extra lag pubDate<=prior trading day; and a VOID
lookahead diagnostic pubDate<=entry day (quantifies leakage magnitude only,
not a candidate). Requires pyarrow 14.0.2 in /tmp/pylibs. Offline."""
import os, sys, hashlib, warnings, importlib.util, bisect
from datetime import date
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def q3(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))
def d(s): return date.fromisoformat(s)

def pit_rows(fin, p, cutoff):
    """Row-pointer PIT: for each panel day s, index into fin (sorted) of the
    latest row with pubDate<=cutoff[s] per sym; -1 if none. cutoff is a list
    of date strings len T (may contain '' meaning nothing usable)."""
    out = np.full((p.T, p.N), -1, dtype=np.int64)
    sym_idx = {s: i for i, s in enumerate(p.syms)}
    matched = 0
    for code, g in fin.groupby('code', sort=False):
        sym = code.replace('.', '')
        if sym not in sym_idx:
            continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, np.array(cutoff), side='right') - 1
        rows = g.index.values
        out[:, sym_idx[sym]] = np.where(k >= 0, rows[np.maximum(k, 0)], -1)
    return out, matched

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1214 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1214 {dates[0]}..{dates[-1]} ndays={b-a+1} nret={b-a} "
          f"panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1214 signal day s=t-1 (entry t close, lag1); usable iff latest "
          "pubDate<=days[s] (1210 pit_panel searchsorted side=right-1); sample seed=1214 "
          "100 distinct stocks from epscold candidate cells s in window entry<=b, "
          "one random cell/stock; external announcement date unverified offline; trials=1 audit")

    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'statDate', 'epsTTM', 'liqaShare'])
    fin['orig_order'] = np.arange(len(fin))
    for c in ('epsTTM', 'liqaShare'):
        fin[c] = pd.to_numeric(fin[c], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str); fin['statDate'] = fin['statDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'], kind='stable').reset_index(drop=True)
    print(f"FIN1214 rows={len(fin)} codes={fin['code'].nunique()} "
          f"pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} statDate={fin['statDate'].min()}..{fin['statDate'].max()} "
          f"epsTTM_nan={int(fin['epsTTM'].isna().sum())} liqaShare_nan={int(fin['liqaShare'].isna().sum())} "
          f"liqaShare_le0={int((fin['liqaShare']<=0).sum())}")

    # fin-level sanity: statDate vs pubDate, weekday, duplicate groups
    lag = np.array([(d(x)-d(y)).days for x, y in zip(fin['pubDate'], fin['statDate'])])
    wd = np.array([d(x).weekday() for x in fin['pubDate']])
    print(f"SANITY1214 stat_to_pub_lag_days med={np.median(lag):.0f} p10={np.percentile(lag,10):.0f} "
          f"p90={np.percentile(lag,90):.0f} min={lag.min()} max={lag.max()} pub_before_stat={int((lag<0).sum())} "
          f"pub_weekday_mon_fri={int((wd<5).sum())} sat={int((wd==5).sum())} sun={int((wd==6).sum())}")
    dup = fin.groupby(['code', 'pubDate'])
    sizes = dup.size()
    multi = sizes[sizes > 1]
    last_is_maxstat = 0; sign_disagree = 0; eps_diff = 0; liqa_diff = 0
    for _, g in dup:
        if len(g) < 2:
            continue
        if g.iloc[-1]['statDate'] == g['statDate'].max():
            last_is_maxstat += 1
        sgn = np.sign(g['epsTTM'].fillna(0).values)
        if (sgn > 0).any() and (sgn <= 0).any():
            sign_disagree += 1
        if g['epsTTM'].nunique(dropna=True) > 1:
            eps_diff += 1
        if g['liqaShare'].nunique(dropna=True) > 1:
            liqa_diff += 1
    print(f"DUP1214 dup_groups={len(multi)} dup_rows={int(multi.sum())} max_group={int(multi.max())} "
          f"last_row_is_max_statDate_groups={last_is_maxstat}/{len(multi)} "
          f"eps_sign_disagree_groups={sign_disagree} eps_value_diff_groups={eps_diff} liqa_diff_groups={liqa_diff} "
          f"(sort code,pubDate stable: picked row=last in parquet order within group)")

    # PIT row pointers, frozen convention + variants
    cutoff_frozen = list(p.days)
    rows_frozen, matched = pit_rows(fin, p, cutoff_frozen)
    eps_vals = fin['epsTTM'].values; liqa_vals = fin['liqaShare'].values
    pub_vals = fin['pubDate'].values; stat_vals = fin['statDate'].values
    eps = np.where(rows_frozen >= 0, eps_vals[np.maximum(rows_frozen, 0)], np.nan)
    liqa = np.where(rows_frozen >= 0, liqa_vals[np.maximum(rows_frozen, 0)], np.nan)
    print(f"PIT1214 fin_codes_matched={matched} of {fin['code'].nunique()}")
    mask_orig = p.maskA.copy()
    mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1)
    print(f"POOL1214 maskA_cells={int(mask_orig[sl].sum())} eps_pos_cells={int(mask_eps[sl].sum())} "
          f"kept={mask_eps[sl].sum()/mask_orig[sl].sum():.4f} signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())} "
          f"(1210: 8450/5287/0.6257/1143)")

    # independent per-code bisect structures
    by_code = {}
    for code, g in fin.groupby('code', sort=False):
        by_code[code.replace('.', '')] = (list(g['pubDate'].values), g.index.values)

    def audit_cells(mask, label):
        """Cells s in [a,b-1] (entry s+1<=b). Independent bisect recomputation."""
        ss, ii = np.where(mask[a:b])  # s=a+ss, entry<=b
        ss = ss + a
        viol = 0; mismatch = 0; ages = []; same_day = 0; next_le_entry = 0
        next_eq_entry = 0; dup_used = 0; dup_sign_risk = 0; no_row = 0; eps_nan = 0
        dup_keys = set(map(tuple, multi.index.tolist()))
        for s, i in zip(ss, ii):
            sym = p.syms[i]
            pubs, ridx = by_code.get(sym, ([], np.array([], dtype=int)))
            k = bisect.bisect_right(pubs, p.days[s]) - 1
            expect_row = int(ridx[k]) if k >= 0 else -1
            used_row = int(rows_frozen[s, i])
            if expect_row != used_row:
                mismatch += 1
            if used_row < 0:
                no_row += 1
                continue
            if pub_vals[used_row] > p.days[s]:
                viol += 1
            age = (d(p.days[s]) - d(pub_vals[used_row])).days
            ages.append(age)
            if age == 0:
                same_day += 1
            if not np.isfinite(eps_vals[used_row]):
                eps_nan += 1
            code = fin.at[used_row, 'code']
            if (code, pub_vals[used_row]) in dup_keys:
                dup_used += 1
                g = fin[(fin['code'] == code) & (fin['pubDate'] == pub_vals[used_row])]
                sgn = np.sign(g['epsTTM'].fillna(0).values)
                if (sgn > 0).any() and (sgn <= 0).any():
                    dup_sign_risk += 1
            if k + 1 < len(pubs):
                nxt = pubs[k + 1]
                if nxt <= p.days[s + 1]:
                    next_le_entry += 1
                if nxt == p.days[s + 1]:
                    next_eq_entry += 1
        ages = np.array(ages)
        print(f"AUDIT1214 {label} cells={len(ss)} violations_pub_gt_signal={viol} "
              f"bisect_mismatch={mismatch} no_row={no_row} eps_nan_used={eps_nan} "
              f"same_day_pub_eq_signal={same_day} ({same_day/max(len(ss),1):.4f}) "
              f"age_days med={np.median(ages):.0f} p10={np.percentile(ages,10):.0f} p90={np.percentile(ages,90):.0f} max={ages.max()} "
              f"next_pub_le_entry_day_excluded={next_le_entry} next_pub_eq_entry_day={next_eq_entry} "
              f"dup_group_used={dup_used} dup_sign_disagree_used={dup_sign_risk}")
        return ss, ii, viol

    audit_cells(mask_orig, "maskA")
    ss_c, ii_c, viol_c = audit_cells(mask_eps, "epscold_candidates")
    # also 1210-convention cells incl s=b (never entered) for pool reconciliation
    print(f"AUDIT1214 epscold_cells_1210conv_incl_last_day={int(mask_eps[sl].sum())} "
          f"executable_signal_cells={len(ss_c)} last_day_cells={int(mask_eps[b].sum())}")

    # ---- random sample 100 distinct stocks ----
    rng = np.random.default_rng(1214)
    cand_syms = sorted(set(ii_c.tolist()))
    pick_syms = rng.choice(cand_syms, size=100, replace=False)
    print(f"SAMPLE1214 candidate_distinct_stocks={len(cand_syms)} sampled=100 seed=1214 "
          f"cols: n sym signal_t-1 entry_t used_pubDate statDate epsTTM liqaShare age_days next_pubDate verdict external")
    s_viol = 0; s_same = 0
    for n, i in enumerate(sorted(pick_syms.tolist(), key=lambda j: p.syms[j]), 1):
        cells = ss_c[ii_c == i]
        s = int(cells[rng.integers(len(cells))])
        r = int(rows_frozen[s, i])
        pubs, ridx = by_code[p.syms[i]]
        k = bisect.bisect_right(pubs, p.days[s]) - 1
        assert int(ridx[k]) == r
        nxt = pubs[k + 1] if k + 1 < len(pubs) else '-'
        age = (d(p.days[s]) - d(pub_vals[r])).days
        verdict = 'PASS' if pub_vals[r] <= p.days[s] else 'VIOLATION'
        if verdict != 'PASS':
            s_viol += 1
        if age == 0:
            s_same += 1
        print(f"SAMPLE1214 {n:3d} {p.syms[i]} signal={p.days[s]} entry={p.days[s+1]} "
              f"pub={pub_vals[r]} stat={stat_vals[r]} epsTTM={eps_vals[r]:.4f} "
              f"liqaShare={liqa_vals[r]:.0f} age={age}d next_pub={nxt} {verdict} external_unverified")
    print(f"SAMPLE1214 violations={s_viol}/100 same_day_boundary={s_same}/100")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1214 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")

    def run_variant(label, mask, exp=None):
        store = {}
        for cost in eng.COSTS:
            p.maskA = mask
            eqs, ntrs = [], []
            for sd in range(30):
                eq, tr = eng.run_cold(p, a, b, cost, sd)
                eqs.append(eq); ntrs.append(len(tr))
            eqs = np.array(eqs); store[cost] = eqs
            tm, t10, t90 = q3(eqs[:, -1])
            if exp is not None:
                assert abs(tm - exp[cost]) < 5e-5, (label, cost, tm)
            print(f"VAR1214 {label} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={med([eng.mdd(e) for e in eqs]):.4f} ntr_med={np.median(ntrs):.1f} "
                  f"pool_cells={int(mask[sl].sum())} seeds_ge2={int((eqs[:,-1]>=2).sum())}/30")
        eng.summarize(f"{label} cost=0.500%", store[0.005], dates, ret_yrs, ew_w)
        return store

    exp_eps = {0.0025: 2.3912, 0.005: 1.9868, 0.01: 1.3652}
    frozen = run_variant("epscold-frozen", mask_eps, exp=exp_eps)
    print("ANCHOR1214 epscold 0.25/0.5/1% = 2.3912/1.9868/1.3652 match 4dp")

    # strict: pubDate < signal day  (cutoff = day before signal, calendar)
    from datetime import timedelta
    cutoff_strict = [(d(x) - timedelta(days=1)).isoformat() for x in p.days]
    rows_strict, _ = pit_rows(fin, p, cutoff_strict)
    eps_strict = np.where(rows_strict >= 0, eps_vals[np.maximum(rows_strict, 0)], np.nan)
    mask_strict = mask_orig & np.isfinite(eps_strict) & (eps_strict > 0)
    print(f"POOL1214 strict_pub_lt_signal cells={int(mask_strict[sl].sum())} "
          f"diff_vs_frozen={int((mask_strict[sl] != mask_eps[sl]).sum())}")
    def diff_cells(label, mask_v, rows_v):
        ss, ii = np.where(mask_v[sl] != mask_eps[sl]); ss = ss + a
        for s, i in zip(ss, ii):
            rf, rv = int(rows_frozen[s, i]), int(rows_v[s, i])
            print(f"DIFF1214 {label} sym={p.syms[i]} signal={p.days[s]} frozen_in={int(mask_eps[s,i])} "
                  f"frozen_pub={pub_vals[rf] if rf>=0 else '-'} frozen_eps={eps_vals[rf]:.4f} "
                  f"variant_pub={pub_vals[rv] if rv>=0 else '-'} variant_eps={eps_vals[rv]:.4f}")
    diff_cells("strict", mask_strict, rows_strict)
    run_variant("epscold-strict-lt-signal", mask_strict)

    # extra lag: pubDate <= prior trading day
    cutoff_lag = [''] + list(p.days[:-1])
    rows_lag, _ = pit_rows(fin, p, cutoff_lag)
    eps_lag = np.where(rows_lag >= 0, eps_vals[np.maximum(rows_lag, 0)], np.nan)
    mask_lag = mask_orig & np.isfinite(eps_lag) & (eps_lag > 0)
    print(f"POOL1214 lag_pub_le_prev_trading_day cells={int(mask_lag[sl].sum())} "
          f"diff_vs_frozen={int((mask_lag[sl] != mask_eps[sl]).sum())}")
    diff_cells("lag1trading", mask_lag, rows_lag)
    run_variant("epscold-lag1trading", mask_lag)

    # VOID lookahead diagnostic: pubDate <= entry day (signal+1)
    cutoff_la = list(p.days[1:]) + [p.days[-1]]
    rows_la, _ = pit_rows(fin, p, cutoff_la)
    eps_la = np.where(rows_la >= 0, eps_vals[np.maximum(rows_la, 0)], np.nan)
    mask_la = mask_orig & np.isfinite(eps_la) & (eps_la > 0)
    print(f"POOL1214 VOID_lookahead_pub_le_entry cells={int(mask_la[sl].sum())} "
          f"diff_vs_frozen={int((mask_la[sl] != mask_eps[sl]).sum())}")
    diff_cells("VOIDlookahead", mask_la, rows_la)
    run_variant("VOID-lookahead-entryday", mask_la)

    p.maskA = mask_orig
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)
    eqs = []
    for sd in range(30):
        eq, _ = eng.run_cold(p, a, b, 0.005, sd, rand=True)
        eqs.append(eq)
    req = np.array(eqs)
    tm, t10, t90 = q3(req[:, -1])
    print(f"RAND1214 rand-cold-elig cost=0.500% term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
          f"mdd_med={med([eng.mdd(e) for e in req]):.4f}")
    eng.summarize("rand-cold cost=0.500%", req, dates, ret_yrs, ew_w)

    print("TRIALS1214 trials=1; audit + 3 predeclared timing sensitivities (strict/extra-lag/"
          "VOID lookahead diagnostic), 0 parameter search, no rule change; eps filter frozen "
          "1132, engine 981, panel 942 ext; hist ~15000 param sets selection bias not removed")
    print("NOTE1214 internal consistency only: parquet pubDate taken as announcement date, "
          "external announcement date/time-of-day unverified offline (same-day pubDate==signal "
          "day: intraday timing unverified, but entry is next-day close so an evening "
          "announcement on signal day is still usable before entry; strict variant bounds this); "
          "restatements/corrections after pubDate unverified (parquet is latest snapshot, "
          "epsTTM/liqaShare values may have been revised after first publication - unverified); "
          "duplicate (code,pubDate) picked row = last in parquet order after stable sort, "
          "statDate ordering checked, vendor row-order guarantee unverified; "
          "2026-12-09..11 isST placeholder False/amount NaN unverified (942); delisted "
          "final-crash completeness unverified; dividend adjustment unverified; slippage "
          "beyond fixed cost unverified; legs selected knowing 2021-2026 in-sample/pseudo-OOS, "
          "true OOS unverified; 2021 from 01-04, 2026 to 12-11 incomplete. Paper only, no orders.")
    print("DONE1214")

if __name__ == "__main__":
    main()
