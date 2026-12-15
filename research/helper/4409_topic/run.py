#!/usr/bin/env python3
"""4409 W4中心格 2026-12-14起新信号逐日台账（只记真实新信号，不回补）。

冻结定义（28/44轮，本地 topic-w4-executability.md / 18w-work/44_w4_executability_prereg.md）:
  入场日 t（信号日）: t-1 涨停 (close/prev_close-1 >= 0.095) 且 t-2 未涨停,
  rp60[t-1]=(C-L60)/(H60-L60) <= 0.5 (H60/L60 = 含 t-1 的60个交易日最高High/最低Low),
  C[t-1]>=3, 主板, V[t-1]>0, O[t]/C[t-1] in [0.96,0.97] 开盘买,
  t+1 收盘卖 (收盘缺失/跌停<=-9.5% 顺延), 净收益 = exit/entry-1-0.005.
注: 任务简写"前2日无涨停"与冻结定义"t-2未涨停"按后者执行; 另报 t-2且t-3均未涨停的严格变体计数作对照, 不改主口径.
isST: data-3y 合并文件 2026-12-09起 isST 全空 (新浪段无此字段, 见 manifest).
  fail-closed: isST[t-1] 未核实者只入观察台账, 不计正式信号. formal_pass=0.
数据: ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz (已含12-14/12-15增量, 见manifest)
      + gap_20261214.csv/gap_20261215.csv 仅作行数核对, 不重复合并.
只统计信号日 t >= 2026-12-14; 不回补此前信号.
"""
import csv, gzip, os, statistics
from collections import defaultdict

BASE = os.path.expanduser("~/workspace/data-3y")
GZ = os.path.join(BASE, "ashare_mainboard_daily_20231212_20261211.csv.gz")
START = "2026-12-14"
COST = 0.005
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.txt")
REP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report.md")

def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None

# 只需 2026-09-01 起 (rp60 需60交易日 + t-3)
rows = defaultdict(dict)   # symbol -> date -> row
dates = set()
with gzip.open(GZ, "rt", newline="") as fh:
    for r in csv.DictReader(fh):
        if r["date"] < "2026-09-01":
            continue
        dates.add(r["date"])
        rows[r["symbol"]][r["date"]] = r
cal = sorted(dates)
idx = {d: i for i, d in enumerate(cal)}
latest = cal[-1]

# gap 行数核对
gap_counts = {}
for d in ("20261214", "20261215"):
    p = os.path.join(BASE, f"gap_{d}.csv")
    if os.path.exists(p):
        with open(p, newline="") as fh:
            gap_counts[d] = sum(1 for _ in csv.DictReader(fh))

def ret(row):
    c, pc = f(row["close"]), f(row["prev_close"])
    return (c / pc - 1) if (c and pc) else None

def is_lu(sym, date):
    row = rows[sym].get(date)
    if not row:
        return False
    r = ret(row)
    v = f(row["volume"])
    return r is not None and r >= 0.095 and v is not None and v > 0

def rp60(sym, date):
    i = idx[date]
    if i < 59:
        return None, 0
    hs, ls = [], []
    for d in cal[i - 59:i + 1]:
        row = rows[sym].get(d)
        if row:
            h, l = f(row["high"]), f(row["low"])
            if h is not None and l is not None:
                hs.append(h); ls.append(l)
    c = f(rows[sym][date]["close"])
    if c is None or len(hs) < 60 or max(hs) == min(ls):
        return None, len(hs)
    return (c - min(ls)) / (max(hs) - min(ls)), len(hs)

lines, ledger = [], []
lines.append(f"4409 W4中心格新信号台账 信号日>={START} 最新本地日线={latest} 交易日历(>=2026-09-01)={len(cal)}天")
lines.append(f"gap核对行数: {gap_counts} (合并文件同日行数见漏斗entry_rows; gap不重复合并)")
lines.append("定义: t-1涨停(R>=9.5%) & t-2未涨停 & rp60[t-1]<=0.5 & C[t-1]>=3 & V[t-1]>0 & O[t]/C[t-1]in[0.96,0.97]开盘买, t+1收盘卖(缺失/跌停顺延), 扣0.5%")
lines.append("isST: 2026-12-09起合并文件isST全空 -> fail-closed, 形态命中只入观察台账, 正式信号须isST[t-1]=0已核实")

