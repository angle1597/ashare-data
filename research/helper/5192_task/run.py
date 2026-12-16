#!/usr/bin/env python3
"""5192: 62/548/632 paper weekly update. Record only, no tuning, no new trials.
Reads local mainboard daily (~/workspace/data-3y) if present; else prints 未核实.
Pools are HOLD 0/30 fail-closed (isST/amount gap 2026-12-09..), so no entries
were attempted: NAV=1.0, hits=0, limit-up-unbuyable=0/0 by construction.
Control: mainboard equal-weight close/prev_close mean return per day.
"""
import csv, gzip, os, statistics
from collections import defaultdict

BASE = os.path.expanduser("~/workspace/data-3y")
MAIN = os.path.join(BASE, "ashare_mainboard_daily_20231212_20261211.csv.gz")
GAP16 = os.path.join(BASE, "gap_20261216.csv")
WEEK = ["2026-12-14", "2026-12-15", "2026-12-16"]  # Mon-Wed, base Fri 2026-12-11
POOLS = ["62冷票burst-day", "548季报epsTTM负转正x低位冷票", "632中标后增持计划x低位冷票"]

def main():
    print("5192 62/548/632纸面跟踪周更 (只记录不调参, 新增试验=0)")
    print("formal_pass=0")
    rows = defaultdict(list)       # date -> list of daily returns
    isst_missing = defaultdict(int)
    nrows = defaultdict(int)
    sealed = defaultdict(int)      # open=high=low=close and >=+9.5% vs prev_close
    seen = set()  # (date,symbol) dedupe: main file may already contain gap day
    if os.path.exists(MAIN):
        with gzip.open(MAIN, "rt", newline="") as f:
            for r in csv.DictReader(f):
                d = r["date"]
                if d < "2026-12-07":
                    continue
                if (d, r.get("symbol")) in seen: continue
                seen.add((d, r.get("symbol")))
                nrows[d] += 1
                if not (r.get("isST") or "").strip():
                    isst_missing[d] += 1
                try:
                    c, p = float(r["close"]), float(r["prev_close"])
                    o, h, l = float(r["open"]), float(r["high"]), float(r["low"])
                except (TypeError, ValueError):
                    continue
                if p > 0 and c > 0:
                    rows[d].append(c / p - 1.0)
                    if o == h == l == c and c / p - 1.0 >= 0.095:
                        sealed[d] += 1
    else:
        print("主文件缺失: 未核实")
    if os.path.exists(GAP16):
        with open(GAP16, newline="") as f:
            for r in csv.DictReader(f):
                d = r["date"]
                if (d, r.get("symbol")) in seen: continue
                seen.add((d, r.get("symbol")))
                nrows[d] += 1
                isst_missing[d] += 1  # gap file has no isST column at all
                try:
                    c, p = float(r["close"]), float(r["prev_close"])
                    o, h, l = float(r["open"]), float(r["high"]), float(r["low"])
                except (TypeError, ValueError):
                    continue
                if p > 0 and c > 0:
                    rows[d].append(c / p - 1.0)
                    if o == h == l == c and c / p - 1.0 >= 0.095:
                        sealed[d] += 1
    dates = sorted(rows)
    print(f"本地日线覆盖(>=2026-12-07): {dates}")
    cum = 1.0
    for d in dates:
        rs = rows[d]
        ew = statistics.fmean(rs)
        tag = ""
        if d in WEEK:
            cum *= (1.0 + ew)
            tag = f" 本周累计等权净值={cum:.6f}"
        print(f"{d}: 行数={nrows[d]} 有效收益样本={len(rs)} isST缺失={isst_missing[d]} "
              f"主板等权日收益={ew:+.6f} 中位={statistics.median(rs):+.6f} "
              f"一字涨停封板计数={sealed[d]}{tag}")
    gap_days = [d for d in dates if isst_missing[d] > 0]
    print(f"isST缺失日: {gap_days} 合计缺失行={sum(isst_missing[d] for d in gap_days)}")
    print("三池纸面状态 (HOLD fail-closed, 本周无入场尝试):")
    for name in POOLS:
        print(f"  {name}: 纸面净值=1.0000 本周收益=+0.000000 命中数=0 成交笔数=0/30 "
              f"涨停买不进=0/0(无尝试) 与主板等权差={1.0-cum:+.6f}")
    print(f"对照: 主板等权本周(2026-12-14..16, 基准2026-12-11收盘)净值={cum:.6f} "
          f"收益={cum-1:+.6f}; 三池均空仓净值1.0000, 差={1.0-cum:+.6f} (空仓差, 非策略alpha)")
    print("结论: isST/amount缺口未补齐, 三池继续HOLD 0/30, 只记录不调参, formal_pass=0")

if __name__ == "__main__":
    main()
