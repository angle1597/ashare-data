#!/usr/bin/env python3
"""7265: settle integration placement audit. Read-only; real ledger untouched.
Finding target: where settle must sit so burst/guard days still settle old legs."""
import ast, hashlib, os, re, sys
import pandas as pd
sys.path.insert(0, os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-loop/7263_task"))
from settle import settle, SETTLE_FIELDS

TODO = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-0007-1223/HELPER_TODO.md")
LEDGER = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
DAILY = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
CRON = os.path.expanduser("~/workspace/goals/goal-4/crons/weekly/daily-gap-fill-paper-append__weekly@Mon,Tue,Wed,Thu,Fri-17:40:00.md")
APPEND = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_append.py")
SETTLE_LOCAL = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-loop/7263_task/settle.py")

lines = open(TODO, encoding="utf-8", errors="replace").read().splitlines()
unchecked = [int(m.group(1)) for l in lines if (m := re.match(r"^(\d+)\.\s", l)) and "✅" not in l]
print(f"unchecked={unchecked} count={len(unchecked)}")

# AST: early returns inside formal_append.main (guard / burst) before append tail
tree = ast.parse(open(APPEND, encoding="utf-8").read())
main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
returns = [n.lineno for n in ast.walk(main) if isinstance(n, ast.Return)]
src = open(APPEND, encoding="utf-8").read().splitlines()
for ln in returns:
    ctx = " / ".join(s.strip() for s in src[max(0,ln-3):ln])
    print(f"formal_append early_return line={ln} context={ctx[:160]}")
print(f"formal_append settle_mentions={open(APPEND,encoding='utf-8').read().count('settle')}")
cron_txt = open(CRON, encoding="utf-8").read()
print(f"cron_body settle_mentions={cron_txt.count('settle')} formal_append_mentions={cron_txt.count('formal_append')}")
print(f"settle_local_exists={os.path.exists(SETTLE_LOCAL)} path={SETTLE_LOCAL}")

sha = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
led = pd.read_csv(LEDGER, dtype=str, keep_default_na=False)
print(f"ledger rows={len(led)} sha256={sha[:12]} status={led.status.value_counts().to_dict()} "
      f"entry_filled={(led.entry_price!='').sum()} closed={(led.status=='closed').sum()}")
print("by signal_date:", led.groupby("signal_date").size().to_dict())

daily = pd.read_csv(DAILY, dtype={"code": str}, usecols=["date", "code", "close"])
daily["code"] = daily["code"].str.zfill(6)
print(f"daily_maxdate={daily.date.max()}")

out1, stats1, holds1 = settle(led, daily)
changed1 = int((out1[SETTLE_FIELDS].values != led[SETTLE_FIELDS].values).any(axis=1).sum())
nonsettle = [c for c in led.columns if c not in SETTLE_FIELDS]
nonsettle_changed = int((out1[nonsettle].values != led[nonsettle].values).any(axis=1).sum())
out2, stats2, holds2 = settle(out1, daily)
changed2 = int((out2[SETTLE_FIELDS].values != out1[SETTLE_FIELDS].values).any(axis=1).sum())
print(f"copy_run1 stats={stats1} holds={holds1} changed_rows={changed1} nonsettle_changed={nonsettle_changed} status={out1.status.value_counts().to_dict()}")
print(f"copy_run2 stats={stats2} holds={holds2} changed_rows={changed2} status={out2.status.value_counts().to_dict()}")
assert changed1 == 18 and changed2 == 0 and nonsettle_changed == 0
assert len(returns) == 2, returns
assert hashlib.sha256(open(LEDGER, "rb").read()).hexdigest() == sha
print("real ledger untouched: OK")
print("PLACEMENT settle_must_be_unconditional_step_after_formal_append_process_not_at_main_tail formal_pass=0")
