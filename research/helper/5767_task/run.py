#!/usr/bin/env python3
"""5767 2026衰减归因(前置5752/5757/5601原文复算):62在2026子乘积0.9298的月份/候选量/市场状态归因,只报告不立过滤。
5752引擎与逐年逐月分解逐字保留复算;末段追加2026逐月归因:净值子乘积负对数占比(2026内)、候选量/候选均值、成交、爆发跳过、主板等权代理、5757的ret60三档(信号日,代理指数未核实)候选构成与均值。
原5752 docstring: 5752 最强候选(62冻结2.7307@0.5%)逐年与逐月(YYYY-MM)分解:亏损年月与2024-02单列。
引擎逐字复用5601前段(源自5592/5540:SHA门/窗口/8槽/爆发日>20不进槽/次日收盘买持10日/顺延/30种子),不改规则。
主口径=净值子乘积:年末/月末eq比上年末/上月末(逐种子后中位),与5601逐年同口径;辅口径=入场队列槽权对数近似exp(sum(log fac)/8)(与5751逐年同口径,两口径不可混用)及候选层入场月均值(5608口径)。
2024-02单列净值/入场队列/候选层;极端行情代理=同面板主板traded等权日均收益月累乘(非指数、未核实外部行情叙事),只描述不立过滤。formal_pass=0。"""
import datetime as dt, hashlib, math, pathlib, time
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
COSTS = (0.0025, 0.005, 0.01)
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
assert sha(DATA/'cache_full5_v2.npz') == 'd302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605'
assert sha(WORK/'bs_aligned_v2.npz') == '9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf'
print('SHA GATE PASSED v2', flush=True)
d = np.load(DATA/'cache_full5_v2.npz', allow_pickle=False)
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape; assert (T, N) == (1500, 3446)
bs = np.load(WORK/'bs_aligned_v2.npz', allow_pickle=False)
isST = bs['isST'].astype(bool); ISST = bs['isST'].astype(float)
assert list(bs['days']) == days and list(bs['syms']) == syms
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days])
s = days.index('2021-01-04'); e = days.index('2026-11-30')
print(f'v2 T={T} N={N} window {days[s]}..{days[e]}', flush=True)

