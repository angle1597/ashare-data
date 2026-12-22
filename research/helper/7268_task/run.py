#!/usr/bin/env python3
"""7268: 7265 writer patch points at 62-only settle.py, superseded by
7267 settle_all.py. Verify conflict, rehearse V2 command sequence on a
ledger copy (apply -> dry changed_rows=0), real ledger untouched."""
import hashlib, os, re, shutil, subprocess, sys, tempfile
import pandas as pd

BASE = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
OLD = open(f"{BASE}/helper-loop/7265_task/WRITER_PATCH.md").read()
V2 = open(f"{BASE}/helper-loop/7268_task/WRITER_PATCH_V2.md").read()
SETTLE_ALL = f"{BASE}/helper-loop/7267_task/settle_all.py"
LEDGER = f"{BASE}/paper-formal/formal_ledger.csv"
SETTLE_FIELDS = ["entry_date", "entry_price", "exit_date", "exit_price",
                 "net_ret", "status"]

print("old_patch_cmd_7263_settle_py", "7263_task/settle.py --apply" in OLD)
print("old_patch_says_62_only", "只结算 62" in OLD)
print("v2_cmd_settle_all", "7267_task/settle_all.py --apply" in V2)
print("v2_no_7263_cmd", "7263_task/settle.py --apply" not in V2)
print("v2_unconditional", "无条件独立步" in V2 and "BURST_DAY" in V2)
print("v2_second_pass_gate", "changed_rows=0" in V2)
print("settle_all_exists", os.path.exists(SETTLE_ALL))
assert "7263_task/settle.py --apply" in OLD and "只结算 62" in OLD
assert "7267_task/settle_all.py --apply" in V2
assert "7263_task/settle.py --apply" not in V2

for py in ["python3", os.path.expanduser("~/workspace/.venv-realtime/bin/python")]:
    r = subprocess.run([py, "-c", "import pandas;print(pandas.__version__)"],
                       capture_output=True, text=True)
    print("pandas", py, r.stdout.strip(), "rc", r.returncode)
    assert r.returncode == 0

sha0 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
orig = pd.read_csv(LEDGER, dtype=str, keep_default_na=False)
print("real rows", len(orig), "lines", orig["line"].value_counts().to_dict(),
      "status", orig["status"].value_counts().to_dict(), "sha", sha0[:12])

with tempfile.TemporaryDirectory() as td:
    copy = os.path.join(td, "ledger_copy.csv")
    shutil.copy(LEDGER, copy)
    for label, extra in [("apply", ["--apply"]), ("dry2", [])]:
        r = subprocess.run([sys.executable, SETTLE_ALL, "--ledger", copy] + extra,
                           capture_output=True, text=True)
        print(label, "rc", r.returncode)
        print(r.stdout.strip())
        assert r.returncode == 0, r.stderr
        m = re.search(r"changed_rows=(\d+)", r.stdout)
        assert m, r.stdout
        if label == "apply":
            assert int(m.group(1)) == 18, m.group(1)
        else:
            assert int(m.group(1)) == 0, m.group(1)
    after = pd.read_csv(copy, dtype=str, keep_default_na=False)
    print("copy status", after["status"].value_counts().to_dict())
    assert after["status"].value_counts().to_dict() == {"open": 18, "pending_entry": 15}
    non = [c for c in orig.columns if c not in SETTLE_FIELDS]
    print("copy non_settle_unchanged", bool((orig[non].values == after[non].values).all()))
    assert (orig[non].values == after[non].values).all()

sha1 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
print("real ledger sha unchanged", sha0 == sha1, sha1[:12])
assert sha0 == sha1
print("formal_pass=0 closed=0/30 548=0/30 632=0/30")
print("ALL PASS")
