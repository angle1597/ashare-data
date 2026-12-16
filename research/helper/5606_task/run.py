#!/usr/bin/env python3
"""5606 主板等权基准重算(K2复核):2021-01~2026-11终值/回撤/年化,与62冻结规则同口径并排。
引擎逐字复用5601_task/run.py前段(自import行起至62 pool打印行:SHA门/62冻结引擎/8槽/爆发日候选>20不进槽/
信号次日收盘买持10日/顺延),不改冻结规则;30种子assert复现基线终值中位@0.5% 2.7307。
等权基准两口径分开报,不混用:
 (A) PIT主口径(与62同窗同起点):NAV=1于2021-01-04收盘;每收盘按当日已知成员等权再平衡,次日收益=sum(w*Rc);
     ALL=主板&当日traded(含ST/含退市,退市/停牌后Rc=0且次一收盘移出,按末价移出假设);
     FILT=elig_base(62资格:主板traded/nhist>=120/价>=3/PIT非ST/bad60=0/r20,off60有限/amt20>0)。
 (B) 锚复现口径(5537 K2 ALL):当日成员当日收益均值,含2021-01-04当日收益(起点为前一交易日收盘),
     ALL毛应复现1.3631;FILT当日资格同法(当日资格含收盘价>=3等当日信息,有前视,只作锚对照)。
净@0.5%:换手成本模型——单边换手turn=0.5*sum|目标权重-漂移权重|,成本拖累=0.5%*turn
 (62的0.5%为每笔往返;等权再平衡买卖双边合计名义=2*turn,单边0.25%计,等价0.5%*turn);
 初始建仓turn=0.5(拖累0.25%),期末未计清仓卖出(另报清仓调整值)。5537锚净1.2836/1.4320的成本记账法未核实,
 本项净值不冒充锚净,只并排说明差异。
年化=(终值)^(365.25/日历天数)-1;逐年子乘积=年末NAV/上年末NAV(2026至11-30未满年)。
formal_pass=0,不报过线,不立过滤。"""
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

# ================= 5606 appended: 62 baseline stats + EW benchmarks (engine above verbatim) =================
years = list(range(2021, 2027))
year_end_idx = {y: max(t for t in range(s, e+1) if yrs[t] == y) for y in years}
year_start_idx = {y: min(t for t in range(s, e+1) if yrs[t] == y) for y in years}
for y in years:
    print(f'YEARSPAN {y} {days[year_start_idx[y]]}..{days[year_end_idx[y]]} '
          f'ndays={year_end_idx[y]-year_start_idx[y]+1}', flush=True)
cal_days = (dt.date.fromisoformat(days[e]) - dt.date.fromisoformat(days[s])).days
cal_days_anchor = (dt.date.fromisoformat(days[e]) - dt.date.fromisoformat(days[s-1])).days
print(f'CALDAYS pit_from_{days[s]}={cal_days} anchor_from_{days[s-1]}={cal_days_anchor}', flush=True)

def ann(term, cdays):
    return term ** (365.25 / cdays) - 1

def maxdd(nav):
    nav = np.asarray(nav, float)
    return float(np.min(nav / np.maximum.accumulate(nav) - 1))

def yearly(nav, start_nav):
    """nav aligned t=s..e; start_nav = NAV just before year2021 segment (prior year-end)."""
    out = []; prev = start_nav
    for y in years:
        ye = nav[year_end_idx[y] - s]
        seg = np.concatenate([[prev], nav[year_start_idx[y]-s:year_end_idx[y]-s+1]])
        out.append((y, float(ye), float(ye/prev), maxdd(seg)))
        prev = float(ye)
    return out

def print_yearly(tag, nav, start_nav):
    for y, ye, sub, ydd in yearly(nav, start_nav):
        print(f'YEAR {tag} {y} yearend={ye:.4f} subprod={sub:.4f} ydd={ydd:.4f}', flush=True)

# ---- 62 frozen baseline @0.5%, 30 seeds ----
eqs = []; all_tr = []; dds62 = []
for sd in range(30):
    eq, trades = run62(sd, cands_base, 0.005)
    eqs.append(eq); all_tr.append(trades); dds62.append(maxdd(eq))
