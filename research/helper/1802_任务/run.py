#!/usr/bin/env python3
"""1802 参与率 f 历史分布: 用分钟试点估开盘/尾盘时段量占比 f 区间并回代 1797 代理.
f = 可执行窗口成交量(或额)占全天比例 (1797: impact% = Y*sigma%*sqrt(p/f)).
数据源(本地, 仓库内无此数据文件, 复跑需本地试点文件+pyarrow):
  A) 试点日度汇总 73只: ~/workspace/helper-03-hf-intraday/hf_intraday_daily_pilot.parquet
     (第3项, 2021-01-04~2026-08-06, 93650股日; 只有量占比, 无全天成交额列)
  B) 原始1分钟 17只: ~/workspace/expert-lane-B/hfdata/*.parquet (含 turnover, 可算额占比)
覆盖不足明示未核实: 73/3446=2.1% 股票, 非冷门池/非各线实际成交股, 2026-08-07后无分钟数据.
不重跑回测, 不扫阈值, 不报过线.
"""
import glob, math, os
import numpy as np
import pandas as pd

PILOT = os.path.expanduser("~/workspace/helper-03-hf-intraday/hf_intraday_daily_pilot.parquet")
RAW = sorted(glob.glob(os.path.expanduser("~/workspace/expert-lane-B/hfdata/*.parquet")))
QS = [0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95]

def qline(tag, s):
    s = pd.Series(s).dropna()
    s = s[np.isfinite(s)]
    if len(s) == 0:
        print(f"{tag} n=0 未核实"); return None
    q = s.quantile(QS)
    print(f"{tag} n={len(s)} mean={s.mean():.4f} " +
          " ".join(f"p{int(k*100)}={v:.4f}" for k, v in q.items()))
    return q

print("== A 试点73只日度汇总 (量占比) ==")
df = pd.read_parquet(PILOT)
df["date"] = pd.to_datetime(df["date"]); df["year"] = df["date"].dt.year
df = df.sort_values(["code", "date"])
print(f"PILOT rows={len(df)} codes={df.code.nunique()} dates={df.date.min().date()}~{df.date.max().date()} "
      f"share_nonnull={df.open5_vol_share.notna().sum()} day_vol0={(df.day_vol==0).sum()}")
q_o5 = qline("F_OPEN5_VOL", df.open5_vol_share)
q_t30 = qline("F_TAIL30_VOL", df.tail30_vol_share)
for y, g in df.groupby("year"):
    qline(f"F_OPEN5_VOL_Y{y}", g.open5_vol_share)
    qline(f"F_TAIL30_VOL_Y{y}", g.tail30_vol_share)
# 近似全天成交额(万元)=day_vol*close_px/1e4 (试点无day_amt列, 近似未核实), 按1797分桶
df["amt_wan_approx"] = df.day_vol * df.close_px / 1e4
bins = [0, 1500, 3500, 10000, 30000, np.inf]
labels = ["[0,1500)", "[1500,3500)", "[3500,10000)", "[10000,30000)", "[30000,inf)"]
df["bucket"] = pd.cut(df.amt_wan_approx, bins=bins, labels=labels, right=False)
for b in labels:
    g = df[df.bucket == b]
    print(f"BUCKET {b} share_of_pilot={len(g)/len(df):.4f}")
    qline(f"F_OPEN5_VOL_B{b}", g.open5_vol_share)
    qline(f"F_TAIL30_VOL_B{b}", g.tail30_vol_share)
