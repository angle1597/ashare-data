#!/usr/bin/env python3
"""4069 62纸面开盘信号复核: 按3079冻结规格复核今日(2026-12-15)信号门.
冻结规格(3079/3071): 主板elig(PIT isST<0.5,价>=3,nhist>=120), 信号t-1
pct(r20)>0.6 & pct(amt20)<=0.2 & pct(off60)<=0.2, 爆发日候选>20不进槽,
8槽字典序, 持10日T+1. isST缺失fail-closed: 正式信号0, 不下单, 纸面0/30.
实测: 引擎cache止日/isST覆盖, 最新可用信号日候选数/爆发门,
data-3y延伸段isST覆盖, 影子候选(isST沿用引擎末日代理, 未核实).
formal_pass=0. 试验计数=1次门状态复核, 无参数搜索.
"""
import sys, os, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
import pandas as pd
W = pathlib.Path.home() / "workspace"
TODAY = "2026-12-15"

d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
print(f"ENGINE {days[0]}..{days[-1]} T={len(days)} N={len(syms)}")
for i in range(len(days) - 3, len(days)):
    col = ISST[i]
    print(f"ENGINE_ISST {days[i]} finite={int(np.isfinite(col).sum())} st={int((col>=0.5).sum())} nan={int((~np.isfinite(col)).sum())}")

# data-3y 延伸段
df = pd.read_csv(W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz",
                 usecols=['date', 'symbol', 'open', 'high', 'low', 'close', 'volume', 'isST', 'source'])
print(f"DATA3Y max_date={df.date.max()} rows={len(df)}")
tail = df[df.date >= '2026-12-07']
for dt, g in tail.groupby('date'):
    print(f"DATA3Y_DAY {dt} rows={len(g)} isST_nonnull={int(g.isST.notna().sum())} "
          f"st={int((g.isST>=0.5).sum())} src={','.join(sorted(set(g.source.astype(str))))}")

# 延伸面板: 引擎 + data-3y 中引擎末日之后的交易日; isST代理沿用引擎末日(未核实)
ext_dates = sorted(x for x in df.date.unique() if x > days[-1])
sidx = {s: j for j, s in enumerate(syms)}
panels = {k: [arr] for k, arr in zip('OCHLV', (O, C, H, L, V))}
isST_rows = [ISST]
all_days = list(days)
for dt in ext_dates:
    g = df[df.date == dt]
    row = {k: np.full(len(syms), np.nan) for k in 'OCHLV'}
    for _, r in g.iterrows():
        j = sidx.get(str(r.symbol))
        if j is None:
            continue
        row['O'][j], row['C'][j], row['H'][j], row['L'][j], row['V'][j] = \
            r.open, r.close, r.high, r.low, r.volume
    for k in 'OCHLV':
        panels[k].append(row[k][None, :])
    isST_rows.append(ISST[-1:].copy())  # 代理, 未核实
    all_days.append(dt)
O, C, H, L, V = (np.vstack(panels[k]) for k in 'OCHLV')
ISST_X = np.vstack(isST_rows)
T, N = C.shape
print(f"EXTENDED {all_days[0]}..{all_days[-1]} T={T} ext_dates={ext_dates}")

# ---------- 冷门引擎信号层 (4050/3071 verbatim) ----------
main = np.array([s[2:5] in ('600', '601', '603', '605', '000', '001', '002', '003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST_X < 0.5) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300:
            continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o + 0.5) / len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

# 近10个面板日候选数/爆发门; 引擎段=正式口径, 延伸段=影子(未核实)
for t in range(T - 10, T):
    n = int(mask[t].sum()); ne = int(elig[t].sum())
    tag = "ENGINE" if all_days[t] <= days[-1] else "SHADOW_UNVERIFIED"
    cands = sorted(syms[j] for j in np.where(mask[t])[0])
    print(f"SIGNAL_DAY {all_days[t]} {tag} elig={ne} cand={n} burst_gt20={n>20} cands={cands}")

last_engine = days[-1]; li = all_days.index(last_engine)
print(f"LATEST_USABLE_SIGNAL_DAY {last_engine} cand={int(mask[li].sum())} "
      f"burst_gt20={int(mask[li].sum())>20} elig={int(elig[li].sum())}")
shadow_day = all_days[-1]; si = T - 1
print(f"SHADOW_SIGNAL_DAY {shadow_day} cand={int(mask[si].sum())} "
      f"burst_gt20={int(mask[si].sum())>20} elig={int(elig[si].sum())} isST=proxy_{last_engine}_UNVERIFIED")

# 今日正式判定: 信号日应为上一交易日(面板末日), 但该日isST全缺失且引擎未延伸
prev = df[df.date == shadow_day]
isST_ok = int(prev.isST.notna().sum()) > 0
formal = int(mask[si].sum()) if isST_ok else 0
print(f"TODAY {TODAY} prev_day={shadow_day} prev_isST_nonnull={int(prev.isST.notna().sum())}/{len(prev)} "
      f"formal_signal={formal} verdict={'GO' if isST_ok else 'NO_GO_FAIL_CLOSED'}")
print("PAPER 0/30 nav=1.000000 orders=0 formal_pass=0")
print("CONCLUSION 今日正式信号0 fail-closed(isST 12-09后全缺失+引擎止12-08), "
      f"最新可用信号日{last_engine}候选{int(mask[li].sum())}爆发门{'触发' if int(mask[li].sum())>20 else '未触发'}, "
      f"影子候选{int(mask[si].sum())}只未核实, 不下单 formal_pass=0")
