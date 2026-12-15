import os, pathlib, re, time
base = pathlib.Path.home() / "workspace/helper-work"
nums = (4276, 4277, 4278, 4279)

def check():
    out = {}
    for n in nums:
        d = base / f"{n}_topic"
        files = {f: (d / f).exists() for f in ("report.md", "run.py", "output.txt")}
        fp = None
        if files["output.txt"]:
            m = re.findall(r"formal_pass=(\d)", (d / "output.txt").read_text(errors="ignore"))
            fp = m[-1] if m else None
        out[n] = (d, files, fp)
    return out

# 4276-4279 may still be produced in parallel: wait/retry up to ~8 min, else incomplete, no fabrication
wait_s = int(os.environ.get("HELPER_WAIT_SECONDS", "480"))
deadline = time.time() + wait_s
state = check()
while not all(all(f.values()) for _, f, _ in state.values()) and time.time() < deadline:
    time.sleep(30)
    state = check()

complete = 0
for n in nums:
    d, files, fp = state[n]
    ok = all(files.values())
    complete += ok
    print(n, "dir_exists=", d.exists(), files, "formal_pass=", fp,
          "status=complete" if ok else "status=incomplete")
print(f"batch_complete={complete}/4")
if complete < 4:
    print("status=incomplete missing_not_fabricated=1")
    print("formal_pass=0")
    raise SystemExit(0)

# numbers copied from 4276-4279 output.txt (and 4275 for 62/548/Q1 status), not recomputed
print("4276 gates_pass=0/5 HOLD booked=0 paper=0/30 panel_max=2026-12-14 today_rows=0 isST_missing_rows=12766 last_full_day=2026-12-08 sha16=c7dcdf6a61ce33ea unchanged_vs_4271=True verdict=PRE_CLOSE_PRE_1630_INCREMENTAL_NOT_DUE")
print("4277 HOLD booked=0 ledger_rows=0 panel_max=2026-12-08 daily_max=2026-12-14 gate_source_max>=2026-12-15 announce_max=2026-11-28 start=2026-12-16")
print("4278 TARGET_WINDOW_NOT_YET_OPEN_NO_EARLY_COLLECT ledger_rows=0 collect_days=0 target_collect_date=2026-12-16 browser_opened=0")
print("4279 Q1_trim_smallest5pct net=2.3508 orig_net=2.4461 net_ratio=0.9610 maxDD_net=-0.4041 orig_maxDD_net=-0.4080 weekly_t=+1.7579 orig_weekly_t=+1.8096 turnover=18.1671 orig_turnover=17.1900 drop_n_mean=28.1 trim_n_mean=543.0 combo_not_single_stock")
print("batch=4276-4279 all_formal_pass=0 new_single_stock_pass=0 paper_62=0/30 paper_548=0/30")
print("q1_4241_formal_pass=1 combo_not_single_stock q1_2026_net=0.8863")
print("first_priority=1630_incremental_rerun_4276_fivegate")
print("formal_pass=0")
