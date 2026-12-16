#!/usr/bin/env python3
"""5058 four-strategy portfolio 2026 double-negative month composition (cont. 5053).

5053 body reused verbatim for reconcile/monthly series; appended 5058
section: per-month double-negative frequency across seeds, 62/W4
contribution in those months, and 548/632 inactivity reason per
seed-month (active-pos / active-neg=co-fall / buyable-but-slot-blocked /
entry-filtered / lowcold-filtered / no-signal; 632: active / slot-blocked /
no-event, upstream filtering unobserved in ledger). Hypothetical returns
of slot-blocked buyable events are descriptive only (slot occupied, not
executable). Audit only, formal_pass=0.

--- 5053 original docstring follows ---
5053 four-strategy portfolio 2026 negative-month overlap audit (cont. 5048).

5048 monthly series/definitions reused verbatim (ISO-week Thursday month,
monthly weekly-sum, per-seed then median; medians not additive). Added:
62/W4 monthly sign quadrants, double-negative month contribution,
548/632 active-month hedge coverage of portfolio-negative and
double-negative months, ex-hedge flip count; 2021-25 control and
0.25/1% cost sensitivity with identical definitions. Audit only.

Reuses 5037 verbatim: 548 frozen-engine re-run (SHA gates, local panel
18w-work, main board incl. delisted, point-in-time isST fail-closed),
PAT read-only ledgers for 62 seed0 / 548 / 632 / W4, single-slot taken
trades per seed s=0..29 for 548/632/W4 (62 seed0 fixed, sum/8), entry
ISO-week attribution, weekly ret = prod(1+f*(r-cost))-1 over taken
trades that week (62: sum((gross_r-cost)/8)), portfolio = mean of four.

First assert-reconcile 5037: FULL-fix terminal median @0.5% = 2.5404 and
2026 segment terminal median = 1.0292 (weekly_t median 0.26). Then
decompose 2026 (ISO-year weeks) and 2021-25 control segment per
strategy: weekly-return sum, active weeks (>=1 taken/closed entry that
week), active-week mean = sum/active, standalone segment terminal
(prod(1+weekly), 30-seed median; 62 seed0 single), contribution to
portfolio weekly sum = strategy sum/4 (identity checked per seed).
Zero-fill diagnostic: replace one strategy weekly series with 0, keep /4.
Costs: 0.5% main decomposition; 0.25/1% 2026 terminals. Audit only,
formal_pass=0, no new candidate, states unchanged.
"""
import bisect, csv, datetime as dt, hashlib, io, json, os, subprocess
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

WORK = '/home/hatch/workspace/18w-work'; DATA = WORK + '/data'
CAP = 10000.0
OUTDIR = os.path.dirname(os.path.abspath(__file__))
HELPER = '/home/hatch/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py'
SRC = {
    '62s0': 'research/helper/5017_62_ledger_export/ledger_62_seed0.csv',
    '548': 'research/helper/4948_ledger_export_62_548/ledger_548.csv',
    '632': 'research/helper/5012_ledger_rebuild_audit/ledger_632_events.csv',
    'W4': 'research/helper/5012_ledger_rebuild_audit/ledger_W4_events.csv',
}

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

# ---- frozen engine panel + signal (verbatim from 548_qturn_lowcold.py) ----
assert sha(f'{DATA}/cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605', 'cache SHA STOP'
assert sha(f'{WORK}/bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf', 'bs SHA STOP'
print('SHA GATE PASSED (cache_full5_v2 + bs_aligned_v2, same as frozen engine)', flush=True)
d = np.load(f'{DATA}/cache_full5_v2.npz', allow_pickle=False)
O, C, V = d['O'].astype(float), d['C'].astype(float), d['V'].astype(float)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
b = np.load(f'{WORK}/bs_aligned_v2.npz', allow_pickle=False); isST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
print(f'panel T={T} N={N} days {days[0]}..{days[-1]} (main board incl delisted, point-in-time isST fail-closed in engine)')
code_idx = {}
for i, s in enumerate(syms):
    code_idx.setdefault(s[-6:], i)
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days]); jdx = np.arange(N)
s = days.index('2021-01-04'); e = days.index('2026-11-30')

fin = pd.read_csv(f'{DATA}/fin_bs.csv.gz', dtype={'code': str})
fin = fin.dropna(subset=['epsTTM', 'pubDate', 'statDate'])
fin['statDate'] = pd.to_datetime(fin.statDate); fin['pubDate'] = pd.to_datetime(fin.pubDate)
fin = fin.sort_values(['code', 'statDate', 'pubDate']).drop_duplicates(subset=['code', 'statDate'], keep='first')
fin['eps_prev'] = fin.groupby('code').epsTTM.shift(1)
m = fin[(fin.statDate.dt.month.isin([3, 6, 9])) & (fin.epsTTM > 0) & (fin.eps_prev < 0)]
m = m.sort_values('pubDate').drop_duplicates(subset=['code', 'statDate'], keep='first')
m['code6'] = m.code.str[-6:]; m['pub'] = m.pubDate.dt.strftime('%Y-%m-%d')
allr = m[['code6', 'pub']].rename(columns={'code6': 'code', 'pub': 'signal_date'}).sort_values(['code', 'signal_date'])
n_raw = len(allr)
keep = []; last = {}; pub_of = {}
for c, sd in zip(allr.code, allr.signal_date):
    dd = dt.date.fromisoformat(sd)
    if c not in last or (dd - last[c]).days > 180:
        keep.append((c, sd)); last[c] = dd
inc = np.zeros((T, N), bool)
for code, sd in keep:
    bi = bisect.bisect_right(days, sd)
    if bi >= T or code not in code_idx:
        continue
    inc[bi, code_idx[code]] = True
    pub_of[(bi, code_idx[code])] = sd
sig = inc.copy(); n_mapped = int(inc.sum())
sig[:s] = False; sig[e + 1:] = False
pos60 = np.full((T, N), np.nan)
for j0 in range(0, N, 512):
    w = sliding_window_view(C[:, j0:j0 + 512], 60, axis=0)
    mn = np.nanmin(w, axis=2); mx = np.nanmax(w, axis=2)
    pos60[59:, j0:j0 + 512] = np.where(mx > mn, (C[59:, j0:j0 + 512] - mn) / np.where(mx > mn, mx - mn, np.nan), np.nan)
lowcold = np.zeros((T, N), bool)
lowcold[61:] = (pos60[60:-1] <= 0.40) & (Cf[60:-1] / Cf[40:-21] - 1 <= 0)
n_before = int(sig.sum()); sig = sig & lowcold
funnel = dict(qturn_raw=n_raw, dedup=len(keep), mapped=n_mapped,
              signal_before_lowcold=n_before, signal=int(sig.sum()),
              signal_days=int((sig.sum(1) > 0).sum()))
print('FUNNEL', funnel, 'vs json qturn_raw=837 dedup=835 mapped=827 before=637 signal=183 days=75', flush=True)
sig_days = [t for t in range(s, e + 1) if sig[t].any()]

