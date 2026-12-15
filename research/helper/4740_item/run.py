#!/usr/bin/env python3
"""4740: 62冷门池逐年表(2016-2026) vs 主板等权. formal_pass=0 诊断,不扫参.
面板 2020-09-28..2026-12-08; 2016-2019无数据HOLD, 2020不完整年.
组合: T收盘信号, T+1开盘买(开盘涨幅>=9.5%剔除), 候选>20爆发日不进新仓,
每买入日新篮子投入当日NAV的1/10, 篮内等权, 持有10交易日(买入日b, b+10收盘卖,
跌停/停牌顺延<=60日), 现金余量不计息. 成本=往返% x 投入额, 卖出时扣除.
对照: 主板+有成交+非ST(点时isST)+Cf>=3, 前一日成分等权日收益连乘(无成本)."""
import os, sys
import numpy as np
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} isST_dtype={bs['isST'].dtype} isST_share={ISST.mean():.4f}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0)
amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)

# ---- 锚 ----
e_last, c_last = int(elig[-1].sum()), int(mask[-1].sum())
print(f"ANCHOR {days[-1]} elig={e_last} ref=2822 cand={c_last} ref=3 codes={[syms[i] for i in np.where(mask[-1])[0]]}")
if (e_last, c_last) != (2822, 3):
    print("ANCHOR MISMATCH STOP"); sys.exit(1)
cand_cnt = mask.sum(1); elig_cnt = elig.sum(1)
first_sig = next(t for t in range(T) if cand_cnt[t] > 0)
print(f"FUNNEL elig_med={np.median(elig_cnt[elig_cnt>0]):.0f} cand_total={cand_cnt.sum()} "
      f"cand_days={int((cand_cnt>0).sum())} burst_gt20_days={int((cand_cnt>20).sum())} "
      f"first_signal={days[first_sig]} zero_cand_days_after_first={int((cand_cnt[first_sig:]==0).sum())}")

HOLD = 10
def simulate(cost):
    cash = 1.0; pos = []  # [stock, shares(value/entry_px), entry_day, exit_day, invested]
    nav = np.ones(T); ntr = 0; deferred = 0; skipped_lu = 0; cohorts = 0; expo = np.zeros(T)
    for t in range(T):
        # 卖出(到期且可卖; 末日不强卖, 按市值计)
        keep = []
        for p in pos:
            i, sh, b, ex, inv = p
            if t >= ex and t < T-1 and traded[t, i] and not dnS[t, i]:
                cash += sh*Cf[t, i] - cost*inv; ntr += 1
                if t > ex: deferred += 1
            elif t >= ex+60 and t < T-1:
                cash += sh*Cf[t, i] - cost*inv; ntr += 1; deferred += 1
            else:
                keep.append(p)
        pos = keep
        # 买入: 昨日信号
        if t >= 1 and 0 < cand_cnt[t-1] <= 20:
            idx = [i for i in np.where(mask[t-1])[0]
                   if traded[t, i] and np.isfinite(O[t, i]) and O[t, i] > 0
                   and O[t, i]/Cf[t-1, i]-1 < 0.095]
            skipped_lu += int(cand_cnt[t-1]) - len(idx)
            nav_now = cash + sum(p[1]*Cf[t-1, p[0]] for p in pos)
            budget = min(nav_now/HOLD, cash)
            if idx and budget > 0:
                per = budget/len(idx); cohorts += 1
                for i in idx:
                    pos.append([int(i), per/O[t, i], t, t+HOLD, per])
                cash -= budget
        mv = sum(p[1]*Cf[t, p[0]] for p in pos)
        nav[t] = cash + mv; expo[t] = mv/nav[t] if nav[t] > 0 else 0
    return nav, ntr, deferred, skipped_lu, cohorts, expo, len(pos)

# 对照组
ctrl_mask = main & traded & (~ISST) & (Cf >= 3)
ctrl_ret = np.zeros(T)
for t in range(1, T):
    m = ctrl_mask[t-1] & traded[t] & ~bad[t]
    ctrl_ret[t] = Rc[t, m].mean() if m.any() else 0.0
