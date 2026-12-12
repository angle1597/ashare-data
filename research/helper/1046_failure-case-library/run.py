#!/usr/bin/env python3
"""1046 failure case library: worst-10 trades per leg (cold_A / W4 / panic),
common features described only. Descriptive only, trials=1, paper, no orders.
Engine imported verbatim from ~/workspace/helper981/run.py (945/949/955 frozen
legs, zero new parameters): cold_A 8 slots hold10 lag1 close (gate t-1);
W4 prev-day limit-up, no limit-up t-2, rp60<=0.5, open/prev-close in
[0.96,0.97] buy at open, sell next close (limit-down defer), single ticket,
1wan 100-share lot fraction f; panic LD>=50, 3 slots hold10 t+1 close.
Sleeve 1/3 monthly rebalance prior close, drift, net tau*c (949) for the P2
baseline reconciliation only. Panel 942 ext to 2026-12-11 (12-09..11 isST
placeholder False, amount/turnover NaN, unverified). Main cost 0.5%.

Worst-10 definition (declared, not searched): pool the 30 seeds' closed
trades at 0.5% cost (panic deterministic, 1 run), deduplicate across seeds
by (entry_idx, exit_idx, sym_idx) -- gross is identical for a given key --
count seeds_picked per distinct trade, rank distinct trades by gross
ascending, take worst 10 per leg. All-trades comparison = the same distinct
pool (pooled seed-trade counts also printed; pooled trades are NOT
independent). Entry features, all known at/before entry:
 cold: entry close price; amt20 percentile at candidate day t-1 among elig
   (recomputed exactly as Panel.build: amt20=rsum(Cf*V where traded,20)/20,
   pct=(rank+0.5)/n among elig; maskA requires <=0.2, asserted);
   gate state above[t-1] (open by construction for every entry) and gate
   margin lvl/MA20-1 at t-1 (lvl=cumprod(1+mret), recomputed).
 W4: open ratio O[en]/Cf[en-1] (rule band [0.96,0.97]), rp60[en-1]
   (rule <=0.5), plus lot fraction f (f=0 means gross loss was not actually
   taken in the leg; reported, ranking stays by gross as declared).
 panic: trigger-day limit-down count nDN[en-1] (rule >=50) and 1-based rank
   of the pick in panic_picks(p,en-1) score order (r20 pct + vr pct).
Hold = exit_idx-entry_idx in trading days (nominal cold/panic 10, W4 1;
extensions are limit-down/suspension deferrals in the engine).
Post-hoc description only: no filter rule is proposed or tested; causes of
the losses are unverified. Offline, local npz only."""
import os, hashlib, warnings, importlib.util, collections
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events, panic_picks = \
    h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events, h.panic_picks
combine, summarize, weekly_log, mdd, stats = h.combine, h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
def sha(f): return hashlib.sha256(open(f,'rb').read()).hexdigest()

