#!/usr/bin/env python3
"""5757 市场状态分段:大盘60日上涨/下跌/震荡三档下候选收益,找失效区间。
最强候选=62冻结(引擎逐字复用5609_task/run.py前段,源自5601;SHA门/8槽/爆发日>20不进槽/次日收盘买持10日顺延/30种子),未改冻结;assert复现2.7307。
5609已做等权代理MA20线上/下交叉;本项不同:60日三档。本地无沪深300/大盘指数文件(5609已查),沿用主板等权指数代理,代理口径未核实,不得当沪深300/上证口径。
三档阈值定义(事前冻结的描述性分箱,非优化/非扫描):信号日t-1代理指数60交易日收益 ret60=lvl[t-1]/lvl[t-1-60]-1;
上涨 ret60>+5%,下跌 ret60<-5%,震荡 -5%<=ret60<=+5%。信号日可得,PIT无未来函数。只报告分段收益找失效区间,不立过滤、不扫阈值救活。formal_pass=0。"""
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


# ================= 5757 60d three-regime segmentation (appended; engine above verbatim) =================
# 代理指数:主板等权(同5609)。日收益=主板且当日与前日均traded且|R|<=0.25个股R等权均值;水平自首日=1累乘。
# 未核实:本地无沪深300/大盘指数文件,此为代理口径,与市值加权指数成分/权重均不同,状态日划分会有出入。
mkt_ret = np.zeros(T); mkt_n = np.zeros(T, int)
for t in range(1, T):
    mm = main & traded[t] & traded[t-1] & ~bad[t]
    mkt_n[t] = int(mm.sum()); mkt_ret[t] = float(np.mean(R[t, mm])) if mm.any() else 0.0
mkt_lvl = np.cumprod(1 + mkt_ret)
ret60 = np.full(T, np.nan); ret60[60:] = mkt_lvl[60:]/mkt_lvl[:-60]-1
def regime(t):
    # t=信号日;阈值事前冻结 +-5%,描述性分箱
    r = ret60[t]
    return 'up60' if r > 0.05 else ('down60' if r < -0.05 else 'flat60')
print(f'PROXY mainboard_EW_index n_stocks_med={np.median(mkt_n[s:e+1]):.0f} '
      f'lvl_start={mkt_lvl[s]:.4f} lvl_end={mkt_lvl[e]:.4f} HS300_local=NOT_FOUND proxy_only_unverified', flush=True)
print('REGIME_DEF signal_day_ret60=lvl[t-1]/lvl[t-61]-1 up60:>+0.05 down60:<-0.05 flat60:[-0.05,+0.05] descriptive_bins_not_scanned', flush=True)
sig_days_all = list(range(s-1, e))
from collections import Counter
cnt = Counter(regime(t) for t in sig_days_all)
r60sig = np.array([ret60[t] for t in sig_days_all])
print(f'STATE_DAYS signal_days={len(sig_days_all)} up60={cnt["up60"]} flat60={cnt["flat60"]} down60={cnt["down60"]} '
      f'shares={cnt["up60"]/len(sig_days_all):.4f}/{cnt["flat60"]/len(sig_days_all):.4f}/{cnt["down60"]/len(sig_days_all):.4f} '
      f'ret60_p10={np.percentile(r60sig,10):.4f} p50={np.percentile(r60sig,50):.4f} p90={np.percentile(r60sig,90):.4f}', flush=True)

def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 2 or len(b) < 2: return float('nan')
    va, vb = a.var(ddof=1)/len(a), b.var(ddof=1)/len(b)
    return float((a.mean()-b.mean())/math.sqrt(va+vb)) if va+vb > 0 else float('nan')
def stats(nm, x):
    x = np.asarray(x, float)
    print(f'GROUP {nm} n={len(x)} mean={x.mean():.6f} median={np.median(x):.6f} '
          f'sd={x.std(ddof=1):.6f} win={np.mean(x>0):.4f} p10={np.percentile(x,10):.6f} '
          f'p90={np.percentile(x,90):.6f}', flush=True)
    return x

ev = []  # (entry_t, sym, net@0.5%, regime_signal)
for t in sorted(cands_base):
    for i in cands_base[t]:
        u = exit62(t, int(i))
        net = P_coarse[u, i]/P_coarse[t, i]-1-0.005
        ev.append((t, int(i), float(net), regime(t-1)))
