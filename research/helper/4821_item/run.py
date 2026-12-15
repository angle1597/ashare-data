#!/usr/bin/env python3
"""4821 top20赢家事前共性滚动更新（最近4个完整周），formal_pass=0，只记录不作买信号。

口径:
- 数据最新日为终点参照; 取最近4个完整周(周一-周五齐全), 锚点=该周周五 t。
- 每周10日涨幅 = close[t]/close[t-10]-1 (10个交易日); 赢家=top20, 左尾=跌幅最大20只。
- 合格池在窗口起点 s=t-10 时点判定(事前口径): isST(s)==0(缺失fail-closed剔除),
  close[s]>=3, close[s]>0 且 close[t]>0。不用锚点日isST(事后信息; 且2026-12-09起
  isST/turnover整段缺失, 锚点判定会把最后一周整池误杀)。
- 入场前特征全部只用 <=s 的数据:
  turn20=20日均换手(s-19..s)及合格池内分位; amt20=20日均成交额及分位;
  pos60=(close[s]-min60)/(max60-min60), close为s-59..s; dist_high60=close[s]/max60-1;
  prior10=close[s]/close[s-10]-1; vol_ratio=量5日均(s-4..s)/量此前20日均(s-24..s-5);
  lu_prior10=prior10窗口内(close/prev_close-1>=9.5%)次数(s-9..s);
  vola20=日收益(close/prev_close-1)20日标准差(s-19..s)。
- 只描述中位数对照(赢家/左尾/合格池), 不算任何前向收益, 不作买信号。
  追涨(top20后买入)已在既有记录中证伪, 本项不复活。
"""
import numpy as np
import pandas as pd

DATA = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
OUTDIR = "/home/hatch/workspace/goals/goal-4/hidden_files/helper-0557-1216/4821_item"

df = pd.read_csv(DATA, usecols=["date", "code", "close", "prev_close", "isST",
                                 "turnover", "volume", "amount"],
                 dtype={"code": str})
df["date"] = pd.to_datetime(df["date"])
df["code"] = df["code"].str.zfill(6)
print(f"rows={len(df)} codes={df.code.nunique()} dates={df.date.min().date()}..{df.date.max().date()} "
      f"trading_days={df.date.nunique()}")

def piv(col):
    return df.pivot(index="date", columns="code", values=col).sort_index()

close, prev_close = piv("close"), piv("prev_close")
isST, turnover, volume, amount = piv("isST"), piv("turnover"), piv("volume"), piv("amount")
dates = close.index
print(f"matrix {close.shape[0]} days x {close.shape[1]} codes; latest={dates.max().date()} "
      f"({dates.max().day_name()})")
# isST/turnover 缺失段
miss = isST.isna().all(axis=1)
print(f"isST_all_missing_days={int(miss.sum())} "
      f"{[str(d.date()) for d in dates[miss]][-6:]}")

# ---- 最近4个完整周: ISO周内含周一..周五5个交易日, 取最后4个 ----
iso = dates.isocalendar()
weeks = {}
for i, d in enumerate(dates):
    weeks.setdefault((int(iso['year'].iloc[i]), int(iso['week'].iloc[i])), []).append(i)
complete = [idxs for idxs in weeks.values()
            if len(idxs) == 5 and dates[idxs[0]].weekday() == 0 and dates[idxs[-1]].weekday() == 4]
anchors = [idxs[-1] for idxs in complete[-4:]]
print(f"complete_weeks_total={len(complete)} anchors={[str(dates[a].date()) for a in anchors]} "
      f"(partial_current_week_excluded: last_day={dates.max().date()})")

