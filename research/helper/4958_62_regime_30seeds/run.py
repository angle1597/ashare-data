#!/usr/bin/env python3
"""HELPER 4958: 62 thirty-seed regime (bull/bear/sideways) distribution.

Frozen definitions, copied from 4953 (same caliber):
- r60(entry) = compounded equal-weight main-board daily return over the 60
  trading days strictly before entry_date, i.e. daily returns on panel days
  [t-60, t-1] where t = panel index of entry_date. No entry-day return used.
- Daily EW return = mean over stocks with finite close>0 on day d and d-1
  AND point-in-time isST[d]==False (bs_aligned). Suspended/missing close
  excluded that day (no forward fill). Individual returns not clipped.
- Panel: ~/workspace/18w-work/data/cache_full5.npz (close C, rough-adj,
  incl. delisted, 3446 main-board syms) + ~/workspace/18w-work/bs_aligned.npz
  (isST, same days/syms, asserted).
- Regime: r60>+0.10 bull, r60<-0.10 bear, else sideways. Thresholds
  preregistered in 4953/4932, not scanned. Entry date absent from panel or
  t<61 -> unclassified (fail-closed, counted, never imputed).
- Ledger: 4954 ledger_62_full_30seeds.csv, 20245 rows, candidate_id
  62_s00..62_s29, net_ret = gross - 0.005 (additive, per 4954), so
  net(c) = net(0.005) + (0.005 - c).
- Per seed (30) and segment: n and mean net@0.5%. Summary across seeds:
  median, p10, p90, min, max of the 30 per-seed values. No single path
  picked; seeds with n=0 in a segment contribute n=0 and mean=NA
  (excluded from mean distribution, count stated).
Descriptive only: formal_pass=0, no filter/threshold derived.
"""
import csv, hashlib, math, os, statistics as st
from collections import Counter, defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.expanduser(
    '~/workspace/goals/goal-4/hidden_files/helper-1007-1216/'
    '4954_62_ledger_full/ledger_62_full_30seeds.csv')
PANEL = os.path.expanduser('~/workspace/18w-work/data/cache_full5.npz')
BS = os.path.expanduser('~/workspace/18w-work/bs_aligned.npz')
EXPECT_ROWS = 20245
EXPECT_SEEDS = [f'62_s{i:02d}' for i in range(30)]


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def dist(vals):
    """median/p10/p90/min/max of a list of floats (numpy linear pct)."""
    a = np.array(vals, dtype=float)
    return (float(np.median(a)), float(np.percentile(a, 10)),
            float(np.percentile(a, 90)), float(a.min()), float(a.max()))


