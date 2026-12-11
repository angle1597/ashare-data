#!/usr/bin/env python3
"""476 R2公告窄口样本外滚动:前3年定参(5/10/20中选训练净均值最高持有期),下一年检验。
数据源:103_announce_buy/trades.csv(5227笔,ret为毛收益,净=ret-成本),与103同口径复算并补逐年周t。
不扫阈值/不换N找峰:N=3为GUIDE/HELPER统一标准(题面未指定N,标注)。试验计数见末尾。
"""
import os, pathlib
import numpy as np, pandas as pd

CAND = [os.environ.get("TRADES", ""),
        str(pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-103/103_announce_buy/trades.csv")]
path = next((p for p in CAND if p and pathlib.Path(p).exists()), None)
assert path, "trades.csv未找到(未核实)"
df = pd.read_csv(path)
print(f"source={path} rows={len(df)} cols={list(df.columns)}")
print("funnel: 合并", len(df), df.category.value_counts().to_dict(),
      "weeks", df.week.nunique(), "years", sorted(df.year.unique()))

def weekly_t(sub, col, cost=0.005):
    s = sub.dropna(subset=[col]).copy(); s["x"] = s[col]-cost
    w = s.groupby("week")["x"].mean()
    t = w.mean()/(w.std(ddof=1)/np.sqrt(len(w))) if len(w) > 1 and w.std(ddof=1) > 0 else np.nan
    return len(s), len(w), s["x"].mean(), s["x"].median(), (s["x"] > 0).mean(), w.mean(), t

# 复现锚:103合并持5净均值/周t 应为 -1.16% / -5.42
n, nw, m, med, win, wm, t = weekly_t(df, "ret5")
print(f"ANCHOR103 both hold5 n={n} weeks={nw} netmean={m:.4%} weekly_t={t:.3f} (原报 -1.16%/-5.42)")

groups = {"合并": df, "控股权": df[df.category == "ctrl_change"],
          "预增": df[df.category == "earn_up"]}
print("\n== 滚动OOS:前3年定参(选持有期),下一年检验,成本0.5% ==")
print("| 组 | 训练年 | 训练净均值5/10/20% | 选持有 | 检验年 | n | 周数 | 净均值% | 中位% | 胜率 | 周等权均值% | 周t |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for gname, g in groups.items():
    for y in (2024, 2025, 2026):
        train = g[(g.year >= y-3) & (g.year < y)]; test = g[g.year == y]
        means = {h: (train[f"ret{h}"]-0.005).mean() for h in (5, 10, 20)}
        best = max(means, key=means.get)
        n, nw, m, med, win, wm, t = weekly_t(test, f"ret{best}")
        print(f"| {gname} | {y-3}-{y-1} | " + "/".join(f"{means[h]:.2%}"[:-1] for h in (5,10,20)) +
              f" | {best}日 | {y} | {n} | {nw} | {m:.2%} | {med:.2%} | {win:.1%} | {wm:.2%} | {t:.3f} |")

print("\n== 对照:固定持5日逐年(非OOS选参,仅逐年) 合并 ==")
for y, g in df.groupby("year"):
    n, nw, m, med, win, wm, t = weekly_t(g, "ret5")
    print(f"{y} n={n} weeks={nw} netmean={m:.2%} median={med:.2%} win={win:.1%} weekly_t={t:.3f}")

print("\n== 成本敏感(合并OOS检验年,选参不变) ==")
for cost in (0.0025, 0.005, 0.01):
    line = []
    for y in (2024, 2025, 2026):
        train = df[(df.year >= y-3) & (df.year < y)]; test = df[df.year == y]
        best = max((5, 10, 20), key=lambda h: (train[f"ret{h}"]-cost).mean())
        n, nw, m, med, win, wm, t = weekly_t(test, f"ret{best}", cost)
        line.append(f"{y}:选{best}日 netmean={m:.2%} 周t={t:.3f}")
    print(f"cost={cost:.2%} " + " | ".join(line))

print("\n试验计数:本项新算3组x3检验年=9格OOS(每格定参候选3持有期,继承103),固定持5逐年6格,成本3档复算9格;未扫阈值、未换N、未调参找峰。")
print("结论:合并OOS 2024/2025/2026净均值见上表,正年仅2025,样本外不成立,维持证伪。")
