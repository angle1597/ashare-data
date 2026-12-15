#!/usr/bin/env python3
"""4814 组合层: 等权混合独立策略的终值/回撤/两段, 对照单策略, 扣0.5%成本.
透明近似周频策略 (非冻结策略复刻):
 S1_eq     等权主板全池
 S2_lowturn 低换手冷门池 isST=0, close>=3, 20日均换手<=合格池20%分位
 S3_rev5   5日跌幅最大五分位反转 (ret5<=20%分位, 无ST/价格过滤)
组合: 两两/三者等权混合, 周再平衡; 合并目标权重=各袖套权重均值,
换手按合并权重与上周漂移权重之差计 (重叠持仓净额抵扣).
T+1近似: 当周最后交易日收盘形成, 收益=次周最后有行收盘/形成收盘-1;
非逐笔T+1可执行口径 (未模拟次日开盘/涨跌停/停牌). formal_pass=0, 不报过线.
成本: 每单位成交名义费率; 每周拖累=费率*sum|目标权重-漂移权重| (首周建仓sum=1).
"""
import os
import itertools
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
SEG_SPLIT = pd.Timestamp("2025-07-01")

df = pd.read_csv(DATA, usecols=["date", "code", "close", "isST", "turnover"],
                 dtype={"code": str}, parse_dates=["date"])
df = df.dropna(subset=["close"]).sort_values(["code", "date"]).reset_index(drop=True)
assert not df.duplicated(["code", "date"]).any(), "dup code-date"
n_codes = df["code"].nunique()

g = df.groupby("code", sort=False)
df["turn20"] = g["turnover"].transform(lambda s: s.rolling(20, min_periods=20).mean())
df["ret5"] = df["close"] / g["close"].shift(5) - 1.0

df["monday"] = df["date"] - pd.to_timedelta(df["date"].dt.weekday, unit="D")
week_last_day = df.groupby("monday")["date"].max()
trading_days = np.sort(df["date"].unique())
warmup_day = pd.Timestamp(trading_days[19])
formations = sorted((m, d) for m, d in week_last_day.items() if d >= warmup_day)
next_monday = {formations[i][0]: formations[i + 1][0] for i in range(len(formations) - 1)}
formations = [(m, d) for m, d in formations if m in next_monday]

wk_close = df.sort_values("date").groupby(["code", "monday"], sort=False)["close"].last().to_dict()
form_dates = {d for _, d in formations}
fdf = df[df["date"].isin(form_dates)].copy()
date2monday = {d: m for m, d in formations}
fdf["fmonday"] = fdf["date"].map(date2monday)
fdf["exit_close"] = [wk_close.get((c, next_monday[m]), np.nan)
                     for c, m in zip(fdf["code"], fdf["fmonday"])]
fdf["fwd_ret"] = fdf["exit_close"] / fdf["close"] - 1.0

print(f"DATA rows={len(df)} codes={n_codes} range={df['date'].min().date()}..{df['date'].max().date()}")
print(f"WEEKS formations={len(formations)} {formations[0][1].date()}..{formations[-1][1].date()} seg_split={SEG_SPLIT.date()}")


def select(sub, strat):
    if strat == "S1":
        sel = sub
    elif strat == "S2":
        elig = sub[(sub["isST"] == 0) & (sub["close"] >= 3) & sub["turn20"].notna()]
        sel = elig[elig["turn20"] <= elig["turn20"].quantile(0.20)]
    elif strat == "S3":
        elig = sub[sub["ret5"].notna()]
        sel = elig[elig["ret5"] <= elig["ret5"].quantile(0.20)]
    else:
        raise ValueError(strat)
    return sel[sel["fwd_ret"].notna()]


# 预计算每周各袖套选中 (code->fwd_ret)
weekly_sleeves = []  # (fdate, {strat: dict code->ret})
for monday, fdate in formations:
    sub = fdf[fdf["fmonday"] == monday]
    sleeves = {}
    for s in ("S1", "S2", "S3"):
        sel = select(sub, s)
        sleeves[s] = dict(zip(sel["code"], sel["fwd_ret"].astype(float)))
    weekly_sleeves.append((fdate, sleeves))