# 波动日 / 涨停次日子集 (close-to-close 近似, 非官方涨停判定, 未核实)
df["ret_cc"] = df.groupby("code").close_px.pct_change()
df["gap"] = df.open_px / df.groupby("code").close_px.shift(1) - 1
df["prev_ret_cc"] = df.groupby("code").ret_cc.shift(1)
df["prev2_ret_cc"] = df.groupby("code").ret_cc.shift(2)
qline("F_OPEN5_VOL_ABSRET_GE5", df.loc[df.ret_cc.abs() >= 0.05, "open5_vol_share"])
qline("F_TAIL30_VOL_ABSRET_GE5", df.loc[df.ret_cc.abs() >= 0.05, "tail30_vol_share"])
lu_next = df[(df.prev_ret_cc >= 0.095)]
qline("F_OPEN5_VOL_AFTER_LIMITUP_APPROX", lu_next.open5_vol_share)
w4 = df[(df.prev_ret_cc >= 0.095) & (df.prev2_ret_cc < 0.095) & (df.gap >= -0.04) & (df.gap <= -0.03)]
print(f"W4LIKE_SUBSET n={len(w4)} (昨涨停近似+前2日无+低开3-4%, 试点73只内, 未核实)")
qline("F_OPEN5_VOL_W4LIKE", w4.open5_vol_share)
qline("F_TAIL30_VOL_W4LIKE", w4.tail30_vol_share)
# 每股中位分布 (避免高频股主导)
per = df.groupby("code").agg(o5=("open5_vol_share", "median"), t30=("tail30_vol_share", "median"), n=("date", "size"))
qline("F_OPEN5_VOL_PERSTOCK_MED", per.o5)
qline("F_TAIL30_VOL_PERSTOCK_MED", per.t30)


for tag, m in [("2021_2023", df.year<=2023), ("2024_2026", df.year>=2024)]:
    qline(f"F_OPEN5_VOL_SEG{tag}", df.loc[m,"open5_vol_share"])
    qline(f"F_TAIL30_VOL_SEG{tag}", df.loc[m,"tail30_vol_share"])
print("== B 原始1分钟17只 (额占比 turnover, 2021-01-01~2026-08-06, 满日241根) ==")
windows = {  # 名称: (起始HHMM含, 结束HHMM含)
    "AUCTION_0930BAR": (930, 930), "OPEN5_0930_0934": (930, 934),
    "OPEN15_0930_0944": (930, 944), "OPEN30_0930_0959": (930, 959),
    "TAIL30_1430_1500": (1430, 1500), "TAIL10_1450_1500": (1450, 1500),
    "CLOSE_1500BAR": (1500, 1500),
}
rows = []
for f in RAW:
    d = pd.read_parquet(f, columns=["timestamp", "volume", "turnover"])
    d = d[(d.timestamp >= "2021-01-01") & (d.timestamp <= "2026-08-06 23:59")]
    d["date"] = d.timestamp.dt.normalize()
    d["hm"] = d.timestamp.dt.hour * 100 + d.timestamp.dt.minute
    g = d.groupby("date")
    day_amt = g.turnover.sum(); day_vol = g.volume.sum(); nb = g.size()
    ok = (nb == 241) & (day_amt > 0)
    rec = {"code": os.path.basename(f)[:6], "date": day_amt.index}
    for name, (a, b) in windows.items():
        w = d[(d.hm >= a) & (d.hm <= b)].groupby("date").turnover.sum()
        rec[name] = (w / day_amt).reindex(day_amt.index)
    w5v = d[(d.hm >= 930) & (d.hm <= 934)].groupby("date").volume.sum()
    rec["OPEN5_VOLSHARE"] = (w5v / day_vol).reindex(day_amt.index)
    r = pd.DataFrame(rec)[ok.values]
    rows.append(r)
    print(f"RAW {rec['code']} full_days={len(r)}")
raw = pd.concat(rows, ignore_index=True)
print(f"RAW_ALL codes={raw.code.nunique()} stock_days={len(raw)}")
raw_q = {}
for name in windows:
    raw_q[name] = qline(f"F_AMT_{name}", raw[name])
qline("F_VOL_OPEN5_RAW17", raw.OPEN5_VOLSHARE)
diff = (raw.OPEN5_0930_0934 - raw.OPEN5_VOLSHARE)
print(f"AMT_MINUS_VOL_OPEN5 mean={diff.mean():.5f} med={diff.median():.5f} p10={diff.quantile(.1):.5f} p90={diff.quantile(.9):.5f}")

