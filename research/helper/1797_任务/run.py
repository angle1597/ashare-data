# -*- coding: utf-8 -*-
"""
1797 占比-滑点映射历史代理（只描述降级观察，不报过线）

问题: 1793 只给二维条件表, 占比->滑点映射未核实。本项用历史波动率代理估冲击量级,
与 1793 终值=2 的滑点交叉点对照。代理不是真实滑点, 不编真实滑点。

代理公式(全部为假设, 未核实):
  impact% = Y * sigma_daily% * sqrt(p_eff),  p_eff = p / f
  p = 单槽仓位 / 该股全天成交额 (1774 占比 1/3/5%)
  f = 可执行窗口成交额占全天比例 (收盘/竞价集中度), 基准 f=1, 敏感性 f=0.2/0.1
  Y = 平方根冲击律系数, 假设区间 Y in {0.3, 0.5, 1.0}, 无 A 股本样本校准, 未核实
  sigma = 历史日波动代理: 按全天成交额(万元)分桶的主板日收益标准差(见下), 非各线实际成交股波动
反解: p* = (cross_slip / (Y*sigma))^2  (f=1), 即代理冲击恰等于1793交叉滑点时的占比上限。

sigma 来源(本地实测, 硬编码输入并打印): ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
  主板3446宇宙, 2023-12-12~2026-12-11共2313238行; 过滤 isST=0, close>=3, amount>0
  (2026-12-09~11 amount留空自动剔除), prev_close>0, |ln(close/prev_close)|<=11% -> 2086395行。
  prev_close为上一交易日close推导(非官方preclose, 除权日差异未核实), 价格不复权。
  分桶为全市场同成交额量级股票日, 不是各策略实际成交样本; 期间与2021-26回测期不重合(仅2023-12起)。
上游: 1774绑定额(万元, p10/中位), 1793终值=2交叉滑点(对数线性插值)。本脚本不重跑回测、不扫阈值。
"""
import math

# ---- 输入1: 历史波动分桶 (本地3y日线实测, 见docstring口径) ----
# bucket: (amount下限万, 上限万, n, sigma_ret%, mean|ret|%, Parkinson均值%, 振幅中位%)
BUCKETS = [
    (0,     1500,  35652,  1.628, 1.118, 1.426, 2.202),
    (1500,  3500,  225811, 1.849, 1.313, 1.612, 2.411),
    (3500,  10000, 650279, 2.301, 1.607, 1.865, 2.679),
    (10000, 30000, 641721, 2.904, 2.056, 2.266, 3.205),
    (30000, None,  532932, 3.944, 2.930, 3.058, 4.365),
]
def bucket_of(wan):
    for b in BUCKETS:
        if b[0] <= wan and (b[1] is None or wan < b[1]):
            return b
    raise ValueError(wan)

# ---- 输入2: 各线绑定额(1774, 万元) + 1793终值=2交叉滑点(%) + 口径标注 ----
# combo绑定额沿1793: 50/50袖套, p10档绑恐慌袖套(2357/3槽口径的单槽额), 中位档绑冷门袖套(2619)
LINES = {
    "62single_1wan":  dict(bind=dict(p10=1169, med=2579),  cross=0.195, note="62单票复跑;交叉1793插值0.1-0.3%段"),
    "62single_10wan": dict(bind=dict(p10=1169, med=2579),  cross=0.263, note="62单票复跑10万;同绑定额"),
    "W4":             dict(bind=dict(p10=7518, med=25778), cross=0.228, note="信号重构225未核实;竞价执行f远<1未核实"),
    "62_8slot":       dict(bind=dict(p10=1292, med=2619),  cross=0.053, note="候选池代理5766未核实;交叉为估算"),
    "panic":          dict(bind=dict(p10=2357, med=8754),  cross=0.027, note="合格池代理未核实;交叉为估算"),
    "combo":          dict(bind=dict(p10=2357, med=2619),  cross=None,  note="袖套近似未核实;锚1.8793已<2无交叉点"),
}
SHARES = [0.01, 0.03, 0.05]
YS = [0.3, 0.5, 1.0]
FS = [1.0, 0.2, 0.1]

def impact(sigma_pct, p, Y, f=1.0):
    return Y * sigma_pct * math.sqrt(p / f)

