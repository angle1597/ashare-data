#!/usr/bin/env python3
"""7282: ledger writer concurrency lock. Old three writers share tmp name,
no flock; locked copies flock ledger+.lock for whole --apply run.
Tests on ledger copies only; real ledger untouched."""
import csv, fcntl, hashlib, os, shutil, subprocess, sys, tempfile, time

H = os.path.expanduser("~")
B = H + "/workspace/goals/goal-4/hidden_files"
HERE = os.path.dirname(os.path.abspath(__file__))
OLD = [B + "/helper-0327-1223/7278_task/formal_append_v2.py",
       B + "/helper-0337-1223/7279_task/settle_all_v3.py",
       B + "/helper-loop-20261223-0227/7275_task/formal_append_548_632_v3.py"]
NEW = [HERE + "/formal_append_v3.py", HERE + "/settle_all_v4.py",
       HERE + "/formal_append_548_632_v4.py"]
LEDGER = B + "/paper-formal/formal_ledger.csv"
checks = []
def ck(name, cond):
    checks.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name, flush=True)

for p in OLD:
    t = open(p).read()
    ck("old_nolock_sametmp_" + os.path.basename(p),
       "flock" not in t and 'tmp = a.ledger + ".tmp"' in t)
for p in NEW:
    t = open(p).read()
    ck("new_flock_pidtmp_" + os.path.basename(p),
       "LOCK_EX" in t and ".tmp{os.getpid()}" in t
       and "_acquire_ledger_lock()" in t)
ck("trading_calendar_copied", os.path.exists(HERE + "/trading_calendar.py"))

sha0 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
tmp = tempfile.mkdtemp(prefix="led7282_")
led = os.path.join(tmp, "ledger.csv")
shutil.copy(LEDGER, led)

# 1) lock actually blocks a writer until released
lockfd = open(led + ".lock", "a+")
fcntl.flock(lockfd, fcntl.LOCK_EX)
proc = subprocess.Popen([sys.executable, NEW[1], "--ledger", led, "--apply"],
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True)
time.sleep(2)
ck("settle_blocks_on_lock", proc.poll() is None)
fcntl.flock(lockfd, fcntl.LOCK_UN); lockfd.close()
out, _ = proc.communicate(timeout=180)
print(out.strip())
ck("settle_after_release_rc0_filled18",
   proc.returncode == 0 and "entry_filled_now': 18" in out
   and "changed_rows=18" in out)
rows = list(csv.DictReader(open(led)))
ck("copy_open18_pending15",
   sum(r["status"] == "open" for r in rows) == 18
   and sum(r["status"] == "pending_entry" for r in rows) == 15)

# 2) two parallel appends, distinct legs: neither lost
procs = []
for i, code in enumerate(["000001", "000002"]):
    cand = os.path.join(tmp, f"cand{i}.csv")
    open(cand, "w").write(f"line,signal_date,code,note\n548,2026-12-23,{code},synthetic7282\n")
    procs.append(subprocess.Popen(
        [sys.executable, NEW[2], "--candidates", cand, "--ledger", led,
         "--recorded-at", "2026-12-23 17:40", "--apply"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
outs = [p.communicate(timeout=180)[0] for p in procs]
for o in outs:
    print(o.strip())
rows = list(csv.DictReader(open(led)))
ids = {r["leg_id"] for r in rows}
ck("parallel_appends_both_kept",
   all(p.returncode == 0 for p in procs)
   and "548-2026-12-23-000001" in ids and "548-2026-12-23-000002" in ids
   and len(rows) == 35)
ck("no_tmp_leftovers", not [f for f in os.listdir(tmp) if ".tmp" in f])

sha1 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
rows = list(csv.DictReader(open(LEDGER)))
ck("real_ledger_untouched_33pending",
   sha0 == sha1 and len(rows) == 33
   and all(r["status"] == "pending_entry" and not r["entry_price"]
           for r in rows))
print(f"ledger_rows={len(rows)} sha256_12={sha1[:12]}")
n = sum(c for _, c in checks)
print(f"RESULT {n}/{len(checks)} formal_pass=0")
raise SystemExit(0 if n == len(checks) else 1)
