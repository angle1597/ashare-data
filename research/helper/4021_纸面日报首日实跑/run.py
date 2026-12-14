#!/usr/bin/env python3
"""4021 纸面日报首日实跑 (paper only, 不下单, formal_pass=0).

按 4016 纸面跟踪日报模板 (14列固定表头) + 3079 冻结规格, 用最新可用日
数据生成首行真实记账:
- 信号层逐字对齐 3071/3079/4001 冻结引擎: 主板前缀
  600/601/603/605/000/001/002/003, 上市>=120日, 价>=3, PIT逐日isST剔除,
  近61日窗(含T日)无|单日收益|>25%, 候选=20日涨幅分位>0.6 +
  20日均成交额分位<=0.2 + 相对60日高回撤分位<=0.2 (分位仅在elig内,
  pct=(rank+0.5)/n).
- 爆发日门: 信号日候选数>20 则 T+1 全部不进槽.
- isST 缺失 fail-closed (3079): 信号日 isST 非空<3000 或最新非空日早于
  信号日 => 无正式信号, 候选仅入影子清单 (代理口径沿用最近非空值,
  标注未核实), 不进槽、不计净值, 事后不得回填.
- 入场 T+1 收盘买 (复核资格/有成交/非封涨停), 持10日收盘卖,
  封跌停/停牌顺延, 往返成本0.5%离场时一次性扣除, 8槽等权,
  字典序确定性选股. 本项首日无进槽, 上述仅为记账口径声明.
- 数据: ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
  (文件名止于20261211, 实际含2026-12-14增量, 脚本实测) 及
  gap_20261214.csv (与合并文件最新日逐只核对).
输出全部数字写入同目录 output.txt 并打印; report.md 数字复制自此.
"""
import pathlib
import numpy as np
import pandas as pd

W = pathlib.Path.home() / "workspace"
SRC = W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
GAP = W / "data-3y/gap_20261214.csv"
OUT = pathlib.Path(__file__).resolve().parent / "output.txt"
RUN_DATE = "2026-12-15"      # 记账日/纸面首个入场日 (3079冻结)
BURST_GT, SLOTS, HOLD_DAYS, COST_RT = 20, 8, 10, 0.005
HEADER = ["日期", "信号日", "候选数", "爆发日门(>20不进槽)", "进槽名单(字典序)",
          "买入价(T+1收盘)", "次日结果", "持仓", "离场",
          "扣0.5%净收益", "累计净值", "滑点实测", "isST状态", "未核实标注"]

lines = []
def p(s=""):
    print(s); lines.append(s)

df = pd.read_csv(SRC, usecols=["date", "symbol", "high", "low", "close",
                                "volume", "isST"], dtype={"symbol": str})
days = sorted(df["date"].unique()); syms = sorted(df["symbol"].unique())
T, N = len(days), len(syms)
p("4021 纸面日报首日实跑 (paper only, 不下单)")
p(f"DATA rows={len(df)} days={T} {days[0]}..{days[-1]} syms={N} src={SRC.name}")
p(f"SPEC run_date={RUN_DATE} slots={SLOTS} hold={HOLD_DAYS}d cost_rt={COST_RT} "
  f"burst_gt={BURST_GT} select=symbol_asc_deterministic template=4016_14col")

# gap 增量文件与合并文件最新日核对
gap = pd.read_csv(GAP, dtype={"symbol": str})
latest = df[df["date"] == days[-1]].set_index("symbol")
both = gap.set_index("symbol").join(latest[["close"]], rsuffix="_merged", how="inner")
close_match = int((np.abs(both["close"] - both["close_merged"]) < 1e-9).sum())
p(f"GAP_CHECK file={GAP.name} rows={len(gap)} dates={sorted(gap['date'].unique())} "
  f"merged_latest_day_rows={len(latest)} joined={len(both)} close_match={close_match}")

def pivot(col):
    return (df.pivot(index="date", columns="symbol", values=col)
              .reindex(index=days, columns=syms).to_numpy(dtype=float))

C, H, L, V, ISST = pivot("close"), pivot("high"), pivot("low"), pivot("volume"), pivot("isST")
main = np.array([s[2:5] in ("600", "601", "603", "605", "000", "001", "002", "003")
                 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)

def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy()
    out[w:] = cs[w:] - cs[:-w]; return out

bad61 = rsum(bad, 61)                       # 3071代码: 含当日共61日窗
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0)
amt20 = rsum(AMT, 20) / 20                 # csv volume为股; 统一倍数不改分位
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)                # 窗口内累计成交日 (2023-12-12起)

isST_strict_ok = np.isfinite(ISST) & (ISST < 0.5)     # 缺失即不合格 (fail-closed)
ISST_proxy = pd.DataFrame(ISST).ffill().to_numpy()    # 沿用最近非空 (未核实)
isST_proxy_ok = np.isfinite(ISST_proxy) & (ISST_proxy < 0.5)

