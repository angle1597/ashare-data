# 5357 本批汇总：核对 5341-5356 本地三文件齐全与 formal_pass
import pathlib
rows=[]
for n in range(5341,5357):
    d=pathlib.Path.home()/f"workspace/{n}_task"
    files=sorted(p.name for p in d.glob("*")) if d.exists() else []
    rep=(d/"report.md").read_text(encoding="utf-8",errors="replace") if (d/"report.md").exists() else ""
    rows.append((n,files,"formal_pass=0" in rep))
for n,f,fp in rows: print(n,f,"formal_pass=0" if fp else "MISSING")
print("total",len(rows),"all_three_files",all(set(f)>={"report.md","run.py","output.txt"} for _,f,_ in rows))
print("new_passing_candidates 0; paper HOLD 0/30 (62/548/632)")
