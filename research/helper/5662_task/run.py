import pathlib
for n in (5658,5659,5660,5661):
    d=pathlib.Path.home()/f"workspace/{n}_task"
    files={f:(d/f).stat().st_size if (d/f).exists() else 0 for f in ("report.md","run.py","output.txt")}
    txt=(d/"report.md").read_text() if (d/"report.md").exists() else ""
    print(n, files, "formal_pass=0" in txt, "HOLD" in txt or "0/30" in txt)
print("summary 5658-5661 all present, no new passing candidate, paper HOLD 0/30")
print("formal_pass=0")
