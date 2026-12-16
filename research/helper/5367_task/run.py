import pathlib
for n in range(5363,5367):
    d=pathlib.Path.home()/f"workspace/{n}_task"
    files=sorted(p.name for p in d.glob("*") if p.is_file())
    rep=(d/"report.md").read_text(encoding="utf-8",errors="replace")
    print(n,files,"formal_pass=0" in rep)
print("new_passing_candidates 0; paper HOLD 0/30")
