#!/usr/bin/env python3
"""958 冷门门翻转日频率: above[D]!=above[D-1]翻转占比/逐年/方向,
翻转后5个交易日冷门候选供给 vs 非翻转日, 只描述不立规则. 纸面研究不下单.
门定义(947/952): 等权lvl>MA20同日收盘为above[D].
口径A(921/913/947): 入场日D门=above[D], poolA=mask[D-1]&traded[D]&~luS[D]&elig[D](门开才计);
口径B(943): 入场日D门=above[D-1], poolB=mask[D-1]&traded[D]&~luS[D](无elig[D],门开才计).
875/952门时点未定版, 两口径并列: A翻转日=D(above[D]!=above[D-1]);
B翻转入场日=D(above[D-1]!=above[D-2]), 即同一翻转事件后移1个交易日.
mask/elig同952: 主板3446含退市, point-in-time isST, 价>=3, 上市>=120日,
近60日无|R|>25%, pct(r20)>0.6 & pct(off60)<=0.2 & pct(amt20)<=0.2.
12-09..11 isST源缺失占位False未核实(942/947). trials=1, 零调参零扫描.
终值等P2锚引947/952既有数, 本脚本不重跑回测."""
import os, hashlib, warnings, datetime as dt
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
SRC = os.path.expanduser('~/workspace/helper942')
CACHE, BS = f'{SRC}/cache_full5_v3_ext.npz', f'{SRC}/bs_aligned_v3_ext.npz'
for f in (CACHE, BS):
    print(f"MANIFEST958 {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(CACHE); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(BS); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"PANEL958 {T}x{N} {days[0]}..{days[-1]} main={int(main.sum())} ext_isST_unverified=2026-12-09..2026-12-11")
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all='ignore'): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(off60) <= 0.2) & (pct(amt20) <= 0.2)
Rc = np.where(bad, 0., R)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values
above = lvl > ma20  # ma20 NaN处False, 不入可算区间
di = {x: i for i, x in enumerate(days)}
yrs_all = np.array([int(x[:4]) for x in days])

# ---- 可算区间: A翻转需ma20[D],ma20[D-1]均有限 -> D>=20; B翻转入场日需above[D-2]可算 -> D>=21
g0 = 20
print(f"GATE958 ma20_first_finite={days[19]} A_flip_computable={days[g0]}..{days[-1]} n_days={T-g0} "
      f"above_open_days={int(above[g0:].sum())} above_open_share={above[g0:].mean():.4f} "
      f"B_flip_entry_computable={days[21]}..{days[-1]} n_days={T-21}")
flipA = np.zeros(T, bool); flipA[g0:] = above[g0:] != above[g0-1:-1]
openA = np.zeros(T, bool); openA[g0:] = (~above[g0-1:-1]) & above[g0:]   # 关->开
closeA = np.zeros(T, bool); closeA[g0:] = above[g0-1:-1] & (~above[g0:])  # 开->关
flipB = np.zeros(T, bool); flipB[21:] = above[20:-1] != above[19:-2]      # 入场日D门above[D-1]较前日变
openB = np.zeros(T, bool); openB[21:] = (~above[19:-2]) & above[20:-1]
closeB = np.zeros(T, bool); closeB[21:] = above[19:-2] & (~above[20:-1])
def wkkey(ds): return dt.date.fromisoformat(ds).isocalendar()[:2]
weeks_all = {wkkey(x) for x in days[g0:]}
weeks_flip = {wkkey(days[t]) for t in range(g0, T) if flipA[t]}
print(f"FLIP958 cal=A days={T-g0} flips={int(flipA[g0:].sum())} flip_share={flipA[g0:].mean():.4f} "
      f"open_close_to_open={int(openA.sum())} close_open_to_close={int(closeA.sum())} "
      f"open_share_of_flips={openA.sum()/flipA.sum():.4f} iso_weeks={len(weeks_all)} weeks_with_flip={len(weeks_flip)} "
      f"flips_per_week={flipA[g0:].sum()/len(weeks_all):.4f}")
print(f"FLIP958 cal=B days={T-21} flips={int(flipB[21:].sum())} flip_share={flipB[21:].mean():.4f} "
      f"open_close_to_open={int(openB.sum())} close_open_to_close={int(closeB.sum())} "
      f"note=B同事件后移1交易日,面板末日A翻转(若有)移出窗外,首日口径差1日")
