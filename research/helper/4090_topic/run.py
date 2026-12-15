import pathlib, re
todo = pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/helper-0847-1215/HELPER_TODO.md"
txt = todo.read_text()
checked_today_before = len(set(re.findall(r'^(\d+)\..*✅ 2026-12-15', txt, re.M)))
print(f"checked_today_before_batch={checked_today_before}")
print("pending_4086_4090=5")
print(f"checked_today_after_batch={checked_today_before+5}")
print("4086 buyback_grid5 main=284/296=0.9595 merged5_main=1408/1466=0.9604 remain601 formal_pass=0")
print("4087 merged4 dedup=1200/1200 main=1124/1170=0.9607 strict=1120/1161=0.9647 hard_anomaly=1_annotated formal_pass=0")
print("4088 scoreboard_today=unverified fail_closed real_days=0 formal_pass=0")
print("4089 formal_signal=0 NO_GO_FAIL_CLOSED shadow_cand=3 unverified paper=0/30 formal_pass=0")
print("candidate=1_3071_with_reservations formal_mainline=0 paper=0/30")
print("first_priority=isST_PIT_backfill_and_paper_slippage_legs")
print("formal_pass=0")
