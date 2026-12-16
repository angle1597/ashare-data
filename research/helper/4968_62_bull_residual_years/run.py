#!/usr/bin/env python3
"""HELPER 4968: 62 bull-segment residual by entry year after dropping
2024-10 (cont. 4963).

Question: after removing entry-month=2024-10 bull rows (4963 top month,
30/30 seeds; bull median mean net +0.0249 -> residual +0.0118), is the
residual still concentrated in a single entry year?

Frozen caliber copied from 4963/4958/4953/4954 (no change, no scan):
- Ledger 4954 ledger_62_full_30seeds.csv, 20245 rows, 62_s00..62_s29,
  net_ret = gross - 0.005 (net@0.5%).
- r60(entry) = compounded EW main-board daily return over panel days
  [t-60, t-1]; panel cache_full5.npz + bs_aligned.npz point-in-time isST,
  identical construction to 4963 run.py. Bull iff r60 > +0.10.
- Drop bull rows with entry month == '2024-10' exactly (fixed by 4963,
  not re-selected here). Residual grouped by entry year = entry_date[:4].
- Per seed per year: n, sum(net), mean(net), share = year sum /
  residual total sum (per seed; residual sum>0 checked), n share.
- Across 30 seeds: median/p10/p90 (plus min/max) for each year's n,
  mean, sum, share. Seeds share candidate pool/calendar -> interval =
  draw noise only, not independent samples.
- Concentration check: per seed top year by sum, its share, residual
  mean after also dropping that top year; identity counts across seeds.
- Pooled (30-seed rows, non-independent) yearly table for context only.
Audit only: formal_pass=0, no filter/threshold derived, no year/month
excluded from any strategy. Trials: 1 definition set.
"""
import csv, hashlib, math
from collections import Counter, defaultdict
import numpy as np
import os

LEDGER = os.path.expanduser(
    '~/workspace/goals/goal-4/hidden_files/helper-1007-1216/'
    '4954_62_ledger_full/ledger_62_full_30seeds.csv')
