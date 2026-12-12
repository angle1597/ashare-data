#!/usr/bin/env python3
"""929 冷门池 最近财报不亏过滤前后对比,含退市样本,两段分开.

Base = 913 cold engine verbatim (mask[t-1] candidates, gate above[t] same-day
close, 8 slots hold 10d, entry t close, exit deducts roundtrip cost, 30 seeds;
anchor terminal@0.5% median 2.5349 / 675 trades).
Variant = same engine + epsTTM>=0 filter at signal day t-1 (919 caliber:
fin_bs epsTTM PIT grid pubDate<=signal day latest; epsTTM<0 removed,
no record kept). One pre-specified filter variant, trials=1, no search.
Windows: full 2021-01-04..2026-11-30; segments 2021-23 / 2024-26 run as
independent restarts (capital reset, no carryover holdings) AND full-curve
split reported for cross-check. Delisted: panel v2 keeps names whose last
traded day < window end; counts reported, exit mechanics noted.
Paper only.
"""
import os, warnings, hashlib
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for f in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz', 'data/fin_bs.csv.gz'):
    p = f'{BASE}/{f}'
    print(f'MANIFEST929 {f} sha256={hashlib.sha256(open(p,"rb").read()).hexdigest()} bytes={os.path.getsize(p)}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL929 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())}')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
COSTS = np.array([0.0025, 0.005, 0.01])
print(f'WINDOW929 S={days[S]} E={days[E]} trading_days={E-S+1}')

traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0., R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2); off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(off60) <= 0.2) & (pct(amt20) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
ma20 = np.full(T, np.nan); _cs = np.cumsum(lvl)
ma20[19:] = (_cs[19:] - np.concatenate([[0], _cs[:-20]]))/20
above = lvl > ma20

# ---- epsTTM PIT grid (919 verbatim) ----
fin = pd.read_csv(f'{BASE}/data/fin_bs.csv.gz', dtype=str, keep_default_na=False)
fin['code6'] = fin['code'].str.replace('.', '', regex=False).str[-6:]
codes = {s[-6:]: i for i, s in enumerate(syms)}
fin['si'] = fin['code6'].map(codes)
fin = fin[fin['si'].notna()].copy()
fin['epsTTM'] = pd.to_numeric(fin['epsTTM'], errors='coerce')
day_ord = np.array([pd.Timestamp(x).toordinal() for x in days])
dord = np.array([pd.Timestamp(x).toordinal() for x in fin['pubDate']])
sord = np.array([pd.Timestamp(x).toordinal() for x in fin['statDate']])
eff = np.searchsorted(day_ord, dord, side='left')
si = fin['si'].to_numpy(dtype=int); val = fin['epsTTM'].to_numpy(dtype=float)
ok = eff < T
eff, si, val, sord = eff[ok], si[ok], val[ok], sord[ok]
order = np.lexsort((sord, eff))
EPS = np.full((T, N), np.nan); has = np.zeros((T, N), bool)
EPS[eff[order], si[order]] = val[order]; has[eff[order], si[order]] = True
for t in range(1, T):
    miss = ~has[t]; EPS[t, miss] = EPS[t-1, miss]; has[t, miss] = has[t-1, miss]
keep = (EPS >= 0) | (~np.isfinite(EPS))  # epsTTM<0 removed, no record kept
mask_eps = mask & keep
sig = np.arange(S, E)
pre_n = int(mask[sig].sum()); post_n = int(mask_eps[sig].sum())
print(f'EPS929 signal_mask_cells pre={pre_n} post={post_n} removed={pre_n-post_n} '
      f'removed_share={(pre_n-post_n)/pre_n:.4f} eps_missing_share={float((~np.isfinite(EPS[sig][mask[sig]])).mean()):.4f} '
      f'(919载 pre=8425 removed=3148 share=0.3736)')
assert pre_n == 8425 and pre_n - post_n == 3148

# ---- delisted / stopped names in panel ----
last_traded = np.full(N, -1)
for i in range(N):
    w = np.where(traded[:, i])[0]
    if len(w): last_traded[i] = w[-1]
delist_by_E = (last_traded >= 0) & (last_traded < E)   # traded in panel, stops before window end
never_traded = last_traded < 0                          # in universe list, no trades in panel span
print(f'DELIST929 panel_N={N} never_traded_in_panel={int(never_traded.sum())} '
      f'stopped_before_E({days[E]})={int(delist_by_E.sum())} '
      f'stopped_before_panel_end({days[-1]})={int(((last_traded>=0)&(last_traded<T-1)).sum())} '
      f'by_year=' + '/'.join(f'{y}:{int((delist_by_E&(np.array([int(days[max(x,0)][:4]) for x in last_traded])==y)).sum())}' for y in range(2020, 2027)))
# candidate slots (signal day) involving names that later stop before E
for tag, mk in (('base', mask), ('eps', mask_eps)):
    cells = mk[sig]; dl = cells & delist_by_E[None, :]
    print(f'DELIST929 {tag} signal_cells={int(cells.sum())} delist_later_cells={int(dl.sum())} '
          f'share={dl.sum()/max(cells.sum(),1):.4f} distinct_delist_later={int((dl.sum(0)>0).sum())}')
removed_cells = mask[sig] & ~keep[sig]
print(f'DELIST929 removed_cells={int(removed_cells.sum())} removed_delist_later={int((removed_cells & delist_by_E[None,:]).sum())} '
      f'share_of_removed={float((removed_cells & delist_by_E[None,:]).sum()/removed_cells.sum()):.4f}')

def make_cands(mk, s, e):
    cands = {}; pool = {}
    for t in range(s, e):
        if above[t]:
            idx = np.where(mk[t-1] & traded[t] & ~luS[t] & elig[t])[0]
            pool[t] = idx
            if len(idx): cands[t] = idx
    return cands, pool

def cold_track(mk, s, e, nsim=30):
    cands, pool = make_cands(mk, s, e)
    fin = np.zeros((nsim, 3)); curves = []; ntrs = []; trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, 3), 1/8); hold = [-1]*8
        ent = [0]*8; exd = [0]*8; eq = np.zeros((e-s+1, 3)); ntr = 0
        for t in range(s, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    cap[j] *= (P[t, i]/P[ent[j], i]-COSTS); hold[j] = -1; ntr += 1
                    trades.append(dict(seed=k, idx=int(i), entry=ent[j], exd=exd[j], exit=t))
            if t < e and t in cands:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    cl = [i for i in cands[t] if i not in set(h for h in hold if h >= 0)]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10
            v = cap.copy()
            for j in range(8):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-s] = v.sum(0)
        fin[k] = eq[-1]; curves.append(eq); ntrs.append(ntr)
    return fin, np.array(curves), ntrs, trades, pool

