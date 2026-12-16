#!/usr/bin/env python3
"""5028 portfolio weekly-index weight-fix audit (continuation of 5022).

Question: how much of 5022's equal-weight portfolio maxDD -18.82% (0.5% cost)
is an artefact of treating 62 seed0's weekly MEAN trade return as a
full-capital weekly return, when the original 62 basket is 8 slots x 1/8
capital (seed0 basket terminal 2.1677, maxDD -32.66%, vs 5022 weekly index
terminal 2.8097, maxDD -61.47%)?

Fixed definition (main caliber, prescribed):
  62 weekly return = (sum of net returns of closed trades ENTERED that ISO
  week) / 8   [each trade 1/8 capital, unused slots cash = 0]
  replacing 5022's within-week mean (full capital every active week).
  548/632/W4 keep 5022's weekly-mean caliber UNCHANGED, to isolate the 62
  fix effect; they carry the same class of distortion, unfixed here.
  Portfolio = (62_fixed + 548 + 632 + W4)/4, missing week = 0, union weeks
  identical to 5022 (288).
Sensitivity: 62 attributed to EXIT week, sum/8; portfolio union then =
  union(62 exit weeks, others' entry weeks) so no trade is dropped.
Costs 0.25/0.5/1% subtracted per trade (net = gross - cost; for 62 fixed the
weekly cost therefore scales as n_week/8 * cost). Main cost 0.5%.

Caveats built into the caliber: entry-week attribution books a 10-day hold's
whole return in its entry week and successive weekly cohorts overlap in real
capital, so sum/8 fixes the within-week full-capital amplification, NOT
cross-week overlap / mark-to-market; it is still a diagnostic index, not the
basket NAV. 62 is seed0 single seed only. formal_pass=0, audit only.

Ledgers: PAT get-file from angle1597/ashare-data (read-only, same paths as
5022); if the PAT helper is unavailable, fall back to the 5025 local copies
under ../5025_ledger_overlap/pre/ledgers/ and say so in the output.
"""
import csv, datetime as dt, io, json, os, subprocess, sys
import numpy as np

HELPER = '/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py'
SRC = {
    '62s0': 'research/helper/5017_62_ledger_export/ledger_62_seed0.csv',
    '548': 'research/helper/4948_ledger_export_62_548/ledger_548.csv',
    '632': 'research/helper/5012_ledger_rebuild_audit/ledger_632_events.csv',
    'W4': 'research/helper/5012_ledger_rebuild_audit/ledger_W4_events.csv',
}
LOCAL = {'62s0': '62.csv', '548': '548.csv', '632': '632.csv', 'W4': 'W4.csv'}
LOCAL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         '..', '5025_ledger_overlap', 'pre', 'ledgers')
OTHERS = ['548', '632', 'W4']

def fetch(name, path):
    if os.path.exists(HELPER):
        out = subprocess.run(['python3', HELPER, 'get-file', 'angle1597',
                              'ashare-data', path], capture_output=True, text=True)
        try:
            d = json.loads(out.stdout)
        except Exception:
            d = {}
        if d.get('status') == 200:
            return d['content'], f'PAT get-file {path}'
        print(f'PAT fetch failed for {name} status={d.get("status")}, '
              f'falling back to 5025 local copy')
    lp = os.path.join(LOCAL_DIR, LOCAL[name])
    with open(lp) as f:
        return f.read(), f'5025 local copy {os.path.normpath(lp)}'

events = {}   # name -> list of (entry_date, exit_date or None, gross_r)
for name, path in SRC.items():
    content, src = fetch(name, path)
    rows = list(csv.DictReader(io.StringIO(content)))
    if name == '62s0':
        closed = [r for r in rows if r['status'] == 'closed']
        opened = [r for r in rows if r['status'] != 'closed']
        chk = max(abs(float(r['net_r_05']) - (float(r['gross_r']) - 0.005))
                  for r in closed)
        cap = np.array([float(r['cap_ent']) for r in closed])
        print(f'62 check: rows={len(rows)} closed={len(closed)} '
              f'open_excluded={len(opened)} '
              f'max|net_r_05-(gross_r-0.005)|={chk:.2e} '
              f'cap_ent mean={cap.mean():.4f} median={np.median(cap):.4f} '
              f'min={cap.min():.4f} max={cap.max():.4f} (prescribed fix uses '
              f'flat 1/8=0.1250, not ledger cap_ent)')
        ev = [(r['entry_date'], r['exit_date'], float(r['gross_r']))
              for r in closed]
    elif name == '548':
        ev = [(r['entry_date'], None, float(r['net_ret']) + 0.005) for r in rows]
    else:
        ev = [(r['entry_date'], r.get('exit_date'), float(r['r'])) for r in rows]
    ev.sort()
    events[name] = ev
    print(f'ledger {name}: n={len(ev)} entry {ev[0][0]}..{ev[-1][0]} src={src}')
