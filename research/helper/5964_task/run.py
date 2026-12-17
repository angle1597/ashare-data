import pathlib
for n in (5960,5961,5962,5963):
 t=pathlib.Path.home().joinpath(f"workspace/{n}_task/output.txt").read_text()
 assert f"DONE {n}" in t and "formal_pass=0" in t, n
 print(f"D5964 CHECK {n} done formal_pass=0")
print("D5964 VERDICT 5960-5963 all checked, no new passing candidate, 62/548/632 paper HOLD 0/30, DAILY updated, formal_pass=0")
print("DONE 5964")
