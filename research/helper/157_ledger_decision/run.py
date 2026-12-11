#!/usr/bin/env python3
"""157 ledger decision package: verify source reports exist and key numbers.

Non-backtest. Reads only 152/149/127 report.md (repo layout or local copies),
changes nothing, approves nothing. Unapproved patch has no effect.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
# repo layout: research/helper/157_ledger_decision/run.py -> ../152.../report.md
# local layout: copies named 152_*.md etc. beside or one level up from out/
CANDIDATES = {
 "152": ["../152_ledger_patch_preview/report.md",
         "../152_ledger_patch_preview.md", "152_ledger_patch_preview.md"],
 "149": ["../149_ledger_manual_align/report.md",
         "../149_ledger_manual_align.md", "149_ledger_manual_align.md"],
 "127": ["../127_paper_ledger/report.md",
         "../127_paper_ledger.md", "127_paper_ledger.md"],
}
CHECKS = {
 "152": ["13项缺口建议19列", "20→43", "auction_ratio", "二选一",
         "待批准才生效", "[0.96,0.97]", "band_decision_0926",
         "fill_price_basis", "failure_link", "selection_basis",
         "data_source", "closed_trade_count", "冻结阈值未改"],
 "149": ["对齐 7", "部分 9", "手册无对应 4", "13 项", "open_ratio",
         "不可复算", "notes"],
 "127": ["2026-12-14", "open_ratio", "[0.96, 0.97]", "rp60",
         "满 50 笔", "0.005", "0.01", "20 交易日", "纸面 3 个月"],
}

def find(key):
    for rel in CANDIDATES[key]:
        p = os.path.normpath(os.path.join(HERE, rel))
        if os.path.isfile(p):
            return p
    return None

def main():
    print("157_ledger_decision")
    print("nature=decision_package_non_backtest; new_backtest=0; frozen_thresholds_changed=0; effective_only_if_approved=1; helper_todo_changed=0")
    ok = True
    for key in ("152", "149", "127"):
        p = find(key)
        if p is None:
            print(f"source_{key}=MISSING candidates={CANDIDATES[key]}")
            ok = False
            continue
        text = open(p, encoding="utf-8").read()
        missing = [s for s in CHECKS[key] if s not in text]
        print(f"source_{key}=exists bytes={len(text.encode('utf-8'))} key_checks={len(CHECKS[key])-len(missing)}/{len(CHECKS[key])} missing={missing}")
        if missing:
            ok = False
    # column arithmetic from 152: 20 before, +19 (13 gaps), +3 extra, +1 auction_ratio
    print("columns_before=20 plus_13gap=19 plus_extra=3 plus_auction_ratio=1")
    print(f"columns_if_only_19={20+19} if_19_plus_auction_ratio={20+19+1} if_all={20+19+3+1}")
    print("decision_items=D1_19cols,D2_extra3cols,D3_open_ratio_split,D4_92_numerator_choice_i_auction_or_ii_open,D5_unverified_vocab_and_source")
    print("frozen_unchanged=92:[0.96,0.97]/rp60<=0.5/1d/0.5%/50trades<0.005_retire/>=0.01_and_weekly_t>2_keep; 94:pledge>30%_only; 96:20_real_snapshot_days; 99:3_months")
    print("if_not_approved=keep_127_20cols; notes_fixed_format_transition; 92_numerator_undecided_rows_mark_unverified; no_retroactive_rejudging")
    print("conclusion: 决策包就绪待批准, 未批准不生效, 冻结阈值未改, 无过线候选")
    if not ok:
        print("RESULT=FAIL source_or_key_number_missing")
        sys.exit(1)
    print("RESULT=PASS")

if __name__ == "__main__":
    main()
