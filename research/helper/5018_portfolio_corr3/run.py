#!/usr/bin/env python3
"""5018 three-ledger portfolio correlation (548/632/W4), continuation of 4996/5012.
62 burst-day per-trade ledger not yet exported -> excluded, NOT a 4-strategy matrix.

Ledgers fetched from repo angle1597/ashare-data via PAT helper get-file:
  548: research/helper/4948_ledger_export_62_548/ledger_548.csv (153 rows,
       net_ret = gross r - 0.005, so gross = net_ret + 0.005)
  632: research/helper/5012_ledger_rebuild_audit/ledger_632_events.csv (35, r=gross)
  W4 : research/helper/5012_ledger_rebuild_audit/ledger_W4_events.csv (247, r=gross)

Weekly return definition (stated, frozen for this item):
  - week key = ISO (year, week) of entry_date (entry-week attribution);
  - strategy weekly return = equal-weight mean of that week's event net
    returns (gross r - cost); a week with no event = missing (NaN), not 0,
    for the common-week correlation;
  - union zero-fill correlation: missing week filled 0 over union of weeks
    where >=1 strategy has an event (idle-cash interpretation);
  - equal-weight portfolio: over union weeks, weekly return =
    (r548 + r632 + rW4)/3 with missing = 0 (1/3 capital each, idle = 0),
    compounded. Sensitivity: mean of active strategies only.
  - weekly-compounded terminal is a diagnostic index (full capital assumed
    each active week, within-week events averaged); it is NOT the original
    basket terminal (lot fraction / non-overlap / seed rules differ).
Costs 0.25/0.5/1% subtracted per event; main 0.5%.
Bootstrap p10/p90: resample union weeks with replacement, 2000 draws, seed 0.
"""
import csv, datetime as dt, io, json, subprocess, sys
import numpy as np

HELPER = '/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py'
SRC = {
    '548': 'research/helper/4948_ledger_export_62_548/ledger_548.csv',
    '632': 'research/helper/5012_ledger_rebuild_audit/ledger_632_events.csv',
    'W4': 'research/helper/5012_ledger_rebuild_audit/ledger_W4_events.csv',
}
NAMES = ['548', '632', 'W4']

def fetch(path):
    out = subprocess.run(['python3', HELPER, 'get-file', 'angle1597', 'ashare-data', path],
                         capture_output=True, text=True)
    d = json.loads(out.stdout)
    if d.get('status') != 200:
        print(f'FETCH FAIL {path} status={d.get("status")}'); sys.exit(1)
    return d['content']

events = {}
for name, path in SRC.items():
    rows = list(csv.DictReader(io.StringIO(fetch(path))))
    ev = []
    for r in rows:
        if name == '548':
            gross = float(r['net_ret']) + 0.005
        else:
            gross = float(r['r'])
        ev.append((r['entry_date'], gross))
    ev.sort()
    events[name] = ev
    print(f'ledger {name}: n={len(ev)} entry {ev[0][0]}..{ev[-1][0]} '
          f'gross_mean={np.mean([g for _, g in ev])*100:.3f}% src={path}')
print('62: per-trade ledger not exported -> excluded (not a 4-strategy matrix)')

def weekly(name, cost):
    wk = {}
    for date, g in events[name]:
        y, w, _ = dt.date.fromisoformat(date).isocalendar()
        wk.setdefault((y, w), []).append(g - cost)
    return {k: float(np.mean(v)) for k, v in wk.items()}

def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 3 or x.std(ddof=1) == 0: return float('nan')
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

def path_stats(rets):
    p = np.cumprod(1 + np.asarray(rets, float))
    p = np.concatenate([[1.0], p])
    dd = float(np.min(p / np.maximum.accumulate(p) - 1))
    return float(p[-1]), dd

