#!/usr/bin/env python3
"""1344 incl-ST cold pool, segmented sealed-limit corrected terminal value
(accounting only, NOT a candidate; paper only, no orders).

Reuses 1332/1341 caliber exactly: Panel/run_cold from
~/workspace/helper981/run.py; data ~/workspace/helper942/
cache_full5_v3_ext.npz + bs_aligned_v3_ext.npz (main board 3446 incl
delisted, PIT isST, 2026-12-09..11 isST placeholder False unverified).
Cold pool: maskA candidate t-1, gate above[t-1], buy t close, 8 slots,
hold 10d sell close, sealed limit-up no-buy, sealed limit-down/suspension
defer (forced exit at window end). Incl-ST: elig minus ~ISST, pct
recomputed on wider universe (1332), gate unchanged.
Variants (30 seeds, costs 0.25/0.5/1%):
 EXCL excl-ST frozen baseline (orig maskA, engine +-9.5% seals) anchor 1.9978
 A    incl-ST engine +-9.5% seals for all (1332) anchor 2.5457
 B    incl-ST segmented seals (MAIN): ST sealed = +-5% band before
      2026-07-06, +-9.5% from 2026-07-06 (1341 breakpoint); non-ST +-9.5%
      always. Anchor vs 1341 B = 2.1885 (0.5%).
Sealed5 band R in +-[4.5%,5.5%] & close at H/L (1332/1341 convention).
Extra accounting vs 1341: paired weekly-diff t (B vs EXCL/A/EW), exit
deferral counts (hold>10d) ST vs non-ST, terminal truncated at
2026-12-08 (placeholder-free), rolling 12m year-end factors.
Trials=1 accounting run, 0 new parameters, 0 search. Offline local npz."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, mdd, stats, weekly_log = h.Panel, h.run_cold, h.mdd, h.stats, h.weekly_log

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; b8 = p.di["2026-12-08"]
    brk = p.di["2026-07-06"]; pre_end = p.di["2026-07-03"]
    dates = p.days[a:b+1]
    print(f"WINDOW panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"cold={dates[0]}..{dates[-1]} ndays={b-a+1} breakpoint={p.days[brk]} prev_day={p.days[pre_end]}")
    print("CONV1344 inclST=elig minus ~ISST pct recomputed wider universe (1332); "
          "B segmented: ST sealed5 band before 2026-07-06, sealed9.5 from 2026-07-06, nonST 9.5 always; "
          "sealed5=R in +-[4.5,5.5]% & close at H/L; 8 slots hold10d close buy/sell gate above[t-1]; "
          "30 seeds costs 0.25/0.5/1%; accounting only not candidate")

    Hf = np.where(np.isfinite(p.H), p.H, p.Cf); Lf = np.where(np.isfinite(p.L), p.L, p.Cf)
    # --- rebuild incl-ST maskA2 exactly as 1332/1341 ---
    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
    bad60 = rsum(p.bad, 61)
    AMTc = np.where(p.traded, p.Cf * np.nan_to_num(p.V), 0.0)
    amt20 = rsum(AMTc, 20) / 20
    from numpy.lib.stride_tricks import sliding_window_view as sw
    hi60 = np.full_like(p.C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
    off60 = p.Cf / hi60 - 1; nhist = np.cumsum(p.traded, 0)
    elig2 = p.main & p.traded & (nhist >= 120) & (p.Cf >= 3) & (bad60 == 0) \
        & np.isfinite(p.r20) & np.isfinite(off60) & (amt20 > 0)
    def pct(x, el):
        P_ = np.full_like(x, np.nan)
        for t in range(p.T):
            idx_ = np.where(el[t])[0]
            if len(idx_) < 300: continue
            o = np.argsort(np.argsort(x[t, idx_])); P_[t, idx_] = (o + 0.5) / len(idx_)
        return P_
    pr, pa, po = pct(p.r20, elig2), pct(amt20, elig2), pct(off60, elig2)
    maskA2 = elig2 & (pr > 0.6) & (po <= 0.2) & (pa <= 0.2)
    wsl = slice(a, b + 1)
    print(f"FUNNEL1344 elig_inclST_stockdays={int(elig2[wsl].sum())} "
          f"maskA_exclST_stockdays={int(p.maskA[wsl].sum())} maskA_inclST_stockdays={int(maskA2[wsl].sum())} "
          f"maskA_inclST_ST_stockdays={int((maskA2[wsl]&p.ISST[wsl]).sum())} "
          f"ST_pre_break={int((maskA2[a:brk]&p.ISST[a:brk]).sum())} "
          f"ST_post_break_to1208={int((maskA2[brk:b8+1]&p.ISST[brk:b8+1]).sum())} "
          f"gate_above_days={int(p.above[a:b].sum())}/{b-a}")

    lu10, dn10 = p.luS.copy(), p.dnS.copy()
    s5up = p.traded & (p.R >= 0.045) & (p.R <= 0.055) & (p.Cf >= Hf * 0.999)
    s5dn = p.traded & (p.R <= -0.045) & (p.R >= -0.055) & (p.Cf <= Lf * 1.001)
    before = (np.arange(p.T) < brk)[:, None]
    variants = {
        "EXCL_baseline": (p.maskA, lu10, dn10),
        "A_engine9.5": (maskA2, lu10, dn10),
        "B_segmented": (maskA2,
                        np.where(p.ISST & before, s5up, lu10),
                        np.where(p.ISST & before, s5dn, dn10)),
    }
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1344 term={ew[-1]:.4f} mdd={mdd(ew):.4f} term_to1208={ew[b8-a]:.4f}")
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    orig = (p.maskA, p.luS, p.dnS)
    store = {}
    for label, (mask, lu, dn) in variants.items():
        p.maskA, p.luS, p.dnS = mask, lu, dn
        store[label] = {}
        for cost in (0.0025, 0.005, 0.01):
            eqs, trs = [], []
            for sd in range(30):
                eq, tr = run_cold(p, a, b, cost, sd)
                eqs.append(eq); trs.append(tr)
            eqs = np.array(eqs); store[label][cost] = (eqs, trs)
            tm, t10, t90 = stats(eqs[:, -1])
            rets = eqs[:, 1:] / eqs[:, :-1] - 1
            seg = {nm: float(np.median([np.prod(1 + rets[k, m]) for k in range(30)]))
                   for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
            yrs_ = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(30)]))
                    for y in range(2021, 2027)}
            # rolling 12m (242d) factors ending at each year-end index
            roll = {}
            for y in range(2022, 2027):
                idx = np.where(ret_yrs == y)[0]
                j = idx[-1] + 1  # eq index of year end
                roll[y] = float(np.median(eqs[:, j] / eqs[:, max(j-242, 0)]))
            st_pool = sum(1 for tr in trs for (en, x, i, r, c0) in tr if p.ISST[en-1, i])
            n_pool = sum(len(tr) for tr in trs)
            print(f"COLD1344 {label} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
                  + " ".join(f"yr{y}={yrs_[y]:.4f}" for y in range(2021, 2027))
                  + f" term_to1208_med={np.median(eqs[:,b8-a]):.4f} "
                    f"factor_pre_break_med={np.median(eqs[:,pre_end-a]):.4f} "
                    f"factor_post_break_to1208_med={np.median(eqs[:,b8-a]/eqs[:,pre_end-a]):.4f} "
                    + " ".join(f"roll12m_end{y}={roll[y]:.4f}" for y in roll)
                    + f" ntr_med={np.median([len(t) for t in trs]):.1f} st_entries_pooled={st_pool}/{n_pool}")
            if cost == 0.005:
                ts_ = []
                for k in range(30):
                    lw = weekly_log(eqs[k], dates)
                    ts_.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
                print(f"COLD1344 {label} cost=0.500% weekly_t_self_med={np.median(ts_):.2f} "
                      f"weekly_t_self_p10={np.percentile(ts_,10):.2f} p90={np.percentile(ts_,90):.2f}")
    p.maskA, p.luS, p.dnS = orig

    # anchors
    for label, exp in (("EXCL_baseline", 1.9978), ("A_engine9.5", 2.5457), ("B_segmented", 2.1885)):
        med = float(np.median(store[label][0.005][0][:, -1]))
        print(f"ANCHOR1344 {label} cost0.500% term_med={med:.4f} expected={exp:.4f} diff={med-exp:+.4f}")

    # paired deltas + paired weekly-diff t (0.5% for t)
    def weekly_t_diff(eqs_x, eqs_y=None):
        ts = []
        for k in range(30):
            lx = weekly_log(eqs_x[k], dates)
            ly = ew_w if eqs_y is None else weekly_log(eqs_y[k], dates)
            df = pd.concat([lx, ly], axis=1, join='inner').dropna()
            d = (df.iloc[:, 0] - df.iloc[:, 1]).values
            ts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
        return float(np.median(ts)), float(np.percentile(ts, 10)), float(np.percentile(ts, 90))
    for cost in (0.0025, 0.005, 0.01):
        E = store["EXCL_baseline"][cost][0][:, -1]
        A = store["A_engine9.5"][cost][0][:, -1]
        B = store["B_segmented"][cost][0][:, -1]
        print(f"DELTA1344 cost={cost:.3%} EXCL_med={np.median(E):.4f} A_med={np.median(A):.4f} B_med={np.median(B):.4f} "
              f"B_over_A_paired_med={np.median(B/A):.4f} p10={np.percentile(B/A,10):.4f} p90={np.percentile(B/A,90):.4f} "
              f"seeds_B_lt_A={int((B<A).sum())}/30 B_over_EXCL_paired_med={np.median(B/E):.4f} "
              f"p10={np.percentile(B/E,10):.4f} p90={np.percentile(B/E,90):.4f} seeds_B_gt_EXCL={int((B>E).sum())}/30")
    B5 = store["B_segmented"][0.005][0]
    for nm, other in (("B_vs_EW", None), ("B_vs_EXCL", store["EXCL_baseline"][0.005][0]),
                      ("B_vs_A", store["A_engine9.5"][0.005][0])):
        med, p10, p90 = weekly_t_diff(B5, other)
        print(f"PAIREDT1344 {nm} cost=0.500% weekly_diff_t_med={med:.2f} p10={p10:.2f} p90={p90:.2f}")

    # trade-level accounting for B (and A for contrast), 0.5% pooled 30 seeds
    for label in ("A_engine9.5", "B_segmented"):
        trs = store[label][0.005][1]
        c = dict(entries=0, st_entries=0, st_pre=0, st_post=0,
                 entry_st_sealed5up_pre=0, exit_st_sealed5dn_pre=0,
                 entry_st_sealed10up_post=0, exit_st_sealed10dn_post=0,
                 deferred_all=0, deferred_st=0, deferred_nonst=0,
                 hold_days_st_sum=0, hold_days_nonst_sum=0, n_st=0, n_nonst=0,
                 forced_end_exit=0)
        rets_st, rets_non = [], []
        for tr in trs:
            for (en, x, i, r, c0) in tr:
                c["entries"] += 1
                is_st = bool(p.ISST[en-1, i])
                hold = x - en
                if is_st:
                    c["st_entries"] += 1; c["n_st"] += 1
                    c["hold_days_st_sum"] += hold; rets_st.append(r)
                    if en < brk: c["st_pre"] += 1
                    else: c["st_post"] += 1
                else:
                    c["n_nonst"] += 1; c["hold_days_nonst_sum"] += hold; rets_non.append(r)
                if hold > 10:
                    c["deferred_all"] += 1
                    c["deferred_st" if is_st else "deferred_nonst"] += 1
                if x == b: c["forced_end_exit"] += 1
                if p.ISST[en, i] and en < brk and s5up[en, i]:
                    c["entry_st_sealed5up_pre"] += 1
                if p.ISST[x, i] and x < brk and s5dn[x, i]:
                    c["exit_st_sealed5dn_pre"] += 1
                if p.ISST[en, i] and en >= brk and lu10[en, i]:
                    c["entry_st_sealed10up_post"] += 1
                if p.ISST[x, i] and x >= brk and dn10[x, i]:
                    c["exit_st_sealed10dn_post"] += 1
        print(f"AFFECT1344 {label} cost=0.500% pooled30seeds " +
              " ".join(f"{k}={v}" for k, v in c.items()) +
              f" hold_med_st={np.median([x-en for tr in trs for (en,x,i,r,c0) in tr if p.ISST[en-1,i]]):.1f} "
              f"hold_mean_st={c['hold_days_st_sum']/max(c['n_st'],1):.2f} "
              f"hold_mean_nonst={c['hold_days_nonst_sum']/max(c['n_nonst'],1):.2f} "
              f"trade_ret_med_st={np.median(rets_st):.4f} mean_st={np.mean(rets_st):.4f} "
              f"trade_ret_med_nonst={np.median(rets_non):.4f} mean_nonst={np.mean(rets_non):.4f} "
              f"win_st={np.mean(np.array(rets_st)>0):.4f} win_nonst={np.mean(np.array(rets_non)>0):.4f}")
    print("TRIALS1344 trials=1 accounting; 0 new parameters, 0 search; breakpoint 2026-07-06 from 1341, "
          "not re-searched; B is caliber-corrected accounting, not a candidate")
    print("NOTE1344 external policy announcement for ST limit widening unverified (1341 local evidence only); "
          "2026-12-09..11 isST placeholder False unverified (term_to1208 given); sealed5 band proxy unverified "
          "(ex-rights reference price); delisted final-crash completeness unverified; slippage/impact beyond "
          "fixed cost unverified, ST especially; pseudo-OOS (rule chosen on full sample, hist ~15000 param sets "
          "predecessor count unverified); 8-slot book conflicts single-stock decision, research only. "
          "Paper only, no orders.")
    print("DONE1344")

if __name__ == "__main__":
    main()
