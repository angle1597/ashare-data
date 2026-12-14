# 2831 明日BLOCKED台账首行预演: SAMPLE rows only, never formal ledger, no signal
# Basis: 2826 ledger_template.csv (19 fields) + 2821-v1 (COLD62) + 2743-v1.1 (W4_MID) + 2824 acceptance 0/6
import csv, os
FIELDS = ["row_type","track","date","signal_date","entry_date","exit_date","code","settled_n",
          "nav_025","nav_05","nav_10","net_mean_05","win_rate","max_dd","verdict",
          "blocked_reason","acceptance_items_pass","criteria_version","note"]
TRACKS = {"COLD62": "2821-v1", "W4_MID": "2743-v1.1"}  # 双轨; W4_ALL 仅对照不入双轨首行
DATE = "2026-12-15"
ROWS = [
    {"row_type":"BLOCKED","track":"COLD62","date":DATE,"signal_date":"","entry_date":"","exit_date":"",
     "code":"","settled_n":"0","nav_025":"","nav_05":"","nav_10":"","net_mean_05":"","win_rate":"",
     "max_dd":"","verdict":"BLOCKED","blocked_reason":"isST_missing_acceptance_0of6_fail_closed",
     "acceptance_items_pass":"0/6","criteria_version":"2821-v1",
     "note":"SAMPLE_2831_not_in_formal_ledger_no_signal"},
    {"row_type":"BLOCKED","track":"W4_MID","date":DATE,"signal_date":"","entry_date":"","exit_date":"",
     "code":"","settled_n":"0","nav_025":"","nav_05":"","nav_10":"","net_mean_05":"","win_rate":"",
     "max_dd":"","verdict":"BLOCKED","blocked_reason":"isST_missing_acceptance_0of6_fail_closed",
     "acceptance_items_pass":"0/6","criteria_version":"2743-v1.1",
     "note":"SAMPLE_2831_not_in_formal_ledger_no_signal"},
]
def validate(rows):  # 2826 validator + 2831 SAMPLE/fail-closed guards
    errs = []
    for i, r in enumerate(rows):
        if list(r.keys()) != FIELDS: errs.append(f"row{i} field_order_mismatch")
        if r["row_type"] != "BLOCKED": errs.append(f"row{i} not BLOCKED")
        if r["track"] not in TRACKS: errs.append(f"row{i} bad track")
        if r["criteria_version"] != TRACKS.get(r["track"]): errs.append(f"row{i} criteria_version mismatch")
        if r["date"] != DATE: errs.append(f"row{i} date != {DATE}")
        if not r["blocked_reason"]: errs.append(f"row{i} BLOCKED needs reason")
        if r["verdict"] != "BLOCKED": errs.append(f"row{i} verdict must be BLOCKED")
        if r["acceptance_items_pass"] != "0/6": errs.append(f"row{i} acceptance must be 0/6")
        if "SAMPLE" not in r["note"]: errs.append(f"row{i} SAMPLE label missing")
        for f in ("signal_date","entry_date","exit_date","code","nav_025","nav_05","nav_10",
                  "net_mean_05","win_rate","max_dd"):
            if r[f] != "": errs.append(f"row{i} {f} must be empty (no signal/no fabricated NAV)")
        if r["settled_n"] != "0": errs.append(f"row{i} settled_n must be 0 (paper 0/30)")
    if [r["track"] for r in rows] != ["COLD62","W4_MID"]: errs.append("dual_track_order_mismatch")
    return errs
def formal_eligible(r):  # SAMPLE rows can never enter formal ledger
    return "SAMPLE" not in r["note"] and r["row_type"] != "BLOCKED"
if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "sample_blocked_20261215.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS); w.writeheader(); w.writerows(ROWS)
    # read back and re-validate (round-trip)
    with open(out, newline="", encoding="utf-8") as fh:
        back = list(csv.DictReader(fh))
    print(f"fields={len(FIELDS)}:" + ",".join(FIELDS))
    print(f"sample_date={DATE} sample_rows={len(ROWS)} tracks=COLD62,W4_MID")
    for r in ROWS:
        print("SAMPLE_ROW " + ",".join(r[f] for f in FIELDS))
    print(f"validate_errors={validate(ROWS)}")
    print(f"roundtrip_rows={len(back)} roundtrip_errors={validate(back)}")
    print(f"formal_eligible={[formal_eligible(r) for r in ROWS]} (SAMPLE/BLOCKED never formal)")
    bad = [dict(ROWS[0], note="no_label"), dict(ROWS[1], code="000001")]
    print(f"guard_test_errors={validate(bad)}")
    print("acceptance_state=0/6 (2824) signals_emitted=0 formal_pass=0 paper=0/30")
    print("note=SAMPLE format rehearsal only; 2026-12-15 actual state 未核实 until that day's check")