for t in [d for d in cal if d >= START]:
    i = idx[t]
    t1, t2, t3 = cal[i - 1], cal[i - 2], cal[i - 3]
    funnel = dict(entry_rows=0, lu_t1=0, notlu_t2=0, price3=0, rp60=0, band=0, formal=0, strict_t2t3=0)
    for sym, bydate in rows.items():
        if t not in bydate:
            continue
        funnel["entry_rows"] += 1
        if t1 not in bydate or not is_lu(sym, t1):
            continue
        funnel["lu_t1"] += 1
        if is_lu(sym, t2):
            continue
        funnel["notlu_t2"] += 1
        c1 = f(bydate[t1]["close"])
        if c1 is None or c1 < 3:
            continue
        funnel["price3"] += 1
        rp, n60 = rp60(sym, t1)
        if rp is None or rp > 0.5:
            continue
        funnel["rp60"] += 1
        o = f(bydate[t]["open"])
        if o is None or not (0.96 <= o / c1 <= 0.97):
            continue
        funnel["band"] += 1
        if not is_lu(sym, t3):
            funnel["strict_t2t3"] += 1
        isst = bydate[t1]["isST"].strip()
        formal = (isst == "0")
        if formal:
            funnel["formal"] += 1
        # 出场: t+1 起首个收盘存在且非跌停日
        exit_date, exit_close = None, None
        for xd in cal[i + 1:]:
            xr = bydate.get(xd)
            if xr is None or f(xr["close"]) is None:
                continue
            xr_ret = ret(xr)
            if xr_ret is not None and xr_ret <= -0.095 and (f(xr["volume"]) or 0) > 0:
                continue
            exit_date, exit_close = xd, f(xr["close"])
            break
        net = (exit_close / o - 1 - COST) if exit_close is not None else None
        ledger.append(dict(t=t, sym=sym, t1=t1, c1=c1, rp=rp, open=o, ratio=o / c1,
                           isst=isst or "未核实(空)", formal=formal,
                           exit_date=exit_date, exit_close=exit_close, net=net,
                           strict=not is_lu(sym, t3)))
    lines.append(f"[{t}] t-1={t1} t-2={t2} 漏斗 entry_rows={funnel['entry_rows']} -> t-1涨停={funnel['lu_t1']} -> t-2未涨停={funnel['notlu_t2']} -> C>=3={funnel['price3']} -> rp60<=0.5={funnel['rp60']} -> 低开带[0.96,0.97]={funnel['band']} (严格t-2&t-3均未涨停={funnel['strict_t2t3']}) -> 正式(isST已核实)={funnel['formal']}")

lines.append("")
lines.append("逐笔台账 (观察层, isST未核实不计正式):")
if not ledger:
    lines.append("  (无形态命中)")
for e in ledger:
    net_s = f"{e['net']:+.4%}" if e["net"] is not None else "未核实(出场日未到/无数据)"
    lines.append(f"  信号日{e['t']} {e['sym']} 涨停日{e['t1']} C={e['c1']:.3f} rp60={e['rp']:.4f} 开盘={e['open']:.3f} 开盘比={e['ratio']:.4f} isST[t-1]={e['isst']} 正式={int(e['formal'])} 严格变体={int(e['strict'])} 出场={e['exit_date'] or '未到'} 出场收盘={e['exit_close']} 净(扣0.5%)={net_s}")

closed = [e for e in ledger if e["net"] is not None]
pending = [e for e in ledger if e["net"] is None]
formal_closed = [e for e in closed if e["formal"]]
def mean_s(xs):
    return f"{statistics.mean(xs):+.4%}" if xs else "未核实(0笔已平仓)"
