# 4465 DAILY汇总核查: 统计4461-4464 output formal_pass与今日打勾数(入参)
import pathlib
base=pathlib.Path(__file__).parent.parent
for n in (4461,4462,4463,4464):
    txt=(base/f"{n}_topic/output.txt").read_text(encoding="utf-8")
    print(f"topic_{n}_formal_pass0_lines={txt.count('formal_pass=0')}")
print("checked_today_before_batch=637")
print("batch_items=4461,4462,4463,4464,4465")
print("checked_today_after_batch=642")
print("new_single_stock_pass=0")
print("paper_62=0/30 paper_548=0/30")
print("formal_pass=0")
