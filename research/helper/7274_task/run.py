#!/usr/bin/env python3
"""7274 acceptance: weekend 632 booking hole + Monday notice lookback.

Old chain proof: 7271 confirm_candidates with confirm_date=Saturday
2026-12-26 (Fri-evening disclosure) emits a candidate, and 7269 judge
accepts it (deadline Sat 09:30) -> leg signal_date=Saturday, which
settle can never fill (no Saturday bar) = permanent HOLD pollution,
and Monday's real leg has a different leg_id so dedup misses it.
New chain: runner v3 refuses weekend preopen, append v2 rejects
weekend/already-in-daily signals, Monday preopen fetches notice
dates Fri..Mon (Fri-evening disclosure carries Saturday notice).
Real ledger read-only, sha checked.
"""
import datetime as dt, hashlib, importlib.util, os, subprocess, sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/"
                         "helper-loop-20261223-0147")
LEDGER = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/"
                            "paper-formal/formal_ledger.csv")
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
trade_days = ["2026-12-21", "2026-12-22", "2026-12-23",
              "2026-12-24", "2026-12-25"]  # Mon..Fri, maxdate Fri
cand_sat = pd.DataFrame([dict(line="632", signal_date="2026-12-26",
                              code="600001", note="synthetic")])
sat_0910 = dt.datetime(2026, 12, 26, 9, 10)

# 1. old chain books the Saturday leg (hole proof)
old_append = load("append7269", os.path.join(
    OLD, "7269_task_formal_append_548_632.py"))
new, rej = old_append.judge(cand_sat, ledger, trade_days, sat_0910)
check("old_7269_books_saturday_leg", len(new) == 1 and not rej,
      f"new={len(new)} rejects={rej}")

# 2. append v2 rejects weekend / already-in-daily, keeps legit paths
v2 = load("append_v2", os.path.join(HERE, "formal_append_548_632_v2.py"))
new, rej = v2.judge(cand_sat, ledger, trade_days, sat_0910)
check("v2_rejects_weekend_signal",
      not new and "weekend_signal" in rej[0][1], str(rej))
cand_past = pd.DataFrame([dict(line="632", signal_date="2026-12-25",
                               code="600001", note="synthetic")])
new, rej = v2.judge(cand_past, ledger, trade_days,
                    dt.datetime(2026, 12, 25, 9, 10))
check("v2_rejects_signal_already_in_daily",
      not new and "signal_already_in_daily" in rej[0][1], str(rej))
cand_mon = pd.DataFrame([dict(line="632", signal_date="2026-12-28",
                              code="600001", note="synthetic")])
new, rej = v2.judge(cand_mon, ledger, trade_days,
                    dt.datetime(2026, 12, 28, 9, 10))
check("v2_accepts_monday_preopen", len(new) == 1 and not rej, str(rej))
cand_548wknd = pd.DataFrame([dict(line="548", signal_date="2026-12-26",
                                  code="600001", note="synthetic")])
new, rej = v2.judge(cand_548wknd, ledger, trade_days,
                    dt.datetime(2026, 12, 26, 20, 0))
check("v2_548_weekend_pubdate_not_fenced", len(new) == 1, str(rej))
cand_548late = pd.DataFrame([dict(line="548", signal_date="2026-12-24",
                                  code="600001", note="synthetic")])
new, rej = v2.judge(cand_548late, ledger, trade_days,
                    dt.datetime(2026, 12, 24, 20, 0))
check("v2_548_entry_already_in_daily_rejected",
      not new and "entry_already_in_daily" in rej[0][1], str(rej))

# 3. runner v3 windows (dry-run prints only)
def runner(now):
    r = subprocess.run([sys.executable,
                        os.path.join(HERE, "runner632_schedule_v3.py"),
                        "--now", now], capture_output=True, text=True)
    return r.returncode, r.stdout

rc, out = runner("2026-12-26 09:10:00")  # Saturday
check("runner_sat_preopen_refused", rc == 2 and "REFUSE weekend" in out,
      out.strip().splitlines()[0] if out.strip() else "")
rc, out = runner("2026-12-27 09:10:00")  # Sunday
check("runner_sun_preopen_refused", rc == 2 and "REFUSE weekend" in out)
rc, out = runner("2026-12-28 09:10:00")  # Monday
dates = [ln for ln in out.splitlines() if "--em-notice-date" in ln]
check("runner_mon_preopen_lookback_4_notice_dates",
      rc == 0 and all(d in out for d in
                      ("2026-12-25", "2026-12-26", "2026-12-27",
                       "2026-12-28")) and "formal_append_548_632_v2" in out,
      dates[0] if dates else out[:200])
rc, out = runner("2026-12-23 09:10:00")  # Wednesday normal
check("runner_wed_preopen_ok", rc == 0 and "mode=preopen" in out)
rc, out = runner("2026-12-26 20:30:00")  # Saturday evening preview
check("runner_sat_evening_preview_allowed",
      rc == 0 and "mode=evening" in out)

sha1 = hashlib.sha256(open(LEDGER, "rb").read()).hexdigest()
print(f"ledger rows {len(ledger)} sha before {sha0[:12]} after "
      f"{sha1[:12]} unchanged {sha0 == sha1}")
check("ledger_untouched", sha0 == sha1 and len(ledger) == 33)
print(f"cases {sum(ok)}/{len(ok)}")
sys.exit(0 if all(ok) else 1)