_sell = np.isfinite(C) & (R > -0.095)
_next = np.full((T, N), T - 1, dtype=np.int32); _nxt = np.full(N, T - 1, dtype=np.int32)
for _t in range(T - 1, -1, -1):
    _nxt = np.where(_sell[_t], _t, _nxt); _next[_t] = _nxt

def defer(ex):
    ex = np.minimum(_next[np.minimum(ex, T - 1), jdx], np.minimum(ex + 60, T - 1))
    return ex, (ex < T) & np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)

def build(hold=5):
    by = {}; sk = dict(no_open=0, st_en=0, sealed=0, lot0=0, exit_void=0, lowprice=0)
    for t in sig_days:
        en = t; ex_tgt = en + hold - 1
        if ex_tgt >= T:
            continue
        sel = np.where(sig[t])[0]
        ex_all, ok = defer(np.full(N, ex_tgt, dtype=np.int32)); lst = []
        for i in sel:
            o = O[en, i]
            if not np.isfinite(o) or o <= 0:
                sk['no_open'] += 1; continue
            if isST[en, i]:
                sk['st_en'] += 1; continue
            if Cf[t - 1, i] < 3:
                sk['lowprice'] += 1; continue
            if o >= 1.095 * Cf[t - 1, i]:
                sk['sealed'] += 1; continue
            sh = int(CAP // (o * 100)) * 100
            if sh <= 0:
                sk['lot0'] += 1; continue
            if not ok[i]:
                sk['exit_void'] += 1; continue
            lst.append(dict(en=int(en), ex=int(ex_all[i]), i=int(i), sym=syms[i],
                            f=float(sh * o / CAP), r=float(C[ex_all[i], i] / o - 1),
                            yr=int(yrs[t]), date=days[t],
                            entry_price=float(o), exit_price=float(C[ex_all[i], i]),
                            exit_date=days[int(ex_all[i])],
                            signal_date=pub_of.get((en, int(i)), '')))
        if lst:
            by[t] = lst
    print(f'build hold{hold} buyable={sum(len(v) for v in by.values())} days={len(by)} skips={sk} '
          f'vs json buyable=153 skips st_en=12 sealed=1 lowprice=17 others=0', flush=True)
    return by, sk

by5, sk5 = build(5)
ev548 = [x for t in sorted(by5) for x in by5[t]]
defer_d = np.array([x['ex'] - (x['en'] + 4) for x in ev548])
print(f'548 exported events={len(ev548)} entry_days={len(by5)} entry {ev548[0]["date"]}..{ev548[-1]["date"]} '
      f'exit_defer_days: 0:{int((defer_d==0).sum())} >0:{int((defer_d>0).sum())} max={int(defer_d.max())}; '
      f'hold ex-en min={min(x["ex"]-x["en"] for x in ev548)} median={int(np.median([x["ex"]-x["en"] for x in ev548]))}')
fs = np.array([x['f'] for x in ev548])
print(f'548 f mean={fs.mean():.4f} median={np.median(fs):.4f} min={fs.min():.4f} max={fs.max():.4f} (5032 from entry_price: 0.9486/0.9621/0.6770/1.0000)')

def basket548(seed, cost=0.005):
    rng = np.random.default_rng(seed); taken = []; free = -1; cap = 1.0
    for t in sorted(by5):
        if t <= free:
            continue
        lst = by5[t]; tr = lst[int(rng.integers(len(lst)))]
        taken.append(tr); free = tr['ex']; cap *= 1 + tr['f'] * (tr['r'] - cost)
    return cap, taken

runs = [basket548(sd) for sd in range(30)]
terms = np.array([c for c, _ in runs])
def seg_med(lo, hi):
    vals = [float(np.prod([1 + x['f'] * (x['r'] - 0.005) for x in tk if lo <= x['yr'] <= hi])) for _, tk in runs]
    return float(np.median(vals))
rs = np.array([x['r'] - 0.005 for x in ev548])

# ---- other ledgers via PAT (read-only, as 5032) ----
def fetch(path):
    out = subprocess.run(['python3', HELPER, 'get-file', 'angle1597', 'ashare-data', path],
                         capture_output=True, text=True)
    dd = json.loads(out.stdout)
    assert dd.get('status') == 200, (path, dd.get('status'))
    return list(csv.DictReader(io.StringIO(dd['content'])))

rows = {n: fetch(p) for n, p in SRC.items()}
for n in SRC:
    print(f'ledger {n}: rows={len(rows[n])} src=PAT {SRC[n]}')


# ---- portfolio: complete fix vs 5032 partial vs 5028 ----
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
    loc = f' peak={keys[peak-1] if peak>0 else "start"} trough={keys[i-1]}' if keys is not None and i > 0 else ''
    return float(p[-1]), float(dd[i]), loc

ev62 = [(r['entry_date'], float(r['gross_r'])) for r in rows['62s0'] if r['status'] == 'closed']

def parse_events(name):
    return [dict(entry_date=r['entry_date'], exit_date=r['exit_date'], en=int(r['en']),
                 ex=int(r['ex']), f=float(r['f']), r=float(r['r']), yr=int(r['yr'])) for r in rows[name]]

ev632, evW4 = parse_events('632'), parse_events('W4')

def taken_632(seed):
    by = {}
    for r in ev632:
        by.setdefault(r['en'], []).append(r)
    rng = np.random.default_rng(seed); free = -1; taken = []
    for t in sorted(by):
        if t <= free:
            continue
        tr = by[t][int(rng.integers(len(by[t])))]
        taken.append(tr); free = tr['ex']
    return taken

def taken_W4(seed):
    by = {}
    for r in evW4:
        by.setdefault(r['en'], []).append(r)
    rng = np.random.default_rng(seed); tl = []; free = -10**9
    for en in sorted(by):
        if en < free:
            continue
        tr = by[en][int(rng.choice(len(by[en])))]
        if tr['ex'] < 0 or tr['ex'] <= en:
            continue
        tl.append(tr); free = tr['ex'] + 1
    taken = []; free2 = -10**9
    for tr in tl:
        if tr['en'] < free2 or tr['f'] <= 0:
            continue
        taken.append(tr); free2 = tr['ex'] + 1
    return taken

TAKEN = {'548': [basket548(s)[1] for s in range(30)],
         '632': [taken_632(s) for s in range(30)],
         'W4': [taken_W4(s) for s in range(30)]}
# normalize 548 taken entry_date key
for tk in TAKEN['548']:
    for x in tk:
        x['entry_date'] = x['date']

def weekly_fixed(taken, cost):
    wk = {}
    for tr in taken:
        k = wk_of(tr['entry_date'])
        wk[k] = wk.get(k, 1.0) * (1 + tr['f'] * (tr['r'] - cost))
    return {k: v - 1 for k, v in wk.items()}

def weekly_mean(ev, cost):
    wk = {}
    for d0, g in ev:
        wk.setdefault(wk_of(d0), []).append(g - cost)
    return {k: float(np.mean(v)) for k, v in wk.items()}

# ---- 5043 decomposition ----
STRATS = ('62', '548', '632', 'W4')

def series_all(cost):
    """Return union weeks, per-strategy weekly series list over seeds
    (62: [seed0 series] only), active-week sets per seed, trade counts."""
    w62 = {}
    for d0, g in ev62:
        w62[wk_of(d0)] = w62.get(wk_of(d0), 0.0) + (g - cost) / 8.0
    # union as in 5037: from weekly-mean event weeks (same week set as taken)
    w548m = weekly_mean([(x['date'], x['r']) for x in ev548], cost)
    w632m = weekly_mean([(x['entry_date'], x['r']) for x in ev632], cost)
    wW4m = weekly_mean([(x['entry_date'], x['r']) for x in evW4], cost)
    union = sorted(set(w62) | set(w548m) | set(w632m) | set(wW4m))
    def ser(w):
        return np.array([w.get(k, 0.0) for k in union])
    series = {'62': [ser(w62)]}
    active = {'62': [set(wk_of(d0) for d0, _ in ev62)]}
    ntrades = {'62': [len(ev62)]}
    for name in ('548', '632', 'W4'):
        series[name] = [ser(weekly_fixed(TAKEN[name][s], cost)) for s in range(30)]
        active[name] = [set(wk_of(tr['entry_date']) for tr in TAKEN[name][s]) for s in range(30)]
        ntrades[name] = [len(TAKEN[name][s]) for s in range(30)]
    return union, series, active, ntrades

def port_series(series, s):
    return (series['62'][0] + series['548'][s] + series['632'][s] + series['W4'][s]) / 4

def seg_idx(union, years):
    return np.array([i for i, k in enumerate(union) if k[0] in years])

def med(x):
    return float(np.median(np.asarray(x, float)))

# reconcile 5037 first (@0.5%)
union, series, active, ntrades = series_all(0.005)
ports = [port_series(series, s) for s in range(30)]
term_med = med([path_stats(p, union)[0] for p in ports])
dd_med = med([path_stats(p, union)[1] for p in ports])
t_med = med([tstat(p) for p in ports])
i26 = seg_idx(union, {2026})
term26_med = med([path_stats(p[i26])[0] for p in ports])
t26_med = med([tstat(p[i26]) for p in ports])
print(f'\nRECONCILE 5037 FULL-fix @0.5%: union_weeks={len(union)} terminal median={term_med:.4f} (5037 2.5404) '
      f'maxDD median={dd_med*100:.2f}% (5037 -10.85%) weekly_t median={t_med:.2f} (5037 3.60)')
print(f'RECONCILE 5037 2026 segment @0.5%: weeks={len(i26)} terminal median={term26_med:.4f} (5037 1.0292) '
      f'weekly_t median={t26_med:.2f} (5037 0.26)')
assert round(term_med, 4) == 2.5404 and round(term26_med, 4) == 1.0292 and round(t26_med, 2) == 0.26, 'RECONCILE STOP'
print('RECONCILE ASSERT PASSED')

def decompose(cost, years, label, union, series, active, ntrades):
    idx = seg_idx(union, years)
    ks = [union[i] for i in idx]
    ports = [port_series(series, s) for s in range(30)]
    p_sum = [float(p[idx].sum()) for p in ports]
    p_term = [path_stats(p[idx])[0] for p in ports]
    p_t = [tstat(p[idx]) for p in ports]
    p_dd = [path_stats(p[idx])[1] for p in ports]
    print(f'\n== {label} cost {cost*100:.2f}% == weeks={len(idx)} ({ks[0]}..{ks[-1]})')
    print(f'  PORTFOLIO: weekly_sum median={med(p_sum):+.4f} terminal median={med(p_term):.4f} '
          f'p10={np.percentile(p_term,10):.4f} p90={np.percentile(p_term,90):.4f} '
          f'weekly_t median={med(p_t):.2f} maxDD(seg) median={med(p_dd)*100:.2f}% '
          f'weekly_mean median={med(p_sum)/len(idx)*100:+.3f}%/wk')
    rows = {}
    for name in STRATS:
        ss = series[name]
        sums = [float(x[idx].sum()) for x in ss]
        terms = [path_stats(x[idx])[0] for x in ss]
        act = [len([k for k in active[name][j] if k[0] in years]) for j in range(len(ss))]
        ntr = []
        if name == '62':
            ntr = [sum(1 for d0, _ in ev62 if wk_of(d0)[0] in years)]
        else:
            ntr = [sum(1 for tr in TAKEN[name][j] if wk_of(tr['entry_date'])[0] in years)
                   for j in range(len(ss))]
        amean = [sums[j] / act[j] if act[j] else float('nan') for j in range(len(ss))]
        contrib = [v / 4 for v in sums]
        # zero-fill diagnostic: this strategy -> 0, keep /4
        zf = []
        for s in range(30):
            parts = []
            for nm in STRATS:
                if nm == name:
                    parts.append(np.zeros(len(union)))
                elif nm == '62':
                    parts.append(series['62'][0])
                else:
                    parts.append(series[nm][s])
            zf.append(path_stats((sum(parts) / 4)[idx])[0])
        rows[name] = dict(sums=sums, terms=terms, act=act, ntr=ntr, amean=amean,
                          contrib=contrib, zf=zf)
        seed_note = 'seed0 single' if name == '62' else '30-seed median'
        print(f'  {name} ({seed_note}): trades median={med(ntr):.0f} (min={min(ntr)} max={max(ntr)}) '
              f'active_weeks median={med(act):.0f} (min={min(act)} max={max(act)}) '
              f'weekly_sum median={med(sums):+.4f} contrib(sum/4) median={med(contrib):+.4f} '
              f'active_week_mean median={med(amean)*100:+.3f}% '
              f'standalone_terminal median={med(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} '
              f'zero-fill_port_terminal median={med(zf):.4f}')
    # identity: per seed, sum of contributions == portfolio weekly sum
    max_id = 0.0
    for s in range(30):
        c = sum((rows[nm]['sums'][0] if nm == '62' else rows[nm]['sums'][s]) / 4 for nm in STRATS)
        max_id = max(max_id, abs(c - p_sum[s]))
    print(f'  identity check: max|sum(contrib)-portfolio weekly_sum| over 30 seeds = {max_id:.2e}')
    assert max_id < 1e-12
    return rows

rows26 = decompose(0.005, {2026}, '2026 segment', union, series, active, ntrades)
rowsCtrl = decompose(0.005, set(range(2021, 2026)), '2021-25 control segment', union, series, active, ntrades)

# per-year standalone terminals @0.5% for context (median; 62 seed0)
print('\n== per-year standalone terminal @0.5% (30-seed median; 62 seed0) ==')
for y in range(2021, 2027):
    idx = seg_idx(union, {y})
    if len(idx) == 0:
        continue
    cells = []
    for name in STRATS:
        cells.append(f'{name}={med([path_stats(x[idx])[0] for x in series[name]]):.4f}')
    cells.append(f'PORT={med([path_stats(p[idx])[0] for p in ports]):.4f}')
    print(f'  {y} weeks={len(idx)}: ' + ' '.join(cells))

# cost sensitivity: 2026 terminals only
for cost in (0.0025, 0.01):
    u2, s2, a2, n2 = series_all(cost)
    assert u2 == union
    decompose(cost, {2026}, '2026 segment', u2, s2, a2, n2)


# ---- 5048 monthly decomposition 2026 @0.5% ----
# Month of an ISO week = month of its Thursday (majority-of-week rule);
# weekly series unchanged from 5043, so monthly sums reconcile to 2026 totals.
def wk_month(k):
    thu = dt.date.fromisocalendar(k[0], k[1], 4)
    return (thu.year, thu.month)

months26 = sorted(set(wk_month(union[i]) for i in i26))
print(f'\n== 5048 monthly 2026 @0.50% == months={months26} (ISO-week Thursday month; no Dec union weeks)')
# reconciliation: monthly sums (per seed) == 2026 segment sums
for name in STRATS:
    for j, x in enumerate(series[name]):
        tot = sum(float(x[[i for i in i26 if wk_month(union[i]) == mm]].sum()) for mm in months26)
        assert abs(tot - float(x[i26].sum())) < 1e-12, (name, j)
print('monthly reconciliation assert passed: sum of monthly weekly-sums == 2026 weekly-sum per seed/strategy')

def month_stats(name):
    """per-month median weekly sum / active weeks / trades, plus concentration."""
    out = {}
    for mm in months26:
        idx = np.array([i for i in i26 if wk_month(union[i]) == mm])
        sums = [float(x[idx].sum()) for x in series[name]]
        act = [len([k for k in active[name][j] if k[0] == 2026 and wk_month(k) == mm])
               for j in range(len(series[name]))]
        if name == '62':
            ntr = [sum(1 for d0, _ in ev62 if wk_of(d0)[0] == 2026 and wk_month(wk_of(d0)) == mm)]
        else:
            ntr = [sum(1 for tr in TAKEN[name][j]
                       if wk_of(tr['entry_date'])[0] == 2026 and wk_month(wk_of(tr['entry_date'])) == mm)
                   for j in range(len(series[name]))]
        amean = [sums[j] / act[j] if act[j] else float('nan') for j in range(len(sums))]
        out[mm] = dict(weeks=len(idx), sum_med=med(sums), act_med=med(act),
                       ntr_med=med(ntr), amean_med=med([a for a in amean if np.isfinite(a)]) if any(np.isfinite(amean)) else float('nan'),
                       sums=sums)
    return out

mstats = {name: month_stats(name) for name in STRATS}
port_m = {}
for mm in months26:
    idx = np.array([i for i in i26 if wk_month(union[i]) == mm])
    ps = [float(p[idx].sum()) for p in ports]
    pt = [path_stats(p[idx])[0] for p in ports]
    port_m[mm] = dict(weeks=len(idx), sum_med=med(ps), term_med=med(pt))

print('month weeks | PORT sum_med term_med | ' + ' | '.join(f'{n} sum_med act_wk trades act_mean' for n in STRATS))
for mm in months26:
    cells = [f'{mm[0]}-{mm[1]:02d} wk={port_m[mm]["weeks"]} PORT sum={port_m[mm]["sum_med"]:+.4f} term={port_m[mm]["term_med"]:.4f}']
    for name in STRATS:
        d = mstats[name][mm]
        am = f'{d["amean_med"]*100:+.3f}%' if np.isfinite(d['amean_med']) else 'n/a'
        cells.append(f'{name} sum={d["sum_med"]:+.4f} act={d["act_med"]:.0f} n={d["ntr_med"]:.0f} amean={am}')
    print(' | '.join(cells))

# ---- 5053 negative-month overlap audit (cont. 5048) ----
# All overlap statistics computed per seed first (62 seed0 fixed paired with
# seed s of 548/632/W4, s=0..29), then median across seeds. Medians are not
# additive: month lists from the median series are descriptive only.
# Sign: strict >0 positive, <0 negative, ==0 zero (zero-involved months
# counted separately, never forced into a quadrant).

def monthly_vecs(ser, uni, idx, months):
    """name -> list of monthly-sum vectors (62: [seed0], others 30 seeds);
    plus portfolio vectors (mean of four legs, per seed)."""
    pos = {mm: np.array([i for i in idx if wk_month(uni[i]) == mm]) for mm in months}
    vecs = {}
    for name in STRATS:
        vecs[name] = [np.array([float(x[pos[mm]].sum()) for mm in months]) for x in ser[name]]
    vecs['PORT'] = [(vecs['62'][0] + vecs['548'][s] + vecs['632'][s] + vecs['W4'][s]) / 4
                    for s in range(30)]
    return vecs

def active_vecs(act, months, years):
    out = {}
    for name in ('548', '632'):
        out[name] = [np.array([any(k[0] in years and wk_month(k) == mm for k in act[name][j])
                               for mm in months]) for j in range(30)]
    return out

def overlap_one(v62, vW4, v548, v632, vP, a548, a632):
    pp = int(((v62 > 0) & (vW4 > 0)).sum()); pn = int(((v62 > 0) & (vW4 < 0)).sum())
    np_ = int(((v62 < 0) & (vW4 > 0)).sum()); nn = int(((v62 < 0) & (vW4 < 0)).sum())
    zero_any = int(((v62 == 0) | (vW4 == 0)).sum())
    dn = (v62 < 0) & (vW4 < 0)
    only62 = (v62 < 0) & (vW4 > 0); onlyW4 = (v62 > 0) & (vW4 < 0)
    both = v62 + vW4; hedge = v548 + v632
    neg_both_total = float(both[both < 0].sum())
    pneg = vP < 0
    either_act = a548 | a632
    ex_hedge = both / 4  # portfolio monthly sum without 548/632 legs
    corr = float(np.corrcoef(v62, vW4)[0, 1]) if v62.std() > 0 and vW4.std() > 0 else float('nan')
    def ratio(num, den):
        return float(num / den) if den not in (0, 0.0) and np.isfinite(den) else float('nan')
    return dict(
        pp=pp, pn=pn, np=np_, nn=nn, zero_any=zero_any,
        agree=pp + nn, corr=corr,
        dn_months=nn, dn_sum62=float(v62[dn].sum()), dn_sumW4=float(vW4[dn].sum()),
        dn_both=float(both[dn].sum()), dn_port=float(vP[dn].sum()),
        dn_portneg=int((dn & pneg).sum()),
        dn_share_of_neg_both=ratio(float(both[dn].sum()), neg_both_total),
        only62_months=int(only62.sum()), only62_sum62=float(v62[only62].sum()),
        onlyW4_months=int(onlyW4.sum()), onlyW4_sumW4=float(vW4[onlyW4].sum()),
        single_neg_months=int(only62.sum() + onlyW4.sum()),
        portneg_months=int(pneg.sum()), portneg_sum=float(vP[pneg].sum()),
        portneg_dn=int((pneg & dn).sum()), portneg_only62=int((pneg & only62).sum()),
        portneg_onlyW4=int((pneg & onlyW4).sum()),
        portneg_neither=int((pneg & ~dn & ~only62 & ~onlyW4).sum()),
        portneg_contrib62=float(v62[pneg].sum() / 4), portneg_contribW4=float(vW4[pneg].sum() / 4),
        portneg_contrib548=float(v548[pneg].sum() / 4), portneg_contrib632=float(v632[pneg].sum() / 4),
        act548=int(a548.sum()), act632=int(a632.sum()),
        act_either=int(either_act.sum()), act_both=int((a548 & a632).sum()),
        act548_pos=int((a548 & (v548 > 0)).sum()), act548_neg=int((a548 & (v548 < 0)).sum()),
        act632_pos=int((a632 & (v632 > 0)).sum()), act632_neg=int((a632 & (v632 < 0)).sum()),
        hedge_sum_active=float(hedge[either_act].sum()),
        portneg_either_act=int((pneg & either_act).sum()),
        portneg_hedge_pos=int((pneg & either_act & (hedge > 0)).sum()),
        portneg_hedge_sum=float(hedge[pneg].sum()),
        portneg_offset_ratio=ratio(float(hedge[pneg].sum()), abs(float(both[pneg].sum()))),
        dn_either_act=int((dn & either_act).sum()),
        dn_hedge_pos=int((dn & either_act & (hedge > 0)).sum()),
        dn_hedge_sum=float(hedge[dn].sum()),
        dn_offset_ratio=ratio(float(hedge[dn].sum()), abs(float(both[dn].sum()))),
        exhedge_neg_months=int((ex_hedge < 0).sum()),
        flip_neg_to_nonneg=int(((ex_hedge < 0) & ~pneg).sum()),
        flip_nonneg_to_neg=int(((ex_hedge >= 0) & pneg).sum()),
    )

def overlap_audit(label, vecs, avecs, months):
    stats = [overlap_one(vecs['62'][0], vecs['W4'][s], vecs['548'][s], vecs['632'][s],
                         vecs['PORT'][s], avecs['548'][s], avecs['632'][s]) for s in range(30)]
    agg = {k: med([st[k] for st in stats]) for k in stats[0]}
    n = len(months)
    print(f'\n-- {label} (per-seed then median, 62 seed0; months={n}) --')
    print(f'QUAD 62xW4: ++={agg["pp"]:.0f} +-(62+/W4-)={agg["pn"]:.0f} -+(62-/W4+)={agg["np"]:.0f} '
          f'--={agg["nn"]:.0f} zero_any={agg["zero_any"]:.0f} sign_agree={agg["agree"]:.0f}/{n} '
          f'monthly_corr_62_W4_med={agg["corr"]:+.3f}')
    print(f'DOUBLE-NEG: months_med={agg["dn_months"]:.0f}/{n} sum62_med={agg["dn_sum62"]:+.4f} '
          f'sumW4_med={agg["dn_sumW4"]:+.4f} both_med={agg["dn_both"]:+.4f} '
          f'contrib_to_port(both/4)_med={agg["dn_both"]/4:+.4f} port_sum_in_dn_med={agg["dn_port"]:+.4f} '
          f'dn_months_portneg_med={agg["dn_portneg"]:.0f} '
          f'dn_share_of_all_neg(62+W4)_med={agg["dn_share_of_neg_both"]*100:.1f}%')
    print(f'SINGLE-NEG (alternating): months_med={agg["single_neg_months"]:.0f}/{n} '
          f'62only_months_med={agg["only62_months"]:.0f} 62only_sum62_med={agg["only62_sum62"]:+.4f} '
          f'W4only_months_med={agg["onlyW4_months"]:.0f} W4only_sumW4_med={agg["onlyW4_sumW4"]:+.4f}')
    print(f'PORT-NEG: months_med={agg["portneg_months"]:.0f}/{n} port_sum_med={agg["portneg_sum"]:+.4f} '
          f'by_quad dn={agg["portneg_dn"]:.0f} 62only={agg["portneg_only62"]:.0f} '
          f'W4only={agg["portneg_onlyW4"]:.0f} neither={agg["portneg_neither"]:.0f} | '
          f'contrib_in_portneg_med 62={agg["portneg_contrib62"]:+.4f} W4={agg["portneg_contribW4"]:+.4f} '
          f'548={agg["portneg_contrib548"]:+.4f} 632={agg["portneg_contrib632"]:+.4f}')
    print(f'HEDGE 548/632 active: 548_months_med={agg["act548"]:.0f} (pos={agg["act548_pos"]:.0f} neg={agg["act548_neg"]:.0f}) '
          f'632_months_med={agg["act632"]:.0f} (pos={agg["act632_pos"]:.0f} neg={agg["act632_neg"]:.0f}) '
          f'either_med={agg["act_either"]:.0f}/{n} both_med={agg["act_both"]:.0f} '
          f'hedge_sum_in_active_med={agg["hedge_sum_active"]:+.4f}')
    print(f'HEDGE coverage of PORT-NEG: either_active_med={agg["portneg_either_act"]:.0f}/{agg["portneg_months"]:.0f} '
          f'active_and_hedge_pos_med={agg["portneg_hedge_pos"]:.0f} hedge_sum_med={agg["portneg_hedge_sum"]:+.4f} '
          f'offset_ratio(hedge/|62+W4|)_med={agg["portneg_offset_ratio"]*100:.1f}%')
    print(f'HEDGE coverage of DOUBLE-NEG: either_active_med={agg["dn_either_act"]:.0f}/{agg["dn_months"]:.0f} '
          f'active_and_hedge_pos_med={agg["dn_hedge_pos"]:.0f} hedge_sum_med={agg["dn_hedge_sum"]:+.4f} '
          f'offset_ratio_med={agg["dn_offset_ratio"]*100:.1f}%')
    print(f'FLIP vs ex-hedge (62+W4)/4: exhedge_neg_months_med={agg["exhedge_neg_months"]:.0f}/{n} '
          f'portneg_with_hedge_med={agg["portneg_months"]:.0f} '
          f'flip_neg_to_nonneg_med={agg["flip_neg_to_nonneg"]:.0f} '
          f'flip_nonneg_to_neg_med={agg["flip_nonneg_to_neg"]:.0f}')
    return agg, stats

# 2026 @0.5% main
vecs26 = monthly_vecs(series, union, i26, months26)
avecs26 = active_vecs(active, months26, {2026})
agg26, _ = overlap_audit('5053 overlap 2026 @0.50%', vecs26, avecs26, months26)

# descriptive month lists from median series (not additive; labels only)
med_vec = {name: np.array([mstats[name][mm]['sum_med'] for mm in months26]) for name in STRATS}
med_port = np.array([port_m[mm]['sum_med'] for mm in months26])
def quad_label(a, b):
    if a < 0 and b < 0: return '--'
    if a > 0 and b > 0: return '++'
    if a < 0 and b > 0: return '-+'
    if a > 0 and b < 0: return '+-'
    return 'zero'
print('\n-- median-series month labels 2026 @0.50% (descriptive; medians not additive) --')
for j, mm in enumerate(months26):
    print(f'{mm[0]}-{mm[1]:02d} quad62xW4={quad_label(med_vec["62"][j], med_vec["W4"][j])} '
          f'62={med_vec["62"][j]:+.4f} W4={med_vec["W4"][j]:+.4f} '
          f'548={med_vec["548"][j]:+.4f} 632={med_vec["632"][j]:+.4f} PORT={med_port[j]:+.4f} '
          f'portneg={int(med_port[j] < 0)}')
dn_list = [f'{mm[0]}-{mm[1]:02d}' for j, mm in enumerate(months26)
           if med_vec['62'][j] < 0 and med_vec['W4'][j] < 0]
pn_list = [f'{mm[0]}-{mm[1]:02d}({quad_label(med_vec["62"][j], med_vec["W4"][j])})'
           for j, mm in enumerate(months26) if med_port[j] < 0]
print(f'median-series double-neg months: {dn_list}')
print(f'median-series port-neg months: {pn_list}')

# control 2021-25 @0.5% (same definitions, 60 months)
iCtrl = seg_idx(union, set(range(2021, 2026)))
ctrl_months = sorted(set(wk_month(union[i]) for i in iCtrl))
vecsCtrl = monthly_vecs(series, union, iCtrl, ctrl_months)
avecsCtrl = active_vecs(active, ctrl_months, set(range(2021, 2026)))
aggCtrl, _ = overlap_audit('5053 overlap control 2021-25 @0.50%', vecsCtrl, avecsCtrl, ctrl_months)

# cost sensitivity 2026: quadrant / double-neg / port-neg counts only
for cost in (0.0025, 0.01):
    u2, s2, a2, n2 = series_all(cost)
    assert u2 == union
    v2 = monthly_vecs(s2, u2, i26, months26)
    av2 = active_vecs(a2, months26, {2026})
    overlap_audit(f'5053 overlap 2026 cost {cost*100:.2f}% (sensitivity)', v2, av2, months26)

# ---- 5058 double-negative month composition + 548/632 inactivity reason ----
# Month attribution identical to 5048/5053 (ISO-week Thursday month of the
# entry/signal date). Inactivity taxonomy per seed-month, mutually exclusive:
#   548: active_pos / active_neg (co-fall) / slot_blocked (buyable event(s)
#        exist that month but every buyable day fell inside an open slot) /
#        entry_filtered (lowcold signal exists, all skipped: ST/sealed/
#        lowprice/no_open/lot0/exit_void) / lowcold_filtered (raw qturn
#        signal exists, none passed lowcold) / no_signal (no raw signal).
#   632: active_pos / active_neg / slot_blocked (ledger event(s) exist, all
#        slot-blocked) / no_event (no ledger event; upstream announcement
#        filtering is not in the ledger -> unobserved, labelled as such).
# Same-day unsampled candidates only occur on taken days (month active),
# so they never cause an inactive month; counted separately for context.
print('\n== 5058 double-neg months: 62/W4 contribution + 548/632 inactivity reason @0.50% ==')
assert abs(agg26['dn_months'] - 3.5) < 1e-9 and abs(agg26['portneg_months'] - 6) < 1e-9, \
    ('5053 reconcile STOP', agg26['dn_months'], agg26['portneg_months'])
print(f'5053 reconcile: dn_months_med_exact={agg26["dn_months"]:.1f} (5053 printed 4 via %.0f) '
      f'portneg_med={agg26["portneg_months"]:.0f} '
      f'dn_both_med={agg26["dn_both"]:+.4f} dn_share={agg26["dn_share_of_neg_both"]*100:.1f}% '
      f'portneg_hedge_pos_med={agg26["portneg_hedge_pos"]:.0f} dn_hedge_pos_med={agg26["dn_hedge_pos"]:.0f}')

def month_of_date(dstr):
    return wk_month(wk_of(dstr))

# 548 signal-level status, replicating build() skip order; assert vs sk5/by5
buyable_keys = {(x['en'], x['i']) for x in ev548}
sig_status = []  # (t, i, status) for raw inc signals in [s, e]
for t in range(s, e + 1):
    for i in np.where(inc[t])[0]:
        i = int(i)
        if not lowcold[t, i]:
            st = 'lowcold_filtered'
        elif (t, i) in buyable_keys:
            st = 'buyable'
        else:
            o = O[t, i]
            ex_tgt = t + 4
            if ex_tgt >= T:
                st = 'exit_void'
            elif not np.isfinite(o) or o <= 0:
                st = 'no_open'
            elif isST[t, i]:
                st = 'st_en'
            elif Cf[t - 1, i] < 3:
                st = 'lowprice'
            elif o >= 1.095 * Cf[t - 1, i]:
                st = 'sealed'
            elif int(CAP // (o * 100)) * 100 <= 0:
                st = 'lot0'
            else:
                _, ok = defer(np.full(N, ex_tgt, dtype=np.int32))
                st = 'buyable' if ok[i] else 'exit_void'
        sig_status.append((t, i, st))
from collections import Counter
cnt_status = Counter(st for _, _, st in sig_status)
print(f'548 signal status counts (raw inc in window): {dict(cnt_status)} total={len(sig_status)}')
assert cnt_status['buyable'] == len(ev548) == 153
assert cnt_status['st_en'] == sk5['st_en'] and cnt_status['sealed'] == sk5['sealed'] \
    and cnt_status['lowprice'] == sk5['lowprice'] and cnt_status['no_open'] == sk5['no_open'] \
    and cnt_status['lot0'] == sk5['lot0'] and cnt_status['exit_void'] == sk5['exit_void']
assert len(sig_status) == funnel['signal_before_lowcold'] == 637
assert cnt_status['lowcold_filtered'] == 637 - 183
print('548 status replication assert passed vs build() skips/funnel')

# per-month signal funnel 2026 (seed-independent) + control month coverage
def funnel_months(months):
    out = {}
    for mm in months:
        c = Counter(st for t, i, st in sig_status if month_of_date(days[t]) == mm)
        out[mm] = c
    return out
fun26 = funnel_months(months26)
funCtrl = funnel_months(ctrl_months)
outside26 = Counter(month_of_date(days[t]) for t, i, st in sig_status
                    if days[t][:4] == '2026' and month_of_date(days[t]) not in months26)
print(f'548 2026-dated signals attributed outside months26: {dict(outside26)}')
print('548 monthly signal funnel 2026 (raw=lowcold_filt+entry_filt+buyable):')
for mm in months26:
    c = fun26[mm]
    entry_filt = sum(c[k] for k in ('st_en', 'sealed', 'lowprice', 'no_open', 'lot0', 'exit_void'))
    print(f'  {mm[0]}-{mm[1]:02d} raw={sum(c.values())} lowcold_filt={c["lowcold_filtered"]} '
          f'entry_filt={entry_filt} (st={c["st_en"]} sealed={c["sealed"]} lowprice={c["lowprice"]}) '
          f'buyable={c["buyable"]}')
for label, fun, months in (('2026', fun26, months26), ('2021-25', funCtrl, ctrl_months)):
    raw_m = sum(1 for mm in months if sum(fun[mm].values()) > 0)
    buy_m = sum(1 for mm in months if fun[mm]['buyable'] > 0)
    print(f'548 coverage {label}: months={len(months)} raw_signal_months={raw_m} buyable_months={buy_m} '
          f'raw_events={sum(sum(fun[mm].values()) for mm in months)} '
          f'buyable_events={sum(fun[mm]["buyable"] for mm in months)}')
ev632_months = Counter(month_of_date(x['entry_date']) for x in ev632)
for label, months in (('2026', months26), ('2021-25', ctrl_months)):
    em = sum(1 for mm in months if ev632_months.get(mm, 0) > 0)
    print(f'632 coverage {label}: months={len(months)} event_months={em} '
          f'events={sum(ev632_months.get(mm, 0) for mm in months)} '
          f'(ledger rows={len(rows["632"])} cols={list(rows["632"][0].keys())})')
print('632 2026 events by month: ' + ' '.join(
    f'{mm[1]:02d}:{ev632_months.get(mm, 0)}' for mm in months26))

# slot tracking replication (rng consumption identical to basket548/taken_632)
def track548(seed):
    rng = np.random.default_rng(seed); taken = []; blocked_days = []; unsampled = 0; free = -1
    for t in sorted(by5):
        if t <= free:
            blocked_days.append(t); continue
        lst = by5[t]; tr = lst[int(rng.integers(len(lst)))]
        taken.append(tr); free = tr['ex']; unsampled += len(lst) - 1
    assert [(x['date'], x['sym']) for x in taken] == \
           [(x['date'], x['sym']) for x in TAKEN['548'][seed]], seed
    return taken, blocked_days, unsampled

def track632(seed):
    by = {}
    for r in ev632:
        by.setdefault(r['en'], []).append(r)
    rng = np.random.default_rng(seed); free = -1; taken = []; blocked_days = []; unsampled = 0
    for t in sorted(by):
        if t <= free:
            blocked_days.append(t); continue
        tr = by[t][int(rng.integers(len(by[t])))]
        taken.append(tr); free = tr['ex']; unsampled += len(by[t]) - 1
    assert [x['entry_date'] for x in taken] == \
           [x['entry_date'] for x in TAKEN['632'][seed]], seed
    return taken, blocked_days, unsampled

TR548 = [track548(sd) for sd in range(30)]
TR632 = [track632(sd) for sd in range(30)]
print(f'slot-track replication assert passed 30/30 seeds both legs; '
      f'548 blocked_buyable_days med={med([len(x[1]) for x in TR548]):.0f} '
      f'same_day_unsampled med={med([x[2] for x in TR548]):.0f}; '
      f'632 blocked_event_days med={med([len(x[1]) for x in TR632]):.0f} '
      f'same_day_unsampled med={med([x[2] for x in TR632]):.0f}')

def classify548(seed, mm, val):
    taken, blocked_days, _ = TR548[seed]
    if any(month_of_date(x['date']) == mm for x in taken):
        return 'active_pos' if val > 0 else ('active_neg' if val < 0 else 'active_zero')
    c = fun26[mm]
    if c['buyable'] > 0:
        assert any(month_of_date(days[t]) == mm for t in blocked_days), (seed, mm)
        return 'slot_blocked'
    entry_filt = sum(c[k] for k in ('st_en', 'sealed', 'lowprice', 'no_open', 'lot0', 'exit_void'))
    if entry_filt > 0:
        return 'entry_filtered'
    if c['lowcold_filtered'] > 0:
        return 'lowcold_filtered'
    return 'no_signal'

def classify632(seed, mm, val):
    taken, blocked_days, _ = TR632[seed]
    if any(month_of_date(x['entry_date']) == mm for x in taken):
        return 'active_pos' if val > 0 else ('active_neg' if val < 0 else 'active_zero')
    if ev632_months.get(mm, 0) > 0:
        return 'slot_blocked'
    return 'no_event'

# double-negative frequency per month across seeds + per-month composition
v62 = vecs26['62'][0]
dn_mask = np.array([(v62 < 0) & (vecs26['W4'][sd] < 0) for sd in range(30)])  # seed x month
print(f'\ndouble-neg seed-months total={int(dn_mask.sum())}/330 per-seed count '
      f'min={int(dn_mask.sum(1).min())} med_exact={med(dn_mask.sum(1)):.1f} max={int(dn_mask.sum(1).max())}')
print('month dn_seeds/30 | 62(seed0) W4_med[p10,p90] W4neg_seeds both_med contrib62/4 contribW4_med/4 '
      'PORT_med 548_med 632_med hedge_med | 62 act_wk/n W4 act_wk_med/n_med | '
      '548_class_in_dn_seeds | 632_class_in_dn_seeds')
for j, mm in enumerate(months26):
    w4 = np.array([vecs26['W4'][sd][j] for sd in range(30)])
    both = v62[j] + w4
    h548 = np.array([vecs26['548'][sd][j] for sd in range(30)])
    h632 = np.array([vecs26['632'][sd][j] for sd in range(30)])
    port = np.array([vecs26['PORT'][sd][j] for sd in range(30)])
    dn_seeds = [sd for sd in range(30) if dn_mask[sd, j]]
    c548 = Counter(classify548(sd, mm, vecs26['548'][sd][j]) for sd in dn_seeds)
    c632 = Counter(classify632(sd, mm, vecs26['632'][sd][j]) for sd in dn_seeds)
    print(f'{mm[0]}-{mm[1]:02d} dn={len(dn_seeds)}/30 | 62={v62[j]:+.4f} '
          f'W4med={med(w4):+.4f}[{np.percentile(w4,10):+.4f},{np.percentile(w4,90):+.4f}] '
          f'W4neg={int((w4 < 0).sum())}/30 both_med={med(both):+.4f} '
          f'c62={v62[j]/4:+.4f} cW4med={med(w4)/4:+.4f} PORTmed={med(port):+.4f} '
          f'548med={med(h548):+.4f} 632med={med(h632):+.4f} hedgemed={med(h548 + h632):+.4f} | '
          f'62act={mstats["62"][mm]["act_med"]:.0f} n={mstats["62"][mm]["ntr_med"]:.0f} '
          f'W4act={mstats["W4"][mm]["act_med"]:.0f} n={mstats["W4"][mm]["ntr_med"]:.0f} | '
          f'548:{dict(c548) if dn_seeds else "-"} | 632:{dict(c632) if dn_seeds else "-"}')

# pooled classification: double-neg seed-months vs all 2026 seed-months
for label, mask in (('double-neg seed-months', dn_mask),
                    ('all 2026 seed-months', np.ones_like(dn_mask))):
    tot = int(mask.sum())
    for leg, fn in (('548', classify548), ('632', classify632)):
        c = Counter(fn(sd, months26[j], vecs26[leg][sd][j])
                    for sd in range(30) for j in range(len(months26)) if mask[sd, j])
        shares = ' '.join(f'{k}={v}({v/tot*100:.1f}%)' for k, v in sorted(c.items()))
        print(f'CLASS {label} n={tot} {leg}: {shares}')

# core double-neg months (dn in 30/30 seeds) pooled, vs the seed-dependent 4th
core_js = [j for j in range(len(months26)) if dn_mask[:, j].sum() == 30]
core_mask = np.zeros_like(dn_mask); core_mask[:, core_js] = dn_mask[:, core_js]
print(f'core dn months (30/30 seeds)={[months26[j] for j in core_js]} seed-months={int(core_mask.sum())}')
for leg, fn in (('548', classify548), ('632', classify632)):
    c = Counter(fn(sd, months26[j], vecs26[leg][sd][j])
                for sd in range(30) for j in core_js)
    tot = int(core_mask.sum())
    print(f'CLASS core-dn n={tot} {leg}: ' +
          ' '.join(f'{k}={v}({v/tot*100:.1f}%)' for k, v in sorted(c.items())))
    blocked_months = [f'{months26[j][0]}-{months26[j][1]:02d}'
                      for j in range(len(months26))
                      if any(fn(sd, months26[j], vecs26[leg][sd][j]) == 'slot_blocked'
                             for sd in range(30))]
    print(f'{leg} slot_blocked months in 2026 (any seed): {blocked_months}')

# median-series double-neg months: weekly composition of 62/W4
dn_med_months = [mm for j, mm in enumerate(months26)
                 if med_vec['62'][j] < 0 and med_vec['W4'][j] < 0]
print(f'\nmedian-series double-neg months={dn_med_months} (per-seed median count=3.5 (5053 %.0f printed 4); '
      f'4th month varies by seed, see dn_seeds column)')
for mm in dn_med_months:
    idx = [i for i in i26 if wk_month(union[i]) == mm]
    w62 = [float(series['62'][0][i]) for i in idx]
    wW4 = [med([series['W4'][sd][i] for sd in range(30)]) for i in idx]
    print(f'  {mm[0]}-{mm[1]:02d} weeks={[union[i][1] for i in idx]} '
          f'62_weekly={["%+.4f" % x for x in w62]} sum={sum(w62):+.4f} | '
          f'W4_weekly_med={["%+.4f" % x for x in wW4]} sum_of_med={sum(wW4):+.4f}')

# hypothetical (non-executable) returns of buyable/event legs in dn months:
# unique events, taken-in-how-many-seeds; slot was occupied when blocked.
print('\n-- 548 buyable events in months with dn_seeds>0 (hypothetical f*(r-0.5%), not executable when blocked) --')
for j, mm in enumerate(months26):
    if dn_mask[:, j].sum() == 0:
        continue
    evs = [x for x in ev548 if month_of_date(x['date']) == mm]
    if not evs:
        print(f'  {mm[0]}-{mm[1]:02d} dn_seeds={int(dn_mask[:, j].sum())}/30 buyable_events=0')
        continue
    for x in evs:
        taken_seeds = sum(1 for sd in range(30)
                          if any(y['date'] == x['date'] and y['sym'] == x['sym'] for y in TR548[sd][0]))
        print(f'  {mm[0]}-{mm[1]:02d} dn_seeds={int(dn_mask[:, j].sum())}/30 entry={x["date"]} sym={x["sym"]} '
              f'f={x["f"]:.4f} r={x["r"]:+.4f} net_f(r-cost)={x["f"]*(x["r"]-0.005):+.4f} '
              f'taken_seeds={taken_seeds}/30')
    nets = [x['f'] * (x['r'] - 0.005) for x in evs]
    print(f'  {mm[0]}-{mm[1]:02d} buyable_events={len(evs)} hypothetical_net mean={np.mean(nets):+.4f} '
          f'median={med(nets):+.4f} pos={sum(1 for v in nets if v > 0)}/{len(nets)}')
print('-- 632 ledger events in months with dn_seeds>0 (hypothetical f*(r-0.5%)) --')
for j, mm in enumerate(months26):
    if dn_mask[:, j].sum() == 0:
        continue
    evs = [(x, rows['632'][k]) for k, x in enumerate(ev632) if month_of_date(x['entry_date']) == mm]
    if not evs:
        print(f'  {mm[0]}-{mm[1]:02d} dn_seeds={int(dn_mask[:, j].sum())}/30 events=0')
        continue
    for x, raw in evs:
        taken_seeds = sum(1 for sd in range(30)
                          if any(y['entry_date'] == x['entry_date'] and y['en'] == x['en']
                                 and abs(y['r'] - x['r']) < 1e-12 for y in TR632[sd][0]))
        print(f'  {mm[0]}-{mm[1]:02d} dn_seeds={int(dn_mask[:, j].sum())}/30 entry={x["entry_date"]} '
              f'exit={x["exit_date"]} f={x["f"]:.4f} r={x["r"]:+.4f} net_f(r-cost)={x["f"]*(x["r"]-0.005):+.4f} '
              f'taken_seeds={taken_seeds}/30 raw={raw}')
    nets = [x['f'] * (x['r'] - 0.005) for x, _ in evs]
    print(f'  {mm[0]}-{mm[1]:02d} events={len(evs)} hypothetical_net mean={np.mean(nets):+.4f} '
          f'median={med(nets):+.4f} pos={sum(1 for v in nets if v > 0)}/{len(nets)}')

# cost sensitivity: dn frequency only (signal/slot taxonomy is cost-invariant;
# only leg signs move). 62 seed0 fixed per cost.
for cost in (0.0025, 0.01):
    u2, s2, a2, n2 = series_all(cost)
    assert u2 == union
    v2 = monthly_vecs(s2, u2, i26, months26)
    dn2 = np.array([(v2['62'][0] < 0) & (v2['W4'][sd] < 0) for sd in range(30)])
    freq = ' '.join(f'{mm[1]:02d}:{int(dn2[:, j].sum())}' for j, mm in enumerate(months26))
    print(f'cost {cost*100:.2f}% dn per-seed med={med(dn2.sum(1)):.0f}/11 dn_seeds_by_month {freq}')

print('\nformal_pass=0 (2026 double-negative month composition audit only; no five-line/'
      'split-half new claim, no new candidate, 62/548/632/W4 states unchanged)')
