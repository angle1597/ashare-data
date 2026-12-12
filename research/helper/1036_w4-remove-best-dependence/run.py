#!/usr/bin/env python3
"""1036 W4 dependence: remove best 3 / best 5% trades per seed (paper only).
Engine imported from ~/workspace/helper981/run.py (Panel, w4_events, run_w4);
panel ~/workspace/helper942 two npz; window 2021-01-04..2026-12-11; 30 seeds;
costs 0.25/0.5/1%. Zero new parameters, descriptive only.

Definitions (declared, accounting removal, NOT rerun):
- Single-trade net contribution rate net = f*(gross_r - cost), f=1wan lot
  fraction; trade factor = 1+net; W4 terminal = prod over trades of factor
  (single ticket sequential compounding; asserted vs engine eq[-1]).
- Best = largest net within that seed (ties: earlier entry first, stable sort).
- Best 5%: k = ceil(0.05 * n_trades_of_seed).
- Removal: removed trade factor set to 1 (return zeroed), no replacement pick,
  slot occupation / entry-exit dates unchanged. Because factors multiply and
  f depends only on entry price, removed terminal = baseline / prod(removed
  factors) exactly under this accounting. It is NOT a tradable rerun: a real
  rerun would free the slot for other signals on overlapping days.
- Event layer best-3 stocks: pool all picked trades across 30 seeds at each
  cost tier, group by stock (distinct), rank by sum over seed-picks of
  log(1+net) (total log contribution across seeds); remove ALL trades of the
  top-3 stocks in every seed (same accounting). Top-3 determined per tier.
"""
import os, sys, math, hashlib, warnings, importlib.util
warnings.filterwarnings('ignore')
import numpy as np
from collections import defaultdict

spec = importlib.util.spec_from_file_location(
    "eng981", os.path.expanduser("~/workspace/helper981/run.py"))
eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = eng.Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1036 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]
    by = eng.w4_events(p, a, b)
    print(f"WINDOW1036 {p.days[a]}..{p.days[b]} ndays={b-a+1} w4_signal_days={len(by)} w4_signals={sum(len(v) for v in by.values())}")
    print("CONV1036 accounting removal (factor set 1, no replacement, slot unchanged), not rerun; net=f*(gross-cost); best5pct k=ceil(0.05*n_seed); event best3 stocks by sum log(1+net) over 30-seed picks, remove all their trades per seed; trials=1 descriptive, 0 new params")
    expected = {0.0025: 4.8644, 0.005: 3.4146, 0.01: 1.6782}
    for cost in eng.COSTS:
        seeds = []  # per seed dict
        for sd in range(30):
            eq, tr = eng.run_w4(p, a, b, cost, sd, by)
            nets = np.array([t[5] * (t[3] - cost) for t in tr])  # f*(r-cost)
            term = float(np.prod(1 + nets))
            assert abs(term - eq[-1]) < 1e-9, (cost, sd, term, eq[-1])
            order = sorted(range(len(tr)), key=lambda j: (-nets[j], tr[j][0], tr[j][2]))
            k5 = int(math.ceil(0.05 * len(tr)))
            def removed(idxs):
                return term / float(np.prod(1 + nets[list(idxs)])) if idxs else term
            seeds.append(dict(sd=sd, tr=tr, nets=nets, term=term, order=order, k5=k5,
                              rm3=removed(order[:3]), rm5=removed(order[:k5]),
                              f0=int(sum(1 for t in tr if t[5] == 0))))
        base = np.array([s['term'] for s in seeds])
        bm, b10, b90 = q(base)
        assert abs(bm - expected[cost]) < 5e-5, (cost, bm, expected[cost])
        print(f"BASE1036 cost={cost:.3%} term_med={bm:.4f} p10={b10:.4f} p90={b90:.4f} expected_P2={expected[cost]:.4f} "
              f"ntr_med={np.median([len(s['tr']) for s in seeds]):.1f} ntr_min={min(len(s['tr']) for s in seeds)} ntr_max={max(len(s['tr']) for s in seeds)} "
              f"k5_med={np.median([s['k5'] for s in seeds]):.1f} k5_min={min(s['k5'] for s in seeds)} k5_max={max(s['k5'] for s in seeds)} "
              f"f0_per_seed_med={np.median([s['f0'] for s in seeds]):.1f} seeds_gt1={int((base>1).sum())}/30 seeds_ge2={int((base>=2).sum())}/30")
        for name, key in (("rm_best3", 'rm3'), ("rm_best5pct", 'rm5')):
            v = np.array([s[key] for s in seeds]); m, p10, p90 = q(v)
            ratio = v / base; rm_, r10, r90 = q(ratio)
            # share of log terminal removed, per seed (only where base>1)
            logshare = np.log(base / v) / np.log(base)
            print(f"REMOVE1036 cost={cost:.3%} {name} term_med={m:.4f} p10={p10:.4f} p90={p90:.4f} "
                  f"ratio_of_medians={m/bm:.4f} paired_ratio_med={rm_:.4f} paired_ratio_p10={r10:.4f} paired_ratio_p90={r90:.4f} "
                  f"seeds_gt1={int((v>1).sum())}/30 seeds_ge2={int((v>=2).sum())}/30 "
                  f"logshare_removed_med={np.median(logshare):.4f} logshare_p10={np.percentile(logshare,10):.4f} logshare_p90={np.percentile(logshare,90):.4f}")
        # best-trade net distribution (rank1/2/3, and k5-th)
        for rank in (1, 2, 3):
            vals = [s['nets'][s['order'][rank-1]] for s in seeds]
            m, p10, p90 = q(vals)
            print(f"BESTNET1036 cost={cost:.3%} rank{rank} net_med={m:.4f} p10={p10:.4f} p90={p90:.4f} min={min(vals):.4f} max={max(vals):.4f}")
        vals = [s['nets'][s['order'][s['k5']-1]] for s in seeds]
        m, p10, p90 = q(vals)
        print(f"BESTNET1036 cost={cost:.3%} rank_k5_last net_med={m:.4f} p10={p10:.4f} p90={p90:.4f} min={min(vals):.4f} max={max(vals):.4f}")
        # distinct stocks among per-seed best3
        from collections import Counter
        cnt = Counter(); syms3 = set()
        for s in seeds:
            for j in s['order'][:3]:
                cnt[p.syms[s['tr'][j][2]]] += 1; syms3.add(p.syms[s['tr'][j][2]])
        print(f"DISTINCT1036 cost={cost:.3%} per_seed_best3_slots=90 distinct_stocks={len(syms3)} "
              f"top_repeat=" + ",".join(f"{k}x{v}" for k, v in cnt.most_common(5)))
        # event layer: group all picks by stock
        agg = defaultdict(lambda: dict(logsum=0.0, picks=0, seeds=set(), nets=[]))
        for s in seeds:
            for t, net in zip(s['tr'], s['nets']):
                d = agg[t[2]]; d['logsum'] += math.log1p(net); d['picks'] += 1
                d['seeds'].add(s['sd']); d['nets'].append(net)
        ranked = sorted(agg.items(), key=lambda kv: -kv[1]['logsum'])
        print(f"EVENT1036 cost={cost:.3%} distinct_picked_stocks={len(ranked)} total_picks={sum(d['picks'] for _, d in ranked)}")
        for r, (i, d) in enumerate(ranked[:10], 1):
            print(f"EVENTTOP1036 cost={cost:.3%} rank{r} sym={p.syms[i]} logsum30seeds={d['logsum']:.4f} picks={d['picks']} "
                  f"seeds_picking={len(d['seeds'])}/30 net_mean={np.mean(d['nets']):.4f} net_med={np.median(d['nets']):.4f} net_max={max(d['nets']):.4f}")
        top3 = {i for i, _ in ranked[:3]}
        v = []
        nrm = []
        for s in seeds:
            idx = [j for j, t in enumerate(s['tr']) if t[2] in top3]
            nrm.append(len(idx))
            v.append(s['term'] / float(np.prod(1 + s['nets'][idx])) if idx else s['term'])
        v = np.array(v); m, p10, p90 = q(v); ratio = v / base; rm_, r10, r90 = q(ratio)
        print(f"REMOVE1036 cost={cost:.3%} rm_event_best3stocks term_med={m:.4f} p10={p10:.4f} p90={p90:.4f} "
              f"ratio_of_medians={m/bm:.4f} paired_ratio_med={rm_:.4f} paired_ratio_p10={r10:.4f} paired_ratio_p90={r90:.4f} "
              f"seeds_gt1={int((v>1).sum())}/30 seeds_ge2={int((v>=2).sum())}/30 "
              f"removed_trades_per_seed_med={np.median(nrm):.1f} min={min(nrm)} max={max(nrm)} "
              f"stocks=" + ",".join(p.syms[i] for i, _ in ranked[:3]))
        if cost == 0.005:
            for s in seeds:
                b3 = ",".join(f"{p.syms[s['tr'][j][2]]}@{p.days[s['tr'][j][0]]}:{s['nets'][j]:.4f}" for j in s['order'][:3])
                print(f"SEED1036 seed={s['sd']} n={len(s['tr'])} k5={s['k5']} base={s['term']:.4f} rm3={s['rm3']:.4f} rm5={s['rm5']:.4f} best3={b3}")
    print("TRIALS1036 trials=1; descriptive dependence (remove best3/best5pct/event best3 stocks), 0 new parameters, 0 search; engine 981, panel 942 ext; hist ~15000 param sets selection bias not removed")
    print("NOTE1036 accounting removal not tradable rerun (slot freed in reality, replacement unknown); best defined ex post by net=f*(gross-cost); "
          "2026-12-09..11 isST placeholder False/amount NaN unverified (942); dividend adjustment unverified; slippage/auction-band fill beyond fixed cost unverified; "
          "delisted final-crash completeness unverified; seeds share same signal pool, not independent samples. Paper only, no orders.")
    print("DONE1036")

if __name__ == "__main__":
    main()
