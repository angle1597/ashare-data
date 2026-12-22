#!/usr/bin/env python3
"""7281: verify 17:40 writer definition is still pre-V4 and no 632 timers
exist (cron.list/view observed 2026-12-23 03:57 Asia/Shanghai), and that
WRITER_BODY_V4.md is a paste-ready replacement. Read-only; ledger untouched.
Local paths below are this VM's; repo copy is evidence, rerun on VM."""
import csv, glob, hashlib, os

H = os.path.expanduser("~")
writer = glob.glob(H + "/workspace/goals/goal-4/crons/weekly/"
                   "daily-gap-fill-paper-append__*.md")
assert len(writer) == 1, writer
body = open(writer[0], encoding="utf-8").read()
checks = []
def ck(name, cond):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name)

ck("writer_exists_1740", "17:40" in writer[0])
ck("writer_no_settle", "settle_all" not in body)
ck("writer_no_formal_append_v2", "formal_append_v2" not in body)
ck("writer_no_funnel548_producer", "funnel548_candidates" not in body)
ck("writer_old_632_append_wording",
   "重算62/548/632当日信号漏斗" in body.replace(" ", ""))
cron_files = glob.glob(H + "/workspace/goals/goal-4/crons/**/*.md",
                       recursive=True)
ck("no_632_timer_files",
   not any("632" in os.path.basename(p) for p in cron_files))
ck("no_0910_2030_timer_files",
   not any(("09:10" in p or "20:30" in p) for p in cron_files))

v4 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "WRITER_BODY_V4.md"), encoding="utf-8").read()
for token in ["formal_append_v2.py", "funnel548_candidates.py",
              "formal_append_548_632_v3.py", "settle_all_v3.py --apply",
              "runner632_schedule_v4.py", "632 在 17:40 禁追加",
              "第二遍 changed_rows=0", "REFUSE"]:
    ck("v4_has_" + token.split()[0], token in v4)
order = [v4.index(t) for t in ["formal_append_v2.py",
                               "funnel548_candidates.py",
                               "formal_append_548_632_v3.py",
                               "settle_all_v3.py --apply"]]
ck("v4_command_order", order == sorted(order))
for p in ["/home/hatch/workspace/goals/goal-4/hidden_files/helper-0327-1223/7278_task/formal_append_v2.py",
          "/home/hatch/workspace/goals/goal-4/hidden_files/helper-0337-1223/7279_task/funnel548_candidates.py",
          "/home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0227/7275_task/formal_append_548_632_v3.py",
          "/home/hatch/workspace/goals/goal-4/hidden_files/helper-0337-1223/7279_task/settle_all_v3.py",
          "/home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0227/7275_task/runner632_schedule_v4.py",
          "/home/hatch/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0117/7271_task/funnel632_provisional.py"]:
    ck("exists_" + os.path.basename(p), os.path.exists(p))

ledger = H + "/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
sha = hashlib.sha256(open(ledger, "rb").read()).hexdigest()
rows = list(csv.DictReader(open(ledger, encoding="utf-8")))
ck("ledger_33_pending_entry0",
   len(rows) == 33 and all(r["status"] == "pending_entry" for r in rows)
   and all(not r["entry_price"] for r in rows))
print(f"ledger_rows={len(rows)} sha256_12={sha[:12]}")
npass = sum(c for _, c in checks)
print(f"RESULT {npass}/{len(checks)} formal_pass=0")
raise SystemExit(0 if npass == len(checks) else 1)
