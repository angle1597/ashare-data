#!/usr/bin/env python3
"""4444 premLT20 ledger first-day (2026-12-16) scan/booking.

Run date 2026-12-15 (~18:17 CST), continuation of 4439: first day not yet reached. Per 4168/4183
spec relayed via 4375 (4168/4183 local dirs absent -> spec text unverified):
scan & book on 12-16; if panel not updated to >=2026-12-15, HOLD, book 0
rows, fabricate nothing. ref_close = latest finite close on/before
announce_date. gap_20261215.csv landed (3191 rows) and daily.gz now contains
2026-12-15, but panel is still 2026-12-08 and merged daily isST is blank for
sina_kline rows, so no qualified frozen source passes (no relaxation); also
first day 12-16 not reached. HOLD 0 rows.
Read-only probes; no returns tested; premLT20 exclusion-only, not a buy signal.
"""
import bisect, csv, gzip, re
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
import numpy as np

W = Path.home() / "workspace"
PANEL = W / "18w-work/data/cache_full5_v2.npz"
MERGED = W / "4117_task/merged_fields.csv"
DAILY = W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
PREV = W / "goals/goal-4/hidden_files/helper-20261215-1807/4439_topic/output.txt"
GAP = W / "data-3y/gap_20261215.csv"
GAP_DONE = W / "data-3y/gap_20261215_done.txt"
GAP_FAIL = W / "data-3y/gap_20261215_failures.txt"
AS_OF, START, GATE = "2026-12-15", "2026-12-16", "2026-12-15"
gapd = lambda a, b: (date.fromisoformat(b) - date.fromisoformat(a)).days

def mtime_utc(p):
    return datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def prev_field(text, pat):
    m = re.search(pat, text)
    return m.group(1) if m else "NA"

