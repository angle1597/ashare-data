# 7437 gate check 2026-12-24 12:47 CST: verify no new input since 7436 (12:37),
# ledger unchanged, next gate 17:40 settlement first-run acceptance.
# Read-only: no EM pull, no ledger write, no booking.
import csv, hashlib, pathlib, time, collections, re
base = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files"
led = base / "paper-formal/formal_ledger.csv"
data = led.read_bytes()
rows = list(csv.DictReader(data.decode().splitlines()))
print("ledger_sha256_prefix", hashlib.sha256(data).hexdigest()[:8])
print("ledger_rows", len(rows))
print("line_counts", dict(collections.Counter(r["line"] for r in rows)))
print("status_counts", dict(collections.Counter(r["status"] for r in rows)))
print("signal_dates", sorted(set(r["signal_date"] for r in rows)))
print("entry_price_blank", sum(1 for r in rows if not r["entry_price"]))
print("closed", sum(1 for r in rows if r["status"] == "closed"))
cut = time.mktime(time.strptime("2026-12-24 12:37", "%Y-%m-%d %H:%M"))
for d in ["paper-formal", "disclosure-wiring"]:
    new = [p.name for p in (base/d).rglob("*") if p.is_file() and p.stat().st_mtime > cut]
    print(d, "new_after_1237", len(new))
todo = (base / "helper-20261224-1247/HELPER_TODO.md").read_text(errors="ignore").splitlines()
unchecked = [l for l in todo if re.match(r"^\d+\.", l) and "✅" not in l]
print("unchecked_numbered", len(unchecked))
print("last_item_7436_done", any(l.startswith("7436.") and "✅" in l for l in todo))
print("formal_pass=0 next_gate=2026-12-24 17:40 settlement_first_run")
