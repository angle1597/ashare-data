#!/usr/bin/env python3
"""4936 00_index 索引刷新。只读 HELPER_TODO.md，不推仓库、不改 TODO。
规则（明示）：
- 编号项：行首正则 ^\\d+\\. 逐行解析（重复编号逐行保留并计数，不去重）。
- 状态：行内含 ✅ 为已打勾，否则未打勾；未打勾逐个列出。
- 结论一句：✅ 后文本截前80字（| 替换为 / 防破表）；未打勾记「—」。
- 交付目录：整行正则抽第一个 research/helper/... 路径（止于空白/括号/中文标点），
  抽不到标「🔴缺失」；抽到只证明 TODO 文本写了路径，仓库内报告是否存在本地未核实，不假装核过。
输出 stdout（tee output.txt）并写同目录 00_index.md 草稿（待推 research/helper/00_index.md）。
"""
import re, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
TODO = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "HELPER_TODO.md"
PATH_RE = re.compile(r"research/helper/[^\s）)（(，。；、：:]+")

def main():
    lines = TODO.read_text(errors="replace").splitlines()
    rows = []
    for ln in lines:
        m = re.match(r"^(\d+)\.", ln)
        if not m:
            continue
        num = int(m.group(1))
        checked = "✅" in ln
        concl = ln.split("✅", 1)[1].strip()[:80].replace("|", "/") if checked else "—"
        pm = PATH_RE.search(ln)
        path = pm.group(0).rstrip("/.") if pm else "🔴缺失"
        rows.append((num, checked, concl, path))
    total = len(rows)
    n_checked = sum(1 for r in rows if r[1])
    unchecked = [r[0] for r in rows if not r[1]]
    dup = sorted(n for n, c in Counter(r[0] for r in rows).items() if c > 1)
    missing = [r for r in rows if r[3] == "🔴缺失"]
    missing_checked = sum(1 for r in missing if r[1])
    print(f"INPUT4936 todo={TODO.name} lines={len(lines)} numbered_items={total} checked={n_checked} unchecked={len(unchecked)}")
    print(f"UNCHECKED4936 {unchecked}")
    print(f"DUPLICATE4936 numbers={dup} count={len(dup)} distinct_numbers={len(set(r[0] for r in rows))} min={min(r[0] for r in rows)} max={max(r[0] for r in rows)}")
    print(f"PATH4936 extracted={total-len(missing)} missing={len(missing)} missing_checked={missing_checked} missing_unchecked={len(missing)-missing_checked}")
    print("NOTE4936 交付目录仅为TODO文本抽取计数;仓库内报告存在性本地未核实,未逐个核,不假装核过。")
    print("formal_pass=0")

    md = ["# HELPER 00_index（草稿，待推 research/helper/00_index.md）", "",
          f"汇总：编号项 {total}（逐行计，重复编号 {len(dup)} 个：{dup}）、已打勾 {n_checked}、未打勾 {len(unchecked)} {unchecked}。",
          f"交付目录：文本抽到路径 {total-len(missing)} 项、🔴缺失 {len(missing)} 项（已打勾中缺失 {missing_checked} 项）。",
          "注：路径仅从 TODO 文本抽取，仓库内报告是否存在未核实；结论一句为 ✅ 后文本前80字。", "",
          "| 编号 | 状态 | 结论一句 | 交付目录 |", "|---:|---|---|---|"]
    for num, checked, concl, path in rows:
        md.append(f"| {num} | {'✅已打勾' if checked else '⬜未打勾'} | {concl} | {path} |")
    md += ["", "formal_pass=0（本索引为文本解析，无新回测、无过线候选）。"]
    (HERE / "00_index.md").write_text("\n".join(md) + "\n")
    print(f"WROTE4936 00_index.md rows={total}")

if __name__ == "__main__":
    main()
