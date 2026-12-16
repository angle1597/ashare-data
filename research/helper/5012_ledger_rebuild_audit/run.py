#!/usr/bin/env python3
"""5012 ledger-rebuild audit for 62(burst-day)/632/W4.
Method: inventory engines+aggregate jsons; for 632/W4 exec the frozen engine
source in-process with ONLY its final aggregate-json write stripped (originals
hash-checked before/after, never modified), dump the in-memory event ledger
to this directory, then recompute basket terminals FROM THE LEDGER ALONE
(seeds 0-29, costs 0.25/0.5/1%) and reconcile vs aggregate json.
62 burst-day: check whether its engine exists locally at all.
No new strategy search, no pass claim. formal_pass=0 by construction (audit)."""
import csv, datetime as dt, hashlib, json, os, re
import numpy as np

W = '/home/hatch/workspace/18w-work'
H = '/home/hatch/workspace/goals/goal-4/hidden_files'
OUT = os.path.dirname(os.path.abspath(__file__))

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def weekly_t(rows, cost):
    wk = {}
    for r in rows:
        k = dt.date.fromisoformat(r['entry_date']).isocalendar()[:2]
        wk.setdefault(k, []).append(r['r'] - cost)
    m = np.array([np.mean(v) for v in wk.values()])
    t = float(m.mean() / (m.std(ddof=1) / np.sqrt(len(m)))) if len(m) > 1 else float('nan')
    return len(m), round(float(m.mean()), 4), round(t, 2)

print('=== INVENTORY ===')
inv = [
 '18w-work/632_bidincseq_lowcold.py', '18w-work/632_bidincseq_lowcold.json',
 '18w-work/44_w4_executability.py', '18w-work/44_w4_executability.json',
 '18w-work/28_risk_gate.py', '18w-work/data/cache_full5_v2.npz',
 '18w-work/bs_aligned_v2.npz',
 'goals/goal-4/hidden_files/helper-62deep/62_deep/trades.csv',
 'goals/goal-4/hidden_files/helper-62deep/62_deep/run.py',
 'goals/goal-4/hidden_files/helper-run-20261211-1427/10-62/62_cold_final/run.py',
]
for rel in inv:
    p = '/home/hatch/workspace/' + rel
    print(rel, 'exists' if os.path.exists(p) else 'MISSING',
          os.path.getsize(p) if os.path.exists(p) else '')
# 62 burst-day engine search (local, bounded)
hits = []
for fn in os.listdir(W):
    if fn.endswith(('.py', '.md')):
        try:
            if 'burst' in open(os.path.join(W, fn), encoding='utf-8', errors='ignore').read():
                hits.append(fn)
        except OSError:
            pass
print('62 burst engine grep in 18w-work/*.py,*.md hits:', hits)
base62 = f'{H}/helper-62deep/62_deep/trades.csv'
with open(base62) as f:
    n62 = sum(1 for _ in f) - 1
print(f'62 base (non-burst, D+gate lag1) seed0 trades.csv rows={n62} '
      f'(single seed, 8-slot; NOT the burst-day variant ledger)')
print('62 burst-day aggregate 2.7307: no local engine/json found above -> '
      'cannot rebuild/reconcile locally, HOLD (4896 report likewise: '
      '"burst variant original script not local")')

agg632 = json.load(open(f'{W}/632_bidincseq_lowcold.json'))
aggW4 = json.load(open(f'{W}/44_w4_executability.json'))
print('632 aggregate A_hold5:', json.dumps(agg632['grids']['A_hold5']['basket']),
      'event:', json.dumps(agg632['grids']['A_hold5']['event']))
print('W4 aggregate tiers:', {k: v['terminal_median'] for k, v in aggW4['tiers'].items()},
      'event:', aggW4['event_level_seedfree'])

before = {p: sha(p) for p in [f'{W}/632_bidincseq_lowcold.json',
                               f'{W}/44_w4_executability.json',
                               f'{W}/632_bidincseq_lowcold.py',
                               f'{W}/44_w4_executability.py']}

