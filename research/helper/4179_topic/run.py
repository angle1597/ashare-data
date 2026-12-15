#!/usr/bin/env python3
"""4179 W4中心格收益段分解: 隔夜段与日内段按2024/2025/2026H1/2026H2描述
(扣0.5%、周t, 只描述不调参, formal_pass=0)。
中心格口径同4142/4169/4174: t日涨停(收盘涨幅>=9.8%近似)且t-1,t-2无涨停、
 rp60<=0.5 (rp60=(C-min60)/(max60-min60), 60日收盘含t)、PIT非ST(isST[t]==0)、
 C[t]>=3、主板; t+1开盘gap=O[t+1]/C[t]-1 in [-4%,-3%]买, t+2收盘卖
 (T+1可执行), 扣0.5%往返成本。
段分解(按既有收益定义拆, 不自创): 日内段(入场日)=C[t+1]/O[t+1]-1;
 隔夜后段=C[t+2]/C[t+1]-1 (含隔夜跳空+ t+2日内, 日线无法再拆纯隔夜);
 逐笔乘法对账 (1+日内)(1+隔夜后)-1 = 毛收益 C[t+2]/O[t+1]-1; 净=毛-0.5%。
 成本只扣在总净收益上, 不任意分摊到两段; 两段报毛均值/周t, 总收益报净。
 另报对数段均值 ln(1+r): 逐笔可加, 两段对数均值之和=毛对数均值, 便于看贡献。
时段按入场日t+1划分: 2024 / 2025 / 2026H1(01-06月) / 2026H2(07月起), 预固定。
只描述, 不调参/不扫阈值/不设门/不跑五线与奇偶分半, 试验计数=1。
数据源仅本地 ~/workspace/data-3y 日线(2023-12-12起), 故无2021-23段且2024年初有
 60日rp60预热缺口; 与4142全期n=198的偏差如实报告(同4169/4174重构n=110), 不硬凑。
周t定义: 按入场日ISO年-周分组, 周内等权平均得周均值序列,
 t=mean(周均值)/(sd(周均值,ddof=1)/sqrt(周数)); 周数<2时记nan。"""
import pathlib, datetime
import numpy as np
import pandas as pd
from collections import defaultdict

SEGS = ["2024", "2025", "2026H1", "2026H2"]

