"""5042 548 corrected weekly-return yearly audit (cont. 5037).

Reuses 5037 verbatim engine/panel/SHA gates and ledger reconciliation:
548 = non-annual quarter epsTTM neg->pos disclosure, buy first trading day
after pubDate at open, lowcold pos60<=0.40 & 20d ret<=0 (lagged), main-board
panel cache_full5_v2 incl. delisted, point-in-time isST exclusion (fail-closed
in engine), prev close>=3, sealed limit-up excluded, hold5 exit en+4 close
(defer limit-down/suspension), f=100-share lot fraction of CAP=10000,
single-slot basket free=ex, same-day rng pick 1, cap*=1+f*(r-cost).
Weekly-mean caliber = mean(r-cost) over all 153 events per entry ISO week.
First asserts 5037 anchors (548 corrected median 1.9259, weekly-mean 3.2647,
four-combo full-fix median 2.5404 @0.5%), then single-548 yearly 2021-2026
(ISO week-year of entry) corrected (30-seed median) vs weekly-mean:
terminal / weekly t (active weeks) / within-year maxDD (active-week path) /
active weeks / taken-or-events. Costs 0.5% full table, 0.25/1% yearly
terminals. Ranking-change judgement by terminal and by t. Audit only,
formal_pass=0, candidate state unchanged. Ledgers read-only via PAT helper.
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
print(f'RECONCILE 548 basket @0.5%: median={np.median(terms):.4f} (json 1.9259) p10={np.percentile(terms,10):.4f} (json 1.7610) '
      f'p90={np.percentile(terms,90):.4f} n_trades_median={int(np.median([len(tk) for _,tk in runs]))} (json 29) '
      f'n_trades min={min(len(tk) for _,tk in runs)} max={max(len(tk) for _,tk in runs)}')
print(f'RECONCILE 548 segments @0.5%: 21-23={seg_med(2021,2023):.4f} (json 1.3065) 24-26={seg_med(2024,2026):.4f} (json 1.4433); '
      f'cost1% median={np.median([basket548(sd,0.01)[0] for sd in range(30)]):.4f} (json diag 1.6865); '
      f'cost0.25% median={np.median([basket548(sd,0.0025)[0] for sd in range(30)]):.4f}')
print(f'RECONCILE 548 event @0.5%: n={len(ev548)} mean_net={rs.mean():.4f} (json 0.0297) med_net={np.median(rs):.4f} (json 0.0125) hit={(rs>0).mean():.3f} (json 0.634)')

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

# row-by-row vs repo ledger_548 (order, code, entry_date, entry_price, net_ret)
led = rows['548']
mismatch = 0; max_dp = 0.0; max_dr = 0.0
for x, r0 in zip(ev548, led):
    if x['sym'][-6:] != r0['code'] or x['date'] != r0['entry_date']:
        mismatch += 1
    max_dp = max(max_dp, abs(x['entry_price'] - float(r0['entry_price'])))
    max_dr = max(max_dr, abs((x['r'] - 0.005) - float(r0['net_ret'])))
print(f'RECONCILE vs repo ledger_548.csv: rows exported={len(ev548)} repo={len(led)} '
      f'order/code/entry_date mismatches={mismatch} max|d entry_price|={max_dp:.2e} max|d net_ret|={max_dr:.2e}; '
      f'repo empty signal/exit fields now filled: signal_date {sum(1 for x in ev548 if x["signal_date"])}/{len(ev548)}, '
      f'exit_date {len(ev548)}/{len(ev548)}, exit_price {len(ev548)}/{len(ev548)}')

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

for cost in (0.0025, 0.005, 0.01):
    w62 = {}
    for d0, g in ev62:
        w62[wk_of(d0)] = w62.get(wk_of(d0), 0.0) + (g - cost) / 8.0
    w548m = weekly_mean([(x['date'], x['r']) for x in ev548], cost)
    w632m = weekly_mean([(x['entry_date'], x['r']) for x in ev632], cost)
    wW4m = weekly_mean([(x['entry_date'], x['r']) for x in evW4], cost)
    union = sorted(set(w62) | set(w548m) | set(w632m) | set(wW4m))
    def ser(w):
        return np.array([w.get(k, 0.0) for k in union])
    s62, s548m, s632m, sW4m = ser(w62), ser(w548m), ser(w632m), ser(wW4m)
    port_5028 = (s62 + s548m + s632m + sW4m) / 4
    t28, dd28, loc28 = path_stats(port_5028, union)
    print(f'\n== cost {cost*100:.2f}% == union_weeks={len(union)}')
    print(f'  5028 replication: terminal={t28:.4f} maxDD={dd28*100:.2f}% weekly_t={tstat(port_5028):.2f}{loc28}')
    # single 548 fixed vs mean
    a548 = []
    maxdiff = 0.0
    for s in range(30):
        wf = weekly_fixed(TAKEN['548'][s], cost); sf = ser(wf)
        bt = float(np.prod([1 + tr['f'] * (tr['r'] - cost) for tr in TAKEN['548'][s]]))
        maxdiff = max(maxdiff, abs(float(np.prod(1 + sf)) - bt))
        t_, dd_, _ = path_stats(sf, union)
        a548.append((t_, dd_, tstat([wf[k] for k in sorted(wf)]), len(wf)))
    a548 = np.array(a548)
    tm, ddm, _ = path_stats(s548m, union)
    if cost == 0.005:
        ANCHOR = dict(mean548=tm, fixed548=float(np.median(a548[:,0])))
    print(f'  single 548 weekly-MEAN (5032 HOLD caliber): terminal={tm:.4f} maxDD={ddm*100:.2f}% weekly_t(active {len(w548m)}wk)={tstat([w548m[k] for k in sorted(w548m)]):.2f}')
    print(f'  single 548 FIXED (single-slot taken, 30 seeds): terminal median={np.median(a548[:,0]):.4f} p10={np.percentile(a548[:,0],10):.4f} '
          f'p90={np.percentile(a548[:,0],90):.4f}; maxDD median={np.median(a548[:,1])*100:.2f}% p10={np.percentile(a548[:,1],10)*100:.2f}%; '
          f'weekly_t(active) median={np.median(a548[:,2]):.2f}; active weeks median={int(np.median(a548[:,3]))}; '
          f'weekly-fixed==basket max|diff|={maxdiff:.2e}')
    stats = {'partial': [], 'full': []}
    for s in range(30):
        s548f = ser(weekly_fixed(TAKEN['548'][s], cost))
        s632f = ser(weekly_fixed(TAKEN['632'][s], cost))
        sW4f = ser(weekly_fixed(TAKEN['W4'][s], cost))
        partial = (s62 + s548m + s632f + sW4f) / 4
        full = (s62 + s548f + s632f + sW4f) / 4
        for lab, port in (('partial', partial), ('full', full)):
            t_, dd_, loc_ = path_stats(port, union)
            stats[lab].append((t_, dd_, tstat(port), tstat(port - port_5028), loc_))
        stats.setdefault('full_minus_partial_t', []).append(tstat(full - partial))
    for lab, name in (('partial', 'PORTFOLIO partial-fix 5032 (62fix+548meanHOLD+632fix+W4fix)/4'),
                      ('full', 'PORTFOLIO FULL-fix (62fix+548fix+632fix+W4fix)/4')):
        a = np.array([x[:4] for x in stats[lab]])
        print(f'  {name}, 30 seeds: terminal median={np.median(a[:,0]):.4f} p10={np.percentile(a[:,0],10):.4f} '
              f'p90={np.percentile(a[:,0],90):.4f}; maxDD median={np.median(a[:,1])*100:.2f}% '
              f'p10={np.percentile(a[:,1],10)*100:.2f}% p90={np.percentile(a[:,1],90)*100:.2f}%; '
              f'weekly_t median={np.median(a[:,2]):.2f}; paired diff vs 5028 t median={np.median(a[:,3]):.2f}')
        s0 = stats[lab][0]
        print(f'    seed0: terminal={s0[0]:.4f} maxDD={s0[1]*100:.2f}% weekly_t={s0[2]:.2f} paired_t_vs5028={s0[3]:.2f}{s0[4]}')
    if cost == 0.005:
        ANCHOR['full4'] = float(np.median(np.array([x[:4] for x in stats['full']])[:,0]))
    print(f'  paired full-minus-partial weekly diff t: median={np.median(stats["full_minus_partial_t"]):.2f} seed0={stats["full_minus_partial_t"][0]:.2f}')
    if cost == 0.005:
        for lab, ks in (('2021-2023', [k for k in union if k[0] <= 2023]),
                        ('2024-2026', [k for k in union if k[0] >= 2024])):
            idx = [union.index(k) for k in ks]
            out = {}
            for name, use548mean in (('partial', True), ('full', False)):
                tt, dds, ts = [], [], []
                for s in range(30):
                    s548 = s548m if use548mean else ser(weekly_fixed(TAKEN['548'][s], cost))
                    port = (s62 + s548 + ser(weekly_fixed(TAKEN['632'][s], cost))
                            + ser(weekly_fixed(TAKEN['W4'][s], cost))) / 4
                    t_, dd_, _ = path_stats(port[idx])
                    tt.append(t_); dds.append(dd_); ts.append(tstat(port[idx]))
                out[name] = (np.median(tt), np.median(dds), np.median(ts))
            print(f'  segment {lab}: weeks={len(ks)} partial terminal median={out["partial"][0]:.4f} maxDD median={out["partial"][1]*100:.2f}% '
                  f'weekly_t median={out["partial"][2]:.2f}; FULL terminal median={out["full"][0]:.4f} maxDD median={out["full"][1]*100:.2f}% '
                  f'weekly_t median={out["full"][2]:.2f}')
        for y in range(2021, 2027):
            ks = [k for k in union if k[0] == y]
            if not ks:
                continue
            idx = [union.index(k) for k in ks]
            res = {}
            for name, use548mean in (('partial', True), ('full', False)):
                tt, ts = [], []
                for s in range(30):
                    s548 = s548m if use548mean else ser(weekly_fixed(TAKEN['548'][s], cost))
                    port = (s62 + s548 + ser(weekly_fixed(TAKEN['632'][s], cost))
                            + ser(weekly_fixed(TAKEN['W4'][s], cost))) / 4
                    tt.append(path_stats(port[idx])[0]); ts.append(tstat(port[idx]))
                res[name] = (np.median(tt), np.median(ts))
            print(f'  year {y}: weeks={len(ks)} partial terminal median={res["partial"][0]:.4f} weekly_t median={res["partial"][1]:.2f}; '
                  f'FULL terminal median={res["full"][0]:.4f} weekly_t median={res["full"][1]:.2f}')

# ---- 5042: assert 5037 anchors, then single-548 yearly corrected vs mean ----
print(f"\nANCHORS @0.5%: 548 corrected median={ANCHOR['fixed548']:.4f} (5037 1.9259) "
      f"weekly-mean={ANCHOR['mean548']:.4f} (5037 3.2647) four-combo full-fix median={ANCHOR['full4']:.4f} (5037 2.5404)")
assert round(ANCHOR['fixed548'], 4) == 1.9259, ANCHOR
assert round(ANCHOR['mean548'], 4) == 3.2647, ANCHOR
assert round(ANCHOR['full4'], 4) == 2.5404, ANCHOR
print('ANCHOR ASSERTS PASSED')
iso_yr = lambda d0: dt.date.fromisoformat(d0).isocalendar()[0]
print(f"548 events entry calendar-yr != ISO week-yr: {sum(1 for x in ev548 if x['yr'] != iso_yr(x['date']))}/{len(ev548)}")

def rank_desc(vals):
    order = sorted(vals, key=lambda y: -vals[y])
    return order, {y: i + 1 for i, y in enumerate(order)}

def spearman(a, b):
    ra = rank_desc(a)[1]; rb = rank_desc(b)[1]; ys = sorted(a)
    x = np.array([ra[y] for y in ys], float); z = np.array([rb[y] for y in ys], float)
    return float(np.corrcoef(x, z)[0, 1])

for cost in (0.0025, 0.005, 0.01):
    wmean = weekly_mean([(x['date'], x['r']) for x in ev548], cost)
    print(f'\n== 5042 single-548 yearly cost {cost*100:.2f}% (ISO week-year; corrected=30-seed median, t/DD on active weeks) ==')
    print('year | events meanActiveWk | MEAN terminal t maxDD | FIXED terminalMed p10 p90 tMed maxDDMed activeWkMed takenMed | ratio fixed/mean')
    mean_term, fixed_term, mean_t, fixed_t = {}, {}, {}, {}
    for y in range(2021, 2027):
        mk = sorted(k for k in wmean if k[0] == y)
        mrets = [wmean[k] for k in mk]
        mt, mdd, _ = path_stats(mrets); mtstat = tstat(mrets)
        nev = sum(1 for x in ev548 if iso_yr(x['date']) == y)
        per = []
        for sd in range(30):
            wf = weekly_fixed(TAKEN['548'][sd], cost)
            fk = sorted(k for k in wf if k[0] == y)
            frets = [wf[k] for k in fk]
            ft, fdd, _ = path_stats(frets) if frets else (1.0, 0.0, '')
            ntaken = sum(1 for x in TAKEN['548'][sd] if iso_yr(x['date']) == y)
            per.append((ft, tstat(frets), fdd, len(fk), ntaken))
        per = np.array(per, float)
        mean_term[y], fixed_term[y] = mt, float(np.median(per[:, 0]))
        mean_t[y], fixed_t[y] = mtstat, float(np.nanmedian(per[:, 1]))
        print(f'{y} | events={nev} meanActiveWk={len(mk)} | MEAN term={mt:.4f} t={mtstat:.2f} maxDD={mdd*100:.2f}% | '
              f'FIXED termMed={np.median(per[:,0]):.4f} p10={np.percentile(per[:,0],10):.4f} p90={np.percentile(per[:,0],90):.4f} '
              f'tMed={np.nanmedian(per[:,1]):.2f} maxDDMed={np.median(per[:,2])*100:.2f}% activeWkMed={np.median(per[:,3]):.0f} '
              f'takenMed={np.median(per[:,4]):.0f} | ratio={fixed_term[y]/mt:.4f}')
    print(f'  terminal ranking MEAN {rank_desc(mean_term)[0]} vs FIXED {rank_desc(fixed_term)[0]} spearman={spearman(mean_term, fixed_term):.3f}')
    print(f'  weekly-t ranking MEAN {rank_desc(mean_t)[0]} vs FIXED {rank_desc(fixed_t)[0]} spearman={spearman(mean_t, fixed_t):.3f}')
    if cost == 0.005:
        for lab, ys in (('2021-2023', range(2021, 2024)), ('2024-2026', range(2024, 2027))):
            mk = sorted(k for k in wmean if k[0] in ys); mrets = [wmean[k] for k in mk]
            mt, mdd, _ = path_stats(mrets)
            per = []
            for sd in range(30):
                wf = weekly_fixed(TAKEN['548'][sd], cost)
                fk = sorted(k for k in wf if k[0] in ys); frets = [wf[k] for k in fk]
                ft, fdd, _ = path_stats(frets)
                per.append((ft, tstat(frets), fdd, len(fk)))
            per = np.array(per, float)
            print(f'  segment {lab}: MEAN term={mt:.4f} t(active {len(mk)}wk)={tstat(mrets):.2f} maxDD={mdd*100:.2f}% | '
                  f'FIXED termMed={np.median(per[:,0]):.4f} tMed={np.median(per[:,1]):.2f} maxDDMed={np.median(per[:,2])*100:.2f}% activeWkMed={np.median(per[:,3]):.0f}')


print('\nformal_pass=0 (548 corrected yearly audit; no five-line/split-half '
      'new claim, no new candidate, 62/548/632/W4 states unchanged)')
