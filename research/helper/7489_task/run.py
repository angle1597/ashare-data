#!/usr/bin/env python3
"""7489 gate check: recount ledger, no EM pull, no ledger write."""
import csv, hashlib, pathlib
base = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files"
ledger = base / "paper-formal/formal_ledger.csv"
rows = list(csv.DictReader(open(ledger)))
slots = list(csv.DictReader(open(base / "paper-formal/slot_manifest.csv")))
print(len(rows), sum(r["status"] == "open" for r in rows),
      sum(r["slot_selected"] == "1" for r in slots),
      hashlib.sha256(ledger.read_bytes()).hexdigest()[:7])
