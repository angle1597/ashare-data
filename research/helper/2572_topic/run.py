#!/usr/bin/env python3
"""2572 dry-run: schema validator per 2567 field table + backfill 1 real entry sample.
No cron change, no orders. Sample fields copied from 2567 report / daily-pick-log signal fields only."""
import copy, csv, io, json, re
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIGNAL_TYPES = {"strategy","forced","w4","cold","no_signal","empty_guard","non_trading"}
STATUSES = {"pending_entry","filled","not_in_band","skipped_guard","empty","pending_exit","closed","unverified"}
EXIT_REASONS = {"trailing","max_hold","manual","limit_down_defer","defer",None}
TOP_KEYS = ["date","is_trading_day","run_time","rules_version_id","data_through","data_sources","funnel","signals","empty_reason","notes"]
FUNNEL_KEYS = ["universe","main_board","non_st_pit","price_ge_3","has_tminus10","pool_n","selected_n"]
SIG_KEYS = ["signal_id","signal_type","code","name","rank_basis","rank","prior10_ret_pct",
 "record_price","record_price_date","data_through","staleness_trading_days",
 "entry_plan_date","entry_window","price_band_low","price_band_high",
 "entry_open_actual","fill_price","fill_shares","fill_amount","slippage_bps",
 "exit_rule","planned_exit_date","exit_date_actual","exit_price_actual","exit_reason",
 "cost_assumed_pct","ret_gross_pct","ret_net_pct","status","unverified_fields"]
ENTRY_TYPES = {"strategy","forced","w4","cold"}
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
TOKEN_RE = re.compile(r"(ghp_|github_pat_|sk-)[A-Za-z0-9_]{8,}")

def parse_date(v):
    try: return date.fromisoformat(v)
    except Exception: return None

def validate_daily(doc):
    errs = []
    if not isinstance(doc, dict): return ["top: not an object"]
    for k in TOP_KEYS:
        if k not in doc: errs.append(f"top: missing key {k}")
    if errs: return errs
    raw = json.dumps(doc, ensure_ascii=False)
    if EMAIL_RE.search(raw): errs.append("sensitive: email pattern present")
    if TOKEN_RE.search(raw): errs.append("sensitive: token pattern present")
    d = parse_date(doc["date"]) if isinstance(doc["date"], str) else None
    if d is None: errs.append("top: date not ISO date")
    if not isinstance(doc["is_trading_day"], bool): errs.append("top: is_trading_day not bool")
    if doc["rules_version_id"] is None and "rules_version_id" not in doc.get("unverified_fields", []):
        errs.append("top: rules_version_id null but not in unverified_fields")
    if not isinstance(doc["data_sources"], list): errs.append("top: data_sources not list")
    funnel = doc["funnel"]
    if not isinstance(funnel, dict): errs.append("funnel: not object")
    else:
        for k in FUNNEL_KEYS:
            if k not in funnel: errs.append(f"funnel: missing key {k}")
            elif funnel[k] is None and not doc.get("funnel_gap"): errs.append(f"funnel: {k} null without funnel_gap")
            elif funnel[k] is not None and not isinstance(funnel[k], int): errs.append(f"funnel: {k} not int/null")
    if not isinstance(doc["signals"], list): errs.append("top: signals not list"); return errs
    if doc["is_trading_day"] and not doc["signals"]:
        errs.append("signals: trading day must have >=1 row (empty/no_signal row for denominator)")
    seen = set()
    for i, s in enumerate(doc["signals"]):
        p = f"signals[{i}]"
        if not isinstance(s, dict): errs.append(f"{p}: not object"); continue
        for k in SIG_KEYS:
            if k not in s: errs.append(f"{p}: missing key {k}")
        if any(k not in s for k in SIG_KEYS): continue
        if s["signal_type"] not in SIGNAL_TYPES: errs.append(f"{p}: bad signal_type {s['signal_type']!r}")
        if s["status"] not in STATUSES: errs.append(f"{p}: bad status {s['status']!r}")
        if s["exit_reason"] not in EXIT_REASONS: errs.append(f"{p}: bad exit_reason {s['exit_reason']!r}")
        if not isinstance(s["unverified_fields"], list): errs.append(f"{p}: unverified_fields not list")
        sid = s["signal_id"]
        if not isinstance(sid, str) or not re.fullmatch(r"\d{8}-\d+-\d{6}", sid or ""):
            errs.append(f"{p}: signal_id format YYYYMMDD-seq-code required")
        elif sid in seen: errs.append(f"{p}: duplicate signal_id {sid}")
        else: seen.add(sid)
        if isinstance(sid, str) and s["code"] and not sid.endswith("-" + str(s["code"])):
            errs.append(f"{p}: signal_id code suffix != code")
        # null backfill fields must be declared unverified (no silent gaps)
        for k in SIG_KEYS:
            if s[k] is None and k not in ("code","name","rank_basis","rank","prior10_ret_pct","exit_reason") \
               and k not in s["unverified_fields"]:
                errs.append(f"{p}: {k} null but not in unverified_fields")
        for k in s["unverified_fields"]:
            if k in s and s[k] is not None: errs.append(f"{p}: {k} listed unverified but non-null")
        if s["signal_type"] in ENTRY_TYPES:
            for k in ["code","name","record_price","record_price_date","entry_plan_date","entry_window",
                      "price_band_low","price_band_high","exit_rule"]:
                if s[k] is None: errs.append(f"{p}: entry field {k} required non-null")
            if s["signal_type"] == "forced":
                for k in ["rank_basis","rank","prior10_ret_pct"]:
                    if s[k] is None: errs.append(f"{p}: forced field {k} required non-null")
            if s["price_band_low"] is not None and s["price_band_high"] is not None \
               and not s["price_band_low"] <= s["price_band_high"]:
                errs.append(f"{p}: price band low>high")
            if s["status"] == "not_in_band" and s["entry_open_actual"] is not None \
               and s["price_band_low"] is not None and s["price_band_low"] <= s["entry_open_actual"] <= s["price_band_high"]:
                errs.append(f"{p}: status not_in_band but open inside band")
            if s["status"] in ("filled","pending_exit","closed") and s["fill_price"] is None:
                errs.append(f"{p}: status {s['status']} requires fill_price")
        else:
            if s["code"] is not None: errs.append(f"{p}: empty/no_signal row code must be null")
        # date monotonicity where present
        chain = [("record_price_date",s["record_price_date"]),("data_through",s["data_through"]),
                 ("entry_plan_date",s["entry_plan_date"]),("exit_date_actual",s["exit_date_actual"])]
        prev = None
        for name, v in chain:
            if v is None: continue
            dv = parse_date(v) if isinstance(v, str) else None
            if dv is None: errs.append(f"{p}: {name} not ISO date"); continue
            if prev and dv < prev[1]: errs.append(f"{p}: date order {prev[0]}>{name}")
            prev = (name, dv)
        if s["fill_shares"] is not None and (not isinstance(s["fill_shares"], int) or s["fill_shares"] % 100 != 0):
            errs.append(f"{p}: fill_shares must be multiple of 100")
        if s["fill_price"] is not None and s["exit_price_actual"] is not None and s["ret_gross_pct"] is not None:
            calc = (s["exit_price_actual"]/s["fill_price"]-1)*100
            if abs(calc - s["ret_gross_pct"]) > 1e-6: errs.append(f"{p}: ret_gross_pct recompute mismatch")
        if s["staleness_trading_days"] is not None and (not isinstance(s["staleness_trading_days"], int) or s["staleness_trading_days"] < 0):
            errs.append(f"{p}: staleness_trading_days must be int>=0")
    return errs

