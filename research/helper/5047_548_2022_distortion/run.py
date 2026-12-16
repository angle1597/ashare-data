"""5047 548 2022 distortion-source audit (cont. 5042).

Reuses 5042/5037 verbatim frozen engine/panel/SHA gates (no PAT, no ledger
fetch, no new signal): 548 = non-annual quarter epsTTM neg->pos disclosure,
buy first trading day after pubDate at open, lowcold pos60<=0.40 & 20d ret<=0
(lagged), main-board panel cache_full5_v2 incl. delisted, point-in-time isST
exclusion (fail-closed in engine), prev close>=3, sealed limit-up excluded,
hold5 exit en+4 close (defer limit-down/suspension), f=100-share lot fraction
of CAP=10000, single-slot basket free=ex, same-day rng pick 1,
cap*=1+f*(r-cost). Weekly-mean caliber = mean(r-cost) over all events per
entry ISO week, compounded at full capital every active week.
Anchors asserted: corrected median 1.9259, weekly-mean 3.2647 @0.5%,
2022 weekly-mean 1.5370 vs corrected median 1.0574 (5042).
Audit only: 2022 same-day candidate counts, per-candidate selection
probability (3000-seed empirical; 30-seed subset is the 5042 anchor),
selected/unselected/blocked return distributions, weekly log-contribution
and counterfactual decomposition (mean ex-blocked, weekly-median,
leave-max-out, day-mean single-slot, best/worst same-day pick) to judge
whether the 2022 weekly-mean overestimate comes from same-day multi-
candidate full-position booking (incl. holding-blocked candidates) or from
a single extreme trade. No candidate-state change, formal_pass=0.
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


# ---- 5047 audit ----
import datetime as _dt
from collections import Counter as _Counter, defaultdict as _dd

def wk_of(date):
    y, w, _ = _dt.date.fromisoformat(date).isocalendar()
    return (y, w)

def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 3 or x.std(ddof=1) == 0:
        return float('nan')
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))

def path_stats(rets):
    p = np.concatenate([[1.0], np.cumprod(1 + np.asarray(rets, float))])
    dd = p / np.maximum.accumulate(p) - 1
    return float(p[-1]), float(dd.min())

def weekly_mean_map(evs, cost):
    wk = _dd(list)
    for x in evs:
        wk[wk_of(x['date'])].append(x['r'] - cost)
    return {k: float(np.mean(v)) for k, v in wk.items()}

def weekly_fixed_map(taken, cost):
    wk = {}
    for tr in taken:
        k = wk_of(tr['date'])
        wk[k] = wk.get(k, 1.0) * (1 + tr['f'] * (tr['r'] - cost))
    return {k: v - 1 for k, v in wk.items()}

TAKEN30 = [basket548(s)[1] for s in range(30)]
ev22 = [x for x in ev548 if x['yr'] == 2022]
byday22 = _dd(list)
for x in ev22:
    byday22[x['date']].append(x)

# anchors (5042)
_wm = weekly_mean_map(ev548, 0.005)
_mean_term = path_stats([_wm[k] for k in sorted(_wm)])[0]
_fixed30 = np.array([np.prod([1 + x['f'] * (x['r'] - 0.005) for x in tk]) for tk in TAKEN30])
_wm22 = weekly_mean_map(ev22, 0.005)
_mean22 = path_stats([_wm22[k] for k in sorted(_wm22)])[0]
_fixed22_30 = np.array([np.prod([1 + x['f'] * (x['r'] - 0.005) for x in tk if x['yr'] == 2022])
                        for tk in TAKEN30])
print(f"\nANCHORS @0.5%: corrected median30={np.median(_fixed30):.4f} (5042 1.9259) "
      f"weekly-mean={_mean_term:.4f} (5042 3.2647) 2022 mean={_mean22:.4f} (5042 1.5370) "
      f"2022 fixed median30={np.median(_fixed22_30):.4f} (5042 1.0574)")
assert round(float(np.median(_fixed30)), 4) == 1.9259
assert round(_mean_term, 4) == 3.2647
assert round(_mean22, 4) == 1.5370
assert round(float(np.median(_fixed22_30)), 4) == 1.0574
print('ANCHOR ASSERTS PASSED')

# P2 context: full period 3 costs, segments/yearly @0.5%, paired diff t
for cost in (0.0025, 0.005, 0.01):
    wm = weekly_mean_map(ev548, cost)
    mt, mdd = path_stats([wm[k] for k in sorted(wm)])
    per = []
    for tk in TAKEN30:
        wf = weekly_fixed_map(tk, cost)
        ft, fdd = path_stats([wf[k] for k in sorted(wf)])
        per.append((ft, fdd, tstat([wf[k] for k in sorted(wf)]), len(wf)))
    per = np.array(per)
    print(f'CTX cost {cost*100:.2f}%: MEAN term={mt:.4f} maxDD={mdd*100:.2f}% weekly_t(active {len(wm)}wk)={tstat([wm[k] for k in sorted(wm)]):.2f} | '
          f'FIXED termMed={np.median(per[:,0]):.4f} p10={np.percentile(per[:,0],10):.4f} p90={np.percentile(per[:,0],90):.4f} '
          f'maxDDMed={np.median(per[:,1])*100:.2f}% weekly_tMed={np.median(per[:,2]):.2f} activeWkMed={np.median(per[:,3]):.0f}')
wm = weekly_mean_map(ev548, 0.005)
for lab, ys in (('2021-2023', range(2021, 2024)), ('2024-2026', range(2024, 2027))):
    mk = sorted(k for k in wm if k[0] in ys)
    mt, mdd = path_stats([wm[k] for k in mk])
    per = []
    for tk in TAKEN30:
        wf = weekly_fixed_map(tk, 0.005)
        fk = sorted(k for k in wf if k[0] in ys)
        ft, fdd = path_stats([wf[k] for k in fk])
        per.append((ft, fdd, tstat([wf[k] for k in fk]), len(fk)))
    per = np.array(per)
    print(f'CTX segment {lab} @0.5%: MEAN term={mt:.4f} t(active {len(mk)}wk)={tstat([wm[k] for k in mk]):.2f} maxDD={mdd*100:.2f}% | '
          f'FIXED termMed={np.median(per[:,0]):.4f} tMed={np.median(per[:,2]):.2f} maxDDMed={np.median(per[:,1])*100:.2f}% activeWkMed={np.median(per[:,3]):.0f}')
for y in range(2021, 2027):
    mk = sorted(k for k in wm if k[0] == y)
    mt, mdd = path_stats([wm[k] for k in mk])
    per = []
    for tk in TAKEN30:
        wf = weekly_fixed_map(tk, 0.005)
        fk = sorted(k for k in wf if k[0] == y)
        ft, fdd = path_stats([wf[k] for k in fk]) if fk else (1.0, 0.0)
        per.append((ft, fdd, tstat([wf[k] for k in fk]), len(fk),
                    sum(1 for x in tk if x['yr'] == y)))
    per = np.array(per, float)
    nev = sum(1 for x in ev548 if x['yr'] == y)
    print(f'CTX year {y} @0.5%: events={nev} MEAN term={mt:.4f} t={tstat([wm[k] for k in mk]):.2f} maxDD={mdd*100:.2f}% activeWk={len(mk)} | '
          f'FIXED termMed={np.median(per[:,0]):.4f} p10={np.percentile(per[:,0],10):.4f} p90={np.percentile(per[:,0],90):.4f} '
          f'tMed={np.nanmedian(per[:,2]):.2f} maxDDMed={np.median(per[:,1])*100:.2f}% activeWkMed={np.median(per[:,3]):.0f} takenMed={np.median(per[:,4]):.0f} '
          f'ratio={np.median(per[:,0])/mt:.4f}')
union = sorted(wm)
diff_ts, diff22_ts = [], []
for tk in TAKEN30:
    wf = weekly_fixed_map(tk, 0.005)
    diff_ts.append(tstat([wm[k] - wf.get(k, 0.0) for k in union]))
    u22 = sorted(k for k in wm if k[0] == 2022)
    diff22_ts.append(tstat([wm[k] - wf.get(k, 0.0) for k in u22]))
print(f'CTX paired weekly diff (MEAN-FIXED, union {len(union)}wk, 30 seeds) t median={np.median(diff_ts):.2f} '
      f'p10={np.percentile(diff_ts,10):.2f} p90={np.percentile(diff_ts,90):.2f}; 2022-only (5wk) t median={np.median(diff22_ts):.2f} (descriptive, 5wk)')

# same-day candidate counts by year
allday = _dd(list)
for x in ev548:
    allday[x['date']].append(x)
for y in range(2021, 2027):
    ks = [len(v) for d, v in allday.items() if int(d[:4]) == y]
    print(f'SAMEDAY {y}: entry_days={len(ks)} events={sum(ks)} k_dist={sorted(_Counter(ks).items())} '
          f'mean_k={np.mean(ks):.2f} max_k={max(ks)} events_on_k>=5_days={sum(k for k in ks if k>=5)}')

# 3000-seed selection probabilities + selected/unselected pools (2022)
NSEED = 3000
sel_cnt = _Counter(); day_taken = _Counter(); terms22 = []
pool = {'selected': [], 'unselected': [], 'blocked': [], 'sameday_loser': []}
taken_day_set = set()
for sd in range(NSEED):
    _, tk = basket548(sd)
    t22 = [x for x in tk if x['yr'] == 2022]
    terms22.append(float(np.prod([1 + x['f'] * (x['r'] - 0.005) for x in t22])) if t22 else 1.0)
    tset = set(id(x) for x in t22)
    for x in t22:
        sel_cnt[id(x)] += 1; day_taken[x['date']] += 1; taken_day_set.add(x['date'])
        pool['selected'].append(x['r'] - 0.005)
    for x in ev22:
        if id(x) not in tset:
            pool['unselected'].append(x['r'] - 0.005)
            pool['sameday_loser' if x['date'] in taken_day_set else 'blocked'].append(x['r'] - 0.005)
# note: taken_day_set complete only after loop; blocked/loser split redone exactly below
pool['blocked'] = []; pool['sameday_loser'] = []
for sd in range(NSEED):
    _, tk = basket548(sd)
    tset = set(id(x) for x in tk if x['yr'] == 2022)
    for x in ev22:
        if id(x) not in tset:
            pool['sameday_loser' if x['date'] in taken_day_set else 'blocked'].append(x['r'] - 0.005)
terms22 = np.array(terms22)
print(f'\n2022 FIXED {NSEED}-seed terminal @0.5%: mean={terms22.mean():.4f} median={np.median(terms22):.4f} '
      f'p10={np.percentile(terms22,10):.4f} p90={np.percentile(terms22,90):.4f} '
      f'dist={_Counter(np.round(terms22,4)).most_common()} (30-seed median30={np.median(_fixed22_30):.4f}, '
      f'high-branch seeds in first30={int((_fixed22_30>1.2).sum())}/30)')
print(f'2022 taken entry days over {NSEED} seeds: {sorted(day_taken.items())} '
      f'(each taken day reached {NSEED}/{NSEED}; all other 2022 entry days 0/{NSEED}, holding-blocked)')
for d in sorted(byday22):
    lst = byday22[d]; rs = np.array([x['r'] - 0.005 for x in lst])
    probs = [sel_cnt[id(x)] / NSEED for x in lst]
    print(f'DAY {d} wk={wk_of(d)} k={len(lst)} en={lst[0]["en"]} ex={lst[0]["ex"]} '
          f'net mean={rs.mean():.4f} med={np.median(rs):.4f} max={rs.max():.4f} min={rs.min():.4f} '
          f'hit={(rs>0).mean():.2f} f_mean={np.mean([x["f"] for x in lst]):.3f} '
          f'sel_prob_emp min={min(probs):.3f} max={max(probs):.3f} '
          f'theory={("1/%d=%.3f"%(len(lst),1/len(lst))) if d in taken_day_set else "0 (blocked)"} '
          f'codes={[(x["sym"][-6:], round(float(x["r"]-0.005),4)) for x in sorted(lst,key=lambda z:-z["r"])]}')
n_never = sum(1 for x in ev22 if sel_cnt[id(x)] == 0)
print(f'2022 candidates never selected in {NSEED} seeds: {n_never}/{len(ev22)}; '
      f'mean sel_prob={np.mean([sel_cnt[id(x)]/NSEED for x in ev22]):.4f} (=3 taken/{len(ev22)} candidates)')
rs22 = np.array([x['r'] - 0.005 for x in ev22])
print(f'2022 all-candidate net @0.5%: n={len(rs22)} mean={rs22.mean():.4f} med={np.median(rs22):.4f} '
      f'p10={np.percentile(rs22,10):.4f} p90={np.percentile(rs22,90):.4f} max={rs22.max():.4f} min={rs22.min():.4f} '
      f'hit={(rs22>0).mean():.3f} sd={rs22.std(ddof=1):.4f}')
for lab in ('selected', 'unselected', 'blocked', 'sameday_loser'):
    a = np.array(pool[lab])
    print(f'POOL {lab}: per_seed={len(a)/NSEED:.2f} mean={a.mean():.4f} med={np.median(a):.4f} '
          f'p10={np.percentile(a,10):.4f} p90={np.percentile(a,90):.4f} max={a.max():.4f} min={a.min():.4f} hit={(a>0).mean():.3f}')

# weekly log contributions 2022
bywk22 = _dd(list)
for x in ev22:
    bywk22[wk_of(x['date'])].append(x)
for wk in sorted(bywk22):
    lst = bywk22[wk]; rs = np.array([x['r'] - 0.005 for x in lst])
    print(f'WEEK {wk} n={len(lst)} days={len(set(x["date"] for x in lst))} mean={rs.mean():.4f} '
          f'med={np.median(rs):.4f} max={rs.max():.4f} min={rs.min():.4f} log_contrib={np.log1p(rs.mean()):.4f} '
          f'blocked_events={sum(1 for x in lst if x["date"] not in taken_day_set)}/{len(lst)}')

# counterfactuals, 3 costs
def wk_term(evs, cost, agg='mean'):
    bw = _dd(list)
    for x in evs:
        bw[wk_of(x['date'])].append(x['r'] - cost)
    t = 1.0
    for wk in sorted(bw):
        t *= 1 + (np.mean(bw[wk]) if agg == 'mean' else np.median(bw[wk]))
    return float(t)

xmax = max(ev22, key=lambda x: x['r'])
print(f'2022 max single net @0.5%: {xmax["sym"][-6:]} {xmax["date"]} net={xmax["r"]-0.005:.4f} '
      f'(same-day k={len(byday22[xmax["date"]])}, sel_prob_emp={sel_cnt[id(xmax)]/NSEED:.3f})')
for cost in (0.0025, 0.005, 0.01):
    daymean = float(np.prod([1 + np.mean([x['f'] * (x['r'] - cost) for x in byday22[d]])
                             for d in sorted(taken_day_set)]))
    best = float(np.prod([1 + max(byday22[d], key=lambda z: z['r'])['f'] *
                          (max(byday22[d], key=lambda z: z['r'])['r'] - cost) for d in sorted(taken_day_set)]))
    worst = float(np.prod([1 + min(byday22[d], key=lambda z: z['r'])['f'] *
                           (min(byday22[d], key=lambda z: z['r'])['r'] - cost) for d in sorted(taken_day_set)]))
    f30 = np.array([np.prod([1 + x['f'] * (x['r'] - cost) for x in tk if x['yr'] == 2022]) for tk in TAKEN30])
    print(f'CF cost {cost*100:.2f}%: weekly_mean={wk_term(ev22,cost):.4f} '
          f'mean_ex_blocked={wk_term([x for x in ev22 if x["date"] in taken_day_set],cost):.4f} '
          f'weekly_median={wk_term(ev22,cost,"median"):.4f} '
          f'mean_leave_max_out={wk_term([x for x in ev22 if x is not xmax],cost):.4f} '
          f'mean_ex_max_day={wk_term([x for x in ev22 if x["date"]!=xmax["date"]],cost):.4f} '
          f'daymean_slot_f={daymean:.4f} best_pick={best:.4f} worst_pick={worst:.4f} '
          f'fixed_median30={np.median(f30):.4f} fixed_p90_30={np.percentile(f30,90):.4f}')

# log-gap attribution @0.5%
lm = np.log(wk_term(ev22, 0.005))
lex = np.log(wk_term([x for x in ev22 if x['date'] in taken_day_set], 0.005))
ldm = np.log(float(np.prod([1 + np.mean([x['f'] * (x['r'] - 0.005) for x in byday22[d]])
                            for d in sorted(taken_day_set)])))
lmed = np.log(float(np.median(_fixed22_30))); lexp = np.log(float(terms22.mean()))
print(f'LOG @0.5%: mean={lm:.4f} ex_blocked={lex:.4f} daymean_slot_f={ldm:.4f} '
      f'fixed_median30={lmed:.4f} fixed_mean3000={lexp:.4f}')
print(f'LOG GAP vs median30={lm-lmed:.4f}: blocked_booking={lm-lex:.4f} ({100*(lm-lex)/(lm-lmed):.1f}%) '
      f'lot_f={lex-ldm:.4f} ({100*(lex-ldm)/(lm-lmed):.1f}%) '
      f'sameday_mean_vs_median_pick={ldm-lmed:.4f} ({100*(ldm-lmed)/(lm-lmed):.1f}%)')
print(f'LOG GAP vs expected3000={lm-lexp:.4f}: blocked_booking={lm-lex:.4f} ({100*(lm-lex)/(lm-lexp):.1f}%) '
      f'lot_f={lex-ldm:.4f} ({100*(lex-ldm)/(lm-lexp):.1f}%) '
      f'sameday_mean_vs_expected_pick={ldm-lexp:.4f} ({100*(ldm-lexp)/(lm-lexp):.1f}%)')
print('\nformal_pass=0 (548 2022 distortion-source audit; no five-line/split-half '
      'new claim, no new candidate, 62/548/632/W4 states unchanged)')
