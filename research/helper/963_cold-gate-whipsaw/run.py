#!/usr/bin/env python3
"""963 冷门门whipsaw段构成: 连续翻转段长分布/逐年/最长段/段内候选供给, 只描述.
复用958门口径: above[D]=主板等权lvl>MA20同日收盘.
A主口径(921/913/947): 翻转日D满足above[D]!=above[D-1],
  poolA=mask[D-1]&traded[D]&~luS[D]&elig[D](门above[D]开才计).
B并列口径(943, 875/952门时点未定版): 翻转入场日D满足above[D-1]!=above[D-2]
  (同一事件后移1交易日), poolB=mask[D-1]&traded[D]&~luS[D](无elig[D],门above[D-1]开才计).
段定义(本项冻结, trials=1): 段=极大连续翻转日串(相邻交易日接连翻转, 前后日均非翻转或在可算窗边界);
  段长L=串内翻转日数; whipsaw段=L>=2, 孤立翻转=L=1; 段内日=whipsaw段的翻转日本身,
  非段日=入场窗内不在whipsaw段的其余日(含孤立翻转日与非翻转日, 另行拆分打印).
逐年段数按段起始日归年(跨年段单列计数); 段内供给在958入场窗2021-01-04..2026-12-11内统计,
  段的识别用全可算窗(不因入场窗截断改段长), 供给只计入场窗内日.
mask/elig同952/958: 主板3446含退市, point-in-time isST, 价>=3, 上市>=120日,
近60日无|R|>25%, pct(r20)>0.6 & pct(off60)<=0.2 & pct(amt20)<=0.2.
12-09..11 isST源缺失占位False未核实. 零调参零扫描, 不立规则, 纸面研究不下单.
终值等P2锚引947/952/958既有数, 本脚本不重跑回测."""
import os, hashlib, warnings
from collections import Counter
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
SRC = os.path.expanduser('~/workspace/helper942')
CACHE, BS = f'{SRC}/cache_full5_v3_ext.npz', f'{SRC}/bs_aligned_v3_ext.npz'
for f in (CACHE, BS):
    print(f"MANIFEST963 {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
d = np.load(CACHE); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(BS); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"PANEL963 {T}x{N} {days[0]}..{days[-1]} main={int(main.sum())} ext_isST_unverified=2026-12-09..2026-12-11")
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
above = lvl > ma20
di = {x: i for i, x in enumerate(days)}
yrs_all = np.array([int(x[:4]) for x in days])
g0 = 20
print(f"GATE963 ma20_first_finite={days[19]} A_flip_computable={days[g0]}..{days[-1]} n_days={T-g0} "
      f"above_open_days={int(above[g0:].sum())} above_open_share={above[g0:].mean():.4f} "
      f"B_flip_entry_computable={days[21]}..{days[-1]} n_days={T-21}")
flipA = np.zeros(T, bool); flipA[g0:] = above[g0:] != above[g0-1:-1]
openA = np.zeros(T, bool); openA[g0:] = (~above[g0-1:-1]) & above[g0:]
closeA = np.zeros(T, bool); closeA[g0:] = above[g0-1:-1] & (~above[g0:])
flipB = np.zeros(T, bool); flipB[21:] = above[20:-1] != above[19:-2]
openB = np.zeros(T, bool); openB[21:] = (~above[19:-2]) & above[20:-1]
closeB = np.zeros(T, bool); closeB[21:] = above[19:-2] & (~above[20:-1])

def runs_of(flip, lo):
    """极大连续翻转日串, 返回[(start_idx,end_idx_inclusive),...], 仅lo..T-1."""
    out, t = [], lo
    while t < T:
        if flip[t]:
            s = t
            while t + 1 < T and flip[t+1]: t += 1
            out.append((s, t))
        t += 1
    return out

