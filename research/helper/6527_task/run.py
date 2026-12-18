"""6527: embed 6522 guard into 6511 daily-append dry-run. Memory/temp copy only.
Real ledger opened read-only for hash+dates; never opened for writing."""
import csv, hashlib, io
from pathlib import Path

REAL = Path.home() / "workspace/5611_task/paper_ledger.csv"
FALLBACK = """日期,信号日,代码,名称,入场价,是否涨停买不进,状态,计入纸面计数,备注
2026-12-16,,,,,未核实,HOLD_isST_amount缺口,0,gap
"""

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "absent"

hash_before = sha(REAL)
text = REAL.read_text(encoding="utf-8") if REAL.exists() else FALLBACK
print("ledger_source", "real_readonly" if REAL.exists() else "fallback_copy", "hash_before", hash_before[:16])

# in-memory copy = the only thing ever appended to
copy_text = text if text.endswith("\n") else text + "\n"

def dates_of(t): return [r["日期"] for r in csv.DictReader(io.StringIO(t))]

def guard_6522(new, today, dates, decision_ok=True):
    if new in dates: return "REJECT duplicate_date(replay/same-day-edit)"
    if dates and new < max(dates): return "REJECT backfill_before_last_date(blank-HOLD-gap)"
    if new > today: return "REJECT future_date"
    if not decision_ok: return "REJECT before_decision_time"
    return "ACCEPT append"

def guard_integrated(new, today, dates, decision_ok=True):
    # 6511 wiring adds: append-if-absent for THAT trading day only (16:40).
    # 6522 alone would ACCEPT a past blank day after last row (e.g. 12-17 on 12-18);
    # integrated guard closes that hole: new != today past -> reject.
    r = guard_6522(new, today, dates, decision_ok)
    if r.startswith("ACCEPT") and new < today:
        return "REJECT backfill_past_day_not_today(6511当日append-only)"
    return r

def attempt(label, new, today, decision_ok=True, snapshot=None):
    global copy_text
    dates = dates_of(snapshot if snapshot is not None else copy_text)
    verdict = guard_integrated(new, today, dates, decision_ok)
    print(label, "new=", new, "today=", today, verdict)
    if verdict.startswith("ACCEPT"):
        old = copy_text
        row = f"{new},,,,,未核实,HOLD_isST_amount缺口,0,dry-run集成测试行 counted=0\n"
        copy_text = old + row  # memory only
        print("  would_append(in-memory copy only)", row.strip(),
              "prefix_property=", copy_text.startswith(old))
    return verdict

print("ledger_last", max(dates_of(copy_text)), "rows", len(dates_of(copy_text)))

# Scenario 1: normal HOLD row, today 2026-12-18 at/after 16:40 -> pass
v1 = attempt("scenario1_normal_HOLD", "2026-12-18", "2026-12-18", True)
# Scenario 2: replay same day (script re-run / double fire) -> reject
v2 = attempt("scenario2_replay", "2026-12-18", "2026-12-18", True)
v2b = attempt("scenario2b_replay_existing", "2026-12-16", "2026-12-18", True)
# Scenario 3: blank-day backfill 12-17 (missing, after last real row 12-16) -> reject
print("  note: guard_6522_alone_on_12-17 =", guard_6522("2026-12-17", "2026-12-18", dates_of(text)),
      "<- hole closed by integrated 当日-only rule")
v3 = attempt("scenario3_backfill_blank_1217", "2026-12-17", "2026-12-18", True, snapshot=text)  # vs original last=12-16

hash_after = sha(REAL)
print("real_ledger_hash_after", hash_after[:16], "unchanged=", hash_before == hash_after)
print("copy_rows", len(dates_of(copy_text)), "real_rows", len(dates_of(text)))
ok = (v1.startswith("ACCEPT") and v2.startswith("REJECT")
      and v2b.startswith("REJECT") and v3.startswith("REJECT")
      and hash_before == hash_after)
print("integration_dry_run", "PASS" if ok else "FAIL",
      "三场景:正常HOLD通过/重放拒绝/空白日回填拒绝;只打印+内存副本,真账本未写")
print("formal_pass=0")
assert ok
