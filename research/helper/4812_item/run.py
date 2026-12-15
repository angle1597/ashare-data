#!/usr/bin/env python3
"""4812 幸存者偏差量化: 含退市代理 vs 事后剔除退市代理, 三策略周频复算.
退市代理: 代码末次有行日期 < 2026-11-01 (代理, 未核实真实退市日).
T+1近似: 周五(当周最后交易日)收盘形成, 收益=次周最后有行收盘/形成收盘-1;
非逐笔T+1可执行口径, 仅量偏差方向/量级. formal_pass=0.
成本: 0.5%/单位成交名义; 每周拖累=0.005*sum|目标权重-漂移权重| (首周建仓 sum=1).
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
PROXY_CUTOFF = pd.Timestamp("2026-11-01")
SEG_SPLIT = pd.Timestamp("2025-07-01")  # 段1形成日<此日, 段2>=此日
COST = 0.005

df = pd.read_csv(DATA, usecols=["date", "code", "close", "isST", "turnover"],
                 dtype={"code": str}, parse_dates=["date"])
df = df.dropna(subset=["close"]).sort_values(["code", "date"]).reset_index(drop=True)
assert not df.duplicated(["code", "date"]).any(), "dup code-date"

last_date = df.groupby("code")["date"].max()
proxy = set(last_date[last_date < PROXY_CUTOFF].index)
n_codes = df["code"].nunique()

# 特征 (point-in-time, 含形成日)
g = df.groupby("code", sort=False)
df["turn20"] = g["turnover"].transform(lambda s: s.rolling(20, min_periods=20).mean())
df["ret5"] = df["close"] / g["close"].shift(5) - 1.0

# 周定义: 周一为周键; 形成日=当周全局最后交易日
df["monday"] = df["date"] - pd.to_timedelta(df["date"].dt.weekday, unit="D")
week_last_day = df.groupby("monday")["date"].max()
trading_days = np.sort(df["date"].unique())
warmup_day = pd.Timestamp(trading_days[19])  # 第20个交易日, turn20/ret5可用
formations = [(m, d) for m, d in week_last_day.items() if d >= warmup_day]
formations.sort()
# 次周形成周键 (顺序上的下一周, 跳过无交易周)
next_monday = {formations[i][0]: formations[i + 1][0] for i in range(len(formations) - 1)}
formations = [(m, d) for m, d in formations if m in next_monday]

# 每代码每周最后有行收盘 (次周离场价)
wk = df.sort_values("date").groupby(["code", "monday"], sort=False)["close"].last()
wk_close = wk.to_dict()

form_dates = {d for _, d in formations}
fdf = df[df["date"].isin(form_dates)].copy()
date2monday = {d: m for m, d in formations}
fdf["fmonday"] = fdf["date"].map(date2monday)
fdf["exit_close"] = [wk_close.get((c, next_monday[m]), np.nan)
                     for c, m in zip(fdf["code"], fdf["fmonday"])]
fdf["fwd_ret"] = fdf["exit_close"] / fdf["close"] - 1.0
fdf["is_proxy"] = fdf["code"].isin(proxy)

print(f"DATA rows={len(df)} codes={n_codes} range={df['date'].min().date()}..{df['date'].max().date()}")
print(f"PROXY last_row<{PROXY_CUTOFF.date()} n={len(proxy)} share={len(proxy)/n_codes:.4f} (代理,未核实真实退市日)")
print(f"WEEKS formations={len(formations)} {formations[0][1].date()}..{formations[-1][1].date()} seg_split={SEG_SPLIT.date()}")


def select(sub: pd.DataFrame, strat: str) -> pd.DataFrame:
    """sub=单周形成行(已按口径过滤代理); 返回选中且有次周收益的行."""
    if strat == "S1_eq":
        sel = sub
    elif strat == "S2_lowturn":
        elig = sub[(sub["isST"] == 0) & (sub["close"] >= 3) & sub["turn20"].notna()]
        thr = elig["turn20"].quantile(0.20)
        sel = elig[elig["turn20"] <= thr]
    elif strat == "S3_rev5":
        elig = sub[sub["ret5"].notna()]
        thr = elig["ret5"].quantile(0.20)
        sel = elig[elig["ret5"] <= thr]
    else:
        raise ValueError(strat)
    return sel[sel["fwd_ret"].notna()]


def run(strat: str, survivor: bool, cost_rate: float = COST):
    """返回 weekly DataFrame(date, gross, drag, net, n, n_proxy)."""
    rows, prev_w = [], None  # prev_w: dict code->漂移后权重(上周末)
    for monday, fdate in formations:
        sub = fdf[fdf["fmonday"] == monday]
        if survivor:
            sub = sub[~sub["is_proxy"]]
        sel = select(sub, strat)
        codes = sel["code"].tolist()
        rets = sel["fwd_ret"].to_numpy(dtype=float)
        gross = float(rets.mean()) if len(rets) else 0.0
        w_target = {c: 1.0 / len(codes) for c in codes} if codes else {}
        if prev_w is None:
            traded = 1.0  # 首周建仓
        else:
            keys = set(w_target) | set(prev_w)
            traded = sum(abs(w_target.get(k, 0.0) - prev_w.get(k, 0.0)) for k in keys)
        drag = cost_rate * traded
        net = (1.0 + gross) * (1.0 - drag) - 1.0
        rows.append(dict(date=fdate, gross=gross, drag=drag, net=net,
                         n=len(codes), n_proxy=int(sel["is_proxy"].sum()),
                         traded=traded))
        # 漂移权重: 等权 * (1+r) / (1+gross)
        if codes:
            prev_w = {c: (1.0 / len(codes)) * (1.0 + r) / (1.0 + gross)
                      for c, r in zip(codes, rets)}
        else:
            prev_w = {}
    return pd.DataFrame(rows)


def terminal(w: pd.DataFrame, mask=None) -> float:
    r = w["net"] if mask is None else w.loc[mask, "net"]
    return float(np.prod(1.0 + r.to_numpy()))


def maxdd(w: pd.DataFrame) -> float:
    nav = np.cumprod(1.0 + w["net"].to_numpy())
    peak = np.maximum.accumulate(nav)
    return float(np.min(nav / peak - 1.0))


STRATS = {
    "S1_eq": "周频主板等权(全池)",
    "S2_lowturn": "低换手冷门池周频(isST=0,close>=3,20日均换手<=20%分位)",
    "S3_rev5": "5日跌幅最大五分位反转周频(ret5<=20%分位)",
}
results = {}
for strat, label in STRATS.items():
    inc = run(strat, survivor=False)
    sur = run(strat, survivor=True)
    seg1 = inc["date"] < SEG_SPLIT
    seg2 = ~seg1
    # 配对周对数收益差 t (survivor - incl)
    d = np.log1p(sur["net"].to_numpy()) - np.log1p(inc["net"].to_numpy())
    t_diff = float(d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))) if d.std(ddof=1) > 0 else float("nan")
    sens = {}
    for cr in (0.0025, 0.005, 0.01):
        sens[cr] = (terminal(run(strat, False, cr)), terminal(run(strat, True, cr)))
    yearly = {}
    for y in sorted(inc["date"].dt.year.unique()):
        m = inc["date"].dt.year == y
        yearly[int(y)] = (terminal(inc, m), terminal(sur, m))
    r = dict(label=label, inc=inc, sur=sur,
             term_inc=terminal(inc), term_sur=terminal(sur),
             seg1_inc=terminal(inc, seg1), seg1_sur=terminal(sur, seg1),
             seg2_inc=terminal(inc, seg2), seg2_sur=terminal(sur, seg2),
             dd_inc=maxdd(inc), dd_sur=maxdd(sur), t_diff=t_diff,
             avg_n_inc=float(inc["n"].mean()), avg_n_sur=float(sur["n"].mean()),
             avg_proxy=float(inc["n_proxy"].mean()),
             avg_traded_inc=float(inc["traded"].mean()),
             avg_traded_sur=float(sur["traded"].mean()),
             sens=sens, yearly=yearly, n_weeks=len(inc),
             seg1_weeks=int(seg1.sum()), seg2_weeks=int(seg2.sum()))
    r["diff"] = r["term_sur"] - r["term_inc"]
    r["ratio"] = r["term_sur"] / r["term_inc"]
    results[strat] = r
    print(f"\n{strat} {label}")
    print(f"  weeks={r['n_weeks']} avg_n incl={r['avg_n_inc']:.1f} sur={r['avg_n_sur']:.1f} "
          f"avg_proxy_in_incl={r['avg_proxy']:.2f} avg_traded incl={r['avg_traded_inc']:.3f} sur={r['avg_traded_sur']:.3f}")
    print(f"  TERM@0.5% incl={r['term_inc']:.4f} survivor={r['term_sur']:.4f} "
          f"diff(sur-inc)={r['diff']:+.4f} ratio={r['ratio']:.4f}")
    print(f"  SEG1(<{SEG_SPLIT.date()},w={r['seg1_weeks']}) incl={r['seg1_inc']:.4f} sur={r['seg1_sur']:.4f} "
          f"diff={r['seg1_sur']-r['seg1_inc']:+.4f} ratio={r['seg1_sur']/r['seg1_inc']:.4f}")
    print(f"  SEG2(>={SEG_SPLIT.date()},w={r['seg2_weeks']}) incl={r['seg2_inc']:.4f} sur={r['seg2_sur']:.4f} "
          f"diff={r['seg2_sur']-r['seg2_inc']:+.4f} ratio={r['seg2_sur']/r['seg2_inc']:.4f}")
    print(f"  maxDD incl={r['dd_inc']:.4f} sur={r['dd_sur']:.4f} paired_logdiff_t={t_diff:.3f}")
    for cr, (a, b) in sens.items():
        print(f"  cost={cr:.4f} term incl={a:.4f} sur={b:.4f} diff={b-a:+.4f}")
    for y, (a, b) in yearly.items():
        print(f"  year {y} incl={a:.4f} sur={b:.4f} diff={b-a:+.4f}")

print("\nFORMAL_PASS 0 (偏差量测, 非策略过线判定)")

# ---------- report.md (数字全部来自上面计算) ----------
def f4(x): return f"{x:.4f}"
def sf4(x): return f"{x:+.4f}"

lines = []
lines.append("# 4812 幸存者偏差量化：含退市代理 vs 事后剔除退市代理（三策略周频复算）\n")
lines.append("| P2固定表 | 值 |")
lines.append("|---|---|")
lines.append(f"| 样本数 | 代码{n_codes}只；退市代理{len(proxy)}只（{len(proxy)/n_codes:.2%}）；周频形成{len(formations)}周；三策略平均持仓见下表 |")
lines.append(f"| 区间 | 数据{df['date'].min().date()}..{df['date'].max().date()}；形成周{formations[0][1].date()}..{formations[-1][1].date()}（次周收益） |")
lines.append("| 宇宙/ST/退市 | 主板全池（文件口径）；退市代理=末次有行日期<2026-11-01（代理，未核实真实退市日）；幸存者口径=事后全程剔除代理代码；S2另加isST=0、close≥3（point-in-time） |")
lines.append("| 入场离场 | 当周最后交易日收盘形成、等权、次周最后有行收盘离场/再平衡；T+1近似声明：周频形成次周收益，非逐笔T+1可执行口径（形成价为收盘价、未模拟次日开盘/涨跌停/停牌不可卖） |")
sens_txt = "；".join(
    f"{s} 0.25%:{f4(results[s]['sens'][0.0025][0])}/{f4(results[s]['sens'][0.0025][1])} "
    f"0.5%:{f4(results[s]['sens'][0.005][0])}/{f4(results[s]['sens'][0.005][1])} "
    f"1%:{f4(results[s]['sens'][0.01][0])}/{f4(results[s]['sens'][0.01][1])}（含/剔）"
    for s in STRATS)
lines.append(f"| 成本0.25/0.5/1% | 每单位成交名义费率，拖累=费率×Σ\\|目标权重−漂移权重\\|（首周建仓Σ=1）；终值 {sens_txt} |")
lines.append("| 终值中位p10p90 | N/A（单路径篮子终值，非截面分布）；终值见下表 |")
lines.append("| 最大回撤 | " + "；".join(
    f"{s} 含{f4(results[s]['dd_inc'])} 剔{f4(results[s]['dd_sur'])}" for s in STRATS) + " |")
lines.append(f"| 两段 | 段1形成日<{SEG_SPLIT.date()}（{results['S1_eq']['seg1_weeks']}周）/段2≥{SEG_SPLIT.date()}（{results['S1_eq']['seg2_weeks']}周），段内周净收益连乘（段2不含初始建仓成本）；数值见下表（数据始2023-12，无2021-23段） |")
lines.append("| 逐年 | " + "；".join(
    f"{s} " + " ".join(f"{y}:{f4(a)}/{f4(b)}" for y, (a, b) in results[s]["yearly"].items())
    for s in STRATS) + "（含/剔，按形成年连乘） |")
lines.append("| 按周t | N/A（非策略显著性判定） |")
lines.append("| 对照组差值t | 配对周对数净收益差（剔−含）t：" + "；".join(
    f"{s} {results[s]['t_diff']:.3f}" for s in STRATS) + " |")
lines.append("| 滚动样本外 | N/A（偏差量测，非策略验证） |")
worst = max(STRATS, key=lambda s: abs(results[s]["ratio"] - 1))
lines.append(f"| 结论一句 | 事后剔除退市代理使三策略终值分别变动"
             + "、".join(f"{s} {sf4(results[s]['diff'])}（比值{f4(results[s]['ratio'])}）" for s in STRATS)
             + f"，偏差最大为{worst}；formal_pass=0，不报过线。 |")
lines.append("")
lines.append("可复跑：`python3 ~/workspace/helper_4812/run.py > ~/workspace/helper_4812/output.txt 2>&1`（脚本同时重写本report.md）\n")
lines.append("## 定义（透明近似）\n")
lines.append("- 退市代理：代码在文件内末次有行日期 < 2026-11-01。**代理口径，未核实真实退市日**；含停牌未复牌、代码变更、数据缺口等可能，真实退市集合未核实。")
lines.append("- 含退市口径：代理代码在有行期间正常入选；幸存者口径：事后把代理代码从全程剔除（典型幸存者偏差构造）。")
lines.append("- S1 周频主板等权：形成日全池等权。S2 低换手冷门池：isST=0、close≥3、20日均换手（形成日往前20行均值）≤当周合格池20%分位。S3 反转：5日收益（close/5行前close−1）≤当周20%分位（跌幅最大五分位），无ST/价格过滤。")
lines.append("- 收益：次周最后有行收盘/形成收盘−1；次周整周无行者该周不计入均值（两口径同规则）。退市当周以最后有行价离场、其后整周无行即退出——**未计退市后残值归零/老三板回收，终局损失未核实，故含退市口径仍可能高估、偏差为下限方向**。")
lines.append("- 成本0.5%：每单位成交名义0.5%，每周拖累=0.005×Σ|目标权重−上周漂移权重|；首周建仓Σ=1。")
lines.append("- T+1近似声明：周频形成、次周收益；形成价用收盘价，未模拟T+1次日开盘成交、涨跌停封板、停牌不可卖。数字只用于量偏差，不作可执行收益宣称。\n")
lines.append("## 结果（@0.5%成本，数字来自output.txt）\n")
lines.append("| 策略 | 平均持仓含/剔 | 含内代理均数 | 终值含 | 终值剔(幸存者) | 差值剔−含 | 比值剔/含 | 段1含/剔 | 段1差 | 段2含/剔 | 段2差 |")
lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
for s in STRATS:
    r = results[s]
    lines.append(f"| {s} {r['label']} | {r['avg_n_inc']:.1f}/{r['avg_n_sur']:.1f} | {r['avg_proxy']:.2f} | "
                 f"{f4(r['term_inc'])} | {f4(r['term_sur'])} | {sf4(r['diff'])} | {f4(r['ratio'])} | "
                 f"{f4(r['seg1_inc'])}/{f4(r['seg1_sur'])} | {sf4(r['seg1_sur']-r['seg1_inc'])} | "
                 f"{f4(r['seg2_inc'])}/{f4(r['seg2_sur'])} | {sf4(r['seg2_sur']-r['seg2_inc'])} |")
lines.append("")
lines.append("## 解读与局限\n")
lines.append(f"- 代理仅{len(proxy)}只（{len(proxy)/n_codes:.2%}）；S1含口径平均每周持代理{results['S1_eq']['avg_proxy']:.1f}只、S3 {results['S3_rev5']['avg_proxy']:.1f}只，事后剔除分别抬高终值{sf4(results['S1_eq']['diff'])}（比值{f4(results['S1_eq']['ratio'])}）、{sf4(results['S3_rev5']['diff'])}（比值{f4(results['S3_rev5']['ratio'])}），且差值集中在段1（代理股在样本前段尚全在场、事后剔除改写的前段周数最多）。")
lines.append(f"- S2差值≈0（{sf4(results['S2_lowturn']['diff'])}）：isST=0、close≥3已把绝大多数代理股挡在池外（平均每周仅{results['S2_lowturn']['avg_proxy']:.2f}只入选），该类冷门过滤本身即近似幸存者口径——偏差大小依策略选股而定，不是恒定常数。")
lines.append("- 本量测是同一策略两口径之差，不是策略有效性证据；三策略均为透明近似，未做五线/分半判定，formal_pass=0，不报过线候选。")
lines.append("- 未核实项：真实退市日与退市残值、代理中非退市原因占比、isST缺失行（文件内存在）对S2的影响、复权口径（文件close未核实是否复权，除权周收益可能失真，两口径同受影响）。")
lines.append("- 试次计数：本项固定3策略×2口径，无参数扫描。")
with open(os.path.join(HERE, "report.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print("WROTE report.md")
