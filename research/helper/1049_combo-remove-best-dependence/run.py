#!/usr/bin/env python3
"""1049 three-leg combo dependence: remove best 5% trades of each leg
(accounting) and recombine combo; vs single-leg removal. Paper only, no orders.
Engine imported from ~/workspace/helper981/run.py (Panel, run_cold/run_w4/
run_panic, combine monthly rebalance); panel ~/workspace/helper942 two npz;
window 2021-01-04..2026-12-11; 30 paired seeds (panic deterministic);
costs 0.25/0.5/1%. Zero new parameters, descriptive only.

Accounting removal (1036 convention extended to three legs, NOT a rerun):
- Trade net rate: cold/panic net = r - cost (slot factor 1+net); W4
  net = f*(r - cost), f = 1wan lot fraction (1036). Best = largest net
  within that leg-seed (ties: earlier entry, then symbol index).
  Best 5%: k = ceil(0.05 * n_trades_of_leg_seed).
- Removal: removed trade factor set to 1 (its whole holding-period MTM and
  exit gain zeroed; slot value stays at entry capital during that trade),
  no replacement pick, slot occupation / entry-exit dates unchanged,
  subsequent trades in the same slot keep their own net rates on the
  post-removal slot capital. Leg daily curve rebuilt slot by slot from the
  baseline trade list (slot chaining by entry capital); baseline rebuild
  asserted identical to engine eq curve (<1e-9) for every leg/seed/cost.
  Cold/panic positions still open at 2026-12-11 (exit day beyond window;
  engine terminal is their MTM, no exit cost) are not in the closed-trade
  ranking pool and are never removed; their MTM path is replayed on the
  post-removal slot capital. Open count reported per leg (LEG1049).
  W4 removed terminal therefore = baseline / prod(removed factors) exactly
  (asserted vs 1036). Cold/panic leg terminal is a sum over slots, no such
  division identity.
- Recombination approximation (declared): monthly-rebalance weights and
  turnover cost are held at the BASELINE combo path (drifted daily weights
  w_t and rebalance tau*c deductions from the unremoved combo, per seed);
  only leg daily returns are replaced by the removed-leg returns:
  r_t = w_t . R'_t. True recombination would let weights drift with the
  removed returns; that feedback is deliberately excluded to isolate the
  leg-removal effect. Baseline scenario under fixed weights asserted
  identical to eng.combine eq curve.
- Scenarios: base / remove cold best5% only / W4 only / panic only /
  all three legs. Panic leg deterministic: same 120 trades, same k, every
  seed; combo seed variation then comes from cold/W4 pairing only.
"""
import os, math, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

def run_slot_open(p, leg, a, b, cost, seed):
    """Verbatim copy of eng.run_cold / eng.run_panic loops, additionally
    returning positions still open at b (engine eq[-1] is their MTM value;
    they are NOT in the closed-trade list). Asserted vs engine in main."""
    rng = np.random.default_rng(seed); K = 8 if leg == 'cold' else 3
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if leg == 'cold':
                cond = i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b)
            else:
                cond = i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b)
            if cond:
                r = (p.P[t, i]/p.P[ent[j], i]-1) if leg == 'cold' else (p.Cf[t, i]/p.Cf[ent[j], i]-1)
                cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if leg == 'cold':
            if t < b and p.above[t-1]:
                cand = np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]
                free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
                cl = [int(i) for i in cand if i not in held]
                if free and cl:
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
        else:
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
            if hold[j] >= 0:
                v[j] = cap[j] * (p.P[t, hold[j]]/p.P[ent[j], hold[j]] if leg == 'cold'
                                 else p.Cf[t, hold[j]]/p.Cf[ent[j], hold[j]])
        eq[t-a] = v.sum()
    open_pos = [(ent[j], b+1, hold[j], 0.0, float(entcap[j]))
                for j in range(K) if hold[j] >= 0]
    return eq, trades, open_pos

