import csv, hashlib, re, collections, pathlib
base=pathlib.Path.home()/"workspace/goals/goal-4/hidden_files"
ledger=base/"paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(ledger)))
print("ledger_rows",len(rows),"open",sum(r['status']=='open' for r in rows),
      "entry_blank",sum(not r['entry_price'] for r in rows),
      "closed",sum(r['status']!='open' for r in rows),
      "signal_days",len({r['signal_date'] for r in rows}),
      "lines",dict(collections.Counter(r['line'] for r in rows)))
print("ledger_sha256",hashlib.sha256(ledger.read_bytes()).hexdigest())
slot=list(csv.DictReader(open(base/"paper-formal/slot_manifest.csv")))
print("slot_rows",len(slot),"slot_cols",list(slot[0]) if slot else [])
# selected count: any truthy selected-like column
for k in (slot[0] if slot else {}):
    vals=collections.Counter(r[k] for r in slot)
    if len(vals)<=6: print("slot",k,dict(vals))
log=(base/"paper-append-log.md").read_text(encoding='utf-8')
sec=log.split("## 2026-12-25 09:10 632 preopen confirm")[-1]
print("632_confirm_section_present","2026-12-25 09:10" in log)
print(sec.strip())
cand=base/"helper-loop-20261223-0227/7275_task/candidates632.csv"
print("candidates632_lines",len(cand.read_text().strip().splitlines())-1)
sb=(base/"score-board-20261225.md").read_text(encoding='utf-8')
scores=[]
inlist=False
for line in sb.splitlines():
    m=re.match(r'^\d+ \S+ \d{6} ([\d.]+) ',line)
    if m: scores.append(float(m.group(1)))
print("scoreboard_rows",len(scores),"lt60",sum(s<60 for s in scores),"ge60",sum(s>=60 for s in scores))
print("scoreboard_valid_edition","版本核对: 通过" in sb)
todo=(base/"helper-20261225-0917/HELPER_TODO.md").read_text(encoding='utf-8').splitlines()
items=[(int(m.group(1)),l) for l in todo if (m:=re.match(r'^(\d+)\.\s',l))]
print("todo_max_numbered",max(n for n,_ in items),"unchecked",[n for n,l in items if '✅' not in l])
