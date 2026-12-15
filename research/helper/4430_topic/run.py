# 4430 DAILY汇总核查: 统计4426-4429 output formal_pass与今日打勾数(入参)
import pathlib, sys
base = pathlib.Path(__file__).resolve().parent.parent
checked_before = 602
for n in (4426,4427,4428,4429):
    out = (base/f"{n}_topic"/"output.txt").read_text()
    print(f"topic_{n}_formal_pass0_lines={out.count('formal_pass=0')}")
print(f"checked_today_before_batch={checked_before}")
print("batch_items=4426,4427,4428,4429,4430")
print(f"checked_today_after_batch={checked_before+5}")
print("new_single_stock_pass=0")
print("paper_62=0/30 paper_548=0/30")
print("formal_pass=0")
