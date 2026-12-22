"""7277 deploy-path closure audit (read-only; never writes ledger)."""
import hashlib, os, re, subprocess, sys
H = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
CANON = {
 "settle_all_v2": f"{H}/helper-loop/7270_task/settle_all_v2.py",
 "funnel632_provisional": f"{H}/helper-loop-20261223-0117/7271_task/funnel632_provisional.py",
 "runner632_schedule_v4": f"{H}/helper-loop-20261223-0227/7275_task/runner632_schedule_v4.py",
 "formal_append_548_632_v3": f"{H}/helper-loop-20261223-0227/7275_task/formal_append_548_632_v3.py",
 "trading_calendar": f"{H}/helper-loop-20261223-0227/7275_task/trading_calendar.py",
}
LEDGER = f"{H}/paper-formal/formal_ledger.csv"
def sha(p): return hashlib.sha256(open(p,"rb").read()).hexdigest()
ok = []
def chk(name, cond, extra=""):
    ok.append(bool(cond)); print(f"{'PASS' if cond else 'FAIL'} {name} {extra}")
# 1 V3 repo-relative command paths do not exist on this VM
for rel in ["research/helper/7275_task/formal_append_548_632_v3.py",
            "research/helper/7275_task/runner632_schedule_v4.py",
            "research/helper/7270_task/settle_all_v2.py"]:
    chk(f"v3_path_missing_on_vm:{rel}", not os.path.exists(os.path.expanduser("~/"+rel)))
# 2 runner default funnel sibling missing locally
sib = os.path.normpath(os.path.join(os.path.dirname(CANON["runner632_schedule_v4"]),"..","7271_task","funnel632_provisional.py"))
chk("runner_default_funnel_sibling_missing", not os.path.exists(sib), sib)
# 3 canonical paths exist + hashes
for k,p in CANON.items():
    chk(f"canon_exists:{k}", os.path.isfile(p), f"{p} sha256={sha(p)[:12] if os.path.isfile(p) else '-'}")
before = sha(LEDGER)
# 4 settle dry-run on real ledger (no --apply)
r = subprocess.run([sys.executable, CANON["settle_all_v2"]], capture_output=True, text=True, timeout=600)
m = re.search(r"changed_rows=(\d+)", r.stdout)
chk("settle_dryrun_rc0", r.returncode==0, r.stdout.strip().splitlines()[-1] if r.stdout else r.stderr[-200:])
chk("settle_dryrun_changed18", m and m.group(1)=="18", f"changed_rows={m.group(1) if m else '?'}")
chk("ledger_untouched", sha(LEDGER)==before, f"sha256={before[:12]}")
# 5 runner dry-runs with canonical --funnel
for now,mode in [("2026-12-23 20:30:00","evening"),("2026-12-24 09:10:00","preopen")]:
    r = subprocess.run([sys.executable, CANON["runner632_schedule_v4"],"--now",now,
                        "--funnel",CANON["funnel632_provisional"]],
                       capture_output=True, text=True, timeout=120)
    chk(f"runner_{mode}_dryrun", r.returncode==0 and f"mode={mode}" in r.stdout
        and CANON["funnel632_provisional"] in r.stdout)
# 6 append v3 help + calendar import
r = subprocess.run([sys.executable, CANON["formal_append_548_632_v3"],"--help"],
                   capture_output=True, text=True, timeout=120)
chk("append_v3_help", r.returncode==0)
sys.path.insert(0, os.path.dirname(CANON["trading_calendar"]))
import trading_calendar as tcal
chk("calendar_20261223_trading", tcal.is_trading_day(__import__("datetime").date(2026,12,23)) is True)
print(f"RESULT {sum(ok)}/{len(ok)} formal_pass=0")
sys.exit(0 if all(ok) else 1)