SRC = pathlib.Path.home() / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df = pd.read_csv(SRC, usecols=["date", "code", "open", "close", "isST"], dtype={"code": str})
df["code"] = df["code"].str.zfill(6)
days = sorted(df["date"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes={df['code'].nunique()} src=data-3y csv.gz")
print("CENTER limit>=9.8% & t-1,t-2无涨停 & rp60<=0.5 & 非ST & C>=3 & gap[-4%,-3%] 买t+1开盘卖t+2收盘 cost=0.5% trial_count=1(只描述)")
print("DECOMP 日内段=C[t+1]/O[t+1]-1 隔夜后段=C[t+2]/C[t+1]-1(含隔夜+t+2日内) (1+日内)(1+隔夜后)-1=毛 净=毛-0.5% 成本不分摊到段")
print("NOTE 涨停判定为涨幅>=9.8%近似: ST股5%涨停/新股无涨跌幅未单独建模(ST在t日剔除); prev_close为上一交易日close非官方preclose, 除权日差异未核实; 2026-12-09后isST缺失")

def piv(col):
    return df.pivot(index="date", columns="code", values=col).reindex(days)
C, O, ISST = piv("close"), piv("open"), piv("isST")
codes = list(C.columns)
ret = C / C.shift(1) - 1
limit = (ret >= 0.098).fillna(False)
lo60 = C.rolling(60, min_periods=60).min(); hi60 = C.rolling(60, min_periods=60).max()
rp60 = (C - lo60) / (hi60 - lo60).replace(0, np.nan)

trades = []
funnel = defaultdict(int); no_exit = 0; no_entry_close = 0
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
    band = ok3 & (gap >= -0.04) & (gap <= -0.03)
    funnel["band"] += int(band.sum())
    for j in np.where(band)[0]:
        if not np.isfinite(Cv[ti+2, j]):
            no_exit += 1; continue
        if not np.isfinite(Cv[ti+1, j]):
            no_entry_close += 1; continue
        intra = float(Cv[ti+1, j] / Ov[ti+1, j] - 1)      # 日内段 入场日开->收
        over = float(Cv[ti+2, j] / Cv[ti+1, j] - 1)       # 隔夜后段 入场日收->次日收
        gross = float(Cv[ti+2, j] / Ov[ti+1, j] - 1)
        trades.append(dict(t=days[ti], entry=entry, exit=days[ti+2], code=codes[j],
                           gap=float(gap[j]), rp60=float(rp[j]),
                           intra=intra, over=over, gross=gross, net=gross - 0.005))
trades.sort(key=lambda x: (x["entry"], x["code"]))
print(f"FUNNEL(all t with t+2 in data) limit_first={funnel['limit_first']} nonST_price3={funnel['nonST_price3']} "
      f"rp60_le_0.5={funnel['rp60_le_0.5']} gap_finite_cand={funnel['gap_finite_cand']} band={funnel['band']} "
      f"no_exit_close={no_exit} no_entry_close={no_entry_close}")
print(f"RECON n_all={len(trades)} entry_range={trades[0]['entry']}..{trades[-1]['entry']} "
      f"vs4142_n=198 diff={len(trades)-198} (4142含2021-23共78笔, 本数据2023-12-12起+60日预热; 同4169/4174重构n=110)")
# 乘法对账: 逐笔最大绝对误差
err = max(abs((1 + x["intra"]) * (1 + x["over"]) - 1 - x["gross"]) for x in trades)
err_log = max(abs(np.log1p(x["intra"]) + np.log1p(x["over"]) - np.log1p(x["gross"])) for x in trades)
print(f"RECONCILE max_abs_err_mult={err:.3e} max_abs_err_log={err_log:.3e} (逐笔恒等, 非近似)")

def seg_of(entry):
    y, m = entry[:4], entry[5:7]
    if y == "2024": return "2024"
    if y == "2025": return "2025"
    if y == "2026" and m <= "06": return "2026H1"
    if y == "2026": return "2026H2"
    return "other"
def week_key(entry):
    iso = datetime.date.fromisoformat(entry).isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"
def wk_stats(trs, key):
    byw = defaultdict(list)
    for x in trs: byw[week_key(x["entry"])].append(x[key])
    wk = np.array([np.mean(v) for v in byw.values()])
    t = float(wk.mean() / (wk.std(ddof=1) / np.sqrt(len(wk)))) if len(wk) >= 2 and wk.std(ddof=1) > 0 else float("nan")
    return len(byw), float(wk.mean()), t
def line(lab, trs):
    if not trs:
        print(f"SEG {lab} n=0"); return
    n = len(trs); weeks = wk_stats(trs, "net")[0]
    parts = [f"SEG {lab} n={n} entry_days={len(set(x['entry'] for x in trs))} weeks={weeks} "
             f"entry_range={min(x['entry'] for x in trs)}..{max(x['entry'] for x in trs)}"]
    for key, name in [("intra", "intra"), ("over", "over"), ("gross", "gross"), ("net", "net")]:
        v = np.array([x[key] for x in trs])
        _, wkm, wkt = wk_stats(trs, key)
        parts.append(f"{name}_mean%={v.mean()*100:+.3f} {name}_median%={np.median(v)*100:+.3f} "
                     f"{name}_win%={np.mean(v>0)*100:.1f} {name}_week_mean%={wkm*100:+.3f} {name}_week_t={wkt:+.3f}")
    li = np.mean([np.log1p(x["intra"]) for x in trs]) * 100
    lo = np.mean([np.log1p(x["over"]) for x in trs]) * 100
    lg = np.mean([np.log1p(x["gross"]) for x in trs]) * 100
    parts.append(f"log_intra_mean%={li:+.3f} log_over_mean%={lo:+.3f} log_gross_mean%={lg:+.3f} log_sum_check%={li+lo-lg:+.6f}")
    # 段间相关(描述): 日内强弱与隔夜后段是否同向
    if n >= 3:
        corr = float(np.corrcoef([x["intra"] for x in trs], [x["over"] for x in trs])[0, 1])
        parts.append(f"corr_intra_over={corr:+.3f}")
    print(" ".join(parts))

line("ALL", trades)
for seg in SEGS:
    line(seg, [x for x in trades if seg_of(x["entry"]) == seg])

# 交叉读数(只描述): 日内段正/负时隔夜后段均值, 全期与2026H2
for lab, trs in [("ALL", trades), ("2026H2", [x for x in trades if seg_of(x["entry"]) == "2026H2"])]:
    for cond, sub in [("intra>0", [x for x in trs if x["intra"] > 0]),
                      ("intra<=0", [x for x in trs if x["intra"] <= 0])]:
        if sub:
            print(f"COND {lab} {cond} n={len(sub)} over_mean%={np.mean([x['over'] for x in sub])*100:+.3f} "
                  f"net_mean%={np.mean([x['net'] for x in sub])*100:+.3f}")
print("REF4142 中心格n=198 mean%+0.916 week_t=+1.467 2026H2 mean%-1.248(引报告, 非本重构); REF4174 本重构n=110 net_mean%+0.252 week_t=+0.646 2026H2 net_mean%-1.131")
print("NOTE 只描述: 未调参/未扫阈值/未设门/未跑五线与奇偶分半, 不报过线; 隔夜后段含t+2日内, 日线无法拆纯隔夜跳空(未核实); 段均值简单相加不等于总均值(乘法交叉项), 对数均值可加")
print("formal_pass=0")
