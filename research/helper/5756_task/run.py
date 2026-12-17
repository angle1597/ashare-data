#!/usr/bin/env python3
"""5756 rolling OOS: 12m train -> 3m test, step 3m, strongest candidate 62 frozen (2.7307).
Frozen rule has NO trainable parameters (fixed cross-sectional pct thresholds 0.6/0.2/0.2,
burst-day cand>20 skip, 8 slots, hold10): train window is version-freeze only, nothing
re-estimated; test window = trades entered in that quarter, slot-log subproduct
exp(sum log fac/8) per seed (30 seeds), median/p10/p90, trade win rate, weekly t.
Engine head verbatim 5755/5616/5601 (SHA gate, v2 window). formal_pass=0.
Background: 5602 yearly test segments are in-sample slices, not true OOS (not recomputed).
This rolling split is also not true OOS for rule discovery (rule was selected on full
sample); it only measures temporal stability of the frozen rule. Paper 0/30.
"""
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

# ================= 5616 随机对照放大10000次 (appended; engine above verbatim 5601) =================
# 口径(与5602同入场日同笔数随机对照同式,全窗放大):复制中位种子成交表(入场日/每日笔数/槽位归属),
# 每入场日从当日随机池无放回抽同等笔数(同日不重复,跨日可重复,不排斥已持仓,池含62候选本身),
# 持10日跌停/停牌顺延至首个可卖日或样本末截尾,成本0.5% fac=P_exit/P_ent-0.005(与引擎同式)。
# 随机终值=同槽位资本复利 sum_j (1/8)*prod_{slot j} fac (固定入场表下与引擎终值同式);
# 另报槽权对数子乘积 exp(sum log fac/8) (5602口径)作可比量。主池:主板非ST(PIT)价>=3有交易非涨停封死;
# 敏感性池:去掉价>=3(纯主板非ST有交易非涨停封死)。5547原文件本地未核实,故两口径+前1000子集一并报。
assert pool_count(cands_base) == 6258, pool_count(cands_base)
print(f'62 pool baseline={pool_count(cands_base)}', flush=True)

