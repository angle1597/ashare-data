#!/usr/bin/env python3
"""1648: field-completeness check. Extracts counts/keywords from 1630/1631/1638/1644 report.md
(+1631 template headers) and verifies every checklist field in report.md is sourced. No new numbers."""
import pathlib, re, sys
W = pathlib.Path.home() / "workspace"
SRC = {n: (W / f"{n}_task/report.md").read_text(encoding="utf-8") for n in (1630, 1631, 1638, 1644)}
TPL = {p.name: p.read_text(encoding="utf-8").splitlines()[0].split(",")
       for p in (W / "1631_task/templates").glob("*.csv")}
ALL = "\n".join(SRC.values()) + "\n" + ",".join(f for v in TPL.values() for f in v)
checks = []
def chk(name, ok, detail=""):
    checks.append(ok); print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")

# extracted field counts from reports vs templates
for n, pat, exp in [(1630, r"(\d+)列", 35), (1631, r"candidates_daily\.csv（(\d+)字段", 41),
                    (1631, r"trades_dual_track\.csv（(\d+)字段", 20), (1631, r"daily_summary\.csv（(\d+)字段", 15)]:
    m = re.search(pat, SRC[n]); chk(f"{n} field-count", bool(m) and int(m.group(1)) == exp, f"extracted={m.group(1) if m else None} expected={exp}")
for f, exp in [("candidates_daily.csv", 41), ("trades_dual_track.csv", 20), ("daily_summary.csv", 15)]:
    chk(f"template {f}", len(TPL.get(f, [])) == exp, f"header_fields={len(TPL.get(f, []))}")

# checklist fields per timepoint: each token must appear in a source report/template
CHECKLIST = {
 "盘前": ["gate", "MA20", "n_elig", "n_mask", "n_candidates", "candidate_codes", "shuffle_order",
          "candidate_frozen", "preselected_limit", "preselect_hash", "slot_free_limit", "slot_free_print",
          "prev_close", "limit_price", "data_status", "missing_reason"],
 "09:25": ["auction_open", "open_ratio", "open_class", "inband", "leak", "above",
           "limit_event_fill", "limit_fill_price", "print_inband", "snapshot_status"],
 "09:32": ["first_min_price", "first_min_time", "first_min_source", "missing_first_min",
           "print_event_fill", "print_fill_price", "print_slippage_pct"],
 "收盘": ["daily_open", "snapshot_dev_pct", "anomaly", "elig", "pending_since", "notes",
          "n_inband", "n_leak_lt096", "n_above097", "anomaly_count", "exit_date", "exit_close",
          "gross_ret", "net_ret_05", "cum_net05_factor"],
}
total = found = 0
for slot, fields in CHECKLIST.items():
    miss = [f for f in fields if f not in ALL]
    total += len(fields); found += len(fields) - len(miss)
    chk(f"checklist {slot}", not miss, f"fields={len(fields)} missing={miss}")

# 1638 missing-field list + 1644/1631 judgement lines must be present verbatim-ish
for name, src, pats in [
    ("1638缺字段", 1638, ["name", "is_st", "amount", "turnover", "preclose", "first_min_source", "PROVISIONAL", "只记录不判定"]),
    ("1631判定线", 1631, ["60", "30笔", "120个有效候选日", "净均值", "missing_first_min", "不插补"]),
    ("1644判死线", 1644, ["120个交易日", "1.0649", "-30%", "净均值", "相对等权", "中途不判定", "40笔", "180个交易日"]),
    ("1630纸面字段", 1630, ["paper_record_template.csv", "0.125", "default_rng", "never_filled", "nosub"])]:
    miss = [p for p in pats if p not in SRC[src]]
    chk(name, not miss, f"items={len(pats)} missing={miss}")

print(f"SUMMARY checklist_fields_found={found}/{total} checks_pass={sum(checks)}/{len(checks)}")
sys.exit(0 if all(checks) else 1)
