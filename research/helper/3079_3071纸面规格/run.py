#!/usr/bin/env python3
"""3079 3071候选真样本外纸面跟踪规格干跑 (paper only, 不下单).

冻结口径见 report.md。本脚本只做干跑: 用本地 data-3y 日线算最近一个信号日
(2026-12-14) 的漏斗与候选, 并演示 fail-closed 判定:
  - 严格口径: 当日 isST 缺失 => 正式信号=无 (NO_SIGNAL), 不进正式账本;
  - 代理口径: isST 沿用最近一次非空值 (标注未核实), 仅作影子清单对照 3055。
候选公式逐字对齐 3071 run.py 信号层 (分位=(rank+0.5)/n, 仅在 elig 内排名)。
确定性选股 (冻结): 候选按 symbol 字典序升序填空槽 (槽位序号升序), 已持仓跳过。
"""
import pathlib
import numpy as np
import pandas as pd

W = pathlib.Path.home() / "workspace"
SRC = W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
PAPER_START = "2026-12-15"   # 冻结: 纸面跟踪起始日 (首个入场日)
BURST_GT = 20                # 信号日候选数 >20 => 次日全部不进槽
SLOTS, HOLD_DAYS, COST_RT = 8, 10, 0.005

df = pd.read_csv(SRC, usecols=["date", "symbol", "high", "low", "close",
                                "volume", "isST"], dtype={"symbol": str})
days = sorted(df["date"].unique())
syms = sorted(df["symbol"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} syms={len(syms)}")
print(f"SPEC paper_start={PAPER_START} slots={SLOTS} hold={HOLD_DAYS}d "
      f"cost_rt={COST_RT} burst_gt={BURST_GT} select=symbol_asc_deterministic")

def pivot(col):
    return (df.pivot(index="date", columns="symbol", values=col)
              .reindex(index=days, columns=syms).to_numpy(dtype=float))

C, H, L, V, ISST = pivot("close"), pivot("high"), pivot("low"), pivot("volume"), pivot("isST")
T, N = C.shape
main = np.array([s[2:5] in ("600", "601", "603", "605", "000", "001", "002", "003")
                 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)

def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy()
    out[w:] = cs[w:] - cs[:-w]; return out

bad61 = rsum(bad, 61)                       # 3071代码: 含当日共61日窗
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0)
amt20 = rsum(AMT, 20) / 20                 # csv volume为股, 缓存为手; 统一倍数不改分位
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)                # 窗口内累计成交日 (2023-12-12起, 见report保留项)

# isST 两种口径
isST_strict_ok = np.isfinite(ISST) & (ISST < 0.5)     # 缺失即不合格 (fail-closed)
ISST_proxy = pd.DataFrame(ISST).ffill().to_numpy()    # 沿用最近非空 (未核实)
isST_proxy_ok = np.isfinite(ISST_proxy) & (ISST_proxy < 0.5)

def funnel(t, isst_ok, label):
    base = main & traded[t]
    steps = [("universe_main", main), ("traded_today", base),
             ("nhist>=120", base & (nhist[t] >= 120)),
             ("price>=3", base & (nhist[t] >= 120) & (Cf[t] >= 3)),
             ("isST_ok", base & (nhist[t] >= 120) & (Cf[t] >= 3) & isst_ok[t]),
             ("bad61==0", base & (nhist[t] >= 120) & (Cf[t] >= 3) & isst_ok[t] & (bad61[t] == 0))]
    elig = (main & traded[t] & (nhist[t] >= 120) & (Cf[t] >= 3) & isst_ok[t]
            & (bad61[t] == 0) & np.isfinite(r20[t]) & np.isfinite(off60[t]) & (amt20[t] > 0))
    steps.append(("elig_final", elig))
    print(f"FUNNEL[{label}] signal_day={days[t]} " +
          " ".join(f"{k}={int(v.sum())}" for k, v in steps))
    ii = np.where(elig)[0]
    def pct(x):
        o = np.argsort(np.argsort(x[ii])); p = np.full(N, np.nan)
        p[ii] = (o + 0.5) / len(ii); return p
    cand = elig & (pct(r20[t]) > 0.6) & (pct(amt20[t]) <= 0.2) & (pct(off60[t]) <= 0.2)
    ci = np.where(cand)[0]  # syms已排序 => ci即symbol字典序 (冻结确定性顺序)
    print(f"CANDIDATES[{label}] n={len(ci)} burst={len(ci) > BURST_GT} "
          f"list={[syms[i] for i in ci]}")
    for i in ci:
        print(f"  CAND {syms[i]} close={Cf[t, i]:.3f} r20={r20[t, i]:+.4f} "
              f"amt20={amt20[t, i]:.3e} off60={off60[t, i]:+.4f} "
              f"isST_raw={ISST[t, i]} isST_proxy={ISST_proxy[t, i]}")
    return elig, ci

t = T - 1  # 最近信号日
print(f"LATEST signal_day={days[t]} isST_nonnull={int(np.isfinite(ISST[t]).sum())}/{N} "
      f"isST_last_nonnull_day="
      f"{days[max(i for i in range(T) if np.isfinite(ISST[i]).any())]}")
elig_s, cand_s = funnel(t, isST_strict_ok, "strict_fail_closed")
elig_p, cand_p = funnel(t, isST_proxy_ok, "proxy_unverified")

# fail-closed 判定与首日记账干跑 (空仓8槽, 净值1.0)
formal_ok = bool(np.isfinite(ISST[t]).sum() >= 3000 and len(elig_s) >= 300)
print(f"FORMAL_SIGNAL day={days[t]} ok={formal_ok} "
      f"reason={'ok' if formal_ok else 'isST_missing_fail_closed'} "
      f"entry_day_next={PAPER_START} formal_entries=0 shadow_proxy_entries="
      f"{0 if len(cand_p) > BURST_GT else min(len(cand_p), SLOTS)}")
print(f"LEDGER_INIT date={PAPER_START} nav=1.0000 cash_slots={SLOTS}/{SLOTS} "
      f"holdings=0 closed_trades=0 status=NO_SIGNAL_isST_unverified")
print("NOTE proxy候选仅影子清单, 不进正式账本; 与3055对照见report.md")
print("formal_pass=0")