def run62_slot(seed, cands, cost):
    """run62逐字逻辑,仅trades多记槽位j;与run62同种子结果须逐笔一致(assert)。"""
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e-s+1); trades = []
    for t in range(s, e+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                r = P_coarse[t, i]/P_coarse[ent[j], i]-1; fac = 1 + r - cost
                cap[j] *= fac; trades.append((int(ent[j]), int(i), float(fac), int(t), int(j), False)); hold[j] = -1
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
    for j in range(K):  # 样本末未离场持仓:按eq盯市口径记fac=P[e]/P[ent](不扣成本),open=True
        if hold[j] >= 0:
            trades.append((int(ent[j]), int(hold[j]), float(P_coarse[e, hold[j]]/P_coarse[ent[j], hold[j]]), int(e), int(j), True))
    return eq, trades

terms, eqs, all_tr = [], [], []
for sd in range(30):
    eq, trades = run62(sd, cands_base, 0.005)
    terms.append(eq[-1]); eqs.append(eq); all_tr.append(trades)
terms = np.array(terms); med = float(np.median(terms)); ms = int(np.argsort(terms)[15])
assert abs(med - 2.7307) < 5e-5, med
print(f'ASSERT reproduce_5601_baseline_med@0.5%={med:.4f} OK p10={np.percentile(terms,10):.4f} '
      f'p90={np.percentile(terms,90):.4f} median_seed={ms} median_seed_terminal={terms[ms]:.4f} '
      f'trades_med={np.median([len(t) for t in all_tr]):.0f}', flush=True)
eq_ms, tr_ms = run62_slot(ms, cands_base, 0.005)
assert np.allclose(eq_ms, eqs[ms]) and [(a,b,c,d) for a,b,c,d,_,o in tr_ms if not o] == all_tr[ms]
# 槽位复利恒等式:终值 = sum_j (1/8) prod fac(slot j)
slot_prod_strat = np.array([np.prod([fac for _,_,fac,_,j,_ in tr_ms if j == jj]) for jj in range(8)])
assert abs(slot_prod_strat.mean() - terms[ms]) < 1e-9, (slot_prod_strat.mean(), terms[ms])
strat_sub = math.exp(sum(math.log(fac) for _,_,fac,_,_,_ in tr_ms)/8)
slot_trades_all=[run62_slot(sd, cands_base, 0.005)[1] for sd in range(30)]
strat_sub_med = float(np.median([math.exp(sum(math.log(x[2]) for x in tr)/8) for tr in slot_trades_all]))
def weekly_t(trades):
    wk = {}
    for en, fac in trades:
        y, w, _ = dt.date.fromisoformat(days[en]).isocalendar()
        wk[(y, w)] = wk.get((y, w), 0.0) + math.log(fac)
    x = np.array(list(wk.values()))
    return len(x), float(x.mean()/(x.std(ddof=1)/math.sqrt(len(x))))
nw_ms, wt_ms = weekly_t([(x[0], x[2]) for x in tr_ms if not x[5]])
print(f'WEEKLY median_seed={ms} weeks={nw_ms} weekly_t={wt_ms:.2f}', flush=True)
sched = {}
for en, i, fac, ex, j, o in tr_ms: sched.setdefault(en, []).append(j)
print(f'SCHED median_seed={ms} trades={len(tr_ms)} entry_days={len(sched)} '
      f'slot_trades={[sum(1 for x in tr_ms if x[4]==jj) for jj in range(8)]} open_at_end={sum(1 for x in tr_ms if x[5])} '
      f'strat_terminal_seed={terms[ms]:.4f} strat_terminal_med30={med:.4f} '
      f'strat_subprod_seed={strat_sub:.4f} strat_subprod_med30={strat_sub_med:.4f}', flush=True)

sellable = traded & ~dnS
next_sell = np.full((T+1, N), e+1, dtype=int)
for t in range(T-1, -1, -1):
    next_sell[t] = np.where(sellable[t], t, next_sell[t+1])

# ================= 5755: 1000 reps, same holdings count & same turnover =================
# Holdings/turnover identity: within a schedule, random arm copies entry days, entries per day,
# slot assignment and trade count exactly (asserted via schedule arrays); each random trade holds
# 10d then defers to first sellable day (exit date may differ by stock, exit count identical,
# open-at-end marked like engine eq, no cost). Turnover = entries (and exits) per schedule.
def sched_metrics(tr):
    ent_days = sorted(set(x[0] for x in tr))
    slot_days = sum((x[3]-x[0]) for x in tr)  # [entry, exit) slot-days; open trades exit=e
    daily_hold = np.zeros(e-s+1, int)
    for en,i,fac,ex,j,o in tr:
        daily_hold[en-s:max(ex-s, en-s+1)] += 1
    yrs_span = (e-s+1)/252.0
    return dict(trades=len(tr), entry_days=len(ent_days), open_end=sum(1 for x in tr if x[5]),
                slot_trades=[sum(1 for x in tr if x[4]==jj) for jj in range(8)],
                slot_days=int(slot_days), hold_mean=float(daily_hold.mean()), hold_max=int(daily_hold.max()),
                hold_ge1_share=float((daily_hold>=1).mean()), entries_per_year=len(tr)/yrs_span)
m_ms = sched_metrics(tr_ms)
print(f"HOLD_TURN median_sched trades={m_ms['trades']} entry_days={m_ms['entry_days']} open_end={m_ms['open_end']} "
      f"slot_trades={m_ms['slot_trades']} slot_days={m_ms['slot_days']} daily_hold_mean={m_ms['hold_mean']:.3f} "
      f"daily_hold_max={m_ms['hold_max']} hold_ge1_share={m_ms['hold_ge1_share']:.4f} entries_per_year={m_ms['entries_per_year']:.1f}", flush=True)
m_all = [sched_metrics(tr) for tr in slot_trades_all]
for k in ('trades','entry_days','slot_days','hold_mean','entries_per_year'):
    v = np.array([m[k] for m in m_all], float)
    print(f"HOLD_TURN 30sched {k} min={v.min():.3f} med={np.median(v):.3f} max={v.max():.3f}", flush=True)

# strategy cost sensitivity + drawdown/segments/yearly (recomputed, median over 30 seeds)
for cost in (0.0025, 0.01):
    tc = np.array([run62(sd, cands_base, cost)[0][-1] for sd in range(30)])
    print(f"STRAT_COST cost={cost:.2%} term_med={np.median(tc):.4f} p10={np.percentile(tc,10):.4f} p90={np.percentile(tc,90):.4f}", flush=True)
dds = [float(np.min(eq/np.maximum.accumulate(eq)-1)) for eq in eqs]
print(f"STRAT_DD med={np.median(dds):.4f} p10={np.percentile(dds,10):.4f} p90={np.percentile(dds,90):.4f}", flush=True)
for nm, cond in (('21-23', lambda y: y<=2023), ('24-26', lambda y: y>=2024)):
    vals=[float(np.prod([x[2] for x in tr if not x[5] and cond(int(yrs[x[0]]))])**(1/8)) for tr in slot_trades_all]
    print(f"SEG {nm} approx_slotlog_med={np.median(vals):.4f}", flush=True)
for y in range(2021,2027):
    vals=[float(np.prod([x[2] for x in tr if not x[5] and int(yrs[x[0]])==y])**(1/8)) if any(not x[5] and int(yrs[x[0]])==y for x in tr) else np.nan for tr in slot_trades_all]
    cnt=np.mean([sum(1 for x in tr if not x[5] and int(yrs[x[0]])==y) for tr in slot_trades_all])
    print(f"YEAR {y} trades_mean={cnt:.1f} approx_slotlog_med={np.nanmedian(vals):.4f}", flush=True)


# ================= 5756 rolling 12m train -> 3m test =================
# Calendar quarters: test starts 2022-01, step 3m, last test 2026-09..2026-11 (sample end
# 2026-11-30). Train = 12 calendar months immediately before test start. No parameter is
# estimated on train (frozen rule); train subproduct printed only as stability reference.
# Trades attributed by entry date; exit may spill ~10d+deferral past test end (not purged).
def add_months(y, m, k):
    m2 = m - 1 + k; return y + m2//12, m2 % 12 + 1
def ym_idx(y, m):  # first trading-day index with date >= y-m-01
    tgt = f"{y:04d}-{m:02d}-01"
    for i, d_ in enumerate(days):
        if d_ >= tgt: return i
    return len(days)
def win_stats(tr, lo, hi):  # entry in [lo,hi), closed trades only
    sel = [x for x in tr if not x[5] and lo <= x[0] < hi]
    if not sel: return None
    sub = math.exp(sum(math.log(x[2]) for x in sel)/8)
    win = float(np.mean([x[2] > 1 for x in sel]))
    wk = {}
    for x in sel:
        y_, w_, _ = dt.date.fromisoformat(days[x[0]]).isocalendar()
        wk[(y_, w_)] = wk.get((y_, w_), 0.0) + math.log(x[2])/8
    xv = np.array(list(wk.values()))
    wt = float(xv.mean()/(xv.std(ddof=1)/math.sqrt(len(xv)))) if len(xv) > 2 and xv.std(ddof=1) > 0 else float('nan')
    return dict(n=len(sel), sub=sub, win=win, weeks=len(xv), wt=wt,
                spill=sum(1 for x in sel if x[3] >= hi))
windows = []
ty, tm = 2022, 1
while True:
    ey, em = add_months(ty, tm, 3)
    if (ey, em) > (2026, 12): break
    sy, sm = add_months(ty, tm, -12)
    windows.append(((sy, sm), (ty, tm), (ey, em)))
    ty, tm = ey, em
print(f'ROLL windows={len(windows)} train12m_test3m_step3m frozen_no_reestimate=1', flush=True)
rows = []
for (sy, sm), (ty, tm), (ey, em) in windows:
    tr_lo, te_lo, te_hi = ym_idx(sy, sm), ym_idx(ty, tm), min(ym_idx(ey, em), e+1)
    trs = [win_stats(tr, tr_lo, te_lo) for tr in slot_trades_all]
    tes = [win_stats(tr, te_lo, te_hi) for tr in slot_trades_all]
    def med(k, arr): return float(np.median([a[k] for a in arr if a]))
    def pct(k, arr, q): return float(np.percentile([a[k] for a in arr if a], q))
    r = dict(train=f"{sy:04d}-{sm:02d}..{ty:04d}-{tm:02d}", test=f"{ty:04d}-{tm:02d}..{ey:04d}-{em:02d}",
             test_days=f"{days[te_lo]}..{days[te_hi-1]}",
             train_sub=med('sub', trs), n=med('n', tes), sub=med('sub', tes),
             p10=pct('sub', tes, 10), p90=pct('sub', tes, 90), win=med('win', tes),
             weeks=med('weeks', tes), wt=med('wt', tes), spill=med('spill', tes),
             seed_win=float(np.mean([a['sub'] > 1 for a in tes if a])))
    rows.append(r)
    print(f"ROLL test={r['test']} days={r['test_days']} train={r['train']} train_sub_med={r['train_sub']:.4f} "
          f"n_med={r['n']:.0f} test_sub_med={r['sub']:.4f} p10={r['p10']:.4f} p90={r['p90']:.4f} "
          f"trade_win_med={r['win']:.4f} seed_win_share={r['seed_win']:.3f} weeks_med={r['weeks']:.0f} "
          f"weekly_t_med={r['wt']:.2f} exit_spill_med={r['spill']:.0f}", flush=True)
subs = np.array([r['sub'] for r in rows]); logs = np.log(subs)
win_rate = float(np.mean(subs > 1))
t_win = float(logs.mean()/(logs.std(ddof=1)/math.sqrt(len(logs))))
print(f'ROLL_SUM windows={len(rows)} win_windows={int((subs>1).sum())}/{len(rows)} win_rate={win_rate:.4f} '
      f'log_sub_mean={logs.mean():.4f} log_sub_sd={logs.std(ddof=1):.4f} t_across_windows={t_win:.2f} '
      f'prod_test_subs={float(np.prod(subs)):.4f} sub_med={float(np.median(subs)):.4f} '
      f'sub_min={subs.min():.4f} sub_max={subs.max():.4f}', flush=True)
# pooled test-period (2022-01..2026-11) per seed: subproduct, trade win, weekly t
lo_all = ym_idx(2022, 1)
pool = [win_stats(tr, lo_all, ym_idx(2026,10)) for tr in slot_trades_all]  # window-covered entries only; 2026-10..11 incomplete quarter excluded
for k in ('n', 'sub', 'win', 'weeks', 'wt'):
    v = np.array([a[k] for a in pool], float)
    print(f'ROLL_POOL 2022-01..2026-09entry {k} med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}', flush=True)
# first-half vs second-half test windows
h = len(rows)//2
for nm, part in (('first_half', rows[:h]), ('second_half', rows[h:])):
    ls = np.log([r['sub'] for r in part])
    print(f"ROLL_HALF {nm} windows={len(part)} {part[0]['test'].split('..')[0]}..{part[-1]['test'].split('..')[1]} win_rate={float(np.mean(np.exp(ls)>1)):.4f} "
          f"prod={float(np.exp(ls.sum())):.4f} t={float(ls.mean()/(ls.std(ddof=1)/math.sqrt(len(ls)))):.2f}", flush=True)
print('NOTE frozen rule no trainable params: train window freeze-only, no re-estimation; '
      'rule selected on full sample so rolling split != true OOS for discovery; '
      '5602 yearly segments in-sample not true OOS (background, not recomputed); paper 0/30')
print(f'ELAPSED_SEC {time.time()-t0:.1f}')
print('formal_pass=0')
print('DONE 5756')
