#!/usr/bin/env python3
"""857 月度换仓 vs 周度换仓成本敏感性对照(纸面,不下单,零新参).

对象与换仓定义(跑前写死,节拍变体非新选参):
- 冷门池62版D+门(第62项定稿,引擎同847去门版加门):信号日t-1收盘候选
  pct(r20)>0.6 & pct(off60)<=0.2 & pct(amt20)<=0.2(elig内截面分位),
  入场日t收盘买(跳过停牌/封涨停/入场日不elig/已持有),8槽等权持10日收盘卖
  (跌停封死/停牌顺延,窗末强制),大盘门above[t]=主板等权lvl[t]>其20日均线
  (与入场同为t日收盘口径,348已知同日错位,锚点2.5349/-0.2157须复现),
  30 seeds(0..29)。节拍三档:每日开仓(原版)/仅每周首个交易日开仓/
  仅每月首个交易日开仓;持仓与离场规则不变,空槽在非开仓日闲置。
- 主板等权基准:持仓法再平衡,宇宙=主板&当日成交&非ST(当日isST)&价>=3,
  再平衡日收盘等权买入,价格用P=cumprod(1+Rc)(|R|>25%日收益置0,847口径)。
  节拍三档:每日/每周首个交易日/每月首个交易日再平衡(首日S建仓)。
  单边换手=0.5*sum|目标市值-当前市值|/净值(建仓=0.5);成本拖累因子
  (1-单边换手*往返成本档),即买+卖合计按往返档计、单边为其半。
- 成本往返0.25/0.5/1%三档同批并行(冷门为每槽往返扣减,847口径),
  另报0成本毛终值作拖累分解。年换手:冷门=年均买入槽数/8(买入名义倍数),
  等权=年均单边换手;年数=(2026-11-30-2021-01-04)/365.25。
面板cache_full5_v2+bs_aligned_v2(止2026-12-08);入场窗2021-01-04..2026-11-30。
试次:2对象x3节拍x3成本=18组合(毛值同批),零参数搜索,不挑最优节拍立新规则。
"""
import os, warnings, hashlib
from datetime import date
warnings.filterwarnings('ignore')
import numpy as np, pandas as pd
from scipy import stats
BASE = os.environ.get('W4_DATA_DIR', os.path.expanduser('~/workspace/18w-work'))
for f in ('data/cache_full5_v2.npz', 'bs_aligned_v2.npz'):
    h = hashlib.sha256(open(f'{BASE}/{f}', 'rb').read()).hexdigest()
    print(f'MANIFEST857 {f} sha256={h}')
d = np.load(f'{BASE}/data/cache_full5_v2.npz')
O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
b = np.load(f'{BASE}/bs_aligned_v2.npz'); ISST = b['isST'].astype(bool)
assert list(b['days']) == days and list(b['syms']) == syms
main = np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
print(f'PANEL857 {T}x{N} {days[0]}..{days[-1]} main_all={bool(main.all())} 12-10/12-11=未核实(面板止12-08)')
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
didx = {x: i for i, x in enumerate(days)}
S, E = didx['2021-01-04'], didx['2026-11-30']
COSTS = np.array([0.0, 0.0025, 0.005, 0.01])  # 0=毛值分解,后三档为P2三列
YEARS = (date(2026, 11, 30) - date(2021, 1, 4)).days / 365.25
print(f'WINDOW857 S={days[S]} E={days[E]} trading_days={E-S+1} years={YEARS:.4f}')

# ---- 特征(847逐字) ----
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
print(f'FUNNEL857 cand_stockdays_win={int(mask[S-1:E].sum())} gate_open_frac_win={above[S:E].mean():.4f} '
      f'elig_med_win={int(np.median(elig[S-1:E].sum(1)))}')

# ---- 节拍日集 ----
def first_days(keyfn):
    seen, out = set(), []
    for t in range(S, E):
        k = keyfn(days[t])
        if k not in seen:
            seen.add(k); out.append(t)
    return out
weekly_days = first_days(lambda ds: date.fromisoformat(ds).isocalendar()[:2])
monthly_days = first_days(lambda ds: ds[:7])
CAD = {'daily': list(range(S, E)), 'weekly': weekly_days, 'monthly': monthly_days}
print(f'CADENCE857 daily_days={len(CAD["daily"])} weekly_days={len(weekly_days)} monthly_days={len(monthly_days)} '
      f'weekly_first={days[weekly_days[0]]} monthly_first={days[monthly_days[0]]}')

# ---- 冷门62 D+门,节拍变体 ----
def cold_run(entry_days, nsim=30):
    eset = set(entry_days)
    cands = {}
    for t in entry_days:
        if above[t]:
            idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
            if len(idx): cands[t] = idx
    fin = np.zeros((nsim, 4)); mdd = np.zeros((nsim, 4)); curves = []; ntrs = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, 4), 1/8); hold = [-1]*8
        ent = [0]*8; exd = [0]*8; eq = np.zeros((E-S+1, 4)); ntr = 0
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
        fin[k] = eq[-1]; mdd[k] = (eq/np.maximum.accumulate(eq, 0)-1).min(0)
        curves.append(eq); ntrs.append(ntr)
    return fin, mdd, np.array(curves), ntrs