# ---- 事前特征矩阵(只用<=s数据, 在s行取值) ----
turn20 = turnover.rolling(20, min_periods=20).mean()
amt20 = amount.rolling(20, min_periods=20).mean()
hi60 = close.rolling(60, min_periods=60).max()
lo60 = close.rolling(60, min_periods=60).min()
pos60 = (close - lo60) / (hi60 - lo60)
dist_high60 = close / hi60 - 1
prior10 = close / close.shift(10) - 1
vol_ratio = volume.rolling(5, min_periods=5).mean() / volume.shift(5).rolling(20, min_periods=20).mean()
lu_day = (close / prev_close - 1 >= 0.095).astype(float).where(close.notna() & prev_close.notna())
lu_prior10 = lu_day.rolling(10, min_periods=10).sum()
vola20 = (close / prev_close - 1).rolling(20, min_periods=20).std()

FEATS = ["turn20", "turn20_pct", "amt20_yi", "amt20_pct", "pos60", "dist_high60",
         "prior10", "vol_ratio", "lu_prior10", "vola20", "close_s"]
FEAT_LABEL = {
    "turn20": "20日均换手%(s)", "turn20_pct": "20日均换手分位", "amt20_yi": "20日均成交额(亿)",
    "amt20_pct": "20日均成交额分位", "pos60": "60日相对位置", "dist_high60": "距60日高点",
    "prior10": "prior10日涨幅", "vol_ratio": "量比(5日/此前20日)", "lu_prior10": "prior10涨停近似次数",
    "vola20": "20日日收益波动", "close_s": "起点价close[s]",
}

week_rows, pooled = [], {"WIN": [], "TAIL": [], "POOL": []}
lists = {}
for wi, t in enumerate(anchors, 1):
    s = t - 10
    gain = close.iloc[t] / close.iloc[s] - 1
    n_all = int(close.iloc[s].notna().sum())
    st_ok = isST.iloc[s] == 0                      # 缺失 NaN -> False (fail-closed)
    n_st_missing = int(isST.iloc[s].isna().sum())
    n_st = int((isST.iloc[s] == 1).sum())
    price_ok = close.iloc[s] >= 3
    n_price_lt3 = int((st_ok & (close.iloc[s] < 3)).sum())
    gain_ok = gain.notna() & (close.iloc[t] > 0)
    elig = st_ok & price_ok & gain_ok
    n_elig = int(elig.sum())
    print(f"\nW{wi} anchor={dates[t].date()} start_s={dates[s].date()} funnel: "
          f"codes_with_close_s={n_all} isST_missing_at_s_allcodes={n_st_missing}(incl_no_row_codes) isST=1_at_s={n_st} "
          f"price<3(among_nonST)={n_price_lt3} gain_missing_excl={int((st_ok & price_ok & ~gain_ok).sum())} "
          f"eligible={n_elig}")
    g = gain[elig].sort_values(ascending=False)
    win_codes, tail_codes = list(g.index[:20]), list(g.index[-20:][::-1])
    print(f"  win_gain_range={g.iloc[19]:.4f}..{g.iloc[0]:.4f} median={g.iloc[:20].median():.4f}; "
          f"tail_gain_range={g.iloc[-1]:.4f}..{g.iloc[-20]:.4f} median={g.iloc[-20:].median():.4f}; "
          f"pool_gain_median={g.median():.4f} pool_gain_p90={g.quantile(0.9):.4f}")
    print(f"  WIN {','.join(f'{c}:{g[c]*100:.1f}%' for c in win_codes)}")
    print(f"  TAIL {','.join(f'{c}:{g[c]*100:.1f}%' for c in tail_codes)}")
    lists[wi] = (win_codes, tail_codes, g)

    feat = pd.DataFrame({
        "turn20": turn20.iloc[s], "amt20_yi": amt20.iloc[s] / 1e8,
        "pos60": pos60.iloc[s], "dist_high60": dist_high60.iloc[s],
        "prior10": prior10.iloc[s], "vol_ratio": vol_ratio.iloc[s],
        "lu_prior10": lu_prior10.iloc[s], "vola20": vola20.iloc[s],
        "close_s": close.iloc[s],
    })
    feat["turn20_pct"] = feat["turn20"].where(elig).rank(pct=True)
    feat["amt20_pct"] = feat["amt20_yi"].where(elig).rank(pct=True)
    for grp, codes in [("WIN", win_codes), ("TAIL", tail_codes),
                       ("POOL", list(g.index))]:
        sub = feat.loc[codes]
        pooled[grp].append(sub)
        med = {f: float(sub[f].median()) for f in FEATS}
        nn = {f: int(sub[f].notna().sum()) for f in FEATS}
        week_rows.append(dict(week=wi, anchor=str(dates[t].date()), start=str(dates[s].date()),
                              grp=grp, n=len(codes), **{f"med_{f}": med[f] for f in FEATS},
                              **{f"nn_{f}": nn[f] for f in FEATS}))
        print(f"  {grp} medians: " + " ".join(f"{f}={med[f]:.4f}(n={nn[f]})" for f in FEATS))

