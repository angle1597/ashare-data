#!/usr/bin/env python3
"""1295 Placebo for 1293 post-resumption log-ratio gain (paper only, no orders).
Question: 1293 found log(eqA/eqAnchor) increments (1280(a) streak5_stop10 vs
no-stop anchor, 0.5% cost, 30 pick seeds) accrue mainly in the 10 return days
after resumption: per-seed post10 sum median +0.1677 (share>0 0.9667,
q10/q90 +0.0778/+0.2690), vs stop-window median -0.0227, total +0.2321.
Is +0.1677 distinguishable from random-stop path-fork noise (stopping empties
slots, resumption redraws a fresh hand), or does any same-count random stop
produce a similar post10 accrual? Descriptive only: no parameter search, no
selection, no freeze change, no upgrade regardless of p.

Frozen口径 identical to 1280/1293: 62 maskA (main-board 3446 incl delisted,
PIT isST excl, price>=3, listed>=120d, bad60==0; elig-inner r20 pct>0.6 &
off60 pct<=0.2 & amt20 pct<=0.2), gate EW>MA20 judged t-1, t close entry,
8 slots hold10 close sell, sealed-LU excl / LD-suspension defer, pool>free
random pick, costs 0.25/0.5/1% (0.5% main), 30 paired pick seeds 0..29,
window 2021-01-04..2026-12-11, panel helper942 ext (2026-12-09..11 isST
placeholder False, amount missing, unverified). Anchor/(a) reproduced and
asserted vs 1293 printed values incl post10 median +0.1677; mode none seed0
asserted verbatim vs helper981 run_cold at all 3 costs; placebo engine with
empty blocked set = anchor seed0 and with (a) stopped set = (a) seed0.

Statistic (1293 verbatim): trigger day t = first blocked entry day, stop
entry days t..t+9; d = diff(log eq) - diff(log eqAnchor_same_seed) over
return dates a+1..b; stop part = sum d over return dates in stopped-day set,
post10 part = sum d over return dates in {t+10..t+19} minus stop set
(stop priority; real inter-trigger gap min 21 so no overlap in practice),
rest = remainder; post10+stop+rest = total log ratio (asserted).
Note post10 includes return date t+10 (close t+9 -> close t+10), i.e. the
resumption entry day's own return, before that day's close entry: kept
verbatim from 1293, not redefined here.

Placebo design (written before running; 1 primary family + 2 diagnostics):
PRIMARY full-path random stop, 0.5% only (the +0.1677口径): per pick seed sd,
k = real (a) trigger count that seed; R=100 placebo paths/seed (3000 paths).
Starts: uniform over k-subsets of entry days t in [a+1, b-19] conditioned on
pairwise spacing >=21 trading days (real min gap 21; guarantees stop and
post10 windows of successive triggers never overlap, post10 return-date count
exactly 10k, stopped entry-days exactly 10k, post window fully inside sample;
sampled exactly via gap transformation, no rejection). Each block stops new
entries t..t+9, holdings to expiry, no loss condition (that is the null).
Pick rng seed = sd (same as anchor/(a)); start rng separate stream
1295000+sd*1000+rep. Known asymmetry (reported, not adjusted in primary):
real starts are gate-open only 31.48% (1293) vs uniform starts ~gate-open
share of entry days, so primary placebo blocks more gate-open entry-days.
DIAGNOSTIC 1 gate-matched full-path: same but conditioned additionally on
exactly the real per-seed count of gate-open starts (exact uniform over
valid sets via DP counting sampler; plain rejection is infeasible for seeds
with extreme k_open), R=50/seed (1500 paths),
start rng 1296000+sd*1000+rep.
DIAGNOSTIC 2 window-placement only (no path rerun): random starts as primary
applied to the REAL d series per seed; 1000 reps of the 30-seed median,
rng 1297000+rep. Tests window placement on realized divergence only.
Location: per-seed percentile (mid-rank) and add-one empirical
p=(1+#{placebo>=real})/(R+1) of real post10 in own-seed placebo; pooled
distribution; distribution of the 30-seed MEDIAN under placebo by resampling
one placebo path per seed (20000 draws, rng 1298000 primary / 1299000 gate),
locating observed median +0.1677 (conditional MC on fixed history; seeds
share one history, not independent histories; p uncorrected).
trials = 1 primary placebo family (+2 pre-declared diagnostics; MC path counts
are Monte Carlo size, not parameter trials) + 1280 2 cells + 1285 1 family +
1293 decomposition; 0 search; historical ~15000 param-set selection bias not
removed. Offline, local npz only."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, weekly_log, mdd, COSTS

R_PRIMARY, R_GATE, R_TIMING, R_BOOT = 100, 50, 1000, 20000

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v, ps=(1, 5, 10, 25, 50, 75, 90, 95, 99)):
    v = np.asarray(v, float)
    return " ".join(f"q{int(x)}={np.percentile(v, x):+.4f}" for x in ps)
def locate(x, dist):
    dist = np.asarray(dist, float)
    pct = 100.0 * ((dist < x).sum() + 0.5 * (dist == x).sum()) / len(dist)
    p = (1.0 + (dist >= x).sum()) / (len(dist) + 1.0)
    return pct, p

def run_stop(p, a, b, cost, seed, mode, cand_lists):
    """1280/1293 run_stop (cand_lists precomputed, same candidates/rng calls)."""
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
    """Same engine, entries blocked on pre-drawn days (bool over panel days)."""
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

def draw_starts(rng, a, b, k):
    """Uniform k-subset of t in [a+1, b-19] with pairwise spacing >=21,
    via gap transformation y_i = x_i - 20*i strictly increasing by >=1."""
    lo, hi = a + 1, b - 19
    N = hi - lo + 1
    y = np.sort(rng.choice(N - 20 * (k - 1), size=k, replace=False))
    starts = [int(lo + y[i] + 20 * i) for i in range(k)]
    assert all(starts[i+1] - starts[i] >= 21 for i in range(k - 1))
    assert lo <= starts[0] and starts[-1] <= hi
    return starts

def gate_matched_sampler(p, a, b, k, k_open):
    """Exact uniform sampler over k-subsets of t in [a+1, b-19] with spacing
    >=21 and exactly k_open gate-open starts, via backward DP counting
    (ways[pos][kr][or_] = #valid completions from pos, no cooldown pending;
    choosing pos jumps to pos+21). Returns draw(rng) -> starts."""
    lo, hi = a + 1, b - 19
    N = hi - lo + 1
    is_open = np.array([bool(p.above[lo + i - 1]) for i in range(N)])
    # ways index pos in [0, N+21]; ways[pos] shape (k+1, k_open+1)
    ways = np.zeros((N + 22, k + 1, k_open + 1))
    ways[N:, 0, 0] = 1.0
    for pos in range(N - 1, -1, -1):
        w = ways[pos + 1].copy()                      # skip pos
        src = ways[pos + 21]                          # choose pos
        if is_open[pos]:
            if k_open >= 1:
                w[1:, 1:] += src[:-1, :-1]
        else:
            w[1:, :] += src[:-1, :]
        ways[pos] = w
    total = ways[0, k, k_open]
    assert total > 0, (k, k_open, total)
    def draw(rng):
        starts = []; pos = 0; kr, orr = k, k_open
        while kr > 0:
            assert pos < N
            choose_ways = 0.0
            if is_open[pos]:
                if orr >= 1: choose_ways = ways[pos + 21, kr - 1, orr - 1]
            else:
                choose_ways = ways[pos + 21, kr - 1, orr]
            tot = ways[pos, kr, orr]
            assert tot > 0
            if rng.random() < choose_ways / tot:
                starts.append(int(lo + pos))
                if is_open[pos]: orr -= 1
                kr -= 1; pos += 21
            else:
                pos += 1
        assert len(starts) == k
        assert sum(1 for t in starts if p.above[t-1]) == k_open
        assert all(starts[i+1] - starts[i] >= 21 for i in range(k - 1))
        return starts
    return draw, total

def decompose(d, a, triggers, stopped_days, ret_yrs):
    """1293 log-ratio timing decomposition. d over return dates a+1..b."""
    n = len(d)
    m_stop = np.zeros(n, bool); m_post = np.zeros(n, bool)
    for t in stopped_days:
        if a + 1 <= t <= a + n: m_stop[t - a - 1] = True
    for t in triggers:
        for s in range(t + 10, t + 20):
            if a + 1 <= s <= a + n: m_post[s - a - 1] = True
    m_post &= ~m_stop
    post_yr = {y: float(d[m_post & (ret_yrs == y)].sum()) for y in range(2021, 2027)}
    out = dict(stop=float(d[m_stop].sum()), post=float(d[m_post].sum()),
               rest=float(d[~m_stop & ~m_post].sum()), total=float(d.sum()),
               n_stop_ret=int(m_stop.sum()), n_post_ret=int(m_post.sum()),
               post_yr=post_yr)
    assert abs(out['stop'] + out['post'] + out['rest'] - out['total']) < 1e-9
    return out

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1295 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    gate_days = sum(1 for t in range(a, b) if p.above[t-1])
    print(f"WINDOW1295 {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={b-a} entry_days={b-a} gate_open_entry_days={gate_days} main={int(p.main.sum())}")
    print(f"CONV1295 frozen=1280/1293 (62 maskA, gate t-1, t close entry, 8slot hold10, 30 pick seeds); statistic=1293 post10 log-ratio sum (return dates t+10..t+19, stop priority); primary placebo 0.5%: per seed k=real trigger count, R={R_PRIMARY}/seed uniform starts t in [a+1,b-19] spacing>=21 stop10; gate-matched R={R_GATE}/seed; timing-only R={R_TIMING} median reps; pick rng seed=sd, start rng primary1295000/gate1296000/timing1297000/boot1298000,1299000")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1295 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")

    cand_lists = [None] * (b + 1)
    for t in range(a, b):
        cand_lists[t] = [int(i) for i in np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]]

    # weekly (W-FRI) vectorized, asserted vs weekly_log (1285 method)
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

    # ---- real anchor / (a), all costs ----
    real = {}
    for cost in COSTS:
        anch_eqs, A_eqs = [], []
        A_trig, A_stop, A_stop_gate, A_ent, anch_ent, A_closed, anch_closed = [], [], [], [], [], [], []
        A_triggers, A_stopped = [], []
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
        anch_eqs = np.array(anch_eqs); A_eqs = np.array(A_eqs)
        real[cost] = dict(anch=anch_eqs, A=A_eqs, trig=A_trig, triggers=A_triggers,
                          stopped=A_stopped, stop_gate=A_stop_gate, ent=A_ent,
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
            print(f"CURVE1295 {nm} cost={cost:.3%} term_med={np.median(term):.4f} p10={np.percentile(term,10):.4f} p90={np.percentile(term,90):.4f} "
                  f"min={term.min():.4f} max={term.max():.4f} mdd_med={np.median(md):.4f} mdd_p10={np.percentile(md,10):.4f} mdd_p90={np.percentile(md,90):.4f} "
                  f"seg21-23_med={np.median(seg['21-23']):.4f} seg21-23_p10={np.percentile(seg['21-23'],10):.4f} seg21-23_p90={np.percentile(seg['21-23'],90):.4f} "
                  f"seg24-26_med={np.median(seg['24-26']):.4f} seg24-26_p10={np.percentile(seg['24-26'],10):.4f} seg24-26_p90={np.percentile(seg['24-26'],90):.4f} "
                  + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
                  + f" weekly_t_self_med={np.median(wt):.2f} vsEW_t_med={np.median(wte):.2f} entries_med={np.median(ent):.1f} closed_med={np.median(closed):.1f} "
                  + " ".join(f"roll{k}={v:.4f}" for k, v in roll.items()))
        print(f"STOPA1295 cost={cost:.3%} triggers_med={np.median(A_trig):.1f} triggers_p10={np.percentile(A_trig,10):.1f} triggers_p90={np.percentile(A_trig,90):.1f} "
              f"triggers_min={min(A_trig)} triggers_max={max(A_trig)} stopped_days_med={np.median(A_stop):.1f} stopped_gateopen_days_med={np.median(A_stop_gate):.1f} "
              f"pair_weekly_diff_t_med={np.median(pair_wt):.2f} dterm_med={np.median(A_eqs[:,-1]-anch_eqs[:,-1]):+.4f} "
              f"ratio_med={np.median(A_eqs[:,-1]/anch_eqs[:,-1]):.4f} seeds_beat_anchor={int((A_eqs[:,-1]>anch_eqs[:,-1]).sum())}/30")

    # ---- real decomposition 0.5%, assert 1293 ----
    R5 = real[0.005]
    anch_eqs, A_eqs = R5['anch'], R5['A']
    real_dec = []
    for sd in range(30):
        d = np.diff(np.log(A_eqs[sd])) - np.diff(np.log(anch_eqs[sd]))
        real_dec.append(decompose(d, a, R5['triggers'][sd], R5['stopped'][sd], ret_yrs))
    for part in ('stop', 'post', 'rest', 'total'):
        v = np.array([x[part] for x in real_dec])
        print(f"REAL1295 {part} med={np.median(v):+.4f} mean={v.mean():+.4f} q10={np.percentile(v,10):+.4f} q90={np.percentile(v,90):+.4f} "
              f"share_pos={(v>0).mean():.4f} min={v.min():+.4f} max={v.max():+.4f}")
    post_real = np.array([x['post'] for x in real_dec])
    k_real = np.array(R5['trig'], float)
    print(f"REAL1295 post_per_trigger med={np.median(post_real/k_real):+.4f} mean={np.mean(post_real/k_real):+.4f} "
          f"post_ret_days_med={np.median([x['n_post_ret'] for x in real_dec]):.1f} stop_ret_days_med={np.median([x['n_stop_ret'] for x in real_dec]):.1f} "
          f"k_med={np.median(k_real):.1f} k_min={int(k_real.min())} k_max={int(k_real.max())} "
          + " ".join(f"post_yr{y}_med={np.median([x['post_yr'][y] for x in real_dec]):+.4f}" for y in range(2021, 2027)))
    gaps = [t2 - t1 for sd in range(30) for t1, t2 in zip(R5['triggers'][sd][:-1], R5['triggers'][sd][1:])]
    start_gate = [bool(p.above[t-1]) for sd in range(30) for t in R5['triggers'][sd]]
    print(f"REAL1295 inter_trigger_gap_min={min(gaps)} gap_med={np.median(gaps):.1f} trigger_start_gateopen_share={np.mean(start_gate):.4f} "
          f"({sum(start_gate)}/{len(start_gate)}) stopped_gateopen_days_med={np.median(R5['stop_gate']):.1f}")
    assert abs(np.median(anch_eqs[:, -1]) - 1.9978) < 5e-5
    assert abs(np.median(A_eqs[:, -1]) - 2.4721) < 5e-5
    assert np.median(k_real) == 19.0
    assert abs(np.median(post_real) - 0.1677) < 5e-5, np.median(post_real)
    assert abs(np.median([x['stop'] for x in real_dec]) - (-0.0227)) < 5e-5
    assert abs(np.median([x['total'] for x in real_dec]) - 0.2321) < 5e-5
    assert int((post_real > 0).sum()) == 29
    print("ANCHOR1295 asserted vs 1293: anchor_term_med=1.9978 A_term_med=2.4721 triggers_med=19 post10_med=+0.1677 stop_med=-0.0227 total_med=+0.2321 post_share_pos=29/30; none seed0 verbatim vs helper981 all costs; weekly vectorized == weekly_log seed0")

    # placebo engine equivalence seed0
    blocked0 = np.zeros(p.T, bool)
    eqp0, _, _, _ = run_placebo(p, a, b, 0.005, 0, blocked0, cand_lists)
    assert np.array_equal(eqp0, anch_eqs[0])
    blockedA = np.zeros(p.T, bool)
    for t in R5['stopped'][0]: blockedA[t] = True
    eqpA, _, _, _ = run_placebo(p, a, b, 0.005, 0, blockedA, cand_lists)
    assert np.array_equal(eqpA, A_eqs[0])
    print("ENGINE1295 placebo empty-blocked == anchor seed0, placebo (a)-stopped-set == (a) seed0 (asserted verbatim)")

    anch_w = weekly_mat(anch_eqs)
    seg_masks = (ret_yrs <= 2023, ret_yrs >= 2024)

    def run_family(name, R, seed_base, gate_matched, boot_seed):
        P = {k2: np.zeros((30, R)) for k2 in
             ('post', 'stop', 'rest', 'total', 'term', 'mdd', 'ent', 'closed',
              'stop_gate', 'start_gate_n', 'wt', 'wt_ew', 'pair_wt', 'seg1', 'seg2')}
        P_yr = {y: np.zeros((30, R)) for y in range(2021, 2027)}
        P_post_yr = {y: np.zeros((30, R)) for y in range(2021, 2027)}
        attempts = []
        for sd in range(30):
            k = int(k_real[sd])
            k_open = sum(1 for t in R5['triggers'][sd] if p.above[t-1])
            d_anch = np.diff(np.log(anch_eqs[sd]))
            gm_draw = None
            if gate_matched:
                gm_draw, gm_total = gate_matched_sampler(p, a, b, k, k_open)
                print(f"GATEDP1295 seed={sd} k={k} k_open={k_open} valid_sets={gm_total:.6g}")
            for rep in range(R):
                rng_s = np.random.default_rng(seed_base + sd * 1000 + rep)
                starts = gm_draw(rng_s) if gate_matched else draw_starts(rng_s, a, b, k)
                attempts.append(1)
                blocked = np.zeros(p.T, bool)
                for s in starts: blocked[s:s+10] = True
                eq, ncl, ent, sdays = run_placebo(p, a, b, 0.005, sd, blocked, cand_lists)
                assert len(sdays) == 10 * k
                d = np.diff(np.log(eq)) - d_anch
                dec = decompose(d, a, starts, sdays, ret_yrs)
                assert dec['n_post_ret'] == 10 * k and dec['n_stop_ret'] == 10 * k
                for part in ('post', 'stop', 'rest', 'total'):
                    P[part][sd, rep] = dec[part]
                P['term'][sd, rep] = eq[-1]; P['mdd'][sd, rep] = mdd(eq)
                P['ent'][sd, rep] = len(ent); P['closed'][sd, rep] = ncl
                P['stop_gate'][sd, rep] = sum(1 for t in sdays if p.above[t-1])
                P['start_gate_n'][sd, rep] = sum(1 for t in starts if p.above[t-1])
                wm = weekly_mat(eq[None, :])
                P['wt'][sd, rep] = weekly_t_mat(wm)[0]
                P['wt_ew'][sd, rep] = weekly_t_mat(wm - ew_wv)[0]
                P['pair_wt'][sd, rep] = weekly_t_mat(wm - anch_w[sd])[0]
                lr = np.diff(np.log(eq))
                P['seg1'][sd, rep] = np.exp(lr[seg_masks[0]].sum())
                P['seg2'][sd, rep] = np.exp(lr[seg_masks[1]].sum())
                for y in range(2021, 2027):
                    P_yr[y][sd, rep] = np.exp(lr[ret_yrs == y].sum())
                    P_post_yr[y][sd, rep] = dec['post_yr'][y]
        pooled = P['post'].ravel()
        obs_med = float(np.median(post_real))
        print(f"PLACEBO1295 {name} reps_per_seed={R} paths={30*R} k_med={np.median(k_real):.1f} stopped_days_per_path=10k_exact post_ret_days=10k_exact "
              f"start_gateopen_share_pooled={P['start_gate_n'].sum()/ (k_real.sum()*R):.4f} stopped_gateopen_days_med={np.median(P['stop_gate']):.1f} "
              f"stopped_gateopen_p10={np.percentile(P['stop_gate'],10):.1f} stopped_gateopen_p90={np.percentile(P['stop_gate'],90):.1f} "
              f"(real_stopped_gateopen_med={np.median(R5['stop_gate']):.1f}) entries_med={np.median(P['ent']):.1f} entries_p10={np.percentile(P['ent'],10):.1f} "
              f"entries_p90={np.percentile(P['ent'],90):.1f} closed_med={np.median(P['closed']):.1f} draw_attempts_mean={np.mean(attempts):.2f} attempts_max={max(attempts)}")
        for part in ('post', 'stop', 'rest', 'total'):
            v = P[part].ravel(); rv = np.array([x[part] for x in real_dec])
            print(f"DIST1295 {name}_{part} pooled_n={len(v)} mean={v.mean():+.4f} sd={v.std(ddof=1):.4f} min={v.min():+.4f} max={v.max():+.4f} {q(v)} "
                  f"share_pos={(v>0).mean():.4f} share_ge_real_median={(v>=np.median(rv)).mean():.4f} real_median={np.median(rv):+.4f} "
                  f"seed_median_of_part_med={np.median(np.median(P[part],axis=1)):+.4f}")
        print(f"DIST1295 {name}_post_per_trigger pooled_med={np.median((P['post']/k_real[:,None]).ravel()):+.4f} "
              f"pooled_mean={np.mean((P['post']/k_real[:,None]).ravel()):+.4f} real_med={np.median(post_real/k_real):+.4f} "
              + " ".join(f"post_yr{y}_pooled_med={np.median(P_post_yr[y]):+.4f}" for y in range(2021, 2027)))
        print(f"DIST1295 {name}_term pooled_med={np.median(P['term']):.4f} p10={np.percentile(P['term'],10):.4f} p90={np.percentile(P['term'],90):.4f} "
              f"mdd_pooled_med={np.median(P['mdd']):.4f} mdd_q10={np.percentile(P['mdd'],10):.4f} mdd_q90={np.percentile(P['mdd'],90):.4f} "
              f"seg21-23_pooled_med={np.median(P['seg1']):.4f} seg21-23_q10={np.percentile(P['seg1'],10):.4f} seg21-23_q90={np.percentile(P['seg1'],90):.4f} "
              f"seg24-26_pooled_med={np.median(P['seg2']):.4f} seg24-26_q10={np.percentile(P['seg2'],10):.4f} seg24-26_q90={np.percentile(P['seg2'],90):.4f} "
              + " ".join(f"yr{y}_pooled_med={np.median(P_yr[y]):.4f}" for y in range(2021, 2027))
              + f" weekly_t_self_pooled_med={np.median(P['wt']):.2f} vsEW_pooled_med={np.median(P['wt_ew']):.2f} "
              f"pair_vs_anchor_t_pooled_med={np.median(P['pair_wt']):.2f} pair_q10={np.percentile(P['pair_wt'],10):.2f} pair_q90={np.percentile(P['pair_wt'],90):.2f} "
              f"pair_share_pos={(P['pair_wt']>0).mean():.4f}")
        # per-seed location of real post
        pcts, ps = [], []
        for sd in range(30):
            pct, pv = locate(post_real[sd], P['post'][sd]); pcts.append(pct); ps.append(pv)
        pcts = np.array(pcts); ps = np.array(ps)
        pct_pool, p_pool = locate(obs_med, pooled)
        print(f"LOCATE1295 {name}_post per_seed_percentile_med={np.median(pcts):.2f} p10={np.percentile(pcts,10):.2f} p90={np.percentile(pcts,90):.2f} "
              f"min={pcts.min():.2f} max={pcts.max():.2f} per_seed_empirical_p_med={np.median(ps):.4f} p_p10={np.percentile(ps,10):.4f} p_p90={np.percentile(ps,90):.4f} "
              f"p_mean={ps.mean():.4f} seeds_p_le_0.05={int((ps<=0.05).sum())}/30 seeds_p_le_0.10={int((ps<=0.10).sum())}/30 "
              f"seeds_percentile_ge_90={int((pcts>=90).sum())}/30 seeds_percentile_le_50={int((pcts<=50).sum())}/30")
        print(f"LOCATE1295 {name}_post_median_pooled obs_median={obs_med:+.4f} pooled_percentile={pct_pool:.2f} pooled_addone_p={p_pool:.4f} "
              f"placebo_ge_obs_count={int((pooled>=obs_med).sum())}/{len(pooled)} (descriptive: pooled mixes pick seeds, median vs single-path level)")
        # distribution of 30-seed median under placebo (resample 1 path/seed)
        rng_b = np.random.default_rng(boot_seed)
        idx = rng_b.integers(0, R, size=(R_BOOT, 30))
        sampled = P['post'][np.arange(30)[None, :], idx]
        meds = np.median(sampled, axis=1); means = sampled.mean(axis=1)
        pct_m, p_m = locate(obs_med, meds)
        pct_mean, p_mean = locate(float(post_real.mean()), means)
        print(f"MEDIAN30_1295 {name} boot_draws={R_BOOT} placebo_median30 mean={meds.mean():+.4f} sd={meds.std(ddof=1):.4f} {q(meds)} "
              f"obs_median={obs_med:+.4f} percentile={pct_m:.2f} addone_p={p_m:.5f} share_ge_obs={(meds>=obs_med).mean():.5f} count_ge_obs={int((meds>=obs_med).sum())}/{R_BOOT}")
        print(f"MEAN30_1295 {name} placebo_mean30 mean={means.mean():+.4f} sd={means.std(ddof=1):.4f} q10={np.percentile(means,10):+.4f} q90={np.percentile(means,90):+.4f} "
              f"obs_mean={post_real.mean():+.4f} percentile={pct_mean:.2f} addone_p={p_mean:.5f} count_ge_obs={int((means>=post_real.mean()).sum())}/{R_BOOT}")
        # share of placebo paths with post>0 in a 30-seed draw vs real 29/30
        share_pos30 = (sampled > 0).mean(axis=1)
        print(f"SHAREPOS30_1295 {name} placebo_share_pos30_med={np.median(share_pos30):.4f} q10={np.percentile(share_pos30,10):.4f} "
              f"q90={np.percentile(share_pos30,90):.4f} real_share_pos={(post_real>0).mean():.4f} "
              f"share_of_draws_ge_real={(share_pos30>=(post_real>0).mean()).mean():.4f}")
        return P

    run_family('primary_uniform', R_PRIMARY, 1295000, False, 1298000)
    run_family('gate_matched', R_GATE, 1296000, True, 1299000)

    # ---- diagnostic 2: window placement on real d ----
    d_real = [np.diff(np.log(A_eqs[sd])) - np.diff(np.log(anch_eqs[sd])) for sd in range(30)]
    timing_meds = []; timing_pooled = []
    for rep in range(R_TIMING):
        rng_t = np.random.default_rng(1297000 + rep)
        vals = []
        for sd in range(30):
            starts = draw_starts(rng_t, a, b, int(k_real[sd]))
            sdays = [t for s in starts for t in range(s, s + 10)]
            vals.append(decompose(d_real[sd], a, starts, sdays, ret_yrs)['post'])
        timing_meds.append(np.median(vals)); timing_pooled.extend(vals)
    timing_meds = np.array(timing_meds); timing_pooled = np.array(timing_pooled)
    obs_med = float(np.median(post_real))
    pct_t, p_t = locate(obs_med, timing_meds)
    pct_tp, p_tp = locate(obs_med, timing_pooled)
    print(f"TIMING1295 window_placement_on_real_path reps={R_TIMING} median30 mean={timing_meds.mean():+.4f} sd={timing_meds.std(ddof=1):.4f} {q(timing_meds)} "
          f"obs_median={obs_med:+.4f} percentile={pct_t:.2f} addone_p={p_t:.4f} share_ge_obs={(timing_meds>=obs_med).mean():.4f}")
    print(f"TIMING1295 pooled_single_seed_windows n={len(timing_pooled)} mean={timing_pooled.mean():+.4f} med={np.median(timing_pooled):+.4f} "
          f"q10={np.percentile(timing_pooled,10):+.4f} q90={np.percentile(timing_pooled,90):+.4f} share_pos={(timing_pooled>0).mean():.4f} "
          f"obs_median_pooled_percentile={pct_tp:.2f} pooled_addone_p={p_tp:.4f} (descriptive level mix)")

    print("TRIALS1295 trials=1 primary placebo family (uniform starts spacing>=21, k/10k/10k-post matched per seed, 3000 paths @0.5%) + 2 pre-declared diagnostics (gate-matched 1500 paths; timing-only 1000 median reps) + 1280 2 cells + 1285 1 family + 1293 decomposition; MC counts are Monte Carlo size not parameter trials; 0 search, no selection, frozen unchanged; hist ~15000 param-set selection bias not removed, p uncorrected")
    print("NOTE1295 primary starts uniform over entry days while real starts gate-open share 0.3148: primary blocks more gate-open entry-days than real (printed), gate-matched diagnostic conditions on real gate-open start count only (window gate exposure still random); placebo starts path-independent (no loss conditioning) by construction -- the null tested; same 2021-2026 history reused, distribution over stop timing + pick redraw on fixed history, not over histories; seeds share history, per-seed p not independent, median30 resampling conditional MC; post10 includes resumption entry day return t+10 verbatim from 1293; 2026-12-09..11 isST placeholder False/amount missing unverified; delisted final-crash, dividends, slippage beyond fixed cost unverified; pseudo-OOS. Paper only, no orders.")
    print("DONE1295")

if __name__ == "__main__":
    main()