def weekly(curve_med, s, e):
    # last trading day of each ISO week within [s,e]; simple returns
    idx = []
    for t in range(s, e+1):
        if t == e or pd.Timestamp(days[t]).isocalendar()[:2] != pd.Timestamp(days[t+1]).isocalendar()[:2]:
            idx.append(t-s)
    vals = curve_med[idx]
    rets = vals[1:]/vals[:-1]-1
    return np.array([days[s+i] for i in idx[1:]]), rets

def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean()/(x.std(ddof=1)/np.sqrt(len(x)))) if len(x) > 1 and x.std(ddof=1) > 0 else float('nan')

def report(tag, mk, s, e):
    fin, cur, ntr, trades, pool = cold_track(mk, s, e)
    med_curve = np.median(cur[:, :, 1], axis=0)
    mdd = float((med_curve/np.maximum.accumulate(med_curve)-1).min())
    pool_pos = [t for t in pool if len(pool[t]) > 0]
    dl_tr = [x for x in trades if delist_by_E[x['idx']]]
    stop_in_hold = [x for x in trades if last_traded[x['idx']] < x['exit']]
    forced = [x for x in trades if x['exit'] == e and x['exd'] <= e and not (traded[e, x['idx']] and not dnS[e, x['idx']])]
    delayed = [x for x in trades if x['exit'] > x['exd']]
    ret05 = np.array([P[x['exit'], x['idx']]/P[x['entry'], x['idx']]-1-0.005 for x in trades])
    wk_days, wk = weekly(med_curve, s, e)
    roll = med_curve[252:]/med_curve[:-252]-1 if len(med_curve) > 252 else np.array([])
    print(f'RES929 {tag} window={days[s]}..{days[e]} '
          f'term_c025_med={np.median(fin[:,0]):.4f} term_c05_med={np.median(fin[:,1]):.4f} '
          f'term_c05_p10={np.percentile(fin[:,1],10):.4f} term_c05_p90={np.percentile(fin[:,1],90):.4f} '
          f'term_c10_med={np.median(fin[:,2]):.4f} mdd_medcurve={mdd:.4f} '
          f'ntr_med={np.median(ntr):.0f} ntr_min={min(ntr)} ntr_max={max(ntr)} '
          f'pool_pos_days={len(pool_pos)} pool_slots={int(sum(len(pool[t]) for t in pool))} '
          f'pool_mean_pos={np.mean([len(pool[t]) for t in pool_pos]) if pool_pos else float("nan"):.3f}')
    print(f'TRADE929 {tag} seedpool={len(trades)} ret05_mean={ret05.mean():.6f} ret05_med={np.median(ret05):.6f} '
          f'win={float((ret05>0).mean()):.4f} delist_later_trades={len(dl_tr)} '
          f'delist_later_share={len(dl_tr)/max(len(trades),1):.4f} '
          f'stop_before_exit={len(stop_in_hold)} delayed_exit={len(delayed)} forced_at_E={len(forced)} '
          f'weekly_n={len(wk)} weekly_mean={wk.mean():.6f} weekly_t={tstat(wk):.3f} '
          f'roll252_med={np.median(roll) if len(roll) else float("nan"):.4f} '
          f'roll252_p10={np.percentile(roll,10) if len(roll) else float("nan"):.4f} '
          f'roll252_min={roll.min() if len(roll) else float("nan"):.4f}')
    return dict(fin=fin, cur=cur, med_curve=med_curve, ntr=ntr, trades=trades,
                wk_days=wk_days, wk=wk, mdd=mdd, s=s, e=e)

