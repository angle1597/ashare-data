#!/usr/bin/env python3
"""7282 locked copy of formal_append_548_632_v3.py: flock on ledger+.lock for whole --apply run + pid-unique tmp; logic unchanged."""
"""548/632 formal paper leg append guard v3 (7275, supersedes 7274 v2).

7275 fences (weekday holidays, calendar coverage):
- 632 signal_date must be a trading day in trading_calendar.py
  (2026-12-23..2027-12-31, State Council notices): holiday ->
  reject holiday_signal (2027-01-01 leg would HOLD forever);
  outside coverage -> reject calendar_coverage (fail-closed,
  update calendar first, never guess).
- 548 entry_date = next trading day after pubDate per calendar
  (pubDate itself may be weekend/holiday, not fenced); entry
  outside coverage -> reject calendar_coverage; entry already in
  daily bars -> reject as before; deadline = entry_date 09:30
  (calendar-known entry replaces the +3-day fallback inside
  coverage; recording any time before entry open is live).

7274 v2 fences retained below.

7274 fences (weekend/holiday signal dates):
- 632 signal_date on Sat/Sun -> reject weekend_signal (a Saturday leg
  passes the 09:30 deadline check yet can never settle: no Saturday
  bar, settle HOLDs forever; 7272 spec wrongly called weekend runs
  harmless). 548 pubDate may legitimately be a weekend, not fenced.
- 632 signal_date already in daily bars -> reject
  signal_already_in_daily: at a genuine pre-open recording the signal
  day has no bar yet (bars land that evening), so its presence proves
  the entry open is already known whatever recorded_at claims.
  Same fence for 548 when its entry_date is already in daily bars.
  This also fences weekday-holiday bookings one run later: a holiday
  signal never enters daily, stays pending/HOLD and must be struck
  manually, never counted (no local future trading calendar exists).

7269 guard retained below.

Gap closed: formal_append.py only appends 62; its docstring says 548/632
are "appended manually if a formal candidate appears". Manual append has
no timeliness guard. 632 entry is signal_date OPEN (signal_date already
mapped pre->same day, intra/post->next trade day by ann632_daily.bucket),
so a leg recorded at 17:40 on signal_date backfills an entry price that
already happened: retrospective, not live paper (paper-shadow/SPEC.md
calls exactly this B-grade, never convertible). 548 entry is first trade
day after pubDate at open, so recording on pubDate evening is live.

Guard (fail-closed, reject + report, never backfill):
- line in {548,632}; signal_date >= 2026-12-21 (wired-from).
- 632: recorded_at < signal_date 09:30.
- 548: entry_date = first trade day > signal_date from daily calendar;
  if entry_date known, recorded_at < entry_date 09:30; if calendar does
  not reach entry yet, recorded date must be <= signal_date+3 calendar
  days AND entry unknown is reported (next run re-checks; leg stays
  pending_entry and settle_all HOLDs until entry row exists).
  Simpler fail-closed alternative rejected: requiring known entry would
  block every pubDate-evening recording, the only live window.
- leg_id = f"{line}-{signal_date}-{code}" idempotent; duplicates skipped.
- Only appends pending_entry rows in formal_ledger COLS; never edits
  existing rows, never fills prices (settle_all.py does that).
Default dry-run; --apply appends. Candidates CSV columns:
line,signal_date,code[,note]. recorded_at is wall clock Asia/Shanghai
unless --recorded-at given (tests / pre-open scan timestamp).
"""
import argparse, datetime as dt, hashlib, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trading_calendar as tcal

COLS = ["leg_id", "line", "signal_date", "code", "entry_date", "entry_price",
        "entry_kind", "exit_date", "exit_price", "net_ret", "status",
        "missing_fields", "proxy_fields", "recorded_at", "spec_ref", "note"]
WIRED_FROM = "2026-12-21"
ENTRY_KIND = {"548": "next_open", "632": "signal_open"}


