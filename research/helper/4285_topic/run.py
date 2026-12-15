import pathlib, re
base = pathlib.Path.home() / "workspace/helper-work"
nums = (4281, 4282, 4283, 4284)
complete = 0
for n in nums:
    d = base / f"{n}_topic"
    files = {f: (d / f).exists() for f in ("report.md", "run.py", "output.txt")}
    fp = None
    if files["output.txt"]:
        m = re.findall(r"formal_pass=(\d)", (d / "output.txt").read_text(errors="ignore"))
        fp = m[-1] if m else None
    ok = all(files.values())
    complete += ok
    print(n, "dir_exists=", d.exists(), files, "formal_pass=", fp,
          "status=complete" if ok else "status=incomplete")
print(f"batch_complete={complete}/4")
if complete < 4:
    print("status=incomplete missing_not_fabricated=1")
    print("formal_pass=0")
    raise SystemExit(0)
# numbers copied from 4281-4284 output.txt, not recomputed
print("4281 gates_pass=0/5 HOLD booked=0 paper=0/30 panel_max=2026-12-14 today_rows=0 isST_missing_rows=12766 last_full_day=2026-12-08 sha16=c7dcdf6a61ce33ea unchanged_vs_4276=True verdict=PRE_1630")
print("4282 HOLD booked=0 ledger_rows=0 panel_max=2026-12-08 daily_max=2026-12-14 gate_source_max>=2026-12-15 announce_max=2026-11-28 start=2026-12-16")
print("4283 TARGET_WINDOW_NOT_YET_OPEN_NO_EARLY_COLLECT ledger_rows=0 collect_days=0 target_collect_date=2026-12-16 browser_opened=0")
print("4284 Q1_trim_smallest5pct_2026 net=0.8860 orig_net=0.8863 net_ratio=0.9997 maxDD_net=-0.2707 orig_maxDD_net=-0.2737 weekly_t=-0.3196 orig_weekly_t=-0.3108 turnover_2026=2.7918 orig_turnover_2026=2.6214 combo_not_single_stock")
print("batch=4281-4284 all_formal_pass=0 new_single_stock_pass=0 paper_62=0/30 paper_548=0/30")
print("q1_4241_formal_pass=1 combo_not_single_stock q1_2026_net=0.8863")
print("first_priority=1630_incremental_rerun_4281_fivegate")
print("formal_pass=0")