print("== C 回代1797代理 impact%=Y*sigma%*sqrt(p/f), p=1% ==")
# 1797: sigma中位桶 / 交叉滑点 (62单票1万/10万, W4, 62八槽, 恐慌); f取相关窗口分位
lines = [
    ("62单票1万", 1.849, 0.195, "TAIL30", q_t30),   # t收盘买/持10日收盘卖 -> 尾盘窗
    ("62单票10万", 1.849, 0.263, "TAIL30", q_t30),
    ("W4", 2.904, 0.228, "OPEN5", q_o5),            # 竞价买; 另列0930bar
    ("62八槽", 1.849, 0.053, "TAIL30", q_t30),
    ("恐慌", 2.301, 0.027, "OPEN5", q_o5),          # 次日入场时点假设未核实, 开盘窗示意
]
for name, sig, cross, win, q in lines:
    for fq in [0.10, 0.50, 0.90]:
        f = float(q[fq])
        imp = {Y: Y * sig * math.sqrt(0.01 / f) for Y in (0.3, 0.5, 1.0)}
        print(f"BACKSUB {name} win={win} f_p{int(fq*100)}={f:.4f} sigma={sig} cross={cross} "
              f"impact_Y03={imp[0.3]:.3f} Y05={imp[0.5]:.3f} Y10={imp[1.0]:.3f} "
              f"vs_cross_Y05={'ABOVE' if imp[0.5]>cross else 'below'}")
    for Y in (0.3, 0.5, 1.0):  # f* : impact=cross 所需最小窗口占比 (p=1%)
        fstar = 0.01 * (Y * sig / cross) ** 2
        print(f"FSTAR {name} Y={Y} f_star={fstar:.4f}")
# W4 竞价单bar / 62收盘单bar (raw17额占比中位)
for name, sig, cross, win in [("W4", 2.904, 0.228, "AUCTION_0930BAR"),
                              ("62单票1万", 1.849, 0.195, "CLOSE_1500BAR")]:
    f = float(raw_q[win][0.50])
    imp = {Y: Y * sig * math.sqrt(0.01 / f) for Y in (0.3, 0.5, 1.0)}
    print(f"BACKSUB_BAR {name} win={win} f_p50={f:.4f} cross={cross} "
          f"impact_Y03={imp[0.3]:.3f} Y05={imp[0.5]:.3f} Y10={imp[1.0]:.3f}")
# 1797 原敏感性对照 f=1/0.2/0.1 在实测分布中的位置
for win, q in [("OPEN5", q_o5), ("TAIL30", q_t30)]:
    s = df.open5_vol_share if win == "OPEN5" else df.tail30_vol_share
    for f0 in (0.1, 0.2, 1.0):
        print(f"F_CDF {win} P(f<={f0})={float((s.dropna()<=f0).mean()):.4f}")

# W4类子集/涨停次日 f 回代 (n小/近似口径, 未核实)
for tag, series in [("W4LIKE", w4.open5_vol_share), ("AFTER_LIMITUP", lu_next.open5_vol_share)]:
    for fq in (0.10, 0.50, 0.90):
        f = float(series.quantile(fq))
        imp = {Y: Y * 2.904 * math.sqrt(0.01 / f) for Y in (0.3, 0.5, 1.0)}
        print(f"BACKSUB_W4SUB {tag} n={series.notna().sum()} f_p{int(fq*100)}={f:.4f} cross=0.228 "
              f"impact_Y03={imp[0.3]:.3f} Y05={imp[0.5]:.3f} Y10={imp[1.0]:.3f}")
# 低额桶(冷门量级) f 回代 62单票1万尾盘
low = df[df.bucket == "[1500,3500)"].tail30_vol_share
for fq in (0.10, 0.50, 0.90):
    f = float(low.quantile(fq))
    imp = {Y: Y * 1.849 * math.sqrt(0.01 / f) for Y in (0.3, 0.5, 1.0)}
    print(f"BACKSUB_LOWBUCKET 62单票1万 n={low.notna().sum()} f_p{int(fq*100)}={f:.4f} cross=0.195 "
          f"impact_Y03={imp[0.3]:.3f} Y05={imp[0.5]:.3f} Y10={imp[1.0]:.3f}")
print("NOTE 覆盖: 试点73/3446=2.12%股票, raw17/3446=0.49%; 非冷门池成交股, ST/退市口径未核实; "
      "2026-08-07后分钟数据不存在于此来源未核实; f为窗口总量占比, 非可成交占比(盘口深度/排队未核实)")
