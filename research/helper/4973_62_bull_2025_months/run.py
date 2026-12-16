#!/usr/bin/env python3
"""HELPER 4973: 62 bull 2025 residual month concentration (cont. 4968).

Question: 4968 showed bull residual after dropping 2024-10 is single-year
concentrated in 2025 (share median 1.2130, drop-2025 median -0.0045).
Within 2025 alone, is it again single-month concentrated?

Frozen caliber copied from 4968 (no change, no scan):
- Ledger 4954 ledger_62_full_30seeds.csv, 20245 rows, 62_s00..62_s29,
  net_ret = gross - 0.005 (net@0.5%).
- r60(entry) = compounded EW main-board daily return over panel days
  [t-60, t-1]; panel cache_full5.npz + bs_aligned.npz point-in-time isST.
  Bull iff r60 > +0.10.
- Anchors reproduced first: bull mean median +0.0249, drop-2024-10
  residual median +0.0118, 2025 share of residual median 1.2130,
  drop-top-year(2025) residual median -0.0045.
- Then 2025 bull rows only, per seed: n/sum/mean, per entry-month n/sum,
  top month by sum, top share = top month sum / 2025 sum (denominator
  sign/magnitude flagged per seed), residual mean after dropping top
  month, and after dropping top-3 months (sensitivity).
Audit only: formal_pass=0, no filter/threshold derived. Trials: 1.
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

    bull = defaultdict(list)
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

    # --- 4968 anchors ---
    bull_means, resid_means, share2025, drop2025_means = [], [], [], []
    for s in EXPECT_SEEDS:
        items = bull[s]
        bull_means.append(sum(v for _, v in items) / len(items))
        resid = [(dt, net) for dt, net in items if dt[:7] != DROP_MONTH]
        resid_sum = sum(v for _, v in resid)
        resid_means.append(resid_sum / len(resid))
        y2025 = [net for dt, net in resid if dt[:4] == '2025']
        share2025.append(sum(y2025) / resid_sum)
        rest = [net for dt, net in resid if dt[:4] != '2025']
        drop2025_means.append(sum(rest) / len(rest))
    anchors = [
        ('bull_mean_median', float(np.median(bull_means)), 0.0249),
        ('drop_2024_10_resid_mean_median', float(np.median(resid_means)), 0.0118),
        ('share2025_of_resid_median', float(np.median(share2025)), 1.2130),
        ('drop_2025_resid_mean_median', float(np.median(drop2025_means)), -0.0045),
    ]
    for name, val, exp in anchors:
        print(f'anchor {name}={val:+.4f} vs 4968 {exp:+.4f} diff={val-exp:+.4f}')
        assert abs(round(val, 4) - exp) < 0.00005, (name, val, exp)
    print('anchors_all_match_4968_at_4dp=1')

    # --- 2025 bull only ---
    months_all = sorted({dt[:7] for s in EXPECT_SEEDS for dt, _ in bull[s]
                         if dt[:4] == '2025'})
    print(f'\n2025_bull_months={months_all} n_months={len(months_all)}')

    per_month = {m: defaultdict(list) for m in months_all}
    agg = defaultdict(list)
    top_counter = Counter()
    pooled = defaultdict(list)
    print('\nper-seed 2025 bull (top month by sum):')
    print('seed n2025 sum2025 mean2025 denom_flag top_month top_n top_sum '
          'top_mean top_share drop_top_n drop_top_mean drop_top3_mean')
    for s in EXPECT_SEEDS:
        items = [(dt, net) for dt, net in bull[s] if dt[:4] == '2025']
        n = len(items); tot = sum(v for _, v in items); mean = tot / n
        flag = 'neg' if tot < 0 else 'near_zero_abs_lt_0.10' if abs(tot) < 0.10 else 'pos'
        by_m = defaultdict(list)
        for dt, net in items:
            by_m[dt[:7]].append(net); pooled[dt[:7]].append(net)
        for m in months_all:
            v = by_m.get(m, [])
            per_month[m]['n'].append(len(v))
            per_month[m]['sum'].append(sum(v))
            if v:
                per_month[m]['mean'].append(sum(v) / len(v))
            per_month[m]['share'].append(sum(v) / tot if tot != 0 else float('nan'))
        ranked = sorted(by_m, key=lambda m: sum(by_m[m]), reverse=True)
        top = ranked[0]; top_v = by_m[top]; top_sum = sum(top_v)
        top_share = top_sum / tot if tot != 0 else float('nan')
        drop1 = [net for dt, net in items if dt[:7] != top]
        drop1_mean = sum(drop1) / len(drop1) if drop1 else float('nan')
        top3 = set(ranked[:3])
        drop3 = [net for dt, net in items if dt[:7] not in top3]
        drop3_mean = sum(drop3) / len(drop3) if drop3 else float('nan')
        top_counter[top] += 1
        for k, v in [('n2025', n), ('sum2025', tot), ('mean2025', mean),
                     ('top_n', len(top_v)), ('top_sum', top_sum),
                     ('top_share', top_share), ('drop_top_mean', drop1_mean),
                     ('drop_top3_mean', drop3_mean),
                     ('top3_share', sum(sum(by_m[m]) for m in top3) / tot)]:
            agg[k].append(v)
        print(f'{s} {n:3d} {tot:+.4f} {mean:+.4f} {flag} {top} {len(top_v):3d} '
              f'{top_sum:+.4f} {top_sum/len(top_v):+.4f} {top_share:+.4f} '
              f'{len(drop1):3d} {drop1_mean:+.4f} {drop3_mean:+.4f}')

    print('\nper-seed 2025 monthly detail (month:n/sum):')
    for s in EXPECT_SEEDS:
        by_m = defaultdict(list)
        for dt, net in bull[s]:
            if dt[:4] == '2025':
                by_m[dt[:7]].append(net)
        print(s + ' ' + ' '.join(
            f'{m}:{len(by_m.get(m, []))}/{sum(by_m.get(m, [])):+.4f}'
            for m in months_all))

    print('\n30-seed 2025 distribution:')
    fmt('n2025', agg['n2025'], '{:.1f}')
    fmt('sum2025', agg['sum2025'])
    fmt('mean2025_net05', agg['mean2025'])
    print(f'seeds_sum2025_positive={sum(v>0 for v in agg["sum2025"])}/30 '
          f'negative={sum(v<0 for v in agg["sum2025"])}/30 '
          f'near_zero_abs_lt_0.10={sum(abs(v)<0.10 for v in agg["sum2025"])}/30')
    print(f'top_month_identity_across_seeds={dict(top_counter.most_common())}')
    fmt('top_month_n', agg['top_n'], '{:.1f}')
    fmt('top_month_sum', agg['top_sum'])
    fmt('top_month_share_of_2025_sum', agg['top_share'], '{:+.4f}')
    fmt('top3_months_share_of_2025_sum', agg['top3_share'], '{:+.4f}')
    fmt('drop_top_month_2025_mean', agg['drop_top_mean'])
    print(f'seeds_drop_top_month_mean_positive='
          f'{sum(v>0 for v in agg["drop_top_mean"])}/30')
    fmt('drop_top3_months_2025_mean', agg['drop_top3_mean'])
    print(f'seeds_drop_top3_months_mean_positive='
          f'{sum(v>0 for v in agg["drop_top3_mean"])}/30')

    print('\nper-month across 30 seeds (median p10 p90):')
    for m in months_all:
        print(f'-- month {m} seeds_with_n>0={sum(n>0 for n in per_month[m]["n"])}/30')
        fmt(f'{m}_n', per_month[m]['n'], '{:.1f}')
        fmt(f'{m}_sum', per_month[m]['sum'])
        if per_month[m]['mean']:
            fmt(f'{m}_mean_net05', per_month[m]['mean'])
            print(f'{m}_seeds_mean_positive='
                  f'{sum(v>0 for v in per_month[m]["mean"])}/{len(per_month[m]["mean"])}')
        fmt(f'{m}_share_of_2025_sum', per_month[m]['share'], '{:+.4f}')

    print('\npooled 2025 bull rows by month (30 paths pooled, NOT independent):')
    tot_n = sum(len(v) for v in pooled.values())
    tot_sum = sum(sum(v) for v in pooled.values())
    print(f'pooled_2025_n={tot_n} pooled_sum={tot_sum:+.4f} '
          f'pooled_mean={tot_sum/tot_n:+.4f}')
    for m in months_all:
        v = pooled[m]
        print(f'{m} n={len(v):4d} sum={sum(v):+.4f} mean={sum(v)/len(v):+.4f} '
              f'share={sum(v)/tot_sum:+.4f} n_share={len(v)/tot_n:.4f}')
    print('\nformal_pass=0 audit only; no filter derived; trials: 1 definition set.')

if __name__ == '__main__':
    main()
