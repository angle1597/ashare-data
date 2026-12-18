#!/usr/bin/env python3
"""6601: 62 ledger check FAIL handling synthetic drill.
Mechanism: check FAIL only leaves trace, never manual ledger edit.
Reference (6596): ledger62-check-v1 fields date/C1-C8 PASS-FAIL/ledger rows/hash prefix;
before 16:40 all NA no prejudge; FAIL only trace.
62 paper HOLD 0/30; ledger date guard: same-day exists reject, blank HOLD day no backfill,
old bytes exact prefix.
Synthetic only, no real ledger, no prejudge of today 16:40 check.
"""
import hashlib

def h(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:12]

# Synthetic ledger: header + one HOLD row (blank gap-hold, never backfilled)
LEDGER0 = b"date,signal,action\n2026-12-16,HOLD,\n"
# Synthetic check-result store: list of dicts, append-only
# row: {date, C1..C8, ledger_rows, hash_prefix}

def validate_check_row(row, existing, ledger_before: bytes, ledger_after: bytes, now_hhmm: str):
    """Return (ok: bool, reason: str). ok=True means append allowed."""
    # Guard A: ledger bytes must be exact-prefix preserved and unchanged by check
    # Check operation itself must not mutate ledger at all.
    if ledger_after != ledger_before:
        # distinguish prefix break vs append: both rejected for check op
        if not ledger_after.startswith(ledger_before):
            return False, "ledger prefix broken: manual edit detected"
        return False, "check must not append/modify ledger bytes"
    # Guard B: same-day replay reject (date already in check store)
    if any(r["date"] == row["date"] for r in existing):
        return False, "same-day check row already exists: replay rejected"
    # Guard C: backfill / revise: date earlier than max existing date -> reject
    if existing and row["date"] < max(r["date"] for r in existing):
        return False, "backfill/revise past date rejected (incl FAIL->PASS)"
    # Guard D: before 16:40 no prejudge: any PASS/FAIL verdict rejected, only all-NA allowed
    verdicts = [row[f"C{i}"] for i in range(1, 9)]
    if now_hhmm < "16:40" and any(v in ("PASS", "FAIL") for v in verdicts):
        return False, "before 16:40 prejudge PASS/FAIL rejected, only NA"
    # Guard E: verdict vocabulary
    if any(v not in ("PASS", "FAIL", "NA") for v in verdicts):
        return False, "invalid verdict vocabulary"
    # Guard F: hash prefix must match ledger
    if row["hash_prefix"] != h(ledger_before):
        return False, "hash_prefix mismatch"
    # Guard G: ledger_rows must match
    rows = ledger_before.decode().strip().splitlines()
    data_rows = max(0, len(rows) - 1)
    if row["ledger_rows"] != data_rows:
        return False, "ledger_rows mismatch"
    return True, "append check trace only, ledger unchanged"

def make_row(date, verdicts, ledger):
    row = {"date": date, "ledger_rows": max(0, len(ledger.decode().strip().splitlines()) - 1),
           "hash_prefix": h(ledger)}
    for i, v in enumerate(verdicts, 1):
        row[f"C{i}"] = v
    return row

results = []
def scenario(name, expected_ok, row, existing, ledger_before, ledger_after, now):
    ok, reason = validate_check_row(row, existing, ledger_before, ledger_after, now)
    passed = (ok == expected_ok)
    label = "PASS" if ok else "REJECT"
    print(f"{name}: {label} (expected {'PASS' if expected_ok else 'REJECT'}) - {reason} - {'OK' if passed else 'MISMATCH'}")
    results.append(passed)
    return ok

print("6601 synthetic drill: 62 ledger check FAIL handling")
print(f"ledger0 rows=1 hash_prefix={h(LEDGER0)} paper HOLD 0/30 (reference)")
print("---")

existing = []
# S1 FAIL day: result row legal, ledger bytes unchanged
r1 = make_row("2026-12-18", ["PASS","FAIL","PASS","PASS","PASS","PASS","PASS","PASS"], LEDGER0)
scenario("S1 FAIL-day trace append, ledger unchanged", True, r1, existing, LEDGER0, LEDGER0, "16:45")
existing.append(r1)
ledger_snapshot = LEDGER0
assert LEDGER0 == ledger_snapshot

# S2 next-day new row legal (new date, after 16:40, ledger unchanged by check)
r2 = make_row("2026-12-19", ["PASS"]*8, LEDGER0)
scenario("S2 next-day new check row", True, r2, existing, LEDGER0, LEDGER0, "16:45")
existing.append(r2)

# S3 same-day replay check row reject
r3 = make_row("2026-12-19", ["PASS"]*8, LEDGER0)
scenario("S3 same-day replay check row", False, r3, existing, LEDGER0, LEDGER0, "17:00")

# S4 backfill revise FAIL->PASS reject (past date 2026-12-18 rewritten as all PASS)
# Note: also same-day exists; to isolate backfill, use a past blank date
r4 = make_row("2026-12-17", ["PASS"]*8, LEDGER0)  # blank HOLD gap day, backfill attempt
scenario("S4 backfill blank HOLD day / revise FAIL->PASS", False, r4, existing, LEDGER0, LEDGER0, "17:00")
# S4b explicit revise attempt on FAIL date also rejected (covered by same-day+backfill)
r4b = make_row("2026-12-18", ["PASS"]*8, LEDGER0)
scenario("S4b revise FAIL date to all PASS", False, r4b, existing, LEDGER0, LEDGER0, "17:00")

# S5 manual ledger edit reject (prefix broken)
tampered = LEDGER0.replace(b"HOLD", b"BUY ")
r5 = make_row("2026-12-20", ["PASS"]*8, LEDGER0)
scenario("S5 manual ledger row edit, prefix broken", False, r5, existing, LEDGER0, tampered, "16:45")

# S6 before 16:40 prejudge PASS reject
r6 = make_row("2026-12-20", ["PASS"]*8, LEDGER0)
scenario("S6 before 16:40 prejudge PASS", False, r6, existing, LEDGER0, LEDGER0, "12:17")

# S7 all-NA row legal before 16:40
r7 = make_row("2026-12-20", ["NA"]*8, LEDGER0)
scenario("S7 all-NA row before 16:40", True, r7, existing, LEDGER0, LEDGER0, "12:17")

print("---")
n_pass = sum(results); n = len(results)
print(f"SUMMARY synthetic {n_pass}/{n} scenarios as expected")
assert n >= 7, "at least 7 scenarios required"
assert all(results), "all synthetic assertions must pass"
print("ALL ASSERTIONS PASSED")
print("formal_pass=0 (synthetic guard drill, not a trading sample; today 16:40 check not yet due, no prejudge)")