def build_sample():
    """Backfill the 1 real 09:32 entry (2567/2543 anchor + log signal fields). Unknowns null+unverified."""
    sig = {
        "signal_id": "20261211-1-002197", "signal_type": "forced",
        "code": "002197", "name": "证通电子",
        "rank_basis": "main-board prior 10 trading days gain, 2026-11-24 close -> 2026-12-08 close",
        "rank": 1, "prior10_ret_pct": 94.85,
        "record_price": 11.36, "record_price_date": "2026-12-08",
        "data_through": "2026-12-08", "staleness_trading_days": 2,
        "entry_plan_date": "2026-12-11", "entry_window": "09:32",
        "price_band_low": 10.31, "price_band_high": 12.44,
        "entry_open_actual": 10.60, "fill_price": None, "fill_shares": None,
        "fill_amount": None, "slippage_bps": None,
        "exit_rule": "trailing 3% from post-entry high; max hold 10 trading days",
        "planned_exit_date": None, "exit_date_actual": None, "exit_price_actual": None,
        "exit_reason": None, "cost_assumed_pct": None, "ret_gross_pct": None, "ret_net_pct": None,
        "status": "unverified",
        "unverified_fields": ["fill_price","fill_shares","fill_amount","slippage_bps",
            "planned_exit_date","exit_date_actual","exit_price_actual",
            "cost_assumed_pct","ret_gross_pct","ret_net_pct"],
    }
    return {
        "date": "2026-12-11", "is_trading_day": True, "run_time": "09:32",
        "rules_version_id": None, "data_through": "2026-12-08",
        "data_sources": ["2567 report field table / 2543 anchor", "daily-pick-log 2026-12-11 signal fields"],
        "funnel": {k: None for k in FUNNEL_KEYS},
        "funnel_gap": "funnel counts not structured in source log for 2026-12-11; unverified, not filled with 0",
        "signals": [sig], "empty_reason": None,
        "notes": "dry-run backfill only; entry_open_actual 10.60 vs record 11.36 dev -6.69% (2543); fill/exit unverified, record price not used as fill",
        "unverified_fields": ["rules_version_id", "funnel"],
    }

