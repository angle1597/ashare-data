import pathlib
base=pathlib.Path.home()/"workspace/helper-work"
for n in (4256,4257,4258,4259):
    d=base/f"{n}_topic"
    print(n, {f:(d/f).exists() for f in ("report.md","run.py","output.txt")},
          "formal_pass=0" in (d/"report.md").read_text(encoding="utf-8",errors="replace"))
print("batch=4256-4259 all_formal_pass=0 new_single_stock_pass=0 paper_62=0/30 paper_548=0/30")
print("first_priority=1630_incremental_rerun_4256_gate")