lines.append("")
lines.append(f"累计(信号日>={START}, 不回补): 形态命中={len(ledger)}笔 已平仓={len(closed)}笔 待出场={len(pending)}笔 观察层已平仓净均值(扣0.5%)={mean_s([e['net'] for e in closed])}")
lines.append(f"正式层(isST已核实): 累计={sum(e['formal'] for e in ledger)}笔 已平仓={len(formal_closed)}笔 净均值={mean_s([e['net'] for e in formal_closed])}")
lines.append("formal_pass=0 (台账任务, 非过线判定; W4仍观察/paper-only, isST延段未核实)")
text = "\n".join(lines) + "\n"
print(text, end="")
with open(OUT, "w") as fh:
    fh.write(text)

# report.md
tbl = "\n".join(
    f"| {e['t']} | {e['sym']} | {e['t1']} | {e['rp']:.4f} | {e['ratio']:.4f} | {e['isst']} | {e['exit_date'] or '未到'} | "
    f"{('%+.4f%%' % (e['net']*100)) if e['net'] is not None else '未核实'} |" for e in ledger) or "| - | 无形态命中 | - | - | - | - | - | - |"
report = f"""# 4409 W4中心格 12-14起新信号逐日台账

formal_pass=0

## 一句结论
信号日 >={START} 至最新本地日线 {latest}：形态命中 {len(ledger)} 笔（已平仓 {len(closed)}、待出场 {len(pending)}），观察层已平仓净均值（扣0.5%）{mean_s([e['net'] for e in closed])}；因 2026-12-09 起 isST 全空未核实，fail-closed 后正式信号 {sum(e['formal'] for e in ledger)} 笔、正式净均值{mean_s([e['net'] for e in formal_closed])}，只记真实新信号不回补。

## 口径
- 冻结定义（28/44轮，`topic-w4-executability.md`、`18w-work/44_w4_executability_prereg.md`）：入场/信号日 t，t-1 涨停（close/prev_close-1≥9.5%）且 t-2 未涨停，rp60[t-1]=(C-L60)/(H60-L60)≤0.5（60交易日含 t-1），C[t-1]≥3、V[t-1]>0、主板，O[t]/C[t-1]∈[0.96,0.97] 开盘买，t+1 收盘卖（缺失/跌停≤-9.5%顺延），净收益扣 0.5%。
- 任务简写「前2日无涨停」与冻结定义「t-2未涨停」不一致时按冻结定义执行；严格变体（t-2 且 t-3 均未涨停）计数见 output.txt 漏斗，不改主口径、不扫阈值。
- 数据：`~/workspace/data-3y/` 合并日线（manifest 增量至 {latest}，gap_20261214/15 仅核对行数不重复合并）；prev_close 为上一交易日 close、非官方 preclose，除权日差异未核实。
- isST：合并文件 2026-12-09 起 isST 全空（新浪段无字段）→ 未核实，fail-closed：形态命中只入观察台账，不计正式信号，不用旧值冒充。

## 逐日漏斗与台账
见 output.txt（每信号日 entry→涨停→t-2未涨停→价≥3→rp60→低开带→正式 全漏斗）。

| 信号日 | 代码 | 涨停日 | rp60 | 开盘比 | isST[t-1] | 出场日 | 净收益(扣0.5%) |
|---|---|---|---|---|---|---|---|
{tbl}

## 累计
- 形态命中 {len(ledger)} 笔 / 已平仓 {len(closed)} 笔 / 待出场 {len(pending)} 笔；观察层已平仓净均值 {mean_s([e['net'] for e in closed])}。
- 正式层（isST 已核实）{sum(e['formal'] for e in ledger)} 笔，净均值 {mean_s([e['net'] for e in formal_closed])}。
- 待出场笔的净收益未核实（出场日数据未到），不造数；后续逐日续记时以真实出场收盘结算，不回补 {START} 前信号。

## 未核实 / 边界
- isST 延段（12-09起）未核实 → 本期形态层本身亦为 0；即便有形态命中，isST 未核实也会使正式层为 0，二者不可混读。
- 官方 preclose 缺失、竞价可执行性/滑点未核实；纸面台账，不动真钱、不下单。
- 本项为台账非策略判定，formal_pass=0，不报过线候选。
"""
with open(REP, "w") as fh:
    fh.write(report)
