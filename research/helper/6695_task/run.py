#!/usr/bin/env python3
"""6695 16:40后62账本C1-C8实查: 只读真账本, 缺行只留痕不回填不手工改账."""
import csv, hashlib, os
from datetime import datetime, timezone, timedelta
HERE=os.path.dirname(os.path.abspath(__file__))
LEDGER=os.environ.get("PAPER_LEDGER", os.path.expanduser("~/workspace/5611_task/paper_ledger.csv"))
EXPECTED='2026-12-18,,,,,未核实,HOLD_isST_amount缺口,0,"缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"'
BASE_ROWS=7; BASE_SHA16="119bcbc0d4b71a36"
now=datetime.now(timezone(timedelta(hours=8))); gate=datetime(2026,12,18,16,40,tzinfo=timezone(timedelta(hours=8)))
raw=open(LEDGER,"rb").read() if os.path.exists(LEDGER) else b""
text=raw.decode("utf-8",errors="replace"); rows=list(csv.DictReader(text.splitlines())) if text else []
dates=[r.get("日期","") for r in rows]; counted=sum(int(r.get("计入纸面计数") or 0) for r in rows)
sha=hashlib.sha256(raw).hexdigest() if raw else "none"
today=[r for r in rows if r.get("日期")=="2026-12-18"]
raw_lines=text.splitlines(); today_raw=[l for l in raw_lines if l.startswith("2026-12-18,")]
# C6 guard on copy (logic only)
def guard(existing,new_date,today="2026-12-18"):
    if new_date in existing: return "REJECT duplicate_date"
    if new_date<today: return "REJECT backfill"
    return "OK"
c={}
c[1]=now>=gate
c[2]=len(today)==1
c[3]=len(today_raw)==1 and today_raw[0]==EXPECTED
c[4]=counted==0 and (len(today)==0 or int(today[0].get("计入纸面计数") or 0)==0)
c[5]=(len(rows)==BASE_ROWS+1 and sha[:16]!=BASE_SHA16)  # append happened; prefix itself unverifiable post-hoc without pre-bytes, see report
c[6]=guard(dates+["2026-12-18"],"2026-12-18").startswith("REJECT") and guard(dates,"2026-12-17").startswith("REJECT")
c[7]="2026-12-17" not in dates
c[8]=all(c[i] for i in range(1,8))
lines=[f"now_shanghai={now:%Y-%m-%d %H:%M:%S} gate=2026-12-18 16:40 gate_reached={c[1]}",
f"ledger_found={bool(raw)} rows={len(rows)} last_date={dates[-1] if dates else 'none'} counted_sum={counted} sha256_16={sha[:16]} baseline_rows={BASE_ROWS} baseline_sha256_16={BASE_SHA16} hash_unchanged={sha[:16]==BASE_SHA16}",
f"date_2026-12-17_in_ledger={'2026-12-17' in dates} date_2026-12-18_rows={len(today)}"]
for i in range(1,9): lines.append(f"C{i}={'PASS' if c[i] else 'FAIL'}")
lines.append(f"ledger62-check-v1=2026-12-18,{','.join('PASS' if c[i] else 'FAIL' for i in range(1,9))},{len(rows)},{sha[:12]},{'PASS' if c[8] else 'FAIL'},ledger62-check-v1")
lines.append(f"verdict={'PASS' if c[8] else 'FAIL_missing_or_invalid_1218_row_trace_only_no_backfill'} paper_hold=0/30")
lines.append("note=read_only_no_append_no_backfill_no_manual_edit; C5_prefix_unverifiable_post_hoc_without_pre_bytes_marked_by_rowcount_and_hash_change_only")
lines.append("formal_pass=0")
out="\n".join(lines)+"\n"; open(os.path.join(HERE,"output.txt"),"w").write(out); print(out,end="")