eqs = np.array(eqs); terms62 = eqs[:, -1]
med62 = float(np.median(terms62))
print(f'62@0.5% terminal_med={med62:.4f} p10={np.percentile(terms62,10):.4f} p90={np.percentile(terms62,90):.4f} '
      f'dd_med={np.median(dds62):.4f} dd_p10={np.percentile(dds62,10):.4f} dd_p90={np.percentile(dds62,90):.4f} '
      f'ann_from_med={ann(med62, cal_days):.4f} trades_med={np.median([len(t) for t in all_tr]):.0f} '
      f'pool={pool_count(cands_base)}', flush=True)
assert abs(med62 - 2.7307) < 5e-5, med62
print('ASSERT reproduce_5601_baseline_med@0.5%=2.7307 OK', flush=True)
prev_end = np.ones(30)
for y in years:
    yend = eqs[:, year_end_idx[y]-s]; sub = yend/prev_end
    seg = np.hstack([prev_end[:, None], eqs[:, year_start_idx[y]-s:year_end_idx[y]-s+1]])
    ydd = np.min(seg/np.maximum.accumulate(seg, axis=1)-1, axis=1)
    print(f'YEAR 62@0.5% {y} yearend_med={np.median(yend):.4f} subprod_med={np.median(sub):.4f} '
          f'sub_p10={np.percentile(sub,10):.4f} sub_p90={np.percentile(sub,90):.4f} ydd_med={np.median(ydd):.4f}',
          flush=True)
    prev_end = yend
nav23_62 = eqs[:, year_end_idx[2023]-s]
print(f'SEGMENT 62@0.5% navratio 21-23_med={np.median(nav23_62):.4f} 24-26_med={np.median(terms62/nav23_62):.4f}',
      flush=True)
median_seed = int(np.argsort(terms62)[15])
print(f'62 median_seed={median_seed} terminal={terms62[median_seed]:.4f}', flush=True)

# ---- EW benchmark masks ----
mask_all = main & traded                      # ALL: main-board, traded that day, ST included, delisted included
mask_filt = elig_base                          # FILT: 62 eligibility (PIT non-ST, price>=3, ...)
mask_filt_simple = main & traded & (Cf >= 3) & (ISST < 0.5)  # sensitivity only
print(f'UNIVERSE main_symbols={int(main.sum())} total_symbols={N} '
      f'main_last_traded_before_end={int(sum(1 for i in np.where(main)[0] if traded[:, i].any() and np.where(traded[:, i])[0].max() < e))} '
      f'main_never_traded={int(sum(1 for i in np.where(main)[0] if not traded[:, i].any()))}', flush=True)
for nm, m in (('ALL', mask_all), ('FILT_elig', mask_filt), ('FILT_simple', mask_filt_simple)):
    ns = m[s:e+1].sum(axis=1)
    first_nz = next((days[t] for t in range(s, e+1) if m[t].sum() > 0), 'none')
    print(f'MASK {nm} n_med={np.median(ns):.0f} n_min={ns.min()} n_max={ns.max()} '
          f'n_first_day={int(m[s].sum())} n_last_day={int(m[e].sum())} first_nonempty={first_nz} '
          f'empty_days={int((ns == 0).sum())}', flush=True)

def ew_pit(mask, cost=0.005):
    """(A) NAV=1 at s close; target EW of mask[t] set at close t, earns Rc[t+1]."""
    nav_g = np.zeros(e-s+1); nav_n = np.zeros(e-s+1); turns = []
    def target(t):
        idx = np.where(mask[t])[0]
        w = np.zeros(N)
        if len(idx): w[idx] = 1.0/len(idx)
        return w
    w = target(s)
    nav_g[0] = 1.0
    nav_n[0] = 1.0 - cost*0.5 if w.sum() > 0 else 1.0   # initial buy, one-way 0.25%
    if w.sum() > 0: turns.append(0.5)
    for t in range(s+1, e+1):
        r = float(w @ Rc[t])
        drift = w*(1+Rc[t]); tot = drift.sum()
        drift = drift/tot if tot > 0 else drift
        w_new = target(t)
        turn = 0.5*float(np.abs(w_new-drift).sum())
        turns.append(turn)
        nav_g[t-s] = nav_g[t-s-1]*(1+r)
        nav_n[t-s] = nav_n[t-s-1]*(1+r)*(1-cost*turn)
        w = w_new
    return nav_g, nav_n, np.array(turns)

