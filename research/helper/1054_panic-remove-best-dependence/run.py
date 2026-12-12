#!/usr/bin/env python3
"""1054 panic-leg dependence: accounting removal of best 3 / best 5% trades
(single deterministic curve) + yearly slicing. Paper only, no orders.
Engine imported from ~/workspace/helper981/run.py (Panel, run_cold/run_w4/
run_panic, combine, summarize); panel ~/workspace/helper942 two npz;
window 2021-01-04..2026-12-11 (2026-12-09..11 isST placeholder False,
amount/turnover NaN, unverified - 942). Cold/W4/combo only for P2 table.
Costs 0.25/0.5/1% (0.5% main). Zero new parameters, descriptive, trials=1.

Accounting removal definition (1049 panic part, NOT a rerun):
- Panic leg is deterministic: one curve, 120 closed trades + 3 positions
  still open at 2026-12-11 (exit day beyond window; engine terminal is
  their MTM, no exit cost). Open positions are NOT in the ranking pool
  and are never removed; their MTM path is replayed on post-removal
  slot capital.
- Trade net rate net = r - cost (slot factor 1+net; r = Cf[exit]/Cf[entry]-1).
  Best = largest net (ties: earlier entry, then symbol index). Ranking by
  slot net rate only; entry-capital weight is NOT in the ranking (1049).
  Order is identical across cost tiers (net shifts by constant).
  Best 3 = top 3; best 5%: k = ceil(0.05*120) = 6.
- Removal: removed trade factor set to 1 (whole holding-period MTM and
  exit gain zeroed; slot value stays at entry capital during that trade),
  no replacement pick, slot occupation / entry-exit dates unchanged,
  subsequent trades in the same slot keep their own net rates on the
  post-removal slot capital. Daily curve rebuilt slot by slot from the
  baseline trade list (slot chaining by entry capital, 1049 rebuild);
  baseline rebuild asserted identical to engine eq (<1e-9) every tier.
  Leg terminal is a sum over 3 slots, so no division identity (unlike W4).
- Yearly / segment factors: product of daily simple returns dated in the
  year/segment, sliced from each rebuilt curve (base/rm3/rm5pct), 959
  convention. Removed trades also tabulated by entry year. This is a
  global-removal curve sliced by year, NOT a within-year re-ranking.
"""
import os, math, hashlib, warnings, importlib.util, time
warnings.filterwarnings('ignore')
import numpy as np
from collections import Counter

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def run_panic_open(p, a, b, cost):
    """Verbatim copy of eng.run_panic loop (deterministic), additionally
    returning positions still open at b. Asserted vs engine in main."""
    K = 3
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b):
                r = p.Cf[t, i]/p.Cf[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and t-1 >= 0 and p.nDN[t-1] >= 50:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                pool = [i for i in eng.panic_picks(p, t-1) if np.isfinite(p.C[t, i]) and p.R[t, i] < 0.095
                        and i not in {h for h in hold if h >= 0}]
                pick = pool[:len(free)]
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.Cf[t, hold[j]]/p.Cf[ent[j], hold[j]]
        eq[t-a] = v.sum()
    open_pos = [(ent[j], b+1, hold[j], 0.0, float(entcap[j]))
                for j in range(K) if hold[j] >= 0]
    return eq, trades, open_pos

def rebuild_panic(p, trs, removed, cost, a, b):
    """1049 rebuild_slot_leg specialised to panic (K=3): chain trades into
    slots by entry capital, replay slot values day by day.
    removed = set of trade indices in trs (closed trades only)."""
    K = 3
    slots = [[] for _ in range(K)]
    slot_cap = [1.0/K]*K; slot_free = [a]*K
    order = sorted(range(len(trs)), key=lambda j: (trs[j][0], trs[j][1], trs[j][2]))
    for j in order:
        en, x, i, r, entcap = trs[j]
        cands = [s for s in range(K)
                 if slot_free[s] <= en and abs(slot_cap[s]-entcap) < 1e-9]
        assert cands, (j, trs[j], slot_cap, slot_free)
        s = cands[0]; slots[s].append(j)
        slot_cap[s] = entcap*(1+r-cost); slot_free[s] = x
    eq = np.zeros(b-a+1)
    for s in range(K):
        cap = 1.0/K
        js = sorted(slots[s], key=lambda j: trs[j][0]); ptr = 0
        for t in range(a, b+1):
            if ptr < len(js) and trs[js[ptr]][1] == t and trs[js[ptr]][0] < t:
                j = js[ptr]
                if j not in removed: cap *= (1+trs[j][3]-cost)
                ptr += 1
            if ptr < len(js) and trs[js[ptr]][0] <= t < trs[js[ptr]][1]:
                j = js[ptr]; en, x, i, r, entcap = trs[j]
                val = cap if j in removed else cap*p.Cf[t, i]/p.Cf[en, i]
            elif ptr < len(js) and trs[js[ptr]][0] == trs[js[ptr]][1] == t:
                j = js[ptr]
                if j not in removed: cap *= (1+trs[j][3]-cost)
                ptr += 1; val = cap
            else:
                val = cap
            eq[t-a] += val
    return eq

def period_factor(eq, ret_yrs, mask):
    rets = eq[1:]/eq[:-1]-1
    return float(np.prod(1+rets[mask]))

def weekly_ts(eq, dates, ew_w):
    lw = eng.weekly_log(eq, dates)
    t_self = lw.values.mean()/(lw.values.std(ddof=1)/np.sqrt(len(lw)))
    diff = (lw - ew_w).dropna().values
    t_ew = diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))
    return float(t_self), float(t_ew), len(lw)