PANEL = os.path.expanduser('~/workspace/18w-work/data/cache_full5.npz')
BS = os.path.expanduser('~/workspace/18w-work/bs_aligned.npz')
EXPECT_ROWS = 20245
EXPECT_SEEDS = [f'62_s{i:02d}' for i in range(30)]
DROP_MONTH = '2024-10'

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

    bull = defaultdict(list)   # seed -> [(entry_date, net)]
    n_reg = Counter()
    for r in rows:
        t = day_idx.get(r['entry_date'])
        rv = r60(t) if t is not None else None
        reg = ('unclassified' if rv is None else
               'bull' if rv > 0.10 else 'bear' if rv < -0.10 else 'sideways')
        n_reg[reg] += 1
        if reg == 'bull':
            bull[r['candidate_id']].append((r['entry_date'], float(r['net_ret'])))
    print(f'regime_rows={dict(n_reg)} total={sum(n_reg.values())}')
    assert sum(n_reg.values()) == EXPECT_ROWS and n_reg['unclassified'] == 0

    # Repro check vs 4963 + residual construction
    bull_means, resid_means, top_months = [], [], []
    resid = {}  # seed -> [(entry_date, net)] after dropping DROP_MONTH
    for s in EXPECT_SEEDS:
        items = bull[s]
        bull_means.append(sum(v for _, v in items) / len(items))
        by_m = defaultdict(list)
        for dt, net in items:
            by_m[dt[:7]].append(net)
        top_months.append(max(by_m, key=lambda m: sum(by_m[m])))
        resid[s] = [(dt, net) for dt, net in items if dt[:7] != DROP_MONTH]
        resid_means.append(sum(v for _, v in resid[s]) / len(resid[s]))
    print(f'repro_check bull_mean_median={np.median(bull_means):+.4f} vs 4963 +0.0249')
    print(f'repro_check top_month_identity={dict(Counter(top_months))} vs 4963 2024-10 x30')
    print(f'repro_check drop_2024_10_mean_median={np.median(resid_means):+.4f} vs 4963 +0.0118')
    assert Counter(top_months) == Counter({DROP_MONTH: 30})

    years = sorted({dt[:4] for s in EXPECT_SEEDS for dt, _ in resid[s]})
    print(f'residual_years={years}')

    print('\nper-seed residual by entry year (after dropping 2024-10):')
    hdr = 'seed resid_n resid_mean resid_sum'
    for y in years:
        hdr += f' {y}_n {y}_mean {y}_share'
    hdr += ' top_year top_share drop_top_year_mean'
    print(hdr)

    per_year = {y: defaultdict(list) for y in years}
    agg = defaultdict(list)
    top_year_counter = Counter()
    pooled = defaultdict(list)
    for s in EXPECT_SEEDS:
        items = resid[s]
        n_all = len(items); sum_all = sum(v for _, v in items)
        mean_all = sum_all / n_all
        assert sum_all > 0, (s, sum_all)
        by_y = defaultdict(list)
        for dt, net in items:
            by_y[dt[:4]].append(net); pooled[dt[:4]].append(net)
        line = f'{s} {n_all:4d} {mean_all:+.4f} {sum_all:+.4f}'
        for y in years:
            v = by_y.get(y, [])
            n_y = len(v); sum_y = sum(v)
            mean_y = sum_y / n_y if n_y else float('nan')
            share_y = sum_y / sum_all
            per_year[y]['n'].append(n_y)
            if n_y:
                per_year[y]['mean'].append(mean_y)
            per_year[y]['sum'].append(sum_y)
            per_year[y]['share'].append(share_y)
            per_year[y]['n_share'].append(n_y / n_all)
            line += f' {n_y:3d} {mean_y:+.4f} {share_y:+.4f}'
        top_y = max(by_y, key=lambda y: sum(by_y[y]))
        top_sum = sum(by_y[top_y]); top_n = len(by_y[top_y])
        top_share = top_sum / sum_all
        drop_mean = (sum_all - top_sum) / (n_all - top_n)
        top_year_counter[top_y] += 1
        for k, v in [('resid_n', n_all), ('resid_mean', mean_all),
                     ('resid_sum', sum_all), ('top_year_share', top_share),
                     ('drop_top_year_mean', drop_mean)]:
            agg[k].append(v)
        line += f' {top_y} {top_share:.4f} {drop_mean:+.4f}'
        print(line)

    print('\n30-seed residual distribution:')
    fmt('resid_n', agg['resid_n'], '{:.1f}')
    fmt('resid_mean_net05', agg['resid_mean'])
    fmt('resid_sum', agg['resid_sum'])
    print(f'seeds_resid_mean_positive={sum(v>0 for v in agg["resid_mean"])}/30')

    print('\nper-year across 30 seeds (median p10 p90):')
    for y in years:
        print(f'-- year {y} seeds_with_n>0={sum(n>0 for n in per_year[y]["n"])}/30')
        fmt(f'{y}_n', per_year[y]['n'], '{:.1f}')
        fmt(f'{y}_n_share', per_year[y]['n_share'], '{:.4f}')
        fmt(f'{y}_mean_net05', per_year[y]['mean'])
        fmt(f'{y}_sum', per_year[y]['sum'])
        fmt(f'{y}_share_of_resid_sum', per_year[y]['share'], '{:+.4f}')
        print(f'{y}_seeds_mean_positive='
              f'{sum(v>0 for v in per_year[y]["mean"])}/{len(per_year[y]["mean"])}')

    print('\nsingle-year concentration of residual:')
    fmt('top_year_share_of_resid_sum', agg['top_year_share'], '{:.4f}')
    fmt('drop_top_year_mean', agg['drop_top_year_mean'])
    print(f'top_year_identity_across_seeds={dict(top_year_counter.most_common())}')
    print(f'seeds_drop_top_year_mean_positive='
          f'{sum(v>0 for v in agg["drop_top_year_mean"])}/30')

    print('\npooled residual rows by entry year (30 paths pooled, NOT independent):')
    tot_n = sum(len(v) for v in pooled.values())
    tot_sum = sum(sum(v) for v in pooled.values())
    print(f'pooled_resid_n={tot_n} pooled_sum={tot_sum:+.4f} '
          f'pooled_mean={tot_sum/tot_n:+.4f} years={len(pooled)}')
    for y in years:
        v = pooled[y]
        print(f'{y} n={len(v):4d} sum={sum(v):+.4f} mean={sum(v)/len(v):+.4f} '
              f'share={sum(v)/tot_sum:+.4f} n_share={len(v)/tot_n:.4f}')
    print('\nformal_pass=0 audit only; no filter derived; drop month fixed by 4963; '
          'trials: 1 definition set.')

if __name__ == '__main__':
    main()
