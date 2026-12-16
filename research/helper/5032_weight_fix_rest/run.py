#!/usr/bin/env python3
"""5032 weight-fix feasibility audit for 548/632/W4 weekly indices (cont. 5028).

Original basket definitions (checked, not invented):
  632/W4: single-slot full-capital sequential basket. Per seed 0-29, scan
    entry days in order; if capital busy (entry <= free) skip day; else pick
    ONE candidate at random among that day's candidates (rng.integers for
    632, rng.choice two-pass for W4), cap *= 1 + f*(r-cost), free = exit
    (W4: exit+1). f = 100-share lot fraction of 10000 capital.
    Source: repo research/helper/5012_ledger_rebuild_audit/run.py
    basket632()/basketW4() exact ledger-only replicas, reconciled vs
    aggregate medians 632=1.5274, W4=3.7996 @0.5% cost. Ledgers carry
    en/ex/f/r/entry_date/exit_date, so taken trades are exactly
    reconstructible per seed from the ledger alone.
  548: same single-slot template in frozen local engine
    18w-work/548_qturn_lowcold.py basket() (CAP=10000, free=ex,
    cap*=1+f*(r-COST), rng.integers among same-day candidates;
    aggregate basket median 1.9259, n_trades_median 29 of 153 events).
    BUT repo ledger_548.csv (4948) has NO en/ex/f columns and exit_date empty
    (4948 report: signal/exit fields empty in source). f is derivable from
    entry_price via the engine lot formula, but slot occupancy (whether a
    later entry day is <= previous exit panel index) and within-day
    candidate order for rng indexing cannot be verified from the ledger
    alone -> exact per-seed reconstruction HOLD for 548. No weight invented.

Fixed weekly return (632/W4, per seed): taken trades attributed to entry
ISO week, weekly ret = prod(1+f*(r-cost)) - 1 over taken trades that week
(single slot: capital fully in at most one trade at a time; sequential
re-entries within a week compound). Compounding fixed weekly rets over
union weeks must equal the seed basket terminal exactly (checked).
62 keeps 5028 fix (sum/8 entry week, seed0). 548 keeps 5022/5028 weekly
mean UNFIXED (HOLD) -> four-strategy portfolio reported as PARTIAL fix
(62+632+W4 fixed, 548 mean), per seed s=0..29 for 632/W4, plus seed0.
Costs 0.25/0.5/1% per trade. formal_pass=0, audit only.
"""
import csv, datetime as dt, io, json, os, subprocess
import numpy as np

HELPER = '/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py'
SRC = {
    '62s0': 'research/helper/5017_62_ledger_export/ledger_62_seed0.csv',
    '548': 'research/helper/4948_ledger_export_62_548/ledger_548.csv',
    '632': 'research/helper/5012_ledger_rebuild_audit/ledger_632_events.csv',
    'W4': 'research/helper/5012_ledger_rebuild_audit/ledger_W4_events.csv',
}

def fetch(path):
    out = subprocess.run(['python3', HELPER, 'get-file', 'angle1597',
                          'ashare-data', path], capture_output=True, text=True)
    d = json.loads(out.stdout)
    assert d.get('status') == 200, (path, d.get('status'))
    return list(csv.DictReader(io.StringIO(d['content'])))

rows = {n: fetch(p) for n, p in SRC.items()}
for n in SRC:
    print(f'ledger {n}: rows={len(rows[n])} cols={list(rows[n][0])} src=PAT {SRC[n]}')

def wk_of(date):
    y, w, _ = dt.date.fromisoformat(date).isocalendar()
    return (y, w)

def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 3 or x.std(ddof=1) == 0:
        return float('nan')
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

def path_stats(rets, keys=None):
    p = np.concatenate([[1.0], np.cumprod(1 + np.asarray(rets, float))])
    dd = p / np.maximum.accumulate(p) - 1
    i = int(np.argmin(dd)); peak = int(np.argmax(p[:i + 1])) if i > 0 else 0
    loc = ''
    if keys is not None and i > 0:
        loc = f' peak={keys[peak-1] if peak>0 else "start"} trough={keys[i-1]}'
    return float(p[-1]), float(dd[i]), loc

