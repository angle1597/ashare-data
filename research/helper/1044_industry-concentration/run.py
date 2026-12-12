#!/usr/bin/env python3
"""1044 industry concentration audit of the three main legs; descriptive only, trials=1.

INDUSTRY FIELD: NOT FOUND locally (checked 2026-12-12, offline, no web fetch):
panel npz fields are O/C/H/L/V/days/syms + isST/amt (+turn in third npz, unused);
~/workspace/18w-work/data/meta.csv cols code/name/ipoDate/outDate/type/status;
fin_bs cols code/pubDate/statDate/roeAvg/npMargin/gpMargin/netProfit/epsTTM/
MBRevenue/totalShare/liqaShare; data-3y csv cols date/code/symbol/OHLC/volume/
amount/prev_close/isST/turnover/source. No industry/sector mapping file found
under ~/workspace (filename + csv-header grep, agents/ tool-output excluded).
Industry distribution and max single-industry share are therefore UNVERIFIED /
not computable here. Proxies below are explicitly NOT industry:
 (1) code-segment distribution (exchange sh/sz x prefix 600/601/603/605 vs
     000/001/002/003) by trade count, holding-days and exposure-days;
 (2) single-name concentration: daily HHI (invested-normalized and leg-equity
     basis), max single-name share, pooled top-1/5/10 symbol share of
     exposure-days and holding-days, distinct symbols, repeat rate.
Engine imported from ~/workspace/helper981/run.py (945/949/955 frozen legs,
zero new parameters): cold_A 8 slots hold10 lag1 close (gate t-1); W4 prev-day
limit-up, no LU t-2, rp60<=0.5, open/prevclose in [0.96,0.97] buy open, sell
next close (LD defer), single ticket, 1wan lot fraction f; panic LD>=50,
3 slots hold10 t+1 close. Sleeve 1/3 monthly rebalance prior close, drift,
net tau*c (949). Panel 942 ext two npz to 2026-12-11 (12-09..11 isST
placeholder False, amount/turnover NaN, unverified). Main cost 0.5% for
concentration (trade selection identical across cost tiers except cap paths;
weights are MTM ratios). Holding day = entry..exit-1 close MTM (exit day the
engine books net-of-cost proceeds, position gone). Invested share = sum of
holding MTM / leg equity that day (cash = 1-invested, incl. idle slots and
W4 1-f remainder). Combo concentration = 1/3-sleeve approximation ignoring
intra-month drift/rebalance (declared), same symbol across legs aggregated.
Offline, local npz only. Paper only, no orders."""
import os, hashlib, warnings, importlib.util, collections
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events
combine, summarize, weekly_log, mdd, stats = h.combine, h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
SEGS = ["600","601","603","605","000","001","002","003"]
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def seg_of(sym): return sym[-6:][:3]
def exch_of(sym): return sym[:2]

def daily_holdings(p, leg, trades, a, b):
    """Return list over t=a..b of dict sym_idx -> MTM value (leg-equity units)."""
    days = [dict() for _ in range(b-a+1)]
    for tr in trades:
        en, x, i = tr[0], tr[1], tr[2]
        for t in range(en, min(x, b+1)):
            if leg == "cold": v = tr[4] * p.P[t, i] / p.P[en, i]
            elif leg == "panic": v = tr[4] * p.Cf[t, i] / p.Cf[en, i]
            else: v = tr[4] * tr[5] * p.Cf[t, i] / tr[6]  # capb*f*price ratio; f=0 -> 0
            if v > 0:
                d = days[t-a]; d[i] = d.get(i, 0.0) + float(v)
    return days

