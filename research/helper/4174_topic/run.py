#!/usr/bin/env python3
"""4174 W4供给暴增与收益关系描述: 候选/日分档下中心格净均值(只描述不设门不调参, formal_pass=0)。
中心格口径同4142/4169: t日涨停(收盘涨幅>=9.8%近似)且t-1,t-2无涨停、rp60<=0.5
 (rp60=(C-min60)/(max60-min60), 60日收盘含t)、PIT非ST、C[t]>=3、主板;
 t+1开盘gap=O[t+1]/C[t]-1 in [-4%,-3%]买, t+2收盘卖, 扣0.5%往返(T+1可执行)。
候选/日定义(同4169带前候选): 入场日t+1当日, 满足涨停首板+非ST+价>=3+rp60<=0.5
 且gap有限的股票数(即进gap带之前的供给数); 每笔中心格交易按其入场日该数分档。
分档预先固定为整数5宽档(写死于下方BINS, 非按收益/分位挑档): 0-4 / 5-9 / 10-14 / 15-19 / 20+。
只描述各档净均值/n/周t, 不设门、不挑档、不调参、不扫阈值、不跑五线与奇偶分半。
数据源仅本地 ~/workspace/data-3y 日线(2023-12-12起), 故无2021-23段且2024年初有
 60日rp60预热缺口; 与4142全期n=198的偏差如实报告(同4169重构n=110), 不硬凑。
周t定义: 按入场日ISO年-周分组, 周内交易净收益等权平均得周均值序列,
 t=mean(周均值)/(sd(周均值,ddof=1)/sqrt(周数)); 周数<2时记nan。"""
import pathlib, datetime
import numpy as np
import pandas as pd
from collections import defaultdict

# 预先固定整数档(不按结果调整): [lo,hi) , 末档开区间
BINS = [(0, 5, "0-4"), (5, 10, "5-9"), (10, 15, "10-14"), (15, 20, "15-19"), (20, 10**9, "20+")]

