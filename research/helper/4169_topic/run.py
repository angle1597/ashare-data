#!/usr/bin/env python3
"""4169 W4 2026H2衰减归因（只描述不调参, formal_pass=0）。
中心格口径同4142: t日涨停(收盘涨幅>=9.8%近似)且t-1,t-2无涨停、rp60<=0.5
 (rp60=(C-min60)/(max60-min60), 60日收盘含t)、PIT非ST、C[t]>=3、主板;
 t+1开盘gap=O[t+1]/C[t]-1 in [-4%,-3%]买, t+2收盘卖, 扣0.5%往返。
数据源仅本地 ~/workspace/data-3y 日线(2023-12-12起), 故无2021-23段且2024年初
 有60日rp60预热缺口; 与4142全期n=198的偏差如实报告, 不硬凑。
分段按入场日t+1: 2024-25 / 2026H1 / 2026H2。只做构成描述, 不扫阈值不选优。"""
import pathlib, math
import numpy as np
import pandas as pd
from collections import defaultdict

SRC = pathlib.Path.home() / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df = pd.read_csv(SRC, usecols=["date","code","open","close","amount","isST","turnover"],
                 dtype={"code": str})
df["code"] = df["code"].str.zfill(6)
days = sorted(df["date"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes={df['code'].nunique()} src=data-3y csv.gz")
print("CENTER limit>=9.8% & t-1,t-2无涨停 & rp60<=0.5 & 非ST & C>=3 & gap[-4%,-3%] 买t+1开盘卖t+2收盘 cost=0.5% trial_count=1(只描述)")
print("NOTE 涨停判定为涨幅>=9.8%近似: ST股5%涨停/新股无涨跌幅未单独建模(ST在t日剔除); prev_close为上一交易日close非官方preclose, 除权日差异未核实; turnover单位未核实(量级似%); 2026-12-09后amount/isST/turnover缺失")

def piv(col):
    return df.pivot(index="date", columns="code", values=col).reindex(days)
C, O, AMT, TURN, ISST = piv("close"), piv("open"), piv("amount"), piv("turnover"), piv("isST")
codes = list(C.columns)
ret = C / C.shift(1) - 1
limit = (ret >= 0.098).fillna(False)
lo60 = C.rolling(60, min_periods=60).min(); hi60 = C.rolling(60, min_periods=60).max()
rp60 = (C - lo60) / (hi60 - lo60).replace(0, np.nan)
amt_prior20_med = AMT.shift(1).rolling(20, min_periods=10).median()

# 漏斗(信号日t, 入场t+1>=2024-01-01才计入分段; 预热期单独报)
trades, cand_by_entry = [], defaultdict(int)
funnel = defaultdict(int); no_exit = 0
Cv, Ov = C.values, O.values
for ti in range(2, len(days) - 2):
    entry = days[ti + 1]
    lim = limit.iloc[ti].values & ~limit.iloc[ti-1].values & ~limit.iloc[ti-2].values
    funnel["limit_first"] += int(lim.sum())
    ok = lim & (ISST.iloc[ti].values == 0) & (Cv[ti] >= 3)
    funnel["nonST_price3"] += int(ok.sum())
    rp = rp60.iloc[ti].values
    ok2 = ok & np.isfinite(rp) & (rp <= 0.5)
    funnel["rp60_le_0.5"] += int(ok2.sum())
    gap = Ov[ti+1] / Cv[ti] - 1
    ok3 = ok2 & np.isfinite(gap)
    funnel["gap_finite_cand"] += int(ok3.sum())
    if entry >= "2024-01-01":
        cand_by_entry[entry] += int(ok3.sum())
    band = ok3 & (gap >= -0.04) & (gap <= -0.03)
    funnel["band"] += int(band.sum())
    for j in np.where(band)[0]:
        if not np.isfinite(Cv[ti+2, j]):
            no_exit += 1; continue
        trades.append(dict(
            t=days[ti], entry=entry, exit=days[ti+2], code=codes[j],
            gap=float(gap[j]), rp60=float(rp[j]), sig_close=float(Cv[ti, j]),
            sig_ret=float(ret.iloc[ti, j]),
            sig_amt=float(AMT.iloc[ti, j]), entry_amt=float(AMT.iloc[ti+1, j]),
            sig_turn=float(TURN.iloc[ti, j]), entry_turn=float(TURN.iloc[ti+1, j]),
            amt_ratio20=float(AMT.iloc[ti, j] / amt_prior20_med.iloc[ti, j])
                if np.isfinite(amt_prior20_med.iloc[ti, j]) and amt_prior20_med.iloc[ti, j] > 0 else np.nan,
            entry_day_ret=float(Cv[ti+1, j] / Ov[ti+1, j] - 1),
            overnight_ret=float(Cv[ti+2, j] / Cv[ti+1, j] - 1) if np.isfinite(Cv[ti+1, j]) else np.nan,
            gross=float(Cv[ti+2, j] / Ov[ti+1, j] - 1)))
trades.sort(key=lambda x: (x["entry"], x["code"]))
print(f"FUNNEL(all t with t+2 in data) limit_first={funnel['limit_first']} nonST_price3={funnel['nonST_price3']} "
      f"rp60_le_0.5={funnel['rp60_le_0.5']} gap_finite_cand={funnel['gap_finite_cand']} band={funnel['band']} no_exit_close={no_exit}")
print(f"RECON n_all={len(trades)} entry_range={trades[0]['entry']}..{trades[-1]['entry']} "
      f"vs4142_n=198 diff={len(trades)-198} (4142含2021-23共78笔, 本数据2023-12-12起+60日预热, 预期少约该段)")
by_year = defaultdict(int)
for x in trades: by_year[x["entry"][:4]] += 1
print("RECON_BY_YEAR " + " ".join(f"{y}={by_year[y]}" for y in sorted(by_year)))

def seg_of(entry):
    if entry[:4] in ("2024", "2025"): return "2024-25"
    if "2026-01" <= entry[:7] <= "2026-06": return "2026H1"
    if entry[:7] >= "2026-07": return "2026H2"
    return "other"
SEGS = ["2024-25", "2026H1", "2026H2"]
# 全市场日成交额(该段全部交易日; amount大面积缺失日记NaN)
mkt_amt = AMT.sum(axis=1, skipna=True); mkt_present = AMT.notna().sum(axis=1)
mkt_amt[mkt_present < 3000] = np.nan  # 2026-12-09后amount整段缺失日剔除
day_idx = {d: i for i, d in enumerate(days)}

def basket_term(trs):
    by = defaultdict(list)
    for x in trs: by[x["entry"]].append(x["gross"] - 0.005)
    eq = peak = 1.0; dd = 0.0; last = -1; nb = 0
    for e in sorted(by):
        ei = day_idx[e]
        if ei <= last: continue
        eq *= 1 + float(np.mean(by[e])); last = ei + 1; nb += 1
        peak = max(peak, eq); dd = min(dd, eq / peak - 1)
    return eq, dd, nb

def q(vals, p):
    v = np.array([x for x in vals if np.isfinite(x)], dtype=float)
    return float(np.percentile(v, p)) if len(v) else float("nan")
def med(vals): return q(vals, 50)
def mean(vals):
    v = np.array([x for x in vals if np.isfinite(x)], dtype=float)
    return float(v.mean()) if len(v) else float("nan")
def nmiss(vals): return int(sum(1 for x in vals if not np.isfinite(x)))

for seg in SEGS + ["ALL2024plus"]:
    trs = trades if seg == "ALL2024plus" else [x for x in trades if seg_of(x["entry"]) == seg]
    if not trs:
        print(f"SEG {seg} n=0"); continue
    net = [x["gross"] - 0.005 for x in trs]
    term, dd, nb = basket_term(trs)
    cand = sum(v for e, v in cand_by_entry.items() if seg == "ALL2024plus" or seg_of(e) == seg)
    seg_days = [d for d in days if (seg == "ALL2024plus" and d >= "2024-01-01") or seg_of(d) == seg]
    sh = sum(1 for x in trs if x["code"].startswith("6")); sz = len(trs) - sh
    pref = defaultdict(int)
    for x in trs: pref[x["code"][:3]] += 1
    pref_s = " ".join(f"{p}={pref[p]}({pref[p]/len(trs)*100:.1f}%)" for p in sorted(pref))
    print(f"SEG {seg} n={len(trs)} entry_days={len(set(x['entry'] for x in trs))} codes={len(set(x['code'] for x in trs))} "
          f"cand_pre_gap={cand} band_hit%={len(trs)/cand*100:.2f} cand_per_day={cand/len(seg_days):.2f} trades_per_day={len(trs)/len(seg_days):.3f} seg_trading_days={len(seg_days)}")
    print(f"SEG {seg} net_mean%={mean(net)*100:+.3f} net_median%={med(net)*100:+.3f} win%={np.mean([x>0 for x in net])*100:.1f} "
          f"p10%={q(net,10)*100:+.3f} p90%={q(net,90)*100:+.3f} reset_term={term:.4f} dd={dd:.4f} baskets={nb}")
    print(f"SEG {seg} decomp entry_day_close_vs_open_mean%={mean([x['entry_day_ret'] for x in trs])*100:+.3f} "
          f"overnight_exit_mean%={mean([x['overnight_ret'] for x in trs])*100:+.3f} (毛, 未扣成本; 两段复利近似总毛收益)")
    print(f"SEG {seg} sig_amt_median_yi={med([x['sig_amt'] for x in trs])/1e8:.3f} sig_amt_p25_yi={q([x['sig_amt'] for x in trs],25)/1e8:.3f} "
          f"sig_amt_p75_yi={q([x['sig_amt'] for x in trs],75)/1e8:.3f} sig_amt_missing={nmiss([x['sig_amt'] for x in trs])} "
          f"entry_amt_median_yi={med([x['entry_amt'] for x in trs])/1e8:.3f} entry_amt_missing={nmiss([x['entry_amt'] for x in trs])} "
          f"amt_ratio20_median={med([x['amt_ratio20'] for x in trs]):.3f}")
    print(f"SEG {seg} sig_turn_median={med([x['sig_turn'] for x in trs]):.3f} sig_turn_p25={q([x['sig_turn'] for x in trs],25):.3f} "
          f"sig_turn_p75={q([x['sig_turn'] for x in trs],75):.3f} sig_turn_missing={nmiss([x['sig_turn'] for x in trs])} "
          f"entry_turn_median={med([x['entry_turn'] for x in trs]):.3f} entry_turn_missing={nmiss([x['entry_turn'] for x in trs])} (turnover单位未核实)")
    print(f"SEG {seg} gap_mean%={mean([x['gap'] for x in trs])*100:+.3f} gap_median%={med([x['gap'] for x in trs])*100:+.3f} "
          f"gap_p25%={q([x['gap'] for x in trs],25)*100:+.3f} gap_p75%={q([x['gap'] for x in trs],75)*100:+.3f} "
          f"gap_lt_-3.5%_share={np.mean([x['gap'] < -0.035 for x in trs])*100:.1f}% (带内描述, 非阈值扫描)")
    print(f"SEG {seg} rp60_median={med([x['rp60'] for x in trs]):.3f} sig_close_median={med([x['sig_close'] for x in trs]):.2f} "
          f"sig_ret_median%={med([x['sig_ret'] for x in trs])*100:+.3f}")
    print(f"SEG {seg} board sh60={sh}({sh/len(trs)*100:.1f}%) sz00={sz}({sz/len(trs)*100:.1f}%) prefix {pref_s} (无行业映射, 行业构成未核实)")
    mvals = [mkt_amt[d] for d in seg_days]
    print(f"SEG {seg} mkt_daily_amt_median_yi={med(mvals)/1e8:.1f} mkt_amt_missing_days={nmiss(mvals)}/{len(seg_days)}")

# 2026H2逐月笔数/净均值(描述集中度)
for m in sorted(set(x["entry"][:7] for x in trades if x["entry"] >= "2026-07")):
    trs = [x for x in trades if x["entry"][:7] == m]
    print(f"MONTH {m} n={len(trs)} net_mean%={mean([x['gross']-0.005 for x in trs])*100:+.3f} "
          f"sig_amt_median_yi={med([x['sig_amt'] for x in trs])/1e8:.3f} sig_turn_median={med([x['sig_turn'] for x in trs]):.3f}")
print("REF4142(cache至2026-12-08,引4142报告) 全期n=198 mean%+0.916; 2024-25 n=43 mean%+1.525; 2026H1 n=24 mean%+1.344; 2026H2 n=53 mean%-1.248 term=0.6998")
print("NOTE 只描述归因: 未调参/未扫阈值/未跑五线与奇偶分半, 不报过线")
print("formal_pass=0")