# ================= 62 (verbatim 5540) =================
main = np.array([x[2:5] in ('600','601','603','605','000','001','002','003') for x in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig_base = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig_np = main & traded & (nhist >= 120) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, elig):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
def make_mask(elig):
    return elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
mask_base, mask_np = make_mask(elig_base), make_mask(elig_np)
P_coarse = np.cumprod(1+Rc, axis=0)
def cand_lists62(mask, elig, sealed_excl=True):
    out = {}
    for t in range(s, e):
        if int(mask[t-1].sum()) > 20: continue
        mm = mask[t-1] & traded[t] & elig[t]
        if sealed_excl: mm = mm & ~luS[t]
        ii = np.where(mm)[0]
        if len(ii): out[t] = ii
    return out
def pool_count(c): return sum(len(v) for v in c.values())
def exit62(t, i):
    for u in range(t+10, e+1):
        if traded[u, i] and not dnS[u, i]: return u
    return e
def run62(seed, cands, cost, force_lt3_10d=False):
    """verbatim 5540 run62; force_lt3_10d=True is diagnostic C only (non-executable)."""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e
                                           or (force_lt3_10d and Cf[ent[j], i] < 3)):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; fac = 1 + r - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac), int(t))); hold[j] = -1
        if t < e and t in cands:
            free = [j for j in range(K) if hold[j] < 0]
            held = set(h for h in hold if h >= 0)
            cl = [i for i in cands[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j] * P_coarse[t, hold[j]] / P_coarse[ent[j], hold[j]]
        eq[t-s] = v.sum()
    return eq, trades

cands_base = cand_lists62(mask_base, elig_base)
cands_np = cand_lists62(mask_np, elig_np)
# diagnostic D: noprice universe/mask/burst unchanged, drop lt3 at entry only
print(f'62 pool baseline={pool_count(cands_base)} noprice={pool_count(cands_np)}', flush=True)

# ================= 5752 yearly/monthly decomposition (appended) =================
def weekly_t(trades):
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

sealed_would = sum(int((mask_base[t-1] & traded[t] & elig_base[t] & luS[t]).sum())
                   for t in range(s, e) if int(mask_base[t-1].sum()) <= 20)
assert pool_count(cands_base) == 6258
print(f'CHECK sealed_excluded={sealed_would} pool={pool_count(cands_base)}', flush=True)

# costs / baseline
store = {}
for cost in COSTS:
    eqs, all_tr, dds = [], [], []
    for sd in range(30):
        eq, trades = run62(sd, cands_base, cost)
        eqs.append(eq); all_tr.append(trades)
        dds.append(float(np.min(eq/np.maximum.accumulate(eq)-1)))
    eqs = np.array(eqs); terms = eqs[:, -1]; store[cost] = (eqs, all_tr, terms)
    print(f'COST {cost:.4f} term_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} '
          f'p90={np.percentile(terms,90):.4f} dd_med={np.median(dds):.4f} '
          f'dd_p10={np.percentile(dds,10):.4f} dd_p90={np.percentile(dds,90):.4f} '
          f'trades_med={np.median([len(t) for t in all_tr]):.0f}', flush=True)
eqs, all_tr, terms = store[0.005]
assert abs(float(np.median(terms)) - 2.7307) < 5e-5
print('ASSERT reproduce_62_frozen_med@0.5%=2.7307 OK', flush=True)
ms = int(np.argsort(terms)[15]); nw, wt = weekly_t([(en, fac) for en, i, fac, ex in all_tr[ms]])
print(f'WEEKLY median_seed={ms} weeks={nw} weekly_t={wt:.2f}', flush=True)
for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    vals = [math.exp(sum(math.log(fac)/8 for en, i, fac, ex in tr if cond(yrs[en]))) for tr in all_tr]
    print(f'SEGMENT {nm} slotlog_med={np.median(vals):.4f}', flush=True)
ye23 = max(t for t in range(s, e+1) if yrs[t] == 2023)
print(f'SEGMENT navratio 21-23_med={np.median(eqs[:, ye23-s]):.4f} '
      f'24-26_med={np.median(terms/eqs[:, ye23-s]):.4f}', flush=True)

ym_of = lambda t: days[t][:7]
# main-board EW proxy daily (traded only, Rc capped as engine); NOT an index
ew_daily = np.full(T, np.nan)
for t in range(s, e+1):
    m = main & traded[t]
    ew_daily[t] = float(np.mean(Rc[t, m])) if m.sum() else np.nan

def period_decomp(keys, label):
    """keys: ordered period labels; month/year-end eq ratio per seed + entry-cohort slotlog."""
    ends, starts = {}, {}
    for k in keys:
        idx = [t for t in range(s, e+1) if (ym_of(t) if len(k) == 7 else str(yrs[t])) == k]
        starts[k], ends[k] = idx[0], idx[-1]
    rows = []; prev = np.ones(30); sub_all = []
    for k in keys:
        yend = eqs[:, ends[k]-s]; sub = yend/prev; sub_all.append(sub)
        seg = np.hstack([prev[:, None], eqs[:, starts[k]-s:ends[k]-s+1]])
        pdd = np.min(seg/np.maximum.accumulate(seg, axis=1)-1, axis=1)
        slot = np.array([math.exp(sum(math.log(fac)/8 for en, i, fac, ex in tr
                                       if (ym_of(en) if len(k) == 7 else str(yrs[en])) == k))
                         for tr in all_tr])
        ntr = [sum(1 for en, i, fac, ex in tr
                   if (ym_of(en) if len(k) == 7 else str(yrs[en])) == k) for tr in all_tr]
        ew = float(np.prod(1+ew_daily[starts[k]:ends[k]+1]))
        rows.append(dict(k=k, end=days[ends[k]], nav_med=float(np.median(yend)),
                         sub_med=float(np.median(sub)), sub_p10=float(np.percentile(sub,10)),
                         sub_p90=float(np.percentile(sub,90)), share_lt1=float(np.mean(sub < 1)),
                         dd_med=float(np.median(pdd)), slot_med=float(np.median(slot)),
                         trades_med=float(np.median(ntr)), ew=ew))
        print(f'{label} {k} end={days[ends[k]]} nav_med={np.median(yend):.4f} '
              f'sub_med={np.median(sub):.4f} sub_p10={np.percentile(sub,10):.4f} '
              f'sub_p90={np.percentile(sub,90):.4f} share_seeds_lt1={np.mean(sub<1):.3f} '
              f'period_dd_med={np.median(pdd):.4f} entry_slotlog_med={np.median(slot):.4f} '
              f'trades_entered_med={np.median(ntr):.0f} mainEW_sub={ew:.4f}', flush=True)
        prev = yend
    return rows, np.array(sub_all).T  # seeds x periods

years = [str(y) for y in range(2021, 2027)]
yrows, ysub = period_decomp(years, 'YEAR')
months = []
y, m = 2021, 1
while (y, m) <= (2026, 11):
    months.append(f'{y}-{m:02d}'); m += 1
    if m == 13: y, m = y+1, 1
mrows, msub = period_decomp(months, 'MONTH')

def concentration(sub, rows, label, focus=None):
    """Exact per-seed log decomposition; shares of total negative log, median over seeds."""
    lg = np.log(sub); neg = np.where(lg < 0, lg, 0.0); tot_neg = -neg.sum(1)
    srt = np.sort(neg, axis=1)  # most negative first, positives zeroed
    def share(x): return float(np.nanmedian(np.where(tot_neg>0, x/np.where(tot_neg>0,tot_neg,1), np.nan)))
    med = np.array([r['sub_med'] for r in rows])
    print(f'CONC {label} n_periods={len(rows)} med_lt1={int((med<0.99995).sum())} med_eq1={int((abs(med-1)<5e-5).sum())} '
          f'med_gt1={int((med>1.00005).sum())} worst_med={rows[int(np.argmin(med))]["k"]}:{med.min():.4f} '
          f'best_med={rows[int(np.argmax(med))]["k"]}:{med.max():.4f}', flush=True)
    print(f'CONC {label} per_seed_neglog_med={np.median(tot_neg):.4f} '
          f'poslog_med={np.median(np.where(lg>0,lg,0).sum(1)):.4f} '
          f'netlog_med={np.median(lg.sum(1)):.4f} neg_periods_per_seed_med={np.median((lg<0).sum(1)):.0f}',
          flush=True)
    for kk in (1, 3, 5, 10):
        if kk <= len(rows):
            print(f'CONC {label} worst{kk}_share_of_neglog_med={share(-srt[:, :kk].sum(1)):.4f}', flush=True)
    if focus:
        j = [r['k'] for r in rows].index(focus)
        print(f'CONC {label} focus={focus} sub_med={med[j]:.4f} rank_worst_by_med='
              f'{int((med < med[j]).sum())+1}/{len(rows)} share_of_neglog_med={share(-neg[:, j]):.4f} '
              f'log_med={np.median(lg[:, j]):.4f}', flush=True)
    order = np.argsort(med)
    print(f'WORST {label} ' + ' '.join(f'{rows[j]["k"]}:{med[j]:.4f}' for j in order[:15]), flush=True)
    print(f'BEST {label} ' + ' '.join(f'{rows[j]["k"]}:{med[j]:.4f}' for j in order[::-1][:10]), flush=True)
    return lg

ylg = concentration(ysub, yrows, 'YEAR')
mlg = concentration(msub, mrows, 'MONTH', focus='2024-02')

# calendar-month summary of YYYY-MM nav subproducts (5-6 obs each; cf 5608 entry seasonality)
for cm in range(1, 13):
    vals = [r['sub_med'] for r in mrows if int(r['k'][5:7]) == cm]
    print(f'CALMONTH {cm:02d} n={len(vals)} geo_mean_of_med_sub={math.exp(np.mean(np.log(vals))):.4f} '
          f'median={np.median(vals):.4f} n_lt1={sum(v<1 for v in vals)} '
          f'min={min(vals):.4f} max={max(vals):.4f}', flush=True)

# loss vs main-EW extreme proxy (descriptive only, no filter/threshold search)
ewm = np.array([r['ew'] for r in mrows]); medm = np.array([r['sub_med'] for r in mrows])
print(f'EWCORR corr_log_submed_log_ew={np.corrcoef(np.log(medm), np.log(ewm))[0,1]:.4f} '
      f'ew_worst=' + ' '.join(f'{mrows[j]["k"]}:{ewm[j]:.4f}' for j in np.argsort(ewm)[:8]), flush=True)
for nm, cond in (('ew_lt1', ewm < 1), ('ew_lt0.95', ewm < 0.95), ('ew_ge1', ewm >= 1)):
    neg = np.where(mlg < 0, mlg, 0.0)
    print(f'EWCOND {nm} n_months={int(cond.sum())} med_sub_lt1={int((medm[cond]<1).sum())} '
          f'share_neglog_med={np.median(-neg[:, cond].sum(1)/-neg.sum(1)):.4f} '
          f'geo_med_sub={math.exp(np.mean(np.log(medm[cond]))):.4f} geo_ew={math.exp(np.mean(np.log(ewm[cond]))):.4f}',
          flush=True)

# candidate-layer entry cohort YYYY-MM (5608口径) + exec pooled; focus 2024-01/02/03
ent_l, net_l = [], []
for t in sorted(cands_base):
    for i in cands_base[t]:
        u = exit62(t, int(i)); ent_l.append(int(t))
        net_l.append(float(P_coarse[u, i]/P_coarse[t, i]-1-0.005))
ent = np.array(ent_l); net = np.array(net_l); eym = np.array([days[t][:7] for t in ent])
cohort = {}
for k in months:
    x = net[eym == k]
    pooled = np.array([fac-1 for tr in all_tr for en, i, fac, ex in tr if ym_of(en) == k])
    cohort[k] = (len(x), float(x.mean()) if len(x) else float('nan'))
    if len(x):
        print(f'COHORT {k} cand_n={len(x)} cand_mean={x.mean():.4f} cand_med={np.median(x):.4f} '
              f'cand_win={np.mean(x>0):.3f} exec_pooled_n={len(pooled)} '
              f'exec_pooled_mean={pooled.mean() if len(pooled) else float("nan"):.4f}', flush=True)
    else:
        print(f'COHORT {k} cand_n=0', flush=True)
ck = [k for k in months if cohort[k][0] > 0]
cmean = np.array([cohort[k][1] for k in ck])
print(f'COHORTSUM n_months_with_cand={len(ck)} cand_mean_lt0={int((cmean<0).sum())} '
      f'worst=' + ' '.join(f'{ck[j]}:{cmean[j]:+.4f}(n={cohort[ck[j]][0]})' for j in np.argsort(cmean)[:10]) +
      ' best=' + ' '.join(f'{ck[j]}:{cmean[j]:+.4f}(n={cohort[ck[j]][0]})' for j in np.argsort(cmean)[::-1][:5]),
      flush=True)

# 2024-02 single-out: intra-month path, surrounding months, entry/exit overlap
for k in ('2024-01', '2024-02', '2024-03'):
    r = [x for x in mrows if x['k'] == k][0]; j = months.index(k)
    print(f'FOCUS {k} nav_sub_med={r["sub_med"]:.4f} p10={r["sub_p10"]:.4f} p90={r["sub_p90"]:.4f} '
          f'share_lt1={r["share_lt1"]:.3f} month_dd_med={r["dd_med"]:.4f} '
          f'entry_slotlog_med={r["slot_med"]:.4f} trades_med={r["trades_med"]:.0f} '
          f'mainEW_sub={r["ew"]:.4f} cand_n={cohort[k][0]} cand_mean={cohort[k][1]:+.4f} '
          f'neglog_share_med={np.median(-np.where(mlg<0,mlg,0)[:,j]/-np.where(mlg<0,mlg,0).sum(1)):.4f}',
          flush=True)
idx24 = [t for t in range(s, e+1) if ym_of(t) == '2024-02']
print(f'FOCUS 2024-02 trading_days={len(idx24)} {days[idx24[0]]}..{days[idx24[-1]]} '
      f'ew_daily_min={ew_daily[idx24].min():.4f}@{days[idx24[int(np.argmin(ew_daily[idx24]))]]} '
      f'ew_down_days={int((ew_daily[idx24]<0).sum())} '
      f'dnS_share_main_traded_med={np.median([np.mean(dnS[t, main & traded[t]]) for t in idx24]):.4f} '
      f'dnS_share_max={max(np.mean(dnS[t, main & traded[t]]) for t in idx24):.4f}', flush=True)
# trades entered 2024-01 exiting in Feb vs entered Feb (exec, pooled descriptive)
for nm, cond in (('enter2024-01_exit2024-02', lambda en, ex: ym_of(en)=='2024-01' and ym_of(ex)=='2024-02'),
                 ('enter2024-02', lambda en, ex: ym_of(en)=='2024-02'),
                 ('enter2024-01', lambda en, ex: ym_of(en)=='2024-01')):
    pooled = np.array([fac-1 for tr in all_tr for en, i, fac, ex in tr if cond(en, ex)])
    if len(pooled):
        print(f'FOCUS {nm} pooled_n={len(pooled)} mean={pooled.mean():.4f} med={np.median(pooled):.4f} '
              f'win={np.mean(pooled>0):.3f}', flush=True)
    else:
        print(f'FOCUS {nm} pooled_n=0', flush=True)

for k in ('2024-01', '2024-02', '2024-03'):
    idx = [t for t in range(s, e) if ym_of(t) == k]
    burst = [t for t in idx if int(mask_base[t-1].sum()) > 20]
    print(f'FOCUS {k} entry_days={len(idx)} burst_skip_days_maskprev_gt20={len(burst)} '
          f'maskprev_max={max(int(mask_base[t-1].sum()) for t in idx)} '
          f'pool_cand={sum(len(cands_base.get(t, [])) for t in idx)} '
          f'cand_entry_dates={sorted(set(days[t] for t in idx if t in cands_base))}', flush=True)
feb_entries = sorted(set(days[en] for tr in all_tr for en, i, fac, ex in tr if ym_of(en) == '2024-02'))
feb_exits = sorted(set(days[ex] for tr in all_tr for en, i, fac, ex in tr if ym_of(en) == '2024-02'))
print(f'FOCUS 2024-02 exec_entry_dates={feb_entries} exec_exit_dates={feb_exits}', flush=True)

# ================= 5767 2026 decay attribution (appended; descriptive only, no filter) =================
assert abs([r for r in yrows if r['k']=='2026'][0]['sub_med']-0.9298)<5e-5
print('ASSERT reproduce_2026_sub_med=0.9298 OK', flush=True)
# 5757 proxy index / ret60 regime (verbatim def; HS300 local NOT_FOUND, proxy unverified)
mkt_ret=np.zeros(T); mkt_n=np.zeros(T,int)
for t in range(1,T):
    mm=main & traded[t] & traded[t-1] & ~bad[t]
    mkt_n[t]=int(mm.sum()); mkt_ret[t]=float(np.mean(R[t,mm])) if mm.any() else 0.0
mkt_lvl=np.cumprod(1+mkt_ret); ret60=np.full(T,np.nan); ret60[60:]=mkt_lvl[60:]/mkt_lvl[:-60]-1
def regime_sig(entry_t):
    r=ret60[entry_t-1]
    return 'up60' if r>0.05 else ('down60' if r<-0.05 else 'flat60')
print('REGIME_DEF 5757 signal_day_ret60 up60:>+0.05 down60:<-0.05 flat60:[-0.05,+0.05] proxy_unverified descriptive_only',flush=True)
m26=[f'2026-{m:02d}' for m in range(1,12)]
j26=[months.index(k) for k in m26]
lg26=mlg[:,j26]; neg26=np.where(lg26<0,lg26,0.0); tot_neg26=-neg26.sum(1)
print(f'ATTR2026 netlog_med={np.median(lg26.sum(1)):.4f} neglog_med={np.median(tot_neg26):.4f} '
      f'poslog_med={np.median(np.where(lg26>0,lg26,0).sum(1)):.4f} neg_months_med={np.median((lg26<0).sum(1)):.0f} '
      f'year_sub_med={[r for r in yrows if r["k"]=="2026"][0]["sub_med"]:.4f}',flush=True)
# candidate regime split 2026 vs all-history reference (5757 numbers recomputed)
for scope,cond in (('2026',np.array([k.startswith('2026') for k in eym])),('ALL',np.ones(len(ent),bool)),
                   ('2021-25',np.array([not k.startswith('2026') for k in eym]))):
    regs=np.array([regime_sig(int(t)) for t in ent])
    for rg in ('up60','flat60','down60'):
        x=net[cond&(regs==rg)]
        print(f'REGIME {scope} {rg} cand_n={len(x)} share={len(x)/max(cond.sum(),1):.4f} '
              f'cand_mean={x.mean() if len(x) else float("nan"):+.4f} cand_win={np.mean(x>0) if len(x) else float("nan"):.3f}',flush=True)
for k in m26:
    r=[x for x in mrows if x['k']==k][0]; j=months.index(k); jj=m26.index(k)
    idx=[t for t in range(s,e) if ym_of(t)==k]
    burst=sum(1 for t in idx if int(mask_base[t-1].sum())>20)
    regs=np.array([regime_sig(int(t)) for t in ent]); sel=eym==k
    parts=[]
    for rg in ('up60','flat60','down60'):
        x=net[sel&(regs==rg)]; parts.append(f'{rg}_n={len(x)} {rg}_mean={x.mean() if len(x) else float("nan"):+.4f}')
    print(f'ATTR {k} sub_med={r["sub_med"]:.4f} log_med={np.median(mlg[:,j]):+.4f} '
          f'share2026neglog_med={np.median(-neg26[:,jj]/np.where(tot_neg26>0,tot_neg26,1)):.4f} '
          f'share_seeds_lt1={r["share_lt1"]:.3f} month_dd_med={r["dd_med"]:.4f} entry_slotlog_med={r["slot_med"]:.4f} '
          f'trades_med={r["trades_med"]:.0f} cand_n={cohort[k][0]} cand_mean={cohort[k][1]:+.4f} '
          f'burst_skip_days={burst} entry_days={len(idx)} mainEW_sub={r["ew"]:.4f} '+' '.join(parts),flush=True)
# concentration within 2026 + candidate-volume context vs prior years (monthly cand_n)
srt=np.sort(neg26,axis=1)
for kk in (1,2,3,5):
    print(f'ATTR2026 worst{kk}_share_of_2026neglog_med={np.median(-srt[:,:kk].sum(1)/np.where(tot_neg26>0,tot_neg26,1)):.4f}',flush=True)
for y in range(2021,2027):
    cn=[cohort[k][0] for k in months if k.startswith(str(y))]
    cm=[cohort[k][1] for k in months if k.startswith(str(y)) and cohort[k][0]>0]
    print(f'CANDVOL {y} months={len(cn)} cand_total={sum(cn)} cand_per_month_med={np.median(cn):.0f} '
          f'cand_month_mean_med={np.median(cm):+.4f} neg_cand_months={sum(v<0 for v in cm)}',flush=True)
# EW-down vs up months within 2026 (descriptive bins only)
ew26=np.array([[r for r in mrows if r['k']==k][0]['ew'] for k in m26])
for nm,cond in (('ew_lt1',ew26<1),('ew_ge1',ew26>=1)):
    print(f'ATTR2026_EW {nm} n_months={int(cond.sum())} share2026neglog_med='
          f'{np.median(-neg26[:,cond].sum(1)/np.where(tot_neg26>0,tot_neg26,1)):.4f} '
          f'geo_sub_med={math.exp(np.mean(np.log([ [r for r in mrows if r["k"]==k][0]["sub_med"] for k in np.array(m26)[cond]]))):.4f} '
          f'geo_ew={math.exp(np.mean(np.log(ew26[cond]))):.4f}',flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5767')
