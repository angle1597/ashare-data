#!/usr/bin/env python3
"""7285 验收：真实账清单对冻结名单 + 合成账计数口径。真实账只读。"""
import csv, hashlib, json, os, random, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = "/home/hatch/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"
SCRIPT = os.path.join(HERE, "slot62_manifest.py")
fails = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


def run(ledger, out=None):
    cmd = [sys.executable, SCRIPT, "--ledger", ledger]
    if out:
        cmd += ["--out", out]
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p


sha0 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
out_csv = os.path.join(HERE, "slot_manifest.csv")
p = run(LEDGER, out_csv)
check("real ledger exit 0 (freeze lists match)", p.returncode == 0)
s = json.loads(p.stdout.strip().splitlines()[-1])
print("real summary:", json.dumps(s, sort_keys=True))
check("candidates=33", s["candidates"] == 33)
check("slots=16 (8+8)", s["slots"] == 16)
check("distinct slot codes=13 (freeze prose says 12, 16-3 overlaps=13)",
      s["distinct_slot_codes"] == 13)
check("signal_days=2", s["signal_days"] == 2)
check("closed_slots=0/30", s["closed_slots"] == 0)
man = list(csv.DictReader(open(out_csv)))
check("manifest rows=33", len(man) == 33)
sel21 = sorted(m["code"] for m in man if m["signal_date"] == "2026-12-21" and m["slot_selected"] == "1")
check("12-21 slots == freeze", sel21 == sorted(
    ["002295", "603092", "603655", "603810", "001234", "001336", "605069", "002869"]))
sel22 = sorted(m["code"] for m in man if m["signal_date"] == "2026-12-22" and m["slot_selected"] == "1")
check("12-22 slots == freeze", sel22 == sorted(
    ["001234", "603937", "001336", "603089", "001368", "002295", "603376", "603615"]))

# 合成账：单日 10 候选全闭合 -> 只计 8 槽，非入选 2 闭合不计数
with tempfile.TemporaryDirectory() as td:
    syn = os.path.join(td, "syn.csv")
    codes = [f"60000{i}" for i in range(10)]
    rows = [{"leg_id": f"62-2027-01-04-{c}", "line": "62",
             "signal_date": "2027-01-04", "code": c, "status": "closed"}
            for c in codes]
    rows += [{"leg_id": f"62-2027-01-05-{c}", "line": "62",
              "signal_date": "2027-01-05", "code": c, "status": "closed"}
             for c in codes[:5]]  # <=8 全入选
    rows += [{"leg_id": "548-x", "line": "548", "signal_date": "2027-01-04",
              "code": "600001", "status": "closed"}]  # 非62不进清单
    random.Random(0).shuffle(rows)
    with open(syn, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["leg_id", "line", "signal_date", "code", "status"])
        w.writeheader(); w.writerows(rows)
    p2 = run(syn)
    s2 = json.loads(p2.stdout.strip().splitlines()[-1])
    print("synthetic summary:", json.dumps(s2, sort_keys=True))
    check("synthetic candidates=15 (548 excluded)", s2["candidates"] == 15)
    check("synthetic slots=13 (8+5)", s2["slots"] == 13)
    check("synthetic closed_slots=13 not 15", s2["closed_slots"] == 13)
    check("synthetic nonslot closed not counted=2",
          s2["closed_nonslot_not_counted"] == 2)

sha1 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
check("real ledger sha unchanged", sha0 == sha1)
print(f"ledger_sha256_12={sha1[:12]}")
total = 13
print(f"{total - len(fails)}/{total} PASS" if not fails else f"FAILURES: {fails}")
sys.exit(1 if fails else 0)