def main():
    print(f"4444 premLT20 ledger first-day scan/booking as_of={AS_OF} start={START} "
          f"gate_source_max>={GATE} formal_pass=0")
    for n in (4168, 4183, 4375):
        d = W / f"helper-work/{n}_topic"
        print(f"SPEC_DIR {n}_topic exists={d.is_dir()} report_exists={(d/'report.md').is_file()}"
              + ("" if d.is_dir() else " spec_text=unverified_relayed_via_4375"))
    for label, p in (("panel", PANEL), ("daily", DAILY), ("merged", MERGED),
                     ("gap20261215", GAP), ("gap_done", GAP_DONE), ("gap_failures", GAP_FAIL)):
        print(f"SOURCE_FILE {label} file={p.name} exists={p.is_file()} "
              f"size={p.stat().st_size if p.is_file() else 0} mtime_utc={mtime_utc(p) if p.is_file() else 'NA'}")

    # panel (frozen ref_close source)
    d = np.load(PANEL, allow_pickle=True)
    days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
    close = d["C"].astype(float); finite = np.isfinite(close) & (close > 0)
    panel_max = days[-1]; n_fin = int(finite[-1].sum())
    print(f"FUNNEL panel file={PANEL.name} T={len(days)} N={len(syms)} range={days[0]}..{panel_max}")
    print(f"PANEL_MAX date={panel_max} finite_close={n_fin}/{len(syms)} "
          f"coverage={n_fin/len(syms):.4%} missing={len(syms)-n_fin} "
          f"gap_days_to_start={gapd(panel_max, START)} gate_pass={panel_max >= GATE} "
          f"contains_2026-12-15={'2026-12-15' in days}")

    # daily candidate source
    by_day, valid, total = Counter(), Counter(), 0
    daily_fields, daily15_syms, daily15_close = [], set(), {}
    isst_by_day = {}
    with gzip.open(DAILY, "rt", encoding="utf-8") as f:
        rd = csv.DictReader(f); daily_fields = rd.fieldnames or []
        for r in rd:
            total += 1
            if r["date"] >= "2026-12-01":
                by_day[r["date"]] += 1
                try:
                    if float(r["close"]) > 0: valid[r["date"]] += 1
                except (TypeError, ValueError): pass
            if r["date"] >= "2026-12-01":
                isst_by_day.setdefault(r["date"], Counter())[r.get("isST", "")] += 1
            if r["date"] == "2026-12-15":
                daily15_syms.add(r["symbol"])
                try: daily15_close[r["symbol"]] = float(r["close"])
                except (TypeError, ValueError): pass
    daily_max = max(by_day) if by_day else ""
    print(f"FUNNEL daily file={DAILY.name} total_rows={total} max_date={daily_max} fields={daily_fields} has_isST={'isST' in daily_fields}")
    print(f"DAILY_MAX date={daily_max} rows={by_day[daily_max]} valid_close={valid[daily_max]} "
          f"missing_or_bad_close={by_day[daily_max]-valid[daily_max]} "
          f"gap_days_to_start={gapd(daily_max, START)} gate_pass={daily_max >= GATE} "
          f"contains_2026-12-15={by_day.get('2026-12-15', 0) > 0} "
          f"isST_counts_max_day={dict(sorted(isst_by_day.get(daily_max, Counter()).items()))} "
          f"isST_blank_all_max_day={isst_by_day.get(daily_max, Counter()).get('', 0) == by_day[daily_max]}")
    print(f"DAILY_RECENT days_ge_2026-12-01={len(by_day)} rows_by_day={dict(sorted(by_day.items()))}")
    print(f"DAILY_ISST_BY_DAY {dict((d, dict(sorted(c.items()))) for d, c in sorted(isst_by_day.items()))}")

    # gap_20261215.csv: landed incremental; completeness vs daily-max-day rows,
    # but no isST, not merged into panel/daily, not frozen chosen source
    gap_rows = gap_valid = 0; gap_max = ""; gap_sym_list = []; gap_by_day = Counter(); gap_close = {}
    gap_fields = []
    if GAP.is_file():
        with open(GAP, encoding="utf-8") as f:
            rd = csv.DictReader(f); gap_fields = rd.fieldnames or []
            for r in rd:
                gap_rows += 1; gap_sym_list.append(r.get("symbol", ""))
                gap_by_day[r.get("date", "")] += 1
                gap_max = max(gap_max, r.get("date", ""))
                try:
                    if float(r["close"]) > 0: gap_valid += 1; gap_close[r.get("symbol", "")] = float(r["close"])
                except (TypeError, ValueError, KeyError): pass
    gap_syms = set(gap_sym_list)
    done_n = sum(1 for _ in open(GAP_DONE, encoding="utf-8")) if GAP_DONE.is_file() else 0
    fail_n = sum(1 for _ in open(GAP_FAIL, encoding="utf-8")) if GAP_FAIL.is_file() else 0
    complete = gap_rows >= by_day[daily_max]
    print(f"GAP_20261215 file={GAP.name} rows={gap_rows} max_date={gap_max} "
          f"valid_close={gap_valid} unique_symbols={len(gap_syms)} dup_rows={gap_rows-len(gap_syms)} "
          f"rows_by_day={dict(sorted(gap_by_day.items()))} fields={gap_fields} has_isST={'isST' in gap_fields} "
          f"coverage_vs_daily_max_rows={gap_rows/by_day[daily_max]:.4%} complete_vs_daily_max_rows={complete} "
          f"crawler_done_lines={done_n} crawler_failure_lines={fail_n} "
          f"overlap_vs_daily_2026-12-15={len(gap_syms & daily15_syms)} "
          f"gap_only_vs_daily_2026-12-15={len(gap_syms - daily15_syms)} "
          f"daily_2026-12-15_only={len(daily15_syms - gap_syms)} "
          f"close_diff_vs_daily_2026-12-15={sum(1 for x in gap_syms & daily15_syms if abs(gap_close.get(x, -1) - daily15_close.get(x, -2)) > 1e-9)} "
          f"merged_into_panel={'2026-12-15' in days} merged_into_daily={by_day.get('2026-12-15', 0) > 0} "
          f"counts_toward_gate=False "
          f"reason=landed_and_merged_into_daily_but_no_isST_daily_isST_blank_panel_not_updated_not_frozen_chosen_source_no_relaxation")

    # announcement scan for first day + ref_close backfill on history
    raw = list(csv.DictReader(open(MERGED, encoding="utf-8")))
    ann_max = max(r["announce_date"] for r in raw)
    scan_first = sum(1 for r in raw if r["announce_date"] >= START)
    scan_asof = sum(1 for r in raw if r["announce_date"] >= AS_OF)
    code2j = {s[2:]: j for j, s in enumerate(syms)}; st = Counter()
    for r in raw:
        j = code2j.get(r["code"])
        if j is None: st["nocode"] += 1; continue
        ai = bisect.bisect_right(days, r["announce_date"]) - 1
        while ai >= 0 and not finite[ai, j]: ai -= 1
        st["ok" if ai >= 0 else "no_prev_close"] += 1
    print(f"FUNNEL merged rows={len(raw)} announce_max={ann_max} "
          f"announce_ge_asof={scan_asof} announce_ge_start={scan_first}")
    print(f"REF_CLOSE_BACKFILL ok={st['ok']} nocode={st['nocode']} "
          f"no_prev_close={st['no_prev_close']} total={len(raw)} coverage={st['ok']/len(raw):.4%}")

    led = sorted(str(p.relative_to(W)) for p in (W/"helper-work").glob("*_topic/*")
                 if "prem" in p.name.lower() and ("ledger" in p.name.lower() or "台账" in p.name))
    print(f"LEDGER_FILE dedicated_premLT20_ledger_files={len(led)} {led}")
    booked = 0  # HOLD: first day not reached + gate unmet -> book nothing
    print(f"LEDGER_ROWS booked_this_run={booked} ledger_real_rows={booked} "
          f"reason=first_day_not_reached_panel_below_gate_daily_isST_blank")

    prev = PREV.read_text(encoding="utf-8") if PREV.is_file() else ""
    p_panel = prev_field(prev, r"PANEL_MAX date=(\S+)")
    p_daily = prev_field(prev, r"DAILY_MAX date=(\S+)")
    p_ann = prev_field(prev, r"announce_max=(\S+)")
    p_rows = prev_field(prev, r"FUNNEL merged rows=(\d+)")
    p_gap = prev_field(prev, r"GAP_20261215 file=\S+ rows=(\d+)")
    print(f"DELTA_VS_4439 panel_max {p_panel}->{panel_max} changed={p_panel != panel_max} "
          f"daily_max {p_daily}->{daily_max} changed={p_daily != daily_max} "
          f"announce_max {p_ann}->{ann_max} changed={p_ann != ann_max} "
          f"merged_rows {p_rows}->{len(raw)} changed={p_rows != str(len(raw))} "
          f"gap_rows {p_gap}->{gap_rows} changed={p_gap != str(gap_rows)}")

    daily_isst_blank = isst_by_day.get(daily_max, Counter()).get("", 0) == by_day[daily_max]
    hold = (AS_OF < START) or panel_max < GATE or daily_isst_blank
    print(f"VERDICT as_of={AS_OF} start={START} panel_max={panel_max} daily_max={daily_max} "
          f"gap_max={gap_max} gap_rows={gap_rows} gap_has_isST={'isST' in gap_fields} "
          f"gate>={GATE} verdict={'HOLD' if hold else 'RELEASE'} booked_rows={booked} "
          f"action=HOLD_0_rows_no_fabrication_until_release_conditions_met")
    checks = {"as_of_before_start": AS_OF < START,
              "panel_below_gate": panel_max < GATE,
              "daily_date_gate_pass": daily_max >= GATE,
              "daily_isST_blank_all_max_day": daily_isst_blank,
              "gap_landed_complete_vs_daily_max": complete and gap_valid == gap_rows,
              "gap_no_isST": "isST" not in gap_fields,
              "gap_merged_into_daily_not_panel": "2026-12-15" not in days and by_day.get("2026-12-15", 0) > 0,
              "scan_first_day_zero": scan_first == 0,
              "ref_backfill_reconciles": st["ok"]+st["nocode"]+st["no_prev_close"] == len(raw),
              "gap_not_counted_toward_gate": True,
              "booked_zero": booked == 0}
    print(f"CHECKS {checks} all_pass={all(checks.values())}")
    print("RELEASE_CONDITIONS 1)date>=2026-12-16 2)chosen_source_max>=2026-12-15 "
          "3)source_switch_frozen(panel_or_daily_with_point_in_time_isST) "
          "4)announce_scan_source_complete_for_12_16 "
          "5)rerun_4188_4193_gate_all_pass; then scan per 4168/4183, ref_close=latest finite "
          "close on/before announce_date, premLT20 exclusion-only, missing=NA/HOLD")

if __name__ == "__main__":
    main()
