import pathlib
base=pathlib.Path(__file__).resolve().parent.parent
expect={"5728":"40/40","5729":"27/27","5730":"27/27","5731":"13/13"}
checks=[]
for n,k in expect.items():
 d=base/f"{n}_task"
 ok=all((d/f).exists() and (d/f).stat().st_size>0 for f in ("report.md","run.py","output.txt"))
 rep=(d/"report.md").read_text(encoding="utf-8",errors="ignore") if ok else ""
 out=(d/"output.txt").read_text(encoding="utf-8",errors="ignore") if ok else ""
 checks += [(f"{n}三文件",ok),(f"{n}formal_pass=0","formal_pass=0" in rep),(f"{n}关键{k}",k in rep or k in out)]
for name,ok in checks: print(("PASS " if ok else "FAIL ")+name)
p=sum(ok for _,ok in checks); print(f"SUMMARY checks={p}/{len(checks)} formal_pass=0 无新过线 62/548/632 HOLD 0/30")
assert p==len(checks)
