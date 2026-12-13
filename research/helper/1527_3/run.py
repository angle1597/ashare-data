#!/usr/bin/env python3
"""1527 纸面跟踪信号近20交易日命中率与随机基线对照（代理版）。

真实纸面: daily-pick 正式跟踪 2026-12-14 起(未开始); 本地仅有
2026-12-11 强制票1只(未离场)与冷门候选(卖出日2026-12-23未到期),
已完成样本=0, 真实命中率未核实。本脚本只做可复跑代理, 非纸面:
- W4代理: t日涨停(close/prev_close-1>=9.8%), 前2日无涨停,
  rp60=(close-min60)/(max60-min60)<=0.5; t+1开盘低开3-4%
  (open/prev_close in [0.96,0.97))买入, t+2收盘卖(T+1可执行)。
- 冷门代理(非原冷门策略, 仅透明简化): 60日涨幅<=-15%, 当日收阳,
  close>=3, 点时isST=0(缺失日用最近已知值并计数); t+1开盘买,
  持有10个交易日(t+11收盘)卖。信号窗=最后20个交易日,
  离场超出数据末端者记pending不计入命中率。
- 命中: 净收益>0 (扣0.5%往返成本; 另报0%/1%)。
- 随机基线: 同入场日、同笔数, 从当日可买池(价>=3,非ST,
  开盘未封涨停 open<prev_close*1.098)随机抽股, 同持有期,
  seed=42, 1000次重复, 报命中率均值/p10/p90与代理命中率分位。
"""
import numpy as np
import pandas as pd

DATA = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
SEED, REPS, COST = 42, 1000, 0.005

df = pd.read_csv(DATA, usecols=["date", "symbol", "open", "close", "prev_close", "isST"],
                 parse_dates=["date"])
df = df.sort_values(["symbol", "date"]).reset_index(drop=True)
dates = np.sort(df["date"].unique())
last20 = dates[-20:]
print(f"data_rows={len(df)} trading_days={len(dates)} range={str(dates[0])[:10]}..{str(dates[-1])[:10]}")
print(f"signal_window_last20={str(last20[0])[:10]}..{str(last20[-1])[:10]}")

g = df.groupby("symbol", sort=False)
df["ret"] = df["close"] / df["prev_close"] - 1
df["lu"] = (df["ret"] >= 0.098).astype(float)
df["lu_prev1"] = g["lu"].shift(1)
df["lu_prev2"] = g["lu"].shift(2)
cmin = g["close"].transform(lambda s: s.rolling(60, min_periods=60).min())
cmax = g["close"].transform(lambda s: s.rolling(60, min_periods=60).max())
df["rp60"] = (df["close"] - cmin) / (cmax - cmin)
df["ret60"] = df["close"] / g["close"].shift(60) - 1
df["isST_ff"] = g["isST"].ffill()
# entry/exit prices via per-symbol shifts (rows are that stock's trading days)
df["next_open"] = g["open"].shift(-1)
df["next_date"] = g["date"].shift(-1)
df["open_next2_close"] = g["close"].shift(-2)   # W4 sell: entry day +1 close
df["sell10_close"] = g["close"].shift(-11)      # cold sell: entry +10 trading days
df["entry_open_chg"] = df["next_open"] / df["close"] - 1

win = df[df["date"].isin(last20)].copy()
print(f"funnel window_rows={len(win)}")

# ---- W4 proxy ----
w4_sig = win[(win["lu"] == 1) & (win["lu_prev1"] == 0) & (win["lu_prev2"] == 0)
             & (win["rp60"] <= 0.5)]
w4_band = w4_sig[(w4_sig["entry_open_chg"] >= -0.04) & (w4_sig["entry_open_chg"] < -0.03)]
w4_done = w4_band[w4_band["open_next2_close"].notna() & w4_band["next_open"].notna()].copy()
w4_done["gross"] = w4_done["open_next2_close"] / w4_done["next_open"] - 1
print(f"W4 funnel limitup_in_window={int((win['lu']==1).sum())} signals={len(w4_sig)} "
      f"in_band_3_4pct={len(w4_band)} completed={len(w4_done)} "
      f"pending={len(w4_band)-len(w4_done)}")