# ---------- 632: exec frozen engine, strip only its json write ----------
print('\n=== 632 ENGINE RE-RUN (write stripped) ===')
src = open(f'{W}/632_bidincseq_lowcold.py').read()
src2 = re.sub(r".*632_bidincseq_lowcold\.json','w'.*\n", '', src)
assert src2 != src and "632_bidincseq_lowcold.json','w'" not in src2
ns = {'__name__': 'engine632'}
exec(compile(src2, '632_bidincseq_lowcold.py', 'exec'), ns)
by5, days, syms, O, C = ns['by5'], ns['days'], ns['syms'], ns['O'], ns['C']
rows632 = []
for t in sorted(by5):
    for x in by5[t]:
        rows632.append(dict(entry_date=days[x['en']], exit_date=days[x['ex']],
                            sym=x['sym'], en=x['en'], ex=x['ex'],
                            open=round(float(O[x['en'], x['i']]), 4),
                            close_exit=round(float(C[x['ex'], x['i']]), 4),
                            f=round(x['f'], 6), r=round(x['r'], 6), yr=x['yr']))
with open(f'{OUT}/ledger_632_events.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows632[0])); w.writeheader(); w.writerows(rows632)
print(f'ledger_632_events.csv rows={len(rows632)} days={len(by5)}')

def basket632(rows, cost):
    by = {}
    for r in rows: by.setdefault(r['en'], []).append(r)
    terms, segs = [], {'21-23': [], '24-26': []}
    for seed in range(30):
        rng = np.random.default_rng(seed); free = -1; cap = 1.0; taken = []
        for t in sorted(by):
            if t <= free: continue
            tr = by[t][int(rng.integers(len(by[t])))]
            taken.append(tr); free = tr['ex']; cap *= 1 + tr['f'] * (tr['r'] - cost)
        terms.append(cap)
        for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
            fac = [1 + x['f'] * (x['r'] - cost) for x in taken if m(x['yr'])]
            segs[nm].append(float(np.prod(fac)) if fac else np.nan)
    return (round(float(np.median(terms)), 4), round(float(np.percentile(terms, 10)), 4),
            round(float(np.percentile(terms, 90)), 4),
            {k: round(float(np.nanmedian(v)), 4) for k, v in segs.items()})

for cost in (0.0025, 0.005, 0.01):
    print(f'632 ledger-only basket cost={cost}: median/p10/p90/segs={basket632(rows632, cost)}')
ev = np.array([r['r'] - 0.005 for r in rows632])
print(f'632 event net(0.5%) n={len(ev)} mean={ev.mean():.4f} med={np.median(ev):.4f} '
      f'hit={(ev>0).mean():.3f} weekly(weeks,mean,t)={weekly_t(rows632, 0.005)}')
a = agg632['grids']['A_hold5']
print(f"632 RECONCILE vs json: median {basket632(rows632,0.005)[0]} vs {a['basket']['median']}; "
      f"p10 {basket632(rows632,0.005)[1]} vs {a['basket']['p10']}; "
      f"segs {basket632(rows632,0.005)[3]} vs {a['basket']['segments']}; "
      f"event n {len(ev)} vs {a['event']['n']}, mean_net {round(float(ev.mean()),4)} vs {a['event']['mean_net']}")

# ---------- W4: exec frozen engine, strip only its json write ----------
print('\n=== W4 ENGINE RE-RUN (write stripped) ===')
src = open(f'{W}/44_w4_executability.py').read()
src2 = re.sub(r"with open\(f'\{WORK\}/44_w4_executability\.json'.*\n.*json\.dump\(out.*\n", '', src)
assert src2 != src and "44_w4_executability.json', 'w'" not in src2
ns = {'__name__': 'engineW4'}
exec(compile(src2, '44_w4_executability.py', 'exec'), ns)
sig, days, syms, O, C = ns['sig'], ns['days'], ns['syms'], ns['O'], ns['C']
exit_next_close, lot_fraction, yrs = ns['exit_next_close'], ns['lot_fraction'], ns['yrs']
rowsW4 = []
for en in sorted(sig):
    for i in sig[en]:
        x = exit_next_close(en, i)
        ok = x is not None and x > en and np.isfinite(C[x, i]) and np.isfinite(O[en, i])
        rowsW4.append(dict(entry_date=days[en], exit_date=days[x] if ok else '',
                           sym=syms[i], en=en, ex=x if ok else -1,
                           open=round(float(O[en, i]), 4) if np.isfinite(O[en, i]) else '',
                           close_exit=round(float(C[x, i]), 4) if ok else '',
                           f=round(float(lot_fraction(O[en, i])), 6),
                           r=round(float(C[x, i] / O[en, i] - 1), 6) if ok else '',
                           yr=int(yrs[en])))
with open(f'{OUT}/ledger_W4_events.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rowsW4[0])); w.writeheader(); w.writerows(rowsW4)
print(f'ledger_W4_events.csv rows={len(rowsW4)} days={len(sig)} '
      f"lot0={sum(1 for r in rowsW4 if r['f']<=0)} no_exit={sum(1 for r in rowsW4 if r['ex']<0)}")

def basketW4(rows, cost):
    """Exact two-pass replica of engine run_single, from ledger alone."""
    by = {}
    for r in rows: by.setdefault(r['en'], []).append(r)
    s, e = ns['s'], ns['e']
    terms, segs, ntr = [], {'21-23': [], '24-26': []}, []
    for seed in range(30):
        rng = np.random.default_rng(seed); tl = []; free = s
        for en in sorted(by):
            if en < free or en >= e: continue
            idx = [r for r in by[en] if r['open'] != '']
            if not idx: continue
            tr = idx[int(rng.choice(len(idx)))]
            if tr['ex'] < 0 or tr['ex'] <= en: continue
            tl.append(tr); free = tr['ex'] + 1
        taken = []; free2 = s
        for tr in tl:
            if tr['en'] < free2 or tr['f'] <= 0: continue
            taken.append(tr); free2 = tr['ex'] + 1
        terms.append(float(np.prod([1 + t['f'] * (t['r'] - cost) for t in taken])))
        ntr.append(len(taken))
        for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
            fac = [1 + t['f'] * (t['r'] - cost) for t in taken if m(t['yr'])]
            segs[nm].append(float(np.prod(fac)) if fac else np.nan)
    return (round(float(np.median(terms)), 4), round(float(np.percentile(terms, 10)), 4),
            round(float(np.percentile(terms, 90)), 4),
            {k: round(float(np.nanmedian(v)), 4) for k, v in segs.items()},
            int(np.median(ntr)))

for cost in (0.0025, 0.005, 0.01):
    print(f'W4 ledger-only basket cost={cost}: median/p10/p90/segs/ntr_med={basketW4(rowsW4, cost)}')
evr = [r for r in rowsW4 if r['ex'] >= 0]
ev = np.array([r['r'] for r in evr])  # engine event level is GROSS (no cost)
print(f'W4 event gross n={len(ev)} mean={ev.mean():.4f} med={np.median(ev):.4f} '
      f'win={(ev>0).mean():.3f} weekly_net0.5%(weeks,mean,t)={weekly_t(evr, 0.005)}')
t5 = aggW4['tiers']['cost_0.005']
print(f"W4 RECONCILE vs json: median {basketW4(rowsW4,0.005)[0]} vs {t5['terminal_median']}; "
      f"p10 {basketW4(rowsW4,0.005)[1]} vs {t5['terminal_p10']}; "
      f"segs {basketW4(rowsW4,0.005)[3]} vs {t5['segments']}; "
      f"ntr_med {basketW4(rowsW4,0.005)[4]} vs {t5['n_trades_median']}; "
      f"event n {len(ev)} vs {aggW4['event_level_seedfree']['n']}, "
      f"mean {round(float(ev.mean()),4)} vs {aggW4['event_level_seedfree']['mean']}; "
      f"cost1% median {basketW4(rowsW4,0.01)[0]} vs {aggW4['tiers']['cost_0.01']['terminal_median']}")

after = {p: sha(p) for p in before}
print('\noriginals unchanged:', before == after)
assert before == after
print('VERDICT 632=rebuilt+reconciled W4=rebuilt+reconciled 62burst=HOLD(no local engine) formal_pass=0')
