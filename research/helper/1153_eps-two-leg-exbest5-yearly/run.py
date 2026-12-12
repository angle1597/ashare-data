#!/usr/bin/env python3
"""1153 eps two-leg ex-best5 yearly/segment decomposition of 1147. eps two-leg (1137: eps-cold + panic, sleeve 1/2) remove best 5% trades
(accounting, 1049 convention) vs orig two-leg (1134: orig-cold + panic, 1/2)
same removal convention. Descriptive only, trials=1, zero new parameters,
no rule change / no search / no filter. Paper only, no orders.

Removal = 1049 accounting (NOT a rerun): per leg-seed closed trades ranked by
net rate r-cost (cold/panic slot factor 1+r-cost; ties earlier entry then
symbol), k=ceil(0.05*n); removed trade factor set to 1, holding-period MTM
zeroed (slot stays at entry capital), no replacement pick, slot occupation /
entry-exit dates unchanged, later trades in same slot keep own net rates on
post-removal capital. Leg curve rebuilt slot by slot from baseline trade
list; baseline rebuild asserted identical to engine eq (<1e-9) every
leg/seed/cost. Positions open at 2026-12-11 (exit beyond window, engine
terminal = MTM, no exit cost) not in ranking pool, never removed, MTM path
replayed on post-removal capital; open count reported.
Recombination = 1049 declared approximation generalized to k=2 sleeves:
monthly-rebalance drifted weights w_t and turnover cost tau*c held at each
combo's BASELINE path (per seed); only leg daily returns replaced:
r_t = w_t . R'_t. Baseline under fixed weights asserted identical to the
1137/1134 combine_k arithmetic (<1e-12). True recombination drift feedback
excluded, deviation unverified.
Scenarios per combo: base / rm cold-leg only / rm panic only / rm both legs.
30 paired seeds (cold-variant seed s + panic deterministic repeated).
eps-cold = 1132 frozen maskA & PIT epsTTM>0 (latest pubDate<=signal day t-1,
missing excluded), engine run_cold unchanged with p.maskA swapped.
Anchors asserted (4dp): eps two-leg base 2.5198/2.1780/1.6293 (1137);
orig two-leg base 2.5765/2.2019/1.6043 (1134/1137); legs epscold
2.3912/1.9868/1.3652 (1132), cold 0.5% 1.9978, panic 0.5% 2.2082;
random two-leg 0.5% 1.1660 (1134/1137). Panel 942 ext to 2026-12-11
(12-09..11 isST placeholder False, amount/turnover NaN, unverified).
Window 2021-01-04..2026-12-11. Costs 0.25/0.5/1% roundtrip.
Requires pyarrow (PYTHONPATH=/tmp/pylibs auto-added if present). Offline."""
import os, sys, math, hashlib, warnings, importlib.util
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

def run_slot_open(p, leg, a, b, cost, seed):
    """1049 verbatim: eng.run_cold/run_panic loops + open positions at b.
    Cold variant (epscold/cold) uses current p.maskA (caller swaps)."""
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
    nets = np.array([t[3] - cost for t in trs])  # cold/panic slot net, 1049
    order = sorted(range(len(trs)), key=lambda j: (-nets[j], trs[j][0], trs[j][2]))
    k = int(math.ceil(0.05 * len(trs)))
    return set(order[:k]), k, nets, order

def rebuild_slot_leg(p, leg, trs, removed, cost, a, b):
    """1049 verbatim slot replay."""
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
    """1049 baseline_weights generalized k=2 (1137 combine_k arithmetic)."""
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

def combine_k(leg_rets, dates, rebal_cost):
    """1137 verbatim, for baseline assert + random control."""
    R = leg_rets.T; k = R.shape[1]
    months = [d[:7] for d in dates]
    w = np.full(k, 1.0/k); val = 1.0; eq = [1.0]; turns = []
    for t in range(len(R)):
        if months[t+1] != months[t]:
            target = np.full(k, 1.0/k)
            turn = float(np.abs(target - w).sum() / 2); turns.append(turn); w = target
            val *= (1 - turn * rebal_cost)
        r = float(w @ R[t]); val *= (1 + r); eq.append(val)
        w = w * (1 + R[t]) / (1 + r)
    return np.array(eq), turns