def ew_anchor(mask, cost=0.005):
    """(B) same-day membership, same-day mean return, incl. day s; NAV=1 at close s-1."""
    nav_g = np.zeros(e-s+1); nav_n = np.zeros(e-s+1); turns = []
    g = n = 1.0; w_prev = None
    for t in range(s, e+1):
        idx = np.where(mask[t])[0]
        w = np.zeros(N)
        if len(idx): w[idx] = 1.0/len(idx)
        r = float(Rc[t, idx].mean()) if len(idx) else 0.0
        if w_prev is None:
            turn = 0.5 if len(idx) else 0.0
        else:
            drift = w_prev*(1+Rc[t]); tot = drift.sum()
            drift = drift/tot if tot > 0 else drift
            turn = 0.5*float(np.abs(w-drift).sum())
        turns.append(turn)
        g *= (1+r); n *= (1+r)*(1-cost*turn)
        nav_g[t-s] = g; nav_n[t-s] = n; w_prev = w
    return nav_g, nav_n, np.array(turns)

results = {}
for tag, mask, fn, cdays in (
        ('EW_ALL_PIT', mask_all, ew_pit, cal_days),
        ('EW_FILT_PIT', mask_filt, ew_pit, cal_days),
        ('EW_ALL_ANCHOR', mask_all, ew_anchor, cal_days_anchor),
        ('EW_FILT_ANCHOR', mask_filt, ew_anchor, cal_days_anchor),
        ('EW_FILTsimple_ANCHOR', mask_filt_simple, ew_anchor, cal_days_anchor)):
    nav_g, nav_n, turns = fn(mask)
    results[tag] = (nav_g, nav_n)
    print(f'{tag} gross_term={nav_g[-1]:.4f} gross_dd={maxdd(np.concatenate([[1.0], nav_g])):.4f} '
          f'gross_ann={ann(nav_g[-1], cdays):.4f} net_term={nav_n[-1]:.4f} '
          f'net_dd={maxdd(np.concatenate([[1.0], nav_n])):.4f} net_ann={ann(nav_n[-1], cdays):.4f} '
          f'net_liq_adj={nav_n[-1]*0.9975:.4f} turn_mean={turns.mean():.5f} turn_med={np.median(turns):.5f} '
          f'turn_sum={turns.sum():.2f} net_over_gross={nav_n[-1]/nav_g[-1]:.4f}', flush=True)
    print_yearly(tag+'_gross', nav_g, 1.0)
    print_yearly(tag+'_net', nav_n, 1.0)
    seg23 = nav_n[year_end_idx[2023]-s]
    print(f'SEGMENT {tag}_net 21-23={seg23:.4f} 24-26={nav_n[-1]/seg23:.4f}', flush=True)

assert abs(results['EW_ALL_ANCHOR'][0][-1] - 1.3631) < 5e-5, results['EW_ALL_ANCHOR'][0][-1]
print('ASSERT anchor_ALL_gross=1.3631 OK (same-day traded main-board EW, incl 2021-01-04 return)', flush=True)
print('ANCHOR_GIVEN 5537_K2 ALL_gross=1.3631 ALL_net@0.5%=1.2836 FILT_sameday_net@0.5%=1.4320 '
      '(cost accounting of anchor net: not verified / not reproduced by turnover model here)', flush=True)

# ---- side-by-side ratios + weekly difference t (62 median seed vs EW_ALL_PIT net) ----
for tag in ('EW_ALL_PIT', 'EW_FILT_PIT', 'EW_ALL_ANCHOR', 'EW_FILT_ANCHOR'):
    print(f'RATIO 62med_over_{tag}_net={med62/results[tag][1][-1]:.4f} '
          f'62med_over_{tag}_gross={med62/results[tag][0][-1]:.4f}', flush=True)

def weekly_log(nav):
    """ISO-week last NAV -> weekly log returns keyed by (iso_year, iso_week) of week-end day."""
    wk = {}
    for t in range(s, e+1):
        y, w, _ = dt.date.fromisoformat(days[t]).isocalendar()
        wk[(y, w)] = nav[t-s]
    keys = sorted(wk)
    return {keys[i]: math.log(wk[keys[i]]/wk[keys[i-1]]) for i in range(1, len(keys))}

w62 = weekly_log(eqs[median_seed])
for tag in ('EW_ALL_PIT', 'EW_FILT_PIT'):
    wb = weekly_log(results[tag][1])
    common = sorted(set(w62) & set(wb))
    diff = np.array([w62[k]-wb[k] for k in common])
    tstat = float(diff.mean()/(diff.std(ddof=1)/math.sqrt(len(diff))))
    print(f'WEEKLYDIFF 62medianseed_minus_{tag}_net weeks={len(common)} mean_logdiff={diff.mean():.5f} t={tstat:.2f}',
          flush=True)

print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5606')
