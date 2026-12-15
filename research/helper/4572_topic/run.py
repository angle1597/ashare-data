#!/usr/bin/env python3
"""4572 评分板<60台账12-16首采执行判定（续4567）。

规则（写死）：
- 目标采集窗：2026-12-16 09:00-09:25 Asia/Shanghai，只读采集全榜。
- 窗未开：TARGET_WINDOW_NOT_YET_OPEN，fail-closed 0行，不提前采过期版、不造数。
- 窗已过且无可核实当日数据：fail-closed 0行，过期版整日拒绝。
- 评分只作排除过滤（<60排除台账），不作买入信号。
本脚本只做时点判定+本地文件核查，不联网、不采集。
本地核查：文件名同时含目标日期与 score/评分/台账 的文件，有则报告 mtime/行数。
"""
import os
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))
TARGET_DATE = "2026-12-16"
WIN_START = datetime(2026, 12, 16, 9, 0, tzinfo=CST)
WIN_END = datetime(2026, 12, 16, 9, 25, tzinfo=CST)

def main():
    now = datetime.now(CST)
    print(f"now_cst={now.isoformat()}")
    print(f"target_date={TARGET_DATE} window={WIN_START.isoformat()}..{WIN_END.isoformat()}")
    if now < WIN_START:
        verdict = "TARGET_WINDOW_NOT_YET_OPEN"
    elif now <= WIN_END:
        verdict = "TARGET_WINDOW_OPEN_READONLY_COLLECT_REQUIRED"
    else:
        verdict = "TARGET_WINDOW_CLOSED"
    print(f"window_verdict={verdict}")

    root = os.path.expanduser("~/workspace")
    date_tokens = ("2026-12-16", "20261216", "12-16")
    score_tokens = ("score", "评分", "台账")
    scanned = 0
    date_hits = []
    score_date_hits = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", "node_modules")]
        # 跳过本任务目录，避免自引用误报
        if os.path.abspath(dirpath) == os.path.abspath(os.path.expanduser("~/workspace/4572_task")):
            continue
        for fn in filenames:
            scanned += 1
            low = fn.lower()
            if any(t in fn for t in date_tokens):
                date_hits.append(os.path.join(dirpath, fn))
                if any(t in low for t in score_tokens):
                    score_date_hits.append(os.path.join(dirpath, fn))
    print(f"funnel scanned_files={scanned}")
    print(f"funnel filename_contains_target_date={len(date_hits)}")
    print(f"funnel filename_contains_target_date_and_score={len(score_date_hits)}")
    for p in sorted(score_date_hits):
        try:
            mtime = datetime.fromtimestamp(os.path.getmtime(p), CST).isoformat()
        except OSError:
            mtime = "未核实"
        try:
            with open(p, "r", encoding="utf-8", errors="ignore") as f:
                rows = sum(1 for _ in f)
        except OSError:
            rows = "未核实"
        print(f"hit path={p} mtime_cst={mtime} rows={rows}")

    verifiable_rows = 0
    if verdict == "TARGET_WINDOW_OPEN_READONLY_COLLECT_REQUIRED" and score_date_hits:
        print("note=window open and candidate files exist; still requires in-window readonly collection + freshness verification, not done by this script")
    collected_rows = 0
    lt60_rows = 0
    print(f"verifiable_scoreboard_rows={verifiable_rows}")
    print(f"collected_rows={collected_rows}")
    print(f"lt60_ledger_rows={lt60_rows}")
    print("stale_version_policy=reject_whole_day")
    print("score_use=exclusion_filter_only_not_buy_signal")
    print("fail_closed=1")
    print("formal_pass=0")
    print(f"SUMMARY verdict={verdict} collected_rows={collected_rows} lt60_rows={lt60_rows} formal_pass=0")

if __name__ == "__main__":
    main()
