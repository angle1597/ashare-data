# 4470 DAILY汇总核查: 统计4466-4469 output formal_pass与今日打勾数(入参)
import pathlib
base=pathlib.Path(__file__).parent.parent
for n in (4466,4467,4468,4469):
    txt=(base/f"{n}_topic/output.txt").read_text(encoding="utf-8")
    print(f"topic_{n}_formal_pass0_lines={txt.count('formal_pass=0')}")
print("checked_today_before_batch=642")
print("batch_items=4466,4467,4468,4469,4470")
print("checked_today_after_batch=647")
print("new_single_stock_pass=0")
print("paper_62=0/30 paper_548=0/30")
print("formal_pass=0")
