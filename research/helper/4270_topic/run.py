import pathlib
base=pathlib.Path.home()/"workspace/helper-work"
for n in (4266,4267,4268,4269):
    d=base/f"{n}_topic"
    files={f:(d/f).exists() for f in ("report.md","run.py","output.txt")}
    print(n, "dir_exists=", d.exists(), files,
          "status=complete" if all(files.values()) else "status=in_progress_unverified")
# numbers copied from 4265 output.txt / parent brief, not recomputed
print("batch=4266-4269 in_progress_unverified new_single_stock_pass=0 paper_62=0/30 paper_548=0/30")
print("q1_4241_formal_pass=1 combo_not_single_stock q1_2026_net=0.8863")
print("first_priority=1630_incremental_rerun_4266")
print("formal_pass=0")
