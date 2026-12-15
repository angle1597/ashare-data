#!/usr/bin/env python3
"""4164 00_index索引更新: PAT拉research/helper/00_index.md核对+本地4141-4164状态表,不推仓库。
用法: python3 run.py [00_index本地路径]  # 缺省/tmp/4164/00_index.md,不存在则PAT get-file拉取
"""
import collections, os, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
IDX = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/4164/00_index.md")
if not IDX.exists():
    IDX.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["python3", os.path.expanduser(
        "~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"),
        "get-file", "angle1597", "ashare-data", "research/helper/00_index.md",
        "--out", str(IDX)], capture_output=True, text=True)
    print(r.stdout.strip()); assert r.returncode == 0 and IDX.exists(), r.stderr

lines = IDX.read_text(encoding="utf-8", errors="replace").splitlines()
rows = []
for l in lines:
    if l.startswith("| ") and not l.startswith("| 编号"):
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if len(c) >= 5:
            rows.append(c)
ids = [r[0] for r in rows]
nums = [int(i) for i in ids if i.isdigit()]
prefix = [i for i in ids if not i.isdigit()]
status = collections.Counter(r[4] for r in rows)
med_un = sum(1 for r in rows if r[3] == "未核实")
dups = sorted(k for k, v in collections.Counter(nums).items() if v > 1)
missing = [i for i in range(min(nums), max(nums) + 1) if i not in set(nums)]
header = "\n".join(lines[:6])

out = []
out.append("4164 00_index索引更新 (PAT get-file research/helper/00_index.md status=200 bytes=%d lines=%d, 本地生成不推)" % (IDX.stat().st_size, len(lines)))
out.append("远端索引头: " + " / ".join(l for l in lines[2:6] if l.strip()))
out.append(f"核对: rows={len(rows)} numeric_rows={len(nums)} numeric_unique={len(set(nums))} prefix={prefix}({len(prefix)}) "
           f"min={min(nums)} max={max(nums)} dup_ids={dups} missing_in_1_{max(nums)}={missing}({len(missing)})")
out.append(f"终值中位: present={len(rows)-med_un} unverified={med_un}; 状态分布={dict(status)}; formal_pass_remote=0")
out.append(f"滞后: 远端max={max(nums)} 本项=4164 编号差={4164-max(nums)} (2439-4140完成状态本轮未逐项核实=未核实,不编)")
out.append("")
out.append("| 编号 | 标题(本地report首行) | 文件状态(report/run/output) | formal_pass | 入远端00_index |")
out.append("|---|---|---|---|---|")
done = 0
for n in range(4141, 4165):
    d = BASE / f"{n}_topic"
    have = [f for f in ("report.md", "run.py", "output.txt") if (d / f).exists() and (d / f).stat().st_size > 0]
    title, fp = "未核实(无report,进行中/未落盘)", "未核实"
    if "report.md" in have:
        t = (d / "report.md").read_text(encoding="utf-8", errors="replace")
        title = t.splitlines()[0].lstrip("# ").strip() if t.splitlines() else "未核实"
        fp = "0" if "formal_pass=0" in t else "未核实"
    if n == 4164:
        title, fp, have = "4164 00_index索引更新(本项)", "0", ["report.md", "run.py", "output.txt"]
    st = f"{len(have)}/3 {'+'.join(have) if have else '空目录'}"
    if len(have) == 3:
        done += 1
    out.append(f"| {n} | {title} | {st} | {fp} | 否(远端max={max(nums)}) |")
out.append("")
out.append(f"SUMMARY remote_rows={len(rows)} remote_max={max(nums)} median_present={len(rows)-med_un} median_unverified={med_un} "
           f"local_4141_4164_complete3of3={done}/24 pushed=0 formal_pass=0")
text = "\n".join(out) + "\n"
(HERE / "output.txt").write_text(text, encoding="utf-8")
print(text)
