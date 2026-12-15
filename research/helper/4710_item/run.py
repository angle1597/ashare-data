# 4710 DAILY汇总: 只汇总4706-4709已落盘output结论, 不新增回测. formal_pass=0 trial=0
import pathlib
base=pathlib.Path(__file__).resolve().parent.parent
for n in (4706,4707,4708,4709):
    p=base/f"{n}_item"/"output.txt"
    print(n, "output_exists", p.exists(), "bytes", p.stat().st_size if p.exists() else 0)
print("4689/4703 pending 09:00-09:25 scoreboard first collection, 0 rows fail-closed")
print("new_formal_pass=0 paper62=0/30 paper548=0/30")
