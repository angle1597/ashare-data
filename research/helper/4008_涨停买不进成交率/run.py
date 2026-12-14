#!/usr/bin/env python3
"""4008 涨停买不进成交率估计: paper only, 只估计不改规则, formal_pass=0.

信号层逐字复用4005 (3071变体): 主板前缀/上市>=120日/价>=3/PIT isST剔除/
近60日无|收益|>25%/r20分位>0.6+amt20分位<=0.2+off60分位<=0.2;
T日信号, T+1日 (入场日u=t+1) 核查买不进. 窗口同4005: 信号日t in [s,e),
s=2021-01-04, e=2026-11-30 (入场日至2026-11-30), 候选总数锚8425/爆发日42.
3036窗口为入场日u in [s,e) (信号日整体前移一日), 候选8423/封涨停187,
本脚本一并复现作交叉核对, 主口径用4005窗口.

T+1日三类涨停 (日线近似, 盘中封单/排队成交未核实):
 1) 一字板 oneword: 有成交 & 收盘封涨停(luS) & max(O,H,L,C)<=min(O,H,L,C)*1.001
 2) 开盘即涨停 openLU: 有成交 & 开盘涨幅 O/Cf[t]-1 >= 0.098
    (信号日价>=3, 涨停价按分取整后开盘涨幅下限约9.83%, 9.8%阈值可捕获
     真涨停开盘且排除距涨停>0.2%的近涨停开盘; 敏感性另报>=9.5%口径)
 3) 收盘封涨停 sealed: luS逐字 = 有成交 & R>=9.5% & 收盘>=最高价*0.999
互斥拆分: 一字板 / 开盘涨停非一字且收盘封 / 开盘涨停且收盘未封(收盘可买) /
 收盘封但非开盘涨停. 现行规则T+1收盘买、非封涨停才可买, 故严格买不进=收盘封;
 开盘涨停但收盘打开者在收盘口径下可买 (盘中排队能否成交未核实).
分母两口径全报: (A)含爆发日全部信号候选; (B)剔除信号日候选>20的爆发日
 (3071变体爆发日不进槽口径). 逐年按入场日u年份归属.
另报入场日漏斗: 有成交/资格复核通过(elig[u])/可买(elig&非封涨停).
"""
import sys, os, time, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
from collections import defaultdict
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 冷门引擎信号层 (4005/3071 verbatim) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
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
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"FULL window signal {days[s]}..{days[e-1]} entry {days[s+1]}..{days[e]} signal_days={e-s}")
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
burst_sig = [t for t in sig if int(mask[t].sum()) > 20]
print(f"FUNNEL cand/day median={np.median(cn):.1f} mean={np.mean(cn):.2f} zero_days={int((cn==0).sum())}/{len(cn)} elig/day median={np.median([int(elig[t].sum()) for t in sig]):.0f} cand_total={int(cn.sum())} cand_max={int(cn.max())}")
print(f"BURST_DAYS n={len(burst_sig)}/{len(sig)} share={len(burst_sig)/len(sig):.4f} burst_cand={int(sum(int(mask[t].sum()) for t in burst_sig))}")
assert int(cn.sum()) == 8425 and len(burst_sig) == 42, "4005 anchors failed, stop"

# ---------- T+1 三类涨停定义 ----------
OG = np.full_like(C, np.nan); OG[1:] = O[1:]/Cf[:-1]-1   # 入场日开盘涨幅 vs 信号日收盘
openLU = traded & (OG >= 0.098)
openLU95 = traded & (OG >= 0.095)
mx = np.fmax(np.fmax(O, H), np.fmax(L, C)); mn = np.fmin(np.fmin(O, H), np.fmin(L, C))
oneword = luS & (mx <= mn*1.001)

KEYS = ['den', 'traded_u', 'elig_u', 'oneword', 'openLU', 'openLU95', 'sealed',
        'open_sealed_nonone', 'open_notsealed', 'sealed_notopen', 'union_any',
        'buyable_close', 'sealed_elig_u']