ctrl_nav = np.cumprod(1+ctrl_ret)
print(f"CTRL main-board EW prior-day members med={np.median(ctrl_mask.sum(1)):.0f} final={ctrl_nav[-1]:.4f}")

navs = {}
for cost in (0.0025, 0.005, 0.01):
    nav, ntr, dfr, sk, coh, expo, openpos = simulate(cost)
    navs[cost] = nav
    pk = np.maximum.accumulate(nav); mdd = (nav/pk-1).min()
    print(f"COST {cost:.4f} final={nav[-1]:.4f} mdd={mdd:.4f} trades_closed={ntr} cohorts={coh} "
          f"deferred={dfr} skipped_open_lu_or_untraded={sk} open_pos_end={openpos} "
          f"expo_mean_after_first={expo[first_sig:].mean():.3f}")
pk = np.maximum.accumulate(ctrl_nav)
print(f"CTRL final={ctrl_nav[-1]:.4f} mdd={(ctrl_nav/pk-1).min():.4f}")

def year_ret(nav, y):
    idx = [t for t in range(T) if days[t][:4] == str(y)]
    if not idx: return None
    i0 = idx[0]-1
    base = nav[i0] if i0 >= 0 else 1.0
    return nav[idx[-1]]/base - 1

print("YEAR strat@0.25% strat@0.5% strat@1% ctrl diff(0.5-ctrl) loss_flag")
for y in range(2016, 2027):
    if y < 2020:
        print(f"YEAR {y} HOLD no_panel_data unverified"); continue
    r = [year_ret(navs[c], y) for c in (0.0025, 0.005, 0.01)]
    rc = year_ret(ctrl_nav, y)
    note = " PARTIAL_from_2020-09-28_cash_until_first_signal" if y == 2020 else (" PARTIAL_to_2026-12-08" if y == 2026 else "")
    print(f"YEAR {y} {r[0]:+.4f} {r[1]:+.4f} {r[2]:+.4f} ctrl={rc:+.4f} diff={r[1]-rc:+.4f} "
          f"loss={int(r[1]<0)} ctrl_loss={int(rc<0)}{note}")

def seg(nav, y0, y1):
    idx = [t for t in range(T) if y0 <= int(days[t][:4]) <= y1]
    i0 = idx[0]-1; base = nav[i0] if i0 >= 0 else 1.0
    return nav[idx[-1]]/base
for c in (0.0025, 0.005, 0.01):
    print(f"SEG cost={c:.4f} 2021-23={seg(navs[c],2021,2023):.4f} 2024-26={seg(navs[c],2024,2026):.4f} final={navs[c][-1]:.4f}")
print(f"SEG ctrl 2021-23={seg(ctrl_nav,2021,2023):.4f} 2024-26={seg(ctrl_nav,2024,2026):.4f} final={ctrl_nav[-1]:.4f}")

# 按周(ISO周末最后交易日)对数收益
import datetime as dt
wk = {}
for t in range(T):
    dte = dt.date.fromisoformat(days[t]); wk.setdefault(dte.isocalendar()[:2], t)
ends = sorted(wk.values())
def weekly(nav):
    lv = np.log(nav[ends]); return np.diff(lv)
ws, wc = weekly(navs[0.005]), weekly(ctrl_nav)
# 只取策略已开始(first_signal后)的周
keep = np.array([ends[i+1] > first_sig for i in range(len(ends)-1)])
ws, wc = ws[keep], wc[keep]
for name, x in [("strat_weekly", ws), ("ctrl_weekly", wc), ("diff_paired", ws-wc)]:
    tt = stats.ttest_1samp(x, 0)
    print(f"WEEKLY {name} n={len(x)} mean={x.mean():+.5f} sd={x.std(ddof=1):.5f} t={tt.statistic:.3f} p={tt.pvalue:.4f}")
print("ROLLING_OOS not_run diagnostic_only formal_pass=0 split_half=not_run")
print(f"SUMMARY final@0.5={navs[0.005][-1]:.4f} ctrl={ctrl_nav[-1]:.4f} panel={days[0]}..{days[-1]} formal_pass=0")