print('62 is seed0 single seed only (5017: seed0 basket terminal 2.1677 '
      'maxDD -32.66% vs 30-seed median 2.7307); NOT a 30-seed representative')

def wk_of(date):
    y, w, _ = dt.date.fromisoformat(date).isocalendar()
    return (y, w)

# 62 trades per entry week (caliber diagnostic, cost-independent)
cnt = {}
for d0, _, _ in events['62s0']:
    cnt[wk_of(d0)] = cnt.get(wk_of(d0), 0) + 1
cv = np.array(sorted(cnt.values()), float)
print(f'62 entry weeks={len(cnt)} trades/week min={cv.min():.0f} '
      f'median={np.median(cv):.0f} mean={cv.mean():.3f} max={cv.max():.0f}; '
      f'sum/8 = mean*(n/8), mean scale factor={cv.mean()/8:.3f}')

def weekly_mean(name, cost):
    """5022 caliber: within-week mean of net returns, entry-week key."""
    wk = {}
    for d0, _, g in events[name]:
        wk.setdefault(wk_of(d0), []).append(g - cost)
    return {k: float(np.mean(v)) for k, v in wk.items()}

def weekly_62_fixed(cost, attrib='entry'):
    """sum of net returns / 8, keyed by entry (main) or exit (sensitivity)."""
    wk = {}
    for d0, d1, g in events['62s0']:
        k = wk_of(d0 if attrib == 'entry' else d1)
        wk[k] = wk.get(k, 0.0) + (g - cost) / 8.0
    return wk

def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 3 or x.std(ddof=1) == 0:
        return float('nan')
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

def path_stats(rets, keys=None):
    p = np.concatenate([[1.0], np.cumprod(1 + np.asarray(rets, float))])
    dd_series = p / np.maximum.accumulate(p) - 1
    i = int(np.argmin(dd_series))
    peak = int(np.argmax(p[:i + 1])) if i > 0 else 0
    loc = ''
    if keys is not None and i > 0:
        loc = (f' peak_week={keys[peak - 1] if peak > 0 else "start"}'
               f' trough_week={keys[i - 1]}')
    return float(p[-1]), float(dd_series[i]), loc

def series_on(wk_dict, union):
    return np.array([wk_dict.get(k, 0.0) for k in union])

def report(label, rets, union, active_rets=None):
    term, dd, loc = path_stats(rets, union)
    line = (f'  {label}: terminal={term:.4f} maxDD={dd*100:.2f}% '
            f'weekly_mean(union)={np.mean(rets)*100:.3f}% '
            f'weekly_t(union {len(union)}wk)={tstat(rets):.2f}')
    if active_rets is not None:
        line += (f' weekly_t(active {len(active_rets)}wk)={tstat(active_rets):.2f}'
                 f' mean_active={np.mean(active_rets)*100:.3f}%')
    print(line + loc)
    return term, dd

