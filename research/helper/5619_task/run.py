#!/usr/bin/env python3
"""5619 连续亏损与最大回撤路径:62冻结规则最长连亏笔数、回撤持续天数、恢复时间。
引擎逐字复用5601_task/run.py前段(62冻结规则引擎/数据SHA门/窗口2021-01-04..2026-11-30/8槽/爆发日候选>20不进槽/信号次日收盘买持10日/跌停停牌顺延/30种子),不改规则;仅追加回撤路径与连亏统计段。
基线臂=含>=3过滤的冻结规则(mask_base/elig_base/cands_base),成本仅0.5%。
最大回撤:逐日eq相对迄今峰值最小值,谷=argmin,峰=谷前最后一次达到该峰值的日子;持续=谷-峰,恢复=谷后首个eq>=峰值eq之日-谷,水下总长=恢复-峰(均为交易日间隔,另报日历天);未恢复者记删失,不以样本末冒充恢复。
连亏:成交笔按离场日稳定排序(同日保持引擎槽位序),fac<1为亏(fac含0.5%往返成本),最长连续亏笔数逐种子统计。
formal_pass=0,不报过线。"""
import datetime as dt, hashlib, math, pathlib, time
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

t0 = time.time()
W = pathlib.Path.home() / "workspace"
WORK = W / "18w-work"; DATA = WORK / "data"
COST = 0.005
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

# ================= 5619 drawdown path & losing streak (appended; engine above verbatim from 5601) =================
def weekly_t(trades):
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    if len(x) < 3 or x.std(ddof=1) == 0: return len(x), float('nan')
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))

# 核对(同5601,不改规则):入场日涨停封死剔除数;池内末交易日在样本末之前的只数
sealed_would = 0; pool_n = 0
for t in range(s, e):
    if int(mask_base[t-1].sum()) > 20: continue
    mm0 = mask_base[t-1] & traded[t] & elig_base[t]
    sealed_would += int((mm0 & luS[t]).sum()); pool_n += int((mm0 & ~luS[t]).sum())
assert pool_n == pool_count(cands_base)
print(f'CHECK sealed_limitup_excluded_at_entry={sealed_would} pool_after_excl={pool_n} burst_days_skipped_cand_gt20=engine', flush=True)
pool_syms = sorted({int(i) for v in cands_base.values() for i in v})
gone_before_end = [i for i in pool_syms if int(np.where(traded[:, i])[0].max()) < e]
print(f'CHECK pool_symbols={len(pool_syms)} last_traded_before_sample_end={len(gone_before_end)} '
      f'last_traded_eq_end={len(pool_syms)-len(gone_before_end)}', flush=True)

def cal(a, b):  # calendar days between eq indices a->b (eq index 0 = days[s])
    return (dt.date.fromisoformat(days[s+b]) - dt.date.fromisoformat(days[s+a])).days

def stats(name, vals, fmt='{:.4f}'):
    v = np.array(vals, dtype=float)
    print(f'STAT {name} n={len(v)} med={fmt.format(np.median(v))} p10={fmt.format(np.percentile(v,10))} '
          f'p90={fmt.format(np.percentile(v,90))} min={fmt.format(v.min())} max={fmt.format(v.max())}', flush=True)
    return v

def date_stats(name, idxs):
    v = np.array(idxs, dtype=float)
    def d(q): return days[s+int(round(float(np.percentile(v, q))))]
    print(f'DATESTAT {name} n={len(v)} med={d(50)} p10={d(10)} p90={d(90)} '
          f'min={days[s+int(v.min())]} max={days[s+int(v.max())]}', flush=True)

