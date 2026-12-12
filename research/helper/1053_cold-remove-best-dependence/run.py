#!/usr/bin/env python3
"""1053 cold-leg dependence: accounting removal of best 3 trades / best 5%
per seed + yearly factors, descriptive only, trials=1. Paper only, no orders.
Engine imported from ~/workspace/helper981/run.py (Panel, run_cold/run_w4/
run_panic, combine, summarize; legs 945/949/955 frozen, zero new parameters);
panel ~/workspace/helper942 two npz; window 2021-01-04..2026-12-11
(2026-12-09..11 isST placeholder False, amount/turnover NaN, unverified - 942);
30 seeds (cold/W4 seed s paired for P2 table, panic deterministic).
W4/combo/panic computed only for P2 fixed-table reconciliation.

Accounting removal definition (1036 W4 convention, cold part identical to 1049):
- Seed口径: each of 30 cold seeds (0..29) has its own closed-trade list from
  run_cold (8 slots, hold10 lag1 close, gate t-1); "best" is ranked WITHIN
  that seed's closed trades, never pooled across seeds. Summary stats are
  medians/p10/p90 across the 30 per-seed values. Seeds share the same
  candidate pool/gate and differ only in random picks among candidates, so
  they are not independent samples.
- Trade net rate net = r - cost (slot factor 1+net, r = P[exit]/P[entry]-1);
  best = largest net (ex post; ties: earlier entry, then symbol index).
  Ranking is by slot net RATE, entry-capital weight not included (1049
  declared), so best-by-rate need not be largest money contribution.
  Best 5%: k = ceil(0.05 * n_closed_of_seed). Best 3: top 3 by same order.
- 剔后终值如何算: removed trade factor set to 1 (whole holding-period MTM
  and exit gain zeroed; slot value stays at entry capital during that
  trade), no replacement pick, slot occupation / entry-exit dates / picks
  unchanged. Leg daily curve rebuilt slot by slot from the baseline trade
  list (slot chaining by entry capital, 1049 rebuild); terminal = sum over
  8 slots of final slot values. Cold is 8 parallel slots, so there is NO
  W4-style division identity terminal/prod(removed factors).
  Baseline rebuild asserted identical to engine eq curve (<1e-9) every
  seed/cost; rm5 median asserted vs 1049 LEGRM cold (0.8721/0.7121/0.4747).
  Positions still open at 2026-12-11 (exit beyond window; engine terminal
  is their MTM, no exit cost) are not in the ranking pool and never
  removed; their MTM path is replayed on post-removal slot capital.
- 级联不重跑的局限: capital cascade IS accounted (later trades in the same
  slot keep their own net rates applied to post-removal slot capital), but
  selection cascade is NOT rerun: in reality missing a best trade would
  free/change slot occupation timing, the held set, subsequent candidate
  eligibility and the RNG pick sequence, and a replacement pick would earn
  something unknown. Removed terminal is therefore an accounting
  dependence measure, NOT a tradable rerun and NOT a filter rule.
- Yearly factor = product of daily simple returns of the (rebuilt) curve
  dated in that year, per seed, then median/p10/p90 across seeds; 2026 to
  2026-12-11 partial. Medians across seeds are not multiplicative.
  Best-trade entry-year counts reported per seed (median across seeds).
- logshare_removed = log(base_term/rm_term)/log(base_term) per seed
  (share of log terminal removed; >1 means rm terminal <1 while base >1).
"""
import os, math, hashlib, warnings, importlib.util
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