def main():
    t0 = time.time()
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1054 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW1054 {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1054 panic single deterministic curve, accounting removal best3/best5pct(k=ceil(0.05*120)=6) by slot net r-cost (entry-cap weight not in ranking, order same all tiers), factor set 1 MTM zeroed no replacement slot/dates unchanged, not rerun; open-at-end positions not ranked/never removed, MTM replayed on post-removal cap; yearly/seg factors=prod daily rets dated in period sliced from rebuilt curve (global removal, no within-year rerank); costs 0.25/0.5/1% 0.5% main; trials=1 descriptive 0 new params; panel 942 ext 2026-12-09..11 isST placeholder unverified")
    ew = np.concatenate([[1.0], np.cumprod(1+p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    ew_yr = {y: period_factor(ew, ret_yrs, ret_yrs == y) for y in range(2021, 2027)}
    print(f"EW1054 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} "
          + " ".join(f"yr{y}={ew_yr[y]:.4f}" for y in range(2021, 2027)))
    exp_combo = {0.0025: 3.3397, 0.005: 2.6656, 0.01: 1.6991}
    exp_leg = {0.0025: dict(cold=2.4714, w4=4.8644, panic=2.4369),
               0.005: dict(cold=1.9978, w4=3.4146, panic=2.2082),
               0.01: dict(cold=1.3029, w4=1.6782, panic=1.8118)}
    exp_rm5 = {0.0025: 1.3170, 0.005: 1.1976, 0.01: 0.9895}   # 1049 LEGRM panic
    exp_rm5_seg = {0.0025: (1.2446, 1.0582), 0.005: (1.2052, 0.9937), 0.01: (1.1298, 0.8759)}
    for cost in eng.COSTS:
        legs = {}; legs_tr = {}
        for leg in ("cold", "w4", "panic"):
            seeds = range(30) if leg in ("cold", "w4") else [0]; eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr = eng.run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = eng.run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = eng.run_panic(p, a, b, cost, sd)
                eqs.append(eq); legs_tr.setdefault(leg, []).append(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = eng.stats(legs[leg][:, -1])
            assert abs(tm-exp_leg[cost][leg]) < 5e-5, (leg, cost, tm)
            print(f"LEG1054 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={eng.stats([eng.mdd(e) for e in legs[leg]])[0]:.4f} "
                  f"ntr_seed0={len(legs_tr[leg][0])} nseeds={len(eqs)} expected_P2={exp_leg[cost][leg]:.4f}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = eng.combine(lr, dates, "eq", cost)
            eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net)
        bm = float(np.median(eqs_net[:, -1]))
        assert abs(bm-exp_combo[cost]) < 5e-5, (cost, bm)
        print(f"COMBO1054 eq3net cost={cost:.3%} term_med={bm:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} "
              f"mdd_med={eng.stats([eng.mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected_P2={exp_combo[cost]:.4f}")
        if cost == 0.005:
            eng.summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"):
                eng.summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
        # ---- panic removal (deterministic single curve) ----
        eq_base, tr, open_pos = run_panic_open(p, a, b, cost)
        eq_eng, tr_eng, _ = eng.run_panic(p, a, b, cost, 0)
        assert np.max(np.abs(eq_base-eq_eng)) < 1e-12 and len(tr) == len(tr_eng)
        assert all(abs(x[3]-y[3]) < 1e-12 and x[:3] == y[:3] for x, y in zip(tr, tr_eng))
        nets = np.array([t[3]-cost for t in tr])
        order = sorted(range(len(tr)), key=lambda j: (-nets[j], tr[j][0], tr[j][2]))
        k5 = int(math.ceil(0.05*len(tr)))
        tr_all = tr + open_pos
        reb = rebuild_panic(p, tr_all, set(), cost, a, b)
        assert np.max(np.abs(reb-eq_base)) < 1e-9, (cost, np.max(np.abs(reb-eq_base)))
        curves = {"base": eq_base,
                  "rm_best3": rebuild_panic(p, tr_all, set(order[:3]), cost, a, b),
                  "rm_best5pct": rebuild_panic(p, tr_all, set(order[:k5]), cost, a, b)}
        assert abs(curves["rm_best5pct"][-1]-exp_rm5[cost]) < 5e-5, (cost, curves["rm_best5pct"][-1])
        entry_days = len({t[0] for t in tr})
        print(f"PANIC1054 cost={cost:.3%} n_closed={len(tr)} n_open_at_end={len(open_pos)} entry_days_closed={entry_days} "
              f"k5={k5} best_net={nets[order[0]]:.4f} rank3_net={nets[order[2]]:.4f} rank_k5_net={nets[order[k5-1]]:.4f} "
              f"rank_k5plus1_net={nets[order[k5]]:.4f} worst_net={nets[order[-1]]:.4f} "
              f"win_rate={np.mean(nets>0):.4f} net_mean={nets.mean():.4f} net_med={np.median(nets):.4f} "
              f"open_syms=" + ",".join(f"{p.syms[t[2]]}@{p.days[t[0]]}" for t in open_pos))
        for name, eq in curves.items():
            seg1 = period_factor(eq, ret_yrs, ret_yrs <= 2023)
            seg2 = period_factor(eq, ret_yrs, ret_yrs >= 2024)
            yrs = {y: period_factor(eq, ret_yrs, ret_yrs == y) for y in range(2021, 2027)}
            ts, te, nw = weekly_ts(eq, dates, ew_w)
            ratio = eq[-1]/eq_base[-1]
            logshare = math.log(eq_base[-1]/eq[-1])/math.log(eq_base[-1]) if name != "base" else 0.0
            print(f"REMOVE1054 cost={cost:.3%} {name} term={eq[-1]:.4f} ratio_vs_base={ratio:.4f} "
                  f"logshare_removed={logshare:.4f} mdd={eng.mdd(eq):.4f} "
                  f"seg21_23={seg1:.4f} seg24_26={seg2:.4f} "
                  + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
                  + f" weekly_t_self={ts:.4f} weekly_t_vsEW={te:.4f} nweeks={nw}"
                  + (f" expected1049_rm5={exp_rm5[cost]:.4f} expected1049_seg={exp_rm5_seg[cost][0]:.4f}/{exp_rm5_seg[cost][1]:.4f}" if name == "rm_best5pct" else ""))
            if name == "rm_best5pct":
                assert abs(seg1-exp_rm5_seg[cost][0]) < 5e-5 and abs(seg2-exp_rm5_seg[cost][1]) < 5e-5
        if cost == 0.005:
            # removed-trade detail + yearly tabulation (main tier)
            for rank, j in enumerate(order[:10], 1):
                en, x, i, r, entcap = tr[j]
                print(f"BEST1054 rank{rank} sym={p.syms[i]} entry={p.days[en]} exit={p.days[x]} hold_trading_days={x-en} "
                      f"gross_r={r:.4f} net={nets[j]:.4f} entcap={entcap:.4f} entcap_x_net={entcap*nets[j]:.4f} "
                      f"in_best3={int(rank<=3)} in_best5pct={int(rank<=k5)}")
            for nm, idxs in (("best3", order[:3]), ("best5pct", order[:k5])):
                yrs_cnt = Counter(int(p.days[tr[j][0]][:4]) for j in idxs)
                print(f"REMOVED1054 {nm} n={len(idxs)} distinct_syms={len({tr[j][2] for j in idxs})} "
                      f"by_entry_year=" + ",".join(f"{y}:{yrs_cnt.get(y,0)}" for y in range(2021, 2027))
                      + f" sum_net={sum(nets[j] for j in idxs):.4f} sum_entcap_x_net={sum(tr[j][4]*nets[j] for j in idxs):.4f} "
                      f"prod_1plus_net={float(np.prod(1+nets[idxs])):.4f}")
            for y in range(2021, 2027):
                jy = [j for j in range(len(tr)) if int(p.days[tr[j][0]][:4]) == y]
                by_ = sorted(jy, key=lambda j: (-nets[j], tr[j][0], tr[j][2]))
                f = {nm: period_factor(eq, ret_yrs, ret_yrs == y) for nm, eq in curves.items()}
                print(f"YEAR1054 yr{y} n_closed_entry={len(jy)} n_best3_entry={sum(j in set(order[:3]) for j in jy)} "
                      f"n_best5pct_entry={sum(j in set(order[:k5]) for j in jy)} "
                      f"year_best_net={nets[by_[0]]:.4f} year_best_sym={p.syms[tr[by_[0]][2]]} year_best_entry={p.days[tr[by_[0]][0]]} "
                      f"win_rate_entry={np.mean(nets[jy]>0):.4f} net_mean_entry={nets[jy].mean():.4f} "
                      f"factor_base={f['base']:.4f} factor_rm_best3={f['rm_best3']:.4f} factor_rm_best5pct={f['rm_best5pct']:.4f} "
                      f"ratio_rm3={f['rm_best3']/f['base']:.4f} ratio_rm5pct={f['rm_best5pct']/f['base']:.4f}")
    print(f"TOTAL1054 wall_sec={time.time()-t0:.1f}")
    print("TRIALS1054 trials=1; descriptive panic dependence (accounting remove best3/best5pct + yearly slicing, 3 cost tiers same accounting), 0 new parameters, 0 search, no filter; engine 981, removal convention 1049 panic part, panel 942 ext; hist ~15000 param sets selection bias not removed")
    print("NOTE1054 accounting removal not tradable rerun (slot freed in reality, replacement unknown, best defined ex post); ranking by slot net r-cost, entry-capital weight not in ranking; panic deterministic single curve, no seed distribution, ratios are single-curve arithmetic not significance; "
          "2026-12-09..11 isST placeholder False/amount NaN unverified (942); dividend adjustment unverified; slippage beyond fixed cost unverified; delisted final-crash completeness unverified; "
          "yearly factors slice the globally-removed curve, a removed trade spanning year-end affects both years' MTM path. Paper only, no orders.")
    print("DONE1054")

if __name__ == "__main__":
    main()