rows = []
for sd in range(30):
    eq, trades = run62(sd, cands_base, COST)
    # --- max drawdown episode on daily eq ---
    runmax = np.maximum.accumulate(eq)
    dd = eq/runmax - 1
    trough = int(np.argmin(dd)); depth = float(dd[trough])
    peak_val = float(runmax[trough])
    peak = int(np.where(eq[:trough+1] == peak_val)[0][-1])  # last day attaining the peak before trough
    rec_hits = np.where(eq[trough+1:] >= peak_val)[0]
    rec = int(trough+1+rec_hits[0]) if len(rec_hits) else None  # None = censored at sample end
    # --- longest underwater episode (contiguous dd<0), peak->recovery or censored ---
    uw = dd < 0; best_uw = None  # (duration_td_lower_or_exact, peak, rec_or_None, seg_start, seg_end)
    t = 0
    while t < len(eq):
        if not uw[t]:
            t += 1; continue
        a = t
        while t < len(eq) and uw[t]: t += 1
        b = t-1  # last underwater day; recovery day = t if exists
        pk = int(np.where(eq[:a] == runmax[a-1])[0][-1]) if a > 0 else 0
        rc = t if t < len(eq) else None
        dur = (rc if rc is not None else len(eq)-1) - pk
        if best_uw is None or dur > best_uw[0]: best_uw = (dur, pk, rc, a, b)
    # --- losing streak by exit order (stable sort: same exit day keeps engine slot order) ---
    tr = sorted(trades, key=lambda x: x[3])
    facs = np.array([x[2] for x in tr]); loss = facs < 1
    best = cur = 0; best_end = -1; cur_start = 0; best_start = 0
    for k, is_loss in enumerate(loss):
        if is_loss:
            if cur == 0: cur_start = k
            cur += 1
            if cur > best: best, best_start, best_end = cur, cur_start, k
        else:
            cur = 0
    bestw = curw = 0
    for is_loss in loss:
        curw = curw+1 if not is_loss else 0; bestw = max(bestw, curw)
    rows.append(dict(seed=sd, eq=eq, trades=tr, term=float(eq[-1]), depth=depth, peak=peak, trough=trough,
                     rec=rec, uw=best_uw, ntr=len(tr), nloss=int(loss.sum()), streak=best,
                     streak_start=best_start, streak_end=best_end, wstreak=bestw))
    print(f'SEED {sd} term={eq[-1]:.4f} dd={depth:.4f} peak={days[s+peak]} trough={days[s+trough]} '
          f'rec={days[s+rec] if rec is not None else "CENSORED"} dur_td={trough-peak} '
          f'rec_td={rec-trough if rec is not None else "NA"} uw_td={best_uw[0]} uw_rec={"Y" if best_uw[2] is not None else "CENSORED"} '
          f'trades={len(tr)} losses={int(loss.sum())} longest_loss_streak={best} '
          f'streak_exit={days[tr[best_start][3]]}..{days[tr[best_end][3]]} longest_win_streak={bestw}', flush=True)

terms = [r['term'] for r in rows]
print(f'COST {COST:.4f} terminal_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} '
      f'p90={np.percentile(terms,90):.4f} trades_med={np.median([r["ntr"] for r in rows]):.0f}', flush=True)
assert abs(float(np.median(terms)) - 2.7307) < 5e-5, np.median(terms)
print('ASSERT reproduce_5601_baseline_med@0.5%=2.7307 OK', flush=True)

# max-DD depth / dates / durations (trading-day intervals + calendar days)
stats('maxdd_depth', [r['depth'] for r in rows])
date_stats('maxdd_peak_date', [r['peak'] for r in rows])
date_stats('maxdd_trough_date', [r['trough'] for r in rows])
stats('maxdd_peak_to_trough_td', [r['trough']-r['peak'] for r in rows], '{:.1f}')
stats('maxdd_peak_to_trough_cal', [cal(r['peak'], r['trough']) for r in rows], '{:.1f}')
rec_rows = [r for r in rows if r['rec'] is not None]
print(f'RECOVERY recovered={len(rec_rows)}/30 censored={30-len(rec_rows)}/30', flush=True)
if rec_rows:
    date_stats('maxdd_recovery_date_recovered_only', [r['rec'] for r in rec_rows])
    stats('maxdd_trough_to_recovery_td_recovered_only', [r['rec']-r['trough'] for r in rec_rows], '{:.1f}')
    stats('maxdd_trough_to_recovery_cal_recovered_only', [cal(r['trough'], r['rec']) for r in rec_rows], '{:.1f}')
    stats('maxdd_peak_to_recovery_td_recovered_only', [r['rec']-r['peak'] for r in rec_rows], '{:.1f}')
    stats('maxdd_peak_to_recovery_cal_recovered_only', [cal(r['peak'], r['rec']) for r in rec_rows], '{:.1f}')
