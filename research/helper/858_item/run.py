#!/usr/bin/env python3
"""858 最大回撤区间复盘:三主线最差3段回撤的原因与规避规则可行性(纸面,不下单,零新参).

三主线净值(0.5%往返成本主列,0.25/1%终值同批;区间2021-01-04..2026-11-30):
- W4(116项):前日涨停R>=9.5%、t-2无涨停、主板、信号日非ST、价>=3、rp60<=0.50,
  次日开盘比落[0.960,0.970]开盘买,持1日次日收盘卖(跌停/停牌顺延),单票随机
  30 seeds、1万整手、占仓至离场(841引擎逐字);日净值=持仓期按Cf盯市,
  离场日扣成本;报30 seeds日中位曲线(终值锚3.7996)。
- 冷门池62版D+门(62项):同857引擎(候选分位规则+above[t]门,8槽持10日),
  30 seeds日中位曲线(终值锚2.5349)。
- 恐慌腿(12/88项锚点,本项写死独立版):恐慌日=主板非ST当日跌幅<=-9.5%家数>=50
  (窗内须=78天,12项载),次日收盘买主板等权lvl篮子、持5日收盘卖,单仓占仓
  (重叠信号跳过),往返成本离场扣;日净值按lvl盯市。88原加仓仓位未核实,
  本项独立版终值与12项全主板持5日1.5616口径或异,只作回撤复盘对象不立候选。
回撤段:中位净值峰-谷-恢复分段(恢复=净值回到前峰),未恢复段以窗末截断;
按深度取最差3段(段间不重叠)。每段报峰/谷/恢复日、深度、峰-谷与峰-恢复
交易日数、同期主板等权lvl峰-谷涨跌、信号密度(W4信号数/冷门候选只次与门开率/
恐慌日数)及全期密度基线。规避规则只评估可行性、引用已有证伪,不新挖参数不立新规则。
面板cache_full5_v2+bs_aligned_v2(止2026-12-08)。试次:3主线x3成本同批,零搜索。
"""
import os, warnings, hashlib
from datetime import date
from collections import defaultdict
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for f in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    h = hashlib.sha256(open(f'{BASE}/{f}', 'rb').read()).hexdigest()
    print(f'MANIFEST858 {f} sha256={h}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL858 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())} 12-10/12-11=未核实(面板止12-08)')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
COSTS = np.array([0.0025, 0.005, 0.01])
print(f'WINDOW858 S={days[S]} E={days[E]} trading_days={E-S+1}')

# ---- 公共特征(847/841逐字) ----
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0., R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2); off60 = Cf/hi60-1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(off60) <= 0.2) & (pct(amt20) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
ma20 = np.full(T, np.nan); _cs = np.cumsum(lvl)
ma20[19:] = (_cs[19:] - np.concatenate([[0], _cs[:-20]]))/20
above = lvl > ma20

# ---- 冷门62 D+门日中位曲线(857引擎) ----
def cold_curves(nsim=30):
    cands = {}
    for t in range(S, E):
        if above[t]:
            idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
            if len(idx): cands[t] = idx
    fin = np.zeros((nsim, 3)); curves = []; ntrs = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, 3), 1/8); hold = [-1]*8
        ent = [0]*8; exd = [0]*8; eq = np.zeros((E-S+1, 3)); ntr = 0
        for t in range(S, E+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == E):
                    cap[j] *= (P[t, i]/P[ent[j], i]-COSTS); hold[j] = -1; ntr += 1
            if t < E and t in cands:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    cl = [i for i in cands[t] if i not in set(h for h in hold if h >= 0)]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10
            v = cap.copy()
            for j in range(8):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-S] = v.sum(0)
        fin[k] = eq[-1]; curves.append(eq); ntrs.append(ntr)
    return fin, np.array(curves), ntrs

