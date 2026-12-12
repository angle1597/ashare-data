#!/usr/bin/env python3
"""824 W4 big-k single-day pool composition. Paper only, descriptive, no new candidate.

Premise check vs 819 original: on 2026-07-13 wide k=10 in ALL four wide
cells (center k=4); -9.49% in 819 is the W29 week (2026-07-13..07-17)
wide-4 group-median event gross mean, NOT the 2026-07-13 single-day pool.
This item recomputes that single day and lists every historical big-k day.

Frozen definitions copied from 819 run.py (799/804/809/814/819 cells):
center (0.960,0.970,rp60<=0.50); wide1 (0.952,0.976,0.50) is the primary
k definition here (widest low edge, same rp cap as center, so center is a
strict subset); wide2/3/4 only counted for the k>=8 day-count cross-check.
Signal: prior day limit-up R>=9.5%, no limit-up at t-2, main board,
point-in-time isST excluded at t-1, prior close>=3, rp60 cap, entry-day
open / prior close in [lo,hi]. Event gross return = buy at entry open,
sell at next-day close (T+1; suspension / limit-down close deferred,
768/819 exit_day), no cost, no lot rounding -- same as 819 ev_list.
Landing bins copied from 819: [0.952,0.956) [0.956,0.960) [0.960,0.965)
[0.965,0.970] (0.970,0.976].
Ordinary day = wide1 signal day with 1<=k<8. k>=8 threshold is given by
the task, not selected here; no parameter scan, no candidate.
Data cache_full5_v2 + bs_aligned_v2; W4_DATA_DIR overrides base dir.
"""
import os, json, warnings, hashlib
warnings.filterwarnings('ignore')
import numpy as np
from datetime import date

BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for rel in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    p = f'{BASE}/{rel}'
    print(f'INPUT824 {rel} sha256={hashlib.sha256(open(p,"rb").read()).hexdigest()[:16]} bytes={os.path.getsize(p)}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L = (d[k].astype(float) for k in 'OCHL')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'DATA824 cache {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
yrs = np.array([int(x[:4]) for x in days]); didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
print(f'WINDOW824 entry_loop t in [{S+1},{E}) first={days[S+1]} last={days[E-1]} trading_days={E-S-1} (819 loop verbatim)')
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf-L60)/(H60-L60)
CAP = 10_000.0
CELLS = [('center',0.960,0.970,0.50),('wide1',0.952,0.976,0.50),
         ('wide2',0.960,0.976,0.50),('wide3',0.952,0.976,0.55),('wide4',0.956,0.976,0.55)]
print(f'CELLS824 fixed_from_819={CELLS} primary_k=wide1 (no grid rescan)')

_exit = {}
def exit_day(en, i):
    key = (en, i)
    if key in _exit: return _exit[key]
    x = en+1
    while x < T and (not np.isfinite(C[x,i]) or (valid[x,i] and R[x,i] <= -0.095)):
        x += 1
    res = x if x < T and np.isfinite(C[x,i]) else None
    _exit[key] = res; return res

def lot_frac(price):
    if not np.isfinite(price) or price <= 0: return 0.0
    sh = int(CAP//(price*100))*100
    return sh*price/CAP if sh > 0 else 0.0

cand = {0.50:{}, 0.55:{}}
funnel = dict(base=0, rp50=0, rp55=0)
for t in range(S+1, E):
    base = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1])
    idx = np.where(base)[0]; funnel['base'] += len(idx)
    if len(idx):
        op = O[t, idx]/Cf[t-1, idx]
        for rp in (0.50, 0.55):
            m = rp60[t-1, idx] <= rp
            funnel[f'rp{int(rp*100)}'] += int(m.sum())
            if m.any(): cand[rp][t] = (idx[m], op[m])
print(f'FUNNEL824 prior_LU_noLU_t2_main_nonST_price3={funnel["base"]} rp60<=0.50={funnel["rp50"]} rp60<=0.55={funnel["rp55"]}')

def build(lo, hi, rp):
    sig = {}
    for t, (idx, op) in cand[rp].items():
        keep = idx[(op >= lo) & (op <= hi)]
        if len(keep): sig[t] = [int(i) for i in keep]
    return sig

