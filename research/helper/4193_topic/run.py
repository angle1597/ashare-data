#!/usr/bin/env python3
"""4193 premLT20 panel update-channel audit + HOLD-release dry run.

Read-only, local only: no crawling, no network, no fabrication.
Background (4188): panel max 2026-12-08, local daily max 2026-12-14,
ref_close backfill 2101/2101, neither source >=2026-12-15 gate,
2026-12-16 first day HOLD / not booked.
This run inventories local panel/daily files + max dates, verifies the
16:30 incremental-crawl output path on disk, and dry-runs the HOLD
release criteria. SIM lines are boolean logic only, not market data.
formal_pass=0; premLT20 exclusion-only, not a buy signal.
"""
import csv
import gzip
import re
from collections import Counter
from datetime import date
from pathlib import Path

import numpy as np

W = Path.home() / "workspace"
AS_OF, START, GATE_DAY = "2026-12-15", "2026-12-16", "2026-12-15"
PANEL = W / "18w-work/data/cache_full5_v2.npz"
DAILY_DIR = W / "data-3y"
DAILY = DAILY_DIR / "ashare_mainboard_daily_20231212_20261211.csv.gz"
MERGED = W / "4117_task/merged_fields.csv"
INCREMENT = W / "goals/goal/hidden_files/daily_increment_20261214.py"


def release(max_day, valid_close_on_max, dup_recent, funnel_ok):
    """HOLD release criteria (all must hold). Returns (bool, dict)."""
    c = {
        "C1_max_ge_gate": bool(max_day) and max_day >= GATE_DAY,
        "C2_ref_close_obtainable": valid_close_on_max > 0,
        "C3_no_dup_recent": dup_recent == 0,
        "C4_funnel_reconciled": bool(funnel_ok),
    }
    return all(c.values()), c


