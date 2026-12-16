"""5052 548 blocking-booking yearly audit (cont. 5047).

Question: is holding-blocked full-position booking in the weekly-mean
caliber a 2022-only artifact or a generic weekly-mean pathology?
Engine/helpers/anchors/CTX below are verbatim from 5047 (frozen 548
engine, SHA gates, single-slot basket free=ex, same-day rng pick 1,
weekly-mean = mean(r-cost) per entry ISO week compounded full capital).
Definitions unchanged: a candidate is BLOCKED iff its entry day is not a
single-slot taken day (taken days are seed-independent: ex=en+4 for all
153 events, so free depends only on taken entry days); blocked booking
log = log(weekly-mean) - log(weekly-mean ex-blocked events), attribution
vs fixed expected (3000-seed mean) and vs fixed median30, as in 5047.
New here: same audit per entry year 2021-2026 (2022 = control, anchors
asserted vs 5047) + full-period totals. Audit only, no candidate-state
change, formal_pass=0.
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


# ---- helpers/anchors/CTX verbatim from 5047 ----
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


# ---- 5052 yearly blocking audit (definitions as 5047, extended per year) ----
def wk_term(evs, cost, agg='mean'):
    bw = _dd(list)
    for x in evs:
        bw[wk_of(x['date'])].append(x['r'] - cost)
    t = 1.0
    for wk in sorted(bw):
        t *= 1 + (np.mean(bw[wk]) if agg == 'mean' else np.median(bw[wk]))
    return float(t)

NSEED = 3000
TAKEN3000 = [basket548(sd)[1] for sd in range(NSEED)]
taken_day_set = set(x['date'] for x in TAKEN3000[0])
assert all(set(x['date'] for x in tk) == taken_day_set for tk in TAKEN3000), \
    'taken days seed-dependent: STOP (5047 determinism broken)'
print(f'\nTAKEN DAYS deterministic over {NSEED} seeds: {len(taken_day_set)} days '
      f'{sorted(taken_day_set)}')
sel_cnt = _Counter()
for tk in TAKEN3000:
    for x in tk:
        sel_cnt[id(x)] += 1
iso_mismatch = [(x['date'], wk_of(x['date'])) for x in ev548 if wk_of(x['date'])[0] != x['yr']]
print(f'ISO-year != entry-year events: {len(iso_mismatch)} {iso_mismatch} '
      f'(yearly audit groups events by entry year yr as 5047; weekly term from that event set)')

def year_audit(evs, lab):
    byday = _dd(list)
    for x in evs:
        byday[x['date']].append(x)
    taken_days = sorted(d for d in byday if d in taken_day_set)
    blocked_days = sorted(d for d in byday if d not in taken_day_set)
    blocked = [x for x in evs if x['date'] not in taken_day_set]
    taken_cands = [x for x in evs if x['date'] in taken_day_set]
    n_taken = len(taken_days)  # one pick per taken day
    probs = np.array([sel_cnt[id(x)] / NSEED for x in evs])
    theory = _Counter(round(1.0 / len(byday[x['date']]), 4) if x['date'] in taken_day_set else 0.0
                       for x in evs)
    bnet = np.array([x['r'] - 0.005 for x in blocked])
    anet = np.array([x['r'] - 0.005 for x in evs])
    print(f'YEARBLK {lab}: events={len(evs)} entry_days={len(byday)} taken_days={n_taken} '
          f'blocked_days={len(blocked_days)} taken_cands_on_taken_days={len(taken_cands)} '
          f'blocked_cands={len(blocked)} blocked_share={len(blocked)/len(evs):.4f} '
          f'sameday_loser_slots={len(taken_cands)-n_taken} '
          f'never_selected={int((probs==0).sum())}/{len(evs)} '
          f'mean_sel_prob={probs.mean():.4f} (=taken {n_taken}/events {len(evs)}) '
          f'prob0_share={(probs==0).mean():.4f} sel_prob_theory_dist={sorted(theory.items())}')
    print(f'YEARBLK {lab} taken_days_list={taken_days}')
    print(f'YEARBLK {lab} blocked_days_list={[(d, len(byday[d])) for d in blocked_days]}')
    if len(blocked):
        print(f'YEARBLK {lab} blocked_net@0.5% (unique cands; identical every seed): '
              f'n={len(bnet)} mean={bnet.mean():.4f} med={np.median(bnet):.4f} '
              f'min={bnet.min():.4f} max={bnet.max():.4f} hit={(bnet>0).mean():.3f} | '
              f'all_net mean={anet.mean():.4f} med={np.median(anet):.4f} hit={(anet>0).mean():.3f}')
    else:
        print(f'YEARBLK {lab} blocked_net@0.5%: none | all_net mean={anet.mean():.4f} '
              f'med={np.median(anet):.4f} hit={(anet>0).mean():.3f}')
    # weeks: fully-blocked / mixed / clean, log contributions @0.5%
    bywk = _dd(list)
    for x in evs:
        bywk[wk_of(x['date'])].append(x)
    wk_rows = []
    for wk in sorted(bywk):
        lst = bywk[wk]
        nb = sum(1 for x in lst if x['date'] not in taken_day_set)
        kind = 'fully_blocked' if nb == len(lst) else ('mixed' if nb else 'clean')
        lc = float(np.log1p(np.mean([x['r'] - 0.005 for x in lst])))
        wk_rows.append((wk, kind, len(lst), nb, lc))
    tot_log = sum(r[4] for r in wk_rows)
    fb = [r for r in wk_rows if r[1] == 'fully_blocked']
    mx = [r for r in wk_rows if r[1] == 'mixed']
    fb_log = sum(r[4] for r in fb)
    share = fb_log / tot_log if tot_log > 0 else float('nan')
    print(f'YEARWK {lab}: active_wks={len(wk_rows)} fully_blocked_wks={len(fb)} mixed_wks={len(mx)} '
          f'clean_wks={len(wk_rows)-len(fb)-len(mx)} blocked_events_in_mixed={sum(r[3] for r in mx)} '
          f'total_log@0.5%={tot_log:.4f} fully_blocked_log={fb_log:.4f} '
          f'fully_blocked_log_share={share:.4f} (nan if total_log<=0)')
    print(f'YEARWK {lab} fully_blocked_detail={[(r[0], r[2], round(r[4],4)) for r in fb]} '
          f'mixed_detail={[(r[0], r[2], r[3], round(r[4],4)) for r in mx]}')
    # counterfactuals, 3 costs (5047 definitions)
    yrs_in = set(x['yr'] for x in evs)
    for cost in (0.0025, 0.005, 0.01):
        daymean = float(np.prod([1 + np.mean([x['f'] * (x['r'] - cost) for x in byday[d]])
                                 for d in taken_days])) if taken_days else 1.0
        f30 = np.array([np.prod([1 + x['f'] * (x['r'] - cost) for x in tk if x['yr'] in yrs_in])
                        for tk in TAKEN30])
        f3000 = np.array([np.prod([1 + x['f'] * (x['r'] - cost) for x in tk if x['yr'] in yrs_in])
                          for tk in TAKEN3000])
        print(f'YEARCF {lab} cost {cost*100:.2f}%: weekly_mean={wk_term(evs,cost):.4f} '
              f'mean_ex_blocked={wk_term(taken_cands,cost):.4f} daymean_slot_f={daymean:.4f} '
              f'fixed_median30={np.median(f30):.4f} fixed_mean3000={f3000.mean():.4f} '
              f'fixed_median3000={np.median(f3000):.4f} fixed_p10_3000={np.percentile(f3000,10):.4f} '
              f'fixed_p90_3000={np.percentile(f3000,90):.4f}')
    # log-gap attribution @0.5% (5047)
    lm = np.log(wk_term(evs, 0.005))
    lex = np.log(wk_term(taken_cands, 0.005))
    ldm = np.log(float(np.prod([1 + np.mean([x['f'] * (x['r'] - 0.005) for x in byday[d]])
                                for d in taken_days]))) if taken_days else 0.0
    f30 = np.array([np.prod([1 + x['f'] * (x['r'] - 0.005) for x in tk if x['yr'] in yrs_in])
                    for tk in TAKEN30])
    f3000 = np.array([np.prod([1 + x['f'] * (x['r'] - 0.005) for x in tk if x['yr'] in yrs_in])
                      for tk in TAKEN3000])
    lmed, lexp = np.log(float(np.median(f30))), np.log(float(f3000.mean()))
    def att(den_lab, den):
        gap = lm - den
        if gap <= 0:
            return (f'vs {den_lab}: gap={gap:.4f} <=0, shares undefined '
                    f'(weekly-mean does not overstate on this basis)')
        return (f'vs {den_lab}: gap={gap:.4f} blocked_booking={lm-lex:.4f} '
                f'({100*(lm-lex)/gap:.1f}%) lot_f={lex-ldm:.4f} ({100*(lex-ldm)/gap:.1f}%) '
                f'sameday_residual={ldm-den:.4f} ({100*(ldm-den)/gap:.1f}%)')
    print(f'YEARLOG {lab} @0.5%: mean={lm:.4f} ex_blocked={lex:.4f} daymean_slot_f={ldm:.4f} '
          f'fixed_median30={lmed:.4f} fixed_mean3000={lexp:.4f}')
    print(f'YEARLOG {lab} {att("expected3000", lexp)}')
    print(f'YEARLOG {lab} {att("median30", lmed)}')
    return dict(events=len(evs), blocked=len(blocked), taken=n_taken,
                mean_sel=float(probs.mean()), fb_wks=len(fb), fb_log=fb_log,
                tot_log=tot_log, lm=float(lm), lex=float(lex), lexp=float(lexp))

res = {}
for y in range(2021, 2027):
    res[y] = year_audit([x for x in ev548 if x['yr'] == y], str(y))
res['FULL'] = year_audit(ev548, 'FULL2021-2026')

# 2022 control anchors vs 5047
assert res[2022]['blocked'] == 22 and res[2022]['events'] == 26
assert round(res[2022]['mean_sel'], 4) == 0.1154
assert round(float(np.exp(res[2022]['lm'])), 4) == 1.5370
assert round(100 * (res[2022]['lm'] - res[2022]['lex']) / (res[2022]['lm'] - res[2022]['lexp']), 1) == 87.8
assert res[2022]['fb_wks'] == 2 and round(res[2022]['fb_log'], 4) == 0.1381
assert round(float(np.exp(res['FULL']['lm'])), 4) == 3.2647
print('2022 CONTROL ANCHORS vs 5047 PASSED (blocked 22/26, mean_sel 0.1154, '
      'weekly-mean 1.5370, blocked log share vs expected 87.8%, fully-blocked wks 2 log 0.1381)')
print('\nformal_pass=0 (548 blocking-booking yearly audit; no five-line/split-half '
      'new claim, no new candidate, 62/548/632/W4 states unchanged)')
