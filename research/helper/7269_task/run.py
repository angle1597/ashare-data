#!/usr/bin/env python3
"""7269: 548/632 formal append has no live-recording guard (manual append).
Verify gap in formal_append.py/SPEC, test guard synthetically, real ledger
dry-run with zero candidates, sha unchanged."""
import datetime as dt, hashlib, importlib.util, os, subprocess, sys, tempfile
import pandas as pd

BASE = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
LEDGER = f"{BASE}/paper-formal/formal_ledger.csv"
spec = importlib.util.spec_from_file_location(
    "app", f"{BASE}/helper-loop/7269_task/formal_append_548_632.py")
app = importlib.util.module_from_spec(spec); spec.loader.exec_module(app)

fa = open(f"{BASE}/paper-formal/formal_append.py").read()
print("formal_append_62_only_doc", "548/632 handled via disclosure" in fa
      and "appended manually" in fa)
print("formal_append_no_548_632_rows", '"line": "62"' in fa and '"line": "548"' not in fa)
spec_md = open(f"{BASE}/paper-shadow/SPEC.md").read()
print("spec_632_evening_is_B_grade", "632 入场为 signal_date 开盘、当晚记录" in spec_md
      and "B 级" in spec_md)
assert "appended manually" in fa

sha0 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
orig = pd.read_csv(LEDGER, dtype=str, keep_default_na=False)
print("real rows", len(orig), "lines", orig["line"].value_counts().to_dict(),
      "status", orig["status"].value_counts().to_dict(), "sha", sha0[:12])

# synthetic: trade days Mon-Fri-ish around a weekend
trade_days = ["2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25"]
empty = pd.DataFrame(columns=app.COLS)
cases = [
    # (cands, recorded_at, expect_new, expect_reject_substr)
    ([("632", "2026-12-23", "600001")], "2026-12-23 08:00", 1, None),      # pre-open live
    ([("632", "2026-12-23", "600001")], "2026-12-23 17:40", 0, "late_recording"),  # evening backfill
    ([("632", "2026-12-23", "600001")], "2026-12-23 09:30", 0, "late_recording"),  # at open = late
    ([("548", "2026-12-22", "600002")], "2026-12-22 17:40", 1, None),      # pubDate evening, entry 12-23
    ([("548", "2026-12-22", "600002")], "2026-12-23 09:31", 0, "late_recording"),
    ([("548", "2026-12-25", "600003")], "2026-12-25 17:40", 1, None),      # entry beyond calendar
    ([("548", "2026-12-25", "600003")], "2026-12-29 10:00", 0, "late_recording"),
    ([("632", "2026-12-18", "600004")], "2026-12-18 08:00", 0, "signal_before_wired_from"),
    ([("999", "2026-12-23", "600005")], "2026-12-23 08:00", 0, "unknown_line"),
]
for i, (rows, rec, exp_new, exp_rej) in enumerate(cases):
    cands = pd.DataFrame(rows, columns=["line", "signal_date", "code"])
    new, rejects = app.judge(cands, empty, trade_days, dt.datetime.fromisoformat(rec))
    print(f"case{i} new={len(new)} rejects={rejects}")
    assert len(new) == exp_new, (i, new, rejects)
    if exp_rej:
        assert len(rejects) == 1 and exp_rej in rejects[0][1], (i, rejects)
    if new:
        assert new[0]["status"] == "pending_entry" and new[0]["entry_price"] == ""

# duplicate against existing ledger + within batch
cands = pd.DataFrame([("632", "2026-12-23", "600001")] * 2,
                     columns=["line", "signal_date", "code"])
new, rejects = app.judge(cands, empty, trade_days, dt.datetime.fromisoformat("2026-12-23 08:00"))
print("dup_batch new", len(new), "rejects", rejects)
assert len(new) == 1 and "duplicate_leg_id" in rejects[0][1]

# CLI dry-run on real ledger, zero candidates: no change
with tempfile.TemporaryDirectory() as td:
    cand = os.path.join(td, "cands.csv")
    pd.DataFrame(columns=["line", "signal_date", "code"]).to_csv(cand, index=False)
    r = subprocess.run([sys.executable, f"{BASE}/helper-loop/7269_task/formal_append_548_632.py",
                        "--candidates", cand], capture_output=True, text=True)
    print("cli_dry rc", r.returncode); print(r.stdout.strip())
    assert r.returncode == 0 and "new=0" in r.stdout, r.stderr
    # CLI apply on a copy: 548 live row appended, rerun idempotent reject
    copy = os.path.join(td, "ledger.csv"); orig.to_csv(copy, index=False)
    pd.DataFrame([("548", "2026-12-22", "600002")],
                 columns=["line", "signal_date", "code"]).to_csv(cand, index=False)
    for label in ("apply1", "apply2"):
        r = subprocess.run([sys.executable, f"{BASE}/helper-loop/7269_task/formal_append_548_632.py",
                            "--candidates", cand, "--ledger", copy,
                            "--recorded-at", "2026-12-22 17:40", "--apply"],
                           capture_output=True, text=True)
        print(label, "rc", r.returncode); print(r.stdout.strip())
        assert r.returncode == 0, r.stderr
    after = pd.read_csv(copy, dtype=str, keep_default_na=False)
    print("copy rows", len(after), "lines", after["line"].value_counts().to_dict())
    assert len(after) == len(orig) + 1
    assert (orig.values == after.iloc[:len(orig)].values).all()

sha1 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
print("real ledger sha unchanged", sha0 == sha1, sha1[:12])
assert sha0 == sha1
print("formal_pass=0 closed=0/30 548=0/30 632=0/30")
print("ALL PASS")