def trade_net(leg, tr, cost):
    if leg == 'w4':
        return tr[5] * (tr[3] - cost)      # f*(r-cost), 1036
    return tr[3] - cost                    # cold/panic slot factor 1+r-cost

def best5_idx(leg, trs, cost):
    nets = np.array([trade_net(leg, t, cost) for t in trs])
    order = sorted(range(len(trs)), key=lambda j: (-nets[j], trs[j][0], trs[j][2]))
    k = int(math.ceil(0.05 * len(trs)))
    return set(order[:k]), k, nets, order

def rebuild_slot_leg(p, leg, trs, removed, cost, a, b):
    """Cold (K=8) / panic (K=3): chain trades into slots by entry capital,
    replay slot values day by day. removed=set of trade indices (in trs)."""
    K = 8 if leg == 'cold' else 3
    # chain: slot state (cap, free_day); trade entcap must match slot cap
    slots = [[] for _ in range(K)]
    slot_cap = [1.0 / K] * K
    slot_free = [a] * K
    order = sorted(range(len(trs)), key=lambda j: (trs[j][0], trs[j][1], trs[j][2]))
    for j in order:
        en, x, i, r, entcap = trs[j]
        cands = [s for s in range(K)
                 if slot_free[s] <= en and abs(slot_cap[s] - entcap) < 1e-9]
        assert cands, (leg, j, trs[j], slot_cap, slot_free)
        s = cands[0]
        slots[s].append(j)
        slot_cap[s] = entcap * (1 + r - cost)
        slot_free[s] = x
    eq = np.zeros(b - a + 1)
    for s in range(K):
        cap = 1.0 / K
        js = sorted(slots[s], key=lambda j: trs[j][0])
        ptr = 0
        for t in range(a, b + 1):
            # exit of current trade first (engine order), then possible entry
            if ptr < len(js) and trs[js[ptr]][1] == t and trs[js[ptr]][0] < t:
                j = js[ptr]
                if j not in removed:
                    cap *= (1 + trs[j][3] - cost)
                ptr += 1
            if ptr < len(js) and trs[js[ptr]][0] <= t < trs[js[ptr]][1]:
                j = js[ptr]; en, x, i, r, entcap = trs[j]
                if j in removed:
                    val = cap
                elif leg == 'cold':
                    val = cap * p.P[t, i] / p.P[en, i]
                else:
                    val = cap * p.Cf[t, i] / p.Cf[en, i]
            elif ptr < len(js) and trs[js[ptr]][0] == trs[js[ptr]][1] == t:
                j = js[ptr]  # entry==exit same day (final-day close): factor applied
                if j not in removed:
                    cap *= (1 + trs[j][3] - cost)
                ptr += 1
                val = cap
            else:
                val = cap
            eq[t - a] += val
    return eq

def rebuild_w4(p, trs, removed, cost, a, b):
    cap = 1.0
    eq = np.ones(b - a + 1)
    js = sorted(range(len(trs)), key=lambda j: trs[j][0])
    ptr = 0
    for t in range(a, b + 1):
        if ptr < len(js) and trs[js[ptr]][1] == t and trs[js[ptr]][0] < t:
            j = js[ptr]
            if j not in removed:
                cap *= (1 + trs[j][5] * (trs[j][3] - cost))
            ptr += 1
        if ptr < len(js) and trs[js[ptr]][0] <= t < trs[js[ptr]][1]:
            j = js[ptr]; en, x, i, r, capb, f, px = trs[j]
            eq[t - a] = cap if j in removed else cap * (1 + f * (p.Cf[t, i] / px - 1))
        elif ptr < len(js) and trs[js[ptr]][0] == trs[js[ptr]][1] == t:
            j = js[ptr]
            if j not in removed:
                cap *= (1 + trs[j][5] * (trs[j][3] - cost))
            ptr += 1
            eq[t - a] = cap
        else:
            eq[t - a] = cap
    return eq