assert len(ev) == pool_count(cands_base) == 6258
G = {}
for lab in ('up60','flat60','down60'):
    G[lab] = stats(lab+'_pool', [x[2] for x in ev if x[3]==lab])
allx = stats('all_pool', [x[2] for x in ev])
for a,b in (('up60','down60'),('up60','flat60'),('flat60','down60')):
    print(f'DIFF pool {a}-{b} mean_diff={G[a].mean()-G[b].mean():.6f} welch_t={welch(G[a],G[b]):.3f} n_{a}={len(G[a])} n_{b}={len(G[b])}', flush=True)
entry_days = sorted(cands_base)
ed = {lab:[t for t in entry_days if regime(t-1)==lab] for lab in G}
print(f'CONC entry_days={len(entry_days)} ' + ' '.join(
    f'{lab}_days={len(ed[lab])} events_per_day_{lab}={len(G[lab])/max(len(ed[lab]),1):.2f} event_share_{lab}={len(G[lab])/len(ev):.4f}'
    for lab in G), flush=True)
day_mean = {}
for t, i, net, rg in ev: day_mean.setdefault(t, []).append(net)
D = {lab: stats(lab+'_daymean', [np.mean(day_mean[t]) for t in ed[lab]]) for lab in G}
for a,b in (('up60','down60'),('up60','flat60'),('flat60','down60')):
    print(f'DIFF daylevel {a}-{b} mean_diff={D[a].mean()-D[b].mean():.6f} welch_t={welch(D[a],D[b]):.3f} days_{a}={len(D[a])} days_{b}={len(D[b])}', flush=True)
for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    parts=[]
    for lab in G:
        x=[v[2] for v in ev if v[3]==lab and cond(yrs[v[0]])]
        parts.append(f'n_{lab}={len(x)} mean_{lab}={(np.mean(x) if x else float("nan")):.6f} win_{lab}={(np.mean(np.array(x)>0) if x else float("nan")):.4f}')
    print(f'SEG {nm} ' + ' '.join(parts), flush=True)
for y in range(2021, 2027):
    parts=[]
    for lab in G:
        x=[v[2] for v in ev if v[3]==lab and yrs[v[0]]==y]
        parts.append(f'n_{lab}={len(x)} mean_{lab}={(np.mean(x) if x else float("nan")):.6f}')
    print(f'YEAR {y} ' + ' '.join(parts), flush=True)
for c in COSTS:
    print(f'COST {c:.4f} ' + ' '.join(f'mean_{lab}={G[lab].mean()+0.005-c:.6f}' for lab in G), flush=True)

terms, dds, all_tr = [], [], []
for sd in range(30):
    eq, trades = run62(sd, cands_base, 0.005)
    terms.append(eq[-1]); dds.append(float(np.min(eq/np.maximum.accumulate(eq)-1))); all_tr.append(trades)
terms = np.array(terms)
print(f'BASELINE terminal_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} '
      f'p90={np.percentile(terms,90):.4f} dd_med={np.median(dds):.4f} '
      f'trades_med={np.median([len(t) for t in all_tr]):.0f}', flush=True)
assert abs(float(np.median(terms)) - 2.7307) < 5e-5, np.median(terms)
print('ASSERT reproduce_baseline_med@0.5%=2.7307 OK', flush=True)
ms = int(np.argsort(terms)[15]); wk = {}
for en, i, fac, ex in all_tr[ms]:
    y, w, _ = dt.date.fromisoformat(days[en]).isocalendar(); wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
xw = np.array(list(wk.values()))
print(f'WEEKLY median_seed={ms} weeks={len(xw)} weekly_t={xw.mean()/(xw.std(ddof=1)/math.sqrt(len(xw))):.2f}', flush=True)
for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    vals = [math.exp(sum(math.log(fac)/8 for en, i, fac, ex in tr if cond(yrs[en]))) for tr in all_tr]
    print(f'SEGMENT {nm} slotlog_subprod_med={np.median(vals):.4f}', flush=True)
for lab in G:
    ns, means, wins = [], [], []
    for tr in all_tr:
        x = [fac-1 for en, i, fac, ex in tr if regime(en-1)==lab]
        ns.append(len(x)); means.append(np.mean(x) if x else np.nan); wins.append(np.mean(np.array(x)>0) if x else np.nan)
    print(f'TRADES {lab} n_med={np.median(ns):.0f} mean_med={np.nanmedian(means):.6f} win_med={np.nanmedian(wins):.4f}', flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5757')
