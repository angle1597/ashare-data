#!/usr/bin/env python3
"""1807 f分层分布: 1802的f按成交额/波动/涨停次日分层并回代冲击区间, 覆盖不足未核实.
数据源(本地试点, 仓库内无分钟数据文件): ~/workspace/helper-03-hf-intraday/hf_intraday_daily_pilot.parquet
  73只, 2021-01-04~2026-08-06, 93650股日; f=open5/tail30量占比(1802同口径).
分层: (1)成交额近似桶 day_vol*close_px/1e4万元, 1797同桶界, 配1797桶sigma;
      (2)波动: 当日|ret_cc|分档(描述性, 执行时不可知) + 前日|ret_cc|分档(事前可知);
      (3)涨停次日近似 prev_ret_cc>=9.5% (非官方判定) vs 非, 及跌停次日<=-9.5%, W4类n=18.
回代: impact%=Y*sigma%*sqrt(p/f), p=1%, Y=0.3/0.5/1.0(1797假设未核实);
  锚: 62单票1万 sigma=1.849 cross=0.195 尾盘窗; W4 sigma=2.904 cross=0.228 开盘窗.
覆盖不足: 73/3446=2.12%, 非冷门池/非各线成交股, ST/退市未核实. 只描述降级观察不报过线, 不扫阈值.
"""
import math, os
import numpy as np
import pandas as pd

PILOT = os.path.expanduser("~/workspace/helper-03-hf-intraday/hf_intraday_daily_pilot.parquet")
QS = [0.10, 0.50, 0.90]

def q3(s):
    s = pd.Series(s).dropna(); s = s[np.isfinite(s)]
    if len(s) == 0: return 0, (np.nan,)*3
    q = s.quantile(QS); return len(s), (q.iloc[0], q.iloc[1], q.iloc[2])

def imp(sigma, f, Y=0.5, p=0.01):
    return Y * sigma * math.sqrt(p / f) if f and np.isfinite(f) and f > 0 else np.nan

def stratum(tag, g, sigma_anchor, cross, win_col, win_name):
    n, (p10, p50, p90) = q3(g[win_col])
    n2, (o10, o50, o90) = q3(g["open5_vol_share"])
    n3, (t10, t50, t90) = q3(g["tail30_vol_share"])
    sig_own = g["ret_cc"].std() * 100 if g["ret_cc"].notna().sum() > 30 else np.nan
    print(f"STRAT {tag} n={n} share={n/TOT:.4f} codes={g.code.nunique()} "
          f"open5_p10/p50/p90={o10:.4f}/{o50:.4f}/{o90:.4f} tail30_p10/p50/p90={t10:.4f}/{t50:.4f}/{t90:.4f} "
          f"sigma_own%={sig_own:.3f}")
    for fq, f in [("p10", p10), ("p50", p50), ("p90", p90)]:
        print(f"  IMPACT {tag} win={win_name} f_{fq}={f:.4f} sigma_anchor={sigma_anchor} cross={cross} "
              f"Y03={imp(sigma_anchor,f,0.3):.3f} Y05={imp(sigma_anchor,f,0.5):.3f} Y10={imp(sigma_anchor,f,1.0):.3f} "
              f"vs_cross_Y05={'ABOVE' if imp(sigma_anchor,f)>cross else 'below'}")
    return n

df = pd.read_parquet(PILOT)
df["date"] = pd.to_datetime(df["date"]); df = df.sort_values(["code", "date"])
df["ret_cc"] = df.groupby("code").close_px.pct_change()
df["prev_ret_cc"] = df.groupby("code").ret_cc.shift(1)
df["prev2_ret_cc"] = df.groupby("code").ret_cc.shift(2)
df["gap"] = df.open_px / df.groupby("code").close_px.shift(1) - 1
df["amt_wan_approx"] = df.day_vol * df.close_px / 1e4
TOT = int(df.open5_vol_share.notna().sum())
print(f"PILOT rows={len(df)} codes={df.code.nunique()} dates={df.date.min().date()}~{df.date.max().date()} f_nonnull={TOT}")
n, q = q3(df.open5_vol_share); print(f"CHECK_OVERALL open5 n={n} p10/p50/p90={q[0]:.4f}/{q[1]:.4f}/{q[2]:.4f} (1802: 0.0305/0.0616/0.1254)")
n, q = q3(df.tail30_vol_share); print(f"CHECK_OVERALL tail30 n={n} p10/p50/p90={q[0]:.4f}/{q[1]:.4f}/{q[2]:.4f} (1802: 0.0866/0.1319/0.2024)")