def build_empty_day():
    sig = {k: None for k in SIG_KEYS}
    sig.update({"signal_id": "20261214-1-000000", "signal_type": "empty_guard",
                "data_through": "2026-12-11", "staleness_trading_days": 0, "status": "empty"})
    sig["unverified_fields"] = [k for k in SIG_KEYS if sig[k] is None and k not in
        ("code","name","rank_basis","rank","prior10_ret_pct","exit_reason","unverified_fields")]
    # signal_id code suffix check only applies when code present; empty row uses 000000 placeholder
    return {"date": "2026-12-14", "is_trading_day": True, "run_time": "09:32",
            "rules_version_id": None, "data_through": "2026-12-11", "data_sources": ["2567 anchor: 2026-12-14 paper empty (>=80% guard)"],
            "funnel": {k: None for k in FUNNEL_KEYS}, "funnel_gap": "dry-run empty-day shape only; counts unverified",
            "signals": [sig], "empty_reason": "forced #1 prior10 >=80% guard, paper empty (2567 anchor)",
            "notes": "dry-run denominator row", "unverified_fields": ["rules_version_id", "funnel"]}

def make_ledger(docs):
    rows = []
    for doc in docs:
        for s in doc["signals"]:
            rows.append({"date": doc["date"], **{k: (";".join(s[k]) if isinstance(s[k], list) else s[k]) for k in SIG_KEYS}})
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=["date"] + SIG_KEYS)
    w.writeheader(); w.writerows(rows)
    return buf.getvalue(), rows

def main():
    lines, tests = [], []
    def check(name, doc, expect_ok):
        errs = validate_daily(doc)
        ok = (len(errs) == 0) == expect_ok
        tests.append({"test": name, "expect_ok": expect_ok, "passed": ok, "errors": errs})
        lines.append(f"test {name}: expect_ok={expect_ok} errors={errs} -> {'PASS' if ok else 'FAIL'}")
        return errs
    sample, empty = build_sample(), build_empty_day()
    check("sample_1_real_entry_valid", sample, True)
    check("empty_guard_day_valid", empty, True)
    d = copy.deepcopy(sample); del d["signals"][0]["signal_id"]; check("missing_signal_id_rejected", d, False)
    d = copy.deepcopy(sample); d["signals"][0]["record_price"] = None; check("null_record_price_rejected", d, False)
    d = copy.deepcopy(sample); del d["funnel"]["pool_n"]; check("missing_funnel_key_rejected", d, False)
    d = copy.deepcopy(sample); d["signals"][0]["status"] = "bought"; check("bad_status_enum_rejected", d, False)
    d = copy.deepcopy(sample); d["signals"].append(copy.deepcopy(d["signals"][0])); check("duplicate_signal_id_rejected", d, False)
    d = copy.deepcopy(sample); d["signals"][0]["exit_date_actual"] = "2026-12-10"
    d["signals"][0]["unverified_fields"].remove("exit_date_actual"); check("date_order_rejected", d, False)
    d = copy.deepcopy(sample); d["signals"][0]["fill_shares"] = 850
    d["signals"][0]["unverified_fields"].remove("fill_shares"); check("fill_shares_not_100_rejected", d, False)
    d = copy.deepcopy(sample); d["signals"][0]["fill_price"] = 10.60
    check("null_unverified_mismatch_rejected", d, False)  # fill_price now set but still listed unverified? see below
    d = copy.deepcopy(sample); d["notes"] = "contact " + "a" + "@" + "example.com"; check("sensitive_email_rejected", d, False)
    d = copy.deepcopy(sample); d["signals"] = []; check("trading_day_no_rows_rejected", d, False)
    ledger_csv, rows = make_ledger([sample, empty])
    (HERE / "sample_2026-12-11.json").write_text(json.dumps(sample, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / "sample_empty_2026-12-14.json").write_text(json.dumps(empty, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / "ledger.csv").write_text(ledger_csv, encoding="utf-8")
    dev = round((10.60/11.36-1)*100, 2)
    lines.append(f"sample signal_id={sample['signals'][0]['signal_id']} code=002197 record=11.36@2026-12-08 open=10.60 dev_pct={dev} staleness=2 status=unverified unverified_n={len(sample['signals'][0]['unverified_fields'])}")
    lines.append(f"ledger rows={len(rows)} cols={1+len(SIG_KEYS)} dates={[r['date'] for r in rows]}")
    lines.append(f"tests passed={sum(t['passed'] for t in tests)}/{len(tests)}")
    lines.append("dry_run_only=True cron_changed=False orders=0 formal_pass=0")
    results = {"item": 2572, "dry_run_only": True, "cron_changed": False, "formal_pass": 0,
               "sample": {"signal_id": "20261211-1-002197", "code": "002197", "record_price": 11.36,
                          "record_price_date": "2026-12-08", "entry_open_actual": 10.60, "dev_pct": dev,
                          "staleness_trading_days": 2, "status": "unverified",
                          "unverified_fields": sample["signals"][0]["unverified_fields"]},
               "tests": tests, "tests_passed": sum(t["passed"] for t in tests), "tests_total": len(tests),
               "ledger_rows": len(rows), "ledger_cols": 1+len(SIG_KEYS),
               "files": ["report.md","run.py","output.txt","results.json","sample_2026-12-11.json","sample_empty_2026-12-14.json","ledger.csv"]}
    (HERE / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (HERE / "output.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    assert all(t["passed"] for t in tests), "a validator test failed"

if __name__ == "__main__":
    main()
