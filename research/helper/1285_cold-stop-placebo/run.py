#!/usr/bin/env python3
"""1285 cold-pool loss-streak stop placebo cell (paper only, no orders).
Question: is the 1280(a) streak5_stop10 gain (0.5% terminal median 2.4721 vs
anchor 1.9978, paired weekly-diff t median 0.63, mdd -0.2846 deeper than anchor
-0.2458) distinguishable from random-stop path divergence (stopping blocks
entries, pick-rng consumption forks, resumption redraws a different hand)?
Frozen口径 identical to 1280: 62 maskA (main-board 3446 incl delisted, PIT isST
excl, price>=3, listed>=120d, bad60==0; elig-inner r20 pct>0.6 & off60 pct<=0.2
& amt20 pct<=0.2), gate EW>MA20 judged t-1, t close entry lag1, 8 slots hold10
close sell, sealed-LU excl / LD-suspension defer, pool>free random pick, costs
0.25/0.5/1% (0.5% main), 30 paired pick seeds 0..29. Engine copied from 1280
run_stop (itself helper981 run_cold + stop state machine); mode='none' seed0
asserted verbatim vs helper981 run_cold at all 3 costs; anchor/A medians,
trigger counts, mdd and paired weekly t asserted against 1280 printed values.
Panel helper942 ext to 2026-12-11 (12-09..11 isST placeholder False, amount
missing, unverified). Window 2021-01-04..2026-12-11.

Placebo design (written before running, one family, no search/selection):
For each cost and each pick seed sd, first run 1280(a) to get its trigger count
k_sd (stopped entry-days = 10*k_sd exactly, no end-truncation in 1280, asserted).
Each placebo rep draws k_sd stop-block starts uniformly at random WITHOUT
replacement from gate-open entry days t in (a, b-10] (gate judged t-1:
above[t-1]), conditioned (rejection sampling) on pairwise start spacing >=11
trading days -- the same minimum spacing 1280(a) blocks obey (block t..t+9,
next trigger needs an unstopped t-1, so next start >= t+11) -- hence blocks
never overlap, every block is a full 10 entry-days inside the window, stopped
total = 10*k_sd exactly, matching (a) trigger count and stopped total per seed.
Placebo blocks block new entries only; holdings held to expiry; no retrigger/
extension logic (starts are pre-drawn, path-independent). Pick rng seed = sd
(same initial rng as anchor/(a)); placebo-start rng is a separate stream
seeded 1285000 + cost_idx*100000 + sd*1000 + rep, so start draws never consume
pick rng. Reps: R=200 per seed at 0.5% main口径 (6000 placebo paths), R=50 per
seed at 0.25%/1% secondary tiers (1500 each). Known design asymmetry (reported,
not adjusted): (a) trigger starts need not be gate-open, placebo starts are
gate-open by construction, so placebo blocks cover more gate-open entry-days
than (a) blocks; gate-open stopped days and entry counts are printed for both.
Statistics: per-seed percentile of (a) terminal in its own seed's placebo
distribution and add-one empirical p=(1+#{placebo>=a})/(R+1); pooled placebo
distribution and pooled location of (a) 30-seed median (descriptive, mixes
pick-seed variation); paired diffs placebo-anchor and (a)-placebo (same seed);
weekly paired-diff t vs anchor for placebo paths vs (a); mdd/segment location.
Conclusion judges noise-compatibility only: no parameter selection, no change
to frozen rule, no upgrade regardless of p ((a) already failed p10/segment/
drawdown lines in 1280). trials = 1 placebo family (9000 MC paths are Monte
Carlo size, not parameter trials) + 1280's 2 cells + historical ~15000 param
sets, selection bias not removed, p uncorrected. Offline, local npz only."""
import os, sys, hashlib, warnings
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
sys.path.insert(0, os.path.expanduser('~/workspace/helper981'))
from run import Panel, run_cold, weekly_log, mdd, stats, COSTS

REPS = {0.0025: 50, 0.005: 200, 0.01: 50}   # placebo reps per pick seed

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()