CAL = {}
for cal, flip, opn, lo in (('A', flipA, openA, g0), ('B', flipB, openB, 21)):
    rr = runs_of(flip, lo); lens = [e-s+1 for s, e in rr]
    whip = [(s, e) for s, e in rr if e-s+1 >= 2]
    wlens = [e-s+1 for s, e in whip]
    consec = int((flip[lo:-1] & flip[lo+1:]).sum())
    CAL[cal] = dict(flip=flip, open=opn, runs=rr, whip=whip)
    print(f"RUN963 cal={cal} computable_days={T-lo} flips={int(flip[lo:].sum())} "
          f"open={int(opn.sum())} close={int(flip.sum()-opn.sum())} "
          f"runs={len(rr)} isolated_L1={sum(1 for x in lens if x==1)} "
          f"whipsaw_runs_Lge2={len(whip)} whipsaw_share_of_runs={len(whip)/len(rr):.4f} "
          f"flips_in_whipsaw={sum(wlens)} flips_in_whipsaw_share={sum(wlens)/flip.sum():.4f} "
          f"consec_nextday_reflip={consec} check_sum_Lminus1={sum(x-1 for x in lens)} "
          f"mean_L_all_runs={np.mean(lens):.4f} median_L_all_runs={np.median(lens):.1f} max_L={max(lens)} "
          f"mean_L_whipsaw={np.mean(wlens):.4f} median_L_whipsaw={np.median(wlens):.1f} "
          f"runs_touching_window_start={int(rr[0][0]==lo)} runs_touching_panel_end={int(rr[-1][1]==T-1)}")
    for Lv, cnt in sorted(Counter(lens).items()):
        print(f"DIST963 cal={cal} L={Lv} runs={cnt} share_of_runs={cnt/len(rr):.4f} "
              f"flips_in={Lv*cnt} share_of_flips={Lv*cnt/flip.sum():.4f} "
              f"cum_runs_le_L={sum(1 for x in lens if x<=Lv)} cum_share_runs={np.mean([x<=Lv for x in lens]):.4f}")
    # 段首方向构成(whipsaw段首翻转是关->开还是开->关)
    ws_open = sum(1 for s, e in whip if opn[s])
    print(f"START963 cal={cal} whipsaw_start_open={ws_open} whipsaw_start_close={len(whip)-ws_open} "
          f"isolated_start_open={sum(1 for s,e in rr if e==s and opn[s])} "
          f"isolated_start_close={sum(1 for s,e in rr if e==s and not opn[s])}")

# 逐年(段按起始日归年) + 两段
for cal in 'AB':
    flip, rr, whip = CAL[cal]['flip'], CAL[cal]['runs'], CAL[cal]['whip']
    cross = [(s, e) for s, e in rr if yrs_all[s] != yrs_all[e]]
    print(f"CROSS963 cal={cal} runs_crossing_year={len(cross)} "
          f"whipsaw_crossing_year={sum(1 for s,e in cross if e-s+1>=2)} "
          f"detail={[(days[s],days[e]) for s,e in cross]}")
    for y in range(2020, 2027):
        rs = [(s, e) for s, e in rr if yrs_all[s] == y]
        ws = [(s, e) for s, e in rs if e-s+1 >= 2]
        print(f"YEAR963 cal={cal} {y} runs_start={len(rs)} whipsaw_start={len(ws)} "
              f"isolated_start={len(rs)-len(ws)} flips_in_runs_starting={sum(e-s+1 for s,e in rs)} "
              f"flips_in_whipsaw_starting={sum(e-s+1 for s,e in ws)} "
              f"max_L_starting={max([e-s+1 for s,e in rs], default=0)} "
              f"flip_days_calendar={int(flip[yrs_all==y].sum())} "
              f"L_dist_starting={dict(sorted(Counter(e-s+1 for s,e in rs).items()))}"
              + (" partial_from_2020-11-03" if (cal=='A' and y==2020) else
                 " partial_from_2020-11-04" if y==2020 else ""))
    for lab, y0, y1 in (('2021-23', 2021, 2023), ('2024-26', 2024, 2026)):
        rs = [(s, e) for s, e in rr if y0 <= yrs_all[s] <= y1]
        ws = [(s, e) for s, e in rs if e-s+1 >= 2]
        print(f"SEG963 cal={cal} {lab} runs_start={len(rs)} whipsaw_start={len(ws)} "
              f"isolated_start={len(rs)-len(ws)} flips_in_runs_starting={sum(e-s+1 for s,e in rs)} "
              f"flips_in_whipsaw_starting={sum(e-s+1 for s,e in ws)} "
              f"max_L_starting={max([e-s+1 for s,e in rs], default=0)} "
              f"L_dist_starting={dict(sorted(Counter(e-s+1 for s,e in rs).items()))}")