for cost in (0.0025, 0.005, 0.01):
    W = {n: weekly(n, cost) for n in NAMES}
    union = sorted(set().union(*[set(W[n]) for n in NAMES]))
    mat = np.array([[W[n].get(k, 0.0) for k in union] for n in NAMES])  # zero-fill
    port = mat.mean(axis=0)
    term, dd = path_stats(port)
    print(f'\n== cost {cost*100:.2f}% == union_weeks={len(union)} '
          f'active_weeks=' + ','.join(f'{n}:{len(W[n])}' for n in NAMES))
    for i, n in enumerate(NAMES):
        ti, ddi = path_stats(mat[i])
        act = [W[n][k] for k in sorted(W[n])]
        print(f'  single {n}: weekly-compound terminal(zero-fill union)={ti:.4f} '
              f'maxDD={ddi*100:.2f}% weekly_t(active weeks)={tstat(act):.2f} '
              f'({len(act)}wk, mean {np.mean(act)*100:.3f}%)')
    print(f'  PORTFOLIO equal-weight(1/3, idle=0): terminal={term:.4f} maxDD={dd*100:.2f}% '
          f'weekly_mean={port.mean()*100:.3f}% weekly_t={tstat(port):.2f} (n={len(port)}wk)')
    # active-only sensitivity
    act_port = []
    for k in union:
        vals = [W[n][k] for n in NAMES if k in W[n]]
        act_port.append(np.mean(vals))
    ta, dda = path_stats(act_port)
    print(f'  sensitivity active-only mean: terminal={ta:.4f} maxDD={dda*100:.2f}% '
          f'weekly_t={tstat(act_port):.2f}')
    if cost == 0.005:
        print('  corr COMMON weeks (pairwise, both active):')
        for i in range(3):
            row = []
            for j in range(3):
                ks = sorted(set(W[NAMES[i]]) & set(W[NAMES[j]]))
                if i == j: row.append(f'1.000(n={len(ks)})')
                elif len(ks) >= 3:
                    c = np.corrcoef([W[NAMES[i]][k] for k in ks],
                                    [W[NAMES[j]][k] for k in ks])[0, 1]
                    row.append(f'{c:.3f}(n={len(ks)})')
                else: row.append(f'nan(n={len(ks)})')
            print(f'    {NAMES[i]}: ' + ' '.join(row))
        ks3 = sorted(set(W['548']) & set(W['632']) & set(W['W4']))
        print(f'  all-three common weeks n={len(ks3)}: {ks3}')
        print('  corr UNION zero-fill (idle=0):')
        C = np.corrcoef(mat)
        for i, n in enumerate(NAMES):
            print(f'    {n}: ' + ' '.join(f'{C[i][j]:.3f}' for j in range(3)) +
                  f'  (n={len(union)})')
        # paired diff t: portfolio vs each single (union zero-fill weeks)
        for i, n in enumerate(NAMES):
            d = port - mat[i]
            print(f'  diff t portfolio-{n}: mean_diff={d.mean()*100:.3f}%/wk t={tstat(d):.2f}')
        # bootstrap terminal
        rng = np.random.default_rng(0)
        terms = [float(np.prod(1 + rng.choice(port, size=len(port), replace=True)))
                 for _ in range(2000)]
        print(f'  bootstrap(2000,seed0) terminal median={np.median(terms):.4f} '
              f'p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f}')
        # segments + yearly (portfolio, union weeks by ISO year)
        for label, ks in [('2021-2023', [k for k in union if k[0] <= 2023]),
                          ('2024-2026', [k for k in union if k[0] >= 2024])]:
            idx = [union.index(k) for k in ks]
            t_, dd_ = path_stats(port[idx])
            print(f'  segment {label}: weeks={len(ks)} terminal={t_:.4f} '
                  f'maxDD={dd_*100:.2f}% weekly_t={tstat(port[idx]):.2f}')
        for y in range(2021, 2027):
            ks = [k for k in union if k[0] == y]
            if not ks: continue
            idx = [union.index(k) for k in ks]
            t_, dd_ = path_stats(port[idx])
            ev_y = {n: sum(1 for dte, _ in events[n] if dte[:4] == str(y)) for n in NAMES}
            print(f'  year {y}: union_weeks={len(ks)} portfolio_terminal={t_:.4f} '
                  f'maxDD={dd_*100:.2f}% weekly_t={tstat(port[idx]):.2f} events={ev_y}')
print('\nformal_pass=0 (correlation diagnostic; no five-line/split-half claim; '
      'W4 decayed+split-half failed, 548/632 paper-only per prior items)')
