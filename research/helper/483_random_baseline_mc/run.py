#!/usr/bin/env python3
"""483 随机基准蒙特卡洛: 同换手同持有期随机选股1000次, 策略终值分位.

两策略, 口径承478(冷门干净)/359(W4), 本项实算不照抄:
 冷门62干净: 主板含退市, PIT isST, elig[s]内 r20分位>0.6 & amt20<=0.2 &
   off60<=0.2, 门above[s], t=s+1收盘买跳封涨停/停牌, 8槽等权持10日收盘卖
   (封跌停/停牌顺延), 候选不足留现金. 策略1000种子(向量化, 同478引擎逻辑).
 W4: t-1涨停且t-2未涨停, rp60<=0.5, PIT非ST, 前收>=3, t开盘/前收∈[0.96,0.97]
   买, en+1收盘卖(缺失/跌停顺延), 单票1万100股取整顺序交易. 策略1000抽取.
随机基准(同换手同持有期, 本项设计): 取策略@0.5%中位终值那次抽取的实际成交
 日程(冷门: 每笔入场日+槽位; W4: 每笔入场日)为固定日程, 随机1000次只换股票
 身份: 冷门从同日同资格池 elig[t-1]&traded[t]&~封涨停[t] 均匀抽(剔已持仓重抽),
 同槽资本复利/持10日/顺延/成本全同 -> 笔数与日程与中位策略逐笔相同(顺延致
 槽忙时排队至槽空当日入场, 计数打印); W4 A臂资格匹配池/B臂同低开带池(剔真
 候选, 承359池定义), 同入场日/持至en+1/取整/成本, f<=0或无有效退出重抽计数.
 这样换手(笔数/时点/槽位)与持有期与策略严格同, 只随机化选股身份; 与402
 (同引擎资格池, 随机占槽更高)/359(同入场日集顺序引擎)互为对照, 数字不照抄.
分位: 策略中位终值在1000随机终值中的百分位 + p_plus1=(1+#随机>=中位)/1001
 + 两两P(随机>=策略一次抽取) + 策略p10分位. 三档成本0.25/0.5/1%往返逐笔扣.
两段独立重置(策略1000+随机1000/段), 冷门逐年独立重置同法, W4逐年为连续组合
 年因子. 周t: 冷门日曲线ISO周对数收益, W4按入场周归属(承359), 中位抽取曲线
 vs随机中位曲线/vs主板等权(472/280同式). 无参数搜索. 纸面, 不下单.
"""
import os, hashlib, datetime as dt, time, math
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
NSIM = 1000
COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ["0.25%", "0.5%", "1%"]
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)
print(f"MANIFEST nsim={NSIM} strategies=cold62clean+W4 random_arms=cold_sched1+W4_A+W4_B "
      f"windows=full+2segments(+cold6years) trials=2 fixed rules, no parameter search, total_sims=27000 (cold 9windows x2arms x1000 + W4 3windows x3arms x1000); "
      f"seeds cold_strat=483101 cold_rand=483102 w4_strat=483201 w4_randA=483202 w4_randB=483203 (seg/yr offsets)")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
mask = elig & (pr > 0.6) & (pa <= 0.2) & (po <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m_ = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_[t]].mean() if m_[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
di = {x: i for i, x in enumerate(days)}
S, E = di["2021-01-04"], di["2026-11-30"]
yrs = np.array([int(x[:4]) for x in days])
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1}")
base = int(elig[S-1:E-1].sum())
print(f"FUNNEL_COLD elig_signal_stockdays={base} per_day={base/(E-S-1):.1f} "
      f"mask={int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S-1):.2f} "
      f"zero_cand_days={int((mask[S-1:E-1].sum(1)==0).sum())}/{E-S-1} gate_above_s_days={int(above[S-1:E-1].sum())}")
cand = [None]*T; gate = np.zeros(T, bool); gate[S:E] = above[S-1:E-1]
for t in range(S, E):
    if above[t-1]:
        idx = np.where(mask[t-1] & traded[t] & ~luS[t])[0]
        if len(idx): cand[t] = idx
print(f"FUNNEL_COLD cand_total={sum(len(c) for c in cand if c is not None)} cand_days={sum(c is not None for c in cand)} "
      f"cand_per_candday={np.mean([len(c) for c in cand if c is not None]):.2f} cand_max={max(len(c) for c in cand if c is not None)}")

