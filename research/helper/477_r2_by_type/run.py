#!/usr/bin/env python3
"""477 R2公告类型拆分:按category(控股权/预增)及category x kind分层,
各类样本数、净均值(成本0.5%)、按周等权t;样本<30标未核实不解读。
数据源:103_announce_buy/trades.csv(5227笔,ret为毛收益,净=ret-成本),与103/476同口径。
R2已证伪:只分层描述,不调参、不挑持有期/子类型找峰,5/10/20日全报。
"""
import os, pathlib
import numpy as np, pandas as pd

CAND = [os.environ.get("TRADES", ""),
        str(pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-103/103_announce_buy/trades.csv")]
path = next((p for p in CAND if p and pathlib.Path(p).exists()), None)
assert path, "trades.csv未找到(未核实)"
df = pd.read_csv(path)
print(f"source={path} rows={len(df)} cols={list(df.columns)}")
print("funnel: 合并", len(df), "category", df.category.value_counts().to_dict(),
      "kind", df.kind.value_counts().to_dict(),
      "weeks", df.week.nunique(), "years", sorted(df.year.unique()),
      "entry", df.entry_date.min(), "..", df.entry_date.max())
print("ret缺失", df[["ret5","ret10","ret20"]].isna().sum().to_dict())

def stat(sub, col, cost=0.005):
    s = sub.dropna(subset=[col]).copy(); s["x"] = s[col]-cost
    w = s.groupby("week")["x"].mean()
    t = w.mean()/(w.std(ddof=1)/np.sqrt(len(w))) if len(w) > 1 and w.std(ddof=1) > 0 else np.nan
    return len(s), len(w), s["x"].mean(), s["x"].median(), (s["x"] > 0).mean(), w.mean(), t

# 复现锚:103/476合并持5净均值/周t 应为 -1.16% / -5.42
n, nw, m, med, win, wm, t = stat(df, "ret5")
print(f"ANCHOR both hold5 n={n} weeks={nw} netmean={m:.4%} weekly_t={t:.3f} (103/476原报 -1.16%/-5.42)")

CAT = {"ctrl_change": "控股权", "earn_up": "预增"}
KIND = {"plan": "拟变更/预案plan", "progress": "进展progress", "done": "完成done", "other": "其他other"}

def table(groups, title):
    print(f"\n== {title}(成本0.5%,净=ret-0.5%) ==")
    print("| 类型 | 持有 | n | 周数 | 净均值% | 中位% | 胜率 | 周等权均值% | 周t | 标注 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for name, g in groups:
        for h in (5, 10, 20):
            n, nw, m, med, win, wm, t = stat(g, f"ret{h}")
            flag = "样本<30未核实" if n < 30 else ""
            print(f"| {name} | {h}日 | {n} | {nw} | {m:.2%} | {med:.2%} | {win:.1%} | {wm:.2%} | {t:.3f} | {flag} |")

table([("合并", df)] + [(CAT[c], df[df.category == c]) for c in ("ctrl_change", "earn_up")],
      "主分层:公告类型category")
table([(f"{CAT[c]}-{KIND[k]}", df[(df.category == c) & (df.kind == k)])
       for c in ("ctrl_change", "earn_up") for k in ("plan", "progress", "done", "other")
       if len(df[(df.category == c) & (df.kind == k)]) > 0],
      "细分层:category x kind(公告阶段)")

print("\n== 两段与逐年:持5日净均值/周t(成本0.5%) ==")
for name, g in [("合并", df)] + [(CAT[c], df[df.category == c]) for c in ("ctrl_change", "earn_up")]:
    for lab, gg in [("2021-23", g[g.year <= 2023]), ("2024-26", g[g.year >= 2024])]:
        n, nw, m, med, win, wm, t = stat(gg, "ret5")
        print(f"{name} {lab} n={n} weeks={nw} netmean={m:.2%} weekly_t={t:.3f}")
    for y, gg in g.groupby("year"):
        n, nw, m, med, win, wm, t = stat(gg, "ret5")
        print(f"{name} {y} n={n} weeks={nw} netmean={m:.2%} median={med:.2%} win={win:.1%} weekly_t={t:.3f}")

print("\n== 成本敏感:各类型持5日净均值%/周t ==")
for cost in (0.0025, 0.005, 0.01):
    parts = []
    for name, g in [("合并", df)] + [(CAT[c], df[df.category == c]) for c in ("ctrl_change", "earn_up")]:
        n, nw, m, med, win, wm, t = stat(g, "ret5", cost)
        parts.append(f"{name} {m:.2%}/{t:.3f}")
    print(f"cost={cost:.2%} " + " | ".join(parts))

print("\n试验计数:主分层3组x3持有=9格+细分6组x3持有=18格+两段/逐年持5共24格+成本3档9格,均为既有5227笔的描述性分层;未扫阈值、未挑子类型/持有期、未调参。")
print("结论:见report.md;R2已证伪,分层只定位亏损来源,不产生新候选。")
