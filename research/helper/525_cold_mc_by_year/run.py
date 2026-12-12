#!/usr/bin/env python3
"""525 冷门池与同换手随机对照按年分位: 每年独立重置单独给p值(复用515同口径,新种子525xxx复核MC稳定性).

口径承497干净口径(基线0.5%终值中位1.9264, 30种子):
 主板含退市, PIT isST, elig[s]内 r20分位>0.6 & amt20分位<=0.2 & off60分位<=0.2,
 门above[s](主板等权>20日均线), t=s+1收盘买跳封涨停/停牌, 8槽等权持10交易日
 收盘卖(封跌停/停牌顺延), 候选不足留现金. 策略1000种子向量化(同497/483引擎).
升级点(vs483全资格池随机96.40分位): 随机池逐笔匹配换手率分位带.
 换手=turn_aligned_v2的turn(日换手率%), turn20=信号日s及前19日有限值均值,
 在elig[s]内取分位pt; 主带=十分位带 floor(pt*10)截顶9.
 取策略@0.5%中位终值抽取的实际成交日程(入场日+槽位+原候选票)固定, 每信号日
 抽同数: 每笔从 elig[s]&traded[t]&~封涨停[t]&~mask[s](非候选)&同十分位带
 均匀抽1只(剔已持仓重抽; 顺延致槽忙则排队至槽空当日入场, 池按实际入场日
 重算但带别沿用原候选带别, 计数打印). 同槽复利/持10日/顺延/成本全同.
 敏感性: 五分位带(全期1格, 预先声明, 不选优).
分位: 策略1000种子中位终值在1000随机中的百分位 + p_plus1=(1+#随机>=中位)/1001
 + 497锚(30种子中位)分位/p + 两两P(随机>=策略一次抽取) + 策略p10分位.
 三档成本0.25/0.5/1%往返逐笔扣. 全期+两段独立重置+逐年独立重置同法.
周t: 日曲线ISO周对数收益, 中位曲线 vs 随机中位曲线/vs主板等权毛(472式).
无参数搜索. 纸面, 不下单.
"""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
NSIM = 1000
COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ["0.25%", "0.5%", "1%"]
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/turn_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)
print(f"MANIFEST nsim={NSIM} rule=cold497clean rand_arm=turn20_decile_band_noncandidate(+quintile_sens_full) "
      f"windows=full+2segments+6years(yearly_independent_reset_primary) trials=1 fixed rule, no parameter search, "
      f"total_sims={9*2*NSIM+NSIM}; seeds strat=525101 rand=525102 (window offsets)")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
tn = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=False)
assert list(tn["days"]) == days and list(tn["syms"]) == syms
TURN = tn["turn"].astype(float)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
print(f"TURN finite_share_traded={np.isfinite(TURN[traded]).mean():.6f} median_traded={np.nanmedian(TURN[traded]):.4f} "
      f"p90_traded={np.nanpercentile(TURN[traded],90):.4f} (unit assumed %, unverified label)")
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
turn_fin = np.isfinite(TURN)
turn20 = rsum(np.where(turn_fin, TURN, 0.0), 20)/np.maximum(rsum(turn_fin.astype(float), 20), 1)
turn20 = np.where(rsum(turn_fin.astype(float), 20) >= 10, turn20, np.nan)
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
pt = pct(turn20, elig & np.isfinite(turn20))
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
print(f"FUNNEL elig_signal_stockdays={base} per_day={base/(E-S-1):.1f} "
      f"G1_r20>0.6={int((elig&(pr>0.6))[S-1:E-1].sum())} G2_amt20<=0.2={int((elig&(pa<=0.2))[S-1:E-1].sum())} "
      f"G3_off60<=0.2={int((elig&(po<=0.2))[S-1:E-1].sum())} "
      f"mask={int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S-1):.2f} "
      f"zero_cand_days={int((mask[S-1:E-1].sum(1)==0).sum())}/{E-S-1} gate_above_s_days={int(above[S-1:E-1].sum())}")
cand = [None]*T; gate = np.zeros(T, bool); gate[S:E] = above[S-1:E-1]
for t in range(S, E):
    if above[t-1]:
        idx = np.where(mask[t-1] & traded[t] & ~luS[t])[0]
        if len(idx): cand[t] = idx
