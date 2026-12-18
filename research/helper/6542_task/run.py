#!/usr/bin/env python3
"""6542: 62 ledger 16:40 check execution judgement per 6537 C1-C8.
Read-only: never writes/appends/backfills the true ledger.
If now < 2026-12-18 16:40 Asia/Shanghai, only report not-yet, no prejudgement.
"""
import csv, hashlib, io, os
from datetime import datetime
from zoneinfo import ZoneInfo

LEDGER = os.environ.get("PAPER_LEDGER", os.path.expanduser("~/workspace/5611_task/paper_ledger.csv"))
DECISION = datetime(2026, 12, 18, 16, 40, tzinfo=ZoneInfo("Asia/Shanghai"))
EXPECTED = '2026-12-18,,,,,未核实,HOLD_isST_amount缺口,0,"缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"'
BASELINE_SHA16 = "119bcbc0d4b71a36"  # 6537 freeze baseline
BASELINE_ROWS = 7

now = datetime.now(ZoneInfo("Asia/Shanghai"))
reached = now >= DECISION
print(f"now_shanghai={now:%Y-%m-%d %H:%M:%S} decision_time=2026-12-18 16:40")
print(f"decision_reached={reached}")
print(f"ledger_path={LEDGER}")
print(f"expected_row={EXPECTED}")

found = os.path.exists(LEDGER)
print(f"ledger_found={found}")
rows = []
sha16 = "NA"
if found:
    raw = open(LEDGER, "rb").read()
    sha16 = hashlib.sha256(raw).hexdigest()[:16]
    text = raw.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    dates = [r.get("日期", "") for r in rows]
    counted = sum(int(r.get("计入纸面计数") or 0) for r in rows)
    print(f"sha256_16={sha16} baseline_sha256_16={BASELINE_SHA16} sha_matches_baseline={sha16==BASELINE_SHA16}")
    print(f"data_rows={len(rows)} baseline_rows={BASELINE_ROWS} last={dates[-1] if dates else 'NA'}")
    print(f"dates={','.join(dates)}")
    print(f"counted_sum={counted}")
    print(f"date_2026-12-17_in_ledger={'2026-12-17' in dates} date_2026-12-18_in_ledger={'2026-12-18' in dates} count_2026-12-18={dates.count('2026-12-18')}")
else:
    dates, counted = [], None
    print("sha256_16=NA data_rows=0 last=NA counted_sum=NA")

if not reached:
    print("C1 时点: 未到时点 (now<2026-12-18 16:40 Asia/Shanghai, 只报未到不预判)")
    print(f"C2 行存在: 未到时点不判定 (现状 2026-12-18行数={dates.count('2026-12-18') if found else 'NA'}, 16:40后才核)")
    print("C3 行内容: 未到时点不判定 (现状无12-18行可比对, 不预判)")
    print(f"C4 counted=0: 未到时点不判定 (现状全账counted_sum={counted}, 纸面HOLD 0/30现状)")
    print(f"C5 旧字节前缀: 未到时点不判定 (现状sha256_16={sha16} rows={len(rows)}, 与6537基线一致={sha16==BASELINE_SHA16 and len(rows)==BASELINE_ROWS}, 16:40后核前缀)")
    print("C6 重放拒绝: 未到时点不判定 (未执行重放, 16:40后对副本核)")
    print(f"C7 缺行不回填: 未到时点不判定 (现状2026-12-17在账={'2026-12-17' in dates if found else 'NA'}, 16:40后复核)")
    print("C8 判定: 未到时点不判定 (不报PASS/FAIL, 不提前落行不改账)")
    print("action=report_not_yet_no_append_no_backfill_no_ledger_write")
else:
    # Post-decision path (not taken in this run): evaluate C1-C7 factually, still read-only.
    print("C1 时点: 已到 (>=16:40)")
    print(f"C2 行存在: count_2026-12-18={dates.count('2026-12-18')}")
    print("C3-C8: 须16:40后另行逐条实查, 本脚本不手工改账")
    print("action=read_only_check_no_ledger_write")
print("formal_pass=0")
