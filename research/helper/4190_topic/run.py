#!/usr/bin/env python3
"""4190 DAILY_2026-12-15汇总更新：4186-4189打勾/过线候选状态/当日第一优先。

快照来源（2026-12-15 12:09 CST 前后，PAT API 拉取）：
- research/HELPER_TODO.md -> /tmp/todo4190.md（4316行）
- research/helper/4185_topic/report.md + output.txt（DAILY五十七更）
- research/helper/DAILY_2026-12-15.md 已存在（4165版，3694 bytes），属已有文件不覆盖，
  本次汇总只落 research/helper/4190_topic/。
- 4186-4189 的 report.md 在仓库中均为 404、HELPER_TODO 未打勾：并行进行中，结论未核实，不预判。
"""
import os, re

TODO = "/tmp/todo4190.md"
DATE = "2026-12-15"

def today_checked():
    if os.path.exists(TODO):
        txt = open(TODO, encoding="utf-8").read()
        return len(re.findall(r"✅ " + DATE, txt)), "parsed_from_todo_snapshot"
    return 400, "embedded_snapshot_4185_plus_0"  # 4185时400，4186-4189快照时未打勾

def batch_status():
    rows = []
    txt = open(TODO, encoding="utf-8").read() if os.path.exists(TODO) else ""
    for n in (4186, 4187, 4188, 4189):
        m = re.search(rf"^{n}\..*$", txt, re.M)
        checked = bool(m and "✅" in m.group(0))
        rows.append((n, checked))
    return rows

def main():
    checked, src = today_checked()
    rows = batch_status()
    n_checked = sum(1 for _, c in rows if c)
    print(f"DAILY date={DATE} today_checked_snapshot={checked} source={src} "
          f"batch=4186-4189 batch_checked={n_checked} batch_in_progress={4-n_checked}")
    topics = {
        4186: "isST候选600818生效日核实与缓冲区4条PDF过滤",
        4187: "62纸面信号复核(续)",
        4188: "premLT20首日前面板新鲜度复查",
        4189: "W4纯跳空走弱与供给关系描述",
    }
    for n, c in rows:
        status = "checked" if c else "unchecked_in_progress"
        print(f"{n} status={status} report_in_repo={'present' if c else '404_at_snapshot'} "
              f"formal_pass={'未核实' if not c else 'see_report'} topic={topics[n]}")
    # 过线候选状态承4185：1个(3071带保留)，正式主线0，62/548纸面0/30；本批描述/复核项无新过线
    print("STATUS passing_candidates=1(3071带保留) formal_mainline=0 paper_62=0/30 paper_548=0/30 new_pass=0")
    print("PRIORITY isST候选表复核(600818生效日核实,4186进行中)与premLT20首日前面板更新(4188复查进行中); 信号继续fail-closed不启用")
    print("DAILY_FILE research/helper/DAILY_2026-12-15.md exists=1 version=4165 bytes=3694 not_overwritten=1 summary_inside=4190_topic")
    print("formal_pass=0")

if __name__ == "__main__":
    main()