def q(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return (float(np.median(v)), float(np.mean(v)), float(np.percentile(v,10)),
            float(np.percentile(v,90)), float(v.min()), float(v.max()))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1046 descriptive worst-10-per-leg failure library only, trials=1, 0 new params, no filter rule; "
          "engine imported from helper981/run.py (945/949/955 frozen via 959/964/981/1005); panel 942 ext; "
          "worst10=distinct trades (entry,exit,sym) pooled over 30 seeds at 0.5% (panic deterministic 1 run) ranked by gross asc; "
          "all-trades comparison=same distinct pool; features known at/before entry (cold price/amt20pct(t-1)/gate(t-1)+margin, "
          "W4 open_ratio/rp60(t-1)/f, panic nDN(t-1)/pick_rank(t-1)); hold=exit-entry trading days; post-hoc, causes unverified")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1046 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")

    # ---- baseline legs + combo, three cost tiers (P2 reconciliation vs 1005) ----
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
            print(f"LEG1046 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost); eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net); store[cost] = (legs, eqs_net, legs_tr)
        print(f"COMBO1046 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} "
              f"mdd_med={stats([mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} "
              f"n_rebal_per_seed={len(turns_all)//30}")
        if cost == 0.005:
            summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"):
                summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
    exp = {  # helper1005/output.txt LEG1005/COMBO1005 term_med, 4dp
        (0.0025, "cold"): 2.4714, (0.005, "cold"): 1.9978, (0.01, "cold"): 1.3029,
        (0.0025, "w4"): 4.8644, (0.005, "w4"): 3.4146, (0.01, "w4"): 1.6782,
        (0.0025, "panic"): 2.4369, (0.005, "panic"): 2.2082, (0.01, "panic"): 1.8118,
        (0.0025, "combo"): 3.3397, (0.005, "combo"): 2.6656, (0.01, "combo"): 1.6991}
    maxdiff = 0.0
    for cost in COSTS:
        legs, eqs_net, _ = store[cost]
        got = {leg: float(np.median(legs[leg][:, -1])) for leg in ("cold", "w4", "panic")}
        got["combo"] = float(np.median(eqs_net[:, -1]))
        for k, v in got.items():
            maxdiff = max(maxdiff, abs(v - exp[(cost, k)]))
            assert abs(v - exp[(cost, k)]) < 5e-5, (cost, k, v, exp[(cost, k)])
    print(f"ASSERT1046 baseline_vs1005 legs+combo x3costs term_med match 4dp maxdiff={maxdiff:.2e} "
          f"cold05={np.median(store[0.005][0]['cold'][:,-1]):.4f} w4_05={np.median(store[0.005][0]['w4'][:,-1]):.4f} "
          f"panic05={store[0.005][0]['panic'][0,-1]:.4f} combo05={np.median(store[0.005][1][:,-1]):.4f}")

    # ---- entry-feature helpers (recomputed exactly as Panel.build) ----
    AMTc = np.where(p.traded, p.Cf * np.nan_to_num(p.V), 0.0)
    cs = np.cumsum(AMTc, 0, dtype=float); amt20 = cs.copy(); amt20[20:] = cs[20:] - cs[:-20]
    amt20 = amt20 / 20
    lvl = np.cumprod(1 + p.mret); ma20 = pd.Series(lvl).rolling(20).mean().values
    gate_margin = lvl / ma20 - 1
    assert np.array_equal(np.nan_to_num(gate_margin > 0), np.nan_to_num(p.above)) or \
        int((np.nan_to_num(gate_margin > 0) != np.nan_to_num(p.above)).sum()) == 0
    amt_pct_cache = {}
    def amt_pct(t, i):
        if t not in amt_pct_cache:
            idx = np.where(p.elig[t])[0]
            o = np.argsort(np.argsort(amt20[t, idx]))
            arr = np.full(p.N, np.nan); arr[idx] = (o + 0.5) / len(idx)
            amt_pct_cache[t] = arr
        return float(amt_pct_cache[t][i])
    rank_cache = {}
    def panic_rank(t, i):
        if t not in rank_cache:
            rank_cache[t] = {s: r + 1 for r, s in enumerate(panic_picks(p, t))}
        return rank_cache[t].get(i, -1)

    legs, eqs_net, legs_tr = store[0.005]
    for leg in ("cold", "w4", "panic"):
        pooled = []  # (en,x,i,gross,extra) per seed-trade
        for sd, trs in enumerate(legs_tr[leg]):
            for tr in trs:
                pooled.append(tr)
        distinct = {}
        for tr in pooled:
            key = (tr[0], tr[1], tr[2])
            if key in distinct:
                assert abs(distinct[key][0][3] - tr[3]) < 1e-12
                distinct[key][1] += 1
            else:
                distinct[key] = [tr, 1]
        rows = []
        for (en, x, i), (tr, nseed) in distinct.items():
            r = dict(en=en, x=x, i=i, sym=p.syms[i], gross=float(tr[3]), hold=x - en,
                     nseed=nseed, year=int(p.days[en][:4]))
            if leg == "cold":
                r.update(price=float(p.Cf[en, i]), cand_price=float(p.Cf[en-1, i]),
                         amt_pct=amt_pct(en-1, i), gate=int(bool(p.above[en-1])),
                         gate_margin=float(gate_margin[en-1]))
            elif leg == "w4":
                r.update(open_ratio=float(p.O[en, i] / p.Cf[en-1, i]),
                         rp60=float(p.rp60[en-1, i]), f=float(tr[5]),
                         open_price=float(tr[6]), prev_close=float(p.Cf[en-1, i]))
            else:
                r.update(ndn=int(p.nDN[en-1]), rank=panic_rank(en-1, i),
                         price=float(p.Cf[en, i]))
            rows.append(r)
        rows.sort(key=lambda r: (r["gross"], r["en"], r["sym"]))
        worst = rows[:10]
        g = np.array([r["gross"] for r in rows]); gw = np.array([r["gross"] for r in worst])
        gm, gmean, g10, g90, gmin, gmax = q(g)
        print(f"POOL1046 {leg} pooled_seed_trades={len(pooled)} distinct={len(rows)} "
              f"seed0_trades={len(legs_tr[leg][0])} nseeds={len(legs_tr[leg])} "
              f"gross_distinct med={gm:.4f} mean={gmean:.4f} p10={g10:.4f} p90={g90:.4f} min={gmin:.4f} max={gmax:.4f} "
              f"neg_share={np.mean(g<0):.4f} le_-0.05_n={int((g<=-0.05).sum())} le_-0.10_n={int((g<=-0.10).sum())} "
              f"le_-0.20_n={int((g<=-0.20).sum())} worst10_gross_mean={gw.mean():.4f} worst10_gross_med={np.median(gw):.4f} "
              f"worst10_range={gw.min():.4f}..{gw.max():.4f} rank10_gross={worst[-1]['gross']:.4f} "
              f"rank11_gross={rows[10]['gross']:.4f} worst10_distinct_syms={len(set(r['sym'] for r in worst))} "
              f"worst10_distinct_entry_days={len(set(r['en'] for r in worst))} "
              f"worst10_seeds_picked_sum={sum(r['nseed'] for r in worst)} "
              f"worst10_seeds_picked_med={np.median([r['nseed'] for r in worst]):.1f} "
              f"all_seeds_picked_med={np.median([r['nseed'] for r in rows]):.1f}")
        for k, r in enumerate(worst, 1):
            base = (f"WORST1046 {leg} rank={k} sym={r['sym']} entry={p.days[r['en']]} exit={p.days[r['x']]} "
                    f"hold_td={r['hold']} gross={r['gross']:.4f} net05={r['gross']-0.005:.4f} seeds_picked={r['nseed']}")
            if leg == "cold":
                base += (f" entry_price={r['price']:.4f} cand_price_t-1={r['cand_price']:.4f} "
                         f"amt_pct_t-1={r['amt_pct']:.4f} gate_open_t-1={r['gate']} gate_margin_t-1={r['gate_margin']:.4f}")
            elif leg == "w4":
                base += (f" open_ratio={r['open_ratio']:.4f} rp60_t-1={r['rp60']:.4f} f={r['f']:.4f} "
                         f"open_price={r['open_price']:.4f} prev_close={r['prev_close']:.4f} "
                         f"eff_net05_f_x_gross_minus_cost={r['f']*(r['gross']-0.005):.4f}")
            else:
                base += f" trigger_ndn_t-1={r['ndn']} pick_rank_t-1={r['rank']} entry_price={r['price']:.4f}"
            print(base)
        # year concentration: worst10 counts vs distinct-pool shares
        yw = collections.Counter(r["year"] for r in worst)
        ya = collections.Counter(r["year"] for r in rows)
        print(f"YEAR1046 {leg} " + " ".join(
            f"{y}:worst{yw.get(y,0)}/10,all{ya.get(y,0)}/{len(rows)}={ya.get(y,0)/len(rows):.4f}"
            for y in range(2021, 2027)))
        # hold distribution
        hw = collections.Counter(r["hold"] for r in worst)
        ha = collections.Counter(r["hold"] for r in rows)
        nom = 1 if leg == "w4" else 10
        print(f"HOLD1046 {leg} nominal={nom} worst10_hold_med={np.median([r['hold'] for r in worst]):.1f} "
              f"worst10_extended_n={sum(1 for r in worst if r['hold']>nom)}/10 "
              f"all_extended_share={np.mean([r['hold']>nom for r in rows]):.4f} "
              f"worst10_holds={dict(sorted(hw.items()))} all_hold_med={np.median([r['hold'] for r in rows]):.1f} "
              f"all_hold_max={max(ha)}")
        # feature distributions worst10 vs all distinct (and rest)
        feats = {"cold": ["price", "amt_pct", "gate_margin"],
                 "w4": ["open_ratio", "rp60", "f"],
                 "panic": ["ndn", "rank", "price"]}[leg]
        for ft in feats:
            vw = np.array([r[ft] for r in worst], float)
            va = np.array([r[ft] for r in rows], float)
            vr = np.array([r[ft] for r in rows[10:]], float)
            wm, wmean, w10, w90, wmin, wmax = q(vw)
            am, amean, a10, a90, amin, amax = q(va)
            print(f"FEAT1046 {leg} {ft} worst10 med={wm:.4f} mean={wmean:.4f} range={wmin:.4f}..{wmax:.4f} "
                  f"| all_distinct med={am:.4f} mean={amean:.4f} p10={a10:.4f} p90={a90:.4f} range={amin:.4f}..{amax:.4f} "
                  f"| rest_med={np.median(vr):.4f} worst10_pctile_of_all_med="
                  f"{np.mean(va<=wm):.4f}")
        if leg == "cold":
            ap = np.array([r["amt_pct"] for r in rows])
            print(f"CHECK1046 cold gate_open_all_distinct={sum(r['gate'] for r in rows)}/{len(rows)} "
                  f"amt_pct_max_all={np.nanmax(ap):.4f} amt_pct_le_0.2_n={int((ap<=0.2).sum())}/{len(rows)} "
                  f"(maskA rule amt_pct<=0.2 at t-1, recomputed)")
        if leg == "w4":
            print(f"CHECK1046 w4 open_ratio_all_range={min(r['open_ratio'] for r in rows):.4f}.."
                  f"{max(r['open_ratio'] for r in rows):.4f} rp60_max_all={max(r['rp60'] for r in rows):.4f} "
                  f"f0_worst10_n={sum(1 for r in worst if r['f']==0)}/10 "
                  f"f0_all_n={sum(1 for r in rows if r['f']==0)}/{len(rows)}")
        if leg == "panic":
            print(f"CHECK1046 panic ndn_min_all={min(r['ndn'] for r in rows)} rank_max_all={max(r['rank'] for r in rows)} "
                  f"rank_le3_worst10_n={sum(1 for r in worst if r['rank']<=3)}/10 "
                  f"rank_le3_all_share={np.mean([r['rank']<=3 for r in rows]):.4f}")
        # entry-month clustering + same-day overlap in worst10
        mw = collections.Counter(p.days[r["en"]][:7] for r in worst)
        print(f"CLUSTER1046 {leg} worst10_entry_months={dict(sorted(mw.items()))} "
              f"max_same_entry_day={max(collections.Counter(r['en'] for r in worst).values())} "
              f"worst10_gross_sum={gw.sum():.4f} all_gross_sum_distinct={g.sum():.4f}")
    print("TRIALS1046 trials=1; descriptive worst-10-per-leg failure library only, 0 new parameters, 0 search, "
          "no filter rule proposed or tested; legs inherited 945/949/955 via 981/1005, panel 942 ext; "
          "hist ~15000 param sets selection bias not removed by description")
    print("NOTE1046 worst10 ranked by gross on distinct (entry,exit,sym) trades pooled over 30 seeds "
          "(panic deterministic); a distinct trade picked by many seeds is one market event, not many independent "
          "failures; pooled seed-trades not independent; W4 f=0 trades lose nothing in-leg despite gross; "
          "cold/panic slot weights drift, gross rank != leg-contribution rank; entry features are post-hoc "
          "descriptions of 10 trades vs the distinct pool, small-n, causes unverified, do not read as filter "
          "evidence; 2026-12-09..11 isST placeholder False/amount NaN unverified (942, affects full-window P2); "
          "dividend adjustment unverified; slippage/auction fill beyond fixed cost unverified; delisted "
          "final-crash completeness unverified; combo needs 3 sleeves simultaneously, conflicts single-stock "
          "decision, research only. Paper only, no orders.")
    print("DONE1046")

if __name__ == "__main__":
    main()