# ---- Cold proxy ----
cold_sig = win[(win["ret60"] <= -0.15) & (win["close"] > win["open"])
               & (win["close"] >= 3) & (win["isST_ff"] == 0)]
cold_done = cold_sig[cold_sig["sell10_close"].notna() & cold_sig["next_open"].notna()].copy()
cold_done["gross"] = cold_done["sell10_close"] / cold_done["next_open"] - 1
print(f"COLD funnel signals={len(cold_sig)} completed_hold10={len(cold_done)} "
      f"pending={len(cold_sig)-len(cold_done)} isST_missing_rows_in_window={int(win['isST'].isna().sum())}")

def summarize(name, done):
    if len(done) == 0:
        print(f"{name} n=0 hit_rate=NA")
        return None
    out = {}
    for c in (0.0, 0.005, 0.01):
        out[c] = float(((done["gross"] - c) > 0).mean())
    print(f"{name} n={len(done)} hit@0%={out[0.0]:.4f} hit@0.5%={out[0.005]:.4f} "
          f"hit@1%={out[0.01]:.4f} mean_gross={done['gross'].mean():.4f} "
          f"median_gross={done['gross'].median():.4f} "
          f"mean_net0.5={done['gross'].mean()-0.005:.4f}")
    return out[0.005]

w4_hit = summarize("W4", w4_done)
cold_hit = summarize("COLD", cold_done)
for _, r in w4_done.iterrows():
    print(f"  W4trade {str(r['date'])[:10]} {r['symbol']} entry_open={r['next_open']:.2f} "
          f"sell_close={r['open_next2_close']:.2f} gross={r['gross']:.4f}")
print(f"  COLD completed signal_dates={sorted(str(d)[:10] for d in cold_done['date'].unique())}")

# ---- Random baseline: same entry dates & counts, same holding ----
# Build per-entry-date eligible pool returns.
df["fwd_w4"] = g["close"].shift(-1) / df["open"] - 1        # buy open t, sell close t+1
df["fwd_cold"] = g["close"].shift(9) / df["open"] - 1 if False else None
# cold: buy open of entry day e, sell close e+10 -> on entry-day row: close shift(-10)/open
df["fwd_cold"] = df.groupby("symbol", sort=False)["close"].shift(-10) / df["open"] - 1
pool = df[(df["close"] >= 3) & (df["isST_ff"] == 0)
          & (df["open"] < df["prev_close"] * 1.098) & df["open"].notna()]

def baseline(done, fwd_col, label):
    if len(done) == 0:
        print(f"{label}_baseline n=0 NA"); return
    by_date = {d: sub[fwd_col].dropna().values
               for d, sub in pool.groupby("date")}
    rng = np.random.default_rng(SEED)
    hits, means = [], []
    entry_dates = list(done["next_date"])
    for _ in range(REPS):
        rets = []
        for d in entry_dates:
            arr = by_date.get(d)
            if arr is not None and len(arr):
                rets.append(arr[rng.integers(len(arr))])
        rets = np.array(rets)
        hits.append(float(((rets - COST) > 0).mean()))
        means.append(float(rets.mean() - COST))
    hits, means = np.array(hits), np.array(means)
    actual = float(((done["gross"] - COST) > 0).mean())
    pct = float((hits < actual).mean())
    print(f"{label}_baseline reps={REPS} seed={SEED} hit_mean={hits.mean():.4f} "
          f"hit_p10={np.percentile(hits,10):.4f} hit_p90={np.percentile(hits,90):.4f} "
          f"net_mean_of_means={means.mean():.4f} actual_hit={actual:.4f} "
          f"actual_percentile_vs_random={pct:.4f} pool_entry_days={len(entry_dates)}")

baseline(w4_done, "fwd_w4", "W4")
baseline(cold_done, "fwd_cold", "COLD")
print("paper_real completed=0 hit_rate=unverified (daily-pick starts 2026-12-14; "
      "2026-12-11 forced pick + cold candidates not yet exited)")
print("parameter_sets_tried=1 (fixed proxy definitions, no tuning)")