SRC = pathlib.Path.home() / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df = pd.read_csv(SRC, usecols=["date", "code", "open", "close", "isST"], dtype={"code": str})
df["code"] = df["code"].str.zfill(6)
days = sorted(df["date"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes={df['code'].nunique()} src=data-3y csv.gz")
print("CENTER limit>=9.8% & t-1,t-2无涨停 & rp60<=0.5 & 非ST & C>=3 & gap[-4%,-3%] 买t+1开盘卖t+2收盘 cost=0.5% trial_count=1(只描述)")
print("CAND_PER_DAY 入场日带前候选数=当日首板涨停+非ST+价>=3+rp60<=0.5+gap有限的股票数(同4169); BINS预固定整数档 0-4/5-9/10-14/15-19/20+ 不设门不挑档")
print("NOTE 涨停判定为涨幅>=9.8%近似: ST股5%涨停/新股无涨跌幅未单独建模(ST在t日剔除); prev_close为上一交易日close非官方preclose, 除权日差异未核实; 2026-12-09后isST缺失")

def piv(col):
    return df.pivot(index="date", columns="code", values=col).reindex(days)
C, O, ISST = piv("close"), piv("open"), piv("isST")
codes = list(C.columns)
ret = C / C.shift(1) - 1
limit = (ret >= 0.098).fillna(False)
lo60 = C.rolling(60, min_periods=60).min(); hi60 = C.rolling(60, min_periods=60).max()
rp60 = (C - lo60) / (hi60 - lo60).replace(0, np.nan)

trades, cand_by_entry = [], {}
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
        cand_by_entry[entry] = int(ok3.sum())
    band = ok3 & (gap >= -0.04) & (gap <= -0.03)
    funnel["band"] += int(band.sum())
    for j in np.where(band)[0]:
        if not np.isfinite(Cv[ti+2, j]):
            no_exit += 1; continue
        trades.append(dict(t=days[ti], entry=entry, exit=days[ti+2], code=codes[j],
                           gap=float(gap[j]), rp60=float(rp[j]),
                           gross=float(Cv[ti+2, j] / Ov[ti+1, j] - 1)))
trades.sort(key=lambda x: (x["entry"], x["code"]))
for x in trades:
    x["net"] = x["gross"] - 0.005
    x["cand"] = cand_by_entry.get(x["entry"], 0)
print(f"FUNNEL(all t with t+2 in data) limit_first={funnel['limit_first']} nonST_price3={funnel['nonST_price3']} "
      f"rp60_le_0.5={funnel['rp60_le_0.5']} gap_finite_cand={funnel['gap_finite_cand']} band={funnel['band']} no_exit_close={no_exit}")
print(f"RECON n_all={len(trades)} entry_range={trades[0]['entry']}..{trades[-1]['entry']} "
      f"vs4142_n=198 diff={len(trades)-198} (4142含2021-23共78笔, 本数据2023-12-12起+60日预热; 同4169重构n=110)")
by_year = defaultdict(int)
for x in trades: by_year[x["entry"][:4]] += 1
print("RECON_BY_YEAR " + " ".join(f"{y}={by_year[y]}" for y in sorted(by_year)))

def bin_of(c):
    for lo, hi, lab in BINS:
        if lo <= c < hi: return lab
    return "?"
def seg_of(entry):
    if entry[:4] in ("2024", "2025"): return "2024-25"
    if "2026-01" <= entry[:7] <= "2026-06": return "2026H1"
    if entry[:7] >= "2026-07": return "2026H2"
    return "other"
def week_key(entry):
    iso = datetime.date.fromisoformat(entry).isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"
def stats(trs):
    if not trs:
        return dict(n=0, days=0, weeks=0, mean=float("nan"), median=float("nan"),
                    win=float("nan"), p10=float("nan"), p90=float("nan"),
                    wk_mean=float("nan"), wk_t=float("nan"))
    net = np.array([x["net"] for x in trs])
    byw = defaultdict(list)
    for x in trs: byw[week_key(x["entry"])].append(x["net"])
    wk = np.array([np.mean(v) for v in byw.values()])
    wk_t = float(wk.mean() / (wk.std(ddof=1) / np.sqrt(len(wk)))) if len(wk) >= 2 and wk.std(ddof=1) > 0 else float("nan")
    return dict(n=len(trs), days=len(set(x["entry"] for x in trs)), weeks=len(byw),
                mean=float(net.mean()), median=float(np.median(net)),
                win=float(np.mean(net > 0)), p10=float(np.percentile(net, 10)),
                p90=float(np.percentile(net, 90)), wk_mean=float(wk.mean()), wk_t=wk_t)
def fmt(lab, trs, extra=""):
    s = stats(trs)
    if s["n"] == 0:
        print(f"BIN {lab} n=0 {extra}"); return s
    print(f"BIN {lab} n={s['n']} entry_days={s['days']} weeks={s['weeks']} share%={s['n']/len(trades)*100:.1f} "
          f"net_mean%={s['mean']*100:+.3f} net_median%={s['median']*100:+.3f} win%={s['win']*100:.1f} "
          f"p10%={s['p10']*100:+.3f} p90%={s['p90']*100:+.3f} week_mean%={s['wk_mean']*100:+.3f} week_t={s['wk_t']:+.3f} {extra}")
    return s

# 候选/日分布: 全部入场候选日(>=2024-01-01) 与 有中心格交易日
all_cand = np.array(sorted(cand_by_entry.values()), dtype=float)
trade_days = sorted(set(x["entry"] for x in trades))
td_cand = np.array([cand_by_entry[d] for d in trade_days], dtype=float)
for name, v in [("ALL_ENTRY_DAYS", all_cand), ("TRADE_DAYS", td_cand)]:
    print(f"CANDDIST {name} days={len(v)} mean={v.mean():.2f} median={np.median(v):.1f} "
          f"p25={np.percentile(v,25):.1f} p75={np.percentile(v,75):.1f} p90={np.percentile(v,90):.1f} max={v.max():.0f} "
          f"zero_days={int((v==0).sum())}")
# 各档在全部交易日中的天数占比(供给背景, 非交易)
for lo, hi, lab in BINS:
    nd = int(((all_cand >= lo) & (all_cand < hi)).sum())
    print(f"CANDDAYS bin={lab} all_entry_days={nd} share%={nd/len(all_cand)*100:.1f}")

fmt("ALL", trades, extra=f"cand_median_on_trade_days={np.median(td_cand):.1f}")
for lo, hi, lab in BINS:
    trs = [x for x in trades if bin_of(x["cand"]) == lab]
    extra = ""
    if trs:
        extra = (f"cand_range={min(x['cand'] for x in trs)}..{max(x['cand'] for x in trs)} "
                 f"entry_range={min(x['entry'] for x in trs)}..{max(x['entry'] for x in trs)}")
    fmt(lab, trs, extra=extra)

# 时间混杂描述: 档 x 时段 n/净均值(只描述, 格子小勿读作门)
print("CROSSTAB bin x seg: n / net_mean% (只描述时间混杂)")
for lo, hi, lab in BINS:
    cells = []
    for seg in ["2024-25", "2026H1", "2026H2"]:
        trs = [x for x in trades if bin_of(x["cand"]) == lab and seg_of(x["entry"]) == seg]
        cells.append(f"{seg}:n={len(trs)},mean%={np.mean([x['net'] for x in trs])*100:+.3f}" if trs else f"{seg}:n=0")
    print(f"CROSS bin={lab} " + " ".join(cells))
for seg in ["2024-25", "2026H1", "2026H2"]:
    trs = [x for x in trades if seg_of(x["entry"]) == seg]
    seg_cand = [v for e, v in cand_by_entry.items() if seg_of(e) == seg]
    s = stats(trs)
    seg_all_days=[d for d in days if seg_of(d)==seg]
    print(f"SEG {seg} n={s['n']} net_mean%={s['mean']*100:+.3f} week_t={s['wk_t']:+.3f} weeks={s['weeks']} "
          f"cand_per_day={sum(seg_cand)/len(seg_all_days):.2f} cand_median_day={np.median(seg_cand):.1f} seg_trading_days={len(seg_all_days)} cand_entry_days={len(seg_cand)}")

top_cand=sorted(cand_by_entry.items(), key=lambda kv:-kv[1])[:5]
print("TOP_CAND_DAYS "+" ".join(f"{d}={v}(trades={sum(1 for x in trades if x['entry']==d)})" for d,v in top_cand))
# 单调性只作描述计数(相邻档均值升降), 不做检验不设门
means = []
for lo, hi, lab in BINS:
    trs = [x for x in trades if bin_of(x["cand"]) == lab]
    means.append(np.mean([x["net"] for x in trs]) if trs else np.nan)
print("BIN_MEANS_ORDER " + " ".join(f"{lab}={m*100:+.3f}%" for (_, _, lab), m in zip(BINS, means)))
print("REF4169 候选/日 2024-25=4.71 2026H1=8.28 2026H2=20.80; REF4142 中心格n=198 mean%+0.916 week_t=+1.467 2026H2 mean%-1.248(引报告, 非本重构)")
print("NOTE 只描述: 未设门/未挑档/未调参/未扫阈值/未跑五线与奇偶分半, 不报过线; 档与时段高度相关, 档间差不可读作供给的因果效应(未核实)")
print("formal_pass=0")
