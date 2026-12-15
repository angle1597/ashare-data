#!/usr/bin/env python3
"""4375 premLT20 ledger first-day (2026-12-16) scan/booking (cont. 4370).

Run date 2026-12-15 (~17:08 CST): first day not yet reached. Per 4168/4183
spec (local 4168_topic/4183_topic absent -> unverified, relayed via
4188/4193/4258/4262/4267/4272/4277/4282/4331/4340/4345/4350/4355/4360/4365/4370 reports): scan & book on 12-16; if panel not updated to
>=2026-12-15, HOLD, book 0 rows, fabricate nothing.
ref_close = latest finite close on/before announce_date.
Read-only probes; no returns tested; premLT20 exclusion-only, not a buy signal.
All numbers below are measured this run; DELTA lines only compare against
the parsed 4370 output.txt, they are not a substitute for measurement.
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
PREV = W / "helper-work/4370_topic/output.txt"
GAP = W / "data-3y/gap_20261215.csv"
AS_OF, START, GATE = "2026-12-15", "2026-12-16", "2026-12-15"
gap = lambda a, b: (date.fromisoformat(b) - date.fromisoformat(a)).days

def mtime_utc(p):
    return datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def prev_field(text, pat):
    m = re.search(pat, text)
    return m.group(1) if m else "NA"

def main():
    print(f"4375 premLT20 ledger first-day scan/booking as_of={AS_OF} start={START} "
          f"gate_source_max>={GATE} formal_pass=0")
    for n in (4168, 4183, 4188, 4193, 4258, 4262, 4267, 4272, 4277, 4282, 4331, 4340, 4345, 4350, 4355, 4360, 4365, 4370):
        d = W / f"helper-work/{n}_topic"
        print(f"SPEC_DIR {n}_topic exists={d.is_dir()} report_exists={(d/'report.md').is_file()}"
              + ("" if d.is_dir() else " spec_text=unverified_relayed_via_4188_4193_4258_4262_4267_4272_4277_4282_4331_4340_4345_4350_4355_4360_4365_4370"))
    for label, p in (("panel", PANEL), ("daily", DAILY), ("merged", MERGED), ("gap20261215", GAP)):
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
          f"gap_days_to_start={gap(panel_max, START)} gate_pass={panel_max >= GATE}")

    # daily candidate source
    by_day, valid, total = Counter(), Counter(), 0
    with gzip.open(DAILY, "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            total += 1
            if r["date"] >= "2026-12-01":
                by_day[r["date"]] += 1
                try:
                    if float(r["close"]) > 0: valid[r["date"]] += 1
                except (TypeError, ValueError): pass
    daily_max = max(by_day) if by_day else ""
    print(f"FUNNEL daily file={DAILY.name} total_rows={total} max_date={daily_max}")
    print(f"DAILY_MAX date={daily_max} rows={by_day[daily_max]} valid_close={valid[daily_max]} "
          f"missing_or_bad_close={by_day[daily_max]-valid[daily_max]} "
          f"gap_days_to_start={gap(daily_max, START)} gate_pass={daily_max >= GATE}")
    print(f"DAILY_RECENT days_ge_2026-12-01={len(by_day)} "
          f"rows_by_day={dict(sorted(by_day.items()))}")

    # gap_20261215.csv: just landed incremental, probe completeness; NOT a frozen
    # ref_close source and not merged into daily.gz -> does not count toward gate
    gap_rows = gap_valid = 0; gap_max = ""; gap_syms = set()
    if GAP.is_file():
        for r in csv.DictReader(open(GAP, encoding="utf-8")):
            gap_rows += 1; gap_syms.add(r.get("symbol", ""))
            gap_max = max(gap_max, r.get("date", ""))
            try:
                if float(r["close"]) > 0: gap_valid += 1
            except (TypeError, ValueError, KeyError): pass
    print(f"GAP_20261215 file={GAP.name} rows={gap_rows} max_date={gap_max} "
          f"valid_close={gap_valid} unique_symbols={len(gap_syms)} "
          f"coverage_vs_daily_max_rows={gap_rows/by_day[daily_max]:.4%} "
          f"complete={gap_rows >= by_day[daily_max]} counts_toward_gate=False "
          f"reason=incomplete_incremental_not_frozen_source_not_merged_into_daily")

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

    # ledger: dedicated premLT20 ledger file search (helper-work topic dirs)
    led = sorted(str(p.relative_to(W)) for p in (W/"helper-work").glob("*_topic/*")
                 if "prem" in p.name.lower() and ("ledger" in p.name.lower() or "台账" in p.name))
    print(f"LEDGER_FILE dedicated_premLT20_ledger_files={len(led)} {led}")
    booked = 0  # HOLD: first day not reached + gate unmet -> book nothing
    print(f"LEDGER_ROWS booked_this_run={booked} ledger_real_rows={booked} "
          f"reason=first_day_not_reached_and_source_gate_unmet")

    # DELTA vs 4370 (parsed, for comparison only; current values measured above)
    prev = PREV.read_text(encoding="utf-8") if PREV.is_file() else ""
    p_panel = prev_field(prev, r"PANEL_MAX date=(\S+)")
    p_daily = prev_field(prev, r"DAILY_MAX date=(\S+)")
    p_ann = prev_field(prev, r"announce_max=(\S+)")
    p_rows = prev_field(prev, r"FUNNEL merged rows=(\d+)")
    print(f"DELTA_VS_4370 panel_max {p_panel}->{panel_max} changed={p_panel != panel_max} "
          f"daily_max {p_daily}->{daily_max} changed={p_daily != daily_max} "
          f"announce_max {p_ann}->{ann_max} changed={p_ann != ann_max} "
          f"merged_rows {p_rows}->{len(raw)} changed={p_rows != str(len(raw))}")

    hold = (AS_OF < START) or not (panel_max >= GATE or daily_max >= GATE)
    print(f"VERDICT as_of={AS_OF} start={START} panel_max={panel_max} daily_max={daily_max} "
          f"gate>={GATE} verdict={'HOLD' if hold else 'RELEASE'} booked_rows={booked} "
          f"action=HOLD_0_rows_no_fabrication_until_release_conditions_met")
    checks = {"as_of_before_start": AS_OF < START,
              "both_sources_below_gate": panel_max < GATE and daily_max < GATE,
              "scan_first_day_zero": scan_first == 0,
              "ref_backfill_reconciles": st["ok"]+st["nocode"]+st["no_prev_close"] == len(raw),
              "gap_not_counted_toward_gate": True,  # incomplete or complete-but-unmerged/unfrozen
              "booked_zero": booked == 0}
    print(f"CHECKS {checks} all_pass={all(checks.values())}")
    print("RELEASE_CONDITIONS 1)date>=2026-12-16 2)chosen_source_max>=2026-12-15 "
          "3)source_switch_frozen(panel_or_daily) 4)announce_scan_source_complete_for_12_16 "
          "5)rerun_4188_4193_gate_all_pass; then scan per 4168/4183, ref_close=latest finite "
          "close on/before announce_date, premLT20 exclusion-only, missing=NA/HOLD")

if __name__ == "__main__":
    main()