print("== 1 成交额分层 (近似额万元, 1797桶界; 桶sigma=1797全市场同桶, 尾盘窗回代62单票1万 cross=0.195; 另以桶sigma计) ==")
bins = [0, 1500, 3500, 10000, 30000, np.inf]
labels = ["[0,1500)", "[1500,3500)", "[3500,10000)", "[10000,30000)", "[30000,inf)"]
sigma_bucket = {"[0,1500)": 1.628, "[1500,3500)": 1.849, "[3500,10000)": 2.301,
                "[10000,30000)": 2.904, "[30000,inf)": 3.944}
df["bucket"] = pd.cut(df.amt_wan_approx, bins=bins, labels=labels, right=False)
tot_b = 0
for b in labels:
    g = df[df.bucket == b]
    tot_b += stratum(f"AMT{b}", g, sigma_bucket[b], 0.195, "tail30_vol_share", "TAIL30")
print(f"CHECK_AMT_SUM n={tot_b} vs f_nonnull={TOT} diff={tot_b-TOT} (day_vol=0/额缺失行)")

print("== 2a 波动分层 当日|ret_cc| (描述性, 执行时不可知未核实; 开盘窗W4锚 sigma=2.904 cross=0.228) ==")
vb = [0, 0.01, 0.03, 0.05, 0.095, np.inf]; vl = ["[0,1%)", "[1,3%)", "[3,5%)", "[5,9.5%)", "[9.5%,inf)"]
df["vol_band"] = pd.cut(df.ret_cc.abs(), bins=vb, labels=vl, right=False)
tot_v = 0
for b in vl:
    tot_v += stratum(f"VOL_TODAY{b}", df[df.vol_band == b], 2.904, 0.228, "open5_vol_share", "OPEN5")
print(f"CHECK_VOL_TODAY_SUM n={tot_v} (首日ret_cc缺失不入层)")

print("== 2b 波动分层 前日|ret_cc| (事前可知; 开盘窗W4锚) ==")
df["prev_vol_band"] = pd.cut(df.prev_ret_cc.abs(), bins=vb, labels=vl, right=False)
tot_pv = 0
for b in vl:
    tot_pv += stratum(f"VOL_PREV{b}", df[df.prev_vol_band == b], 2.904, 0.228, "open5_vol_share", "OPEN5")
print(f"CHECK_VOL_PREV_SUM n={tot_pv}")

print("== 3 涨停次日分层 (prev_ret_cc>=9.5%近似非官方判定未核实; 开盘窗W4锚 sigma=2.904 cross=0.228) ==")
lu = df[df.prev_ret_cc >= 0.095]; nonlu = df[df.prev_ret_cc < 0.095]
ld = df[df.prev_ret_cc <= -0.095]
stratum("AFTER_LIMITUP", lu, 2.904, 0.228, "open5_vol_share", "OPEN5")
stratum("NOT_AFTER_LIMITUP", nonlu, 2.904, 0.228, "open5_vol_share", "OPEN5")
stratum("AFTER_LIMITDOWN", ld, 2.904, 0.228, "open5_vol_share", "OPEN5")
w4 = df[(df.prev_ret_cc >= 0.095) & (df.prev2_ret_cc < 0.095) & (df.gap >= -0.04) & (df.gap <= -0.03)]
stratum("W4LIKE", w4, 2.904, 0.228, "open5_vol_share", "OPEN5")
print(f"CHECK_LU_SUM lu+nonlu={int(lu.open5_vol_share.notna().sum()+nonlu.open5_vol_share.notna().sum())} vs f_nonnull={TOT} (prev缺失不入层)")

print("== 3b 涨停次日 x 成交额桶 (开盘窗W4锚; 薄层标n) ==")
for b in labels:
    stratum(f"LUxAMT{b}", lu[lu.bucket == b], 2.904, 0.228, "open5_vol_share", "OPEN5")

print("== 3c 涨停次日按当日gap分 (开盘窗W4锚) ==")
for tag, m in [("LU_GAP_LE-3%", lu.gap <= -0.03), ("LU_GAP_-3to0%", (lu.gap > -0.03) & (lu.gap <= 0)),
               ("LU_GAP_0to5%", (lu.gap > 0) & (lu.gap <= 0.05)), ("LU_GAP_GT5%", lu.gap > 0.05)]:
    stratum(tag, lu[m], 2.904, 0.228, "open5_vol_share", "OPEN5")

print("NOTE 覆盖不足未核实: 试点73/3446=2.12%, 非冷门池/非各线成交股, ST/退市口径未核实, 2026-08-07后无分钟数据; "
      "成交额为day_vol*close_px近似, 涨停为close-to-close>=9.5%近似, sigma/Y沿1797假设未校准, 代理冲击!=真实滑点; 只描述降级观察不报过线")
