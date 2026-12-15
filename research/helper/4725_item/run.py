# 4725 DAILY汇总: 只汇总4721-4724已交付文件与4689/4703状态, 不新增回测
import pathlib, re
base = pathlib.Path(__file__).resolve().parent.parent
for n in (4721,4722,4723,4724):
    d = base / f"{n}_item"
    files = sorted(p.name for p in d.iterdir())
    rep = (d/"report.md").read_text()
    print(n, files, "formal_pass=0" in rep, "bytes", (d/"report.md").stat().st_size, (d/"output.txt").stat().st_size)
todo = (base/"HELPER_TODO.md").read_text().splitlines()
for n in (4647,4689,4703,4721,4722,4723,4724,4725):
    line = next((l for l in todo if re.match(rf"^{n}\.", l)), "")
    print(n, "checked" if "✅" in line else "unchecked", line[:60])
daily = (base/"DAILY_2026-12-16.md").read_text()
print("daily_sections", re.findall(r"^## (\d+) 更新", daily, re.M))
print("new_pass_candidates=0 paper_62=0/30 paper_548=0/30")
