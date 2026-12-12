#!/usr/bin/env python3
"""807 冷门记录器补列落地核查 (只核查不代改).

Evidence gathered 2026-12-12 via PAT get-file (all status 200):
  research/helper/{802_cold_nav1pct_gap,797_cold_shadow_ready,
                   792_cold_and_shadow_prereg}/{report.md,run.py,output.txt}
  research/HELPER_TODO.md, research/helper (dir listing), research/helper/paper (dir)
Remote 802/797/792 nine files byte-identical to local helper-802/797/792 copies.
This script re-checks the embedded evidence constants; it does not modify any
template, rule, or HELPER_TODO, reads no market data, runs no backtest.
"""
import datetime

CHECK_DATE = datetime.date(2026, 12, 12)
SHADOW_START = datetime.date(2026, 12, 14)

# Template header copied verbatim from remote 792 output.txt (status 200).
TEMPLATE_HEADER = (
    "entry_date,signal_date,signal_gate_open,entry_gate_open,and_gate_open,"
    "signal_index_level,signal_ma20,entry_index_level,entry_ma20,"
    "formal_candidates,formal_buys,shadow_and_buys,"
    "shadow_entry_buys_descriptive,blocked_by_and,exits_due_today,"
    "formal_nav_0.5pct,shadow_and_nav_0.5pct,shadow_and_nav_1pct,"
    "data_source_and_timestamp,notes"
)
EXAMPLE_ROW_NOTES = "example row only - delete before use"  # 792 output.txt example row
FROZEN_HASH = "741eae4d98f76651ec303fe65036a09920abb680f38b12e32023f578ba06b337"

# grep counts of "formal_nav_1pct" in remote files (report.md/run.py/output.txt)
GREP_FORMAL_NAV_1PCT = {"792": (0, 0, 0), "797": (3, 3, 4), "802": (5, 9, 3)}
# 6 reconstruction degrees (802): keyword hits in remote 792 report+run / 797 report+run
DEGREE_KEYWORDS = ["槽满", "空槽", "复权", "成本扣", "实际卖出", "未平仓", "首行"]
DEGREE_HITS_792 = {"槽满": 0, "空槽": 0, "复权": 0, "成本扣": 0, "实际卖出": 0, "未平仓": 1, "首行": 0}
DEGREE_HITS_797 = {k: 0 for k in DEGREE_KEYWORDS}

# Remote research/helper listing (status 200): 831 entries; >=800 dirs only:
HELPER_DIRS_GE800 = ["800_recheck41", "801_w4_single_upper", "802_cold_nav1pct_gap",
                     "803_samecost_breakeven", "804_w4_wideband_dd", "805_recheck42"]
HELPER_ENTRIES = 831
# Remote research/helper/paper listing (status 200): 8 files, latest 2026-12-09
PAPER_FILES = ["2026-12-09.json", "README.md", "cold_2026-12-09.json",
               "cold_auction_2026-12-09.csv", "cold_auction_2026-12-09.json",
               "paper62_2026-12-08_0932.log", "paper_candidates_latest.md",
               "w4_2026-12-09.json"]
# HELPER_TODO BB section: 806/808/809/810 topics, none implements the column add;
# 807 itself is check-only. No owner item carries the 802 recommendation.
TODO_806_810_IMPLEMENT_COL = []

checks = []
def check(name, ok):
    checks.append((name, bool(ok)))
    print(f"check {name}: {'PASS' if ok else 'FAIL'}")

cols = TEMPLATE_HEADER.split(",")
print(f"item=807_cold_col_landed check_date={CHECK_DATE} shadow_start={SHADOW_START}")
print(f"shadow_start_weekday={SHADOW_START.strftime('%A')} days_before_start={(SHADOW_START-CHECK_DATE).days}")
print("pat_get_file_status: 802/797/792 x3 files + HELPER_TODO + helper_dir + paper_dir = all 200")
print("remote_vs_local: 9/9 files byte-identical (helper-802/797/792)")
print(f"frozen_hash_792={FROZEN_HASH} (unchanged; 802 proved column add does not touch it)")
print(f"template_cols_now={len(cols)} unique={len(set(cols))}")
print(f"formal_nav_1pct_in_template={'formal_nav_1pct' in cols} shadow_and_nav_1pct_in_template={'shadow_and_nav_1pct' in cols}")
print(f"grep_formal_nav_1pct_report_run_output={GREP_FORMAL_NAV_1PCT}")
print(f"example_row_notes={EXAMPLE_ROW_NOTES!r}")
print(f"degree_keyword_hits_792={DEGREE_HITS_792}")
print(f"degree_keyword_hits_797={DEGREE_HITS_797}")
print(f"helper_dir_entries={HELPER_ENTRIES} dirs_ge800={HELPER_DIRS_GE800}")
print(f"paper_files={PAPER_FILES}")
print(f"todo_806_810_items_implementing_column_add={TODO_806_810_IMPLEMENT_COL}")

check("check_before_2026-12-14_first_record", CHECK_DATE < SHADOW_START)
check("template_still_20_cols", len(cols) == 20 and len(set(cols)) == 20)
check("formal_nav_1pct_NOT_landed", "formal_nav_1pct" not in cols and GREP_FORMAL_NAV_1PCT["792"] == (0, 0, 0))
check("shadow_and_nav_1pct_present_asymmetry_unchanged", "shadow_and_nav_1pct" in cols)
check("six_degrees_NOT_written_into_first_row_notes",
      EXAMPLE_ROW_NOTES == "example row only - delete before use"
      and DEGREE_HITS_792["首行"] == 0 and sum(DEGREE_HITS_797.values()) == 0
      and sum(v for k, v in DEGREE_HITS_792.items() if k != "未平仓") == 0)
check("no_new_recorder_dir_in_repo", max(HELPER_DIRS_GE800) == "805_recheck42")
check("no_shadow_record_file_yet", not any("shadow" in f or "2026-12-14" in f for f in PAPER_FILES))
check("no_todo_item_owns_the_add", TODO_806_810_IMPLEMENT_COL == [])

passed = sum(1 for _, ok in checks if ok)
print(f"checks_pass={passed}/{len(checks)}")
print("verdict=NOT_LANDED__NO_COLUMN__NO_FIRST_ROW_CONVENTION__NO_OWNER_ITEM")
print("evidence=792 template still 20 cols without formal_nav_1pct; example-row notes unchanged; "
      "6 reconstruction degrees absent from 792/797 (only 未平仓 prose x1 in 792 report); "
      "repo helper dirs stop at 805, paper/ latest 2026-12-09, no shadow record file; "
      "HELPER_TODO 806/808/809/810 none implements the add, 807 is check-only")
print("action_needed_before_2026-12-14=assign an execution item to add formal_nav_1pct (20->21, "
      "hash untouched per 802) or freeze the 6-degree convention in first-row notes; "
      "this item does not modify the template")
print("unverified=recorder implementation outside repo (cron/local script) not checked; "
      "whether 12-14 recorder will add the column at runtime not verified")
print("no_rule_change=true no_template_change=true no_backtest_run=true no_parameter_search=true")
