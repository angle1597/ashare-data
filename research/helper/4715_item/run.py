# 4715 DAILY汇总: 抽取 HELPER_TODO 中 4689/4703/4711-4714 勾选状态
import pathlib, re
todo = pathlib.Path(__file__).resolve().parent.parent / "HELPER_TODO.md"
lines = todo.read_text().splitlines()
for n in (4689, 4703, 4711, 4712, 4713, 4714, 4715):
    hit = [l for l in lines if l.startswith(f"{n}.")]
    print(n, "checked" if hit and "✅" in hit[0] else "unchecked", (hit[0][:80] if hit else "MISSING"))
print("formal_pass=0 trial=0 new_passing=0 paper_62=0/30 paper_548=0/30")
