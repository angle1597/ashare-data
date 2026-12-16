#!/usr/bin/env python3
"""5048 four-strategy portfolio 2026 monthly contribution audit (cont. 5043).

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

def concentration(name):
    # per-seed monthly-sum vectors (62: single), stats then median across seeds
    vecs = []
    for j in range(len(series[name])):
        vecs.append(np.array([mstats[name][mm]['sums'][j] for mm in months26]))
    def one(v):
        neg = v[v < 0]; pos = v[v > 0]
        worst3 = np.sort(v)[:3].sum(); best3 = np.sort(v)[-3:].sum()
        shares = np.abs(v) / np.abs(v).sum() if np.abs(v).sum() > 0 else np.zeros_like(v)
        return dict(neg_months=int((v < 0).sum()), pos_months=int((v > 0).sum()),
                    zero_months=int((v == 0).sum()), neg_sum=float(neg.sum()), pos_sum=float(pos.sum()),
                    worst3=float(worst3), worst3_share_neg=float(worst3 / neg.sum()) if neg.sum() < 0 else float('nan'),
                    best3=float(best3), best3_share_pos=float(best3 / pos.sum()) if pos.sum() > 0 else float('nan'),
                    hhi=float((shares ** 2).sum()), maxabs_share=float(shares.max()),
                    h1=float(v[:6].sum()), h2=float(v[6:].sum()))
    stats = [one(v) for v in vecs]
    agg = {k: med([st[k] for st in stats]) for k in stats[0]}
    print(f'CONC {name}: neg_months_med={agg["neg_months"]:.0f}/{len(months26)} pos_months_med={agg["pos_months"]:.0f} '
          f'zero_months_med={agg["zero_months"]:.0f} neg_sum_med={agg["neg_sum"]:+.4f} pos_sum_med={agg["pos_sum"]:+.4f} '
          f'worst3_med={agg["worst3"]:+.4f} worst3_share_of_neg_med={agg["worst3_share_neg"]*100:.1f}% '
          f'best3_med={agg["best3"]:+.4f} best3_share_of_pos_med={agg["best3_share_pos"]*100:.1f}% '
          f'HHI_abs_med={agg["hhi"]:.3f} (uniform={1/len(months26):.3f}) maxabs_share_med={agg["maxabs_share"]*100:.1f}% '
          f'H1(Jan-Jun)_med={agg["h1"]:+.4f} H2(Jul-Nov)_med={agg["h2"]:+.4f}')
    return agg

print('\n-- concentration 2026 monthly (per-seed then median; 62 seed0) --')
conc = {name: concentration(name) for name in STRATS}
pv = [np.array([float(p[[i for i in i26 if wk_month(union[i]) == mm]].sum()) for mm in months26]) for p in ports]
pneg = [int((v < 0).sum()) for v in pv]
print(f'CONC PORT: neg_months median={med(pneg):.0f}/{len(months26)} H1_med={med([v[:6].sum() for v in pv]):+.4f} H2_med={med([v[6:].sum() for v in pv]):+.4f}')

# 2021-25 control monthly baseline: mean monthly sum, neg-month share
ctrl_months = sorted(set(wk_month(union[i]) for i in seg_idx(union, set(range(2021, 2026)))))
print(f'\n-- control 2021-25 monthly baseline @0.50% months={len(ctrl_months)} {ctrl_months[0]}..{ctrl_months[-1]} --')
for name in STRATS:
    means, negshare, actmeans = [], [], []
    for j, x in enumerate(series[name]):
        v = np.array([float(x[[i for i in seg_idx(union, set(range(2021, 2026))) if wk_month(union[i]) == mm]].sum()) for mm in ctrl_months])
        actv = np.array([len([k for k in active[name][j] if 2021 <= k[0] <= 2025 and wk_month(k) == mm]) for mm in ctrl_months], float)
        means.append(v.mean()); negshare.append(float((v < 0).mean()))
        actmeans.append(float(v[actv > 0].mean()) if (actv > 0).any() else float('nan'))
    v26 = np.array([mstats[name][mm]['sum_med'] for mm in months26])
    print(f'CTRL {name}: monthly_sum_mean_med={med(means):+.4f} neg_month_share_med={med(negshare)*100:.1f}% '
          f'active_month_sum_mean_med={med(actmeans):+.4f} | 2026 monthly_sum_mean(median series)={v26.mean():+.4f} '
          f'2026 neg_months(median series)={int((v26 < 0).sum())}/{len(months26)}')

for name in STRATS:
    ex_best, ex_worst = [], []
    for j in range(len(series[name])):
        v = np.array([mstats[name][mm]['sums'][j] for mm in months26])
        ex_best.append(v.sum() - v.max()); ex_worst.append(v.sum() - v.min())
    print(f'EXCL {name}: 2026 net ex-best-month median={med(ex_best):+.4f} ex-worst-month median={med(ex_worst):+.4f}')

print('\nformal_pass=0 (2026 monthly contribution audit only; no five-line/split-half '
      'new claim, no new candidate, 62/548/632/W4 states unchanged)')