# ---- 62 fixed (5028) and 548 weekly mean (unfixed, HOLD) ----
ev62 = [(r['entry_date'], float(r['gross_r'])) for r in rows['62s0']
        if r['status'] == 'closed']
ev548 = [(r['entry_date'], float(r['net_ret']) + 0.005) for r in rows['548']]
print(f'62 closed={len(ev62)} (open excluded={len(rows["62s0"])-len(ev62)}); '
      f'548 events={len(ev548)}')

def weekly_62fix(cost):
    wk = {}
    for d0, g in ev62:
        wk[wk_of(d0)] = wk.get(wk_of(d0), 0.0) + (g - cost) / 8.0
    return wk

def weekly_mean(ev, cost):
    wk = {}
    for d0, g in ev:
        wk.setdefault(wk_of(d0), []).append(g - cost)
    return {k: float(np.mean(v)) for k, v in wk.items()}

# ---- 632/W4 exact taken-trade reconstruction (5012 replica) ----
def parse_events(name):
    ev = []
    for r in rows[name]:
        ev.append(dict(entry_date=r['entry_date'], exit_date=r['exit_date'],
                       en=int(r['en']), ex=int(r['ex']),
                       f=float(r['f']), r=float(r['r']), yr=int(r['yr'])))
    return ev

ev632, evW4 = parse_events('632'), parse_events('W4')

def taken_632(seed):
    by = {}
    for r in ev632: by.setdefault(r['en'], []).append(r)
    rng = np.random.default_rng(seed); free = -1; taken = []
    for t in sorted(by):
        if t <= free: continue
        tr = by[t][int(rng.integers(len(by[t])))]
        taken.append(tr); free = tr['ex']
    return taken

def taken_W4(seed):
    # 5012 basketW4 two-pass; engine window [s,e) replaced by ledger range
    # (all ledger entries are in-window by construction; reconciled below)
    by = {}
    for r in evW4: by.setdefault(r['en'], []).append(r)
    rng = np.random.default_rng(seed); tl = []; free = -10**9
    for en in sorted(by):
        if en < free: continue
        tr = by[en][int(rng.choice(len(by[en])))]
        if tr['ex'] < 0 or tr['ex'] <= en: continue
        tl.append(tr); free = tr['ex'] + 1
    taken = []; free2 = -10**9
    for tr in tl:
        if tr['en'] < free2 or tr['f'] <= 0: continue
        taken.append(tr); free2 = tr['ex'] + 1
    return taken

TAKEN = {'632': [taken_632(s) for s in range(30)],
         'W4': [taken_W4(s) for s in range(30)]}
for n in ('632', 'W4'):
    ns = [len(t) for t in TAKEN[n]]
    fs = np.array([x['f'] for x in (ev632 if n == '632' else evW4)])
    print(f'{n} single-slot: events={len(ev632 if n=="632" else evW4)} '
          f'taken/seed min={min(ns)} median={int(np.median(ns))} max={max(ns)}; '
          f'f mean={fs.mean():.4f} median={np.median(fs):.4f} min={fs.min():.4f} '
          f'max={fs.max():.4f} f<=0:{int((fs<=0).sum())}')

def weekly_fixed(taken, cost):
    wk = {}
    for tr in taken:
        k = wk_of(tr['entry_date'])
        wk[k] = wk.get(k, 1.0) * (1 + tr['f'] * (tr['r'] - cost))
    return {k: v - 1 for k, v in wk.items()}

def basket_terminal(taken, cost):
    return float(np.prod([1 + tr['f'] * (tr['r'] - cost) for tr in taken]))

# reconciliation vs 5012 aggregate medians
for n, ref in (('632', {0.0025: 1.6237, 0.005: 1.5274, 0.01: 1.3511}),
               ('W4', {0.0025: 5.3617, 0.005: 3.7996, 0.01: 1.9034})):
    for cost in (0.0025, 0.005, 0.01):
        terms = [basket_terminal(t, cost) for t in TAKEN[n]]
        print(f'RECONCILE {n} cost={cost}: basket median={np.median(terms):.4f} '
              f'p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} '
              f'vs 5012 median {ref[cost]}')

