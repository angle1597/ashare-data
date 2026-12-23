import csv, hashlib, pathlib, datetime, collections
home=pathlib.Path.home()
ledger=home/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(ledger)))
print(f"ledger_rows={len(rows)}")
print("by_line",dict(collections.Counter(r['line'] for r in rows)))
print("by_status",dict(collections.Counter(r['status'] for r in rows)))
print("entry_price_filled",sum(1 for r in rows if r['entry_price'].strip()))
print("closed",sum(1 for r in rows if r['status'] not in ('pending_entry','pending','') and r['net_ret'].strip()))
# 62 slot selection per frozen sha256 rule
sel=[]
byday=collections.defaultdict(list)
for r in rows:
    if r['line']=='62': byday[r['signal_date']].append(r['code'])
for d in sorted(byday):
    codes=sorted(set(byday[d]), key=lambda c: hashlib.sha256(f"62|seed0|{d}|{c}".encode()).hexdigest())[:8]
    sel+= [(d,c) for c in codes]
    print(f"62 signal {d} candidates={len(set(byday[d]))} selected={len(codes)}")
print(f"62_selected_slots={len(sel)} distinct={len(set(c for _,c in sel))} signal_days={len(byday)}")
for line in ('548','632'):
    print(line, sum(1 for r in rows if r['line']==line))
crons=list((home/"workspace/goals/goal-4/crons").rglob("*.md"))
names=[p.name for p in crons]
print("goal4_cron_files",len(crons))
for k in ["disclosure-632-evening-2030","disclosure-632-preopen-0910","daily-progress-report-ada-1830","daily-gap-fill-paper-append"]:
    print(k, any(k in n for n in names))
writer=[p for p in crons if "daily-gap-fill-paper-append" in p.name][0].read_text(errors='replace')
for k in ["settle","--apply","slot62"]:
    print("writer_contains",k,k in writer)
cut=datetime.datetime(2026,12,24,7,7).timestamp()
new=[]
for base in ["workspace/goals/goal-4/hidden_files/paper-formal","workspace/goals/goal-4/hidden_files/disclosure-wiring","workspace/goals/goal-4/hidden_files/paper-shadow"]:
    d=home/base
    if d.exists():
        for p in d.rglob("*"):
            if p.is_file() and p.stat().st_mtime>cut: new.append(str(p))
print("new_paper_disclosure_files_since_0707",len(new),new)
print("now_gate: 09:10/17:40 not yet reached at 07:17 run")
print("formal_pass=0")
