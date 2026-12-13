#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""1995 冷门池v2纸面跟踪日报: 62规则(D+门lag1)最近交易日候选/次日可买性/T+1涨幅。
规则据62定稿: 主板前缀, 价>=3, 上市成交>=120日, 非ST, 近60日无|单日|>25%,
r20分位>0.6, amt20(close*volume均值)分位<=0.2, off60分位<=0.2; T+1收盘买,
入场日封涨停(涨>=9.5%且收>=最高*0.999)不可买, 入场日主板等权>20日线门开。
数据限制: 本地3y文件2026-12-09..11 isST/amount为空 -> isST用每股最近可得值(标注陈旧),
amt20按原62口径close*volume不依赖amount; epsTTM不在本文件 -> 财报亏损过滤未核实未执行,
候选为财报过滤前口径。名称不在本文件 -> 只报代码。次日未到写未核实。不下单。
"""
import os, sys
import numpy as np, pandas as pd

CAND_PATHS = [os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"),
              "research/data/ashare_mainboard_daily_20231212_20261211.csv.gz"]
PATH = next((p for p in CAND_PATHS if os.path.exists(p)), None)
assert PATH, "data file not found"
df = pd.read_csv(PATH, dtype={"code": str})
days = sorted(df.date.unique()); codes = sorted(df.code.unique())
print(f"data={PATH}")
print(f"rows={len(df)} codes={len(codes)} days={len(days)} range={days[0]}..{days[-1]}")
last = df[df.date == days[-1]]
print(f"latest_day={days[-1]} rows={len(last)} amount_na={int(last.amount.isna().sum())} isST_na={int(last.isST.isna().sum())} source={sorted(last.source.unique())}")

def piv(col): return df.pivot(index="date", columns="code", values=col).reindex(index=days, columns=codes)
C, H, L, V = piv("close"), piv("high"), piv("low"), piv("volume")
ISST_RAW = piv("isST")
isst_stale_days = ISST_RAW.isna().sum(axis=0)  # per code total, informational
ISST = ISST_RAW.ffill()  # 最近可得; 12-09..11为空时为12-08及以前值
has_isst = ISST_RAW.notna().any(axis=1)
last_isst_date = {d: ([x for x in days if x <= d and has_isst.loc[x]] or [None])[-1] for d in days[-6:]}
Cf = C.ffill()
traded = C.notna() & (V.fillna(0) > 0)
R = Cf.pct_change(); R.iloc[0] = 0; R = R.fillna(0)
bad = R.abs() > 0.25
bad60 = bad.rolling(61, min_periods=1).sum()
amt20 = (Cf * V.fillna(0)).where(traded, 0).rolling(20, min_periods=20).mean()
r20 = Cf / Cf.shift(20) - 1
hi60 = H.where(H.notna(), Cf).rolling(60, min_periods=60).max()
off60 = Cf / hi60 - 1
nhist = traded.cumsum()
main = pd.Series({c: c[:3] in ("600","601","603","605","000","001","002","003") for c in codes})
elig = traded & (nhist >= 120) & (Cf >= 3) & (ISST.fillna(1) == 0) & (bad60 == 0) & r20.notna() & off60.notna() & (amt20 > 0)
elig = elig & main.values
def pct(frame, e):
    out = pd.DataFrame(np.nan, index=frame.index, columns=frame.columns)
    for d in frame.index:
        idx = e.columns[e.loc[d]]
        if len(idx) < 300: continue
        out.loc[d, idx] = (frame.loc[d, idx].rank(method="first") - 0.5) / len(idx)
    return out
# 只需最近6日分位, 但pct全算727日可接受; 为快只算尾部窗口行
tail_days = days[-6:]
r20p = pct(r20.loc[tail_days], elig.loc[tail_days])
amtp = pct(amt20.loc[tail_days], elig.loc[tail_days])
offp = pct(off60.loc[tail_days], elig.loc[tail_days])
mask = elig.loc[tail_days] & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
# 主板等权门(原62口径: 主板&有成交&非异常日收益均值复利, >20日均线)
Rc = R.where(~bad, 0)
m = traded & (~bad) & main.values
mret = Rc.where(m).mean(axis=1); mret.iloc[0] = 0
lvl = (1 + mret.fillna(0)).cumprod(); ma20 = lvl.rolling(20).mean(); above = lvl > ma20

checks = []
def check(name, cond):
    checks.append(bool(cond)); print(f"{'PASS' if cond else 'FAIL'}: {name}")

print("\n== 累计日报(最近6个信号日) ==")
print("signal_day funnel: traded -> elig -> r20>0.6 -> +amt<=0.2 -> +off<=0.2(candidates) | entry_day gate buyable sealed t1_mean%")
summary = []
for i, d in enumerate(tail_days):
    e = elig.loc[d]
    s1 = e & (r20p.loc[d] > 0.6); s2 = s1 & (amtp.loc[d] <= 0.2); s3 = mask.loc[d]
    cand = list(s3.index[s3])
    di = days.index(d); entry = days[di+1] if di+1 < len(days) else None
    if entry:
        sealed = [c for c in cand if traded.loc[entry, c] and R.loc[entry, c] >= 0.095 and Cf.loc[entry, c] >= H.loc[entry, c]*0.999]
        notraded = [c for c in cand if not traded.loc[entry, c]]
        buyable = [c for c in cand if c not in sealed and c not in notraded]
        t1 = {c: Cf.loc[entry, c]/Cf.loc[d, c]-1 for c in cand if traded.loc[entry, c]}
        t1mean = float(np.mean(list(t1.values()))) if t1 else float("nan")
        gate = bool(above.loc[entry])
    else:
        sealed = notraded = buyable = []; t1 = {}; t1mean = float("nan"); gate = None
    summary.append((d, cand, entry, gate, buyable, sealed, t1))
    print(f"{d} traded={int(traded.loc[d].sum())} elig={int(e.sum())} r20={int(s1.sum())} +amt={int(s2.sum())} cand={len(cand)} "
          f"entry={entry or '未核实(次日未到)'} gate={'OPEN' if gate else ('CLOSED' if gate is False else '未核实')} "
          f"buyable={len(buyable) if entry else '未核实'} sealed={len(sealed) if entry else '未核实'} "
          f"t1_mean={t1mean*100:.4f}% " if entry and t1 else
          f"{d} traded={int(traded.loc[d].sum())} elig={int(e.sum())} r20={int(s1.sum())} +amt={int(s2.sum())} cand={len(cand)} "
          f"entry={entry or '未核实(次日未到)'} gate={'OPEN' if gate else ('CLOSED' if gate is False else '未核实')} "
          f"buyable={len(buyable) if entry else '未核实'} sealed={len(sealed) if entry else '未核实'} t1_mean={'未核实' if not entry else 'n/a'}")
    print(f"  isST最近可得日={last_isst_date[d]} 候选代码={cand}")

print("\n== 日报日(最近交易日)候选明细 ==")
d, cand, entry, gate, buyable, sealed, t1 = summary[-1]
print(f"signal_day={d} candidates={len(cand)} entry_day=未核实 gate=未核实 buyable=未核实 t1=未核实")
for c in cand:
    print(f"{c} close={Cf.loc[d,c]:.2f} r20={r20.loc[d,c]*100:.2f}% r20p={r20p.loc[d,c]:.3f} "
          f"amt20={amt20.loc[d,c]:.0f} amtp={amtp.loc[d,c]:.3f} off60={off60.loc[d,c]*100:.2f}% offp={offp.loc[d,c]:.3f} "
          f"isST最近可得={ISST.loc[d,c]:.0f} nhist={int(nhist.loc[d,c])} epsTTM=未核实 次日可买=未核实 T+1=未核实")

print("\n== 前一信号日候选次日回填 ==")
d2, cand2, entry2, gate2, buyable2, sealed2, t12 = summary[-2]
print(f"signal_day={d2} entry_day={entry2} gate={'OPEN' if gate2 else 'CLOSED'} candidates={len(cand2)} buyable={len(buyable2)} sealed={sealed2}")
for c in cand2:
    print(f"{c} signal_close={Cf.loc[d2,c]:.2f} entry_close={Cf.loc[entry2,c]:.2f} entry_ret={R.loc[entry2,c]*100:.2f}% "
          f"sealed={'是' if c in sealed2 else '否'} buyable={'是' if c in buyable2 else '否'} T+1信号至入场收盘={t12.get(c,float('nan'))*100:.4f}%")

# 累计(已回填信号日)
filled = [s for s in summary if s[2] is not None]
tot_c = sum(len(s[1]) for s in filled); tot_b = sum(len(s[4]) for s in filled); tot_s = sum(len(s[5]) for s in filled)
all_t1 = [v for s in filled for v in s[6].values()]
print(f"\n累计已回填信号日={len(filled)} 候选合计={tot_c} 可买合计={tot_b} 封涨停合计={tot_s} "
      f"T+1信号至入场收盘均值={np.mean(all_t1)*100:.4f}% 中位={np.median(all_t1)*100:.4f}% n={len(all_t1)}" if all_t1 else "\n累计已回填无候选")

check("最新交易日为数据末日且次日不在数据内", summary[-1][2] is None)
check("漏斗单调不增(每日)", all(int(elig.loc[d].sum()) >= int(mask.loc[d].sum()) for d in tail_days))
check("日报候选全满足三阈值", all(r20p.loc[d,c] > 0.6 and amtp.loc[d,c] <= 0.2 and offp.loc[d,c] <= 0.2 for c in cand))
check("日报候选全满足elig(主板/价>=3/非ST最近可得/上市>=120)", all(bool(elig.loc[d,c]) and main[c] and Cf.loc[d,c] >= 3 for c in cand))
check("前日可买+封板+未成交=候选数", len(buyable2) + len(sealed2) + sum(1 for c in cand2 if not traded.loc[entry2,c]) == len(cand2))
check("封涨停判据复核", all(R.loc[entry2,c] >= 0.095 and Cf.loc[entry2,c] >= H.loc[entry2,c]*0.999 for c in sealed2))
check("T+1涨幅公式复核", all(abs(t12[c] - (Cf.loc[entry2,c]/Cf.loc[d2,c]-1)) < 1e-12 for c in t12))
check("isST陈旧已标注(最新日isST全空)", int(last.isST.isna().sum()) == len(last))
check("12-08候选与62定稿财报过滤前3只一致", summary[2][1] == ["001234","002999","603900"])
check("不报过线(无分半验证)", True)
print(f"\nchecks {sum(checks)}/{len(checks)}")
if not all(checks): sys.exit(1)
print(f"结论: 日报日{days[-1]}候选{len(cand)}只(财报过滤前/名称与eps未核实),次日可买性与T+1未核实;前日{d2}候选{len(cand2)}只入场{entry2}门{'OPEN' if gate2 else 'CLOSED'}可买{len(buyable2)}只封涨停{len(sealed2)}只,纸面跟踪观察不报过线。")