def main():
    for p in [LEDGER, PANEL, BS]:
        print(f'input {p} sha256={sha(p)}')
    rows = list(csv.DictReader(open(LEDGER)))
    assert len(rows) == EXPECT_ROWS, f'ledger rows {len(rows)} != {EXPECT_ROWS}'
    seeds = sorted({r['candidate_id'] for r in rows})
    assert seeds == EXPECT_SEEDS, f'seeds {seeds} != 62_s00..62_s29'
    print(f'ledger_rows={len(rows)} (assert {EXPECT_ROWS}) seeds={len(seeds)} '
          f'{seeds[0]}..{seeds[-1]} fields={list(rows[0].keys())}')
    print(f'entry_range={min(r["entry_date"] for r in rows)}..'
          f'{max(r["entry_date"] for r in rows)} '
          f'status={dict(Counter(r["status_label"] for r in rows))}')

    d = np.load(PANEL, allow_pickle=False)
    b = np.load(BS, allow_pickle=False)
    days = [str(x)[:10] for x in d['days']]
    assert days == [str(x)[:10] for x in b['days']], 'days mismatch'
    assert list(d['syms']) == list(b['syms']), 'syms mismatch'
    C = d['C'].astype(float)
    isST = b['isST']
    T, N = C.shape
    print(f'panel T={T} N={N} days {days[0]}..{days[-1]}')
    # daily EW returns, identical construction to 4953
    prev, cur = C[:-1], C[1:]
    ok = np.isfinite(prev) & np.isfinite(cur) & (prev > 0) & (~isST[1:])
    R = np.where(ok, cur / np.where(ok, prev, 1.0) - 1.0, np.nan)
    cnt = ok.sum(axis=1)
    ew = np.nanmean(R, axis=1)          # ew[i] = return on days[i+1]
    print(f'EW daily: constituents min={cnt.min()} med={int(np.median(cnt))} '
          f'max={cnt.max()}; ew_ret min={ew.min():.4f} max={ew.max():.4f} '
          f'mean={ew.mean():.5f}')
    # r60 per panel day t: returns on days t-60..t-1 = ew[t-61..t-2]
    logew = np.log1p(ew)
    csum = np.concatenate([[0.0], np.cumsum(logew)])

    def r60(t):
        if t < 61:
            return None
        return math.exp(csum[t - 1] - csum[t - 61]) - 1.0

    allr = [r60(t) for t in range(61, T)]
    print(f'r60 all panel days n={len(allr)} quantiles '
          + ' '.join(f'p{q}={np.percentile(allr, q):.4f}' for q in (5, 25, 50, 75, 95))
          + f' bull_days={sum(r > 0.10 for r in allr)} bear_days={sum(r < -0.10 for r in allr)}'
          + f' side_days={sum(-0.10 <= r <= 0.10 for r in allr)}')
    day_idx = {day: i for i, day in enumerate(days)}

    # classify every ledger row (fail-closed)
    per = defaultdict(lambda: defaultdict(list))   # per[seed][regime] = [net]
    uncl = Counter()
    r60_by_reg = defaultdict(list)
    for r in rows:
        ed, net = r['entry_date'], float(r['net_ret'])
        t = day_idx.get(ed)
        if t is None:
            uncl['entry_date_not_in_panel'] += 1
            reg, rv = 'unclassified', None
        elif r60(t) is None:
            uncl['insufficient_60d_history'] += 1
            reg, rv = 'unclassified', None
        else:
            rv = r60(t)
            reg = 'bull' if rv > 0.10 else 'bear' if rv < -0.10 else 'sideways'
            r60_by_reg[reg].append(rv)
        per[r['candidate_id']][reg].append(net)
        per[r['candidate_id']]['ALL'].append(net)
    n_uncl = sum(uncl.values())
    n_cl = EXPECT_ROWS - n_uncl
    print(f'classified={n_cl}/{EXPECT_ROWS} coverage={n_cl/EXPECT_ROWS:.3f} '
          f'unclassified={n_uncl} reasons={dict(uncl)}')
    assert n_cl + n_uncl == EXPECT_ROWS
    for reg in ['bull', 'bear', 'sideways']:
        v = r60_by_reg[reg]
        print(f'r60 pooled-rows {reg:9s} n_rows={len(v)} '
              f'r60_range=[{min(v):.4f},{max(v):.4f}]' if v else
              f'r60 pooled-rows {reg:9s} n_rows=0')

    # per-seed segment n / mean, then 30-seed distribution
    print('\nper-seed (n / mean_net05):')
    print('seed      ALL_n ALL_mean  bull_n bull_mean  bear_n bear_mean  '
          'side_n side_mean  uncl_n')
    seg_n = defaultdict(list)      # seg -> [n per seed]
    seg_mean = defaultdict(list)   # seg -> [mean per seed, n>0 only]
    seg_mean_na = Counter()
    for s in EXPECT_SEEDS:
        cells = {}
        for reg in ['ALL', 'bull', 'bear', 'sideways', 'unclassified']:
            nets = per[s].get(reg, [])
            seg_n[reg].append(len(nets))
            if nets:
                m = st.mean(nets)
                seg_mean[reg].append(m)
            else:
                m = None
                seg_mean_na[reg] += 1
            cells[reg] = (len(nets), m)
        assert sum(cells[r][0] for r in
                   ['bull', 'bear', 'sideways', 'unclassified']) == cells['ALL'][0], s
        fmt = lambda c: f'{c[0]:4d} {"NA":>8s}' if c[1] is None else f'{c[0]:4d} {c[1]:+8.4f}'
        print(f'{s} {fmt(cells["ALL"])}  {fmt(cells["bull"])}  '
              f'{fmt(cells["bear"])}  {fmt(cells["sideways"])}  '
              f'{cells["unclassified"][0]:4d}')

    print('\n30-seed distribution (median / p10 / p90 / min / max):')
    for reg in ['bull', 'bear', 'sideways', 'unclassified', 'ALL']:
        nmed, np10, np90, nmin, nmax = dist(seg_n[reg])
        line = (f'{reg:12s} n_per_seed med={nmed:.1f} p10={np10:.1f} '
                f'p90={np90:.1f} min={nmin:.0f} max={nmax:.0f} '
                f'sum_n={sum(seg_n[reg])}')
        if seg_mean[reg]:
            mmed, mp10, mp90, mmin, mmax = dist(seg_mean[reg])
            line += (f' | mean_net05 med={mmed:+.4f} p10={mp10:+.4f} '
                     f'p90={mp90:+.4f} min={mmin:+.4f} max={mmax:+.4f} '
                     f'(seeds_with_n>0={len(seg_mean[reg])}, NA={seg_mean_na[reg]})'
                     f' | mean_net025_med={mmed + 0.0025:+.4f} '
                     f'mean_net100_med={mmed - 0.005:+.4f}')
        else:
            line += ' | mean_net05 NA (all seeds n=0)'
        print(line)
    assert sum(seg_n['bull']) + sum(seg_n['bear']) + sum(seg_n['sideways']) \
        + sum(seg_n['unclassified']) == EXPECT_ROWS
    print(f'\nrow_assert: bull+bear+sideways+unclassified='
          f'{sum(seg_n["bull"])}+{sum(seg_n["bear"])}+{sum(seg_n["sideways"])}'
          f'+{sum(seg_n["unclassified"])}={EXPECT_ROWS} OK')
    print('formal_pass=0 descriptive only; no regime filter derived; '
          'thresholds +-10% copied from 4953 prereg, not scanned; '
          'trials: 1 definition set; no single seed/path picked.')


if __name__ == '__main__':
    main()
