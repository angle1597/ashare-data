#!/usr/bin/env python3
"""1047 W4 en+2 neighbourhood-cell dependence (paper only, no orders).

Question: helper1033's highest of 15 post-hoc cells was en+2 / rp60<=0.5 /
band[0.96,0.97] (0.5% terminal median 4.9594 vs frozen en+1 baseline 3.4146).
This item only describes that cell's dependence: accounting removal of the
best 3 trades / best 5% of trades per seed (helper1036 convention), yearly
factors, and yearly comparison vs the frozen en+1 baseline. It is NOT
parameter selection and does NOT make en+2 a new main line: en+2 was chosen
ex post as the maximum of 1033's 15 cells (selection bias inherited), on top
of the historical ~15000 parameter sets.

Engine imported from ~/workspace/helper981/run.py (Panel/run_w4/w4_events/
summarize/weekly_log/stats/mdd; 945/949/955 lineage). Panel 942 ext
2021-01-04..2026-12-11 (2026-12-09..11 isST placeholder False, amount/
turnover NaN, unverified). 30 seeds, costs 0.25/0.5/1% roundtrip.
Only change vs frozen engine: w4_events_param copied from helper1033 (exit
starts en+hold, rp60 cap and band exposed); here hold in {1,2}, rp60<=0.5,
band[0.96,0.97] fixed. run_w4 imported unchanged (single ticket, 1wan
100-share lot fraction f, f=0 occupies ticket, entry blocked while holding
and on exit day, limit-down/no-price exit defer).

Removal (1036 accounting convention, NOT a rerun): net=f*(gross-cost),
trade factor=1+net, terminal=prod of factors (asserted vs engine eq[-1]).
Best = largest net in seed (ties: earlier entry first). Best 5%:
k=ceil(0.05*n_seed). Removed factor set to 1, no replacement pick, slot
occupation and entry/exit dates unchanged; removed terminal =
baseline/prod(removed factors) exactly. A real rerun would free the slot
for other signals, so removed terminals are dependence description only,
not tradable, not a filter rule.
Removed curve (for yearly/segment/mdd/weekly cuts): original eq divided,
per removed trade, by its MTM factor 1+f*(Cf[t]/px-1) while held
(en<=t<x) and by 1+net from exit day on (t>=x); asserted terminal equals
the accounting removed terminal. Yearly/segment factors are per-seed curve
cuts, median across seeds (981 summarize convention); 2026 to 2026-12-11,
December incomplete.
Reconciliation asserted: en+2 0.5% terminal median 4.9594 (1033 highest
cell), en+1 baseline 3.4146 (1005 W4 leg); three cost tiers both cells.
Offline, local npz only. trials: this item 1 descriptive question, zero new
parameters; inherited selection = max of 1033's 15 cells."""
import os, math, hashlib, warnings, importlib.util
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np
spec = importlib.util.spec_from_file_location("h981", os.path.expanduser('~/workspace/helper981/run.py'))
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)
Panel, run_w4, w4_events = h.Panel, h.run_w4, h.w4_events
summarize, weekly_log, mdd, stats = h.summarize, h.weekly_log, h.mdd, h.stats
COSTS = [0.0025, 0.005, 0.01]
EXPECTED = {(1, 0.0025): 4.8644, (1, 0.005): 3.4146, (1, 0.01): 1.6782,
            (2, 0.0025): 6.6627, (2, 0.005): 4.9594, (2, 0.01): 2.7422}

