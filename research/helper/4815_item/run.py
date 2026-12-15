#!/usr/bin/env python3
"""4815 极端行情压力测试: 2024-01/2024-09/2025-04类急跌急涨周.
定位: 先用等权(S1)周毛收益, 在收益周周一所属月份内取极值周
  2024-01 取最小(急跌), 2024-09 取最大(急涨), 2025-04 取最小(急跌).
  注: 2024-01口径含1/29周(收益至2/2), 为该轮急跌最重一周.
策略(透明近似周频): S1等权主板; S2低换手冷门池(isST=0,close>=3,20日均换手<=20%分位);
  S3 5日跌幅最大五分位反转(ret5<=20%分位).
形成: 上周最后交易日收盘形成等权, 收益=收益周最后有行收盘/形成收盘-1.
T+1近似声明: 周频形成次周收益, 非逐笔T+1可执行口径(未模拟次日开盘/涨跌停/停牌不可卖).
成本: 每单位成交名义费率, 每周拖累=费率*sum|目标权重-漂移权重|(首周建仓sum=1), 主报0.5%.
只描述, formal_pass=0.
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
SEG_SPLIT = pd.Timestamp("2025-07-01")
COST = 0.005
EPISODES = [("2024-01", "min", "急跌"), ("2024-09", "max", "急涨"), ("2025-04", "min", "急跌")]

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
formations = sorted([(m, d) for m, d in week_last_day.items() if d >= warmup_day])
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
print(f"WEEKS formations={len(formations)} {formations[0][1].date()}..{formations[-1][1].date()} "
      f"(收益周为形成周的下一周) seg_split={SEG_SPLIT.date()}")


def select(sub, strat):
    if strat == "S1_eq":
        sel = sub
    elif strat == "S2_lowturn":
        elig = sub[(sub["isST"] == 0) & (sub["close"] >= 3) & sub["turn20"].notna()]
        sel = elig[elig["turn20"] <= elig["turn20"].quantile(0.20)]
    elif strat == "S3_rev5":
        elig = sub[sub["ret5"].notna()]
        sel = elig[elig["ret5"] <= elig["ret5"].quantile(0.20)]
    else:
        raise ValueError(strat)
    return sel[sel["fwd_ret"].notna()]


def run(strat, cost_rate=COST):
    rows, prev_w = [], None
    for monday, fdate in formations:
        sel = select(fdf[fdf["fmonday"] == monday], strat)
        codes = sel["code"].tolist()
        rets = sel["fwd_ret"].to_numpy(dtype=float)
        gross = float(rets.mean()) if len(rets) else 0.0
        w_target = {c: 1.0 / len(codes) for c in codes} if codes else {}
        traded = 1.0 if prev_w is None else sum(
            abs(w_target.get(k, 0.0) - prev_w.get(k, 0.0))
            for k in set(w_target) | set(prev_w))
        drag = cost_rate * traded
        net = (1.0 + gross) * (1.0 - drag) - 1.0
        rm = next_monday[monday]
        rows.append(dict(form_date=fdate, ret_monday=rm,
                         ret_lastday=week_last_day[rm], gross=gross, drag=drag,
                         net=net, n=len(codes), traded=traded))
        prev_w = ({c: (1.0 / len(codes)) * (1.0 + r) / (1.0 + gross)
                   for c, r in zip(codes, rets)} if codes else {})
    return pd.DataFrame(rows)


STRATS = {
    "S1_eq": "周频主板等权(全池)",
    "S2_lowturn": "低换手冷门池周频(isST=0,close>=3,20日均换手<=20%分位)",
    "S3_rev5": "5日跌幅最大五分位反转周频(ret5<=20%分位)",
}
weekly = {s: run(s) for s in STRATS}
weekly_cost = {(s, cr): run(s, cr) for s in STRATS for cr in (0.0025, 0.01)}

# ---- 定位极端周: S1周毛收益, 收益周周一所属月份内取极值 ----
s1 = weekly["S1_eq"]
episodes = []  # (ym, kind, label, idx)
print("\nLOCATE by S1_eq weekly gross, ret_monday month:")
for ym, kind, label in EPISODES:
    cand = s1[s1["ret_monday"].dt.strftime("%Y-%m") == ym]
    for _, r in cand.iterrows():
        print(f"  cand {ym} ret_week {r['ret_monday'].date()}..{r['ret_lastday'].date()} "
              f"S1_gross={r['gross']:+.4f} n={int(r['n'])}")
    idx = cand["gross"].idxmin() if kind == "min" else cand["gross"].idxmax()
    r = s1.loc[idx]
    episodes.append((ym, kind, label, int(idx)))
    print(f"  -> EXTREME {ym} {label} ret_week {r['ret_monday'].date()}..{r['ret_lastday'].date()} "
          f"form_date={r['form_date'].date()} S1_gross={r['gross']:+.4f} S1_net@0.5%={r['net']:+.4f}")


def cum(r):  # 连乘
    return float(np.prod(1.0 + np.asarray(r, dtype=float)) - 1.0)


def terminal(w, mask=None):
    r = w["net"] if mask is None else w.loc[mask, "net"]
    return float(np.prod(1.0 + r.to_numpy()))


def maxdd(w):
    nav = np.cumprod(1.0 + w["net"].to_numpy())
    return float(np.min(nav / np.maximum.accumulate(nav) - 1.0))


# ---- 每段 x 每策略: 当周 + 随后4周 ----
stress = {}
for ym, kind, label, idx in episodes:
    print(f"\nEPISODE {ym} {label} extreme_idx={idx}")
    for s in STRATS:
        w = weekly[s]
        seg = w.iloc[idx:idx + 5]
        assert len(seg) == 5, f"{ym} {s} 随后4周数据不足"
        nxt = seg.iloc[1:]
        rec = dict(
            form_date=seg.iloc[0]["form_date"], ret_monday=seg.iloc[0]["ret_monday"],
            ret_lastday=seg.iloc[0]["ret_lastday"],
            wk0_gross=float(seg.iloc[0]["gross"]), wk0_net=float(seg.iloc[0]["net"]),
            wk0_n=int(seg.iloc[0]["n"]), wk0_drag=float(seg.iloc[0]["drag"]),
            next4_nets=[float(x) for x in nxt["net"]],
            next4_weeks=[f"{a.date()}..{b.date()}" for a, b in
                         zip(nxt["ret_monday"], nxt["ret_lastday"])],
            next4_cum=cum(nxt["net"]), cum5=cum(seg["net"]),
            cum5_gross=cum(seg["gross"]),
            avg_n5=float(seg["n"].mean()),
            cum5_cost={cr: cum(weekly_cost[(s, cr)].iloc[idx:idx + 5]["net"])
                       for cr in (0.0025, 0.01)},
        )
        rec["cum5_cost"][COST] = rec["cum5"]
        stress[(ym, s)] = rec
        print(f"  {s} wk0 gross={rec['wk0_gross']:+.4f} net@0.5%={rec['wk0_net']:+.4f} "
              f"n={rec['wk0_n']} drag={rec['wk0_drag']:.4f} | next4 nets="
              + ",".join(f"{x:+.4f}" for x in rec["next4_nets"])
              + f" next4_cum={rec['next4_cum']:+.4f} cum5(wk0+next4)={rec['cum5']:+.4f} "
              f"cum5_gross={rec['cum5_gross']:+.4f} avg_n5={rec['avg_n5']:.1f}")
        print(f"    next4_weeks={rec['next4_weeks']}")

# ---- 全样本描述量(P2用) ----
full = {}
for s in STRATS:
    w = weekly[s]
    seg1 = w["form_date"] < SEG_SPLIT
    t = float(w["net"].mean() / (w["net"].std(ddof=1) / np.sqrt(len(w))))
    yearly = {int(y): terminal(w, w["form_date"].dt.year == y)
              for y in sorted(w["form_date"].dt.year.unique())}
    full[s] = dict(term=terminal(w), dd=maxdd(w), t=t, avg_n=float(w["n"].mean()),
                   seg1=terminal(w, seg1), seg2=terminal(w, ~seg1),
                   seg1_w=int(seg1.sum()), seg2_w=int((~seg1).sum()), yearly=yearly,
                   sens={cr: terminal(weekly_cost[(s, cr)]) for cr in (0.0025, 0.01)})
    full[s]["sens"][COST] = full[s]["term"]
    print(f"\nFULL {s} weeks={len(w)} avg_n={full[s]['avg_n']:.1f} term@0.5%={full[s]['term']:.4f} "
          f"maxDD={full[s]['dd']:.4f} weekly_t={t:.3f} seg1={full[s]['seg1']:.4f} seg2={full[s]['seg2']:.4f}")
    for cr in (0.0025, 0.005, 0.01):
        print(f"  cost={cr:.4f} term={full[s]['sens'][cr]:.4f}")
    for y, v in full[s]["yearly"].items():
        print(f"  year {y} term={v:.4f}")

print("\nFORMAL_PASS 0 (极端周描述, 非策略过线判定)")

# ---------- report.md ----------
def f4(x): return f"{x:.4f}"
def sf4(x): return f"{x:+.4f}"
def pct(x): return f"{x:+.2%}"

down = [ym for ym, k, _, _ in episodes if k == "min"]
up = [ym for ym, k, _, _ in episodes if k == "max"][0]
concl = (
    f"两急跌周当周净收益 S2 {pct(stress[(down[0],'S2_lowturn')]['wk0_net'])}/{pct(stress[(down[1],'S2_lowturn')]['wk0_net'])}"
    f" vs S1等权 {pct(stress[(down[0],'S1_eq')]['wk0_net'])}/{pct(stress[(down[1],'S1_eq')]['wk0_net'])}"
    f"、S3反转 {pct(stress[(down[0],'S3_rev5')]['wk0_net'])}/{pct(stress[(down[1],'S3_rev5')]['wk0_net'])}；"
    f"急涨周当周 S2 {pct(stress[(up,'S2_lowturn')]['wk0_net'])} vs S1 {pct(stress[(up,'S1_eq')]['wk0_net'])}"
    f"、S3 {pct(stress[(up,'S3_rev5')]['wk0_net'])}；"
    f"三段当周+随后4周累计见下表，仅描述、formal_pass=0，不报过线。")

lines = []
lines.append("# 4815 极端行情压力测试：2024-01 / 2024-09 / 2025-04 类急跌急涨周（三策略当周+随后4周）\n")
lines.append("| P2固定表 | 值 |")
lines.append("|---|---|")
lines.append(f"| 样本数 | 代码{n_codes}只；周频形成{len(formations)}周；三策略平均持仓 "
             + "、".join(f"{s} {full[s]['avg_n']:.1f}" for s in STRATS) + "；极端段3段×(当周+随后4周) |")
lines.append(f"| 区间 | 数据{df['date'].min().date()}..{df['date'].max().date()}；形成周{formations[0][1].date()}..{formations[-1][1].date()}（次周收益） |")
lines.append("| 宇宙/ST/退市 | 主板全池（文件口径，含其后无行代码在有行期间入选，未做退市残值处理）；S2另加isST=0、close≥3（point-in-time）；S1/S3无ST/价格过滤 |")
lines.append("| 入场离场 | 上周最后交易日收盘形成、等权、收益周最后有行收盘离场/再平衡；T+1近似声明：周频形成次周收益，非逐笔T+1可执行口径（形成价为收盘价、未模拟次日开盘/涨跌停/停牌不可卖） |")
lines.append("| 成本0.25/0.5/1% | 每单位成交名义费率，拖累=费率×Σ\\|目标权重−漂移权重\\|（首周建仓Σ=1）；全样本终值 "
             + "；".join(f"{s} 0.25%:{f4(full[s]['sens'][0.0025])} 0.5%:{f4(full[s]['sens'][0.005])} 1%:{f4(full[s]['sens'][0.01])}"
                         for s in STRATS)
             + "；极端段5周累计成本敏感性见下表 |")
lines.append("| 终值中位p10p90 | N/A（单路径篮子终值，非截面分布）；全样本终值@0.5% "
             + "、".join(f"{s} {f4(full[s]['term'])}" for s in STRATS) + " |")
lines.append("| 最大回撤 | 全样本 " + "；".join(f"{s} {f4(full[s]['dd'])}" for s in STRATS) + " |")
lines.append(f"| 两段 | 段1形成日<{SEG_SPLIT.date()}（{full['S1_eq']['seg1_w']}周）/段2≥{SEG_SPLIT.date()}（{full['S1_eq']['seg2_w']}周），段内周净收益连乘（段2不含初始建仓成本）；"
             + "；".join(f"{s} {f4(full[s]['seg1'])}/{f4(full[s]['seg2'])}" for s in STRATS)
             + "（数据始2023-12，无2021-23段） |")
lines.append("| 逐年 | " + "；".join(
    f"{s} " + " ".join(f"{y}:{f4(v)}" for y, v in full[s]["yearly"].items()) for s in STRATS)
    + "（按形成年连乘） |")
lines.append("| 按周t | 全样本周净收益t（描述，非显著性判定）：" + "；".join(
    f"{s} {full[s]['t']:.3f}" for s in STRATS) + " |")
lines.append("| 对照组差值t | N/A（极端段仅3段，不做差值显著性；S1等权为对照，差值见下表当周/累计列） |")
lines.append("| 滚动样本外 | N/A（极端周事后定位的压力描述，非样本外验证） |")
lines.append(f"| 结论一句 | {concl} |")
lines.append("")
lines.append("可复跑：`python3 ~/workspace/helper_4815/run.py > ~/workspace/helper_4815/output.txt 2>&1`（脚本同时重写本report.md）\n")
lines.append("## 定位方法（先等权周收益定极端周）\n")
lines.append("- 用S1等权周**毛**收益定位：收益周周一所属月份内，2024-01取最小周、2024-09取最大周、2025-04取最小周。")
lines.append("- 2024-01口径含1/29周（收益至2/2）——该轮急跌最重一周落在跨月周；若按收益周最后交易日所属月取，2024-01最差周仅为1/15周，漏掉主跌段，故用周一口径并在此明示。候选周全表见output.txt的LOCATE段。")
lines.append(f"- 预热限制：20日特征使首个形成日为{formations[0][1].date()}、首个收益周为{s1.iloc[0]['ret_monday'].date()}周，2024-01候选不含1/1、1/8两周（未纳入定位）。")
for ym, kind, label, idx in episodes:
    r = stress[(ym, "S1_eq")]
    lines.append(f"- {ym} {label}极端周：收益周 {r['ret_monday'].date()}..{r['ret_lastday'].date()}"
                 f"（形成日 {r['form_date'].date()} 收盘），S1毛收益 {pct(r['wk0_gross'])}、净@0.5% {pct(r['wk0_net'])}。")
lines.append("")
lines.append("## 定义（透明近似）\n")
lines.append("- S1 周频主板等权：形成日全池等权。S2 低换手冷门池：isST=0、close≥3、20日均换手（形成日往前20行均值）≤当周合格池20%分位。S3 反转：5日收益（close/5行前close−1）≤当周20%分位（跌幅最大五分位），无ST/价格过滤。")
lines.append("- 当周=极端收益周（组合为上周末形成）；随后4周=其后连续4个收益周（每周再平衡）；累计=周净收益连乘−1。成本0.5%主报，拖累含当周形成时的再平衡成交。")
lines.append("- 收益：收益周最后有行收盘/形成收盘−1；收益周整周无行者该周不计入均值。未计退市残值、停牌不可卖、涨跌停封板，极端周可执行性未核实，数字为篮子账面描述。")
lines.append("- T+1近似声明：同P2表。试次计数：固定3策略×3段，无参数扫描；极端周为事后定位，存在事后选择，不作预测宣称。\n")
lines.append("## 结果（@0.5%成本，数字来自output.txt）\n")
for ym, kind, label, idx in episodes:
    r0 = stress[(ym, "S1_eq")]
    lines.append(f"### {ym} {label}段：极端周 {r0['ret_monday'].date()}..{r0['ret_lastday'].date()}"
                 f"（形成 {r0['form_date'].date()}），随后4周 {r0['next4_weeks'][0]} … {r0['next4_weeks'][-1]}\n")
    lines.append("| 策略 | 当周毛 | 当周净@0.5% | 当周持仓 | 随后4周逐周净 | 随后4周累计 | 当周+随后4周累计 | 5周毛累计 | 5周累计@0.25%/1%成本 |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for s in STRATS:
        r = stress[(ym, s)]
        lines.append(f"| {s} {STRATS[s]} | {pct(r['wk0_gross'])} | {pct(r['wk0_net'])} | {r['wk0_n']} | "
                     + "、".join(pct(x) for x in r["next4_nets"])
                     + f" | {pct(r['next4_cum'])} | {pct(r['cum5'])} | {pct(r['cum5_gross'])} | "
                     f"{pct(r['cum5_cost'][0.0025])}/{pct(r['cum5_cost'][0.01])} |")
    lines.append("")
lines.append("## 解读与局限\n")
lines.append(f"- 急跌当周：2024-01段 S2 {pct(stress[(down[0],'S2_lowturn')]['wk0_net'])} vs S1 {pct(stress[(down[0],'S1_eq')]['wk0_net'])}"
             f"（差{pct(stress[(down[0],'S2_lowturn')]['wk0_net']-stress[(down[0],'S1_eq')]['wk0_net'])}）、"
             f"2025-04段 S2 {pct(stress[(down[1],'S2_lowturn')]['wk0_net'])} vs S1 {pct(stress[(down[1],'S1_eq')]['wk0_net'])}"
             f"（差{pct(stress[(down[1],'S2_lowturn')]['wk0_net']-stress[(down[1],'S1_eq')]['wk0_net'])}）；"
             f"S3反转两段当周分别为 {pct(stress[(down[0],'S3_rev5')]['wk0_net'])}、{pct(stress[(down[1],'S3_rev5')]['wk0_net'])}（上周跌幅最大五分位在急跌周的账面表现，仅此3段描述）。")
lines.append(f"- 急涨当周（2024-09段）：S2 {pct(stress[(up,'S2_lowturn')]['wk0_net'])} vs S1 {pct(stress[(up,'S1_eq')]['wk0_net'])}"
             f"（差{pct(stress[(up,'S2_lowturn')]['wk0_net']-stress[(up,'S1_eq')]['wk0_net'])}）、"
             f"S3 {pct(stress[(up,'S3_rev5')]['wk0_net'])}；随后4周累计 S1 {pct(stress[(up,'S1_eq')]['next4_cum'])}、"
             f"S2 {pct(stress[(up,'S2_lowturn')]['next4_cum'])}、S3 {pct(stress[(up,'S3_rev5')]['next4_cum'])}。")
lines.append("- 随后4周含反弹/回吐的完整路径（逐周见上表），5周累计不等于当周冲击；三段样本太少，不做显著性/过线判定，formal_pass=0。")
lines.append("- 未核实项：极端周涨跌停封板与停牌下的真实可成交价、isST缺失行对S2的影响、复权口径（文件close未核实是否复权，除权周收益可能失真）、退市残值。")
with open(os.path.join(HERE, "report.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print("WROTE report.md")
