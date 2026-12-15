#!/usr/bin/env python3
"""4195 DAILY_2026-12-15汇总更新：4191-4194打勾/过线候选状态/当日第一优先。

快照来源（2026-12-15 12:19 CST 前后，PAT API 拉取）：
- research/HELPER_TODO.md -> /tmp/todo4195.md（4322行，1421211 bytes）
- 承4190结论：DAILY五十八更今日打勾400（快照时4186-4189进行中、打勾时已全完成）、
  无新过线正式主线0、62/548纸面0/30，第一优先isST候选表复核与premLT20面板更新。
- 本次快照：4186-4190已打勾（12:14），今日打勾405；4191-4194未打勾、
  report.md在仓库中均为404：并行进行中，结论未核实，不预判。
- DAILY文件本身不推（协调者处理），汇总内容放本目录report.md内。
"""
import os, re

TODO = "/tmp/todo4195.md"
DATE = "2026-12-15"

def today_checked():
    if os.path.exists(TODO):
        txt = open(TODO, encoding="utf-8").read()
        return len(re.findall(r"✅ " + DATE, txt)), "parsed_from_todo_snapshot"
    return 405, "embedded_snapshot_4190_plus_5"  # 4190快照400，4186-4190已打勾

def batch_status():
    rows = []
    txt = open(TODO, encoding="utf-8").read() if os.path.exists(TODO) else ""
    for n in (4191, 4192, 4193, 4194):
        m = re.search(rf"^{n}\..*$", txt, re.M)
        checked = bool(m and "✅" in m.group(0))
        rows.append((n, checked))
    return rows

def main():
    checked, src = today_checked()
    rows = batch_status()
    n_checked = sum(1 for _, c in rows if c)
    print(f"DAILY date={DATE} today_checked_snapshot={checked} source={src} "
          f"batch=4191-4194 batch_checked={n_checked} batch_in_progress={4-n_checked}")
    topics = {
        4191: "isST候选表收尾对账",
        4192: "62纸面信号复核(续)",
        4193: "premLT20面板更新渠道核查",
        4194: "W4纯跳空2026H2各供给档周t稳健性描述",
    }
    for n, c in rows:
        status = "checked" if c else "unchecked_in_progress"
        print(f"{n} status={status} report_in_repo={'present' if c else '404_at_snapshot'} "
              f"formal_pass={'未核实' if not c else 'see_report'} topic={topics[n]}")
    # 过线候选状态承4190：1个(3071带保留)，正式主线0，62/548纸面0/30；本批描述/复核项无新过线
    print("STATUS passing_candidates=1(3071带保留) formal_mainline=0 paper_62=0/30 paper_548=0/30 new_pass=0")
    print("PRIORITY isST候选表收尾对账(4191进行中)与premLT20面板更新渠道核查(4193进行中,4188判定12-16首日HOLD); 信号继续fail-closed不启用")
    print("DAILY_FILE not_pushed=1 coordinator_handles=1 summary_inside=4195_topic")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
