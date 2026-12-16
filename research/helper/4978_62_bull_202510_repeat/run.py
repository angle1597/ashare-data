#!/usr/bin/env python3
"""HELPER 4978: 62 bull 2025-10 two big winners cross-seed duplication audit (cont. 4973).

Question: 4973 showed 2025 bull is a two-month cluster (2025-07 broad +
2025-10 few big winners: per-seed Oct n median 2.0, mean median +0.2589,
pooled 61 rows / sum +19.0463 / share +0.3498 of 2025). Is the Oct side
the same few codes repeated across the 30 seeds?

Frozen caliber copied from 4973/4968 (no change, no scan):
- Ledger 4954 ledger_62_full_30seeds.csv, 20245 rows, 62_s00..62_s29,
  net_ret = gross - 0.005 (net@0.5%); net@0.25%=net+0.0025, net@1%=net-0.005
  by arithmetic only.
- r60(entry) = compounded EW main-board daily return over panel days
  [t-60, t-1]; panel cache_full5.npz + bs_aligned.npz point-in-time isST.
  Bull iff r60 > +0.10.
- Scope: entry month 2025-10, bull only, per seed; 2025 bull = residual base.
- top1 = largest net_ret Oct trade within that seed (ties: first by
  entry_date,code; tie count printed). top1 share vs Oct sum (flagged when
  Oct sum <=0) and vs 2025 sum (all positive in 4973).
- Drop-top1 residual: 2025 bull rows minus that one trade (sum/mean), and
  Oct-only residual for reference.
- Duplication: distinct codes / (code,entry_date) trades pooled, rows and
  seed-coverage per code, pairwise seed code-set intersection/Jaccard,
  top1-code identity counter, pooled per-code sum share of Oct/2025.
Audit only: formal_pass=0, no filter/threshold derived. Trials: 1.
30 seeds share candidate pool/calendar, NOT independent; no t reported.
"""
import csv, hashlib, math, os
from collections import Counter, defaultdict
from itertools import combinations
import numpy as np

LEDGER = os.path.expanduser(
    '~/workspace/goals/goal-4/hidden_files/helper-1007-1216/'
    '4954_62_ledger_full/ledger_62_full_30seeds.csv')
PANEL = os.path.expanduser('~/workspace/18w-work/data/cache_full5.npz')
BS = os.path.expanduser('~/workspace/18w-work/bs_aligned.npz')
EXPECT_ROWS = 20245
EXPECT_SEEDS = [f'62_s{i:02d}' for i in range(30)]
OCT = '2025-10'

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def dist(v):
    a = np.array(v, float)
    return (float(np.median(a)), float(np.percentile(a, 10)),
            float(np.percentile(a, 90)), float(a.min()), float(a.max()))
def fmt(name, v, f='{:+.4f}'):
    m, p10, p90, lo, hi = dist(v)
    print(f'{name}: med={f.format(m)} p10={f.format(p10)} p90={f.format(p90)} '
          f'min={f.format(lo)} max={f.format(hi)} (n_seeds={len(v)})')
    return m