print(f"FUNNEL cand_total={sum(len(c) for c in cand if c is not None)} cand_days={sum(c is not None for c in cand)} "
      f"cand_per_candday={np.mean([len(c) for c in cand if c is not None]):.2f} cand_max={max(len(c) for c in cand if c is not None)}")
# candidate turnover-band distribution (all clean candidates, signal day)
cb = []
for t in range(S, E):
    if cand[t] is not None: cb.extend(pt[t-1, cand[t]].tolist())
cb = np.array(cb)
print(f"CAND_TURN20_PCTILE n={len(cb)} finite={np.isfinite(cb).sum()} med={np.nanmedian(cb):.4f} "
      f"p10={np.nanpercentile(cb,10):.4f} p90={np.nanpercentile(cb,90):.4f} "
      f"decile_counts={np.bincount(np.minimum(9,(np.nan_to_num(cb)*10).astype(int)),minlength=10).tolist()}")

def band_of(ptval, nband):
    return int(min(nband-1, max(0, int(ptval*nband)))) if np.isfinite(ptval) else -1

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
                corder = c[order]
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
def band_pool(t, band, nband):
    """entry day t, signal s=t-1: elig & traded & ~lu & non-candidate & same turn20 band."""
    key = (t, band, nband)
    if key not in _pool_cache:
        s = t-1
        b = np.minimum(nband-1, (np.nan_to_num(pt[s], nan=-1)*nband).astype(int))
        _pool_cache[key] = np.where(elig[s] & traded[t] & ~luS[t] & ~mask[s] & np.isfinite(pt[s]) & (b == band))[0]
    return _pool_cache[key]

def cold_random_sched(sched, start, end, seed, nband=10, nsim=NSIM, K=8, Hd=10):
    # sched: list of (t_entry, slot, orig_stock); band from orig stock at signal t-1
    rng = np.random.default_rng(seed)
    cap = np.full((nsim, K, 3), 1.0/K); hold = np.full((nsim, K), -1, dtype=int)
    ent = np.zeros((nsim, K), dtype=int); exd = np.zeros((nsim, K), dtype=int)
    ntr = np.zeros(nsim, dtype=int); occ = 0.0; queued = 0; resampled = 0; empty_pool = 0
    curve = np.ones((nsim, end-start+1)); peak = np.ones((nsim, 3)); mdd = np.zeros((nsim, 3))
    by_day = {}
    for (t, j, stk) in sched: by_day.setdefault(t, []).append((j, band_of(pt[t-1, stk], nband)))
    pending = []  # [t_sched, slot, band, done_mask]
    pool_sizes = []
    for t in range(start, end+1):
        hc = np.maximum(hold, 0)
        can_exit = (hold >= 0) & (t >= exd) & (((traded[t][hc]) & (~dnS[t][hc])) | (t == end))
        if can_exit.any():
            fac = (P[t][hc]/P[ent, hc])[:, :, None] - COSTS[None, None, :]
            cap = np.where(can_exit[:, :, None], cap*fac, cap)
            ntr += can_exit.sum(1); hold = np.where(can_exit, -1, hold)
        for (j, band) in by_day.get(t, []): pending.append([t, j, band, np.zeros(nsim, bool)])
        if t < end and pending:
            still = []
            for item in pending:
                t_sched, j, band, done = item
                free = (~done) & (hold[:, j] < 0)
                if free.any():
                    pool = band_pool(t, band, nband)
                    if len(pool) == 0:
                        empty_pool += int(free.sum())
                    else:
                        pool_sizes.append(len(pool))
                        pick = pool[rng.integers(len(pool), size=nsim)]
                        for _ in range(20):
                            clash = free & (hold == pick[:, None]).any(1)
                            if not clash.any(): break
                            resampled += int(clash.sum())
                            pick = np.where(clash, pool[rng.integers(len(pool), size=nsim)], pick)
                        hold[free, j] = pick[free]; ent[free, j] = t; exd[free, j] = t+Hd
                        done = done | free
                        if t > t_sched: queued += int(free.sum())
                if not done.all(): still.append([t_sched, j, band, done])
            pending = still
        occ += (hold >= 0).mean()
        hc = np.maximum(hold, 0)
        mark = np.where(hold >= 0, P[t][hc]/P[ent, hc], 1.0)
        eq = (cap*mark[:, :, None]).sum(1)
        curve[:, t-start] = eq[:, 1]
        peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq/peak-1)
    left = sum(int((~it[3]).sum()) for it in pending)
    return dict(fin=eq, mdd=mdd, ntr=ntr, occ=occ/(end-start+1), curve=curve,
                queued=queued, resampled=resampled, pending_left=left, empty_pool=empty_pool,
                pool_mean=float(np.mean(pool_sizes)) if pool_sizes else 0.0,
                pool_min=int(np.min(pool_sizes)) if pool_sizes else 0)