res = {}
for wtag, s, e in (('FULL', S, E),
                   ('SEG2123', S, didx['2023-12-29']),
                   ('SEG2426', didx['2024-01-02'], E)):
    for vtag, mk in (('base', mask), ('eps', mask_eps)):
        res[(wtag, vtag)] = report(f'{wtag}_{vtag}', mk, s, e)

# anchors
fb = res[('FULL', 'base')]
print(f'ANCHOR929 base_full term_c05_med={np.median(fb["fin"][:,1]):.4f} ntr_med={np.median(fb["ntr"]):.0f} (913载2.5349/675)')
assert f'{np.median(fb["fin"][:,1]):.4f}' == '2.5349' and np.median(fb['ntr']) == 675

# paired seed diffs + weekly diff t (eps - base), per window
for wtag in ('FULL', 'SEG2123', 'SEG2426'):
    a, c = res[(wtag, 'base')], res[(wtag, 'eps')]
    for ci, cl in ((0, 'c025'), (1, 'c05'), (2, 'c10')):
        diff = c['fin'][:, ci] - a['fin'][:, ci]
        ratio = c['fin'][:, ci]/a['fin'][:, ci]
        print(f'DIFF929 {wtag} {cl} eps_med={np.median(c["fin"][:,ci]):.4f} base_med={np.median(a["fin"][:,ci]):.4f} '
              f'med_diff={np.median(c["fin"][:,ci])-np.median(a["fin"][:,ci]):.4f} '
              f'paired_diff_med={np.median(diff):.4f} paired_ratio_med={np.median(ratio):.4f} '
              f'eps_gt_base_seeds={int((diff>0).sum())}/30')
    assert list(a['wk_days']) == list(c['wk_days'])
    wd = c['wk'] - a['wk']
    print(f'DIFF929 {wtag} weekly_diff_n={len(wd)} weekly_diff_mean={wd.mean():.6f} weekly_diff_t={tstat(wd):.3f} '
          f'base_weekly_t={tstat(a["wk"]):.3f} eps_weekly_t={tstat(c["wk"]):.3f}')

# full-curve split + yearly (median curve, 0.5%)
for vtag in ('base', 'eps'):
    r = res[('FULL', vtag)]; mc = r['med_curve']; dts = days[S:E+1]
    i23 = max(i for i, x in enumerate(dts) if x <= '2023-12-29')
    i24 = min(i for i, x in enumerate(dts) if x >= '2024-01-02')
    yr = {}
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if x[:4] == str(y)]
        yr[y] = round(float(mc[idx[-1]]/(mc[idx[0]-1] if idx[0] > 0 else 1.0)-1), 4)
    print(f'SPLIT929 {vtag} fullcurve_seg2123={mc[i23]/mc[0]:.4f} fullcurve_seg2426={mc[-1]/mc[i24-1]:.4f} yr_ret={yr}')

print('TRIALS929 trials=1 一个预设过滤变体(epsTTM>=0,信号日t-1)对913原样;无参数搜索;两段独立重启+全程曲线拆分双报')
print('NOTE929 paper only;门above[t]同日收盘口径(已知错位,lag1差未核实);入场t收盘/持10日/顺延至可卖或窗末强制,'
      'Rc口径|R|>0.25置0,退市/停牌持仓按前填价在窗末强制离场(最后价,退市整理期跌幅可能未全计,乐观偏差未核实);'
      'eps无记录保留(缺失占比见EPS929);seed池化笔非独立;滑点未核实;2026截至2026-11-30')
print('DONE929')
