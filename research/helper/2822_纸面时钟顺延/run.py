#!/usr/bin/env python3
"""2822 纸面时钟 BLOCKED 顺延敏感（诊断，不改阈值，formal_pass=0）。

基线全部解析自 2817 output.txt（不手抄进计算）：
  冷门 30 笔 plug-in 中位 444 交易日 / 1.83 年 / 约 2028-10-13
  W4 中盘 30 笔 plug-in 中位 697 交易日 / 2.88 年 / 约 2029-10-30
  两轨都到 max 中位 698 交易日 / 2.88 年（到达日约同 W4，2029-10-30）
2817 起算 2026-12-15 且假设数据畅通、未计 BLOCKED 顺延。

口径声明（本项任务指定）：
- 主情景 = 一次性累计 BLOCKED 总量 B 交易日（前置或散布于判读期均按
  信号错过、无追赶处理）：到达交易日 = 基线中位交易日 + B，
  p10/p90 同样整体平移 B。
- 顺延交易日换算自然日：自然日 ≈ B * 365.25 / 252（252 交易日/年，
  任务指定近似），四舍五入到整日，加到 2817 基线到达日上。
  注：2817 历史实测 242.4 交易日/年；若按 242.4 换算，180 交易日
  ≈271 自然日，比 252 口径多约 10 日。本项到达日用 252 口径，
  基线年数/日期沿 2817 原文不重写。
- 有效频率折减：BLOCKED 占延长后总时长的份额 share=B/(基线td+B)，
  有效成交/年 = 历史成交/年 * (1-share) = 历史 * 基线td/(基线td+B)。
  这是一次性总量的折减；若 BLOCKED 是持续占比 f（每期都挡 f），
  则有效速率 = 历史速率*(1-f)、时长乘 1/(1-f)，与本表不同，不混用。
- 错过信号量：历史速率/交易日 * B（已结算等价笔数；冷门单槽占用下
  候选日错过数不与成交 1:1，此处只报已结算等价）。
- 到期概率：沿 2817 泊松/Gamma 解析版，30 笔时间 ~ Gamma(30, rate)
  + 结算滞后（W4 +1、冷门 +10 交易日），两轨独立 P(both)=P(W4)*P(冷门)；
  期限交易日 = 年数 * 242.4（2817 历史口径，先校验复现 2817 概率），
  BLOCKED 使可用交易日减 B。概率口径与自然日换算口径分开声明。
只读 2817 output.txt，只写 stdout。
"""
import math
import re
from datetime import date, timedelta
from pathlib import Path

SRC = Path.home() / "workspace/helper2816_2820/2817_纸面时钟/output.txt"
text = SRC.read_text(encoding="utf-8")

def grab(pat, cast=float):
    m = re.search(pat, text)
    assert m, pat
    return cast(m.group(1))

# --- 解析 2817 基线 ---
tracks = {}
for key, label, lag in [("W4", "W4_MID", 1), ("COLD", "COLD62", 10)]:
    line = re.search(rf"CLOCK {label} K=30 plugin_td p10=(\d+) med=(\d+) p90=(\d+) "
                     rf"med_years=([\d.]+).*?med_date~(\d{{4}}-\d{{2}}-\d{{2}})", text)
    assert line, label
    freq = re.search(rf"FREQ {label} .*?settled_per_yr=([\d.]+) rate_per_td=([\d.]+)", text)
    assert freq, label
    tracks[key] = dict(
        p10=int(line.group(1)), med=int(line.group(2)), p90=int(line.group(3)),
        med_years=float(line.group(4)),
        med_date=date.fromisoformat(line.group(5)),
        settled_per_yr=float(freq.group(1)), rate=float(freq.group(2)), lag=lag,
    )
both_line = re.search(r"CLOCK BOTH30 max_td p10=(\d+) med=(\d+) p90=(\d+) med_years=([\d.]+)", text)
assert both_line
both = dict(p10=int(both_line.group(1)), med=int(both_line.group(2)),
            p90=int(both_line.group(3)), med_years=float(both_line.group(4)),
            med_date=tracks["W4"]["med_date"])  # 2817/任务: 两轨都到约 2029-10-30
td_per_year_hist = grab(r"td_per_year=([\d.]+)")
ref_p = {}
for y in (2, 3, 4):
    m = re.search(rf"CLOCK P\(done_by_{y}y\) W4=([\d.]+) COLD=([\d.]+) BOTH=([\d.]+)", text)
    ref_p[y] = tuple(float(m.group(i)) for i in (1, 2, 3))

assert (tracks["COLD"]["med"], tracks["COLD"]["med_years"]) == (444, 1.83)
assert (tracks["W4"]["med"], tracks["W4"]["med_years"]) == (697, 2.88)
assert both["med"] == 698

