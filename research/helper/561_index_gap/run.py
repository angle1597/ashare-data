#!/usr/bin/env python3
"""561 索引缺口补齐: 467-540/542/543/545 并入 00_index.md, 正式过线复核.

只做文本合并与计数, 不做回测. 结论取 HELPER_TODO.md 每行最后一个
「✅ YYYY-MM-DD」之后原文 (493 标题内含 ✅, 故必须锚定日期).
幂等: 已存在的条目不重复插入; --write 才落盘.
"""
import argparse
import pathlib
import re
import sys

TARGETS = list(range(467, 541)) + [542, 543, 545]
HEADER = (
    "来源 HELPER_TODO.md；561 缺口补齐：467–540/542/543/545 新增 77 条"
    "（549 未打勾不入索引；556–560 未在本批并入）；每项一句为 TODO 原文结论截取；"
    "正式过线=0（494 判定，521/545 批次汇总与 561 复核本批 77 项无新增过线）。"
)
# 正式过线复核锚点: 本批内已有的判定/汇总行, 结论须含预期片段
ANCHORS = {
    468: "正式过线复核仍为0",
    494: "正式过线=0",
    514: "W4正式判定否",
    521: "过线0",
    545: "过线0",
}
NEG = ("不过线", "无过线", "过线0", "正式过线=0", "正式过线复核仍为0",
       "不构成新过线", "无一过线", "判定否")


def parse_todo(text):
    out = {}
    for line in text.splitlines():
        m = re.match(r"^(\d+)\.\s", line)
        if not m:
            continue
        n = int(m.group(1))
        if n not in TARGETS:
            continue
        if n in out:
            raise SystemExit(f"TODO 编号重复: {n}")
        parts = re.split(r"✅\s(?=\d{4}-\d{2}-\d{2})", line)
        if len(parts) < 2:
            raise SystemExit(f"TODO {n} 无 ✅日期 结论")
        out[n] = parts[-1].strip()
    return out


def parse_index(text):
    entries, other = {}, []
    for line in text.splitlines():
        m = re.match(r"^- (\d+)\.\s(.*)$", line)
        if m:
            n = int(m.group(1))
            if n in entries:
                raise SystemExit(f"索引编号重复: {n}")
            entries[n] = m.group(2).strip()
        else:
            other.append(line)
    return entries, other


def main():
    here = pathlib.Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--todo", default=str(here / ".." / ".." / "HELPER_TODO.md"))
    ap.add_argument("--index", default=str(here / ".." / "00_index.md"))
    ap.add_argument("--out-index", default=None, help="写出路径, 缺省同 --index")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    todo = parse_todo(pathlib.Path(args.todo).read_text(encoding="utf-8"))
    index_text = pathlib.Path(args.index).read_text(encoding="utf-8")
    entries, _ = parse_index(index_text)

    missing = [n for n in TARGETS if n not in todo]
    already = [n for n in TARGETS if n in entries]
    conflict = [n for n in already if entries[n] != todo.get(n)]
    to_add = [n for n in TARGETS if n not in entries and n in todo]

    # 正式过线复核: 锚点片段 + 本批含「过线/升级」行须为否定表述
    anchor_ok = {n: (frag in todo.get(n, "")) for n, frag in ANCHORS.items()}
    flagged = [n for n in TARGETS
               if ("过线" in todo.get(n, "") or "升级" in todo.get(n, ""))]
    suspicious = [n for n in flagged
                  if not any(k in todo[n] for k in NEG)
                  and "不升级" not in todo[n]]

    merged = dict(entries)
    for n in to_add:
        merged[n] = todo[n]
    total_after = len(merged)
    still_missing_467_560 = [n for n in range(467, 561) if n not in merged]

    print(f"targets={len(TARGETS)} range=467-540,542,543,545")
    print(f"todo_found={len(todo)} todo_missing={missing}")
    print(f"index_before={len(entries)} already_present={len(already)} "
          f"conflict={conflict}")
    print(f"to_add={len(to_add)} index_after={total_after}")
    print(f"still_missing_467_560={still_missing_467_560}")
    print(f"anchors={anchor_ok}")
    print(f"flagged_pass_words={len(flagged)} suspicious_positive={suspicious}")
    formal_pass = 0 if (all(anchor_ok.values()) and not suspicious
                        and not missing) else "未核实"
    print(f"formal_pass={formal_pass}")
    for n in TARGETS:
        print(f"- {n}. {todo.get(n, '未核实')}")

    if args.write:
        if conflict or missing:
            print("REFUSE_WRITE: conflict/missing", file=sys.stderr)
            return 1
        lines = ["# HELPER 完成项索引（00_index）", "", HEADER, ""]
        lines += [f"- {n}. {merged[n]}" for n in sorted(merged)]
        lines += ["", f"已✅条目数（文本计数）：{total_after}；未✅见 HELPER_TODO 原文。", ""]
        out_path = pathlib.Path(args.out_index or args.index)
        out_path.write_text("\n".join(lines), encoding="utf-8")
        print(f"wrote_entries={total_after}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