def judge(cands, ledger, trade_days, recorded_at):
    """Return (new_rows, rejects list of (leg_id, reason)). Pure."""
    seen = set(ledger["leg_id"].astype(str)) if len(ledger) else set()
    new, rejects = [], []
    for _, c in cands.iterrows():
        line, sig = str(c["line"]), str(c["signal_date"])[:10]
        code = str(c["code"]).zfill(6)
        leg_id = f"{line}-{sig}-{code}"
        if line not in ENTRY_KIND:
            rejects.append((leg_id, f"unknown_line={line}")); continue
        if sig < WIRED_FROM:
            rejects.append((leg_id, f"signal_before_wired_from={sig}")); continue
        if leg_id in seen:
            rejects.append((leg_id, "duplicate_leg_id")); continue
        if line == "632":
            if dt.date.fromisoformat(sig).weekday() >= 5:
                rejects.append((leg_id, f"weekend_signal={sig}")); continue
            td = tcal.is_trading_day(dt.date.fromisoformat(sig))
            if td is None:
                rejects.append((leg_id, f"calendar_coverage signal={sig} "
                                        f"cover={tcal.COVER_START}..{tcal.COVER_END}")); continue
            if not td:
                rejects.append((leg_id, f"holiday_signal={sig}")); continue
            if sig in set(trade_days):
                rejects.append((leg_id, f"signal_already_in_daily={sig}")); continue
            deadline = dt.datetime.fromisoformat(sig + " 09:30")
            entry_note = f"entry={sig} open"
        else:
            entry_d = tcal.next_trading_day(dt.date.fromisoformat(sig))
            if entry_d is None:
                rejects.append((leg_id, f"calendar_coverage pubdate={sig} "
                                        f"cover={tcal.COVER_START}..{tcal.COVER_END}")); continue
            entry = entry_d.isoformat()
            if entry in set(trade_days):  # entry bar exists => open known
                rejects.append((leg_id, f"entry_already_in_daily={entry}")); continue
            deadline = dt.datetime.fromisoformat(entry + " 09:30")
            entry_note = f"entry={entry} open"
        if recorded_at >= deadline:
            rejects.append((leg_id, f"late_recording recorded_at={recorded_at:%Y-%m-%d %H:%M} "
                                    f"deadline={deadline:%Y-%m-%d %H:%M} {entry_note}")); continue
        seen.add(leg_id)
        new.append({
            "leg_id": leg_id, "line": line, "signal_date": sig, "code": code,
            "entry_date": "", "entry_price": "", "entry_kind": ENTRY_KIND[line],
            "exit_date": "", "exit_price": "", "net_ret": "",
            "status": "pending_entry", "missing_fields": "", "proxy_fields": "",
            "recorded_at": recorded_at.strftime("%Y-%m-%d %H:%M"),
            "spec_ref": f"paper-shadow/SPEC.md#{line}",
            "note": (str(c.get("note") or "") + f";{entry_note};hold5d;cost0.5%;"
                     "live_recorded_guard_7269_7274_7275").strip(";")})
    return new, rejects


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", required=True)
    ap.add_argument("--ledger", default=os.path.expanduser(
        "~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv"))
    ap.add_argument("--daily", default=os.path.expanduser(
        "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
    ap.add_argument("--recorded-at", default=None,
                    help="'YYYY-MM-DD HH:MM' Asia/Shanghai; default now")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    recorded_at = (dt.datetime.fromisoformat(a.recorded_at) if a.recorded_at
                   else dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).replace(tzinfo=None))
    cands = pd.read_csv(a.candidates, dtype=str, keep_default_na=False)
    ledger = pd.read_csv(a.ledger, dtype=str, keep_default_na=False)
    trade_days = sorted(pd.read_csv(a.daily, usecols=["date"], dtype=str)["date"].unique())
    sha0 = hashlib.sha256(open(a.ledger, "rb").read()).hexdigest()
    new, rejects = judge(cands, ledger, trade_days, recorded_at)
    for leg_id, reason in rejects:
        print(f"REJECT {leg_id} {reason}")
    print(f"APPEND548632 candidates={len(cands)} new={len(new)} rejects={len(rejects)} "
          f"recorded_at={recorded_at:%Y-%m-%d %H:%M} daily_maxdate={trade_days[-1]} "
          f"apply={a.apply} ledger_sha256_before={sha0[:12]}")
    if a.apply and new:
        out = pd.concat([ledger, pd.DataFrame(new, columns=COLS)], ignore_index=True)
        tmp = f"{a.ledger}.tmp{os.getpid()}"
        out.to_csv(tmp, index=False)
        os.replace(tmp, a.ledger)
        sha1 = hashlib.sha256(open(a.ledger, "rb").read()).hexdigest()
        print(f"APPEND548632 applied rows={len(out)} ledger_sha256_after={sha1[:12]}")
    return 0


# 7282: serialize ledger writers. All three writers read-modify-write the
# sole formal ledger with the same tmp name and no lock; overlapping runs
# (17:40 sequence vs manual rerun vs 09:10 runner append) lose legs.
import fcntl as _fcntl
_LOCK_FD = None
def _acquire_ledger_lock():
    global _LOCK_FD
    if "--apply" not in sys.argv:
        return
    ledger = os.path.expanduser(
        "~/workspace/goals/goal-4/hidden_files/paper-formal/formal_ledger.csv")
    if "--ledger" in sys.argv:
        ledger = sys.argv[sys.argv.index("--ledger") + 1]
    _LOCK_FD = open(ledger + ".lock", "a+")
    _fcntl.flock(_LOCK_FD, _fcntl.LOCK_EX)  # held until process exit

if __name__ == "__main__":
    _acquire_ledger_lock()
    sys.exit(main())
