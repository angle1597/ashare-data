"""7503 gate check: verify no new paper input since 7502 (2026-12-25 14:58 CST).
Reads local formal ledger only; no network, no ledger writes."""
import csv, hashlib, os, datetime
base = os.path.expanduser("~/workspace/goals/goal-4/hidden_files")
for d in ("paper-formal", "disclosure-wiring"):
    p = os.path.join(base, d)
    if os.path.isdir(p):
        files = sorted(((os.path.getmtime(os.path.join(p, f)), f) for f in os.listdir(p)
                        if os.path.isfile(os.path.join(p, f))), reverse=True)[:3]
        print(d, [(f, datetime.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M")) for t, f in files])
    else:
        print(d, "missing (unverified)")
led = os.path.join(base, "paper-formal/formal_ledger.csv")
data = open(led, "rb").read()
print("ledger sha256[:8]", hashlib.sha256(data).hexdigest()[:8])
rows = list(csv.DictReader(data.decode().splitlines()))
print("rows", len(rows), "open", sum(r["status"] == "open" for r in rows),
      "entry_price_blank", sum(not r["entry_price"].strip() for r in rows),
      "signal_days", len({r["signal_date"] for r in rows}),
      "closed", sum(r["status"] == "closed" for r in rows))
print("formal_pass=0; next gate 2026-12-25 17:40 settlement/append, 20:30 632 preview")
