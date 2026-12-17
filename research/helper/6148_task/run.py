import csv,pathlib,hashlib
BOOKS=[("62","/home/hatch/workspace/5611_task/paper_ledger.csv","计入纸面计数","状态","日期"),("632","/home/hatch/workspace/5631_task/paper_ledger_632.csv","counted_in_paper","status","signal_date")]
for name,path,col,st,dc in BOOKS:
 p=pathlib.Path(path)
 print(name,"file",path,"exists",p.exists(),"sha256",hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None)
 if not p.exists(): continue
 rows=list(csv.DictReader(p.open(encoding="utf-8-sig",newline="")))
 dates=[r.get(dc,"") for r in rows]
 counted=sum(int(float((r.get(col) or "0").strip() or 0)) for r in rows)
 print(name,"data_rows",len(rows),"dates",dates,"counted_legs",counted,f"paper={counted}/30","has_2026-12-17_row","2026-12-17" in dates,"has_2026-12-18_row","2026-12-18" in dates)
 if rows: print(name,"last_row",rows[-1])
print("verdict: at 2026-12-17 21:27, 12-18 HOLD rows not yet due (execution check on 12-18) for either ledger; 62 last row 2026-12-16 with 12-17 gap recorded not backfilled; 632 template only; paper HOLD 0/30 both, no backfill")
print("formal_pass=0")