W = pd.DataFrame(week_rows)
print("\nPOOLED 4 weeks (80 win / 80 tail obs; same code may repeat across weeks):")
pool_med = {}
for grp in ["WIN", "TAIL", "POOL"]:
    sub = pd.concat(pooled[grp])
    pool_med[grp] = {f: float(sub[f].median()) for f in FEATS}
    print(f"  {grp} n_obs={len(sub)} medians: " +
          " ".join(f"{f}={pool_med[grp][f]:.4f}(n={int(sub[f].notna().sum())})" for f in FEATS))
win_all = pd.concat(pooled["WIN"]); tail_all = pd.concat(pooled["TAIL"])
# 重复入选计数
from collections import Counter
wc = Counter(c for wi in lists for c in lists[wi][0])
tc = Counter(c for wi in lists for c in lists[wi][1])
print(f"win_unique_codes={len(wc)} win_repeat_codes={sum(1 for v in wc.values() if v > 1)} "
      f"max_repeat={max(wc.values())}; tail_unique_codes={len(tc)} "
      f"tail_repeat_codes={sum(1 for v in tc.values() if v > 1)}")
# 赢家事前特征方向一致性: 每周赢家中位 vs 合格池中位 的符号
print("weekly WIN-vs-POOL median direction (4 weeks):")
dirs = {}
for f in FEATS:
    signs = []
    for wi in range(1, 5):
        a = W[(W.week == wi) & (W.grp == "WIN")][f"med_{f}"].iloc[0]
        b = W[(W.week == wi) & (W.grp == "POOL")][f"med_{f}"].iloc[0]
        signs.append("+" if a > b else ("-" if a < b else "="))
    dirs[f] = "".join(signs)
    print(f"  {f}: {dirs[f]}")
print("formal_pass=0")

# ---------------- report.md ----------------
def fmt(f, v):
    if f in ("dist_high60", "prior10", "vola20"):
        return f"{v*100:.2f}%"
    if f == "turn20":
        return f"{v:.3f}"
    if f in ("turn20_pct", "amt20_pct", "pos60"):
        return f"{v:.3f}"
    if f == "amt20_yi":
        return f"{v:.2f}"
    return f"{v:.3f}"

anchor_txt = "/".join(str(dates[a].date()) for a in anchors)
concl = (f"最近4个完整周赢家事前中位: 60日位置{pool_med['WIN']['pos60']:.3f}(左尾{pool_med['TAIL']['pos60']:.3f}/池{pool_med['POOL']['pos60']:.3f})、"
         f"prior10涨幅{pool_med['WIN']['prior10']*100:.2f}%(左尾{pool_med['TAIL']['prior10']*100:.2f}%)、"
         f"20日均换手分位{pool_med['WIN']['turn20_pct']:.3f}(左尾{pool_med['TAIL']['turn20_pct']:.3f})、"
         f"量比{pool_med['WIN']['vol_ratio']:.3f}(左尾{pool_med['TAIL']['vol_ratio']:.3f}); "
         f"只记录共性, 追涨已证伪、不作买信号, formal_pass=0。")

