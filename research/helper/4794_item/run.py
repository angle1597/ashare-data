#!/usr/bin/env python3
"""4794 全市场主板随机选股 Monte Carlo 对照. 固定种子, 可复跑.
冻结定义:
- 信号日 D: 随机抽一个可入场交易日 (D+10 交易日存在); 当日 isST=0 (缺失 fail-closed 剔除), close>=3.
- 入场: D+1 open 买; 要求 open>0, volume>0, 且非封涨停近似: open < prev_close(D+1)*1.095
  (主板10%涨停, 9.5%近似封板线; 明示近似, 无盘口/封单数据).
- 离场: 持有10个交易日 (入场日计第1日) => D+10 close 卖; 要求该日 close>0 存在.
- 等权终值 = 1 + mean(个股 exit/entry-1) - 成本; 成本为往返总成本 0.5% (另报0.25/1%中位).
- N=5/10 各1000次, 每次随机抽日 + 无放回随机抽N只. 种子4794.
- 同日等权对照: 每次试验同日全部候选等权终值 (0.5%成本).
不扫参. formal_pass=0 (对照基准, 非策略).
"""
import hashlib, numpy as np, pandas as pd

DATA = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
SEED, TRIALS = 4794, 1000

h = hashlib.sha256()
with open(DATA, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
print(f"data={DATA}")
print(f"sha256={h.hexdigest()}")

df = pd.read_csv(DATA, usecols=["date", "code", "open", "close", "prev_close", "isST", "volume"],
                 dtype={"code": str})
dates = sorted(df["date"].unique())
didx = {d: i for i, d in enumerate(dates)}
df["di"] = df["date"].map(didx)
print(f"funnel_total_rows={len(df)} dates={len(dates)} {dates[0]}..{dates[-1]} codes={df['code'].nunique()}")

# entry frame: row at D+1 keyed by (code, D index)
ent = df[["code", "di", "open", "prev_close", "volume"]].copy()
ent["di"] = ent["di"] - 1
ent = ent.rename(columns={"open": "entry_open", "prev_close": "entry_prev", "volume": "entry_vol"})
# exit frame: row at D+10
exi = df[["code", "di", "close"]].copy()
exi["di"] = exi["di"] - 10
exi = exi.rename(columns={"close": "exit_close"})

m = df.merge(ent, on=["code", "di"], how="left").merge(exi, on=["code", "di"], how="left")
n0 = len(m)
print(f"funnel_signal_rows={n0}")
# fail-closed isST missing
miss = m["isST"].isna()
print(f"funnel_excl_isST_missing={int(miss.sum())} dates={sorted(m.loc[miss,'date'].unique())}")
m = m[~miss]
st = m["isST"] != 0
print(f"funnel_excl_isST_nonzero={int(st.sum())}")
m = m[~st]
low = ~(m["close"] >= 3)
print(f"funnel_excl_close_lt3_or_nan={int(low.sum())}")
m = m[~low]
noent = ~(m["entry_open"] > 0) | ~(m["entry_vol"] > 0) | ~(m["entry_prev"] > 0)
print(f"funnel_excl_no_entry_open_vol={int(noent.sum())}")
m = m[~noent]
sealed = m["entry_open"] >= m["entry_prev"] * 1.095
print(f"funnel_excl_sealed_approx_open_ge_prevx1.095={int(sealed.sum())}")
m = m[~sealed]
noexit = ~(m["exit_close"] > 0)
print(f"funnel_excl_no_exit_close_Dplus10={int(noexit.sum())}")
m = m[~noexit].copy()
m["gross"] = m["exit_close"] / m["entry_open"] - 1.0
print(f"funnel_eligible_pairs={len(m)}")
by_day = {int(di): g["gross"].to_numpy() for di, g in m.groupby("di") if len(g) >= 10}
day_ids = np.array(sorted(by_day))
print(f"eligible_signal_days={len(day_ids)} {dates[day_ids[0]]}..{dates[day_ids[-1]]} "
      f"cand_per_day_min={min(len(v) for v in by_day.values())} "
      f"med={int(np.median([len(v) for v in by_day.values()]))} "
      f"max={max(len(v) for v in by_day.values())}")
# pooled single-stock gross (context)
g = m["gross"].to_numpy()
print(f"pooled_single_gross_mean={g.mean():.6f} p5={np.percentile(g,5):.6f} "
      f"p50={np.percentile(g,50):.6f} p95={np.percentile(g,95):.6f} hit50={np.mean(g>=0.5):.6f}")

rng = np.random.default_rng(SEED)
for N in (5, 10):
    terms = {c: np.empty(TRIALS) for c in (0.0025, 0.005, 0.01)}
    ctrl = np.empty(TRIALS)  # same-day all-candidate equal weight, 0.5%
    for t in range(TRIALS):
        di = int(day_ids[rng.integers(len(day_ids))])
        pool = by_day[di]
        pick = rng.choice(len(pool), size=N, replace=False)
        mean_gross = pool[pick].mean()
        for c in terms:
            terms[c][t] = 1.0 + mean_gross - c
        ctrl[t] = 1.0 + pool.mean() - 0.005
    v = terms[0.005]
    print(f"N={N} trials={TRIALS} cost=0.5% p5={np.percentile(v,5):.6f} p10={np.percentile(v,10):.6f} "
          f"p50={np.percentile(v,50):.6f} p90={np.percentile(v,90):.6f} p95={np.percentile(v,95):.6f} "
          f"mean={v.mean():.6f} sd={v.std(ddof=1):.6f} hit_terminal_ge1.5={np.mean(v>=1.5):.6f} "
          f"hit_gt1={np.mean(v>1):.6f}")
    print(f"N={N} median_cost0.25%={np.percentile(terms[0.0025],50):.6f} "
          f"median_cost0.5%={np.percentile(terms[0.005],50):.6f} "
          f"median_cost1%={np.percentile(terms[0.01],50):.6f}")
    print(f"N={N} sameday_equalweight_ctrl_mean={ctrl.mean():.6f} ctrl_p50={np.percentile(ctrl,50):.6f} "
          f"ctrl_p5={np.percentile(ctrl,5):.6f} ctrl_p95={np.percentile(ctrl,95):.6f} "
          f"diff_mean_random_minus_ctrl={v.mean()-ctrl.mean():.6f}")
print("formal_pass=0")
