#!/usr/bin/env python3
"""986 索引增量更新七: 977-981 结论并入 00_index.md (本地副本), 正式过线复核.
只追加 977-981 五行 + 表尾 986 增量注记; 旧条目零改动 (断言旧文逐行按序包含).
数据源: PAT get-file 拉 research/helper/00_index.md 与 research/HELPER_TODO.md.
trials=1 (一次机械并入, 无选参/无新回测).
"""
import json, re, subprocess, sys
from pathlib import Path

HELPER = Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
OUT_DIR = Path(__file__).resolve().parent
NUMS = [977, 978, 979, 980, 981]

def fetch(path):
    r = subprocess.run([sys.executable, str(HELPER), "get-file", "angle1597", "ashare-data", path],
                       capture_output=True, text=True)
    assert r.returncode == 0, (path, r.stderr[:500])
    d = json.loads(r.stdout)
    assert d.get("content"), path
    return d["content"], d.get("sha", "")

def main():
    index, index_sha = fetch("research/helper/00_index.md")
    todo, todo_sha = fetch("research/HELPER_TODO.md")
    lines = []
    lines.append(f"index_sha {index_sha} todo_sha {todo_sha}")
    lines.append(f"old_index_chars {len(index)} old_index_lines {len(index.splitlines())}")

    # 既有索引编号与判定计数
    existing = re.findall(r"^\| (\d+) \|", index, re.M)
    lines.append(f"existing_max_num {max(map(int, existing))} existing_rows {len(existing)}")
    overlap = [n for n in NUMS if str(n) in existing]
    lines.append(f"overlap_977_981 {overlap}")
    assert not overlap, "977-981 已在索引中, 不重复追加"

    # 从 TODO 摘 977-981 打勾注记原文
    rows = []
    for n in NUMS:
        m = re.search(rf"^{n}\.\s+(.+?)\s+✅\s+\d{{4}}-\d{{2}}-\d{{2}}\s+\d{{2}}:\d{{2}}\s+(.+)$",
                      todo, re.M)
        assert m, f"{n} 未找到打勾注记"
        title_full, concl = m.group(1).strip(), m.group(2).strip()
        title = title_full.split("：")[0].strip()  # 仿 972-975 短标题
        assert "无过线" in concl, (n, concl)
        rows.append(f"| {n} | {title.replace('|','/')} | 待定 | 未过线 | {concl.replace('|','/')} |")
        lines.append(f"row_{n} 待定/未过线 {concl}")
    assert len(rows) == 5

    # 插入 975 行之后、976增量注记之前; 表尾追加 986 增量注记
    anchor = "\n976增量"
    assert anchor in index
    head, tail = index.split(anchor, 1)
    new = head.rstrip("\n") + "\n" + "\n".join(rows) + "\n" + anchor + tail
    if not new.endswith("\n"):
        new += "\n"
    new += "\n986增量(2026-12-12): 977-981共5行并入,正式过线计数复核仍为0。\n"

    # 旧条目零改动: 旧文每一行按原序出现在新文中 (逐行包含/子序列)
    new_lines = new.splitlines()
    it = iter(new_lines)
    missing = [ln for ln in index.splitlines() if ln not in it]
    # 上面的 `in it` 会推进迭代器; missing 为空即子序列成立
    lines.append(f"old_lines_missing {len(missing)}")
    assert not missing, missing[:3]
    # 新增行恰为 5 行表格 + 1 行注记 (+空行)
    lines.append(f"new_index_chars {len(new)} new_index_lines {len(new_lines)} "
                 f"added_table_rows 5")

    # 正式过线复核: 索引判定列 == 通过 的行数
    verdicts = re.findall(r"^\| (?:\d+|P\d|K\d) \|[^|]*\| ([^|]+) \|", new, re.M)
    pass_rows = sum(1 for v in verdicts if v.strip() == "通过")
    lines.append(f"verdict_rows {len(verdicts)} formal_pass_rows {pass_rows}")
    assert pass_rows == 0
    lines.append("appended 5 formal_pass 0 trials 1")

    (OUT_DIR / "00_index.md").write_text(new, encoding="utf-8")
    out = "\n".join(lines) + "\n"
    (OUT_DIR / "output.txt").write_text(out, encoding="utf-8")
    print(out, end="")

if __name__ == "__main__":
    main()
