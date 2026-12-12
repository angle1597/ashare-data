#!/usr/bin/env python3
"""1042 ST exclusion audit: PIT isST vs current-ST-label backfilled over full history.

Paper only, no orders, offline. Engine imported from ~/workspace/helper981/run.py
(Panel + run_cold, P1 frozen cold_A: 8 slots, hold10, lag1 close entry, gate t-1).
Panel: ~/workspace/helper942/{cache_full5,bs_aligned}_v3_ext.npz to 2026-12-11;
2026-12-09..11 isST is placeholder False / unverified (942 report), so the literal
panel-last-day label is 0 stocks and invalid. Current label declared here:
any isST in the 20 trading days ending 2026-12-08 (last verified isST day),
broadcast to every historical day (that backfill is exactly the lookahead /
survivorship-bias mechanism under audit; audit对照 only, NOT usable for picking).
Modification vs 981: only Panel.ISST is replaced by the broadcast current label
and Panel.build() rerun, which recomputes elig/maskA (incl. percentile ranks
inside the changed elig universe) and nDN; prices, P, traded/luS/dnS and the
gate `above` (from mret, which excludes no ST) are unchanged. run_cold itself
is imported verbatim, not copied. EW audit: daily equal-weight mean Rc over
main & traded & ~bad, with (a) no ST exclusion = 981 mret baseline anchor,
(b) PIT ~isST, (c) current-label exclusion. trials=1 audit configuration,
0 parameter search. Window 2021-01-04..2026-12-11, 30 paired seeds, costs
0.25%/0.5%/1% for cold; EW gross (no cost, as 981 baseline)."""
import os, sys, hashlib, importlib.util, warnings
warnings.filterwarnings('ignore')
import numpy as np

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def seg_factors(eqs, ret_yrs):
    eqs = np.atleast_2d(np.asarray(eqs, float))
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    out = {}
    for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024)):
        out[nm] = np.prod(1 + rets[:, m], axis=1)
    for y in range(2021, 2027):
        out[str(y)] = np.prod(1 + rets[:, ret_yrs == y], axis=1)
    return out

