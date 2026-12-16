#!/usr/bin/env python3
"""HELPER 4963: 62 bull-segment return concentration (cont. 4958).

Question: is the 4958 bull-segment median mean net +0.0249 (per seed,
net@0.5%) carried by a single calendar-month cluster?

Frozen caliber copied from 4958/4953/4954 (no change, no scan):
- Ledger 4954 ledger_62_full_30seeds.csv, 20245 rows, 62_s00..62_s29,
  net_ret = gross - 0.005.
- r60(entry) = compounded EW main-board daily return over panel days
  [t-60, t-1]; panel cache_full5.npz + bs_aligned.npz point-in-time isST,
  identical construction to 4958 run.py. Bull iff r60 > +0.10.
- Month = entry_date[:7] (entry calendar month). Per seed, bull rows are
  grouped by month: n_m, sum_m = sum(net_ret), mean_m.
- top month (primary, contribution definition) = month with max sum_m.
  top_share = sum_top / sum_all_bull (per seed; defined, bull sum>0 check).
  drop-top mean = (sum_all - sum_top) / (n_all - n_top).
  Also reported for context only: top month by mean_m (n_m>=1, no threshold
  invented), top3 share (sum of 3 largest sum_m / sum_all), drop-top3 mean,
  number of distinct bull entry months per seed, pooled (30-seed rows,
  non-independent) monthly table top rows.
- Summary across 30 seeds: median/p10/p90/min/max. Seeds share candidate
  pool/calendar -> interval = draw noise only, not independent samples.
Audit only: formal_pass=0, no filter/threshold derived, no month excluded
from any strategy.
"""
import csv, hashlib, math, os, statistics as st
from collections import Counter, defaultdict
import numpy as np

LEDGER = os.path.expanduser(
    '~/workspace/goals/goal-4/hidden_files/helper-1007-1216/'
    '4954_62_ledger_full/ledger_62_full_30seeds.csv')
PANEL = os.path.expanduser('~/workspace/18w-work/data/cache_full5.npz')
BS = os.path.expanduser('~/workspace/18w-work/bs_aligned.npz')
EXPECT_ROWS = 20245
EXPECT_SEEDS = [f'62_s{i:02d}' for i in range(30)]

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def dist(v):
    a = np.array(v, float)
    return (float(np.median(a)), float(np.percentile(a,10)),
            float(np.percentile(a,90)), float(a.min()), float(a.max()))
