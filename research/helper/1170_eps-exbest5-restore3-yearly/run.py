#!/usr/bin/env python3
"""1170 eps ex-best5 restore panic-2024 three trades: yearly/segment composition.
Descriptive only, no filter. 1162: restoring all 3 panic-2024 removed trades
(sz002016 rank1 2024-11-04, sz002786 rank3 + sz002888 rank4 2024-02-06)
drops panic remaining-removed 2024 share 0.5682->0.1423, argmax ->2022;
1147 eps-two full ex-best5 terminal median 2.1780->0.9828.
This item: eps-two ex-best5 with ONLY those 3 restored (panic removed 6->3,
epscold still rm-best5 per seed, baseline weights fixed, 1049 accounting):
terminal/MDD/yearly factors/remaining-removed yearly+segment logpts&shares
for panic leg and eps-two combo, vs full-removal and baseline, all costs,
0.5% headline; verify share 0.1423. Inherited machinery/asserts from 1162.
trials=1, 0 new params, no search/filter. Paper only, no orders.
Window 2021-01-04..2026-12-11, panel 942 ext (12-09..11 isST placeholder
False, amount/turnover NaN, unverified)."""
import os, sys, math, hashlib, warnings, importlib.util
from collections import Counter
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def pct(v, p): return float(np.percentile(np.asarray(v, float), p))
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

# ---- 1153 verbatim machinery ----
def run_slot_open(p, leg, a, b, cost, seed):
    rng = np.random.default_rng(seed); K = 8 if leg != 'panic' else 3
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if leg != 'panic':
                cond = i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b)
            else:
                cond = i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b)
            if cond:
                r = (p.P[t, i]/p.P[ent[j], i]-1) if leg != 'panic' else (p.Cf[t, i]/p.Cf[ent[j], i]-1)
                cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if leg != 'panic':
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
                v[j] = cap[j] * (p.P[t, hold[j]]/p.P[ent[j], hold[j]] if leg != 'panic'
                                 else p.Cf[t, hold[j]]/p.Cf[ent[j], hold[j]])
        eq[t-a] = v.sum()
    open_pos = [(ent[j], b+1, hold[j], 0.0, float(entcap[j]))
                for j in range(K) if hold[j] >= 0]
    return eq, trades, open_pos

def best5_idx(trs, cost):
    nets = np.array([t[3] - cost for t in trs])
    order = sorted(range(len(trs)), key=lambda j: (-nets[j], trs[j][0], trs[j][2]))
    k = int(math.ceil(0.05 * len(trs)))
    return set(order[:k]), k, nets, order

def rebuild_slot_leg(p, leg, trs, removed, cost, a, b):
    K = 8 if leg != 'panic' else 3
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
            if ptr < len(js) and trs[js[ptr]][1] == t and trs[js[ptr]][0] < t:
                j = js[ptr]
                if j not in removed:
                    cap *= (1 + trs[j][3] - cost)
                ptr += 1
            if ptr < len(js) and trs[js[ptr]][0] <= t < trs[js[ptr]][1]:
                j = js[ptr]; en, x, i, r, entcap = trs[j]
                if j in removed:
                    val = cap
                elif leg != 'panic':
                    val = cap * p.P[t, i] / p.P[en, i]
                else:
                    val = cap * p.Cf[t, i] / p.Cf[en, i]
            elif ptr < len(js) and trs[js[ptr]][0] == trs[js[ptr]][1] == t:
                j = js[ptr]
                if j not in removed:
                    cap *= (1 + trs[j][3] - cost)
                ptr += 1
                val = cap
            else:
                val = cap
            eq[t - a] += val
    return eq

