#!/usr/bin/env python3
"""4184 W4隔夜后段纯跳空再拆分可行性: 日线口径下隔夜跳空与t+2日内可拆性核查
(只描述不调参, formal_pass=0)。
承4179: 中心格 t日涨停(收盘涨幅>=9.8%近似)且t-1,t-2无涨停、rp60<=0.5、
 PIT非ST(isST[t]==0)、C[t]>=3、主板; t+1开盘gap=O[t+1]/C[t]-1 in [-4%,-3%]买,
 t+2收盘卖(T+1可执行), 扣0.5%往返成本; 4179隔夜后段=C[t+2]/C[t+1]-1。
本项核查4179"日线无法再拆"一句: 日线有open[t+2], 故可拆
 纯跳空 pure_gap=O[t+2]/C[t+1]-1 与 t+2日内 t2_intra=C[t+2]/O[t+2]-1,
 逐笔乘法对账 (1+pure_gap)(1+t2_intra)-1 = 隔夜后段;
 (1+入场日内)(1+pure_gap)(1+t2_intra)-1 = 毛收益 C[t+2]/O[t+1]-1; 净=毛-0.5%。
 成本只扣总净, 不分摊到段; 对数段均值可加。
可拆性计数(分母=band候选, 含4179因no_exit/no_entry剔除者):
 算术可拆 = O[t+2],C[t+1],C[t+2] 均有限且>0;
 不可拆/存疑分类(可重叠, 另给互斥层级): open缺失或<=0、C[t+1]缺失或<=0、
 C[t+2]缺失或<=0、t+2整行缺失(OHLCV全NaN)、volume缺失或=0(停牌代理, 未核实)、
 一字(O=H=L=C, 算术可拆但跳空与日内经济上不可分)、一字涨停/跌停近似
 (一字且C[t+2]/C[t+1]-1 >=9.8% / <=-9.8%)、prev_close[t+2]与C[t+1]不一致
 (|差|>0.005元, 除权/复权口径下纯跳空含调整项, 机制未核实)。
时段按入场日t+1预固定: 2024/2025/2026H1/2026H2 (同4179)。
只描述, 不调参/不扫阈值/不设门/不跑五线与奇偶分半, 试验计数=1。
数据源仅本地 ~/workspace/data-3y 日线(2023-12-12起), 无2021-23段, 不硬凑4142 n=198。
周t: 入场日ISO年-周分组, 周内等权平均, t=mean/(sd(ddof=1)/sqrt(周数))。"""
import pathlib, datetime
import numpy as np
import pandas as pd
from collections import defaultdict

SEGS = ["2024", "2025", "2026H1", "2026H2"]
SRC = pathlib.Path.home() / "workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df = pd.read_csv(SRC, usecols=["date", "code", "open", "high", "low", "close", "volume", "prev_close", "isST"],
                 dtype={"code": str})