# 最长段(并列全列, 按L降序/起始升序取前12; 另列L>=4全数)
for cal in 'AB':
    opn, rr = CAL[cal]['open'], CAL[cal]['runs']
    top = sorted(rr, key=lambda se: (-(se[1]-se[0]+1), se[0]))[:13]
    print(f"LONG963 cal={cal} n_Lge4={sum(1 for s,e in rr if e-s+1>=4)} n_Lge3={sum(1 for s,e in rr if e-s+1>=3)}")
    for rank, (s, e) in enumerate(top, 1):
        gate_seq = above[s:e+1] if cal=='A' else above[s-1:e]
        print(f"LONG963 cal={cal} rank={rank} L={e-s+1} start={days[s]} end={days[e]} "
              f"start_dir={'open' if opn[s] else 'close'} "
              f"gate_seq={''.join('1' if x else '0' for x in gate_seq)}")

# ---- 段内候选供给: 入场窗同958 ----
S, e_end = di['2021-01-04'], di['2026-12-11']
entry = np.arange(S, e_end+1)
mask_prev = np.array([int(mask[t-1].sum()) for t in entry])
rawA = np.array([int((mask[t-1] & traded[t] & ~luS[t] & elig[t]).sum()) for t in entry])
rawB = np.array([int((mask[t-1] & traded[t] & ~luS[t]).sum()) for t in entry])
poolA = np.where(above[entry], rawA, 0)
poolB = np.where(above[entry-1], rawB, 0)
print(f"SUPPLY963 entry_window={days[S]}..{days[e_end]} entry_days={len(entry)} "
      f"poolA_total={int(poolA.sum())} poolA_per_day={poolA.mean():.4f} "
      f"poolB_total={int(poolB.sum())} poolB_per_day={poolB.mean():.4f} "
      f"mask_prev_per_day={mask_prev.mean():.4f} rawA_per_day={rawA.mean():.4f} rawB_per_day={rawB.mean():.4f}")

