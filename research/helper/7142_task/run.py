#!/usr/bin/env python3
"""7142: 548/632披露源猎取完成+632接线增量落盘入账(只读复算,不接线不改账)。
核:TODO未勾/尾部门、猎取报告关键数、632增量csv统计、manifest、548脚本、17:40 cron披露步。"""
import collections, csv, hashlib, json, pathlib, re
HOME = pathlib.Path.home()
todo = HOME / "workspace/goals/goal-4/hidden_files/helper-1647-1220/HELPER_TODO.md"
lines = todo.read_text().splitlines()
unchecked = [int(m.group(1)) for l in lines if (m := re.match(r"^(\d+)\.\s", l)) and "✅" not in l]
print(f"todo_lines={len(lines)} unchecked={unchecked}")
print("todo_tail_gate_wait_disclosure_or_1221=", any("548/632源接通" in l for l in lines[-5:]))
print("todo_mentions_disclosure_hunt=", any("disclosure-source-hunt" in l for l in lines))
rep = HOME / "workspace/proactivity/disclosure-source-hunt-2026-12-20.md"
txt = rep.read_text()
for key in ["RPT_LICO_FN_CPD", "90/90", "661/661", "2027-04", "source='em'"]:
    print(f"hunt_report_has[{key}]={key in txt}")
print(f"hunt_report_bytes={rep.stat().st_size} sha256={hashlib.sha256(txt.encode()).hexdigest()[:16]}")
dw = HOME / "workspace/goals/goal-4/hidden_files/disclosure-wiring"
rows = list(csv.DictReader(open(dw / "ann_classified_increment.csv")))
src = collections.Counter(r["source"] for r in rows)
inc_plan = [r for r in rows if r["category"] == "increase" and r["stage"] == "plan"]
pending = sum(1 for r in rows if r["signal_pending"] not in ("0", "", "False", "false"))
print(f"inc632: rows={len(rows)} announce={min(r['announce_date'] for r in rows)}..{max(r['announce_date'] for r in rows)} "
      f"sources={dict(src)} increase_plan={len(inc_plan)} signal_pending={pending}")
print("inc632_increase_plan_by_date=", dict(sorted(collections.Counter(r["announce_date"] for r in inc_plan).items())))
man = json.loads((dw / "manifest_632.json").read_text())
print(f"manifest632: updated_at={man.get('updated_at')} wired_from={man.get('wired_from')} "
      f"increment_rows={man.get('increment_rows')} calendar_max={man.get('calendar_max')}")
for f in ["ann632_daily.py", "em548_daily.py", "ann_raw_em_backfill_20261201_20261206.parquet"]:
    p = dw / f
    print(f"wiring_file[{f}] exists={p.exists()} bytes={p.stat().st_size if p.exists() else 0}")
cron = HOME / "workspace/goals/goal-4/crons/weekly/daily-gap-fill-paper-append__weekly@Mon,Tue,Wed,Thu,Fri-17:40:00.md"
ctxt = cron.read_text() if cron.exists() else ""
print(f"cron1740: exists={cron.exists()} mentions_em548={'em548' in ctxt} mentions_ann632={'ann632' in ctxt} "
      f"mentions_disclosure_step={'披露增量' in ctxt}")
print("formal_pass=0 disclosure_hunt=DONE wiring632_increment=LANDED cron_integration=UNVERIFIED formal=0/30")