cen = [r for r in rows if r['rec'] is None]
if cen:
    stats('maxdd_trough_to_sample_end_td_censored_lowerbound', [(len(r['eq'])-1)-r['trough'] for r in cen], '{:.1f}')
    stats('maxdd_peak_to_sample_end_td_censored_lowerbound', [(len(r['eq'])-1)-r['peak'] for r in cen], '{:.1f}')
for nm, key in (('peak_year', 'peak'), ('trough_year', 'trough')):
    cnt = {}
    for r in rows: cnt[days[s+r[key]][:4]] = cnt.get(days[s+r[key]][:4], 0) + 1
    print(f'COUNT {nm} ' + ' '.join(f'{y}={cnt[y]}' for y in sorted(cnt)), flush=True)
# cohort split (descriptive): max-DD peak in 2023/24 (recovered) vs 2026 (mostly censored) - median alone is bimodal
for nm, cohort in (('peak_le2024', [r for r in rows if days[s+r['peak']][:4] <= '2024']),
                   ('peak_2026', [r for r in rows if days[s+r['peak']][:4] == '2026'])):
    print(f'COHORT {nm} n={len(cohort)} recovered={sum(1 for r in cohort if r["rec"] is not None)}', flush=True)
    stats(f'{nm}_depth', [r['depth'] for r in cohort])
    stats(f'{nm}_peak_to_trough_td', [r['trough']-r['peak'] for r in cohort], '{:.1f}')
    cr=[r for r in cohort if r['rec'] is not None]
    if cr:
        stats(f'{nm}_trough_to_recovery_td', [r['rec']-r['trough'] for r in cr], '{:.1f}')
        stats(f'{nm}_peak_to_recovery_td', [r['rec']-r['peak'] for r in cr], '{:.1f}')
# longest underwater episode (any depth), duration peak->recovery (censored = to sample end, lower bound)
stats('longest_underwater_td', [r['uw'][0] for r in rows], '{:.1f}')
stats('longest_underwater_cal', [cal(r['uw'][1], r['uw'][2] if r['uw'][2] is not None else len(r['eq'])-1) for r in rows], '{:.1f}')
print(f'COUNT longest_underwater_censored={sum(1 for r in rows if r["uw"][2] is None)}/30', flush=True)
date_stats('longest_underwater_peak_date', [r['uw'][1] for r in rows])
# losing streaks
stats('trades_per_seed', [r['ntr'] for r in rows], '{:.1f}')
stats('loss_rate', [r['nloss']/r['ntr'] for r in rows])
stats('longest_loss_streak_trades', [r['streak'] for r in rows], '{:.1f}')
stats('longest_win_streak_trades', [r['wstreak'] for r in rows], '{:.1f}')
stats('longest_loss_streak_exit_span_cal', [
    (dt.date.fromisoformat(days[r['trades'][r['streak_end']][3]]) -
     dt.date.fromisoformat(days[r['trades'][r['streak_start']][3]])).days for r in rows], '{:.1f}')
for th in (5, 8, 10, 12, 15):
    print(f'COUNT seeds_longest_loss_streak_ge{th}={sum(1 for r in rows if r["streak"] >= th)}/30', flush=True)
# P2 context (same口径 as 5601): weekly t of median seed, two-segment slot-log + NAV ratio
ms = int(np.argsort(terms)[15])
nw, wt = weekly_t([(en, fac) for en, i, fac, ex in rows[ms]['trades']])
print(f'WEEKLY cost=0.0050 median_seed={ms} weeks={nw} weekly_t={wt:.2f}', flush=True)
for nm, cond in (('21-23', lambda y: y <= 2023), ('24-26', lambda y: y >= 2024)):
    vals = [math.exp(sum(math.log(fac)/8 for en, i, fac, ex in r['trades'] if cond(yrs[en]))) for r in rows]
    print(f'SEGMENT {nm} slotlog_subprod_med={np.median(vals):.4f}', flush=True)
eqs = np.array([r['eq'] for r in rows]); ye23 = max(t for t in range(s, e+1) if yrs[t] == 2023) - s
print(f'SEGMENT navratio 21-23_med={np.median(eqs[:, ye23]):.4f} 24-26_med={np.median(eqs[:, -1]/eqs[:, ye23]):.4f}', flush=True)
print(f'ELAPSED_SEC {time.time()-t0:.1f}', flush=True)
print('formal_pass=0')
print('DONE 5619')
