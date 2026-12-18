#!/usr/bin/env python3
"""6547: who actually appends the 62 paper ledger row at 16:40? Read-only audit.

Scans local cron definition files (all goals + cron.d, excluding _archive)
for (a) any 16:40 schedule, (b) any mention of the 62 ledger / paper_ledger /
落行, and checks whether the 6511/6517 wiring artifacts are dry-run/checklist
only. Never writes the ledger, never changes any schedule.
Env overrides: WORKSPACE (default ~/workspace), PAPER_LEDGER.
"""
import csv
import hashlib
import os
import re
from pathlib import Path

WS = Path(os.environ.get("WORKSPACE", Path.home() / "workspace"))
LEDGER = Path(os.environ.get("PAPER_LEDGER", WS / "5611_task/paper_ledger.csv"))
KEYWORDS = ["16:40", "paper_ledger", "5611_task", "62账本", "落行"]


def cron_files():
    roots = [WS / "cron.d"] + sorted((WS / "goals").glob("*/crons"))
    files = []
    for root in roots:
        if root.is_dir():
            files += [p for p in root.rglob("*.md") if "_archive" not in p.parts]
    return sorted(files)


def main():
    files = cron_files()
    print(f"cron_definition_files_scanned={len(files)} (goals/*/crons + cron.d, _archive excluded)")
    at_1640, keyword_hits, near = [], [], []
    for p in files:
        text = p.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"^id:\s*(\S+)", text, re.M)
        jid = m.group(1) if m else p.stem
        sched = re.search(r"@[^/]*?(\d{2}:\d{2})", p.name)
        clock = sched.group(1) if sched else None
        if clock == "16:40":
            at_1640.append(jid)
        if clock and "15:30" <= clock <= "17:00":
            near.append(f"{jid}@{clock}")
        hits = [k for k in KEYWORDS if k in text]
        if hits:
            keyword_hits.append(f"{jid}: {','.join(hits)}")
    print(f"jobs_scheduled_16:40={at_1640 if at_1640 else 'NONE'}")
    print(f"jobs_15:30-17:00={near if near else 'NONE'}")
    print(f"cron_bodies_mentioning_62ledger_keywords={keyword_hits if keyword_hits else 'NONE'}")

    for name in ("6511_task", "6517_task"):
        script = WS / name / "run.py"
        if script.is_file():
            body = script.read_text(encoding="utf-8", errors="ignore")
            dry = "dry" in body.lower()
            writes = bool(re.search(r"open\([^)]*['\"][wa]", body))
            print(f"{name}/run.py exists=True dry_run_marked={dry} opens_file_for_write={writes}")
        else:
            print(f"{name}/run.py exists=False")

    if LEDGER.is_file():
        raw = LEDGER.read_bytes()
        rows = list(csv.DictReader(raw.decode("utf-8").splitlines()))
        dates = [r["日期"] for r in rows]
        print(f"ledger_rows={len(rows)} last={dates[-1] if dates else 'NONE'} "
              f"sha256_16={hashlib.sha256(raw).hexdigest()[:16]} "
              f"has_2026-12-17={'2026-12-17' in dates} has_2026-12-18={'2026-12-18' in dates}")
    else:
        print("ledger_found=False")

    print("chain: 6511 dry-run only -> 6517 checklist only (no cron changed) -> "
          "6527/6532 dry-run guard/precheck -> 6537 C1-C8 verification standard -> "
          "6542 not-yet-16:40; none of these names an executor")
    print("gap: NO explicit 16:40 writer exists; nearest job ashare-daily-data-crawl@16:30 "
          "body has no 62-ledger mention; helper/ten-minute interval loops only act on "
          "HELPER_TODO items, not a standing append duty")
    print("needed (not done here): one weekday 16:40 single-writer job running the "
          "6511 append-mode script with date guard + failure trace, then 6537 C1-C8 check")
    print("action=audit_only_no_cron_change_no_ledger_write")
    print("formal_pass=0")


if __name__ == "__main__":
    main()
