#!/usr/bin/env python3
"""7488 门核验:核 2026-12-25 09:47 后 paper-formal/disclosure-wiring 有无新文件,
现算 62 账本统计。只读,不改账不入账,不拉外部数据。"""
import csv, hashlib, os, datetime
BASE = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
SINCE = datetime.datetime(2026,12,25,9,47)  # CST 上一轮门核验时刻
# 本机时区 UTC,文件 mtime 换算 CST=UTC+8
def cst(ts): return datetime.datetime.utcfromtimestamp(ts) + datetime.timedelta(hours=8)
new = []
for d in ("paper-formal","disclosure-wiring"):
    for root,_,files in os.walk(os.path.join(BASE,d)):
        for f in files:
            p=os.path.join(root,f)
            if cst(os.path.getmtime(p)) > SINCE: new.append((d,f,str(cst(os.path.getmtime(p)))))
led = os.path.join(BASE,"paper-formal/formal_ledger.csv")
rows = list(csv.DictReader(open(led,encoding="utf-8")))
slot = list(csv.DictReader(open(os.path.join(BASE,"paper-formal/slot_manifest.csv"),encoding="utf-8")))
print(f"since_cst={SINCE} new_files={len(new)} {new}")
print(f"ledger_rows={len(rows)} open={sum(r['status']=='open' for r in rows)} "
      f"closed={sum(r['status']!='open' for r in rows)} "
      f"entry_price_blank={sum(not r['entry_price'].strip() for r in rows)} "
      f"signal_days={len({r['signal_date'] for r in rows})} "
      f"lines={sorted({r['line'] for r in rows})}")
print(f"slot_selected={sum(r['slot_selected']=='1' for r in slot)}")
print("ledger_sha256="+hashlib.sha256(open(led,'rb').read()).hexdigest())
print(f"ledger_mtime_cst={cst(os.path.getmtime(led))}")
