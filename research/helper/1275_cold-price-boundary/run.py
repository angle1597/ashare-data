#!/usr/bin/env python3
"""1275 cold-pool price-floor boundary: no-floor / >=3 (anchor) / >=4 / >=5.

Frozen cold v2 = 62 maskA: main-board 3446 incl delisted, PIT isST excl,
listed>=120d, bad60==0; elig-internal r20 pct>0.6 & off60 pct<=0.2 &
amt20 pct<=0.2; gate t-1 (main-board EW>MA20), entry t close, 8 slots
hold10 close sell, sealed limit-up excl / limit-down & suspension defer,
pool>free slots random pick (981 run_cold). Window 2021-01-04..2026-12-11,
30 seeds, costs 0.25/0.5/1%. Panel 942 ext (2026-12-09..11 isST placeholder
False, amount missing, unverified).

Price floor sits INSIDE elig (981 Panel.build: Cf>=3), so changing the floor
changes elig composition AND the r20/off60/amt20 percentile pools: percentiles
are recomputed inside the modified elig for every grid (declared caliber;
this is not a pure post-filter on the anchor maskA). Rebuild below copies
981 Panel.build intermediate quantities verbatim (bad60/amt20/r20/off60/nhist)
and only replaces the Cf>=3 term; asserted: floor=3 elig & maskA identical
to the original Panel over the full panel, and seed0 eq/trades identical.
No-floor grid = Cf>=0 (no price term); actual min signal-day price reported.
<3 contribution in no-floor grid: closed trades split by signal-day (t-1)
Cf<3 (the elig判定 price), entry-day Cf<3 share also reported.
Paired diff vs anchor = same seed index; RNG stream diverges once pools
differ, pairing is nominal only. Highest grid is NOT selected as a rule;
frozen >=3 unchanged. trials = 4 grids (+ historical ~15000 param sets).
Paper only, no orders. Offline: reads local npz only."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, mdd, stats, weekly_log

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a, b = p.di["2021-01-04"], p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} nret={len(ret_dates)}")

    # ---- intermediates verbatim from 981 Panel.build ----
    C, H, V, Cf = p.C, p.H, p.V, p.Cf
    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
    bad60 = rsum(p.bad, 61)
    AMTc = np.where(p.traded, Cf*np.nan_to_num(V), 0.0)
    amt20 = rsum(AMTc, 20)/20
    r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
    from numpy.lib.stride_tricks import sliding_window_view as sw
    Hf = np.where(np.isfinite(H), H, Cf)
    hi60 = np.full_like(C, np.nan)
    if p.T >= 60: hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
    off60 = Cf/hi60-1; nhist = np.cumsum(p.traded, 0)
    assert np.array_equal(np.nan_to_num(r20), np.nan_to_num(p.r20)), "r20 rebuild differs"

    def build_mask(floor):
        elig = p.main & p.traded & (nhist >= 120) & (Cf >= floor) & (~p.ISST) & (bad60 == 0) \
               & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
        def pct(x, el):
            P_ = np.full_like(x, np.nan)
            for t in range(p.T):
                idx = np.where(el[t])[0]
                if len(idx) < 300: continue
                o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
            return P_
        pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
        return elig, elig & (pr > 0.6) & (po <= 0.2) & (pa <= 0.2)

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    def curve_stats(name, eqs):
        eqs = np.array(eqs); rets = eqs[:, 1:]/eqs[:, :-1]-1
        tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
        seg = {nm: float(np.median([np.prod(1+rets[k, m]) for k in range(len(eqs))]))
               for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
        yrs = {y: float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in range(2021, 2027)}
        ts, te = [], []
        for k in range(len(eqs)):
            lw = weekly_log(eqs[k], dates)
            ts.append(lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw))))
            df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
            diff = (df.iloc[:, 0]-df.iloc[:, 1]).values
            te.append(diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff))))
        med = np.median(eqs, axis=0); r = med[1:]/med[:-1]-1
        roll = {f"{y0}-{y0+1}": float(np.prod(1+r[(ret_yrs >= y0) & (ret_yrs <= y0+1)])) for y0 in range(2021, 2025)}
        print(f"CURVE1275 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} min={eqs[:,-1].min():.4f} max={eqs[:,-1].max():.4f} "
              f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
              + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
              + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
              + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
        return eqs

    orig_elig, orig_mask = p.elig.copy(), p.maskA.copy()
    floors = [(0.0, "nofloor"), (3.0, "ge3_anchor"), (4.0, "ge4"), (5.0, "ge5")]
    store = {}; masks = {}
    for floor, name in floors:
        elig, mask = build_mask(floor)
        masks[name] = (elig, mask)
        if floor == 3.0:
            assert np.array_equal(elig, orig_elig), "floor3 elig differs from original"
            assert np.array_equal(mask, orig_mask), "floor3 maskA differs from original"
            print(f"ASSERT1275 floor3 elig identical cells={int(elig.sum())} maskA identical cells={int(mask.sum())} (full panel)")
        # pool thickness, signal days a-1..b-2 (entries a..b-1)
        sig = slice(a-1, b-1)
        elig_day = elig[sig].sum(1); mask_day = mask[sig].sum(1)
        pool_sizes, gate_days = [], 0
        for t in range(a, b):
            if p.above[t-1]:
                gate_days += 1
                cand = np.where(mask[t-1] & p.traded[t] & ~p.luS[t])[0]
                pool_sizes.append(len(cand))
        pool_sizes = np.array(pool_sizes, float)
        inter = int((mask[sig] & orig_mask[sig]).sum()); union = int((mask[sig] | orig_mask[sig]).sum())
        sig_prices = Cf[sig][mask[sig]]
        print(f"POOL1275 {name} floor={floor:g} elig_cells_sig={int(elig[sig].sum())} elig_per_day_mean={elig_day.mean():.1f} "
              f"mask_cells_sig={int(mask[sig].sum())} mask_per_day_mean={mask_day.mean():.2f} mask_per_day_med={np.median(mask_day):.1f} "
              f"gate_days={gate_days} cand_pool_mean={pool_sizes.mean():.2f} cand_pool_med={np.median(pool_sizes):.1f} "
              f"cand_pool_max={int(pool_sizes.max())} cand_pool_zero_days={int((pool_sizes==0).sum())} "
              f"cand_pool_ge8_share={(pool_sizes>=8).mean():.4f} "
              f"mask_price_min={sig_prices.min():.2f} mask_price_p10={np.percentile(sig_prices,10):.2f} "
              f"mask_price_med={np.median(sig_prices):.2f} mask_frac_lt3={(sig_prices<3).mean():.4f} "
              f"mask_frac_lt5={(sig_prices<5).mean():.4f} "
              f"vs_anchor_mask_inter={inter} vs_anchor_mask_union={union} jaccard={inter/union:.4f} "
              f"anchor_cells_kept_share={inter/int(orig_mask[sig].sum()):.4f}")
        p.elig, p.maskA = elig, mask
        for cost in (0.0025, 0.005, 0.01):
            eqs, ntrs = [], []
            for sd in range(30):
                eq, tr = run_cold(p, a, b, cost, sd)
                eqs.append(eq); ntrs.append(len(tr))
            store[(name, cost)] = curve_stats(f"{name} cost={cost:.3%}", eqs)
            print(f"NTR1275 {name} cost={cost:.3%} closed_med={np.median(ntrs):.1f} min={min(ntrs)} max={max(ntrs)} seed0={ntrs[0]}")
    p.elig, p.maskA = orig_elig, orig_mask

    term_anchor = float(np.median(store[("ge3_anchor", 0.005)][:, -1]))
    print(f"ANCHOR1275 ge3 cost=0.500% term_med={term_anchor:.4f} expected~1.9978 diff={term_anchor-1.9978:+.4f}")
    assert abs(term_anchor - 1.9978) < 5e-4
    for name, old in (("ge4", 1.8234), ("ge5", 2.0684)):
        tm = float(np.median(store[(name, 0.005)][:, -1]))
        print(f"OLD1027 {name} cost=0.500% term_med_now={tm:.4f} old1027={old:.4f} diff={tm-old:+.4f} "
              f"(1027 panel/engine caliber unverified here; direction only)")

    # paired diff vs anchor (same seed index, nominal pairing)
    for name in ("nofloor", "ge4", "ge5"):
        for cost in (0.0025, 0.005, 0.01):
            d = store[(name, cost)][:, -1] - store[("ge3_anchor", cost)][:, -1]
            lr = np.log(store[(name, cost)][:, -1]/store[("ge3_anchor", cost)][:, -1])
            print(f"PAIR1275 {name}_minus_anchor cost={cost:.3%} diff_med={np.median(d):+.4f} "
                  f"diff_p10={np.percentile(d,10):+.4f} diff_p90={np.percentile(d,90):+.4f} "
                  f"logratio_med={np.median(lr):+.4f} seeds_pos={int((d>0).sum())}/30")

    # ---- <3 contribution inside no-floor grid (0.5%, meta trades) ----
    elig_nf, mask_nf = masks["nofloor"]
    p.elig, p.maskA = elig_nf, mask_nf
    per_seed = []
    for sd in range(30):
        eq, tr = run_cold(p, a, b, 0.005, sd)
        assert abs(eq[-1] - store[("nofloor", 0.005)][sd, -1]) < 1e-12
        rows = []
        for ent, ex, i, g, entcap in tr:
            rows.append((Cf[ent-1, i] < 3, Cf[ent, i] < 3, g, entcap, int(p.days[ent][:4])))
        tot_c = sum(r[3]*(r[2]-0.005) for r in rows)
        d = {}
        for lab, sel in (("lt3", [r for r in rows if r[0]]), ("ge3", [r for r in rows if not r[0]])):
            g = np.array([r[2] for r in sel]) if sel else np.array([np.nan])
            d[lab] = dict(n=len(sel), share=len(sel)/len(rows),
                          gmean=float(np.nanmean(g)), gmed=float(np.nanmedian(g)),
                          win=float(np.nanmean(g > 0.005)),
                          contrib=sum(r[3]*(r[2]-0.005) for r in sel)/tot_c if tot_c != 0 else np.nan,
                          eqwshare=sum(r[2]-0.005 for r in sel)/sum(r[2]-0.005 for r in rows))
        d["entry_lt3_share"] = np.mean([r[1] for r in rows])
        d["n_all"] = len(rows)
        per_seed.append((d, rows))
    p.elig, p.maskA = orig_elig, orig_mask
    for lab in ("lt3", "ge3"):
        def med(k): return float(np.median([d[lab][k] for d, _ in per_seed]))
        def pc(k, qq): return float(np.percentile([d[lab][k] for d, _ in per_seed], qq))
        print(f"LT3_1275 {lab} n_med={med('n'):.1f} n_p10={pc('n',10):.1f} n_p90={pc('n',90):.1f} "
              f"share_med={med('share'):.4f} share_p10={pc('share',10):.4f} share_p90={pc('share',90):.4f} "
              f"gross_mean_med={med('gmean'):.4f} gross_mean_p10={pc('gmean',10):.4f} gross_mean_p90={pc('gmean',90):.4f} "
              f"gross_med_med={med('gmed'):.4f} win_med={med('win'):.4f} "
              f"contrib_share_med={med('contrib'):.4f} contrib_p10={pc('contrib',10):.4f} contrib_p90={pc('contrib',90):.4f} "
              f"eqw_share_med={med('eqwshare'):.4f}")
    print(f"LT3_1275 entryday_lt3_share_med={np.median([d['entry_lt3_share'] for d,_ in per_seed]):.4f} "
          f"closed_all_med={np.median([d['n_all'] for d,_ in per_seed]):.1f}")
    allrows = [r for _, rows in per_seed for r in rows]
    for y in range(2021, 2027):
        sub = [r for r in allrows if r[4] == y]; lt = [r for r in sub if r[0]]
        g_lt = np.array([r[2] for r in lt]) if lt else np.array([np.nan])
        g_ge = np.array([r[2] for r in sub if not r[0]]) if len(sub) > len(lt) else np.array([np.nan])
        print(f"LT3YEAR1275 {y} n_per_seed={len(sub)/30:.1f} lt3_n_per_seed={len(lt)/30:.1f} "
              f"lt3_share={len(lt)/len(sub) if sub else float('nan'):.4f} "
              f"lt3_gmean={np.nanmean(g_lt):.4f} lt3_win={np.nanmean(g_lt>0.005):.4f} "
              f"ge3_gmean={np.nanmean(g_ge):.4f} ge3_win={np.nanmean(g_ge>0.005):.4f}")

    # ---- slot-trapping diagnostics (0.5%): entries/unclosed/hold-days per floor ----
    def run_cold_meta(mask, cost, seed):
        """981 run_cold verbatim + entry log (incl unclosed at b)."""
        rng = np.random.default_rng(seed); K = 8
        cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
        eq = np.zeros(b-a+1); trades = []; entries = []
        for t in range(a, b+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                    r = p.P[t, i]/p.P[ent[j], i]-1; cap[j] *= (1+r-cost)
                    trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
            if t < b and p.above[t-1]:
                cand = np.where(mask[t-1] & p.traded[t] & ~p.luS[t])[0]
                free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
                cl = [int(i) for i in cand if i not in held]
                if free and cl:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
                        entries.append((t, int(i)))
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
            eq[t-a] = v.sum()
        unclosed = [(ent[j], hold[j]) for j in range(K) if hold[j] >= 0]
        return eq, trades, entries, unclosed
    eq_m, tr_m, _, _ = run_cold_meta(orig_mask, 0.005, 0)
    eq_o, tr_o = run_cold(p, a, b, 0.005, 0)
    assert np.array_equal(eq_m, eq_o) and tr_m == tr_o, "meta engine differs at anchor seed0"
    print(f"ASSERT1275 meta_engine anchor seed0 eq+trades identical n={len(tr_o)}")
    for floor, name in floors:
        _, mask = masks[name]
        ents, uncs, holds, defers, unc_lt3, ent_lt3 = [], [], [], [], [], []
        hmean, hp90, hmax, hgt60, hgt250 = [], [], [], [], []
        for sd in range(30):
            eq, tr, entries, unclosed = run_cold_meta(mask, 0.005, sd)
            assert abs(eq[-1] - store[(name, 0.005)][sd, -1]) < 1e-12
            ents.append(len(entries)); uncs.append(len(unclosed))
            hd = np.array([x[1]-x[0] for x in tr], float)
            holds.append(np.median(hd)); defers.append((hd > 10).mean())
            hmean.append(hd.mean()); hp90.append(np.percentile(hd, 90)); hmax.append(hd.max())
            hgt60.append((hd > 60).mean()); hgt250.append((hd > 250).mean())
            unc_lt3.append(np.mean([Cf[e-1, i] < 3 for e, i in unclosed]) if unclosed else np.nan)
            ent_lt3.append(np.mean([Cf[e-1, i] < 3 for e, i in entries]))
        print(f"TRAP1275 {name} entries_med={np.median(ents):.1f} entries_min={min(ents)} entries_max={max(ents)} "
              f"unclosed_med={np.median(uncs):.1f} unclosed_max={max(uncs)} hold_days_med_of_med={np.median(holds):.1f} "
              f"hold_mean_med={np.median(hmean):.1f} hold_p90_med={np.median(hp90):.1f} hold_max_med={np.median(hmax):.1f} "
              f"hold_gt60_share_med={np.median(hgt60):.4f} hold_gt250_share_med={np.median(hgt250):.4f} "
              f"deferred_exit_share_med={np.median(defers):.4f} entry_lt3_share_med={np.median(ent_lt3):.4f} "
              f"unclosed_lt3_share_med={np.nanmedian(unc_lt3):.4f}")

    # controls: EW + random-elig at anchor caliber
    ew_rets = ew[1:]/ew[:-1]-1
    print(f"EW1275 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} "
          + " ".join(f"yr{y}={np.prod(1+ew_rets[ret_yrs==y]):.4f}" for y in range(2021, 2027))
          + f" seg21-23={np.prod(1+ew_rets[ret_yrs<=2023]):.4f} seg24-26={np.prod(1+ew_rets[ret_yrs>=2024]):.4f} "
          f"weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")
    eqs_rand = [run_cold(p, a, b, 0.005, sd, rand=True)[0] for sd in range(30)]
    curve_stats("rand_elig_anchor cost=0.500%", eqs_rand)

    print("TRIALS1275 trials=4 grids (nofloor/ge3/ge4/ge5 price floor inside elig, percentiles recomputed "
          "inside modified elig); boundary comparison only, highest grid NOT selected, frozen >=3 unchanged, "
          "no new filter/rule; maskA frozen (62), engine 981, panel 942 ext; "
          "historical ~15000 param-set selection bias not removed")
    print("NOTE1275 floor change alters elig composition and percentile pools, so grid diffs mix price "
          "exclusion with pool recomposition (jaccard vs anchor reported), not a pure price effect; "
          "paired-seed diff nominal (RNG stream diverges when pools differ); overlapping 10d holdings, "
          "weekly t descriptive; 2026-12-09..11 isST placeholder False/amount missing unverified; "
          "delisted final-crash completeness, dividend adjustment, slippage beyond fixed cost unverified; "
          "pseudo-OOS (rule selected knowing 2021-2026). Paper only, no orders, no passing candidate claimed.")
    print("DONE1275")

if __name__ == "__main__":
    main()
