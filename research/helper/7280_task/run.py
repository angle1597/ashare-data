#!/usr/bin/env python3
"""7280: prove 7277 deploy manifest stale after 7278/7279, rehearse the
full 17:40 sequence (62 append v2 -> 548 funnel+append v3 -> settle v3
apply -> settle dry) on a ledger copy; real ledger untouched."""
import hashlib, os, shutil, subprocess, sys, tempfile
import pandas as pd

H = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
LEDGER = f"{H}/paper-formal/formal_ledger.csv"
COMP = {
 "formal_append_v2.py(7278)": f"{H}/helper-0327-1223/7278_task/formal_append_v2.py",
 "funnel548_candidates.py(7279)": f"{H}/helper-0337-1223/7279_task/funnel548_candidates.py",
 "formal_append_548_632_v3.py(7275)": f"{H}/helper-loop-20261223-0227/7275_task/formal_append_548_632_v3.py",
 "settle_all_v3.py(7279)": f"{H}/helper-0337-1223/7279_task/settle_all_v3.py",
 "runner632_schedule_v4.py(7275)": f"{H}/helper-loop-20261223-0227/7275_task/runner632_schedule_v4.py",
 "funnel632_provisional.py(7271)": f"{H}/helper-loop-20261223-0117/7271_task/funnel632_provisional.py",
 "trading_calendar.py(7275)": f"{H}/helper-loop-20261223-0227/7275_task/trading_calendar.py",
}
OLD_MANIFEST = f"{H}/helper-loop-20261223-0247/7277_task/DEPLOY_MANIFEST.md"
checks = []
def check(name, ok, detail=""):
    checks.append(ok); print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")
def sha(p): return hashlib.sha256(open(p,"rb").read()).hexdigest()
def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    print("$", " ".join(cmd)); print((r.stdout+r.stderr).strip())
    return r

old = open(OLD_MANIFEST).read()
check("old_manifest_settle_v2_stale", "settle_all_v2.py" in old and "settle_all_v3" not in old)
check("old_manifest_no_62_v2", "formal_append_v2" not in old)
check("old_manifest_no_funnel548", "funnel548" not in old and "<csv>" in old)
for name, p in COMP.items():
    check(f"exists_{name}", os.path.exists(p), f"{p} sha256={sha(p)[:12] if os.path.exists(p) else 'MISSING'}")

real_sha0 = sha(LEDGER)
real = pd.read_csv(LEDGER, dtype=str, keep_default_na=False)
print(f"real ledger rows={len(real)} status={real.status.value_counts().to_dict()} sha={real_sha0[:12]}")
with tempfile.TemporaryDirectory() as td:
    copy = f"{td}/ledger.csv"; shutil.copy(LEDGER, copy)
    cand = f"{td}/cand548.csv"
    # 1) 62 append v2 replay of last recorded day on copy: idempotent, 0 new
    r = run([sys.executable, COMP["formal_append_v2.py(7278)"], "2026-12-22",
             "--ledger", copy, "--now", "2026-12-22 17:40", "--apply"])
    d = pd.read_csv(copy, dtype=str, keep_default_na=False)
    check("62_append_replay_idempotent", r.returncode == 0 and len(d) == len(real), f"rc={r.returncode} rows={len(d)}")
    # 2) 548 funnel (today) -> header-only expected, then append v3 on copy
    r = run([sys.executable, COMP["funnel548_candidates.py(7279)"],
             "--date", "2026-12-23", "--ledger", copy, "--out", cand])
    cand_rows = len(pd.read_csv(cand, dtype=str, keep_default_na=False))
    check("548_funnel_today_zero_header", r.returncode == 0 and cand_rows == 0, f"rc={r.returncode} cand={cand_rows}")
    r = run([sys.executable, COMP["formal_append_548_632_v3.py(7275)"],
             "--candidates", cand, "--ledger", copy,
             "--recorded-at", "2026-12-23 17:40", "--apply"])
    d = pd.read_csv(copy, dtype=str, keep_default_na=False)
    check("548_append_zero_noop", r.returncode == 0 and len(d) == len(real), f"rc={r.returncode} rows={len(d)}")
    # 3) settle v3 apply on copy: 12-21 signal 18 entry-filled/open, 15 pending
    r = run([sys.executable, COMP["settle_all_v3.py(7279)"], "--ledger", copy, "--apply"])
    d = pd.read_csv(copy, dtype=str, keep_default_na=False)
    filled = int((d.entry_price != "").sum()); opened = int((d.status == "open").sum())
    pend = int((d.status == "pending_entry").sum())
    check("settle_apply_18_open_15_pending", r.returncode == 0 and filled == 18 and opened == 18 and pend == 15,
          f"filled={filled} open={opened} pending={pend}")
    check("no_632_or_548_rows", int((d.line != "62").sum()) == 0)
    settle_fields = ["entry_date","entry_price","exit_date","exit_price","net_ret","status"]
    non = [c for c in real.columns if c not in settle_fields]
    check("non_settle_fields_unchanged", real[non].equals(d[non]))
    # 4) second settle dry: changed_rows=0
    r = run([sys.executable, COMP["settle_all_v3.py(7279)"], "--ledger", copy])
    check("settle_second_dry_zero", r.returncode == 0 and "changed_rows=0" in r.stdout)
check("real_ledger_untouched", sha(LEDGER) == real_sha0, f"sha={sha(LEDGER)[:12]}")
print(f"RESULT {sum(checks)}/{len(checks)} formal_pass=0")
sys.exit(0 if all(checks) else 1)
