import csv,pathlib
BOOKS=[("62","/home/hatch/workspace/5611_task/paper_ledger.csv","计入纸面计数","状态"),("632","/home/hatch/workspace/5631_task/paper_ledger_632.csv","counted_in_paper","status")]
for name,path,col,st in BOOKS:
 p=pathlib.Path(path)
 if not p.exists():
  print(name,"MISSING",path,"paper=未核实/30"); continue
 rows=list(csv.DictReader(p.open(encoding="utf-8-sig",newline="")))
 counted=sum(int(float((r.get(col) or "0").strip() or 0)) for r in rows)
 print(name,"file",path,"data_rows",len(rows),"counted_legs",counted,f"paper={counted}/30","statuses",sorted({r.get(st,"") for r in rows}))
 if rows:
  last=rows[-1]
  print(name,"last_row_date",last.get("日期") or last.get("signal_date") or "(blank/template)","last_status",last.get(st))
print("HOLD: 62 PIT isST gap 22336 rows 2026-12-09..17 unresolved; 632 no verified fresh signal/disclosure time; release conditions none met, no backfill")
print("formal_pass=0")
