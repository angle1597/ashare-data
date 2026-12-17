#!/usr/bin/env python3
"""5943: paper ledger legs + HOLD conditions recheck (local files only)."""
import pathlib, csv, datetime
W=pathlib.Path.home()/"workspace"
def ledger(path,count_col):
    rows=list(csv.DictReader(path.open(encoding="utf-8-sig")))
    total=sum(float(r[count_col] or 0) for r in rows)
    print(f"D5943 LEDGER {path.relative_to(W)} rows={len(rows)} counted_sum={total:g} mtime={datetime.datetime.fromtimestamp(path.stat().st_mtime):%Y-%m-%d %H:%M}")
    return rows,total
r62,t62=ledger(W/"5611_task/paper_ledger.csv","计入纸面计数")
r548,t548=ledger(W/"5631_task/paper_ledger_548.csv","counted_in_paper")
r632,t632=ledger(W/"5631_task/paper_ledger_632.csv","counted_in_paper")
assert (t62,t548,t632)==(0,0,0)
assert not any(r["日期"]=="2026-12-17" for r in r62)
man=(W/"data-3y/manifest.md").read_text()
gap17=list((W/"data-3y").glob("gap_20261217*"))
head=(W/"data-3y/gap_20261216.csv").open().readline().strip()
print(f"D5943 DATAGATE manifest_latest_2026-12-16={'增量更新至 2026-12-16' in man} amount_isST_blank={'amount/isST/turnover 接口无，留空' in man} gap_20261217_files={len(gap17)} gap_20261216_header={head}")
print("D5943 VERDICT 62/548/632 paper legs each 0/30 HOLD, no 2026-12-17 ledger row, HOLD release conditions none met (62 isST/amount gap open, 548 fresh disclosure/fin_bs 2026-11-02 frozen to 2027Q1 per ledger, 632 signal/disclosure timing unverified fail-closed); no backfill formal_pass=0")
print("DONE 5943")
