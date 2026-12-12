#!/usr/bin/env python3
"""1202 cold-eps delist final-crash stress. eps-cold leg only (1132 frozen
maskA & PIT epsTTM>0, engine run_cold unchanged, 8 slots hold10 lag1 close,
gate t-1). Panel 942 ext to 2026-12-11. Window 2021-01-04..2026-12-11.
Anchor asserted: epscold terminal median 2.3912/1.9868/1.3652 @0.25/0.5/1%.

Panel/engine delist handling (read from helper981 Panel + run_cold):
no delist flag in either npz (keys O/C/H/L/V/days/syms + isST/amt/days/syms);
Cf forward-fills last close forever, R=0 after disappearance, P flat;
|R|>25% days zeroed in Rc/P (bad); exit requires traded & not sealed
limit-down, else delayed until traded again or window end (t==b forced
only if exd<=b; open-at-end positions MTM at frozen Cf, no exit cost).
So a stock disappearing mid-hold would freeze at last traded price and
the final delist crash would be missing from the curve.

Delist proxy (panel has no flag, UNVERIFIED): last_traded = last day with
finite C & V>0; disappeared60 = last_traded < b-60 (never trades again
in final 60 panel days). Disappearance may be delisting, merger,
long suspension or data gap -- not distinguished, unverified.
Strict held-delist trade: closed trade with last_traded <= exit day
(entry requires traded, so last_traded>=entry), or open-at-end position
with last_traded < b. Stress: penalized slot factor
(1+r-cost)*(1-pen), pen in {0.30,0.50} (task-given, not searched),
MTM path unchanged until exit, penalty step at exit; open position
penalty at terminal day. Slot replay = 1153/1049 rebuild, baseline
asserted identical to engine eq (<1e-9) every seed/cost.
Extreme bound (labelled absurd, not economic): penalize EVERY closed
trade whose stock ever disappears60, even if exit was years before
disappearance. Trials=1, descriptive stress only, 0 new parameters,
no filter/rule change. Paper only, no orders. Offline.
Requires pyarrow (PYTHONPATH=/tmp/pylibs auto-added if present)."""
import os, sys, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
if os.path.isdir('/tmp/pylibs'):
    sys.path.insert(0, '/tmp/pylibs')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def med(v): return float(np.median(np.asarray(v, float)))
def pct(v, q): return float(np.percentile(np.asarray(v, float), q))