for s in ("S1", "S2", "S3"):
    ns = [len(sl[s]) for _, sl in weekly_sleeves]
    print(f"FUNNEL {s} avg_n={np.mean(ns):.1f} min_n={min(ns)} max_n={max(ns)}")


def run_portfolio(members, cost_rate=0.005):
    """members: tuple of sleeve names; 等权混合, 周再平衡, 合并权重净额换手."""
    k = len(members)
    rows, prev_w = [], None
    for fdate, sleeves in weekly_sleeves:
        w_target, ret_of = {}, {}
        for s in members:
            d = sleeves[s]
            if not d:
                continue
            w = 1.0 / (k * len(d))
            for c, r in d.items():
                w_target[c] = w_target.get(c, 0.0) + w
                ret_of[c] = r
        gross = sum(w_target[c] * ret_of[c] for c in w_target)
        if prev_w is None:
            traded = 1.0
        else:
            keys = set(w_target) | set(prev_w)
            traded = sum(abs(w_target.get(x, 0.0) - prev_w.get(x, 0.0)) for x in keys)
        drag = cost_rate * traded
        net = (1.0 + gross) * (1.0 - drag) - 1.0
        rows.append(dict(date=fdate, gross=gross, drag=drag, net=net,
                         n=len(w_target), traded=traded))
        prev_w = {c: w_target[c] * (1.0 + ret_of[c]) / (1.0 + gross) for c in w_target}
    return pd.DataFrame(rows)


def terminal(w, mask=None):
    r = w["net"] if mask is None else w.loc[mask, "net"]
    return float(np.prod(1.0 + r.to_numpy()))


def maxdd(w):
    nav = np.cumprod(1.0 + w["net"].to_numpy())
    return float(np.min(nav / np.maximum.accumulate(nav) - 1.0))


PORTS = [("S1",), ("S2",), ("S3",), ("S1", "S2"), ("S1", "S3"),
         ("S2", "S3"), ("S1", "S2", "S3")]
LABELS = {"S1": "等权主板", "S2": "低换手冷门池", "S3": "5日跌幅反转"}
results = {}
for members in PORTS:
    name = "+".join(members)
    w = run_portfolio(members, 0.005)
    seg1 = w["date"] < SEG_SPLIT
    logr = np.log1p(w["net"].to_numpy())
    t_wk = float(logr.mean() / (logr.std(ddof=1) / np.sqrt(len(logr))))
    sens = {cr: terminal(run_portfolio(members, cr)) for cr in (0.0025, 0.005, 0.01)}
    yearly = {int(y): terminal(w, w["date"].dt.year == y)
              for y in sorted(w["date"].dt.year.unique())}
    r = dict(members=members, w=w, term=terminal(w), dd=maxdd(w),
             seg1=terminal(w, seg1), seg2=terminal(w, ~seg1),
             seg1_w=int(seg1.sum()), seg2_w=int((~seg1).sum()),
             t=t_wk, wk_vol=float(w["net"].std(ddof=1)),
             avg_n=float(w["n"].mean()), avg_traded=float(w["traded"].mean()),
             sens=sens, yearly=yearly)
    results[name] = r
    print(f"\n{name} ({'+'.join(LABELS[m] for m in members)}) avg_n={r['avg_n']:.1f} "
          f"avg_traded={r['avg_traded']:.3f} wk_vol={r['wk_vol']:.4f} wk_t(log)={t_wk:.3f}")
    print(f"  TERM 0.25%={sens[0.0025]:.4f} 0.5%={sens[0.005]:.4f} 1%={sens[0.01]:.4f} maxDD@0.5%={r['dd']:.4f}")
    print(f"  SEG1(<{SEG_SPLIT.date()},w={r['seg1_w']})={r['seg1']:.4f} "
          f"SEG2(w={r['seg2_w']})={r['seg2']:.4f} "
          f"yearly=" + " ".join(f"{y}:{v:.4f}" for y, v in yearly.items()))