def rebuild(p, leg, trs, removed, cost, a, b):
    if leg == 'w4':
        return rebuild_w4(p, trs, removed, cost, a, b)
    return rebuild_slot_leg(p, leg, trs, removed, cost, a, b)

def baseline_weights(leg_rets, dates, rebal_cost):
    """Same arithmetic as eng.combine mode='eq'; also returns daily weights
    w_t (before day t+1 return) and rebalance cost factor per day."""
    R = leg_rets.T; n = len(R); months = [d[:7] for d in dates]
    w = np.array([1/3, 1/3, 1/3]); val = 1.0; eq = [1.0]
    W = np.zeros((n, 3)); cf = np.ones(n); turns = []
    for t in range(n):
        if months[t+1] != months[t]:
            target = np.array([1/3, 1/3, 1/3])
            turn = float(np.abs(target - w).sum() / 2); turns.append(turn); w = target
            cf[t] = 1 - turn * rebal_cost
            val *= cf[t]
        W[t] = w
        r = float(w @ R[t]); val *= (1 + r); eq.append(val)
        w = w * (1 + R[t]) / (1 + r)
    return np.array(eq), W, cf, turns

def combine_fixed(leg_rets, W, cf):
    R = leg_rets.T
    r = np.sum(W * R, axis=1)
    return np.concatenate([[1.0], np.cumprod(cf * (1 + r))])