def fmt(name, v, f='{:+.4f}'):
    m,p10,p90,lo,hi = dist(v)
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

    bull = defaultdict(list)   # seed -> [(month, net)]
    n_reg = Counter()
    for r in rows:
        t = day_idx.get(r['entry_date'])
        rv = r60(t) if t is not None else None
        reg = ('unclassified' if rv is None else
               'bull' if rv > 0.10 else 'bear' if rv < -0.10 else 'sideways')
        n_reg[reg] += 1
        if reg == 'bull':
            bull[r['candidate_id']].append((r['entry_date'][:7], float(r['net_ret'])))
    print(f'regime_rows={dict(n_reg)} total={sum(n_reg.values())}')
    assert sum(n_reg.values()) == EXPECT_ROWS and n_reg['unclassified'] == 0

    print('\nper-seed bull concentration (top month = max monthly sum):')
    print('seed bull_n bull_mean months top_month top_n top_sum top_mean '
          'top_share drop_top_n drop_top_mean top3_share drop_top3_mean '
          'topmean_month topmean_n topmean')
    agg = defaultdict(list); top_month_counter = Counter()
    pooled = defaultdict(list)
    for s in EXPECT_SEEDS:
        items = bull[s]
        by_m = defaultdict(list)
        for m, net in items:
            by_m[m].append(net); pooled[m].append(net)
        months = sorted(by_m, key=lambda m: sum(by_m[m]), reverse=True)
        n_all = len(items); sum_all = sum(v for _, v in items)
        mean_all = sum_all / n_all
        top = months[0]; top_n = len(by_m[top]); top_sum = sum(by_m[top])
        assert sum_all > 0, (s, sum_all)
        top_share = top_sum / sum_all
        drop_n = n_all - top_n; drop_mean = (sum_all - top_sum) / drop_n
        top3 = months[:3]; top3_sum = sum(sum(by_m[m]) for m in top3)
        top3_n = sum(len(by_m[m]) for m in top3)
        top3_share = top3_sum / sum_all
        drop3_mean = (sum_all - top3_sum) / (n_all - top3_n)
        tm = max(by_m, key=lambda m: st.mean(by_m[m]))
        top_month_counter[top] += 1
        for k, v in [('bull_n', n_all), ('bull_mean', mean_all),
                     ('months', len(by_m)), ('top_n', top_n),
                     ('top_sum', top_sum), ('top_mean', top_sum/top_n),
                     ('top_share', top_share), ('drop_top_mean', drop_mean),
                     ('top3_share', top3_share), ('drop_top3_mean', drop3_mean),
                     ('mean_drop_abs', mean_all - drop_mean),
                     ('mean_drop_rel', (mean_all - drop_mean)/mean_all)]:
            agg[k].append(v)
        print(f'{s} {n_all:4d} {mean_all:+.4f} {len(by_m):3d} {top} {top_n:3d} '
              f'{top_sum:+.4f} {top_sum/top_n:+.4f} {top_share:.4f} {drop_n:4d} '
              f'{drop_mean:+.4f} {top3_share:.4f} {drop3_mean:+.4f} '
              f'{tm} {len(by_m[tm]):3d} {st.mean(by_m[tm]):+.4f}')

    print('\n30-seed distribution:')
    fmt('bull_n', agg['bull_n'], '{:.1f}')
    med_bull = fmt('bull_mean_net05', agg['bull_mean'])
    fmt('distinct_bull_months', agg['months'], '{:.1f}')
    fmt('top_month_n', agg['top_n'], '{:.1f}')
    fmt('top_month_sum', agg['top_sum'])
    fmt('top_month_mean', agg['top_mean'])
    fmt('top_month_share_of_bull_sum', agg['top_share'], '{:.4f}')
    fmt('drop_top_month_mean', agg['drop_top_mean'])
    fmt('mean_drop_abs (bull_mean - drop_top_mean)', agg['mean_drop_abs'])
    fmt('mean_drop_rel', agg['mean_drop_rel'], '{:.4f}')
    fmt('top3_months_share', agg['top3_share'], '{:.4f}')
    fmt('drop_top3_mean', agg['drop_top3_mean'])
    print(f'top_month_identity_across_seeds={dict(top_month_counter.most_common())}')
    print(f'seeds_drop_top_mean_positive={sum(v>0 for v in agg["drop_top_mean"])}/30 '
          f'seeds_drop_top3_mean_positive={sum(v>0 for v in agg["drop_top3_mean"])}/30 '
          f'seeds_bull_mean_positive={sum(v>0 for v in agg["bull_mean"])}/30')
    print(f'repro_check bull_mean_median={med_bull:+.4f} vs 4958 +0.0249')

    print('\npooled bull rows by entry month (30 paths pooled, NOT independent; '
          'sorted by sum desc, all months):')
    tot_n = sum(len(v) for v in pooled.values())
    tot_sum = sum(sum(v) for v in pooled.values())
    print(f'pooled_bull_n={tot_n} pooled_sum={tot_sum:+.4f} '
          f'pooled_mean={tot_sum/tot_n:+.4f} months={len(pooled)}')
    cum = 0.0
    for i, m in enumerate(sorted(pooled, key=lambda m: sum(pooled[m]), reverse=True), 1):
        v = pooled[m]; cum += sum(v)
        print(f'{i:2d} {m} n={len(v):4d} sum={sum(v):+.4f} mean={st.mean(v):+.4f} '
              f'share={sum(v)/tot_sum:.4f} cum_share={cum/tot_sum:.4f}')
    print('\nformal_pass=0 audit only; no filter derived; month=top-sum definition '
          'fixed ex ante in docstring; trials: 1 definition set.')

if __name__ == '__main__':
    main()
