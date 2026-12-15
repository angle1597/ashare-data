# 4372 DAILY汇总准备: 实测TODO今日打勾数与4368-4371打勾状态(结论占位待父级填)
import pathlib, re
todo = pathlib.Path.home() / "workspace/goals/goal-4/hidden_files/helper-1657-1215/HELPER_TODO_latest.md"
text = todo.read_text(errors="replace")
lines = [l for l in text.splitlines() if re.match(r"^\d+\.", l)]
today_checked = text.count("✅ 2026-12-15")
unchecked = [l for l in lines if "✅" not in l]
print(f"today_checked_2026-12-15={today_checked}")
print(f"numbered_total={len(lines)} checked_numbered={len(lines)-len(unchecked)} unchecked_numbered={len(unchecked)}")
for n in range(4367, 4373):
    m = [l for l in lines if l.startswith(f"{n}.")]
    print(n, "checked" if m and "✅" in m[0] else "unchecked")
base = pathlib.Path.home() / "workspace/helper-work"
for n in range(4368, 4372):
    d = base / f"{n}_topic"
    print(n, {f: (d / f).exists() for f in ("report.md", "run.py", "output.txt")})
proj = today_checked + sum(1 for n in range(4368, 4373)
    if not any(l.startswith(f"{n}.") and "✅" in l for l in lines))
print(f"projected_today_checked_if_4368_4372_all_checked={proj}")
print("placeholder: 4368-4371结论待父级填入, 本稿不推仓库/不改TODO/不写DAILY")
print("formal_pass=0")