def gamma30_cdf(rate, x_td):
    """P(Gamma(shape=30, rate) <= x) = P(Poisson(rate*x) >= 30)。"""
    if x_td <= 0:
        return 0.0
    lam = rate * x_td
    # P(Pois(lam) <= 29) 用对数项求和防下溢
    terms = [math.exp(-lam + k * math.log(lam) - math.lgamma(k + 1)) for k in range(30)]
    return 1.0 - sum(terms)

def p_done(track, years, blocked):
    horizon_td = years * td_per_year_hist - blocked - track["lag"]
    return gamma30_cdf(track["rate"], horizon_td)

print("BASE2817 start=2026-12-15(数据畅通假设,未计BLOCKED) "
      f"td_per_year_hist={td_per_year_hist}")
for k in ("COLD", "W4"):
    t = tracks[k]
    print(f"BASE {k} K=30 med_td={t['med']} p10_td={t['p10']} p90_td={t['p90']} "
          f"med_years={t['med_years']:.2f} med_date~{t['med_date']} "
          f"settled_per_yr={t['settled_per_yr']:.2f} rate_per_td={t['rate']:.5f} lag_td={t['lag']}")
print(f"BASE BOTH30 med_td={both['med']} p10_td={both['p10']} p90_td={both['p90']} "
      f"med_years={both['med_years']:.2f} med_date~{both['med_date']}(约,同W4)")

# 解析概率校验 vs 2817 模拟值
for y in (2, 3, 4):
    pw, pc = p_done(tracks["W4"], y, 0), p_done(tracks["COLD"], y, 0)
    print(f"CHECK P(done_by_{y}y,B=0) analytic W4={pw:.4f} COLD={pc:.4f} BOTH={pw*pc:.4f} "
          f"| 2817sim W4={ref_p[y][0]:.4f} COLD={ref_p[y][1]:.4f} BOTH={ref_p[y][2]:.4f}")

print("CALIBRE 顺延自然日=B*365.25/252(252交易日/年,任务指定); "
      f"对照242.4口径180td={180*365.25/td_per_year_hist:.1f}自然日; "
      "概率期限td=年*242.4(2817历史口径); 一次性总量非持续占比")

SCEN = [0, 30, 90, 180]
for B in SCEN:
    cal = round(B * 365.25 / 252)
    row = {}
    for k in ("COLD", "W4"):
        t = tracks[k]
        share = B / (t["med"] + B) if B else 0.0
        row[k] = dict(
            td=t["med"] + B, date=t["med_date"] + timedelta(days=cal),
            share=share, eff=t["settled_per_yr"] * (1 - share),
            missed=t["rate"] * B,
            delay_years=B / 252,
        )
    both_date = both["med_date"] + timedelta(days=cal)
    pw3, pc3 = p_done(tracks["W4"], 3, B), p_done(tracks["COLD"], 3, B)
    pw2, pc2 = p_done(tracks["W4"], 2, B), p_done(tracks["COLD"], 2, B)
    print(f"SCEN B={B}td cal_delay={cal}d delay_years252={B/252:.4f} | "
          f"COLD td={row['COLD']['td']} date~{row['COLD']['date']} share={row['COLD']['share']:.4f} "
          f"eff_per_yr={row['COLD']['eff']:.2f} missed_settled_eq={row['COLD']['missed']:.2f} | "
          f"W4 td={row['W4']['td']} date~{row['W4']['date']} share={row['W4']['share']:.4f} "
          f"eff_per_yr={row['W4']['eff']:.2f} missed_settled_eq={row['W4']['missed']:.2f} | "
          f"BOTH td={both['med']+B} date~{both_date} | "
          f"P_by2y W4={pw2:.4f} COLD={pc2:.4f} BOTH={pw2*pc2:.4f} | "
          f"P_by3y W4={pw3:.4f} COLD={pc3:.4f} BOTH={pw3*pc3:.4f}")

# p10-p90 平移（两轨都到）
for B in SCEN:
    cal = round(B * 365.25 / 252)
    print(f"BAND BOTH30 B={B}td p10_td={both['p10']+B} med_td={both['med']+B} p90_td={both['p90']+B} "
          f"med_date~{both['med_date']+timedelta(days=cal)}")

# 持续占比对照（公式示例，非主情景）：若 BLOCKED 为持续占比 f
for f in (0.10, 0.25):
    print(f"RECUR f={f:.2f} stretch={1/(1-f):.4f} "
          f"COLD_med_td={tracks['COLD']['med']/(1-f):.0f} W4_med_td={tracks['W4']['med']/(1-f):.0f} "
          f"eff_rate_mult={1-f:.2f} (持续占比口径,勿与一次性B混用)")

print("NOTE BLOCKED实际将发生多少/何时/信号是否真错过=未核实; 情景为假设诊断; "
      "不改任何阈值/判据; 纸面only不动真钱")
print("formal_pass=0 paper=0/30")
print("DONE")
