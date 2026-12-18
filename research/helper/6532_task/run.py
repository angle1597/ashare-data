"""6532: 62账本 2026-12-18 16:40落行预检 (dry-run only, 只打印不写).
Reuses 6527 integrated guard (6522 five rejects + 6511 当日-only).
Real ledger ~/workspace/5611_task/paper_ledger.csv opened read-only for
hash+rows; appends happen only on an in-memory copy. No backfill of 12-17."""
import csv, hashlib, io
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

REAL = Path.home() / "workspace/5611_task/paper_ledger.csv"
TODAY = "2026-12-18"
DECISION = time(16, 40)

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

now = datetime.now(ZoneInfo("Asia/Shanghai"))
hash_before = sha(REAL)
text = REAL.read_text(encoding="utf-8")
rows = list(csv.DictReader(io.StringIO(text)))
dates = [r["日期"] for r in rows]
print("now_shanghai", now.strftime("%Y-%m-%d %H:%M:%S"), "decision_time", f"{TODAY} 16:40")
print("ledger_source real_readonly hash_before", hash_before[:16])
print("ledger_last", max(dates), "rows", len(rows),
      "counted_sum", sum(int(r["计入纸面计数"]) for r in rows))
print("date_2026-12-17_in_ledger", "2026-12-17" in dates, "(缺行不回填)")
print("date_2026-12-18_in_ledger", TODAY in dates)

# --- 6527 integrated guard, verbatim logic ---
def guard_6522(new, today, dates, decision_ok=True):
    if new in dates: return "REJECT duplicate_date(replay/same-day-edit)"
    if dates and new < max(dates): return "REJECT backfill_before_last_date(blank-HOLD-gap)"
    if new > today: return "REJECT future_date"
    if not decision_ok: return "REJECT before_decision_time"
    return "ACCEPT append"

def guard_integrated(new, today, dates, decision_ok=True):
    r = guard_6522(new, today, dates, decision_ok)
    if r.startswith("ACCEPT") and new < today:
        return "REJECT backfill_past_day_not_today(6511当日append-only)"
    return r

# HOLD row that 16:40 would append: same shape as 12-09..12-16 gap rows
HOLD_ROW = (f'{TODAY},,,,,未核实,HOLD_isST_amount缺口,0,'
            f'"缺口日:isST/amount未核实,候选与入场价留空,不得回填编价;纸面HOLD 0/30"')
parsed = next(csv.DictReader(io.StringIO(text.splitlines()[0] + "\n" + HOLD_ROW)))
print("would_append_row", HOLD_ROW)
print("would_append_fields 日期=", parsed["日期"], "信号日=", repr(parsed["信号日"]),
      "代码=", repr(parsed["代码"]), "名称=", repr(parsed["名称"]),
      "入场价=", repr(parsed["入场价"]), "是否涨停买不进=", parsed["是否涨停买不进"],
      "状态=", parsed["状态"], "计入纸面计数=", parsed["计入纸面计数"])

# 1) Right now (pre-16:40 on 12-18): real append must be refused, dry-run only
decision_ok_now = not (now.strftime("%Y-%m-%d") == TODAY and now.time() < DECISION)
v_now = guard_integrated(TODAY, TODAY, dates, decision_ok=decision_ok_now)
print("check1_now_before_1640 new=", TODAY, "decision_ok=", decision_ok_now, v_now)

# 2) Simulated at/after 16:40 today: ACCEPT on in-memory copy only
copy_text = text if text.endswith("\n") else text + "\n"
v_1640 = guard_integrated(TODAY, TODAY, dates, decision_ok=True)
print("check2_simulated_at_1640 new=", TODAY, "decision_ok= True", v_1640)
old = copy_text
copy_text = old + HOLD_ROW + "\n"  # memory only
copy_dates = [r["日期"] for r in csv.DictReader(io.StringIO(copy_text))]
print("  in_memory_copy_rows", len(copy_dates), "prefix_property=", copy_text.startswith(old))

# 3) Replay after append (double fire / re-run) -> reject
v_replay = guard_integrated(TODAY, TODAY, copy_dates, decision_ok=True)
print("check3_replay_after_append new=", TODAY, v_replay)
v_replay_old = guard_integrated("2026-12-16", TODAY, dates, decision_ok=True)
print("check3b_replay_existing_1216 new= 2026-12-16", v_replay_old)

# 4) Blank-day backfill 12-17 (past, after last row) -> reject, no backfill
v_backfill = guard_integrated("2026-12-17", TODAY, dates, decision_ok=True)
print("check4_backfill_blank_1217 new= 2026-12-17", v_backfill)

hash_after = sha(REAL)
print("real_ledger_hash_after", hash_after[:16], "unchanged=", hash_before == hash_after)
print("real_rows_after", len(list(csv.DictReader(io.StringIO(REAL.read_text(encoding='utf-8'))))))

ok = (v_now.startswith("REJECT before_decision_time") if not decision_ok_now
      else v_now.startswith("ACCEPT"))
ok = ok and v_1640.startswith("ACCEPT") and v_replay.startswith("REJECT") \
    and v_replay_old.startswith("REJECT") and v_backfill.startswith("REJECT") \
    and hash_before == hash_after and TODAY not in dates and "2026-12-17" not in dates \
    and parsed["计入纸面计数"] == "0" and parsed["代码"] == "" \
    and parsed["状态"] == "HOLD_isST_amount缺口"
print("precheck_6532", "PASS" if ok else "FAIL",
      "16:40前拒绝真落(仅dry-run)/16:40模拟ACCEPT落HOLD空白行counted=0/重放拒绝/12-17回填拒绝;真账本未写,16:40后真落行另行核对")
print("formal_pass=0")
assert ok
