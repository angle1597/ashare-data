#!/usr/bin/env python3
"""2110 W4 slippage preregistration execution-readiness check (read-only).

Checks local files/tokens only: 1665 preregistration, auction collection
scripts/workflows, first-minute extraction, W4 leg recorder.
No network fetch, no order, no push.
"""
import ast
import json
import os
import sys

WS = os.path.expanduser("~/workspace")

PATHS = {
    "prereg_1665_report": f"{WS}/1665_task/report.md",
    "helper02_collect": f"{WS}/helper-02-auction/collect_auction_0930.py",
    "helper02_workflow_copy": f"{WS}/helper-02-auction/auction-0930.yml",
    "helper02_test_json": f"{WS}/helper-02-auction/results/auction_2026-12-11_test.json",
    "tdx_auction": f"{WS}/ashare-data/crawl/auction.py",
    "tdx_workflow": f"{WS}/ashare-data/.github/workflows/crawl-auction.yml",
    "hf_backfill": f"{WS}/ashare-data/crawl/hf_backfill.py",
    "installed_0930_workflow": f"{WS}/ashare-data/.github/workflows/auction-0930.yml",
}
COLLECT_DIRS = [f"{WS}/helper-02-auction", f"{WS}/ashare-data/crawl"]


def read(p):
    with open(p, encoding="utf-8", errors="ignore") as f:
        return f.read()


def main():
    checks = []
    texts = {}
    for name, p in PATHS.items():
        exists = os.path.isfile(p)
        if name != "installed_0930_workflow":  # absence = gap check below
            checks.append((f"exists[{name}]", exists, p))
        texts[name] = read(p) if exists else ""

    for name in ("helper02_collect", "tdx_auction", "hf_backfill"):
        try:
            ast.parse(texts[name]); ok = True
        except SyntaxError:
            ok = False
        checks.append((f"py_parse[{name}]", ok, ""))

    token_checks = [
        ("1665_kill_line", "prereg_1665_report", "中位>0.15%候选降级"),
        ("1665_w4_separate_stratum", "prereg_1665_report", "W4腿同字段单独分层记录、不并入主判中位"),
        ("1665_min_legs_30", "prereg_1665_report", "有效腿满 30 腿"),
        ("1665_buy_sell_10", "prereg_1665_report", "买腿≥10"),
        ("1665_missing_gt30", "prereg_1665_report", ">30%"),
        ("1665_403_429", "prereg_1665_report", "403/429"),
        ("1665_buy_formula", "prereg_1665_report",
         "slippage_pct = (first_min_price - auction_price) / auction_price * 100"),
        ("1665_sell_formula", "prereg_1665_report",
         "slippage_pct = (auction_price - first_min_price) / auction_price * 100"),
        ("helper02_sina_spot", "helper02_collect", "stock_zh_a_spot_sina"),
        ("helper02_open_preclose", "helper02_collect", 'open=df["今开"]'),
        ("helper02_no_turnover_note", "helper02_collect", "turnover proxy is NOT available"),
        ("helper02_workflow_cron_0930", "helper02_workflow_copy", 'cron: "30 1 * * 1-5"'),
        ("tdx_opening_match", "tdx_auction", "opening_match_history"),
        ("tdx_auc_price", "tdx_auction", "auc_price=t.price"),
        ("tdx_workflow_cron_1630bj", "tdx_workflow", 'cron: "30 8 * * 1-5"'),
        ("hf_0930_bar_only", "hf_backfill", 'hm == "09:30"'),
        ("hf_end_2026_08", "hf_backfill", "2026-08-06/07"),
    ]
    for name, src, tok in token_checks:
        checks.append((name, tok in texts[src], tok))

    # gaps: absence is the finding, recorded explicitly
    checks.append(("gap_installed_0930_workflow_absent",
                   not os.path.isfile(PATHS["installed_0930_workflow"]),
                   PATHS["installed_0930_workflow"]))
    joined = ""
    for d in COLLECT_DIRS:
        for root, _dirs, files in os.walk(d):
            for fn in files:
                if fn.endswith(".py"):
                    joined += read(os.path.join(root, fn)) + "\n"
    checks.append(("gap_no_first_min_extractor_in_collect_scripts",
                   "first_min_price" not in joined and "09:31" not in joined, ""))
    checks.append(("gap_no_slippage_leg_recorder_in_collect_scripts",
                   "slippage_pct" not in joined and "valid_flag" not in joined, ""))
    checks.append(("gap_helper02_no_403_handling_token",
                   "403" not in texts["helper02_collect"]
                   and "429" not in texts["helper02_collect"], ""))

    # verbatim test-snapshot numbers (2026-12-11 pipeline test, NOT 09:25)
    try:
        tj = json.loads(texts["helper02_test_json"])
    except Exception:
        tj = {}
    for k in ("date", "test_mode", "snapshot_time", "rows_main_board",
              "rows_before_filter", "gap_pct_median", "gap_pct_mean",
              "n_gap_gt_5pct", "n_gap_lt_minus_5pct",
              "n_open_eq_limit_up", "n_open_eq_limit_down"):
        print(f"TEST_JSON {k}={tj.get(k)}")
    checks.append(("test_json_is_test_mode", tj.get("test_mode") is True, ""))
    checks.append(("test_json_rows_3191", tj.get("rows_main_board") == 3191, ""))

    n_pass = 0
    for name, ok, detail in checks:
        print(f"CHECK {name} {'PASS' if ok else 'FAIL'}" + (f" {detail}" if detail else ""))
        n_pass += int(ok)
    print(f"SUMMARY checks={len(checks)} pass={n_pass} fail={len(checks) - n_pass}")
    print("READINESS auction_price_routes=code_present(helper02_sina+tdx_postclose) "
          "live_0925_workflow_installed=NO first_min_extractor=NO "
          "w4_leg_recorder=NO w4_own_kill_line_in_1665=NO")
    print("VERDICT not_ready_for_complete_W4_slippage_record "
          "sample=0 no_verdict no_pass_claim")
    return 0 if n_pass == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