def main():
    for p in [LEDGER, PANEL, BS]:
        print(f'input {p} sha256={sha(p)}')
    rows = list(csv.DictReader(open(LEDGER)))
    assert len(rows) == EXPECT_ROWS
    assert sorted({r['candidate_id'] for r in rows}) == EXPECT_SEEDS
    print(f'ledger_rows={len(rows)} seeds=30 entry_range='
          f'{min(r["entry_date"] for r in rows)}..{max(r["entry_date"] for r in rows)}')

    d = np.load(PANEL, allow_pickle=False); b = np.load(BS, allow_pickle=False)
    days = [str(x)[:10] for x in d['days']]
    assert days == [str(x)[:10] for x in b['days']]
    assert list(d['syms']) == list(b['syms'])
    C = d['C'].astype(float); isST = b['isST']; T, N = C.shape
    print(f'panel T={T} N={N} days {days[0]}..{days[-1]}')
    prev, cur = C[:-1], C[1:]
    ok = np.isfinite(prev) & np.isfinite(cur) & (prev > 0) & (~isST[1:])
    R = np.where(ok, cur / np.where(ok, prev, 1.0) - 1.0, np.nan)
    ew = np.nanmean(R, axis=1)
    csum = np.concatenate([[0.0], np.cumsum(np.log1p(ew))])
    def r60(t):
        return None if t < 61 else math.exp(csum[t-1] - csum[t-61]) - 1.0
    day_idx = {day: i for i, day in enumerate(days)}

    bull = defaultdict(list)   # seed -> list of dicts
    n_reg = Counter()
    for r in rows:
        t = day_idx.get(r['entry_date'])
        rv = r60(t) if t is not None else None
        reg = ('unclassified' if rv is None else
               'bull' if rv > 0.10 else 'bear' if rv < -0.10 else 'sideways')
        n_reg[reg] += 1
        if reg == 'bull':
            bull[r['candidate_id']].append(
                {'code': r['code'], 'entry': r['entry_date'],
                 'exit': r['exit_date'], 'net': float(r['net_ret'])})
    print(f'regime_rows={dict(n_reg)} total={sum(n_reg.values())}')
    assert sum(n_reg.values()) == EXPECT_ROWS and n_reg['unclassified'] == 0

    y2025 = {s: [x for x in bull[s] if x['entry'][:4] == '2025'] for s in EXPECT_SEEDS}
    oct_ = {s: [x for x in y2025[s] if x['entry'][:7] == OCT] for s in EXPECT_SEEDS}
    pooled25 = [x for s in EXPECT_SEEDS for x in y2025[s]]
    pooled_oct = [x for s in EXPECT_SEEDS for x in oct_[s]]
    print(f'funnel ledger={len(rows)} bull={sum(len(bull[s]) for s in EXPECT_SEEDS)} '
          f'2025bull_pooled={len(pooled25)} 2025-10bull_pooled={len(pooled_oct)}')

    # --- 4973 anchors (2025 / 2025-10) ---
    def med(v): return float(np.median(v))
    anchors = [
        ('2025_n_median', med([len(y2025[s]) for s in EXPECT_SEEDS]), 57.0, '{:.1f}'),
        ('2025_sum_median', med([sum(x['net'] for x in y2025[s]) for s in EXPECT_SEEDS]), 1.8008, '{:+.4f}'),
        ('2025_mean_median', med([sum(x['net'] for x in y2025[s]) / len(y2025[s]) for s in EXPECT_SEEDS]), 0.0316, '{:+.4f}'),
        ('oct_n_median', med([len(oct_[s]) for s in EXPECT_SEEDS]), 2.0, '{:.1f}'),
        ('oct_sum_median', med([sum(x['net'] for x in oct_[s]) for s in EXPECT_SEEDS]), 0.6620, '{:+.4f}'),
        ('oct_mean_median', med([sum(x['net'] for x in oct_[s]) / len(oct_[s]) for s in EXPECT_SEEDS]), 0.2589, '{:+.4f}'),
        ('oct_share2025_median', med([sum(x['net'] for x in oct_[s]) /
                                      sum(x['net'] for x in y2025[s]) for s in EXPECT_SEEDS]), 0.3568, '{:+.4f}'),
        ('oct_seeds_mean_positive', sum(sum(x['net'] for x in oct_[s]) > 0 for s in EXPECT_SEEDS), 28, '{:.0f}'),
        ('pooled2025_n', len(pooled25), 1703, '{:.0f}'),
        ('pooled2025_sum', sum(x['net'] for x in pooled25), 54.4516, '{:+.4f}'),
        ('pooled_oct_n', len(pooled_oct), 61, '{:.0f}'),
        ('pooled_oct_sum', sum(x['net'] for x in pooled_oct), 19.0463, '{:+.4f}'),
        ('pooled_oct_share2025', sum(x['net'] for x in pooled_oct) /
         sum(x['net'] for x in pooled25), 0.3498, '{:+.4f}'),
    ]
    for name, val, exp, f in anchors:
        print(f'anchor {name}={f.format(val)} vs 4973 {f.format(exp)} diff={val-exp:+.4f}')
        assert abs(round(val, 4) - exp) < 0.00005, (name, val, exp)
    print('anchors_all_match_4973_at_4dp=1')

    # --- per-seed Oct / top1 / drop-top1 ---
    agg = defaultdict(list)
    top1_counter, top1_trade_counter = Counter(), Counter()
    print('\nper-seed 2025-10 bull and top1 (net@0.5%):')
    print('seed oct_n oct_sum oct_mean top1_code top1_entry top1_exit top1_net '
          'top1_share_oct top1_share_2025 sum2025 mean2025 '
          'drop_top1_2025_n drop_top1_2025_sum drop_top1_2025_mean '
          'drop_top1_oct_sum drop_top1_oct_mean')
    for s in EXPECT_SEEDS:
        o = sorted(oct_[s], key=lambda x: (x['entry'], x['code']))
        y = y2025[s]
        oct_sum = sum(x['net'] for x in o); sum25 = sum(x['net'] for x in y)
        top_net = max(x['net'] for x in o)
        ties = [x for x in o if x['net'] == top_net]
        top1 = ties[0]
        agg['top1_ties'].append(len(ties))
        share_oct = top_net / oct_sum if oct_sum > 0 else float('nan')
        share_25 = top_net / sum25 if sum25 != 0 else float('nan')
        resid25 = [x for x in y if x is not top1] if False else None
        # drop exactly one occurrence: remove first matching object identity in y
        resid25 = list(y)
        for i, x in enumerate(resid25):
            if x['code'] == top1['code'] and x['entry'] == top1['entry'] \
               and x['net'] == top_net:
                del resid25[i]; break
        assert len(resid25) == len(y) - 1
        resid_oct_sum = oct_sum - top_net
        resid_oct_mean = resid_oct_sum / (len(o) - 1) if len(o) > 1 else float('nan')
        top1_counter[top1['code']] += 1
        top1_trade_counter[(top1['code'], top1['entry'])] += 1
        for k, v in [('oct_n', len(o)), ('oct_sum', oct_sum),
                     ('oct_mean', oct_sum / len(o)), ('top1_net', top_net),
                     ('top1_share_2025', share_25), ('sum2025', sum25),
                     ('mean2025', sum25 / len(y)),
                     ('drop_top1_2025_sum', sum(x['net'] for x in resid25)),
                     ('drop_top1_2025_mean', sum(x['net'] for x in resid25) / len(resid25)),
                     ('drop_top1_oct_sum', resid_oct_sum)]:
            agg[k].append(v)
        if oct_sum > 0:
            agg['top1_share_oct_posdenom'].append(share_oct)
        if len(o) > 1:
            agg['drop_top1_oct_mean'].append(resid_oct_mean)
        print(f"{s} {len(o):2d} {oct_sum:+.4f} {oct_sum/len(o):+.4f} "
              f"{top1['code']} {top1['entry']} {top1['exit']} {top_net:+.4f} "
              f"{share_oct:+.4f} {share_25:+.4f} {sum25:+.4f} {sum25/len(y):+.4f} "
              f"{len(resid25):2d} {sum(x['net'] for x in resid25):+.4f} "
              f"{sum(x['net'] for x in resid25)/len(resid25):+.4f} "
              f"{resid_oct_sum:+.4f} {resid_oct_mean:+.4f}")
    print(f"top1_tie_seeds_gt1={sum(v>1 for v in agg['top1_ties'])}/30")
    print(f"seeds_oct_sum_nonpositive={sum(v<=0 for v in agg['oct_sum'])}/30 "
          f"(top1_share_oct undefined/flagged for those)")

    print('\n30-seed distribution (net@0.5% unless noted):')
    fmt('oct_n', agg['oct_n'], '{:.1f}')
    fmt('oct_sum', agg['oct_sum'])
    fmt('oct_mean', agg['oct_mean'])
    fmt('top1_net', agg['top1_net'])
    fmt('top1_share_of_oct_sum_posdenom_only', agg['top1_share_oct_posdenom'], '{:+.4f}')
    fmt('top1_share_of_2025_sum', agg['top1_share_2025'], '{:+.4f}')
    fmt('mean2025', agg['mean2025'])
    fmt('drop_top1_2025_sum', agg['drop_top1_2025_sum'])
    fmt('drop_top1_2025_mean', agg['drop_top1_2025_mean'])
    print(f"seeds_drop_top1_2025_mean_positive="
          f"{sum(v>0 for v in agg['drop_top1_2025_mean'])}/30")
    fmt('drop_top1_oct_sum', agg['drop_top1_oct_sum'])
    fmt('drop_top1_oct_mean_n_gt_1_only', agg['drop_top1_oct_mean'])
    # cost arithmetic on drop-top1 2025 mean: per-trade shift
    for label, shift in [('net@0.25%', +0.0025), ('net@1%', -0.0050)]:
        fmt(f'drop_top1_2025_mean_{label}',
            [v + shift for v in agg['drop_top1_2025_mean']])
        fmt(f'oct_mean_{label}', [v + shift for v in agg['oct_mean']])
    print(f'top1_code_identity_across_seeds={dict(top1_counter.most_common())}')
    print(f'top1_trade_code_entry_across_seeds='
          f'{dict(top1_trade_counter.most_common())}')

    # --- duplication pooled ---
    code_rows = Counter(x['code'] for x in pooled_oct)
    code_seeds = defaultdict(set)
    code_sum = defaultdict(float)
    trade_rows = Counter((x['code'], x['entry']) for x in pooled_oct)
    trade_net = {}
    for s in EXPECT_SEEDS:
        for x in oct_[s]:
            code_seeds[x['code']].add(s)
            code_sum[x['code']] += x['net']
            trade_net[(x['code'], x['entry'])] = x['net']
    oct_pooled_sum = sum(x['net'] for x in pooled_oct)
    sum25_pooled = sum(x['net'] for x in pooled25)
    print(f"\nduplication pooled: rows={len(pooled_oct)} "
          f"distinct_codes={len(code_rows)} "
          f"distinct_code_entry_trades={len(trade_rows)} "
          f"rows_per_distinct_code={len(pooled_oct)/len(code_rows):.4f} "
          f"rows_per_distinct_trade={len(pooled_oct)/len(trade_rows):.4f}")
    print('per-code pooled (code rows seeds_covered entries sum share_oct share_2025):')
    for code, n in code_rows.most_common():
        entries = sorted({x['entry'] for x in pooled_oct if x['code'] == code})
        print(f"{code} rows={n} seeds={len(code_seeds[code])}/30 "
              f"entries={entries} sum={code_sum[code]:+.4f} "
              f"share_oct={code_sum[code]/oct_pooled_sum:+.4f} "
              f"share_2025={code_sum[code]/sum25_pooled:+.4f}")
    print('per distinct trade pooled (code entry rows=seeds net_each sum share_oct):')
    for (code, entry), n in sorted(trade_rows.items(),
                                   key=lambda kv: -trade_net[kv[0]] * kv[1]):
        print(f"{code} {entry} rows={n} net_each={trade_net[(code, entry)]:+.4f} "
              f"sum={n*trade_net[(code, entry)]:+.4f} "
              f"share_oct={n*trade_net[(code, entry)]/oct_pooled_sum:+.4f}")
    # cumulative code share sorted by pooled sum desc
    ranked = sorted(code_sum.items(), key=lambda kv: -kv[1])
    cum = 0.0
    print('cumulative pooled Oct sum share by code rank (by pooled sum desc):')
    for i, (code, v) in enumerate(ranked, 1):
        cum += v
        print(f"top{i}_codes cum_share_oct={cum/oct_pooled_sum:+.4f} "
              f"cum_share_2025={cum/sum25_pooled:+.4f} last_code={code}")
    # seed code-set overlap
    sets = {s: {x['code'] for x in oct_[s]} for s in EXPECT_SEEDS}
    inter, jac = [], []
    for a, b_ in combinations(EXPECT_SEEDS, 2):
        i = len(sets[a] & sets[b_]); u = len(sets[a] | sets[b_])
        inter.append(i); jac.append(i / u if u else float('nan'))
    print(f"\npairwise seed Oct code-set overlap (435 pairs): "
          f"intersection mean={np.mean(inter):.4f} median={np.median(inter):.1f} "
          f"min={min(inter)} max={max(inter)} "
          f"pairs_intersection_ge1={sum(v>=1 for v in inter)}/435 "
          f"pairs_identical_sets={sum(v==1.0 for v in jac)}/435 "
          f"jaccard mean={np.mean(jac):.4f} median={np.median(jac):.4f}")
    fmt('seed_distinct_oct_codes', [len(sets[s]) for s in EXPECT_SEEDS], '{:.1f}')
    patterns = Counter(tuple(sorted(sets[s])) for s in EXPECT_SEEDS)
    print(f'seed_oct_code_set_patterns={dict(patterns.most_common())}')
    # within-seed duplicate code?
    print(f"seeds_with_same_code_twice_in_oct="
          f"{sum(len(oct_[s]) != len(sets[s]) for s in EXPECT_SEEDS)}/30")
    # descriptive control: 2025 non-Oct
    non_oct = [x for x in pooled25 if x['entry'][:7] != OCT]
    print(f"\ncontrol_descriptive 2025_non_oct_pooled n={len(non_oct)} "
          f"sum={sum(x['net'] for x in non_oct):+.4f} "
          f"mean={sum(x['net'] for x in non_oct)/len(non_oct):+.4f} "
          f"vs oct_pooled n={len(pooled_oct)} sum={oct_pooled_sum:+.4f} "
          f"mean={oct_pooled_sum/len(pooled_oct):+.4f} (pooled, NOT independent, no t)")
    print('\nformal_pass=0 audit only; no filter derived; trials: 1 definition set.')

if __name__ == '__main__':
    main()
