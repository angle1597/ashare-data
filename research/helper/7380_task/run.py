import csv, hashlib, glob, os, collections, datetime
base=os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
rows=list(csv.DictReader(open(f"{base}/paper-formal/formal_ledger.csv")))
print("formal_rows",len(rows),collections.Counter(r['line'] for r in rows),collections.Counter(r['status'] for r in rows))
print("entry_price_blank",sum(1 for r in rows if not r['entry_price'].strip()))
# 62 8-slot seed0 per signal_date
sel=[]
for d in sorted(set(r['signal_date'] for r in rows if r['line']=='62')):
    cand=[r for r in rows if r['line']=='62' and r['signal_date']==d]
    cand.sort(key=lambda r: hashlib.sha256(f"62|seed0|{d}|{r['code']}".encode()).hexdigest())
    sel+=cand[:8]; print("signal",d,"cand",len(cand),"sel",len(cand[:8]))
print("sel_slots",len(sel),"distinct",len(set(r['code'] for r in sel)),"closed",sum(1 for r in sel if r['status']=='closed'))
sh=list(csv.DictReader(open(f"{base}/paper-shadow/shadow_ledger.csv"))); print("shadow_rows",len(sh))
crons=glob.glob(os.path.expanduser("~/workspace/goals/*/crons/*/*")); print("cron_files",len(crons))
hits=[c for c in crons if '20:30' in open(c,errors='ignore').read()[:500] or '09:10' in open(c,errors='ignore').read()[:500]]
print("cron_2030_0910_hits",hits)
writer=open(glob.glob(os.path.expanduser("~/workspace/goals/goal-4/crons/weekly/daily-gap-fill*"))[0]).read()
print("writer_has_settle", 'settle' in writer, "--apply" in writer, "slot62" in writer)
cut=datetime.datetime(2026,12,24,1,27).timestamp()
new=[p for p in glob.glob(f"{base}/paper-formal/*")+glob.glob(f"{base}/disclosure-wiring/*") if os.path.isfile(p) and os.path.getmtime(p)>cut]
print("new_paper_disclosure_after_0127",new)
print("formal_pass=0")
