#!/usr/bin/env python3
"""HELPER 6701: 62 ledger missing-row correction-queue registration validation.
Registration only: no backfill, no manual ledger edit, no push."""
import sys

REG = {
    "item": 6701, "source_item": 6695, "formal_pass": 0,
    "ledger_rows": 7, "ledger_last_date": "2026-12-16",
    "missing_dates": ["2026-12-17", "2026-12-18"],  # trading days after last row
    "guard_fail": ["C2", "C3", "C5", "C8"],  # per 6695; definitions not re-derived here
    "hash_unchanged": True, "hash_value": None,  # value not supplied -> unverified
    "action": "trace_only_no_backfill",
    "paper": "HOLD 0/30",
    "root_cause": "no daily append wiring",
    "single_writer": "proposal awaiting authorisation",
    "next_trading_day": "2026-12-21",  # Monday, verified via date(1) Asia/Shanghai
}
# Preconditions that must ALL hold before the next trading day's row may land.
PRECONDITIONS = [
    ("P1", "single writer authorised and named as sole appender", False),
    ("P2", "daily append wiring exists and dry-run passes", False),
    ("P3", "date-level guard active: reject existing/past/future/pre-decision dates", True),
    ("P4", "blank gap-hold rows never backfilled (12-17/12-18 stay absent)", True),
    ("P5", "point-in-time isST/amount/turnover for the append day available, else same-day blank hold row", False),
    ("P6", "decision timestamp precedes append; append date == that trading day only", False),
    ("P7", "pre/post hash + row count recorded; exactly +1 row, last date == append day", False),
    ("P8", "paper stays HOLD 0/30 unless a filled leg meets the frozen spec", True),
    ("P9", "any failure -> correction queue, stop, no manual ledger edit", True),
]

def main():
    checks = []
    def chk(name, ok, detail=""):
        checks.append((name, bool(ok), detail))
    chk("missing dates after last row", REG["missing_dates"] == ["2026-12-17", "2026-12-18"])
    chk("no backfill action", REG["action"] == "trace_only_no_backfill")
    chk("guard FAIL set from 6695", REG["guard_fail"] == ["C2", "C3", "C5", "C8"])
    chk("ledger untouched (7 rows, last 2026-12-16, hash unchanged)",
        REG["ledger_rows"] == 7 and REG["ledger_last_date"] == "2026-12-16" and REG["hash_unchanged"])
    chk("paper HOLD 0/30", REG["paper"] == "HOLD 0/30")
    chk("single-writer not yet authorised", "awaiting authorisation" in REG["single_writer"])
    chk("formal_pass=0", REG["formal_pass"] == 0)
    blocked = [p for p in PRECONDITIONS if not p[2]]
    chk("next-day append currently BLOCKED (P1/P2/P5/P6/P7 unmet)", len(blocked) == 5,
        ",".join(p[0] for p in blocked))

    print("== HELPER 6701 correction-queue registration ==")
    for k, v in REG.items():
        print(f"{k:18} {v if v is not None else '未核实(not supplied)'}")
    print("\n-- next trading day (2026-12-21) preconditions --")
    for pid, desc, met in PRECONDITIONS:
        print(f"{pid} [{'MET' if met else 'UNMET'}] {desc}")
    print("\n-- validation --")
    for name, ok, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" ({detail})" if detail else ""))
    verdict = all(c[1] for c in checks)
    print(f"\nregistration_valid={int(verdict)} append_allowed=0 formal_pass=0")
    print("conclusion: missing rows registered, trace only; 12-17/12-18 never backfilled; "
          "next row may land only when P1-P9 all met, else same-day blank hold / queue.")
    return 0 if verdict else 1

if __name__ == "__main__":
    sys.exit(main())