# 连续翻转(次日再翻)只描述
consec = int((flipA[g0:-1] & flipA[g0+1:]).sum())
print(f"FLIP958 cal=A consecutive_flip_nextday={consec} share_of_flips={consec/flipA.sum():.4f}")
for y in range(2020, 2027):
    sel = np.where((yrs_all == y) & (np.arange(T) >= g0))[0]
    selB = np.where((yrs_all == y) & (np.arange(T) >= 21))[0]
    print(f"YEAR958 {y} A_days={len(sel)} A_flips={int(flipA[sel].sum())} A_flip_share={flipA[sel].mean():.4f} "
          f"A_open={int(openA[sel].sum())} A_close={int(closeA[sel].sum())} A_above_open_share={above[sel].mean():.4f} "
          f"B_days={len(selB)} B_flips={int(flipB[selB].sum())} B_flip_share={flipB[selB].mean():.4f} "
          f"B_open={int(openB[selB].sum())} B_close={int(closeB[selB].sum())}"
          + (f" partial_A_from_{days[g0]}" if y == 2020 else ""))
for lab, y0, y1 in (('2021-23', 2021, 2023), ('2024-26', 2024, 2026)):
    sel = np.where((yrs_all >= y0) & (yrs_all <= y1) & (np.arange(T) >= g0))[0]
    selB = np.where((yrs_all >= y0) & (yrs_all <= y1) & (np.arange(T) >= 21))[0]
    print(f"SEG958 {lab} A_days={len(sel)} A_flips={int(flipA[sel].sum())} A_flip_share={flipA[sel].mean():.4f} "
          f"A_open={int(openA[sel].sum())} A_close={int(closeA[sel].sum())} A_above_open_share={above[sel].mean():.4f} "
          f"B_days={len(selB)} B_flips={int(flipB[selB].sum())} B_flip_share={flipB[selB].mean():.4f} "
          f"B_open={int(openB[selB].sum())} B_close={int(closeB[selB].sum())}")

# ---- 候选供给: 入场窗2021-01-04..2026-12-11(含末日pool,引擎截断未入,947口径) ----
S, e = di['2021-01-04'], di['2026-12-11']
entry = np.arange(S, e+1)
mask_prev = np.array([int(mask[t-1].sum()) for t in entry])
rawA = np.array([int((mask[t-1] & traded[t] & ~luS[t] & elig[t]).sum()) for t in entry])
rawB = np.array([int((mask[t-1] & traded[t] & ~luS[t]).sum()) for t in entry])
poolA = np.where(above[entry], rawA, 0)
poolB = np.where(above[entry-1], rawB, 0)
print(f"SUPPLY958 entry_window={days[S]}..{days[e]} entry_days={len(entry)} "
      f"poolA_total={int(poolA.sum())} poolA_per_day={poolA.mean():.4f} poolA_signal_days={int((poolA>0).sum())} "
      f"poolB_total={int(poolB.sum())} poolB_per_day={poolB.mean():.4f} poolB_signal_days={int((poolB>0).sum())} "
      f"mask_prev_per_day={mask_prev.mean():.4f} rawA_per_day={rawA.mean():.4f} rawB_per_day={rawB.mean():.4f}")
def cat_stats(cal, flip, opn, cls, pool, raw):
    f = flip[entry]
    post = np.zeros(len(entry), bool)
    for i, t in enumerate(entry):
        post[i] = flip[t-5:t].any()  # 前5日内有翻转(唯一日口径,含入场窗前翻转)
    cats = [('flip_day', f), ('flip_open_day', opn[entry]), ('flip_close_day', cls[entry]),
             ('post1_5_unique', post), ('nonflip_day', ~f), ('neither_flip_nor_post', (~f) & (~post)),
             ('all_entry', np.ones(len(entry), bool))]
    for lab, sel in cats:
        print(f"SUPPLY958 cal={cal} cat={lab} days={int(sel.sum())} pool_total={int(pool[sel].sum())} "
              f"pool_per_day={pool[sel].mean() if sel.any() else float('nan'):.4f} "
              f"pool_median_day={np.median(pool[sel]) if sel.any() else float('nan'):.1f} "
              f"signal_day_share={(pool[sel]>0).mean() if sel.any() else float('nan'):.4f} "
              f"mask_prev_per_day={mask_prev[sel].mean() if sel.any() else float('nan'):.4f} "
              f"raw_per_day={raw[sel].mean() if sel.any() else float('nan'):.4f}")