def run_cold_open(p, a, b, cost, seed):
    """Verbatim copy of eng.run_cold loop (1049 run_slot_open cold branch),
    additionally returning positions still open at b (not in closed list)."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and p.above[t-1]:
            cand = np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [int(i) for i in cand if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    open_pos = [(ent[j], b+1, hold[j], 0.0, float(entcap[j]))
                for j in range(K) if hold[j] >= 0]
    return eq, trades, open_pos

def rebuild_cold(p, trs, removed, cost, a, b):
    """1049 rebuild_slot_leg cold branch: chain trades into 8 slots by entry
    capital, replay slot values day by day. removed=set of trade indices."""
    K = 8
    slots = [[] for _ in range(K)]; slot_cap = [1.0/K]*K; slot_free = [a]*K
    order = sorted(range(len(trs)), key=lambda j: (trs[j][0], trs[j][1], trs[j][2]))
    for j in order:
        en, x, i, r, entcap = trs[j]
        cands = [s for s in range(K) if slot_free[s] <= en and abs(slot_cap[s]-entcap) < 1e-9]
        assert cands, (j, trs[j], slot_cap, slot_free)
        s = cands[0]; slots[s].append(j)
        slot_cap[s] = entcap*(1+r-cost); slot_free[s] = x
    eq = np.zeros(b-a+1)
    for s in range(K):
        cap = 1.0/K; js = sorted(slots[s], key=lambda j: trs[j][0]); ptr = 0
        for t in range(a, b+1):
            if ptr < len(js) and trs[js[ptr]][1] == t and trs[js[ptr]][0] < t:
                j = js[ptr]
                if j not in removed: cap *= (1+trs[j][3]-cost)
                ptr += 1
            if ptr < len(js) and trs[js[ptr]][0] <= t < trs[js[ptr]][1]:
                j = js[ptr]; en, x, i, r, entcap = trs[j]
                val = cap if j in removed else cap*p.P[t, i]/p.P[en, i]
            elif ptr < len(js) and trs[js[ptr]][0] == trs[js[ptr]][1] == t:
                j = js[ptr]
                if j not in removed: cap *= (1+trs[j][3]-cost)
                ptr += 1; val = cap
            else:
                val = cap
            eq[t-a] += val
    return eq

def period_factors(eqs, ret_yrs, years):
    rets = eqs[:, 1:]/eqs[:, :-1]-1
    return {y: np.prod(1+rets[:, ret_yrs == y], axis=1) for y in years}

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1053 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW1053 {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1053 cold single-leg accounting removal best3/best5pct per seed (30 seeds 0..29, ranked within seed closed trades by net=r-cost, ties earlier entry; k5=ceil(0.05n); factor set 1, MTM zeroed, no replacement, slot/dates/picks unchanged, later same-slot trades on post-removal capital; open-at-end never removed, MTM replayed), not rerun (selection cascade excluded); yearly factor=prod daily rets in year per seed then median; W4/panic/combo only P2 reconciliation; trials=1 descriptive, 0 new params")
    ew = np.concatenate([[1.0], np.cumprod(1+p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1053 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)} "
          + " ".join(f"yr{y}={period_factors(ew[None,:], ret_yrs, [y])[y][0]:.4f}" for y in range(2021, 2027)))
    exp_combo = {0.0025: 3.3397, 0.005: 2.6656, 0.01: 1.6991}
    exp_leg = {0.0025: dict(cold=2.4714, w4=4.8644, panic=2.4369),
               0.005: dict(cold=1.9978, w4=3.4146, panic=2.2082),
               0.01: dict(cold=1.3029, w4=1.6782, panic=1.8118)}
    exp_cold_rm5 = {0.0025: 0.8721, 0.005: 0.7121, 0.01: 0.4747}  # 1049 LEGRM cold
    for cost in eng.COSTS:
        # --- P2 legs + combo (reconciliation) ---
        legs = {}; legs_tr = {}
        for leg in ("cold", "w4", "panic"):
            seeds = range(30) if leg in ("cold", "w4") else [0]; eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr = eng.run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = eng.run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = eng.run_panic(p, a, b, cost, sd)
                eqs.append(eq); legs_tr.setdefault(leg, []).append(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = q(legs[leg][:, -1])
            assert abs(tm-exp_leg[cost][leg]) < 5e-5, (leg, cost, tm)
            print(f"LEG1053 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} expected_P2={exp_leg[cost][leg]:.4f} "
                  f"mdd_med={q([eng.mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={len(legs_tr[leg][0])} nseeds={len(eqs)}")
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
        print(f"COMBO1053 eq3net cost={cost:.3%} term_med={bm:.4f} p10={np.percentile(eqs_net[:,-1],10):.4f} p90={np.percentile(eqs_net[:,-1],90):.4f} "
              f"mdd_med={q([eng.mdd(e) for e in eqs_net])[0]:.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30} expected_P2={exp_combo[cost]:.4f}")
        if cost == 0.005:
            eng.summarize("eq3net cost=0.500%", eqs_net, dates, ret_yrs, ew_w)
            for leg in ("cold", "w4", "panic"):
                eng.summarize(f"{leg} cost=0.500%", legs[leg], dates, ret_yrs, ew_w)
        # --- cold removal best3 / best5% ---
        curves = {"base": [], "rm_best3": [], "rm_best5pct": []}; infos = []
        for sd in range(30):
            eq, tr = eng.run_cold(p, a, b, cost, sd)
            eq2, tr2, open_pos = run_cold_open(p, a, b, cost, sd)
            assert np.max(np.abs(eq2-eq)) < 1e-12 and len(tr2) == len(tr)
            assert all(abs(x[3]-y[3]) < 1e-12 and x[:3] == y[:3] for x, y in zip(tr2, tr))
            tr_all = tr + open_pos
            nets = np.array([t[3]-cost for t in tr])
            order = sorted(range(len(tr)), key=lambda j: (-nets[j], tr[j][0], tr[j][2]))
            k5 = int(math.ceil(0.05*len(tr)))
            reb = rebuild_cold(p, tr_all, set(), cost, a, b)
            assert np.max(np.abs(reb-eq)) < 1e-9, (cost, sd, np.max(np.abs(reb-eq)))
            curves["base"].append(eq)
            curves["rm_best3"].append(rebuild_cold(p, tr_all, set(order[:3]), cost, a, b))
            curves["rm_best5pct"].append(rebuild_cold(p, tr_all, set(order[:k5]), cost, a, b))
            infos.append(dict(sd=sd, tr=tr, nets=nets, order=order, k5=k5,
                              n_open=len(open_pos)))
        curves = {k: np.array(v) for k, v in curves.items()}
        base = curves["base"][:, -1]
        print(f"BASE1053 cold cost={cost:.3%} term_med={np.median(base):.4f} p10={np.percentile(base,10):.4f} p90={np.percentile(base,90):.4f} "
              f"ntr_med={np.median([len(i['tr']) for i in infos]):.1f} ntr_min={min(len(i['tr']) for i in infos)} ntr_max={max(len(i['tr']) for i in infos)} "
              f"k5_med={np.median([i['k5'] for i in infos]):.1f} k5_min={min(i['k5'] for i in infos)} k5_max={max(i['k5'] for i in infos)} "
              f"open_at_end_med={np.median([i['n_open'] for i in infos]):.1f} open_min={min(i['n_open'] for i in infos)} open_max={max(i['n_open'] for i in infos)} "
              f"seeds_gt1={int((base>1).sum())}/30 seeds_ge2={int((base>=2).sum())}/30")
        for name in ("rm_best3", "rm_best5pct"):
            v = curves[name][:, -1]; m, p10, p90 = q(v)
            ratio = v/base; rm_, r10, r90 = q(ratio)
            logshare = np.log(base/v)/np.log(base)
            dm, d10, d90 = q([eng.mdd(e) for e in curves[name]])
            seg = {nm: q(period_factors(curves[name], np.where(ret_yrs <= 2023, 0, 1), [0, 1])[kk])
                   for nm, kk in (("21_23", 0), ("24_26", 1))}
            if name == "rm_best5pct":
                assert abs(m-exp_cold_rm5[cost]) < 5e-5, (cost, m, exp_cold_rm5[cost])
            print(f"REMOVE1053 cold cost={cost:.3%} {name} term_med={m:.4f} p10={p10:.4f} p90={p90:.4f} "
                  f"ratio_of_medians={m/np.median(base):.4f} paired_ratio_med={rm_:.4f} paired_ratio_p10={r10:.4f} paired_ratio_p90={r90:.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
                  f"seg21_23_med={seg['21_23'][0]:.4f} seg24_26_med={seg['24_26'][0]:.4f} "
                  f"seeds_gt1={int((v>1).sum())}/30 seeds_ge2={int((v>=2).sum())}/30 "
                  f"logshare_removed_med={np.median(logshare):.4f} logshare_p10={np.percentile(logshare,10):.4f} logshare_p90={np.percentile(logshare,90):.4f}"
                  + (f" expected1049_rm5={exp_cold_rm5[cost]:.4f}" if name == "rm_best5pct" else ""))
        # base seg/mdd for contrast
        segb = {nm: q(period_factors(curves["base"], np.where(ret_yrs <= 2023, 0, 1), [0, 1])[kk])
                for nm, kk in (("21_23", 0), ("24_26", 1))}
        print(f"BASESEG1053 cold cost={cost:.3%} mdd_med={q([eng.mdd(e) for e in curves['base']])[0]:.4f} "
              f"seg21_23_med={segb['21_23'][0]:.4f} seg24_26_med={segb['24_26'][0]:.4f}")
        # best-net distribution rank1/2/3 and k5-th
        for rank in (1, 2, 3):
            vals = [i['nets'][i['order'][rank-1]] for i in infos]; m, p10, p90 = q(vals)
            print(f"BESTNET1053 cold cost={cost:.3%} rank{rank} net_med={m:.4f} p10={p10:.4f} p90={p90:.4f} min={min(vals):.4f} max={max(vals):.4f}")
        vals = [i['nets'][i['order'][i['k5']-1]] for i in infos]; m, p10, p90 = q(vals)
        print(f"BESTNET1053 cold cost={cost:.3%} rank_k5_last net_med={m:.4f} p10={p10:.4f} p90={p90:.4f} min={min(vals):.4f} max={max(vals):.4f}")
        # yearly factors base/rm3/rm5 + paired yearly ratio
        yf = {name: period_factors(curves[name], ret_yrs, range(2021, 2027)) for name in curves}
        for y in range(2021, 2027):
            parts = []
            for name in ("base", "rm_best3", "rm_best5pct"):
                m, p10, p90 = q(yf[name][y]); parts.append(f"{name}_med={m:.4f} {name}_p10={p10:.4f} {name}_p90={p90:.4f}")
            r3 = yf["rm_best3"][y]/yf["base"][y]; r5 = yf["rm_best5pct"][y]/yf["base"][y]
            print(f"YEAR1053 cold cost={cost:.3%} yr{y} " + " ".join(parts) +
                  f" paired_ratio_rm3_med={np.median(r3):.4f} paired_ratio_rm5_med={np.median(r5):.4f} "
                  f"rm5_seeds_yr_gt1={int((yf['rm_best5pct'][y]>1).sum())}/30 base_seeds_yr_gt1={int((yf['base'][y]>1).sum())}/30")
        # entry-year composition of best3 / best5 (per-seed counts, median)
        for name, kk in (("best3", lambda i: 3), ("best5pct", lambda i: i['k5'])):
            cnt = {y: [] for y in range(2021, 2027)}
            for i in infos:
                yrs = [int(p.days[i['tr'][j][0]][:4]) for j in i['order'][:kk(i)]]
                for y in cnt: cnt[y].append(yrs.count(y))
            print(f"ENTRY1053 cold cost={cost:.3%} {name} entry_year_count_med " +
                  " ".join(f"yr{y}={np.median(cnt[y]):.1f}" for y in range(2021, 2027)) +
                  " total_across_seeds " +
                  " ".join(f"yr{y}={sum(cnt[y])}" for y in range(2021, 2027)))
        # distinct stocks among per-seed best3 / best5
        for name, kk in (("best3", lambda i: 3), ("best5pct", lambda i: i['k5'])):
            c = Counter(); syms = set()
            for i in infos:
                for j in i['order'][:kk(i)]:
                    c[p.syms[i['tr'][j][2]]] += 1; syms.add(p.syms[i['tr'][j][2]])
            print(f"DISTINCT1053 cold cost={cost:.3%} {name} slots={sum(c.values())} distinct_stocks={len(syms)} "
                  f"top_repeat=" + ",".join(f"{k}x{v}" for k, v in c.most_common(5)))
        if cost == 0.005:
            for i in infos:
                sd = i['sd']
                b3 = ",".join(f"{p.syms[i['tr'][j][2]]}@{p.days[i['tr'][j][0]]}:{i['nets'][j]:.4f}" for j in i['order'][:3])
                print(f"SEED1053 seed={sd} n={len(i['tr'])} k5={i['k5']} open={i['n_open']} "
                      f"base={curves['base'][sd,-1]:.4f} rm3={curves['rm_best3'][sd,-1]:.4f} rm5={curves['rm_best5pct'][sd,-1]:.4f} best3={b3}")
    print("TRIALS1053 trials=1; descriptive cold dependence (remove best3/best5pct per seed + yearly, 3 cost tiers same accounting), 0 new parameters, 0 search, no filter; engine 981, removal convention 1036/1049, panel 942 ext; hist ~15000 param sets selection bias not removed")
    print("NOTE1053 accounting removal not tradable rerun (capital cascade accounted, selection cascade not rerun: slot timing/held set/RNG picks/replacement unknown); best ex post by slot net rate r-cost, entry-capital weight not in ranking; open-at-end positions never removed (MTM, no exit cost), later gains unverified; "
          "2026-12-09..11 isST placeholder False/amount NaN unverified (942); dividend adjustment unverified; slippage beyond fixed cost unverified; delisted final-crash completeness unverified; seeds share candidate pool/gate, not independent; yearly medians not multiplicative, 2026 partial to 2026-12-11. Paper only, no orders.")
    print("DONE1053")

if __name__ == "__main__":
    main()