sigs = {tag: build(lo, hi, rp) for tag, lo, hi, rp in CELLS}
for tag, lo, hi, rp in CELLS:
    ks = np.array([len(v) for v in sigs[tag].values()])
    print(f'SIG824 {tag} signals={ks.sum()} signal_days={len(ks)} max_k={ks.max()} '
          f'days_kge8={int((ks>=8).sum())} sig_on_kge8={int(ks[ks>=8].sum())} '
          f'k_2026-07-13={len(sigs[tag].get(didx["2026-07-13"],[]))}')

# ---- portfolio anchors (center + wide1 only; 819 engine verbatim) ----
def run(sig, cost, seeds=range(30)):
    out = []
    for sd in seeds:
        rng = np.random.default_rng(sd); tl = []; free = S
        for en in sorted(sig):
            if en < S or en >= E or en < free: continue
            idx = [i for i in sig[en] if np.isfinite(O[en,i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        trades, free2 = [], S
        for en, x, i in tl:
            if en < free2: continue
            bp = O[en,i]; f = lot_frac(bp)
            if f <= 0: continue
            trades.append(dict(en=en, r=float(C[x,i]/bp-1), f=float(f), yr=int(yrs[en])))
            free2 = x+1
        eq, curve = 1.0, [1.0]
        for tr in trades:
            eq *= 1+tr['f']*(tr['r']-cost); curve.append(eq)
        out.append(dict(term=eq, trades=trades, curve=curve))
    return out

def summ(runs, cost):
    terms = np.array([r['term'] for r in runs])
    dds = []
    for r in runs:
        cv = np.array(r['curve']); dds.append(float(np.min(cv/np.maximum.accumulate(cv)-1)))
    seg = {}
    for nm, m in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
        seg[nm] = float(np.nanmedian([float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if m(t['yr'])] or [np.nan])) for r in runs]))
    yr = {}
    for y in range(2021, 2027):
        vals = [float(np.prod([1+t['f']*(t['r']-cost) for t in r['trades'] if t['yr'] == y] or [np.nan])) for r in runs]
        yr[y] = None if np.all(np.isnan(vals)) else round(float(np.nanmedian(vals)), 4)
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms,10)),
                p90=float(np.percentile(terms,90)), dd_med=float(np.median(dds)),
                seg=seg, yr=yr, ntr=int(np.median([len(r['trades']) for r in runs])))

for tag in ('center','wide1'):
    for cost in (0.0025, 0.005, 0.01):
        s = summ(run(sigs[tag], cost), cost)
        print(f"COST824 {tag} cost={cost:.3%} med={s['med']:.4f} p10={s['p10']:.4f} p90={s['p90']:.4f} "
              f"dd_median30={s['dd_med']:.4f} seg21-23={s['seg']['21-23']:.4f} seg24-26={s['seg']['24-26']:.4f} "
              f"ntr={s['ntr']} yr={json.dumps(s['yr'])}")

# ---- event layer, wide1 primary ----
BINS = [('b952_956',0.952,0.956),('b956_960',0.956,0.960),('b960_965',0.960,0.965),
        ('b965_970',0.965,0.970),('b970_976',0.970,0.976)]
def bin_of(op):
    for j,(nm,lo,hi) in enumerate(BINS):
        if j == 3 and lo <= op <= hi: return nm
        if j == 4 and lo < op <= hi: return nm
        if j < 3 and lo <= op < hi: return nm
    return 'outside'

center_set = {(t,i) for t,v in sigs['center'].items() for i in v}
day_rows, dropped = [], 0
for t in sorted(sigs['wide1']):
    evs = []
    for i in sigs['wide1'][t]:
        x = exit_day(t, i)
        if x and x > t and np.isfinite(O[t,i]):
            evs.append(dict(i=i, op=float(O[t,i]/Cf[t-1,i]), r=float(C[x,i]/O[t,i]-1),
                            cen=(t,i) in center_set, exit=days[x], deferred=int(x>t+1)))
        else:
            dropped += 1
    if not evs: continue
    r = np.array([e['r'] for e in evs]); cen = [e for e in evs if e['cen']]; ext = [e for e in evs if not e['cen']]
    bins = {nm: sum(1 for e in evs if bin_of(e['op']) == nm) for nm,_,_ in BINS}
    day_rows.append(dict(t=t, date=days[t], k=len(sigs['wide1'][t]), n=len(evs), evs=evs,
        mean=float(r.mean()), med=float(np.median(r)), win=float(np.mean(r>0)),
        cen_n=len(cen), cen_mean=float(np.mean([e['r'] for e in cen])) if cen else float('nan'),
        ext_n=len(ext), ext_mean=float(np.mean([e['r'] for e in ext])) if ext else float('nan'),
        bins=bins, op_mean=float(np.mean([e['op'] for e in evs]))))
