#!/usr/bin/env python3
"""7315: 13:47盘中门核验。7297已关闭今日632窗口且无未核实留口;
本轮只核7314后有无新输入改变队列门:账本/manifest/settle干跑/
17:40写者正文/632定时文件。只读,不改账不入账不下单。"""
import csv, hashlib, json, subprocess, sys
from collections import Counter
from pathlib import Path
LEDGER = "/home/hatch/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
MANIFEST = "/home/hatch/workspace/goals/goal-4/hidden_files/helper-0557-1223/7285_task/slot62_manifest.py"
SETTLE = "/home/hatch/workspace/goals/goal-4/hidden_files/helper-0407-1223/7282_task/settle_all_v4.py"
WRITER = "/home/hatch/workspace/goals/goal-4/crons/weekly/daily-gap-fill-paper-append__weekly@Mon,Tue,Wed,Thu,Fri-17:40:00.md"
CRONS = Path("/home/hatch/workspace/goals/goal-4/crons")
checks = []
def chk(name, ok, detail=""):
    checks.append(bool(ok)); print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")
sha_before = hashlib.sha256(Path(LEDGER).read_bytes()).hexdigest()
rows = list(csv.DictReader(open(LEDGER)))
chk("账本33行全62全pending_entry入场价0",
    len(rows) == 33 and Counter(r["line"] for r in rows) == {"62": 33}
    and Counter(r["status"] for r in rows) == {"pending_entry": 33}
    and sum(1 for r in rows if r["entry_price"]) == 0)
r = subprocess.run([sys.executable, MANIFEST, "--ledger", LEDGER], capture_output=True, text=True)
summary = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {}
chk("manifest候选33入选16distinct13闭合0",
    r.returncode == 0 and summary.get("candidates") == 33 and summary.get("slots") == 16
    and summary.get("distinct_slot_codes") == 13 and summary.get("closed_slots") == 0,
    json.dumps(summary, ensure_ascii=False))
r = subprocess.run([sys.executable, SETTLE], capture_output=True, text=True)
chk("settle干跑changed_rows=18(entry_filled18/waiting15/hold0)",
    r.returncode == 0 and "changed_rows=18" in r.stdout
    and "'entry_filled_now': 18" in r.stdout and "'hold': 0" in r.stdout,
    r.stdout.strip().splitlines()[-1][:160] if r.stdout.strip() else r.stderr[:160])
writer = Path(WRITER).read_text()
chk("17:40写者正文仍旧版无settle/--apply/slot62(V7未粘)",
    "settle" not in writer and "--apply" not in writer and "slot62" not in writer)
cron_files = [p.name for p in CRONS.rglob("*.md")]
chk("goal-4 cron目录无632定时文件(20:30/09:10未排)",
    not any("632" in n for n in cron_files), f"cron_files={len(cron_files)}")
sha_after = hashlib.sha256(Path(LEDGER).read_bytes()).hexdigest()
chk("真实账sha未变", sha_before == sha_after, sha_before[:16])
print(f"TOTAL {sum(checks)}/{len(checks)}")
print("formal_pass=0")
sys.exit(0 if all(checks) else 1)
