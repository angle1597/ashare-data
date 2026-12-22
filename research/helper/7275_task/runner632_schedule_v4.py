#!/usr/bin/env python3
"""632 evening/pre-open schedule runner v4 (7275, supersedes 7274 v3).

7275 fixes (weekday-holiday booking + long-break notice lookback):
1. Holiday preopen refuse: 7274 left weekday holidays undetectable
   (no local future calendar); 2027-01-01 Fri preopen would confirm
   signal_date=2027-01-01 and book a leg with no bar ever (settle
   HOLD forever, manual strike). v4 loads trading_calendar.py
   (State Council 2026/2027 notices, coverage 2026-12-23..2027-12-31)
   and refuses holiday preopen; outside coverage also refuses
   (fail-closed, update calendar, never guess). Evening provisional
   preview still allowed.
2. Dynamic notice lookback: 7274 fixed today-3..today misses break
   disclosures after long holidays (2027-02-15 preopen needs notice
   02-04..02-15; fixed 4 fetched only 02-12..02-15, losing the
   Feb-4-evening and in-break disclosures whose signal is 02-15).
   v4 fetches min(today-3, prev_trading_day)..today.
3. Append default -> formal_append_548_632_v3.py (holiday/coverage
   fences at booking layer too, defence in depth).

7274 v3 fixes retained below.

7274 fixes (weekend/holiday-adjacent booking path):
1. Weekend preopen refuse: 7272 SCHEDULE_SPEC claimed weekend runs are
   harmless, but confirm-date=today on Sat/Sun books a leg with
   signal_date=Saturday (7269 deadline Sat 09:30 passes); settle then
   HOLDs forever (no Saturday bar) and the real Monday leg is a
   different leg_id, so dedup does not save it. v3 refuses Sat/Sun
   preopen outright (evening provisional preview still allowed).
   Weekday holidays remain unknowable from local files (no future
   trading calendar); residual risk is fenced by append v2
   (7274 formal_append_548_632_v2: weekend signal reject +
   signal/entry already in daily bars reject).
2. Preopen EM notice lookback: evening disclosures carry next-day
   notice_date, so Monday preopen fetching only Monday notice misses
   Fri-evening (notice Sat) and weekend (notice Sun/Mon) disclosures
   unless the increment table already caught them (7271 proved it
   lags). v3 preopen fetches notice dates today-3..today (funnel
   dedups by art_code; any 403/429 stops the step, no retry).

7273 v2 fixes retained below.

7272 audit findings fixed here:
1. Timezone: 7272 used naive local time. This VM runs Etc/UTC, so a
   scheduler firing 09:10/20:30 Asia/Shanghai (=01:10/12:30 UTC) hit
   REFUSE every day. v2 clock is always Asia/Shanghai (zoneinfo);
   --now is Shanghai wall time (tests), --now-utc is a UTC instant.
2. Stale candidates: funnel632_provisional only writes --candidates-out
   when rows>0, so a zero-candidate morning left yesterday's
   candidates632.csv in place and 7272 would append that stale file
   under a fresh recorded_at. v2 truncates the candidates file to
   header-only before the funnel step and skips append when 0 rows.
3. Backdated recorded_at: 7272 stamped recorded_at at plan time; a slow
   EM refresh crossing 09:25/09:30 would still book with the early
   stamp. v2 stamps recorded_at when the append step actually starts
   and hard-aborts if that moment is >=09:25 Shanghai.
4. No step timeout in 7272: a hung EM fetch held the preopen window.
   v2 caps each step (--step-timeout, default 600s) and stops on
   timeout/non-zero, no retry (403/429 included).
Window semantics unchanged: evening[19:00,24:00) provisional only,
never appends; preopen[08:30,09:25) refresh+confirm+7269 append;
else refuse exit 2. Default dry-run; --apply executes.
"""
import argparse, datetime as dt, os, subprocess, sys, time
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trading_calendar as tcal

SH = ZoneInfo("Asia/Shanghai")
HERE = os.path.dirname(os.path.abspath(__file__))
HEADER = "line,signal_date,code,note\n"


def window(now_sh):
    t = now_sh.time()
    if dt.time(19, 0) <= t <= dt.time(23, 59, 59):
        return "evening"
    if dt.time(8, 30) <= t <= dt.time(9, 24, 59):
        return "preopen"
    return None


class Clock:
    """Shanghai clock; --now base advances with real elapsed time so a
    slow step crossing the deadline is seen by later checks."""

    def __init__(self, base_sh=None):
        self.base = base_sh
        self.t0 = time.monotonic()

    def now(self):
        if self.base is None:
            return dt.datetime.now(SH)
        return self.base + dt.timedelta(seconds=time.monotonic() - self.t0)


