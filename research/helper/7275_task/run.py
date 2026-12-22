#!/usr/bin/env python3
"""7275 acceptance: weekday-holiday booking hole + long-break lookback.

7274 residual: no future trading calendar, so 2027-01-01 (Fri, New
Year) preopen confirms signal_date=2027-01-01 and books a leg that
never gets a bar (settle HOLD forever). Also 7274 fixed 4-day notice
lookback loses break disclosures: 2027-02-15 preopen fetched notice
02-12..02-15 only, missing Feb-4-evening (notice 02-05) and in-break
disclosures whose signal day is 02-15.
7275: trading_calendar.py (State Council 2026/2027 notices, coverage
2026-12-23..2027-12-31, 18 weekday closures in 2027), runner v4
refuses holiday/out-of-coverage preopen + dynamic lookback
min(today-3, prev_trading_day)..today, append v3 rejects
holiday_signal/calendar_coverage and derives 548 entry from calendar.
Real ledger read-only, sha checked.
"""
import datetime as dt, hashlib, importlib.util, os, subprocess, sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/"
                         "helper-loop-20261223-0217/7274_task")
LEDGER = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/"
                            "paper-formal/formal_ledger.csv")
sys.path.insert(0, HERE)
import trading_calendar as tcal
ok = []


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def check(name, cond, extra=""):
    ok.append(cond)
    print(name, "OK" if cond else "FAIL", extra)


sha0 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
ledger = pd.read_csv(LEDGER, dtype=str, keep_default_na=False)
trade_days = ["2026-12-21", "2026-12-22"]  # daily maxdate 12-22

# calendar facts
check("cal_18_weekday_closures_2027", len(tcal.HOLIDAYS_2027) == 18
      and all(dt.date.fromisoformat(d).weekday() < 5
              for d in tcal.HOLIDAYS_2027))
check("cal_dec25_2026_trading_jan1_2027_holiday",
      tcal.is_trading_day(dt.date(2026, 12, 25)) is True
      and tcal.is_trading_day(dt.date(2027, 1, 1)) is False
      and tcal.is_trading_day(dt.date(2028, 1, 3)) is None)
lb = tcal.notice_lookback_dates(dt.date(2027, 2, 15))
check("lookback_spring_festival_12_dates", len(lb) == 12
      and lb[0] == "2027-02-04" and "2027-02-05" in lb
      and lb[-1] == "2027-02-15", str(lb))
lb = tcal.notice_lookback_dates(dt.date(2026, 12, 28))
check("lookback_normal_monday_unchanged_4", lb == [
    "2026-12-25", "2026-12-26", "2026-12-27", "2026-12-28"], str(lb))
lb = tcal.notice_lookback_dates(dt.date(2027, 1, 4))
check("lookback_new_year_from_dec31", lb[0] == "2026-12-31"
      and len(lb) == 5, str(lb))

# old chain books the holiday leg (hole proof)
cand_hol = pd.DataFrame([dict(line="632", signal_date="2027-01-01",
                              code="600001", note="synthetic")])
old_append = load("append_v2", os.path.join(
    OLD, "formal_append_548_632_v2.py"))
new, rej = old_append.judge(cand_hol, ledger, trade_days,
                            dt.datetime(2027, 1, 1, 9, 10))
check("old_v2_books_holiday_leg", len(new) == 1 and not rej,
      f"new={len(new)} rejects={rej}")

# append v3 fences
v3 = load("append_v3", os.path.join(HERE, "formal_append_548_632_v3.py"))
new, rej = v3.judge(cand_hol, ledger, trade_days,
                    dt.datetime(2027, 1, 1, 9, 10))
check("v3_rejects_holiday_signal",
      not new and "holiday_signal" in rej[0][1], str(rej))
cand_feb15 = pd.DataFrame([dict(line="632", signal_date="2027-02-15",
                                code="600001", note="synthetic")])
new, rej = v3.judge(cand_feb15, ledger, trade_days,
                    dt.datetime(2027, 2, 15, 9, 10))
check("v3_accepts_post_break_monday", len(new) == 1 and not rej, str(rej))
cand_548hol = pd.DataFrame([dict(line="548", signal_date="2027-01-01",
                                 code="600001", note="synthetic")])
new, rej = v3.judge(cand_548hol, ledger, trade_days,
                    dt.datetime(2027, 1, 1, 20, 0))
check("v3_548_holiday_pubdate_entry_jan4",
      len(new) == 1 and "entry=2027-01-04" in new[0]["note"], str(rej))
cand_548late = pd.DataFrame([dict(line="548", signal_date="2026-12-31",
                                  code="600001", note="synthetic")])
new, rej = v3.judge(cand_548late, ledger, trade_days,
                    dt.datetime(2027, 1, 4, 9, 35))
check("v3_548_after_entry_open_rejected",
      not new and "late_recording" in rej[0][1], str(rej))
cand_2028 = pd.DataFrame([dict(line="632", signal_date="2028-01-03",
                               code="600001", note="synthetic")])
new, rej = v3.judge(cand_2028, ledger, trade_days,
                    dt.datetime(2028, 1, 3, 9, 10))
check("v3_rejects_outside_calendar_coverage",
      not new and "calendar_coverage" in rej[0][1], str(rej))

# runner v4 windows (dry-run prints only)
def runner(now):
    r = subprocess.run([sys.executable,
                        os.path.join(HERE, "runner632_schedule_v4.py"),
                        "--now", now], capture_output=True, text=True)
    return r.returncode, r.stdout

rc, out = runner("2027-01-01 09:10:00")  # Friday holiday
check("runner_holiday_preopen_refused",
      rc == 2 and "REFUSE non-trading" in out,
      out.strip().splitlines()[0] if out.strip() else "")
rc, out = runner("2027-02-15 09:10:00")  # post-Spring-Festival Monday
check("runner_feb15_lookback_includes_feb4_feb5",
      rc == 0 and "--em-notice-date 2027-02-04" in out
      and "--em-notice-date 2027-02-05" in out
      and "formal_append_548_632_v3" in out)
rc, out = runner("2026-12-28 09:10:00")  # normal Monday unchanged
check("runner_dec28_lookback_4_unchanged", rc == 0
      and out.count("--em-notice-date") == 4
      and "--em-notice-date 2026-12-25" in out)
rc, out = runner("2028-01-03 09:10:00")  # Monday, calendar expired
check("runner_outside_coverage_refused",
      rc == 2 and "REFUSE non-trading" in out)
rc, out = runner("2027-01-01 20:30:00")  # holiday evening preview
check("runner_holiday_evening_preview_allowed",
      rc == 0 and "mode=evening" in out)

sha1 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
print(f"ledger rows {len(ledger)} sha before {sha0[:12]} after "
      f"{sha1[:12]} unchanged {sha0 == sha1}")
check("ledger_untouched", sha0 == sha1 and len(ledger) == 33)
print(f"cases {sum(ok)}/{len(ok)}")
sys.exit(0 if all(ok) else 1)
