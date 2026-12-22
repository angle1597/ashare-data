#!/usr/bin/env python3
"""632 evening/pre-open schedule runner (7272).

Gap closed: 7271 left 632 live chain complete but unscheduled. This runner
is the single entry point a scheduler calls twice per trading day; it owns
the time-window guards so a late/early/manual run can never backfill:
- evening 19:00-23:59: EM refresh + provisional funnel only, NEVER appends
  (signal day not confirmed, candidates would be guesswork).
- preopen 08:30-09:24: refresh + provisional + --confirm-date today +
  7269 guard append. Hard stop 09:25 (5 min before 7269's 09:30 deadline);
  at/after 09:25 refuses everything, leg is lost rather than backfilled.
- any other time: refuse, print reason, exit 2.
Default dry-run prints the exact step commands; --apply executes them in
order, stopping on first non-zero step (403/429 from EM refresh included:
stop, record, no retry). Step scripts are arguments so the scheduler can
point at repo or local copies; defaults are repo paths.
"""
import argparse, datetime as dt, subprocess, sys

def window(now):
    t = now.time()
    if dt.time(19,0) <= t <= dt.time(23,59,59): return "evening"
    if dt.time(8,30) <= t <= dt.time(9,24,59): return "preopen"
    return None

def plan(mode, now, a):
    today = now.date().isoformat()
    nxt = (now.date()+dt.timedelta(days=1)).isoformat()
    steps = []
    if mode == "evening":
        steps.append([a.python, a.funnel, "--em-notice-date", nxt])
    else:
        steps.append([a.python, a.funnel, "--em-notice-date", today,
                      "--confirm-date", today,
                      "--candidates-out", a.candidates,
                      "--recorded-at", now.strftime("%Y-%m-%d %H:%M:%S")])
        steps.append([a.python, a.append, "--candidates", a.candidates,
                      "--recorded-at", now.strftime("%Y-%m-%d %H:%M:%S"), "--apply"])
    return steps

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--now", help="override clock YYYY-MM-DD HH:MM:SS (tests)")
    p.add_argument("--apply", action="store_true")
    p.add_argument("--python", default="python3")
    p.add_argument("--funnel", default="research/helper/7271_task/funnel632_provisional.py")
    p.add_argument("--append", default="research/helper/7269_task/formal_append_548_632.py")
    p.add_argument("--candidates", default="candidates632.csv")
    a = p.parse_args()
    now = dt.datetime.fromisoformat(a.now) if a.now else dt.datetime.now()
    mode = window(now)
    if mode is None:
        print(f"REFUSE now={now} outside evening[19:00,24:00)/preopen[08:30,09:25); no step run, nothing backfilled")
        return 2
    steps = plan(mode, now, a)
    print(f"mode={mode} now={now} apply={a.apply} steps={len(steps)}")
    for s in steps: print("STEP", " ".join(s))
    if mode == "evening":
        print("evening: provisional only, append forbidden (signal day unconfirmed)")
    if not a.apply:
        print("dry-run: nothing executed"); return 0
    for s in steps:
        r = subprocess.run(s)
        if r.returncode != 0:
            print(f"STOP step failed rc={r.returncode}: {' '.join(s)} (no retry)")
            return r.returncode
    print("all steps ok"); return 0

if __name__ == "__main__":
    sys.exit(main())
