#!/usr/bin/env python3
"""1220 eps two-leg Oct-Dec 2022 (Q4) leg split (extends 1195 verbatim; NEW descriptive only: 2022-10/11/12 separately and combined 2022-09-30->2022-12-30, exact per-seed decomposition of combo_restore3 excess log into epscold/panic/cf contributions (leg attrib minus half EW log, sleeve 1/2) with signed shares, standalone leg excess cross-check, vs 1195 Sep recovery +0.0784 (eps share 0.7151/panic 0.2851) and cumulative excess gap from 2022-04-06 (Sep-end -0.0545 to Dec-end -0.0947). trials=1, 0 new params, no search. Paper only.
---
1195 eps two-leg Sep 2022 recovery leg split (extends 1190 verbatim; NEW descriptive only: 2022-09 window 2022-08-31->2022-09-30 exact per-seed decomposition of combo_restore3 excess log +0.0784 (1185) into epscold/panic/cf contributions (leg attrib minus half EW log, sleeve 1/2) with shares, standalone leg excess cross-check + baseline-leg context, contrasted with 1190 May-Jul combined half-half drag -0.1720 (eps share 0.5227 / panic 0.4753). trials=1, 0 new params, no search. Paper only.
---
1190 eps two-leg May-Jul 2022 lag leg split (extends 1185 verbatim; NEW descriptive only: for 2022-05/06/07 separately and combined 2022-04-29->2022-07-29, exact per-seed decomposition of combo_restore3 log-minus-EW into epscold/panic/cf contributions (leg attrib minus half EW log, sleeve 1/2) with shares, plus standalone leg log-minus-EW (epscold_rm5 30 seeds, panic_restore3 deterministic) half-weighted cross-check and baseline-leg excess context. trials=1, 0 new params, no search. Paper only.
---
1185 eps two-leg 2022 weakening segment vs EW, monthly (extends 1180
verbatim; segment = 1180 SUB first cut 2022-04-06->2022-12-30, where
restore3 fac_med 0.9138 vs EW 1.0046, log diff -0.0947). NEW descriptive
only: month-end cuts (Apr partial from 04-06, then calendar month-end
trading days to 2022-12-30), per-month fac/log/log-minus-EW for
combo_restore3(=rm_both in 2022)/combo_base, epscold_rm5/base,
panic_restore3(=rm6 in 2022)/panic_base vs EW (0.5% headline; segment
aggregate also 0.25%/1% combos), per-seed exact leg log attribution
(eps/panic/cf, median), cumulative excess log by month-end, segment
daily corr/beta vs EW, panic-day (nDN>=50) counts per month, pre-segment
2021-12-31->2022-04-06 and full-calendar-2022 context aggregates.
trials=1, 0 new params, no search. Paper only.
---
1180 eps two-leg trough 2024-02-07 vs mainboard equal-weight, same window
(extends 1175 verbatim; EW = Panel.mret daily mean return of main-board
traded non-bad names, cumprod, no cost, same universe/panel as 1175).
NEW descriptive only: EW own MDD peak/trough, EW fixed window
2022-04-06->2024-02-07 (1175 restore3 modal peak/trough), trough position
(running-max drawdown, percentile, distance to EW own trough 2024-02-05),
same fixed window for restore3/rm_both/base combos + panic/epscold legs
(0.5% headline, all costs for combos), subperiod split via EW own peak
2023-03-01 and 2023-12-29, daily corr/beta vs EW over fixed window,
Feb-2024 path. trials=1, 0 new params, no search. Paper only.
---
1175 eps restore3 drawdown-deepening composition (extends 1170 verbatim).
1170: eps-two restore3 term median 1.1350 MDD -0.2769 vs full-removal
0.9828/-0.2561, baseline 2.1780/-0.2332; panic restore3 1.5921/-0.4061.
This item descriptive only: per-seed MDD peak/trough dates+values+duration+
recovery for restore3/full-removal/baseline combos (all costs, 0.5% headline),
exact log attribution peak->trough and start->peak split epscold/panic/rebal-cf
(proportional allocation of daily log(1+w.r) by w_i*r_i/r, cf separate, sums to
log trough/peak), leg factors over the window, paired restore-vs-rm/base
deepening identity and cross-window ratios, panic/epscold leg peak-trough,
median-seed monthly attribution + worst days, restore/rm level ratios at the
restored trades' entry/exit and at peak/trough. trials=1, 0 new params.
---
1170 eps ex-best5 restore panic-2024 three trades: yearly/segment composition.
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
# ENV1220 reproducibility pin (same as 1190) (disclosed): 1185 frozen numbers were produced
# under numpy 1.26.4; venv-paper numpy 2.5.5 changed quicksort argsort tie
# order in Panel.pct, shifting maskA pool 8450->8451 cells and breaking every
# 1185 anchor (verified 2026-12-13). If started under numpy>=2, re-exec the
# system python3 (numpy 1.26.4 / pandas 2.1.4) so the 1185口径 reproduces
# exactly; venv site-packages is appended AFTER numpy/pandas load, only to
# provide fastparquet for the fin parquet read.
if os.environ.get("HELPER1220_REEXEC") != "1":
    try:
        import numpy as _np0
        _np_major = int(_np0.__version__.split(".")[0])
    except Exception:
        _np_major = 0
    if _np_major >= 2 and os.path.exists("/usr/bin/python3"):
        print(f"ENV1220 started under numpy={_np0.__version__} (venv-paper); "
              "argsort tie-order drift vs 1185 frozen numpy1.26.4 "
              "(maskA pool 8451 vs 8450) breaks 1185 anchors; "
              "re-exec /usr/bin/python3 to reproduce 1185口径 exactly", flush=True)
        _env = dict(os.environ); _env["HELPER1220_REEXEC"] = "1"
        os.execve("/usr/bin/python3",
                  ["/usr/bin/python3", os.path.abspath(__file__)] + sys.argv[1:], _env)
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
_venv_sp = os.path.expanduser("~/workspace/venv-paper/lib/python3.12/site-packages")
if os.path.isdir(_venv_sp) and _venv_sp not in sys.path:
    sys.path.append(_venv_sp)  # fastparquet only; numpy/pandas already loaded
print(f"ENV1220 python={sys.executable} numpy={np.__version__} pandas={pd.__version__}")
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

    # ================= 1175 drawdown-deepening composition =================
    def dd_info(eq):
        eq = np.asarray(eq, float)
        dd = eq / np.maximum.accumulate(eq) - 1
        q = int(np.argmin(dd)); pk = int(np.argmax(eq[:q + 1]))
        rec = next((t for t in range(q + 1, len(eq)) if eq[t] >= eq[pk]), -1)
        return dict(peak=pk, trough=q, mdd=float(dd[q]), peak_val=float(eq[pk]),
                    trough_val=float(eq[q]), dur=q - pk, rec=rec,
                    rec_dur=(rec - q if rec >= 0 else -1))
    def attrib(eps_eq, panic_eq, W, cf, i0, i1):
        """Exact log attribution over eq-index window i0->i1 (steps i0..i1-1).
        Daily log(1+r), r=w0*re+w1*rp, allocated proportionally w_i*r_i/r;
        rebal cf log separate. Sum = log(combo[i1]/combo[i0])."""
        if i1 <= i0:
            return 0.0, 0.0, 0.0, 0.0
        re = eps_eq[1:] / eps_eq[:-1] - 1; rp = panic_eq[1:] / panic_eq[:-1] - 1
        s = slice(i0, i1)
        ce = W[s, 0] * re[s]; cp = W[s, 1] * rp[s]; r = ce + cp
        lg = np.log1p(r)
        ok = np.abs(r) > 1e-15
        a_eps = float(np.sum(np.where(ok, lg * ce / np.where(ok, r, 1.0), 0.0)))
        a_pan = float(np.sum(np.where(ok, lg * cp / np.where(ok, r, 1.0), 0.0)))
        a_cf = float(np.sum(np.log(cf[s])))
        return a_eps, a_pan, a_cf, a_eps + a_pan + a_cf
    def mode_str(idxs):
        c = Counter(dates[i] for i in idxs)
        d0, n0 = c.most_common(1)[0]
        yrs = Counter(dates[i][:4] for i in idxs)
        return d0, n0, "/".join(f"{y}:{yrs.get(y, 0)}" for y in map(str, years))
    dd_store = {}
    for cost_ in eng.COSTS:
        st = store[cost_]
        tr_c, rem_c, open_c, order_c = st["trades"]["panic"][0]
        g24_c = [j for j in rem_c if p.days[tr_c[j][1]][:4] == "2024"]
        panic_R3 = rebuild_slot_leg(p, "panic", tr_c + open_c, rem_c - set(g24_c), cost_, a, b)
        combo_R3 = combo_with_panic(cost_, panic_R3)
        variants = {
            "base": (st["combo"]["base"], st["leg_base"]["epscold"], st["leg_base"]["panic"][0]),
            "rm_both": (st["combo"]["rm_both"], st["leg_rm"]["epscold"], st["leg_rm"]["panic"][0]),
            "restore3": (combo_R3, st["leg_rm"]["epscold"], panic_R3),
        }
        dd_store[cost_] = dict(variants=variants, panic_R3=panic_R3, combo_R3=combo_R3, info={})
        for vname, (ceqs, eps_eqs, panic_eq) in variants.items():
            infos = []
            for sd_ in range(30):
                info = dd_info(ceqs[sd_]); W_, cf_, _t = st["wcf"][sd_]
                ae, ap, acf, tot = attrib(eps_eqs[sd_], panic_eq, W_, cf_,
                                          info["peak"], info["trough"])
                assert abs(tot - math.log(info["trough_val"] / info["peak_val"])) < 1e-9
                be, bp, bcf, btot = attrib(eps_eqs[sd_], panic_eq, W_, cf_, 0, info["peak"])
                assert abs(btot - math.log(info["peak_val"] / ceqs[sd_][0])) < 1e-9
                info.update(a_eps=ae, a_pan=ap, a_cf=acf, a_tot=tot,
                            b_eps=be, b_pan=bp, b_cf=bcf, b_tot=btot,
                            eps_fac=float(eps_eqs[sd_][info["trough"]] / eps_eqs[sd_][info["peak"]]),
                            pan_fac=float(panic_eq[info["trough"]] / panic_eq[info["peak"]]),
                            w_eps_peak=float(W_[min(info["peak"], len(W_) - 1), 0]),
                            term=float(ceqs[sd_][-1]))
                infos.append(info)
            dd_store[cost_]["info"][vname] = infos
            pk_d, pk_n, pk_y = mode_str([i["peak"] for i in infos])
            tr_d, tr_n, tr_y = mode_str([i["trough"] for i in infos])
            recs = [i["rec_dur"] for i in infos if i["rec"] >= 0]
            print(f"DD1175 cost={cost_:.3%} variant={vname} term_med={med([i['term'] for i in infos]):.4f} "
                  f"mdd_med={med([i['mdd'] for i in infos]):.4f} mdd_p10={pct([i['mdd'] for i in infos], 10):.4f} "
                  f"mdd_p90={pct([i['mdd'] for i in infos], 90):.4f} "
                  f"peak_mode={pk_d}({pk_n}/30) peak_years={pk_y} trough_mode={tr_d}({tr_n}/30) trough_years={tr_y} "
                  f"dur_td_med={med([i['dur'] for i in infos]):.1f} dur_p10={pct([i['dur'] for i in infos], 10):.1f} "
                  f"dur_p90={pct([i['dur'] for i in infos], 90):.1f} "
                  f"peak_val_med={med([i['peak_val'] for i in infos]):.4f} trough_val_med={med([i['trough_val'] for i in infos]):.4f} "
                  f"recovered={len(recs)}/30 rec_dur_td_med={med(recs) if recs else float('nan'):.1f} "
                  f"attrib_peak_trough_logpts_med eps={med([i['a_eps'] for i in infos]):.4f} "
                  f"panic={med([i['a_pan'] for i in infos]):.4f} cf={med([i['a_cf'] for i in infos]):.4f} "
                  f"total={med([i['a_tot'] for i in infos]):.4f} "
                  f"share_eps_med={med([i['a_eps']/i['a_tot'] for i in infos]):.4f} "
                  f"share_panic_med={med([i['a_pan']/i['a_tot'] for i in infos]):.4f} "
                  f"leg_fac_peak_trough_med eps={med([i['eps_fac'] for i in infos]):.4f} "
                  f"panic={med([i['pan_fac'] for i in infos]):.4f} "
                  f"attrib_start_peak_logpts_med eps={med([i['b_eps'] for i in infos]):.4f} "
                  f"panic={med([i['b_pan'] for i in infos]):.4f} cf={med([i['b_cf'] for i in infos]):.4f} "
                  f"total={med([i['b_tot'] for i in infos]):.4f} w_eps_at_peak_med={med([i['w_eps_peak'] for i in infos]):.4f}")
            if cost_ == 0.005:
                for sd_, i in enumerate(infos):
                    print(f"DDSEED1175 variant={vname} seed={sd_} peak={dates[i['peak']]} trough={dates[i['trough']]} "
                          f"mdd={i['mdd']:.4f} peak_val={i['peak_val']:.4f} trough_val={i['trough_val']:.4f} "
                          f"dur_td={i['dur']} rec={dates[i['rec']] if i['rec'] >= 0 else 'none'} "
                          f"a_eps={i['a_eps']:.4f} a_panic={i['a_pan']:.4f} a_cf={i['a_cf']:.4f} a_tot={i['a_tot']:.4f} "
                          f"eps_fac={i['eps_fac']:.4f} pan_fac={i['pan_fac']:.4f} term={i['term']:.4f}")
        # paired restore3 vs rm_both / base
        for other in ("rm_both", "base"):
            ri = dd_store[cost_]["info"]["restore3"]; oi = dd_store[cost_]["info"][other]
            reqs = variants["restore3"][0]; oeqs = variants[other][0]
            d_mdd = [ri[s]["mdd"] - oi[s]["mdd"] for s in range(30)]
            d_logdd = [math.log1p(ri[s]["mdd"]) - math.log1p(oi[s]["mdd"]) for s in range(30)]
            d_logpeak = [math.log(ri[s]["peak_val"]) - math.log(oi[s]["peak_val"]) for s in range(30)]
            d_logtrough = [math.log(ri[s]["trough_val"]) - math.log(oi[s]["trough_val"]) for s in range(30)]
            assert max(abs(d_logdd[s] - (d_logtrough[s] - d_logpeak[s])) for s in range(30)) < 1e-12
            cross_o_on_r = [oeqs[s][ri[s]["trough"]] / oeqs[s][ri[s]["peak"]] - 1 for s in range(30)]
            cross_r_on_o = [reqs[s][oi[s]["trough"]] / reqs[s][oi[s]["peak"]] - 1 for s in range(30)]
            ratio_at_rpeak = [reqs[s][ri[s]["peak"]] / oeqs[s][ri[s]["peak"]] for s in range(30)]
            ratio_at_rtrough = [reqs[s][ri[s]["trough"]] / oeqs[s][ri[s]["trough"]] for s in range(30)]
            print(f"DDPAIR1175 cost={cost_:.3%} restore3_vs_{other} d_mdd_med={med(d_mdd):.4f} "
                  f"d_mdd_p10={pct(d_mdd, 10):.4f} d_mdd_p90={pct(d_mdd, 90):.4f} "
                  f"seeds_deeper={sum(1 for v in d_mdd if v < -1e-12)}/30 seeds_equal={sum(1 for v in d_mdd if abs(v) <= 1e-12)}/30 "
                  f"seeds_shallower={sum(1 for v in d_mdd if v > 1e-12)}/30 "
                  f"same_peak_date={sum(1 for s in range(30) if ri[s]['peak'] == oi[s]['peak'])}/30 "
                  f"same_trough_date={sum(1 for s in range(30) if ri[s]['trough'] == oi[s]['trough'])}/30 "
                  f"peak_shift_td_med={med([ri[s]['peak'] - oi[s]['peak'] for s in range(30)]):.1f} "
                  f"trough_shift_td_med={med([ri[s]['trough'] - oi[s]['trough'] for s in range(30)]):.1f} "
                  f"d_log1pmdd_med={med(d_logdd):.4f} d_log_peakval_own_med={med(d_logpeak):.4f} "
                  f"d_log_troughval_own_med={med(d_logtrough):.4f} "
                  f"other_dd_over_restore_window_med={med(cross_o_on_r):.4f} "
                  f"restore_dd_over_other_window_med={med(cross_r_on_o):.4f} "
                  f"ratio_restore_other_at_restore_peak_med={med(ratio_at_rpeak):.4f} "
                  f"ratio_at_restore_trough_med={med(ratio_at_rtrough):.4f}")
        # leg-level peak/trough
        for leg_name, eq in (("panic_base", st["leg_base"]["panic"][0]),
                             ("panic_rm6", st["leg_rm"]["panic"][0]),
                             ("panic_restore3", panic_R3)):
            i = dd_info(eq)
            print(f"DDLEG1175 cost={cost_:.3%} leg={leg_name} term={eq[-1]:.4f} mdd={i['mdd']:.4f} "
                  f"peak={dates[i['peak']]} peak_val={i['peak_val']:.4f} trough={dates[i['trough']]} "
                  f"trough_val={i['trough_val']:.4f} dur_td={i['dur']} "
                  f"rec={dates[i['rec']] if i['rec'] >= 0 else 'none'}")
        for leg_name, eqs in (("epscold_base", st["leg_base"]["epscold"]),
                              ("epscold_rm5", st["leg_rm"]["epscold"])):
            infos = [dd_info(e) for e in eqs]
            pk_d, pk_n, pk_y = mode_str([i["peak"] for i in infos])
            tr_d, tr_n, tr_y = mode_str([i["trough"] for i in infos])
            print(f"DDLEG1175 cost={cost_:.3%} leg={leg_name} term_med={med([e[-1] for e in eqs]):.4f} "
                  f"mdd_med={med([i['mdd'] for i in infos]):.4f} peak_mode={pk_d}({pk_n}/30) peak_years={pk_y} "
                  f"trough_mode={tr_d}({tr_n}/30) trough_years={tr_y} dur_td_med={med([i['dur'] for i in infos]):.1f} "
                  f"peak_val_med={med([i['peak_val'] for i in infos]):.4f} trough_val_med={med([i['trough_val'] for i in infos]):.4f} "
                  f"recovered={sum(1 for i in infos if i['rec'] >= 0)}/30")
    # 0.5% anchors + representative (median-MDD) seed detail
    ri5 = dd_store[0.005]["info"]["restore3"]
    assert abs(med([i["mdd"] for i in ri5]) - (-0.2769)) < 5e-5
    assert abs(med([i["mdd"] for i in dd_store[0.005]["info"]["rm_both"]]) - (-0.2561)) < 5e-5
    assert abs(med([i["mdd"] for i in dd_store[0.005]["info"]["base"]]) - (-0.2332)) < 5e-5
    assert abs(dd_info(dd_store[0.005]["panic_R3"])["mdd"] - (-0.4061)) < 5e-5
    print("ASSERT1175 0.5% combo mdd med restore3=-0.2769 rm_both=-0.2561 base=-0.2332, "
          "panic restore3 mdd=-0.4061 match 1170 (4dp); attrib sums to log trough/peak (<1e-9) every seed/variant/cost")
    rep = int(np.argmin([abs(i["mdd"] - med([j["mdd"] for j in ri5])) for i in ri5]))
    st5 = store[0.005]
    for vname in ("restore3", "rm_both", "base"):
        i = dd_store[0.005]["info"][vname][rep]
        ceq = dd_store[0.005]["variants"][vname][0][rep]
        print(f"DDREP1175 rep_seed={rep} variant={vname} peak={dates[i['peak']]} peak_val={i['peak_val']:.4f} "
              f"trough={dates[i['trough']]} trough_val={i['trough_val']:.4f} mdd={i['mdd']:.4f} dur_td={i['dur']} "
              f"rec={dates[i['rec']] if i['rec'] >= 0 else 'none'} term={i['term']:.4f} "
              f"a_eps={i['a_eps']:.4f} a_panic={i['a_pan']:.4f} a_cf={i['a_cf']:.4f} a_tot={i['a_tot']:.4f} "
              f"share_eps={i['a_eps']/i['a_tot']:.4f} share_panic={i['a_pan']/i['a_tot']:.4f} "
              f"eps_fac={i['eps_fac']:.4f} pan_fac={i['pan_fac']:.4f} "
              f"b_eps_start_peak={i['b_eps']:.4f} b_panic_start_peak={i['b_pan']:.4f} b_tot_start_peak={i['b_tot']:.4f}")
        # monthly attribution peak->trough, rep seed
        eps_eq = dd_store[0.005]["variants"][vname][1][rep]
        panic_eq = dd_store[0.005]["variants"][vname][2]
        W_, cf_, _t = st5["wcf"][rep]
        months_dd = {}
        for s_ in range(i["peak"], i["trough"]):
            ae, ap, acf, tot = attrib(eps_eq, panic_eq, W_, cf_, s_, s_ + 1)
            mkey = dates[s_ + 1][:7]
            acc = months_dd.setdefault(mkey, [0.0, 0.0, 0.0, 0.0, 0])
            acc[0] += ae; acc[1] += ap; acc[2] += acf; acc[3] += tot; acc[4] += 1
        for mkey in sorted(months_dd):
            ae, ap, acf, tot, nd = months_dd[mkey]
            print(f"DDMONTH1175 rep_seed={rep} variant={vname} month={mkey} ndays={nd} "
                  f"a_eps={ae:.4f} a_panic={ap:.4f} a_cf={acf:.4f} a_tot={tot:.4f} fac={math.exp(tot):.4f}")
        if vname == "restore3":
            re = eps_eq[1:] / eps_eq[:-1] - 1; rp = panic_eq[1:] / panic_eq[:-1] - 1
            combo_r = ceq[1:] / ceq[:-1] - 1
            worst = sorted(range(i["peak"], i["trough"]), key=lambda s_: combo_r[s_])[:10]
            for s_ in sorted(worst):
                print(f"DDWORST1175 rep_seed={rep} variant=restore3 date={dates[s_ + 1]} combo_r={combo_r[s_]:.4f} "
                      f"eps_r={re[s_]:.4f} panic_r={rp[s_]:.4f} w_eps={W_[s_, 0]:.4f} w_panic={W_[s_, 1]:.4f}")
    # restore/rm level ratios at restored-trade dates + rep peak/trough (0.5%)
    panic_rm5 = st5["leg_rm"]["panic"][0]; panic_R35 = dd_store[0.005]["panic_R3"]
    combo_rm5 = st5["combo"]["rm_both"]; combo_R35 = dd_store[0.005]["combo_R3"]
    date_idx = {d: k for k, d in enumerate(dates)}
    rep_i = ri5[rep]
    for dstr in ("2024-02-05", "2024-02-06", "2024-02-29", "2024-11-01", "2024-11-04",
                 "2024-11-18", dates[rep_i["peak"]], dates[rep_i["trough"]]):
        k = date_idx[dstr]
        print(f"RATIO1175 date={dstr} panic_restore3={panic_R35[k]:.4f} panic_rm6={panic_rm5[k]:.4f} "
              f"panic_ratio={panic_R35[k]/panic_rm5[k]:.4f} "
              f"combo_restore3_med={med(combo_R35[:, k]):.4f} combo_rmboth_med={med(combo_rm5[:, k]):.4f} "
              f"combo_ratio_med={med(combo_R35[:, k]/combo_rm5[:, k]):.4f} "
              f"combo_ratio_rep={combo_R35[rep, k]/combo_rm5[rep, k]:.4f}")
    # yearly split of peak->trough attribution, 0.5% medians across seeds
    for vname in ("restore3", "rm_both", "base"):
        eps_eqs = dd_store[0.005]["variants"][vname][1]
        panic_eq = dd_store[0.005]["variants"][vname][2]
        per_year = {y: [] for y in years}
        for sd_ in range(30):
            i = dd_store[0.005]["info"][vname][sd_]
            W_, cf_, _t = st5["wcf"][sd_]
            acc = {y: [0.0, 0.0, 0.0] for y in years}
            for s_ in range(i["peak"], i["trough"]):
                ae, ap, acf, tot = attrib(eps_eqs[sd_], panic_eq, W_, cf_, s_, s_ + 1)
                y_ = int(dates[s_ + 1][:4])
                acc[y_][0] += ae; acc[y_][1] += ap; acc[y_][2] += tot
            for y in years:
                per_year[y].append(acc[y])
        for y in years:
            print(f"DDYEAR1175 variant={vname} yr={y} a_eps_med={med([v[0] for v in per_year[y]]):.4f} "
                  f"a_panic_med={med([v[1] for v in per_year[y]]):.4f} a_tot_med={med([v[2] for v in per_year[y]]):.4f} "
                  f"seeds_window_includes={sum(1 for v in per_year[y] if abs(v[2]) > 1e-12)}/30")
    # restored trades' MTM at the combo/panic trough (2024-02-07) and daily Feb path
    tr5, rem5, open5, order5 = st5["trades"]["panic"][0]
    trough_k = date_idx[dates[rep_i["trough"]]]
    for j in sorted([j for j in rem5 if p.days[tr5[j][1]][:4] == "2024"],
                    key=lambda j: order5.index(j)):
        en, x, i_, r_, entcap_ = tr5[j]
        held_at_trough = en <= a + trough_k < x
        mtm = float(p.Cf[a + trough_k, i_] / p.Cf[en, i_] - 1) if held_at_trough else float("nan")
        print(f"DDTRADE1175 sym={p.syms[i_]} entry={p.days[en]} exit={p.days[x]} gross_r={r_:.4f} "
              f"net_r={r_ - 0.005:.4f} entcap_baseline_leg={entcap_:.4f} "
              f"held_at_trough_{dates[trough_k]}={int(held_at_trough)} mtm_r_at_trough={mtm:.4f} "
              f"trough_minus_entry_td={trough_k - (en - a)} exit_minus_trough_td={(x - a) - trough_k}")
    for dstr in ("2024-02-01", "2024-02-02", "2024-02-05", "2024-02-06", "2024-02-07",
                 "2024-02-08", "2024-02-19", "2024-02-29"):
        k = date_idx[dstr]
        print(f"DDFEB1175 date={dstr} panic_restore3={panic_R35[k]:.4f} panic_rm6={panic_rm5[k]:.4f} "
              f"panic_ratio={panic_R35[k]/panic_rm5[k]:.4f} panic_diff={panic_R35[k]-panic_rm5[k]:.4f} "
              f"combo_restore3_med={med(combo_R35[:, k]):.4f} combo_rmboth_med={med(combo_rm5[:, k]):.4f} "
              f"combo_ratio_med={med(combo_R35[:, k]/combo_rm5[:, k]):.4f}")
    print("NOTE1175 descriptive only: peak/trough are ex-post curve extrema of accounting-removal/restore "
          "curves (1049, weights baseline-fixed), not tradable signals; log attribution proportional "
          "allocation is an accounting split (daily interaction allocated by w_i*r_i/r), cf=rebal cost; "
          "median-seed rep is illustrative, seed dispersion in DDSEED1175; recovery censored at 2026-12-11.")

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

    # ================= 1180 EW trough vs eps two-leg (descriptive) =================
    # EW curve `ew` built above verbatim 1170: cumprod(1+p.mret[a+1:b+1]),
    # mret[t]=mean Rc[t] over main & traded & ~bad (Panel.build, helper981).
    k_pk = date_idx["2022-04-06"]; k_tr = date_idx["2024-02-07"]
    assert k_tr - k_pk == 451, (k_pk, k_tr)
    ew_i = dd_info(ew)
    assert abs(ew[-1] - 1.3572) < 5e-5 and abs(ew_i["mdd"] - (-0.3080)) < 5e-5, (ew[-1], ew_i)
    print(f"EW1180 own term={ew[-1]:.4f} mdd={ew_i['mdd']:.4f} peak={dates[ew_i['peak']]} "
          f"peak_val={ew_i['peak_val']:.4f} trough={dates[ew_i['trough']]} trough_val={ew_i['trough_val']:.4f} "
          f"dur_td={ew_i['dur']} rec={dates[ew_i['rec']] if ew_i['rec']>=0 else 'none'} "
          f"rec_dur_td={ew_i['rec_dur']}")
    for dstr in ("2022-01-12", "2022-04-06", "2023-03-01", "2023-12-29",
                 "2024-02-05", "2024-02-06", "2024-02-07", "2024-02-08"):
        k = date_idx[dstr]; runmax_k = int(np.argmax(ew[:k+1]))
        print(f"EWPOS1180 date={dstr} ew={ew[k]:.4f} dd_from_running_max={ew[k]/ew[runmax_k]-1:.4f} "
              f"running_max_date={dates[runmax_k]} running_max_val={ew[runmax_k]:.4f} "
              f"pctile_below_in_full_window={float((ew < ew[k]).mean()):.4f} "
              f"daily_ret={ew[k]/ew[k-1]-1:.4f} nDN={int(p.nDN[a+k])} "
              f"ew_constituents={int((p.main & p.traded[a+k] & ~p.bad[a+k]).sum())}/{int(p.main.sum())}")
    ew_fixed_fac = float(ew[k_tr] / ew[k_pk]); ew_fixed_log = math.log(ew_fixed_fac)
    ew_rec_fixed = next((t for t in range(k_tr+1, len(ew)) if ew[t] >= ew[k_pk]), -1)
    print(f"EWFIXED1180 window=2022-04-06..2024-02-07 dur_td={k_tr-k_pk} start_val={ew[k_pk]:.4f} "
          f"end_val={ew[k_tr]:.4f} fac={ew_fixed_fac:.4f} ret={ew_fixed_fac-1:.4f} log={ew_fixed_log:.4f} "
          f"window_min_date={dates[k_pk+int(np.argmin(ew[k_pk:k_tr+1]))]} window_min_val={ew[k_pk:k_tr+1].min():.4f} "
          f"window_max_date={dates[k_pk+int(np.argmax(ew[k_pk:k_tr+1]))]} window_max_val={ew[k_pk:k_tr+1].max():.4f} "
          f"end_pctile_below_in_window={float((ew[k_pk:k_tr+1] < ew[k_tr]).mean()):.4f} "
          f"trough_minus_ew_own_trough_td={k_tr-ew_i['trough']} "
          f"end_vs_ew_own_trough={ew[k_tr]/ew[ew_i['trough']]-1:.4f} "
          f"rec_to_fixed_start={dates[ew_rec_fixed] if ew_rec_fixed>=0 else 'none'} "
          f"rec_dur_td={ew_rec_fixed-k_tr if ew_rec_fixed>=0 else -1}")
    # same fixed window: combos all costs, legs 0.5%
    ew_r = ew[1:] / ew[:-1] - 1
    def fixed_stats(name, eqs, cost_label):
        eqs = np.atleast_2d(np.asarray(eqs, float))
        facs = eqs[:, k_tr] / eqs[:, k_pk]; logs = np.log(facs)
        # daily corr/beta vs EW over steps k_pk..k_tr-1 (return dates k_pk+1..k_tr)
        corrs, betas = [], []
        x = ew_r[k_pk:k_tr]
        for e in eqs:
            y = (e[1:] / e[:-1] - 1)[k_pk:k_tr]
            corrs.append(float(np.corrcoef(x, y)[0, 1]))
            betas.append(float(np.cov(x, y, ddof=1)[0, 1] / np.var(x, ddof=1)))
        print(f"FIXED1180 cost={cost_label} series={name} n={len(eqs)} "
              f"start_val_med={med(eqs[:, k_pk]):.4f} end_val_med={med(eqs[:, k_tr]):.4f} "
              f"fac_med={med(facs):.4f} fac_p10={pct(facs,10):.4f} fac_p90={pct(facs,90):.4f} "
              f"ret_med={med(facs)-1:.4f} log_med={med(logs):.4f} "
              f"log_minus_ew_log_med={med(logs)-ew_fixed_log:.4f} "
              f"log_ratio_to_ew_med={med(logs)/ew_fixed_log:.4f} "
              f"corr_daily_ew_med={med(corrs):.4f} corr_p10={pct(corrs,10):.4f} corr_p90={pct(corrs,90):.4f} "
              f"beta_daily_ew_med={med(betas):.4f} beta_p10={pct(betas,10):.4f} beta_p90={pct(betas,90):.4f}")
        return facs, logs
    for cost_ in eng.COSTS:
        for vname in ("restore3", "rm_both", "base"):
            fixed_stats(f"combo_{vname}", dd_store[cost_]["variants"][vname][0], f"{cost_:.3%}")
    fixed_stats("ew", ew[None, :], "none")
    fixed_stats("panic_restore3", dd_store[0.005]["panic_R3"][None, :], "0.500%")
    fixed_stats("panic_rm6", st5["leg_rm"]["panic"][0][None, :], "0.500%")
    fixed_stats("panic_base", st5["leg_base"]["panic"][0][None, :], "0.500%")
    fixed_stats("epscold_rm5", st5["leg_rm"]["epscold"], "0.500%")
    fixed_stats("epscold_base", st5["leg_base"]["epscold"], "0.500%")
    # subperiod split of fixed window (0.5%): via EW own peak and year-end
    cuts = ["2022-04-06", "2022-12-30", "2023-03-01", "2023-12-29", "2024-02-05", "2024-02-07"]
    series5 = {"ew": ew[None, :],
               "combo_restore3": dd_store[0.005]["variants"]["restore3"][0],
               "combo_rm_both": dd_store[0.005]["variants"]["rm_both"][0],
               "combo_base": dd_store[0.005]["variants"]["base"][0],
               "panic_restore3": dd_store[0.005]["panic_R3"][None, :],
               "epscold_rm5": st5["leg_rm"]["epscold"]}
    for sname, eqs in series5.items():
        eqs = np.atleast_2d(np.asarray(eqs, float)); parts = []
        for d0, d1 in zip(cuts[:-1], cuts[1:]):
            f = eqs[:, date_idx[d1]] / eqs[:, date_idx[d0]]
            parts.append(f"{d0}..{d1}:fac_med={med(f):.4f},log_med={med(np.log(f)):.4f}")
        print(f"SUB1180 cost=0.500% series={sname} " + " ".join(parts))
    # Feb-2024 path: EW vs combo restore3 median, indexed to 2024-01-02=1 within print
    k_jan = date_idx["2024-01-02"]
    for dstr in ("2024-01-02", "2024-01-29", "2024-01-31", "2024-02-01", "2024-02-02",
                 "2024-02-05", "2024-02-06", "2024-02-07", "2024-02-08", "2024-02-19", "2024-02-29"):
        k = date_idx[dstr]
        print(f"FEB1180 date={dstr} ew={ew[k]:.4f} ew_fac_from_20240102={ew[k]/ew[k_jan]:.4f} "
              f"ew_daily_ret={ew[k]/ew[k-1]-1:.4f} nDN={int(p.nDN[a+k])} "
              f"combo_restore3_med={med(combo_R35[:, k]):.4f} "
              f"combo_restore3_fac_from_20240102_med={med(combo_R35[:, k]/combo_R35[:, k_jan]):.4f} "
              f"combo_rmboth_med={med(combo_rm5[:, k]):.4f} combo_base_med={med(st5['combo']['base'][:, k]):.4f}")
    # ================= 1185 2022 segment monthly vs EW (descriptive) =================
    # Segment = 1180 SUB1180 first cut. Month cuts: start 2022-04-06, then
    # last trading day of each calendar month 2022-04..2022-12.
    k_s0 = date_idx["2022-04-06"]; k_s1 = date_idx["2022-12-30"]
    month_ends = []
    for mm in range(4, 13):
        cand = [k for k, d in enumerate(dates) if d[:7] == f"2022-{mm:02d}"]
        month_ends.append(cand[-1])
    assert dates[month_ends[-1]] == "2022-12-30", dates[month_ends[-1]]
    cuts1185 = [k_s0] + month_ends
    # restore3 == rm_both and panic_R3 == panic_rm6 through segment end
    # (restored trades enter 2024); verify, do not assume.
    d_combo_2022 = float(np.max(np.abs(
        dd_store[0.005]["variants"]["restore3"][0][:, :k_s1+1]
        - dd_store[0.005]["variants"]["rm_both"][0][:, :k_s1+1])))
    d_panic_2022 = float(np.max(np.abs(
        dd_store[0.005]["panic_R3"][:k_s1+1] - st5["leg_rm"]["panic"][0][:k_s1+1])))
    print(f"IDENT1185 max_abs_restore3_minus_rmboth_to_20221230={d_combo_2022:.3e} "
          f"max_abs_panicR3_minus_panicrm6_to_20221230={d_panic_2022:.3e}")
    assert d_combo_2022 < 1e-12 and d_panic_2022 < 1e-12
    series1185 = {
        "ew": ew[None, :],
        "combo_restore3": dd_store[0.005]["variants"]["restore3"][0],
        "combo_base": dd_store[0.005]["variants"]["base"][0],
        "epscold_rm5": st5["leg_rm"]["epscold"],
        "epscold_base": st5["leg_base"]["epscold"],
        "panic_restore3": dd_store[0.005]["panic_R3"][None, :],
        "panic_base": st5["leg_base"]["panic"][0][None, :],
    }
    def seg_stats1185(name, eqs, i0, i1, cost_label):
        eqs = np.atleast_2d(np.asarray(eqs, float))
        facs = eqs[:, i1] / eqs[:, i0]; logs = np.log(facs)
        ew_log = math.log(float(ew[i1] / ew[i0]))
        print(f"SEG1185 cost={cost_label} series={name} window={dates[i0]}..{dates[i1]} "
              f"td={i1-i0} n={len(eqs)} fac_med={med(facs):.4f} fac_p10={pct(facs,10):.4f} "
              f"fac_p90={pct(facs,90):.4f} log_med={med(logs):.4f} ew_log={ew_log:.4f} "
              f"log_minus_ew_med={med(logs - ew_log):.4f} "
              f"log_minus_ew_p10={pct(logs - ew_log,10):.4f} "
              f"log_minus_ew_p90={pct(logs - ew_log,90):.4f} "
              f"seeds_log_below_ew={int((logs < ew_log).sum())}/{len(eqs)}")
        return facs, logs
    # segment aggregate (assert vs SUB1180 anchors) + context windows
    seg_fac = {}
    for nm, eqs in series1185.items():
        seg_fac[nm] = seg_stats1185(nm, eqs, k_s0, k_s1,
                                    "none" if nm == "ew" else "0.500%")
    assert abs(med(seg_fac["combo_restore3"][0]) - 0.9138) < 5e-5
    assert abs(med(seg_fac["ew"][0]) - 1.0046) < 5e-5
    assert abs(med(seg_fac["epscold_rm5"][0]) - 0.9042) < 5e-5
    assert abs(med(seg_fac["panic_restore3"][0]) - 0.9183) < 5e-5
    print("ASSERT1185 segment fac_med combo_restore3=0.9138 ew=1.0046 "
          "epscold_rm5=0.9042 panic_restore3=0.9183 match SUB1180 (4dp); "
          "restore3=rm_both and panic_R3=panic_rm6 through 2022-12-30 (<1e-12)")
    for cost_ in eng.COSTS:
        if cost_ == 0.005:
            continue
        seg_stats1185("combo_restore3", dd_store[cost_]["variants"]["restore3"][0],
                      k_s0, k_s1, f"{cost_:.3%}")
        seg_stats1185("combo_base", dd_store[cost_]["variants"]["base"][0],
                      k_s0, k_s1, f"{cost_:.3%}")
    k_pre = date_idx["2021-12-31"]
    for nm in ("ew", "combo_restore3", "combo_base", "epscold_rm5",
               "epscold_base", "panic_restore3", "panic_base"):
        seg_stats1185(nm + "_pre2022seg", series1185[nm], k_pre, k_s0,
                      "none" if nm == "ew" else "0.500%")
        seg_stats1185(nm + "_cal2022", series1185[nm], k_pre, k_s1,
                      "none" if nm == "ew" else "0.500%")
    # monthly table
    eps_rm5 = st5["leg_rm"]["epscold"]; panic_R3_5 = dd_store[0.005]["panic_R3"]
    mon_rows = []
    for ci in range(len(cuts1185) - 1):
        i0, i1 = cuts1185[ci], cuts1185[ci + 1]
        ew_fac = float(ew[i1] / ew[i0]); ew_log = math.log(ew_fac)
        out = {}
        for nm, eqs in series1185.items():
            eqs2 = np.atleast_2d(np.asarray(eqs, float))
            facs = eqs2[:, i1] / eqs2[:, i0]; logs = np.log(facs)
            out[nm] = (med(facs), med(logs), med(logs - ew_log),
                       pct(logs - ew_log, 10), pct(logs - ew_log, 90),
                       int((logs < ew_log).sum()), len(eqs2))
        # exact leg attribution of combo_restore3 log, per seed then median
        att = []
        for sd_ in range(30):
            W_, cf_, _t = st5["wcf"][sd_]
            att.append(attrib(eps_rm5[sd_], panic_R3_5, W_, cf_, i0, i1))
        att = np.asarray(att, float)
        assert np.max(np.abs(att[:, 3] - np.log(
            series1185["combo_restore3"][:, i1]
            / series1185["combo_restore3"][:, i0]))) < 1e-9
        # cumulative excess log from segment start to this month-end
        cum_logs = np.log(series1185["combo_restore3"][:, i1]
                          / series1185["combo_restore3"][:, k_s0])
        cum_ew_log = math.log(float(ew[i1] / ew[k_s0]))
        cum_excess_med = med(cum_logs - cum_ew_log)
        ndn = p.nDN[a+i0+1:a+i1+1]
        mon_rows.append(dict(label=dates[i1][:7], i0=i0, i1=i1, out=out,
                             att_med=[med(att[:, j]) for j in range(4)],
                             cum_excess_med=cum_excess_med))
        def fmt(nm):
            f, lg, dl, d10, d90, nb, n = out[nm]
            return (f"{nm}_fac_med={f:.4f} {nm}_log_med={lg:.4f} "
                    f"{nm}_logminusEW_med={dl:.4f} {nm}_logminusEW_p10={d10:.4f} "
                    f"{nm}_logminusEW_p90={d90:.4f} {nm}_seeds_belowEW={nb}/{n}")
        print(f"MON1185 month={dates[i1][:7]} window={dates[i0]}..{dates[i1]} td={i1-i0} "
              f"ew_fac={ew_fac:.4f} ew_log={ew_log:.4f} "
              + " ".join(fmt(nm) for nm in ("combo_restore3", "combo_base",
                                            "epscold_rm5", "epscold_base",
                                            "panic_restore3", "panic_base"))
              + f" attrib_med eps={med(att[:,0]):.4f} panic={med(att[:,1]):.4f} "
                f"cf={med(att[:,2]):.4f} total={med(att[:,3]):.4f} "
                f"cum_excess_log_med={cum_excess_med:.4f} "
                f"panic_days_nDNge50={int((ndn >= 50).sum())} max_nDN={int(ndn.max())}")
    # monthly summary: counts / extremes / sign split of median log-diff
    dls = [r["out"]["combo_restore3"][2] for r in mon_rows]
    labels = [r["label"] for r in mon_rows]
    wi = int(np.argmin(dls)); bi = int(np.argmax(dls))
    tot_excess_med = med(np.log(series1185["combo_restore3"][:, k_s1]
                                / series1185["combo_restore3"][:, k_s0])
                         - math.log(float(ew[k_s1] / ew[k_s0])))
    print(f"SUM1185 months={len(mon_rows)} combo_logminusEW_med_by_month="
          + "/".join(f"{l}:{v:.4f}" for l, v in zip(labels, dls))
          + f" months_below_ew_med={sum(1 for v in dls if v < 0)}/{len(dls)} "
            f"worst_month={labels[wi]} worst_logminusEW_med={dls[wi]:.4f} "
            f"best_month={labels[bi]} best_logminusEW_med={dls[bi]:.4f} "
            f"sum_neg_month_meds={sum(v for v in dls if v < 0):.4f} "
            f"sum_pos_month_meds={sum(v for v in dls if v > 0):.4f} "
            f"sum_month_meds={sum(dls):.4f} segment_excess_log_med={tot_excess_med:.4f} "
            f"worst_share_of_segment_excess={dls[wi]/tot_excess_med:.4f} "
            f"note=month medians not exactly additive")
    for nm in ("epscold_rm5", "panic_restore3", "combo_base",
               "epscold_base", "panic_base"):
        v = [r["out"][nm][2] for r in mon_rows]
        print(f"SUMLEG1185 series={nm} logminusEW_med_by_month="
              + "/".join(f"{l}:{x:.4f}" for l, x in zip(labels, v))
              + f" months_below_ew_med={sum(1 for x in v if x < 0)}/{len(v)} "
                f"sum_month_meds={sum(v):.4f}")
    att_seg = []
    for sd_ in range(30):
        W_, cf_, _t = st5["wcf"][sd_]
        att_seg.append(attrib(eps_rm5[sd_], panic_R3_5, W_, cf_, k_s0, k_s1))
    att_seg = np.asarray(att_seg, float)
    print(f"ATTSEG1185 combo_restore3 segment attrib_med eps={med(att_seg[:,0]):.4f} "
          f"panic={med(att_seg[:,1]):.4f} cf={med(att_seg[:,2]):.4f} "
          f"total={med(att_seg[:,3]):.4f} ew_log={math.log(float(ew[k_s1]/ew[k_s0])):.4f} "
          f"share_eps_of_total_med={med(att_seg[:,0]/att_seg[:,3]):.4f} "
          f"share_panic_of_total_med={med(att_seg[:,1]/att_seg[:,3]):.4f}")
    # segment daily corr/beta vs EW
    x1185 = ew_r[k_s0:k_s1]
    for nm, eqs in series1185.items():
        if nm == "ew":
            continue
        eqs2 = np.atleast_2d(np.asarray(eqs, float))
        corrs, betas = [], []
        for e in eqs2:
            y = (e[1:] / e[:-1] - 1)[k_s0:k_s1]
            corrs.append(float(np.corrcoef(x1185, y)[0, 1]))
            betas.append(float(np.cov(x1185, y, ddof=1)[0, 1] / np.var(x1185, ddof=1)))
        print(f"CORR1185 series={nm} window=2022-04-06..2022-12-30 td={k_s1-k_s0} "
              f"corr_daily_ew_med={med(corrs):.4f} corr_p10={pct(corrs,10):.4f} "
              f"corr_p90={pct(corrs,90):.4f} beta_daily_ew_med={med(betas):.4f} "
              f"beta_p10={pct(betas,10):.4f} beta_p90={pct(betas,90):.4f}")

    # ================= 1190 May-Jul 2022 lag: leg split (descriptive) =================
    # Windows reuse 1185 month cuts: May 04-29->05-31, Jun 05-31->06-30,
    # Jul 06-30->07-29, combined 04-29->07-29. Primary decomposition is exact
    # per seed: combo excess log = (attrib_eps - 0.5*ew_log)
    #   + (attrib_panic - 0.5*ew_log) + attrib_cf   (sleeve 1/2 each).
    # Cross-check: standalone leg excess log (leg log - ew_log), half-weighted.
    def leg_split1190(label, i0, i1):
        ew_log = math.log(float(ew[i1] / ew[i0]))
        att = []
        for sd_ in range(30):
            W_, cf_, _t = st5["wcf"][sd_]
            att.append(attrib(eps_rm5[sd_], panic_R3_5, W_, cf_, i0, i1))
        att = np.asarray(att, float)
        combo_log = np.log(series1185["combo_restore3"][:, i1]
                           / series1185["combo_restore3"][:, i0])
        excess = combo_log - ew_log
        c_eps = att[:, 0] - 0.5 * ew_log
        c_pan = att[:, 1] - 0.5 * ew_log
        c_cf = att[:, 2]
        assert np.max(np.abs(c_eps + c_pan + c_cf - excess)) < 1e-9, label
        sh_eps = c_eps / excess; sh_pan = c_pan / excess; sh_cf = c_cf / excess
        eps_exc = np.log(eps_rm5[:, i1] / eps_rm5[:, i0]) - ew_log
        pan_exc = math.log(float(panic_R3_5[i1] / panic_R3_5[i0])) - ew_log
        eps_base_exc = np.log(st5["leg_base"]["epscold"][:, i1]
                              / st5["leg_base"]["epscold"][:, i0]) - ew_log
        pan_base_exc = math.log(float(st5["leg_base"]["panic"][0][i1]
                                      / st5["leg_base"]["panic"][0][i0])) - ew_log
        sh_eps_sa = eps_exc / (eps_exc + pan_exc)
        w_eps0 = [st5["wcf"][sd_][0][min(i0, len(st5["wcf"][sd_][0]) - 1), 0]
                  for sd_ in range(30)]
        print(f"LEG1190 window={label} {dates[i0]}..{dates[i1]} td={i1-i0} "
              f"ew_fac={math.exp(ew_log):.4f} ew_log={ew_log:.4f} "
              f"combo_fac_med={med(np.exp(combo_log)):.4f} combo_log_med={med(combo_log):.4f} "
              f"excess_med={med(excess):.4f} excess_p10={pct(excess,10):.4f} excess_p90={pct(excess,90):.4f} "
              f"seeds_excess_neg={int((excess < 0).sum())}/30 "
              f"attrib_med eps={med(att[:,0]):.4f} panic={med(att[:,1]):.4f} cf={med(att[:,2]):.4f} "
              f"contrib_med eps={med(c_eps):.4f} panic={med(c_pan):.4f} cf={med(c_cf):.4f} "
              f"contrib_eps_p10={pct(c_eps,10):.4f} contrib_eps_p90={pct(c_eps,90):.4f} "
              f"share_med eps={med(sh_eps):.4f} panic={med(sh_pan):.4f} cf={med(sh_cf):.4f} "
              f"share_eps_p10={pct(sh_eps,10):.4f} share_eps_p90={pct(sh_eps,90):.4f} "
              f"share_panic_p10={pct(sh_pan,10):.4f} share_panic_p90={pct(sh_pan,90):.4f} "
              f"seeds_eps_share_gt_panic={int((sh_eps > sh_pan).sum())}/30 "
              f"seeds_both_contrib_neg={int(((c_eps < 0) & (c_pan < 0)).sum())}/30 "
              f"w_eps_start_med={med(w_eps0):.4f}")
        print(f"LEGSA1190 window={label} epscold_rm5_exc_med={med(eps_exc):.4f} "
              f"epscold_rm5_exc_p10={pct(eps_exc,10):.4f} epscold_rm5_exc_p90={pct(eps_exc,90):.4f} "
              f"seeds_eps_exc_neg={int((eps_exc < 0).sum())}/30 "
              f"panic_restore3_exc={pan_exc:.4f} "
              f"half_eps_exc_med={0.5*med(eps_exc):.4f} half_panic_exc={0.5*pan_exc:.4f} "
              f"half_sum_med={0.5*med(eps_exc)+0.5*pan_exc:.4f} "
              f"standalone_share_eps_med={med(sh_eps_sa):.4f} "
              f"standalone_share_eps_p10={pct(sh_eps_sa,10):.4f} "
              f"standalone_share_eps_p90={pct(sh_eps_sa,90):.4f} "
              f"epscold_base_exc_med={med(eps_base_exc):.4f} panic_base_exc={pan_base_exc:.4f}")
        return dict(label=label, excess_med=med(excess), c_eps_med=med(c_eps),
                    c_pan_med=med(c_pan), c_cf_med=med(c_cf),
                    sh_eps_med=med(sh_eps), sh_pan_med=med(sh_pan),
                    eps_exc_med=med(eps_exc), pan_exc=pan_exc)
    cuts1190 = {r["label"]: (r["i0"], r["i1"]) for r in mon_rows}
    rows1190 = [leg_split1190(m, *cuts1190[m]) for m in ("2022-05", "2022-06", "2022-07")]
    comb1190 = leg_split1190("2022-05..07", cuts1190["2022-05"][0], cuts1190["2022-07"][1])
    # anchors vs 1185 MON1185 medians
    for r, exp_exc, exp_eps, exp_pan in zip(
            rows1190, (-0.0554, -0.0593, -0.0565),
            (-0.0608, -0.0545, -0.0615), (-0.0496, -0.0639, -0.0513)):
        assert abs(r["excess_med"] - exp_exc) < 5e-5, r
        assert abs(r["eps_exc_med"] - exp_eps) < 5e-5, r
        assert abs(r["pan_exc"] - exp_pan) < 5e-5, r
    print("ASSERT1190 May/Jun/Jul combo excess med -0.0554/-0.0593/-0.0565, epscold_rm5 exc "
          "-0.0608/-0.0545/-0.0615, panic_restore3 exc -0.0496/-0.0639/-0.0513 match MON1185 (4dp); "
          "per-seed contrib decomposition sums to combo excess (<1e-9) every window")
    print(f"SUM1190 sum_month_excess_meds={sum(r['excess_med'] for r in rows1190):.4f} "
          f"combined_excess_med={comb1190['excess_med']:.4f} "
          f"sum_month_contrib_eps_meds={sum(r['c_eps_med'] for r in rows1190):.4f} "
          f"combined_contrib_eps_med={comb1190['c_eps_med']:.4f} "
          f"sum_month_contrib_panic_meds={sum(r['c_pan_med'] for r in rows1190):.4f} "
          f"combined_contrib_panic_med={comb1190['c_pan_med']:.4f} "
          f"month_share_of_combined_excess_med="
          + "/".join(f"{r['label']}:{r['excess_med']/comb1190['excess_med']:.4f}" for r in rows1190)
          + f" eps_share_of_combined_med={comb1190['sh_eps_med']:.4f} "
            f"panic_share_of_combined_med={comb1190['sh_pan_med']:.4f} "
            f"note=month medians not exactly additive vs combined median")
    # ================= 1195 Sep 2022 recovery: leg split vs May-Jul drag =================
    # Same exact per-seed decomposition as 1190 (leg_split1190), Sep window
    # 2022-08-31->2022-09-30 from 1185 month cuts; contrast vs 1190 combined.
    sep1195 = leg_split1190("2022-09", *cuts1190["2022-09"])
    assert abs(sep1195["excess_med"] - 0.0784) < 5e-5, sep1195
    assert abs(sep1195["eps_exc_med"] - 0.1122) < 5e-5, sep1195
    assert abs(sep1195["pan_exc"] - 0.0444) < 5e-5, sep1195
    print("ASSERT1195 Sep combo excess med +0.0784, epscold_rm5 exc +0.1122, "
          "panic_restore3 exc +0.0444 match MON1185 (4dp); per-seed contrib "
          "decomposition sums to combo excess (<1e-9)")
    # seed sign counts for Sep (recompute contributions, same formulas)
    _i0, _i1 = cuts1190["2022-09"]
    _ew_log = math.log(float(ew[_i1] / ew[_i0]))
    _att = np.asarray([attrib(eps_rm5[sd_], panic_R3_5, *st5["wcf"][sd_][:2], _i0, _i1)
                       for sd_ in range(30)], float)
    _c_eps = _att[:, 0] - 0.5 * _ew_log; _c_pan = _att[:, 1] - 0.5 * _ew_log
    _exc = np.log(series1185["combo_restore3"][:, _i1]
                  / series1185["combo_restore3"][:, _i0]) - _ew_log
    _cum = {r["label"]: r["cum_excess_med"] for r in mon_rows}
    print(f"SUM1195 sep_excess_med={sep1195['excess_med']:.4f} "
          f"sep_contrib_eps_med={sep1195['c_eps_med']:.4f} sep_contrib_panic_med={sep1195['c_pan_med']:.4f} "
          f"sep_contrib_cf_med={sep1195['c_cf_med']:.4f} "
          f"sep_share_eps_med={sep1195['sh_eps_med']:.4f} sep_share_panic_med={sep1195['sh_pan_med']:.4f} "
          f"seeds_sep_excess_pos={int((_exc > 0).sum())}/30 "
          f"seeds_sep_both_contrib_pos={int(((_c_eps > 0) & (_c_pan > 0)).sum())}/30 "
          f"seeds_sep_eps_contrib_pos={int((_c_eps > 0).sum())}/30 "
          f"seeds_sep_panic_contrib_pos={int((_c_pan > 0).sum())}/30 "
          f"mayjul_combined_excess_med={comb1190['excess_med']:.4f} "
          f"mayjul_contrib_eps_med={comb1190['c_eps_med']:.4f} mayjul_contrib_panic_med={comb1190['c_pan_med']:.4f} "
          f"mayjul_share_eps_med={comb1190['sh_eps_med']:.4f} mayjul_share_panic_med={comb1190['sh_pan_med']:.4f} "
          f"sep_recovery_ratio_vs_mayjul_drag={sep1195['excess_med']/abs(comb1190['excess_med']):.4f} "
          f"sep_eps_recovery_ratio_vs_mayjul_eps_drag={sep1195['c_eps_med']/abs(comb1190['c_eps_med']):.4f} "
          f"sep_panic_recovery_ratio_vs_mayjul_panic_drag={sep1195['c_pan_med']/abs(comb1190['c_pan_med']):.4f} "
          f"share_eps_sep_minus_mayjul={sep1195['sh_eps_med']-comb1190['sh_eps_med']:.4f} "
          f"cum_excess_med_2022-08={_cum['2022-08']:.4f} cum_excess_med_2022-09={_cum['2022-09']:.4f} "
          f"note=ratios of medians, month medians not exactly additive")
    print("NOTE1195 descriptive only: Sep shares are shares of a positive excess "
          "(recovery), May-Jul shares shares of a negative excess (drag); half-EW "
          "allocation sleeve 1/2, standalone leg excess cross-check only; EW no cost, "
          "legs 1049 accounting (restore3=rm_both in 2022), panic deterministic, "
          "epscold 30 seeds; no rule/filter change.")
    print("TRIALS1195 trials=1 descriptive leg split of 1185 Sep 2022 recovery, "
          "0 new parameters, 0 search, no rule/filter change")

    # ================= 1220 Oct-Dec 2022 Q4: leg split vs Sep recovery + cum gap =================
    rows1220 = [leg_split1190(m, *cuts1190[m]) for m in ("2022-10", "2022-11", "2022-12")]
    q4_1220 = leg_split1190("2022-10..12", cuts1190["2022-10"][0], cuts1190["2022-12"][1])
    for r, exp_exc, exp_eps, exp_pan in zip(
            rows1220, (-0.0275, -0.0303, 0.0190),
            (-0.0409, -0.0754, 0.0036), (-0.0140, 0.0135, 0.0345)):
        assert abs(r["excess_med"] - exp_exc) < 5e-5, r
        assert abs(r["eps_exc_med"] - exp_eps) < 5e-5, r
        assert abs(r["pan_exc"] - exp_pan) < 5e-5, r
    print("ASSERT1220 Oct/Nov/Dec combo excess med -0.0275/-0.0303/+0.0190, epscold_rm5 exc "
          "-0.0409/-0.0754/+0.0036, panic_restore3 exc -0.0140/+0.0135/+0.0345 match MON1185 (4dp); "
          "per-seed contrib decomposition sums to combo excess (<1e-9) every window")
    # cumulative gap composition: 2022-04-06 -> Sep-end vs -> Dec-end
    cum_sep1220 = leg_split1190("cum_2022-04-06..09-30", cuts1190["2022-04"][0], cuts1190["2022-09"][1])
    cum_dec1220 = leg_split1190("cum_2022-04-06..12-30", cuts1190["2022-04"][0], cuts1190["2022-12"][1])
    assert abs(cum_sep1220["excess_med"] - (-0.0545)) < 5e-5, cum_sep1220
    assert abs(cum_dec1220["excess_med"] - (-0.0947)) < 5e-5, cum_dec1220
    print("ASSERT1220 cum excess med to Sep-end -0.0545, to Dec-end -0.0947 match MON1185 cum (4dp)")
    # seed sign counts Q4 combined
    _i0, _i1 = cuts1190["2022-10"][0], cuts1190["2022-12"][1]
    _ew_log = math.log(float(ew[_i1] / ew[_i0]))
    _att = np.asarray([attrib(eps_rm5[sd_], panic_R3_5, *st5["wcf"][sd_][:2], _i0, _i1)
                       for sd_ in range(30)], float)
    _c_eps = _att[:, 0] - 0.5 * _ew_log; _c_pan = _att[:, 1] - 0.5 * _ew_log
    _exc = np.log(series1185["combo_restore3"][:, _i1]
                  / series1185["combo_restore3"][:, _i0]) - _ew_log
    _cum = {r["label"]: r["cum_excess_med"] for r in mon_rows}
    print(f"SUM1220 q4_excess_med={q4_1220['excess_med']:.4f} "
          f"q4_contrib_eps_med={q4_1220['c_eps_med']:.4f} q4_contrib_panic_med={q4_1220['c_pan_med']:.4f} "
          f"q4_contrib_cf_med={q4_1220['c_cf_med']:.4f} "
          f"q4_share_eps_med={q4_1220['sh_eps_med']:.4f} q4_share_panic_med={q4_1220['sh_pan_med']:.4f} "
          f"sum_month_excess_meds={sum(r['excess_med'] for r in rows1220):.4f} "
          f"seeds_q4_excess_neg={int((_exc < 0).sum())}/30 "
          f"seeds_q4_eps_contrib_neg={int((_c_eps < 0).sum())}/30 "
          f"seeds_q4_panic_contrib_pos={int((_c_pan > 0).sum())}/30 "
          f"seeds_q4_both_contrib_neg={int(((_c_eps < 0) & (_c_pan < 0)).sum())}/30 "
          f"sep_excess_med={sep1195['excess_med']:.4f} sep_contrib_eps_med={sep1195['c_eps_med']:.4f} "
          f"sep_contrib_panic_med={sep1195['c_pan_med']:.4f} "
          f"q4_giveback_ratio_vs_sep_recovery={abs(q4_1220['excess_med'])/sep1195['excess_med']:.4f} "
          f"q4_eps_giveback_vs_sep_eps={abs(q4_1220['c_eps_med'])/sep1195['c_eps_med']:.4f} "
          f"q4_panic_vs_sep_panic_signed={q4_1220['c_pan_med']/sep1195['c_pan_med']:.4f} "
          f"cum_excess_med_2022-09={_cum['2022-09']:.4f} cum_excess_med_2022-10={_cum['2022-10']:.4f} "
          f"cum_excess_med_2022-11={_cum['2022-11']:.4f} cum_excess_med_2022-12={_cum['2022-12']:.4f} "
          f"cum_gap_widening_q4_med={_cum['2022-12']-_cum['2022-09']:.4f} "
          f"cum_to_sep_contrib_eps_med={cum_sep1220['c_eps_med']:.4f} cum_to_sep_contrib_panic_med={cum_sep1220['c_pan_med']:.4f} "
          f"cum_to_dec_contrib_eps_med={cum_dec1220['c_eps_med']:.4f} cum_to_dec_contrib_panic_med={cum_dec1220['c_pan_med']:.4f} "
          f"cum_to_dec_share_eps_med={cum_dec1220['sh_eps_med']:.4f} cum_to_dec_share_panic_med={cum_dec1220['sh_pan_med']:.4f} "
          f"note=ratios of medians, month medians not exactly additive, signed shares when legs opposite signs")
    print("NOTE1220 descriptive only: Q4 shares are signed shares of a negative excess; "
          "when legs have opposite-sign contributions shares can exceed 1 or be negative "
          "and contributions are the primary quantity; half-EW allocation sleeve 1/2, "
          "standalone leg excess cross-check only; EW no cost, legs 1049 accounting "
          "(restore3=rm_both in 2022), panic deterministic, epscold 30 seeds; no rule/filter change.")
    print("TRIALS1220 trials=1 descriptive leg split of 1185 Oct-Dec 2022 Q4 vs 1195 Sep recovery, "
          "0 new parameters, 0 search, no rule/filter change")

    print("NOTE1190 descriptive only: half-EW allocation follows sleeve 1/2 (w_eps_start_med "
          "printed per window, monthly rebalance drift inside); standalone leg excess is a "
          "cross-check, not the combo decomposition (weights drift, log nonlinearity); "
          "EW no cost, legs 1049 accounting removal/restore (restore3=rm_both in 2022), "
          "panic deterministic 1 run, epscold 30 seeds; shares of a negative excess, "
          "both legs negative in these windows; no rule/filter change.")
    print("TRIALS1190 trials=1 descriptive leg split of 1185 May-Jul 2022 lag, "
          "0 new parameters, 0 search, no rule/filter change")
    print("NOTE1185 descriptive only: segment endpoints inherited from 1180 SUB "
          "cut (1175 restore3 modal peak 2022-04-06 to 2022 year-end), month cuts "
          "are calendar month-end trading days (Apr partial); EW no cost/slippage, "
          "daily-rebalanced mean-return construction, combo/legs 1049 accounting "
          "removal/restore with baseline-fixed weights (restore3=rm_both in 2022); "
          "log-minus-EW is descriptive excess, not causal; month medians across "
          "30 epscold seeds not exactly additive; panic leg deterministic 1 run.")
    print("TRIALS1185 trials=1 descriptive monthly split of 1180 2022 segment, "
          "0 new parameters, 0 search, no rule/filter change")

    print("NOTE1180 descriptive only: fixed window endpoints are 1175 restore3 modal ex-post peak/trough "
          "(2022-04-06 in 21/30 seeds, 2024-02-07 in 30/30), not EW extrema (EW own peak 2023-03-01, "
          "trough 2024-02-05) and not tradable signals; EW has no cost/slippage and daily-rebalanced "
          "mean-return construction (constituents vary, bad |R|>0.25 zeroed in Rc), combo curves are "
          "1049 accounting-removal/restore with baseline-fixed weights; log ratio to EW is a descriptive "
          "share proxy, not a causal/systemic decomposition; corr/beta are in-sample daily, fixed window.")
    print("TRIALS1180 trials=1 descriptive EW fixed-window contrast of 1175 trough, 0 new parameters, "
          "0 search, no rule/filter change")

    print("TRIALS1170 trials=1 descriptive restore3 yearly expansion of 1162/1147, 0 new parameters, 0 search, no rule/filter change; "
          "inherits 1153/1147/1137/1132 selection, historical ~15000 param-set selection bias not removed")
    print("TRIALS1175 trials=1 descriptive drawdown composition of 1170 restore3, 0 new parameters, 0 search, no rule/filter change")
    print("DONE1220")

if __name__ == "__main__":
    main()