for cost in (0.0025, 0.005, 0.01):
    W_old = {n: weekly_mean(n, cost) for n in ['62s0'] + OTHERS}
    W_fix = weekly_62_fixed(cost, 'entry')
    W_exit = weekly_62_fixed(cost, 'exit')
    union = sorted(set().union(*[set(W_old[n]) for n in W_old]))
    union_exit = sorted(set(W_exit) | set().union(*[set(W_old[n]) for n in OTHERS]))
    others = {n: series_on(W_old[n], union) for n in OTHERS}
    s62_old = series_on(W_old['62s0'], union)
    s62_fix = series_on(W_fix, union)
    port_old = (s62_old + sum(others.values())) / 4
    port_fix = (s62_fix + sum(others.values())) / 4
    others_x = {n: series_on(W_old[n], union_exit) for n in OTHERS}
    s62_exit = series_on(W_exit, union_exit)
    port_exit = (s62_exit + sum(others_x.values())) / 4

    print(f'\n== cost {cost*100:.2f}% == union_weeks={len(union)} '
          f'union_exit_weeks={len(union_exit)} '
          f'active 62entry={len(W_fix)} 62exit={len(W_exit)} '
          + ','.join(f'{n}:{len(W_old[n])}' for n in OTHERS))
    t_old62, dd_old62 = report('62s0 OLD weekly-mean (5022)', s62_old, union,
                               [W_old['62s0'][k] for k in sorted(W_old['62s0'])])
    t_fix62, dd_fix62 = report('62s0 FIX sum/8 entry-week', s62_fix, union,
                               [W_fix[k] for k in sorted(W_fix)])
    report('62s0 FIX sum/8 EXIT-week (sensitivity)', s62_exit, union_exit,
           [W_exit[k] for k in sorted(W_exit)])
    for n in OTHERS:
        report(f'single {n} weekly-mean (unchanged, distortion unfixed)',
               others[n], union, [W_old[n][k] for k in sorted(W_old[n])])
    t_po, dd_po = report('PORTFOLIO old (5022, 62 full-capital mean)',
                         port_old, union)
    t_pf, dd_pf = report('PORTFOLIO fixed (62 sum/8 entry)', port_fix, union)
    t_px, dd_px = report('PORTFOLIO fixed EXIT-week sensitivity',
                         port_exit, union_exit)
    print(f'  DD attribution: portfolio maxDD old {dd_po*100:.2f}% -> fixed '
          f'{dd_pf*100:.2f}% (exit-week {dd_px*100:.2f}%); change '
          f'{(dd_pf-dd_po)*100:+.2f}pp; share of old |DD| removed by fix = '
          f'{(abs(dd_po)-abs(dd_pf))/abs(dd_po)*100:.1f}% '
          f'(exit-week share removed '
          f'{(abs(dd_po)-abs(dd_px))/abs(dd_po)*100:.1f}%)')
    print(f'  62 single DD old {dd_old62*100:.2f}% -> fixed {dd_fix62*100:.2f}%; '
          f'terminal old {t_old62:.4f} -> fixed {t_fix62:.4f} '
          f'(basket seed0 reference terminal 2.1677 maxDD -32.66%)')
    print(f'  portfolio terminal old {t_po:.4f} -> fixed {t_pf:.4f} '
          f'(exit-week {t_px:.4f}); weekly_t old {tstat(port_old):.2f} -> '
          f'fixed {tstat(port_fix):.2f} (exit-week {tstat(port_exit):.2f})')
    d = port_fix - port_old
    print(f'  paired diff fixed-old portfolio: mean {d.mean()*100:.3f}%/wk '
          f't={tstat(d):.2f} (= (62fix-62old)/4 by construction)')

    if cost == 0.005:
        print('  replication check vs 5022 (0.5%): 62old terminal 2.8097 '
              'maxDD -61.47%, portfolio old terminal 2.9588 maxDD -18.82% '
              'weekly_t 3.03')
        rng = np.random.default_rng(0)
        for lab, port in [('old', port_old), ('fixed', port_fix),
                          ('fixed-exit', port_exit)]:
            terms = [float(np.prod(1 + rng.choice(port, size=len(port),
                                                   replace=True)))
                     for _ in range(2000)]
            print(f'  bootstrap(2000,seed0) {lab} terminal '
                  f'median={np.median(terms):.4f} '
                  f'p10={np.percentile(terms, 10):.4f} '
                  f'p90={np.percentile(terms, 90):.4f}')
        for lab, ks in [('2021-2023', [k for k in union if k[0] <= 2023]),
                        ('2024-2026', [k for k in union if k[0] >= 2024])]:
            idx = [union.index(k) for k in ks]
            for nm, s in [('62old', s62_old), ('62fix', s62_fix),
                          ('port_old', port_old), ('port_fix', port_fix)]:
                t_, dd_, _ = path_stats(s[idx])
                print(f'  segment {lab} {nm}: weeks={len(ks)} '
                      f'terminal={t_:.4f} maxDD={dd_*100:.2f}% '
                      f'weekly_t={tstat(s[idx]):.2f}')
            ksx = [k for k in union_exit if (k[0] <= 2023) == (lab == '2021-2023')]
            idx_x = [union_exit.index(k) for k in ksx]
            for nm, s in [('62exit', s62_exit), ('port_exit', port_exit)]:
                t_, dd_, _ = path_stats(s[idx_x])
                print(f'  segment {lab} {nm}: weeks={len(ksx)} '
                      f'terminal={t_:.4f} maxDD={dd_*100:.2f}% '
                      f'weekly_t={tstat(s[idx_x]):.2f}')
        for y in range(2021, 2027):
            ks = [k for k in union if k[0] == y]
            if not ks:
                continue
            idx = [union.index(k) for k in ks]
            parts = []
            for nm, s in [('62old', s62_old), ('62fix', s62_fix),
                          ('port_old', port_old), ('port_fix', port_fix)]:
                t_, dd_, _ = path_stats(s[idx])
                parts.append(f'{nm} term={t_:.4f} DD={dd_*100:.2f}% '
                             f't={tstat(s[idx]):.2f}')
            ksx = [k for k in union_exit if k[0] == y]
            idx_x = [union_exit.index(k) for k in ksx]
            for nm, s in [('62exit', s62_exit), ('port_exit', port_exit)]:
                t_, dd_, _ = path_stats(s[idx_x])
                parts.append(f'{nm} term={t_:.4f} DD={dd_*100:.2f}% '
                             f't={tstat(s[idx_x]):.2f}')
            print(f'  year {y}: union_weeks={len(ks)} ' + '; '.join(parts))

print('\nformal_pass=0 (weight-caliber audit; 548/632/W4 weekly-mean '
      'distortion left unfixed by design; 62 seed0 single seed; sum/8 still '
      'entry-week attribution with cross-week overlap, not basket NAV; '
      'no five-line/split-half claim, no new candidate)')