# ---------- cold vectorised slot engine (478 logic) ----------
def cold_strat(start, end, seed, nsim=NSIM, K=8, Hd=10):
    rng = np.random.default_rng(seed)
    cap = np.full((nsim, K, 3), 1.0/K); hold = np.full((nsim, K), -1, dtype=int)
    ent = np.zeros((nsim, K), dtype=int); exd = np.zeros((nsim, K), dtype=int)
    ntr = np.zeros(nsim, dtype=int); occ = 0.0
    curve = np.ones((nsim, end-start+1)); peak = np.ones((nsim, 3)); mdd = np.zeros((nsim, 3))
    entry_pick = np.full((end-start+1, nsim, K), -1, dtype=np.int32)
    for t in range(start, end+1):
        hc = np.maximum(hold, 0)
        can_exit = (hold >= 0) & (t >= exd) & (((traded[t][hc]) & (~dnS[t][hc])) | (t == end))
        if can_exit.any():
            fac = (P[t][hc]/P[ent, hc])[:, :, None] - COSTS[None, None, :]
            cap = np.where(can_exit[:, :, None], cap*fac, cap)
            ntr += can_exit.sum(1); hold = np.where(can_exit, -1, hold)
        if t < end and gate[t] and cand[t] is not None:
            free = hold < 0
            if free.any():
                c = cand[t]; order = np.argsort(rng.random((nsim, len(c))), axis=1)
                corder = c[order]  # (nsim, L) random priority
                picked_today = np.full((nsim, K), -1, dtype=int)
                for j in range(K):
                    need = free[:, j].copy()
                    if not need.any(): continue
                    for r_ in range(len(c)):
                        if not need.any(): break
                        pick = corder[:, r_]
                        clash = (hold == pick[:, None]).any(1) | (picked_today == pick[:, None]).any(1)
                        take = need & ~clash
                        if take.any():
                            hold[take, j] = pick[take]; ent[take, j] = t; exd[take, j] = t+Hd
                            picked_today[take, j] = pick[take]
                            entry_pick[t-start, take, j] = pick[take]
                            need = need & ~take
        occ += (hold >= 0).mean()
        hc = np.maximum(hold, 0)
        mark = np.where(hold >= 0, P[t][hc]/P[ent, hc], 1.0)
        eq = (cap*mark[:, :, None]).sum(1)
        curve[:, t-start] = eq[:, 1]
        peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq/peak-1)
    return dict(fin=eq, mdd=mdd, ntr=ntr, occ=occ/(end-start+1), curve=curve, entry_pick=entry_pick)

_pool_cache = {}
def cold_pool(t):
    if t not in _pool_cache:
        _pool_cache[t] = np.where(elig[t-1] & traded[t] & ~luS[t])[0]
    return _pool_cache[t]

def cold_random_sched(sched, start, end, seed, nsim=NSIM, K=8, Hd=10):
    rng = np.random.default_rng(seed)
    cap = np.full((nsim, K, 3), 1.0/K); hold = np.full((nsim, K), -1, dtype=int)
    ent = np.zeros((nsim, K), dtype=int); exd = np.zeros((nsim, K), dtype=int)
    ntr = np.zeros(nsim, dtype=int); occ = 0.0; queued_simtrades = 0; resampled = 0
    curve = np.ones((nsim, end-start+1)); peak = np.ones((nsim, 3)); mdd = np.zeros((nsim, 3))
    by_day = {}
    for (t, j) in sched: by_day.setdefault(t, []).append(j)
    pending = []  # [t_sched, slot, done_mask]
    for t in range(start, end+1):
        hc = np.maximum(hold, 0)
        can_exit = (hold >= 0) & (t >= exd) & (((traded[t][hc]) & (~dnS[t][hc])) | (t == end))
        if can_exit.any():
            fac = (P[t][hc]/P[ent, hc])[:, :, None] - COSTS[None, None, :]
            cap = np.where(can_exit[:, :, None], cap*fac, cap)
            ntr += can_exit.sum(1); hold = np.where(can_exit, -1, hold)
        for j in by_day.get(t, []): pending.append([t, j, np.zeros(nsim, bool)])
        if t < end and pending:
            still = []
            for item in pending:
                t_sched, j, done = item
                free = (~done) & (hold[:, j] < 0)
                if free.any():
                    pool = cold_pool(t)
                    pick = pool[rng.integers(len(pool), size=nsim)]
                    for _ in range(20):
                        clash = free & (hold == pick[:, None]).any(1)
                        if not clash.any(): break
                        resampled += int(clash.sum())
                        pick = np.where(clash, pool[rng.integers(len(pool), size=nsim)], pick)
                    hold[free, j] = pick[free]; ent[free, j] = t; exd[free, j] = t+Hd
                    done = done | free
                    if t > t_sched: queued_simtrades += int(free.sum())
                if not done.all(): still.append([t_sched, j, done])
            pending = still
        occ += (hold >= 0).mean()
        hc = np.maximum(hold, 0)
        mark = np.where(hold >= 0, P[t][hc]/P[ent, hc], 1.0)
        eq = (cap*mark[:, :, None]).sum(1)
        curve[:, t-start] = eq[:, 1]
        peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq/peak-1)
    left = sum(int((~it[2]).sum()) for it in pending)
    return dict(fin=eq, mdd=mdd, ntr=ntr, occ=occ/(end-start+1), curve=curve,
                queued=queued_simtrades, resampled=resampled, pending_left_simtrades=left)