def run_slot_open(p, a, b, cost, seed):
    """1153 run_slot_open cold branch verbatim (current p.maskA)."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1
                cap[j] *= (1+r-cost)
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
            if hold[j] >= 0:
                v[j] = cap[j] * p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    open_pos = [(ent[j], b+1, hold[j], 0.0, float(entcap[j]))
                for j in range(K) if hold[j] >= 0]
    return eq, trades, open_pos

def rebuild(p, trs, pen_map, cost, a, b):
    """1153 rebuild_slot_leg cold branch; pen_map trade_idx->penalty.
    Closed: cap *= (1+r-cost)*(1-pen) at exit. Open (x=b+1): MTM path
    unchanged, terminal day value *= (1-pen)."""
    K = 8
    slots = [[] for _ in range(K)]; slot_cap = [1.0/K]*K; slot_free = [a]*K
    order = sorted(range(len(trs)), key=lambda j: (trs[j][0], trs[j][1], trs[j][2]))
    for j in order:
        en, x, i, r, entcap = trs[j]
        cands = [s for s in range(K)
                 if slot_free[s] <= en and abs(slot_cap[s] - entcap) < 1e-9]
        assert cands, (j, trs[j], slot_cap, slot_free)
        s = cands[0]; slots[s].append(j)
        slot_cap[s] = entcap * (1 + r - cost) if x <= b else entcap
        slot_free[s] = x
    eq = np.zeros(b-a+1)
    for s in range(K):
        cap = 1.0/K
        js = sorted(slots[s], key=lambda j: trs[j][0]); ptr = 0
        for t in range(a, b+1):
            if ptr < len(js) and trs[js[ptr]][1] == t and trs[js[ptr]][0] < t:
                j = js[ptr]
                cap *= (1 + trs[j][3] - cost) * (1 - pen_map.get(j, 0.0)); ptr += 1
            if ptr < len(js) and trs[js[ptr]][0] <= t < trs[js[ptr]][1]:
                j = js[ptr]; en, x, i, r, entcap = trs[j]
                val = cap * p.P[t, i] / p.P[en, i]
                if x == b+1 and t == b:
                    val *= (1 - pen_map.get(j, 0.0))
            elif ptr < len(js) and trs[js[ptr]][0] == trs[js[ptr]][1] == t:
                j = js[ptr]
                cap *= (1 + trs[j][3] - cost) * (1 - pen_map.get(j, 0.0)); ptr += 1
                val = cap
            else:
                val = cap
            eq[t-a] += val
    return eq

def paired_weekly_t(eqs_a, eqs_b, dates):
    ts = []
    for k in range(len(eqs_a)):
        lw = eng.weekly_log(eqs_a[k], dates); rw = eng.weekly_log(eqs_b[k], dates)
        df = pd.concat([lw, rw], axis=1, join='inner').dropna()
        d = (df.iloc[:, 0] - df.iloc[:, 1]).values
        ts.append(d.mean()/(d.std(ddof=1)/np.sqrt(len(d))) if d.std(ddof=1) > 0 else np.nan)
    return med(ts), pct(ts, 10), pct(ts, 90), len(d)

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    fin_path = os.path.expanduser('~/workspace/ashare-data/research/data/cache_fin_bs.parquet')
    for f in p.files + [fin_path]:
        print(f"MANIFEST1202 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1202 {dates[0]}..{dates[-1]} ndays={b-a+1} panel={p.days[0]}..{p.days[-1]} "
          f"T={p.T} N={p.N} main={int(p.main.sum())} placeholder_2026-12-09..11_isST_False_unverified")
    print("CONV1202 epscold=1132 maskA&PIT_epsTTM>0 8slot hold10 lag1; no delist flag in panel "
          "(npz keys OHLCV+isST/amt only); Cf ffill frozen after disappearance, R=0, P flat, "
          "|R|>25% zeroed; exit delayed until traded&not-sealed-limit-down or window end; "
          "proxy disappeared60=last_traded<b-60 (delist/merger/suspension/data-gap undistinguished, "
          "UNVERIFIED); strict held-delist=closed last_traded<=exit or open last_traded<b; "
          "penalty slot factor (1+r-cost)*(1-pen) pen=0.30/0.50 task-given; extreme bound=penalize "
          "every trade in ever-disappeared60 stock regardless of exit timing (absurd bound); trials=1")

    # ---- disappearance funnel ----
    last = np.full(p.N, -1); lastC = np.full(p.N, -1)
    for i in range(p.N):
        idx = np.where(p.traded[:, i])[0]
        if len(idx): last[i] = idx[-1]
        idx = np.where(np.isfinite(p.C[:, i]))[0]
        if len(idx): lastC[i] = idx[-1]
    dis60 = last < b-60
    print(f"FUNNEL1202 panel_N={p.N} never_traded={int((last<0).sum())} "
          f"last_traded_le_b-5={int((last<=b-5).sum())} disappeared60={int(dis60.sum())} "
          f"disappeared60_last_in_window={int((dis60&(last>=a)).sum())} "
          f"disappeared60_last_before_window={int((dis60&(last<a)&(last>=0)).sum())} "
          f"last_in_(b-60,b-5]={int(((last>b-60)&(last<=b-5)).sum())} "
          f"suspended_at_end_last_in_(b-5,b)={int(((last>b-5)&(last<b)).sum())} "
          f"traded_on_last_day={int((last==b).sum())}")
    yrs = pd.Series([p.days[x][:4] for x in last[dis60 & (last >= a)]]).value_counts().sort_index()
    print("DISAPPEAR1202 by_last_traded_year " + " ".join(f"{y}={int(n)}" for y, n in yrs.items()))
    di = np.where(dis60 & (last >= a))[0]
    print(f"DISAPPEAR1202 last_price_med={np.median(p.Cf[last[di], di]):.4f} "
          f"last_price_p10={np.percentile(p.Cf[last[di], di],10):.4f} "
          f"last_price_p90={np.percentile(p.Cf[last[di], di],90):.4f} "
          f"isST_at_last={int(p.ISST[last[di], di].sum())}/{len(di)} "
          f"ever_ST={int(p.ISST[:, di].any(0).sum())}/{len(di)} "
          f"finiteC_after_last_traded={int(sum(np.isfinite(p.C[last[i]+1:, i]).any() for i in di))}/{len(di)} "
          f"bad_cells_window={int(p.bad[a:b+1].sum())}")

    # ---- eps PIT mask, verbatim 1153 ----
    fin = pd.read_parquet(fin_path, columns=['code', 'pubDate', 'epsTTM'])
    fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
    fin['pubDate'] = fin['pubDate'].astype(str)
    fin = fin.sort_values(['code', 'pubDate'])
    days_arr = np.array(p.days); eps = np.full((p.T, p.N), np.nan)
    sym_idx = {s: i for i, s in enumerate(p.syms)}; matched = 0
    for code, g in fin.groupby('code'):
        sym = code.replace('.', '')
        if sym not in sym_idx: continue
        matched += 1
        k = np.searchsorted(g['pubDate'].values, days_arr, side='right') - 1
        vals = g['epsTTM'].values.astype(float)
        eps[:, sym_idx[sym]] = np.where(k >= 0, vals[np.maximum(k, 0)], np.nan)
    mask_orig = p.maskA.copy()
    mask_eps = mask_orig & np.isfinite(eps) & (eps > 0)
    print(f"POOL1202 fin_matched={matched}/{fin['code'].nunique()} "
          f"maskA_cells_window={int(mask_orig[a:b+1].sum())} eps_cells_window={int(mask_eps[a:b+1].sum())} "
          f"maskA_cells_on_disappeared60={int(mask_orig[a:b+1][:, dis60].sum())} "
          f"eps_cells_on_disappeared60={int(mask_eps[a:b+1][:, dis60].sum())}")
    p.maskA = mask_eps

    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = eng.weekly_log(ew, dates)
    print(f"EW1202 term={ew[-1]:.4f} mdd={eng.mdd(ew):.4f} nweeks={len(ew_w)}")
    eng.summarize("mainboardEW", ew[None, :], dates, ret_yrs, ew_w)

    exp_anchor = {0.0025: 2.3912, 0.005: 1.9868, 0.01: 1.3652}
    scenarios = ["base", "stress30", "stress50", "bound30", "bound50"]
    store = {}
    for cost in eng.COSTS:
        eqs = {s: [] for s in scenarios}
        cnt = dict(ntr=[], nopen=[], strict=[], strict_open=[], bound=[], delayed=[],
                   exit_at_b=[], lastC_strict=[], bad_in_hold=[], gap_dis=[])
        dis_syms = set()
        for sd in range(30):
            eq, tr = eng.run_cold(p, a, b, cost, sd)
            eq2, tr2, open_pos = run_slot_open(p, a, b, cost, sd)
            assert np.max(np.abs(eq2-eq)) < 1e-12 and len(tr2) == len(tr)
            tr_all = tr + open_pos
            reb = rebuild(p, tr_all, {}, cost, a, b)
            assert np.max(np.abs(reb-eq)) < 1e-9, (cost, sd, np.max(np.abs(reb-eq)))
            strict_idx = [j for j, (en, x, i, r, c) in enumerate(tr) if last[i] <= x]
            strict_open_idx = [len(tr)+j for j, (en, x, i, r, c) in enumerate(open_pos)
                               if last[i] < b]
            bound_idx = [j for j, (en, x, i, r, c) in enumerate(tr) if dis60[i]]
            bound_open_idx = [len(tr)+j for j, (en, x, i, r, c) in enumerate(open_pos)
                              if dis60[i]]
            for j in bound_idx: dis_syms.add(p.syms[tr[j][2]])
            cnt['ntr'].append(len(tr)); cnt['nopen'].append(len(open_pos))
            cnt['strict'].append(len(strict_idx)); cnt['strict_open'].append(len(strict_open_idx))
            cnt['bound'].append(len(bound_idx)+len(bound_open_idx))
            cnt['delayed'].append(sum(1 for en, x, i, r, c in tr if x > en+10))
            cnt['exit_at_b'].append(sum(1 for en, x, i, r, c in tr if x == b))
            cnt['lastC_strict'].append(sum(1 for en, x, i, r, c in tr if lastC[i] <= x))
            cnt['bad_in_hold'].append(sum(1 for en, x, i, r, c in tr if p.bad[en+1:x+1, i].any()))
            cnt['gap_dis'] += [int(last[tr[j][2]]-tr[j][1]) for j in bound_idx]
            eqs['base'].append(eq)
            for name, pen, idxs in (("stress30", 0.30, strict_idx+strict_open_idx),
                                    ("stress50", 0.50, strict_idx+strict_open_idx),
                                    ("bound30", 0.30, bound_idx+bound_open_idx),
                                    ("bound50", 0.50, bound_idx+bound_open_idx)):
                eqs[name].append(rebuild(p, tr_all, {j: pen for j in idxs}, cost, a, b)
                                 if idxs else eq.copy())
        for s in scenarios: eqs[s] = np.array(eqs[s])
        store[cost] = eqs
        tm = med(eqs['base'][:, -1])
        assert abs(tm-exp_anchor[cost]) < 5e-5, (cost, tm, exp_anchor[cost])
        print(f"ANCHOR1202 cost={cost:.3%} epscold_term_med={tm:.4f} expected={exp_anchor[cost]:.4f} "
              f"p10={pct(eqs['base'][:,-1],10):.4f} p90={pct(eqs['base'][:,-1],90):.4f} MATCH")
        print(f"COUNT1202 cost={cost:.3%} ntr_med={med(cnt['ntr']):.1f} ntr_total30={sum(cnt['ntr'])} "
              f"open_med={med(cnt['nopen']):.1f} strict_held_delist_total30={sum(cnt['strict'])} "
              f"strict_open_total30={sum(cnt['strict_open'])} lastC_strict_total30={sum(cnt['lastC_strict'])} "
              f"bound_ever_disappeared_total30={sum(cnt['bound'])} bound_per_seed_med={med(cnt['bound']):.1f} "
              f"bound_unique_syms={len(dis_syms)} delayed_exit_total30={sum(cnt['delayed'])} "
              f"exit_at_b_total30={sum(cnt['exit_at_b'])} bad_in_hold_total30={sum(cnt['bad_in_hold'])} "
              f"gap_last_minus_exit_disappeared_min={min(cnt['gap_dis']) if cnt['gap_dis'] else 'NA'} "
              f"gap_med={med(cnt['gap_dis']) if cnt['gap_dis'] else float('nan'):.1f}")
        for s in scenarios:
            e = eqs[s]
            ratio = e[:, -1]/eqs['base'][:, -1]
            print(f"SCEN1202 {s} cost={cost:.3%} term_med={med(e[:,-1]):.4f} p10={pct(e[:,-1],10):.4f} "
                  f"p90={pct(e[:,-1],90):.4f} mdd_med={med([eng.mdd(x) for x in e]):.4f} "
                  f"mdd_p10={pct([eng.mdd(x) for x in e],10):.4f} mdd_p90={pct([eng.mdd(x) for x in e],90):.4f} "
                  f"paired_ratio_vs_base_med={med(ratio):.4f} paired_ratio_p10={pct(ratio,10):.4f} "
                  f"seeds_gt1={int((e[:,-1]>1).sum())}/30 seeds_ge2={int((e[:,-1]>=2).sum())}/30")
            eng.summarize(f"epscold-{s} cost={cost:.3%}", e, dates, ret_yrs, ew_w)

    # random control (elig pool, engine rand) all costs + paired weekly t
    for cost in eng.COSTS:
        reqs = []
        for sd in range(30):
            eq, _ = eng.run_cold(p, a, b, cost, sd, rand=True)
            reqs.append(eq)
        req = np.array(reqs); store[(cost, 'rand')] = req
        print(f"RAND1202 cost={cost:.3%} term_med={med(req[:,-1]):.4f} p10={pct(req[:,-1],10):.4f} "
              f"p90={pct(req[:,-1],90):.4f} mdd_med={med([eng.mdd(x) for x in req]):.4f}")
        eng.summarize(f"rand-elig cost={cost:.3%}", req, dates, ret_yrs, ew_w)
        for s in ("base", "stress50", "bound50"):
            tm_, t10_, t90_, nw_ = paired_weekly_t(store[cost][s], req, dates)
            print(f"DIFF1202 epscold-{s}_vs_rand cost={cost:.3%} paired_weekly_logdiff_t_med={tm_:.2f} "
                  f"p10={t10_:.2f} p90={t90_:.2f} nweeks={nw_} "
                  f"term_ratio_medfac={med(store[cost][s][:,-1])/med(req[:,-1]):.4f}")
    for s in ("stress30", "stress50", "bound30", "bound50"):
        tm_, t10_, t90_, nw_ = paired_weekly_t(store[0.005][s], store[0.005]['base'], dates)
        print(f"DIFF1202 epscold-{s}_vs_base cost=0.500% paired_weekly_logdiff_t_med={tm_:.2f} "
              f"p10={t10_:.2f} p90={t90_:.2f} nweeks={nw_} (nan=identical curves)")
    print("ASSERT1202 anchors 2.3912/1.9868/1.3652 all match 4dp; slot rebuild=engine (<1e-9) all seeds/costs")
    print("TRIALS1202 trials=1; delist stress descriptive only, penalties task-given 30/50pct, "
          "0 new parameters, 0 search, no filter/rule change; eps filter frozen 1132, engine 981/1153, panel 942 ext; "
          "hist ~15000 param sets selection bias not removed")
    print("NOTE1202 disappearance proxy unverified (no delist flag; merger/suspension/data-gap not distinguished; "
          "stocks removed from source before cache build would be absent from panel entirely, completeness unverified; "
          "delisted before panel start 2020-09-28 absent); strict stress penalizes only disappearance during hold, "
          "bound penalizes ever-disappeared even years after exit and is an absurd upper bound not an economic estimate; "
          "penalty multiplicative on slot factor at exit, MTM path before exit unchanged; eps filter motivated by "
          "same-sample audit, legs selected knowing 2021-2026: in-sample/pseudo-OOS, true OOS unverified; "
          "2026 incomplete to 2026-12-11, 2021 from 2021-01-04 base; fin PIT pubDate<=signal (same-day pub intraday "
          "timing unverified); 2026-12-09..11 isST placeholder False/amount NaN unverified (942); dividend adjustment "
          "unverified; slippage beyond fixed cost unverified; random control inherits engine rand pool (unfiltered "
          "elig), not tradable; 8-slot leg conflicts single-stock decision, research only. Paper only, no orders.")
    print("DONE1202")

if __name__ == "__main__":
    main()
