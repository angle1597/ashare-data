#!/usr/bin/env python3
"""5022 four-ledger portfolio correlation (62 seed0 / 548 / 632 / W4),
continuation of 5017/5018. Audit only, formal_pass=0, no new candidate.

62 ledger is seed0 ONLY (single seed, terminal 2.1677 vs 30-seed median
2.7307 per 5017); it does NOT represent the 30-seed distribution.

Ledgers fetched from repo angle1597/ashare-data via PAT helper get-file:
  62 : research/helper/5017_62_ledger_export/ledger_62_seed0.csv
       (916 rows; closed=913 used, open_at_end_marked=3 excluded as
        unclosed mark-to-market with net_r_05 empty; gross_r = gross)
  548: research/helper/4948_ledger_export_62_548/ledger_548.csv (153,
       net_ret = gross - 0.005, so gross = net_ret + 0.005)
  632: research/helper/5012_ledger_rebuild_audit/ledger_632_events.csv (35, r=gross)
  W4 : research/helper/5012_ledger_rebuild_audit/ledger_W4_events.csv (247, r=gross)

Weekly return definition copied verbatim from 5018 (same caliber):
  - week key = ISO (year, week) of entry_date (entry-week attribution);
  - strategy weekly return = equal-weight mean of that week's event net
    returns (gross r - cost); no-event week = missing for common-week
    correlation, filled 0 over union weeks (idle-cash) for union corr;
  - equal-weight portfolio: over union weeks, weekly return = mean of the
    4 strategies with missing = 0 (1/4 capital each, idle = 0), compounded.
    Sensitivity: mean of active strategies only.
  - weekly-compounded terminal is a diagnostic index (full capital assumed
    each active week, within-week events averaged); NOT the original basket
    terminal. Distortion is largest for 62: original is 8 slots x 1/8
    capital, 10-day hold, ~913 trades over 262 entry weeks, whereas this
    index compounds the weekly mean trade return at full capital weekly.
Costs 0.25/0.5/1% subtracted per event; main 0.5%.
Bootstrap p10/p90: resample union weeks, 2000 draws, seed 0 (as 5018).
"""
import csv, datetime as dt, io, json, subprocess, sys
import numpy as np

HELPER = '/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py'
SRC = {
    '62s0': 'research/helper/5017_62_ledger_export/ledger_62_seed0.csv',
    '548': 'research/helper/4948_ledger_export_62_548/ledger_548.csv',
    '632': 'research/helper/5012_ledger_rebuild_audit/ledger_632_events.csv',
    'W4': 'research/helper/5012_ledger_rebuild_audit/ledger_W4_events.csv',
}
NAMES = ['62s0', '548', '632', 'W4']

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
    if name == '62s0':
        closed = [r for r in rows if r['status'] == 'closed']
        opened = [r for r in rows if r['status'] != 'closed']
        chk = max(abs(float(r['net_r_05']) - (float(r['gross_r']) - 0.005)) for r in closed)
        print(f'62 check: rows={len(rows)} closed={len(closed)} open_excluded={len(opened)} '
              f'max|net_r_05-(gross_r-0.005)|={chk:.2e} burst_entry_rows='
              f'{sum(int(r["burst_signal_day"]) for r in rows)}')
        ev = [(r['entry_date'], float(r['gross_r'])) for r in closed]
    elif name == '548':
        ev = [(r['entry_date'], float(r['net_ret']) + 0.005) for r in rows]
    else:
        ev = [(r['entry_date'], float(r['r'])) for r in rows]
    ev.sort()
    events[name] = ev
    print(f'ledger {name}: n={len(ev)} entry {ev[0][0]}..{ev[-1][0]} '
          f'gross_mean={np.mean([g for _, g in ev])*100:.3f}% src={path}')
print('62 is seed0 single seed only (5017: seed0 terminal 2.1677 vs 30-seed '
      'median 2.7307); NOT a 30-seed representative')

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
    mat = np.array([[W[n].get(k, 0.0) for k in union] for n in NAMES])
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
    print(f'  PORTFOLIO equal-weight(1/4, idle=0): terminal={term:.4f} maxDD={dd*100:.2f}% '
          f'weekly_mean={port.mean()*100:.3f}% weekly_t={tstat(port):.2f} (n={len(port)}wk)')
    act_port = [np.mean([W[n][k] for n in NAMES if k in W[n]]) for k in union]
    ta, dda = path_stats(act_port)
    print(f'  sensitivity active-only mean: terminal={ta:.4f} maxDD={dda*100:.2f}% '
          f'weekly_t={tstat(act_port):.2f}')
    if cost == 0.005:
        print('  corr COMMON weeks (pairwise, both active):')
        for i in range(4):
            row = []
            for j in range(4):
                ks = sorted(set(W[NAMES[i]]) & set(W[NAMES[j]]))
                if i == j: row.append(f'1.000(n={len(ks)})')
                elif len(ks) >= 3:
                    c = np.corrcoef([W[NAMES[i]][k] for k in ks],
                                    [W[NAMES[j]][k] for k in ks])[0, 1]
                    row.append(f'{c:.3f}(n={len(ks)})')
                else: row.append(f'nan(n={len(ks)})')
            print(f'    {NAMES[i]}: ' + ' '.join(row))
        ks4 = sorted(set.intersection(*[set(W[n]) for n in NAMES]))
        print(f'  all-four common weeks n={len(ks4)}: {ks4}')
        print('  corr UNION zero-fill (idle=0):')
        C = np.corrcoef(mat)
        for i, n in enumerate(NAMES):
            print(f'    {n}: ' + ' '.join(f'{C[i][j]:.3f}' for j in range(4)) +
                  f'  (n={len(union)})')
        for i, n in enumerate(NAMES):
            d = port - mat[i]
            print(f'  diff t portfolio-{n}: mean_diff={d.mean()*100:.3f}%/wk t={tstat(d):.2f}')
        # 5018 three-strategy portfolio recomputed on this 4-union for comparison
        port3 = mat[1:].mean(axis=0)
        t3, dd3 = path_stats(port3)
        d = port - port3
        print(f'  port3(548/632/W4,1/3) on same union: terminal={t3:.4f} '
              f'maxDD={dd3*100:.2f}% weekly_t={tstat(port3):.2f}; '
              f'diff t port4-port3 mean={d.mean()*100:.3f}%/wk t={tstat(d):.2f}')
        rng = np.random.default_rng(0)
        terms = [float(np.prod(1 + rng.choice(port, size=len(port), replace=True)))
                 for _ in range(2000)]
        print(f'  bootstrap(2000,seed0) terminal median={np.median(terms):.4f} '
              f'p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f}')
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
print('\nformal_pass=0 (correlation audit; 62 seed0 single-seed limitation; '
      'no five-line/split-half claim, no new candidate)')