def tally(sig_days):
    """按入场年+全期汇总; 返回 dict year->dict, 及有封涨停候选日数等."""
    agg = defaultdict(lambda: defaultdict(int))
    days_cand = days_sealed = days_open = 0
    for t in sig_days:
        ii = np.where(mask[t])[0]; u = t+1
        if len(ii) == 0: continue
        days_cand += 1
        ow, op, op95, se = oneword[u, ii], openLU[u, ii], openLU95[u, ii], luS[u, ii]
        if se.any(): days_sealed += 1
        if op.any(): days_open += 1
        vals = dict(den=len(ii), traded_u=int(traded[u, ii].sum()),
                    elig_u=int(elig[u, ii].sum()), oneword=int(ow.sum()),
                    openLU=int(op.sum()), openLU95=int(op95.sum()), sealed=int(se.sum()),
                    open_sealed_nonone=int((op & se & ~ow).sum()),
                    open_notsealed=int((op & ~se).sum()),
                    sealed_notopen=int((se & ~op).sum()),
                    union_any=int((op | se).sum()),
                    buyable_close=int((elig[u, ii] & ~se).sum()),
                    sealed_elig_u=int((se & elig[u, ii]).sum()))
        for y in (days[u][:4], 'FULL'):
            for k, v in vals.items(): agg[y][k] += v
    return agg, days_cand, days_sealed, days_open

def show(label, sig_days):
    agg, dc, dse, dop = tally(sig_days)
    print(f"== {label} signal_days={len(sig_days)} days_with_cand={dc} days_with_sealed={dse} days_with_openLU={dop}")
    for y in ['2021', '2022', '2023', '2024', '2025', '2026', 'FULL']:
        a = agg[y]; den = a['den']
        def pc(k): return f"{a[k]}({a[k]/den:.4f})" if den else "0(-)"
        print(f"{label} {y} den={den} oneword={pc('oneword')} openLU={pc('openLU')} "
              f"openLU95={pc('openLU95')} sealed={pc('sealed')} sealed_elig_u={pc('sealed_elig_u')} "
              f"open_sealed_nonone={pc('open_sealed_nonone')} open_notsealed={pc('open_notsealed')} "
              f"sealed_notopen={pc('sealed_notopen')} union_any={pc('union_any')} "
              f"traded_u={pc('traded_u')} elig_u={pc('elig_u')} buyable_close={pc('buyable_close')}")
    a = agg['FULL']
    print(f"{label} COND sealed={a['sealed']} oneword_share_of_sealed={a['oneword']/a['sealed']:.4f} "
          f"openLU_share_of_sealed={(a['oneword']+a['open_sealed_nonone'])/a['sealed']:.4f} "
          f"openLU={a['openLU']} sealed_share_of_openLU={(a['oneword']+a['open_sealed_nonone'])/a['openLU']:.4f} "
          f"oneword_share_of_openLU={a['oneword']/a['openLU']:.4f} "
          f"not_buyable_close={a['den']-a['buyable_close']}({(a['den']-a['buyable_close'])/a['den']:.4f})")
    return agg

aggA = show('A_INCL_BURST', sig)
aggB = show('B_EXCL_BURST', [t for t in sig if int(mask[t].sum()) <= 20])
aggBurst = show('BURST_ONLY', burst_sig)
assert aggA['FULL']['den'] == 8425 and aggA['FULL']['sealed'] == 187, "sealed anchor failed, stop"

# ---------- 3036 窗口交叉核对 (入场日 u in [s,e), 信号日 u-1) ----------
aggC, dc, dse, dop = tally(list(range(s-1, e-1)))
a = aggC['FULL']
print(f"C_3036WIN den={a['den']} sealed={a['sealed']}({a['sealed']/a['den']:.4f}) "
      f"oneword={a['oneword']} openLU={a['openLU']} days_with_cand={dc} days_with_sealed={dse}")
assert a['den'] == 8423 and a['sealed'] == 187, "3036 cross-check failed, stop"

print("NOTE intraday seal/queue fill unverified (daily bars only); openLU-but-not-sealed counted buyable at close per frozen rule; no rule change")
print("TRIALS configs=1 frozen definition, 3 limit-up types + 1 threshold sensitivity (9.5%); descriptive estimate only")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")