def supply(cal, pool, raw, gate):
    flip, rr, whip = CAL[cal]['flip'], CAL[cal]['runs'], CAL[cal]['whip']
    in_whip = np.zeros(T, bool); in_iso = np.zeros(T, bool)
    len_of = np.zeros(T, int); pos_of = np.zeros(T, int)
    for s, e in rr:
        len_of[s:e+1] = e-s+1
        for k, t in enumerate(range(s, e+1), 1): pos_of[t] = k
        if e-s+1 >= 2: in_whip[s:e+1] = True
        else: in_iso[s] = True
    w, iso, f = in_whip[entry], in_iso[entry], flip[entry]
    cats = [('whipsaw_day_Lge2', w), ('non_whipsaw_day', ~w),
            ('isolated_flip_day_L1', iso), ('nonflip_day', ~f),
            ('whipsaw_L2_day', w & (len_of[entry] == 2)),
            ('whipsaw_L3_day', w & (len_of[entry] == 3)),
            ('whipsaw_Lge4_day', w & (len_of[entry] >= 4)),
            ('whipsaw_pos1_day', w & (pos_of[entry] == 1)),
            ('whipsaw_pos2_day', w & (pos_of[entry] == 2)),
            ('whipsaw_posge3_day', w & (pos_of[entry] >= 3)),
            ('all_flip_day', f), ('all_entry', np.ones(len(entry), bool))]
    for lab, sel in cats:
        print(f"SUPPLY963 cal={cal} cat={lab} days={int(sel.sum())} "
              f"share_entry_days={sel.mean():.4f} pool_total={int(pool[sel].sum())} "
              f"pool_per_day={pool[sel].mean() if sel.any() else float('nan'):.4f} "
              f"pool_median_day={np.median(pool[sel]) if sel.any() else float('nan'):.1f} "
              f"signal_day_share={(pool[sel]>0).mean() if sel.any() else float('nan'):.4f} "
              f"gate_open_share={gate[sel].mean() if sel.any() else float('nan'):.4f} "
              f"mask_prev_per_day={mask_prev[sel].mean() if sel.any() else float('nan'):.4f} "
              f"raw_per_day={raw[sel].mean() if sel.any() else float('nan'):.4f}")
    # 段级供给(只计入场窗内日; 段识别用全可算窗)
    inter = [(s, e) for s, e in whip if e >= S and s <= e_end]
    fully = [(s, e) for s, e in whip if s >= S and e <= e_end]
    tot = [int(pool[max(s, S)-S:min(e, e_end)-S+1].sum()) for s, e in inter]
    perday = [tot[i]/(min(e, e_end)-max(s, S)+1) for i, (s, e) in enumerate(inter)]
    imax = int(np.argmax(tot))
    print(f"SEGPOOL963 cal={cal} max_run_start={days[inter[imax][0]]} max_run_end={days[inter[imax][1]]} "
          f"max_run_L={inter[imax][1]-inter[imax][0]+1} max_run_pool_total={tot[imax]} "
          f"max_run_share_of_whipsaw_pool={tot[imax]/sum(tot):.4f}")
    print(f"SEGPOOL963 cal={cal} whipsaw_runs_intersect_entry={len(inter)} fully_inside_entry={len(fully)} "
          f"partial_at_entry_edge={len(inter)-len(fully)} "
          f"per_run_pool_total_in_entry_mean={np.mean(tot):.4f} median={np.median(tot):.1f} "
          f"min={min(tot)} max={max(tot)} zero_pool_runs={sum(1 for x in tot if x==0)} "
          f"per_run_pool_per_day_mean={np.mean(perday):.4f} median={np.median(perday):.4f}")
    # 逐年段内 vs 非段(入场窗内按日历日归年)
    for y in range(2021, 2027):
        ys = yrs_all[entry] == y
        print(f"YEARSUPPLY963 cal={cal} {y} entry_days={int(ys.sum())} "
              f"whipsaw_days={int((ys & w).sum())} whipsaw_pool_per_day="
              f"{pool[ys & w].mean() if (ys & w).any() else float('nan'):.4f} "
              f"non_whipsaw_days={int((ys & ~w).sum())} non_whipsaw_pool_per_day={pool[ys & ~w].mean():.4f} "
              f"whipsaw_mask_prev_per_day={mask_prev[ys & w].mean() if (ys & w).any() else float('nan'):.4f} "
              f"non_whipsaw_mask_prev_per_day={mask_prev[ys & ~w].mean():.4f}")
    for lab, y0, y1 in (('2021-23', 2021, 2023), ('2024-26', 2024, 2026)):
        ys = (yrs_all[entry] >= y0) & (yrs_all[entry] <= y1)
        print(f"SEGSUPPLY963 cal={cal} {lab} entry_days={int(ys.sum())} "
              f"whipsaw_days={int((ys & w).sum())} whipsaw_pool_per_day={pool[ys & w].mean():.4f} "
              f"non_whipsaw_days={int((ys & ~w).sum())} non_whipsaw_pool_per_day={pool[ys & ~w].mean():.4f} "
              f"whipsaw_mask_prev_per_day={mask_prev[ys & w].mean():.4f} "
              f"non_whipsaw_mask_prev_per_day={mask_prev[ys & ~w].mean():.4f}")

supply('A', poolA, rawA, above[entry])
supply('B', poolB, rawB, above[entry-1])
print("ANCHOR963 cited_not_recomputed 947/952/958 cal=A term_med(0.25/0.5/1%)=3.1533/2.5678/1.6957 "
      "p10p90_0.5=2.2130/2.9891 mdd_med=-0.1933/-0.2157/-0.2863 seg=1.1748/2.1858 "
      "yearly=0.9568/1.1758/1.0483/1.1343/1.8485/1.0405 weekly304_t=2.072 bench=1.3572 diff_t=1.345 "
      "roll24m=1.1250/1.2326/1.1891/2.0968; cal=B term_med=2.4714/1.9978/1.3029 p10p90_0.5=1.7411/2.2738 "
      "mdd_med=-0.2169/-0.2458/-0.3302 seg=1.0942/1.8259 weekly_t=1.436 diff_t_vs_bench=0.801 "
      "roll24m=1.1289/1.1868/1.2633/1.6729")
print("TRIALS963 trials=1 descriptive only, no tuning, no scan, no rule")
print("NOTE963 A primary, B parallel, 875/952 gate timing undecided; segment= maximal consecutive "
      "flip-day run, whipsaw=L>=2, in-segment day=flip day itself; pool gated zero when gate "
      "closed is mechanical (alternating in whipsaw), mask_prev/raw show pre-gate supply; "
      "segment days within a run are not independent; 12-09..11 isST placeholder unverified; "
      "paper only, no orders")
print("DONE963")
