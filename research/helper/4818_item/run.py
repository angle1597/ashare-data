#!/usr/bin/env python3
"""4818 评分板首采后交叉: 未到09:25/台账0行 -> FAIL_CLOSED, paper-empty, 不替补.
评分只作<60排除, 不作买信号. 只读本地文件, 不联网."""
import os
from datetime import datetime, time
from zoneinfo import ZoneInfo

ROOT = os.path.expanduser("~/workspace")
TODAY = "2026-12-16"
TODAY_COMPACT = "20261216"
MAX_DEPTH = 6
SKIP_DIRS = {"__pycache__", ".git", "node_modules", ".hatch-browser"}

def is_ledger_candidate(name: str) -> bool:
    n = name.lower()
    if "scoreboard" in n or "评分" in name:
        return True
    if "score" in n and ("ledger" in n or "台账" in name):
        return True
    if "score" in n and (TODAY in n or TODAY_COMPACT in n):
        return True
    return False

def main():
    now = datetime.now(ZoneInfo("Asia/Shanghai"))
    print(f"now_shanghai={now.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print(f"target_date={TODAY} cross_window=09:25")
    pre_window = now.date().isoformat() == TODAY and now.time() < time(9, 25)
    # 若系统日期已过当日, 仍以台账行数为准; 本轮预期 pre_window=1
    print(f"pre_0925_window={int(pre_window)}")

    candidates = []
    scanned_files = 0
    for dirpath, dirnames, filenames in os.walk(ROOT):
        rel = os.path.relpath(dirpath, ROOT)
        depth = 0 if rel == "." else rel.count(os.sep) + 1
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        if depth >= MAX_DEPTH:
            dirnames[:] = []
        for fn in filenames:
            scanned_files += 1
            if is_ledger_candidate(fn):
                candidates.append(os.path.join(dirpath, fn))
    candidates.sort()
    print(f"scan_root={ROOT} max_depth={MAX_DEPTH} scanned_files={scanned_files}")
    print(f"ledger_candidate_files={len(candidates)}")
    for p in candidates:
        print(f"candidate_file={p}")

    today_rows = 0
    total_rows_checked = 0
    unreadable = 0
    for p in candidates:
        # 只对文本类台账数行; 二进制/图片不计行
        if not p.lower().endswith((".csv", ".tsv", ".json", ".jsonl", ".md", ".txt")):
            continue
        try:
            with open(p, "r", encoding="utf-8", errors="strict") as f:
                for line in f:
                    total_rows_checked += 1
                    if TODAY in line or TODAY_COMPACT in line:
                        # 排除TODO/报告里提及日期的叙述行: 需同时含评分/score/<60/排除台账语境外,
                        # 真台账行应含股票代码样式6位数字; 无代码则不计为台账行
                        import re
                        if re.search(r"(?<!\d)\d{6}(?!\d)", line):
                            today_rows += 1
        except Exception as e:
            unreadable += 1
            print(f"unreadable={p} err={type(e).__name__}")
    print(f"ledger_lines_checked={total_rows_checked} unreadable_files={unreadable}")
    print(f"today_ledger_rows={today_rows}")

    # 当日候选交叉: 台账0行或未到窗 -> 不构造候选, 不替补
    funnel = {
        "today_ledger_rows": today_rows,
        "lt60_exclusion_rows": 0,      # 无台账行, 不可核实, 按0计且fail-closed
        "daily_candidates_in": 0,      # 未到09:25/无台账, 不生成
        "excluded_by_lt60": 0,
        "surviving_candidates": 0,
        "substitute_picks": 0,
    }
    for k, v in funnel.items():
        print(f"funnel.{k}={v}")

    if pre_window:
        verdict = "FAIL_CLOSED_PRE_WINDOW"
        reason = "未到09:25交叉窗(09:00-09:25首采未开始/未完成), 不用过期版, 不替补"
    elif today_rows == 0:
        verdict = "FAIL_CLOSED_ZERO_ROWS"
        reason = "09:25后今日台账0行, 无可核实数据, 不替补"
    else:
        verdict = "READY_TO_CROSS"
        reason = "台账有今日行, 需另行按<60排除交叉(本脚本不作买信号)"
    print(f"verdict={verdict}")
    print(f"reason={reason}")
    print("paper_state=paper-empty")
    print("score_role=exclusion_only_lt60_not_buy_signal")
    print("cost_0.25pct=NA_no_trades cost_0.5pct=NA_no_trades cost_1pct=NA_no_trades")
    print("two_segment=NA_no_trades control=NA_no_trades split_half=NA_no_trades")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
