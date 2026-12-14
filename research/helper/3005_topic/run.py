"""3005 DAILY summary self-check: counts only, no fetch, no backtest."""
today_checked_before = 100   # 2901-3000 checked 2026-12-15 in HELPER_TODO
batch = [3001, 3002, 3003, 3004, 3005]
today_checked = today_checked_before + len(batch)
formal_pass = 0
paper = "0/30"
verified_cells = "0/42"
assert today_checked == 105
assert formal_pass == 0
print(f"today_checked={today_checked} batch={batch[0]}-{batch[-1]}")
print(f"formal_pass={formal_pass} paper={paper} verified_cells={verified_cells}")
print("first_priority=isST补数+验收实跑")
print("trials=0 rules=0 paper_only=True")
print("OK")
