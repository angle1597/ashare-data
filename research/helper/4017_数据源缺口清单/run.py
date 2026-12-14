#!/usr/bin/env python3
"""4017 数据源缺口清单：解析 HELPER_TODO.md，提取北向/融资/龙虎榜/回购相关行计数与关键项原文。
只读本地文件，不联网、不爬取（403/429 停、不绕过——本脚本无网络请求）。
用法: python3 run.py [HELPER_TODO.md 路径]
默认路径为同批目录 ../HELPER_TODO.md。
"""
import re
import sys
from pathlib import Path

KEYWORDS = ["北向", "融资", "龙虎榜", "回购"]
# 关键项编号（任务指定第5/17/39/51项，及直接相关的后续卡点/关闭项）
KEY_ITEMS = [4, 5, 15, 17, 18, 39, 51, 52, 97, 332, 1337, 1347, 1352, 4017]


def main() -> int:
    todo = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "HELPER_TODO.md"
    lines = todo.read_text(encoding="utf-8", errors="replace").splitlines()
    print(f"source={todo}")
    print(f"total_lines={len(lines)}")
    for kw in KEYWORDS:
        hits = [(i + 1, ln) for i, ln in enumerate(lines) if kw in ln]
        checked = sum(1 for _, ln in hits if "✅" in ln)
        print(f"keyword={kw} hit_lines={len(hits)} checked_lines={checked} unchecked_lines={len(hits) - checked}")
    print("--- key items (verbatim) ---")
    for n in KEY_ITEMS:
        pat = re.compile(rf"^{n}\.\s")
        matched = [(i + 1, ln) for i, ln in enumerate(lines) if pat.search(ln)]
        if not matched:
            print(f"item={n} NOT_FOUND")
        for lineno, ln in matched:
            print(f"item={n} line={lineno} checked={'✅' in ln} :: {ln}")
    print("formal_pass=0")
    print("note=区间/行数均引自上方原文行；原文未给出的区间一律未核实，不推断。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