def summ(fin, mdd, ntr, ci):
    f = fin[:, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mean={f.mean():.4f} mdd_med={np.median(mdd[:,ci]):.4f} ntr_med={int(np.median(ntr))} ntr_mean={ntr.mean():.1f}")

ANCHOR = {  # 497 30-seed medians [0.25,0.5,1%]
    "FULL": [2.3819, 1.9264, 1.2667], "2021-23": [1.2117, 1.0942, 0.8919],
    "2024-26": [1.9557, 1.7523, 1.4059],
    "Y2021": [1.0086, 0.9793, 0.9230], "Y2022": [1.0749, 1.0331, 0.9541],
    "Y2023": [1.0729, 1.0384, 0.9725], "Y2024": [1.2910, 1.2520, 1.1773],
    "Y2025": [1.5300, 1.4597, 1.3284], "Y2026": [1.0501, 1.0204, 0.9631]}

def pctile_report(strat_fin, rand_fin, label):
    for ci in range(3):
        b, rr = strat_fin[:, ci], rand_fin[:, ci]
        med = float(np.median(b)); ge = int((rr >= med).sum())
        srt = np.sort(rr)
        per_draw = 100.0*np.searchsorted(srt, b, side="left")/len(rr)
        pair_ge = 1.0 - float(np.mean(np.searchsorted(srt, b, side="left")/len(rr)))
        anc = ANCHOR[label][ci]; age = int((rr >= anc).sum())
        print(f"PERCENTILE {label} cost={CLAB[ci]} strat_med={med:.4f} pctile_in_random={100*np.mean(rr<med):.2f} "
              f"rand_ge_med={ge}/{len(rr)} p_plus1={(1+ge)/(len(rr)+1):.5f} "
              f"anchor497={anc:.4f} anchor_pctile={100*np.mean(rr<anc):.2f} anchor_ge={age}/{len(rr)} anchor_p_plus1={(1+age)/(len(rr)+1):.5f} "
              f"strat_p10={np.percentile(b,10):.4f} strat_p10_pctile={100*np.mean(rr<np.percentile(b,10)):.2f} "
              f"per_draw_pctile_med={np.median(per_draw):.2f} per_draw_pctile_p10={np.percentile(per_draw,10):.2f} "
              f"share_draws_pctile>=95={np.mean(per_draw>=95):.4f} pairwise_P(rand>=strat)={pair_ge:.5f} "
              f"rand_med={np.median(rr):.4f} rand_p90={np.percentile(rr,90):.4f} rand_p95={np.percentile(rr,95):.4f} "
              f"rand_p99={np.percentile(rr,99):.4f} rand_max={rr.max():.4f}")

RESULTS={}
def cold_window(label, start, end, seed_off, quintile=False):
    st = cold_strat(start, end, 525101+seed_off)
    med_sim = int(np.argsort(st["fin"][:, 1])[NSIM//2])
    ep = st["entry_pick"][:, med_sim, :]
    sched = [(start+i, j, int(ep[i, j])) for i in range(ep.shape[0]) for j in range(ep.shape[1]) if ep[i, j] >= 0]
    sb = [band_of(pt[t-1, stk], 10) for (t, j, stk) in sched]
    print(f"COLD {label} {days[start]}..{days[end]} strat1000 occ_slots={st['occ']*8:.2f}/8 ref_med_sim={med_sim} "
          f"ref_fin05={st['fin'][med_sim,1]:.4f} sched_trades={len(sched)} sched_days={len(set(t for t,_,_ in sched))} "
          f"sched_decile_counts={np.bincount(sb,minlength=10).tolist()} "
          f"sched_turn20_pctile_med={np.median([pt[t-1,stk] for t,_,stk in sched]):.4f}")
    for ci in range(3): print(f"COLD {label} STRAT cost={CLAB[ci]}: {summ(st['fin'],st['mdd'],st['ntr'],ci)}")
    rd = cold_random_sched(sched, start, end, 525102+seed_off, nband=10)
    print(f"COLD {label} RAND_decile occ_slots={rd['occ']*8:.2f}/8 queued_simtrades={rd['queued']} resampled_clash={rd['resampled']} "
          f"pending_left_simtrades={rd['pending_left']} empty_pool_simtrades={rd['empty_pool']} "
          f"pool_mean={rd['pool_mean']:.1f} pool_min={rd['pool_min']}")
    for ci in range(3): print(f"COLD {label} RAND_decile cost={CLAB[ci]}: {summ(rd['fin'],rd['mdd'],rd['ntr'],ci)}")
    pctile_report(st["fin"], rd["fin"], label)
    _b,_rr=st["fin"][:,1],rd["fin"][:,1]; _med=float(np.median(_b)); _ge=int((_rr>=_med).sum())
    RESULTS[label]=dict(start=days[start],end=days[end],ndays=end-start+1,strat_med=_med,
        strat_p10=float(np.percentile(_b,10)),strat_p90=float(np.percentile(_b,90)),
        rand_med=float(np.median(_rr)),rand_p10=float(np.percentile(_rr,10)),rand_p90=float(np.percentile(_rr,90)),
        pctile=float(100*np.mean(_rr<_med)),ge=_ge,p_plus1=(1+_ge)/(len(_rr)+1),
        strat_mdd=float(np.median(st["mdd"][:,1])),rand_mdd=float(np.median(rd["mdd"][:,1])),
        strat_ntr_med=int(np.median(st["ntr"])),rand_ntr_mean=float(rd["ntr"].mean()),
        sched=len(sched),occ_strat=float(st["occ"]*8),occ_rand=float(rd["occ"]*8))
    if quintile:
        rq = cold_random_sched(sched, start, end, 525103+seed_off, nband=5)
        print(f"COLD {label} RAND_quintile_sens occ_slots={rq['occ']*8:.2f}/8 queued_simtrades={rq['queued']} "
              f"resampled_clash={rq['resampled']} pending_left_simtrades={rq['pending_left']} empty_pool_simtrades={rq['empty_pool']} "
              f"pool_mean={rq['pool_mean']:.1f} pool_min={rq['pool_min']}")
        for ci in range(3): print(f"COLD {label} RAND_quintile_sens cost={CLAB[ci]}: {summ(rq['fin'],rq['mdd'],rq['ntr'],ci)}")
        # percentile vs quintile (same strat/anchor, label suffixed via temporary)
        for ci in range(3):
            b, rr = st["fin"][:, ci], rq["fin"][:, ci]
            med = float(np.median(b)); ge = int((rr >= med).sum())
            anc = ANCHOR[label][ci]; age = int((rr >= anc).sum())
            print(f"PERCENTILE {label}_quintile_sens cost={CLAB[ci]} strat_med={med:.4f} pctile_in_random={100*np.mean(rr<med):.2f} "
                  f"rand_ge_med={ge}/{len(rr)} p_plus1={(1+ge)/(len(rr)+1):.5f} anchor497={anc:.4f} "
                  f"anchor_pctile={100*np.mean(rr<anc):.2f} anchor_ge={age}/{len(rr)} anchor_p_plus1={(1+age)/(len(rr)+1):.5f} "
                  f"rand_med={np.median(rr):.4f} rand_p95={np.percentile(rr,95):.4f} rand_max={rr.max():.4f}")
    return st, rd, med_sim

cold_full = cold_window("FULL", S, E, 0, quintile=True)
print("ANCHOR497 cold clean 30seed med 0.25/0.5/1% = 2.3819/1.9264/1.2667 (compare strat1000 above)", flush=True)
print("COMPARE483 full-elig-pool random: strat_med05=1.9364 pctile=96.40 rand_med05=1.1220; "
      "seg21-23 pctile=81.40 seg24-26 pctile=97.00 (483 output, not recomputed here)")
for i, (lab, a, b) in enumerate([("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")]):
    s0 = di[next(x for x in days if x >= a)]; e0 = max(k for k, x in enumerate(days) if x <= b)
    cold_window(lab, s0, e0, 100*(i+1))
for y in range(2021, 2027):
    s0 = S if y == 2021 else di[next(x for x in days if x >= f"{y}-01-01")]
    e0 = E if y == 2026 else max(k for k, x in enumerate(days) if x <= f"{y}-12-31")
    cold_window(f"Y{y}", s0, e0, 1000+100*(y-2021))

# 525 primary: yearly table + multiple testing (6 years, pre-declared, no best-year picking)
print("YEAR_MC_TABLE cost=0.5% nsim_each_arm=1000 independent_reset_each_year")
for y in range(2021,2027):
    r=RESULTS[f"Y{y}"]; tag=" INCOMPLETE_2026_to_2026-11-30" if y==2026 else ""
    print(f"YEAR_MC {y} {r['start']}..{r['end']} ndays={r['ndays']}{tag} strat_med={r['strat_med']:.4f} strat_p10={r['strat_p10']:.4f} strat_p90={r['strat_p90']:.4f} "
          f"rand_med={r['rand_med']:.4f} rand_p10={r['rand_p10']:.4f} rand_p90={r['rand_p90']:.4f} pctile={r['pctile']:.2f} rand_ge={r['ge']}/1000 p_plus1={r['p_plus1']:.5f} "
          f"strat_mdd_med={r['strat_mdd']:.4f} rand_mdd_med={r['rand_mdd']:.4f} strat_ntr_med={r['strat_ntr_med']} rand_ntr_mean={r['rand_ntr_mean']:.1f} sched={r['sched']} occ={r['occ_strat']:.2f}/{r['occ_rand']:.2f}")
_ps=np.array([RESULTS[f"Y{y}"]["p_plus1"] for y in range(2021,2027)])
_order=np.argsort(_ps); _holm=np.empty(6); _run=0.0
for _rank,_idx in enumerate(_order):
    _run=max(_run,(6-_rank)*_ps[_idx]); _holm[_idx]=min(1.0,_run)
print("MULTITEST years=6 "+" ".join(f"y{y}_p={_ps[y-2021]:.5f}_holm={_holm[y-2021]:.5f}_bonf={min(1.0,6*_ps[y-2021]):.5f}" for y in range(2021,2027)))
print(f"MULTITEST n_years_p_lt_0.05={int((_ps<0.05).sum())}/6 n_years_holm_lt_0.05={int((_holm<0.05).sum())}/6 min_p={_ps.min():.5f} min_p_year={2021+int(_ps.argmin())} "
      f"prob_at_least_one_p_le_min_under_indep_null={1-(1-_ps.min())**6:.5f} expected_min_p_indep_null={1/7:.5f} note=years_not_independent_same_rule_in_sample_selected_do_not_pick_best_year")
print(f"COMPARE515 yearly_pctile_515seeds=2021:12.00 2022:81.70 2023:72.10 2024:77.90 2025:92.00 2026:78.00 full_pctile=92.30 p_plus1=0.07792 (515 report, not recomputed; 525 uses new seeds)")
# EW baseline (472 formula) + weekly t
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
weekly_t("COLD_FULL_medcurve@0.5%", dd, lr_st, lr_rd, "RAND_decile_medcurve")
weekly_t("COLD_FULL_medcurve@0.5%", dd, lr_st, lr_ew, "EW_gross")
weekly_t("COLD_FULL_randmedcurve@0.5%", dd, lr_rd, lr_ew, "EW_gross")
print(f"NOTE percentile conditional on fixed rule+median-draw schedule; rule selected in-sample (~15k prior trials), "
      f"multiple-testing uncorrected, true false-positive rate higher than p_plus1 (magnitude unverified). "
      f"Random matches turn20 decile band + non-candidate + same schedule/slots/holding/cost; other traits "
      f"(amt20/off60/r20/size) unmatched by design. Turn unit/definition from turn_aligned_v2 unverified; "
      f"slippage beyond cost unverified; Cf split-adjusted only (dividend unverified). Elapsed {time.time()-t0:.0f}s. Paper only, no orders.")
print("DONE")