def run_stop(p, a, b, cost, seed, mode, cand_lists):
    """1280 run_stop copy (mode none/A only here); cand_lists[t] precomputed
    np.where(maskA[t-1]&traded[t]&~luS[t]) as list -- same candidates, same
    rng.choice(list,...) calls, asserted vs helper981 run_cold for mode none."""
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
                stop_until = t + 9; triggers.append((t, t - 1))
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
    """Same engine, entries blocked on pre-drawn placebo days (bool array over
    panel days). Returns eq, n_closed, n_entries, stopped entry-days list."""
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

def draw_starts(rng, gate_starts, k):
    """Uniform k-subset of gate_starts conditioned on pairwise spacing >=11
    (rejection sampling). Returns (starts sorted list, attempts)."""
    gs = np.array(gate_starts)
    for attempt in range(1, 100001):
        s = np.sort(rng.choice(gs, size=k, replace=False))
        if k == 1 or np.all(np.diff(s) >= 11):
            return [int(x) for x in s], attempt
    raise RuntimeError("placebo rejection sampling failed")

def q(v, ps=(1, 5, 10, 25, 50, 75, 90, 95, 99)):
    v = np.asarray(v, float)
    return " ".join(f"q{int(x)}={np.percentile(v, x):.4f}" for x in ps)

