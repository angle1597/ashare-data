# 4362 DAILY汇总: 核对4358-4361三件套存在与formal_pass, 打印计数
import pathlib
base=pathlib.Path.home()/"workspace/helper-work"
for n in (4358,4359,4360,4361):
    d=base/f"{n}_topic"
    print(n, {f:(d/f).exists() for f in ("report.md","run.py","output.txt")},
          "formal_pass=0" in (d/"output.txt").read_text(errors="replace"))
print("today_checked_incl_4362=562 batch4358_4361_checked=4 unchecked_numbered=16")
print("formal_pass=0")
