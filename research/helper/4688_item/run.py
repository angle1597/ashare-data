#!/usr/bin/env python3
"""4688 62 paper dual-gate recheck: isST gap + scaled-price filter.
Local only. Numbers in report.md must be copied from this script's output.
Gate1 clear iff isST missing/empty == 0 in window in main panel
  AND gap files (if they are the incremental source for window dates)
  carry an isST column with no missing values.
Gate2 clear iff scaled rows (close<3 and amount/volume>=3, volume>0)
  == 0 in window AND amount/volume computable for every window row
  (gap files without amount => not computable => not clear).
Either gate not clear => HOLD, booked=0, paper 0/30, formal_pass=0.
"""
import csv
import gzip
import os
from collections import Counter, defaultdict

BASE = os.path.expanduser("~/workspace/data-3y")
MAIN = os.path.join(BASE, "ashare_mainboard_daily_20231212_20261211.csv.gz")
GAPS = [os.path.join(BASE, "gap_20261214.csv"),
        os.path.join(BASE, "gap_20261215.csv")]
WINDOW = [f"2026-12-{d:02d}" for d in range(9, 16)]  # 12-09..12-15 calendar
MISSING = {"", "nan", "NaN", "None", "null", "NULL", "<NA>"}


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def main():
    print("item=4688")
    print(f"window={WINDOW[0]}..{WINDOW[-1]} calendar_days={len(WINDOW)}")
    print(f"main_file={MAIN}")
    for g in GAPS:
        print(f"gap_file={g} exists={os.path.exists(g)}")

    # ---- main panel, window slice (streaming, funnel printed) ----
    per_date = defaultdict(Counter)
    max_date = ""
    total_rows = 0
    with gzip.open(MAIN, "rt", encoding="utf-8", errors="replace", newline="") as fh:
        reader = csv.DictReader(fh)
        print(f"main_header={reader.fieldnames}")
        has_isst = "isST" in (reader.fieldnames or [])
        has_amount = "amount" in (reader.fieldnames or [])
        has_volume = "volume" in (reader.fieldnames or [])
        print(f"main_has_isST={has_isst} main_has_amount={has_amount} main_has_volume={has_volume}")
        for row in reader:
            total_rows += 1
            d = (row.get("date") or "").strip()
            if d > max_date:
                max_date = d
            if d not in WINDOW:
                continue
            c = per_date[d]
            c["rows"] += 1
            isst = (row.get("isST") or "").strip() if has_isst else ""
            if (not has_isst) or isst in MISSING:
                c["isst_missing"] += 1
            else:
                c[f"isst_{isst}"] += 1
            c[f"source_{(row.get('source') or '').strip() or 'EMPTY'}"] += 1
            close = fnum(row.get("close"))
            amount = fnum(row.get("amount")) if has_amount else None
            volume = fnum(row.get("volume")) if has_volume else None
            if close is not None and close < 3:
                c["close_lt3"] += 1
            if amount is None:
                c["amount_missing"] += 1
            if volume is None or volume <= 0:
                c["volume_missing_or_zero"] += 1
            if amount is not None and volume is not None and volume > 0:
                c["vwap_computable"] += 1
                if close is not None and close < 3 and amount / volume >= 3:
                    c["scaled_close_lt3_vwap_ge3"] += 1
            else:
                c["vwap_not_computable"] += 1
    print(f"main_total_rows={total_rows}")
    print(f"main_max_date={max_date}")

    tot = Counter()
    for d in WINDOW:
        c = per_date.get(d, Counter())
        tot.update(c)
        print(
            f"main date={d} rows={c['rows']} isst_missing={c['isst_missing']} "
            f"close_lt3={c['close_lt3']} scaled={c['scaled_close_lt3_vwap_ge3']} "
            f"vwap_computable={c['vwap_computable']} "
            f"vwap_not_computable={c['vwap_not_computable']} "
            f"detail={dict(sorted(c.items()))}"
        )
    print(
        f"main_window_total rows={tot['rows']} isst_missing={tot['isst_missing']} "
        f"close_lt3={tot['close_lt3']} scaled={tot['scaled_close_lt3_vwap_ge3']} "
        f"vwap_computable={tot['vwap_computable']} "
        f"vwap_not_computable={tot['vwap_not_computable']}"
    )
    print(f"reproduce_15957_main_isst_missing_eq_15957={tot['isst_missing'] == 15957}")
    print(f"reproduce_15957_main_window_rows_eq_15957={tot['rows'] == 15957}")

    # ---- gap files ----
    gap_tot_rows = 0
    gap_isst_missing = 0
    gap_close_lt3 = 0
    gap_scaled_computable = 0
    gap_vwap_not_computable = 0
    for g in GAPS:
        if not os.path.exists(g):
            print(f"gap {os.path.basename(g)} MISSING_FILE")
            continue
        with open(g, encoding="utf-8", errors="replace", newline="") as fh:
            reader = csv.DictReader(fh)
            fields = reader.fieldnames or []
            print(f"gap {os.path.basename(g)} header={fields}")
            print(
                f"gap {os.path.basename(g)} has_isST={'isST' in fields} "
                f"has_amount={'amount' in fields} has_volume={'volume' in fields} "
                f"has_volume_shares={'volume_shares' in fields}"
            )
            c = Counter()
            dates = Counter()
            for row in reader:
                d = (row.get("date") or "").strip()
                dates[d] += 1
                if d not in WINDOW:
                    c["rows_outside_window"] += 1
                    continue
                c["rows"] += 1
                isst = (row.get("isST") or "").strip() if "isST" in fields else ""
                if ("isST" not in fields) or isst in MISSING:
                    c["isst_missing_or_no_column"] += 1
                close = fnum(row.get("close"))
                if close is not None and close < 3:
                    c["close_lt3"] += 1
                amount = fnum(row.get("amount")) if "amount" in fields else None
                vol_raw = row.get("volume") if "volume" in fields else row.get("volume_shares")
                volume = fnum(vol_raw)
                if amount is None:
                    c["amount_missing"] += 1
                if volume is None or volume <= 0:
                    c["volume_missing_or_zero"] += 1
                if amount is not None and volume is not None and volume > 0:
                    c["vwap_computable"] += 1
                    if close is not None and close < 3 and amount / volume >= 3:
                        c["scaled_close_lt3_vwap_ge3"] += 1
                else:
                    c["vwap_not_computable"] += 1
            print(f"gap {os.path.basename(g)} dates={dict(sorted(dates.items()))}")
            print(f"gap {os.path.basename(g)} window_detail={dict(sorted(c.items()))}")
            gap_tot_rows += c["rows"]
            gap_isst_missing += c["isst_missing_or_no_column"]
            gap_close_lt3 += c["close_lt3"]
            gap_scaled_computable += c["scaled_close_lt3_vwap_ge3"]
            gap_vwap_not_computable += c["vwap_not_computable"]
    print(
        f"gap_window_total rows={gap_tot_rows} "
        f"isst_missing_or_no_column={gap_isst_missing} close_lt3={gap_close_lt3} "
        f"scaled_computable={gap_scaled_computable} "
        f"vwap_not_computable={gap_vwap_not_computable}"
    )

    # ---- dual gate ----
    gate1_clear = (tot["isst_missing"] == 0 and tot["rows"] > 0
                   and gap_isst_missing == 0)
    gate2_clear = (tot["scaled_close_lt3_vwap_ge3"] == 0
                   and tot["vwap_not_computable"] == 0
                   and gap_vwap_not_computable == 0
                   and gap_scaled_computable == 0)
    print(f"gate1_isST_clear={gate1_clear}")
    print(f"gate2_scaled_price_clear={gate2_clear}")
    verdict = "CLEAR" if (gate1_clear and gate2_clear) else "HOLD"
    print(f"dual_gate_verdict={verdict}")
    print("booked=0")
    print("paper=0/30")
    print("formal_pass=0")
    print("trials=1")


if __name__ == "__main__":
    main()