cat_stats('A', flipA, openA, closeA, poolA, rawA)
cat_stats('B', flipB, openB, closeB, poolB, rawB)
# 事件窗(重叠照计): 每个翻转后lag1..5, 按方向; 窗口越过面板末日截断并计数
def event_stats(cal, flip, opn, cls, pool):
    for lab, ev in (('all_flip', flip), ('open_flip', opn), ('close_flip', cls)):
        evts = [t for t in entry if ev[t]]
        complete = [t for t in evts if t+5 <= e]
        for lag in range(1, 6):
            vals = [pool[t+lag-S] for t in evts if t+lag <= e]
            print(f"LAG958 cal={cal} event={lab} lag={lag} windows={len(vals)} "
                  f"pool_per_day={np.mean(vals) if vals else float('nan'):.4f} "
                  f"signal_day_share={np.mean([v>0 for v in vals]) if vals else float('nan'):.4f}")
        tot5 = [int(pool[t+1-S:t+6-S].sum()) for t in complete]
        allvals = [pool[t+lag-S] for t in evts for lag in range(1, 6) if t+lag <= e]
        print(f"EVENT958 cal={cal} event={lab} events={len(evts)} complete5={len(complete)} "
              f"truncated={len(evts)-len(complete)} pooled_window_days={len(allvals)} "
              f"pool_per_window_day={np.mean(allvals) if allvals else float('nan'):.4f} "
              f"per_event_5d_total_mean={np.mean(tot5) if tot5 else float('nan'):.4f} "
              f"per_event_5d_total_median={np.median(tot5) if tot5 else float('nan'):.1f} "
              f"note=重叠窗照计,非独立样本")
event_stats('A', flipA, openA, closeA, poolA)
event_stats('B', flipB, openB, closeB, poolB)
# 两段供给(唯一日口径, A/B各自pool)
for lab, y0, y1 in (('2021-23', 2021, 2023), ('2024-26', 2024, 2026)):
    sel = (yrs_all[entry] >= y0) & (yrs_all[entry] <= y1)
    for cal, flip, pool in (('A', flipA, poolA), ('B', flipB, poolB)):
        f = flip[entry]
        post = np.array([flip[t-5:t].any() for t in entry])
        print(f"SEGSUPPLY958 {lab} cal={cal} days={int(sel.sum())} flips={int(f[sel].sum())} "
              f"pool_per_day_all={pool[sel].mean():.4f} pool_per_day_post1_5={pool[sel & post].mean():.4f} "
              f"post_days={int((sel & post).sum())} pool_per_day_nonflip={pool[sel & ~f].mean():.4f} "
              f"pool_per_day_neither={pool[sel & ~f & ~post].mean():.4f} neither_days={int((sel & ~f & ~post).sum())}")
print("ANCHOR958 cited_not_recomputed 947/952 cal=A term_med(0.25/0.5/1%)=3.1533/2.5678/1.6957 "
      "p10p90_0.5=2.2130/2.9891 mdd_med=-0.1933/-0.2157/-0.2863 seg=1.1748/2.1858 "
      "yearly=0.9568/1.1758/1.0483/1.1343/1.8485/1.0405 weekly304_t=2.072 bench=1.3572 diff_t=1.345 "
      "roll24m=1.1250/1.2326/1.1891/2.0968; cal=B term_med=2.4714/1.9978/1.3029 p10p90_0.5=1.7411/2.2738 "
      "mdd_med=-0.2169/-0.2458/-0.3302 seg=1.0942/1.8259 weekly_t=1.436 diff_t_vs_bench=0.801 "
      "roll24m=1.1289/1.1868/1.2633/1.6729")
print("TRIALS958 trials=1 descriptive only, no tuning, no scan, no rule")
print("NOTE958 875/952 gate timing undecided, A/B parallel; pool gated zero when gate closed is mechanical, "
      "mask_prev/raw show pre-gate supply; post windows overlap, not independent; "
      "12-09..11 isST placeholder unverified; paper only, no orders")
print("DONE958")