df["code"] = df["code"].str.zfill(6)
days = sorted(df["date"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes={df['code'].nunique()} src=data-3y csv.gz")
print("CENTER 同4179 limit>=9.8% & t-1,t-2无涨停 & rp60<=0.5 & 非ST & C>=3 & gap[-4%,-3%] 买t+1开盘卖t+2收盘 cost=0.5% trial_count=1(只描述)")
print("SPLIT pure_gap=O[t+2]/C[t+1]-1 t2_intra=C[t+2]/O[t+2]-1 (1+pure)(1+t2)-1=over=C[t+2]/C[t+1]-1; 成本不分摊到段")
print("NOTE 涨停>=9.8%近似; volume=0为停牌代理未核实; prev_close不一致阈值0.005元仅计数口径非策略阈值")

def piv(col):
    return df.pivot(index="date", columns="code", values=col).reindex(days)
C, O, H, L, V, PC, ISST = (piv(c) for c in ["close", "open", "high", "low", "volume", "prev_close", "isST"])
codes = list(C.columns)
ret = C / C.shift(1) - 1
limit = (ret >= 0.098).fillna(False)
lo60 = C.rolling(60, min_periods=60).min(); hi60 = C.rolling(60, min_periods=60).max()
rp60 = (C - lo60) / (hi60 - lo60).replace(0, np.nan)
Cv, Ov, Hv, Lv, Vv, PCv = C.values, O.values, H.values, L.values, V.values, PC.values

def pos_finite(x): return bool(np.isfinite(x) and x > 0)

cands = []  # band候选全集(含不可拆), trades=算术可拆且入场/退出收盘齐全(同4179样本应一致)
funnel = defaultdict(int)
for ti in range(2, len(days) - 2):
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
        o2, h2, l2, c1, c2, v2, pc2 = Ov[ti+2, j], Hv[ti+2, j], Lv[ti+2, j], Cv[ti+1, j], Cv[ti+2, j], Vv[ti+2, j], PCv[ti+2, j]
        row_missing = not any(np.isfinite(x) for x in (o2, h2, l2, c2, v2))
        one_word = all(pos_finite(x) for x in (o2, h2, l2, c2)) and max(abs(o2-h2), abs(o2-l2), abs(o2-c2)) <= 1e-9
        over_ret = (c2 / c1 - 1) if pos_finite(c1) and pos_finite(c2) else np.nan
        rec = dict(t=days[ti], entry=days[ti+1], exit=days[ti+2], code=codes[j],
                   gap=float(gap[j]), rp60=float(rp[j]),
                   open_missing=not pos_finite(o2), c1_missing=not pos_finite(c1),
                   c2_missing=not pos_finite(c2), row_missing=bool(row_missing),
                   vol_missing_or_zero=not (np.isfinite(v2) and v2 > 0),
                   one_word=bool(one_word),
                   one_word_limit_up=bool(one_word and np.isfinite(over_ret) and over_ret >= 0.098),
                   one_word_limit_down=bool(one_word and np.isfinite(over_ret) and over_ret <= -0.098),
                   pc_mismatch=bool(pos_finite(pc2) and pos_finite(c1) and abs(pc2 - c1) > 0.005),
                   pc_diff=(float(pc2 - c1) if np.isfinite(pc2) and np.isfinite(c1) else np.nan),
                   pc_missing=not pos_finite(pc2))
        rec["splittable"] = not (rec["open_missing"] or rec["c1_missing"] or rec["c2_missing"])
        # 互斥层级: 不可拆 > 一字 > 量零/缺失 > prev_close不一致 > 干净可拆
        if not rec["splittable"]: rec["tier"] = "unsplittable"
        elif rec["one_word"]: rec["tier"] = "one_word"
        elif rec["vol_missing_or_zero"]: rec["tier"] = "vol_zero"
        elif rec["pc_mismatch"]: rec["tier"] = "pc_mismatch"
        else: rec["tier"] = "clean"
        if rec["splittable"]:
            rec.update(intra=float(c1 / Ov[ti+1, j] - 1), pure=float(o2 / c1 - 1),
                       t2=float(c2 / o2 - 1), over=float(c2 / c1 - 1),
                       gross=float(c2 / Ov[ti+1, j] - 1))
            rec["net"] = rec["gross"] - 0.005
        cands.append(rec)
cands.sort(key=lambda x: (x["entry"], x["code"]))
trades = [x for x in cands if x["splittable"]]
print(f"FUNNEL limit_first={funnel['limit_first']} nonST_price3={funnel['nonST_price3']} rp60_le_0.5={funnel['rp60_le_0.5']} "
      f"gap_finite_cand={funnel['gap_finite_cand']} band={funnel['band']}")
print(f"RECON band_n={len(cands)} splittable_n={len(trades)} entry_range={trades[0]['entry']}..{trades[-1]['entry']} "
      f"vs4179_n=110 diff={len(trades)-110}")
err_over = max(abs((1+x["pure"])*(1+x["t2"])-1-x["over"]) for x in trades)
err_gross = max(abs((1+x["intra"])*(1+x["pure"])*(1+x["t2"])-1-x["gross"]) for x in trades)
err_log = max(abs(np.log1p(x["pure"])+np.log1p(x["t2"])-np.log1p(x["over"])) for x in trades)
print(f"RECONCILE max_abs_err_pure_t2_vs_over={err_over:.3e} max_abs_err_3seg_vs_gross={err_gross:.3e} max_abs_err_log={err_log:.3e} (逐笔恒等)")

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

FLAGS = ["open_missing", "c1_missing", "c2_missing", "row_missing", "vol_missing_or_zero",
         "one_word", "one_word_limit_up", "one_word_limit_down", "pc_mismatch", "pc_missing"]
def counts_line(lab, cs):
    tiers = {t: sum(1 for x in cs if x["tier"] == t) for t in ["unsplittable", "one_word", "vol_zero", "pc_mismatch", "clean"]}
    fl = " ".join(f"{f}={sum(1 for x in cs if x[f])}" for f in FLAGS)
    pcd = [abs(x["pc_diff"]) for x in cs if np.isfinite(x["pc_diff"])]
    print(f"COUNT {lab} band_n={len(cs)} splittable={sum(1 for x in cs if x['splittable'])} "
          f"splittable_rate%={100*np.mean([x['splittable'] for x in cs]) if cs else float('nan'):.1f} {fl} "
          f"tiers={tiers} pc_absdiff_max={max(pcd) if pcd else float('nan'):.4f}")

def stats_line(lab, trs):
    if not trs:
        print(f"SEG {lab} n=0"); return
    parts = [f"SEG {lab} n={len(trs)} entry_days={len(set(x['entry'] for x in trs))} weeks={wk_stats(trs,'net')[0]}"]
    for key in ["intra", "pure", "t2", "over", "gross", "net"]:
        v = np.array([x[key] for x in trs]); _, wkm, wkt = wk_stats(trs, key)
        parts.append(f"{key}_mean%={v.mean()*100:+.3f} {key}_median%={np.median(v)*100:+.3f} "
                     f"{key}_win%={np.mean(v>0)*100:.1f} {key}_week_mean%={wkm*100:+.3f} {key}_week_t={wkt:+.3f}")
    lg = {k: np.mean([np.log1p(x[k]) for x in trs])*100 for k in ["intra", "pure", "t2", "over", "gross"]}
    parts.append(" ".join(f"log_{k}_mean%={v:+.3f}" for k, v in lg.items())
                 + f" log_pure_t2_minus_over%={lg['pure']+lg['t2']-lg['over']:+.6f}")
    if len(trs) >= 3:
        parts.append(f"corr_pure_t2={float(np.corrcoef([x['pure'] for x in trs],[x['t2'] for x in trs])[0,1]):+.3f} "
                     f"corr_intra_pure={float(np.corrcoef([x['intra'] for x in trs],[x['pure'] for x in trs])[0,1]):+.3f}")
    print(" ".join(parts))

counts_line("ALL", cands)
for seg in SEGS:
    counts_line(seg, [x for x in cands if seg_of(x["entry"]) == seg])
stats_line("ALL", trades)
for seg in SEGS:
    stats_line(seg, [x for x in trades if seg_of(x["entry"]) == seg])

# 存疑样本明细(若有): 一字/量零/pc不一致/不可拆逐笔列出, 便于核查
sus = [x for x in cands if x["tier"] != "clean"]
print(f"SUSPECT n={len(sus)}")
for x in sus:
    print(f"  {x['entry']}->{x['exit']} code={x['code']} tier={x['tier']} "
          + (f"pure%={x['pure']*100:+.3f} t2%={x['t2']*100:+.3f} over%={x['over']*100:+.3f}" if x["splittable"] else "unsplittable")
          + f" pc_diff={x['pc_diff']:+.4f}" if np.isfinite(x["pc_diff"]) else f"  {x['entry']}->{x['exit']} code={x['code']} tier={x['tier']} pc_diff=nan")
# 条件读数(只描述): 纯跳空正/负时t+2日内, 全期与2026H2
for lab, trs in [("ALL", trades), ("2026H2", [x for x in trades if seg_of(x["entry"]) == "2026H2"])]:
    for cond, sub in [("pure>0", [x for x in trs if x["pure"] > 0]), ("pure<=0", [x for x in trs if x["pure"] <= 0])]:
        if sub:
            print(f"COND {lab} {cond} n={len(sub)} t2_mean%={np.mean([x['t2'] for x in sub])*100:+.3f} "
                  f"over_mean%={np.mean([x['over'] for x in sub])*100:+.3f} net_mean%={np.mean([x['net'] for x in sub])*100:+.3f}")
print("REF4179 n=110 intra_mean%+1.262 over_mean%-0.519 net_mean%+0.252 2026H2 over_mean%-1.428 net_mean%-1.131(引报告, 本项应复现)")
print("NOTE 只描述: 未调参/未扫阈值/未设门/未跑五线与奇偶分半, 不报过线; 纯跳空以C[t+1]为基, 除权日与官方preclose口径差见pc_mismatch计数; 一字日算术可拆但经济不可分")
print("formal_pass=0")