def conc_stats(day_dicts, eq, p):
    """Per-day concentration arrays + pooled symbol/segment aggregates."""
    nd = len(day_dicts)
    n_hold = np.zeros(nd); invested = np.zeros(nd); max_leg = np.zeros(nd)
    max_inv = np.full(nd, np.nan); hhi_inv = np.full(nd, np.nan); hhi_leg = np.zeros(nd)
    max_seg_inv = np.full(nd, np.nan); max_exch_inv = np.full(nd, np.nan)
    sym_exp = collections.Counter(); sym_days = collections.Counter()
    seg_exp = collections.Counter(); seg_days = collections.Counter()
    exch_exp = collections.Counter()
    for k, d in enumerate(day_dicts):
        if not d: continue
        vals = np.array(list(d.values())); tot = vals.sum()
        n_hold[k] = len(d); invested[k] = tot / eq[k]
        w_leg = vals / eq[k]; w_inv = vals / tot
        max_leg[k] = w_leg.max(); max_inv[k] = w_inv.max()
        hhi_inv[k] = float((w_inv**2).sum()); hhi_leg[k] = float((w_leg**2).sum())
        segw = collections.Counter(); exchw = collections.Counter()
        for i, v in d.items():
            sym = p.syms[i]
            sym_exp[sym] += v / eq[k]; sym_days[sym] += 1
            segw[seg_of(sym)] += v; exchw[exch_of(sym)] += v
            seg_exp[seg_of(sym)] += v / eq[k]; seg_days[seg_of(sym)] += 1
            exch_exp[exch_of(sym)] += v / eq[k]
        max_seg_inv[k] = max(segw.values()) / tot
        max_exch_inv[k] = max(exchw.values()) / tot
    return dict(n_hold=n_hold, invested=invested, max_leg=max_leg, max_inv=max_inv,
                hhi_inv=hhi_inv, hhi_leg=hhi_leg, max_seg_inv=max_seg_inv,
                max_exch_inv=max_exch_inv, sym_exp=sym_exp, sym_days=sym_days,
                seg_exp=seg_exp, seg_days=seg_days, exch_exp=exch_exp)