print(f'EVENT824 wide1 signal_days={len(day_rows)} events={sum(d["n"] for d in day_rows)} dropped_no_exit={dropped}')
# center event anchor + weekly t (819 EVENT line)
cev = []
for t in sorted(sigs['center']):
    for i in sigs['center'][t]:
        x = exit_day(t, i)
        if x and x > t: cev.append((t, float(C[x,i]/O[t,i]-1)))
cr = np.array([r for _,r in cev]); wk = {}
for t, r in cev:
    y, w, _ = date.fromisoformat(days[t]).isocalendar(); wk.setdefault((y,w), []).append(r)
wm = np.array([np.mean(v) for v in wk.values()])
print(f'EVENT824 center n={len(cr)} mean={cr.mean():.4f} median={np.median(cr):.4f} win={np.mean(cr>0):.3f} '
      f'weekly_n={len(wm)} weekly_t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f}')
ew = np.array([float(np.mean(R[t, main & valid[t] & ~ISST[t-1] & (Cf[t-1] >= 3)])) for t in range(S,E)])
ewy = yrs[S:E]
print(f'EW824 mainboard_eqw term={np.prod(1+ew):.4f} seg21-23={np.prod(1+ew[ewy<=2023]):.4f} seg24-26={np.prod(1+ew[ewy>=2024]):.4f}')

big = [d for d in day_rows if d['k'] >= 8]
ordinary = [d for d in day_rows if d['k'] < 8]
print(f'BIGK824 wide1 days_kge8={len(big)} signals={sum(d["k"] for d in big)} ordinary_days={len(ordinary)} ordinary_signals={sum(d["k"] for d in ordinary)}')
for d in big:
    print(f"BIGDAY824 {d['date']} k={d['k']} pool_mean={d['mean']:.4f} pool_med={d['med']:.4f} win={d['win']:.3f} "
          f"center_n={d['cen_n']} center_mean={d['cen_mean']:.4f} extra_n={d['ext_n']} extra_mean={d['ext_mean']:.4f} "
          f"op_mean={d['op_mean']:.4f} deferred_exit_n={sum(e['deferred'] for e in d['evs'])} bins={json.dumps(d['bins'])}")

def dist(rows, label):
    m = np.array([d['mean'] for d in rows])
    evr = np.array([e['r'] for d in rows for e in d['evs']])
    cen = np.array([e['r'] for d in rows for e in d['evs'] if e['cen']])
    ext = np.array([e['r'] for d in rows for e in d['evs'] if not e['cen']])
    print(f"DIST824 {label} days={len(rows)} signals={sum(d['k'] for d in rows)} "
          f"daypool_mean_of_means={m.mean():.4f} daypool_med={np.median(m):.4f} "
          f"p10={np.percentile(m,10):.4f} p25={np.percentile(m,25):.4f} p75={np.percentile(m,75):.4f} p90={np.percentile(m,90):.4f} "
          f"min={m.min():.4f} max={m.max():.4f} share_daypool_neg={np.mean(m<0):.3f} "
          f"share_daypool_lt-5pct={np.mean(m<-0.05):.3f} share_daypool_gt5pct={np.mean(m>0.05):.3f} "
          f"event_mean={evr.mean():.4f} event_med={np.median(evr):.4f} event_win={np.mean(evr>0):.3f} "
          f"center_n={len(cen)} center_mean={cen.mean():.4f} center_win={np.mean(cen>0):.3f} "
          f"extra_n={len(ext)} extra_mean={ext.mean():.4f} extra_win={np.mean(ext>0):.3f}")
    for nm,_,_ in BINS:
        br = np.array([e['r'] for d in rows for e in d['evs'] if bin_of(e['op']) == nm])
        print(f"BIN824 {label} {nm} n={len(br)} share={len(br)/len(evr):.3f} "
              f"mean={br.mean() if len(br) else float('nan'):.4f} win={np.mean(br>0) if len(br) else float('nan'):.3f}")

