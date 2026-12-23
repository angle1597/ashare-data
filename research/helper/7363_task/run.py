import csv, collections, hashlib, pathlib, glob, datetime, json, re
home=pathlib.Path.home()
checks=[]
def ck(name,cond,detail):
    checks.append(cond); print(f"{'PASS' if cond else 'FAIL'} {name}: {detail}")

led=home/"workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
rows=list(csv.DictReader(open(led)))
sha=hashlib.sha256(led.read_bytes()).hexdigest()
by=collections.defaultdict(list)
for r in rows: by[r["signal_date"]].append(r["code"])
sel=[]
for d in sorted(by):
    sel+=sorted(by[d],key=lambda c:hashlib.sha256(f"62|seed0|{d}|{c}".encode()).hexdigest())[:8]
ck("ledger_50_all62_pending", len(rows)==50 and all(r["line"]=="62" and r["status"]=="pending_entry" for r in rows), f"rows={len(rows)} status={dict(collections.Counter(r['status'] for r in rows))}")
ck("entry_price_blank_50", all(not r["entry_price"] for r in rows), f"blank={sum(1 for r in rows if not r['entry_price'])}/50")
ck("ledger_sha_unchanged", sha=="3f1b528b3bc10ee904daeae0951c15c21d80fa86c208cf17fa2d3a8de39ebfb1", sha)
ck("slots_24_distinct17_days3", len(sel)==24 and len(set(sel))==17 and len(by)==3, f"slots={len(sel)} distinct={len(set(sel))} days={sorted(by)} counts={[len(by[d]) for d in sorted(by)]}")
ck("closed_0", sum(1 for r in rows if r["status"] not in ("pending_entry",))==0, "closed=0/30")
shadow=home/"workspace/goals/goal-4/hidden_files/paper-shadow/shadow_ledger.csv"
srows=sum(1 for _ in open(shadow))-1
ck("shadow_87_separate", srows==87, f"shadow_rows={srows}")
ck("formal_548_632_zero", not any(r["line"] in ("548","632") for r in rows), "548=0/30 632=0/30")
crons=glob.glob(str(home/"workspace/goals/goal-4/crons/**/*.md"),recursive=True)
ck("cron_33_no632", len(crons)==33 and not any("632" in c for c in crons), f"cron_files={len(crons)} cron_632={[c for c in crons if '632' in c]}")
writer=glob.glob(str(home/"workspace/goals/goal-4/crons/weekly/daily-gap-fill*"))[0]
txt=open(writer).read(); hits=sum(txt.count(k) for k in ("settle","--apply","slot62"))
ck("writer_old_no_settle", hits==0, f"writer={pathlib.Path(writer).name} settle_hits={hits} V7_unpasted")
cutoff=datetime.datetime(2026,12,23,22,28,tzinfo=datetime.timezone(datetime.timedelta(hours=8))).timestamp()
new=[]
for d in ("paper-formal","paper-shadow","disclosure-wiring"):
    for p in (home/"workspace/goals/goal-4/hidden_files"/d).rglob("*"):
        if p.is_file() and p.stat().st_mtime>cutoff: new.append(str(p))
ck("no_new_files_after_2228", not new, f"files_after_2228={new}")
man=json.loads((home/"workspace/goals/goal-4/hidden_files/disclosure-wiring/manifest_632.json").read_text())
ck("manifest632_unchanged_today", man.get("updated_at")=="2026-12-23T10:55:13", f"updated_at={man.get('updated_at')} increment_rows={man.get('increment_rows')}")
todo=(home/"workspace/goals/goal-4/hidden_files/helper-loop-20261223-2237/HELPER_TODO.md").read_text().splitlines()
unchecked=[int(m.group(1)) for l in todo if (m:=re.match(r'^(\d+)\.\s',l)) and '✅' not in l]
ck("old_unchecked_11", unchecked==[3,5,17,39,41,51,92,94,96,99,100], f"unchecked={unchecked}")
print(f"checks {sum(checks)}/{len(checks)}")
print("formal_pass=0")