p2 = f"""| P2固定表 | 值 |
|---|---|
| 样本数 | 4周×(赢家20+左尾20)=160个观测(赢家唯一代码{len(wc)}只、左尾唯一{len(tc)}只, 跨周可重复); 每周合格池见漏斗表 |
| 区间 | 数据{dates.min().date()}..{dates.max().date()}; 4个完整周锚点(周五){anchor_txt}; 10日窗口起点为锚点前10个交易日; 当周(12-14/12-15)未完整不纳入 |
| 宇宙/ST/退市 | 主板文件全池; 合格池在窗口起点s判定: isST(s)=0(point-in-time, 缺失fail-closed剔除)、close[s]≥3、close[s]/close[t]有效; 不用锚点日isST(事后信息, 且2026-12-09起isST/turnover整段缺失未核实原因); 退市/停牌致窗口内无行者自动不入池(终端收益未核实) |
| 入场离场 | 无入场离场(纯描述性事前特征对照, 不算前向收益); 窗口=close[t]/close[t-10]-1的10个交易日, 特征只用≤s数据 |
| 成本0.25/0.5/1% | 未核实(N/A, 无交易无策略收益) |
| 终值中位p10p90 | 未核实(N/A, 无策略) |
| 最大回撤 | 未核实(N/A, 无策略) |
| 两段 | 未核实(N/A, 仅4周滚动描述, 不作分半判定) |
| 逐年 | 未核实(N/A) |
| 按周t | 未核实(N/A, 中位数对照不作显著性判定) |
| 对照组差值t | 未核实(N/A; 左尾为描述性对照, 不作差值检验) |
| 滚动样本外 | 未核实(N/A, 非策略验证) |
| 结论一句 | {concl} |"""

funnel_lines, feat_lines, list_lines = [], [], []
for wi, t in enumerate(anchors, 1):
    s = t - 10
    win_codes, tail_codes, g = lists[wi]
    funnel_lines.append(
        f"| W{wi} | {dates[s].date()} | {dates[t].date()} | "
        f"{int(W[(W.week==wi)&(W.grp=='POOL')]['n'].iloc[0])} | "
        f"{g.iloc[19]*100:.2f}%..{g.iloc[0]*100:.2f}% | {g.iloc[:20].median()*100:.2f}% | "
        f"{g.iloc[-1]*100:.2f}%..{g.iloc[-20]*100:.2f}% | {g.iloc[-20:].median()*100:.2f}% | "
        f"{g.median()*100:.2f}% |")
    list_lines.append(f"- W{wi} 赢家: " + ", ".join(f"{c}({g[c]*100:.1f}%)" for c in win_codes))
    list_lines.append(f"- W{wi} 左尾: " + ", ".join(f"{c}({g[c]*100:.1f}%)" for c in tail_codes))
    for grp, label in [("WIN", "赢家"), ("TAIL", "左尾"), ("POOL", "合格池")]:
        r = W[(W.week == wi) & (W.grp == grp)].iloc[0]
        feat_lines.append(f"| W{wi} {label} | " + " | ".join(fmt(f, r[f"med_{f}"]) for f in FEATS) + " |")
pooled_lines = []
for grp, label in [("WIN", "赢家(80)"), ("TAIL", "左尾(80)"), ("POOL", "合格池(4周合并)")]:
    pooled_lines.append(f"| {label} | " + " | ".join(fmt(f, pool_med[grp][f]) for f in FEATS) + " |")

