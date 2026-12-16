#!/usr/bin/env python3
"""HELPER 4953: 548/632/W4 ledger regime (bull/bear/sideways) rerun.

Frozen definitions (fixed before computing segment stats, per 4932 prereg):
- r60(entry) = compounded equal-weight main-board daily return over the 60
  trading days strictly before entry_date, i.e. daily returns on panel days
  [t-60, t-1] where t = panel index of entry_date. No entry-day return used.
- Daily EW return = mean over stocks with finite close>0 on day d and d-1
  AND point-in-time isST[d]==False (bs_aligned). Suspended/missing close
  excluded that day (no forward fill). Individual returns not clipped.
- Panel: ~/workspace/18w-work/data/cache_full5.npz (close C, rough-adj per
  top30_panel_manifest.json, incl. delisted, 3446 main-board syms,
  2020-09-28..2026-12-08) + ~/workspace/18w-work/bs_aligned.npz (isST,
  same days/syms, asserted). data-3y panel starts 2023-12, insufficient for
  2021 entries, so not used.
- Regime: r60>+0.10 bull, r60<-0.10 bear, else sideways. Thresholds
  preregistered, not scanned. Entry date absent from panel or t<61 ->
  unclassified (fail-closed, counted, never imputed).
- Costs: ledger net_ret is 0.5% tier. 548/632 additive net=r-0.005, so
  net(c)=net(0.005)+(0.005-c). W4 multiplicative net=(1+gross)*0.995-1, so
  gross=(1+net)/0.995-1, net(c)=(1+gross)*(1-c)-1.
- Weekly: group segment trades by ISO (year,week) of entry_date, weekly
  value = equal-weight mean net in week; report mean of weekly values and
  t=mean/(sd/sqrt(n_weeks)), sd ddof=1; n_weeks<3 -> t unverified.
- 62 historical ledger missing (4948: only 2 paper rows, 675 hist trades
  no per-trade file) -> excluded, stated, not merged.
Descriptive only: formal_pass=0, no filter/threshold derived.
"""
import csv, hashlib, math, os, statistics as st
from collections import Counter, defaultdict
from datetime import date
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.expanduser('~/workspace/goals/goal-4/hidden_files/helper-0957-1216')
LEDGERS = {
    '548': (f'{BASE}/4948_ledger_export_62_548/ledger_548.csv', 153, 'add'),
    '632': (f'{BASE}/4949_ledger_export_632_w4/632_ledger.csv', 35, 'add'),
    'W4':  (f'{BASE}/4949_ledger_export_632_w4/w4_ledger.csv', 111, 'mul'),
}
PANEL = os.path.expanduser('~/workspace/18w-work/data/cache_full5.npz')
BS = os.path.expanduser('~/workspace/18w-work/bs_aligned.npz')

def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def net_at(net05, c, mode):
    if mode == 'add':
        return net05 + (0.005 - c)
    gross = (1 + net05) / 0.995 - 1
    return (1 + gross) * (1 - c) - 1

def weekly(vals_by_week):
    wk = [st.mean(v) for v in vals_by_week.values()]
    nw = len(wk)
    if nw == 0:
        return nw, float('nan'), None
    m = st.mean(wk)
    if nw < 3:
        return nw, m, None
    sd = st.stdev(wk)
    t = m / (sd / math.sqrt(nw)) if sd > 0 else float('nan')
    return nw, m, t

