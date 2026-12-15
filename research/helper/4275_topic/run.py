import pathlib, re
base=pathlib.Path.home()/"workspace/helper-work"
for n in (4271,4272,4273,4274):
    d=base/f"{n}_topic"
    files={f:(d/f).exists() for f in ("report.md","run.py","output.txt")}
    fp=None
    if files["output.txt"]:
        m=re.findall(r"formal_pass=(\d)", (d/"output.txt").read_text(errors="ignore"))
        fp=m[-1] if m else None
    print(n, "dir_exists=", d.exists(), files, "formal_pass=", fp,
          "status=complete" if all(files.values()) else "status=in_progress_unverified")
# numbers copied from 4271-4274 output.txt / 4241, not recomputed
print("4271 gates_pass=0/5 HOLD paper=0/30 panel_max=2026-12-14 isST_missing_rows=12766")
print("4272 HOLD booked=0 ledger_rows=0 panel_max=2026-12-08 daily_max=2026-12-14")
print("4273 TARGET_WINDOW_NOT_YET_OPEN ledger_rows=0 collect_days=0")
print("4274 Q1 cost 0.5/1.0/1.5pct net=2.4461/2.2443/2.0589 weekly_t=+1.8096/+1.6744/+1.5389 breakeven_oneway=5.6636pct combo_not_single_stock")
print("batch=4271-4274 all_formal_pass=0 new_single_stock_pass=0 paper_62=0/30 paper_548=0/30")
print("q1_4241_formal_pass=1 combo_not_single_stock q1_2026_net=0.8863")
print("first_priority=1630_incremental_rerun_4271_fivegate")
print("formal_pass=0")
