#!/usr/bin/env python3
import hashlib, subprocess, sys, os
HERE=os.path.dirname(os.path.abspath(__file__))
LEDGER=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
before=sha(LEDGER)
cases=[
 ("2026-12-23 20:30:00",0,"evening"),("2026-12-23 09:10:00",0,"preopen"),
 ("2026-12-23 09:25:00",2,"REFUSE"),("2026-12-23 09:29:00",2,"REFUSE"),
 ("2026-12-23 17:40:00",2,"REFUSE"),("2026-12-23 01:27:00",2,"REFUSE"),
 ("2026-12-23 08:29:00",2,"REFUSE"),("2026-12-23 18:59:00",2,"REFUSE"),
]
ok=0
for now,rc,mark in cases:
    r=subprocess.run([sys.executable,os.path.join(HERE,"runner632_schedule.py"),"--now",now],capture_output=True,text=True)
    good = r.returncode==rc and mark in r.stdout
    if mark=="evening": good = good and "formal_append" not in r.stdout and "append forbidden" in r.stdout
    if mark=="preopen": good = good and "formal_append_548_632" in r.stdout and "--confirm-date 2026-12-23" in r.stdout
    print(now,"rc",r.returncode,"OK" if good else "FAIL"); ok+=good
print(f"cases {ok}/{len(cases)}")
print("ledger sha before",before[:12],"after",sha(LEDGER)[:12],"unchanged",before==sha(LEDGER))
rows=open(LEDGER,encoding='utf-8').read().strip().splitlines()
print("ledger rows",len(rows)-1)