def summ(fin, mdd, ntr, ci):
    f = fin[:, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mean={f.mean():.4f} mdd_med={np.median(mdd[:,ci]):.4f} ntr_med={int(np.median(ntr))} ntr_mean={ntr.mean():.1f}")

def pctile_report(strat_fin, rand_fin, label):
    for ci in range(3):
        b, rr = strat_fin[:, ci], rand_fin[:, ci]
        med = float(np.median(b)); ge = int((rr >= med).sum())
        srt = np.sort(rr)
        per_draw = 100.0*np.searchsorted(srt, b, side="left")/len(rr)
        pair_ge = 1.0 - float(np.mean(np.searchsorted(srt, b, side="left")/len(rr)))
        print(f"PERCENTILE {label} cost={CLAB[ci]} strat_med={med:.4f} pctile_in_random={100*np.mean(rr<med):.2f} "
              f"rand_ge_med={ge}/{len(rr)} p_plus1={(1+ge)/(len(rr)+1):.5f} "
              f"strat_p10={np.percentile(b,10):.4f} strat_p10_pctile={100*np.mean(rr<np.percentile(b,10)):.2f} "
              f"per_draw_pctile_med={np.median(per_draw):.2f} per_draw_pctile_p10={np.percentile(per_draw,10):.2f} "
              f"share_draws_pctile>=95={np.mean(per_draw>=95):.4f} pairwise_P(rand>=strat)={pair_ge:.5f} "
              f"rand_med={np.median(rr):.4f} rand_p90={np.percentile(rr,90):.4f} rand_p95={np.percentile(rr,95):.4f} rand_p99={np.percentile(rr,99):.4f} rand_max={rr.max():.4f}")

def cold_window(label, start, end, seed_off):
    st = cold_strat(start, end, 483101+seed_off)
    med_sim = int(np.argsort(st["fin"][:, 1])[NSIM//2])
    ep = st["entry_pick"][:, med_sim, :]
    sched = [(start+i, j) for i in range(ep.shape[0]) for j in range(ep.shape[1]) if ep[i, j] >= 0]
    print(f"COLD {label} {days[start]}..{days[end]} strat1000 occ_slots={st['occ']*8:.2f}/8 ref_med_sim={med_sim} "
          f"ref_fin05={st['fin'][med_sim,1]:.4f} sched_trades={len(sched)} sched_days={len(set(t for t,_ in sched))}")
    for ci in range(3): print(f"COLD {label} STRAT cost={CLAB[ci]}: {summ(st['fin'],st['mdd'],st['ntr'],ci)}")
    rd = cold_random_sched(sched, start, end, 483102+seed_off)
    print(f"COLD {label} RAND_sched occ_slots={rd['occ']*8:.2f}/8 queued_simtrades={rd['queued']} resampled_clash={rd['resampled']} "
          f"pending_left_simtrades={rd['pending_left_simtrades']} pool_mean={np.mean([len(cold_pool(t)) for t in set(t for t,_ in sched)]):.1f}")
    for ci in range(3): print(f"COLD {label} RAND cost={CLAB[ci]}: {summ(rd['fin'],rd['mdd'],rd['ntr'],ci)}")
    pctile_report(st["fin"], rd["fin"], f"COLD_{label}")
    return st, rd, med_sim

cold_full = cold_window("FULL", S, E, 0)
print("ANCHOR478 cold clean 30seed med 0.25/0.5/1% = 2.3819/1.9264/1.2667 (compare strat1000 above)", flush=True)
seg_defs = [("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")]
cold_segs = {}
for i, (lab, a, b) in enumerate(seg_defs):
    s0 = di[next(x for x in days if x >= a)]; e0 = max(k for k, x in enumerate(days) if x <= b)
    cold_segs[lab] = cold_window(lab, s0, e0, 100*(i+1))
for y in range(2021, 2027):
    s0 = S if y == 2021 else di[next(x for x in days if x >= f"{y}-01-01")]
    e0 = E if y == 2026 else max(k for k, x in enumerate(days) if x <= f"{y}-12-31")
    cold_window(f"Y{y}", s0, e0, 1000+100*(y-2021))

# ---------- EW baseline (472/280 same formula) ----------
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
elig_b = np.zeros_like(valid); elig_b[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_b.sum(1)
r_b = np.where(cnt > 0, np.where(elig_b, R, 0).sum(1)/np.maximum(cnt, 1), 0.0)
ew_eq = np.cumprod(1+r_b[S:E+1]); ew_pk = np.maximum.accumulate(ew_eq)
print(f"BENCH_EW gross_term={ew_eq[-1]:.4f} mdd={(ew_eq/ew_pk-1).min():.4f} "
      f"seg21-23={ew_eq[di['2023-12-29']-S]:.4f} seg24-26={ew_eq[-1]/ew_eq[di['2023-12-29']-S]:.4f} "
      f"yearly_gross=" + " ".join(f"y{y}={np.prod(1+r_b[(yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E)]):.4f}" for y in range(2021, 2027)))

def weekly_lr(dates, lr):
    out = {}
    for x, v in zip(dates, lr):
        kk = dt.date.fromisoformat(x).isocalendar()[:2]; out[kk] = out.get(kk, 0.0)+v
    return out

def weekly_t(label, dates, lr_a, lr_b, bname):
    wa = weekly_lr(dates, lr_a); wb = weekly_lr(dates, lr_b)
    keys = sorted(set(wa) & set(wb))
    a = np.array([wa[k] for k in keys]); b = np.array([wb[k] for k in keys]); ex = a-b
    tt, pp = stats.ttest_1samp(ex, 0)
    print(f"WEEKLY {label} vs {bname}: n_weeks={len(keys)} a_wk_mean={a.mean()*100:.4f}% b_wk_mean={b.mean()*100:.4f}% "
          f"excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")

st, rd, med_sim = cold_full
rand_med_sim = int(np.argsort(rd["fin"][:, 1])[NSIM//2])
dd = days[S+1:E+1]
lr_st = np.diff(np.log(np.maximum(st["curve"][med_sim], 1e-12)))
lr_rd = np.diff(np.log(np.maximum(rd["curve"][rand_med_sim], 1e-12)))
lr_ew = np.log1p(r_b[S+1:E+1])
weekly_t("COLD_FULL_medcurve@0.5%", dd, lr_st, lr_rd, "RAND_medcurve")
weekly_t("COLD_FULL_medcurve@0.5%", dd, lr_st, lr_ew, "EW_gross")
weekly_t("COLD_FULL_randmedcurve@0.5%", dd, lr_rd, lr_ew, "EW_gross")

# ---------- W4 (359 definitions) ----------
LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60)/(H60-L60)
sig, poolA, poolB = {}, {}, {}
for t in range(2, T):
    if t < S or t >= E: continue
    candw = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                     & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if len(candw):
        op = O[t, candw]/Cf[t-1, candw]
        keep = candw[(op >= 0.96) & (op <= 0.97)]
        if len(keep): sig[t] = keep.astype(int)
for t in sorted(sig):
    bp = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(O[t]))[0]
    gap = O[t, bp]/Cf[t-1, bp]-1
    poolA[t] = bp[(gap > -0.095) & (gap < 0.095)]
    band = bp[(gap >= -0.04) & (gap <= -0.03)]
    poolB[t] = np.array([i for i in band if i not in set(sig[t].tolist())], dtype=int)
Kt = np.array([len(sig[t]) for t in sorted(sig)])
print(f"FUNNEL_W4 signals={int(Kt.sum())} entry_days={len(sig)} cand_per_day_mean={Kt.mean():.3f} med={np.median(Kt):.0f} max={Kt.max()} "
      f"poolA_mean={np.mean([len(v) for v in poolA.values()]):.1f} poolA_min={min(len(v) for v in poolA.values())} "
      f"poolB_mean={np.mean([len(v) for v in poolB.values()]):.1f} poolB_min={min(len(v) for v in poolB.values())} "
      f"poolB_empty={sum(1 for v in poolB.values() if len(v)==0)}")

def prep(cand_by_day):
    out = {}
    for en, idx in cand_by_day.items():
        idx = np.asarray(idx, dtype=int)
        x = np.full(len(idx), en+1, dtype=int)
        for _ in range(T):
            xc = np.minimum(x, T-1)
            badx = (x < T) & (~np.isfinite(C[xc, idx]) | (valid[xc, idx] & (R[xc, idx] <= -0.095)))
            if not badx.any(): break
            x = np.where(badx, x+1, x)
        ok = (x < T) & np.isfinite(C[np.minimum(x, T-1), idx]) & (x > en)
        xc = np.minimum(x, T-1)
        r = np.where(ok, C[xc, idx]/O[en, idx]-1, 0.0)
        p = O[en, idx]
        sh = np.where(np.isfinite(p) & (p > 0), (10000.0//(np.where(p > 0, p, np.nan)*100))*100, 0)
        f = np.where(sh > 0, sh*p/10000.0, 0.0)
        out[en] = (x, r, f, ok)
    return out
PREP = {"strat": prep(sig), "A": prep(poolA), "B": prep(poolB)}
CANDW = {"strat": sig, "A": poolA, "B": poolB}
for lab in PREP:
    tot = sum(len(v[0]) for v in PREP[lab].values())
    print(f"PREP_W4 {lab}: cand_entries={tot} no_valid_exit={sum(int((~v[3]).sum()) for v in PREP[lab].values())} "
          f"lot_f0={sum(int((v[2]<=0).sum()) for v in PREP[lab].values())}")

wk_key = {t: dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in range(S, E+1)}
weeks = sorted(set(wk_key.values())); wk_idx = {k: i for i, k in enumerate(weeks)}
ew_wk = np.zeros(len(weeks))
for t in range(S, E+1): ew_wk[wk_idx[wk_key[t]]] += math.log1p(r_b[t])

def w4_strat(entry_days, seed, nsim=NSIM):
    rng = np.random.default_rng(seed)
    free = np.full(nsim, S, dtype=int)
    eq = np.ones((nsim, 3)); peak = np.ones((nsim, 3)); mdd = np.zeros((nsim, 3))
    ntr = np.zeros(nsim, dtype=int); dropped = np.zeros(nsim, dtype=int)
    wk = np.zeros((nsim, len(weeks))); yr_log = np.zeros((nsim, 6))
    active_days = np.zeros((nsim, len(entry_days)), bool)
    for di_, en in enumerate(entry_days):
        idx = sig[en]; x, r, f, ok = PREP["strat"][en]
        j = rng.integers(len(idx), size=nsim)
        active = (en >= free) & ok[j]
        if not active.any(): continue
        free = np.where(active, x[j]+1, free)
        rec = active & (f[j] > 0); dropped += active & (f[j] <= 0)
        active_days[:, di_] = rec
        if rec.any():
            fac = np.where(rec[:, None], 1+f[j][:, None]*(r[j][:, None]-COSTS[None, :]), 1.0)
            eq *= fac; peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq/peak-1)
            ntr += rec; wk[:, wk_idx[wk_key[en]]] += np.log(fac[:, 1]); yr_log[:, yrs[en]-2021] += np.log(fac[:, 1])
    return dict(fin=eq, mdd=mdd, ntr=ntr, dropped=dropped, wk=wk, yr=np.exp(yr_log), active_days=active_days)

def w4_random_sched(sched_days, arm, seed, nsim=NSIM):
    rng = np.random.default_rng(seed)
    eq = np.ones((nsim, 3)); peak = np.ones((nsim, 3)); mdd = np.zeros((nsim, 3))
    wk = np.zeros((nsim, len(weeks))); yr_log = np.zeros((nsim, 6)); resampled = 0
    for en in sched_days:
        idx = CANDW[arm][en]; x, r, f, ok = PREP[arm][en]
        j = rng.integers(len(idx), size=nsim)
        for _ in range(50):
            badj = ~ok[j] | (f[j] <= 0)
            if not badj.any(): break
            resampled += int(badj.sum())
            j = np.where(badj, rng.integers(len(idx), size=nsim), j)
        fac = 1+f[j][:, None]*(r[j][:, None]-COSTS[None, :])
        eq *= fac; peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq/peak-1)
        wk[:, wk_idx[wk_key[en]]] += np.log(fac[:, 1]); yr_log[:, yrs[en]-2021] += np.log(fac[:, 1])
    return dict(fin=eq, mdd=mdd, ntr=np.full(nsim, len(sched_days)), wk=wk, yr=np.exp(yr_log), resampled=resampled)

def w4_window(label, entry_days, seed_off):
    stw = w4_strat(entry_days, 483201+seed_off)
    med_sim = int(np.argsort(stw["fin"][:, 1])[NSIM//2])
    sched = [entry_days[i] for i in range(len(entry_days)) if stw["active_days"][med_sim, i]]
    print(f"W4 {label} entry_days={len(entry_days)} strat1000 ref_med_sim={med_sim} ref_fin05={stw['fin'][med_sim,1]:.4f} "
          f"sched_trades={len(sched)} dropped_lot_med={int(np.median(stw['dropped']))}")
    for ci in range(3): print(f"W4 {label} STRAT cost={CLAB[ci]}: {summ(stw['fin'],stw['mdd'],stw['ntr'],ci)}")
    out = {"strat": stw, "med_sim": med_sim, "sched": sched}
    for arm, sd in (("A", 483202), ("B", 483203)):
        rdw = w4_random_sched(sched, arm, sd+seed_off)
        print(f"W4 {label} RAND_{arm} resampled_f0_or_noexit={rdw['resampled']}")
        for ci in range(3): print(f"W4 {label} RAND_{arm} cost={CLAB[ci]}: {summ(rdw['fin'],rdw['mdd'],rdw['ntr'],ci)}")
        pctile_report(stw["fin"], rdw["fin"], f"W4_{label}_vs{arm}")
        out[arm] = rdw
    return out

all_days_w4 = sorted(sig)
w4_full = w4_window("FULL", all_days_w4, 0)
print("ANCHOR359 W4 10000draw med 0.25/0.5/1% = 5.1714/3.6649/1.8365; A rand med05=0.6350 B=0.6519 (compare 1000 above)", flush=True)
for i, (lab, a, b) in enumerate(seg_defs):
    ed = [t for t in all_days_w4 if a <= days[t] <= b]
    w4_window(lab, ed, 100*(i+1))
# W4 yearly continuous factor percentile (full run)
stw, med_sim = w4_full["strat"], w4_full["med_sim"]
for y in range(2021, 2027):
    k = y-2021
    line = f"W4 YEAR {y} strat_yrfactor_med={np.median(stw['yr'][:,k]):.4f} p10={np.percentile(stw['yr'][:,k],10):.4f} p90={np.percentile(stw['yr'][:,k],90):.4f}"
    for arm in ("A", "B"):
        rr = w4_full[arm]["yr"][:, k]; med = float(np.median(stw["yr"][:, k]))
        line += f" | rand{arm}_med={np.median(rr):.4f} pctile={100*np.mean(rr<med):.2f} ge={int((rr>=med).sum())}/1000"
    print(line)
# W4 weekly t (median draw vs random median draw vs EW)
for arm in ("A", "B"):
    rdw = w4_full[arm]; rmed = int(np.argsort(rdw["fin"][:, 1])[NSIM//2])
    ex = stw["wk"][med_sim]-rdw["wk"][rmed]; tt, pp = stats.ttest_1samp(ex, 0)
    print(f"WEEKLY W4_FULL_meddraw@0.5% vs RAND_{arm}_meddraw: n_weeks={len(weeks)} excess_mean={ex.mean()*100:.4f}% "
          f"excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
ex = stw["wk"][med_sim]-ew_wk; tt, pp = stats.ttest_1samp(ex, 0)
print(f"WEEKLY W4_FULL_meddraw@0.5% vs EW_gross: n_weeks={len(weeks)} strat_wk_mean={stw['wk'][med_sim].mean()*100:.4f}% "
      f"ew_wk_mean={ew_wk.mean()*100:.4f}% excess_mean={ex.mean()*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
print(f"NOTE percentile conditional on fixed rule+median-draw schedule; rule selected in-sample (~15k prior trials), "
      f"multiple-testing uncorrected. Cold random pool excludes cold 3 conditions only; gate/schedule held fixed, so "
      f"percentile isolates stock identity given timing. Slippage beyond cost unverified; Cf split-adjusted only "
      f"(dividend unverified); auction/open fill for W4 unverified. Elapsed {time.time()-t0:.0f}s. Paper only, no orders.")
print("DONE")