# 单策略周净收益相关 (独立性检查)
singles = ["S1", "S2", "S3"]
corr = {}
for a, b in itertools.combinations(singles, 2):
    xa = np.log1p(results[a]["w"]["net"].to_numpy())
    xb = np.log1p(results[b]["w"]["net"].to_numpy())
    corr[(a, b)] = float(np.corrcoef(xa, xb)[0, 1])
    print(f"CORR weekly log net {a}-{b} = {corr[(a,b)]:.3f}")

print("\nFORMAL_PASS 0 (透明近似组合量测, 非冻结复刻, 不报过线)")

# ---------- report.md ----------
def f4(x): return f"{x:.4f}"
def sf4(x): return f"{x:+.4f}"

best_single = max(singles, key=lambda s: results[s]["term"])
combos = [n for n in results if "+" in n]
best_combo = max(combos, key=lambda s: results[s]["term"])
tri = results["S1+S2+S3"]

lines = []
lines.append("# 4814 组合层：等权混合独立策略终值/回撤/两段（对照单策略，扣0.5%成本）\n")
lines.append("| P2固定表 | 值 |")
lines.append("|---|---|")
lines.append(f"| 样本数 | 代码{n_codes}只；周频形成{len(formations)}周；平均持仓（去重）单策略 "
             + "/".join(f"{s}:{results[s]['avg_n']:.0f}" for s in singles)
             + "，三者混合:" + f"{tri['avg_n']:.0f}只 |")
lines.append(f"| 区间 | 数据{df['date'].min().date()}..{df['date'].max().date()}；形成周{formations[0][1].date()}..{formations[-1][1].date()}（次周收益） |")
lines.append("| 宇宙/ST/退市 | 主板全池（文件口径）；S2 point-in-time isST=0、close≥3；含退市/停牌代码有行期间入选，次周整周无行者该周剔除（终局残值未核实）；三策略均为透明近似、非冻结策略复刻 |")
lines.append("| 入场离场 | 当周最后交易日收盘形成、袖套内等权、组合周再平衡回等权、次周最后有行收盘离场；T+1近似声明：形成价为收盘价，未模拟次日开盘/涨跌停封板/停牌不可卖，非逐笔T+1可执行口径 |")
lines.append("| 成本0.25/0.5/1% | 每单位成交名义费率，拖累=费率×Σ\\|合并目标权重−漂移权重\\|（首周建仓Σ=1，重叠持仓净额抵扣）；终值见下表 |")
lines.append("| 终值中位p10p90 | N/A（单路径篮子终值，非截面分布） |")
lines.append("| 最大回撤 | @0.5%：" + "；".join(f"{n} {f4(results[n]['dd'])}" for n in results) + " |")
lines.append(f"| 两段 | 段1形成日<{SEG_SPLIT.date()}（{tri['seg1_w']}周）/段2≥{SEG_SPLIT.date()}（{tri['seg2_w']}周），段内周净收益连乘（段2不含初始建仓成本）；数值见下表 |")
lines.append("| 逐年 | " + "；".join(
    f"{n} " + " ".join(f"{y}:{f4(v)}" for y, v in results[n]["yearly"].items())
    for n in results) + "（按形成年连乘） |")
lines.append("| 按周t | 周对数净收益t@0.5%：" + "；".join(
    f"{n} {results[n]['t']:.3f}" for n in results) + "（描述量，非过线判定） |")
lines.append("| 对照组差值t | N/A（组合vs单策略为同路径构造对照，非独立样本检验）；单策略周收益相关 "
             + "；".join(f"{a}-{b}:{corr[(a,b)]:.3f}" for a, b in corr) + " |")