def curve_stats(eqs, ret_yrs):
    eqs = np.asarray(eqs, float)
    rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = q(eqs[:, -1])
    dm, d10, d90 = q([eng.mdd(e) for e in eqs])
    seg = {}
    for nm, m in (("seg21_23", ret_yrs <= 2023), ("seg24_26", ret_yrs >= 2024)):
        seg[nm] = q([np.prod(1 + rets[k, m]) for k in range(len(eqs))])
    return tm, t10, t90, dm, d10, d90, seg

def paired_weekly_t(eqs_a, eqs_b, dates):
    ts = []
    for k in range(30):
        lw = eng.weekly_log(eqs_a[k], dates); rw = eng.weekly_log(eqs_b[k], dates)
        df = pd.concat([lw, rw], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        ts.append(d.mean() / (d.std(ddof=1) / np.sqrt(len(d))))
    return med(ts), pct(ts, 10), pct(ts, 90), len(d)

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1153 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1153 {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())} "
          f"placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1153 accounting removal best5pct per leg-seed (k=ceil(0.05n), net=r-cost slot rate, "
          "factor set 1, MTM zeroed, no replacement, slot/dates unchanged; 1049), not rerun; "
          "eps-two=epscold(1132 maskA&PIT_epsTTM>0)+panic 1/2, orig-two=cold+panic 1/2 (1137/1134); "
          "combo recombine with each combo BASELINE drifted weights+tau*c held fixed (1049 declared "
          "approximation, k=2); scenarios base/rm_coldleg/rm_panic/rm_both per combo; "
          "30 paired seeds panic deterministic; trials=1 descriptive, 0 new params")

    # eps PIT panel, verbatim 1137 construction
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    print(f"FIN1153 rows={len(fin)} codes={fin['code'].nunique()} pubDate={fin['pubDate'].min()}..{fin['pubDate'].max()} "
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
    print(f"EPS1153 fin_codes_matched_to_panel={matched}/{fin['code'].nunique()}")
    mask_orig = p.maskA.copy()
    mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    sl = slice(a, b + 1)
    n0 = int(mask_orig[sl].sum()); n1 = int(mask_eps[sl].sum())
    loss = int((mask_orig[sl] & np.isfinite(eps[sl]) & (eps[sl] <= 0)).sum())
    miss = int((mask_orig[sl] & ~np.isfinite(eps[sl])).sum())
    print(f"POOL1153 to2026-12-11 maskA_cells={n0} eps_pos_cells={n1} kept={n1/n0:.4f} "
          f"loss_eps<=0={loss}={loss/n0:.4f} eps_missing={miss} "
          f"signal_days_orig={int((mask_orig[sl].sum(1)>0).sum())} signal_days_eps={int((mask_eps[sl].sum(1)>0).sum())}")

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1153 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    exp_eps_two = {0.0025: 2.5198, 0.005: 2.1780, 0.01: 1.6293}
    exp_orig_two = {0.0025: 2.5765, 0.005: 2.2019, 0.01: 1.6043}
    exp_leg = {0.0025: dict(epscold=2.3912, cold=2.4714, panic=2.4369),
               0.005: dict(epscold=1.9868, cold=1.9978, panic=2.2082),
               0.01: dict(epscold=1.3652, cold=1.3029, panic=1.8118)}
    store = {}; trade_store = {}
    for cost in eng.COSTS:
        leg_base, leg_rm, leg_info = {}, {}, {}
        for leg in ("epscold", "cold", "panic"):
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
                assert all(abs(x[3]-y[3]) < 1e-12 and x[:3] == y[:3] for x, y in zip(tr2, tr))
                tr_all = tr + open_pos
                reb = rebuild_slot_leg(p, leg, tr_all, set(), cost, a, b)
                assert np.max(np.abs(reb - eq)) < 1e-9, (leg, cost, sd, np.max(np.abs(reb - eq)))
                rm = rebuild_slot_leg(p, leg, tr_all, removed, cost, a, b)
                base_eqs.append(eq); rm_eqs.append(rm)
                trade_list.append((list(tr), set(removed)))
                infos.append(dict(n=len(tr), k=k, n_open=len(open_pos),
                                  thr=float(nets[order[k-1]]), best=float(nets[order[0]])))
            leg_base[leg] = np.array(base_eqs); leg_rm[leg] = np.array(rm_eqs)
            if cost == 0.005:
                trade_store[leg] = trade_list
            leg_info[leg] = infos
            tm, t10, t90 = q(leg_base[leg][:, -1])
            assert abs(tm - exp_leg[cost][leg]) < 5e-5, (leg, cost, tm)
            print(f"LEG1153 {leg} cost={cost:.3%} base_term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                  f"expected={exp_leg[cost][leg]:.4f} "
                  f"ntr_seed0={infos[0]['n']} ntr_med={np.median([i['n'] for i in infos]):.1f} "
                  f"ntr_min={min(i['n'] for i in infos)} ntr_max={max(i['n'] for i in infos)} "
                  f"k5_med={np.median([i['k'] for i in infos]):.1f} k5_min={min(i['k'] for i in infos)} "
                  f"k5_max={max(i['k'] for i in infos)} "
                  f"open_at_end_med={np.median([i['n_open'] for i in infos]):.1f} "
                  f"best_net_med={np.median([i['best'] for i in infos]):.4f} "
                  f"kth_net_med={np.median([i['thr'] for i in infos]):.4f} nseeds={len(base_eqs)}")
            rm30 = np.repeat(leg_rm[leg], 30, axis=0) if leg == "panic" else leg_rm[leg]
            base30 = np.repeat(leg_base[leg], 30, axis=0) if leg == "panic" else leg_base[leg]
            tm2, t102, t902, dm, d10, d90, seg = curve_stats(rm30, ret_yrs)
            ratio = rm30[:, -1] / base30[:, -1]; rm_, r10, r90 = q(ratio)
            logshare = np.log(base30[:, -1] / rm30[:, -1]) / np.log(base30[:, -1])
            print(f"LEGRM1153 {leg} cost={cost:.3%} rm_term_med={tm2:.4f} p10={t102:.4f} p90={t902:.4f} "
                  f"paired_ratio_med={rm_:.4f} paired_ratio_p10={r10:.4f} paired_ratio_p90={r90:.4f} "
                  f"mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
                  f"seg21_23_med={seg['seg21_23'][0]:.4f} seg24_26_med={seg['seg24_26'][0]:.4f} "
                  f"seeds_gt1={int((rm30[:,-1]>1).sum())}/30 seeds_ge2={int((rm30[:,-1]>=2).sum())}/30 "
                  f"logshare_removed_med={np.median(logshare):.4f}")
        p.maskA = mask_orig

        combos = {}
        for cname, coldleg, exp in (("eps-two", "epscold", exp_eps_two[cost]),
                                    ("orig-two", "cold", exp_orig_two[cost])):
            def leg_rets(sd, rm_legs, coldleg=coldleg):
                out = []
                for leg in (coldleg, "panic"):
                    src = leg_rm[leg] if leg in rm_legs else leg_base[leg]
                    eq = src[0] if leg == "panic" else src[sd]
                    out.append(eq[1:] / eq[:-1] - 1)
                return np.array(out)
            scenarios = {"base": (), "rm_coldleg": (coldleg,),
                         "rm_panic": ("panic",), "rm_both": (coldleg, "panic")}
            combo = {}
            turns_all = []
            for name, rm_legs in scenarios.items():
                eqs = []
                for sd in range(30):
                    lr_base = leg_rets(sd, ())
                    eq_b, W, cf, turns = baseline_weights(lr_base, dates, cost)
                    if name == "base":
                        eq_chk, _ = combine_k(lr_base, dates, cost)
                        assert np.max(np.abs(eq_b - eq_chk)) < 1e-12
                        turns_all += turns
                        eqs.append(eq_b)
                    else:
                        eqs.append(combine_fixed(leg_rets(sd, rm_legs), W, cf))
                combo[name] = np.array(eqs)
            bm = med(combo["base"][:, -1])
            assert abs(bm - exp) < 5e-5, (cname, cost, bm, exp)
            combos[cname] = combo
            for name in scenarios:
                eqs = combo[name]
                tm, t10, t90, dm, d10, d90, seg = curve_stats(eqs, ret_yrs)
                ratio = eqs[:, -1] / combo["base"][:, -1]; rm_, r10, r90 = q(ratio)
                logshare = np.log(combo["base"][:, -1] / eqs[:, -1]) / np.log(combo["base"][:, -1])
                print(f"COMBO1153 {cname} {name} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} "
                      f"ratio_of_medians={tm/bm:.4f} paired_ratio_med={rm_:.4f} paired_ratio_p10={r10:.4f} "
                      f"paired_ratio_p90={r90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
                      f"seg21_23_med={seg['seg21_23'][0]:.4f} seg24_26_med={seg['seg24_26'][0]:.4f} "
                      f"seeds_gt1={int((eqs[:,-1]>1).sum())}/30 seeds_ge2={int((eqs[:,-1]>=2).sum())}/30 "
                      f"logshare_removed_med={np.median(logshare):.4f} "
                      f"logshare_p10={np.percentile(logshare,10):.4f} logshare_p90={np.percentile(logshare,90):.4f} "
                      f"turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}"
                      + (f" expected={exp:.4f}" if name == "base" else ""))
        # eps vs orig, same scenario
        for name in ("base", "rm_coldleg", "rm_panic", "rm_both"):
            e, o = combos["eps-two"][name], combos["orig-two"][name]
            print(f"CMP1153 {name} cost={cost:.3%} eps_term_med={med(e[:,-1]):.4f} orig_term_med={med(o[:,-1]):.4f} "
                  f"term_ratio_medfac={med(e[:,-1])/med(o[:,-1]):.4f} "
                  f"paired_seed_term_ratio_med={med(e[:,-1]/o[:,-1]):.4f} "
                  f"paired_ratio_p10={pct(e[:,-1]/o[:,-1],10):.4f} paired_ratio_p90={pct(e[:,-1]/o[:,-1],90):.4f} "
                  f"seeds_eps_ge_orig={int((e[:,-1]>=o[:,-1]).sum())}/30 "
                  f"mdd_eps_med={med([eng.mdd(x) for x in e]):.4f} mdd_orig_med={med([eng.mdd(x) for x in o]):.4f} "
                  f"mdd_diff_eps_minus_orig_med={med([eng.mdd(x) for x in e])-med([eng.mdd(x) for x in o]):+.4f} "
                  f"term_diff_medfac={med(e[:,-1])-med(o[:,-1]):+.4f}")
        store[cost] = (leg_base, leg_rm, combos)
    print("ASSERT1153 eps-two base 0.25/0.5/1% = 2.5198/2.1780/1.6293 (1137), orig-two base = "
          "2.5765/2.2019/1.6043 (1134/1137), legs epscold = 2.3912/1.9868/1.3652 (1132), "
          "cold/panic 0.5% = 1.9978/2.2082: all match (4dp); baseline slot rebuild = engine eq (<1e-9), "
          "fixed-weight base = combine_k (<1e-12)")

    # 0.5% detail: yearly/weekly/roll via eng.summarize + paired weekly t
    leg_base, leg_rm, combos = store[0.005]
    for cname in ("eps-two", "orig-two"):
        for name in ("base", "rm_both"):
            eng.summarize(f"{cname}-{name} cost=0.500%", combos[cname][name], dates, ret_yrs, ew_w)
    for leg in ("epscold", "cold", "panic"):
        rm30 = np.repeat(leg_rm[leg], 30, axis=0) if leg == "panic" else leg_rm[leg]
        eng.summarize(f"{leg}-rm5 cost=0.500%", rm30, dates, ret_yrs, ew_w)
    for name in ("base", "rm_both"):
        tm_, t10_, t90_, nw_ = paired_weekly_t(combos["eps-two"][name], combos["orig-two"][name], dates)
        print(f"CMP1153 {name} eps_vs_orig paired_seed_weekly_logdiff_t_med={tm_:.2f} "
              f"p10={t10_:.2f} p90={t90_:.2f} nweeks={nw_} (0.5%)")
    for cname in ("eps-two", "orig-two"):
        tm_, t10_, t90_, nw_ = paired_weekly_t(combos[cname]["rm_both"], combos[cname]["base"], dates)
        print(f"CMP1153 {cname} rm_both_vs_base paired_seed_weekly_logdiff_t_med={tm_:.2f} "
              f"p10={t10_:.2f} p90={t90_:.2f} nweeks={nw_} (0.5%)")


    # ---- 1153 yearly/segment decomposition (0.5% main; segment shares all costs) ----
    years = [2021,2022,2023,2024,2025,2026]
    def yearly_factors(eqs):
        rets = eqs[:,1:]/eqs[:,:-1]-1
        return np.array([[np.prod(1+rets[k, ret_yrs==y]) for y in years] for k in range(len(eqs))])
    def decomp(tag, base_eqs, rm_eqs):
        bf, rf = yearly_factors(base_eqs), yearly_factors(rm_eqs)
        bl, rl = np.log(bf), np.log(rf); rem = bl-rl; tot = rem.sum(1)
        assert np.max(np.abs(tot-np.log(base_eqs[:,-1]/rm_eqs[:,-1])))<1e-9
        assert np.max(np.abs(bl.sum(1)-np.log(base_eqs[:,-1])))<1e-9
        share = rem/tot[:,None]
        for j,y in enumerate(years):
            print(f"YEAR1153 {tag} yr={y} base_fac_med={med(bf[:,j]):.4f} rm_fac_med={med(rf[:,j]):.4f} "
                  f"rm_fac_p10={pct(rf[:,j],10):.4f} rm_fac_p90={pct(rf[:,j],90):.4f} "
                  f"paired_rm_over_base_med={med(rf[:,j]/bf[:,j]):.4f} "
                  f"base_logpts_med={med(bl[:,j]):.4f} rm_logpts_med={med(rl[:,j]):.4f} "
                  f"removed_logpts_med={med(rem[:,j]):.4f} removed_logpts_p10={pct(rem[:,j],10):.4f} removed_logpts_p90={pct(rem[:,j],90):.4f} "
                  f"removed_share_med={med(share[:,j]):.4f} removed_share_p10={pct(share[:,j],10):.4f} removed_share_p90={pct(share[:,j],90):.4f} "
                  f"base_logshare_med={med(bl[:,j]/bl.sum(1)):.4f} "
                  f"restore_this_year_only_term_med={med(rm_eqs[:,-1]*np.exp(rem[:,j])):.4f} "
                  f"seeds_rm_gt1={int((rf[:,j]>1).sum())}/{len(rf)} seeds_base_gt1={int((bf[:,j]>1).sum())}/{len(bf)} "
                  f"seeds_argmax_removed={int((np.argmax(rem,axis=1)==j).sum())}/{len(rf)}")
        for nm, cols in (("seg21_23",[0,1,2]),("seg24_26",[3,4,5])):
            bseg=np.exp(bl[:,cols].sum(1)); rseg=np.exp(rl[:,cols].sum(1)); srem=rem[:,cols].sum(1)
            print(f"SEG1153 {tag} {nm} base_fac_med={med(bseg):.4f} rm_fac_med={med(rseg):.4f} "
                  f"paired_rm_over_base_med={med(rseg/bseg):.4f} removed_logpts_med={med(srem):.4f} "
                  f"removed_share_med={med(srem/tot):.4f} removed_share_p10={pct(srem/tot,10):.4f} removed_share_p90={pct(srem/tot,90):.4f} "
                  f"base_logshare_med={med(bl[:,cols].sum(1)/bl.sum(1)):.4f} "
                  f"restore_this_seg_only_term_med={med(rm_eqs[:,-1]*np.exp(srem)):.4f}")
        srt=np.sort(share,axis=1)[:,::-1]; hhi=(share**2).sum(1)
        print(f"CONC1153 {tag} total_removed_logpts_med={med(tot):.4f} p10={pct(tot,10):.4f} p90={pct(tot,90):.4f} "
              f"top1_share_med={med(srt[:,0]):.4f} top1_p10={pct(srt[:,0],10):.4f} top1_p90={pct(srt[:,0],90):.4f} "
              f"top2_share_med={med(srt[:,:2].sum(1)):.4f} top3_share_med={med(srt[:,:3].sum(1)):.4f} "
              f"hhi_med={med(hhi):.4f} eff_years_med={med(1/hhi):.4f} "
              f"min_year_share_med={med(srt[:,-1]):.4f} neg_removed_year_cells={int((rem<0).sum())}/{rem.size} "
              f"rm_term_med={med(rm_eqs[:,-1]):.4f} base_term_med={med(base_eqs[:,-1]):.4f}")
        return share
    print("DECOMP1153 per-seed exact log decomposition by return-date calendar year (2021 from 2021-01-04 base, 2026 to 2026-12-11 incomplete); removed_logpts_y=log(base_fac_y/rm_fac_y), shares sum to 1 per seed (medians need not); restore_this_year_only = rm_term*exp(removed_logpts_y) accounting, not tradable; rm logshare not reported (rm terminal near 1, denominator unstable)")
    for cname in ("eps-two","orig-two"):
        decomp(cname+"-rm_both cost=0.500%", combos[cname]["base"], combos[cname]["rm_both"])
    for leg in ("epscold","cold","panic"):
        b30=np.repeat(leg_base[leg],30,axis=0) if leg=="panic" else leg_base[leg]
        r30=np.repeat(leg_rm[leg],30,axis=0) if leg=="panic" else leg_rm[leg]
        decomp(leg+"-rm5 cost=0.500%", b30, r30)
    # segment removed shares at other costs (eps/orig rm_both)
    for cost in eng.COSTS:
        _,_,comb_c = store[cost]
        for cname in ("eps-two","orig-two"):
            bf=yearly_factors(comb_c[cname]["base"]); rf=yearly_factors(comb_c[cname]["rm_both"])
            rem=np.log(bf)-np.log(rf); tot=rem.sum(1)
            print(f"SEGCOST1153 {cname} cost={cost:.3%} removed_share_21_23_med={med(rem[:,:3].sum(1)/tot):.4f} "
                  f"removed_share_24_26_med={med(rem[:,3:].sum(1)/tot):.4f} "
                  f"year_shares_med="+"/".join(f"{med(rem[:,j]/tot):.4f}" for j in range(6))+
                  f" top1_share_med={med(np.sort(rem/tot[:,None],axis=1)[:,-1]):.4f}")
    # removed trades by exit year (0.5%), slot log sum descriptive only
    for leg in ("epscold","cold","panic"):
        rows=[]
        for tr,removed in trade_store[leg]:
            cnt={y:0 for y in years}; sl={y:0.0 for y in years}; allcnt={y:0 for y in years}
            for j,(en,x,i,r,entcap) in enumerate(tr):
                y=int(p.days[x][:4]); allcnt[y]+=1
                if j in removed:
                    cnt[y]+=1; sl[y]+=math.log(1+r-0.005)
            rows.append((cnt,sl,allcnt))
        for y in years:
            c=np.array([r[0][y] for r in rows],float); v=np.array([r[1][y] for r in rows],float)
            tot_v=np.array([sum(r[1].values()) for r in rows]); ac=np.array([r[2][y] for r in rows],float)
            print(f"RMTRADES1153 {leg} exit_yr={y} removed_cnt_med={med(c):.1f} removed_cnt_min={c.min():.0f} removed_cnt_max={c.max():.0f} "
                  f"all_trades_cnt_med={med(ac):.1f} slot_logsum_med={med(v):.4f} slot_logshare_med={med(v/tot_v):.4f} nseeds={len(rows)}")
    print("RMTRADESNOTE1153 slot_logsum=sum log(1+r-cost) over removed slot trades by exit year; NOT additive to combo log (slot capital 1/K and sleeve weight 1/2 and compounding/weights excluded), count composition only")

    # random control two-leg at 0.5% (1134/1137 verbatim pools, no eps mask)
    p.maskA = mask_orig
    rlegs = {}
    eqs = []
    for sd in range(30):
        eq, tr_ = eng.run_cold(p, a, b, 0.005, sd, rand=True)
        eqs.append(eq)
    rlegs["cold"] = np.array(eqs)
    eqs = []
    for sd in range(30):
        eq, tr_, _ = eng.run_panic(p, a, b, 0.005, sd, rand=True)
        eqs.append(eq)
    rlegs["panic"] = np.array(eqs)
    reqs, rturns = [], []
    for sd in range(30):
        lr = np.array([rlegs["cold"][sd][1:]/rlegs["cold"][sd][:-1]-1,
                       rlegs["panic"][sd][1:]/rlegs["panic"][sd][:-1]-1])
        eq, tn = combine_k(lr, dates, 0.005)
        reqs.append(eq); rturns += tn
    req = np.array(reqs)
    assert abs(med(req[:, -1]) - 1.1660) < 5e-5, med(req[:, -1])
    dm, d10, d90 = q([eng.mdd(e) for e in req])
    print(f"RANDCOMBO1153 rand-two-leg cost=0.500% term_med={med(req[:,-1]):.4f} p10={pct(req[:,-1],10):.4f} "
          f"p90={pct(req[:,-1],90):.4f} mdd_med={dm:.4f} turn_mean={np.mean(rturns):.4f} anchor1134=1.1660")
    eng.summarize("rand-two-leg cost=0.500%", req, dates, ret_yrs, ew_w)
    for cname in ("eps-two", "orig-two"):
        for name in ("base", "rm_both"):
            tm_, t10_, t90_, nw_ = paired_weekly_t(combos[cname][name], req, dates)
            print(f"RANDDIFF1153 {cname}-{name}_vs_randtwo paired_seed_weekly_logdiff_t_med={tm_:.2f} "
                  f"p10={t10_:.2f} p90={t90_:.2f} nweeks={nw_} "
                  f"term_ratio_medfac={med(combos[cname][name][:,-1])/med(req[:,-1]):.4f}")

    print("TRIALS1153 trials=1; yearly/segment decomposition of 1147 only, concentration metrics descriptive (top1/top2/HHI/restore-one-year), 0 new parameters, 0 search, no rule/filter change; inherited 1147:  descriptive eps-two (1137) remove-best5pct vs orig-two same convention "
          "(1049 accounting), 4 scenarios x 2 combos x 3 cost tiers + single-leg removal, 0 new "
          "parameters, 0 search, no filter/rule change; eps filter frozen 1132, legs/rebalance "
          "inherited 945/949/955 via 981, panel 942 ext; hist ~15000 param sets selection bias not removed")
    print("NOTE1153 yearly split by return date, a removed trade held across year-end splits its MTM across years (exit-year table separate); 2021 partial from 01-04 base and 2026 incomplete to 12-11 so year shares not full-year comparable; shares are of removed log, not of terminal level; restore-one-year is accounting add-back, not a tradable subset; ")
    print("NOTE1147 accounting removal not tradable rerun (slot freed in reality, replacement unknown, "
          "removed terminal not a filter return); combo weights/turnover held at baseline path (1049 "
          "declared approximation, drift feedback excluded, deviation unverified); best ranked by slot "
          "net rate r-cost (entry-capital weight not in ranking); open-at-end positions never removed "
          "(later gain would understate dependence, unverified); panic deterministic, same removed set "
          "all seeds; eps filter motivated by 1125 same-sample audit, legs selected knowing 2021-2026: "
          "in-sample/pseudo-OOS, true OOS unverified; 2026 incomplete to 2026-12-11, 2021 from "
          "2021-01-04 base; fin PIT pubDate<=signal (same-day pub intraday timing unverified); "
          "2026-12-09..11 isST placeholder False/amount NaN unverified (942); delisted final-crash "
          "completeness unverified; dividend adjustment unverified; slippage beyond fixed cost "
          "unverified; rebalance tau*c combined convention unverified; random control inherits engine "
          "rand pools (unfiltered elig), not tradable; two sleeves conflicts single-stock decision, "
          "research only. Paper only, no orders.")
    print("DONE1153")

if __name__ == "__main__":
    main()
