# 5717 本批汇总机检: 5713-5716 三文件齐全+formal_pass=0+关键计数
import pathlib
base = pathlib.Path(__file__).resolve().parent.parent
expect = {"5713": "26/26", "5714": "6/7", "5715": "39/39", "5716": "17/17"}
checks = []
for n, key in expect.items():
    d = base / f"{n}_task"
    files = all((d / f).exists() and (d / f).stat().st_size > 0 for f in ("report.md","run.py","output.txt"))
    rep = (d/"report.md").read_text(encoding="utf-8", errors="ignore") if files else ""
    out = (d/"output.txt").read_text(encoding="utf-8", errors="ignore") if files else ""
    checks.append((f"{n} 三文件齐全", files))
    checks.append((f"{n} formal_pass=0", "formal_pass=0" in rep))
    checks.append((f"{n} 关键计数{key}", key in rep or key in out))
for name, ok in checks:
    print(("PASS " if ok else "FAIL ") + name)
passed = sum(ok for _, ok in checks)
print(f"SUMMARY checks={passed}/{len(checks)} formal_pass=0 无新过线 62/548/632 HOLD 0/30")
assert passed == len(checks)
