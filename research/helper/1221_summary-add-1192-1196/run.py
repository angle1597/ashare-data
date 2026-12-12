#!/usr/bin/env python3
"""1221: 核1192-1196五项数字与HELPER_TODO打勾行逐字一致; SUMMARY现状核对(本地快照若在)。
不改仓库SUMMARY.md,只产待合并段落(见report.md)。正式过线:无(0)。
"""
import os, re, sys

# HELPER_TODO_push.md 1192-1196 打勾结论(逐字摘录,2026-12-13 01:10)
TODO = {
1192: "左尾31笔三段合计入场-1.5085/隔夜-0.2906/离场-0.0549离场不回补(回补比-0.0305,2026三段全负),早段救援晚段消失,只描述无过线(1192_w4-lefttail-threeseg-yearly)",
1193: "上界SE下FE机械区间包络-0.1252..-0.0226(非置信区间),|FE|为保留组10日sd0.1027的0.7200倍,只描述无过线(1193_cold-eps-fe-upper-interval-vs-fwd)",
1194: "补12-11最小参数dispatch date=20261211/force=0/backfill=0,Release仍未补,验收须运行/Release/内容三层(74行),无迟到自愈防复发首选缺口回补+响亮失败,未dispatch(1194_crawl-zt-backfill-criteria)",
1195: "2022-09收回+0.0784冷门占0.7151恐慌0.2851不对称(5-7月对半),冷门收回拖累0.6237恐慌0.2737,只描述无过线(1195_eps-2022sep-recovery-leg-split)",
1196: "1187-1191五行补入SUMMARY总表84→89行,41checks数字溯源fails=0,正式过线仍0(1196_summary-add-1187-1191)",
}
# 待合并SUMMARY行中出现的关键数字(须在对应TODO行逐字出现)
NUMBERS = {
1192: ["31", "-1.5085", "-0.2906", "-0.0549", "-0.0305", "2026"],
1193: ["-0.1252", "-0.0226", "0.1027", "0.7200"],
1194: ["20261211", "force=0", "backfill=0", "74"],
1195: ["2022-09", "+0.0784", "0.7151", "0.2851", "0.6237", "0.2737"],
1196: ["84", "89", "41checks", "fails=0"],
}
DIRS = {1192:"1192_w4-lefttail-threeseg-yearly",1193:"1193_cold-eps-fe-upper-interval-vs-fwd",
1194:"1194_crawl-zt-backfill-criteria",1195:"1195_eps-2022sep-recovery-leg-split",
1196:"1196_summary-add-1187-1191"}

checks = fails = 0
for n in range(1192, 1197):
    for tok in NUMBERS[n]:
        checks += 1
        ok = tok in TODO[n]
        if not ok: fails += 1
        print(f"{n} token={tok} in_todo={ok}")
    checks += 1
    ok = DIRS[n] in TODO[n]
    if not ok: fails += 1
    print(f"{n} dir={DIRS[n]} in_todo={ok}")

# 本地TODO文件在则交叉核对摘录逐字在原文
todo_path = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-loop/HELPER_TODO_push.md")
if os.path.exists(todo_path):
    text = open(todo_path, encoding="utf-8").read()
    for n in range(1192, 1197):
        checks += 1
        ok = TODO[n] in text
        if not ok: fails += 1
        print(f"{n} excerpt_in_local_todo={ok}")
else:
    print("local_todo=absent (repo复跑时跳过,内嵌摘录自洽核对)")

# SUMMARY现状: 本地快照若在则核1192-1195未入表/数据行89/正式过线0
snap = "/tmp/SUMMARY_1221_snapshot.md"
if os.path.exists(snap):
    s = open(snap, encoding="utf-8").read()
    rows = [l for l in s.splitlines() if l.startswith("| ") and not l.startswith("| 来源")]
    print(f"summary_data_rows={len(rows)} (含P1-P5; 1196后89, 待合并+5=94)")
    for n in range(1192, 1196):
        print(f"summary_contains_{n}={str(n) in s}")
    print(f"summary_contains_1196_mention={'1196' in s} (标题/一句话提及,1196行本身待本批补入)")
    print(f"summary_formal_pass0={'正式过线候选：**0**' in s}")
else:
    print("summary_snapshot=absent (现状以report.md记录为准: sha fc067aec,89数据行,1192-1195未入表)")

print(f"checks={checks} fails={fails}")
print("formal_pass_candidates=0 (无)")
sys.exit(1 if fails else 0)
