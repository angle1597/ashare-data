#!/usr/bin/env python3
"""1341 ST limit-amplitude breakpoint audit (paper only, no orders).

Question (from 1332): ST stocks showed |R|>=9.5% on only 2 stock-days
before 2026-07 but 497 from 2026-07, first case 2026-07-06 whole-pool
same day. Pin the breakpoint to the trading day, and discriminate with
LOCAL evidence only among: (H1) institutional change (ST price-limit
widened 5%->10%), (H2) data-caliber change (isST field meaning changed),
(H3) panel splice error. External policy is NOT checked online here;
any policy statement is marked unverified.

Panel/engine reused from ~/workspace/helper981/run.py (Panel, run_cold);
data ~/workspace/helper942/cache_full5_v3_ext.npz +
bs_aligned_v3_ext.npz (2020-09-28..2026-12-11; 2026-12-09..11 isST
placeholder False / amount NaN unverified per 942 -> all breakpoint
stats end 2026-12-08; cold terminal runs keep 12-11 only to anchor
1332's incl-ST 2.5457, placeholder effect declared).

Definitions: R=Cf[t]/Cf[t-1]-1 raw close (Panel.R); ok=traded & ~bad
(|R|<=25%); big10=|R|>=9.5%; mid=5.5%<|R|<9.5%; sealed10up=R>=9.5% &
C>=H*0.999, sealed10dn=R<=-9.5% & C<=L*1.001; sealed5up=R in
[4.5%,5.5%] & C>=H*0.999, sealed5dn=R in [-5.5%,-4.5%] & C<=L*1.001
(1332 convention); excursion hi=H/Cf[t-1]-1, lo=L/Cf[t-1]-1.
Cold incl-ST variants (1332 caliber: elig minus ~ISST, pct recomputed
on wider universe, gate unchanged, 30 seeds, costs 0.25/0.5/1%):
 A engine +-9.5% sealed logic for everyone (1332, anchor 2.5457);
 B segmented-correct: ST sealed=5% before breakpoint, 10% from
   breakpoint, non-ST 10% always;
 C ST sealed=5% always (the post-breakpoint failure mode of 5% logic).
Trials=1 audit, 0 new parameters, 0 search. Offline: local npz only."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "h981", os.path.expanduser("~/workspace/helper981/run.py"))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, mdd, stats, weekly_log = h.Panel, h.run_cold, h.mdd, h.stats, h.weekly_log

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v, ps=(10, 50, 90)):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return " ".join(f"p{p}={np.percentile(v,p):.4f}" for p in ps) if len(v) else "nan"
def r2(x):  # round half up to 2dp (limit-price convention proxy)
    return np.floor(np.asarray(x, float) * 100 + 0.5) / 100

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files:
        print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; b8 = p.di["2026-12-08"]
    brk = p.di["2026-07-06"]; pre_end = p.di["2026-07-03"]
    dates = p.days[a:b+1]
    print(f"WINDOW panel={p.days[0]}..{p.days[-1]} T={p.T} N={p.N} main={int(p.main.sum())} "
          f"daily_seq=2026-01..2026-12-08 breakpoint_candidate={p.days[brk]} prev_trading_day={p.days[pre_end]} "
          f"cold_anchor_window={dates[0]}..{dates[-1]}")
    print("CONV1341 R=Cf[t]/Cf[t-1]-1; ok=traded&|R|<=25%; big10=|R|>=9.5%; mid=5.5%<|R|<9.5%; "
          "sealed10up/dn=R>=9.5%/R<=-9.5% & C at H/L; sealed5up/dn=R in +-[4.5%,5.5%] & C at H/L; "
          "excursion hi=H/prevCf-1 lo=L/prevCf-1; stats end 2026-12-08 (12-09..11 isST placeholder); "
          "cold incl-ST=1332 caliber, variants A engine9.5/B segmented5pre10post/C ST5always, 30 seeds")

    Hf = np.where(np.isfinite(p.H), p.H, p.Cf); Lf = np.where(np.isfinite(p.L), p.L, p.Cf)
    ok = p.traded & ~p.bad & p.main
    prevCf = np.vstack([p.Cf[:1], p.Cf[:-1]])
    hi = p.H / prevCf - 1; lo = p.L / prevCf - 1; op = p.O / prevCf - 1
    sealed10up = ok & (p.R >= 0.095) & (p.Cf >= Hf * 0.999)
    sealed10dn = ok & (p.R <= -0.095) & (p.Cf <= Lf * 1.001)
    sealed5up = ok & (p.R >= 0.045) & (p.R <= 0.055) & (p.Cf >= Hf * 0.999)
    sealed5dn = ok & (p.R <= -0.045) & (p.R >= -0.055) & (p.Cf <= Lf * 1.001)
    big10 = ok & (np.abs(p.R) >= 0.095)
    mid = ok & (np.abs(p.R) > 0.055) & (np.abs(p.R) < 0.095)
    exc = ok & ((hi > 0.055) | (lo < -0.055))
    ST = p.ISST & p.main

    def cnt(mask, sl):
        return int(mask[sl].sum())
    def regime(label, sl, group):
        g = ST if group == "ST" else (~p.ISST & p.main)
        base = ok[sl] & g[sl]; n = int(base.sum())
        r = p.R[sl][base]
        print(f"REGIME1341 {label} {group} traded_ok={n} big10={cnt(big10[sl]&g[sl], slice(None))} "
              f"big10_share={cnt(big10[sl]&g[sl], slice(None))/max(n,1):.4f} "
              f"sealed10up={cnt(sealed10up[sl]&g[sl], slice(None))} sealed10dn={cnt(sealed10dn[sl]&g[sl], slice(None))} "
              f"mid={cnt(mid[sl]&g[sl], slice(None))} mid_share={cnt(mid[sl]&g[sl], slice(None))/max(n,1):.4f} "
              f"sealed5up={cnt(sealed5up[sl]&g[sl], slice(None))} sealed5up_share={cnt(sealed5up[sl]&g[sl], slice(None))/max(n,1):.4f} "
              f"sealed5dn={cnt(sealed5dn[sl]&g[sl], slice(None))} sealed5dn_share={cnt(sealed5dn[sl]&g[sl], slice(None))/max(n,1):.4f} "
              f"excursion_gt5.5={cnt(exc[sl]&g[sl], slice(None))} excursion_share={cnt(exc[sl]&g[sl], slice(None))/max(n,1):.4f} "
              f"absR_gt5.5={int((np.abs(r)>0.055).sum())} absR_gt5.5_share={float(np.mean(np.abs(r)>0.055)):.4f} "
              f"R_q01={np.percentile(r,1):.4f} R_q05={np.percentile(r,5):.4f} R_q95={np.percentile(r,95):.4f} R_q99={np.percentile(r,99):.4f} "
              f"stocks_big10={int(((big10[sl]&g[sl]).sum(0)>0).sum())} stocks_absRgt5.5={int((((np.abs(p.R[sl])>0.055)&base).sum(0)>0).sum())}")

    # ---------- daily sequence 2026-01..2026-12-08 ----------
    print("DAILY1341 cols: date st_pool st_traded_ok st_big10 st_sealed10up st_sealed10dn st_mid "
          "st_sealed5up st_sealed5dn st_excursion st_Rmax st_Rmin nonst_traded_ok nonst_big10 "
          "nonst_sealed10up nonst_sealed10dn nonst_mid nonst_sealed5up nonst_sealed5dn wear remove")
    t26 = next(t for t, d in enumerate(p.days) if d >= "2026-01-01")
    for t in range(t26, b8 + 1):
        st = ok[t] & ST[t]; ns = ok[t] & ~p.ISST[t] & p.main
        print(f"DAILY1341 {p.days[t]} st_pool={int(ST[t].sum())} st_traded_ok={int(st.sum())} "
              f"st_big10={int((big10[t]&ST[t]).sum())} st_sealed10up={int((sealed10up[t]&ST[t]).sum())} "
              f"st_sealed10dn={int((sealed10dn[t]&ST[t]).sum())} st_mid={int((mid[t]&ST[t]).sum())} "
              f"st_sealed5up={int((sealed5up[t]&ST[t]).sum())} st_sealed5dn={int((sealed5dn[t]&ST[t]).sum())} "
              f"st_excursion={int((exc[t]&ST[t]).sum())} st_Rmax={p.R[t][st].max():.4f} st_Rmin={p.R[t][st].min():.4f} "
              f"nonst_traded_ok={int(ns.sum())} nonst_big10={int((big10[t]&~p.ISST[t]).sum())} "
              f"nonst_sealed10up={int((sealed10up[t]&~p.ISST[t]).sum())} nonst_sealed10dn={int((sealed10dn[t]&~p.ISST[t]).sum())} "
              f"nonst_mid={int((mid[t]&~p.ISST[t]).sum())} nonst_sealed5up={int((sealed5up[t]&~p.ISST[t]).sum())} "
              f"nonst_sealed5dn={int((sealed5dn[t]&~p.ISST[t]).sum())} "
              f"wear={int((p.ISST[t]&~p.ISST[t-1]&p.main).sum())} remove={int((~p.ISST[t]&p.ISST[t-1]&p.main).sum())}")
    for mo in sorted({d[:7] for d in p.days[t26:b8+1]}):
        sl = slice(next(t for t, d in enumerate(p.days) if d[:7] == mo),
                   max(t for t, d in enumerate(p.days) if d[:7] == mo) + 1)
        regime(f"month_{mo}", sl, "ST")
        regime(f"month_{mo}", sl, "nonST")

    # ---------- regimes around breakpoint ----------
    regime("2021-01-04..2026-07-03", slice(a, pre_end+1), "ST")
    regime("2026-01-01..2026-07-03", slice(t26, pre_end+1), "ST")
    regime("2026-06-01..2026-07-03", slice(p.di["2026-06-01"], pre_end+1), "ST")
    regime("2026-07-01..2026-07-03", slice(p.di["2026-07-01"], pre_end+1), "ST")
    regime("2026-07-06..2026-12-08", slice(brk, b8+1), "ST")
    regime("2026-07-06..2026-07-31", slice(brk, p.di["2026-07-31"]+1), "ST")
    regime("2021-01-04..2026-07-03", slice(a, pre_end+1), "nonST")
    regime("2026-01-01..2026-07-03", slice(t26, pre_end+1), "nonST")
    regime("2026-07-01..2026-07-03", slice(p.di["2026-07-01"], pre_end+1), "nonST")
    regime("2026-07-06..2026-12-08", slice(brk, b8+1), "nonST")
    # anchors vs 1332
    print(f"ANCHOR1341 ST_big10_pre2026-07-01={cnt(big10[slice(a,p.di['2026-07-01'])]&ST[slice(a,p.di['2026-07-01'])], slice(None))} "
          f"ST_big10_2026-07-01..07-03={cnt(big10[slice(p.di['2026-07-01'],pre_end+1)]&ST[slice(p.di['2026-07-01'],pre_end+1)], slice(None))} "
          f"ST_big10_from2026-07-06={cnt(big10[slice(brk,b8+1)]&ST[slice(brk,b8+1)], slice(None))} expected1332=2/0/497")
    assert cnt(big10[slice(brk, b8+1)] & ST[slice(brk, b8+1)], slice(None)) == 497
    assert cnt(big10[slice(a, pre_end+1)] & ST[slice(a, pre_end+1)], slice(None)) == 2
    # firsts in 2026
    for name, M in (("big10", big10), ("mid", mid), ("excursion", exc), ("sealed10up", sealed10up), ("sealed10dn", sealed10dn)):
        tt, ii = np.where(M[t26:b8+1] & ST[t26:b8+1])
        first_day = p.days[t26 + tt.min()] if len(tt) else "none"
        n_first = int((tt == tt.min()).sum()) if len(tt) else 0
        print(f"FIRST1341 2026_ST_{name} first_date={first_day} count_that_day={n_first} total2026={len(tt)}")
    tt, ii = np.where(exc[t26:brk] & ST[t26:brk])
    print("EXCPRE1341 2026-01-01..2026-07-03_ST_excursion_events " +
          " ".join(f"{p.days[t26+t]}:{p.syms[i]}:hi={hi[t26+t,i]:.4f}:lo={lo[t26+t,i]:.4f}:R={p.R[t26+t,i]:.4f}"
                   for t, i in zip(tt, ii)))
    for t in range(p.di["2026-06-29"], p.di["2026-07-10"] + 1):
        st = ok[t] & ST[t]
        print(f"AROUND1341 {p.days[t]} st_pool={int(ST[t].sum())} st_traded_ok={int(st.sum())} "
              f"big10={int((big10[t]&ST[t]).sum())} mid={int((mid[t]&ST[t]).sum())} excursion={int((exc[t]&ST[t]).sum())} "
              f"sealed5up={int((sealed5up[t]&ST[t]).sum())} sealed5dn={int((sealed5dn[t]&ST[t]).sum())} "
              f"sealed10up={int((sealed10up[t]&ST[t]).sum())} sealed10dn={int((sealed10dn[t]&ST[t]).sum())} "
              f"hi_max={np.nanmax(hi[t][st]):.4f} lo_min={np.nanmin(lo[t][st]):.4f} "
              f"wear={int((p.ISST[t]&~p.ISST[t-1]).sum())} remove={int((~p.ISST[t]&p.ISST[t-1]).sum())}")

    # ---------- ST pool continuity / isST flips (H2 test) ----------
    s_pre = set(np.where(ST[pre_end])[0].tolist()); s_brk = set(np.where(ST[brk])[0].tolist())
    print(f"POOL1341 pool_2026-07-03={len(s_pre)} pool_2026-07-06={len(s_brk)} overlap={len(s_pre&s_brk)} "
          f"jaccard={len(s_pre&s_brk)/max(len(s_pre|s_brk),1):.4f} wear_on_break={len(s_brk-s_pre)} remove_on_break={len(s_pre-s_brk)}")
    for back in (1, 5, 20, 60, 120):
        t0 = brk - back
        print(f"POOL1341 break_pool_also_ST_{back}d_before({p.days[t0]})="
              f"{sum(1 for i in s_brk if ST[t0,i])}/{len(s_brk)}")
    # continuous ST run length ending 2026-07-03 for break-day pool
    runs = []
    for i in s_brk:
        L = 0; t = pre_end
        while t >= 0 and ST[t, i]:
            L += 1; t -= 1
        runs.append(L)
    print(f"POOL1341 break_pool_continuous_ST_run_days_at_2026-07-03 {q(runs)} min={min(runs)} "
          f"share_run_ge60={float(np.mean(np.array(runs)>=60)):.4f} share_run_ge20={float(np.mean(np.array(runs)>=20)):.4f}")
    jun = slice(p.di["2026-06-01"], pre_end+1); post = slice(brk, b8+1)
    cols_brk = np.array(sorted(s_brk))
    print(f"POOL1341 break_pool_June2026_ST_sealed5_stockdays={int(((sealed5up[jun]|sealed5dn[jun])&ST[jun])[:,cols_brk].sum())} "
          f"stocks_with_ST_sealed5_in_June={int((((sealed5up[jun]|sealed5dn[jun])&ST[jun])[:,cols_brk].sum(0)>0).sum())}/{len(s_brk)} "
          f"break_pool_June_ST_big10={int((big10[jun]&ST[jun])[:,cols_brk].sum())} "
          f"break_pool_post_ST_big10={int((big10[post]&ST[post])[:,cols_brk].sum())} "
          f"stocks_ST_big10_post={int(((big10[post]&ST[post])[:,cols_brk].sum(0)>0).sum())}/{len(s_brk)}")
    # daily-sequence summary + monthly price-tick share (splice check: gradual vs jump)
    for label, sl in (("2026-01-01..2026-07-03", slice(t26, pre_end+1)), ("2026-07-06..2026-12-08", post)):
        d_big = (big10[sl] & ST[sl]).sum(1); d_mid = (mid[sl] & ST[sl]).sum(1)
        d_exc = (exc[sl] & ST[sl]).sum(1); d_s5 = ((sealed5up[sl] | sealed5dn[sl]) & ST[sl]).sum(1)
        print(f"SEQ1341 {label} ndays={sl.stop-sl.start} days_ST_big10_gt0={int((d_big>0).sum())} "
              f"days_ST_mid_gt0={int((d_mid>0).sum())} days_ST_excursion_ge10={int((d_exc>=10).sum())} "
              f"max_daily_ST_big10={int(d_big.max())} max_daily_ST_mid={int(d_mid.max())} "
              f"max_daily_ST_excursion={int(d_exc.max())} max_daily_ST_sealed5={int(d_s5.max())} "
              f"median_daily_ST_sealed5={float(np.median(d_s5)):.1f} median_daily_ST_big10={float(np.median(d_big)):.1f}")
    for mo in sorted({d[:7] for d in p.days[t26:b8+1]}):
        ts = [t for t in range(t26, b8+1) if p.days[t][:7] == mo]
        c = p.C[ts]; m = np.isfinite(c) & (np.nan_to_num(p.V[ts]) > 0)
        print(f"TICKMON1341 {mo} close_0.01_tick_share_all_main={float(np.mean(np.abs(c[m]*100-np.round(c[m]*100))<1e-6)):.4f} n={int(m.sum())}")
    # flips per month 2026 + pool size path
    for mo in sorted({d[:7] for d in p.days[t26:b8+1]}):
        ts = [t for t in range(t26, b8+1) if p.days[t][:7] == mo]
        print(f"POOLMON1341 {mo} ndays={len(ts)} pool_mean={np.mean([ST[t].sum() for t in ts]):.1f} "
              f"pool_first={int(ST[ts[0]].sum())} pool_last={int(ST[ts[-1]].sum())} "
              f"wear={sum(int((p.ISST[t]&~p.ISST[t-1]).sum()) for t in ts)} "
              f"remove={sum(int((~p.ISST[t]&p.ISST[t-1]).sum()) for t in ts)}")

    # ---------- subset vs whole pool: prefix / exchange ----------
    pref = np.array([s[-6:][:3] for s in p.syms]); exch = np.array([s[:2] for s in p.syms])
    for label, sl in (("2026-01-01..2026-07-03", slice(t26, pre_end+1)),
                      ("2026-07-06..2026-12-08", post)):
        for key, vals in (("prefix", ["600","601","603","605","000","001","002","003"]),
                          ("exchange", ["sh", "sz"])):
            arr = pref if key == "prefix" else exch
            for v in vals:
                cols = arr == v
                base = ok[sl][:, cols] & ST[sl][:, cols]; n = int(base.sum())
                if n == 0:
                    print(f"SUBSET1341 {label} {key}={v} st_traded_ok=0 st_stocks=0 (no ST names)")
                    continue
                r = p.R[sl][:, cols]
                print(f"SUBSET1341 {label} {key}={v} st_traded_ok={n} st_stocks={int((base.sum(0)>0).sum())} "
                      f"big10={int((big10[sl][:,cols]&ST[sl][:,cols]).sum())} "
                      f"mid={int((mid[sl][:,cols]&ST[sl][:,cols]).sum())} "
                      f"absRgt5.5_share={float(np.mean(np.abs(r[base])>0.055)):.4f} "
                      f"sealed5up={int((sealed5up[sl][:,cols]&ST[sl][:,cols]).sum())} "
                      f"sealed5dn={int((sealed5dn[sl][:,cols]&ST[sl][:,cols]).sum())} "
                      f"max_absR={np.max(np.abs(r[base])):.4f} "
                      f"stocks_big10={int(((big10[sl][:,cols]&ST[sl][:,cols]).sum(0)>0).sum())}")
    # per-stock post capability
    base_post = ok[post] & ST[post]
    ever = np.where(base_post.sum(0) >= 20)[0]
    maxabs = np.array([np.max(np.abs(p.R[post][base_post[:, i], i])) for i in ever])
    print(f"SUBSET1341 post_ST_stocks_ge20_traded_days={len(ever)} ever_absRgt5.5={int((maxabs>0.055).sum())} "
          f"share={float(np.mean(maxabs>0.055)):.4f} ever_big10={int((maxabs>=0.095).sum())} "
          f"maxabsR_per_stock {q(maxabs)}")
    base_pre26 = ok[slice(t26, pre_end+1)] & ST[slice(t26, pre_end+1)]
    both = [i for i in ever if base_pre26[:, i].sum() >= 20]
    maxabs_pre = np.array([np.max(np.abs(p.R[slice(t26,pre_end+1)][base_pre26[:, i], i])) for i in both])
    print(f"SUBSET1341 same_stocks_pre2026H1 n={len(both)} ever_absRgt5.5={int((maxabs_pre>0.055).sum())} "
          f"maxabsR_per_stock {q(maxabs_pre)}")
    idx6 = np.where(ST[brk] & ok[brk] & (np.abs(p.R[brk]) > 0.055))[0]
    print(f"SUBSET1341 break_day_absRgt5.5 n={len(idx6)} prefixes=" +
          ",".join(f"{v}:{int((pref[idx6]==v).sum())}" for v in sorted(set(pref[idx6].tolist()))) +
          " exchanges=" + ",".join(f"{v}:{int((exch[idx6]==v).sum())}" for v in sorted(set(exch[idx6].tolist()))))

    # ---------- OHLC four-price / splice checks (H3 test) ----------
    def ohlc_stats(label, sl, group_mask):
        m = ok[sl] & group_mask[sl] & np.isfinite(p.O[sl]) & np.isfinite(p.H[sl]) & np.isfinite(p.L[sl]) & np.isfinite(p.C[sl])
        O, H, L, C = p.O[sl][m], p.H[sl][m], p.L[sl][m], p.C[sl][m]
        valid = (L <= np.minimum(O, C) + 1e-9) & (H >= np.maximum(O, C) - 1e-9) & (L > 0)
        tick = np.mean(np.abs(np.vstack([O, H, L, C]) * 100 - np.round(np.vstack([O, H, L, C]) * 100)) < 1e-6)
        print(f"OHLC1341 {label} n={int(m.sum())} ohlc_order_valid_share={float(np.mean(valid)):.4f} "
              f"tick_0.01_share={float(tick):.4f} open_gap {q(op[sl][m])} "
              f"range_HL_over_prevCf {q((H-L)/prevCf[sl][m])}")
    ohlc_stats("ST_2026-01-01..2026-07-03", slice(t26, pre_end+1), ST)
    ohlc_stats("ST_2026-07-06..2026-12-08", post, ST)
    ohlc_stats("nonST_2026-01-01..2026-07-03", slice(t26, pre_end+1), ~p.ISST & p.main)
    ohlc_stats("nonST_2026-07-06..2026-12-08", post, ~p.ISST & p.main)
    # limit-price rounding match: sealed close vs round(prevCf*(1+-limit),2)
    for label, sl, M, mult in (
            ("ST_sealed5up_pre", slice(a, pre_end+1), sealed5up & ST, 1.05),
            ("ST_sealed5dn_pre", slice(a, pre_end+1), sealed5dn & ST, 0.95),
            ("ST_sealed10up_post", post, sealed10up & ST, 1.10),
            ("ST_sealed10dn_post", post, sealed10dn & ST, 0.90),
            ("nonST_sealed10up_post", post, sealed10up & ~p.ISST, 1.10),
            ("nonST_sealed10dn_post", post, sealed10dn & ~p.ISST, 0.90),
            ("ST_sealed5up_post_coincidence", post, sealed5up & ST, 1.05),
            ("ST_sealed5dn_post_coincidence", post, sealed5dn & ST, 0.95)):
        tt, ii = np.where(M[sl]); tt = tt + sl.start
        if len(tt) == 0:
            print(f"LIMITPX1341 {label} n=0"); continue
        lim = r2(prevCf[tt, ii] * mult); diff = p.C[tt, ii] - lim
        print(f"LIMITPX1341 {label} n={len(tt)} close_eq_round_prevCf_x{mult}_share={float(np.mean(np.abs(diff)<0.0051)):.4f} "
              f"diff {q(diff)} C_eq_H_or_L_share={float(np.mean((np.abs(p.C[tt,ii]-p.H[tt,ii])<1e-9)|(np.abs(p.C[tt,ii]-p.L[tt,ii])<1e-9))):.4f}")
    # break-day sealed10 event list, four prices
    for i in np.where(ST[brk] & big10[brk])[0]:
        t = brk
        print(f"EVENT1341 {p.days[t]} sym={p.syms[i]} prevC={prevCf[t,i]:.2f} O={p.O[t,i]:.2f} H={p.H[t,i]:.2f} "
              f"L={p.L[t,i]:.2f} C={p.C[t,i]:.2f} R={p.R[t,i]:.4f} open_gap={op[t,i]:.4f} "
              f"hi={hi[t,i]:.4f} lo={lo[t,i]:.4f} V={p.V[t,i]:.0f} amt={p.AMT[t,i]:.0f} "
              f"amt_over_CxV={p.AMT[t,i]/(p.C[t,i]*p.V[t,i]):.4f} R_next={p.R[t+1,i]:.4f} isST_prev={int(ST[t-1,i])}")
    # volume / amount continuity
    for label, sl, gm in (("ST_pre2026H1", slice(t26, pre_end+1), ST),
                          ("ST_post", post, ST),
                          ("nonST_pre2026H1", slice(t26, pre_end+1), ~p.ISST & p.main),
                          ("nonST_post", post, ~p.ISST & p.main)):
        m = ok[sl] & gm[sl] & np.isfinite(p.AMT[sl]) & (p.AMT[sl] > 0) & (p.V[sl] > 0)
        ratio = (p.AMT[sl] / (p.C[sl] * p.V[sl]))[m]
        print(f"AMT1341 {label} n={int(m.sum())} amt_over_CxV {q(ratio)} (V in lots, ~100 expected)")
    for t in (pre_end, brk, brk + 1):
        for label, gm in (("ST", ST[t]), ("nonST", ~p.ISST[t] & p.main)):
            idx = np.where(ok[t] & gm)[0]
            vr = []
            for i in idx:
                hist = p.V[t-20:t, i][ok[t-20:t, i]]
                if len(hist) >= 10 and np.median(hist) > 0:
                    vr.append(p.V[t, i] / np.median(hist))
            print(f"VOL1341 {p.days[t]} {label} n={len(vr)} V_over_trailing20d_median {q(vr)} "
                  f"open_gap {q(op[t][idx])}")
    # next-day reversal of sealed10 (scaling error would snap back)
    for label, sl, M in (("ST_sealed10_post", post, (sealed10up | sealed10dn) & ST),
                         ("nonST_sealed10_post", post, (sealed10up | sealed10dn) & ~p.ISST),
                         ("ST_sealed5_pre2026H1", slice(t26, pre_end+1), (sealed5up | sealed5dn) & ST)):
        tt, ii = np.where(M[sl]); tt = tt + sl.start
        keep = tt + 1 <= b8; tt, ii = tt[keep], ii[keep]
        print(f"REV1341 {label} n={len(tt)} R_t {q(p.R[tt,ii])} R_next {q(p.R[tt+1,ii])} "
              f"share_next_opposite_sign_abs_gt5.5={float(np.mean((np.sign(p.R[tt+1,ii])==-np.sign(p.R[tt,ii]))&(np.abs(p.R[tt+1,ii])>0.055))):.4f}")
    print(f"SPLICE1341 syms_unique={len(set(p.syms))}/{p.N} days_unique={len(set(p.days))}/{p.T} "
          f"days_sorted={p.days==sorted(p.days)}")

    # ---------- cold incl-ST: sealed-logic failure scope ----------
    # rebuild elig2/maskA2 exactly as 1332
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
    print(f"FUNNEL1341 maskA_inclST_stockdays={int(maskA2[wsl].sum())} "
          f"maskA_inclST_ST_stockdays={int((maskA2[wsl]&p.ISST[wsl]).sum())} "
          f"maskA_inclST_ST_pre_break={int((maskA2[a:brk]&p.ISST[a:brk]).sum())} "
          f"maskA_inclST_ST_post_break_to1208={int((maskA2[brk:b8+1]&p.ISST[brk:b8+1]).sum())}")
    lu10, dn10 = p.luS.copy(), p.dnS.copy()
    # engine sealed masks use traded (not ok); rebuild 5% versions on traded to match engine style
    s5up_e = p.traded & (p.R >= 0.045) & (p.R <= 0.055) & (p.Cf >= Hf * 0.999)
    s5dn_e = p.traded & (p.R <= -0.045) & (p.R >= -0.055) & (p.Cf <= Lf * 1.001)
    before = (np.arange(p.T) < brk)[:, None]
    variants = {
        "A_engine9.5": (lu10, dn10),
        "B_segmented": (np.where(p.ISST & before, s5up_e, lu10),
                        np.where(p.ISST & before, s5dn_e, dn10)),
        "C_ST5always": (np.where(p.ISST, s5up_e, lu10),
                        np.where(p.ISST, s5dn_e, dn10)),
    }
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1341 term={ew[-1]:.4f} mdd={mdd(ew):.4f}")
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    orig_maskA, orig_lu, orig_dn = p.maskA, p.luS, p.dnS
    p.maskA = maskA2
    store = {}
    for label, (lu, dn) in variants.items():
        p.luS, p.dnS = lu, dn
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
            i_pre, i_b8 = pre_end - a, b8 - a
            print(f"COLD1341 {label} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={stats([mdd(e) for e in eqs])[0]:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
                  + " ".join(f"yr{y}={yrs_[y]:.4f}" for y in range(2021, 2027))
                  + f" factor_pre_break_to2026-07-03_med={np.median(eqs[:,i_pre]):.4f} "
                    f"factor_post_break_0703_to1208_med={np.median(eqs[:,i_b8]/eqs[:,i_pre]):.4f} "
                    f"factor_post_break_0703_to1211_med={np.median(eqs[:,-1]/eqs[:,i_pre]):.4f} "
                    f"ntr_med={np.median([len(t) for t in trs]):.1f}")
            if cost == 0.005:
                ts_, te_ = [], []
                for k in range(30):
                    lw = weekly_log(eqs[k], dates)
                    ts_.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
                    df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
                    diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
                    te_.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
                print(f"COLD1341 {label} cost=0.500% weekly_t_self_med={np.median(ts_):.2f} vsEW_t_med={np.median(te_):.2f}")
    p.maskA, p.luS, p.dnS = orig_maskA, orig_lu, orig_dn
    for cost in (0.0025, 0.005, 0.01):
        A = store["A_engine9.5"][cost][0][:, -1]
        B = store["B_segmented"][cost][0][:, -1]
        Cc = store["C_ST5always"][cost][0][:, -1]
        print(f"DELTA1341 cost={cost:.3%} A_med={np.median(A):.4f} B_med={np.median(B):.4f} C_med={np.median(Cc):.4f} "
              f"B_over_A_paired_med={np.median(B/A):.4f} B_over_A_p10={np.percentile(B/A,10):.4f} B_over_A_p90={np.percentile(B/A,90):.4f} "
              f"seeds_B_lt_A={int((B<A).sum())}/30 C_over_B_paired_med={np.median(Cc/B):.4f} "
              f"C_over_B_p10={np.percentile(Cc/B,10):.4f} C_over_B_p90={np.percentile(Cc/B,90):.4f} seeds_C_lt_B={int((Cc<B).sum())}/30")
    print(f"ANCHOR1341 A_cost0.500%_term_med={np.median(store['A_engine9.5'][0.005][0][:,-1]):.4f} expected1332=2.5457 "
          f"diff={np.median(store['A_engine9.5'][0.005][0][:,-1])-2.5457:+.4f}")
    # trade-level affected counts (0.5%, pooled 30 seeds)
    def affected(label):
        trs = store[label][0.005][1]
        c = dict(entries=0, st_entries=0, entry_st_sealed5up_pre=0, exit_st_sealed5dn_pre=0,
                 entry_st_sealed5up_post=0, exit_st_sealed5dn_post=0,
                 entry_st_sealed10up_post=0, exit_st_sealed10dn_post=0,
                 entry_st_post=0, exit_st_post=0, entry_st_pre=0, exit_st_pre=0)
        for tr in trs:
            for (en, x, i, r, c0) in tr:
                c["entries"] += 1
                if p.ISST[en-1, i]: c["st_entries"] += 1
                if p.ISST[en, i]:
                    if en < brk:
                        c["entry_st_pre"] += 1
                        if s5up_e[en, i]: c["entry_st_sealed5up_pre"] += 1
                    else:
                        c["entry_st_post"] += 1
                        if s5up_e[en, i]: c["entry_st_sealed5up_post"] += 1
                        if lu10[en, i]: c["entry_st_sealed10up_post"] += 1
                if p.ISST[x, i]:
                    if x < brk:
                        c["exit_st_pre"] += 1
                        if s5dn_e[x, i]: c["exit_st_sealed5dn_pre"] += 1
                    else:
                        c["exit_st_post"] += 1
                        if s5dn_e[x, i]: c["exit_st_sealed5dn_post"] += 1
                        if dn10[x, i]: c["exit_st_sealed10dn_post"] += 1
        print(f"AFFECT1341 {label} cost=0.500% pooled30seeds " +
              " ".join(f"{k}={v}" for k, v in c.items()))
    for label in variants:
        affected(label)
    # universe-level sealed stock-days by regime (failure scope denominator)
    for label, sl in (("pre_break_2021..2026-07-03", slice(a, pre_end+1)),
                      ("post_break_2026-07-06..12-08", post)):
        print(f"SCOPE1341 {label} ST_traded_ok={int((ok[sl]&ST[sl]).sum())} "
              f"sealed5up={int((sealed5up[sl]&ST[sl]).sum())} sealed5dn={int((sealed5dn[sl]&ST[sl]).sum())} "
              f"sealed10up={int((sealed10up[sl]&ST[sl]).sum())} sealed10dn={int((sealed10dn[sl]&ST[sl]).sum())} "
              f"big10={int((big10[sl]&ST[sl]).sum())} mid={int((mid[sl]&ST[sl]).sum())}")
    print("TRIALS1341 trials=1 audit; 0 new parameters, 0 search; breakpoint date read off daily sequence, "
          "not searched over parameters; cold variants are caliber counterfactuals, not candidates")
    print("NOTE1341 external policy/institutional announcement NOT checked online, unverified; "
          "discrimination uses local panel evidence only; 2026-12-09..11 isST placeholder False unverified "
          "(stats end 12-08, cold anchor runs to 12-11 to match 1332); dividend/ex-rights reference-price "
          "adjustment unverified (limit-price rounding match is a proxy); delisted final-crash completeness "
          "unverified; slippage beyond fixed cost unverified, ST especially; pseudo-OOS (rule chosen on full "
          "sample, hist ~15000 param sets, predecessor count unverified); 8-slot book conflicts single-stock "
          "decision, research only. Paper only, no orders.")
    print("DONE1341")

if __name__ == "__main__":
    main()
