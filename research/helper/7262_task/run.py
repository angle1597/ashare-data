#!/usr/bin/env python3
"""7262 root-cause diagnostic (read-only): why formal entry_price stays blank.

Usage: run.py [main_csv_gz] [formal_ledger_csv] [formal_append_py] [HELPER_TODO.md]
Dry-runs settlement on an in-memory copy only; never writes the real ledger.
"""
import csv, gzip, hashlib, re, sys, collections, copy

main, ledger, append_py, todo = sys.argv[1:5]

src = open(append_py, encoding="utf-8").read()
print("append_py_sha256", hashlib.sha256(src.encode()).hexdigest())
for field in ("entry_date", "entry_price", "exit_date", "exit_price", "net_ret"):
    assigns = re.findall(r'"%s"\s*:\s*([^,}]+)' % field, src)
    print(f"assign_{field}", assigns)
print("status_literals", sorted(set(re.findall(r'"status"\s*:\s*"([^"]+)"', src))))
print("has_settle_or_fill_logic", bool(re.search(r"settle|fill_entry|pending_entry.*open|status.*open", src)))

led = list(csv.DictReader(open(ledger, encoding="utf-8")))
print("ledger_rows", len(led))
print("by_line_status", dict(collections.Counter((r["line"], r["status"]) for r in led)))
print("by_signal", dict(sorted(collections.Counter(r["signal_date"] for r in led).items())))
print("entry_filled", sum(bool(r["entry_price"].strip()) for r in led))
print("ledger_sha256", hashlib.sha256(open(ledger, "rb").read()).hexdigest())

dates, close_by = [], {}
with gzip.open(main, "rt", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if not dates or dates[-1] != r["date"]:
            if r["date"] not in dates:
                dates.append(r["date"])
        if r["date"] >= "2026-12-21":
            close_by[(r["date"], r["code"])] = r["close"]
dates = sorted(set(dates))
print("main_maxdate", dates[-1], "last_dates", dates[-4:])

def next_td(d):
    i = dates.index(d)
    return dates[i + 1] if i + 1 < len(dates) else None

# Dry-run settlement on a copy: pending_entry + T+1 close available -> open.
sim = copy.deepcopy(led)
filled, waiting, missing = [], [], []
for r in sim:
    if r["status"] != "pending_entry":
        continue
    ed = next_td(r["signal_date"])
    if ed is None:
        waiting.append(r["leg_id"]); continue
    px = close_by.get((ed, r["code"]))
    if not px or float(px) <= 0:
        missing.append(r["leg_id"]); continue
    r["entry_date"], r["entry_price"], r["status"] = ed, px, "open"
    filled.append((r["leg_id"], ed, px))
print("dryrun_filled", len(filled), "waiting_next_td", len(waiting), "missing_close", len(missing))
for leg, ed, px in filled:
    print("fill", leg, ed, px)
# Idempotence: second pass fills nothing new.
again = [r for r in sim if r["status"] == "pending_entry" and next_td(r["signal_date"])]
print("dryrun_second_pass_fillable", len(again))
# Field-preservation: only entry_date/entry_price/status may differ from original.
diff_fields = collections.Counter()
for a, b in zip(led, sim):
    for k in a:
        if a[k] != b[k]:
            diff_fields[k] += 1
print("dryrun_diff_fields", dict(diff_fields))
print("real_ledger_untouched_entry_filled", sum(bool(r["entry_price"].strip()) for r in led))

tt = open(todo, encoding="utf-8", errors="replace").read().splitlines()
un = [int(re.match(r"^(\d+)\.", l).group(1)) for l in tt if re.match(r"^\d+\.", l) and "✅" not in l]
print("todo_unchecked", un)
print("todo_last_numbered", max(int(re.match(r"^(\d+)\.", l).group(1)) for l in tt if re.match(r"^\d+\.", l)))
print("formal_pass=0")