# ---- 等权基准持仓法再平衡 ----
def ew_run(rebal_days):
    rset = set(rebal_days)
    nav = np.ones((E-S+1, 4)); turn_total = 0.0; n_rebal = 0
    shares = np.zeros(N); base = np.ones(4); anchor_P = None; anchor_sh = None
    for t in range(S, E+1):
        if n_rebal:
            gross_ratio = float((anchor_sh*P[t]).sum()/(anchor_sh*anchor_P).sum())
            nav[t-S] = base * gross_ratio
        if t in rset and t < E:
            u = np.where(main & traded[t] & ~ISST[t] & (Cf[t] >= 3))[0]
            cur_val = shares * P[t]  # 持仓市值(无成本记账,各成本档同构成)
            V0 = 1.0 if n_rebal == 0 else cur_val.sum()
            tgt = np.zeros(N); tgt[u] = V0/len(u)
            oneway = 0.5*np.abs(tgt-cur_val).sum()/V0 if n_rebal else 0.5
            turn_total += oneway; n_rebal += 1
            nav[t-S] = nav[t-S] * (1 - oneway*COSTS)  # 成本拖累
            shares = tgt / P[t]
            base = nav[t-S].copy(); anchor_P = P[t].copy(); anchor_sh = shares.copy()
    fin = nav[-1]; mdd = (nav/np.maximum.accumulate(nav, 0)-1).min(0)
    return fin, mdd, nav, turn_total, n_rebal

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

def weekly_excess_t(curve1d, bench1d):
    dts = days[S:E+1]; wk_last = {}
    for k, ds in enumerate(dts):
        iso = date.fromisoformat(ds).isocalendar(); wk_last[(iso[0], iso[1])] = k
    wk = np.array(sorted(wk_last.values()))
    ex = np.diff(np.log(curve1d[wk])) - np.diff(np.log(bench1d[wk]))
    tt = stats.ttest_1samp(ex, 0)
    return len(ex), float(ex.mean()), float(tt.statistic), float(tt.pvalue)

results = {}
for cad in ('daily', 'weekly', 'monthly'):
    fin, mdd, cur, ntrs = cold_run(CAD[cad])
    med_curve = np.median(cur[:, :, 2], axis=0)  # 0.5%档
    seg, yr = seg_year(med_curve)
    nw, meanex, tw, pw = weekly_excess_t(med_curve, lvl[S:E+1])
    results[('cold', cad)] = dict(fin=fin, med_curve=med_curve)
    print(f'COLD857 cad={cad} ntr_med={np.median(ntrs):.0f} ntr_range={min(ntrs)}-{max(ntrs)} '
          f'buy_turnover_annual={np.median(ntrs)/8/YEARS:.4f} '
          + ' '.join(f'term_c{c:.3%}={np.median(fin[:,i]):.4f}' for i, c in enumerate(COSTS))
          + f' p10_c0.500%={np.percentile(fin[:,2],10):.4f} p90_c0.500%={np.percentile(fin[:,2],90):.4f} '
          f'mdd_med_c0.500%={np.median(mdd[:,2]):.4f} mdd_med_c0.250%={np.median(mdd[:,1]):.4f} mdd_med_c1.000%={np.median(mdd[:,3]):.4f} '
          f'seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} yr_ret={yr} '
          f'weeks={nw} mean_excess_log_vs_lvl={meanex:.5f} weekly_t={tw:.4f} p={pw:.4f}')
for cad in ('daily', 'weekly', 'monthly'):
    fin, mdd, nav, turn, nreb = ew_run(CAD[cad])
    seg, yr = seg_year(nav[:, 2])
    nw, meanex, tw, pw = weekly_excess_t(nav[:, 2], lvl[S:E+1])
    results[('ew', cad)] = dict(fin=fin, med_curve=nav[:, 2])
    print(f'EW857 cad={cad} n_rebal={nreb} oneway_turnover_total={turn:.4f} oneway_turnover_annual={turn/YEARS:.4f} '
          + ' '.join(f'term_c{c:.3%}={fin[i]:.4f}' for i, c in enumerate(COSTS))
          + f' mdd_c0.500%={mdd[2]:.4f} mdd_c0.250%={mdd[1]:.4f} mdd_c1.000%={mdd[3]:.4f} '
          f'seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} yr_ret={yr} '
          f'weeks={nw} mean_excess_log_vs_lvl={meanex:.5f} weekly_t={tw:.4f} p={pw:.4f}')
# 同节拍冷门 vs 等权周差t(0.5%)
for cad in ('daily', 'weekly', 'monthly'):
    nw, meanex, tw, pw = weekly_excess_t(results[('cold', cad)]['med_curve'], results[('ew', cad)]['med_curve'])
    print(f'DIFF857 cad={cad} cold_minus_ew weeks={nw} mean_excess_log={meanex:.5f} weekly_t={tw:.4f} p={pw:.4f}')
# 成本拖累:终值对毛值比
for obj in ('cold', 'ew'):
    for cad in ('daily', 'weekly', 'monthly'):
        f = results[(obj, cad)]['fin']
        med = np.median(f, 0) if obj == 'cold' else f
        print(f'DRAG857 {obj} cad={cad} term_ratio_vs_gross c0.250%={med[1]/med[0]:.4f} c0.500%={med[2]/med[0]:.4f} c1.000%={med[3]/med[0]:.4f} '
              f'log_drag_c0.500%={np.log(med[0]/med[2]):.4f}')
print(f'ANCHOR857 cold_daily term_c0.500%={np.median(results[("cold","daily")]["fin"][:,2]):.4f} (62项载2.5349) '
      f'lvl_term_win={lvl[E]/lvl[S-1]:.4f}')
print('TRIALS857 零新参零参数搜索;2对象x3节拍x3成本=18组合+毛值同批;节拍为执行变体不挑最优立规则;规则冻结自62项')
print('NOTE857 paper only;冷门门above[t]为入场日收盘口径(348同日错位已知);等权宇宙/成本拖累为本项写死定义,与K2口径不可直接比;滑点未核实')
print('DONE857')
