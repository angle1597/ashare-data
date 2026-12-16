#!/usr/bin/env python3
"""5208: 62-pool latest candidate list per frozen (burst-day) rules, paper only.

Frozen rule (5193): main-board prefixes, PIT daily isST exclusion,
listed>=120d, price>=3, no |daily ret|>25% in prior 60d, cold quantiles
0.6/0.2/0.2, burst-day (>20 candidates) no entry, T signal -> T+1 close buy,
8 slots, hold 10d. Generating today's list therefore REQUIRES point-in-time
isST (and amount for the cold leg) on the latest signal day.

Fail-closed: if isST/amount is missing on the latest day, NO candidate list
is produced (names/reasons/limit-up-buyability are not fabricated, current
names are not used to infer ST, and a stale complete day is not passed off
as today). Output is a paper HOLD notice instead.

Reads local ~/workspace/data-3y main-board daily if present; else 未核实.
Writes candidate notice to ../候选_<latest_date>.md (override: CANDIDATE_OUT).
Record only, no tuning, no new trials, formal_pass=0.
"""
import csv, gzip, os
from collections import defaultdict

BASE = os.path.expanduser("~/workspace/data-3y")
MAIN = os.path.join(BASE, "ashare_mainboard_daily_20231212_20261211.csv.gz")
SINCE = "2026-12-01"

def main():
    print("5208 62池候选今日名单 (定稿爆发日版, 纸面, 新增试验=0)")
    print("formal_pass=0")
    if not os.path.exists(MAIN):
        print("主文件缺失: 未核实, 纸面HOLD, 不给买入名单")
        return
    nrows, isst_miss, amt_miss, price_ge3, sealed = (defaultdict(int) for _ in range(5))
    seen = set()
    with gzip.open(MAIN, "rt", newline="") as f:
        for r in csv.DictReader(f):
            d = r["date"]
            if d < SINCE or (d, r.get("symbol")) in seen:
                continue
            seen.add((d, r.get("symbol")))
            nrows[d] += 1
            if not (r.get("isST") or "").strip():
                isst_miss[d] += 1
            if not (r.get("amount") or "").strip():
                amt_miss[d] += 1
            try:
                c, p = float(r["close"]), float(r["prev_close"])
                o, h, l = float(r["open"]), float(r["high"]), float(r["low"])
            except (TypeError, ValueError):
                continue
            if c >= 3:
                price_ge3[d] += 1
            if p > 0 and o == h == l == c and c / p - 1.0 >= 0.095:
                sealed[d] += 1
    dates = sorted(nrows)
    print(f"本地日线覆盖(>={SINCE}): {dates}")
    for d in dates:
        print(f"{d}: 行数={nrows[d]} isST缺失={isst_miss[d]} amount缺失={amt_miss[d]} "
              f"价>=3={price_ge3[d]} 一字涨停封板={sealed[d]}")
    latest = dates[-1]
    complete = [d for d in dates if isst_miss[d] == 0]
    gap_days = [d for d in dates if isst_miss[d] > 0]
    print(f"最新信号日={latest} 行数={nrows[latest]} isST缺失={isst_miss[latest]} "
          f"amount缺失={amt_miss[latest]}")
    print(f"isST完整最后日={complete[-1] if complete else '未核实'}; "
          f"isST缺失日={gap_days} 合计缺失行={sum(isst_miss[d] for d in gap_days)}")
    hold = isst_miss[latest] > 0 or amt_miss[latest] > 0
    if hold:
        print("判定: 纸面HOLD (fail-closed) — 定稿规则需信号日PIT逐日isST剔除+amount冷门分位, "
              "最新日两字段全缺, 候选不可靠, 不生成名单")
        print("候选名单: 无 (未生成, 非0只; 名称/理由/是否涨停买不进均未核实, 不编)")
        print(f"环境记录(非候选可买性): {latest}全市场一字涨停封板={sealed[latest]}只, 价>=3={price_ge3[latest]}只")
        print("不用现名推ST, 不拿isST完整旧日冒充今日名单 (T+1入场时点已过, 属过期信号)")
        print("解除条件: 合规源补齐逐日isST/amount并可验证后, 按定稿规则重跑生成名单")
        body = f"""# 62池候选 {latest}（纸面）

**纸面HOLD，不给买入名单。** formal_pass=0，新增试验0，不动真钱、不下单。

- 最新信号日 {latest}：主板日线 {nrows[latest]} 行，isST 缺失 {isst_miss[latest]} 行、amount 缺失 {amt_miss[latest]} 行（2026-12-09 起缺口未补，缺失日 {', '.join(gap_days)}，合计 {sum(isst_miss[d] for d in gap_days)} 行）。
- 62 定稿（爆发日版，见 5193）需信号日 PIT 逐日 isST 剔除 + amount 冷门分位；两字段全缺，候选不可靠，fail-closed 不生成名单。名称/理由/是否涨停买不进：未核实，不编；不用现名推 ST，不拿 isST 完整最后日 {complete[-1] if complete else '未核实'} 冒充今日（T+1 入场时点已过）。
- 环境记录（非候选可买性）：{latest} 全市场一字涨停封板 {sealed[latest]} 只、价≥3 共 {price_ge3[latest]} 只。
- 62 纸面状态不变：HOLD 0/30（见 5192）。解除条件：合规源补齐逐日 isST/amount 并可验证后按定稿规则重跑。
- 明细与可复跑脚本：`research/helper/5208_task/`（report.md＋run.py＋output.txt）。
"""
    else:
        print("判定: isST/amount完整 — 本脚本只做HOLD闸门核查, 名单生成需定稿引擎全量重跑, 未核实, 不在此编名单")
        body = f"# 62池候选 {latest}（纸面）\n\nisST/amount完整，但名单须定稿引擎全量重跑生成，本文件不编名单。formal_pass=0。\n"
    out = os.environ.get("CANDIDATE_OUT") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", f"候选_{latest}.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write(body)
    print(f"候选文件已写: ../{os.path.basename(out)}")
    print("结论: 62池今日纸面HOLD不给买入名单, formal_pass=0")

if __name__ == "__main__":
    main()
