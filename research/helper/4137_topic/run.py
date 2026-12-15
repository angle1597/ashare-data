#!/usr/bin/env python3
"""4137 62纸面信号复核（续） (按4132口径, fail-closed记账, 不下单).

Deterministic gate check:
- Streams local data-3y mainboard daily csv.gz, reports max_date and
  per-date isST non-null counts for the last panel dates.
- Checks for a 2026-12-15 gap file (today's bars).
- Formal signal requires PIT isST complete on prev_day (2026-12-14)
  AND engine cache extended to signal day. Otherwise fail-closed:
  formal_signal=0, verdict=NO_GO_FAIL_CLOSED, paper 0/30, orders=0.
- Shadow candidates are carried from 4132 (origin 4122) only, labelled UNVERIFIED;
  burst gate (cand>20) is reported from that shadow count, not re-derived.
No orders, no real money, no parameter search. Trial count = 1 gate review.
"""
import csv
import gzip
import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone

CST = timezone(timedelta(hours=8))
DATA = os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
GAP_TODAY = os.path.expanduser("~/workspace/data-3y/gap_20261215.csv")

# Reference constants from 4132 report (2026-12-15 10:59:11 CST, shadow carried from 4127/4122), UNVERIFIED here
REF = {
    "ref_run": "2026-12-15_10:59:11",
    "engine_end": "2026-12-08",
    "shadow_elig_1214": 2836,
    "shadow_cand_1214": 3,
    "shadow_cands": "sh603380,sz001234,sz001368",
    "burst_gt20": False,
    "burst_margin": 17,
    "formal_4132": 0,
}


def main():
    now = datetime.now(CST)
    phase = "intraday" if (9, 30) <= (now.hour, now.minute) <= (15, 0) else "off_hours"
    print(f"RUN_AT_CST {now:%Y-%m-%d %H:%M:%S} phase={phase}")
    print("task=4137_62_paper_signal_review_cont ref=4132 trial_count=1")

    gap_exists = os.path.exists(GAP_TODAY)
    print(f"gap_20261215.csv {'EXISTS' if gap_exists else 'MISSING_UNVERIFIED'}")

    rows = 0
    per_date = defaultdict(lambda: [0, 0])  # date -> [rows, isST_nonnull]
    syms = set()
    with gzip.open(DATA, "rt", newline="") as f:
        for r in csv.DictReader(f):
            rows += 1
            syms.add(r["symbol"])
            d = per_date[r["date"]]
            d[0] += 1
            if r["isST"] not in ("", None):
                d[1] += 1
    dates = sorted(per_date)
    max_date = dates[-1]
    mtime = datetime.fromtimestamp(os.path.getmtime(DATA), CST)
    print(f"data3y max_date={max_date} rows={rows} days={len(dates)} "
          f"syms={len(syms)} mtime_cst={mtime:%Y-%m-%d %H:%M:%S}")
    for d in dates[-6:]:
        n, nn = per_date[d]
        print(f"panel {d} rows={n} isST_nonnull={nn}/{n}")
    last_nonnull = max(d for d in dates if per_date[d][1] > 0)
    missing = [d for d in dates if d > last_nonnull]
    print(f"isST last_nonnull_day={last_nonnull} missing_days={','.join(missing)} "
          f"n_missing={len(missing)}")

    prev_day = max_date
    prev_n, prev_nn = per_date[prev_day]
    today_rows = per_date.get("2026-12-15", [0, 0])[0]
    print(f"today=2026-12-15 today_rows={today_rows} prev_day={prev_day} "
          f"prev_isST_nonnull={prev_nn}/{prev_n}")

    print(f"ref4132 run={REF['ref_run']} engine_end={REF['engine_end']} "
          f"shadow_elig1214={REF['shadow_elig_1214']} "
          f"shadow_cand1214={REF['shadow_cand_1214']} "
          f"shadow_cands={REF['shadow_cands']}_UNVERIFIED "
          f"burst_gt20={REF['burst_gt20']} burst_margin={REF['burst_margin']} "
          f"isST=proxy_2026-12-08_UNVERIFIED")

    # Fail-closed gate: any unverified/missing input -> no formal signal.
    blockers = []
    if prev_nn == 0:
        blockers.append("prev_day_isST_missing")
    if not gap_exists or today_rows == 0:
        blockers.append("today_bars_missing_unverified")
    if REF["engine_end"] < prev_day:
        blockers.append("engine_cache_not_extended_to_signal_day")
    formal_signal = 0 if blockers else REF["shadow_cand_1214"]
    verdict = "NO_GO_FAIL_CLOSED" if blockers else "GO"
    print(f"blockers={','.join(blockers) if blockers else 'none'}")
    print(f"formal_signal={formal_signal} formal_entries=0 verdict={verdict}")
    print(f"delta_vs_4132 formal={formal_signal - REF['formal_4132']:+d} "
          f"shadow_cand=+0")
    print("PAPER 0/30 nav=1.000000 cash_slots=8/8 orders=0 real_money=0")
    print("formal_pass=0")


if __name__ == "__main__":
    main()