def baseline_weights(leg_rets, dates, rebal_cost):
    R = leg_rets.T; n = len(R); k = R.shape[1]
    months = [d[:7] for d in dates]
    w = np.full(k, 1.0/k); val = 1.0; eq = [1.0]
    W = np.zeros((n, k)); cf = np.ones(n); turns = []
    for t in range(n):
        if months[t+1] != months[t]:
            target = np.full(k, 1.0/k)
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
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1170 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    years = [2021, 2022, 2023, 2024, 2025, 2026]
    print(f"WINDOW1170 {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1170 1157/1153 verbatim: accounting removal best5pct per leg-seed (k=ceil(0.05n), net=r-cost, "
          "factor set 1, MTM zeroed, no replacement, slot/dates unchanged; 1049), not rerun; "
          "eps-two=epscold(1132 maskA&PIT_epsTTM>0)+panic 1/2 baseline-weights-fixed recombine; "
          "panic deterministic 1 run, epscold 30 seeds; NEW descriptive only: LOO-A restore-one of panic-2024 "
          "3 removed trades (removed 6->5, remaining removed-vs-baseline year logpts/share2024 + panic/combo "
          "terminals), LOO-B drop-one-zeroed-then-re-best5 on remaining 119 (panic only), restore Feb06-pair/all3; "
          "trials=1, 0 new params, no rule/filter/search")

    # eps PIT panel, verbatim 1153 construction
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1170 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} "
          f"epsTTM_nan={int(fin['epsTTM'].isna().sum())}")
    days_arr = np.array(p.days)
    eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}
    matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx:
            continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    mask_orig = p.maskA.copy()
    mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1)
    print(f"POOL1170 maskA_cells={int(mask_orig[sl].sum())} eps_pos_cells={int(mask_eps[sl].sum())} "
          f"fin_codes_matched={matched}/{fin['code'].nunique()}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1170 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    exp_leg = {0.0025: dict(epscold=2.3912, panic=2.4369),
               0.005: dict(epscold=1.9868, panic=2.2082),
               0.01: dict(epscold=1.3652, panic=1.8118)}
    exp_combo_base = {0.0025: 2.5198, 0.005: 2.1780, 0.01: 1.6293}
    exp_combo_rm = {0.0025: 1.1286, 0.005: 0.9828, 0.01: 0.7457}

    def yearly_factors(eqs):
        eqs = np.atleast_2d(eqs); rets = eqs[:, 1:]/eqs[:, :-1]-1
        return np.array([[np.prod(1+rets[k, ret_yrs == y]) for y in years]
                         for k in range(len(eqs))])

    store = {}   # cost -> dict leg_base/leg_rm/combo/trades(0.5% only kept full)
    for cost in eng.COSTS:
        leg_base, leg_rm, trade_store = {}, {}, {}
        for leg in ("epscold", "panic"):
            p.maskA = mask_eps if leg == "epscold" else mask_orig
            seeds = range(30) if leg != "panic" else [0]
            base_eqs, rm_eqs, infos, trade_list = [], [], [], []
            for sd in seeds:
                if leg == "panic":
                    eq, tr, _ = eng.run_panic(p, a, b, cost, sd)
                else:
                    eq, tr = eng.run_cold(p, a, b, cost, sd)
                removed, k, nets, order = best5_idx(tr, cost)
                eq2, tr2, open_pos = run_slot_open(p, leg, a, b, cost, sd)
                assert np.max(np.abs(eq2 - eq)) < 1e-12 and len(tr2) == len(tr)
                tr_all = tr + open_pos
                reb = rebuild_slot_leg(p, leg, tr_all, set(), cost, a, b)
                assert np.max(np.abs(reb - eq)) < 1e-9, (leg, cost, sd)
                rm = rebuild_slot_leg(p, leg, tr_all, removed, cost, a, b)
                base_eqs.append(eq); rm_eqs.append(rm)
                trade_list.append((list(tr), set(removed), list(open_pos), list(order)))
                infos.append(dict(n=len(tr), k=k, n_open=len(open_pos),
                                  thr=float(nets[order[k-1]]), best=float(nets[order[0]])))
            leg_base[leg] = np.array(base_eqs); leg_rm[leg] = np.array(rm_eqs)
            trade_store[leg] = trade_list
            tm, t10, t90 = q(leg_base[leg][:, -1])
            assert abs(tm - exp_leg[cost][leg]) < 5e-5, (leg, cost, tm)
            rm30 = np.repeat(leg_rm[leg], 30, axis=0) if leg == "panic" else leg_rm[leg]
            base30 = np.repeat(leg_base[leg], 30, axis=0) if leg == "panic" else leg_base[leg]
            tm2, t102, t902, dm, d10, d90, seg = curve_stats(rm30, ret_yrs)
            dmb = med([eng.mdd(e) for e in base30])
            print(f"LEG1170 {leg} cost={cost:.3%} base_term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"base_mdd_med={dmb:.4f} rm_term_med={tm2:.4f} rm_p10={t102:.4f} rm_p90={t902:.4f} "
                  f"rm_mdd_med={dm:.4f} rm_mdd_p10={d10:.4f} rm_mdd_p90={d90:.4f} "
                  f"rm_seg21_23_med={seg['seg21_23'][0]:.4f} rm_seg24_26_med={seg['seg24_26'][0]:.4f} "
                  f"ntr_seed0={infos[0]['n']} ntr_med={np.median([i['n'] for i in infos]):.1f} "
                  f"k5_med={np.median([i['k'] for i in infos]):.1f} "
                  f"open_at_end_med={np.median([i['n_open'] for i in infos]):.1f} "
                  f"best_net_med={np.median([i['best'] for i in infos]):.4f} "
                  f"kth_net_med={np.median([i['thr'] for i in infos]):.4f} nseeds={len(base_eqs)}")
            # leg year removed shares at this cost (cost robustness of the two peaks)
            bf, rf = yearly_factors(base30), yearly_factors(rm30)
            rem = np.log(bf) - np.log(rf); tot = rem.sum(1)
            print(f"LEGYEAR1170 {leg} cost={cost:.3%} removed_share_med="
                  + "/".join(f"{med(rem[:, j]/tot):.4f}" for j in range(6))
                  + f" removed_logpts_med=" + "/".join(f"{med(rem[:, j]):.4f}" for j in range(6))
                  + f" total_removed_logpts_med={med(tot):.4f}")
        p.maskA = mask_orig
        # eps-two combo base / rm_both, baseline weights fixed (1153)
        combo = {}
        for name, rm_legs in (("base", ()), ("rm_both", ("epscold", "panic"))):
            eqs = []
            for sd in range(30):
                def leg_rets(rm_legs=rm_legs, sd=sd):
                    out = []
                    for leg in ("epscold", "panic"):
                        src = leg_rm[leg] if leg in rm_legs else leg_base[leg]
                        eq = src[0] if leg == "panic" else src[sd]
                        out.append(eq[1:] / eq[:-1] - 1)
                    return np.array(out)
                if name == "base":
                    base_eq, W, cf, turns = baseline_weights(leg_rets(()), dates, cost)
                    combo.setdefault("_Wcf", []).append((W, cf, turns))
                    eqs.append(base_eq)
                else:
                    W, cf, turns = combo["_Wcf"][sd]
                    eqs.append(combine_fixed(leg_rets(rm_legs), W, cf))
            combo[name] = np.array(eqs)
        wcf = combo.pop("_Wcf"); turns = wcf[0][2]
        for name, exp in (("base", exp_combo_base[cost]), ("rm_both", exp_combo_rm[cost])):
            tm, t10, t90, dm, d10, d90, seg = curve_stats(combo[name], ret_yrs)
            assert abs(tm - exp) < 5e-5, (name, cost, tm, exp)
            print(f"COMBO1170 eps-two {name} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
                  f"seg21_23_med={seg['seg21_23'][0]:.4f} seg24_26_med={seg['seg24_26'][0]:.4f} "
                  f"seeds_gt1={int((combo[name][:, -1] > 1).sum())}/30 "
                  f"seeds_ge2={int((combo[name][:, -1] >= 2).sum())}/30 "
                  f"turn_mean_seed0={np.mean(turns):.4f} n_rebal={len(turns)} expected1157={exp:.4f}")
        store[cost] = dict(leg_base=leg_base, leg_rm=leg_rm, combo=combo,
                           trades=trade_store, wcf=wcf)
    print("ASSERT1170 leg base terms + eps-two base/rm_both terms all costs match 1157/1153 (4dp); "
          "baseline slot rebuild = engine eq (<1e-9) every leg/seed/cost")

    # ---- 0.5% curves / weekly t / rolling (CURVE959) ----
    s5 = store[0.005]
    eng.summarize("eps-two-base cost=0.500%", s5["combo"]["base"], dates, ret_yrs, ew_w)
    eng.summarize("eps-two-rm_both cost=0.500%", s5["combo"]["rm_both"], dates, ret_yrs, ew_w)
    eng.summarize("epscold-rm5 cost=0.500%", s5["leg_rm"]["epscold"], dates, ret_yrs, ew_w)
    eng.summarize("panic-rm5 cost=0.500%",
                  np.repeat(s5["leg_rm"]["panic"], 30, axis=0), dates, ret_yrs, ew_w)
    eng.summarize("panic-base cost=0.500%",
                  np.repeat(s5["leg_base"]["panic"], 30, axis=0), dates, ret_yrs, ew_w)
    eng.summarize("epscold-base cost=0.500%", s5["leg_base"]["epscold"], dates, ret_yrs, ew_w)

    def decomp(tag, base_eqs, rm_eqs):
        bf, rf = yearly_factors(base_eqs), yearly_factors(rm_eqs)
        bl, rl = np.log(bf), np.log(rf); rem = bl - rl; tot = rem.sum(1)
        assert np.max(np.abs(tot - np.log(base_eqs[:, -1]/rm_eqs[:, -1]))) < 1e-9
        share = rem / tot[:, None]
        for j, y in enumerate(years):
            print(f"YEAR1170 {tag} yr={y} base_fac_med={med(bf[:, j]):.4f} rm_fac_med={med(rf[:, j]):.4f} "
                  f"removed_logpts_med={med(rem[:, j]):.4f} removed_share_med={med(share[:, j]):.4f} "
                  f"removed_share_p10={pct(share[:, j], 10):.4f} removed_share_p90={pct(share[:, j], 90):.4f} "
                  f"base_logshare_med={med(bl[:, j]/bl.sum(1)):.4f} "
                  f"seeds_argmax_removed={int((np.argmax(rem, axis=1) == j).sum())}/{len(rf)}")
        for nm, cols in (("seg21_23", [0, 1, 2]), ("seg24_26", [3, 4, 5])):
            srem = rem[:, cols].sum(1)
            print(f"SEG1170 {tag} {nm} removed_logpts_med={med(srem):.4f} "
                  f"removed_share_med={med(srem/tot):.4f} "
                  f"base_fac_med={med(np.exp(bl[:, cols].sum(1))):.4f} "
                  f"rm_fac_med={med(np.exp(rl[:, cols].sum(1))):.4f}")
        srt = np.sort(share, axis=1)[:, ::-1]; hhi = (share**2).sum(1)
        print(f"CONC1170 {tag} total_removed_logpts_med={med(tot):.4f} "
              f"top1_share_med={med(srt[:, 0]):.4f} top2_share_med={med(srt[:, :2].sum(1)):.4f} "
              f"hhi_med={med(hhi):.4f} eff_years_med={med(1/hhi):.4f} "
              f"rm_term_med={med(rm_eqs[:, -1]):.4f} base_term_med={med(base_eqs[:, -1]):.4f}")
        return rem, tot, share

    rem_panic, tot_panic, share_panic = decomp(
        "panic-rm5 cost=0.500%",
        np.repeat(s5["leg_base"]["panic"], 30, axis=0),
        np.repeat(s5["leg_rm"]["panic"], 30, axis=0))
    assert abs(med(share_panic[:, 3]) - 0.5682) < 5e-5
    rem_eps, tot_eps, share_eps = decomp(
        "epscold-rm5 cost=0.500%", s5["leg_base"]["epscold"], s5["leg_rm"]["epscold"])
    assert abs(med(share_eps[:, 4]) - 0.3030) < 5e-5
    decomp("eps-two-rm_both cost=0.500%", s5["combo"]["base"], s5["combo"]["rm_both"])
    print("ASSERT1170 panic 2024 removed share=0.5682 and epscold 2025 removed share=0.3030 match 1157/1153 (4dp)")

    cost = 0.005
    # ================= panic 6 removed trades, per-trade =================
    tr, removed, open_pos, order = s5["trades"]["panic"][0]
    tr_all = tr + open_pos
    rm_all_eq = s5["leg_rm"]["panic"][0]
    base_eq = s5["leg_base"]["panic"][0]
    yf_base = yearly_factors(base_eq)[0]; yf_rm = yearly_factors(rm_all_eq)[0]
    rem_y = np.log(yf_base) - np.log(yf_rm); tot_rem = rem_y.sum()
    slot_logs = {j: math.log(1 + tr[j][3] - cost) for j in removed}
    slot_tot = sum(slot_logs.values())
    rank_of = {j: r + 1 for r, j in enumerate(order)}
    print(f"PANIC6NOTE1170 n_trades={len(tr)} k={len(removed)} open_at_end={len(open_pos)} "
          f"total_removed_logpts={tot_rem:.4f} removed_logpts_2024={rem_y[3]:.4f} "
          f"share2024={rem_y[3]/tot_rem:.4f} slot_logsum6={slot_tot:.4f} "
          f"marginal=restore-one-others-removed log factor ratio")
    marg = {}
    for j in sorted(removed, key=lambda j: rank_of[j]):
        en, x, i, r, entcap = tr[j]
        eq_rest = rebuild_slot_leg(p, "panic", tr_all, removed - {j}, cost, a, b)
        yf_rest = yearly_factors(eq_rest)[0]
        m_y = np.log(yf_rest) - np.log(yf_rm)
        marg[j] = m_y
        print(f"PANIC6TRADE1170 rank={rank_of[j]} sym={p.syms[i]} entry={p.days[en]} exit={p.days[x]} "
              f"hold_td={x-en} gross_r={r:.4f} net_r={r-cost:.4f} slot_log={slot_logs[j]:.4f} "
              f"slot_logshare6={slot_logs[j]/slot_tot:.4f} entcap_leg={entcap:.4f} "
              f"trigger_day={p.days[en-1]} nDN_trigger={int(p.nDN[en-1])} entry_day_R={p.R[en, i]:.4f} "
              f"marg_total_logpts={m_y.sum():.4f} marg_share_total={m_y.sum()/tot_rem:.4f} "
              f"marg_2024_logpts={m_y[3]:.4f} marg_2024_share_of2024={m_y[3]/rem_y[3]:.4f} "
              f"marg_by_year=" + "/".join(f"{v:.4f}" for v in m_y))
    # threshold context: rank k+1 and best non-removed exiting 2024
    for tag, j in (("rank7_next", order[len(removed)]),
                   ("best_nonremoved_exit2024",
                    next(j for j in order if j not in removed and p.days[tr[j][1]][:4] == "2024"))):
        en, x, i, r, entcap = tr[j]
        print(f"PANICCTX1170 {tag} rank={rank_of[j]} sym={p.syms[i]} entry={p.days[en]} exit={p.days[x]} "
              f"hold_td={x-en} gross_r={r:.4f} net_r={r-cost:.4f} entcap_leg={entcap:.4f}")
    # panic 2024 group composition
    g24 = [j for j in removed if p.days[tr[j][1]][:4] == "2024"]
    g24e = [j for j in removed if p.days[tr[j][0]][:4] == "2024"]
    all_exit24 = [j for j in range(len(tr)) if p.days[tr[j][1]][:4] == "2024"]
    all_entry24 = [j for j in range(len(tr)) if p.days[tr[j][0]][:4] == "2024"]
    panic_days_2024 = int(((p.nDN[a:b] >= 50) &
                           np.array([d[:4] == "2024" for d in dates[:-1]])).sum())
    eq_rest_g = rebuild_slot_leg(p, "panic", tr_all, removed - set(g24), cost, a, b)
    m_g = np.log(yearly_factors(eq_rest_g)[0]) - np.log(yf_rm)
    ent_dates_g = sorted(p.days[tr[j][0]] for j in g24)
    span_cal = (pd.Timestamp(ent_dates_g[-1]) - pd.Timestamp(ent_dates_g[0])).days
    m24 = sorted((marg[j][3] for j in g24), reverse=True)
    print(f"PANIC2024GROUP1170 removed_exit2024={len(g24)}/{len(removed)} removed_entry2024={len(g24e)}/{len(removed)} "
          f"all_panic_exit2024={len(all_exit24)}/{len(tr)} all_panic_entry2024={len(all_entry24)}/{len(tr)} "
          f"panic_days_2024_nDNge50={panic_days_2024} entry_dates={','.join(ent_dates_g)} "
          f"distinct_entry_dates={len(set(ent_dates_g))} entry_span_cal_days={span_cal} "
          f"entry_months={','.join(sorted(set(d[:7] for d in ent_dates_g)))} "
          f"distinct_syms={len(set(tr[j][2] for j in g24))} "
          f"slot_logsum_g24={sum(slot_logs[j] for j in g24):.4f} "
          f"slot_logshare_g24={sum(slot_logs[j] for j in g24)/slot_tot:.4f} "
          f"net_r_g24=" + "/".join(f"{tr[j][3]-cost:.4f}" for j in sorted(g24, key=lambda j: rank_of[j]))
          + f" group_marg_2024_logpts={m_g[3]:.4f} group_marg_share_of2024={m_g[3]/rem_y[3]:.4f} "
          f"group_marg_total_logpts={m_g.sum():.4f} group_marg_share_total={m_g.sum()/tot_rem:.4f} "
          f"sum_single_marg_2024={sum(m24):.4f} residual_vs_2024removed={rem_y[3]-sum(m24):.4f} "
          f"top1_single_marg_share_of2024={m24[0]/rem_y[3]:.4f} "
          f"top1_within_g24_marg={m24[0]/sum(m24):.4f} "
          f"eff_trades_g24_marg={(sum(m24)**2)/sum(v*v for v in m24):.4f}")

    # ================= 1170 LOO narrow-peak sensitivity =================
    def share_stats(base_eq, alt_eq):
        """removed-vs-base year logpts/share for single curves."""
        rem_ = np.log(yearly_factors(base_eq)[0]) - np.log(yearly_factors(alt_eq)[0])
        tot_ = rem_.sum(); sh_ = rem_ / tot_
        return rem_, tot_, sh_
    def combo_with_panic(cost_, panic_eq):
        eqs_ = []
        for sd_ in range(30):
            eps_eq = store[cost_]["leg_rm"]["epscold"][sd_]
            lr = np.array([eps_eq[1:]/eps_eq[:-1]-1, panic_eq[1:]/panic_eq[:-1]-1])
            W_, cf_, _t = store[cost_]["wcf"][sd_]
            eqs_.append(combine_fixed(lr, W_, cf_))
        return np.array(eqs_)
    def combo_share_stats(cost_, alt_eqs):
        bf = yearly_factors(store[cost_]["combo"]["base"]); af = yearly_factors(alt_eqs)
        rem_ = np.log(bf) - np.log(af); tot_ = rem_.sum(1); sh_ = rem_ / tot_[:, None]
        return rem_, tot_, sh_
    # g24 identity must be cost-invariant (ranking by r-cost)
    g24_syms = [p.syms[tr[j][2]] for j in sorted(g24, key=lambda j: rank_of[j])]
    for cost_ in eng.COSTS:
        st = store[cost_]
        tr_c, rem_c, open_c, order_c = st["trades"]["panic"][0]
        assert [p.syms[tr_c[j][2]] for j in sorted(
            [j for j in rem_c if p.days[tr_c[j][1]][:4] == "2024"],
            key=lambda j: order_c.index(j))] == g24_syms, cost_
        base_c = st["leg_base"]["panic"][0]; rm6_c = st["leg_rm"]["panic"][0]
        rem0, tot0, sh0 = share_stats(base_c, rm6_c)
        crem0, ctot0, csh0 = combo_share_stats(cost_, st["combo"]["rm_both"])
        print(f"LOOREF1170 cost={cost_:.3%} panic_rm6_term={rm6_c[-1]:.4f} base_term={base_c[-1]:.4f} "
              f"removed_logpts_total={tot0:.4f} removed_logpts_2024={rem0[3]:.4f} share2024={sh0[3]:.4f} "
              f"share_by_year=" + "/".join(f"{v:.4f}" for v in sh0)
              + f" argmax_year={years[int(np.argmax(rem0))]} hhi={(sh0**2).sum():.4f} eff_years={1/(sh0**2).sum():.4f} "
              f"fac2024_base={yearly_factors(base_c)[0][3]:.4f} fac2024_rm6={yearly_factors(rm6_c)[0][3]:.4f} "
              f"mdd_rm6={eng.mdd(rm6_c):.4f} combo_rmboth_term_med={med(st['combo']['rm_both'][:, -1]):.4f} "
              f"combo_base_term_med={med(st['combo']['base'][:, -1]):.4f} combo_share2024_med={med(csh0[:, 3]):.4f} "
              f"combo_removed2024_med={med(crem0[:, 3]):.4f} combo_removed_total_med={med(ctot0):.4f}")
        for j in sorted(g24, key=lambda j: rank_of[j]):
            # indices are same trade order across costs (deterministic entries); assert identity
            assert p.syms[tr_c[j][2]] == p.syms[tr[j][2]] and tr_c[j][0] == tr[j][0]
            en, x, i, r, entcap = tr_c[j]
            # --- LOO-A restore-one: removed 6 -> 5 ---
            eqA = rebuild_slot_leg(p, "panic", tr_c + open_c, rem_c - {j}, cost_, a, b)
            remA, totA, shA = share_stats(base_c, eqA)
            comboA = combo_with_panic(cost_, eqA)
            cremA, ctotA, cshA = combo_share_stats(cost_, comboA)
            print(f"LOOA1170 cost={cost_:.3%} drop_rank={rank_of[j]} sym={p.syms[i]} entry={p.days[en]} exit={p.days[x]} "
                  f"net_r={r-cost_:.4f} panic_term_looA={eqA[-1]:.4f} panic_term_rm6={rm6_c[-1]:.4f} "
                  f"d_term_vs_rm6={eqA[-1]-rm6_c[-1]:.4f} ratio_vs_rm6={eqA[-1]/rm6_c[-1]:.4f} mdd_looA={eng.mdd(eqA):.4f} "
                  f"removed_total_looA={totA:.4f} removed2024_looA={remA[3]:.4f} share2024_looA={shA[3]:.4f} "
                  f"d_share2024_vs_rm6={shA[3]-sh0[3]:.4f} share_by_year_looA=" + "/".join(f"{v:.4f}" for v in shA)
                  + f" argmax_year_looA={years[int(np.argmax(remA))]} hhi_looA={(shA**2).sum():.4f} eff_years_looA={1/(shA**2).sum():.4f} "
                  f"fac2024_looA={yearly_factors(eqA)[0][3]:.4f} "
                  f"combo_term_looA_med={med(comboA[:, -1]):.4f} combo_term_looA_p10={pct(comboA[:, -1], 10):.4f} "
                  f"combo_term_looA_p90={pct(comboA[:, -1], 90):.4f} combo_mdd_looA_med={med([eng.mdd(e) for e in comboA]):.4f} "
                  f"combo_share2024_looA_med={med(cshA[:, 3]):.4f} combo_share2024_looA_p10={pct(cshA[:, 3], 10):.4f} "
                  f"combo_share2024_looA_p90={pct(cshA[:, 3], 90):.4f} combo_removed2024_looA_med={med(cremA[:, 3]):.4f} "
                  f"combo_removed_total_looA_med={med(ctotA):.4f}")
            if cost_ == 0.005:
                eng.summarize(f"panic-looA-{p.syms[i]} cost=0.500%", np.repeat(eqA[None, :], 30, axis=0), dates, ret_yrs, ew_w)
                eng.summarize(f"eps-two-looA-{p.syms[i]} cost=0.500%", comboA, dates, ret_yrs, ew_w)
            # --- LOO-B drop-one-zeroed baseline, re-best5 on remaining 119 ---
            baseB = rebuild_slot_leg(p, "panic", tr_c + open_c, {j}, cost_, a, b)
            rest = [jj for jj in range(len(tr_c)) if jj != j]
            nets_rest = sorted(rest, key=lambda jj: (-(tr_c[jj][3]-cost_), tr_c[jj][0], tr_c[jj][2]))
            kB = int(math.ceil(0.05 * len(rest))); remB = set(nets_rest[:kB])
            eqB = rebuild_slot_leg(p, "panic", tr_c + open_c, remB | {j}, cost_, a, b)
            remBl, totBl, shBl = share_stats(baseB, eqB)
            entrant = [jj for jj in remB if jj not in rem_c]
            print(f"LOOB1170 cost={cost_:.3%} drop_rank={rank_of[j]} sym={p.syms[i]} entry={p.days[en]} "
                  f"n_rest={len(rest)} k_rebest={kB} entrant=" +
                  ",".join(f"{p.syms[tr_c[jj][2]]}@{p.days[tr_c[jj][0]]}exit{p.days[tr_c[jj][1]]}net{tr_c[jj][3]-cost_:.4f}" for jj in entrant)
                  + f" panic_base_looB_term={baseB[-1]:.4f} panic_rm_looB_term={eqB[-1]:.4f} mdd_rm_looB={eng.mdd(eqB):.4f} "
                  f"removed_total_looB={totBl:.4f} removed2024_looB={remBl[3]:.4f} share2024_looB={shBl[3]:.4f} "
                  f"d_share2024_vs_rm6={shBl[3]-sh0[3]:.4f} share_by_year_looB=" + "/".join(f"{v:.4f}" for v in shBl)
                  + f" argmax_year_looB={years[int(np.argmax(remBl))]} fac2024_base_looB={yearly_factors(baseB)[0][3]:.4f} "
                  f"fac2024_rm_looB={yearly_factors(eqB)[0][3]:.4f}")
        # supplementary clusters (restore-one-date / restore-all-3), LOO-A accounting
        feb = [j for j in g24 if p.days[tr_c[j][0]] == "2024-02-06"]
        for tag_, grp in (("restore_feb06_pair", feb), ("restore_all3_2024", list(g24))):
            eqG = rebuild_slot_leg(p, "panic", tr_c + open_c, rem_c - set(grp), cost_, a, b)
            remG, totG, shG = share_stats(base_c, eqG)
            comboG = combo_with_panic(cost_, eqG)
            cremG, ctotG, cshG = combo_share_stats(cost_, comboG)
            print(f"LOOGRP1170 cost={cost_:.3%} {tag_} syms=" + ",".join(p.syms[tr_c[j][2]] for j in grp)
                  + f" panic_term={eqG[-1]:.4f} removed_total={totG:.4f} removed2024={remG[3]:.4f} "
                  f"share2024={shG[3]:.4f} d_share2024_vs_rm6={shG[3]-sh0[3]:.4f} argmax_year={years[int(np.argmax(remG))]} "
                  f"combo_term_med={med(comboG[:, -1]):.4f} combo_share2024_med={med(cshG[:, 3]):.4f}")

        # ===== 1170 restore-all3 detailed yearly/segment (panic + eps-two) =====
        eqR3 = rebuild_slot_leg(p, "panic", tr_c + open_c, rem_c - set(g24), cost_, a, b)
        comboR3 = combo_with_panic(cost_, eqR3)
        remR, totR, shR = share_stats(base_c, eqR3)
        cremR, ctotR, cshR = combo_share_stats(cost_, comboR3)
        yfR = yearly_factors(eqR3)[0]; yfB = yearly_factors(base_c)[0]; yf6 = yearly_factors(rm6_c)[0]
        segR = [float(np.exp(np.log(yfR[:3]).sum())), float(np.exp(np.log(yfR[3:]).sum()))]
        segB = [float(np.exp(np.log(yfB[:3]).sum())), float(np.exp(np.log(yfB[3:]).sum()))]
        seg6 = [float(np.exp(np.log(yf6[:3]).sum())), float(np.exp(np.log(yf6[3:]).sum()))]
        print(f"R3PANIC1170 cost={cost_:.3%} syms=" + ",".join(p.syms[tr_c[j][2]] for j in sorted(g24, key=lambda j: rank_of[j]))
              + f" removed_left={len(rem_c-set(g24))}/{len(rem_c)} term_restore3={eqR3[-1]:.4f} term_rm6={rm6_c[-1]:.4f} term_base={base_c[-1]:.4f}"
              + f" ratio_vs_rm6={eqR3[-1]/rm6_c[-1]:.4f} ratio_vs_base={eqR3[-1]/base_c[-1]:.4f} mdd_restore3={eng.mdd(eqR3):.4f} mdd_rm6={eng.mdd(rm6_c):.4f} mdd_base={eng.mdd(base_c):.4f}"
              + f" seg21_23_restore3={segR[0]:.4f} seg24_26_restore3={segR[1]:.4f} seg21_23_rm6={seg6[0]:.4f} seg24_26_rm6={seg6[1]:.4f} seg21_23_base={segB[0]:.4f} seg24_26_base={segB[1]:.4f}"
              + f" yearly_fac_restore3=" + "/".join(f"{v:.4f}" for v in yfR)
              + f" yearly_fac_rm6=" + "/".join(f"{v:.4f}" for v in yf6)
              + f" yearly_fac_base=" + "/".join(f"{v:.4f}" for v in yfB)
              + f" remaining_removed_total={totR:.4f} remaining_removed_by_year=" + "/".join(f"{v:.4f}" for v in remR)
              + f" remaining_share_by_year=" + "/".join(f"{v:.4f}" for v in shR)
              + f" share2024={shR[3]:.4f} d_share2024_vs_rm6={shR[3]-sh0[3]:.4f} argmax_year={years[int(np.argmax(remR))]}"
              + f" hhi={(shR**2).sum():.4f} eff_years={1/(shR**2).sum():.4f}"
              + f" seg_removed_logpts21_23={remR[:3].sum():.4f} seg_removed_logpts24_26={remR[3:].sum():.4f}"
              + f" seg_removed_share21_23={remR[:3].sum()/totR:.4f} seg_removed_share24_26={remR[3:].sum()/totR:.4f}")
        # combo yearly/segment medians
        def combo_year_seg(eqs_):
            bf_ = yearly_factors(eqs_); lf_ = np.log(bf_)
            seg_ = np.array([np.exp(lf_[:, :3].sum(1)), np.exp(lf_[:, 3:].sum(1))]).T
            return bf_, seg_
        bfR3, segCR3 = combo_year_seg(comboR3)
        bfRM, segCRM = combo_year_seg(st["combo"]["rm_both"])
        bfBS, segCBS = combo_year_seg(st["combo"]["base"])
        tmR, t10R, t90R, dmR, d10R, d90R, _s = curve_stats(comboR3, ret_yrs)
        print(f"R3COMBO1170 cost={cost_:.3%} term_restore3_med={tmR:.4f} p10={t10R:.4f} p90={t90R:.4f}"
              + f" term_rmboth_med={med(st['combo']['rm_both'][:, -1]):.4f} term_base_med={med(st['combo']['base'][:, -1]):.4f}"
              + f" paired_ratio_vs_rmboth_med={med(comboR3[:, -1]/st['combo']['rm_both'][:, -1]):.4f}"
              + f" paired_ratio_vs_base_med={med(comboR3[:, -1]/st['combo']['base'][:, -1]):.4f}"
              + f" seeds_gt1={int((comboR3[:, -1] > 1).sum())}/30 seeds_ge2={int((comboR3[:, -1] >= 2).sum())}/30"
              + f" mdd_restore3_med={dmR:.4f} mdd_p10={d10R:.4f} mdd_p90={d90R:.4f}"
              + f" mdd_rmboth_med={med([eng.mdd(e) for e in st['combo']['rm_both']]):.4f} mdd_base_med={med([eng.mdd(e) for e in st['combo']['base']]):.4f}"
              + f" seg21_23_restore3_med={med(segCR3[:, 0]):.4f} seg24_26_restore3_med={med(segCR3[:, 1]):.4f}"
              + f" seg21_23_rmboth_med={med(segCRM[:, 0]):.4f} seg24_26_rmboth_med={med(segCRM[:, 1]):.4f}"
              + f" seg21_23_base_med={med(segCBS[:, 0]):.4f} seg24_26_base_med={med(segCBS[:, 1]):.4f}"
              + f" yearly_fac_restore3_med=" + "/".join(f"{med(bfR3[:, j]):.4f}" for j in range(6))
              + f" yearly_fac_rmboth_med=" + "/".join(f"{med(bfRM[:, j]):.4f}" for j in range(6))
              + f" yearly_fac_base_med=" + "/".join(f"{med(bfBS[:, j]):.4f}" for j in range(6))
              + f" remaining_removed_total_med={med(ctotR):.4f} remaining_removed_by_year_med=" + "/".join(f"{med(cremR[:, j]):.4f}" for j in range(6))
              + f" remaining_share_by_year_med=" + "/".join(f"{med(cshR[:, j]):.4f}" for j in range(6))
              + f" remaining_share2024_med={med(cshR[:, 3]):.4f} remaining_share2024_p10={pct(cshR[:, 3], 10):.4f} remaining_share2024_p90={pct(cshR[:, 3], 90):.4f}"
              + f" seg_removed_share21_23_med={med(cremR[:, :3].sum(1)/ctotR):.4f} seg_removed_share24_26_med={med(cremR[:, 3:].sum(1)/ctotR):.4f}"
              + f" seg_removed_logpts21_23_med={med(cremR[:, :3].sum(1)):.4f} seg_removed_logpts24_26_med={med(cremR[:, 3:].sum(1)):.4f}"
              + f" hhi_med={med((cshR**2).sum(1)):.4f} eff_years_med={med(1/(cshR**2).sum(1)):.4f}"
              + f" seeds_argmax2022={int((np.argmax(cremR, axis=1) == 1).sum())}/30 seeds_argmax2024={int((np.argmax(cremR, axis=1) == 3).sum())}/30"
              + f" seeds_argmax2025={int((np.argmax(cremR, axis=1) == 4).sum())}/30")
        if cost_ == 0.005:
            assert abs(shR[3] - 0.1423) < 5e-5, shR[3]
            assert abs(eqR3[-1] - 1.5921) < 5e-5, eqR3[-1]
            assert abs(tmR - 1.1350) < 5e-5, tmR
            assert abs(med(cshR[:, 3]) - 0.1059) < 5e-5, med(cshR[:, 3])
            print("ASSERT1170 restore3 share2024=0.1423 panic_term=1.5921 combo_term_med=1.1350 combo_share2024_med=0.1059 match 1162 (4dp)")
            eng.summarize("panic-restore3 cost=0.500%", np.repeat(eqR3[None, :], 30, axis=0), dates, ret_yrs, ew_w)
            eng.summarize("eps-two-restore3 cost=0.500%", comboR3, dates, ret_yrs, ew_w)
    print("NOTE1170 LOO-A remaining share = log(baseline/looA) year split (denominator shrinks when a 2024 trade "
          "is restored; share fall mixes numerator+denominator); LOO-B baseline itself changes (trade zeroed, "
          "rank7 entrant) so shares not on same baseline as rm6; both accounting, slot chain/dates fixed, "
          "no replacement pick, not tradable reruns; panic deterministic single path, no seed dispersion.")

    # removed by exit year, both legs (1153 RMTRADES analogue)
    for leg in ("panic", "epscold"):
        rows = []
        for tr_l, rem_l, _op, _od in s5["trades"][leg]:
            cnt = {y: 0 for y in years}; sl_ = {y: 0.0 for y in years}
            allcnt = {y: 0 for y in years}; entcnt = {y: 0 for y in years}
            for j, (en, x, i, r, entcap) in enumerate(tr_l):
                allcnt[int(p.days[x][:4])] += 1
                if j in rem_l:
                    cnt[int(p.days[x][:4])] += 1
                    entcnt[int(p.days[en][:4])] += 1
                    sl_[int(p.days[x][:4])] += math.log(1 + r - cost)
            rows.append((cnt, sl_, allcnt, entcnt))
        for y in years:
            c = np.array([r_[0][y] for r_ in rows], float)
            v = np.array([r_[1][y] for r_ in rows], float)
            tot_v = np.array([sum(r_[1].values()) for r_ in rows])
            ac = np.array([r_[2][y] for r_ in rows], float)
            ec = np.array([r_[3][y] for r_ in rows], float)
            print(f"RMTRADES1170 {leg} exit_yr={y} removed_cnt_med={med(c):.1f} "
                  f"removed_cnt_min={c.min():.0f} removed_cnt_max={c.max():.0f} "
                  f"removed_entry_sameyr_cnt_med={med(ec):.1f} "
                  f"all_trades_exit_cnt_med={med(ac):.1f} slot_logsum_med={med(v):.4f} "
                  f"slot_logshare_med={med(v/tot_v):.4f} nseeds={len(rows)}")

    # ================= epscold 2025 peak composition (30 seeds) =================
    per = []
    sym_seed_count = Counter(); sym_total = Counter()
    month_counts = []  # per seed Counter of entry months for exit2025 removed
    for sd, (tr_l, rem_l, open_pos_l, order_l) in enumerate(s5["trades"]["epscold"]):
        g = [j for j in rem_l if p.days[tr_l[j][1]][:4] == "2025"]
        all25 = [j for j in range(len(tr_l)) if p.days[tr_l[j][1]][:4] == "2025"]
        nets_g = sorted((tr_l[j][3] - cost for j in g), reverse=True)
        sl_g = sorted((math.log(1 + tr_l[j][3] - cost) for j in g), reverse=True)
        sl_all = sum(math.log(1 + tr_l[j][3] - cost) for j in rem_l)
        ent_dates = sorted(p.days[tr_l[j][0]] for j in g)
        ent_c = Counter(ent_dates)
        months = Counter(d[:7] for d in ent_dates)
        month_counts.append(months)
        for s_ in set(tr_l[j][2] for j in g):
            sym_seed_count[p.syms[s_]] += 1
        for j in g:
            sym_total[p.syms[tr_l[j][2]]] += 1
        # group marginal restore (2025-exit removed restored, rest removed)
        eq_rest = rebuild_slot_leg(p, "epscold", tr_l + open_pos_l,
                                   rem_l - set(g), cost, a, b)
        yf_rm_l = yearly_factors(s5["leg_rm"]["epscold"][sd])[0]
        m_g = np.log(yearly_factors(eq_rest)[0]) - np.log(yf_rm_l)
        per.append(dict(
            cnt=len(g), all25=len(all25), k=len(rem_l),
            distinct_entry=len(set(ent_dates)), distinct_months=len(months),
            max_same_entry=max(ent_c.values()) if ent_c else 0,
            span_cal=(pd.Timestamp(ent_dates[-1]) - pd.Timestamp(ent_dates[0])).days if ent_dates else 0,
            distinct_syms=len(set(tr_l[j][2] for j in g)),
            slot_share=sum(sl_g)/sl_all,
            top1_within=sl_g[0]/sum(sl_g), top3_within=sum(sl_g[:3])/sum(sl_g),
            eff_trades=(sum(sl_g)**2)/sum(v*v for v in sl_g),
            net_med=med(nets_g), net_min=min(nets_g), net_max=max(nets_g),
            hold_med=med([tr_l[j][1]-tr_l[j][0] for j in g]),
            marg2025=m_g[4], marg_total=m_g.sum(),
            marg2025_share_of2025=m_g[4]/rem_eps[sd, 4],
            marg_total_share=m_g.sum()/tot_eps[sd],
            entry2024=sum(1 for d in ent_dates if d[:4] == "2024"),
            entry2025=sum(1 for d in ent_dates if d[:4] == "2025")))
    def agg(key):
        v = [d[key] for d in per]
        return f"{key}_med={med(v):.4f} {key}_p10={pct(v,10):.4f} {key}_p90={pct(v,90):.4f} {key}_min={min(v):.4f} {key}_max={max(v):.4f}"
    print("EPS2025GROUP1170 " + " ".join(agg(k) for k in
          ("cnt", "all25", "distinct_entry", "distinct_months", "max_same_entry",
           "span_cal", "distinct_syms", "entry2024", "entry2025")))
    print("EPS2025CONC1170 " + " ".join(agg(k) for k in
          ("slot_share", "top1_within", "top3_within", "eff_trades",
           "net_med", "net_min", "net_max", "hold_med")))
    print("EPS2025MARG1170 " + " ".join(agg(k) for k in
          ("marg2025", "marg2025_share_of2025", "marg_total", "marg_total_share")))
    all_months = sorted(set().union(*[set(m) for m in month_counts]))
    print("EPS2025ENTRYMONTH1170 " + " ".join(
        f"{m}={med([mc.get(m, 0) for mc in month_counts]):.1f}" for m in all_months)
        + " (median removed-exit2025 count by entry month, per seed)")
    top_syms = sym_seed_count.most_common(10)
    print("EPS2025TOPSYM1170 " + " ".join(
        f"{s}:seeds{sy}/30,total{sym_total[s]}" for s, sy in top_syms)
        + f" distinct_syms_pooled={len(sym_total)} total_appearances={sum(sym_total.values())}")
    # panic symbols appearing in epscold 2025 removed (any seed)
    panic_syms = [p.syms[tr[j][2]] for j in g24]
    print("OVERLAP1170 panic2024_syms=" + ",".join(panic_syms)
          + " eps2025_seed_presence=" + ",".join(
              f"{s}:{sym_seed_count.get(s, 0)}/30" for s in panic_syms))

    # ---- contrast summary line ----
    print(f"CONTRAST1170 panic2024: share={rem_y[3]/tot_rem:.4f} removed_logpts={rem_y[3]:.4f} "
          f"trades={len(g24)}/{len(removed)} distinct_entry_dates={len(set(ent_dates_g))} "
          f"entry_span_cal_days={span_cal} top1_marg_share_of_year={m24[0]/rem_y[3]:.4f} "
          f"eff_trades_marg={(sum(m24)**2)/sum(v*v for v in m24):.4f} deterministic=1run | "
          f"epscold2025: share_med={med(share_eps[:, 4]):.4f} removed_logpts_med={med(rem_eps[:, 4]):.4f} "
          f"trades_med={med([d['cnt'] for d in per]):.1f}/{med([d['k'] for d in per]):.1f} "
          f"distinct_entry_med={med([d['distinct_entry'] for d in per]):.1f} "
          f"entry_span_cal_days_med={med([d['span_cal'] for d in per]):.1f} "
          f"top1_slot_within_med={med([d['top1_within'] for d in per]):.4f} "
          f"eff_trades_slot_med={med([d['eff_trades'] for d in per]):.4f} seeds_argmax2025="
          f"{int((np.argmax(rem_eps, axis=1) == 4).sum())}/30")
    print("NOTE1170 descriptive only: marginal-restore and slot-log are accounting decompositions, "
          "not tradable subsets; panic deterministic single path (no seed dispersion); epscold removed set "
          "varies by seed, symbol/month composition is seed-median description; year split by return date "
          "(cross-year MTM split), exit-year grouping separate; 2021 from 01-04, 2026 to 12-11 incomplete.")
    print("NOTE1147 accounting removal not tradable rerun (replacement unknown); combo weights/turnover "
          "baseline-fixed (1049 approximation, drift feedback unverified); best ranked by slot net r-cost "
          "(entry-capital weight not in ranking); open-at-end never removed (unverified); eps filter from "
          "1125 same-sample audit, legs selected knowing 2021-2026: in-sample/pseudo-OOS, true OOS unverified; "
          "fin PIT pubDate<=signal (same-day intraday unverified); 2026-12-09..11 isST placeholder/amount NaN "
          "unverified; delisted final-crash, dividend adjustment, slippage beyond fixed cost unverified; "
          "two sleeves conflicts single-stock decision, research only. Paper only, no orders.")
    print("TRIALS1170 trials=1 descriptive restore3 yearly expansion of 1162/1147, 0 new parameters, 0 search, no rule/filter change; "
          "inherits 1153/1147/1137/1132 selection, historical ~15000 param-set selection bias not removed")
    print("DONE1170")

if __name__ == "__main__":
    main()
