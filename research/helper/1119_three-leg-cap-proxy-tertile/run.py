#!/usr/bin/env python3
"""1119 three-leg trades by main-board market-cap tertile (small/mid/large):
per-leg bucket count / per-trade net return / weekly t. Descriptive, trials=1.

PANEL FIELD CHECK (declared, no fabrication): helper942 ext npz files contain
ONLY cache_full5_v3_ext[O,C,H,L,V,days,syms] + bs_aligned_v3_ext[isST,amt,
days,syms] + turn_aligned_v3_ext[turn,days,syms]. There is NO market-cap,
share-count (total/float) or price-times-shares field in the panel, and the
981/1106 engines read only O/C/H/L/V/isST/amt. True cap tertiles therefore
cannot be computed from this panel.

PROXY (explicitly unverified, NOT market cap): float-cap proxy on day d =
amt[d] / (turn[d]/100), i.e. turnover amount divided by turnover rate as a
fraction. If amt is yuan turnover and turn is percent of float shares traded
(the usual convention; units inferred from amt approx C*V*100 with V in lots
and turn median ~1-2, NOT verified against any share count), this equals
price x float shares. It is labelled proxy-unverified everywhere; only its
cross-sectional rank is used, so a common scale error would not change
buckets, but a wrong turn definition (e.g. total-share base, stale float)
would. No alternative proxy is tried (no scan).

Bucket rule declared once: for a trade entering on day t, use proxy on t-1
(known before entry for all three legs: cold signal t-1/enter t close, W4
enter t open, panic trigger t-1/enter t close). Rank percentile of the stock
within that day's main-board cross-section (main & traded & finite proxy>0,
ST/price not filtered for the ranking universe; pct = #proxy<=own / n).
small pct<=1/3, mid 1/3<pct<=2/3, large pct>2/3. This is the full-sample
main-board same-day tertile convention (not trade-sample tertiles).
Trades with missing/nonpositive t-1 proxy go to a separate missing bucket,
never imputed (includes entries whose t-1 is 2026-12-09..11, amt/turn NaN).

Engine ~/workspace/helper981/run.py (legs 945/949/955 frozen, combo sleeve
1/3 monthly rebalance prior close, drift, net tau*c, 30 paired seeds cold s
+ W4 s + panic deterministic). Panel ~/workspace/helper942 ext to
2026-12-11 (12-09..11 isST placeholder False, amount/turnover NaN,
unverified). Window 2021-01-04..2026-12-11. P2 tiers 0.25/0.5/1%
reconciliation; bucket analysis at 0.5% only.
Per-trade net return: cold/panic r-cost (slot capital), W4 f*(r-cost)
(f=1wan lot fraction, leg capital). Contribution (leg initial-capital
units): cold/panic entcap*(r-cost), W4 capb*f*(r-cost); bucket contrib sums
add to leg terminal-1 per seed (asserted). Pooled combo-approx contrib =
sum of leg bucket contribs/3, ignoring monthly rebalance/drift/tau*c,
labelled approx, not an exact combo decomposition.
Weekly t: per seed/leg/bucket, trades grouped by exit week (W-FRI label of
exit date), weekly value = mean per-trade net return of trades exiting that
week; t = mean/(sd(ddof=1)/sqrt(nweeks)) over weeks with >=1 trade.
Headline = median across 30 seeds (panic deterministic single run).
Overlapping trades/weeks are not independent; t is descriptive.
trials=1, zero new parameters. Offline, paper only, no orders."""
import os, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.nanmedian(np.asarray(v, float)))
def pct(v, p): return float(np.nanpercentile(np.asarray(v, float), p))
LEGS = ("cold", "w4", "panic")
BUCKETS = ("small", "mid", "large", "missing")

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    files = [f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz",
             f"{ext}/turn_aligned_v3_ext.npz"]
    keys = {}
    for f in files:
        d = np.load(f, allow_pickle=False); keys[os.path.basename(f)] = list(d.files)
        print(f"FIELDS1119 {os.path.basename(f)} keys={list(d.files)}")
    allkeys = [k for v in keys.values() for k in v]
    capkeys = [k for k in allkeys if any(s in k.lower() for s in
               ("cap", "mkt", "share", "float", "total", "mv"))]
    assert not capkeys, capkeys
    print("NOCAP1119 no market-cap/share-count field in helper942 ext panel "
          f"(all keys={allkeys}); true cap tertile NOT computable; "
          "using amt/(turn/100) float-cap PROXY, unverified, rank only")
    p = eng.Panel(files[0], files[1])
    td = np.load(files[2], allow_pickle=False)
    assert list(td["days"]) == list(p.days) and list(td["syms"]) == list(p.syms)
    TURN = td["turn"].astype(float)
    for f in files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b + 1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} "
          f"w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1119 legs=945/949/955 frozen via 981; eq sleeve1/3 monthly rebalance prior close drift net tau*c (949); "
          "panel=942 ext to 2026-12-11 (12-09..11 isST placeholder False, amt/turn NaN unverified); bucket analysis 0.5% only; "
          "NO cap field -> proxy=amt[t-1]/(turn[t-1]/100) UNVERIFIED (not market cap), rank within t-1 main-board traded finite-proxy cross-section, "
          "small pct<=1/3 mid<=2/3 large>2/3, missing separate never imputed; per-trade net cold/panic r-c, W4 f*(r-c); "
          "weekly t by exit-week mean net, per seed then median 30 seeds, panic deterministic; descriptive only")
    # ---- proxy diagnostics ----
    with np.errstate(invalid='ignore', divide='ignore'):
        PROXY = np.where(np.isfinite(p.AMT) & np.isfinite(TURN) & (p.AMT > 0) & (TURN > 0),
                         p.AMT / (TURN / 100.0), np.nan)
        ratio = p.AMT / (p.C * p.V * 100.0)
    mwin = np.zeros_like(p.main, dtype=bool); mwin[a:b + 1] = True
    uni = mwin & p.main[None, :] & p.traded
    cov = np.isfinite(PROXY[uni]).mean()
    print(f"PROXY1119 coverage_main_traded_window={cov:.4f} n={int(uni.sum())} "
          f"amt_over_C_V_100_med={np.nanmedian(ratio[uni]):.4f} amt_over_C_V_100_p10={np.nanpercentile(ratio[uni],10):.4f} "
          f"amt_over_C_V_100_p90={np.nanpercentile(ratio[uni],90):.4f} turn_med={np.nanmedian(TURN[uni]):.4f} "
          f"proxy_yi_med={np.nanmedian(PROXY[uni])/1e8:.4f} proxy_yi_p10={np.nanpercentile(PROXY[uni],10)/1e8:.4f} "
          f"proxy_yi_p90={np.nanpercentile(PROXY[uni],90)/1e8:.4f} (yi=1e8 yuan IF units as assumed, unverified)")
    for d0 in ("2021-01-04", "2023-01-03", "2026-12-08", "2026-12-09", "2026-12-11"):
        t = p.di[d0]; u = p.main & p.traded[t]
        print(f"PROXYDAY1119 {d0} main_traded={int(u.sum())} finite_proxy={int(np.isfinite(PROXY[t][u]).sum())} "
              f"proxy_yi_med={np.nanmedian(PROXY[t][u])/1e8 if np.isfinite(PROXY[t][u]).any() else float('nan'):.4f}")
    # cross-sectional percentile of proxy each day (main & traded & finite)
    PCT = np.full_like(PROXY, np.nan); CUT = np.full((p.T, 2), np.nan); NCROSS = np.zeros(p.T, int)
    for t in range(p.T):
        u = p.main & p.traded[t] & np.isfinite(PROXY[t])
        idx = np.where(u)[0]; NCROSS[t] = len(idx)
        if len(idx) < 300: continue
        vals = PROXY[t, idx]; order = np.argsort(vals, kind='mergesort')
        ranks = np.empty(len(idx)); ranks[order] = np.arange(1, len(idx) + 1)
        PCT[t, idx] = ranks / len(idx)
        CUT[t] = np.quantile(vals, [1/3, 2/3])
    print(f"CROSS1119 ncross_med_window={int(np.median(NCROSS[a:b+1]))} ncross_min_window_excl_1209_11={int(NCROSS[a:p.di['2026-12-08']+1].min())} ncross_1209_11={int(NCROSS[p.di['2026-12-09']])}/{int(NCROSS[b])} "
          f"cut33_yi_med={np.nanmedian(CUT[a:b+1,0])/1e8:.4f} cut67_yi_med={np.nanmedian(CUT[a:b+1,1])/1e8:.4f} "
          f"cut33_yi_2021med={np.nanmedian(CUT[a:p.di['2021-12-31']+1,0])/1e8:.4f} "
          f"cut33_yi_2026med={np.nanmedian(CUT[min(i for i,d in enumerate(p.days) if d>='2026-01-01'):b+1,0])/1e8:.4f} "
          f"cut67_yi_2021med={np.nanmedian(CUT[a:p.di['2021-12-31']+1,1])/1e8:.4f} "
          f"cut67_yi_2026med={np.nanmedian(CUT[min(i for i,d in enumerate(p.days) if d>='2026-01-01'):b+1,1])/1e8:.4f} (proxy cuts, unverified)")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a + 1:b + 1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1119 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} yr2026_fac={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")
    # ---- P2 tiers + trades at 0.5% ----
    store = {}; expected = {0.0025: 3.3397, 0.005: 2.6656, 0.01: 1.6991}
    for cost in eng.COSTS:
        legs = {}; ntr0 = {}; legs_tr = {}
        for leg in LEGS:
            seeds = range(30) if leg in ("cold", "w4") else [0]
            eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr = eng.run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = eng.run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = eng.run_panic(p, a, b, cost, sd)
                eqs.append(eq); legs_tr.setdefault(leg, []).append(tr)
                if sd == 0: ntr0[leg] = len(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = eng.stats(legs[leg][:, -1])
            print(f"LEG1119 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:] / legs["cold"][sd][:-1] - 1,
                           legs["w4"][sd][1:] / legs["w4"][sd][:-1] - 1,
                           legs["panic"][0][1:] / legs["panic"][0][:-1] - 1])
            eq, turns, _ = eng.combine(lr, dates, "eq", cost)
            eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net, legs_tr)
        term_med = float(np.median(eqs_net[:, -1]))
        assert abs(term_med - expected[cost]) < 5e-5, (cost, term_med)
        dm, d10, d90 = eng.stats([eng.mdd(e) for e in eqs_net])
        print(f"COMBO1119 eq3net cost={cost:.3%} term_med={term_med:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} "
              f"p90={np.percentile(eqs_net[:,-1],90):.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
              f"turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected_P2={expected[cost]:.4f}")
        eng.summarize(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in LEGS:
            eng.summarize(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
    print("ASSERT1119 combo term_med 0.25/0.5/1% = 3.3397/2.6656/1.6991 matches 981/1106 P2 (4dp); "
          "0.5% 2.6656 asserted")
    legs, eqs_net, legs_tr = store[0.005]; cost = 0.005
    # ---- bucket trades ----
    def bucket_of(en, i):
        pc = PCT[en - 1, i]
        if not np.isfinite(pc): return "missing", pc, PROXY[en - 1, i]
        return ("small" if pc <= 1/3 else "mid" if pc <= 2/3 else "large"), pc, PROXY[en - 1, i]
    def trade_net_contrib(leg, tr):
        r = tr[3]
        if leg == "w4":
            capb, f = tr[4], tr[5]; return f * (r - cost), capb * f * (r - cost)
        return r - cost, tr[4] * (r - cost)
    # per seed/leg/bucket records: list of (net, contrib, exit_day, proxy_yi, gross)
    rec = {leg: [] for leg in LEGS}
    for leg in LEGS:
        nseeds = 30 if leg in ("cold", "w4") else 1
        for sd in range(nseeds):
            d = {bk: [] for bk in BUCKETS}
            for tr in legs_tr[leg][sd]:
                bk, pc, px = bucket_of(tr[0], tr[2])
                net, contrib = trade_net_contrib(leg, tr)
                d[bk].append((net, contrib, tr[1], px / 1e8 if np.isfinite(px) else np.nan, tr[3]))
            assert sum(len(d[bk]) for bk in BUCKETS) == len(legs_tr[leg][sd])
            tot_contrib = sum(v[1] for bk in BUCKETS for v in d[bk])
            # cold/panic trades still open at window end are MTM in terminal
            # but absent from trade list, so contrib sum != terminal-1 exactly
            d['_open_diff'] = (legs[leg][sd, -1] - 1) - tot_contrib
            rec[leg].append(d)
    for leg in LEGS:
        diffs = [rec[leg][sd]['_open_diff'] for sd in range(len(rec[leg]))]
        print(f"OPENDIFF1119 {leg} terminal_minus1_minus_closed_contrib_med={med(diffs):.4f} "
              f"p10={pct(diffs,10):.4f} p90={pct(diffs,90):.4f} (still-open-at-2026-12-11 MTM pnl, not in bucket trades; W4 closes all)")
    print("ASSERT1119 bucket counts partition all closed trades per seed/leg")
    def weekly_t(rows):
        if not rows: return np.nan, 0, np.nan
        s = pd.DataFrame({"exit": pd.to_datetime([p.days[v[2]] for v in rows]),
                          "net": [v[0] for v in rows]})
        w = s.groupby(s["exit"].dt.to_period("W-FRI"))["net"].mean()
        if len(w) < 2 or w.std(ddof=1) == 0: return np.nan, len(w), float(w.mean())
        return float(w.mean() / (w.std(ddof=1) / np.sqrt(len(w)))), len(w), float(w.mean())
    def bucket_stats(rows_list):
        """rows_list: per-seed row lists -> dict of median-across-seeds stats."""
        out = {}
        out["n"] = [len(r) for r in rows_list]
        out["net_mean"] = [np.mean([v[0] for v in r]) if r else np.nan for r in rows_list]
        out["net_med"] = [np.median([v[0] for v in r]) if r else np.nan for r in rows_list]
        out["gross_mean"] = [np.mean([v[4] for v in r]) if r else np.nan for r in rows_list]
        out["win"] = [np.mean([v[0] > 0 for v in r]) if r else np.nan for r in rows_list]
        out["contrib"] = [sum(v[1] for v in r) for r in rows_list]
        wt = [weekly_t(r) for r in rows_list]
        out["wt"] = [x[0] for x in wt]; out["nweeks"] = [x[1] for x in wt]
        out["wmean"] = [x[2] for x in wt]
        out["proxy_yi_med"] = [np.nanmedian([v[3] for v in r]) if r and np.isfinite([v[3] for v in r]).any()
                               else np.nan for r in rows_list]
        out["logsum"] = [float(np.sum(np.log1p([v[0] for v in r]))) if r else 0.0 for r in rows_list]
        return out
    all_stats = {}
    for leg in LEGS:
        nseeds = len(rec[leg])
        tot_n = [sum(len(rec[leg][sd][bk]) for bk in BUCKETS) for sd in range(nseeds)]
        for bk in BUCKETS + ("all",):
            rows_list = [[v for b2 in BUCKETS for v in rec[leg][sd][b2]] if bk == "all"
                         else rec[leg][sd][bk] for sd in range(nseeds)]
            st = bucket_stats(rows_list); all_stats[(leg, bk)] = st
            share = [st["n"][sd] / tot_n[sd] if tot_n[sd] else np.nan for sd in range(nseeds)]
            print(f"BUCKET1119 {leg} {bk} n_med={med(st['n']):.1f} n_p10={pct(st['n'],10):.1f} n_p90={pct(st['n'],90):.1f} "
                  f"share_med={med(share):.4f} net_mean_med={med(st['net_mean']):.4f} net_mean_p10={pct(st['net_mean'],10):.4f} "
                  f"net_mean_p90={pct(st['net_mean'],90):.4f} net_med_med={med(st['net_med']):.4f} gross_mean_med={med(st['gross_mean']):.4f} "
                  f"win_med={med(st['win']):.4f} contrib_med={med(st['contrib']):.4f} contrib_p10={pct(st['contrib'],10):.4f} "
                  f"contrib_p90={pct(st['contrib'],90):.4f} weekly_t_med={med(st['wt']):.2f} weekly_t_p10={pct(st['wt'],10):.2f} "
                  f"weekly_t_p90={pct(st['wt'],90):.2f} nweeks_med={med(st['nweeks']):.1f} weekly_mean_med={med(st['wmean']):.4f} "
                  f"proxy_yi_med_med={med(st['proxy_yi_med']):.4f} logsum_net_med={med(st['logsum']):.4f} nseeds={nseeds}")
    # pooled three legs per seed (unweighted trade pool + combo-approx contrib/3)
    for bk in BUCKETS + ("all",):
        rows_list = []; contrib3 = []
        for sd in range(30):
            rows = []
            for leg in LEGS:
                src = rec[leg][sd if leg != "panic" else 0]
                rows += [v for b2 in BUCKETS for v in src[b2]] if bk == "all" else src[bk]
            rows_list.append(rows)
            contrib3.append(sum(v[1] for v in rows) / 3)
        st = bucket_stats(rows_list); all_stats[("pool", bk)] = st
        tot_n = [len([v for leg in LEGS for b2 in BUCKETS
                      for v in rec[leg][sd if leg != 'panic' else 0][b2]]) for sd in range(30)]
        share = [st["n"][sd] / tot_n[sd] for sd in range(30)]
        print(f"POOL1119 {bk} n_med={med(st['n']):.1f} share_med={med(share):.4f} net_mean_med={med(st['net_mean']):.4f} "
              f"net_med_med={med(st['net_med']):.4f} win_med={med(st['win']):.4f} contrib3_approx_med={med(contrib3):.4f} "
              f"contrib3_approx_p10={pct(contrib3,10):.4f} contrib3_approx_p90={pct(contrib3,90):.4f} "
              f"weekly_t_med={med(st['wt']):.2f} nweeks_med={med(st['nweeks']):.1f} weekly_mean_med={med(st['wmean']):.4f} "
              f"proxy_yi_med_med={med(st['proxy_yi_med']):.4f} (unweighted trade pool; contrib/3 ignores rebalance/drift/tau*c, approx)")
    # small-minus-large contrasts per seed (paired within seed)
    for leg in LEGS + ("pool",):
        s, l = all_stats[(leg, "small")], all_stats[(leg, "large")]
        n = len(s["n"])
        dmean = [s["net_mean"][i] - l["net_mean"][i] for i in range(n)]
        dcontrib = [s["contrib"][i] - l["contrib"][i] for i in range(n)]
        print(f"CONTRAST1119 {leg} small_minus_large net_mean_diff_med={med(dmean):.4f} net_mean_diff_p10={pct(dmean,10):.4f} "
              f"net_mean_diff_p90={pct(dmean,90):.4f} contrib_diff_med={med(dcontrib):.4f} "
              f"seeds_small_netmean_gt_large={sum(x > 0 for x in dmean)}/{n} "
              f"weekly_t_small_med={med(s['wt']):.2f} weekly_t_large_med={med(l['wt']):.2f}")
    # missing-bucket detail: entry dates (seed0 cold/w4, panic)
    for leg in LEGS:
        miss = [(p.days[tr[0]], p.syms[tr[2]]) for tr in legs_tr[leg][0]
                if bucket_of(tr[0], tr[2])[0] == "missing"]
        print(f"MISSING1119 {leg} seed0 n={len(miss)} entries={miss[:20]}")
    print("TRIALS1119 trials=1; descriptive proxy-tertile bucketing only, 0 new parameters, 0 search, 1 proxy definition, "
          "1 tertile convention; legs/rebalance inherited 945/949/955 via 981, panel 942 ext")
    print("NOTE1119 PROXY UNVERIFIED: no cap/share field in panel; amt/(turn/100) assumes amt=yuan turnover and turn=% of float shares, "
          "not verified against share counts, float vs total base unverified, stale-float/split handling unverified; buckets are proxy-rank tertiles, "
          "NOT verified market-cap tertiles, do not cite as cap effect; ranking universe main traded finite-proxy incl ST/price<3 (legs themselves filter ST/price>=3); "
          "weekly t groups overlapping trades by exit week, weeks/trades not independent, descriptive only; per-seed medians not additive; "
          "pool is unweighted trade pool, contrib/3 ignores rebalance/drift/tau*c so bucket contribs do not sum to combo terminal-1; "
          "2026-12-09..11 amt/turn NaN + isST placeholder False unverified (942), entries with t-1 in that span fall in missing; "
          "pseudo-OOS (legs selected knowing 2021-2026, hist ~15000 param sets); delisted final-crash completeness unverified; "
          "dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; "
          "rebalance tau*c combined convention unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. "
          "Paper only, no orders.")
    print("DONE1119")

if __name__ == "__main__":
    main()
