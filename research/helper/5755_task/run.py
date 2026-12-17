#!/usr/bin/env python3
"""5755 random control 1000 reps: same holdings count & same turnover as 62 frozen (2.7307).
Engine head verbatim 5616/5601 (SHA gate, v2 window, 8 slots, burst-day skip, next-close buy hold10 defer, 30 seeds).
Arm A bridge: fixed median-seed schedule (5616 caliber), 1000 reps, new seed, same seed logic
(single rng, entry-day order, vectorized draws, same-day dedup resample).
Arm B main: each of 1000 reps draws one of 30 frozen schedules uniformly, then random stocks
with identical entry-day counts/slot assignment/trade count within that schedule (holdings &
turnover distribution incl. schedule variation; 5616 conditioned on median schedule only).
Random pool: main-board PIT non-ST price>=3 traded not sealed limit-up (5616 main pool);
sensitivity arm A-noprice drops price>=3. Cost 0.5% only for random. formal_pass=0, percentile only.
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

def run_random_sched(tr, reps, seed, price_floor=True):
    """5616 seed logic generalized to any frozen schedule: single rng, entry-day order,
    vectorized (reps x k) draws, same-day dedup by whole-row resample."""
    rng = np.random.default_rng(seed)
    trade_slot = np.array([x[4] for x in tr]); trade_open = np.array([x[5] for x in tr])
    cols_by_day = {}
    for c,(en,i,fac,ex,j,o) in enumerate(tr): cols_by_day.setdefault(en, []).append(c)
    logfac = np.empty((reps, len(tr))); pool_sizes=[]
    for t in sorted(cols_by_day):
        cols = cols_by_day[t]; k=len(cols)
        m = main & traded[t] & (ISST[t] < 0.5) & ~luS[t]
        if price_floor: m = m & (Cf[t] >= 3)
        pool = np.where(m)[0]; pool_sizes.append(len(pool))
        idx = rng.integers(0, len(pool), size=(reps, k))
        if k > 1:
            for _ in range(100):
                srt = np.sort(idx, axis=1)
                badrows = np.where((srt[:,1:]==srt[:,:-1]).any(axis=1))[0]
                if len(badrows)==0: break
                idx[badrows] = rng.integers(0, len(pool), size=(len(badrows), k))
            else: raise RuntimeError('dedup resample not converged')
        picks = pool[idx]
        ex = np.minimum(next_sell[min(t+10, e+1), picks], e)
        facs = P_coarse[ex, picks]/P_coarse[t, picks] - 0.005
        oc = [q for q,c in enumerate(cols) if trade_open[c]]
        if oc: facs[:, oc] = P_coarse[e, picks[:,oc]]/P_coarse[t, picks[:,oc]]
        assert np.all(facs > 0)
        logfac[:, cols] = np.log(facs)
    sub = np.exp(logfac.sum(axis=1)/8)
    term = np.zeros(reps)
    for jj in range(8):
        term += 0.125*np.exp(logfac[:, trade_slot==jj].sum(axis=1))
    return term, sub, pool_sizes

def pct_report(name, rand, strat):
    rand=np.asarray(rand,float)
    if np.isscalar(strat): n_ge=int((rand>=strat).sum()); strat_s=f"{strat:.4f}"
    else: n_ge=int((rand>=np.asarray(strat)).sum()); strat_s="paired"
    n=len(rand); pctile=(n-n_ge)/n*100; p_raw=n_ge/n; p_adj=(n_ge+1)/(n+1)
    se_pp=math.sqrt(p_adj*(1-p_adj)/n)*100
    from math import comb, log
    def binom_cdf_le(k,n,p):
        if p<=0: return 1.0
        if p>=1: return 0.0 if k<n else 1.0
        ts=[log(comb(n,i))+i*log(p)+(n-i)*log(1-p) for i in range(k+1)]
        mx=max(ts); return math.exp(mx)*sum(math.exp(x-mx) for x in ts)
    if n_ge==0: p_lo=0.0
    else:
        lo,hi=0.0,1.0
        for _ in range(50):
            mid=(lo+hi)/2
            if binom_cdf_le(n_ge-1,n,mid)>0.975: lo=mid
            else: hi=mid
        p_lo=(lo+hi)/2
    lo,hi=0.0,1.0
    for _ in range(50):
        mid=(lo+hi)/2
        if binom_cdf_le(n_ge,n,mid)>0.025: lo=mid
        else: hi=mid
    p_hi=(lo+hi)/2
    half=n//2
    if np.isscalar(strat):
        pct_h=[float((rand[:half]<strat).mean()*100), float((rand[half:]<strat).mean()*100)]
    else:
        st=np.asarray(strat); pct_h=[float((rand[:half]<st[:half]).mean()*100), float((rand[half:]<st[half:]).mean()*100)]
    print(f"PCT {name} strat={strat_s} rand_med={np.median(rand):.4f} p10={np.percentile(rand,10):.4f} "
          f"p90={np.percentile(rand,90):.4f} p99={np.percentile(rand,99):.4f} max={rand.max():.4f} "
          f"n_ge={n_ge}/{n} pctile={pctile:.2f} p_raw={p_raw:.5f} p_adj={p_adj:.5f} mc_se_pp={se_pp:.3f} "
          f"cp95_p=[{p_lo:.5f},{p_hi:.5f}] pctile_halves={pct_h[0]:.2f}/{pct_h[1]:.2f}", flush=True)
    return pctile

REPS=1000
# Arm A: bridge = 5616 caliber (fixed median schedule), independent 1000 reps, new seeds
for label, pf, seed in (('A_fixed_median_ge3', True, 57550101), ('A_fixed_median_noprice', False, 57550103)):
    term_r, sub_r, ps = run_random_sched(tr_ms, REPS, seed, pf)
    print(f"RAND {label} reps={REPS} seed={seed} pool_size_med={np.median(ps):.0f} min={min(ps)} max={max(ps)} term_med={np.median(term_r):.4f} sub_med={np.median(sub_r):.4f}", flush=True)
    pct_report(f"{label}_terminal_vs_med30", term_r, med)
    pct_report(f"{label}_terminal_vs_medianseed", term_r, float(terms[ms]))
    pct_report(f"{label}_subprod_vs_med30", sub_r, strat_sub_med)

# Arm B main: schedule-mixture (draw 1 of 30 frozen schedules per rep), same holdings/turnover per rep
alloc = np.random.default_rng(57550102).integers(0, 30, size=REPS)
counts = np.bincount(alloc, minlength=30)
print(f"ALLOC B_schedule_mixture seed=57550102 counts_min={counts.min()} counts_med={np.median(counts):.0f} counts_max={counts.max()} counts={counts.tolist()}", flush=True)
term_b=np.empty(REPS); sub_b=np.empty(REPS); ps_all=[]
for sd in range(30):
    pos=np.where(alloc==sd)[0]
    if len(pos)==0: continue
    tr_c, sub_c, ps = run_random_sched(slot_trades_all[sd], len(pos), 57551000+sd, True)
    term_b[pos]=tr_c; sub_b[pos]=sub_c; ps_all+=ps
print(f"RAND B_schedule_mixture_ge3 reps={REPS} pool_size_med={np.median(ps_all):.0f} term_med={np.median(term_b):.4f} sub_med={np.median(sub_b):.4f}", flush=True)
pct_report("B_mixture_terminal_vs_med30", term_b, med)
pct_report("B_mixture_terminal_vs_paired_schedule", term_b, terms[alloc])
pct_report("B_mixture_subprod_vs_med30", sub_b, strat_sub_med)
# turnover/holdings actually realized in arm B reps (from drawn schedules)
rep_trades=np.array([m_all[sd]['trades'] for sd in alloc],float)
rep_hold=np.array([m_all[sd]['hold_mean'] for sd in alloc],float)
rep_epy=np.array([m_all[sd]['entries_per_year'] for sd in alloc],float)
print(f"HOLD_TURN B_reps trades_med={np.median(rep_trades):.0f} trades_range=[{rep_trades.min():.0f},{rep_trades.max():.0f}] "
      f"daily_hold_mean_med={np.median(rep_hold):.3f} entries_per_year_med={np.median(rep_epy):.1f}", flush=True)
print("NOTE 5616_fixed_median_10000pctile=99.75 first1000subset=99.70; 5755A is independent 1000 (new seed), 5755B adds schedule variation; percentile only, multiple-testing Bonferroni p=1 background (4019, not recomputed here)")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
print("formal_pass=0")
print("DONE 5755")