print("1797 占比-滑点映射历史代理 只描述降级观察不报过线")
print("ASSUME impact%=Y*sigma%*sqrt(p/f); Y in {0.3,0.5,1.0}假设未核实; f=可执行窗口占比基准1敏感性0.2/0.1未核实; 平方根律未在本样本校准")
print("SRC sigma=本地3y主板日线按成交额分桶(2023-12-12~2026-12-08 amount非空段,isST=0,close>=3,|ret|<=11%,n=2086395); bind/cross=1774/1793已交付数字")
print("WARN sigma为同成交额量级全市场股票日,非各线实际成交; 代理冲击!=真实滑点(无盘口/价差/临时vs永久冲击分解)")
print()
print("== 历史波动分桶 (成交额万元 -> 日波动%) ==")
for lo, hi, n, sig, mabs, park, amp in BUCKETS:
    print(f"BUCKET amt_wan=[{lo},{hi}) n={n} sigma_ret%={sig} mean_abs_ret%={mabs} parkinson_mean%={park} amp_med%={amp}")
print()
print("== 各线sigma指派 (绑定额落桶) ==")
for k, d in LINES.items():
    for q in ("p10", "med"):
        b = bucket_of(d["bind"][q])
        print(f"SIGMA {k} q={q} bind_wan={d['bind'][q]} bucket=[{b[0]},{b[1]}) sigma%={b[3]} parkinson%={b[5]} cross_slip%={d['cross']} note={d['note']}")
print()
print("== 代理冲击区间 f=1 (Y=0.3~1.0, 中位绑定额sigma; 括号Y=0.5中值) vs 1793交叉点 ==")
for k, d in LINES.items():
    sig = bucket_of(d["bind"]["med"])[3]
    cells = []
    for p in SHARES:
        lo, mid, hi = impact(sig, p, 0.3), impact(sig, p, 0.5), impact(sig, p, 1.0)
        cells.append(f"p={p*100:.0f}%:[{lo:.3f},{hi:.3f}]({mid:.3f})")
    verdict = "N/A锚已<2" if d["cross"] is None else (
        "1%区间全<交叉" if impact(sig, 0.01, 1.0) < d["cross"] else
        "1%区间全>交叉" if impact(sig, 0.01, 0.3) > d["cross"] else "1%区间跨交叉")
    print(f"IMPACT {k} sigma_med%={sig} {' '.join(cells)} cross%={d['cross']} verdict1pct={verdict}")
print()
print("== 反解占比上限 p* (f=1, 代理冲击=交叉滑点; Y=0.3/0.5/1.0) ==")
for k, d in LINES.items():
    if d["cross"] is None:
        print(f"PSTAR {k} N/A 锚点已<2, 任何正冲击代理下仍<2(1793)")
        continue
    for q in ("p10", "med"):
        sig = bucket_of(d["bind"][q])[3]
        ps = [(d["cross"] / (Y * sig)) ** 2 * 100 for Y in YS]
        print(f"PSTAR {k} q={q} sigma%={sig} cross%={d['cross']} p*_pct[Y0.3/0.5/1.0]=[{ps[0]:.2f},{ps[1]:.2f},{ps[2]:.2f}]")
print()
print("== 执行集中度敏感性 (p=1%, Y=0.5, 中位sigma; f=1/0.2/0.1) ==")
for k, d in LINES.items():
    sig = bucket_of(d["bind"]["med"])[3]
    vals = [impact(sig, 0.01, 0.5, f) for f in FS]
    print(f"F_SENS {k} impact_pct[f=1/0.2/0.1]=[{vals[0]:.3f},{vals[1]:.3f},{vals[2]:.3f}] cross%={d['cross']}")
print()
print("== sigma口径敏感性 (p=1%, Y=0.5, f=1; sigma_ret vs Parkinson均值, 中位桶) ==")
for k, d in LINES.items():
    b = bucket_of(d["bind"]["med"])
    print(f"SIG_SENS {k} impact_sigma_ret%={impact(b[3],0.01,0.5):.3f} impact_parkinson%={impact(b[5],0.01,0.5):.3f} ratio={b[5]/b[3]:.3f}")
print()
print("SUMMARY 代理量级: 占比1%/f=1/Y=0.5时各线冲击约0.09-0.15%, 3%约0.16-0.25%, 5%约0.21-0.32%(中位sigma); Y=1.0翻倍, f=0.1再x3.16")
print("SUMMARY 对照交叉点: 62单票/W4交叉0.195-0.263%落在1%占比代理区间内或上沿附近(p*中值(Y=0.5,中位sigma)2.47-8.09%,见PSTAR), 8槽0.053%/恐慌0.027%远低于1%占比代理冲击下限, combo无交叉")
print("SUMMARY 全部为未核实代理(Y/f/sigma指派/平方根律均假设), 不构成真实滑点证据, 降级观察不报过线; 须纸面逐笔配对(占比,实际滑点)校准后才可用")
print("DONE")
