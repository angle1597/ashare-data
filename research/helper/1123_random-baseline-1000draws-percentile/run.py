#!/usr/bin/env python3
"""1123 random baseline: same-turnover/same-holdings random stock picking,
1000 draws per leg, terminal-value percentile of the real three legs + combo
(paper only, no orders).

Engine imported verbatim from ~/workspace/helper981/run.py (945/949/955 frozen
legs, zero new parameters): cold_A 8 slots hold10 lag1 close (gate t-1);
W4 prev-day limit-up, no limit-up t-2, rp60<=0.5, open/prev-close in
[0.96,0.97] buy at open, sell next close (limit-down defer), single ticket,
1wan 100-share lot fraction f; panic LD>=50, 3 slots hold10 t+1 close.
Sleeve 1/3, monthly rebalance at prior close, intra-month drift, net tau*c
(949). Panel 942 ext to 2026-12-11 (2026-12-09..11 isST placeholder False,
amount/turnover NaN, unverified). Window 2021-01-04..2026-12-11. Main cost
0.5% roundtrip deducted at exit (engine convention); real legs also reported
at 0.25%/1% for the P2 table, random baseline at 0.5% only.

Random null = engine rand=True semantics, verbatim pools/timing/slots/cost:
  cold rand : gate above[t-1] same, 8 slots hold10, pick uniformly without
              replacement from elig[t-1] & traded[t] & ~luS[t] (real: maskA
              subset of elig). Candidate scarcity differs: elig pool is
              large so free slots almost always fill -> more trades than
              real (measured, TURN1123). A turnover-matched sensitivity
              (cold_match) therefore also runs 1000 draws: entry dates and
              entry counts copied from real seed s%30, picks uniform from
              the same elig pool, same exit rule; entries that find no free
              slot (exit deferral) are skipped and counted (short).
  w4 rand   : entry days = real W4 signal days (by), single ticket, buy at
              open, sell next close (limit-down defer), same f lot rule;
              pick uniform from main & valid[t-1] & PIT non-ST & Cf[t-1]>=3
              & finite open>0 (real: limit-up/low-open subset).
  panic rand: panic days (nDN[t-1]>=50) same, 3 slots hold10, pick uniform
              without replacement from main & valid[t] & PIT non-ST &
              Cf[t]>=3 & R[t]<0.095 (real: r20+vr score top picks).
So the null keeps timing/slots/holding/cost/universe constraints and destroys
only the selection signal (and, for cold primary, candidate scarcity).

Speed: original rand=True cold costs ~0.41s/run (rng.choice without
replacement over ~2800-name pool), 1000 runs ~407s for that leg alone.
Fast sampler precomputes the identical pools per day and draws uniform
without replacement by rejection on rng.integers (same uniform distribution,
different random stream than rng.choice); leg loops otherwise identical
arithmetic. Validated in-script against original rand=True on 30 seeds per
leg (VALID1123: trade-count medians equal, terminal medians close).
Seed streams: cold 100000+s, panic 200000+s, w4 300000+s, cold_match
400000+s, s=0..999, independent per leg; combo pairs same index s.
Combo random = equal-weight 1/3 sleeves, monthly rebalance net tau*c at
0.5%, vectorised across the 1000 draws, asserted equal to helper981 combine()
on draw 0. Real terminal = 30-seed median (cold/W4/combo), panic
deterministic; percentile compares that median against the single-draw
random distribution (median of 30 has smaller variance, so this percentile
is conservative as a significance statement). Offline, local npz only."""
import os, hashlib, time, warnings, importlib.util
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_cold, run_w4, run_panic, w4_events = h.Panel, h.run_cold, h.run_w4, h.run_panic, h.w4_events
combine, weekly_log, mdd, stats = h.combine, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
COST = 0.005
NRAND = 1000
def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def summarize1123(name, eqs, dates, ret_yrs, ew_w):
    eqs = np.array(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
    seg = {}
    for nm, m in (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024)):
        seg[nm] = float(np.median([np.prod(1 + rets[k, m]) for k in range(len(eqs))]))
    yrs = {y: float(np.median([np.prod(1 + rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in range(2021, 2027)}
    ts, te = [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates)
        ts.append(lw.values.mean() / (lw.values.std(ddof=1) / np.sqrt(len(lw))))
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        diff = (df.iloc[:, 0] - df.iloc[:, 1]).values
        te.append(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
    roll = {}
    med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1
    for y0 in range(2021, 2025):
        m = (ret_yrs >= y0) & (ret_yrs <= y0 + 1); roll[f"{y0}-{y0+1}"] = float(np.prod(1 + r[m]))
    print(f"CURVE1123 {name} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
          f"seg21-23={seg['21-23']:.4f} seg24-26={seg['24-26']:.4f} "
          + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
          + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} "
          + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
    return eqs

def draw(rng, pool, k, held):
    """Uniform without replacement from pool, excluding held (rejection)."""
    out = []; seen = set(held); n = len(pool)
    while len(out) < k:
        i = int(pool[rng.integers(n)])
        if i not in seen:
            seen.add(i); out.append(i)
    return out

def main():
    t_start = time.time()
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    by = w4_events(p, a, b)
    print(f"WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())} panic_days_in_window={int((p.nDN[a:b]>=50).sum())}")
    print("CONV1123 random null=engine rand=True pools/timing/slots/hold/cost verbatim (cold elig pool gate+8slot hold10 / w4 signal days single-ticket open-buy next-close / panic LD>=50 days 3slot hold10), uniform picks, 1000 draws/leg at 0.5% only, seed streams cold100000+s panic200000+s w4 300000+s cold_match400000+s; fast rejection sampler same uniform distribution as rng.choice without replacement, validated vs original rand 30 seeds; cold_match sensitivity copies real entry dates/counts (seed s%30) to match turnover; combo rand=eq1/3 monthly rebalance net tau*c paired by index; real terminal=30-seed median (panic deterministic), percentile vs single-draw random distribution (conservative); panel 942 ext, 2026-12-09..11 isST placeholder unverified")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])])
    ew_w = weekly_log(ew, dates)
    print(f"EW1123 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)}")
    assert abs(ew[-1] - 1.3572) < 5e-5

    # ---- real legs, 3 cost tiers (P2) + asserts vs 981 ----
    exp_term = {0.0025: dict(cold=2.4714, w4=4.8644, panic=2.4369, combo=3.3397),
                0.005:  dict(cold=1.9978, w4=3.4146, panic=2.2082, combo=2.6656),
                0.01:   dict(cold=1.3029, w4=1.6782, panic=1.8118, combo=1.6991)}
    real = {}; real_trades = {}
    for cost in COSTS:
        legs = {}; ntr0 = {}
        for leg in ("cold", "w4", "panic"):
            seeds = range(30) if leg in ("cold", "w4") else [0]
            eqs = []
            for sd in seeds:
                if leg == "cold": eq, tr = run_cold(p, a, b, cost, sd)
                elif leg == "w4": eq, tr = run_w4(p, a, b, cost, sd, by)
                else: eq, tr, _ = run_panic(p, a, b, cost, sd)
                eqs.append(eq)
                if cost == COST: real_trades.setdefault(leg, []).append(tr)
                if sd == 0: ntr0[leg] = len(tr)
            legs[leg] = np.array(eqs)
            tm, t10, t90 = stats(legs[leg][:, -1])
            assert abs(tm - exp_term[cost][leg]) < 5e-5, (leg, cost, tm)
            print(f"LEG1123 {leg} cost={cost:.3%} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={stats([mdd(e) for e in legs[leg]])[0]:.4f} ntr_seed0={ntr0[leg]} nseeds={len(eqs)}")
        eqs_net = []; turns_all = []
        for sd in range(30):
            lr = np.array([legs["cold"][sd][1:]/legs["cold"][sd][:-1]-1,
                           legs["w4"][sd][1:]/legs["w4"][sd][:-1]-1,
                           legs["panic"][0][1:]/legs["panic"][0][:-1]-1])
            eq, turns, _ = combine(lr, dates, "eq", cost)
            eqs_net.append(eq); turns_all += turns
        eqs_net = np.array(eqs_net)
        assert abs(np.median(eqs_net[:, -1]) - exp_term[cost]["combo"]) < 5e-5
        print(f"COMBO1123 eq3net cost={cost:.3%} term_med={np.median(eqs_net[:,-1]):.4f} turn_mean={np.mean(turns_all):.4f} n_rebal_per_seed={len(turns_all)//30}")
        summarize1123(f"eq3net cost={cost:.3%}", eqs_net, dates, ret_yrs, ew_w)
        for leg in ("cold", "w4", "panic"):
            summarize1123(f"{leg} cost={cost:.3%}", legs[leg], dates, ret_yrs, ew_w)
        if cost == COST:
            real = dict(cold=legs["cold"], w4=legs["w4"], panic=legs["panic"], combo=eqs_net)
    print(f"ASSERT1123 real terminals reproduced all tiers vs 981 (0.5%: cold={np.median(real['cold'][:,-1]):.4f} exp1.9978 w4={np.median(real['w4'][:,-1]):.4f} exp3.4146 panic={real['panic'][0,-1]:.4f} exp2.2082 combo={np.median(real['combo'][:,-1]):.4f} exp2.6656)")

    # ---- precompute random pools (identical to rand=True branches) ----
    cold_cand = [None] * (b + 1)
    for t in range(a, b):
        if p.above[t-1]:
            cold_cand[t] = np.where(p.elig[t-1] & p.traded[t] & ~p.luS[t])[0]
    panic_pool = {}
    for t in range(a, b):
        if t - 1 >= 0 and p.nDN[t-1] >= 50:
            panic_pool[t] = np.where(p.main & p.valid[t] & ~p.ISST[t] & (p.Cf[t] >= 3) & (p.R[t] < 0.095))[0]
    w4_pool = {t: np.where(p.main & p.valid[t-1] & ~p.ISST[t-1] & (p.Cf[t-1] >= 3)
                           & np.isfinite(p.O[t]) & (p.O[t] > 0))[0] for t in by}
    print(f"POOL1123 cold_cand_days={sum(c is not None for c in cold_cand)} cold_cand_med={int(np.median([len(c) for c in cold_cand if c is not None]))} "
          f"panic_entry_days={len(panic_pool)} panic_pool_med={int(np.median([len(v) for v in panic_pool.values()]))} "
          f"w4_signal_days={len(w4_pool)} w4_pool_med={int(np.median([len(v) for v in w4_pool.values()]))}")
    real_sched = [Counter(x[0] for x in tr) for tr in real_trades["cold"]]

    def cold_rand(seed, matched=False):
        rng = np.random.default_rng((400000 if matched else 100000) + seed); K = 8
        sched = real_sched[seed % 30] if matched else None
        cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros(b-a+1); ntr = 0; hold_days = 0; short = 0
        for t in range(a, b+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                    cap[j] *= (p.P[t, i]/p.P[ent[j], i] - COST); ntr += 1; hold_days += t - ent[j]; hold[j] = -1
            if t < b:
                free = [j for j in range(K) if hold[j] < 0]
                if matched:
                    k = sched.get(t, 0); kk = min(k, len(free)); short += k - kk
                    if kk:
                        cand = cold_cand[t]
                        if cand is None:
                            cand = np.where(p.elig[t-1] & p.traded[t] & ~p.luS[t])[0]
                        pick = draw(rng, cand, kk, {x for x in hold if x >= 0})
                        for j, i in zip(free, pick): hold[j] = i; ent[j] = t; exd[j] = t + 10
                elif free and cold_cand[t] is not None:
                    held = {x for x in hold if x >= 0}
                    kk = min(len(free), len(cold_cand[t]) - len(held))
                    pick = draw(rng, cold_cand[t], kk, held)
                    for j, i in zip(free, pick): hold[j] = i; ent[j] = t; exd[j] = t + 10
            v = cap.sum()
            for j in range(K):
                if hold[j] >= 0: v += cap[j] * (p.P[t, hold[j]]/p.P[ent[j], hold[j]] - 1)
            eq[t-a] = v
        return eq, ntr, hold_days, short

    def panic_rand(seed):
        rng = np.random.default_rng(200000 + seed); K = 3
        cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros(b-a+1); ntr = 0; hold_days = 0
        for t in range(a, b+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((p.valid[t, i] and p.R[t, i] > -0.095) or t == b):
                    cap[j] *= (p.Cf[t, i]/p.Cf[ent[j], i] - COST); ntr += 1; hold_days += t - ent[j]; hold[j] = -1
            if t < b and t in panic_pool:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    pick = draw(rng, panic_pool[t], min(len(free), len(panic_pool[t])),
                                {x for x in hold if x >= 0})
                    for j, i in zip(free, pick): hold[j] = i; ent[j] = t; exd[j] = t + 10
            v = cap.sum()
            for j in range(K):
                if hold[j] >= 0: v += cap[j] * (p.Cf[t, hold[j]]/p.Cf[ent[j], hold[j]] - 1)
            eq[t-a] = v
        return eq, ntr, hold_days, 0

    def w4_rand(seed):
        rng = np.random.default_rng(300000 + seed)
        cap = 1.0; eq = np.ones(b-a+1); ntr = 0; hold_days = 0; fsum = 0.0
        cur = None; free_after = -1
        for t in range(a, b+1):
            if cur and t >= cur[2]:
                i, en, x, px, f = cur
                cap *= (1 + f * (p.Cf[x, i]/px - 1 - COST)); ntr += 1; hold_days += x - en; fsum += f
                free_after = x; cur = None
            if cur is None and t > free_after and t in by and t < b:
                pool = w4_pool[t]; i = int(pool[rng.integers(len(pool))]); x = t + 1
                while x < p.T and (not np.isfinite(p.C[x, i]) or (p.valid[x, i] and p.R[x, i] <= -0.095)): x += 1
                if x < p.T:
                    px = p.O[t, i]; sh = int(10000//(px*100))*100; f = sh*px/10000 if sh > 0 else 0.0
                    cur = (i, t, min(x, b), px, f)
            eq[t-a] = cap * (1 + cur[4] * (p.Cf[t, cur[0]]/cur[3] - 1)) if cur else cap
        if cur:
            i, en, x, px, f = cur
            eq[-1] = cap * (1 + f * (p.Cf[b, i]/px - 1 - COST)); ntr += 1; hold_days += b - en; fsum += f
        return eq, ntr, hold_days, fsum

    # ---- validation: fast sampler vs original rand=True, 30 seeds/leg ----
    orig_fn = dict(cold=lambda s: run_cold(p, a, b, COST, s, rand=True),
                   w4=lambda s: run_w4(p, a, b, COST, s, by, rand=True),
                   panic=lambda s: run_panic(p, a, b, COST, s, rand=True))
    fast_fn = dict(cold=lambda s: cold_rand(s), w4=w4_rand, panic=panic_rand)
    for leg in ("cold", "w4", "panic"):
        t0 = time.time(); orig = [orig_fn[leg](s) for s in range(30)]; t_orig = time.time() - t0
        t0 = time.time(); fast = [fast_fn[leg](s) for s in range(30)]; t_fast = time.time() - t0
        ot = np.array([x[0][-1] for x in orig]); on = np.array([len(x[1]) for x in orig])
        ft = np.array([x[0][-1] for x in fast]); fn = np.array([x[1] for x in fast])
        assert np.median(on) == np.median(fn), (leg, np.median(on), np.median(fn))
        assert abs(np.log(np.median(ft)) - np.log(np.median(ot))) < 0.35, (leg, np.median(ft), np.median(ot))
        print(f"VALID1123 {leg} orig_rand30 term_med={np.median(ot):.4f} p10={np.percentile(ot,10):.4f} p90={np.percentile(ot,90):.4f} ntr_med={np.median(on):.0f} time30_s={t_orig:.2f} est1000_s={t_orig*1000/30:.1f} | "
              f"fast30 term_med={np.median(ft):.4f} p10={np.percentile(ft,10):.4f} p90={np.percentile(ft,90):.4f} ntr_med={np.median(fn):.0f} time30_s={t_fast:.2f}")

    # ---- 1000 random draws per leg (+ cold matched) ----
    rand = {}
    for name, fn in (("cold", lambda s: cold_rand(s)), ("cold_match", lambda s: cold_rand(s, matched=True)),
                     ("w4", w4_rand), ("panic", panic_rand)):
        t0 = time.time(); out = [fn(s) for s in range(NRAND)]; dt = time.time() - t0
        rand[name] = dict(eq=np.array([x[0] for x in out]), ntr=np.array([x[1] for x in out], float),
                          hold=np.array([x[2] for x in out], float), extra=np.array([x[3] for x in out], float))
        print(f"TIME1123 {name} ndraws={NRAND} elapsed_s={dt:.1f}")

    def combine_vec(eq_list):
        """eq_list: 3 arrays (S,T) -> combo eq (S,T), eq1/3 monthly net tau*c.
        Same arithmetic as helper981 combine(mode='eq')."""
        R = np.stack([e[:, 1:]/e[:, :-1] - 1 for e in eq_list], axis=2)  # (S,T-1,3)
        S, n, _ = R.shape
        months = [d[:7] for d in dates]
        w = np.full((S, 3), 1/3); val = np.ones(S); eq = np.ones((S, n+1)); turns = []
        for t in range(n):
            if months[t+1] != months[t]:
                turn = np.abs(1/3 - w).sum(axis=1) / 2; turns.append(turn)
                w = np.full((S, 3), 1/3); val = val * (1 - turn * COST)
            r = (w * R[:, t, :]).sum(axis=1); val = val * (1 + r); eq[:, t+1] = val
            w = w * (1 + R[:, t, :]) / (1 + r)[:, None]
        return eq, np.array(turns)

    combo_rand, turns_rand = combine_vec([rand["cold"]["eq"], rand["w4"]["eq"], rand["panic"]["eq"]])
    combo_match, turns_match = combine_vec([rand["cold_match"]["eq"], rand["w4"]["eq"], rand["panic"]["eq"]])
    lr0 = np.array([rand["cold"]["eq"][0][1:]/rand["cold"]["eq"][0][:-1]-1,
                    rand["w4"]["eq"][0][1:]/rand["w4"]["eq"][0][:-1]-1,
                    rand["panic"]["eq"][0][1:]/rand["panic"]["eq"][0][:-1]-1])
    eq_chk, _, _ = combine(lr0, dates, "eq", COST)
    assert np.max(np.abs(combo_rand[0] - eq_chk)) < 1e-12
    print(f"ASSERT1123 combine_vec draw0 == helper981 combine maxdiff={np.max(np.abs(combo_rand[0]-eq_chk)):.2e} "
          f"combo_rand turn_mean={turns_rand.mean():.4f} combo_match turn_mean={turns_match.mean():.4f}")

    # ---- turnover / holdings matching ----
    def real_ntr_hold(leg):
        ntrs = [len(tr) for tr in real_trades[leg]]
        holds = [np.mean([x[1]-x[0] for x in tr]) for tr in real_trades[leg]]
        return float(np.median(ntrs)), float(np.median(holds))
    for leg, rname in (("cold", "cold"), ("cold", "cold_match"), ("w4", "w4"), ("panic", "panic")):
        rn, rh = real_ntr_hold(leg)
        ntr = rand[rname]["ntr"]; hold = rand[rname]["hold"] / np.maximum(ntr, 1)
        extra = ""
        if rname == "cold_match":
            extra = f" skipped_entries_med={np.median(rand[rname]['extra']):.0f} max={rand[rname]['extra'].max():.0f}"
        if rname == "w4":
            rf = np.median([np.mean([x[5] for x in tr]) for tr in real_trades["w4"]])
            extra = f" real_f_mean_med={rf:.4f} rand_f_mean_med={np.median(rand[rname]['extra']/np.maximum(ntr,1)):.4f}"
        print(f"TURN1123 {rname} real_ntr_med={rn:.0f} rand_ntr_med={np.median(ntr):.0f} rand_ntr_p10={np.percentile(ntr,10):.0f} rand_ntr_p90={np.percentile(ntr,90):.0f} "
              f"ntr_ratio={np.median(ntr)/rn:.4f} real_hold_days_med={rh:.2f} rand_hold_days_med={np.median(hold):.2f}{extra}")

    # ---- distributions + percentile of real ----
    def dist_line(name, terms, real_terms):
        terms = np.asarray(terms, float); real_med = float(np.median(real_terms))
        pctile = 100.0 * (np.sum(terms < real_med) + 0.5 * np.sum(terms == real_med)) / len(terms)
        exceed = int(np.sum(terms >= real_med))
        lg = np.log(terms)
        z = (np.log(real_med) - lg.mean()) / lg.std(ddof=1)
        qs = [1, 5, 10, 25, 50, 75, 90, 95, 99]
        print(f"RAND1123 {name} n={len(terms)} mean={terms.mean():.4f} sd={terms.std(ddof=1):.4f} "
              f"logmean={lg.mean():.4f} logsd={lg.std(ddof=1):.4f} min={terms.min():.4f} "
              + " ".join(f"p{q}={np.percentile(terms,q):.4f}" for q in qs)
              + f" max={terms.max():.4f} real_med={real_med:.4f} real_pctile={pctile:.2f} "
                f"rand_ge_real={exceed}/{len(terms)} p_emp={(1+exceed)/(len(terms)+1):.4f} z_log={z:.2f}")
        if len(real_terms) > 1:
            print(f"RANDSEED1123 {name} real_seeds={len(real_terms)} real_term_min={np.min(real_terms):.4f} real_term_max={np.max(real_terms):.4f} "
                  f"frac_real_seeds_gt_rand_p95={np.mean(np.asarray(real_terms) > np.percentile(terms,95)):.4f} "
                  f"frac_real_seeds_gt_rand_p99={np.mean(np.asarray(real_terms) > np.percentile(terms,99)):.4f} "
                  f"frac_real_seeds_gt_rand_max={np.mean(np.asarray(real_terms) > terms.max()):.4f}")
        return pctile, exceed

    res = {}
    res["cold"] = dist_line("cold", rand["cold"]["eq"][:, -1], real["cold"][:, -1])
    res["cold_match"] = dist_line("cold_match", rand["cold_match"]["eq"][:, -1], real["cold"][:, -1])
    res["w4"] = dist_line("w4", rand["w4"]["eq"][:, -1], real["w4"][:, -1])
    res["panic"] = dist_line("panic", rand["panic"]["eq"][:, -1], real["panic"][:, -1])
    res["combo"] = dist_line("combo", combo_rand[:, -1], real["combo"][:, -1])
    res["combo_match"] = dist_line("combo_match", combo_match[:, -1], real["combo"][:, -1])
    # random max drawdown medians for context
    for name, eqs in (("cold", rand["cold"]["eq"]), ("cold_match", rand["cold_match"]["eq"]),
                      ("w4", rand["w4"]["eq"]), ("panic", rand["panic"]["eq"]),
                      ("combo", combo_rand), ("combo_match", combo_match)):
        mdds = np.array([mdd(e) for e in eqs])
        print(f"RANDMDD1123 {name} mdd_med={np.median(mdds):.4f} mdd_p10={np.percentile(mdds,10):.4f} mdd_p90={np.percentile(mdds,90):.4f}")
    print("TRIALS1123 trials=1 baseline design (1000 uniform draws/leg is the null distribution, not a parameter search; 1 declared turnover-matched cold sensitivity, no tuning on its outcome); legs/rebalance inherited 945/949/955 via 981, panel 942 ext; historical cumulative ~15000 parameter sets selection bias NOT removed by this null (legs were chosen knowing 2021-2026 outcomes)")
    print("NOTE1123 Dec2026 partial to 2026-12-11 (9 trading days); 2026-12-09..11 isST placeholder False/amount NaN unverified (942); random pools broader than real candidate pools by design (null destroys selection signal, keeps timing/slots/hold/cost/universe); cold primary rand trades more than real (candidate scarcity removed, TURN1123), cold_match fixes entry schedule; real percentile uses 30-seed median vs single-draw distribution (conservative); pseudo-OOS (leg selection used full sample); delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; W4 auction-band fill unverified; combo needs 3 sleeves simultaneously, conflicts single-stock decision, research only. Paper only, no orders.")
    print(f"DONE1123 elapsed_s={time.time()-t_start:.1f}")

if __name__ == "__main__":
    main()
