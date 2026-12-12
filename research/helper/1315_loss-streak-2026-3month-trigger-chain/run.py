#!/usr/bin/env python3
"""1315 trigger-chain of 2026 Jan/Feb/Sep rest-segment gains (paper only).
Question: 1310 found real 2026 rest mean +0.1219 carried by Jan +0.0401,
Feb +0.0341, Sep +0.0337, triggers in 2026 only Mar/May/Sep/Oct. For rest
days in 2026-01/02/09, how far are they from stop triggers, and what did
stop windows avoid? Descriptive only, 0 new strategy parameter, no
selection, no freeze change. Reuses 1310 verbatim engines/families/seeds
(F1285 200/seed, F1295 100/seed, 0.5% placebo) with 1310 anchors asserted
(anchor term med 1.9978, (a) 2.4721, triggers med 19, rest med +0.0703,
rest2026 mean +0.1219/med +0.0881, Jan/Feb/Sep monthly means
+0.0401/+0.0341/+0.0337, 2026 triggers mean 1.7000, marginal replicas
559/6000 & 357/3000, rest cov shares 0.5103/0.6082).
Pre-declared new splits (real 30 seeds, 0.5% only): for 2026-01/02/09 rest
return days, trading-day distance to most recent prior trigger (1310
buckets 20-29/30-49/50-99/100+/none), to next trigger (1-10/11-20/21-50/
51-100/101+/none), nearest-trigger distance quantiles and prior-trigger
calendar month composition; gain = daily log-ratio (a)-anchor summed by
bucket (pooled seed-days /30 = mean per seed, asserted = monthly mean).
Stop-avoided composition: anchor trades whose entry day falls in same-seed
(a) stop window (all period / 2026 / Jan-Feb-Sep entry / by trigger month),
count and net return r-0.5% (paths diverge before the window, so this set
is descriptive, not an isolated counterfactual); anchor vs (a) trades
entered in 2026-01/02/09; 2026 stop/post/rest daily log-ratio by month.
trials=1 descriptive + prior items; hist ~15000 selection bias not
removed, p uncorrected. Offline local npz."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, weekly_log, mdd, COSTS

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v, ps=(1, 5, 10, 25, 50, 75, 90, 95, 99), signed=False):
    v = np.asarray(v, float); f = "{:+.4f}" if signed else "{:.4f}"
    return " ".join(f"q{int(x)}=" + f.format(np.percentile(v, x)) for x in ps)
def locate(x, dist):
    dist = np.asarray(dist, float)
    pct = 100.0 * ((dist < x).sum() + 0.5 * (dist == x).sum()) / len(dist)
    p = (1.0 + (dist >= x).sum()) / (len(dist) + 1.0)
    return pct, p
def ranks(v):
    v = np.asarray(v, float); order = np.argsort(v, kind='mergesort')
    r = np.empty(len(v), float); r[order] = np.arange(len(v), dtype=float)
    # average ties
    sv = v[order]; i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and sv[j + 1] == sv[i]: j += 1
        if j > i: r[order[i:j+1]] = r[order[i:j+1]].mean()
        i = j + 1
    return r
def corr(x, y): return float(np.corrcoef(np.asarray(x, float), np.asarray(y, float))[0, 1])
def spear(x, y): return corr(ranks(x), ranks(y))

def run_stop(p, a, b, cost, seed, mode, cand_lists):
    """1280/1295 run_stop verbatim (triggers as start-day ints)."""
    assert mode in ('none', 'A')
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K; entcap = [0.0] * K
    eq = np.zeros(b - a + 1); trades = []; entries = []
    closed_net = []; last_close_day = -10**9; stop_until = -10**9
    triggers = []; stopped_days = []
    for t in range(a, b + 1):
        if mode == 'A' and t > a and t > stop_until:
            if (last_close_day == t - 1 and stop_until < t - 1
                    and len(closed_net) >= 5 and all(x < 0 for x in closed_net[-5:])):
                stop_until = t + 9; triggers.append(t)
        stopped = (t <= stop_until)
        if stopped and t < b: stopped_days.append(t)
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i] / p.P[ent[j], i] - 1; cap[j] *= (1 + r - cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
                closed_net.append(float(r - cost)); last_close_day = t
        if t < b and not stopped and p.above[t - 1]:
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [i for i in cand_lists[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entcap[j] = cap[j]; entries.append(t)
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * p.P[t, hold[j]] / p.P[ent[j], hold[j]]
        eq[t - a] = v.sum()
    return eq, trades, entries, triggers, stopped_days

def run_placebo(p, a, b, cost, seed, blocked, cand_lists):
    """1285/1295 run_placebo verbatim."""
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
    eq = np.zeros(b - a + 1); n_closed = 0; entries = []
    stopped_days = [t for t in range(a, b) if blocked[t]]
    for t in range(a, b + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i] / p.P[ent[j], i] - 1; cap[j] *= (1 + r - cost)
                hold[j] = -1; n_closed += 1
        if t < b and not blocked[t] and p.above[t - 1]:
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl = [i for i in cand_lists[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + 10; entries.append(t)
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * p.P[t, hold[j]] / p.P[ent[j], hold[j]]
        eq[t - a] = v.sum()
    return eq, n_closed, entries, stopped_days

def draw_starts_1285(rng, gate_starts, k):
    """1285 draw_starts verbatim: uniform k-subset of gate-open starts,
    conditioned spacing>=11, rejection sampling."""
    gs = np.array(gate_starts)
    for attempt in range(1, 100001):
        s = np.sort(rng.choice(gs, size=k, replace=False))
        if k == 1 or np.all(np.diff(s) >= 11):
            return [int(x) for x in s], attempt
    raise RuntimeError("placebo rejection sampling failed")

def draw_starts_1295(rng, a, b, k):
    """1295 draw_starts verbatim: uniform k-subset of t in [a+1,b-19],
    spacing>=21, gap transformation."""
    lo, hi = a + 1, b - 19
    N = hi - lo + 1
    y = np.sort(rng.choice(N - 20 * (k - 1), size=k, replace=False))
    starts = [int(lo + y[i] + 20 * i) for i in range(k)]
    assert all(starts[i+1] - starts[i] >= 21 for i in range(k - 1))
    assert lo <= starts[0] and starts[-1] <= hi
    return starts

def decompose(d, a, triggers, stopped_days, ret_yrs, gate_ret=None):
    """1293/1295 decompose verbatim."""
    n = len(d)
    m_stop = np.zeros(n, bool); m_post = np.zeros(n, bool)
    for t in stopped_days:
        if a + 1 <= t <= a + n: m_stop[t - a - 1] = True
    for t in triggers:
        for s in range(t + 10, t + 20):
            if a + 1 <= s <= a + n: m_post[s - a - 1] = True
    m_post &= ~m_stop
    post_yr = {y: float(d[m_post & (ret_yrs == y)].sum()) for y in range(2021, 2027)}
    m_rest = ~m_stop & ~m_post
    rest_yr = {y: float(d[m_rest & (ret_yrs == y)].sum()) for y in range(2021, 2027)}
    if gate_ret is None: gate_ret = np.zeros(n, bool)
    out = dict(stop=float(d[m_stop].sum()), post=float(d[m_post].sum()),
               rest=float(d[m_rest].sum()), total=float(d.sum()),
               n_stop_ret=int(m_stop.sum()), n_post_ret=int(m_post.sum()),
               n_rest_ret=int(m_rest.sum()),
               n_rest_gate=int((m_rest & gate_ret).sum()),
               n_rest_nogate=int((m_rest & ~gate_ret).sum()),
               rest_gate=float(d[m_rest & gate_ret].sum()),
               rest_nogate=float(d[m_rest & ~gate_ret].sum()),
               post_yr=post_yr, rest_yr=rest_yr)
    assert abs(sum(rest_yr.values()) - out['rest']) < 1e-9
    assert abs(out['rest_gate'] + out['rest_nogate'] - out['rest']) < 1e-9
    assert abs(out['stop'] + out['post'] + out['rest'] - out['total']) < 1e-9
    return out


BUCKETS26 = ("dist20-29", "dist30-49", "dist50-99", "dist100+", "distNone")

def decompose26(d, a, triggers, stopped_days, ret_yrs, ret_mos, gate_ret, days):
    """1315: 2026 rest split by month / trigger-recency bucket / gate."""
    n = len(d)
    m_stop = np.zeros(n, bool); m_post = np.zeros(n, bool)
    for t in stopped_days:
        if a + 1 <= t <= a + n: m_stop[t - a - 1] = True
    for t in triggers:
        for u in range(t + 10, t + 20):
            if a + 1 <= u <= a + n: m_post[u - a - 1] = True
    m_post &= ~m_stop
    m_rest = ~m_stop & ~m_post
    m26 = ret_yrs == 2026
    r26 = m_rest & m26
    monthly = np.array([float(d[r26 & (ret_mos == m)].sum()) for m in range(1, 13)])
    n_rest_mo = np.array([int((r26 & (ret_mos == m)).sum()) for m in range(1, 13)])
    trig = np.array(sorted(triggers), dtype=int)
    buckets = np.zeros(5); n_buck = np.zeros(5, dtype=int)
    idx = np.where(r26)[0]
    for i in idx:
        t = a + 1 + i
        j = int(np.searchsorted(trig, t, side="right")) - 1
        if j < 0:
            bk = 4
        else:
            dist = t - int(trig[j])
            assert dist >= 20, (t, dist)
            bk = 0 if dist <= 29 else 1 if dist <= 49 else 2 if dist <= 99 else 3
        buckets[bk] += d[i]; n_buck[bk] += 1
    start_mo = np.zeros(12, dtype=int)
    for t in triggers:
        if days[t][:4] == "2026": start_mo[int(days[t][5:7]) - 1] += 1
    out = dict(monthly=monthly, n_rest_mo=n_rest_mo, buckets=buckets, n_buck=n_buck,
               rest26=float(d[r26].sum()), n_rest26=int(r26.sum()),
               n_stop26=int((m_stop & m26).sum()), n_post26=int((m_post & m26).sum()),
               n_ret26=int(m26.sum()), start_mo=start_mo, n_start26=int(start_mo.sum()),
               rest26_gate=float(d[r26 & gate_ret].sum()),
               rest26_nogate=float(d[r26 & ~gate_ret].sum()),
               n_rest26_gate=int((r26 & gate_ret).sum()))
    assert abs(monthly.sum() - out["rest26"]) < 1e-9
    assert abs(buckets.sum() - out["rest26"]) < 1e-9
    assert abs(out["rest26_gate"] + out["rest26_nogate"] - out["rest26"]) < 1e-9
    assert out["n_rest26"] + out["n_stop26"] + out["n_post26"] == out["n_ret26"]
    return out

def conc_metrics(monthly_mat):
    """Per-row concentration of 12 monthly pieces (rows = seeds/paths)."""
    M = np.atleast_2d(np.asarray(monthly_mat, float))
    absM = np.abs(M); tot_abs = absM.sum(axis=1)
    hhi = np.where(tot_abs > 0, ((absM / np.maximum(tot_abs, 1e-12)[:, None]) ** 2).sum(axis=1), np.nan)
    pos = np.where(M > 0, M, 0.0); pos_sum = pos.sum(axis=1)
    top_pos = np.where(pos_sum > 0, M.max(axis=1) / np.maximum(pos_sum, 1e-12), np.nan)
    top_abs = np.where(tot_abs > 0, absM.max(axis=1) / np.maximum(tot_abs, 1e-12), np.nan)
    n_pos_mo = (M > 0).sum(axis=1).astype(float)
    return dict(hhi=hhi, top_pos=top_pos, top_abs=top_abs, n_pos_mo=n_pos_mo)

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1315 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    ret_mos = np.array([int(x[5:7]) for x in dates[1:]])
    gate_ret = np.array([bool(p.above[a+i]) for i in range(b-a)])  # return day t=a+1+i, gate judged t-1
    gate_days = sum(1 for t in range(a, b) if p.above[t-1])
    print(f"WINDOW1315 {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={b-a} entry_days={b-a} gate_open_entry_days={gate_days} main={int(p.main.sum())}")
    print("CONV1315 frozen=1280/1285/1293/1295 (62 maskA, gate t-1, t close entry, 8slot hold10, 30 pick seeds); NO new family: F1285=1285 gate-open starts spacing>=11 R=200/seed start-rng1285000+100000+sd*1000+rep, F1295=1295 uniform starts[a+1,b-19] spacing>=21 R=100/seed start-rng1295000+sd*1000+rep; term/post10/rest-by-year-seg-gate + 2026 rest by month/recency-bucket computed on every path; NEW1315 real-only Jan/Feb/Sep rest distance-to-trigger + stop-avoided trade composition; placebo at 0.5% only")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1315 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")
    cand_lists = [None] * (b + 1)
    for t in range(a, b):
        cand_lists[t] = [int(i) for i in np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]]
    gate_starts = [t for t in range(a + 1, b - 9) if p.above[t-1]]
    print(f"GATESTARTS1315 n={len(gate_starts)} first={p.days[gate_starts[0]]} last={p.days[gate_starts[-1]]} (1285 pool: gate-open entry days t in (a,b-10])")

    dts = pd.to_datetime(dates)
    friday = dts + pd.to_timedelta((4 - dts.dayofweek) % 7, unit='D')
    all_fri = pd.date_range(friday.min(), friday.max(), freq='W-FRI')
    fri_to_bin = {f: i for i, f in enumerate(all_fri)}
    wk_end = np.full(len(all_fri), -1)
    for i, f in enumerate(friday): wk_end[fri_to_bin[f]] = i
    wk_valid = (wk_end[1:] >= 0) & (wk_end[:-1] >= 0)
    def weekly_mat(eqs):
        le = np.log(np.maximum(eqs, 1e-12))[:, np.maximum(wk_end, 0)]
        le[:, wk_end < 0] = np.nan
        return np.diff(le, axis=1)[:, wk_valid]
    def weekly_t_mat(wm):
        return wm.mean(axis=1) / (wm.std(axis=1, ddof=1) / np.sqrt(wm.shape[1]))
    ew_wv = ew_w.values

    # ---- real anchor/(a), all costs (assert vs 1285/1295) ----
    real = {}
    for cost in COSTS:
        anch_eqs, A_eqs = [], []
        A_trig, A_stop, A_stop_gate, A_ent, anch_ent, A_closed, anch_closed = [], [], [], [], [], [], []
        A_triggers, A_stopped = [], []
        A_trades_all, anch_trades_all = [], []
        for sd in range(30):
            eq0, tr0, ent0, _, _ = run_stop(p, a, b, cost, sd, 'none', cand_lists)
            if sd == 0:
                eqc, trc = run_cold(p, a, b, cost, 0)
                assert np.array_equal(eq0, eqc) and tr0 == trc, "none seed0 != helper981 run_cold"
            eqA, trA, entA, trigA, sdaysA = run_stop(p, a, b, cost, sd, 'A', cand_lists)
            assert len(sdaysA) == 10 * len(trigA)
            anch_eqs.append(eq0); A_eqs.append(eqA)
            A_trig.append(len(trigA)); A_stop.append(len(sdaysA))
            A_stop_gate.append(sum(1 for t in sdaysA if p.above[t-1]))
            A_ent.append(len(entA)); anch_ent.append(len(ent0))
            A_closed.append(len(trA)); anch_closed.append(len(tr0))
            A_triggers.append(trigA); A_stopped.append(sdaysA)
            A_trades_all.append(trA); anch_trades_all.append(tr0)
        anch_eqs = np.array(anch_eqs); A_eqs = np.array(A_eqs)
        real[cost] = dict(anch=anch_eqs, A=A_eqs, trig=A_trig, triggers=A_triggers,
                          stopped=A_stopped, stop_gate=A_stop_gate, ent=A_ent, trades=A_trades_all, anch_trades=anch_trades_all,
                          anch_ent=anch_ent, closed=A_closed, anch_closed=anch_closed)
        anch_w = weekly_mat(anch_eqs); A_w = weekly_mat(A_eqs)
        assert anch_w.shape[1] == len(ew_w)
        if cost == 0.005:
            lw = weekly_log(A_eqs[0], dates); aw = weekly_log(anch_eqs[0], dates)
            assert np.allclose(A_w[0], lw.values) and np.allclose(anch_w[0], aw.values)
        pair_wt = weekly_t_mat(A_w - anch_w)
        for nm, eqs, wt, wte, ent, closed in (
                ('anchor', anch_eqs, weekly_t_mat(anch_w), weekly_t_mat(anch_w - ew_wv), anch_ent, anch_closed),
                ('streak5_stop10', A_eqs, weekly_t_mat(A_w), weekly_t_mat(A_w - ew_wv), A_ent, A_closed)):
            term = eqs[:, -1]; md = np.array([mdd(e) for e in eqs])
            lr = np.diff(np.log(eqs), axis=1)
            seg = {s: np.exp(lr[:, m].sum(axis=1)) for s, m in
                   (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
            yrs = {y: float(np.median(np.exp(lr[:, ret_yrs == y].sum(axis=1)))) for y in range(2021, 2027)}
            med = np.median(eqs, axis=0); r = med[1:] / med[:-1] - 1
            roll = {f"{y0}-{y0+1}": float(np.prod(1 + r[(ret_yrs >= y0) & (ret_yrs <= y0 + 1)]))
                    for y0 in range(2021, 2025)}
            print(f"CURVE1315 {nm} cost={cost:.3%} term_med={np.median(term):.4f} p10={np.percentile(term,10):.4f} p90={np.percentile(term,90):.4f} "
                  f"min={term.min():.4f} max={term.max():.4f} mdd_med={np.median(md):.4f} mdd_p10={np.percentile(md,10):.4f} mdd_p90={np.percentile(md,90):.4f} "
                  f"seg21-23_med={np.median(seg['21-23']):.4f} seg21-23_p10={np.percentile(seg['21-23'],10):.4f} seg21-23_p90={np.percentile(seg['21-23'],90):.4f} "
                  f"seg24-26_med={np.median(seg['24-26']):.4f} seg24-26_p10={np.percentile(seg['24-26'],10):.4f} seg24-26_p90={np.percentile(seg['24-26'],90):.4f} "
                  + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
                  + f" weekly_t_self_med={np.median(wt):.2f} vsEW_t_med={np.median(wte):.2f} entries_med={np.median(ent):.1f} closed_med={np.median(closed):.1f} "
                  + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
        print(f"STOPA1315 cost={cost:.3%} triggers_med={np.median(A_trig):.1f} triggers_p10={np.percentile(A_trig,10):.1f} triggers_p90={np.percentile(A_trig,90):.1f} "
              f"triggers_min={min(A_trig)} triggers_max={max(A_trig)} stopped_days_med={np.median(A_stop):.1f} stopped_gateopen_days_med={np.median(A_stop_gate):.1f} "
              f"pair_weekly_diff_t_med={np.median(pair_wt):.2f} pair_weekly_diff_t_p10={np.percentile(pair_wt,10):.2f} pair_weekly_diff_t_p90={np.percentile(pair_wt,90):.2f} "
              f"dterm_med={np.median(A_eqs[:,-1]-anch_eqs[:,-1]):+.4f} seeds_beat_anchor={int((A_eqs[:,-1]>anch_eqs[:,-1]).sum())}/30")

    R5 = real[0.005]
    anch_eqs, A_eqs = R5['anch'], R5['A']
    anch_term, A_term = anch_eqs[:, -1], A_eqs[:, -1]
    real_dec = []
    for sd in range(30):
        d = np.diff(np.log(A_eqs[sd])) - np.diff(np.log(anch_eqs[sd]))
        real_dec.append(decompose(d, a, R5['triggers'][sd], R5['stopped'][sd], ret_yrs, gate_ret))
    comp = {part: np.array([x[part] for x in real_dec]) for part in ('stop', 'post', 'rest', 'total')}
    post_real = comp['post']; k_real = np.array(R5['trig'], float)
    for part in ('stop', 'post', 'rest', 'total'):
        v = comp[part]
        print(f"REAL1315 {part} med={np.median(v):+.4f} mean={v.mean():+.4f} q10={np.percentile(v,10):+.4f} q90={np.percentile(v,90):+.4f} "
              f"share_pos={(v>0).mean():.4f} min={v.min():+.4f} max={v.max():+.4f}")
    print(f"REAL1315 post_per_trigger med={np.median(post_real/k_real):+.4f} post_ret_days_med={np.median([x['n_post_ret'] for x in real_dec]):.1f} "
          f"post_ret_days_min={min(x['n_post_ret'] for x in real_dec)} post_ret_days_max={max(x['n_post_ret'] for x in real_dec)} "
          f"stop_ret_days_med={np.median([x['n_stop_ret'] for x in real_dec]):.1f} k_med={np.median(k_real):.1f} k_min={int(k_real.min())} k_max={int(k_real.max())} "
          + " ".join(f"post_yr{y}_med={np.median([x['post_yr'][y] for x in real_dec]):+.4f}" for y in range(2021, 2027)))
    # identity: total == log(A_term/anchor_term same seed)
    ident = np.max(np.abs(comp['total'] - np.log(A_term / anch_term)))
    print(f"IDENT1315 real max|total-log(A_term/anchor_term)|={ident:.3e}")
    assert ident < 1e-9
    assert abs(np.median(anch_term) - 1.9978) < 5e-5
    assert abs(np.median(A_term) - 2.4721) < 5e-5
    assert np.median(k_real) == 19.0
    assert abs(np.median(post_real) - 0.1677) < 5e-5
    assert abs(np.median(comp['stop']) - (-0.0227)) < 5e-5
    assert abs(np.median(comp['total']) - 0.2321) < 5e-5
    assert int((post_real > 0).sum()) == 29
    print("ANCHOR1315 asserted vs 1285/1295: anchor_term_med=1.9978 A_term_med=2.4721 triggers_med=19 post10_med=+0.1677 stop_med=-0.0227 total_med=+0.2321 post_share_pos=29/30; none seed0 verbatim vs helper981 all costs; weekly vectorized == weekly_log seed0")
    # real 30-seed pair dependence (descriptive, same history)
    vt = np.var(comp['total'], ddof=1)
    print(f"REALJOINT1315 n=30 corr_term_post={corr(A_term, post_real):.4f} spearman_term_post={spear(A_term, post_real):.4f} "
          f"corr_total_post={corr(comp['total'], post_real):.4f} corr_total_stop={corr(comp['total'], comp['stop']):.4f} corr_total_rest={corr(comp['total'], comp['rest']):.4f} "
          f"corr_post_stop={corr(post_real, comp['stop']):.4f} corr_post_rest={corr(post_real, comp['rest']):.4f} "
          f"var_total={vt:.4f} cov_share_post={np.cov(post_real, comp['total'], ddof=1)[0,1]/vt:.4f} "
          f"cov_share_stop={np.cov(comp['stop'], comp['total'], ddof=1)[0,1]/vt:.4f} cov_share_rest={np.cov(comp['rest'], comp['total'], ddof=1)[0,1]/vt:.4f} "
          f"var_post_over_var_total={np.var(post_real, ddof=1)/vt:.4f} (30 seeds share one history: descriptive only)")


    # ---- 1305 real rest constitution (descriptive, anchor) ----
    rest_yr_real = {y: np.array([x['rest_yr'][y] for x in real_dec]) for y in range(2021, 2027)}
    rest_seg_real = {'21-23': sum(rest_yr_real[y] for y in (2021,2022,2023)),
                     '24-26': sum(rest_yr_real[y] for y in (2024,2025,2026))}
    rest_gate_real = {'gate': np.array([x['rest_gate'] for x in real_dec]),
                      'nogate': np.array([x['rest_nogate'] for x in real_dec])}
    assert abs(np.median(comp['rest']) - 0.0703) < 5e-5
    print(f"REALREST1315 rest med={np.median(comp['rest']):+.4f} mean={comp['rest'].mean():+.4f} "
          f"n_rest_ret_med={np.median([x['n_rest_ret'] for x in real_dec]):.1f} "
          f"n_rest_gate_med={np.median([x['n_rest_gate'] for x in real_dec]):.1f} "
          f"n_rest_nogate_med={np.median([x['n_rest_nogate'] for x in real_dec]):.1f} "
          f"share_of_ret_days={np.median([x['n_rest_ret'] for x in real_dec])/(b-a):.4f}")
    for y in range(2021, 2027):
        v = rest_yr_real[y]
        print(f"REALREST1315 yr{y} med={np.median(v):+.4f} mean={v.mean():+.4f} q10={np.percentile(v,10):+.4f} q90={np.percentile(v,90):+.4f} share_pos={(v>0).mean():.4f} min={v.min():+.4f} max={v.max():+.4f}")
    for nm, v in list(rest_seg_real.items()) + list(rest_gate_real.items()):
        print(f"REALREST1315 {nm} med={np.median(v):+.4f} mean={v.mean():+.4f} q10={np.percentile(v,10):+.4f} q90={np.percentile(v,90):+.4f} share_pos={(v>0).mean():.4f} min={v.min():+.4f} max={v.max():+.4f}")
    vt_r = np.var(comp['total'], ddof=1)
    for nm, v in [('rest', comp['rest'])] + [(f'yr{y}', rest_yr_real[y]) for y in range(2021,2027)] + list(rest_seg_real.items()) + list(rest_gate_real.items()):
        print(f"REALRESTCOV1315 {nm} cov_share_vs_total={np.cov(v, comp['total'], ddof=1)[0,1]/vt_r:.4f} var_over_var_total={np.var(v, ddof=1)/vt_r:.4f} corr_vs_total={corr(v, comp['total']):.4f} corr_vs_rest={corr(v, comp['rest']):.4f} (30 seeds one history, descriptive)")


    # ---- 1315 real 2026 rest: months / trigger-recency / concentration ----
    real26 = []
    for sd in range(30):
        d = np.diff(np.log(A_eqs[sd])) - np.diff(np.log(anch_eqs[sd]))
        dec26 = decompose26(d, a, R5['triggers'][sd], R5['stopped'][sd], ret_yrs, ret_mos, gate_ret, p.days)
        assert abs(dec26['rest26'] - real_dec[sd]['rest_yr'][2026]) < 1e-9
        real26.append(dec26)
    assert abs(np.mean([x['rest26'] for x in real26]) - 0.1219) < 5e-5
    assert abs(np.median([x['rest26'] for x in real26]) - 0.0881) < 5e-5
    R26 = dict(
        monthly=np.array([x['monthly'] for x in real26]),
        buckets=np.array([x['buckets'] for x in real26]),
        n_buck=np.array([x['n_buck'] for x in real26], float),
        n_rest_mo=np.array([x['n_rest_mo'] for x in real26], float),
        start_mo=np.array([x['start_mo'] for x in real26], float),
        n_start26=np.array([x['n_start26'] for x in real26], float),
        n_rest26=np.array([x['n_rest26'] for x in real26], float),
        n_stop26=np.array([x['n_stop26'] for x in real26], float),
        n_post26=np.array([x['n_post26'] for x in real26], float),
        gate=np.array([x['rest26_gate'] for x in real26]),
        nogate=np.array([x['rest26_nogate'] for x in real26]),
        n_gate=np.array([x['n_rest26_gate'] for x in real26], float),
        rest26=np.array([x['rest26'] for x in real26]),
    )
    print(f"REAL26_1315 rest26 med={np.median(R26['rest26']):+.4f} mean={R26['rest26'].mean():+.4f} "
          f"share_pos={(R26['rest26']>0).mean():.4f} n_ret26={real26[0]['n_ret26']} "
          f"n_rest26_med={np.median(R26['n_rest26']):.1f} n_stop26_med={np.median(R26['n_stop26']):.1f} "
          f"n_post26_med={np.median(R26['n_post26']):.1f} n_rest26_gate_med={np.median(R26['n_gate']):.1f} "
          f"triggers_starting_2026_med={np.median(R26['n_start26']):.1f} mean={R26['n_start26'].mean():.4f} "
          f"min={int(R26['n_start26'].min())} max={int(R26['n_start26'].max())} "
          f"corr_rest26_nstart26={corr(R26['rest26'], R26['n_start26']):.4f} "
          f"corr_rest26_nrest26={corr(R26['rest26'], R26['n_rest26']):.4f} (30 seeds one history, descriptive)")
    for m in range(12):
        v = R26['monthly'][:, m]
        print(f"REAL26MO1315 2026-{m+1:02d} med={np.median(v):+.4f} mean={v.mean():+.4f} q10={np.percentile(v,10):+.4f} "
              f"q90={np.percentile(v,90):+.4f} share_pos={(v>0).mean():.4f} min={v.min():+.4f} max={v.max():+.4f} "
              f"n_rest_days_med={np.median(R26['n_rest_mo'][:, m]):.1f} triggers_starting_mean_per_seed={R26['start_mo'][:, m].mean():.4f} "
              f"triggers_starting_pooled30={int(R26['start_mo'][:, m].sum())}")
    for bk in range(5):
        v = R26['buckets'][:, bk]
        print(f"REAL26BUCK1315 {BUCKETS26[bk]} med={np.median(v):+.4f} mean={v.mean():+.4f} q10={np.percentile(v,10):+.4f} "
              f"q90={np.percentile(v,90):+.4f} share_pos={(v>0).mean():.4f} min={v.min():+.4f} max={v.max():+.4f} "
              f"n_rest_days_med={np.median(R26['n_buck'][:, bk]):.1f} n_rest_days_mean={R26['n_buck'][:, bk].mean():.4f}")
    for nm, v in (('gate', R26['gate']), ('nogate', R26['nogate'])):
        print(f"REAL26GATE1315 {nm} med={np.median(v):+.4f} mean={v.mean():+.4f} q10={np.percentile(v,10):+.4f} "
              f"q90={np.percentile(v,90):+.4f} share_pos={(v>0).mean():.4f}")
    mm = R26['monthly'].mean(axis=0)
    pos_mm = mm[mm > 0].sum(); neg_mm = mm[mm < 0].sum()
    srt = np.sort(mm)[::-1]
    hhi_mm = float(((np.abs(mm) / np.abs(mm).sum()) ** 2).sum())
    print(f"REAL26CONC1315 monthly_means_sum={mm.sum():+.4f} pos_months_sum={pos_mm:+.4f} neg_months_sum={neg_mm:+.4f} "
          f"n_pos_months_mean={int((mm>0).sum())}/12 max_month_mean={mm.max():+.4f} argmax=2026-{int(mm.argmax())+1:02d} "
          f"min_month_mean={mm.min():+.4f} argmin=2026-{int(mm.argmin())+1:02d} "
          f"top1_share_of_pos={srt[0]/pos_mm:.4f} top2_share_of_pos={srt[:2].sum()/pos_mm:.4f} "
          f"top3_share_of_pos={srt[:3].sum()/pos_mm:.4f} top1_over_total_mean={srt[0]/mm.sum():.4f} "
          f"hhi_abs_monthly_means={hhi_mm:.4f} eff_months={1.0/hhi_mm:.4f}")
    R26conc = conc_metrics(R26['monthly'])
    for nm, v in R26conc.items():
        print(f"REAL26CONC1315 per_seed_{nm} med={np.nanmedian(v):.4f} mean={np.nanmean(v):.4f} "
              f"q10={np.nanpercentile(v,10):.4f} q90={np.nanpercentile(v,90):.4f}")
    argmax_mo = R26['monthly'].argmax(axis=1)
    print("REAL26CONC1315 per_seed_argmax_month_counts " +
          " ".join(f"2026-{m+1:02d}={int((argmax_mo==m).sum())}" for m in range(12)) + " (of 30 seeds)")

    # ---- 1315 NEW: Jan/Feb/Sep rest distance-to-trigger + stop-avoided ----
    assert abs(R26['monthly'][:, 0].mean() - 0.0401) < 5e-5
    assert abs(R26['monthly'][:, 1].mean() - 0.0341) < 5e-5
    assert abs(R26['monthly'][:, 8].mean() - 0.0337) < 5e-5
    assert abs(R26['n_start26'].mean() - 1.7000) < 5e-5
    print("ANCHOR1315 asserted vs 1310: Jan/Feb/Sep rest monthly means +0.0401/+0.0341/+0.0337, 2026 triggers mean 1.7000, rest2026 mean +0.1219/med +0.0881 (above)")
    NEXT_BUCKETS = ("next1-10", "next11-20", "next21-50", "next51-100", "next101+", "nextNone")
    for mo in (1, 2, 9):
        rows = []  # (seed, t, d, dist_prev or -1, dist_next or -1, prior_trig_month or '')
        for sd in range(30):
            d = np.diff(np.log(A_eqs[sd])) - np.diff(np.log(anch_eqs[sd]))
            trig = np.array(sorted(R5['triggers'][sd]), dtype=int)
            stopped_set = set(R5['stopped'][sd])
            post_set = set()
            for tg in R5['triggers'][sd]:
                for u in range(tg + 10, tg + 20): post_set.add(u)
            post_set -= stopped_set
            for i in np.where((ret_yrs == 2026) & (ret_mos == mo))[0]:
                t = a + 1 + int(i)
                if t in stopped_set or t in post_set: continue
                j = int(np.searchsorted(trig, t, side="right")) - 1
                if j >= 0:
                    dist_prev = t - int(trig[j]); assert dist_prev >= 20
                    prior_mo = p.days[int(trig[j])][:7]
                else:
                    dist_prev = -1; prior_mo = ""
                k2 = int(np.searchsorted(trig, t, side="left"))
                dist_next = int(trig[k2]) - t if k2 < len(trig) else -1
                rows.append((sd, t, float(d[i]), dist_prev, dist_next, prior_mo))
        gain_pool = sum(r[2] for r in rows)
        assert abs(gain_pool / 30.0 - R26['monthly'][:, mo - 1].mean()) < 1e-9
        assert len(rows) == int(R26['n_rest_mo'][:, mo - 1].sum())
        dp = np.array([r[3] for r in rows], float); dn = np.array([r[4] for r in rows], float)
        dpv = dp[dp >= 0]; dnv = dn[dn >= 0]
        nearest = np.array([min([x for x in (r[3], r[4]) if x >= 0], default=-1) for r in rows], float)
        nv = nearest[nearest >= 0]
        def qs(v):
            if len(v) == 0: return "n=0"
            return (f"n={len(v)} min={v.min():.0f} q10={np.percentile(v,10):.1f} q25={np.percentile(v,25):.1f} "
                    f"med={np.median(v):.1f} mean={v.mean():.2f} q75={np.percentile(v,75):.1f} q90={np.percentile(v,90):.1f} max={v.max():.0f}")
        # per-seed median dist_prev distribution
        seed_med_dp = []
        for sd in range(30):
            v = [r[3] for r in rows if r[0] == sd and r[3] >= 0]
            if v: seed_med_dp.append(float(np.median(v)))
        share_nearest_next = float(np.mean([(r[4] >= 0 and (r[3] < 0 or r[4] < r[3])) for r in rows]))
        print(f"CHAIN1315 2026-{mo:02d} rest_seed_days={len(rows)} rest_days_per_seed_mean={len(rows)/30:.4f} "
              f"gain_mean_per_seed={gain_pool/30:+.4f} gain_med_per_seed={np.median(R26['monthly'][:, mo-1]):+.4f} "
              f"share_pos_seeds={(R26['monthly'][:, mo-1]>0).mean():.4f} gain_per_rest_seed_day={gain_pool/len(rows):+.5f}")
        print(f"CHAIN1315 2026-{mo:02d} dist_prev_trading_days {qs(dpv)} share_none={(dp<0).mean():.4f} "
              f"per_seed_median_dist_prev_med={np.median(seed_med_dp):.1f} per_seed_median_min={min(seed_med_dp):.1f} per_seed_median_max={max(seed_med_dp):.1f}")
        print(f"CHAIN1315 2026-{mo:02d} dist_next_trading_days {qs(dnv)} share_none={(dn<0).mean():.4f}")
        print(f"CHAIN1315 2026-{mo:02d} dist_nearest_trigger {qs(nv)} share_nearest_is_next={share_nearest_next:.4f}")
        # prior-trigger buckets (1310 buckets)
        for bk, lab in enumerate(BUCKETS26):
            sel = [r for r in rows if (bk == 4 and r[3] < 0) or (bk == 0 and 20 <= r[3] <= 29) or
                   (bk == 1 and 30 <= r[3] <= 49) or (bk == 2 and 50 <= r[3] <= 99) or (bk == 3 and r[3] >= 100)]
            g = sum(r[2] for r in sel)
            print(f"CHAINBUCK1315 2026-{mo:02d} {lab} seed_days={len(sel)} days_per_seed_mean={len(sel)/30:.4f} "
                  f"day_share={len(sel)/len(rows):.4f} gain_mean_per_seed={g/30:+.4f} "
                  f"gain_share_of_month_mean={(g/gain_pool if gain_pool != 0 else float('nan')):.4f} "
                  f"gain_per_seed_day={(g/len(sel) if sel else 0.0):+.5f} pos_seed_days_share={(np.mean([r[2]>0 for r in sel]) if sel else 0.0):.4f}")
        for bk, lab in enumerate(NEXT_BUCKETS):
            sel = [r for r in rows if (bk == 5 and r[4] < 0) or (bk == 0 and 1 <= r[4] <= 10) or
                   (bk == 1 and 11 <= r[4] <= 20) or (bk == 2 and 21 <= r[4] <= 50) or
                   (bk == 3 and 51 <= r[4] <= 100) or (bk == 4 and r[4] >= 101)]
            g = sum(r[2] for r in sel)
            print(f"CHAINNEXT1315 2026-{mo:02d} {lab} seed_days={len(sel)} days_per_seed_mean={len(sel)/30:.4f} "
                  f"day_share={len(sel)/len(rows):.4f} gain_mean_per_seed={g/30:+.4f} "
                  f"gain_share_of_month_mean={(g/gain_pool if gain_pool != 0 else float('nan')):.4f} "
                  f"gain_per_seed_day={(g/len(sel) if sel else 0.0):+.5f}")
        # prior trigger calendar month composition
        from collections import defaultdict
        agg = defaultdict(lambda: [0, 0.0])
        for r in rows:
            agg[r[5] or "none"][0] += 1; agg[r[5] or "none"][1] += r[2]
        for pm in sorted(agg, key=lambda x: -agg[x][0]):
            cnt, g = agg[pm]
            print(f"CHAINPRIOR1315 2026-{mo:02d} prior_trigger_month={pm} seed_days={cnt} day_share={cnt/len(rows):.4f} "
                  f"gain_mean_per_seed={g/30:+.4f} gain_share_of_month_mean={(g/gain_pool if gain_pool != 0 else float('nan')):.4f}")
    # 2026 stop/post/rest monthly daily log-ratio (all months, mean per seed)
    seg_mo = {seg: np.zeros((30, 12)) for seg in ("stop", "post", "rest")}
    seg_n = {seg: np.zeros((30, 12)) for seg in ("stop", "post", "rest")}
    for sd in range(30):
        d = np.diff(np.log(A_eqs[sd])) - np.diff(np.log(anch_eqs[sd]))
        stopped_set = set(R5['stopped'][sd]); post_set = set()
        for tg in R5['triggers'][sd]:
            for u in range(tg + 10, tg + 20): post_set.add(u)
        post_set -= stopped_set
        for i in np.where(ret_yrs == 2026)[0]:
            t = a + 1 + int(i); m = int(ret_mos[i]) - 1
            seg = "stop" if t in stopped_set else "post" if t in post_set else "rest"
            seg_mo[seg][sd, m] += d[i]; seg_n[seg][sd, m] += 1
    for m in range(12):
        print(f"SEGMO1315 2026-{m+1:02d} stop_mean={seg_mo['stop'][:, m].mean():+.4f} stop_days_mean={seg_n['stop'][:, m].mean():.4f} "
              f"post_mean={seg_mo['post'][:, m].mean():+.4f} post_days_mean={seg_n['post'][:, m].mean():.4f} "
              f"rest_mean={seg_mo['rest'][:, m].mean():+.4f} rest_days_mean={seg_n['rest'][:, m].mean():.4f} "
              f"total_mean={(seg_mo['stop'][:, m]+seg_mo['post'][:, m]+seg_mo['rest'][:, m]).mean():+.4f}")
    assert np.allclose(seg_mo['rest'], R26['monthly'])
    # stop-avoided anchor trades + entered-month trade composition
    def trade_stats(tag, trades):
        # trades: list of (seed, ent, exit, r, entcap)
        if not trades:
            print(f"AVOID1315 {tag} n_seed_trades=0 per_seed_mean=0.0000")
            return
        net = np.array([x[3] - 0.005 for x in trades])
        capw = np.array([x[4] * (x[3] - 0.005) for x in trades])
        per_seed_n = np.array([sum(1 for x in trades if x[0] == sd) for sd in range(30)], float)
        per_seed_capw = np.array([sum(x[4] * (x[3] - 0.005) for x in trades if x[0] == sd) for sd in range(30)])
        print(f"AVOID1315 {tag} n_seed_trades={len(trades)} per_seed_mean={per_seed_n.mean():.4f} per_seed_med={np.median(per_seed_n):.1f} "
              f"net_mean={net.mean():+.4f} net_med={np.median(net):+.4f} net_q10={np.percentile(net,10):+.4f} net_q90={np.percentile(net,90):+.4f} "
              f"share_pos={(net>0).mean():.4f} sum_net_per_seed_mean={net.sum()/30:+.4f} capw_sum_per_seed_mean={per_seed_capw.mean():+.4f} "
              f"capw_sum_per_seed_med={np.median(per_seed_capw):+.4f}")
    avoided_all, avoided_26 = [], []
    anch_entered = {mo: [] for mo in (1, 2, 9)}; A_entered = {mo: [] for mo in (1, 2, 9)}
    anch_26_all, A_26_all = [], []
    from collections import defaultdict as _dd
    avoided_by_trigmo = _dd(list); avoided_by_entrymo26 = _dd(list)
    for sd in range(30):
        stopped_set = set(R5['stopped'][sd])
        trig_of_day = {}
        for tg in R5['triggers'][sd]:
            for u in range(tg, tg + 10): trig_of_day[u] = tg
        for (ent, ex, i, r, entcap) in R5['anch_trades'][sd]:
            rec = (sd, ent, ex, r, entcap); ed = p.days[ent]
            if ent in stopped_set:
                avoided_all.append(rec)
                if ed[:4] == "2026":
                    avoided_26.append(rec)
                    avoided_by_trigmo[p.days[trig_of_day[ent]][:7]].append(rec)
                    avoided_by_entrymo26[ed[:7]].append(rec)
            if ed[:4] == "2026":
                anch_26_all.append(rec)
                if int(ed[5:7]) in anch_entered: anch_entered[int(ed[5:7])].append(rec)
        for (ent, ex, i, r, entcap) in R5['trades'][sd]:
            rec = (sd, ent, ex, r, entcap); ed = p.days[ent]
            if ed[:4] == "2026":
                A_26_all.append(rec)
                if int(ed[5:7]) in A_entered: A_entered[int(ed[5:7])].append(rec)
    trade_stats("avoided_anchor_entry_in_stop_all_period", avoided_all)
    trade_stats("avoided_anchor_entry_in_stop_2026", avoided_26)
    for pm in sorted(avoided_by_trigmo):
        trade_stats(f"avoided_2026_by_trigger_month_{pm}", avoided_by_trigmo[pm])
    for pm in sorted(avoided_by_entrymo26):
        trade_stats(f"avoided_2026_by_entry_month_{pm}", avoided_by_entrymo26[pm])
    for mo in (1, 2, 9):
        trade_stats(f"avoided_2026_entry_month_{mo:02d}", avoided_by_entrymo26.get(f"2026-{mo:02d}", []))
        trade_stats(f"anchor_trades_entered_2026-{mo:02d}", anch_entered[mo])
        trade_stats(f"A_trades_entered_2026-{mo:02d}", A_entered[mo])
    trade_stats("anchor_trades_entered_2026_all", anch_26_all)
    trade_stats("A_trades_entered_2026_all", A_26_all)
    print(f"AVOID1315 note paths diverge before stop windows; avoided set is same-seed anchor entries inside (a) stop entry-days, descriptive not isolated counterfactual; net=r-0.005 per closed trade, capw=entcap*net")

    blocked0 = np.zeros(p.T, bool)
    eqp0, _, _, _ = run_placebo(p, a, b, 0.005, 0, blocked0, cand_lists)
    assert np.array_equal(eqp0, anch_eqs[0])
    blockedA = np.zeros(p.T, bool)
    for t in R5['stopped'][0]: blockedA[t] = True
    eqpA, _, _, _ = run_placebo(p, a, b, 0.005, 0, blockedA, cand_lists)
    assert np.array_equal(eqpA, A_eqs[0])
    print("ENGINE1315 placebo empty-blocked == anchor seed0, placebo (a)-stopped-set == (a) seed0 (asserted verbatim)")

    anch_w = weekly_mat(anch_eqs)
    A_med = float(np.median(A_term)); post_med = float(np.median(post_real))
    seg_masks = (ret_yrs <= 2023, ret_yrs >= 2024)

    def run_family(name, R, draw_fn):
        P = {k2: np.zeros((30, R)) for k2 in
             ('post', 'stop', 'rest', 'total', 'term', 'ent', 'closed',
              'stop_gate', 'start_gate_n', 'n_post_ret', 'n_stop_ret',
              'n_rest_ret', 'n_rest_gate', 'rest_gate', 'rest_nogate')}
        P['rest_yr'] = np.zeros((30, R, 6))
        P['rest26_mo'] = np.zeros((30, R, 12)); P['rest26_buck'] = np.zeros((30, R, 5))
        for k3 in ('n_start26', 'n_rest26', 'n_stop26', 'n_post26', 'rest26_gate', 'rest26_nogate'):
            P[k3] = np.zeros((30, R))
        start_mo_agg = np.zeros(12)
        eqs_all = np.zeros((30 * R, b - a + 1))
        attempts = []
        for sd in range(30):
            k = int(k_real[sd])
            d_anch = np.diff(np.log(anch_eqs[sd]))
            for rep in range(R):
                starts, att = draw_fn(sd, rep, k); attempts.append(att)
                blocked = np.zeros(p.T, bool)
                for s in starts: blocked[s:s+10] = True
                eq, ncl, ent, sdays = run_placebo(p, a, b, 0.005, sd, blocked, cand_lists)
                assert len(sdays) == 10 * k
                eqs_all[sd * R + rep] = eq
                d = np.diff(np.log(eq)) - d_anch
                dec = decompose(d, a, starts, sdays, ret_yrs, gate_ret)
                for part in ('post', 'stop', 'rest', 'total'):
                    P[part][sd, rep] = dec[part]
                P['term'][sd, rep] = eq[-1]
                P['ent'][sd, rep] = len(ent); P['closed'][sd, rep] = ncl
                P['stop_gate'][sd, rep] = sum(1 for t in sdays if p.above[t-1])
                P['start_gate_n'][sd, rep] = sum(1 for t in starts if p.above[t-1])
                P['n_post_ret'][sd, rep] = dec['n_post_ret']
                P['n_stop_ret'][sd, rep] = dec['n_stop_ret']
                P['n_rest_ret'][sd, rep] = dec['n_rest_ret']
                P['n_rest_gate'][sd, rep] = dec['n_rest_gate']
                P['rest_gate'][sd, rep] = dec['rest_gate']
                P['rest_nogate'][sd, rep] = dec['rest_nogate']
                for yi, y in enumerate(range(2021, 2027)):
                    P['rest_yr'][sd, rep, yi] = dec['rest_yr'][y]
                dec26 = decompose26(d, a, starts, sdays, ret_yrs, ret_mos, gate_ret, p.days)
                assert abs(dec26['rest26'] - dec['rest_yr'][2026]) < 1e-9
                P['rest26_mo'][sd, rep] = dec26['monthly']
                P['rest26_buck'][sd, rep] = dec26['buckets']
                P['n_start26'][sd, rep] = dec26['n_start26']
                P['n_rest26'][sd, rep] = dec26['n_rest26']
                P['n_stop26'][sd, rep] = dec26['n_stop26']
                P['n_post26'][sd, rep] = dec26['n_post26']
                P['rest26_gate'][sd, rep] = dec26['rest26_gate']
                P['rest26_nogate'][sd, rep] = dec26['rest26_nogate']
                start_mo_agg += dec26['start_mo']
        # identity on every path: total == log(term/anchor_term same seed)
        ident_f = np.max(np.abs(P['total'] - np.log(P['term'] / anch_term[:, None])))
        assert ident_f < 1e-9, ident_f
        # batch curve stats
        lr = np.diff(np.log(eqs_all), axis=1)
        seg1 = np.exp(lr[:, seg_masks[0]].sum(axis=1)); seg2 = np.exp(lr[:, seg_masks[1]].sum(axis=1))
        yr_med = {y: float(np.median(np.exp(lr[:, ret_yrs == y].sum(axis=1)))) for y in range(2021, 2027)}
        run_max = np.maximum.accumulate(eqs_all, axis=1)
        mdd_all = (eqs_all / run_max - 1).min(axis=1)
        wm = weekly_mat(eqs_all)
        wt = weekly_t_mat(wm); wt_ew = weekly_t_mat(wm - ew_wv)
        anch_w_rep = np.repeat(anch_w, R, axis=0)
        pair_wt = weekly_t_mat(wm - anch_w_rep)
        del eqs_all, lr, wm, run_max
        term, post, total = P['term'], P['post'], P['total']
        print(f"PLACEBO1315 {name} reps_per_seed={R} paths={30*R} k_med={np.median(k_real):.1f} stopped_days_per_path=10k_exact "
              f"n_stop_ret_med={np.median(P['n_stop_ret']):.1f} n_post_ret_med={np.median(P['n_post_ret']):.1f} n_post_ret_min={int(P['n_post_ret'].min())} n_post_ret_max={int(P['n_post_ret'].max())} "
              f"start_gateopen_share_pooled={P['start_gate_n'].sum()/(k_real.sum()*R):.4f} stopped_gateopen_days_med={np.median(P['stop_gate']):.1f} "
              f"stopped_gateopen_p10={np.percentile(P['stop_gate'],10):.1f} stopped_gateopen_p90={np.percentile(P['stop_gate'],90):.1f} "
              f"(real_stopped_gateopen_med={np.median(R5['stop_gate']):.1f}) entries_med={np.median(P['ent']):.1f} entries_p10={np.percentile(P['ent'],10):.1f} "
              f"entries_p90={np.percentile(P['ent'],90):.1f} closed_med={np.median(P['closed']):.1f} draw_attempts_mean={np.mean(attempts):.2f} attempts_max={max(attempts)} "
              f"max_ident_err={ident_f:.3e}")
        print(f"DIST1315 {name}_term pooled_n={term.size} mean={term.mean():.4f} sd={term.std(ddof=1):.4f} min={term.min():.4f} max={term.max():.4f} {q(term)} "
              f"share_ge2={(term>=2).mean():.4f} share_ge_Amed={(term>=A_med).mean():.4f}")
        for part in ('post', 'stop', 'rest', 'total'):
            v = P[part].ravel(); rv = comp[part]
            print(f"DIST1315 {name}_{part} pooled_n={v.size} mean={v.mean():+.4f} sd={v.std(ddof=1):.4f} min={v.min():+.4f} max={v.max():+.4f} {q(v, signed=True)} "
                  f"share_pos={(v>0).mean():.4f} share_ge_real_median={(v>=np.median(rv)).mean():.4f} real_median={np.median(rv):+.4f}")
        print(f"DIST1315 {name}_curve mdd_pooled_med={np.median(mdd_all):.4f} mdd_q10={np.percentile(mdd_all,10):.4f} mdd_q90={np.percentile(mdd_all,90):.4f} "
              f"seg21-23_pooled_med={np.median(seg1):.4f} seg21-23_q10={np.percentile(seg1,10):.4f} seg21-23_q90={np.percentile(seg1,90):.4f} "
              f"seg24-26_pooled_med={np.median(seg2):.4f} seg24-26_q10={np.percentile(seg2,10):.4f} seg24-26_q90={np.percentile(seg2,90):.4f} "
              + " ".join(f"yr{y}_pooled_med={yr_med[y]:.4f}" for y in range(2021, 2027))
              + f" weekly_t_self_pooled_med={np.median(wt):.2f} weekly_t_q10={np.percentile(wt,10):.2f} weekly_t_q90={np.percentile(wt,90):.2f} "
              f"vsEW_pooled_med={np.median(wt_ew):.2f} pair_vs_anchor_t_pooled_med={np.median(pair_wt):.2f} "
              f"pair_q10={np.percentile(pair_wt,10):.2f} pair_q90={np.percentile(pair_wt,90):.2f} pair_share_pos={(pair_wt>0).mean():.4f}")
        # marginal locations (one must replicate its anchor item exactly)
        for stat, mat, obs in (('term', term, A_med), ('post', post, post_med)):
            pcts, ps = [], []
            real_vec = A_term if stat == 'term' else post_real
            for sd in range(30):
                pct, pv = locate(real_vec[sd], mat[sd]); pcts.append(pct); ps.append(pv)
            pcts = np.array(pcts); ps = np.array(ps)
            pct_pool, p_pool = locate(obs, mat.ravel())
            print(f"LOCATE1315 {name}_{stat} obs_median={obs:+.4f} pooled_percentile={pct_pool:.2f} pooled_addone_p={p_pool:.4f} "
                  f"placebo_ge_obs_count={int((mat>=obs).sum())}/{mat.size} per_seed_percentile_med={np.median(pcts):.2f} "
                  f"pct_p10={np.percentile(pcts,10):.2f} pct_p90={np.percentile(pcts,90):.2f} per_seed_p_med={np.median(ps):.4f} "
                  f"seeds_p_le_0.05={int((ps<=0.05).sum())}/30 seeds_percentile_le_50={int((pcts<=50).sum())}/30")
        # ---- joint same-path ----
        tf, pf, totf = term.ravel(), post.ravel(), total.ravel()
        sf, rf = P['stop'].ravel(), P['rest'].ravel()
        vt_f = np.var(totf, ddof=1)
        print(f"JOINT1315 {name}_corr corr_term_post={corr(tf, pf):.4f} spearman_term_post={spear(tf, pf):.4f} "
              f"corr_logterm_post={corr(np.log(tf), pf):.4f} corr_total_post={corr(totf, pf):.4f} "
              f"corr_total_stop={corr(totf, sf):.4f} corr_total_rest={corr(totf, rf):.4f} "
              f"corr_post_stop={corr(pf, sf):.4f} corr_post_rest={corr(pf, rf):.4f} corr_stop_rest={corr(sf, rf):.4f}")
        print(f"JOINT1315 {name}_covshare var_total={vt_f:.4f} var_post={np.var(pf, ddof=1):.4f} var_stop={np.var(sf, ddof=1):.4f} var_rest={np.var(rf, ddof=1):.4f} "
              f"cov_share_post={np.cov(pf, totf, ddof=1)[0,1]/vt_f:.4f} cov_share_stop={np.cov(sf, totf, ddof=1)[0,1]/vt_f:.4f} "
              f"cov_share_rest={np.cov(rf, totf, ddof=1)[0,1]/vt_f:.4f} var_post_over_var_total={np.var(pf, ddof=1)/vt_f:.4f} "
              f"slope_total_on_post={np.cov(pf, totf, ddof=1)[0,1]/np.var(pf, ddof=1):.4f} r2_total_post={corr(totf, pf)**2:.4f}")
        ge_t = tf >= A_med; ge_p = pf >= post_med
        both = int((ge_t & ge_p).sum()); t_only = int((ge_t & ~ge_p).sum())
        p_only = int((~ge_t & ge_p).sum()); neither = int((~ge_t & ~ge_p).sum())
        n = len(tf); mt, mp = ge_t.mean(), ge_p.mean(); joint = both / n
        indep = mt * mp
        odds = (both * neither) / max(t_only * p_only, 1)
        phi = (both * neither - t_only * p_only) / np.sqrt(max((both+t_only)*(p_only+neither)*(both+p_only)*(t_only+neither), 1))
        print(f"JOINT1315 {name}_exceed_medians n={n} both={both} term_only={t_only} post_only={p_only} neither={neither} "
              f"share_both={joint:.4f} share_term={mt:.4f} share_post={mp:.4f} independence_product={indep:.4f} "
              f"expected_both_count_indep={indep*n:.1f} ratio_joint_over_indep={joint/indep:.4f} "
              f"joint_addone_p={(1+both)/(n+1):.4f} cond_post_ge_given_term_ge={both/max(both+t_only,1):.4f} "
              f"cond_term_ge_given_post_ge={both/max(both+p_only,1):.4f} cond_post_ge_given_term_lt={p_only/max(p_only+neither,1):.4f} "
              f"odds_ratio={odds:.4f} phi={phi:.4f}")
        print(f"JOINT1315 {name}_cond_medians post_med_given_term_ge={np.median(pf[ge_t]):+.4f} post_med_given_term_lt={np.median(pf[~ge_t]):+.4f} "
              f"term_med_given_post_ge={np.median(tf[ge_p]):.4f} term_med_given_post_lt={np.median(tf[~ge_p]):.4f} "
              f"total_med_given_post_ge={np.median(totf[ge_p]):+.4f} total_med_given_post_lt={np.median(totf[~ge_p]):+.4f}")
        # quadrant vs own-family medians
        qt = tf >= np.median(tf); qp = pf >= np.median(pf)
        print(f"JOINT1315 {name}_quadrant_own_medians share_both_above={(qt & qp).mean():.4f} share_term_only={(qt & ~qp).mean():.4f} "
              f"share_post_only={(~qt & qp).mean():.4f} share_neither={(~qt & ~qp).mean():.4f} (independence both=0.2500)")
        # same-seed real pair exceedance
        ge_t_sd = term >= A_term[:, None]; ge_p_sd = post >= post_real[:, None]
        joint_sd_share = (ge_t_sd & ge_p_sd).mean(axis=1)
        indep_sd = ge_t_sd.mean(axis=1) * ge_p_sd.mean(axis=1)
        print(f"JOINT1315 {name}_exceed_same_seed pooled_share_both={(ge_t_sd & ge_p_sd).mean():.4f} "
              f"pooled_share_term={ge_t_sd.mean():.4f} pooled_share_post={ge_p_sd.mean():.4f} "
              f"mean_per_seed_indep_product={indep_sd.mean():.4f} ratio={(ge_t_sd & ge_p_sd).mean()/indep_sd.mean():.4f} "
              f"per_seed_joint_share_med={np.median(joint_sd_share):.4f} p10={np.percentile(joint_sd_share,10):.4f} p90={np.percentile(joint_sd_share,90):.4f} "
              f"per_seed_term_share_med={np.median(ge_t_sd.mean(axis=1)):.4f} per_seed_post_share_med={np.median(ge_p_sd.mean(axis=1)):.4f} "
              f"cond_post_given_term_same_seed={(ge_t_sd & ge_p_sd).sum()/max(ge_t_sd.sum(),1):.4f} "
              f"cond_term_given_post_same_seed={(ge_t_sd & ge_p_sd).sum()/max(ge_p_sd.sum(),1):.4f}")
        # per-seed percentile pair
        pct_t = np.array([locate(A_term[sd], term[sd])[0] for sd in range(30)])
        pct_p = np.array([locate(post_real[sd], post[sd])[0] for sd in range(30)])
        print(f"JOINT1315 {name}_seed_percentile_pair corr_pct_term_pct_post={corr(pct_t, pct_p):.4f} "
              f"spearman={spear(pct_t, pct_p):.4f} pct_term_med={np.median(pct_t):.2f} pct_post_med={np.median(pct_p):.2f} "
              f"seeds_both_pct_ge90={int(((pct_t>=90)&(pct_p>=90)).sum())}/30 seeds_both_pct_ge80={int(((pct_t>=80)&(pct_p>=80)).sum())}/30 "
              f"seeds_term_ge90={int((pct_t>=90).sum())}/30 seeds_post_ge90={int((pct_p>=90).sum())}/30 "
              f"seeds_both_pct_le50={int(((pct_t<=50)&(pct_p<=50)).sum())}/30")
        # ---- 1305 rest constitution + placebo localization (anchor) ----
        pieces = [('rest', P['rest'], comp['rest'])]
        for yi, y in enumerate(range(2021, 2027)):
            pieces.append((f'yr{y}', P['rest_yr'][:, :, yi], rest_yr_real[y]))
        pieces.append(('seg21-23', P['rest_yr'][:, :, :3].sum(axis=2), rest_seg_real['21-23']))
        pieces.append(('seg24-26', P['rest_yr'][:, :, 3:].sum(axis=2), rest_seg_real['24-26']))
        pieces.append(('gate', P['rest_gate'], rest_gate_real['gate']))
        pieces.append(('nogate', P['rest_nogate'], rest_gate_real['nogate']))
        print(f"RESTDAYS1315 {name} n_rest_ret_med={np.median(P['n_rest_ret']):.1f} n_rest_gate_med={np.median(P['n_rest_gate']):.1f} "
              f"n_rest_nogate_med={np.median(P['n_rest_ret']-P['n_rest_gate']):.1f} share_of_ret_days={np.median(P['n_rest_ret'])/(b-a):.4f} "
              f"(real n_rest_med={np.median([x['n_rest_ret'] for x in real_dec]):.1f} gate_med={np.median([x['n_rest_gate'] for x in real_dec]):.1f})")
        cov_sum_yr = 0.0; cov_sum_gate = 0.0
        for nm, mat, rv in pieces:
            v = mat.ravel(); obs = float(np.median(rv))
            pct_pool, p_pool = locate(obs, v)
            pcts = np.array([locate(rv[sd], mat[sd])[0] for sd in range(30)])
            ps = np.array([locate(rv[sd], mat[sd])[1] for sd in range(30)])
            covsh = np.cov(v, totf, ddof=1)[0, 1] / vt_f
            if nm.startswith('yr'): cov_sum_yr += covsh
            if nm in ('gate', 'nogate'): cov_sum_gate += covsh
            print(f"REST1315 {name}_{nm} real_med={obs:+.4f} real_mean={rv.mean():+.4f} placebo_med={np.median(v):+.4f} placebo_mean={v.mean():+.4f} "
                  f"placebo_q10={np.percentile(v,10):+.4f} placebo_q90={np.percentile(v,90):+.4f} placebo_sd={v.std(ddof=1):.4f} "
                  f"pooled_percentile={pct_pool:.2f} pooled_addone_p={p_pool:.4f} ge_count={int((v>=obs).sum())}/{v.size} "
                  f"per_seed_pct_med={np.median(pcts):.2f} per_seed_p_med={np.median(ps):.4f} seeds_p_le_0.05={int((ps<=0.05).sum())}/30 "
                  f"cov_share_vs_total={covsh:.4f} var_over_var_total={np.var(v, ddof=1)/vt_f:.4f} corr_vs_total={corr(v, totf):.4f} corr_vs_rest={corr(v, rf):.4f}")
        rest_covsh = np.cov(rf, totf, ddof=1)[0, 1] / vt_f
        print(f"RESTCOV1315 {name} cov_share_rest={rest_covsh:.4f} sum_yr_cov_shares={cov_sum_yr:.4f} sum_gate_cov_shares={cov_sum_gate:.4f} "
              f"var_rest_over_var_total={np.var(rf, ddof=1)/vt_f:.4f} corr_rest_total={corr(rf, totf):.4f} "
              f"mean_rest={rf.mean():+.4f} mean_total={totf.mean():+.4f} mean_post={pf.mean():+.4f} mean_stop={sf.mean():+.4f}")
        assert abs(cov_sum_yr - rest_covsh) < 1e-9 and abs(cov_sum_gate - rest_covsh) < 1e-9
        if name.startswith('F1285'): assert abs(rest_covsh - 0.5103) < 5e-5, rest_covsh
        if name.startswith('F1295'): assert abs(rest_covsh - 0.6082) < 5e-5, rest_covsh
        # conditional: rest given term exceedance (descriptive constitution of upper tail)
        ge_t2 = tf >= A_med
        print(f"RESTCOND1315 {name} rest_med_given_term_ge_Amed={np.median(rf[ge_t2]):+.4f} rest_med_given_term_lt={np.median(rf[~ge_t2]):+.4f} "
              f"rest_mean_given_term_ge={rf[ge_t2].mean():+.4f} rest_mean_given_term_lt={rf[~ge_t2].mean():+.4f} n_ge={int(ge_t2.sum())}")

        # ---- 1315 2026 rest months / trigger-recency / concentration ----
        rest26_f = P['rest26_mo'].sum(axis=2)
        assert np.allclose(rest26_f, P['rest_yr'][:, :, 5])
        yr26_covsh = np.cov(rest26_f.ravel(), totf, ddof=1)[0, 1] / vt_f
        for nm, mat, rv in (('n_start26', P['n_start26'], R26['n_start26']),
                            ('n_rest26', P['n_rest26'], R26['n_rest26']),
                            ('n_stop26', P['n_stop26'], R26['n_stop26']),
                            ('n_post26', P['n_post26'], R26['n_post26'])):
            v = mat.ravel(); obs = float(np.median(rv))
            pct_pool, p_pool = locate(obs, v)
            print(f"REST26DAYS1315 {name}_{nm} real_med={obs:.1f} real_mean={rv.mean():.4f} placebo_med={np.median(v):.1f} "
                  f"placebo_mean={v.mean():.4f} placebo_q10={np.percentile(v,10):.1f} placebo_q90={np.percentile(v,90):.1f} "
                  f"pooled_percentile_of_real_med={pct_pool:.2f} pooled_addone_p_upper={p_pool:.4f} ge_count={int((v>=obs).sum())}/{v.size}")
        print(f"REST26STARTMO1315 {name} mean_starts_per_path_by_month " +
              " ".join(f"2026-{m+1:02d}={start_mo_agg[m]/(30*R):.4f}" for m in range(12)) +
              " | real_mean_per_seed " +
              " ".join(f"2026-{m+1:02d}={R26['start_mo'][:, m].mean():.4f}" for m in range(12)))
        def piece26(tag, mat, rv):
            v = mat.ravel(); obs = float(np.median(rv))
            pct_pool, p_pool = locate(obs, v)
            pcts = np.array([locate(rv[sd], mat[sd])[0] for sd in range(30)])
            ps = np.array([locate(rv[sd], mat[sd])[1] for sd in range(30)])
            covsh = np.cov(v, totf, ddof=1)[0, 1] / vt_f
            print(f"REST26_1315 {name}_{tag} real_med={obs:+.4f} real_mean={rv.mean():+.4f} placebo_med={np.median(v):+.4f} "
                  f"placebo_mean={v.mean():+.4f} placebo_q10={np.percentile(v,10):+.4f} placebo_q90={np.percentile(v,90):+.4f} "
                  f"placebo_sd={v.std(ddof=1):.4f} pooled_percentile={pct_pool:.2f} pooled_addone_p={p_pool:.4f} "
                  f"ge_count={int((v>=obs).sum())}/{v.size} per_seed_pct_med={np.median(pcts):.2f} per_seed_p_med={np.median(ps):.4f} "
                  f"seeds_p_le_0.05={int((ps<=0.05).sum())}/30 cov_share_vs_total={covsh:.4f} "
                  f"share_of_yr26_cov={covsh/yr26_covsh:.4f} var_over_var_total={np.var(v, ddof=1)/vt_f:.4f} "
                  f"corr_vs_total={corr(v, totf):.4f} corr_vs_rest26={corr(v, rest26_f.ravel()):.4f}")
            return covsh
        cov_mo = sum(piece26(f"mo2026-{m+1:02d}", P['rest26_mo'][:, :, m], R26['monthly'][:, m]) for m in range(12))
        cov_buck = sum(piece26(BUCKETS26[bk], P['rest26_buck'][:, :, bk], R26['buckets'][:, bk]) for bk in range(5))
        cov_gate26 = piece26("gate26", P['rest26_gate'], R26['gate']) + piece26("nogate26", P['rest26_nogate'], R26['nogate'])
        print(f"REST26COV1315 {name} yr26_cov_share_vs_total={yr26_covsh:.4f} sum_month_cov={cov_mo:.4f} "
              f"sum_bucket_cov={cov_buck:.4f} sum_gate_cov={cov_gate26:.4f} "
              f"corr_rest26_nstart26_placebo={corr(rest26_f.ravel(), P['n_start26'].ravel()):.4f} "
              f"corr_rest26_nrest26_placebo={corr(rest26_f.ravel(), P['n_rest26'].ravel()):.4f} "
              f"(real corr_rest26_nstart26={corr(R26['rest26'], R26['n_start26']):.4f})")
        assert abs(cov_mo - yr26_covsh) < 1e-9 and abs(cov_buck - yr26_covsh) < 1e-9 and abs(cov_gate26 - yr26_covsh) < 1e-9
        if name.startswith('F1285'): assert abs(yr26_covsh - 0.1466) < 5e-5, yr26_covsh
        if name.startswith('F1295'): assert abs(yr26_covsh - 0.1823) < 5e-5, yr26_covsh
        Pconc = conc_metrics(P['rest26_mo'].reshape(-1, 12))
        for nm in ('hhi', 'top_pos', 'top_abs', 'n_pos_mo'):
            v = Pconc[nm]; v = v[~np.isnan(v)]; obs = float(np.nanmedian(R26conc[nm]))
            pct_pool, p_pool = locate(obs, v)
            print(f"REST26CONC1315 {name}_{nm} real_per_seed_med={obs:.4f} placebo_per_path_med={np.median(v):.4f} "
                  f"placebo_q10={np.percentile(v,10):.4f} placebo_q90={np.percentile(v,90):.4f} "
                  f"pooled_percentile_of_real_med={pct_pool:.2f} pooled_addone_p_upper={p_pool:.4f} ge_count={int((v>=obs).sum())}/{v.size}")
        argmax_f = P['rest26_mo'].reshape(-1, 12).argmax(axis=1)
        print(f"REST26CONC1315 {name}_per_path_argmax_month_share " +
              " ".join(f"2026-{m+1:02d}={(argmax_f==m).mean():.4f}" for m in range(12)))
        return P

    def draw1285(sd, rep, k):
        rng_s = np.random.default_rng(1285000 + 1 * 100000 + sd * 1000 + rep)
        starts, att = draw_starts_1285(rng_s, gate_starts, k)
        assert len(starts) == k and all(p.above[t-1] for t in starts)
        return starts, att
    def draw1295(sd, rep, k):
        rng_s = np.random.default_rng(1295000 + sd * 1000 + rep)
        return draw_starts_1295(rng_s, a, b, k), 1

    P1285 = run_family('F1285_gateopen_spacing11', 200, draw1285)
    # anchor replication: 1285 terminal marginal
    assert int((P1285['term'] >= A_med).sum()) == 559, int((P1285['term'] >= A_med).sum())
    assert abs(np.median(P1285['term']) - 1.8537) < 5e-5
    pct_c, p_c = locate(A_med, P1285['term'].ravel())
    assert abs(p_c - 0.0933) < 5e-5 and abs(pct_c - 90.68) < 5e-3, (pct_c, p_c)
    print(f"REPLICA1315 F1285 term marginal == 1285: pooled_med={np.median(P1285['term']):.4f} ge_count=559/6000 percentile={pct_c:.2f} addone_p={p_c:.4f} (asserted)")
    del P1285

    P1295 = run_family('F1295_uniform_spacing21', 100, draw1295)
    assert int((P1295['post'] >= post_med).sum()) == 357, int((P1295['post'] >= post_med).sum())
    assert abs(np.median(P1295['post']) - 0.0406) < 5e-5
    assert abs(np.median(P1295['term']) - 1.9171) < 5e-5
    pct_c2, p_c2 = locate(post_med, P1295['post'].ravel())
    assert abs(p_c2 - 0.1193) < 5e-5 and abs(pct_c2 - 88.10) < 5e-3, (pct_c2, p_c2)
    assert np.all(P1295['n_post_ret'] == 10 * k_real[:, None])
    print(f"REPLICA1315 F1295 post marginal == 1295: pooled_med={np.median(P1295['post']):+.4f} ge_count=357/3000 percentile={pct_c2:.2f} addone_p={p_c2:.4f} term_pooled_med={np.median(P1295['term']):.4f} (asserted)")
    del P1295

    print("TRIALS1315 trials=1 descriptive 2026 Jan/Feb/Sep trigger-chain (distance-to-trigger + stop-avoided composition, pre-declared, 0 new parameter) on 1310 verbatim 2 pre-existing placebo families (F1285 6000 + F1295 3000 = 9000 MC paths @0.5%, MC size not parameter trials) + 1310 concentration + 1305 constitution + 1300 joint + 1280 2 cells + 1285 1 family + 1295 1 family/2 diagnostics + 1293 decomposition; 0 search, no selection, frozen unchanged; hist ~15000 param-set selection bias not removed, p uncorrected")
    print("NOTE1315 2026-12 is incomplete (to 12-11); monthly/recency pieces are one residual cut 12+5 ways, p uncorrected and not combinable; trigger-recency bucket uses most recent trigger/start only; rest is residual days outside stop/post10 windows (not a traded segment); pooled p mixes pick seeds and compares 30-seed medians to single-path level (same caveat as 1285/1295 marginal pooled p); per-seed/same-seed joint shares are the seed-matched descriptive; 30 seeds share one 2021-2026 history, no joint significance is claimed and marginal p values must not be multiplied/combined as if independent; F1285 post10 windows may overlap next stop (stop priority) and truncate at sample end (n_post_ret printed), F1295 post10 exactly 10k; families differ in start pool/spacing by original design, joint is within-family same-path, cross-family only consistency; secondary costs 0.25%/1% joint unverified; 2026-12-09..11 isST placeholder False/amount missing unverified; delisted final-crash, dividends, slippage beyond fixed cost unverified; pseudo-OOS. Paper only, no orders.")
    print("DONE1315")

if __name__ == "__main__":
    main()