def main():
    ext = os.path.expanduser("~/workspace/helper942")
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST1042 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    pit = p.ISST.copy()
    last_verified = p.di["2026-12-08"]
    cur_vec = pit[last_verified - 19:last_verified + 1].any(axis=0)
    cur = np.broadcast_to(cur_vec, pit.shape).copy()
    print(f"WINDOW1042 {dates[0]}..{dates[-1]} ndays={b-a+1} N={p.N} main={int(p.main.sum())}")
    print(f"LABEL1042 pit_isST_lastday_placeholder={int(pit[-1].sum())} (2026-12-11, unverified, invalid as current label) "
          f"pit_isST_2026-12-08={int(pit[last_verified].sum())} "
          f"current_any20d_ending2026-12-08={int(cur_vec.sum())} "
          f"ever_pit_ST={int(pit.any(axis=0).sum())} never_pit_ST={int((~pit.any(axis=0)).sum())}")
    print("CONV1042 current=any isST in 20 trading days ending 2026-12-08 broadcast all history (lookahead by construction, audit only, not for picking); "
          "PIT=panel isST that day (12-09..11 placeholder False unverified); cold engine imported 981 verbatim, only ISST->broadcast + build() recomputes elig/maskA/ranks; "
          "gate above unchanged (mret excludes no ST); EW=mean Rc main&traded&~bad gross, three ST treatments; 30 paired seeds")

    # ---- funnel: stock-day / stock differences in window ----
    W = slice(a, b + 1)
    traded_w = p.traded[W] & p.main[None, :]
    cats = {
        "both_nonST": (~pit[W]) & (~cur[W]),
        "both_ST": pit[W] & cur[W],
        "A_pit_nonST_cur_ST_extra_excluded_by_current": (~pit[W]) & cur[W],
        "B_pit_ST_cur_nonST_included_by_current": pit[W] & (~cur[W]),
    }
    for nm, m in cats.items():
        print(f"FUNNEL1042 {nm} stockdays_all={int(m.sum())} stockdays_traded={int((m & traded_w).sum())} "
              f"stocks={int(m.any(axis=0).sum())} share_traded_stockdays={float((m & traded_w).sum()/traded_w.sum()):.4f}")
    print(f"FUNNEL1042 traded_stockdays_window={int(traded_w.sum())} all_stockdays_window={int(pit[W].size)} "
          f"pit_ST_stockdays_traded={int((pit[W] & traded_w).sum())} cur_ST_stockdays_traded={int((cur[W] & traded_w).sum())}")
    # per-year diff (traded)
    yrs = np.array([int(x[:4]) for x in dates])
    for y in range(2021, 2027):
        m = yrs == y
        print(f"YEARDIFF1042 {y} ndays={int(m.sum())} A_traded_stockdays={int((cats['A_pit_nonST_cur_ST_extra_excluded_by_current'][m] & traded_w[m]).sum())} "
              f"B_traded_stockdays={int((cats['B_pit_ST_cur_nonST_included_by_current'][m] & traded_w[m]).sum())} "
              f"pit_ST_traded={int((pit[W][m] & traded_w[m]).sum())} cur_ST_traded={int((cur[W][m] & traded_w[m]).sum())}")

    elig_pit, mask_pit = p.elig.copy(), p.maskA.copy()
    print(f"POOL1042 PIT elig_stockdays_window={int(elig_pit[W].sum())} elig_per_day_mean={float(elig_pit[W].sum()/len(dates)):.1f} "
          f"maskA_stockdays_window={int(mask_pit[W].sum())} maskA_per_day_mean={float(mask_pit[W].sum()/len(dates)):.2f} "
          f"maskA_days_nonempty={int((mask_pit[W].sum(axis=1)>0).sum())}/{len(dates)}")

    # ---- EW three treatments (before mutating ISST; mret is baseline) ----
    base_m = p.main[None, :] & p.traded & ~p.bad & (np.arange(p.T)[:, None] > 0)
    ew = {}
    for nm, excl in (("ew_noSTexcl_baseline", np.zeros_like(pit)),
                     ("ew_PIT", pit), ("ew_current", cur)):
        m = base_m & ~excl
        r = np.array([p.Rc[t, m[t]].mean() if m[t].any() else 0.0 for t in range(p.T)])
        eq = np.concatenate([[1.0], np.cumprod(1 + r[a + 1:b + 1])])
        ew[nm] = eq
        sf = seg_factors(eq, ret_yrs)
        print(f"EW1042 {nm} term={eq[-1]:.4f} mdd={eng.mdd(eq):.4f} seg21-23={sf['21-23'][0]:.4f} seg24-26={sf['24-26'][0]:.4f} "
              + " ".join(f"yr{y}={sf[str(y)][0]:.4f}" for y in range(2021, 2027))
              + f" mean_names_per_day_window={float(m[W].sum()/len(dates)):.1f}")
    print(f"EWDIFF1042 current_minus_PIT_term={ew['ew_current'][-1]-ew['ew_PIT'][-1]:+.4f} "
          f"ratio_current_over_PIT={ew['ew_current'][-1]/ew['ew_PIT'][-1]:.4f} "
          f"PIT_minus_noexcl={ew['ew_PIT'][-1]-ew['ew_noSTexcl_baseline'][-1]:+.4f} "
          f"current_minus_noexcl={ew['ew_current'][-1]-ew['ew_noSTexcl_baseline'][-1]:+.4f}")
    sf_p, sf_c = seg_factors(ew['ew_PIT'], ret_yrs), seg_factors(ew['ew_current'], ret_yrs)
    for k in ("21-23", "24-26"):
        print(f"EWSEGDIFF1042 {k} PIT={sf_p[k][0]:.4f} current={sf_c[k][0]:.4f} diff={sf_c[k][0]-sf_p[k][0]:+.4f} ratio={sf_c[k][0]/sf_p[k][0]:.4f}")
    assert abs(ew['ew_noSTexcl_baseline'][-1] - 1.3572) < 5e-5, ew['ew_noSTexcl_baseline'][-1]
    print(f"ASSERT1042 ew_baseline_noSTexcl={ew['ew_noSTexcl_baseline'][-1]:.4f} expected=1.3572 (981/1005 anchor)")

    # ---- cold PIT ----
    cold = {}
    for cost in eng.COSTS:
        eqs, trs = [], []
        for sd in range(30):
            eq, tr = eng.run_cold(p, a, b, cost, sd); eqs.append(eq); trs.append(tr)
        cold[("PIT", cost)] = (np.array(eqs), trs)
    tm = float(np.median(cold[("PIT", 0.005)][0][:, -1]))
    assert abs(tm - 1.9978) < 5e-5, tm
    print(f"ASSERT1042 cold_PIT_cost0.5_term_med={tm:.4f} expected=1.9978 (1005 P2 anchor)")

    # ---- mutate to current label, rebuild elig/maskA ----
    p.ISST = cur.copy(); p.build()
    elig_cur, mask_cur = p.elig.copy(), p.maskA.copy()
    print(f"POOL1042 current elig_stockdays_window={int(elig_cur[W].sum())} elig_per_day_mean={float(elig_cur[W].sum()/len(dates)):.1f} "
          f"maskA_stockdays_window={int(mask_cur[W].sum())} maskA_per_day_mean={float(mask_cur[W].sum()/len(dates)):.2f} "
          f"maskA_days_nonempty={int((mask_cur[W].sum(axis=1)>0).sum())}/{len(dates)}")
    print(f"POOLDIFF1042 elig_PIT_only_stockdays={int((elig_pit[W] & ~elig_cur[W]).sum())} elig_current_only_stockdays={int((elig_cur[W] & ~elig_pit[W]).sum())} "
          f"maskA_PIT_only_stockdays={int((mask_pit[W] & ~mask_cur[W]).sum())} maskA_current_only_stockdays={int((mask_cur[W] & ~mask_pit[W]).sum())} "
          f"maskA_both_stockdays={int((mask_pit[W] & mask_cur[W]).sum())} "
          f"note=current_only_maskA_arises_from_B_inclusion_plus_percentile_rank_shifts")
    for cost in eng.COSTS:
        eqs, trs = [], []
        for sd in range(30):
            eq, tr = eng.run_cold(p, a, b, cost, sd); eqs.append(eq); trs.append(tr)
        cold[("current", cost)] = (np.array(eqs), trs)

    for cost in eng.COSTS:
        row = {}
        for lab in ("PIT", "current"):
            eqs, trs = cold[(lab, cost)]; sf = seg_factors(eqs, ret_yrs)
            t_med, t10, t90 = eng.stats(eqs[:, -1])
            row[lab] = eqs
            print(f"COLD1042 {lab} cost={cost:.3%} term_med={t_med:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={eng.stats([eng.mdd(e) for e in eqs])[0]:.4f} "
                  f"seg21-23_med={np.median(sf['21-23']):.4f} seg24-26_med={np.median(sf['24-26']):.4f} "
                  + " ".join(f"yr{y}={np.median(sf[str(y)]):.4f}" for y in range(2021, 2027))
                  + f" trades_seed0={len(trs[0])} trades_mean={np.mean([len(t) for t in trs]):.1f}")
        d = row["current"][:, -1] - row["PIT"][:, -1]
        ratio = row["current"][:, -1] / row["PIT"][:, -1]
        sfp, sfc = seg_factors(row["PIT"], ret_yrs), seg_factors(row["current"], ret_yrs)
        print(f"COLDDIFF1042 cost={cost:.3%} med_diff_current_minus_PIT={np.median(row['current'][:,-1])-np.median(row['PIT'][:,-1]):+.4f} "
              f"paired_diff_med={np.median(d):+.4f} paired_diff_p10={np.percentile(d,10):+.4f} paired_diff_p90={np.percentile(d,90):+.4f} "
              f"paired_ratio_med={np.median(ratio):.4f} seeds_current_gt_PIT={int((d>0).sum())}/30 "
              f"seg21-23_med_diff={np.median(sfc['21-23'])-np.median(sfp['21-23']):+.4f} seg24-26_med_diff={np.median(sfc['24-26'])-np.median(sfp['24-26']):+.4f} "
              f"seg21-23_paired_ratio_med={np.median(sfc['21-23']/sfp['21-23']):.4f} seg24-26_paired_ratio_med={np.median(sfc['24-26']/sfp['24-26']):.4f}")

    # ---- mechanism: picks that only one caliber allows (0.5%) ----
    trs_pit = cold[("PIT", 0.005)][1]; trs_cur = cold[("current", 0.005)][1]
    all_pit = [tr for trs in trs_pit for tr in trs]
    pick_curST = [tr for tr in all_pit if cur_vec[tr[2]]]
    all_cur = [tr for trs in trs_cur for tr in trs]
    pick_thenST = [tr for tr in all_cur if pit[tr[0] - 1, tr[2]]]
    def tstat(trs):
        if not trs: return "n=0"
        r = np.array([tr[3] for tr in trs])
        return f"n={len(trs)} gross_mean={r.mean():.4f} gross_med={np.median(r):.4f} win={float((r>0).mean()):.4f} stocks={len(set(tr[2] for tr in trs))}"
    print(f"MECH1042 PIT_picks_total_pooled30seeds {tstat(all_pit)}")
    print(f"MECH1042 PIT_picks_of_currentST_stocks_deleted_by_current_label {tstat(pick_curST)} share_of_PIT_picks={len(pick_curST)/len(all_pit):.4f}")
    print(f"MECH1042 current_picks_total_pooled30seeds {tstat(all_cur)}")
    print(f"MECH1042 current_picks_that_were_PIT_ST_at_signal_day_lookahead_included {tstat(pick_thenST)} share_of_current_picks={len(pick_thenST)/len(all_cur):.4f}")
    # weekly t (0.5% cold, EW gross), W-FRI log returns as 981 summarize
    ew_w = eng.weekly_log(ew['ew_PIT'], dates)
    for nm, eqs in (("cold_PIT", cold[("PIT", 0.005)][0]), ("cold_current", cold[("current", 0.005)][0])):
        ts, te = [], []
        for k in range(len(eqs)):
            lw = eng.weekly_log(eqs[k], dates)
            ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
            import pandas as pd
            df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
            diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
            te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
        print(f"WEEKT1042 {nm} nweeks={len(ew_w)} t_self_med={np.median(ts):.2f} vs_ewPIT_t_med={np.median(te):.2f}")
    for nm in ("ew_noSTexcl_baseline", "ew_PIT", "ew_current"):
        lw = eng.weekly_log(ew[nm], dates)
        print(f"WEEKT1042 {nm} nweeks={len(lw)} t_self={lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))):.2f}")
    print("TRIALS1042 trials=1 audit configuration (PIT vs one declared current label), 0 new strategy parameters, 0 search; "
          "cold rule inherited frozen 981/945, panel 942 ext; historical selection ~15000 param sets unchanged. "
          "Current-label caliber uses future ST information, audit对照 only, must not be used for picking; "
          "this backfill is precisely a survivorship/lookahead bias source. Paper only, no orders.")
    print("NOTE1042 unverified: 2026-12-09..11 isST placeholder False (PIT caliber those 3d, current label ends 12-08 so unaffected); "
          "delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; "
          "EW gross no cost/turnover; pooled seed trades not independent (same pool, overlapping).")
    print("DONE1042")

if __name__ == "__main__":
    main()
