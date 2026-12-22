#!/usr/bin/env python3
"""7278 acceptance: 62 booking-time guard + data-landed gate + atomic write.
Real ledger is only read (sha before/after); all applies hit tmp ledgers."""
import hashlib, os, shutil, subprocess, sys, tempfile
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.join(HERE, "formal_append_v2.py")
V1 = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/paper-formal/formal_append.py")
REAL = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
sys.path.insert(0, HERE)
from formal_append_v2 import universe_guard

results = []
def check(name, ok, detail=""):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]

def run(args):
    p = subprocess.run([sys.executable] + args, capture_output=True,
                       text=True, timeout=600)
    return p.returncode, p.stdout + p.stderr

sha0 = sha(REAL)
real = pd.read_csv(REAL, dtype=str, keep_default_na=False)
check("real_ledger_state", len(real) == 33
      and (real.status == "pending_entry").all()
      and (real.entry_price == "").all(),
      f"rows={len(real)} sha={sha0}")
check("real_recorded_same_day",
      (real.recorded_at.str[:10] == real.signal_date).all(),
      f"recorded={sorted(real.recorded_at.unique())}")

tmp = tempfile.mkdtemp(prefix="7278_")
# 1. v1 backfill proof: copy v1, point LEDGER at tmp, apply old date today.
v1src = open(V1).read()
check("v1_no_time_guard", "late_recording" not in v1src
      and "rec_date" not in v1src)
check("v1_nonatomic_write", "out.to_csv(LEDGER" in v1src
      and "os.replace" not in v1src)
led1 = os.path.join(tmp, "led_v1.csv")
v1copy = os.path.join(tmp, "formal_append_v1copy.py")
open(v1copy, "w").write(v1src.replace(
    'LEDGER = os.path.join(BASE, "formal_ledger.csv")',
    f'LEDGER = {led1!r}'))
rc, out = run([v1copy, "2026-12-21", "--apply"])
n1 = len(pd.read_csv(led1, dtype=str)) if os.path.exists(led1) else 0
check("v1_backdates_18_legs", rc == 0 and n1 == 18,
      f"rc={rc} tmp_rows={n1} (signal 12-21 applied on 12-23)")

# 2. v2 refuses the same backfill, tmp ledger untouched.
led2 = os.path.join(tmp, "led_v2.csv")
rc, out = run([V2, "2026-12-21", "--apply", "--ledger", led2,
               "--now", "2026-12-23 03:27"])
check("v2_refuses_late", rc == 2 and "REFUSE late_recording" in out
      and not os.path.exists(led2), f"rc={rc}")
rc, out = run([V2, "2026-12-24", "--apply", "--ledger", led2,
               "--now", "2026-12-23 03:27"])
check("v2_refuses_future", rc == 2 and "REFUSE future_signal" in out,
      f"rc={rc}")

# 3. v2 same-day booking reproduces the real 12-22 legs (15) on tmp.
led3 = os.path.join(tmp, "led_v2_sameday.csv")
rc, out = run([V2, "2026-12-22", "--apply", "--ledger", led3,
               "--now", "2026-12-22 18:46"])
d3 = pd.read_csv(led3, dtype=str, keep_default_na=False)
real22 = set(real[real.signal_date == "2026-12-22"].leg_id)
check("v2_sameday_15_legs_match_real", rc == 0 and len(d3) == 15
      and set(d3.leg_id) == real22
      and (d3.recorded_at == "2026-12-22 18:46").all(), f"rc={rc} rows={len(d3)}")
check("v2_atomic_no_tmp_left", not os.path.exists(led3 + ".tmp"))
rc, out = run([V2, "2026-12-22", "--apply", "--ledger", led3,
               "--now", "2026-12-22 19:00"])
check("v2_idempotent_rerun", rc == 0 and "new_legs=0" in out
      and len(pd.read_csv(led3, dtype=str)) == 15, f"rc={rc}")

# 4. Data-landed gate: signal day not yet in daily (12-23, maxdate 12-22).
rc, out = run([V2, "2026-12-23", "--apply", "--ledger", led2,
               "--now", "2026-12-23 09:00"])
check("v2_refuses_no_data", rc == 2 and "REFUSE no_data" in out
      and "daily_maxdate=2026-12-22" in out, f"rc={rc}")
check("universe_guard_partial", universe_guard(100, 3188) == "partial_data"
      and universe_guard(3188, 3188) is None
      and universe_guard(0, 3188) == "no_data"
      and universe_guard(2900, 3188) is None)

check("real_ledger_untouched", sha(REAL) == sha0, f"sha={sha(REAL)}")
shutil.rmtree(tmp)
print(f"TOTAL {sum(results)}/{len(results)} formal_pass=0")
sys.exit(0 if all(results) else 1)