dist(big, 'kge8'); dist([d for d in big if d['date']!='2026-07-13'], 'kge8_excl_20260713'); dist(ordinary, 'ordinary_k1_7')
for label, rows in [('k1',[d for d in day_rows if d['k']==1]),('k2',[d for d in day_rows if d['k']==2]),
                    ('k3_4',[d for d in day_rows if 3<=d['k']<=4]),('k5_7',[d for d in day_rows if 5<=d['k']<=7]),
                    ('kge8',big)]:
    if rows: dist(rows, label)
for y in range(2021, 2027):
    rows = [d for d in day_rows if int(d['date'][:4]) == y]
    bg = [d for d in rows if d['k'] >= 8]
    print(f"YEAR824 {y} signal_days={len(rows)} signals={sum(d['k'] for d in rows)} days_kge8={len(bg)} "
          f"bigk_dates={[d['date'][5:] for d in bg]} bigk_pool_means={[round(d['mean'],4) for d in bg]}")

# rank of 2026-07-13 among big-k days (pool mean ascending = worst first; k descending)
tgt = [d for d in big if d['date'] == '2026-07-13'][0]
by_mean = sorted(big, key=lambda d: d['mean']); by_k = sorted(big, key=lambda d: (-d['k'], d['date']))
print(f"RANK824 2026-07-13 k={tgt['k']} pool_mean={tgt['mean']:.4f} pool_med={tgt['med']:.4f} win={tgt['win']:.3f} "
      f"center_n={tgt['cen_n']} center_mean={tgt['cen_mean']:.4f} extra_n={tgt['ext_n']} extra_mean={tgt['ext_mean']:.4f} "
      f"rank_worst_poolmean={by_mean.index(tgt)+1}_of_{len(big)} rank_k_desc={by_k.index(tgt)+1}_of_{len(big)} "
      f"pctile_poolmean_among_bigk={np.mean([d['mean']<=tgt['mean'] for d in big]):.3f} "
      f"pctile_poolmean_among_all_sigdays={np.mean([d['mean']<=tgt['mean'] for d in day_rows]):.3f} "
      f"bins={json.dumps(tgt['bins'])}")
for e in sorted(tgt['evs'], key=lambda e: e['op']):
    print(f"DAY0713_824 sym={syms[e['i']]} op={e['op']:.4f} bin={bin_of(e['op'])} center={int(e['cen'])} gross_r={e['r']:.4f} exit={e['exit']}")
# 819 W29 week replication for wide1 (2026-07-13..07-17 entry days)
w29 = [d for d in day_rows if '2026-07-13' <= d['date'] <= '2026-07-17']
wr = np.array([e['r'] for d in w29 for e in d['evs']])
print(f"W29_824 wide1 entry_days={[d['date'] for d in w29]} ks={[d['k'] for d in w29]} signals={len(wr)} "
      f"week_event_mean={wr.mean():.4f} win={np.mean(wr>0):.3f} (819 wide1 W29 ev_mean_gross=-0.0931; group-median -0.0949)")
# descriptive correlation k vs day pool mean (all signal days)
kk = np.array([d['k'] for d in day_rows], float); mm = np.array([d['mean'] for d in day_rows])
def rankdata(a):
    order = np.argsort(a); ranks = np.empty(len(a), float); ranks[order] = np.arange(len(a))
    # average ties
    sa = a[order]; i = 0
    while i < len(a):
        j = i
        while j+1 < len(a) and sa[j+1] == sa[i]: j += 1
        if j > i: ranks[order[i:j+1]] = ranks[order[i:j+1]].mean()
        i = j+1
    return ranks
print(f'CORR824 pearson_k_daypoolmean={np.corrcoef(kk,mm)[0,1]:.4f} spearman={np.corrcoef(rankdata(kk),rankdata(mm))[0,1]:.4f} n_days={len(kk)}')
print('TRIALS824 cells_fixed_from_819=5 primary_k=wide1 costs_x3_center_wide1 bigk_threshold_given=8 '
      'buckets=k1/k2/k3_4/k5_7/kge8 bins_fixed_from_819=5 no_grid_rescan=1 no_parameter_selected=1 no_shuffle_this_item=1')
print('NOTE824 paper only; descriptive big-k day composition, picking any k threshold/bin/cell rule as new candidate is banned')
print('DONE824')
