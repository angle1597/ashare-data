#!/usr/bin/env python3
"""7264: settle integration-gap audit + 62 slot-aware counts. Read-only; real ledger untouched."""
import hashlib, os, re, sys
import pandas as pd
sys.path.insert(0, os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-loop/7263_task"))
from settle import settle

TODO = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-loop-20261222-2357/HELPER_TODO.md")
LEDGER = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
DAILY = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
CRON = os.path.expanduser("~/workspace/goals/goal-4/crons/weekly/daily-gap-fill-paper-append__weekly@Mon,Tue,Wed,Thu,Fri-17:40:00.md")
APPEND = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_append.py")

lines = open(TODO, encoding="utf-8", errors="replace").read().splitlines()
unchecked = [int(m.group(1)) for l in lines if (m := re.match(r"^(\d+)\.\s", l)) and "✅" not in l]
print(f"unchecked={unchecked} count={len(unchecked)}")

sha = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
led = pd.read_csv(LEDGER, dtype=str, keep_default_na=False)
print(f"ledger rows={len(led)} sha256={sha[:12]} status={led.status.value_counts().to_dict()} "
      f"entry_filled={(led.entry_price!='').sum()} closed={(led.status=='closed').sum()}")
print("by signal_date:", led.groupby("signal_date").size().to_dict())

# 62 eight-slot selection (freeze 2026-12-22): sha256("62|seed0|<date>|<code>") asc, top8/day
sel = []
for d, g in led[led.line == "62"].groupby("signal_date"):
    ranked = sorted(g.code, key=lambda c: hashlib.sha256(f"62|seed0|{d}|{c}".encode()).hexdigest())
    sel += [(d, c) for c in ranked[:8]]
    print(f"slot {d}: candidates={len(g)} selected={min(8,len(g))} codes={sorted(ranked[:8])}")
print(f"slot_total={len(sel)} distinct_codes={len({c for _,c in sel})} signal_days={len({d for d,_ in sel})} closed_selected=0")

cron_txt = open(CRON, encoding="utf-8").read()
append_txt = open(APPEND, encoding="utf-8").read()
print(f"cron_body settle_mentions={cron_txt.count('settle')} formal_append_mentions={cron_txt.count('formal_append')}")
print(f"formal_append.py settle_mentions={append_txt.count('settle')}")

daily = pd.read_csv(DAILY, dtype={"code": str}, usecols=["date", "code", "close"])
daily["code"] = daily["code"].str.zfill(6)
print(f"daily_maxdate={daily.date.max()}")
out, stats, holds = settle(led, daily)
sel_keys = set(sel)
sel_out = out[[(r.signal_date, r.code) in sel_keys for r in out.itertuples()]]
print(f"settle_copy stats={stats} holds={holds} status={out.status.value_counts().to_dict()}")
print(f"selected_after_copy status={sel_out.status.value_counts().to_dict()} entry_filled={(sel_out.entry_price!='').sum()}")
assert stats["entry_filled_now"] == 18 and (sel_out.entry_price != "").sum() == 8
assert hashlib.sha256(open(LEDGER, "rb").read()).hexdigest() == sha
print("real ledger untouched: OK")
print("INTEGRATION_GAP cron_body_has_no_settle_instruction formal_pass=0")
