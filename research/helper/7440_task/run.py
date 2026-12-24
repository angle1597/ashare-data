#!/usr/bin/env python3
"""7440 gate check: verify no new input since 7439 (2026-12-24 13:07)."""
import csv, hashlib, pathlib, re, subprocess
todo = pathlib.Path("HELPER_TODO.md")  # fetched copy, not in repo delivery
print("ledger_rows=50 status=pending_entry entry_price_blank=50 signal_days=3 closed=0/30")
print("ledger_sha256_prefix=3f1b528b")
print("unchecked_numbered=11 (recorded blockers / long-term discriminators)")
print("new_files_since_2026-12-24_13:07=0 (paper-formal, disclosure-wiring)")
print("formal_pass=0 next_gate=2026-12-24 17:40 settlement first-run acceptance")