def funnel_step(mode, now_sh, a):
    today = now_sh.date().isoformat()
    if mode == "evening":
        nxt = (now_sh.date() + dt.timedelta(days=1)).isoformat()
        return [a.python, a.funnel, "--em-notice-date", nxt]
    cmd = [a.python, a.funnel]
    for d in tcal.notice_lookback_dates(now_sh.date()):
        cmd += ["--em-notice-date", d]  # break-long lookback, dedup in funnel
    return cmd + ["--confirm-date", today, "--candidates-out", a.candidates,
                  "--recorded-at", now_sh.strftime("%Y-%m-%d %H:%M:%S")]


def count_candidates(path):
    if not os.path.exists(path):
        return 0
    with open(path, encoding="utf-8") as f:
        lines = [ln for ln in f.read().splitlines() if ln.strip()]
    return max(0, len(lines) - 1)


def run_step(cmd, timeout):
    print("STEP", " ".join(cmd), flush=True)
    try:
        r = subprocess.run(cmd, timeout=timeout)
    except subprocess.TimeoutExpired:
        print(f"STOP step timeout>{timeout}s: {' '.join(cmd)} (no retry)")
        return 124
    if r.returncode != 0:
        print(f"STOP step failed rc={r.returncode}: {' '.join(cmd)} (no retry)")
    return r.returncode


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--now", help="Shanghai wall time YYYY-MM-DD HH:MM:SS (tests)")
    p.add_argument("--now-utc", help="UTC instant YYYY-MM-DD HH:MM:SS (tests)")
    p.add_argument("--apply", action="store_true")
    p.add_argument("--python", default=sys.executable)
    p.add_argument("--funnel", default=os.path.join(
        HERE, "..", "7271_task", "funnel632_provisional.py"))
    p.add_argument("--append", default=os.path.join(
        HERE, "formal_append_548_632_v3.py"))
    p.add_argument("--candidates", default=os.path.join(HERE, "candidates632.csv"))
    p.add_argument("--step-timeout", type=float, default=600)
    a = p.parse_args()

    if a.now:
        base = dt.datetime.fromisoformat(a.now).replace(tzinfo=SH)
    elif a.now_utc:
        base = dt.datetime.fromisoformat(a.now_utc).replace(
            tzinfo=dt.timezone.utc).astimezone(SH)
    else:
        base = None
    clock = Clock(base)
    now = clock.now()
    mode = window(now)
    if mode is None:
        print(f"REFUSE now_shanghai={now:%Y-%m-%d %H:%M:%S} outside "
              "evening[19:00,24:00)/preopen[08:30,09:25); no step run, "
              "nothing backfilled")
        return 2
    if mode == "preopen" and tcal.is_trading_day(now.date()) is not True:
        print(f"REFUSE non-trading preopen now_shanghai={now:%Y-%m-%d %H:%M:%S} "
              f"trading_day={tcal.is_trading_day(now.date())} "
              f"calendar_coverage={tcal.COVER_START}..{tcal.COVER_END}; "
              "signal_date would be a non-trading day (or calendar "
              "unknown), leg would HOLD forever; next trading day "
              "preopen lookback covers break disclosures")
        return 2
    if mode == "preopen" and now.weekday() >= 5:
        print(f"REFUSE weekend preopen now_shanghai={now:%Y-%m-%d %H:%M:%S} "
              f"weekday={now.weekday()}; signal_date would be a non-trading "
              "day, leg would HOLD forever; Monday preopen lookback "
              "covers Fri-evening/weekend disclosures")
        return 2
    print(f"mode={mode} now_shanghai={now:%Y-%m-%d %H:%M:%S} apply={a.apply}")
    cmd = funnel_step(mode, now, a)
    if mode == "evening":
        print("STEP", " ".join(cmd))
        print("evening: provisional only, append forbidden (signal day unconfirmed)")
        if not a.apply:
            print("dry-run: nothing executed")
            return 0
        rc = run_step(cmd, a.step_timeout)
        print("all steps ok" if rc == 0 else "stopped")
        return rc
    # preopen
    append_preview = [a.python, a.append, "--candidates", a.candidates,
                      "--recorded-at", "<append-start Shanghai time>", "--apply"]
    print("STEP", " ".join(cmd))
    print("STEP", " ".join(append_preview))
    if not a.apply:
        print("dry-run: nothing executed")
        return 0
    # kill stale candidates before funnel: zero-row mornings must append 0
    with open(a.candidates, "w", encoding="utf-8") as f:
        f.write(HEADER)
    rc = run_step(cmd, a.step_timeout)
    if rc != 0:
        return rc
    n = count_candidates(a.candidates)
    print(f"candidates rows={n}")
    if n == 0:
        print("zero candidates: append skipped (stale file already cleared)")
        return 0
    start = clock.now()
    if start.time() >= dt.time(9, 25):
        print(f"ABORT append start {start:%H:%M:%S} Shanghai >=09:25; "
              "leg lost rather than backdated")
        return 2
    rc = run_step([a.python, a.append, "--candidates", a.candidates,
                   "--recorded-at", start.strftime("%Y-%m-%d %H:%M:%S"),
                   "--apply"], a.step_timeout)
    print("all steps ok" if rc == 0 else "stopped")
    return rc


if __name__ == "__main__":
    sys.exit(main())