def curve_stats(eqs, ret_yrs):
    eqs = np.asarray(eqs, float)
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = q(eqs[:, -1])
    dm, d10, d90 = q([eng.mdd(e) for e in eqs])
    seg = {}
    for nm, m in (("seg21_23", ret_yrs <= 2023), ("seg24_26", ret_yrs >= 2024)):
        seg[nm] = q([np.prod(1 + rets[k, m]) for k in range(len(eqs))])
    return tm, t10, t90, dm, d10, d90, seg

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1049 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    by = eng.w4_events(p, a, b)
    print(f"WINDOW1049 {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1049 accounting removal best5pct per leg-seed (k=ceil(0.05n), net: cold/panic r-cost, W4 f*(r-cost) 1036; factor set 1, MTM zeroed, no replacement, slot/dates unchanged), not rerun; combo recombine with BASELINE drifted weights+tau*c held fixed (declared approximation); scenarios base/rm_cold/rm_w4/rm_panic/rm_all; 30 paired seeds panic deterministic; trials=1 descriptive, 0 new params")
    exp_combo = {0.0025: 3.3397, 0.005: 2.6656, 0.01: 1.6991}
    exp_leg = {0.0025: dict(cold=2.4714, w4=4.8644, panic=2.4369),
               0.005: dict(cold=1.9978, w4=3.4146, panic=2.2082),
               0.01: dict(cold=1.3029, w4=1.6782, panic=1.8118)}
    exp_w4_rm5 = {0.0025: 1.4315, 0.005: 1.0204, 0.01: 0.5174}  # 1036
    for cost in eng.COSTS:
        # baseline legs + removed legs, per seed (panic seed0 repeated)
        leg_base, leg_rm, leg_info = {}, {}, {}
        for leg in ("cold", "w4", "panic"):
            seeds = range(30) if leg in ("cold", "w4") else [0]
            base_eqs, rm_eqs, infos = [], [], []
            for sd in seeds:
                if leg == "cold": eq, tr = eng.run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = eng.run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = eng.run_panic(p, a, b, cost, sd)
                removed, k, nets, order = best5_idx(leg, tr, cost)
                tr_all = tr
                n_open = 0
                if leg in ("cold", "panic"):
                    eq2, tr2, open_pos = run_slot_open(p, leg, a, b, cost, sd)
                    assert np.max(np.abs(eq2 - eq)) < 1e-12 and len(tr2) == len(tr)
                    assert all(abs(x[3]-y[3]) < 1e-12 and x[:3] == y[:3] for x, y in zip(tr2, tr))
                    tr_all = tr + open_pos; n_open = len(open_pos)
                reb = rebuild(p, leg, tr_all, set(), cost, a, b)
                assert np.max(np.abs(reb - eq)) < 1e-9, (leg, cost, sd, np.max(np.abs(reb - eq)))
                rm = rebuild(p, leg, tr_all, removed, cost, a, b)
                if leg == 'w4':
                    ident = eq[-1] / float(np.prod(1 + nets[sorted(removed)]))
                    assert abs(rm[-1] - ident) < 1e-9, (cost, sd, rm[-1], ident)
                base_eqs.append(eq); rm_eqs.append(rm)
                infos.append(dict(n=len(tr), k=k, n_open=n_open, thr=float(nets[order[k-1]]),
                                  best=float(nets[order[0]]),
                                  rm_factor_prod=float(np.prod(1 + nets[sorted(removed)]))))
            leg_base[leg] = np.array(base_eqs); leg_rm[leg] = np.array(rm_eqs)
            leg_info[leg] = infos
            tm, t10, t90 = q(leg_base[leg][:, -1])
            assert abs(tm - exp_leg[cost][leg]) < 5e-5, (leg, cost, tm)
            print(f"LEG1049 {leg} cost={cost:.3%} base_term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} expected_P2={exp_leg[cost][leg]:.4f} "
                  f"ntr_med={np.median([i['n'] for i in infos]):.1f} ntr_min={min(i['n'] for i in infos)} ntr_max={max(i['n'] for i in infos)} "
                  f"k5_med={np.median([i['k'] for i in infos]):.1f} k5_min={min(i['k'] for i in infos)} k5_max={max(i['k'] for i in infos)} "
                  f"open_at_end_med={np.median([i['n_open'] for i in infos]):.1f} "
                  f"best_net_med={np.median([i['best'] for i in infos]):.4f} kth_net_med={np.median([i['thr'] for i in infos]):.4f}")
            # single-leg removal对照
            rm_eqs30 = np.repeat(leg_rm[leg], 30, axis=0) if leg == 'panic' else leg_rm[leg]
            base30 = np.repeat(leg_base[leg], 30, axis=0) if leg == 'panic' else leg_base[leg]
            tm2, t102, t902, dm, d10, d90, seg = curve_stats(rm_eqs30, ret_yrs)
            ratio = rm_eqs30[:, -1] / base30[:, -1]; rm_, r10, r90 = q(ratio)
            if leg == 'w4':
                assert abs(tm2 - exp_w4_rm5[cost]) < 5e-5, (cost, tm2)
            print(f"LEGRM1049 {leg} cost={cost:.3%} rm_term_med={tm2:.4f} p10={t102:.4f} p90={t902:.4f} "
                  f"paired_ratio_med={rm_:.4f} paired_ratio_p10={r10:.4f} paired_ratio_p90={r90:.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
                  f"seg21_23_med={seg['seg21_23'][0]:.4f} seg24_26_med={seg['seg24_26'][0]:.4f} "
                  f"seeds_gt1={int((rm_eqs30[:,-1]>1).sum())}/30 seeds_ge2={int((rm_eqs30[:,-1]>=2).sum())}/30"
                  + (f" expected1036_rm5={exp_w4_rm5[cost]:.4f}" if leg == 'w4' else ""))
        # combo scenarios with baseline weights fixed
        def leg_rets(sd, rm_legs):
            out = []
            for leg in ("cold", "w4", "panic"):
                src = leg_rm[leg] if leg in rm_legs else leg_base[leg]
                eq = src[0] if leg == 'panic' else src[sd]
                out.append(eq[1:] / eq[:-1] - 1)
            return np.array(out)
        scenarios = {"base": (), "rm_cold": ("cold",), "rm_w4": ("w4",),
                     "rm_panic": ("panic",), "rm_all": ("cold", "w4", "panic")}
        combo = {}
        for name, rm_legs in scenarios.items():
            eqs = []
            for sd in range(30):
                lr_base = leg_rets(sd, ())
                eq_b, W, cf, turns = baseline_weights(lr_base, dates, cost)
                if name == "base":
                    eq_chk, _, _ = eng.combine(lr_base, dates, "eq", cost)
                    assert np.max(np.abs(eq_b - eq_chk)) < 1e-12
                    eqs.append(eq_b)
                else:
                    eqs.append(combine_fixed(leg_rets(sd, rm_legs), W, cf))
            combo[name] = np.array(eqs)
        bm = float(np.median(combo["base"][:, -1]))
        assert abs(bm - exp_combo[cost]) < 5e-5, (cost, bm, exp_combo[cost])
        for name in scenarios:
            eqs = combo[name]
            tm, t10, t90, dm, d10, d90, seg = curve_stats(eqs, ret_yrs)
            ratio = eqs[:, -1] / combo["base"][:, -1]; rm_, r10, r90 = q(ratio)
            logshare = np.log(combo["base"][:, -1] / eqs[:, -1]) / np.log(combo["base"][:, -1])
            print(f"COMBO1049 {name} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"ratio_of_medians={tm/bm:.4f} paired_ratio_med={rm_:.4f} paired_ratio_p10={r10:.4f} paired_ratio_p90={r90:.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
                  f"seg21_23_med={seg['seg21_23'][0]:.4f} seg21_23_p10={seg['seg21_23'][1]:.4f} seg21_23_p90={seg['seg21_23'][2]:.4f} "
                  f"seg24_26_med={seg['seg24_26'][0]:.4f} seg24_26_p10={seg['seg24_26'][1]:.4f} seg24_26_p90={seg['seg24_26'][2]:.4f} "
                  f"seeds_gt1={int((eqs[:,-1]>1).sum())}/30 seeds_ge2={int((eqs[:,-1]>=2).sum())}/30 "
                  f"logshare_removed_med={np.median(logshare):.4f} logshare_p10={np.percentile(logshare,10):.4f} logshare_p90={np.percentile(logshare,90):.4f}"
                  + (f" expected_P2={exp_combo[cost]:.4f}" if name == "base" else ""))
        if cost == 0.005:
            for sd in range(30):
                print(f"SEED1049 seed={sd} base={combo['base'][sd,-1]:.4f} rm_cold={combo['rm_cold'][sd,-1]:.4f} "
                      f"rm_w4={combo['rm_w4'][sd,-1]:.4f} rm_panic={combo['rm_panic'][sd,-1]:.4f} rm_all={combo['rm_all'][sd,-1]:.4f} "
                      f"leg_cold_rm={leg_rm['cold'][sd,-1]:.4f} leg_w4_rm={leg_rm['w4'][sd,-1]:.4f} leg_panic_rm={leg_rm['panic'][0,-1]:.4f}")
    print("TRIALS1049 trials=1; descriptive combo dependence (remove best5pct per leg, 4 scenarios x 3 cost tiers, same accounting), 0 new parameters, 0 search, no filter; engine 981 combine, removal convention 1036, panel 942 ext; hist ~15000 param sets selection bias not removed")
    print("NOTE1049 accounting removal not tradable rerun (slot freed in reality, replacement unknown); combo weights/turnover held at baseline path (declared approximation, drift feedback excluded); "
          "cold/panic best ranked by slot net rate r-cost (entry-capital weight not in ranking), W4 by f*(r-cost) (1036); panic deterministic, same removed set all seeds; "
          "2026-12-09..11 isST placeholder False/amount NaN unverified (942); dividend adjustment unverified; slippage/auction-band fill beyond fixed cost unverified; "
          "delisted final-crash completeness unverified; rebalance tau*c combined convention unverified; seeds share signal pools, not independent. Paper only, no orders.")
    print("DONE1049")

if __name__ == "__main__":
    main()