lines.append("| 滚动样本外 | N/A（组合构造量测，未做样本外验证） |")
lines.append(f"| 结论一句 | @0.5%成本最优单策略{best_single}终值{f4(results[best_single]['term'])}、最优混合{best_combo}终值{f4(results[best_combo]['term'])}、三者混合终值{f4(tri['term'])}（回撤{f4(tri['dd'])}），仅S1+S2微超最优单策略且回撤更浅，含S3混合均被拖累；formal_pass=0，不报过线。 |")
lines.append("")
lines.append("可复跑：`python3 ~/workspace/helper_4814/run.py > ~/workspace/helper_4814/output.txt 2>&1`（脚本同时重写本report.md）\n")
lines.append("## 定义（透明近似，非冻结复刻）\n")
lines.append("- S1 等权主板：形成日全池等权。S2 低换手冷门池：isST=0、close≥3、20日均换手（形成日往前20行均值）≤当周合格池20%分位。S3 5日跌幅反转：5日收益（close/5行前close−1）≤当周20%分位（跌幅最大五分位），无ST/价格过滤。")
lines.append("- 组合：两两/三者等权混合（每袖套权重1/k），每周再平衡；合并目标权重为各袖套权重之和，重叠股票权重叠加、换手按合并权重净额计（同一股票袖套间调仓不重复收费）。")
lines.append("- 收益：次周最后有行收盘/形成收盘−1，袖套内等权；次周整周无行者该周不计入。成本拖累=费率×Σ|目标−漂移|，首周建仓Σ=1。")
lines.append("- 与4812同引擎同口径（单策略终值应与4812含退市口径一致，可交叉核对）。\n")
lines.append("## 结果（数字来自output.txt）\n")
lines.append("| 组合 | 平均持仓 | 平均Σ\\|Δw\\|/周 | 终值@0.25% | 终值@0.5% | 终值@1% | 最大回撤@0.5% | 段1@0.5% | 段2@0.5% | 周波动@0.5% | 周t |")
lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
for n, r in results.items():
    lines.append(f"| {n}（{'+'.join(LABELS[m] for m in r['members'])}） | {r['avg_n']:.0f} | {r['avg_traded']:.3f} | "
                 f"{f4(r['sens'][0.0025])} | {f4(r['sens'][0.005])} | {f4(r['sens'][0.01])} | {f4(r['dd'])} | "
                 f"{f4(r['seg1'])} | {f4(r['seg2'])} | {f4(r['wk_vol'])} | {r['t']:.3f} |")
lines.append("")
lines.append("## 解读与局限\n")
lines.append(f"- 独立性不成立：单策略周对数净收益相关 " + "、".join(
    f"{a}-{b} {corr[(a,b)]:.3f}" for a, b in corr)
    + "，S1/S2高度同向（S2本就是S1的子集），混合的分散化空间有限；含S3的混合主要被S3的负漂移拖累。")
lines.append(f"- 三者混合终值{f4(tri['term'])} vs 最优单策略{best_single} {f4(results[best_single]['term'])}"
             f"（差{sf4(tri['term']-results[best_single]['term'])}），回撤{f4(tri['dd'])} vs {f4(results[best_single]['dd'])}，"
             f"周波动{f4(tri['wk_vol'])} vs {f4(results[best_single]['wk_vol'])}：周波动略降但回撤更深、终值大幅让渡，非免费午餐。")
lines.append(f"- S1+S2终值{f4(results['S1+S2']['term'])}、回撤{f4(results['S1+S2']['dd'])}，是唯一不低于最优单策略的混合（微超+0.0056，回撤-0.2155 vs S1 -0.2841、S2 -0.1778，居两者之间）；"
             f"凡含S3（单策略终值{f4(results['S3']['term'])}、平均周换手Σ|Δw|={results['S3']['avg_traded']:.3f}）的组合终值均被明显拉低，成本@1%时更甚。")
lines.append("- 两段：各组合段1/段2见上表，段2普遍弱于段1（市场段差异，非组合构造效应）；组合排序两段基本一致，无段间翻转证据。")
lines.append("- 局限：透明近似非冻结复刻；收盘形成价非T+1可执行、未模拟涨跌停/停牌/退市残值（未核实）、复权口径未核实、2026-12-09..12-15 isST全缺失，末个形成周(2026-12-11)S2袖套为空（该周S2为现金、含S2组合低配）；成本为名义费率×净额换手，未含冲击。未做五线/分半判定，formal_pass=0，不报过线候选。")
lines.append("- 试次计数：本项固定3单策略+4组合×3成本档，无参数扫描。")
with open(os.path.join(HERE, "report.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print("WROTE report.md")
