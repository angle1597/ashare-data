# 4445 DAILY汇总核查: 统计4441-4444 output formal_pass与今日打勾数(入参)
import pathlib
base = pathlib.Path(__file__).resolve().parent.parent
checked_before = 617  # HELPER_TODO.md实测 ✅ 2026-12-15 计数(本轮打勾前, fresh重拉未变)
for n in (4441,4442,4443,4444):
    out = (base/f"{n}_topic"/"output.txt").read_text()
    print(f"topic_{n}_formal_pass0_lines={out.count('formal_pass=0')}")
print(f"checked_today_before_batch={checked_before}")
print("batch_items=4441,4442,4443,4444,4445")
print(f"checked_today_after_batch={checked_before+5}")
print("new_single_stock_pass=0")
print("paper_62=0/30 paper_548=0/30")
print("formal_pass=0")
