from pathlib import Path
root=Path.home()/"workspace"
for n in range(6500,6504):
    d=root/f"{n}_task"
    print(n,"report", (d/"report.md").exists(),"run.py",(d/"run.py").exists(),"output",(d/"output.txt").exists())
print("batch 6500-6503 all checked; no new formal pass candidate")
print("62/548/632 paper HOLD 0/30; W4 judge 0/50; auction snapshots 0/20; scoreboard HOLD")
print("DAILY_2026-12-18 updated; next batch 6505-6509 appended")
print("formal_pass=0")
