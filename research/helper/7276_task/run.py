#!/usr/bin/env python3
"""7276 acceptance: 17:40 writer definition vs 7269-7275 live-record chain.

Evidence: (1) writer cron definition text scan; (2) synthetic judge() calls
on the 7275 append guard (local copy; repo path
research/helper/7275_task/formal_append_548_632_v3.py) simulating what a
17:40 same-evening append does to a 632 leg vs a 548 leg; (3) real ledger
frozen check. Read-only; real ledger untouched.
"""
import datetime as dt, hashlib, importlib.util, os, sys
import pandas as pd

HOME = os.path.expanduser("~")
WRITER = f"{HOME}/workspace/goals/goal-4/crons/weekly/daily-gap-fill-paper-append__weekly@Mon,Tue,Wed,Thu,Fri-17:40:00.md"
LEDGER = f"{HOME}/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
GUARD = f"{HOME}/workspace/goals/goal-4/hidden_files/helper-loop-20261223-0227/7275_task/formal_append_548_632_v3.py"

spec = importlib.util.spec_from_file_location("append_v3", GUARD)
guard = importlib.util.module_from_spec(spec); spec.loader.exec_module(guard)

def main():
    w = open(WRITER).read()
    checks = []
    def ck(name, cond, detail=""):
        checks.append(cond); print(f"{'PASS' if cond else 'FAIL'} {name} {detail}")

    ck("writer_step2_appends_all_lines_same_evening",
       "正式纸面账只追加当日新腿" in w and "62/548/632当日信号漏斗" in w)
    ck("writer_no_settle_step", "settle_all" not in w and "settle.py" not in w)
    ck("writer_no_append_guard_ref", "formal_append_548_632" not in w)
    ck("writer_no_632_preopen_only", "preopen" not in w and "09:30前" not in w)
    ck("writer_632_funnel_evening", "ann632_daily.py --daily --funnel" in w)

    ledger = pd.read_csv(LEDGER, dtype=str, keep_default_na=False)
    sha0 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
    trade_days = ["2026-12-21", "2026-12-22"]  # daily maxdate 2026-12-22 (7266)

    # 17:40 on signal day: 632 candidate (signal=today) recorded same evening
    c632 = pd.DataFrame([{"line": "632", "signal_date": "2026-12-23", "code": "600001"}])
    new, rej = guard.judge(c632, ledger, trade_days, dt.datetime(2026, 12, 23, 17, 40))
    ck("evening_632_rejected_by_guard", len(new) == 0 and len(rej) == 1, str(rej))
    # same candidate recorded pre-open next signal day is live
    new2, rej2 = guard.judge(c632, ledger, trade_days, dt.datetime(2026, 12, 23, 9, 10))
    ck("preopen_632_accepted", len(new2) == 1 and not rej2, str(rej2))
    # 548 pubDate=today recorded 17:40 is live (entry next trading day open)
    c548 = pd.DataFrame([{"line": "548", "signal_date": "2026-12-23", "code": "600002"}])
    new3, rej3 = guard.judge(c548, ledger, trade_days, dt.datetime(2026, 12, 23, 17, 40))
    ck("evening_548_accepted", len(new3) == 1 and not rej3, str(rej3))

    sha1 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
    ck("ledger_untouched", sha0 == sha1, f"rows={len(ledger)} sha256={sha0[:12]}")
    ck("ledger_state", len(ledger) == 33 and (ledger["status"] == "pending_entry").all()
       and (ledger["entry_price"] == "").all(),
       f"lines={ledger['line'].value_counts().to_dict()}")
    print(f"RESULT {sum(checks)}/{len(checks)} formal_pass=0")
    return 0 if all(checks) else 1

if __name__ == "__main__":
    sys.exit(main())