# ---- 548 HOLD diagnostics ----
days548 = sorted(set(d for d, _ in ev548))
from collections import Counter
cnt548 = Counter(d for d, _ in ev548)
f548 = []
for r in rows['548']:
    o = float(r['entry_price']); sh = int(10000 // (o * 100)) * 100
    f548.append(sh * o / 10000 if sh > 0 else 0.0)
f548 = np.array(f548)
gaps = [(dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
        for a, b in zip(days548, days548[1:])]
close_pairs = [(a, b) for a, b in zip(days548, days548[1:])
               if (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days <= 7]
print(f'548 HOLD diag: events={len(ev548)} entry_days={len(days548)} '
      f'candidates/day max={max(cnt548.values())} median={np.median(list(cnt548.values())):.0f} '
      f'days_with_>1={sum(1 for v in cnt548.values() if v>1)}')
print('548 ledger empty fields: ' + ', '.join(f"{c}={sum(1 for r in rows['548'] if not r[c])}/{len(rows['548'])}" for c in ('signal_date','exit_date','exit_price')))
print(f'548 f derivable from entry_price (engine lot formula, CAP=10000): '
      f'mean={f548.mean():.4f} median={np.median(f548):.4f} min={f548.min():.4f} '
      f'max={f548.max():.4f} f<=0:{int((f548<=0).sum())}; but ledger has no en/ex/f columns and exit_date is empty (above) -> slot occupancy vs ex=en+4 '
      f'(defer) unverifiable from ledger alone')
print(f'548 consecutive entry-day calendar gaps <=7d: {len(close_pairs)} pairs '
      f'{close_pairs[:10]} (occupancy ambiguous without trading-day index); '
      f'aggregate reference (local engine json, not repo ledger): basket '
      f'median 1.9259, n_trades_median 29/153 events @0.5%')

# ---- portfolio: partial fix per seed ----
for cost in (0.0025, 0.005, 0.01):
    w62 = weekly_62fix(cost); w548 = weekly_mean(ev548, cost)
    w632m = weekly_mean([(x['entry_date'], x['r']) for x in ev632], cost)
    wW4m = weekly_mean([(x['entry_date'], x['r']) for x in evW4], cost)
    union = sorted(set(w62) | set(w548) | set(w632m) | set(wW4m))
    def ser(w): return np.array([w.get(k, 0.0) for k in union])
    s62, s548, s632m, sW4m = ser(w62), ser(w548), ser(w632m), ser(wW4m)
    port_5028 = (s62 + s548 + s632m + sW4m) / 4
    t28, dd28, loc28 = path_stats(port_5028, union)
    print(f'\n== cost {cost*100:.2f}% == union_weeks={len(union)}')
    print(f'  5028 replication (62fix+548/632/W4 mean): terminal={t28:.4f} '
          f'maxDD={dd28*100:.2f}% weekly_t={tstat(port_5028):.2f}{loc28}')
    for n, sm, wm in (('548', s548, w548), ('632', s632m, w632m), ('W4', sW4m, wW4m)):
        t_, dd_, _ = path_stats(sm, union)
        act = [wm[k] for k in sorted(wm)]
        print(f'  single {n} weekly-MEAN index (5022 caliber): terminal={t_:.4f} '
              f'maxDD={dd_*100:.2f}% weekly_t(active {len(act)}wk)={tstat(act):.2f} '
              f'mean_active={np.mean(act)*100:.3f}%')
    # fixed singles + partial-fix portfolio across seeds
    stats = {'632': [], 'W4': [], 'port': []}
    maxdiff = 0.0
    for s in range(30):
        series = {}
        for n in ('632', 'W4'):
            wf = weekly_fixed(TAKEN[n][s], cost)
            sf = ser(wf); series[n] = sf
            term_w = float(np.prod(1 + sf))
            maxdiff = max(maxdiff, abs(term_w - basket_terminal(TAKEN[n][s], cost)))
            t_, dd_, _ = path_stats(sf, union)
            act = [wf[k] for k in sorted(wf)]
            stats[n].append((t_, dd_, tstat(act), len(act)))
        port = (s62 + s548 + series['632'] + series['W4']) / 4
        t_, dd_, loc_ = path_stats(port, union)
        d = port - port_5028
        stats['port'].append((t_, dd_, tstat(port), tstat(d), loc_))
    print(f'  weekly-fixed compounding == basket terminal: max|diff| over '
          f'60 seed-strategies = {maxdiff:.2e}')
    for n in ('632', 'W4'):
        a = np.array([x[:3] for x in stats[n]])
        print(f'  single {n} FIXED (single-slot taken, 30 seeds): terminal '
              f'median={np.median(a[:,0]):.4f} p10={np.percentile(a[:,0],10):.4f} '
              f'p90={np.percentile(a[:,0],90):.4f}; maxDD median={np.median(a[:,1])*100:.2f}% '
              f'p10(worst decile)={np.percentile(a[:,1],10)*100:.2f}%; '
              f'weekly_t(active) median={np.median(a[:,2]):.2f}; '
              f'active weeks median={int(np.median([x[3] for x in stats[n]]))}')
    a = np.array([x[:4] for x in stats['port']])
    print(f'  PORTFOLIO partial-fix (62fix+548meanHOLD+632fix+W4fix)/4, 30 seeds: '
          f'terminal median={np.median(a[:,0]):.4f} p10={np.percentile(a[:,0],10):.4f} '
          f'p90={np.percentile(a[:,0],90):.4f}; maxDD median={np.median(a[:,1])*100:.2f}% '
          f'p10={np.percentile(a[:,1],10)*100:.2f}% p90={np.percentile(a[:,1],90)*100:.2f}%; '
          f'weekly_t median={np.median(a[:,2]):.2f}; paired diff vs 5028 '
          f't median={np.median(a[:,3]):.2f}')
    s0 = stats['port'][0]
    print(f'  PORTFOLIO partial-fix seed0: terminal={s0[0]:.4f} '
          f'maxDD={s0[1]*100:.2f}% weekly_t={s0[2]:.2f} paired_t={s0[3]:.2f}{s0[4]}')
    if cost == 0.005:
        for lab, ks in (('2021-2023', [k for k in union if k[0] <= 2023]),
                        ('2024-2026', [k for k in union if k[0] >= 2024])):
            idx = [union.index(k) for k in ks]
            seg28 = path_stats(port_5028[idx])
            seg_terms, seg_dds, seg_ts = [], [], []
            for s in range(30):
                port = (s62 + s548 + ser(weekly_fixed(TAKEN['632'][s], cost))
                        + ser(weekly_fixed(TAKEN['W4'][s], cost))) / 4
                t_, dd_, _ = path_stats(port[idx])
                seg_terms.append(t_); seg_dds.append(dd_); seg_ts.append(tstat(port[idx]))
            print(f'  segment {lab}: weeks={len(ks)} 5028 terminal={seg28[0]:.4f} '
                  f'maxDD={seg28[1]*100:.2f}% weekly_t={tstat(port_5028[idx]):.2f}; '
                  f'partial-fix terminal median={np.median(seg_terms):.4f} '
                  f'maxDD median={np.median(seg_dds)*100:.2f}% '
                  f'weekly_t median={np.median(seg_ts):.2f}')
        for y in range(2021, 2027):
            ks = [k for k in union if k[0] == y]
            if not ks: continue
            idx = [union.index(k) for k in ks]
            y28 = path_stats(port_5028[idx])
            yterms, yts = [], []
            for s in range(30):
                port = (s62 + s548 + ser(weekly_fixed(TAKEN['632'][s], cost))
                        + ser(weekly_fixed(TAKEN['W4'][s], cost))) / 4
                yterms.append(path_stats(port[idx])[0]); yts.append(tstat(port[idx]))
            print(f'  year {y}: weeks={len(ks)} 5028 terminal={y28[0]:.4f} '
                  f'weekly_t={tstat(port_5028[idx]):.2f}; partial-fix terminal '
                  f'median={np.median(yterms):.4f} weekly_t median={np.median(yts):.2f}')

print('\nformal_pass=0 (weight-caliber audit; 632/W4 exact single-slot '
      'reconstruction, 548 HOLD missing en/ex in ledger, portfolio is '
      'partial-fix only; no five-line/split-half claim, no new candidate)')
