import pathlib
base=pathlib.Path.home()/"workspace/helper-work"
for n in (4261,4262,4263,4264):
    d=base/f"{n}_topic"
    print(n, {f:(d/f).exists() for f in ("report.md","run.py","output.txt")},
          "formal_pass=0" in (d/"report.md").read_text(encoding="utf-8",errors="replace"))
print("batch=4261-4264 all_formal_pass=0 new_single_stock_pass=0 paper_62=0/30 paper_548=0/30")
print("q1_2026_net=0.8863 q1_2026_dd=-0.2737 q1_2026_weekly_t=-0.3108 q1_full_net=2.4461")
print("first_priority=1630_incremental_rerun_4261_gate")