def main():
    for p in [PANEL, BS] + [v[0] for v in LEDGERS.values()]:
        print(f'input {p} sha256={sha(p)}')
    d = np.load(PANEL, allow_pickle=False)
    b = np.load(BS, allow_pickle=False)
    days = [str(x)[:10] for x in d['days']]
    assert days == [str(x)[:10] for x in b['days']], 'days mismatch'
    assert list(d['syms']) == list(b['syms']), 'syms mismatch'
    C = d['C'].astype(float); isST = b['isST']
    T, N = C.shape
    print(f'panel T={T} N={N} days {days[0]}..{days[-1]} syms_prefixes='
          f'{sorted(Counter(s[2:5] for s in d["syms"]).items())}')
    # daily EW returns
    prev, cur = C[:-1], C[1:]
    ok = np.isfinite(prev) & np.isfinite(cur) & (prev > 0) & (~isST[1:])
    R = np.where(ok, cur / np.where(ok, prev, 1.0) - 1.0, np.nan)
    cnt = ok.sum(axis=1)
    ew = np.nanmean(R, axis=1)          # ew[i] = return on days[i+1]
    print(f'EW daily: constituents min={cnt.min()} med={int(np.median(cnt))} '
          f'max={cnt.max()}; ew_ret min={ew.min():.4f} max={ew.max():.4f} '
          f'mean={ew.mean():.5f}')
    # r60 per panel day t: compound ew[t-60..t-1] in ew-index = returns on
    # days t-59..t ... careful: return on day d is ew[d-1]. 60 trading days
    # before entry = days t-60..t-1, returns ew[t-61..t-2].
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

    out_rows = []
    for cand, (path, expect, mode) in LEDGERS.items():
        rows = list(csv.DictReader(open(path)))
        assert len(rows) == expect, f'{cand} rows {len(rows)} != {expect}'
        print(f'\n== {cand} ledger_rows={len(rows)} (assert {expect}) cost_mode={mode} ==')
        trades, uncl = [], Counter()
        for r in rows:
            ed, net = r['entry_date'], float(r['net_ret'])
            t = day_idx.get(ed)
            if t is None:
                uncl['entry_date_not_in_panel'] += 1; reg, rv = 'unclassified', None
            elif r60(t) is None:
                uncl['insufficient_60d_history'] += 1; reg, rv = 'unclassified', None
            else:
                rv = r60(t)
                reg = 'bull' if rv > 0.10 else 'bear' if rv < -0.10 else 'sideways'
            trades.append(dict(cand=cand, code=r['code'], entry=ed, r60=rv,
                               regime=reg, net=net, mode=mode))
            out_rows.append([cand, r['code'], ed,
                             '' if rv is None else f'{rv:.6f}', reg, f'{net:.6f}'])
        ncl = sum(1 for x in trades if x['regime'] != 'unclassified')
        print(f'classified={ncl}/{len(rows)} coverage={ncl/len(rows):.3f} '
              f'unclassified={len(rows)-ncl} reasons={dict(uncl)}')
        for reg in ['bull', 'bear', 'sideways', 'unclassified', 'ALL_classified']:
            seg = [x for x in trades if x['regime'] == reg] if reg != 'ALL_classified' \
                else [x for x in trades if x['regime'] != 'unclassified']
            if not seg:
                print(f'{cand} {reg:14s} n=0'); continue
            nets = [x['net'] for x in seg]
            bywk = defaultdict(list)
            for x in seg:
                y, w, _ = date.fromisoformat(x['entry']).isocalendar()
                bywk[(y, w)].append(x['net'])
            nw, wm, wt = weekly(bywk)
            rtxt = (f'r60_range=[{min(x["r60"] for x in seg):.4f},'
                    f'{max(x["r60"] for x in seg):.4f}]') if seg[0]['r60'] is not None else 'r60_range=NA'
            print(f'{cand} {reg:14s} n={len(seg):3d} mean_net05={st.mean(nets):+.4f} '
                  f'med={st.median(nets):+.4f} win={sum(v > 0 for v in nets)/len(nets):.3f} '
                  f'weeks={nw} week_mean={wm:+.4f} '
                  f'week_t={"unverified(<3wk)" if wt is None else f"{wt:+.2f}"} {rtxt} '
                  f'mean_net025={st.mean([net_at(v, 0.0025, mode) for v in nets]):+.4f} '
                  f'mean_net100={st.mean([net_at(v, 0.01, mode) for v in nets]):+.4f}')
    print('\n62: historical per-trade ledger missing (4948: 675 hist trades, '
          'only 2 paper rows) -> excluded from regime rerun, not merged.')
    print('formal_pass=0 descriptive only; no regime filter derived; '
          'thresholds preregistered +-10%, not scanned; trials: 1 definition set.')
    with open(os.path.join(HERE, 'regime_trades.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['candidate_id', 'code', 'entry_date', 'r60', 'regime', 'net_ret_05'])
        w.writerows(out_rows)
    print(f'wrote regime_trades.csv rows={len(out_rows)}')

if __name__ == '__main__':
    main()