def locate(x, dist):
    """Percentile (mid-rank) and add-one empirical p for x in dist."""
    dist = np.asarray(dist, float)
    pct = 100.0 * ((dist < x).sum() + 0.5 * (dist == x).sum()) / len(dist)
    p = (1.0 + (dist >= x).sum()) / (len(dist) + 1.0)
    return pct, p

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1285 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]; ret_dates = dates[1:]
    ret_yrs = np.array([int(x[:4]) for x in ret_dates])
    gate_days = sum(1 for t in range(a, b) if p.above[t-1])
    print(f"WINDOW1285 {dates[0]}..{dates[-1]} ndays={b-a+1} nrets={len(ret_dates)} entry_days={b-a} gate_open_entry_days={gate_days} main={int(p.main.sum())}")
    print("CONV1285 frozen=1280 (62 maskA, gate t-1, t close entry, 8slot hold10, 30 pick seeds); placebo per cost/seed: k=(a) trigger count that seed/cost, k blocks x10 entry-days, starts uniform w/o replacement from gate-open entry days t in (a,b-10] conditioned spacing>=11 (rejection), stopped total=10k exactly; blocks new entries only, holdings to expiry; pick rng seed=sd, start rng seed=1285000+cost_idx*100000+sd*1000+rep; reps/seed 0.25%:50 0.5%:200 1%:50")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1285 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} weekly_t_self={ew_w.values.mean()/(ew_w.values.std(ddof=1)/np.sqrt(len(ew_w))):.2f}")

    # precompute candidate lists (identical sets to engine np.where each day)
    cand_lists = [None] * (b + 1)
    for t in range(a, b):
        cand_lists[t] = [int(i) for i in np.where(p.maskA[t-1] & p.traded[t] & ~p.luS[t])[0]]
    gate_starts = [t for t in range(a + 1, b - 9) if p.above[t-1]]  # t<=b-10: full 10 entry-days t..t+9<b... t+9<=b-1
    print(f"GATESTARTS1285 n={len(gate_starts)} first={p.days[gate_starts[0]]} last={p.days[gate_starts[-1]]} (gate-open entry days t in (a,b-10])")

    # weekly (W-FRI) end indices, vectorized; asserted vs weekly_log below
    dts = pd.to_datetime(dates)
    friday = dts + pd.to_timedelta((4 - dts.dayofweek) % 7, unit='D')
    # replicate weekly_log resample('W-FRI').last().diff().dropna(): bins are
    # every Friday in range; empty bins (full holiday weeks) are NaN and both
    # their diff and the following week's diff are dropped.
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

    expect = {  # 1280 printed values, asserted at 4dp
        (0.005, 'anchor_term_med'): 1.9978, (0.005, 'A_term_med'): 2.4721,
        (0.005, 'A_trig_med'): 19.0, (0.005, 'A_stop_med'): 190.0,
        (0.005, 'A_mdd_med'): -0.2846, (0.005, 'anchor_mdd_med'): -0.2458,
        (0.005, 'A_pair_wt_med'): 0.63,
    }

    for ci, cost in enumerate(COSTS):
        R = REPS[cost]
        anch_eqs, A_eqs = [], []
        A_trig, A_stop, A_stop_gate, A_ent, anch_ent = [], [], [], [], []
        A_stopped_sets = []
        for sd in range(30):
            eq0, tr0, ent0, _, _ = run_stop(p, a, b, cost, sd, 'none', cand_lists)
            if sd == 0:
                eqc, trc = run_cold(p, a, b, cost, 0)
                assert np.array_equal(eq0, eqc) and tr0 == trc, "none seed0 != helper981 run_cold"
            eqA, trA, entA, trigA, sdaysA = run_stop(p, a, b, cost, sd, 'A', cand_lists)
            assert len(sdaysA) == 10 * len(trigA), "1280(a) stopped != 10k (truncation)"
            anch_eqs.append(eq0); A_eqs.append(eqA)
            A_trig.append(len(trigA)); A_stop.append(len(sdaysA))
            A_stop_gate.append(sum(1 for t in sdaysA if p.above[t-1]))
            A_ent.append(len(entA)); anch_ent.append(len(ent0)); A_stopped_sets.append(set(sdaysA))
        anch_eqs = np.array(anch_eqs); A_eqs = np.array(A_eqs)
        anch_term, A_term = anch_eqs[:, -1], A_eqs[:, -1]
        anch_mdd = np.array([mdd(e) for e in anch_eqs]); A_mdd = np.array([mdd(e) for e in A_eqs])
        # weekly paired t (A-anchor) per seed, vectorized; assert seed0 vs weekly_log
        anch_w = weekly_mat(anch_eqs); A_w = weekly_mat(A_eqs)
        assert anch_w.shape[1] == len(ew_w), (anch_w.shape, len(ew_w))
        lw = weekly_log(A_eqs[0], dates); aw = weekly_log(anch_eqs[0], dates)
        assert np.allclose(A_w[0], lw.values) and np.allclose(anch_w[0], aw.values), "weekly vectorized != weekly_log"
        A_pair_wt = weekly_t_mat(A_w - anch_w)
        anch_wt = weekly_t_mat(anch_w); A_wt = weekly_t_mat(A_w)
        ew_wv = ew_w.values
        anch_wt_ew = weekly_t_mat(anch_w - ew_wv); A_wt_ew = weekly_t_mat(A_w - ew_wv)
        for nm, eqs, term, md, wt, wte, ent in (
                ('anchor', anch_eqs, anch_term, anch_mdd, anch_wt, anch_wt_ew, anch_ent),
                ('streak5_stop10', A_eqs, A_term, A_mdd, A_wt, A_wt_ew, A_ent)):
            lr = np.diff(np.log(eqs), axis=1)
            seg = {s: np.exp(lr[:, m].sum(axis=1)) for s, m in
                   (("21-23", ret_yrs <= 2023), ("24-26", ret_yrs >= 2024))}
            yrs = {y: float(np.median(np.exp(lr[:, ret_yrs == y].sum(axis=1)))) for y in range(2021, 2027)}
            print(f"CURVE1285 {nm} cost={cost:.3%} term_med={np.median(term):.4f} p10={np.percentile(term,10):.4f} p90={np.percentile(term,90):.4f} "
                  f"min={term.min():.4f} max={term.max():.4f} mdd_med={np.median(md):.4f} mdd_p10={np.percentile(md,10):.4f} mdd_p90={np.percentile(md,90):.4f} "
                  f"seg21-23_med={np.median(seg['21-23']):.4f} seg21-23_p10={np.percentile(seg['21-23'],10):.4f} seg21-23_p90={np.percentile(seg['21-23'],90):.4f} "
                  f"seg24-26_med={np.median(seg['24-26']):.4f} seg24-26_p10={np.percentile(seg['24-26'],10):.4f} seg24-26_p90={np.percentile(seg['24-26'],90):.4f} "
                  + " ".join(f"yr{y}={yrs[y]:.4f}" for y in range(2021, 2027))
                  + f" weekly_t_self_med={np.median(wt):.2f} vsEW_t_med={np.median(wte):.2f} entries_med={np.median(ent):.1f}")
        print(f"STOPA1285 cost={cost:.3%} triggers_med={np.median(A_trig):.1f} triggers_p10={np.percentile(A_trig,10):.1f} triggers_p90={np.percentile(A_trig,90):.1f} "
              f"triggers_min={min(A_trig)} triggers_max={max(A_trig)} stopped_days_med={np.median(A_stop):.1f} stopped_gateopen_days_med={np.median(A_stop_gate):.1f} "
              f"stopped_share_gateopen_med={np.median(A_stop_gate)/gate_days:.4f} pair_weekly_diff_t_med={np.median(A_pair_wt):.2f} "
              f"pair_weekly_diff_t_p10={np.percentile(A_pair_wt,10):.2f} pair_weekly_diff_t_p90={np.percentile(A_pair_wt,90):.2f} "
              f"dterm_med={np.median(A_term-anch_term):+.4f} seeds_beat_anchor={int((A_term>anch_term).sum())}/30")
        if cost == 0.005:
            assert abs(np.median(anch_term) - expect[(cost, 'anchor_term_med')]) < 5e-5
            assert abs(np.median(A_term) - expect[(cost, 'A_term_med')]) < 5e-5
            assert np.median(A_trig) == expect[(cost, 'A_trig_med')] and np.median(A_stop) == expect[(cost, 'A_stop_med')]
            assert abs(np.median(A_mdd) - expect[(cost, 'A_mdd_med')]) < 5e-5
            assert abs(np.median(anch_mdd) - expect[(cost, 'anchor_mdd_med')]) < 5e-5
            assert abs(np.median(A_pair_wt) - expect[(cost, 'A_pair_wt_med')]) < 5e-3
            print("ANCHOR1285 asserted vs 1280: anchor_term_med=1.9978 A_term_med=2.4721 A_triggers_med=19 A_stopped_med=190 A_mdd_med=-0.2846 anchor_mdd_med=-0.2458 A_pair_weekly_t_med=0.63; none seed0 verbatim vs helper981 all costs; weekly vectorized == weekly_log seed0")

        # ---- placebo paths ----
        # engine equivalence checks (seed0): empty blocked == anchor; A stopped set == A
        blocked0 = np.zeros(p.T, bool)
        eqp0, _, _, _ = run_placebo(p, a, b, cost, 0, blocked0, cand_lists)
        assert np.array_equal(eqp0, anch_eqs[0]), "placebo empty-blocked != anchor seed0"
        blockedA = np.zeros(p.T, bool)
        for t in A_stopped_sets[0]: blockedA[t] = True
        eqpA, _, _, _ = run_placebo(p, a, b, cost, 0, blockedA, cand_lists)
        assert np.array_equal(eqpA, A_eqs[0]), "placebo with (a) stopped set != (a) seed0"

        P_term = np.zeros((30, R)); P_mdd = np.zeros((30, R))
        P_pair_wt = np.zeros((30, R)); P_wt = np.zeros((30, R)); P_wt_ew = np.zeros((30, R))
        P_seg1 = np.zeros((30, R)); P_seg2 = np.zeros((30, R))
        P_yr = {y: np.zeros((30, R)) for y in range(2021, 2027)}
        P_ent = np.zeros((30, R)); P_closed = np.zeros((30, R))
        P_stop_gate = np.zeros((30, R)); attempts = []
        seg_masks = (ret_yrs <= 2023, ret_yrs >= 2024)
        for sd in range(30):
            k = A_trig[sd]
            for rep in range(R):
                rng_s = np.random.default_rng(1285000 + ci * 100000 + sd * 1000 + rep)
                starts, att = draw_starts(rng_s, gate_starts, k); attempts.append(att)
                assert len(starts) == k and all(p.above[t-1] for t in starts)
                assert all(starts[i+1] - starts[i] >= 11 for i in range(k - 1))
                blocked = np.zeros(p.T, bool)
                for s in starts: blocked[s:s+10] = True
                eq, ncl, ent, sdays = run_placebo(p, a, b, cost, sd, blocked, cand_lists)
                assert len(sdays) == 10 * k, "placebo stopped != 10k"
                P_term[sd, rep] = eq[-1]; P_mdd[sd, rep] = mdd(eq)
                P_ent[sd, rep] = len(ent); P_closed[sd, rep] = ncl
                P_stop_gate[sd, rep] = sum(1 for t in sdays if p.above[t-1])
                wm = weekly_mat(eq[None, :])
                P_wt[sd, rep] = weekly_t_mat(wm)[0]
                P_wt_ew[sd, rep] = weekly_t_mat(wm - ew_wv)[0]
                P_pair_wt[sd, rep] = weekly_t_mat(wm - anch_w[sd])[0]
                lr = np.diff(np.log(eq))
                P_seg1[sd, rep] = np.exp(lr[seg_masks[0]].sum())
                P_seg2[sd, rep] = np.exp(lr[seg_masks[1]].sum())
                for y in range(2021, 2027):
                    P_yr[y][sd, rep] = np.exp(lr[ret_yrs == y].sum())
        pooled = P_term.ravel()
        print(f"PLACEBO1285 cost={cost:.3%} reps_per_seed={R} paths={30*R} k_per_seed_min={min(A_trig)} k_max={max(A_trig)} k_med={np.median(A_trig):.1f} "
              f"stopped_days_per_path=10k_exact stopped_gateopen_days_med={np.median(P_stop_gate):.1f} stopped_gateopen_p10={np.percentile(P_stop_gate,10):.1f} stopped_gateopen_p90={np.percentile(P_stop_gate,90):.1f} "
              f"(A_gateopen_med={np.median(A_stop_gate):.1f}) entries_med={np.median(P_ent):.1f} entries_p10={np.percentile(P_ent,10):.1f} entries_p90={np.percentile(P_ent,90):.1f} "
              f"closed_med={np.median(P_closed):.1f} rejection_attempts_mean={np.mean(attempts):.2f} attempts_max={max(attempts)}")
        print(f"DIST1285 placebo_term cost={cost:.3%} pooled_n={len(pooled)} mean={pooled.mean():.4f} sd={pooled.std(ddof=1):.4f} min={pooled.min():.4f} max={pooled.max():.4f} {q(pooled)} "
              f"share_ge2={100*(pooled>=2).mean():.2f}% share_ge1={100*(pooled>=1).mean():.2f}% share_ge_Amed={100*(pooled>=np.median(A_term)).mean():.2f}% share_ge_anchormed={100*(pooled>=np.median(anch_term)).mean():.2f}%")
        seed_med = np.median(P_term, axis=1)
        print(f"DIST1285 placebo_seed_median_term cost={cost:.3%} med={np.median(seed_med):.4f} p10={np.percentile(seed_med,10):.4f} p90={np.percentile(seed_med,90):.4f} "
              f"min={seed_med.min():.4f} max={seed_med.max():.4f} seeds_placebo_med_gt_anchor={int((seed_med>anch_term).sum())}/30 seeds_A_gt_placebo_med={int((A_term>seed_med).sum())}/30 "
              f"seeds_placebo_med_ge2={int((seed_med>=2).sum())}/30")
        print(f"DIST1285 placebo_mdd cost={cost:.3%} pooled_med={np.median(P_mdd):.4f} q10={np.percentile(P_mdd,10):.4f} q90={np.percentile(P_mdd,90):.4f} "
              f"seed_median_of_mdd_med={np.median(np.median(P_mdd,axis=1)):.4f} A_mdd_med={np.median(A_mdd):.4f} anchor_mdd_med={np.median(anch_mdd):.4f}")
        print(f"DIST1285 placebo_seg cost={cost:.3%} seg21-23_pooled_med={np.median(P_seg1):.4f} q10={np.percentile(P_seg1,10):.4f} q90={np.percentile(P_seg1,90):.4f} "
              f"seg24-26_pooled_med={np.median(P_seg2):.4f} q10={np.percentile(P_seg2,10):.4f} q90={np.percentile(P_seg2,90):.4f} "
              + " ".join(f"yr{y}_pooled_med={np.median(P_yr[y]):.4f}" for y in range(2021, 2027)))
        print(f"DIST1285 placebo_weeklyt cost={cost:.3%} self_pooled_med={np.median(P_wt):.2f} q10={np.percentile(P_wt,10):.2f} q90={np.percentile(P_wt,90):.2f} "
              f"vsEW_pooled_med={np.median(P_wt_ew):.2f} pair_vs_anchor_pooled_med={np.median(P_pair_wt):.2f} pair_q10={np.percentile(P_pair_wt,10):.2f} pair_q90={np.percentile(P_pair_wt,90):.2f} "
              f"pair_share_pos={100*(P_pair_wt>0).mean():.2f}% A_pair_t_med={np.median(A_pair_wt):.2f}")

        # ---- location of (a) in placebo ----
        pcts, ps = [], []
        for sd in range(30):
            pct, pv = locate(A_term[sd], P_term[sd]); pcts.append(pct); ps.append(pv)
        pcts = np.array(pcts); ps = np.array(ps)
        pct_pool, p_pool = locate(np.median(A_term), pooled)
        print(f"LOCATE1285 A_term cost={cost:.3%} per_seed_percentile_med={np.median(pcts):.2f} p10={np.percentile(pcts,10):.2f} p90={np.percentile(pcts,90):.2f} "
              f"min={pcts.min():.2f} max={pcts.max():.2f} per_seed_empirical_p_med={np.median(ps):.4f} p_p10={np.percentile(ps,10):.4f} p_p90={np.percentile(ps,90):.4f} "
              f"p_min={ps.min():.4f} p_max={ps.max():.4f} p_mean={ps.mean():.4f} seeds_p_le_0.05={int((ps<=0.05).sum())}/30 seeds_p_le_0.10={int((ps<=0.10).sum())}/30 "
              f"seeds_percentile_ge_90={int((pcts>=90).sum())}/30 seeds_percentile_le_50={int((pcts<=50).sum())}/30")
        print(f"LOCATE1285 A_term_median_pooled cost={cost:.3%} A_med={np.median(A_term):.4f} pooled_percentile={pct_pool:.2f} pooled_addone_p={p_pool:.4f} "
              f"placebo_ge_Amed_count={int((pooled>=np.median(A_term)).sum())}/{len(pooled)} (descriptive: pooled mixes pick seeds)")
        # weekly paired t location, per seed + pooled median
        wpcts, wps = [], []
        for sd in range(30):
            pct, pv = locate(A_pair_wt[sd], P_pair_wt[sd]); wpcts.append(pct); wps.append(pv)
        wpcts = np.array(wpcts); wps = np.array(wps)
        print(f"LOCATE1285 A_pair_weekly_t cost={cost:.3%} A_t_med={np.median(A_pair_wt):.2f} per_seed_percentile_med={np.median(wpcts):.2f} "
              f"p10={np.percentile(wpcts,10):.2f} p90={np.percentile(wpcts,90):.2f} per_seed_p_med={np.median(wps):.4f} seeds_p_le_0.05={int((wps<=0.05).sum())}/30 "
              f"placebo_pair_t_pooled_med={np.median(P_pair_wt):.2f}")
        # mdd location (higher = shallower)
        mpcts = np.array([locate(A_mdd[sd], P_mdd[sd])[0] for sd in range(30)])
        print(f"LOCATE1285 A_mdd cost={cost:.3%} A_mdd_med={np.median(A_mdd):.4f} per_seed_percentile_med={np.median(mpcts):.2f} "
              f"p10={np.percentile(mpcts,10):.2f} p90={np.percentile(mpcts,90):.2f} (percentile high=shallower than placebo)")

        # ---- paired diff distributions ----
        d_pa = (P_term - anch_term[:, None]).ravel()       # placebo - anchor, same seed
        d_ap = (A_term[:, None] - P_term).ravel()          # (a) - placebo, same seed
        r_pa = (P_term / anch_term[:, None]).ravel()
        r_ap = (A_term[:, None] / P_term).ravel()
        d_aa = A_term - anch_term
        print(f"PAIRDIFF1285 placebo_minus_anchor cost={cost:.3%} med={np.median(d_pa):+.4f} q10={np.percentile(d_pa,10):+.4f} q90={np.percentile(d_pa,90):+.4f} "
              f"q5={np.percentile(d_pa,5):+.4f} q95={np.percentile(d_pa,95):+.4f} share_pos={100*(d_pa>0).mean():.2f}% "
              f"ratio_med={np.median(r_pa):.4f} ratio_q10={np.percentile(r_pa,10):.4f} ratio_q90={np.percentile(r_pa,90):.4f} "
              f"vs_A_minus_anchor_med={np.median(d_aa):+.4f} share_placebo_diff_ge_same_seed_A_diff={100*np.mean(P_term-anch_term[:,None]>=d_aa[:,None]):.2f}%")
        print(f"PAIRDIFF1285 A_minus_placebo cost={cost:.3%} med={np.median(d_ap):+.4f} q10={np.percentile(d_ap,10):+.4f} q90={np.percentile(d_ap,90):+.4f} "
              f"q5={np.percentile(d_ap,5):+.4f} q95={np.percentile(d_ap,95):+.4f} share_pos={100*(d_ap>0).mean():.2f}% "
              f"ratio_med={np.median(r_ap):.4f} ratio_q10={np.percentile(r_ap,10):.4f} ratio_q90={np.percentile(r_ap,90):.4f}")
        # per-seed placebo median diff vs anchor (seed-level summary)
        print(f"PAIRDIFF1285 seed_level cost={cost:.3%} placebo_seedmed_minus_anchor_med={np.median(seed_med-anch_term):+.4f} "
              f"p10={np.percentile(seed_med-anch_term,10):+.4f} p90={np.percentile(seed_med-anch_term,90):+.4f} "
              f"A_minus_placebo_seedmed_med={np.median(A_term-seed_med):+.4f} p10={np.percentile(A_term-seed_med,10):+.4f} p90={np.percentile(A_term-seed_med,90):+.4f}")

    print("TRIALS1285 trials=1 placebo family (starts uniform gate-open, spacing>=11, k and 10k matched per seed/cost; 6000 paths @0.5% + 1500+1500 secondary = 9000 MC paths, MC size not parameter trials) + 1280 2 cells; 0 search, no selection, frozen unchanged; hist ~15000 param-set selection bias not removed, p uncorrected")
    print("NOTE1285 placebo starts gate-open by design while (a) starts need not be: placebo blocks cover more gate-open entry-days (printed), so placebo stopping is not exposure-identical to (a); placebo starts are path-independent (no loss-conditioning) by construction -- that is the null being tested; same 2021-2026 history reused, placebo distribution is over stop timing + pick redraw on fixed history, not over histories; seeds share one history, per-seed p values are not independent and are not combined; 2026-12-09..11 isST placeholder False/amount missing unverified; delisted final-crash completeness unverified; dividend adjustment unverified; slippage beyond fixed cost unverified; pseudo-OOS. Paper only, no orders.")
    print("DONE1285")

if __name__ == "__main__":
    main()