# ---- W4日中位曲线(841引擎+盯市) ----
valid = np.isfinite(C) & ~(np.abs(R) > 0.25)
LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
rp60 = (Cf-L60)/(H60-L60)
CAP = 10_000.0
def w4_exit(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_frac(price):
    if not np.isfinite(price) or price <= 0: return 0.0
    sh = int(CAP//(price*100))*100
    return sh*price/CAP if sh > 0 else 0.0
w4_sig = {}
for t in range(S+1, E):
    base = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.50)
    idx = np.where(base)[0]
    if len(idx):
        op = O[t, idx]/Cf[t-1, idx]
        keep = idx[(op >= 0.960) & (op <= 0.970)]
        if len(keep): w4_sig[t] = [int(i) for i in keep]
print(f'FUNNEL858 W4 signals={sum(len(v) for v in w4_sig.values())} signal_days={len(w4_sig)} (841载247/186)')
def w4_curves(nsim=30):
    fin = np.zeros((nsim, 3)); curves = []; ntrs = []
    for k in range(nsim):
        rng = np.random.default_rng(k); tl = []; free = S
        for en in sorted(w4_sig):
            if en < free: continue
            idx = [i for i in w4_sig[en] if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = w4_exit(en, i)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        trades, free2 = [], S
        for en, x, i in tl:
            if en < free2: continue
            bp = O[en, i]; f = lot_frac(bp)
            if f <= 0: continue
            trades.append((en, x, i, float(bp), float(f))); free2 = x+1
        eq = np.ones((E-S+1, 3)); cap = np.ones(3); ti = 0
        for t in range(S, E+1):
            while ti < len(trades) and trades[ti][1] < t:
                en, x, i, bp, f = trades[ti]
                cap = cap*(1+f*(C[x, i]/bp-1-COSTS)); ti += 1
            if ti < len(trades) and trades[ti][0] <= t <= trades[ti][1]:
                en, x, i, bp, f = trades[ti]
                if t == x:
                    eq[t-S] = cap*(1+f*(C[x, i]/bp-1-COSTS))
                else:
                    eq[t-S] = cap*(1+f*(Cf[t, i]/bp-1))
            else:
                eq[t-S] = cap
        # 窗末后离场的交易不计入窗内净值(841终值含之,差异在此注明)
        fin[k] = eq[-1]; curves.append(eq); ntrs.append(len(trades))
    return fin, np.array(curves), ntrs

# ---- 恐慌腿独立版 ----
dn_cnt = (main & traded & ~ISST & (R <= -0.095)).sum(1)
panic_days = [t for t in range(S, E) if dn_cnt[t] >= 50]
def panic_curve():
    eq = np.ones((E-S+1, 3)); cap = np.ones(3); free = S; trades = []
    for t in panic_days:
        en, x = t+1, t+1+5
        if en < free or x > E: continue
        trades.append((en, x)); free = x+1
    ti = 0
    for t in range(S, E+1):
        while ti < len(trades) and trades[ti][1] < t:
            en, x = trades[ti]; cap = cap*(lvl[x]/lvl[en]-COSTS); ti += 1
        if ti < len(trades) and trades[ti][0] <= t <= trades[ti][1]:
            en, x = trades[ti]
            eq[t-S] = cap*(lvl[x]/lvl[en]-COSTS) if t == x else cap*(lvl[t]/lvl[en])
        else:
            eq[t-S] = cap
    return eq, trades
print(f'FUNNEL858 panic_days={len(panic_days)} (12项载78) first={days[panic_days[0]]} last={days[panic_days[-1]]}')

# ---- 回撤段 ----
def episodes(curve):
    eps = []; peak_i = 0; peak_v = curve[0]; trough_i = 0; trough_v = curve[0]
    for t in range(1, len(curve)):
        if curve[t] >= peak_v:
            if trough_v < peak_v:
                eps.append((peak_i, trough_i, t, trough_v/peak_v-1))
            peak_i, peak_v, trough_i, trough_v = t, curve[t], t, curve[t]
        elif curve[t] < trough_v:
            trough_i, trough_v = t, curve[t]
    if trough_v < peak_v:
        eps.append((peak_i, trough_i, None, trough_v/peak_v-1))
    return sorted(eps, key=lambda z: z[3])

def seg_year(curve1d):
    dts = days[S:E+1]
    i23 = max(i for i, x in enumerate(dts) if x <= '2023-12-29')
    i24 = min(i for i, x in enumerate(dts) if x >= '2024-01-02')
    seg = (curve1d[i23]/curve1d[0], curve1d[-1]/curve1d[i24-1])
    yr = {}
    for y in range(2021, 2027):
        idx = [i for i, x in enumerate(dts) if x[:4] == str(y)]
        yr[y] = round(float(curve1d[idx[-1]]/(curve1d[idx[0]-1] if idx[0] > 0 else 1.0)-1), 4)
    return seg, yr

def weekly_excess_t(curve1d):
    dts = days[S:E+1]; wk_last = {}
    for k, ds in enumerate(dts):
        iso = date.fromisoformat(ds).isocalendar(); wk_last[(iso[0], iso[1])] = k
    wk = np.array(sorted(wk_last.values()))
    ex = np.diff(np.log(curve1d[wk])) - np.diff(np.log(lvl[S+wk]))
    tt = stats.ttest_1samp(ex, 0)
    return len(ex), float(ex.mean()), float(tt.statistic), float(tt.pvalue)

cold_fin, cold_cur, cold_ntr = cold_curves()
w4_fin, w4_cur, w4_ntr = w4_curves()
panic_eq, panic_trades = panic_curve()
LINES = {
    'W4': (w4_fin, np.median(w4_cur[:, :, 1], axis=0), np.median(w4_ntr)),
    'COLD62': (cold_fin, np.median(cold_cur[:, :, 1], axis=0), np.median(cold_ntr)),
    'PANIC': (panic_eq[-1][None, :], panic_eq[:, 1], len(panic_trades)),
}
# 信号密度基线(全窗日均)
w4_sig_per_day = np.zeros(T)
for t, v in w4_sig.items(): w4_sig_per_day[t] = len(v)
cand_per_day = mask.sum(1).astype(float)
panic_flag = np.zeros(T); panic_flag[panic_days] = 1
print(f'DENSITY858 fullwin W4_sig_per_day={w4_sig_per_day[S:E].mean():.4f} cold_cand_per_day={cand_per_day[S:E].mean():.4f} '
      f'gate_open_frac={above[S:E].mean():.4f} panic_days_per_100d={panic_flag[S:E].mean()*100:.4f}')
for name, (fin, med_curve, ntr) in LINES.items():
    seg, yr = seg_year(med_curve)
    nw, meanex, tw, pw = weekly_excess_t(med_curve)
    mdd = float((med_curve/np.maximum.accumulate(med_curve)-1).min())
    print(f'LINE858 {name} ntr_med={ntr:.0f} '
          + ' '.join(f'term_c{c:.3%}={np.median(fin[:,i]):.4f}' for i, c in enumerate(COSTS))
          + f' p10_c0.500%={np.percentile(fin[:,1],10):.4f} p90_c0.500%={np.percentile(fin[:,1],90):.4f} '
          f'mdd_medcurve_c0.500%={mdd:.4f} seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} yr_ret={yr} '
          f'weeks={nw} mean_excess_log_vs_lvl={meanex:.5f} weekly_t={tw:.4f} p={pw:.4f}')
    eps = episodes(med_curve)
    print(f'EPS858 {name} n_episodes={len(eps)} depths_sorted={[round(float(e[3]),4) for e in eps[:6]]}')
    for rank, (pk, tr, rec, depth) in enumerate(eps[:3], 1):
        a, b_ = S+pk, S+tr
        rec_s = days[S+rec] if rec is not None else '未恢复(窗末截断)'
        rec_dur = (rec-pk) if rec is not None else (E-S-pk)
        print(f'EP858 {name} rank={rank} peak={days[a]} trough={days[b_]} recovery={rec_s} depth={depth:.4f} '
              f'peak_to_trough_days={tr-pk} peak_to_recovery_days={rec_dur} '
              f'ew_lvl_peak_to_trough={lvl[b_]/lvl[a]-1:.4f} '
              f'W4_sig_in_ep={int(w4_sig_per_day[a:b_+1].sum())} W4_sig_per_day_ep={w4_sig_per_day[a:b_+1].mean():.4f} '
              f'cold_cand_per_day_ep={cand_per_day[a:b_+1].mean():.4f} gate_open_frac_ep={above[a:b_+1].mean():.4f} '
              f'panic_days_in_ep={int(panic_flag[a:b_+1].sum())}')
print(f'ANCHOR858 W4 term_c0.500%={np.median(w4_fin[:,1]):.4f} (841载3.7996,窗末后离场差异见docstring) '
      f'COLD62 term_c0.500%={np.median(cold_fin[:,1]):.4f} (62项载2.5349) PANIC term_c0.500%={panic_eq[-1,1]:.4f} ntr={len(panic_trades)}')
print('TRIALS858 零新参零参数搜索;3主线x3成本同批;回撤段为描述统计不立规避新规则')
print('NOTE858 paper only;中位曲线回撤浅于单seed回撤中位(冷门/W4);恐慌腿为本项写死独立版,88原仓位未核实;滑点未核实')
print('DONE858')