def funnel(t, isst_ok, label):
    base = main & traded[t]
    steps = [("universe_main", main), ("traded_today", base),
             ("nhist>=120", base & (nhist[t] >= 120)),
             ("price>=3", base & (nhist[t] >= 120) & (Cf[t] >= 3)),
             ("isST_ok", base & (nhist[t] >= 120) & (Cf[t] >= 3) & isst_ok[t]),
             ("bad61==0", base & (nhist[t] >= 120) & (Cf[t] >= 3) & isst_ok[t]
              & (bad61[t] == 0))]
    elig = (main & traded[t] & (nhist[t] >= 120) & (Cf[t] >= 3) & isst_ok[t]
            & (bad61[t] == 0) & np.isfinite(r20[t]) & np.isfinite(off60[t])
            & (amt20[t] > 0))
    steps.append(("elig_final", elig))
    p(f"FUNNEL[{label}] signal_day={days[t]} " +
      " ".join(f"{k}={int(v.sum())}" for k, v in steps))
    ii = np.where(elig)[0]
    def pct(x):
        o = np.argsort(np.argsort(x[ii])); q = np.full(N, np.nan)
        q[ii] = (o + 0.5) / len(ii); return q
    Pr, Pa, Po = pct(r20[t]), pct(amt20[t]), pct(off60[t])
    cand = elig & (Pr > 0.6) & (Pa <= 0.2) & (Po <= 0.2)
    ci = np.where(cand)[0]  # syms已排序 => ci即symbol字典序
    p(f"CANDIDATES[{label}] n={len(ci)} burst={len(ci) > BURST_GT} "
      f"list={[syms[i] for i in ci]}")
    for i in ci:
        p(f"  CAND {syms[i]} close={Cf[t, i]:.3f} r20={r20[t, i]:+.4f} "
          f"r20_pct={Pr[i]:.4f} amt20={amt20[t, i]:.3e} amt20_pct={Pa[i]:.4f} "
          f"off60={off60[t, i]:+.4f} off60_pct={Po[i]:.4f} "
          f"isST_raw={ISST[t, i]} isST_proxy={ISST_proxy[t, i]}")
    return elig, ci

t = T - 1  # 最新可用日 = 信号日
isst_nonnull_t = int(np.isfinite(ISST[t]).sum())
isst_last_idx = max(i for i in range(T) if np.isfinite(ISST[i]).any())
p(f"LATEST signal_day={days[t]} run_date={RUN_DATE} "
  f"signal_is_latest_available={days[t] < RUN_DATE} "
  f"entry_day_Tplus1={RUN_DATE}(收盘价未到,未核实)")
p(f"ISST signal_day_nonnull={isst_nonnull_t}/{N} "
  f"last_nonnull_day={days[isst_last_idx]} "
  f"missing_trading_days_since={t - isst_last_idx} "
  f"missing_days={[days[i] for i in range(isst_last_idx + 1, t + 1)]}")
elig_s, cand_s = funnel(t, isST_strict_ok, "strict_fail_closed")
elig_p, cand_p = funnel(t, isST_proxy_ok, "proxy_unverified")

# 门状态判定 (3079 fail-closed 条件1/2)
formal_ok = bool(isst_nonnull_t >= 3000 and isst_last_idx == t
                 and int(traded[t].sum()) >= 3000 and len(np.where(elig_s)[0]) >= 300)
burst_proxy = len(cand_p) > BURST_GT
gate = ("爆发日不进槽" if burst_proxy else "爆发日门未触发") + \
       ("; isST缺失fail-closed不进槽" if not formal_ok else "; isST已核")
formal_entries = 0 if (not formal_ok or burst_proxy) else min(len(cand_s), SLOTS)
shadow_entries = 0 if burst_proxy else min(len(cand_p), SLOTS)
p(f"GATE burst_proxy_n={len(cand_p)} burst_gt20={int(burst_proxy)} "
  f"formal_ok={formal_ok} reason={'ok' if formal_ok else 'isST_missing_fail_closed'}")
p(f"FORMAL_SIGNAL signal_day={days[t]} formal_candidates={len(cand_s)} "
  f"formal_entries={formal_entries} shadow_proxy_candidates={len(cand_p)} "
  f"shadow_proxy_list={[syms[i] for i in cand_p]}")

# 首行真实记账 (4016 14列): 无进槽 => 净值1.0, 8/8现金, 成本三列同为1.0
nav = 1.0
row = [RUN_DATE, days[t],
       f"正式{len(cand_s)}(影子代理{len(cand_p)},未核实)",
       gate, "—", "—(无进槽;T+1收盘未到)", "待/不适用(无持仓)",
       f"空仓现金{SLOTS}/{SLOTS}槽", "—", "—(无平仓)",
       f"{nav:.6f}", "未核实(0腿)", 
       f"缺失fail-closed({isst_nonnull_t}/{N},最近非空{days[isst_last_idx]})",
       "数据最新日=信号日,记账日行情未到;isST/财报未核实;影子候选不进槽"]
assert len(row) == len(HEADER) == 14
p("HEADER=" + "|".join(HEADER))
p("ROW1=" + "|".join(row))
p(f"LEDGER date={RUN_DATE} nav={nav:.6f} nav_cost025={nav:.6f} "
  f"nav_cost050={nav:.6f} nav_cost100={nav:.6f} cash_slots={SLOTS}/{SLOTS} "
  f"holdings=0 closed_trades=0 paper_legs=0/30 status=NO_SIGNAL_isST_unverified")
p("NOTE 影子代理候选仅影子清单, 不进正式账本/不计净值, isST补齐后不得回填; "
  "财报不亏冻结引擎无字段未核实; 不下单")
p(f"SUMMARY run_date={RUN_DATE} signal_day={days[t]} formal_candidates={len(cand_s)} "
  f"proxy_candidates={len(cand_p)} burst_gt20={int(burst_proxy)} "
  f"isST_nonnull={isst_nonnull_t}/{N} formal_entries={formal_entries} "
  f"nav={nav:.6f} paper_legs=0/30 formal_pass=0")
p("formal_pass=0")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"WROTE {OUT}")
