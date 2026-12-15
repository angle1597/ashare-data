#!/usr/bin/env python3
"""4304 冷门池62纸面信号累计命中与回撤台账周度汇总: 只读本地可核实源, 无纸面腿不造数."""
import os, re, glob
from datetime import date, timedelta, datetime, timezone

BASE = os.path.expanduser("~/workspace/helper-work")
SRC4281 = os.path.join(BASE, "4281_topic/output.txt")
SRC4276 = os.path.join(BASE, "4276_topic/output.txt")

def read(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as f: return f.read()
    except OSError:
        return ""

def grab(text, pat, default="未核实"):
    m = re.search(pat, text)
    return m.group(1) if m else default

t4281, t4276 = read(SRC4281), read(SRC4276)
today = datetime.now(timezone(timedelta(hours=8))).date()

panel_max = grab(t4281, r"data3y max_date=([\d-]+)")
rows = grab(t4281, r"data3y max_date=[\d-]+ rows=(\d+)")
isST_missing_rows = grab(t4281, r"missing_isST_rows=(\d+)")
n_missing = grab(t4281, r"n_missing=(\d+)")
shadow = grab(t4281, r"shadow_cand=(\S+)")
formal_cand = "0" if "formal_candidates=0" in t4281 else "未核实"
gates = grab(t4281, r"gates_pass=(\d+/\d+)")
booked_entries = grab(t4281, r"booked_entries=(\d+)")
booked_exits = grab(t4281, r"booked_exits=(\d+)")
paper = grab(t4281, r"paper=(\d+/\d+)")
nav = grab(t4281, r"PAPER \d+/\d+ nav=([\d.]+)")

# 本地纸面成交台账有界搜索: helper-work 下文件名含 ledger/台账 且属62
ledger_files = []
for p in glob.glob(os.path.join(BASE, "**", "*"), recursive=True):
    b = os.path.basename(p).lower()
    if os.path.isfile(p) and ("ledger" in b or "台账" in b) and "62" in p:
        ledger_files.append(p)
ledger_files = sorted(ledger_files)

# 入账腿数只认4281 booked; 无腿则命中/回撤不可算
legs = int(booked_entries) if booked_entries.isdigit() else 0
hits = 0 if legs == 0 else "未核实"
drawdown = "未核实"  # 无腿不可算, 不以NAV=1冒充回撤0

# 周度表: 2026-12-14(周一, 面板最大日)起至本周; 未来周不预填
start = date(2026, 12, 14)
weeks = []
w = start
while w <= today:
    weeks.append((w, w + timedelta(days=6)))
    w += timedelta(days=7)
if not weeks:
    weeks = [(start, start + timedelta(days=6))]

print(f"RUN_DATE {today.isoformat()} task=4304_62_paper_weekly_ledger trial_count=1 orders=0 real_money=0 enable=0")
print(f"source_4281 exists={bool(t4281)} source_4276 exists={bool(t4276)} panel_max_date={panel_max} panel_rows={rows} isST_missing_days={n_missing} isST_missing_rows={isST_missing_rows} shadow_cand={shadow} formal_candidates={formal_cand} gates_pass={gates}")
print(f"ledger_search scope=helper-work_filenames_ledger_or_台账_and_62 ledger_files={len(ledger_files)} booked_entries={booked_entries} booked_exits={booked_exits}")
print(f"CUMULATIVE paper={paper} paper_hits={hits} booked_legs={legs} booked_exits={booked_exits} nav_reported_4281={nav} max_drawdown={drawdown} drawdown_note=无纸面腿不可算,写未核实不造数,NAV=1.0为空仓记账非回撤实测")
print("WEEKLY_TABLE week_start week_end paper_hits booked_legs status")
for ws, we in weeks:
    print(f"WEEK {ws.isoformat()} {we.isoformat()} hits={hits} legs={legs} status=HOLD")
print("COST_TIERS tier=0.2%/0.5%/1.0% paper_result=未核实 note=无纸面腿,三档成本纸面净值不可算")
print("SEGMENTS segment=前半/后半 paper_result=未核实 note=无纸面腿,两段不可分")
print("CONTROL control_group=未核实 note=无纸面腿无对照组入账,不可比")
print("HISTORY_NOTE 历史回测数字(如62爆发日变体in-sample结果)不冒充纸面命中/回撤,本表只记纸面台账")
print("FUNNEL shadow_unverified=3 -> gates_pass=0/5 -> HOLD -> formal_candidates=0 -> booked_legs=0 -> paper_hits=0 -> drawdown=未核实")
print("NOTE 解除HOLD须五门全过(见4281),满足后次一信号日起正式入账,fail-closed日不回填;滑点杀线中位单边>0.15%降级,纸面0/30无成交滑点未核实")
print("formal_pass=0")