report = f"""# 4821 top20赢家事前共性滚动更新: 最近4周赢家入场前特征与左尾对照

**只记录、不作买信号。追涨证伪标注: 买入已涨完的top20/涨停接力在既有记录中已证伪
(上周top30本周约-2.08%/周、涨停次日追买五线全挂, 见项目既有记录), 本项的事前共性
不得反推为「具备这些特征就会涨」的买入规则。** formal_pass=0, 不报过线候选, 未推仓库。
数字全部来自 `run.py`(`output.txt`)。

{p2}

可复跑: `python3 ~/workspace/goals/goal-4/hidden_files/helper-0557-1216/4821_item/run.py > ~/workspace/goals/goal-4/hidden_files/helper-0557-1216/4821_item/output.txt 2>&1`(脚本同时重写本 report.md)

## 口径与漏斗

- 数据 {len(df)} 行、{df.code.nunique()} 码、{dates.min().date()}..{dates.max().date()}(文件名标20261211, 实际到{dates.max().date()})。
- 最近4个完整周(周一至周五齐全), 锚点=周五 t: {anchor_txt}; 当前周仅12-14/12-15两日, 不完整不纳入。
  相邻周10日窗口重叠5个交易日, 4周观测不独立, 中位数只作滚动描述。
- 每周10日涨幅=close[t]/close[t-10]-1; 赢家=涨幅top20, 左尾=跌幅最大20只。
- 合格池在窗口起点 s=t-10 时点判定(事前口径): isST(s)=0(缺失fail-closed剔除)、close[s]≥3、
  close[s]与close[t]有效。不用锚点日isST: 那是事后信息, 且2026-12-09起isST/turnover整段缺失
  (最后一周锚点12-11无isST, 若按锚点判定整池会被误杀; 起点11-27数据齐全)。
  各周漏斗计数见 output.txt(isST缺失数按全3282码计, 含当日无行代码)。
- 事前特征只用≤s数据: 20日均换手/成交额(s-19..s)及合格池内分位; 60日相对位置
  (close[s]-60日低)/(60日高-60日低)与距60日高点; prior10涨幅=close[s]/close[s-10]-1;
  量比=5日均量(s-4..s)/此前20日均量(s-24..s-5); prior10涨停近似次数(close/prev_close-1≥9.5%, s-9..s);
  20日日收益波动(close/prev_close-1的标准差)。

| 周 | 窗口起点s | 锚点t | 合格池 | 赢家10日涨幅范围 | 赢家中位 | 左尾10日涨幅范围 | 左尾中位 | 池中位涨幅 |
|---|---|---|---|---|---|---|---|---|
{chr(10).join(funnel_lines)}

## 事前特征中位数(每周)

| 组 | {' | '.join(FEAT_LABEL[f] for f in FEATS)} |
|---|{'---|' * len(FEATS)}
{chr(10).join(feat_lines)}

## 事前特征中位数(4周合并)

| 组 | {' | '.join(FEAT_LABEL[f] for f in FEATS)} |
|---|{'---|' * len(FEATS)}
{chr(10).join(pooled_lines)}

赢家相对合格池的每周中位方向(4周符号, +=赢家更高): """ + \
    "; ".join(f"{FEAT_LABEL[f]} {dirs[f]}" for f in FEATS) + f"""。
赢家唯一代码{len(wc)}只(重复入选{sum(1 for v in wc.values() if v > 1)}只、最多{max(wc.values())}次),
左尾唯一代码{len(tc)}只(重复{sum(1 for v in tc.values() if v > 1)}只)——窗口重叠下重复入选含机械成分。

## 名单(代码+10日涨幅, 供抽查)

{chr(10).join(list_lines)}

## 解读与局限

- 描述性结论见P2结论一句; 方向符号表显示哪些事前特征在4周里方向一致、哪些翻转,
  翻转的特征不作共性宣称。样本仅80+80且窗口重叠、代码重复, 不作显著性/预测力判定。
- 赢家与左尾是按结果(10日涨幅)事后分组, 事前特征差异含选择效应: 特征与结果同源
  (如波动大者更易进两端), 不能读作因果或可交易信号; 追涨已证伪(见文首标注)。
- 未核实项: close复权口径(除权对10日涨幅与prior10的影响)、2026-12-09起isST/turnover
  缺失原因与回补、停牌股窗口内价格陈旧程度、涨停近似阈值对ST股(5%板)不适用
  (但合格池已剔ST, prior10内转ST者未单独处理)、成交额/换手单位以文件原值为准。
- 本项无参数扫描(试次=1套固定口径); 未做五线/分半判定, formal_pass=0。
"""

with open(f"{OUTDIR}/report.md", "w") as f:
    f.write(report)
print(f"\nwrote {OUTDIR}/report.md")
print("CONCLUSION:", concl)
