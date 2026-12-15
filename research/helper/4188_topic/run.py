#!/usr/bin/env python3
"""4188 premLT20 first-day panel freshness recheck (read-only, no fabrication).

Gate frozen from 4183 C08: panel must be updated to >=2026-12-15
(day before 2026-12-16 start; trading calendar unverified) or HOLD.
ref_close = latest finite close on/before announce_date (4168/4178/4183).
Probes: (1) panel cache_full5_v2.npz, (2) local daily data-3y csv.gz as
candidate fresher source, (3) merged announcement table ref backfill.
No returns tested, no parameters changed, premLT20 exclusion-only.
"""
import bisect
import csv
import gzip
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import numpy as np

W = Path.home() / "workspace"
PANEL = W / "18w-work/data/cache_full5_v2.npz"
MERGED = W / "4117_task/merged_fields.csv"
DAILY = W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
AS_OF, START, GATE_DAY = "2026-12-15", "2026-12-16", "2026-12-15"


def gap(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def main():
    print(f"4188 premLT20 panel freshness recheck as_of={AS_OF} start={START} "
          f"gate_panel_max>={GATE_DAY} formal_pass=0")

    # ---- 1) panel (frozen source in 4178/4183) ----
    d = np.load(PANEL, allow_pickle=True)
    days = [str(x)[:10] for x in d["days"]]
    syms = [str(s) for s in d["syms"]]
    close = d["C"].astype(float)
    panel_max = days[-1]
    finite = np.isfinite(close) & (close > 0)
    print(f"FUNNEL panel file={PANEL.name} T={len(days)} N={len(syms)} "
          f"range={days[0]}..{panel_max}")
    for i in range(max(0, len(days) - 6), len(days)):
        n = int(finite[i].sum())
        print(f"PANEL_DAY date={days[i]} finite_close={n}/{len(syms)} "
              f"coverage={n/len(syms):.4%} missing={len(syms)-n}")
    panel_gate = panel_max >= GATE_DAY
    print(f"PANEL_GATE panel_max={panel_max} gap_days_to_start={gap(panel_max, START)} "
          f"fresh_enough={panel_gate} verdict={'OK' if panel_gate else 'HOLD'}")

    # ---- 2) local daily data-3y (candidate fresher source, not yet frozen) ----
    by_day = Counter()
    valid_close = Counter()
    codes_by_day = defaultdict(set)
    close_1208 = {}
    total = 0
    with gzip.open(DAILY, "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            total += 1
            dt = r["date"]
            if dt >= "2026-12-01":
                by_day[dt] += 1
                codes_by_day[dt].add(r["symbol"])
                try:
                    c = float(r["close"])
                    if c > 0:
                        valid_close[dt] += 1
                except (TypeError, ValueError):
                    pass
                if dt == panel_max:
                    try:
                        close_1208[r["symbol"]] = float(r["close"])
                    except (TypeError, ValueError):
                        pass
    daily_max = max(by_day) if by_day else ""
    print(f"FUNNEL daily file={DAILY.name} total_rows={total} max_date={daily_max}")
    for dt in sorted(by_day):
        print(f"DAILY_DAY date={dt} rows={by_day[dt]} valid_close={valid_close[dt]} "
              f"missing_or_bad_close={by_day[dt]-valid_close[dt]} "
              f"coverage_vs_universe3446={valid_close[dt]/len(syms):.4%}")
    daily_gate = daily_max >= GATE_DAY
    print(f"DAILY_GATE daily_max={daily_max} gap_days_to_start={gap(daily_max, START)} "
          f"fresh_enough={daily_gate} verdict={'OK' if daily_gate else 'HOLD'}")

    # overlap consistency panel vs daily on panel_max (source-switch evidence)
    both = match = 0
    max_abs_diff = 0.0
    last = len(days) - 1
    for j, s in enumerate(syms):
        if s in close_1208 and finite[last, j]:
            both += 1
            diff = abs(close_1208[s] - float(close[last, j]))
            max_abs_diff = max(max_abs_diff, diff)
            if diff < 1e-9:
                match += 1
    print(f"OVERLAP date={panel_max} both_valid={both} exact_match={match} "
          f"match_rate={match/both:.4%}" if both else "OVERLAP both_valid=0")
    print(f"OVERLAP max_abs_diff={max_abs_diff:.6f}")

    # ---- 3) merged announcements: ref_close backfill coverage (panel) ----
    raw = list(csv.DictReader(open(MERGED, encoding="utf-8")))
    code2j = {s[2:]: j for j, s in enumerate(syms)}
    st = Counter()
    ref_lag = Counter()
    for r in raw:
        j = code2j.get(r["code"])
        if j is None:
            st["nocode_in_panel"] += 1
            continue
        ai = bisect.bisect_right(days, r["announce_date"]) - 1
        while ai >= 0 and not finite[ai, j]:
            ai -= 1
        if ai < 0:
            st["no_prev_close"] += 1
        else:
            st["ok"] += 1
            ref_lag[gap(days[ai], r["announce_date"])] += 1
    merged_max = max(r["announce_date"] for r in raw)
    print(f"FUNNEL merged rows={len(raw)} announce_max={merged_max} "
          f"gap_days_to_start={gap(merged_max, START)}")
    print(f"REF_CLOSE_BACKFILL ok={st['ok']} nocode_in_panel={st['nocode_in_panel']} "
          f"no_prev_close={st['no_prev_close']} total={len(raw)} "
          f"coverage={st['ok']/len(raw):.4%}")
    print(f"REF_LAG_DAYS hist={dict(sorted(ref_lag.items()))}")

    # ---- verdict ----
    usable = panel_gate or daily_gate
    print(f"VERDICT as_of={AS_OF} panel_max={panel_max} daily_max={daily_max} "
          f"gate>={GATE_DAY} first_day_usable_now={usable} "
          f"action={'PROCEED' if usable else 'HOLD_until_source_updated_to_gate_and_rechecked'}")
    print("NOTE stale close must not be booked as ref_close; missing=NA/HOLD, "
          "no interpolation, no fabrication; trading_calendar=unverified "
          "announce_source_12_16=unverified daily_source_switch_not_frozen=unverified")
    checks = {
        "panel_max_matches_4183_2026_12_08": panel_max == "2026-12-08",
        "ref_backfill_total_eq_merged": st["ok"] + st["nocode_in_panel"]
        + st["no_prev_close"] == len(raw),
        "daily_max_ge_panel_max": daily_max >= panel_max,
        "verdict_consistent_with_gates": usable == (panel_gate or daily_gate),
    }
    print(f"CHECKS {checks} all_pass={all(checks.values())}")


if __name__ == "__main__":
    main()