def q(v, qs=(50, 10, 90)):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return [float(np.percentile(v, x)) for x in qs] if len(v) else [float('nan')]*len(qs)

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    print("INDUSTRY1044 field=NOT_FOUND panel_fields=O/C/H/L/V/days/syms+isST/amt meta_csv=code/name/ipoDate/outDate/type/status fin_bs=no_industry data3y=no_industry => industry_distribution_and_max_single_industry_share=UNVERIFIED_not_computable; proxies_below_are_code_segment_and_single_name_NOT_industry")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1044 descriptive concentration audit only, trials=1, 0 new params; engine helper981 (945/949/955 frozen); holding_day=entry..exit-1 close MTM; invested=sum holding MTM/leg equity (cash=1-invested incl idle slots + W4 1-f); HHI_inv=sum (holding/invested)^2, HHI_leg=sum (holding/leg equity)^2 cash excluded; segment=code prefix 600/601/603/605(sh) 000/001/002/003(sz) NOT industry; exposure_day=sum over days of holding/leg-equity (unit: equity-days); combo=1/3 sleeve approx ignoring drift/rebalance, same symbol aggregated; main cost 0.5%")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1044 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    # universe segment composition (reference, main-board 3446)
    uc = collections.Counter(seg_of(s) for s in p.syms)
    print("UNIVERSE1044 n=3446 " + " ".join(f"{s}={uc[s]}({uc[s]/3446:.4f})" for s in SEGS)
          + f" sh={sum(uc[s] for s in SEGS[:4])/3446:.4f} sz={sum(uc[s] for s in SEGS[4:])/3446:.4f}")
    store = {}
    for cost in COSTS:
        legs = {}; legs_tr = {}
        for leg in ("cold", "w4", "panic"):
            seeds = range(30) if leg in ("cold", "w4") else [0]; eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr = run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = run_panic(p, a, b, cost, sd)
                eqs.append(eq); legs_tr.setdefault(leg, []).append(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = stats(legs[leg][:, -1])
            print(f"LEG1044 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost); eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net, legs_tr)
        print(f"COMBO1044 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        if cost == 0.005:
            summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"): summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    legs, eqs_net, legs_tr = store[0.005]
    # anchors vs 1005
    assert abs(np.median(eqs_net[:, -1]) - 2.6656) < 5e-5
    assert abs(np.median(legs["cold"][:, -1]) - 1.9978) < 5e-5
    assert abs(np.median(legs["w4"][:, -1]) - 3.4146) < 5e-5
    assert abs(legs["panic"][0, -1] - 2.2082) < 5e-5
    assert (len(legs_tr["cold"][0]), len(legs_tr["w4"][0]), len(legs_tr["panic"][0])) == (687, 158, 120)
    print(f"ASSERT1044 combo_term_med={np.median(eqs_net[:,-1]):.4f} cold={np.median(legs['cold'][:,-1]):.4f} w4={np.median(legs['w4'][:,-1]):.4f} panic={legs['panic'][0,-1]:.4f} ntr_seed0=687/158/120 match1005")

    # ---- concentration per leg (0.5%) ----
    leg_daily = {}  # leg -> per-seed day_dicts (for combo)
    for leg in ("cold", "w4", "panic"):
        nseeds = 30 if leg in ("cold", "w4") else 1
        per_seed = []; leg_daily[leg] = []
        pool_sym_exp = collections.Counter(); pool_sym_days = collections.Counter()
        pool_seg_exp = collections.Counter(); pool_seg_days = collections.Counter()
        pool_exch_exp = collections.Counter(); trade_seg = collections.Counter()
        n_trades = 0; f0 = 0
        yr_seg_exp = {y: collections.Counter() for y in range(2021, 2027)}
        for sd in range(nseeds):
            trs = legs_tr[leg][sd]; n_trades += len(trs)
            for tr in trs:
                trade_seg[seg_of(p.syms[tr[2]])] += 1
                if leg == "w4" and tr[5] == 0: f0 += 1
            dd = daily_holdings(p, leg, trs, a, b); leg_daily[leg].append(dd)
            cs = conc_stats(dd, legs[leg][sd], p); per_seed.append(cs)
            pool_sym_exp.update(cs['sym_exp']); pool_sym_days.update(cs['sym_days'])
            pool_seg_exp.update(cs['seg_exp']); pool_seg_days.update(cs['seg_days'])
            pool_exch_exp.update(cs['exch_exp'])
            for k, d in enumerate(dd):
                y = int(dates[k][:4])
                for i, v in d.items(): yr_seg_exp[y][seg_of(p.syms[i])] += v / legs[leg][sd][k]
        assert all(np.nanmax(cs['invested']) <= 1.0001 for cs in per_seed)
        def seed_med(key):  # median across seeds of per-seed median over holding days only
            return float(np.median([np.nanmedian(cs[key][cs['n_hold']>0]) for cs in per_seed]))
        def seed_med_p90(key):
            return float(np.median([np.nanpercentile(cs[key][cs['n_hold']>0], 90) for cs in per_seed]))
        def seed_max(key):
            return float(np.nanmax([np.nanmax(cs[key]) for cs in per_seed]))
        hold_days_frac = float(np.median([np.mean(cs['n_hold'] > 0) for cs in per_seed]))
        nh = q(np.concatenate([cs['n_hold'][cs['n_hold'] > 0] for cs in per_seed]))
        inv_all = np.concatenate([cs['invested'] for cs in per_seed])
        print(f"CONC1044 {leg} nseeds={nseeds} trades_pooled={n_trades} trades_per_seed_med={n_trades/nseeds:.1f} w4_f0_trades={f0} "
              f"holding_day_frac_med={hold_days_frac:.4f} n_hold_on_holding_days_med={nh[0]:.1f} p10={nh[1]:.1f} p90={nh[2]:.1f} "
              f"invested_med_alldays={np.median(inv_all):.4f} invested_med_holdingdays={seed_med('invested'):.4f} cash_med_holdingdays={1-seed_med('invested'):.4f} "
              f"max_single_leg_med={seed_med('max_leg'):.4f} max_single_leg_p90med={seed_med_p90('max_leg'):.4f} max_single_leg_max={seed_max('max_leg'):.4f} "
              f"max_single_inv_med={seed_med('max_inv'):.4f} hhi_inv_med={seed_med('hhi_inv'):.4f} hhi_inv_p90med={seed_med_p90('hhi_inv'):.4f} hhi_inv_max={seed_max('hhi_inv'):.4f} "
              f"hhi_leg_med={seed_med('hhi_leg'):.4f} eff_n_inv_med={1/seed_med('hhi_inv'):.2f} "
              f"max_seg_inv_med={seed_med('max_seg_inv'):.4f} max_seg_inv_p90med={seed_med_p90('max_seg_inv'):.4f} max_seg_inv_max={seed_max('max_seg_inv'):.4f} "
              f"max_exch_inv_med={seed_med('max_exch_inv'):.4f}")
        tot_exp = sum(pool_sym_exp.values()); tot_days = sum(pool_sym_days.values())
        top_exp = pool_sym_exp.most_common(10); top_days = pool_sym_days.most_common(10)
        print(f"SYM1044 {leg} distinct_syms_pooled={len(pool_sym_exp)} exposure_days_total={tot_exp:.2f} holding_symdays_total={tot_days} "
              f"top1_exp_share={top_exp[0][1]/tot_exp:.4f} top5_exp_share={sum(v for _, v in top_exp[:5])/tot_exp:.4f} top10_exp_share={sum(v for _, v in top_exp)/tot_exp:.4f} "
              f"top1_days_share={top_days[0][1]/tot_days:.4f} top10_days_share={sum(v for _, v in top_days)/tot_days:.4f} "
              f"top10_exp=" + ",".join(f"{s}:{v/tot_exp:.4f}" for s, v in top_exp))
        # per-seed distinct + top10 (median) to avoid pooled-seed inflation reading
        dseed = []; t10seed = []
        for cs in per_seed:
            te = sum(cs['sym_exp'].values())
            dseed.append(len(cs['sym_exp']))
            t10seed.append(sum(v for _, v in cs['sym_exp'].most_common(10)) / te if te else np.nan)
        print(f"SYMSEED1044 {leg} distinct_per_seed_med={np.median(dseed):.1f} min={min(dseed)} max={max(dseed)} top10_exp_share_per_seed_med={np.median(t10seed):.4f} p10={np.percentile(t10seed,10):.4f} p90={np.percentile(t10seed,90):.4f}")
        print(f"SEG1044 {leg} by_exposure " + " ".join(f"{s}={pool_seg_exp[s]/tot_exp:.4f}" for s in SEGS)
              + f" sh={pool_exch_exp['sh']/tot_exp:.4f} sz={pool_exch_exp['sz']/tot_exp:.4f} max_seg={max(SEGS, key=lambda s: pool_seg_exp[s])}={max(pool_seg_exp[s] for s in SEGS)/tot_exp:.4f}")
        print(f"SEG1044 {leg} by_trades " + " ".join(f"{s}={trade_seg[s]/n_trades:.4f}" for s in SEGS)
              + f" sh={sum(trade_seg[s] for s in SEGS[:4])/n_trades:.4f}")
        print(f"SEG1044 {leg} by_holding_days " + " ".join(f"{s}={pool_seg_days[s]/tot_days:.4f}" for s in SEGS))
        for y in range(2021, 2027):
            te = sum(yr_seg_exp[y].values())
            if te > 0:
                print(f"SEGYR1044 {leg} {y} exposure_days={te:.2f} sh_share={sum(yr_seg_exp[y][s] for s in SEGS[:4])/te:.4f} max_seg={max(SEGS, key=lambda s: yr_seg_exp[y][s])}={max(yr_seg_exp[y][s] for s in SEGS)/te:.4f}")

    # ---- combo 1/3-sleeve approx concentration ----
    per_seed = []; pool_sym_exp = collections.Counter(); pool_seg_exp = collections.Counter(); pool_exch_exp = collections.Counter()
    for sd in range(30):
        dd = []
        for k in range(b-a+1):
            d = {}
            for leg, sidx in (("cold", sd), ("w4", sd), ("panic", 0)):
                eq_leg = legs[leg][sidx][k]
                for i, v in leg_daily[leg][sidx][k].items():
                    d[i] = d.get(i, 0.0) + (v / eq_leg) / 3.0  # combo-equity units, eq=1 scale
            dd.append(d)
        cs = conc_stats(dd, np.ones(b-a+1), p); per_seed.append(cs)
        pool_sym_exp.update(cs['sym_exp']); pool_seg_exp.update(cs['seg_exp']); pool_exch_exp.update(cs['exch_exp'])
    def smed(key): return float(np.median([np.nanmedian(cs[key][cs['n_hold']>0]) for cs in per_seed]))
    def smed90(key): return float(np.median([np.nanpercentile(cs[key][cs['n_hold']>0], 90) for cs in per_seed]))
    def smax(key): return float(np.nanmax([np.nanmax(cs[key]) for cs in per_seed]))
    nh = q(np.concatenate([cs['n_hold'][cs['n_hold'] > 0] for cs in per_seed]))
    tot_exp = sum(pool_sym_exp.values()); top_exp = pool_sym_exp.most_common(10)
    print(f"CONC1044 combo13approx nseeds=30 holding_day_frac_med={np.median([np.mean(cs['n_hold']>0) for cs in per_seed]):.4f} "
          f"n_hold_med={nh[0]:.1f} p10={nh[1]:.1f} p90={nh[2]:.1f} invested_med_holdingdays={smed('invested'):.4f} "
          f"max_single_leg_med={smed('max_leg'):.4f} max_single_leg_p90med={smed90('max_leg'):.4f} max_single_leg_max={smax('max_leg'):.4f} "
          f"max_single_inv_med={smed('max_inv'):.4f} hhi_inv_med={smed('hhi_inv'):.4f} hhi_inv_p90med={smed90('hhi_inv'):.4f} hhi_inv_max={smax('hhi_inv'):.4f} "
          f"hhi_leg_med={smed('hhi_leg'):.4f} eff_n_inv_med={1/smed('hhi_inv'):.2f} max_seg_inv_med={smed('max_seg_inv'):.4f} max_seg_inv_max={smax('max_seg_inv'):.4f} max_exch_inv_med={smed('max_exch_inv'):.4f}")
    print(f"SYM1044 combo13approx distinct_syms_pooled={len(pool_sym_exp)} exposure_days_total={tot_exp:.2f} "
          f"top1_exp_share={top_exp[0][1]/tot_exp:.4f} top5_exp_share={sum(v for _, v in top_exp[:5])/tot_exp:.4f} top10_exp_share={sum(v for _, v in top_exp)/tot_exp:.4f} "
          f"top10_exp=" + ",".join(f"{s}:{v/tot_exp:.4f}" for s, v in top_exp))
    print(f"SEG1044 combo13approx by_exposure " + " ".join(f"{s}={pool_seg_exp[s]/tot_exp:.4f}" for s in SEGS)
          + f" sh={pool_exch_exp['sh']/tot_exp:.4f} sz={pool_exch_exp['sz']/tot_exp:.4f} max_seg={max(SEGS, key=lambda s: pool_seg_exp[s])}={max(pool_seg_exp[s] for s in SEGS)/tot_exp:.4f}")
    print("TRIALS1044 trials=1; descriptive concentration audit only, 0 new parameters, 0 search, no filter/rule proposed; industry field absent => industry shares UNVERIFIED, code-segment/single-name proxies are NOT industry; legs inherited 945/949/955 via 981, panel 942 ext")
    print("NOTE1044 pooled 30-seed symbol shares mix seed paths (same symbol across seeds counted per seed) - per-seed medians in SYMSEED1044 are the single-path reading; W4 single ticket => HHI_inv=1/max_single_inv=1 on every holding day by construction, concentration there is invested fraction f and cash, not diversification; cold 8 slots/panic 3 slots cap daily names, top10 daily is trivially all holdings so top10 reported pooled over period; segment prefix correlates with listing venue/board only, segment concentration does NOT bound industry concentration (one industry spans segments, one segment spans industries) - true max single-industry share could be higher or lower, UNVERIFIED; 2026-12-09..11 isST placeholder False/amount NaN unverified (942); pseudo-OOS legs selected on full sample hist ~15000 param sets; delisted final-crash, dividend adjustment, slippage beyond fixed cost, W4 auction fill, rebalance tau*c convention all unverified; 3 sleeves simultaneous conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1044")

if __name__ == "__main__":
    main()