def sha(f): return hashlib.sha256(open(f, 'rb').read()).hexdigest()
def q(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

def w4_events_param(p, a, b, hold, rp_cap, lo, hi):
    # Copy of helper1033 w4_events_param (itself a copy of 981 w4_events with
    # hold/rp_cap/band exposed); all other filters/defer logic unchanged.
    by = {}
    for en in range(max(a, 2), b):
        cnd = np.where(p.LU[en-1] & ~p.LU[en-2] & p.main & p.valid[en-1] & ~p.ISST[en-1]
                       & (p.Cf[en-1] >= 3) & np.isfinite(p.rp60[en-1])
                       & (p.rp60[en-1] <= rp_cap))[0]
        lst = []
        for i in cnd:
            if not np.isfinite(p.O[en, i]) or p.O[en, i] <= 0: continue
            op = p.O[en, i] / p.Cf[en-1, i]
            if not (lo <= op <= hi): continue
            x = en + hold
            while x < p.T and (not np.isfinite(p.C[x, i]) or (p.valid[x, i] and p.R[x, i] <= -0.095)): x += 1
            if x >= p.T: continue
            lst.append((int(i), float(op), x))
        if lst: by[en] = lst
    return by

def removed_curve(p, a, eq, tr, nets, idxs):
    adj = eq.astype(float).copy()
    for j in idxs:
        en, x, i, r, capb, f, px = tr[j]
        div = np.ones(len(eq))
        if x > en:
            div[en-a:x-a] = 1 + f * (p.Cf[en:x, i] / px - 1)
        div[x-a:] = 1 + nets[j]
        adj = adj / div
    return adj

def yearly(eqs, ret_yrs):
    eqs = np.asarray(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    out = {}
    for y in range(2021, 2027):
        out[y] = np.prod(1 + rets[:, ret_yrs == y], axis=1)
    out['21-23'] = np.prod(1 + rets[:, ret_yrs <= 2023], axis=1)
    out['24-26'] = np.prod(1 + rets[:, ret_yrs >= 2024], axis=1)
    return out

def main():
    ext = os.path.expanduser('~/workspace/helper942')
    p = Panel(f"{ext}/cache_full5_v3_ext.npz", f"{ext}/bs_aligned_v3_ext.npz")
    for f in p.files: print(f"MANIFEST1047 {f} sha256={sha(f)} bytes={os.path.getsize(f)}")
    a = p.di["2021-01-04"]; b = p.di["2026-12-11"]; dates = p.days[a:b+1]
    ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
    print(f"WINDOW1047 {dates[0]}..{dates[-1]} ndays={b-a+1}")
    print("CONV1047 en+2 cell = helper1033 highest of 15 post-hoc cells (en+2/rp60<=0.5/band[0.96,0.97]); "
          "dependence only, NOT parameter selection, NOT new main line; accounting removal best3/best5pct "
          "k=ceil(0.05*n_seed) per 1036 (factor set 1, no replacement, slot unchanged, not rerun); "
          "removed curve divides out MTM factor while held and 1+net from exit; yearly/segment = per-seed "
          "curve cuts median across 30 seeds (981 summarize); 2026 to 2026-12-11 partial")
    ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
    print(f"EW1047 term={ew[-1]:.4f} mdd={mdd(ew):.4f} nweeks={len(ew_w)} "
          f"yr2026={np.prod(1+p.mret[a+1:b+1][ret_yrs==2026]):.4f}")

    bys = {}
    for hold in (1, 2):
        bys[hold] = w4_events_param(p, a, b, hold, 0.5, 0.96, 0.97)
    assert bys[1] == w4_events(p, a, b), "en+1 events differ from frozen w4_events"
    for hold in (1, 2):
        print(f"EVENTS1047 hold=en+{hold} signals={sum(len(v) for v in bys[hold].values())} "
              f"signal_days={len(bys[hold])} rp60<=0.5 band=[0.96,0.97]")

    store = {}   # (hold,cost) -> dict with per-seed records and eq arrays
    for hold in (1, 2):
        for cost in COSTS:
            seeds, eqs = [], []
            for sd in range(30):
                eq, tr = run_w4(p, a, b, cost, sd, bys[hold])
                nets = np.array([t[5] * (t[3] - cost) for t in tr])
                term = float(np.prod(1 + nets))
                assert abs(term - eq[-1]) < 1e-9, (hold, cost, sd, term, eq[-1])
                order = sorted(range(len(tr)), key=lambda j: (-nets[j], tr[j][0], tr[j][2]))
                k5 = int(math.ceil(0.05 * len(tr)))
                rec = dict(sd=sd, tr=tr, nets=nets, term=term, order=order, k5=k5,
                           f0=int(sum(1 for t in tr if t[5] == 0)))
                for name, idxs in (('rm3', order[:3]), ('rm5', order[:k5])):
                    adj = removed_curve(p, a, eq, tr, nets, idxs)
                    expect = term / float(np.prod(1 + nets[list(idxs)]))
                    assert abs(adj[-1] - expect) < 1e-9, (hold, cost, sd, name, adj[-1], expect)
                    rec[name] = expect; rec[name + '_eq'] = adj
                seeds.append(rec); eqs.append(eq)
            eqs = np.array(eqs)
            base = np.array([s['term'] for s in seeds]); bm, b10, b90 = q(base)
            exp = EXPECTED[(hold, cost)]
            assert abs(bm - exp) < 5e-5, (hold, cost, bm, exp)
            dm = stats([mdd(e) for e in eqs])[0]
            print(f"BASE1047 hold=en+{hold} cost={cost:.3%} term_med={bm:.4f} p10={b10:.4f} p90={b90:.4f} "
                  f"expected={exp:.4f} diff={bm-exp:+.4f} mdd_med={dm:.4f} "
                  f"ntr_med={np.median([len(s['tr']) for s in seeds]):.1f} "
                  f"ntr_min={min(len(s['tr']) for s in seeds)} ntr_max={max(len(s['tr']) for s in seeds)} "
                  f"k5_med={np.median([s['k5'] for s in seeds]):.1f} "
                  f"k5_min={min(s['k5'] for s in seeds)} k5_max={max(s['k5'] for s in seeds)} "
                  f"f0_med={np.median([s['f0'] for s in seeds]):.1f} "
                  f"seeds_gt1={int((base>1).sum())}/30 seeds_ge2={int((base>=2).sum())}/30")
            for name in ('rm3', 'rm5'):
                v = np.array([s[name] for s in seeds]); m, p10, p90 = q(v)
                ratio = v / base; rm_, r10, r90 = q(ratio)
                logshare = np.log(base / v) / np.log(base)
                adj_eqs = np.array([s[name + '_eq'] for s in seeds])
                adm = stats([mdd(e) for e in adj_eqs])[0]
                kk = 3 if name == 'rm3' else int(np.median([s['k5'] for s in seeds]))
                print(f"REMOVE1047 hold=en+{hold} cost={cost:.3%} {name} k_med={kk} term_med={m:.4f} "
                      f"p10={p10:.4f} p90={p90:.4f} ratio_of_medians={m/bm:.4f} "
                      f"paired_ratio_med={rm_:.4f} paired_ratio_p10={r10:.4f} paired_ratio_p90={r90:.4f} "
                      f"seeds_gt1={int((v>1).sum())}/30 seeds_ge2={int((v>=2).sum())}/30 "
                      f"logshare_removed_med={np.median(logshare):.4f} "
                      f"logshare_p10={np.percentile(logshare,10):.4f} logshare_p90={np.percentile(logshare,90):.4f} "
                      f"mdd_med_removedcurve={adm:.4f}")
            store[(hold, cost)] = dict(seeds=seeds, eqs=eqs, base=base)

    # 0.5% detail: curves, yearly, best-trade shape, seed rows (en+2)
    cost = 0.005
    curves = {}
    for hold in (1, 2):
        st = store[(hold, cost)]
        curves[(hold, 'base')] = st['eqs']
        for name in ('rm3', 'rm5'):
            curves[(hold, name)] = np.array([s[name + '_eq'] for s in st['seeds']])
        for name in ('base', 'rm3', 'rm5'):
            summarize(f"hold=en+{hold} {name} cost=0.500%", curves[(hold, name)], dates, ret_yrs, ew_w)
    yf = {k: yearly(v, ret_yrs) for k, v in curves.items()}
    for y in list(range(2021, 2027)) + ['21-23', '24-26']:
        e1 = yf[(1, 'base')][y]; e2 = yf[(2, 'base')][y]
        r3 = yf[(2, 'rm3')][y]; r5 = yf[(2, 'rm5')][y]
        print(f"YEAR1047 period={y} cost=0.500% en1_base_med={np.median(e1):.4f} en2_base_med={np.median(e2):.4f} "
              f"en2_rm3_med={np.median(r3):.4f} en2_rm5_med={np.median(r5):.4f} "
              f"en2/en1_ratio_of_medians={np.median(e2)/np.median(e1):.4f} "
              f"en2/en1_paired_ratio_med={np.median(e2/e1):.4f} "
              f"en2_gt_en1_seeds={int((e2>e1).sum())}/30 "
              f"en2rm3/en1_paired_ratio_med={np.median(r3/e1):.4f} en2rm3_gt_en1_seeds={int((r3>e1).sum())}/30 "
              f"en2rm5/en1_paired_ratio_med={np.median(r5/e1):.4f} en2rm5_gt_en1_seeds={int((r5>e1).sum())}/30")
    # terminal paired en+2 vs en+1 (same seed index, different pools: cascade)
    for c in COSTS:
        e1 = store[(1, c)]['base']; e2 = store[(2, c)]['base']
        r3 = np.array([s['rm3'] for s in store[(2, c)]['seeds']])
        r5 = np.array([s['rm5'] for s in store[(2, c)]['seeds']])
        print(f"PAIRED1047 cost={c:.3%} en2/en1_term_ratio_of_medians={np.median(e2)/np.median(e1):.4f} "
              f"paired_ratio_med={np.median(e2/e1):.4f} en2_gt_en1_seeds={int((e2>e1).sum())}/30 "
              f"en2rm3_vs_en1base_paired_med={np.median(r3/e1):.4f} en2rm3_gt_en1_seeds={int((r3>e1).sum())}/30 "
              f"en2rm5_vs_en1base_paired_med={np.median(r5/e1):.4f} en2rm5_gt_en1_seeds={int((r5>e1).sum())}/30")
    # best-trade shape, en+2 vs en+1, 0.5%
    for hold in (1, 2):
        seeds = store[(hold, cost)]['seeds']
        for rank in (1, 2, 3):
            vals = [s['nets'][s['order'][rank-1]] for s in seeds]
            m, p10, p90 = q(vals)
            print(f"BESTNET1047 hold=en+{hold} cost=0.500% rank{rank} net_med={m:.4f} p10={p10:.4f} "
                  f"p90={p90:.4f} min={min(vals):.4f} max={max(vals):.4f}")
        vals = [s['nets'][s['order'][s['k5']-1]] for s in seeds]
        m, p10, p90 = q(vals)
        print(f"BESTNET1047 hold=en+{hold} cost=0.500% rank_k5_last net_med={m:.4f} p10={p10:.4f} "
              f"p90={p90:.4f} min={min(vals):.4f} max={max(vals):.4f}")
        cnt = Counter(); syms3 = set()
        for s in seeds:
            for j in s['order'][:3]:
                cnt[p.syms[s['tr'][j][2]]] += 1; syms3.add(p.syms[s['tr'][j][2]])
        print(f"DISTINCT1047 hold=en+{hold} cost=0.500% per_seed_best3_slots=90 distinct_stocks={len(syms3)} "
              f"top_repeat=" + ",".join(f"{k}x{v}" for k, v in cnt.most_common(6)))
        # exit-year of removed best trades (where dependence sits in time)
        for name, kk in (('rm3', 3), ('rm5', None)):
            yc = Counter()
            for s in seeds:
                idxs = s['order'][:3] if kk else s['order'][:s['k5']]
                for j in idxs:
                    yc[int(p.days[s['tr'][j][1]][:4])] += 1
            print(f"REMOVEDYEAR1047 hold=en+{hold} cost=0.500% {name} exit_year_counts=" +
                  ",".join(f"{y}:{yc.get(y,0)}" for y in range(2021, 2027)))
    for s in store[(2, cost)]['seeds']:
        b3 = ",".join(f"{p.syms[s['tr'][j][2]]}@{p.days[s['tr'][j][0]]}->{p.days[s['tr'][j][1]]}:{s['nets'][j]:.4f}"
                      for j in s['order'][:3])
        print(f"SEED1047 hold=en+2 seed={s['sd']} n={len(s['tr'])} k5={s['k5']} base={s['term']:.4f} "
              f"rm3={s['rm3']:.4f} rm5={s['rm5']:.4f} best3={b3}")
    print("TRIALS1047 trials=1 descriptive dependence question, 0 new parameters, 0 search in this item; "
          "BUT en+2 cell itself is the ex-post maximum of helper1033's 15 neighbourhood cells (inherited "
          "selection, trials>=15 for the cell choice) and historical ~15000 param sets bias not removed; "
          "dependence test does not constitute parameter selection or a new main line; frozen baseline "
          "en+1/rp60<=0.5/[0.96,0.97] unchanged")
    print("NOTE1047 accounting removal not tradable rerun (slot freed in reality, replacement unknown); "
          "best defined ex post by net=f*(gross-cost); en+2 holds one extra day so it blocks more entry "
          "days (fewer trades) and same-seed pools cascade, paired-seed is not same-ticket; "
          "2026-12-09..11 isST placeholder False/amount NaN unverified (942); dividend adjustment "
          "unverified; slippage/auction-band fill beyond fixed cost unverified; delisted final-crash "
          "completeness unverified; seeds share same signal pool, not independent samples; true OOS "
          "unverified. Paper only, no orders.")
    print("DONE1047")

if __name__ == "__main__":
    main()