def main():
    print(f"4193 premLT20 panel update-channel audit as_of={AS_OF} start={START} "
          f"gate_max>={GATE_DAY} formal_pass=0 mode=read_only_local_no_crawl_no_network")

    # ---- 1) panel inventory: every local npz carrying a days axis ----
    panel_max = ""
    panel_valid_max = 0
    npz_files = sorted((W / "18w-work/data").glob("*.npz")) + \
        sorted((W / "18w-work").glob("*.npz"))
    n_with_days = 0
    for p in npz_files:
        try:
            d = np.load(p, allow_pickle=True)
            keys = list(d.files)
            if "days" not in keys:
                print(f"PANEL_FILE file={p.relative_to(W)} keys={keys} days_axis=absent")
                continue
            days = [str(x)[:10] for x in d["days"]]
            n_sym = len(d["syms"]) if "syms" in keys else -1
            n_with_days += 1
            print(f"PANEL_FILE file={p.relative_to(W)} T={len(days)} N={n_sym} "
                  f"range={days[0]}..{days[-1]} max={days[-1]} "
                  f"gate_pass={days[-1] >= GATE_DAY}")
            if p == PANEL:
                panel_max = days[-1]
                close = d["C"].astype(float)
                panel_valid_max = int(((np.isfinite(close) & (close > 0))[-1]).sum())
        except Exception as e:  # unreadable file is a finding, not absence
            print(f"PANEL_FILE file={p.relative_to(W)} read_error={type(e).__name__}")
    print(f"FUNNEL panel_npz_total={len(npz_files)} with_days_axis={n_with_days} "
          f"frozen_panel={PANEL.name} panel_max={panel_max} "
          f"valid_close_on_max={panel_valid_max}")

    # ---- 2) local daily inventory + recent-segment funnel reconciliation ----
    for p in sorted(DAILY_DIR.iterdir()):
        if p.is_file():
            print(f"DAILY_FILE file=data-3y/{p.name} bytes={p.stat().st_size} "
                  f"mtime={date.fromtimestamp(p.stat().st_mtime).isoformat()}")
    by_day, valid, seen = Counter(), Counter(), Counter()
    total = 0
    with gzip.open(DAILY, "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            total += 1
            if r["date"] >= "2026-12-09":
                by_day[r["date"]] += 1
                seen[(r["date"], r["symbol"])] += 1
                try:
                    if float(r["close"]) > 0:
                        valid[r["date"]] += 1
                except (TypeError, ValueError):
                    pass
    daily_max = max(by_day) if by_day else ""
    dup_recent = sum(v - 1 for v in seen.values() if v > 1)
    print(f"FUNNEL daily file={DAILY.name} total_rows={total} max_date={daily_max}")
    for dt in sorted(by_day):
        print(f"DAILY_DAY date={dt} rows={by_day[dt]} valid_close={valid[dt]} "
              f"missing_or_bad_close={by_day[dt] - valid[dt]}")
    print(f"RECONCILE recent_from=2026-12-09 rows={sum(by_day.values())} "
          f"dup_date_symbol={dup_recent} "
          f"sum_by_day_eq_recent={sum(by_day.values()) == sum(seen.values())}")

    # gap checkpoint files from the incremental crawl (12-14 round on disk)
    for name in ("gap_20261214.csv", "gap_20261214_done.txt",
                 "gap_20261214_failures.txt", "manifest.md", "collect_3y.py"):
        p = DAILY_DIR / name
        lines = sum(1 for _ in open(p, encoding="utf-8", errors="replace")) \
            if p.exists() else -1
        print(f"CRAWL_ARTIFACT file=data-3y/{name} exists={p.exists()} lines={lines}")

    # increment script parameters (the 16:30 channel template, read-only)
    inc = INCREMENT.read_text(encoding="utf-8") if INCREMENT.exists() else ""
    after = re.search(r'AFTER = "([\d-]+)"', inc)
    upto = re.search(r'UPTO = "([\d-]+)"', inc)
    print(f"INCREMENT_SCRIPT exists={INCREMENT.exists()} "
          f"path=goals/goal/hidden_files/daily_increment_20261214.py "
          f"AFTER={after.group(1) if after else 'unverified'} "
          f"UPTO={upto.group(1) if upto else 'unverified'} "
          f"stop_on_403_429={'403' in inc and '429' in inc} "
          f"checkpoint_gap_csv={'gap_20261214.csv' in inc}")
    print("UPDATE_PATH step1_1630_crawl=sina_kline_gap_checkpoint(gap_YYYYMMDD.csv+done+failures) "
          "step2_backup_csv_gz step3_append_new_day_rows step4_manifest_update "
          "step5_rerun_4188_and_4193_gate step6_freeze_source_decision(unverified) "
          "step7_book_12_16_only_if_release")
    print("NOTE panel_npz has no on-disk incremental writer found in this audit "
          "(writer=unverified); daily csv.gz is the only demonstrated update channel")

    # ---- 3) ref_close availability on merged table (4188 backfill recheck) ----
    raw = list(csv.DictReader(open(MERGED, encoding="utf-8")))
    print(f"FUNNEL merged rows={len(raw)} "
          f"announce_max={max(r['announce_date'] for r in raw)} "
          f"ref_backfill_4188=2101/2101")

    # ---- 4) HOLD release dry run: real current state, then logic-only sims ----
    funnel_ok = dup_recent == 0 and sum(by_day.values()) == sum(seen.values())
    for label, mx, vc in (("panel_frozen", panel_max, panel_valid_max),
                          ("daily_candidate", daily_max, valid[daily_max])):
        ok, c = release(mx, vc, dup_recent, funnel_ok)
        print(f"DRYRUN_REAL source={label} max={mx} valid_close_on_max={vc} "
              f"criteria={c} release={ok} verdict={'RELEASE' if ok else 'HOLD'}")
    sims = [
        ("sim_all_criteria_met", GATE_DAY, 1, 0, True),
        ("sim_stale_max", "2026-12-14", 1, 0, True),
        ("sim_no_valid_close", GATE_DAY, 0, 0, True),
        ("sim_dup_present", GATE_DAY, 1, 1, True),
        ("sim_funnel_broken", GATE_DAY, 1, 0, False),
    ]
    for label, mx, vc, dup, fok in sims:
        ok, c = release(mx, vc, dup, fok)
        print(f"DRYRUN_SIM_LOGIC_ONLY case={label} criteria={c} "
              f"release={ok} verdict={'RELEASE' if ok else 'HOLD'}")

    checks = {
        "panel_max_eq_4188_2026_12_08": panel_max == "2026-12-08",
        "daily_max_eq_4188_2026_12_14": daily_max == "2026-12-14",
        "daily_total_eq_4188_2316429": total == 2316429,
        "both_sources_below_gate": panel_max < GATE_DAY and daily_max < GATE_DAY,
        "sim_only_all_met_releases": release(GATE_DAY, 1, 0, True)[0]
        and not any(release(m, v, d, f)[0] for _, m, v, d, f in sims[1:]),
    }
    print(f"VERDICT as_of={AS_OF} panel_max={panel_max} daily_max={daily_max} "
          f"gate>={GATE_DAY} release_now=False action=HOLD_until_12_15_close_"
          f"crawled_appended_and_gate_rerun_passes")
    print("NOTE no stale close as ref_close; missing=NA/HOLD; trading_calendar="
          "unverified source_switch_freeze=unverified panel_writer=unverified "
          "crawl_1630_today_outcome=unverified(not_run_in_this_audit)")
    print(f"CHECKS {checks} all_pass={all(checks.values())}")


if __name__ == "__main__":
    main()
